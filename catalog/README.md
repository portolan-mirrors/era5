# ERA5 reanalysis: ARCO-ERA5 Zarr stores

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/catalog.json) · [Source repository](https://github.com/portolan-mirrors/era5) · [Report a problem](https://github.com/portolan-mirrors/era5/issues) · [Hosting repository](https://source.coop/portolan-mirrors/era5)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

A catalog of [ERA5](https://www.ecmwf.int/en/forecasts/dataset/ecmwf-reanalysis-v5), ECMWF's hourly global reanalysis of the atmosphere, land surface and ocean waves from 1940 to a few days ago, produced for the Copernicus Climate Change Service. It describes the Zarr stores of Google's [ARCO-ERA5](https://github.com/google-research/arco-era5), linked in place in a public Google Cloud bucket and read with xarray without an account. The analysis-ready stores are on a regular 0.25 degree grid; the cloud-optimized stores keep ECMWF's native grids. Licensed CC BY 4.0. Read [AGENTS.md](AGENTS.md) first.

A reanalysis runs a fixed version of a weather forecast model and assimilates past
observations into it, so every hour since 1940 has a complete, physically consistent global
picture. ECMWF describes ERA5 in [Hersbach et al. (2020)](https://doi.org/10.1002/qj.3803)
and on its [ERA5 page](https://www.ecmwf.int/en/forecasts/dataset/ecmwf-reanalysis-v5).

## Collections

| Collection | Group | Time range | Docs |
|---|---|---|---|
| [ERA5 hourly, surface and 37 pressure levels, 0.25 degree](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/analysis-ready/single-and-pressure-levels/collection.json) | analysis-ready stores | 1940-01-01 to 2026-12-19 | [README](analysis-ready/single-and-pressure-levels/README.md) · [agent guide](analysis-ready/single-and-pressure-levels/AGENTS.md) |
| [ERA5 hourly, 137 model levels, 0.25 degree](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/analysis-ready/model-levels/collection.json) | analysis-ready stores | 1940-01-01 to 2026-09-30 | [README](analysis-ready/model-levels/README.md) · [agent guide](analysis-ready/model-levels/AGENTS.md) |
| [ERA5 hourly surface analysis fields, native N320 grid](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/single-level-reanalysis/collection.json) | cloud-optimized stores | 1940-01-01 to 2026-11-30 | [README](cloud-optimized/single-level-reanalysis/README.md) · [agent guide](cloud-optimized/single-level-reanalysis/AGENTS.md) |
| [ERA5 surface forecast fields (precipitation, radiation, snow), native N320 grid](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/single-level-forecast/collection.json) | cloud-optimized stores | 1940-01-01 to 2026-11-30 | [README](cloud-optimized/single-level-forecast/README.md) · [agent guide](cloud-optimized/single-level-forecast/AGENTS.md) |
| [ERA5 hourly surface pressure and orography, spherical harmonics](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/single-level-surface/collection.json) | cloud-optimized stores | 1940-01-01 to 2026-11-30 | [README](cloud-optimized/single-level-surface/README.md) · [agent guide](cloud-optimized/single-level-surface/AGENTS.md) |
| [ERA5 hourly model-level temperature, vorticity, divergence and vertical velocity, spherical harmonics](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/model-level-wind/collection.json) | cloud-optimized stores | 1940-01-01 to 2026-12-19 | [README](cloud-optimized/model-level-wind/README.md) · [agent guide](cloud-optimized/model-level-wind/AGENTS.md) |
| [ERA5 hourly model-level humidity, cloud and ozone, native N320 grid](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/cloud-optimized/model-level-moisture/collection.json) | cloud-optimized stores | 1940-01-01 to 2026-12-19 | [README](cloud-optimized/model-level-moisture/README.md) · [agent guide](cloud-optimized/model-level-moisture/AGENTS.md) |

The groups follow the bucket's own layout: [analysis-ready](analysis-ready/README.md)
(`ar/`) and [cloud-optimized](cloud-optimized/README.md) (`co/`). Time ranges are read from
each store's metadata at the last sync.

## Reading the stores

Every data variable in every store has a chunk length of 1 on `time`, and each chunk spans
the whole globe. The stores suit maps, one time step at a time, and are poor for long
series at one point: each collection README gives the read cost for its store. For long
point series, fetch the time-chunked ERA5 from the
[Copernicus Climate Data Store](https://cds.climate.copernicus.eu/), which needs an
account, or read a short window here. Units are written the way GRIB writes them:
`m s**-1` is metres per second. In the collection READMEs, the time range, ERA5 and ERA5T
dates, chunking and variables come from each store's metadata at the last sync. The stored
size is an estimate: mean sampled chunk size times the chunks written, with chunk sizes
re-sampled only when a variable is new, rechunked or had no chunks at the last sample. The
rest is kept by hand: the grid description and the publisher's uncompressed size in
`tools/stores.yaml` and `tools/build_catalog.py`, the choice of Climate Data Store dataset
in `tools/stores.yaml`, and the dataset titles and DOIs in `tools/build_catalog.py`.

## What is not here

- **ERA5-Land.** The ARCO-ERA5 bucket has no ERA5-Land store. ECMWF's own
  [ERA5-Land ARCO Zarr](https://confluence.ecmwf.int/spaces/CKB/pages/536218894/ERA5-Land+hourly+Analysis+Ready+Cloud+Optimised+ARCO+data+on+single+levels+from+1950+to+present+Product+User+Guide+PUG)
  is read through the Climate Data Store with an account and API key, so this catalog does
  not link it.
- **Older and regridded ARCO stores.** The bucket also holds frozen 1959 to 2022 or 2023
  copies and coarser regriddings (64 by 32 up to 1440 by 721 points) under `ar/1959-*`. The stores here supersede
  them. `ar/model-level-1h-0p25deg.zarr-v2` holds only a `.zgroup` and is left out.
- **The raw GRIB and NetCDF files** under `raw/`.

## Update lag

ARCO's documentation says the final ERA5 is "updated on a monthly cadence (on roughly the 9th
of each month) with a 3 month delay", and the preliminary ERA5T arrives "with approximately 1
week delay". Each store's `.zattrs` records both ends: `valid_time_stop` for ERA5 and
`valid_time_stop_era5t` for ERA5T, and each collection README shows them. ECMWF replaces
ERA5T with final ERA5 once it is ready, so values in the last three months can change.
Source: [ARCO-ERA5 overview](https://github.com/google-research/arco-era5#overview).

## License and attribution

ERA5 is released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode). The Climate Data Store's catalogue API
gives `CC-BY-4.0` for each ERA5 dataset. Credit it as:

> Contains modified Copernicus Climate Change Service (C3S) information. ERA5 is produced by ECMWF for C3S; the ARCO-ERA5 Zarr conversion is by Google Research. Neither the European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains.

Before 2 July 2025, ERA5 was under the Licence to use Copernicus Products. ECMWF
[replaced that licence with CC BY 4.0](https://forum.ecmwf.int/t/cc-by-licence-to-replace-licence-to-use-copernicus-products-on-02-july-2025/13464) for the Climate Data Store, the
Atmosphere Data Store and the CEMS Early Warning Data Store on that date. The ARCO-ERA5
README still cites the old licence, at a URL that now returns 404. Each collection lists its
Climate Data Store DOI.

## How this catalog stays current

`.github/workflows/sync.yml` runs daily, because ERA5T arrives daily. It checks that the
bucket is not requester-pays, then reads the bucket listing of `ar/` and `co/` (two
requests), each store's `.zattrs`, and the md5 of each `.zmetadata`. It downloads a
`.zmetadata` only when that md5 moved, and lists one page of chunk objects only for a
variable that is new, rechunked, or had no chunks at the last sample, for the size estimate. It never reads a data chunk. When
a store's time range or metadata change, the job rewrites that collection's extent,
`cube:dimensions`, variables, size estimate and README, publishes the metadata to Source
Cooperative, and commits it. When nothing changed, it commits nothing and uploads nothing. A store that appears in the bucket is reported in an issue, not added: a person
reads it first. The thumbnails and preview COGs show a fixed date and are not rebuilt.

## Where the data comes from

- Producer and licensor: ECMWF, for the Copernicus Climate Change Service.
- Zarr conversion and hosting: [Google Research, ARCO-ERA5](https://github.com/google-research/arco-era5), cited as Carver,
  R. W. and Merose, A. (2023), "ARCO-ERA5: An Analysis-Ready Cloud-Optimized Reanalysis
  Dataset", 22nd Conference on AI for Environmental Science, AMS.
- This catalog: [Portolan Mirrors](https://source.coop/portolan-mirrors/era5), nissim@radiant.earth. Built by the scripts in the
  [source repository](https://github.com/portolan-mirrors/era5).
