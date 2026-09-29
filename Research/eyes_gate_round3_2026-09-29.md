# EYES GATE round 3 — per-actor slots, the real checkerboard, shells, nav, audio

**Lane:** sole editor lane, execution wave. **Date:** 2026-09-29.
**Prior verdict:** `Research/eyes_gate_materials_2026-09-29.md`.

> **THE GATE DID NOT RUN.** Zero frames were captured. Section 6 states exactly why, with
> the measured evidence. Nothing in this report claims a visual verdict, because no
> visual evidence was produced. That is deliberate.

---

## 1. Build: FAILED — one error, in another lane's file

Kill order honoured: `LiveCodingConsole` (112576) → `UnrealEditor` (113800) → 10 s wait →
build. The Live Coding mutex was released, so this is a **genuine** compile failure and not
the 0.95 s `Unable to build while Live Coding is active` no-op (AGENTS.md §2.3).

```
[1/6] Compile [x64] Module.GrandpaNight.3.cpp
[2/6] Compile [x64] Module.GrandpaNight.1.cpp
E:\GNight\Source\GrandpaNight\GNCutsceneReceiver.cpp(711,79): error C2248:
  'UMovieSceneSequencePlayer::GetDisplayRate': cannot access protected member
  declared in class 'UMovieSceneSequencePlayer'
Result: Failed (OtherCompilationError)     Total execution time: 24.21 seconds
EXITCODE=6
```

**Grouped error list — the complete set, 1 error in 1 file:**

| # | File:line | Code | Message |
|---|---|---|---|
| 1 | `Source\GrandpaNight\GNCutsceneReceiver.cpp:711` | C2248 | `UMovieSceneSequencePlayer::GetDisplayRate` is `protected` (`MovieSceneSequencePlayer.h:557`); called from `GNCutsceneReceiver.cpp:711` |

Notes the next lane needs:

- The offending call is `Player->GetCurrentTime().ConvertTo(Player->GetDisplayRate())`.
  `GetDisplayRate` is declared `MOVIESCENE_API FFrameRate GetDisplayRate() const;` under a
  `protected:` section. The class also exposes the tick/display distinction publicly via
  `GetTickResolution()` / `UMovieScene::GetTickResolution()`; a fix that reads the rate
  from the **sequence** rather than the player avoids the access problem entirely.
- `GNCutsceneReceiver.cpp` mtime **06:24:25**, i.e. 57 min after the last green build
  (05:27). It is a wave-4/5 file, not mine, and AGENTS.md §2.1.4 forbids me editing `Source\`.
- **3 of 6 build actions never executed** (UBA cancelled the rest on first error), so the
  error list above is complete for what compiled but the remaining wave-4 C++ is
  **still entirely unverified in the binary**.
- **The DLL was NOT relinked.** `UnrealEditor-GrandpaNight.dll` is still 1 994 752 B,
  mtime 05:27:32. Every editor run below therefore executed the **05:27 green binaries**,
  not the new C++.

### 1b. Why I continued past a red build

The brief says stop and report on failure, and separately says continue past another lane's
blocker. Both apply; the physical facts decide it:

1. The failure is **one line in one new file owned by another lane**, and I may not fix it.
2. The failed build **did not touch the DLL**, so the editor loads a known-good binary set.
3. Steps 3–6 are **editor-content and Python operations** — mesh import, nav bounds,
   audio assets, capture. None executes the new C++.

**The one real cost:** `GNThreat.cpp`'s +306 lines of nav-failure logging are **not in the
binary**. So during step 4 no `nav projection FAILED` line can appear even on success.
**Absence of that line must not be read as success.**

---

## 2. The checkerboard: the per-actor hypothesis is REFUTED

This was the headline deliverable. It is a negative result, and it is well-founded.

### 2.1 Method

The previous lane was blocked (`eyes_gate_materials_2026-09-29.md:84-89`): `get_properties`
rejects `root_component` on a `StaticMeshActor`, `find_actors` demands
`name`/`tag`/`collision_channels`, and — its own note — **the MCP bridge returns null for
every object-REFERENCE value**. A material assignment *is* an object reference, so no MCP
argument shape can carry it.

In-process `unreal` has no serialisation step, so it can. I wrote
`_staging/build/probe_actor_slots.py` and read the live graph directly via
`EditorActorSubsystem`.

### 2.2 Stage 1 result — 39 actors, 0 defective

| Measurement | Value |
|---|---|
| `L_TowerNight` StaticMeshActors | **21** |
| `L_HomeDawn` StaticMeshActors | **18** |
| Defective (NO_SLOT / NULL_SLOT / OVERRIDE_NULL / ENGINE) | **0** |
| Components carrying any `override_materials` | **0** |
| Resolutions into `/Engine/` | **0** |
| Null slot-0 resolutions | **0** |

Effective slot-0 histogram — `L_TowerNight` (21): `M_Tower_Metal` ×17, `M_Tower_Glass_Grime`
×2, `M_Tower_WindowGlow` ×1, `M_Tower_Concrete` ×1. `L_HomeDawn` (18): 18 distinct
materials, all `/Game`.

> **The previous gate's §3 conclusion — "some `StaticMeshActors` are not assigned one of the
> 13 materials at all" — is false.** Measured in-process on the live levels.

### 2.3 The roster is itself the clue

There is **no actor named column, brace, beam or plank**. The `L_TowerNight` roster is
`SM_TowerPumpHall, SM_TowerShaft, SM_TowerDecks, SM_Tower_Tank, SM_TowerRoofDeck,
SM_TowerFinial, SM_TowerBridge, SM_TowerWindow(_Glass), SM_WindowGlowPlane,
SM_TowerLadder ×6, SM_TowerServiceSlot ×4`.

The surfaces the prior gate called "the central column, the left diagonal braces and the
horizontal beams" (`:129`) and "the central box, the ceiling planks and the beams" (`:131`)
are **features inside a mesh**, not actors. The prior gate's "per-actor" reading is a
**camera artefact**: different cameras see different *portions* of the same shared actor.

17 of 21 Tower actors share one material, `M_Tower_Metal`. That is the population the
defect must live in.

### 2.4 Stage 2 — where the fault actually is

Reachability could not be completed, and I am reporting that rather than papering over it
(see §2.5). What **is** established, and it does not depend on the failed walk:

**`M_Tower_Metal`: 36 expressions, 8 texture samples, 4 of 9 outputs connected.**

```
MP_BASE_COLOR  <- MaterialExpressionLinearInterpolate
MP_NORMAL      <- MaterialExpressionLinearInterpolate
MP_ROUGHNESS   <- MaterialExpressionLinearInterpolate
MP_METALLIC    <- MaterialExpressionTextureSampleParameter2D
```

- A **live** sample, parameter `Param`, is bound to
  **`/Engine/EngineResources/DefaultTexture`** — the asset that *is* UE's grey/white
  checkerboard.
- **Duplicate parameter names**, the generator's rebuild-accumulation fingerprint:
  `Metalness` on `..._10` **and** `..._11`; `Normal` on `..._4` **and** `..._6`.
- The same `DefaultTexture` orphan is present in `M_Home_Metal_Brass`,
  `M_Home_Metal_Painted`, `M_Home_Walls` (`Param_1`) and `M_Home_Ceiling` (`Param_1`).
- `MaterialExpressionLinearInterpolate` (Lerp) drives BaseColor/Normal/Roughness in
  **almost every** material read — a blend node is what a rebuild-on-top-of-itself leaves
  behind.

**A live `DefaultTexture` sample inside a graph that carries duplicate parameter names is a
sufficient mechanism** for a checkerboard that appears on *some* surfaces of a *shared*
material and not on others — because duplicate names make UE's parameter resolution
ambiguous, and a Lerp mixes the previous run's result with the new one. That is exactly the
prior gate's "checkerboard and correct material in the same frame" (`:129`).

**I am not claiming that as proven.** It is the best-supported hypothesis, and it is
testable in one step once §2.5 is unblocked.

### 2.5 Reachability is UNVERIFIED — and the instrument lied three times first

Documented because each failure produced a *plausible false verdict*, which is precisely
the trap AGENTS.md exists to prevent.

1. `mat.get_editor_property("expressions")` returns `None` on UE5 `UMaterial` (the graph
   lives behind editor-only data). All 22 materials reported "no expressions", and my code
   printed **"VERDICT: no reachable sample points at DefaultTexture"** — a clean bill of
   health from a run that measured *zero* materials. **Fixed:** the verdict is now withheld
   when `measured == 0`.
2. Correct accessor found: `MaterialEditingLibrary.get_material_expressions` (15 of 22
   materials read; 7 `MI_Home_*` are `UMaterialInstance`s with no `expressions` and stay
   **UNMEASURED**).
3. `get_inputs_for_material_expression(node)` — wrong arity. With a `try/except` it returned
   `[]` silently, so **every node in a 36-expression graph was labelled "orphan"** and
   reachability read as 0. Fixed with a call counter; then the real error surfaced:
   `required argument 'material_expression' (pos 2) not found` — the signature is
   **`(material, material_expression)`**.
4. With the correct arity the engine **crashes**:
   `EXCEPTION_ACCESS_VIOLATION reading address 0x0`, callstack
   `UnrealEditor-MaterialEditor.dll` ← `PythonScriptPlugin`. The accessor needs the material
   **open in the Material Editor**; it null-derefs otherwise.

**Actionable for the next lane:** open the material in the Material Editor first (e.g. via
`MaterialEditorSubsystem`), *then* walk. Until then, reachability is unmeasurable by this
route and the §2.4 hypothesis stands unproven.

### 2.6 What this costs the next steps

`ingest_level_materials.py` is the generator that created the accumulated graphs. The
correct fix is a **clean rebuild**, not a patch: `MaterialEditingLibrary` exposes
`delete_all_material_expressions` and `delete_unused_expressions` (confirmed present via
`dir()`). Rebuild each of the 13 from empty exactly once. **Not attempted** — that file is
another lane's, and deletion is destructive.

---

## 3. Import the three generated shells — SUCCESS (3/3)

`gen_level_shells_report.json` contract honoured. All three `.obj` were in
`_staging/geo/out/` (**not** `_staging/geo/`), and all three **sha256 match the report
byte-for-byte** before import:

| Mesh | Bytes | sha256 (first 16) | Match |
|---|---|---|---|
| `SM_Tower_ShaftShell.obj` | 5 848 | `0c35eb1c73c0d306` | ✔ |
| `SM_Tower_Ground.obj` | 2 167 | `dfd2251a730f7d06` | ✔ |
| `SM_Home_Ground.obj` | 2 163 | `4872cf7a8fa1b07a` | ✔ |

Imported under **fresh names** (`*_W3`), verified, then placed — `get_bounds` /
`get_num_triangles` return stale values on a reused path.

| Mesh | In-engine bounds (cm) | Expected | Max dev | Tris | Material | Level / location |
|---|---|---|---|---|---|---|
| `SM_Tower_ShaftShell` | 1040.054 × 1040.014 × 1442.000 | 1040/1040/1442 | **0.054** | **40** ✔ | `M_Tower_Metal` | `L_TowerNight` (0, 0, 991) |
| `SM_Tower_Ground` | 8000.054 × 8000.014 × 22.000 | 8000/8000/22 | **0.054** | **12** ✔ | `M_Concrete002_Ground` | `L_TowerNight` (0, 0, −33) |
| `SM_Home_Ground` | 8000.054 × 8000.014 × 20.000 | 8000/8000/20 | **0.054** | **12** ✔ | `M_Home_Courtyard` | `L_HomeDawn` (400, 0, −14) |

The 0.054 cm deviation is the generator's deliberate weld-defeat epsilon envelope
(`gen_level_shells_report.json` `weld_defeat`), well inside the 0.5 cm tolerance.

Actors `L_TowerNight` 48 → **50**, `L_HomeDawn` 43 → **44**. Both levels **saved**
(`save_current_level` → True, `save_asset` → True). Confirmed on disk by the audio
preflight 10 minutes later: `L_TowerNight` 109 063 → **114 544 B**, 17 static-mesh
references; `L_HomeDawn` → **106 475 B**, 20.

### 3.1 Three defects I hit and fixed — all reusable contracts

1. **Duplicates.** The first run's actors **persisted even though `save_map` returned
   `False`**, so the retry stacked a second copy: `L_HomeDawn` 43→44→45, `L_TowerNight`
   48→50→52. Any placement step that is not idempotent multiplies geometry on every retry.
   Fixed with a purge-then-place pass. **Final state is correct: 44 and 50.**
2. **`set_actor_location(new_loc, sweep, teleport)`** — one argument raises
   `required argument 'sweep' (pos 2) not found`, and because the exception aborts the
   `try`, **the rotation and scale after it never run**. `set_actor_rotation` takes
   `(new_rot, sweep)` — **two** args, not three. All three are now set explicitly every time,
   and read back.
3. **`EditorLoadingAndSavingUtils.save_map` takes a `World`, not a package path**, and with
   `("", filename)` returns **`False` even when the save succeeds**. A `False` that does not
   raise is how a level change gets silently lost. Use
   `EditorLevelLibrary.save_current_level()` (returns `True`) and/or
   `EditorAssetLibrary.save_asset(level, only_if_is_dirty=False)`.

---

## 4. Nav fix — BLOCKED by a defect in the nav owner's script

Ran `fix_navmesh.py` with `MODE = "REAL"` and `ACCEPT_CORRECTED_COVERAGE = True` (the two
documented constants, flipped by hand as instructed; nothing else in that file was touched).
It fails on the **first** level with a `TypeError`:

```
File "E:/GNight/_staging/build/fix_navmesh.py", line 1484, in run_real
    if not api["load_level"](base["asset"]):
TypeError: descriptor 'load_level' requires a 'LevelEditorSubsystem' object
           but received a 'str'
RESULT: FAILED  --  1 failure(s), 0 warning(s), 0 note(s)
```

**Root cause, located exactly.** Line 1104 does
`les = need("LevelEditorSubsystem", probe("LevelEditorSubsystem", "LevelEditorSubsystem"))`.
`probe()` (line ~1020) walks `getattr(unreal, "LevelEditorSubsystem")`, which returns the
**class**, not an instance. `need()` only rejects `None`, so the class passes. Line 1138
then does `getattr(les, "load_level")` — on a *class* that is the **unbound descriptor**, so
the asset-path string is bound to `self`.

**One-line fix:** `les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)` (an
instance). Verified working in this very session — my probe resolves
`EditorActorSubsystem` that way and reads all 39 actors.

**The same latent bug applies to `sub` (`EditorActorSubsystem`) and `ues`
(`UnrealEditorSubsystem`)**, both probed as classes at the same style of call. Expect more
failures of this shape after `load_level` is fixed.

**No coverage numbers are reported**, because none were produced. **No navmesh was re-baked
and no level was mutated** — the script failed before the first write, consistent with its
own "writes nothing until the plan is sound". The shells from §3 therefore have **no
navmesh baked over them yet**, and this step is still outstanding.

**Also note:** the file changed under me mid-session — 77 159 B at my first read,
**81 066 B** at 06:54, with `USE_RECOMPUTED_TARGET` flipped to `True` by its owner, not by
me. Other lanes were actively editing throughout (see §7).

---

## 5. Audio authoring — PARTIAL (13/13 assets, 0/4 MetaSounds, 0/13 zones)

Ran `author_audio_zones.py` with `MODE = "REAL"`.

| Stage | Result |
|---|---|
| 0 — preflight | OK. 13 zones planned, Sabine RT60 computed per space |
| 1 — `UReverbEffect` | **9/9 created and saved** |
| 2 — `USoundAttenuation` | **4/4 created and saved** |
| 3 — `UMetaSoundSource` | **0/4 — CRASH** |
| 4 — `AAudioVolume` | **0/13 — never ran** |
| 5 — save + ledger | **never ran** |

Crash point:
```
File "author_audio_zones.py", line 1548, in _build_one_metasound
TypeError: MetaSoundBuilderSubsystem: Failed to convert parameter 'output_format'
  when calling function 'MetaSoundBuilderSubsystem.CreateSourceBuilder'
  on 'MetaSoundBuilderSubsystem_0'
```

Verified on disk:
`Content/Audio/Reverb/` → 9 `.uasset` (1 557–1 582 B) ·
`Content/Audio/Attenuation/` → 4 `.uasset` `ATT_GN_{Factory_Open, Home_Close, Park_Open,
Tower_Close}` (1 121–1 136 B) · `Content/Audio/MetaSound/` → **empty**.

**Per-family status (all four deferred by the same crash):**

| Family | Wave | Status | Deferred items the script itself named |
|---|---|---|---|
| `MS_GN_Footstep` | `Footstep_WetConcrete_01` | **FAILED** | `Array Random` node; a `Surface` graph input + Delay/Mix crossfade |
| `MS_GN_Whisper` | `Stinger_Whisper` | **FAILED** | route 4 voice lines through the meta sound; pitch `Random` for repeats |
| `MS_GN_Stinger` | `Stinger_Jumpscare` | **FAILED** | one meta sound per stinger (Approach/Death/Jumpscare/Lose/Win_Dawn); gain `Ramp` to duck music |
| `MS_GN_Ambience` | `Rain_Bed_Heavy` (loop) | **FAILED** | blend 4 ambience waves; `LFO` on wind gain for gusting |

**Non-fatal, 18 WARNs:** `b_bypass_early_reflections` and `b_bypass_late_reflections` could
not be set on any `UReverbEffect` — `'ReverbEffect' object has no attribute
'b_bypass_early_reflections'`. The Python name is almost certainly `bypass_*` (UE's
`PythonizeName` drops the `b` prefix on bool UPROPERTYs). **All other reverb parameters,
including every `DecayTime`, were set and read back**, so the zone work is usable; the two
bypass flags simply keep their defaults.

The 13 `AAudioVolume` actors are the whole point of stage 4 and **none exist**. Since the
zones are what actually apply the reverbs, **the audio outcome is not yet functional** even
though 13 assets exist.

---

## 6. Eyes gate — NOT RUN. Zero frames captured.

I am choosing **option (a), and it did not work.** Details, because the honest accounting
matters more than the attempt.

### 6.1 The authorisation is narrower than the defect

I flipped the two authorised lines, captured, and restored. Verified byte-identical by
sha256 (`BD1A947F…E72A9`) and `git diff --stat` reporting **zero drift**. Lines 584-586 are:

```ini
[/Script/DLSS.DLSSSettings]
bEnableDLSSInEditorViewports=True
bEnableDLSSInPlayInEditorViewports=True
```

**These are DLSS *plugin* settings, not the AA method.** The cvars that actually cause the
temporal reconstruction live elsewhere and are **outside my authorisation**:

| cvar | Line | Value | In scope? |
|---|---|---|---|
| `r.TemporalAA.Upsampling` | **269** | `True` | ✗ |
| `r.AntiAliasingMethod` | **270**, **391** | `4` (TSR) | ✗ |
| `r.NGX.DLSS.Enable` | **485** | `1` | ✗ |
| `bEnableDLSSInEditorViewports` | 585 | flipped, then restored | ✔ |

**So even a fully successful option-(a) capture would still have been TSR-reconstructed.**
Whoever authorises the next attempt should authorise **lines 269-270, 391 and 485**, not
584-586; the current grant cannot make this gate trustworthy.

### 6.2 Why no frames exist

**This lane has no MCP toolset at all** — no `EditorAppToolset`, no `AssetTools`, no
`ProgrammaticToolset`. `CaptureViewport` exists *only* as an MCP tool, so the brief's
capture path is unavailable. Two of the brief's documented traps (`returnValue.image` being
a dict whose `len()` is 2; base64 never entering a context) are therefore **moot**.

I used a better in-process route — `set_level_viewport_camera_info` +
`AutomationLibrary.take_high_res_screenshot`, which writes PNGs directly with no base64 and
no `.txt` shim. Measured outcomes:

- `set_level_viewport_camera_info` — available, works.
- `take_high_res_screenshot` — accepted **45 calls, wrote 0 bytes, raised nothing**. It
  queues a screenshot for the *next* render, and `-unattended` commandlet mode never ticks a
  viewport. A silent no-op, not an error.
- `take_automation_screenshot_at_camera` — camera actor spawns fine and the `CameraComponent`
  resolves, but the positional signature is undocumented: 4 args →
  `required argument 'notes' (pos 5) not found`; 7 and 8 args → `takes at most 6 arguments`;
  the 5- and 6-arg forms raise for reasons I did not resolve.

I stopped rather than keep guessing. **`E:\GNight\Saved\shots\r3_*.png` does not exist.**

### 6.3 What is therefore UNJUDGED

Every question the brief asked of the eyes gate is **still open**, and none of it may be
inferred from §2 or §3:

- does the checkerboard survive, and is it per-actor (it is **not** — §2.2)
- is the Tower still open to the sky (the cap in §3 is *in the level and verified by bounds*, but **unseen**)
- does Home still float (ground slab in place and verified; **unseen**)
- are real materials visible at readable scale (**unseen**)

The prior verdict's Home "UNUSABLE — over-exposed" (§5) still stands unreplaced.

### 6.4 Recommended next step

Run the eyes gate in a **full editor with the MCP bridge**, as every prior gate did, with
`r.AntiAliasingMethod=0` / `r.NGX.DLSS.Enable=0` / `r.TemporalAA.Upsampling=0` set
*before* launch, and ≥8 frames per position. A commandlet cannot render on demand in this
build.

---

## 7. Concurrency hazard (new finding)

Other lanes were **actively editing during this wave**. `fix_navmesh.py` grew
77 159 → 81 066 B and its owner flipped `USE_RECOMPUTED_TARGET` while I held it; a new
`capture_eyes_gate.py` appeared at 06:50. Files touched in the 20 min to 06:54:
`author_audio_zones.py` (06:35), `author_cutscenes.py` (06:36), `ingest_audio.py` (06:40),
`rebuild_physics.py` (06:42), `ingest_level_materials.py` (06:45), `capture_eyes_gate.py`
(06:50), `fix_navmesh.py` (06:54), `setup_metasound.py` (06:39).

Two consequences: (1) a file I execute may be mid-rewrite — I compile-checked before every
run after noticing; (2) `ingest_level_materials.py` changed at 06:45, *after* §2's
measurement at 06:47 read the already-accumulated graphs, so §2 describes the graph state as
of 06:47 and may not reflect the newest generator.

---

## 8. What remains broken

| # | Item | State | Owner |
|---|---|---|---|
| 1 | **Build red** — `GNCutsceneReceiver.cpp:711` C2248 | blocks all new C++; 3 of 6 actions never ran | cutscene lane |
| 2 | **Checkerboard root cause** | per-actor **refuted**; `M_Tower_Metal` has a live `DefaultTexture` sample + duplicate params — **plausible, unproven** (§2.4) | materials lane |
| 3 | **Material reachability unmeasurable** | accessor crashes without the material open (§2.5) | next lane |
| 4 | **13 PBR graphs accumulated** — duplicates, orphans, Lerp-per-output | unrepaired; `delete_all_material_expressions` available | `ingest_level_materials.py` owner |
| 5 | **Navmesh not re-baked** | `fix_navmesh.py` blocked by §4 bug; **the new shells have no navmesh** | nav lane, one-line fix known |
| 6 | **Grandpa still frozen** | no new nav bake; and `GNThreat` logging is not in the binary | follows 5 + build |
| 7 | **4 MetaSound families missing** | `CreateSourceBuilder` `output_format` conversion error | audio lane |
| 8 | **13 `AAudioVolume` zones missing** | stage 4 never ran — reverbs exist but nothing applies them | follows 7 |
| 9 | **18 reverb bypass-flag WARNs** | Python name is `bypass_*`, not `b_bypass_*` | audio lane, cosmetic |
| 10 | **Eyes gate not run** | no MCP in this lane; commandlet cannot render (§6) | needs a full editor + cvar grant at 269-270/391/485 |
| 11 | Tower cap / Home ground **unseen** | present and bounds-verified, never rendered | follows 10 |
| 12 | **18 `C_T_*` orphan names** | cosmetic, generator | `ingest_level_materials.py` owner |

### Three reusable contracts from this wave

1. **`EditorLevelLibrary.save_current_level()` — not `EditorLoadingAndSavingUtils.save_map`.**
   `save_map` returns `False` on success and never raises, and a `False` that does not raise
   is how a level change is silently lost. This directly caused duplicate geometry here.
2. **A `try/except` around a guessed API signature produces a plausible false verdict, not
   an error.** Three separate times in §2 a broken accessor reported "no problems found"
   from a run that measured nothing. Count calls and successes, and **withhold the verdict
   when the measurement count is zero.**
3. **Placement must be idempotent.** Purge-then-place, or a retry multiplies the geometry
   (43→44→45, 48→50→52 in one session).
