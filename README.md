# Maricopa County outage pilot: can daily VIIRS nighttime lights see reported outages?

**Status:** exploratory pilot, completed December 2026. Not peer reviewed. Results are preliminary.

## Question
County-level outage records (EAGLE-I) say *how many* customers lost power but not *where*. Nighttime satellite
lights (NASA Black Marble, VIIRS VNP46A2, 500 m, daily) might show *where*. Before building any tract-level model,
this pilot asks a first, deliberately simple question: **in Maricopa County, Arizona, does a county-wide
nighttime-light-loss index track EAGLE-I outage fractions during the largest weather-linked outage events?**

## Headline result
Under the go/no-go thresholds set in advance (my own, not from the literature), the pilot is a **NO-GO at county scale**:

| Check | Result |
|---|---|
| Events analysed | 8 largest weather-linked outage events, 2018-2022 |
| Usable nights (>= 1/3 of lit pixels with a valid reading) | 39 of 87 window nights; median coverage 21% |
| Outage nights with >= 1% of customers out that had usable imagery | 0 of 4 (overpass window) / 0 of 7 (21:00-04:00 window) |
| Rank correlation, outage share vs light loss | rho = -0.14 (p = 0.40, n = 39) |
| Noise on normal nights (5th percentile of ln(I/Ibar)) | -0.31 |

The main reason is **not** that lights stayed on during outages. On the nights with the largest reported outages the
satellite could see almost none of the county (coverage 0-22%), and the few usable nights had almost no outage.
Reported outage shares were small (at most about 3% of county customers on the top nights), far below the
night-to-night noise of the index. **This does not show the method cannot work**: the test is county-wide, crude,
and covers 8 events in one county. See `docs/pilot_findings.md` for what is and is not established.

## Side result: what causes Maricopa's outage events
From the harmonized EAGLE-I + NWS warning dataset (Saki et al., 2026), 149 events exceeded 1,000 customers (2015-2022):
thunderstorm 92, heat 27, high wind 14, winter/freeze 9, heat + thunderstorm 6, fire weather 1. About 77% occurred
June-September. Thunderstorms produced the largest events; heat-only events were common but small (peak about 5,800).
A warning match is co-occurrence, not proof of cause. See `docs/figures/events_by_hazard.png`.

## Repository layout
```
scripts/00_make_event_shortlist.py   candidate events from the harmonized dataset
scripts/01_gee_export_county_ntl.py  nightly VIIRS statistics via Google Earth Engine
scripts/01b_nasa_export_county_ntl.py  same, from NASA Earthdata (no Earth Engine; tested on synthetic tiles only)
scripts/02_feasibility_analysis.py   compare light loss with EAGLE-I; prints go/no-go
scripts/03_hazard_summary.py         outage events by warning type (table + figure)
notebooks/maricopa_pilot_colab.ipynb Colab notebook that runs steps 1-2
docs/                                findings, methods, related-work notes, figures, tables
data/README.md                       where to download inputs (no data is stored here)
```

## Reproduce
1. Download inputs listed in `data/README.md` (not included: size and licences).
2. `python scripts/00_make_event_shortlist.py --harmonized <harmonized csv>` -> `maricopa_event_shortlist.csv`
3. Run `notebooks/maricopa_pilot_colab.ipynb` in Google Colab (needs an Earth Engine project and the EAGLE-I files in Google Drive), or run `scripts/01_*.py` then `scripts/02_feasibility_analysis.py` locally.
4. `python scripts/03_hazard_summary.py --harmonized <harmonized csv> --outdir docs`

## Known limitations (short list)
Eight events, one county; county-wide index with no moonlight correction; lit-pixel mask instead of building footprints;
go/no-go thresholds are the author's; VNP46A2 date labelling not independently verified; EAGLE-I coverage was thinner
before about 2019. Details in `docs/methods.md` and `docs/pilot_findings.md`.

## AI assistance
The scripts and notebook were drafted with AI assistance (Claude, Anthropic) and then run, checked and edited by the author
(for example, the author corrected the raw EAGLE-I outage column name to `sum`). Review before reuse.

## Author and licence
[Your name, affiliation]. Licence: **not yet chosen** (add one before making the repository public).
