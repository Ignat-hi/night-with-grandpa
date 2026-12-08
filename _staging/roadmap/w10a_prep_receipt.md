# W10a preparation receipt — the script pack, what was verified, and what was not

Status when written: **2026-12-07**, HEAD `b0cb55e` + uncommitted working tree.
Lane: read-only preparation. **Nothing in `Source/`, `Config/`, `Content/`, `.buildfix/`,
`Audio/` or `Art/` was written. No build was run. The editor was not launched. Nothing was
committed or pushed.**

Deliverable: a ready-to-run pack for the W10a UE 5.9 runtime verification session
(`_staging/roadmap/w10a_brief.md`), so one editor lane boots the editor once and runs every
check with minimal trial-and-error.

---

## 1. Files written

| File | Role |
|---|---|
| `E:\GNight\_staging\roadmap\w10a\w10a_common.py` | shared plumbing: stdout, logging, bounded log reader, generator pump, MCP client, PIE start/stop, PNG metrics |
| `E:\GNight\_staging\roadmap\w10a\level_probe.py` | check A — four levels, map asserted three ways (standalone-capable) |
| `E:\GNight\_staging\roadmap\w10a\navmesh_probe.py` | check B — coverage, adjacency, geometric islands, live agent values, z-plane sweep |
| `E:\GNight\_staging\roadmap\w10a\render_capture.py` | check E — menu / settings-top / settings-bottom / loading / HUD frames, two routes each |
| `E:\GNight\_staging\roadmap\w10a\pie_night.py` | checks C+D — one full 360 s night with a real pawn, every threat/chase/cutscene/audio line kept |
| `E:\GNight\_staging\roadmap\w10a\w10a_master.py` | the single sequencer the launch command names; owns phase order and writes `w10a_master.json` |
| `E:\GNight\_staging\roadmap\w10a\run_w10a.ps1` | launch once, poll, copy the log, kill, then run the RHI suite in a separate process |
| `E:\GNight\_staging\roadmap\w10a\cook_pack.ps1` | check G — BuildCookRun (UE 5.9 UAT), artifact hashes, 60 s packaged-exe smoke |

Output locations: `w10a_master.json`, `w10a_editor.log` (+ a timestamped `.log.copy`),
`level_probe.json`, `navmesh_probe.json`, `render_capture.json`, `pie_night.json` — all in
`_staging\roadmap\w10a\`; PNGs in `E:\GNight\_staging\shots\w10a\` (the brief's path).

---

## 2. Syntax gate (run in this session, exact result)

```
python -I -m py_compile w10a_common.py      -> OK
python -I -m py_compile level_probe.py      -> OK
python -I -m py_compile navmesh_probe.py    -> OK
python -I -m py_compile render_capture.py   -> OK
python -I -m py_compile pie_night.py        -> OK
python -I -m py_compile w10a_master.py      -> OK
```

PowerShell parse check (AST parser, not execution):

```
[System.Management.Automation.Language.Parser]::ParseFile(... run_w10a.ps1)   -> OK, 0 errors
[System.Management.Automation.Language.Parser]::ParseFile(... cook_pack.ps1)  -> OK, 0 errors
```

`py_compile` proves syntax, nothing else. It does not prove a single `unreal.*` call. That is
section 4, and section 5 for what remains unknown.

---

## 3. Per-script detail

| Script | Purpose | Key APIs | Verification |
|---|---|---|---|
| `w10a_common.py` | one home for the proven patterns | `unreal.log`, `EditorPythonScripting.set_keep_python_script_alive`, `register_slate_post_tick_callback`, `unreal.get_editor_subsystem`, `UnrealEditorSubsystem.get_editor_world/get_game_world`, `LevelEditorSubsystem.load_level/get_current_level/editor_request_begin_play/editor_request_end_play`, `GameplayStatics.get_current_level_name`, `NavigationSystemV1.*`, MCP `tools/call` over HTTP | copied from four scripts that ran in this project; every block's source line is in the module header |
| `level_probe.py` | load each map once; assert it three ways | `get_current_level().get_path_name()`, `GameplayStatics.get_current_level_name(world, False)`, `world.get_name()`, live-log scan, `EditorActorSubsystem.get_all_level_actors` | `LevelEditorSubsystem.h:239-240`, `GameplayStatics.cpp:1014-1026`, `World.h:3014` (see §4.1) |
| `navmesh_probe.py` | coverage/adjacency/islands on 5.9 | `NavigationSystemV1.project_point_to_navigation(w, V, None, None, extent)`, `get_navigation_system`, `is_navigation_being_built_or_locked`, `find_path_to_location_synchronously`, `RecastNavMesh.get_editor_property`, `StaticMeshActor.get_actor_bounds` | call shape and the `Vector-or-None` return are from `_staging/homecol_final4.py:82-127` (measured on this project); engine symbols at `NavigationSystem.h:506-553` |
| `render_capture.py` | the four frames + two HUD frames | MCP `SetCameraTransform`, `CaptureViewport` (six-key `annotations`), `CaptureEditorImage`, `GNMenuSystem.open_settings/back_from_settings/get_presented_widget`, `ScrollBox.scroll_to_end/get_scroll_offset/get_scroll_offset_of_end`, `WidgetLibrary.create` / `new_object` + `ensure_tree` + `add_to_viewport`, `GNLoadingScreen.begin_load_for_area/apply_reported_progress`, `AutomationLibrary.take_high_res_screenshot` | `ScrollBox.h:288-324`, `WidgetBlueprintLibrary.h:25/33-34`, `GNMenuSystem.h:569/622/787-798`, `GNLoadingScreen.h:423-429/489/534/539/556/591`; capture route measured in `_staging/build/render_gate_capture.py` |
| `pie_night.py` | one full night, every line kept | `GameplayStatics.get_player_pawn`, `SystemLibrary.execute_console_command(..., "gn.night.autoplay")`, live-log watcher | autoplay is `GNMenuSystem.cpp:3256-3263`; the pattern is `_staging/homecol_pie.py`; `GetPlayerPawn` at `GameplayStatics.h:200-201` |
| `w10a_master.py` | order the phases, one boot | the above | phase order justified in its module header; three explicit world loads total |
| `run_w10a.ps1` | launch/poll/copy/kill + RHI suite | `Start-Process`, `[System.IO.File]::Open(...,'Read','ReadWrite')`, `run_suite.ps1 -Tag -Rhi` | launch/poll/kill is `_staging/w99_e1_clothfix_go.ps1:10-63`; suite params are `_staging/run_suite.ps1:75-81` |
| `cook_pack.ps1` | cook + pak + smoke | `RunUAT.bat BuildCookRun ...` | argv is `_staging/w48_beta1_build.ps1:30-46` (the invocation that reached BUILD SUCCESSFUL), with the engine path moved to 5.9 |

---

## 4. Brief premises that are wrong, and what the pack does instead

**These are stated here because the brief asked for them to be said plainly, not worked around.**

### 4.1 "A literal `World->GetMapName()` print" — not reachable from Python

`UWorld::GetMapName` is declared `UE_API const FString GetMapName() const;` at
`Engine\Source\Runtime\Engine\Classes\Engine\World.h:3014` with **no `UFUNCTION` macro**, so it
has no Python binding. The documented wrapper *is* exposed:
`UGameplayStatics::GetCurrentLevelName` returns `World->GetMapName()` (with an optional prefix
strip) at `Engine\Source\Runtime\Engine\Private\GameplayStatics.cpp:1014-1026`, UFUNCTION at
`GameplayStatics.h:357-358`.

The pack therefore (a) **probes** `hasattr(world, "get_map_name")` and records the answer, and
(b) uses `get_current_level_name(world, False)` as way 2. If the probe ever comes back True, the
direct call is used and recorded. `level_probe.json` field `world_has_get_map_name` is the
finding either way.

### 4.2 "The `LogPlayLevel: … UEDPIE_0_<Name>` line" as an editor-load assertion — it is a PIE marker

That line is printed when a **PIE session** starts, not when a map is loaded into the editor
world, so it cannot be way 3 of an editor-world load check. The pack uses:

* editor loads — way 3 is the **world object's own name** (`UWorld::GetName`) plus the engine's
  own load line scanned out of the live `-abslog` since the load call;
* PIE — the `UEDPIE_0_<Name>` line **is** asserted, where it exists
  (`pie_night.py` pattern `map_load` → `w10a_master.json` → `data.pie_map_load_lines`).

Both are labelled as what they are in the JSON.

### 4.3 Six scripts "run in order via `-ExecutePythonScript`" — the flags race

Every Python entry point handed to the editor at launch executes at the **same startup tick**, so
six `-ExecutePythonScript=` / `py …` flags cannot order six phases. The pack ships **one
sequencer** (`w10a_master.py`) that owns the order; the other five modules keep working
standalone (`py level_probe.py` etc. starts its own pump) and are imported by the master with
`C.NO_AUTORUN = True`, which is why the same instrument runs in both modes with no duplicated
code. Each module therefore captures `_ENTRY = not C.NO_AUTORUN` **before** importing its
siblings and only then sets the flag — otherwise `py navmesh_probe.py` would start
`level_probe`'s pump (which measures all four levels) alongside its own. That was caught in
review and is fixed in all four library modules.

### 4.4 `-ExecutePythonScript=` vs `-ExecCmds="py …"`

The brief names `-ExecutePythonScript=`. On **this** install the route measured to work on 5.9 is
`-ExecCmds="py <file>"` (`_staging/w99_e1_clothfix_go.ps1:39`, the E1 receipt). `run_w10a.ps1`
uses the measured route and carries the brief's flag as a commented alternative with the reason.
This is a provenance difference, not a claim that `-ExecutePythonScript` is broken — it was simply
never exercised on this 5.9 tree.

---

## 5. `UNVERIFIED` — the exact check the editor lane must perform

Each row is something that **cannot** be settled without a running editor. The pack does not
claim any of them; it records the answer in a named JSON field.

| # | Unknown | Where the answer lands | What the lane must look at |
|---|---|---|---|
| 1 | Does the Python pump register under `-ExecCmds="py …"`? (no pump ⇒ no `[w10a]` lines at all) | `run_w10a.ps1` poll line | `pump=YES` must appear within ~12 min of launch (boot is ~9 min). If it never does while `up=True`, the run is a launch failure with a Python error in the log |
| 2 | Does `CaptureViewport(bShowUI=true)` composite UMG? | `render_capture.json` → `frames.<name>.shot.metrics` vs `.window.metrics` | Open `menu_main_vp.png`. If the menu rows are absent, the `_win.png` frame (whole editor window) is the one the render gate judges |
| 3 | `CaptureEditorImage` argument schema | `render_capture.json` → `.window.errors` | Two attempts are made (`{}`, `{"bShowUI": true}`) and both error strings are kept. If both fail, only the `_vp` route exists and #2's answer decides |
| 4 | Is `unreal.WidgetLibrary.create` Python-callable? (`BlueprintInternalUseOnly="true"` at `WidgetBlueprintLibrary.h:33-34`) | `loading_screen.route` | If it reads `unreal.new_object(...)`, the transient route was used; `loading_screen.in_viewport` then says whether it reached the screen |
| 5 | Does `add_to_viewport` / `is_in_viewport` work on a script-created widget? | `loading_screen.in_viewport` | `false` = the widget refused; `null` = the property is not exposed (the frame is still taken and is the evidence) |
| 6 | Does `find_path_to_location_synchronously` work on 5.9? | `navmesh_probe.json` → park `adjacency.links / tested` | 5.8 measured **0/840 in the park** even with the threat as `PathfindingContext`. If 5.9 is the same, the geometric island count stands alone and the runtime receipt must say so — **not** report `ISLANDS=<n>` as a navmesh fact |
| 7 | Is `PageScroller` readable and does `scroll_to_end` reach the bottom? | `menu_settings.scroller_found`, `.at_end`, `.scroll_offset`, `.scroll_end` | `at_end` is `|end − offset| ≤ 2`. If false, the bottom frame is not the bottom and the gate must not judge "Back visible" from it |
| 8 | Does `BackFromSettings` still return to the main menu? (the 2026-11-01 defect) | `menu_settings.state_after_back`, `.back_returns_to_main_menu` | Must be `EGNMenuScreen.MAIN_MENU`-equivalent (compared case/underscore-blind, because UENUM members arrive as `MAIN_MENU`) |
| 9 | Does a Shipping build write `-abslog`? | `cook_pack.ps1` output | `abslog_written=` and `menu page= lines`. An absent log is `UNVERIFIED`, not a failure — Shipping may compile logging out |
| 10 | Are the live navmesh agent values 44/196? | `navmesh_probe.json` → `<level>.agent.agent_radius/agent_height` | Read from the loaded `ARecastNavMesh` actor, not from the ini. `"<absent>"` means the property is not exposed |
| 11 | Do the four maps still bake? | `<level>.identity.pass` and `navmesh_probe.json` on-mesh counts | Tower's plane sweep is the open question: `planes` and `plane_band` answer "is the navmesh above the floor" |

---

## 6. What was verified against source (and where)

All citations below were **read in this session** unless marked otherwise.

**Engine, UE 5.9 at `E:\fortnite\UE_5.9`**

* `Engine\Source\Runtime\Engine\Classes\Engine\World.h:3014` — `GetMapName` is not a UFUNCTION.
* `Engine\Source\Runtime\Engine\Private\GameplayStatics.cpp:1014-1026` — `GetCurrentLevelName`
  returns `World->GetMapName()`; `GameplayStatics.h:200-201` `GetPlayerPawn`,
  `:357-358` `GetCurrentLevelName`.
* `Engine\Source\Editor\LevelEditor\Public\LevelEditorSubsystem.h:39-47`
  (`ELevelEditorUnsavedChangesPolicy` Fail/Save/Discard), `:210` `LoadLevel`, `:240`
  `GetCurrentLevel`, `:101` `EditorRequestBeginPlay`, `:121` `EditorRequestEndPlay`.
* `Engine\Source\Editor\UnrealEd\Public\Subsystems\UnrealEditorSubsystem.h:49/52` —
  `GetEditorWorld` / `GetGameWorld`.
* `Engine\Source\Runtime\NavigationSystem\Public\NavigationSystem.h:506-507, 510, 535, 540,
  552-553` — `GetNavigationSystem`, `K2_ProjectPointToNavigation`, `IsNavigationBeingBuiltOrLocked`,
  `FindPathToLocationSynchronously`, `NavigationRaycast`; `NavigationPath.h:64/74/77`.
* `Engine\Source\Runtime\UMG\Public\Blueprint\WidgetBlueprintLibrary.h:25/33-34` —
  `ScriptName="WidgetLibrary"`, `Create` is a UFUNCTION with `BlueprintInternalUseOnly`.
* `Engine\Source\Runtime\UMG\Public\Components\ScrollBox.h:288/294/309/324`.
* `Engine\Source\Runtime\Engine\Classes\Kismet\KismetSystemLibrary.h:1270` — `LineTraceSingle`
  (recorded for the record; the pack does not rely on it — see §7).
* `Engine\Source\Developer\FunctionalTesting\Public\AutomationBlueprintFunctionLibrary.h:144` —
  `TakeHighResScreenshot`.
* `E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat` exists (4937 B).
* `E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe` exists.

**Project**

* `Config\DefaultEngine.ini:3` — `EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight`
  (re-read this session; the file is 938 lines). Trap 7 is therefore live: every boot starts on
  the park, and `level_probe.check_identity` **skips** the load when the map is already current.
* `Config\DefaultEngine.ini:936` — `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=196.000000
  …)`, re-read this session; the pack parses radius/height out of this line at runtime.
* `Source\GrandpaNight\GNMenuSystem.h:525-526, 569-570, 622-623, 787-788, 794-795, 797-798`.
* `Source\GrandpaNight\GNMenuWidget.h:607` `ShowPage`, `:833` `PageScroller`.
* `Source\GrandpaNight\GNLoadingScreen.h:423-429` (`EGNLoadingScreenPhase` Park/Factory/Tower/Home),
  `:489` `BeginLoadForArea`, `:534` `ApplyReportedProgress`, `:539` `EnsureTree`,
  `:556` `GetBuiltWidgetCount`, `:591` `GetBarPercent`.
* `Source\GrandpaNight\GNMenuSystem.cpp:3256-3263` — `gn.night.autoplay` is an
  `FAutoConsoleCommand`; `:1268/:1273` — the `menu widget visible=` / `menu state=` lines.
* `Source\GrandpaNight\GrandpaNightGameMode.cpp:874/892/903/912` — `CreateWidget` → `ShowPage` →
  `AddToPlayerScreen` → `PresentScreen`.

**Project scripts that ran (patterns copied, not reinvented)**

* `_staging\w99_e1_clothfix.py:26-27` — `write_through=True` is load-bearing for the `-abslog`
  poll; `_staging\w99_e1_clothfix_go.ps1:10-63` — kill/re-arm/launch/poll, and `:27-35` the
  `-unattended` / Target-Upgrade explanation.
* `_staging\build\render_gate_capture.py:221-336` — MCP transport and the **off-thread rule**
  ("the toolset runs its tools ON THE GAME THREAD … a blocking urlopen() inside it deadlocks");
  `:898-941` — the pump skeleton; `:413-416` — the `SetCameraTransform`/`captureTransform` shape.
* `_staging\homecol_final4.py:69-127` — world accessors, projection with explicit extent
  (`Vector-or-None`, C1/C2 corrections), the tolerant path-link parser.
* `_staging\homecol_pie.py:8-14` — why worlds are not swapped back and forth; `:230-273` — pump.
* `_staging\soak_pie.ps1` — `StartPIE` argument shape (`PlayMode_InViewPort`, `warmupSeconds 3.0`,
  `bSimulate false`); `_staging\w210_render.py` — `editor_request_begin_play()` fallback and
  keyword `unreal.Rotator(roll=, pitch=, yaw=)`.
* `_staging\capture_subtitles_ui.py` — measured that `take_high_res_screenshot` cannot see UMG.
* `_staging\run_suite.ps1:75-81` — `-Tag`, `-Rhi`, `-TimeoutSeconds`, `-AnalyzeLog`.
* `_staging\w48_beta1_build.ps1:30-46` — the BuildCookRun argv; `_staging\w299_cook_shipping.log`
  and `_staging\w300_cook_dev.log` confirm it is still the shape in use.

---

## 7. Rules the pack obeys (each one is a trap this project has already paid for)

* `unreal.Rotator` is **never constructed** in the pack. Camera transforms are built from a
  *reading* of the pawn (`get_actor_location()` / `get_actor_rotation()`) as plain dicts, so the
  `(roll, pitch, yaw)` positional order cannot be got wrong.
* `set_actor_transform` is not used at all; no transform is written.
* `find_actors(name=…)` (label filter, not actor name) is not used. The actor census uses
  `EditorActorSubsystem.get_all_level_actors()` and enumerates real names.
* `line_trace_single` is not used. The brief calls it suspect and the 5.8 measurement
  (`_staging/homecol_truth.json`) says it returns null at 0/5 points in a healthy park.
* `project_point_to_navigation` is **always** called with an explicit `(300,300,300)` extent.
* `get_simple_collision_count` / `get_convex_collision_count` are not used.
* `load_level` is called **at most once per map**: park at boot (skipped, it is the startup map),
  factory, tower, home. Three explicit loads, no back-and-forth swaps.
* No bare `except:`. Every tolerated failure goes through `C.attempt(label, fn, default)`, which
  logs the exception type/text **once** and returns an explicit "unknown" — never a zero.
* Log reads are bounded and offset-based; a watcher advances by the offset it actually read, so a
  size race cannot silently drop the line that proves the night ended.
* `-unattended` is on the launch line and is documented as load-bearing, not tidiness.

---

## 8. How to run it (the editor lane's runbook)

1. **Preconditions** (the orchestrator owns these): lint green, one gated Editor build with
   `Result: Succeeded`, no other lane editing `Source/`/`Config/`/`Content/`.
2. Launch — detached or in its own terminal, ~30 min:
   ```
   pwsh -NoProfile -File E:\GNight\_staging\roadmap\w10a\run_w10a.ps1 -BuildLog <build.log>
   ```
   Watch the poll line: `pump=YES` should appear within ~12 min (full-RHI boot ≈ 9 min).
   The line then shows the last completed phase, so progress is visible without tailing by hand.
3. When it finishes it has already: copied the log to `w10a_editor_<stamp>.log.copy`, printed
   every `[w10a]` line and every Python/engine error, killed the editor, and run
   `run_suite.ps1 -Tag w10a_rhi -Rhi` in a separate process (its exit code is printed and mapped
   to the W10a exit code).
4. Read `w10a_master.json` — phases, per-level identity, navmesh numbers, the night checks and
   every kept log line. Then open the frames in `E:\GNight\_staging\shots\w10a\` with the
   `read` tool and answer the three questions per screen. Copy the ones that should survive into
   `Research\evidence\`.
5. Cook is a **separate, later** step (`cook_pack.ps1`), because it needs the editor closed and it
   builds the Shipping target; it is not part of the editor session.

Everything the runtime receipt (`w10a_5_9_runtime_receipt.md`) needs is in the JSON plus the
`.log.copy`; the JSON fields are named after the claim they support so a `file:line` citation can
be re-derived rather than inherited.

---

## 9. Known residual risks (stated once, with the mitigation in the pack)

1. **Boot time / deadline.** Full-RHI boot is ~9 min on this machine and the whole session is
   ~25-35 min. `run_w10a.ps1` defaults to 3600 s and prints state every 5 s; if it expires it
   exits non-zero with a partial JSON rather than hanging.
2. **The pump registration is the single silent failure mode.** If it fails, no `[w10a]` line ever
   appears and the run looks like a slow boot. The poll line's `pump=` field exists for exactly
   this and the Python error is in the log.
3. **PNG decode cost.** `png_metrics` is pure Python (no numpy in UE's interpreter), ~1-3 s per
   1080p frame, on a worker thread. Five screens plus two HUD frames, each with settle frames and
   two routes, is a few minutes — bounded and visible in the phase timings.
4. **The night is a real 360 s wait.** `play_night` polls at 1 Hz and takes HUD frames at 90 s and
   300 s; the deadline is 480 s. A timeout is recorded as `timed_out: true`, never converted into
   a verdict.
5. **`-unattended` and the firewall.** A development build opens an Insights control listener on
   port 1985 and Windows Firewall prompts on first launch; the prompt owns the foreground and can
   swallow automated input (AGENTS section 6 item 6). The pack uses no input automation, so this
   only matters if the operator is clicking during the run.
