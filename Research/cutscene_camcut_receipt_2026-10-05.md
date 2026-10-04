# Sequencer camera cuts in PIE — the receipt, and the framing verdict

**Lane W4-G2 · 2026-10-05 · engine UE 5.8.3 CL 58210709 · build unchanged (DLL 05.10 01:36:29,
newer than every source file; no C++ was edited and none was needed)**

## What was asked, and what is true

The brief asked for a rendered receipt that the Sequencer camera cuts fire and the framing
is right. The first half is true and measured. The second half is **false for all three
cutscenes**, and the renders are committed so the verdict can be re-checked.

| Cutscene | Level | Cut took the view target? | Renders? | Framing composed? |
|---|---|---|---|---|
| `CS_01_Gate` | `L_ParkNight` | **YES** — 27 cine frames | yes | **NO** — 0/27 frames contain him; 121.5°–127.6° off-axis at 50.9–61.3 m |
| `CS_02_Factory` | `L_FactoryNight` | **YES** — 29 cine frames | yes | **NO** — 0/29; 72.6°–103.1° off-axis at 58.6–68.3 m |
| `CS_03_Dawn` | `L_HomeDawn` | **YES** — 32 cine frames | yes | **NO** — 15/32 in frustum but **occluded by a wall** in every frame rendered |

"Off-axis" is the angle between the camera's forward vector and the camera→antagonist
vector. The cut camera's `FieldOfView` is 37.5, which in Unreal is a **horizontal
half-angle**, so anything past 37.5° cannot be in frame. `_staging/analyse_camcut_framing.py`
prints the whole table from `result_<Map>.json`; it is arithmetic, not an opinion.

## The reported blocker is fixed, and fixing it was not the receipt

`captureTransform` is now supplied explicitly and the schema error is gone:

```
PASSED captureTransform location=(-2500.0,4400.0,400.0) rotation=(-8.0,175.0,0.0) scale=(1,1,1)
schema error GONE. return head = {"returnValue":{"image":{"mimeType":"image/png","data":"iVBORw0KGgo...
control image: CONTROL_captureTransform_levelviewport.png (1356813 B)
```
(`_staging/control.out`)

**But it cannot be the framing receipt, for two reasons read in engine source on this
machine:**

1. `EditorAppToolset.cpp:1089` — `FEditorViewportClient* ViewportClient = GCurrentLevelEditingViewportClient;`
   It renders the **level-editing** viewport. `SLevelViewport.cpp:4991` swaps that for the
   PIE viewport on play (restored at `:5192`), so the client it reads is the editor's, not
   the one the Sequencer drives.
2. `EditorAppToolset.cpp:1117-1121` sets the view location/rotation from the supplied
   transform and `:1129-1135` restores it. **A supplied transform overwrites the pose under
   test.**

`CONTROL_captureTransform_levelviewport.png` demonstrates (1) visually rather than
argumentatively: the frame carries the **editor's axis gizmos** (bottom-left and
bottom-right) and shows the ground from the transform I chose — visibly not the cut's shot.

The instrument that does see the cut is `AutomationLibrary.take_high_res_screenshot`
→ `AutomationBlueprintFunctionLibrary.cpp:1266`
`LevelViewport->GetActiveViewport()->TakeHighResScreenShot()`, which under PIE-InViewport
is the swapped-in PIE viewport.

## FOUR faults, none of them the one in the brief

The brief named `captureTransform`. It was real, and it was the **fourth** thing wrong.

**1 — the camera cut never took the view target, for a reason that looked like a bug.**
`MovieSceneCameraCutGameHandler.cpp:406-409` does
`if (ensureMsgf(PC, ...)) { PC->SetViewTarget(CameraActor, TransitionParams); }`.
Python cannot start PIE InViewport — `LevelEditorSubsystem` in 5.8 has no
`editor_play_in_viewport`, only `editor_play_simulate` (measured member list) — and
**Simulate has no local player**. Measured on the Simulate run: view target `SpectatorPawn`
for all 75 samples, `get_player_character` returned `None`. The fix was to start PIE over
MCP with `playMode=PlayMode_InViewPort` (`_staging/run_camcut_pie.ps1`). **Zero C++
view-target code was added**; the brief was right that none is needed, and this is why.

**2 — the screenshots that "worked" wrote nothing.** A run fired 75
`take_high_res_screenshot` calls, every one returned a valid `AutomationEditorTask`, zero
errors, **0 files**. Cause: the editor was launched `-WindowStyle Minimized`. A minimised
window has nothing to render. An instrument that returns success and writes nothing is the
exact failure shape this project keeps being fooled by.

**3 — the capture window truncated two of the three cuts.** `cs_seconds + 14` gave:
`CS_01_Gate` needed 22.6 s, window 23.0 (just fit) · `CS_02_Factory` needed 25.7, window
24.0 (**1.7 s lost**) · `CS_03_Dawn` needed 32.3, window 25.0 (**7.3 s lost**). Cue latency
is not a constant — the endpoint waits for `IsMenuOpen()` to go false
(`GNCutsceneEndpoint.cpp:442-445`) and it measured 13.6 s / 15.3 s / 12.8 s. Now
`cs + 34`, and the receipt carries `cine_span` so a truncation cannot hide again
(final spans 11.0 s / 11.8 s / 14.3 s against cuts of 9.0 / 10.0 / 11.0 s).

**4 — the editor quit the moment the script returned.** `EditorPythonExecuter.cpp:71-78`:
`if (bIsRunning) { if (!GetKeepPythonScriptAlive()) { RequestExit(); return; } }` →
`RequestExit()` (`:119-127`) defers `QUIT_EDITOR`. Measured twice: both runs ended with
`LogExit: Exiting.` ~30 s in, immediately after the first field sample, with **zero**
`[GNCAM] t=` lines ever written. The flag is not settable from Python —
`unreal.EditorPythonScriptingLibrary` does not exist, the header is in the plugin's
`Private/EditorUtilities/`. Every other probe script here finishes inside a second, which is
why none ever hit it. The `py` console command is the same plugin entry point
(`FPythonCommandExecutor`, `PythonScriptPlugin.cpp:322-327`) with none of the quit logic.

## The cut also RELEASES the view target, which the committed last frames show

All three runs went `CineCameraActor` → `GNCharacter` and stayed there:

| Level | cine frames | then post-cut frames | view target after the cut |
|---|---|---|---|
| `L_ParkNight` | 27 (t 11.07 … 22.07) | 43 | `GNCharacter` |
| `L_FactoryNight` | 29 (t 15.31 … 27.11) | 39 | `GNCharacter` |
| `L_HomeDawn` | 32 (t 12.78 … 27.07) | 36 | `GNCharacter` |

That is the engine's own restore at `MovieSceneCameraCutGameHandler.cpp:124`
(`PC->SetViewTarget(PreviousViewTarget)`), and it is why the committed
`L_ParkNight_CS_01_Gate_cut_069.png` is a first-person frame rather than a cut frame — the
capture burst outlasts the cut. So the two halves of the camera-cut contract are both
observed: the engine **takes** the view target for the sequence's duration and **gives it
back** at the end, and the pawn is not left stranded behind a cine camera. This is also why
zero C++ view-target code is the right answer: both halves already work.

## The map assertion, and a defect it caught

Three ways, each sampled where it can be true: `editor_world_confirmed` (the level the
harness actually loaded, handed in via the MCP bridge's own `get_current_level` — an
independent channel), `pie_world`, `world_path_name`, plus the engine's own
`LogPlayLevel … UEDPIE_0_<Map>` copy line. All three agreed on all three runs
(`map_all_three_agree: true`).

The first version asserted the editor world **before** `load_level` and reported
`all_three_agree: false` on Factory. That was the assertion's fault, not the level's: the
editor is still on `EditorStartupMap` (the park, `Config/DefaultEngine.ini:3`) when the
probe boots. An assertion that can only be evaluated in a phase where it reads null is a
gate that does not work.

## The pawn gate

`GrandpaNightGameMode.cpp:1313-1353` (`EvaluateDawnGate`) needs a latched pawn, alive, and
above a composed kill plane. The three-way map/world check above is not that gate; the
night's own outcome is.

| Level | Pawn at start | `(0,0,0)` fallback? | Night outcome |
|---|---|---|---|
| `L_ParkNight` | `GNCharacter` at `(-2500.0, 4400.0, 100.3)` | no | **Win** `elapsed_s=360.001 event=OnNightSurvived` |
| `L_FactoryNight` | `GNCharacter` at `(5600.0, -5600.0, 200.0)` | no | **Win** `elapsed_s=360.171 event=OnNightSurvived` |
| `L_HomeDawn` | `GNCharacter` at `(700.0, 400.0, 334.2)` | no | **no win** — Caught at `elapsed_s=29.844`, `dist_to_threat=192.4cm` vs `attack_distance=220.0cm` |

`L_ParkNight`'s pawn is at the authored `PlayerStart_1` `(-2500, 4400, …)`, which is the
value the project already treats as correct.

## Why the framing is wrong — this is the actual defect

The camera **transform track is perfect**: measured camera positions land on the authored
keys to the centimetre. `CS_01_Gate` frame 0 authored `loc(1800,-900,165) rot(0,-4,20)`
(`_staging/build/author_cutscenes.py:263`) and measured `(1800.0, -900.0, 165.0)
(-4.0, 20.0)`; frame 180/269 authored `loc(3000,-450,172) rot(0,0,35)` and measured
`(3000.0, -450.0, 172.0) (0.0, 35.0)`. Same for Factory and Home.

**The keys point somewhere the antagonist is not.**

- **`CS_01_Gate`** — camera at `x≈1800…3000, y≈-900…-450` (the gate) at yaw 20→35°.
  `BP_Threat_C_0` is at `(-2500.4, 1815.9, 113.4)`. He is **121.5°–127.6° off the camera's
  axis — behind it.** The comment at `author_cutscenes.py:259-261` says *"The camera never
  approaches him"*, so a distant shot was the intent, but distant was never reconciled with
  in front of him.
- **`CS_02_Factory`** — the comment at `author_cutscenes.py:301` says *"pans with him"*, and
  the keys move yaw `-140 → -111.3`. That rotates **away** from him: off-axis grows
  `72.6° → 103.1°` while the distance grows `58.6 → 68.3 m`. The comment and the numbers
  contradict each other.
- **`CS_03_Dawn`** — this one is aimed correctly: off-axis `14.2°–56.0°`, distance
  `10.1–13.7 m`, and he is inside the 37.5° frustum for **15 of 32** frames. But **every
  frame rendered is a featureless dark-blue wall.** He is *in* the frustum and *occluded*.
  This is the case that proves the render gate is not optional: the arithmetic says
  "composed" and the screen says "a wall".

All three are `.uasset` camera-key problems. Fixing them means re-authoring the keys, which
is outside this lane's ownership (no `.uasset`/`.umap` edits) and is reported, not patched.

## Two more things the runs surfaced, not fixed

- **`L_HomeDawn`'s night cannot be survived.** Front end dismissed cleanly
  (`autoplay OK: front end dismissed, world unpaused`, `menu_open=1 paused=1 -> menu_open=0
  paused=0 attempt=1`), then at `elapsed_s=29.844` / `night_hours=0.497`:
  `night beat jumpscare duration=0.800s dist_to_threat=192.4cm attack_distance=220.0cm
  threat=BP_Threat_C_0 player=GNCharacter_0` → `night terminal state=Death
  trigger=jumpscare_handoff outcome=Caught`. Grandpa spawns ~1.9 m from the player. **The
  dawn gate is therefore never exercised on Home**, so `EvaluateDawnGate`'s third condition
  has no receipt on that level.
- **The screenshots carry no UI.** `UnrealClient.cpp:1806` hard-codes `bShowUI = false` on
  the high-res path. So these frames show the 3D scene only — no HUD, no subtitles. That is
  the instrument, not a defect in the cutscene, and it is stated so nobody reads the
  absence of a subtitle as a subtitle bug.

## Instrument notes worth keeping

- `take_high_res_screenshot(res_x, res_y, filename, …)`. The shape the previous helper used,
  `fn(0.0, 0, 0, path)`, raises
  `TypeError: … Failed to convert parameter 'filename'` — measured. That is
  `take_automation_screenshot`'s signature.
- `EditorLevelLibrary.get_pie_worlds()` requires `include_dedicated_server` positionally.
- `EditorLevelLibrary.get_game_world()` and `UnrealEditorSubsystem.get_game_worlds()` **do not
  exist** in 5.8 Python. The real accessors are `get_pie_worlds(False)` and
  `UnrealEditorSubsystem.get_game_world()`.
- `PlayerController.get_pawn()` does not exist; it is `get_controlled_pawn()`.
- `World.get_map_name()` does not exist; `get_path_name()` returns
  `/Game/GrandpaNight/Maps/UEDPIE_0_<Map>.<Map>`.
- `unreal.Vector` has `length`, **not** `dist`.
- `unreal.register_slate_post_tick_callback` returns a handle and
  `unregister_slate_post_tick_callback` needs **that handle, not the function**. Passing the
  function raised `TypeError: … Failed to convert argument 'function' to '_DelegateHandle'`
  on every tick, which re-entered `finish()` and left `result_L_ParkNight.json` truncated at
  line 2813. Both fixed; `finish()` is now idempotent.

## A verdict this lane refused to write

The first successful run wrote
`"CAMERA_CUT_TOOK_VIEW_TARGET": false, "samples": 0` — the probe had died on its first
sample and the file was indistinguishable from a measured negative. `finish()` now returns
the string `"UNDETERMINED -- 0 samples collected"` with the errors beside it when there are
no samples. A gate that cannot fail is a gate that does not work.

## Reproduce

```powershell
_staging\chain_camcut.ps1                 # all three levels, full 430 s nights, in sequence
_staging\run_camcut_pie.ps1 -MapName L_ParkNight -Quick -WindowSeconds 14   # burst only
python _staging\analyse_camcut_framing.py # the framing table above, recomputed
```

Files: `_staging/run_camcut_pie.ps1` (launcher, the map + PIE gates, the captureTransform
control), `_staging/build/cutscene_camcut_pie.py` (the probe),
`_staging/analyse_camcut_framing.py` (the framing arithmetic),
`_staging/build/camcut_api_probe{,2,3}.py` (the API measurements everything above rests on).
Receipts: `Research/evidence/cutscene_camcut_pie/result_<Map>.json`.