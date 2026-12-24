#!/usr/bin/env python3
"""tools/sync.py detects changes cheaply and rebuilds only when something moved.

Runs the sync against a fake bucket (no network) in a scratch copy of the
repository:

1. The bucket says what the repository already holds: no change, no writes.
2. ERA5T moves forward on one store: the state and that collection's temporal
   extent update.
3. A new store appears in the listing: it is reported, and no collection is
   added for it.
4. The bucket turns requester-pays: the sync stops before any other read.
5. A store gains a variable: its summary is refetched, only the new variable
   is sampled, and the rebuilt collection lists it.
6. A catalogued store vanishes: it is reported, keeps its state, and is not
   read; the other stores still sync.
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
                pays: bool = False, add_var: tuple[str, str] | None = None,
                gone: str | None = None, pending: tuple[str, dict] | None = None):
    era5t = era5t or {}
    calls: list[str] = []

    def guard(name, store=None):
        calls.append(name)
        if pays and name != "requester_pays":
            raise AssertionError(f"{name} called on a requester-pays bucket")
        if gone and store == gone:
            raise AssertionError(f"{name} read the vanished store {store}")

    def cid_of(store):
        return next(c for c, r in state["collections"].items() if r["store"] == store)

    class Fake:
        @staticmethod
        def requester_pays():
            guard("requester_pays")
            return pays

        @staticmethod
        def list_stores(prefix):
            guard("list_stores")
            stores = [s for s in state["stores_seen"] if s.startswith(prefix) and s != gone]
            if extra_store and extra_store.startswith(prefix):
                stores.append(extra_store)
            return sorted(stores)

        @staticmethod
        def store_attrs(store):
            guard("store_attrs", store)
            cid = cid_of(store)
            attrs = dict(state["collections"][cid]["attrs"])
            if cid in era5t:
                attrs["valid_time_stop_era5t"] = era5t[cid]
            return attrs

        @staticmethod
        def object_meta(key):
            store = key.rsplit("/", 1)[0]
            guard("object_meta", store)
            cid = cid_of(store)
            md5 = state["collections"][cid]["zmetadata_md5"]
            return {"md5Hash": md5 + "x" if add_var and add_var[0] == cid else md5}

        @staticmethod
        def store_zmetadata(store):
            guard("store_zmetadata", store)
            if not (add_var and add_var[0] == cid_of(store)):
                raise AssertionError("zmetadata must not be fetched when its md5 is unchanged")
            return {"store": store}

        @staticmethod
        def summarize(zmeta):
            cid = cid_of(zmeta["store"])
            summary = json.loads((ROOT / "tools" / "upstream" / f"{cid}.json").read_text())
            first = summary["data_vars"][0]
            summary["arrays"][add_var[1]] = json.loads(json.dumps(summary["arrays"][first]))
            summary["arrays"][add_var[1]]["attrs"]["long_name"] = "A new variable"
            summary["data_vars"] = sorted(summary["data_vars"] + [add_var[1]])
            return summary

        @staticmethod
        def sample_chunk_sizes(store, variables):
            guard("sample_chunk_sizes", store)
            if pending and list(variables) == [pending[0]]:
                return {pending[0]: pending[1]}
            if not add_var or list(variables) != [add_var[1]]:
                raise AssertionError(f"unexpected chunk-size sample of {variables}")
            return {v: {"mean_bytes": 1000.0, "sampled": 1000} for v in variables}

    Fake.calls = calls
    return Fake


def run(tmp: Path, fake, args: list[str]) -> tuple[int, str]:
    sys.path.insert(0, str(tmp / "tools"))
    for m in ("sync", "upstream"):
        sys.modules.pop(m, None)
    import sync
    for name in ("requester_pays", "list_stores", "store_attrs", "object_meta",
                 "store_zmetadata", "summarize", "sample_chunk_sizes"):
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
    # The scratch repository starts from the same baseline as the fake bucket.
    (tmp / "tools" / "upstream.json").write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
    return tmp


with tempfile.TemporaryDirectory() as d:
    parent = Path(d)
    state = json.loads((ROOT / "tools" / "upstream.json").read_text())
    # A consistent baseline: every configured store is listed, whatever the
    # repository's last sync saw. Removal scenarios remove a store explicitly.
    import yaml
    cfg = yaml.safe_load((ROOT / "tools" / "stores.yaml").read_text())
    state["stores_seen"] = sorted(set(state["stores_seen"])
                                  | {c["store"] for c in cfg["collections"].values()})
    # ...and every variable has a completed chunk-size sample.
    for rec in state["collections"].values():
        for v, smp in rec["chunk_bytes"].items():
            if not smp.get("sampled"):
                rec["chunk_bytes"][v] = {"mean_bytes": 1000.0, "sampled": 1}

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
    fake = fake_bucket(state, pays=True)
    try:
        code, out = run(tmp, fake, [])
    except AssertionError as exc:
        code, out = -1, str(exc)
    if code != 2 or fake.calls != ["requester_pays"]:
        errors.append(f"requester-pays: expected exit 2 after one check, got {code}, {fake.calls}")

    tmp = fresh_copy(parent)
    cid = "single-level-surface"
    code, out = run(tmp, fake_bucket(state, add_var=(cid, "newvar")), [])
    coll = json.loads(next((tmp / "catalog").rglob(f"{cid}/collection.json")).read_text())
    new = json.loads((tmp / "tools" / "upstream.json").read_text())
    if "changed=true" not in out or "newvar" not in coll.get("cube:variables", {}):
        errors.append(f"added variable: not in the rebuilt collection; {out!r}")
    if "newvar" not in new["collections"][cid]["chunk_bytes"]:
        errors.append("added variable: no chunk-size sample stored")
    summary = json.loads((tmp / "tools" / "upstream" / f"{cid}.json").read_text())
    if "newvar" not in summary["data_vars"]:
        errors.append("added variable: summary not rewritten")

    # A variable sampled while it had no chunks is retried. Still empty: no
    # change. Chunks arrived: the size estimate moves.
    cid = "single-level-surface"
    var = state["collections"][cid]["chunk_bytes"]
    pvar = sorted(var)[0]
    saved = var[pvar]
    var[pvar] = {"mean_bytes": 0.0, "sampled": 0}
    tmp = fresh_copy(parent)
    code, out = run(tmp, fake_bucket(state, pending=(pvar, dict(var[pvar]))), [])
    if "changed=false" not in out:
        errors.append(f"pending sample, still empty: reported a change: {out!r}")
    tmp = fresh_copy(parent)
    code, out = run(tmp, fake_bucket(state, pending=(pvar, {"mean_bytes": 5e6, "sampled": 9})), [])
    new = json.loads((tmp / "tools" / "upstream.json").read_text())
    if "changed=true" not in out or new["collections"][cid]["chunk_bytes"][pvar]["sampled"] != 9:
        errors.append(f"pending sample, chunks arrived: not picked up: {out!r}")
    var[pvar] = saved

    tmp = fresh_copy(parent)
    gone = state["collections"]["model-level-wind"]["store"]
    try:
        code, out = run(tmp, fake_bucket(state, gone=gone, era5t={"model-levels": "2099-01-02"}), [])
    except AssertionError as exc:
        code, out = -1, str(exc)
    new = json.loads((tmp / "tools" / "upstream.json").read_text())
    if code != 0 or f"removed_stores={gone}" not in out:
        errors.append(f"vanished store: not reported cleanly ({code}): {out!r}")
    elif new["collections"]["model-level-wind"] != state["collections"]["model-level-wind"]:
        errors.append("vanished store: its state was not kept")
    elif new["collections"]["model-levels"]["attrs"]["valid_time_stop_era5t"] != "2099-01-02":
        errors.append("vanished store: the other stores did not sync")

for e in errors:
    print("FAIL", e)
print("sync checks passed" if not errors else "")
sys.exit(1 if errors else 0)
