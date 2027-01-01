# Seattle daily precipitation

The first historical input is [Seattle weather](https://github.com/vega/vega-datasets/blob/a735a05fc80c88d30a3deed8496cd4e18025103c/data/seattle-weather.csv) from Vega Datasets. Its [metadata](https://github.com/vega/vega-datasets/blob/a735a05fc80c88d30a3deed8496cd4e18025103c/datapackage.json) attributes the data to NOAA National Climatic Data Center and lists the dataset as a U.S. Government work under [other-pd](https://www.usa.gov/government-works), intended for instructional use. The direct NOAA archive was inaccessible from this workspace. The extract does not identify a station or provide original quality flags.

Run `python3 -m the_eye.observations runs/seattle-weather.csv` to fetch the pinned snapshot or verify an existing copy. The importer refuses modified files and prints UTC retrieval time on download. Keep the CSV in ignored storage.

- Retrieved 2027-01-01 20:43:57 UTC by the Cloud clock from Vega revision `a735a05fc80c88d30a3deed8496cd4e18025103c`.
- SHA-256 `0845078a290b48e3149ab8639966824110a251db4e06fc144c06ebb534af23be`. The catalog hash matches Git blob ID `0f38b53bdc1c42c5e5d484f33b9d4d7b229e0e59`.
- The 1,461 consecutive dates span 2012-01-01 through 2015-12-31. Zero missing or excluded days. The importer rejects duplicate, out-of-order, truncated or missing dates and invalid precipitation.
- Label one means at least 1 mm total daily precipitation, which can include snow water equivalent. Vega's [conversion](https://github.com/vega/vega-datasets/blob/a735a05fc80c88d30a3deed8496cd4e18025103c/scripts/weather.py) divides NOAA PRCP by ten. The importer ignores the synthesized weather description and all other weather columns.

Treat results as retrospective. Original publication times, day boundaries and subsequent corrections are unknown. Any test that assumes yesterday's label is already available may overstate what was achievable in real time. Keep target-day observations out of forecast inputs and use a timestamped source before prospective deployment.
