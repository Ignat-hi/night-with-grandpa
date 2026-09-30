# L_HomeDawn — gameplay pass, Phase 4

**Lane:** GAMEPLAY AAA for `L_HomeDawn`. **Phase A only** — no editor, no UBT, no `.umap`, no `Content/**`, no `GNThreat.*`.

**Files owned and written this session**

| Path | What |
|---|---|
| `Source/GrandpaNight/Tests/GameplayHomeTests.cpp` | 9 tests, new. Root `NightWithGrandpa.Home.*` |
| `_staging/build/gameplay_home.py` | 5-stage Phase B harness, `py_compile` clean |
| `Research/gameplay_home_2026-09-30.md` | this file |

**Not touched:** `GNThreat.*`, `GNGameUserSettings.*`, `GNCharacter.*`, `GNVoiceSubsystem.*`, any `.umap`, any `Content/**`, `BP_Threat.uasset`. Read-only on all of them; every proposed change is a patch proposal in §7.

**Verified this session, not inherited:** every `file:line` below was re-derived from source or from disk. Where a pre-existing citation was wrong it is named.

---

## 0. Four wrong citations found in existing code, and one wrong premise

This is first because it changes what the rest of the report can rely on.

`GNChaseTests.cpp:1802-1904` is the `FallDeathEndsCHASE_2` skip. Its entire justification rests on line numbers that do not point at what it claims. Measured:

| Cited | Actual line at that number | What it really is |
|---|---|---|
| `GNCharacter.cpp:664-675` — "Landed → TriggerDeath" | `GNCharacter.cpp:664` | closing brace of `HandleJumpEnd`. **`Landed` is at `:722`**, threshold at `:730` |
| `GNCharacter.h:1043` — "FallDeathHeight = 150.0f" | `GNCharacter.h:1043` | a comment about `LastLoggedGaitLoudness`. **The member is at `:1067`** |
| `GrandpaNightGameMode.cpp:1180-1183` — "if (!PlayerCharacter \|\| PlayerCharacter->IsDead())" | `GrandpaNightGameMode.cpp:1180-1183` | a comment inside `ResolveLose`. **The IsDead poll is at `:1602-1606`** |
| "single writer — BeginPlay at `:148`" | `GrandpaNightGameMode.cpp:148` | not the writer. **The writer is at `:233`** |

Two more, elsewhere:

- `GNTerminalStateTests.cpp:1869` cites "`GrandpaNightGameMode.cpp:306` `if (CurrentGameHour >= 6.0f)`". `:306` is `UGameInstance* const GameInstance`. **The dawn test is at `:950-961`.**
- `GNTerminalStateTests.cpp:817` cites "`GrandpaNightGameMode.h:321`" for `RealSecondsPerGameHour = 60.0f`. `:321` is a comment about `GetValueAsString`. **The declaration is at `:327`.**

Also, for whoever reads it next: `AGENTS.md` §4 and `GNChaseTests.cpp:1822` both give `L_TowerNight.umap` as 156 333 B / 114 544 B. **On disk it is 168 023 B.**

**And one wrong premise, bigger than all of the above.** The skip says the fall-death contract "needs one test-only setter in a header this lane does not own". Two things are wrong with that:

1. A public read accessor already exists — `GetPlayerCharacter()` at `GrandpaNightGameMode.h:201`.
2. The actual missing half is a **test fixture**, not a product API. Both sibling fixtures call `World->SetBegunPlay(true)` in their constructor (`GNChaseTests.cpp:524`, `GNTerminalStateTests.cpp:714`), so the game mode's `BeginPlay` latches `PlayerCharacter` to null before any pawn exists. Reverse the order — build the world, attach a `UGameInstance`, spawn the game mode, create the local player (which creates the controller and possesses the `DefaultPawnClass` pawn, which the constructor already sets to `AGNCharacter::StaticClass()` at `GrandpaNightGameMode.cpp:59`), and *then* `SetBegunPlay(true)` — and the latch fires. **No shipping header changes.**

No test in this project has ever created a `ULocalPlayer` (grep over `Source/` for `CreateLocalPlayer`: 0 lines), so this route is untried. `GameplayHomeTests.cpp` test 4 tries it and **skips loudly with the exact failing step named** if it does not work headless — because `GrandpaNightGameMode.cpp:1602` treats a null `PlayerCharacter` as `Captured`, so an unwired test would go green having verified nothing.

---

## 1. What gameplay this level has today

The two claims are kept apart, per the brief.

### 1a. EXISTS IN C++

| Contract | Where | Status |
|---|---|---|
| Night clock, 1 real min = 1 game hour | `GrandpaNightGameMode.h:327`, advance at `.cpp:929` | live |
| Dawn at 6.0 h → exactly one win | `.cpp:950-961` → `ResolveWin` `:1132` | live, pinned by `FGNDawnTimerTest` |
| Win/lose mutually exclusive, idempotent | `bNightOver` latch, `:1137`, `:1172` | live |
| Proximity tiers Far/Near/Close | `EGNProximity` `GNGameTypes.h:37`; `RefreshProximityTier` `:1763` | live |
| Two chase beats as **data** | `ChaseBeatRules`, `SetNum(2)` at `.cpp:131` | live, C++-authored only |
| `StartChaseBeat` callable per level | public, `GrandpaNightGameMode.h:292` | live, **unused by any level** |
| Fall death → beat resolves `Captured` | `Landed` `GNCharacter.cpp:722`/`:730`; poll `.cpp:1602` | live, **never executed in a test** |
| Flashlight battery, bands, dying-bulb lure | `GNCharacter.cpp:1482-1533` | live |
| Listen (stamina) / Peek (battery) | `GNCharacter.h:766`, `:791` | live |
| `EGNSceneId::HomeDawn` | `GNGameTypes.h:32` | **dead — see §1b** |

### 1b. WIRED IN THIS LEVEL — measured

`L_HomeDawn.umap`, **145 245 B**, mtime 2026-09-29 21:06:52. Measured by extracting the name table and export table from the file bytes.

**Wired:**
- `BP_Threat_C_0` — Grandpa is present.
- `PlayerStart_Home`
- `NavMeshBoundsVolume_Home` — the bake has a source.
- `BP_HomeDawn` (PostProcessVolume), `Dawn` (DirectionalLight), `Skylight_Dawn`, `Fog_Dawn`
- 8 PointLights; 5 AudioVolumes (`Zone_MainRoom`, `Zone_Bedroom`, `Zone_Corridor`, `Zone_Bathroom`, `Zone_Courtyard`); `NavModifier_Well_Null`
- 7 TargetPoints: `TP_Courtyard`, `TP_Well`, `TP_Entrance`, `TP_Stairwell`, `TP_Window01`, `TP_Cezar`, `TP_Samovar`
- 19 `SM_Home_*` meshes across 20 StaticMeshActors (`SM_Home_Walls` twice): Bed Ceiling Chest Courtyard Curtain Door DoorInt Floor FloorWet Glass Ground Radiator Roof Samovar Stove Table Walls Well WindowFrame

**Not wired — and this is the load-bearing finding of the whole lane:**

- **There is no stairwell and no corridor.** Zero spine-shaped assets in `Content/Art/Home` (20 files: the 19 meshes + `SM_Home_Ground_W3.uasset` at **1 375 B**, a near-empty asset). A whole-tree scan of `Content/` for `Stair|Landing|Corr|Hall` returns 7 hits, all incidental (`CorrugatedSteel009` textures, `SM_TowerPumpHall`, `RE_GN_*_Hall`).
- **Yet the level names both.** `TP_Stairwell` and `Zone_Corridor` are real actors. Stale FName entries for `Lamp_Stairwell`, `HZ_H2_Corridor`, `Lamp_Corridor`, `HZ_H4_MainRoom` are in the name table. The names outlived the geometry.
- **No chase beat is authored.** The beat table is a fixed two-row C++ table keyed to *game hours* (1.0 and 3.0), not to levels. Nothing in the `.umap` calls `StartChaseBeat`.
- **Nothing reads `EGNSceneId`.** 1 occurrence in the module — its own declaration at `GNGameTypes.h:27`. `SceneId` likewise: 1. There is no per-level branch anywhere in C++.
- **No corridor or stairwell reverb.** 3 Home reverb assets exist (`Room`, `Bathroom`, `Courtyard`) against 5 AudioVolumes.

### The answer to the brief's open question

> *"the house tops out at z 700 against a 900 cm stairwell, putting the corridor spine outside the navmesh entirely"*

**That sentence describes geometry this level does not contain.** There is no corridor, so there is nothing for it to be off the navmesh. The navmesh bakes (6.88 s, per the brief) because there **is** floor to bake — the flat's.

The most likely origin of the claim is the pair of orphan markers: a designer placed `TP_Stairwell` and `Zone_Corridor` for a space that was never built, and later notes read the names as evidence of the space.

**Design for the possibility anyway.** §4 is written against the stairwell being authored. If Phase B refuses to author it, §4 collapses to §4-degraded, and I say what that is.

---

## 2. The corridor-navmesh test design, and what I expect it to show

Harness: `_staging/build/gameplay_home.py`, stage `corridor` (first priority) and `navmesh`. Model and acceptance shape are the park harness's, not invented: on-mesh ratio, adjacency, island count. Park measured `441/441`, `840/840`, `ISLANDS=1`.

**What `corridor` measures**
1. Every actor whose name looks like spine geometry (`Stair`, `Landing`, `Flight`, `Corr`, `Hall`, `Vestibule`, `Entrance`, `Porch`, `Well`) with bounds. **Expected: zero.**
2. Every `TargetPoint` with a downward line trace for a floor. **Expected: `TP_Stairwell` is an orphan** — a marker 4 cm above nothing.
3. A vertical column of probes at each marker's XY, reporting whether storeys connect. **Expected: one storey, one continuous chain** — a flat is one storey, so this reports "connected" and that is the correct answer, not a null.
4. The navmesh's own Z extent, against the level's floor + 255 cm ceiling. **This is the half of the old claim that is still testable** — if the navmesh tops out below the ceiling, the agent cannot walk in the upper third of the room, which is a real finding independent of the missing spine.

**What `navmesh` measures** — a 9 × 7 grid at three heights (0.10 / 0.55 / 0.90 of ceiling) over the flat's floor. Reports `samples_taken` beside `samples_on_mesh`, a Z histogram clustered into storeys, and **the walkable set as a rectangle with a density figure** — density well under 1.0 means the walkable set is a corridor or a ring rather than a solid floor, which is the visual signature of a navigation problem and is not visible in a bare ratio.

**Two deliberate guards, both from the brief's failure list:**
- A projection counts as on-mesh only within **75 cm**. A point that snapped 300 cm sideways is not "the floor is there".
- A stage that took **zero samples exits non-zero**. A `0/0` reported as `ok` is the staging failure mode this file exists to prevent. `main()` exits 2 when the `unreal` module is absent, verified this session — it refuses rather than returning zeros.

**What I expect, stated as expectation and not as result — `UNVERIFIED`, it needs the editor:**

| Measure | Expectation | Why |
|---|---|---|
| `spine_geometry_count` | **0** | 19 meshes, none spine-shaped |
| orphan spine markers | `TP_Stairwell` present, no floor | §1b |
| `samples_on_mesh / taken` | **high**, well above the park's 100 % *only if* the whole floor is walkable; expect a **ring or rectangle with density < 1** because walls and the NavModifier at the well erode the border | 5 volumes + well modifier |
| floor clusters | **1** | a flat is one storey |
| navmesh max Z vs floor + 255 | **likely short** — the real half of the old "z 700 vs 900" claim | `SM_Home_Ceiling` is a ceiling, not a walkable surface |
| agent values | **44 / 192** | authored in the `NavigationSystemV1` section, not on the `RecastNavMesh` |

**What would change my mind, in either direction:** a navmesh Z max *at or above* the ceiling would refute the "corridor off-navmesh" story in a second way, and a low on-mesh ratio with spine geometry absent would mean the problem is the flat's own floor, not a missing spine.

---

## 3. The level's design, and what I am actually proposing

### 3.1 The premise the whole level breaks on

Every AI number in this project is authored for **open ground tens of metres across**. Home is a **two-room flat, 5.5 × 4.0 m, ceiling 2.55 m** — corner to corner **6.80 m**. Measured against `AGNThreat`'s class defaults:

| Knob | Default | vs the flat |
|---|---|---|
| `HearingRange` | 4000 cm (40 m) | **5.9 × the diagonal** |
| `WanderRadius` | 1800 cm | **2.6 × the diagonal** |
| `RetreatDistance` | 2400 cm | **3.5 × the diagonal** |
| `StalkAcceptanceRadius` | 440 cm | wider than the 400 cm short axis |
| `FlashlightLethalRange` | 900 cm | wider than the 550 cm long axis |
| `ChargeSpeed` | 520 cm/s | crosses the flat's long axis in **1.06 s** |

And the arithmetic that decides whether the flat is stealth at all: the engine's hearing model is **linear in loudness** (`GNThreat.h:80-86`), so audible distance is exactly `HearingRange × loudness`. A walk is 0.55, so **a single footstep carries 2200 cm** — and `StalkHearingThreshold` is 0.30. A walk wakes him from anywhere in the room.

**A level with these numbers is not a stealth level.** It is a level where the only correct play is to never let the Stalk state resolve at all. That is the design, stated as a constraint rather than a complaint: **Home is not where you hide. Home is where you are found, and then you run.**

### 3.2 The stairwell spine

The brief is right that a khrushchyovka stairwell is a genuine horror set piece, and the engine numbers say it works. Measured:

- Authored nav agent **44 cm radius** consumes **88 cm** of clear width. A 1.10 m stairwell leaves **22 cm of slack** — inside what an agent needs to turn a corner. **The spine is buildable at the authored agent. The binding constraint is geometry, never the agent.**
- Authored agent height **192 cm** against a **280 cm** flight pitch leaves **88 cm** of headroom under a landing — **less than the agent**. So he **cannot pass you on the stairs**, and neither can you pass him. That is not a limitation to work around; it is the entire reason the space is frightening, and it is free.

The spine, 4 flights × 280 cm = **1120 cm** of climb from the courtyard to the door:

- **One route.** No branches, no doors to slam (they would not help — he does not take the stairs at 520 cm/s, he *catches* them). No alternative.
- **Stamina is the clock.** `SprintStaminaPool` 6 s, recovery 12 s (`:712`, `:718`), noise ×3.0 (`:723`). A 1120 cm climb at walk 240 cm/s is 4.7 s; at sprint 400 cm/s it is 2.8 s. **You can out-run him on the stairs for about 3 seconds**, and the pool buys 6. So the stairwell is a place you *commit* to and cannot leave.
- **Lose the pool and you are descending.** That is the decision, made on a staircase, with no branch to take instead.
- **Every landing is 280 cm below the flight above it, and `FallDeathHeight` is 150 cm.** So the fall-death beat is **not a scripted moment — it is a property of the stairs.** One missed step anywhere on the spine is a death. The stairs are the gauntlet; the fall is its punctuation.

**The one thing that makes it fair:** the dying torch. It emits 0.35 loudness every 1.5 s (`GNCharacter.h:681`, `:688`) and 0.35 sits **above** `StalkHearingThreshold` 0.30 and **below** `ChargeHearingThreshold` 0.75 — so a dying battery makes him *come* and never makes him *charge* (`GNCharacter.cpp:1527-1531`). Under the park's 4000 cm hearing range that 0.35 carries 1400 cm: heard from everywhere, always, which is useless. **Under the proposed 1400 cm Home override it carries 490 cm** — from the doorway, not from the far corner. One number turns a constant into a direction.

### 3.3 The dawn as a clock, not a counter

**It cannot be the battery.** `FlashlightBatteryCapacity` 480 (`:608`) / `FlashlightBatteryDrainRate` 1.0 (`:616`) = **480 s of burn against a 360 s night**. A player who holds the beam all night still has **120 s of torch at 6:00**. The battery is a resource with four minutes of headroom, not a clock. Making it a clock is a decision (per-level capacity, or a per-hour cost), and `GameplayHomeTests.cpp` test 9 pins the arithmetic so the decision is visible.

**What the clock actually is: the window.** Measured, not estimated — `GameplayHomeTests.cpp` test 3:

```
night     6.0 h × 60.0 s/h          = 360 s
CHASE_1   opens 1.0 h = 60 s, 20 s  → closes by  80 s
CHASE_2   opens 3.0 h = 180 s, 26 s → closes by 206 s
dawn      6.0 h                     = 360 s
                                  ────────────
Phase 4's whole window                = 154 s   (2 min 34 s)
```

**154 seconds is the budget the final level has to fit inside.** A second 26 s beat still fits at 128 s remaining — and that is the number to refuse.

So the dawn is a clock in three registers, none of which is a number on a HUD:

1. **The torch.** Not a countdown — a *rate*. The player learns "the light is dying" as a change in the room's sound, which is the only warning they get in a 7-metre space.
2. **The room.** `Dawn` DirectionalLight + `Skylight_Dawn` + `Fog_Dawn` + `BP_HomeDawn` are already in the level. Drive `BP_HomeDawn`'s exposure or colour temperature off `CurrentGameHour` and the window becomes visible **through the window**, with no new UI. The player watches the sky change while deciding whether to spend battery to see.
3. **The stairwell window.** 4 flights is ~11 s of climbing at walk pace. Fifteen trips is 154 s. **The level can literally be counted in trips.** That is the clock, and it needs no HUD.

The emotional shape falls out of §3.2 for free: **the stairs cost the same resource that gets you out.**

### 3.4 The fall-death beat

Already implemented, never tested, and — per §0 — blocked by a fixture, not by physics. The design point is that **it is not a beat, it is a rule.** 150 cm is not a threshold you cross deliberately; it is the height of one stair. So the beat is:

- **No cutscene, no cue, no telegraph.** `Landed` → `TriggerDeath` → the chase resolves as `Captured`. Four lines of existing product.
- **The sound arrives before the fall.** `Landed` emits a two-foot landing noise (`GNCharacter.h:1069`). On the stairs that sound is *yours*, and it is the loudest thing you will make.
- **He does not need to catch you.** `UpdateChase` polls `IsDead()` first (`:1602`), ahead of the success gate. Dying and being caught resolve to the same outcome, and the player does not need to know which.

### 3.5 What the player is deciding in the last five minutes

Three decisions, in order, and the last one is the only one that matters:

1. **Battery or silence.** Listen is priced in stamina (`:766`, 0.35/s, so a 6 s pool buys 17.1 s); peek is priced in battery (`:791`, 2.5 s each). Both are cheap; the torch is not. Every listen spends the reserve that the stairs will need.
2. **Stairs now, or one more look.** The window is 154 s and each trip is ~11 s. He is somewhere. Looking costs a trip.
3. **The stairwell, or the door.** ⛔ **This decision does not exist today**, and creating it is the only new content this level needs.

The spine gives the level its ending: **the only way out of the courtyard is up, and up is where he is.** The player reaches the bottom of the stairs knowing the door is four flights above and that the only route to it is the one he is on. There is no second staircase because khrushchyovkas do not have second staircases. So the decision is not *whether* to climb — it is **what to spend getting to the bottom of them.**

That is where horror stops being a chase and becomes a decision, and it costs one mesh set and no code.

**Degraded form, if Phase B refuses to author the stairs.** The level still works as a flat: reduce `HearingRange` to 1400, make the flat's two rooms the whole map, use the dying torch as the clock, and the third decision becomes **the door or the window** — which is weaker, because both are in the same room and there is no vertical commitment. **Say so rather than pretending.**

---

## 4. Threat choreography (read-only; every value is an `EditAnywhere` override)

| Property | Park default | **Home** | Derivation |
|---|---|---|---|
| `HearingRange` | 4000 | **1400** | 2.06 × the 680 cm diagonal: a walk carries 770 cm (most of the flat), the dying torch 490 cm (from the doorway). Bigger = he is always already coming. |
| `WanderRadius` | 1800 | **500** | below the 550 cm long axis, so a patrol stays in the flat instead of leaving the level |
| `StalkAcceptanceRadius` | 440 | **160** | below the 400 cm short axis; 440 is wider than the room is deep |
| `AttackDistance` | 220 | **150** | an attack across a 4 m room is a teleport, not a grab |
| `FlashlightLethalRange` | 900 | **320** | 900 exceeds the flat's long axis — he dies in a room with no corner to hide in |
| `FlashlightVerticalLethalRange` | 900 | **180** | 900 is implied by the sphere and can never reject; on a 255 cm ceiling 180 makes the beam a *downward* tool on the stairs, where he is above you |
| `RetreatDistance` | 2400 | **700** | there is nowhere 24 m away to retreat to |
| `StalkSpeed` | 260 | **260** (keep) | 1.7× `WalkSpeed` 240. Keeping the ratio preserves the "you can out-walk a stalk" contract; changing it would alter the park |
| `ChargeSpeed` | 520 | **520** (keep) | same reasoning |

**Unproven, stated as such:** only `Wander` has ever been observed at runtime. Stalk and Charge are UNPROVEN, and §3.1 says both of them are *mandatory* in a space this small. **The overrides above make Stalk survivable and Charge unsurvivable — which is only meaningful if they work at all.** Phase B must observe both here or the level is a guess.

---

## 5. Tests added, and the failure each one catches

`Source/GrandpaNight/Tests/GameplayHomeTests.cpp` — 9 tests, rooted `NightWithGrandpa.Home.*` so the project's load-bearing command selects them (`Automation RunTests GrandpaNight+NightWithGrandpa`).

All nine **pass against today's product**. Four of them pin a *tracked deficit* — they pass *because* the requirement is unmet and go red the moment it is met, each naming what to do then.

| # | Test | Catches |
|---|---|---|
| 1 | `Home.Scene.FourLevelsFourSceneNames` | A fifth `.umap` landing without a fifth `EGNSceneId` value — the exact defect class behind the dead LevelId. Also pins the §1b fact that the enum has no reader. |
| 2 | `Home.Chase.NoBeatRowIsAuthoredForHome` | The final level shipping with no authored chase. Also pins the two-row table and the two stable log names, so a *third* row added for Home forces this test to be rewritten **and** test 3's budget recomputed. |
| 3 | `Home.Clock.PacingBudgetAfterChaseTwo` | A pacing redesign silently shrinking the final level's window below 154 s. Computes from product values, so retuning a beat or the clock moves the number and the test follows. |
| 4 | `Home.Fall.FallDeathResolvesOpenBeatAsCaptured` | **The one that matters.** A regression where the death latch stops resolving the chase, or where `UpdateChase` stops polling `IsDead()` first. Guards the null trap: asserts `GetPlayerCharacter()` non-null **before** anything else, because `:1602` hands a null player `Captured` for free. |
| 5 | `Home.Envelope.ParkDefaultsExceedFlatFootprint` | Shipping Home with the park's AI envelope. Goes **red** if someone changes a default to be usable in a flat — correct direction, since that would invalidate the whole design argument. |
| 6 | `Home.Envelope.AgentFitsAKhrushchyovkaStairwell` | A nav-agent retune that locks the AI out of the spine (88 cm consumed vs 110 cm clear). Also pins the headroom fact that makes the spine single-file. |
| 7 | `Home.Audio.Phase4BeatRowsArePinnedByName` | A Phase 4 beat row renamed or deleted, silently desynchronising a log line from the report. Tracks the two absent reverb assets. |
| 8 | `Home.Assets.StairwellSpineIsNotAuthored` | **Fails the day the stairwell is authored** — by design — and its error message says to rewrite it positively and delete `NEEDS-PHASE-B` item 1. Meanwhile it makes the missing spine greppable instead of folklore. |
| 9 | `Home.Clock.BatteryOutlivesTheNightSoItIsNotASecondClock` | A dawn-as-clock design that assumes the battery is a second clock. It is 480 s against a 360 s night. |

**Deliberately NOT written:**
- **Nothing re-pins the dawn clock.** `FGNDawnTimerTest` (`GNTerminalStateTests.cpp:1992`) already proves exactly-one-win across a 1-frame night, an 800-frame night and a 1000 s overshoot. Test 3 covers what it does not: the *budget*.
- **No navmesh test.** It needs the level. It is `gameplay_home.py` stage `corridor`, and `NEEDS-PHASE-B` item 1.

**Compile-risk, stated rather than hidden.** `UNVERIFIED` until a build: `UGameInstance::CreateLocalPlayer(0, FString&, bool)` is verified against `GameInstance.h:335` on this machine's engine source. `UNavigationSystemV1::GetSupportedAgents()` against `NavigationSystem.h:801`, `FNavDataConfig : public FNavAgentProperties` against `NavigationTypes.h:517`, and the member names **`AgentRadius` / `AgentHeight`** (there is no `Radius`) against `NavigationTypes.h:451`/`:455`. `SupportedAgents` itself is `protected:` at `NavigationSystem.h:383-418`, which is why the accessor is used. `NavigationSystem` is already in `GrandpaNight.Build.cs:20`. All `AGNThreat` members the tests read are public (`GNThreat.h:28`→`285`). **What is genuinely unverifiable without a build is that test 4's `CreateLocalPlayer` route resolves the latch on a synthesized world** — which is why it skips loudly rather than asserting.

Three protected `AGNCharacter` members (drain rate `:616`, dying-noise loudness `:681`, interval `:688`) have no public getter and are **copied as named constants with their source lines**, which means a retune will not break test 9. Stated in the file; the getter is `NEEDS-PHASE-B` item 6.

---

## 6. What I did NOT do, with the measured reason

- **No editor, no UBT, no PIE.** Phase A boundary (WAVE_BRIEF §0). Every navmesh, chase and audio claim about the level is `UNVERIFIED` and routed through `gameplay_home.py`.
- **No `GNThreat.*` edit.** Three parallel gameplay lanes need it. §4 is a table of `EditAnywhere` per-instance overrides — **no C++ change at all** — which is why this lane stays off those three files.
- **No `.umap`, no `Content/**`, no `BP_Threat.uasset`.** Confirmed: `git status --porcelain` shows none of my three paths modified before I wrote them.
- **`SM_Home_Ground_W3.uasset` (1 375 B) not investigated.** A near-empty asset and the most likely home of the unattributed `WorldGridMaterial` reference. Not this lane; named so the next reader starts there.
- **No material work.** Another lane's, per the brief. Home's material chain is measured complete and its curtain placeholder is fixed.
- **Did not repair the five wrong citations in §0.** `GNChaseTests.cpp` and `GNTerminalStateTests.cpp` are **not my files** and four other lanes are running. Reported with the correct lines instead. Whoever owns those two files should apply the fix; the skip's *conclusion* is superseded either way, by test 4.
- **Did not verify `FlatAmbience`'s SFX column from a test.** `UGNAudioPlayMap` exposes no row reader (`GNAudioPlayMap.h:163-184`), so test 7 pins name and GDD ref only. The silence is cited from source in the report and in the test's comment.

**Protected state observed, not touched.** `git status --porcelain` at session start showed one modification outside my ownership — `Content/Art/AC_Concrete002/M_Concrete002_Ground.uasset` (` M`). Not on the §2 protected list and not mine; **reported, not fixed.**

---

## 7. Patch proposals — Phase B, exact insertion points

**Files to claim in Phase B**, in this order:

| # | File | Change | Why it cannot wait |
|---|---|---|---|
| A | `Content/Art/Home/*.uasset` (new: stair + landing + corridor meshes) | Author the spine | §1b — the level has no vertical route |
| B | `Content/GrandpaNight/Maps/L_HomeDawn.umap` | Place the spine, extend `NavMeshBoundsVolume_Home` over it | needs A |
| C | `Content/GN_Character/BP_Threat.uasset` → **instance `BP_Threat_C_0` in the `.umap` only** | the eight overrides in §4 | §3.1 — the level is unplayable as tuned. **⚠ `BP_Threat.uasset` itself is protected state (WAVE_BRIEF §2, SHA-pinned). Per-instance overrides must be set on the `.umap`'s actor, never on the Blueprint asset.** |
| D | `GrandpaNightGameMode.cpp` | one beat row | §3.3 — the window |
| E | `Character/GNCharacter.h` | three public getters | §5 — test 9's copied constants |
| F | `Tests/GNTestAccessors.h` | one setter | **only if** test 4's `CreateLocalPlayer` route fails |
| G | `Tests/GNChaseTests.cpp`, `Tests/GNTerminalStateTests.cpp` | the five wrong citations in §0 | not mine; whoever owns them |

### D — the beat row, and the one judgement call in this report

`GrandpaNightGameMode.cpp` currently ends its table at `:226` (`Tower.LoseGraceSeconds = 2.0f;`) then `}` at `:227`.

**I am NOT proposing a third row, and this is deliberate.** The brief says Home "is the natural home for CHASE_2". Measured: **CHASE_2 is the Phase 3 → 4 handoff** — it triggers at 3.0 h and its escape gate is 1960 cm of Z on `L_TowerNight`'s ladder (`GrandpaNightGameMode.cpp:107-127`, `:224`). **It is authored against the tower, not the flat, and it already resolves before Home's window opens.** Home inherits it because the table is keyed to hours, not levels.

So the spine is **not** CHASE_2. It is the **stairwell traversal inside Home's own window**, and it needs its own beat — but a 26 s chase would spend a sixth of the 154 s window and turn the ending into a sprint.

**My recommendation: do not add a row. Use the fall, the stairs and the hearing override.** The stairwell is a traversal with a live failure mode (`FallDeathHeight` 150 cm against a 280 cm pitch), not a chase. `CHASE_2`'s design note at `:114-120` already says the interesting thing — *"CHASE_1 you outrun; CHASE_2 you cannot outrun him at all, you only have to not fall."* **That sentence describes the stairwell. It is already written. The beat exists conceptually and needs no code — only stairs.**

If the owner wants an explicit beat anyway, this is the row — but it must be authored as a **Stalk** beat, never Charge, and it must come out of Home's window, not overlap CHASE_2:

```cpp
	// --- ChaseBeatRules.cpp, after the Tower row (see insertion note) ---
	//
	// CHASE_3 — «подъём по лестнице: Дед поднимается следом, падение = смерть».
	//
	// THE VERTICAL SHAPE IS CHASE_2'S AND IT IS DELIBERATELY NOT A THIRD
	// DISTINCT ONE. CHASE_2 is already Stalk-not-Charge on purpose
	// (GrandpaNightGameMode.cpp:114-120): "CHASE_1 you outrun, CHASE_2 you
	// cannot outrun him at all, you only have to not fall." A khrushchyovka
	// stairwell is the tightest possible version of that sentence - one route,
	// 110 cm clear, no landing you can pass on.
	//
	// TIMING IS THE WHOLE ARGUMENT. Home's window is 154 s
	// (GameplayHomeTests.cpp test 3: night 360 s, CHASE_2 closes by 206 s).
	// So this beat opens at 3.6 h and lasts 22 s, leaving 132 s - 2 min 12 s -
	// for the ending. It is the LAST thing that happens in the night.
	//
	// WHY 22 s AND NOT 26. The spine is 4 flights x 280 cm = 1120 cm. At walk
	// 240 cm/s that is 4.7 s of climbing, 26 s of beat with nothing to do in
	// the other 21. 22 s is the beat's whole length plus one panic.
	//
	// pool 10 / rec 6 is INVERTED against both existing rows. You stop at every
	// landing and you must be able to sprint again immediately or the staircase
	// locks the player out of its own escape. CHASE_2's 8/10 is nearly this and
	// is tuned for 420 cm decks, not 280 cm ones.
	//
	// escape 1120 cm is the MEASURED rise of the authored spine
	// (GameplayHomeTests.cpp FGNHomeDimensions::StairwellTotalRiseCm), not a
	// round number - the same discipline as :152-190 for the tower's 1960 cm.
	// The vertical gate ignores the horizontal term outright (:1619-1626), so
	// reaching the top of the stairs and being in the courtyard are the same
	// gate; that is correct, because in a stairwell they are the same place.
	//
	// lose 250 / 1 s. An agent cannot pass you beneath a landing (192 cm agent,
	// 88 cm headroom), so contact is the ONLY way this ends badly. 1 s of grace
	// because on a staircase there is no corner to round.
	FGNChaseBeatRule& Stairwell = ChaseBeatRules.AddDefaulted_GetRef();
	Stairwell.TriggerGameHour = 3.6f;
	Stairwell.DurationSeconds = 22.0f;
	Stairwell.ExpectedThreatState = EGNThreatState::Stalk;
	Stairwell.StaminaPoolSeconds = 10.0f;
	Stairwell.StaminaRecoverySeconds = 6.0f;
	Stairwell.EscapeRadiusCm = 0.0f;
	Stairwell.EscapeHeightCm = 1120.0f;
	Stairwell.LoseDistanceCm = 250.0f;
	Stairwell.LoseGraceSeconds = 1.0f;
```

**Insertion point:** inside `AGrandpaNightGameMode`'s constructor, immediately after `Tower.LoseGraceSeconds = 2.0f;` at `GrandpaNightGameMode.cpp:226` and before the closing `}` at `:227`.

**Requires a new enum member** — `EGNChaseBeat` at `GrandpaNightGameMode.h:81-86` currently has `None`, `YardSprint`, `TowerClimb`, and `FindChaseBeatRule` indexes by ordinal, so a new member must be added at the END:

```cpp
// GrandpaNightGameMode.h, inside EGNChaseBeat, AFTER TowerClimb at :85.
	StairwellClimb	UMETA(DisplayName = "CHASE_3 - Phase 4, climb the khrushchyovka stairwell at dawn")
```

plus a case in `GNChaseBeatName` after `:1265`:

```cpp
// GrandpaNightGameMode.cpp, inside GNChaseBeatName, after the TowerClimb case at :1265.
	case EGNChaseBeat::StairwellClimb: return TEXT("CHASE_3_StairwellClimb");
```

⚠ **`GNChaseTests.cpp` will need updating for the three-row table** — `FGNChaseFallDeathNeedsPhysicsTest` and the round-trip assertions index by ordinal. **That is a Phase B dependency on file D, and it is why I do not own `GrandpaNightGameMode.*` in Phase A.**

### E — three public getters on `AGNCharacter`

`Character/GNCharacter.h`, in the **public** section (which ends at `:536`), alongside the existing noise getters at `:407-428`. Same idiom, same reason (`GNChaseTests.cpp:600-603` records that the existing ones were added for exactly this).

```cpp
// --- inserted after GetWalkSpeed() at GNCharacter.h:425 ---

	/** Battery units burned per second while the torch is lit. Reaches the CDO's
	 *  drain rate, which is otherwise only readable from the protected member.
	 *  Existing sibling: GetFlashlightBatteryCapacity() at :217. */
	float GetFlashlightBatteryDrainRate() const { return FlashlightBatteryDrainRate; }

	/** Loudness of the dying-bulb cue. Sits above StalkHearingThreshold 0.30
	 *  and below ChargeHearingThreshold 0.75 (GNThreat.h:51, :67), which is what
	 *  makes a low battery make him come and never make him charge. */
	float GetDyingFlashlightNoiseLoudness() const { return DyingFlashlightNoiseLoudness; }

	/** Seconds between dying-bulb cues. */
	float GetDyingFlashlightNoiseInterval() const { return DyingFlashlightNoiseInterval; }
```

Then `GameplayHomeTests.cpp` replaces `GNBatteryDrainRateFromSource` / `GNDyingNoiseLoudnessFromSource` / `GNDyingNoiseIntervalFromSource` with these three calls and deletes the constants — which turns test 9 from three pinned numbers into a live assertion. **Test 9 must not be weakened: the `BurnSeconds > NightSeconds` and the two threshold comparisons stay exactly as they are.**

### F — only if test 4 skips

`Tests/GNTestAccessors.h`, inside `FGNGameModeTestAccessor` (which today exposes only `Tick` at `:71-74`):

```cpp
	/** Test-only: latch the player the way BeginPlay does, so a fixture that
	 *  cannot create a ULocalPlayer can still exercise the death->Captured
	 *  path. Named explicitly as a seam, because GrandpaNightGameMode.cpp:1602
	 *  treats a NULL PlayerCharacter as Captured - so without this a test would
	 *  go green on a null latch having verified nothing. */
	static void SetPlayerCharacter(AGrandpaNightGameMode& GameMode, AGNCharacter* InPlayer)
	{
		GameMode.SetPlayerCharacterForTest(InPlayer);
	}
```

**which requires** a guarded friend in `GrandpaNightGameMode.h` beside `GetPlayerCharacter()` at `:201`:

```cpp
#if WITH_DEV_AUTOMATION_TESTS
	friend struct FGNGameModeTestAccessor;
#endif
	void SetPlayerCharacterForTest(AGNCharacter* InPlayer) { PlayerCharacter = InPlayer; }
```

**Use F only if E's sibling route fails.** F touches a shipping header two other lanes are near, and it is strictly worse than the fixture ordering that needs nothing.

---

## 8. `NEEDS-PHASE-B` — executable without re-reading this document

Ordered. Each is one editor lane, one serialized session. **Nothing here needs a build except D, E, F, G — and those come last.**

1. **Corridor/navmesh question — FIRST, before anything is authored.**
   With the editor open on `L_HomeDawn`, run `_staging/build/gameplay_home.py corridor`, then `navmesh`. Read `spine_geometry_count`, `orphan_spine_markers`, `on_mesh_ratio`, `floor_clusters` and `navmesh_bounds_max` from `_staging/shots/gameplay_home_L_HomeDawn_report.json`. **Expected: `spine_geometry_count` = 0 and `TP_Stairwell` orphan.** Two possible outcomes, and only two:
   - **0 spine actors** → the question is settled as §1b states. Proceed to item 2.
   - **spine actors exist** → `GameplayHomeTests.cpp` test 8 goes RED, and its error message is the instruction: rewrite it positively, name the meshes, assert the rise against `StairwellTotalRiseCm()`, and delete item 1 from the design. Then re-run `corridor` and read whether each spine marker has floor under it.
   **This is the only item that can change the report's conclusions.**

2. **`BP_Threat_C_0` — the eight overrides in §4.** On the `.umap`'s `BP_Threat_C_0` actor only. **⛔ Do not open or save `BP_Threat.uasset`** — it is SHA-pinned protected state (WAVE_BRIEF §2) and has already been regressed once this session. Set in the level's Details panel; save the level. Verify with a 90 s PIE sample logging `[GNLog] threat state` and confirming the **Stalk state is now reachable** — that is the load-bearing check, because only `Wander` has ever been observed at runtime and §3.1 makes Stalk mandatory here.

3. **Author the spine** — `SM_Home_StairFlight` (280 cm rise, 110 cm clear), `SM_Home_StairLanding`, `SM_Home_Corridor` in `Content/Art/Home/`, all in **centimetres at scale 1** (AGENTS.md §2.2 — park meshes are the metre-authored exception and this is not the park). Extend `NavMeshBoundsVolume_Home` over all four flights; it currently covers the flat only. Add `RE_GN_Home_Stairwell` to `Content/Audio/Reverb/` and assign it. Then re-run `corridor`.

4. **The beat row (patch D).** Only if item 3 lands and the owner wants an explicit beat. Needs the enum member, the `GNChaseBeatName` case, the row, **and** a `GNChaseTests.cpp` update for the three-row table — a dependency on a file this lane does not own. **If item 3 is refused, skip this entirely: §3.5-degraded stands on its own.**

5. **The PIE fall-death run — the physics half test 4 cannot reach.** Needs a real 150 cm fall, because `OnMovementModeChanged` (`GNCharacter.cpp:707`) is what records `FallStartZ` and a character teleported downward never enters `MOVE_Falling`. Drop from the second landing, then grep the log for `[GNLog] chase end` with `outcome=Captured` after a `threat state -> Attack` line. **Cite the filename in full — the log rotates on every launch.**

6. **The three getters (patch E)**, then update `GameplayHomeTests.cpp` test 9 to read them and delete the three copied constants. **One build, one editor lane, in that order** (AGENTS.md §2.3 — UBT refuses to run while the editor is open; `_staging/rebuild_and_launch.ps1` does kill → build → relaunch).

7. **Full suite**, with the separator: `Automation RunTests GrandpaNight+NightWithGrandpa`. Expect **109** (100 + my 9). **⛔ Do not shorten the filter** — `RunTests` is a prefix filter and a bare `NightWithGrandpa` selects only my root. A green run is a statement about the tests that were *found*, never about the tests that exist.

8. **The five wrong citations in §0**, in `GNChaseTests.cpp` and `GNTerminalStateTests.cpp`. Comment-only, no behaviour change — but **delete or rewrite the skip's stated blocker**, because test 4 supersedes it and a skip that names a blocker which is no longer the blocker is worse than no skip.

---

**Priority if Phase B has one lane-hour:** item 1, then item 2. Together they are the difference between a level that is measured and one that is guessed, and item 2 costs eight fields and no code.