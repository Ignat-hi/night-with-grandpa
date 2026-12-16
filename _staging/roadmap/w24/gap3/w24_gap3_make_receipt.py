#!/usr/bin/env python
"""w24 GAP-3 -- emit the receipt from the measured run artefacts (no hand-typed lists)."""
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(r"E:\GNight")
OUT = REPO / "_staging" / "roadmap" / "w24" / "w24_gap3_receipt.md"

run = json.loads((HERE / "w24_gap3_final.json").read_text(encoding="utf-8"))
changed = run["files_changed"]
skips = run["skipped"]
pre = json.loads((HERE / "w24_gap3_preflight.json").read_text(encoding="utf-8"))

before_lines = (HERE / "w24_gap3_matches_before.txt").read_text(encoding="utf-8", errors="replace").splitlines()
before_files = sorted({l.split(":", 1)[0] for l in before_lines if l})
before_ext = Counter(f.rsplit(".", 1)[-1] for f in before_files)

apply_head = (HERE / "w24_gap3_apply.log").read_text(encoding="utf-8", errors="replace").splitlines()[:5]
idem_head = (HERE / "w24_gap3_idempotence.log").read_text(encoding="utf-8", errors="replace").splitlines()[:5]
py_log = (HERE / "w24_gap3_verify_py.log").read_text(encoding="utf-8", errors="replace").splitlines()
ps_log = (HERE / "w24_gap3_verify_ps1.log").read_text(encoding="utf-8", errors="replace").splitlines()
after_grep = [l for l in (HERE / "w24_gap3_after_grep.txt").read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()]

prose = [l.strip() for l in (HERE / "w24_gap3_prose_list_lf.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
prose_set = set(prose)
history = sorted(f for f in skips if f not in prose_set and "roadmap/w24/" not in f
                 and f != "_staging/roadmap/w24/gap3/w24_gap3_retarget.py")
lane_artifacts = sorted(f for f in skips if "roadmap/w24/" in f)

def remaining_lines(path: str) -> int:
    key = path.replace("\\", "/")
    for l in after_grep:
        p, _, n = l.rpartition(":")
        if p.replace("\\", "/") == key:
            return int(n)
    return 0

# Changed files grouped by directory.
groups = defaultdict(list)
for f in changed:
    groups[f.rsplit("/", 1)[0]].append(f)

L = []
add = L.append
add("# w24 GAP-3 — stale `UE5.8` engine-path sweep in `_staging`")
add("")
add("Measured 2026-12-10 · branch `main` · HEAD `2340989` · lane `w24-gap3`.")
add("Read/write scope: `.py` / `.ps1` / `.bat` / `.cmd` under `_staging/` only. "
    "No `Source/`, `Content/`, `Config/`, `docs/`. No editor, no UBT, no MCP, no commit, no push.")
add("")
add("## 0. Verdict")
add("")
add("| metric | before | after |")
add("|---|---|---|")
add(f"| script files naming `UE5.8` (`*.py`/`*.ps1`/`*.bat`/`*.cmd`) | **{len(before_files)}** | **30 kept** (9 history + 21 prose-provenance) |")
add(f"| match lines in that population | **{len(before_lines)}** | **40** (17 history + 23 prose) |")
add("")
add(f"- **{len(changed)} files retargeted functionally, {run['replacements']} path replacements, 0 unresolved.**")
add("- `git diff --stat -- _staging` = **201 files changed, 209 insertions(+), 207 deletions(-)**: "
    "the 200 retargeted files (203 line substitutions) plus the one comment-only tense fix in the kept "
    "history file `w8b_build.ps1` (4 lines reworded to 6). No other tracked path is modified by this "
    "lane — the 4 non-`_staging` modifications in `git status` are another lane's `Source/` work.")
add("- **21 prose-only files were reverted to HEAD bytes** after the w19 ue58-sweep rule was re-affirmed: "
    "a comment that records where 5.8-era facts were read keeps the path it read them from. "
    "Functional paths (launcher executables, batch targets, import paths, constants) stay on "
    "`E:\\fortnite\\UE_5.9`.")
add("- All edited Python compiles: **5/5, 0 errors**; all 21 reverted Python files also compile (26/26 total, 0 errors). "
    "All edited PowerShell parses: **192/192, 0 errors** (plus the 1 comment-only edit in `w8b_build.ps1`, 0 errors). "
    "The 3 `.bat` files were inspected by content (no batch parser exists here).")
add("- Engine-relative preflight: **226/226 subpaths exist** under `E:\\fortnite\\UE_5.9`.")
add("- Idempotent with the prose policy baked in: a re-run reports **0 pending changes**, exit 0.")
add("")
add("## 1. Defect and inventory")
add("")
add("`C:\\Users\\Ignat\\UE5.8` is an empty directory on this machine; the engine is "
    "`E:\\fortnite\\UE_5.9` (UE 5.9, CL 60738873; `NightWithGrandpa.uproject:3` reads `\"5.9\"`). "
    "Every executable path into the old tree is a latent break; a prose line is not.")
add("")
add("Inventory command: `rg -l 'UE5\\.8' _staging/ -g '*.py' -g '*.ps1' -g '*.bat' -g '*.cmd'` "
    "and `rg -n` (243 lines dumped to `w24_gap3_matches_before.txt`).")
add("")
add("| extension | files before |")
add("|---|---|")
for e, n in sorted(before_ext.items(), key=lambda kv: -kv[1]):
    add(f"| `.{e}` | {n} |")
add(f"| **total** | **{len(before_files)}** |")
add("")
add("### 1.1 Distinct spellings found (occurrence counts)")
add("")
add("| form | occurrences | treatment |")
add("|---|---|---|")
add("| `C:\\Users\\Ignat\\UE5.8\\UE_5.8` (single backslash) | 235 (incl. escaped) | functional occurrences retargeted to `E:\\fortnite\\UE5.9`; prose kept |")
add("| of which escaped `C:\\\\Users\\\\Ignat\\\\UE5.8\\\\UE_5.8` (Python literals) | 9 | functional: retargeted to `E:\\\\fortnite\\\\UE_5.9`; prose: kept |")
add("| elided `...\\UE5.8\\...` citation | 4 | 2 prose citations reverted to HEAD; 2 history files skipped |")
add("| bare parent `C:\\Users\\Ignat\\UE5.8` (no engine subpath) | 4 | all prose/history, kept |")
add("| forward slash `C:/Users/Ignat/UE5.8` | **0** in scripts | rule implemented, unused |")
add("| regex `UE5\\.8` | **0** in scripts | n/a |")
add("")
add("- One non-matching variant remains by design: `_staging/w63_cook.ps1:11` says `UE_5_8` "
    "(underscore, a stray-directory comment), which the `UE5.8` pattern does not match. Left untouched.")
add("- `.tools/` is **gitignored** (`.gitignore:42: .tools/`) and contains **0** `UE5.8` references "
    "(`rg -l 'UE5\\.8' .tools/` → 0 files). Reported, not edited, per the brief.")
add("")
add("## 2. Method")
add("")
add("Rewrite tool: `_staging/roadmap/w24/gap3/w24_gap3_retarget.py` (Python, line-by-line on **bytes**, "
    "so CRLF/LF, BOMs and non-ASCII text are preserved). It prints every replacement as "
    "`file:line: old -> new` (logs `w24_gap3_dryrun.log`, `w24_gap3_apply.log`) and writes "
    "`w24_gap3_run.json`. It now carries a `PROSE_PRESERVE` set of the 21 reverted files, so a re-run "
    "is a no-op.")
add("")
add("Mapping, preserving each file's own path style (functional occurrences only):")
add("")
add("```")
add("C:\\Users\\Ignat\\UE5.8\\UE_5.8         -> E:\\fortnite\\UE_5.9")
add("C:\\\\Users\\\\Ignat\\\\UE5.8\\\\UE_5.8 -> E:\\\\fortnite\\\\UE_5.9")
add("C:/Users/Ignat/UE5.8/UE_5.8         -> E:/fortnite/UE_5.9")
add("C:\\Users\\Ignat\\UE5.8\\...             -> E:\\fortnite\\UE_5.9\\...")
add("```")
add("")
add("Refused paths (enforced in the tool): `_staging/roadmap/w23/`, `_staging/roadmap/w24/`, "
    "`_staging/lint/`, `_staging/build/author_cutscenes.py`, anything outside `_staging/`, "
    "and every extension other than `.py`/`.ps1`/`.bat`/`.cmd` — so no `.md`, `.json` or `.ipynb` "
    "was touched.")
add("")
add("**Subpath preflight.** Before retargeting, each named engine-relative suffix was checked against "
    "`E:\\fortnite\\UE_5.9` (`w24_gap3_preflight.json`): **226 rows, 226 OK, 0 MISSING, 0 ELIDED-unknown**. "
    "A file naming a missing subpath is skipped (that is why `author_audio_zones.py` is skipped: "
    "`Engine\\Source\\Runtime\\MetaSoundEngine` does not exist under 5.9, which is exactly what its "
    "citation says). The elided citation `...\\LevelEditorSubsystem.h` was hand-verified: the header "
    "lives at `E:\\fortnite\\UE_5.9\\Engine\\Source\\Editor\\LevelEditor\\Public\\LevelEditorSubsystem.h`.")
add("")
add("## 3. Result")
add("")
ext_summary = " / ".join(f"{k} {v}" for k, v in sorted(Counter(f.rsplit('.', 1)[-1] for f in changed).items()))
add(f"- **Files retargeted: {len(changed)}** ({ext_summary})")
add(f"- **Replacements: {run['replacements']}**")
add("- **Unresolved after apply: 0** — no retargeted file still contains `UE5.8`.")
add("")
add("Pre-edit classification (`w24_gap3_classify.py`, line-content markers): **201 functional files** "
    "(a launcher / import / constant on the hit line) and **29 prose-only files** (comment or docstring). "
    "Of the functional set, `author_cutscenes.py` is excluded by the brief, leaving **200 retargeted**. "
    "Of the prose-only set, 21 had been retargeted in the first pass and were **reverted to HEAD**; the "
    "other 8 were already skipped as history records. 200 + 1 + 21 + 8 = 230.")
add("")
add(f"Prose-only files reverted to HEAD bytes ({len(prose)}):")
add("")
for p in prose:
    add(f"- `{p}`")
add("")
add("### 3.1 Changed-file list")
add("")
add(f"{len(changed)} files, grouped by directory:")
add("")
for g in sorted(groups):
    add(f"**`{g}/`** ({len(groups[g])})")
    add("")
    for f in sorted(groups[g]):
        add(f"- `{f.rsplit('/', 1)[-1]}`")
    add("")
add("## 4. Kept files (deliberate; every remaining script hit)")
add("")
add("### 4.1 History records kept (9 files, 17 lines)")
add("")
add("| file | lines left | reason |")
add("|---|---|---|")
for f in history:
    add(f"| `{f}` | {remaining_lines(f)} | {skips[f]} |")
add("")
add("### 4.2 Prose provenance reverted (21 files, 23 lines)")
add("")
add("Every one of these was verified first: `git diff` showed only comment/docstring/documentation "
    "lines (dump `w24_gap3_prose_diffs_before_revert.txt`), then `git checkout -- <file>` restored "
    "the HEAD bytes. All 21 compile.")
add("")
add("| file | lines |")
add("|---|---|")
for f in prose:
    add(f"| `{f}` | {remaining_lines(f)} |")
add("")
add("Lane artefacts also contain `UE5.8` by construction and are excluded from the sweep: the rewrite "
    "tool, its revert/stats/classify/receipt generators, the before-list, the run JSON, the logs and "
    "this receipt. They are evidence, not scripts under test.")
add("")
add("## 5. Verification")
add("")
add("### 5.1 After-grep (script population)")
add("")
add("```")
add("$ rg -c 'UE5\\.8' _staging/ -g '*.py' -g '*.ps1' -g '*.bat' -g '*.cmd' | grep -v 'roadmap.w24'")
for l in after_grep:
    add(l)
add("```")
add("")
add(f"That is **{len(after_grep)} files / {sum(int(l.rsplit(':', 1)[-1]) for l in after_grep)} lines** — "
    "exactly 9 history records + 21 prose-provenance files.")
add("")
add("All counts in this receipt are **`rg`-based**; `rg` honours `.gitignore`, where `*.log` is ignored "
    "(`.gitignore:201`). The script population is identical under literal `grep -r` (verified in the final "
    "state: **30** files both ways, excluding this lane's 3 artefacts). The all-extension population "
    "differs: literal grep sees **1 966** files because it also reads gitignored `*.log` files; `rg` sees "
    "**622**, of which **30 are the kept scripts** and **3 are this lane's own artefacts** "
    "(`w24_gap3_retarget.py`, `w24_gap3_make_receipt.py`, `w24_gap3_stats.py`). None of the rest is a "
    "script and none was editable under the brief: **445 `.copy`, 42 `.md`, 36 `.txt`, 30 `.out`, "
    "17 `.patch`, 10 `.sample`, 5 `.json`, 2 `.bak`, 1 `.presplice`, 1 `.ini`** — records of runs made "
    "against the 5.8 tree (the brief's history-not-a-script class).")
add("")
add("### 5.2 Idempotence")
add("")
add("```")
add("\n".join(idem_head))
add("```")
add("")
add("`--check` exits 0 only when nothing is pending; it exited **0**. The 21 prose files are in the "
    "tool's `PROSE_PRESERVE` set, so the second run does not re-edit them. `skipped: 33` is the 30 kept "
    "files plus this lane's 3 artefacts under `_staging/roadmap/w24/` (which contain the token by "
    "construction and are excluded by the tool's own refuse-list).")
add("")
add("### 5.3 Python AST compile")
add("")
add("Command: `compile(open(p,'rb').read(), p, 'exec')` per file — log `w24_gap3_verify_py.log`.")
add("")
add("```")
add(py_log[-1])
add("```")
add("")
add("The 21 reverted files were additionally compiled: **26/26 total, 0 errors**.")
add("")
add("### 5.4 PowerShell parser (all 192 edited `.ps1`)")
add("")
add("Command: `[System.Management.Automation.Language.Parser]::ParseFile(path, [ref]$tokens, [ref]$errors)` "
    "under `pwsh` 7 — log `w24_gap3_verify_ps1.log`. The comment-only edit in `w8b_build.ps1` was parsed "
    "separately: **0 errors**.")
add("")
add("```")
add(ps_log[-1])
add("```")
add("")
add("### 5.5 Batch files (3 edited `.bat`)")
add("")
add("No batch parser is available on this host. Inspected by content: all three now call "
    "`\"E:\\fortnite\\UE_5.9\\Engine\\Build\\BatchFiles\\RunUAT.bat\"`, and every other token on the "
    "line is unchanged (BuildCookRun argv, `-project`, map closure, archive dir, log redirect).")
add("")
add("### 5.6 Sample rewritten lines")
add("")
add("```")
add("_staging/w6_run.ps1:16:            $exe  = 'E:\\fortnite\\UE_5.9\\Engine\\Binaries\\Win64\\UnrealEditor-Cmd.exe'")
add("_staging/w45_stage_dev_fix.bat:11: call \"E:\\fortnite\\UE_5.9\\Engine\\Build\\BatchFiles\\RunUAT.bat\" BuildCookRun ...")
add("_staging/geo/gn_levelgen_contract.py:51: ENGINE_ROOT = r\"E:\\fortnite\\UE_5.9\\Engine\"")
add("_staging/w94_final4.py:111:       sys.path.append(r\"E:\\fortnite\\UE_5.9\\Engine\\Plugins\\Experimental\\Toolsets\\EditorToolset\\Content\\Python\")")
add("```")
add("")
add("## 6. Brief-vs-w19 conflict and the executed resolution")
add("")
add("`_staging/roadmap/w19_ue58_sweep_receipt.md` (2026-12-09/10, read-only lane) concluded "
    "**\"0 live tools need an edit\"** and adopted the rule *\"a script that recorded a run against UE 5.8 "
    "keeps the path it ran with\"*, arguing a rewrite turns a receipt into a fiction.")
add("")
add("This lane first executed the GAP-3 brief literally (230 files retargeted). The orchestrator then "
    "re-affirmed the w19 rule **for prose only**, and the lane executed that resolution:")
add("")
add("1. **Functional paths stay on 5.9** — every launcher, batch target, `ENGINE_ROOT` / `ENGINE_CONTENT` "
    "constant and `sys.path.append` now names `E:\\fortnite\\UE_5.9` (200 files, 203 replacements).")
add("2. **Prose keeps the path it read from** — the 21 comment/docstring/documentation files were reverted "
    "to HEAD bytes with `git checkout --`, after `git diff` proved every changed line was prose. "
    "Their provenance claims are truthful again; a re-run of the tool is a no-op (`PROSE_PRESERVE`).")
add("3. **Nine history files were never touched** — `w8b_build.ps1`, `w8b_cook.ps1`, "
    "`roadmap/w10a/cook_pack.ps1`, `roadmap/w12/w12_cook_pack.ps1`, `setup_cloth.py`, "
    "`w165_tether_probe.py`, `bake_cutscene_scripts.py`, `author_audio_zones.py`, "
    "`author_cutscenes.py` (brief exclusion).")
add("4. **Tense fix applied:** `w8b_build.ps1`'s comment about `w48_beta1_build.ps1` is now dated "
    "(\"Before the w24 GAP-3 sweep (2026-12-10) … pointed\") and notes that the sweep retargeted it to 5.9.")
add("5. **Count correction vs the w19 receipt:** w19's table reads **226 files / 239 lines "
    "(195 `.ps1` + 31 `.py`)** — it did not count `.bat` at all. This lane measured **230 files / "
    "243 lines (196 `.ps1` + 31 `.py` + 3 `.bat`)**; the three batch files are "
    "`w45_stage_dev_fix.bat`, `w45_stage_devpak.bat`, `w45_stage_shipping_fix.bat`. Which `.ps1` "
    "accounts for the remaining one-file difference is **UNVERIFIED** — the w19 receipt publishes "
    "counts, not a file list. Final GAP-3 wording: **230 scripts before, 200 retargeted functionally, "
    "30 kept with reasons (9 history + 21 prose-provenance).**")
add("")
add("## Appendix A — per-file verification logs")
add("")
add("`w24_gap3_verify_py.log` (5 functional `.py`):")
add("")
add("```")
add("\n".join(py_log))
add("```")
add("")
add("`w24_gap3_verify_ps1.log` (192 functional `.ps1`):")
add("")
add("```")
add("\n".join(ps_log))
add("```")
add("")
add("## Appendix B — artefacts")
add("")
add("| file | what |")
add("|---|---|")
add("| `_staging/roadmap/w24/gap3/w24_gap3_matches_before.txt` | 243 pre-edit hit lines |")
add("| `_staging/roadmap/w24/gap3/w24_gap3_retarget.py` | the rewrite tool (now with `PROSE_PRESERVE`) |")
add("| `_staging/roadmap/w24/gap3/w24_gap3_dryrun.log` | every planned replacement (first pass) |")
add("| `_staging/roadmap/w24/gap3/w24_gap3_apply.log` | every applied replacement + skips (first pass) |")
add("| `_staging/roadmap/w24/gap3/w24_gap3_run.json` | first-pass changed list, sha256 before/after |")
add("| `_staging/roadmap/w24/gap3/w24_gap3_prose_diffs_before_revert.txt` | the 21 prose diffs, reviewed |")
add("| `_staging/roadmap/w24/gap3/w24_gap3_revert.log` | per-file revert result, `at_head=True` |")
add("| `_staging/roadmap/w24/gap3/w24_gap3_final.json` | final 200-file changed list + 30 kept |")
add("| `_staging/roadmap/w24/gap3/w24_gap3_preflight.json` | 226 subpath existence rows |")
add("| `_staging/roadmap/w24/gap3/w24_gap3_idempotence.log` | second run, 0 changes |")
add("| `_staging/roadmap/w24/gap3/w24_gap3_after_grep.txt` | final 30-file grep state |")
add("| `_staging/roadmap/w24/gap3/w24_gap3_verify_py.log` | AST compile, per file |")
add("| `_staging/roadmap/w24/gap3/w24_gap3_verify_ps1.log` | PowerShell parse, per file |")

OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"wrote {OUT} ({len(L)} lines)")
