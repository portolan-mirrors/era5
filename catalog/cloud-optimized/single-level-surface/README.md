# ERA5 hourly surface pressure and orography, spherical harmonics

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/single-level-surface/collection.json) · [Source repository](https://github.com/portolan-mirrors/era5) · [Report a problem](https://github.com/portolan-mirrors/era5/issues) · [Hosting repository](https://source.coop/portolan-mirrors/era5)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the quirks of this store
> and a query that was run against it.

The two ERA5 single-level fields that ECMWF keeps in spectral form, the logarithm of surface pressure and the surface geopotential, as T639 spherical harmonic coefficients. Together with the model-level stores they define the pressure of every model level. The Zarr store is [co/single-level-surface.zarr-v2](https://github.com/google-research/arco-era5#single-level-surface) in Google's public ARCO-ERA5 bucket, linked in place and read anonymously. The `zarr` asset opens it with xarray; [AGENTS.md](AGENTS.md) has the quirks and a worked query. Every data chunk holds one time step of the whole globe, so the store suits reading maps, not long time series at one point.

![Surface pressure, from the logarithm of surface pressure, 2025-07-15 12:00 UTC](thumbnail.png)

## The store

| | |
|---|---|
| Store | [`co/single-level-surface.zarr-v2`](https://github.com/google-research/arco-era5#single-level-surface), Zarr v2, consolidated metadata |
| HTTPS | `https://storage.googleapis.com/gcp-public-data-arco-era5/co/single-level-surface.zarr-v2` |
| Google Cloud | `gs://gcp-public-data-arco-era5/co/single-level-surface.zarr-v2` (`storage_options={"token": "anon"}`) |
| Time range | 1940-01-01T00:00:00Z to 2026-11-30T23:00:00Z, hourly |
| Final ERA5 to | 2026-09-30 |
| Preliminary ERA5T to | 2026-11-30 |
| Grid | T639 spherical harmonic coefficients on one `values` dimension; not a grid |
| Chunking | 2 variables: time 1, values 410240 |
| Variables | 2 |
| Size | about 2.4 TB stored (estimated); 2.42 TB uncompressed, as the publisher states it |

These values come from the store's own metadata at the last sync and change with it.

## Which access pattern this store suits

Every data variable has a chunk length of 1 on `time`, and each chunk spans the whole globe.
Reading one time step of `lnsp` is one chunk read, about 1.6 MB. That makes the store good for maps: one time step of the globe, or a region at a time. It is poor for long time series at one point: a month at one grid point reads 744 chunks, about 1.2 GB for `lnsp`, to keep 744 numbers.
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

ds = xr.open_zarr("gs://gcp-public-data-arco-era5/co/single-level-surface.zarr-v2", chunks=None,
                  storage_options={"token": "anon"})
print(ds["lnsp"].dims, ds["lnsp"].attrs.get("units", "unspecified"))
```

```text
('time', 'values') ~
```

[AGENTS.md](AGENTS.md) has a worked query for this store, with its output.

## Variables

| Variable | Long name | Units | Dimensions |
|---|---|---|---|
| `lnsp` | Logarithm of surface pressure | ~ | time, values |
| `z` | Geopotential | m**2 s**-2 | time, values |

Units are written the way GRIB writes them: `m s**-1` is metres per second.

## License and attribution

ERA5 is released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode). Credit it as:

> Contains modified Copernicus Climate Change Service (C3S) information. ERA5 is produced by ECMWF for C3S; the ARCO-ERA5 Zarr conversion is by Google Research. Neither the European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains.

Cite the dataset:

- [Complete ERA5 global atmospheric reanalysis](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-complete), DOI [10.24381/cds.143582cf](https://doi.org/10.24381/cds.143582cf)

## Updates and provenance

ERA5T values, after the final ERA5 date in the table above, can still change. The
[catalog README](../../README.md#update-lag) gives ARCO's update cadence, the
[licence history](../../README.md#license-and-attribution) and how the
[daily sync](../../README.md#how-this-catalog-stays-current) keeps this page current, and
[where the data comes from](../../README.md#where-the-data-comes-from) names the producer
and the host.
Google Research's [ARCO-ERA5](https://github.com/google-research/arco-era5) serves the store; this catalog links it in place
and hosts only the metadata, the thumbnail and a colour-mapped preview COG of
Surface pressure, from the logarithm of surface pressure, 2025-07-15 12:00 UTC.
