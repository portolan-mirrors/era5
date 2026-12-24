# ERA5 hourly surface pressure and orography, spherical harmonics

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/single-level-surface/collection.json) · [Source repository](https://github.com/portolan-mirrors/era5) · [Report a problem](https://github.com/portolan-mirrors/era5/issues) · [Hosting repository](https://source.coop/portolan-mirrors/era5) · [AGENTS.md](AGENTS.md): quirks and a worked query

The two ERA5 single-level fields that ECMWF keeps in spectral form, the logarithm of surface pressure and the surface geopotential, as T639 spherical harmonic coefficients. Together with the model-level stores they define the pressure of every model level. The Zarr store is [co/single-level-surface.zarr-v2](https://github.com/google-research/arco-era5#single-level-surface) in Google's public ARCO-ERA5 bucket, linked in place and read anonymously. The `zarr` asset opens it with xarray; [AGENTS.md](AGENTS.md) has the quirks and a worked query. Every data chunk holds one time step of the whole globe, so the store suits reading maps, not long time series at one point.

![Surface pressure, from the logarithm of surface pressure, 2025-07-15 12:00 UTC](thumbnail.png)

## The store

| | |
|---|---|
| Store | [`co/single-level-surface.zarr-v2`](https://github.com/google-research/arco-era5#single-level-surface), Zarr v2, consolidated metadata |
| HTTPS | `https://storage.googleapis.com/gcp-public-data-arco-era5/co/single-level-surface.zarr-v2` |
| Google Cloud | `gs://gcp-public-data-arco-era5/co/single-level-surface.zarr-v2` (`storage_options={"token": "anon"}`) |
| Time range | 1940-01-01T00:00:00Z to 2026-11-30T23:00:00Z, hourly |
| Final ERA5 to | 2026-09-30 (later values are ERA5T and can still change) |
| Preliminary ERA5T to | 2026-11-30 |
| Grid | T639 spherical harmonic coefficients on one `values` dimension; not a grid |
| Chunking | 2 variables: time 1, values 410240 |
| Variables | 2 |
| Size | about 2.4 TB stored (estimated); 2.42 TB uncompressed, as the publisher states it |
| Licence | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode); [credit line](../../README.md#license-and-attribution) |
| Cite | [Complete ERA5 global atmospheric reanalysis](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-complete), DOI [10.24381/cds.143582cf](https://doi.org/10.24381/cds.143582cf) |

## Access pattern

Reading one time step of `lnsp` is one chunk read, about 1.6 MB. That makes the store good for maps: one time step of the globe, or a region at a time. It is poor for long time series at one point: a month at one grid point reads 744 chunks, about 1.2 GB for `lnsp`, to keep 744 numbers.

## Quickstart

Needs `xarray`, `zarr` and `gcsfs`. Reads the metadata and coordinates, no data.

```python
import gcsfs  # noqa: F401  (xarray reads gs:// through it)
import xarray as xr
import zarr  # noqa: F401

ds = xr.open_zarr("gs://gcp-public-data-arco-era5/co/single-level-surface.zarr-v2", chunks=None,
                  storage_options={"token": "anon"})
print(ds["lnsp"].dims, ds["lnsp"].attrs.get("units", "unspecified"))
```

```text
('time', 'values') ~
```

## Variables

| Variable | Long name | Units | Dimensions |
|---|---|---|---|
| `lnsp` | Logarithm of surface pressure | ~ | time, values |
| `z` | Geopotential | m**2 s**-2 | time, values |

[The catalog README](../../README.md) covers what is shared by every store: the update lag,
the licence history, provenance and the daily sync. This catalog hosts only the metadata,
the thumbnail and a colour-mapped preview COG of Surface pressure, from the logarithm of surface pressure, 2025-07-15 12:00 UTC.
