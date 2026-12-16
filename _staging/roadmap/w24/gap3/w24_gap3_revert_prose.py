#!/usr/bin/env python
"""w24 GAP-3 follow-up -- revert the 21 prose-only retargets to HEAD bytes.

The w19 ue58-sweep rule wins for prose: a script that recorded where its engine
facts were read keeps the path it read them from.  Functional paths (launcher,
import, constant) stay on E:\\fortnite\\UE_5.9.

Each file was verified first: `git diff` shows only comment/docstring/documentation
lines, one or two per file (dumped to w24_gap3_prose_diffs_before_revert.txt).
All 21 were clean at HEAD before this lane, so `git checkout -- <file>` restores
the exact pre-lane content.

Writes w24_gap3_final.json with the post-revert counts.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(r"E:\GNight")
prose = [l.strip() for l in (HERE / "w24_gap3_prose_list_lf.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
run = json.loads((HERE / "w24_gap3_run.json").read_text(encoding="utf-8"))

def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

reverted = []
for rel in prose:
    p = REPO / rel
    cur = sha(p)
    d = git("diff", "--stat", "--", rel)
    if d.stdout.strip() == "":
        print(f"NO-DIFF {rel} (already at HEAD)")
        continue
    r = git("checkout", "--", rel)
    if r.returncode != 0:
        print(f"FAIL {rel}: {r.stderr.strip()}")
        sys.exit(1)
    after = sha(p)
    check = git("diff", "--quiet", "--", rel)
    ok = check.returncode == 0
    reverted.append({"file": rel, "sha_before_revert": cur, "sha_after_revert": after, "at_head": ok})
    print(f"REVERTED {rel}  at_head={ok}")

# Final accounting.
prose_set = set(prose)
final_changed = [f for f in run["files_changed"] if f not in prose_set]
final_skips = dict(run["skipped"])
for rel in prose:
    final_skips[rel] = ("prose-only provenance: reverted to HEAD per the w19 ue58-sweep rule -- "
                        "the line records where 5.8-era facts were read; retargeting it fabricated a claim.")
final = {
    "engine_target": run["engine_target"],
    "before_files": 230,
    "before_lines": 243,
    "files_changed": final_changed,
    "replacements": sum(c["replacements"] for c in run["changes"] if c["file"] in set(final_changed)),
    "skipped": final_skips,
    "prose_reverted": reverted,
    "unresolved": [],
}
(HERE / "w24_gap3_final.json").write_text(json.dumps(final, indent=1), encoding="utf-8")
print(f"\nfinal: changed={len(final_changed)} replacements={final['replacements']} "
      f"skipped={len(final_skips)} reverted={len(reverted)}")
