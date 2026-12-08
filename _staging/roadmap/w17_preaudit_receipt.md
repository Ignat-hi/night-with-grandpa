# w17 pre-audit receipt — static compile-risk audit of the merged working tree

**Lane:** read-only compile-risk audit, run BEFORE the merged UBT build.
**Method:** engine headers read from `E:\fortnite\UE_5.9\Engine\Source`; project source read
from `E:\GNight\Source`. No build, no UBT, no editor, no UHT run. Every verdict below is a
reading of declaration text, not a compiler result.
**Excluded by the brief (owned by another lane), NOT checked:**
`GNMenuWidget.h/.cpp`, `GNMenuSystem.h/.cpp`, `Tests/GNMenuWidgetTests.cpp`,
`Tests/GNMenuWidgetRenderTests.cpp`.

---

## §1 — GNNarrativeTests.cpp JSON usage vs UE 5.9 — **CLEARED**

**Project:** `Source/GrandpaNight/Tests/GNNarrativeTests.cpp:218-224` declares
`FString FileRu; double DurRu; double DurEn;`; `:261-288` reads:

```cpp
TArray<TSharedPtr<FJsonValue>> Root;
TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
if (!FJsonSerializer::Deserialize(Reader, Root)) { ... }
const TSharedPtr<FJsonObject> Obj = Item->AsObject();
if (!Obj->TryGetStringField(TEXT("file"), Row.FileRu) ||
    !Obj->TryGetNumberField(TEXT("dur_ru"), Row.DurRu) || ...
```

**Engine, all re-read this session:**
- `Runtime/Json/Public/Serialization/JsonSerializer.h:17` —
  `using FArrayOfValues = TArray<TSharedPtr<FJsonValue>>;`
- `…/JsonSerializer.h:319` —
  `static bool Deserialize(const TSharedRef<TJsonReader<CharType>>& Reader, typename Policy::FArrayOfValues& OutArray, EFlags InOptions = EFlags::None)`
- `…/JsonSerializer.h:676` — `using FJsonSerializer = TJsonSerializer<FJsonSerializerPolicy_JsonObject>;`
- `…/JsonSerializer.h:8` — `#include "Serialization/JsonReader.h"` (so the
  test's explicit `JsonReader.h` include is not required; the include chain is complete).
- `Runtime/Json/Public/Serialization/JsonReader.h:1083/1088` — `static TSharedRef<…> Create(StringType&& JsonString)` / `Create(const StringType& JsonString)`.
- `Runtime/Json/Public/Dom/JsonObject.h:450` —
  `JSON_API bool TryGetStringField(FStringView FieldName, FString& OutString) const;`
- `…/JsonObject.h:417` —
  `JSON_API bool TryGetNumberField(FStringView FieldName, double& OutNumber) const;`
- `Item->AsObject()` is `FJsonValue::AsObject() const` returning `TSharedPtr<FJsonObject>`
  (`Dom/JsonValue.h`), so `Obj->` on a possibly-null shared ptr is the test's own guard
  concern, not a compile one.

The stale clangd diagnostic ("no type named 'FValue'") is the known unbuilt-TU artifact:
`FJsonSerializerPolicy_JsonObject::FValue` exists at JsonSerializer.h:16.
**Verdict: CLEARED.**

---

## §2 — GNPhysicsAssetLibrary.h/.cpp + Tests UHT legality and 5.9 API — **CLEARED**

**Project:** `GNPhysicsAssetLibrary.h:281-282` `UCLASS() class UGNPhysicsAssetLibrary :
public UBlueprintFunctionLibrary`; USTRUCT(BlueprintType) at `:127`, `:173`, `:230`;
5 UFUNCTIONs at `:303-357` (`ApplyBodyTable`, `ApplyOneBody`, `CensusBodySet`,
`EnsureBodyForBone`, `EnsureConstraintForBone`), all static, all returning
`FGNPhysicsAssetResult` by value, params `UPhysicsAsset*`, `const TArray<FGNPhysicsBoneSpec>&`,
`const FGNPhysicsBoneSpec&`, `FName` — every one is a legal BP shape (a const-ref struct/array
parameter and an object pointer are standard; a reference RETURN would not be, and none is
used). Bodies are `#if WITH_EDITOR` with refusal stubs in `#else`, so the Shipping target
still sees definitions.

**Engine APIs used by the library and by `Tests/GNPhysicsAssetLibraryTests.cpp`, verified
against 5.9 headers:**
- `Runtime/Engine/Classes/PhysicsEngine/PhysicsAsset.h:170-173` UCLASS + `GENERATED_UCLASS_BODY()`;
  `:212-213` `TArray<TObjectPtr<USkeletalBodySetup>> SkeletalBodySetups;`;
  `:219-220` `ConstraintSetup`; `:302` `FindConstraintIndex`; `:366` `FindBodyIndex`;
  `:384/385` `SetPreviewMesh/GetPreviewMesh` (all public, explicit `public:` at `:222`).
- `Runtime/PhysicsCore/Public/BodySetupCore.h:26-27/32-33/36-37` — `BoneName`, `PhysicsType`,
  `CollisionTraceFlag`.
- `Runtime/Engine/Classes/PhysicsEngine/BodySetup.h:158-159` `AggGeom`; `:288` `DefaultInstance`.
- `Runtime/Engine/Public/AggregateGeom.h:28-49` shape arrays, `:72` `GetElementCount`.
- `Runtime/Engine/Classes/PhysicsEngine/SphylElem.h:28/32/36/40` — `Center`, `Rotation`,
  `Radius`, `Length` (`FKSphylElem`).
- `Runtime/Engine/Classes/PhysicsEngine/BodyInstance.h:1275` —
  `inline ECollisionEnabled::Type GetCollisionEnabled(bool bCheckOwner = true) const`
  (matches `GetCollisionEnabled(/*bCheckOwner=*/false)` at test `:232`, `:243`).
- `Runtime/Engine/Classes/PhysicsEngine/ConstraintInstance.h:269/276` `ConstraintBone1/2`,
  `:428/460/492` the `GetAngular*Motion` getters used at test `:529-531`.
- Test fixtures `MakeAsset` (`:47`), `AddBody` (`:54`), `FindBody` (`:79`, via
  `Asset->FindBodyIndex`), `CapsuleRow` (`:85`), `NoCollisionRow` (`:99`),
  `MakePreviewMeshWithChain` (`:111`) all resolve to the APIs above; the `#if
  WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR` guard at `:25` matches the library's own
  `WITH_EDITOR` body guard, so the tests and the real bodies are compiled together.
**Verdict: CLEARED.**

---

## §3 — GNHudWidget.cpp `SetBrushSize` deprecation and whether /WX is on — **CLEARED**

**Project:** `GNHudWidget.cpp:332` (the vignette build block) calls
`ListenVignetteImage->SetBrushSize(FVector2D(1920.0f, 1080.0f));`; `ListenVignetteImage` is
`TObjectPtr<UImage>` (`GNHudWidget.h:425`).

**Engine:** `Runtime/UMG/Public/Components/Image.h:77-78` —
`UE_DEPRECATED(5.0, "Deprecated. Use SetDesiredSizeOverride instead.")` immediately above
`UMG_API void SetBrushSize(FVector2D DesiredSize);`. The function is **still declared and
defined**; `UE_DEPRECATED` on MSVC is a deprecation attribute (C4996 warning), not a removal.
Note `SetBrushSize` carries no `UFUNCTION` macro in 5.9, so there is no UHT surface either.

**Warnings are not errors here:** `Source/GrandpaNight/GrandpaNight.Build.cs`,
`Source/GrandpaNight.Target.cs`, `Source/GrandpaNightEditor.Target.cs` contain **no**
`bWarningsAsErrors` / `/WX` / `WarningLevel` setting (grep: 0 hits), and
`.buildfix/build-msvc.ps1` invokes `Build.bat` with only `-WaitMutex -2022`. A C4996 here can
only warn.
**Verdict: CLEARED.**

### Warning-level observations from the same sweep (NOT blockers)
- `GNHudWidget.cpp` (two new sites) — `const float Seconds = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0f;`.
  In 5.9 `UWorld::GetTimeSeconds()` returns **double** (`Engine/Classes/Engine/World.h:2848`
  `double GetTimeSeconds() const;`), so this is a double→float narrowing: C4244-class warning
  at most, no /WX. Not a blocker.
- `GNSubtitleWidget.cpp` uses `KINDA_SMALL_NUMBER`. In 5.9 this is
  `UnrealMathUtility.h:67` `#define KINDA_SMALL_NUMBER UE_PRIVATE_MATH_DEPRECATION(...) UE_KINDA_SMALL_NUMBER`,
  which expands to a deprecation **only** when `UE_DEPRECATE_LEGACY_MATH_CONSTANT_MACRO_NAMES`
  is defined; it is defined nowhere in `Source/` or `Config/` (grep: 0 hits). Clean.

---

## §4 — GNThreat staged hold declarations/definitions/callers — **CLEARED**

**Project:** declarations `GNThreat.h:219` `void BeginStagedHold(const FVector& MarkLocation, float FaceYawDeg);`,
`:225` `void EndStagedHold();`, `:228` `bool IsStagedHold() const { return bStagedHold; }` —
all inside the public region (`public:` at `:27` … `protected:` at `:359`); the flag
`bool bStagedHold = false;` at `:439` is private, which is legal for the inline public reader.
Definitions `GNThreat.cpp:1547` and `:1594`, with the tick/perception gates at `:1962` and
`:2039`. Callers: `GrandpaNightGameMode.cpp` `StageThreatForCutscene` (def
`:1113`-area, calls `Threat->BeginStagedHold(CS03StageMark, CS03StageYaw)`),
`ReleaseStagedThreat` (calls `IsStagedHold`/`EndStagedHold`), and
`GNCutsceneEndpoint.cpp` at four sites through
`GNCutsceneEndpointPrivate::GetNightGameMode` → `GM->StageThreatForCutscene(CutsceneName)` /
`GM->ReleaseStagedThreat()`.

**Engine:** `World.h:3879/3888` area — `UWorld::GetAuthGameMode<T>()` is the template used by
`GetNightGameMode`; `AActor::SetActorLocation(const FVector&, bool, FHitResult*, ETeleportType)`
and `SetActorRotation(FRotator)` are the AActor signatures the tests call
(`Actor.h`), and `UWorld::Tick(ELevelTick, float)` is the tick the tests drive.
**Verdict: CLEARED.**

---

## §5 — EGNPhoneBeat / PlayPhoneCallBeat + the Narrative classes — **CLEARED**

**Project:**
- `GNVoiceSubsystem.h:89-100` — `UENUM(BlueprintType) enum class EGNPhoneBeat : uint8 { None=0, IntroShift, IntroNotByWindow, IntroGoodnight, FinaleCallback, Count };` plus
  `static_assert(TIsEnum<EGNPhoneBeat>::Value, …)`; declaration at `:187`
  `bool PlayPhoneCallBeat(EGNPhoneBeat Beat);` (public region `:124`–`:249`), definition
  `GNVoiceSubsystem.cpp:683` — signature matches exactly.
- `GNPhoneCallMap.h:60-88` `FGNPhoneBeatRow` (plain struct, not reflected — legal); `:99-128`
  `NumPhoneBeats/GetPhoneBeat/FindPhoneBeat/ShouldFirePhoneBeat(float,float,bool,bool)` and
  `GetPhoneBeatName/Line/Source`; `.cpp` uses
  `UGNAudioPlayMap::ShouldFireLevelCue(float,float,bool)` which exists at
  `GNAudioPlayMap.h:253`.
- `GNPhoneCallSubsystem.h:39` `class UGNPhoneCallSubsystem : public UTickableWorldSubsystem`
  with `Tick`/`GetStatId` overrides. Engine base at
  `Runtime/Engine/Public/Subsystems/WorldSubsystem.h:80`; it supplies a real
  `ENGINE_API virtual void Tick(float) override` at `:92`, so `Super::Tick(DeltaTime)` in the
  project's Tick is a call to an implemented function, and `GetStatId` is the PURE_VIRTUAL at
  `:93` which the project overrides.
- `GNNoteSubsystem.h:33` `class UGNNoteSubsystem : public UWorldSubsystem` (base at
  `WorldSubsystem.h:16`) — no Tick/GetStatId declared, so no hidden-override risk. Its members
  `MarkCollected/IsCollected/GetCollectedCount/GetCollectedCountForLevel/GetTotalCountForLevel/ResetCollected/IsNoteKnown`
  (`:45-72`) all match the definitions in `.cpp` and all call sites in
  `Tests/GNNarrativeTests.cpp:575-603` and `GNNoteActor.cpp`.
- `GNNoteActor.h:39-107` — `AGNNoteActor : AActor`; the `UFUNCTION()` overlap handlers
  (`:100-106`) have exactly the engine delegate shapes
  (`FComponentBeginOverlapSignature` = 6 params incl. `const FHitResult&`;
  `FComponentEndOverlapSignature` = 4 params), so `AddDynamic` will bind; all reflected
  functions have unique names.
- `GNNoteTable.h:112-137` — `NumNotes/GetNote/FindNote/NumNotesForLevel/GetNoteTitle/GetNoteBody/GetNoteLevel`
  all present and matching every call.
- Enum hashing for `TSet<EGNPhoneBeat> Fired;` (`GNPhoneCallSubsystem.h:85`) is supported:
  `Runtime/Core/Public/Templates/TypeHash.h:171-174`
  `else if constexpr (std::is_enum_v<ScalarType>) { return GetTypeHash((__underlying_type(ScalarType))Value); }`.
- Cross-file symbols used by the subsystem: `AGNCutsceneEndpoint::IsPlaying()` is public and
  const (`GNCutsceneEndpoint.h:181`, region `:158`–`:373`); `AGrandpaNightGameMode::GetNightElapsedSeconds()`
  is public and const (`GrandpaNightGameMode.h:557`, region `:211`–`:694`);
  `UGNVoiceSubsystem::GetActiveLineId()` is public and const (`GNVoiceSubsystem.h:214`).
**Verdict: CLEARED.**

---

## §6 — GNDifficultyProfile.h/.cpp + Tests/GNDifficultyTests.cpp — **CLEARED**

**Project:** every UFUNCTION is by value (`GNDifficultyProfile.h:388-441`); the two
const-ref accessors (`:377` `GetPresetRef`, `:412` `GetPhaseEscalationRef`) are deliberately
**not** UFUNCTIONs, which is the correct choice — UHT does not support a reference return.
`FGNDifficultyPreset` (`:115-116`) and `FGNDifficultyPhaseEscalation` (`:315-316`) are
`USTRUCT(BlueprintType)`, so returning them from BlueprintPure is legal. `EGNDifficulty` is
`UENUM(BlueprintType)` at `GNDifficultyProfile.h:86-87`; `EGNSceneId`/`EGNThreatState` are
`UENUM(BlueprintType)` in `GNGameTypes.h:15-33`. All 22 preset float fields, the 5 phase float
fields, and `StartState` named by the test exist verbatim in the header (`:130-301`, `:323-355`);
all CDO members the test reads exist and are public — `AGNThreat` fields at `GNThreat.h:41-170`
(public region `:27`–`:359`), `AGrandpaNightGameMode::RainMaskingFactor` at
`GrandpaNightGameMode.h:234` (public), `GetDefault<T>()` from `UObject/UObjectGlobals.h`.
`TestEqual(TEXT, float, float, float tolerance)` exists at
`Runtime/Core/Public/Misc/AutomationTest.h:2127`; the generic `TestEqual` template at `:2324`
covers the enum comparisons.
**Verdict: CLEARED.**

---

## §7 — GNCharacter interact additions + GNFearToolsTests — **CLEARED**

**Project:** `GNCharacter.h:202-225` — `InteractAction` UPROPERTY and
`static FKey GetInteractKey();` in the public region (`public:` `:127` … `protected:` `:979`);
forward decl `class AGNNoteActor;` at `:44`; `RegisterNoteActor/UnregisterNoteActor` `:905-906`;
`UFUNCTION(BlueprintCallable) bool TryInteract();` `:917`; private `HandleInteract` `:1377`,
`GetNearestNoteInRange` `:1382`, `TArray<TWeakObjectPtr<AGNNoteActor>> NoteActorsInRange`
`:1564`. Definitions all present in `GNCharacter.cpp`: `GetInteractKey` `:349` (returns
`EKeys::R`), `MakeAction` `:244`, `MapKey(InteractAction, GetInteractKey())` `:329`,
`BindAction(InteractAction, ETriggerEvent::Started, …, &AGNCharacter::HandleInteract)` `:1015`,
`HandleInteract` `:1076`, `TryInteract` `:1084`, `GetNearestNoteInRange` `:1108`,
`RegisterNoteActor` `:2091`, `UnregisterNoteActor` `:2099`. `FKey` is a complete type —
`#include "InputCoreTypes.h"` at `GNCharacter.h:34`. `FGNControlLegendRow` ends in
`TArray<FKey> MappedKeys` (`:119`), so the new row's `{ EKeys::R }` brace-init is a valid
`TArray` initializer-list. `GNFearToolsTests.cpp` adds `AddRow(CDO->InteractAction,
TEXT("GNIA_Interact"), { TEXT("R") })` and raises the census to 11 — both read the public
UPROPERTY. `GNNoteActor::GetPromptText` reads the same static (definition
`GNNoteActor.cpp:141`).
**Verdict: CLEARED.**

---

## §8 — The item-8 diffs (GNSubtitleWidget, GNVerbDriver, GNGameUserSettings, GameplayHomeTests, GNThreatPerceptionTests, GNVerbDriverTests, GNCutsceneEndpointTests) — **1 CONFIRMED-BLOCKER, remainder CLEARED**

### §8.1 CONFIRMED-BLOCKER — duplicate UFUNCTION name `GetSubtitleScaleMultiplier`

**Project:** `Source/GrandpaNight/GNGameUserSettings.h:1885-1893`:

```cpp
	UFUNCTION(BlueprintPure, Category = "Interface")
	static float GetSubtitleScaleMultiplier(EGN_SubtitleScale Scale);          // :1888-1889

	/** Convenience: the multiplier for the CURRENT value. */
	UFUNCTION(BlueprintPure, Category = "Interface")
	float GetSubtitleScaleMultiplier() const { return GetSubtitleScaleMultiplier(SubtitleScale); }  // :1892-1893
```

Both are UFUNCTIONs with the **same name** and different signatures. C++ accepts the overload;
UHT does not have overload support, and the collision is in the generated code:

- `Engine/Source/Programs/Shared/EpicGames.UHT/Parsers/UhtFunctionParser.cs:709` —
  `function.UnMarshalAndCallName = "exec" + functionName;`
  → both functions get `execGetSubtitleScaleMultiplier`.
- `…/EpicGames.UHT/Exporters/CodeGen/UhtHeaderCodeGeneratorHFile.cs:753` and `:1368` —
  `builder.Append("\tDECLARE_FUNCTION(").Append(function.UnMarshalAndCallName).Append("); \\\r\n");`
  → the class body receives `DECLARE_FUNCTION(execGetSubtitleScaleMultiplier);` **twice**
  (both are native, non-event UFUNCTIONs, so the `EFunctionFlags.Native` gate at `:751` is
  satisfied for both).
- `Runtime/CoreUObject/Public/UObject/ObjectMacros.h:818` —
  `#define DECLARE_FUNCTION(func) static void func( UObject* Context, FFrame& Stack, RESULT_DECL )`
  → two identical static member-function declarations inside one class = C2535
  ("member function already defined or declared"). The `.gen.cpp` also emits
  `DEFINE_FUNCTION(UGNGameUserSettings::execGetSubtitleScaleMultiplier)` twice
  (UhtHeaderCodeGeneratorCppFile.cs:1865), which would be a redefinition even if the header
  passed. No UHT-side duplicate-name rejection was found in UhtClassParser/UhtClass, so the
  failure surfaces at C++ compile of the generated files.

This is not the phantom class: the duplicate is in `#if`-free, reflected code, and it is the
only duplicate reflected name in the touched headers (a scanner run over all 13 modified
non-excluded headers found exactly this one; an apparent second hit on `IsHDRDisplayCapable`
is inside a comment at `:1116`).

**Exact fix (minimal, recommended):** delete the `UFUNCTION(BlueprintPure, Category = "Interface")`
line at `GNGameUserSettings.h:1892`, leaving the no-arg convenience as a plain C++ inline
function. Nothing reflects it: the only no-argument call site in the tree is
`GNSubtitleWidget.cpp:113` `Settings->GetSubtitleScaleMultiplier()`, while `GNMenuWidget.cpp`
(`:1238/1241/1244/1247/1359`) and `GNMenuWidgetTests.cpp` (`:5489-5500`) all call the **static**
form with an explicit `EGN_SubtitleScale`. Alternative: rename the no-arg overload (e.g.
`GetCurrentSubtitleScaleMultiplier()`) and update that one call site.

### §8.2 Everything else in §8 — CLEARED

- `GNSubtitleWidget.h/.cpp` — new members `ApplySubtitleScale()` / `GetAppliedFontSize()` /
  `GetAppliedBandHeight()` all uniquely named; `UGNGameUserSettings::GetGNSettings()` exists at
  `GNGameUserSettings.h:547`; `UCanvasPanelSlot::SetSize` / `UTextBlock::SetFontSize` are
  standard UMG. (Depends on the §8.1 fix only through the call at `.cpp:113`.)
- `GNVerbDriver.h/.cpp` — `GetDefault<AGrandpaNightGameMode>()->RealSecondsPerGameHour` reads a
  public UPROPERTY (`GrandpaNightGameMode.h:516`); `ProductNightDurationSeconds()` is a
  file-local function in an anonymous-style namespace; `NightDurationSeconds = 480.0f` default
  at `:1067`. No API risk.
- `GameplayHomeTests.cpp` — comment/arithmetic only; the one code change
  (`World.GameMode->RealSecondsPerGameHour = 80.0f;`) writes a public member.
- `GNThreatPerceptionTests.cpp` — additions use only verified symbols: `Perception` is public
  `TObjectPtr<UAIPerceptionComponent>` (`GNThreat.h:30-31`), `IsActive()` is
  `UActorComponent::IsActive()`, `FGNThreatTestAccessor` is a friend (`GNThreat.h:467`) and its
  `ReportNoise(AGNThreat&, AActor*, float, const FVector&)` at `GNTestAccessors.h:246` matches
  every call; `FScopedPerceptionWorld`/`SpawnThreat`/`ReadLoudnessLadder` are pre-existing
  fixtures in the same file; `UWorld::Tick(ELevelTick, float)` exists.
- `GNVerbDriverTests.cpp` — the rewritten battery test uses `EGNBatteryBand`
  (`GNCharacter.h:65`), `GetBatteryBand` `:388`, `GetFlashlightBatterySeconds`,
  `GetFlashlightBatteryNormalized` `:378`, `IsBatteryExhausted` `:383`,
  `UpdateFlashlightBattery` `:471`, `SetFlashlight` `:856`, `IsFlashlightOn` `:268` — all
  present and public; `TestEqual(…, float, float, 0.0f)` is the 4-arg overload at
  AutomationTest.h:2127.
- `GNCutsceneEndpointTests.cpp` — engine calls verified: `UWorld::CreateWorld(EWorldType,
  bool, FName, UPackage*)`, `UWorld::AddToRoot/RemoveFromRoot`, `UWorld::InitializeActorsForPlay(const FURL&, bool, FRegisterComponentContext*)`
  (`World.h:3959`), `UWorld::SetBegunPlay(bool)` (`World.h:1323`), `UWorld::AreActorsInitialized()`
  (`:2822`), `UWorld::SetPhysicsScene(FPhysScene*)` (`:2895`), `UWorld::DestroyWorld(bool, UWorld*)`
  (`:3381`), `AActor::RouteEndPlay(EEndPlayReason::Type)` (`Actor.h:3381`),
  `UEngine::ShutdownWorldNetDriver/CreateNewWorldContext/DestroyWorldContext`
  (`Engine.h:3390/3615/3617`), `FWorldContext::SetCurrentWorld` (`Engine.h:473`),
  `MakeUniqueObjectName(UObject*, const UClass*, FName, EUniqueObjectNameOptions)`
  (`UObjectGlobals.h:1064`) with `EUniqueObjectNameOptions::GloballyUnique` (`:1031`),
  `TActorRange<AActor>` with `EngineUtils.h` included at test `:29`,
  `FGNGameModeTestAccessor::SetPlayerCharacter(AGrandpaNightGameMode&, AGNCharacter*)`
  (`GNTestAccessors.h:161`), `bChargeOnLoudNoise` public (`GNThreat.h:75`),
  `GameMode->Threat` public (`GrandpaNightGameMode.h:1364`),
  `GetFootstepNoiseLoudness/GetSprintNoiseLoudnessMultiplier` (`GNCharacter.h:755/758`).
  The `#include "Tests/GNTestAccessors.h"` path matches the existing convention used by
  compiled tests.

---

## §9 — Beyond the briefed list (files touched but not named in the brief) — **CLEARED**

- `GNClothCollectionAuthor.cpp` — the only diff is an `#endif` **comment** relabel; the
  directive and the preprocessor balance are unchanged.
- `Tests/GNClothAssetTests.cpp` (+283) — scanned the added-line call inventory:
  `GetNumSimFaces/GetNumSimVertices2D/ConstColls` all exist in
  `GNClothCollectionAuthor.cpp:814/917/2261-2262`; JSON reads use the same verified DOM
  overloads as §1. Not read line-by-line; no symbol in the added lines lacks a declaration.
- `Tests/GNHudWidgetTests.cpp` (+725) — every helper the additions call is declared in
  `GNHudWidget.h` and defined in `GNHudWidget.cpp` (`BatteryBandStrobe`, `ListenVignetteStep`,
  `BatteryCellCount`, `BatteryCellColour`, `ShouldShowBatteryGauge`, `ListenLetterboxFraction`,
  `ListenRingScale/Opacity/Phase01`, `StaminaBarOpacity/Scale`, `ShouldShowCrouchIndicator`,
  `CrouchTextForLanguage`, `UpdateStaminaBar`, `UpdateBatteryGauge`,
  `ApplyListenLetterboxAnchors`); all are in the public region of the header (`public:` `:155`
  … `protected:` `:348`).
- `Tests/GNChaseTests.cpp`, `GameplayFactoryTests.cpp`, `GameplayParkTests.cpp`,
  `GameplayTowerTests.cpp`, `GNDawnGateTests.cpp`, `GNVerbDriverFallGuardTests.cpp` — every
  non-comment line in these diffs is a `file:line` pointer update; no code changed.
- `GNAudioPlayMap.cpp` — comment-only (the death row's GDD quote).
- `GNGameUserSettings.cpp` — new definitions are consistent with the header
  (`GetSubtitleScaleMultiplier(EGN_SubtitleScale)`, `SetSubtitleScale`,
  `SetInputRebind`, `FindInputRebind`, `ClearInputRebinds`); `FKey::IsValid()/ToString()`
  are real `FKey` members; `UPROPERTY(Config)` on `FName`/`FKey` and on
  `TArray<FGNInputRebind>` is legal (UHT's only `config` restriction is the
  object-property check at `UhtProperty.cs:2431` — `"Not allowed to use 'config' with
  object variables"` — and none of these is an object property;
  `UhtContainerProperty.cs:28-29` propagates `CanHaveConfig` to the array).

---

## Summary

| Verdict | Count | Where |
|---|---|---|
| **CONFIRMED-BLOCKER** | **1** | §8.1 — `GNGameUserSettings.h:1888/1892` duplicate UFUNCTION name `GetSubtitleScaleMultiplier` → duplicate `exec` thunk in the generated header |
| **LIKELY-BLOCKER** | 0 | — |
| **CLEARED** | 8 | §1 JSON, §2 PhysicsAsset, §3 HUD/`/WX`, §4 staged hold, §5 voice+narrative, §6 difficulty, §7 character interact, §9 beyond-brief sweep; §8.2 remainder of the item-8 diffs |

**Files I could not check:** `Source/GrandpaNight/GNMenuWidget.h/.cpp`,
`Source/GrandpaNight/GNMenuSystem.h/.cpp`, `Tests/GNMenuWidgetTests.cpp`,
`Tests/GNMenuWidgetRenderTests.cpp` — excluded by the brief, owned by another lane.
Depth caveat: `Tests/GNClothAssetTests.cpp` and `Tests/GNHudWidgetTests.cpp` were scanned by
added-symbol inventory rather than read line-by-line.

**No build was run by this lane.**
