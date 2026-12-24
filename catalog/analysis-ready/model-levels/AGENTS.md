# AGENTS.md: ERA5 hourly, 137 model levels, 0.25 degree

Store: `gs://gcp-public-data-arco-era5/ar/model-level-1h-0p25deg.zarr-v1`. Variables are in
`cube:variables` in [collection.json](collection.json) and in the
[README](README.md#variables).

## Read one level over a region

```python
import gcsfs  # noqa: F401  (xarray reads gs:// through it)
import xarray as xr
import zarr  # noqa: F401

ds = xr.open_zarr("gs://gcp-public-data-arco-era5/ar/model-level-1h-0p25deg.zarr-v1",
                  chunks=None, storage_options={"token": "anon"})
# Model level 79 is about 248 hPa over a 1013.25 hPa surface.
u = ds["u_component_of_wind"].sel(time="2025-07-15T12:00", hybrid=79)
jet = u.sel(latitude=slice(60, 20), longitude=slice(270, 330))  # North Atlantic, 90 W to 30 W
print(f"strongest westerly {float(jet.max()):.1f} m/s")
```

Output on 2026-12-24. The call reads one chunk: 18 levels of one hour.

```text
strongest westerly 67.9 m/s
```

## Quirks

- **`hybrid` is a level number, not a pressure.** Level 1 is the top of the atmosphere and
  137 the lowest. The pressure of level k is the mean of its two half levels, a + b times
  the surface pressure, with the 138 a and 138 b coefficients in the `GRIB_pv` attribute.
  `GRIB_pv` is on some variables only, for example `ds["divergence"].attrs["GRIB_pv"]`.
  ECMWF tabulates the levels in its
  [L137 model level definitions](https://confluence.ecmwf.int/display/UDOC/L137+model+level+definitions).
- **Chunks group 18 levels.** One level of one hour reads its whole 18-level chunk.
  A full 137-level profile at one point for one hour reads 8 chunks.
- **No surface pressure here.** To get the pressure on each level, take `surface_pressure`
  from [single-and-pressure-levels](../single-and-pressure-levels/AGENTS.md), on the same
  grid.
- **The source fields were spectral or Gaussian.** The `GRIB_gridType` attribute says
  which: `sh` (T639 spherical harmonics) for temperature, vorticity, divergence and
  vertical velocity, `reduced_gg` (N320) for humidity, cloud and ozone. `u_component_of_wind`,
  `v_component_of_wind` and `geopotential` carry no `GRIB_gridType`; ARCO does not say how it
  derived them. The native fields are in
  [model-level-wind](../../cloud-optimized/model-level-wind/AGENTS.md) and
  [model-level-moisture](../../cloud-optimized/model-level-moisture/AGENTS.md).
