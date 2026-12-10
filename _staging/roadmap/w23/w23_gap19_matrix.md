# w23 — GAP-19 certification matrix (executable)

**Status of record for this document.** GAP-19 was ruled **R-A — keep the binary gate by
design** on 2026-12-10 (`docs/ROADMAP.md:683`). The design of record is
`_staging/roadmap/w22/gap19_hearing_occlusion_design.md` (§4 options, §5 M0–M8, §6 how to run).
That design's own closing sentence is the premise of this file: **"what remains is certification,
not code."**

This file turns §5 of that design into an executable matrix: per arm, the hypothesis, the exact
action that emits the noise, the log lines the **current** tree can actually print, the pass/fail
as a comparison of two numbers, and the sabotage control that must turn the arm red if the gate
is broken. The companion driver is `_staging/roadmap/w23/gap19_pie_driver.py`.

**Everything cited here was re-read in this session (2026-12-10).** Line numbers are from HEAD
`475c8bf` unless a path says otherwise. Where a fact could not be read, the row says
`UNVERIFIED` — it is a hole in the register, not a rounding error.

---

## 1. The model under test, in one paragraph

`UAISense_Hearing::ReportNoiseEvent` registers a stimulus; each listener's digest tests
`DistToSoundSquared > HearingRangeSq * Square(ClampedLoudness)` (`AISense_Hearing.cpp:147`, quoted
from the source in `GNThreat.h:88-93`). There is **no occlusion, no line trace, no distance curve,
no falloff** — audible ⇔ `D3 <= HearingRange × Loudness`, linear in loudness. The listener point is
the **eye**: `FPerceptionListener::CacheLocation()` → `GetLocationAndDirection` →
`OwnerActor->GetActorEyesViewPoint` → `APawn::GetPawnViewLocation()` =
`GetActorLocation() + FVector(0,0,BaseEyeHeight)` (`Pawn.cpp:355-358`; design §1.3, lines 102-121).
`AGNThreat` derives from `ACharacter` (`GNThreat.h:29`) and `ACharacter` does **not** override
`GetPawnViewLocation` (grep in `Character.cpp` for the symbol: no match), so the pawn formula is
the one that runs. **`BaseEyeHeight` is read live by the driver** (`base_eye_height`, nominally 64
cm — `GNThreat.cpp:469`'s own comment); a boundary computed from actor origins is off by that
height.

The handler is `AGNThreat::OnPerceptionUpdated` (`GNThreat.cpp:2120-2175`): gate `:2127-2130`;
`sensed` branch `:2132`; **tracking writes before any threshold** `:2142-2145`; thresholds
`:2152-2154` (`Stalk ≥ 0.30`, `Charge ≥ 0.75`, charge-on-loud `:81`); promotions
Charge-from-Wander/Stalk `:2156-2163`, Stalk-from-Wander `:2164-2167`, Stalk-from-Retreat
`:2168-2173`. `SetState` is the only transition funnel and logs exactly
`[GNLog] threat state -> %s` (`:1866`) — **with no reason field** (I-3 absent). The second
hearing-driven transition is in `TransitionCheck`: Stalk commits to Charge after
`NoiseSilenceWindow` of silence when the last noise was charge-class (`:2619-2633`), and Stalk
gives up at `StalkGiveUpTime` (`:2614-2617`). Charge times out at `ChargeTimeout` (`:2636-2640`);
Retreat expires at `RetreatDuration` (`:2644-2649`).

The live loudness table in the shipped park (Normal, rain `0.75`, no puddle) is composed in
`AGNCharacter::GetGaitNoiseLoudness` (`GNCharacter.cpp:2420-2437`), which forwards to
`ComputeGaitLoudness` (`:2402-2418`, crouch **then** sprint) and
`ComposeFootstepLoudness` (`:2439-2449`, rain then puddle):

| gait | arithmetic | loudness | reach = 4000 × L |
|---|---|---|---|
| crouch | 0.55 × 0.45 × 0.75 | 0.185625 | **742.5 cm** |
| walk | 0.55 × 0.75 | 0.4125 | **1650 cm** |
| sprint | 0.55 × 3.0 × 0.75 | 1.2375 | **4950 cm** |
| landing | 0.9 × 0.75 | 0.675 | 2700 cm — **below the 0.75 charge gate** |

The w92 run measured `walk 0.5500` / `sprint 1.6500` (`_staging/w92_runC.log:2025`, `:2055`),
i.e. the **rain-free** values — the U4 gap. The M0 census exists to settle which values the
current build really emits; the numbers above are the arithmetic, not a receipt.

---

## 2. What the current tree can and cannot observe

The w22 design proposed instrumentation **I-0…I-5** (§3, lines 175-290). **None of it is in the
tree**: `Source/` has zero `noise emit`, zero `threat heard`, zero `promote=` and zero
`sensed=0` lines. The matrix therefore has to be run against **product log lines plus the
reflection surface**, and the design's richer receipts are marked for what they are.

| design instrument | in tree? | current-tree substitute used here | what stays blocked |
|---|---|---|---|
| I-0 config census | no | live `get_editor_property` on the threat and the pawn; `threat difficulty preset=…` (`GNThreat.cpp:1666-1670`) | the authored-vs-preset provenance of the character's multipliers |
| I-1 emission line with distance | no | the driver computes D3 from the two positions in the emission frame and prints it | the engine's own `ReceiverLocation`-to-`StimulusLocation` number |
| I-2 receipt with `dist`/`loudness` | no | promotion line + live state read + (when callable) `GetCurrentlyPerceivedActors` | the handler-side receipt, and the `sensed=0` expiry line |
| I-3 promotion reason | no | the **timing signature** (silence ≥ `NoiseSilenceWindow`) plus the state names before/after | the literal `reason=silence_commit` / `reason=noise_stalk` strings |
| I-5 counters | no | move-request `dest=` as a tracking proxy; the sense query for heard/expired | `bHasNoiseLocation`, `LastNoiseLoudness`, `LastNoiseTime` as numbers |

**Two reflection capabilities are reasoned from C++ metadata and have never been called from
Python in this project** (grep over `_staging/**/*.py`: 0 hits for `report_noise_event`, 0 for
`get_currently_perceived_actors`):

- `unreal.AISense_Hearing.report_noise_event(...)` — static `UFUNCTION(BlueprintCallable)`
  (`AISense_Hearing.h:105-106`).
- `unreal.AIPerceptionComponent.get_currently_perceived_actors(sense_class)` —
  `BlueprintCallable` with an out-array (`AIPerceptionComponent.h:371-376`).

The driver **capability-probes both at run time** and reports
`PROBE api=ok|missing`, `SENSE api=ok|missing`. If `report_noise_event` is missing the run is
`INSTRUMENT FAILED`, never a product verdict; the recorded fallback is the design's own §6.1
vehicle, a dev-only `gn.hearing.probe` console command in C++ (not in the tree, not this lane).

---

## 3. Common rig (applies to every arm)

- **Map** `L_ParkNight`, asserted **three independent ways**: (1)
  `LevelEditorSubsystem.get_current_level()` at boot, (2) the engine's own
  `LogPlayLevel … UEDPIE_0_L_ParkNight` copy line in the session window, (3) the PIE world's
  literal path name (`world.get_path_name()`, e.g.
  `/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.UEDPIE_0_L_ParkNight`). `EditorStartupMap` is the
  park (`Config/DefaultEngine.ini:3`), so booting there is expected — the assertion is still the
  rule (`AGENTS.md` §3 trap 7).
- **Difficulty/phase** Normal / Park (identity row); the driver records the live preset line and
  every live tuning member, and refuses to score against assumed constants.
- **Player** the real `GNCharacter` spawned by the real GameMode at the authored start
  `PlayerStart_0` = `(0.0,-1000.0,103.1)` (falls to `(0,-1000,101.3)`); the driver **never
  spawns a substitute pawn**, it verifies the one the product made and prints its distance from
  the authored start.
- **Threat** the one `AGNThreat` in the world; the driver asserts exactly one and prints class,
  location and state. A missing threat ends the session.
- **The chase script is disarmed for the hearing arms.** `bChaseEmitsLure`
  (`GrandpaNightGameMode.h:308-309`) is written `False` and read back. Reason: the beat's lure is
  a **product-authored 2.0-loudness emission at the player's position with reach 8000 cm**
  (`GrandpaNightGameMode.h:336-337`; measured `_staging/w93_lure_run.log:2046`, promote at
  `:2054`), i.e. an unconditional confound that always promotes. With the lure off, a scheduled
  beat writes no AI state (the `declared, not forced` contract, `GNThreat.h`'s chase comment and
  `Tests/GNChaseTests.cpp`), so the night clock can run without contaminating the hearing arms.
  The packaged real-input lane re-runs M1/M5 with the lure ON as the product-config check.
- **Reset ladder** (the product's own paths, never a state poke): Stalk → Wander at
  `StalkGiveUpTime` 14 s (`GNThreat.cpp:2614-2617`); Charge → Wander at `ChargeTimeout` 12 s
  (`:2636-2640`); Retreat → Wander at 8 s (`:2644-2649`). For M2/M3 only, the driver writes
  `StalkGiveUpTime=1.0` / `ChargeTimeout=2.0` **to shorten the reset**, reads each back, and
  restores it before any arm that measures those timers (M6b, M7c). The gate under test
  (`HearingRange`, the two loudness thresholds, the loudness value) is never written.
- **Placement and the landing trap.** A player teleport can drop the pawn a few centimetres, and
  `Landed()` emits `LandingNoiseLoudness × rain = 0.675` (`GNCharacter.cpp:1213-1217`) — above the
  stalk threshold, so an unnoticed placement would promote the threat before the arm. The driver
  (a) places at the **measured body offset** of the standing pawn (floor + `dz`, read from the
  pawn itself), and (b) after every teleport runs `settle_wander` — if the state left Wander, it
  waits out the product's own give-up before measuring. A sample whose `state_before` is not
  `wander` is scored `VOID`, never silently reused.
- **Charge safety.** A Charge moves at the **player's live position** (`GNThreat.cpp:2347-2359`),
  not the noise point. Before any arm that can produce a Charge the player is placed at the
  farthest nav-projected corner ≥ 4500 cm from the threat, and the driver reacts to the
  `threat state -> Charge` line by teleporting him out again. With `ChargeTimeout` 12 s and
  `ChargeSpeed` 520 (`GNThreat.h:175`, `:222`) a charge covers ≤ 6240 cm, so a ≥ 4500 cm start
  plus a same-frame reaction cannot be caught.
- **Surface / puddle.** The loudness has **no surface term** — only gait × rain × puddle
  (`GNCharacter.cpp:2435-2449`). **There are no puddle volumes in any shipped map**: a binary
  scan of `L_ParkNight`, `L_FactoryNight`, `L_TowerNight`, `L_HomeDawn` for `Puddle` returns **0**
  in all four, with `PlayerStart` returning 3/2/3/3 as the positive control (this session). Every
  arm therefore runs on dry ground by construction, and the driver still reads
  `pawn.is_in_puddle()` per emission and marks a sample `VOID` if it is ever true. The brief's
  "crouch-in-puddle" leg is **VOID — no puddle exists**; that is a measured closed row, not an
  omission.
- **Heard, in two populations.** Primary = `GetCurrentlyPerceivedActors(UAISense_Hearing)`
  contains the player at +0.5 s (the sense's own gate). Fallback = the state promotion the gate
  drives (valid for every gait at or above `StalkHearingThreshold`). The driver prints
  `heard_mode=sense|promote` and the verdict is computed within one population only.
- **Fresh stimulus between samples.** `HearingMaxAge` is 4.0 s (`GNThreat.h:155`) and is
  re-applied to the sense in BeginPlay (`GNThreat.cpp:1525`, `:1540`). Every sample is preceded by
  a check that the sense list is empty (sense mode) and every emission is ≥ 4.35 s after the
  previous registered one.
- **`VOID` vs `FAIL`.** `VOID` = the instrument could not make the measurement (no API, no
  blocker, no footstep, an unsafe precondition). `FAIL` = the measurement was made and the model
  did not hold. A run whose M0 or M1 is not green is `INSTRUMENT FAILED` and every null below it
  is void (design §5, M1's own rule).

---

## 4. M0 — census (no emissions)

**Hypothesis.** The live configuration is the one the tables say, and the three gait loudnesses
are strictly ordered and compose as authored.

| field | source | pass bar |
|---|---|---|
| `hearing_range`, `base_eye_height`, `attack_distance`, the two thresholds, `b_charge_on_loud_noise`, `hearing_max_age`, `stalk_commit_delay`, `noise_silence_window`, `stalk_give_up_time`, `charge_timeout`, `retreat_duration`, the three flashlight scalars, the three speeds | `threat.get_editor_property(...)` | all present; printed with values |
| `rain_masking_factor`, `puddle_noise_multiplier`, `footstep_noise_loudness`, `crouched_noise_multiplier`, `sprint_noise_loudness_multiplier`, `landing_noise_loudness` | `pawn.get_editor_property(...)` | all present |
| live crouch/walk/sprint | `pawn.get_gait_noise_loudness(bSprint,bCrouch)` | three values, strictly ordered, each equal to the composition (±1e-4) |
| preset line | `[GNLog] threat difficulty preset=… phase=… hearing=… attack=…` (`GNThreat.cpp:1666-1670`) | present; its `hearing=` equals the live `hearing_range` (±0.1) |
| puddle | `pawn.is_in_puddle()` | `False`, and the map scan says 0 volumes |

**Pass (numbers):** `missing == 0` **and** `crouch < walk < sprint` **and**
`|getter − expected| ≤ 1e-4` for all three **and** `|preset.hearing − live.hearing_range| ≤ 0.1`.
Failure is `INSTRUMENT FAILED`, not a verdict about the product.

**Sabotage control.** Rename/remove one required property in a scratch build (or load a
`BP_Character` that carries a different `FootstepNoiseLoudness`) → M0 must go red with
`missing=1` or a composition mismatch; if it stays green the census is reading cached/assumed
values and every number below it is untrustworthy.

**Current tree:** fully executable. This is the arm that closes **U4** (the live rain value) and
**U5** (Blueprint overrides of the character's multipliers), because it reads the instance, not
the CDO.

---

## 5. M1 — positive control (must pass or the night is void)

**Hypothesis.** A real player footstep at close range is heard through the real sense and promotes
`Wander → Stalk`.

**Action (real verb).** Player teleported to ≈ 700 cm from the threat's eye, on the floor, dry;
hold **W** (the `GNIA_Move` action, `GNCharacter.cpp:406-408`) for at most 1.8 s — the driver
calls `APawn::AddMovementInput` + `SetSprintHeld(False)`, the same two BlueprintCallable calls the
C++ verb driver makes. A footstep fires every `FootstepIntervalDistance` = 120 cm
(`GNCharacter.h:1674`; call site `GNCharacter.cpp:570-573`) at `WalkSpeed` 240 cm/s ≈ 0.5 s. Stop
the input the frame the line appears and teleport away.

**Expected line (current tree, real):**
```
[GNLog] chase noise gait=walk loudness=0.4125 sprintMult=3.00
[GNLog] threat state -> Stalk
```
(the loudness field is `%.4f`, `sprintMult=%.2f` — `GNCharacter.cpp:2950-2953`; the promotion line
is `GNThreat.cpp:1866`.)

**Pass (numbers):** `|line_loudness − live_walk| ≤ 1e-4` **and** `300 ≤ D3 ≤ 0.75 × reach` **and**
the next state is `Stalk` within 1.0 s. `D3` is computed by the driver from the eye and the
player's location in the emission frame; `reach = live_range × live_walk`.

**Sabotage control.** `HearingRange` 4000 → 100 (a live write, read back): the 700 cm step must
**not** promote and M1 goes red. If it stays green, either the range is not reaching the sense
digest (the constructor-only assignment defect `GNThreat.cpp:1504-1540` exists to prevent) or the
state was already Stalk and the driver reused it — which is why `state_before` is printed.

**Current tree:** fully executable with real input paths; no I-line needed.

---

## 6. M2 — the range boundary, walk (the decisive arm)

**Hypothesis.** The accept/reject boundary is exactly `reach = HearingRange × live_walk_loudness`,
binary, with **no falloff**: every sample at `D3 ≤ reach` is heard and every sample at
`D3 ≥ reach` is not, and the transition sits inside a ±25 cm bracket around `reach`.

**Action (probe emission).** Eight points per sweep at
`D = reach + {−100, −75, −50, −25, +25, +50, +75, +100}` cm, on the horizontal ray from the
threat's eye **away from the player**, emitted at **eye height** (`dz = 0` by construction) with
the loudness read from the live getter at the emission frame:
`unreal.AISense_Hearing.report_noise_event(world, point, live_walk, pawn, 0.0, "gap19_<seq>")` —
the same static the product calls at `GNCharacter.cpp:2957`, with `MaxRange = 0` (unlimited, the
product's own four-argument default). Three sweeps.

> Deviation from design §6.1 step 2, recorded on purpose: the design's C++ probe teleports the
> **player** and emits at his location. The Python driver emits at the computed point instead.
> The engine treats the noise location identically; the handler consumes
> `Stimulus.StimulusLocation`/`Strength` and only requires a valid instigator. This buys an exact
> `D3` (no teleport settle, no 3 cm actor drift) and removes the kill risk. The real-footstep
> geometry (`dz ≈ −80 cm` between the eye and a body-height step) is covered by M1/M5, so the
> probe's `dz = 0` is not the only geometry exercised.

**Expected lines.** The sense gate itself prints nothing. The observable is the promotion:
```
[GNLog] threat state -> Stalk      (heard sample)
(nothing)                          (rejected sample; the state stays Wander)
```
In sense mode the driver reads `GetCurrentlyPerceivedActors` directly and the promotion is
corroboration.

**Pass (numbers).** For every sample, `heard == (meas_d ≤ reach)`; `mismatches == 0`, where a
sample whose `|meas_d − reach| < 25` is **tolerated** (float/eye-height band, design §5 M2) and
counted separately; at least one heard sample with `meas_d ∈ (reach−100, reach]` (bracket low) and
one unheard with `meas_d ∈ [reach, reach+100)` (bracket high). **Refutation:** any `heard` at
`meas_d ≥ reach + 25`, or any unheard at `meas_d ≤ reach − 25`, with M1 green.

**Sabotage control.** Restore the historical defect in the handler — `LastNoiseLoudness = 1.0f`
(the hard-coded strength the comment at `GNThreat.cpp:2138-2141` records): the reach becomes the
raw range 4000 and every `+25…+1000` sample is heard, so M2 goes red while M1 stays green. This
is exactly the discrimination M1 cannot make.

**Current tree:** executable. Cost in promote mode: per sweep, 8 samples × (shortened give-up
1 s + 0.9 s poll) ≈ 16 s, so one sweep per session, 3 sessions when the heard-observable is the
promotion. Without the reset write: ~120 s for ONE sweep — the driver still runs one sweep per
session (the write is reported and the sweep proceeds at the natural 14 s give-up).

---

## 7. M3 — the range boundary, sprint

**Hypothesis.** Same law at `reach_s = HearingRange × live_sprint`, ≈ 4950 cm on a rainy park
night. The state goes `Charge`, so the state is not the receipt — the sense gate is.

**Action.** Same probe geometry and order as M2 at `D = reach_s ± {25,50,75,100}`; loudness = live
sprint; the player is parked at the farthest corner ≥ 4500 cm because a Charge runs at **him**
(`GNThreat.cpp:2347-2359`). `ChargeTimeout` is written to 2.0 s for this arm (read back,
restored) so each Charge resets in 2 s instead of 12.

**Expected lines.** `[GNLog] threat state -> Charge` for heard samples; nothing for rejected
ones. In sense mode the sense list is the receipt.

**Pass.** Identical numbers to M2 with `reach_s`.

**Sabotage control.** Same `LastNoiseLoudness = 1.0f` revert → the boundary moves to 4000 cm and
the `+25…+1000` samples (all < 4000) are heard → M3 red. Second control: set
`SprintNoiseLoudnessMultiplier` 3.0 → 1.0 on a scratch pawn → `reach_s` collapses to 1650 and the
samples at 4950 must all be unheard; if any is heard the loudness axis is severed.

**Current tree:** executable; the far-corner rule and the timeout write are recorded
configuration, not product changes.

---

## 8. M4 — occlusion through a proven blocker

**Hypothesis (R-A, the ruling).** A wall between the eye and the noise changes **nothing**: both
the clear and the blocked sample at the same `D = 1000 cm` are heard, with the same loudness and
the same promotion.

**Action.** The driver discovers the geometry rather than hardcoding it: 36 bearings at 1000 cm
from the eye, each traced `unreal.SystemLibrary.line_trace_single` on the visibility channel
(`TRACE_TYPE_QUERY1`), ignoring the threat and the player. A **blocked** bearing (hit) and a
**clear** bearing (no hit) are selected and each is proven **5/5** by five traces of the same
segment. Then 5 alternating pairs: clear emission, blocked emission, same loudness (live walk),
same `D = 1000`. If no blocked bearing exists the arm is `VOID — no_blocker_found`.

**Expected lines.** Promotions only:
`[GNLog] threat state -> Stalk` after each emission (both arms), never a difference between them.
The trace proof is printed by the driver: `M4 blocker hit=<actor> blocked=5/5 clear=0/5`.

**Pass (numbers).** `blocked_count == 5` **and** `clear_count == 0` **and** for all 10 samples
`heard == 1` with the loudness identical to the live walk value. An occluded sample that is
**not** heard while the clear one is → the R-A model is refuted by measurement and the row is
reported as `FAIL (R-A REFUTED)`; it must be re-derived before any claim is made (design §5 M4's
own rule).

**Sabotage control.** Implement R-B in a scratch build — a `LineTraceTestByChannel` in
`OnPerceptionUpdated` that **drops** the stimulus when blocked. The blocked arm must go unheard
and `bHasNoiseLocation` must not move; M4 is the arm that distinguishes R-A from R-B, so it is
also the regression test for the fallback option.

**Current tree:** executable; 10 emissions per repeat, 5 repeats. Under R-A every emission
promotes, so the reset cost dominates: with the shortened give-up write, ~20 s per repeat.

---

## 9. M5 — Stalk from a real walk step (closes U2)

**Hypothesis.** A real walk step is heard at a distance where the arithmetic says it must be
(`D3 ≤ reach`) and promotes `Wander → Stalk` — the leg the w92 packaged run never observed (its
walk step at `_staging/w92_runC.log:2025` did not promote, and that line carries no distance;
U2 in design §2).

**Action (real verb).** Player placed at ≈ 1000 cm from the eye on the floor, dry; hold **W**
(`GNIA_Move`) until the `chase noise gait=walk` line (≤ 1.8 s), stop, read `D3` in that frame,
teleport away. Expected line: the same two lines as M1. The pass requires
`line_loudness == live_walk` (±1e-4) and `300 ≤ D3 ≤ reach − 100`, so the sample is unambiguously
inside the walk reach and above the kill radius (`AttackDistance` 220).

**Pass (numbers).** The two lines exist, the loudness matches, `D3` in the bracket, and the state
becomes `Stalk` within 1.0 s with **no** `Charge` in that window.

**Sabotage control.** `StalkHearingThreshold` 0.30 → 0.60 (live write, read back): a walk at
0.4125 must no longer promote, so M5 (and M1) go red while a sprint sample still charges. This is
the exact revert the headless test `WalkStalksAndSprintCharges` uses for the same claim.

**Current tree:** executable. This is the arm that turns the w92 non-promotion into a measured
answer: if M5 is green, that walk step was simply out of reach (or rain-masked), and the row
says so.

---

## 10. M6 — below-threshold is tracked, not ignored

### M6a — a crouch does not promote, and it does refresh the fix

**Hypothesis.** A crouch step (0.185625) is heard but does not promote out of Wander
(`GNThreat.cpp:2147-2151`), and when he is already Stalk a crouch **does** move the tracking
point — the "crouch is local, not silent" contract.

**Action (probe).** (a) From Wander, emit the live crouch loudness at `D = min(500, 0.6 ×
reach_crouch) = 445 cm`. (b) From a walk-induced Stalk at W1, emit the live crouch loudness at a
second nav-projected point W2 ≈ 900 cm from the eye and ≥ 800 cm from W1.

**Expected lines.** (a) nothing (the state stays Wander). (b)
```
[GNLog] threat move request state=Stalk result=… dest=(W2…) dist=… accept=440.0cm …
```
(`GNThreat.cpp:585-593`; the `dest=` field is at `%.0f` precision and the request is issued only
when `bMoveIdle` — `:2328-2338` — so the retarget arrives after he reaches W1, ≤ ~10 s).

**Pass (numbers).** (a) `crouch_loudness < StalkHearingThreshold` printed as the comparison, and
`state_after == wander`. (b) `state == stalk` throughout and a move request with
`|dest − W2| ≤ 150 cm` appears after the crouch emission, within 12 s. Sub-arm (b) is the
current-tree substitute for the design's `bHasNoiseLocation=1` / `LastNoiseLoudness=crouch`
(I-5 is absent); if the retarget never appears the row is `VOID — no_retarget`, and the I-5
instrumentation is the named unblock.

**Sabotage control.** `CrouchedNoiseMultiplier` 0.45 → 1.0 (live write): the crouch becomes
walk-class and promotes → M6a(a) red. For (b): clear `LastKnownNoiseLocation` in the handler on
every below-threshold stimulus (a scratch edit) → no W2 request → M6a(b) red.

### M6b — a crouch does not demote a Charge

**Hypothesis.** "Silence is not an all-clear": a crouch heard while Charging neither clears nor
demotes him (`GNThreat.cpp:2156-2173` only promote; nothing demotes).

**Action (probe).** Enter Charge with a live sprint-loudness probe at 2000 cm; then emit the live
crouch loudness at 650 cm from the (now charging) threat. The player is at the far corner, so the
Charge runs at him, not at the probe point.

**Expected lines.** `[GNLog] threat state -> Charge` from the sprint; **no** state line from the
crouch; `[GNLog] threat state -> Wander` at the Charge timeout.

**Pass (numbers).** `sprint_loudness ≥ ChargeHearingThreshold` (printed as the comparison), the
state is `charge` at **both** +0.25 s and +0.5 s after the crouch, no `Attack`, and the state
returns to `wander` within `ChargeTimeout + 1.5 s`.

**Sabotage control.** Add a demotion on a below-threshold stimulus in a scratch handler (the
`else` half of `:2152-2173`) → the crouch drops him to Wander and M6b goes red.

**Current tree:** executable for the no-demotion half. The tracking-refresh half (`LastNoiseLoudness`
updated by the crouch) is **I-5-blocked** and stays out of the verdict.

---

## 11. M7 — silence: expiry, commit, and the walk exception

### M7a — expiry is not a reset

**Hypothesis.** After a heard noise, the sense expires at `HearingMaxAge` (4 s) but the handler's
fix **survives**: the state stays Stalk and the move destination remains the last noise point.

**Action.** Emit a live walk at a nav-projected W1 ≈ 1000 cm → `Stalk`. Stay silent.

**Expected lines.** `[GNLog] threat move request state=Stalk … dest=(W1…)` **after** the expiry
(no expiry line exists in the current tree — U6). The driver prints the sense list at +0.5 s and
+4.6 s: `sense=[GNCharacter_0]` then `sense=[]`.

**Pass (numbers).** At +0.5 s the sense contains the player; at +4.6 s it does not; the state is
still `stalk` at +4.6 s; and at least one move request with `|dest − W1| ≤ 150 cm` appears after
the +4.2 s mark. If `get_currently_perceived_actors` is not callable the expiry half is
`VOID — no_sense_api` (the retention half alone cannot distinguish "expired" from "never heard").

**Sabotage control.** Add the natural-looking `else` branch the handler lacks — on
`!WasSuccessfullySensed()` clear `bHasNoiseLocation` (a scratch edit) → the post-expiry request
disappears and M7a goes red. This is the "expiry is not a reset" regression test.

### M7b — silence commits a charge (the route corrected)

**Hypothesis.** A charge-class noise heard in **Retreat** promotes to Stalk, and after
`max(NoiseSilenceWindow, StalkCommitDelay)` of silence the Stalk commits to Charge
(`GNThreat.cpp:2619-2633`).

> **The design's M7b premise cannot execute, and this matrix corrects it with the source it
> cites.** Design §5 M7b says "walk to Stalk, then one sprint step (charge-class), then silence."
> A charge-class stimulus heard in **Stalk** promotes to Charge **immediately**
> (`GNThreat.cpp:2156-2163`), so no silence is ever observed. The only route into Stalk with a
> charge-class `LastNoiseLoudness` is the Retreat branch (`:2168-2173`), which promotes on the
> **stalk** threshold (0.30) while `LastNoiseLoudness` stays whatever was heard — e.g. 1.2375.
> **Second correction:** a rainy **landing** is 0.9 × 0.75 = **0.675**, below
> `ChargeHearingThreshold` 0.75 (`GNCharacter.cpp:1210-1216` says so in its own comment), so the
> obvious "jump in Retreat" route cannot arm the commit either. The executable route is a
> **sprint step during Retreat**.

**Action (real verbs).**
1. Player placed 1500 cm from the threat along the pawn's forward axis (control rotation = spawn
   yaw; the pawn never yaws in this driver), flashlight **on** (**F** / `GNIA_Flashlight`,
   `GNCharacter.cpp:413`). Beam held: `DistToPlayer < FlashlightRange` 2400 and `> 900` lethal
   (`GNThreat.cpp:2522-2533`) → `Retreat` after `FlashlightScareTime` 1.2 s (`:2556-2561`).
   Safety: at 1500 cm a 1.2 s Wander closes ≤ 204 cm, still > 900.
2. Flashlight **off** the frame Retreat is observed. Wait 4.35 s: the threat retreats at
   `StalkSpeed` 260 (`GNThreat.cpp:1938-1939`), StateTimer runs from the last beamed frame; the
   Retreat→Stalk gate needs `StateTimer > RetreatDuration × 0.5` = 4.0 s.
3. Hold **Shift + W** (`GNIA_Sprint` 0.55×3.0×0.75 = 1.2375) toward the retreating threat until
   the first sprint footstep (≤ 1.6 s; 120 cm at 400 cm/s). The step is heard in Retreat and the
   gate promotes `Retreat → Stalk` on the **same stimulus** — the receipt is
   `[GNLog] chase noise gait=sprint loudness=1.2375 sprintMult=3.00` immediately followed by
   `[GNLog] threat state -> Stalk`. Stop the input on the line (the last noise is now the logged
   one).
4. Stand silent. Poll for `[GNLog] threat state -> Charge`; on it, teleport the player to the far
   corner at once (the Charge runs at the player).

**Pass (numbers).** `loudness_sprint ≥ ChargeHearingThreshold` (printed as the comparison);
`Stalk` observed between `Retreat` and `Charge`; the silence from the sprint step to the Charge
is `≥ NoiseSilenceWindow − 0.05` (3.0 s) and the Stalk was alive `≥ StalkCommitDelay` (2.0 s);
no `Attack`. The `reason=silence_commit` token is **I-3-blocked** — the timing signature is the
current-tree receipt.

**Sabotage control.** Delete `StateTimer > StalkCommitDelay && silence > NoiseSilenceWindow` from
the commit condition → the Charge fires on the first Stalk frame (silence ≈ 0) → M7b red.
`bChargeOnLoudNoise=false` is **not** a valid control here: with the clause `(!bChargeOnLoudNoise
|| …)` it makes the commit *more* permissive, and M7b would stay green — which is precisely why
M7c exists.

### M7c — silence does not upgrade a walk

**Hypothesis.** A below-charge tail keeps him creeping: no silence commit, and he gives up at
`StalkGiveUpTime` to Wander.

**Action.** The tail is M5's real walk step (0.4125 < 0.75). Stay silent.

**Expected lines.** No `Charge` in the window; at ≈ 14 s
`[GNLog] threat state -> Wander` after the Stalk onset.

**Pass (numbers).** No `charge` in the 4.5 s after the walk step, and `giveup_s ∈
[StalkGiveUpTime − 0.5, StalkGiveUpTime + 2.0]`. This is the **negative control** for M7b's
loudness clause.

**Sabotage control.** Remove `&& (!bChargeOnLoudNoise || LastNoiseLoudness >= ChargeHearingThreshold)`
from `:2629` → the walk tail commits after 3 s and M7c goes red while M7b stays green. The pair is
the test of the gate, not either arm alone.

---

## 12. Sabotage index (one revert → one red arm)

| revert (source-level, scratch build) | arm that must go red | what it proves |
|---|---|---|
| `LastNoiseLoudness = 1.0f` in `OnPerceptionUpdated` (`:2143`) | M2, M3 | the loudness axis composes the reach; M1 alone cannot see it |
| `HearingRange` 4000 → 100 (live write) | M1, M5 | the range reaches the sense digest (BeginPlay re-apply) |
| `StalkHearingThreshold` 0.30 → 0.60 (live write) | M1, M5 | walk-vs-crouch separation |
| `CrouchedNoiseMultiplier` 0.45 → 1.0 (live write) | M6a(a) | crouch is below the stalk gate |
| demote on a below-threshold stimulus (scratch handler) | M6b | a Charge is not disarmed by quiet |
| clear `bHasNoiseLocation` on expiry (scratch handler) | M7a | expiry is not a reset |
| drop `StateTimer`/silence guards in the commit (`:2619-2629`) | M7b | the commit waits for silence |
| drop the loudness clause in the commit (`:2629`) | M7c | a walk tail must not commit |
| R-B trace in the handler (drop when blocked) | M4 | R-A vs R-B is measurable |
| any required property removed from the actor | M0 | the census reads the live instance |

---

## 13. Verdict aggregation

- **`INSTRUMENT FAILED`** if M0 or M1 is not `PASS`, or if `report_noise_event` /
  `get_currently_perceived_actors` capability probes fail in a way the fallback cannot cover.
  Nothing below it is reported as a null (design §5 M1 and §5's cross-cutting rule).
- **`PASS`** if every executed arm is `PASS`.
- **`PARTIAL`** if no arm failed but at least one is `VOID` — the token names the blocked
  instrumentation (I-2 / I-3 / I-5 or the sense API).
- **`FAIL`** if any arm is `FAIL`. A refutation inside a FAIL row is quoted verbatim (e.g.
  `R-A REFUTED`), never softened.
- Every arm repeats in a fresh PIE session; the driver prints per-arm `heard/expected` counts and
  the log is copied with the bounded-retry rule before analysis (`AGENTS.md` §3 trap 5b). Never
  pair a `-nullrhi` count with an RHI count, and never pair a PIE count with a packaged one.

---

## 14. Driver contract — `_staging/roadmap/w23/gap19_pie_driver.py`

**Launch (one editor lane, build-green first; kill → build → relaunch per `AGENTS.md` §2.3):**

```
UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject -nosplash -unattended -nopause ^
  -NoLiveCoding ^
  -ExecCmds="py E:\GNight\_staging\roadmap\w23\gap19_pie_driver.py" ^
  -abslog=E:\GNight\_staging\roadmap\w23\gap19_pie.log
```
with `W10A_ABSLOG` exported to the same path (the proven `w10a_common` log resolution), and the
usual bounded poll for the `GAP19 DONE` marker, then kill the editor, copy the log, and analyze
the copy. **`-ExecCmds` must stay quoted** (`AGENTS.md` §3 trap 5b).

**Sessions.** Group A = M1, M5, M7c, M6a. Group B = M2 (1 sweep; 3 sessions in promote mode).
Group C = M3 (same rule). Group D = M4. Group E = M6b, M7a, M7b. Each group is a fresh PIE
session with a fresh 480 s night clock (`RealSecondsPerGameHour = 80.0f`,
`GrandpaNightGameMode.h:517`).

**Output.** One contiguous parseable block in the log:

```
[w23] GAP19 driver start version=1 map_expected=L_ParkNight log=<path> source=<…>
[w23] GAP19 BOOT map=L_ParkNight
[w23] GAP19 MAP editor=L_ParkNight playlevel=LogPlayLevel: … UEDPIE_0_L_ParkNight … world=/Game/…/UEDPIE_0_L_ParkNight.… -> PASS
[w23] GAP19 PAWN name=GNCharacter_0 loc=[0.0, -1000.0, 101.3] dist_xy_from_start=0.0
[w23] GAP19 THREAT class=GNThreat_C loc=[0.0, 2600.0, 101.3] state=wander eye=(0.0,2600.0,165.3) base_eye_height=64.0
[w23] GAP19 CENSUS hearing=4000.0 stalk_thr=0.3000 charge_thr=0.7500 attack=220.0 silence=3.0 commit=2.0 giveup=14.0 timeout=12.0
[w23] GAP19 M0 field=hearing_range value=4000.0000 -> OK
…
[w23] GAP19 M0 SUMMARY fields=28 missing=0 crouch=0.1856 walk=0.4125 sprint=1.2375 ordered=1 composition=1 preset_hearing=4000.0 live_hearing=4000.0 -> PASS
[w23] GAP19 M2 sample=4 rep=0 req_d=1675.0 meas_d=1675.0 reach=1650.0 predicted=0 heard=0 near=0 state_before=wander state_after=wander how=timeout -> PASS
[w23] GAP19 M2 SUMMARY samples=8 scored=6 near=2 expected_heard=3 actual_heard=3 mismatches=0 bracket_lo=1 bracket_hi=1 -> PASS
…
GAP19 VERDICT: PASS arms=11 passed=11 failed=0 void=0 heard_mode=sense mismatches=0 json=E:\GNight\_staging\roadmap\w23\gap19_pie_result.json
[w23] GAP19 DONE ok=1 json=E:\GNight\_staging\roadmap\w23\gap19_pie_result.json
```

The driver is **self-verifying**: map three ways, exactly one threat, the census before any
emission, `state_before` printed for every sample, the blocker proven 5/5, and a `VOID` whenever a
precondition is not met. It writes `_staging/roadmap/w23/gap19_pie_result.json` with the per-arm
runs, samples, config writes (before/after), and the verdict; a session that dies leaves the JSON
with `finished` unset and the partial evidence in place.

**What the driver does NOT do:** it runs no build, opens no editor by itself (it runs inside one),
writes no source file, and reports no verdict on a sample whose precondition failed.

---

## 15. What each arm closes, and what stays open

| gap (design §2) | arm | closes when |
|---|---|---|
| U1 no rejection ever observed | **M2, M3** | a rejection at `D ≥ reach + 25` with M1 green |
| U2 Stalk on real input never observed | **M5** | a real walk promotes at a measured `D3 ≤ reach` |
| U3 occlusion never measured | **M4** | clear and blocked both heard at 1000 cm, blocker 5/5 |
| U4 live loudness / rain value unsettled | **M0** | the three live values match the composition |
| U5 BP overrides of the character's multipliers | **M0** | the live instance reads the authored values |
| U6 expiry unobservable | **M7a** | sense list empties at 4 s while the fix survives |
| U7 sense-subclass route | — | out of scope under R-A (no subclass is used) |

**Still `UNVERIFIED` after a green run, and named so nobody quotes it as more:** the handler's
literal `reason=` strings (I-3), `bHasNoiseLocation`/`LastNoiseLoudness` as numbers (I-5), the
engine's own `ReceiverLocation`-to-`StimulusLocation` distance (I-2), the packaged real-input
population beyond M1/M5, and the hearing range/occlusion *inside* `UAISense_Hearing`'s own
distance/occlusion code (the probe exercises the sense, which is the same path the product uses —
but a synthesised emission is not a player's finger).

---

## 16. Corrections to the w22 design carried by this matrix

1. **M7b's premise is not executable** and is corrected in §11: a sprint in Stalk charges
   immediately (`GNThreat.cpp:2156-2163`), and a rainy landing is 0.675 < 0.75
   (`GNCharacter.cpp:1210-1216`). The route is Retreat → sprint step → Stalk → silence → Charge.
2. **The puddle legs are void by measurement**, not by omission: 0 puddle volumes in all four
   maps (binary scan this session, `PlayerStart` positive control 3/2/3/3). No puddle multiplier
   can enter a shipped park measurement.
3. **The probe emits at the computed point, not at a teleported player** (§6), for an exact `D3`
   and no kill risk; the real-footstep geometry is covered by M1/M5.
4. **M4's 5 repeats are state-expensive under R-A** (both arms are heard, so every sample pays a
   give-up). The driver runs the 5 alternating pairs with the shortened give-up write and the
   sense query where available; the actual repeat count is printed and carried into the JSON, not
   assumed.
5. **M6a's tracking half and M7a's expiry half are read through product substitutes** (move-request
   `dest=`, sense list) because I-5/I-2 are not in the tree; the literal counters remain a named
   unblock.

---

## 17. Sources re-read this session (2026-12-10, HEAD `475c8bf`)

- `Source/GrandpaNight/GNThreat.cpp` — :280-322 (`GNLogNavRequest`), :470-524 (nav diagnostics),
  :535-594 (move-request log formats), :1490-1549 (BeginPlay: difficulty, `HearingRange` re-apply
  :1517, `SetMaxAge` :1525, `ConfigureSense` :1540), :1620-1679 (preset application + log
  :1666-1670), :1850-1866 (`SetState` + log), :1938-1939 (Retreat uses `StalkSpeed`),
  :2120-2175 (handler), :2285-2405 (movement), :2490-2571 (flashlight), :2580-2654
  (`TransitionCheck`).
- `Source/GrandpaNight/GNThreat.h` — :29 (base class), :40-222 (the tuning block: `WanderRadius`
  1800 :47, `StalkHearingThreshold` 0.3 :56, `StalkAcceptanceRadius` 440 :65,
  `ChargeHearingThreshold` 0.75 :72, `bChargeOnLoudNoise` :81, `HearingRange` 4000 :105,
  `AttackDistance` 220 :109, `FlashlightLethalRange` 900 :113, `FlashlightBeamDotThreshold`
  0.925 :121, `FlashlightVerticalLethalRange` 900 :130, `FlashlightScareTime` 1.2 :134,
  `RetreatDuration` 8 :138, `HearingMaxAge` 4 :155, `WanderForgetTime` 16 :159,
  `StalkGiveUpTime` 14 :163, `StalkCommitDelay` 2 :167, `NoiseSilenceWindow` 3 :171,
  `ChargeTimeout` 12 :175, `RetreatDistance` 2400 :179, `WanderSpeed` 170 :183,
  `StalkSpeed` 260 :218, `ChargeSpeed` 520 :222), :309-365 (state access + staged hold).
- `Source/GrandpaNight/Character/GNCharacter.cpp` — :262-432 (legend and the real key table:
  move WASD/arrows :406, flashlight F :413, listen Ctrl :414, crouch C :415, sprint Shift :416,
  peek Q :417, hide E :421, interact R :425, jump Space :426, menu Esc :427), :570-573 (footstep
  interval), :1198-1217 (landing), :1634-1670 (flashlight refusals), :2402-2449 (gait and
  composition), :2891-2958 (`EmitFootstepNoise` + `chase noise` format + `ReportNoiseEvent`),
  :2960-2973 (`MakeNoiseForAI`, `ReportChaseLureNoise`).
- `Source/GrandpaNight/Character/GNCharacter.h` — :268 `IsFlashlightOn`, :310/:313 breath
  counters, :378 battery, :751-752 `GetGaitNoiseLoudness`, :770 footstep interval, :1345/:1354/
  :1674/:1677/:1681/:1702 the noise defaults, :926/:942 hide and breath verbs.
- `Source/GrandpaNight/GrandpaNightGameMode.h` — :234-235 `RainMaskingFactor` 0.75, :308-309
  `bChaseEmitsLure`, :336-337 `ChaseLureReachCm`, :517 `RealSecondsPerGameHour` 80.
  `GrandpaNightGameMode.cpp:700-703` (the push to the character).
- Engine, UE 5.9 at `E:\fortnite\UE_5.9` — `Pawn.cpp:355-358` (`GetPawnViewLocation`),
  `Character.cpp:400-410` (`RecalculateBaseEyeHeight`), `Character.h:827-828` (`Jump`
  BlueprintCallable), `GameplayStatics.h:200-201`, `:363-364`, `Pawn.h:498-499`.
- Logs — `_staging/w92_runC.log:2025` (`chase noise gait=walk loudness=0.5500 sprintMult=3.00`),
  `:2055` (`gait=sprint loudness=1.6500`), `:2059` (`threat state -> Charge`);
  `_staging/w93_lure_run.log:2045` (`chase start … contact=4825cm threatState=Wander`), `:2046`
  (`chase lure … loudness=2.00 reach=8000cm`), `:2054` (`threat state -> Charge`).
- `docs/ROADMAP.md:683` (GAP-19, the R-A ruling); `_staging/roadmap/w22/
  gap19_hearing_occlusion_design.md` §1.3 (lines 102-121), §5 (391-511), §6.1 (517-545).
- Puddle scan (this session): `rg -a -c "Puddle"` on the four `.umap`s → 0/0/0/0;
  `PlayerStart` control → 3/2/3/3.
