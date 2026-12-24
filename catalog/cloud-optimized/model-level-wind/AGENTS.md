# AGENTS.md: ERA5 model-level temperature, vorticity, divergence and vertical velocity

Store: `gs://gcp-public-data-arco-era5/co/model-level-wind.zarr-v2`. Four variables on 137
model levels: `t` (temperature), `vo` (relative vorticity), `d` (divergence) and `w`
(vertical velocity in Pa s**-1). All are T639 spherical harmonic coefficients.

## Global mean temperature on three levels

```python
import gcsfs  # noqa: F401  (xarray reads gs:// through it)
import xarray as xr
import zarr  # noqa: F401

ds = xr.open_zarr("gs://gcp-public-data-arco-era5/co/model-level-wind.zarr-v2",
                  chunks=None, storage_options={"token": "anon"})
t = ds["t"].sel(time="2025-07-15T12:00", hybrid=[1, 96, 137])
print((t.isel(values=0) - 273.15).values.round(2))  # coefficient 0 is the global mean
```

Output on 2026-12-24, for levels 1 (top), 96 (about 508 hPa) and 137 (lowest), in degrees C:

```text
[-87.26 -12.69  17.07]
```

It reads three chunks, one per level.

## Quirks

- **Coefficients, not grid values.** The layout and the transform are in
  [single-level-surface/AGENTS.md](../single-level-surface/AGENTS.md#quirks); they are the
  same here.
- **No winds.** u and v are not stored. They follow from `vo` and `d` through the stream
  function and velocity potential. The analysis-ready
  [model-levels](../../analysis-ready/model-levels/AGENTS.md) store has u and v on a grid.
- **One chunk per level per hour.** A full profile of one variable for one hour reads 137
  chunks.
- **Level pressures** come from the a and b coefficients in each variable's `GRIB_pv`
  attribute and the surface pressure in
  [single-level-surface](../single-level-surface/AGENTS.md).
