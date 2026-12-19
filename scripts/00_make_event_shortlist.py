"""
Step 0 - Build the list of candidate outage events for one county from the harmonized
EAGLE-I + NWS warning dataset (Saki et al., Scientific Data 2026; Zenodo 10.5281/zenodo.22651795).

Input : Eagle_I_US_2024_with_VTEC_Updated.csv   (download it yourself - not stored in this repo)
Output: maricopa_event_shortlist.csv

Usage:
    python 00_make_event_shortlist.py --harmonized Eagle_I_US_2024_with_VTEC_Updated.csv

Notes
- Timestamps in the harmonized file are UTC. Arizona has no daylight saving, so local = UTC-7.
- The file keeps only outage hours that overlap at least one NWS warning and stops at the outage peak,
  so "est_end_local" = first retained hour + reported event duration is an APPROXIMATION.
- "spans_overpass" estimates whether the outage was still going at ~01:30 local (VIIRS overpass).
"""
import argparse
import pandas as pd

COLS = ["fips_code", "Hour", "Max_outage", "evDur_Hr", "new_event_no",
        "event_mean_completeness_pct", "event_min_completeness_pct", "Matched_Events"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--harmonized", required=True)
    ap.add_argument("--fips", type=int, default=4013, help="county FIPS as integer (Maricopa = 4013)")
    ap.add_argument("--min-peak", type=float, default=10000, help="minimum peak customers out")
    ap.add_argument("--utc-offset-hours", type=float, default=-7, help="local = UTC + offset (Arizona = -7)")
    ap.add_argument("--baseline-days", type=int, default=60)
    ap.add_argument("--out", default="maricopa_event_shortlist.csv")
    a = ap.parse_args()

    df = pd.read_csv(a.harmonized, usecols=COLS)
    m = df[df.fips_code == a.fips].copy()
    m["Hour"] = pd.to_datetime(m["Hour"])
    g = m.groupby("new_event_no").agg(
        first_utc=("Hour", "min"), peak=("Max_outage", "first"), dur=("evDur_Hr", "first"),
        mean_comp=("event_mean_completeness_pct", "first"), min_comp=("event_min_completeness_pct", "first"),
        warn=("Matched_Events", lambda s: "|".join(sorted(set(";".join(s).replace(" ", "").split(";"))))))
    g = g[g.peak >= a.min_peak].sort_values("peak", ascending=False).reset_index()
    off = pd.Timedelta(hours=a.utc_offset_hours)
    g["local_start"] = (g.first_utc + off).dt.tz_localize(None)
    g["est_end_local"] = g.local_start + pd.to_timedelta(g.dur, unit="h")

    def overpass_dates(r):
        out, d0 = [], r.local_start.normalize()
        for k in range(0, 6):
            t = d0 + pd.Timedelta(days=k, hours=1, minutes=30)
            if r.local_start <= t <= r.est_end_local:
                out.append(t.date().isoformat())
        return ";".join(out)

    g["overpass_dates_estimated"] = g.apply(overpass_dates, axis=1)
    g["spans_overpass"] = g.overpass_dates_estimated.ne("")
    ls = g.local_start.dt.normalize()
    g["baseline_start"] = (ls - pd.Timedelta(days=a.baseline_days)).dt.date
    g["baseline_end"] = (ls - pd.Timedelta(days=1)).dt.date
    g["window_start"] = (ls - pd.Timedelta(days=1)).dt.date
    g["window_end"] = (g.est_end_local.dt.normalize() + pd.Timedelta(days=7)).dt.date
    out = g.rename(columns={"new_event_no": "event_id", "peak": "peak_customers_out", "dur": "duration_hr",
                            "warn": "nws_warning_codes", "mean_comp": "mean_source_availability_pct",
                            "min_comp": "min_source_availability_pct"})
    out["local_start"] = out.local_start.dt.strftime("%Y-%m-%d %H:%M")
    out["est_end_local"] = out.est_end_local.dt.strftime("%Y-%m-%d %H:%M")
    out.insert(0, "rank", range(1, len(out) + 1))
    cols = ["rank", "event_id", "local_start", "est_end_local", "peak_customers_out", "duration_hr",
            "nws_warning_codes", "mean_source_availability_pct", "min_source_availability_pct",
            "spans_overpass", "overpass_dates_estimated", "baseline_start", "baseline_end",
            "window_start", "window_end"]
    out[cols].to_csv(a.out, index=False)
    print(f"wrote {a.out}: {len(out)} events >= {a.min_peak:,.0f} customers; "
          f"{int(out.spans_overpass.sum())} appear to span a ~01:30 overpass")


if __name__ == "__main__":
    main()
