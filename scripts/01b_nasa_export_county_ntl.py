"""
Step 1 (alternative, NO Google Earth Engine) - nightly VIIRS Black Marble (VNP46A2) statistics for
Maricopa County, downloaded directly from NASA.

Produces the SAME file as 01_gee_export_county_ntl.py, so step 2 (02_feasibility_analysis.py) is unchanged:
    ntl_county_daily.csv  ->  event_id, date, n_valid_lit, n_total_lit, sum_rad

Setup (once)
    pip install earthaccess h5py geopandas shapely numpy pandas
    Make a free NASA Earthdata Login account: https://urs.earthdata.nasa.gov
    The first run asks for your Earthdata username/password (earthaccess can store them).

Run (start with ONE event)
    python 01b_nasa_export_county_ntl.py --top 1
    python 01b_nasa_export_county_ntl.py --top 8

How it works
    1. For every night needed, download the daily VNP46A2 tile that covers Phoenix (h06v05),
       crop it to Maricopa County, keep only high-quality pixels, save a small .npy file, delete the big file.
    2. For each event, build the baseline "lit pixel" mask (median of clear baseline nights > LIT_THRESHOLD)
       and compute, for every night, the number of valid lit pixels and their summed radiance.
Disk/time: each daily tile is large (I have not checked the exact size; plan for tens of MB to ~100 MB each).
    1 event ~55 nights, 3 events ~170, 8 events ~370. Files are deleted after cropping; cropped nights are cached,
    so re-runs and overlapping events do not download anything twice.

Already have the .h5 files (downloaded by hand from LAADS)?  Use --local-dir FOLDER and nothing is downloaded.

Tile/grid facts used (Black Marble is a 10x10 degree tile of 2400x2400 pixels on a lat/lon grid):
    west = -180 + 10*h, north = 90 - 10*v;  Phoenix is h06v05 (west -120, north 40).
NOT tested against live NASA servers from my environment; the cropping/statistics were tested on synthetic tiles.
"""
import argparse, glob, os, re, sys, urllib.request, zipfile
import numpy as np
import pandas as pd

LIT_THRESHOLD = 1.0          # nW/cm^2/sr (try 0.1 as well)
TILE = "h06v05"
H, V = int(TILE[1:3]), int(TILE[4:6])
TILE_WEST, TILE_NORTH = -180 + 10 * H, 90 - 10 * V
NPIX = 2400
RES = 10.0 / NPIX            # degrees per pixel (15 arc-seconds)
NTL_NAMES = ("DNB_BRDF-Corrected_NTL", "DNB_BRDF_Corrected_NTL")
QF_NAMES = ("Mandatory_Quality_Flag",)
COUNTY_ZIP = "https://www2.census.gov/geo/tiger/GENZ2018/shp/cb_2018_us_county_500k.zip"


def get_county(cache, shp=None):
    import geopandas as gpd
    if shp is None:
        shp = os.path.join(cache, "cb_2018_us_county_500k.shp")
        if not os.path.exists(shp):
            zp = os.path.join(cache, "county.zip")
            print("downloading county boundaries from the Census Bureau ...")
            urllib.request.urlretrieve(COUNTY_ZIP, zp)
            zipfile.ZipFile(zp).extractall(cache)
    g = gpd.read_file(shp).to_crs(4326)
    g = g[(g["STATEFP"] == "04") & (g["COUNTYFP"] == "013")]
    if g.empty:
        sys.exit("Maricopa County (STATEFP 04, COUNTYFP 013) not found in the boundary file.")
    return g.geometry.union_all() if hasattr(g.geometry, "union_all") else g.geometry.unary_union


def grid_for(geom):
    minx, miny, maxx, maxy = geom.bounds
    j0 = int(np.floor((minx - TILE_WEST) / RES)); j1 = int(np.ceil((maxx - TILE_WEST) / RES))
    i0 = int(np.floor((TILE_NORTH - maxy) / RES)); i1 = int(np.ceil((TILE_NORTH - miny) / RES))
    xs = TILE_WEST + (np.arange(j0, j1) + 0.5) * RES
    ys = TILE_NORTH - (np.arange(i0, i1) + 0.5) * RES
    X, Y = np.meshgrid(xs, ys)
    try:
        import shapely
        inside = shapely.contains_xy(geom, X, Y)
    except Exception:
        from shapely.vectorized import contains
        inside = contains(geom, X, Y)
    return (i0, i1, j0, j1), inside


def read_tile(path, box):
    """Return float32 radiance (nW/cm2/sr) cropped to box; NaN where quality flag > 1 or fill value."""
    import h5py
    i0, i1, j0, j1 = box
    with h5py.File(path, "r") as f:
        found = {}
        def visit(name, obj):
            if isinstance(obj, h5py.Dataset):
                base = name.split("/")[-1]
                if base in NTL_NAMES + QF_NAMES:
                    found[base] = obj
        f.visititems(visit)
        ntl_ds = next((found[n] for n in NTL_NAMES if n in found), None)
        qf_ds = found.get("Mandatory_Quality_Flag")
        if ntl_ds is None or qf_ds is None:
            raise RuntimeError(f"{os.path.basename(path)}: expected NTL / Mandatory_Quality_Flag datasets not found")
        raw = ntl_ds[i0:i1, j0:j1].astype("float32")
        qf = qf_ds[i0:i1, j0:j1]
        scale = float(np.ravel(ntl_ds.attrs.get("scale_factor", 0.1))[0])
        fill = float(np.ravel(ntl_ds.attrs.get("_FillValue", 65535))[0])
    rad = np.where(raw == fill, np.nan, raw * scale)
    rad[qf > 1] = np.nan            # 0/1 = high quality; 2 = poor/cloud-contaminated; 255 = no retrieval
    return rad.astype("float32")


def date_from_name(path):
    m = re.search(r"\.A(\d{4})(\d{3})\.", os.path.basename(path))
    if not m:
        return None
    return (pd.Timestamp(int(m.group(1)), 1, 1) + pd.Timedelta(days=int(m.group(2)) - 1)).normalize()


def cache_path(cache, d):
    return os.path.join(cache, f"ntl_{d:%Y%m%d}.npy")


def fetch_dates(needed, cache, box, bbox, workdir, local_dir):
    """Make sure a cropped .npy exists in `cache` for every needed date."""
    missing = sorted(d for d in needed if not os.path.exists(cache_path(cache, d)))
    if not missing:
        return
    if local_dir:
        files = glob.glob(os.path.join(local_dir, f"VNP46A2*{TILE}*.h5"))
        by_date = {date_from_name(p): p for p in files}
        for d in missing:
            if d in by_date:
                np.save(cache_path(cache, d), read_tile(by_date[d], box))
        return
    import earthaccess
    earthaccess.login()
    os.makedirs(workdir, exist_ok=True)
    start, end = missing[0].strftime("%Y-%m-%d"), (missing[-1] + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    results = earthaccess.search_data(short_name="VNP46A2", temporal=(start, end), bounding_box=bbox)
    print(f"{len(results)} granules found between {start} and {end}")
    want = set(missing)
    for k, g in enumerate(results):
        link = g.data_links()[0]
        d = date_from_name(link)
        if d not in want or os.path.exists(cache_path(cache, d)):
            continue
        paths = earthaccess.download([g], workdir)
        for p in paths:
            try:
                np.save(cache_path(cache, d), read_tile(p, box))
                print(f"  cached {d:%Y-%m-%d}  ({k + 1}/{len(results)})")
            finally:
                try: os.remove(p)
                except OSError: pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", default="maricopa_event_shortlist.csv")
    ap.add_argument("--top", type=int, default=1)
    ap.add_argument("--baseline-days", type=int, default=45)
    ap.add_argument("--out", default="ntl_county_daily.csv")
    ap.add_argument("--cache", default="ntl_cache")
    ap.add_argument("--workdir", default="nasa_downloads")
    ap.add_argument("--county-shp", default=None)
    ap.add_argument("--local-dir", default=None, help="folder of already-downloaded VNP46A2 .h5 files")
    ap.add_argument("--lit-threshold", type=float, default=None, help="override LIT_THRESHOLD (nW/cm2/sq)")
    a = ap.parse_args()
    global LIT_THRESHOLD
    if a.lit_threshold is not None:
        LIT_THRESHOLD = a.lit_threshold

    os.makedirs(a.cache, exist_ok=True)
    geom = get_county(a.cache, a.county_shp)
    box, inside = grid_for(geom)
    minx, miny, maxx, maxy = geom.bounds
    bbox = (minx, miny, maxx, maxy)
    ev = pd.read_csv(a.events).head(a.top)

    plan = []
    needed = set()
    for _, r in ev.iterrows():
        b1 = pd.Timestamp(r.baseline_end)
        b0 = b1 - pd.Timedelta(days=a.baseline_days - 1)
        w1 = pd.Timestamp(r.window_end)
        dates = pd.date_range(b0, w1)
        plan.append((r.event_id, b1, dates))
        needed |= set(dates)
    print(f"{len(needed)} unique nights needed for {len(ev)} event(s)")
    fetch_dates(needed, a.cache, box, bbox, a.workdir, a.local_dir)

    rows = []
    for event_id, b1, dates in plan:
        stack, have = [], []
        for d in dates:
            p = cache_path(a.cache, d)
            if os.path.exists(p):
                stack.append(np.load(p)); have.append(d)
        if not have:
            print(f"event {event_id}: no nights available - skipped"); continue
        base = [s for s, d in zip(stack, have) if d <= b1]
        if len(base) < 10:
            print(f"event {event_id}: only {len(base)} baseline nights available - skipped"); continue
        with np.errstate(all="ignore"):
            med = np.nanmedian(np.stack(base), axis=0)
        lit = inside & np.isfinite(med) & (med > LIT_THRESHOLD)
        n_total = int(lit.sum())
        for s, d in zip(stack, have):
            v = s[lit]
            ok = np.isfinite(v)
            rows.append({"event_id": event_id, "date": d.strftime("%Y-%m-%d"),
                         "n_valid_lit": int(ok.sum()), "n_total_lit": n_total,
                         "sum_rad": float(v[ok].sum())})
        print(f"event {event_id}: {len(have)} nights, {n_total} lit pixels in baseline mask")
    pd.DataFrame(rows).to_csv(a.out, index=False)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
