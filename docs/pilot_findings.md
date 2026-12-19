# Pilot findings (December 2026)

## 1. What was tested
Whether a simple county-wide light-loss index from daily VIIRS Black Marble imagery tracks EAGLE-I reported outage
fractions in Maricopa County during the 8 largest weather-linked outage events (2018-2022, from the harmonized
EAGLE-I + NWS dataset). Methods and parameters: `methods.md`.

## 2. Setup checks
- Raw EAGLE-I timestamps are UTC: the first record above 5,000 customers out on 3-4 Oct 2022 was 23:15 UTC, consistent with the harmonized file's 22:00 UTC event start.
- County customer total (MCC.csv): 1,742,493.
- Raw EAGLE-I files store the outage count in a column named `sum`.

## 3. Results

### Run A - EAGLE-I averaged 21:00-04:00 local
| Item | Value |
|---|---|
| Placebo noise, 5th percentile of ln(I/Ibar) | -0.306 (n = 240 baseline nights) |
| Spearman rho (outage share vs ln(I/Ibar)) | -0.17 (p = 0.306, n = 39) |
| Detection rate, nights with >= 2% / >= 5% out | n/a (no usable nights) |
| False-alarm rate on quiet window nights | 8% (n = 38) |
| Outage nights (>= 1% out) with usable imagery | 0% (n = 7) |
| Result | NO-GO |

### Run B - EAGLE-I averaged 00:30-02:30 local (around the ~01:30 pass)
| Item | Value |
|---|---|
| Window nights with satellite rows / usable | 87 / 39; median coverage 21% |
| Spearman rho | -0.14 (p = 0.402, n = 39) |
| Detection rate | n/a |
| False-alarm rate on quiet window nights | 8% (n = 38) |
| Outage nights (>= 1% out) with usable imagery | 0% (n = 4) |
| Result | NO-GO |

Top nights by reported outage share in Run B (cov = share of baseline-lit pixels with a valid reading; usable needs cov >= 0.33):

| Event | Date | Outage share | cov | usable |
|---|---|---|---|---|
| 45911 | 2021-08-17 | 0.028 | 0.041 | no |
| 35782 | 2018-07-09 | 0.023 | 0.054 | no |
| 49082 | 2022-07-18 | 0.014 | 0.000 | no |
| 35782 | 2018-07-10 | 0.012 | 0.216 | no |
| 36011 | 2018-08-09 | 0.010 | 0.001 | no |
| 42568 | 2020-08-21 | 0.008 | 0.008 | no |
| 35958 | 2018-07-31 | 0.008 | 0.000 | no |
| 36011 | 2018-08-10 | 0.007 | 0.194 | no |
| 36011 | 2018-08-13 | 0.006 | 0.086 | no |
| 36011 | 2018-08-11 | 0.005 | 0.001 | no |

The first-run scatter plot (`feasibility_scatter.png`, from the Colab run) is not stored here; add it to `docs/figures/`.

## 4. Interpretation (author's reading, with the AI assistant)
1. **Clouds/quality, not dark lights, blocked the test.** Every one of the ten largest outage nights had coverage between 0% and 22%. Monsoon outages coincide with cloud.
2. **The signal is small relative to the noise.** The largest outage share on any top-10 night was 2.8%. For small outage shares f, a rough expectation is a drop in the county mean of about -f in log terms (back-of-envelope: assumes affected areas are average-lit and go fully dark; real drops are smaller). That is about -0.03 against a noise level of -0.31.
3. **Timing.** The largest event by peak customers (3 Oct 2022) does not appear among the top-10 nights in the 00:30-02:30 window, which suggests much of it was restored before the pass (inference; check the per-event table).
4. This is consistent with the literature's warning that outage detection from daily NTL is weak at low outage shares (see `related_work_notes.md`), but this pilot was too small to quantify that.

## 5. What this pilot does NOT establish
- That lights do not dim at neighbourhood scale. The county-wide mean hides localized dimming; a map check and a sub-county analysis were planned but not completed.
- Results for the lower lit-pixel threshold (0.1 nW/cm2/sr). The file was produced but its results were not recorded here.
- The date convention of VNP46A2 nights (assumed: night labelled by the local date of the following morning).
- Any tract-level accuracy. No tract-level ground truth was used.

## 6. Outage events by warning type (Maricopa, 2015-2022, events >= 1,000 customers)
See `tables/events_by_hazard.csv`, `tables/events_by_month.csv`, `figures/events_by_hazard.png`.
Caveats: only outages overlapping an NWS warning are included; a match is not proof of cause; EAGLE-I coverage grew over the period, so yearly counts (9 in 2015 to 28 in 2022) are not a climate trend.

## 7. Decisions and open options (as of this writing)
- Satellite detection of Maricopa monsoon outages is not the headline deliverable for now.
- Options under discussion: (a) a hazard-by-hazard, data-driven characterization of extreme-weather outages in the Phoenix area linked to climate projections (SRP research gaps 24 and 27); (b) proving the satellite method where outages are large (for example Hurricane Michael, Bay County, Florida) and treating Maricopa limits as a finding; (c) both, in stages.
- Before choosing, complete the literature search (`related_work_notes.md`) and discuss scope with the supervisor.
