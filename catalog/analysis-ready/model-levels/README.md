# ERA5 hourly, 137 model levels, 0.25 degree

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/analysis-ready/model-levels/collection.json) · [Source repository](https://github.com/portolan-mirrors/era5) · [Report a problem](https://github.com/portolan-mirrors/era5/issues) · [Hosting repository](https://source.coop/portolan-mirrors/era5) · [AGENTS.md](AGENTS.md): quirks and a worked query

Hourly ERA5 upper-air variables on all 137 native model levels (hybrid sigma-pressure coordinates), regridded to a regular 0.25 degree grid.

![U component of wind, model level 79 (about 248 hPa), 2025-07-15 12:00 UTC](thumbnail.png)

## The store

| | |
|---|---|
| Store | [`ar/model-level-1h-0p25deg.zarr-v1`](https://github.com/google-research/arco-era5#025-model-level-data), Zarr v2, consolidated metadata |
| HTTPS | `https://storage.googleapis.com/gcp-public-data-arco-era5/ar/model-level-1h-0p25deg.zarr-v1` (a prefix; GET on it returns 404) |
| Metadata | [`.zmetadata`](https://storage.googleapis.com/gcp-public-data-arco-era5/ar/model-level-1h-0p25deg.zarr-v1/.zmetadata), the consolidated Zarr metadata |
| Google Cloud | `gs://gcp-public-data-arco-era5/ar/model-level-1h-0p25deg.zarr-v1` (`storage_options={"token": "anon"}`) |
| Time range | 1940-01-01T00:00:00Z to 2026-09-30T23:00:00Z, hourly |
| Final ERA5 to | 2026-09-30 (later values are ERA5T and can still change) |
| Preliminary ERA5T to | 2026-08-31 |
| Grid | Regular latitude-longitude, 0.25 degree: 721 latitudes from 90 N to 90 S (north first) and 1440 longitudes from 0 to 359.75 E |
| Chunking | 14 variables: time 1, hybrid 18, latitude 721, longitude 1440 |
| Variables | 14 |
| Size | about 2.9 PB stored (estimated); 5.88 PB uncompressed, as the publisher states it |
| Licence | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode); [credit line](../../README.md#license-and-attribution) |
| Cite | [Complete ERA5 global atmospheric reanalysis](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-complete), DOI [10.24381/cds.143582cf](https://doi.org/10.24381/cds.143582cf) |

## Access pattern

Reading one level chunk of one time step of `u_component_of_wind` is one chunk read, about 53.3 MB. A full time step of `u_component_of_wind`, every level, is 8 chunks, about 426.2 MB. A month of one level at one point reads 744 chunks, about 39.6 GB for `u_component_of_wind`, to keep 744 numbers.

## Styles

The `renders` of `collection.json` hold these styles of the Zarr asset, for a
TiTiler-xarray style tiler. Ranges are in the store's own units. Change `sel` to map
another time or level.

| Render | Variable | Selection | Range | Colormap |
|---|---|---|---|---|
| `u-wind-level-79` | `u_component_of_wind` | time=2025-07-15T12:00:00, hybrid=79 | -60 to 60 | `puor_r` |
| `temperature-level-137` | `temperature` | time=2025-07-15T12:00:00, hybrid=137 | 213.15 to 318.15 | `rdylbu_r` |

## Quickstart

Needs `xarray`, `zarr` and `gcsfs`. Reads the metadata and coordinates, no data.

```python
import gcsfs  # noqa: F401  (xarray reads gs:// through it)
import xarray as xr
import zarr  # noqa: F401

ds = xr.open_zarr("gs://gcp-public-data-arco-era5/ar/model-level-1h-0p25deg.zarr-v1", chunks=None,
                  storage_options={"token": "anon"})
print(ds["u_component_of_wind"].dims, ds["u_component_of_wind"].attrs.get("units", "unspecified"))
```

```text
('time', 'hybrid', 'latitude', 'longitude') m s**-1
```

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

[The catalog README](../../README.md) covers what is shared by every store: the update lag,
the licence history, provenance and the daily sync. This catalog hosts only the metadata,
the thumbnail and a colour-mapped preview COG of U component of wind, model level 79 (about 248 hPa), 2025-07-15 12:00 UTC.
