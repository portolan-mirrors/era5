# ERA5 hourly surface analysis fields, native N320 grid

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/single-level-reanalysis/collection.json) · [Source repository](https://github.com/portolan-mirrors/era5) · [Report a problem](https://github.com/portolan-mirrors/era5/issues) · [Hosting repository](https://source.coop/portolan-mirrors/era5)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the quirks of this store
> and a query that was run against it.

Hourly ERA5 single-level analysis fields, such as 2 m temperature, mean sea level pressure, cloud cover, soil temperature and soil moisture, on the N320 reduced Gaussian grid ECMWF produces them on. The Zarr store is [co/single-level-reanalysis.zarr-v2](https://github.com/google-research/arco-era5#single-level-reanalysis) in Google's public ARCO-ERA5 bucket, linked in place and read anonymously. The `zarr` asset opens it with xarray; [AGENTS.md](AGENTS.md) has the quirks and a worked query. Every chunk holds one time step, so the store suits reading maps of the globe, not long time series at one point.

![Total column water vapour, 2025-07-15 12:00 UTC](thumbnail.png)

## The store

| | |
|---|---|
| Store | [`co/single-level-reanalysis.zarr-v2`](https://github.com/google-research/arco-era5#single-level-reanalysis), Zarr v2, consolidated metadata |
| HTTPS | `https://storage.googleapis.com/gcp-public-data-arco-era5/co/single-level-reanalysis.zarr-v2` |
| Google Cloud | `gs://gcp-public-data-arco-era5/co/single-level-reanalysis.zarr-v2` (`storage_options={"token": "anon"}`) |
| Time range | 1940-01-01T00:00:00Z to 2026-11-30T23:00:00Z, hourly |
| Final ERA5 to | 2026-09-30 |
| Preliminary ERA5T to | 2026-11-30 |
| Grid | ECMWF N320 reduced Gaussian grid, one `values` dimension with `latitude` and `longitude` coordinate arrays |
| Chunking | 38 variables: time 1, values 542080 |
| Variables | 38 |
| Size | about 25.3 TB stored (estimated); 60.9 TB uncompressed, as the publisher states it |

These values come from the store's own metadata at the last sync and change with it.

## Which access pattern this store suits

Every array has a chunk length of 1 on `time`, and each chunk spans the whole globe.
Reading one time step of one variable is one chunk read of about 1.2 MB for
the `tcwv` preview field. That makes the store good for maps: one hour of the globe, or a
region at a time. It is poor for long time series at one point: a month at one grid point
reads 744 whole chunks, about 904.9 MB for `tcwv`, to
keep 744 numbers. For long point series, fetch the time-chunked ERA5 time series
from the [Copernicus Climate Data Store](https://cds.climate.copernicus.eu/), which needs an
account, or read a short window here.

## Update lag

ARCO's documentation says the final ERA5 is "updated on a monthly cadence (on roughly the 9th
of each month) with a 3 month delay", and the preliminary ERA5T arrives "with approximately 1
week delay". The store's `.zattrs` records both ends: `valid_time_stop` for ERA5 and
`valid_time_stop_era5t` for ERA5T. ECMWF replaces ERA5T with final ERA5 once it is ready, so
values in the last three months can change. Source: [ARCO-ERA5 overview](https://github.com/google-research/arco-era5#overview).

## Variables

| Variable | Long name | Units | Dimensions |
|---|---|---|---|
| `cape` | Convective available potential energy | J kg**-1 | time, values |
| `d2m` | 2 metre dewpoint temperature | K | time, values |
| `hcc` | High cloud cover | (0 - 1) | time, values |
| `istl1` | Ice temperature layer 1 | K | time, values |
| `istl2` | Ice temperature layer 2 | K | time, values |
| `istl3` | Ice temperature layer 3 | K | time, values |
| `istl4` | Ice temperature layer 4 | K | time, values |
| `lcc` | Low cloud cover | (0 - 1) | time, values |
| `mcc` | Medium cloud cover | (0 - 1) | time, values |
| `msl` | Mean sea level pressure | Pa | time, values |
| `p79.162` | Vertical integral of divergence of cloud liquid water flux | kg m**-2 s**-1 | time, values |
| `p80.162` | Vertical integral of divergence of cloud frozen water flux | kg m**-2 s**-1 | time, values |
| `siconc` | Sea ice area fraction | (0 - 1) | time, values |
| `skt` | Skin temperature | K | time, values |
| `sp` | Surface pressure | Pa | time, values |
| `sst` | Sea surface temperature | K | time, values |
| `stl1` | Soil temperature level 1 | K | time, values |
| `stl2` | Soil temperature level 2 | K | time, values |
| `stl3` | Soil temperature level 3 | K | time, values |
| `stl4` | Soil temperature level 4 | K | time, values |
| `swvl1` | Volumetric soil water layer 1 | m**3 m**-3 | time, values |
| `swvl2` | Volumetric soil water layer 2 | m**3 m**-3 | time, values |
| `swvl3` | Volumetric soil water layer 3 | m**3 m**-3 | time, values |
| `swvl4` | Volumetric soil water layer 4 | m**3 m**-3 | time, values |
| `t2m` | 2 metre temperature | K | time, values |
| `tcc` | Total cloud cover | (0 - 1) | time, values |
| `tciw` | Total column cloud ice water | kg m**-2 | time, values |
| `tclw` | Total column cloud liquid water | kg m**-2 | time, values |
| `tcrw` | Total column rain water | kg m**-2 | time, values |
| `tcsw` | Total column snow water | kg m**-2 | time, values |
| `tcw` | Total column water | kg m**-2 | time, values |
| `tcwv` | Total column water vapour | kg m**-2 | time, values |
| `tsn` | Temperature of snow layer | K | time, values |
| `u10` | 10 metre U wind component | m s**-1 | time, values |
| `u100` | 100 metre U wind component | m s**-1 | time, values |
| `v10` | 10 metre V wind component | m s**-1 | time, values |
| `v100` | 100 metre V wind component | m s**-1 | time, values |
| `z` | Geopotential | m**2 s**-2 | time, values |

Units are written the way GRIB writes them: `m s**-1` is metres per second.

## License and attribution

ERA5 is released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode). Credit it as:

> Contains modified Copernicus Climate Change Service (C3S) information. ERA5 is produced by ECMWF for C3S; the ARCO-ERA5 Zarr conversion is by Google Research. Neither the European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains.

Cite the dataset:

- [ERA5 hourly data on single levels from 1940 to present](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels), DOI [10.24381/cds.adbb2d47](https://doi.org/10.24381/cds.adbb2d47)

Before 2 July 2025 the Copernicus data stores licensed ERA5 under the
[Licence to use Copernicus Products](https://cds.climate.copernicus.eu/api/v2/terms/static/licence-to-use-copernicus-products.pdf). ECMWF [replaced it with CC BY
4.0](https://forum.ecmwf.int/t/cc-by-licence-to-replace-licence-to-use-copernicus-products-on-02-july-2025/13464) on that date. The ARCO-ERA5 README still points at the old licence.

## Where the data comes from

ECMWF produces ERA5 for the Copernicus Climate Change Service. Google Research converted it
to Zarr in [ARCO-ERA5](https://github.com/google-research/arco-era5) and serves the stores from the public bucket
`gcp-public-data-arco-era5`, which is not requester-pays. This catalog links the store in
place. It hosts only the metadata, the thumbnail and a small colour-mapped preview COG of
one field at one time (Total column water vapour, 2025-07-15 12:00 UTC).

## How this catalog stays current

A daily job reads this store's `.zattrs` and the checksum of its `.zmetadata`. When the time
range or the variables change, it rebuilds this collection and publishes the new metadata.
See the [catalog README](../../README.md#how-this-catalog-stays-current).
