# `Назад` in Settings does not go back — it starts the night

**Date:** 2026-11-01 · **Build:** `_ship\Beta1Dev` (Development, the logging archive) ·
**Instrument:** a packaged process driven by real mouse input · **Status:** defect found, **not fixed**

---

## 1. What I set out to check, and why

The render gate (`AGENTS.md` §4.1) asks three questions and the second one is the one this project
has already failed once: *"Can the player leave it?"* The settings page shipped as a single row with
no Back button, and **every assertion was green while that was true**, because an assertion is a
claim about a field and leaving is a claim about an input path.

What was already proven before this run:

- the page is a `UScrollBox` with `SetScrollBarVisibility(Visible)`;
- the scrollbar **renders** in a packaged window — 440 of 440 px above L>55 at x=1233, thumb
  `R120 G120 B124` against track `R62 G64 B70` (~4.9:1), correctly proportioned for ~18 of 24 rows
  (`Research\w68_english_menu_receipt_2026-11-01.md` §9.5);
- the Back row **exists** in the tree (`GNMenuWidget.cpp:2641`) and the suite pins its count.

What was not proven: that a real wheel scrolls the list and a real click on Back goes anywhere.

**It does go somewhere. It just is not the main menu.**

---

## 2. The evidence chain, measured

All log citations are from `_staging\w72_back_reach_run.log`, a copy preserved because the live log
rotates on every launch. In-log timestamps run about five hours behind wall clock, so the
`22.54`/`22.55` stamps are the ~`03.54`/`03.55` wall-clock run.

**Step 1 — the front end, and the click that opened Settings.**

```
1754: [GNLog] menu page=EGNMenuPage::MainMenu lang=1 title='<Cyrillic>' rows=3
```

The main menu at this client size (1920x1080) puts its three rows at y≈226 / 271 / 333. Clicking the
second band opens the page and the product says so:

```
1876: [GNLog] menu page=EGNMenuPage::Settings lang=1 title='<Cyrillic>' rows=24
1877: [GNLog] menu widget visible=1 screen=Settings
1878: [GNLog] menu state=Settings paused=1 origin=MainMenu
```

`origin=MainMenu` is the load-bearing field: the page knows it was opened **from the main menu**, and
that is the branch `BackFromSettings` keys on.

**Step 2 — the wheel scrolls the list.** `_staging\w72_b_settings_bottom.png` is the frame after 40
wheel notches. It shows the **bottom** of the list — `Громкость музыки`, `Общая громкость`,
`Калибровка нитс`, and finally **`Назад`** at y≈1008. So the ScrollBox does scroll under real input,
and Back is reachable on screen. **This half of the question is answered YES.**

**Step 3 — clicking `Назад`.** One left click at (300, 1008):

```
1879: [GNLog] menu world paused=0
1882: [GNLog] menu widget visible=0 screen=Closed
1883: [GNLog] menu state=Closed paused=0 origin=Closed
```

The menu did not go to `MainMenu`. It went to **`Closed`**, and unpaused the world.

**Step 4 — the night started.** Four milliseconds later:

```
1885: [GNLog] cutscene endpoint PLAN cutscene='CS_01_Gate' ...
1896: [GNLog] voice play id=grandpa_01 ... audio_s=0.8700
1906: [GNLog] music one-shot clip='CS_INTRO_Arrival' ... played=1
```

`_staging\w72_c_after_click.png` is the frame two seconds later: **gameplay**, an orange fence and
water under a night sky. Not a menu.

---

## 3. The mechanism, in the source

`UGNMenuSystem::BackFromSettings()` — `Source\GrandpaNight\GNMenuSystem.cpp:872-899`:

```cpp
const bool bReturnToPause = (SettingsOriginScreen == EGNMenuScreen::PauseMenu);
SettingsOriginScreen = EGNMenuScreen::Closed;
if (bReturnToPause)
{
    SetScreen(EGNMenuScreen::PauseMenu);
    return;
}
// Settings opened from the main menu, so "back" lands on the main menu,
// which is the same end state as a close. Routed through CloseMenu so the
// input mode and the pause are still derived in exactly one place.
CloseMenu();
```

**The comment is false, and the false part is the whole defect.** "The main menu" and "a close" are
not the same end state, and the product's own log says so two lines apart:

| | `menu state=MainMenu` (`:1754` area) | `menu state=Closed` (`:1883`) |
|---|---|---|
| world | `menu world paused=1` | `menu world paused=0` |
| widget | visible | `menu widget visible=0` |
| consequence | player is at the front end | the night runs |

And `CloseMenu()` is not a distinct "return to menu" path — it is the same call `Play` makes.
`UGNMenuSystem::ConfirmPlay()` at `:1096-1118`:

```cpp
if (bNightAlreadyStarted)
{
    if (IsMenuOpen())
    {
        CloseMenu();          // :1113
    }
    ...
```

So from the main menu, **`Назад` and `Играть` terminate in the same call and have the same effect.**
The row labelled "Back" is a second Play button.

---

## 4. Why every test was green

`Source\GrandpaNight\Tests\GNMenuWidgetTests.cpp:887-890`:

```cpp
Menu->OpenSettings();
Menu->TriggerAction(EGNMenuAction::Back);
TestNotEqual(TEXT("Back from the settings screen leaves the settings screen"),
    Menu->GetActiveScreen(), EGNMenuScreen::Settings);
```

The assertion is `!= Settings`. `Closed` satisfies it. `MainMenu` would too. **The test proves the
player can leave and says nothing about where they arrive** — which is exactly the gap that let a
soft-lock ship the first time, in a different form. A destination test would be
`TestEqual(..., EGNMenuScreen::MainMenu)`, and it would have failed here.

There is no other test touching this path: `EGNMenuAction::Back` appears in the tests only as a row
label, a rendered string, and a census member.

---

## 5. What this is, and what it is not

- **It is not a soft-lock.** The player is never trapped; the page is leaveable, the scrollbar works,
  and the click lands. That question is now answered **YES** with input evidence.
- **It is a wrong destination.** A player who opens Settings from the front end, changes a setting,
  and presses the row that says "Back" is dropped into the night instead of returning to the menu.
  The only way back to the front end afterwards is to quit and relaunch.
- The pause-menu path is **correct**: `origin=PauseMenu` returns to `SetScreen(PauseMenu)` (`:891`).
  The defect is confined to the main-menu origin, which is the path a player takes before the night.

---

## 6. Recommended fix, and its blast radius

**Not applied.** The current code carries a deliberate, reasoned comment defending the behaviour, so
changing what `Back` means in the front end is the owner's decision, not a side effect of a
verification pass.

The fix is not a one-liner, and the code says why: the comment's second sentence is *"Routed through
`CloseMenu` so the input mode and the pause are still derived in exactly one place."* Returning to
the main menu therefore has to go through whatever path re-presents the front end (`PresentMainMenu`
/ `OnMainMenuShown`), keeping `paused=1` and the UI input mode — not just `SetScreen(MainMenu)`,
which would leave the pause and input mode derived somewhere else.

Two defensible options:

1. **`Back` returns to the front end.** Replace `CloseMenu()` at `:898` with the same presentation
   path used at startup. Matches the label and the universal meaning of "Back". Needs a
   `TestEqual(..., MainMenu)` destination assertion.
2. **Keep the behaviour and relabel the row.** If closing the menu really is the intended end state,
   the row should say "Continue" / "Продолжить", not "Back" / "Назад". Cheaper, but it leaves the
   front end with no way back to itself.

Option 1 is what the label already promises. Either way, **the comment at `:895-897` must be
corrected**, because it states an equivalence the product contradicts.

---

## 7. An instrument lesson, recorded because it cost a run

The first attempt clicked y=176 and changed nothing. The cause was not the menu: the w67 probe drove
a **1280x720** client where the three row bands sit at 136/172/208, and this run got a **1920x1080**
client where the same rows sit at ~226/~271/~333. **A row's y is a client-size constant, not a
constant.** The probe's `client=(320,156)` is the client *origin on screen*, not its size — reading it
as a size is what made the mismatch invisible. Measure the frame, pass the number:
`_staging\w72_back_reach.ps1 -SettingsY <y>`.

---

## 8. Artifacts

| File | What it is |
|---|---|
| `_staging\w72_back_reach.ps1` | the two-phase input driver; `-Phase 1` scrolls and leaves the process alive, `-Phase 2 -Y <y>` clicks and reads the verdict from the log |
| `_staging\w72_back_reach_run.log` | the preserved log, 1 908 lines, the source of every citation above |
| `_staging\w72_a_settings_top.png` | the front end at 1920x1080, rows measured from this frame |
| `_staging\w72_b_settings_bottom.png` | **after 40 wheel notches: the list is at its bottom and `Назад` is on screen** |
| `_staging\w72_c_after_click.png` | **two seconds after clicking `Назад`: gameplay, not a menu** |
