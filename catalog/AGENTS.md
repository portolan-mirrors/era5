# AGENTS.md: ERA5 reanalysis, ARCO-ERA5 Zarr stores

Every claim here is quoted from a source or was measured from the stores. The published
root is `https://data.source.coop/portolan-mirrors/era5/catalog.json`.

## What this catalog holds

Seven collections, one per Zarr store in Google's public bucket `gcp-public-data-arco-era5`.
The catalog hosts no ERA5 bytes. Each collection's `zarr` asset links the store in place.

- `analysis-ready/` (bucket prefix `ar/`): regular 0.25 degree grid. Start here.
  - [single-and-pressure-levels](analysis-ready/single-and-pressure-levels/AGENTS.md): surface
    variables and 37 pressure levels in one store.
  - [model-levels](analysis-ready/model-levels/AGENTS.md): the 137 native model levels.
- `cloud-optimized/` (bucket prefix `co/`): ECMWF's native grids, for users who do their own
  interpolation. Two of the five stores hold spherical harmonic coefficients, not grid values.

Pick a store with [analysis-ready/AGENTS.md](analysis-ready/AGENTS.md) or
[cloud-optimized/AGENTS.md](cloud-optimized/AGENTS.md).

## How to read it

Find a store through the STAC and open it with the asset's own `xarray:open_kwargs`. This
needs `xarray`, `zarr`, `fsspec` and `aiohttp`. It reads only the consolidated metadata:

```python
import json
import urllib.request

import aiohttp  # noqa: F401  (fsspec reads https:// through it)
import fsspec  # noqa: F401
import xarray as xr
import zarr  # noqa: F401

base = "https://data.source.coop/portolan-mirrors/era5"
url = f"{base}/analysis-ready/single-and-pressure-levels/collection.json"
coll = json.load(urllib.request.urlopen(url))
asset = coll["assets"]["zarr"]
ds = xr.open_dataset(asset["href"], **asset["xarray:open_kwargs"])
print(ds.attrs["valid_time_start"], ds.sizes["level"], len(ds.data_vars))
```

```text
1940-01-01 37 273
```

The `gs://` form in each asset's `alternate.gs.href` works the same with `gcsfs` and
`storage_options={"token": "anon"}`.

## Quirks that apply to every store

- **Open with `chunks=None`.** Every data variable has a chunk length of 1 on `time` (the
  coordinate arrays are chunked differently), and the time
  axis has 1,323,648 hourly entries (110,304 forecast starts in `single-level-forecast`).
  A full time step is 1 chunk for a surface variable, but 8 to 137 chunks for a
  model-level variable and 19 for a forecast variable. `chunks={}` builds a dask graph with a task per chunk
  before it reads anything, which on these stores means over a million tasks.
- **The time axis runs to the end of 2050.** ARCO allocates the whole axis up front. Steps
  after the later of the store's `valid_time_stop` and `valid_time_stop_era5t` attributes
  are unwritten and read as NaN. Which one is later differs from store to store and from
  month to month; each collection README shows both. Slice with both:
  `stop = max(ds.attrs["valid_time_stop"], ds.attrs["valid_time_stop_era5t"])`, then
  `ds.sel(time=slice(ds.attrs["valid_time_start"], stop + "T23:00"))`.
- **Recent data are preliminary.** Times after `valid_time_stop` are ERA5T. ARCO's README
  says ERA5T comes "with approximately 1 week delay" and final ERA5 "with a 3 month delay".
  ECMWF overwrites ERA5T with final ERA5, so the last three months can change.
- **Longitudes run eastward from 0.** Convert a western longitude with `lon % 360`. The
  regular 0.25 degree stores end at 359.75. In the N320 stores each row of the flattened
  `values` restarts at 0 with its own spacing and end point; the largest longitude, on
  the densest rows, is 359.71875. The T639 stores have no `longitude` at all:
  synthesise a grid from the coefficients first (see the cloud-optimized guide).
- **No CORS.** The bucket sends no `Access-Control-Allow-Origin` header, so a browser cannot
  read the stores. Python, R and command-line clients are not affected.
- **Units are GRIB strings**, such as `m s**-1` and `(0 - 1)`, in each variable's `units`
  attribute and in `cube:variables`.

## Join keys

The analysis-ready stores share the same `time`, `latitude` and `longitude` coordinates, so
they align with `xarray.merge`. The ARCO README merges `model-levels` with the surface
variables of `single-and-pressure-levels` that way.

In the cloud-optimized stores, `time` is the analysis time in every store except
`single-level-forecast`, where it is the forecast initialisation (06 or 18 UTC) and each
value applies at `valid_time` = `time` + `step`. Join a forecast to the hourly stores on
`valid_time`, after you choose one step for each hour. The `values` index is a grid point
in the N320 stores and a spherical harmonic coefficient in the T639 stores: the two never
join.

## What is missing

ERA5-Land is not in ARCO-ERA5. ECMWF's own
[ERA5-Land ARCO Zarr](https://confluence.ecmwf.int/spaces/CKB/pages/536218894/ERA5-Land+hourly+Analysis+Ready+Cloud+Optimised+ARCO+data+on+single+levels+from+1950+to+present+Product+User+Guide+PUG) needs a Climate Data Store account and API key. The catalog README lists the bucket's other stores that are
left out, and why.
