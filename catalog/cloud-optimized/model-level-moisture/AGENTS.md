# AGENTS.md: ERA5 model-level humidity, cloud and ozone, native N320 grid

Store: `gs://gcp-public-data-arco-era5/co/model-level-moisture.zarr-v2`. Seven variables on
137 model levels, on the N320 reduced Gaussian grid: `q`, `cc`, `clwc`, `ciwc`, `crwc`,
`cswc` and `o3`. `cube:variables` in [collection.json](collection.json) has their long names
and units.

## A humidity profile at one point

```python
import numpy as np
import gcsfs  # noqa: F401  (xarray reads gs:// through it)
import xarray as xr
import zarr  # noqa: F401

ds = xr.open_zarr("gs://gcp-public-data-arco-era5/co/model-level-moisture.zarr-v2",
                  chunks=None, storage_options={"token": "anon"})
lat, lon = np.radians(51.45), np.radians(-0.97)   # Reading, UK
glat, glon = np.radians(ds.latitude.values), np.radians(ds.longitude.values)
# Nearest point on the sphere: the largest cosine of the great-circle angle.
i = int(np.argmax(np.sin(glat) * np.sin(lat) + np.cos(glat) * np.cos(lat) * np.cos(glon - lon)))
q = ds["q"].isel(values=i).sel(time="2025-07-15T12:00", hybrid=slice(100, 137)) * 1000
print(q.sizes["hybrid"], q.values[[0, -1]].round(2))  # g/kg at levels 100 and 137
```

Output on 2026-12-24:

```text
38 [0.93 7.78]
```

It reads 38 chunks, one per level.

## Quirks

- **One chunk per level per hour**, each holding the whole globe. A profile is many reads.
- **Level 137 is the lowest**, next to the ground. Level pressures come from `GRIB_pv` and
  the surface pressure in [single-level-surface](../single-level-surface/AGENTS.md).
- **Same grid as** [single-level-reanalysis](../single-level-reanalysis/AGENTS.md): the
  `values` index of a point is the same in both stores.
