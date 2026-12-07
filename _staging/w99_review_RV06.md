# RV06 — fresh-eyes review of the menu subsystem

**Lane:** RV06 (read-only). **Date:** 2026-12-06.
**Files read completely:** `Source/GrandpaNight/GNMenuSystem.cpp` (2931 lines),
`Source/GrandpaNight/GNMenuSystem.h` (1063 lines).
**Cross-checked (selected ranges):** `GNMenuWidget.cpp/.h`, `GNMenuPlayerController.cpp/.h`,
`Character/GNCharacter.cpp`, `GrandpaNightGameMode.cpp`, `GNGameUserSettings.h/.cpp`,
`Tests/GNMenuWidgetTests.cpp`, `Tests/GNMainMenuGateTests.cpp`, `Research/UI_SPEC.md`.
**Engine authority:** UE 5.9 Preview 2 at `E:\fortnite\UE_5.9` — `PlayerController.cpp`,
`GameModeBase.cpp`, `Ticker.h`, `Widget.cpp`, `RHIGlobals.h`, `RenderUtils.h/.cpp`,
`DataDrivenShaderPlatformInfo.h`.
**Not run (per lane contract):** no build, no editor, no automation suite, no commit, no source
edit. The only file created is this one.

**Result: no High-severity findings.** One Medium behavioural hazard around Esc, one Medium
latent pause-verification bug, and a tail of Low-severity latent paths, dead code and stale
documentation. Every citation below was re-read in this session; engine line numbers are from
the 5.9 tree actually installed here, not from the 5.8 docs the project carries.

| # | Sev | One-line |
|---|---|---|
| 01 | Medium | Esc on Main Menu / Settings closes the menu and starts or resumes the night, bypassing BackFromSettings |
| 02 | Medium | `SetPause` success is never post-verified; the world can stay running while the menu logs `paused=1` |
| 03 | Medium-Low | A failed pause blocks input-mode application, leaving a visible but unclickable menu; the timeout names the wrong cause |
| 04 | Medium-Low | `PresentMainMenu` opens the screen before checking for a PlayerController; its failure path leaves `screen=MainMenu` with no widget |
| 05 | Low | Game mode comment and dead guard claim `OpenMainMenu` gates on the world; it does not — `ShouldPresentMainMenu` is the gate |
| 06 | Low | `CloseMenu` is BlueprintCallable and can strand the player in a finished night with no reachable UI |
| 07 | Low | `PresentScreen` forces `Visible` even when the screen is `Closed` and never `ShowPage`s the current screen |
| 08 | Low | Calibration lifetime: `OpenNitsCalibration` does not enforce its paused-settings premise; `Deinitialize` drops the widget without `CancelCalibration` |
| 09 | Low | `GNMenuActionName(None)` returns `"Unknown"`, so routine non-action refusals log `action=Unknown` |
| 10 | Low | Dead code and dead fields: `IsRayTracingUsableNow`, `bRegistered`, unreachable switch arm, four copies of the retry block, double calibration close |
| 11 | Low | The top-of-file "no audio access" claim is false and contradicts `GNGameUserSettings.h:1602` and the live volume rows |
| 12 | Low-Medium | "Closed is the only unpaused screen" is stale; the code deliberately has two unpaused screens |
| 13 | Low | Stale pointers: GetPauseBlocker, GNCharacter Esc/DisableInput, the `bNightOver` latch, in-file `:502`/`:752`, ordinal 7, and five 5.8-era engine line numbers |
| 14 | Low | `CommitRow`'s doc claims a bounds-check that lives in its only caller; the index write itself is unchecked |
| 15 | Low | Pending-state docs and diagnostics understate / overstate their cases (`IsAwaitingPlayerControl`, `bStatePending`, timeout reason, autoplay GAVE UP) |

---

## 01 — Medium — Esc closes the whole menu from any screen and starts/resumes the night, bypassing BackFromSettings

**Location (re-read):** `Source/GrandpaNight/GNMenuSystem.cpp:1523-1598` (input mode),
`:853-870` (`CloseMenu`), `:872-914` (`BackFromSettings`); `Source/GrandpaNight/Character/GNCharacter.cpp:817`
(`BindAction`), `:838-877` (`HandleMenuToggle`, close at `:861-866`, open at `:873`);
`Source/GrandpaNight/GNMenuPlayerController.cpp:11-19`; `GNMenuPlayerController.h:6-12`.

**Evidence.**
- Every screen except NightResult is put into `FInputModeGameAndUI` (`GNMenuSystem.cpp:1572-1597`).
  In 5.9 that mode ends with `GameViewportClient.SetIgnoreInput(false)`
  (`PlayerController.cpp:6410-6426`), and `UIOnly` — the mode that would block gameplay input —
  ends with `SetIgnoreInput(true)` (`:6384-6399`). So GameAndUI keeps game input live for all
  four non-result screens.
- The world being paused does not stop player input: `AGNMenuPlayerController` sets
  `bShouldPerformFullTickWhenPaused = true` (`GNMenuPlayerController.cpp:15`) precisely so Esc
  reaches `HandleMenuToggle` while paused (`GNMenuPlayerController.h:6-12`); the engine honours
  that flag in `APlayerController::TickActor` (`PlayerController.cpp:5498-5519`) and exposes it
  through `ShouldPerformFullTickWhenPaused()` (`:6621-6626`).
- `HandleMenuToggle` therefore runs with `IsMenuOpen()` true (`GNMenuSystem.h:732`:
  `ActiveScreen != Closed`) and calls `Menu->CloseMenu()` (`GNCharacter.cpp:861-866`).
- `CloseMenu` calls `SetScreen(Closed)` (`GNMenuSystem.cpp:867`), which requests pause `false`
  (`:1001-1002`) and applies `FInputModeGameOnly` (`:1527-1533`). The front end was presented
  over the running night (`GrandpaNightGameMode.cpp:760-897`), so this unpauses the night and
  resumes gameplay.

**Failure scenario.** A player on the Settings page presses Esc out of habit ("go back").
Instead of returning to the pause or main menu, the entire menu closes and the night starts —
the same outcome as pressing Play. From the Main Menu, Esc is likewise an undocumented Play
shortcut. This is the exact shape `BackFromSettings` was fixed for: its own comment
(`GNMenuSystem.cpp:895-906`) records the measured w72 defect where one click on Back logged
`menu world paused=0`, `screen=Closed`, and "STARTED THE NIGHT", and the fix routed the
main-menu origin through `OpenMainMenu()` (`:913`). The Esc path bypasses that function
entirely. `SettingsBackRowNavigatesInsteadOfCycling` (`Tests/GNMenuWidgetTests.cpp:780-901`)
covers the Back row and `TriggerAction(Back)`; no test drives `HandleMenuToggle` from Settings,
so this path is unasserted.

**Spec evidence.** `Research/UI_SPEC.md:308` states the main menu should use "Set Input Mode UI
Only + pause"; the code deliberately deviates to GameAndUI so Esc can toggle (documented at
`GNMenuSystem.cpp:1572-1576` and `GNMenuPlayerController.h:6-12`). The deviation is defensible,
but its consequence — Esc acting as "resume" on every screen — is neither documented nor tested.

**Confidence.** High on mechanism (engine + code + the existing measured receipt). Medium that
the current behaviour is unintended; if it is intended, it needs a comment and a test, and
`HandleMenuToggle` should route `Settings → BackFromSettings()` rather than `CloseMenu()`.

---

## 02 — Medium — `SetPause` success is not verified; the world can stay unpaused while the menu says it paused

**Location (re-read):** `Source/GrandpaNight/GNMenuSystem.cpp:1600-1642` (especially
`:1614-1632`, `:1640`), `:1680-1687`.

**Evidence.** After `PC->SetPause(bPauseRequested)` returns true, `TryApplyPendingState` logs
`menu world paused=%d` (`:1631`), applies the input mode, clears `bStatePending` (`:1640`) and
the caller disarms the retry ticker (`:1513-1519`). It never re-reads `PC->IsPaused()`. The
engine does not guarantee that a true return means the world is paused:

```cpp
// GameModeBase.cpp:219-235
if (AllowPausing(PC))
{
    Pausers.Add(CanUnpauseDelegate);
    AWorldSettings* WorldSettings = GetWorldSettings();
    if (WorldSettings->GetPauserPlayerState() == nullptr)
    {
        WorldSettings->SetPauserPlayerState(PC->PlayerState);   // no null guard
    }
    return true;                                                // true regardless
}
```

`APlayerController::IsPaused()` is `GetWorldSettings()->GetPauserPlayerState() != NULL`
(`PlayerController.cpp:1964-1967`). With a null `PlayerState`, the setter stores null, the
world is not paused, and the game mode still returns true (`APlayerController::SetPause`,
`:1936-1962`).

**Failure scenario.** A PlayerController that exists without a `PlayerState` (a PC built
outside the normal `PostInitializeComponents` flow, a spectator/edge spawn order, or a test
fixture) opens the menu. `SetPause` returns true, `IsPaused()` stays false, the subsystem logs
`menu world paused=1`, applies GameAndUI with gameplay input live, and disarms the only retry
loop. The menu is now over a running night — precisely the failure the pending loop exists to
prevent ("a menu the player is playing straight through", `:1620-1624`). On Settings, WASD and
the mouse remain live behind the page.

**Fix direction.** After the call, require `PC->IsPaused() == bPauseRequested`; if it does not
hold, keep `bStatePending` and log the observed state rather than the requested one.

**Confidence.** High on the engine contract (read in this tree). Medium on reachability: the
normal boot path creates `PlayerState` before `BeginPlay`, so this is latent rather than
routine.

---

## 03 — Medium-Low — A failed pause blocks input-mode application; the timeout names the wrong cause

**Location (re-read):** `GNMenuSystem.cpp:1600-1642` (early returns at `:1610-1611` and
`:1627-1628` both precede the `ApplyInputMode` block at `:1634-1638`), `:1668-1690`
(`:1684` timeout message).

**Evidence.** Input mode is applied only on the path that reaches `:1634`. When a PC exists but
`SetPause` refuses (no auth game mode yet, or `NM_Client` — both named in the code's own
comment at `:1621-1622`), the method returns at `:1628` with `bStatePending = true` and the
menu is left on `FInputModeGameOnly`: no cursor, no click events, gameplay input live. The
ticker retries every interval; after `PendingRetryTimeout` it emits
`menu REFUSED what=pending-state reason=no-local-player-controller-within-timeout` (`:1684`)
even though a controller exists and the actual failure was the pause call.

**Failure scenario.** A menu opens during a transient window in which the game mode is not yet
answerable. For the whole retry window the player sees a menu they cannot click; if the window
never closes, the timeout line sends the next reader looking for a missing controller that is
present.

**Fix direction.** Apply the input mode independently of pause success (the screen is open;
that is the fact the input mode derives from), and carry the last failure reason into the
timeout line.

**Confidence.** High (pure code path).

---

## 04 — Medium-Low — `PresentMainMenu` commits the screen before checking for a PlayerController

**Location (re-read):** `Source/GrandpaNight/GrandpaNightGameMode.cpp:818` (`OpenMainMenu()`),
`:829-838` (PC null check and early return); `GNMenuSystem.cpp:737-741`, `:968-1002`,
`:1600-1642`.

**Evidence.** `Menu->OpenMainMenu()` runs at `:818`; the PlayerController is resolved at `:829`
and a null one returns `nullptr` at `:838`. `OpenMainMenu` is unconditional: it sets
`SettingsOriginScreen` and calls `SetScreen(MainMenu)` (`GNMenuSystem.cpp:737-741`), which
requests pause `true` (`:1001-1002`) and arms the pending ticker when no PC exists
(`:1609-1611`). So the failure path returns "main menu NOT presented … no-local-player-controller"
while the subsystem remains on `MainMenu` with a pause intent pending and no widget.

**Failure scenario.** A boot order (or a headless fixture) in which the game mode's `BeginPlay`
runs before a local controller exists: the subsystem holds `MainMenu`, then a controller appears
later, the ticker pauses the world and applies GameAndUI with `PresentedWidget == nullptr` — a
paused world, a cursor, and no menu. Recoverable with Esc (`IsMenuOpen()` is true, so
`CloseMenu` runs and unpauses), but the log's stated reason contradicts the subsystem's state.

**Fix direction.** Resolve the PC before `OpenMainMenu()`, or call `CloseMenu()` on the failure
path so the screen and the widget agree.

**Confidence.** High on mechanism. Medium on reachability (normal PIE/standalone creates the
local player before game-mode `BeginPlay`).

---

## 05 — Low — The game mode comment and guard claim `OpenMainMenu` gates on the world; it does not

**Location (re-read):** `GrandpaNightGameMode.cpp:680-684` (comment), `:783`
(`ShouldPresentMainMenu` — the real gate), `:818-827` (`OpenMainMenu` then
`if (!Menu->IsMenuOpen())`); `GNMenuSystem.cpp:737-741`.

**Evidence.** The comment says `OpenMainMenu()` "reads the world to decide whether it is even
allowed to open (a night level is required, and a second night must not be interrupted)".
`OpenMainMenu` reads nothing: it has no `GetPauseBlocker` call and no level check. The actual
gate is `ShouldPresentMainMenu` at `:783`. Consequently the `if (!Menu->IsMenuOpen())` branch at
`:820-827` is unreachable, and its log line (`main menu NOT presented … reason=subsystem-refused
blocker=…`) is dead.

**Failure scenario.** A reader trusts the comment, adds a blocker check to `OpenMainMenu`, or
deletes `ShouldPresentMainMenu` believing it redundant. Either change alters boot behaviour.

**Fix direction.** Correct the comment to name `ShouldPresentMainMenu`, and delete the dead
guard or move the gate into `OpenMainMenu` (not both).

**Confidence.** High.

---

## 06 — Low — `CloseMenu` can strand the player in a finished night

**Location (re-read):** `GNMenuSystem.h:590-591` (`UFUNCTION(BlueprintCallable)`);
`GNMenuSystem.cpp:853-870`, `:797-851` (the soft-lock rationale), `:1424-1429` (pause refused
when the night is over).

**Evidence.** `CloseMenu` accepts any open screen, including `NightResult`. The result page's
C++ rows are Return to Menu and Quit only (`GNMenuWidget.cpp:2665-2671`), so the shipped path
does not call it; but the function is BlueprintCallable and the class's own comment
(`GNMenuSystem.cpp:811-821`) says the result screen exists because a finished night otherwise
leaves "no reachable row anywhere". Once closed: `OpenPauseMenu` refuses with
`NightAlreadyOver`, `AbandonNight` refuses on the same answer (`:1197-1202`), and Esc is dead
because the result screen is the one UIOnly screen (`:1549-1569`; engine UIOnly sets ignore
input, `PlayerController.cpp:6396`).

**Failure scenario.** Any Blueprint that calls `CloseMenu()` (or `TriggerAction(Resume)`) from
a "dismiss" handler on the result page drops the player into a finished night with no C++ UI.

**Fix direction.** Refuse in `CloseMenu` when `ActiveScreen == NightResult` (log
`night-result-owns-the-frame`), or route that action to `ConfirmReturnToMenu`.

**Confidence.** High on mechanism; Blueprint-only reachability.

---

## 07 — Low — `PresentScreen` forces `Visible` while `Closed` and never shows the active page

**Location (re-read):** `GNMenuSystem.cpp:1351-1391` (visibility at `:1370-1373`, no
`ShowPage` call), `:1525-1534`.

**Evidence.** `SetVisibility(ESlateVisibility::Visible)` is unconditional. `ApplyInputMode`
derives menu input from `IsMenuOpen() || CalibrationWidget != nullptr` (`:1525`), so with
`ActiveScreen == Closed` the widget is drawn but the input mode is GameOnly: no cursor, no
click events. `PresentScreen` also does not `ShowPage` the current screen; it relies on the
caller having done so (`GrandpaNightGameMode.cpp:849-852`) or on a later `SetScreen` change.

**Failure scenario.** A Blueprint (the function is BlueprintCallable,
`GNMenuSystem.h:716-717`) presents a widget while the screen is Closed, or re-presents it while
the active screen did not change: a menu becomes visible over a running world with a stale page
and no way to click it.

**Fix direction.** Derive visibility and page from `ActiveScreen` inside `PresentScreen`, the
way `SetScreen` does.

**Confidence.** High; Blueprint-only reachability.

---

## 08 — Low — Calibration lifetime has two unpaired paths

**Location (re-read):** `GNMenuSystem.cpp:1260-1316` (`OpenNitsCalibration`, premise at
`:1299-1301`), `:1318-1345` (`CloseNitsCalibration`, "Cancel, never just remove it" at
`:1325-1328`), `:667-685` (`Deinitialize` sets `CalibrationWidget = nullptr` at `:682`).

**Evidence (a).** `OpenNitsCalibration` never checks that the settings screen is up or the world
paused. Its comment asserts "the world is already paused under the settings screen". If a
Blueprint calls it from elsewhere, `bWantMenuInput` becomes true because
`CalibrationWidget != nullptr` (`:1525`) and the input mode switches to GameAndUI over a live
world; nothing has requested a pause.

**Evidence (b).** `Deinitialize` drops the pointer without `CancelCalibration()` or
`RemoveFromParent()`, which is exactly what `CloseNitsCalibration`'s own comment says must not
happen: "Closing the widget without cancelling would leave a calibration half-applied"
(`:1326-1328`). At game-instance shutdown the HDR/settings snapshot is therefore not restored.

**Fix direction.** Refuse `OpenNitsCalibration` unless `ActiveScreen == Settings`; call
`CloseNitsCalibration()` in `Deinitialize`.

**Confidence.** High; (a) is Blueprint-only.

---

## 09 — Low — `GNMenuActionName(None)` returns `"Unknown"`

**Location (re-read):** `GNMenuSystem.cpp:421-439` (`case None: break;` at `:433-434`,
`return TEXT("Unknown")` at `:438`); call sites that pass `None` deliberately: `:807`,
`:1625-1626`, `:1684`, `:2309`.

**Evidence.** The comment at `:436-437` says `"Unknown"` means "a value from a newer build", but
`None` is a known value of this build and is used for refusals that are not about a menu action
(`no-result`, `set-pause`, `pending-state`, `scalar`). Those lines print `action=Unknown`.

**Failure scenario.** A reader greps `action=Unknown` expecting forward-compatibility noise and
finds routine refusals; a log-based diagnostic that maps action names misclassifies them.

**Fix direction.** `case EGNMenuAction::None: return TEXT("None");`, keeping `"Unknown"` for
the default arm.

**Confidence.** High.

---

## 10 — Low — Dead code, dead fields, duplicated blocks, redundant calls

**Location (re-read).**
- `IsRayTracingUsableNow` defined at `GNMenuSystem.cpp:333-336`, **zero call sites** (only the
  definition and the comment at `:268` mention it). `:268` says it "exists for the SelectedIndex
  read-back", but the hardware-RT row computes `SelectedIndex` from the stored
  `GetGIMode/GetReflectionsMode/GetShadowsMode` at `:1948-1951`, and `:1962-1966` says the
  opposite: probe 3 "is deliberately not part of it … it is what SelectedIndex would need if the
  row reported runtime state rather than stored state". Two comments, one dead function, and
  they contradict each other.
- `FGNCVarReading::bRegistered` declared `:528`, set `:549`, **never read**;
  `LogRowCVarEffect` recomputes `(Var != nullptr)` at `:614` and `:622`.
- `OpenPauseMenu`'s `case EGNMenuBlocker::NoDestinationLevel` (`:770-774`) is unreachable:
  `GetPauseBlocker` (`:1403-1433`) never returns it. The comment says so, so this is defensive
  rather than wrong, but it is a switch arm that can never execute.
- The same "dirty input, try, arm/disarm" block is written four times: `:1302-1310`,
  `:1333-1342`, `:1378-1386`, `:1513-1520`.
- `ConfirmQuit` calls `CloseNitsCalibration()` at `:1237` and `CloseMenu()` at `:1240`, which
  calls it again at `:865` (harmless no-op).

**Failure scenario.** The dead probe reads as live design and its contradictory comment will
mislead the next graphics-lane change; the four retry copies can diverge under a future edit
(one arm fixed, three missed); the dead field suggests a registration fact the log does not
use.

**Fix direction.** Delete the probe and the field, or use them; extract
`ApplyPendingStateOrArm()`; drop the redundant close.

**Confidence.** High (grep-verified).

---

## 11 — Low — The top-of-file "no audio access" documentation is false

**Location (re-read):** `GNMenuSystem.h:86-100` and `GNMenuSystem.cpp:86-92`; contradicted by
`GNGameUserSettings.h:1602` (a second `public:`) with its own comment at `:1583-1586`, and by
`GNMenuSystem.cpp:1744-1756` (`MusicVolume` / `MasterVolume` rows), `:2591-2608` (their
describe path) and `:2692-2705` (their write path).

**Evidence.** The header says "everything from ApplyNonResolutionSettings … onward is
PROTECTED — including the ENTIRE audio surface … This class therefore CANNOT bind master
loudness or the audio quality tier". `GNGameUserSettings.h:1602` re-opens `public:`, and
`:1591-1596` enumerates the audio API that specifier exposes. The settings class's comment
`:1583-1586` explicitly points at `GNMenuSystem.h:86-100` as documenting a gap it says is
closed — the two files cite each other with opposite claims. The menu in fact ships both volume
sliders.

**Failure scenario.** A reader trusts the menu header, deletes the volume rows as impossible, or
"restores" the protected specifier; the next reviewer has to rediscover the whole access
history.

**Fix direction.** Rewrite both blocks to state the current contract and keep the old gap as
history; remove the cross-file citation from `GNGameUserSettings.h` or point it at the current
text.

**Confidence.** High.

---

## 12 — Low-Medium — "Closed is the only unpaused screen" is stale; the code deliberately has two

**Location (re-read):** `GNMenuSystem.h:116-118` ("Closed is the only state that leaves the game
unpaused"), `:1012-1015` ("The world is supposed to be frozen exactly when a screen is up"),
against `GNMenuSystem.cpp:984-1002` (the NightResult exemption and its rationale) and
`:1001-1002` (`RequestPause(NewScreen != Closed && NewScreen != NightResult)`).

**Evidence.** NightResult is deliberately unpaused so the death fade and dawn beat keep running
(`:984-999`). The header states an invariant the code intentionally violates in one case; the
`bPauseRequested` comment repeats it.

**Failure scenario.** A future implementer "restores" the stated invariant — pauses NightResult
— and freezes the presentation the screen exists to show, which is the failure the code comment
describes from the other side. A UI that derives "menu open ⇒ world frozen" will also
mis-handle the result screen.

**Fix direction.** State the two exceptions and why; make `bPauseRequested`'s comment name
NightResult explicitly.

**Confidence.** High.

---

## 13 — Low — Stale pointers, including five 5.8-era engine line numbers

All values below were re-read in this session; "was" is what the lane files claim.

| Where | Claims | Actual (measured) |
|---|---|---|
| `GNMenuSystem.h:136`, `:557`; `GNMenuSystem.cpp:820` | GetPauseBlocker comment at `:1384-1390` | function starts `:1403`; the quoted comment is `:1424-1429` |
| `GNMenuSystem.cpp:1026` | Esc → `GNCharacter.cpp:774` | MapKey `GNCharacter.cpp:306`, BindAction `:817`, OpenPauseMenu call `:873` |
| `GNMenuSystem.h:566` | `DisableInput (GNCharacter.cpp:2076-2079)` | `TriggerDeath` `:2181`, `DisableInput(PC)` `:2218` |
| `GNMenuSystem.cpp:1543-1545` | "`:2078` inside TriggerDeath (`:2041`)" | `:2218` inside `:2181` |
| `GNMenuSystem.cpp:835-836`; `GNMenuSystem.h:573` | ResolveWin/ResolveLose latch at `GrandpaNightGameMode.cpp:1792-1796` | `FinishNight` `:2836` sets `bNightOver` `:2838`; called from `:2157` / `:2183` |
| `GNMenuSystem.cpp:2847-2848` | FinishNight called at `:1781` / `:1807` | call sites `:2157` / `:2183` |
| `GNMenuSystem.h:907`, `:910` | member "(:752)", `PresentScreen at :502` | `PresentScreen` declared `:716-717`; `:752` is `IsNitsCalibrationOpen` |
| `GNMenuSystem.h:175` | ReturnToMenu "ordinal 7" | ordinal **8** (`None`=0, `Play`=1, `OpenSettings`=2, `Quit`=3, `Resume`=4, `AbandonNight`=5, `Back`=6, `NitsCalibration`=7) |
| `GNMenuSystem.cpp:295`, `:311` | `RHIGlobals.h:907` / `:908` | `:934` / `:935` (5.9) |
| `GNMenuSystem.cpp:277`, `:279` | `DataDrivenShaderPlatformInfo.h:431` / `:539` | `:446` / `:554`; header now lives under `Runtime/RHI/Public`, resolved only because `RHI` is a private dep (`GrandpaNight.Build.cs:141`) |
| `GNMenuSystem.cpp:300` (and `:1960`) | `RenderUtils.cpp:1028` | boot gate `GRayTracingMode = DesiredRayTracingMode;` at `:1217` |
| `GNMenuSystem.cpp:324` | `RenderUtils.h:612` | `IsRayTracingEnabled()` declared at `:681` |
| `GNMenuSystem.cpp:330` | `RenderUtils.cpp:1903-1913` | `IsRayTracingEnabled()` definition at `:2085` |
| `GNMenuPlayerController.h:8` | "performs a REAL pause (SetGamePaused)" | the code calls `PC->SetPause(...)` at `GNMenuSystem.cpp:1619`; `PlayerController.cpp:1936-1962` |

**Failure scenario.** This project's own repeated finding is that a wrong pointer reads as
evidence and survives review. Every one of these sits in the two files a menu implementer opens
first, and the engine block is 5.8 text in a 5.9 tree.

**Fix direction.** Re-point or replace with stable anchors; add the measured engine version to
the file header so the next pass knows which tree the numbers came from.

**Confidence.** High (every "actual" line read this session).

---

## 14 — Low — `CommitRow`'s doc claims a bounds-check that lives in its caller

**Location (re-read):** `GNMenuSystem.h:987-989` ("The one write path for a discrete row:
bounds-check, call the settings class's setter, apply, save, and report"), `GNMenuSystem.cpp:2335-2340`
(`Row.OptionValues[OptionIndex]` read with no check), caller `:2321`
(`Row.OptionValues.IsValidIndex(OptionIndex)` in `SelectSetting`).

**Evidence.** The check is in `SelectSetting`, not in `CommitRow`; `CommitRow`'s first statement
indexes the array. `CommitRow` has exactly one caller today (`:2332`), so there is no live bug.

**Failure scenario.** A second caller, or a refactor that reorders the checks, turns the comment
into a false assurance and the index into an out-of-range read that is silent in Shipping
(`checkSlow` compiled out).

**Fix direction.** Move the `IsValidIndex` check into `CommitRow`, or correct the doc to say the
caller owns it.

**Confidence.** High.

---

## 15 — Low — Pending-state docs and diagnostics understate / overstate their cases

**Location (re-read).**
- `GNMenuSystem.h:755-759`: `IsAwaitingPlayerControl()` documented as "no PlayerController to
  freeze it through yet", `bStatePending` (`:1017`) as "the pause did not take". In fact
  `bStatePending` is set both when there is no PC (`GNMenuSystem.cpp:1610-1611`) **and** when a
  PC exists and `SetPause` refused (`:1627-1628`). The Blueprint-visible predicate therefore
  reports "waiting for a controller" in a state where a controller exists.
- `GNMenuSystem.cpp:1684`: the timeout line always says
  `no-local-player-controller-within-timeout`, regardless of the recorded failure.
- `GNMenuSystem.cpp:2878-2900`: `gn.night.autoplay` calls `CloseMenu()`, then reads
  `World->IsPaused()` immediately. On the no-PC path `CloseMenu` only sets the intent and arms
  the retry (`:1606-1611`), so the world can still report paused while a retry is pending;
  autoplay then emits "GAVE UP … the world is still paused, so the night clock cannot advance"
  for a run that may still unpause on the next tick.

**Failure scenario.** A UI keyed on `IsAwaitingPlayerControl` shows the wrong explanation; an
unattended run is reported as blocked while the dismissal is still in flight; the timeout line
sends the next reader after the wrong cause.

**Fix direction.** Widen the two doc comments, carry the last failure reason into the timeout
message, and let autoplay make one or two attempts (or wait a tick) before declaring GAVE UP.

**Confidence.** High.

---

# Verified-correct (checked, no issue)

These were examined specifically because the lane asked about them; recording them is the other
half of the coverage claim.

1. **`BackFromSettings` routing** (`GNMenuSystem.cpp:872-914`) is correct: pause origin →
   `SetScreen(PauseMenu)`, main-menu origin → `OpenMainMenu()`, matching the measured w72/w73
   fix and its comment. Tests `SettingsBackRowNavigatesInsteadOfCycling`
   (`Tests/GNMenuWidgetTests.cpp:780-901`) assert both the row and the function.
2. **NightResult UIOnly is the right mode and the comment is measured-true.** UIOnly sets
   `SetIgnoreInput(true)` (`PlayerController.cpp:6384-6399`); GameAndUI would leave the pawn
   controllable (`:6410-6426`). The comment at `GNMenuSystem.cpp:1536-1548` is accurate.
3. **`ShowPage` before `PresentScreen`** in the game mode (`GrandpaNightGameMode.cpp:849-852`)
   is deliberate and correct; `SetScreen` also pages on every screen change
   (`GNMenuSystem.cpp:1043-1062`).
4. **No double-add on present:** `AddToPlayerScreen` registers the widget in the viewport
   subsystem, and `PresentScreen` checks `IsInViewport()` before adding
   (`GNMenuSystem.cpp:1360-1363`).
5. **`ApplySlateFocus`'s controller guard** is justified: `UWidget::SetUserFocus` raises an
   error without a local player (`Components/Widget.cpp:703-710`), and the guard is documented
   at `GNMenuSystem.cpp:3275-3307`.
6. **The pause call is only made when the state differs** (`:1614`), which avoids the engine
   trap that `SetPause(true)` returns false when already paused (`PlayerController.cpp:1944-1958`).
7. **Settings persistence is real:** `ApplyAndSaveSettings` reaches the settings class's
   `SaveConfig` paths (`GNGameUserSettings.cpp:2458`, `:2804`, `:2910`).
8. **The volume rows are live**, described and written (`GNMenuSystem.cpp:1744-1756`,
   `:2591-2608`, `:2692-2705`) — see finding 11 for the stale doc that says otherwise.
9. **The retry ticker is correct for a paused world:** `FTSTicker::GetCoreTicker()`
   (`Containers/Ticker.h:35`, `:45`, `:66`) rather than a world ticker, with a bounded timeout
   (`GNMenuSystem.cpp:1644-1690`).
10. **`AGNMenuPlayerController`'s flag is the actual engine gate** (`PlayerController.cpp:5498-5519`,
    `:6621-6626`); the class does exactly one thing and does it correctly.

---

# Coverage

- **Read in full:** `GNMenuSystem.cpp`, `GNMenuSystem.h`.
- **Read in selected ranges / grepped:** `GNMenuWidget.cpp/.h`, `GNMenuPlayerController.cpp/.h`,
  `Character/GNCharacter.cpp`, `GrandpaNightGameMode.cpp`, `GNGameUserSettings.h/.cpp`,
  `Tests/GNMenuWidgetTests.cpp`, `Tests/GNMainMenuGateTests.cpp`, `Tests/GNMenuWidgetRenderTests.cpp`.
- **Engine (UE 5.9, `E:\fortnite\UE_5.9`):** `PlayerController.cpp` (SetPause, IsPaused, input
  modes, pause tick), `GameModeBase.cpp` (SetPause/ClearPause), `Ticker.h`, `Widget.cpp`
  (SetUserFocus), `RHIGlobals.h`, `RenderUtils.h/.cpp`, `DataDrivenShaderPlatformInfo.h`.
- **Docs:** `AGENTS.md`, `docs/topic/*.md` (spot checks), `Research/UI_SPEC.md` §5.5/§5.6,
  `Research/beta0_receipt_2026-10-23.md`, `Research/beta1_receipt_2026-10-26.md` (Esc/Back
  history, grep only).
- **Not executed:** build, editor, automation suite, packaging — per the lane contract. Every
  behavioural claim above is a code-path or engine-contract claim, not a run result.

**Found 15 issue(s).** Report: `E:\GNight\_staging\w99_review_RV06.md`.
