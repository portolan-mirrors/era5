#!/usr/bin/env python3
"""The committed catalog is exactly what tools/build_catalog.py produces.

Copies the repository's inputs to a scratch directory, builds there, and
compares every generated file with the committed one. A hand edit to a
generated README or collection.json fails here; edit tools/stores.yaml or
tools/build_catalog.py instead. Needs PyYAML.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GENERATED = ("catalog.json", "collection.json", "README.md")

with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    shutil.copytree(ROOT / "tools", t / "tools")
    shutil.copytree(ROOT / "catalog", t / "catalog",
                    ignore=shutil.ignore_patterns(*GENERATED))
    subprocess.run([sys.executable, str(t / "tools" / "build_catalog.py")], check=True)
    errors = []
    for path in sorted((ROOT / "catalog").rglob("*")):
        if path.name not in GENERATED:
            continue
        rel = path.relative_to(ROOT)
        built = t / rel
        if not built.exists():
            errors.append(f"{rel}: committed but not generated")
        elif built.read_text() != path.read_text():
            errors.append(f"{rel}: differs from the build output; rerun tools/build_catalog.py")
    for path in sorted((t / "catalog").rglob("*")):
        if path.name in GENERATED and not (ROOT / path.relative_to(t)).exists():
            errors.append(f"{path.relative_to(t)}: generated but not committed")
for e in errors:
    print("FAIL", e)
print("build is reproducible" if not errors else "")
sys.exit(1 if errors else 0)
