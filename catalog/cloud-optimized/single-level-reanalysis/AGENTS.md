# AGENTS.md: ERA5 hourly surface analysis fields, native N320 grid

Store: `gs://gcp-public-data-arco-era5/co/single-level-reanalysis.zarr-v2`. Variables use
ECMWF short names (`t2m`, `msl`, `tcwv`); `cube:variables` in
[collection.json](collection.json) gives each long name and unit.

## One day at the grid point nearest a place

```python
import numpy as np
import xarray as xr

ds = xr.open_zarr("gs://gcp-public-data-arco-era5/co/single-level-reanalysis.zarr-v2",
                  chunks=None, storage_options={"token": "anon"})
lat, lon = 51.45, -0.97 % 360          # Reading, UK; longitudes are 0 to 360
dlon = (ds.longitude.values - lon + 180) % 360 - 180
i = int(np.argmin((ds.latitude.values - lat) ** 2 + dlon ** 2))
print("nearest point", round(float(ds.latitude[i]), 3), round(float(ds.longitude[i]), 3))
t2m = ds["t2m"].isel(values=i).sel(time=slice("2025-07-15T00", "2025-07-15T23")) - 273.15
print(t2m.values.round(1))
```

Output on 2026-12-24:

```text
nearest point 51.569 359.167
[14.4 13.7 13.3 13.2 13.  13.7 14.9 16.3 17.6 19.  18.5 19.1 19.3 20.1
 21.  20.9 20.5 19.4 18.6 17.9 17.4 16.7 16.  15.5]
```

It reads the two coordinate arrays (542,080 values each) and 24 chunks.

## Quirks

- **No latitude or longitude dimensions.** Index points with `isel(values=...)`. The
  squared-degree distance above is good enough to pick the nearest point away from the
  poles; use a great-circle distance near them.
- **Scalar coordinates** `number`, `step`, `surface`, `depthBelowLandLayer` and
  `entireAtmosphere` are GRIB leftovers from cfgrib with one value each. Ignore them.
- **`p79.162` and `p80.162`** are named by GRIB parameter number, not short name. Their
  `GRIB_shortName` attributes are `vilwd` and `viiwd` (parameter ids 162079 and 162080),
  the vertical integrals of the divergence of cloud liquid and cloud frozen water flux.
- **`time` is labelled `initial time of forecast`** in the store's attributes, but these are
  analyses: `time` and `valid_time` are equal.

## Related collections

[single-and-pressure-levels](../../analysis-ready/single-and-pressure-levels/AGENTS.md) has
these fields regridded to 0.25 degree, under long names such as `2m_temperature`.
