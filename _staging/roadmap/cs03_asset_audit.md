# CS_03_Dawn — asset / ground-truth audit (read-only lane)

Date: 2026-12-07 · HEAD `b0cb55e` + uncommitted working tree (E1 cloth asset,
DEFEND lane in flight — `git status` shows `M Source/GrandpaNight/GNThreat.cpp`,
`M .../GrandpaNightGameMode.cpp`) · **This file is the lane's only write.** No editor,
no build, no UBT, no commit, no `Content/` change, no `Config/` change.

Method: every headline number below was **re-derived this session** from the committed
result JSONs, the offline solver, the `.uasset`/`.umap` bytes, and the source; nothing is
inherited from a brief. Line numbers are the working tree as read today — DEFEND may move
them, so re-derive before editing.

⚠ **All live measurements in this document are 5.8-era (2026-10-11 / 2026-10-13).**
No 5.9 PIE run exists (`_staging/roadmap/v_todos.md:35` R1; `design_cs03.md` §6 item 2).
The 5.9 migration re-saved the maps and cutscenes on 2026-12-06 19:58 and drove only the
`-nullrhi` suite.

---

## 0. Evidence inventory (what this audit read)

| File | Holds |
|---|---|
| `_staging/w23_CS03_FRAMING.md` | the 55-sample off-axis re-derivation, the 6/55 finding, the chrome arithmetic, the owner decision |
| `_staging/w23_AFTER2_RECEIPT.md` | AFTER2 night: light PASS, `~5 clearly` FAIL, chrome/cloak timing, next-lane proposal |
| `_staging/w23_CS02_RECHECK.md` | CS_02's control (0.02→6.48°, no re-aim) — context, not CS_03 |
| `_staging/w24_HOLD_SOLVE.md` | best static aim (−2.21°), 250/500/750 cm pullback pricing |
| `_staging/w24_NOTHREAT_RECEIPT.md` | the hide night: masses are pawn-attached; 22.39° is body position |
| `_staging/w24_CLOTH_TRIAGE.md` | divergence is **cut-independent** (park r0 = 6 write-backs, no cutscene); sim is runtime-only |
| `_staging/w32_CS03_DECISION.md` | bar stands; 500 cm dead by render; ranked containment ladder |
| `_staging/w22_RECEIPT.md` | AFTER1: rim light + 24/29 PASS |
| `Research/cs03_render_verification_spec_2026-10-06.md` | lens contract, candidate table, AABB-is-not-visibility, bar |
| `Research/cutscene_fov_calibration_2026-10-05.md` | why 37.5 was never authored; the 35.4 lens derivation |
| `_staging/roadmap/design_cs03.md` | implementation-ready containment design (§3.2) + re-shoot procedure |
| `_staging/roadmap/w9b_cs03_brief.md` | the implementation lane's brief (not yet executed — no `w9b_cs03_receipt.md`) |
| `_staging/roadmap/v_todos.md:32` | the backlog row this lane serves: OPEN, NEEDS-EDITOR |
| JSONs | `w22_result_AFTER1`, `w22_result_L_HomeDawn` (AFTER2), `w24_result_L_HomeDawn_NOTHREAT`, `w22_eyecounts`, `w22_luma_AFTER1/AFTER2`, `w22_sweep_config_AFTER1`, `w23_eyes_AFTER1`, `w23_proj2_AFTER1`, `w23_projection_AFTER1`, `w23_solve_AFTER1`, `w32_homecheck` |
| PNGs | `w22_sheet_AFTER1/AFTER2/NOTHREAT2.png`, `w32_cs03_current.png`, `w32_cs03_pullback500.png`, `_staging/w16_pie/{AFTER1,AFTER2,NOTHREAT2}_W22_g*.png` (32/42/43 files) |
| Scripts | `_staging/build/author_cutscenes.py` (CS_03 dict `:449-705`), `w24_hold_solve.py`, `w22_sweep_probe.py`, `w22_author_rim.py`, `w22_rimprops.py`, `w23_eyes.py`, `w23_project2.py`, `w23_hfit.py` |
| ⛔ Void | `_staging/w23_eyes_BEFORE.json` and `w23_eyes_BEFORE2.json` are **empty arrays (0 rows)** — do not cite them |

---

## 1. The shot as it exists on disk

| Item | Value | Source | Grade |
|---|---|---|---|
| Asset | `Content/GrandpaNight/Cutscenes/CS_03_Dawn.uasset`, **18 166 B**, mtime **2026-12-06 19:58** | `ls -la` this session | measured |
| Map | `Content/GrandpaNight/Maps/L_HomeDawn.umap`, **201 263 B**, mtime **2026-12-06 19:58** | `ls -la` | measured |
| Cut length | `end_frame=330` @ 30 fps display → **11.0 s**; tick resolution **24000/1** | `_staging/build/author_cutscenes.py:452`; `CutsceneScripts/CS_03_Dawn.json:3-6, 89-92` | authored + baked |
| Camera | **static**: 4 transform keys, all `(1550, 60, 415)` | `author_cutscenes.py:669-679` | authored |
| Camera rotation | **pitch −4.19, yaw +135.44, roll 0** (live, all samples) | `w22_result_AFTER1.json`.samples[*].cine_rot; `w22_result_L_HomeDawn.json` likewise | measured (5.8) |
| Aim | `aim_locked=(900.0, 700.0, 348.2)` → realised pitch **−4.1883**, yaw **+135.4441** | `author_cutscenes.py:585-596` | authored |
| Lens | focal **37.224998 mm**; `fov_prop` **35.399963**; `fov_derived` **35.399963** | both result JSONs, `sweep_lens.live` | measured (5.8) |
| Half-FOV | horizontal **17.7°**; vertical **10.18°** (16:9) | `author_cutscenes.py:760, 763, 1027`; `w24_hold_solve.py:23-24` | derived |
| Camera-cut track | **present and bound**: `cut_tracks=1 (root-list only=0) counted_cuts=1`; `sections=3 bound=3` across the three assets | `_staging/testrun_w99w5_nullrhi.log:4485-4486`; `CameraCutsAreBound` Success `:4481` | measured (5.9 suite) |
| Byte scan of the asset | `MovieSceneCameraCutTrack` ×1, `CameraCut` ×3, `CineCameraActor` ×3 | `grep -a` this session | measured |
| Event keys | **7**, `engine_bound=0` | w99w5 `:4502`; `CutsceneScripts/CS_03_Dawn.json:7` | measured (5.9 suite) / baked |
| Script table | `CutsceneScripts/CS_03_Dawn.json`, **1 999 B**, mtime 2026-10-26 | `ls -la`; `git log -- CutsceneScripts/CS_03_Dawn.json` = `45d86e3` | measured |
| Pawn (5.8) | `GNCharacter_0` at **(700, 400, 334.2)**, zero spawn warnings | `_staging/w22_sweep_L_HomeDawn_213102.log.copy` (AFTER2); `v_todos.md:36` R2 | measured (5.8) |
| Rim light | **`Rim_CS03_Dawn`** (actor `SpotLight_0`, tag `W22_RimLight`) in `L_HomeDawn.umap` | byte scan: `Rim_CS03_Dawn` ×1, `W22_RimLight` ×1; `_staging/w22_author_rim.json`; `_staging/w32_homecheck.json` (`loc [400,1400,700]`) | measured (name/transform) |

### 1.1 The rim light — what is actually verified

Authoring intent (`_staging/w22_author_rim.py:41-61`, repeated in `w22_rimprops.py:35-44`):

```
loc (400, 1400, 700) · yaw −47.18 · pitch −38.36 · roll 0
Intensity 800 · LightColor (1.0, 0.88, 0.72) · AttenuationRadius 5000
OuterConeAngle 65 · InnerConeAngle 30 · CastShadows true · Mobility Stationary
IndirectLightingIntensity 1.0 · VolumetricScatteringIntensity 0.0
```

- **Verified:** transform, label, tag (`w22_author_rim.json.verified`), and that the actor
  persisted after save (`rim_light_after_save`). The map grew 147 622 → **200 583 B**
  (`w22_rimprops.json:8-14`), and `set_properties` on `LightComponent0` returned
  `true` — an all-or-nothing call, so all listed fields were accepted.
- ⛔ **Not read back:** `verified.properties` is **empty** — no value read-back was recorded.
- ⛔ **Live intensity never read:** the PIE probe dies at
  `list(a.get_actor_location())` with `TypeError: 'Vector' object is not iterable`
  (`_staging/w22_sweep_probe.py:534-542`), so the log line carries only `name` + `err`
  (`w22_sweep_L_HomeDawn_213102.log.copy:3294`).
- Conclusion: **values = accepted by the editor, never read back, never verified live.**

---

## 2. Framing arithmetic — measured vs derived

### 2.1 Independent re-derivation (this lane)

Basis: `F=(cosP·cosY, cosP·sinY, sinP)`; angle = `acos(F·unit(threat−camera))`; both nights'
`cine_loc`/`cine_rot` are single-valued (1 unique each).

| Night | Samples | Off-axis range | >17.7° | Distance to capsule |
|---|---|---|---|---|
| **AFTER1** (`w22_result_AFTER1.json`, held editor, run tag AFTER1) | 50 | **5.72° … 15.31°** | **0 / 50** | 998.1 … 1467.9 cm |
| **AFTER2** (`w22_result_L_HomeDawn.json`, fresh process) | 55 | **1.44° … 22.39°** | **6 / 55** | 1256.8 … 1505.6 cm |

AFTER2's six out-of-cone samples, re-derived (0-based sample index):

| i | t (s) | off-axis | threat_loc |
|---|---|---|---|
| 35 | 5.957 | **18.81°** | (974.5, 1207.8, 348.2) |
| 36 | 6.207 | 20.58° | (1016.8, 1211.4, 348.2) |
| 37 | 6.456 | **22.39°** | (1059.0, 1215.0, 348.2) |
| 38 | 6.707 | **22.39°** | (1059.0, 1215.0, 348.2) |
| 39 | 6.963 | 20.74° | (1018.8, 1215.1, 348.2) |
| 40 | 7.213 | 19.04° | (976.4, 1215.2, 348.2) |

Both nights' **first** sample: threat `(624, 1197, 348.2)`, **6.47°** — the same opening
mark, two different routes. AFTER1 ends at `(866.0, 882.7)`; AFTER2 at `(742.2, 1153.7)`
after a north-east excursion to `(1059, 1215)` — **outside the authored envelope's x range**
(max envelope x = 878.4, `author_cutscenes.py:533-577`).

### 2.2 Station / aim table (offline solver, 111 live positions)

Inputs: 55 AFTER2 + 56 NOTHREAT2 `threat_loc`; solver re-run this session,
`_staging/w24_hold_solve.py`, output identical to `w24_HOLD_SOLVE.md:17-29`.

| Station | Aim (pitch, yaw) | Worst off-axis | Az margin vs 17.7° | Nearest figure | Grade | Status |
|---|---|---|---|---|---|---|
| **(1550, 60, 415)** shipped | (−4.19, 135.44) | **22.39°** | −4.71 (az −22.41) | ≈153 px at the nearest observed position (1256 cm) | measured pose + derived angle | shipped |
| same station, **best static aim** | (−3.19, 132.94) | 19.88° | **−2.21°** | — | derived | **dead** (`w32_CS03_DECISION.md:42`) |
| pullback **250 cm** (1720,−123,429) | yaw 132.94 | 16.78° | **+0.90°** | 147 px | derived | fallback only, `w32:40-42` |
| pullback **500 cm** (1890,−305,443) | yaw 133.19 | 14.51° | **+3.17°** | 124 px | derived, then **rendered** | **DEAD by render** (`w32:17-33`) |
| pullback 750 cm (2060,−488,457) | yaw 133.19 | 12.72° | +4.96° | 107 px | derived | not rendered |
| pullback 1000 / 1250 / 1500 cm | yaw 133.19 | 11.33 / 10.22 / 9.30° | +6.35 / +7.47 / +8.38° | 94 / 84 / 75 px | derived | not rendered |
| candidate **C (1550,60,470)** | not solved in this table | cone 12.09° | — | — | derived (w10 grid) | never rendered with a subject, `spec:363-372` |
| candidate **G (1550,250,470)** | none | **not measured** | — | — | obstruction only (0/21 AABB) | no cone number at all, `spec:433` |

- Vertical always fits: at the best aim `max|el| = 0.65°` vs 10.18° → **+9.53°**.
- The 500 cm verdict is a **render** verdict, not arithmetic: `_staging/w32_cs03_pullback500.png`
  → "the roof fills the BOTTOM HALF of frame"; control `w32_cs03_current.png`.
  Station→aim crosses the roof AABB at t 0.30–0.45 (`w32_homecheck.json`, 58 actors).
- ⛔ **An AABB cannot express a hole.** Candidate B (the shipped station) is "inside the
  slab AABB, 21/21 blocked" by arithmetic, yet the level has a void and the renders show
  open floor (`Research/cs03_render_verification_spec_2026-10-06.md:402-424`). Do not
  re-derive "the camera is inside geometry" from the AABB alone.
- Figure-pixel numbers are **derived**, not measured: `2·atan(95/max(mind,1)) / (2·10.18°) · 360`
  (`w24_hold_solve.py:123`) — a 190 cm body, half-height 95 cm. At the stage mark
  (distance 1465.9 cm) the same model gives **≈131 px**.

---

## 3. Why the verdict flipped (AFTER1 PASS → AFTER2 FAIL)

| | AFTER1 | AFTER2 |
|---|---|---|
| Receipt | `_staging/w22_RECEIPT.md:18-29` | `_staging/w23_AFTER2_RECEIPT.md:27-42` |
| Run | held editor, `hold_editor: true` (`w22_sweep_config_AFTER1.json`) | fresh process (`:3-6`) |
| Samples → unique frames | 50 → **32** | 55 → **42** |
| Eye count | **24 clearly / 5 sliver / 1 clipped / 2 empty** → PASS (24≥17, 29≥20) | **~5 clearly** → FAIL (incl-slivers "not usable") |
| Geometry (this audit) | 0/50 outside 17.7° | **6/55 outside** |
| Same camera / lens / light | yes — 1 unique pose, 37.225 mm, SpotLight_0 present | same |

- Unique-frame counts are **verified on disk**, not inherited: `_staging/w16_pie/` holds
  32 `AFTER1_W22_g*.png` (32 unique by SHA256) and 42 `AFTER2_W22_g*.png` (42 unique).
- The flip is the **route**: both nights open on the same mark, then AFTER2's wander goes
  north-east to x=1059, which the locked aim was never solved for. The camera is static on
  every sample in both nights.
- Geometry alone does not certify readability — AFTER1 was inside the cone on all 50 samples
  and still labelled 2 empty + 1 clipped. The bar is the by-eye count, not the cone.
- The chrome/near-lens masses are a **separate, pawn-attached defect**: with the threat
  hidden (NOTHREAT2, 56 samples → 43 frames) every mass vanishes and the deck is empty
  (`_staging/w24_NOTHREAT_RECEIPT.md:17-26`). The AFTER2 night logged **2 `bSimDataIsFinite`
  ensures** and **29** "Failed to write back clothing simulation data … non-finite values"
  warnings from 16:32:06 onward (`w22_sweep_L_HomeDawn_213102.log.copy:4466-4552`), i.e.
  after the 16:31:48–16:31:58 frame burst — correlation, as the receipt says, not proof.
- The divergence is **cut-independent**: the park's 360 s r0 night logged 6 non-finite
  write-backs with **no cutscene on that map** (`_staging/w24_CLOTH_TRIAGE.md:14-17`), so
  the chrome is not caused by the cut. The framing re-shoot can run without waiting on it,
  but a pass with chrome in frame is **not** a framing pass (`design_cs03.md` §5.1).

---

## 4. The CS_03 event payload contract (C++, quoted)

**Actions** (`GNCutsceneReceiver.cpp:320-322`):

```cpp
const TCHAR* const ActionPlayVoiceLine   = TEXT("PlayVoiceLine");
const TCHAR* const ActionPlaySting       = TEXT("PlaySting");
const TCHAR* const ActionSetGameplayFlag = TEXT("SetGameplayFlag");
```

**Flag vocabulary** (`GNCutsceneReceiver.h:98-101`):
`GN_InputLocked | GN_InputFree | GN_CarouselTurning | GN_ChaseArmed | GN_ScareArmed | GN_Dawn`.
Six string payload keys, all always present; empty means "not authored" (`:103-105`).

**The `(From, To]` window** — `GNCutsceneEndpoint.cpp:947-959`:

```cpp
return KeySeconds > FromSeconds && KeySeconds <= ToSeconds;
```

Seeded with `FirstWindowOpenBoundSeconds = -1.0e9` (`GNCutsceneEndpoint.h:354`), because a
seed of `0.0` made the first window `(0.0, Now]` and silently dropped `event_index=0` — on
CS_01 that is `SetGameplayFlag GN_InputLocked`, i.e. **the player was never locked**. Tick
advances only forward and shares the boundary:

```cpp
const double Now = Player->GetCurrentTime().AsSeconds();
if (Now > MirroredUpToSeconds) {
    MirroredEventCount += MirrorEventsInWindow(MirroredUpToSeconds, Now);
    MirroredUpToSeconds = Now;
}
```
(`GNCutsceneEndpoint.cpp:604-609`; `PlayCutsceneByName` resets both at `:868-869`.)

**`mirrored_events`** = `MirroredEventCount`, the number of keys the C++ mirror dispatched
this playback; logged at natural finish:

```cpp
TEXT("[GNLog] cutscene endpoint FINISHED cutscene='%s' mirrored_events=%d engine_bound=%d")
```
(`GNCutsceneEndpoint.cpp:614-616`). The acceptance criterion is **equality with the asset's
`CountEventKeys` and the index set `{0..event_keys-1}` each once** (`GNCutsceneEndpoint.h:226-240`),
not `> 0`.

**CS_03's seven keys** (`CutsceneScripts/CS_03_Dawn.json`; baked from the asset, strings
cross-checked by `NightWithGrandpa.Cutscene.ScriptTableMatchesTheAssets` — Success,
`testrun_w99w5_nullrhi.log:4553`):

| # | t (s) | action | payload |
|---|---|---|---|
| 0 | 0.000000 | SetGameplayFlag | `GN_InputLocked` |
| 1 | 0.800000 | PlayVoiceLine | `grandma_03` |
| 2 | 3.333333 | PlaySting | `CS_FINALE_Escape_Dawn` |
| 3 | 4.666667 | SetGameplayFlag | `GN_Dawn` |
| 4 | 5.666667 | SetGameplayFlag | `GN_ScareArmed` = `"0.75"` |
| 5 | 6.833333 | PlayVoiceLine | `grandpa_08` |
| 6 | 9.333333 | SetGameplayFlag | `GN_InputFree` |

- Level mapping: `L_HomeDawn → CS_03_Dawn` (`GNCutsceneEndpoint.cpp:164-167`).
- Auto-cue: first Tick after `UGNMenuSystem::IsMenuOpen()` goes false
  (`GNCutsceneEndpoint.cpp:559-581`).
- ⚠ **Coverage gap this lane found:** `ScriptTableMatchesTheAssets` compares count, index
  set, and the **six payload strings** — it does **not** compare `time_seconds`/`frame`
  (`Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp:1397-1475`, read in full).
  The times are the bake's output (2026-10-26); no test pins them to the re-saved asset.

---

## 5. What the CS_03 lane must re-measure in the editor — and where each fact lives now

| # | Fact | Expected (5.8-era) | Lives now | HEAD status |
|---|---|---|---|---|
| 1 | **Camera FOV** — focal, `field_of_view`, derived HFOV, per sample | 37.225 ± 0.05 mm; 35.4 ± 0.05°; half 17.7° | **asset**: spawnable `CineCameraComponent.current_focal_length` (only durable input; `field_of_view` is derived/read-only). Authoring `author_cutscenes.py:760, 813`; procedure `design_cs03.md` §4 Step 6 | 5.8 measured twice; **5.9 UNVERIFIED**. Must be read from the **live view target** (spawnable components report 0 on every registry route) |
| 2 | **Station transform** — loc/rot at every cine sample | (1550, 60, 415); (−4.19, 135.44, 0) | **asset**: 4 transform keys, same value (`author_cutscenes.py:669-679`). No C++ table | 5.8 measured; **5.9 UNVERIFIED** |
| 3 | **Actor yaw for staging** | **−50.8°** (face lens) or **−84.6°** (face player at 700,400) | **design doc only** (`design_cs03.md:267, 354-356`). Derived: `atan2(60−1197, 1550−624) = −50.83°`; `atan2(400−1197, 700−624) = −84.55°` | **no C++ constant exists** — `CS03StageMark`, `BeginStagedHold`, `StageThreatForCutscene` = **0 hits across `Source/`** (grep this session) |
| 4 | **Stage mark** | **(624, 1197, 348.2)** — capsule-centre (see §6.5) | **design doc only** (`design_cs03.md:266`); provenance = first cine sample of **both** nights (verified) and envelope row `author_cutscenes.py:573` | measured (5.8); no C++ yet |
| 5 | **Rim light live state** | loc (400,1400,700), pitch −38.36, yaw −47.18, Intensity 800, cones 65/30 | **map actor** `Rim_CS03_Dawn`; authoring `w22_author_rim.py:41-61`; `w22_rimprops.py:35-44` | name/transform verified (5.8); **props accepted-not-read-back**; live intensity **never read** (probe bug); **5.9 UNVERIFIED** |
| 6 | **Camera-cut presence** | 1 cut section, bound | **asset**; `testrun_w99w5_nullrhi.log:4481-4486` | **verified in 5.9 suite** |
| 7 | **Cut duration / cine span** | 11.0 s; accept `cine_span_s ≥ 10.5` | asset + script table; procedure `design_cs03.md` §4 Step 6 | 5.8 spans 10.49 / 10.70; **5.9 UNVERIFIED** |
| 8 | **Event payload / count** | 7 keys, times as §4 | asset + `CutsceneScripts/CS_03_Dawn.json` | count + strings verified in 5.9 suite; **times not test-pinned** |
| 9 | **Threat route** | live `threat_loc` every sample | receipt JSONs only (5.8) | must be re-captured; this is the datum the solver and the framing verdict consume |
| 10 | **Containment proof** | `threat_loc` constant within 1 cm on every cine sample | **does not exist yet** — seam unbuilt | to be proven by the re-shoot log + tests |

Current C++ seams the lane will need (re-read today; DEFEND may shift them):

| Seam | Line | Quote / note |
|---|---|---|
| `SetThreatEnabled` | `GNThreat.cpp:1517-1545` | hides, disables collision **and** tick (`:1520-1522`), deactivates perception, pauses move — all four reasons not to use it for staging |
| `Tick` | `GNThreat.cpp:1934-1947` | `if (!bEnabled) { return; }` at `:1938-1941` — a staged branch must keep `bEnabled=true` or sit before that guard |
| `SetState` early-out | `GNThreat.cpp:1599-1602` | `if (bHasEnteredState && State == NewState) { return; }` — why the design says `PlayAnim(AnimWander,true)` instead |
| `PlayAnim` | `GNThreat.cpp:1752` | real definition; `SetState` calls it at `:1749` |
| Game-mode threat projection | `GrandpaNightGameMode.cpp:1564-1573` | `CapsuleHalfHeight = InThreat.GetSimpleCollisionHalfHeight()`, `StandingLocation = (Projected.X, Projected.Y, Projected.Z + CapsuleHalfHeight)`, `TeleportPhysics` — ⛔ **design says `:1539-1548`; that pointer is stale** |
| `SpawnCutsceneEndpoint` | `GrandpaNightGameMode.cpp:3206`, called `:730` | endpoint owner |

---

## 6. Contradictions and instrument defects (read before inheriting any w23 number)

**6.1 AFTER1 PASS vs AFTER2 FAIL on the same camera, lens and light.** Both result JSONs
carry one unique `cine_loc`/`cine_rot`; both read the same lens triple; both logs show
`SpotLight_0` in the PIE world (`w22_sweep_L_HomeDawn_182657.log:3263`,
`w22_sweep_L_HomeDawn_213102.log.copy:3294`). The difference is the route (§3). The
receipts are consistent about this; what differs is the **night**, and AFTER1 ran under a
**held editor** while AFTER2 was the fresh-process confirmation the AFTER1 receipt asked for.
AFTER2's own receipt then marks AFTER1's closeup "clearly" frames as **suspect**
(`w23_AFTER2_RECEIPT.md:51-55`) — the same chrome masses were present and were valued
differently in the two documents.

**6.2 `mirrored_events=6` is not what AFTER1 logged — and the header's "every PIE log" is
literally false.** `w23_AFTER2_RECEIPT.md:14-15` says "AFTER1 logged 6". Measured: AFTER1's
own log reads **7** (`w22_sweep_L_HomeDawn_182657.log:4146`), as does AFTER2
(`...213102.log.copy:4437`). The 6s belong to 2026-10-01/02 runs, before commit `0db585f`
(2026-10-04 07:41) seeded the window below zero. **Every log measured from 2026-10-04
onward reads 7** — earliest in this sweep `pie_L_ParkNight_104439.log` (log-internal
`2026.10.04-05.45.26`; internal clock runs ~5 h behind the filename stamp) — while
2026-10-01/02 logs read 6. `GNCutsceneEndpoint.h:229-238` ("Every PIE log in this project's
history reads `mirrored_events=6` against `event_keys=7`") describes the pre-fix logs that
motivated the fix, not the current evidence. **CS_03 is 7/7 at HEAD** (`event_keys=7`,
`engine_bound=0`, `testrun_w99w5_nullrhi.log:4502`). Headless `ActuallyPlays` reports
`event_keys=7 mirrored_events=1` (`:4464`) — the synthetic world does not advance, so that
count is a fixture, not a product count.

**6.3 The 6-of-55 list is five values, and the window is one sample wider than stated.**
`w23_CS03_FRAMING.md:14-15` lists six samples as "g036–g040" with five angles
(20.58 / 22.39 / 22.39 / 20.74 / 19.04); the sixth is **sample 35 at 18.81°**, t=5.957 s
(§2.1). The stated t-range "≈6.2–7.2 s" is therefore **5.96–7.21 s**. The headline
`6/55` and `22.39°` are correct.

**6.4 The eye/head projection in `w23_project2.py` is anchored 79 cm too high.**
`w23_project.py:5-7` states `threat_loc` is the **feet origin** and adds 175 cm for the eyes.
It is not the feet: the mark's z is 348.2 and the floor is z=250 (`author_cutscenes.py:634-636`),
so 348.2−250 = **98.2 cm ≈ the 98 cm capsule half-height** — `threat_loc` is the capsule
**centre**, which is also what the game mode's `Projected.Z + GetSimpleCollisionHalfHeight()`
spawn arithmetic produces. Consequences, computed this session:

| Anchor | z | Screen y at the mark (640×360) |
|---|---|---|
| `threat_loc + 175` (what project2 used) | 523.2 | **31.8 px** = recorded `eye_px` 31.3 |
| feet + 175 (correct eye line) | 425.2 | **99.5 px** — inside the luma subject box (y 84–154) |
| `threat_loc + 96` (hfit's best fit) | 444.2 | 85.1 px = the silhouette **top** |

`w23_hfit.py` independently found the best `h` by silhouette-top = **96 cm** ≈ the half-height,
which confirms the centre convention: the fit recovered the **crown**, not the eyes. The
consequence is bounded: the **eye-pair count is unaffected** (its band comes from the luma
silhouette box, not the projection — `w23_eyes.py:87-99`), and the **off-axis angles are
unaffected** (they use differences to `threat_loc`). But the `threat_screen` projection the
re-shoot procedure adds for `empty`-label cross-checks (`design_cs03.md` §2.4.3) must anchor
at the capsule **centre** (or subtract half-height to get feet) before adding eye height.
Do not copy `w23_project2.py`'s `eye_h_cm=175` convention.

**6.5 The design's "3.6 s hold" is from the retracted path.** `design_cs03.md:306-307, 568`
says the authored path holds him for 3.6 s. `author_cutscenes.py:510-514` holds three keys
at t=0, 3.0 and **5.043 s** against the same point; 3.6 s was the *old* three-identical-point
path (`:461-462`, now replaced). The natural hold is **5.043 s**, not 3.6 s.

**6.6 "2 non-finite write-backs" undercounts the warnings.** The AFTER2 night has
**2 `bSimDataIsFinite` ensures** (as the receipt says) but **29** "Failed to write back
clothing simulation data … non-finite values" warnings, first at 16:32:06
(`w22_sweep_L_HomeDawn_213102.log.copy:4466-4552`). Use "2 ensures / 29 write-backs"; the
hide night (NOTHREAT2) remains the proof, not the count.

**6.7 Minor: the AFTER2 receipt groups g015 in "row 1 reads as the figure", while its luma
row is margin −34** (`w22_luma_AFTER2.json`). The receipt already states the luma instrument
is a cross-check that cannot discriminate, so this is a label/luma disagreement, not a
verdict change.

**6.8 Known-stale pointers that must not be re-inherited:**
- `Research/beta0_receipt_2026-10-23.md:9` — "no camera cut" is stale; the cut track exists
  and is bound (`testrun_w99w5_nullrhi.log:4485-4486`).
- `design_cs03.md` game-mode pointer `:1539-1548` → actual `:1564-1573`.
- `Research/cs03_render_verification_spec_2026-10-06.md:436` still calls the shipped vantage
  "5/28" — that count was taken at `cine_fov 37.5`, not the 35.4 lens (`:558` item 6).

---

## 7. Open / UNVERIFIED register

| # | Item | Why it is open |
|---|---|---|
| 1 | 5.9 PIE for `L_HomeDawn` / `CS_03_Dawn` | **No 5.9 PIE, level load or night receipt exists.** All live numbers here are 5.8-era |
| 2 | Camera pose and lens in the re-saved 5.9 asset | Only the name table and the suite's cut-track/count checks are static evidence; the floats are not read by any headless test |
| 3 | Rim light live intensity/cone at HEAD | Accepted by `set_properties` in 5.8, never read back; live probe crashed; 5.9 re-save unmeasured |
| 4 | Script-table `time_seconds` after the 2026-12-06 re-save | No test compares times; the bake predates the re-save |
| 5 | Whether the E1 cloth repair removed the giant chrome | E1 was `-nullrhi`; **no CS_03 render exists after 2026-10-13**; the repair is uncommitted working-tree state |
| 6 | The staged pose reads naturally for 11 s | No implementation, no render |
| 7 | `g054` at 9.08° is inside the cone but the PNG is an empty deck | Occlusion-or-hitch, flagged open by `w23_CS03_FRAMING.md:21`; not resolved |
| 8 | AFTER1's 24 "clearly" labels survive the chrome reinterpretation | AFTER2 receipt calls the closeup labels suspect (`:51-55`); no re-label pass exists |
| 9 | A third/night route envelope | Solver set = 111 positions from two behaviors; not a bound (`w24_hold_solve.py:11-15`) |
| 10 | Staged teleport visible in gameplay | At most one frame between menu close and cut; unmeasured |

---

## 8. Receipt / provenance

- This audit: `_staging/roadmap/cs03_asset_audit.md` (only write).
- Re-derived from: `_staging/w22_result_AFTER1.json`, `_staging/w22_result_L_HomeDawn.json`,
  `_staging/w24_result_L_HomeDawn_NOTHREAT.json`, `_staging/w22_luma_AFTER2.json`,
  `_staging/w23_eyes_AFTER1.json`, `_staging/w23_proj2_AFTER1.json`,
  `_staging/w24_hold_solve.py` (re-run), the two w22 logs, `_staging/testrun_w99w5_nullrhi.log`,
  `_staging/w22_author_rim.json`, `_staging/w22_rimprops.json`, `_staging/w32_homecheck.json`,
  `CutsceneScripts/CS_03_Dawn.json`, `Content/.../CS_03_Dawn.uasset`,
  `Content/.../L_HomeDawn.umap`, and the C++/test sources quoted above.
- Nothing was launched, built, edited or committed; `Content/`, `Config/`, `Source/` untouched.
