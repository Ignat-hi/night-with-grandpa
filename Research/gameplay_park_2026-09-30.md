# GAMEPLAY PASS — `L_ParkNight` (Phase 1, «Чёрный пруд»)

**Lane:** gameplay, AAA. **Phase A** — no editor, no UBT, no `.umap` touched.
**Author:** 2026-09-30. **Read first:** `Research/WAVE_BRIEF_2026-09-30.md`.

**Deliverables in this lane**

| File | What it is |
|---|---|
| `Source/GrandpaNight/Tests/GameplayParkTests.cpp` | 12 new automation tests, 1164 lines, world-free |
| `_staging/build/gameplay_park.py` | preflight + patch emitter, 8 stages, exits 1 on 7 measured defects |
| `_staging/build/gameplay_park_plan.json` | every derived number, machine-readable |
| `_staging/build/gameplay_park_patch.txt` | the values Phase B authors by hand, by block |
| this file | the report and the patch proposals |

`GNThreat.h` / `GNThreat.cpp` were **not edited**, as instructed. Every proposed
change to them is in §4 as a patch proposal with an insertion point.

---

## 1. WHAT THIS LEVEL ACTUALLY HAS TODAY

The brief asks me to separate *exists in C++* from *wired in this level*. Those
are different claims and conflating them is this project's habit, so this
section is a table and not a narrative.

### 1.1 Exists in C++, and is level-agnostic

Everything in `AGNThreat` is level-agnostic: it reads no level name, no
`EGNSceneId`, and no per-level data table. The antagonist does not know which
level he is in. That is the single most important structural fact about this
lane and it is measured, not inferred — see §1.4.

| Behaviour | Where | Value today | Works? |
|---|---|---|---|
| Hearing is the only sense | `GNThreat.cpp:586-597` — `UAISenseConfig_Hearing`, `SetDominantSense(UAISense_Hearing::StaticClass())`, no sight config | — | ✅ correct, `GDD.md:31` |
| `HearingRange` is the cap | `GNThreat.cpp:592` `HearingConfig->HearingRange = HearingRange;` (reads the member) | 4000 cm, `GNThreat.h:98` | ✅ live |
| Stimulus memory | `GNThreat.cpp:593` `SetMaxAge(4.0f)` | 4.0 s | ✅ |
| Capsule | `GNThreat.cpp:582` `InitCapsuleSize(44.0f, 96.0f)` | R44 / H192 | ✅ matches the authored nav agent |
| Loudness → state | `GNThreat.cpp:1284` `LastNoiseLoudness = Stimulus.Strength;` then `:1293-1295` gates on the two thresholds | 0.3 / 0.75, `GNThreat.h:51`/`:67` | ✅ **the loudness wire is DONE** |
| `bHasNoiseLocation` replaces `IsZero()` | `GNThreat.cpp:1286`, `:1653`, `:1665`; declared `GNThreat.h:356` | — | ✅ the world-origin safe spot is closed |
| Wander samples + projects | `GNThreat.cpp:1440-1456` | box ±`WanderRadius` around `SpawnAnchor`, then `GNProjectMoveDestination` | ✅ |
| One move request per leg | `GNThreat.cpp:1369-1370` `bMoveIdle` guard, hoisted for all four moving states | — | ✅ **GAMEPLAY_LOOP §4.2(a) is FIXED** — its line refs are stale |
| Proximity kill is state-gated | `GNThreat.cpp:1633-1643` `bCanKillByProximity` = Wander ∥ Stalk ∥ Charge | `AttackDistance` 220 cm, `GNThreat.h:102` | ✅ **§4.2(b) is FIXED** — you cannot die to the beam that saved you |
| Flashlight dilemma | `GNThreat.cpp:1581-1626` | 3D cone, dot > 0.925, `Dist < 2400`; lethal ≤ 900 cm; scare at 1.2 s | ✅ |
| Retreat ladder | `GNThreat.cpp:1533-1565` `{1.0, 0.5, 0.25} × RetreatDistance`, reject if the projection moved > `RetreatNavSnapRadius`; **issue nothing** if all three fail | 2400 cm / 200 cm | ✅ **§4.2 BUG-T2 is FIXED** |
| Death routed through the player | `GNThreat.cpp:1074-1081` `Player->TriggerDeath()` then `GM->NotifyPlayerDied()` | — | ✅ **GAMEPLAY_LOOP §8.1 is FIXED** — `GNCharacter::TriggerDeath` is no longer dead code |
| Voice cues | `GNThreat.cpp:950-996` | Stalk→`Grandpa02`, Charge→`Grandpa03`, Attack→`Grandpa08`, Retreat→`Grandpa06` | ✅ |
| **Wander is silent** | `GNThreat.cpp:984-986` `case Wander: default: return;` | — | ✅ by design, and it is a park problem — §3.4 |
| Ambience mix keyed on his state | `GNAudioDirector.cpp:532-627` `BuildStateMix(EGNThreatAudioState, FGNStateMix&)` | 5 rows | ✅ works, ❌ wrong level content — §3.5 |
| Proximity tier | `GrandpaNightGameMode.cpp:1741-1761`, thresholds 1200 / 3600 cm (`.h:533`, `.h:536`) | — | ✅ computed, and **no consumer** — §3.6 |
| Chase beat table | `GrandpaNightGameMode.cpp:131-150` | CHASE_1 @1.0 h / 20 s / 6000 cm; CHASE_2 @3.0 h / 26 s / 1960 cm vertical | ✅ runs, ❌ wrong gate for this level — §3.3 |

### 1.2 Exists in C++, and is *this level's* content

| Fact | Where | Value |
|---|---|---|
| Walled interior | `art_pass_park_v2_plan.txt:115` | X[-1760..1760] Y[-1110..1460] cm = **35.2 × 25.7 m**, diagonal 43.6 m |
| Ground mesh | `art_pass_park_v2_plan.txt:117` | 120 × 120 m |
| `BP_Threat_C_0` | `art_pass_park_v2.py:253` and `:163` | **(-2500, 1500, 116)** |
| `PlayerStart_0` | `art_pass_park_v2.py:251` | (2100, -2100) |
| `TargetPoint_0` | `art_pass_park_v2.py:252` | (-2100, -2100) |
| Plaza / carousel / gazebo / statue | `art_pass_park_v2.py:145-147`, keep-out 560 cm at `:247` | all at **(0, 0, 0)** |
| Walk corridors | `art_pass_park_v2_plan.txt:83-87` | start→gate 2305 cm, gate→plaza 1150 cm, plaza→N 1310 cm, plaza→W/E 1610 cm each |

### 1.3 Exists in C++, and is **NOT** wired into this level

This is the list that matters.

| # | What is missing | Evidence | Consequence in this level |
|---|---|---|---|
| **C1** | **The win gate.** No `bClockAwardsWin`, no `AwardNightSurvived()` — 0 lines each in the module. The win is `GrandpaNightGameMode.cpp:950-961`: `if (CurrentGameHour >= 6.0f) ResolveWin(FName(TEXT("dawn_timer")))`, and that is `ResolveWin`'s only caller. | grep over the module, 0 hits; `:950`, `:960` | **Six minutes of standing still wins the park.** `GDD.md:34` and `GDD.md:50` both say the park is won by reaching the entrance, *«любое время»* — any time. |
| **B1-B3** | **The antagonist's spawn is outside the wall.** | `art_pass_park_v2.py:253` X=-2500 against a west inner face at -1760 | 741 cm (7.41 m) outside. See §3.2. |
| **B5** | **CHASE_1's success gate is the factory's.** | `GrandpaNightGameMode.cpp:139` `Yard.EscapeRadiusCm = 6000.0f;`, derived in the comment at `:96-97` as "roughly the yard's long axis to the factory gates" | 6000 cm vs this level's 4358 cm diagonal. The gate is 1.38× the level. |
| **D1** | **The park loses its own ambience when he notices you.** | `GNAudioDirector.cpp:576-583` — the Stalk row replaces `Park_Ambience` with `Rain_Bed_Medium` + `Factory_RoomTone` | `Factory_RoomTone` plays in Stalk, Charge, Attack **and** Retreat. Verified by parsing the table, not by eye. |
| **E1** | **Cover and hold-breath do not exist.** | 0 hits for 14 identifiers across `GNCharacter.h`/`.cpp`, against a positive control of 8/8 known input actions | `GDD.md:34` names four pieces of cover *in this level*; `GDD.md:49` describes the air gauge. |
| — | **No per-level pacing at all.** The five state durations are hard-coded literals in `TransitionCheck`: `16.0f` (`:1649`), `14.0f` (`:1658`), `2.0f` (`:1663`), `3.0f` (`:1664`), `12.0f` (`:1681`). None is a `UPROPERTY`. | read by the preflight, 5 of 5 found | A level cannot be paced differently from the factory. This is why §4's P2 is a five-line change and not a redesign. |
| — | **No positional audio.** `UGNAudioDirector::FootstepFalloffCm` is one scalar, `GNAudioDirector.h:782`, 800 cm, for every spatial source in every level. `BuildStateMix` takes no position. | — | A park, a factory hall and a tower deck attenuate identically. |
| — | **No rain, no puddles.** `GDD.md:47`'s signature mechanic needs a threshold that can *drop*; both thresholds are now live, but nothing can move them. | `GNThreat.cpp:1293-1295` reads them; nothing writes them per-zone | §4 P4. |

### 1.4 The seam: `EGNSceneId` is declared and never used

`EGNSceneId` (`GNGameTypes.h:27-33`) is the only per-level identity type in the
module. Grepped across every `.h` and `.cpp` in `Source/GrandpaNight`, it
returns **exactly one hit: the declaration itself.** The preflight reproduces
this at stage 3 and prints a warning if it ever stops being true.

That is two things at once: a dead-code violation (`AGENTS.md` §2.6, "no dead
code") and the exact seam a per-level pass needs. Three sibling lanes are
proposing per-level pacing for the other three levels against the same gap.
**The correct move is one owner, one mechanism, not four patches** — §4 P2.

---

## 2. WHAT I DID *NOT* FIND, and what that means

Recorded because a report that only lists defects reads as though nothing was
checked.

- **Stalk and Charge are still UNPROVEN at runtime.** Only `Wander` has ever
  been observed (`AGENTS.md` §4). Every state-duration figure in this report is
  *read from source*, and reading it is not the same as having watched it
  happen. I have not upgraded any of it to "working".
- **`HearingRange = 7273` is not applied.** `GNThreat.h:93-98` defers it
  explicitly ("Do not fold the two") and I have not touched it. §4 P3.
- **The navmesh is not re-litigated.** The park bake is healthy per the brief
  (441/441 on-mesh, 840/840 adjacency, `ISLANDS=1`). My patrol finding is about
  *where he is*, not whether the floor exists under him. The one navmesh
  question this lane raises is whether the proposed spawn is on the mesh —
  `NEEDS-PHASE-B`.
- **The test count is not re-derived, and the tree moved under this report.**
  `_staging/testrun_full_100.log` says `Found 100 automation tests based on
  'GrandpaNight+NightWithGrandpa'` at `:2565` and `EXIT CODE: 0` at `:4361`, and
  my own count of that file's lines gives 100 `Result={Success}` and 0 fail. But
  a count of `IMPLEMENT_SIMPLE_AUTOMATION_TEST` in source is now **167**, not
  100 — the four gameplay lanes of this wave alone contributed 38 (park 12,
  factory 8, tower 9, home 9), and `GNLoadingScreenTests.cpp` /
  `GNMenuWidgetTests.cpp` were still being written at 23:08-23:09. Per
  `WAVE_BRIEF` §7 the engine's `Found N` is the count, so **the current
  authoritative number is UNVERIFIED until Phase B runs the suite.** My 12 tests
  are inside that number and I have not tried to predict it.
- **The brief spells the far-tools test file `GNFarToolsTests.cpp`; the file on
  disk is `GNFearToolsTests.cpp`** (with `ear`). 77 594 B, last written
  28.09 15:35. Worth knowing before someone greps for it and reports it
  missing — which is the same shape of error as everything else in §2.
- **There is no `GNFarTools` or `GNTerminal` class.** Those are prefixes of
  *test* names (`NightWithGrandpa.GNFearTools.*`, `NightWithGrandpa.GNTerminal.*`)
  and a test file, not gameplay systems. `GNTerminalStateName` is a static
  member of `AGrandpaNightGameMode` (`GrandpaNightGameMode.h:810`,
  deliberately named one letter away from the file-static helper at
  `GrandpaNightGameMode.cpp:36` so name lookup inside a member function does not
  shadow it). Neither is a seam for a per-level pass, and I did not treat them
  as one.

---

## 3. THE DESIGN, WITH THE ACOUSTIC REASONING STATED

### 3.1 The park's acoustic premise, measured

UE's hearing is **linear in loudness**, not a falloff curve
(`AISense_Hearing` tests `DistToSoundSquared > HearingRangeSq * Square(Loudness)`
and refuses). So audible radius is exactly `HearingRange × loudness`. Per-event
`MaxRange` is tested second in an `else if` and nothing in this project sets
one, so it never narrows that.

Against the park's **2570 cm short axis**:

| Gait | Loudness | Heard to | % short axis | % diagonal | Class |
|---|---|---|---|---|---|
| crouch | 0.2475 | 990 cm | 38.5 % | 22.7 % | below STALK |
| **walk** | **0.55** | **2200 cm** | **85.6 %** | **50.5 %** | STALK |
| landing | 0.90 | 3600 cm | 140 % | 82.6 % | CHARGE |
| sprint | 1.65 | 6600 cm | **257 %** | 151 % | CHARGE |

Three consequences, and they are the design:

1. **An ordinary walking step is heard from almost anywhere in this level.**
   85.6 % of the short axis. The park's premise breaks if `HearingRange` drops
   below **3738** — a 7 % cut that no log line would ever report. That is the
   number to protect, and it is now a test.
2. **The open park carries sound further than the factory does in practice**,
   and this is a *deliberate advantage turned into a hazard*, not an accident.
   `GDD.md:31` gives the mechanism: the wet air carries footsteps "like a drum".
   There is no roof and no machinery between the two of them. The factory's
   walls and racks are the reason Phase 2 can be quieter than Phase 1, and the
   park has nothing. **The park should therefore be the loudest level in the
   game and the one where the player is most afraid to move** — and today it is
   not, because the antagonist is not *in* the park (§3.2).
3. **Crouching is LOCAL, not silent.** It buys 38.5 % of the short axis and
   22.7 % of the diagonal. `GDD.md:47`'s «тихо двигайся» is a proximity tool.
   The level must supply the rest through cover — and cover does not exist (E1).
   **This is the single most important coupling in the report: the acoustic
   design and the missing cover are one defect, not two.**

### 3.2 The antagonist is not in his own level

`BP_Threat_C_0` is at **(-2500, 1500)**. The west inner wall face is at
X = **-1760**. He is **741 cm outside the park.** His `WanderRadius` is 1800 cm
(`GNThreat.h:42`).

| From his spawn to | Distance | vs the 1800 cm disc |
|---|---|---|
| nearest point **inside** the wall | 741 cm | inside |
| **the plaza (0,0)** — the level's centre | 2915 cm | **outside by 1115 cm** |
| **the objective** (-2100,-2100) | 3622 cm | **outside by 1822 cm** |
| `PlayerStart` (2100,-2100) | 5841 cm | outside by 4041 cm |

The disc penetrates the walled interior by 1059 cm and covers at most **27.6 %**
of it — all of it the **north-west corner**. And because `Wander` samples a box
of ±`WanderRadius` and then *projects* each sample onto the navmesh
(`GNThreat.cpp:1440-1456`), the effective patch is the disc **intersected with
the walkable world**; 27.6 % is an upper bound and the truth is smaller.

Three things follow:

- **He does not patrol the middle of his own level.** The carousel and gazebo —
  the only place in the park with a 560 cm no-plant keep-out
  (`art_pass_park_v2.py:247`), and the location `GDD.md:26` builds the whole
  opening on ("пока в парке напротив не начинает скрипеть мокрая детская
  карусель — в такт шагам, которых не видно") — is 11.2 m outside his patrol.
- **The objective is never patrolled.** The thing the player walks toward for
  six minutes is 18.2 m outside his disc.
- **The player starts 58.4 m away**, so the first hour of the night is a walk
  toward a threat that is not walking toward you.

**The fix is a level edit, not a code change**, and it is the highest-yield
single change available in this level. §4 P3, block 1.

### 3.3 The chase beat's gate belongs to another level

`GrandpaNightGameMode.cpp:139` sets `Yard.EscapeRadiusCm = 6000.0f`, and the
comment at `:96-97` derives it: *"escape 6000 cm = 60 m from the beat origin,
roughly the yard's long axis to the factory gates."* The park's walled interior
diagonal is **4358 cm**. The gate is **1.38× the level**.

Two other facts make this worse rather than better:

- `StartChaseBeat` refills stamina to the full pool
  (`GrandpaNightGameMode.cpp:1486-1487`), so the beat's reachability is
  `GNChaseTests.cpp:1295`'s number — **winnable with 80 cm of slack**, which
  that suite already reports as a finding. I reproduced the arithmetic
  independently and got the same 80 cm; it is a real, already-known tightness,
  and I am not re-reporting it as new.
- The park's only beat row is CHASE_1, at hour 1.0 — **60 s into a 360 s night**.

Retiring it in the park contradicts `GAMEPLAY_LOOP.md` §2.1, which places
CHASE_1 in Phase 1. **That is a design decision and it is the owner's, not this
lane's.** Flagged, with the mechanism spelled out (`GrandpaNightGameMode.cpp:1425-1431`
already honours a negative `TriggerGameHour` as "retired by the level"), not
decided.

### 3.4 The park has the least sound where it needs the most

`PlayStateVoiceCue` returns without speaking in `Wander`
(`GNThreat.cpp:984-986` — `case Wander: default: return;`). And `Wander` is
the only state ever observed at runtime.

So in the level where sound carries furthest, the only state the player will
actually see is the one with **no audio cue of its own**: no voice, and
`BuildStateMix`'s Wander row is `Park_Ambience` + `Wind_Bed_Low` with **no
stinger** (`GNAudioDirector.cpp:567-574`). The only information channel the GDD
promises — "his wet boot-steps resolve into a bearing" (`GDD.md:46`) — has to be
carried entirely by `UGNAudioDirector`'s spatial Endo bus, whose falloff is one
scalar for every level (`GNAudioDirector.h:782`).

**Design position:** the park should get its *own* wander tell, and it should be
positional, not a stinger. A stinger is a narrative cue; footfalls on a spatial
bus are information. That is §4 P5, and it is the one proposal here that needs
an asset rather than only code.

### 3.5 The mix is a narrative cue wearing an acoustic label

`BuildStateMix(EGNThreatAudioState, FGNStateMix&)` takes the **state** and
nothing else. There is no position argument, no level argument, no zone lookup.
The parsed table, straight from `GNAudioDirector.cpp:567-622`:

| State | Ch0 | Ch1 | Ch2 | Stinger |
|---|---|---|---|---|
| Wander | Park_Ambience −6 | Wind_Bed_Low −9 | — | — |
| Stalk | Rain_Bed_Medium −5 | Wind_Bed_Low −6 | **Factory_RoomTone** −12 | Approach |
| Charge | Rain_Bed_Heavy −3 | Wind_Bed_Gusty −5 | **Factory_RoomTone** −14 | Whisper |
| Attack | Rain_Bed_Heavy 0 | Wind_Bed_Gusty −2 | **Factory_RoomTone** −12 | Jumpscare |
| Retreat | Park_Ambience −8 | Wind_Bed_Low −12 | **Factory_RoomTone** −8 | — |

`Park_Ambience` carries the park in **two of five** states. The other three put
a **factory interior room tone** in the park, and `GNAudioDirector.cpp:576-583`
narrates it as *"the world gets a little more enclosed before he is visible."*
That is right for `L_FactoryNight` and wrong here: it sells a room that does not
exist, in a level whose whole acoustic identity is that there is no room.

⚠ **Cross-lane dependency, and it is a hard one.**
`GNAudioDirectorTests.cpp:532-546` hard-codes this exact table in
`GExpectedMix[5]`, clip ids and gains, for all five states. **Any per-level
change to `BuildStateMix` breaks the `GrandpaNight.Audio.*` suite until that
table is updated in the same commit.** §4 P5 lists the exact edit.

### 3.6 Two things that are computed and thrown away

- `GetProximityTier()` (`GrandpaNightGameMode.cpp:1741-1761`) resolves Far/Near/
  Close at 1200/3600 cm and fires `OnProximityTierChanged` on a change. Nothing
  consumes it — the HUD is forbidden from surfacing a distance readout
  (`GNSubtitleWidget.h:40-42`, `GNUIStatics.h:31`), which is the *right* call
  and leaves the tier as a genuinely unused seam. Not a defect; a note, so
  nobody re-derives it.
- `GNSceneId` — §1.4.

### 3.7 The loudest verb is locked for 94 % of the night

`SetChaseGateOpen` is "THE ONLY WRITER of `bChaseGateOpen`"
(`GNCharacter.h:432-449`) and is deliberately not a `UFUNCTION`. Grepped across
the module, its only two **production** callers are
`GrandpaNightGameMode.cpp:1492` (open) and `:1542` (close). The sprint gate is
`GNCharacter.cpp:473-478`.

So sprinting is *structurally impossible* outside a chase beat — correct, and
`GDD.md:166` asks for exactly that. But the consequence for **this** level is
that a sprint (1.65, audible to 6600 cm = **257 % of the park's short axis**)
is reachable for **20 s of a 360 s night: 5.6 %.**

`GDD.md:47` says «Бег (Shift) — на 120 м, почти самоубийство» — almost suicide.
In the opening level, the lesson that sprinting is fatal is available for less
than a tenth of the night, and the ladder a player can actually climb is crouch
and walk. A park that carries sound further than a factory, in which the
loudest sound is almost unavailable, is a **two-rung ladder with a locked top
rung.** That is a defect, and it is a design defect rather than a tuning one.

---

## 4. PATCH PROPOSALS

**None of these is applied.** Every insertion point is a line I read this
session, and every one names the file it wants so the Phase-B owner can claim
it. The file list is at §4.6.

### P1 — the per-level win gate *(the highest-value code change)*

**Files:** `GrandpaNightGameMode.h`, `GrandpaNightGameMode.cpp`
**Owner claim needed:** both. **Risk:** low. **Touches no other lane's file.**

`GrandpaNightGameMode.h`, in the **public** block, immediately after
`RealSecondsPerGameHour` at `:327`:

```cpp
	/** False in levels where the clock is atmosphere, not the win condition.
	 *  GDD.md:50: «фаза 1 — дойти до подъезда (любое время)» - Phase 1 is won by
	 *  reaching the entrance, ANY TIME, so the clock is explicitly not the gate.
	 *  Phase 2 is the only level where 6:00 is the win. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Night")
	bool bClockAwardsWin = true;

	/** Called by level content to win the night outright - the entrance door in
	 *  Phase 1 (GDD.md:34), the drying-shop window in Phase 3, the CHASE_1 gate.
	 *  Does nothing once the night has a result. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Night")
	void AwardNightSurvived();
```

`GrandpaNightGameMode.cpp`, **replace the condition at `:950`**:

```cpp
	if (bClockAwardsWin && CurrentGameHour >= 6.0f)
	{
		ResolveWin(FName(TEXT("dawn_timer")));
	}
```

`GrandpaNightGameMode.cpp`, **insert between `:1166` and `:1168`** — that is,
after `ResolveWin`'s closing brace (`:1166`) and before `ResolveLose` (`:1168`):

```cpp
void AGrandpaNightGameMode::AwardNightSurvived()
{
	if (bNightOver)
	{
		return;
	}
	ResolveWin(FName(TEXT("level_objective")));
}
```

**Three things this must NOT do**, and they are load-bearing:

1. **Do not gate `OnGameHourPassed`.** It must keep firing in Phase 1 —
   `L_HomeDawn`'s dawn track rides on it. Gate the *win*, not the hour callback.
2. **Do not call `FinishNight` directly.** `ResolveWin` is the audited path; it
   latches `bNightOver`, sets `TerminalState` *before* `FinishNight`, refuses
   when a death beat is in progress, and writes the one `state=Win` line the
   whole terminal audit reads. Bypassing it loses all four.
3. **Do not add a new terminal state.** `Win` already exists and is terminal.

⚠ **Test dependency that must be paid in the same commit.**
`GNTerminalStateTests.cpp:1993` — `DawnTimerIsTimeBasedAndWinsExactlyOnce` —
asserts the dawn timer wins. It sets no `bClockAwardsWin`, so with the default
`true` it still passes; but if the park's GameMode Blueprint sets it to `false`
the CDO-based tests are unaffected while a *level-driven* run is not. Read that
test before changing the default. `GNTerminalStateTests.cpp:1993` is the exact
line; do not take this from the report, read it.

### P2 — per-level pacing, by making five literals into properties

**File:** `GNThreat.h` only. **No `.cpp` change is required if the members are
`EditAnywhere` and the literals are replaced in place.**
**⚠ This is the shared file. It is the highest-collision edit in the wave.**

`GNThreat.h`, in the **public** block, after `StalkAcceptanceRadius` at `:60`:

```cpp
	/** Seconds in Wander before he forgets the last noise and drifts. Was the
	 *  literal 16.0f at GNThreat.cpp:1649. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float WanderForgetSeconds = 16.0f;

	/** Seconds in Stalk before he gives up and returns to Wander. Literal 14.0f
	 *  at GNThreat.cpp:1658. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float StalkColdSeconds = 14.0f;

	/** Seconds of Stalk before a charge is permitted. Literal 2.0f at :1663. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float StalkCommitSeconds = 2.0f;

	/** Silence, in seconds, after the last noise before Stalk may commit.
	 *  Literal 3.0f at :1664. MUST stay below the hearing MaxAge of 4.0 s
	 *  (GNThreat.cpp:593) or a continuous emitter never reads as silence. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float StalkSilenceSeconds = 3.0f;

	/** Seconds in Charge before he gives up and returns to Wander. Literal
	 *  12.0f at :1681. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float ChargeGiveUpSeconds = 12.0f;
```

`GNThreat.cpp`, five substitutions inside `TransitionCheck` — `:1649` `16.0f` →
`WanderForgetSeconds`; `:1658` `14.0f` → `StalkColdSeconds`; `:1663` `2.0f` →
`StalkCommitSeconds`; `:1664` `3.0f` → `StalkSilenceSeconds`; `:1681` `12.0f` →
`ChargeGiveUpSeconds`.

**Defaults reproduce today's behaviour exactly**, so this is a zero-delta
promotion: a phase where nothing changes but a level *can* now be retuned. That
ordering is the point — it matches what `GAMEPLAY_LOOP.md` §3.4 step 1 did for
`HearingRange`, and the same rule applies: **do not fold a promotion and a
retune into one commit.**

### P3 — the per-level values, authored in the editor, not in C++

**Files:** `BP_Threat` in `L_ParkNight`; the level's GameMode Blueprint.
Full detail in `_staging/build/gameplay_park_patch.txt`. The headline:

| What | From | To | Why |
|---|---|---|---|
| `BP_Threat_C_0` transform | (-2500, 1500, 116) | **(-1400, 600)** | inside the wall; 10.6 m from the plaza, so the existing 1800 cm disc reaches the level's centre instead of stopping 11.2 m short |
| `WanderRadius` | 1800 | 1800 (unchanged) | the disc is in the wrong *place*, not the wrong *size* |
| `StalkAcceptanceRadius` | 440 | **260** | 440 cm is a third of the park's short axis; "stop short and listen" should land him near, not in the middle |
| `HearingRange` on `BP_Threat` | 4000 | **7273** *separately* | `GDD.md:47`'s exact 40 m / 120 m. **Do not fold with P2.** At 7273 a walk reaches 156 % of the short axis — the park stops being coverable, and that is a PIE measurement, not a calculation. |
| GameMode `bClockAwardsWin` | — | **false** | needs P1 first |
| `ChaseBeatRules[0]` | 6000 cm | *undecided* | see §3.3 — a design call |

⚠ **The proposed spawn must be confirmed on the navmesh before sign-off.** The
park bake is healthy per the brief, but a specific coordinate inside the
envelope is a different claim from "the park has a navmesh". `NEEDS-PHASE-B`.

### P4 — the rain and the puddles *(`GDD.md:47`'s signature mechanic)*

**File:** `GNThreat.h` + a new `UFUNCTION` in `GrandpaNightGameMode.h`.
**Deliberately NOT authored here** — this is the one proposal that needs a
second lane's design, and the brief's own rule is that a mechanic is not done
until it is measured.

The seam exists: both thresholds are live and read at `GNThreat.cpp:1293-1295`.
What is missing is anything that can *move* them. Two mechanisms, and they are
different mechanisms:

- **Rain masks** — a **global** difficulty reducer. Needs a per-frame scalar on
  the GameMode that `OnPerceptionUpdated` multiplies into
  `StalkHearingThreshold` and `ChargeHearingThreshold`. **No rain actor is
  required** for the masking half — only a number that changes over the night,
  and the night clock already exists. This is the cheap 80 % and it can be done
  without a new asset.
- **Puddles ring** — a **local** aggro spike on the *emitter's* side. Needs a
  puddle volume that raises the player's emitted loudness, which is a different
  code path entirely (`AGNCharacter::EmitFootstepNoise`, `GNCharacter.cpp:1551`).
  This one touches a protected file and is out of this lane's reach.

`HearingRange` stays a single scalar. A *per-zone* hearing multiplier is the
right long-term shape and it is a much larger change; it is **not** proposed
here because nothing in the current build can host it.

### P5 — a park that sounds like a park *(blocked on a cross-lane dependency)*

**Files:** `GNAudioDirector.h`/`.cpp` **and** `GNAudioDirectorTests.cpp:532-546`.

Two separable pieces:

1. **Stop the factory leaking into the park.** The cheapest correct version is
   *not* a per-level mix — it is to give `FGNStateMix`'s third channel a
   level-appropriate bed. But `BuildStateMix` has no level parameter, so
   **there is nowhere to put a per-level choice without adding one.** That is the
   real blocker, and it is a shared-file change.
2. **Give `Wander` a positional tell.** §3.4. Needs an asset, not just code.

⚠ **This proposal must not be executed by one lane alone.**
`GNAudioDirectorTests.cpp:532-546` hard-codes the whole table in
`GExpectedMix[5]` — clip ids *and* gains, for all five states, cross-checked
against the `[GNLog] MIXER` line by `GrandpaNight.Audio.MixerStateDump`. Editing
`BuildStateMix` without editing that array in the same commit turns five green
tests red. **Whoever claims P5 claims both files, together.**

---

## 5. TESTS ADDED

`Source/GrandpaNight/Tests/GameplayParkTests.cpp` — 12 tests under
`NightWithGrandpa.GameplayPark.*`, which is inside the
`GrandpaNight+NightWithGrandpa` prefix the project runs. All are **world-free**:
they read class defaults through `GetDefault<>()` and compare them against the
level's measured constants, so they cannot skip and cannot be satisfied by a
level that overrode the design.

**Deliberately not duplicated** — the sibling suites own these and I did not
re-assert them: the noise ladder against the thresholds
(`GNChaseTests.cpp:44-48`), the absolute hearing radii
(`GNChaseTests.cpp:696-701`), beats fitting in the night
(`GNChaseTests.cpp:1210-1213`), chase-gate reachability
(`GNChaseTests.cpp:1295`), the battery bands and the dying-light noise
(`GNFearToolsTests.cpp:757`, `:914`, `:1409`), the per-state mix table
(`GNAudioDirectorTests.cpp:532-546`).

12 tests, verified against the file this session:

| # | Test (`NightWithGrandpa.GameplayPark.…`) | Line | Asserts | The failure it catches |
|---|---|---|---|---|
| 1 | `Acoustics.WalkIsHeardAcrossMostOfTheShortAxis` | `:265` | walk radius ≥ 80 % of the short axis | `HearingRange` cut below 3738 — a 7 % change that turns the park into a stroll and logs nothing |
| 2 | `Acoustics.SprintOutrangesTheWholePark` | `:333` | sprint radius > park diagonal | sprinting becoming a park-local decision, deleting `GDD.md:47`'s «почти самоубийство» from this level |
| 3 | `Acoustics.CrouchIsLocalNotSilent` | `:388` | crouch radius ∈ (0, short axis) | a "quiet park" fiction — the report of crouch as *silent* when it buys 38.5 % of the axis |
| 4 | `Threat.PatrolDiscMissesThePlazaAndTheObjective` | `:463` | **TestFalse** ×2, plus the spawn is outside | a silent spawn or `WanderRadius` move with no one re-deriving the level consequence |
| 5 | `Threat.ChargeOutrunsAFullStaminaSprint` | `:576` | ladder strictly increasing; charge > player sprint | him becoming slower than the player, which silently deletes every chase |
| 6 | `Threat.PatrolPatchMustContainHisOwnStalkGoal` | `:632` | `WanderRadius > StalkAcceptanceRadius` | `Wander` becoming a wander around a *moving* anchor |
| 7 | `Dilemma.ShellIsLethalInsideAndScareOutside` | `:696` | `AttackDistance < Lethal < Beam`; band ≥ 800 cm; scare ≥ 0.5 s | the three ranges reordered, which rewrites the game from one Details-panel edit |
| 8 | `Dilemma.GameplayConeIsWiderThanTheVisibleCone` | `:779` | `acos(dot) ≥ 13.5°` and ≤ 45° | the gameplay cone tightened below the visible spot, which `GNThreat.h:108-112` promises in writing never happens |
| 9 | `Night.TheObjectiveIsATenthOfTheNightSoTheClockCannotBeIt` | `:845` | objective ≤ 10 % of the night | the night compressed until the clock starts to matter — the moment the park needs its gate |
| 10 | `Noise.SprintIsReachableOnlyInsideAChaseBeat` | `:941` | live beat seconds ≤ 10 % of the night | the top of the noise ladder being locked away, which is §3.7 |
| 11 | `Scene.SceneIdOrdinalsAreStable` | `:1029` | ParkNight 0, FactoryNight 1, TowerNight 2, HomeDawn 3, pairwise distinct | an enum reorder silently addressing the wrong level the moment P2 lands and three lanes start switching on it |
| 12 | `Noise.FootstepCadenceIsHumanAtEveryGait` | `:1095` | walk 0.25–0.75 s/step; sprint faster and ≥ 0.15 s | `FootstepIntervalDistance` retuned into a machine gun — in a game where the antagonist hunts by sound, the footstep *is* the instrument panel |

### 5.1 Why nothing here fails today, and why that is a decision

Tests 4 and 9 record the two headline defects as **characterisation**:
`TestFalse` plus an `AddInfo` line naming the number. They are true today and
they are the reason the level needs a pass at all.

- If the level is fixed, **they go red — and that is correct.** It forces
  whoever fixed it to update the finding and this report rather than
  silently invalidating them.
- If instead they asserted the *desired* behaviour, they would ship red into a
  suite whose entire value is that it is 100/100 green, and a red suite is a
  suite nobody reads. `WAVE_BRIEF` §7 is explicit that the count is the thing
  that has to stay trustworthy.

**The failing instrument is the Python one.** `gameplay_park.py` exits **1** with
7 measured defects. The C++ suite documents; the script fails. Both run in
Phase B.

### 5.2 What I could not verify without a build

- **That this file compiles.** No UBT in Phase A. I verified what could be
  verified without one: 12 `IMPLEMENT_SIMPLE_AUTOMATION_TEST` macros against 12
  `RunTest` definitions, balanced braces/parens, and all 30 `FString::Printf`
  calls arity-checked against their format specifiers. Two checker bugs were
  found and fixed first (a checker that reported 26 false mismatches, and one
  that checked only 1 of 28 calls) — the instrument had to be trustworthy
  before its output was.
- **That `GetDefault<AGNThreat>()` resolves.** It is the same call shape
  `GNChaseTests.cpp:933` and `:1174` already use for the other two CDOs.
- **That `GameMode->ChaseBeatRules` is reachable.** It is in the public block
  (`.h:238`, public spans `:196-505`) and `GNChaseTests.cpp:308` reads it.
- **Any runtime behaviour.** No PIE, no editor, no `.umap`.

---

## 6. FILES TO CLAIM IN PHASE B

| File | For | Priority |
|---|---|---|
| `GrandpaNightGameMode.h` | P1 | 1 |
| `GrandpaNightGameMode.cpp` | P1 | 1 |
| `GNThreat.h` | P2 (five properties) | 2 — **coordinate first; three sibling lanes need this file** |
| `GNThreat.cpp` | P2 (five literal substitutions) | 2 — **same** |
| `BP_Threat` in `L_ParkNight` | P3 (transform + two properties) | 1 — editor only |
| L_ParkNight GameMode Blueprint | P3 (`bClockAwardsWin`, chase row) | 2 — editor only, after P1 |
| `GNAudioDirector.h` / `.cpp` **and** `GNAudioDirectorTests.cpp` together | P5 | 3 — do not split |
| `GNTerminalStateTests.cpp:1993` | read before P1's default changes | 1 — **read, do not edit** |

**`GNCharacter.h` / `.cpp` are protected and I did not touch them.** P4's puddle
half needs them and is explicitly out of this lane's reach.

---

## 7. `NEEDS-PHASE-B` — executable without re-reading this file

Each item is written so one lane can do it from the text alone.

**NB-1. Confirm the proposed spawn is on the navmesh, then move him.**
In `L_ParkNight`, open `BP_Threat_C_0`. Set its location to
**X = -1400, Y = 600** (Z unchanged, 116). Before saving, run
`showdebug navigation` in PIE and stand the camera at (-1400, 600): the
`[GNLog] threat move request` line for `state=Wander` must report
`threat_nav=on-mesh` and `walkable=1`, and the agent must leave the spot. If
`walkable=0` or he does not move, **stop and report** — do not raise
`WanderRadius` to compensate, because that changes the finding rather than
fixing it. Then re-run
`python _staging/build/gameplay_park.py --preflight --allow-defects` and
confirm the B1/B2/B3 defects clear.

**NB-2. Set the park's GameMode `bClockAwardsWin = false` and author a trigger.**
Only after P1 is in and built. Create a `BP_Trigger_EntranceDoor` overlap
volume at the park's objective — the `TargetPoint_0` position, (-2100, -2100) —
and call `AwardNightSurvived()` on begin-overlap. Verify in PIE: stand still for
6 minutes and confirm the night does **not** resolve; then walk to the volume
and confirm exactly one `state=Win` line with `trigger=level_objective`.

**NB-3. Decide CHASE_1 in the park.** Either retarget
`ChaseBeatRules[0].EscapeRadiusCm` at a park landmark, or retire the row with
`TriggerGameHour = -1` (honoured at `GrandpaNightGameMode.cpp:1425-1431`).
**This is a design call, not a tuning call, and it is the owner's.** Whatever is
chosen, re-run the suite: `GNChaseTests.cpp:1037-1046` asserts
`EscapeRadiusCm == 6000` and `:2048` asserts the same value, so **a park-side
override is fine but a C++ default change breaks both.**

**NB-4. Apply `HearingRange = 7273` on `BP_Threat` — separately, and only after
NB-1 and NB-2 are signed off.** `GDD.md:47`'s exact 40 m / 120 m. Set it on the
Blueprint, not in C++: `GNChaseTests.cpp:696` asserts the C++ default is
`4000`, and that is correct — it is a tripwire on the tripwire. **Do not commit
this with P2.** And expect it to make the park much harder: at 7273 a walk step
reaches 4000 cm, which is 156 % of the park's short axis, so the acoustic
premise that test 1 protects inverts. Measure, do not assume.

**NB-5. Measure the park's own wander tell.** In PIE on `L_ParkNight`, stand
60 m from `BP_Threat_C_0` in `Wander` and record whether the spatial Endo bus
carries his footfalls at that range. `FootstepFalloffCm` is 800 cm
(`GNAudioDirector.h:782`), so the honest prior is **no** — and if confirmed, that
is the evidence P5 needs. Record the `[GNLog] state -> Wander` line and the
`[GNLog] MIXER` line from the same session; the live log rotates on every
launch, so quote the full filename with the line.

**NB-6. Run the corrected suite and record the new count.**
`-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"`.
**The `+` is load-bearing** — `NightWithGrandpa` alone silently skips the 16
`GrandpaNight.*` tests and still exits 0.

**Do not predict the number.** The tree moved substantially while this lane was
writing, and the arithmetic does not close:

- last recorded engine count: **100** (`_staging/testrun_full_100.log:2565`,
  `EXIT CODE: 0` at `:4361`, and 100 `Result={Success}` / 0 fail counted from
  that file's own lines)
- `IMPLEMENT_SIMPLE_AUTOMATION_TEST` macros on disk when this report was
  written: **167**, of which **38 are from the four gameplay lanes of this wave**
  (park 12, factory 8, tower 9, home 9), and **9 more** landed in
  `GNLoadingScreenTests.cpp` / `GNMenuWidgetTests.cpp` after the 11:00 run

`WAVE_BRIEF` §7 is explicit that **the engine's `Found N` is the count and a
regex over source is a claim about source** — and that is exactly the gap this
is: 167 macros, 100 found, and the difference is unaccounted for without a run.
**Record `Found N`, the success count, and the fail count, and report the
number the engine printed. Do not derive it.**

**NB-7. Read `GNTerminalStateTests.cpp:1993` before changing P1's default.**
`DawnTimerIsTimeBasedAndWinsExactlyOnce` asserts the dawn timer wins. It should
still pass with the default `true`, but read it rather than taking that from
this report.

---

## 8. WHAT I DID NOT DO, WITH THE MEASURED REASON

- **No editor, no UBT, no `.umap`.** Wave brief §0.
- **Did not edit `GNThreat.h` / `.cpp`.** The brief's instruction, and it is the
  right call: four lanes need that file and one owner beats four patches.
- **Did not edit `GNCharacter.*`, `GNGameUserSettings.*`, `GNVoiceSubsystem.*`.**
  Protected.
- **Did not place props or author materials.** The art lane owns those
  (`art_pass_park_v2.py`, 188 placements preflighted).
- **Did not commit anything.** Wave brief §9.
- **Did not re-litigate the navmesh.** Closed per the brief; my only navmesh
  claim is NB-1, which is a specific coordinate and a different claim from "the
  park bakes".
- **Did not mark Stalk or Charge as working.** Only `Wander` has been observed
  at runtime, and reading a state duration in source is not watching it happen.
- **Did not promote `HearingRange` to 7273.** Deferred by `GNThreat.h:93-98`,
  and it is a PIE decision.
- **Could not compile the test file.** No UBT. §5.2 lists what was verified
  instead.
- **Could not observe a single frame of the level running.** Everything in §1
  and §3 is read from source and from the art lane's measured preflight. The
  park's *feel* is `UNVERIFIED` and only a PIE session can settle it.
