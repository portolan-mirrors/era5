# ERA5 analysis-ready stores, 0.25 degree grid

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/analysis-ready/catalog.json) · [Source repository](https://github.com/portolan-mirrors/era5) · [Report a problem](https://github.com/portolan-mirrors/era5/issues) · [Hosting repository](https://source.coop/portolan-mirrors/era5)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

The `ar/` stores of [ARCO-ERA5](https://github.com/google-research/arco-era5#analysis-ready-data). Google Research regridded ERA5 to a regular 0.25 degree latitude-longitude grid and merged the surface, pressure-level and model-level variables into two Zarr stores. These are the stores most people want: open them with xarray and index by time, level, latitude and longitude.

| Collection | Store | Grid | Docs |
|---|---|---|---|
| [ERA5 hourly, surface and 37 pressure levels, 0.25 degree](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/analysis-ready/single-and-pressure-levels/collection.json) | `ar/full_37-1h-0p25deg-chunk-1.zarr-v3` | Regular latitude-longitude | [README](single-and-pressure-levels/README.md) · [agent guide](single-and-pressure-levels/AGENTS.md) |
| [ERA5 hourly, 137 model levels, 0.25 degree](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/analysis-ready/model-levels/collection.json) | `ar/model-level-1h-0p25deg.zarr-v1` | Regular latitude-longitude | [README](model-levels/README.md) · [agent guide](model-levels/AGENTS.md) |

All of them are licensed CC BY 4.0. See the [catalog README](../README.md) for attribution.
