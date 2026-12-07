# RV28 — read-only review of six source test files

**Date:** 2026-12-06 · **Lane:** RV28 · **Mode:** read-only (no file edited except this report; no UBT, no editor, no test run, no commit).

**Files reviewed, every line:**

| File | Lines | Tests |
|---|---|---|
| `Source/GrandpaNight/Tests/GameplayTowerTests.cpp` | 1–1264 | 9 |
| `Source/GrandpaNight/Tests/GNMainMenuGateTests.cpp` | 1–252 | 3 |
| `Source/GrandpaNight/Tests/GNHudWidgetTests.cpp` | 1–426 | 6 |
| `Source/GrandpaNight/Tests/GNPhysicalMaterialTests.cpp` | 1–563 | 5 |
| `Source/GrandpaNight/Tests/GNModuleBoundaryTests.cpp` | 1–587 | 2 |
| `Source/GrandpaNight/Tests/GNTestAccessors.h` | 1–207 | (accessors) |

**Evidence sources.** Production code re-read this session (`GrandpaNightGameMode.cpp`, `GNCharacter.h/.cpp`, `GNThreat.h/.cpp`, `GNMenuSystem.h`, `GNAudioDirector.cpp`, `GNPhysicalMaterialAuthor.cpp`, `GrandpaNight.Build.cs`, `Config/DefaultEngine.ini`); the **fresh suite log `_staging/testrun_w99_nullrhi.log` (2026-12-06 19:59, 262 `Test Completed` lines)**; `_staging/w11b_RECEIPT.md`; `_staging/build/author_audio_zones_ledger.json`; `_staging/levelL_place_report.json`, `_staging/levelL_fix_report.json`; `Research/UI_SPEC.md`.

All **25** tests in these six files are `Result={Success}` in today's log. (The log also contains 3 reds outside these files — `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` :4923, `NightWithGrandpa.Settings.CVars.GraphicsRowsWriteTheirCVars` :7075, `MenuRowsEmitCVarReceipts` :7159 — not reviewed here, listed so nobody reads the log as all-green.)

**Scope caveats.** The local engine tree (`C:\Users\Ignat\UE5.8`) is empty and the project association is now 5.9, so engine-header claims are `UNVERIFIED` here; the run above is the 5.8.3-era binary. The two UE 5.9 FormatStringSan fixes already applied by another lane (`GNModuleBoundaryTests.cpp:468` `static_cast<int32>(UE_ARRAY_COUNT(...))`) are present and are **not** re-reported.

---

## HIGH

### 1. `GNPhysicalMaterialTests.cpp:243-307` — `SharedMaterialIsRefused` has never tested the shared-material refusal, and its "nothing was saved" checks are vacuous

**Defect.** The test drives the refusal against a physical material path that does not exist:

- `GNPhysicalMaterialTests.cpp:280` — `TEXT("/Game/Art/LevelMats/PM_GN_Gravel")`.
- The product's real path is `GNPhysicalMaterialAuthor.cpp:266` — `/Game/GrandpaNight/PhysicalMaterials/PM_GN_Gravel`, and the asset exists on disk (`Content/GrandpaNight/PhysicalMaterials/PM_GN_Gravel.uasset`, 1223 B).
- The product returns at `GNPhysicalMaterialAuthor.cpp:502-508` with `physmat.load_failed` **before** the mesh load and before the sharing check at `:641-649`.
- The test accepts that earlier gate as a pass: `:292-300` asserts `bRefusedForSharing || bRefusedEarlier`.
- Worse: on that early return the product populates **no** `Numbers` map (`:503-508` returns before the only `Rec.Num(...)` writes at `:662-667`). `Result.Numbers.FindRef(TEXT("saved"))` and `FindRef(TEXT("slots_written"))` (`:303-304`) therefore read a default-constructed `0.0f` from an **absent key** and assert nothing. This is the project's own "default-valued instrument" trap (AGENTS.md §3 trap 6) in assertion form.

**Evidence.**
- `_staging/testrun_w99_nullrhi.log:4270` — `Warning: Не удалось найти объект 'PhysicalMaterial /Game/Art/LevelMats/PM_GN_Gravel'`; `:4271` — `Test Completed. Result={Success} Name={SharedMaterialIsRefused}`.
- `_staging/w11b_RECEIPT.md:189` — the authoring code moved its hardcoded root "from `/Game/Art/LevelMats/` to `/Game/GrandpaNight/PhysicalMaterials/`"; the test fixture was left behind.
- `_staging/w11b_RECEIPT.md:210-211` and `:299` already flag this exact vacuity: *"it passes because the load fails"*, *"proves its refusal against a missing asset path, not a shared one"*. Flagged, not fixed.
- The material to be shared is real: log `:4273` reports `SM_TowerDecks slot 0 material = /Game/Art/LevelMats/M_Tower_Concrete.M_Tower_Concrete`, and `w11b_RECEIPT.md:199` records `M_Tower_Concrete -> PM_GN_WetConcrete` (ordinal 1). Requesting Gravel (ordinal 2) must therefore fire `slot.material_owned_by_another_surface` (`GNPhysicalMaterialAuthor.cpp:645-648`). Whether the material still carries the physmat after today's 19:58 re-save is `UNVERIFIED`; the fixed test will measure it.

**Exact fix.**
1. `:280` → `TEXT("/Game/GrandpaNight/PhysicalMaterials/PM_GN_Gravel")`.
2. `:292-300` — require the sharing token, not "an earlier gate":
   ```cpp
   TestTrue(FString::Printf(TEXT("the refusal names SHARING, not an earlier gate: %s"), *Failures),
       bRefusedForSharing);
   ```
   Keep `bRefusedEarlier` only in the printed diagnostic.
3. `:303-304` — assert the receipt exists before reading it:
   ```cpp
   TestTrue(TEXT("the refusal produced a receipt"), Result.Numbers.Contains(TEXT("saved")));
   ```
4. Rewrite the premise comments that now contradict the runtime evidence: `:220-229` names `M_Tower_Metal` as the slot-0 material, but the test's own AddInfo (log `:4273`) reports `M_Tower_Concrete`; `:268`'s "shared with 9 other tower meshes" is an unmeasured literal in the message text, not a measurement; `:271-274` ("real only after the engine lane runs … is ALSO a refusal") is the sentence that blessed the vacuity — delete it.

---

### 2. `GNMainMenuGateTests.cpp:53-60, 104-110` — two gate assertions can never fail; the comment claims the opposite

**Defect.** Both calls pass `nullptr` as the game instance:

- `:53-54` "no game instance means no menu" — `ShouldPresentMainMenu(nullptr, …)`.
- `:59-60` "an empty night list means no menu" — `ShouldPresentMainMenu(nullptr, …, Empty)`.
- `:108-110` "a level outside the night list is refused" — `ShouldPresentMainMenu(nullptr, "/Game/GrandpaNight/Maps/L_TestSandbox", Nights)`.

The product short-circuits on the null instance **first**: `GrandpaNightGameMode.cpp:725-728` (`if (GameInstance == nullptr) return false;`) runs before the empty-list check at `:729-732` and before the name match at `:741-745`. Delete either branch and both assertions stay green. The comment at `:104-107` says the opposite — *"Both are checked with the same null instance so the level test is isolated from the instance test - otherwise a change to either check could mask the other"* — the instance check masks both. This is the project's named defect class (a comment that contradicts the assertion below it, AGENTS.md §3 trap 8).

(`:79-80` "no subsystem on the instance means no menu" **is** genuine: it passes the level-list check and exercises the `:747-751` null-subsystem branch. The consistency assertion at `:98-102` never runs, but its AddInfo at `:91-95` says so honestly.)

**Exact fix.** Move the instance construction above line 50 and use it:

```cpp
UGameInstance* const GameInstance = NewObject<UGameInstance>();   // moved up from :66

TestFalse(TEXT("an empty night list means no menu"),
    AGrandpaNightGameMode::ShouldPresentMainMenu(GameInstance, TEXT("L_ParkNight"), Empty));   // :60

TestFalse(TEXT("a level outside the night list is refused"),
    AGrandpaNightGameMode::ShouldPresentMainMenu(
        GameInstance, TEXT("/Game/GrandpaNight/Maps/L_TestSandbox"), Nights));                // :109-110
```

Then delete the false "isolated" sentence at `:104-107`. With a non-null instance the empty list returns at `:731` and the non-night name returns at `:744` — both genuine.

---

### 3. `GNMainMenuGateTests.cpp:143-174` — `PlayDoesNotReloadTheRunningNight` never asserts anything, and its AddInfo claims a check that does not exist

**Defect.** `GameInstance->GetSubsystem<UGNMenuSystem>()` returns null on a bare `NewObject<UGameInstance>()` (no subsystem collection), so `:148-157` takes the `Menu == nullptr` branch, logs the AddInfo and `return true;` at `:156`. The only three assertions in the test — `:159-160`, `:163-164`, `:170-171` — are below the return and **never execute** in any suite run. Delete `SetNightAlreadyStarted`/`HasNightAlreadyStarted` entirely and this test stays green.

The AddInfo at `:150-155` says *"The DANGEROUS direction - a default of true - is checked by reading the default"*. No such check exists anywhere in the file.

**Evidence.** `_staging/testrun_w99_nullrhi.log:6706` — the AddInfo is printed in today's run, immediately before `:6704` `Test Completed. Result={Success} Name={PlayDoesNotReloadTheRunningNight}`.

**Exact fix (preferred — restores the whole body).** Replace the subsystem lookup with a direct instance; the class is concrete:

```cpp
UGNMenuSystem* const Menu = NewObject<UGNMenuSystem>();   // :144-146
```

`UCLASS(BlueprintType)` on a non-abstract `UGameInstanceSubsystem` subclass (`GNMenuSystem.h:457-458`), the flag is a plain member defaulted to `false` (`GNMenuSystem.h:1062`), and `Set`/`Has` are inline (`:639/:642`), so the default, set, read-back and clear assertions all run without a world.

Minimal alternative if a directly-constructed subsystem is judged illegitimate: before the early return, add
```cpp
TestFalse(TEXT("the flag defaults to false, so a front-end map cannot trap Play"),
    GetDefault<UGNMenuSystem>()->HasNightAlreadyStarted());
```
and rewrite the AddInfo to say the round-trip is **not** exercised (it currently claims it is). The first form is preferred because it tests the behaviour the test exists for.

---

## MEDIUM

### 4. `GameplayTowerTests.cpp:792-808` and `:1104-1113` — the "re-cited, no longer stale" audio pointers are stale again

**Defect.** The comment says it re-checked and replaced the old `:1726 / :1747-1755` citations. The replacements are also wrong today:

| Test cites | Actual today | What sits at the cited line now |
|---|---|---|
| `GNAudioDirector.cpp:1788` ("the four assets are named at") | no; the asset list / no-consumer statement is `:2182-2190` | `if (!Oldest \|\| Voice.StartTimeSeconds < Oldest->StartTimeSeconds)` inside the one-shot steal loop |
| `GNAudioDirector.cpp:1810-1813` ("honest statement no consumer exists") | `:2182-2190` | `ReleaseVoice` comment: "Stop only. The component stays REGISTERED…" |
| `GNAudioDirector.cpp:1820` (`FSoundAttenuationSettings Settings;`) | `:2192` | a blank line; `Voice.ClipId = NAME_None;` is `:1821` |
| `GNAudioDirector.cpp:1937` (`Component.AdjustAttenuation(Settings);`) | `:2309` | `if (!Voice.Component)` |

Also false: ":1810-1813 — ONE HUNDRED AND EIGHTY-THREE LINES after the function opens at :1778" (`:1778` is not the function opening; the attenuation builder is `UGNAudioDirector::ApplySpatialAttenuation` at `:2150`).

The sub-claim that `SetSoundAttenuation` has zero hits **holds**: the only occurrence anywhere under `Source/` is this test's own comment (`GameplayTowerTests.cpp:808`).

**Exact fix.** Re-point to `:2182-2190`, `:2192`, `:2309`, name the function (`UGNAudioDirector::ApplySpatialAttenuation`, `GNAudioDirector.cpp:2150`) and drop the line-count arithmetic. The same wrong numbers are repeated in an AddInfo at `:1107-1110`, which prints them into every green run — fix both.

### 5. `GameplayTowerTests.cpp` — stale `file:line` citations throughout (every row re-read this session)

**Defect.** The file's header says every member "carries the file:line it was re-derived from THIS session" (`:139-140`), and its own comment at `:262-264` argues that naming a symbol beats a line number because "a cross-file line reference is dead the moment either file is edited". The line numbers have since rotted. This is the defect class the project's four truth passes call its highest-yield documentation failure: a wrong pointer reads as evidence.

| Test line | Cites | Actual today | What the cited line now is |
|---|---|---|---|
| `:25`, `:179` | `GNCharacter.cpp:113` | `:155` | `:113` = "--- Jump / fall ---" comment |
| `:26`, `:180`, `:440`, `:450` | `GNThreat.cpp:603` / `:602-603` | `:939` `JumpZVelocity = 0`; `:938` `bCanWalkOffLedges = false` | `:602-603` = comment on `bRequireNavigableEndLocation` |
| `:160`, `:183`, `:710` | `GNCharacter.h:1067` | `:1311` | `float FallDeathHeight = 150.0f;` |
| `:162-163`, `:179-182` | `GNCharacter.h:425 / :428` | `:635 / :638` | `GetWalkSpeed()/GetSprintSpeed()` |
| `:466` | `GNThreat.cpp:1455 / :1475 / :1496 / :1522` | `:1982 / :2002 / :2023 / :2049` | four `AIC->MoveToLocation(...)` calls (count still 4) |
| `:774` | `GNThreat.cpp:1595-1616` | `:2152-2180` | `:1595-1616` = `SetState` MaxWalkSpeed block + the Attack funnel comment |
| `:58-59`, `:497-499`, `:527-528` | `DefaultEngine.ini:862` | `:930` | `+SupportedAgents=(… AgentRadius=44, AgentHeight=196, AgentStepHeight=45 … bCanJump=False …)`; the `[/Script/NavigationSystem.NavigationSystemV1]` header is `:884`, not `:816` |
| `:706-707` | `GNCharacter.cpp:707-734` | `:879-902` | `OnMovementModeChanged` `:879`, `Landed` `:894` |
| `:1209-1214` | `GNCharacter.cpp:96-104` / `:91-105` | `:133-155` | the 480-vs-450 rationale; `JumpZVelocity = 480` at `:155` |
| `:191-195` | `GNCharacter.cpp:84-90` / `:78-82` | `:120-124` | the gravity-980 / "checked, no DefaultGravityZ key" note |
| `:78-79` | `GrandpaNight.Build.cs:32` | `:93` | `PublicIncludePaths.Add("GrandpaNight");` |
| `:49`, `:238-239`, `:262` | `GNChaseTests.cpp:246-251` / `:246` | `GNChaseTests.cpp:273-278` | `SkipWithReason` |
| `:72-76` | `GNChaseTests.cpp:121-124`; `GNNThreatCollisionTests.cpp:139-140` | `GNChaseTests.cpp:242-243`; `GNNThreatCollisionTests.cpp:159` | the `EAutomationTestFlags` constants |
| `:83` | `GNChaseTests.cpp:147-161` | `GNChaseTests.cpp:157-171` | the assertion-helper signature list |
| `:15` | `GNChaseTests.cpp:253-290` ("descriptions of a fixed bug") | `GNChaseTests.cpp:281-299` | the beat-table rewrite; `:253-290` only partially overlaps |

**Exact fix.** Re-point each row. Where the symbol is already named in the sentence (most rows), delete the line number entirely — the file itself makes that argument at `:262-264`, and it is the only form that survives the next edit. This table was re-read from the current tree today; do not carry any number forward from it without re-reading.

### 6. `GameplayTowerTests.cpp:95-105` — header status is false ("NOT YET EXECUTED", "UNVERIFIED: that this file compiles")

**Defect.** The header says *"NOT YET EXECUTED. Phase A is author-only: no editor, no UBT … UNVERIFIED: that this file compiles."* The file compiles and all nine tests run: `_staging/testrun_w99_nullrhi.log:7218, :7226, :7233, :7240, :7246, :7252, :7258, :7265, :7271` — nine `Result={Success}` lines. A reader arriving at the header is told the opposite of the run. The same header also calls the tower's `168 023 B` map size current (`:10-12`); the map has been re-saved many times since 30.09 — `UNVERIFIED` today, do not quote it.

**Exact fix.** Replace `:95-105` with the measured status: "Compiled and green: 9/9 Success in `_staging/testrun_w99_nullrhi.log` (2026-12-06). The two `SkipWithReason` tests (8, 9) still warn 'this is not a pass' and that remains true." Keep the run command and the filter/quoting warning — they are correct.

### 7. `GameplayTowerTests.cpp:1228-1236` — the "asserted as arithmetic" test does not compute the arithmetic; the two constants are hand-derived literals

**Defect.** `FloorV0 = 496.95f` and `CeilingV0 = 490.00f` are literals produced by hand from `VerticalGapCm = 126.0f` (`:1199`) and a walk speed of 240. The test then asserts `FloorV0 > CeilingV0` and `PlayerJumpZVelocity < FloorV0` — it never recomputes either bound from its inputs. Edit `VerticalGapCm` (or the walk speed) and the test stays green while printing a false derivation in its failure text: exactly the "one number, two owners" defect the production comments elsewhere call out (e.g. `GNAudioDirector.cpp:2253-2259`).

**Exact fix.**
```cpp
const float Gravity      = 980.0f;   // same constant JumpApexCm uses at :198
const float LadderGateCm = 240.0f;   // the Z7 gate, stated once
const float FloorV0   = FMath::Sqrt(2.0f * Gravity * VerticalGapCm);
const float CeilingV0 = LadderGateCm * Gravity / (2.0f * N.PlayerWalkSpeed);
```
Then the existing messages and the `FloorV0 > CeilingV0` assertion become the real arithmetic, and a change to `VerticalGapCm` moves both bounds instead of silently invalidating them. (`VerticalGapCm` itself remains a transcribed measurement — that is disclosed at `:1193-1199` and is acceptable; the defect is only the hardcoded **outputs**.)

### 8. `GNPhysicalMaterialTests.cpp:1-35, :310-313, :419-422, :469-470` — header/status text contradicts the current tree and the file's own body

**Defect.** Four status claims are now false:

- `:3-4` — *"THIS FILE IS SYNTAX-REVIEWED ONLY AND WAS NOT COMPILED … Nothing below has a green receipt."* It compiles and all five tests pass (`testrun_w99_nullrhi.log:4230, :4239, :4246, :4259, :4271`).
- `:8-13, :22-29` — *"the project has ZERO UPhysicalMaterial assets"*, *"Test 3 … CANNOT pass today: there is no PM_GN_*.uasset in Content/ and there never has been. That is the defect."* Four exist (`Content/GrandpaNight/PhysicalMaterials/PM_GN_{Default,WetConcrete,Gravel,MetalGrate}.uasset`), and Test 3 is `Success` (`:4259`). The production path is `GNPhysicalMaterialAuthor.cpp:266`.
- `:310` — heading *"Test 3 -- THE TEST THAT FAILS TODAY"*. It passes; the file's own corrected block at `:313-347` already documents that the original assertion was unsatisfiable and was rewritten. The header above it was never updated to match.
- `:419-422` — *"On the shipped tree it fails -- both read ordinal 0"*; `:469-470` — *"no surface is authored yet (the expected state on the shipped tree)"*. Test 4 passes today because A resolves to `[WetConcrete]` and B (`SM_Home_Courtyard`) to `[Default]` (`testrun_w99_nullrhi.log:4241`). `:12`'s `GNAudioDirector.cpp:1383-1389` pointer also no longer holds the table: the switch arms are `:1388-1394` (`:1383-1387` is the "zero PhysicalMaterial assets" comment — itself stale, outside this lane's files).

**Exact fix.** Replace the header block with the measured status and date; keep the corrected-history block at `:313-347` intact (it is good). Rewrite Test 4's premise to "A is authored, B is the unassigned control, so the census is proven to distinguish assigned from default state; two *authored* surfaces on two meshes remain UNCOVERED because Gravel and MetalGrate have no mesh (`:76-101`)". Re-point `:12` to `GNAudioDirector.cpp:1388-1394`.

---

## LOW

### 9. `GameplayTowerTests.cpp:453-462` — the "3.6x difference in capability" is not a ratio the code computes, and the 100x factor is decorative against zero

**Defect.** The message prints "player apex %.1f cm vs threat apex %.1f cm … is a 3.6x difference in capability". No ratio in the test equals 3.6; the apex ratio is 117.6 / 0 (undefined). 3.6 is `420 / 117.6` — deck pitch divided by player apex, which is not "capability". The assertion is `JumpApexCm(Player) > ThreatApex * 100.0f`, and `ThreatApex` is exactly 0, so it degenerates to `117.6 > 0` — a positivity check that would pass for a 0.5 cm apex while the message still claimed 3.6x.

**Exact fix.** Assert the real contrast and say only what is measured:
```cpp
TestTrue(*FString::Printf(
    TEXT("player apex %.1f cm vs threat apex %.1f cm on a %.0f cm deck pitch: the player "
         "clears the agent's own 45 cm step and the antagonist has no vertical motion at all"),
    JumpApexCm(N.PlayerJumpZVelocity), ThreatApex, N.DeckPitchCm),
    JumpApexCm(N.PlayerJumpZVelocity) > 45.0f);
```

### 10. `GNTestAccessors.h:169, :196` — stale `GNThreat.cpp` pointers in the accessor's rationale

**Defect.** `:169` cites `OnPerceptionUpdated (GNThreat.cpp:1266)`; the definition is `GNThreat.cpp:1817` (the bind is `:1449-1451`). `:196` says the handler "gates on first at :1273"; the gate is `if (Stimulus.WasSuccessfullySensed())` at `:1824`. Both are inherited stale numbers in the comment that explains why the accessor exists.

**Exact fix.** `:169` → `GNThreat.cpp:1817`; `:196` → `:1824`. The rest of the comment (synthesised stimulus, bypassed `UAISense_Hearing` pipeline) is accurate and worth keeping.

### 11. `GNModuleBoundaryTests.cpp:514` — AddInfo says "every one Runtime-type", the gate only rejects Editor/Developer/DeveloperTool

**Defect.** `FindForbidden` increments `OutResolved` for **any** classified module (`:399-407`), and `IsForbiddenType` (`:340-343`) returns true only for `Editor`, `Developer`, `DeveloperTool`. A plugin module whose `.uplugin` declares `Type: Client`, `Server`, `Program` or `Uncategorized` resolves, passes the gate, and the passing message still claims "every one Runtime-type." Today the claim is true (the log prints 34/34 and both tests pass), so this is an overclaim in a message, not a live falsehood — but it is exactly the kind of sentence the next reader will quote.

**Exact fix.** Either tighten the wording to "every one classified, none Editor/Developer-type", or extend `IsForbiddenType` to reject every type that is not `Runtime` (which is what the sentence promises). The latter is the stronger gate; add a synthetic case for a `Client` module to prove it.

### 12. `GNModuleBoundaryTests.cpp:117-169` — the dependency parser silently loses a module added with `.Add("X")`

**Defect.** `ModulesInBlock` finds the block name, then the **next `{` anywhere after it**, and brace-counts from there. It never checks that the text between them is `AddRange(new string[]`. If anyone adds `PublicDependencyModuleNames.Add("Foo");`, the parser skips to the *Private* block's `{` and returns the private modules as Public; `"Foo"` is never seen. The only guard is `Deps.Num() == 0` in total (`:460-466`), which stays non-zero, so the run stays green. Today's `GrandpaNight.Build.cs` uses `AddRange(new string[] { … })` for both lists (`:12`, `:95`), so this is latent.

**Exact fix.** Before accepting the block, require the shape:
```cpp
const int32 AddRangeAt = Source.Find(TEXT("AddRange(new string[]"), ESearchCase::CaseSensitive,
    ESearchDir::FromStart, NameAt);
if (AddRangeAt == INDEX_NONE || AddRangeAt > OpenAt) { return Out; }   // caller turns empty into an error
```
and make the caller `AddError` for a block that parsed zero entries, not only for zero total. (Alternatively parse `.Add(` too; the shape check is one line and matches the comment at `:110-116`.)

---

## Verified clean

- **`GNHudWidgetTests.cpp` (6 tests, 426 lines)** — every assertion re-checked against `GNHudWidget.cpp`: clock clamp 0–6 and floor-minutes formatting, amber threshold at hour 5 with the two authored colours, objective opacity 0.6 / 2.8 / 0.6 with the hardcoded 4.0 s hold, the cutscene veto, and the RU/EN strings with no digits. All six `Success` in today's log (`:4002, :4008, :4014, :4020, :4026, :4032`). The file contains **zero** `GNHudWidget.cpp:LINE` citations, so it is not exposed to the pointer rot found elsewhere; its `UI_SPEC.md` references (§3.2, §5.2) and `GNSubtitleWidget.h:98-103` were re-read and are current.
- **`GNTestAccessors.h`** — the three accessor structs still match their `friend` declarations, and `FGNThreatTestAccessor::ReportNoise` builds the stimulus through the sense-taking constructor as documented; only the two comment pointers above are stale.
- **`GNModuleBoundaryTests.cpp` tests themselves** — both `Success` today (`:4212`, `:4220`); the synthetic UnrealEd control (`:531-586`) genuinely proves the gate has teeth, and the UE 5.9 `FormatStringSan` fix at `:468` is present and working.
- **`GNMainMenuGateTests.cpp` third test** — `ControllerTicksWhilePaused` (`:176-250`) is sound: CDO, fresh instance and the game-mode link are all asserted against real product (`AGNMenuPlayerController.cpp:15`, `GrandpaNightGameMode.cpp:88`), and it cannot pass if the controller class is deleted or unassigned.

---

Found 12 issue(s). Ready for implementer.
