# AGENTS.md: ERA5 hourly, surface and 37 pressure levels, 0.25 degree

Store: `gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3`, also at
`https://storage.googleapis.com/gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3`.
The variable list, with units and long names, is in `cube:variables` in
[collection.json](collection.json) and in the [README](README.md#variables).

## A month of 2 m temperature at one point

This is the query the catalog was built to answer. It reads 744 hourly chunks of the
global `2m_temperature` field, one per hour, and keeps one value from each:

```python
import gcsfs  # noqa: F401  (xarray reads gs:// through it)
import xarray as xr
import zarr  # noqa: F401

ds = xr.open_zarr(
    "gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3",
    chunks=None,  # lazy indexing; chunks={} builds a dask graph over 1.3 million steps
    storage_options={"token": "anon"},
)
t2m = ds["2m_temperature"].sel(time=slice("2025-07-01", "2025-07-31T23:00"))
# Reading, UK: 51.45 N, 0.97 W. ARCO longitudes run 0 to 359.75 east.
point = t2m.sel(latitude=51.45, longitude=-0.97 % 360, method="nearest").load() - 273.15
print(point.sizes["time"], float(point.latitude), float(point.longitude))
print(point.to_series().describe().round(2))
```

Output on 2026-12-24, in 22 s from an AWS us-west-2 machine:

```text
744 51.5 359.0
count    744.00
mean      19.32
std        4.04
min       10.23
25%       16.41
50%       18.98
75%       21.64
max       30.89
Name: 2m_temperature, dtype: float64
```

`method="nearest"` snaps to the 0.25 degree grid point, here 51.5 N, 1.0 W.

## Quirks

- **Surface and upper-air variables share one store.** Upper-air variables have a `level`
  dimension in hPa, ordered from 1 hPa to 1000 hPa. Surface variables have none. Select a
  level by value: `ds["temperature"].sel(level=500)`.
- **A pressure-level chunk holds all 37 levels.** Reading one level of one hour reads the
  whole chunk, which is 37 times the bytes of a surface chunk.
- **Fields that do not change, such as `land_sea_mask` and `geopotential_at_surface`,
  still have a `time` dimension** and a chunk per hour. Read them at any written hour, for
  example `ds["land_sea_mask"].sel(time="1940-01-01")`. Hours before 1940 read as NaN.
- **Accumulated variables** (units of `m` or `J m**-2`, such as `total_precipitation`) are
  totals over a period, not rates. ECMWF's
  [ERA5 data documentation](https://confluence.ecmwf.int/display/CKB/ERA5%3A+data+documentation)
  defines the periods.
- **Geopotential is not height.** Divide `geopotential` (m**2 s**-2) by 9.80665 to get
  geopotential height in metres.

## Related collections

[model-levels](../model-levels/AGENTS.md) has the same grid and times on 137 model levels.
[single-level-reanalysis](../../cloud-optimized/single-level-reanalysis/AGENTS.md) has many
of the same surface fields on the native grid.
