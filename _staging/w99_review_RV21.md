# RV21 review — GNLoadingScreenTests.cpp and GameplayHomeTests.cpp

- **Lane:** RV21. **Read-only.** No source file was edited, deleted, renamed or created. This report is the only file written. No build, no editor launch, no commit.
- **Date:** 2026-12-06. Project `E:\GNight`, engine **UE 5.9.0** (`E:\fortnite\UE_5.9`, `Engine/Build/Build.version`).
- **Files reviewed in full:** `Source/GrandpaNight/Tests/GNLoadingScreenTests.cpp` (2301 lines) and `Source/GrandpaNight/Tests/GameplayHomeTests.cpp` (2240 lines). Every finding below was re-read in this session at the line cited.
- **Cross-checked this session:** `GNLoadingScreen.h/.cpp`; `GrandpaNightGameMode.h/.cpp`; `Character/GNCharacter.h/.cpp`; `GNThreat.h`; `GNAudioPlayMap.cpp`; `Config/DefaultEngine.ini`; UE 5.9 engine source (`World.cpp`, `WorldSettings.cpp`, `GameModeBase.cpp`, `GameStateBase.cpp`, `GameMode.cpp`, `Actor.cpp`, `NavigationSystem.h`, `NavigationTypes.h`, `CoreRedirects.cpp`, `AudioDevice.cpp`); suite logs `_staging/testrun_w91e_rhi.log` (RHI, 2026-11-05) and `_staging/testrun_w98b_nullrhi.log` (nullrhi, 2026-11-08); on-disk listings of `Content/Art/Home` and `Content/GrandpaNight/Maps`.
- **Baseline:** both files are **green in both populations**, 0 Fail. RHI (`w91e`): 13/13 Loading + 11/11 Home Success. nullrhi (`w98b`): 12/13 Loading (the NonNullRHI render test is not listed) + 11/11 Home Success. The single red in those runs is the intentional `GNChase.*EscapeAndLoseGatesResolveAgainstRealLevels`, outside these files. **No `CONTRACT NOT EXERCISED` warning originates from either file**; the four in the logs are `GNChaseTests` / `GameplayTowerTests`.

**Findings: 17 (1 High, 8 Medium, 8 Low).** Findings 1–9 are the material ones; 10–17 are small but real.

---

## 1. [HIGH] The render-contrast test's "pool" locator swallows any significant element in 1.5:1..7.5:1 — the file's own guarantee is false

- **Where:** `GNLoadingScreenTests.cpp:2073-2074` (`PoolLuminanceFloor = 1.5f`, `PoolLuminanceCeiling = 7.5f`), `:2098-2099` (the in-band branch), `:2138-2143` (the pool verdict), `:2116-2121` (the falsifiability claim), `:2092-2094` (the bar-track/rain figures). All re-read this session.
- **What is wrong:** every significant cluster with contrast in `[1.5, 7.5]` is counted as a pool cluster, **excluded from `WorstContrast`**, and folded into `PoolPeakContrast`; the pool verdict then asserts `PoolClusters >= 1 && PoolPeakContrast < 3.0f`. The same comment block says the bar track is **3.30:1** and the faintest rain **3.00:1** — both inside the band — and claims *"add a faint rule and step two fails and names that"* (`:2118-2121`). That claim is false:
  - a new rule at **2.0:1** enters the band, does not change `PoolPeakContrast` (the pool's 2.44 dominates), is excluded from `WorstContrast`, and the screen stays green;
  - a new element at **3.1:1** makes the pool verdict fail and **names the pool**, sending the fixer to the wrong element.
- **Failure scenario:** add a 2.0:1 decorative rule or divider of ≥461 px (the significance threshold, `(DrawW*DrawH)/2000`). `WorstContrast` never sees it, `PoolPeakContrast` stays 2.44 < 3.0, `Significant` rises, and every render assertion passes. The exact class the test exists to catch — a faint non-text element — ships green.
- **Why the band is stale:** its justification (`:2064-2072`) derives 6.6:1 at the pool centre from `1-(1-0.045)^7`, the pre-dimming palette. The current `GNLoadingPrivate::Pool` is `(0.0104, 0.0092, 0.0079)` (`GNLoadingScreen.cpp:167`) and the pool measures **2.44:1** — the 156 432 px cluster in `_staging/testrun_w91e_rhi.log:6876`. A ceiling near 2.9 would still find it and would stop swallowing the bar track and the rain.
- **Evidence:** test lines above; `GNLoadingScreen.cpp:167` (palette), `:328` (`BarTrack ... 3.30:1`, the project's own arithmetic); `w91e_rhi.log:6872-6876` (the five significant clusters: 15.54 / 14.37 / 11.53 / 11.28 / **2.44**, the last being the pool). This is the project's only contrast gate (AGENTS.md §4.1).
- **Confidence:** **high** (code + measured render).
- **Minimal fix:** narrow the band to the pool's measured range (≈1.5..2.9), or locate the pool by its known 340×460 rect/palette instead of by contrast; add a synthetic faint-cluster control that must be rejected.

## 2. [MEDIUM] The negative-delta dwell assertion cannot fail

- **Where:** `GNLoadingScreenTests.cpp:1371-1378`, on the cold screen established at `:1307-1335`.
- **What is wrong:** `Before = GetCompletionDwellRemaining()` is **0** because `GNLoadingDwellRemaining` returns 0 whenever `bIsComplete` is false (`GNLoadingScreen.cpp:600-615`); after `AdvanceDwell(-10.0f)` the state is still `NoSource`, so the getter is 0 again. The assertion is `0 == 0`.
- **Failure scenario:** delete the guard `SecondsInState += FMath::Max(0.0f, InDeltaSeconds)` (`GNLoadingScreen.cpp:1740`) and make it `+= InDeltaSeconds`. The test still passes, although the clock now runs backwards and a completed screen can be un-completed — the precise failure the test's comment (`:1365-1370`) says it prevents.
- **Evidence:** `GNLoadingScreen.cpp:600-615` (early return 0), `:1727-1743` (`AdvanceDwell`), `:1748-1758` (getter).
- **Confidence:** **high**.
- **Fix:** assert on a screen driven to `Complete` through a real `FStreamableHandle` — the file already has that path in `IsSafeWhenNothingCallsIt` (its own comment at `:1306-1310` says so) — or expose `SecondsInState` through a test accessor.

## 3. [MEDIUM] The height-clipping check is a test-side restatement of production row metrics, so a product font/row change ships green

- **Where:** `GNLoadingScreenTests.cpp:197` (`ExpectedLockupHeight = 210.0f`), `:208-217` (`LockupRows`: 13/46/15/1/3/30 + gaps), `:235-243` (`SummedHeight` IIFE), `:1642-1681` (the three-way assertions and 15% margin).
- **What is wrong:** the row heights are **copied** from the `.cpp`'s font sizes; production does not expose them — `GNLoadingScreen.h` exposes only `GNLoadingMinimumViewportWidth()` (`:875`), and the test's own namespace comment (`:71-83`) says the layout constants live in an anonymous namespace in the `.cpp`. The comment at `:180-184` claims the two copies *"are supposed to DISAGREE when one of them is wrong"*, but they can only disagree when `GNLoadingLockupRect(...).SizeY` (the declared `ColumnHeight`) changes. A product-only change to `OverlineSize` / `AreaSize` / `StatusSize` or a row gap leaves the test's `SummedHeight` at 174 and the declared 210 untouched; the assertion stays green while the **real** row sum grows.
- **Failure scenario:** raise the hero font 46 → 60 in the `.cpp`. The real sum becomes 188 and still fits; raise a status/percentage row or a gap as well and it crosses 210 while the test's model still says 174 ≤ 210. The percentage row clips. The render test cannot catch it either: in `NoSource` the percentage text is empty (`MakesNoNumberWithoutASource`), so the clipped row removes no cluster — the four text clusters in `w91e:6872-6875` are the other rows.
- **Evidence:** test lines; `GNLoadingScreen.h:875`; `w91e_rhi.log:6872-6876`.
- **Confidence:** **high** for the blind spot; the exact triggering edit is hypothetical.
- **Fix:** expose the row metrics (or a `GNLoadingContentHeight()` composed from them) from production and assert against that; keep the restated sum as a design pin only.

## 4. [MEDIUM] `FScopedDeferredBeginWorld` never dispatches BeginPlay — the fixture's "shipping behaviour" and latch-ordering hazard are not exercised

- **Where:** `GameplayHomeTests.cpp:471-497` — `ORDER MATTERS` at `:475`, `// BeginPlay dispatches to every actor the world owns` at `:487-489`, `World->SetBegunPlay(true)` at `:490`, the latch at `:492`, the post-latch check at `:493-497`. Used at `:1023`.
- **What is wrong:** `UWorld::SetBegunPlay(bool)` (`World.cpp:4947-4957`) only assigns `bBegunPlay` and broadcasts `OnBeginPlay` (`World.h:1328-1330`, `:1454`) — it does **not** call `BeginPlay` on any actor. Actor dispatch lives in `AWorldSettings::NotifyBeginPlay()` (`WorldSettings.cpp:336-353`), reached only through `UWorld::BeginPlay()` (`World.cpp:6155`) → `GetAuthGameMode()->StartPlay()` (`GameModeBase.cpp:204-207`, `GameState->HandleBeginPlay()`) → `AGameStateBase::HandleBeginPlay()` (`GameStateBase.cpp:209-213`). The fixture never calls `UWorld::SetGameMode` (`AuthorityGameMode` stays null), never spawns a `GameState`, and never calls `StartPlay`; the only engine subscription to `OnBeginPlay` in the 5.9 tree is a plugin's bandwidth visualizer (`ClientBandwidthDebugVisualizer.cpp:78`).
- **Consequence:** `AGrandpaNightGameMode::BeginPlay` (`GrandpaNightGameMode.cpp:661-665`) never runs, so:
  (a) `PlayerCharacter` is never overwritten — the *"a latch written before SetBegunPlay is silently overwritten with null"* hazard at `:475-479` cannot occur, and the post-latch check is vacuous with respect to its stated failure;
  (b) `SpawnThreat()`, `PresentMainMenu()`, `SpawnCutsceneEndpoint()` never run, so `Threat` is null in the test;
  (c) `TriggerDeath`'s `GetAuthGameMode` lookup (`GNCharacter.cpp:2181+`) returns null, so `NotifyPlayerDied` is not exercised.
- **What remains valid:** the core assertion at `:1081-1086` **is** load-bearing. With the pawn latched and `IsDead()` true, removing the `IsDead` poll at `GrandpaNightGameMode.cpp:2648` would leave the beat open and the test red. The finding is that the fixture's documented purpose and its `ORDER MATTERS` paragraph are false, not that the test verifies nothing.
- **Evidence:** engine lines above (5.9 source read this session); `GNCharacter.cpp:2181-2185`; the test is `Success` with no skip warning in both logs (`w91e` / `w98b`).
- **Confidence:** **high**.
- **Fix:** make the fixture run the real lifecycle (spawn a `GameState`, set the GameMode as authority, `StartPlay`) — verifying first that `PresentMainMenu`/`SpawnThreat` behave in a synthesized world — or delete the false comments and label the fixture honestly as a bare latch. The same `SetBegunPlay` premise appears in sibling fixtures per this file's own note at `:386` (`GNChaseTests.cpp:524`); that is outside this lane but is the same defect class.

## 5. [MEDIUM] A fixture failure is a green test: `SkipWithReason` warns and returns true

- **Where:** `GameplayHomeTests.cpp:203-208` (`AddWarning("CONTRACT NOT EXERCISED (this is not a pass): ...")` then `return true`), used at `:1026` and `:1033-1046`.
- **What is wrong:** the project's only fall-death test reports **Success** when the world cannot be created or the latch is null. Its own message says *"THE FALL-DEATH CONTRACT REMAINS UNEXERCISED AND THIS IS NOT A PASS"* (`:1035-1039`), but the return value makes it a pass in the automation count; warnings are not failures in the suite arithmetic.
- **Precedent, and it is measured:** the project already lost a week to this exact shape — `_staging/testrun_w91e_rhi.log:5140` records the `GNChaseTests` `SkipWithReason` being missed because it is *"lexically inside a helper … AddWarning then `return true`, so a body-level grep for AddInfo / AddWarning / SkipWithReason returns ZERO across the whole suite. The helper has to be resolved by hand. That is why this one was missed for a week."* The Home helper has the same shape and the same grep blind spot.
- **Failure scenario:** a refactor makes `SpawnActor<AGNCharacter>` return null or the latch stop taking. The suite stays green with one hidden warning; the fall-death contract is unexercised and nobody sees it.
- **Evidence:** lines above; `w91e:5140`.
- **Confidence:** **high**.
- **Fix:** `AddError` + `return false` for infrastructure failures (world creation, latch); reserve warnings for genuinely environment-dependent gaps, and make the run script fail on them.

## 6. [MEDIUM] "No beat is authored after 3.0 h" is computed from rows 0 and 1 only

- **Where:** `GameplayHomeTests.cpp:867-876` (`MaxTriggerHour = FMath::Max(ChaseBeatRules[0].TriggerGameHour, ChaseBeatRules[1].TriggerGameHour)`; assertion at `:875`).
- **What is wrong:** the row-count assertion above tracks the reflected enum window (`ExpectedRowCount = LastRealBeat - FirstRealBeat + 1`, `:813`) and the per-beat loop (`:824-846`) checks a rule exists for every enum value. Add a third beat and a third row at **4.0 h**: the count expects 3 and gets 3, the loop resolves all three, and `MaxTriggerHour` still reads **3.0** — the assertion *"no beat is authored after 3.0 h"* is green with a beat authored at 4.0 h. The consequence text in the count assertion even says a Home row requires this test to be rewritten, but nothing fails to force it.
- **Evidence:** lines above; `FindChaseBeatRule` at `GrandpaNightGameMode.cpp:2317` indexes `ordinal - 1` (`:2396`), so a third row is a valid product state.
- **Confidence:** **high**.
- **Fix:** compute the max over all `ChaseBeatRules` (or over the scanned window), not over `[0]` and `[1]`.

## 7. [MEDIUM] The Home file's header contradicts its own test 8 and carries stale disk facts

- **Where:** `GameplayHomeTests.cpp:53-65` and `:86-87`.
- **What is wrong:**
  - `:86-87`: *"SO THE LEVEL NAMES A CORRIDOR AND A STAIRWELL BUT SHIPS NEITHER. That is the single most important gameplay fact about this level, and test 8 pins it."* **Test 8 (`:1450-1614`) retracts exactly this**: the flight is inside `SM_Home_Floor` (`:1406-1418`, `:1486-1490`), `TP_Stairwell` was added (`:1428-1434`), and `HZ_H2_Corridor` exists (`:1436-1445`). A reader who trusts the header learns the opposite of what the file proves 1 300 lines below.
  - `:60-62`: *"Content/Art/Home holds 20 files: those 19 plus SM_Home_Ground_W3.uasset at 1 375 B"*. Measured this session: **19 files**, all `SM_Home_*`, and `SM_Home_Ground_W3.uasset` **does not exist**. Test 8's own comment (`:1492-1498`) says W3 and its two Tower siblings were deleted and asserts `StaticMeshCount == 19`.
  - `:53-54` and `:80-81`: map sizes 145 245 B / 147 520 B; the file on disk is **200 583 B** (mtime 10-17 15:14).
- **Evidence:** `ls Content/Art/Home` (19 entries); `ls -l Content/GrandpaNight/Maps` (L_HomeDawn 200 583 B); test 8 text; AGENTS.md §4 Home row (200 583 B).
- **Confidence:** **high**.
- **Fix:** rewrite the header (or replace it with a pointer to test 8's correction) and drop the W3 sentence and the map sizes.

## 8. [MEDIUM] The Phase 4 GDD reference the test pins does not resolve, and the fall-death header's GDD line is wrong too

- **Where:** `GameplayHomeTests.cpp:1348-1350` (three Phase 4 rows pinned to `"GDD.md:163"`, asserted at `:1352-1359`) and `:974` (`GDD.md:169 «падение = смерть»`).
- **What is wrong:** `GDD.md:163` is `| PuddleSplash_60s.flac | 48 000 Гц / 2 ch / 24 bit | 60.00 с |` — a row of the §5 audio-source table. Phase 4 is **§10, `GDD.md:206-208`**. `«падение = смерть»` is at **`GDD.md:232`** (the CHASE_2 line), not `:169`; `:169` is the `Итог` paragraph of the audio table.
- **Why it matters:** the product rows carry the same wrong ref (`GNAudioPlayMap.cpp:229`, `:234`, `:236`) and the test asserts `GetBeatGddRef` equals it, so the suite certifies a citation that points at the wrong line. The file's stated purpose is to keep log/report refs synchronised; synchronised to a wrong position is worse than unsynchronised.
- **Evidence:** `awk` of `GDD.md:160-170`, `:206-210`, `:232`; `grep` of `GNAudioPlayMap.cpp`.
- **Confidence:** **high**.
- **Fix:** re-point the product rows to GDD §10 (or wherever the beats are actually specified) and update the pinned strings; re-point the fall header to `GDD.md:232`.

## 9. [MEDIUM] `file:line` citations are stale throughout both files — including the Home file's own "corrections" block, which is now wrong in every entry

- **Where and current line, each re-read this session:**
  | Test citation | Current location |
  |---|---|
  | `GrandpaNightGameMode.cpp:233` (BeginPlay writer), cited at `:385`, `:468`, `:476`, `:1041` | **`:665`** |
  | `GrandpaNightGameMode.cpp:1602` / `:1602-1606` (IsDead poll), cited at `:401`, `:983`, `:996`, `:1009`, `:1044`, `:1073` | **`:2648`** |
  | `GrandpaNightGameMode.h:292` (StartChaseBeat public), cited at `:712`, `:894`, `:1057` | **`:370`** |
  | `GrandpaNightGameMode.cpp:131` (`ChaseBeatRules.SetNum(2)`), cited at `:705` | **`:152`** |
  | `GrandpaNightGameMode.cpp:1321-1348` (`FindChaseBeatRule`), cited at `:790` | **`:2317`** |
  | `GrandpaNightGameMode.h:327` (`RealSecondsPerGameHour`), cited at `:934` | **`:405`** |
  | `GNCharacter.cpp:722` (Landed), cited at `:977`, `:990` | **`:894`** |
  | `GNCharacter.cpp:730` (drop test), cited at `:978`, `:1065` | **`:902`** |
  | `GNCharacter.cpp:1628` (TriggerDeath), cited at `:980` | **`:2181`** |
  | `GNCharacter.h:1067` (FallDeathHeight), cited at `:979`, `:993` | **`:1311`** |
  | `GNCharacter.h:516` (public TriggerDeath), cited at `:981` | **`:757`** |
  | `GNCharacter.h:536` (protected section), cited at `:93` | **`:777`** |
  | `GNCharacter.h:616` / `:681` / `:688` (battery/noise constants), cited at `:96-98`, `:374-376`, `:1597`, `:1607` | **`:857` / `:922` / `:929`** |
  | `GNCharacter.h:608` (battery capacity), cited at `:1596` | **`:849`** |
  | `GNCharacter.cpp:1527-1531` ("the reasoning"), cited at `:1610` | not there; `:1527` is the tail of `HandleListenStart` |
  | `AudioDevice.cpp:4937` (GetAudioVolumeSettings), cited at `:2023` | **`:3652`** in the 5.9 tree (caller at `:5002`) |
  | `NavigationTypes.h:517` / `:451` / `:455`, cited at `:1246-1254` | **`:518` / `:452` / `:456`** |
  | `NavigationSystem.h:418` / `:383` / `:801`, cited at `:1241-1249` | header moved to `Runtime/NavigationSystem/Public/NavigationSystem.h`; member `:423`, accessor **`:824`** |
  | `CoreRedirects.cpp:3945-3946` (ReverbVolume redirect), cited at `:1900` | **`:3950-3951`** in 5.9 |
  | `GNLoadingScreen.cpp:1811` (ApplyAtmosphere early return), cited in the loading file at `:1821` | `ApplyAtmosphere` is **`:1878`**, the `RainSlots` check **`:1885`** |
- **Internal contradictions caused by the drift:**
  - `:1413` says *"a 44/192 agent can walk it"*, while the same file's test 6 asserts **196** (`:1290-1293`) and the shipped config is `AgentRadius=44, AgentHeight=196` (`Config/DefaultEngine.ini:929-930`; capsule `InitCapsuleSize(44.0f, 98.0f)` at `GNThreat.cpp:865`). AGENTS.md's 192 is itself stale.
  - `:627` says *"the engine source is not on this machine"* — false: `E:\fortnite\UE_5.9\Engine\Source` is present and was read for this review (and this same file cites engine line numbers at `:1900`, `:2023`).
  - The `"5.8"` engine claims (`:1525`, `:1555`, `:1699`, `:1730-1733`, `:1893-1900`, `:2025`; loading `:2048`) describe a version the project no longer builds against; the package name-table behaviour still holds, but the cited lines do not.
- **Why it matters:** AGENTS.md's fourth truth pass names wrong pointers as *"worse than a wrong number, because it looks like evidence."* The block at `:986-1009` is literally a correction of five inherited citations; because the product files have grown since, **every corrected value is stale again**.
- **Confidence:** **high** (each current line measured this session).
- **Fix:** re-derive in the implementer wave, or replace line numbers with named symbols (the project's own stable-anchor rule).

## 10. [LOW] `Light > 0` does not test "type on screen"

- **Where:** `GNLoadingScreenTests.cpp:2030`.
- **What is wrong:** the predicate `R > 90 && G > 90 && B > 90` is satisfied by non-text elements. `BarTrack = (0.115, 0.125, 0.140)` (`GNLoadingScreen.cpp:125`) converts to sRGB ≈ 94/99/104, so the empty bar alone counts; the pool centre (~2.44:1 ⇒ sRGB ≈ 93) counts too. The assertion's message claims *"put type on screen, not just a backdrop"*, which is not what it measures (the log's 10 939 "light" px vs the ~7 654 px of text clusters, `w91e:6872-6875`, shows the gap).
- **Confidence:** **high**.
- **Fix:** assert on the text clusters (`BestContrast >= 4.5` already exists; add a minimum text-cluster pixel count), or drop the claim from the message.

## 11. [LOW] Duplicate phase-count assertion

- **Where:** `GNLoadingScreenTests.cpp:649-653`.
- **What is wrong:** `TestEqual("the enum declares four areas", Declared, 4)` followed immediately by `TestEqual("the walk from Park reaches Home in one step per area", Declared, 4)` — the same value against the same literal. The second message describes a walk-length property that the assertion does not measure (the walk itself was exercised above via `AdvancePhase`).
- **Confidence:** **high**.
- **Fix:** delete the second, or assert the walk length it names.

## 12. [LOW] The first bilingual assertion is a tautology; the comment says "BOTH directions"

- **Where:** `GNLoadingScreenTests.cpp:792-804`.
- **What is wrong:** under an English global, it compares `GNLoadingTextForPhase(Park, Russian)` to a second identical call with the same arguments and no state change between them — it can only fail on a non-deterministic function. The load-bearing half is the following inequality against the English name; the comment's claim that the pair distinguishes "ignores the parameter" *in both directions* overstates it (the pair still distinguishes that case, via the inequality, but not via the first assertion).
- **Confidence:** **high**.
- **Fix:** drop the first assertion or make it compare against a value that can differ (e.g., the English-global result under a second override).

## 13. [LOW] "Five additions of 0.5f" is ten additions, and the rounding rationale is false

- **Where:** `GNLoadingScreenTests.cpp:1843` (comment) vs the loop at `:1851-1855` (10 × 0.5f).
- **What is wrong:** the loop adds 0.5 ten times, not five. More importantly, repeated addition of 0.5 from 0.0 is **exact** in binary floating point (0.5 = 2⁻¹ and every partial sum is exactly representable), so the stated justification — *"would pass on a machine where the addition happened to be exact and fail on one where it was not"* — describes a machine-dependent rounding that cannot occur here. `AtmospherePhase` starts at 0.0 (`GNLoadingScreen.h:781`).
- **Confidence:** **high**.
- **Fix:** correct the comment (or keep the tolerance, which is harmless, and say why: future non-power-of-two deltas).

## 14. [LOW] Duplicated per-beat loop in `HasNoAuthoredBeatRow`

- **Where:** `GameplayHomeTests.cpp:824-833` (`for (int64 BeatValue …)`) and `:837-846` (`for (int32 BeatValue …)`).
- **What is wrong:** identical body, identical message, same `FindChaseBeatRule` assertion. The only difference is the loop variable type. The second is dead duplication.
- **Confidence:** **high**.
- **Fix:** delete one.

## 15. [LOW] The four-map census guard cannot fail

- **Where:** `GameplayHomeTests.cpp:1839-1862`; `Maps.AddDefaulted_GetRef()` at `:1845`, the guard at `:1861`.
- **What is wrong:** the entry is added **before** the load attempt, and a failed load only does `AddError` + `continue`, leaving the entry in the array. `Maps.Num() == GNZoneLevelCount` is therefore always true. The `AddError` still fails the test, so this is dead weight and a misleading message, not a false green.
- **Confidence:** **high**.
- **Fix:** increment a `LoadedCount` after a successful load and assert that, or delete the guard.

## 16. [LOW] `ReverbReachability`'s "OPEN AND REPORTED" fallback claim is stale against AGENTS.md

- **Where:** `GameplayHomeTests.cpp:2223-2233`.
- **What is wrong:** the `AddInfo` states as fact that `L_HomeDawn` *"spawns the pawn at the engine fallback (−94, −10, 80)"*. AGENTS.md §4's Home pawn row carries the 2026-10-13 update: a live `GNCharacter_0` pawn spawns on HomeDawn with zero warnings across two committed nights (`20e8e3e`, `e407be4`), both ending `OnNightSurvived`, and whether it is the authored start or the fallback is **UNVERIFIED**. The note repeats the pre-update claim.
- **Confidence:** **high**.
- **Fix:** update the note to the current UNVERIFIED state.

## 17. [LOW] The fixture roots a `UGameInstance` and never unroots it

- **Where:** `GameplayHomeTests.cpp:442` (`GameInstance->AddToRoot()`) vs the destructor at `:501-526` (only `World->RemoveFromRoot()` at `:523`; no `GameInstance->RemoveFromRoot()` and no `GameInstance->Shutdown()`).
- **What is wrong:** each fixture use leaks a rooted `UGameInstance` and its subsystems (including `UGNMenuSystem`) for the process lifetime. The world is torn down, but the root asymmetry is real.
- **Confidence:** **high**.
- **Fix:** mirror the `AddToRoot` in the destructor (after the world context is destroyed).

---

## Verified-good, so the implementer does not "fix" it

- **Test 8 (`StairwellSpineIsAuthored`, `:1450-1614`) is honest, not a stale green.** It labels the three remaining package-byte assertions as **name-table claims only** (`:1535-1566`), reports the flight's vertex measurement as `AddInfo` with provenance rather than asserting it (`:1568-1583`), asserts the count against the on-disk directory (`:1486-1490`, passes: 19 files), and asserts `SM_Home_Floor` exists. The defect is the **header** (finding 7), not this test.
- **`SceneAndLevelAgree` (`:562-700`)** reads the live reflected enum (`StaticEnum<EGNSceneId>` + `_MAX` sentinel filtered) and live disk, and the four-map assertion passes (four `.umap` files on disk). The only issue is the stale "engine source is not on this machine" sentence (finding 9).
- **`AgentFitsAKhrushchyovkaStairwell` (`:1216-1315`)** reads the live `UNavigationSystemV1` CDO (`GetSupportedAgents`, `:824`) and asserts 44 / **196**, matching `Config/DefaultEngine.ini:929-930` and `GNThreat.cpp:865` (`InitCapsuleSize(44.0f, 98.0f)`); AGENTS.md's 192 is the stale number.
- **`AllThirteenZonesSurviveInTheExport` (`:1820-2010`)** has real positive and negative controls (`RE_GN_Factory_Hall` present in the factory and absent elsewhere; `ReverbVolume` and a junk token absent), a class/binding check, and a per-asset partition check. Its own `AddInfo` correctly limits what a green census means. Only the guard (finding 15) is dead.
- **`FallDeathResolvesOpenBeatAsCaptured`** does run its assertions (no skip warning in either log) and its core `Captured` assertion is load-bearing for `UpdateChase`'s IsDead-first ordering. The fixture's BeginPlay claims (finding 4) and the skip-as-success path (finding 5) are the defects.
- **The render test is green on the current build**: `w91e_rhi.log:6872-6876` shows five significant clusters, with only the 156 432 px pool inside the band at 2.44:1. Finding 1 is a latent false-green path, not a current failure.

## Coverage

- `GNLoadingScreenTests.cpp` — all 2301 lines read; all 13 tests reviewed; laid-out constants, WCAG helpers, render measurement, dwell/atmosphere clocks, language tables, and every `TestEqual`/`TestTrue` predicate checked against `GNLoadingScreen.h/.cpp`.
- `GameplayHomeTests.cpp` — all 2240 lines read; all 11 tests reviewed; the fixture, every helper, every constant copy, every disk/package-byte scan, and every numeric assertion checked against `GrandpaNightGameMode`, `GNCharacter`, `GNThreat`, `GNAudioPlayMap`, `Config/DefaultEngine.ini`, the four map files, and the UE 5.9 engine source.
- Suite logs `_staging/testrun_w91e_rhi.log` and `_staging/testrun_w98b_nullrhi.log` checked for these tests' outcomes and for skip warnings.
