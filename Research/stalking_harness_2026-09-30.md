# Stalking harness — objective #5, the Stalk/Charge blocker

**Date:** 2026-09-30 · **Lane:** AI-input-harness · **Owns:** `_staging/build/ai_input_harness.py`,
this file · **Read-only** on all `Source/` files

> Every `file:line` below was opened in this session. Nothing is inherited from a
> brief or a predecessor's notes. Where I could not check something I say so.

---

## 1. Verdict, up front

**The recorded conclusion — "the unblocking input is a human at the keyboard, or
an input-injection harness through the PlayerController" — is wrong on both
halves, and the harness I wrote needs neither.**

- There is **no** input-injection route through the PlayerController that a
  Python/MCP bridge can reach. Not "it's hard" — it does not exist in this
  engine build (§4.1).
- **Gravity is an input source.** A fall produces genuine velocity written by
  `UCharacterMovementComponent`, which opens the 40 cm/s gate at
  `GNCharacter.cpp:299` honestly, and the same fall ends in `Landed()`, which
  emits a 0.9-loudness hearing event at `GNCharacter.cpp:740` **with no input
  at all**.

**The one approach most likely to actually work: drop the player 135 cm and
watch.** `_staging/build/ai_input_harness.py` does that. Untested by me — I am
forbidden from touching the engine this wave — but it is the only route I found
that needs no `Source/` edit, no key injection, and no human.

**The window is 30 cm wide and that is the entire trick:**

| Constant | Value | Site |
|---|---|---|
| `FootstepIntervalDistance` | **120.0** cm | `GNCharacter.h:1051` |
| `FallDeathHeight` | **150.0** cm | `GNCharacter.h:1067` |

`Landed()` triggers `TriggerDeath()` and **returns** if the drop exceeds 150 cm
(`GNCharacter.cpp:729-734`), so the landing noise never fires. The footstep
block needs 120 cm of travel (`GNCharacter.cpp:302`). A drop in **[120, 150]**
does both. A drop outside it does neither. 135 cm is the midpoint.

The resulting noise ladder hits both target states in one event:

- in-fall footstep, `0.55` ≥ `StalkHearingThreshold` `0.3` → **Stalk**
  (`GNThreat.cpp:1295`)
- landing, `0.9` ≥ `ChargeHearingThreshold` `0.75` → **Charge**
  (`GNThreat.cpp:1293-1294`, gate open at `GNThreat.h:76` `bChargeOnLoudNoise = true`)

---

## 2. Why the three failed substitutions failed

All three failed for the same reason, and it is worth naming precisely because
it is the reason the fourth one works.

1. **Teleport produces zero velocity.** True, and irrelevant — a teleport sets
   position, never velocity. But the harness does not stop at the teleport. It
   raises the pawn into the air and lets real ticks run; gravity supplies the
   velocity afterwards. My harness prints the same-tick velocity specifically
   to *demonstrate* the trap (`velocity in the SAME tick as the write = 0.00`).
2. **One MCP Python step means no tick between write and read.** Correct, and
   this is the failure that looked most permanent. It is fixed by *phasing*,
   not by a different injection method: the script registers a slate post-tick
   callback (the `navpatrol.py` house pattern), writes in phase 1, and reads in
   phase 2 on a later tick. Real PIE ticks pass in between.
3. **Poking `CharMoveComp.Velocity` is overwritten from input next tick.**
   Correct. The fall is not a poke — `UCharacterMovementComponent` *writes* that
   velocity from gravity and owns it.

Note the shape of it: three attempts failed because they tried to *fabricate*
velocity. None tried to *obtain* it.

---

## 3. Option-by-option, as briefed

### 3.1 C++ automation test injecting the Enhanced Input action — **available, but not needed for #5, and not reachable from Python**

Verified in the 5.8 tree, not assumed:

- `UInputAction::InjectInputForTesting` **does not exist.** `InputAction.h`
  (the real path is `Engine/Plugins/EnhancedInput/Source/EnhancedInput/Public/`
  — a *plugin*, not `Engine/Source/Runtime/`) contains no injection member; the
  only hit for "testing" is `InputAction.h:197`, a comment about trigger
  *evaluation*.
- `EnhancedInputComponent.h`: **0** hits for `Inject|ForTest|Automation`.
- `InjectInputForTesting` / `InputKeyForTesting`: **0 hits across the entire
  `Engine/` tree** (recursive search over all `.h`/`.cpp`).
- `UPlayerInput::InputKey` exists at `PlayerInput.h:618`
  (`FInputKeyParams`, `final`) and `PlayerInput.h:622` (`FInputKeyEventArgs`) —
  but **neither carries a `UFUNCTION` macro** (checked: no `UFUNCTION` within 13
  lines above either declaration). No reflection means no Python binding, so
  **the MCP bridge cannot call it.**

**Consequence:** the tick-separated-input route (option 2 of the brief) is
reachable only from C++. I have specified that test in §6 in case you want it,
but the fall makes it unnecessary for outcome #5.

### 3.2 Calling the movement input handler across a genuine tick — **yes it would work; it is just not callable from Python**

The gate reads `GetVelocity()` (`GNCharacter.cpp:299`), which
`CharacterMovementComponent` derives from accumulated input during its own tick.
`HandleMove` calls `AddMovementInput` (`GNCharacter.cpp:768-769`), so injected
input → consumed next tick → genuine velocity → gate opens. So the *design* is
sound; only the *reachability* fails, per §3.1.

### 3.3 A synthetic-footstep seam in `GNCharacter` — **it does not exist**

This was the most promising idea and it is dead, on access control:

```
GNCharacter.h:80    public:
GNCharacter.h:536   protected:
GNCharacter.h:829   private:
GNCharacter.h:851     void EmitFootstepNoise();     <-- private
GNCharacter.h:924     UFUNCTION() void MakeNoiseForAI(float, FVector);   <-- private
```

`EmitFootstepNoise` is private. `MakeNoiseForAI` is private **and** is a bare
`UFUNCTION()` with no `BlueprintCallable`, so it is not reflection-exposed
either. There is **no** reachable seam, and closing that gap would mean editing
`Source/`, which this lane must not do. (For the record the header's own comment
at `GNCharacter.h:397` already warns that `GetGaitNoiseLoudness` exists so tests
assert the *shipped* expression — that is a read-side affordance, not a seam.)

**This is why I chose the fall:** it reaches the same `UAISense_Hearing::ReportNoiseEvent`
call at `GNCharacter.cpp:1620` through the public tick, with zero Source edits.

### 3.4 Does any part of the chain work with no input at all — **yes, twice over**

- `Landed()` → `MakeNoiseForAI(LandingNoiseLoudness, …)` at
  `GNCharacter.cpp:740`. Loudness `0.9` (`GNCharacter.h:1079`). Fires on any
  landing that does not kill you.
- The dying-flashlight report at `GNCharacter.cpp:1532`, also via
  `MakeNoiseForAI`. Real but slow (battery drain), so it is a fallback, not the
  primary.

So **no input is required to reach Charge.** The entire blocker is the
velocity gate, and gravity satisfies it without input.

---

## 4. The audibility precondition — the harness's main failure mode

Hearing is linear with no ceiling: audible distance is exactly
`HearingRange * Loudness` (`GNThreat.h:78-86`, resting on
`AISense_Hearing.cpp:147`). With `HearingRange = 4000.0` (`GNThreat.h:98`):

| Event | Loudness | Audible to |
|---|---|---|
| walk footstep | 0.55 | **2200 cm (22 m)** |
| landing | 0.90 | **3600 cm (36 m)** |

If the player spawns further than 22 m from Grandpa, a fall near the player is
**not** heard and nothing promotes. The harness measures this up front and
reports `PRECONDITION_FAILURES` rather than letting a red result masquerade as a
game bug.

**Honest limit:** a fall next to him is *not* equivalent to a player walking
toward him from 22 m. This harness models the former only.

---

## 5. What the harness does, and what it cannot prove

`_staging/build/ai_input_harness.py` — 536 lines, pure ASCII (0 non-ASCII bytes),
`ast.parse` clean, **never executed by me**.

Mechanism: wait for PIE + nav (20 s) → measure floor Z by line trace → teleport
the pawn to `floor + 135 cm` with a **complete explicit transform**
(AGENTS.md §2.5: omitted fields read as IDENTITY) → force `MOVE_Falling`
(`SetMovementMode` is `BlueprintCallable`, `CharacterMovementComponent.h:1275`)
→ sample every tick, no further writes → verdict.

It reads the state through the reflection-exposed `GetThreatState()`
(`UFUNCTION(BlueprintPure)`, `GNThreat.h:174`) rather than log-scraping, and
`IsDead()` (`GNCharacter.h:146`) for the death check.

**It reports measurements and labels each PROVEN / NOT PROVEN / UNVERIFIED. It
never asserts success.**

Five things it cannot prove, stated in its own header as well:

1. **Nothing without PIE.** Gravity and `Landed()` need real ticks. In the
   editor world it reports `NO_PIE_WORLD` — a setup failure, not a bug.
2. **Nothing if the threat is disabled or too far** (§4).
3. **It does not prove he walks.** He can be promoted to Charge while frozen at
   z=113 (`nav_patrol_report.txt`: 90 s, max distance 0 cm). Stalk/Charge and
   "he actually approaches" are separate outcomes; only the first is in scope.
4. **It does not exercise the input path.** Gait loudness happens to be the
   walk value, but no key is pressed.
5. **It is untested.** Every Python binding it calls is wrapped so failure
   degrades to a reported precondition error — including the `LineTraceSingle`
   tuple return (`KismetSystemLibrary.h:1270` has an `FHitResult&` out-param, so
   the binding returns `(bool, FHitResult)`, handled both ways) and the
   `MovementMode` enum spelling. A wrong guess must never look like a pass.

**Manual cross-check:** `NightWithGrandpa.log` should carry
`[GNLog] threat state -> Stalk` then `-> Charge` (`GNThreat.cpp:1014`) and
`[GNLog] chase noise gait=walk loudness=0.5500` (`GNCharacter.cpp:1613`).
Per AGENTS.md §2.4, grep those **strings**, never inherit line numbers — the
live log rotates on every launch.

---

## 6. The C++ test, specified but NOT written (as instructed)

Not needed for #5. Write it only if you want the real input path covered.

**File:** `Source/GrandpaNight/Tests/GNStalkChargeTests.cpp` (new), beside the
existing 11 test files.

**Mechanism:** an `IMPLEMENT_SIMPLE_AUTOMATION_TEST` opening `L_ParkNight` in a
PIE world via `FEditorAutomationTestUtilities` / `AutomationOpenMap`, then per
tick:

```cpp
UPlayerInput* PI = PC->GetPlayerInput();
PI->InputKey(FInputKeyParams(EKeys::W, IE_Pressed, /*Delta*/ 1.0));
// ... let >= 1 real tick pass (>= 120 cm travelled) ...
PI->InputKey(FInputKeyParams(EKeys::W, IE_Released, 0.0));
```

`InputKey` is `PlayerInput.h:622`. **The tick separation is the whole test** —
without it you are re-measuring the known failure, not fixing it.

**Assertions:**

| # | Assertion | Source of truth |
|---|---|---|
| 1 | peak `\|velocity\| > 40.0` during the run | `GNCharacter.cpp:299` |
| 2 | ≥ 1 `ReportNoiseEvent` from the character | `GNCharacter.cpp:1620` |
| 3 | emitted loudness ≈ 0.55 walking, 1.65 sprinting | `GNCharacter.h:1054`, `:723` |
| 4 | `GetThreatState()` reaches `Stalk` | `GNThreat.cpp:1295`, `GNThreat.h:51` |
| 5 | sprinting reaches `Charge` | `GNThreat.cpp:1293`, `GNThreat.h:67` |
| 6 | read loudness via `GetGaitNoiseLoudness()`, never a literal | `GNCharacter.h:397` |

Use the world-running pattern already in `GNChaseTests.cpp` rather than
inventing one.

---

## 7. What remains genuinely blocked

1. **The walk defect is untouched and is a different bug.** The navmesh is
   healthy (`nav_island_report.txt`: 441/441 on-mesh, 1 island), yet he is
   frozen at `(53.2, -106.4, 113.3)` with `movement 'Falling'` and
   `threat_nav_travel=93cm` (`NightWithGrandpa.log:3559`, `:3540` — re-verify,
   the log rotates). **Reaching Charge is not the same as reaching the player.**
   Do not let a green promotion result close the movement ticket.
2. **No automated key injection exists, full stop.** Any acceptance criterion
   that needs a *player-initiated* gait change (sprint loudness 1.65, crouch
   suppression 0.2475, jump) requires C++ or a human. My harness covers walk and
   landing only.
3. **A human would only be needed to:** hold W for >120 cm of travel (the real
   input path, 22 m from him), or hold Shift for sprint loudness. **To verify
   outcome #5, a human is not needed** — press Play in `L_ParkNight`, stand
   within 22 m of Grandpa, and step off a 135 cm ledge, or run the harness.
4. **Untested script.** First run may need `DROP_TARGET_CM` nudged: the report
   prints the achieved drop against `[120, 150]` and names which side you
   overshot.
5. **`antag.png` / licensing / HDR / settings menu / cutscenes** — out of lane.

---

## 8. Files

| File | Status |
|---|---|
| `_staging/build/ai_input_harness.py` | **created** (536 lines, ASCII, parse-clean, unrun) |
| `Research/stalking_harness_2026-09-30.md` | **created** (this file) |
| runtime output `_staging/ai_input_harness_report.txt` | written only when the script runs |
| all `Source/` files | **read-only, untouched** |
| any other `_staging/build/` file | **untouched** |

No editor, no `UnrealEditor-Cmd`, no build was launched this wave.
