# w22 engine verification — the engine behaviour two source lanes depend on

**Lane:** read-only engine verification (w22). **Date:** 2026-12-10.
**Engine tree:** `E:\fortnite\UE_5.9\Engine\Source\` (UE 5.9, CL 60738873 per
`Engine\Build\Build.version`; unchanged, same tree the project builds against).
**Method:** every citation below was read with the `Read`/`Grep` tools in this session, from the
local engine tree. No editor, no UBT, no build, no MCP, no web fetch. The only file written is
this receipt.

**What this answers.** Two parallel source lanes depend on engine behaviour they cannot see from
`Source/GrandpaNight` alone: (A) the audio-chain lane fixing D2–D7 in `GNAudioDirector` /
`GNSpatialDownmix`, and (B) the credits lane adding a cutscene skip and a credits presentation.
Where a claim is about project code, the project file:line is given and the engine fact that
bounds it is separated out. Where the engine tree cannot answer, the item is marked `UNVERIFIED`
rather than guessed.

**Verdict scale:** CONFIRMED (engine code says exactly this) · REFUTED (engine code says the
opposite) · PARTIAL (true with a stated caveat) · NO ENGINE CLAIM (project-side fact; nothing to
verify here) · UNVERIFIED (not answerable from the local tree, or not executed).

---

## 1. Verdict table

| # | Claim under test | Verdict | Engine file:line (decisive) |
|---|---|---|---|
| 1 | `UAudioComponent::AdjustVolume` is "not fade-aware" and cancels an in-flight fade-out | **CONFIRMED**, with two caveats (`!IsActive()` early-out; a fade-out request at or above the current target is ignored) | `Runtime\Engine\Private\Components\AudioComponent.cpp:1000-1001, 1006-1009, 1026-1027, 1040-1044, 1063, 1076`; reset on replay `:704-705` |
| 2 | The engine slaves a submix's channel count to the hardware device width; an effect cannot change it; `GNSpatialDownmix` can therefore never see `Submix < Device` | **CONFIRMED** | `Runtime\AudioMixer\Private\AudioMixerSubmix.cpp:473, 487, 1347-1350, 1589-1590, 1931, 1938, 1951-1967, 1981`; only real folds at `:1901` (AudioBus) and `:2165` (endpoint); `Runtime\Engine\Classes\Sound\SoundEffectSubmix.h:113-117` |
| 3 | `FadeOut` semantics when re-levelled or stopped mid-fade; what resets `bIsFadingOut` | **CONFIRMED** | `AudioComponent.cpp:992-996, 1026-1027, 1066-1074, 1086-1123`; `Runtime\Engine\Private\ActiveSound.cpp:1199-1201, 1234-1237`; `Runtime\Engine\Public\ActiveSound.h:446-456` |
| 4 | `ULevelSequencePlayer::Stop()`/`Pause()`: does `Stop` fire `OnFinished`? Is state restored? Safe abort recipe | **PARTIAL / CONFIRMED with correction**: `Stop` does **not** fire `OnFinished`; it restores only under `ForceRestoreState`; `Pause` is **not** a safe abort for this endpoint's `!IsPlaying()` poll | `Runtime\MovieScene\Private\MovieSceneSequencePlayer.cpp:438-446, 448-572, 493-496, 530-535, 574-593, 353-356, 1529-1541`; `Runtime\LevelSequence\Private\LevelSequencePlayer.cpp:175-178`; `Runtime\MovieScene\Public\MovieSceneSequencePlaybackSettings.h:117` |
| 5 | How a key reaches the GameMode/PlayerController during a sequence and with a UMG widget focused; what a skip key must do to be seen | **CONFIRMED**: the route exists and is gated by `UGameViewportClient::IgnoreInput`; UIOnly closes it; the GameMode never sees keys without `EnableInput` | `Runtime\Engine\Private\GameViewportClient.cpp:725, 767-770, 794-800`; `Runtime\Engine\Private\PlayerController.cpp:6396, 6422, 6461, 6475-6480, 6112-6115`; `Runtime\Engine\Classes\GameFramework\PlayerController.h:1659-1667`; `Runtime\Engine\Private\Actor.cpp:4930-4950` |
| 6 | `UUserWidget::AddToViewport` / `SetKeyboardFocus` / input routing: minimal credits-page recipe that can skip/dismiss and does not steal input after close | **CONFIRMED** recipe | `Runtime\UMG\Private\UserWidget.cpp:113, 1380-1392, 1394-1415, 2443-2446`; `Runtime\UMG\Private\Components\Widget.cpp:703-756`; `Runtime\UMG\Private\Slate\SObjectWidget.cpp:231-241`; `Runtime\Slate\Public\Framework\Application\SlateUser.h:136-143`; `Runtime\UMG\Private\Blueprint\GameViewportSubsystem.cpp:182-192` |
| 7 | Loading screen `CanDismissNow` vs `TickNightStartLoadingScreen`: can the GameMode poll soft-lock? | **CONFIRMED** no GameMode-side soft-lock; one narrow engine-side residual (a handle that never completes and is never cancelled) | `Source\GrandpaNight\GNLoadingScreen.cpp:1918-1958, 1674-1704, 1721-1731`; `Source\GrandpaNight\GrandpaNightGameMode.cpp:1004-1042`; `Runtime\Engine\Private\StreamableManager.cpp:1299-1339`; `Runtime\Engine\Classes\Engine\StreamableManager.h:203-206` |
| 8 | Additional `audio_chain_audit.md` D2–D7 claims needing engine confirmation | **D2 and D3 CONFIRMED**; D1 engine premise CONFIRMED; D4/D5/D6/D7 carry **no engine-behaviour claim** | `Runtime\AudioMixer\Private\AudioMixerBlueprintLibrary.cpp:125-147`; `Runtime\Engine\Classes\Components\AudioComponent.h:222-224, 284-285` |

---

## 2. Evidence per claim

### 2.1 Claim 1 — `AdjustVolume` and fade state

The audit's quote block is accurate. Both entry points differ only in the flag they pass:

`AudioComponent.cpp:998-1002`
```cpp
void UAudioComponent::AdjustVolume(float AdjustVolumeDuration, float AdjustVolumeLevel, const EAudioFaderCurve FadeCurve)
{
    const bool bIsFadeOut = false;
    AdjustVolumeInternal(AdjustVolumeDuration, AdjustVolumeLevel, bIsFadeOut, FadeCurve);
}
```
`FadeOut` at `:992-996` passes `true`.

`AudioComponent.cpp:1026-1027`
```cpp
const bool bWasFadingOut = bIsFadingOut;
bIsFadingOut = bInIsFadeOut || FMath::IsNearlyZero(AdjustVolumeLevel);
```

So a re-level with a **non-zero** level clears the game-thread fade flag and, on the audio
thread, `:1063`:
```cpp
ActiveSound.FadeOut = bInIsFadeOut || ToZeroVolume ? FActiveSound::EFadeOut::User : FActiveSound::EFadeOut::None;
```
and retargets the fader at `:1076`:
```cpp
Fader.StartFade(AdjustVolumeLevel, AdjustVolumeDuration, static_cast<Audio::EFaderCurve>(FadeCurve));
```

This is exactly the D1 mechanism: re-levelling an `Outgoing` voice that `RetireChannel` put on a
fade-out cancels the fade and leaves the bed playing.

**Two caveats the fix must respect**, both engine behaviour rather than project choice:

1. **Inactive component means no-op.** `AudioComponent.cpp:1006-1009`
   ```cpp
   if (!IsActive())
   {
       return;
   }
   ```
   `AdjustVolume` on a component that already stopped does nothing at all — no flag change, no
   fader command. So a "re-level every voice" loop cannot be relied on to clear `bIsFadingOut`
   after `Stop()`; the flag is only reset by `AdjustVolumeInternal` itself or by `PlayInternal`
   (`:704-705`, comment: *"Reset our fading out flag in case this is a reused audio component and
   we are replaying after previously fading out"*, `bIsFadingOut = false;`).
2. **A fade-out request at or above the current target is ignored** — `:1040-1044`:
   ```cpp
   // Ignore fade out request if requested volume is higher than current target.
   if (bInIsFadeOut && AdjustVolumeLevel >= InitialTargetVolume)
   {
       return;
   }
   ```
   (The command still ran on the game thread, so `bIsFadingOut` may be set while the fader did
   not move. Not a defect for D1, but it means `bIsFadingOut == true` is not proof a fade is
   actually running.)

### 2.2 Claim 2 — submix channel width is the device width, by construction

The chain, all in `Runtime\AudioMixer\Private\AudioMixerSubmix.cpp`:

- Init, `USoundSubmix` path — `:473`: `NumChannels = MixerDevice->GetNumDeviceChannels();`
  (and the endpoint-submix arm at `:487` does the same).
- Hot swap, every block — `:1346-1350`:
  ```cpp
  // Handle channel count change.
  if (NumChannels != MixerDevice->GetNumDeviceChannels())
  {
      // Device format may change channels if device is hot swapped
      NumChannels = MixerDevice->GetNumDeviceChannels();
  ```
- Input data handed to effects — `:1589-1590`:
  ```cpp
  InputData.NumChannels = NumChannels;
  InputData.NumDeviceChannels = MixerDevice->GetNumDeviceChannels();
  ```
  Both are the same value, so a kernel that compares them (as `GNSpatialDownmix` does) is
  comparing a value with itself.
- Output data — `:1938`: `OutputData.NumChannels = NumChannels;` and the buffer length is frozen
  by the assert at `:1931` (`"Processing effect chain audio must not alter the number of samples
  in a buffer"`) and by the copy-back at `:1981`
  (`FMemory::Memcpy(..., sizeof(float) * NumSamples);`).
- The **only** engine-sanctioned way an effect narrows what it sees is its own input override —
  `:1951-1961`, which reads `SubmixEffect->GetDesiredInputChannelCountOverride()` and downmixes
  into a scratch buffer for the effect's *input*. The output width stays `NumChannels`. The base
  returns `INDEX_NONE` (`SoundEffectSubmix.h:113-117`), and `FGNSpatialDownmixKernel` does not
  override it (`GNSpatialDownmix.h:514-519` lists only `Init`, `OnProcessAudio`,
  `OnPresetChanged`).
- Genuine width changes exist only outside the effect chain: an AudioBus send downmixes
  `NumChannels -> BusChannelCount` (`:1895-1902`, comment: *"Submix and Audio Bus do not
  necessarily have the same channel configuration, so we must downmix first"*), and a
  non-soundfield endpoint downmixes on its own path (`:2165`). Neither is the master submix
  effect path.

**Answer to "what could `GNSpatialDownmix` ever control":** not the device width, not the submix
width, not the output width. It can only transform **within** the fixed device-width buffer, in
place: gain, pan/ILD, delay/ITD, LFE extraction, channel zeroing — any N-to-N mapping. The current
code chooses not to: `GNSpatialDownmix.cpp:615`
```cpp
if (FGNDownmixMatrix::IsBypass(Mode, NumChannels, DeviceChannels))
```
with `DeviceChannels >= SubmixChannels` always true on a 2-channel endpoint, so `PassThrough`
runs every block (`:617`), and the file documents that at `:583-588`.

**Consequence for the D2 fix:** D2 is fixable entirely inside the kernel, without any engine or
config change — treat 2->2 as a supported mode (e.g. a binaural/pan treatment executed in place
at two channels) instead of treating "device at least as wide as the submix" as pass-through.
What the engine forbids is changing the buffer width; it does not forbid processing it.
`GetDesiredInputChannelCountOverride` is the wrong lever here: it narrows only the effect's input
and cannot make the effect narrower than the device on output.

### 2.3 Claim 3 — `FadeOut` mid-fade, and what resets the flag

- **A second `FadeOut` while one is in progress cannot lengthen it.** The active-duration clamp at
  `:1066-1074` takes `FMath::Min(OldActiveDuration, AdjustVolumeDuration)` when a fade is already
  active; only an indefinite (`< 0`) active duration is replaced outright.
- **Re-levelling mid-fade cancels it** (claim 1) — this is the D1 defect, and it is a consequence
  of `AdjustVolume`'s implementation, not of how the caller names the call.
- **`Stop()` mid-fade abandons the fade.** `AudioComponent.cpp:1086-1123`: early-out if inactive,
  then `SetActiveFlag(false)` (`:1110`, comment *"Set this to immediately be inactive"*) and
  `AudioDevice->StopActiveSound(AudioComponentID, EventLogID);` (`:1120`). Nothing in `Stop()`
  touches `bIsFadingOut` — it can stay `true` after a stop and is only cleared on the next
  `AdjustVolumeInternal` or `PlayInternal` (`:705`). `GetPlayState` consults it, so a stopped
  component can still report a fade-out state until replayed (`:1273-1299`, read at `:1285`).
- **An unmolested fade-out ends by itself on the audio thread.** `ActiveSound.cpp:1199-1201`
  stops parsing once the fader has finished:
  ```cpp
  // Recurse nodes, have SoundWave's create new wave instances and update bFinished unless we finished fading out.
  bFinished = true;
  if (FadeOut == EFadeOut::None || ComponentVolumeFader.IsActive())
  ```
  and `:1234-1237` retires it:
  ```cpp
  if (bFinished)
  {
      AudioDevice->AddSoundToStop(this);
  }
  ```
- **Two different flags, do not conflate them.** `AudioComponent::bIsFadingOut` is a
  game-thread `uint8:1` (`AudioComponent.h:284-285`, *"Whether or not fade out was triggered"*)
  used for play-state reporting; `FActiveSound::EFadeOut { None, User, Concurrency }`
  (`ActiveSound.h:446-456`) is the audio-thread state that actually gates parsing. A fix that
  only clears one is half a fix.

### 2.4 Claim 4 — `Stop()` / `Pause()` on a sequence player

**Where the functions live.** `Stop` and `StopAtCurrentTime` are `UMovieSceneSequencePlayer`
members, not `ULevelSequencePlayer` overrides — `MovieSceneSequencePlayer.cpp:438-446`:
```cpp
void UMovieSceneSequencePlayer::Stop()
{
    StopInternal(bReversePlayback ? GetLastValidTime() : FFrameTime(StartTime));
}

void UMovieSceneSequencePlayer::StopAtCurrentTime()
{
    StopInternal(PlayPosition.GetCurrentPosition());
}
```
`ULevelSequencePlayer` only overrides `OnStartedPlaying`/`OnStopped` for cinematic mode
(`LevelSequencePlayer.cpp:170-178`; `OnStopped` -> `EnableCinematicMode(false);`).

**`Stop` does NOT fire `OnFinished`.** `OnFinished` is broadcast only from
`FinishPlaybackInternal` (`:574-593`):
```cpp
if (OnFinished.IsBound())
{
    OnFinished.Broadcast();
}
```
`Stop()`/`StopAtCurrentTime()` go to `StopInternal`, whose completion lambda broadcasts
`OnStopped()` and `OnStop` instead (`:530-535`). Therefore: any completion logic wired to
`OnFinished` will never run on a skip/abort, by design. The project's endpoint already polls
`!Player->IsPlaying()` (`GNCutsceneEndpoint.cpp:642`) rather than relying on `OnFinished`.

**State restore only under `ForceRestoreState`.** `StopInternal:493-500`:
```cpp
if (PlaybackSettings.FinishCompletionStateOverride == EMovieSceneCompletionModeOverride::ForceRestoreState)
{
    RestorePreAnimatedState();
}
else if (PlaybackSettings.FinishCompletionStateOverride == EMovieSceneCompletionModeOverride::ForceKeepState)
{
    DiscardPreAnimatedState();
}
```
and the pre-animated state is only *captured* when the same setting was present at play time —
`PlayInternal:353-356`:
```cpp
if (PlaybackSettings.FinishCompletionStateOverride == EMovieSceneCompletionModeOverride::ForceRestoreState)
{
    RootTemplateInstance.EnableGlobalPreAnimatedStateCapture();
}
```
The project sets exactly that before creating the player: `GNCutsceneEndpoint.cpp:756-765`
(`Settings.FinishCompletionStateOverride = EMovieSceneCompletionModeOverride::ForceRestoreState;`
at `:765`). The setting's default is `None` (`MovieSceneSequencePlaybackSettings.h:117`), so a
sequence created without this setting would **not** restore on `Stop` — that is the trap for any
new caller.

**Safe abort recipe (game thread):**
1. `Player->Stop()` — or `StopAtCurrentTime()` if the current pose should be kept as the cursor
   position. `Stop()` resets the cursor to `StartTime` (`:440`, `:476`).
2. `StopInternal` flushes a final update (`:540-549`), restores cached playback settings
   (`:486-491`), restores pre-animated state under `ForceRestoreState`, and broadcasts
   `OnStopped`/`OnStop` (`:530-535`) — which is what turns cinematic mode off.
3. Destroy the engine-spawned `ALevelSequenceActor` yourself: `Stop` does not remove it. The
   project does this at `GNCutsceneEndpoint.cpp:953-981` (`Player->Stop();` at `:970`,
   `DestroySequenceActor();` at `:978`, with the comment at `:975-977` recording the leak this
   fixed).
4. Do **not** wait for `OnFinished`, and do **not** destroy the player without calling `Stop`
   first: `TearDown()` (`MovieSceneSequencePlayer.cpp:1529-1541`) tears down the instance and
   resets status but does not run the `StopInternal` restore path, so the ForceRestoreState
   restore and the `OnStopped` cinematic-mode disable are skipped.

**`Pause` is not a safe abort for this endpoint.** `Pause()` (`:371-428`) leaves the player paused,
does not call `RestorePreAnimatedState`, does not broadcast `OnStopped`, and does not
`EnableCinematicMode(false)`. Worse, the endpoint's completion poll
(`if (!Player->IsPlaying())`, `GNCutsceneEndpoint.cpp:642`) cannot distinguish "paused" from
"finished", so a `Pause()` would be read as a completed cutscene on the next tick. If a pause is
ever wanted, the poll needs `IsPaused()` as well (`IsPlaying`/`IsPaused` at
`MovieSceneSequencePlayer.cpp:764-772`), and state/cinematic-mode cleanup must be done explicitly.
Also note `bPauseAtEnd` (`MovieSceneSequencePlaybackSettings.h:119-121`, default false): when set,
`FinishPlaybackInternal` calls `Pause()` instead of `StopInternal` (`:576-579`) but still
broadcasts `OnFinished` — leaving cinematic mode on. The project does not set it; keep it that
way unless that behaviour is wanted.

### 2.5 Claim 5 — how a key reaches the PlayerController / GameMode

**The route, one key press:**

`SViewport::OnKeyDown` (`Runtime\Slate\Private\Widgets\SViewport.cpp:341-344`) forwards to
`FSceneViewport::OnKeyDown`, which calls the viewport client
(`Runtime\Engine\Private\Slate\SceneViewport.cpp:1285-1286`):
```cpp
if (!ClientPtr->InputKey(FInputKeyEventArgs(this, InKeyEvent.GetInputDeviceId(), Key, InKeyEvent.IsRepeat() ? IE_Repeat : IE_Pressed, 1.0f, false, InKeyEvent.GetEventTimestamp())))
```
`UGameViewportClient::InputKey` (`GameViewportClient.cpp:725`) then hits the gate at `:767-770`:
```cpp
if (IgnoreInput())
{
    return ViewportConsole ? ViewportConsole->InputKey(...) : false;
}
```
and, when open, dispatches to the controller at `:794-800`:
```cpp
ULocalPlayer* const TargetPlayer = GEngine->GetLocalPlayerFromInputDevice(this, EventArgs.InputDevice);
if (TargetPlayer && TargetPlayer->PlayerController)
{
    bResult = TargetPlayer->PlayerController->InputKey(EventArgs);
}
```

**What opens and closes the gate** (`PlayerController.cpp`):
- `FInputModeUIOnly::ApplyInputMode` — `:6396` `GameViewportClient.SetIgnoreInput(true);`
- `FInputModeGameAndUI::ApplyInputMode` — `:6422` `SetIgnoreInput(false);` (the mode's own doc:
  *"if the UI doesn't handle it player input / player controller gets a chance"*)
- `FInputModeGameOnly::ApplyInputMode` — `:6461` `SetIgnoreInput(false);`
- plus the opt-out hook `SetInputMode:6475-6480`, which calls `SetIgnoreInput(false)` when
  `ShouldViewportContinueRoutingInputInUIOnlyMode()` is true. The engine default is
  **false** (`PlayerController.h:1659-1667`, *"Default: false (matches stock UE behavior)"*), and
  the project does not override it — a `Grep` over `Source/` for
  `ShouldViewportContinueRoutingInputInUIOnlyMode|EnableInput\(` returned **no** project hits
  (the same query's positive controls, `SetInputMode`/`WasInputKeyJustPressed`, did match, so the
  zero is instrumented).

**Consequence 1:** under `FInputModeUIOnly` a key never reaches `APlayerController`, so
`WasInputKeyJustPressed` (`PlayerController.cpp:6112-6115` -> `PlayerInput->WasJustPressed`,
which reads `KeyStateMap` at `PlayerInput.cpp:2143-2162`) can never be true. A poll-based skip
is dead in that mode. It works only under GameOnly/GameAndUI.

**Consequence 2:** the **GameMode** never receives keys at all. An actor gets on the controller's
input stack only through `AActor::EnableInput` (`Actor.cpp:4930-4950`, `PushInputComponent` at
`:4950`); the project has no `EnableInput` call anywhere (same grep). A skip implemented as a
GameMode input binding would silently never fire; polling the PlayerController, as the endpoint
does (`GNCutsceneEndpoint.cpp:997-1004`), is the correct shape.

**The project's cutscene input mode is not UIOnly.** The endpoint's auto-cue refuses to start
until the menu is closed (`GNCutsceneEndpoint.cpp:588-591`, *"still the front end; try next
tick"*), and `UGNMenuSystem::ApplyInputMode` applies `FInputModeGameOnly()` when no menu is open
(`GNMenuSystem.cpp:1944-1950`). The receiver's "input lock" is
`PC->SetIgnoreMoveInput(bLocked); PC->SetIgnoreLookInput(bLocked);`
(`GNCutsceneReceiver.cpp:720-724`) — stacked `AController` counters that gate movement/look only,
not action bindings and not key polling. So during a cutscene: keys reach the PC, move/look are
suppressed, and `WasInputKeyJustPressed(EKeys::Enter)` is live.
The endpoint's skip path is therefore sound **for cutscenes**, with one condition: it must not
run while the result screen (the project's one `FInputModeUIOnly` page —
`GNMenuSystem.cpp:1967-1987`) is presented.

**For the credits lane:** if a skip/dismiss must work while a UIOnly page is up, it has to be
handled by the focused UMG widget's `NativeOnKeyDown` (claim 6), not polled from the controller.
If the credits page is shown under GameAndUI (the project's mode for paused menu pages,
`GNMenuSystem.cpp:1995-2012`), a controller poll works and the widget route also works.

### 2.6 Claim 6 — minimal credits-page recipe (add, focus, handle a key, release cleanly)

Engine facts the recipe rests on:

- `UUserWidget::bIsFocusable` defaults to **false** (`UserWidget.cpp:113`), and
  `NativeSupportsKeyboardFocus` returns it (`:2443-2446`). A widget that never sets it cannot
  take keyboard focus; `SetUserFocus` logs exactly that warning (`Widget.cpp:728`,
  *"does not support focus, you should set bIsFocusable to true."*).
- `AddToViewport`/`AddToPlayerScreen` (`UserWidget.cpp:1380-1392`, `:1394-1415`) both delegate to
  `UGameViewportSubsystem`, whose `AddToScreen` calls `Widget->TakeWidget()` at `:182` and then
  adds it (`AddViewportWidgetForPlayer` at `:186`; the playerless path adds `ZOrder + 10` at
  `:192`). Because `TakeWidget` happens inside `AddToScreen`, **focus set after adding is safe**.
  If focus is set before adding, call `TakeWidget()` explicitly (the project does this at
  `GNMenuSystem.cpp:1980`/`:2009`).
- `UWidget::SetUserFocus` (`Widget.cpp:703-756`) requires a valid cached Slate widget
  (`:713-714`) and a local PlayerController (`:705-711`); it applies focus immediately if it can
  (`:744`) or queues it on the local player's slate operations (`:750`).
- Key handling reaches the UObject through `SObjectWidget::OnKeyDown`
  (`SObjectWidget.cpp:231-241`), which calls `WidgetObject->NativeOnKeyDown(...)` and falls back
  to `SCompoundWidget::OnKeyDown` only when the reply is unhandled. Returning
  `FReply::Handled()` consumes the key.
- Focus is a **weak** path (`SlateUser.h:136-143`: `GetFocusPath()` materialises
  `WeakFocusPath.ToWidgetPathRef()`). When the focused widget is removed, the path is gone; after
  closing a page, re-seat focus explicitly (the project's re-apply path is
  `GNMenuSystem.cpp:2041-2044`, *"re-applying an input mode re-seats keyboard focus"*, with
  `SetWidgetToFocus` in the mode at `:1978-1981` / `:2005-2010`).
- Slate routes a key along the focus path, tunnel then bubble
  (`SlateApplication.cpp:5125` `TSharedRef<FWidgetPath> EventPathRef = SlateUser->GetFocusPath();`,
  `:5132` tunnel, `:5154` bubble). A focused row button's `NativeOnKeyDown` only intercepts while
  a rebind capture is armed (`GNMenuWidget.cpp:2276-2310`); otherwise the button's own activation
  handles Enter/Space. So a credits page must not rely on Enter if a row has focus, or must keep
  focus on itself.

**Minimal recipe:**

1. `UUserWidget* Page = CreateWidget<UYourCreditsWidget>(PC);`
2. `Page->bIsFocusable = true;` (or override `NativeSupportsKeyboardFocus`) **before** focus is
   set.
3. `Page->AddToPlayerScreen(ZOrder);` (or `AddToViewport`) — this performs `TakeWidget`.
4. `Page->SetUserFocus(PC);` (needs the local PC). Keep the PC's input mode coherent with the
   page: GameAndUI/GameOnly if the page should coexist with a controller poll; UIOnly if the page
   is modal.
5. Implement `NativeOnKeyDown`: handle the dismiss/skip key (e.g. `EKeys::Escape` /
   `EKeys::Enter`), then `return FReply::Handled();` — an unhandled reply falls through to Slate
   navigation and then nowhere in UIOnly.
6. On close: `Page->RemoveFromParent();` then re-apply the underlying screen's input mode and
   focus (project: `GNMenuSystem.cpp:2041-2044` + `ApplyInputMode`). Without this, a UIOnly page
   with no focused widget leaves the keyboard dead.
7. `AddToPlayerScreen` uses the `ZOrder` you pass; `AddToViewport` adds 10
   (`GameViewportSubsystem.cpp:186` vs `:192`). Pick explicitly rather than relying on the
   default if the page must sit above the menu.

`UNVERIFIED` in this area (implementation detail, not read): whether
`SObjectWidget::SupportsKeyboardFocus` re-queries `NativeSupportsKeyboardFocus` live after
`TakeWidget` or caches it at construction. The safe ordering above (set `bIsFocusable` before
`TakeWidget`/focus) avoids the question entirely.

### 2.7 Claim 7 — loading screen dismissal cannot strand the GameMode

`UGNLoadingScreen::CanDismissNow` has exactly two arms (`GNLoadingScreen.cpp:1947-1957`):
```cpp
const bool bCompleteAndHeld =
    (ProgressState == EGNLoadingProgressState::Complete)
    && (GetCompletionDwellRemaining() <= 0.0f);
const bool bRefusedAndHeld =
    (ProgressState == EGNLoadingProgressState::NoSource)
    && bLoadAttempted
    && (SecondsInState >= FMath::Max(0.0f, MinimumDwellSeconds));
return bCompleteAndHeld || bRefusedAndHeld;
```
and `Complete` cannot be forced without a live handle (`:1728-1731`):
```cpp
if (InState == EGNLoadingProgressState::Complete && !StreamableHandle.IsValid())
{
    return;
}
```
`PollProgress` enters `Complete` only from the engine's own completion report
(`:1693-1698`, `if (StreamableHandle->HasLoadCompleted())`), and converts a missing handle to
`NoSource` (`:1680-1684`). A failed load still completes: `FStreamableHandle::CompleteLoad`
sets `bLoadCompleted = true` even when `Error.IsSet()` (`StreamableManager.cpp:1301-1315`), and
`HasLoadCompleted` is just that flag (`StreamableManager.h:203-206`; its own comment notes it can
be true before the completion callback, which is why polling is the right instrument).

The GameMode's side is a per-tick poll with a single exit (`GrandpaNightGameMode.cpp:1034-1041`):
```cpp
if (NightStartLoadingScreen->CanDismissNow())
{
    NightStartLoadingScreen->RemoveFromParent();
    NightStartLoadingScreen = nullptr;
```
It is called every tick above the night-over early-out (`:1894`), so it cannot miss the frame a
condition becomes true. **No GameMode-side soft-lock.**

**One engine-side residual, stated narrowly:** if a handle is valid and still active but never
reaches `CompleteLoad` (never completes, never cancelled), `HasLoadCompleted()` stays false
forever, `ProgressState` stays `Streaming`, and neither arm fires — the screen stays up. That is
a genuine absence of a timeout arm in the class; whether such a state is reachable through this
project's `BeginLoadForArea` path is outside the engine question and `UNVERIFIED`.

### 2.8 Claim 8 — the audit's other D items

- **D2** — premise CONFIRMED (claim 2). The audit's engine citations are correct, and the
  conclusion "always bypassed" follows from the engine contract plus the kernel's refusal to
  override `GetDesiredInputChannelCountOverride`. One addition: since the buffer is processed in
  place at device width, the DSP *could* run a 2-channel treatment; the bypass is a project rule
  (`GNSpatialDownmix.cpp:615`), not an engine impossibility.
- **D3** — CONFIRMED. `UAudioMixerBlueprintLibrary::AddMasterSubmixEffect` is `void`
  (`AudioMixerBlueprintLibrary.cpp:125`) and its whole body is inside
  `if (Audio::FMixerDevice* MixerDevice = FAudioDeviceManager::GetAudioMixerDeviceFromWorldContext(WorldContextObject))`
  (`:133-146`). There is no `else`, no log and no return value on the no-device path — only a
  null-preset warning at `:127-131`. So a caller's unconditional `true`
  (`GNSpatialDownmix.cpp:886` in the audit's numbering) cannot be corrected by inspecting a
  return value; the device has to be resolved before the call (the same
  `GetAudioMixerDeviceFromWorldContext` lookup) if the project wants an honest "attached" line.
- **D1** — engine premise CONFIRMED (claim 1). The audit's line references hold at `:998`,
  `:1000`, `:1027`, `:1076`; the early-out at `:1006-1009` and the fade-out-ignore rule at
  `:1040-1044` are two caveats its fix should carry.
- **D4 (Endo bus has no shipping caller)** — no engine-behaviour claim. It is a project call-site
  census plus a Blueprint scan outside this lane.
- **D5 (a playing one-shot is not re-levelled)** — no engine claim. It follows from the
  director iterating only the bed channels; the relevant engine fact (one-shots are separate
  components, and `AdjustVolume` on an inactive component no-ops) is already in claim 1, and it
  does not change the finding.
- **D6 (WAV parser guards)** — no engine claim. The odd-chunk pad byte and the 16-byte `fmt `
  minimum are RIFF container rules, not Unreal behaviour; no engine source bears on them. Not
  web-checked here because the item is outside the engine question the lane was asked.
- **D7 (`SyncMixWorld` skipped)** — no engine-behaviour claim. It is a project ownership/lifetime
  argument (`ResolveWorld()` vs `SyncMixWorld()`), and no engine API semantics were asserted that
  need confirmation.
- Incidental engine fact used by the audio lane: `bIsUISound` is documented as *"Whether or not
  this sound plays when the game is paused in the UI"* (`AudioComponent.h:222-224`) — the audit's
  use of it for "music keeps playing while paused" is consistent with the property's own comment.

---

## 3. Residuals and UNVERIFIED register

| Item | Status | What would settle it |
|---|---|---|
| Resonance Audio HRTF/BINAURAL_HIGH *effective at runtime* | `UNVERIFIED` here (plugin source defaults and `Config/DefaultEngine.ini:24` say yes; nothing was executed). Already tracked as the audit's V2 | AudioMixer/Resonance dump in a packaged run, or Project Settings confirmation of `QualityMode != StereoPanning` |
| Whether a valid streamable handle can stall forever on this project's loading path | `UNVERIFIED` (engine permits the state; the project's reachability not shown) | Force a load that never completes (or cancel the AssetManager mid-load) and observe the screen |
| `SObjectWidget` focus-support caching vs `bIsFocusable` set after `TakeWidget` | `UNVERIFIED` (not read) | Read `SObjectWidget::SupportsKeyboardFocus`; or always set `bIsFocusable` before `TakeWidget` as the recipe does |
| D6 RIFF pad-byte / `fmt ` minimum | outside engine scope (`NO ENGINE CLAIM`), not web-checked | RIFF spec or a crafted odd-chunk WAV through `ParsePcmWav` |
| Any behaviour of the project as built | not run (read-only lane) | package/PIE lane |

## 4. One-line answers for the two lanes

**Audio-chain lane (A):**
1. `AdjustVolume` clears `bIsFadingOut` and retargets the fader for any non-zero level — do not
   use it to "refresh" an `Outgoing` voice; skip outgoing voices, or the fade-out is cancelled
   (D1 is real).
2. The submix buffer is device-width by construction; no effect can narrow its output, and the
   only input-narrowing lever is `GetDesiredInputChannelCountOverride`. `GNSpatialDownmix`'s
   bypass is therefore always taken as written; making it process is a kernel change (support
   N->N in place), not a config or engine change.
3. `AddMasterSubmixEffect` returns nothing and silently no-ops without a mixer device; the
   "attached" claim cannot be verified through its return value.
4. A fade-out request at or above the current target is ignored, and `AdjustVolume` on an
   inactive component does nothing — both matter when writing the re-level guard and its tests.

**Credits/skip lane (B):**
1. `Stop()` never fires `OnFinished`; do not wait for it. `Stop()` + destroy the spawned
   `ALevelSequenceActor` is the correct abort, and the project already does exactly that.
2. The project sets `FinishCompletionStateOverride = ForceRestoreState` before play, so `Stop()`
   restores pre-animated state. A new sequence path that omits that setting will not restore.
3. `Pause()` is not a substitute: no restore, no cinematic-mode disable, and the endpoint's
   `!IsPlaying()` poll would read it as completion.
4. A skip poll works during cutscenes because the menu is closed (GameOnly) and the lock is
   move/look only. Under `FInputModeUIOnly` (the result screen) no key reaches the
   PlayerController; a dismiss there must be handled by the focused widget's `NativeOnKeyDown`.
5. Credits page: set `bIsFocusable`, add to screen (this calls `TakeWidget`), `SetUserFocus`,
   return `FReply::Handled()` from `NativeOnKeyDown`, and re-apply the input mode / focus when the
   page closes — focus paths are weak and a UIOnly page with no focused widget is a dead
   keyboard.
