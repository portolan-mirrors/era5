# ERA5 reanalysis catalog (ARCO-ERA5 Zarr stores)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/catalog.json) · [Published catalog](https://data.source.coop/portolan-mirrors/era5/catalog.json) · [Report a problem](https://github.com/portolan-mirrors/era5/issues) · [Hosting repository](https://source.coop/portolan-mirrors/era5)

A [Portolan](https://www.portolan-sdi.org/) catalog of
[ERA5](https://www.ecmwf.int/en/forecasts/dataset/ecmwf-reanalysis-v5), ECMWF's hourly
global reanalysis from 1940, produced for the Copernicus Climate Change Service. It
describes the seven current Zarr stores of Google Research's
[ARCO-ERA5](https://github.com/google-research/arco-era5) and links them in place in the
public bucket `gcp-public-data-arco-era5`. The catalog adds STAC metadata with the datacube
extension, documentation, thumbnails and small preview COGs. It copies no ERA5 data.

Start at the [catalog README](catalog/README.md) and the [agent guide](catalog/AGENTS.md).
ERA5 is CC BY 4.0; the catalog README has the attribution and the licence history.

## How this mirror stays current

`.github/workflows/sync.yml` runs daily at 08:17 UTC. ERA5T, the preliminary data, reaches
the stores about a week after real time, and ARCO rewrites each store's metadata on every
ingest. The job:

1. stops if the bucket has become requester-pays;
2. lists `ar/` and `co/` with a delimiter (two requests) to see new or removed stores;
3. reads each catalogued store's `.zattrs` (about 200 bytes) and the md5 of its
   `.zmetadata`, and downloads `.zmetadata` only if that md5 moved;
4. when a store's time range or variables changed, rebuilds the catalog
   (`tools/build_catalog.py`), runs the gates, publishes the metadata to Source Cooperative
   with the org-wide OIDC role, and commits it in a separate job;
5. does nothing when nothing changed;
6. opens or updates one issue when a new store appears or a run fails.

The state lives in `tools/upstream.json`. A run that changed nothing writes nothing. To
see what a run would do: `python3 tools/sync.py --dry-run`.

## Working on it

See [AGENTS.md](AGENTS.md) for the layout, what is generated, and how publishing works.
Run `CI_LIGHT=1 python3 tests/run_all.py` before you commit.

Metadata in this repository: CC BY 4.0, like the data it describes. Code: see
[LICENSE](LICENSE).
