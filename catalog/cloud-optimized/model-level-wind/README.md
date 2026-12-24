# ERA5 hourly model-level temperature, vorticity, divergence and vertical velocity, spherical harmonics

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/model-level-wind/collection.json) · [Source repository](https://github.com/portolan-mirrors/era5) · [Report a problem](https://github.com/portolan-mirrors/era5/issues) · [Hosting repository](https://source.coop/portolan-mirrors/era5) · [AGENTS.md](AGENTS.md): quirks and a worked query

ERA5 temperature, relative vorticity, divergence and vertical velocity on all 137 model levels, as T639 spherical harmonic coefficients, the form the ECMWF model computes them in. The Zarr store is [co/model-level-wind.zarr-v2](https://github.com/google-research/arco-era5#model-level-wind) in Google's public ARCO-ERA5 bucket, linked in place and read anonymously. The `zarr` asset opens it with xarray; [AGENTS.md](AGENTS.md) has the quirks and a worked query. Every data chunk holds one time step of the whole globe, so the store suits reading maps, not long time series at one point.

![Vorticity (relative), model level 96 (about 508 hPa), 2025-07-15 12:00 UTC](thumbnail.png)

## The store

| | |
|---|---|
| Store | [`co/model-level-wind.zarr-v2`](https://github.com/google-research/arco-era5#model-level-wind), Zarr v2, consolidated metadata |
| HTTPS | `https://storage.googleapis.com/gcp-public-data-arco-era5/co/model-level-wind.zarr-v2` |
| Google Cloud | `gs://gcp-public-data-arco-era5/co/model-level-wind.zarr-v2` (`storage_options={"token": "anon"}`) |
| Time range | 1940-01-01T00:00:00Z to 2026-12-18T23:00:00Z, hourly |
| Final ERA5 to | 2026-09-30 (later values are ERA5T and can still change) |
| Preliminary ERA5T to | 2026-12-18 |
| Grid | T639 spherical harmonic coefficients on one `values` dimension; not a grid |
| Chunking | 4 variables: time 1, hybrid 1, values 410240 |
| Variables | 4 |
| Size | about 650.7 TB stored (estimated); 664 TB uncompressed, as the publisher states it |
| Licence | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode); [credit line](../../README.md#license-and-attribution) |
| Cite | [Complete ERA5 global atmospheric reanalysis](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-complete), DOI [10.24381/cds.143582cf](https://doi.org/10.24381/cds.143582cf) |

## Access pattern

Reading one level chunk of one time step of `vo` is one chunk read, about 1.6 MB. A full time step of `vo`, every level, is 137 chunks, about 213.1 MB. That makes the store good for maps: one time step of the globe, or a region at a time. It is poor for long time series at one point: a month of one level at one point reads 744 chunks, about 1.2 GB for `vo`, to keep 744 numbers.

## Quickstart

Needs `xarray`, `zarr` and `gcsfs`. Reads the metadata and coordinates, no data.

```python
import gcsfs  # noqa: F401  (xarray reads gs:// through it)
import xarray as xr
import zarr  # noqa: F401

ds = xr.open_zarr("gs://gcp-public-data-arco-era5/co/model-level-wind.zarr-v2", chunks=None,
                  storage_options={"token": "anon"})
print(ds["vo"].dims, ds["vo"].attrs.get("units", "unspecified"))
```

```text
('time', 'hybrid', 'values') s**-1
```

## Variables

| Variable | Long name | Units | Dimensions |
|---|---|---|---|
| `d` | Divergence | s**-1 | time, hybrid, values |
| `t` | Temperature | K | time, hybrid, values |
| `vo` | Vorticity (relative) | s**-1 | time, hybrid, values |
| `w` | Vertical velocity | Pa s**-1 | time, hybrid, values |

[The catalog README](../../README.md) covers what is shared by every store: the update lag,
the licence history, provenance and the daily sync. This catalog hosts only the metadata,
the thumbnail and a colour-mapped preview COG of Vorticity (relative), model level 96 (about 508 hPa), 2025-07-15 12:00 UTC.
