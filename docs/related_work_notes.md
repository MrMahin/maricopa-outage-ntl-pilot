# Related-work notes (working notes, not a systematic review)

A systematic search (Scopus, Web of Science, Google Scholar) has **not** been done. "Verification" = how much of each item was actually read.

| Work | What it does (short) | Verification |
|---|---|---|
| Arora, Ceferino & Dobler (2026), npj Natural Hazards | Two-stage ML from daily NTL decay to county outage fraction, trained on EAGLE-I (4 hurricanes); tests on Humboldt PSPS, Fiona, two earthquakes; data/code on DesignSafe (10.17603/ds2-a8cv-yc65) | Read in full, plus README |
| Shah et al. (2023), Environ. Res.: Infrastructure & Sustainability (LBNL) | Pixel-level NTL outage detection for Winter Storm Uri, aggregated to block groups; threshold calibrated on county outage data; validated against Austin ZIP data and Houston voltage-sensor data; dataset released | Read in full (eScholarship copy) |
| Harris County Uri study (2026, IJGI): what daily NTL can and cannot show | Tract-level daily NTL analysis with simulations; states tract-level outage records were unavailable | Abstract/snippet only |
| Houston outage vulnerability report/dissertation (ORNL/UTK) | MaxEnt outage likelihood at census block/tract from NTL-derived outages plus vulnerability clustering | Abstract only (full text blocked) |
| Hu et al. (2024), IJDRR | Tract-level light loss for the 2021 Texas winter storm | Snippet only |
| GeoOutageKG / GeoOutageBench (arXiv 2025-2026) | Knowledge graph linking Black Marble imagery, NTL-derived outage severity maps and EAGLE-I; sampled for Florida | Read (fetched) |
| Brelsford et al. (2024), Sci. Data | The EAGLE-I county outage dataset 2014-2022 | Cited; files used |
| Saki, Sofia, Kar & Anagnostou (2026), Sci. Data | County-hour outages linked to NWS warnings, 2015-2022 in the file used (title says 2024) | Read in full; file inspected |
| She, Adetola & Yun (2025), IEEE Data Descriptions (USECPO) | EAGLE-I outages linked to DOE-417 disturbances; transmission-event scope | Read in full |

## Open questions for the literature search
- Is there any NTL outage study for Arizona or for arid, monsoon-driven outages?
- Has anyone quantified detection limits (minimum detectable outage share by spatial unit) with real utility ground truth?
- Is there climate-conditioned outage-risk work for desert utilities?
Do not claim novelty until these are checked.
