# The eyes gate — capture method, 2026-09-29

> **Executable form:** `_staging/build/capture_eyes_gate.py`
> **Status:** `MODE = "DRY"`, `py_compile` clean, dry run exit 0, fail path exit 1.
> **`UNVERIFIED` at runtime** — it has never been run against a live editor. See §10.
>
> Why this file exists: the gate failed three sessions running, in three *different* ways, and each
> failure burned a wave. The next session must not re-derive any of it. This is the checklist.

---

## 0. The rule being enforced

`AGENTS.md` §2.6 requires every geometry/material iteration to end with **a verdict on an actual
render, judged from the image**. The gate is the orchestrator's **native vision** via `read`
(`docs/topic/tooling-contracts.md` §7 — `ask-eyes.ps1` was retired as a gate on 2026-09-25).

This file governs the step *before* the looking: producing a frame that can be believed.

> **An image alone is not evidence. The image plus its sidecar is evidence.**

---

## 1. Checklist — run the gate like this

- [ ] **1.1** `kill → build → relaunch` per `AGENTS.md` §2.3. A live `UnrealEditor.exe` holds the
      Live Coding mutex and any UBT run after it fails in ~1 s with **zero compile errors**.
- [ ] **1.2** Exactly **ONE** editor lane this wave (`AGENTS.md` §2.1 rule 5). Nothing else touches
      the editor, MCP `:8000`, UBT, or `Config/`.
- [ ] **1.3** Set `MODE = "REAL"` in `capture_eyes_gate.py`. **Not a flag.** `-ExecutePythonScript=`
      forwards neither argv nor the environment, so `--real` silently does nothing.
- [ ] **1.4** Run exactly:
      `UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject -ExecutePythonScript=E:/GNight/_staging/build/capture_eyes_gate.py`
- [ ] **1.5** Read **every sidecar `.txt` first**. Check, in this order:
      - `frame_verdict` is `OK`
      - `temporal_neutralised` is `True`
      - `exposure_settled` is `True`
      - `camera_readback_delta` is `0.0`
      - `material_census` contains the actor you are about to judge
- [ ] **1.6** Only then open the `.png` and judge it.
- [ ] **1.7** Judge with `view_selected` + **MATERIAL** shading, not the default shading mode.
- [ ] **1.8** Ignore editor gizmos. They leak into every capture even with `bShowUI=false`: axis
      widget, nav buttons, light-bulb sprites, light-bounds wireframes, an `ORIGIN (0,0,0)` widget.
      **Not content.**
- [ ] **1.9** Exit code non-zero ⇒ **the gate did not pass**, whatever the image looks like.

---

## 2. The exposure rule

`CaptureViewport` renders **one instantaneous frame**. `r.DefaultFeature.AutoExposure=True`
(`Config/DefaultEngine.ini:261`) and neither `PostProcessVolume_0` overrides anything tonal, so a
single frame reflects **the eye's history, not the scene**.

This invalidated the "park sky is 86.7–89% pure black" and "factory ~95% black" figures —
`Research/CAPTURE_EXPOSURE_ARTIFACT.md` measured mean luminance **3–50 on ~140 shots** against
**120–153 on the gate shots**.

**The method:**

1. Hold the camera still. `SetCameraTransform`, then `GetCameraTransform` to read it back.
2. Take **6** captures, **0.7 s** apart.
3. Measure **Rec.601 luminance of every one** and print the whole ramp.
4. **Keep only the last.**
5. Settled ⇔ `|mean[n-1] − mean[n-2]| ≤ 2.0`.
6. `mean ≤ 8.0` while settled ⇒ **`NEAR-BLACK-CHECK-FRAME`**, which **FAILS** the run.

**Rule 6 exists because a black frame is not evidence of a dark object.** Look-at yaw was computed
backwards once (`yaw = atan2(dx, dy)`; UE is `yaw = atan2(dy, dx)`) and **six frames were read as
"he is too dark" when he was not in shot at all** — mean luminance 3.5–4.0
(`docs/topic/tooling-contracts.md` §5). The generalised rule from that session: *an odd capture is
a camera bug until proven otherwise, and a brightness reading is meaningless until exposure has
settled.*

**Cross-check that the decoder agrees with prior work.** The harness's own PNG decoder was run
against the three `gate_tower_*.png` files already on disk:

| File | Size | mean | p05 | p95 |
|---|---|---|---|---|
| `gate_tower_01_wide_interior.png` | 1526×548 | **141.58** | 47.24 | 195.69 |
| `gate_tower_02_catwalk_close.png` | 1526×548 | **149.21** | 55.33 | 239.49 |
| `gate_tower_03_void_check.png` | 1526×548 | **138.51** | 38.37 | 212.60 |

These land in the **120–153** band `CAPTURE_EXPOSURE_ARTIFACT.md` reports for gate shots, from an
independent decoder. Same units, same weighting, same story.

---

## 3. The temporal-upscaler confound — **read this before any material verdict**

### 3.1 What the project actually runs

| Line | Value |
|---|---|
| `Config/DefaultEngine.ini:270` | `r.AntiAliasingMethod=4` → **AAM_TSR** |
| `Config/DefaultEngine.ini:391` | `r.AntiAliasingMethod=4` — **the same key, written twice** |
| `Config/DefaultEngine.ini:269` | `r.TemporalAA.Upsampling=True` |
| `Config/DefaultEngine.ini:485` | `r.NGX.DLSS.Enable=1` ← **the DLSS master switch** |
| `Config/DefaultEngine.ini:584-586` | `bEnableDLSSIn[Editor\|PlayInEditor]Viewports=True` |
| `Config/DefaultEngine.ini:274` | `r.ScreenPercentage.Default=100` |
| `Config/DefaultScalability.ini:662` | `r.TSR.History.ScreenPercentage=200` |

> ### ⚠ CORRECTION to a claim in circulation
> **`r.TSR.History.ScreenPercentage=200` is NOT in `DefaultEngine.ini`.** It is
> `Config/DefaultScalability.ini:662` inside the `[AntiAliasingQuality@3]` tier, so it applies only
> when that quality level is active. The **unconditional** lines are `:270` and `:485`. Anyone
> quoting "200" as a project-wide setting is quoting a scalability tier.
>
> Also: `DefaultEngine.ini:270` **and** `:391` are the same key. A manual edit that changes one and
> not the other leaves the second one winning.

### 3.2 The engine's own test — not a heuristic

`Runtime/Engine/Public/SceneUtils.h:44-54`:

```
AAM_None=0  AAM_FXAA=1  AAM_TemporalAA=2  AAM_MSAA=3  AAM_TSR=4  AAM_SMAA=5
```

`SceneUtils.h:56-60`:

```cpp
inline bool IsTemporalAccumulationBasedMethod(EAntiAliasingMethod AntiAliasingMethod)
{
    return AntiAliasingMethod == AAM_TemporalAA || AntiAliasingMethod == AAM_TSR;
}
```

> **A frame is a temporal reconstruction ⇔ `r.AntiAliasingMethod` is 2 or 4.**

### 3.3 Why this **gates** the material verdict

Every captured frame is a temporal reconstruction with **no history** — one frame into a filter
that expects many. Two lanes read the same frames and disagreed:

- one measured a **regular lattice** by autocorrelation and called it a checkerboard placeholder;
- a competing lane proved the **material graphs were clean**.

**Neither verdict is trustworthy until the cvar set is verified in force.** A lattice produced by a
history-less accumulating filter is indistinguishable, in a single frame, from a checkerboard
placeholder. This is a measurement confound, not a difference of opinion.

### 3.4 The neutral set

Applied for the duration of the capture, then **restored**:

| cvar | set to | why |
|---|---|---|
| `r.AntiAliasingMethod` | `1` | `AAM_FXAA` — first method `IsTemporalAccumulationBasedMethod()` rejects (`SceneUtils.h:47`, `:56-60`) |
| `r.TemporalAA.Upsampling` | `0` | stop the temporal upsampler claiming the frame |
| `r.NGX.DLSS.Enable` | `0` | DLSS-SR is a neural temporal reconstruction |
| `r.TSR.History.ScreenPercentage` | `100` | 1:1 instead of the 2x the top quality tier asks for |
| `r.ScreenPercentage.Default` | `100` | no render-scale resample in front of the material |

### 3.5 ⛔ The LIMIT, and it is not silent

`r.AntiAliasingMethod` and `r.ScreenPercentage` are **project settings**, so a console set can be
**rejected for priority and return no error**. `Config/DefaultEngine.ini:150-162` records exactly
this shape for a sibling cvar (`'SetByGameSetting'`).

Therefore:

- **every set is followed by a read-back**;
- **a refused set is a FAILURE, not a warning** — the run exits non-zero;
- the harness prints the exact ini line to edit and **refuses to call the capture trustworthy**;
- **it will not emit a temporal frame and call it art.**

**There is no MCP fallback.** `EditorToolset.EditorAppToolset` exposes `SearchCVars` — **read
only** — and has **no console-exec tool**; its 22 tools are `CaptureViewport`, `StartPIE`,
`SetCameraTransform`, `SearchCVars` and similar. If the in-editor console path is also unavailable,
the operator must edit `Config/DefaultEngine.ini:270`, `:391`, `:485`, `:269` by hand and restart.

`--keep-temporal` exists to capture the confound *on purpose*; the run then says so and every
material verdict read from it is provisional.

---

## 4. Per-actor vs per-material — the discriminator

**The fact:** the checkerboard appears on **some actors and not others, in the same level, at the
same instant**. So whatever the cause is, it is **not** a whole-material-graph problem.

**The test, once the confound is neutralised:**

| Observation in `material_census` | Fault class | Where to look |
|---|---|---|
| **One actor** differs from its neighbours | **PER-ACTOR** | an unassigned slot, a level `OverrideMaterials` entry, a stale component reference |
| **Every actor** is wrong the same way | **PER-MATERIAL** | the material graph itself |
| Material paths are all valid but surfaces still read as placeholder | neither | the **shader** — compiled without its textures, or wrong LOD/material group |

### 4.1 The path that answers it — and why MCP could not

`ObjectTools.get_properties` returns **`null` for every object-REFERENCE value** through this MCP
bridge. Measured on `StaticMeshActor_0/2/11/17`: `StaticMesh`, `overrideMaterials`,
`overlayMaterial` and 7 others all `null`, while non-object values like
`overlayMaterialMaxDrawDistance` resolved normally. `list_properties` enumerates 162 keys per
component and the read-back is still empty
(`Research/eyes_tower_home_2026-09-29.md:161-171`).

**That is a defect of the MCP serialisation layer, not of the engine.** From inside the editor
`unreal` serialises the same references without loss:

```
actor → get_components_by_class(unreal.StaticMeshComponent)
      → comp.get_editor_property("static_mesh")     PyWrapperObject.cpp:1132
      → comp.get_material(i)                        MeshComponent.h:119
      → obj.get_path_name()                         PyWrapperObject.cpp:1128
```

`MeshComponent.h:118` gives `GetNumMaterials()`. **The harness does the census this way and labels
it as such in every sidecar.**

There is *also* a typed MCP route that was never used: **`StaticMeshTools.get_material_slots`**
takes a `mesh` and returns the slots as its declared output, and `StaticMeshTools.get_material`
takes `(mesh, slot_name)`. The gap was the `actor → component → mesh` hop, which no toolset
exposes. Recorded so the next lane does not spend a wave rediscovering it.

> **Honest scope note:** the census is **every static-mesh actor in the level**, not a per-frame
> frustum test. A cull would be faster but would silently drop rows, and a missing row reads
> exactly like "this actor has no material" — the wrong conclusion the census exists to prevent.
> The rosters are small (55 actors in `L_TowerNight`, 50 in `L_HomeDawn`).

---

## 5. MCP traps — full list, handled or declared

| # | Trap | Symptom | Handled how |
|---|---|---|---|
| **A** | `CaptureViewport` needs **all six** `annotations` keys | `Function "CaptureViewport", input param "annotations" needs a default value`; **the frame returned is not the frame asked for** | `ANNOTATIONS` sends all six on **every** call: `gridSpacing`, `gridExtent`, `gridHeight`, `maxLabelDistance`, `classFilter`, `maxLabels`, values chosen to draw nothing |
| **B** | `classFilter` is a **UClass refPath**, not an actor | `… is not valid Class for property 'ClassFilter'` | `{"refPath": "/Script/Engine.StaticMeshActor"}` |
| **C** | `returnValue.image` is a **DICT**; the payload is `returnValue.image.data` | `len()` on it is **2**, identical to an empty capture | `_image_bytes()` asserts `isinstance(data, str)`, reports length **in characters**, and names the `.data` path in the error. **Never returns the payload** |
| **D** | `returnValue` arrives as an object **or** a JSON string, depending on transport | `shot.ps1:19-21`: *"returnValue is ALREADY an object here — re-parsing stringifies it as `@{...}` and throws"* | `_parse_return()` accepts both. **Verified against both shapes** |
| **E** | The endpoint answers `text/event-stream` | JSON is on a `data:` line | `_sse_json()` |
| **F** | Loopback must **not** go through a proxy | connection refused / hangs | `ProxyHandler({})`, matching `-NoProxy` in `_staging/unreal_mcp_lib.ps1` |
| **G** | Base64 must never enter an agent context | 1.4 MB of payload in every context | decoded to bytes, measured, written as `.png`, dropped. Never in `RESULT`, never in `say()`, never in the ledger. `_scrub()` truncates any oversized diagnostic as a second line of defence |
| **H** | `set_actor_transform` treats **omitted fields as IDENTITY** | a scale-only call **silently zeroed 27 factory actors**; returned success | **never called.** `SetCameraTransform` + `GetCameraTransform` read-back instead |
| **I** | `ObjectTools.get_properties` nulls object references | "the property is unset", which is a *different* and equally wrong conclusion | census moved to `unreal` — §4.1 |
| **J** | Look-at yaw computed backwards | six frames read as "he is too dark"; he was **not in shot** | explicit `SetCameraTransform` + `GetCameraTransform` read-back; `>1 cm` delta is a **failure** |

### 5.1 Not handled, and why — the honest list

- **`SearchCVars` is read-only and there is no MCP console exec.** Not worked around. If the
  in-editor console path is also unavailable the run **fails and names the ini lines**. It does not
  degrade quietly.
- **`ObjectTools.get_properties` is not fixed.** It is bypassed, not repaired.
- **Park and Factory have no shot table.** The harness **refuses to invent camera coordinates** and
  fails immediately on those levels. A fabricated pose produces a confident verdict about a frame
  nobody asked for.
- **The material census is level-wide, not per-frame.** See §4.1.
- **Gizmo contamination is not removed**, only documented in the sidecar.

---

## 6. Sidecar fields — what a verdict is read from

Written next to each PNG as `gate_<level>_<NN>_<slug>.txt`.

```
shot / gate_id / order (n of m) / level / level_package / engine_version / captured_utc
png (+ w, h, bytes)

camera_location_cm, camera_rotation_deg, camera_fov,
camera_readback_ok, camera_readback_delta, camera_readback_err, shot_note

settle_frames, mean_lum_series, exposure_settled, settle_delta,
lum_mean, lum_min, lum_max, lum_p05, lum_p95, frac_clipped,
frame_verdict, frame_verdict_reason

temporal_active, temporal_reason, temporal_neutralised, per-cvar before/want/after/OK

cvars_in_force            (every cvar read, with the value actually seen)

actor_roster (whole level) + material_census (per-actor, resolved via unreal)
mcp_contracts_applied
warnings / failures
what this file does NOT settle
```

`frame_verdict` ∈ `OK` · `OK-BUT-DRIFTING` · `EXPOSURE-NOT-SETTLED` · `NEAR-BLACK-CHECK-FRAME`.

---

## 7. Shot naming — a name is a contract

`gate_<level>_<NN>_<slug>.png`, e.g. `gate_towernight_01_wide_interior.png`.

**The same name must always mean the same camera pose**, so successive gates are comparable
frame-for-frame. Do not renumber or re-slug an existing name.

`gate_id` = `towernight_20260929_r<N>`, with `N` read from the `gate_id :` line of the sidecars
already on disk — not from a counter in the script — so two lanes on the same day cannot collide.

`L_TowerNight` and `L_HomeDawn` poses are transcribed from `Saved/shots/capture_tower.py:3-8` and
`Saved/shots/capture_home.py:3-8`, so they reproduce those frames exactly. `capture_home.py:11`
reads `LEVEL = "L_TowerNight"` — a copy-paste error in that file, which is exactly what a named
shot table prevents.

**`L_ParkNight` and `L_FactoryNight` are `PENDING`.** No transcribed table exists. Fill the
coordinates in `LEVELS`, cite their source, drop the `PENDING` key.

---

## 8. The `MODE` constant — why it is not a flag

`-ExecutePythonScript=` forwards **neither argv nor the environment** into the script. A trailing
`--real` and a `GN_EYES_MODE=REAL` env var both **silently do nothing**, so the script would run its
dry path inside the editor and appear to do nothing at all.
`ingest_level_materials.py` learned that the hard way;
`setup_cloak_cloth.py:28-32` and `author_audio_zones.py:29-34` record it.

`--dry-run/--real/--level/--keep-temporal/--allow-unsettled/--prove-fail` are accepted, but they
only reach the script from a **standalone** interpreter, where argv is real.

`argparse.parse_known_args` — **not** `parse_args`: under `-ExecutePythonScript=` this process's
`sys.argv` is Unreal's own command line.

---

## 9. Verification evidence, 2026-09-29

`E:\GNight\.tools\mp-venv\Scripts\python.exe`:

| Check | Command | Result |
|---|---|---|
| Compile | `-m py_compile _staging/build/capture_eyes_gate.py` | **exit 0** |
| Dry run | `capture_eyes_gate.py` | **exit 0** |
| **Writes nothing** | file counts before/after | `Saved\shots` **540 → 540**, `_staging\build` **73 → 73** |
| **Imports no `unreal`** | hostile `unreal.py` on `PYTHONPATH` that raises `ImportError`; dry run still exits 0, poison text never appears | **exit 0, poison not hit** |
| **Fail path** | `--prove-fail` — forces the last named shot to fail, through the **same** `fail()` recorder and the **same** `1 if FAILS else 0` predicate `main()` uses | **exit 1** |
| Alternate level | `--level L_HomeDawn` | **exit 0** |
| PNG decoder | run against the 3 real `gate_tower_*.png` on disk | mean **141.58 / 149.21 / 138.51** — lands in the documented 120–153 gate band |
| Trap C detector | 5 malformed payload shapes | each named correctly (dict-vs-str, int, 0 bytes, undecodable, not-a-PNG) |
| Trap D unwrap | object form and string form | both resolve to `{'image': {'data': …}}` |
| Temporal predicate | 0,1,2,3,4,5,`None`,`'garbage'` | `True` for **2, 4**, `None`, unparseable; `False` for 0,1,3,5 — matches `SceneUtils.h:56-60` |
| Sidecar writer | rendered to TEMP | **4095 bytes / 74 lines**, all sections present |

---

## 10. ⛔ `UNVERIFIED` — what is *not* proven

**The harness has never run against a live editor.** Everything above is static verification.

**Specifically unproven:**

- the MCP handshake, SSE unwrap and `CaptureViewport` call shape **as this script issues them**;
- that `unreal.SystemLibrary.execute_console_command` accepts the cvar sets **and that the
  read-back confirms them** — §3.5 is the whole risk, and it is unresolved until a real run;
- that the neutral cvars actually produce a history-free frame;
- `load_level`, `get_all_level_actors`, and the `unreal` material census against live actors;
- that `luminance_stats` handles every colour type the editor's capture actually emits (it handles
  PNG colour types 0/2/3/4/6 at 8-bit and **refuses** 16-bit rather than misreading it);
- timing: 6 captures × 0.7 s plus ~1 s per capture per shot is a real cost, unmeasured.

**To close it:** a green build, **one** editor lane, `MODE = "REAL"`, and the command in §1.4.
Check the exit code, then read the sidecars.

**A cvar that refused the neutral set will fail the run — that is the design working, not a bug.**
Fix the cited ini lines, restart, re-run.

---

## 11. Engine symbols — every `unreal.*` used, with `file:line`

All read out of `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source` on 2026-09-29. **Nothing assumed** —
`unreal.TextureSourceColorSpace`, `MovieSceneCinematicCameraTrack` and `AReverbZone` were all
proven absent in 5.8.3 this session, so every symbol is `probe()`d and a missing one is a report
line, not a traceback.

| Symbol | `file:line` |
|---|---|
| `unreal.log` | `Plugins/Experimental/PythonScriptPlugin/Source/PythonScriptPlugin/Private/PyCore.cpp:2066` |
| `unreal.log_warning` | `PyCore.cpp:2067` |
| `unreal.log_error` | `PyCore.cpp:2068` |
| `unreal.get_editor_subsystem` | `PythonScriptPlugin/Private/PyUtil.cpp:805-808` |
| `unreal.SystemLibrary` (the class) | `Runtime/Engine/Classes/Kismet/KismetSystemLibrary.h:101-102` — `UCLASS(meta=(ScriptName="SystemLibrary"))` |
| `unreal.SystemLibrary.execute_console_command` | `KismetSystemLibrary.h:604` |
| `unreal.SystemLibrary.get_console_variable_string_value` | `KismetSystemLibrary.h:613` |
| `unreal.SystemLibrary.get_console_variable_float_value` | `KismetSystemLibrary.h:622` |
| `unreal.SystemLibrary.get_console_variable_int_value` | `KismetSystemLibrary.h:631` |
| `unreal.SystemLibrary.get_console_variable_bool_value` | `KismetSystemLibrary.h:640` |
| `unreal.SystemLibrary.get_engine_version` | `KismetSystemLibrary.h:215` |
| `unreal.EditorActorSubsystem` / `.get_all_level_actors` | `Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h:48` / `:166` |
| `unreal.UnrealEditorSubsystem` / `.get_editor_world` | `Editor/UnrealEd/Public/Subsystems/UnrealEditorSubsystem.h:16` / `:49` |
| `unreal.LevelEditorSubsystem` / `.load_level` | `Editor/LevelEditor/Public/LevelEditorSubsystem.h:37` / `:167` |
| `unreal.get_editor_property` | `PythonScriptPlugin/Private/PyWrapperObject.cpp:1132` (registration), `:811` (impl) |
| `obj.get_name` | `PyWrapperObject.cpp:1125` |
| `obj.get_path_name` | `PyWrapperObject.cpp:1128` |
| `component.get_num_materials` | `Runtime/Engine/Classes/Components/MeshComponent.h:118` |
| `component.get_material` | `MeshComponent.h:119` |
| `actor.get_actor_label` | `Runtime/Engine/Classes/GameFramework/Actor.h:2734` |
| `EAntiAliasingMethod` (the values) | `Runtime/Engine/Public/SceneUtils.h:44-54` |
| `IsTemporalAccumulationBasedMethod` | `SceneUtils.h:56-60` |

**Traps in that list, so nobody re-pays them:**

- `UKismetSystemLibrary` is python-named `unreal.SystemLibrary` by `ScriptName` (`KismetSystemLibrary.h:101`).
  `fix_navmesh.py:166-167` records it; `:168-170` records the **arity trap** —
  `execute_console_command(None, cmd, True)` fails with `Cannot nativize 'bool' as 'SpecificPlayer'`.
  The harness tries `(world, cmd, None)` then `(world, cmd)`.
- **`LevelEditorSubsystem.h` is at `Editor/LevelEditor/Public/`, not under
  `Editor/UnrealEd/Public/Subsystems/`.** Searching the wrong directory finds nothing and reads as
  "the subsystem does not exist". `fix_navmesh.py:179` records the same wrong-directory miss for
  `EditorLoadingAndSavingUtils.h`.

**Project-plugin cvars** (not engine — they are registered by the project's own DLSS plugin, so a
missing one is a plugin-load problem, not an engine one):
`E:\GNight\Plugins\DLSS\Source\DLSS\Private\DLSSUpscaler.cpp:41` (`r.NGX.DLSS.Enable`),
`:49` (`r.NGX.DLSS.Preset`), `:1259` (`r.TemporalAA.Upscaler`).

---

## 12. Related

`Research/CAPTURE_EXPOSURE_ARTIFACT.md` · `docs/topic/tooling-contracts.md` §1–5 ·
`docs/topic/levels-and-art.md` · `Research/eyes_tower_home_2026-09-29.md` (the per-actor
`get_properties` null) · `AGENTS.md` §2.3, §2.6 · `BUILD_REPORT.md` §0.13.4
