# Menu system — plan, bindings, and an honest build receipt

**Lane:** WRITE (source only)
**Date:** 2026-09-29
**Files created, and nothing else touched:**

| File | Bytes | What |
|---|---|---|
| `Source/GrandpaNight/GNMenuSystem.h` | 36 969 | `UGNMenuSystem` + 5 enums + 2 row structs |
| `Source/GrandpaNight/GNMenuSystem.cpp` | 60 932 | implementation + the `[GNLog]` evidence |
| `Research/menu_system_plan_2026-09-29.md` | this file | the report |

No `Config/`, no `.uasset`, no `.umap`, no script, no existing source file, no
`Build.cs`, no editor, no UBT, no git.

> ### ⛔ COMPILE-UNVERIFIED. This lane did not build.
> See §9 for exactly what a build has to confirm. Nothing in this document
> claims the code compiles. Everything claimed below is either a
> `file:line` in the installed tree or a statement about the project's own
> files, and each one is checked.

---

## 1. The gap, restated precisely

Project outcome 5 ("main menu + pause + settings") had **zero** presentation
layer. What it did have is a large finished **data** layer:

* `UGNGameUserSettings` — 1 578 lines, a real `UGameUserSettings` subclass with
  GI / reflections / shadows / AA / Ray Reconstruction / Frame Generation /
  quality tier / HDR output + nits calibration / SDR fallback / audio loudness /
  audio tier, 16 HDR entry points and an `EGN_HDRCalibStep` enum.
* `UGNNitCalibrationWidget` — a finished calibration screen with an SDR branch
  and an HDR branch, a real framebuffer read-back, and an exact cancel path
  (`GNNitCalibration.h:551-864`).

So this is a **presentation** gap, not a data gap, and the whole design of this
lane follows from that one fact: **bind what exists, own nothing that is
already owned.** One writer per cvar is a standing project rule, and
`GNGameUserSettings.h:1-23` records four dead cvars this project shipped
precisely by writing one twice (`r.NGX.DLSSAA.Mode`, `r.NGX.DLSS.Quality`,
`r.NGX.DLSSAA.DLAAEnable`, `r.Streamline.DLSSRR.Enable`). A menu that writes a
cvar directly is that mistake again, with a second owner and no read-back.

---

## 2. Class design, and why

### 2.1 `UGameInstanceSubsystem`, weighed against the alternatives

| Candidate | Verdict |
|---|---|
| `AHUD` | **Rejected.** Per-world: dies on `OpenLevel`, which is exactly what ABANDON NIGHT does. Also not created until a `PlayerController` exists, and the main menu is up *before* a pawn is possessed — the "cannot be dismissed" hazard lives inside this design. |
| `UActorComponent` on an `APlayerController` | **Rejected.** Same per-world travel problem, *and* unreachable at the one moment it is needed: before a local `PlayerController` exists. |
| **`UGameInstanceSubsystem`** | **Chosen.** Created by the engine's subsystem collection when the `UGameInstance` is created — before any world has a `PlayerController`, therefore before any pawn — and its lifetime spans every travel. |

The project already runs one (`UGNAudioDirector`, `GNAudioDirector.h:462`) and
states the same argument at `GNAudioDirector.h:436-457`.

### 2.2 The cost of that choice, stated rather than hidden

Input mode and pause can **only** be applied through a `PlayerController`.
So "the menu is up" and "the world is paused" are two different facts for the
first frames of boot. Both are held as **intent** in
`bPauseRequested` / `bInputModeDirty`, and `TryApplyPendingState()` re-attempts
until a controller appears, on two real engine hooks:

1. `FWorldDelegates::OnPostWorldInitialization` (`World.h:4539`) — fires the
   moment a world exists, so a PIE start or a travel gets an immediate attempt
   rather than waiting out an interval.
2. A core ticker armed **only while something is still pending**
   (`FTSTicker::AddTicker`, `Ticker.h:45`), so the steady state costs nothing.
   `TickPendingState` returns `false` to unregister the moment the state lands,
   and gives up after 5 s with one `Warning` rather than spinning.

`bStatePending` is exposed as `IsAwaitingPlayerControl()` so a UI can show
"waiting" instead of a button that appears broken.

`APlayerController::SetPause` needs **both** a controller and a GameMode
(`PlayerController.cpp`, body inspected) — it returns `false` with a `GameMode`
of null. This is not a hypothetical; it is the boot path, and it is why
`TryApplyPendingState` exists separately from `RequestPause`.

### 2.3 Why the pause does not break the timed night

`AGrandpaNightGameMode` advances `CurrentGameHour` from `Tick` and accumulates
`NightElapsedSeconds` from the **same** `DeltaSeconds` — the class says
deliberately at `GrandpaNightGameMode.h:354-362` that the two are integrated
separately so a mid-night rate change cannot desync the reported figure. A real
pause stops the world tick, so the clock stops, the chase timers stop, and the
audio director's state-driven beds hold. **Nothing in that class needed to
change and this lane changed none of it.** The entire coupling is a *read*:
`AGrandpaNightGameMode::IsNightOver()` (`GrandpaNightGameMode.h:331-333`), used
to refuse a pause over a night that already has a result.

The "UI overlay, world keeps running" alternative is refused outright: a
six-minute night with the clock ticking behind a settings screen is not a
pause, it is a bug that costs the player their night.

---

## 3. The implemented surface

### 3.1 Types

| Type | Values |
|---|---|
| `EGNMenuScreen` | `Closed`, `MainMenu`, `PauseMenu`, `Settings` |
| `EGNMenuAction` | `None`, `Play`, `OpenSettings`, `Quit`, `Resume`, `AbandonNight`, `Back`, `NitsCalibration` |
| `EGNSettingBlocker` | `Available`, `NotOnThisHardware`, `NotActiveOnThisDisplay`, `QueryFailed` |
| `EGNMenuBlocker` | `Available`, `NoWorld`, `NoPlayerController`, `NightAlreadyOver`, `NotANightLevel`, `NoDestinationLevel` |
| `EGNSettingKind` | 14 rows — §4 |
| `EGNScalarKind` | `HDRPaperWhiteNits`, `HDRPeakNits`, `HDRUILevel` |
| `FGNSettingsRow` | `Kind`, `Label`, `OptionValues`, `SelectedIndex`, `UnavailableIndex`, `bSelectable`, `Blocker` |
| `FGNScalarSetting` | `Kind`, `Label`, `Value`, `MinValue`, `MaxValue`, `bSelectable`, `Blocker` |

Two blocker enums, not one: *"the night already has a result"* and *"this GPU
has no RT"* are not the same kind of sentence, and a UI handed one enum for
both has to write copy for the union.

### 3.2 Every implemented function

**`USubsystem` overrides**
```cpp
virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
virtual void Initialize(FSubsystemCollectionBase& Collection) override;
virtual void Deinitialize() override;
```

**Lookup**
```cpp
UFUNCTION(BlueprintPure, meta=(WorldContext="WorldContextObject"))
static UGNMenuSystem* GetMenuSystem(const UObject* WorldContextObject);
```

**Destination level**
```cpp
UFUNCTION(BlueprintCallable) void SetDestinationLevelName(FName InLevelName);
UFUNCTION(BlueprintPure)    FName GetDestinationLevelName() const;
```

**Screen control**
```cpp
UFUNCTION(BlueprintCallable) void OpenMainMenu();
UFUNCTION(BlueprintCallable) void OpenPauseMenu();
UFUNCTION(BlueprintCallable) void OpenSettings();
UFUNCTION(BlueprintCallable) void CloseMenu();
UFUNCTION(BlueprintCallable) void BackFromSettings();
UFUNCTION(BlueprintCallable) void TriggerAction(EGNMenuAction Action);
```

**Confirmations**
```cpp
UFUNCTION(BlueprintCallable) void ConfirmPlay();
UFUNCTION(BlueprintCallable) void ConfirmAbandonNight();
UFUNCTION(BlueprintCallable) void ConfirmQuit();
```

**Nits calibration bridge (onto the EXISTING widget)**
```cpp
UFUNCTION(BlueprintCallable) void SetCalibrationWidgetClass(TSubclassOf<UGNNitCalibrationWidget> InClass);
UFUNCTION(BlueprintCallable) bool OpenNitsCalibration();
UFUNCTION(BlueprintCallable) void CloseNitsCalibration();
```

**Presentation**
```cpp
UFUNCTION(BlueprintCallable) bool PresentScreen(UUserWidget* InWidget, int32 ZOrder = 100);
UFUNCTION(BlueprintPure)    UUserWidget* GetPresentedWidget() const;
```

**State**
```cpp
UFUNCTION(BlueprintPure) EGNMenuScreen GetActiveScreen() const;
UFUNCTION(BlueprintPure) bool IsMenuOpen() const;
UFUNCTION(BlueprintPure) bool IsNitsCalibrationOpen() const;
UFUNCTION(BlueprintPure) bool IsAwaitingPlayerControl() const;
UFUNCTION(BlueprintPure) bool IsWorldPaused() const;
UFUNCTION(BlueprintPure) EGNMenuBlocker GetPauseBlocker() const;
UFUNCTION(BlueprintPure) EGNMenuBlocker GetAbandonBlocker() const;
```

**Settings binding**
```cpp
UFUNCTION(BlueprintPure)    TArray<EGNSettingKind> GetDiscreteSettingRows() const;
UFUNCTION(BlueprintPure)    FGNSettingsRow   DescribeSetting(EGNSettingKind Kind) const;
UFUNCTION(BlueprintCallable) bool            SelectSetting(EGNSettingKind Kind, int32 OptionIndex);
UFUNCTION(BlueprintPure)    TArray<EGNScalarKind> GetScalarSettingRows() const;
UFUNCTION(BlueprintPure)    FGNScalarSetting DescribeScalar(EGNScalarKind Kind) const;
UFUNCTION(BlueprintCallable) bool            SetScalar(EGNScalarKind Kind, float Value);
UFUNCTION(BlueprintCallable) void            ApplyAndSaveSettings();
UFUNCTION(BlueprintPure)    TArray<FString> GetUnappliedSettingNames() const;
UFUNCTION(BlueprintPure)    bool            DidLastApplyTakeEffect() const;
UFUNCTION(BlueprintPure)    static int32    GetResolutionValue(FIntPoint Resolution);
UFUNCTION(BlueprintPure)    static FIntPoint GetResolutionForValue(int32 Value);
```

**UMG seams — one per screen, plus one refusal event**
```cpp
UFUNCTION(BlueprintImplementableEvent) void OnMainMenuShown();
UFUNCTION(BlueprintImplementableEvent) void OnPauseMenuShown();
UFUNCTION(BlueprintImplementableEvent) void OnSettingsShown();
UFUNCTION(BlueprintImplementableEvent) void OnMenuHidden();
UFUNCTION(BlueprintImplementableEvent) void OnActionRefused(EGNMenuAction RefusedAction);
UFUNCTION(BlueprintImplementableEvent) void OnScreenPresented(UUserWidget* PresentedWidget);
```

**Private implementation — 20 members**
```cpp
UWorld*                       ResolveWorld() const;
APlayerController*            ResolveLocalPlayerController() const;
AGrandpaNightGameMode*        ResolveNightGameMode() const;
UGNGameUserSettings*          ResolveSettings() const;
void                          SetScreen(EGNMenuScreen NewScreen);
void                          RequestPause(bool bShouldBePaused);
void                          ApplyInputMode(APlayerController& PC);
bool                          TryApplyPendingState();
bool                          TickPendingState(float DeltaSeconds);
void                          ArmPendingStateTicker();
void                          DisarmPendingStateTicker();
void                          LogRefusal(EGNMenuAction Action, const TCHAR* What, const TCHAR* Reason) const;
FGNSettingsRow                MakeEmptyRow(EGNSettingKind Kind) const;
bool                          CommitRow(const TCHAR* What, UGNGameUserSettings& Settings, const FGNSettingsRow& Row, int32 OptionIndex);
static const TCHAR*           GNMenuActionName(EGNMenuAction Action);
static const TCHAR*           GNMenuScreenName(EGNMenuScreen Screen);
static const TCHAR*           GNSettingKindName(EGNSettingKind Kind);
```

**Self-audit of that list — run as a script, not by eye.** All 49 declared
members matched by name against the `UGNMenuSystem::` definitions in the `.cpp`:
zero declared-but-undefined, zero defined-but-undeclared, zero duplicate
definitions. Brace count `15/15` and paren count `219/219` in the header,
`177/177` and `649/649` in the `.cpp`. A `TODO|FIXME|bNotImplemented|stub`
scan over both files returns **one** hit, and it is a quoted citation
(`GNMenuSystem.h:80`, quoting `GNNitCalibration.h` about passing an empty
`FText`) rather than a marker.

### 3.3 The three screens, and what each button does

| Screen | Button | Path |
|---|---|---|
| Main menu | PLAY | `ConfirmPlay` → checks destination + world → `CloseMenu` → `OpenLevel` |
| | SETTINGS | `OpenSettings` → origin recorded as `MainMenu` |
| | QUIT | `ConfirmQuit` → teardown → `FPlatformMisc::RequestExit(false)` |
| Pause menu | RESUME | `CloseMenu` |
| | SETTINGS | `OpenSettings` → origin recorded as `PauseMenu` |
| | ABANDON NIGHT | `ConfirmAbandonNight` → blocker check → **unpause first** → `OpenLevel` |
| Settings | (rows) | `SelectSetting` / `SetScalar` |
| | CALIBRATE | `OpenNitsCalibration` → `CreateWidget<UGNNitCalibrationWidget>` → `BeginCalibration()` |
| | BACK | `BackFromSettings` → origin screen, or `CloseMenu` when the origin was the main menu |

Every refusal goes through the single `LogRefusal` and produces one
`[GNLog] menu REFUSED what=<token> reason=<token> screen=<s> action=<a>` line.
`EGNMenuAction::None` is what a settings refusal reports to Blueprint, because a
graphics row is not a menu action and inventing one would be a lie the UI would
have to guess around.

**Unpause before travel, on purpose.** A travel while paused still happens, but
the loading screen is composited by the same paused frame loop, so the player
would be watching a frozen world during the one moment they are guaranteed to be
reading it.

---

## 4. Settings: bound, and NOT bound

### 4.1 BOUND — 14 discrete rows + 3 scalars

Every row reads its value from `UGNGameUserSettings` / `UGameUserSettings` and
writes back through the settings class's own setter. **This file writes no
console variable.**

| Row | Options come from | Written through | Notes |
|---|---|---|---|
| `DisplayMode` | `EWindowMode` 0..`NumWindowModes` | `SetFullscreenMode` (`:83`) | reads `GetFullscreenMode` (`:75`), **not** `GetLastConfirmedFullscreenMode` (`:79`) — the latter only moves on `ConfirmVideoMode`, so reading it shows the mode from *before* the player's own change |
| `Resolution` | `UKismetSystemLibrary::GetSupportedFullscreenResolutions` (`KismetSystemLibrary.h:1786`) + desktop + current as fallbacks | `SetScreenResolution` (`:71`) | a failed display query is logged, and the two fallbacks keep the row usable |
| `ResolutionScale` | engine `Min`/`Max` from `GetResolutionScaleInformationEx` (`:184`) + authored 70/80/90/100 | `SetResolutionScaleValueEx` (`:192`) | the authored steps are *filtered into* the engine's range, so a narrowed project gets a legal list |
| `VSync` | 0/1 | `SetVSyncEnabled` (`:115`) | |
| `FrameRateLimit` | 0/30/60/90/120/144/165/240, 0 = uncapped (`:165-167`) | `SetFrameRateLimit` (`:167`) | nearest-option match; the value is a float |
| `QualityTier` | all 5 of `EGN_QualityTier` (`:182-197`) | `SetQualityTier` + **`ApplyQualityTier()`** (`:462`) | both, because the tier is a field *and* the `sg.*` level — setting only the field leaves the dropdown lying |
| `HardwareRayTracing` | 0/1, gated on `IsRayReconstructionAvailable()` (`:522`) | `SetGIMode` + `SetReflectionsMode` + `SetShadowsMode` | **a composite — see §4.2** |
| `GlobalIllumination` | all 3 of `EGN_GIMode` (`:43-51`) | `SetGIMode` (`:411`) | Path Tracing option greyed via `IsPathTracingAvailable()` (`:545`) |
| `Reflections` | all 3 of `EGN_Reflections` (`:55-63`) | `SetReflectionsMode` (`:417`) | |
| `Shadows` | all 3 of `EGN_Shadows` (`:147-155`) | `SetShadowsMode` (`:423`) | |
| `AntiAliasing` | **`GetSelectableAAModes()`** (`:506`), never the 12 raw `EGN_AAMode` rows | `SetAAMode` (`:434`) | the class keeps 12 rows for ordinal compatibility and collapses the 6 DLSS rows to 1; re-deriving that here is the drift `:492-506` exists to prevent |
| `RayReconstruction` | 0/1, gated on `IsRayReconstructionAvailable()` | `SetRayReconstruction` (`:449`) | |
| `FrameGeneration` | **`GetSupportedFrameGenModes()`** (`:604`), gated on `IsFrameGenAvailable()` (`:576`) | `SetFrameGenMode` (`:615`) | never offers a mode the hardware refuses |
| `HDROutput` | 0/1, gated on `IsHDRDisplayCapable()` (`:789`) | `SetHDROutput(b, GetPeakNits())` (`:812`) | see §4.3 for the gate choice |

| Scalar | Range | Written through |
|---|---|---|
| `HDRPaperWhiteNits` | `GetMinPaperWhiteNits()`..`GetMaxPaperWhiteNits()` (100..400, `:1032-1034`) | `SetPaperWhiteNits` (`:825`) |
| `HDRPeakNits` | `GetMinPeakNits()`..`GetMaxPeakNits()` (1000..2000, `:1028-1030`) | `SetPeakNits` (`:818`) |
| `HDRUILevel` | 1.0..4.0, from the class's own `UPROPERTY` bounds (`:1142`) | `SetHDRUILevel` (`:961`) |

The bounds are the **settings class's own**, not numbers invented here. Peak
nits are 1000..2000 because those are the only PQ output nit values
`r.HDR.Display.OutputDevice` can encode (`GNGameUserSettings.h:1543-1570`).

All three scalars grey out on an SDR path, because on SDR they are stored but
not emitted and a live slider would move a number the frame does not read —
the failure `GNNitCalibration.h:22-26` calls "the player's slider is
decorative".

### 4.2 `HardwareRayTracing` is a composite, and is named as one

`r.RayTracing` is **`ECVF_ReadOnly`** (`GNGameUserSettings.cpp:1329-1333`) and
the device profile pins it **on** (`GNGameUserSettings.cpp:160-161`). No menu on
any hardware can switch the renderer-level flag. What the settings class *does*
own is three writable switches — `r.Lumen.HardwareRayTracing` (`:1216`),
`r.Lumen.Reflections.HardwareRayTracing` (`:1259`), `r.RayTracing.Shadows`
(`:1289`) — and those are what actually decide whether any RT pass is scheduled
(`:1344-1346`).

So the row means *"the three features this class can change, on"*, its enum
`UMETA` says `Hardware Ray Tracing (composite)`, and its doc block says the
rest. It is **not** a global RT switch, and it does not pretend to be.

### 4.3 Path Tracing

Bound as the **third option of the GI row**, greyed when
`IsPathTracingAvailable()` is false — which is the case on the shipped config,
because `r.PathTracing` is read-only and only a boot-time ini can ever turn it
on (`GNGameUserSettings.h:524-545`, `.cpp:65`). Applying it anyway is
*permitted* (the class applies it and records the refusal through
`GetUnappliedCVarNames()`, `.cpp:1221-1232`), so the menu greys the option
rather than offering a switch that appears to work. **There is no separate
Path Tracing row, and no setter, because the class does not have one.**

### 4.4 NOT BOUND — named precisely

| Not bound | Why, exactly | What it would take |
|---|---|---|
| **Nanite** | `UGNGameUserSettings` has **no** member, getter or setter for it, and `r.Nanite.ProjectEnabled` is `ECVF_ReadOnly` and is deliberately not written (`GNGameUserSettings.cpp:1327-1333`). A menu row here would be permanently dead. | A member + writer in the settings class, or a `GetNaniteAvailable()` probe, in that class. |
| **Global RT on/off** | §4.2 — the cvar is read-only. The composite is what exists. | Nothing; a global switch is not expressible. |
| **Discrete Lumen *quality*** (Low/Med/High, `r.Lumen.*.Quality`) | The class exposes `EGN_GIMode`, which is Lumen **software vs hardware**, and no quality level. Inventing a `r.Lumen.*.Quality` write here would be a second writer of a cvar the class does not own. | A `EGN_LumenQuality` row in the settings class, with its own read-back. |
| **Master loudness** | ⛔ **Blocked by an access specifier, not by a design gap.** `UGNGameUserSettings` opens `public:` at `:406` and closes it at `:1057`; there is no third specifier before the class ends at `:1578`. `SetMasterLoudnessDb` (`:1260`), `GetMasterLoudnessDb` (`:1263`), `GetMasterLoudnessGain` (`:1269`) and `ApplyMasterLoudness` (`:1276`) are all **inside** that protected block. | **Move one word**: add `public:` before `:1256` in `GNGameUserSettings.h`. Nothing in this file has to change afterwards — the row is `GetMasterLoudnessDb` / `SetMasterLoudnessDb` and the range `-60..+12 dB` from its own `UPROPERTY` bounds (`:1183`). |
| **Audio quality tier** (`EGN_AudioQuality`) | Same access block: `SetAudioQuality` (`:1318`), `GetAudioQuality` (`:1321`), `GetAppliedAudioQuality` (`:1334`), `ApplyAudioQuality` (`:1347`), `IsAudioQualitySelectable` (`:1365`), `IsLossyAudioTierImported` (`:1403`), `ResolveAudioTierWave` (`:1437`), `ApplyAudioQualityToComponent` (`:1495`). The **enum** is public, the **API** is not. | The same one-word move. Then the row is `IsAudioQualitySelectable`-gated, because the class already knows the lossy asset set is not imported and refuses to offer a tier that resolves to nothing. |

Both audio gaps are the *same* one-word edit to one file this lane does not
own. That is the single highest-value follow-up, and it is stated here rather
than worked around with a fake row.

### 4.5 The one apply path

Every write goes through `ApplyAndSaveSettings()`, which calls
**`UGameUserSettings::ApplySettings(false)`** — not `ApplyGraphicsSettings()`.
The distinction is the reason there is exactly *one* apply call in the file:
`ApplySettings` reaches `ApplyNonResolutionSettings`, which is the settings
class's own override (`GNGameUserSettings.cpp:1810-1844`) and therefore carries
graphics **+** frame generation **+** audio loudness **+** audio tier **+** HDR
in one pass before saving. A menu that called the narrower function would set a
frame-generation mode and not apply frame generation.

`false` for `bCheckForCommandLineOverrides` on purpose: a menu choice is the
player's most recent statement of intent and must not lose to a `-dpcvars=`
line they typed once.

Every write then reads the class's own verification back
(`DidLastApplyTakeEffect()`, `GNGameUserSettings.h:681`) and reports a refusal
through `GetUnappliedCVarNames()` (`:686`) when the write lost to a device
profile — because the engine logs that refusal at `VERBOSE` only, i.e. not at
all in a normal log (`:674-681`).

---

## 5. The UMG seam — intentional, not an omission

**No widget is authored here, and that is a decision, not a gap.**

A C++ `UUserWidget` subclass with no authored `WidgetTree` is an empty box. The
brief is explicit that a half-authored widget is worse than none, and the
project already has the right pattern: `GNNitCalibration.h:551-556` states that
the visual tree is authored as a Widget Blueprint by another lane and this file
is the C++ base it parents, and that "nothing here builds a widget tree, so
nothing here can silently fight the `.uasset`."

So the seam is three things and nothing more:

1. **Four `BlueprintImplementableEvent`s, one per screen** plus
   `OnScreenPresented` and `OnActionRefused`. An unimplemented event is a no-op,
   which is why a menu with no UMG yet is *invisible but correct* rather than
   broken.
2. **`PresentScreen(UUserWidget*, int32 ZOrder)`** — the mechanism a later lane
   calls to hand the class a widget. Deliberately a `UFUNCTION` and not a
   `BlueprintImplementableEvent`, because a BI cannot take an argument the
   object must **own**: the widget is a `UPROPERTY(Transient) TObjectPtr` so GC
   keeps it alive and `CloseMenu` can remove it.
3. **`OpenNitsCalibration()` / `CloseNitsCalibration()`**, which are the seam
   *already exercised*: they create the project's existing
   `UGNNitCalibrationWidget` and call its real `BeginCalibration()` /
   `CancelCalibration()`. That is the integration working end to end in C++,
   with the visual tree still a later lane's.

`CloseNitsCalibration` calls **`CancelCalibration`, never a bare remove** — an
HDR swapchain change can black-flash and the settings class holds the snapshot
that has to be put back (`GNNitCalibration.h:549`, `:576-578`).

### No player-facing copy in C++

Every `FText` this class fills in a row or an event is left **EMPTY**, on the
rule `UGNNitCalibration::OnStepChanged` already follows at
`GNNitCalibration.h:652-655` — "Instruction is passed EMPTY and that is
deliberate, not a stub", because every menu string in this project is still
`[DRAFT]` and the UI lane owns it (`UI_SPEC.md §2`).

Instead of prose, rows carry an **`EGNSettingBlocker`** value, which is a
*fact* the UI maps to its own localized sentence. `SelectedIndex == INDEX_NONE`
is a real case rather than a bug — a config written by a build with a longer
option list lands there — and rendering "no option selected" is the honest
answer.

---

## 6. Engine symbols verified, with `file:line`

Every symbol below was located by searching the **installed**
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source` before being written. Nothing is
assumed to exist in 5.8.3.

### 6.1 Things that are **NOT** what 5.8 users expect

| Symbol | Reality |
|---|---|
| `EFullscreenMode` | **Does not exist.** 5.8 uses `EWindowMode::Type`, declared in **`GenericPlatform/GenericWindow.h:14-27`** (values `Fullscreen`/`WindowedFullscreen`/`Windowed`, plus `NumWindowModes == 3` at `:26`). `GameUserSettings.h:17` also declares it, but **inside `#if !CPP`** (`:13`–`:30`) — that copy is for UHT only. The C++ compiler sees the `GenericWindow.h` one, pulled in at `GameUserSettings.h:9`. Coding against the `GameUserSettings.h` copy would work by accident; coding against `EFullscreenMode` would not compile. |
| `UGameUserSettings::GetSupportedFullscreenResolutions` | **Does not exist.** It is `UKismetSystemLibrary::GetSupportedFullscreenResolutions` at **`Kismet/KismetSystemLibrary.h:1786`**. |
| `AddWeakLambda` on a multicast delegate | **Does not exist** in 5.8 Core. `AddLambda` is at `DelegateSignatureImpl.inl:823`; that is what is used. |
| `UGameInstance::BroadcastOnStart` | **protected** (`GameInstance.h:653`, specifier at `:651`). Not called. |

### 6.2 Subsystems and lifetime

| Symbol | `file:line` |
|---|---|
| `class UGameInstanceSubsystem` | `Subsystems/GameInstanceSubsystem.h:16` |
| `UGameInstanceSubsystem::GetGameInstance()` (public, `ENGINE_API`) | `Subsystems/GameInstanceSubsystem.h:25` |
| `USubsystem::ShouldCreateSubsystem` (public) | `Subsystems/Subsystem.h:56` |
| `USubsystem::Initialize` (public) | `Subsystems/Subsystem.h:59` |
| `USubsystem::Deinitialize` (public) | `Subsystems/Subsystem.h:62` |
| `UGameInstance::GetSubsystem<T>()` (public) | `Engine/GameInstance.h:440` |
| `UGameInstance::GetWorld()` (public) | `Engine/GameInstance.h:211` |
| `UGameInstance::GetFirstLocalPlayerController()` (public) | `Engine/GameInstance.h:371` |

### 6.3 World, pause, input mode — **access specifier checked on every one**

| Symbol | `file:line` | Access |
|---|---|---|
| `UEngine::GetWorldFromContextObject` | `Engine/Engine.h:2994` | public |
| `enum class EGetWorldErrorMode` / `ReturnNull` | `Engine/Engine.h:62` / `:65` | — |
| `class FWorldDelegates` | `Engine/World.h:4485` | `public:` at `:4487` |
| `FWorldDelegates::FWorldInitializationEvent` = `(UWorld*, const UWorld::InitializationValues)` | `Engine/World.h:4488` | public |
| `FWorldDelegates::OnPostWorldInitialization` | `Engine/World.h:4539` | public static |
| `UWorld::InitializationValues` = `FWorldInitializationValues` | `Engine/World.h:3341` | public (`public:` at `:3334`) |
| `UWorld::GetGameInstance()` | `Engine/World.h:4386` | public |
| `UWorld::GetAuthGameMode()` | `Engine/World.h:3887` | public |
| `UWorld::IsPaused()` | `Engine/World.h:3721` | public (`public:` at `:3700`) |
| `APlayerController::SetPause` | `GameFramework/PlayerController.h:658` | **public** (spec at `:615`) |
| `APlayerController::IsPaused` | `GameFramework/PlayerController.h:2140` | **public** (spec at `:2013`) |
| `APlayerController::SetInputMode` | `GameFramework/PlayerController.h:1649` | **public** (spec at `:1299`) |
| `APlayerController::bShowMouseCursor` / `bEnableClickEvents` / `bEnableMouseOverEvents` | `GameFramework/PlayerController.h:527` / `:531` / `:539` | **public** (spec at `:415`) |
| `FInputModeGameOnly` | `GameFramework/PlayerController.h:212` | — |
| `FInputModeGameAndUI` / `SetWidgetToFocus` / `SetHideCursorDuringCapture` | `GameFramework/PlayerController.h:181` / `:188` / `:194` | — |
| `UGameplayStatics::OpenLevel` | `Kismet/GameplayStatics.h:340` | public |
| `FPlatformMisc::RequestExit` | `Windows/WindowsPlatformMisc.h:167` (typedef at `:414`, reached via `HAL/PlatformMisc.h:8`) | public |
| `IsRunningDedicatedServer` | `Misc/CoreMisc.h:152` | public |

### 6.4 Widgets

| Symbol | `file:line` | Access |
|---|---|---|
| `UUserWidget::AddToViewport(int32 ZOrder = 0)` | `Blueprint/UserWidget.h:342` | **public** (spec at `:320`) |
| `CreateWidget<WidgetT>(OwnerType&, TSubclassOf<UUserWidget>, FName)` | `Blueprint/UserWidget.h:1818-1837`; the `static_assert` at `:1823-1827` admits a **`UWorld`** owner | free template |
| `UUserWidget::CreateWidgetInstance(UWorld&, ...)` | `Blueprint/UserWidget.h:1474` | static |
| `UWidget::TakeWidget()` | `Components/Widget.h:823` | **public** (spec at `:815`) |
| `UWidget::RemoveFromParent()` | `Components/Widget.h:776` | **public** (spec at `:595`) |
| `UWidget::IsInViewport()` | `Components/Widget.h:549` | **public** (spec at `:498`) |
| `TSubclassOf<Derived>` → `TSubclassOf<Base>` conversion | `Templates/SubclassOf.h:56-60` (gated on `is_convertible_v<Derived*, Base*>`) | public |

`UUserWidget::RemoveFromViewport` is `UE_DEPRECATED(5.1, ...)`
(`UserWidget.h:356-358`) and **is not used**; `RemoveFromParent` is.

### 6.5 Ticker and delegates

| Symbol | `file:line` |
|---|---|
| `DECLARE_DELEGATE_RetVal_OneParam(bool, FTickerDelegate, float)` | `Containers/Ticker.h:21` |
| `FTSTicker::FDelegateHandle = TWeakPtr<FElement>` (public) | `Containers/Ticker.h:32` |
| `FTSTicker::GetCoreTicker()` | `Containers/Ticker.h:35` |
| `FTSTicker::AddTicker(const FTickerDelegate&, float)` | `Containers/Ticker.h:45` |
| `FTSTicker::RemoveTicker(FDelegateHandle)` (static) | `Containers/Ticker.h:66` |
| `FDelegateHandle::Reset` / `::Remove` | `Delegates/DelegateSignatureImpl.inl:1062` |
| `AddLambda` | `Delegates/DelegateSignatureImpl.inl:823` |
| `MAX_int32` | `Math/NumericLimits.h:25` |

### 6.6 `UGameUserSettings` — the parent API used

| Symbol | `file:line` |
|---|---|
| `GetScreenResolution` / `SetScreenResolution` | `GameUserSettings.h:59` / `:71` |
| `GetDesktopResolution` | `GameUserSettings.h:67` |
| `GetFullscreenMode` / `GetLastConfirmedFullscreenMode` / `SetFullscreenMode` | `:75` / `:79` / `:83` |
| `SetVSyncEnabled` / `IsVSyncEnabled` | `:115` / `:119` |
| `SetFrameRateLimit` / `GetFrameRateLimit` | `:167` / `:171` |
| `GetResolutionScaleInformationEx` / `SetResolutionScaleValueEx` | `:184` / `:192` |
| `ApplySettings(bool)` | `:49` |
| `GetGameUserSettings()` (static) | `:375` |

### 6.7 The project's own reads, all verified

| Symbol | `file:line` | Access |
|---|---|---|
| `LogGNLog` | `GNAudioDirector.h:126` (`DECLARE_LOG_CATEGORY_EXTERN`), defined `GNAudioDirector.cpp:26` | — |
| `UGNGameUserSettings::GetGNSettings()` (a `Cast`, **can be null**) | `GNGameUserSettings.cpp:676-679` | public, `GNGameUserSettings.h:407` |
| `UGNGameUserSettings::ApplyNonResolutionSettings` | `GNGameUserSettings.cpp:1810-1844` | protected, `GNGameUserSettings.h:1060` |
| `UGNGameUserSettings::GetMinPeakNits` … `GetMaxPaperWhiteNits` (static) | `GNGameUserSettings.h:1028, :1030, :1032, :1034` | **public** (above `:1057`) |
| `UGNNitCalibrationWidget::BeginCalibration` / `CancelCalibration` / `IsUsingHDRBranch` | `GNNitCalibration.h:565` / `:578` / `:675` | public |
| `AGrandpaNightGameMode::IsNightOver` | `GrandpaNightGameMode.h:331-333` | public |
| `IsRunningDedicatedServer` | `Misc/CoreMisc.h:152` | public |

### 6.8 The access specifier that bit this session, restated

`UGNGameUserSettings` has **two** specifiers: `public:` at
`GNGameUserSettings.h:406` and `protected:` at `:1057`. Verified by script over
the whole file — no third specifier before the class ends at `:1578`. Every
audio entry point is therefore inside the protected block, and is **not called
anywhere in this lane**. See §4.4.

---

## 7. `Build.cs` — verified, not assumed

**No `Build.cs` change is required.** Evidence:

* `GrandpaNight.Build.cs` (83 lines) names **no source file**. The only
  occurrences of `.cpp` / `.h` in it are inside explanatory comments at
  `:56, :59, :60, :62`.
* The module currently holds **21** `.cpp` files on disk (14 in
  `Source/GrandpaNight/`, 1 in `Character/`, 8 in `Tests/`) and **none** of them
  is listed anywhere in the build rules. UBT discovers module sources by
  directory walk, which is why a lane can add a `.cpp`/`.h` pair without
  touching the build file — and why the 8 test files compile under the same
  rules.
* Every module this file needs is already present:
  * `UGameInstanceSubsystem` → **Engine** (`GrandpaNight.Build.cs:16`)
  * `UUserWidget`, `AddToViewport`, `CreateWidget` → **UMG** (`:21`, public)
  * `GEngine`, `UGameplayStatics`, `UKismetSystemLibrary` → **Engine** (`:16`)
  * `EWindowMode` → **ApplicationCore**, which `GameUserSettings.h:9` includes
    directly, so no new dependency
  * `FTSTicker` → **Core** (`:14`)
  * `FPlatformMisc::RequestExit` → **Core** (`:14`)
  * `UGNGameUserSettings`, `UGNNitCalibrationWidget`, `AGrandpaNightGameMode`,
    `LogGNLog` → this module's own headers
* The `.uproject` lists the module at `LoadingPhase: Default`, so the
  subsystem's `Initialize` runs after the game instance exists. No phase change
  is needed, and none was made.

---

## 8. Named gaps — what a later lane must supply

| # | Gap | Precise shape |
|---|---|---|
| 1 | **No UMG.** | Call `PresentScreen(WBP_MainMenu)` from a Widget Blueprint, and implement the five `BlueprintImplementableEvent`s. No C++ change. |
| 2 | **No destination level.** | `SetDestinationLevelName(<name>)` from whatever owns level selection. Until then `ConfirmPlay` and `ConfirmAbandonNight` **refuse with a log line** and fire `OnActionRefused`. This is the one value a menu cannot invent: a menu that guesses launches the wrong level. Reading it from `UGameMapsSettings` would need an `EngineSettings` module dependency, which is a `Build.cs` change outside this lane. |
| 3 | **No calibration widget class.** | `SetCalibrationWidgetClass(WBP_NitCalibration)`. Until then `OpenNitsCalibration` refuses and says why. |
| 4 | **No audio rows.** | Move `public:` into `GNGameUserSettings.h` before `:1256`. One word. The rows are then `GetMasterLoudnessDb`/`SetMasterLoudnessDb` and the `EGN_AudioQuality` trio, and the class already knows whether the lossy set is imported. |
| 5 | **No Nanite row.** | `r.Nanite.ProjectEnabled` is `ECVF_ReadOnly` and the class deliberately does not write it (`GNGameUserSettings.cpp:1327-1333`). A Nanite row needs a settings-class decision, not a menu one. |
| 6 | **The menu is not opened at boot.** | Nothing calls `OpenMainMenu()` on startup. That is a `Config`/GameMode decision this lane does not own, and a lane that wired it wrongly would boot every session into a menu. |
| 7 | **No "restore defaults" row.** | `UGNGameUserSettings::SetToDefaults` is inside the protected block (`:1063`). Reachable today only through a `UGameUserSettings*` base pointer, which is legal C++ (access is checked on the static type; the virtual still dispatches to the override) but is too clever to leave in a shipped class. It wants the same one-word access move as §4.4. |
| 8 | **No input binding for ESC.** | `GNCharacter.h:91-121` has seven `UInputAction`s and `GNNitCalibration.h` says nothing about a menu action. `OpenPauseMenu` is the entry point; which key calls it is an input decision, and inventing an eighth mapping would collide with the same reasoning `GNCharacter.h:470-497` uses to refuse an `E` binding. |
| 9 | **`HDROutput` cannot see the project policy.** | Gated on `IsHDRDisplayCapable()` — the raw DXGI verdict — and deliberately **not** on `IsHDRActive()`, because gating the *enable* on the post-enable state makes HDR permanently unrequestable on a real panel in SDR (exactly what `GNNitCalibration.h:612-616` warns about). The cost: `r.AllowHDR` is a project policy with no static predicate on the settings class, so on an HDR panel the project has HDR switched off for, this row stays live and the apply reports the refusal. Fixing it needs a predicate on the settings class. |

---

## 9. ⛔ COMPILE-UNVERIFIED — what a build must confirm

**This lane could not build.** No UBT, no editor, no `Rebuild` script was run
(another lane holds the editor this wave, and `AGENTS.md §2.3` is explicit that
UBT refuses to run while `UnrealEditor.exe` holds the Live Coding mutex).

### 9.1 What was verified by hand, and how

| Check | Method | Result |
|---|---|---|
| Brace balance | regex count, both files | header `15/15`; `.cpp` `177/177` |
| Paren balance | regex count, both files | header `219/219`; `.cpp` `649/649` |
| Every declaration defined exactly once | name-set diff, header declarations vs `UGNMenuSystem::` definitions in the `.cpp` | 0 missing, 0 extra, 0 duplicates |
| No undeclared types | every `EGN*` / `FG*` / `UGN*` used in the `.cpp` is declared in `GNMenuSystem.h` or `GNGameUserSettings.h`; the header forward-declares `APlayerController`, `UWorld`, `UUserWidget`, `UGNNitCalibrationWidget`, `AGrandpaNightGameMode` | clean |
| No TODO / stub / `bNotImplemented` | regex over both files | 1 hit, a quoted citation at `GNMenuSystem.h:80` |
| No dead code | every private member is written and read; every file-static table and helper is called | clean |
| Every engine symbol exists, with its `file:line` | direct search of the installed `Engine/Source` | §6 |
| Access specifier on every engine member called | nearest-preceding-specifier script per symbol | §6.3, §6.4, §6.7 |
| `Build.cs` needs no change | read the file; counted 21 unlisted `.cpp` on disk | §7 |

### 9.2 What a build must actually confirm

These are the things static reading cannot settle, listed so the build is
checkable rather than hopeful:

1. **UHT accepts the header.** The riskiest items:
   * `UFUNCTION(BlueprintPure) static UGNMenuSystem* GetMenuSystem(const UObject*)`
     with `meta=(WorldContext=...)` — a static `BlueprintPure` with a
     WorldContext pin.
   * `TSubclassOf<UGNNitCalibrationWidget>` as a `UFUNCTION` parameter with the
     class only **forward-declared** in this header.
   * `UPROPERTY(Transient) TObjectPtr<...>` members with **no** in-class
     initialiser (deliberately, matching `GrandpaNightGameMode.h:823-836`).
   * `TArray<EGNSettingKind>` / `TArray<EGNScalarKind>` / `TArray<FString>` as
     `BlueprintPure` return types.
   * `TArray<int32> OptionValues` inside a `BlueprintType` `USTRUCT`.
2. **Every `UGNGameUserSettings` accessor is `public` where used.** Verified by
   reading line numbers against the `protected:` at `GNGameUserSettings.h:1057`,
   but a build is what proves the transitive result. The two settings methods
   used that are NOT the ones I want a reader to assume are the four
   `static` clamp bounds at `:1028-1034` — public, and used.
3. **The 14 `switch` cases over `EGNSettingKind` and the two over `EGNScalarKind`
   are exhaustive.** MSVC's `/W4` and UE's `-Wswitch` will complain if one
   enum value is missing; the check is that the build is clean.
4. **`FTickerDelegate::CreateUObject(this, &UGNMenuSystem::TickPendingState)`**
   binds — the delegate is `RetVal_OneParam(bool, float)` (`Ticker.h:21`) and
   the member is `bool(float)`.
5. **`FWorldDelegates::OnPostWorldInitialization.AddLambda(...)`** binds and
   `.Remove(handle)` compiles; `FDelegateHandle::Reset()` exists.
6. **`CreateWidget<UGNNitCalibrationWidget>(World, CalibrationWidgetClass)`**
   compiles — the `static_assert` at `UserWidget.h:1823-1827` admits a `UWorld`
   owner, and the `TSubclassOf` cross-class conversion at `SubclassOf.h:56-60`
   needs `UGNNitCalibrationWidget*` → `UUserWidget*` to be convertible, which it
   is.
7. **Link-level:** every symbol used is exported. This lane uses no new module,
   so there should be no `LNK2001` — the risk this project has already hit
   twice (`GrandpaNight.Build.cs:55-80` documents two of them for
   `AudioExtensions` and the Slate/RenderCore/RHI trio).
8. **Behaviour, once it builds**, and only then: that
   `FWorldDelegates::OnPostWorldInitialization` does not fire before
   `Initialize` has run in a PIE start, and that a boot-time
   `OpenMainMenu()` with no `PlayerController` ends up genuinely paused once
   one appears. **The retry path is unproven at runtime and must be observed in
   one PIE run before anyone claims it works.** The log lines to look for are
   `menu subsystem up`, `menu pause open pending-player-controller=1`, then
   `menu world paused=1`.

### 9.3 A note on the log contract, since it is the only thing this lane can be
### checked against at runtime

Three greppable shapes, all in `LogGNLog`:

* `[GNLog] menu subsystem up screen=Closed pending=0` — once, at `Initialize`.
* `[GNLog] menu state=<MainMenu|PauseMenu|Settings|Closed> paused=<0|1> origin=<s>` — once per transition.
* `[GNLog] menu REFUSED what=<token> reason=<token> screen=<s> action=<token>` — once per refusal, at `Warning`.
* `[GNLog] menu world paused=<0|1>` — once per real pause change.
* `[GNLog] menu setting row=<token> value=<n> applied=1` — once per successful write.

Every one of them is `lowercase-key=value` in the same style
`AGrandpaNightGameMode::LogTerminal` uses, so a PIE harness can count them the
way `_staging/build/verify_loop.py:1505-1506` counts that class's lines.
