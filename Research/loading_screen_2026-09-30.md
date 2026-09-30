# Loading screen — 2026-09-30

**Lane:** loading screen. **Files owned:** `GNLoadingScreen.h`, `GNLoadingScreen.cpp`,
`Tests/GNLoadingScreenTests.cpp`, this file. Nothing else was touched.

---

## 1. What was built

`UGNLoadingScreen : UUserWidget` builds its whole tree in C++ — the project has zero
WidgetBlueprint assets and the MCP bridge cannot author a Blueprint graph, so this
follows `GNMenuWidget.cpp:562` and `GNNitCalibrationWidget.inl` exactly:

| Element | Widget | Purpose |
|---|---|---|
| `GNLoadingRoot` | `UCanvasPanel` | root |
| `GNLoadingBackdrop` | `UBorder`, full-anchors | the ground |
| `GNLoadingTitle` | `UTextBlock` 40pt | `NIGHT WITH GRANPA` |
| `GNLoadingArea` | `UTextBlock` 26pt | the area, from the enum |
| `GNLoadingStatus` | `UTextBlock` 15pt | the honest sentence |
| `GNLoadingDividerBox` + `GNLoadingDivider` | `USizeBox` 640x2 / `UBorder` | rule |
| `GNLoadingBarBox` + `GNLoadingBar` | `USizeBox` 640x8 / `UProgressBar` | progress |

Both documented traps are honoured, and both are **asserted**, not just followed:

1. **Built in `Initialize()`, never `NativeConstruct()`** — `RebuildWidget` reads
   `WidgetTree->RootWidget` and only initializes when `!bInitialized`.
2. **`EnsureTree()` self-heals a missing `WidgetTree`** rather than returning on it.
   Test `SelfHealsWithoutInitialize` asserts the widget count is **0 before** the
   self-heal and **5 after**, so it cannot pass vacuously by accident.

`EGNLoadingScreenPhase` carries a `UMETA(DisplayName)` per value — `Black Pond`,
`Leather Factory No. 4`, `Water Tower`, `Home` — read back through
`GetDisplayNameTextByValue` and never retyped. These are the GDD's own names
(GDD.md:34, :35, :159, :163), one per level that exists on disk.

---

## 2. The state model, and what actually drives it

Two **independent** axes. Collapsing them would force the screen to claim a phase it
has not reached, or progress for a phase that is not loading.

**`EGNLoadingScreenPhase`** — WHERE. Ordered, four values, `AdvancePhase()` saturates
at `Home` and does not wrap.

**`EGNLoadingProgressState`** — WHETHER anything is loading:
`NoSource` / `Streaming` / `Complete`.

### The progress source is one real engine API

```
FStreamableHandle::GetProgress(EStreamableProgressType::Load)   StreamableManager.h:405
    "/** Returns progress as a value between 0.0 and 1.0. */"
```

reached through a request this class issues itself:

```
FStreamableManager::RequestAsyncLoad(...)          StreamableManager.h:756
UAssetManager::GetStreamableManager()             AssetManager.h:105
```

`FStreamableHandle::HasLoadCompleted()` (`StreamableManager.h:203`) is the **only**
route to `Complete`, and therefore the only route to a displayed `1.0`.

### ⛔ What does NOT exist — searched for, not assumed

Every one of these was checked in this engine's headers on 2026-09-30 and is
**absent**:

- `ULevelStreaming::GetAsyncLoadProgress` — not in `LevelStreaming.h`
- `FCoreDelegates::OnPreLoadMap` / `OnPostLoadMapWithWorld` — not in
  `CoreDelegates.h`; the only hits anywhere in the runtime tree are
  `DefaultGameMoviePlayer.h:156` and `DemoNetDriver.h:703`, neither a map-load hook
- any fractional map-load percentage on `UEngine` or `UWorld`
- `UAssetManager::GetResourceAcquireProgress` (`AssetManager.h:678`) is real, but it
  is **chunk-download** progress for DLC installs, not a level load

So "bind the bar to the engine's map-load progress" has **no API to bind to on UE
5.8.3**. That is why this class owns its own request rather than listening for one —
and it is why `NoSource` is a reachable state and not a defensive thought experiment.

`EAsyncLoadingProgress` (`UObjectGlobals.h:731`) also looks like progress and is not:
it is a five-value *stage* enum (`Started`/`Read`/`Serialized`/`FullyLoaded`), not a
fraction.

### Two real drivers, as separate seams

- `BeginLoadForArea(Phase, PackagePath)` — **starts**: a genuine
  `RequestAsyncLoad` against a real package, and the bar binds to the handle.
- `BindToLevelStreaming(ULevelStreaming*)` — **advances**: subscribes to
  `OnLevelLoaded` (`LevelStreaming.h:636`, a DYNAMIC multicast, hence the UFUNCTION)
  and calls `AdvancePhase()` on completion. A level that is *already* loaded
  (`IsLevelLoaded()`, `LevelStreaming.h:592`) is honoured on bind rather than waiting
  for an event that cannot arrive.
- `AdvancePhase()` is also directly callable — the third door, and the one the tests
  use.

### Why there is no timer

`NativeTick` calls `PollProgress` and nothing else. No elapsed-time accumulation, no
interpolation, no easing toward the target. A bar that eases toward a number is
displaying a number the engine never reported, and on a slow load that gap is exactly
when a player looks away and comes back to a bar that moved while nothing finished.

**The one interpretation decision worth flagging.** The brief asks for a monotonic
progress value *and* forbids a bar that jumps to 100% and waits. Those pull against
each other under a cumulative reading. The rule shipped is: **monotonic within one
load; a new load restarts at zero.** Carrying a finished 100% into an area that has
not started loading *is* the "jumps to 100% then waits" failure. Both halves are
asserted separately (`ProgressIsMonotonicPerLoad`), because either alone would let
the other regress unnoticed.

---

## 3. How it refuses to lie

| Situation | What the screen shows |
|---|---|
| No handle | marquee bar pinned at **0**, no percentage, `No load in flight - progress unavailable` |
| Handle, in flight | the engine's own `GetProgress()` value, clamped **upward only** |
| `HasLoadCompleted()` | `1.0`, `Area ready` |

`Complete` cannot be set by a caller: `SetProgressState` refuses it without a handle.
`PollProgress` checks `HasLoadCompleted()` **before** reading the fraction, so a
finished load can never spend a frame showing 97%.

`MakesNoNumberWithoutASource` asserts the status line contains **no digit at all** in
the `NoSource` state. That single assertion is what fails the day someone adds a
creeping timer.

---

## 4. Tests — 8 in `Tests/GNLoadingScreenTests.cpp`

| Test | Pins |
|---|---|
| `LaysOutTheCanvas` | exactly 5 widgets; a screen with a hole in it fails |
| `SelfHealsWithoutInitialize` | 0 widgets before `EnsureTree()`, 5 after, idempotent |
| `PhasesAdvance` | Park→Factory→Tower→Home, value by value, then saturates |
| `LabelsComeFromTheEnums` | every DisplayName non-empty; GDD names exact |
| `MakesNoNumberWithoutASource` | no digit in the status line; polls never invent progress |
| `ProgressIsMonotonicPerLoad` | a deliberately dipping sequence never displays a dip; clamps; a new load resets |
| `IsSafeWhenNothingCallsIt` | every entry point with nothing driving it |
| `RendersWithMeasuredContrast` | renders a PNG and **measures** contrast |

**No vacuous assertions.** Nothing is wrapped in a conditional that might not hold. An
earlier draft of `IsSafeWhenNothingCallsIt` looped the state enum behind a
`bReachable` flag — which would have given `Complete` zero coverage while the test
still reported success. It was replaced with a real `RequestAsyncLoad` against
`/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight`, a package that exists on disk
(216 250 B), so the `Streaming` sentence is reached through the actual engine path.

---

## 5. Contrast — measured, and the measurement overturned the palette

`Research/CAPTURE_EXPOSURE_ARTIFACT.md` is this project's own record that an authored
`FLinearColor` and the bytes reaching an 8-bit read are not the same quantity. So the
ratio is computed in the render test **from the rendered pixels**: WCAG 2.1 relative
luminance on sRGB values, clusters binned by luminance, each cluster scored at its
**peak** (antialiasing only ever pulls a pixel toward its background, so a text
cluster's brightest member is its true colour and its mean is not). The backdrop is
found as the *modal* cluster, so the test carries no second copy of the palette.

### The first palette failed, and looking at the PNG found two more defects

First attempt: backdrop `(0.055, 0.062, 0.075)`, chosen so type would not have to be
near-white. The measurement said the title was at **3.10:1** and the dimmest element
at **1.11:1** — both below the floors. The rendered PNG then showed three defects
that no assertion had caught:

1. **The ground was washed out.** Authored 0.055, rendered `(139, 143, 149)` — a mid
   slate at 0.27724 luminance. The project's own committed renders show the same
   lift: `gn_menu_main.png` renders its `(0.02,0.02,0.03)` **alpha-0.88** backdrop as
   `(104,104,114)`, and a bar fill authored `(0.62,0.70,0.82)` came back
   `(163,172,184)` — brighter in red, *darker* in blue, i.e. desaturated toward grey
   rather than merely gamma'd. Two very different dark authored values both arriving
   near mid grey is the proof that this pipeline does not deliver authored colours
   faithfully. The one value it *has* been shown to deliver exactly is black:
   `gn_calib_screen.png`'s backdrop is authored `(0,0,0)` a=1.0
   (`GNNitCalibrationWidget.inl:233`) and samples as `(0, 0, 0)`.
   → **backdrop is now `(0,0,0,1.0)`**, the calibration screen's own choice.
2. **The type was clipped at the top edge** and 500 px of dead space sat below it.
   Cause: the canvas slot used stretch anchors `(0,0,1,1)` + autosize + centre
   alignment, on the documented reasoning that a slot takes the box's desired size
   and applies alignment as an offset. It does not — the slot handed the column the
   whole screen and a `UVerticalBox` stacks from the top. This is the same clipping
   defect AGENTS.md §4.1 records against the calibration screen. → the backdrop
   `UBorder` now has **no child**, and the content sits in a fixed-size `USizeBox`
   (640x200) on a slot with an anchor **point** at `(0.5,0.5)` and alignment
   `(0.5,0.5)`, which centres exactly at any resolution.
3. **The "indeterminate" marquee read as a FULL bar.** At 8 px tall the scrolling
   diagonal stripes filled the whole track — telling the player the work was nearly
   done when it had not started, which is the precise failure this class exists to
   prevent. → **`NoSource` is an empty track now**: nothing filled, nothing moving.
   Honesty over ambience.

### Measured, from the final render

`Saved\shots\gn_loading_screen.png`, 1280x720. Backdrop relative luminance
**0.01515**.

| Cluster | Peak luminance | Contrast | What it is |
|---|---|---|---|
| 7648 px | 0.96467 | **15.57:1** | title |
| 1549 px | 0.92157 | **14.91:1** | area |
| 1390 px | 0.89029 | **14.43:1** | status |
| 1433 px | 0.68726 | **11.32:1** | bar fill / rule |
| 1282 px | 0.48396 | **8.20:1** | bar track |
| 1333 px | 0.46818 | **7.95:1** | antialias |
| 1322 px | 0.43747 | **7.48:1** | antialias |
| 1338 px | 0.20133 | **3.86:1** | dimmest significant element |

**Worst text: 14.43:1. Worst element of any kind: 3.86:1.** Both floors cleared
with margin (4.5:1 and 3.0:1). 20 867 light px of 921 600 (2.26%) — the ground is
genuinely black and the light pixels are only type and the bar.

⛔ **A caveat on these figures, because it is the project's standing trap.** They
come from `FWidgetRenderer` + `ReadPixels(RCM_UNorm)` in an **offscreen commandlet**,
not from the game on a display with the project's HDR/DLSS stack applied. The
*ordering* and the *floors* are meaningful; the absolute values are a property of
this render path and would shift on a real frame. They are the right thing to assert
against and the wrong thing to treat as a shipping colour spec.

### Visual verdict — the PNG was opened and looked at

`Saved\shots\gn_loading_screen.png`, RHI up, `-RenderOffscreen`. After the three
fixes: the ground is black, the block is optically centred with **no clipped glyphs**,
`NIGHT WITH GRANPA` / `Black Pond` / `No load in flight - progress unavailable` are
all legible, the rule and the empty track read as a designed bar, and there is no
number anywhere on screen. The screen is legible, deliberate, and it is not claiming
anything it cannot measure.

⚠ **The PNG is not committed** — it sits in `Saved\`, which is gitignored, and
`Research\evidence\` is outside this lane's owned file list. AGENTS.md §4.1 is
explicit that a render nobody committed is a render that did not happen, so
copying `Saved\shots\gn_loading_screen.png` into `Research\evidence\` is an open
follow-up for whichever lane owns that directory.


---

## 6. Deletable by construction

Nothing in the module references `UGNLoadingScreen` or any symbol in it. Deleting the
three source files removes the feature and breaks nothing. Every entry point is safe
when nothing calls it: the tree self-heals, `NativeTick` with no handle enters
`NoSource` rather than touching a null handle, `AdvancePhase` with nothing registered
stays in `NoSource` instead of inventing progress, and `NativeDestruct` unbinds the
dynamic delegate so a destroyed widget is never left bound to a level.
`IsSafeWhenNothingCallsIt` exercises exactly that shape.

---

## 7. Verification — all of it, read off log lines

**Build: `Result: Succeeded`** (`_staging/build/loading_screen_build7.log`, exit 0).
Both of this lane's translation units compile with **zero errors and zero
warnings**.

The build was **blocked for ~100 minutes** before that, and not by this lane: 23
errors sat in files this lane does not own — 17 in `Tests/GNMenuWidgetTests.cpp`,
4 in `GNMenuWidget.h`, 2 in `GNMenuButtonAnim.cpp` — with the menu lane holding
`editor.lock` from 08:08. Root break: `GNMenuWidget.h:166` calls
`FGNMenuButtonAnim::FAppearance`, but `struct FGNMenuButtonAnim` **closes at
`GNMenuButtonAnim.h:128`** while the nested `FAppearance` is declared at **:187**,
outside it. The lock was released rather than held while waiting, so the other lane
could build; it was re-acquired once they were through.

**Suite: 84 found, 84 `Result={Success}`, 0 `Result={Fail}`**
(`_staging/testrun_full_final.log`, from that file's own `Test Completed` lines). The
8 loading tests:

```
Result={Success}  IsSafeWhenNothingCallsIt
Result={Success}  LabelsComeFromTheEnums
Result={Success}  LaysOutTheCanvas
Result={Success}  MakesNoNumberWithoutASource
Result={Success}  PhasesAdvance
Result={Success}  ProgressIsMonotonicPerLoad
Result={Success}  RendersWithMeasuredContrast
Result={Success}  SelfHealsWithoutInitialize
```

Note the baseline moved: AGENTS.md §4 records 68 selected / 85 declared. It is 84
selected now, and the 8 here are part of that. The 16 dead `GrandpaNight.*` tests
(§3 trap 5) are still dead and still not renamed by this lane.

**Render: PASS with RHI up** (`_staging/render_loading2.log`), and the test **reports
SKIPPED and claims no figure under `-nullrhi`** by design, so no contrast number can
leak out of a run that never drew anything.

### Three defects the tests found in this lane's own code

Worth recording, because two of them were found by *looking* and one by an assertion
that was not vacuous:

1. `GNLoadingPhaseCount()` returned **5 for a four-value enum**. `UEnum::NumEnums()`
   is literally `return Names.Num()` (`Class.h:3183-3186`) and UHT appends a
   sentinel named `EGNLoadingScreenPhase_MAX` (`UhtEnum.cs:335`). The first fix used
   the engine's own visible-entry idiom — skip `Hidden` metadata
   (`SEnumPropertyValue.cpp:104`) — and **still returned 5**, because UHT does not
   tag a generated max, and says so with a TODO: *"We should add metadata to
   explicitly tag the max value"* (`UhtEnum.cs:332-333`). The fix that holds is
   value-based: the sentinel is the entry holding the max, so count what is below
   it. **Guessing a mechanism here twice cost two build cycles.**
2. The tests asserted a stronger contract than the code had: "a screen that has
   never been called still has a tree" **FAILED with 0**. The code was right and the
   assertion was wrong — the real contract is that `CreateWidget` builds the tree and
   `NewObject` needs `EnsureTree()`. Both sides are now asserted and the footgun is
   documented in the header.
3. The washed-out backdrop, the clipped title and the full-looking marquee — §5.

---

## 8. Unverified / open

- **Not wired into any real flow.** Deliberate, and the brief allows it: this is an
  additive feature and no other lane's file may be touched, so nothing in the game
  creates this widget yet. Deleting the three source files removes it cleanly. What
  is **missing** is the caller: no one calls `BeginLoadForArea` before a travel, so
  the `Streaming` path has a test behind it but has never been seen on screen.
- **`Complete` has never rendered.** It needs a real load to finish mid-frame, which
  a synchronous test cannot arrange. The invariant is asserted from the reachable
  side (a fresh load does not start out claiming completion, and `SetProgressState`
  refuses `Complete` without a handle) but the 100%-and-`Area ready` frame is
  unproven.
- **The contrast figures are from an offscreen commandlet**, not the game with the
  project's HDR/DLSS stack. See the caveat in §5.
- **Strings are English-only**, matching the sibling screens; the RU copy is not
  written and is not this lane's to invent.
- **The PNG is not committed** — see §5.
- **The washed-out-colour finding is a project-wide lead, not just mine.** Two
  committed renders in `Research/evidence/` (`gn_menu_main.png`,
  and the calibration screen's illegible tick labels that AGENTS.md §4.1 attributes
  to grey-on-grey) both show authored colours arriving far lighter than specified.
  If the same lift applies on a real display, the calibration screen's contrast
  defect may be this rather than the two greys that were blamed — worth one
  measurement. **This lane did not touch either file.**

