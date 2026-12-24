"""Keep the catalog in step with the ARCO-ERA5 bucket.

One run:

1. Refuses to go on if the bucket has become requester-pays.
2. Lists ar/ and co/ with a delimiter (two requests). A store that is not in
   tools/upstream.json is new: it is recorded and reported, never catalogued
   automatically (a new store needs a person to read it first).
3. For each catalogued store, reads .zattrs (about 200 bytes) and the object
   metadata of .zmetadata (its md5). .zmetadata itself is fetched only when
   its md5 moved.
4. A store has changed when its time attributes (valid_time_start,
   valid_time_stop, valid_time_stop_era5t) or its variables moved. ARCO
   rewrites last_updated on every ingest run, so that field alone is not a
   change.
5. When anything changed, rewrites tools/upstream.json and the summaries in
   tools/upstream/, then rebuilds catalog/ with tools/build_catalog.py, which
   sets the temporal extents and updated.

Outputs for GitHub Actions (in $GITHUB_OUTPUT when set):
  changed=true|false, new_stores=<comma list>, removed_stores=<comma list>

Usage:
  python tools/sync.py              # probe, update and rebuild when changed
  python tools/sync.py --dry-run    # probe and report, write nothing
  python tools/sync.py --init       # fetch every summary and sample chunk sizes
  python tools/sync.py --resample   # re-sample chunk sizes for the size estimate
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import upstream  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "tools" / "upstream.json"
SUMMARIES = ROOT / "tools" / "upstream"
STORES = ROOT / "tools" / "stores.yaml"
TIME_KEYS = ("valid_time_start", "valid_time_stop", "valid_time_stop_era5t")


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"stores_seen": [], "collections": {}}


def emit(**kv) -> None:
    out = os.environ.get("GITHUB_OUTPUT")
    for k, v in kv.items():
        print(f"{k}={v}")
        if out:
            with open(out, "a") as f:
                f.write(f"{k}={v}\n")


def probe(cfg: dict, state: dict, init: bool, resample: bool) -> tuple[dict, list[str]]:
    """Return the new state and a list of human-readable changes."""
    changes: list[str] = []
    new = json.loads(json.dumps(state))
    new.setdefault("collections", {})
    for cid, coll in cfg["collections"].items():
        store = coll["store"]
        old = state.get("collections", {}).get(cid, {})
        attrs = upstream.store_attrs(store)
        zm = upstream.object_meta(f"{store}/.zmetadata")
        rec = dict(old)
        rec["store"] = store
        rec["attrs"] = {k: attrs.get(k) for k in (*TIME_KEYS, "last_updated")}
        summary_path = SUMMARIES / f"{cid}.json"
        if init or zm["md5Hash"] != old.get("zmetadata_md5") or not summary_path.exists():
            summary = upstream.summarize(upstream.store_zmetadata(store))
            old_vars = (json.loads(summary_path.read_text())["data_vars"]
                        if summary_path.exists() else None)
            if old_vars is not None and old_vars != summary["data_vars"]:
                changes.append(f"{cid}: variables changed "
                               f"(+{sorted(set(summary['data_vars']) - set(old_vars))}"
                               f" -{sorted(set(old_vars) - set(summary['data_vars']))})")
            rec["_summary"] = summary
        rec["zmetadata_md5"] = zm["md5Hash"]
        if any(rec["attrs"].get(k) != old.get("attrs", {}).get(k) for k in TIME_KEYS):
            changes.append(f"{cid}: " + ", ".join(
                f"{k} {old.get('attrs', {}).get(k)} -> {rec['attrs'].get(k)}"
                for k in TIME_KEYS if rec["attrs"].get(k) != old.get("attrs", {}).get(k)))
        if init or resample or "chunk_bytes" not in old:
            summary = rec.get("_summary") or json.loads(summary_path.read_text())
            rec["chunk_bytes"] = upstream.sample_chunk_sizes(store, summary["data_vars"])
            rec["chunk_bytes_sampled"] = now()
            changes.append(f"{cid}: chunk sizes sampled")
        if init or any(c.startswith(f"{cid}:") and "chunk sizes" not in c for c in changes):
            rec["synced"] = now()
        new["collections"][cid] = rec
    return new, changes


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--init", action="store_true")
    ap.add_argument("--resample", action="store_true")
    ap.add_argument("--force", action="store_true", help="rebuild even when nothing changed")
    args = ap.parse_args()

    if upstream.requester_pays():
        print("ERROR: the bucket is requester-pays; reading it would bill us. Stopping.")
        return 2

    cfg = yaml.safe_load(STORES.read_text())
    state = load_state()

    listed = upstream.list_stores("ar/") + upstream.list_stores("co/")
    seen = set(state.get("stores_seen", []))
    new_stores = sorted(set(listed) - seen) if seen else []
    removed = sorted({c["store"] for c in cfg["collections"].values()} - set(listed))
    if removed:
        print(f"WARNING: catalogued stores gone from the bucket: {removed}")

    new_state, changes = probe(cfg, state, args.init, args.resample)
    new_state["stores_seen"] = listed
    for s in new_stores:
        changes.append(f"new store in the bucket, not catalogued: {s}")

    for c in changes:
        print("CHANGE", c)
    changed = bool(changes) or args.force
    if args.dry_run:
        emit(changed=str(changed).lower(), new_stores=",".join(new_stores),
             removed_stores=",".join(removed))
        return 0
    if not changed:
        emit(changed="false", new_stores="", removed_stores=",".join(removed))
        return 0

    SUMMARIES.mkdir(exist_ok=True)
    for cid, rec in new_state["collections"].items():
        summary = rec.pop("_summary", None)
        if summary is not None:
            (SUMMARIES / f"{cid}.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    new_state["checked"] = now()
    STATE.write_text(json.dumps(new_state, indent=1, sort_keys=True) + "\n")
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_catalog.py")], check=True)
    emit(changed="true", new_stores=",".join(new_stores), removed_stores=",".join(removed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
