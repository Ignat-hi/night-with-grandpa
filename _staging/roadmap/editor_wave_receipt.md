# Editor wave receipt — 2026-12-08 (sole editor lane)

Status: **Stage A COMPLETE-WITH-PARTIALS; A3 follow-up: P0-2 evasive night DELIVERED
(run 2, 2026-12-08 05:35); Stage B BLOCKED and diagnosed; Stage C STOPPED with evidence;
Stage D BLOCKED at the dry preflight (13 uncovered tower meshes; real run not attempted).**
Every number below came from a command run in this session. Anything not measured is
marked `UNVERIFIED`. No git write command was issued.

---

## Preconditions (verified, not inherited)

| Item | Measured this session | Evidence |
|---|---|---|
| Build green | `Result: Succeeded` at `_staging/gate_final_build.log:210`; `LINT: PASS - 0 findings across 61 translation units` at `:7` | re-read |
| RHI suite baseline | **309 found / 308 Success / 1 Fail / 0 None** — counted from the copy's own `Test Completed` lines (309/308/1; missing = 0) | banner `_staging/testrun_gate_final_rhi.log.copy:3587`; the one red `:6131` = the by-design `EscapeAndLoseGatesResolveAgainstRealLevels` |
| No zombie editor | `NO_EDITOR_RUNNING` before launch 1 | `Get-Process UnrealEditor, UnrealEditor-Cmd` |
| Pack syntax | `PY_COMPILE_OK` on all six `_staging/roadmap/w10a/*.py` modules | `python -m py_compile` |
| Preflight drift D1 | **already fixed before this lane started**: `w10a_common.py:93` reads `AGENT_CFG_LINE = 977` (file is 979 lines; `+SupportedAgents` at `Config/DefaultEngine.ini:977`) | `grep -n SupportedAgents` |

`-SkipSuite` rationale (as instructed): the gate suite ran on this same tree at 22:02
(03:02 local), 43 min before launch 1, and w10a changes no assets. Suite evidence above is
that run, quoted, not re-run.

---

## Stage A — W10a runtime verification pack

### Run 1 — WEDGED, aborted (instrument defect, not a product regression)

Command: `run_w10a.ps1 -BuildLog _staging/gate_final_build.log -SkipSuite` (wrapper pid 2716).

Progress: boot → `pump registered` in 45 s; park identity PASS; park navmesh complete
(441/441, adjacency 840/840, islands 1, agent 44/196). Then the render phase requested the
native screenshot route and **the game thread never advanced past frame [675]** — 10+ min
with no log write, all 109 threads in `Wait`, editor `Responding=True`, 5.6 GB free RAM.

Root cause, from the engine source + the log:
- `unreal.AutomationLibrary.take_high_res_screenshot` maps to
  `UAutomationBlueprintFunctionLibrary::TakeHighResScreenshot`, which calls
  `FinishLoadingBeforeScreenshot()` → `FAssetCompilingManager::FinishAllCompilation()`
  **synchronously on the game thread** (`AutomationBlueprintFunctionLibrary.cpp:1265`).
- While that wait ran, every `FDebugViewModePS` SCW job failed with
  `Crash inside the platform compiler:` (empty message), one material after another:
  `M_Concrete002_Ground`, `M_Concrete002`, `M_Park_Foliage`, `M_Home_Wood`, `GN_Face`,
  `GN_Metal`, `GN_Cloth` (`_staging/roadmap/w10a/w10a_editor_run1.log.copy:3743-3785`,
  all at frame `[675]`).
- The pack's wall-clock bounds (`_harvest_native` 12 s, `await_for` 40 s) are driven by the
  same game-thread pump, so they cannot fire while the game thread is inside the C++ call.

Aborted via the wrapper's own path (killed `UnrealEditor` + 8 orphaned `ShaderCompileWorker`,
waited for the wrapper to copy the log and exit 1). Run 1 evidence preserved:
`_staging/roadmap/w10a/w10a_master_run1_partial.json`,
`_staging/roadmap/w10a/w10a_editor_run1.log.copy`,
`_staging/roadmap/w10a/w10a_wrapper_run1.log`.

### The fix (lane-owned `_staging` pack only; no Source/Config/Content touched)

`_staging/roadmap/w10a/render_capture.py` — `capture_native()` now requests the frame with
the console command path instead of the blocking automation API:

```
HighResShot filename=w10a_<tag>_<stamp>_a<n>_f<i> 1920x1080
```

`UGameViewportClient::HandleHighresScreenshotCommand` (`GameViewportClient.cpp:4259`) only
**queues** `Viewport->TakeHighResScreenShot()` and returns, so the existing harvest wait is a
real bound. The `filename=` token was verified in
`GetHighResScreenShotInput` (`UnrealClient.cpp:2434`, `FParse::Value(Cmd, "filename=", ...)`).

- Backup: `_staging/roadmap/w10a/render_capture.py.pre_w10a_run1`,
  sha256 `2d90934ad7a7a384bf5a195e40794336c4eaed5cc0716e7cf7af3c52114ddab7`
- Patched: sha256 `7c96c2b34f870da5300d0d6829c4fe7faf5f4b494b3457dd4da3a685473e657d`
- `py_compile` OK after the edit.

### Run 2 — `MASTER DONE ok=1`

Command (identical apart from the patched pack):
`run_w10a.ps1 -BuildLog _staging/gate_final_build.log -SkipSuite` (wrapper pid 30176).
Result: `master_finished=True master_ok=True suite_exit=-1` (suite skipped as instructed).
Log copy: `_staging/roadmap/w10a/w10a_editor_20261208-034657.log.copy`.
Machine JSON: `_staging/roadmap/w10a/w10a_master.json` (a copy is in
`_staging/roadmap/editor/w10a_master.json`).
Engine: `5.9.0-60738873+++UE5+Release-5.9`, `unattended=true`, startup map `L_ParkNight`.

All 15 phases `ok=true`; total pack time ~100 s wall after boot.

#### A1 — Four map identities, three ways each — **PASS**

| Map | way1 `get_current_level` | way2 `get_current_level_name` | way3 literal `World->GetMapName` | load form |
|---|---|---|---|---|
| `L_ParkNight` | `L_ParkNight` (`/Game/…/L_ParkNight.L_ParkNight:PersistentLevel`) | `L_ParkNight` | `L_ParkNight` | already current (boot) — not reloaded |
| `L_FactoryNight` | `L_FactoryNight` | `L_FactoryNight` | `L_FactoryNight` | `load_level(path, DISCARD)` once |
| `L_TowerNight` | `L_TowerNight` | `L_TowerNight` | `L_TowerNight` | `load_level(path, DISCARD)` once |
| `L_HomeDawn` | `L_HomeDawn` | `L_HomeDawn` | `L_HomeDawn` | `load_level(path, DISCARD)` once |

The world's real outer name is not exposed as a UFUNCTION on 5.9
(`world_has_get_map_name=false`, `World.h:3014`); way 2 is the documented wrapper and way 3
is the literal print. Actor counts: park 314, factory 227, tower 108, home 51.

The engine's own PIE copy line exists for the park only (PIE duplicates only that map):
`LogPlayLevel: Creating play world package: /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight`
(copy `:3711`, `:3758` `Bringing World … UEDPIE_0_L_ParkNight up for play`). The other
three were loaded in the editor, where the engine emits **no** `UEDPIE_0_` line —
`way3_log_count=0` on all four records, which for the park is expected (no load) and for the
other three is the PIE-only nature of that line, not a miss.

#### A2 — Park navmesh, 21×21@600 baseline — **PASS**

```
[w10a] NAV L_ParkNight live agent radius=44.0 height=196.0 (authored 44/196, cfg line 977)
[w10a] NAV L_ParkNight ADJACENCY 840/840 links ctx=BP_Threat_C_0
[w10a] NAV L_ParkNight baseline on_mesh=441/441 islands(one_step)=1->441 z=[20.0..290.0]
```
(copy `:3694-3696`; JSON `data.nav.L_ParkNight.summary` = 441 tested / 441 on-mesh,
islands one_step count 1 total 441, adjacency 840, agent [44,196]).

This reproduces the 5.8 park baseline **exactly** on 5.9.

#### A3 — PIE night — **REAL NIGHT, LOST; the full-360 s Survive acceptance is NOT met**

What the pack recorded (`data.night`, `data.checks`; log copy lines cited):

| Claim | Measured | Evidence |
|---|---|---|
| Real pawn | `GNCharacter_0` at `[0.0, -1000.0, 101.3]`, `exists=true`, not at origin | copy `:3948` |
| At the authored start | YES — the GameMode's own census logs `playerstart SELECTED label=PS_Ignat name=PlayerStart_0 loc=(0.0,-1000.0,103.1) … engine_would_have_picked=PlayerStart_0`, `pawn_fits=1` for both candidates | copy `:3761`, `:3763` |
| Front end dismissed | `autoplay world=L_ParkNight map=UEDPIE_0_L_ParkNight menu_open=1 paused=1 -> menu_open=0 paused=0 attempt=1` | copy `:3956` |
| Chase beats | **1** start / **1** end — `CHASE_1_YardSprint` at `elapsed=60.0s`, contact 3131 cm, `threatState=Wander`, then `-> Charge` 78 ms later; ended `outcome=Captured elapsed=6.72s of 20.0s … contact=214cm threatState=Attack` | copy `:4076`, `:4118`; state lines `:3796` Wander, `:4087` Charge, `:4105` Attack |
| Outcome | `night failed state=Lose trigger=jumpscare_handoff outcome=Caught night_hours=1.112 elapsed_s=66.713` — **OnNightSurvived NOT reached** | copy `:4124`, `:4132` |
| Jumpscare | `dist_to_threat=214.0cm attack_distance=220.0cm` | copy `:4110` |
| Threat states seen | `Wander`, `Charge`, `Attack`; **Stalk not seen** | `data.checks.threat_states_seen` |
| Cutscene | `CS_01_Gate` planned, `event_keys=7 engine_bound=0 driver=cxx-mirror`, `FINISHED mirrored_events=7` | JSON `data.night_lines.cutscene` |
| Audio | 9 `voice play` lines (subtitle drift `+0.00 ms` on every quoted line), 2 `music bed` lines (`MUS_Chase_1`) | JSON `data.night_lines.voice_play/music_bed` |
| HUD frames | **none taken** — `HUD_AT` is 90 s / 300 s, the night ended at 66.5 s wall | `data.night.hud = []` |

Why it is a loss and not a pack failure: `gn.night.autoplay` only dismisses the front end
(`GNMenuSystem.cpp:3247-3271`); it sets no game state and forges no outcome. The player then
stands still at the start, and post-w93 the chase lure hunts a silent player — the w92/w93
receipts already recorded this exact behaviour in packaged builds. A 360 s Survive needs
player movement, which this pack does not drive.

**Instrument defect found:** `w10a_common.PLAYER_START_0 = (2100.0, -2100.0, 200.0)` is
stale. The current map's `PlayerStart_0` is `(0.0, -1000.0, 103.1)` (label `PS_Ignat`), so
`checks.pawn_at_playerstart_xy=false` and the JSON's `dist_xy=2370.7 cm` are measured against
a pre-save constant. The log's own `playerstart SELECTED` line is the authoritative evidence
that the pawn is at the authored start. **Fixed 2026-12-08** (lead assignment):
`w10a_common.py:PLAYER_START_0` now reads `(0.0, -1000.0, 103.1)` (label `PS_Ignat`), with the
GameMode census line quoted at the constant.

#### A3 follow-up — the EVASIVE night (lead directive 2026-12-08)

Post-w93 an undriven pawn measures the chase lure, not a night a player could survive: the
beats emit a noise at the player's own position (`GrandpaNightGameMode.h:268`/`:296`, reach
= 2.00 × `HearingRange` = 8000 cm), and a silent stationary player is hunted by design. The
pack now drives the real pawn with the same two BlueprintCallable calls the C++ verb driver
makes — `APawn::AddMovementInput` (`Pawn.h:498-499`) and `AGNCharacter::SetSprintHeld`
(`GNCharacter.h:827-828`):

- `pie_night.Evasion` (`_staging/roadmap/w10a/pie_night.py`), **policy rewritten 2026-12-08
  after run 1** (lead defect 3): CONTINUOUS movement — every frame the pawn either moves AWAY
  from the threat with the sprint flag asked for (when a chase is live — watcher counts OR the
  live `get_threat_state()` reading Stalk/Charge/Attack — or the threat is within 4000 cm), or
  walks on a wandering heading re-drawn by +65° every 6 s. Beyond 4500 cm from the authored
  start the outward component of the heading is removed, so he circles the leash instead of
  running off the measured floor (Stage A A2: 441/441 on-mesh, ±6000 cm). Nothing in the pack
  reports a noise event; the pawn emits its own footsteps (`GNCharacter.cpp:2276`).
- The JSON records `move_ticks` / `sprint_ticks` / `walk_ticks` / `idle_ticks` /
  `threat_ticks` / `errors`, the chase edges **with `threat_xy`**, and `states_seen`, so "the
  driver never moved" and "the product lost" are different readings. `summarise()` also pairs
  each beat's start/end `threat=(...)` and reports `threat_moved_in_a_chase` — a beat that
  begins and ends at the same threat position is an inert antagonist whatever the outcome word
  says.
- Night-only driver `_staging/roadmap/w10a/w10a_night2.py` + launcher
  `_staging/roadmap/w10a/run_w10a_night2.ps1` (boot on `L_ParkNight` asserted two ways, no
  level load, no renders — the frames judged above are not overwritten).

**Run 1 — 2026-12-08 04:48–04:57 — DEGENERATE WIN; does NOT close P0-2.** Measured, from the
driver JSON (`_staging/roadmap/w10a/w10a_night2.json`) and the run's own log copy
(`_staging/roadmap/w10a/w10a_night2_20261208-045744.log.copy`):

| What | Measured | Meaning |
|---|---|---|
| Outcome line, engine log | `:4646` `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000 elapsed_s=360.006 event=OnNightSurvived` | the line exists — and is worthless as a P0-2 win |
| Threat | `:3953`/`:4019` CHASE_1 `threat=(0,2600,116)` at start AND end, `threatState=Wander`, `contact=3600cm`, `Timeout`; `:4320`/`:4386` CHASE_2 identical | **INERT — never moved a centimetre** |
| Threat nav | 60/60 `threat nav projection FAILED … requested=(0,2600,116) … no-polygon-within-max-ladder-extent` (`:3710`…); both lures DID promote him (`:3964`, `:4331` `threat state -> Charge`) and he reverted 12 s later because MoveTo from an off-mesh start fails | the spawn point IS on the mesh — Stage A projected the SAME request at `rung=0` (`w10a_editor_20261208-034657.log.copy:3768`) — so this is a readiness race, not a coverage gap |
| Driver | `evasion.ticks=34724, move_ticks=0, idle_ticks=34724, first/min/last_dist_cm=3600.0, chase_edges=[]` | **INERT** — the old policy idled whenever the threat was farther than 3500 cm, and he sat at 3600 |
| Watcher | `polls=5041`, every count 0, `outcome_line=null` | **BLIND** — `w10a_common.LOG_PATH` was the constant `w10a_editor.log` while the launcher wrote `w10a_night2_editor.log`; it tailed the stale Stage A file at its EOF |

The three defects and their fixes (lane-owned pack only; no product change):
1. **Watcher blind** — `LOG_PATH` now resolves from the run: `W10A_ABSLOG` (exported by the
   launcher) → the editor's own `-abslog=` command line → the old default, and the source is
   logged by the driver (`LOG_SOURCE`) so a fallback is never silent.
2. **Pre-PIE nav race** — `w10a_night2.py` now runs a REAL readiness gate before `start_pie()`
   and again on the PIE world before the night: `project_point_to_navigation(PLAYER_START_0,
   extent=300cm)` (the default `(0,0,0)` matches nothing — AGENTS.md §3 trap 6) polled to a
   deadline; a miss is a loud failure, never a night.
3. **Evasion gate** — the continuous policy above; chase-live from the live threat state with
   the watcher counts as corroboration/fallback.

Files (sha256, after the fixes): `w10a_common.py` `9b8133ac…`, `pie_night.py` `222b210e…`,
`render_capture.py` `242cea4a…`, `w10a_night2.py` `0cbb8580…`, `run_w10a_night2.ps1`
`3d6eded6…`. `py_compile` clean with `-W error::SyntaxWarning` on all three Python files;
launcher edited in place (PowerShell parse OK — re-run prints no parser error).

**Run 2 — 2026-12-08 05:28:49–05:35:02 — GENUINE WIN; P0-2 runtime acceptance DELIVERED.**
Re-verified from the driver JSON (`_staging/roadmap/w10a/w10a_night2.json`, 93 769 B,
finished 05:35:02), the run's own log copy
(`_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy`, 665 429 B) and the wrapper
(`_staging/roadmap/w10a/w10a_night2_wrapper_run2.log`, exit 0, `driver_finished=True
night_ok=True`, `error-ish lines total = 0`). The three run-1 defects are each fixed
on-line, which is the point of the acceptance table below.

| Acceptance item (lead, run-2 brief) | Measured this run | Where |
|---|---|---|
| Nav readiness logged BEFORE PIE | `nav gate editor-pre-PIE attempt=1 t=0.0s ok=False None (point is off the navmesh)` → `attempt=2 t=5.0s ok=True [-0.0, -1000.0, 20.0]`; then `nav gate PIE-world attempt=1 t=0.0s ok=True [-0.0, -1000.0, 20.0]` | copy `:3563`, `:3612`, `:3728` |
| Nonzero `move_ticks` | `ticks=28465, move_ticks=28465, walk_ticks=19939, sprint_ticks=8526, idle_ticks=0, threat_ticks=28465, errors=0` | JSON `night.evasion` |
| Threat position CHANGING between chase start and end | CHASE_1 `(3032,-1739,116)` → `(-1166,-3689,117)` = **4 628.8 cm**; CHASE_2 `(1949,1183,116)` → `(2891,-1796,117)` = **3 124.4 cm**; `threat_moved_in_a_chase=true` | `:3864`/`:3941`, `:4251`/`:4324`; JSON `checks.chase_threat_pairs` |
| Outcome line parsed by the WATCHER | `outcome_line` non-null (the watcher's own copy of the engine line), `counts.outcome=1`, `NIGHT2 DONE ok=1`; watcher `polls=356, skipped_bytes=0` | JSON `night.outcome_line`, wrapper |

The night, as measured:

- Pawn: `GNCharacter_0` at `(0.0,-1000.0,101.3)`, `dist_xy_from_playerstart=0.0`,
  `dz=-1.8`; the GameMode's own census `:3678` `playerstart SELECTED label=PS_Ignat
  name=PlayerStart_0 loc=(0.0,-1000.0,103.1) … engine_would_have_picked=PlayerStart_1`.
  This is the authored start, not a fallback.
- Outcome: `:4607` `night survived state=Win trigger=dawn_timer outcome=Survived
  night_hours=6.000 elapsed_s=360.010 event=OnNightSurvived`; the driver's wall clock
  `night_seconds=359.4`, `timed_out=false`.
- CHASE_1: `:3864` start `player=(-943,-2244,101) threat=(3032,-1739,116)
  contact=4007cm threatState=Wander`; `:3941` end `outcome=Timeout elapsed=20.01s of 20.0s
  player=(-1892,-5101,101) threat=(-1166,-3689,117) contact=1588cm threatState=Charge
  outOfContact=0.00s stamina=0.64/6.00` — a near-catch: the threat closed from 4 007 cm
  to 1 588 cm and was still charging at the bell.
- CHASE_2: `:4251` start `player=(134,-3719,101) threat=(1949,1183,116) contact=5227cm
  threatState=Wander`; `:4324` end `outcome=Timeout elapsed=26.01s of 26.0s
  player=(-4572,-1166,101) threat=(2891,-1796,117) contact=7490cm threatState=Wander
  outOfContact=0.00s stamina=1.03/8.00`.
- Threat nav: the projection that failed 60/60 in run 1 succeeded at `rung=0` this time —
  `:3683` `threat nav projection … requested=(0,2600,127) projected=(0,2600,20) …
  rung=0` (the same values as Stage A) — and `threat move request` appears **27** times,
  every one `threat_nav=on-mesh … cause=ok`, e.g. `:3754`, `:3789`, `:3819`.
- **First live observation of the escalation ladder in a PIE night** (an observation, not
  a new test): first `Charge` edge at 58.1 s — `:3885` `evasion chase ON at 58.1 s
  (state:charge), dist=3994.9 cm`; first `Stalk` edge at 82.4 s — `:3965` `evasion chase
  ON at 82.4 s (state:stalk), dist=364.4 cm`; a second `Charge` at 178.8 s — `:4269`.
  ⚠ The orchestrator's audit quoted the 97.6 s line (`:4135`) as the FIRST Stalk; that
  line is real but is the second stalk onset — the first is 82.4 s. `threat_states_seen =
  ['Charge','Stalk','Wander']` (`stalk_seen=true`, `charge_seen=true`). The `stalk`/`charge`
  tags are the live `get_threat_state()` reading, recorded in `chase_edges[].source`.
- Cutscene: `:3801` `cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=7
  engine_bound=0` (Stage A measured 6).
- Audio/voice log fields: `music_bed=2`, `music_oneshot=2`, `voice_play=15`,
  `subtitle=18` — log fields only; a HUMAN LISTEN is still owed (W12).
- HUD frames: `night_hud_t90_native.png` and `night_hud_t300_native.png` captured
  (1920×1080, mean 30.61 / 31.20); the UMG route still reports
  `UMG_CAPTURE_UNVERIFIED` — the A4 instrument finding is unchanged.
- Leash: engaged once (`:4150` `evasion leash reached at 4542.7 cm … strafing, sign=-1`),
  so the wander leg was bounded, not unbounded drifting.

**Verdict (orchestrator, recorded): P0-2's runtime acceptance is DELIVERED** — a 360 s
PIE night to `OnNightSurvived` with the authored pawn, both beats resolving against a
MOVING threat (Charge at the CHASE_1 bell, 4 628.8 / 3 124.4 cm of threat travel), nav
readiness proven before PIE, audio/voice and the menu/settings frames already from
Stage A. The degenerate run-1 record above stays as history, not as a win.

#### A4 — Renders — **PARTIAL**

| Frame | UMG status | Native 3D 1920×1080 | Whole-editor-window capture |
|---|---|---|---|
| `menu_main` | `UMG_CAPTURE_UNVERIFIED` (MCP `CaptureViewport` returned no image; `CaptureGameViewport` not enumerated by the probe) | `menu_main_native.png` — 2,864,219 B, mean 28.17 | `menu_main_win.png` — 512,939 B, 1280×688, mean 44.64 |
| `menu_settings` top | same | `menu_settings_top_native.png` — 2,865,161 B | `menu_settings_top_win.png` — 250,095 B |
| `menu_settings` bottom | same | `menu_settings_bottom_native.png` — 2,863,101 B | `menu_settings_bottom_win.png` — 252,513 B (different sha256 from top: `b7e2e40b…` vs `bf96c6ea…`) |
| `loading_screen` | **not captured** — `error: could not instantiate GNLoadingScreen by either route` | — | — |

All six PNGs copied to `_staging/roadmap/editor/`. They are for the orchestrator's eyes; this
receipt does not judge them. `scroller_found=false` — the pack records
`PageScroller unavailable; the fallback is a real wheel scroll by the operator, or
set_scroll_offset on the widget`, so the "bottom" frame is only as scrolled as that fallback
made it; `back_returns_to_main_menu=true` with `state_after_back.screen = MAIN_MENU`.

**Orchestrator's native Read verdicts (received 2026-12-08, recorded verbatim in substance):**

| Frame | Verdict |
|---|---|
| `menu_main_win.png` | **PASS** |
| `menu_settings_top_win.png` | **PASS** |
| `menu_settings_bottom_win.png` | **NOT PROVEN — OPEN.** Content is near-identical to the top frame; with `scroller_found=false` the fallback never actually scrolled. Do not claim "bottom" from this pair. |
| `_staging/shots/w10a/night_hud_t90_win.png` | **PASS (clock).** Read 2026-12-08 by the orchestrator: PIE night at game clock **01:34**, the clock renders top-centre, white/grey, legible against the black sky; park geometry and lit trees visible. No stamina bar drawn — consistent with the bar's design (chase/hide only; CHASE_1 ended ≈ game 01:20). |
| `_staging/shots/w10a/night_hud_t300_win.png` | **PASS (clock).** Same frame family at game clock **05:03**: clock renders, legible; scene shows the park edge with headlights/buildings. At this sample the clock reads light grey, not amber; whether that is the documented half-opacity khaki (`HudClockOpacity = 0.5f`) or a colour defect is **UNVERIFIED by eye on a downscaled window capture** — the pixel-exact check belongs to the HUD colour tests, not this frame. |
| Objective row in both HUD frames | **NOT OBSERVED — UNVERIFIED.** Neither frame shows the objective text; whether it is absent by design at these times or simply unreadable at the window capture's 1280×688 scale cannot be decided from these images. |

**Instrument finding — the capture routes, measured, recorded where the pack documents them
(`render_capture.py` module docstring, routes 2 and 3):**

- The 1920×1080 `*_native.png` frames are **engine-viewport-only**. `HighResShot` excludes UMG
  overlays by construction (`bShowUI = false`, `UnrealClient.cpp:1806`); the renders confirm it
  in the pixels — no menu, no settings page. They can never carry a UMG verdict.
- The `*_win.png` frames are **whole-editor-window** captures (`CaptureEditorImage`) and are
  the **only UMG-capable route that produced frames in-editor** this run — UMG is visible in
  them.
- The win frames measure **1280×688** despite the 1920×1080 request: that is the editor
  window's client area, the route's own geometry, not a capture failure. Measured this session:
  natives 1920×1080; wins 1280×688 (bytes in the table above).

#### A5 — Level identities + navmesh, including the tower bake-band question — **PASS**

| Level | Grid | On-mesh | Islands (one-step) | Adjacency | Agent |
|---|---|---|---|---|---|
| `L_ParkNight` | baseline 21×21@600 | **441/441** | 1 (441 pts) | 840/840 | 44 / 196 |
| `L_TowerNight` | bounds 21×21 | **441/441** | 1 (441 pts) | 840/840 | 44 / 196 |
| `L_HomeDawn` | baseline 21×21@400 | **418/441** | 1 (418 pts) | 792/840 | 44 / 196 |

**Tower bake-band-vs-floor question — answered.** The plane sweep (11 z planes, 441 pts
each) shows the floor is fully covered: z=0/100/200/280 planes each project **441/441** onto
the navmesh at z=**-20.0**; z=400 gives 9/441 (z 280–690), z=600/800 give 2/441 (z 690),
z=1200 gives 1/441 (z 1150), z=1600/1960 give 9–11/441 (z 1730–2180), z=2200 gives 11/441
(z 2170–2189). So the tower has a complete ground-floor navmesh plus small upper platforms;
the "bake band z 280..2210" recorded in the 2026-12 audit is the **upper islands only**, not
the whole bake. Tower window/coverage beyond the 21×21 grid remains unmeasured.
Home reproduces the 5.8 baseline exactly: **418/441 at z=0.0**, islands 1, adjacency 792/840.

### Stage A verdict

- `MASTER DONE ok=1` — required marker present (copy `:4243`).
- A1 PASS · A2 PASS · A5 PASS.
- A3 **PARTIAL**: real pawn at the authored start, real chase and capture, real cutscene
  mirroring and audio — but an `OnNightSurvived` 360 s night was **not** produced (loss at
  `night_hours=1.112`), and no HUD frames exist because the night ended before 90 s.
- A4 **PARTIAL**: menu and settings top/bottom have native + window frames; the loading
  screen has none (`could not instantiate GNLoadingScreen by either route`).
- `UNVERIFIED` from this stage: a surviving full night; the loading-screen render; UMG
  content through the MCP `CaptureViewport` route (the window frames are the substitute);
  the tower's full coverage/island count beyond the 21×21 bounds grid.

---

## Stage B — PhysicsAsset rebuild — **BLOCKED at run 1 (rc=4), nothing written**

Runbook: `_staging/roadmap/unitsfix_physics_runbook.md`. Launcher written from its §3:
`_staging/roadmap/w10b_physics_go.ps1` (kill → re-arm `PackageRestoreData` → launch
`-unattended -nopause -NoLiveCoding -nullrhi -ExecCmds="py …/rebuild_physics_v2.py"` →
poll for `rebuild_physics_v2] DONE` with a 600 s deadline → kill → print the receipt).

Preconditions verified before the write: script sha256
`40bf5fbd4659b741e61fb86f6672924b28f6222b315b8c1e28f10610b532b95b`, 48,089 B (matches the
runbook pin); backups copied to `_staging/roadmap/backup_physicsasset/` —
`GN_Grandpa_v43.uasset` 8,135,357 B sha256 `650383beec7aa1df5e3329ca80dbdc2d54f4fb7bffdca649583bea7055069c63`,
`GN_Grandpa_PhysicsAsset.uasset` 5,183 B sha256
`04f04f5ec077675383471fc5f27ee37289ab095ef3a99fcc8d72eede0a70ce42`; target
`GN_Grandpa_v43_PhysicsAsset.uasset` absent (the expected write-path pre-state).

Run 1 (wrapper log `_staging/roadmap/w10b_run1_wrapper.log`, engine log
`_staging/physicsasset_v2_run1.log`), markers at `:2798-2857`:

```
[rebuild_physics_v2] MESH height=181.865129 cm capsule=196.000 S=1.077722 table_S=1.077722 drift=0.000000 PASS
[rebuild_physics_v2] PRECHECK asset_exists=0
[rebuild_physics_v2] CREATE returned=/Game/GN_Character/GN_Grandpa_v43_PhysicsAsset.GN_Grandpa_v43_PhysicsAsset
[rebuild_physics_v2] ABORT post-create read failed: skeletal_body_setups unreadable
    (attr: 'PhysicsAsset' object has no attribute 'skeletal_body_setups';
     get_editor_property: PhysicsAsset: Failed to find property 'skeletal_body_setups' ...).
    Nothing saved; kill this editor without saving (design risk 3).
[rebuild_physics_v2] RESULT rc=4 WRITE-FAILED
[rebuild_physics_v2] DONE
```

Runbook §7 mapping: **rc=4 = WRITE-FAILED, cause `unreadable instrument`** — and §11 names
this exact case: "If both channels fail on this build the script aborts (rc=4) rather than
reporting a zero it cannot prove." The abort fired **before** `SAVED asset=`, so per §7 the
editor was killed without saving.

Verified on disk after the run: `GN_Grandpa_v43_PhysicsAsset.uasset` **absent**; live
`GN_Grandpa_v43.uasset` and `GN_Grandpa_PhysicsAsset.uasset` byte-identical to the backups
(same sha256s); `_staging/roadmap/physicsasset_probe.json` **not written**; no editor process.
Not re-attempted and not patched: the wave brief says rc≠0 is reported, not improvised.

**Diagnosis confirmed against the engine header (orchestrator, 2026-12-08).**
`UPhysicsAsset::SkeletalBodySetups` is `UPROPERTY(instanced)` with **no editor specifier**
(`E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Classes\PhysicsEngine\PhysicsAsset.h:212-213`),
so `get_editor_property` cannot see it. The plain-attribute channel that worked on 5.8
(`design_physicsasset.md:524`) is absent on the 5.9-created asset. **The rc=4 abort was
correct, and `rebuild_physics_v2.py` is not rewritten this wave** — a rewrite by guesswork
would replace a measured no-write with an unmeasured one. The only warranted next step is a
~2-minute **read-only** probe on a freshly created `GN_Grandpa_v43_PhysicsAsset`
(`type(asset)`, `dir()` entries matching `body|setup|constraint`, and
`unreal.new_object(unreal.SkeletalBodySetup, outer=pa)`); if no Python write route exists,
Stage B defers to a C++-helper lane (Plan B-C++ per `design_physicsasset.md:326`/`:677`).
Probe status: see the Stage B probe section below (added when it runs).

### Stage B probe — READ-ONLY, prepared and not yet run

`_staging/roadmap/w10b_probe.py` (sha256 `2b22affd…`) and its launcher
`_staging/roadmap/w10b_probe_go.ps1` (sha256 `f2b01103…`), both syntax-checked. The driver
waits for the editor world, asserts the target asset is ABSENT, creates
`GN_Grandpa_v43_PhysicsAsset` in memory with the call Stage B proved
(`unreal.SkeletalMeshEditorSubsystem.create_physics_asset(mesh, True, 0)`,
`rebuild_physics_v2.py:934`), and records: `str(type(pa))` and the class name; the `dir()`
entries matching `body|setup|constraint`; `get_editor_property` on `skeletal_body_setups` /
`SkeletalBodySetups` / `body_setups` / `skeletal_body_setup` / `constraints` /
`constraint_setup`, each result or exception kept; and
`unreal.new_object(unreal.SkeletalBodySetup, outer=pa)` plus a no-outer control. It SAVES
NOTHING; the launcher kills the editor with Stop-Process and prints the target's on-disk
presence before and after.

**Status: prepared, not yet run — the current editor moment is the evasive night's.**
Exit codes: 0 PROBE DONE / 1 no marker / 2 infrastructure.

## Stage C — Grandpa unitsfix reimport + cloak rebind — **STOPPED at §3.1's positive control; nothing imported**

Runbook: `_staging/roadmap/unitsfix_editor_runbook.md`. Drivers written from its §7 **verbatim**
(only the probe's documented per-run `TAG` line differs between the three copies):
`_staging/unitsfix_probe_before.py`, `…_after_mesh.py`, `…_after_anims.py`,
`_staging/unitsfix_import_mesh.py`, `_staging/unitsfix_import_anims.py`; launcher
`_staging/roadmap/w10c_go.ps1` (E1 wrapper shape); backup block `_staging/roadmap/w10c_backup.ps1`.
All five Python drivers pass `py_compile`.

Preconditions, measured: candidate `Art/GN_Grandpa_v43_unitsfix.fbx` **2,422,588 B, sha256
`6adc7b5e…3fd0a`** (matches the pin); shipped FBX untouched **2,393,500 B `83d00cb7…ff203`**;
no editor running; §4.1 backups at `_staging/backup/unitsfix_2026-12-07/` with
`manifest_before.csv` and copy-verify `bad=0`; the cloak backup hash **`d4dfdbc7…`** matches the
E1 repair the runbook quotes at §4.2.

**The stop.** The runbook's §3.1 probe (`_staging/unitsfix_probe_before.json`, log
`_staging/unitsfix_probe_before.log`, `[UFX] WROTE`) reports:

| Probe | Runbook expectation (pre-import) | Measured |
|---|---|---|
| bone set | 24 bones, dotted names, no `GN_Endo` | **25 bones** — `GN_Endo` + 24 **underscore** names; `parent_map_matches=false` |
| P1 root local scale | ≈ (100,100,100) — the instrument's positive control | **(1,1,1)** |
| all local scales | root 100, children 1 | **1.0 on all 25** ⇒ composed = 1.0 for any parent chain |

Runbook §0 stop condition 1 fires on P1 alone ("if the root is already ≈1.0, stop; do not
import"). **No import, no anim delete, no rebind, no rollback** (nothing changed; the §4.1
manifest re-hashes `bad=0` after the run, `git status Content/GN_Character/` shows only the
pre-existing `M CA_GN_Cloak.uasset`, `NO_EDITOR`, and no `unitsfix_import_*.json` exists).

**The premise is refuted by the project's own gates, not merely stale.** The probe's P3/P6/G1/G5
values are already the post-fix ones — mesh height **181.8651 cm**, origin_z 90.9326, skeleton
`/Game/GN_Character/GN_Grandpa_Skeleton`, 3 material slots, physics asset `GN_Grandpa_PhysicsAsset`,
section 2 BOUND to `CA_GN_Cloak` (`section_resolves=1 resolved_is_wrapper=1 inner_asset_is_chaos=1
inner_sim_models=1`), sections 0/1 unresolved, anim lengths **1.466667 / 0.766667 / 2.966667 /
1.3 s** — and this wave's own RHI precondition log (same tree, 2026-12-07 22:01) carries the
runtime gates:

- `_staging/testrun_gate_final_rhi.log.copy:4752` — `runtime spine02: s=(1.00,1.00,1.00) t=(0.0,3.7,117.7)`.
  This is **P5's PASS value**, read from `Comp->GetComponentSpaceTransforms()[spine_02]`
  (`Source/GrandpaNight/Tests/GNClothAssetTests.cpp:3040-3046`), whose own comment says `~1` means
  "runtime bones are clean". `s=(100,100,100)` is absent.
- `:4832` — `threat mesh scale 1.0777: mesh 181.9 cm -> capsule 196.0 cm, origin_z 90.93 -> rel_z -98.00` (P4 PASS).
- `:4680` `SimConstraintsAreAuthored` Success; `:4682` `tethers=3716 untethered=0 bad_anchor=0
  max_tether=124.7cm hem_max_distance=7.2cm`.
- `:4730` `SimStaysFiniteAndSeated` Success; `:4797` span diagnostic (non-gating by its own text)
  `BadBounds=0/60 worst_span=200.5cm still=196.2cm walk=200.5cm bar=400cm`.

The same runtime line reads 1.00 in every suite log I checked going back to 2026-11-07
(`_staging/testrun_w94v4_full_nullrhi.log.copy:3622`; `testrun_w99e1_nullrhi.log.copy:3936`;
`testrun_w9_final2_nullrhi.log.copy:3947`), so the 2026-10-16 "100×" reading has no on-disk suite
receipt after that date — **what removed it, and when, is `UNVERIFIED`**. `w116` is *not* the
explanation: `_staging/w116_reimport.py:37` imports the **shipped** FBX, and
`w116_reimport.json` shows a geometry fix (325.107 → 192.054 cm), not the units surgery.

**Verdict: Stage C produced no change and needed none it could verify.** Importing the candidate
now would re-import the same 181.8651 cm geometry, delete and recreate the four working animations,
and re-roll the cloak binding, on a premise the live asset contradicts at every gate the runbook
itself defines. §0 forbids it; the wave brief says stop and report.

**Orchestrator re-verified 2026-12-08: probe JSON all-25 scales=1.0; RHI :4744/:4755 refbone
gate 0-not-one; :4832 1.0777; census section 2 BOUND.** Nothing more is owed on Stage C; the
`UNVERIFIED` line on what removed the 100× stands exactly as written. (The receipt's duplicated
`## Stage C` headings were already removed before this message; one heading remains.)

`UNVERIFIED`: whether the *mesh's* own `FReferenceSkeleton` ever differed from the skeleton asset's
ref pose (the probe reads the skeleton asset; the runtime component-space read covers the operative
quantity); what removed the 100× between 2026-10-16 and 2026-11-07; and the candidate's own
in-editor import result — deliberately not measured, because the stop condition forbids the import.
G4's PIE night and the front/side renders were not produced: there is no visual change to judge,
and no new night is evidence about an untouched tree beyond Stage A's.

**Consequence (as of Stage C's stop):** Stage D was not run at that point — the brief
conditioned it on A/B/C green; B is blocked and C stopped. **Superseded 2026-12-08 by the
orchestrator: the condition was lifted and D was attempted — it is BLOCKED at its own dry
preflight, see the Stage D section.**

## Stage D — Level materials — **AUTHORISED by the orchestrator 2026-12-08; A/B/C-green condition lifted**

The condition is lifted with the orchestrator's rationale, recorded here: Stage B is an
instrument gap and Stage C's premise was refuted; neither is a data dependency of level
materials, and the tree carried a green **309/308/1** RHI suite an hour before the wave.
Pack: `_staging/roadmap/materials/` (order `copy_reports` → `dry_preflight` → `run_real` →
`verify`). `.umap`/`.uasset` writes are expected for this stage; no Source/Config/git writes.
Stage B is explicitly NOT to be touched this wave — Plan B-C++ is a later build lane.

**Decision 0 (README §0), recorded BEFORE the run:** the pipeline's `ASSIGN` table is accepted
as authored, and fabric stays **ON** (`run_real.ps1`'s default `GN_MATERIALS_FABRIC=1`). The
four meshes where the live candidate differs — `SM_Tower_Ground`, `SM_Tower_ShaftShell`,
`SM_TowerWindow`, `SM_Home_Ground` — are therefore re-pointed to the pipeline's choice, not
left as they are. This is the pack's own recommendation; the alternative would be a data
change nobody specified in this wave.

**Status: RUN 2026-12-08 10:55 local — BLOCKED at the pack's own dry-preflight gate. The real
run was NOT attempted, and no project file was written.**

- **Step 1 — `copy_reports.ps1`: PASS.** `COPY_REPORTS VERDICT: PASS copied=2 failed=0
  refused=0 stamp=20261208-055526Z`; the two preserved files are
  `level_materials_report_20261208-055526Z.txt` (49 357 B, sha256 `8CA11003…`) and `.json`
  (22 036 B, sha256 `D93D8C8C…`). The preserved content is a `PASS mode=DRY exit=0
  failures=0` report dated **2026-10-17 15:14:40** (Copy-Item preserves mtime).
- **Step 2 — `dry_preflight.ps1`: FAIL.** `DRY_PREFLIGHT VERDICT: FAIL exit=1` (log
  `_staging/roadmap/materials/logs/dry_preflight_20261208-055534Z.log`). The ingest's own
  verdict: `INGEST_LEVEL_MATERIALS VERDICT: FAIL  mode=DRY exit=1 failures=13 unfilled=0
  engine_slots=0 -- dry run: 13 preflight failure(s)` (`:699`); `PREFLIGHT COMPLETE -- 0
  warnings, 13 failures` (`:681`); `*** 13 FAILURES -- do NOT run --real until they are fixed
  ***` (`:697`). The script confirms `:693 It wrote no .uasset, no .umap and no Config.`
- **Step 3 — `run_real.ps1`: NOT RUN, deliberately.** By the pack's contract the runner
  "runs the dry preflight and stops on anything but PASS" (README §3, `run_real.ps1:10-11`),
  so it would only re-print this refusal; and the lead's instruction for this stage is "do
  not patch the importer mid-run … if it produces a partial result, that is the finding".
  No importer, table or project file was touched.

**What the 13 failures are — measured, not guessed.** `[0b-bis] COMPLETENESS` reconciles the
ASSIGN tables against `E:\GNight\_staging\geo\out` in both directions
(`ingest_level_materials.py:1241-1258`). Today it reads **`47 SM_*.obj on disk, 34 in the
tables above`** and fails on 13 tower meshes with no row: `SM_Tower_AntennaMast`,
`SM_Tower_CableDrum`, `SM_Tower_CableTray`, `SM_Tower_ConduitRun`, `SM_Tower_Gauge`,
`SM_Tower_Insulator`, `SM_Tower_Plinth`, `SM_Tower_ServicesBracket`, `SM_Tower_SignPlate`,
`SM_Tower_ValveWheel`, `SM_Tower_VentCap`, `SM_Tower_VentLouvre`, `SM_Tower_Winch` (log
`:156-168`, each `MISSING FROM THE TABLES: … it would have been left on
WorldGridMaterial`). They are **live assets**, not source leftovers: all 13 `.uasset` files
exist in `Content/Art/Tower/`, and git shows them committed in `0970ff9` (2026-10-01) and
`8b3597f` (2026-09-30). The `.obj` files carry 2026-09-30/10-01 mtimes.

**The contradiction that makes this a finding rather than a regression:** the preserved
2026-10-17 report ran the SAME check and read **`34 SM_*.obj on disk, 34 in the tables …
0 on disk uncovered`** (its `[0b-bis]`, `level_materials_report_20261207-prepcheck.txt:157`).
Same script (mtime 2026-10-17 15:14:40, 11 ms before that report), same directory, same
glob — 34 then, 47 now. `_staging/geo/out` is untracked (0 files in git), so **how the 13
`.obj` re-entered the tree after 2026-10-17 with their original timestamps is UNVERIFIED** —
what is measured is that they are there now, their `.uasset` counterparts have been
committed since 2026-09-30/10-01, and the tables never covered them.

**Consequence:** the first real slot verdict in the project's history is **still owed**. The
blocker is a data gap, not an instrument fault: 13 live tower props need material rows
(which material per prop is a design decision this lane must not invent), or an owner
decision to scope the completeness check. The 34-mesh / 42-actor-slot denominator is
unchanged and remains the only correct one — not "39/39".

**Instrument note (cosmetic, after the verdict):** `dry_preflight.ps1:202` throws
`InvalidOperation … Trim() … null` because `$errText` is null in the FAIL path; the verdict
had already been printed and the exit code was correct. Recorded, not patched (same rule).
