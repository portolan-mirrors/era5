"""Keep the catalog in step with the ARCO-ERA5 bucket.

One run:

1. Refuses to go on if the bucket has become requester-pays. Nothing else is
   read before that check.
2. Lists ar/ and co/ with a delimiter (two requests). A store that is not in
   tools/upstream.json is new: it is recorded and reported, never catalogued
   automatically (a new store needs a person to read it first). A catalogued
   store missing from the listing is reported and keeps its last state; the
   other stores still sync.
3. For each catalogued store still listed, reads .zattrs (about 200 bytes)
   and the object metadata of .zmetadata (its md5). .zmetadata itself is
   fetched only when its md5 moved or the local summary is missing.
4. A store has changed when its time attributes (valid_time_start,
   valid_time_stop, valid_time_stop_era5t) or its summary (variables,
   dimensions, chunking, units, names) moved. ARCO rewrites last_updated and
   so the md5 of .zmetadata on every ingest run; that alone is not a change.
   New variables get a chunk-size sample; removed ones lose theirs.
5. When anything changed, rebuilds catalog/ in memory-first order: the build
   runs on the new state, and the state files are written only after it
   succeeds, so a failed build is retried by the next run.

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
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_catalog  # noqa: E402
import upstream  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "tools" / "upstream.json"
SUMMARIES = ROOT / "tools" / "upstream"
STORES = ROOT / "tools" / "stores.yaml"
PREVIEWS = ROOT / "tools" / "previews.json"
TIME_KEYS = ("valid_time_start", "valid_time_stop", "valid_time_stop_era5t")


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"stores_seen": [], "collections": {}}


def load_summary(cid: str) -> dict | None:
    path = SUMMARIES / f"{cid}.json"
    return json.loads(path.read_text()) if path.exists() else None


def emit(**kv) -> None:
    out = os.environ.get("GITHUB_OUTPUT")
    for k, v in kv.items():
        print(f"{k}={v}")
        if out:
            with open(out, "a") as f:
                f.write(f"{k}={v}\n")


def summary_diff(old: dict | None, new: dict) -> str | None:
    """A one-line description of what moved between two summaries, or None."""
    if old is None:
        return "summary missing locally"
    if old == new:
        return None
    parts = []
    for key in ("data_vars", "static_vars"):
        added = sorted(set(new[key]) - set(old[key]))
        gone = sorted(set(old[key]) - set(new[key]))
        if added or gone:
            parts.append(f"{key} +{added} -{gone}")
    changed = sorted(n for n in set(old["arrays"]) & set(new["arrays"])
                     if old["arrays"][n] != new["arrays"][n])
    if changed:
        parts.append(f"array metadata changed for {changed[:10]}"
                     f"{' and more' if len(changed) > 10 else ''}")
    if old.get("dims") != new.get("dims"):
        parts.append("dimensions changed")
    return "; ".join(parts) or "summary changed"


def probe_store(cid: str, store: str, old: dict, old_summary: dict | None,
                init: bool, resample: bool) -> tuple[dict, dict | None, list[str]]:
    """New state record, new summary (or None if unchanged) and changes for one store."""
    changes: list[str] = []
    rec = dict(old)
    rec["store"] = store
    attrs = upstream.store_attrs(store)
    rec["attrs"] = {k: attrs.get(k) for k in (*TIME_KEYS, "last_updated")}
    moved = [k for k in TIME_KEYS if rec["attrs"].get(k) != old.get("attrs", {}).get(k)]
    if moved:
        changes.append(f"{cid}: " + ", ".join(
            f"{k} {old.get('attrs', {}).get(k)} -> {rec['attrs'].get(k)}" for k in moved))
    md5 = upstream.object_meta(f"{store}/.zmetadata")["md5Hash"]
    new_summary = None
    if init or md5 != old.get("zmetadata_md5") or old_summary is None:
        fetched = upstream.summarize(upstream.store_zmetadata(store))
        diff = summary_diff(old_summary, fetched)
        if diff or init:
            new_summary = fetched
            if diff:
                changes.append(f"{cid}: {diff}")
    rec["zmetadata_md5"] = md5
    summary = new_summary or old_summary
    sizes = dict(old.get("chunk_bytes", {}))
    if init or resample or not sizes:
        sizes = upstream.sample_chunk_sizes(store, summary["data_vars"])
        rec["chunk_bytes_sampled"] = now()
        changes.append(f"{cid}: chunk sizes sampled")
    else:
        # A variable with no chunks written yet sampled nothing; retry it.
        added = [v for v in summary["data_vars"]
                 if v not in sizes or not sizes[v].get("sampled")]
        relaid = [v for v in summary["data_vars"] if v in sizes and old_summary is not None
                  and v in old_summary["arrays"]
                  and old_summary["arrays"][v]["chunks"] != summary["arrays"][v]["chunks"]]
        if added or relaid:
            fresh = upstream.sample_chunk_sizes(store, added + relaid)
            # A variable that still has no chunks samples the same empty record:
            # not a change, so a quiet day stays quiet.
            moved = sorted(v for v in fresh if fresh[v] != sizes.get(v))
            sizes.update(fresh)
            if moved:
                changes.append(f"{cid}: chunk sizes sampled for {moved}")
        for v in [v for v in sizes if v not in summary["data_vars"]]:
            del sizes[v]
    rec["chunk_bytes"] = sizes
    if init or [c for c in changes if "chunk sizes sampled" not in c]:
        rec["synced"] = now()
    return rec, new_summary, changes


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
    configured = {c["store"] for c in cfg["collections"].values()}
    # A catalogued store that vanished and came back is not new.
    new_stores = sorted(set(listed) - seen - configured) if seen else []
    removed = sorted(c["store"] for c in cfg["collections"].values() if c["store"] not in listed)

    new_state = json.loads(json.dumps(state))
    new_state.setdefault("collections", {})
    summaries: dict[str, dict] = {}
    changed_summaries: dict[str, dict] = {}
    changes: list[str] = []
    for cid, coll in cfg["collections"].items():
        old = state.get("collections", {}).get(cid, {})
        old_summary = load_summary(cid)
        if coll["store"] in removed:
            print(f"WARNING: {coll['store']} is gone from the bucket; {cid} keeps its last state")
            if old_summary is None:
                print(f"ERROR: {cid} has no state to keep")
                return 3
            summaries[cid] = old_summary
            continue
        rec, new_summary, ch = probe_store(cid, coll["store"], old, old_summary,
                                           args.init, args.resample)
        new_state["collections"][cid] = rec
        summaries[cid] = new_summary or old_summary
        if new_summary is not None:
            changed_summaries[cid] = new_summary
        changes += ch
    if set(listed) != seen:
        new_state["stores_seen"] = listed
        if seen:
            changes.append("bucket listing changed")
    for s in new_stores:
        changes.append(f"new store in the bucket, not catalogued: {s}")

    for c in changes:
        print("CHANGE", c)
    changed = bool(changes) or args.force
    outputs = {"new_stores": ",".join(new_stores), "removed_stores": ",".join(removed)}
    if args.dry_run or not changed:
        # A dry run reports what a real run would do; it writes nothing.
        emit(changed=str(changed).lower(), **outputs)
        return 0

    new_state["checked"] = now()
    previews = json.loads(PREVIEWS.read_text())
    # Build first: if it fails, nothing below runs, the old state stays, and
    # the next run detects the same change and tries again.
    build_catalog.build(cfg, new_state, summaries, previews)
    SUMMARIES.mkdir(exist_ok=True)
    for cid, summary in changed_summaries.items():
        (SUMMARIES / f"{cid}.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    STATE.write_text(json.dumps(new_state, indent=1, sort_keys=True) + "\n")
    emit(changed="true", **outputs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
