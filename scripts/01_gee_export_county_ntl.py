"""
Step 1 - Pull nightly VIIRS Black Marble (VNP46A2) statistics for Maricopa County
for every event in maricopa_event_shortlist.csv, using Google Earth Engine.

Output: ntl_county_daily.csv with one row per event x night:
    event_id, date, n_valid_lit, n_total_lit, sum_rad

Setup (once):
    pip install earthengine-api pandas
    earthengine authenticate          # sign in with a Google account registered for Earth Engine
Run:
    python 01_gee_export_county_ntl.py --project YOUR_GEE_PROJECT_ID

Notes
- Collection: NASA/VIIRS/002/VNP46A2 (band names use underscores in Earth Engine).
- "Valid" pixel = Mandatory_Quality_Flag <= 1 (0 = high quality persistent, 1 = high quality
  ephemeral; 2 = poor quality / possible cloud contamination; 255 = no retrieval).
- "Lit" pixel = baseline median radiance above LIT_THRESHOLD. This stands in for the building
  mask used by Arora et al. (2026). Add a building-footprint mask later at tract stage.
- Optional cloud-mask bits are OFF by default because I have not verified the QF_Cloud_Mask bit
  layout; check the VNP46 user guide before turning USE_CLOUD_BITS on.
- NOT TESTED against live Earth Engine from my environment. Expect to fix small things.
"""
import argparse
import pandas as pd
import ee

LIT_THRESHOLD = 1.0      # nW/cm^2/sr; Arora et al. used 0.1 for pixel-level work. Try both.
SCALE_M = 463.83         # native ~15 arc-second grid
USE_CLOUD_BITS = False   # see note above
NTL_BAND = "DNB_BRDF_Corrected_NTL"


def ymd(x):
    """Return YYYY-MM-DD for any date text (Excel may rewrite dates as M/D/YYYY)."""
    return pd.Timestamp(x).strftime("%Y-%m-%d")


def valid_ntl(img):
    ok = img.select("Mandatory_Quality_Flag").lte(1)
    if USE_CLOUD_BITS:
        # bits 6-7 of QF_Cloud_Mask: 0 confident clear, 1 probably clear (VERIFY in user guide)
        conf = img.select("QF_Cloud_Mask").rightShift(6).bitwiseAnd(3)
        ok = ok.And(conf.lte(1))
    return img.select(NTL_BAND).updateMask(ok)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True, help="Earth Engine cloud project id")
    ap.add_argument("--events", default="maricopa_event_shortlist.csv")
    ap.add_argument("--top", type=int, default=8, help="number of top-ranked events to process")
    ap.add_argument("--out", default="ntl_county_daily.csv")
    ap.add_argument("--lit-threshold", type=float, default=None, help="override LIT_THRESHOLD (nW/cm2/sr)")
    args = ap.parse_args()
    global LIT_THRESHOLD
    if args.lit_threshold is not None:
        LIT_THRESHOLD = args.lit_threshold

    ee.Initialize(project=args.project)
    col = ee.ImageCollection("NASA/VIIRS/002/VNP46A2")
    county = (
        ee.FeatureCollection("TIGER/2018/Counties")
        .filter(ee.Filter.eq("STATEFP", "04"))
        .filter(ee.Filter.eq("COUNTYFP", "013"))
        .geometry()
    )
    both = ee.Reducer.count().combine(ee.Reducer.sum(), sharedInputs=True)

    events = pd.read_csv(args.events).head(args.top)
    rows = []
    for _, ev in events.iterrows():
        b0, b1 = ymd(ev.baseline_start), ymd(ev.baseline_end)   # accepts 2022-08-04 or 8/4/2022 (Excel)
        w1 = (pd.Timestamp(ev.window_end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")

        # Baseline "lit" mask: pixels whose median clear-night radiance exceeds the threshold
        base_med = col.filterDate(b0, (pd.Timestamp(b1) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")) \
                      .map(valid_ntl).median()
        lit = base_med.gt(LIT_THRESHOLD).selfMask()
        n_total = lit.reduceRegion(ee.Reducer.count(), county, SCALE_M, maxPixels=1e9).values().get(0)

        def per_day(img):
            v = valid_ntl(img).updateMask(lit)
            r = v.reduceRegion(both, county, SCALE_M, maxPixels=1e9)
            return ee.Feature(None, {
                "date": img.date().format("YYYY-MM-dd"),
                "n_valid_lit": r.get(NTL_BAND + "_count"),
                "sum_rad": r.get(NTL_BAND + "_sum"),
            })

        fc = col.filterDate(b0, w1).map(per_day)
        info = fc.getInfo()["features"]
        n_tot = n_total.getInfo()
        for f in info:
            p = f["properties"]
            rows.append({
                "event_id": ev.event_id, "date": p["date"],
                "n_valid_lit": p.get("n_valid_lit") or 0,
                "n_total_lit": n_tot,
                "sum_rad": p.get("sum_rad") or 0.0,
            })
        print(f"event {ev.event_id}: {len(info)} nights, {n_tot} lit pixels in baseline mask")

    pd.DataFrame(rows).to_csv(args.out, index=False)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
