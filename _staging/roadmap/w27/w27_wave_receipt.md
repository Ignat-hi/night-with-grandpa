# w27 wave receipt — content fixes for the five GAP-17 findings + Factory floor + Preview-shadows watermark

**Date:** 2026-12-17 · **Base HEAD:** `adf99d9` (w26, == `origin/main`) · **Wave type:** editor lanes only.
**No `Source/` or `Config/` change.** Content changed: 6 files (2 meshes, 4 maps). Nothing was rebuilt;
the build and suite counts of record stay the w25 numbers — **407 / 406 / 1** (`-nullrhi`) and
**414 / 413 / 1** (RHI), both MISSING 0, one by-design red each (w25 gate receipt
`_staging/roadmap/w25/w25_gate_receipt.md`).

Truth of record stays `docs/ROADMAP.md` (banner re-folded `2026-12-17 · w27 wave folded`).

---

## 0. What the wave closed

| # | Finding (w26 GAP-17 probe) | Fix in w27 | Verified by |
|---|---|---|---|
| 1 | `M_Tower_Glass_Grime` `BLEND_TRANSLUCENT` on Nanite-enabled `SM_industrial_wall_lamp` (slot 1) and `SM_modular_factory_facade` (slot 3) | `StaticMeshEditorSubsystem.set_nanite_settings(mesh, st, True)` — Nanite **disabled** on both meshes; the grime slots remain translucent (`M_Tower_Glass_Grime` untouched) | `w27_fix_result.json` (`pre.enabled true` → `post.enabled false`, both meshes), verify probe `materials_nanite` |
| 2 | Factory floor flat grey | root cause: `SM_FactoryFloor_v2` authored Y-up and placed with **roll −90** → the face pointed down and the single-sided `M_Concrete002_Ground` was back-face culled, exposing the SkyAtmosphere planet ground. Fix: actor rotation roll −90 → **roll +90** | `w27_floor_fix_result.json` (reload readback roll 90, bounds z `[−4.480, 1.082]`), ablation 8/8, RHI frames + native `Read` |
| 3 | Factory `AAA_Task_00..03` at z = −60; `AAA_Task_00` props deviant | `AAA_Task_00..03` moved to **z = 1502.808**; `AAA_Task_00` props set to **900 / 1400 / 22 / 46 / 2400 / use_temperature true / cast_shadows true** | `w27_fix_result.json` (`factory_lights.verification` all ok), verify probe |
| 4 | HomeDawn `BP_Threat_C_0` roll 180 / yaw 180, delta −129.2° vs intent −50.8° | rotation set to **roll 0, pitch 0, yaw −50.8** (delta 0.0°) | `w27_fix_result.json` (`home_threat`), verify probe `mis_rotated=False` |
| 5 | Park: 198 `AAA_*` scatter props had plan yaw written into pitch by the pre-`a2c685c` positional `Rotator` | 198 actors set to **roll 0, pitch 0, yaw = plan yaw**; post-scan `nonzero_pitch_or_roll_count = 1` (Moonlight only) | `w27_fix_result.json` (`park_rotators`), verify probe (scanned 314, nonzero 1) |
| 6 | "Preview" watermark in every editor/game frame | engine **Preview Shadows Indicator**: all direct lights were STATIONARY with no built lighting data → `IsPrecomputedLightingValid()` false → indicator drawn. Fix: all **52** direct-light components set to **MOVABLE** in the four maps; the four SkyLights left STATIONARY | `w27_mobility_fix_result.json` (reload readback all maps), RHI re-captures + native `Read` |

---

## 1. `w27_fix` — the five w26 probe findings (PASS)

- Script `_staging/roadmap/w27/w27_fix.py` (69 960 B), runner `run_w27_fix.ps1`.
- Result `_staging/roadmap/w27/w27_fix_result.json` 129 048 B sha256 `645c9a8e58f9cf08…`:
  `verdict PASS ok=1 errors=[]`, editor pid **28204**, engine `5.9.0-60738873+++UE5+Release-5.9`,
  `rhi_mode nullrhi`, `fix_version w27-fix-1`, started `2026-12-17T07:43:43Z` finished
  `2026-12-17T07:43:46Z`, `all_maps_identity_ok=True`.
- Steps: `factory_floor_diag`, `factory_lights`, `home_threat`, `materials_nanite`, `park_rotators`
  — all `ok: true, error_count: 0`.
- **Nanite** (`materials_nanite`): both meshes `action: disabled_nanite`, route
  `StaticMeshEditorSubsystem.set_nanite_settings(mesh, st, True)` (`struct field enabled set False`,
  `set_nanite_settings(3 args) -> None`), `pre.enabled true` → `post.enabled false`,
  `grime_slot_indices [1]` for `SM_industrial_wall_lamp` and `[3]` for `SM_modular_factory_facade`.
- **Park rotators** (`park_rotators`): `scanned_actors 314`, `aaa_static_mesh_total 251`,
  `plan_rows 188`, `plan_nonzero_yaw_labels_count 154`, `touched_count 198`, `untouched_count 53`
  (`untouched_pure_yaw_count 12`, `untouched_rotzero_count 41`), `untouched_plan_mismatch []`.
  `plan_nonzero_yaw_labels_missing`: `AAA_Rock_02`, `AAA_Seat_02`, `AAA_Seat_04_25`, `AAA_Seat_06`
  (not present in the map anywhere). Post-scan: `nonzero_pitch_or_roll_count 1` — only
  `DirectionalLight` `Moonlight` (pitch −50, yaw 30). Saved via
  `LevelEditorSubsystem.save_current_level` (return True).
- **Factory lights** (`factory_lights`): `matched_labels AAA_Task_00..05`, `missing_expected_labels []`,
  `moved` 4 actors (`AAA_Task_00..03`) z −60.0 → **1502.808** (`readback_ok true` each; 04/05 already
  at 1502.81); `props_set` 7 properties on `AAA_Task_00` component `LightComponent0`:
  intensity 900, attenuation_radius 1400, inner_cone_angle 22, outer_cone_angle 46,
  temperature 2400, use_temperature true, cast_shadows true; `task00_props_ok true`,
  `verification` all ok (`z_ok true` each).
- **HomeDawn threat** (`home_threat`): scanned 51 actors, matched 1; `BP_Threat_C_0`
  (624, 1197, 348) old `{pitch 0, roll 180, yaw 180}` → new `{pitch 0, roll 0, yaw −50.8}`,
  `yaw_delta_vs_intent_stage_deg 0.0`, `mis_rotated false`, `readback_ok true`.
- Log `w27_fix.log` / copy `w27_fix_20261217-124358.log.copy`.

---

## 2. Factory floor — root cause, ablation, fix

**Before:** the Factory floor rendered as a flat grey void with a single spot cone. w26 refuted the
"unbound slot" attribution: the floor mesh slot and the component override both point at
`/Game/Art/AC_Concrete002/M_Concrete002_Ground`.

**Root cause (measured):** `SM_FactoryFloor` (`StaticMeshActor_10`, mesh `SM_FactoryFloor_v2`,
material slot 0 `M_Concrete002_Ground`) sat at rotation **`{pitch 0, roll −90, yaw 0}`**
(bbox z `[−1.082, 4.480]`) — the mesh is authored Y-up, so roll −90 made its face point down; the
single-sided opaque concrete material was back-face culled and the SkyAtmosphere planet ground showed
through.

**Ablation (`w27_floor_ablate.py`, `ablate_L_FactoryNight_20261217_134413.json`):** 8/8 variant shots
in RHI (pid 12788, elapsed 21.98 s, camera (2100, −2100, 340) pitch −25 yaw 0):

| variant | RGB mean | what it shows |
|---|---|---|
| `ctl` | 40.3 / 30.0 / 30.2 | grey void (control) |
| `hide_all_sm` | 43.2 / 44.0 / 45.5 | sky/atmosphere only |
| `hide_all_sm_fog_zero` | 1.6 / 8.0 / 3.9 | dark sky without fog |
| `fog_zero` | 12.0 / 1.7 / 0.9 | spot cone only |
| `atmo_ground_green` | 39.5 / 32.8 / 27.5 | unchanged grey void |
| `floor_moved_down` | 39.5 / 32.7 / 27.4 | unchanged grey void |
| `floor_worldgrid` | 39.5 / 32.7 / 27.4 | unchanged — material is not the cause |
| `floor_flip` | 44.1 / 2.0 / 1.9 | **concrete surface renders, red-lit** |

Only `floor_flip` (roll −90 → +90) restores the surface; the material, fog and atmosphere variants
change nothing. Frames `frames/w27ablate_L_FactoryNight_*.png`.

**Fix (`w27_floor_fix.py`, `w27_floor_fix_result.json` 7 149 B sha256 `e6a63609c6da1bf7…`):**
`SM_FactoryFloor` (`StaticMeshActor_10`) rotation `{pitch 0, roll −90, yaw 0}` → `{pitch 0, roll 90,
yaw 0}`; location/scale/mesh/material unchanged; bounds z `[−4.480, 1.082]` (`relief_now_up`).
Saved via `LevelEditorSubsystem.save_current_level`, reload identity checked three ways
(`map_name_assert L_FactoryNight`, `all_ok true`), readback roll 90.
- Run 1 (pid 22668, 14:06 local, log copy `w27_floor_fix.log.20261217-140620.copy`): applied and saved
  the flip, then printed `VERDICT FAIL ok=0 errors=1` — `checks not all true` because the pass
  aggregate folded the informational `before_already_new: False` flag into `all(checks.values())`.
  Every after-check and reload-check was true.
- Run 2 (pid 15376, started `2026-12-17T09:09:06Z`, log copy `w27_floor_fix.log.20261217-140915.copy`):
  re-read the saved map, `before_form.already_new true`, `apply.applied false` ("already roll +90 --
  idempotent, no write"), all checks true → **`verdict PASS ok=1 errors=0`**, `fix_version
  w27-floorfix-1`.
- Capture after the fix: `capture_L_FactoryNight_20261217_141127.json`.

---

## 3. Texture probe and the "Preview" watermark

**`w27_texprobe.py`** (`w27_texprobe_result.json` 4 534 B sha256 `0556967b26593e05…`): `verdict PASS
ok=1 errors=[]`, pid 22040, `probe_version w27-texprobe-1`.
- `T_Concrete002_Color`: 1024×1024, sRGB, import source
  `E:/GNight/_staging/acg/Concrete002_1K-JPG_pot/Concrete002_1K-JPG_Color.png` → exported
  `w27_texprobe_T_Concrete002_Color.png` 1 496 835 B (clean concrete texture — the material is fine).
- `T_Concrete002_Rough`: 1024×1024, non-sRGB → exported `w27_texprobe_T_Concrete002_Rough.png`
  951 458 B.
- `/Engine/EditorMaterials/PreviewShadowIndicator`: 512×512 grayscale, import source
  `C:/Users/Daniel.Wright/Desktop/TestContent/Untitled.png`, exported
  `w27_texprobe_PreviewShadowIndicator.png` **7 276 B** — the serif word "Preview". This is the
  watermark seen in every frame.

**Engine path (UE 5.9 source, `E:\fortnite\UE_5.9\Engine\Source`):**
- `Runtime/Renderer/Private/LightRendering.cpp:1948` — `bDrawPreviewIndicator = EngineShowFlags.PreviewShadowsIndicator && !LightSceneInfo.IsPrecomputedLightingValid() && LightSceneProxy.HasStaticShadowing()`.
- `Runtime/Renderer/Private/LightFunctionRendering.cpp:291` — `RenderPreviewShadowsIndicator` →
  `GEngine->PreviewShadowsIndicatorMaterial`.
- `Runtime/Engine/Private/Components/LightComponent.cpp:1561` — `IsPrecomputedLightingValid() =
  GetLightComponentMapBuildData() != NULL && HasStaticShadowing()`; `HasStaticShadowing()` is
  Mobility != Movable.
- `Runtime/Renderer/Private/LightSceneInfo.cpp:267-270` — `IsPrecomputedLightingValid() =
  (bPrecomputedLightingIsValid && NumUnbuiltInteractions < 500) || !Proxy->HasStaticShadowing()`.
- `ShowFlagsValues.inl:343` — `SHOWFLAG_FIXED_IN_SHIPPING(0, PreviewShadowsIndicator, SFG_Visualize)`
  (Shipping never draws it; editor and Development default-true); `SceneCore.cpp:24` —
  `GUnbuiltPreviewShadowsInGame = 1`.

**Project data (`w27_lightprobe.py`, 4 read-only runs, all PASS, nullrhi):** every direct light and
skylight component in all four maps was **STATIONARY** —
`w27_lightprobe_result.json` (Factory, pid 33236): 20 components = 11 `PointLight` + 2
`DirectionalLight` + 1 `SkyLight` + 6 `SpotLight`, `mobility_tally {'STATIONARY': 20}`;
`w27_lightprobe_L_ParkNight.json` (13 = 11 + 1 + 1 Sky); `w27_lightprobe_L_HomeDawn.json`
(11 = 1 Dir + 1 Sky + 8 Point + 1 Spot); `w27_lightprobe_L_TowerNight.json` (12 = 1 Dir + 1 Sky +
8 Point + 2 Spot). A byte scan of all four `.umap` files found **0** occurrences of `MapBuildData` /
`LightBuildData` / `PrecomputedLighting` → no map ever had lighting built, so every Stationary light
had invalid precomputed lighting and drew the Preview indicator.

**Fix (`w27_mobility_fix.py`, `w27_mobility_fix_result.json` 27 600 B sha256 `45e6949a9c6deaff…`):**
every direct-light component (`ULightComponent` subclass: Point / Directional / Spot) set to
`ComponentMobility.MOVABLE`; SkyLights are not `ULightComponent` and stay STATIONARY.
- Run 1 (15:48 local, log copy `w27_mobility_fix.log.20261217-154819.copy`): FAIL
  on the enum-string readback (`str(enum)` is `<ComponentMobility.MOVABLE: 2>`) **before any save**
  — all four `.umap` sha256 verified unchanged afterwards. `mob_name()` fixed to strip `<...>` and
  the `: 2>` suffix.
- Run 2: pid **7956**, `fix_version w27-mobilityfix-1`, started `2026-12-17T10:50:16Z`, finished
  `2026-12-17T10:50:19Z`, `verdict PASS ok=1 errors=[]`, **`total_changed 52`**:

| map | direct lights before | changed | after (apply) | reload readback | skylight (unchanged) |
|---|---|---|---|---|---|
| L_FactoryNight | 19 STATIONARY (11 Point, 2 Dir, 6 Spot) | 19 | 19 MOVABLE | `mobility_after_reload {'MOVABLE': 19}` | `Skylight_Weak` STATIONARY |
| L_ParkNight | 12 STATIONARY (11 Point, 1 Dir) | 12 | 12 MOVABLE | `{'MOVABLE': 12}` | `Skylight_Night` STATIONARY |
| L_HomeDawn | 10 STATIONARY (8 Point, 1 Dir, 1 Spot) | 10 | 10 MOVABLE | `{'MOVABLE': 10}` | `Skylight_Dawn` STATIONARY |
| L_TowerNight | 11 STATIONARY (8 Point, 1 Dir, 2 Spot) | 11 | 11 MOVABLE | `{'MOVABLE': 11}` | `Skylight_Night` STATIONARY |

Per map: `save` via `LevelEditorSubsystem.save_current_level` (`saved true`); reload via
`LevelEditorSubsystem.load_level(<map path>)`; reload checks `all_movable true`, `count_matches true`,
`props_preserved true` (`prop_mismatch []` — intensity / cast_shadows / class intact),
`skylights_unchanged true`, `world_ok true`. Log copies
`w27_mobility_fix.log.20261217-155026.copy` (run 2) and `…-154819.copy` (run 1).
Note: `skylights_after` at the top of each map record is `[]`; the authoritative skylight readback is
`reload.skylights_after`.

---

## 4. Post-mobility RHI captures (all PASS)

`w27_capture.py` was extended with a Tower station (playerstart (300, 350, 140) yaw −131 — the w19
AFTER camera) and `run_w27_capture.ps1`'s ValidateSet extended to `L_TowerNight`. Each run is a
separate RHI editor process; one editor at a time.

| map | capture JSON | ts | frames | elapsed | pid | frames |
|---|---|---|---|---|---|---|
| L_FactoryNight | `capture_L_FactoryNight_latest.json` | 20261217_155733 | 3/3 | 9.52 s | 22992 | `frames/w27_L_FactoryNight_playerstart.png` 783 743 B; `…_playerstart_down.png` 1 234 122 B; `…_playerstart_down_floor_hidden.png` 869 495 B |
| L_ParkNight | `capture_L_ParkNight_latest.json` | 20261217_160243 | 4/4 | 12.18 s | 21976 | `frames/w27_L_ParkNight_playerstart.png` 1 791 241 B; `…_carousel_near.png` 1 748 751 B; `…_plaza_diag.png` 1 992 798 B; `…_gate_south.png` 1 782 530 B |
| L_HomeDawn | `capture_L_HomeDawn_latest.json` | 20261217_160352 | 1/1 | 6.04 s | 22648 | `frames/w27_L_HomeDawn_playerstart.png` 982 431 B |
| L_TowerNight | `capture_L_TowerNight_latest.json` | 20261217_160446 | 1/1 | 7.79 s | 2616 | `frames/w27_L_TowerNight_playerstart.png` 1 588 503 B |

**Native-`Read` verdicts (this session, the frames on disk):**
- **Factory `playerstart` / `playerstart_down` — PASS.** Concrete floor renders red-lit with seams and
  bay lines; the **"Preview" watermark is gone** (it was present in the 12:59 and 14:11 captures);
  `playerstart_down_floor_hidden` is the control (floor hidden → grey/sky backdrop returns).
- **Tower `playerstart` — PASS.** Blue-lit interior, concrete slabs, wall panels; no checkerboard, no
  watermark.
- **Home `playerstart` — PASS.** Roof/stairwell box view, clean; no watermark.
- **Park** (4 stations): clean frames; brightness before vs after mobility is essentially unchanged
  (playerstart RGB mean 26.36 → 26.33; the w27 frames measured this session: RGB mean 26.1 / 6.5 L).
- Post-mobility Factory playerstart RGB mean 26.1 / 1.2 / 1.0 (L 6.5); `playerstart_down`
  43.8 / 1.9 / 1.8; Tower L 36.75; Home L 49.46.
- Capture log copies: `capture_L_FactoryNight_20261217-155754.log.copy`,
  `capture_L_ParkNight_20261217-160307.log.copy`, `capture_L_HomeDawn_20261217-160412.log.copy`,
  `capture_L_TowerNight_20261217-160506.log.copy`.

---

## 5. Final-state re-verification (w26 probe copy, read-only)

`_staging/roadmap/w27/verify/run_gap17_verify.ps1` runs the w26 `gap17_probe.py` (65 259 B) against
the post-w27 tree. Earlier pass at 12:46 preserved as
`verify/gap17_probe_result_after_w27fix_1246.json` / `gap17_verify_1246.log.bak`.

**Final run (16:16 local / 11:16:49Z, pid 7816, nullrhi, probe_version `w26-gap17-1`):**
`GAP17PROBE VERDICT PASS ok=1 errors=0 all_maps_identity_ok=True`, all five steps ok; log copy
`verify/gap17_verify_20261217-161700.log.copy`; result `verify/gap17_probe_result.json` 27 972 B
sha256 `2049c782dbfec413…`.
- `factory_floor`: `SM_FactoryFloor_v2` at (0, 0, 0), rotation `{pitch 0, roll 90, yaw 0}`.
- `factory_lights`: `AAA_Task_00..05` all at **z = 1502.808**; `AAA_Task_00` properties
  900 / 1400 / 22 / 46 / 2400 / use_temperature true / cast_shadows true; mobility MOVABLE.
- `materials_nanite`: both meshes `nanite.enabled false`; grime slots remain (lamp slot 1, facade
  slot 3).
- `park_rotators`: scanned 314, `nonzero_pitch_or_roll_count 1` (Moonlight only).
- `home_threat`: `BP_Threat_C_0` roll 0 / pitch 0 / yaw −50.8, `mis_rotated False`.

---

## 6. Content files changed (HEAD `adf99d9` → w27)

| file | HEAD size | w27 size | w27 sha256 | change |
|---|---|---|---|---|
| `Content/Art/PH_Industrial/SM_modular_factory_facade.uasset` | 3 441 415 | 3 436 027 | `b7e8e55f3ef0d787f5e9f32151d13492de8e695e28770828136998af6f0a4766` | Nanite disabled |
| `Content/Art/PH_Props/SM_industrial_wall_lamp.uasset` | 191 938 | 186 267 | `3b54b42cc7afbf8a178db4470ecb6a63cf601d858d1eda54afca4b7123dd0a35` | Nanite disabled |
| `Content/GrandpaNight/Maps/L_FactoryNight.umap` | 449 064 | 450 710 | `69b8e0c6dbe5f0336389df59291a06735e1ea95122053c05c8aa0e95b5752bd5` | floor roll +90; `AAA_Task_00..03` z 1502.808; `AAA_Task_00` props; 19 direct lights MOVABLE |
| `Content/GrandpaNight/Maps/L_HomeDawn.umap` | 201 263 | 151 567 | `f9c5cb8cee94be4098db9c7b22100c934112330cb16b2fa6c6ffb09561cba180` | `BP_Threat_C_0` rot yaw −50.8; 10 direct lights MOVABLE |
| `Content/GrandpaNight/Maps/L_ParkNight.umap` | 597 245 | 598 009 | `70a2d3a1a91d33b94db5f286f484e7ccdcee643b5f22b827e296fbcf7b273d1f` | 198 park props rotation fixed; 12 direct lights MOVABLE |
| `Content/GrandpaNight/Maps/L_TowerNight.umap` | 246 340 | 222 277 | `68d23751935dea0f23807e9216f7ca94cde6c35f490f2a35bc97551a3b07bd0a` | 11 direct lights MOVABLE |

No `Source/`, `Config/`, `Tests/`, `.uproject` or other `Content/` file changed.

---

## 7. Artifacts (`_staging/roadmap/w27/`)

- Scripts: `w27_fix.py`, `run_w27_fix.ps1`, `w27_floor_ablate.py`, `w27_floor_fix.py`,
  `w27_capture.py`, `run_w27_capture.ps1`, `w27_texprobe.py`, `w27_lightprobe.py`,
  `w27_mobility_fix.py`, `run_w27_nullrhi.ps1`, `w27_factory_census.py`,
  `verify/{gap17_probe.py, run_gap17_verify.ps1}`.
- Results: `w27_fix_result.json`, `w27_floor_fix_result.json`, `w27_mobility_fix_result.json`,
  `w27_texprobe_result.json`, `w27_lightprobe_result.json`, `w27_lightprobe_L_*.json`,
  `ablate_L_FactoryNight_latest.json`, `w27_factory_census.json`, `capture_L_*_latest.json`,
  `verify/gap17_probe_result.json`.
- Logs: `*.log` / `*.log.copy` beside each run; `verify/gap17_verify_20261217-161700.log.copy`.
- Frames: `frames/w27_L_*.png` (9 post-mobility frames), `frames/w27ablate_*.png` (8 ablation),
  `frames/before_floorfix/` (3 before), crops `_crop_floor_down.png` / `_crop_park_snow.png`.
- PNG exports: `w27_texprobe_T_Concrete002_Color.png`, `w27_texprobe_T_Concrete002_Rough.png`,
  `w27_texprobe_PreviewShadowIndicator.png`.

## 8. Residuals

- `M_Tower_Glass_Grime` (translucent) remains assigned on the two non-Nanite meshes — the
  incompatibility was the Nanite + translucent combination; disabled Nanite is the fix.
- The Preview-shadows indicator is fixed for the editor and Development builds by removing the
  unbuilt-static-lighting condition; Shipping never drew it (`SHOWFLAG_FIXED_IN_SHIPPING(0)`).
- SkyLights remain STATIONARY (not `ULightComponent`; they do not draw the indicator). No lighting
  build exists or is needed for the movable direct lights.
- Owner-gated items unchanged: P1-8 D1–D7, R2 human listen, P1-5 AAA rulings, Q9, P1-10 Phase 2
  voice lines, P1-7 conformance look, GAP-21 EyeEmissive, GAP-16, GAP-20, GAP-22.
