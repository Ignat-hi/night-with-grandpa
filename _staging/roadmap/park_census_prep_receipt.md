# Park census + capture script — preparation receipt (lane: editor script prep)

**Date:** 2026-12-07 · **HEAD:** `b0cb55e` · **Status:** script ready; NOT yet run in an editor (no editor was launched, no build, no project edit, no commit).

**Owner files**
- `E:\GNight\_staging\roadmap\editor\park_census.py` (new, 976 lines)
- `E:\GNight\_staging\roadmap\park_census_prep_receipt.md` (this file)

Nothing else was touched. No file under `Source/`, `Config/`, `Content/`, `Saved/` or the `.uproject` was modified.

---

## 1. What the script does

Read-only, one `-ExecutePythonScript` run:

1. **Loads `L_ParkNight` explicitly, once** — `unreal.EditorLoadingAndSavingUtils.load_map(MAP)` (`MAP = "/Game/GrandpaNight/Maps/L_ParkNight"`), then asserts the map name from **three independent sources**:
   - `unreal.GameplayStatics.get_current_level_name(editor_world)` → must equal `L_ParkNight`;
   - the editor world's own `get_name()` / `get_path_name()` → name + `....L_ParkNight` object path;
   - the `UWorld` that `load_map` itself returned, by its own path.
   There is **no `LogPlayLevel` line to read in an `-ExecutePythonScript` session** (PIE never starts), so the `load_map` return object is the third independent source in its place. A mismatch aborts with exit 3 **before** anything is counted — the wrong-world census cannot be produced confidently.
2. **Full actor census** — `EditorActorSubsystem.get_all_level_actors()`, every actor written with: `name`, `label`, `class`, `class_path`, `folder`, `loc` (x/y/z), `rot` (pitch/yaw/roll), `scale` (x/y/z), `mesh_path` + `mesh` for static-mesh actors, and world `bounds` + `aabb_min`/`aabb_max`. `find_actors(name=...)` is **not** used anywhere: it filters LABEL, not object name (AGENTS.md §2.5).
   Machine-readable JSON (`park_census_<ts>.json`) plus a human summary: per-class histogram, vegetation count, tree count, lamp-prop count, light-actor count, PlayerStart list, per-actor error count.
3. **Two render-gate frames** — a bird's-eye (largest ground slab, top-down, height derived from the slab half-diagonal) and a player-eye view (`PlayerStart_0`, 165 cm above the ground slab, yawed at the slab centre). Saved as `_staging/shots/park_census_<ts>_bird.png` and `_park_census_<ts>_eye.png`. No brightness claim is made: the frames are for the Read-tool gate.
4. **`--dry`** — prints the plan with no editor call and no file written. Works under plain `python park_census.py --dry` (no editor), and is detected from `SystemLibrary.get_command_line()` when the script runs inside the editor, because `-ExecutePythonScript=<path> --dry` does not put `--dry` into `sys.argv` (measured, `_staging/build/art_pass_park.py:346-365`).

Outputs:
- `_staging/roadmap/editor/park_census_<ts>.json` — census (written immediately after the census, so a mid-capture crash still leaves the roster)
- `_staging/roadmap/editor/park_census_<ts>_capture.json` — capture plan/probe/results
- `_staging/roadmap/editor/park_census_<ts>.log` — the same summary, `open(..., write_through=True)` so a killed editor keeps it
- `_staging/shots/park_census_<ts>_{bird,eye}.png`

**Read-only guarantee:** no `set_actor_transform`, no spawn/delete/rename/save; the only mutable state is the transient editor viewport camera used to aim the two frames. Nothing is saved.

---

## 2. Validation performed

### 2.1 Syntax
```
python -m py_compile _staging/roadmap/editor/park_census.py   -> OK
ruff check --select F821,F811,F841,E9 park_census.py          -> All checks passed
```
(`pyflakes` reports only the deliberate `import unreal  # noqa: F401` probe in `main()`; `ruff` UP031 percent-format noise is the project's established style, not a defect.)

### 2.2 Offline logic tests (plain Python, stub actors — no editor)
All passed:
- `build_stations` against a synthetic park shaped on the real w13 numbers (ground slab 12 000 × 12 000 cm, top z = 7.13, `PlayerStart_0` at (2100, −2100, 200)): bird z = 9 340.9 cm, eye = (2100, −2100, 172.1), yaw 135.0° — matches the hand calculation.
- `build_stations` fallbacks: no PlayerStart → slab centre; no mesh rows → empty plan + a named reason.
- `actor_record` with a stub matching the Python surface: full record, correct AABB, and a **recorded** error (not silence) when the mesh component is absent — the w13 "reads None silently" trap.
- `_harvest`: newest stable PNG is kept, a missing prefix returns a named reason.
- `write_json`: atomic round-trip.
- `dry_requested`: `--dry` token true, absent false.

### 2.3 `unreal.*` calls verified against the UE 5.9 source (engine at `E:\fortnite\UE_5.9`)

| Call in the script | Source evidence (UE 5.9) | Python-exposed? |
|---|---|---|
| `unreal.EditorLoadingAndSavingUtils.load_map` | `UEditorLoadingAndSavingUtils::LoadMap`, `Engine/Source/Editor/UnrealEd/Public/FileHelpers.h:63-64` (UFUNCTION BlueprintCallable) | yes |
| `EditorActorSubsystem.get_all_level_actors` | `EditorActorSubsystem.h:167-168` (BlueprintCallable) | yes |
| `UnrealEditorSubsystem.get_editor_world` | `UnrealEditorSubsystem.h:48-49` (BlueprintCallable) | yes |
| `GameplayStatics.get_current_level_name` | `Kismet/GameplayStatics.h:357-358` (BlueprintCallable, `WorldContextObject`) | yes |
| `actor.get_actor_location/rotation/scale3d` | `GameFramework/Actor.h:1567`, `:1588`, `:1709` (BlueprintCallable) | yes |
| `actor.get_actor_bounds(False)` → `(origin, extent)` | `Actor.h:1610-1611` (BlueprintCallable, out params) | yes |
| `actor.get_actor_label` / `get_folder_path` | `Actor.h:2733` / `:2757` (BlueprintCallable) | yes |
| `actor.static_mesh_component.static_mesh` | `AStaticMeshActor::StaticMeshComponent`, `StaticMeshActor.h:26-27` (BlueprintReadOnly UPROPERTY); `UStaticMeshComponent::StaticMesh`, `StaticMeshComponent.h:135-136` | yes |
| `SystemLibrary.get_engine_version / get_command_line` | `KismetSystemLibrary.h:214-215`, `:2046-2047` | yes |
| `UnrealEditorSubsystem.set_level_viewport_camera_info` | `UnrealEditorSubsystem.h:41-42` (BlueprintCallable) | yes |
| `UnrealEditorSubsystem.get_level_viewport_camera_info` | `UnrealEditorSubsystem.h:31-32` (BlueprintPure) | yes |
| `AutomationLibrary.take_high_res_screenshot` | `UAutomationBlueprintFunctionLibrary`, UCLASS ScriptName `"AutomationLibrary"` `AutomationBlueprintFunctionLibrary.h:74`; function `:143-144` (BlueprintCallable) | yes |
| `unreal.EditorPythonScripting.set_keep_python_script_alive` | `EditorPythonScriptingLibrary.h:12` (ScriptName `"EditorPythonScripting"`), function `:31` | yes |
| `unreal.register_slate_post_tick_callback` | `PySlate.cpp:131` (docstring at `:208`) | yes |
| `unreal.Rotator(pitch=…, yaw=…, roll=…)` | `FRotator` `HasNativeMake=MakeRotator`, `CoreUObject/Public/UObject/NoExportTypes.h:851`; `MakeRotator(Roll, Pitch, Yaw)`, `KismetMathLibrary.h:2262-2265` — **keywords only**, positional would be `(roll, pitch, yaw)` | yes |

Proven project scripts that exercise the same calls (5.8): `_staging/w13_park_census.py:22` (`load_map`), `:29` (`get_all_level_actors`), `:49` (`get_editor_world`), `:87` (`get_actor_bounds(False)` unpack), `:100-110` (the component-only `static_mesh` rule); `_staging/build/art_pass_park.py:900-1100` (in-editor screenshot + settle/harvest pattern); `_staging/build/verify_loop.ps1:100-137` (the `-ExecutePythonScript` lifecycle).

---

## 3. The brief's premise that did not survive measurement: `CaptureViewport`

The brief asked for the two frames through `CaptureViewport` with **all six `annotations` keys**. That contract belongs to the **5.8-era MCP tool**, and it is not callable in this lane on 5.9. Measured 2026-12-07:

1. **`CaptureViewport` does not exist in UE 5.9.**
   - `rg CaptureViewport` over `E:\fortnite\UE_5.9\Engine` (excluding `Intermediate/`, `Binaries/`) finds **only** the renderer's internal `SceneCaptureViewport` and one test fixture that uses the string as an arbitrary tool name — no tool function.
   - Byte scan of `E:\fortnite\UE_5.9\Engine\Plugins\Experimental\Toolsets\EditorToolset\Binaries\Win64\UnrealEditor-EditorToolset.dll` (3 996 088 B):
     `CaptureViewport` ascii=0 utf16=0 · `CaptureEditorImage` ascii=1 utf16=2 · `CaptureAssetImage` ascii=1 utf16=4 · `SetCameraTransform` ascii=1 utf16=1 · `GetCameraTransform` ascii=1 utf16=1. The controls prove the instrument finds function names in this DLL; `CaptureViewport` is genuinely absent.
2. **Its 5.9 successor is not Python-callable.** `USceneCaptureToolset::CaptureEditorViewport(CaptureTransform, Annotations, bShowUI, ViewportId)` exists (`SceneCaptureToolset.h:575-580`) and takes `FViewportAnnotationConfig` — whose six fields are exactly the old six keys: `GridSpacing :97`, `GridExtent :101`, `GridHeight :105`, `MaxLabelDistance :109`, `ClassFilter :113`, `MaxLabels :117`. But the UFUNCTION carries `meta=(AICallable, AIAccessMode="Read")` only; `PyGenUtil.cpp:2154-2157` exposes a UFUNCTION to Python **only** if it is `BlueprintCallable|BlueprintEvent` or has `PythonCallable`. It does not.
3. **Calling the MCP server from inside the script would deadlock.** The ModelContextProtocol server requires tool-result handling on the game thread (`ModelContextProtocolServer.cpp:1302` `checkf(IsInGameThread(), …)`) and marshals results there (`:1433` `AsyncTask(ENamedThreads::GameThread, …)`). An `-ExecutePythonScript` script is already on the game thread; blocking it in `urllib` waiting for a dispatch that must run on that same thread cannot complete.

**Therefore the script uses the in-process route the project already proved:** `UnrealEditorSubsystem.set_level_viewport_camera_info` + `AutomationLibrary.take_high_res_screenshot` across `SETTLE_FRAMES=3` frames (last kept, exposure is temporal — `Research/CAPTURE_EXPOSURE_ARTIFACT.md`), harvesting from `Saved/Screenshots` because the engine chooses the destination (`art_pass_park.py:940-950`). The old six-key annotations contract is documented in the module docstring as history; it has no live caller on 5.9. If an annotations overlay is ever needed again, it must be the MCP `call_tool` path from an **external** client process (like `_staging/build/w17_mcp.py`), not from inside the editor script.

---

## 4. Exact editor invocation (for the editor lane)

```powershell
# 0) exactly one editor lane per wave; UBT refuses to run while the editor is open
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

# 1) pre-arm PackageRestoreData.json (same guard as rebuild_and_launch.ps1:24-32):
#    a stale RestoreEnabled=true makes the editor restore packages on the game
#    thread and never service :8000 or run the script
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
  $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
  $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
  [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

# 2) launch the FULL editor (real RHI), NOT -run=pythonscript (that forces NullRHI)
$editor = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
Start-Process -FilePath $editor -ArgumentList `
  '"E:\GNight\NightWithGrandpa.uproject"', `
  '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000', `
  '-ExecutePythonScript="E:/GNight/_staging/roadmap/editor/park_census.py"' `
  -WindowStyle Minimized
```

Then poll the newest `Saved\Logs\NightWithGrandpa*.log` for `[CENSUS] DONE` (Python `print` lands as `LogPython:` lines) and/or poll for `_staging\roadmap\editor\park_census_*_capture.json`. The script enables `EditorPythonScripting.set_keep_python_script_alive(True)` when it registers the capture tick callback and releases it in `_finish_capture`, so **the editor exits on its own**; do not kill it. A `CAPTURE_DEADLINE_S = 240 s` wall-clock cap guarantees it cannot hang the lane even if every screenshot fails.

Plan preview with no editor at all:
```
python E:\GNight\_staging\roadmap\editor\park_census.py --dry
```

`PythonScriptPlugin` is not listed in the `.uproject`, but it mounts transitively — `ModelContextProtocol → ToolsetRegistry → PythonScriptPlugin` (`ToolsetRegistry.uplugin` dependencies; documented at `docs/topic/ai-and-npc.md:373-376`). No `.uproject` edit is needed for `-ExecutePythonScript`.

---

## 5. What the census will settle

- **The park art row's "UNVERIFIED in both directions"** (AGENTS.md §4): a fresh machine-readable roster after the 5.9 resave + two frames judged with the Read tool. This is the roster the art pass has been waiting for.
- **The settled-2026-10-01 numbers, re-measured**: 314 actors, 153 vegetation, 67 trees, 0 birch, 11 lamp props, 2 PlayerStarts. The new script reports `lamp_prop_count` **and** `light_actor_count` separately, so the "11 lamps" ambiguity (prop actors vs `PointLight` actors) can never recur. Classification uses the same word lists (`_staging/park_census.py:32-34`) so the comparison is like-for-like; every actor is in the JSON so the heuristic can be re-run offline.
- **The lamp row**: the W18 claim (4 upright `SM_Park_Lamp` housings + 7 `SM_industrial_wall_lamp` sconces) is re-derivable from `mesh_path` + transform + AABB for every lamp actor, without inheriting any census.
- **The scale rule** (`docs/topic/levels-and-art.md`): each mesh actor's `scale` and world AABB are in the roster, so the four metre-authored park meshes can be re-checked against their known sizes.
- **The PlayerStart situation**: both starts' names/locations are in `playerstarts` and in the eye station's `basis` string.
- The old census's `property_read_errors: 339` was instrument noise (it probed `static_mesh_component` on all 314 actors); this script probes only StaticMeshActors and reports genuine read failures with the actor name.

**Not settled by this script (do not read it as such):** navmesh coverage/islands (needs `showdebug navigation` or a bake receipt), collision, materials, lighting, audio, gameplay. The two PNGs are render-gate frames, not a brightness measurement.

## 6. Risks / UNVERIFIED

- The **native capture route is proven on 5.8** (`art_pass_park.py`); its 5.9 equivalents are verified in source (table above) but have **not run on this machine yet**. The script records a `probe` block naming exactly which calls exist, and marks stations `NOT-REACHED` instead of pretending; a missing route still leaves the census JSON intact.
- `take_high_res_screenshot` writes into `FPaths::ScreenShotDir()` (engine-chosen); the script harvests by filename prefix and requires a stable size ≥ 2 000 B, with a 4 s per-station grace so a slow write is not called a missing frame.
- Auto-exposure: a single frame is unmeasurable (2026-09-26 artifact); 3 settle frames are requested, the **last** is kept. No brightness claim is made by the script.
- If the largest horizontal slab after the resave is not the park ground, the bird station's `basis` string says which actor it used — the station is data-derived from this run, never a hard-coded coordinate.
- The census enumerates what `get_all_level_actors()` returns for the editor world (persistent + loaded streaming levels). If a level is unloaded, its actors are not in the roster; the count is a statement about the loaded editor world, the same instrument as the 2026-10-01 census.
