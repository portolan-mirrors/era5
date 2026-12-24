# ERA5 hourly model-level humidity, cloud and ozone, native N320 grid

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/model-level-moisture/collection.json) · [Source repository](https://github.com/portolan-mirrors/era5) · [Report a problem](https://github.com/portolan-mirrors/era5/issues) · [Hosting repository](https://source.coop/portolan-mirrors/era5) · [AGENTS.md](AGENTS.md): quirks and a worked query

ERA5 specific humidity, cloud fraction, cloud liquid and ice, rain, snow and ozone on all 137 model levels, on the N320 reduced Gaussian grid. The Zarr store is [co/model-level-moisture.zarr-v2](https://github.com/google-research/arco-era5#model-level-moisture) in Google's public ARCO-ERA5 bucket, linked in place and read anonymously. The `zarr` asset opens it with xarray; [AGENTS.md](AGENTS.md) has the quirks and a worked query. Every data chunk holds one time step of the whole globe, so the store suits reading maps, not long time series at one point.

![Specific humidity, model level 105 (about 693 hPa), 2025-07-15 12:00 UTC](thumbnail.png)

## The store

| | |
|---|---|
| Store | [`co/model-level-moisture.zarr-v2`](https://github.com/google-research/arco-era5#model-level-moisture), Zarr v2, consolidated metadata |
| HTTPS | `https://storage.googleapis.com/gcp-public-data-arco-era5/co/model-level-moisture.zarr-v2` |
| Google Cloud | `gs://gcp-public-data-arco-era5/co/model-level-moisture.zarr-v2` (`storage_options={"token": "anon"}`) |
| Time range | 1940-01-01T00:00:00Z to 2026-12-18T23:00:00Z, hourly |
| Final ERA5 to | 2026-09-30 (later values are ERA5T and can still change) |
| Preliminary ERA5T to | 2026-12-18 |
| Grid | ECMWF N320 reduced Gaussian grid, one `values` dimension with `latitude` and `longitude` coordinate arrays |
| Chunking | 7 variables: time 1, hybrid 1, values 542080 |
| Variables | 7 |
| Size | about 302.8 TB stored (estimated); 1.54 PB uncompressed, as the publisher states it |
| Licence | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode); [credit line](../../README.md#license-and-attribution) |
| Cite | [Complete ERA5 global atmospheric reanalysis](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-complete), DOI [10.24381/cds.143582cf](https://doi.org/10.24381/cds.143582cf) |

## Access pattern

Reading one level chunk of one time step of `q` is one chunk read, about 1.1 MB. A full time step of `q`, every level, is 137 chunks, about 154.0 MB. That makes the store good for maps: one time step of the globe, or a region at a time. It is poor for long time series at one point: a month of one level at one point reads 744 chunks, about 836.4 MB for `q`, to keep 744 numbers.

## Quickstart

Needs `xarray`, `zarr` and `gcsfs`. Reads the metadata and coordinates, no data.

```python
import gcsfs  # noqa: F401  (xarray reads gs:// through it)
import xarray as xr
import zarr  # noqa: F401

ds = xr.open_zarr("gs://gcp-public-data-arco-era5/co/model-level-moisture.zarr-v2", chunks=None,
                  storage_options={"token": "anon"})
print(ds["q"].dims, ds["q"].attrs.get("units", "unspecified"))
```

```text
('time', 'hybrid', 'values') kg kg**-1
```

## Variables

| Variable | Long name | Units | Dimensions |
|---|---|---|---|
| `cc` | Fraction of cloud cover | (0 - 1) | time, hybrid, values |
| `ciwc` | Specific cloud ice water content | kg kg**-1 | time, hybrid, values |
| `clwc` | Specific cloud liquid water content | kg kg**-1 | time, hybrid, values |
| `crwc` | Specific rain water content | kg kg**-1 | time, hybrid, values |
| `cswc` | Specific snow water content | kg kg**-1 | time, hybrid, values |
| `o3` | Ozone mass mixing ratio | kg kg**-1 | time, hybrid, values |
| `q` | Specific humidity | kg kg**-1 | time, hybrid, values |

[The catalog README](../../README.md) covers what is shared by every store: the update lag,
the licence history, provenance and the daily sync. This catalog hosts only the metadata,
the thumbnail and a colour-mapped preview COG of Specific humidity, model level 105 (about 693 hPa), 2025-07-15 12:00 UTC.
