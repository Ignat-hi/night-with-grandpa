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
(`GDD.md:46`). Puddles are the rain's own mechanic: downpour masks footsteps (the hearing
threshold drops) but your own puddle underfoot rings out.

> ⛔ **Three `GDD.md` line citations in this file were wrong** — `:41` (noise radii, actually
> `:46`), `:42` (the hiding verb, actually `:48`), and `GDD.md:44` in `audio-and-music.md` §7
> (the 8-minute night, actually `:49`). All three pointed at a heading or a neighbouring
> paragraph, not the sentence. Re-derived 2026-09-30 by reading the file.

**The one thing that remains unverified:** delivering synthetic key presses into the PIE
viewport. `SlateInspector` sends them to the editor window, not the game one. That is a
test-harness gap, not a binding gap — the bindings and handlers exist and compile.

## 4. Controls — bound in C++, verified in source

`AGNCharacter` creates its own mapping context and all **8** actions **in the constructor**, not
in `BeginPlay` — `Source/GrandpaNight/Character/GNCharacter.cpp:130` calls
`InitializeInputBootstrap()`. The engine's call order is
`Constructor → PawnClientRestart → SetupPlayerInputComponent → BeginPlay`, so **`BindAction` runs
before `BeginPlay`** (`:137-155`). The old code created actions in `BeginPlay`, so all the binds
registered against `nullptr` and the pawn was immobile in PIE with a perfectly correct
Enhanced Input setup.

`CreateDefaultSubobject`, **not** `NewObject` — the latter inside a UObject constructor in 5.8 is
a hard fatal (`UObjectGlobals.cpp:4880`) and takes the editor down at startup.

| Key | Action | Action asset | `MapKey` | Handler | Event |
|---|---|---|---|---|---|
| **W A S D** + **arrows** | move (noise!) | `GNIA_Move` (Axis2D) | `:193-194` | `HandleMove` | `Triggered` (`:633`) |
| **Mouse** (2D) | look | `GNIA_Look` (Axis2D) | `:196-197` | `HandleLook` | `Triggered` (`:634`) |
| **F** | flashlight | `GNIA_Flashlight` (Boolean) | `:199` | `HandleFlashlight` | `Started` (`:635`) |
| **Ctrl** (hold) | listen: freeze, flashlight force-off | `GNIA_Listen` (Boolean) | `:200` | `HandleListenStart` / `End` | `Started` + `Completed` (`:636-637`) |
| **C** | crouch (toggle) | `GNIA_Crouch` (Boolean) | `:201` | `HandleCrouch` → `Crouch()` / `UnCrouch()` | `Started` (`:638`) |
| **Shift** (hold) | sprint — **chase only** | `GNIA_Sprint` (Boolean) | `:204` | `HandleSprintStart` / `End` → `SetSprintHeld` | `Started` + `Completed` (`:639-640`) |
| **Space** | jump (release early = below apex) | `GNIA_Jump` (Boolean) | `:208` | `HandleJumpStart` / `End` → `Jump()` / `StopJumping()` | `Started` + `Completed` (`:641-642`) |
| **Esc** | **pause / menu** (NEW 30.09) | `GNIA_Menu` (Boolean) | `:215` | `HandleMenuToggle` | `Started` (`:645`) |
| **E** | ~~hide / hold breath~~ | — | — | ❌ **no code, no binding** | — |

> ⚠ **`E` is not bound — and that is a decision, not an oversight.** `EKeys::E` does not occur in
> `GNCharacter.cpp` at all. Hiding from `GDD.md:48` has no state, no volume and no `SetHidden` in
> the code. **8 actions, 11 `BindAction`, one context.**
> **`Space` is jump**, deliberately: the comment at `:205-208` records that the previous key
> layout had **no jump key at all**, and that this was survivable only because `JumpZVelocity`
> was 0.

⚠ **Zero `+ActionMappings` in `Config/DefaultInput.ini` does not matter.** Enhanced Input does
not require assets in `Content/`. That inference was the false cause behind "you can't walk in
PIE", and it is retracted in [`known-false-claims.md`](known-false-claims.md).

✅ **Re-derived 2026-09-30, and every line number in this table moved.** The section used to cite
the actions at `:171`/`:180-186` and the binds at `:541-550`. Measured now: **8 actions created
at `:181-187` plus `:214`** (`GNIA_Menu` is built separately from the other seven, which is why
it was missed) and **11 binds at `:633-645`**. `AGENTS.md` §4 carried the older "7 actions,
10 `BindAction`" — the `Esc` row is new and is why both counts moved.
⚠ This is the third time these two numbers have been cited from memory. **They are countable in
five seconds; do not inherit them.**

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

### 6.1 🚧 Three cutscenes now exist; both chases still do not

⛔ **"None of it exists" is RETRACTED (2026-09-30).** Three cutscene sequences exist:

| Asset | Size | Note |
|---|---:|---|
| `Content\GrandpaNight\Cutscenes\CS_01_Gate.uasset` | 17 699 B | `bindings=1`, bound camera cut |
| `Content\GrandpaNight\Cutscenes\CS_02_Factory.uasset` | 17 842 B | `bindings=1`, bound camera cut |
| `Content\GrandpaNight\Cutscenes\CS_03_Dawn.uasset` | 17 815 B | `bindings=1`, bound camera cut |

> ⚠ **UNRESOLVED CONTRADICTION, deliberately left standing.** One check reports
> **`bindings=1` with a bound camera cut** for all three. An earlier check reported
> **`binding_count 0`**. **Both readings are recorded and neither has been withdrawn.** They
> cannot both be right about the same three files. This needs **one** editor inspection of
> `Content\GrandpaNight\Cutscenes\` and it is the cheapest open question in this section — a
> stub with zero bindings and a real sequence with a camera cut are completely different
> amounts of work remaining.
>
> Note the names follow the three **phases** (`Gate` / `Factory` / `Dawn`), **not** `GDD.md` §11's
> beat names (`CS_INTRO` / `CS_MIDPOINT` / `CS_FINALE`). Do not expect a mapping between them.
> And see `audio-and-music.md` §3 — **three large `CS_*` assets in `Content\Audio\Music\` are
> the music beds, not these sequences.** A `CS_*` glob returns nine files and distinguishes
> nothing.

`GDD.md` §11 describes 3 cutscenes and §12 describes 2 chases. The cutscenes now have assets;
the chases do not.

| Beat | GDD | Duration | Current state |
|---|---|---|---|
| `CS_INTRO` — camera flight over the park in the rain, the carousel turning by itself, landing behind Ignat, grandma's call (TTS RU/EN + subtitles), torch raised, fade | §11 | ~60 s | Sequence asset exists (as `CS_01_Gate`, name notwithstanding); **shot content unverified**; 12 music cues exist as invented bed names |
| `CS_MIDPOINT` — a dawn flash in the shop, Grandpa motionless at a machine, a pan along the wall of job slips, he SLOWLY turns his head to camera (the `antag` face close), blackout | §11 | ~45 s | Sequence asset exists (as `CS_02_Factory`); ⛔ **Blocked on content** — the GDD builds this finale on a **cap** the GDD itself deleted. `Research/CAP_HOOD_RULING.md` — **needs an LO ruling** |
| `CS_FINALE` — the rain eases, Grandpa at the block entrance takes off his cap, walks into the park, the carousel stops, Ignat at the window, dawn, credits | §11 | ~90 s | Sequence asset exists (as `CS_03_Dawn`); ⛔ shot 3 awaits the cap/hood ruling |
| `CHASE_1` — the entrance is locked, a 20 s chase across the yard to the factory gates: Grandpa in Charge, stamina-sprint (Shift only in a chase), heartbeat music | §12 | 20 s | Nothing built |
| `CHASE_2` — a vertical chase up the tower: he climbs the ladder after you, you jump the catwalks, a fall is death | §12 | — | Nothing built. `BUG-T2`: `Retreat` targets 24 m straight-line off a 5 m deck, a no-op on the Tower — see [`ai-and-npc.md`](ai-and-npc.md) §2.5. And the tower **bakes no navmesh at all**, so a vertical chase there has no surface to walk |

### 6.2 The engine limitation was ours, not the engine's

⛔ **RETRACTED 2026-09-30.** This section asserted, in bold, that authoring an event key **with
a payload** "is an engine limitation, not a tooling one." **It is not an engine limitation.**
Sequencer *can* carry an event key with a payload in 5.8 —
`add_event_trigger_section()` → `get_channels_by_type(MovieSceneScriptingEventChannel)` →
`add_key()`. **The gap was our MCP bridge**, which passes payloads as strings-only from Python.
`known-false-claims.md` §25.

The workaround below is therefore **not required by the engine**; keep it only as a fallback.

**The supported path:** an `InterpNotify` UPROPERTY →
`UMovieScenePropertyNotificationSystem` (which calls a `UFUNCTION` with no arguments) plus a
small director actor timed against the TTS. `Research/sequencer_event_track_workaround.md:12-18`.
Specs: `Research/CUTSCENE_SPECS.md`, `Research/SEQUENCER_BUILD_SPEC.md`.

## 7. What the loop needs and does not have

- ✅ C++ core of the loop (Character / Threat / GameMode) — **built**
- ✅ GameMode night clock, Grandpa's AI, hearing on AI Perception
- 🚧 **Menu, pause menu (Esc) and HDR calibration screen — built in C++ and rendered, but the
  calibration screen has NO runtime entry point**: `SetCalibrationWidgetClass` has **zero
  callers** and no menu row maps to `EGNMenuAction::NitsCalibration`, so it is reachable only
  from a test. The settings page is a **one-row stub with no Back button**, i.e. a soft-lock.
  Render verdicts: `AGENTS.md` §4.1, `rendering-and-dlss.md` §4.1
- ❌ **PhysicsAsset that can actually stop him** — see [`ai-and-npc.md`](ai-and-npc.md) §4
- ❌ The `GNIA_Listen` vignette, the flashlight battery meter, the clock widget
- ❌ The hiding verb (`E`) that the GDD's core mechanic depends on
- 🚧 Three cutscenes — **assets now exist**, shot content and the binding contradiction are open
  (§6.1). **Two chases — nothing.**
- ✅ ~~❌ Any audio wired to any of it~~ **Wired and playing** (61 clips). ⛔ **But the audio and
  voice test suites have never executed** — 16 of 85 tests are skipped by a prefix typo, and
  they are exactly those suites. `audio-and-music.md` §0.1, §7.
- ✅ ~~❌ Two of the four levels~~ **All four `.umap` exist.** ⛔ **Tower and Home bake no
  navmesh**, so nothing walks in them. `levels-and-art.md` §3

**Specs to read:** `Research/GAMEPLAY_LOOP.md` (§6 is the deepest audit of the C++ defects in
the project), `Research/BEAT_SHEET.md` (the whole narrative timeline with every GDD claim quoted
by line), `Research/LORE.md` (the story bible, Russian), `Research/AI_TUNING.md`.
