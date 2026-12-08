# Pointer spot-audit — HEAD b0cb55e

Read-only audit of the `file:line` citations the roadmap will quote. Every verdict below was
measured at HEAD `b0cb55ecc8d3f10fdeb224076471c386a3904ced` (tree clean) in this session.
Instrument: `wc -l` for lengths, Read/Grep for content. No builds, no editor, no git writes.

## Summary

- **37 pointers audited in 14 citation groups: 22 VALID, 14 WRONG-LINE, 1 PHANTOM, 0 PAST-EOF.**
- Every WRONG-LINE is a shift or a drift, not a missing symbol: the named function/test/row exists
  at HEAD and the counts (9 actions, 13 BindAction, 9 legend rows, 13 gates) are right; the line
  numbers are inherited from before the UE 5.9 migration (`ce1fa9e`) and the w99 waves.
- One value drift beyond pointers: the live navmesh agent is now **44/196**, not 44/192.
- One section is gone outright: `BUILD_REPORT.md` **§0.13.9**, cited by nine places in four docs.

## Audit table

| # | Claim | Pointer | Verdict | Evidence (quoted at HEAD) |
|---|---|---|---|---|
| 1 | Per-LOD cloth constraint gates | GNClothAssetTests.cpp:4301-4348 | **VALID** | `:4301` `TEXT("lod %d: verts=%d kinematic=%d dynamic=%d tethers=%d untethered=%d "`; gates follow at `:4306` `if (Kinematic == 0)`, `:4312` `if (Tethers == 0)`, `:4317` `if (UntetheredDynamic > 0)`, `:4324` `if (BadAnchor > 0)`, `:4334` `if (MaxTetherCm > 300.0f)`, `:4340` `if (MaxDistanceAtHemCm <= 0.0f \|\| MaxDistanceAtHemCm > kHemMaxCmMax)` |
| 2 | RepairClothSimConstraints declaration, HemMaxDistanceCm=60 | GNClothCollectionAuthor.h:357-361 | **VALID** | `:357` `UFUNCTION(BlueprintCallable, Category = "GN\|Cloth",`; `:359` `static FGNClothAuthorResult RepairClothSimConstraints(`; `:361` `UPARAM(DisplayName = "Hem Max Distance Cm") float HemMaxDistanceCm = 60.0f);` |
| 3 | Repair implementation | GNClothCollectionAuthor.cpp:3117 | **VALID** | `:3117` `FGNClothAuthorResult UGNClothAuthorLibrary::RepairClothSimConstraints(` |
| 3b | ApplySimulationConstraints signature | GNClothCollectionAuthor.cpp:710 | **VALID** | `:710` `static bool ApplySimulationConstraints(` |
| 3c | Hem drift check | GNClothCollectionAuthor.cpp:476-484 | **VALID** | `:476` `if (MaxDistanceAtHemCm > 0.0f &&`; `:477` `FMath::Abs(MaxDistanceAtHemCm - HemMaxDistanceCm) > 1.0f)`; `:480` `TEXT("stage '%s': the MaxDistance weight map resolves to %.1f cm against "` |
| 4 | Ownership boot test | GNReflexRowTests.cpp:1346-1482 | **VALID** | `:1346` `IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDLSSOwnershipBootSequence,`; `:1347` `"NightWithGrandpa.Settings.Ownership.PreFixProfileLoadsConfigOwned",`; RunTest ends `:1481` `}` |
| 4b | SetToDefaults call site | GNReflexRowTests.cpp:1388 | **WRONG-LINE → :1393** | `:1388` is a comment: `// override is protected (the engine hook and Restore Defaults are its two`; the call is `:1393` `static_cast<UGameUserSettings*>(Settings)->SetToDefaults();` |
| 4c | SetToDefaults call site | GNReflexRowTests.cpp:1464 | **WRONG-LINE → :1469** | `:1464` is the block brace `{`; the call is `:1469` `static_cast<UGameUserSettings*>(D)->SetToDefaults();` |
| 5 | `virtual void SetToDefaults() override` under protected | GNGameUserSettings.h:1382 | **VALID** | `:1376` `protected:`; `:1382` `virtual void SetToDefaults() override;` |
| 5b | Ownership schema field | GNGameUserSettings.h:2095 | **VALID** | `:2095` `int32 GNDLSSOwnershipSchema = 0;` |
| 5c | Ownership schema current value | GNGameUserSettings.h:2098 | **VALID** | `:2098` `static constexpr int32 GNDLSSOwnershipSchemaCurrent = 1;` |
| 5d | IsDLSSSurfaceOwnedByPlayer helper | GNGameUserSettings.cpp:2267-2274 | **VALID** | `:2267` `bool UGNGameUserSettings::IsDLSSSurfaceOwnedByPlayer() const`; `:2273` `return bGNDLSSSurfaceOwned && GNDLSSOwnershipSchema >= GNDLSSOwnershipSchemaCurrent;`; closes `:2274` |
| 5e | Boot latch | GNGameUserSettings.cpp:3194-3195 | **VALID** | `:3194` `bGNDLSSSurfaceOwned = GIsRunning;`; `:3195` `GNDLSSOwnershipSchema = GIsRunning ? GNDLSSOwnershipSchemaCurrent : 0;` |
| 6 | 9 input actions | GNCharacter.cpp:219-226 + :261 | **WRONG-LINE → :226-233 + :318** | `:219` `auto MakeAction = [this](const TCHAR* Name, EInputActionValueType ValueType) -> UInputAction*`; `:226`–`:233` are the 8 `MakeAction(TEXT("GNIA_...")` calls; `:261` is a swizzle subobject: `*FString::Printf(TEXT("GNMoveSwizzle_%s"), *Key.ToString()));`; the 9th action is `:318` `MenuAction = MakeAction(TEXT("GNIA_Menu"), EInputActionValueType::Boolean);` |
| 6b | 13 BindAction | GNCharacter.cpp:689-708 | **WRONG-LINE → :861-880** | `:689`/`:698` are comment + `void AGNCharacter::ApplySprintGait()`; the 13 calls are `:861`–`:865`, `:871`–`:877`, `:880`, e.g. `:861` `EIC->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AGNCharacter::HandleMove);`, `:880` `EIC->BindAction(MenuAction, ETriggerEvent::Started, this, &AGNCharacter::HandleMenuToggle);` |
| 6c | Control legend table | GNCharacter.cpp:346-390 | **VALID** | `:346` `static const TArray<FGNControlLegendRow> Rows = []()`; 9 `Add(...)` rows at `:373`–`:386` (Move, Look, Flashlight, Listen, Crouch, Sprint, Peek, Jump, Menu); `:390` `return Rows;` |
| 7 | AddControlsLegendSection | GNMenuWidget.cpp:2813 | **VALID** | `:2813` `void UGNMenuWidget::AddControlsLegendSection()` |
| 7b | Legend rows loop | GNMenuWidget.cpp:2856 | **VALID** | `:2856` `for (const FGNControlLegendRow& Row : Legend)` |
| 7c | BackFromSettings main-menu arm | GNMenuSystem.cpp:913 | **WRONG-LINE → :1010 / :1053** | `:913` is inside `OpenNightResult`: `// ⛔ REFUSED, not redrawn, and the reason is that SetScreen cannot`; definition is `:1010` `void UGNMenuSystem::BackFromSettings()`, main-menu arm `:1053` `OpenMainMenu();` |
| 7d | NitsCalibration dispatch | GNMenuSystem.cpp:929-932 | **WRONG-LINE → :1149-1152** | `:929` `NightResult = Result;` (OpenNightResult); dispatch is `:1149` `case EGNMenuAction::NitsCalibration:`, `:1152` `OpenNitsCalibration();` |
| 8 | GNLoadingLockupRows declaration | GNLoadingScreen.h:940 | **VALID** (last line of 940) | `:940` `GRANDPANIGHT_API const TArray<FGNLoadingLockupRow>& GNLoadingLockupRows();` |
| 8b | GNLoadingLockupRows definition | GNLoadingScreen.cpp:700 | **VALID** | `:700` `const TArray<FGNLoadingLockupRow>& GNLoadingLockupRows()` |
| 8c | Cross-reference comment | GNMenuButtonAnim.h:216 | **VALID (line; claim text not supplied)** | `:216` `(GNMenuWidgetTests.cpp:1385, "hovering raises the wash's alpha" -` |
| 8d | Cross-reference comment | GNMenuButtonAnim.h:643-648 | **VALID (line; claim text not supplied)** | `:643` `GNMenuWidgetTests.cpp:1281-1290: it used to compare Look.Label against`; `:647` `(GNMenuWidgetTests.cpp:1287-1290); ComposeOver below is the compositing` |
| 9 | B18 legend pairing assertions | GNMenuWidgetTests.cpp:4750-4811 | **VALID** | `:4750` `// ? AND NOW THE PAIRING ITSELF (M4).`; `:4764` `for (const FGNControlLegendRow& Row : AGNCharacter::ControlLegend())`; pairing loop closes `:4811` |
| 9b | NonModelRows = 2 comment | GNMenuWidgetTests.cpp:841 | **WRONG-LINE → :860** | `:841` `return false;`; `:860` `const int32 NonModelRows = 2;   // NitsCalibration, then Back.` |
| 9c | Settings-back destination assertion | GNMenuWidgetTests.cpp:888 | **WRONG-LINE → :908** | `:888` is blank; `:907` `TestEqual(TEXT("and the player is back on the main menu"),`; `:908` `Menu->GetActiveScreen(), EGNMenuScreen::MainMenu);` |
| 9d | Settings-back destination assertion | GNMenuWidgetTests.cpp:896 | **WRONG-LINE → :916** | `:896` asserts a setting did NOT change (`TestEqual(TEXT("clicking the Back row did not change a setting"),`); the destination assertion is `:915` `TestEqual(TEXT("Back from the settings screen returns to the main menu"),`, `:916` `Menu->GetActiveScreen(), EGNMenuScreen::MainMenu);` |
| 10 | dawn_timer win | GrandpaNightGameMode.cpp:1787 | **VALID** | `:1787` `ResolveWin(FName(TEXT("dawn_timer")));` |
| 10b | StartChaseBeat | GrandpaNightGameMode.cpp:2170-2303 | **WRONG-LINE → :2536** | `:2170` is ResolveWin dawn-gate prose (`// and rain on black), and cannot be mistaken for a win by any consumer.`); definition is `:2536` `bool AGrandpaNightGameMode::StartChaseBeat(EGNChaseBeat Beat)` |
| 10c | SetCalibrationWidgetClass caller | GrandpaNightGameMode.cpp:736 | **WRONG-LINE → :862** | `:736` blank; `:737` `UGNMenuSystem* const Found = GameInstance->GetSubsystem<UGNMenuSystem>();`; caller is `:862` `Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass());` |
| 11 | README §1.3 outcome table start | README.md:861 | **VALID** | `:861` `### 1.3 📊 Состояние по каждому outcome — 2026-09-27, сверено 2026-09-30, честно` |
| 12 | NavigationSystemV1 header | Config/DefaultEngine.ini:871 | **WRONG-LINE → :890** | `:871` `; false and the load-time build is skipped.`; header is `:890` `[/Script/NavigationSystem.NavigationSystemV1]` |
| 12b | ClearArray + SupportedAgents (44/192) | Config/DefaultEngine.ini:916-917 | **WRONG-LINE → :935 / :936** | `:916` `; _staging/build/fix_navmesh.py's deferred Slate post-tick pass does.`; `:935` `!SupportedAgents=ClearArray`; `:936` `+SupportedAgents=(Name="Default",...AgentRadius=44.000000,AgentHeight=196.000000,...)` |
| 12c | bForceRebuildOnLoad=True | Config/DefaultEngine.ini:869 | **WRONG-LINE → :888** | `:869` `; The two levels that bake have that bit set TRUE in their serialized package; the`; the setting is `:888` `bForceRebuildOnLoad=True` (under the RecastNavMesh section opened at `:841`) |
| 13 | BUILD_REPORT.md §0.13.9 (nine-item UNVERIFIED register) | BUILD_REPORT.md (section) | **PHANTOM** | 0 matches for `0.13.9` in the file; the only `0.13.` hit is `:2362` `\| ... \| archived §0.13.3; \`AGENTS.md\` §2.4 \|`. Cited by AGENTS.md:809, README.md:445/:739/:891/:2122/:2125, docs/topic/known-false-claims.md:62/:2098, docs/topic/levels-and-art.md:111 |
| 14 | Review ledger exists | _staging/w99_review_LEDGER.md | **VALID** | File exists, 67,556 B, mtime Dec 7 08:54 |

## Phantom register

- **`BUILD_REPORT.md` §0.13.9** — absent at HEAD. This is not a line shift: the numbering is gone.
  `Research/buildreport_gap_2026-09-29.md:49` records that it once existed at `:1356-1369`, so a
  later rewrite removed the section and left **nine** citations dead (AGENTS.md:809; README.md:445,
  :739, :891, :2122, :2125; docs/topic/known-false-claims.md:62, :2098;
  docs/topic/levels-and-art.md:111). `_staging/roadmap/docs_3_receipts.md:31` reached the same
  verdict independently.
- No other PHANTOM. No PAST-EOF pointer: every cited line number is inside its file's length;
  `GNLoadingScreen.h:940` is exactly the last line and is a real declaration.

## Notes

**Line counts at HEAD (`wc -l`):** GNClothAssetTests.cpp 4355 · GNClothCollectionAuthor.h 689 ·
GNClothCollectionAuthor.cpp 7828 · GNReflexRowTests.cpp 1485 · GNGameUserSettings.h 2164 ·
GNGameUserSettings.cpp 4355 · GNCharacter.cpp 2368 · GNMenuWidget.cpp 3729 · GNMenuSystem.cpp 3280 ·
GNLoadingScreen.h 940 · GNLoadingScreen.cpp 2174 · GNMenuButtonAnim.h 672 · GNMenuWidgetTests.cpp
5166 · GrandpaNightGameMode.cpp 3608 · README.md 2295 · AGENTS.md 928 · BUILD_REPORT.md 2646 ·
Config/DefaultEngine.ini 938.

**The pattern is the project's own:** the content claims are broadly correct and the pointers are
inherited. GNCharacter's 9 actions and 13 BindAction are real; only their lines are wrong. Same for
the 9 legend rows, the 13 cloth gates and both test ranges.

**Two substantive drifts to carry into the roadmap:**
1. The navmesh agent at HEAD is **44/196**, not 44/192 — `DefaultEngine.ini:936`
   (`AgentRadius=44.000000,AgentHeight=196.000000`), with the Recast pair also 44/196 at `:842-843`.
   This matches commit `fabf85f` ("Grandpa 192 -> 196 cm"). Quote **44/196** at HEAD; 44/192 is
   stale prose, not a regression.
2. `Config/DefaultEngine.ini` is **938 lines**, not the 919 AGENTS.md claims, and the "+21 from
   `fb47eef`" arithmetic in AGENTS.md §2.4 is itself stale at HEAD. The `[/Script/NavigationSystem
   .RecastNavMesh]` header is now `:841` (not `:821`), and its `AgentRadius`/`AgentHeight` pair is
   `:842-843` (not `:822-823`).

**Scope caveat:** citation 8 supplied no claim text, so `GNMenuButtonAnim.h:216` and `:643-648`
are verified as "the line exists and holds the stated cross-reference comment", not as a match of
a stated claim.
