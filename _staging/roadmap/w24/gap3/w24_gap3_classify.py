#!/usr/bin/env python
"""w24 GAP-3 -- classify the 243 pre-edit hit lines as functional vs prose."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
src = (HERE / "w24_gap3_matches_before.txt").read_text(encoding="utf-8", errors="replace")

FUNCTIONAL_MARKERS = (
    "Start-Process", "$exe", "$editor", "$build", "$uat", "$proc",
    'call "', "sys.path.append", "ENGINE_ROOT", "ENGINE_CONTENT",
)

files = {}
for line in src.splitlines():
    if not line:
        continue
    path, rest = line.split(":", 1)
    files.setdefault(path, []).append(rest)

functional, prose = [], []
for path, lines in sorted(files.items()):
    if any(m.lower() in l.lower() for l in lines for m in FUNCTIONAL_MARKERS):
        functional.append(path)
    else:
        prose.append(path)

print(f"files={len(files)} functional={len(functional)} prose_only={len(prose)}")
print("\nPROSE-ONLY FILES:")
for p in prose:
    print(f"  {p}")
