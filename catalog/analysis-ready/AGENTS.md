# AGENTS.md: ERA5 analysis-ready stores

Both stores are on the same regular 0.25 degree grid and the same hourly time axis.

| You need | Open |
|---|---|
| Surface fields, or the 37 standard pressure levels | [single-and-pressure-levels](single-and-pressure-levels/AGENTS.md) |
| The native 137 model levels, for example for boundary-layer or stratosphere work | [model-levels](model-levels/AGENTS.md) |

The two stores join on `time`, `latitude` and `longitude`. To combine them, drop the
`level` dimension from the first, as the
[ARCO README](https://github.com/google-research/arco-era5#025-model-level-data) shows:

```python
import gcsfs  # noqa: F401  (xarray reads gs:// through it)
import xarray as xr
import zarr  # noqa: F401

opts = {"chunks": None, "storage_options": {"token": "anon"}}
ml = xr.open_zarr("gs://gcp-public-data-arco-era5/ar/model-level-1h-0p25deg.zarr-v1", **opts)
sl = xr.open_zarr("gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3", **opts)
both = xr.merge([ml, sl.drop_dims("level")], compat="override", join="override")
print(len(ml.data_vars), len(sl.drop_dims("level").data_vars), len(both.data_vars))
```

Output on 2026-12-24. No variable name is in both stores:

```text
14 262 276
```

Latitude is stored north first, so a latitude slice runs from north to south:
`slice(60, 20)`, not `slice(20, 60)`.
