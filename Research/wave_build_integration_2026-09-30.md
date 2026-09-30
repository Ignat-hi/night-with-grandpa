# WAVE BUILD INTEGRATION — 2026-09-30

**Lane:** compile the wave's un-compiled C++, then get the suite green.
**Outcome:** ✅ build green · 🟡 **129 tests, 121 Success, 8 Fail** (was: 49 compile errors, suite unrunnable).

Every line below was produced in this session. Build log `_staging/b14_wave_fixed.log`
(0 errors, 0 warnings, `Result: Succeeded`). Test log `_staging/testrun_wave_ccc.log`.

**Engine source was available** (`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`), so every
API below was re-derived rather than guessed. Citations are `file:line` in that tree.

---

## 0. A CORRECTION TO THE BRIEF'S ERROR TABLE

The brief said *"All 49 are in two files, in five distinct classes."* **Measured: 49 errors
in FIVE files.** `GNLoadingScreen.cpp` alone holds **35** of them and was **absent from the
table entirely**. Counting from the table would have fixed 14 of 49 and left the build red.

| File | errors |
|---|---|
| `GNLoadingScreen.cpp` | 35 |
| `Tests/GNMenuWidgetTests.cpp` | 10 |
| `Tests/GNLoadingScreenTests.cpp` | 2 |
| `Tests/GNMenuWidgetRenderTests.cpp` | 1 |
| `GNMenuWidget.cpp` | 1 |
| **total** | **49** |

The log also records why all of these were real: `[Adaptive Build] Excluded from
GrandpaNight unity file: GNLoadingScreen.cpp, GNMenuButtonAnim.cpp, GNMenuStyle.cpp,
GNMenuWidget.cpp, GNLoadingScreenTests.cpp, GNMenuButtonAnimTests.cpp,
GNMenuWidgetRenderTests.cpp, GNMenuWidgetTests.cpp` — they compile as standalone TUs,
not hidden inside a unity blob.

---

## 1. COMPILE ERRORS — every class, root cause, fix, and verdict

### ✅ C — FIXED: `ApplyAtmosphere` was never declared (≈16 of 49)

`.cpp:1781` defined `UGNLoadingScreen::ApplyAtmosphere()`; `GNLoadingScreen.h` mentioned it
only in a **comment** at `:705`. Errors at `.cpp:1288`, `:1701`, `:1781` plus the whole
1788–1871 cascade (`RainSlots`/`PoolRings`/`RainSpeeds`/`AtmospherePhase` "undeclared") all
fell out of that one gap — MSVC cannot parse a member-function definition for a member it
does not know, so its body desynchronised.

**Product, not test** — every other symbol involved already existed in the header
(`PoolRings:683`, `RainSpeeds:690`, `RainLengths:691`, `RainSlots:709`, `RainWidgets:722`,
`IsAtmosphereAnimated:625`, `ComputePoolSway:641`, `AtmospherePhase:741`).
**Fix:** added `void ApplyAtmosphere();` to `GNLoadingScreen.h`, placed beside
`AdvanceAtmosphere`.

### ✅ C — FIXED: misplaced `#endif` (1)

`GNMenuWidgetRenderTests.cpp`: `#if WITH_DEV_AUTOMATION_TESTS` at `:83`, `#endif` at
`:1039` **inside a `RunTest` body** (before its `}` at `:1040`), and a second, orphan
`#endif` at `:1166`.

The orphan is not the bug. `FGNMenuPausePageRenders::RunTest` (`:1053`) calls
`GNRenderTestsPrivate::CanRenderHere()` (`:1057`), and that namespace is declared **inside**
the guard at `:85`. Deleting `:1166` would push the pause test outside the guard and break
the build differently.
**Fix:** removed the `#endif` at old `:1039`. Guard now `:83` → `:1165`, balanced.

### ✅ C — FIXED: `TEXT(...)TEXT(...)` is a macro-argument break (1 + cascade)

`GNMenuWidgetTests.cpp:416`. `TEXT` takes exactly one parameter, so
`TEXT("a " TEXT("b"), Index)` parses as *TEXT with two arguments* — `C4002`, and the `%d`
never receives its operand. Adjacent literals only concatenate **inside** one invocation.
**Fix:** one `TEXT("main row %d has a LABEL, which is what the player reads")`. Message
content unchanged; the assertion was never wrong.

### ✅ C — FIXED: `GetDisplayNameTextByValue` is an instance method (1)

Test called `UEnum::GetDisplayNameTextByValue(StaticEnum<EGNMenuPage>(), value)`.
Real signature: `COREUOBJECT_API FText GetDisplayNameTextByValue(int64 InValue) const;`
(`CoreUObject/Public/UObject/Class.h:3024`). One value; the `UEnum*` is `this`. The
`IConsoleManager`-style overload does not exist.
**Test-side name error, not a product gap** — the API exists, the test called it wrong.
`PageEnum` is hoisted out of the Language×Page loops and asserted with `TestNotNull` before
them: a null enum would make `Title != ""` vacuously true, which is a false green.

### ✅ C — FIXED: checked format string (1)

`:1710` passed `Case.What` under `TEXT("and the rows between are secondary, not
destructive")` — no `%s`. `FString::Printf` takes a **checked** format string (`C7595`).
**Fix:** `TEXT("the %s menu's rows between are secondary, not destructive")`. The
assertion `GetRowBand(1) == Secondary` is untouched.

### ✅ C — FIXED: `GetRenderTranslation` does not exist — but the value does (4)

`UWidget` has `SetRenderTranslation` (`Widget.h:524`) and **no getter**. The brief suggested
adding one to the product; that would have been wrong, because the value is not missing:

- `UWidget::SetRenderTranslation` writes `RenderTransform.Translation = Translation;`
  (`UMG/Private/Components/Widget.cpp:262-266`)
- `UWidget::GetRenderTransform()` returns that struct (`Widget.h:500`)
- `FWidgetTransform::Translation` is a **public member** (`UMG/Public/Slate/WidgetTransform.h:23`)
  — there is no `GetTranslation()` accessor on it either.

`GNMenuWidget::ApplyReveal` writes exactly that field (`.cpp:2232-2233`), so the assertion is
falsifiable, not vacuous. **Fixed the call, added no wrapper, deleted no assertion.**

Two follow-on errors in the same line:
- **`C2666`**: `FVector2D` is **double** in 5.8. `UE_DECLARE_LWC_TYPE(Vector2,, FVector2D)`
  (`Vector2D.h:1317`) selects `UE_DECLARE_LWC_TYPE_3` (`LargeWorldCoordinates.h:17`), which
  passes `COMPONENT_TYPE = double`, which typedefs `FVector2D` to `TVector2<double>`
  (`LargeWorldCoordinates.h:6-7`). `TestEqual` has both a `float` (`:1988`) and a `double`
  (`:1989`) overload, so `(double, 0.0f)` is neither uniformly better → ambiguous.
  **Fix:** `0.0`, not `0.0f`.
- **`C3861`** for the `FVector2D Travel` local that could not be initialised — cascade.

### ✅ C — FIXED: `WantsRussian` used before it was defined (1)

`GNMenuWidget.cpp:441` calls `WantsRussian`; it is defined at `:445`. A non-dependent name
must be declared first. **Product, pure reorder** — moved the definition above `Translate`.
No behaviour change; the doc comment stays with `Translate`.

### ✅ C — FIXED: namespace-scope statements (2: `C2447` + cascade `C1004`)

`GNLoadingScreenTests.cpp:205`. The `for` at `:205-208` and the three helpers at `:214-232`
sit **directly inside `namespace GNLoadingScreenTestsPrivate`** (opened `:76`), not inside a
function. MSVC parsed `for (...)` as an old-style function header → `C2447`, then desynced →
`C1004` at EOF.

**The file's braces balance exactly** (measured: final brace/paren/bracket = 0/0/0), so
`C1004` was a cascade, not a second defect.

**Not "wrap it in a function"** — consumers at `:1506-1524` reference
`GNLoadingScreenTestsPrivate::SummedHeight` as a namespace-scope constant, and
`SummedHeight` is the **left side** of `TestEqual(SummedHeight, ExpectedLockupHeight)`.
Deleting the loop gives `0` (test fails); writing `= 174.0f` gives `TestEqual(174, 174)` — the
"assert a literal" tautology the brief forbids.
**Fix:** the loop survives, moved into a `constexpr` IIFE so the sum stays *derived* and
becomes compile-time. Still 174, still compared against the independently-typed
`ExpectedLockupHeight`.

### ✅ C — FIXED: `TAutoConsoleVariable` has no `Get()` (1)

`GNLoadingScreen.cpp:1723` called `GNLoadingCVar::CVarReducedMotion.Get()`. `CVarReducedMotion`
is a `static TAutoConsoleVariable<int32>` **object** (`:49`); the class *is* the accessor.
**Fix:** `&GNLoadingCVar::CVarReducedMotion`. Typed as the concrete class on purpose: in a
normal build `TAutoConsoleVariable` derives from `FAutoConsoleObject`
(`Core/Public/HAL/IConsoleManager.h:1969`, the `#if !NO_CVARS` branch) — the
`IConsoleVariable`-derived definition at `:2134` is the **`NO_CVARS` variant**. Naming that
type compiles nowhere.

### ✅ C — FIXED: `UWorld::GetViewport()` does not exist (4)

`UWorld` exposes only `UGameViewportClient* GetGameViewport()` (`Engine/Classes/Engine/World.h:2810`).
**Fix:** `World->GetGameViewport()->GetViewportSize(FVector2D&)`
(`GameViewportClient.h:376`), with the 1280×720 fallback **pre-seeded** because that function
writes nothing when there is no viewport — `if (Viewport != NULL) { out.X = …; out.Y = …; }`
with no `else` (`GameViewportClient.cpp:1397-1404`). An unseeded `FVector2D` returns (0,0)
and `FMath::Fmod` below would divide by zero. Added `Engine/GameViewportClient.h`.

### ✅ C — FIXED: three more real enum/typing errors in `GNLoadingScreen.cpp`

- **`:1196`** `EProgressBarFillType::Left` — no such enumerator. Real list: `LeftToRight,
  RightToLeft, FillFromCenter, FillFromCenterHorizontal, FillFromCenterVertical,
  TopToBottom, BottomToTop` (`Slate/Public/Widgets/Notifications/SProgressBar.h:24-43`).
  **The adjacent comment was also false** — it claims "DEFAULT is Fill (ProgressBar.h:39)";
  there is no `Fill` enumerator and the default is `LeftToRight` (`SProgressBar.h:74`). Both
  the call and the comment are corrected; the call stays explicit so a future default change
  cannot move the bar unasked.
- **`:1272`** `ESlateSizeRule::Auto` — the enumerators are `Automatic` and `Fill`
  (`UMG/Public/Components/SlateWrapperTypes.h:113-122`). **In 5.8 `SlateChildSize` has moved
  out of `SlateCore` into UMG** — `Runtime/SlateCore/Public/Layout/SlateChildSize.h` does not
  exist any more, so any citation of that path is stale.
- **`:1073`** lambda took `UTextBlock*&` but is handed `TObjectPtr<UTextBlock>` members
  (3 errors at `:1104`, `:1115`, `:1127`). A `TObjectPtr` will not bind to a raw-pointer
  reference. **Fix:** the parameter is now `TObjectPtr<UTextBlock>&` — the exact type of the
  members it is given.

### ✅ C — FIXED: shadowing and a doubled qualifier (2)

- `:1793` `const const bool bAnimate` → `C4114`.
- `:1796` and `:1925` declared a local `Slot`, which **hides** `UWidget::Slot`
  (`TObjectPtr<UPanelSlot> Slot`, `Widget.h:264`) — `C4458`, an error here because UE compiles
  shadowing as one. Renamed to `RainSlot` at both sites (and in the comment that named it).

---

## 2. RUNTIME: 19 FAILURES, ATTRIBUTED, THEN FIXED → 8

First green build ran the suite for the first time: `testrun_wave_aaa.log` →
**Found 129, 129 completed, 110 Success, 19 Fail**.

Attribution was read from the log's own `BeginEvents`/`EndEvents` wrappers, not from
backward scanning (which mis-attributes — the controller interleaves event blocks).

### ✅ FIXED (11 tests): a null `SetUserFocus` raised an Error — **14 tests**

One message, `PIE: Error: PlayerController <Russian> GNMenuRowButton`, appeared inside the
event block of 14 `Menu.Widget` tests, each of which passed **every assertion**. Any
Error-severity log inside an automation window fails the test.

**Root cause, engine-verified:** `UWidget::SetUserFocus(APlayerController*)`
(`Components/Widget.cpp:703-710`) does not quietly no-op on a null controller — it raises

```cpp
FMessageLog("PIE").Error()->AddToken(FTextToken::Create(LOCTEXT("NoPlayerControllerToFocus",
  "The PlayerController is not a valid local player so it can't focus on ")))
  ->AddToken(FUObjectToken::Create(this));
```

Three details that all had to be true before I believed it: the `PIE` "category" is an
**FMessageLog**, not a `UE_LOG` category (no such category exists in the engine — I searched);
the text is an **LOCTEXT**, which is why it arrives in **Russian** on this machine's editor
locale and is mojibake in the log; the `FUObjectToken` is why the line ends in the focused
widget's name.

`GNMenuWidget.cpp:2117` called `RowButton->SetUserFocus(GetOwningPlayer())` with a comment
asserting it "does nothing there and says nothing, which is correct". **That comment was
false and it is the bug.** `GNMenuWidget.cpp` is a file I own.
**Fix:** request focus only when there is a controller. Selection state
(`SelectedRowIndex`) is unaffected, so `MenuSelectionStartsOnAPrimaryRow` still asserts it.

### ✅ FIXED (2 tests): a staggered row could never fully arrive — **product defect**

`EntranceArrivesAndIsReversible` failed 7 assertions. Two independent causes, both mine:

**(a) Product.** `ApplyReveal` computed `RowReveal = Clamp(Reveal - Delay, 0, 1)` with
`Delay = Index * 0.035` and `Reveal ≤ 1`. So row 1 topped out at **0.965** and row 2 at
**0.930**, permanently — while the function's own comment promises "a row that has finished
is fully opaque". Measured: row 0 `0.973652`, row 1 `0.938652`, row 2 `0.903652`; the
differences are exactly `RevealRowStagger`, the signature of a stuck offset. Those rows sat
permanently 3.5 %/7 % translucent and 0.42 px/0.84 px below their resting line — the menu
never finished arriving, which is the soft-lock shape the file exists to prevent.
**Why the product and not the expectation:** the expectation is the comment, and accepting
`1 - Index*0.035` as "arrived" would enshrine a permanent opacity deficit as correct.
**Fix:** normalise by the window remaining after the delay —
`Clamp((Reveal - Delay) / Max(1 - Delay, UE_KINDA_SMALL_NUMBER), 0, 1)` — so the stagger is a
start offset rather than a ceiling. The stagger assertion still passes: at any `Reveal < 1`
the lower rows are still proportionally behind.

**(b) Expectation, and this one was wrong.** The test settled the entrance with a **fixed
0.8 s** and then demanded exactly `1.0`. That is a unit error: `RevealInRate = 1/0.22` is
documented (`GNMenuWidget.h:697-699`) as *"Seconds for a 0->1 entrance to be 63% of the way"* —
a time **constant**, not a duration. 0.8 s is 3.6 constants ≈ 97.4 %; crossing `1-1e-4`
needs ~9.2 constants ≈ 2.03 s. Two adjacent lines in the same test disagreed about whether
0.8 s was arrival (`> 0.9f` passed, `== 1.0` failed), which is the tell that the **duration**
was the bug. **Fix:** the test now drives the curve to convergence in a bounded loop,
against a derived target of **1e-6** — not 1e-8, because float32 cannot represent a number
closer to 1.0 than 5.96e-8 (2⁻²⁴) and a tighter target would be unreachable; and not 1e-4,
because the travel assertion is in **pixels** (`(1-RowReveal) × 12`), so a 1e-4 opacity error
is 1.2e-3 px and fails a 1e-4 px tolerance. Applied at **all three** settle points — the
second and third used the same fixed 0.8 s and would have failed the same way.

### 🟡 NOT FIXED (8 tests) — see §4

---

## 3. FINAL MEASURED RESULT

```
Build : _staging/b14_wave_fixed.log   0 errors, 0 warnings, Result: Succeeded, exit 0
Test  : _staging/testrun_wave_ccc.log
        Found 129 automation tests based on 'GrandpaNight+NightWithGrandpa'
        129 completed, 121 Success, 8 Fail
        **** TEST COMPLETE. EXIT CODE: -1 ****   (process exit 255)
```

**The `Found N` count is 129, not the lanes' predicted 105/116 and not the old baseline
100.** It is the engine's own count, read from this session's log. 129 tests *completed* =
none were silently skipped, so both roots (`GrandpaNight.*` and `NightWithGrandpa.*`) ran.

Progression, all measured: 49 errors → 0 errors → **110/129** → **120/129** → **121/129**.

⛔ **The suite is NOT green. Exit code is non-zero and 8 tests fail.**

---

## 4. THE 8 REMAINING FAILURES — measured, with what each needs

None is a compile error. Each is a product/test disagreement inside a lane's own new
feature, where the honest fix is a design decision I should not take unilaterally.

| # | Test | Measured assertion | What it needs |
|---|---|---|---|
| 1 | `Menu.Widget.SpacingIsOnAFourPixelModule` | `'every BETWEEN-element spacing is a whole number of 4px steps'` was 0, **16 spacing values** are not multiples of 4 | Product: reconcile `GNMenuLayout` gaps against the 4 px module, or state which gaps are deliberately off-module. **Do not** weaken the check. |
| 2 | `Menu.Widget.SettingsPageEnumeratesEveryRow` | `'every scalar row the model knows is on the page by name'` 3 vs **0**; all three HDR rows **missing**; `'the last row says Back'` was `"?????"` (**Russian**) | Product: `ShowPage(Settings)` is not emitting the scalar rows. The Russian "Back" means `ResolveLanguage()` returned Russian on this fixture — the global `GNMenuLoc` override is not set by this test, so either it leaks from an earlier test or the voice subsystem's language is the default. **Both halves are real and they interact.** |
| 3 | `Menu.Widget.SelectionStartsOnAPrimaryRow` | `'the pause menu starts on its first row too'` 0 vs **2** | Product policy: `ShowPage` carries `SelectedRowIndex` across pages. Decide whether selection should re-arm per page, then make the test and the product agree. |
| 4 | `Loading.Widget.LayoutSurvivesEveryViewport` | `'the declared height has headroom over the rows'` **174 vs 174** | The test asserts headroom exists; the product has **exactly 0 %**. Its comment claims "this leaves 20 % headroom" — measured false. Either raise `GNLoadingPrivate::ColumnHeight` (layout change, affects `LaysOutTheCanvas`) or drop the headroom claim and say the lockup is an exact fit. **Design call for the loading lane.** |
| 5 | `Loading.Widget.MakesNoNumberWithoutASource` | `'and the value a bar would render is still zero'` 0 vs **0.8** | **This one is the most alarming and I could not clear it.** The file's header calls this class "THE LIAR" and states the bar must never show a number without a real source — and it reads 0.8. Given `HoldsAtCompletion` passes and the "no number without a source" test otherwise passes, this looks like a **stale value surviving a state change**, which is the exact defect the file was written to catch. **Priority: highest of the eight.** |
| 6 | `Loading.Widget.ReducedMotionStopsTheAtmosphere` | `'reduced motion hides the atmosphere rather than removing it'` false | Product or expectation. `ApplyAtmosphere` early-returns when `RainSlots.Num() == 0`, which a `NewObject` screen without `Initialize()` will hit — so the test may be exercising a path that never builds the rain. Needs the loading lane's intent on the no-`Initialize()` path. |
| 7 | `Loading.Widget.IsSafeWhenNothingCallsIt` | `'the streaming status line shows the engine's percentage (it reads "Loading")'` false | Product: the streaming status sentence does not carry the engine's percentage. Same family as #5. |
| 8 | `Menu.ButtonAnim.SpringsAreExactInDeltaTime` | `'a spring at its target with no velocity does not move'` 0.42 vs **0.447902** | `SpringStep` (`GNMenuButtonAnim.cpp:28-58`) is closed-form for ζ=1 and claims exactness. At value = target with v = 0 it must return the target unchanged: `Y = 0`, `B = 0`, so `NextY = 0`. Getting 0.447902 means the test's starting state is not "at target" — most likely a float-literal equality setup. **Verify before touching the integrator** — the product's closed form looks correct. |

---

## 5. HONEST LIMITS

- **`UNVERIFIED`:** I did not run the Shipping target; only `GrandpaNightEditor Win64 Development`.
- **`UNVERIFIED`:** the loading screen was never rendered. **6 render tests report
  `Success` under `-nullrhi` while measuring nothing** — they take the
  `CanRenderHere()` early-out, `AddInfo` a `SKIPPED:` line and `return true`. Measured,
  from the log's own `BeginEvents`/`EndEvents` blocks:

  ```
  NightWithGrandpa.Calibration.Widget.RendersThePatch
  NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast
  NightWithGrandpa.Menu.Widget.MainHoverRendersTheAnimatedState
  NightWithGrandpa.Menu.Widget.PausePageRenders
  NightWithGrandpa.Menu.Widget.RendersPixels
  NightWithGrandpa.Menu.Widget.SettingsRenders
  ```

  So "121 Success" is **121 that did not fail**, not 121 that verified a thing — and no
  **pixel** claim in this project can come from this run. Three of the six say so in their
  own skip text; the other three do not. The §4.1 render gate is untouched by this lane and
  still needs a real capture with RHI up. **This is the project's own false-green shape and
  it is currently invisible in the count.**
- **I did not fix the 8 failures above.** Reporting 121/129 as done would be reporting
  partial work as done.
- **I changed no file outside my ownership.** Verified with `git status --porcelain --
  Source/GrandpaNight/`: the only modified paths are the 10 in my brief's list plus the
  untracked `Tests/GNMenuButtonAnimTests.cpp`. `GNMenuStyle.*` and `GNMenuButtonAnim.*` show
  as modified but were **already** modified when I arrived (both were in the session's first
  `git status`); **I made no edit to either.**
- **No commit, no checkout, no reset, no stash.** `Config/**`, `BP_Threat.uasset`, every
  `.umap` and the four art-pass scripts are untouched.