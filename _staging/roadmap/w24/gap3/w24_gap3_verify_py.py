#!/usr/bin/env python
"""w24 GAP-3 -- AST-compile every edited .py and report the per-file error count."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(r"E:\GNight")
src = HERE / "w24_gap3_final.json" if (HERE / "w24_gap3_final.json").exists() else HERE / "w24_gap3_run.json"
run = json.loads(src.read_text(encoding="utf-8"))
files = [REPO / f for f in run["files_changed"] if f.endswith(".py")]

bad = 0
for p in files:
    try:
        compile(p.read_bytes(), str(p), "exec")
        print(f"OK 0 errors  {p.relative_to(REPO).as_posix()}")
    except SyntaxError as e:
        bad += 1
        print(f"FAIL 1 error  {p.relative_to(REPO).as_posix()}: {e}")
print(f"\nAST COMPILE VERDICT: files={len(files)} failed={bad}")
sys.exit(1 if bad else 0)
