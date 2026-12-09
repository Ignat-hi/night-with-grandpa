# w19-pack-core — lane receipt (2026-12-09)

Scope: author the **editor-pack core** for wave 19 — the one bounded runner, the
read-only tower navmesh probe, and the manifest. This lane launched no editor,
no UBT, no build, and ran no stage. All `file:line` citations below are from
commands run in THIS session; anything not measured is marked `UNVERIFIED`.

## 1. Deliverables (absolute paths)

| File | Role |
|---|---|
| `E:\GNight\_staging\roadmap\w19\w19_run.ps1` | single-stage bounded editor runner (`level_frames` / `pie_carousel` / `cs03_reshoot` / `nav_probe`; stage set updated 2026-12-10 — see §7) |
| `E:\GNight\_staging\roadmap\w19\tower_nav_probe.py` | `nav_probe` stage: `L_TowerNight` three-way map assert + navmesh coverage / 11-plane sweep / geometric islands |
| `E:\GNight\_staging\roadmap\w19\w19_manifest.md` | stage table, marker contract, exit codes, proves / does-not-prove, separate lanes |
| `E:\GNight\_staging\roadmap\w19_notes_core.md` | this receipt |

`level_frames.py`, `pie_carousel.py`, `cs03_reshoot.py` belong to the parallel
`w19-pack-pie` lane. At the original authoring time none of the three was on
disk; **all three landed 2026-12-10** (`level_frames.py` supersedes the
never-authored `render_gates.py` — see §7). The runner references them by
filename and fails closed if they (or their markers) are absent. No file outside
`_staging/roadmap/w19/` and this receipt was written.

## 2. Reuse map (read, not reinvented)

- Runner template: `_staging/roadmap/w18/w18_run.ps1` — launch/poll/kill/copy
  structure; the three carried notes (Console-only in bool functions,
  single-line `-f`, UTF-16 `PackageRestoreData`); exit codes 0/1/2/3.
- `_staging/roadmap/w10a/w10a_common.py:260` `load_level(path, DISCARD)`;
  `:49-84` live `-abslog` resolution (`W10A_ABSLOG` first, then the editor
  command line); `:174` `log()`; `:189` `attempt()`; `:381` `Pump`.
- `_staging/roadmap/w10a/level_probe.py:89` `check_identity(short, do_load=True)`
  — the three-way map assert + actor census reused verbatim by the probe.
- `_staging/roadmap/w10a/navmesh_probe.py:94` `proj()` with an explicit
  `EXT`; `:136` `scan_grid()`; `:166` `islands()`; `:229` `agent_measure()`;
  `:308` `measure()` (coverage grid over the static-mesh AABB, the
  `C.PLANE_SWEEPS["L_TowerNight"]` 11-plane sweep, and the geometric island
  flood fill at three z tolerances). This is the module that produced the
  Stage A numbers, so the w19 probe is the same instrument, not a lookalike.
- Read-only script style: `_staging/roadmap/materials/slot_dump.py` (module
  docstring carrying API traps, `write_through=True` stdout, no bare except,
  verdict lines at the end).

Probe-specific choices:

- `NP.EXT` is rebound to the W19 brief's explicit `(200,200,400)` cm before any
  projection (`tower_nav_probe.py`, `QUERY_EXTENT`); the w10a default is
  `(300,300,300)` (`w10a_common.py:135`). The header says so, and the JSON
  records both.
- Path adjacency is **skipped by construction** (single-map process — no park
  control), so `find_path_to_location_synchronously`, known to link 0/840 even
  on a healthy mesh, cannot contaminate the island number. The verdict line
  reports `islands_geometric` only, with `largest`.
- `C.ensure_dirs()` is deliberately not called: it creates w10a's `SHOTS` /
  `MASTER_JSON` directories and this lane writes only under `w19/`.

## 3. Validation run this session (bounded)

1. PowerShell parse check of `w19_run.ps1`:
   `[System.Management.Automation.Language.Parser]::ParseFile(...)` →
   **`PARSE OK`**.
2. `python -m py_compile tower_nav_probe.py` → **no diagnostics** (run three
   times: before edits, after the two cleanup edits, and after the final
   reason-text edit — every run printed `PY_COMPILE OK`).
3. Fail-closed preflight, end to end, **no editor launched**:
   `.\w19_run.ps1 -Stage render_gates` with the script absent printed
   `W19_RUN VERDICT: FAIL cannot start: no script at
   E:\GNight\_staging\roadmap\w19\render_gates.py` and **`EXITCODE=1`**.
4. Marker-scan mechanism: `$src.Contains("NAV_PROBE VERDICT:")` returned
   `probe_has_marker=True` on `tower_nav_probe.py` and `agents_has_marker=False`
   on a control file — the check can both pass and fail.
5. Import path, proven without the editor: `importlib.util.find_spec` after
   inserting the `__file__`-derived candidate printed
   `candidate E:\GNight\_staging\roadmap\w10a is_dir True` and
   `w10a_common resolvable=True`, `level_probe resolvable=True`,
   `navmesh_probe resolvable=True` (find_spec locates the modules without
   executing them, so no `unreal` is needed for this check).
6. Pyright 1.1.414 on the probe: before suppression, **4**
   `reportMissingImports` (`unreal`, `w10a_common`, `level_probe`,
   `navmesh_probe`); after it, exactly **1** — `Import "unreal" could not be
   resolved`, the editor-builtin module that cannot exist outside the editor.
   `pyflakes` 4.0.0: exit 0, no diagnostics.

### 3.1 Import-path decision (Pyright advisory, same day)

The three helper modules are imported as libraries from the **sibling**
directory `E:\GNight\_staging\roadmap\w10a\`. The runtime decision in
`tower_nav_probe.py`, stated in the file itself:

1. derive the candidate from `__file__` — `Path(__file__).resolve().parent.parent
   / "w10a"` — and accept it only if `is_dir()`;
2. otherwise fall back to the absolute `E:\GNight\_staging\roadmap\w10a`
   (`-ExecutePythonScript` does not guarantee `__file__`; `slot_dump.py:106-107`
   keeps the same fallback for the same reason);
3. insert the result into `sys.path` **before** the imports. A bare import
   without this insert would fail at editor run time — this was already in the
   file from the first write; the advisory was correct about the requirement
   and the fix was already present.

Pyright cannot see a `sys.path` mutation — it is a static analyzer — so the
three helper imports carry a **line-scoped** `# pyright: ignore[reportMissingImports]`
with the reason in a comment; `unreal` is deliberately left flagged as the one
import no static checker can resolve. There is no `pyrightconfig.json` and no
`[tool.pyright]` section in this repo (checked this session), and creating a
repo-root config is outside this lane's owned paths, so per-line suppression
was the correct scope. No w10a logic was forked or copied: the modules are
imported, not reimplemented; the same runtime `sys.path` pattern is what
`level_probe.py:39` and `navmesh_probe.py:39` use themselves.

## 4. Measured finding: the w10a load-line scan misses the real editor-load line

`level_probe.py:154` scans the live log for
`(Loading map|Bringing World|LoadMap|LogWorld).*<short>`. The engine's actual
editor-load witness on this build is a different line, measured in the w18 E7
log copy this session:

- `_staging/roadmap/w18/logs/w18_e7_probes_20261209-112931Z.log.copy:2789` —
  `Cmd: MAP LOAD FILE="../../../../../GNight/Content/GrandpaNight/Maps/L_TowerNight.umap" TEMPLATE=0 SHOWPROGRESS=1 FEATURELEVEL=4`
- same copy `:2800` — `LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.`

The `LogWorld` pattern only matches `CleanupWorld for <map>` — a line that
appears when the world is *left*, not when it is loaded. So LP's
`way3_log_count` can read 0 on a load that demonstrably happened. The probe
**records LP's number unmodified** and gates on a corrected scan
(`Cmd: MAP LOAD FILE=.*<short>\.umap`, `registered with world '<short>'`,
`RebuildAll building NavData … agent radius`, and the UEDPIE form recorded as
0 with an explanation — `LogPlayLevel … UEDPIE_0_` is PIE-only,
`level_probe.py:5-7`). On a reload, a missing `MAP LOAD FILE` line is a FAIL.

Also measured the same run, and the reason the probe sweeps 11 planes instead
of one: w18 E7's single tower grid at the bounds-volume centre **z=1050**
reported `on_mesh=0/441` (`w18/logs/e7_runner1.out`, `W18 E7 | nav grid
tested=441 on_mesh=0 box={'x0': -3870.0, … 'z': 1050.0}`; JSON
`w18_e7_probes.json` → `maps.L_TowerNight.nav_grid`), while the engine's bake
line for the same load is present at `:2800`. One mid-bounds plane cannot
answer coverage; the `C.PLANE_SWEEPS` band can.

## 5. UNVERIFIED (and why)

| Item | Status |
|---|---|
| `level_frames.py`, `pie_carousel.py`, `cs03_reshoot.py` | **ON DISK, NOT EXECUTED** (2026-12-10, 33 886 / 21 859 / 36 574 B). Marker literals re-found in source: `W19 LEVEL_FRAMES VERDICT:`, `W19 PIE_CAROUSEL DONE` (`pie_carousel.py:292`/`:306`), `W19 CS03 RESHOOT DONE` (`cs03_reshoot.py:517`/`:535`). The runner still verifies each against source before launch. `render_gates.py` was never authored and is not part of the pack (§7). |
| `tower_nav_probe.py` execution | **UNVERIFIED** — byte-compiled only. Every API shape is copied from w10a code that ran on 5.9 (`level_probe`, `navmesh_probe`), but this composition has not executed. |
| `(200,200,400)` vs Stage A's `(300,300,300)` | Not like-for-like: coverage answers may be compared, decimals may not. Recorded in the manifest and the JSON. |
| `pie_carousel` MCP | Set `mcp=$false`; override with `-Mcp` if that lane's capture route needs the bridge. |
| Timeout adequacy (2400/2100/2700 s) | Sized from the w18 precedents (E2 2100 s, E3P 1800 s after a measured 7 min cold-DDC shader compile; w22 config `night_s 420`, `window_s 45`), but these three exact scripts have not run, so the budgets are estimates, not receipts. |
| `level_frames` MCP/route | Set `mcp=$false`, `route='file'`; the script moves the viewport with `set_level_viewport_camera_info`, which owns the camera and fights an MCP capture (`level_frames.py:101-104`), and its `Pump` sets `keep_python_script_alive` so the file route works (§7). Override with `-Mcp` only if the owning lane confirms a need. |

## 6. Boundary statement

Wrote only the four files listed in §1. Did not launch `UnrealEditor` /
`UnrealEditor-Cmd`, did not run UBT, cook, or any build; did not touch
`Intermediate/`, `Config/`, `Content/` or `Source/`; did not commit or push.

## 7. Addendum 2026-12-10 — stage integration: `render_gates` → `level_frames`

Directive from the orchestrator: `render_gates.py` **does not exist and never
will** in this pack; the `w19-pack-pie` lane delivered `level_frames.py` in its
place, and the runner + manifest must name it. Bounded edit to the two files this
lane owns.

**Runner (`w19_run.ps1`) changes:**

1. `[ValidateSet('render_gates', …)]` → `[ValidateSet('level_frames',
   'pie_carousel', 'cs03_reshoot', 'nav_probe')]`.
2. The dead `render_gates` table entry was **removed** and replaced by exactly:

   ```powershell
   'level_frames' = @{
       script  = 'E:\GNight\_staging\roadmap\w19\level_frames.py'
       tag     = 'w19_level_frames'
       marker  = 'W19 LEVEL_FRAMES VERDICT:'
       pass    = 'W19 LEVEL_FRAMES VERDICT:\s*PASS'
       timeout = 2400
       rhi     = $true
       mcp     = $false
       route   = 'file'
       env     = @{ W19_STAGE = 'level_frames'; W19_LEVEL = 'L_ParkNight' }
   }
   ```

3. Header USAGE examples now name `level_frames` (including the per-map
   `-Env @{ W19_LEVEL = 'L_TowerNight' }` form), and the verdict-count comment
   names `W19 LEVEL_FRAMES VERDICT:`. The fail-closed semantics (script-present,
   marker-in-source, exit 1 before launch, exit 2 on a live editor) are
   **untouched**.

**Manifest (`w19_manifest.md`) changes:** status paragraph, §1 stage table row,
launch-shape paragraph (one map per bounded process via `W19_LEVEL`), §2 section
(now `level_frames`, with the explicit *"superseded — `render_gates.py` was never
authored; `level_frames.py` is that stage"* note), §4 invocation examples, §5
verification rows, §6 file map.

**Verified this session (commands run here, bounded):**

- `Parser::ParseFile` on the edited runner → **`PARSE OK`**, exit 0; AST
  extraction of the `Stage` parameter's `ValidateSet` →
  **`level_frames, pie_carousel, cs03_reshoot, nav_probe`**.
- A real binding rejection, `pwsh -File w19_run.ps1 -Stage bogus` → the engine's
  own valid-value list reads
  `level_frames;pie_carousel;cs03_reshoot;nav_probe`, **exit 1**, no body
  executed (a parameter-binding failure precedes the script body, so no editor
  check and no launch occurred).
- Fail-closed path re-exercised post-edit without an editor:
  `-Stage level_frames -ScriptPath …\w19\no_such_script.py` →
  `W19_RUN VERDICT: FAIL cannot start: no script at …`, **exit 1**.
- `Get-Process UnrealEditor, UnrealEditor-Cmd` count = **0** afterwards; this
  lane still has launched no editor.

**Ground truth for the new stage, measured on disk this session:**

- `level_frames.py` 33 886 B; `W19 LEVEL_FRAMES VERDICT:` at `:548`,
  `W19 LEVEL_FRAMES DONE` at `:550`, map selection `W19_LEVEL` at `:131`,
  entry `C.Pump(run(), "w19_level_frames").start()` at `:710`. The runner's
  source-marker preflight will therefore find its marker.
- `pie_carousel.py` 21 859 B — `W19 PIE_CAROUSEL DONE` at `:292`/`:306`;
  `cs03_reshoot.py` 36 574 B — `W19 CS03 RESHOOT DONE` at `:517`/`:535`.

**Route reconciliation (the one judgment call in this edit).** The stage was
specified as `route='file'` (`-ExecutePythonScript`), while `level_frames.py`'s
own docstring says `-ExecCmds` (`:101-104`, "the pump keeps the editor alive and
the runner kills it after DONE"), and `w10a/run_w10a.ps1:106` calls
`-ExecutePythonScript` *UNVERIFIED on 5.9*. The `file` route is sound and was
kept, for two measured reasons: the script's `Pump.start()` calls
`unreal.EditorPythonScripting.set_keep_python_script_alive(True)`
(`w10a_common.py:399-408`) — the engine then does not quit when the script body
returns — and `_release()` (`:431-436`) drops the keep-alive only after the
verdict line is printed; and the identical pump-on-file-route shape already ran
green on this install in the w18 wave (`w18_e7_probes.py:412` is pump-based; its
stage ran on the `file` route, E7 PASS 2026-12-09). The runner also reads the log
for the marker **before** checking whether the editor exited
(`w19_run.ps1:216-227`), so an editor that self-quits right after printing the
verdict is still caught as a PASS rather than a miss.

**UNVERIFIED, explicitly:** the `level_frames` stage has **not been executed**
by this lane (no editor run, per the brief). The 2400 s timeout is the
orchestrator-specified budget, not a measured duration; per-map behaviour
(`L_TowerNight` / `L_FactoryNight` / `L_HomeDawn` via `-Env`) is untested; and
whether an editor under the `file` route exits cleanly after the pump releases
keep-alive on this exact 5.9 build is proven by the w18 precedent and the engine
API, **not** by a run of this script.

**Final stage list:** `level_frames`, `pie_carousel`, `cs03_reshoot`, `nav_probe`.
