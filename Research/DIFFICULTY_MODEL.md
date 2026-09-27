# DIFFICULTY_MODEL — Night with Grandpa (UE 5.8)

**Lane:** Agent 4 — player-side difficulty.
**Owner of this file only.** New file, 2026-09-25.
**Companion:** `Research/AI_TUNING.md` (AI side, difficulty presets in its §B). Cross-referenced
throughout by `file:line`; the two files are written to be mutually consistent.
**Scope of writes:** `Research/` only. `Source\`, `Config\`, `Content\`, `Art\`, `Audio\` and the
`.uproject` are **untouched**. No UBT build, no editor, no Blender, no REAPER, no `llama-server` /
`ask-eyes.ps1`.

**Rule:** every claim about existing code cites `file:line`. Every number not traceable to `GDD.md`
is `[PROPOSED]`. This tunes an approved design; it does not redesign it.

---

## 1. The player has five verbs. Two of them are not implemented.

The GDD's loop is «СЛУШАЙ → ОЦЕНИ → ДВИГАЙСЯ/ЗАМРИ → ОБОРОНЯЙСЯ → ПОВТОР» (`GDD.md:37`), and
`GDD.md:40-42` enumerates the player's kit. Measured against `GNCharacter.h` / `GNCharacter.cpp`:

| Verb | GDD | Input | Implemented? | Evidence |
|---|---|---|---|---|
| **Listen** | `GDD.md:39` — «зажатый Ctrl / ear-режим», world narrows, his steps become «громче/направленнее» | `LeftControl` | 🟡 **Partly.** State exists and works (`GNCharacter.cpp:264-272`, `:241-262`). It anchors you in place (`:256-259`) and forces the light off (`:250-253`). **The audio payoff does not exist** — there is no ear-mode filter, no vignette, and nothing reads `IsListening()` in C++. It is a stance with no effect. |
| **Move** | `GDD.md:40` — «Тихо двигайся (WASD…)» | WASD + arrows | ✅ **Yes.** `GNCharacter.cpp:80-86`, `HandleMove` `:188-204`. |
| **Crouch** | `GDD.md:40` — «крадучись — C» | `C` | ✅ **Yes.** `GNCharacter.cpp:274-284`. 110 cm/s (`:48`), noise × 0.45 (`GNCharacter.h:229`). |
| **Flashlight** | `GDD.md:41` — «дальний луч → Дед уходит… ближний (< 9 м) → мгновенный рывок» | `F` | 🟡 **Yes, minus the battery.** `GNCharacter.cpp:212-239`. No charge, no flicker, no per-level pickup count — `GDD.md:41` says «Фонарь мигает при разряде (батарейки собираются по уровню)». See §2.6. |
| **Sprint** | `GDD.md:40` + `GDD.md:166` — chase-only, Shift | `LeftShift` | ✅ **Yes, correctly gated.** `GNCharacter.cpp:137-142`: sprint requires `bChaseActive && bSprintHeld && !bListening && !IsCrouched() && Stamina > 0`. **But `bChaseActive` is never set by anything in C++** — `SetChaseActive` (`GNCharacter.cpp:296-306`) has zero callers. Sprint is unreachable in the current build. |
| **Hide** (E) | `GDD.md:42` — «Укрытия (E): кусты/шкаф/под столом» | **none** | 🔴 **No.** No `E` binding exists in the bootstrap (`GNCharacter.cpp:80-95` binds WASD, arrows, mouse, F, Ctrl, C, Shift). No hide state, no hide volume, no `SetHidden`. |
| **Hold breath** (Space) | `GDD.md:42` — «зажми „задержать дыхание" (пробел), шкала воздуха» | **none** | 🔴 **No.** See §4. |

**Three of the seven GDD verbs are missing or inert.** That is the honest starting point for any
difficulty model: **the difficulty curve is currently a single axis (how far Grandpa hears you) and
the player has almost no counterplay to move on it.**

---

## 2. The cost of each verb

### 2.1 Crouch — `[PROPOSED]` cost model, current implementation

| Property | Value | Where | Source |
|---|---|---|---|
| Speed | 110 cm/s vs 240 walk | `GNCharacter.cpp:48`, `GNCharacter.h:147` | current default |
| Noise multiplier | **× 0.45** | `GNCharacter.h:229` | current default |
| Audible reach | 18 m at Normal difficulty | derived — `AI_TUNING.md` §B.2 | `[PROPOSED]` |
| Footstep interval | every **120 cm** travelled | `GNCharacter.h:222`, used `GNCharacter.cpp:120-126` | current default |

Two consequences a designer must know:

- **Crouch is currently almost pure upside.** 46 % of walk speed for 45 % of the noise is a nearly
  free doubling of stealth. `GDD.md:40` calls it «тихо двигайся» with no cost attached, so this is
  *consistent with the GDD* — but it means there is no reason to ever walk, which removes a
  decision from the loop. §5 recommends the missing cost.
- **Crouch is silently soundless below 40 cm/s.** `GNCharacter.cpp:118` gates every footstep on
  `GetVelocity().Size() > 40.0f`. Since crouch speed is 110, normal crouching still emits — but
  **any** motion under 40 cm/s emits nothing, in any gait. This is an undocumented, untunable
  safe-movement band. It is the closest thing the game has to an invisibility cloak and it is not
  in the GDD. It is also an unfair-death source in reverse — see §6.

### 2.2 Listen — the verb with no payoff

`GDD.md:39` promises three things when the player holds Ctrl: the world narrows, his steps get
louder, and they become *directional* via 7.1.4 localisation. The code delivers the **stance**
(`GNCharacter.cpp:241-262`) and none of the three payoffs.

It also **costs the player their light** (`:250-253` forces the flashlight off) and their
movement (`:256-259` stops movement immediately). So today, Listen is a pure downside with a
promise attached. It cannot be part of a difficulty curve in that state.

`[PROPOSED]` fix, ordered by value per unit of work:
1. `OnListeningChanged` already fires (`GNCharacter.cpp:261`) — a Blueprint can do the vignette
   today with **zero C++**.
2. The audio side needs a MetaSounds filter on the threat's footsteps, gated on `IsListening()`.
   `GDD.md:104` already records that the project's spatial config is **binary Resonance Audio
   (HRTF)**, not 7.1.4, so exact localisation is not currently available — the honest fallback is
   a *distance-gated* volume boost, which still gives the player something.

### 2.3 Flashlight — the only real lever, and it is a double-edged one

`GDD.md:41` and `AI_TUNING.md` §B.4 both treat the 9 m lethal range as a pinned rule
(`FlashlightLethalRange = 900`). The decision costs are therefore **not** about the light itself but
about what turning it on does to your ears:

| Turning the light on | Evidence | Cost |
|---|---|---|
| He registers a soft position | `GNThreat.cpp:183-188` — `OnPlayerFlashlight` writes `LastKnownNoiseLocation` even though the GDD never says a click is audible | `[PROPOSED]` keep: it is the only reason the light has an off-switch cost |
| On the Tower deck above, it is safe | `AI_TUNING.md` §B.4, `FlashlightVerticalLethalRange = 300` | inverted: light is a *tool* upstairs |
| Anywhere else, holding it ≥ `FlashlightScareTime` retreats him | `GNThreat.cpp:350-355` | the good case |
| Holding it within 9 m **in his face** kills you | `GNThreat.cpp:341-349` | the FNAF4 dilemma, `GDD.md:41` |
| Battery | **absent** | `GDD.md:41` promises «Фонарь мигает при разряде (батарейки собираются по уровню)» — `[PROPOSED]` `FlashlightBatterySeconds` per level + a flicker curve |

**Design note `[PROPOSED]`:** the battery is the only stated mechanism that makes the flashlight a
*resource* rather than a toggle, and a resource is what creates a difficulty curve. Without it,
difficulty can only be dialled by changing how far away he spawns. Flag this to LO — it is a
**missing GDD mechanic that the GDD explicitly promised**, so implementing it is restoration.

### 2.4 Sprint — the only movement option with a cost, and it is currently unreachable

| Property | Value | Where | Status |
|---|---|---|---|
| Speed | 400 cm/s (1.67× walk) | `GNCharacter.h:158` | `[PROPOSED]` in the source comment itself |
| Gate | chase only | `GNCharacter.cpp:137-142` | wired |
| **Gate setter** | `SetChaseActive` | `GNCharacter.cpp:296-306` | 🔴 **zero callers** |
| Pool | 6.0 s | `GNCharacter.h:162` | `[PROPOSED]` |
| Recovery | 12.0 s | `GNCharacter.h:167` | `[PROPOSED]`, deliberately 2× the pool |
| Noise | **× 3.0** | `GNCharacter.h:172` | 🔒 **GDD-pinned** — `GDD.md:40`, 120/40 |

The pool reads in seconds by construction: «One stamina unit is one second of sprint»
(`GNCharacter.cpp:146-148`). Recovery is computed as `Pool / Recovery` per second
(`:156-157`), zero-guarded, so a designer setting 0 does not divide by zero.

**Sprint is the correct design for a chase and the wrong design for the base loop** — the source
comment at `GNCharacter.cpp:42-46` says so explicitly, and `GDD.md:166` carves out the exception.
The problem is purely that nothing opens the gate. `GDD.md:166` names CHASE_1 (Phase 1→2, 20 s) and
`GDD.md:167` CHASE_2 (tower ladder). **Both are level events.** So the fix is a level Blueprint
calling `SetChaseActive(true)` — **no C++ required.** It is on the critical path for §5's fairness
model, because a chase with no sprint is a scripted death.

### 2.5 Hide — designed, not built

`GDD.md:42` is unusually specific: hiding works, and **inside a hide your breathing is audible to
him if he is within 3 m**, so you must hold your breath. This is the GDD's best mechanic and it has
**zero implementation**: no `E` binding, no hide state, no breath meter, and the 300 cm constant
exists nowhere.

`[PROPOSED]` implementation sketch, in dependency order, all Blueprint-side except the first:
1. `IA_Hide` (an input action — blocked behind todo #0, `AGENTS.md` §4 priority 0) bound to `E`.
2. A `bHidden` bool on `AGNCharacter` with a `BlueprintImplementableEvent` hook, mirroring the
   existing `SetListening` shape (`GNCharacter.cpp:241`).
3. `HoldBreathSeconds` (Space) → `bHoldingBreath`.
4. While `bHidden && !bHoldingBreath`, emit a **breathing** noise via `MakeNoiseForAI`
   (`GNCharacter.h:187`, `GNCharacter.cpp:351-354`) — the function that exists and has no caller,
   with exactly the right signature. Loudness `[PROPOSED]` 0.18 normally, 0.0 while holding.
   `AI_TUNING.md` §F.1 item 6 makes the same argument.
5. `HideBreathLoudness = 0.18` needs a tuning position relative to `StalkHearingThreshold = 0.3`
   (`GNThreat.h:45`): `0.18 < 0.3`, so **breathing inside a hide does not trigger a stalk** — it
   refreshes his fix but does not escalate. That is exactly the GDD's intent (`GDD.md:42`: he hears
   it at 3 m), so `0.18` is the value that makes `StalkHearingThreshold` mean something. **It only
   works once the loudness wiring in `AI_TUNING.md` §C.4 exists.** The two deliverables are
   load-bearing on each other.

### 2.6 What the player cannot do at all

| Missing | GDD | Blocks |
|---|---|---|
| Hide (E) | `GDD.md:42` | a whole verb, and `GDD.md:28`'s «под столами, в шкафах, за стеллажами» for Phase 2 |
| Hold breath (Space) | `GDD.md:42` | the hide skill-expression |
| Flashlight battery | `GDD.md:41` | the only resource pressure in the game |
| Difficulty selection | — | the entire `AI_TUNING.md` §B preset table |
| Per-phase AI escalation | `GDD.md:27-29` | the entire `AI_TUNING.md` §D curve |

---

## 3. The stamina / breath system

### 3.1 What the GDD says

Two statements, and they are **not the same system**:

- `GDD.md:42` — inside a hide, holding Space gives a **breath meter** («шкала воздуха»). This is a
  *hiding* resource.
- `GDD.md:168` — «Стамина связана с дыханием (breath-hold система).» Stamina is *tied to* breathing.

### 3.2 What the code has

**Stamina alone, and it is sprint-only.** `GNCharacter.h:214` (`float Stamina`), drained and refilled
entirely inside the `bSprintActive` block (`GNCharacter.cpp:144-159`), and the sprint block is
itself gated on `bChaseActive` (`:137`). So today:

```
stamina exists  ⟹  only drains during a chase sprint  ⟹  which can never happen  ⟹  stamina is unreachable
```

`GNCharacter.cpp:310-313` deliberately lets `SetSprintHeld` ignore `bChaseActive` so that holding
Shift outside a chase is a no-op rather than an error — correct, and it means the player will hold
Shift constantly and see nothing. That is a **teaching** problem, not a bug: the game never says
Shift is chase-only, because the input legend does not exist either (todo #0).

There is no breath member, no hold-breath state, no air scale, and no `OnBreathChanged` hook. The
HUD hook that does exist is `OnStaminaChanged` (`GNCharacter.h:129`, fired from
`GNCharacter.cpp:162-167`, quantised to 20 steps).

### 3.3 The honest assessment, and the `[PROPOSED]` resolution

**`GDD.md:168` ("stamina is tied to breathing") is, in the current build, an aspiration rather than
a design.** One integer cannot model two different resources with different failure modes: a
sprint pool that empties means *slower*; a breath meter that empties means *you were heard*. Merging
them would destroy the hide mechanic's whole skill expression, which is the interesting part.

`[PROPOSED]`, two separate meters, and the GDD sentence is honoured by their **interaction** rather
than their identity:

| Meter | Range `[PROPOSED]` | Drain | Refill | Failure |
|---|---|---|---|---|
| `Stamina` (sprint) | 6.0 s pool, 12.0 s recovery | sprinting only | not sprinting | cannot sprint. No death. |
| `Breath` (air) | 8.0 s hold, refills at 1.0× after a 1.5 s delay `[PROPOSED]` | holding breath while hidden, at 1.0/s | not holding | **loud exhale**: `MakeNoiseForAI(0.30, Loc)` — a noise at exactly `StalkHearingThreshold`, which is a stalk trigger, not a charge. |

**The tie between them `[PROPOSED]`:** a full sprint drains the breath pool at 0.25/s as well, so a
chase that is survived by sprinting leaves you unable to hide quietly afterwards. That makes
`GDD.md:168` literally true ("stamina is tied to breathing"), gives the two chases a cost beyond
survival, and creates the only interesting decision the current design has room for: *sprint now
and hide badly later, or walk and hide well now.*

Both numbers are `[PROPOSED]`. Neither is in the GDD.

---

## 4. How player skill maps onto the four difficulties

`AI_TUNING.md` §B defines Easy / Normal / Horror / Nightmare. The design principle for the player
side is: **difficulty should change what the player must *know*, not what they are able to *do*."**

| | Easy | Normal | Horror | Nightmare |
|---|---|---|---|---|
| **The lesson** | "He hears you. Walk quietly." | "He hears you, and light is a weapon." | "Light is a weapon *and* a liability." | "Every input is a decision with a price." |
| **Crouch** | correct answer, rarely punished | correct answer | needed within 10 s of any noise | the only survivable gait indoors |
| **Flashlight** | free | 1.2 s hold to scare; 9 m to die | 0.72 s hold (Phase 2 × 0.60) | ~0.36 s; and Phase 4's peephole rule punishes it (`GDD.md:156`) |
| **Listen** | flavour | the only way to localise him | mandatory | mandatory, and it is currently a pure downside (§2.2) |
| **Hide** | n/a until built | n/a until built | the intended Phase 2 answer (`GDD.md:28`) | the only Phase 4 answer |
| **Sprint** | n/a outside a chase | chase only, 6 s pool | chase only, 5 s pool | chase only, 4 s pool, and it now costs breath |
| **Rain masking** (`GDD.md:40`) | 0.60 — the rain hides you a lot | 0.75 | 0.85 | 0.95 — the rain barely helps |

**The load-bearing claim in this table:** difficulty is *currently* only expressible on the hearing
axis, because hide, breath, battery and listening-payoff do not exist. `AI_TUNING.md` §B can move
*him*. This file's missing mechanics are what move *the player*. **The two files together are one
model; neither half is sufficient.** Rows 4-6 above are all `NOT YET APPLICABLE` in the current
build, and the difficulty preset work is bottlenecked on them at least as hard as on the AI side.

---

## 5. Fairness checklist

### 5.1 The rule

**Every death must be attributable to a player decision the player could have made differently,
using information the player had before the decision.**

Three sub-tests, because each catches a different failure:

1. **Attributable** — trace the death to a specific input or omission, not to an AI roll, a navmesh
   gap, or a hard-coded timer.
2. **Foreseeable** — the player had the information *before* committing. If the only warning is a
   sound that the current audio mix does not deliver, the death was not foreseeable.
3. **Recoverable-in-principle** — a different input at the same instant produces a better outcome.
   If no input survives, the situation was a death sentence and should have been telegraphed as
   one.

### 5.2 Current deaths, classified

| # | Death | Attributable? | Foreseeable? | Verdict |
|---|---|---|---|---|
| 1 | **Walking into 220 cm in the dark** (`GNThreat.cpp:368-373`) | ✅ yes | 🟡 only if audio tiering worked — and it does not, `CloseProximityDistance` is dead (`AI_TUNING.md` §F.1 #4) | 🔴 **UNFAIR today.** A 3D proximity kill with no proximity cue. Fixing the tier reader (§F.3) is the *entire* fix. |
| 2 | **Flashlight in his face under 9 m** (`GNThreat.cpp:341-349`) | ✅ yes — the player chose to hold the light | ✅ yes, and it is the GDD's stated rule (`GDD.md:41`) | ✅ **FAIR.** The FNAF4 dilemma working as designed. |
| 3 | **Being charged because you sprinted** | 🔴 **no** — `OnPerceptionUpdated` hard-codes `LastNoiseLoudness = 1.0f` (`GNThreat.cpp:164`), so sprinting is indistinguishable from walking | ✅ yes, the player knows sprinting is loud | 🔴 **UNFAIR — and inverted.** `GDD.md:40` promises sprinting is *more* dangerous than walking. Today it is *less* (a stalk, not a charge). Fix: `AI_TUNING.md` §C.4. |
| 4 | **Crouching and being found anyway** | 🔴 **no** — crouch buys distance but not silence, because loudness is discarded | 🟡 the player believes crouch is stealth | 🔴 **UNFAIR.** `CrouchedNoiseMultiplier` (`GNCharacter.h:229`) promises stealth it cannot deliver. Same fix as #3. |
| 5 | **Grandpa frozen in your face for 8 s** (BUG-T2, fixed but unverified) | 🔴 no | ✅ yes, visually obvious | 🟡 **Was unfair, fix is unverified in PIE.** The fix (`GNThreat.cpp:272-304`) is sound, but the **same failure class remains in Stalk and Charge** (`AI_TUNING.md` §E.2) — those states re-issue impossible moves every frame with no failure path. |
| 6 | **Stalk pinned against a railing for 14 s** | 🔴 no | ✅ yes, visible | 🔴 **UNFAIR, and nobody has reported it** because `L_TowerNight` does not exist. Predicted in `AI_TUNING.md` §E.2. |
| 7 | **Dying to the clock** | ✅ yes, if the player knew the clock was running | 🟡 there is no clock UI (`GDD.md:43` promises «шкала ночи, часы на экране») | 🔴 **UNFAIR.** Phase 1 wins by standing still for 6 min (`GrandpaNightGameMode.cpp:70-73`, unconditional). Two problems: no UI, and the win condition is wrong for Phase 1 (`GDD.md:43` says «любое время» — reach the door). Fix: `AI_TUNING.md` §D.1. |
| 8 | **Dying in a chase because you had no sprint** | 🔴 no — `bChaseActive` has no setter, so sprint is unreachable | 🔴 no — nothing tells the player Shift is chase-only | 🔴 **UNFAIR, total.** `SetChaseActive` (`GNCharacter.cpp:296-306`) has zero callers. **A chase today is an unwinnable scripted death.** Level-side fix, no C++ (`§2.4`). |
| 9 | **Killed while the game was in a state the player could not exit** | 🟡 depends | 🟡 | 🟡 **`SetListening` stops movement unconditionally** (`GNCharacter.cpp:256-259`). If he arrives while you listen, you cannot move until you release Ctrl — and releasing is not instant input. `[PROPOSED]` add a 0.3 s input buffer, or an automatic release on `bListening` when he is within `AttackDistance`. |
| 10 | **Falling to death on the Tower** | n/a | n/a | ⚪ **CANNOT HAPPEN — and the GDD thinks it can.** `GDD.md:167` CHASE_2 says «падение = смерть», but the player has `bCanWalkOffLedges = false` (`GNCharacter.cpp:49`) and `JumpZVelocity = 0.0f` (`:50`). **The player physically cannot fall off anything.** A GDD rule with no implementation; either implement a fall or strike the rule. Not unfair — *absent*. |

### 5.3 The four unfair cases, ranked

1. **#3 + #4 — the loudness axis is severed.** One root cause (`GNThreat.cpp:164`), one fix
   (`AI_TUNING.md` §C.4), and it makes *two* declared mechanics (`StalkHearingThreshold`,
   `ChargeHearingThreshold`) plus one player mechanic (`CrouchedNoiseMultiplier`) start working. It
   also happens to be the fix that delivers the GDD's 40 m/120 m hearing figures. **Highest ratio of
   fairness-restored to risk-taken in this entire document.**
2. **#8 — chases are unwinnable.** `SetChaseActive` has no caller, so the GDD's two chases
   (`GDD.md:166-167`) are death sentences. Fix is level-side and needs no C++.
3. **#1 + #7 — the player is never told how close he is.** The proximity tiers exist as an enum
   (`GNGameTypes.h:29-34`) and two constants (`GrandpaNightGameMode.h:89, 92`) and **nothing reads
   them**. One `BlueprintPure` function fixes it (`AI_TUNING.md` §F.3).
4. **#6 — the unguarded Stalk/Charge move.** Predicted, unreported, and it is the same defect class
   as the two BUG-T2 fixes already in the file. ~15 lines.

**Honest summary: of the ten classified outcomes, one is fair, two are absent, one is
borderline, and six are unfair — and five of the six trace to a single discarded value at
`GNThreat.cpp:164` or to an unwired constant.** The difficulty curve does not exist because the
*feedback* curve does not exist, not because the AI is too strong. A player cannot play a curve
they cannot perceive.

---

*End of `DIFFICULTY_MODEL.md`. No file outside `Research\` was modified. Nothing in this document was
verified in PIE; the four AI fixes (BUG-T1/T2/T3, `IsAlreadyBound`) remain unobserved, and no
claim here depends on them having been observed.*
