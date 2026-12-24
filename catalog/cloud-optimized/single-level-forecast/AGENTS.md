# AGENTS.md: ERA5 surface forecast fields, native N320 grid

Store: `gs://gcp-public-data-arco-era5/co/single-level-forecast.zarr-v2`. ERA5 takes
precipitation, snowfall and radiation fluxes from short forecasts started at 06 and 18 UTC.
`time` is the start of the forecast and `step` the hours since then; `valid_time` (2-D, on
`time` and `step`) is the time each value applies to.

## One forecast at one point

```python
import numpy as np
import gcsfs  # noqa: F401  (xarray reads gs:// through it)
import xarray as xr
import zarr  # noqa: F401

ds = xr.open_zarr("gs://gcp-public-data-arco-era5/co/single-level-forecast.zarr-v2",
                  chunks=None, storage_options={"token": "anon"}, decode_timedelta=False)
lat, lon = np.radians(51.45), np.radians(-0.97)   # Reading, UK
glat, glon = np.radians(ds.latitude.values), np.radians(ds.longitude.values)
# Nearest point on the sphere: the largest cosine of the great-circle angle.
i = int(np.argmax(np.sin(glat) * np.sin(lat) + np.cos(glat) * np.cos(lat) * np.cos(glon - lon)))
tp = ds["tp"].isel(values=i).sel(time="2025-07-15T06:00") * 1000   # m to mm
print(ds.step.values.astype(int))
print(tp.values.round(2))
```

Output on 2026-12-24:

```text
[ 0  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18]
[0.   0.02 0.09 0.04 0.09 0.13 0.18 0.08 0.05 0.   0.   0.   0.   0.
 0.   0.01 0.01 0.   0.  ]
```

It reads 19 chunks: one per step.

## Quirks

- **The accumulation period is not documented here.** In the output above, `tp` falls from
  step 2 to step 3, so in this store it is not a running total since the start of the
  forecast. ARCO's README does not state the period, and this catalog has not confirmed it.
  Check ECMWF's [ERA5 data documentation](https://confluence.ecmwf.int/display/CKB/ERA5%3A+data+documentation)
  and compare with the analysis-ready `total_precipitation` before you sum steps.
- **`decode_timedelta=False` keeps `step` as plain hours** (0.0 to 18.0), as in the
  example. Without it, xarray may decode `step` to timedeltas.
- **`time` steps are 12 hours apart**, at 06 and 18 UTC. Selecting `time="2025-07-15T12:00"`
  raises a KeyError.
- **`ptype` is a code** from GRIB code table 4.201 (its `units` say so), not a quantity.
