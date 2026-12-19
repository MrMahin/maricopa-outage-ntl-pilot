"""
Step 2 - Go/no-go feasibility test: does VIIRS nighttime-light loss track EAGLE-I outages
in Maricopa County?

Inputs
  --events     maricopa_event_shortlist.csv        (from me)
  --ntl        ntl_county_daily.csv                (from 01_gee_export_county_ntl.py)
  --eagle-dir  folder with raw EAGLE-I yearly files, e.g. eaglei_outages_2018.csv ...
                (columns expected: fips_code, sum [or customers_out], run_start_time)
  --mcc        MCC.csv (EAGLE-I county customer totals); optional but strongly recommended
  --tz         timezone of run_start_time in the raw files: UTC or local   (CHECK, see below)

Run:
  python 02_feasibility_analysis.py --events maricopa_event_shortlist.csv \
      --ntl ntl_county_daily.csv --eagle-dir ./eagle --mcc ./eagle/MCC.csv --tz UTC

What it does (county level, one number per night):
  I      = mean radiance of valid, baseline-lit pixels
  I_bar  = mean of I over the last 30 clear, no-outage nights before the event
  y      = ln(I / I_bar)                       (the light-loss indicator used by Arora et al. 2026)
  f      = mean EAGLE-I customers out between 21:00 and 04:00 local / county customers
Then it reports rank correlation, detection rate against a placebo noise band, false-alarm rate,
and how many outage nights have usable (cloud-free enough) imagery.

The go/no-go thresholds printed at the end are MY suggestions, not literature values.
Assumptions to verify: (1) timezone of raw EAGLE-I timestamps; (2) that the VNP46A2 date label for a
night equals the local date of the following morning (overpass ~01:30 local = ~08:30 UTC).
"""
import argparse, glob, os
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIPS = "04013"
LOCAL_TZ = "America/Phoenix"      # MST all year
COVERAGE_MIN = 1 / 3              # min share of baseline-lit pixels that must be valid (Arora et al.)
BASELINE_NIGHTS = 30
BASELINE_MAX_F = 0.001            # baseline nights must have <0.1% customers out
SLOTS_PER_NIGHT = 28              # 21:00-04:00 = 7 h = 28 x 15-minute slots


def load_eagle(eagle_dir, tz_raw):
    """Read raw EAGLE-I yearly files, keep Maricopa only.
    Real EAGLE-I files store the outage count in a column called "sum" (this was the user's fix);
    "customers_out" is also accepted."""
    frames = []
    for fn in sorted(glob.glob(os.path.join(eagle_dir, "*.csv"))):
        if "mcc" in os.path.basename(fn).lower():
            continue
        for ch in pd.read_csv(fn, chunksize=2_000_000, dtype=str):
            ch.columns = [c.strip().lower() for c in ch.columns]
            cnt = "sum" if "sum" in ch.columns else ("customers_out" if "customers_out" in ch.columns else None)
            if cnt is None or not {"fips_code", "run_start_time"} <= set(ch.columns):
                print("skipping (not a raw EAGLE-I outage file):", os.path.basename(fn))
                break
            ch["fips_code"] = (ch["fips_code"].astype(str).str.replace(r"\.0$", "", regex=True)
                               .str.strip().str.zfill(5))
            ch = ch.rename(columns={cnt: "customers_out"})
            ch = ch[ch["fips_code"] == FIPS]
            if len(ch):
                frames.append(ch[["customers_out", "run_start_time"]])
    if not frames:
        raise SystemExit("No Maricopa rows found - check --eagle-dir and column names.")
    e = pd.concat(frames)
    e["customers_out"] = pd.to_numeric(e["customers_out"], errors="coerce").fillna(0)
    t = pd.to_datetime(e["run_start_time"])
    e["raw_time"] = t
    if t.dt.tz is None:
        t = t.dt.tz_localize("UTC" if tz_raw.upper() == "UTC" else LOCAL_TZ)
    e["local"] = t.dt.tz_convert(LOCAL_TZ).dt.tz_localize(None)
    return e.sort_values("local")


def tz_check(e):
    """Print when the 3 Oct 2022 storm first exceeds 5,000 customers in RAW timestamps."""
    s = e[(e.raw_time >= "2022-10-03") & (e.raw_time < "2022-10-05") & (e.customers_out > 5000)]
    if len(s):
        print("TZ CHECK: first raw timestamp with >5,000 out on 3-4 Oct 2022:", s.raw_time.min())
        print("          Harmonized file starts this event at 22:00 UTC (15:00 local).")
        print("          If raw is ~22:00-23:00 -> raw is UTC (--tz UTC). If ~15:00-16:00 -> raw is local (--tz local).")
    else:
        print("TZ CHECK: 3-4 Oct 2022 not in your raw files; confirm timezone from the EAGLE-I data descriptor.")


def night_series(e, mode="night"):
    """Mean customers out per night, labelled by the local date D of the ~01:30 satellite pass.
    mode "night":    21:00 (D-1) to 04:00 (D)  (7 h, as in Arora et al.)
    mode "overpass": 00:30 to 02:30 on D       (2 h around the pass; less diluted)"""
    mins = e["local"].dt.hour * 60 + e["local"].dt.minute
    if mode == "overpass":
        w = e[(mins >= 30) & (mins < 150)].copy()
        w["night"] = w["local"].dt.normalize()
        slots = 8
    else:
        h = e["local"].dt.hour
        w = e[(h >= 21) | (h < 4)].copy()
        w["night"] = (w["local"] + pd.Timedelta(hours=3)).dt.normalize()
        slots = SLOTS_PER_NIGHT
    g = w.groupby("night")["customers_out"].agg(["sum", "count"])
    s = pd.DataFrame({"mean_out": g["sum"] / slots, "n_records": g["count"]})
    s.index.name = "date"
    return s


def customers_total(mcc_path, e):
    if mcc_path and os.path.exists(mcc_path):
        m = pd.read_csv(mcc_path, dtype=str)
        m.columns = [c.strip().lower() for c in m.columns]
        fcol = next(c for c in m.columns if "fips" in c)
        ccol = next(c for c in m.columns if "customer" in c)
        row = m[m[fcol].str.zfill(5) == FIPS]
        if len(row):
            return float(row.iloc[0][ccol])
    print("WARNING: no MCC customer total found - using the maximum customers_out ever seen. "
          "Fractions will be overstated; get MCC.csv.")
    return float(e["customers_out"].max())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", required=True)
    ap.add_argument("--ntl", required=True)
    ap.add_argument("--eagle-dir", required=True)
    ap.add_argument("--mcc", default=None)
    ap.add_argument("--customers", type=float, default=None,
                    help="Maricopa County customer total; use ONLY if you do not have MCC.csv (overrides --mcc)")
    ap.add_argument("--tz", default="UTC", choices=["UTC", "local", "utc"])
    ap.add_argument("--night-window", default="night", choices=["night", "overpass"],
                    help="EAGLE-I averaging window: night = 21:00-04:00, overpass = 00:30-02:30 local")
    ap.add_argument("--outdir", default=".")
    a = ap.parse_args()

    ev = pd.read_csv(a.events)
    ntl = pd.read_csv(a.ntl, parse_dates=["date"])
    ev = ev[ev.event_id.isin(ntl.event_id.unique())]      # only events present in the NTL export
    e = load_eagle(a.eagle_dir, a.tz)
    tz_check(e)
    cust = a.customers if a.customers else customers_total(a.mcc, e)
    print(f"County customers used as denominator: {cust:,.0f}")
    ns = night_series(e, a.night_window)
    print("EAGLE-I averaging window:", a.night_window)
    ns["f"] = ns["mean_out"] / cust

    ntl["cov"] = ntl["n_valid_lit"] / ntl["n_total_lit"]
    ntl["I"] = np.where(ntl["n_valid_lit"] > 0, ntl["sum_rad"] / ntl["n_valid_lit"].replace(0, np.nan), np.nan)

    out, placebo = [], []
    for _, r in ev.iterrows():
        d = ntl[ntl.event_id == r.event_id].merge(ns[["f", "n_records"]], left_on="date", right_index=True, how="left")
        d["f"] = d["f"].fillna(0.0)            # absent EAGLE-I record treated as zero (flag: see paper)
        b0, b1 = pd.Timestamp(r.baseline_start), pd.Timestamp(r.baseline_end)
        base = d[(d.date >= b0) & (d.date <= b1) & (d["cov"] >= COVERAGE_MIN) & (d.f < BASELINE_MAX_F)
                 & d.I.notna()].sort_values("date").tail(BASELINE_NIGHTS)
        if len(base) < 10:
            print(f"event {r.event_id}: only {len(base)} usable baseline nights - skipped")
            continue
        Ibar = base.I.mean()
        # placebo noise: each baseline night vs mean of the other baseline nights
        for i, x in base.iterrows():
            others = base.drop(i).I.mean()
            placebo.append(np.log(x.I / others))
        w = d[(d.date >= pd.Timestamp(r.window_start)) & (d.date <= pd.Timestamp(r.window_end))].copy()
        w["event_id"] = r.event_id
        w["usable"] = (w["cov"] >= COVERAGE_MIN) & w.I.notna()
        w["y"] = np.where(w.usable, np.log(w.I / Ibar), np.nan)
        out.append(w)

    if not out:
        raise SystemExit("No events had enough baseline nights. Check dates/coverage.")
    W = pd.concat(out)
    W.to_csv(os.path.join(a.outdir, "feasibility_night_table.csv"), index=False)
    print(f"\nWindow nights with satellite rows: {len(W)};  usable (coverage >= 1/3): {int(W.usable.sum())};"
          f"  median coverage: {W['cov'].median():.0%}")
    print("Top 10 nights by reported outage (f = share of county customers out; cov = share of lit pixels with a valid reading):")
    print(W.sort_values("f", ascending=False).head(10)[["event_id", "date", "f", "cov", "usable", "y"]].to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    p05 = float(np.quantile(placebo, 0.05))
    print(f"\nPlacebo noise (baseline nights): 5th percentile of ln(I/Ibar) = {p05:.3f}  (n={len(placebo)})")

    U = W[W.usable]
    rho = spearmanr(U.f, U.y, nan_policy="omit")
    print(f"Spearman rho between outage fraction and ln(I/Ibar): {rho.correlation:.2f}  (p={rho.pvalue:.3g}, n={len(U)})")

    def det(th):
        s = U[U.f >= th]
        return (len(s), float((s.y < p05).mean()) if len(s) else float("nan"))
    n2, d2 = det(0.02)
    n5, d5 = det(0.05)
    quiet = U[U.f < BASELINE_MAX_F]
    fa = float((quiet.y < p05).mean()) if len(quiet) else float("nan")
    outage_nights = W[W.f >= 0.01]
    usable_share = float(outage_nights.usable.mean()) if len(outage_nights) else float("nan")
    fmt = lambda x: "n/a" if x != x else f"{x:.0%}"
    print(f"Detection rate  f>=2%: {fmt(d2)} (n={n2});  f>=5%: {fmt(d5)} (n={n5})")
    print(f"False-alarm rate on quiet window nights: {fa:.0%} (n={len(quiet)})")
    print(f"Outage nights (f>=1%) with usable imagery: {usable_share:.0%} (n={len(outage_nights)})")

    go = (abs(rho.correlation) >= 0.4) and (d2 >= 0.5 if n2 else False) and (usable_share >= 0.5 if len(outage_nights) else False)
    print("\nSUGGESTED GO/NO-GO (my thresholds): |rho|>=0.4, detection>=50% at f>=2%, >=50% of outage nights usable")
    print("RESULT:", "GO - proceed to the tract-level pilot" if go else
          "NO-GO / REVISIT - see the table and plot before deciding (try LIT_THRESHOLD, the largest events only, or another county)")

    fig, ax = plt.subplots(figsize=(6, 4.5))
    sc = ax.scatter(U.f * 100, U.y, c=U.event_id.astype("category").cat.codes, cmap="tab10", s=22)
    ax.axhline(p05, ls="--", c="grey"); ax.text(ax.get_xlim()[1] * 0.98, p05, " placebo 5th pct", ha="right", va="bottom", fontsize=8)
    ax.set_xlabel("EAGLE-I customers out, 21:00-04:00 mean (% of county)")
    ax.set_ylabel("ln(I / Ibar)  (VIIRS light-loss indicator)")
    ax.set_title("Maricopa County: light loss vs reported outage")
    fig.tight_layout(); fig.savefig(os.path.join(a.outdir, "feasibility_scatter.png"), dpi=150)
    print("wrote feasibility_night_table.csv and feasibility_scatter.png")


if __name__ == "__main__":
    main()
