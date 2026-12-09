# w19 editor pack — manifest

**Status: AUTHORED, NOT RUN.** Nothing in this directory has been executed in an
editor by the lane that wrote it (`w19-pack-core`). The runner was parse-checked
and its fail-closed path was exercised; the probe was byte-compiled. The three
scripts written by the parallel `w19-pack-pie` lane (`level_frames.py`,
`pie_carousel.py`, `cs03_reshoot.py`) **are on disk as of 2026-12-10** (33 886 /
21 859 / 36 574 B, mtimes 00:20 / 00:13 / 00:13) and their marker literals were
re-verified in source this session — the runner still verifies the marker literal
exists in each script *before* spending an editor process on it.

> **`render_gates` is superseded — `render_gates.py` was never authored;**
> **`level_frames.py` is that stage.** The w19-pack-pie lane delivered
> `level_frames.py` in its place: per-level 5.9 migration-warning triage, one
> frame per level, and the two live rotator dumps. It is read-only (no save) and
> runs **one map per bounded process**, selected by the env var `W19_LEVEL`
> (`level_frames.py:131`; default `L_ParkNight`). The stage table, the
> `[ValidateSet]`, and every example below name `level_frames` only.

Owner of this manifest, `w19_run.ps1` and `tower_nav_probe.py`: lane
`w19-pack-core`. The lane launches no editor, no UBT, no build, and writes only
under `_staging/roadmap/w19/` plus its receipt `_staging/roadmap/w19_notes_core.md`.

---

## 1. Stages

One stage per invocation: `.\w19_run.ps1 -Stage <name>`.

| Stage | Script (owner) | Completion marker | PASS pattern | Editor mode | Timeout |
|---|---|---|---|---|---|
| `level_frames` | `w19\level_frames.py` (w19-pack-pie) | `W19 LEVEL_FRAMES VERDICT:` (the verdict line itself) | `W19 LEVEL_FRAMES VERDICT: PASS` | RHI, no MCP, `-ExecutePythonScript=`; one map per process via `W19_LEVEL` | 2400 s |
| `pie_carousel` | `w19\pie_carousel.py` (w19-pack-pie) | `W19 PIE_CAROUSEL DONE` | `W19 PIE_CAROUSEL VERDICT: PASS` | RHI, no MCP, `-ExecCmds="py …"` | 2100 s |
| `cs03_reshoot` | `w19\cs03_reshoot.py` (w19-pack-pie) | `W19 CS03 RESHOOT DONE` | `W19 CS03 RESHOOT VERDICT: PASS` | RHI, MCP server, `-ExecCmds="py …"` | 2700 s |
| `nav_probe` | `w19\tower_nav_probe.py` (w19-pack-core) | `NAV_PROBE VERDICT:` (the verdict line itself) | `NAV_PROBE VERDICT: PASS` | `-nullrhi`, `-ExecutePythonScript=` | 900 s |

Launch shape for every stage: `UnrealEditor.exe <uproject> -unattended -nopause
-nosplash -log -NoLiveCoding -ForceEnablePython -abslog=<log>` plus the mode
flags above, plus the DDC graph described in `w19_run.ps1`'s `-DdcGraph`
comment (the IPv6-down / Zen workaround measured on this host 2026-12-09).
`-ExecCmds="py …"` keeps the editor alive after the script returns; the runner
kills it. `-ExecutePythonScript=` lets the editor quit by itself — that is the
`level_frames` and `nav_probe` route (both complete their work synchronously).

`level_frames` covers **one map per bounded process**: the stage table's default
env is `@{ W19_STAGE = 'level_frames'; W19_LEVEL = 'L_ParkNight' }`; a caller
selects another map with `-Env @{ W19_LEVEL = 'L_TowerNight' }` (keys are merged
over the stage table's own env, so `W19_STAGE` need not be repeated). Covering
all four maps therefore costs four bounded invocations, each with its own log
copy — by design, so one bad map cannot take the other three down with it.

### Marker contract

The marker strings are the contract between this runner and the lane that
writes each script. Before launching, the runner reads the target script and
requires the marker string to be present in its source:

- **script missing** → `W19_RUN VERDICT: FAIL cannot start: no script at …`, exit 1;
- **marker not found in the script** → `W19_RUN VERDICT: FAIL cannot start:
  marker '…' is not present in …`, exit 1, no editor launched.

If a lane's wording legitimately differs, pass `-Marker '<literal>'` and
`-PassPattern '<regex>'`. The check is skipped when `-ScriptPath` or `-Marker`
is supplied (the caller then owns the contract). A stage that never prints its
marker ends as `MARKER … found=False` after the timeout, then exit 1 — the
mismatch is visible in the log copy even when the preflight was bypassed.

### Runner exit codes

| Code | Meaning |
|---|---|
| 0 | PASS — marker found, stage's PASS pattern matched |
| 1 | FAIL — cannot start (missing script/marker), marker missing, PASS pattern absent, or log copy failed |
| 2 | REFUSED — an `UnrealEditor`/`UnrealEditor-Cmd` process was already alive |
| 3 | UNVERIFIED — marker found and the stage itself printed UNVERIFIED; a legitimate stage outcome, **not** a pass; report NOT DONE |

The runner gates on **log text**, never on a process exit code: under
`-ExecutePythonScript`/`-ExecCmds` the editor's exit status is the editor's,
not the script's. A stage script that raises prints no verdict and ends as
`marker_found=False` (exit 1) with the traceback in the log copy.

### Artifacts

- `_staging/roadmap/w19/logs/<tag>_<UTC>.log` — the live `-abslog` file;
- `_staging/roadmap/w19/logs/<tag>_<UTC>.log.copy` — the post-mortem copy, made
  after the editor is proven dead (the engine holds its log open until then);
- `_staging/roadmap/w19/tower_nav_probe_<UTC>.json` + `tower_nav_probe.json` —
  the nav probe's data (only the `nav_probe` stage writes a JSON here).

---

## 2. What each stage proves — and does NOT prove

### `nav_probe` — `tower_nav_probe.py` (this lane, full detail)

**Proves (all measured in one editor process):**

1. `L_TowerNight` was loaded into the editor world and its name asserted three
   independent ways — `LevelEditorSubsystem.get_current_level()` → ULevel path;
   `GameplayStatics.get_current_level_name(world, False)`, the documented
   `World->GetMapName()` wrapper; the world object's own name — **plus** the
   engine's own editor-load witness `Cmd: MAP LOAD FILE=…/L_TowerNight.umap`
   scanned from a pre-load log offset (and the `RebuildAll building NavData …
   agent radius 44.0` bake line, recorded when present).
2. Navmesh coverage over the level's real static-mesh AABB, 21×21 grid, with an
   **explicit** `query_extent=(200,200,400)` cm on every projection — never the
   `(0,0,0)` default that matches nothing.
3. The 11-plane z sweep (`z=0…2200`) over the same XY footprint, so "no navmesh"
   is distinguishable from "navmesh above the floor".
4. The live `RecastNavMesh` agent values (authored config expectation: 44/196).
5. A **geometric** island count at three z tolerances over the sampled grid.

**Does NOT prove:**

- the path-based island count or adjacency — `find_path_to_location_synchronously`
  links 0/840 grid-adjacent pairs even on the healthy park mesh, so path
  adjacency is **skipped by construction** in a single-map process (no park
  control) and is never used in the verdict;
- that the reported island count is the navmesh graph — it is an **upper bound**
  over the sampled grid (`navmesh_probe.py:365-373` states this);
- PIE gameplay, threat pathing, or that the level is complete art;
- the identical number Stage A reported: Stage A's instrument passed a
  `(300,300,300)` extent, this probe passes the W19 brief's `(200,200,400)`.
  Same method family, **not** an identical instrument — compare answers, not
  decimal places.

**Verdict semantics:** `PASS` = map asserted + load line present on a reload +
at least one probed height hit a navmesh surface. `UNVERIFIED` = map confirmed,
grid ran, but no probed height hit any surface (the probe could not answer —
not the same statement as "the map is broken"). `FAIL` = assert disagreement,
missing load line on a reload, or the measurement raised.

### `level_frames` — `level_frames.py` (w19-pack-pie) — **supersedes `render_gates`**

> **Superseded — `render_gates.py` was never authored; `level_frames.py` is that
> stage.** The draft `render_gates` row was a placeholder contract; the lane that
> writes the scripts delivered per-level frame capture plus 5.9
> migration-warning triage instead, and the stage table now names it.

**Proves:** an editor process loaded one requested map (`W19_LEVEL`), wrote its
frame (> 2000 B), ran the 5.9 migration-warning triage over a window with a
**positive control** (at least one `LogPython:` line, so a zero warning count is
a measurement rather than a dead instrument), and completed the map-specific
rotator scan — then printed its own PASS verdict (`level_frames.py:80-87` states
the exact verdict semantics; the verdict line is also the completion marker).

**Does NOT prove:** that a frame is legible, correctly composed, or passes the
native-`Read` gate — that verdict is a separate step (`AGENTS.md` §4.1: a passing
assertion is a claim about a field; a render is the claim about the screen).
Non-zero warning counts and mis-rotated actors are **reported as findings, not
gated** (`level_frames.py:84-85`). Read-only, no save: it proves nothing about
persistable level edits, and nothing about a packaged build.

**Route note:** the script's own docstring says `-ExecCmds` (`level_frames.py:101`),
but the stage runs it on the **`file`** route. That is sound: the script drives
its work from the w10a `Pump`, whose `start()` sets
`EditorPythonScripting.set_keep_python_script_alive(True)`
(`w10a_common.py:399-408`), so the engine keeps the editor alive after the script
body returns, the pump runs the body, and `_release()` (`w10a_common.py:431-436`)
drops the keep-alive once the verdict and `DONE` lines are printed. The identical
shape is **proven on this install**: `w18_e7_probes.py:412` is pump-based and ran
on the `file` route in the w18 wave (E7 PASS, 2026-12-09). The older
"`-ExecutePythonScript` … UNVERIFIED on 5.9" comment in
`w10a/run_w10a.ps1:106` is superseded by that wave.

### `pie_carousel` — `pie_carousel.py` (w19-pack-pie)

**Proves:** a PIE run reached the script's PASS marker and logged whatever
runtime fields the script records.

**Does NOT prove:** that any cue is *audible* — log fields are not listening,
and a human listen remains owed. Not the packaged night (separate lane, below).

### `cs03_reshoot` — `cs03_reshoot.py` (w19-pack-pie)

**Proves:** the re-shoot ran and wrote its frames under its own gate (per the
w18 plan's fork of the w22 sweep: lens gate, cine-sample span, map assert).

**Does NOT prove:** the **eyes count**. `eyes_clearly >= 17` and
`eyes_incl_slivers >= 20` (`w18_plan.md:90`, transcribed from
`design_cs03.md` §4) is a vision judgment performed on the frames — a
**separate lane/step**, not this stage, and not this runner.

---

## 3. Separate lanes, deliberately NOT stages here

| Item | Why it is not a stage in this pack |
|---|---|
| **Packaged-night run** (over the assembled archive) | Needs the cook/pak/stage/archive pipeline and a packaged `.exe`, not an editor process. It is its own lane. |
| **CS_03 eyes count** | A vision verdict on frames `cs03_reshoot` produces; the stage delivers frames, the count is a separate judgment. |
| **Human audio listen** | No instrument substitutes for it; `voice_play`/`music_bed` log fields are not evidence of audibility. |
| **Suite / build / lint** | `w19_run.ps1` never builds, cooks, or runs UBT. UBT must not run while an editor is open (`AGENTS.md` §2.3: kill → build → relaunch). |

---

## 4. Invocation

```powershell
# read-only tower navmesh probe (nullrhi, ~3-8 min)
.\w19_run.ps1 -Stage nav_probe

# per-level frames + 5.9 warning triage (RHI, no MCP), one map per bounded run
.\w19_run.ps1 -Stage level_frames                                    # L_ParkNight (default)
.\w19_run.ps1 -Stage level_frames -Env @{ W19_LEVEL = 'L_TowerNight' }
.\w19_run.ps1 -Stage level_frames -Env @{ W19_LEVEL = 'L_FactoryNight' }
.\w19_run.ps1 -Stage level_frames -Env @{ W19_LEVEL = 'L_HomeDawn' }

# carousel acceptance night (RHI), longer deadline on a cold DDC
.\w19_run.ps1 -Stage pie_carousel -TimeoutSeconds 2400

# CS_03 re-shoot (RHI + MCP), with a stage-specific env flag
.\w19_run.ps1 -Stage cs03_reshoot -Env @{ W19_CS03_MODE = 'reshoot' }

# an overridden marker pair (skips the source-marker preflight)
.\w19_run.ps1 -Stage level_frames -Marker 'W19 LF DONE' -PassPattern 'W19 LF VERDICT:\s*PASS'
```

Rules enforced by the runner: one editor at a time (exit 2 otherwise); no
build while an editor is open (it never builds); every run is bounded by
`-TimeoutSeconds`; the log is copied only after `alive=0` is proven.

---

## 5. Verification status of this pack (2026-12-09)

| Item | Status |
|---|---|
| `w19_run.ps1` PowerShell parse | **PASS** — `Parser::ParseFile` printed `PARSE OK` (re-run 2026-12-10 after the `level_frames` integration) |
| `w19_run.ps1` stage set after integration | **PASS** — `[ValidateSet]` AST values and a real `-Stage bogus` binding rejection both print `level_frames, pie_carousel, cs03_reshoot, nav_probe`; `render_gates` is gone from both the set and the table |
| `w19_run.ps1` fail-closed path | **PASS** — re-exercised 2026-12-10 with `-Stage level_frames -ScriptPath …\no_such_script.py`: `W19_RUN VERDICT: FAIL cannot start: no script at …`, exit 1, no editor launched (the original 2026-12-09 run proved the same path via the then-named `render_gates`) |
| Marker preflight mechanism | **PASS** — `$src.Contains(marker)` returned True on `tower_nav_probe.py`, False on a control file |
| `tower_nav_probe.py` byte-compile | **PASS** — `python -m py_compile` printed no diagnostics |
| `tower_nav_probe.py` static imports (Pyright 1.1.414) | **4 → 1** `reportMissingImports`: the three w10a helpers resolve at runtime via the `sys.path` insert and carry a line-scoped ignore (analyzers cannot execute a path mutation); the remaining one is `unreal`, the editor-builtin module, intentional. `importlib.util.find_spec` = True for all three helpers |
| `tower_nav_probe.py` lint (pyflakes 4.0.0) | **PASS** — exit 0, no diagnostics |
| `level_frames.py` / `pie_carousel.py` / `cs03_reshoot.py` | **ON DISK, NOT RUN** — measured 2026-12-10: 33 886 / 21 859 / 36 574 B; their marker literals were re-found in source this session (`W19 LEVEL_FRAMES VERDICT:` ×2, `W19 PIE_CAROUSEL DONE` ×2, `W19 CS03 RESHOOT DONE` ×2), so the runner's preflight will pass. Execution remains UNVERIFIED — the orchestrator runs them |
| Any stage actually run in an editor | **NO** — this pack authors scripts; the orchestrator runs them one stage per invocation |
| `tower_nav_probe.py` behavior in PIE/editor | **UNVERIFIED** — all API shapes are copied from `w10a` scripts that already ran on 5.9 (`level_probe.check_identity`, `navmesh_probe.measure`), but this exact composition has not executed |

---

## 6. File map

| File | Owner | Role |
|---|---|---|
| `w19\w19_run.ps1` | w19-pack-core | the one bounded editor runner (4 stages) |
| `w19\tower_nav_probe.py` | w19-pack-core | `nav_probe` stage script (read-only) |
| `w19\level_frames.py` | w19-pack-pie | `level_frames` stage script (supersedes the never-authored `render_gates.py`) |
| `w19\pie_carousel.py` | w19-pack-pie | `pie_carousel` stage script |
| `w19\cs03_reshoot.py` | w19-pack-pie | `cs03_reshoot` stage script |
| `w19\logs\` | runner output | log + log.copy per invocation |
| `w19\w19_manifest.md` | w19-pack-core | this file |
| `_staging\roadmap\w19_notes_core.md` | w19-pack-core | lane receipt |
