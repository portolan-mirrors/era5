#!/usr/bin/env python3
"""Each collection describes its Zarr store the way the catalog promises.

Checks, per collection: one `zarr` data asset with an https href to the
public bucket, the Zarr v2 media type, an integer file:size, a gs:// alternate
and xarray open kwargs; the datacube extension, with cube:variables matching
the store summary in tools/upstream/; a preview render of the RGB overview COG, and
data renders that are exactly the configured styles, each naming a store variable and
selecting every non-spatial dimension; a temporal
extent that matches the store's time attributes in tools/upstream.json.
"""
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
STATE = json.loads((ROOT / "tools" / "upstream.json").read_text())
cfg = yaml.safe_load((ROOT / "tools" / "stores.yaml").read_text())
BUCKET = "https://storage.googleapis.com/gcp-public-data-arco-era5/"
errors = []
seen = 0
for path in sorted((ROOT / "catalog").rglob("collection.json")):
    doc = json.loads(path.read_text())
    cid = doc["id"]
    rel = path.relative_to(ROOT)
    seen += 1
    z = doc.get("assets", {}).get("zarr")
    if not z:
        errors.append(f"{rel}: no zarr asset")
        continue
    store = STATE["collections"][cid]["store"]
    if z["href"] != BUCKET + store:
        errors.append(f"{rel}: zarr href {z['href']} is not {BUCKET + store}")
    if z.get("type") != "application/vnd.zarr; version=2":
        errors.append(f"{rel}: zarr media type {z.get('type')}")
    if not isinstance(z.get("file:size"), int) or z["file:size"] <= 0:
        errors.append(f"{rel}: zarr file:size missing")
    if z.get("alternate", {}).get("gs", {}).get("href") != f"gs://gcp-public-data-arco-era5/{store}":
        errors.append(f"{rel}: gs alternate missing or wrong")
    if "xarray:open_kwargs" not in z:
        errors.append(f"{rel}: no xarray:open_kwargs")
    if not any("datacube" in e for e in doc["stac_extensions"]):
        errors.append(f"{rel}: datacube extension not declared")
    summary = json.loads((ROOT / "tools" / "upstream" / f"{cid}.json").read_text())
    want = set(summary["data_vars"]) | set(summary["static_vars"])
    have = set(doc.get("cube:variables", {}))
    if not have or not have <= want or not set(summary["data_vars"]) <= have:
        errors.append(f"{rel}: cube:variables do not match the store summary")
    renders = doc.get("renders", {})
    # The data renders are exactly the configured styles, field for field.
    styles = {st["id"]: st for st in cfg["collections"][cid].get("styles", [])}
    if set(renders) - {"preview"} != set(styles):
        errors.append(f"{rel}: renders {sorted(set(renders) - {'preview'})} are not the "
                      f"configured styles {sorted(styles)}")
    for key, st in styles.items():
        r = renders.get(key, {})
        want = {"title": st["title"], "variable": st["variable"], "rescale": [st["rescale"]],
                "colormap_name": st["colormap"],
                "sel": [f"{k}={v}" for k, v in st["sel"].items()]}
        if any(r.get(k) != v for k, v in want.items()):
            errors.append(f"{rel}: render {key} differs from its style in tools/stores.yaml")
    if renders.get("preview", {}).get("assets") != ["overview"]:
        errors.append(f"{rel}: the preview render must target the RGB overview asset")
    summary_arrays = summary["arrays"]
    for key, r in renders.items():
        if key == "preview":
            continue
        # A data style renders the Zarr asset: it must name a variable of the
        # store, select every non-spatial dimension, and give a range.
        arr = summary_arrays.get(r.get("variable"))
        sel = {x.split("=", 1)[0] for x in r.get("sel", [])}
        if r.get("assets") != ["zarr"] or arr is None or not r.get("rescale"):
            errors.append(f"{rel}: render {key} needs the zarr asset, a store variable and a rescale")
        elif set(arr["dims"]) - {"latitude", "longitude"} != sel:
            errors.append(f"{rel}: render {key} must select exactly {set(arr['dims']) - {'latitude', 'longitude'}}")
    ov = doc.get("assets", {}).get("overview", {})
    if "visual" not in ov.get("roles", []) or not ov.get("datetime"):
        errors.append(f"{rel}: no visual overview COG with a datetime")
    a = STATE["collections"][cid]["attrs"]
    start, end = doc["extent"]["temporal"]["interval"][0]
    stop = max(a["valid_time_stop"], a["valid_time_stop_era5t"])
    if start[:10] != a["valid_time_start"] or end[:10] != stop:
        errors.append(f"{rel}: temporal extent {start}..{end} does not match the store "
                      f"({a['valid_time_start']}..{stop})")
for e in errors:
    print("FAIL", e)
print(f"{seen} collections checked")
sys.exit(1 if errors or not seen else 0)
