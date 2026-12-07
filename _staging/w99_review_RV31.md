# w99 lane RV31 — NVIDIA plugin review (NIS + Streamline feature plugins)

Scope: `Plugins/NIS/Source/**`, `Plugins/StreamlineDLSSG/**`, `Plugins/StreamlineDeepDVC/**`,
`Plugins/StreamlineNGXCommon/**`, `Plugins/StreamlineReflex/**`, plus the shared StreamlineCore
files that carry this lane's logic (`StreamlineDLSSG.cpp`, `StreamlineReflex.cpp`,
`StreamlineDeepDVC.cpp`, `StreamlineDLSSGCustomPresent.*`).

Versions: Streamline `8.8.0-SL2.14.1` (plugin descriptors), NIS SDK 1.0.3 (`NIS_Config.h`).
Method: full read of every file in the lane, cross-checked against the bundled primary sources
(`Plugins/StreamlineCore/Source/ThirdParty/Streamline/include/sl_dlss_g.h`,
`Plugins/StreamlineCore/Docs/ProgrammingGuide*.md`) and the engine source at
`E:\fortnite\UE_5.9`. Read-only lane: no edits, no build, no editor, no tests. Anything that
depends on runtime behaviour I could not run is marked UNVERIFIED.

Baseline: the only local source changes in these trees are the prior lane's two fixes
(`NISLibrary.cpp:176` `%d` -> `%lld`, `StreamlineDLSSG.cpp:683` `int32` cast). Both are correct
and are not re-reported.

## Findings (ordered by severity)

### 1. MEDIUM — `r.Streamline.ViewIndexToTag` is evaluated as a boolean, so the tagged view is always index 1

Location: `Plugins/StreamlineCore/Source/StreamlineCore/Private/StreamlineDLSSG.cpp:295`

```cpp
if (const int32 ViewIndexToTag = CVarStreamlineViewIndexToTag->GetInt() != -1)
```

`!=` binds tighter than `=`, so the initializer is the boolean result of the comparison and
`ViewIndexToTag` is 0 or 1 — never the cvar's value. Whenever the cvar is not `-1` the value is
1, and the loop below (`:297-306`) compares the array index against 1 instead of against the
requested view. The cvar's own contract is "Which view of a view family to tag: 0 first view,
1..n nth view" (`StreamlineViewExtension.cpp:106-112`, whose `GetViewIndexToTag()` at `:124-127`
reads the cvar correctly).

Effect: with `r.Streamline.ViewIndexToTag = 0` or `>= 2` the filter keeps the wrong view (index
1), and with a single view in the backbuffer nothing is filtered at all. It only feeds
`ViewsInThisBackBuffer`, which is consumed by the tagging loop at `:324-340`, so the blast radius
is the `r.Streamline.ViewIndexToTag` debugging path, not the default path (`-1` keeps every view,
which is correct).

Fix:

```cpp
const int32 ViewIndexToTag = CVarStreamlineViewIndexToTag->GetInt();
if (ViewIndexToTag != -1)
{
    for (int32 ViewIndex = 0; ViewIndex < ViewsInThisBackBuffer.Num(); ++ViewIndex)
    {
        if (ViewIndex == ViewIndexToTag)
        {
            ...
```

### 2. MEDIUM — `slReflexGetState` failures report the wrong result code (`Result`, not `ResultReflexGetState`)

Location: `Plugins/StreamlineCore/Source/StreamlineCore/Private/StreamlineReflex.cpp:125` and `:133`

`Result` at `:116` is the `SLisFeatureSupported` result; `ResultReflexGetState` at `:123` is the
`slReflexGetState` result. Both the `checkf` (`:125`) and the `else` log (`:133`) format `Result`
— the support query, normally `eOk` — so when `slReflexGetState` actually fails, the message
prints `slReflexGetState failed (eOk)` and hides the cause. The failure is exactly the case these
diagnostics exist for.

Fix: use `ResultReflexGetState` in both calls:

```cpp
checkf(ResultReflexGetState == sl::Result::eOk, TEXT("slReflexGetState failed (%s)"),
    ANSI_TO_TCHAR(sl::getResultAsStr(ResultReflexGetState)));
...
UE_LOG(LogStreamline, Log, TEXT("%s slReflexGetState failed (%s)"),
    ANSI_TO_TCHAR(__FUNCTION__), ANSI_TO_TCHAR(sl::getResultAsStr(ResultReflexGetState)));
```

### 3. MEDIUM — the first DLSS-G lifetime query passes `numFramesToGenerate = 0`, outside the SDK's 1..max range

Location: `Plugins/StreamlineCore/Source/StreamlineCore/Private/StreamlineDLSSG.cpp:620-621`,
`:645`, `:552`

`GetDLSSGStatusFromStreamline(true)` zeroes `GDLSSGMinGeneratedFrames` and
`GDLSSGMaxGeneratedFrames` (`:620-621`) and then builds the query options, where
`GetStreamlineDLSSGNumFramesToGenerate()` clamps `r.Streamline.DLSSG.FramesToGenerate` into
`[GDLSSGMinGeneratedFrames, GDLSSGMaxGeneratedFrames]` — i.e. into `[0, 0]` — and returns 0
(`:552`, `:645`). The resulting `sl::DLSSGOptions::numFramesToGenerate = 0` is passed to
`slDLSSGGetState` while `.mode` is `eOn` (project: `r.Streamline.DLSSG.Enable=1`,
`Config/DefaultEngine.ini:536`).

The bundled SDK header is the spec: `Source/ThirdParty/Streamline/include/sl_dlss_g.h:75-79`
documents the field as "Number of frames to generate inbetween fully rendered frames. Cannot
exceed DLSSGState::numFramesToGenerateMax. For 2x multiplier ... 1", with default 1; and
`:159-164` defines `numFramesToGenerateMax` as the upper bound. 0 is not a multiplier and is
outside the documented domain. Runtime impact is UNVERIFIED because this machine reports DLSS-G
unsupported (`_staging/w93_lure_run.log:1595`
`SLisFeatureSupported(kFeature_DLSS_G) -> (6, Result::eErrorNoSupportedAdapterFound)`), but the
call is issued on startup on every DLSS-G-capable machine.

Fix: seed the bounds with a legal value before the lifetime query — `GDLSSGMinGeneratedFrames =
1; GDLSSGMaxGeneratedFrames = 1;` at `:620-621` (and change the definitions at `:446-447` to 1 as
well). The query then sends 1 (the SDK default), and the real maximum is adopted from
`State.numFramesToGenerateMax` at `:676`.

### 4. LOW — `SetReflexMode` is a silent no-op before StreamlineCore registers its handlers

Location: `Plugins/StreamlineReflex/Source/StreamlineReflexBlueprint/Private/StreamlineLibraryReflex.cpp:58-98`

`SetReflexMode` (`:63-74`) and `GetReflexMode` (`:82-95`) walk
`IModularFeatures::GetModularFeatureImplementations<IMaxTickRateHandlerModule>()` and act only on
the entry that equals `GetStreamlineReflexMaxTickRateHandler()`. That handler is registered by
`RegisterStreamlineReflexHooks()` (`StreamlineCore.cpp:141`), which runs from
`FStreamlineCoreModule::StartupModule`; both modules load at `PostEngineInit`
(`StreamlineCore.uplugin:36`, `StreamlineReflex.uplugin:20`). A caller that runs earlier finds
an empty list: the write is dropped with no log, and the read falls through to
`return EStreamlineReflexMode::Off` (`:97`).

Measured in the project: `_staging/w93_lure_run.log:1622` logs the project's
"Reflex mode 1 was requested but 0 is in force" at `15.37.10.547`, while
`RegisterStreamlineReflexHooks Enter` is at `:1710` at `15.37.10.780` — 233 ms later. The
project has already analysed this and worked around it (`GNGameUserSettings.cpp:2277-2299`;
shipped defaults come from `Config/DefaultEngine.ini:577-578`, and user choices apply after the
plugin loads), so on this project it is a log-quality issue, not a broken feature. As a plugin
contract it is still a silent loss of an explicit request (for example Boost while the ini says
LowLatency).

Fix (minimal, no early singleton creation): when the walk finds no Streamline handler, write the
same two cvars the handler writes — `t.Streamline.Reflex.Enable` (0/1) and
`t.Streamline.Reflex.Mode` (0/1/2, i.e. `EStreamlineReflexMode::Boost` (3) maps to 2) — via
`IConsoleManager::Get().FindConsoleVariable(...)` + `SetWithCurrentPriority`, and log once. Read
the same cvars back in `GetReflexMode` when no handler is registered so the early read-back is
truthful.

### 5. LOW — `IsNISModeSupported` ignores its parameter and can never say no

Location: `Plugins/NIS/Source/NISBlueprint/Private/NISLibrary.cpp:50-53`

```cpp
bool UNISLibrary::IsNISModeSupported(UNISMode NISMode)
{
    return true;
}
```

The parameter is unused, no enum validation and no hardware check. Consequence:
`GetSupportedNISModes` (`:74-93`) lists every valid enum value even when `IsNISSupported()` is
false, so a UI populated from it offers NIS on hardware the same class says cannot run it —
`GetDefaultNISMode` (`:206-216`) correctly returns `Off` in that case, so the two functions
disagree. Every sibling library gates this way (`StreamlineLibraryDLSSG.cpp:97-135`).

Fix: validate the enum exactly as `SetNISMode` does (`:124-127`) and gate on hardware:

```cpp
const UEnum* Enum = StaticEnum<UNISMode>();
if (!Enum->IsValidEnumValue(int64(NISMode)) || Enum->GetMaxEnumValue() == int64(NISMode))
{
    return false;
}
return NISMode == UNISMode::Off || IsNISSupported();
```

### 6. LOW — `GetNISRecommendedScreenPercentage(Off)` returns 1.0 in a 50..100 percent scale

Location: `Plugins/NIS/Source/NISBlueprint/Private/NISLibrary.cpp:107-108`

Every other arm returns a percentage: 77.0 / 66.667 / 59.0 / 50.0, and
`GetNISScreenPercentageRange` (`:55-72`) returns 50..100. `Off` returns `1.0f`, which means 1% if
fed back into `r.ScreenPercentage` — the documented use of the function ("Returns the recommended
screen percentage for a given NIS mode", `NISLibrary.h:66-68`). `SetNISMode` never reads this arm
(its call at `:155` is inside `if (bNISUpscalingEnabled)`), so this is a Blueprint-facing
inconsistency, not a broken path.

Fix: `case UNISMode::Off: return 100.0f;`

### 7. LOW — `SetNISMode(Off)` leaves the upscaler cvars at their NIS values (intent UNVERIFIED)

Location: `Plugins/NIS/Source/NISBlueprint/Private/NISLibrary.cpp:122-181`

Enabling NIS writes `r.TemporalAA.Upscaler = 0` (`:146-147`), `r.TemporalAA.Upsampling = 0`
(`:149-150`), `r.ScreenPercentage = <77..50>` (`:156`) and `r.MipMapLODBias` (`:165`). Calling
`SetNISMode(UNISMode::Off)` only writes `r.NIS.Upscaling = 0` (`:140-141`) and skips the whole
block, so the temporal upscaler stays disabled and the screen percentage stays at the last NIS
value; nothing else in the plugin restores them. The function's own doc comment (`NISLibrary.h:74`)
claims ownership of those cvars, which argues it should restore them; if the intended contract is
"caller restores its own TAA settings", this is not a defect. Marked UNVERIFIED for that reason.

Fix if symmetric behaviour is intended: save the pre-NIS `r.ScreenPercentage` /
`r.TemporalAA.Upscaler` / `r.TemporalAA.Upsampling` values on the first enable and restore them
in the Off arm (and reset the automatic mip bias).

### 8. LOW — duplicate `LOCTEXT` key in the NIS on-screen messages, plus two unused format arguments

Location: `Plugins/NIS/Source/NISCore/Private/NISUpscaler.cpp:234` and `:246`

Both messages use `LOCTEXT("NISOtherUpscalerActive", ...)` with different source strings, inside
the same `LOCTEXT_NAMESPACE "FNISModule"` (`:19`). Localization identity is namespace + key, so
the second string collides with the first; a localized build can only resolve one of them and the
gather reports the conflict. In addition, the second `FText::Format` (`:249-252`) passes two
arguments to a format string that has no `{0}`/`{1}` placeholders — copy-pasted from the first
block (`:237-240`), where they are used.

Fix: key the second message separately (for example `"NISPrimaryAndSecondaryUpscaling"`) and call
`FText::Format(Format)` with no arguments, or use the `FTextFormat` directly.

### 9. LOW — dead NIS members, a forward declaration of a nonexistent type, and two nonexistent friend classes

Locations:

- `Plugins/NIS/Source/NISBlueprint/Public/NISLibrary.h:24` `class FNISUpscaler;` — no such type
  exists anywhere in the plugin (grep across `Plugins/NIS/Source`).
- `NISLibrary.h:92-93` / `NISLibrary.cpp:27`, `:29` — `NISSupport` and `NISUpscaler` are
  declared and defined but never read (grep: only those four lines).
- `Plugins/NIS/Source/NISCore/Public/NISCore.h:29` — `TUniquePtr<FNVImageUpscaler> NISUpscaler;`
  is never touched by `NISCore.cpp`.
- `Plugins/NIS/Source/NISCore/Private/NISUpscaler.h:37` — `friend class FNISModule;` names a
  class that does not exist; the module class is `FNISCoreModule` (`NISCore.cpp:64`), and
  "FNISModule" exists only as an `LOCTEXT_NAMESPACE` string (`NISCore.cpp:26`,
  `NISUpscaler.cpp:19`).
- Same species elsewhere in the lane: `Plugins/StreamlineDLSSG/Source/StreamlineDLSSGBlueprint/Public/StreamlineLibraryDLSSG.h:52`
  and `Plugins/StreamlineDeepDVC/Source/StreamlineDeepDVCBlueprint/Public/StreamlineLibraryDeepDVC.h:43`
  both declare `friend class FStreamlineBlueprintModule;`; the actual module classes are
  `FStreamlineLibraryDLSSGBlueprintModule` (`StreamlineLibraryDLSSG.cpp:429`) and
  `FStreamlineLibraryDeepDVCBlueprintModule` (`StreamlineLibaryDeepDVC.cpp:342`).

Fix: delete all of them (`NISSupport`, `NISUpscaler` x2, the forward declaration, and the three
friend declarations).

### 10. LOW — dead code in the DeepDVC blueprint library

Location: `Plugins/StreamlineDeepDVC/Source/StreamlineDeepDVCBlueprint/Private/StreamlineLibaryDeepDVC.cpp`

- `:44-47` `ShowDeepDVCSDebugOnScreenMessages()` has zero callers. `GetDeepDVCOnScreenMessages`
  (`:54-63`) registers as an `OnGetOnScreenMessages` delegate but adds no message; contrast the
  DLSSG library, which actually calls its `ShowDLSSSDebugOnScreenMessages()` (`StreamlineLibraryDLSSG.cpp:79`).
- `:72` and `:160` `const UEnum* Enum = StaticEnum<EStreamlineDeepDVCMode>();` are unused locals.
- `:197-208` `GetDefaultDeepDVCMode` has two branches that both `return EStreamlineDeepDVCMode::Off`.

Fix: either wire the on-screen message the way DLSSG does, or delete the static function and the
delegate registration; delete the two `Enum` locals; collapse `GetDefaultDeepDVCMode` to
`return EStreamlineDeepDVCMode::Off;` after the `TRY_INIT` (do not change the returned value
without NVIDIA intent).

### 11. LOW — duplicated 15-assignment reset block in `FStreamlineLatencyMarkers::Tick`

Location: `Plugins/StreamlineCore/Source/StreamlineCore/Private/StreamlineReflex.cpp:494-527`

The `else` arm resets `AverageTotalLatencyMs` ... `GPURenderOffsetMs` once (`:494-509`) and then
resets the same fifteen members again in the same order (`:511-526`). The second block is dead.

Fix: delete `:511-526` (keep the commented explanation at `:492-493`).

### 12. LOW — `SetFlags` error message prints the stored flags instead of the rejected argument

Location: `Plugins/StreamlineCore/Source/StreamlineCore/Private/StreamlineReflex.cpp:255`

Inside `SetFlags(uint32 Flags)`, the invalid-flags branch logs
`TEXT("invalid FStreamlineMaxTickRateHandler::GetFlags=%u"), GetFlags()`. The switch is on the
incoming `Flags` (`:252`), so the message reports the previous state rather than the value that
was rejected. (The same text at `:371` inside `HandleMaxTickRate` is correct, because there the
switch is on `GetFlags()`.)

Fix: format `Flags` (and rename the message to `SetFlags=`).

### 13. LOW — non-Streamline stub claims DLSS-G vsync support

Location: `Plugins/StreamlineDLSSG/Source/StreamlineDLSSGBlueprint/Private/StreamlineLibraryDLSSG.cpp:311-318`

With `WITH_STREAMLINE=0`, `GetDLSSGIsVsyncSupportAvailable()` returns `true`, while every sibling
stub reports absence (`GetDLSSGMode` returns `Off` at `:334`, `IsDLSSGSupported` is false through
`UStreamlineLibrary`). A UI that trusts the flag would claim DLSS-G vsync support on a platform
built without Streamline at all.

Fix: `return false;` in the `#else` arm.

### 14. LOW — stale or incorrect documentation comments

- `Plugins/StreamlineCore/Source/StreamlineCore/Private/StreamlineDLSSG.cpp:119-124` — the
  `r.Streamline.DLSSG.FramesToGenerate` help says "1..3", but the blueprint library supports
  On2X..On6X, i.e. frames 1..5 (`StreamlineLibraryDLSSG.cpp:224-235`, `:243-265`).
- `Plugins/NIS/Source/NISBlueprint/Public/NISLibrary.h:54` — "details can be retrieved via
  QueryNISSupport"; no such function exists in the plugin (grep: only this comment).
- `NISLibrary.h:82` — points at `r.NGX.NIS.Sharpness`; the cvar is `r.NIS.Sharpness`
  (`NISLibrary.cpp:196`, `NISShaders.cpp:58`).
- `NISLibrary.h:74` — says `SetNISMode` sets `r.NIS.Enable`; the code only reads it (`:136`) and
  never writes it.
- `Plugins/StreamlineDeepDVC/Source/StreamlineDeepDVCBlueprint/Public/StreamlineLibraryDeepDVC.h:84`
  and `:92` — the cvar names open a quote (`("r.Streamline.DeepDVC.Intensity)`) and never close
  it.

Fix: correct the text (no behaviour change).

### 15. LOW — module API macro repeated on out-of-line definitions

Location: `Plugins/StreamlineDLSSG/Source/StreamlineDLSSGBlueprint/Private/StreamlineLibraryDLSSG.cpp:302`
and `Plugins/StreamlineDeepDVC/Source/StreamlineDeepDVCBlueprint/Private/StreamlineLibaryDeepDVC.cpp:210`,
`:226`, `:242`, `:257`

The headers already declare these functions with `UE_API`
(`#define UE_API STREAMLINEDLSSGBLUEPRINT_API` at `StreamlineLibraryDLSSG.h:24`,
`STREAMLINEDEEPDVCBLUEPRINT_API` at `StreamlineLibraryDeepDVC.h:24`), so repeating the macro on
the definitions is redundant. Harmless on MSVC, but noise.

Fix: drop the macro prefix on the definitions.

## Verified with no issue

- The two prior local fixes are correct: `NISLibrary.cpp:175-177` uses `%lld` with
  `int64(NISMode)` (MSVC accepts `%lld` for `__int64`), and `StreamlineDLSSG.cpp:683-684` casts
  `State.status` to `int32` for `%d` while still using the enum overload for the string.
- Auto `_MAX` handling is correct everywhere in the lane. UE 5.9 constructs UEnums with
  `EAddMaxKeyIfMissing::Yes` (`Engine/Source/Runtime/CoreUObject/Private/UObject/UObjectConstructInternal.h:177`);
  `UEnum::SetEnums` appends `<Name>_MAX` at `max + 1` (`Enum.cpp:1129-1146`); and
  `UEnum::GetMaxEnumValue` is computed from the final name array (`Enum.cpp:485-488`). So
  `NumEnums() - 1` (`StreamlineLibraryDLSSG.cpp:144`, `StreamlineLibraryReflex.cpp:126`) and the
  `GetMaxEnumValue()` comparisons (`NISLibrary.cpp:82`, `:127`; `StreamlineLibrary.h:160-164`)
  all skip only the synthetic maximum.
- The DLSS-G mode <-> cvar mappings round-trip correctly: `On2X..On6X` map to frames 1..5 and
  back (`StreamlineLibraryDLSSG.cpp:188-265`); `Auto`/`OnDynamic` use 2/3 consistently.
- The per-header `#define UE_API <MODULE>_API` / `#undef UE_API` pattern matches the engine's own
  convention; UE 5.9 has no global `UE_API`.
- `StreamlineNGXCommon.h:17`'s local `UE_VERSION_AT_LEAST` is required: the 5.9
  `EngineVersionComparison.h` provides `UE_VERSION_OLDER_THAN` (`:24`) but no `..._AT_LEAST`.
  Hygiene note only: it is defined unguarded and never `#undef`-ed, so it leaks to every
  translation unit that includes the header.
- `StreamlineDLSSGCustomPresent::OnBackBufferResize` clearing tracked views, the DLSSG/DeepDVC
  RDG pass setup, and the NIS shader permutation/coefficient code showed no defect in this pass.

## Known and already handled by the project (not counted as a finding)

- `UStreamlineLibraryDLSSG::GetDefaultDLSSGMode` (`StreamlineLibraryDLSSG.cpp:337-359`) returns
  `Auto` on hardware without Dynamic MFG and `Off` on hardware with it. That is internally
  inconsistent for a function named "default", but the project documents the behaviour and
  deliberately does not use it (`GNGameUserSettings.h:223-225`, `:746-749`). No action unless
  NVIDIA fixes it upstream.

## Closing

Found 15 issue(s). Ready for implementer.
