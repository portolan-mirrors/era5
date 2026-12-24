# Repository guide: ERA5 catalog (ARCO-ERA5 Zarr stores)

This repository builds and publishes the Portolan catalog at
`https://data.source.coop/portolan-mirrors/era5/catalog.json`. The catalog links
Google's ARCO-ERA5 Zarr stores in place. No ERA5 data passes through here.

## Layout

- `catalog/` is the published catalog, synced 1:1 to the bucket. Nothing outside it is
  published.
- `tools/stores.yaml` holds everything a person wrote about each store.
- `tools/upstream.json` and `tools/upstream/*.json` hold what the bucket said at the last
  sync. `tools/sync.py` writes them.
- `tools/previews.json` records the thumbnails and overview COGs.

## Generated and hand-written files

| File | Made by | Edit |
|---|---|---|
| every `catalog.json`, `collection.json` and `README.md` under `catalog/` | `tools/build_catalog.py` | `tools/stores.yaml` or the builder |
| `catalog/**/thumbnail.png`, `catalog/**/overview.tif`, `catalog/_assets/icon.png`, `tools/previews.json` | `tools/render_previews.py` (reads a few chunks) | `preview` in `tools/stores.yaml` |
| `tools/upstream.json`, `tools/upstream/` | `tools/sync.py` | never by hand |
| `catalog/**/AGENTS.md` | people | directly; every claim quoted or measured, every example run |

`tests/test_build.py` fails when a generated file differs from the builder's output.

## Publishing

Publish on merge. `.github/workflows/publish.yml` runs `tools/publish.py --confirm` on each
push to `main` that changes `catalog/**`, with the org-wide OIDC role. It writes the
bucket behind Source Cooperative. The daily `.github/workflows/sync.yml` publishes its own
changes the same way, then commits them in a separate job. Both share the `publish`
concurrency group. `tools/publish.py` keeps no state. It compares size and MD5 with the
bucket listing, and it never deletes.

The overview COGs are ignored by git, so CI never has them and never uploads them. After
`tools/render_previews.py`, publish from a machine with a Source Cooperative login:
`python3 tools/publish.py --confirm` (profile `source-coop-proxy` in `catalog.publish.yaml`).

## Gates

The gates need `rashid>=0.5.2,<0.6.0`, `stac-node-validator@2.0.0` and PyYAML; the
examples also need xarray, zarr, gcsfs and aiohttp.

```bash
CI_LIGHT=1 python3 tests/run_all.py                # a clean clone, without the COGs (what CI runs)
python3 tests/run_all.py                           # after tools/render_previews.py
ERA5_QUERY_REMOTE=1 python3 tests/test_queries.py  # the examples, against the real stores
```

Never commit a COG, Parquet or Zarr file. Never add a store to `tools/stores.yaml` because
the sync reported it: read it first.

Use conventional commits.
