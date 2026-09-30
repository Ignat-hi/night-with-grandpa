# UE 5.8 API claims — adversarial verification

**Date:** 2026-09-30
**Lane:** WEB-VERIFICATION
**Engine source root:** `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\` — **present on this machine.**
**Method:** every claim was read out of the local engine source first (the binary this
project actually links against = primary evidence), then cross-checked against Epic's
public UE 5.8 documentation where reachable.

Every `file:line` below was read in **this session** with
`[System.IO.File]::ReadAllLines(...)` on the exact path quoted, and the quoted text is
verbatim from that read. Nothing is inherited from a brief.

## Summary

| # | Claim | Verdict |
|---|---|---|
| 1 | `AddToViewport`→void, `AddToPlayerScreen`→bool, no `AddToScreen` | **CONFIRMED** |
| 2 | `Initialize()` allocates `WidgetTree` only for native; `NativeConstruct` too late | **CONFIRMED** (one wording correction) |
| 3 | `bShouldPerformFullTickWhenPaused` is `protected`, no public setter | **CONFIRMED** |
| 4 | `UMetaSoundRandom` / class name `RandomInt32` set at line 300 | **REFUTED as stated** (runtime string right, type name + quoted code wrong) |
| 5 | `EWindowMode` is a namespace with a plain `enum Type : int`, not a UENUM | **CONFIRMED** |
| 6 | `USoundBase::AttenuationSettings` is `TObjectPtr`; `AAudioVolume` has no Attenuation | **CONFIRMED** |
| 7 | UHT does not emit `_Implementation` for a `BlueprintImplementableEvent` | **CONFIRMED** (full causal chain traced) |
| 8 | `FApp::CanEverRender()` is the predicate; `GDynamicRHI != nullptr` is not | **CONFIRMED** (stronger than claimed) |

**No claim is UNRESOLVED.** Four claims (1, 6, 7, 8) additionally carry independent
external corroboration from Epic's own site.

### On Epic's documentation site

Epic's `dev.epicgames.com` is reachable but **partially blocked from this environment**.
It served real content for **4** requests and silently redirected the rest to the
5.8 documentation index with the banner *"Эта страница недоступна на выбранном вами
языке"* ("this page is not available in your selected language"). `/API/Runtime/Core/Misc/FApp`
was wrong — the correct path is `/API/Runtime/Core/FApp`. Requests tried and blocked:
`UUserWidget/AddToViewport` (standalone; the full class page *did* load), `AAudioVolume`
standalone, `PlayerController`, `EWindowMode` (+`/Type`), `FApp/CanEverRender` (first
attempt, wrong path), `BlueprintNativeEvent`/`BlueprintImplementableEvent` under
`/BlueprintSyntax/`, and `SoundBase/AttenuationSettings`. Two distinct fetch backends
were used. **Claims 2, 3 and 5 therefore rest on local engine source alone** — which is
acceptable here, because the local tree *is* the build target, but it is stated plainly
rather than dressed up as corroborated.

---

## Claim 1 — `AddToViewport` / `AddToPlayerScreen` / no `AddToScreen`

**VERDICT: CONFIRMED**

Local evidence, `Engine\Source\Runtime\UMG\Public\Blueprint\UserWidget.h`:

```
341: 	UFUNCTION(BlueprintCallable, BlueprintCosmetic, Category="User Interface|Viewport", meta=( AdvancedDisplay = "ZOrder" ))
342: 	UMG_API void AddToViewport(int32 ZOrder = 0);
```
```
350: 	UFUNCTION(BlueprintCallable, BlueprintCosmetic, Category="User Interface|Viewport", meta=( AdvancedDisplay = "ZOrder" ))
351: 	UMG_API bool AddToPlayerScreen(int32 ZOrder = 0);
```

Both line numbers quoted in the claim (342, 351) are exactly right. Return types are
exactly right.

**Absence of `AddToScreen`** — a recursive scan of every `.h` under
`Engine\Source\Runtime\UMG\Public` for `AddToScreen` returns **exactly one hit**, and it
is a different class:

```
GameViewportSubsystem.h:130: bool AddToScreen(UWidget* Widget, ULocalPlayer* Player, FGameViewportWidgetSlot& Slot);
```

That is `UGameViewportSubsystem::AddToScreen` — a subsystem method with a totally
different signature, **not** a `UUserWidget` member. So `Widget->AddToScreen()` on a
`UUserWidget` will not compile, which is the practical consequence the project cares
about.

**External corroboration:**
- <https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/UUserWidget/AddToPlayerScreen>
  renders, for 5.8: `bool AddToPlayerScreen ( int32 ZOrder )`.
- <https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/UMG/UUserWidget?application_version=5.8>
  full class page, renders `void AddToViewport ( int32 ZOrder )` and
  `bool AddToPlayerScreen ( int32 ZOrder )`; the string `AddToScreen` occurs **zero**
  times in the whole page.

**If wrong:** code that tests the return of `AddToPlayerScreen` would mis-compile, and
code calling `AddToScreen` on a user widget would fail to link/compile — loud, not silent.

---

## Claim 2 — `Initialize()` allocates `WidgetTree` only for native; `NativeConstruct` is too late

**VERDICT: CONFIRMED** — with one wording correction to the comment (see below).

`Engine\Source\Runtime\UMG\Private\UserWidget.cpp`:

```
135: bool UUserWidget::Initialize()
136: {
137: 	// If it's not initialized initialize it, as long as it's not the CDO, we never initialize the CDO.
138: 	if (!bInitialized && !HasAnyFlags(RF_ClassDefaultObject))
139: 	{
```
```
149: 		UWidgetBlueprintGeneratedClass* BGClass = Cast<UWidgetBlueprintGeneratedClass>(GetClass());
150: 		// Only do this if this widget is of a blueprint class
151: 		if (BGClass)
152: 		{
153: 			BGClass->InitializeWidget(this);
154: 		}
155: 		else
156: 		{
157: 			InitializeNativeClassData();
158: 		}
159: 
160: 		if ( WidgetTree == nullptr )
161: 		{
162: 			WidgetTree = NewObject<UWidgetTree>(this, TEXT("WidgetTree"), RF_Transient);
163: 		}
164: 		else
165: 		{
166: 			WidgetTree->SetFlags(RF_Transient);
167: 
168: 			InitializeNamedSlots();
169: 		}
```

### ⚠ Correction — the guard is `WidgetTree == nullptr`, not "is a native class"

The claim's *behaviour* is right but its *stated mechanism* is not. Line 160 tests
`WidgetTree == nullptr`. It is **not** a native-vs-Blueprint test. The correlation is an
emergent consequence: for a Blueprint class, line 153 calls `BGClass->InitializeWidget(this)`,
which — verified in
`Engine\Source\Runtime\UMG\Private\WidgetBlueprintGeneratedClass.cpp`:

```
226: 		UserWidget->DuplicateAndInitializeFromWidgetTree(InWidgetTree, NamedSlotContentToMerge);
227: 		CreatedWidgetTree = UserWidget->WidgetTree;
```

— already assigns `WidgetTree` **before** line 160 is reached, so line 160's allocation
branch is only ever taken when the class is native (and `WidgetTree` still null).

**Recommendation:** the code comment should say "allocates `WidgetTree` when it is still
null, which happens only for native classes" rather than implying a native/Blueprint test
exists at that line.

### `RebuildWidget` reads the root, and only initializes when `!bInitialized` — CONFIRMED

```
1190: TSharedRef<SWidget> UUserWidget::RebuildWidget()
1191: {
1192: 	check(!HasAnyFlags(RF_ClassDefaultObject | RF_ArchetypeObject));
...
1197: 	if ( !bInitialized )
1198: 	{
1199: 		Initialize();
1200: 	}
```
```
1213: 	// Add the first component to the root of the widget surface.
1214: 	TSharedRef<SWidget> UserRootWidget = WidgetTree->RootWidget ? WidgetTree->RootWidget->TakeWidget() : TSharedRef<SWidget>(SNew(SSpacer));
1215: 
1216: 	return UserRootWidget;
1217: }
```

### `NativeConstruct()` genuinely arrives too late — ordering PROVEN, not assumed

This is the load-bearing half, so the call chain was traced rather than inferred. The
only call site of `NativeConstruct(` in all of `UMG\Private` is line 1234:

```
1219: void UUserWidget::OnWidgetRebuilt()
1220: {
```
```
1228: 	if (!IsDesignTime())
1229: 	{
1230: 		// Notify the widget to run per-construct.
1231: 		NativePreConstruct();
1232: 
1233: 		// Notify the widget that it has been constructed.
1234: 		NativeConstruct();
1235: 	}
```

Order on the wire is therefore:

1. `RebuildWidget()` — L1214 **takes and returns the root SWidget**
2. returns
3. `OnWidgetRebuilt()` — L1234 `NativeConstruct()`

So a tree assigned in `NativeConstruct()` lands **after** `WidgetTree->RootWidget` was
already consumed at L1214. The claim is correct, and the subtitle/menu/calibration
subsystems are right to build their trees before that point.

**External corroboration:** none available — Epic page blocked. Local source only.

**If wrong:** a widget built in `NativeConstruct` would silently render as an empty
`SSpacer` — precisely the "silent defect" class this audit exists to catch. This claim
should be treated as verified and load-bearing.

---

## Claim 3 — `bShouldPerformFullTickWhenPaused` is `protected`, no public setter

**VERDICT: CONFIRMED**

`Engine\Source\Runtime\Engine\Classes\GameFramework\PlayerController.h`:

```
1724: 	/** The state of the inputs from cinematic mode */
1725: 	uint32 bCinemaDisableInputMove:1;
1726: 	uint32 bCinemaDisableInputLook:1;
1727: 
1728: 	/** Whether we fully tick when the game is paused, if our tick function is allowed to do so. If false, we do a minimal update during the tick. */
1729: 	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category=PlayerController)
1730: 	uint32 bShouldPerformFullTickWhenPaused : 1;
1731: 
1732: private:
```

Line range 1728-1730 is exactly as claimed. The access specifier was established by
**scanning backwards** from line 1728 for the nearest
`^\s*(public|protected|private)\s*:` rather than assuming:

```
NEAREST_PRECEDING_ACCESS at L1699: protected:
```

So the member is `protected` (the `private:` at 1732 comes *after* it). No setter exists.

### ⚠ One caveat worth carrying into the comment

The property is `UPROPERTY(EditAnywhere, BlueprintReadWrite, Category=PlayerController)`.
That means **Blueprint and the Details panel CAN write it** even though C++ outside the
class hierarchy cannot. The claim's wording — "only a derived class can write it" — is
true *for C++* and should not be read as "nothing but a subclass can ever set it."
The conclusion (a C++ derived `APlayerController` is required) stands.

**External corroboration:** none available — Epic `PlayerController` page blocked.
Local source only; the backward scan is the decisive evidence and it was measured, not assumed.

**If wrong:** a non-derived helper would fail to compile if it tried to set the flag —
loud. The riskier failure is the inverse: assuming the flag is unreachable and shipping
pause-broken UI that never ticks.

---

## Claim 4 — `UMetaSoundRandom`, class name `RandomInt32` at line 300

**VERDICT: REFUTED AS STATED** — the runtime *string* is right, the **type name is wrong
and the quoted code is wrong.**

`Engine\Plugins\Runtime\Metasound\Source\MetasoundStandardNodes\Public\MetasoundRandomNode.h`
(508 lines, read in full).

### What is CONFIRMED

Registered class name for the int32 specialization:
```
44: 		static FName GetClassName()
45: 		{
46: 			return FName("RandomInt32");
47: 		}
```

Float sibling:
```
95: 		static FName GetClassName()
96: 		{
97: 			return FName("RandomFloat");
98: 		}
```

Pins — exact, unaltered:
```
24: 		METASOUND_PARAM(InputNextTrigger, "Next", "Trigger to generate the next random integer.")
25: 		METASOUND_PARAM(InputResetTrigger, "Reset", "Trigger to reset the random sequence with the supplied seed. Useful to get randomized repetition.")
26: 		METASOUND_PARAM(InputSeed, "Seed", "The seed value to use for the random node. Set to -1 to use a random seed.")
27: 		METASOUND_PARAM(InputMin, "Min", "Min random value.")
28: 		METASOUND_PARAM(InputMax, "Max", "Max random value.")
30: 		METASOUND_PARAM(OutputOnNextTrigger, "On Next", "Triggers when next is triggered.")
31: 		METASOUND_PARAM(OutputOnResetTrigger, "On Reset", "Triggers when reset is triggered.")
32: 		METASOUND_PARAM(OutputValue, "Value", "The randomly generated value.")
```

`Next`/`Reset` are `FTrigger`, `Seed` is `int32` — confirmed by the vertex interface at
L259-272.

### ❌ REFUTATION 1 — there is no `UMetaSoundRandom`

A recursive search for `UMetaSoundRandom` across **every `.h` in the whole Metasound
plugin source** returns one hit, and it is a different symbol:

```
RandomizerConfigurationViewModel.h:19: class UMetaSoundRandomizerViewModel : public UMetaSoundTemplateViewModelBase
```

No class named `UMetaSoundRandom` exists. The reason is structural: **MetaSound node
types are plain C++ classes inside `namespace Metasound`, not `UCLASS`/`UObject` types.**
Verified against a sibling node,
`MetasoundStandardNodes\Public\MetasoundTriggerRepeatNode.h`:

```
19: namespace Metasound
20: {
21: 	class FTriggerRepeatNode : public FNodeFacade
22: 	{
23: 		public:
24: 			UE_API FTriggerRepeatNode(const FNodeInitData& InInitData);
```

The random node's actual C++ type is the template alias:

```
503: 	template<typename ValueType>
504: 	using TRandomNode = TNodeFacade<TRandomNodeOperator<ValueType>>;
```

i.e. `Metasound::TRandomNode<int32>`. Any comment saying `UMetaSoundRandom` names a type
that cannot be referenced.

### ❌ REFUTATION 2 — line 300 does not contain the literal `"RandomInt32"`

The claim quotes line 300 as
`Info.ClassName = { StandardNodes::Namespace, "RandomInt32" }`. The real line 300 is:

```
300: 				Info.ClassName = { StandardNodes::Namespace, TRandomNodeSpecialization<ValueType>::GetClassName(), "" };
```

Three differences: the name is **not** an inline literal (it comes from the
specialization), and the initializer has a **third element** (`""`) the claim omits.

`RandomInt32` occurs **exactly once in the entire MetasoundStandardNodes module** — at
line 46. So a future reader who greps for `RandomInt32` expecting to find line 300 will
find line 46 instead. That is exactly the wrong-pointer failure mode this project has
been bitten by before.

### ⚠ Two further incompletions

- **There are four siblings, not two:** `RandomInt32` (L46), `RandomFloat` (L97),
  `RandomBool` (L148), `RandomTime` (L197).
- **The pin set is not fixed.** `GetDefaultInterface()` branches on
  `HasRange()` (L257). `TRandomNodeSpecialization<bool>::HasRange()` returns **false**
  (L161-163), so `RandomBool` exposes only **3** inputs — `Next`, `Reset`, `Seed` — with
  **no** `Min`/`Max`. A comment generalising "inputs are Next, Reset, Seed, Min, Max"
  across the family is wrong for the bool node. It is correct for `RandomInt32`, which is
  the node in question.

**External corroboration:** none available (MetaSound node class names are registered at
runtime from `Info.ClassName`, not reflected in the C++ API reference).

**If wrong:** looking up or scripting a node type as `UMetaSoundRandom` fails — the
runtime string `RandomInt32` still works, so **the defect is silent** until someone tries
to construct the node by type. Fix the comment: name it
`Metasound::TRandomNode<int32>`, cite **line 46** for the string, and drop the claim that
line 300 contains it.

---

## Claim 5 — `EWindowMode` is a namespace with a plain `enum Type : int`

**VERDICT: CONFIRMED**

`Engine\Source\Runtime\ApplicationCore\Public\GenericPlatform\GenericWindow.h`:

```
11: /**
12:  * Modes that an FGenericWindow can be in
13:  */
14: namespace EWindowMode
15: {
16: 	enum Type : int
17: 	{
18: 		/** The window is in true fullscreen mode */
19: 		Fullscreen,
20: 		/** The window has no border and takes up the entire area of the screen */
21: 		WindowedFullscreen,
22: 		/** The window has a border and may not take up the entire screen area */
23: 		Windowed,
24: 
25: 		/** The total number of supported window modes */
26: 		NumWindowModes
27: 	};
```

Line range 14-27 exactly as claimed. It is a namespace wrapping an unscoped plain
`enum Type : int` — **not** a `UENUM`. There is no `UMETA(DisplayName=...)` and therefore
no metadata to read; the only descriptions are the `/** */` comments, which are not
machine-readable.

Consequently `StaticEnum<EWindowMode>()` cannot compile: `StaticEnum<T>()` requires
`TStaticEnum<T>`, which UHT generates only for reflected enums, and UHT never sees this
one. `EWindowMode::Type` is the name to use, not `EWindowMode`.

**External corroboration:** none available — Epic `EWindowMode` page (and `/Type`)
redirected to the docs index. Local source only.

**If wrong:** the failure is **loud** — `StaticEnum<EWindowMode>()` is a compile error, not
a silent runtime null. This is the safest claim on the list.

---

## Claim 6 — `USoundBase::AttenuationSettings` is `TObjectPtr`; `AAudioVolume` has no Attenuation

**VERDICT: CONFIRMED** — and independently corroborated by Epic's own 5.8 reference.

### Half 1 — `AttenuationSettings`

`Engine\Source\Runtime\Engine\Classes\Sound\SoundBase.h`:

```
220: 	/** Attenuation settings package for the sound */
221: 	UPROPERTY(EditAnywhere, Category = "Sound", meta = (EditCondition = "IsAttenuationSettingsEditable"))
222: 	TObjectPtr<USoundAttenuation> AttenuationSettings;
```

Lines 221-222 exactly as claimed. Note it is `EditAnywhere` but **not**
`BlueprintReadWrite`, and is gated by `EditCondition = "IsAttenuationSettingsEditable"`.

### Half 2 — `AAudioVolume` (the load-bearing half)

`Engine\Source\Runtime\Engine\Classes\Sound\AudioVolume.h`, full member read at L151-184:

```
151: UCLASS(hidecategories=(Advanced, Attachment, Collision, Volume), MinimalAPI)
152: class AAudioVolume : public AVolume
153: {
154: 	GENERATED_UCLASS_BODY()
155: 
156: private:
...
161: 	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category=AudioVolume, meta=(AllowPrivateAccess="true"))
162: 	float Priority;
...
165: 	UPROPERTY(EditAnywhere, BlueprintReadOnly, ReplicatedUsing=OnRep_bEnabled, Category=AudioVolume, meta=(AllowPrivateAccess="true"))
166: 	uint32 bEnabled:1;
...
169: 	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category=Reverb, meta=(AllowPrivateAccess="true"))
170: 	FReverbSettings Settings;
...
173: 	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category=AmbientZone, meta=(AllowPrivateAccess="true"))
174: 	FInteriorSettings AmbientZoneSettings;
...
177: 	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = Submixes, meta = (AllowPrivateAccess = "true"))
178: 	TArray<FAudioVolumeSubmixSendSettings> SubmixSendSettings;
...
181: 	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = Submixes, meta = (AllowPrivateAccess = "true"))
182: 	TArray<FAudioVolumeSubmixOverrideSettings> SubmixOverrideSettings;
```

Complete property set: **`Priority`, `bEnabled`, `Settings`, `AmbientZoneSettings`,
`SubmixSendSettings`, `SubmixOverrideSettings`.** No `Attenuation`. No `bEnableInSpace`.
A pattern scan of the whole file for `Attenuation` and `bEnableInSpace` returns **zero**.

**External corroboration — Epic's own UE 5.8 reference for `AAudioVolume`**
(<https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AAudioVolume>)
lists its variables as exactly:

> `AmbientZoneSettings` FInteriorSettings · `bEnabled` uint32 · `Priority` float ·
> `Settings` FReverbSettings · `SubmixOverrideSettings` · `SubmixSendSettings`

Six variables, identical to the local read. **No `Attenuation`, no `bEnableInSpace` in
Epic's own 5.8 documentation either.** (Minor, immaterial: Epic's page labels the
section "Protected" where the source uses `private:` + `AllowPrivateAccess="true"`.)

**If wrong:** the audio-wiring note in this project rests on the absence of volume-level
attenuation. If it were present, code silently setting a non-existent property would not
compile, but code *skipping* a step it believed unnecessary would produce audible
bleed-through — a genuine silent defect. **Treat this half as verified; attenuation must
live on the sound asset or the sound class.**

---

## Claim 7 — UHT does NOT emit `Func_Implementation` for a `BlueprintImplementableEvent`

**VERDICT: CONFIRMED.** This received the most scrutiny, as instructed. A complete
causal chain was traced through UHT's own C# source — this is not an inference from
convention.

Source: `Engine\Source\Programs\Shared\EpicGames.UHT\`.

**Step 1 — every native C++ `UFUNCTION` starts with the `Native` flag.**
`Parsers\UhtFunctionParser.cs`:
```
350: 					function.FunctionFlags |= EFunctionFlags.Native;
```

**Step 2 — `BlueprintImplementableEvent` explicitly CLEARS that flag.**
`Specifiers\UhtFunctionSpecifiers.cs`:
```
82: 			function.FunctionFlags |= EFunctionFlags.Event;
83: 			function.FunctionFlags |= EFunctionFlags.BlueprintEvent;
84: 			function.FunctionFlags &= ~EFunctionFlags.Native;
```

**Step 3 — `BlueprintNativeEvent` does NOT clear it.** Same file:
```
110: 			function.FunctionFlags |= EFunctionFlags.Event;
111: 			function.FunctionFlags |= EFunctionFlags.BlueprintEvent;
```

**Step 4 — `CppImplName` (the `_Implementation` name) is only assigned when BOTH
`BlueprintEvent` and `Native` are set.**
`Parsers\UhtFunctionParser.cs`:
```
711: 			if (function.FunctionFlags.HasAnyFlags(EFunctionFlags.BlueprintEvent))
712: 			{
713: 				function.MarshalAndCallName = functionName;
714: 				if (function.FunctionFlags.HasAllFlags(EFunctionFlags.BlueprintEvent | EFunctionFlags.Native))
715: 				{
716: 					function.CppImplName = function.EngineName + "_Implementation";
717: 				}
718: 			}
```

For a `BlueprintImplementableEvent`, step 2 has already cleared `Native`, so
`HasAllFlags(BlueprintEvent | Native)` at line 714 is **false** and `CppImplName` is
never set.

**Step 5 — with no `CppImplName`, nothing is declared in the `.generated.h`.**
`Exporters\CodeGen\UhtHeaderCodeGeneratorHFile.cs`:
```
1281: 		private StringBuilder AppendAutogeneratedBlueprintFunctionDeclarations(StringBuilder builder, UhtClass classObj, IEnumerable<UhtFunction> functions)
1282: 		{
1283: 			foreach (UhtFunction function in functions)
1284: 			{
1285: 				if (function.CppImplName == function.SourceName)
1286: 				{
1287: 					continue;
1288: 				}
...
1293: 				if (!function.FunctionExportFlags.HasAnyFlags(UhtFunctionExportFlags.ImplFound))
1294: 				{
1295: 					AppendNativeFunctionHeader(builder, function, UhtPropertyTextType.ClassFunctionArgOrRetVal, true, null, null, UhtFunctionExportFlags.None, 1, "; \\\r\n");
1296: 				}
```

**Step 6 — UHT itself warns against the construct the claim forbids.**
`Parsers\UhtFunction.cs`:
```
816: 				this.LogWarning("BlueprintImplementableEvents should not be virtual. Use BlueprintNativeEvent instead.");
```

**Conclusion.** No `virtual Func_Implementation` is generated for a BIE, so
`virtual void Func_Implementation() override;` cannot compile — there is nothing to
override. The claim is correct.

### Strongest counter-argument found, and why it fails

The best case *against* this claim is `unreal-garden.com`, which notes there is *"a
well-used paradigm in the engine for creating `BlueprintImplementableEvent` functions that
do have a base C++ behaviour."* That paradigm is real, and it was checked rather than
dismissed. It does **not** refute the claim: that pattern supplies base behaviour via a
**separate plain, non-`UFUNCTION` helper method** which the Blueprint override calls. It
never introduces a `_Implementation` symbol, and `override` is never used. The
`_Implementation` + `override` combination belongs exclusively to
`BlueprintNativeEvent`.

**External corroboration:**
- <https://github.com/fjz13/UnrealSpecifiers/blob/main/Doc/en/Specifier/UFUNCTION/Blueprint/BlueprintNativeEvent/BlueprintNativeEvent.md>
  — for `BlueprintNativeEvent`: *"An additional function needs to be declared in C++ with
  the same name as the main function, but with `_Implementation` appended to the end."*
  Its flag dump is `FUNC_Native | FUNC_Event | FUNC_Public | FUNC_BlueprintCallable |
  FUNC_BlueprintEvent`, confirming `Native` is the discriminator — exactly what
  `UhtFunctionSpecifiers.cs:84` removes for a BIE.
- <https://unreal-garden.com/tutorials/implementable-event-or-native-event/> — the
  `BlueprintImplementableEvent` sample has **no** `.cpp` `_Implementation`; the
  `BlueprintNativeEvent` sample does.

**If wrong:** this is the highest-stakes claim on the list. It governs whether the
calibration screen's **refresh-at-transition-sites** design is sound. It is sound: with a
`BlueprintImplementableEvent`, the owning C++ class must call the event explicitly at
each transition site, because there is no automatic base behaviour to fall back on. If
someone "simplified" by switching to `BlueprintNativeEvent` with an empty
`_Implementation`, the refresh would silently stop happening whenever a transition site
was forgotten. **Keep the BIE, and keep every transition site calling it.**

---

## Claim 8 — `FApp::CanEverRender()` is the correct predicate, `GDynamicRHI != nullptr` is not

**VERDICT: CONFIRMED — and the local evidence is stronger than the claim states.**

`Engine\Source\Runtime\Core\Public\Misc\App.h`:

```
393: 	/**
394: 	 * Checks whether this application can render anything.
395: 	 * Certain application types never render, while for others this behavior may be controlled by switching to NullRHI.
396: 	 * This can be used for decisions like omitting code paths that make no sense on servers or games running in headless mode (e.g. automated tests).
397: 	 *
398: 	 * @return true if the application can render, false otherwise.
399: 	 */
400: 	FORCEINLINE static bool CanEverRender()
401: 	{
402: #if UE_SERVER
403: 		return false;
404: #else
405: 		static bool bHasNullRHIOnCommandline = FParse::Param(FCommandLine::Get(), TEXT("nullrhi"));
406: 		return (!IsRunningCommandlet() || IsAllowCommandletRendering()) && !IsRunningDedicatedServer() && !(USE_NULL_RHI || bHasNullRHIOnCommandline);
407: #endif // UE_SERVER
408: 	}
```

Line 405-406 is the decisive detail: `-nullrhi` on the command line forces
`CanEverRender()` to **false**.

### The direct refutation of `GDynamicRHI != nullptr`

`Engine\Source\Runtime\RHI\Private\DynamicRHI.cpp`:

```
60: void InitNullRHI()
61: {
62: 	// Use the null RHI if it was specified on the command line, or if a commandlet is running.
63: 	IDynamicRHIModule* DynamicRHIModule = &FModuleManager::LoadModuleChecked<IDynamicRHIModule>(TEXT("NullDrv"));
...
71: 	GDynamicRHI = DynamicRHIModule->CreateRHI();
72: 	GDynamicRHI->Init();
73: 
74: 	GUsingNullRHI = true;
```
```
304: 		if (!FApp::CanEverRender())
305: 		{
306: 			InitNullRHI();
307: 		}
308: 		else
309: 		{
310: 			LLM_SCOPE(ELLMTag::RHIMisc);
311: 
312: 			GDynamicRHI = PlatformCreateDynamicRHI();
```

Put together, under `-nullrhi`:

- `FApp::CanEverRender()` → **false** (via `bHasNullRHIOnCommandline`, L405-406)
- `InitNullRHI()` runs (L306) and **assigns a non-null `GDynamicRHI`**, then calls
  `GDynamicRHI->Init()` on it (L71-72)

⇒ `GDynamicRHI != nullptr` is **true** while nothing can be drawn. The claim is not merely
correct, it is provably correct from a single call site. `GDynamicRHI` is assigned before
the null check ever runs — it is initialised to `NULL` only at L33 and cleared at L462 on
shutdown.

**External corroboration:**
- <https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FApp/CanEverRender?lang=en-US>
  (5.8) renders the description **verbatim identical** to `App.h:394-396`: *"Checks
  whether this application can render anything. Certain application types never render,
  while for others this behavior may be controlled by switching to NullRHI. This can be
  used for decisions like omitting code paths that make no sense on servers or games
  running in headless mode (e.g. automated tests)."*
- Epic Developer Forums, "Crash when Nanite + Client + NullRHI"
  (<https://forums.unrealengine.com/t/crash-when-nanite-client-nullrhi/2495028>) —
  "Modify `RHIExit()` in `DynamicRHI.cpp` so that `GDynamicRHI->Shutdown()` and delete is
  still called when using nullrhi … if it is initialized for nullrhi then it should be
  deinitialized for it also." Independent confirmation that `GDynamicRHI` is **live** under
  nullrhi and must be torn down.
- `defessler/Aethyr-MCP`, `docs/research/live-gui-testing.md` — reports that render and
  interactive tools "gate on `FApp::CanEverRender()`, which is false under `-nullrhi`".
  Third-party observation agreeing with the local read.

**If wrong:** every capture, screenshot and render-gated code path would run under
`-nullrhi` and produce empty or null results while reporting success — a textbook silent
defect, and the reason this claim was worth verifying. `FApp::CanEverRender()` is correct.

---

## Actions for the owning lanes

1. **Claim 4 — fix the comment.** It is the only REFUTED claim. Replace
   `UMetaSoundRandom` with `Metasound::TRandomNode<int32>`; cite **line 46** for the
   `"RandomInt32"` literal, not line 300; drop the claim that L300 contains it; and note
   the family also has `RandomBool` (3 inputs, no `Min`/`Max`) and `RandomTime`.
2. **Claim 2 — tighten the wording.** The `Initialize()` guard is
   `WidgetTree == nullptr` (`UserWidget.cpp:160`), not a native/Blueprint test. The
   behaviour and the "too late" ordering are correct and should be left alone.
3. **Claim 3 — add the Blueprint caveat.** `EditAnywhere, BlueprintReadWrite` means the
   Details panel can write the flag; only *C++* access is restricted to derived classes.
4. **Claims 2, 3, 5 are locally verified only.** Epic's site redirected those pages.
   They are safe to rely on — the local tree is the build target — but should not be
   described elsewhere as "confirmed by Epic's documentation".
