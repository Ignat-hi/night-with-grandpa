# w73 — Settings "Back" returns to the main menu. Fixed and proven by input.

**Session:** 2026-11-01. **Tree:** `E:\GNight`, UE 5.8.3.
**Defect closed:** clicking `Back` at the bottom of the settings page, when settings was opened
from the main menu, closed the menu and **started the night** instead of returning to the menu.
**Status:** fixed in source, asserted at the destination, load-bearing proven by reverting the
product call, and proven end-to-end by real mouse input in a packaged process.

---

## 1. What the defect actually was

`UGNMenuSystem::BackFromSettings` branched on where settings was opened from. The pause-menu
arm returned to the pause menu. The main-menu arm called `CloseMenu()`, defended by this comment:

```cpp
	// Settings opened from the main menu, so "back" lands on the main menu,
	// which is the same end state as a close. Routed through CloseMenu so the
	// input mode and the pause are still derived in exactly one place.
	CloseMenu();
```

**The two are not the same end state, and the product's own log said so** — one click on Back
under the shipped build produced, in order:

```
[GNLog] menu world paused=0
[GNLog] menu widget visible=0 screen=Closed
[GNLog] menu state=Closed paused=0 origin=Closed
[GNLog] cutscene endpoint PLAN cutscene='CS_01_Gate' ...
[GNLog] voice play id=grandpa_01 ...
```

(`_staging\w72_back_reach_run.log:1879`, `:1882`, `:1883`, `:1885`, `:1896` — re-read from the
preserved file this session.)

The mechanism is structural: **the main menu is presented OVER the running level with the world
paused** (`GrandpaNightGameMode.cpp:680-740`), not from a separate front-end map. So `CloseMenu()`
does not "return" anywhere — it unpauses into the night the player was reading a menu on top of,
and the cutscene the menu was holding back plays immediately.

## 2. Why nothing caught it

Two independent reasons, and both had to be fixed.

1. **The comment was wrong, not missing.** It asserted the equivalence, so the next reader had a
   written reason not to check. A false comment is worse than no comment: it looks like evidence.
2. **The test asserted the wrong thing.** `GNMenuWidgetTests.cpp` said
   `TestNotEqual(..., EGNMenuScreen::Settings)`, and `Closed` satisfies `!= Settings`. The suite
   therefore certified exactly the behaviour that was the defect. It never named a destination.

## 3. The change

`Source/GrandpaNight/GNMenuSystem.cpp` — `BackFromSettings`, main-menu arm:

```cpp
	OpenMainMenu();
```

`OpenMainMenu()` is the **same entry point the game mode presents the front end through**
(`GrandpaNightGameMode.cpp:738`), so the pause and the input mode stay derived in exactly one
place (`SetScreen` → `RequestPause` / `bInputModeDirty`) — which is the half of the old comment
that was right, preserved rather than discarded. `SettingsOriginScreen` bookkeeping is then owned
by that one function instead of being restated at the call site.

The comment block was replaced with the measured before-state above, so the next reader sees why
the obvious "simplification" back to `CloseMenu()` is the defect.

`Source/GrandpaNight/GNMenuSystem.h` — the public doc promised "Same end state as CloseMenu when
the origin was the main menu". That sentence is now the opposite, with the reason.

`Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp` — both Back assertions now name the screen:

```cpp
	TestEqual(TEXT("and the player is back on the main menu"),
		Menu->GetActiveScreen(), EGNMenuScreen::MainMenu);
	...
	TestEqual(TEXT("Back from the settings screen returns to the main menu"),
		Menu->GetActiveScreen(), EGNMenuScreen::MainMenu);
```

## 4. The test now fails on the old code (load-bearing)

A test that cannot fail on the previous implementation is not a test. Verified by reverting the
product call alone (`OpenMainMenu()` → `CloseMenu()`), rebuilding, and running the suite:

| build | found | Success | Fail | reds |
|---|---|---|---|---|
| reverted call | 244 | **242** | **2** | the intentional one + `SettingsBackRowNavigatesInsteadOfCycling` |
| fix restored | 244 | **243** | **1** | the intentional one only |

The two new assertions are the two that fired, by line:

```
Error: and the player is back on the main menu: The two values are not equal.
       [E:\GNight\Source\GrandpaNight\Tests\GNMenuWidgetTests.cpp(888)]
Error: Back from the settings screen returns to the main menu: The two values are not equal.
       [E:\GNight\Source\GrandpaNight\Tests\GNMenuWidgetTests.cpp(896)]
```

Receipt: `_staging\testrun_w73lb_nullrhi.log` (2 Fail, `MISSING 0`). After the restore, the file
hash of `GNMenuSystem.cpp` returns to `2285F22764E5FDCF92E33ACC2323F7F32D351119A4EBDE9E771B65641514010A`,
so the temporary revert left no residue.

## 5. Suite, both populations, on the shipped source

From `_staging\run_suite.ps1`'s own arithmetic (each run's own `Test Completed` lines):

| population | found | verdict | Success | Fail | MISSING | render tests | log |
|---|---|---|---|---|---|---|---|
| `-nullrhi` | 244 | 244 | 243 | 1 | **0** | 1 | `testrun_w73_nullrhi.log` |
| RHI up | 251 | 251 | 250 | 1 | **0** | 8 | `testrun_w73_rhi.log` |

Identical to the recorded baseline (**244/243/1** and **251/250/1**). The single red in both is
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`, which is red on
purpose. `MISSING 0` in both means neither run was abandoned part-way, so the counts are claims
about finished runs. The 7-test gap is the render tests (`render 1` vs `render 8`), which
`-nullrhi` never lists at all.

The changed test's own verdict in the shipped run:

```
Test Completed. Result={Success} Name={SettingsBackRowNavigatesInsteadOfCycling}
```

**Which build each row certifies, stated rather than blurred.** Both rows are the fixed source. The
`-nullrhi` population was then **re-run on the final binaries** after the load-bearing revert and
restore — `_staging\testrun_w73final_nullrhi.log`: found 244, verdict 244 (243 Success + 1 Fail),
MISSING 0 — so the certification and the artifacts that were cooked are the same build. The RHI row
is one build earlier on the same source (`GNMenuSystem.cpp` returned to `2285F227…` after the
revert), not a different tree.

## 6. Build

`_staging\w63_build_all.ps1`, kill → build, all three targets:

```
EXITCODE=0 RESULT=Result: Succeeded   (GrandpaNightEditor Development)
EXITCODE=0 RESULT=Result: Succeeded   (GrandpaNight Development)
EXITCODE=0 RESULT=Result: Succeeded   (GrandpaNight Shipping)
ALL BUILDS OK
```

`w63_build_editor.log` names the changed translation units as compiled
(`[1/13] Compile GNMenuSystem.cpp`, `[2/13] Compile GNMenuWidgetTests.cpp`), so this was a real
recompile and not a no-op.

## 7. What did not change

- `Content/GN_Character/BP_Threat.uasset` — **git blob** `7bd205412d547ce6266745ec2ebda8a0826e65cc` on disk
  (`git hash-object`) and the same blob at `HEAD` (`git rev-parse HEAD:Content/GN_Character/BP_Threat.uasset`),
  77 735 B. Untouched. ⚠ **Name the instrument: this is git's SHA-1 blob id, not a file SHA256.** Comparing
  `Get-FileHash -Algorithm SHA256` against `git rev-parse HEAD:<path>` reports "different" for an unchanged
  file, because the two are different functions — a false alarm produced by mismatched instruments, which is
  the §3 trap 6 species and not a finding.
- All four `.umap` files unmodified vs HEAD; 44 voice WAVs present.
- No `Content/`, `Config/` or asset change at all: the diff is two source files and one test file.

## 8. Cook and archive currency

`_staging\w63_cook.ps1` (both configs, Development then Shipping), from
`_staging\w63_cook_run.log`:

```
COOK config=Development archive=E:\GNight\_ship\Beta1Dev start=2026-11-01T15:16:18.6671936+05:00
DEV_EXIT=0
COOK config=Shipping archive=E:\GNight\_ship\Beta1 start=2026-11-01T15:18:09.9304501+05:00
SHIP_EXIT=0
ALL COOKS OK
```

This toolchain is not byte-reproducible, so "the archive carries the fix" cannot be argued from
a timestamp alone. What is checkable is that **each archive's executable is byte-identical to the
binary this session built from the fixed source**, measured by SHA256:

| target | built | archive | match |
|---|---|---|---|
| Development | `20618347A8492AA6E527E5501F5BE7BFCD1ABC2F50CFF220ACA9F8EDD005F88E` · 360 286 720 B · 15:14:34 | same hash · same size | **True** |
| Shipping | `F2FC9A0076CC0C9611A1A478B22CB0330EBB70405EE8FD655F92F5ADDAA8BA2B` · 180 844 032 B · 15:15:23 | same hash · same size | **True** |

Paks re-cooked with them (fresh mtimes, sizes and hashes recorded so the next pass can tell
whether a re-cook actually ran):

| archive | pak | bytes | SHA256 (first 16) | mtime |
|---|---|---|---|---|
| `_ship\Beta1Dev` | `pakchunk0-Windows.pak` | 12 574 786 | `1E75016AD6B85CBF` | 15:17:45 |
| `_ship\Beta1` | `pakchunk0-Windows.pak` | 12 565 945 | `42A23CDA72F04562` | 15:19:36 |

## 9. Proof by real mouse input, in a packaged process

Driver: `_staging\w73_back_fix_proof.ps1` — launches the **packaged Development archive**
(`_ship\Beta1Dev\...\GrandpaNight.exe`; Shipping writes no log at all, so the Development build is
the only one that can witness its own behaviour), then drives real `SendInput` mouse events at the
client. Three phases in **one** process, so the click lands on the same menu instance the previous
click produced. Preserved log: `_staging\w73_packaged_run.log` (1 921 lines). Client 1920×1080,
window handle 20581650, PID 91408.

**Phase 1 — open Settings from the main menu** (`rows=24` proves the page actually opened, not
just that a screen changed):

```
:1758  menu state=MainMenu paused=1 origin=MainMenu
:1881  menu page=EGNMenuPage::Settings lang=1 title='?????????' rows=24
:1882  menu widget visible=1 screen=Settings
:1883  menu state=Settings paused=1 origin=MainMenu
```

**Phase 2 — one real click on `Назад`,** the last row of the scrolled list, at client
y = 1011 (measured off the scrolled frame, not carried over):

```
:1884  menu page=EGNMenuPage::MainMenu lang=1 title='???? ? ?????' rows=3
:1885  menu widget visible=1 screen=MainMenu
:1886  menu state=MainMenu paused=1 origin=MainMenu
```

That is the criterion, from the product's own line: **`menu state=MainMenu`**, widget visible,
**still paused**. The driver's verdict block read `BACK RETURNS TO THE MAIN MENU — state=MainMenu,
widget visible, still paused.`

**The negative control, and why it is not a zero from a broken instrument:** at that moment the
log contained **0** lines matching `menu world paused=0` — i.e. nothing unpaused, so the night did
not start. The same instrument later counted **1** of that exact line at `:1887`, which is the
phase-3 Play click, so a 0 here means "absent", not "unmeasurable". Contrast the pre-fix log, where
one Back click produced `menu world paused=0` and then the `CS_01_Gate` cutscene (§1).

**Phase 3 — the returned-to menu is still a working front end.** Clicking `Играть` (y = 226) on the
menu that Back produced:

```
:1887  menu world paused=0
:1890  menu widget visible=0 screen=Closed
:1891  menu state=Closed paused=0 origin=MainMenu
:1892  menu play RESUMED a night already in progress (no level travel) screen=EGNMenuScreen::Closed
```

`RESUMED ... no level travel` is the correct behaviour for a menu presented over a running level:
the fix re-presents the front end **over the night that is already loaded**, so leaving the menu
resumes rather than restarting. No soft-lock: settings → back → play all reachable by input.

### Eyes verdict (the render gate, three questions)

Frames committed to `Research\evidence\` — a render nobody committed is a render that did not happen:

| frame | what it shows | verdict |
|---|---|---|
| `w73_settings_top.png` | the front end before anything was clicked: title + `Играть / Настройки / Выход` | renders, legible, the origin state the log calls `origin=MainMenu` |
| `w73_settings_back_row.png` | scrolled to the bottom, `Назад` last | **can leave**: Back is on screen and readable |
| `w73_back_returns_mainmenu.png` | after the Back click: `Играть / Настройки / Выход` over the paused park | **works**: three rows, accent bar on `Играть`, high contrast |
| `w73_play_resumes_night.png` | after `Играть`: first-person view of the park railing, no widget on screen | menu closed, world running — Play not broken by the fix |

All four pass *renders / can-leave / can-read*. The middle two are the ones that matter: the
settings page is escapable and the destination is a real menu rather than the night.

## 10. Files

Changed (3, all source):

- `Source/GrandpaNight/GNMenuSystem.cpp` — `BackFromSettings` main-menu arm now `OpenMainMenu()`.
- `Source/GrandpaNight/GNMenuSystem.h` — doc corrected to the measured behaviour.
- `Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp` — both Back assertions name `MainMenu`.

Evidence added: `_staging\w73_back_fix_proof.ps1`, `_staging\w73_packaged_run.log`,
`_staging\testrun_w73_nullrhi.log`, `_staging\testrun_w73_rhi.log`,
`_staging\testrun_w73final_nullrhi.log`, `_staging\testrun_w73lb_nullrhi.log`,
`_staging\w63_build_run.log`, `_staging\w63_cook_run.log`, and the four PNGs above.

## 11. What this does not claim

- **One entry path only.** The pause-menu arm of `BackFromSettings` was already correct and is
  unchanged; this proof covers the main-menu origin.
- **The Back row is not the `Esc` path.** `Esc` opens the pause menu by a different call; it was
  not touched and is not covered by this test.
- The suite's `TestEqual(..., MainMenu)` is an assertion about a **field**. The input run above is
  the claim about the **screen**. Both exist; neither substitutes for the other.
