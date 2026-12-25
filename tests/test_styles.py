#!/usr/bin/env python3
"""tools/build_catalog.py rejects a style that does not select one written map.

Each case changes one configured style and expects check_styles to stop the
build before it writes anything: a missing selection, a level or model level
the store does not have, a time outside the written range, off the hour or
not a date, a coordinate in place of a mappable variable, a duplicate id, and
the reserved id `preview`.
"""
import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_catalog  # noqa: E402

cfg, state, summaries, _previews = build_catalog.load_inputs()
errors = []


def expect_reject(name: str, cid: str, change) -> None:
    coll = copy.deepcopy(cfg["collections"][cid])
    change(coll["styles"])
    try:
        build_catalog.check_styles(cid, coll, state["collections"][cid], summaries[cid])
    except SystemExit:
        return
    errors.append(f"{name}: accepted")


for cid in ("single-and-pressure-levels", "model-levels"):
    coll = cfg["collections"][cid]
    try:
        build_catalog.check_styles(cid, coll, state["collections"][cid], summaries[cid])
    except SystemExit as exc:
        errors.append(f"{cid}: the configured styles are rejected: {exc}")

geo = "single-and-pressure-levels"
idx = next(i for i, s in enumerate(cfg["collections"][geo]["styles"]) if "level" in s["sel"])
expect_reject("no level", geo, lambda st: st[idx]["sel"].pop("level"))
expect_reject("level 501", geo, lambda st: st[idx]["sel"].update(level=501))
expect_reject("time 2099", geo, lambda st: st[0]["sel"].update(time="2099-01-01T00:00:00"))
expect_reject("time 12:30", geo, lambda st: st[0]["sel"].update(time="2025-07-15T12:30:00"))
expect_reject("time Feb 30", geo, lambda st: st[0]["sel"].update(time="2025-02-30T12:00:00"))
expect_reject("time with Z", geo, lambda st: st[0]["sel"].update(time="2025-07-15T12:00:00Z"))
expect_reject("date only", geo, lambda st: st[0]["sel"].update(time="2025-07-15"))
expect_reject("nanoseconds", geo,
              lambda st: st[0]["sel"].update(time="2025-07-15T12:00:00.000000001"))
expect_reject("level true", geo, lambda st: st[idx]["sel"].update(level=True))
expect_reject("hybrid true", "model-levels", lambda st: st[0]["sel"].update(hybrid=True))
expect_reject("coordinate", geo, lambda st: st[0].update(variable="time"))
expect_reject("duplicate id", geo, lambda st: st[1].update(id=st[0]["id"]))
expect_reject("id preview", geo, lambda st: st[0].update(id="preview"))
expect_reject("hybrid 138", "model-levels", lambda st: st[0]["sel"].update(hybrid=138))

for e in errors:
    print("FAIL", e)
print("style checks passed" if not errors else "")
sys.exit(1 if errors else 0)
