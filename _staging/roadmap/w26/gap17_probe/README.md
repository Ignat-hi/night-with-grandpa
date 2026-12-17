# w26 GAP-17 residual probe (`gap17_probe`)

Read-only Unreal Editor 5.9 Python probe, one editor session, one JSON result.
Authored for the GAP-17 items left open by
`_staging/roadmap/w24/audits/gap17_warning_triage.md`,
`_staging/roadmap/w25/w25_level_frames_verdicts.md` §4, and
`_staging/roadmap/w19_editor_receipt.md`.

## Files

| file | role |
|---|---|
| `gap17_probe.py` | the probe itself (`-ExecutePythonScript`, synchronous, read-only) |
| `run_gap17_probe.ps1` | pwsh 7 wrapper: preconditions → kill zombies → re-arm autosave restore → launch → poll → copy log → kill → prove `alive=0` → exit 0/1/2 |
| `gap17_probe_result.json` | **produced by a run** (not present until the wrapper has run) |
| `gap17_probe_<stamp>.log.copy` | **produced by a run**: copy of the editor log, taken after the editor is dead |
| `gap17_probe.log` | live editor `-abslog` while the run is in progress (removed at the next launch) |

The probe never calls a save API, never modifies an actor or an asset, and writes
nothing except `gap17_probe_result.json` beside itself.

## How to run (orchestrator only)

> **WARNING — the wrapper kills every `UnrealEditor` / `UnrealEditor-Cmd` process on
> the machine before launching (the `run_gap19.ps1` precondition shape). Do NOT run
> it while the GAP-19 lane or any other editor lane is live.**

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File "E:\GNight\_staging\roadmap\w26\gap17_probe\run_gap17_probe.ps1"
```

Optional: `-TimeoutSeconds 900` (default), `-Log <path>` (default
`E:\GNight\_staging\roadmap\w26\gap17_probe\gap17_probe.log`).

Exit codes: `0` = `DONE ok=1`, JSON exists, editor `alive=0`; `1` = did not finish /
`ok=0` / JSON missing / editor survived; `2` = precondition failure (missing
exe/project/script, marker contract absent from the script source, or an editor
survived the zombie kill).

No build, no UBT, no lint, no `Source/`, `Config/` or `Content/` edit.

### Launch flags and why (load-bearing on this host)

`UnrealEditor.exe "E:\GNight\NightWithGrandpa.uproject" -unattended -nopause -nosplash -log -NoLiveCoding -ForceEnablePython -ExecutePythonScript=E:/GNight/_staging/roadmap/w26/gap17_probe/gap17_probe.py -nullrhi -DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal) -abslog=<log>`

- `-unattended` — skips the "Target Upgrade Required" modal (`LaunchEngineLoop.cpp:6743`).
- `-nopause`, `-NoLiveCoding`, `-nosplash`, `-ForceEnablePython` — standard on this host.
- `-ExecutePythonScript=<py>` — the w23 `file` route: the editor runs the script
  synchronously and quits when it ends (`EditorPythonExecuter.cpp:71-78`). The probe
  registers no slate callback and no keep-alive.
- `-nullrhi` — data probe, no render device needed (w23 probe stages use `rhi=$false`).
- `-DDC=(...InstalledLocal)` — **load-bearing here**: the IPv6 loopback stack is down
  (`ping -6 ::1` → General failure) and the engine's Zen endpoint is hardcoded to
  `[::1]`, so the default `Installed` DDC graph dies ~60 s in at
  `DerivedDataCacheFactory.cpp:357` "no writable nodes available"
  (`_staging/roadmap/w24/gap19/gap19_pie_20261210-204157.log.copy:1511`). Same value
  as `w19_run.ps1:77` / `w23_run.ps1:92` / `run_gap19.ps1:94`.
- `EditorStartupMap` is `L_ParkNight` (`Config/DefaultEngine.ini:3`), so the park is
  already current at boot and is **not reloaded**. `L_FactoryNight` and `L_HomeDawn`
  are loaded once each with `unreal.EditorLoadingAndSavingUtils.load_map(path)`
  (same call as `w23/editor/park_census_w23.py:912`), never back-and-forth.

## What it measures

Five steps, each wrapped (`run_step`) so a failure records the exception line and
full traceback into `errors` and the run continues with the remaining steps:

1. **`park_rotators`** — `L_ParkNight`: `all_level_actors` census; `scanned` count;
   every actor with non-zero pitch or roll (`abs(deg) > 0.01`), with label / name /
   class / rotation; `PlayerStart_0` and `PlayerStart_1` labels, locations, rotations.
   Replaces the w19 "park rotator scan vacuous (scanned=0)".
2. **`materials_nanite`** — loads `/Game/Art/LevelMats/M_Tower_Glass_Grime` and reads
   `blend_mode`, `shading_model`, `two_sided`; loads
   `/Game/Art/PH_Props/SM_industrial_wall_lamp` and
   `/Game/Art/PH_Industrial/SM_modular_factory_facade` and reads their
   `nanite_settings` (`enabled` + the other readable fields), their `static_materials`
   slot list, and which slot index holds `M_Tower_Glass_Grime`.
3. **`factory_floor`** — `L_FactoryNight`: PlayerStarts (label / location / rotation);
   every StaticMeshActor with bounds. Candidate floor actors are those whose mesh
   asset path contains `floor` or `ground`, OR whose label/name contains
   `floor`/`ground`, OR whose world bounds are wide and thin
   (`span_x > 1000`, `span_y > 1000`, `span_z < 100` cm) and sit near/below a
   PlayerStart (XY inside the AABB expanded by 500 cm and `aabb_max.z <= player.z +
   250` cm). Per candidate: label, name, class/class path, mesh asset path and
   object path, actor location/rotation/scale, component class/name/mobility, world
   bounds, **mesh `static_materials` slots** (slot name + material path), **component
   `override_materials`** (index + material path or null), and a derived
   `effective_materials` row per slot with its `source`.
4. **`factory_lights`** — `L_FactoryNight`: every actor whose label starts
   `AAA_Task_` (expected `AAA_Task_00..05`); location, rotation (roll/pitch/yaw),
   scale; each light component's `intensity`, `attenuation_radius`,
   `inner_cone_angle`, `outer_cone_angle`, `light_color` (str + r/g/b/a),
   `temperature`, `use_temperature`, `cast_shadows`, `mobility`.
   `missing_expected_labels` lists any of the six not found.
5. **`home_threat`** — `L_HomeDawn`: every actor whose label, name, class or class
   path contains `threat` (case-insensitive); label, name, class/class path,
   location, rotation (roll/pitch/yaw), scale; computed
   `yaw_delta_vs_intent_stage_deg` against `intent_stage_yaw_deg = -50.8`,
   `mis_rotated = |delta| > 10.0`, and `yaw_delta_vs_w6_pawn_facing_deg`
   (derived pawn-facing yaw `atan2(400-1197, 700-624)` = `-84.55°`).

### Map identity — three independent asserts per map

For `L_ParkNight`, `L_FactoryNight`, `L_HomeDawn`; stored under `maps.<Map>`:

| field | what it is |
|---|---|
| `way1_current_level_path` / `way1_short` | `LevelEditorSubsystem.get_current_level().get_path_name()` |
| `way2_get_current_level_name` / `way2_short` | `GameplayStatics.get_current_level_name(world, False)` — documented wrapper for `World->GetMapName` |
| `way2b_world_has_get_map_name` / `way2b_world_get_map_name` / `way2b_note` | direct `world.get_map_name()` **probed** (expected `False`: `UWorld::GetMapName` is not a UFUNCTION in UE 5.9, `World.h:3014`) |
| `way3_world_name`, `way3_world_path` / `way3_world_path_short` | the editor world's own `get_name()` / `get_path_name()` |
| `load_form`, `reloaded`, `map_before`, `load_returned_path` | whether a `load_map` ran and what it returned |
| `checks`, `all_ok`, `map_name_assert` | agreement per way; `map_name_assert` is the map name only when `all_ok`, else `null` |

If `all_ok` is false the section records the failed checks and is **not measured**
(it never reports data about an unverified world).

## Output JSON — top level

| field | meaning |
|---|---|
| `probe_version` | `w26-gap17-1` |
| `editor_pid` | `os.getpid()` of the editor process |
| `started_utc`, `finished_utc` | UTC ISO timestamps |
| `engine_version`, `command_line`, `rhi_mode` | from `unreal.SystemLibrary`; `rhi_mode` is `nullrhi` when `-nullrhi` is on the command line |
| `maps` | identity records per map (above) |
| `steps.<step>` | `{ok, error_count}` (plus `traceback` on an exception escaping the step) |
| `park_rotators`, `materials_nanite`, `factory_floor`, `factory_lights`, `home_threat` | the five section objects, each with its own `errors` list and `ok` |
| `errors` | flat list of every error string, prefixed with its step |
| `meta_errors` | failures of the optional metadata reads (`engine_version`, `command_line` fallback to `sys.argv`); they do not change `verdict` |
| `all_maps_identity_ok` | every map's `all_ok` |
| `verdict` | `PASS` (no errors, every map identity ok), `PARTIAL` (errors non-empty but at least one step completed), `FAIL` (nothing completed / fatal) |
| `ok` | `1` iff `verdict == "PASS"` |

`sections.ok` is `len(section.errors) == 0` — a section with any recorded read error
is `PARTIAL` and its error strings say which property failed. Exceptions are never
swallowed silently.

Log lines in the editor `-abslog`: `[w26] GAP17PROBE ...` progress lines, then
`[w26] GAP17PROBE VERDICT ...`, then the literal final line
`[w26] GAP17PROBE DONE ok=<0|1> json=... verdict=... errors=N`.
The wrapper's marker is `[w26] GAP17PROBE DONE`; the wrapper prints all
`[w26] GAP17PROBE` lines from the **copy** and parses the JSON into a summary.

## What each field decides

### `factory_floor` → why the Factory floor reads flat grey

- A candidate's **`effective_materials`** is what is actually bound:
  `component_override` wins over `mesh_slot`. `is_engine_material` is true when the
  path starts `/Engine/`; `is_empty_or_null` when nothing is bound.
  - effective material is `/Engine/...`, `null`, or `source` is `none` /
    `component_override_null` / `mesh_slot_null` → the floor is drawn with the engine
    default (grey grid / grey) — **a binding defect, not a lighting/look value**.
  - effective material is a real `/Game/...` material → the floor IS bound; the flat
    grey look comes from that material's own values (base colour / roughness /
    lacking texture) and/or the lighting, not from an unbound slot.
  - a non-null **`override_materials`** entry overrides the mesh's slot — this is the
    part an asset-only audit cannot see (`author_factory_materials.py` records that
    the floor "demonstrably has" overrides; w17's `affected_engine=6` was never tied
    to a floor actor).
- `mesh_materials` lists the mesh asset's own slots (shared by every instance of the
  mesh); `override_materials` is per-actor. Compare the two to tell "wrong asset
  material" from "per-actor override".
- `reasons` says which criterion admitted the actor: `mesh_path_floor_ground`,
  `label_or_name_floor_ground`, `wide_thin_xy_bounds_near_below_playerstart`.
  `wide_thin` / `near_below_playerstart` / `playerstart_proximity` show the geometry
  measurement, so a floor-like giant mesh without "floor" in its name still appears
  if it is wide+thin and under the player start.
- `actor_location` / `actor_rotation` / `actor_scale` / `bounds` expose a scaled or
  rotated floor as the source of a stretched/odd surface.
- No candidates at all → no actor met the declared criteria (the criteria are printed
  in `criteria`); look at `scanned_actors` / `static_mesh_actors` to confirm the
  census ran.

### `materials_nanite` → the 38 × `LogStaticMesh` `M_Tower_Glass_Grime` warnings

- `material.blend_mode` / `blend_mode_name` — the warning text names
  `BLEND_TranslucentGreyTransmittance`; a name containing `TRANSLUCENT` (or the
  matching enum int) confirms the material is translucent.
- `material.two_sided`, `material.shading_model` — context for the material.
- Per mesh: `nanite.enabled` (`true` = Nanite enabled, the precondition of the
  warning), `nanite.route` (`StaticMeshEditorSubsystem.get_nanite_settings` or the
  `mesh.get_editor_property("nanite_settings")` fallback), `nanite.fields` (every
  other readable Nanite field) and `nanite.fields_missing` (optional field names
  that did not resolve — context only, not an error).
- `grime_slot_indices` — the `static_materials` slot index(es) holding
  `M_Tower_Glass_Grime`; `materials[].slot_name` says which slot by name.
- Decision: `nanite.enabled == true` **and** `grime_slot_indices` non-empty **and**
  translucent → the warning is a real incompatibility (Nanite supports opaque/masked
  only) and the fix is either disabling Nanite on the mesh, changing the material to
  masked/opaque, or replacing the slot material. If `nanite.enabled == false`, the
  warning cannot be about these two meshes' Nanite path as loaded today (re-check
  which asset the log line came from).

### `factory_lights` → is pitch −62° intentional?

- `rotation.pitch` negative aims **down** (positive looks up). `pitch ≈ -62` with the
  light above the floor is a deliberate downward aim; compare against
  `art_pass_factory_v2.py`'s authored `(roll 0, pitch -62, yaw 18)`, `intensity 900`,
  `attenuation_radius 1400`, `inner_cone_angle 22`, `outer_cone_angle 46`,
  `temperature 2400`, `use_temperature true`, `cast_shadows true`.
- `location` against the task area shows whether the spot actually covers the floor
  patch it is meant to light.
- `missing_expected_labels` non-empty → one of `AAA_Task_00..05` is not in the level
  under that label (search by name/class in `factory_floor`/`lights` or the census).
- `read_errors` per component names any property that did not resolve.

### `home_threat` → `BP_Threat_C_0` rotation

- `threat_actors[]`: `rotation` (`roll`, `pitch`, `yaw`), `scale`, `location`.
- `yaw_delta_vs_intent_stage_deg`: signed `yaw - (-50.8)` in [−180, 180].
  `mis_rotated == true` when `|delta| > 10.0` — the w19 finding was yaw 180 (and
  roll 180), i.e. delta ≈ −129.2°, `mis_rotated = true`.
- `yaw_delta_vs_w6_pawn_facing_deg`: yaw against the derived pawn-facing direction
  from the W6 anchor `(624, 1197)` toward the W6 pawn `(700, 400)` (−84.55°); shows
  which way the actor actually faces relative to the stage/pawn.
- `w6_anchor`, `w6_pawn`, `stage_mark`, `intent_stage_yaw_deg`, `stage_yaw_tol_deg`
  are echoed so the arithmetic is reproducible from the JSON alone.
- `matched_count == 0` → no actor's label/name/class contains "threat" on this map
  (look at `scanned_actors`).

### `park_rotators` → replace the vacuous w19 scan

- `scanned > 0` proves the census instrument enumerated actors this time (w19's
  `scanned=0` was vacuous). `actor_source` names the API that worked
  (`EditorActorSubsystem.get_all_level_actors` preferred, `EditorLevelLibrary`
  fallback).
- `nonzero_pitch_or_roll_count == 0` → no park actor is pitched/rolled beyond
  `rot_eps_deg` (0.01°): the park needs no rotation fix. Non-zero rows list the
  offending actors (`name`, `label`, `class`, `rotation`, which of pitch/roll is
  non-zero).
- `playerstart_0` / `playerstart_1`: label, name, class, location, rotation of the
  two PlayerStarts (and `playerstarts` lists every PlayerStart-class actor found).

## API forms — verified against UE 5.9 source or existing repo scripts

- `EditorLoadingAndSavingUtils.load_map(path)` — BlueprintCallable, returns `UWorld*`
  (`FileHelpers.h:63-64`); used at `park_census_w23.py:912`.
- `UnrealEditorSubsystem.get_editor_world()` and
  `GameplayStatics.get_current_level_name(world)` — `park_census_w23.py:512-528`;
  `LevelEditorSubsystem.get_current_level().get_path_name()` —
  `_staging/roadmap/w10a/level_probe.py:123`; `SystemLibrary.get_engine_version()` /
  `get_command_line()` — `park_census_w23.py:899-903`.
- `get_all_level_actors` — `EditorActorSubsystem.h:167-168`; fallback
  `EditorLevelLibrary.get_all_level_actors`.
- Actor reads: `get_actor_location` / `get_actor_rotation` / `get_actor_scale3d` /
  `get_actor_bounds(False)` / `get_actor_label` / `get_name`
  (`park_census_w23.py:275-365`).
- Static mesh via component: `AStaticMeshActor::StaticMeshComponent` →
  `UStaticMeshComponent::StaticMesh` (`StaticMeshActor.h:26-27`, `:135-136`);
  mesh bounds via `mesh.get_bounds()` (`origin` / `box_extent`) — no `bounds` property
  (`probe_actor_slots.py:221-229`).
- `mesh.get_editor_property("static_materials")` → `FStaticMaterial`
  (`material_slot_name`, `material_interface`); `comp.get_editor_property(
  "override_materials")` → list of `MaterialInterface` or `None`
  (`probe_actor_slots.py:231-254`); `comp.get_editor_property("mobility")`.
- Material `blend_mode` / `shading_model` / `two_sided` — `w300_material.py:158-160`.
- Light: `actor.get_components_by_class(unreal.SpotLightComponent)` first
  (`art_pass_factory_v2.py:1681-1711`), then `LightComponent` class, then property
  fallbacks (`spotlight_component` / `spot_light_component` / `point_light_component`
  / `light_component`); property names `intensity`, `attenuation_radius`,
  `inner_cone_angle`, `outer_cone_angle`, `temperature`, `use_temperature`,
  `cast_shadows` are the exact names `art_pass_factory_v2.py:1771-1775` set;
  `light_color` is `LightComponentBase.h:40-41`; `unreal.Color` `.r/.g/.b/.a`.
- Nanite: `UStaticMeshEditorSubsystem::GetNaniteSettings` is a BlueprintPure
  UFUNCTION (`StaticMeshEditorSubsystem.h:216-217`, class `:24-25`), called as
  `unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).get_nanite_settings(
  mesh)` (`_staging/meshmat_report.json:694`); fallback
  `mesh.get_editor_property("nanite_settings")` (`StaticMesh.h:762-765`).
  `FMeshNaniteSettings` fields: `EngineTypes.h:3289-3392`; Python names come from
  `PyGenUtil.cpp:2582-2612` (`bEnabled` → `enabled`).
- Asset load: `EditorAssetLibrary.load_asset(path)` fallback `unreal.load_asset(path)`.

### Python property names NOT verified against existing repo code

These were derived from headers + the Pythonizer, and the probe reads them through
candidate lists where practical (a miss is recorded in the section's `errors`, never
silently skipped):

- `nanite_settings` sub-fields other than `enabled`: `explicit_tangents`, `lerp_uvs`
  (candidates `lerp_uvs` / `lerp_u_vs`), `separable`, `voxel_ndf`, `voxel_opacity`,
  `shape_preservation`, `position_precision`, `normal_precision`,
  `tangent_precision`, `bone_weight_precision`, `target_minimum_residency_in_kb`,
  `keep_percent_triangles`, `trim_relative_error`, `generate_fallback`,
  `fallback_target`, `fallback_percent_triangles`, `fallback_relative_error`,
  `max_edge_length_factor`, `num_rays`, `voxel_level`, `ray_back_up`,
  `displacement_uv_channel`. (`enabled` itself is verified from `bEnabled` +
  `PythonizePropertyName`; the rest are optional context.)
- `unreal.StaticMeshEditorSubsystem` as the subsystem class name and
  `get_nanite_settings` as its method: confirmed from the engine header and from
  `meshmat_report.json:694`'s method list; not confirmed to have been called in a
  repo script. Fallback path is the `nanite_settings` property.
- `light_color` is read as `LightComponentBase.h:40-41`'s reflected property name
  (not previously read in a repo script); a miss is recorded per component in
  `read_errors`.
- `mesh.get_bounds()` returning `BoxSphereBounds` with `origin` / `box_extent` is
  not read directly by the probe — world bounds come from `actor.get_actor_bounds(False)`
  (proven form).

## Known limits

- `L_ParkNight` is the EditorStartupMap, so it is checked **without** a reload; the
  `load_return_path` check is `null` for it and true/false for the two loaded maps.
- The park census is a point-in-time read of the editor world; it does not enter PIE.
- The probe does not decide anything by itself: every verdict on the GAP-17 items is
  read from the JSON by the orchestrator (see "What each field decides").
