# Pilot summary: can daily nighttime lights see reported power outages in Maricopa County?

*Exploratory pilot, December 2026. Prepared for discussion with my supervisor. Not peer reviewed; results are preliminary.*

## Why this pilot

County-level outage records (EAGLE-I) say how many customers lost power but not where. Nighttime satellite lights (NASA Black Marble, VIIRS VNP46A2, 500 m, daily) might show where. Before building any tract-level model, I ran a small first test: in Maricopa County, does a county-wide light-loss index track reported outages during the largest weather-linked outage events?

## What I did

- Chose the 8 largest weather-linked outage events in Maricopa County (2018-2022, peaks of about 28,000 to 80,000 customers) from a harmonized EAGLE-I and National Weather Service warning dataset.
- Pulled nightly VIIRS lights for about 60 days before to about a week after each event, through Google Earth Engine, for pixels that are lit in the county on normal nights.
- Built a county-wide light-loss index, ln(I / Ibar), against a baseline of the 30 most recent clear, no-outage nights (method adapted from Arora, Ceferino and Dobler, 2026).
- Compared it with the EAGLE-I outage share (customers out divided by 1,742,493 county customers), averaged over two windows: 21:00-04:00 and 00:30-02:30 local time (the satellite passes at about 01:30).
- Go/no-go thresholds were set in advance and are my own, not from the literature: rank correlation of at least 0.4, detection of at least 50% of nights with 2% or more of customers out, and at least half of outage nights having usable imagery.

## Results

| Item | EAGLE-I window 21:00-04:00 | EAGLE-I window 00:30-02:30 |
| --- | --- | --- |
| Usable nights (at least 1/3 of lit pixels with a valid reading) | 39 | 39 of 87 window nights; median coverage 21% |
| Rank correlation, outage share vs light loss | -0.17 (p = 0.31) | -0.14 (p = 0.40) |
| Outage nights (1% or more out) with usable imagery | 0 of 7 | 0 of 4 |
| Detection rate at 2% or more out | not testable | not testable |
| False-alarm rate on quiet nights | 8% | 8% |
| Noise on normal nights (5th percentile of the index) | -0.31 | -0.31 |
| Result under my thresholds | NO-GO | NO-GO |

**Reading the result**

1. **Clouds and quality blocked the test.** The ten nights with the largest reported outages had only 0% to 22% valid satellite coverage (33% needed). Monsoon outages coincide with cloud.
2. **The signal is small compared with the noise.** The largest outage share on any of those nights was 2.8% of county customers. As a rough back-of-envelope estimate, that would move the county-wide index by about 0.03, against normal night-to-night noise of about 0.3.
3. **Timing.** The largest event by peak customers (3 October 2022) is not among the top ten nights at the overpass window, which suggests much of it was restored before the satellite passed. This is an inference.

## What this does and does not show

**Shows:** with this data and a county-wide average, Maricopa’s monsoon outages cannot be tested. They are small, short and cloudy.

**Does not show:** that lights fail to dim locally; anything about tract-level accuracy; results for a lower brightness cutoff (produced but not recorded); that the satellite date labels match my assumption; or anything beyond 8 events in one county. The test was deliberately simple and is the hardest case for the method.

## Side finding: what drives Maricopa’s outage events

From the harmonized dataset, 149 events exceeded 1,000 customers (2015-2022): thunderstorm 92, heat 27, high wind 14, winter or freeze 9, heat plus thunderstorm 6, fire weather 1. About 77% occurred June to September. Thunderstorms produced the largest events (peak about 80,000 customers); heat-only events were common but small (peak about 5,800). A warning match is co-occurrence, not proof of cause, and EAGLE-I coverage grew over the period, so event counts per year are not a climate trend.

