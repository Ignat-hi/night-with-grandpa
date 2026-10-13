# Non-determinism sweep — 2026-10-06

**Lane W14-4. READ-ONLY. One new file: this one.**
No source, content, config or existing Research file was modified. No build, no editor.

Every `file:line` below was read or measured in this session. Nothing is inherited from a brief.
Anything I could not measure is in §7 and says so in the sentence that uses it.

---

## 0. Headline

Three findings, in order of cost.

**H1 — The spawn non-determinism is real in the engine, and the project has already overridden it
deterministically.** `AGameModeBase::ChoosePlayerStart_Implementation` is a bare die roll
(`GameModeBase.cpp:1130`, `:1134`) over a candidate list built by `TActorIterator`
(`GameModeBase.cpp:1102`) with no scoring at all, and the log string that implies scoring is
vestigial prose whose own comment admits the code is gone (`GameModeBase.cpp:1184`, `:1186-1187`).
`AGrandpaNightGameMode::ChoosePlayerStart_Implementation` overrides it
(`GrandpaNightGameMode.cpp:342-437`) and picks by distance to the authored centroid
(`GrandpaNightGameMode.cpp:398`, `:410`). **The selected start is deterministic.**

**H2 — The override is deterministic and wrong, and today's soak receipt is already void because
of it.** `_staging\soakpie_arm1_051153.log.sample` records
`playerstart SELECTED label=PS_Ignat name=PlayerStart_0 loc=(2100.0,-2100.0,200.0) … engine_would_have_picked=PlayerStart_1`.
The same file records `SpawnDefaultPawnAtTransform: Couldn't spawn Pawn of type GNCharacter` ×1,
`player=(0,0,0)` on **both** `chase end` lines, `character floor datum` ×**0**, and
`night_hours` topping out at **4.002**. The deterministically chosen start is the one where no pawn
exists; the coin flip happened to land on the other one and was then discarded.

**H3 — `FMath::Rand` has exactly one call site in the whole project, and it is load-bearing.**
`GNThreat.cpp:976` seeds the threat's wander stream from the **global** stream, whose position at
that moment is perturbed by the engine's `FMath::RandRange` in `Super::ChoosePlayerStart_Implementation`.
So the antagonist's patrol sequence is not reproducible across sessions even though the spawn is.

Detail and receipts in §4–§6.

---

## 1. Controls, run BEFORE any count

The brief is right that a zero here is worthless without a positive control. Three, run first.

### C1 — `Measure-Object -Line` under-counts. **REPRODUCED.**

`Config\DefaultEngine.ini`:

| instrument | count |
|---|---|
| `[System.IO.File]::ReadAllLines` | **919** |
| `Get-Content \| Measure-Object -Line` | **887** |
| gap | **32** |

The gap of 32 on a 919-line file reproduces exactly. `Measure-Object -Line` is unusable for line
numbering here; every line number in this document comes from `[System.IO.File]::ReadAllLines`.

### C2 — `Select-String -AllMatches` returning an empty `.Matches`. **NOT REPRODUCED.**

Same file, pattern `bForceRebuildOnLoad`, proven present by
`[System.IO.File]::ReadAllText(...).Contains(...) → True`:

```
Select-String Lines count      : 4
Select-String .Matches.Count   : 4
Select-String .Matches[0].Value: 'bForceRebuildOnLoad'
```

`.Matches` populated correctly. The failure mode documented in `AGENTS.md` §2.4 did **not**
reproduce under this invocation (`-Path` + `-AllMatches` + a literal pattern, PowerShell 7). I am
recording it as **not reproduced**, not as refuted — it may depend on pattern form, encoding, or
file size. Nothing in this document relies on `.Matches.Count`.

### C3 — Positive control on the actor-count instrument, from a runtime log I did not write.

`_staging\soakpie_arm1_051153.log.sample`, read this session, contains two lines that the
instrument in §2 must reproduce:

```
playerstart candidate label=PS_Ignat           name=PlayerStart_0 loc=(2100.0,-2100.0,200.0)  dist_to_centroid=2971.3cm authored_meshes=289 centroid=(-37.2,-35.8)
playerstart candidate label=PlayerStart_PIEGate name=PlayerStart_1 loc=(-2500.0,4400.0,124.0) dist_to_centroid=5073.6cm authored_meshes=289 centroid=(-37.2,-35.8)
playerstart SELECTED label=PS_Ignat name=PlayerStart_0 … candidates=2 authored_meshes=289 engine_would_have_picked=PlayerStart_1
```

My independent binary parse of `L_ParkNight.umap` returns **`authored_meshes` = 289** static-mesh
actors and **`candidates` = 2** player starts. Both match, from two unrelated instruments (a live
PIE log and a `.umap` byte parse). **The instrument is licensed to report the other three levels.**

### C4 — Engine source is present. `Test-Path C:\Users\Ignat\UE5.8\UE_5.8` → **True**.

`GetPlayerStartRating`, searched across **126,335** engine `.h`/`.cpp` files: **0 hits**.
(The brief's "117,369 files" is not this machine's number; 126,335 is.)

---

## 2. The instrument, and why a byte scan cannot answer this question

### 2.1 What I parse

A `.umap` is a UE package. Two structures in it are independently readable and they answer
different questions, which is exactly why conflating them produces the project's recurring
"PlayerStart count" bug:

1. **The name table.** `NameOffset` / `NameCount`, then per entry: an `FString` **plus a 4-byte
   hash**. Located structurally, not by assuming a header layout (`CoreUObject`'s
   `PackageSummary.h` is absent from this engine install — I checked), by scanning for an offset
   from which `N` printable `FString`s parse cleanly and the list contains `/Script/Engine`.
2. **The `ActorsMetaData` actor roster.** UE 5.8 lets a level carry its actors as descriptors
   rather than as exports: `ULevel::GetIsLevelUsingActorsDescsFromAsset`
   (`Engine/Source/Runtime/Engine/Private/Level.cpp:2907`) reads an asset tag named
   `ActorsMetaData` (`Level.cpp:2909`), and `ActorDescContainer.cpp:112-122` parses that tag as a
   `;`-separated list of `path,class,data` records. Each record in these four maps is
   `<Level>:<Level>:PersistentLevel.<ActorName>,<ClassPath>,<payload>;`.

**Validation.** For all four maps the name table parses every entry cleanly with no byte left over,
and the end offset lands on the value the header independently reports for the next region:

| map | `NameOffset` | entries parsed | end offset |
|---|---|---|---|
| `L_ParkNight` | 673 | **363** | 10438 |
| `L_FactoryNight` | 676 | **404** | 13312 |
| `L_TowerNight` | 674 | **357** | 10738 |
| `L_HomeDawn` | 672 | **303** | 8294 |

⛔ **I did not parse the export table.** I could not locate it, and I am not going to report a
number from an instrument I did not build. "Export entries carrying an actor instance name" is
therefore **UNVERIFIED** (§7). What *is* measured, and is enough: **no actor instance name is an
FName in any of the four packages.** The park's 363 names include `PlayerStart`, `Default__PlayerStart`,
`StaticMeshComponent0`, `BrushComponent0` and 289 `/Game/Art/...` asset paths — and **zero**
numbered actor names (`_0`, `_1`, …). So the export table, whatever its offset, cannot be naming an
actor instance.

### 2.2 The counts

`PlayerStart`-classed and `SpawnPoint`-classed actors, per level, with the three counts kept apart:

| map | **name-table hits** (`PlayerStart`) | **name-table hits** (`SpawnPoint`) | **actor-descriptor entries** `APlayerStart` | **actor-descriptor entries** `SpawnPoint` |
|---|---|---|---|---|
| `L_ParkNight` | **2** — `PlayerStart`, `Default__PlayerStart` | **0** | **2** — `PlayerStart_0`, `PlayerStart_1` | **0** |
| `L_FactoryNight` | **2** — `PlayerStart`, `Default__PlayerStart` | **0** | **2** — `PlayerStart_0`, `PlayerStart_1` | **0** |
| `L_TowerNight` | **2** — `PlayerStart`, `Default__PlayerStart` | **0** | **2** — `PlayerStart_0`, `PlayerStart_1` | **0** |
| `L_HomeDawn` | **2** — `PlayerStart`, `Default__PlayerStart` | **0** | **1** — `PlayerStart_0` | **0** |

Supporting totals, same parse: roster size **314 / 227 / 108 / 50**; static-mesh actors
**289 / 196 / 77 / 19**; `SpawnPoint` **0** and any case-insensitive `spawn` substring in any actor
name or class path **0**, in all four; `PlayerStartPIE` as an ASCII string **0** in all four
(so `GameModeBase.cpp:1106-1111`, the one branch that *is* deterministic, never fires here).

**So three of the four levels ship with ≥2 unencroached-capable starts. `L_HomeDawn` ships with 1.**

### 2.3 The `PlayerStart_PIEGate` case, resolved

The brief lists `PlayerStart_PIEGate` as an example of a name-table hit with no export entry. The
measured position is different and more interesting:

- It occurs at byte offset **383885** of `L_ParkNight.umap`, **outside** the name table
  (673–10438) and **outside** the actor roster.
- It is stored as a plain `FString` (length prefix `14 00 00 00` = 20 = 19 chars + null), i.e. a
  **property value**, not an `FName`.
- C3's log line names it: **`PlayerStart_1`'s actor LABEL is `PlayerStart_PIEGate`.**
  `GrandpaNightGameMode.cpp:401-405` logs `label=%s name=%s`, and the two differ.

⛔ **So it is neither a name-table hit nor a stale actor: it is a label.** This is the same
confusion as `AGENTS.md` §2.5's "`find_actors(name=)` filters on LABEL" — a byte scan finds the
label and a reader calls it an actor name. **`PlayerStart_PIEGate` is not evidence of anything, and
"the park has three starts" is false.**

### 2.4 The premise behind `d0fe322` was false

`git show --stat d0fe322` / `git log -1 --format=%B d0fe322` this session: the commit message reads
*"MCP `find_actors(name='PlayerStart')` returned `[]`"*. The park's actor roster carries
`PlayerStart_0` (label `PS_Ignat`) and `PlayerStart_1` (label `PlayerStart_PIEGate`). **The start was
present, not absent, and not rejected.** Committing `PlayerStart_1` on that premise put a second
start into a level that already had one, and that second start is the one with the misleading
label. The `.umap` grew 585,866 → 666,675 B.

---

## 3. The engine side, read this session

`Engine/Source/Runtime/Engine/Private/GameModeBase.cpp`:

| line | what it does |
|---|---|
| `:1102` | `for (TActorIterator<APlayerStart> It(World); It; ++It)` — candidate list, in **world actor-array order** |
| `:1106-1111` | `APlayerStartPIE` wins outright and breaks — the only deterministic branch, and **0 such actors in any of the four maps** |
| `:1116` | `World->EncroachingBlockingGeometry` — the *only* filter. Binary, not a score |
| `:1130` | `UnOccupiedStartPoints[FMath::RandRange(0, Num-1)]` |
| `:1134` | `OccupiedStartPoints[FMath::RandRange(0, Num-1)]` |
| `:1184` | `"FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with positive rating"` — **0 hits in all four `.umap`s and 0 in the soak log; nothing reaches it** |
| `:1186-1187` | *"there was a complex chunk of code that in the end always resulted in this, so we may as well just short cut it down"* |

`TActorIterator` walks `State->ActorArray`
(`Engine/Source/Runtime/Engine/Public/EngineUtils.h:318-330`, `:569-580`) — the world's actor
array, whose order is **load order**, not authoring order. So even the *candidate list* is
unordered before the coin flip is applied.

---

## 4. Non-determinism sources in the project, classified

### 4.1 `FMath::Rand` / `RandRange` / `RandHelper` — the complete list

Exhaustive `Select-String` over `Source/**` for `FMath::Rand|FMath::RandRange|FMath::RandHelper|FMath::RandPointInRange|FMath::VRand`:

| `file:line` | text | classification |
|---|---|---|
| `GNThreat.cpp:976` | `RandStream.Initialize(FMath::Rand());` | **LOAD-BEARING** — see §4.2 |
| `GNAudioDirector.cpp:424` | comment | not code |
| `GNAudioDirector.h:1334` | comment | not code |
| `GNLoadingScreen.cpp:466` | comment (*"NOT FMath::Rand"*) | not code |
| `GNLoadingScreen.cpp:475` | comment (*"rather than FMath::Rand"*) | not code |
| `GNSpatialDownmix.h:240` | comment (*"No FMath::Rand"*) | not code |

**One call site. One. Everything else is prose saying the project avoided it.**

### 4.2 `GNThreat.cpp:976` — load-bearing, and it makes an existing receipt non-reproducible

- `GNThreat.cpp:976` (in the `AGNThreat` constructor) seeds `RandStream` from the **global**
  `FMath` stream.
- `GameModeBase.cpp:1130`/`:1134` draw from that same global stream, and `GrandpaNightGameMode.cpp:347`
  calls `Super::ChoosePlayerStart_Implementation(Player)` **first**, on every spawn.
- The number of `RandRange` calls there is 1 or 2 depending on which of `UnOccupiedStartPoints` /
  `OccupiedStartPoints` is non-empty (`GameModeBase.cpp:1128-1135`), i.e. depending on
  `EncroachingBlockingGeometry` results at that moment.
- `RandStream` then drives the wander destination (`GNThreat.cpp:1910-1912`) and the no-player
  retreat vector (`GNThreat.cpp:1980`).

**Consequence:** the antagonist's meander sequence — and therefore every
`GNLogNavRequest` destination that carries it — is a function of a seed that depends on how many
coin flips the spawn path happened to make. It cannot be re-derived by re-running.
See §6.

### 4.3 `TActorIterator` — 10 sites, classified

| `file:line` | picks | classification |
|---|---|---|
| `GrandpaNightGameMode.cpp:321` | sums `AStaticMeshActor` positions into the **centroid** (`:328-329`), then divides (`:334`) | **LOAD-BEARING, subtly.** `double` addition is **not associative**; the summation order is `TActorIterator` order, so the centroid's low bits can differ run to run. It wins only if two candidates are within float noise (`:410` `<`) — measured today at 2971.3 vs 5073.6 cm, so no tie in practice. |
| `GrandpaNightGameMode.cpp:360` | builds the candidate list for the deterministic pick | harmless *as a set*; order matters only for the tie-break at `:410`, and the comment at `:407-409` documents `<` (not `<=`) as the deliberate choice. |
| `GrandpaNightGameMode.cpp:731` | **first** `AGNThreat`, `break` at `:733` | harmless here — each level's roster has exactly **1** `GNThreat` (measured, §2.2), so there is nothing to choose |
| `GrandpaNightGameMode.cpp:2291` | **first** *playing* `AGNShotDirectorActor` | harmless — 0 such actors measured in the four rosters, so the loop runs to the end and returns false |
| `GrandpaNightGameMode.cpp:2322` | **any** existing `AGNCutsceneEndpoint` | harmless — existence check, not a pick; 0 in the rosters |
| `GNShotDirector.cpp:483` | **first** actor carrying a tag | **LOAD-BEARING in principle.** With ≥2 actors sharing a `FName` tag, the winner is world-array order. No measured level has duplicate tags, so no receipt depends on it today. |
| `GNUIStatics.cpp:87` | **first** enabled `AGNThreat` | harmless — 1 threat per level (measured) |
| `GNVerbDriver.cpp:1477` | **first** existing driver, re-arms and returns | harmless — re-arms *every* match it finds? No: it re-arms the first and returns `false`; a second driver would go un-re-armed. 1 driver per level. |

### 4.4 `TMap` / `TSet` iteration where order reaches a result

| `file:line` | what | classification |
|---|---|---|
| `GNAudioDirector.cpp:2525` | iterates `ClipCache` (`TMap<FName,…>`) to build `Evictable` | **LOAD-BEARING.** `:2534` sorts descending by PCM size with `SizeA > SizeB`; equal-size music clips keep **hash order**, and hash order follows the *load* sequence into `ClipCache`, which follows gameplay. Which equal-size clip is evicted first changes run to run. Only fires when the music cache exceeds `MaxMusicCacheMb` (`:2470`, `:2491`). |
| `GNModuleBoundaryTests.cpp:193`, `:229`, `:237` | `IFileManager::FindFiles` (raw `readdir` order, **unsorted**) → `Manifests.AddUnique` (`:234`, `:241`) → `:246` iterates → `:199` `OutMap.Add` | **LOAD-BEARING in principle.** If two `.uplugin` files declare the same module name with different categories, the last one in **filesystem order** wins the `TMap` value, and `IsForbiddenType` (`:402`) can flip. Low probability, and the test has no sort here. |
| `GNCutsceneReceiver.cpp:849` | `TObjectIterator<UGNCutsceneReceiver>`, takes the **first** at `:854` | **LOAD-BEARING with ≥2 receivers.** `TObjectIterator` order is UObject-array (creation) order. The code counts duplicates and warns (`:864`), so this is a known shape — but it is console-command-driven and no receipt depends on it. |
| `GNClothCollectionAuthor.cpp:3512` | `TMap<uint64,int32> Uses` → fills `LenM` → **`:3525 LenM.Sort()`** → reads `[0]` / `[N-1]` (`:3529-3530`) | **harmless, and this is the correct pattern.** Full sort before min/max makes the TMap order irrelevant. Contrasts with `GNAudioDirector.cpp:2534`, which sorts but leaves ties. |
| `GNAudioDirector.cpp:2479`, `:2786` | `ClipCache` → `int64` sum | harmless — integer addition is commutative, result order-independent |
| `GNCutsceneReceiver.cpp:224` | `TMap` → `Described` → **`:229 Described.Sort()`** | harmless — sorted before display |
| `GNModuleBoundaryTests.cpp:391` | `TArray<TPair<…>>` (not a hash container) | harmless |
| `GNGameUserSettings.h:1504` `UnresolvedAudioTierPackages` (`TSet`) | `:3415`, `:3419`, `:3518`, `Reset` at `:2523`/`:3347`/`:3389` | harmless — **never iterated**, only `Contains`/`Add` |
| `GNAudioDirector.cpp:2498` `TSet<FName> Live` | `:2528 Live.Contains` | harmless — never iterated |
| `GNUIStatics.cpp:399-400` | `TMap<FName,…> KeysByAction` + explicit `ActionOrder` array (`:399`, `:416`) | harmless — **and explicitly defended**, comment at `:396-398`: *"TMap iteration order is not specified and a controls list that reorders itself is a bug report"* |
| `GNClothCollectionAuthor.cpp:684` `TMap<FName,uint16>` | filled at `:688`, never iterated | harmless |
| `GNVoiceSubsystem.h:220`, `GNAudio24.h:162`, `GNAudioDirector.h:1226`/`:1237`, `GNCutsceneEndpoint.cpp:45`/`:367`, `GNPhysicalMaterialAuthor.h:159`/`:199` | declarations; `Find`/`Contains` access only | harmless |

### 4.5 `Sort` comparators — every call site in `Source/**`

| `file:line` | comparator | strict weak ordering? |
|---|---|---|
| `GNVerbDriver.cpp:223` | `A.StartTimeSeconds < B.StartTimeSeconds` on a `StableSort` | **Yes, and stable.** The comment at `:217-222` correctly says `TArray::Sort` is not stable and that the default script's crouch+walk / sprint+walk pairs depend on authored order. This is the one comparator in the project that was thought about. |
| `GNAudioDirector.cpp:2534` | `SizeA > SizeB` | Yes (no NaN), but **ties are left to hash order** — see §4.4 |
| `GNLoadingScreenTests.cpp:390` | `A.Contrast > B.Contrast` | Yes, but ties permute. Consumers only ask "is any cluster significant", and equal contrast ⇒ equal significance, so the verdict is insensitive. Harmless. |
| `GameplayHomeTests.cpp:221`, `GNAudioDirectorTests.cpp:324`, `GNClothAssetTests.cpp:267`, `GNClothAssetTests.cpp:1777`, `GNClothCollectionAuthor.cpp:418`, `:3525`, `GNCutsceneReceiver.cpp:229`, `GNMenuSystem.cpp:1615`, `:1648` | default `Sort()` on `FString`/`FName`/`int32`/… | harmless — total orders on primitives and lexicographic on strings |

**No comparator in the project violates the strict weak ordering requirement.** That was the question
asked; the answer is no.

### 4.6 Deterministic RNG — the contrast that makes §4.1 legible

`GNAudioDirector.cpp:426` seeds its `RandStream` with
`FCrc::StrCrc32(TEXT("GNAudioDirector.v1"))` — a **constant**, not the global stream. The comment
at `GNAudioDirector.h:1334` states the intent: *"so the director never perturbs the global
`FMath::Rand` stream"*. Its three `RandStream.RandRange` clip picks (`:936`, `:1074`, `:1129`) all
index `TArray<TArray<FName>>` pools — **indexed arrays, not hash containers** — so the pool order
is authored and the draw sequence is a pure function of the event sequence.

`GNThreat.cpp:976` is the one place that does **not** keep that discipline, and it is the one that
costs reproducibility.

### 4.7 Asset-registry / directory enumeration

| `file:line` | order | verdict |
|---|---|---|
| `GNGameUserSettings.cpp:3283` | `IAssetRegistry::GetAssets(Filter, Found)` — registry order, not specified | **harmless**: only `Found.Num() > 0` is consumed (`:3293`). `bIncludeOnlyOnDiskAssets = true` (`:3280`) makes the *content* deterministic even though the order is not. |
| `GameplayHomeTests.cpp:220-221` | `FindFiles` then `Found.Sort()` | harmless — sorted |
| `GNAudioDirectorTests.cpp:323-324` | `FindFiles` then `Found.Sort()` | harmless — sorted |
| `GNModuleBoundaryTests.cpp:295`, `:298` | `FindFilesRecursive` into `Manifests`, **not sorted** | see §4.4 |

No hash-order dependency over asset names reaches a shipped receipt.

### 4.8 Others checked and clean

`FGuid::NewGuid` — 1 hit, a comment (`GNClothCollectionAuthor.cpp:3963`). `FDateTime::Now`,
`std::rand`, `random_device`, `FFloatRandomStream` — **0 hits**. `FPlatformTime` appears only as a
monotonic rate-limit clock (`GNAudioDirector.cpp:920`, `:2792`), which is a real-time gate and
introduces genuine timing jitter — **but it gates, it does not select**, so it changes *when* a
footstep plays, not which night outcome occurs.

---

## 5. Receipts at risk

Ordered by how much a reader would be misled.

### R1 — `_staging\soakpie_arm1_051153.log` (+ `.sample`) — **ALREADY VOID**

`AGENTS.md` §4's sustained-RT row cites this as *"4/4 full nights … 364 s each … ~24.3 min
GPU-active … 0 `RHIInterruptThread`, 0 GPU-crash markers"*. Measured in that file:

| probe | count |
|---|---|
| `SpawnDefaultPawnAtTransform: Couldn't spawn Pawn of type GNCharacter` | **1** |
| `player=(0,0,0)` on `chase end` lines | **4** (and 2 distinct `chase end` lines) |
| `character floor datum` | **0** |
| `OnNightSurvived` / `night survived` | **0** / **0** |
| max `night_hours` reached | **4.002** |
| `threat nav=` | **0** |

Both chases read `outcome=Captured elapsed=0.33s of 20.0s contact=0cm`. This is a **night with no
player**, the same defect class `AGENTS.md` §4 already flags for the older
`OnNightSurvived` receipt — except this one is dated **07.10.2026 05:16** and is the *current*
RT-soak receipt. `GrandpaNightGameMode.cpp:327` already narrates this exact failure mode.

⛔ It is not a flaky environment: the `playerstart SELECTED` line in the same file shows the
deterministic override chose `PlayerStart_0` at (2100,-2100,200) and the engine's coin flip
returned `PlayerStart_1`.

**This is the single most valuable line in this document.**

### R2 — every `playerstart SELECTED … engine_would_have_picked=…` field — non-reproducible by construction

Emitted at `GrandpaNightGameMode.cpp:427-434` from `SuperPick` (`:347`). It is a coin flip and will
differ on the next run **even when everything else is identical.** Any receipt that quotes
`engine_would_have_picked` as a finding is quoting a die roll. Quote
`dist_to_centroid` and `candidates` instead — those are the load-bearing numbers.

### R3 — threat patrol / nav destinations — non-reproducible

Per §4.2, `GNThreat.cpp:1910-1912` is driven by a seed whose position in the global stream depends
on how many `FMath::RandRange` calls the spawn path made. Any receipt quoting a **specific**
`threat nav=… goal_nav=(x,y,z)` coordinate for the Wander state cannot be re-derived. Receipts
quoting only aggregate counts (`move requests = N`, `FAILED_DEST path=Y`) are safe.
⛔ `_staging\soakpie_arm1_051153.log` has `threat nav=` ×**0** — this one is not exercised there.

### R4 — `GameplayTowerTests.cpp:881-886` — **NOT at risk; the brief's premise is wrong**

The brief lists this as "2 starts hardcoded … so its spawn is non-deterministic too". The line
numbers are right, the conclusion is not. The test's own comment at `:873-880` says:

> *"Both AUTHORED starts, so the claim does not depend on which one the engine picks. … which one
> wins is UNVERIFIED — which is precisely why this asserts about BOTH."*

The test already asserts about both starts and is therefore **immune**. This is a test that was
written *around* the non-determinism rather than being broken by it — the opposite of `d0fe322`.

### R5 — navmesh receipts — **safe**

Every navmesh figure in the project (`441/441 on-mesh`, `840/840 adjacency`, `ISLANDS=1`,
`agent radius 44.0`) is a function of level geometry and the baked agent config. Nothing in §4
touches it. The spawn picker runs after the bake and cannot influence it.

### R6 — audio receipts — **conditionally safe**

Footstep/pitch/volume jitter is drawn from the constant-seeded `RandStream` (§4.6), so it is a pure
function of the event sequence. **Exception:** `GNAudioDirector.cpp:2525-2534` — if the music cache
ever exceeds `MaxMusicCacheMb`, which equal-size clip is evicted is hash-ordered and a clip could
fail to start. `started=1` receipts taken under that condition would not re-derive. I cannot say
whether the cap has ever been hit — **UNVERIFIED** (§7).

### R7 — framing / screenshot receipts — **UNVERIFIED, and the risk is real**

If a capture was taken with a player pawn, the player's position depends on which start won. But
today's R1 finding means at least one recent run had **no pawn at all**, so any framing receipt
carrying `player=(0,0,0)` is a void capture, not a framing of the game. I did not open the PNGs
(`Saved\shots\`, `_staging\shots\`) this session — out of scope for a lane with no editor.

---

## 6. What I did NOT do, and why

- **No export-table parse.** §2.1. Instrument not built; not reported.
- **No editor, no build, no `MCP :8000`.** Read-only lane.
- **No PNG inspection.** §5 R7 is left UNVERIFIED rather than guessed.
- **No `git` mutation.** `git show`/`git log` only.

---

## 7. UNVERIFIED register

| # | Claim left open | Why |
|---|---|---|
| U1 | "Export entries carrying an actor instance name" for all four maps | Export table not located. Bounded by the measured fact that no actor instance name is an `FName` in any package (§2.1). |
| U2 | Whether the `ActorsMetaData` roster is **complete** — i.e. whether a placed actor with no metadata entry could be missing | Cross-validated against a live log only for the park (`authored_meshes=289` vs my 289). Factory/Tower/Home have no runtime corroboration this session. |
| U3 | Whether `MaxMusicCacheMb` (`GNAudioDirector.cpp:2470`) has ever actually been exceeded | R6 is conditional on it. |
| U4 | Whether any level has two actors sharing an `FName` tag (`GNShotDirector.cpp:483`) | Tag data is inside the actor payload; not decoded. |
| U5 | Whether `author_cutscenes.py:716`'s assertion that engine source is absent is still in the file and still false | Out of this lane's remit; `C4` shows engine source present. Not edited. |
| U6 | Framing / screenshot receipts' pawn state (§5 R7) | No PNGs opened. |
| U7 | Whether the `Select-String -AllMatches` empty-`.Matches` failure in `AGENTS.md` §2.4 exists in some other invocation form | C2 did not reproduce it. Not refuted either. |
| U8 | Whether `L_FactoryNight`'s 2 starts are both unencroached at spawn time | `EncroachingBlockingGeometry` (`GameModeBase.cpp:1116`) is a runtime verdict; it needs a run. |

---

## 8. If someone picks this up: the three cheapest high-value moves

1. **Re-run the arm-1 soak and grep `Couldn't spawn Pawn` and `player=(0,0,0)` before believing any
   of it.** One `Select-String`, and it decides whether R1 is a stale file or a live regression.
2. **Decide what `L_ParkNight`'s start should be, on purpose, not by coin flip.** The override is
   deterministic; it currently picks the start where the pawn does not spawn. Either fix
   `PlayerStart_0`'s collision at (2100,-2100,200) or make the override prefer the start that
   actually yields a pawn — and log which rule fired, because the log line already has the slot.
3. **Seed `GNThreat` from a constant like `GNAudioDirector.cpp:426` does**, instead of
   `FMath::Rand()` at `GNThreat.cpp:976`. One line, and the entire wander/nav receipt class
   becomes re-derivable.