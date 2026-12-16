#!/usr/bin/env python
"""w24 GAP-3 -- exact before/after statistics for the receipt."""
import json
from collections import Counter
from pathlib import Path

B = chr(92)
HERE = Path(__file__).resolve().parent
before = (HERE / "w24_gap3_matches_before.txt").read_text(encoding="utf-8", errors="replace")
lines = before.splitlines()
print(f"before files={len({l.split(':', 1)[0] for l in lines if l})} lines={len(lines)} occurrences={before.count('UE5.8')}")

# Normalise doubled backslashes, then classify every token occurrence.
flat = before.replace(B * 2, B)
root = flat.count("C:" + B + "Users" + B + "Ignat" + B + "UE5.8" + B + "UE_5.8")
elided = flat.count("UE5.8" + B + "...")
total = flat.count("UE5.8")
escaped = before.count("C:" + B * 2 + "Users" + B * 2 + "Ignat" + B * 2 + "UE5.8")
print(f"styles: root={root} elided={elided} bare_parent={total - root - elided} total={total} escaped_style={escaped}")

run = json.loads((HERE / "w24_gap3_run.json").read_text(encoding="utf-8"))
print(f"run: changed={len(run['files_changed'])} replacements={run['replacements']} skipped={len(run['skipped'])}")
exts = Counter(f.rsplit(".", 1)[-1] for f in run["files_changed"])
print("changed by ext:", dict(sorted(exts.items())))

pf = json.loads((HERE / "w24_gap3_preflight.json").read_text(encoding="utf-8"))
print("preflight rows:", len(pf), "statuses:", dict(Counter(p["status"] for p in pf)))
print("missing rows:", [(p["file"], p["line"], p["suffix"]) for p in pf if p["status"] == "MISSING"])
