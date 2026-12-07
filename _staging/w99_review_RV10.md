# w99 review RV10 — `AGNVerbDriver.cpp` / `AGNVerbDriver.h`

- Lane: read-only review. No source file edited, no build run, no editor launched, no commit.
- Files read completely this session: `Source/GrandpaNight/GNVerbDriver.cpp` (1566 lines),
  `Source/GrandpaNight/GNVerbDriver.h` (1008 lines).
- Cross-checked in this session: `Tests/GNVerbDriverTests.cpp` (1130 lines),
  `Tests/GNVerbDriverFallGuardTests.cpp` (1175 lines), `Character/GNCharacter.cpp`,
  `Character/GNCharacter.h`, `GNThreat.cpp`, `GNThreat.h`, `GrandpaNightGameMode.cpp/.h`,
  `GNMenuSystem.cpp`, and engine source at `E:\fortnite\UE_5.9`.
- Every `file:line` below was re-read in this session. Where a pointer is inherited or
  unverified it is marked `UNVERIFIED` rather than guessed.
- Severity scale: Medium = a real behaviour or receipt defect with a plausible trigger;
  Medium-Low = a real defect whose trigger needs an authoring or harness mistake;
  Low = contract/doc/dead-surface defect with no immediate runtime consequence.

**Summary: 16 findings. 4 Medium, 5 Medium-Low / Low-Medium (F5-F9), 7 Low (F10-F16).**

---

## F1 — Medium — A Jump beat's `state_readback` is the PRE-jump state, so it is false on every successful jump

**Where:** `GNVerbDriver.cpp:646-654` (`ReadBackState` Jump arm), `:762-764` (`Pawn->Jump()`),
`:938` (`RecordBeat` reads it). Re-read this session.

**What the code does:** `BeginBeat` calls `Pawn->Jump()`, then `RecordBeat` immediately calls
`ReadBackState(..., Jump)`, which returns `Move->MovementMode == MOVE_Falling`.

**Why that cannot observe the jump:** `ACharacter::Jump()` only sets `bPressedJump`
(`E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Private\Character.cpp:1565-1569`). The
transition to `MOVE_Falling` happens later, in `ACharacter::CheckJumpInput`
(`Character.cpp:1582-1598`, which calls `CharacterMovement->DoJump`), and that is reached only
from the movement component's update (`CharacterMovementComponent.cpp:6466`). `Jump()` and
`ReadBackState` are synchronous in the same call stack, so the movement mode cannot have
changed between them.

**Failure scenario:** every accepted Jump beat logs `state_readback=0`, indistinguishable from
the refused jump the comment at `:648-651` says it is telling apart. Worse, the predicate reads
the PREVIOUS state: a jump pressed while already falling (refused by `CanJump`) reads
`state_readback=1` because the pawn was already in `MOVE_Falling`. The receipt is wrong in both
directions. No test asserts Jump's readback (`GNVerbDriverTests.cpp` covers Walk and the hold
counters only).

**Spec evidence:** the comment itself at `:648-651` claims the false reading is "the honest
outcome" of a refusal, which the engine source refutes.

**Suggested direction:** do not read `MovementMode` synchronously. Record the intent (e.g.
`Pawn->bPressedJump`) or defer the Jump readback to the next `AdvanceScriptTo`. Do not paper
over it by asserting "true".

**Confidence:** High.

---

## F2 — Medium — Explicit `Stop*` / `UnCrouch` / `ReleaseFlashlight` rows never apply the release, and five switch arms are dead code

**Where:** `GNVerbDriver.cpp:728-743` (the `Channel != INDEX_NONE && !bOnSide` early return),
`:777-797` (the `StopSprint` / `StopPeek` / `StopListen` / `ReleaseFlashlight` / `UnCrouch`
cases). Re-read this session.

**What the code does:** every off-side row on a hold channel is captured by the branch at
`:728`, which either closes an active hold through `EndBeat` (which does apply the off-side at
`:860-883`) or, when no hold is active, only calls `RecordBeat` and returns. The switch at
`:777-797` is therefore unreachable for every reachable `Stop*`/`UnCrouch`/`ReleaseFlashlight`
row: `ChannelOf` maps all of them to a real channel, and `IsHoldVerb` returns false for all of
them.

**Failure scenario:** a `StopSprint` row with no Sprint hold active records a beat and does NOT
call `SetSprintHeld(false)`. If the pawn is latched (see F3), the explicit stop cannot clear it.
The readback makes the receipt actively misleading: it reads `!IsChaseSprintActive()`, which
can be true because the chase gate is shut while `bSprintHeld` is still true, so the log says
the stop succeeded while the key is still held. Later, when the gate opens, the pawn sprints
with no driver beat running.

**Spec evidence:** the existence of the five switch arms shows the intended behaviour; the
header's DURATION paragraph (`GNVerbDriver.h:86-100`) makes the off-side part of the contract.

**Suggested direction:** in the no-active-hold branch, still apply the off-side call before
recording (or delete the unreachable arms and document that a `Stop*` row is a no-op unless it
closes a driver-owned hold — but then F3 must be fixed another way).

**Confidence:** High (control flow is certain; the scenario needs an externally latched state,
which F3 supplies on a documented path).

---

## F3 — Medium — `ResetRun()` abandons active holds without applying their off side, so the documented re-arm path leaves the pawn latched

**Where:** `GNVerbDriver.cpp:304-349` (`ResetRun` clears the channel arrays, applies nothing to
the pawn), `:1483-1489` (the bootstrap's re-arm path calls `SetScript` + `ResetRun` on the
existing actor), `:1540-1542` (the console command's own text: *"Re-issue it to re-arm a driver
that is already in the world"*). Re-read this session.

**Failure scenario:** with a night in progress, re-issue `gn.night.verbdriver` while the torch
hold (`t=10..115`), the crouch-walk hold (`t=12..20`), the sprint hold (`t=62..78`) or the
listen hold (`t=120..124`) is active. `ResetRun` clears `ActiveHoldBeatByChannel` without ever
calling `SetFlashlight(false)`, `UnCrouch()`, `SetSprintHeld(false)`, `SetPeeking(false)` or
`SetListening(false)`. The pawn keeps the state: the torch stays on and drains battery, the
pawn stays crouched, `bSprintHeld` stays true (so it sprints the moment the chase gate opens),
a peek/listen stays latched until its own timer ends. The newly installed script cannot clear
them either, because of F2. This is exactly the "verb can remain latched" class named in the
lane brief.

**Spec evidence:** header DURATION contract (`GNVerbDriver.h:90-93`) — the off side is applied
"once at the end"; a reset that discards the hold without the off side breaks it. The re-arm
path is documented, not hypothetical.

**Suggested direction:** make `ResetRun` close every active hold (`EndBeat`) before clearing
the arrays, or have the bootstrap call a `ReleaseAllHolds()` seam. `EndPlay` should do the same
for symmetry.

**Confidence:** High.

---

## F4 — Medium — The rescue point still accepts height alone as evidence of a floor, which is the exact defect the character's guard measured and fixed

**Where:** `GNVerbDriver.cpp:1281-1284` (refresh on `!bFalling && Z >= FloorZ - margin` only),
against `bFloorUnderPawn` computed at `:1196-1197` and deliberately not used. Re-read this
session.

**The comment is false as written:** `:1279-1280` says *"this can never record an off-world
position as safe"*. Height is not evidence of a floor: after stepping into a hole, the pawn
remains above `FloorZ - margin` for several frames while `IsFalling()` has not flipped, and
those frames are recorded as the rescue point.

**The measured precedent is in this repo:** `GNCharacter.cpp:1127-1146` documents the same
defect in `AGNCharacter::UpdateFloorContainment`: *"The guard then restored the pawn into the
void and re-tripped 1-2 s later, 23 times in one packaged night"*
(`_staging/w53_devnight.log:2007`-`:2048`). The character's fix requires `bFloorUnderPawn`
(`GNCharacter.cpp:1142-1143`). The driver retained the old height-only rule.

**Failure scenario:** the driver refreshes `LastSafeLocation` over a hole, the pawn falls, the
guard trips (`:1298-1302`), restores into the void (`:1347`), and re-trips 1-2 s later, for as
long as the hole is stepped into. The loud Error line at `:1314-1337` repeats, which is the
log flood the comment at `:1355-1360` says must not happen.

**Implementation constraint (important):** a naive `&& bFloorUnderPawn` breaks the headless
fall-guard tests. `GNVerbDriverFallGuardTests.cpp:477-511` configures `FloorZ` explicitly and
deliberately relies on the geometry-free world's height rule to seed
`LastSafeLocation=(-4090,4400,101)`; `:530-608` asserts the rescue returns there. In a
geometry-free world `bFloorUnderPawn` is always false. Gate the new requirement on the probe
being armed (e.g. `!bFloorProbeArmed || bFloorUnderPawn`), preserving the arithmetic-only mode
the tests license.

**Confidence:** High on the code path and the character precedent; Medium on how often the park
still presents a hole to the driver today (the character's receipt is from a packaged dev
night; the geometry evidence predates the current level save).

---

## F5 — Medium-Low — A hold verb with `DurationSeconds == 0` latches for the rest of the night

**Where:** `GNVerbDriver.cpp:177-184` (validation accepts `0` and the detail text says *"0
means INSTANT"*), `:745-757` (a hold-channel row becomes the active hold regardless of
duration), `:452-453` (expiry requires `DurationSeconds > 0`), `:500-513` (the finish condition
requires `!bAnyHoldActive`). Header contract at `GNVerbDriver.h:86-100`. Re-read this session.

**Failure scenario:** a `Walk`, `Crouch`, `Sprint`, `Peek`, `Listen` or `HoldFlashlight` row
whose duration is left at the default `0` is accepted as legal, becomes the active hold, and
can never expire. A `Walk` row keeps the pawn walking for the rest of the night; a
`HoldFlashlight` row keeps the torch on; the terminal line is delayed to `NightDurationSeconds`
because `bAnyHoldActive` stays true, so a short script never finishes early. The beat records
`bHoldVerb=1` and a growing `held_ticks`, which reads like a legitimate hold.

**Spec evidence:** `GNVerbDriver.h:88-93` — `DurationSeconds <= 0` is INSTANT; the class's only
two kinds are INSTANT and HOLD.

**Suggested direction:** treat a zero-duration hold row as instant (apply the on side once and
close immediately / record without arming the channel), or reject it at validation with a
named reason. Do not leave the channel armed.

**Confidence:** High.

---

## F6 — Low-Medium — Onsets are stamped with the pre-advance clock; a stalled driver's overdue hold can report `held_ticks=1`, the header's own defect signature

**Where:** `GNVerbDriver.cpp:430-438` (`BeginBeat(NextBeatIndex, ScriptTimeSeconds)` is called
before `ScriptTimeSeconds` is set to the target at `:441`), `:933` (`AppliedAtScriptSeconds`),
`:452-456` (expiry in the same advance). Header field doc `GNVerbDriver.h:379-383`:
*"Differs from StartTimeSeconds by up to one frame"*.

**Failure scenario:** the field doc is true for the driver's own one-frame `Tick` advance, but
`AdvanceScriptTo` is a public seam (`GNVerbDriver.h:581-582`) and the tests call it in coarse
steps. On the first advance from 0 to 10.1, a beat authored at `t=10` is stamped
`t_script=0.00` while `AppliedAtWorldSeconds` is the true current world time — the two "applied
at" fields disagree by the whole advance. After a long no-pawn stall (the clock is frozen, then
resumes with a big target), every overdue onset is stamped with the same stale clock, and a
hold whose window ended inside the jump closes on the same tick with `held_ticks=1` — which
`GNVerbDriver.h:398-400` itself calls *"the exact defect"* a correct hold must not show.

**Related counter arithmetic (same finding):** `ReapplyActiveHolds` runs twice on an onset
advance (`:817` inside `BeginBeat`, then `:461`) and zero times on the closing advance (`:452`
closes before `:461`). `HoldTicks` therefore equals the number of advance calls only by
compensation. `GNVerbDriverTests.cpp:800-805` pins `HoldTicks >= Steps` for a 10-step window;
removing the double-apply — a reasonable cleanup — turns that test red and makes the fix look
like a regression. The double apply is physics-safe (`ScaleInputAcceleration` clamps the
accumulated vector, `CharacterMovementComponent.cpp:8152`); it is only the counter semantics
that depend on it.

**Suggested direction:** stamp the onset with the fire time it actually crossed (the authored
start is in the past; the target is "now"), and state the coarse-advance consequence in the
field doc. Decide the tick-count semantics once and make the test assert the decision.

**Confidence:** High.

---

## F7 — Low-Medium — `SetScript` mid-run leaves stale hold indexes and can index `Script[Active]` out of bounds

**Where:** `GNVerbDriver.cpp:154-158` (`SetScript` resets `Rejections`, `Script`,
`NextBeatIndex` only), `:446-451` (`Script[Active]` with the old hold index). Re-read this
session.

**Failure scenario:** `SetScript` is a public BlueprintCallable (`GNVerbDriver.h:494-495`) and
its doc does not require a `ResetRun`. Install a shorter script during a night while a hold is
active. Step 2 of the next advance reads `Script[Active]` with `Active` from the old script.
In Editor/Development this trips `TArray`'s range check; in Shipping it is an out-of-bounds
read. Even in-range, the stale index can name a different row in the new script, so `EndBeat`
applies the opposite of the wrong verb to the pawn and folds the old hold's ticks into the
wrong record. `bAnyHoldActive` can then stay pinned until `NightDurationSeconds`.

**Mitigation already in place:** every in-repo caller pairs `SetScript` with `ResetRun`
(`GNVerbDriver.cpp:1484-1485`, and the test setups), which is why this has never fired.

**Suggested direction:** make `SetScript` close/release the active holds (or call `ResetRun`)
as part of installation, so the API cannot be used unsafely.

**Confidence:** High on the code; Low on practical exposure today.

---

## F8 — Low-Medium — The noise receipt overclaims: intended loudness, not emitted loudness; a log flag that is only a maybe; CDO hearing range

**Where:** `GNVerbDriver.cpp:940-942` (`NoiseLoudness`, `AudibleRadiusCm`),
`:586-639` (`ResolveExpectedLoudness`), `:604/611/617` (`bOutLogsNoise = true` for
Walk/Crouch/Sprint). Header docs `GNVerbDriver.h:404-420`. Re-read this session.

**Concrete overclaims:**

1. `Sprint` returns `GetGaitNoiseLoudness(true, false)` = 1.65 unconditionally. The product's
   actual emission is arbitrated by `bSprintActive` (`GNCharacter.cpp:636-646`): with the chase
   gate shut or stamina exhausted it is 0.55. The driver already reads the arbitrated state for
   `state_readback` (`:682-686`), then ignores it for loudness. A sprint beat outside a chase
   records `noise_loudness=1.6500 audible_cm=6600` while the product emits 0.55 / 2200 cm.
2. `Jump` returns the landing loudness 0.9 (`:593-598`), but the jump beat emits nothing; the
   landing happens later and may not happen at all within the night.
3. `Crouch` returns 0.2475, but pressing crouch emits nothing; the next footstep does.
4. `bProductLogsNoise=1` for Walk/Crouch/Sprint, but the product's `chase noise gait=` line is
   additionally gated on a loudness change AND a 100 cm cooldown
   (`GNCharacter.cpp:2151-2160`). A beat can claim a log line that never appears, and a
   harness grepping for it will blame the game.
5. `AudibleRadiusCm` uses `GetDefault<AGNThreat>()->HearingRange` (`:941`), not the live threat
   instance. The shipped default is 4000, so the error is 0 today unless `BP_Threat` overrides
   it (`UNVERIFIED` whether it does).

**Spec evidence:** the header's own framing at `:45-53` — a record is evidence of what the verb
is EXPECTED to emit, and the pipeline is explicitly out of scope. The field docs state the
narrower claim ("the product writes a line") as fact.

**Suggested direction:** read the arbitrated sprint state for the sprint prediction; rename or
re-document `NoiseLoudness` as `PredictedGaitLoudness`; change `bProductLogsNoise` to
`bProductMayLogNoise` and state the gate.

**Confidence:** High on the code; Low impact today because the shipped default script puts the
sprint inside `CHASE_1` and the threat uses the class-default range.

---

## F9 — Low-Medium — The containment receipt is not a whole-night verdict: the counter is session-cumulative, and a second guard can rescue the pawn first

**Where:** `GNVerbDriver.cpp:337-342` (defect counters deliberately survive `ResetRun`),
`:1414-1417` (the terminal line says `floor_guard_trips=` *"MUST be 0 for any movement, chase
or perception evidence quoted from that run"*), `:1424-1428` (it prints the cumulative counter).
`GNCharacter.cpp:441` (its own containment runs first in the character's tick),
`GNCharacter.cpp:1027-1244` (the character's guard), token at `GNCharacter.cpp:1207`
(`character PAWN_BELOW_FLOOR trips=`). Re-read this session.

**Failure scenario 1 (cumulative counter):** night A trips once; the driver is re-armed; night
B is clean and prints `floor_guard_trips=1`. The terminal line's own comment says that number
is a claim about the run, but it is a claim about the editor session. The reverse is safe
(a clean session prints 0), but a nonzero cannot be attributed.

**Failure scenario 2 (two guards):** the character now has an independent floor guard with a
different policy: it ratchets its datum down on a confirmed grounded descent
(`GNCharacter.cpp:1113-1118`), while the driver's datum is frozen (`GNVerbDriver.cpp:1234-1263`).
On a level descending more than 150 cm in one stretch — the tower stairwell the driver's own
header names — the driver trips on a legitimate descent unless `SetFloorZ` is called, and
`SetFloorZ` has no production caller (only `GNVerbDriverFallGuardTests.cpp:478/686/934/1046`).
If the character's guard rescues first (tick order between the two actors is not set by either
side; `UNVERIFIED`), the driver's `floor_guard_trips=0` is printed for a night in which the
pawn did leave the world. The driver's terminal line is no longer the whole containment
receipt; a reader must also search for `character PAWN_BELOW_FLOOR`.

**Suggested direction:** split the counter into per-run and session totals on the terminal
line, or reset the per-run counter and keep the lifetime one separate. Either make the driver's
guard the single owner of containment, or state explicitly that the character's guard is
primary and the driver's count is not a night verdict. Decide whether the driver may run off
the park at all; if not, say so.

**Confidence:** High on the code and the counter conflict; Medium on the stairwell scenario
because the driver is only ever armed by `gn.night.verbdriver` and the default script is the
park.

---

## F10 — Low — A configured `FloorZ` arrives with no rescue point, and `ResetRun` does not reset one

**Where:** `GNVerbDriver.cpp:324-329` (with `bFloorZConfigured`, `LastSafeLocation` is not
cleared), `GNVerbDriver.h:654-660` (`SetFloorZ` sets the datum only), `GNVerbDriver.cpp:1234`
(the latch block that seeds `LastSafeLocation` is skipped when the datum is already configured),
`:1281-1284` (the only other refresh). Re-read this session.

**Failure scenario:** a fresh driver with a configured floor and a pawn already below
`FloorZ - margin` on the first advance (a bad spawn or a level/datum mismatch) trips before any
in-bounds sample, and restores to `LastSafeLocation = FVector::ZeroVector` (`GNVerbDriver.h:988`)
— the world origin, which the comment at `:1270-1274` says was the reason the rescue point had
to exist. On a re-armed driver with a configured floor, the same trip restores to the previous
night's last-safe point, possibly on a different level.

**Confidence:** High on the code; Low practical exposure (requires a bad spawn).

---

## F11 — Low — Receipt-field docs contradict the implementation

**Where (header vs cpp), all re-read this session:**

| Doc | Says | Code actually does |
|---|---|---|
| `GNVerbDriver.h:398-400` (`HoldTicks`) | *"1 for an instant verb, N for a hold that ran N ticks"* | `RecordBeat` sets `0` for every beat (`:939`); only Walk and Sprint holds ever accumulate (`:1071-1072`, `:1083`), so Crouch/Peek/Listen/HoldFlashlight holds report `0` |
| `GNVerbDriver.h:607-609` (`GetMovementHoldTicks`) | *"Total re-applications across every hold"* | counts only channel 0 (`:1071-1072`); sprint's `ChannelHoldTicks[2]` never reaches it |
| `GNVerbDriver.h:602-605` (`GetAppliedBeatCount`) | *"Equal to the number of rows that were neither rejected nor left un-run"* | an explicit `Stop*` row that closes an active hold gets no record (`:728-734`), so it is neither rejected nor counted |
| `GNVerbDriver.h:450-452` (`Reason`) | lists `no-pawn` | `SetScript` emits only `negative-start`, `negative-duration`, `past-night-end` (`:171-205`); the no-pawn path is a warning (`:408-420`), not a rejection |
| `GNVerbDriver.h:983-988` (`LastSafeLocation`) | *"where the driver first found it ... Frozen with the datum"* | refreshed on every grounded in-bounds sample (`:1281-1284`); the cpp comment at `:1265-1278` says the opposite of the field doc |

**Failure scenario:** a harness that trusts these docs reads a zero `HoldTicks` on a real
Crouch hold as a one-shot defect, or reads `GetAppliedBeatCount` as "rows - rejected" and
miscounts a script containing explicit stops.

**Suggested direction:** correct the docs to the implemented semantics, or change the
implementation to the documented ones. Do not leave both.

**Confidence:** High.

---

## F12 — Low — The DURATION contract says all six hold verbs are re-applied every tick; only two are

**Where:** `GNVerbDriver.h:90-93` (*"The 'on' side is applied at StartTimeSeconds, RE-APPLIED
EVERY TICK ... Walk, Crouch, Sprint, Peek, Listen, HoldFlashlight"*), against
`GNVerbDriver.cpp:1080-1094`, where only Walk (channel 0) and Sprint (channel 2) are
re-applied and the comment then explains that Crouch/Peek/Listen/Flashlight are deliberately
latched and NOT re-asserted. Re-read this session.

**Failure scenario:** this is the class's own specification, and the brief for any future hold
verb will read it as "re-applied every tick". A future verb that genuinely needs re-assertion
(e.g. a breath-hold seam) will be implemented as a latched setter and fail silently. The
`HoldTicks` doc (F11) inherits the same confusion.

**Suggested direction:** split the DURATION paragraph into "re-applied" (Walk, Sprint) and
"latched" (Crouch, Peek, Listen, HoldFlashlight) verbs, and say why.

**Confidence:** High.

---

## F13 — Low — False or self-contradictory claims in comments

**Where (all re-read this session):**

1. `GNVerbDriver.cpp:1184-1186`: *"MovementMode is not exposed and IsFalling() is the public
   accessor"* — false. `MovementMode` is public at
   `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Classes\GameFramework\CharacterMovementComponent.h:230`;
   the driver itself reads it at `:653`. The cited `CharacterMovementComponent.h:3007` does not
   exist as a public member — `:3015` is a packed-network `uint8 MovementMode`. The cited
   `GNCharacter.cpp:775-777` is camera blend code (`:765-790`), not a statement about movement
   mode. `IsFalling()` is still the right call (it covers custom falling modes), but the stated
   reason is wrong.
2. `GNVerbDriver.cpp:423-427`: *"a pawn that is ALREADY falling when the night starts"* is
   contained at `advance-entry` — false on the first sample with no datum: the latch block
   returns early when `bFalling` (`:1236-1241`), and with no datum the depth check cannot trip.
   It is true only once a datum exists (configured or previously latched).
3. `GNVerbDriver.h:983-988`: `LastSafeLocation` is described as frozen; the implementation
   refreshes it (F11).
4. `ReadBackState`'s own comment (`:648-651`) claims a false `state_readback` is evidence of a
   refused jump (F1).

**Suggested direction:** delete or correct the claims. A comment that says "not exposed" about
a public member is the AGENTS.md stale-pointer failure class with an argument attached.

**Confidence:** High.

---

## F14 — Low — `Rejection.BeatIndex` and `Result.BeatIndex` are different numbering spaces under the same name

**Where:** `GNVerbDriver.cpp:167` (`Rejection.BeatIndex = Index` — index into the INPUT array,
before sorting), `:928` (`Result.BeatIndex = BeatIndex` — index into the validated, SORTED
`Script`), `:200-204` (only accepted rows enter `Script`, and `:223-226` stable-sorts them).
Re-read this session.

**Failure scenario:** a table authored out of order has a rejected row at input index 3 and a
result at script index 3 that is a different verb. `verbdriver REFUSED beat=3` and
`verbdriver beat=3 ...` name different rows. A harness correlating by `beat=` will misattribute
the refusal, which is the one thing `SetScript`'s "named, counted" rejection design exists to
prevent.

**Suggested direction:** document the two spaces explicitly (e.g. `InputBeatIndex` vs
`ScriptBeatIndex`), or convert the rejection to the sorted space after the sort.

**Confidence:** High.

---

## F15 — Low — Dead surface: one unused include and one unused parameter

**Where (verified by search this session):**

- `GNVerbDriver.cpp:16` `#include "GNAudioDirector.h"` — zero uses of `GNAudio`, `AudioDirector`
  or `UGNAudio` anywhere in the 1566-line file. Remove it.
- `GNVerbDriver.cpp:974` / `:1092-1094`: `ReapplyActiveHolds(float AtScriptSeconds)` never reads
  the parameter, and the `(void)AtScriptSeconds;` is the dressing the brief says not to add.
  There are three call sites (`:461`, `:817`, and the declaration). Remove the parameter, or use
  it for a per-tick log; do not keep a `(void)` cast.

**Confidence:** High.

---

## F16 — Low — Stale `file:line` citations throughout both lane files

Every pointer below was re-read in this session and is wrong in the lane file. This is the
AGENTS.md-documented defect class ("a wrong pointer is worse than a wrong number, because it
looks like evidence"). Values were not re-derived here; only the pointers are corrected.

| Cited in lane file (line) | Claim it points at | Actual, measured 2026-12-06 |
|---|---|---|
| `GNVerbDriver.h:12-13` | `GNCharacter.cpp:308`, `:310-311` — velocity gate, 120 cm gate | `GNCharacter.cpp:464`, `:464-472` |
| `GNVerbDriver.h:15` | footstep `ReportNoiseEvent` at `:1646` | `GNCharacter.cpp:2163` (inside `EmitFootstepNoise`, `:2094`) |
| `GNVerbDriver.h:16` | `AGNThreat::OnPerceptionUpdated` at `GNThreat.cpp:1393` | `GNThreat.cpp:1817` (`:1393` is an animation resolve block) |
| `GNVerbDriver.h:18-19` | Stalk gate `:1422`, Charge gate `:1420-1421` | `GNThreat.cpp:1846`, `:1845` |
| `GNVerbDriver.h:36` | landing noise via `MakeNoiseForAI` from `:756` | call at `GNCharacter.cpp:912`; `MakeNoiseForAI` at `:2166-2169` |
| `GNVerbDriver.h:37` | dying-torch noise at `:1558` | `GNCharacter.cpp:2075` |
| `GNVerbDriver.h:43` | `expectedState` log at `GrandpaNightGameMode.cpp:1525` | `:2500` |
| `GNVerbDriver.h:110-111` | `SetListening` forces the torch off at `:908-911` | `GNCharacter.cpp:1427` (inside `SetListening`, `:1416`) |
| `GNVerbDriver.h:111` | listen ends a peek at `:920-923` | `GNCharacter.cpp:1439` |
| `GNVerbDriver.h:114` | `bSpending` at `:1391` | `GNCharacter.cpp:1908` |
| `GNVerbDriver.h:116-118` | `peek refused reason=light-off` at `:970` | `GNCharacter.cpp:1487` |
| `GNVerbDriver.h:131-133` | `GetBatteryBand` at `:1333-1335` | `GNCharacter.cpp:1850` (`ClassifyBattery` at `:1753`) |
| `GNVerbDriver.h:133-134` | drain rate at `GNCharacter.cpp:1213` | the constant is `GNCharacter.h:857`; there is no such cpp line |
| `GNVerbDriver.h:135-136` | `RealSecondsPerGameHour` at `GrandpaNightGameMode.h:328` | `:405` |
| `GNVerbDriver.h:138-139` | `bFlickering` at `:1508`, dying torch at `:1558` | `GNCharacter.cpp:2025`, `:2075` |
| `GNVerbDriver.h:386` | night clock hour at `GrandpaNightGameMode.cpp:2075` | `:3221` |
| `GNVerbDriver.h:945` | `InitCapsuleSize` at `GNCharacter.cpp:43` | `:47` |
| `GNVerbDriver.h:947-948` | `SprintSpeed` at `GNCharacter.h:727` | `:946` |
| `GNVerbDriver.cpp:69-73` | `FindPlayableWorld` at `GNMenuSystem.cpp:1855-1877` / `:1850` | PIE branch at `GNMenuSystem.cpp:2823` |
| `GNVerbDriver.cpp:110-111` | autoplay core ticker at `GNMenuSystem.cpp:1960-1963` | `AddTicker` at `GNMenuSystem.cpp:2924` |
| `GNVerbDriver.cpp:1464` | autoplay wait/stop at `GNMenuSystem.cpp:1903` / `:1944` | same ticker, `GNMenuSystem.cpp:2924`; exact wait/stop lines `UNVERIFIED` |
| `GNVerbDriver.cpp:594` | `LandingNoiseLoudness` at `GNCharacter.h:1104` | `:1323` |
| `GNVerbDriver.cpp:602-603` | `FootstepNoiseLoudness` at `GNCharacter.h:1079` | `:1298` |
| `GNVerbDriver.cpp:609` | crouch multiplier at `GNCharacter.h:1083` | `:1302` |
| `GNVerbDriver.cpp:616` | sprint multiplier at `GNCharacter.h:745` | `:964` |
| `GNVerbDriver.cpp:620-631` | `DyingFlashlightNoiseLoudness` at `GNCharacter.h:703`; `:1508`; `:1558` | `:922`; `GNCharacter.cpp:2025`; `:2075` |
| `GNVerbDriver.cpp:648-649` | public `MovementMode` at `CharacterMovementComponent.h:3007` | `CharacterMovementComponent.h:230` |
| `GNVerbDriver.cpp:986` | 120 cm gate at `GNCharacter.cpp:310-311` | `:464-472` |
| `GNVerbDriver.cpp:1076-1078` | `SetSprintHeld` at `:495`, `UpdateSprint` at `:320` | `GNCharacter.cpp:1653`, `:476` |
| `GNVerbDriver.cpp:1185` | "MovementMode is not exposed" at `GNCharacter.cpp:775-777` | `:765-790` is camera blend code; the claim is false (`CharacterMovementComponent.h:230`) |
| `GNVerbDriver.cpp:1288` | `Landed()` at `GNCharacter.cpp:792-797` | `:894-914` |
| `GNVerbDriver.cpp:1329` | velocity gate at `GNCharacter.cpp:308` | `:464` |
| `GNVerbDriver.cpp:1531-1533` | `GNCharacter.cpp:1646` footsteps, `:1651` landing/dying torch | `:2094`, `:2166-2169` |
| `GNVerbDriver.cpp:1314-1335` (trip-line comment) | `GNCharacter.cpp:308`; `GNThreat.cpp:1141` | `GNCharacter.cpp:464`; `GNThreat.cpp:1565` |

Citations that are CORRECT and were re-read: `GNThreat.h:51` (0.3), `:67` (0.75),
`:98` (`HearingRange=4000`); `GNCharacter.h:1298/1302/1311/1323/857/922/934/946/964/1295`;
`Pawn.h:499/509/530`; the driver's self-citations used by its own tests
(`GNVerbDriver.cpp:1315`, `:1337`).

**Suggested direction:** re-point the table before the next review round; do not re-derive the
values, they are correct.

**Confidence:** High.

---

## Verified correct (checked, not findings)

- **Ticker re-arm works.** `FTSTicker::FDelegateHandle` is `TWeakPtr<FElement>`
  (`Ticker.h:32`); a ticker returning false is not re-added and its element is destroyed
  (`Ticker.cpp:121-135`, `:142-143`), so `!GVerbDriverBootstrapHandle.IsValid()` at
  `GNVerbDriver.cpp:1548` is false after the bootstrap unsubscribes and a re-issue re-arms.
  There is no ticker bug here.
- **Double `ReapplyActiveHolds` on the onset tick is physics-safe.** `ScaleInputAcceleration`
  clamps the accumulated input to magnitude 1
  (`CharacterMovementComponent.cpp:8152`); only the counter semantics depend on it (F6).
- **Crouch / UnCrouch / Peek / Listen / Flashlight setters are synchronous**, so their
  readbacks (`IsCrouched`, `IsPeeking`, `IsListening`, `IsFlashlightOn`) are valid at record
  time. Only Jump and Sprint are asynchronous (F1, F8).
- **No false fall death after a driver rescue.** `GNCharacter::OnMovementModeChanged`
  (`GNCharacter.cpp:879-892`) re-arms `FallStartZ` on every entry into falling, so a later jump
  cannot compare against the driver's rescue height.
- **Default script timing is consistent with current product values:** torch 10..115 (105 s of
  a 480-unit battery leaves 375, band `full`; the low band needs 384 s > the 360 s night);
  jump apex ~117.6 cm < the 150 cm margin; sprint 62..78 inside `CHASE_1` 60..80; peek 25..27
  inside the lit window; the same-timestamp crouch+walk and sprint+walk pairs depend on the
  `StableSort` at `:223-226`, which is present.
- **`SetScript` validation** (finite, non-negative, past-night-end) and the no-pawn clock
  freeze (`:408-420`) are sound.
- **`EnforceFloorGuard` arithmetic and restore:** `>` vs `>=` boundary, `double` depth,
  `TeleportPhysics`, `StopMovementImmediately`, and `SetMovementMode(MOVE_Walking)` only when
  falling are all deliberate and correctly implemented (`:1298-1391`).
- **Suppressed movement ticks are not counted** as re-applications, matching the header's
  explicit contract (`:1002-1008`).
- **`EndBeat`'s fold of `HoldTicks` / `BatteryNormalized`** into the matching record and its
  refusal to overwrite `bStateReadBack` at close are consistent with the stated design
  (`:899-914`).
- **UHT rationale:** a `const TArray&` return cannot be a `UFUNCTION`; the plain C++ getters
  are the correct workaround (`GNVerbDriver.h:498-509`).

## UNVERIFIED

- Whether the shipped `BP_Threat` overrides `HearingRange` (affects F8's `audible_cm` only).
- Whether the driver is ever armed on `L_TowerNight` / `L_HomeDawn` outside tests (affects F9's
  stairwell scenario and F10).
- The relative tick order of `AGNCharacter` and `AGNVerbDriver` when both guards are armed
  (neither sets a tick group or priority).
- How often the current park save still presents the F4 hole geometry to the driver (the
  character's 23-retrip receipt is from a packaged dev night and predates the current save).
- The exact `GNMenuSystem.cpp` wait/stop lines behind the driver's `:1903` / `:1944` citation.

---

*End of report. Read-only lane: no source change was made.*
