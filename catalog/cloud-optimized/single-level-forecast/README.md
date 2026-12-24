# ERA5 surface forecast fields (precipitation, radiation, snow), native N320 grid

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/single-level-forecast/collection.json) · [Source repository](https://github.com/portolan-mirrors/era5) · [Report a problem](https://github.com/portolan-mirrors/era5/issues) · [Hosting repository](https://source.coop/portolan-mirrors/era5)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the quirks of this store
> and a query that was run against it.

ERA5 single-level fields that come from the short forecasts ERA5 runs twice a day, at 06 and 18 UTC: accumulated precipitation and snowfall, radiation fluxes and snow depth, at forecast steps 0 to 18 hours, on the N320 reduced Gaussian grid. The Zarr store is [co/single-level-forecast.zarr-v2](https://github.com/google-research/arco-era5#single-level-forecast) in Google's public ARCO-ERA5 bucket, linked in place and read anonymously. The `zarr` asset opens it with xarray; [AGENTS.md](AGENTS.md) has the quirks and a worked query. Every data chunk holds one time step of the whole globe, so the store suits reading maps, not long time series at one point.

![Total precipitation, 6 h forecast from 2025-07-15 06:00 UTC](thumbnail.png)

## The store

| | |
|---|---|
| Store | [`co/single-level-forecast.zarr-v2`](https://github.com/google-research/arco-era5#single-level-forecast), Zarr v2, consolidated metadata |
| HTTPS | `https://storage.googleapis.com/gcp-public-data-arco-era5/co/single-level-forecast.zarr-v2` |
| Google Cloud | `gs://gcp-public-data-arco-era5/co/single-level-forecast.zarr-v2` (`storage_options={"token": "anon"}`) |
| Time range | 1940-01-01T06:00:00Z to 2026-11-30T18:00:00Z, forecasts from 06 and 18 UTC, steps 0 to 18 h |
| Final ERA5 to | 2026-09-30 |
| Preliminary ERA5T to | 2026-11-30 |
| Grid | ECMWF N320 reduced Gaussian grid, one `values` dimension with `latitude` and `longitude` coordinate arrays |
| Chunking | 21 variables: time 1, step 1, values 542080 |
| Variables | 21 |
| Size | about 11.3 TB stored (estimated); 53.2 TB uncompressed, as the publisher states it |

These values come from the store's own metadata at the last sync and change with it.

## Which access pattern this store suits

Every data variable has a chunk length of 1 on `time`, and each chunk spans the whole globe.
Reading one forecast step of one time step of `tp` is one chunk read, about 673.3 kB. A full time step of `tp`, every step, is 19 chunks, about 12.8 MB. That makes the store good for maps: one time step of the globe, or a region at a time. It is poor for long time series at one point: a month of one forecast step at one point reads 62 chunks, about 41.7 MB for `tp`, to keep 62 numbers.
For long point series, fetch the time-chunked ERA5 time series from the
[Copernicus Climate Data Store](https://cds.climate.copernicus.eu/), which needs an
account, or read a short window here.

## Quickstart

Needs `xarray`, `zarr` and `gcsfs`. It prints one variable's dimensions and units and
reads no meteorological data: opening reads the consolidated metadata and the coordinate
arrays.

```python
import gcsfs  # noqa: F401  (xarray reads gs:// through it)
import xarray as xr
import zarr  # noqa: F401

ds = xr.open_zarr("gs://gcp-public-data-arco-era5/co/single-level-forecast.zarr-v2", chunks=None,
                  storage_options={"token": "anon"}, decode_timedelta=False)
print(ds["tp"].dims, ds["tp"].attrs.get("units", "unspecified"))
```

```text
('time', 'step', 'values') m
```

[AGENTS.md](AGENTS.md) has a worked query for this store, with its output.

## Variables

| Variable | Long name | Units | Dimensions |
|---|---|---|---|
| `cp` | Convective precipitation | m | time, step, values |
| `crr` | Convective rain rate | kg m**-2 s**-1 | time, step, values |
| `csf` | Convective snowfall | m of water equivalent | time, step, values |
| `csfr` | Convective snowfall rate water equivalent | kg m**-2 s**-1 | time, step, values |
| `es` | Snow evaporation | m of water equivalent | time, step, values |
| `gwd` | Gravity wave dissipation | J m**-2 | time, step, values |
| `lsf` | Large-scale snowfall | m of water equivalent | time, step, values |
| `lsp` | Large-scale precipitation | m | time, step, values |
| `lspf` | Large-scale precipitation fraction | s | time, step, values |
| `lsrr` | Large scale rain rate | kg m**-2 s**-1 | time, step, values |
| `lssfr` | Large scale snowfall rate water equivalent | kg m**-2 s**-1 | time, step, values |
| `ptype` | Precipitation type | code table (4.201) | time, step, values |
| `rsn` | Snow density | kg m**-3 | time, step, values |
| `sd` | Snow depth | m of water equivalent | time, step, values |
| `sf` | Snowfall | m of water equivalent | time, step, values |
| `smlt` | Snowmelt | m of water equivalent | time, step, values |
| `ssrd` | Surface short-wave (solar) radiation downwards | J m**-2 | time, step, values |
| `str` | Surface net long-wave (thermal) radiation | J m**-2 | time, step, values |
| `strd` | Surface long-wave (thermal) radiation downwards | J m**-2 | time, step, values |
| `tp` | Total precipitation | m | time, step, values |
| `ttr` | Top net long-wave (thermal) radiation | J m**-2 | time, step, values |

Units are written the way GRIB writes them: `m s**-1` is metres per second.

## License and attribution

ERA5 is released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode). Credit it as:

> Contains modified Copernicus Climate Change Service (C3S) information. ERA5 is produced by ECMWF for C3S; the ARCO-ERA5 Zarr conversion is by Google Research. Neither the European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains.

Cite the dataset:

- [ERA5 hourly data on single levels from 1940 to present](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels), DOI [10.24381/cds.adbb2d47](https://doi.org/10.24381/cds.adbb2d47)

## Updates and provenance

ERA5T values, after the final ERA5 date in the table above, can still change. The
[catalog README](../../README.md#update-lag) gives ARCO's update cadence, the
[licence history](../../README.md#license-and-attribution) and how the
[daily sync](../../README.md#how-this-catalog-stays-current) keeps this page current, and
[where the data comes from](../../README.md#where-the-data-comes-from) names the producer
and the host.
Google Research's [ARCO-ERA5](https://github.com/google-research/arco-era5) serves the store; this catalog links it in place
and hosts only the metadata, the thumbnail and a colour-mapped preview COG of
Total precipitation, 6 h forecast from 2025-07-15 06:00 UTC.
