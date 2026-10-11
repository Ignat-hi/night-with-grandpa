# Rotator-arg-order + scale-100 sweep — `L_ParkNight` and the whole Python ingest

**Lane:** read-only. **No build, no editor, no PIE, no edits to any existing file.**
**Date:** 2026-10-07 · **HEAD `a284cc8`** · **Engine source:** `C:\Users\Ignat\UE5.8\UE_5.8` (present)
**Writes:** this file only. `Content/GN_Character/BP_Threat.uasset` and `antag_eye_mask_4k.uasset` were not touched.

Every claim below is a `file:line` or a command output produced **in this session**, unless it is
explicitly tagged `UNVERIFIED` or `INHERITED`.

---

## AMENDMENT — `L_ParkNight.umap` MOVED TWICE WHILE THIS LANE WAS RUNNING

Measured at the end of this session:

```
18:43:09   L_ParkNight.umap  666 675 B   (W17 JOB 1b, the dead-trunk scale fix)
18:56:17   L_ParkNight.umap  670 178 B   (_staging\build\w17_job2_apply.py, written 18:55:29)
git hash-object : d1c0884442c0a73e005d33912b59c9cc2acdbb4d
git ls-tree HEAD: 747264fc391c3f9735498f5fbaf992aedc3b7d0b
UnrealEditor.exe PID 99804, started 18:59:03, running at the time of writing
```

⛔ **A second lane holds the editor and the level at the same time as this read-only lane.** That is
AGENTS.md §2.1 rule 4 (single-owner paths) and rule 5 (one editor lane per wave) broken in fact,
whatever the intent was.

**What this does and does not affect.**
* §1 (the `Rotator` contract), §2 (the code sweep) and §3a/3b (authored units from `.obj`) are
  **unaffected** — they are source and mesh measurements, not map state.
* §3c/§3d/§5 talk about the **map**, and the map they describe is **no longer on disk**. Every
  number in §5 is a faithful measurement of *two artefacts that existed*, but neither is the file
  that is there now. Re-run the §5d decisive read before quoting any "current" verdict.
* The §5 conflict is now **three**-way, not two-way: W17's own `w17_job2_apply.py` has been writing
  lamp actors into this map since 18:55, so even the "live read" arm of the conflict may describe a
  third state.

**Do not treat §5 as settled in either direction until one lane owns the editor and re-measures.**

---

## 0. Instrument, and its known-positive control

```
$ roots = Art, _staging, Saved, Source, E:\GNight ; exclude \.venv\ , site-packages , uvcache
$ project-owned .py files scanned                     = 1378
$ lines containing 'Rotator'  (case-insensitive)      = 126
$ CONSTRUCTION sites (case-sensitive 'Rotator' + '(') = 101
    keyword roll=/pitch=/yaw=   :  3   (2 real, 1 inside a comment)
    literal (0, 0, 0)           : 44
    zero-argument Rotator()     : 16
    splat Rotator(*...)         :  8
    positional with values      : 30   (26 real, 4 comments/docstrings)
```

**Control:** `_staging\build\art_pass_park_v2.py:1695`
(`rot = unreal.Rotator(entry["pitch"], entry["yaw"], entry["roll"])`) appears in the sweep output.
The instrument is therefore live; the zeros below are zeros and not silence.

**Closure of the 101:** `44 + 16 + 8 + 30 + 3 = 101` ✓.
Of the **96 executable** sites (101 − 5 non-constructions: a `class Rotator(object):` stub
definition and four comment/docstring lines): **27 BUGGED · 68 SAFE · 1 UNKNOWN.**

Per-root, counted separately so a zero is attributable:

| Root | `.py` files | `Rotator(` construction sites |
|---|---|---|
| `Art/**` | 15 | **0** (ran the identical instrument; the control file outside this root still fired) |
| `_staging/**` | 467 | 95 |
| `Saved/**` | 47 | 6 |
| `Source/**` | **0 files exist** (84 files total, none `.py`) | n/a |
| repo root | 2 (`verify_loop.py`, `emissive_headroom_gate_v43.py`) | 0 |

A wider pass that does *not* exclude vendored trees reports **96 614** `.py` files and **150**
`Rotator`-bearing lines; the extra **6** lines are `Qwen3RotatoryEmbedding` /
`Qwen3OmniMoeCode2WavRotatoryEmbedding` inside `.venv` / `uvcache` / `site-packages` and are not
ours.

---

## 1. The contract, re-derived from engine source (not inherited)

`unreal.Rotator` is not a hand-written binding. It is `FRotator` as a `USTRUCT` with a
**native make function**, and the make function's parameter order *is* the Python positional order.

**Step 1 — the struct names a make function.**

`Engine\Source\Runtime\CoreUObject\Public\UObject\NoExportTypes.h:831`
```cpp
USTRUCT(immutable, noexport, BlueprintType, ..., IsCoreType,
        meta=(HasNativeMake = "/Script/Engine.KismetMathLibrary.MakeRotator",
              HasNativeBreak = "/Script/Engine.KismetMathLibrary.BreakRotator"))
struct FRotator { FLargeWorldCoordinatesReal Pitch; ... Yaw; ... Roll; };
```
⚠ The **UPROPERTY declaration order is `Pitch, Yaw, Roll`** (`:836/:840/:844`). That is the *generic*
property order and it is **not** what Python uses, because the native make function overrides it.

**Step 2 — the binding prefers the make function.**

`Engine\Plugins\Experimental\PythonScriptPlugin\Source\PythonScriptPlugin\Private\PyWrapperStruct.cpp:359-363`
```cpp
// If this struct has a custom make function, use that rather than the generic version
if (StructMetaData->MakeFunc.Func) { return CallMakeFunction_Impl(InSelf, InArgs, InKwds, StructMetaData->MakeFunc); }
```
and `CallMakeFunction_Impl` parses against **`InFuncDef.InputParams`** (`:462-465`), not `InitParams`.

**Step 3 — the make function's parameter order.**

`Engine\Source\Runtime\Engine\Classes\Kismet\KismetMathLibrary.h:2251-2256`
```cpp
/** Makes a rotator {Roll, Pitch, Yaw} from rotation values supplied in degrees */
UFUNCTION(BlueprintPure, Category="Math|Rotator", meta=(..., NativeMakeFunc))
static UE_INL_API FRotator MakeRotator(
    UPARAM(DisplayName="X (Roll)") float Roll,
    UPARAM(DisplayName="Y (Pitch)") float Pitch,
    UPARAM(DisplayName="Z (Yaw)") float Yaw);
```
`Engine\Source\Runtime\Engine\Classes\Kismet\KismetMathLibrary.inl:2812-2815`
```cpp
FRotator UKismetMathLibrary::MakeRotator(float Roll, float Pitch, float Yaw)
{ return FRotator(Pitch, Yaw, Roll); }
```
(the inner call is the C++ `TRotator(T InPitch, T InYaw, T InRoll)` — `Rotator.h:101` — i.e. it
re-packs; the *Python* order is the outer signature.)

**Step 4 — parameter names become the Python keyword names.**

`PyGenUtil.cpp:997-1002` inside `ExtractFunctionParams`:
```cpp
const FString ParamName = InParam->GetName();
FString PythonParamName = PythonizePropertyName(ParamName, EPythonizeNameCase::Lower);
GeneratedWrappedMethodParam.ParamName = TCHARToUTF8Buffer(*PythonParamName);
```
and `PyGenUtil.cpp:1044-1050` iterates `TFieldIterator<const FProperty> ParamIt(InFunc)` in
declaration order → `Roll, Pitch, Yaw` → **`roll`, `pitch`, `yaw`**.

### Verdict

| | value |
|---|---|
| Positional order | **`(roll, pitch, yaw)`** |
| Accepted keyword names | **`roll=`, `pitch=`, `yaw=`** |

**Keywords are accepted.** `PyGenUtil.cpp:1071-1125` (`ParseMethodParameters`) resolves keywords by
`PyDict_GetItemString(InKwds, ParamDef.ParamName…)` and rejects unknown keys with a diagnostic. So
every positional site is unnecessary.

**Two independent in-repo confirmations that the keyword form is accepted and correct:**
* `_staging\build\w16_cs03_sweep.py:583` — `unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw)`
* `_staging\build\cleanup_orphan_audio_volumes.py:1291` — `U.Rotator(roll=0.0, pitch=0.0, yaw=0.0)`

> ⛔ **`geo\gn_levelgen_contract.py:119` is the counter-example that makes this a trap, not trivia.**
> `# R(roll, pitch, yaw) = unreal.Rotator(roll, pitch, -yaw).` — that comment is **correct**, and it
> is why `build_home_umap.py:252-253` and `build_tower_umap.py:163-165` are *safe*. The two families
> of level builders got it right; the four park/factory/tower art passes did not.

**Corrected call shape for every BUGGED site below:**
```python
unreal.Rotator(roll=<roll>, pitch=<pitch>, yaw=<yaw>)
```

---

## 2. CLASS A — every `Rotator` construction site

### 2a. BUGGED — positional, with a yaw/pitch value in the wrong slot

| # | `file:line` | Line | Value in slot 1 | Verdict | Damage in `L_ParkNight`? |
|---|---|---|---|---|---|
| A1 | `_staging/build/art_pass_park_v2.py:1695` | `rot = unreal.Rotator(entry["pitch"], entry["yaw"], entry["roll"])` | intended **pitch** | **BUGGED** — yaw lands on **pitch** | **EXERCISED — CONTESTED.** See §5. |
| A2 | `_staging/build/art_pass_park.py:1506-1507` | `rot = unreal.Rotator(entry.get("pitch", 0.0), entry.get("yaw", 0.0), entry.get("roll", 0.0))` | intended **pitch** | **BUGGED** — same shape | **EXERCISED — CONFIRMED.** Pitch 37 / 74 / 69 live on `AAA_DeadTrunk_02/03/04`. |
| A3 | `_staging/build/art_pass_park.py:999` | `unreal.Rotator(-60.0 - pitch, yaw, 0.0)` | intended **pitch** | **BUGGED** — pitch→roll, yaw→pitch | capture-only (`set_level_viewport_camera_info`). Every `parkaaa_*` PNG in this pass is framed wrong. No shipped geometry. |
| A4 | `_staging/build/art_pass_tower_v2.py:1353` | `unreal.Rotator(*r["rot"])` | table documented **`(pitch, yaw, roll)`** at `:526-528` | **BUGGED** — `rot=(90,0,0)` becomes roll=90 | `L_TowerNight`, 19 of 30 `PLACEMENTS` rows non-zero. **Not exercised by this lane** — no tower census with rotation on disk. |
| A5 | `_staging/build/art_pass_tower.py:990` and `:1023` | `unreal.Rotator(*r["rot"])` | same documented order | **BUGGED** | `L_TowerNight`, 13 of 19 rows non-zero. Not exercised here. |
| A6 | `_staging/build/art_pass_factory.py:1499` | `..., (-62.0, 18.0, 0.0), 1.0)` | intended **pitch −62** | **BUGGED** — becomes roll −62, pitch 18, yaw 0 | `L_FactoryNight` SpotLights. Not exercised here. |
| A7 | `_staging/build/art_pass_factory_v2.py:1747` | `..., (-62.0, 18.0, 0.0), 1.0)` | intended **pitch −62** | **BUGGED** — identical | same |
| A8 | `_staging/build/probe_actor_slots.py:847` | `unreal.Rotator(pitch, yaw, 0.0)` | intended **pitch** | **BUGGED** | capture scaffold (`CameraActor`), destroyed after use |
| A9 | `_staging/build/verify_loop.py:1023` | `ctx_rot = unreal.Rotator(0.0, yaw, 0.0)` | **yaw** | **BUGGED** — yaw→pitch | pawn facing helper, PIE-only |
| A10 | `_staging/build/verify_loop.py:1914` | `camera_rotation=unreal.Rotator(-10.0, 20.0 * beat_index, 0.0)` | **yaw** | **BUGGED** | Sequencer camera beats |
| A11 | `_staging/build/w9_cloth_shot.py:50` | `unreal.Rotator(pitch, yaw, 0.0)` | intended **pitch** | **BUGGED** | cloth capture |
| A12 | `_staging/build/w9_cloth_shot.py:81` | `unreal.Rotator(-35, 200, 0)` | **yaw 200** | **BUGGED** — 200° becomes pitch, clamped/aliased | cloth capture key light |
| A13 | `_staging/w11_cam_vantage.py:92` | `unreal.Rotator(pi, y, 0.0)` | **yaw** | **BUGGED** | capture camera |
| A14 | `_staging/w6_home_fix.py:108` | `unreal.Rotator(rot0.pitch, rot0.yaw, rot0.roll)` | round-trips a **read** rotator | **BUGGED** — swaps on every write | `L_HomeDawn` |
| A15 | `_staging/build/ingest_gap_props.py:1245` | `say("    rot = unreal.Rotator(0.0, r['yaw'], 0.0)")` | **yaw** | **BUGGED — inside a `say()` string**, i.e. it *emits* broken code into a generated placement script | latent; whether the emitted script was ever run is **UNVERIFIED** |
| A16 | `_staging/build/render_gate_capture.py:652` and `:657` | `unreal.Rotator(-55.0, 35.0, 0.0)` | **yaw 35** | **BUGGED** ×2 | capture rig |
| A17 | `_staging/build/render_gate_diag.py:384` | `unreal.Rotator(-55.0, 45.0, 0.0)` | **yaw 45** | **BUGGED** | capture rig |
| A18 | `_staging/build/render_gate_final.py:475` | `unreal.Rotator(-58.0, 40.0, 0.0)` | **yaw 40** | **BUGGED** | capture rig |
| A19 | `_staging/homecol_shot.py:47` | `unreal.Rotator(pitch, 0.0, 0.0)` | intended **pitch** | **BUGGED** — pitch→roll | Home capture |
| A20 | `_staging/homecol_shot2.py:66` | `unreal.Rotator(pitch, 0.0, 0.0)` | intended **pitch** | **BUGGED** | Home capture |
| A21 | `Saved/shots/cap_probe2.py:79, :89, :94` | `unreal.Rotator(-4.0, 20.0, 0.0)` ×3 | **yaw 20** | **BUGGED** ×3 | scratch capture |
| A22 | `Saved/shots/probe_capture.py:93, :123` | `unreal.Rotator(-20.0, 45.0, 0.0)` ×2 | **yaw 45** | **BUGGED** ×2 | scratch capture |
| A23 | `Saved/shots/eyes_gate_retry2.py:105` | `unreal.Rotator(pitch, yaw, 0.0)` | intended **pitch** | **BUGGED** | scratch capture |
| A24 | `Saved/shots/eyes_gate_retry3.py:114` | `unreal.Rotator(pitch, yaw, 0.0)` | intended **pitch** | **BUGGED** | scratch capture |

**24 site-groups, 30 physical call lines.** Three further BUGGED sites are `Rotator(*r["rot"])`
and are listed in §2c so the closure stays exact: **27 BUGGED sites total.**

### 2b. SAFE — positional, but already in `(roll, pitch, yaw)` order

| `file:line` | Why it is safe |
|---|---|
| `build_home_umap.py:253` | `def R(roll, pitch, yaw): return unreal.Rotator(float(roll), float(pitch), float(-float(yaw)))` — matches the contract exactly; call sites at `:683` `R(0, -7.0, 180)`, `:752/:762/:800/:877/:914/:947/:956/:975` all `R(0,0,0)` |
| `build_tower_umap.py:165` | identical `R(roll, pitch, yaw)` helper |
| `art_pass_factory_v2.py:1397` and `:1402` | `unreal.Rotator(*rot)`; **every** producer writes yaw into the **third** slot — `:1476` `plans.append((slug, loc, (0.0, 0.0, yaw), tier))`, and `:1805` `(0.0, 0.0, 0.0)`. Safe *by convention*, and the convention is inconsistent with the tower table (§2c). |
| `art_pass_factory.py:1152` and `:1156` | same; producers `:1200-1320` all emit `(0.0, 0.0, <yaw>)` |
| `w16_cs03_sweep.py:583`, `cleanup_orphan_audio_volumes.py:1291` | keyword form `roll=/pitch=/yaw=` |

### 2c. `Rotator(*…)` — eight splat sites, classified by the tuple order at the producer

| `file:line` | Producer of the tuple | Verdict |
|---|---|---|
| `art_pass_tower_v2.py:1353` | `:533+` `PLACEMENTS`, documented at `:526-528` as *"rot is a UE Rotator (**pitch, yaw, roll**)"*. 30 rows, **19 non-zero** (e.g. `:536` `rot=(90, 0, 0)` = intended pitch 90 → lands on **roll**) | ⛔ **BUGGED** |
| `art_pass_tower.py:990` and `:1023` | same table shape, 19 rows, **13 non-zero** | ⛔ **BUGGED** |
| `art_pass_factory_v2.py:1397`, `:1402` | `:1476` `plans.append((slug, loc, (0.0, 0.0, yaw), tier))` and `:1805` `(0.0, 0.0, 0.0)` — yaw already in slot 3 | **SAFE by convention** |
| `art_pass_factory.py:1152`, `:1156` | `:1200-1320`, every tuple is `(0.0, 0.0, <yaw>)` | **SAFE by convention** |
| `w8_cloth_spawn.py:72` | `:93-95` `(-28.0, 38.0, 0.0)`, `:98-101` `(0.0, 0.0, 0.0)` | **UNKNOWN** — `-28 / 38` reads as (pitch, yaw), which would be BUGGED, but nothing names the slots |

> ⛔ The tower/factory pair is the sharpest latent item in this sweep: **identical expression
> `unreal.Rotator(*rot)`, opposite correctness, two opposite tuple conventions and nothing in
> either file saying which is which.**

### 2d. SAFE — identity / zero-argument (60 sites; order is irrelevant)

`unreal.Rotator(0, 0, 0)` or `unreal.Rotator()` — order is irrelevant:
`blender/apply_physics_table_ue.py:81` · `blender/physics_table_gen.py:432` (emitted string) ·
`add_cloth_bodies.py:194` · `build_home_umap.py:505, :522` · `build_tower_umap.py:416, :526, :541,
:547, :561, :568, :572` · `factory_verify.py:356, :359` · `fix_navmesh.py:2446` ·
`home_actors.py:157, :206` · `homecol_apply.py:375` · `homecol_close.py:200` ·
`homecol_final{,2,3,4}.py:318/330/330/363` · `homecol_fix.py:512` · `homecol_fix5.py:104, :301` ·
`homecol_probe3.py:201` · `homecol_truth.py:78` · `levelL_fix.py:278` · `levelL_home.py:166` ·
`levelL_place_and_save.py:274` · `probe_actor_slots.py:973, :976, :1203` ·
`rebuild_physics.py:584` · `verify_loop.py:2736` · `w16_cs03_sweep.py:607` · `w16_spawn_cams.py:9` ·
`w8_cloth_bind.py:161, :165` · `w8_cloth_spawn.py:49, :56` · `w9_cloth_shot.py:70, :75` ·
`Saved/shots/eyes_gate_retry2.py:364` · `eyes_gate_retry3.py:365` ·
no-arg `H.U.Rotator()` / `U.Rotator()` at `eyes_face_truth_f1.py:876`, `eyes_face_truth_g2.py:535/690/752`,
`eyes_flicker_gate_e4_pie.py:684`, `eyes_flicker_gate_e4.py:1384`, `eyes_flicker_gate_e5.py:1382`,
`eyes_rect_series_h1.py:337/367`, `face_azimuth_measure.py:361/743`, `face_yaw_capture.py:233/404`,
`face_yaw_pie_capture.py:416`.

### 2e. Non-construction lines that matched the sweep (5, not sites)

`physics_apply_ue_v2_control.py:247` defines a **local stand-in class** named `Rotator` and
`:296` binds `u.Rotator = Rotator` for the DRY path. Its `__init__(self, pitch=0.0, yaw=0.0,
roll=0.0)` **accepts any three values silently** — so a DRY run of that script can never detect
Class A. Flagging it because it is the one place in the repo where the bug would be *invisible*
rather than visible. The other four are a comment (`eyes_flicker_gate_e5.py:147`), a docstring
(`w17_job1_apply.py:5`), a contract comment (`gn_levelgen_contract.py:119`) and a code comment
(`w17_show_lamps.py:16`).

---

## 3. CLASS B — scale 100 applied to a centimetre-authored mesh

### 3a. Method, and the byte-scan caveat honoured

⛔ **No `.uasset` byte scan was used for any unit verdict.** A package NAME TABLE retains every name
ever referenced, so a string hit is an **upper bound** only. The two instruments used instead are
direct:

1. **`.obj` vertex extents, recomputed this session** — parse every `v ` line, min/max per axis.
   This is the authored geometry, not a name.
2. **Engine-reported import size** from the receipts that captured it, tagged by provenance.

### 3b. Authored units, measured

| Asset | Source file on disk | Local bbox (this session) | Authored units |
|---|---|---|---|
| `SM_Ground_Park_Geo` | `_staging/geo/SM_Ground_Park_Geo.obj` (4225 v) | **120.000 × 120.000 × 0.222** | **METRES** (120 m park) |
| `SM_ParkWall` | `_staging/geo/SM_ParkWall.obj` (1404 v) | **8.120 × 0.800 × 2.200** | **METRES** (8.1 m run) |
| `SM_Gazebo` | `_staging/geo/SM_Gazebo.obj` (6183 v) | **7.900 × 7.900 × 5.060** | **METRES** |
| `SM_Carousel` | `_staging/geo/SM_Carousel.obj` (18024 v) | **7.740 × 7.740 × 5.400** | **METRES** |
| `SM_ParkSpruce_Trunk` | `Saved/dl/park/SM_ParkSpruce_Trunk.obj` (72 v) | **0.399 × 0.409 × 9.003** | **METRES** |
| `SM_ParkSpruce_Canopy` | `Saved/dl/park/SM_ParkSpruce_Canopy.obj` (432 v) | **3.353 × 3.609 × 9.853** | **METRES** |
| `SM_ParkPine_Trunk` | `Saved/dl/park/SM_ParkPine_Trunk.obj` (72 v) | **0.494 × 0.507 × 7.507** | **METRES** |
| `SM_ParkPine_Canopy` | `Saved/dl/park/SM_ParkPine_Canopy.obj` (288 v) | **3.804 × 3.804 × 5.892** | **METRES** |
| `SM_ParkShrub` | `Saved/dl/park/SM_ParkShrub.obj` (126 v) | **1.017 × 1.089 × 1.280** | **METRES** |
| `PH_dead_tree_trunk` | `Saved/dl/park/dead_tree_trunk_1k.fbx` (7 165 036 B) | import size **[305.1, 27.8, 29.0] cm** — `art_pass_park.py:1412-1415`, echoed in `Saved/shots/fm_park_log.txt:92-95` "305 x 28 x 29 cm" | **CENTIMETRES** |
| `SM_Park_Lamp` (=`PH_street_lamp_01`) | `Saved/dl/park/street_lamp_01_1k.fbx` | import size **[70.4, 38.6, 387.1] cm** — `phaseB_dedup_coincident.py:19`, `INHERITED` | **CENTIMETRES** |
| `SM_Park_DeadLog` (= `dead_tree_trunk`) | same FBX, renamed | same 305.1 cm | **CENTIMETRES** |
| `SM_Park_DeadTrunk2` (= `dead_tree_trunk_02`) | `Saved/dl/park/dead_tree_trunk_02_1k.fbx` (6 606 028 B) | world AABB at identity rot = **1999.9 × 521.3 × 519.8 cm** (`w13_park_census.json` `AAA_Dead_02`) → local ≈ **2000 × 521 × 520 cm** | **CENTIMETRES**, and **long in X** |

For contrast, every generator-authored prop in `_staging/geo/out/*.obj` is unambiguously
centimetre (`SM_GapPoplar` 473.3 × 600.3 × 2080.4; `SM_ParkBench` 179.4 × 59.7 × 92.7;
`SM_Home_Floor` 1560 × 800 × 220.0), which is why the project rule (§2.2) puts them at scale 1.

### 3c. Actor scale actually set, and the contradiction list

Scale was read from **two** on-disk receipts, because the census carries no scale field (§4c):

* `_staging/build/art_pass_park_probe.json` `roster[]` — `scale` per actor, 62 actors, 2026-09-30.
* `_staging/build/art_pass_park_v2_result.txt:225-278` — the applied plan's target heights.

| Actor(s) | Mesh | Authored units | Scale set | World max span | Verdict |
|---|---|---|---|---|---|
| `AAA_DeadTrunk_01..04` (4) | `PH_dead_tree_trunk` | **CM** | **100 / 100 / 100** — `art_pass_park.py:848 DEAD_TRUNK_SCALE = 100.0`, `:801` | **30 510 cm** | ⛔ **CONTRADICTS.** Correct **1.2** |
| `AAA_Lamp_01..11` (11) | `SM_Park_Lamp` | **CM** | see §5 — contested between **1.8083** and **0.9043** | 187–711 cm across the 11 | ⛔ **unresolved**; see §5 |
| `SM_Ground_Park` (1) | `SM_Ground_Park_Geo` | **M** | 100 (`art_pass_park_probe.json` `StaticMeshActor_0` `100/100/100`) | 12 000 cm | ✅ correct — 120 m floor |
| `ParkWall_N0..S6` (17) | `SM_ParkWall` | **M** | 100 (`StaticMeshActor_2..7`, `:29..39`) | 812 cm | ✅ correct |
| `SM_Gazebo` (1) | `SM_Gazebo` | **M** | 100 (`StaticMeshActor_8`) | 790 cm | ✅ correct |
| `SM_Carousel` (1) | `SM_Carousel` | **M** | 100 (`StaticMeshActor_9`) | 774 cm | ✅ correct |
| `AAA_Spruce_*/Pine_*` (20) | `SM_ParkSpruce_*`, `SM_ParkPine_*` | **M** | `100.0 * (0.90 + 0.22*((n*37)%7)/6)` — `art_pass_park.py:766` | 840.8 / 1008.3 / 659.9 / 1103.6 cm | ✅ correct. Check: 9.003 m × 100 × 1.12 = **1008.3** ✓, 7.507 × 100 × 1.12 = **840.8** ✓ |
| `AAA_Shrub_*` (34) | `SM_ParkShrub` | **M** | 100 | 204.3 cm | ✅ correct. Check: 1.280 m × 100 = 128 cm + world-AABB rotation slack ✓ |
| `AAA_Dead_01,03,05,07` (4) | `SM_Park_DeadLog` | **CM** | **derived** = 380 / 305.1 = **1.2452** — `art_pass_park_v2.py:326-328` (`axis="x"`), `:1708` | 380.0 cm | ✅ correct |
| `AAA_Dead_02,04,06,08` (4) | `SM_Park_DeadTrunk2` | **CM** | **derived** on `axis="z"` = 520 / 519.8 = **1.0004** — `art_pass_park_v2.py:333-335` | **2062.6 cm** | ⚠ **see 3e** |
| `AAA_Canopy_*/Treeline_*/Specimen_*` etc. | `SM_ParkTree_Decid/Broad/Broad2`, `SM_ParkFir` | **CM** (FBX) | derived | 715.8 / 817.7 / 1429.9 / 1079.0 cm | scale 1 — not a §2.2 violation. Largest park tree reads ~14 m, **UNVERIFIED** against intent |
| `ParkBarrel_A..C` (3) | `SM_Barrel_01` | **CM** | 1/1/1 (`art_pass_park_probe.json`) | 88.0 cm | ✅ correct — an 88 cm drum |
| `ParkGate` (1) | `SM_large_iron_gate` | **CM** | 1/1/1 | 295.0 cm | ✅ correct |

**Cross-reference result — exactly one asset contradicts its authored units:**
`PH_dead_tree_trunk` at actor scale 100. Everything else in the census above 1000 cm on its
largest axis is either metre-authored at 100 (ground/walls/gazebo/carousel) or a legitimately
10–14 m tree.

Maximum world AABB span per mesh across all 289 census records, top of the list:

```
PH_dead_tree_trunk      n=4   max=30 510.1 cm   min=2 775.2 cm
SM_Ground_Park_Geo      n=1   max=12 000.0 cm   min=   22.2 cm
SM_Park_DeadTrunk2      n=4   max= 2 062.6 cm   min=  521.3 cm
SM_ParkTree_Decid       n=15  max= 1 429.9 cm   min=1 075.3 cm
SM_ParkSpruce_Canopy    n=7   max= 1 103.6 cm   min=  375.6 cm
SM_ParkFir              n=14  max= 1 079.0 cm   min=  568.8 cm
SM_ParkSpruce_Trunk     n=7   max= 1 008.3 cm   min=   44.7 cm
```

### 3d. The mechanism behind the one contradiction — the correction is **dead code**

`art_pass_park.py` computes the right scale and then never uses it:

* `:1420-1422` `EXPLICIT_SCALE = {"PH_dead_tree_trunk": 1.2}`
* `:1466-1470` `if dest_name in EXPLICIT_SCALE: rec["scale"] = EXPLICIT_SCALE[dest_name]`
* `:1471-1475` … `else: rec["scale"] = 100.0   # authored in metres`
* `:794-801` the **plan entry** hardcodes `"scale": DEAD_TRUNK_SCALE` (= 100.0, `:848`)
* `:1541-1543` `s = float(entry.get("scale", rec.get("scale", 100.0)))` — **`entry` wins**

So the plan's hardcoded 100.0 beats `EXPLICIT_SCALE`'s 1.2 on every trunk. The file's own
comment at `:1412-1415` says *"It is placed as a fallen log at scale ~1.2 (a ~3.7 m log) instead,
which is what the asset is."* The code does not do what the comment says.
`art_pass_park_v2.py:88-101` names this exact defect class ("THE DERIVED SCALE WAS COMPUTED,
PRINTED, AND THEN DISCARDED").

### 3e. A second, milder Class-B defect the census exposes

`art_pass_park_v2.py:333-339` declares `dead_tree_trunk_02` with `axis="z"` and the comment
*"ORIENTATION UNVERIFIED: v1 measured only dead_tree_trunk, not this one."* The census settles it
and the guess is wrong: `AAA_Dead_02` at identity rotation has world AABB **1999.9 × 521.3 × 519.8
cm**, so the asset is **~20 m long in X**, not a standing trunk. The derived scale
(520 / 519.8 ≈ 1.0004) is correct for the axis chosen, so the actor is not mis-scaled — but it is a
**20 m fallen log** labelled a standing dead trunk, and its footprint is 2 km across the census.

---

## 4. The park census correction — both sibling claims verified

### 4a. 292 unique actor records — **CONFIRMED**

```
$ j = w13_park_census.json
unique mesh names                                = 289  of 289
unique names in starts+targets+ground+meshes      = 292  of 309
```
Breakdown: `meshes` 289 (all names unique) + `starts` 2 + `targets` 1 = **292**.
`w13_park_census.json:267-273` writes only those four lists plus `walls/gates/fences`, so **292 is
the number of distinct actors with a record.**

### 4b. List-entry sums — the sibling's 333 is right, the brief's 334 is not

```
walls 17 + gates 1 + fences 6 + ground 17 + meshes 289 + starts 2 + targets 1 = 333
walls 17 + gates 1 + fences 6 + ground 17 + meshes 289                    = 330
```
**333** is the sum of every list including the two navigation lists; **330** excludes them. There is
no route to 334. `walls`, `gates`, `fences` and `ground` are all verified subsets of `meshes`
(every name in each is present in the `meshes` name set — checked, 0 misses).

### 4c. "No PointLights at all" — **half right, and the correction matters**

* `class_histogram.PointLight = 11` — the census **does** count them.
* **Zero** `PointLight` records exist in `starts`, `targets`, `walls`, `gates`, `fences`, `ground`
  or `meshes`. Checked by class, name and label: 0 hits in all seven lists.

Root cause is `w13_park_census.py:106-113`: any actor whose `StaticMeshComponent.static_mesh` is
`None` hits `continue` and is counted in the histogram but never recorded.

Arithmetic closes exactly:
```
class_histogram sum                 = 314   == actor_count = 314
recorded as records                 = 289 + 2 + 1      = 292
NOT recorded (counted, no record)   = 314 - 292        =  22
   PointLight 11, DirectionalLight 1, SkyAtmosphere 1, SkyLight 1,
   ExponentialHeightFog 1, NavMeshBoundsVolume 1, PostProcessVolume 1,
   RecastNavMesh 1, AudioVolume 3, BP_Threat_C 1
```

**Correct statement:** *the census records no `PointLight` actors, while its own histogram reports
11 of them; 22 of the level's 314 actors are counted but carry no per-actor record.*

### 4d. NEW GAP the sibling did not report — the census carries **no scale at all**

```
top-level keys matching 'scale'      : (none)
mesh records carrying a 'scale' key  : 0 of 289
```
`w13_park_census.py:119-129` writes `name/label/class/mesh/loc/rot/bounds_origin/bounds_extent/
aabb_min/aabb_max` and never `get_actor_scale3d()`. **The census therefore cannot answer Class B's
"what scale is actually set" question at all** — every scale in §3c had to come from
`art_pass_park_probe.json` or the applied plan.

### 4e. NEW — the census `rot` field is `(pitch, yaw, roll)`, and that is the trap

`w13_park_census.py:70-71`
```python
def r3(v):
    return [round(v.pitch, 2), round(v.yaw, 2), round(v.roll, 2)]
```
Any reader that takes it as `(roll, pitch, yaw)` swaps the first two elements. `w17_receipt.md:78-83`
already documents this for the lamp-mount plan; §5 below is the measured consequence.

---

## 5. ⛔ THE OPEN CONFLICT: are the 11 park lamps toppled or not?

Two instruments, **the same 314-actor map**, disagree — and the answer decides whether Class A has
already shipped visible damage.

| | `AAA_Lamp_01` | … |
|---|---|---|
| **census** `rot` = `(pitch, yaw, roll)` (`w13_park_census.py:70-71`) | pitch **37**, yaw 0 | pitch 37/74/69/32/−5/−42/−79/−64/−27/10/47 |
| **W17 live read** (`w17_receipt.md:40-50`) | roll 0, pitch 0, **yaw 37** | yaw 37/74/111/148/175/138/101/64/27/10/47 |

### 5a. What the census itself proves about its own bytes

The census AABB is **rotation-blind physical evidence** — it is `origin ± extent` from
`get_actor_bounds`, so a tuple-order bug cannot fabricate it. I fitted the 11 lamp AABBs to a box
of half-extents `(A, B, C)` rotated about Y by the census's own `rot[0]`, solving least squares for
`2A` and `2C` from 22 observations:

```
x_span = 2(A|cos t| + C|sin t|)      z_span = 2(A|sin t| + C|cos t|)
SOLVED  2A = 63.678 cm   2C = 349.961 cm
        half-A = 31.839 cm   half-C = 174.981 cm
        implied uniform scale from half-X: 0.9045
        implied uniform scale from half-Z: 0.9041
        MAX ABS RESIDUAL = 0.0936 cm   (22 observations, 2 free parameters)
```

A **0.09 cm** maximum residual on 22 numbers is not a coincidence. **The census AABBs are
generated by a box pitched by exactly the census's `rot[0]`.** If the lamps were upright
(`pitch = 0`, `yaw = 37·i`) all eleven x-spans and z-spans would be *identical* — they are not:
x spans run 187.8 → 711.4 cm, z spans 258.6 → 711.4 cm.

### 5b. What that also says about scale

The fit returns `2A = 63.68`, `2C = 349.96` → an unrotated lamp **63.7 × 69.9 × 350.0 cm**.
The authored target is **700 cm** (`art_pass_park_v2.py:456`, `target_h=700.0`), and
700 / 387.1 = **1.8083**, which is the scale W17 reports. The census geometry is at
**0.9043 ≈ 1.8083 / 2**.

Two readings, and I cannot separate them from disk:
1. the map the census read had the lamps at half the intended height **and** pitched; or
2. the inherited local size `70.4 × 38.6 × 387.1` is wrong by exactly 2× on X and Z, and the actor
   really is at 1.8083 (but then the AABBs still require a pitch).

Note also `2B = 69.90`, i.e. the **y** span implies scale 1.8109 while x/z imply 0.9043 — a factor
of **2.003**, non-uniform. Either the actor has a non-uniform scale, or the inherited mesh size is
half-wrong on two of three axes. **`UNVERIFIED`.**

### 5c. The corroboration that cuts both ways

* `w17_trunk_truth.json` vs the census agree on the **4 dead trunks to 0.1 cm on every axis**
  (30510.2/30510.1, 2775.3/2775.2, 2904.3/2904.3, …). So the census is **not** generally describing
  a different map state — the two instruments agree exactly wherever both read a trunk.
* `w13_park_census.json` is **uncommitted** (`git status --porcelain` → `?? _staging/w13_park_census.json`).
  That does **not** make it wrong, but it does mean no commit attests to it.
* W17's control `w17_controls.json` (`{"C1_roundtrip_ok": true}`) proves the MCP tool round-trips
  what it was *sent*. It cannot prove the tool's field *labels* match the file — a symmetric swap
  passes C1 unchanged.

### 5d. Verdict and the one call that settles it

**`UNRESOLVED`, with the evidence pointing at the census.** Both readings cannot describe the same
bytes; the census is self-consistent to 0.09 cm and is corroborated by an exact live match on four
other actors, while W17's refutation requires eleven AABBs to be identical when they are not.

**Single decisive instrument (one call, in the editor, on `AAA_Lamp_01`):** read the actor
transform **and** its bounds in the same call and check them against each other:
* transform `pitch ≠ 0` **and** z-span ≈ 635.6 cm → the census is right, the lamps are toppled;
* transform `pitch = 0` **and** z-span ≈ 699.9 cm → W17 is right, and the census file does not
  describe the shipped map.

Do **not** settle it with the transform alone — that is the read that produced the disagreement.

### 5e. State of the trunks (settled, and already changed on disk)

| Actor | scale before | rot before (roll/pitch/yaw) | world size before |
|---|---|---|---|
| `AAA_DeadTrunk_01` | 100 | 0 / 0 / 0 | 30510.2 × 2775.3 × 2904.3 |
| `AAA_DeadTrunk_02` | 100 | 0 / **37.0** / 0 | 26114.4 × 2775.3 × 20681.0 |
| `AAA_DeadTrunk_03` | 100 | 0 / **74.0** / 0 | 11201.5 × 2775.3 × 30128.8 |
| `AAA_DeadTrunk_04` | 100 | **180** / **69.0** / **180** | 13645.3 × 2775.3 × 29524.5 |

`w17_trunk_apply.json` shows `post_scale 1.2` and `post_size_cm 366.1 × 33.3 × 34.9` for
`_01` (305.1 × 1.2 = **366.1 cm**, matching the file's own "~3.7 m log"), and `w17_save.json`
records `umap_changed: true`, `666 675 → 665 716 B`. The working tree no longer matches HEAD:
`git hash-object` = `56e6019…` vs `git ls-tree HEAD` = `747264fc…`. **The trunk defect is already
fixed on disk and is uncommitted.** Class B for `PH_dead_tree_trunk` is therefore *closed in the
working tree, still open in HEAD*.

---

## 6. Other latent bugs of either class

| # | Where | Class | Finding |
|---|---|---|---|
| L1 | `art_pass_park_v2.py:1695` / `:1846` / `:1738` | A | The v2 pass sets the rotation **twice** — at spawn (`spawn_actor_from_class(…, loc, rot)`) and again at `:1738` `a.set_actor_rotation(rot, False)` — both from the same already-mangled `rot`. Harmless, but it means there is no single point to fix. |
| L2 | `art_pass_park.py:1541-1543` | B | `if not entry.get("scale"): s = rec.get("scale", 100.0)` — an entry scale of `0` is falsy, so a legitimate `0` silently becomes `rec` or **100.0**. A live no-op that reads as intentional. |
| L3 | `art_pass_park.py:1475` | B | `else: rec["scale"] = 100.0   # authored in metres` — the fallback for *any* asset absent from `TARGET_H_CM` silently assumes metres. This is the mechanism that produced the trunk defect; any future FBX added without a `TARGET_H_CM` entry repeats it. |
| L4 | `art_pass_tower_v2.py:526-528` + `:1353`; `art_pass_tower.py:990,1023` vs `art_pass_factory_v2.py:1476` | A | **Two opposite tuple conventions behind one idiom.** The tower tables document `rot` as `(pitch, yaw, roll)` and are therefore wrong; the factory tables put yaw in slot 3 and are therefore right. Same expression `Rotator(*rot)`, opposite correctness, nothing in the code says which is which. |
| L5 | `physics_apply_ue_v2_control.py:247-249, :296` | A | A local stand-in `Rotator` with `__init__(pitch=0.0, yaw=0.0, roll=0.0)` swallows any three floats. The DRY path can never detect Class A, so a DRY pass reads green on a bug that is real in the engine path. |
| L6 | `ingest_gap_props.py:1245` | A | A Class-A bug **emitted as text** by `say()`. Any script generated from that template inherits the bug while the generator itself tests clean. |
| L7 | `w13_park_census.py:70-71` vs `:106-113` vs `:119-129` | A/B | The measurement instrument itself has three defects: `rot` field order is non-obvious and was mis-read by two downstream documents; 22 of 314 actors are counted but unrecorded; **no scale is recorded at all**. |
| L8 | `art_pass_park_v2.py:333-339` + `AAA_Dead_02` AABB | B | `axis="z"` declared on an asset measured ~20 m long in X. The comment marks it UNVERIFIED and the census refutes it. |
| L9 | `phaseB_dedup_coincident.py:18-21` | B | `38705.6 / 387.1 = 100.0 exactly` — the 11 **v1** lamps (`StaticMeshActor_58..68`, mesh `PH_street_lamp_01`) really were at scale 100, i.e. 387 m tall. `dedup_L_ParkNight.json` shows `killed = 11` of those. **Already remediated**; recorded here because it is the same Class-B bug as the trunks, on the same asset family. |
| L10 | `w8_cloth_spawn.py:72` + `:93-95` | A | `Rotator(*rot)` where `(-28.0, 38.0, 0.0)` is most plausibly `(pitch, yaw)` intent, which would be BUGGED. No naming inside the tuple → classified UNKNOWN, not SAFE. |
| L11 | `art_pass_park_v2.py:1093-1094` vs `:1709` | B | The `s >= 10.0` FAMILY-B guard exists in **preflight** (no engine) and in `_place`, but v1's placement path (`art_pass_park.py:1541-1544`) has **no** such guard. The guard that was written to prevent exactly this bug does not cover the code path that produced it. |

---

## 7. Proposed fix list — **apply nothing**

### 7a. Class A (all keyword form; names verified in §1)

```python
# _staging/build/art_pass_park_v2.py:1695
-    rot = unreal.Rotator(entry["pitch"], entry["yaw"], entry["roll"])
+    rot = unreal.Rotator(roll=float(entry.get("roll", 0.0)),
+                         pitch=float(entry.get("pitch", 0.0)),
+                         yaw=float(entry.get("yaw", 0.0)))

# _staging/build/art_pass_park.py:1506-1507
-        rot = unreal.Rotator(entry.get("pitch", 0.0), entry.get("yaw", 0.0),
-                             entry.get("roll", 0.0))
+        rot = unreal.Rotator(roll=float(entry.get("roll", 0.0)),
+                             pitch=float(entry.get("pitch", 0.0)),
+                             yaw=float(entry.get("yaw", 0.0)))

# _staging/build/art_pass_park.py:999
-            unreal.Rotator(-60.0 - pitch, yaw, 0.0))
+            unreal.Rotator(roll=0.0, pitch=-60.0 - pitch, yaw=yaw))

# _staging/build/art_pass_tower_v2.py:1353  (table order is (pitch, yaw, roll) per :526-528)
-            unreal.StaticMeshActor, unreal.Vector(*r["loc"]), unreal.Rotator(*r["rot"]))
+            unreal.StaticMeshActor, unreal.Vector(*r["loc"]),
+            unreal.Rotator(roll=float(r["rot"][2]), pitch=float(r["rot"][0]), yaw=float(r["rot"][1])))

# _staging/build/art_pass_tower.py:990 and :1023   -- identical correction
# _staging/build/art_pass_factory.py:1497-1499  and  _staging/build/art_pass_factory_v2.py:1746-1747
         st, a = _spawn(unreal, sub, unreal.SpotLight, label,
-                       (loc.x, loc.y, A["ceil_z"] - 60.0),
-                       (-62.0, 18.0, 0.0), 1.0)
+                       (loc.x, loc.y, A["ceil_z"] - 60.0),
+                       _spot_rot(), 1.0)          # see note below

# note: the literal is (-62.0, 18.0, 0.0).  Read as (pitch, yaw) the intent is
# pitch -62, yaw 18, so the order-explicit form is
#     unreal.Rotator(roll=0.0, pitch=-62.0, yaw=18.0)
# WHICH of those was intended is UNVERIFIED -- the file carries no comment on it
# and there is no factory census with rotation on disk.  Fix the FORM (keywords,
# explicit slots) and settle the VALUES against a render; do not silently keep
# (-62, 18, 0) just because it "looked like a rotator".
```

Remaining mechanical conversions, all `(pitch, yaw, 0.0)`-shaped, become
`unreal.Rotator(roll=0.0, pitch=<1st>, yaw=<2nd>)`:
`probe_actor_slots.py:847` · `verify_loop.py:1023, :1914` · `w9_cloth_shot.py:50, :81` ·
`w11_cam_vantage.py:92` · `w6_home_fix.py:108` · `ingest_gap_props.py:1245` (inside the `say()`
**string** — edit the emitted text) · `render_gate_capture.py:652, :657` ·
`render_gate_diag.py:384` · `render_gate_final.py:475` · `homecol_shot.py:47` ·
`homecol_shot2.py:66` · `Saved/shots/cap_probe2.py:79, :89, :94` ·
`Saved/shots/probe_capture.py:93, :123` · `Saved/shots/eyes_gate_retry2.py:105` ·
`Saved/shots/eyes_gate_retry3.py:114` · `w8_cloth_spawn.py:72` + `:93-95`.

**No change wanted** at `build_home_umap.py:253`, `build_tower_umap.py:165`,
`art_pass_factory_v2.py:1397/:1402`, `art_pass_factory.py:1152/:1156` — already correct.
`w16_cs03_sweep.py:583` and `cleanup_orphan_audio_volumes.py:1291` are the model to copy.

### 7b. Class B

| # | `file:line` | Change |
|---|---|---|
| B1 | `art_pass_park.py:848` | `DEAD_TRUNK_SCALE = 100.0` → `1.2` (already applied on disk by W17; this closes it in source) |
| B2 | `art_pass_park.py:1541-1543` | make the plan entry the only scale authority, or drop `"scale": DEAD_TRUNK_SCALE` from `:801` so `EXPLICIT_SCALE` at `:1421` is reachable. Fix the falsy-`0` path at the same time. |
| B3 | `art_pass_park.py:1475` | `rec["scale"] = 100.0` — require an explicit family declaration instead of defaulting to metres |
| B4 | `art_pass_park_v2.py:333-339` | `axis="z"` → `axis="x"` for `dead_tree_trunk_02`, and set `target_h` to a **length** (the measured ~2000 cm local X) |
| B5 | `physics_apply_ue_v2_control.py:248` | make the DRY stand-in order-explicit (`def __init__(self, roll=0.0, pitch=0.0, yaw=0.0)`) so it cannot mask Class A |
| B6 | `w13_park_census.py:119-129` | add `"scale": v3(a.get_actor_scale3d())` to the mesh record, and name the `rot` field (or emit `{"pitch":…, "yaw":…, "roll":…}`) so §4e's swap cannot recur |

---

## 8. UNVERIFIED register

| Claim | Why |
|---|---|
| Whether the 11 park lamps are toppled in the shipped map | §5 — two instruments, same file, unresolved; needs one transform+bounds read in a single call |
| `SM_Park_Lamp`'s true actor scale (1.8083 vs 0.9043) and true local size | §5b — the census geometry implies a factor-2 discrepancy on X/Z vs Y |
| Intended rotation of the factory SpotLights (`art_pass_factory.py:1499`, `art_pass_factory_v2.py:1747`) | no factory census with rotation on disk; the `-62.0, 18.0` intent is a reading, not a record |
| Whether `L_TowerNight` props are visibly wrong from A4/A5 | the code path is unambiguous; the level was not measured in this lane |
| Whether the emitted script from `ingest_gap_props.py:1245` was ever executed | no run artefact on disk |
| Whether `art_pass_park_v2.py` will be re-run | W17 flagged it as a re-introduction risk; no run since 2026-09-30 is recorded |
| `SM_ParkTree_Decid` at ~14 m | largest park tree; scale 1 is not a §2.2 violation but the height is undesigned in any document I could find |
| `phaseB_dedup_coincident.py:19` lamp local size `70.4 × 38.6 × 387.1` | `INHERITED`; contradicted in part by §5b |