#!/usr/bin/env python3
"""tools/sync.py detects changes cheaply and rebuilds only when something moved.

Runs the sync against a fake bucket (no network) in a scratch copy of the
repository:

1. The bucket says what the repository already holds: no change, no writes.
2. ERA5T moves forward on one store: the state and that collection's temporal
   extent update.
3. A new store appears in the listing: it is reported, and no collection is
   added for it.
4. The bucket turns requester-pays: the sync stops before reading anything.
Needs PyYAML.
"""
import io
import json
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors: list[str] = []


def fake_bucket(state: dict, extra_store: str | None = None, era5t: dict | None = None,
                pays: bool = False):
    era5t = era5t or {}

    class Fake:
        @staticmethod
        def requester_pays():
            return pays

        @staticmethod
        def list_stores(prefix):
            stores = [s for s in state["stores_seen"] if s.startswith(prefix)]
            if extra_store and extra_store.startswith(prefix):
                stores.append(extra_store)
            return sorted(stores)

        @staticmethod
        def store_attrs(store):
            cid = next(c for c, r in state["collections"].items() if r["store"] == store)
            attrs = dict(state["collections"][cid]["attrs"])
            if cid in era5t:
                attrs["valid_time_stop_era5t"] = era5t[cid]
            return attrs

        @staticmethod
        def object_meta(key):
            store = key.rsplit("/", 1)[0]
            cid = next(c for c, r in state["collections"].items() if r["store"] == store)
            return {"md5Hash": state["collections"][cid]["zmetadata_md5"]}

        @staticmethod
        def store_zmetadata(store):
            raise AssertionError("zmetadata must not be fetched when its md5 is unchanged")

        @staticmethod
        def sample_chunk_sizes(store, variables):
            raise AssertionError("chunk sizes must not be re-sampled on a routine sync")

    return Fake


def run(tmp: Path, fake, args: list[str]) -> tuple[int, str]:
    sys.path.insert(0, str(tmp / "tools"))
    for m in ("sync", "upstream"):
        sys.modules.pop(m, None)
    import sync
    for name in ("requester_pays", "list_stores", "store_attrs", "object_meta",
                 "store_zmetadata", "sample_chunk_sizes"):
        setattr(sync.upstream, name, getattr(fake, name))
    old_argv = sys.argv
    sys.argv = ["sync.py", *args]
    out = io.StringIO()
    try:
        with redirect_stdout(out):
            code = sync.main()
    finally:
        sys.argv = old_argv
        sys.path.remove(str(tmp / "tools"))
    return code, out.getvalue()


def fresh_copy(parent: Path) -> Path:
    tmp = parent / "repo"
    if tmp.exists():
        shutil.rmtree(tmp)
    shutil.copytree(ROOT / "tools", tmp / "tools", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "catalog", tmp / "catalog",
                    ignore=shutil.ignore_patterns("*.tif", "*.png"))
    return tmp


with tempfile.TemporaryDirectory() as d:
    parent = Path(d)
    state = json.loads((ROOT / "tools" / "upstream.json").read_text())

    tmp = fresh_copy(parent)
    before = (tmp / "tools" / "upstream.json").read_text()
    code, out = run(tmp, fake_bucket(state), [])
    if code != 0 or "changed=false" not in out:
        errors.append(f"unchanged bucket: expected changed=false, got {out!r}")
    if (tmp / "tools" / "upstream.json").read_text() != before:
        errors.append("unchanged bucket: upstream.json was rewritten")

    tmp = fresh_copy(parent)
    cid = "model-level-wind"
    code, out = run(tmp, fake_bucket(state, era5t={cid: "2099-01-02"}), [])
    new = json.loads((tmp / "tools" / "upstream.json").read_text())
    coll = json.loads(next((tmp / "catalog").rglob(f"{cid}/collection.json")).read_text())
    if "changed=true" not in out:
        errors.append(f"ERA5T moved: expected changed=true, got {out!r}")
    if new["collections"][cid]["attrs"]["valid_time_stop_era5t"] != "2099-01-02":
        errors.append("ERA5T moved: state not updated")
    if coll["extent"]["temporal"]["interval"][0][1] != "2099-01-02T23:00:00Z":
        errors.append("ERA5T moved: temporal extent not updated")
    if coll["updated"] == state["collections"][cid]["synced"]:
        errors.append("ERA5T moved: updated not advanced")
    other = new["collections"]["model-levels"]
    if other.get("synced") != state["collections"]["model-levels"].get("synced"):
        errors.append("ERA5T moved on one store: another collection's updated moved")

    tmp = fresh_copy(parent)
    code, out = run(tmp, fake_bucket(state, extra_store="ar/brand-new.zarr"), [])
    if "new_stores=ar/brand-new.zarr" not in out:
        errors.append(f"new store: not reported, got {out!r}")
    if any("brand-new" in p.as_posix() for p in (tmp / "catalog").rglob("*")):
        errors.append("new store: a collection was added automatically")

    tmp = fresh_copy(parent)
    code, out = run(tmp, fake_bucket(state, pays=True), [])
    if code != 2:
        errors.append(f"requester-pays: expected exit 2, got {code}")

for e in errors:
    print("FAIL", e)
print("sync checks passed" if not errors else "")
sys.exit(1 if errors else 0)
