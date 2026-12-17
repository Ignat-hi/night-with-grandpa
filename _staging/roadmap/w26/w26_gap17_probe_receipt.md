# W26 — GAP-17 residual probe receipt: editor probe PASS, five findings measured

Lane W26-GAP17, 2026-12-17, branch `main`, base HEAD `31ca2bd` (the w25 wave commit), changes
uncommitted at write time. The w25 verdicts left five residual questions for a 5.9 editor
lane (ROADMAP §6.5 GAP-17 row; `_staging/roadmap/w25/w25_level_frames_verdicts.md` §4). This
receipt records the read-only editor probe that answered them — **probe verdict PASS, 0
errors, all four maps identity-asserted** — and the findings it measured, each with what the
probe decides and what the next lane must do.

> **Verdict of record:**
> `[2026.12.17-05.49.04:546][  2]LogPython: [w26] GAP17PROBE VERDICT PASS ok=1 errors=0 all_maps_identity_ok=True wrote_json=True json=E:\GNight\_staging\roadmap\w26\gap17_probe\gap17_probe_result.json`
> — wrapper `_staging/roadmap/w26/gap17_probe/w26_gap17_wrapper1.log:20`; `ok=1`,
> `verdict=PASS`, `errors []`, `meta_errors []`, `all_maps_identity_ok True`,
> `rhi_mode nullrhi`, `editor_pid 5580`, engine `5.9.0-60738873+++UE5+Release-5.9`,
> `started_utc 2026-12-17T05:49:03Z`, `finished_utc 2026-12-17T05:49:04Z`,
> `probe_version w26-gap17-1`. The wrapper reported `editor alive=0` at exit.

**This is a read-only measurement pass: the probe saved no `.umap`, no `.uasset`, no
`Config/` and no `Source/`.** No content fix was applied in this wave; every finding below
is a measured input to a later content lane.

## 1. Artifacts (measured this session)

| File | Bytes | Lines | sha256 (first 16) | Role |
|---|---:|---:|---|---|
| `_staging/roadmap/w26/gap17_probe/gap17_probe.py` | 65 259 | 1 615 | `bf8774e2f3566262` | the probe script (`-ExecutePythonScript`), 5 steps, 4 maps |
| `_staging/roadmap/w26/gap17_probe/run_gap17_probe.ps1` | 12 838 | 290 | `b6124a73a74124cb` | wrapper: kill → launch editor → poll → verdict → kill, log copy |
| `_staging/roadmap/w26/gap17_probe/gap17_probe_result.json` | 88 124 | 3 260 | `a1a3838aadbd4930` | full result JSON (all fields below are from here) |
| `_staging/roadmap/w26/gap17_probe/gap17_probe_20261217-104914.log.copy` | 430 479 | 3 305 | `882bb93f6e67dc1b` | editor log copy |
| `_staging/roadmap/w26/gap17_probe/w26_gap17_wrapper1.log` | 37 599 | 236 | `a4563048eb6538e3` | wrapper log; `DONE ok=1 … verdict=PASS errors=0` at `:19-20` |
| `_staging/roadmap/w26/gap17_probe/README.md` | 19 405 | 307 | `747f2a29abb30eec` | probe's own field-by-field decision rule (authored w26) |

Launch line (from the result's `command_line`): `UnrealEditor-Cmd … -unattended -nopause
-nosplash -log -NoLiveCoding -ForceEnablePython
-ExecutePythonScript=E:/GNight/_staging/roadmap/w26/gap17_probe/gap17_probe.py -nullrhi
-DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal)
-abslog=…\gap17_probe.log`. The wrapper wrote a stray empty `Lore.log` (0 B) and a
`__pycache__/` directory in that folder — left untracked.

**Map identity (three independent asserts per map, `all_maps_identity_ok True`):**
`L_ParkNight` and `L_FactoryNight` were `already current -- not reloaded` (the editor boots the
park; the folder transition loaded the factory), `L_HomeDawn` was loaded via
`EditorLoadingAndSavingUtils.load_map("/Game/GrandpaNight/Maps/L_HomeDawn")`; every map
checks `way1_get_current_level` / `way2_get_current_level_name` / `way3_world_name` /
`way3_world_path` = true (`maps.<Map>.all_ok`). Steps (all `ok=true`, `errors=false`/0):
`factory_floor`, `factory_lights`, `home_threat`, `materials_nanite`, `park_rotators`.

## 2. `materials_nanite` — the 38× `LogStaticMesh` `M_Tower_Glass_Grime` warning is a REAL incompatibility

- Material `/Game/Art/LevelMats/M_Tower_Glass_Grime`: class Material, `blend_mode
  BLEND_TRANSLUCENT` (int 2), `shading_model MSM_DEFAULT_LIT` (int 1), `two_sided false`.
- `/Game/Art/PH_Props/SM_industrial_wall_lamp`: 2 slots; slot 0 `industrial_wall_lamp` →
  `/Game/Art/AC_MetalPlates006/M_MetalPlates006`; slot 1 `industrial_wall_lamp_glass` →
  `M_Tower_Glass_Grime` (**grime slot [1]**). Nanite: **`enabled: true`**, read via
  `StaticMeshEditorSubsystem.get_nanite_settings`, `fields_missing []`.
- `/Game/Art/PH_Industrial/SM_modular_factory_facade`: 6 slots (trim_01 →
  `M_Tower_Concrete`, windows → `M_Home_Metal`, brick → `M_Home_Well`, slot 3
  `modular_factory_facade_windows_glass` → `M_Tower_Glass_Grime` (**grime slot [3]**), garage →
  `M_MetalPlates006`, brick_doors → `M_Home_Well`). Nanite: **`enabled: true`**.
- **Decision rule applied (README §`materials_nanite`):** `nanite.enabled == true` ∧ grime
  slot non-empty ∧ translucent → **the warning is real** (Nanite supports opaque/masked
  only). The w24 warning census (`gap17_warning_triage.md`: 36 logs on the lamp + 2 factory
  load lines on the facade) is explained, not waived.
- **Fix options (one editor/content lane, look-preserving first):** (a) disable Nanite on the
  two meshes; (b) change `M_Tower_Glass_Grime` to masked/opaque; (c) replace the slot
  material on the two meshes. Any of these is a content edit and needs a re-render/Read
  verdict; (a) is the least likely to change the look.

## 3. `factory_floor` — the flat grey is NOT an unbound slot: the floor IS bound to `M_Concrete002_Ground`

- Floor census: `scanned_actors 227`, `static_mesh_actors 196`, `wide_thin_near_below_count 1`;
  one candidate: actor `StaticMeshActor_10`, label `SM_FactoryFloor`, mesh
  `/Game/Art/Factory/SM_FactoryFloor_v2`, location `(0,0,0)`, rotation
  `{pitch 0, roll -90, yaw 0}`, scale `(1,1,1)`, bounds AABB min `(-6000,-6000,-1.082)` max
  `(6000,6000,4.48)`, span `12000 × 12000 × 5.562 cm`; reasons `mesh_path_floor_ground`,
  `label_or_name_floor_ground`, `wide_thin_xy_bounds_near_below_playerstart`.
- **`effective_materials` (component_override wins over mesh_slot): slot 0 →
  `/Game/Art/AC_Concrete002/M_Concrete002_Ground`** — `is_engine_material false`,
  `is_empty_or_null false`, source `component_override`. Same path in
  `override_materials` (slot 0) and `mesh_materials` (slot 0, slot_name `defaultMat`).
- PlayerStarts `PS_Ignat` `(2100,-2100,200)` (PlayerStart_0) and `PS_Ignat_Factory`
  `(5600,-5600,200)` (PlayerStart_1), both near and below the floor.
- **Decision rule applied (README §`factory_floor`):** the effective material is a real
  `/Game/...` material → **the flat grey look comes from that material's own values
  (base colour / roughness / texture) and/or the lighting, not from an unbound slot.** The
  "WorldGridMaterial / `affected_engine=6`" attribution is therefore **refuted as an
  explanation of the floor** (consistent with the w25 verdicts, which had already called
  that attribution unsupported). What remains is a material-light investigation, not a
  binding fix: read `M_Concrete002_Ground`'s parameter values/texture states and the factory
  lighting on the floor patch, then either repair the material/lighting or record a waiver.
  Prior research to re-read before doing anything: `Research/floor_diagnosis_2026-09-30.md`,
  `factory_material_fix_2026-09-30.md`, `art_factory_v2_2026-09-30.md`,
  `floor_visibility_ablation.py`, and `Saved/shots/factory_v2_report.txt` (its stage-ablation
  text says the same floor albedo came back from a rebuilt material — "flat field is NOT the
  actor whose slot says M_Concrete002_Ground" was a hypothesis at that time; the probe now
  shows what IS bound).

## 4. `factory_lights` — rotation is correct/intentional; TWO NEW measured defects: four lights below the floor, and `AAA_Task_00`'s properties are not the authored ones

All six expected labels matched (`AAA_Task_00..05`, `matched_labels 6`, `missing 0`), one
component each (SpotLightComponent `LightComponent0`), scale `(1,1,1)`, `cast_shadows true`,
mobility STATIONARY, no read errors. **All six rotations are `{pitch -62.0, roll -0.0, yaw
18.0}` — the authored `(roll 0, pitch -62, yaw 18)`** (`art_pass_factory_v2.py:1746-1752`;
the w33 re-aim fix `_staging/w33_factory_spots.json` `fixed=6`, before `[-62,18,0]` → after
`[0,-62,18]`): the w19 "pitch −62" finding is a **deliberate downward task-light aim**, not a
rotation bug. The v2 report (`Saved/shots/factory_v2_report.txt:455-469`) shows all six
spotlights were already present and left alone when v2 ran.

| Label | Actor name | Location (cm) | Intensity | Att. radius | Inner | Outer | Temp (K) | Use temp |
|---|---|---|---:|---:|---:|---:|---:|---|
| `AAA_Task_00` | SpotLight_0 | (0, −4600, **−60.0**) | **14.1075** | **1000.0** | **0.0** | **44.0** | **6500.0** | **false** |
| `AAA_Task_01` | SpotLight_1 | (−2600, −2600, **−60.0**) | 900.0 | 1400.0 | 22.0 | 46.0 | 2400.0 | true |
| `AAA_Task_02` | SpotLight_2 | (1400, −1400, **−60.0**) | 900.0 | 1400.0 | 22.0 | 46.0 | 2400.0 | true |
| `AAA_Task_03` | SpotLight_3 | (−2600, 2600, **−60.0**) | 900.0 | 1400.0 | 22.0 | 46.0 | 2400.0 | true |
| `AAA_Task_04` | SpotLight_4 | (1400, 1200, **1502.81**) | 900.0 | 1400.0 | 22.0 | 46.0 | 2400.0 | true |
| `AAA_Task_05` | SpotLight_5 | (2600, 2600, **1502.81**) | 900.0 | 1400.0 | 22.0 | 46.0 | 2400.0 | true |

- **Finding L1 — four of six task lights sit at z = −60 cm, below the floor slab** (floor top
  z ≈ 4.48 cm from §3). The authored ceiling datum is `ceil_z − 60` = 1562.8 − 60 = 1502.81
  (what Task_04/05 have); v1 spawned lights with `z = A["ceil_z"] - 60.0`, and v2 `stage_lights`
  used `cz = A["ceil_z"] or (loc.z + 700.0)` — the four at z = −60.0 are below the floor and
  cannot be the ceiling task lights they were authored to be. These are the same actors the
  w33 re-aim fix touched (its file records all six); the v2 report "6 already present, 6
  total" shows the low z-values were already in the map then.
- **Finding L2 — `AAA_Task_00`'s light properties deviate from the authored table**
  (14.1075 cd instead of 900; attenuation 1000 instead of 1400; inner 0 instead of 22; outer
  44 instead of 46; temperature 6500 instead of 2400; use_temperature false instead of true).
  The other five match the authored 900/1400/22/46/2400/true exactly.
- **Next lane:** set `AAA_Task_00..03` z to the authored ceiling datum (1502.81, or re-derive
  from each area's ceiling) and restore `AAA_Task_00`'s authored properties; then re-judge
  the Factory frame (native `Read`) — this may or may not move the flat-grey floor reading,
  which is separate (§3).

## 5. `home_threat` — `BP_Threat_C_0` on `L_HomeDawn` is mis-rotated (unchanged from w19)

- `scanned_actors 51`, `matched_count 1`: `BP_Threat_C_0`, class `BP_Threat_C`
  (`/Game/GN_Character/BP_Threat.BP_Threat_C`), location `(624, 1197, 348)`, rotation
  `{pitch 0.0, roll 180.0, yaw 180.0}`, scale `(1,1,1)`.
- `intent_stage_yaw_deg -50.8`, `stage_mark [624, 1197, 348.2]`, `stage_yaw_tol_deg 10.0`:
  `yaw_delta_vs_intent_stage_deg = -129.2` → `mis_rotated: true`. Also
  `yaw_delta_vs_w6_pawn_facing_deg = -95.447` (w6 anchor `[624,1197]`, w6 pawn `[700,400]`,
  w6 pawn facing `-84.553°`).
- **What this does and does not prove:** it is the map actor's own editor rotation. The w19
  receipt (`_staging/roadmap/w19_editor_receipt.md:208-220`, `:420-421`) already notes the
  CS_03 re-shoot stages the threat at yaw −50.8 itself (stage 7), so this finding does not by
  itself describe the cutscene pose — the eyes count (43/44 across 44 frames) passed with the
  cutscene staging. A content lane should decide whether the map actor's rest rotation is
  corrected to the intent yaw (roll 0, pitch 0, yaw −50.8) or waived in writing as
  cutscene-staged; if corrected, re-run the Home AFTER frame verdict and the CS_03 eyes
  count are the gates.

## 6. `park_rotators` — the w19 scan is replaced with a real census; 199 actors carry nonzero pitch/roll, and the pattern is a systematic plan-yaw-into-pitch rotation bug

- Census `scanned 314`, `actor_source EditorActorSubsystem.get_all_level_actors`,
  `rot_eps_deg 0.01`: `pitch_nonzero_count 190`, `roll_nonzero_count 101`,
  **`nonzero_pitch_or_roll_count 199`**. The 199 = **198 `StaticMeshActor`s + 1
  `DirectionalLight` (`Moonlight` / `DirectionalLight_0`, pitch −50, yaw 30 — the authored
  moon angle, not a bug)**. PlayerStarts: `PlayerStart_0` label `PS_Ignat`
  `(0, -1000, 103.1)` yaw 90; `PlayerStart_1` label `PlayerStart_PIEGate`
  `(-2500, 4400, 124)` yaw 180.
- **Every one of the 198 StaticMeshActors is in a pure-pitch form:** 198/198 have
  `(roll ≈ 0, yaw ≈ 0)` or `(roll ≈ ±180, yaw ≈ ±180)` with a nonzero pitch value; 0 other
  forms; 0 yaw values other than 0/180; all labels `AAA_*` (scatter props: AAA_Shrub ×64,
  AAA_Cover ×36, AAA_Treeline ×23, AAA_Canopy ×15, AAA_ApronTree ×8, AAA_Kerb ×9, BarkLitter
  ×6, Seat/TableSet/Planter/Manhole/Hydrant/RockMoss/Dead/Spruce/Pine — the full per-label
  rows are in the JSON).
- **The live rotation equals a pure pitch of the plan yaw.** Checked against
  `_staging/build/art_pass_park_v2_plan.txt` (188 plan rows, 34 with yaw 0): of the 198
  nonzero actors, **180 are present in the v2 plan text and all 180 are
  quaternion-equivalent to `FRotator(roll 0, pitch = plan_yaw, yaw 0)`** (|dot| > 0.9999 for
  every one; Euler-normalised forms appear as `(180, 180−p, 180)` when the pitch exceeds
  180°, e.g. AAA_Shrub_28 plan yaw 250 → live `(roll 180, pitch −70, yaw 180)`, AAA_Canopy_01
  plan yaw 227.5 → live `(180, −47.5, 180)`, AAA_Cover_01 plan yaw 203 → `(180, −23, 180)`).
  The 34 plan rows with yaw 0 are consistent with zero live rotation; **4 plan rows with
  nonzero yaw — `AAA_Seat_02`, `AAA_Seat_04_25`, `AAA_Seat_06`, `AAA_Rock_02` — are absent
  from the 199 nonzero rows and from the w23 census labels** (whether they were never
  spawned or were removed is not measured). The remaining 18 nonzero actors are not in the
  v2 plan text: `AAA_Spruce_04..10` / `AAA_Pine_06..09`
  `_Trunk`/`_Canopy` pairs (14 actors; the names match `art_pass_park.py`'s conifer
  generator `AAA_Spruce_%02d` at `:760`) and `AAA_Shrub_31..34` (4 actors). All 18 have the
  same pure-pitch form (e.g. `AAA_Spruce_04_Trunk` pitch 90 — lying sideways;
  `AAA_ApronTree_01` (roll 180, pitch −31, yaw 180) is in the v2 plan, yaw 211, and matches
  the 180 − plan_yaw rule).
- **Mechanism (source + git history):** `art_pass_park_v2.py`'s `_place()` originally read
  `rot = unreal.Rotator(entry["pitch"], entry["yaw"], entry["roll"])` — a positional call.
  `FRotator` short-circuits to `MakeRotator`, whose positional order is `(Roll, Pitch, Yaw)`
  (`PyWrapperStruct.cpp`, `KismetMathLibrary.h`; AGENTS.md §2.5), so the call produced
  `Roll = entry["pitch"] (0)`, **`Pitch = entry["yaw"]`**, `Yaw = entry["roll"] (0)`.
  Commit `a2c685c` changed the line to keywords
  `unreal.Rotator(roll=entry["roll"], pitch=entry["pitch"], yaw=entry["yaw"])` (now at
  `art_pass_park_v2.py:1716`), but the map was never re-run after that edit. The v1 script
  `art_pass_park.py:1524-1525` likewise carries keyword-form `Rotator(pitch=…, yaw=…, roll=…)`
  today (keywords are name-bound; AGENTS §2.5 says keywords are the accepted safe form).
- **Effect:** every scatter prop in `L_ParkNight` is tilted about its pitch axis by its
  intended yaw (a yaw of 90 lays it on its side; 250° turns it past upside-down). The park
  frames judged in w23 were captured with these rotations in place and passed as "textured,
  readable" — that verdict did not look for tilt and is not a contradiction; it will change
  once the fix lands.
- **Fix shape (next editor/content lane):** write a targeted rotation-fix script that, for
  each of the 198 `AAA_*` StaticMeshActors, sets rotation `(roll 0, pitch 0, yaw = the
  intended plan yaw)`. The intended yaw is recoverable from the live rotation itself (the
  pure-pitch value: `pitch` if `roll ≈ 0`, else `180 − pitch`), or from the v2 plan text for
  the 180 v2 actors and from the v1 generator/plan for the 18 v1-era props; the two sources
  must be cross-checked before saving. Then re-capture the park frames and get a native
  `Read` verdict (the w23 five-frame verdict is superseded by the new rotations). It also
  touches the art pass's intent for every AAA_* prop, so it is **not** a no-look-change
  edit — recommend capturing a before-frame and an after-frame for one or two representative
  props first.

## 7. What is still open after this probe

| Item | State after the probe |
|---|---|
| `M_Tower_Glass_Grime` on Nanite | **cause measured**: real translucency×Nanite incompatibility on two meshes (slot 1 / slot 3). Fix not applied; needs an editor lane (disable Nanite on the two meshes, or material masked, or replace slot material) and a Read verdict |
| Factory floor flat grey | **binding hypothesis refuted**: floor actor is bound to `M_Concrete002_Ground` via component_override (and mesh slot). Next = material-values / lighting investigation or written waiver; the w20 `affected_engine=6` attribution no longer explains it |
| Factory spotlights pitch −62 | **closed as intentional** (authored −62, yaw 18 on all 6; w33 re-aim kept it). **New open findings:** AAA_Task_00..03 at z = −60 (below the floor slab) and AAA_Task_00's props deviant (14.1 cd / 1000 / 0 / 44 / 6500 / use_temp false vs 900 / 1400 / 22 / 46 / 2400 / true) |
| HomeDawn `BP_Threat_C_0` rotation | **confirmed live**: roll 180 / pitch 0 / yaw 180 at `(624, 1197, 348)`, delta −129.2° vs intent −50.8°; fix-or-waive decision owed (cutscene stages its own pose; eyes gate is the re-check) |
| Park rotator scan | **non-vacuous now**: 314 scanned, 199 nonzero (198 AAA_* props + Moonlight); all 198 props are pure-pitch forms = plan yaw written into pitch by the pre-`a2c685c` positional `Rotator` call in `art_pass_park_v2.py`; fix not applied, park frames need re-judge after |
| Editor-UI-only migration diagnostics | stay `UNVERIFIED` (not readable from Python) |
