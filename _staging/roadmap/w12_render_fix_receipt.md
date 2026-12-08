# W12 — the two real RHI render failures, fixed and proven

2026-12-07. Lane: render-fix (BUILD + AUTOMATION slot). Mission: make
`NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast` and
`NightWithGrandpa.Menu.Widget.RendersPixels` green **without lying**, with sabotage proof, and leave fresh
PNGs for the orchestrator's render gate.

## 0. Final state (every number from this session's own commands)

| Gate | Result | Receipt |
|---|---|---|
| Precondition: free virtual memory ≥ 6 GB | **14,636,760 KB** free | `Get-CimInstance Win32_OperatingSystem` |
| clang-tidy lint gate | **PASS, 0 findings** | `_staging/lint/lint_report.txt` GeneratedUtc `2026-12-07T17:21:22Z` |
| Editor Development build | **`Result: Succeeded`** | `_staging/w12_final_build.log` |
| RHI automation suite | **309 found / 308 Success / 1 Fail / MISSING 0** | `_staging/testrun_renderfix3_rhi.log.copy`; wrapper `_staging/w12_final_suite.log` |

The single red is the **by-design** `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`
(its own message says so; untouched by this lane). Both target tests are **Success** in the final run.

Roster arithmetic: the run's own `Test Completed` lines — 309 `Result={Success}` + 1 `Result={Fail}` = 309 found,
0 `Result={None}`, MISSING 0. `render: 10` is the RHI-only roster (absent under `-nullrhi`, not skipped).
The previous receipt of record was 294; the +15 are other lanes' tests on this working tree — this lane's diff adds
**zero** `IMPLEMENT_SIMPLE_AUTOMATION_TEST` / `IMPLEMENT_COMPLEX_AUTOMATION_TEST` lines (verified by grepping the diff).
`-nullrhi` was not re-run: the lead's gate was RHI, and the two fixed tests are RHI-only.

Pre-fix baseline for both failures: `_staging/testrun_rhi_w9_rhi.log.copy` — loading `:6230`/`:7991`/`:8237` region,
menu `:7991`. Post-fix measurements below are from `testrun_renderfix3_rhi.log.copy`.

## 1. The loading screen

### 1.1 The pool's brightness is now measured, and the comment is true (product edit)

`Source/GrandpaNight/GNLoadingScreen.cpp:161-176` (comment) and `:177` (value).

The declaration claimed the pool centre measured **2.44:1** while the render measured **1.72:1**
(`testrun_rhi_w9_rhi.log:8002-8004`). The RGB had been derived as `0.0104 / 0.276` on a linearity assumption this
camera does not obey. The fix is empirical, from the same camera that produced the measurement:

| Authored RGB | measured pool peak |
|---|---|
| `0.0378/0.0335/0.0287` (old) | **1.72:1** (`testrun_rhi_w9_rhi.log`) |
| × 2.2 = `0.0832/0.0737/0.0631` | **2.07:1** (`testrun_renderfix_rhi.log.copy:7943`) |
| × 4.13 = `0.1561/0.1384/0.1185` (**final**) | **2.50:1** (`testrun_renderfix3_rhi.log.copy:7948`) |

Two measured points show the read-back is **sub-linear** (decoded luminance ≈ λ^0.4, not λ); fitting them and solving
for 2.44 gives ×4.13, which measured **2.50:1** — inside the asserted 2.40..3.00 band and 0.06 above the 2.44 target,
i.e. within the 0.1 tolerance the brief allowed. The outermost ring now measures 1.07:1, so the falloff's other end is
in the log too. The pool keeps its seven-ring design; only its colour moved. The comment states the measured truth and
names the log line that pins it.

**New assertion** so the comment can never drift from the frame again: `GNLoadingScreenTests.cpp:2424` —
`the light pool is bright enough to be seen as a wash - %.2f:1 … need 2.40:1 (and under the 3.00:1 slab threshold)`.

### 1.2 The one-cluster rule is replaced by a rect-scoped rule (test edit)

`GNLoadingScreenTests.cpp:400-419` (`FCluster::OutsideExemptCount`), `:432-475` (rect-aware `MeasureContrast`,
index-derived X/Y), `:2217-2233` (the rect comes from `GNLoadingPoolRect(DrawW, DrawH)`, inflated 2 px — no coordinate
is typed), `:2248-2429` (rule + assertions).

Why it had to go: "exactly ONE significant sub-floor cluster, ≥ 50,000 px" was written against a **flat** pool. The
seven-step alpha ladder necessarily spans several luminance buckets, so a correct render produces several sub-floor
clusters and the rule was red on a correct frame (w9: 28,842 px @1.72, 39,560 @1.48, 55,068 @1.23). Sabotage arm 4
below re-measures the old rule against the *new* pool: **7 clusters, largest 33,420 px**.

The replacement is spatial and total, against the product's own rect:

- **(a)** `:2397` — the pool's peak *inside* `GNLoadingPoolRect` stays **< 3.0:1** (measured 2.50).
- **(b)** `:2405` — ≥ 50,000 px above the backdrop and below the floor inside the rect (measured **156,400** of the
  rect's 156,400 authored px — the full rect, because every ring now reads warm).
- **(c)** `:2414` — **no** significant sub-floor cluster lies entirely outside the rect (measured 0).

The walk that feeds (a)/(b) keeps only **warm** pixels (`R ≥ G ≥ B`), because the pool is authored sodium-warm and the
rain is authored cool; without the guard a rain streak crossing the rect would read as the pool's brightness.

**A false green was deleted, not weakened.** The old "the light pool is drawn" block counted sRGB R 141..199 *anywhere*:
1,820 px in w9, contributed almost entirely by the 24 px divider and the bar overline (the pool's own pixels measure
39..74 through this camera). It is replaced by (b), which cannot pass without ≥ 50,000 pool pixels inside the product's
own rect.

### 1.3 The rain is measured where it actually is (test edit)

`GNLoadingScreenTests.cpp:2494-2583` (counting + assertion), `:2585-2648` (negative control).

The old band (sRGB 75..140) never contained the rain: this camera applies the renderer's gamma lift on top of the sRGB
encode, so the three authored depths render as **(160,164,170) / (174,179,185) / (190,194,200)**. The old band was
filled by the pool and text antialias — w9 counted 1,462 px in it and **zero** above row 396 → it would have passed with
every streak deleted. The new rule counts each depth in its own measured window, in the rows **above the pool rect's own
top edge** (row 130 from `GNLoadingPoolRect`; the lockup starts at row 452), needs ≥ 100 px per depth, and applies a
cool-grey guard.

Measured on the final run (`testrun_renderfix3_rhi.log.copy:7949-7950`):

```
loading: rain above the light pool (rows 0..130 ...) - far 250 px in sRGB R 152..167, mid 197 in 168..182, near 259 in 183..210; 706 total, need 100 per depth
loading: rain negative control - hid 15 streak boxes, re-rendered: far 0 px, mid 0, near 0 above the pool (the rule needs 100 each)
```

**The negative control needed no product seam.** `UWidget::SetVisibility(Collapsed)` propagates to the live Slate
widget, so the test collapses the 15 `GNLoadingRainBox%d` widgets through `UWidgetTree::FindWidget`, re-renders to
`Saved/shots/gn_loading_screen_rain_hidden.png`, and asserts the same rule now fails. It also hard-fails if the streak
names cannot be found (a rename breaks the control loudly, not silently).

## 2. The menu accent

`GNMenuWidgetRenderTests.cpp:310-316` / `:371-392` (helper hands the drawn root back), `:530-533` (the test holds it),
`:685-860` (comment, diagnostic, Spacing-derived sample, relational assertion).

**The 0x0 was a lifetime bug, not a product bug.** `UWidget` caches its Slate widget in a `TWeakPtr`
(`Widget.cpp:999`/`:1023`) and `FWidgetRenderer` keeps no reference after `DrawWidget`. Passing it a temporary
`TSharedRef` let the whole tree die at helper return, after which `GetCachedWidget()` is null and `GetCachedGeometry()`
reports `SNullWidget`'s `(0,0 0x0)`. With the root held alive, the same call returns the **real** geometry —
`(72.0,232.2 3.0x56.0)`, against a measured bar at x=72..74, y=232..287 (`testrun_renderfix3_rhi.log.copy:8194-8195`).

The pixel claim no longer depends on widget geometry: X comes from `GNMenuLayout::Spacing()` (the same table the row
builds its padding from) — bar centre column `BackdropX + (AccentWidth-1)/2` = 73, slab sample `+AccentWidth+4` = 80 —
and Y from the midpoint of the longest redder-than-blue vertical run at that column. The assertion stays relational:

```
accent bar from the layout: x 73 ..., y 259 (midpoint of a 56 px run). Bar #1F1112, R-B = 13; slab at x=80 #0C0D10, R-B = -4
```

The cached geometry is demoted to a **diagnostic** that fails only when the resolved border's cached Slate widget is
absent from the tree the renderer actually drew (recursive `GetChildren()` walk of the held root) — a fact about the
instrument, with a message that says so. No product menu code changed.

## 3. Sabotage arms — each fix reverted in isolation, rebuilt, re-run

Every arm was applied alone to the green tree, built, and run through the same RHI suite. Logs are named per arm.

| Arm | Reverted | Result | Exact failing assertion (from that run's log) |
|---|---|---|---|
| 1 | pool colour → the old RGB | 307 Success / **2 Fail** | `testrun_sab1_rhi.log.copy:7952-7953`: `loading: pool peak 1.63:1 …` then `Expected 'the light pool is bright enough to be seen as a wash - 1.63:1 at its brightest point inside its rect, need 2.40:1 …' to be true. [GNLoadingScreenTests.cpp(2423)]` |
| 2 | rain windows → the old 75..140 band | 307 / **2** | `testrun_sab2_rhi.log.copy:7942-7943`: `loading: rain above the light pool … far 0 px … mid 0 … near 0 …` then `Expected 'all three rain depths are drawn above the light pool - far 0 px, mid 0, near 0 (need 100 each) …' to be true. [GNLoadingScreenTests.cpp(2569)]` |
| 3 | root handed back → none (the pre-fix lifetime) | 307 / **2** | `testrun_sab3_rhi.log.copy:8191-8192`: `accent probe: walked 0 widgets … cached SWidget NULL … geometry (0.0,0.0 0.0x0.0)` then `Expected 'the accent probe resolved a border whose cached SWidget is present in the painted tree …' to be true. [GNMenuWidgetRenderTests.cpp(831)]` |
| 4 | new pool rule → the old one-cluster rule | 307 / **2** | `testrun_sab4_rhi.log.copy:7943`: `Expected '… (OLD RULE): 7 sub-floor cluster(s), largest 33420 px (pool floor 50000 px), peak 2.68:1 …' to be true. [GNLoadingScreenTests.cpp(2417)]` |

Every arm restored before the next; the final tree contains no sabotage marker (`grep SABOTAGE` over the three files:
0 hits). Arm 4 is also the proof that the old rule was a **stale test**, not a product defect: the correct, brighter
pool yields seven sub-floor clusters, not one.

## 4. Evidence for the render gate (fresh, mtime 2026-12-07 22:28 local — after the final suite started)

| File | Bytes | Source |
|---|---|---|
| `_staging/roadmap/w12_loading.png` | 34,557 | `Saved/shots/gn_loading_screen.png` |
| `_staging/roadmap/w12_loading_rain_hidden.png` | 34,260 | the **negative-control** frame, rain collapsed |
| `_staging/roadmap/w12_menu.png` | 40,600 | `Saved/shots/gn_menu_main.png` |
| `_staging/roadmap/w12_settings.png` | 84,686 | `Saved/shots/gn_settings.png` |
| `_staging/roadmap/w12_settings_full.png` | 243,122 | `Saved/shots/gn_settings_full.png` |

Not evaluated here — the orchestrator's native-vision gate is the judge.

## 5. Cross-lane edits (outside my file ownership; each was a hard build blocker)

Both are worktree files owned by other lanes, and both stopped Gate 2 for **any** lane, not just this one. Named here
with their exact reason so the owner can review them as one-line diffs.

1. **`Source/GrandpaNight/GNAudioPlayMap.h:151`** (w14 voice-trigger lane, uncommitted). The doc comment for
   `FGNLevelCueRow` contained `GetCurrentLevelName(this, /*bRemovePrefixString*/ true)`. C++ block comments do not
   nest: the inner `*/` **closed the outer `/**`**, leaving ` true),` as live code at file scope. Evidence: 12 of the 13
   lint findings were this one line (`'/*' within block comment` at 151:48, `expected unqualified-id` at 151:72, then
   the PROLOG cascade) — and MSVC ends a comment at the first `*/` identically, so UBT could not have built either.
   Fixed to prose (`… (this, true) with bRemovePrefixString at its default,`); meaning preserved, no code touched.
2. **`Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp:125`** — added `#include "UObject/Package.h"`.
   `NewObject<UAudioComponent>(GetTransientPackage())` at `:3752` needs the complete `UPackage` for the derived-to-base
   conversion; MSVC's **unity** blob had it from a neighbouring TU, clang-tidy compiles this TU alone and rejected the
   call (`cannot convert argument of incomplete type 'UPackage *'`). Same latent-unity-dependency species the file
   already records for `GNGameTypes.h`. One include, no behaviour change.

**Process finding, worth the orchestrator's attention:** `build-msvc.ps1` runs lint **before** UBT, and lint's
`UBT -Mode=GenerateClangDatabase` does **not** run UHT. After any header edit, the cached
`Intermediate/Build/.../GNAudioPlayMap.generated.h` still carried the old line ids (`_144_PROLOG`/`_147_GENERATED_BODY`
against a `UCLASS` now at line 170), so the first lint after a header change fails on stale-UHT ids that no source edit
can fix. Running UBT once (which regenerates UHT) cleared 12 of 13 findings in this session. A header edit therefore
needs a UBT run before the lint gate can pass — either document that, or have `lint.ps1` regenerate headers first.

## 6. Residual and UNVERIFIED

- **Rain motion in the real game.** The renderer never ticks, so the frames contain the **BuildTree** rain positions
  (all in rows 0..89). `NativeTick`'s `SetPosition` path is not exercised by this test and is not claimed.
- **Other viewports.** Every measurement is at 1280x720. The rules derive their coordinates from
  `GNLoadingPoolRect`/`GNLoadingLockupRect`, so they are viewport-portable by construction, but only 1280x720 is measured.
- **The pool's outer rings read cool at low coverage**, so the warm guard excludes them from (a)/(b) — those two
  assertions describe the warm core (156,400 px here), which is the region the centre claim is about. Deliberate;
  documented in the code.
- **A bucket-merge hole remains in (c).** It is cluster-based: a hypothetical faint element whose luminance lands in the
  SAME 1/64 bucket as a pool ring merges into that ring's cluster and is not flagged. Closing it needs per-region pixel
  accounting inside `MeasureCluster`; not done, and not claimed.
- **The dormant loading screen's production caller** is unchanged by this lane — these are render/contract fixes.
- **`-nullrhi` population** not re-run; only the RHI gate was required.
- **The accent Y-locate** depends on the bar being redder than blue at rest (R−B ≥ 6). If the palette's accent alpha is
  ever lowered past that, the locate step fails **loudly** with the measured run length — by design, not silently.

## 7. Files this lane touched

| File | What |
|---|---|
| `Source/GrandpaNight/GNLoadingScreen.cpp` | pool comment (`:161-176`) + value (`:177`) — nothing else |
| `Source/GrandpaNight/Tests/GNLoadingScreenTests.cpp` | rect-aware clustering, pool rule, rain windows + negative control, `Blueprint/WidgetTree.h` include |
| `Source/GrandpaNight/Tests/GNMenuWidgetRenderTests.cpp` | drawn-root lifetime, Spacing-derived accent sample, geometry demoted to a diagnostic |
| `Source/GrandpaNight/GNAudioPlayMap.h` | one comment line (cross-lane, build blocker) |
| `Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp` | one include (cross-lane, lint blocker) |
| `_staging/roadmap/w12_*.png`, this receipt | evidence |
