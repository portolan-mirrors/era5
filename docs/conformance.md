# Portolan Conformance

Conformance means passing [rashid](https://github.com/portolan-sdi/rashid),
not claiming to conform, so it runs in CI:

```bash
python3 tests/test_conformance.py
```

That gate fails on any error-severity finding whose rule is not listed below.
The list starts empty and it must never grow without a row here. A known
deviation with an issue number is a debt someone can pay off. A silently
widened allow-list is a false claim about what this catalog conforms to.

## The rashid version floor

The gate needs rashid `>=0.5.2,<0.6.0`. It reads `rashid --version` and fails
outside that range. It also fails when rashid is absent, and prints the install
command. A skip would report a green run for a catalog that no validator read.

The floor is 0.5.2, reviewed with its bundled Portolan v0.3.0 rules.
The CI install step uses the same range as the gate.

The upper bound stops an unreviewed 0.6 rule set from changing what this gate
means. Review the new rules before you raise the bounds.

`tests/test_stac_valid.py` checks STAC schemas and declared extensions with
`stac-node-validator`. Both validator gates fail when their tool is absent.

## Accepted deviations

None. rashid reports 0 errors and 0 warnings on `catalog/`.

## Exceptions this catalog documents

These are not rashid findings, so they are not in `ACCEPTED`. They are places where the
catalog does less than a general rule asks, and why.

| Rule | Where | Why | Test |
|---|---|---|---|
| stac-geoparquet `items.parquet` on every collection with items (PORTO-FMT-040/041) | all 7 collections | No collection has items. Each describes one Zarr store as a collection-level `zarr` asset (PORTO-CORE-017), so there is nothing to mirror. | `tests/test_items_parquet.py` fails if a collection gains items without the mirror, or loses its collection-level Zarr asset |
| `file:size` is the total size of a Zarr store (incubating zarr.md) | each `zarr` asset | The stores hold hundreds of millions of objects; listing them all is not feasible. The value is an estimate, and the asset description says so and how it is made (`estimated_bytes` in `tools/build_catalog.py`) | `tests/test_zarr_assets.py` checks it is a positive integer |
| Incubating Zarr profile (specs/incubating/zarr.md) | each `zarr` asset | The upstream stores are Zarr v2, declare no `zarr_conventions`, have no multiscale pyramid, put longitude 0 to 360 and send no CORS header. They belong to Google Research; this catalog links them as they are and declares `version=2` honestly. rashid checks these rules only in its data pass, as incubating warnings. | none: upstream |

<!--
When you accept one, add a row and a section explaining it, like this:

| Rule | Where | Why accepted | Tracking |
|---|---|---|---|
| PTL-VIZ-001 | all thumbnails | WebP is not yet permitted; the size saving is 4x | portolan-spec#121 |

Then add the rule id to ACCEPTED in tests/test_conformance.py. Both, or
neither.
-->
