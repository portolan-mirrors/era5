# ERA5 hourly, 137 model levels, 0.25 degree

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/analysis-ready/model-levels/collection.json) · [Source repository](https://github.com/portolan-mirrors/era5) · [Report a problem](https://github.com/portolan-mirrors/era5/issues) · [Hosting repository](https://source.coop/portolan-mirrors/era5)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the quirks of this store
> and a query that was run against it.

Hourly ERA5 upper-air variables on all 137 native model levels (hybrid sigma-pressure coordinates), regridded to a regular 0.25 degree grid. The Zarr store is [ar/model-level-1h-0p25deg.zarr-v1](https://github.com/google-research/arco-era5#025-model-level-data) in Google's public ARCO-ERA5 bucket, linked in place and read anonymously. The `zarr` asset opens it with xarray; [AGENTS.md](AGENTS.md) has the quirks and a worked query. Every chunk holds one time step of the whole globe, so the store suits reading maps, not long time series at one point.

![U component of wind, model level 79 (about 248 hPa), 2025-07-15 12:00 UTC](thumbnail.png)

## The store

| | |
|---|---|
| Store | [`ar/model-level-1h-0p25deg.zarr-v1`](https://github.com/google-research/arco-era5#025-model-level-data), Zarr v2, consolidated metadata |
| HTTPS | `https://storage.googleapis.com/gcp-public-data-arco-era5/ar/model-level-1h-0p25deg.zarr-v1` |
| Google Cloud | `gs://gcp-public-data-arco-era5/ar/model-level-1h-0p25deg.zarr-v1` (`storage_options={"token": "anon"}`) |
| Time range | 1940-01-01T00:00:00Z to 2026-09-30T23:00:00Z, hourly |
| Final ERA5 to | 2026-09-30 |
| Preliminary ERA5T to | 2026-08-31 |
| Grid | Regular latitude-longitude, 0.25 degree: 721 latitudes from 90 N to 90 S (north first) and 1440 longitudes from 0 to 359.75 E |
| Chunking | 14 variables: time 1, hybrid 18, latitude 721, longitude 1440 |
| Variables | 14 |
| Size | about 2.9 PB stored (estimated); 5.88 PB uncompressed, as the publisher states it |

These values come from the store's own metadata at the last sync and change with it.

## Which access pattern this store suits

Every array has a chunk length of 1 on `time`, and each chunk spans the whole globe.
Reading one level chunk of one time step of `u_component_of_wind` is one chunk read, about 53.3 MB. A full time step of `u_component_of_wind`, every level, is 8 chunks, about 426.2 MB. That makes the store good for maps: one time step of the globe, or a region at a time. It is poor for long time series at one point: a month of one level at one point reads 744 chunks, about 39.6 GB for `u_component_of_wind`, to keep 744 numbers.
For long point series, fetch the time-chunked ERA5 time series from the
[Copernicus Climate Data Store](https://cds.climate.copernicus.eu/), which needs an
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
| `divergence` | Divergence | s**-1 | time, hybrid, latitude, longitude |
| `fraction_of_cloud_cover` | Fraction of cloud cover | (0 - 1) | time, hybrid, latitude, longitude |
| `geopotential` | Geopotential | m**2 s**-2 | time, hybrid, latitude, longitude |
| `ozone_mass_mixing_ratio` | Ozone mass mixing ratio | kg kg**-1 | time, hybrid, latitude, longitude |
| `specific_cloud_ice_water_content` | Specific cloud ice water content | kg kg**-1 | time, hybrid, latitude, longitude |
| `specific_cloud_liquid_water_content` | Specific cloud liquid water content | kg kg**-1 | time, hybrid, latitude, longitude |
| `specific_humidity` | Specific humidity | kg kg**-1 | time, hybrid, latitude, longitude |
| `specific_rain_water_content` | Specific rain water content | kg kg**-1 | time, hybrid, latitude, longitude |
| `specific_snow_water_content` | Specific snow water content | kg kg**-1 | time, hybrid, latitude, longitude |
| `temperature` | Temperature | K | time, hybrid, latitude, longitude |
| `u_component_of_wind` | U component of wind | m s**-1 | time, hybrid, latitude, longitude |
| `v_component_of_wind` | V component of wind | m s**-1 | time, hybrid, latitude, longitude |
| `vertical_velocity` | Vertical velocity | Pa s**-1 | time, hybrid, latitude, longitude |
| `vorticity` | Vorticity (relative) | s**-1 | time, hybrid, latitude, longitude |

Units are written the way GRIB writes them: `m s**-1` is metres per second.

## License and attribution

ERA5 is released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode). Credit it as:

> Contains modified Copernicus Climate Change Service (C3S) information. ERA5 is produced by ECMWF for C3S; the ARCO-ERA5 Zarr conversion is by Google Research. Neither the European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains.

Cite the dataset:

- [Complete ERA5 global atmospheric reanalysis](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-complete), DOI [10.24381/cds.143582cf](https://doi.org/10.24381/cds.143582cf)

Before 2 July 2025 the Copernicus data stores licensed ERA5 under the
[Licence to use Copernicus Products](https://cds.climate.copernicus.eu/api/v2/terms/static/licence-to-use-copernicus-products.pdf). ECMWF [replaced it with CC BY
4.0](https://forum.ecmwf.int/t/cc-by-licence-to-replace-licence-to-use-copernicus-products-on-02-july-2025/13464) on that date. The ARCO-ERA5 README still points at the old licence.

## Where the data comes from

ECMWF produces ERA5 for the Copernicus Climate Change Service. Google Research converted it
to Zarr in [ARCO-ERA5](https://github.com/google-research/arco-era5) and serves the stores from the public bucket
`gcp-public-data-arco-era5`, which is not requester-pays. This catalog links the store in
place. It hosts only the metadata, the thumbnail and a small colour-mapped preview COG of
one field at one time (U component of wind, model level 79 (about 248 hPa), 2025-07-15 12:00 UTC).

## How this catalog stays current

A daily job reads this store's `.zattrs` and the checksum of its `.zmetadata`. When the time
range or the variables change, it rebuilds this collection and publishes the new metadata.
See the [catalog README](../../README.md#how-this-catalog-stays-current).
