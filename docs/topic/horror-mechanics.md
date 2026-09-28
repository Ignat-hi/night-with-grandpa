# Horror mechanics

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> Related: [`ai-and-npc.md`](ai-and-npc.md) · [`audio-and-music.md`](audio-and-music.md) · [`levels-and-art.md`](levels-and-art.md)

## 1. The core loop

**LISTEN → ASSESS → MOVE / FREEZE → DEFEND → REPEAT, until 06:00.**

Original first-person survival horror, sit-and-survive evolving to roam-and-survive. Inspired by
FNAF 4's night-survival loop **only** — the lore is entirely original and nothing from FNAF is
used. `GDD.md` is the design authority; §§2 and 11–12 are the operative text.

## 2. The four phases

| Phase | Where | Objective | Grandpa's tactic |
|---|---|---|---|
| 1 — "Чёрный пруд" | the park, night, rain | cross the park from the bus stop to grandma's block | walks his round; hiding in bushes, gazebo, toilet, carousel; light at distance repels him, light in the face (< 9 m) triggers an instant lunge = jumpscare |
| 2 — "Кожзавод №4" | the abandoned leather factory | reach 06:00 on the second floor of the drying shop | less movement, **more standing still and listening**, then lunges; hiding under tables, in cabinets, behind racks; the flashlight is nearly useless here because everything reflects in the puddles |
| 3 — "Утро" | dawn through the shop windows | survive to the end | he stops on the threshold, takes off his cap, and for a second is just an old man who used to check the carousel. He leaves into the rain. Ignat stays. Credits |
| 4 — "Дом" (finale) | the yard and the well | 06:00, hold the door | listens at the door, looks through the peephole — **and he can see the light** |

The narrative braid: Grandpa's work notes in the factory (1979–1991 job slips — *"checked the
carousels, all clear"*, *"flu, didn't go to the shop"*, *"fixed the grandson's carousel"*) — the
street repeats not anger but **habit**. The horror is not of an evil creature but of a place
that loved a man and did not notice he died.

## 3. Player parameters — all measured from source

| Parameter | Value | Where |
|---|---|---|
| `FlashlightIntensity` | **26 000** | `GNCharacter.h:165`; applied in `SetFlashlight` `:393`. ⚠ **It used to be read NOWHERE**, so the torch never lit while the AI worked from it the whole game (it reads the boolean `bIsFlashlightOn`) |
| `FlashlightRange` | **2 400** (= 24 m) | `GNCharacter.h:169`, accessor `GetFlashlightRange()` `:75`. ⚠ The spot in the constructor sets `AttenuationRadius = 2800` (`:56`) — **two different numbers, do not conflate them** |
| `WalkSpeed` / `SprintSpeed` | **240** / **400** | `GNCharacter.h:174`, `:185` |
| `MaxWalkSpeedCrouched` | **110** | `GNCharacter.cpp:68` |
| `JumpZVelocity` | **480** | `GNCharacter.cpp:112`; with `AirControl = 0.30` (`:120`) this gives 235 cm per walking jump, 392 cm sprinting |
| `bCanWalkOffLedges` | **true** | `GNCharacter.cpp:124` — required so that "fall = death" (`FallDeathHeight = 150`) is reachable on foot. ⚠ **This refutes `LEVEL_BUILD_MASTER.md:460-464`**, which claims the player has no ledge guard; `level_tower_spec_2026-09-27.md:51` already corrected it |
| `CrouchedNoiseMultiplier` | **0.45** (2.22× quieter) | `GNCharacter.h:267`, applied `:523` |
| Sprint is not in the base loop | gate: `bChaseActive` + `bSprintHeld` + not listening + not crouching + stamina > 0 | `GNCharacter.cpp:240-247` |
| Stamina | pool **6 s**, recovery **12 s** (`:189`, `:194`) | 12 s linear from zero (`GNCharacter.cpp:156-157`) |
| **Player capsule** | **r 34 / h 164** | `GNCharacter.cpp:42` `InitCapsuleSize(34.0f, 82.0f)` — **the number the navmesh broke on**; see [`ai-and-npc.md`](ai-and-npc.md) §2 |

**Noise radii:** walking is heard at **40 m**, sprinting at **120 m** — near suicide
(`GDD.md:41`). Puddles are the rain's own mechanic: downpour masks footsteps (the hearing
threshold drops) but your own puddle underfoot rings out.

**The one thing that remains unverified:** delivering synthetic key presses into the PIE
viewport. `SlateInspector` sends them to the editor window, not the game one. That is a
test-harness gap, not a binding gap — the bindings and handlers exist and compile.

## 4. Controls — bound in C++, verified in source

`AGNCharacter` creates its own mapping context and all seven actions **in the constructor**, not
in `BeginPlay` — `Source/GrandpaNight/Character/GNCharacter.cpp:130` calls
`InitializeInputBootstrap()`. The engine's call order is
`Constructor → PawnClientRestart → SetupPlayerInputComponent → BeginPlay`, so **`BindAction` runs
before `BeginPlay`** (`:137-155`). The old code created actions in `BeginPlay`, so all seven
binds registered against `nullptr` and the pawn was immobile in PIE with a perfectly correct
Enhanced Input setup.

`CreateDefaultSubobject`, **not** `NewObject` — the latter inside a UObject constructor in 5.8 is
a hard fatal (`UObjectGlobals.cpp:4880`) and takes the editor down at startup.

| Key | Action | Action asset | `MapKey` | Handler | Event |
|---|---|---|---|---|---|
| **W A S D** + **arrows** | move (noise!) | `GNIA_Move` (Axis2D) | `:188-194` | `HandleMove` | `Triggered` (`:541`) |
| **Mouse** (2D) | look | `GNIA_Look` (Axis2D) | `:195-197` | `HandleLook` | `Triggered` (`:542`) |
| **F** | flashlight | `GNIA_Flashlight` (Boolean) | `:198` | `HandleFlashlight` | `Started` (`:543`) |
| **Ctrl** (hold) | listen: freeze, flashlight force-off | `GNIA_Listen` (Boolean) | `:199` | `HandleListenStart` / `End` | `Started` + `Completed` (`:544-545`) |
| **C** | crouch (toggle) | `GNIA_Crouch` (Boolean) | `:200` | `HandleCrouch` → `Crouch()` / `UnCrouch()` | `Started` (`:546`) |
| **Shift** (hold) | sprint — **chase only** | `GNIA_Sprint` (Boolean) | `:203` | `HandleSprintStart` / `End` → `SetSprintHeld` | `Started` + `Completed` (`:547-548`) |
| **Space** | jump (release early = below apex) | `GNIA_Jump` (Boolean) | `:207` | `HandleJumpStart` / `End` → `Jump()` / `StopJumping()` | `Started` + `Completed` (`:549-550`) |
| **E** | ~~hide / hold breath~~ | — | — | ❌ **no code, no binding** | — |

> ⚠ **`E` is not bound — and that is a decision, not an oversight.** `EKeys::E` does not occur in
> `GNCharacter.cpp` at all. Hiding from `GDD.md:42` has no state, no volume and no `SetHidden` in
> the code. Seven actions, ten `BindAction`, one context.
> **`Space` is jump**, deliberately: the comment at `:204-207` records that the previous key
> layout had **no jump key at all**, and that this was survivable only because `JumpZVelocity`
> was 0.

⚠ **Zero `+ActionMappings` in `Config/DefaultInput.ini` does not matter.** Enhanced Input does
not require assets in `Content/`. That inference was the false cause behind "you can't walk in
PIE", and it is retracted in [`known-false-claims.md`](known-false-claims.md).

⚠ **The 7 actions are created at `:151`/`:160-166` in one older citation set, and at
`:171`/`:180-186` in the current one. The current numbers are `:171` (IMC), `:180-186`
(7 actions), `:188-207` (keys), `:229` (`AddMappingContext` — needs a `LocalPlayer`, so that
half physically cannot move earlier), `:535` (`SetupPlayerInputComponent`), `:541-550`
(10 binds).** All earlier line numbers in this project were **20 low** — the values were always
right, the citations were not. Full correction list: `BUILD_REPORT.md` §0.13.8.

## 5. Difficulty

`Research/DIFFICULTY_MODEL.md` and `Research/CHASE_SPECS.md` are the design documents. Player-side:
`Stamina (sprint)` = 6.0 s pool, 12.0 s recovery — sprinting only, never walking, and never
fatal. **A panicked sprint costs twice a clean one.**

> ⚠ **One open conflict, flagged not silently dropped:** the Tower/Home spec
> (`LEVELS_TOWER_HOMEDAWN_SPEC.md:396`) asks for breath-hold recovery of **8.0 s**, but
> `GNCharacter.h:167` and `CHASE_SPECS.md:100` both say **12.0 s**. The 12.0 figure is
> preferred, for one reason: **there is one stamina bar, so there can be one recovery rate.**
> Two rates on one bar means the bar's meaning changes depending on which drain last emptied it,
> and the player cannot learn it. 12.0 is also what the C++ header states, and the spec predates
> the C++ lane. **Treat 8.0 s as superseded.**

> Every number in `CHASE_SPECS.md` is `[PROPOSED]` unless its comment says otherwise. GDD §12
> names the sprint and its chase-only scope but gives no speeds, no pool size and no recovery
> rate. **The 3.0 noise multiplier is the one value the GDD does pin down**, via §2.2's
> 40 m / 120 m.

## 6. Cutscenes and chases

### 6.1 ⛔ None of it exists

`GDD.md` §11 describes 3 cutscenes and §12 describes 2 chases. **There is not a single
level-sequence, camera or director actor in `Content`** — of 72 `.uasset`, **zero** are cutscene
assets. This is a specification, not content.

| Beat | GDD | Duration | Current state |
|---|---|---|---|
| `CS_INTRO` — camera flight over the park in the rain, the carousel turning by itself, landing behind Ignat, grandma's call (TTS RU/EN + subtitles), torch raised, fade | §11 | ~60 s | 12 music cues exist as **invented bed names**; no sequence, no camera, no line |
| `CS_MIDPOINT` — a dawn flash in the shop, Grandpa motionless at a machine, a pan along the wall of job slips, he SLOWLY turns his head to camera (the `antag` face close), blackout | §11 | ~45 s | ⛔ **Blocked.** The GDD builds this finale on a **cap** the GDD itself deleted. `Research/CAP_HOOD_RULING.md` — **needs an LO ruling** |
| `CS_FINALE` — the rain eases, Grandpa at the block entrance takes off his cap, walks into the park, the carousel stops, Ignat at the window, dawn, credits | §11 | ~90 s | ⛔ Shots 1,2,4,5,6,7,8 are buildable; **shot 3 awaits the cap/hood ruling** |
| `CHASE_1` — the entrance is locked, a 20 s chase across the yard to the factory gates: Grandpa in Charge, stamina-sprint (Shift only in a chase), heartbeat music | §12 | 20 s | Nothing built |
| `CHASE_2` — a vertical chase up the tower: he climbs the ladder after you, you jump the catwalks, a fall is death | §12 | — | Nothing built. `BUG-T2`: `Retreat` targets 24 m straight-line off a 5 m deck, a no-op on the Tower — see [`ai-and-npc.md`](ai-and-npc.md) §2.5 |

### 6.2 The engine limitation that shapes the approach

⚠ **The toolset can author level-sequences, camera spawnables, camera-cut sections, transform
keys and bool keys — but it cannot author an event key with a payload, and that is an engine
limitation, not a tooling one.**

**The supported path:** an `InterpNotify` UPROPERTY →
`UMovieScenePropertyNotificationSystem` (which calls a `UFUNCTION` with no arguments) plus a
small director actor timed against the TTS. `Research/sequencer_event_track_workaround.md:12-18`.
Specs: `Research/CUTSCENE_SPECS.md`, `Research/SEQUENCER_BUILD_SPEC.md`.

## 7. What the loop needs and does not have

- ✅ C++ core of the loop (Character / Threat / GameMode) — **built**
- ✅ GameMode night clock, Grandpa's AI, hearing on AI Perception
- ❌ **PhysicsAsset that can actually stop him** — see [`ai-and-npc.md`](ai-and-npc.md) §4
- ❌ The `GNIA_Listen` vignette, the flashlight battery meter, the clock widget
- ❌ The hiding verb (`E`) that the GDD's core mechanic depends on
- ❌ Three cutscenes, two chases
- ❌ Any audio wired to any of it — see [`audio-and-music.md`](audio-and-music.md) §0
- ❌ Two of the four levels

**Specs to read:** `Research/GAMEPLAY_LOOP.md` (§6 is the deepest audit of the C++ defects in
the project), `Research/BEAT_SHEET.md` (the whole narrative timeline with every GDD claim quoted
by line), `Research/LORE.md` (the story bible, Russian), `Research/AI_TUNING.md`.
