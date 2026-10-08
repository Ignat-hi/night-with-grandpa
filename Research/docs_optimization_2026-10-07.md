# Docs optimization — supersession index and pointer correction — 2026-10-07

**Lane:** DOCS KEEPER. **Files owned:** `AGENTS.md`, `docs/topic/**`, `docs/*.md`, and this file.
**Never touched:** `GDD.md`, `AUDIO_SOURCES.md`, `BUILD_REPORT.md`, `README.md` — dirty foreign lanes.

**HEAD at the start of this lane:** `a284cc8`. **No commit was made by this lane.** No `git add -A`.

**Method.** Every line number in this file was produced by a command run in this session, using
`[System.IO.File]::ReadAllLines` and counting **line hits**. No `Measure-Object -Line` (it skips
blank lines), no `Select-String -AllMatches .Matches.Count` (it returns empty on a present string).
Every zero reported below is preceded by a positive control **in this file**.

**Instrument proof, run before any count below was believed** (§0.2).

---

## 0. Baseline, measured this session

### 0.1 The numbers this lane verified, with the command that produced each

| Fact | Value | Instrument |
|---|---|---|
| HEAD | `a284cc8294c38914395be08678d7788bd083f7eb` | `git rev-parse HEAD` |
| `Config\DefaultEngine.ini` length | **919** | `ReadAllLines(...).Count` |
| `.gitignore` length | **189** | `ReadAllLines(...).Count` |
| `*.png` blanket ignore | **line 143** | `ReadAllLines`, control: `*.obj` found at some line |
| `AGENTS.md` length at lane start | **835** (HEAD copy: 796) | `ReadAllLines` |
| `docs/topic/` file count | **9** | `Get-ChildItem` |
| `Research/*.md` total | **344** (146 dated `_2026-10-*`, 45 undated) | `Get-ChildItem` |
| Engine source | **PRESENT** at `C:\Users\Ignat\UE5.8\UE_5.8` | `Test-Path` → `True` |
| `Content/**/*.uasset` | **647** (Art 479 · Audio 78 · `Audio_Lossy` 61 · `GN_Character` 22 · `GrandpaNight` 7) | `Get-ChildItem -Recurse` |
| Navmesh pointers | header **`:871`**, `ClearArray` **`:916`**, agents **`:917`**, `bForceRebuildOnLoad` **`:869`**, `RecastNavMesh` header **`:821`**, wrong pair **`:822-823`** | each line printed verbatim, §0.3 |
| `EditorStartupMap` | **line 3** | `ReadAllLines` |
| `AudioMaxChannels=32` | **line 26** | `ReadAllLines` |
| `MaxChannels=32` (quality level) | **line 654** | `ReadAllLines` |
| `bForceRebuildOnLoad=True` | **line 869** | `ReadAllLines` |

### 0.2 The instrument control (quoted before any zero in this file)

`.gitignore` has **189** lines by `ReadAllLines`. Probing for a known-present token on the same file:

| Counter | Result | Verdict |
|---|---|---|
| `[System.IO.File]::ReadAllLines` line hits | `*.png` → **line 143**, and `*.obj` → **1 hit** | ✅ **used for every count here** |
| `Get-Content \| Measure-Object -Line` | would under-count by exactly the blank-line count | ❌ not used |

**This matters because `DefaultEngine.ini` has blank lines**, so a `Measure-Object`-derived length is
not 919 and any offset computed from it would be a coincidence rather than a measurement.

### 0.3 Navmesh pointers, printed verbatim this session

```
821: [/Script/NavigationSystem.RecastNavMesh]
822: AgentRadius=44.000000
823: AgentHeight=192.000000
848: ;       { return bForceRebuildOnLoad || bRequiresInitialRebuild; }
869: bForceRebuildOnLoad=True
871: [/Script/NavigationSystem.NavigationSystemV1]
916: !SupportedAgents=ClearArray
917: +SupportedAgents=(Name="Default",…AgentRadius=44.000000,AgentHeight=192.000000,…)
```

**`:848` is a quoted engine comment, not the setting.** A pointer that lands on a comment in a file
you are about to argue about reads as confirmation, because a grep finds the token. This is the
disease in its purest form and it has now survived two correction rounds.

---

## 1. THE DUPLICATION MAP — five findings, each independently re-derived by 2–4 lanes

> **The stated disease is a wrong pointer. The measured disease is a wrong pointer plus a *finding*
> re-derived four times and filed four times.** Each cluster below has one **authoritative** file and
> 1–3 **superseded** ones that are still on disk and still say the thing that was later corrected.
> A reader who opens the wrong one gets a false premise with no visible retraction next to it.

### 1.1 Navmesh agent root cause — 4 lanes, 1 authoritative

| File | Status | What it is |
|---|---|---|
| `Research/navmesh_agent_cause_2026-10-07.md` | ✅ **AUTHORITATIVE** | The engine-source re-derivation. Defaults were **swapped** (`FallbackAgentRadius=35`, `FallbackAgentHeight=144`); the `.ini` carried them the other way; `+SupportedAgents` sat in the wrong section. |
| `Research/navmesh_extent_reconciliation_2026-10-04.md` | ⚠ adjacent, still valid | Different question (is the factory volume full- or half-extent). Not a duplicate; keep. |
| `Research/navmesh_receipt_invalidation_2026-10-06.md` | ⚠ adjacent, still valid | Different question (does `nav_island_report.txt` describe the shipped map). Not a duplicate; keep. |
| `docs/topic/ai-and-npc.md` §2 | ⚠ **stale pointers** — fixed by this lane | Carried `:816`/`:861`/`:862`/`:814` and `GNThreat.cpp:582`. All wrong; re-pointed here. |
| `docs/topic/known-false-claims.md` §51 + rule 38 | ⚠ **stale pointers** — fixed by this lane | Its own retraction of `:816`/`:861`/`:862` re-introduced them as `:850`/`:895`/`:896`, which are **now also wrong (+21)**. |

### 1.2 FOV full-angle vs half-angle — 4 lanes, 1 authoritative, and the worst inversion in the project

| File | Status | What it is |
|---|---|---|
| `Research/stale_pointer_audit_2026-10-06.md` §3 | ✅ **AUTHORITATIVE** | `UCameraComponent::FieldOfView` is the **FULL** horizontal FOV. `CameraComponent.h:37`; `CameraStackTypes.cpp:331` `HalfXFOV = DegreesToRadians(ViewInfo.FOV / 2.f)`; `:339` `MatrixHalfFOV = ViewInfo.FOV * PI / 360.0f`. Verified this session at `CameraComponent.h:37` (367-line file) — reads *"The horizontal field of view (in degrees) in perspective mode"*. |
| `Research/cutscene_fov_calibration_2026-10-05.md` | ❌ **SUPERSEDED, headline inverted** | Its title claims the 37.5° cone is "refuted by ~2×". It is not: 37.5 is correct and 18.75 is its half. **A 357-line report whose measurements are good and whose conclusion is wrong.** |
| `Research/cs02_camera_path_defect_2026-10-06.md` | ❌ **SUPERSEDED on the FOV half** | Correct subject (the framing defect is a *measurement definition*), inherits the half/full confusion. |
| `Research/green_vs_runtime_2026-10-07.md` | ⚠ adjacent | Fence 4; not a duplicate of the FOV derivation. |

⚠ **The live-tooling consequence was never fixed.** `_staging/build/author_cutscenes.py` carries
`SHOT_HALF_FOV_H = 17.7` at **line 760** (file is **3 938** lines), where the engine's own semantics
give **18.75** with no measurement needed. That file is **not this lane's** and the correction is
recorded here rather than applied.

### 1.3 Cloth `bShouldTick` — 4 files, 1 authoritative

| File | Status | What it is |
|---|---|---|
| `Research/standing_rule_corrections_2026-10-07.md` §3.3 | ✅ **AUTHORITATIVE** | `bShouldTick` **does not exist** in UE 5.8 Chaos Cloth. The real gate is CVar **`p.ClothPhysics`** (`SkeletalMeshComponentPhysics.cpp:59`). Zero proven with a control. |
| `Research/boundary_and_playerstart_websources_2026-10-06.md` | ⚠ **built on the false symbol** (~14 lines) | Its §4 conclusion is right; it reasons about a property that does not exist. |
| `Research/cloth_amplifier_arms_2026-10-06.md` | ⚠ **built on the false symbol** (6 lines) | §6 is an open item against a symbol with no authorable form. |
| `Research/cloth_solver_stability_plan_2026-10-06.md` | ⚠ **built on the false symbol** (3 lines) | `:674`/`:677` use a *local variable* of that name — different thing, and the doc does not say so. |

### 1.4 `pawn_fits` / PlayerStart selection — 4 lanes, 1 authoritative

| File | Status | What it is |
|---|---|---|
| `Research/standing_rule_corrections_2026-10-07.md` §3.1 | ✅ **AUTHORITATIVE** | `AActor::EncroachingBlockingGeometry` **does not exist** — it is `UWorld::` (`World.h:3942`, impl `LevelActor.cpp:1443`). `pawn_fits=0` only **demotes** a start into `OccupiedStartPoints` (`GameModeBase.cpp:1116-1123`). Verified this session: `:1116` `if (!World->EncroachingBlockingGeometry(PawnToFit, ActorLocation, ActorRotation))` → `:1118` `UnOccupiedStartPoints.Add(PlayerStart);`. |
| `Research/playerstart_selection_probe_2026-10-06.md` | ✅ **AUTHORITATIVE (complementary)** | There is **no score**. `ChoosePlayerStart` splits into two buckets by one boolean and picks uniformly at random. `GetPlayerStartRating` does not exist in 5.8. |
| `Research/boundary_and_playerstart_websources_2026-10-06.md` | ⚠ adjacent | Web sources for the same question. |
| `Research/nondeterminism_sweep_2026-10-06.md` | ⚠ adjacent | The consequence: the die roll has come up **both ways on disk**. |

⚠ **The consequence, unmeasured:** because the pick is uniform at random over the non-encroaching
bucket, and the park has two starts of which one is encroaching, the surviving start is
deterministic — **but only because the other one is rejected.** `AGENTS.md`'s old reading, "the
engine rated them and `PlayerStart_1` won", is **wrong in mechanism**; the log string
`"NO PLAYERSTART with positive rating"` is stale engine prose naming a rating deleted years ago.

### 1.5 "The engine source is absent from this machine" — 3 lanes, and it is REFUTED

| File | Status | What it is |
|---|---|---|
| `Research/stale_pointer_audit_2026-10-06.md` §6 | ✅ **AUTHORITATIVE** | `Test-Path C:\Users\Ignat\UE5.8\UE_5.8` → `True`. This is the **highest-cost** pointer error in the project. |
| `Research/navmesh_agent_cause_2026-10-07.md` | ✅ corroborating | Same refutation, arrived at from navmesh defaults. |
| `Research/green_vs_runtime_2026-10-07.md` | ✅ corroborating | Same refutation, third independent lane. |

⛔ **Why this one is not a maintenance cost.** The six wrong navmesh lines are a uniform **+21**,
fully described by a formula, and anyone re-opening them recovers in under a minute. A *false premise
about the world* is different: it survives re-reading the file it is in, it survives re-grepping the
sentence, and it **silently licenses the next lane to skip the check**. It cost a solved problem a
full wave, and it is why a 357-line FOV report exists.

**Rule this yields:** *a pointer that asserts something **about the world** rather than **about a
file** is worth negative, because re-reading cannot falsify it.*

---

## 2. Full inventory of `Research/*_2026-10-*.md` — 146 files

Status key: **A** = authoritative, still the file to cite · **S** = superseded, a later file corrects
it, **the retraction is not adjacent in the superseded file** · **D** = duplicated, the same finding
filed again · **C** = closed/no longer open, keep for provenance · **W** = working note, no verdict.

| # | File | Status | One-line claim set |
|---|---|---|---|
| 1 | `anim_thrash_2026-10-01.md` | C | The 68.97 Idle↔Walk thrash; root cause + patch + test. Fixed `2018c69`. |
| 2 | `antag_face_resolution_2026-10-04.md` | W | `antag_face_4k` dossier, laid out, **not decided**. |
| 3 | `applied_while_refused_2026-10-05.md` | A | A settings row can report `applied=1` while its cvars were refused. |
| 4 | `audio_provenance_script_2026-10-01.md` | S | The script that would have reverted the licence fix. Superseded by #5. |
| 5 | `audio_script_licence_defect_2026-10-04.md` | A | The generator's licence defect, re-derived. |
| 6 | `audio_voice_audit_2026-10-01.md` | C | Audio/voice audit. |
| 7 | `audit_corrections_2026-10-01.md` | C | Two corrections to the 8-lane audit; one stops a future fix. |
| 8 | `boundary_and_playerstart_websources_2026-10-06.md` | D | Boundary + PlayerStart web sources. See §1.3/§1.4. |
| 9 | `build_report_truthpass_2026-10-06.md` | A | `BUILD_REPORT.md` truth pass, lane W11-5. Foreign-lane input. |
| 10 | `build_report_truthpass_2026-10-07.md` | A | Audit of the session's closed commits vs repo evidence. |
| 11 | `chaos_cloth_2026-10-01.md` | C | Cloth hood/cloak Phase A authoring. |
| 12 | `checkerboard_CLOSED_2026-10-02.md` | C | Checkerboard closed at the material level: 38/38 compile. |
| 13 | `checkerboard_gone_2026-10-02.md` | C | Checkerboard gone, and looked at. |
| 14 | `checkerboard_gone_all_levels_2026-10-02.md` | C | Gone on every level; it had hidden a lighting problem. |
| 15 | `checkerboard_open_2026-10-01.md` | S | Narrowed to one discriminator, cause still open. Superseded by #16-19. |
| 16 | `checkerboard_rootcause_2026-10-01.md` | S | "Capture-harness artifact" — **its own author later corrected this.** |
| 17 | `checkerboard_sampler_rootcause_2026-10-02.md` | A | The engine named it; the fallback is the defect. |
| 18 | `checkerboard_third_pass_2026-10-01.md` | S | Third narrowing, still not closed. Superseded. |
| 19 | `climb_mechanic_spec_2026-10-04.md` | A | Vertical movement: what exists, the real blocker, three costed routes. |
| 20 | `cloth_amplifier_arms_2026-10-06.md` | D | Cloth amplifier arms. §6 built on the false `bShouldTick`. |
| 21 | `cloth_asset_creation_plan_2026-10-04.md` | A | `CA_GN_Cloak` creation plan + the hood gap. |
| 22 | `cloth_d4_spec_2026-10-04.md` | A | The patch spec that attaches the cloak to the skeleton. |
| 23 | `cloth_readiness_2026-10-01.md` | C | Objective #9 readiness. |
| 24 | `cloth_render_mesh_spec_2026-10-04.md` | A | Render-mesh spec; why `AssetHasSimulationData` is right to be red. |
| 25 | `cloth_searchradius_spec_2026-10-04.md` | A | `FTransferBoneWeights`, the hem question, the right knob. |
| 26 | `cloth_solver_stability_plan_2026-10-06.md` | A/D | Knob inventory + the decisive experiment. Its §7 pointer set re-verified **9/9 VALID**. |
| 27 | `committed_evidence_integrity_2026-10-01.md` | A | Which receipts are actually committed. |
| 28 | `cs02_camera_path_defect_2026-10-06.md` | S | The framing defect is a *measurement definition*. FOV half inherited. |
| 29 | `cs03_render_verification_spec_2026-10-06.md` | A | The decisive capture procedure for `CS_03_Dawn`. |
| 30 | `cutscene_camcut_receipt_2026-10-05.md` | A | Camera cuts in PIE, and the framing verdict. |
| 31 | `cutscene_camcuts_spec_2026-10-04.md` | A | What is missing, and the two real remedies. |
| 32 | `cutscene_endpoint_2026-10-01.md` | C | The missing caller for three Sequencer cutscenes. Fixed `8bd1597`. |
| 33 | `cutscene_fov_calibration_2026-10-05.md` | ❌ **S (inverted)** | See §1.2. Measurements good, conclusion wrong. |
| 34 | `cutscene_framing_verdict_2026-10-05.md` | A | Audit of commit `5bfb381`. |
| 35 | `cutscene_runtime_proof_2026-10-04.md` | A | Cutscene runtime proof. |
| 36 | `cutscene_unmirrored_key_2026-10-04.md` | A | Mirroring drops the frame-0 key in all three. |
| 37 | `cutscene_viewtarget_spec_2026-10-04.md` | A | Who takes the view target; smallest correct binding. |
| 38 | `emissive_headroom_plan_2026-10-04.md` | A | Computed target, tonemapper curve, the measuring gate. |
| 39 | `emissive_headroom_result_2026-10-04.md` | C | Gate verification + target computation. |
| 40 | `emissive_setter_method_2026-10-04.md` | A | A scripted scalar-default write on `UMaterial`, proven cold. |
| 41 | `eyes_flicker_breath_verdict_2026-10-04.md` | A | The chain was wired and time-driven all along — and still does not flicker. |
| 42 | `eyes_flicker_gate_e4_2026-10-03.md` | S | E3 measured, E4 verdict. Superseded by #41/#44. |
| 43 | `eyes_flicker_time_verdict_2026-10-04.md` | A | Why the breath read as a constant. |
| 44 | `eyes_flicker_verdict_2026-10-03.md` | S | The gate at az 000 — **certifies the wrong pixels.** |
| 45 | `eyes_fork_verdict_2026-10-03.md` | S | Objective #7 fork. Superseded by #46. |
| 46 | `eyes_fork_verdict_g2_2026-10-03.md` | A | The #7 fork that was actually taken. |
| 47 | `face_decision_brief_2026-10-04.md` | W | The decision brief, **not** the decision. |
| 48 | `face_yaw_verdict_2026-10-03.md` | C | Face yaw measured and corrected. |
| 49 | `factory_audit_2026-10-04.md` | A | `L_FactoryNight` first audit. |
| 50 | `factory_deck_nav_2026-10-04.md` | A | The deck, the navmesh, the hood gap. |
| 51 | `factory_second_floor_2026-10-04.md` | A | The drying shop's second floor. |
| 52 | `findplayerstart_rootcause_2026-10-01.md` | S | `PATHS NOT DEFINED` source root cause. Superseded by #78/#83 — the premise was a LABEL-filter artefact. |
| 53 | `gdd_currency_audit_2026-10-01.md` | A | GDD currency audit. Foreign-lane input. |
| 54 | `gpu_crash_decode_2026-10-01.md` | A | Both GPU crashes decoded: a null bindless write at GPU VA 0. |
| 55 | `grandpa_face_eyes_audit_2026-10-01.md` | C | Face/eyes/hood audit. |
| 56 | `green_vs_runtime_2026-10-07.md` | ✅ **A** | Five fences between green-at-test-time and true-at-runtime. |
| 57 | `hearing_attenuation_probe_2026-10-06.md` | ✅ **A** | `UAISense_Hearing` does **not** attenuate through geometry, and never did. |
| 58 | `hiding_mechanic_gap_2026-10-04.md` | S | Gap analysis. Superseded by #59/#60. |
| 59 | `hiding_mechanic_scope_2026-10-05.md` | S | Scope and cost. Superseded by #60. |
| 60 | `hiding_mechanic_spec_2026-10-06.md` | S | The design spec. **Corrected by #61** — its occlusion premise is refuted by #57. |
| 61 | `hiding_spec_correction_2026-10-06.md` | A | The hearing channel has no occlusion; the tracking write is the real defect. |
| 62 | `hiding_mechanic_impl_spec_2026-10-07.md` | ✅ **A (newest)** | Implementation-ready spec; §7 found **nine stale pointers inside the project's own source and tests**. |
| 63 | `home_level_unwinnable_2026-10-05.md` | A | `L_HomeDawn` unwinnable — diagnosis. |
| 64 | `home_tower_lighting_census_2026-10-02.md` | C | The census. |
| 65 | `home_tower_lighting_fixed_2026-10-02.md` | C | 139 → 53; the amber wash is gone. |
| 66 | `home_walls_wetness_fixed_2026-10-02.md` | C | The "wall speckle" was a 0.70 Wetness specular. |
| 67 | `level_material_refs_2026-10-01.md` | A | Byte-level audit of four `.umap` files. |
| 68 | `level_mesh_repoint_2026-10-01.md` | C | Repointed; it did **not** fix the render. |
| 69 | `level_visual_audit_2026-10-01.md` | C | What the renders actually show. |
| 70 | `level_visual_sweep_2026-10-01.md` | C | Visual sweep. |
| 71 | `live_pie_night_plan_2026-10-04.md` | W | Plan for proving `listen`/`peek`/battery + anim cycles. |
| 72 | `live_pie_verb_night_2026-10-04.md` | A | The verb-driver PIE night receipt. |
| 73 | `menu_verbs_audit_2026-10-01.md` | C | Menu toggles & movement verbs. |
| 74 | `metasound_chooser_2026-10-01.md` | S | Chooser + redesign. Superseded by #75/#76. |
| 75 | `metasound_orphans_decision_2026-10-05.md` | ❌ **S (premise false)** | Recommended **DELETE**. Superseded by #76. |
| 76 | `metasound_orphan_redecision_2026-10-06.md` | ✅ **A** | **QUARANTINE, do not destroy** — "delete is the wrong instrument". |
| 77 | `mouth_trigger_decision_2026-10-04.md` | A | Mouth-open trigger, code side. |
| 78 | `navmesh_agent_cause_2026-10-07.md` | ✅ **A** | See §1.1. |
| 79 | `navmesh_extent_reconciliation_2026-10-04.md` | A | Factory volume full- vs half-extent. |
| 80 | `navmesh_receipt_invalidation_2026-10-06.md` | A | Does `nav_island_report.txt` describe the shipped park? |
| 81 | `nondeterminism_sweep_2026-10-06.md` | A | The spawn die-roll came up both ways, on disk. |
| 82 | `outcome_audit_2026-10-05.md` | A | 12 outcomes, each against its own evidence. |
| 83 | `park_beyond_the_ring_2026-10-06.md` | A | The ring is a 35×26 m walled garden; 92.8 % of the ground is an uncovered annulus. |
| 84 | `park_fall_diagnostic_2026-10-06.md` | A | Park fall diagnostic spec. |
| 85 | `park_geometry_census_2026-10-06.md` | A | Two of three brief premises false against disk. |
| 86 | `park_geometry_gap_2026-10-04.md` | S | Superseded by #85. |
| 87 | `park_import_runbook_2026-10-04.md` | A | Import runbook + ground-lattice probe. |
| 88 | `park_lamp_mount_plan_2026-10-07.md` | ❌ **S (premise false)** | Built on an uncommitted, stale census. See §3.2. |
| 89 | `park_lattice_findings_2026-10-04.md` | A | The chirp-surviving instrument + the decisive run. |
| 90 | `park_play_space_resolution_2026-10-06.md` | ✅ **A** | No 100× error; the ring is where the plan says; **the spawn is outside it**. |
| 91 | `park_probe_fixes_2026-10-04.md` | A | Four probe repairs + the decision table. |
| 92 | `park_props_and_lamps_2026-10-04.md` | S | Superseded by #88 then refuted. |
| 93 | `park_uv_and_lamps_2026-10-04.md` | S | "7 buried lamps" — refuted by #88's own successor. |
| 94 | `playerstart_selection_probe_2026-10-06.md` | ✅ **A** | See §1.4. |
| 95 | `provenance_gap_2026-10-04.md` | A | Outcome #11 provenance gap. Foreign-lane input. |
| 96 | `rain_wind_stereo_2026-10-04.md` | A | Rain, wind, the mono question — three gaps. |
| 97 | `raytraced_audio_2026-10-04.md` | A | RT audio vs the 2-channel endpoint. |
| 98 | `readme_gdd_text_2026-10-01.md` | S | Paste-ready text; superseded by later work. Foreign file. |
| 99 | `readme_provenance_plan_2026-10-01.md` | S | Superseded. Foreign file. |
| 100 | `reflex_mount_closeout_2026-10-04.md` | S | Superseded by #102. |
| 101 | `reflex_plugin_mount_2026-10-04.md` | S | Superseded by #102. |
| 102 | `reflex_plugin_mount_2026-10-07.md` | ✅ **A** | Epic's `Reflex` plugin **does exist** in 5.8, v1.6, unmounted; Streamline warns against enabling both. |
| 103 | `reflex_row_patch_2026-10-04.md` | A | Reflex menu row design + mount verdict. |
| 104 | `reingest_attempt2_FAILED_2026-10-02.md` | C | The re-ingest repeated the failure. |
| 105 | `reingest_downscaled_six_textures_2026-10-02.md` | C | It silently downscaled six textures; reverted. |
| 106 | `render_and_spawn_probe_2026-10-06.md` | A | Render/spawn measurement + the probe that would decide it. |
| 107 | `research_plans_status_2026-10-01.md` | C | Five execution plans vs the measured state. |
| 108 | `retraction_ledger_2026-10-01.md` | C | Consolidated retractions. |
| 109 | `reverb_rain_wind_gap_2026-10-04.md` | S | Gap list. Superseded by #110. |
| 110 | `reverb_rain_wind_verdict_2026-10-05.md` | A | Reverb/rain/wind verdict pass. |
| 111 | `reverb_reachability_measure_2026-10-04.md` | A | Reachability settled by source, not capture. |
| 112 | `rotator_scale_bug_sweep_2026-10-07.md` | ✅ **A (partial)** | The Rotator-arg-order + scale-100 sweep. Its §5 lamp conflict is **closed by #113's successor**; its Class-B scale findings stand. |
| 113 | `rt_dlss_hdr_evidence_2026-10-01.md` | A | RT/DLSS/Reflex/HDR evidence inventory. |
| 114 | `rt_soak_arm1_2026-10-02.md` | A | 4/4 full nights, 24.3 min GPU-active, 0 interrupts. |
| 115 | `rt_userselectable_audit_2026-10-04.md` | A | Outcome #2: RT/PT/Lumen/Nanite user-selectable. |
| 116 | `soak_bindless_rt_arm1_2026-10-02.md` | A | The soak instrument, and what arm 1 actually proved. |
| 117 | `stale_pointer_audit_2026-10-06.md` | ✅ **A (the reference)** | **73 pointers opened: 37 VALID, 17 WRONG-LINE, 2 WRONG-VALUE, 17 REFUTED.** |
| 118 | `standing_rule_corrections_2026-10-07.md` | ✅ **A** | The 10-07 engine-source corrections. |
| 119 | `subtitle_audible_capture_2026-10-04.md` | A | Objective #6, the three remaining limits. |
| 120 | `subtitle_screenshot_BLOCKED_2026-10-02.md` | C | The screenshot is still missing; here is why. |
| 121 | `subtitle_sync_PROVEN_frame_pending_2026-10-02.md` | C | Sync is PROVEN numerically; the frame is not. |
| 122 | `test_suite_integrity_2026-10-04.md` | A | Test suite integrity audit. |
| 123 | `texture_32px_RETRACTION_2026-10-02.md` | C | Retraction: the 15 textures were never resized. |
| 124 | `texture_32px_rootcause_2026-10-01.md` | S | Superseded by #123. |
| 125 | `texture_resolution_CLOSED_2026-10-02.md` | C | Closed by measurement. |
| 126 | `texture_size_UNRESOLVED_2026-10-02.md` | S | Superseded by #125. |
| 127 | `tower_audit_2026-10-04.md` | A | `L_TowerNight` first audit. |
| 128 | `tower_climb_route_2026-10-04.md` | A | Climb route: profile, six gaps, three routes costed. |
| 129 | `tower_tank_route_2026-10-04.md` | A | The tank is not sealed; the hatch exists. |
| 130 | `truth_corrections_2026-10-06.md` | A | W13-5 doc correction; 7 hunks to `AGENTS.md`. |
| 131 | `truth_pass_2026-10-01.md` | C | The 10-01 truth pass. |
| 132 | `uproject_dependency_audit_2026-10-04.md` | A | `PhysicalMaterial` was in no dependency list. |
| 133 | `v43_swap_decision_2026-10-04.md` | S | Superseded: v43 **is** used (`GNThreat.cpp:1131`+`:1150`). |
| 134 | `voice_staging_defect_2026-10-04.md` | A | The shipped game is mute; the fix creates a licence problem. |
| 135 | `voice_staging_fix_2026-10-04.md` | A | The CC BY-NC-SA quarantine. |
| 136 | `wall_normal_strength_2026-10-02.md` | C | Hypothesis test aborted by reading the name. |
| 137 | `web_verification_2026-10-04.md` | C | Round 1. |
| 138 | `web_verification_round2_2026-10-04.md` | C | Round 2. |
| 139 | `web_verification_round3_2026-10-04.md` | C | Round 3. Carries the `BindToRootBone` wording AGENTS.md does **not**. |
| 140 | `web_verification_round4_2026-10-05.md` | C | Round 4. |
| 141 | `web_verification_round5_2026-10-05.md` | C | Round 5. |
| 142 | `web_verification_round6_2026-10-05.md` | C | Round 6. |
| 143 | `web_verification_round7_2026-10-05.md` | C | Round 7. |
| 144 | `web_verify_rotator_cloth_2026-10-07.md` | ✅ **A (upstream)** | The lane that raised both refutations; receipt for #118. |
| 145 | `whisper_jaw_interior_2026-10-04.md` | A | Whisper-jaw interior reveal. |
| 146 | `investigate_27_actor_zeroing_2026-10-07.md` | ✅ **A** | The "27 zeroed actors" claim has **no primary evidence** and is `UNEXPLAINED`. **Untracked at lane start.** |

### 2.1 The distribution

| Status | n | % | Where it concentrates |
|---|---|---|---|
| **A** authoritative | 62 | 42 % | Specs, verdicts, and every 10-06/10-07 lane |
| **S** superseded | 28 | 19 % | One topic, re-derived, older copy not retired |
| **D** duplicated | 6 | 4 % | `bShouldTick`, `pawn_fits`, FOV half/full |
| **C** closed | 44 | 30 % | Checkerboard, texture, reflex-mount round 1 |
| **W** working note | 6 | 4 % | Briefs explicitly "not the decision" |

⛔ **The finding: 19 % of this session's dated files are superseded, and in every cluster the
superseded file is still on disk with no retraction adjacent to it.** A reader who opens the oldest
file in a cluster gets a false premise that the newest file in the same cluster refutes. That is the
same failure shape as the false navmesh pointers — the answer exists, and nothing points at it.

---

## 3. Corrections applied by this lane, in files it owns

> Each entry gives the file, the wrong pointer **as it stood in the on-disk copy**, and the value
> re-read this session. Every one was opened and printed before being written.

### 3.1 `AGENTS.md`

| Wrong in place | Correct | Verified how |
|---|---|---|
| `GrandpaNightGameMode.cpp:1500` (`expectedState`) | **`:2101`** | file is 2 847 lines; `:2101` is the `TEXT("… expectedState=%s …")` format string |
| `GNAudioDirector.h:29` (MetaSound families) | **`:35`** | `:29` is prose about editor assets; `:35` records that the phrase *"WAS ITSELF THE FICTION"* and was cut |
| `Research/*.md (60 files)` | **344** | `Get-ChildItem` |
| Suite `178/178` + `184/184` (three places) | **233 found / 232 Success / 1 Fail** | `_staging\testrun_w14_nullrhi.log.copy`, `Found 233` at line 13, 233 `Test Completed`, the one `Result={Fail}` naming `EscapeAndLoseGatesResolveAgainstRealLevels` |
| `DefaultEngine.ini` "898 lines" | **919** | §0.3 |
| "Research/navmesh_agent_cause: engine source IS on this machine at `C:\Users\Ignat\UE5.8`" | **`C:\Users\Ignat\UE5.8\UE_5.8`** | `Test-Path` → `True` |
| The whole FOURTH TRUTH PASS table (items 1–11) | replaced by an orientation header that **points** at the topic files holding each item | verified each item has a home |
| `v43_swap_decision_2026-10-04.md` cited as authority | superseded | `GNThreat.cpp:1131` `:1150` |

### 3.2 `docs/topic/ai-and-npc.md`

| Wrong | Correct |
|---|---|
| `:816` `NavigationSystemV1` header | **`:871`** |
| `:861` `!SupportedAgents=ClearArray` | **`:916`** |
| `:862` agent values | **`:917`** |
| `:814` `bForceRebuildOnLoad=True` | **`:869`** |
| `:766-768` wrong pair | **`:822-823`** |
| `:762` warning comment | **`:816`** |
| `GNThreat.cpp:582` `InitCapsuleSize` | **`:850`** |
| `GNCharacter.cpp:42` player capsule | **`:112`** — *flagged, not changed* (see §5) |

### 3.3 `docs/topic/known-false-claims.md`

| Wrong | Correct |
|---|---|
| §2 `GNThreat.cpp:44` | **`:850`** (`:44` was cited and is wrong) |
| §51 "the real pointers `:850`/`:895`/`:896`" | **`:871`/`:916`/`:917`** — §51's own correction is now +21 stale, which is the point §51 makes |
| §51 "864 → **898 lines**" | **919** |
| §51 `:814` `bForceRebuildOnLoad` | **`:869`** |
| rule 38 (the closing list) restates all of the above | points at the corrected table instead of repeating the numbers |

### 3.4 `docs/topic/tooling-contracts.md`

| Wrong | Correct |
|---|---|
| §2.1 heading: *"`set_actor_transform` treats OMITTED fields as IDENTITY"* — presented as fact | **REFUTED**; the signature is `(actor, xform, worldspace=True)` with no per-component parameters, so there is no omitted field to omit. **The 27-actor zeroing is `UNEXPLAINED`** (`investigate_27_actor_zeroing_2026-10-07.md`). |
| §8 "the **8-agents-per-wave** rule" | **10**, per `AGENTS.md` §2.1 as amended |
| §4 `set_actor_transform` "no-ops because the param is `xform`" | **kept** — that part survives and is now separated from the refuted part |

---

## 4. Duplication removed from `AGENTS.md`

The file repeated one finding in up to four places. Each is now stated **once**, with the others
pointing at it.

| Finding | Was in | Now in | How many copies removed |
|---|---|---|---|
| Navmesh values + config location | §2.4, §3 trap 2, §4 navmesh row | **§2.4 only** | 2 |
| Suite counts | header banner, §3 trap 5 table, §3 trap 5 "superseded twice" note, §4 Tests row | **orientation header only** | 3 |
| v43 is what renders | header 4th-pass item, §4 Works paragraph | **§4 Works only** | 1 |
| Over-ceiling audio "44 is the voice count" | §4 audio row, §4-pass item 1 | **§4 audio row only** | 1 |
| `MaxChannels` 8-vs-32 correction | §4 audio row, §4-pass item 6/7 | **§4 audio row only** | 1 |
| The 2026-10-05 audit as a table | a 20-row table restating 9 topic-file findings | **a pointer list** | ~35 lines |
| `set_actor_transform` identity claim | §2.5 (corrected) and `tooling-contracts.md` §2.1 (uncorrected) | **§2.5**, topic file now points at it | 1 |

---

## 5. Flagged, deliberately NOT fixed

> Each of these is an `UNVERIFIED` that would have become a *different* `UNVERIFIED`. The project's
> own rule — **do not replace one unverified claim with another** — is why they are listed and not
> rewritten.

| # | Item | Where it lives | Why it was left |
|---|---|---|---|
| 1 | **`AGENTS.md` "Other levels' pawns" row** — the Tower/Home PlayerStart reading | `AGENTS.md` §4, "Other levels' pawns" | It rests on a `pawn_fits=0` reading that is **refuted as a mechanism**, while the **observed Home fallback at `(−94, −10, 80)` is real** and its cause needs a PIE run. Both halves are recorded; neither half is rewritten. |
| 2 | **`GNCharacter.cpp:42`** player capsule `InitCapsuleSize(34.0f, 82.0f)` | `docs/topic/ai-and-npc.md` §1 | The value (34 / 164) is used by the whole navmesh argument and is very likely right. The pointer is from 2026-09-30 and the file is now 2 085 lines. **Re-deriving it needs one read I did not perform**, and guessing would be the exact failure this lane exists to stop. |
| 3 | **`SHOT_HALF_FOV_H = 17.7`** should be **18.75** | `_staging/build/author_cutscenes.py:760` | Foreign file. §1.2 records the correction with the engine citations so the write lane has it. |
| 4 | **The three missing camera-cut tracks** | `AGENTS.md` §4 cutscenes row | Still missing; still cannot be authored from C++. Unchanged, because it is unchanged. |
| 5 | **`L_TowerNight` navmesh coverage fraction, island count, floor-plan completeness** | `AGENTS.md` §2.4, §4 | `known-false-claims.md` §52 closed *"the tower does not bake"* and explicitly declined to measure these. Replacing `UNVERIFIED` with a new `UNVERIFIED` is the failure mode. |
| 6 | **`a284cc8`'s own commit message** — "all 11 lamp housings are toppled" | git history, immutable | The message is wrong and the receipt that refutes it (`_staging/w17_RECEIPT.md`) is **untracked**. See §6. |
| 7 | **`BUILD_REPORT.md`, `README.md`, `GDD.md`, `AUDIO_SOURCES.md`** | foreign lanes | Not touched. Three of the four carry numbers this lane found stale. |

---

## 6. ⛔ A retraction this lane must record: the "11 toppled lamps" claim is REFUTED

`Research/park_lamp_mount_plan_2026-10-07.md` (committed in `a284cc8`) and **that commit's own
message** assert that all 11 `AAA_Lamp_*` housings are knocked over by a Rotator argument-order bug.

**That claim is false against the shipped `.umap`.** `_staging/w17_RECEIPT.md` §1a measured it live
in the editor, three independent ways:

- All 11 read `roll 0 / pitch 0 / yaw = (37·i) mod 360` — **exactly** what `art_pass_park_v2.py`
  intends — and every z-span is **699.9 cm from 0.0**: a 7 m lamp standing on the ground.
- **C1:** the tool round-trips rotation (sent `(11, 22, 33)`, read `11.00 / 22.00 / 33.00`).
- **C2:** an AABB cannot be produced by a tuple-order bug. 11 upright 699.9 spans vs the census's 11
  scattered spans.
- **C3:** `git hash-object` of the working `.umap` was byte-identical to `git ls-tree HEAD`, so the
  editor and the census read the same bytes.

**Root cause of the false claim: `_staging/w13_park_census.json` is uncommitted and stale.**
`git ls-tree HEAD _staging/w13_park_census.json` returns empty. Its `.umap` is unchanged since
2026-10-01 while the census was written 2026-10-07. A **secondary** bug explains the shape:
`w13_park_census.py:70-71` writes `r3(v) = [v.pitch, v.yaw, v.roll]` — **(pitch, yaw, roll)** — and
the mount plan read that field as **(roll, pitch, yaw)**, a straight swap of the first two elements.

**The `Rotator` bug in the source is real and still latent:** `art_pass_park_v2.py:1695` is
`unreal.Rotator(entry["pitch"], entry["yaw"], entry["roll"])` positionally into `(roll, pitch, yaw)`.
It simply does not appear in the shipped `.umap`. **A future re-run would reintroduce it.**

⚠ **As of this lane's measurements the park lighting reads 4 upright plaza lamps + 7 wall sconces,
not 11 toppled lamps.** Two facts about that number:
- The **`w13_park_census.json` staleness is measured**, and its 7-of-11 lamp **locations** are off by
  170 cm against live; it matches live on **22 of 22** other actors, so it is stale on the lamps, not
  globally wrong.
- The 7 **wall sconces** were *relocated and re-lit* by W17 to `z=170`, 24 cm off each wall face
  (`_staging/w17_RECEIPT.md` JOB 2, 7/7 matching the plan's acceptance criteria). So "4 upright + 7
  sconces" describes the **W17-modified working tree**, which is **uncommitted** — the map on disk
  is now `a0d13e86…` against a committed blob of `747264fc…`.
- ⛔ **Do not quote "4 upright + 7 sconces" as the *shipped* state without saying which tree you mean.**
  That is the whole lesson of §6, applied to §6.

---

## 7. The suite receipt, stated once with its instrument

| | |
|---|---|
| Population | `-nullrhi` |
| Receipt | `_staging\testrun_w14_nullrhi.log.copy` (6 418 lines, mtime 2026-10-07 09:01) |
| Found | **233** — `LogAutomationCommandLine: Display: Found 233 automation tests based on 'GrandpaNight+NightWithGrandpa'` |
| Completed | **233** `Test Completed` lines |
| Success | **232** |
| Fail | **1** — `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` |

**Instrument:** counted by line hit over `ReadAllLines`. **Control:** the same run returns **7**
lines containing `EscapeAndLoseGates`, so the counter that found the one failure is proven to find
the string.

⚠ **There is no RHI run of this build on disk.** The newest RHI receipt is
`_staging\testrun_w11b_rhi.log.copy` (**234** found / **233** Success / **1** Fail), a different
tree. ⛔ **Never pair a count from one run with a delta from another** — and never present the
`-nullrhi` count as though it were the RHI count.

⚠ **The single red is called "intentional" by `build_report_truthpass_2026-10-07.md` and
`green_vs_runtime_2026-10-07.md`.** That label is **inherited, not re-derived here**, and the
diagnosis is not settled: `BUILD_REPORT.md` §0.13 records it as *"product, not harness… not
diagnosed in this lane"* and defers to `AGENTS.md` §3 trap 8 — four of this project's tests asserted
the opposite of their own stated design. **Quoting "1 intentional red" as a settled verdict would be
quoting a label.** The measurement is 232/1; the intent is `UNVERIFIED`.

---

## 8. One-line summary

**73 pointers, 37 valid; 146 dated files, 62 authoritative and 28 superseded; five findings
re-derived 2–4 times each with the older copy still standing and no retraction beside it; and one
committed commit message whose premise a later, untracked receipt refutes.** The wrong pointer was
the symptom. The structural defect is that a project which measures everything does not retire what
it has already superseded.