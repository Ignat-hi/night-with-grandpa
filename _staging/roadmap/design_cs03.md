# CS_03_Dawn re-shoot — design: containment, instrument, procedure (UE 5.9)

Date 2026-12-07 · HEAD `b0cb55e` (working tree carries the uncommitted E1 cloth repair) ·
**read-only design lane**: this file is the only write. No editor, no build, no UBT, no git writes.
Every `file:line` below was re-read this session unless it is explicitly marked *inherited*.

**Bottom line.** The bar is unchanged (`eyes_clearly >= 17` AND `eyes_incl_slivers >= 20`), the
last eye count on record (AFTER2) failed, and nothing has been re-shot since. Two of the three
preconditions named by the 2026-10-16 decision are now true — the cloth asset's solver gates pass
(E1) and the camera-cut track exists and is bound (w99 test) — but **containment is still unbuilt**
and there is **no post-cloth render of this shot**. The recommended containment is a small C++
"staged hold" seam on `AGNThreat`, driven by the cutscene endpoint, staging him at the measured
opening position `(624, 1197, 348.2)` for the 11 s cut; it is deterministic, ~200 lines, and
testable headlessly. The re-shoot is one 5.9 editor night with a forked w22 harness; the verdict
rests on a by-eye count over every unique frame, with the luma and eye-pair instruments as
cross-checks only.

---

## 0. What this document is, and what it is not

It is an implementation-ready design for the one open row of the project's own backlog:
`_staging/roadmap/v_todos.md:32` — *"CS_03_Dawn verdict … OPEN — instrument NEEDS-EDITOR … one
editor re-shoot night against the unchanged eyes bar; containment (route constraint) still
unbuilt."*

It does **not** claim the shot passes, that the cloth fix removed the giant chrome, or that the
proposed containment looks natural. Those are render questions and are marked `UNVERIFIED` in §6.

---

## 1. State of record

### 1.1 The decision (2026-10-16)

`_staging/w32_CS03_DECISION.md`:

- **(b) lower the bar: NO.** The failures are real defects with since-found causes, and lowering
  the bar "certifies defects" (`:5-8`).
- **(a) lower filmres for more frames: NO.** Frames are not the blocker; AFTER2 already captured
  42 unique frames in one night (`:9-12`).
- **Verdict DEFERRED to ONE re-shoot night** after (i) the cloth fix and (ii) containment,
  counted against the unchanged bar (`:13-15`).
- **500 cm pullback: DEAD by render.** The hold-solve's +3.17° station was rendered that turn
  (`w32_cs03_pullback500.png`): "the roof fills the BOTTOM HALF of frame; the courtyard is
  distant and small", against a control from the shipped station (`:17-30`). This is the failure
  `author_cutscenes.py:641-653` warned about — "a better number that photographs roofing is not
  a better shot."
- **Re-aim from the current station: dead** — best static aim wins only −2.21° az margin
  (`w24_HOLD_SOLVE.md:11-15`).
- **Containment ranking:** (1) route constraint, preferred, "still unpriced"; (2) 250 cm pullback,
  +0.90°, "certifiably thin … only with a re-solve"; (3) re-aim, dead; (4) cloth fix orthogonal
  and first (`w32_CS03_DECISION.md:35-45`).

### 1.2 What has changed since

| Change | Receipt | What it does and does not prove |
|---|---|---|
| **Cloth asset-side repair (E1, 2026-12-07)** | `_staging/roadmap/e1_cloth_receipt.md:3-6` — "PASS — every acceptance gate satisfied; the suite's cloth red flipped to Success"; gates `:27-37` (`tethers=3716 untethered_dynamic=0 bad_anchor=0 max_tether_cm=124.668 maxdistance_hem_cm=7.2`); suite `:68-79` **270 found / 269 Success / 1 Fail**, the only red the documented red-on-purpose chase-geometry test | Proves the solver-constraint contract (`GrandpaNight.Cloth.SimConstraintsAreAuthored` green, `testrun_w99e1_nullrhi.log.copy:3864-3866`). ⛔ **Does not prove the shot's giant chrome is gone** — the E1 run was `-nullrhi` (`_staging/w99_e1_clothfix_go.ps1:36-41`), and no CS_03 render exists after 2026-10-13. ⚠ The repair is **uncommitted working-tree state** (`git status`: `M Content/GN_Character/CA_GN_Cloak.uasset`; E1 receipt §7: "No commit."). |
| **Camera-cut track exists and is bound** | `_staging/testrun_w99w5_nullrhi.log:4483-4486` — `CS_03_Dawn: scene=ok tracks=1 cut_tracks=1 (root-list only=0) event_tracks=1 counted_cuts=1`; `camera cuts across the three assets: sections=3 bound=3`; `CameraCutsAreBound` **Success** at `:4481`. Assertions: `Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp:387-407` (sections > 0, `cut_tracks >= 1`, `bound == sections`) | This is the current state of the asset on disk (`Content/GrandpaNight/Cutscenes/CS_03_Dawn.uasset`, 18 166 B, mtime 2026-12-06 19:58, re-saved by the 5.9 migration). |
| **No re-shoot after the beta0 receipt** | `_staging/roadmap/v_todos.md:32` ("no eye-count re-shoot receipt exists after 2026-10-23"); `Research/beta0_receipt_2026-10-23.md:9` still lists the dawn shot as "no camera cut (decision 3)" | The beta0 line is **stale** on the cut-track half (proven above); it remains correct that no verdict exists. The last full eye count is still AFTER2. |

### 1.3 What has NOT changed

- **Containment is unbuilt** (`w32_CS03_DECISION.md:35-45`; `v_todos.md:32`).
- **The last measured eye count is AFTER2, and it failed:** "FAIL as a Grandpa-readability count
  (~5 clearly)" over 42 unique frames (`_staging/w23_AFTER2_RECEIPT.md:27-31`); row 1 (g000 and
  g014–g016) plus g053 read as the figure; the middle block is "frame-filling chrome abstracts"
  (`:24-31`).
- **The shot is behavior-sensitive.** AFTER1 passed (24 clearly / 29 incl. slivers of 32,
  `_staging/w22_eyecounts.json`) and AFTER2 failed on the same camera and light, because the
  threat's route differed (`_staging/w23_CS03_FRAMING.md:3-8`: 1.44° → 22.39° over 55 samples,
  6/55 outside the 17.7° half-FOV, camera static at `(1550,60,415)` on every sample).
- **The chrome suspicion.** The near-lens masses subtend 4–5× a 1.9 m body at 1256–1505 cm; the
  bound cloak remains the prime suspect (`w23_AFTER2_RECEIPT.md:33-42`; `w23_CS03_FRAMING.md:23-29`).

### 1.4 The GDD contradiction is no longer a contradiction

`GDD.md:213-217` records two readings of `CS_03_Dawn` — `bindings=1` vs `binding_count 0` — and
asks for one editor opening to settle it. It is settled: a package's name table keeps every name
ever referenced (hence the `MovieSceneCameraCutTrack` strings), while the **loaded** track list had
no cut track. The current loaded list has one, bound (w99 log above). `GDD.md:225-227` is the
design intent in prose (CS_FINALE: rain stops, Grandpa at the entrance, dawn, titles); the 11 s
`CS_03_Dawn` asset is its current implementation, and the verdict is about frames, not prose.

---

## 2. The eyes-count instrument

### 2.1 The taxonomy — pre-declared, do not re-invent

`Research/cs03_render_verification_spec_2026-10-06.md:320-332`, transcribed from
`W8_RECEIPT.md:81-85`; encoded verbatim in `_staging/w22_count.py:1-13`:

| label | meaning | counted in |
|---|---|---|
| `clearly` | the hooded figure is unambiguously readable **as a figure** | `eyes_clearly` |
| `clipped` | present but cut by frame edge / beam | `eyes_incl_clipped` |
| `sliver` | an antenna or a limb only — **not** readable as a figure | `eyes_incl_slivers` |
| `empty` | no part of him | counted nowhere |

`eyes_incl_slivers = clearly + clipped + sliver` (`w22_count.py:76-78`).

⛔ `in_frustum` is **not** a label. "A frame that is in-frustum and behind a wall is not a shot"
(`author_cutscenes.py:1670`, quoted in the spec at `:333-334`).

### 2.2 The bar

```
eyes_clearly      >= 17
eyes_incl_slivers >= 20
```

Pre-declared at `_staging/w22_count.py:81-84`; restated unchanged by the decision
(`w32_CS03_DECISION.md:13-15`). Measured against it so far:

| Night | Unique frames N | clearly | incl. slivers | verdict | receipt |
|---|---|---|---|---|---|
| AFTER1 | 32 | 24 | 29 | PASS | `_staging/w22_eyecounts.json`; `w22_RECEIPT.md:18-29` |
| AFTER2 | 42 | ~5 | (not usable) | **FAIL** | `w23_AFTER2_RECEIPT.md:27-31` |

### 2.3 Where the code lives, and what each piece does

The count is **by eye, recorded by script** — the script does not classify:

1. **Capture** — `unreal.AutomationLibrary.take_high_res_screenshot(w, h, path)` from the PIE
   viewport, one PNG per sample (`_staging/w22_sweep_probe.py:633-640`). `CaptureViewport` is
   banned as a receipt: it photographs the level-editing viewport and overwrites the pose
   (spec `:226-244`; `w22_sweep.ps1:5-38`). The camera is obtained from the **live view target**
   (`pc.get_view_target()`, class `CineCameraActor`, `get_cine_camera_component()`), never by
   waiting for an actor in the world (spec `:197-224`; the probe already does this at
   `w22_sweep_probe.py:559-577`).
2. **Luma cross-check** — `_staging/w22_analyze.py`: de-duplicates byte-identical frames
   (`:97-106`), locates the largest dark silhouette above the horizon (`:31-64`), and prints
   `sky_max` / `subj_max` / `margin` per frame (`:67-89`). It answers "is there luminance
   contrast?" and "how many frames have margin ≥ +25". ⛔ It **cannot** discriminate body from
   cloak: its "subject" is the brightest blob (`w23_AFTER2_RECEIPT.md:39-42`).
3. **Eye-pair cross-check** — `_staging/w23_eyes.py`: his eyes are the only white on him, so a
   readable frame carries a symmetric bright pair in a head band derived from the located
   silhouette (`:63-148`). It prints `N/M frames carry a symmetric bright pair` and dumps
   `w23_eyes_<tag>.json`. **Reported, never the verdict** (spec `:306-312`).
4. **The count** — `_staging/w22_count.py`: a hand-authored `LABELS` dict keyed by filename with
   a one-line reason per frame (`:18-51`), the table, and the bar arithmetic (`:60-89`). The file's
   own docstring states the division of labour: "The counts are MINE, from opening every PNG with
   `read`. The numbers in the EVIDENCE columns … are there so a reader can see WHY each label was
   given — not to compute the label" (`:10-13`).
5. **Procedure** — open **every unique frame full-size** with the `read` tool; a contact sheet is
   for navigation only. This rule exists because a lane's own narrow-crop count was retracted:
   "the narrow crops missed him; the figure was there the whole time" (spec `:313-318`).

### 2.4 Three instrument traps that must be handled in the re-shoot

1. **The denominator is not fixed, and the bar is an absolute count.** 17/20 was calibrated
   against 28–32 unique states; AFTER2 had 42; a 50-frame night can clear 17 with a lower
   readable fraction than AFTER1's 24/32. The verdict stays absolute (the decision says
   unchanged), but the receipt must print **both** the count and the fraction (`24/32 = 75%`;
   `~5/42 = 12%`) so a larger N cannot silently flatter the shot.
2. **The count must run on unique frames, not samples.** The opening burst re-shoots one world
   time; `w22_analyze.py:97-106` de-duplicates by PNG bytes. AFTER1: 50 samples → 32 unique.
   AFTER2: 55 → 42.
3. **A frame labelled `empty` may be an exposure artifact, or the instrument missing him.** Two
   guards, both required:
   - **Luma row:** a frame with a blown sky or a near-black scene is named in the receipt, and
     the bar is still evaluated over the full set (excluding frames could only help, i.e. could
     game the bar).
   - **Screen projection:** compute the expected screen position of the recorded `threat_loc`
     from the recorded `cine_loc`/`cine_rot`/`fov_derived` (all already in the result JSON — see
     `w22_result_AFTER1.json` samples). If the projection says he should be on screen and the label
     is `empty`, the label needs a reason (occlusion by the beam/deck is legitimate). This is the
     direct fix for the W8 retraction class.

### 2.5 Exposure — what the auto-exposure trap means here

`Research/CAPTURE_EXPOSURE_ARTIFACT.md:12-35`: a single instantaneous capture after a camera move
or light change renders the **previous** adaptation state — "a dark scene captures as pure black,
and a dim scene captures as if floodlit". The rule (`:46-56`): hold the camera still, let the eye
adapt, use the last capture.

For CS_03 the cut's camera **is** static (`w23_CS03_FRAMING.md:16`: `cine_loc=(1550,60,415)` every
sample) and the cut is 11 s, so the burst converges. But the view target switches from the pawn to
the cine camera at cut start, so the first frames carry the pawn view's adaptation. Measured
mitigation: AFTER1's g000 already read `subj_max 214, margin +97` (`w23_AFTER2_RECEIPT.md:24-25`),
so adaptation was adequate within a sample or two on that night. Procedure consequence: do not
judge a frame as `empty` when its luma row shows a blown/black scene; name it, and gate the count
on the full set. Do **not** disable auto-exposure for the re-shoot: that would measure a look the
game does not ship.

---

## 3. Containment design

### 3.1 What containment must do (the contract)

1. At the first evaluated frame of `CS_03_Dawn`, the live `AGNThreat` is at a chosen mark, upright,
   facing a chosen yaw, and **does not move or change state for the whole 11 s cut**.
2. It must be the **shipping** mechanism — not a runtime Python/console hack used only for the
   measurement (otherwise the re-shoot measures something the game never does).
3. It must release cleanly on every exit: natural finish, `StopCutscene()`, level teardown — the
   same lifecycle coverage `DestroySequenceActor()` already has (`GNCutsceneEndpoint.cpp:926-934`).
4. It must not disturb the night after the cut: CHASE_1/CHASE_2 and the wander must resume, and a
   stale pre-cut noise must not promote him on release.

### 3.2 Option A — staged hold at a mark (recommended)

**Mechanism.** A small public seam on `AGNThreat` that pins him, tick-guarded, then releases:

```cpp
// GNThreat.h — public, beside SetThreatEnabled (:180-182)
UFUNCTION(BlueprintCallable, Category = "Grandpa|State")
void BeginStagedHold(const FVector& MarkLocation, float FaceYawDeg);

UFUNCTION(BlueprintCallable, Category = "Grandpa|State")
void EndStagedHold();

UFUNCTION(BlueprintPure, Category = "Grandpa|State")
bool IsStagedHold() const { return bStagedHold; }

// private
bool bStagedHold = false;
FVector StagedMark = FVector::ZeroVector;
float StagedYaw = 0.0f;
```

Semantics that matter, each grounded in code already on disk:

- **Pause, don't hide.** `SetThreatEnabled(false)` is the wrong primitive here: it calls
  `SetActorHiddenInGame(true)` and `SetActorTickEnabled(false)` (`GNThreat.cpp:1517-1522`) — that
  is the night-over contract, not a staging pose. Cloth, anim and the mesh must keep ticking, so
  staging keeps `bEnabled = true`.
- **Movement off, perception off.** `Perception->Deactivate()` and
  `AIC->GetPathFollowingComponent()->PauseMove()` — the same two operations `SetThreatEnabled`
  performs when disabling (`GNThreat.cpp:1524-1544`) — then `StopMovementImmediately()`.
- **Place with the level's own arithmetic.** The game mode's threat projection already computes a
  standing location as `Projected.Z + GetSimpleCollisionHalfHeight()` and teleports with
  `TeleportPhysics` (`GrandpaNightGameMode.cpp:1539-1548`). Reuse that form: the mark is authored
  as the actor (capsule-centre) location, exactly the `threat_loc` values the receipts record
  (`(624.0, 1197.0, 348.2)` in both `w22_result_AFTER1.json` and `w22_result_L_HomeDawn.json`,
  first cine sample).
- **Idle, not walk.** `PlayAnim(AnimWander, true)` explicitly, because `SetState(Wander)` early-outs
  when the state is already Wander (`GNThreat.cpp:1595-1602`) and would not replay the idle.
  `AnimWander` is the standstill sequence (`GNThreat.h:262-272`).
- **Tick guard.** In `AGNThreat::Tick` (`GNThreat.cpp:1934-1947`), before `UpdateMovement` /
  `TransitionCheck`: if staged, call `Super::Tick`, re-pin location/rotation (teleport), and
  return. The re-pin defeats gravity/step residuals and any residual move.
- **Clean release.** `EndStagedHold()`: clear the flag, `Perception->Activate()`,
  `ResumeMove()`, `StateTimer = 0`, clear `bHasNoiseLocation` / `LastNoiseTime` (so a noise heard
  before the cut cannot promote him on release — the fields are `GNThreat.h:375-384`), reset the
  wander hysteresis accumulators. Wander then picks a fresh destination on its next idle tick
  (`GNThreat.cpp:2016-2046`).

**Where it is driven from.** The game mode owns the cutscene→mark mapping; the endpoint calls it
at its three lifecycle points:

- `AGNCutsceneEndpoint::PlayCutsceneByName` — after `Player->Play()` is confirmed `IsPlaying()`
  and before `bPlaying = true` (`GNCutsceneEndpoint.cpp:873-893`). This is the same tick the
  camera-cut track first evaluates (`:871-873`), so the pose settles on the cut's first frame.
- `StopCutscene()` (`:896-915`).
- The natural-finish branch in `Tick` (`:612-621`).
- `EndPlay` (`:624-639`).

`AGrandpaNightGameMode` gains `bool StageThreatForCutscene(FName)` / `void ReleaseStagedThreat()`.
The mark table has one row:

```cpp
// GrandpaNightGameMode.cpp — the only owner of the shot's staging datum
static const FVector CS03StageMark(624.0f, 1197.0f, 348.2f);
static constexpr float CS03StageYaw = -50.8f;   // faces the lens from the mark
```

**Why `(624, 1197, 348.2)`.** It is the measured opening position of **both** committed re-shoot
nights (first cine sample of `w22_result_AFTER1.json` and `w22_result_L_HomeDawn.json`), it is
inside the authored envelope (`author_cutscenes.py:573`), and it was already rendered readable at
g000 in both nights — "g000 6.47° (PNG: figure dead-center — convention verified)"
(`w23_CS03_FRAMING.md:20`) and "g000 subj_max 214 margin +97" (`w23_AFTER2_RECEIPT.md:24-25`).
Yaw −50.8° is the bearing from the mark to the shipped lens at `(1550,60,415)`: `atan2(-1137,926)`
so he faces the camera. The alternative mark `(700,700,348.2)` (the authored "hold", `:510-514`)
is 7.58° off the aim axis and 10.6 m from the lens — a bigger figure, but it has **never been
rendered post-cloth** and its lighting is unpriced. It is the first fallback in §5.3, not the
default.

**Files that change**

| File | Change |
|---|---|
| `Source/GrandpaNight/GNThreat.h` | three public declarations + three private members |
| `Source/GrandpaNight/GNThreat.cpp` | `BeginStagedHold` / `EndStagedHold` / `IsStagedHold`; staged branch at the top of `Tick` |
| `Source/GrandpaNight/GrandpaNightGameMode.h/.cpp` | `StageThreatForCutscene` / `ReleaseStagedThreat`; the one-row mark table; log lines carrying `mark=`, `yaw=`, `applied=` |
| `Source/GrandpaNight/GNCutsceneEndpoint.cpp` | three call sites (play success, stop, natural finish) + `EndPlay` |
| `Source/GrandpaNight/Tests/GNThreatPerceptionTests.cpp` (or a new `GNNThreatStagingTests.cpp`) | `StagedHoldPinsTheMark`, `StagedHoldSuspendsAndRestoresPerception` |
| `Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp` | `StagingIsScopedToCS03`, `ReleasingRestoresWander` (game-mode seam) |

**Cost.** ~180–220 lines of C++ plus 4–6 tests; one build (`_staging/rebuild_and_launch.ps1` —
kill `:9-10`, build `:14`); one suite run. No `Content/` change, no editor authoring.

**Risks.**
- A staging leak past the cut would freeze the AI for the whole night. Mitigated by releasing on
  all four exits (the endpoint's own lifecycle audit, `DestroySequenceActor` comments
  `GNCutsceneEndpoint.cpp:926-934`, is the precedent) and by a test that asserts release.
- The teleport can pop if the player sees him before the cut takes the view target. The pop is at
  most one frame and the mark is ~8 m from the player start `(700,400,334)`; the re-shoot frames
  start at the cut, so this is a gameplay-feel risk, not a measurement risk. If it is visible, the
  remedy is to hide (`SetThreatEnabled(false)`) for the one frame between the menu closing and
  `Play()` and reveal in the same tick as playback — at the cost of a cloth-tick discontinuity,
  which is why it is **not** the default.
- The pinned pose may read as unnatural for 11 s. The authored path already holds him still for
  the first 3.6 s (`author_cutscenes.py:510-514`), so this is an extension, not a new behaviour;
  the render decides.

### 3.3 Option B — a sequence-spawned Grandpa inside CS_03

Author a spawnable skeletal-mesh actor + animation track in the sequence (the same pattern the
camera uses: `CS_03_Dawn_Cam_0` is a spawnable, `cs03_render_verification_spec_2026-10-06.md:197-224`),
and hide the live threat for the cut (`SetThreatEnabled(false)` already hides, `GNThreat.cpp:1520`).

- **Files:** `_staging/build/author_cutscenes.py` (the CS_03 dict `:449-705`; track authoring is
  already scripted — `seq.add_track(cut_cls)` at `:3254`, and `:2901-2935` documents that a
  spawnable binding cannot `binding.add_track`), the asset
  `Content/GrandpaNight/Cutscenes/CS_03_Dawn.uasset`, plus the endpoint/game-mode hide call.
- **Cost:** high. A new track class (`MovieSceneSkeletalAnimationTrack`) bound to a spawnable
  actor whose mesh is `GN_Grandpa_v43`; whether the Python authoring can set the spawnable's mesh
  binding is `UNVERIFIED`; the figure must carry the same cloak and the same scale derivation the
  live actor gets at `GNThreat.cpp:1226-1231`; the live actor must be hidden before frame 0 or two
  Grandpas exist.
- **Benefit:** the only fully deterministic option — the shot stops depending on the AI at all.
- **Verdict:** the right long-term architecture for a cutscene, but a content lane, not the one
  night the backlog asks for. Keep as the fallback if Option A's pose reads badly.

### 3.4 Option C — camera-side containment: dead by measurement

- Re-aim from the shipped station: best static aim leaves **−2.21°** az margin
  (`w24_HOLD_SOLVE.md:11-15`).
- 250 cm pullback: **+0.90°**, "certifiably thin … only with a re-solve" (`:20-23`;
  `w32_CS03_DECISION.md:41-42`), and it needs its own render because the roof obstruction is the
  same geometry, closer.
- 500 cm pullback: **DEAD by render** — roof fills the bottom half of the frame
  (`w32_CS03_DECISION.md:17-30`).
- Raising z to 470 — candidate `C (1550,60,470)`, cone 12.09°, 1/21 AABB obstruction
  (`cs03_render_verification_spec_2026-10-06.md:363-372`) — was **never rendered with a subject at
  the authored lens**, and changes the vantage rationale (floor z=250 + 163 cm eye, `:634-639`).
  Last resort, own render required.
- Widening the lens or lowering filmres: **banned** by the decision (`w32_CS03_DECISION.md:5-12`)
  and by the certification (`cs03_render_verification_spec_2026-10-06.md:517-527`).

### 3.5 Option D — runtime knob hacks: rejected

`WanderRadius = 0` pins him to `SpawnAnchor` (`GNThreat.cpp:2026-2029`), which is private and set
at `BeginPlay` (`GNThreat.h:386`) — not to a mark you choose. `SetThreatEnabled(false)` hides him
(`:1520`). Both are Python/console-only and measure something the shipped game never does; they
are not admissible as the mechanism under test.

### 3.6 Recommendation

**Option A.** It is deterministic, shipping, headless-testable, and it costs one build. The one
design decision left to the owner is the staged yaw: −50.8° (face the lens) is recommended because
the face is the horror; −84.6° (face the player at `(700,400)`) is the diegetic alternative. The
mark is data in one place, so the render can move it without touching the mechanism.

---

## 4. The re-shoot procedure on UE 5.9 (one editor lane)

### Step 0 — preconditions

- Containment (Option A) implemented, built and suite-green.
- The cloth working-tree asset present (`Content/GN_Character/CA_GN_Cloak.uasset`, 1 406 888 B,
  mtime 2026-12-07 11:52, E1 §4) — the PIE run will load it.
- Editor closed; `PackageRestoreData.json` guard in place (the editor rewrites
  `"RestoreEnabled": true` and then binds MCP without servicing it —
  `_staging/rebuild_and_launch.ps1:2-5`; the guard is `w22_sweep.ps1:144-149`).

### Step 1 — build

`_staging/rebuild_and_launch.ps1`: kills the editor (`:9-10`), builds via
`E:\GNight\.buildfix\build-msvc.ps1` (`:14`). Build before the editor, always — a UBT run after
a live editor fails in under a second with zero compile errors (AGENTS.md §2.3). The build may
also rewrite `Binaries/Win64/GrandpaNightEditor.target` (currently `BuildSettingsVersion: V7`,
`TargetBuildEnvironment: Shared`), which is the source of the 5.9 "Target Upgrade Required" modal;
pass `-unattended` regardless (§ Step 3).

### Step 2 — fork the harness; do not overwrite the receipts

New files, with the old ones untouched:

| New | Forked from | Why a fork |
|---|---|---|
| `_staging/cs03_reshoot.ps1` | `_staging/w22_sweep.ps1` | w22 is the receipt-producing script for AFTER1/AFTER2; its output dir `_staging/w16_pie` is append-only (`w22_sweep_probe.py:126-131`) |
| `_staging/cs03_reshoot_probe.py` | `_staging/w22_sweep_probe.py` | same reason; new tag and out dir so a BEFORE/AFTER frame can never collide |
| `_staging/cs03_reshoot_config.json` | `_staging/w22_sweep_config_AFTER1.json` | new lane |
| `_staging/cs03_count.py` | `_staging/w22_count.py` | the labels are per-run and hand-authored; the old file records AFTER1 only |
| output dir `_staging/cs03_reshoot/` | `_staging/w16_pie/` | append-only, lane-owned |

Exact changes in the probe:

- `OUT_DIR = r"E:\GNight\_staging\cs03_reshoot"`, `RUN_TAG = "RS1"`, filenames
  `RS1_W22_g%03d.png` (keeps the analyzer's glob working: `w22_analyze.py:96`).
- Config identical to AFTER1/AFTER2 for comparability: `shot_w 640`, `shot_h 360`, `dwell_ticks 1`,
  `window_s 45`, `night_s 420`, `run_tag RS1` (`w22_sweep_config_AFTER1.json`). ⛔ Do **not** raise
  the shot resolution for this run: 1280×720 drops the cut to ~11 frames ("the pre-declared bar
  … is arithmetically unreachable", `w22_sweep.ps1:79-87`). Record the tradeoff: 640×360 is the
  comparability choice; the spec's 1920×1080 readability argument (`:296-304`) is a separate,
  non-comparable run if ever needed.
- Adopt the lens assert as a **gate, not a warning**: `w22_sweep_probe.py:517-519` already has
  `_lens_ok`; the finish verdict must carry `lens_all_ok` and a run with any false is NOT DECIDED
  (`cs03_render_verification_spec_2026-10-06.md:259-294` — a wrong-lens receipt is the origin of
  the `5/28` confusion).
- Record per sample: `threat_loc` (already `:628-632`), `threat_staged` if `IsStagedHold()` is
  reachable through the actor, `lens`, `cine_loc`, `cine_rot`, and a `threat_screen` projection
  for the `empty`-label cross-check (§2.4).
- Keep the map assertion three ways: `editor_world_confirmed` (written by the harness from the MCP
  `get_current_level`), `pie_world`, `world_path_name` (`w22_sweep_probe.py:283-327`), plus the
  engine's own `LogPlayLevel … UEDPIE_0_<Name>` line asserted by the harness (`w22_sweep.ps1:354-357`).
  `EditorStartupMap` is the park (`Config/DefaultEngine.ini:3`) — every script boots there
  (AGENTS.md §3 trap 7).
- Keep the keep-alive (`set_keep_python_script_alive(True)`, `w22_sweep_probe.py:752-761`) and the
  slate post-tick callback (`:889`); without them the editor quits on the script's return.

### Step 3 — launch flags (the 5.9 set)

- `$exe = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'` — the 5.9 path already
  used by `_staging/w99_e1_clothfix_go.ps1:23` and the migrated `_staging/run_camcut_pie.ps1:71`.
  `w22_sweep.ps1:95` still points at `C:\Users\Ignat\UE5.8\…`, which no longer exists
  (`_staging/roadmap/v_59.md:18-19`).
- Add **`-unattended -nopause`**. Without it the editor stops at the modal "Target Upgrade
  Required" and answering No calls `EngineExit()` before any ExecCmds run; the block is gated by
  `!FApp::IsUnattended()` (*inherited*: `LaunchEngineLoop.cpp:6743`, quoted in
  `_staging/w99_e1_clothfix_go.ps1:27-35`).
- Add **`-NoLiveCoding`**, `-ForceEnablePython`, `-ModelContextProtocolStartServer`,
  `-ModelContextProtocolPort=8000`, `-ResX=1280 -ResY=720 -windowed`.
- ⛔ Do **not** add `-nullrhi` — this run exists to render. ⛔ Do **not** launch minimized: a
  minimized window has nothing to render, and 75 `take_high_res_screenshot` fires once produced
  0 files while returning a valid task every time (`w22_sweep.ps1:209-215`).
- ⛔ Do **not** use `-ExecutePythonScript`; use `-ExecCmds="gn.night.autoplay,py <path>"`, quoted
  (`w22_sweep.ps1:178-207`; the comma split and the quoted space are both load-bearing).

### Step 4 — map and PIE

- After the probe arms, `load_level /Game/GrandpaNight/Maps/L_HomeDawn`, then
  `get_current_level`; refuse to capture if the name does not match (`w22_sweep.ps1:264-272`).
  Write `editor_world_confirmed` back into the config — this is the third map assertion and must
  be captured **after** the load, not at script start (`:274-285`).
- `StartPIE` with `playMode = 'PlayMode_InViewPort'` (`:287-290`). `PlayMode_InViewPort` is the
  experiment: under `editor_play_simulate` there is no local player, the view target was
  `SpectatorPawn` for all 75 samples, and the camera-cut handler had no controller to
  `SetViewTarget` (*inherited*: `MovieSceneCameraCutGameHandler.cpp:406-409`, quoted at
  `w22_sweep.ps1:243-249`).
- The cutself-cues on the first tick after the menu closes (`bAutoCueOnMenuClose`,
  `GNCutsceneEndpoint.h:192-197`); the probe issues `gn.night.autoplay` to bring the front end
  down (`w22_sweep_probe.py:840-844`). The measured cue latency is 13.6–21.3 s, which is why the
  window is `cs_seconds + 34` and not a guess (`w22_sweep.ps1:115-125`).

### Step 5 — capture

The burst starts when the view target becomes a `CineCameraActor`; sample every tick; stop at
`CS_SECONDS + 1` (`w22_sweep_probe.py:559-648`). Expect ~50–55 samples → ~32–42 unique frames.
Then kill the editor after the probe reports `STATE` and copy the log with a bounded retry (the
engine holds `-abslog` open; a swallowed "being used by another process" turns every count into 0
from a null array — `w22_sweep.ps1:327-333`).

### Step 6 — exposure and validity checks before judging

1. `N` unique frames ≥ 20 — otherwise the bar is arithmetically unreachable → **NOT DECIDED**
   (not a fail). Report `N` from the de-duplicated set (`w22_analyze.py:97-106`).
2. `lens_all_ok` true on 100% of cine samples (`focal 37.225 ± 0.05`, `fov_prop` and `fov_derived`
   35.4 ± 0.05 — `w22_sweep_probe.py:501-519`).
3. `map_all_three_agree` true.
4. `cine_span_s` ≥ 10.5 s (the cut is 11.0 s; AFTER1 10.49, AFTER2 10.70 — a truncated cut is a
   truncated receipt).
5. Containment proof: `threat_loc` is the same value (within 1 cm) on **every** cine sample. If it
   drifts, containment failed and the run is a containment receipt, not a framing verdict.
6. Exposure: report frames whose luma row shows a blown/black scene; do not silently drop them
   (§2.5).

### Step 7 — the count

1. Build the contact sheet for navigation (fork the AFTER1/AFTER2 sheet builder).
2. Open **every unique frame full-size** with the `read` tool. Assign one label per frame with a
   one-line reason; write the labels into `_staging/cs03_count.py` (fork of `w22_count.py`, same
   taxonomy, same bar text) and run it; keep the JSON (`cs03_eyecounts.json`).
3. Run the luma table (`w22_analyze.py RS1 --json`) and the eye-pair check
   (`w23_eyes.py`-style) as **cross-checks**, reported beside the count, never used to compute it.
4. Add the screen-projection column: for every frame whose label is `empty`, state whether
   `threat_loc` projected inside the frame and, if so, what occludes him.
5. Print `eyes_clearly / N` and `eyes_incl_slivers / N`, **and the fractions**.

### Step 8 — commit the evidence

- Copy the frames to `Research/evidence/cs03_rs1/` (full-size unique frames + the contact sheet).
- `.gitignore` blankets `*.png` at **:147**; the exceptions are `!Content/**/*.png` (:153),
  `!/antag.png` (:173), `!Art/**/*.png` (:174). None covers `Research/evidence/` — commit with
  explicit paths and `git add -f`, the same recipe `1a184d0` used (spec §6; ⛔ the spec's
  `:143/:149/:169/:170` pointers are stale by +4/+5 — re-read them, do not inherit them).
- A render nobody committed is a render that did not happen (AGENTS.md §4.1).

### Step 9 — the receipt

`Research/cs03_reshoot_2026-12-XX.md`: the bar, `N`, the labels, the lens triple per sample, the
map assertion, the containment proof (`threat_loc` constant + staged flag), the exposure notes,
the cross-check numbers, the verdict, and the frames it rests on. The verdict is a claim about the
screen; the assertions above are claims about fields (AGENTS.md §4.1).

---

## 5. Acceptance

### 5.1 PASS

```
eyes_clearly      >= 17
eyes_incl_slivers >= 20
N (unique)        >= 20
lens              focal 37.225 ± 0.05, fov_prop/fov_derived 35.4 ± 0.05 on 100% of cine samples
map               all three assertions agree
containment       threat_loc constant for the whole cut
```

Additionally, and this is not optional: the passing frames must be looked at as a **shot** — the
figure must read as Grandpa, with no near-lens chrome mass in the counted frames. The eyes bar is
necessary, not sufficient; a pass with chrome in frame is a named cloth/asset defect in the
receipt, not a framing pass.

### 5.2 NOT DECIDED — no count may be reported

- The lens assert fired (any sample).
- The map assertion failed.
- `N < 20` (bar arithmetically unreachable).
- The cut was not reached or `cine_span_s < 10.5`.
- Containment not proven (`threat_loc` moved).
- The screenshots fired but no files exist (the known minimized-window failure shape).

These are run-validity failures, not shot failures (`cs03_render_verification_spec_2026-10-06.md:492-499`).

### 5.3 FAIL — the ordered ladder, with the measured costs

1. **Move the mark, not the camera** (the free variable containment unlocks). Candidate marks, all
   observed positions inside the authored envelope (`author_cutscenes.py:533-577`) and inside the
   17.7° half-FOV: `(700,700,348.2)` (7.58° off axis, 10.6 m, the authored hold), `(563,1075)` (1.24°,
   14.2 m), `(315,974)` (8.05°, 15.4 m). Cost: one data line + one editor night (~15 min). Each mark
   needs its own render — no blind copy of a station or a yaw.
2. **250 cm pullback** at `(1720,-123,429)`, yaw 132.94: +0.90° az margin, figure ~147 px
   (`w24_HOLD_SOLVE.md:20-23`). Certifiably thin and it needs its own render because the roof
   obstruction is the same geometry, closer (`w32_CS03_DECISION.md:40-42`).
3. **Raise the camera** to candidate `C (1550,60,470)` (cone 12.09°, 1/21 AABB obstruction,
   `cs03_render_verification_spec_2026-10-06.md:363-372, 433-436`) — never rendered with a subject
   at the authored lens; its own re-shoot and a new vantage rationale required.
4. **Escalate to the owner** with the numbers. ⛔ Do not lower the bar, do not lower filmres, do
   not widen the lens (`w32_CS03_DECISION.md:5-12`; `cs03_render_verification_spec_2026-10-06.md:517-527`).
5. ⛔ Do **not** spend a night on a pure re-aim from the shipped station: it is dead by arithmetic
   (best −2.21°, `w24_HOLD_SOLVE.md:11-15`).
6. ⛔ Do **not** author the 500 cm pullback: dead by render (`w32_CS03_DECISION.md:17-30`).

The spec's old "≤13 clearly → REVERT" row (`:498`) was written against the V0/V1 matrix and does
not transfer verbatim — the V0 vantage is the route-volume defect the current station replaced.
The actionable ladder above replaces it; an honest "no candidate clears 17/20, here are the
numbers" is a valid outcome.

---

## 6. Risks and `UNVERIFIED` items

| # | Item | Why it is UNVERIFIED |
|---|---|---|
| 1 | **The giant chrome is gone.** | E1 is an asset-side, `-nullrhi` acceptance run (`e1_cloth_receipt.md:27-37,68-79`); no CS_03 render exists after 2026-10-13. The count will show it; a pass with chrome is not a framing pass (§5.1). |
| 2 | **5.9 PIE has never run.** | No 5.9 level load / PIE / night receipt exists (`v_todos.md:35` R1, quoting `Research/handover_2026-11-26.md:531`). The migration re-saved the maps and the cutscenes (mtimes 2026-12-06 19:58) but drove only the suite. |
| 3 | **MCP `load_level` / `StartPIE` work on 5.9.** | `_staging/run_camcut_pie.ps1` was migrated by exe path only (`:71`); no 5.9 run receipt. The toolset names `editor_toolset.toolsets.scene.SceneTools` / `EditorToolset.EditorAppToolset` (`w22_sweep.ps1:252-253`) are unproven on 5.9. Fallback if PIE cannot start: the run is blocked, not "failed". |
| 4 | **The 5.8 Python surface survives in 5.9.** | `EditorLevelLibrary.get_pie_worlds`, `AutomationLibrary.take_high_res_screenshot`, `PlayerController.get_view_target`, `get_cine_camera_component`, `register_slate_post_tick_callback` — all measured on 5.8 (`w22_sweep_probe.py:330-348, 889`); no 5.9 Python run exists. |
| 5 | **`-unattended` + a windowed RHI session still screenshots.** | E1 used `-unattended` only with `-nullrhi` (`w99_e1_clothfix_go.ps1:36-41`). If `take_high_res_screenshot` fires and writes nothing, the run is NOT DECIDED and the flag must be A/B'd in a Quick run. |
| 6 | **The mark is lit and composed post-cloth.** | `(624,1197)` was readable at g000 in AFTER1 **and** AFTER2 (`w23_AFTER2_RECEIPT.md:24-25`; `w23_CS03_FRAMING.md:20`), both pre-E1. No post-fix render. |
| 7 | **A staged, non-wandering figure looks natural for 11 s.** | A design judgement from frames; no render exists. The authored path already holds him 3.6 s (`author_cutscenes.py:510-514`). |
| 8 | **The staged teleport is invisible in gameplay.** | At most one frame between menu close and the cut; not measured. Not a measurement risk (the burst starts at the cut). |
| 9 | **Release covers every exit.** | Proposed, not implemented. Tests + the re-shoot log (`stage … applied=1` / `release … applied=1`) must prove it; a leak would freeze the AI for the night. |
| 10 | **The 250 cm fallback station's occlusion.** | Priced statically (+0.90°) but never rendered; the roof geometry is the same one that killed 500 cm (`w24_HOLD_SOLVE.md:26-29`; `w32_CS03_DECISION.md:40-42`). |
| 11 | **The count at 640×360 is a readability judgement at 124–150 px.** | The spec recommends 1920×1080 for judging (`:296-304`) but that costs frames; this run keeps 640×360 for comparability with AFTER1/AFTER2 and records the tradeoff. |
| 12 | **Engine line numbers quoted above** (`LaunchEngineLoop.cpp:6743`, `MovieSceneCameraCutGameHandler.cpp:406-409`, `EditorPythonExecuter.cpp:71-78`). | **Inherited** from the receipts/scripts that measured them; several are 5.8 pointers. The behaviours are what the procedure relies on; re-verify the pointer against `E:\fortnite\UE_5.9` before citing them as 5.9 facts. |

---

## 7. One-paragraph handover

The dawn shot is one night away from a verdict, and the night is only meaningful if the antagonist
is held where the shot was designed for him. Build the staged-hold seam (§3.2), stage him at
`(624,1197,348.2)` facing the lens for `CS_03_Dawn`, release on every endpoint exit, build, and run
one forked w22 night on 5.9 with `-unattended`, a normal window, RHI on, `640×360`, tag `RS1`.
Before judging: `N ≥ 20`, the lens triple asserted on every sample, the map asserted three ways,
`threat_loc` constant, exposure artefacts named. Then open every unique frame with `read`, label it
`clearly/clipped/sliver/empty` with a reason, and count against `≥17 / ≥20`. Pass and look at the
shot as a shot; fail and move the mark before touching the camera, because the camera moves that
were priced are dead — re-aim by arithmetic, 500 cm by render — and the bar does not move.
