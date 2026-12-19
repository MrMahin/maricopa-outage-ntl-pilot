# Data (not stored in this repository)

| Dataset | Where to get it | Notes |
|---|---|---|
| EAGLE-I yearly outage files and `MCC.csv` | EAGLE-I data page (eagle-i.doe.gov listing) / figshare DOI 10.6084/m9.figshare.24237376 | Raw files use columns `fips_code`, `sum`, `run_start_time`. Needed years for this pilot: 2018, 2020, 2021, 2022. |
| Harmonized EAGLE-I + NWS warnings | Zenodo DOI 10.5281/zenodo.22651795 (Saki et al. 2026) | File `Eagle_I_US_2024_with_VTEC_Updated.csv`. The file I used ends in early January 2023 although the title says 2024. **Check the Zenodo licence before redistributing any derived event table.** |
| VNP46A2 nighttime lights | Earth Engine `NASA/VIIRS/002/VNP46A2`, or NASA LAADS DAAC / `earthaccess` | Free; Earth Engine needs a registered Cloud project. |

Never commit credentials, Earth Engine tokens, or large data files.
