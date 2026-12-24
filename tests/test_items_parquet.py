#!/usr/bin/env python3
"""Every collection with items publishes a stac-geoparquet items.parquet.

The rule (PORTO-FMT-040/041): a collection with items carries an asset with
the collection-mirror role and media type application/vnd.apache.parquet,
holding stac_version, assets, bbox and geometry. A collection without items
is exempt: its data is a collection-level asset (PORTO-CORE-017, rashid
PTL-COL-001).

Every collection in this catalog is exempt by construction. Each one
describes a single Zarr store linked as a collection-level `zarr` asset and
has no items, so there is nothing to mirror. This test fails if a collection
gains item links without the mirror, and also if a collection loses its
collection-level Zarr asset, which is what the exemption rests on. See
docs/conformance.md.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARQUET = "application/vnd.apache.parquet"
errors = []
exempt = 0
for path in sorted((ROOT / "catalog").rglob("collection.json")):
    doc = json.loads(path.read_text())
    rel = path.relative_to(ROOT)
    items = [l for l in doc.get("links", []) if l.get("rel") == "item"]
    item_dirs = [p for p in path.parent.iterdir() if p.is_dir() and (p / f"{p.name}.json").exists()]
    mirrors = [a for a in doc.get("assets", {}).values()
               if "collection-mirror" in a.get("roles", [])]
    if items or item_dirs:
        if not mirrors:
            errors.append(f"{rel}: has items but no collection-mirror items.parquet asset")
            continue
        for a in mirrors:
            if a.get("type") != PARQUET or not a["href"].endswith("items.parquet"):
                errors.append(f"{rel}: collection-mirror asset is not an items.parquet")
            local = path.parent / a["href"]
            if local.exists():
                import duckdb  # only needed when the bytes are present
                cols = {r[0] for r in duckdb.sql(
                    f"DESCRIBE SELECT * FROM read_parquet('{local}')").fetchall()}
                missing = {"stac_version", "assets", "bbox", "geometry"} - cols
                if missing:
                    errors.append(f"{rel}: items.parquet lacks {sorted(missing)}")
    else:
        zarr = [a for a in doc.get("assets", {}).values()
                if "data" in a.get("roles", []) and a.get("type", "").startswith("application/vnd.zarr")]
        if len(zarr) != 1:
            errors.append(f"{rel}: no items and no single collection-level Zarr data asset; "
                          "the items.parquet exemption does not apply")
        else:
            exempt += 1

for e in errors:
    print("FAIL", e)
print(f"{exempt} item-less Zarr collections exempt from items.parquet")
sys.exit(1 if errors else 0)
