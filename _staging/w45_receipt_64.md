### 6.4 The packaged night: the click worked all along, and the front end never left the screen

⛔ **This section replaces an earlier verdict of "the packaged night is UNPROVEN because the release
is refused". That verdict was wrong about the conclusion and wrong about the mechanism.** The old
text is preserved as a retraction in 6.4.1, because the way it was reached is the reusable lesson.
The packaged build is **playable**: the click is delivered, `ConfirmPlay` runs, the world unpauses and
the input mode goes game-only. What was broken is that `CloseMenu()` changed a **fact** and no code
changed a **pixel** - the front end stayed drawn over the running night, so every screenshot said
"the menu is still up" while the game underneath was live.

**Proof 1 - the click path is alive, and the proof is binary.** Clicking `Выход` (Quit) after the same
wake-and-hover sequence closed the process inside the first 2 s sample:

```
## hover_after_wake Play=64,1 Settings=64,1 Exit=90,4 (64 slab / 90 hovered / 44 pressed)
## target_row=2 hover_value=904 hover_confirmed=True
## CLICK Play at client=(400,219) screen=(720,375) foreground=True
## APP_EXITED t=0s exit_code=0
## CLICK_ACCEPTED (the row handler ran and the process left)
```

(`_staging/w45_click_final.ps1 -Row 2`, 2026-10-24 14:16. The printer's literal text is "CLICK Play"
and the row it clicked was `Выход`; `-Row` selects the row and the hover value 90,4 was measured on
row 2 before the click.) A dead widget cannot exit a process, so the pointer, the hover, the press,
the release, `SButton::ExecuteOnClick` and `UGNMenuSystem::TriggerAction` all work in Shipping.

**Proof 2 - `Играть` starts the night.** After clicking PLAY, holding `W` for 3 s moved the player and
a mouse sweep turned the camera, while the menu's title glyphs never changed:

```
## hover Play=90,4
## CLICK Play at client=(400,150)
## before_W   title_text_px=2055
## after_W    title_text_px=2055 px_changed=102448 left_edge=7742 lower_right=8404
## after_mousemove px_changed=144245 title_text_px=2055
## GAME_RUNNING (input moved the view: Play closed the screen and unpaused the world)
```

(`_staging/w45_playprobe.ps1`, 2026-10-24 14:52.) `px_changed` samples every second pixel and every
second row, so 102 448 is about a fifth of the frame; `left_edge` (x 0..150, y 400..700) and
`lower_right` (x 500..800, y 600..780) are park boxes **outside** the menu panel, so the change is not
the widget repainting.

Eyes-gated on `_staging/w45_playprobe/mvA.png` and `_staging/w45_playprobe/mvC.png`: the menu panel is
identical in both, and the park behind it has moved from a tree trunk filling the lower centre to open
foliage and sky. **The camera turned, and a paused world cannot turn a camera.**

**The control that makes the negative mean something.** With the front end up and settled, 30 s of
consecutive captures changed **0 px** above a 2-level threshold in the panel, the left edge and the
lower right (means 0.006 / 0.045 / 0.042; `_staging/w45_final/c000.png` against `c030.png`, PIL
diff). So "nothing moves" is what this build measures like when it is paused, and `W` producing
102 448 px against that control is not noise.

⚠ One number in the probe output is not a control and must not be read as one: the run printed
`## paused_baseline px_changed_over_3s=23251`, which was taken 2 s after the wake click while the
menu's entrance animation (`Reveal`) was still running. It measures the entrance, not the pause. The
settled control is the 0 px measurement above.

**The defect: the widget was never taken off the screen.** `UGNMenuSystem::SetScreen` is the one place
a screen changes, and before this fix it wrote only state:

```
GNMenuSystem.cpp:906   RequestPause(NewScreen != EGNMenuScreen::Closed);
GNMenuSystem.h:624     bool IsMenuOpen() const { return ActiveScreen != EGNMenuScreen::Closed; }
```

So `ConfirmPlay` (the `bNightAlreadyStarted` branch) -> `CloseMenu()` -> `SetScreen(Closed)` unpaused
the world and re-seated the input - the `IsMenuOpen()` gate above is exactly why `ApplyInputMode`
(`GNMenuSystem.cpp:1395`, `const bool bWantMenuInput = IsMenuOpen() || ...`) could do that correctly -
and **nothing hid `PresentedWidget`**. The only `RemoveFromParent()` on it outside `PresentScreen` is
in `Deinitialize`:

```
GNMenuSystem.cpp:665   void UGNMenuSystem::Deinitialize()
GNMenuSystem.cpp:677       PresentedWidget->RemoveFromParent();
```

...and the widget does not hide itself. Its whole `NativeTick` is the entrance animation -
`Reveal += (1.0f - Reveal) * GNMenuButtonAnim::SmoothAlpha(InDeltaTime, RevealInRate);` at
`GNMenuWidget.cpp:2847`, then `ApplyReveal()` at `:2848`. `ShowPage` (`GNMenuWidget.cpp:2431`) was
only ever called by `PresentMainMenu` (`GrandpaNightGameMode.cpp:772`), so the page never followed the
screen either: a pause would have shown `Играть/Настройки/Выход` over a paused night.

**The fix.** `SetScreen` now makes the presented widget follow the screen it just set - `Visible` for
any open screen, `Collapsed` for `Closed` - and calls `ShowPage` with the page that matches the new
screen. `PresentScreen` forces `Visible`, so a widget collapsed by an earlier close can be presented
again:

```
GNMenuSystem.cpp:101    #include "GNMenuWidget.h"
GNMenuSystem.cpp:917    // THE WIDGET FOLLOWS THE SCREEN. Until this existed, nothing did.
GNMenuSystem.cpp:963      MenuWidget->ShowPage(Page);
GNMenuSystem.cpp:970    UE_LOG(..., TEXT("[GNLog] menu widget visible=%d screen=%s"), ...)
GNMenuSystem.cpp:1240   // A PRESENTED widget is visible by definition.
```

**Collapsed, not removed, and that half is load-bearing.** `GNCharacter` binds Escape to
`OpenPauseMenu()` (`Source/GrandpaNight/Character/GNCharacter.cpp:774`), so a pause has to be able to
bring the same widget back. Destroying it would trade a stale frame for a paused world with no menu
and no cursor - a soft-lock in place of a stale overlay. Deriving the page from the screen fixes the
other half: `Esc` now shows the pause page rather than the title page's verbs.

**Why this took four rounds to see, and it is two different errors.** Every earlier packaged
measurement was taken against a window that had stopped repainting (`cpu_s` frozen at 20,4,
`title_text_px=0` for 200 s, 34 hover positions producing one identical frame - §6.6). Once a click
woke it, the reading was *still* wrong, for a different reason: "the menu is up" was true and was read
as "the click was refused". The falsifiable question was never *is the menu up* - it was *is the world
moving*, and the answer is yes.

#### 6.4.1 RETRACTED: "the packaged night is UNPROVEN because the release is refused"

Preserved as a retraction rather than deleted, because each claim below was reached by a defensible
measurement of the wrong quantity. The full old subsection is in the git history of this file
(`994f58d`); what follows is every claim it made and what refutes it.

| Old claim | Status | What refutes it, measured 2026-10-24 |
|---|---|---|
| "The window cannot be activated by a click; the foreground was held by Chrome for the whole session" | **Refuted as a blocker** | Both 14:15 and 14:16 runs print `foreground=True` at the instant of the click, after `ForceForeground` (`keybd_event(VK_MENU)` + `AttachThreadInput` + `SetForegroundWindow` + `BringWindowToTop` + `SetFocus`). The 2026-10-23 session lacked that call, not the capability. |
| "The press is delivered and the release is refused at `SButton.cpp:431` because `IsHovered()` is false at release" | **Refuted** | The Quit row exits the process (`APP_EXITED t=0s exit_code=0`). A refused release cannot run `ConfirmQuit`. |
| "Six instruments were tried and all six fail to click" | **Void** | Every one of them was run against a frame the app had stopped updating, or against a row whose handler could not visibly change anything. The same instruments click successfully now. |
| "`Escape` changed 1 806 px, while Enter/Space/Down changed 120-182 px (the noise floor)" | **Void as a keyboard finding** | By then the world was already running in game-only input, so keys went to the character, not the menu. In the same run the camera moved 144 245 px on a mouse sweep. |
| "Two mechanisms fit: (A) a synthetic-input artefact, or (B) `ConfirmPlay` refuses" | **Both wrong** | The actual mechanism was a third one: the screen closed, the world unpaused, the input mode went game-only - and the widget stayed on screen. |
| "A started night would distinguish them (scene drift > 5000 px)" | **Survives, and is the instrument that ended it** | The threshold is right. `W` produced 102 448 px and the mouse 144 245 px, against a settled 0 px control. |

The transferable rule, and the reason this is kept: **a screenshot answers "what is drawn", never "what
state is running".** The state was verified in the log the whole time (`menu play RESUMED`, `menu
state=Closed paused=0`) and the pixels contradicted it, and the pixels were the thing that was right -
about the *pixels*, not about the state.
