"""
Summarize outage events in one county by the type of NWS warning that overlapped them.
Reproduces docs/tables/events_by_hazard.csv and docs/figures/events_by_hazard.png.

Usage:
    python 03_hazard_summary.py --harmonized Eagle_I_US_2024_with_VTEC_Updated.csv --outdir ../docs

Caveats (also in docs/pilot_findings.md)
- A warning match is co-occurrence, NOT proof of cause (Saki et al. 2026).
- Only outages that overlap an NWS warning are in the harmonized file.
- EAGLE-I coverage grew over 2015-2022, so counts per year are NOT a climate trend.
- Category rule is mine: SV/TO -> thunderstorm; EH/HT -> heat; both -> heat+thunderstorm;
  HW/WI -> high wind; WS/WW/FZ/IS/BZ -> winter/freeze; FW -> fire weather.
"""
import argparse, os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLS = ["fips_code", "Hour", "Max_outage", "evDur_Hr", "new_event_no", "Matched_Events"]


def category(c):
    if "SV" in c and ("EH" in c or "HT" in c): return "Heat + thunderstorm"
    if "SV" in c or "TO" in c: return "Thunderstorm"
    if "EH" in c or "HT" in c: return "Heat"
    if c & {"HW", "WI"}: return "High wind"
    if c & {"WS", "WW", "FZ", "IS", "BZ"}: return "Winter / freeze"
    if "FW" in c: return "Fire weather"
    return "Other"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--harmonized", required=True)
    ap.add_argument("--fips", type=int, default=4013)
    ap.add_argument("--min-peak", type=float, default=1000)
    ap.add_argument("--utc-offset-hours", type=float, default=-7)
    ap.add_argument("--outdir", default="../docs")
    a = ap.parse_args()

    df = pd.read_csv(a.harmonized, usecols=COLS)
    m = df[df.fips_code == a.fips].copy()
    m["Hour"] = pd.to_datetime(m["Hour"])
    g = m.groupby("new_event_no").agg(first=("Hour", "min"), peak=("Max_outage", "first"), dur=("evDur_Hr", "first"),
                                      codes=("Matched_Events", lambda s: set(";".join(s).replace(" ", "").split(";"))))
    g["local"] = g["first"] + pd.Timedelta(hours=a.utc_offset_hours)
    g["category"] = g.codes.apply(category)
    big = g[g.peak >= a.min_peak]
    tab = big.groupby("category").agg(events=("peak", "size"), median_peak_customers=("peak", "median"),
                                      max_peak_customers=("peak", "max"), median_duration_h=("dur", "median"),
                                      max_duration_h=("dur", "max")).sort_values("events", ascending=False).round(0)
    os.makedirs(os.path.join(a.outdir, "tables"), exist_ok=True)
    os.makedirs(os.path.join(a.outdir, "figures"), exist_ok=True)
    tab.to_csv(os.path.join(a.outdir, "tables", "events_by_hazard.csv"))
    month = big.local.dt.month.value_counts().sort_index()
    month.rename_axis("month").rename("events").to_csv(os.path.join(a.outdir, "tables", "events_by_month.csv"))
    print(tab.to_string()); print("\nevents by month:", month.to_dict())
    print(f"events >= {a.min_peak:,.0f}: {len(big)} of {len(g)}; June-Sept share: {month.reindex([6,7,8,9]).sum() / len(big):.0%}")

    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    tab["events"].plot.bar(ax=ax[0], color="#4c72b0"); ax[0].set_ylabel("events"); ax[0].set_xlabel("")
    ax[0].set_title(f"Events >= {a.min_peak:,.0f} customers, by warning type"); ax[0].tick_params(axis="x", rotation=30)
    month.reindex(range(1, 13), fill_value=0).plot.bar(ax=ax[1], color="#55a868"); ax[1].set_xlabel("month (local)")
    ax[1].set_title("Events by month")
    fig.tight_layout(); fig.savefig(os.path.join(a.outdir, "figures", "events_by_hazard.png"), dpi=150)
    print("wrote tables and figure")


if __name__ == "__main__":
    main()
