# Historical New York precipitation

The second location comes from [Vega Datasets weather.csv](https://github.com/vega/vega-datasets/blob/a735a05fc80c88d30a3deed8496cd4e18025103c/data/weather.csv). The [catalog](https://github.com/vega/vega-datasets/blob/a735a05fc80c88d30a3deed8496cd4e18025103c/datapackage.json) attributes this instructional extract to NOAA Climate Data Online and lists it as a U.S. Government dataset under [other-pd](https://www.usa.gov/government-works).

Run `python3 -m the_eye.external runs/weather.csv` to download or verify the pinned snapshot. Preserve the retrieval log and keep the raw CSV outside Git. Existing copies must match the pinned digest.

- Cloud retrieval time was 2027-01-01 21:35:14 UTC. The Vega revision was `a735a05fc80c88d30a3deed8496cd4e18025103c`.
- The file contains 121,417 bytes. SHA-256 is `27219f1ca8dbd94c9b6f4b9f4f52ab2f1eb33dfdcf719cd9fc6481ed50b74549`. The catalog hash matches Git blob ID `0e7e853f4c5b67615da261d5d343824a43510f50`.
- Only the 1,461 New York observations enter the series. All 1,461 Seattle rows are excluded. New York covers 2012-01-01 through 2015-12-31 with zero missing days. The loader rejects invalid precipitation, gaps, duplicate dates and missing endpoints.
- The event is at least 1 mm total daily precipitation, including potential snow water equivalent. Vega's [conversion](https://github.com/vega/vega-datasets/blob/a735a05fc80c88d30a3deed8496cd4e18025103c/scripts/weather.py) divides NOAA PRCP by ten. The loader ignores weather categories and other measured variables.

This is a geographic check using the same years and provider as [Seattle](observations.md). Shared calendar and processing effects remain possible. Station identifiers, quality flags, reporting times and historical revisions are unavailable. Use retrospective language and state the assumed reporting lag. Prospective deployment requires timestamped records and separate verification.
