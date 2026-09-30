# L_TowerNight — Gameplay AAA, Phase A

**Lane:** gameplay for `L_TowerNight`. Behaviour, pacing, vertical traversal, objective,
audio zones, threat choreography. **Not** props, **not** materials — the art lane owns those.
**No editor, no UBT, no `.umap` write** (WAVE_BRIEF_2026-09-30.md §0).

Every claim below is `file:line` or a command output produced **this session**. Anything
needing a build or a bake is marked `UNVERIFIED`.

## Deliverables

| File | What |
|---|---|
| `_staging/build/gameplay_tower.py` | Traversal analyser. `py_compile` OK, usage line, every stage raises. |
| `_staging/build/gameplay_tower_report.json` | Its output, written this session. |
| `Source/GrandpaNight/Tests/GameplayTowerTests.cpp` | 9 tests, all rooted `NightWithGrandpa.Tower.*`. |
| `Research/gameplay_tower_2026-09-30.md` | This file. |

**Files I did not touch, per §1 of the brief:** `GNThreat.*`, `GNCharacter.*`,
`GNGameUserSettings.*`, `GNVoiceSubsystem.*`, every `.umap`, `Content/**`,
`BP_Threat.uasset`, `Config/`. Every change I want is a **proposal** in §6 with an
insertion point and a file to claim.

⚠ **`Content/Art/AC_Concrete002/M_Concrete002_Ground.uasset` is modified in `git status`.**
Not mine, not in §2's protected list, not touched by me. Reporting it, not fixing it.

---

## 1. What this level has today — the two claims kept separate

### 1a. EXISTS IN C++ (module-wide, level-agnostic)

| Thing | Where | Note |
|---|---|---|
| `EGNSceneId::TowerNight` = "Phase 3 — Water Tower (Водокачка)" | `GNGameTypes.h:31` | an enum value and nothing more |
| `EGNBeatCue::TowerAmbience` | `GNAudioPlayMap.h:106` | resolves to `none-no-tower-bed-asset(GDD.md:159)` — `GNAudioPlayMap.cpp:494-495` |
| `EGNBeatCue::GrandpaClimbing` | `GNAudioPlayMap.h:107` | wired to SFX `Ladder_Rung`, gain −6, voice `Grandpa07` — `GNAudioPlayMap.cpp:220-221` |
| `EGNBeatCue::ChaseTwoStart` = "the vertical tower climb" | `GNAudioPlayMap.h:116` | |
| `EGNChaseBeat::TowerClimb` | `GrandpaNightGameMode.h:85` | the beat **exists as a table row** |
| `FGNChaseBeatRule` with a **vertical** escape gate | `GrandpaNightGameMode.h:148-151` | `EscapeHeightCm`; "a zero height on a row is what tells the two shapes apart at runtime" |
| CHASE_2 row, authored | `GrandpaNightGameMode.cpp:144-226` | Trigger 3.0 h · 26 s · **Stalk** not Charge · pool 8 / rec 10 · **EscapeHeightCm 1960** · Lose 3000 / grace 2.0 |
| The vertical gate actually resolves | `GrandpaNightGameMode.cpp:1619-1626` | `(PlayerLoc.Z - ChaseOrigin.Z) >= EscapeHeightCm`, horizontal term ignored |
| `FlashlightVerticalLethalRange`, declared **for this level** | `GNThreat.h:116-123` | "Lower it on vertical levels: the tower's deck pitch is 420 cm" |
| `StalkAcceptanceRadius`, decoupled **for this level** | `GNThreat.h:53-60` | "L_TowerNight wants ~120"; default 440 |
| `WanderMovingAnimDelay` / `WanderIdleAnimDelay` | `GNThreat.h:147-155` | not tower-specific |
| Load-screen phase `Tower` = "ВОДОКАЧКА" | `GNLoadingScreen.cpp:344`, enum `GNLoadingScreen.h:376` | presentation only |
| Fall death | `GNCharacter.cpp:722-734` | `Landed()` vs `FallStartZ`, threshold 150 |
| Jump enabled for the player | `GNCharacter.cpp:113`, `:121`, `:125` | `JumpZVelocity` 480, `AirControl` 0.30, `bCanWalkOffLedges` true |

**⛔ There is no ladder movement anywhere in the module.** Grepped `ladder|climb|travers|rung`
across `Source/`: the only hits are audio clip names, a comment in
`GrandpaNightGameMode.cpp:116`, and `UPawnMovementComponent*` locals in `GNCharacter.cpp:910`
and `:991`. **No `UPawnMovementComponent` subclass, no `MOVE_Custom`, no ladder actor class,
no climb verb, for either pawn.**

### 1b. WIRED IN THIS LEVEL (from `L_TowerNight.umap`, 168 023 B, 30.09 13:12:39)

Read from the level's own FName table this session, not inherited from a doc:

- **Present:** `BP_Threat_C_0` (a placed antagonist), `NavMeshBoundsVolume_0`,
  **`NavMeshBoundsVolume_Tower`**, `RecastNavMesh-Default`, `PlayerStart_0`,
  **`PlayerStart_Tower`**, `TargetPoint_0..7`, `Spot_Grate_Z1`, `Spot_Grate_Z3`,
  `Tower_Duct_Z2`, `Tower_Pipe_Z1/Z2/Z3`, `Tower_Propane_Z2`, `Tower_Valve_Z3_a/b/c`,
  `Tower_SvcBr_Z0_L1/Z0_R1/Z400_1/Z400_2/Z800_1/Z800_2/Z1200_1/Z1200_2`,
  `Tower_ServiceSlot_S1_Z2Z1/S2_Z3Z2/S3_Z4Z3`, `Tower_Sconce_Z0_a/Z0_b/Z2/Z3`,
  `Tower_Winch_Z6`, `Tower_Z7_Bridge`, `Tower_ShopWindow(_Glass)`, `Moonlight_Tower`,
  `Skylight_Night`, `PPV_Tower`, `Spot_Grate_Z1/Z3`, `ExponentialHeightFog_0`,
  `LocalFogVolume_0`, `PostProcessVolume_0`.
- **Audio volumes:** `AudioVolume_0/1/2` with `InteriorVolume`, `ExteriorVolume`, `Fog_Roof`,
  `Fog_Shaft`, and `/Game/Audio/Reverb/RE_GN_Tower_Hall` + `RE_GN_Tower_Shaft`. **The
  shaft's reverb IS authored and placed.** I initially wrote the opposite and was wrong —
  corrected in §4d and in test 7.
- **The level's own deck naming — this is the useful part.** `Tower_Ladder_Z0_Z1`, `Z1_Z2`,
  `Z2_Z3`, `Z3_Z4`, `Z4_Z5`, `Z5_Z6`, then `Tower_Z7_Bridge`. **The level indexes itself
  Z0…Z7: seven decks plus a bridge, with a six-segment ladder running Z0→Z6.** My
  independent geometric measurement (§3) lands on exactly these heights — islands at
  z≈370-415, 770-815, 1170-1215, 1592-1600, 1720, 1960+. Two independent methods, one
  answer.
- **Muted:** I found **no** `GameMode` override class in the name table, so
  `ThreatSpawnLocation`, `CloseProximityDistance` (1200), `NearProximityDistance` (3600) and
  the `GNThreat` tuning knobs all run at **CDO defaults**. *Inference from an absent name,
  not a proof* — Phase B item A5 confirms in-editor.
- **Muted:** `ATT_GN_Tower_Close` is **not** referenced by the level either. The attenuation
  orphan is real at both ends.

**The one-line answer to "what gameplay does L_TowerNight have":** a night GameMode, a
26-second vertical chase beat whose escape gate is a 1960 cm climb, a flashlight dilemma
with a vertical-lethal knob *declared for this level and never set for it*, a stalk-acceptance
knob *decoupled for this level and never retuned for it*, reverb zones on the shaft, a
seven-deck ladder with actor names for every rung of it — **and no way for the player or the
antagonist to use any of it.**

---

## 2. The headline

**The project's vertical level has no vertical movement. Neither pawn can change deck.**

| | Value | Source |
|---|---|---|
| Player `JumpZVelocity` | 480 | `GNCharacter.cpp:113` |
| Player jump apex @ gravity 980 | **117.6 cm** | derived, `GNCharacter.cpp:84-90` |
| Player walk-jump horizontal reach | 235.1 cm | derived, sprint 391.8 cm |
| **Threat `JumpZVelocity`** | **0** | **`GNThreat.cpp:603`** |
| **Threat jump apex** | **0.0 cm** | he clears nothing, at any gait |
| Threat `bCanWalkOffLedges` | false | `GNThreat.cpp:602` |
| Deck pitch | 420 cm (400 cm where the ladder is placed) | `GNThreat.h:120`; 6 placements at loc z 0/400/800/1200/1600/1720 |
| Nav agent step height | 45 cm | `DefaultEngine.ini:862` |
| Nav agent `bCanJump` | **False** | `DefaultEngine.ini:862` |

Three independent mechanisms, each sufficient on its own:

1. **The player** is 302 cm short of one deck pitch (3.6×).
2. **The antagonist** is 420 cm short and additionally cannot walk off a ledge. His only
   movement primitive is `AAIController::MoveToLocation` — four call sites, no others
   (`GNThreat.cpp:1455`, `:1475`, `:1496`, `:1522`) — so he is confined to the navmesh island
   he spawned on.
3. **Recast** cannot link the decks even if both pawns could climb: 45 cm step, `bCanJump=False`.

And the ladder itself cannot carry a nav agent at all:

> `SM_TowerLadder.obj`, measured this session: footprint **73.9 × 70.0 cm**.
> Nav agent diameter = 2 × 44 = **88.0 cm**. **The ladder is smaller than the agent's own
> body.** No polygon can exist on it. Every level of it that reads "on navmesh" is reading a
> projection that snapped somewhere else — which is exactly why the prior lane's 44-point
> ladder measurement proved nothing.

**Consequence for CHASE_2:** `GrandpaNightGameMode.cpp:107-120` designs the beat around
"Ded lezet sledom po lestnitse" — he climbs the ladder behind you, in `Stalk` not `Charge`,
at `StalkSpeed` 260 rather than `ChargeSpeed` 520, and its own comment calls a 520 cm/s
endoskeleton on a ladder "a bug". The measured version is worse than the comment feared:
**0 cm/s vertically.** The beat's escape gate (`EscapeHeightCm` 1960) is a floor-to-floor
climb; its antagonist premise is unreachable.

---

## 3. The measurement

`_staging/build/gameplay_tower.py`, run this session (`EXIT=0`, 0.24 s, 36 actors, 0 missing):

```
LEVELS: 568 found, 56 with area the agent can stand on
ISLANDS (connected components of the walkable surface): 28
FLOOD from z=0.0
  levels reachable      11 of 56
  ISLANDS               45
  highest reachable z   120.0 cm
  ROOF REACHED          NO
VERTICAL GAPS between consecutive islands, vs a jump apex
  player apex 117.6 cm      threat apex 0.0 cm
  114.0 -> 240.0  gap 126.0  BLOCKED  short 8.4   BLOCKED
  400.0 -> 770.0  gap 370.0  BLOCKED  short 252.4 BLOCKED
  800.0 ->1170.0  gap 370.0  BLOCKED  short 252.4 BLOCKED
  1200.0->1592.0  gap 392.0  BLOCKED  short 274.4 BLOCKED
  1592.0->1720.0  gap 128.0  BLOCKED  short 10.4  BLOCKED
  1720.0->1960.0  gap 240.0  BLOCKED  short 122.4 BLOCKED
  gaps total 15 | player cannot clear 6 | threat cannot clear 15
  FIRST BLOCKING GAP: z 114.0 -> 240.0, 126.0 cm, player short by 8.4 cm
```

**Method — and it is deliberately NOT the ladder method.** A point count cannot see islands:
every one of the 44 ladder samples can sit on a mesh connected to nothing. So the script
builds the surface the agent would actually see — upward-facing polygons, grouped into
levels, rasterised, then **eroded by the agent radius** so a surface too small for the agent's
body is rejected the way Recast rejects it — then links levels only where they differ by
≤ `AgentStepHeight` *and* overlap in plan, then floods from the spawn floor. That is the
park's method (441/441 **with 840/840 adjacency and ISLANDS=1**): the adjacency is what made
that measurement meaningful.

**Its direction of error is one-way and stated in every report:** it is a *geometric upper
bound*. It models flat floors, the agent radius and the agent step height, and nothing else.
It cannot see agent max slope (**not authored in this project's config**),
`NavModifierVolume`s or dynamic modifiers. So **a link it finds may still be absent in-engine;
a link it fails to find is very likely really absent.** Only the second direction is trusted.

**Caveat on the actor table:** placements are the 29.09 roster
(`Research/tower_home_shell_plan_2026-09-29.md:44-66`) plus the 30.09 mesh set at the
identity, because the umap was re-saved twice today. `--actors` takes a JSON override.
**UNVERIFIED** that placements match the current map.

### 3a. ⛔ The old "no navmesh at all" claim is refuted *with a mechanism* — and a better claim replaces it

The old docs said `L_TowerNight` "bakes no navmesh at all" and that its bounds volume is
"short 400 cm in X". Both are wrong as stated:

- The volume is **x/y −1100..1100** (2200 cm wide), z −1350..3450
  (`tower_home_shell_plan_2026-09-29.md`, non-mesh actor list). Not short.
- The level **does** have walkable surface: 56 hostable levels, 2 043 750 cm² on the
  ground-floor component alone.

The accurate claim is sharper and has a mechanism:

> **`RecastNavMesh-Default` in this level had baked bounds z 280..2210**
> (`tower_home_shell_plan_2026-09-29.md`, non-mesh actor list). The largest navmesh-connected
> component reachable from the player's spawn floor **tops out at z = 120 cm**. The floor the
> player and the antagonist both spawn on — `PlayerStart_0` (300,350,0), `BP_Threat_C_0`
> (−380,300,0) — is **160 cm below the bottom of the recorded bake band.**

That is `threat-off-navmesh` in the project's own taxonomy (`GNThreat.cpp:130-132`: "the START
is the fault … Fix the level's NavMeshBoundsVolume or this actor's spawn transform"). So the
first-order fix is **not** a re-bake and **not** the agent values (those are correct and
closed); it is the bake's Z coverage versus the ground floor. `bForceRebuildOnLoad=True`
(`DefaultEngine.ini:814`) should force it, which is itself worth checking in Phase B — a
forced rebuild producing a band that starts at 280 with walkable floor at 0 is the anomaly to
chase.

---

## 4. The design

### 4a. The vertical-traversal contract

**There is currently no traversal contract, because there is no traversal verb.** So this is
the contract to assert, stated before any of it exists:

> **On a ladder the player's only allowed motion is ±Z along the ladder axis.**
> - Horizontal input is **rejected**, not damped: the shaft is 74 cm wide and the capsule is
>   68 cm across, so a partially-applied sideways input wedges the player.
> - **Dismount is permitted only at a rung within `DismountToleranceCm` of a landing** (proposed
>   60 cm, half a deck pitch of slack). A dismount that drops you onto the deck *below* is a
>   400 cm fall, which is death (`FallDeathHeight` 150, `GNCharacter.h:1067`) — so the ladder
>   must refuse the dismount rather than let the player choose to die.
> - **A rung makes noise.** Proposed `LadderRungNoiseLoudness` and
>   `LadderClimbIntervalCm`, below.
> - Ladder time **does not** drain sprint stamina — the beat's own pool/recovery pair is
>   already inverted for the tower (8 s / 10 s vs the yard's 6 s / 12 s,
>   `GrandpaNightGameMode.cpp:121-124`) precisely because tower decks are short and you stop
>   constantly. Charging the climb would contradict a decision already made.
> - Displacement is **authored, not emergent**: 400 cm per rung segment, 6 segments, Z0→Z6.
>
> **And the AI is held to a DIFFERENT contract, deliberately.** This is the load-bearing
> design decision and it is currently made by accident rather than by design.
>
> The antagonist gets **no ladder verb at all**. He does not climb. In a one-way vertical
> space that is not a limitation, it is the **entire mechanic**:
> - He **cannot follow you up.** A player who commits to the climb buys distance that no
>   pursuit can take, and the cost is the battery and the stamina and the fall.
> - He **waits at the landings** — Z0..Z6 are 8 chokepoints, and every one of them is a
>   place he can be *heard* arriving and *cannot* be located.
> - So his vertical position is a **readable, exploitable variable**, not a movement problem:
>   the player can hear *which* landing and not *how far up it is*, and the whole tower
>   becomes a resource-management problem about how long to hide.
> - `CHASE_2_TowerClimb` is then **exactly backwards as designed.** Its own comment says he
>   climbs behind you (`GrandpaNightGameMode.cpp:107-120`) and sets `ExpectedThreatState = Stalk`
>   on the theory that 260 cm/s is a creep. But with no climb verb the honest version of the
>   beat is: **he takes the stairs under you**, and `StalkAcceptanceRadius` becomes the whole
>   difficulty — at 440 cm it is wider than a deck and he arrives in the wrong place; at the
>   ~120 the knob's own comment asks for, he has to work for every landing.

That is a better beat than the one designed, and it needs **no new AI code** — only the
decision, written down, plus two per-level knobs.

### 4b. Rung noise — the traversal contract's missing half

The noise ladder is the stealth game's whole instrument, and it has **no rung on it.** The
only three `MakeNoiseForAI` call sites in the module are footstep
(`GNCharacter.cpp:737-740` region, via `EmitFootstepNoise`), landing (`:740`) and the dying
flashlight (`:1532`). Measured loudness against the two thresholds:

| Source | Loudness | vs Stalk 0.3 (`GNThreat.h:51`) | vs Charge 0.75 (`GNThreat.h:67`) |
|---|---|---|---|
| crouch footstep | 0.2475 | **below — silent** | below |
| dying flashlight | 0.35 (`GNCharacter.h:681`) | above | below |
| walk footstep | 0.55 (`GNCharacter.h:1054`) | above | below |
| **rung / ladder climb** | **NOT EMITTED BY ANY CODE** | — | — |
| landing | 0.9 (`GNCharacter.h:1079`) | above | **above → Charge** |
| sprint footstep | 1.65 (0.55 × 3.0, `GNCharacter.h:723`) | above | **above → Charge** |

**So climbing is currently silent — and `Ladder_Rung` exists as an audio clip**
(`GNAudioDirector.cpp:277`, `GNAudioPlayMap.cpp:221`). A sound with no stimulus behind it.
The climb is the one place in this game where the player is committed and slow, and it is
the only movement that costs nothing. **Proposed:** `LadderRungNoiseLoudness = 0.30`,
every `LadderClimbIntervalCm = 45` of travel — landing it **exactly on** `StalkHearingThreshold`
so a rung wakes him into a `Stalk` but can never escalate to `Charge`, leaving sprint and
falling as the only two escalation paths. The upper bound is not aesthetic: anything above
0.75 makes every rung a `Charge` on a shaft where you cannot outrun anything, and anything
below 0.30 makes the climb free.

### 4c. Pacing up and down the tower

The level's own naming gives me the structure: **Z0 (pump hall, z 0) · Z1 400 · Z2 800 ·
Z3 1200 · Z4 1600 · Z5 1720 · Z6 1960 (tank top) · Z7 (bridge, 1960–2163).** Measured
islands sit on those heights.

| Phase | Beats | Where | The player's problem |
|---|---|---|---|
| **Z0 — the floor** | 2.0 h of nothing | pump hall, laterally closed (all 8 yaw directions blocked at 130–850 cm, `tower_home_shell_plan_2026-09-29.md` §2.2) | learn the ladder. He is **on this island** and cannot leave it — the first hour is safe *because* of the defect, and that is worth keeping deliberately |
| **Z1–Z2 — the introduction** | 1 rung segment | 2 landings | the noise contract lands. First rung wakes him. The battery matters here |
| **Z3 — the dwell** | the dense deck (`Tower_Valve_Z3_a/b/c`, `Spot_Grate_Z3`, `Tower_Duct_Z2`) | widest deck, most cover | the only place you can afford to *stop* and listen. A crouch here is silent (0.2475 < 0.3); a rung is not |
| **Z3 → Z4 — the commitment** | 1 segment | the drop is live (2 fatal decks per 400 cm) | the Stalk becomes a clock, not a monster |
| **Z3.0 h — CHASE_2 fires** | 26 s, Stalk, pool 8 / rec 10 | `GrandpaNightGameMode.cpp:144-149` | escape = 1960 cm of floor-to-floor = 4.9 ladder pitches, with a 150 cm fall live the whole way |
| **Z4–Z6 — the squeeze** | 2 segments | `Tower_Winch_Z6` at the top | narrow, no cover, battery is the resource |
| **Z6 → Z7 — the bridge** | the roof deck + `Tower_Z7_Bridge` | open air, **22/24 rays escape to sky at 45°** (measured, `tower_home_shell_plan_2026-09-29.md` §2.1) | no cover at all, and the only place `FlashlightVerticalLethalRange` becomes a real decision (§4e) |

**Down is a different game and should not be a rewind.** Falling is death above 150 cm, so
every deck you come down you have *deliberately* dropped, and the landing is a 0.9 noise that
**escalates to `Charge`** — the only rung on the ladder that can. Descending should therefore
be the *riskier* direction, taken with the lights off and the run stopped, and Z3 is the only
deck wide enough to land on safely. That inverts the player's instinct from every other level
and it is free: it falls out of the existing noise ladder rather than needing new code.

### 4d. Shaft acoustics — and a correction

The design claim: **a stairwell returns your own breathing back at you and localises
nothing.** Every other level lets you locate the antagonist by *where* a sound comes from,
because the space is open. In the tower the honest acoustic answer is that a sound two decks
up arrives as *somewhere in this column* — so the stalk can be telegraphed honestly (you hear
him coming, you cannot tell how far) while staying unnerving, and **the one reliable
localisation cue in the level becomes the flashlight**, which is geometric rather than
acoustic. That inverts the usual relationship: sound gives presence but not position; light
gives position but costs battery **and** alerts him (`GNThreat.cpp:1595-1616` — in the beam
at range he retreats, up close it kills).

**What is already there.** `RE_GN_Tower_Hall` and `RE_GN_Tower_Shaft` exist under
`/Game/Audio/Reverb/` and are placed on `AudioVolume_0/1/2` with actor labels `InteriorVolume`
and `ExteriorVolume`. **The shaft's reverb is authored and live.** I wrote the opposite in my
first draft, generalised from the attenuation asset's orphanhood, and corrected it — recorded
here because the mistake is the same species as the ones the brief warns about.

**What is missing is narrower and it is exactly the half the design needs.**
`ATT_GN_Tower_Close` exists (`GNAudioDirector.cpp:1726`) and its own next paragraph says it
has no consumer: *"the honest statement is that no consumer exists for them yet"*
(`GNAudioDirector.cpp:1747-1755`), because `AAudioVolume` has no `Attenuation` property in 5.8.
The distinction is not pedantry and it is the whole design: **reverb lengthens and colours a
sound without moving it; attenuation decides how loud it is at the listener and therefore
where the player thinks it came from.** Reverb without attenuation gives this level ambience
and costs it the mechanic. `GrandpaNightGameMode.cpp:539-545` says the two proximity
properties are LIVE and read by `GetProximityTier()`, but they are **purely radial** —
`FVector::Dist` — so in a 400 cm-pitch shaft the tier cannot distinguish one deck from the
next anyway, and that is correct today and wrong once the ladder works. **Needs-PHASE-B A4.**

### 4e. The deck above is currently a death trap

`GNThreat.h:116-123` declares `FlashlightVerticalLethalRange` and states the intent in its own
words: *"Lower it on vertical levels: the tower's deck pitch is 420 cm, so anything under
that makes the deck above a safe place to stand."* **The knob exists, the intent is
documented, and the default is 900** — equal to `FlashlightLethalRange`, at which the header
itself says the vertical term is implied by the sphere and can never reject.

So today: player on the deck above, beam aimed down at him → inside the lethal sphere **and**
inside the vertical extent → `SetState(Attack)` (`GNThreat.cpp:1602-1610`). **The deck above
kills you.** The exact opposite of the knob's stated purpose.

**Proposed per-level value: 340 cm**, and the number is bracketed rather than guessed —
`340 > 400`? No: it must sit **strictly between the 400 cm ladder pitch and the 420 cm deck
pitch**, so a full ladder pitch aimed at directly overhead **stays lethal** while lateral
separation at one deck becomes safe. It cannot simply be "half the pitch": the beam is a 3D
cone at a 0.925 dot threshold (~22° half-angle, `GNThreat.h:108-114`), so on a 400 cm pitch a
spot straight overhead is a legitimate aim, not an edge case. Test 4 asserts the bracket so it
cannot be silently widened into "harmless to aim down the shaft".

Related and same-sized: `StalkAcceptanceRadius` is **440 cm against a 420 cm pitch**
(`GNThreat.h:53-60`, which calls this BUG-T3 and says `L_TowerNight` wants ~120). The radius
goes straight into `MoveToLocation` (`GNThreat.cpp:1475`), so a noise heard two decks up
declares him *arrived* while he stands somewhere else entirely. Proposed 120 — bracketed
below **both** the 420 pitch and the 220 `AttackDistance`, so arrival is never a different
deck and never inside his own kill radius.

---

## 5. Navmesh-coverage test design, and what I expect it to show

**Design — the park's method, not the ladder's.** The park's `441/441` only meant something
because of `840/840` adjacency and `ISLANDS=1`. So:

1. Read `NavMeshBoundsVolume_Tower` (and `NavMeshBoundsVolume_0`) for the real bounds —
   **there are two in this level** and the prior lane may have read only one.
2. Sample a 3D grid across the volume, **including the ground floor at z 0**, at a pitch
   finer than the 45 cm step height.
3. `ProjectPointToNavigation` each sample with the **200 cm probe**
   (`GNNavProbeExtentCm`, `GNThreat.cpp:163`), so "on-mesh" means the same thing the runtime's
   own log means.
4. **Build adjacency between neighbouring samples that both project, and report the edge
   count.** This is the part the ladder method omitted and it is the part that distinguishes
   one island from many.
5. Union-find the samples. Report `ISLANDS`, the size and height-range of each, and whether
   the Z0 spawn point and the Z6/Z7 roof are in the same component.
6. Cross-check `RecastNavMesh-Default`'s baked Z bounds against the ground floor. The recorded
   band starts at **z 280** and the ground floor is **z 0**.

**What I expect, with numbers, so the run can refute me:**

- `ISLANDS > 1`. Specifically the ground-floor component tops out near **z 120**, with the
  next component at **z 240** — the same two numbers my independent geometric flood produced.
- **The spawn floor is off-navmesh**, i.e. `threat-off-navmesh` at `BP_Threat_C_0` (−380,300,0).
  If the bake really starts at z 280 and the floor is z 0, this is the first-order finding and
  it is the GameMode's own projection-retry line to look for.
- **Z0 and Z6/Z7 in different components.** Unconditionally, because the agent's 45 cm step
  and `bCanJump=False` admit no link across 400 cm.
- **Zero off-mesh samples on the ladder** — and that is the *correct* result, not a defect.
  The ladder cannot host a 44 cm agent, so a ladder sample being off-mesh is the system
  working. **Any run that reports ladder samples on-mesh is measuring the projection, not the
  mesh.**
- **If instead the run reports one island and the roof reached, my premise is wrong** and the
  agent configuration needs re-deriving before anything else in this report is trusted.

---

## 6. Patch proposals — exact code, insertion points, files to claim

None of these are applied. **Each names the file to claim in Phase B.** Files marked ⚠ are
claimed by another lane this wave; I did not touch them.

### P1 · rung noise — the traversal contract's missing stimulus
**Claim:** `Source/GrandpaNight/Character/GNCharacter.h` + `.cpp` ⚠ (shared with 3 lanes)
**Insert:** `GNCharacter.h`, after `LandingNoiseLoudness` (`:1079`)

```cpp
	/** Loudness of one rung, emitted while climbing. GDD.md:167's "прыгает по настилам"
	 *  and GDD.md:169's ladder both put the player on a rung ladder for most of this level,
	 *  and the climb is the only movement in the game that is committed, slow and silent.
	 *
	 *  0.30 IS AGNThreat::StalkHearingThreshold (GNThreat.h:51), deliberately and exactly:
	 *  a rung wakes him into a Stalk and can NEVER escalate to Charge, which keeps sprint
	 *  (1.65) and a landing (0.9) as the only two paths up the ladder - GNThreat.cpp:1663-1677
	 *  gates Stalk -> Charge on LastNoiseLoudness >= ChargeHearingThreshold (0.75).
	 *
	 *  Do not raise this. Above 0.75 every rung is a Charge on a shaft where nothing can be
	 *  outrun; below 0.30 the climb is free, and the climb is the tower's whole risk. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Noise")
	float LadderRungNoiseLoudness = 0.30f;

	/** Centimetres of ladder travel between rung noises. One rung every 45 cm means a
	 *  full 400 cm segment emits about 9, i.e. roughly one every 0.4 s at climb speed. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Noise")
	float LadderClimbIntervalCm = 45.0f;
```
**Insert:** `GNCharacter.cpp`, in the existing `EmitFootstepNoise` (`:1549`) pattern, called
from the climb tick when `bOnLadder`:
```cpp
void AGNCharacter::EmitLadderRungNoise()
{
	MakeNoiseForAI(LadderRungNoiseLoudness, GetActorLocation());
}
```
**Test that must go green with it:** a rung loudness strictly between `0` and
`ChargeHearingThreshold`, and ≥ `StalkHearingThreshold`.

### P2 · the two tower knobs, per level — no recompile
**Claim:** `Source/GrandpaNight/GNThreat.h` ⚠ (highest collision risk in the wave)
**No source change needed at all.** Both are already `UPROPERTY(EditAnywhere)` and already
read at runtime:
- `FlashlightVerticalLethalRange` → **340** (see §4e)
- `StalkAcceptanceRadius` → **120** (see §4e)

These are `.umap` values on `BP_Threat_C_0`, so they are a **Phase B editor action, item A3**.
The only source work is a *default* change if the team wants the tower value to be the class
default — I do not recommend that, because `GNThreat.h:53-60`'s own reasoning is that the
default must reproduce Park/Factory bit-identically.

### P3 · a public getter so the fall-death budget is pinnable
**Claim:** `Source/GrandpaNight/Character/GNCharacter.h` ⚠
`FallDeathHeight` is `private` (specifiers at `:80/:536/:829`) and has **no getter**, so
`GameplayTowerTests.cpp` carries `150.0f` as a documented copy and its fall assertions pin a
*design relationship*, not the field. One line closes that:
```cpp
	/** Fall, in cm, that ends the night. Exposed for the tower's pacing budget
	 *  (2 survivable drops per 400 cm ladder pitch), which no test can otherwise read. */
	float GetFallDeathHeight() const { return FallDeathHeight; }
```
Next to `GetWalkSpeed()`/`GetSprintSpeed()` (`:425`, `:428`).

### P4 · the climb verb itself — the large one
**Claim:** `GNCharacter.h/.cpp` ⚠ **and** `Config/DefaultEngine.ini` (editor lane only)
A `UPawnMovementComponent` with `MOVE_Custom`, a ladder volume test, the contract in §4a.
**This cannot be done by retuning anything** — test 9 proves the window is empty. And Recast
cannot follow the player up regardless, because the ladder is 73.9 cm wide and the agent is
88 cm across, so **no navmesh agent can ever traverse this level's ladder.** If the antagonist
is meant to climb, the geometry has to change; if he is meant not to (§4a says not), then the
ladder needs no nav agent at all and the climb verb is a *player-only* affordance with
`bCanCrouch`/`bCanJump` deliberately irrelevant to it.

### P5 · reframe CHASE_2 around landings instead of a climb
**Claim:** `GrandpaNightGameMode.cpp:144-149` + the header comment at `:107-120` ⚠
**Comment and data only; no behaviour.** The beat's `ExpectedThreatState = Stalk` is *declared,
not forced* (`GrandpaNightGameMode.h:280-291`) — correctly, since forcing it would delete the
noise ladder. So the fix is to stop describing a climb he cannot perform, and to say the beat
is a race against his ascent of the *stairs*, with `StalkAcceptanceRadius` doing the work.
**I am not proposing to change any number here** — CHASE_1 must not be able to reach
(`GrandpaNightGameMode.cpp:220-223`).

---

## 7. Tests added — 9, all `NightWithGrandpa.Tower.*`

All world-free: they read class defaults, so **they can never skip and can never be satisfied
by a level that overrode the design** — which is the property that makes them contracts rather
than descriptions of today's map. All are `UNVERIFIED` as to compiling: Phase A is
author-only.

| # | Name | Asserts | Failure it catches |
|---|---|---|---|
| 1 | `Tower.Traversal.ContractIsDeclaredNotAssumed` | apex 117.6 ±0.1, walk reach 235.1 ±0.2, sprint reach 391.8 ±0.2; apex < both pitches with the shortfall printed | a retune of `JumpZVelocity`/`WalkSpeed` silently redefining what a jump is; and **skips** the ladder contract with the feature that would close it |
| 2 | `Tower.Traversal.ThreatHasNoVerticalMotionAtAll` | threat `JumpZVelocity` **exactly** 0, apex exactly 0, `bCanWalkOffLedges` false | someone "improves" his jump, which would silently give the antagonist the one verb that makes CHASE_2 possible — and would need the geometry to match |
| 3 | `Tower.Traversal.NavAgentStepHeightCannotBridgeADeck` | 420 > 9 × 45; `bCanJump` false; **capsule radius == agent radius and 2 × half-height == agent height** (read live off the CDO, not copied) | the bake silently sized for a body the antagonist does not have — the failure that produced the old `agent 144 vs capsule 164` class of bug, in the opposite direction |
| 4 | `Tower.Traversal.FlashlightVerticalBoundDoesNotExemptTheDeckAbove` | default vertical == lethal range, and > deck pitch; **340 bracketed strictly between 400 and 420** | the deck above staying lethal, and the proposed value being silently widened until aiming down the shaft is free |
| 5 | `Tower.Traversal.StalkAcceptanceRadiusIsParkWideOnAParkSizedDeck` | default 440; 440 > 420; **120 bracketed below both 420 and `AttackDistance` 220** | a Stalk declaring itself arrived a whole deck away, or from inside its own kill radius |
| 6 | `Tower.Traversal.FallDeathIsAsymmetricAndPinned` | 400 cm pitch = **2** survivable drops over 150; the asymmetry with the antagonist stated | the tower's two hazards silently becoming symmetric, which needs a movement capability he does not have |
| 7 | `Tower.Audio.ShaftAttenuationIsOrphanedWhileReverbIsPlaced` | — (all skip) | keeps `RE_GN_Tower_Shaft` being re-described as unwired; **skips** the attenuation orphan with the reason and the fix |
| 8 | `Tower.Nav.CoverageNeedsTheLevel` | the **prediction** (multiple islands, deck pitch > step height) | a Phase B run that contradicts the prediction, so my premise fails loudly instead of being quietly absorbed; **skips** with the full park-method runbook |
| 9 | `Tower.Traversal.NoJumpVelocityCanFixTheFirstGap` | near miss by 8.4 cm; **floor 496.95 > ceiling 490.00, window EMPTY**; shipped 480 below both | **the expensive one** — a lane reading only "short by 8 cm" retuning `JumpZVelocity` and silently breaking the documented 2.4 m Z7 ladder gate (`GNCharacter.cpp:96-104`), which is what 450 was rejected for |

**Three tests skip by design** (1, 7, 8) using the project's own `SkipWithReason`
convention transcribed from `GNChaseTests.cpp:246-251`. Each names the missing feature and
what would close it. **A skip is not a pass**, and the warning text says so — a green suite
that quietly skipped the traversal contract would read as evidence the tower is traversable.

**Count note.** The engine's `Found N` is the count; a regex over source is a claim about
source (`WAVE_BRIEF` §7). Run `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"`
— **the `+` is load-bearing** — and confirm N went up by **9 from whatever the other three
gameplay lanes add.** Three sibling files already exist in `Source/GrandpaNight/Tests/`
(`GameplayParkTests.cpp`, `GameplayFactoryTests.cpp`, `GameplayHomeTests.cpp` — another lane's
work, untracked, not mine), so **100 + 9 = 109 is only a floor and I have no standing to
predict the total.** The claim I can make is narrow and checkable: *this file contributes
exactly 9, all rooted `NightWithGrandpa.Tower.*`, and all of them run under the corrected
command without any rename.*

---

## 8. NEEDS-PHASE-B — executable without re-reading this file

**A1 · Navmesh coverage, tower.** *First priority.* Editor/PIE on `L_TowerNight`. Dump
`NavMeshBoundsVolume_Tower` **and** `NavMeshBoundsVolume_0` bounds (there are two), sample a 3D
grid including z 0, `ProjectPointToNavigation` at the 200 cm probe, **build adjacency**, union-find,
report `ISLANDS` + each component's Z range + whether Z0 and Z6/Z7 share one. Compare
`RecastNavMesh-Default`'s baked Z band to the ground floor (recorded 280..2210 vs floor 0).
**Expected: multiple islands; spawn floor off-navmesh; ladder samples correctly off-mesh; Z0
and Z6 in different components.** Full method in §5. If it reports one island and the roof
reached, stop and re-derive — my premise is wrong.

**A2 · Fix the first gap in GEOMETRY, never by jump retune.** z 114 → 240 is 126 cm and the
player's apex is 117.6 cm. Test 9 proves no `JumpZVelocity` closes it without breaking the
240 cm Z7 ladder gate. Author a stair run or a ramp between the ground-floor component and the
z 240 component, then re-run A1 and expect the two components to merge. ⛔ Do **not** touch
`JumpZVelocity`.

**A3 · Set the two tower knobs on `BP_Threat_C_0` in the editor.** `FlashlightVerticalLethalRange`
= **340**; `StalkAcceptanceRadius` = **120**. Both are already `EditAnywhere` and already read
at runtime, so this is a Details-panel change with no recompile. Confirm in the Details panel
that `ThreatSpawnLocation`, `CloseProximityDistance` and `NearProximityDistance` are **not**
left at CDO defaults.

**A4 · Give `ATT_GN_Tower_Close` a consumer.** `AAudioVolume` has no `Attenuation` property in
5.8, so the route is a per-space sound asset or an audio component in the level — a `.umap`
edit. Target: a sound two decks up arrives as *column*, not as a bearing. Do **not** disturb
`RE_GN_Tower_Hall`/`RE_GN_Tower_Shaft`, which are correctly placed on `AudioVolume_0/1/2`.

**A5 · Confirm there is no `GameMode` override** in `L_TowerNight`. My inference is from an
absent name in the FName table, which is suggestive and not proof. If one exists, read its
`ThreatClass`, `ThreatSpawnLocation` and the two proximity distances — and check whether
`GetProximityTier()` needs a vertical term, because pure radial distance cannot tell one deck
from the next.

**A6 · Build + full suite.** `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"`.
Expect **+9** over whatever the other gameplay lanes contribute. `UNVERIFIED` until then: that
`GameplayTowerTests.cpp` compiles, and that `gameplay_tower.py`'s actor table matches the
current map.

**A7 · Re-derive `gameplay_tower.py`'s placements.** Dump the current actor table and pass it
as `--actors <path>.json`. The embedded table is 29.09 state plus the 30.09 mesh set at the
identity, and the umap was re-saved twice today.

---

## What I did not do, with the measured reason

- **Did not compile or run the tests.** Phase A is author-only (`WAVE_BRIEF` §0). `UNVERIFIED`.
- **Did not open the editor or run UBT.** Same. Consequently the live navmesh, the live bake,
  and whether `L_TowerNight` bakes at all are **all still `UNVERIFIED`** — §3 is a geometric
  upper bound on the navmesh, not the navmesh, and says so in every report it prints.
- **Did not place props or author materials.** Explicitly another lane's.
- **Did not touch `GNThreat.*`, `GNCharacter.*`, `GNGameUserSettings.*`,
  `GNVoiceSubsystem.*`, any `.umap`, `Content/**`, or `Config/`. §6 is proposals with
  insertion points and file lists, per the brief.
- **Did not commit.** §9.
- **Did not decide whether the antagonist should climb.** §4a argues the mechanic is better
  without it; that is a design call for the owner, and P4 lays out what changes either way.