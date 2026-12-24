# ERA5 cloud-optimized stores, native ECMWF grids

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/catalog.json) · [Source repository](https://github.com/portolan-mirrors/era5) · [Report a problem](https://github.com/portolan-mirrors/era5/issues) · [Hosting repository](https://source.coop/portolan-mirrors/era5)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

The `co/` stores of [ARCO-ERA5](https://github.com/google-research/arco-era5#raw-cloud-optimized-data). Google Research converted the ERA5 GRIB files to Zarr with no regridding. The fields stay on the grids ECMWF produced them on: the N320 reduced Gaussian grid, or T639 spherical harmonic coefficients. Use them when you need the native data or want to control the interpolation yourself.

| Collection | Store | Grid | Docs |
|---|---|---|---|
| [ERA5 hourly surface analysis fields, native N320 grid](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/single-level-reanalysis/collection.json) | `co/single-level-reanalysis.zarr-v2` | ECMWF N320 reduced Gaussian grid | [README](single-level-reanalysis/README.md) · [agent guide](single-level-reanalysis/AGENTS.md) |
| [ERA5 surface forecast fields (precipitation, radiation, snow), native N320 grid](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/single-level-forecast/collection.json) | `co/single-level-forecast.zarr-v2` | ECMWF N320 reduced Gaussian grid | [README](single-level-forecast/README.md) · [agent guide](single-level-forecast/AGENTS.md) |
| [ERA5 hourly surface pressure and orography, spherical harmonics](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/single-level-surface/collection.json) | `co/single-level-surface.zarr-v2` | T639 spherical harmonic coefficients on one `values` dimension; not a grid | [README](single-level-surface/README.md) · [agent guide](single-level-surface/AGENTS.md) |
| [ERA5 hourly model-level temperature, vorticity, divergence and vertical velocity, spherical harmonics](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/model-level-wind/collection.json) | `co/model-level-wind.zarr-v2` | T639 spherical harmonic coefficients on one `values` dimension; not a grid | [README](model-level-wind/README.md) · [agent guide](model-level-wind/AGENTS.md) |
| [ERA5 hourly model-level humidity, cloud and ozone, native N320 grid](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/model-level-moisture/collection.json) | `co/model-level-moisture.zarr-v2` | ECMWF N320 reduced Gaussian grid | [README](model-level-moisture/README.md) · [agent guide](model-level-moisture/AGENTS.md) |

All of them are licensed CC BY 4.0. See the [catalog README](../README.md) for attribution.
