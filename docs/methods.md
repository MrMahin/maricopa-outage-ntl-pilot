# Methods and parameters

## Data
| Item | Source | Use |
|---|---|---|
| County outages, 15 min | EAGLE-I (Brelsford et al. 2024), yearly files 2018, 2020, 2021, 2022 | Outage share per night |
| County customers | EAGLE-I `MCC.csv` (modeled county customers) | Denominator (Maricopa 1,742,493) |
| Event candidates | Harmonized EAGLE-I + NWS VTEC dataset (Saki et al. 2026, Zenodo) | Event list and warning types |
| Nighttime lights | NASA VNP46A2, Earth Engine `NASA/VIIRS/002/VNP46A2`, band `DNB_BRDF_Corrected_NTL` | Light-loss index |
| County boundary | `TIGER/2018/Counties` (Earth Engine; flagged deprecated, still works) | Maricopa = STATEFP 04, COUNTYFP 013 |

## Event list (`00_make_event_shortlist.py`)
Maricopa events with peak >= 10,000 customers: 26 events; 25 appear to span a ~01:30 overpass. Top 8 used. Local time = UTC-7
(Arizona has no daylight saving). The harmonized file stops at the outage peak, so event end = first retained hour + reported
duration (approximate).

## Light-loss index (`01_*`, `02_*`)
- Valid pixel: `Mandatory_Quality_Flag <= 1` (0/1 high quality; 2 poor or cloud-contaminated; 255 none).
- Lit pixel: median radiance over the baseline period > `LIT_THRESHOLD` (1.0 nW/cm2/sr; a 0.1 run was also exported).
  This replaces the building-footprint mask used by Arora et al. (2026).
- Per night: n_valid_lit, n_total_lit, sum_rad. Coverage = n_valid_lit / n_total_lit. I = sum_rad / n_valid_lit.
- Baseline: the 30 most recent nights before the event with coverage >= 1/3 and EAGLE-I share < 0.1%. Ibar = mean of I.
  (The Earth Engine script pulls a 60-day baseline window; the NASA script defaults to 45 days.)
- Light loss y = ln(I / Ibar). Nights with coverage < 1/3 are unusable.
- Not applied: moonlight correction, snow flag, cloud-mask bits (layout not verified), building mask.

## Outage share
EAGLE-I mean customers out / county customers, averaged over 21:00-04:00 local (28 x 15-min slots) or 00:30-02:30 (8 slots),
labelled by the local date of the morning. Missing EAGLE-I records are treated as zero, which is an assumption (an absent
record can also mean a reporting gap; see Saki et al. 2026).

## Checks and go/no-go
Placebo noise = 5th percentile of y on baseline nights (leave-one-out). Detection = share of nights with outage >= 2% (or 5%)
whose y is below the placebo 5th percentile. False alarm = same rule on quiet window nights (< 0.1% out).
Go/no-go thresholds (author's, not from literature): |rho| >= 0.4; detection >= 50% at >= 2%; >= 50% of outage nights usable.

## Source of the method
The indicator ln(I/Ibar), the 30-night baseline, the one-third coverage rule and averaging EAGLE-I over night hours follow
Arora, Ceferino & Dobler (2026, npj Natural Hazards). The placebo band, detection/false-alarm rates, go/no-go test and
event windows are the author's design.
