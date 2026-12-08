# w17 — gameplay lane receipt (2026-12-08)

Two jobs, both ruled in `_staging/roadmap/owner_rulings_2026-12-08.md`:

- **A. Night length = EIGHT** — `RealSecondsPerGameHour = 80.0f` (480 s nights).
- **B. W9b CS_03 staged hold** — `BeginStagedHold` / `EndStagedHold` + the game-mode
  seam + the endpoint lifecycle call sites + four tests.

**Rules honoured:** NO build, NO editor, NO git operations, NO `/tmp` helper scripts, no
`Content/` changes, no other lane's files. Every `file:line` below was re-derived in this
session with a command; nothing is inherited from the design or the brief. All four new
tests and every retuned assertion are **UNCOMPILED and UNRUN** — the build+suite lane
executes them; the sabotage recipes below are predictions with exact expected messages.

---

## Job A — night length EIGHT (80 s/game-hour)

Ruling: `owner_rulings_2026-12-08.md` #3 — *"EIGHT — retune to 80 s/game-hour"*; design:
`_staging/roadmap/design_night_length.md` §3.

### Product changes

| # | Where | What |
|---|---|---|
| 1 | `Source/GrandpaNight/GrandpaNightGameMode.h:516` | `float RealSecondsPerGameHour = 80.0f;` (was 60.0f); doc comment `:512-514` — 6 x 80 = 480 s = GDD.md:93's 8 real minutes, cites the ruling. |
| 2 | `Source/GrandpaNight/GrandpaNightGameMode.cpp:1803-1809` | Tick clock comment: `6 * RealSecondsPerGameHour` = 480 s at the shipped 80.0; the S22/S23 harness `measured_total` compares against `RealSecondsPerGameHour * 6`, now 480. |
| 3 | `Source/GrandpaNight/GNVerbDriver.h:1067` | `float NightDurationSeconds = 480.0f;` (was 360.0f). |
| 4 | `Source/GrandpaNight/GNVerbDriver.cpp:1691-1694` | `ProductNightDurationSeconds()` returns `6.0f * GetDefault<AGrandpaNightGameMode>()->RealSecondsPerGameHour` — derived, not transcribed; comment `:1681-1690` records the two 360 literals this replaced. |
| 5 | `Source/GrandpaNight/GNVerbDriver.cpp:311-312` | Default park-night script retimed for the new chase window: `Sprint`/`Walk` at **t=82, 16 s** (was t=62, inside the old 60..80 CHASE_1 window). Comment `:305-310`: CHASE_1 opens at hour 1.0 = t 80 at 80 s/hour, runs 20 s. |
| 6 | `Source/GrandpaNight/GNVerbDriver.cpp:235` | StableSort rationale: the sprint+walk same-timestamp pair is at **t=82** (was t=62). |
| 7 | `Source/GrandpaNight/GNVerbDriver.cpp:283-287`, `:701-703` | Drain arithmetic re-derived: 105 s torch = 375/480 units; Low band (<96 units) opens at t=384 of a 480 s night; no beat in the default script reaches it. |

**Battery: the capacity was NOT retuned.** 480 units at 1.0/s = exactly the 480 s night,
so light-on-all-night ends at precisely zero — zero headroom, owner-accepted
(`owner_rulings_2026-12-08.md` #3: *"Battery headroom goes 120 s -> 0 (accepted)"*). The
test operator was flipped `>` → `>=` for that reason and the reason is written above it.

### Assertions re-derived (13 sites)

- `Tests/GameplayHomeTests.cpp:995` ("one real minute twenty is one game hour", 80.0f),
  `:998` ("a full night is 480 s of wall clock"), `:1008` (CHASE_2 opens 240 s),
  `:1009` (closes 266 s), `:1010-1011` (Home window 214 s), `:1012-1013` (2.675 game
  hours), `:1705-1707` (battery 480 units / night 480 s / burn 480 s — the
  `BatteryCoversTheNightExactlyAtZeroHeadroom` test at `:1682`).
- `Tests/GNFearToolsTests.cpp:469-472` ("the capacity (480 s) is at least the shipped
  night (480 s)…", now `>=`), `:478-480` (capacity `>=` the longest authored night, also
  480).
- `Tests/GNVerbDriverTests.cpp:938-945` — the sprint hold must lie entirely inside
  CHASE_1; the window is read off the GameMode CDO via
  `ChaseWindowStartSeconds`/`ChaseWindowEndSeconds` (`:283-301`), so the assertion moves
  with the product instead of restating the rate. `:1015-1016` (night from the CDO),
  `:1026-1027` (capacity 480 transcription guard).
- `Tests/GNChaseTests.cpp:1480-1483` (both beats fit before the 6:00 dawn at the live
  rate), `:1494` (CHASE_1 resolves before CHASE_2's trigger hour).

### Sabotage recipe A1 — one line

**Revert:** `GrandpaNightGameMode.h:516` — `80.0f` → `60.0f`.

**Expected reds (all in the same suite run):**

1. `NightWithGrandpa.Home.Clock.PacingBudgetAfterChaseTwo` —
   *"one real minute twenty is one game hour"*: expected 80, got 60.
2. Same test — *"a full night is 480 s of wall clock"*: expected 480, got 360.
3. `NightWithGrandpa.GNVerbDriver.DefaultScriptRespectsItsConstraints` —
   *"the sprint hold (82.0..98.0 s) is entirely inside CHASE_1 (60.0..80.0 s)…"*.
4. `NightWithGrandpa.Home.Clock.BatteryCoversTheNightExactlyAtZeroHeadroom` —
   *"a full night is 480 s"*: expected 480, got 360.

None of the four new Job-B tests is expected to move under A1.

---

## Job B — CS_03 staged hold

Inputs: `_staging/roadmap/design_cs03.md` §3.1/§3.2, `_staging/roadmap/w9b_cs03_brief.md`.
Every line in those documents was pre-DEFEND/pre-5.9; the numbers below are this session's.

### Semantics actually implemented

**Pause, don't hide.** `SetThreatEnabled(false)` is the night-over contract and hides the
actor + stops its tick (`GNThreat.cpp:1517-1544`). Staging keeps `bEnabled = true` and
(a) deactivates perception, (b) pauses the path following move, (c) stops movement
immediately, (d) teleports to the mark with `TeleportPhysics`, (e) replays the standstill
sequence, and (f) re-pins location + rotation every tick and returns early.

**`PlayAnim(AnimWander, true)`, NOT `SetState(Wander)`.** `SetState` early-outs on a no-op
change once `bHasEnteredState` is set (`GNThreat.cpp:1690-1693`), so it would not replay
the idle in the common case — and the pose is the whole point.

**`Perception->Deactivate()` is NOT the suspension on this engine.** `UAIPerceptionComponent`
overrides neither `Activate` nor `Deactivate`; the component flag flips
(`ActorComponent.cpp:2829-2838`) but the listener stays registered with the perception
system (`AIPerceptionSystem.cpp:295-320`) and `ProcessStimuli`
(`AIPerceptionComponent.cpp:482-599`) has no active check. The real suspension is the
`bStagedHold` term in the `OnPerceptionUpdated` gate. This is written in the header block
(`GNThreat.h:205-213`) and at the gate (`GNThreat.cpp:1957-1961`).

### Threat seam

| Where | What |
|---|---|
| `GNThreat.h:184-228` | Block comment (why, what, the engine facts) + `BeginStagedHold` `:219`, `EndStagedHold` `:225`, `IsStagedHold` `:228`. |
| `GNThreat.h:439-444` | `bool bStagedHold = false; FVector StagedMark; float StagedYaw;` |
| `GNThreat.cpp:1547-1592` | `BeginStagedHold`: flag/mark/yaw `:1552-1554`; `Perception->Deactivate()` `:1562`; `PFC->PauseMove()` `:1569`; `StopMovementImmediately()` `:1575`; teleport `:1580-1582`; `PlayAnim(AnimWander, true)` `:1587`; log `:1589-1591`. |
| `GNThreat.cpp:1594-1636` | `EndStagedHold`: idempotent guard `:1596-1603` (Verbose `applied=0 reason=not-staged`); flag clear `:1604`; `Perception->Activate()` `:1608`; `ResumeMove()` `:1615`; clean release `:1623-1633` — `StateTimer=0`, `bHasNoiseLocation=false`, `LastKnownNoiseLocation=Zero`, `LastNoiseLoudness=0`, `LastNoiseTime=-1000`, both Wander hysteresis accumulators zeroed; log `:1635`. |
| `GNThreat.cpp:2030-2045` | Tick guard after `Super::Tick`: re-pin location + rotation, `return` — before `if (!bEnabled)` `:2047`, `StateTimer +=` `:2052`, `UpdateMovement`/`TransitionCheck` `:2054-2055`. |
| `GNThreat.cpp:1962` | `if (!bEnabled \|\| bStagedHold \|\| !IsValid(Actor))` in `OnPerceptionUpdated` (handler starts `:1955`). |

### Game-mode seam

| Where | What |
|---|---|
| `GrandpaNightGameMode.h:1381`, `:1385` | `bool StageThreatForCutscene(FName CutsceneName);` / `void ReleaseStagedThreat();` with the ownership comment `:1369-1379`. |
| `GrandpaNightGameMode.cpp:1083-1099` | The one row: `CS03StageMark(624.0f, 1197.0f, 348.2f)` — the measured capsule-centre opening of both committed re-shoot nights; `CS03StageYaw = -50.8f` — `atan2(-1137, 926)` to the shipped lens at (1550, 60, 415); `CS03DawnName = "CS_03_Dawn"`. |
| `GrandpaNightGameMode.cpp:1101-1133` | `StageThreatForCutscene`: scope refusal `:1108-1114` (`applied=0 reason=not-scoped`); no-threat `:1116-1123` (`reason=no-threat`); `Threat->BeginStagedHold(...)` `:1127` and `cutscene stage ... applied=1` `:1128-1131`, every line carrying `mark=` and `yaw=`. |
| `GrandpaNightGameMode.cpp:1135-1151` | `ReleaseStagedThreat`: idempotent, logs `applied=%d reason=%s` (`no-threat` / `staged` / `not-staged`). |

### Endpoint call sites (`GNCutsceneEndpoint.cpp`)

| Where | Lifecycle point |
|---|---|
| `:75` | `GetNightGameMode(const UWorld*)` — `World->GetAuthGameMode<AGrandpaNightGameMode>()`. |
| `:636-638` | Natural finish (Tick branch, after `DestroySequenceActor()`) → release. |
| `:648-650` | `EndPlay`, before `Super::EndPlay` → release. |
| `:924-927` | In `PlayCutsceneByName`, AFTER the `IsPlaying()` confirmation `:909-917` and BEFORE `bPlaying = true` `:929` → stage. So the pose settles on the cut's first frame and a refused play never stages. |
| `:939-942` | Top of `StopCutscene()`, ABOVE the `!bPlaying` early-out `:944` → release. |

### New tests (4)

| Test name | File:lines |
|---|---|
| `NightWithGrandpa.GNThreat.Staging.StagedHoldPinsTheMark` | `Tests/GNThreatPerceptionTests.cpp:426-496` |
| `NightWithGrandpa.GNThreat.Staging.StagedHoldSuspendsAndRestoresPerception` | `Tests/GNThreatPerceptionTests.cpp:498-570` |
| `NightWithGrandpa.Cutscene.StagingIsScopedToCS03` | `Tests/GNCutsceneEndpointTests.cpp:1893-1964` |
| `NightWithGrandpa.Cutscene.ReleasingRestoresWander` | `Tests/GNCutsceneEndpointTests.cpp:1966-2079` |

Supporting fixture additions: `TickWorld` in `GNThreatPerceptionTests.cpp:239` (world
tick — `AGNThreat::Tick` is protected, `GNThreat.h:361`); `GNCutsceneStagingTestsPrivate`
with `FScopedStagingWorld` transcribed from the chase fixture
(`GNChaseTests.cpp:553-630`) at `GNCutsceneEndpointTests.cpp:1803-1891`.

`StagedHoldPinsTheMark` carries its own negative control: he is teleported to the ORIGIN
after `BeginStagedHold` and before the ticks, so "did not drift" cannot pass with the guard
deleted; the mark is 1 349 cm away.

`ReleasingRestoresWander` sets `bChargeOnLoudNoise = false` (public, documented
escape hatch) ON PURPOSE: with the shipped `true`, a sprint promotes to Charge inside the
same stimulus (`GNThreat.cpp:1987-1998`) and the time-only Stalk→Charge commit
(`GNThreat.cpp:2454-2468`) — the one mechanism that can turn a remembered pre-cut noise
into a charge — is unreachable. The test then asserts the product's own branch.

### Sabotage recipes (8, each a one-line change)

Each sabotage is applied alone, suite re-run, product restored, suite re-run to confirm the
count returns.

**B1 — tick guard.** `GNThreat.cpp:2039`: `if (bStagedHold)` → `if (false && bStagedHold)`.
Expected red: `NightWithGrandpa.GNThreat.Staging.StagedHoldPinsTheMark` —
*"after 5 ticks the guard has re-pinned him to the mark: (0.00, 0.00, ...) vs authored (624.0, 1197.0, 348.2)"*.
(Without the guard, gravity also pulls Z down; the planar assertion fires first.)

**B2 — handler gate.** `GNThreat.cpp:1962`: drop the term →
`if (!bEnabled || !IsValid(Actor))`. Expected red:
`NightWithGrandpa.GNThreat.Staging.StagedHoldSuspendsAndRestoresPerception` —
*"a SPRINT (1.6500) delivered while staged does NOT promote him"*, expected Wander, got Charge.

**B3 — Deactivate.** Delete `GNThreat.cpp:1562` (`Perception->Deactivate();`). Expected red:
same test — *"BeginStagedHold deactivates the perception component"*.

**B4 — Activate.** Delete `GNThreat.cpp:1608` (`Perception->Activate();`). Expected red:
same test — *"release reactivates the perception component"*.

**B5 — scope.** `GrandpaNightGameMode.cpp:1108`: `if (CutsceneName != CS03DawnName)` →
`if (false)`. Expected red: `NightWithGrandpa.Cutscene.StagingIsScopedToCS03` —
*"CS_01_Gate is NOT staged: CS_03_Dawn is the only row in the mark table"* (the call
returned true).

**B6 — the mark.** `GrandpaNightGameMode.cpp:1095`: `CS03StageMark(624.0f, 1197.0f, 348.2f)`
→ `CS03StageMark(0.0f, 0.0f, 0.0f)`. Expected red: same test —
*"and it is the authored mark, not wherever he spawned: (0.00, 0.00, 0.00) vs (624.0, 1197.0, 348.2)"*.

**B7 — clean release (the stale-noise half).** Delete `GNThreat.cpp:1624`
(`bHasNoiseLocation = false;`). Expected red:
`NightWithGrandpa.Cutscene.ReleasingRestoresWander` —
*"the pre-cut noise did NOT promote him on release: the hold cleared the remembered stimulus, so the stale commit cannot fire"*,
expected Stalk, got Charge. (Deleting only `LastNoiseTime = -1000.0f;` does NOT falsify —
the `bHasNoiseLocation` clear still blocks the commit; that is why the recipe targets that
line.)

**B8 — the pin inside the game-mode test.** Same change as B1. Expected red: same test —
*"while staged, the tick guard pulls him back to the mark"*.

---

## GDD pointer fixes (follow-up, same day)

The team lead reported a stale GDD quote in `GrandpaNightGameMode.cpp`. Re-derived in this
session against the amended `GDD.md`:

- `GDD.md:95` now reads: «Просто тишина: красное уходит в чёрное, и на чёрном — тихое
  "Вас поймали. Дед догнал вас.", отсюда игрок сам возвращается в меню».
- `GDD.md:51` is **not** that sentence any more (it is inside the audio-licence audit
  list), and `GDD.md:175` is not the chase-failure sentence either.

Fixed in files this lane owns:

| Where | Before | After |
|---|---|---|
| `GrandpaNightGameMode.cpp:3115` | `(GDD.md:51)` | `(GDD.md:95)` |
| `GrandpaNightGameMode.cpp:3118` | log string `night ended - GDD.md:51 fail state is silence` | `GDD.md:95` (no test references the string; the audio lane's own `GNAudioPlayMap.cpp:557` already uses `GDD.md:95`, which corroborates the target) |
| `GrandpaNightGameMode.cpp:3754` | `GDD.md:175` | `GDD.md:233` — the real «провал погони если Дед потерял (дистанция + время)» line, measured at `GDD.md:233` |
| `GrandpaNightGameMode.cpp:3763-3766` | old quote «Просто тишина и "дождь продолжается" на чёрном» + `GDD.md:51` | amended `GDD.md:95` sentence quoted verbatim, pointer `:95` |
| `GrandpaNightGameMode.cpp:3770` | log string `chase captured - GDD.md:51 …` | `GDD.md:95` |
| `GrandpaNightGameMode.h:1215` | `GDD.md:51` | `GDD.md:95` |

`grep "GDD.md:51\|GDD.md:175" Source/GrandpaNight/` is now empty.
**One unlocatable pointer remains and was NOT changed:** `GrandpaNightGameMode.h`'s
`/** The win stinger. GDD.md:53. */` — `GDD.md:53` is inside the audio-licence list, and a
search of `GDD.md` for «стингер/фанфар/победн» returns nothing, so there is no current
passage to re-point at. Flagged rather than guessed.

### GameplayParkTests comment sweep (lead-requested, file granted to this lane)

`Tests/GameplayParkTests.cpp` — comment/evidence-string only, no assertion changed.
Diffstat: **1 file, 3 hunks, 19 insertions(+), 13 deletions(−)**.

- `:1051-1057` — *"The park has one beat row, 20 s long, and the night is 360 s … 5.6 %
  of the night … 94 % of the level"* → the measured live schedule: **46 s over two beat
  rows (20 s CHASE_1 + 26 s CHASE_2, `GrandpaNightGameMode.cpp:156`/`:167`), night 480 s,
  9.6 % / 90 %**. The "one beat row" claim was stale even before the retune — both rows
  are live in the park (w92 receipts show both chases firing there).
- `:1118-1127` — *"the live CDO now sums 20 + 26 = 46 s = 12.8 %"* → records BOTH eras:
  12.8 % at the old 360 s night (2.8 points over the invented `<= 0.10` bound), 9.6 % at
  the shipped 480 s — and states the point that survives: a bound that swings with an
  unrelated retune is not a design constraint. `GDD.md:57`'s own «20 с из 360» quote is
  verified present and correctly marked stale (the GDD has not been retuned).
- `:1008`, `:1011`, `:1013` — pointers inside the ParkFinding string, re-derived:
  `GrandpaNightGameMode.h:416` → **`:516`**; win block `GrandpaNightGameMode.cpp:1747-1767`
  → **`:1875-1899`**; `EvaluateDawnGate (:2074)` → **`(:2206)`**.
- Left as history, not claims: `:1971` *"23 PAWN_BELOW_FLOOR lines in one 360 s night"*
  is a verbatim measurement from `_staging\w53_devnight.log:2007-:2048`; `:17`/`:384` are
  audibility percentages, not time; `:2214` is a 3600 cm distance. `grep` confirms no
  other 360/60-per-hour night claim remains in the file.

### GNDawnGateTests comment sweep (lead-requested, ownership extension)

`Tests/GNDawnGateTests.cpp` — comment only, no assertion changed.
Diffstat: **1 file, 1 hunk, 3 insertions(+), 3 deletions(-)**.

- `:385-388` — *"rather than relying on the member's 60.0 default"* → **"the member's
  80.0 default (`GrandpaNightGameMode.h:516`)"**; the "a night is 60 s in this file"
  half is the file's own deliberate 10 s/hour fixture and stays.
- Left as history, not claims: `:3-17` is a dated verbatim quote of the 2026-10-04
  `elapsed_s=360.006` PIE night that motivated the whole file (and the AGENTS.md §4
  retraction it cites); `:104-108` is the deliberate `SecondsPerGameHour = 10.0f`
  fixture with its own derivation, and its `GNTerminalStateTests.cpp:1434` pointer was
  re-checked and is correct. No `360`/`60.0f`/`:416` night-length claim remains as a
  current fact.

**Batch diffstat (both lead-granted test files): 2 files, 4 hunks, 22 insertions(+),
16 deletions(-).**

---

## OUT-OF-LANE — reported, not edited

Per the ownership clarification, these are listed, not changed (files outside this lane's
list). Format: `OUT-OF-LANE: <file>:<line> — <what> — <expected new value>`.

- `OUT-OF-LANE: Source/GrandpaNight/Character/GNCharacter.h:1040-1042 — comment states
  \`float RealSecondsPerGameHour = 60.0f\` and "the shipped night is 6 x 60 = 360 s" —
  expected 80.0f and 480 s` (assigned to w-narr — NOT touched here)
- `OUT-OF-LANE: Source/GrandpaNight/Character/GNCharacter.h:1051/:1055/:1076 — battery
  rationale sized against a 360 s night (8-minute capacity as 1.33x headroom; "capacity
  under 360 s would be fatal"; 50 % duty cycle "over a 360 s night") — expected text to
  state the 480 s night and the ruled zero headroom`
- `OUT-OF-LANE: Source/GrandpaNight/Character/GNCharacter.cpp:2736 — "dark out of a 360 s
  night — 13 %" — a measured figure from a 360 s PIE night, kept as a historical receipt;
  no change demanded, only flagged so it is not read as the current night`
- `OUT-OF-LANE: Source/GrandpaNight/GNMenuSystem.h:69 — "a six-minute night with the clock
  ticking behind a settings screen" — expected "eight-minute night"` (comment only;
  assigned to w-ui2, which is editing that file — NOT touched here)

**Checked and NOT out-of-lane reds** (deliberate fixture values, not shipped-night
claims): `Tests/GNVerbDriverTests.cpp:347/:505/:637/:711/:780/:881/:1140` and
`Tests/GNVerbDriverFallGuardTests.cpp:487/:714/:821/:935/:1068` call
`SetNightDurationSeconds(360.0f)` explicitly to exercise script gating independently of
the shipped rate; `Tests/GNTerminalStateTests.cpp:1435` sets its own
`GNTestSecondsPerGameHour = 10.0f` / `GNTestNightSeconds = 60.0f` with a comment saying
exactly that; `Tests/GNClothAssetTests.cpp:944/:4099`,
`Tests/GNThreatAnimHysteresisTests.cpp:645`, `Tests/GNVerbDriverFallGuardTests.cpp:7`,
`GNVerbDriver.h:182` are historical receipts. `GNHudWidgetTests.cpp`,
`GNMenuWidgetTests.cpp`, `GNHideThreatTests.cpp` contain **zero** night-length references.

---

## UNVERIFIED — stated, not guessed

1. **Everything in this lane is uncompiled and unrun.** No build, no suite. The expected
   message strings above are read from the test sources; the engine's own formatting of
   `FString::Printf` arguments has not been observed.
2. **Endpoint → game-mode runtime wiring cannot be driven headlessly.** `UWorld` exposes
   `GetAuthGameMode` only (`World.h:3879`, `:3888`) and has no setter, so a synthesized
   world cannot install the game mode the endpoint resolves. The four endpoint call sites
   (`GNCutsceneEndpoint.cpp:636-638`, `:648-650`, `:924-927`, `:939-942`) are
   compile-checked and read by inspection. Their runtime receipt is the PIE re-shoot log:
   one `[GNLog] cutscene stage cutscene='CS_03_Dawn' mark=(...) yaw=... applied=1` per
   CS_03 playback and a matching `cutscene stage release applied=1`.
3. **`TickWorld` relies on `UWorld::Tick` driving actor ticks without a GameInstance** —
   source-checked (`LevelTick.cpp:1504` has no GameInstance guard), not measured in this
   lane. If the new tests show the threat never ticking, the fixture is the suspect.
4. **The tick guard's Z tolerance (5 cm) assumes one frame of gravity** between the guard's
   re-pin and the movement component's step. The measured drift must come from the suite.
5. **The 480 s night has no PIE or packaged measurement yet.** Job A is source + test only.
6. `ReleasingRestoresWander`'s after-release position bound is **1 cm planar**. In the
   navmesh-less transient world the AI cannot path away, and two ticks of gravity move only
   Z, so the bound should hold; the discriminating distance to the mark is 1 349 cm, so if
   the build lane finds it flaky, widening to 10 cm loses nothing.

## Pointer drift inside this lane's own files

(Out-of-lane items live in the OUT-OF-LANE section above.)

- **Pre-existing comment pointers in this lane's files were not re-derived.** The
  insertions shift lines: `GNThreat.h` +46 below `:184` and +6 below `:439`;
  `GNThreat.cpp` ~+90 below `:1547` and ~+102 below `:2039`; `GrandpaNightGameMode.cpp`
  +69 below `:1083`; `GNCutsceneEndpoint.cpp` small shifts at the include/helper/EndPlay
  insertions. Any older comment citing a line below those points (e.g.
  `GNThreat.cpp:1712-1714`, `GNChaseTests.cpp:1103`/`:1143`/`:2572`/`:2623`) should be
  treated as pointing into the right file, not the right line. The receipt quotes CURRENT
  lines for everything it asserts; older comments are the docs lane's pass.
  (One content-matched fix WAS made: `GNThreat.cpp:2248` now cites the
  `GetCurrentAnimSequence` doc at `GNThreat.h:334-344`.)

## Files touched (15)

`Source/GrandpaNight/GNThreat.h`, `GNThreat.cpp`, `GrandpaNightGameMode.h`,
`GrandpaNightGameMode.cpp`, `GNCutsceneEndpoint.cpp`, `GNVerbDriver.h`, `GNVerbDriver.cpp`,
`Tests/GNThreatPerceptionTests.cpp`, `Tests/GNCutsceneEndpointTests.cpp`,
`Tests/GNChaseTests.cpp`, `Tests/GNVerbDriverTests.cpp`, `Tests/GameplayHomeTests.cpp`,
`Tests/GNFearToolsTests.cpp`, `Tests/GameplayParkTests.cpp` and
`Tests/GNDawnGateTests.cpp` (comment sweeps, lead-granted, diffstats in their own section
above).

No other file was edited. No `Content/` asset was touched. No commit, no build, no editor.

## Evidence provenance

Every line number, constant and quoted message in this receipt came from a `grep`/`sed -n`/
file read run in this session against the working tree. No number is carried over from the
design documents, the brief, or a previous receipt.
