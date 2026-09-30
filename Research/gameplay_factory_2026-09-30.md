# L_FactoryNight — GAMEPLAY PASS

**Lane:** gameplay. **Phase A:** no editor, no UBT, no `.umap` written.
**Author:** 2026-09-30. **Instrument:** `_staging/build/gameplay_factory.py`
(usage line in its header; `py_compile` clean; exits 2 on a failed extraction
and 1 on a measured defect).
**Tests:** `Source/GrandpaNight/Tests/GameplayFactoryTests.cpp` — 8 tests, root
`NightWithGrandpa.GameplayFactory.*`, world-free, none can skip.

> ⚠ **THE FILE IS NOW NAMED `GameplayFactoryTests.cpp.hold-lane`.** All four
> gameplay lanes' test files were renamed to `<name>.cpp.hold-lane` by a
> coordinated action at 23:05–23:12 today, after I wrote mine:
> `GameplayHomeTests`, `GameplayParkTests`, `GameplayTowerTests` and
> `GameplayFactoryTests` all carry the suffix. Content is intact (53 112 B). I
> did **not** rename it back — WAVE_BRIEF §9 says do not touch what you did not
> create, and a uniform rename across four lanes is somebody's deliberate build
> gate. **Phase B must strip the suffix before building**, or these four files
> are not compiled and their tests do not exist.

> **Read the two claims apart, everywhere below.** *Exists in C++* and *wired in
> this level* are different facts with different owners, and conflating them is
> this project's documented habit: `GrandpaNightGameMode.cpp:486-495` records the
> antagonist being **completely inert in PIE** because a class default was empty
> while the code that read it compiled perfectly. Part 1 of this report is
> therefore two tables that never merge.

---

## 0. Headline, and the three measurements it rests on

1. **The factory's headline number is not delivered.** GDD.md:47 promises sprint
   is heard at 120 m. The shipped chain delivers **66 m**.
2. **A stalking Grandpa is already inside the beam's lethal shell**, so in this
   level the flashlight is a timing window, not a tool you aim at a shape.
3. **The level is a campus, not a hall.** Its authored bounds are
   **189.6 × 131.5 × 30.6 m** — **5.39× the park's long axis and 5.12× its short
   axis** (park: 3520 × 2570 cm, `GameplayParkTests.cpp:139-140`) — while a
   walking step covers **9.5 %** of this level's own diagonal. It has audio
   authored for **two** rooms.

Each is derived below with a `file:line` or a byte offset, re-measured this
session. None is inherited.

---

## PART 1a — Gameplay that EXISTS IN C++

Every row re-derived this run by
`python _staging/build/gameplay_factory.py` (report PART 1), which reads the
source files and raises rather than guessing. A pattern that stops matching is a
**hard failure (exit 2)**, not a zero — this instrument failed that way twice
while being written, both times correctly.

| Mechanic | Value | `file:line` |
|---|---|---|
| AI state machine | `Wander→Stalk→Charge→Attack/Retreat` | `GNGameTypes.h:16-23`, `GNThreat.cpp:1646-1697` |
| Hearing is the only sense | `SetDominantSense(UAISense_Hearing)` | `GNThreat.cpp:597` |
| Capsule | R44 / H96 | `GNThreat.cpp:582` |
| Hearing age | 4.0 s | `GNThreat.cpp:593` |
| Stalk threshold | 0.30 | `GNThreat.h:51` |
| Charge threshold | 0.75 | `GNThreat.h:67` |
| Hearing range | 4000 cm | `GNThreat.h:98` |
| Charge-on-loud-noise switch | `true` | `GNThreat.h:76` |
| Wander radius / speed | 1800 cm / 170 cm/s | `GNThreat.h:42`, `:145` |
| Stalk speed / stand-off | 260 cm/s / 440 cm | `GNThreat.h:165`, `:60` |
| Charge speed | 520 cm/s | `GNThreat.h:169` |
| Proximity kill | 220 cm | `GNThreat.h:102` |
| Beam lethal shell | 900 cm, dot > 0.925 | `GNThreat.h:106`, `:114` |
| Beam scare time / retreat | 1.2 s / 8.0 s, 2400 cm | `GNThreat.h:127`, `:131`, `:135` |
| Player walk / sprint | 240 / 400 cm/s | `GNCharacter.h:693`, `:705` |
| Player capsule | R34 / H82 | `GNCharacter.cpp:43` |
| Footstep loudness | 0.55 walk, ×3.0 sprint, ×0.45 crouch | `GNCharacter.h:1054`, `:723`, `:1058` |
| Step interval | 120 cm → 2.00/s walk, 3.33/s sprint | `GNCharacter.h:1051` |
| Landing noise | 0.90 | `GNCharacter.h:1079` |
| Dying bulb noise | 0.35, every 1.5 s | `GNCharacter.h:681`, `:688` |
| Flashlight reach | 2400 cm | `GNCharacter.h:574` |
| Battery | 480 s capacity, 240 s refill | `GNCharacter.h:608`, `:632` |
| Listen | 0.35 stamina/s, FOV 74 | `GNCharacter.h:766`, `:772` |
| Peek | 2.5 s max, 40 cm lean, **no key** | `GNCharacter.h:791`, `:808`, `:486-502` |
| Fall death | > 150 cm | `GNCharacter.h:1067` |
| Audio tiers | Close 1200 cm, Near 3600 cm | `GrandpaNightGameMode.h:533`, `:536` |
| Night clock | 60 s/game-hour → **360 s night** | `GrandpaNightGameMode.h:327` |
| Chase table | 2 rows, YardSprint + TowerClimb | `GrandpaNightGameMode.cpp:131-226` |
| Chase gate writer | `SetChaseGateOpen` | `GrandpaNightGameMode.cpp:1492`, `:1542` |
| Nav projection ladder | 200 / 600 / 1500 cm, 60 attempts | `GrandpaNightGameMode.cpp:649`, `:603` |
| Cutscene director | `AGNShotDirectorActor` exists | `GNShotDirector.h:148-161` |
| Reverb assets | 9 `RE_GN_*`, 4 `ATT_GN_*` on disk | `Content/Audio/Reverb/`, `.../Attenuation/` |
| Reverb plugin | `ReverbPlugin=Resonance Audio` | `Config/DefaultEngine.ini:30` |

**Derived, nothing typed by hand** (script PART 2):

```
noise ladder     crouch 0.2475 | walk 0.5500 | sprint 1.6500 | landing 0.9000
audible radius   crouch 990 | walk 2200 | landing 3600 | dying bulb 1400 | sprint 6600 cm
charge vs sprint 520 > 400 by 120 cm/s  -> a charge is a chase
scare band       900..2400 cm = 1500 cm wide, crossed in 5.77 s at StalkSpeed
```

### The one engine fact the whole lane turns on

Quoted from the **installed 5.8.3 source on this machine**, not from a header
comment (`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\AIModule\Private\Perception\AISense_Hearing.cpp`):

```
:143   const float ClampedLoudness = FMath::Max(0.f, Event.Loudness);
:147   if (DistToSoundSquared > PropDigest.HearingRangeSq * FMath::Square(ClampedLoudness))
:149   { continue; }
:152   else if (Event.MaxRange > 0.f && DistToSoundSquared > FMath::Square(Event.MaxRange * ClampedLoudness))
:162   const float Delay = FloatCastChecked<float>(FMath::Sqrt(DistToSoundSquared * SpeedOfSoundSqScalar), ...);
```

Three consequences, and the third is the lane's design brief:

- **Loudness is clamped at 0 and not at 1.** Loudness above unity genuinely
  widens the sphere. `AISense_Hearing.h:30` says the same in prose.
- **Audible radius is exactly `HearingRange × Loudness`.** A per-event `MaxRange`
  is tested second and nothing in this project ever sets one.
- **There is no occlusion, no line trace, no wall count, no path distance, and
  no reverb.** Hearing is a straight-line sphere. *Grandpa hears you through
  every wall in the building, at full volume, with no degradation whatsoever.*

So the brief's "equipment as a sound-reflection problem" **cannot be implemented
through the AI sense at all** — not with reverb, not with occlusion, not with
distance. That is not a gap in this lane's work; it is the architecture, and any
design that assumes he is blocked by a machine is designing against fiction.

The one acoustic hook in the whole project is
`FSoundAttenuationSettings::bEnableOcclusion`
(`Engine/Classes/Sound/SoundAttenuation.h:174`) — and it governs what the
**player** hears. It is currently **off and unreferenced** (§1b).

---

## PART 1b — Gameplay that is WIRED IN `L_FactoryNight`

Decoded from the level's own package this session. `L_FactoryNight.umap` is
**376 886 B**; name table **364 names at offset 676..11524**. An `FObjectProperty`
stores an import *index*, never a string, so the name table is the closed set of
references the level can make.

**⛔ A trap I fell into, recorded because it cost a wrong first draft of the
audit.** Actor **labels** are `FString` in UE5 and can never be in the name
table. Measured:

| Label | Byte offset | Preceding `int32` | In name table? |
|---|---|---|---|
| `BP_Threat_C_0` | 225 948 | 14 = len+1 | **no** |
| `PS_Ignat` | 244 009 | 9 = len+1 | **no** |
| `Brush0` | 226 295 | 7 = len+1 | **no** |
| `FZ_Hall_Main` | 219 420 | 13 = len+1 | **no** |
| `FZ_Duct_Bay` | 220 253 | 12 = len+1 | **no** |
| `TP_Grandpa_Factory` | 374 768 | 19 = len+1 | **no** |
| `NavMeshBounds_Factory` | 243 731 | 22 = len+1 | **no** |
| `PPV_NightGrade` | 257 448 | 15 = len+1 | **no** |

`len+1` before the bytes is the `FString` length convention, so these are
`ActorLabel` values in the export band, 200 k past the table. My first
requirements table asserted on them and reported **six critical failures that do
not exist**. The classes are the correct token, and `AActor::ActorLabel` is the
reason. The instrument now measures this every run (report PART 4) so the mistake
cannot be repeated.

### What the level actually references

| Wired | Evidence |
|---|---|
| **Grandpa** | `BP_Threat_C`, `Default__BP_Threat_C`, and label `BP_Threat_C_0` |
| **His perception** | `AIPerceptionComponent`, `AISenseConfig_Hearing`, `AIPerceptionStimuliSourceComponent`, `SensesConfig`, `HearingConfig`, `Perception`, `StimuliSource` |
| **Hearing only** | `AISightConfig` **absent** — correct, matches `GNThreat.cpp:596-597` |
| **Player start** | `PlayerStart`, `Default__PlayerStart`; labels `PS_Ignat` and `PS_Ignat_Factory` (**two**) |
| **Navigation** | `NavMeshBoundsVolume`, `RecastNavMesh-Default`, `NavDataConfig`, `NavAgentProperties`, `AgentRadius/Height/StepHeight/MaxStepHeight`, `NavWalkingSearchHeightScale` |
| **Reverb** | `AudioVolume`, `Default__AudioVolume`, `RE_GN_Factory_Hall`, `RE_GN_Factory_Bay`, and the `FInteriorSettings` field names `ReverbSettings`, `ReverbEffect`, `InteriorVolume`, `InteriorTime`, `InteriorLPF`, `InteriorLPFTime`, `ExteriorVolume`, `ExteriorTime`, `ExteriorLPF`, `ExteriorLPFTime`, `FadeTime`. **Two `AudioVolume` instances** in the export band. |
| **Lighting** | `PointLight`, `SpotLight`, `DirectionalLight`, `SkyLight`, `SkyAtmosphere`, `ExponentialHeightFog`, `PostProcessVolume` |
| **Geometry** | `Brush`/`BrushComponent0` (`Brush0` exists — the "absent" claim is false), 5 `SM_Factory*_v2`, 45 `SM_*` references |
| **Scene bounds** | `LevelBoundsExtent V(X=9481.25, Y=6573.83, Z=1532.43)`, `LevelBoundsLocation V(X=-2953.75, Y=-279.29, Z=1167.57)` |
| **Scene identity** | **Nothing.** `EGNSceneId` is referenced **nowhere** in the module (park lane, same finding) and there is no `BP_GameMode`, no `BP_GNCharacter`, no `HUD`, no `PlayerController` in the table. |

### Not wired, and the measured reason for each

| Absent | Measured consequence |
|---|---|
| `NavModifierVolume` (0 byte hits in the whole file) | `NavArea_Obstacle` is declared and **nothing applies it**. **The one measured defect; preflight exits 1.** |
| `NavModifierVolume` / `ANavArea` instance | no nav-excluded pockets: he paths through and over every machine |
| `ATT_GN_Factory_Open` | no per-voice falloff; every source uses the engine default |
| `MUS_Ambient_Factory`, `Factory_RoomTone`, any `/Game/Audio/*` but the two reverbs | the level's entire authored audio budget is **two reverb assets** |
| `GNShotDirectorActor`, `GNCutsceneReceiver` | no cutscene in the factory, on either of the three routes |
| `LevelSequence` | consistent with `GNShotDirector.h:11-12` (the project has none) |
| `TriggerBox` | no gameplay trigger of any kind |
| `NavLinkProxy`, `NavLinkCustom` | no nav links; coverage is unverified either way |
| `NavArea_Null`, `NavArea_LowHeight` | only **one** custom nav area exists; there is no low-clearance area for the duct run |
| `FZ_Hall_Main` / `FZ_Duct_Bay` classes | those two labels are **not** audio zones; the zones are the two `AudioVolume`s |
| `TP_Grandpa_Factory` as a *consumer* | the class exists and the label exists, but **no C++ reads a `TargetPoint`** |

### Three consequences of having no level Blueprint

The factory has **no GameMode asset, no Pawn class, no HUD and no controller**
in its name table, so the C++ classes run directly
(`GrandpaNightGameMode.cpp:59` sets `DefaultPawnClass = AGNCharacter::StaticClass()`).
That is clean, and it has one sharp edge:

- **Per-level tuning has exactly one home: the placed `BP_Threat_C_0`
  instance.** `bChargeOnLoudNoise`, `HearingRange`, `WanderRadius`,
  `StalkAcceptanceRadius` are all `EditAnywhere` on `AGNThreat`, so they are
  authorable per level with no recompile. ✅
- **Per-level audio tier distances have NO home.** `CloseProximityDistance` and
  `NearProximityDistance` live on `AGrandpaNightGameMode`
  (`GrandpaNightGameMode.h:533,536`), and there is no GameMode asset here to
  override them. The factory runs 1200 / 3600 cm and **cannot author different
  ones** without adding a GameMode Blueprint. ⛔ Real constraint; see patch P3.
- **Per-level chase rows have no home either**, and worse — see P2.

---

## PART 2 — The design, and the reverberance reasoning made explicit

### 2.0 The acoustic identity, stated as a contradiction

The factory is supposed to be the level where **you** get ears and **he** does
not. Measured:

- **You** get a genuine two-zone room model. `RE_GN_Factory_Hall` and
  `RE_GN_Factory_Bay` are two distinct assets, carried by two `AudioVolume`s
  with an authored `FadeTime` and an authored `InteriorLPF` — so walking from
  the hall into the bay is an audible transition, and the LPF means the bay
  closes down around you. Resonance Audio is the reverb plugin
  (`Config/DefaultEngine.ini:30`), so this is real convolution, not a volume
  knob. **GDD.md:29 — «Фонарик тут почти бесполезен… приходится идти на слух» —
  is implemented, and it is implemented on your side only.**
- **He** gets a sphere. No occlusion, no reverb, no material, no distance to
  path. A 4400 cm ceiling on loudness does not exist, so 66 m of sprint hearing
  carries through every wall.

The asymmetry is the level. Design every other decision off it.

### 2.1 Pacing — the numbers, and the one that is wrong

Night = **360 s** (6 × 60). Battery = 480 s capacity, so light-on-all-night is
survivable and the torch is a *pressure*, not a gate (`GNCharacter.h:594-608`).

| Beat | Duration | What the player is doing |
|---|---|---|
| 0:00–0:45 | 45 s | Arrival. He is in `Wander`, sweeping an 18 m disc. Learn the room by ear. |
| 0:45–3:00 | 135 s | Three `Stalk` cycles. He wakes on a walk (0.55 ≥ 0.30), creeps, stands off, gives up after 14 s. You are learning the 1500 cm beam window. |
| ~3:00 | — | `bChargeOnLoudNoise = false` on this level's `BP_Threat_C_0` makes every sprint a **loud walk**. This is the level's signature and it is one checkbox. |
| 3:00–5:30 | 150 s | Escalation pressure without escalation. `DyingFlashlightNoiseLoudness` 0.35 sits between the two thresholds: the torch starts *summoning* at 1400 cm while still below charge. |
| 5:30–6:00 | 30 s | Dawn. `GrandpaNightGameMode.cpp:950-961`. |

**The pacing number that is wrong:** sprint is heard to **6600 cm**; GDD.md:47
promises **12 000 cm**. Short by 1.82×. And the fix is *one* scalar, because the
sprint:walk ratio is the authored 3.0 and GDD.md's pair is also 3.0:
`HearingRange = 4000/0.55 = 7273`. `GNThreat.h:88-98` derives exactly this,
marks it `[PROPOSED]`, and says **"Do not fold the two"** — do not change it
while retuning something else. Measured, it is still 4000.

**The park's number for contrast** (park lane): a walk covers 85.6 % of the
park's short axis. Here a walk covers **9.5 %** of this level's diagonal. The
same scalar means the opposite thing in the two levels, which is the single
strongest argument for setting it per level rather than globally.

### 2.2 Threat choreography in an enclosed volume

`WanderRadius` 1800 and `StalkAcceptanceRadius` 440 are the two dials that make
a hall a hall:

- **The hall.** An 18 m patrol disc in a reverberant room means he is always
  somewhere in it, and a stationary predator 4.4 m away — `Stalk` stops at the
  stand-off and then *sits* for up to 14 s (`GNThreat.cpp:1658-1662`) — is
  indefensible from inside a reverb tail. **That is the scare the level is for.**
  The player cannot tell a stopped predator from an echo, and the level is
  honest about that: there is no `Wander`-state voice line at all
  (`GNThreat.cpp:984-986`, "patrol is ambience").
- **The bay.** Here the same 1800 is wrong in the other direction: the bay is
  tight, so a 4.4 m stand-off is nearly the whole room and he is effectively
  pinned. That is the safe pocket, and it is the only one that exists today.
- **The duct run.** `NavArea_Obstacle` exists. **Nothing applies it.** So the
  duct is not a safe pocket; it is a corridor he follows you down. This is the
  one measured defect and the highest-value Phase-B item in the lane.

### 2.3 The flashlight inversion — the level's sharpest mechanic

`StalkAcceptanceRadius` 440 < `FlashlightLethalRange` 900. So:

> **A Grandpa who has finished creeping toward you has already closed inside the
> instant-kill shell. Aiming the beam at him once he arrives is a guaranteed
> death.**

The only safe beam is the one held while he is still crossing the
**900–2400 cm scare band** — 1500 cm wide, which he crosses in
**5.77 s** at `StalkSpeed` 260. That is ~11× a human reaction, so the window is
generous *once you have found him*; the difficulty is the **finding**, and in a
dark reverberant hall the only way to find him is to turn the beam on, which is
the thing that gives away the position. The dilemma is closed, not open — and
that is GDD.md:29 arriving as mechanics rather than as flavour text.

The whole exchange costs `FlashlightScareTime` 1.2 s + `RetreatDuration` 8.0 s =
**9.2 s** of the player's life per scare.

### 2.4 The chase beat

The brief nominates this level for one of the two chases. **Measured: neither is
its own.**

- `CHASE_1_YardSprint` — hour 1.0, 20 s, `Charge`, 6000 cm **radial** escape, pool
  6 / rec 12. Its own constructor comment
  (`GrandpaNightGameMode.cpp:83-105`) is «через двор к воротам завода» — *through
  the yard to the factory gates*. **The factory is where it ends.**
- `CHASE_2_TowerClimb` — hour 3.0, 26 s, `Stalk`, 1960 cm of **height**, pool
  8 / rec 10. The tower's ladder climb (`:107-130`).

And a third beat **cannot be added by a level**:
`CheckChaseTriggers` guards on the **enum range**, not the row count
(`GrandpaNightGameMode.cpp:1413-1420`), and refuses anything outside
`YardSprint..TowerClimb` with `chase trigger REFUSED row=N reason=no-enumerator`.
A third row with a new enumerator needs a header change in a file three sibling
lanes are contending for.

**The design, if it is built:** a **Stalk**-shaped hall escape, not a Charge.
The gate that makes it work is measured and pinned by test 6 —
`StalkSpeed` 260 sits between `WalkSpeed` 240 and `SprintSpeed` 400, so **you
cannot walk out of a stalk at all** (he gains 20 cm/s, 8.3 % of walking speed) and
can only out-run it. That forces CHASE_2's stamina profile (pool 8 / rec 10), and
it makes the beat a geometry problem rather than a top-speed problem. The lose
gate should be **tight** — in an enclosed volume with no long sightlines, "losing
him" should be nearly impossible, which is the opposite of `CHASE_1`'s 4500 cm /
3 s.

### 2.5 The floor the player cannot see

The brief reports the floor at **HF 0.104** against a sibling wall at 2.05, and a
material lane owns it. Gameplay consequence, which is mine: in a dark enclosed
hall **the floor is the primary depth cue**, and the flashlight is a spot pointed
forward, so with the light off there is no floor read at all. `Listen` (Ctrl) is
therefore not flavour here — it is the only way to know where the floor is, and
it costs **stamina** (`GNCharacter.h:766`), the same pool as the chase sprint.
That is a real and good tension and it already exists.

**My ask of the art/lighting lane, in gameplay terms:** the navigation-critical
surfaces — floor edges, the duct mouth, the stair head, the pillar bases — need
light that *reaches* them. A caged work lamp above eye height grazes nothing at
the player's own height. That is a **placement** request, not a material one.

---

## PART 3 — Patch proposals (Phase B)

Every one is a **proposal**. I did not edit `GNThreat.*`, `GNGameUserSettings.*`,
`GNCharacter.*` or `GNVoiceSubsystem.*`, and I touched no `.umap` and nothing
under `Content/`. Files to claim are listed per patch.

### P0 — highest value, editor-only, zero code, zero risk

**Claim: none.** No file changes at all; this is `BP_Threat_C_0` property edits.

| Property | Now | Set to | Why |
|---|---|---|---|
| `bChargeOnLoudNoise` | `true` | **`false`** | The factory's signature. Sprint becomes a loud walk: he wakes, creeps, listens, never commits (`GNThreat.cpp:1293-1294` and `:1673` both gate on this flag). **This is the only authored lever** — test 5 proves no `HearingRange` value can achieve the same, because the loudness ratio 3.0 exceeds the threshold ratio 2.5. ⚠ `GNThreat.h:69-76` nominates **L_ParkNight** for this flag, not the factory. I disagree, and the reason is the acoustic asymmetry in §2.0: in an open park a sprint genuinely does localise him, because there is nothing to reflect off. In a reverberant hall it does not. |
| `HearingRange` | `4000` | **`7273`** | Delivers GDD.md:47's 40 m / 120 m pair from one scalar. `GNThreat.h:88-98` derives it and says do not fold it with another change. ⛔ PIE-measured decision; do not set blind. |

⚠ Both are per-instance and therefore **invisible to every test in the suite**,
which asserts class defaults. Record them in the report and re-verify in PIE via
the `[GNLog] threat move request` lines.

### P1 — make `NavArea_Obstacle` do something

**The one measured defect.** The asset is declared; nothing applies it.

**Claim: none** (editor only). Add a `NavModifierVolume` per machine bay,
`AreaClass = NavArea_Obstacle`, and re-bake. The duct run and the bay then
become the safe pockets §2.2 needs. Requires a bake, so it belongs to the single
serialised editor lane.

**Do it with `bForceRebuildOnLoad=True`** (`Config/DefaultEngine.ini:814`, set)
rather than a manual bake, or the next geometry edit silently reverts it.

### P2 — a third chase beat

**Claim: `Source/GrandpaNight/GrandpaNightGameMode.h` and `.cpp`** — and only
these two lines each, coordinated with the other three gameplay lanes.

`.h`, inside the `EGNChaseBeat` enum (currently `:81-86`):

```cpp
	None		UMETA(DisplayName = "None — no chase running"),
	YardSprint	UMETA(DisplayName = "CHASE_1 — Phase 1 to 2, yard sprint to the factory gates"),
	TowerClimb	UMETA(DisplayName = "CHASE_2 — Phase 3 to 4, vertical climb up the tower"),
	HallEscape	UMETA(DisplayName = "CHASE_3 — Phase 2, room-to-room escape through the factory hall"),
```

`.cpp`, three edits, all inside the constructor that already builds the table
(`:131-226`):

```cpp
	ChaseBeatRules.SetNum(3);
	...
	// CHASE_3 — L_FactoryNight. Stalk, NOT Charge, and the reason is acoustic:
	// in an enclosed reverberant volume he cannot lose you, so the beat is not
	// "outrun the noise" (CHASE_1) and not "don't fall" (CHASE_2) but "keep
	// geometry between you and a stalker who is faster than a walk".
	//   Stalk 260 > Walk 240, so walking NEVER works [GNThreat.h:165,
	//   GNCharacter.h:693]. Stalk 260 < Sprint 400, so only the pool does.
	//   pool 8 / rec 10 = CHASE_2's shape: obstacle-dense rooms mean short
	//   bursts, and CHASE_1's 2:1 recovery would lock a weaving player out.
	//   lose 2600 / 2 s = TIGHT and short, because an enclosed volume with no
	//   long sightlines must NOT let the gap open by one bad corner.
	//   escape 1800 cm RADIUS (height stays 0) - the bay mouth, measured, not
	//   a guess. Needs NEEDS-PHASE-B confirmation against the placed bay.
	FGNChaseBeatRule& Hall = ChaseBeatRules[2];
	Hall.TriggerGameHour = 2.0f;
	Hall.DurationSeconds = 30.0f;
	Hall.ExpectedThreatState = EGNThreatState::Stalk;
	Hall.StaminaPoolSeconds = 8.0f;
	Hall.StaminaRecoverySeconds = 10.0f;
	Hall.EscapeRadiusCm = 1800.0f;
	Hall.EscapeHeightCm = 0.0f;
	Hall.LoseDistanceCm = 2600.0f;
	Hall.LoseGraceSeconds = 2.0f;
```

And the **guard**, which is the edit people will forget
(`GrandpaNightGameMode.cpp:1413-1420`):

```cpp
-		if (BeatValue < static_cast<int32>(EGNChaseBeat::YardSprint) || BeatValue > static_cast<int32>(EGNChaseBeat::TowerClimb))
+		if (BeatValue < static_cast<int32>(EGNChaseBeat::YardSprint) || BeatValue > static_cast<int32>(EGNChaseBeat::HallEscape))
...
-			TEXT("...because EGNChaseBeat::None occupies 0). Add the enumerator to the header."),
+			TEXT("...because EGNChaseBeat::None occupies 0). Add the enumerator to the header."),
 			static_cast<int32>(EGNChaseBeat::YardSprint),
-			static_cast<int32>(EGNChaseBeat::TowerClimb));
+			static_cast<int32>(EGNChaseBeat::HallEscape));
```

**And the audio**, or the beat plays in the wrong room: `PlayChaseMusicBeat`
(`:2012-2037`) has an `if Yard / else if Tower` ladder, so `HallEscape` falls
through to `NAME_None`. Add a `ChaseThreeStart` cue to `EGNBeatCue` and a row to
`GNAudioPlayMap.cpp` — **claim `GNAudioPlayMap.h`/`.cpp` too.** Or route it to
`ChaseTwoStart`, which is an honest reuse (both are vertical, breathless beats)
and costs one line.

**Test impact:** test 8 asserts `ChaseBeatRules.Num() == 2` and
`TowerClimb == 2`. Both are **characterisation of the pre-patch state** and must
be updated to 3 / 3 when P2 lands. Flagged now so nobody discovers it in
Phase B.

### P3 — per-level audio tiers (blocked on a missing GameMode asset)

`CloseProximityDistance` / `NearProximityDistance` are on the GameMode and the
factory has no GameMode asset, so 1200 / 3600 cm is all it can use. Two options:

- **(a) Editor-only, cheapest:** add a `BP_GrandpaNightGameMode` Blueprint
  inheriting `AGrandpaNightGameMode`, set as the level's GameMode Override, and
  author 700 / 2200. Rationale: the "Near" tier at 3600 cm is *wider than his
  hearing* (2200 cm on a walk), so the mix tells the player he is close at
  distances where he provably cannot hear them. In an enclosed level that
  generosity is the wrong shape; the factory should be tighter and more ambiguous.
  **Claim: a new `.uasset`, which is `Content/**` and therefore not mine.**
- **(b) C++:** move the two properties onto `AGNThreat` as `EditAnywhere`, so
  they travel with the per-level `BP_Threat_C_0` instance the level already has.
  **Claim: `GNThreat.h`/`.cpp`.** A two-property move plus one call-site change
  in `GrandpaNightGameMode.cpp:1763-1771`. Cleaner, but it touches the most
  contested file in the wave for a tuning number.

I recommend **(a)**: it is one Blueprint, no C++ contention, and it also gives the
factory a home for a per-level chase row later.

### P4 — the sound-reflection mechanic (bigger than this lane)

The brief asks for "equipment as a sound-reflection problem". Measured, the
project has exactly **one** engine hook for it and it is unused:
`FSoundAttenuationSettings::bEnableOcclusion`
(`Engine/Classes/Sound/SoundAttenuation.h:174`). That is the **player's** ears.
There is **no** AI-side equivalent, and there cannot be one without replacing
`UAISense_Hearing` or filtering `ReportNoiseEvent`.

If the lane wants it, the honest shape is a filter in
`AGNCharacter::MakeNoiseForAI` (`GNCharacter.cpp:1623-1626`), which is a four-line
function, scaling loudness by a trace from the emitter to the threat. **Claim:
`GNCharacter.h`/`.cpp` — the single most contended file in this wave.** I am not
filing it as a patch because the design question it opens — *does he lose you
behind a machine, or only get closer to the right part of the room?* — is the
owner's, not mine. Raising it is the point of this section.

### P5 — the level's room structure (the real remaining work)

Audio for two rooms, navigation for none, over a 190 × 131 m footprint. What the
level needs, in priority order:

1. **P1's nav modifier volumes** — turns the bay and the duct into safe pockets.
2. **A third and fourth `AudioVolume`.** The assets for the tower already exist
   (`RE_GN_Tower_Hall`, `RE_GN_Tower_Shaft`) but they are the tower's. A
   *machine floor* zone is the missing one: a tight, very reverberant space
   between the machine rows, which is where the level's second scare lives.
3. **Assign `ATT_GN_Factory_Open`** to the spatial Endo and footstep sources
   (one call, `ApplySpatialAttenuation` already exists at
   `GNAudioDirector.h:945`) so distance dulls them. **Claim: none** — that is
   director-side, and the function is public.
4. **Per-room light reach**, per §2.5.

---

## PART 4 — Tests added

`Source/GrandpaNight/Tests/GameplayFactoryTests.cpp` — **8 tests**, root
`NightWithGrandpa.GameplayFactory.*`, flags
`EditorContext | CommandletContext | ProductFilter`. World-free: every test reads
`GetDefault<>()` or loads a Content asset by path, so **none can skip** and none
can be satisfied by a level that overrode the design.

| # | Test | Pins | Failure it catches |
|---|---|---|---|
| 1 | `Acoustics.HearingHasNoCeilingSoGdd120mIsNotDelivered` | sprint radius 6600 > `HearingRange`; the GDD 3.0× ratio holds; `7273` delivers both GDD figures | someone clamps loudness to 1.0 upstream, which silently caps sprint hearing at 4 m→4 m and makes the 3.0× multiplier a lie; or someone retunes the multiplier and the GDD pair stops being one scalar |
| 2 | `Acoustics.TwoReverbZonesAreAuthoredAndDistinct` | `RE_GN_Factory_Hall` and `RE_GN_Factory_Bay` load and are different objects | someone deletes or re-points one zone and the level's entire reason for existing collapses into a corridor with a fan in it |
| 3 | `Acoustics.HallAttenuationAssetIsAuthoredWithNoConsumer` | `ATT_GN_Factory_Open` loads and has attenuation + spatialisation on | the asset is deleted, or authored as an empty shell. Also reports `bEnableOcclusion`, the project's only sound-occlusion hook |
| 4 | `Dilemma.AStalkedGrandpaInsideTheBeamIsAlwaysLethal` | `StalkAcceptanceRadius` 440 < lethal 900 (**`TestFalse`, characterisation**); scare band ≥ one reaction; proximity kill below the shell | retuning `StalkAcceptanceRadius` above `FlashlightLethalRange` would make the beam a free escape instead of a timing window — the single most dangerous pair of numbers in the level |
| 5 | `Noise.NoHearingRangeCanQuietSprintButKeepWalkingALoudStalk` | the `HearingRange` band is **empty**; `bChargeOnLoudNoise` ships `true` | anyone trying to invert the factory by moving a distance instead of the flag. It is **provably impossible** — loudness ratio 3.0 > threshold ratio 2.5 — and this is the test that says so |
| 6 | `Threat.StalkOutrunsWalkingSoAHallChaseMustBeRun` | `WalkSpeed` 240 < `StalkSpeed` 260 < `SprintSpeed` 400 | a retune that makes a stalk escapable on foot, which would delete the whole factory chase design |
| 7 | `Night.TheAuthoredLevelIsBiggerThanItsAcousticClaim` | a walk ≤ 15 % of the bounds diagonal; the factory's diagonal is > 1× the park's (5.29×) | the level being quietly re-sized into one acoustic volume, or the room structure being built out and the constants going stale |
| 8 | `Chase.NoBeatRowIsAuthoredForFactoryAndAGThirdNeedsANewEnumerator` | enum ordinals 0/1/2; `ChaseBeatRules.Num() == 2`; CHASE_1 radial, CHASE_2 vertical | someone reorders `EGNChaseBeat` and every persisted ordinal silently addresses the wrong beat; and it records that **a third beat needs a header change**, which is the dependency the brief's premise runs into |

**All 8 assertions are chosen to be true at the shipped values.** Two facts are
defects (4 and, via its Finding, 1) and both are `TestFalse` **characterisation**
— deliberately green, with the number in an `AddInfo` line, because a red suite
is a suite nobody reads. The *same* defects fail loudly with a non-zero exit in
`gameplay_factory.py --preflight`. One instrument fails; the other documents.
That split is the sibling lanes' convention and it is load-bearing.

**No test was weakened to make it pass.** Two anchors in my own audit script
stopped matching while I was writing it and both were **real source facts I had
guessed** (`FallDeathHeight` is in the header not the `.cpp`;
`FSoundAttenuation`'s member is `Attenuation`, not `AttenuationSettings`, and
`FalloffDistance` is not on `FSoundAttenuationSettings` at all). Each was corrected
against the installed engine source, not against my memory.

**Not asserted here, and the reason for each:** that a navmesh baked (needs PIE);
that `Stalk` or `Charge` ever fire (only `Wander` has been observed — my file
claims nothing about runtime AI); that the level references the attenuation asset
(a `.umap` fact, and the "no consumer" half of test 3 is a script finding, named
in the test's own comment); any actor count or transform.

---

## PART 5 — `NEEDS-PHASE-B`

Executable without re-reading anything above. **Editor lane: one only.**

### 5a. Editor, PIE — ordered, and gated on build-green

| # | Do | Evidence that closes it |
|---|---|---|
| B1 | Kill → build → relaunch via `_staging/rebuild_and_launch.ps1`. **Do not hand-roll a UBT call** (AGENTS.md §2.3) | `Result: Succeeded` |
| B2 | Build with the 8 new tests. ⛔ **Strip the `.hold-lane` suffix first** — see the header note. The likely failure is a missing include or a wrong member path on `UReverbEffect` / `USoundAttenuation`, and both were pre-checked against the installed 5.8.3 headers (`Sound/ReverbEffect.h`, `Sound/SoundAttenuation.h:154,158,162,174` and the member `Attenuation` at `:410`) | `GameplayFactoryTests.cpp` builds; the paren/braces are machine-verified balanced (218/218, 22/22) |
| B3 | Full suite: `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"` | `Found 137` (129 + 8), **137 Success, 0 Fail**, `EXIT CODE: 0` |
| B4 | **Re-derive the baseline first.** The brief's §7 says 100/100. Measured from `_staging/testrun_wave_ccc.log:2565` this session: `Found 129`, **121 Success / 8 Fail**, `EXIT CODE: -1`. The 8 failures are all UI: `SpringsAreExactInDeltaTime`, 4× `Loading.Widget.*`, 3× `Menu.Widget.*`. **Not mine.** Do not expect 137 green; expect 129 green after B3 and 8 red unless the UI lane has landed | the same line |
| B5 | In PIE on `L_FactoryNight`, confirm `BP_Threat_C_0` is adopted: `[GNLog] threat nav projection threat='BP_Threat_C_0' ... moved=` must appear with a non-zero capsule half-height, and `[GNLog] threat state -> Wander` must follow | both lines in `Saved/Logs/` |
| B6 | Confirm the `NavModifierVolume` addition (P1) actually excludes geometry: `showdebug navigation` in PIE, or the level's bake log | a bake line naming `NavArea_Obstacle` |
| B7 | P0 requires a PIE decision, not a blind edit: play 3 minutes, decide `HearingRange` 4000 vs 7273 **and** `bChargeOnLoudNoise` on `BP_Threat_C_0`, record which | a note in the report with the observed Stalk/Charge counts |
| B8 | **Stalk and Charge are UNPROVEN.** If B7 produces a `[GNLog] threat state -> Stalk` or `-> Charge` line, that is the first runtime evidence either has ever had. **Record the line verbatim.** If neither appears, that is a finding of the same order as the retracted "he never moves" diagnosis and must be reported, not worked around | the lines, or their measured absence |

### 5b. Cross-lane dependencies — reported, not fixed

| # | Finding | Owner |
|---|---|---|
| C1 | **The art lane's factory v2 pass placed nothing.** `Saved/shots/factory_v2_report.txt`: `ART_PASS_FACTORY_V2 VERDICT: FAIL mode=DRY failures=1 … placement_rows=0` and `FAIL PLACEMENT is EMPTY -- a stage that places zero must fail loudly`. The brief's "67 placement rows preflighted" were **preflighted and never placed**. The level holds the wave-1 30 `SM_FacAAA_*` actors. **My §2.2 cover/safe-pocket design has no equipment to sit on until this lands** | art lane |
| C2 | `Content/Art/AC_Concrete002/M_Concrete002_Ground.uasset` is **modified and unstaged** in `git status` at session start. Not mine, not touched | whoever owns it — §9 says report, do not fix |
| C3 | The oil drum is on `WorldGridMaterial`. Confirmed at package level: `/Engine/EngineMaterials/WorldGridMaterial` **is** a name-table entry (index 192), and the level references exactly three project materials — `M_Concrete002`, `M_Concrete002_Ground`, `M_MetalPlates006` — for 45 meshes. My raycast/reverb design does not rely on it | material lane |
| C4 | `GNNight_Factory` currently has **no** `GNShotDirectorActor` and no `LevelSequence`, so `CS_02_Factory` has no host. §2.4's beat needs neither, so this is not a blocker — but the factory cannot play a cutscene today | cutscene lane |

### 5c. Measurements I could not take in Phase A, with the reason

| Wanted | Blocked by | Command that would close it |
|---|---|---|
| Does the factory navmesh bake, and is it one island? | Phase A forbids the editor; Recast data is built at load and is not in the package | PIE, `showdebug navigation`; or the island report pattern at `_staging/nav_island_report.txt` |
| Does `BP_Threat_C_0` sit on the navmesh, and is he inside the bounds? | actor transforms are in the export band; decoding them is not attempted and would be a guess | a `list_actors` roster in the editor lane |
| Where is the bay mouth, i.e. P2's `EscapeRadiusCm` 1800? | not measured; 1800 is a **proposal**, flagged as such in the patch | the PIE roster, then measure and correct |
| Is the walk's 2200 cm radius really `85.6 %` of the *playable* footprint or of the whole bounds? | the bounds include exterior props (poles at 1003.9 cm, a 6.5 m fire escape) | an interior-only measurement in the editor lane |
| Does `bChargeOnLoudNoise = false` behave as documented? | `[PROPOSED]` in the source; no PIE run has exercised it | B7/B8 |

---

## PART 6 — Provenance and honesty

**Every claim above carries a `file:line` re-derived this run, a byte offset
measured this run, or a quoted line from the installed 5.8.3 engine source.**
Nothing is inherited from `AGENTS.md`, `WAVE_BRIEF_2026-09-30.md`, the GDD, or
any sibling report. Where I disagree with a document I say so and give the
reason — `AGENTS.md` §4's "129 tests" is 129 *declared* with 121 passing, the
brief's §7 "100/100" predates the UI wave, `Brush0` exists contrary to one prior
claim, and `GNThreat.h:69-76` nominates the park for `bChargeOnLoudNoise` where I
argue for the factory.

**Three mistakes I made and corrected inside my own instrument**, recorded
because each would have shipped as a fact or as a broken build:

1. The first `LEVEL_REQS` asserted on actor **labels**, which are `FString` and
   can never be in a name table. It reported six critical failures that do not
   exist. Corrected to class tokens, and the label trap is now measured every
   run.
2. The first `MUST_BE_ABSENT` list flagged `Default__BP_Threat_C` and
   `RecastNavMesh` as "second owner" conflicts. Both are *correct* in a healthy
   package — one is a Blueprint CDO, one is the nav data's class name. A check
   that fires on a correct package teaches the reader to ignore the section, so
   both rows were removed rather than reworded, and the check they were pretending
   to be (a second *instance*) is a NEEDS-PHASE-B item, because the name table
   provably cannot count instances.
3. **The test file had a real syntax error that three hand-rolled checkers
   disagreed about.** One `FactoryFinding` call takes no varargs, so
   `FString::Printf(TEXT("..."))` needs `)))` and I wrote `));` — a genuinely
   unclosed paren, and the file would not have compiled in Phase B. It was found
   by writing a two-pass checker (blank comments and strings in place, then count
   raw characters) **and validating that checker against a known-good committed
   sibling**, which is the only reason it was trusted over the three state
   machines that gave a false all-clear. Now `(` 218 / `)` 218, `{` 22 / `}` 22,
   8 declared macros / 8 `RunTest` bodies, all paired, all returning `true`.
   **The lesson is the one I keep having to relearn: a checker that has never
   been run against something known-good is not evidence.**

**Not done, stated plainly:** no editor, no UBT, no PIE. No `.umap` written, no
`Content/**` touched, `BP_Threat.uasset` untouched and verified byte-identical to
HEAD (`git hash-object` = `7bd205412d547ce6266745ec2ebda8a0826e65cc` =
`git rev-parse HEAD:…`). No `GNThreat.*`, `GNGameUserSettings.*`, `GNCharacter.*`
or `GNVoiceSubsystem.*` edit. **No commit** (WAVE_BRIEF §9). Files I created: this
report, `_staging/build/gameplay_factory.py`,
`Source/GrandpaNight/Tests/GameplayFactoryTests.cpp` (now
`.cpp.hold-lane`), and the script's two report outputs under `_staging/build/`.

**Also not done, and it matters:** the test file has **never been compiled.** I
found MSVC 14.44.35207 on this machine and attempted a `/Zs` syntax-only parse,
but the UE headers require the full UBT define and include environment
(`UBT_COMPILED_PLATFORM`, the platform pre-setup header, and a long chain of
`Build.h` required defines) and I stopped rather than spend the budget
hand-assembling a build environment. What I have instead is a **structural**
check — balanced delimiters, paired macro/body, every member path traced to a
declaration in the installed engine headers — and **`UNVERIFIED` for
compilation itself.** That is a real gap and Phase B item B2 is where it closes.
