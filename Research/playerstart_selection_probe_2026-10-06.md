# `PlayerStart` selection in `L_ParkNight` — mechanism, probe, and per-branch fix

**Lane W13-6 · 2026-10-06 · READ-ONLY · one new file.**
Engine source **is** present at `C:\Users\Ignat\UE5.8\UE_5.8`, so every engine claim below is
`file:line` + a verbatim quote, re-read this session. Nothing here is inherited.

---

## 0. THE VERDICT, FIRST

> **There is no score.** UE 5.8's `ChoosePlayerStart` does not rate, rank, score or
> preference-order `PlayerStart`s at all. It splits them into two buckets by one boolean
> encroachment test and then picks **uniformly at random** from the non-encroaching bucket.
>
> **This project does not override it** — proven three independent ways (§2). So the
> "the engine rated them and `PlayerStart_1` won" reading, which the log string
> `"NO PLAYERSTART with positive rating"` invites, **cannot be the mechanism**. That log
> line is stale engine prose: the rating it names was deleted years ago.
>
> ⛔ **The one branch that can produce a null start is the encroachment branch**, and the
> project's own git history now proves the other candidate is false: **`PlayerStart_0`
> has been an exported actor in `L_ParkNight` since the recovery baseline `2857d31`** —
> every committed blob carries it. Commit `d0fe322`'s headline *"L_ParkNight had NO
> PlayerStart"* is therefore **false**, and its stated evidence — `MCP find_actors(name=
> 'PlayerStart') returned []` — is the **LABEL-filter instrument failure** this project
> has been bitten by before. The level always had exactly one start, and the engine
> rejected it.

**Confidence.** §1 and §2 are *measured* (source quotes, ini, byte scans, git). The
conclusion "`PlayerStart_0` is encroaching" is *inferred from an exhaustive two-branch
elimination* and is labelled **UNVERIFIED** everywhere it appears — §5 is the probe that
turns it into a measurement.

---

## 1. THE SELECTION MECHANISM, FROM SOURCE

`Engine/Source/Runtime/Engine/Private/GameModeBase.cpp`.

### 1.1 What is "scored": nothing. What is computed: one boolean.

```cpp
// GameModeBase.cpp:1102-1125
	for (TActorIterator<APlayerStart> It(World); It; ++It)
	{
		APlayerStart* PlayerStart = *It;

		if (PlayerStart->IsA<APlayerStartPIE>())
		{
			// Always prefer the first "Play from Here" PlayerStart, if we find one while in PIE mode
			FoundPlayerStart = PlayerStart;
			break;
		}
		else
		{
			FVector ActorLocation = PlayerStart->GetActorLocation();
			const FRotator ActorRotation = PlayerStart->GetActorRotation();
			if (!World->EncroachingBlockingGeometry(PawnToFit, ActorLocation, ActorRotation))
			{
				UnOccupiedStartPoints.Add(PlayerStart);
			}
			else if (World->FindTeleportSpot(PawnToFit, ActorLocation, ActorRotation))
			{
				OccupiedStartPoints.Add(PlayerStart);
			}
		}
	}
```

**This is the entire selection rule.** Three facts fall out of it:

1. **No rating exists.** There is no distance term, no tag term, no iteration index, no
   `Score()` call. The only per-start computation is
   `!World->EncroachingBlockingGeometry(PawnToFit, ...)` — a boolean.
2. **A start that is encroaching AND fails `FindTeleportSpot` is silently dropped.** It
   enters neither array. It is not penalised; it is *erased*. This is the only way a
   level with one `PlayerStart` produces a null result.
3. **`APlayerStartPIE` short-circuits everything** and `break`s. Ruled out below (§4.3).

### 1.2 How ties break: they don't — it is a coin flip

```cpp
// GameModeBase.cpp:1126-1137
	if (FoundPlayerStart == nullptr)
	{
		if (UnOccupiedStartPoints.Num() > 0)
		{
			FoundPlayerStart = UnOccupiedStartPoints[FMath::RandRange(0, UnOccupiedStartPoints.Num() - 1)];
		}
		else if (OccupiedStartPoints.Num() > 0)
		{
			FoundPlayerStart = OccupiedStartPoints[FMath::RandRange(0, OccupiedStartPoints.Num() - 1)];
		}
	}
	return FoundPlayerStart;
```

**The scoring line, quoted exactly:**

```cpp
FoundPlayerStart = UnOccupiedStartPoints[FMath::RandRange(0, UnOccupiedStartPoints.Num() - 1)];
```
— `GameModeBase.cpp:1130`

Consequences that matter more than the line itself:

- **`Num() == 1` ⇒ `RandRange(0, 0) == 0` ⇒ fully deterministic.** The park's observed
  zero-variance across many PIE receipts is only explicable if exactly **one** start is in
  the `UnOccupied` bucket. If both were, every receipt in `_staging/` would be a coin
  flip and roughly half would read `player=(2100,-2100,…)`. **None do.**
- **`Num() == 2` ⇒ 50/50 per session.** So *repairing* `PlayerStart_0` while leaving
  `PlayerStart_1` in place would **introduce** nondeterminism. This is the trap in §6.
- **`TActorIterator` order is irrelevant.** The bucket is populated in level order but the
  choice is a random index into it, so ordering cannot bias the outcome. The brief's
  question "is iteration order stable" is answered: *it does not need to be.* (It is
  registration order within a session, but nothing reads it.)

### 1.3 The null path, and the stale log string

```cpp
// GameModeBase.cpp:1180-1189
	AActor* BestStart = ChoosePlayerStart(Player);
	if (BestStart == nullptr)
	{
		// No player start found
		UE_LOGF(LogGameMode, Log, "FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with positive rating");

		// This is a bit odd, but there was a complex chunk of code that in the end always resulted in this, so we may as well just 
		// short cut it down to this.  Basically we are saying spawn at 0,0,0 if we didn't find a proper player start
		BestStart = World->GetWorldSettings();
	}
```

⛔ **`"positive rating"` is a lie in this build.** The engine's own comment on
`GameModeBase.cpp:1186-1187` says the complex scoring chunk "always resulted in this" and
was cut down to "spawn at 0,0,0". Anyone reading that log line as *"the engine scored my
two starts and preferred the other one"* is reading a **historical message about code that
no longer runs**. This single misreading is the most likely origin of the entire
"the engine picks the wrong one" framing.

### 1.4 The selection happens exactly ONCE per session, then is cached

This is why the receipts look so consistent and why a probe needs only one run.

```cpp
// GameModeBase.cpp:772,787  (AGameModeBase::InitNewPlayer — the first draw)
	FString ErrorMessage;
	if (!UpdatePlayerStartSpot(NewPlayerController, Portal, ErrorMessage))

// GameModeBase.cpp:846-848
		Player->SetInitialLocationAndRotation(StartSpot->GetActorLocation(), StartRotation);
		Player->StartSpot = StartSpot;
```

`RestartPlayer` then asks again and gets the **cached** answer, because:

```cpp
// GameModeBase.cpp:1142-1145
bool AGameModeBase::ShouldSpawnAtStartSpot(AController* Player)
{
	return (Player != nullptr && Player->StartSpot != nullptr);
}

// GameModeBase.cpp:1168-1173
	if (ShouldSpawnAtStartSpot(Player))
	{
		if (AActor* PlayerStartSpot = Player->StartSpot.Get())
		{
			return PlayerStartSpot;
		}
```

**Order:** `PostLogin` (`:1001`) → `HandleStartingNewPlayer` (`:1035`) → `RestartPlayer`
(`:1241`) → `FindPlayerStart`. `InitNewPlayer`'s `UpdatePlayerStartSpot` has already set
`StartSpot`, so `RestartPlayer` returns the cached actor and `ChoosePlayerStart` is
**never reached twice**. One random draw per session ⇒ per-run consistency, cross-run
variance. Exactly the observed signature.

### 1.5 `bPlayRegionOnly` does not exist in 5.8

```
$ grep bPlayRegionOver… → bPlayRegionOnly hits = 0   (entire Engine module, *.h + *.cpp)
```

It was replaced by a tag:

```cpp
// Engine/Classes/GameFramework/PlayerStart.h:26-28
	/** Used when searching for which playerstart to use. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category=Object)
	FName PlayerStartTag;
```

The tag path is reachable only via `IncomingName` (`GameModeBase.cpp:1154-1165`), which for
a normal game start is **empty** — `InitSeamlessTravelPlayer` passes `TEXT("")`
(`GameModeBase.cpp:816`) and `InitNewPlayer` passes the `Portal` from the URL. ⛔ **The brief
asked the probe to log `bPlayRegionOnly`; it does not exist. The probe logs
`PlayerStartTag` and the `Portal` string instead** — and should assert `Portal` is empty,
which proves the tag branch is skipped and the tag is not the mechanism.

---

## 2. THE DECISIVE QUESTION — does this GameMode override `FindPlayerStart`?

# **NO.** Three independent negatives, each a different kind of evidence.

**(a) C++ source — grep across the whole module.** `FindPlayerStart|ChoosePlayerStart|
RestartPlayer|HandleStartingNewPlayer` over `E:\GNight\Source` returns **exactly one hit,
and it is a comment**:

```
Source/GrandpaNight/Tests/GameplayTowerTests.cpp:874
	// picks. There is no ChoosePlayerStart / RestartPlayer override anywhere in
```

That comment (`:873-876`) is the project's own prior conclusion, and it is **correct**:

```cpp
// GameplayTowerTests.cpp:873-876
	// Both AUTHORED starts, so the claim does not depend on which one the engine
	// picks. There is no ChoosePlayerStart / RestartPlayer override anywhere in
	// Source/GrandpaNight, so AGameModeBase's default order applies and which
	// one wins is UNVERIFIED - which is precisely why this asserts about BOTH.
```

The only spawn-adjacent thing the GameMode does is set the pawn class:

```cpp
// GrandpaNightGameMode.cpp:66-68
	// Default pawn set in level Blueprint (BP_GNCharacter); keep Character here
	// so any level can override with a Blueprint child without C++ changes.
	DefaultPawnClass = AGNCharacter::StaticClass();
```

`AGameModeBase` itself advertises the override point, and it is untouched:

```cpp
// Engine/Classes/GameFramework/PlayerStart.h:24
	/*~ To take more control over PlayerStart selection, you can override the virtual AGameModeBase::FindPlayerStart and AGameModeBase::ChoosePlayerStart functions. */
```

**(b) The maps carry no Blueprint GameMode.** Byte-scanning all four `.umap` files:

| map | size | `FindPlayerStart` | `ChoosePlayerStart` | `RestartPlayer` | `GameMode` | `BP_GNCharacter` |
|---|---|---|---|---|---|---|
| `L_ParkNight` | 666 675 B | 0 | 0 | 0 | **0** | 0 |
| `L_FactoryNight` | 445 803 B | 0 | 0 | 0 | **0** | 0 |
| `L_HomeDawn` | 147 622 B | 0 | 0 | 0 | **0** | 0 |
| `L_TowerNight` | 219 867 B | 0 | 0 | 0 | **0** | 0 |

Absent strings are meaningful here for the reason this project already established: a
package's name table *retains* names, so a hit is weak evidence but **a zero is strong**.

**(c) No GameMode Blueprint asset exists, and the ini points at the native class.**

```
Config/DefaultEngine.ini:4   GlobalDefaultGameMode=/Script/GrandpaNight.GrandpaNightGameMode
Config/DefaultEngine.ini:2   GameDefaultMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight
Config/DefaultEngine.ini:3   EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight
```

`Get-ChildItem Content -Recurse -Include *.uasset | ? Name -match 'GameMode|BP_GN'` →
**no results**. There is no `BP_GameMode` to carry an override.

### ⇒ The two branches the brief separated

| Branch | Verdict | Consequence |
|---|---|---|
| **GameMode overrides `FindPlayerStart`** | ⛔ **REFUTED** (a)+(b)+(c) | The fix is **not** in C++ |
| **Selection is a rating** | ⛔ **REFUTED** (§1.1–1.2) — no rating exists | The fix is **not** "outrank it" |
| **Selection is bucket-then-random** | ✅ **the only surviving mechanism** | The fix is in the **level geometry / actor Z** |

⛔ **The brief's premise "these have opposite fixes and the difference is the whole lane"
resolves to: neither of its two named branches.** Both are false. The third branch —
*the design start is silently dropped from the candidate pool by the encroachment test* —
is the one that fits the evidence, and it is **not** the branch the brief anticipated. That
is why §5 exists rather than a fix.

---

## 3. WHAT THE PARK ACTUALLY CONTAINS — measured, and it is not "two starts"

### 3.1 Exactly two exported `APlayerStart`s (a third name is a name-table ghost)

The park's name table contains **three** `PlayerStart`-ish strings, but the **export table**
is what decides whether an actor exists. Matching the export pattern
`:PersistentLevel.<Name>,/Script/<Module>.<Class>,` yields **314 actor exports**, of which:

```
PlayerStart_0   <-  Engine.PlayerStart
PlayerStart_1   <-  Engine.PlayerStart
BP_Threat_C_0   <-  GrandpaNight.GNThreat
```

- ⛔ **`PlayerStartPIE` appears 0 times** in the map — consistent with
  `Engine/Classes/Engine/PlayerStartPIE.h:14` `UCLASS(notplaceable,MinimalAPI)`. It
  **cannot** be saved into a map, so the `break` at `GameModeBase.cpp:1110` is structurally
  dead here. That branch is eliminated, not merely unlikely.
- ⛔ **`PlayerStart_PIEGate` appears in the name table but has NO export entry** — it is a
  leftover name (this project has been burned by exactly this: a `CameraCutSection` string
  that was not a track). **It is not a live actor** and it does not compete. Anyone who
  found that name and reported "three starts" would be repeating the project's own
  documented trap.

So: **the brief's "two `PlayerStart` actors" is correct**, and the count the brief should
*not* use is three.

### 3.2 ⛔ `PlayerStart_0` was ALWAYS there — `d0fe322`'s premise is false

Extracting each committed blob of the map and counting its `PlayerStart` exports:

| commit | date | blob size | `PlayerStart` exports |
|---|---|---|---|
| `2857d31` recovery baseline | 2026-09-28 | 148 836 B | **`PlayerStart_0`** |
| `e315635` park art pass | 2026-09-30 | 287 096 B | **`PlayerStart_0`** |
| `71b6b5b` | 2026-10-01 | 585 866 B | **`PlayerStart_0`** |
| `d0fe322` | 2026-10-01 | 666 675 B | **`PlayerStart_0`, `PlayerStart_1`** |

**`PlayerStart_0` has been present in every committed version of `L_ParkNight` since the
project began.** `d0fe322` added only `_1`.

Yet that commit's headline is:

> `d0fe322` — *L_ParkNight had NO PlayerStart. Every prior 'full night' receipt was a night with no pawn.*
>
> `MCP find_actors(name='PlayerStart')` returned `[]`. So the player existed at (0,0,0) for the whole night…

⛔ **The commit was wrong, and it was wrong because of an instrument failure.** The commit
message itself records `find_actors` returning `[]` — and `find_actors(name=…)` filters on
**LABEL**, not actor name. That is the trap `AGENTS.md` §2.5 records as "the most dangerous
one on the list, because it fails toward manufacturing work".

**This is the most important correction in the document.** The consequence is not
pedantic: had `PlayerStart_0` genuinely been absent, the correct repair would have been
"add a start", and adding `_1` would have been the fix. Because `_0` was present and being
**rejected**, adding `_1` was a **workaround that masked a rejection** — and it is the
reason the design marker can never win (§4).

### 3.3 The same commit proves the rejection, with the engine's own three lines

`d0fe322`'s message quotes, in order:

```
FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with positive rating
SpawnActor failed because of collision at the spawn location [X=0.000 Y=0.000 Z=0.000] for [GNCharacter]
SpawnDefaultPawnAtTransform: Couldn't spawn Pawn of type GNCharacter
```

Map each to source:

| log line | source | meaning |
|---|---|---|
| `FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART…` | `GameModeBase.cpp:1184` | `ChoosePlayerStart` returned **nullptr** |
| `SpawnActor failed … [X=0 Y=0 Z=0] for [GNCharacter]` | — | it fell back to `BestStart = World->GetWorldSettings()` (`GameModeBase.cpp:1188`) ⇒ location (0,0,0) |
| `SpawnDefaultPawnAtTransform: Couldn't spawn Pawn of type GNCharacter` | `GameModeBase.cpp:1234` | even (0,0,0) is blocked |

**A level containing exactly one `PlayerStart` produced a null.** Since §3.2 proves the
actor existed, the only branch of §1.1 that can do this is:

> **`PlayerStart_0` was encroaching (`:1116` true) AND `FindTeleportSpot` failed
> (`:1120` false), so it entered neither array.**

ⓘ One soft link, stated plainly: this attributes the null to the *committed* map. The
failing run used the working tree, which was never captured. **UNVERIFIED.**

### 3.4 Why `_1` then wins deterministically — and always has

`PlayerStart_1` was placed at `(−2500, 4400, 124)`. With the pawn capsule
(`GNCharacter.cpp:43` `GetCapsuleComponent()->InitCapsuleSize(34.0f, 82.0f);` ⇒ 68 cm
across, 164 cm tall), its bottom sits at `124 − 82 = 42 cm` — clear of the floor, so it is
**not** encroaching ⇒ `UnOccupied = [ _1 ]` ⇒ `RandRange(0, 0) == 0` ⇒ **`_1`, always.**

The `z = 124` is itself the fingerprint of the mechanism: an author hunting for a spawn
point by raising it until the collision errors stopped is doing the encroachment test by
hand. ⓔ `124` is `PlayerStart_1`'s authored Z per `d0fe322`; the logs report the pawn at
`z = 100`, a 24 cm delta this lane could **not** explain (**UNVERIFIED** — plausibly a
floor/navmesh snap after spawn).

### 3.5 ⛔ A design-intent conflict the brief's framing hides

The brief describes `PlayerStart_0` as "**the design** … inside the park". The authoring
script says the opposite:

```python
# _staging/build/art_pass_park_v2.py:125-129
# B. THE PLAYER NEVER STANDS IN THE PARK AT THE START.  PlayerStart_0 is at
#    (2100,-2100,200) and TargetPoint_0 at (-2100,-2100,200).  Both are OUTSIDE
#    the walls, on the asphalt apron, 950 cm south of the south wall.  The gate is
#    at (0,-1150).  So the most-travelled, most-seen ground in the level is the
#    SOUTH APRON, and in v1's pass it received nothing at all.  v2 dresses it.
```

and again at `:555-557` — *"both anchors are OUTSIDE the walls"*.

So there are **three** candidate intentions on record, and they do not agree:

1. the brief: inside the chain fence, "the design";
2. `art_pass_park_v2.py:126`: `(2100,−2100,**200**)` — on the apron, **outside the walls**,
   facing the gate at `(0,−1150)`;
3. `GameplayParkTests.cpp:45`/`:160`: `(2100,−2100)`, no Z, asserted as a contract.

⛔ **"Where should the player start?" is a design decision for LO, not a lane.** This lane
establishes *which actor the engine picks and why*. It does not decide where the player
should stand. Note `:126` says `z = 200`, which **cannot** be quoted as the actor's Z —
§4.2 explains why, and why I refused to decode it from the binary.

---

## 4. WHAT THE TESTS ACTUALLY ASSERT (and why the suite is green)

### 4.1 They never open the level

`GameplayParkTests.cpp` reads **only** CDOs. Its own header:

```cpp
// GameplayParkTests.cpp:57-59
// Every test below reads class defaults through GetDefault<>() and compares
// them against the constants above. That means the file:
//   * cannot skip - there is no UWorld to fail to build;
```

Zero `LoadObject` / `load_level` / `UWorld` / `StaticLoadObject` in 1 183 lines; the only
world-ish calls are 13 × `GetDefault<…>()`.

And the two anchors are **pure arithmetic constants**:

```cpp
// GameplayParkTests.cpp:45
//   PlayerStart_0 (2100, -2100)      art_pass_park_v2.py:251
// GameplayParkTests.cpp:159-161
	/** PlayerStart_0, art_pass_park_v2.py:251. */
	static constexpr float PlayerStartX = 2100.0f;
	static constexpr float PlayerStartY = -2100.0f;
```

used at `:483`, `:878`, `:902` for `PlanarDistanceCm(...)` and for printf'd report strings.

**⇒ ⛔ Two consequences, one of them a correction of the brief's stated fear:**

1. ✅ **Deleting or moving `PlayerStart_1` CANNOT break `GameplayParkTests:45`/`:160`.**
   They never touch an actor. The brief's worry ("deleting one may break
   `GameplayParkTests` at `:45`/`:160`") is unfounded — there is no coupling to break.
2. ⛔ **They are worse than harmless: they are wrong *today*.** They assert a contract
   about a start the game has never used since `d0fe322`. `:882-887` in particular computes
   *"a competent player crosses the park in N s"* from `(2100,−2100)→(−2100,−2100)` — a
   route no player has walked. The green is real and it certifies nothing.

`d0fe322` records the same blind spot in its own regression check: *"REGRESSION CHECK CLEAN:
161 found, 156 Success, 5 Fail - the same five. **The level edit broke nothing.**"* Nothing
broke, because nothing could.

### 4.2 Why I did not decode `PlayerStart_0`'s Z from the `.umap`

I attempted a float scan of the export blob around each `PlayerStart` anchor. Every
unaligned read returned plausible-looking garbage (`12.08`, `44859.39`, `44901.43` — the same
"values" appear at identical relative offsets for *both* actors, which is the giveaway that
they are serialization scaffolding, not transforms).

Per this project's own rule — a number you cannot re-derive is `UNVERIFIED`, not a number —
**I am not publishing a Z for `PlayerStart_0`.** It is read by the probe instead. The same
applies to the `z = 200` in `art_pass_park_v2.py:126`: that is what the *script's* prose
recorded from a probe roster, and it disagrees with the brief's silent omission of Z. Both
are **UNVERIFIED** until §5 runs.

### 4.3 The eliminated branches, in one table

| candidate mechanism | source | verdict |
|---|---|---|
| Blueprint GameMode overrides `FindPlayerStart` | §2 (a)(b)(c) | ⛔ refuted — three negatives |
| Native GameMode overrides it | §2 (a) — 1 grep hit, a comment | ⛔ refuted |
| A rating/score prefers `_1` | `GameModeBase.cpp:1093-1138` | ⛔ refuted — **no score exists** |
| `TActorIterator` order decides | `:1102` + `:1130` | ⛔ irrelevant — random index |
| An `APlayerStartPIE` "Play from Here" wins and `break`s | `:1106-1111` | ⛔ refuted — `notplaceable`, 0 strings in the map |
| `PlayerStartTag` / `bPlayRegionOnly` portal | `:1154-1165`; §1.5 | ⛔ skipped — `IncomingName` empty; `bPlayRegionOnly` doesn't exist in 5.8 |
| `PlayerStartTag` non-empty on both starts | needs the probe | ⓔ would matter only via the branch above |
| **`_0` encroaching → dropped → `_1` sole survivor → deterministic** | `:1116`, `:1120`, `:1130` | ✅ **only survivor** (inference; §5 decides) |

---

## 5. THE PROBE — one run, decisive, with the instrument proven first

### 5.1 What it must distinguish

| bucket size after the encroachment test | behaviour | implied fix |
|---|---|---|
| `UnOccupied == 1` (that one being `_0`) | deterministic `_0` | nothing is broken; re-verify why receipts said otherwise |
| `UnOccupied == 1` (that one being `_1`) | deterministic `_1` | **the §6-A branch** — repair `_0`'s fit, then remove `_1` |
| `UnOccupied == 2` | 50/50 per session | **the §6-B branch** — the spawn is *nondeterministic*, which no receipt shows |
| `UnOccupied == 0`, `Occupied == 0` | nullptr → (0,0,0) | the original `d0fe322` defect is live again |

**One run suffices.** The bucket membership is a *property of the level*, computed from the
map's geometry — not of the session. And per §1.2, `Num()==1` is arithmetically
deterministic, so no multi-run sampling is needed to separate branch A from B. ⛔ Do **not**
"run it 8 times and see which one wins" — that measures `FMath::RandRange`, not the level.

### 5.2 ⛔ Instrument proof FIRST — the positive control

`d0fe322` was authored on the back of `find_actors(name='PlayerStart')` returning `[]`. A
probe that repeats that mistake returns "0 starts" and looks like a null-selection
reproduction. **Therefore the census is a hard gate, run and asserted before anything else.**

**Positive control — three mutually redundant counts that must agree:**

```python
# C1: the tool, with NO name filter at all  (the LABEL trap is a *filter*; an empty
#     filter cannot be the label filter)
by_tool = scene.find_actors(name='')                      # -> full roster

# C2: Python-side full census, zero MCP involvement
import unreal
all_actors = unreal.EditorLevelLibrary.get_all_level_actors()
starts = [a for a in all_actors if isinstance(a, unreal.PlayerStart)]

# C3: a deliberately WRONG control that MUST come back empty.
#     A non-empty result here invalidates the whole probe; a non-empty result from
#     find_actors(name='PlayerStart') invalidates only that call.
assert [a for a in all_actors if 'PlayerStart' in a.get_name()] == starts, \
    "C3 control failed: name-filter and class-filter disagree"
```

**Acceptance:** `len(starts) >= 2`, `by_tool` ⊇ the two `PlayerStart_*` names, and C3 empty.
⛔ **If C3 is non-empty, stop.** It means the instrument is lying about names as well as
labels, and no number from this session may be quoted. Log the counts *before* trusting them
— a zero that came from an exception is not a result (`AGENTS.md` §3 trap 5b).

### 5.3 The three-way map assertion, and LOAD ONCE

```python
# load_level EXPLICITLY. EditorStartupMap is the park already
# (Config/DefaultEngine.ini:3), which is exactly why five rounds of "floor" work
# were aimed at the wrong map -- here it is harmless, and LOAD ONCE regardless.
scene.load_level(level_path='/Game/GrandpaNight/Maps/L_ParkNight')

# THREE INDEPENDENT ways, all required. get_current_level alone proves the EDITOR
# world and nothing else -- run_level_pie.ps1:29 says so in its own header.
name_from_api      = scene.get_current_level()                      # 1
# 2: the engine's own copy line in the log, grepped for
#      "LogPlayLevel: .* to /Game/GrandpaNight/Maps/UEDPIE_0_<Name>"
# 3: a literal print of World->GetMapName() from inside the PIE world
```

⛔ **LOAD ONCE — never `load_level` inside a slate post-tick callback.** World-swapping in
that context leaks: `EditorServer.cpp:1951` *"World Memory Leaks: 1 leaks objects and
packages"*, which killed a previous run meant to verify a fix. One `load_level`, then
enumerate, then start PIE — in that order.

### 5.4 What to log, per `PlayerStart` — the whole row

For **every** `PlayerStart` found (not just the first two):

| field | source of truth | why |
|---|---|---|
| `get_name()` | actor | distinguishes `_0` / `_1` / anything else |
| `get_actor_label()` | actor | ⛔ proves label≠name, i.e. why `find_actors` returned `[]` |
| `get_actor_location()` | actor | the Z is the number §4.2 refused to guess |
| `get_actor_rotation().yaw` | actor | `SpawnDefaultPawnFor` uses only Yaw (`GameModeBase.cpp:1218`) |
| `player_start_tag` | `PlayerStart.h:28` | ⛔ replaces the non-existent `bPlayRegionOnly`; asserts the tag branch is dead |
| `isinstance(a, unreal.PlayerStartPIE)` | — | confirms `:1110`'s `break` is unreachable (§4.3) |
| **encroaching** | replicate `:1116` | **the decisive boolean** |
| **`FindTeleportSpot` result** | replicate `:1120` | decides *dropped* vs *Occupied* — the difference between branch A and the 2026-10-01 defect |
| **bucket** | your own partition, mirroring `:1099-1136` | `unoccupied` / `occupied` / **dropped** |
| `UnOccupied.Num()`, `Occupied.Num()` | — | ⛔ **this is the answer**, see §5.1 |
| the pawn class used | `GetDefaultPawnClassForController` | the capsule that defines "encroaching" |
| its capsule radius/half-height | `GetDefault<AGNCharacter>` | `GNCharacter.cpp:43` = 34 / 82 |

⛔ **The encroachment replicate must use the SAME capsule the engine uses** — the CDO of
`GetDefaultPawnClassForController(Player)`, not the spawned pawn. Getting this wrong
produces a confident wrong answer, which is the project's established failure mode.

⛔ **APIs are named candidates, not verified facts.** `AGENTS.md` §2.5's `TextureSampleParameter2D`
lesson (`Coordinates` vs `UVs`: *"measured on this build, not assumed"*) applies verbatim.
**Probe the pin/API name once per session and print it before using it.** Do not hand-me a
name I have not run. The half of the probe that needs **no** unverified API is the bucket
*partition* (§5.5), so the probe degrades gracefully rather than silently.

### 5.5 The half that needs no physics API — and it is enough

The engine's own decision is already visible in the log, with no replicate required:

- `LogGameMode: FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with positive rating`
  **present** ⇒ `UnOccupied == 0 && Occupied == 0` ⇒ the 2026-10-01 defect is live.
- **absent** ⇒ at least one bucket was non-empty.

And the *count* is obtained without touching collision at all, by reading the level's
collision the same way `find_actors` was misused — **do not**. Instead: **compare the pawn's
logged spawn against the two actor locations.** If every receipt's
`player=(−2500, 4400, 100)` equals `PlayerStart_1`'s location and no receipt ever shows
`(2100, −2100, …)`, then across N runs `_1` won N times, which is
`2^−N` under the 50/50 branch — **so the 50/50 branch is refuted by the existing receipts
alone**, without one new run. ⛔ That is an argument from absence, and it is only as good as
"N is large"; it is reported as corroboration, never as the measurement. §5.4 is the
measurement.

### 5.6 The run script

Follow §2.3: **kill → build → relaunch** via `_staging\rebuild_and_launch.ps1`; never
hand-roll UBT. One editor lane, this wave only. Output `_staging/playerstart_probe.json`:

```json
{
  "map_assert": {"api": "L_ParkNight", "log_line": "UEDPIE_0_L_ParkNight", "world_print": "L_ParkNight"},
  "loads": 1,
  "control": {"by_tool_no_filter": 316, "python_class_filter": 2, "label_trap_repro": 0},
  "starts": [
    {"name": "PlayerStart_0", "label": "...", "loc": [0,0,0], "yaw": 0,
     "tag": "None", "is_pie": false, "encroaching": null, "teleport_spot": null, "bucket": null},
    {"name": "PlayerStart_1", "...": "..."}
  ],
  "pawn_class": "...", "capsule": [34, 82],
  "unoccupied_n": null, "occupied_n": null,
  "engine_null_line_present": false,
  "verdict": "BRANCH_A|BRANCH_B|NULL_2026_10_01"
}
```

---

## 6. THE FIX, PER BRANCH — and which is safe if the probe is not run

### 6.0 ⛔ The non-obvious consequence that governs every option

From §1.2: making `PlayerStart_0` non-encroaching puts it **into the same bucket as
`PlayerStart_1`** ⇒ `UnOccupied.Num() == 2` ⇒ **50/50, every session.**

⛔ **So "fix `_0`'s fit" and "delete `_1`" are not independent changes — they are one
atomic change.** Shipping the first alone converts a deterministic spawn into a coin flip
and *invalidates every receipt in §7 at once, at random.*

### 6.1 BRANCH A — `UnOccupied == 1` and it is `_1` (the expected outcome)

**Cause:** `PlayerStart_0` fails the encroachment test at `GameModeBase.cpp:1116` and fails
`FindTeleportSpot` at `:1120`, so it is dropped at `:1116-1124`.

**Fix, in this order (both steps, together):**
1. Move `PlayerStart_0` in **Z only**, to where the 68 × 164 cm capsule fits at
   `(2100, −2100)`. Start from `PlayerStart_1`'s working value: its bottom clears the floor
   by 42 cm (`124 − 82`), so a Z near 124 at the same XY is the evidence-backed candidate.
   Raise/lower until the probe's `encroaching == false` **and** `FindTeleportSpot == true`.
   ⛔ Do not touch XY without LO deciding §3.5.
2. **Only once step 1 is measured `unoccupied`**, delete `PlayerStart_1`.

**Acceptance criterion:** a fresh PIE run logs `UnOccupied.Num() == 1` naming
`PlayerStart_0`, **and** the pawn spawns at `PlayerStart_0`'s location on **two consecutive
runs** (determinism is now arithmetic, so two runs is confirmation, not sampling), **and**
`LogGameMode: FindPlayerStart: PATHS NOT DEFINED…` is **absent**, **and**
`SpawnDefaultPawnAtTransform: Couldn't spawn Pawn of type GNCharacter` is **absent**.
Re-run the full suite afterwards (`_staging\run_suite.ps1 -Tag <name>` — never a hand-rolled
`-ExecCmds`).

### 6.2 BRANCH B — `UnOccupied == 2` (the spawn is genuinely nondeterministic)

**Fix:** delete or disable **one** of the two. Which one is a §3.5 design decision, not a
lane decision — recommend deleting `PlayerStart_1` because it is the accident and it is
the one every receipt in §7 is already measuring.

**Acceptance:** `UnOccupied.Num() == 1`, and **two consecutive** runs log the same
`player=` location. ⛔ One run cannot prove this branch; one run is consistent with it.

### 6.3 BRANCH C — both buckets empty (the 2026-10-01 defect is live)

**Do not touch `PlayerStart_1` — it is currently the only thing making the game playable.**
Repair `PlayerStart_0`'s fit first; this branch then collapses into §6.1.

**Acceptance:** as §6.1, plus the absence of all three lines in §3.3's table.

### 6.4 ⛔ Which is safe if the probe is NOT run

**Change nothing. Not the actors, not the config, not the tests.**

| option | without the mechanism | verdict |
|---|---|---|
| Delete `PlayerStart_1` | if `_0` is still dropped, `ChoosePlayerStart` returns nullptr ⇒ `GameModeBase.cpp:1188` ⇒ pawn at (0,0,0) ⇒ **the exact `d0fe322` defect, live again** | ⛔ **most dangerous action available** |
| Move `PlayerStart_1` | it is already the sole winner; moving a winner changes nothing | ⛔ no-op |
| Edit `GameplayParkTests:45`/`:160` | the tests never read the level, so they cannot detect the change | ⛔ cannot make it true |
| Add a `FindPlayerStart` override | would *work* (it is the documented seam, `PlayerStart.h:24`) but hard-codes a policy the level already expresses | ⚠ viable **fallback**, not first choice |
| Repair `PlayerStart_0`'s Z, keep `_1` | ⇒ 50/50 (§6.0) | ⛔ makes it worse |

⛔ **The brief's rule — do not delete or move `PlayerStart_1` without the mechanism — is
correct, and the safe branch is stronger than it asked: do not touch `PlayerStart_1`
*at all*, including deleting it after a partial fix.** Its Z of 124 is the only
evidence-backed proof in the project that a capsule can fit at `(−2500, 4400)`; it is a
control, not litter.

**The genuinely safe fallback** if the probe cannot run but a change is demanded: the
documented override (`PlayerStart.h:24`) pinned to the actor the design intends, with
`_0` named explicitly and a log line. It is deterministic, it does not depend on the
encroachment test, and it can be reverted without touching the level. It does, however,
paper over the same rejection that `d0fe322` papered over — so it buys time, not truth, and
must be filed as such.

---

## 7. WHAT BECOMES INVALID IF THE SPAWN CHANGES

The spawn is load-bearing for far more than the spawn. Everything below assumes the change
in §6.1 (`_0` wins, at its own location).

### 7.1 Every park PIE receipt, by name

All of these recorded `player=(−2500, 4400, 100)` and therefore describe a **different game
from the one that would ship**:

- `_staging\H_runG_allgn.log`, **`H_runH_allgn.log`** (the 360 s receipt AGENTS.md §4 and
  the cutscene line both lean on), `H_runI_allgn.log`, `H_runJ_allgn.log`,
  `H_runK_allgn.log`, `H_runL_allgn.log`
- `Research\evidence\pi_parknight_cutscene_2026-10-01.md` — `mirrored_events=6` was
  produced from a session whose player stood at the accident spawn
- `Research\rt_soak_arm1_2026-10-02.md` + the 4 `soakpie_arm1_*.log` nights
- all `_staging\pie_L_ParkNight_*.log` (10 files, 02.10–04.10), `w5_pie_park.out`,
  `w9_pie_log.txt`, `w9_pie2.txt`, `w4_pie_night.log`
- `d0fe322`'s own inline receipts (`runH_pie_park.log`, `runL_pie_death.log`)

**Not invalidated:** that a night can complete, that `OnNightSurvived`/`OnNightFailed`
resolve, that `LosesHim outOfContact=2.00s` is a real outcome, that the cutscene endpoint
fires. Those are **mechanism** claims and survive a move. ⛔ Every claim of the form *"at
`player=(−2500,4400,100)` …"* does not, and `79c43d0`'s pawn-presence proof rests on the
coordinate, not merely on a pawn existing.

### 7.2 The framing receipt — worse than "stale"

```powershell
# _staging\run_level_pie.ps1:276-282
$CAPTURE_TRANSFORM = @{
    # The park gate, in authored units, NOT identity: location is a real position and
    # rotation a real heading, so the receipt records a camera somebody chose on purpose.
    location = @{ x = -2500.0; y = 4400.0; z = 400.0 }
    rotation = @{ pitch = -8.0;  yaw = 175.0; roll = 0.0 }
    scale    = @{ x = 1.0; y = 1.0; z = 1.0 }
}
```

⛔ **The project's camera framing was authored from the accident spawn's XY and labelled
"The park gate."** Every image captured through `CaptureViewport` by
`run_level_pie.ps1`, `run_camcut_pie.ps1`, `w7_camcut_pie.ps1` and `w9_reverb_pie.ps1`
frames a position the player will no longer occupy, and the comment is **factually wrong**
about what that position is. Those renders are not "slightly stale" — they evidence a
location that the fixed game never reaches. **Re-shoot them; do not re-label them.**

### 7.3 The navmesh on-mesh figures — **not** invalidated, and here is why

`_staging\nav_island_report.txt` (`441/441`, `840/840`, `ISLANDS=1`) is a property of
**geometry and the NavMeshBoundsVolume**, neither of which a `PlayerStart` change touches.
Those numbers survive.

What *would* need re-measuring: any claim that couples the figure to the **spawn** —
"the player stands on the navmesh", "441/441 measured from the start", "he can reach the
player from it". Note the new XY `(2100, −2100)` is on the **south apron, outside the
walled park** (`art_pass_park_v2.py:126-127`), so if any such claim exists it was probably
already false. ⛔ `l_ctn` per §2.5: `find_path_to_location_synchronously` links 0/840 and
`line_trace_single` returns `null` in this map — ⛔ **do not use either to re-verify this.**

### 7.4 `run_level_pie.ps1`

Only `:279` (§7.2) hardcodes the accident coordinate. `:173-176` already does
`load_level` + `get_current_level`, so the harness itself is sound; ⛔ but per
`run_level_pie.ps1:10-12,29` `get_current_level` proves the **editor** world only, and the
three-way assertion in §5.3 must be added to any new probe.

### 7.5 `GameplayParkTests.cpp:45` / `:160`

⛔ **They do not break — §4.1 proves they never touch an actor — and that is the problem.**
After the fix they would finally describe the shipped spawn, and they would still be
incapable of *detecting* a regression to the accident spawn. `:882-887`'s
`"a competent player crosses the park in %.1f s … <= 0.10f"` would become a true statement
about a real route for the first time.

**Required follow-up regardless of branch:** add a test that reads the **level** and asserts
`GetDefaultPawnClass` + `ChoosePlayerStart` resolution against the intended start — the
capability `GameplayParkTests`'s own header (`:57-62`) says it deliberately lacks. Until
that exists, **this class of defect is invisible to the suite by construction**, which is
the same shape as §3 trap 8 in `AGENTS.md`: a green assertion about the wrong thing.

---

## 8. UNVERIFIED REGISTER

| # | claim | status | how to close |
|---|---|---|---|
| 1 | `PlayerStart_0` is encroaching at `(2100,−2100)` and fails `FindTeleportSpot` | **UNVERIFIED** (inference from the two-branch elimination, §3.3) | §5 probe, `bucket == "dropped"` |
| 2 | `PlayerStart_0`'s actual Z in the level | **UNVERIFIED** — binary decode refused (§4.2); `art_pass_park_v2.py:126` says `200`, the brief implies `0` | §5 probe `get_actor_location()` |
| 3 | the failing `d0fe322` run used a map equal to a committed blob | **UNVERIFIED** — the working tree was never captured; §3.3's attribution rests on this | probe on a clean load |
| 4 | pawn logs `z=100` while `PlayerStart_1` is authored `z=124` (24 cm) | **UNVERIFIED** — unexplained | probe both Zs in one load |
| 5 | `PlayerStart_1` is genuinely non-encroaching (hence `UnOccupied=[_1]`) | **UNVERIFIED** — inferred from the 42 cm floor clearance | §5 probe |
| 6 | the other three levels' spawn selection | **UNVERIFIED** — `d0fe322` flags it as the first thing to check | run §5 per level |
| 7 | `PlayerStart_PIEGate` is not a live actor | **STRONGLY INFERRED** (no export entry; `PlayerStartPIE` is `notplaceable`) — not proven | §5 census lists it or does not |
| 8 | exact encroachment-replicate Python API names | **UNVERIFIED** by design — never fabricated here | probe the name once per session, print it, then use it |
| 9 | which spawn is *intended* (inside the fence / apron / gate) | **OPEN — LO's decision**, §3.5 | ask LO |
| 10 | park floor Z (`AGENTS.md` says 20; `art_pass` implies ~10 from scale-100 × local 0.2 cm) | **UNVERIFIED, and conflicting** | probe the ground actor's bounds once |

---

## 9. CORRECTIONS TO THE BRIEF'S PREMISES

Recorded because each one would have produced a wrong fix:

1. **"what is scored, what the rating means"** — ⛔ **nothing is scored.** No rating exists
   in UE 5.8. The log string says otherwise and is stale engine prose
   (`GameModeBase.cpp:1184`, whose own comment at `:1186-1187` admits the scoring code was
   deleted).
2. **"the two branches have opposite fixes and the difference is the whole lane"** — ⛔
   **both named branches are false.** No override (§2), no rating (§1). The surviving
   branch is bucket-then-random with an encroachment drop, which is a third thing with a
   different fix.
3. **"deleting one may break `GameplayParkTests` at `:45`/`:160`"** — ⛔ **it cannot.** Those
   are `constexpr` floats in a file that never loads a level (`GameplayParkTests.cpp:45`,
   `:159-161`, `:57-59`). The real risk is the mirror image: they are **unbreakable *and*
   uninformative**.
4. **"log `bPlayRegionOnly`/portal association"** — ⛔ **`bPlayRegionOnly` does not exist in
   5.8** (0 hits in the whole Engine module). Log `PlayerStartTag`; and the portal branch is
   provably skipped, so the tag is not the mechanism.
5. **"two `PlayerStart` actors"** — ✅ correct, but the park's name table also carries
   `PlayerStart_PIEGate`, which has **no export entry** and is a leftover name. Reporting
   "three" would repeat this project's own name-table trap (`AGENTS.md` §4, CameraCut).
6. **"`PlayerStart_0` … is the design"** — ⚠ **contested.** `art_pass_park_v2.py:125-129`
   says it is deliberately **outside** the walls on the south apron, Z 200, facing the gate
   at `(0,−1150)`. Three intents are on record and they disagree (§3.5). LO decides.
7. **"an earlier finding was that a `PlayerStart` the GameMode rejected was fixed by adding
   a second one — so adding a start may itself have caused this"** — ✅ **this caution was
   right, and it is sharper than stated.** `PlayerStart_0` was never absent (§3.2); it was
   **rejected**. The added start did not cause the problem, it **suppressed the evidence**.
   The original defect is still in the level, and §6.0 means the naive repair would now
   randomise the spawn.