# w19 editor lane — stage-pack execution receipt

**Lane:** w19-editor (the only editor lane of the w19 wave). **Date:** 2026-12-10.
**Runner of record:** `E:\GNight\_staging\roadmap\w19\w19_run.ps1` (not edited by this lane;
mtime 2026-12-10 00:42 unchanged; stage scripts likewise untouched).
**Policy:** one stage per editor process, sequential; no build/UBT; no source, Config,
runner or stage-script edits; no commit. Each run is internally bounded by the stage
table's timeout. Every result below is read from the runner's own console output and
each stage's log copy — nothing is inherited from a brief.

**Precondition measured by this lane:** at start, zero `UnrealEditor` /
`UnrealEditor-Cmd` processes were alive (measured before stage 1). Before every
subsequent stage the runner itself re-checks and would exit 2; no exit-2 occurred, and
every run ended `alive_after=0`. The merged-gate facts quoted in the lane brief (build
Succeeded, lint PASS 0/76, suites 391/390/1 and 398/397/1) were **not re-measured
here** — this lane ran no build or suite.

---

## Verdict summary (10 runs)

| # | Stage | Tag | Observed exit | `W19_RUN VERDICT` (final line) | Citation |
|---|---|---|---|---|---|
| 1 | nav_probe | `w19_nav_probe` | 0 | PASS stage=nav_probe | `logs/runner_w19_nav_probe.out:66` |
| 2 | level_frames / L_ParkNight | `w19_lf_park` | 0 | PASS stage=level_frames | `logs/runner_w19_lf_park.out:28` |
| 3 | level_frames / L_FactoryNight | `w19_lf_factory` | 0 | PASS stage=level_frames | `logs/runner_w19_lf_factory.out:32` |
| 4 | level_frames / L_TowerNight | `w19_lf_tower` | 0 | PASS stage=level_frames | `logs/runner_w19_lf_tower.out:32` |
| 5 | level_frames / L_HomeDawn | `w19_lf_home` | 0 | PASS stage=level_frames | `logs/runner_w19_lf_home.out:29` |
| 6 | pie_carousel | `w19_pie_carousel` | 0 | PASS stage=pie_carousel | `logs/runner_w19_pie_carousel.out:36` |
| 7 | cs03_reshoot | `w19_cs03` | 0 | PASS stage=cs03_reshoot | `logs/runner_w19_cs03.out:48` |
| 8 | footstep import | `w19_footstep_import` | 0 | PASS stage=level_frames (row reused) | `logs/runner_w19_footstep_import.out:60` |
| 9 | footstep verify | `w19_footstep_verify` | 0 | PASS stage=level_frames (row reused) | `logs/runner_w19_footstep_verify.out:33` |
| 10 | credits capture | `w19_credits_capture` | **1** (see note) | **UNVERIFIED** stage=cs03_reshoot (row reused) | `logs/runner_w19_credits_capture.out:38` |

**Worst outcome: stage 10 (credits capture) — UNVERIFIED / NOT DONE.** Every other
stage printed PASS. ⚠ The footstep and credits runs reuse the runner's existing
`level_frames` / `cs03_reshoot` rows via `-ScriptPath`, exactly as the lane brief's
commands specify, so the runner's stage label in those lines is the row's name, not the
tag's role. The tag identifies the run.

All log paths below are relative to `E:\GNight\_staging\roadmap\w19\`.

---

## 1. `nav_probe` — read-only tower navmesh probe (`-nullrhi`, file route)

**Command:** `pwsh -NoProfile -Command "& 'E:\GNight\_staging\roadmap\w19\w19_run.ps1' -Stage nav_probe -Tag w19_nav_probe"`
**Exit:** 0 (`logs/runner_w19_nav_probe.out.exit`: `EXIT=0`).
**Runner line:** `W19_RUN VERDICT: PASS stage=nav_probe marker_found=True alive_after=0`
(`logs/runner_w19_nav_probe.out:66`).
**Stage verdict:** `NAV_PROBE VERDICT: PASS map=L_TowerNight map_assert=PASS load_line=1
nav_rebuild=0 primary=bounds on_mesh=441/441 islands_geometric=1 largest=441
planes_with_hits=11/11 agent=44.0/196.0 proj_errors=0`
(`logs/w19_nav_probe_20261209-214322Z.log.copy:2880`).

**Log copy:** `logs/w19_nav_probe_20261209-214322Z.log.copy` (400 651 B).
**Artifacts written:** `tower_nav_probe_20261209-214329Z.json` (37 657 B) and
`tower_nav_probe.json` (37 657 B), both announced at copy `:2878`/`:2879`.

**Measured (log copy):**
- Identity three ways plus the level probe's own line: `LEVEL L_TowerNight PASS
  way1=L_TowerNight way2=L_TowerNight way3=L_TowerNight actors=108 log_lines=0` (`:2822`);
  `map_assert pass=True reloaded=True actor_census=108` (`:2824`). The fourth probe
  (way2b `world.get_map_name`) returned `None present=False` (`:2823`) — documented
  behaviour: `UWorld::GetMapName` is not a UFUNCTION in 5.9.
- Load witness: `load_lines map_load_file=1 world_registered=0 chaos_world=0
  nav_rebuild=0` (`:2825`) with the engine's own `Cmd: MAP LOAD FILE=…
  L_TowerNight.umap` (`:2826`). ⚠ The log contains `RebuildAll building NavData: …
  RecastNavMesh agent radius 44.0.` at `:2817`, while the probe's own `nav_rebuild`
  field over its window reports **0** — recorded as a window/mark discrepancy; its
  cause is **UNVERIFIED** here.
- Live agent values: `agent radius=44.0 height=196.0 source=…
  get_all_actors_of_class(unreal.RecastNavMesh) actors=1` (`:2848`; authoring
  expectation 44/196, `:2846`).
- Coverage over the level's real static-mesh AABB, 21×21 grid, explicit
  `query_extent=(200,200,400)`: `grid bounds tested=441 on_mesh=441
  z=[-20.0..-20.0] step=400.0` (`:2849`).
- z sweep: `z=0:441/441 z=100:441/441 z=200:441/441 z=280:441/441 z=400:6/441
  z=600:6/441 z=800:2/441 z=1200:1/441 z=1600:9/441 z=1960:10/441 z=2200:10/441`
  (`:2853`), `planes_with_hits=11/11`. The four ground-adjacent planes are fully
  covered; every plane above z=280 is sparse (1-10 hits of 441).
- Geometric islands: 1 island, largest 441, at all three z tolerances (`:2850-2852`).

**Proves (manifest §2 `nav_probe`):** map loaded and asserted (three ways + the
engine's MAP LOAD witness), coverage measured with an explicit nonzero extent, the
11-plane z sweep ran, live agent values are 44/196, and at least one probed height hit
a navmesh surface (the PASS rule) — the sampled grid forms one geometric island.

**Does NOT prove:** path-based islands or adjacency (skipped by construction — no park
control in a single-map process), that the island count equals the navmesh graph (an
upper bound over the sampled grid), PIE gameplay/threat pathing, or level completeness.
Its instrument is **not identical** to the earlier Stage A probe (`300,300,300` extent
vs this one's `200,200,400`): compare answers, not decimals. The `nav_rebuild=0` field
is not evidence the bake did not run — the bake line is in the same log.

---

## 2. `level_frames` — L_ParkNight (RHI, file route)

**Command:** `pwsh -NoProfile -Command "& 'E:\GNight\_staging\roadmap\w19\w19_run.ps1' -Stage level_frames -Tag w19_lf_park -Env @{ W19_LEVEL = 'L_ParkNight' }"`
**Exit:** 0 (`runner_w19_lf_park.out.exit`).
**Runner line:** `W19_RUN VERDICT: PASS stage=level_frames marker_found=True
alive_after=0` (`logs/runner_w19_lf_park.out:28`).
**Stage verdict:** `W19 LEVEL_FRAMES VERDICT: PASS map=L_ParkNight frame_bytes=1220866
loglevel=0 logproperty=0 load_lines_corrected=1 pitch_nonzero=0 rhi=rhi
reason=instruments proven and frame written`
(`logs/w19_lf_park_20261209-214443Z.log.copy:3709`).

**Log copy:** `logs/w19_lf_park_20261209-214443Z.log.copy`.
**Artifacts:** `level_frames/LF1_L_ParkNight_playerstart.png` (1 220 866 B);
`level_frames/level_frames_L_ParkNight.json` (21 657 B);
`level_frames/L_ParkNight_provenance.jsonl` (852 B, 2 records).

**Measured:** identity `PASS map=L_ParkNight actors=314` (`:3566`); frame written
(`:3706`); rotator scan `scanned=0 pitch_nonzero=0` against the `park_plan.json`
placement labels (`:3707`); triage windows `script` = all counts zero, `whole_log` =
`logpython=91 load_corrected=1 warning(tokens)=25 error(tokens)=16` (`:3568`/`:3569`).

**Proves (manifest §2 `level_frames`):** one editor process loaded the requested map,
wrote its frame (> 2000 B), ran the 5.9 migration-warning triage with its positive
control (`triage_ok = any window has logpython > 0`, `level_frames.py:670-679` — the
whole-log window carries 91 `LogPython:` lines), and completed the map-specific rotator
scan.

**Does NOT prove:** frame legibility/composition (the native-`Read` gate is a separate
step and was **not performed by this lane**); that non-zero warnings are defects
(reported as findings, not gated); anything about persistable edits (read-only, no
save). **Finding:** the park rotator scan matched **0 actors**, so its
`pitch_nonzero=0` is **vacuous**, not evidence of correct rotation. **Finding:** the
whole-log window carries material compile failures — `M_Home_Metal` ×7,
`M_Home_Wood` ×7, `M_Tower_Concrete` ×1 occurrences of `Failed to compile Material
for platform PCD3D_SM6, Default Material will be used in game` (first at `:3263`; see
cross-stage finding 1).

---

## 3. `level_frames` — L_FactoryNight (RHI, file route)

**Command:** same runner, `-Tag w19_lf_factory -Env @{ W19_LEVEL = 'L_FactoryNight' }`.
**Exit:** 0. **Runner line:** `W19_RUN VERDICT: PASS stage=level_frames
marker_found=True alive_after=0` (`logs/runner_w19_lf_factory.out:32`).
**Stage verdict:** `W19 LEVEL_FRAMES VERDICT: PASS map=L_FactoryNight frame_bytes=493215
loglevel=0 logproperty=0 load_lines_corrected=1 pitch_nonzero=6 rhi=rhi
reason=instruments proven and frame written`
(`logs/w19_lf_factory_20261209-214600Z.log.copy:3766`).
**Log copy:** `logs/w19_lf_factory_20261209-214600Z.log.copy`.
**Artifacts:** `level_frames/LF1_L_FactoryNight_playerstart.png` (493 215 B);
`level_frames/level_frames_L_FactoryNight.json` (8 217 B);
`level_frames/L_FactoryNight_provenance.jsonl` (868 B, 2 records).

**Measured:** identity `PASS map=L_FactoryNight actors=227` (`:3593`); frame written
(`:3757`); rotator scan `scanned=115 pitch_nonzero=6` over labels starting `AAA_`
(`:3758`). The six are `SpotLight_0..5` (`AAA_Task_00..05`), each
`pitch=-62.00 yaw=18.00 roll=-0.00` (`:3759-3764`; JSON `.rotations.pitch_nonzero`).
Triage `script` window: `warning=3 logpython=1 load_corrected=1` — a
`LogCrowdFollowing` warning plus SM6 compile failures for `M_Home_Metal_Painted` and
`M_Home_Well` (JSON `.triage.script.lines.warning`).

**Proves / does NOT prove:** as stage 2. **Finding (reported, not gated):** six
spotlights carry a −62° pitch; whether that is a defect depends on whether those lights
are deliberately aimed — the stage measures, it does not judge. Material compile
failures in the whole log: `M_Home_Metal` ×7, `M_Home_Metal_Painted` ×7,
`M_Home_Well` ×7, `M_Home_Wood` ×1, `M_Tower_Concrete` ×1.

---

## 4. `level_frames` — L_TowerNight (RHI, file route)

**Command:** same runner, `-Tag w19_lf_tower -Env @{ W19_LEVEL = 'L_TowerNight' }`.
**Exit:** 0. **Runner line:** `W19_RUN VERDICT: PASS stage=level_frames
marker_found=True alive_after=0` (`logs/runner_w19_lf_tower.out:32`).
**Stage verdict:** `W19 LEVEL_FRAMES VERDICT: PASS map=L_TowerNight frame_bytes=1202402
loglevel=0 logproperty=0 load_lines_corrected=1 pitch_nonzero=0 rhi=rhi
reason=instruments proven and frame written`
(`logs/w19_lf_tower_20261209-214825Z.log.copy:3788`).
**Log copy:** `logs/w19_lf_tower_20261209-214825Z.log.copy`.
**Artifacts:** `level_frames/LF1_L_TowerNight_playerstart.png` (1 202 402 B);
`level_frames/level_frames_L_TowerNight.json` (6 872 B);
`level_frames/L_TowerNight_provenance.jsonl` (856 B, 2 records).

**Measured:** identity `PASS map=L_TowerNight actors=108` (`:3589`); frame written
(`:3785`); rotator scan `scanned=0 pitch_nonzero=0 no placement table is defined for
this map` (`:3786`) — not applicable, vacuous by design. Triage `script` window:
`warning=3 logpython=1` — the CrowdFollowing warning plus SM6 compile failures for
`M_Tower_Metal` and `M_Home_Metal_Painted` (JSON `.triage.script.lines.warning`).

**Proves / does NOT prove:** as stage 2. Material compile failures in the whole log:
`M_Home_Metal` ×1, `M_Home_Metal_Painted` ×7, `M_Home_Wood` ×7, `M_Tower_Concrete`
×7, `M_Tower_Metal` ×7.

---

## 5. `level_frames` — L_HomeDawn (RHI, file route)

**Command:** same runner, `-Tag w19_lf_home -Env @{ W19_LEVEL = 'L_HomeDawn' }`.
**Exit:** 0. **Runner line:** `W19_RUN VERDICT: PASS stage=level_frames
marker_found=True alive_after=0` (`logs/runner_w19_lf_home.out:29`).
**Stage verdict:** `W19 LEVEL_FRAMES VERDICT: PASS map=L_HomeDawn frame_bytes=687865
loglevel=0 logproperty=0 load_lines_corrected=1 pitch_nonzero=0 rhi=rhi
reason=instruments proven and frame written`
(`logs/w19_lf_home_20261209-215004Z.log.copy:3974`).
**Log copy:** `logs/w19_lf_home_20261209-215004Z.log.copy`.
**Artifacts:** `level_frames/LF1_L_HomeDawn_playerstart.png` (687 865 B);
`level_frames/level_frames_L_HomeDawn.json` (11 021 B);
`level_frames/L_HomeDawn_provenance.jsonl` (849 B, 2 records).

**Measured:** identity `PASS map=L_HomeDawn actors=51` (`:3625`); frame written
(`:3969`); rotator scan N/A (`:3970`). **Finding (reported, not gated):** the home
threat `BP_Threat_C_0` is `mis_rotated=True` — live rot `roll=180.0 pitch=0.0
yaw=180.0` against the declared `intent_stage_yaw=-50.8` (`delta=-129.20°)` and the
derived pawn-facing `-84.55` (`delta_pawn=-95.45°)` (`:3971-3972`; JSON `.threat`).
Triage `script` window: `warning=11 logpython=1` — CrowdFollowing plus SM6 compile
failures for ten Home materials (`M_Home_Floor`, `M_Home_Floor_Wet`,
`M_Home_Metal_Painted`, `M_Home_Metal_Brass`, `M_Home_Ceiling`, `M_Home_Walls`,
`M_Home_Courtyard`, `M_Home_Curtain_Fabric`, `M_Home_Roof`, `M_Home_Well`).

**Proves / does NOT prove:** as stage 2. The mis-rotation is a **finding**, not a stage
failure per the script's declared rule (`level_frames.py:55-60`). Note: this is the
**map actor's editor rotation**; the CS_03 re-shoot stages the threat at yaw −50.8
itself (stage 7), so this finding does not by itself describe the cutscene pose.

---

## 6. `pie_carousel` — carousel acceptance night (RHI, `-ExecCmds` route)

**Command:** `pwsh -NoProfile -Command "& 'E:\GNight\_staging\roadmap\w19\w19_run.ps1' -Stage pie_carousel -Tag w19_pie_carousel"`
**Exit:** 0. **Runner line:** `W19_RUN VERDICT: PASS stage=pie_carousel
marker_found=True alive_after=0` (`logs/runner_w19_pie_carousel.out:36`).
**Stage verdict:** `W19 PIE_CAROUSEL VERDICT: PASS route=natural pie_census=1
cue_ok=True played=True refusals=0 ambiguous=0 clip_refused=0`
(`logs/w19_pie_carousel_20261209-215250Z.log.copy:3799`).
**Log copy:** `logs/w19_pie_carousel_20261209-215250Z.log.copy`.
**Artifact:** `pie_carousel_result.json` (3 957 B).

**Evidence (the shipping path, quoted from the stage's own log copy):**
`[GNLog] BEAT name=CarouselTurnsByItself gdd=GDD.md:69 music=none stinger=none
sfx=Carousel_Running@0.0dB@(0,0,0) voice=EGNVoiceLineId::Ignat06 played=1`
(`:3758`).
**Sidecar numbers:** editor census tag holders = 1 (`StaticMeshActor_9`), the manual
scan and `get_all_actors_with_tag` agree; PIE census = 1 and agree;
`natural_wait_elapsed_s = 1.01` with `autoplay_cmd=None`, i.e. the evidence route is
**natural** (the GameMode proximity latch), not the explicit `gn.beat` fallback; map
identity `L_ParkNight` (already current — the startup map; a reload was not required);
player at `(0.0,-1000.0,101.3)`; zero refusals, zero ambiguous-anchor lines, zero clip
refusals; no frame captured by this stage (`provenance.camera_source` = "none").

**Proves (manifest §2 `pie_carousel`):** a PIE run reached the stage's PASS marker: the
`GNAudioCarousel` tag resolves to exactly one actor in both worlds, and the shipping
trigger produced a BEAT line whose `sfx` token is `Carousel_Running@…@(…)` (not
`:FAIL`) with `played=1`.
**Does NOT prove:** that the cue is **audible** — log fields are not listening; a human
listen remains owed. Not the packaged night (separate lane).

---

## 7. `cs03_reshoot` — CS_03 re-shoot (RHI + MCP)

**Command:** `pwsh -NoProfile -Command "& 'E:\GNight\_staging\roadmap\w19\w19_run.ps1' -Stage cs03_reshoot -Tag w19_cs03"`
**Exit:** 0 (`runner_w19_cs03.out.exit`).
**Runner line:** `W19_RUN VERDICT: PASS stage=cs03_reshoot marker_found=True
alive_after=0` (`logs/runner_w19_cs03.out:48`).
**Stage verdict:** `W19 CS03 RESHOOT VERDICT: PASS frames_written=44
frames_requested=44 cine_samples=44 span=10.91 lens_all_ok=True map_ok=True
containment_max_cm=0.0 staged_all=True cue_route=auto endpoint=True threat=True
reason=all validity gates met`
(`logs/w19_cs03_20261209-215501Z.log.copy:7484`).
**Log copy:** `logs/w19_cs03_20261209-215501Z.log.copy`.
**Artifacts:** `cs03_reshoot_result.json` (41 022 B);
`shots/cs03/RS1_cs03_g000.png` … `RS1_cs03_g043.png` (44 PNGs, 640×360, ~150-160 KB
each); `shots/cs03/RS1_provenance.jsonl` (45 records; 45 files total in the directory).

**Measured (log copy / sidecar):**
- Identity: `LEVEL L_HomeDawn PASS way1=L_HomeDawn way2=L_HomeDawn way3=L_HomeDawn
  actors=51` (`:3625`); map_ok true.
- Staged hold: `threat staged hold BEGIN mark=(624.0,1197.0,348.2) yaw=-50.8`
  (`:3812`); `threat staged hold RELEASE applied=1` (`:7423`); `cutscene stage
  cutscene='CS_03_Dawn' mark=(624.0,1197.0,348.2) yaw=-50.8 applied=1` (`:7486`);
  `cutscene endpoint FINISHED cutscene='CS_03_Dawn' mirrored_events=7 engine_bound=0`
  (`:7489`); `cutscene stage release applied=1 reason=staged` (`:7490`).
- Validity sidecar (`cs03_reshoot_result.json .validity`): `cut_reached=true`,
  `cine_samples=44`, `cine_span_s=10.91`, `frames_requested=44`,
  `frames_written=44`, `lens_all_ok=true` (focal 37.225 mm, tol 0.05, FOV 35.4°),
  `staged_all=true`, `staged_at_cut_start=true`, `containment_max_dev_cm=0.0`,
  `hold_begin_line/stage_line/hold_release_line/cut_finished_line=true`,
  `cue_refused_line=false`; `cue_route=auto`; `cs_seconds=11.0`;
  `release_by="already released or never staged -- see staged_at_cut_start=True"`;
  `staged_at_cleanup=false`, `cut_playing_at_cleanup=true` — the product's own
  release path ran, not a script-side cleanup.
- Threat framing estimate at every sample: `threat_loc=[624.0,1197.0,348.2]`,
  `threat_staged=true`, `threat_screen {az_deg:-6.28, el_deg:1.58, dist_cm:1467.9,
  behind_camera:false, on_screen_est:true}` (first and last sample agree).

**Proves (manifest §2 `cs03_reshoot`):** the re-shoot ran and wrote its frames under its
own validity gates: map asserted, cut reached, cine span ≥ 10.5 s, ≥ 20 PNGs, every
cine sample on the expected lens, threat location constant within 1.0 cm, staged hold
true on every cine sample, and the product's stage/release/finish lines present.
**Does NOT prove:** the **eyes count**. That is `eyes_count.py`'s vision judgment on
these frames (bar `eyes_clearly >= 17`, `eyes_incl_slivers >= 20`) and was **not run by
this lane**. Also note the script's own limit: the frames are a dense per-tick sample
(44 requests for an 11 s cut), not an enumeration of unique frames; de-duplication by
PNG bytes is `eyes_count.py`'s first step. **The re-shoot is NOT a verdict on the
HomeDawn actor rotation** (finding 2): the staged hold authors yaw −50.8 at the mark,
so the cutscene pose is posed by the product regardless of the map actor's editor yaw.

---

## 8. `footstep_import` — six StandingWater assets, phase `import` (RHI, file route)

**Command:** `pwsh -NoProfile -Command "& 'E:\GNight\_staging\roadmap\w19\w19_run.ps1' -Stage level_frames -ScriptPath E:\GNight\_staging\roadmap\w19\footstep_import.py -Tag w19_footstep_import -Marker 'W19 FOOTSTEP_IMPORT DONE' -PassPattern 'W19 FOOTSTEP_IMPORT VERDICT:\s*PASS' -Env @{ W19_FOOTSTEP = '1'; W19_FOOTSTEP_PHASE = 'import' }"`
**Exit:** 0. **Runner line:** `W19_RUN VERDICT: PASS stage=level_frames
marker_found=True alive_after=0` (`logs/runner_w19_footstep_import.out:60`; the stage
label is the reused `level_frames` row, per the brief's command shape).
**Stage verdict:** `W19 FOOTSTEP_IMPORT VERDICT: PASS phase=import count_before=18
standingwater_before=0 count_after=24 standingwater_after=6 reason=six imported,
mirrored, saved and read back; the 18 pre-existing footsteps still present`
(`logs/w19_footstep_import_20261209-220004Z.log.copy:3710`).
**Log copy:** `logs/w19_footstep_import_20261209-220004Z.log.copy` (567 988 B).
**Artifact:** `footsteps/footstep_import.json` (31 517 B).

**Measured (sidecar):** six sources `Footstep_StandingWater_01..06` imported to
`/Game/Audio/SFX/…`, each `saved=true`; settings mirrored from the reference
`Footstep_WetConcrete_01` (`PCM`, quality 100, looping False, `SOUNDGROUP_EFFECTS`,
volume 1.0, pitch 1.0); read-back per clip: mono, 48 000 Hz, durations
0.640 / 0.669 / 0.764 / 0.744 / 0.666 / 0.705 s; preflight `ok=true` with all six
sources present and the needed factories/subsystems available.

**Proves (lane brief + script contract):** six assets were imported, mirrored to the
reference settings, saved, and read back in the same process, and the 18 pre-existing
footstep assets still count.
**Does NOT prove:** that puddle footsteps are **audible**. By design the director has
no StandingWater set (`GNAudioDirector.cpp:1406-1434`; a puddle step is the WetConcrete
set with a documented wet transform, logging `reason=no-StandingWater-set`), so wiring
the set is a separate out-of-scope lane. The `_04` 12-LSB mastering-trim claim is also
not measured here: the comparison file (`Audio/Generated/Footstep_StandingWater_04.wav`)
does not exist on this tree, so that part is CARRIED FROM THE BRIEF, UNVERIFIED HERE.

---

## 9. `footstep_import` — phase `verify` (fresh process, RHI, file route)

**Command:** same as stage 8 with `-Tag w19_footstep_verify` and
`-Env @{ W19_FOOTSTEP = '1'; W19_FOOTSTEP_PHASE = 'verify' }`.
**Exit:** 0. **Runner line:** `W19_RUN VERDICT: PASS stage=level_frames
marker_found=True alive_after=0` (`logs/runner_w19_footstep_verify.out:33`).
**Stage verdict:** `W19 FOOTSTEP_IMPORT VERDICT: PASS phase=verify count=24
standingwater=6 pre_existing_changed=0 reason=fresh process: 6/6 present, headers and
settings match, 18/18 pre-existing unchanged`
(`logs/w19_footstep_verify_20261209-220115Z.log.copy:3569`).
**Log copy:** `logs/w19_footstep_verify_20261209-220115Z.log.copy`.
**Artifact:** `footsteps/footstep_verify.json` (25 194 B).

**Measured (sidecar):** `count_present=24`, `standingwater_present=[01..06]`,
`pre_existing_total=18`, `pre_existing_changed=[]` (empty); every clip's snapshot
reads `PCM`, quality 100, looping False, `SOUNDGROUP_EFFECTS`, volume 1.0, pitch 1.0,
mono, 48 000 Hz with the same durations as the import phase.

**Proves:** a FRESH editor process re-counted the assets and confirmed 6/6 present with
headers and settings matching, and 18/18 pre-existing footsteps unchanged.
**Does NOT prove:** audibility, same design note as stage 8; no human listen.

---

## 10. `credits_capture` — Credits page capture (RHI + MCP) — UNVERIFIED / NOT DONE

**Command:** `pwsh -NoProfile -Command "& 'E:\GNight\_staging\roadmap\w19\w19_run.ps1' -Stage cs03_reshoot -ScriptPath E:\GNight\_staging\roadmap\w19\credits_capture.py -Tag w19_credits_capture -Marker 'W19 CREDITS_CAPTURE DONE' -PassPattern 'W19 CREDITS_CAPTURE VERDICT:\s*PASS' -Env @{ W19_CREDITS = '1' }"`
**Exit:** **1** observed (`logs/runner_w19_credits_capture.out.exit`: `EXIT=1`), with the
runner's own final line `W19_RUN VERDICT: UNVERIFIED stage=cs03_reshoot
marker_found=True alive_after=0` (`logs/runner_w19_credits_capture.out:38`). ⚠ The
runner source maps UNVERIFIED to `exit 3` (`w19_run.ps1:393-395`), so the observed 1
is an exit-code anomaly whose cause is **UNVERIFIED**; two control probes in this same
background harness (`logs/bg_exit_probe.txt`, `logs/bg_exit_probe2.txt`) recorded
`EXIT=3` for `pwsh -Command "exit 3"`, including with output redirection, so the 1 is
not a shell/wrapper remap. **The outcome is UNVERIFIED (NOT DONE), never PASS.**
**Stage verdict:** `W19 CREDITS_CAPTURE VERDICT: UNVERIFIED reason=no-umg-image
page=Credits back=MainMenu umg_reason='CaptureViewport: returned no image payload |
CaptureGameViewport: returned no image payload |
tools/list=call_tool,describe_tools,describe_toolsets,list_toolsets'`
(`logs/w19_credits_capture_20261209-220247Z.log.copy:3777`).
**Log copy:** `logs/w19_credits_capture_20261209-220247Z.log.copy` (541 078 B).
**Artifacts:** `credits/credits_capture.json` (6 961 B);
`credits/credits_frame_provenance.jsonl` (1 617 B); `credits/menu_credits_native.png`
(2 857 958 B); `credits/menu_credits_win.png` (534 804 B). **No `menu_credits.png`** —
route 1's `shot.path` is unset.

**Measured:** identity pass (park, 3 ways; startup map so no reload); PIE started via
MCP `EditorAppToolset.StartPIE`; the Credits page was **reached**: the system's own
lines `menu widget visible=1 screen=Credits` (`:3698`) and `menu state=Credits paused=1
origin=MainMenu` (`:3699`) — one each; **Back worked**: `menu state=MainMenu paused=1
origin=MainMenu` (`:3756`), one line, zero back-refusals; PIE torn down; the MCP UMG
capture route was unavailable (`RENDER PROBE VERDICT UMG_ROUTE_UNAVAILABLE`, `:3720`;
top-level `tools/list` = `call_tool,describe_tools,describe_toolsets,list_toolsets`,
and both `CaptureViewport` and `CaptureGameViewport` returned no image payload). The
native and editor-window companion PNGs exist; the script records them as companions
and **never counts them as the screen**.

**Proves (script's own semantics):** the page is reachable and leaveable in a PIE run —
the system's own log lines witness Credits and the return to MainMenu.
**Does NOT prove:** the UMG screen itself (no image payload on that route), the page's
legibility or composition (native-`Read` gate, not run), or the credits **content**
(asserted by `Menu.Widget.CreditsPageIsReachableFromTheMainMenu`, not this frame); not a
packaged build. Per the script's declared semantics this is the exact UNVERIFIED case:
"the page was reached and Back worked, but the UMG route produced no image".

---

## Cross-stage findings (reported, not gated by their stages)

1. **SM6 material compile failures — 14 unique `LevelMats`.** Across the four
   `level_frames` log copies these assets log `Failed to compile Material for platform
   PCD3D_SM6, Default Material will be used in game`: `M_Home_Ceiling`,
   `M_Home_Courtyard`, `M_Home_Curtain_Fabric`, `M_Home_Floor`, `M_Home_Floor_Wet`,
   `M_Home_Metal`, `M_Home_Metal_Brass`, `M_Home_Metal_Painted`, `M_Home_Roof`,
   `M_Home_Walls`, `M_Home_Well`, `M_Home_Wood`, `M_Tower_Concrete`, `M_Tower_Metal`
   (per-map occurrence counts in stages 2-5; first line per copy at park `:3263`,
   factory `:3268`, tower `:3272`, home `:3266`, all `M_Home_Metal`). The frames were
   still written. Whether the rendered result shows default material is a
   native-`Read` question and **the Read gate was not run by this lane**. Root cause
   **UNVERIFIED** here (shader-cache/DDC state vs a genuine graph error — not
   diagnosed).
2. **HomeDawn threat facing:** `mis_rotated=True`, live `yaw=180.0` / `roll=180.0`
   vs the declared intent `-50.8` (stage 5). The CS_03 re-shoot stages its own pose at
   yaw −50.8 (stage 7), so this is a **map-actor** finding, not a cutscene-pose
   finding. Its effect on anything else in `L_HomeDawn` is **UNVERIFIED**.
3. **Park rotator scan is vacuous** (`scanned=0`, stage 2) — its zero is not evidence
   of correct rotation.

---

## What this lane did NOT do

- No build, no UBT, no cook, no packaged run (by policy).
- No source, Config, runner or stage-script edits; nothing committed.
- No native-`Read` verdict on any frame (AGENTS.md §4.1 gate is a separate step).
- No `eyes_count.py` run and no human audio listen (both explicitly separate steps in
  the manifest).
- The merged-gate numbers in the lane brief are quoted, not re-measured here.
