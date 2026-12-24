#!/usr/bin/env python3
"""Run every Python example in the published agent guides against the real stores.

Each ```python block in catalog/**/AGENTS.md runs in a fresh interpreter, and so does
each collection README's quickstart. README.md files are generated partly from
upstream metadata, so a README block runs only when it is exactly the
quickstart that tools/build_catalog.py writes from repository configuration;
any other Python block in a README fails the test without running. The
next fenced block after it must be ```text, and the example's output must
equal that block, so a stated result cannot drift from what the code prints.
An example with no stated output fails, so none goes unchecked.

The examples read the public ARCO-ERA5 bucket and the published catalog, so
this runs only when ERA5_QUERY_REMOTE=1 (the weekly docs-check workflow and
the verify step of the sync). Without it the test lists the blocks and passes.
Needs xarray, zarr, gcsfs, fsspec and aiohttp.
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FENCE = re.compile(r"```(\w+)\n(.*?)```", re.S)
# Any Markdown fence that opens a Python block: backticks or tildes, with or
# without a space before the language.
ANY_PY_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})\s*(python|py)\b", re.M | re.I)
REMOTE = os.environ.get("ERA5_QUERY_REMOTE") == "1"

sys.path.insert(0, str(ROOT / "tools"))
import build_catalog  # noqa: E402

# The trusted quickstart code for each collection README, rebuilt from
# tools/stores.yaml and the committed summaries.
cfg, _state, summaries, _previews = build_catalog.load_inputs()
trusted = {}
for cid, coll in cfg["collections"].items():
    rel = Path("catalog") / coll["subcatalog"] / cid / "README.md"
    code = FENCE.findall(build_catalog.quickstart(cid, coll, cfg, summaries[cid]))
    trusted[rel] = [body for lang, body in code if lang == "python"]

blocks = []
errors = []
docs = sorted([*(ROOT / "catalog").rglob("AGENTS.md"), *(ROOT / "catalog").rglob("README.md")])
for md in docs:
    rel = md.relative_to(ROOT)
    text = md.read_text()
    fences = FENCE.findall(text)
    if md.name == "README.md":
        found = [b for lang, b in fences if lang == "python" and b in trusted.get(rel, [])]
        if len(ANY_PY_FENCE.findall(text)) != len(found):
            errors.append(f"{rel}: a Python block that is not the generated quickstart; not run")
            continue
    for i, (lang, body) in enumerate(fences):
        if lang != "python":
            continue
        if md.name == "README.md" and body not in trusted.get(rel, []):
            errors.append(f"{rel}: a Python block that is not the generated quickstart; not run")
            continue
        expect = fences[i + 1][1] if i + 1 < len(fences) and fences[i + 1][0] == "text" else None
        blocks.append((rel, body, expect))

errors += [f"{where}: example {n} has no ```text block with its output after it"
           for n, (where, _body, expect) in enumerate(blocks) if expect is None]

if not REMOTE:
    for e in errors:
        print("FAIL", e)
    print(f"{len(blocks)} Python examples found; set ERA5_QUERY_REMOTE=1 to run them")
    sys.exit(0 if blocks and not errors else 1)

with tempfile.TemporaryDirectory() as tmp:
    for n, (where, body, expect) in enumerate(blocks):
        script = Path(tmp) / f"example_{n}.py"
        script.write_text(body)
        proc = subprocess.run([sys.executable, "-I", str(script)], capture_output=True,
                              text=True, cwd=tmp, timeout=900)
        if proc.returncode != 0:
            errors.append(f"{where}: example {n} failed:\n{proc.stderr[-2000:]}")
        elif expect is None:
            continue
        elif proc.stdout.strip() != expect.strip():
            errors.append(f"{where}: example {n} printed\n{proc.stdout}\nbut the guide says\n{expect}")
        else:
            print(f"ok {where} example {n}")
for e in errors:
    print("FAIL", e)
sys.exit(1 if errors else 0)
