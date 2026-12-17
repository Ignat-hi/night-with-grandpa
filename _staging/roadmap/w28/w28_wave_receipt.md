# w28 wave receipt — P2 rotator-liveness re-reads + mining-claim resolution (2026-12-17)

Branch `main`, base HEAD `2ca559c` (the w27 wave commit). **No `Source/`, `Config/` or
`Content/` change**: the build and suite counts of record stay the w25 numbers **407 / 406 / 1**
(`-nullrhi`) and **414 / 413 / 1** (RHI), MISSING 0 — nothing was rebuilt.

This wave ran two read-only editor probes (each its own bounded nullrhi launch, one at a time)
and resolved four stale claims from `_staging/roadmap/mining_opencode_2026-12-09.md`.

## 0. Closed / resolved

| Item | Before | Now (measured 2026-12-17) |
|---|---|---|
| P2 "Factory rotator map not re-run after the tuple fix" | open since the w33 live fix (2026-10-17); the prepared probe had never run | ✅ **PASS** — `factory_rotator_probe.json` (106 557 B, sha256 `08e0f31e…`), pid 6648: actors 227, sm 196, spotlights 6, task 6/6, AAA sm 109/109, bounds 196/196, suspects 1 (`SM_FactoryFloor` = the w27 floor flip), errors 0 |
| P2 "Tower 13-rotator fix under strict 5.9 liveness" | no post-5.9 re-read exists (cold verify is 5.8-era) | ✅ **PASS** — `w28_tower_rot_probe.json` (11 816 B, sha256 `3b278247…`), pid 15748: 13/13 expected rot+loc match `w42_tower_fix_plan.json` `new` at drot 0.0000 / dloc 0.0000; 77 sm actors, 0 nontarget tilt, 0 removed, 0 added |
| mining R2 (`w6_home_fix.py:108` positional `Rotator`) | "line still reads that way on disk" | **already fixed** in `6899209` (2026-10-13): keyword form `Rotator(roll=rot0.roll, pitch=rot0.pitch, yaw=rot0.yaw)`; live HomeDawn threat rot verified roll 0 / pitch 0 / yaw −50.8 (w27 verify) |
| mining R3 (`ingest_gap_props.py:1245` `Rotator(0.0, r['yaw'], 0.0)`) | "whether that template was executed against L_FactoryNight is unverified" | **already fixed** in `6899209`: `Rotator(roll=0.0, pitch=0.0, yaw=r['yaw'])`; the emitted table targets **park foliage** (`PLAN = FOLIAGE/park_plan.json`, spawn under `/Game/Art/Park/Foliage/`), not the factory; park live census 314 scanned / 1 nonzero pitch-or-roll = `Moonlight` (w27 verify) — no yaw-in-pitch actor exists |
| mining R4 (`w8_cloth_spawn.py:72` `Rotator(*rot)`) | "unpacked tuple whose order is unknown" | **already fixed** in `7203739` (w19 gate): `Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2])`; callers pass `(roll,pitch,yaw)` (test sun `(0.0, -28.0, 38.0)`, comment `47e974c`) |
| mining R9 (AGENTS §2.5 "27-actor incident UNEXPLAINED") | stale wording claimed | **already carries the `a2c685c` resolution** (`AGENTS.md:720`; the zeroing wording is refuted there) |
| docs truth: known-false-claims §43 | "every hearing boundary stays UNVERIFIED until a clean run exists" (w24 state) | updated: GAP-19 attempt 16 PASS (w26) certified the hearing boundaries in PIE; what remains unproven is only `Stalk` from a real player footstep in a packaged build |
| docs truth: ROADMAP P2 AI bullet | said §43 "still carries the old wording (another lane's file, not edited here)" | updated to the certified state (GAP-19 attempt 16) |

## 1. Factory rotator probe — P2-16 closed (first run of the prepared probe)

Script: `_staging/roadmap/editor/factory_rotator_probe.py` (prepared 2026-12-07, 31 229 B;
unchanged). Read-only; `py_compile` OK; `--dry` gate 1 PASS (150 cases, worst error
0.000000000 cm).

**Attempt 1 — tooling failure, nothing probed.** Launched through the canonical
`_staging/run_pyscript.ps1` (`UnrealEditor-Cmd.exe`, no `-DDC` flag): exit 3 after 33.3 s, log
`_staging/roadmap/w28/factory_rotator_probe_run.log`, copy
`_staging/pyscript_factory_rotator_probe.log.copy` (143 501 B). The editor died at boot:
`ZenServer` at `[::1]:8558` unreachable after its 30 s readiness wait, then
`Fatal error: … DerivedDataCacheFactory.cpp [Line: 357] Unable to use cache graph 'Installed'
because it has no writable nodes available` — no Python ran, no JSON written. Fix: the w28
runner below carries the same `-DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,
EnterprisePak,InstalledLocal)` argument as the w27 runner.

Runner: `_staging/roadmap/w28/run_w28_nullrhi.ps1` (adapted copy of
`_staging/roadmap/w27/run_w27_nullrhi.ps1`: `UnrealEditor.exe -unattended -nopause -nosplash
-log -NoLiveCoding -ForceEnablePython -ExecutePythonScript=<py> -nullrhi -DDC=(…) -abslog=…`,
kill → re-arm PackageRestoreData → poll the log tail for the marker → copy the log with a
bounded retry → kill → prove `alive=0` → print the probe lines and the JSON verdict).

**Attempt 2 — PASS.** editor pid 6648; run log
`_staging/roadmap/w28/factory_rotator_probe_run2.log`; log copy
`_staging/pyscript_factory_rotator_probe.log.20261217-172513.copy`; verdict line
`[2026.12.17-12.25.04:664][  2]LogPython: [FROTP] VERDICT PASS`; error-ish lines 0; editor
alive=0. Result JSON `_staging/roadmap/factory_rotator_probe.json` — **106 557 B, sha256
`08e0f31e0874659bf5f08a8a8d6690783dc8e6e60a4996cc844a4cc9cf23479e`**.

Map identity (three ways, all `L_FactoryNight`): `way1_level_package
'/Game/GrandpaNight/Maps/L_FactoryNight'`, `way2_world_name 'L_FactoryNight'`, way3 engine log
`Cmd: MAP LOAD FILE="../../../../../GNight/Content/GrandpaNight/Maps/L_FactoryNight.umap" …`.

Census (full enumeration, `get_all_level_actors`): **actors 227**, class histogram
`PlayerStart 2, PointLight 11, DirectionalLight 2, SkyAtmosphere 1, SkyLight 1,
ExponentialHeightFog 1, StaticMeshActor 196, TargetPoint 1, NavMeshBoundsVolume 1,
PostProcessVolume 1, RecastNavMesh 1, AudioVolume 2, SpotLight 6, BP_Threat_C 1`.

| Gate | Result |
|---|---|
| A — `AAA_Task_*` SpotLights vs `(roll, pitch, yaw) = (0, −62, 18)` | **6 ok / 0 bad / 0 missing**: `AAA_Task_00..05` each `rot_rpy = [-0.0, -62.0, 18.0]`, delta_max 0.0; loc z 1502.808 for all six (pairs: 00 (0,−4600), 01 (−2600,−2600), 02 (1400,−1400), 03 (−2600,2600), 04 (1400,1200), 05 (2600,2600)); `bug_fingerprint false` on all |
| A (meshes) — `AAA_*` StaticMeshActors yaw-only per the art table | **109 ok / 0 bad** (roll 0, pitch 0; 0 duplicate labels) |
| B — bounds fit vs closed-form span | **196 ok / 0 bad / 0 unread**; max residual **0.001 cm** (`SM_Barrel_3`), tol 0.5 cm |
| suspects (reported, not a verdict) | **1**: `SM_FactoryFloor` `rot_rpy [90, 0, 0]` fingerprint `TOWER_WALL_BUG`, `bounds_resid_cm 0.0` — this is the **w27 floor flip** (roll −90 → +90, `_staging/roadmap/w27/w27_wave_receipt.md` §2); the 13 `SM_Ceiling_00..12` at roll −90 are the authored ceiling panels and were not flagged |
| errors / notes | **0 / 0** |

Interpretation: the 2026-10-17 live factory state (w33 spotlight fix; art-table tuple
`(0.0, -62.0, 18.0)`) **survived the 5.9 migration and the w27 wave intact** — the six tasked
spotlights carry the authored aim at the fixed z, every script-owned mesh remains yaw-only, and
the rotation/bounds pair agrees to 1 mm across all 196 StaticMeshActors. The P2 row is closed.

## 2. Tower 13-rotator post-5.9 liveness re-read — P2 row closed

New read-only probe: `_staging/roadmap/w28/w28_tower_rot_probe.py`. Loads `L_TowerNight` once
(three-way map assertion), enumerates every actor, compares the 13 wall-turn labels with
`_staging/w42_tower_fix_plan.json` `new` (the absolute target the W43 fix wrote) at tol 0.01 deg
/ 0.1 cm, and checks every non-plan StaticMeshActor is yaw-only.

**Attempt 1 (pid 17552) — probe expectation bug, not a map defect.** The first draft compared
live rotations against `_staging/w42_tower_rot_census.json`'s `rot` field; that census is the
**pre-fix** state by construction (it is the census that found the bug: roll=±90). The live read
`[0, ±90, 0]` was the correct post-fix state, so 13/13 were (falsely) reported bad. Preserved:
`w28_tower_rot_probe_run1_wrongexpect.json`, log copy
`_staging/w28_tower_rot_probe.log.20261217-174159.copy`, run log
`_staging/roadmap/w28/tower_rot_probe_run.log`.

**Attempt 2 (pid 15748) — PASS.** Expectation source switched to `w42_tower_fix_plan.json`
`new` (+ `loc`; scale from the census rows). Run log
`_staging/roadmap/w28/tower_rot_probe_run2.log`; log copy
`_staging/w28_tower_rot_probe.log.20261217-174705.copy`; verdict line
`[2026.12.17-12.46.55:420][  2]LogPython: [W28T] VERDICT PASS`; error-ish lines 0; alive=0.
Result JSON `_staging/roadmap/w28/w28_tower_rot_probe.json` — **11 816 B, sha256
`3b27824715c6ce9e67e142e89670801b1224478716dfd0c6a1a6ddec3f91416f`**.

- Map identity: `way1 '/Game/GrandpaNight/Maps/L_TowerNight'`, `way2 'L_TowerNight'`, way3
  `Cmd: MAP LOAD FILE="…L_TowerNight.umap" …`.
- **actors 108, static_mesh 77**; expected **13 ok / 0 bad / 0 missing**, each drot 0.0000,
  dloc 0.0000, dscale 0.0000: `Tower_Gauge_Z3_a [0,90,0]`, `Tower_Gauge_Z3_b [0,−90,0]`,
  `Tower_Kit_PipeLamp_Z3 [0,−90,0]`, `Tower_Kit_PowerBox [0,90,0]`, `Tower_Kit_UtilBox_Z1
  [0,90,0]`, `Tower_Kit_UtilBox_Z3 [0,−90,0]`, `Tower_Sconce_Z2 [0,−90,0]`, `Tower_Sconce_Z3
  [0,90,0]`, `Tower_Sign_Z3 [0,−90,0]`, `Tower_Valve_Z3_a [0,90,0]`, `Tower_Valve_Z3_b
  [0,−90,0]`, `Tower_Valve_Z3_c [0,90,180]`, `Tower_Vent_Z2 [0,90,0]`.
- **nontarget_tilt 0** (all 64 other StaticMeshActors yaw-only), **census_removed 0**, **added
  0**, errors 0.
- The same run also proves the post-fix state is unchanged by the w27 mobility pass (lights
  only) and by the 5.9 re-save (`ce1fa9e`). The P2 row is closed.

## 3. Mining-claim resolution (R2, R3, R4, R9) — all four were already closed in the tree

Source: `_staging/roadmap/mining_opencode_2026-12-09.md` §2 (rows R2/R3/R4/R9; the file says
"NEW-OPEN"). Re-read from the working tree and `git show`:

- **R2** — `_staging/w6_home_fix.py:108` now `unreal.Rotator(roll=rot0.roll, pitch=rot0.pitch,
  yaw=rot0.yaw)` (`git show 6899209`: `- … Rotator(rot0.pitch, rot0.yaw, rot0.roll)` →
  keyword form, 2026-10-13). Current live state: w27 verify `home_threat` = `BP_Threat_C_0`
  roll 0 / pitch 0 / yaw −50.8, `mis_rotated False`.
- **R3** — `_staging/build/ingest_gap_props.py:1245` now
  `unreal.Rotator(roll=0.0, pitch=0.0, yaw=r['yaw'])` (`git show 6899209`). The emitted
  placement table reads `PLAN = FOLIAGE/park_plan.json` (line 173) and spawns under
  `/Game/Art/Park/Foliage/` with `spawn_actor_from_class(StaticMeshActor, loc, rot)` and
  `set_actor_rotation(rot, False)`; it does not save. It is a **park foliage** table, not a
  factory one. The park's live rotation census (w27 verify `park_rotators`, 314 scanned,
  `nonzero_pitch_or_roll_count 1` = `Moonlight` pitch −50) shows no yaw-in-pitch actor.
- **R4** — `_staging/build/w8_cloth_spawn.py:74` now
  `unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2])` (keyword form landed in `7203739`,
  w19 gate; test sun tuple `(0.0, -28.0, 38.0)` with the convention comment from `47e974c`).
- **R9** — `AGENTS.md:720` already carries the `a2c685c` resolution ("the zeroing wording is
  superseded … scale 1, not zeroed"); no "UNEXPLAINED" wording remains for the incident.

## 4. Docs updated

- `docs/ROADMAP.md`: header banner w28 line; §0 sentence; §4 P2 — the three P2 bullets (Tower
  13-rotator, AI bullet, Factory rotator) rewritten to the closed/certified state; §5 wave
  plan W28 row; §7 source-report row; §8 decisions row.
- `docs/topic/known-false-claims.md` §43: heading + findings summary + item 2 rewritten for the
  w26 GAP-19 PIE certification (attempt 16: `PASS arms=11 …`, walk reach 1650 cm bracket
  1625/1675, sprint 4950 bracket 4925/4975, crouch 742.5 Wander, blocked 5/5 of 35/123
  bearings → no occlusion R-A); item 1 keeps the one remaining gap — `Stalk` from a real
  player's footstep in a packaged build — and records the PIE walk→Stalk measurement (M1/M5).
- `AGENTS.md`: w28 folded block (no Source change; counts stand).
- `README.md`, `BUILD_REPORT.md`: w28 paragraph / session record.
- `_staging/roadmap/INDEX.md`: §10 w28 entries.

## 5. Artifacts (this wave)

| File | Bytes | sha256 (16) | Role |
|---|---:|---|---|
| `_staging/roadmap/w28/run_w28_nullrhi.ps1` | (new) | | bounded nullrhi runner (w27 rails + `-DDC=`) |
| `_staging/roadmap/w28/w28_tower_rot_probe.py` | (new) | | read-only tower 13-rotator probe |
| `_staging/roadmap/w28/factory_rotator_probe_run.log` | (attempt 1, DDC fail) | | run_pyscript attempt log |
| `_staging/pyscript_factory_rotator_probe.log.copy` | 143 501 | | attempt-1 log copy |
| `_staging/roadmap/w28/factory_rotator_probe_run2.log` | | | attempt-2 runner log (pid 6648) |
| `_staging/pyscript_factory_rotator_probe.log.20261217-172513.copy` | | | attempt-2 log copy |
| `_staging/roadmap/factory_rotator_probe.json` | 106 557 | `08e0f31e0874659b` | **run result PASS** |
| `_staging/roadmap/w28/tower_rot_probe_run.log` | | | attempt-1 runner log (pid 17552) |
| `_staging/roadmap/w28/w28_tower_rot_probe_run1_wrongexpect.json` | | | attempt-1 JSON (wrong expectation) |
| `_staging/w28_tower_rot_probe.log.20261217-174159.copy` | | | attempt-1 log copy |
| `_staging/roadmap/w28/tower_rot_probe_run2.log` | | | attempt-2 runner log (pid 15748) |
| `_staging/w28_tower_rot_probe.log.20261217-174705.copy` | | | attempt-2 log copy |
| `_staging/roadmap/w28/w28_tower_rot_probe.json` | 11 816 | `3b27824715c6ce9e` | **run result PASS** |

## 6. Residuals

- No `Source/`/`Config/`/`Content/` change — the w25 build + suite counts stand; nothing was
  rebuilt or re-run.
- Owner-gated items unchanged: P1-8 D1–D7, R2 human listen, P1-5 AAA rulings, Q9, P1-10
  Phase 2 voice lines, P1-7 conformance look, GAP-16, GAP-20, GAP-21, GAP-22 (ask-eyes,
  owner-deprioritized), GAP-18 provenance waivers.
- Remaining non-owner P2 notes left as-is: cloth byte determinism (low), cloth runtime
  write-backs after w98 (`UNVERIFIED`), REPL pid 35532 (`UNVERIFIED`), footsteps StandingWater
  WAVs not imported, `WoodPlank` surface recipe absent, UI toggle scoreboard hardware rows,
  `Stalk` on a real player footstep in a packaged build.
- `run_pyscript.ps1` cannot launch the editor on this host as-is (no `-DDC=` flag; DDC graph
  'Installed' fatal after ZenServer unreachable). Use the w27/w28 nullrhi runners instead; the
  script itself was not edited in this wave.
