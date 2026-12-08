# W17 merged build + suite lane — receipt

**Status: LANE STOPPED AT STEP 1 — three times, on three different tree defects. None was a code
change by this lane.**

- **Attempt 1** (18:25): the lint gate's UHT parse failed on a `UFUNCTION` overload
  (`GNGameUserSettings.h:1892`). Routed to **w-ui2**; the owner fixed it.
- **Attempt 2** (18:49): UHT now **passes** and the compile database builds (**71 project
  translation units, all present**). The clang-tidy gate then exits **1 with 4 real findings** —
  3 in `Tests/GNNarrativeTests.cpp` (**w-narr**), 1 in `GNHudWidget.cpp` (**w-hud**). Routed.
  Per lint.ps1's exit codes this is *findings*, not a DB problem: `-SkipLint` was **not** used and
  must not be used to dodge it.
- **Attempt 3** (2026-12-08 19:14–19:29 local / 14:14–14:29 UTC): **the lint gate is green** — `LINT: PASS - 0 findings across 71
  translation units` (`_staging/w17_build_attempt3.log:9`), fresh DB. **UHT passes.** The MSVC compile then
  fails on **exactly one line**, a name collision in the wave-new HUD block:
  `GNHudWidget.cpp(991,26): error C4458: declaration of 'Visibility' hides class member` (`:117`).
  Routed to **w-hud**; its rename landed as `GroupVisibility`.
- **Attempt 4** (2026-12-08 19:44 onward): **Step 1 GREEN** — lint PASS 0/71
  (`_staging/w17_build_attempt4.log:9`), `Result: Succeeded` (`_staging/w17_build_attempt4.log:217`). **Step 2 ran: 351 found / 340
  Success / 11 Fail, MISSING 0**. **Ten of the eleven reds are real and routed** (w-hud 1,
  w-materials 1, w-physlib 6, w-ui2 1, w-narr 1 — table in §4); only the chase-geometry red is
  the carried-in by-design one. The lane stopped **before** the sabotage blocks because a
  red/green proof cannot be run against a non-green baseline.

**No commit was made by this lane.**

Date: 2026-12-08. Lane: merged build + suite (w17 wave). Attempt-1 logs are preserved as
`_staging/w17_build_attempt1.log` / `.err.log`; attempt-2 as `_staging/w17_build_attempt2.log` /
`.err.log` and `_staging/lint/lint_report_attempt2.txt` (the live `lint_report.txt` is rewritten by
every gate run); attempt-3 as `_staging/w17_build_attempt3.log` / `.err.log` and attempt-4 as
`_staging/w17_build_attempt4.log` / `.err.log`. The live `_staging/w17_build.log` always names the
newest attempt.

---

## 1. Preconditions, recorded

| Check | Result |
|---|---|
| `git rev-parse HEAD` | `58cd0f6fb774a03794477951b0c4a09c8dbfa683` (= expected `58cd0f6`) |
| `UnrealEditor.exe` alive | **No** — `tasklist //FI "IMAGENAME eq UnrealEditor.exe"` → "No tasks are running which match the specified criteria" |
| `UnrealEditor-Cmd.exe` / `cl.exe` alive | **No** — same command form, both empty, before and after the attempt |
| `git status --porcelain Source/` | **46 entries**: 38 `M` + 8 `??` — the whole w17 wave, uncommitted. Full list: `_staging/w17_source_status.txt` (reproduced in §7) |
| Baseline tree snapshot | `git diff > _staging/w17_tree_baseline.patch`, sha256 `1a3b4765f16a0373f1368f0c5c364f997979c2d384ef69a7c175a98e76ab90c7`; Source-only portion sha256 `f36e4980f176c371b8b091ad4cf3106600afb62ec10e1d0ddf44e5cb1f92e6ab` |

The w-narr comment-only pointer sweep (44 changed lines across 11 files) is part of this tree, as
the orchestrator stated; it was already present in the baseline snapshot (the sweep did **not**
land during this lane — see §6).

---

## 2. The build attempt — FAILED

Command (PowerShell 7, bounded, detached, log-polled):

```
pwsh -NoProfile -File .buildfix/build-msvc.ps1
  > _staging/w17_build.log  2> _staging/w17_build.err.log
```

The bash wrapper's own exit status came from the trailing `echo` and read 0 — **the build's real
status is the log's own line** `BUILD_EXIT=2` (`_staging/w17_build_attempt1.log:26`). Reading the wrapper
would have reported a passing build; reading the log reports what happened. (The gate's advisory
text at `:24` suggests "close the Unreal editor and retry" — the editor was **not** open; that
advice is a generic exit-2 message and not the cause. The cause is the UHT error at `:14`.)

The lint gate did what it is designed to do — it regenerated the stale compile database and failed
closed when UBT could not produce one:

| Where | Exact text |
|---|---|
| `_staging/w17_build_attempt1.log:3` | `LINT: generating compile database (compile database stale: E:\GNight\Source\GrandpaNight\GNVerbDriver.h is newer)` |
| `_staging/w17_build_attempt1.log:4` | `LINT: UBT -Mode=GenerateClangDatabase GrandpaNightEditor Win64 Development -Compiler=Clang` |
| `_staging/w17_build_attempt1.log:5` | `LINT GATE: compile database generation failed (exit 6) - FAIL CLOSED.` |
| `_staging/w17_build_attempt1.log:14` | `E:\GNight\Source\GrandpaNight\GNGameUserSettings.h(1892): Error: 'GetSubtitleScaleMultiplier' conflicts with 'Function /Script/GrandpaNight.GNGameUserSettings:GetSubtitleScaleMultiplier'` |
| `_staging/w17_build_attempt1.log:17` | `Result: Failed (OtherCompilationError)` |
| `_staging/w17_build_attempt1.log:24` | `BUILD BLOCKED: lint gate could not run (compile database unavailable) - close the Unreal editor and retry, or rerun with -SkipLint` |
| `_staging/w17_build_attempt1.log:25` | `lint exit code: 2; receipt: E:\GNight\_staging\lint\lint_report.txt` |
| `_staging/w17_build_attempt1.log:26` | `BUILD_EXIT=2` |
| `_staging/lint/db_generate.log:8` | the same UHT error line (the authoritative copy — the build log echoes the DB log's tail) |
| `_staging/lint/db_generate.log:11` | `Result: Failed (OtherCompilationError)` |

The lint receipt was rewritten by the gate to `Verdict: NO-DATABASE`, `ExitCode: 2`,
`Reason: compile database unavailable: compile database stale: …GNVerbDriver.h is newer`
(`_staging/lint/lint_report.txt`). **That is not a lint finding.** No clang-tidy pass ran over any
translation unit, so there is zero lint evidence for any w17 file either way.

The error is a **UHT** error, not an MSVC `Cxxxx` error: UHT runs before any C++ compile in every
target (Editor and Shipping alike), so the same error blocks every build mode. No compiler was
ever reached. `-SkipLint` would not change the outcome and was not attempted.

---

## 3. Root cause and routing

**Defect.** Two C++ overloads of the same name are both marked `UFUNCTION(BlueprintPure)` in the
same class. UHT does not support function overloading for reflected functions, and rejects the
second declaration.

Measured at the worktree:

- `Source/GrandpaNight/GNGameUserSettings.h:1888-1889` — the static, by-ordinal overload:
  `UFUNCTION(BlueprintPure, Category = "Interface")` / `static float GetSubtitleScaleMultiplier(EGN_SubtitleScale Scale);`
- `Source/GrandpaNight/GNGameUserSettings.h:1892-1893` — the convenience, current-value overload:
  `UFUNCTION(BlueprintPure, Category = "Interface")` / `float GetSubtitleScaleMultiplier() const { return GetSubtitleScaleMultiplier(SubtitleScale); }`

UHT named line **1892** (the second declaration) in the error above.

**This is the w17 wave's addition, not inherited.** `git diff HEAD -- Source/GrandpaNight/GNGameUserSettings.h`
shows every line of the subtitle-scale block — both declarations included — as `+` additions. The
block belongs to the **w-ui2** lane (`_staging/roadmap/w17_ui2_receipt.md` §3: "Persisted as
`UPROPERTY(Config) EGN_SubtitleScale SubtitleScale` … accessors `:1880-1893`").

**Route: w-ui2 — `Source/GrandpaNight/GNGameUserSettings.h`.**

**Why it was not caught upstream:** the ui2 lane was edit-only ("Not executed — no build this
lane", its receipt §4.2), and this conflict is invisible to every instrument except UHT.

**Caller inventory** (why either fix direction is safe to choose, owning lane's call):

- The no-arg overload is C++-only: `Source/GrandpaNight/GNSubtitleWidget.cpp:113`
  (`Settings->GetSubtitleScaleMultiplier()`).
- The static overload is called from `GNMenuWidget.cpp:1238`, `:1241`, `:1244`, `:1247`, `:1359`;
  `GNGameUserSettings.cpp:3927`; and `Tests/GNMenuWidgetTests.cpp:5489-5500`.
- No Blueprint asset calls either name (grep: zero `.uasset` references).

**Minimal fix, suggested not applied:** drop `UFUNCTION` from the `:1892` overload and leave it a
plain C++ member — the file already sets that precedent three lines below at `:1907-1909`
("Plain C++ rather than a UFUNCTION: UHT does not support a reference return type"). Renaming one
of the two is the alternative. **This lane did not edit it** — the brief reserves Source edits to
the owning lane / explicit orchestrator routing, and a build failure ends the lane.

**Is a second duplicate-UFUNCTION pair waiting behind this one?** Checked every modified and new
header:

- the only same-class duplicates are the `GetSubtitleScaleMultiplier` pair above;
- `EnsureTree` (`GNMenuWidget.h:457`, `:703`) and `GetBuiltWidgetCount` (`:439`, `:698`) are in
  **two different classes** (`UGNMenuRowWidget` :376, `UGNMenuWidget` :637) — legal;
- `SetHDROutput`'s apparent duplicate is a prose mention at `:1258`; one declaration, `:1210`;
- other repeated names in the changed headers (`ApplyGraphicsSettings`, `CaptureRebindKeyInternal`,
  …) are non-UFUNCTION C++ overloads.

**UNVERIFIED:** whether a second UHT or compile error lurks behind this one. UHT aborted at the
first conflict ("Unhandled 1 aggregate exceptions"); nothing further can be measured until the
owner fixes line 1892.

---

## 3b. Attempt 2 — UHT cleared; the lint gate blocks on 4 findings (superseded by §3c)

Attempt-2 status lines:

| Where | Exact text |
|---|---|
| `_staging/w17_build_attempt2.log:3` | `LINT: generating compile database (compile database stale: E:\GNight\Source\GrandpaNight\GNMenuSystem.h is newer)` |
| `:5` | `LINT: clang-tidy = C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\Llvm\x64\bin\clang-tidy.exe (LLVM version 19.1.5)` |
| `:6` | `LINT: 71 project translation units, all present in the compile database.` |
| `:9` | `LINT: FAIL - 4 finding(s) across 71 translation units.` |
| `:10` | `3  clang-analyzer-core.CallAndMessage` |
| `:11` | `1  clang-diagnostic-deprecated-declarations` |
| `:16` | `lint exit code: 1; receipt: E:\GNight\_staging\lint\lint_report.txt` |

The four gating findings, verbatim (`_staging/lint/lint_report_attempt2.txt:33-36`):

```
E:/GNight/Source/GrandpaNight/Tests/GNNarrativeTests.cpp:575:34: error [clang-analyzer-core.CallAndMessage] Called C++ object pointer is null
E:/GNight/Source/GrandpaNight/Tests/GNNarrativeTests.cpp:635:35: error [clang-analyzer-core.CallAndMessage] Called C++ object pointer is null
E:/GNight/Source/GrandpaNight/Tests/GNNarrativeTests.cpp:929:35: error [clang-analyzer-core.CallAndMessage] Called C++ object pointer is null
E:/GNight/Source/GrandpaNight/GNHudWidget.cpp:332:24: error [clang-diagnostic-deprecated-declarations] 'SetBrushSize' is deprecated: Deprecated. Use SetDesiredSizeOverride instead. - Please update your code to the new API before upgrading to the next release, otherwise your project will no longer compile.
```

**Route 1 — w-narr, `Source/GrandpaNight/Tests/GNNarrativeTests.cpp` (new file, `??`), 3 findings.**
All three are the same shape: a subsystem is fetched through `TestWorld.World->GetSubsystem<…>()`
(`UGNNoteSubsystem` at `:575`, `UGNVoiceSubsystem` + `UGNNoteSubsystem` at `:635`,
`UGNVoiceSubsystem` at `:929`) after the guard
`if (!TestTrue(*TestWorld.UnusableReason(), TestWorld.IsUsable())) { return SkipWithReason(…); }`.
`FScopedNarrativeWorld::IsUsable()` is what tests `World != nullptr`, but `TestTrue(…)` is an
out-of-line automation method, so the analyzer cannot propagate the guard through it and explores
a path where `TestWorld.World` is null at the `->`. **Diagnosis: analyzer limitation rather than a
live null dereference — but the gate is hard and takes no exceptions.** An explicit
`if (TestWorld.World == nullptr) { return …; }` before the `GetSubsystem` calls satisfies the
analyzer and the reader; the owner chooses the mechanism.

**Route 2 — w-hud, `Source/GrandpaNight/GNHudWidget.cpp:332`, 1 finding.** The line is a `+`
addition of this wave (`ListenVignetteImage->SetBrushSize(FVector2D(1920.0f, 1080.0f));`). Engine
source: `E:\fortnite\UE_5.9\Engine\Source\Runtime\UMG\Public\Components\Image.h:77-78` declares
`UE_DEPRECATED(5.0, "Deprecated. Use SetDesiredSizeOverride instead.") UMG_API void
SetBrushSize(FVector2D DesiredSize);` and `:81` declares the replacement
`SetDesiredSizeOverride(FVector2D DesiredSize)` — same argument type, so the call swap is the
expected fix unless the owner wants the semantics re-checked.

All four findings are wave-introduced: the previous gate PASS (`2026-12-08T06:23:32Z`) linted 61
TUs and neither of these files' new lines existed then; attempt 2 lints **71**.

**What attempt 2 did NOT reach:** the UBT compile and link — the lint gate blocks before them.
The tree's C++ compile status beyond UHT is therefore still **UNVERIFIED**; a compile or link
error may still sit behind these four findings.

---

## 3c. Attempt 3 — lint green, UHT green, ONE new MSVC error in the wave-new HUD block

Command unchanged (PowerShell 7, lint-gated, log-polled):
`pwsh -NoProfile -File .buildfix/build-msvc.ps1 > _staging/w17_build.log 2> _staging/w17_build.err.log`
(err log: 0 bytes). Exit code **6** = UBT `OtherCompilationError` (`build-msvc.ps1` ends
`exit $LASTEXITCODE`; Build.bat/UBT 6 = other compilation error). Attempt-3's logs are preserved
as `_staging/w17_build_attempt3.log` / `.err.log`; every citation in this section is to that copy.

**The lint gate PASSED — both attempt-2 routes are confirmed landed by the gate itself.**
Fresh DB was generated because `Tests/GNNarrativeTests.cpp` was newer:

| Line | Text |
|---|---|
| `_staging/w17_build_attempt3.log:3` | `LINT: generating compile database (compile database stale: E:\GNight\Source\GrandpaNight\Tests\GNNarrativeTests.cpp is newer)` |
| `:5` | `LINT: clang-tidy = C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\Llvm\x64\bin\clang-tidy.exe (LLVM version 19.1.5)` |
| `:6` | `LINT: 71 project translation units, all present in the compile database.` |
| `:9` | `LINT: PASS - 0 findings across 71 translation units.` |

`_staging/lint/lint_report.txt` (rewritten by this gate run) reads `GeneratedUtc:
2026-12-08T14:16:47.1917660Z`, `Verdict: PASS`, `ExitCode: 0`, `Findings: 0`,
`DbTimestampUtc: 2026-12-08T14:14:09.2717242Z`, `BrokenDb: False`, `FilesLinted: 71`,
`RunnerExitCode: 0`. **UHT passes** — the attempt-1 failure class is absent from the log.

**The compile then fails on exactly one line.** All 71 project TUs compiled (`[43/128]`–`[92/128]`),
and the whole log carries **one** error:

```
_staging/w17_build_attempt3.log:117
E:\GNight\Source\GrandpaNight\GNHudWidget.cpp(991,26): error C4458: declaration of 'Visibility' hides class member

_staging/w17_build_attempt3.log:120-121
E:\fortnite\UE_5.9\Engine\Source\Runtime\UMG\Public\Components\Widget.h(440,19): note: see declaration of 'UWidget::Visibility'
	ESlateVisibility Visibility;
```

```
_staging/w17_build_attempt3.log:217
Result: Failed (OtherCompilationError)
```

No `UnrealEditor-GrandpaNight.dll` link action appears in the log — UBT stopped that module
(`UBA local executor: 707.76 s`).

**Root cause, measured.** The offending statement is inside the wave-new
`UGNHudWidget::UpdateListenVignette` (`GNHudWidget.cpp:977-1004`):

```cpp
991		const ESlateVisibility Visibility = bVisible
992			? ESlateVisibility::HitTestInvisible
993			: ESlateVisibility::Collapsed;
995		if (ListenVignetteImage) { ListenVignetteImage->SetVisibility(Visibility); }
996		if (LetterboxTop)        { LetterboxTop->SetVisibility(Visibility); }
997		if (LetterboxBottom)     { LetterboxBottom->SetVisibility(Visibility); }
998		if (ListenRingImage)     { ListenRingImage->SetVisibility(Visibility); }
```

`UGNHudWidget` is `class GRANDPANIGHT_API UGNHudWidget : public UUserWidget`
(`GNHudWidget.h:151`; UUserWidget → UWidget), so the local shadows the inherited
`UWidget::Visibility` UPROPERTY (`Widget.h:440`). UE's MSVC toolchain promotes **C4458 to an
error** — measured on this build's own flag set:
`Intermediate/Build/Win64/x64/UnrealEditor/Development/GrandpaNight/GrandpaNight.Shared.rsp:39`
carries `/we4458` — which is also why a green clang-tidy gate cannot see it: `/we4458` is an
MSVC warning promotion, not a clang-tidy diagnostic. **Wave-introduced, first compile of this block** — `git diff -U0` on the file carries
`+void UGNHudWidget::UpdateListenVignette` and `+		const ESlateVisibility Visibility = bVisible`
as additions; attempt 2 never reached the compiler, so this line had never been built.

**Route 3 — w-hud, `Source/GrandpaNight/GNHudWidget.cpp:991` (and uses `:995-998`), 1 error.**
The fix is mechanical and semantic-free: rename the local (e.g. `NewVisibility`) at `:991` and its
four uses, or inline the ternary into the four `SetVisibility` calls. Nothing else in the log
needs touching.

**What attempt 3 did NOT reach:** the module link, the Editor binary, the `-nullrhi` suite, the
sabotage batches, the RHI suite — same stop rule as attempts 1 and 2.

**The tree was not touched by this lane.** `_staging/w17_tree_baseline3.patch` (taken at attempt-3
start) vs `_staging/w17_tree_after3.patch` (taken after the build): same file set, and the only
content delta is `_staging/lint/lint_report.txt` (rewritten by the gate). The **Source portion of
both patches hashes identically**: sha256
`46b3dd8f73a6dba8c320d29cea12bf8f3e6e08b780d30c799472faa3eb0d7f03`. `git status --porcelain
Source/` still lists **46** entries.

---

## 4. Attempt 4 — Step 1 GREEN, Step 2 run: 351 found / 340 Success / 11 Fail, MISSING 0. Ten reds are real and routed; Steps 3–4 NOT RUN

Attempt-4 build (`_staging/w17_build_attempt4.log`, after the w-hud rename verified on disk at
`GNHudWidget.cpp:991` `GroupVisibility`, uses `:995-998`):

```
:9    LINT: PASS - 0 findings across 71 translation units.
:217  Result: Succeeded
```

Incremental UBA time 85.28 s. Suite launched with the canonical runner:
`pwsh -NoProfile -File _staging/run_suite.ps1 -Tag w17` → runner log
`_staging/w17_suite_nullrhi_runner.log`, engine log copy `_staging/testrun_w17_nullrhi.log.copy`
(8 412 lines). Banner and arithmetic, from the copy's own lines:

```
_staging/testrun_w17_nullrhi.log.copy:2840
[...]LogAutomationCommandLine: Display: Found 351 automation tests based on 'GrandpaNight+NightWithGrandpa'

runner VERDICT (`_staging/w17_suite_nullrhi_runner.log:28-31`, `:39`, `:41`):
  found       : 351          (:28)
  verdict     : 351   (Success 340 + Fail 11)   (:29)
  no verdict  : 0
  MISSING     : 0            (:31)
  STATE       : COMPLETE-FAILED / EXITCODE 1    (:39)
```

**351 = 340 + 11 exactly, MISSING 0** — the roster count matches the wave arithmetic (+49 over
the 302 baseline: +45 planned plus w-ui2's 4). **Ten of the eleven reds are NOT the carried-in
by-design one.** The sabotage blocks (Steps 3–4) were **not** started: a red/green sabotage proof
against a baseline with ten unexplained reds cannot distinguish a recipe's failure from a
pre-existing one, and every "restore → confirm green" step would fail for reasons unrelated to the
recipe.

| # | Red (copy line) | Message (copy line) | Diagnosis → route |
|---|---|---|---|
| 1 | `:4485` `GrandpaNight.Hud.Battery.GaugeHidesOnlyAtFullWithTheLightOff` | `:4487` `Expected 'one fraction below full shows it even with the light off' to be true. [GNHudWidgetTests.cpp(771)]` | **w-hud.** Test calls `ShouldShowBatteryGauge(false, 0.999f)` and expects TRUE; product `GNHudWidget.cpp:913` is `return Normalized < 0.999f;`, so `0.999f < 0.999f` = FALSE. The test's "one fraction below full" input sits ON the product's threshold, and the product's own comment says "anything short of full shows the gauge". Product/test boundary disagreement — owner picks the side. |
| 2 | `:4801` `GrandpaNight.PhysicalMaterial.MoreThanOneSurfaceIsResolvable` | `:4808` `/Game/Art/Home/SM_Home_Ground resolves to ordinal 0, expected 1 (EGNSurfaceSlot::WetConcrete) -- 1 distinct ordinal(s) across 1 slot(s)...`; `:4809` `Expected 'every censused mesh resolves to its own authored ordinal' to be 0, but it was 1. [GNPhysicalMaterialTests.cpp(486)]` | **w-materials.** The w17 ingest repointed 47 meshes; `SM_Home_Ground` now resolves to `SurfaceType_Default` instead of `WetConcrete`. The other three censused meshes pass (`SM_Ground_Park_Geo`, `SM_FactoryFloor_v2`, `SM_Tower_Ground` all `[WetConcrete]`). One mesh's material lost its physical-surface assignment. |
| 3 | `:4854` `GrandpaNight.PhysicsAsset.ApplyBodyTable.CreateWithoutParentIsRefused` | product logged exactly the expected failure at `:4853` `[GNPhysAsset] APPLY failures: create_without_parent:neck` (and `bodies=1`, matching the test's `BodyCount==1`), yet the test completed Fail with **no** `Expected` line | **w-physlib (test harness).** The five refusal-path tests (#3–#7) emit their expected failure via `UE_LOG(LogGNPhysicsAsset, Error, ...)`; UE automation counts an **Error-level log emitted during a test** as a test failure unless the test suppresses it. All five have their own assertions satisfied and still go red — the shape of a missing expected-error guard, not a product defect. |
| 4 | `:4864` `…ApplyBodyTable.CreateWithoutPreviewMeshFailsLoudly` | `:4863` `[GNPhysAsset] APPLY failures: shape_failed:neck(empty_body_and_no_preview_mesh_for_frame)`; no `Expected` line | **w-physlib**, same expected-error-log shape as #3. |
| 5 | `:4874` `…ApplyBodyTable.MissingRequiredBodyFails` | `:4873` `[GNPhysAsset] APPLY failures: missing_required_body:pelvis`; no `Expected` line | **w-physlib**, same shape. |
| 6 | `:4896` `…ApplyBodyTable.RefusesUnknownGeometryComposition` | `:4895` `[GNPhysAsset] APPLY failures: shape_failed:pelvis(no_single_generated_sphyl(kinds=sphyl=2 count=2); …)`; no `Expected` line | **w-physlib**, same shape. |
| 7 | `:4913` `…ApplyBodyTable.UnexpectedBodyFails` | `:4912` `[GNPhysAsset] APPLY failures: unexpected_body:jaw`; no `Expected` line | **w-physlib**, same shape. |
| 8 | `:4933` `GrandpaNight.PhysicsAsset.EnsureBodyForBone.Dedupes` | `:4935` `Expected 'the first call creates the body' to be 1, but it was 0. [GNPhysicsAssetLibraryTests.cpp(600)]` | **w-physlib (product).** This one IS a real assertion failure: `EnsureBodyForBone(Asset, "neck")` reported `bPassed` true (its assertion did not fail) but `CreatedCount == 0` — the create path did not create the body. |
| 9 | `:5716` `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` | `:5718` `CONTRACT NOT EXERCISED - this test is RED on purpose…` | **BY DESIGN — carried in.** The only legitimate red, identical in shape to every earlier receipt. |
| 10 | `:7758` `NightWithGrandpa.Menu.Widget.RebindAppliesInPlaceAndKeepsModifiers` | `:7760` `Expected 'an unmodified verb writes nothing' to be 0, but it was 1. [GNMenuWidgetTests.cpp(5453)]` | **w-ui2 (test sequencing).** The step resets `Bindings[0].Keys` to `F` and expects a no-op, but the SAME function previously remapped the live context `F→G` (its own assertions at `:5429-5431` prove it). The binding now asks for `F` against a context holding `G`, so writing 1 change is correct product behaviour. The world-init case the comment claims needs a FRESH context. |
| 11 | `:8038` `NightWithGrandpa.Narrative.NoteTable.GddPhrasesAreOnDiskAndInTheTable` | `:8040-8042` three × `Expected ''factory_workorder_19xx' quotes the GDD phrase '…' verbatim' to be true. [GNNarrativeTests.cpp(452)]` | **w-narr (test).** Not encoding — both files are BOM-less UTF-8 with byte-identical literals (measured). `ESearchCase::IgnoreCase` **cannot fold Cyrillic**: `FString::Find` → `TCString::Stristr` (`Misc/CString.h:833`) uses `TChar<WIDECHAR>::ToUpper`, whose own engine comment reads *"Only converts ASCII characters, same as CRT to[w]upper() with standard C locale"* (`Misc/Char.h:76-84`). Every table body starts with a capital («Проверил», «Грипп», «Внук») and every GDD phrase is lowercase mid-sentence — so all three fail while the GDD-side assertions pass. |

**What attempt 4 did NOT reach:** no sabotage recipe ran (0 of 50 — 0 red / 0 not-red / 50
not-run), and the RHI population was not launched. No commit was made by this lane.

---

## 5. Recipe inventory gathered for the next attempt (so it starts at the batches)

Every lane receipt was read; this is what it carries. Line numbers are the **receipts' own** and
must be re-measured at edit time (the ui2 receipt says so itself; the w-narr comment sweep moved
lines in 11 files).

| Lane receipt | Section | Count | Targets (as receipted) | Kind |
|---|---|---|---|---|
| `w17_gameplay_receipt.md` | §"Sabotage recipe A1" (:57), §"Sabotage recipes (8)" (:154) | **9** (A1, B1–B8) | `GrandpaNightGameMode.h:516` (80→60); `GNThreat.cpp:2039` (B1=B8, same line), `:1962`, `:1562`, `:1608`, `:1624`; `GrandpaNightGameMode.cpp:1108`, `:1095` | rebuild |
| `w17_hud_receipt.md` | §4 (:157) | **9** (R1–R9) | `GNHudWidget.cpp:913`, `:922`, `:936`, `:970`, `:1080`, `:1081`, `:91`, `:1162`, `:826` — all one file, disjoint lines | rebuild |
| `w17_diff_receipt.md` | §4 (:93) | **10** (S1–S10) | `GNDifficultyProfile.cpp` (S1, S3–S9), `GNDifficultyProfile.h` (S10), `GNThreat.h:103` (S2, product-side binding proof) | rebuild |
| `w17_ui2_receipt.md` | §4.2 (:241) | **4** (one per test; alternatives listed per test) | `GNMenuSystem.cpp:3533-3536` / `:3715` / `IsKeyboardRebindKey` / `:3776`; `GNSubtitleWidget.cpp:125`; `GNGameUserSettings.cpp:3905`; `GNMenuWidget.cpp:3092` / `:2317` / `:3071`; `GNMenuSystem.cpp:1285-1289` | rebuild |
| `w17_clothfix_receipt.md` | §"Sabotage recipes" (:156) | **7** (S1–S7) | `_staging/geo/GN_CloakCloth_sim.pin.json` lines `:27`, `:28`, `:32`, `:33`, `:73`, `:55-58`; S7 (`:41-44`) is the **must-stay-green** control | **data-side, no rebuild** |
| `w17_narr_receipt.md` | §5 table (:216) | **11** (one per test) | `GNNoteTable.cpp` bodies; `GNNoteSubsystem::MarkCollected` guard; `GNNoteActor.cpp:104`; `GNPhoneCallMap.cpp` (`ShouldFirePhoneBeat` zone gate, `IntroNotByWindow` at `:40`); `GNPhoneCallSubsystem.cpp:159/165` (`Fired.Add`), busy-lane `break`; `GNCharacter.cpp:349` (`GetInteractKey`) | rebuild |
| `w17_physlib_receipt.md` | — | **0** | No sabotage section exists in this receipt. Its obligation is the 17 `GrandpaNight.PhysicsAsset.*` tests passing in the suite run. | — |

**Total: 50 recipes** (9 + 9 + 10 + 4 + 7 + 11 + 0).

Discrepancies against the orchestrator's message, recorded rather than silently reconciled:

1. **diff carries S1–S10 (10), not 5.** The receipt is the authority (brief §3: "every lane
   receipt MUST carry its recipes"); S2 is the product-side binding proof and needs `GNThreat.h`
   in the batch, which is a different file from the gameplay batch's `GNThreat.cpp` lines.
2. **clothfix S1–S7 are data-side** — no rebuild, run directly.
3. **narr's 11 recipes** are described per-test in its §5 table; several list two alternative
   sabotages — one per test is the recipe, the second is an extra.

Proposed batching for the next attempt (≤6 build batches, never two recipes on one line):
B1 = HUD R1–R9; B2 = diff S1–S10; B3 = gameplay A1+B1–B8; B4 = ui2 4 + narr 11 (disjoint files;
one engine run with a `NightWithGrandpa.Menu+NightWithGrandpa.Narrative` filter);
B5 = clothfix S1–S6 in one sidecar mutation **if** `SimSheetProvenance` continues past failed
assertions (check before relying on it: if it early-returns, one run per recipe), plus S7 as the
green control. Physlib contributes no recipes. **Not executed — this is a plan, not a result.**

### 5b. Targets located and re-measured at attempt 3 (line numbers are a snapshot — re-read at edit time)

- **HUD (`GNHudWidget.cpp`)**: R1 `:913` `return Normalized < 0.999f;` · R2 `:922`
  `FMath::CeilToInt(` · R3 `:936` `if (Band == EGNBatteryBand::Critical)` — FIRST of two; `:955`
  is the second, in `BatteryBandStrobe` — disambiguate by the following
  `return GNHudPrivate::BatteryCellCritical;` · R4 `:970` `return (Phase < 0.5f) ? 1.0f : 0.0f;` ·
  R5 `:1080` `ListenEngageSeconds` inside the step · R6 `:1081`
  `GNHudPrivate::ListenMaxOpacity);` — second occurrence; `:1067` has one inside `FMath::Clamp` —
  disambiguate by the following `}` + `return FMath::Max(` · R7 `:91`
  `ListenLetterboxMaxFraction = 0.12f` · R8 `:1162` `return bCrouched;` · R9 `:826` the
  `0.5f + 0.5f * FMath::Sin` whose next line is `return FMath::Lerp(1.0f, 1.06f, Phase01);`
  (`:811`'s next line is `0.45f, 1.0f`).
- **Gameplay**: A1 `GrandpaNightGameMode.h:516` `float RealSecondsPerGameHour = 80.0f;` ·
  B1/B8 `GNThreat.cpp:2039` `if (bStagedHold)` · B2 `:1962`
  `if (!bEnabled || bStagedHold || !IsValid(Actor))` · B3 `:1562` `Perception->Deactivate();`
  (sites `:1528`/`:1532` also exist — disambiguate by context) · B4 `:1608`
  `Perception->Activate();` · B5 `GrandpaNightGameMode.cpp:1108`
  `if (CutsceneName != CS03DawnName)` · B6 `:1095`
  `static const FVector CS03StageMark(624.0f, 1197.0f, 348.2f);` · B7 `GNThreat.cpp:1624`
  `bHasNoiseLocation = false;` (second site `:2444`).
- **Diff**: S1 `GNDifficultyProfile.cpp:97` `P.AttackDistanceCm = 220.0f;` · S2
  `GNThreat.h:103` `float AttackDistance = 220.0f;` · S3 `:114`
  `P.ChargeTimeoutSeconds = 12.0f;` · S4 `:35` `P.HearingRangeCm = 3000.0f;` · S5 `:180`
  `P.ChargeSpeedCmPerSec = 680.0f;` · S6 `:279` Park row first arg `1.00f` · S7
  `ScaleHearingRange` body (locate by name) · S8 `:285` `EGNThreatState::Retreat` (Home row) ·
  S9 `P.FlashlightLethalRangeCm = 900.0f;` — FOUR presets carry 900 (`:51`, `:103`, `:146`,
  `:189`); pick the `MakeEasy` one by enclosing function · S10 add a field to
  `FGNDifficultyPreset` (`.h`).
- **ui2**: `GNMenuSystem.cpp:3526` `IsVerbRebindable`, `GNIA_Interact` early-return `:3533-3536`,
  `:3715` `Other.Keys[0] = OldKey;`, `:3776` `Mapping.Key = Wanted;` (SetScreen capture-cancel
  block receipted at `:1285-1289`, not re-verified) · `GNMenuWidget.cpp:2317`
  `bRowSelectable = Binding->bRebindable;`, `:3092` `AddRow(EGNMenuAction::ResetRebinds, …)`,
  `:3071` `AddRow(EGNMenuAction::OpenControls, …)` · `GNSubtitleWidget.cpp:125`
  `AppliedFontSize = static_cast<float>(SubtitleFontSize) * Scale;` · `GNGameUserSettings.cpp:3905`
  `case EGN_SubtitleScale::Large: return 1.2f;`.
- **narr — paths are `Source/GrandpaNight/Narrative/…` and `…/Character/GNCharacter.cpp`**:
  `GNNoteSubsystem.cpp:9` `MarkCollected` guard · `GNNoteActor.cpp:104`
  `bFirstTime = Notes->MarkCollected(NoteId);` · `GNPhoneCallMap.cpp:133-134`
  `return bPlayerInZone && …` · `GNPhoneCallMap.cpp:40-43` `IntroNotByWindow` row — **line 41
  carries BOTH the voice id and the `16.0f` second, so narr recipes 6 and 8 must not share a
  batch** · `GNPhoneCallSubsystem.cpp:159`/`:165`/`:176` `Fired.Add(Row.Beat);` ·
  `Character/GNCharacter.cpp:349` `GetInteractKey()`.

### 5c. Anchor re-derivation before attempt 5 (2026-12-08, read-only)

The four owner fixes landed **after** attempt 4's build (`_staging/w17_build_attempt4.log`, mtime 19:51:28):
`GNHudWidget.cpp` 20:15:24 · `Tests/GNMenuWidgetTests.cpp` 20:23:25 · `GNPhysicsAssetLibrary.cpp`
20:31:56 · `Tests/GNNarrativeTests.cpp` 20:32:22 · `Tests/GNPhysicsAssetLibraryTests.cpp` 20:32:46.
Every §5b pin was therefore re-grepped against the current files rather than trusted:

| Group | Result |
|---|---|
| HUD R1–R9 (`GNHudWidget.cpp`) | all nine lines unmoved (`:91`, `:811`/`:826`, `:922`, `:936`, `:955`, `:970`, `:1067`/`:1080`/`:1081`, `:1162`). **R1's target text is now `return Normalized < 1.0f;`** — it read `Normalized < 0.999f` when §5b was written; the w-hud fix changed it. The recipe reverts the current line to `return false;`. |
| Gameplay A1, B1–B8 | unchanged: `GrandpaNightGameMode.h:516` · `GNThreat.cpp:2039` `:1962` `:1562` `:1608` `:1624` (+`:2444`) · `GrandpaNightGameMode.cpp:1108` `:1095` |
| Diff S1–S10 | unchanged: `GNDifficultyProfile.cpp:35` `:51` `:97` `:114` `:180` `:278-279` (Park row) `:285` (Home row) `:307`; `GNThreat.h:103`; `GNDifficultyProfile.h:116` |
| ui2 (product-side) | unchanged: `GNMenuSystem.cpp:3526` `:3533` `:3715` `:3776` · `GNMenuWidget.cpp:2317` `:3071` `:3092` · `GNSubtitleWidget.cpp:125` · `GNGameUserSettings.cpp:3905` |
| narr (product-side) | unchanged: `Narrative/GNNoteSubsystem.cpp:9` · `Narrative/GNNoteActor.cpp:104` · `Narrative/GNPhoneCallMap.cpp:133` and the `IntroNotByWindow` row, where **line 41 still carries both the voice id and `16.0f`** (recipes 6 and 8 stay in separate batches) · `Narrative/GNPhoneCallSubsystem.cpp:159/:165/:176` · `Character/GNCharacter.cpp:349` |

**Why the two edited test files move no pin:** every §5b pin is product-side. The owners' test-side
fixes (`GNMenuWidgetTests.cpp:5467-5483` fresh-context block; `GNNarrativeTests.cpp:89-152` helper,
call sites `:510`/`:521`) are the red witnesses' own code, never a batch edit target.

**Physlib (0 recipes) — the suppression shape as measured:** not five inline calls. It is one helper
`GNPhysicsAssetTest::ExpectOneApplyRefusal` (definition `Tests/GNPhysicsAssetLibraryTests.cpp:147`;
the single `AddExpectedErrorPlain(TEXT("APPLY failures"), EAutomationExpectedErrorFlags::Contains, 1)`
at `:149`) called from the five refusal tests at `:290/:342/:400/:571/:599`. Substance identical —
each test declares the refusal line exactly once — but the receipt records the file's own shape.

**Tree:** `git status --porcelain Source/` is still **byte-identical** to §7's 46 entries (`diff`
empty this session); only five files' contents/mtimes moved. The `Content/` change from w-mat-apply
is not a recipe target.

---

## 6. Tree state at lane close

- **Source is byte-identical to the pre-build baseline at every attempt.** Attempt 4: the
  Source-only portion of `_staging/w17_tree_baseline4.patch` and `_staging/w17_tree_after4.patch`
  both hash `eef97766dbd2f627ce8d82d3e3ca8cc6f8c4f2be6819ef7bcef8cf2b2e134f55`; the file sets are
  identical and the only content delta is `_staging/lint/lint_report.txt`, rewritten by the gate.
  (Attempt 3: both `46b3dd8f…`. Attempts 1 and 2: Source portion `f36e4980…` before and after.)
  Zero Source edits were made; zero sabotage edits were applied.
- The **only** file this lane changed is `_staging/lint/lint_report.txt`, which the lint gate
  rewrote by design on each run: `Verdict: PASS` @ `2026-12-08T06:23:32Z` → `Verdict: NO-DATABASE`
  @ `2026-12-08T13:25:09Z` → attempt-2 FAIL (4 findings) → attempt-3 `Verdict: PASS` @
  `2026-12-08T14:16:47Z` → attempt-4 `Verdict: PASS` (fresh DB, `GNHudWidget.cpp` newer). Gate
  artifact, not code.
- `git status --porcelain Source/` is unchanged: 46 entries (38 `M` + 8 `??`), listed in §7.
- Artifacts from this lane: `_staging/w17_build_attempt4.log` (attempt 4, 218 lines),
  `_staging/w17_build_attempt4.err.log` (empty), `_staging/w17_build_attempt1.log`/`.err.log`,
  `_staging/w17_build_attempt2.log`/`.err.log`, `_staging/w17_build_attempt3.log`/`.err.log`,
  `_staging/lint/lint_report_attempt2.txt`, `_staging/w17_suite_nullrhi_runner.log`,
  `_staging/testrun_w17_nullrhi.log.copy`, `_staging/w17_sab_build.ps1`,
  `_staging/w17_tree_baseline{,2,3,4}.patch`, `_staging/w17_tree_after{,2,3,4}.patch`,
  `_staging/w17_source_status{,4}.txt`.
- No orphan processes after each attempt.

**No commit was made by this lane. No push. No stash. No index operation.**

---

## 7. The Source tree the build ran against (46 entries)

```
 M Source/GrandpaNight/Character/GNCharacter.cpp
 M Source/GrandpaNight/Character/GNCharacter.h
 M Source/GrandpaNight/GNAudioPlayMap.cpp
 M Source/GrandpaNight/GNClothCollectionAuthor.cpp
 M Source/GrandpaNight/GNCutsceneEndpoint.cpp
 M Source/GrandpaNight/GNGameUserSettings.cpp
 M Source/GrandpaNight/GNGameUserSettings.h
 M Source/GrandpaNight/GNHudWidget.cpp
 M Source/GrandpaNight/GNHudWidget.h
 M Source/GrandpaNight/GNMenuSystem.cpp
 M Source/GrandpaNight/GNMenuSystem.h
 M Source/GrandpaNight/GNMenuWidget.cpp
 M Source/GrandpaNight/GNMenuWidget.h
 M Source/GrandpaNight/GNSubtitleWidget.cpp
 M Source/GrandpaNight/GNSubtitleWidget.h
 M Source/GrandpaNight/GNThreat.cpp
 M Source/GrandpaNight/GNThreat.h
 M Source/GrandpaNight/GNVerbDriver.cpp
 M Source/GrandpaNight/GNVerbDriver.h
 M Source/GrandpaNight/GNVoiceSubsystem.cpp
 M Source/GrandpaNight/GNVoiceSubsystem.h
 M Source/GrandpaNight/GrandpaNightGameMode.cpp
 M Source/GrandpaNight/GrandpaNightGameMode.h
 M Source/GrandpaNight/Tests/GNChaseTests.cpp
 M Source/GrandpaNight/Tests/GNClothAssetTests.cpp
 M Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp
 M Source/GrandpaNight/Tests/GNDawnGateTests.cpp
 M Source/GrandpaNight/Tests/GNFearToolsTests.cpp
 M Source/GrandpaNight/Tests/GNHudWidgetTests.cpp
 M Source/GrandpaNight/Tests/GNMenuWidgetRenderTests.cpp
 M Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp
 M Source/GrandpaNight/Tests/GNThreatPerceptionTests.cpp
 M Source/GrandpaNight/Tests/GNVerbDriverFallGuardTests.cpp
 M Source/GrandpaNight/Tests/GNVerbDriverTests.cpp
 M Source/GrandpaNight/Tests/GameplayFactoryTests.cpp
 M Source/GrandpaNight/Tests/GameplayHomeTests.cpp
 M Source/GrandpaNight/Tests/GameplayParkTests.cpp
 M Source/GrandpaNight/Tests/GameplayTowerTests.cpp
?? Source/GrandpaNight/GNDifficultyProfile.cpp
?? Source/GrandpaNight/GNDifficultyProfile.h
?? Source/GrandpaNight/GNPhysicsAssetLibrary.cpp
?? Source/GrandpaNight/GNPhysicsAssetLibrary.h
?? Source/GrandpaNight/Narrative/
?? Source/GrandpaNight/Tests/GNDifficultyTests.cpp
?? Source/GrandpaNight/Tests/GNNarrativeTests.cpp
?? Source/GrandpaNight/Tests/GNPhysicsAssetLibraryTests.cpp
```

⚠ `git diff` cannot snapshot untracked files. When the sabotage batches run, every untracked file
a batch touches (`GNDifficultyProfile.*`, `GNPhysicsAssetLibrary.*`, `Narrative/`) needs a byte
copy + sha256 comparison in addition to the `git diff` patch; the tracked-file snapshot alone
would not detect a bad restore there.

---

## 8. What the next attempt needs

**Build-side fixes are all landed.** Attempt 4 proves the gate chain end to end: lint PASS 0/71,
UHT PASS, `Result: Succeeded`, and the suite ran to a complete verdict with MISSING 0.

**The ten reds below are what blocks the sabotage blocks and the RHI run.** Sabotage needs a green
baseline for its red/green discrimination; none of the 50 recipes can be honestly executed until
these are green (or explicitly re-classified by the orchestrator as by-design).

| Lane | Reds to clear | Evidence |
|---|---|---|
| **w-hud** | `GrandpaNight.Hud.Battery.GaugeHidesOnlyAtFullWithTheLightOff` | §4 row 1 — `ShouldShowBatteryGauge(false, 0.999f)` vs `Normalized < 0.999f` |
| **w-materials** | `GrandpaNight.PhysicalMaterial.MoreThanOneSurfaceIsResolvable` | §4 row 2 — `SM_Home_Ground` resolves to `SurfaceType_Default`, expected `WetConcrete` |
| **w-physlib** | 6: `ApplyBodyTable.{CreateWithoutParentIsRefused, CreateWithoutPreviewMeshFailsLoudly, MissingRequiredBodyFails, RefusesUnknownGeometryComposition, UnexpectedBodyFails}`, `EnsureBodyForBone.Dedupes` | §4 rows 3–8 — five are the expected-error-log pattern; `Dedupes` is a real `CreatedCount == 0` |
| **w-ui2** | `NightWithGrandpa.Menu.Widget.RebindAppliesInPlaceAndKeepsModifiers` | §4 row 10 — the no-op step runs on an already-remapped context |
| **w-narr** | `NightWithGrandpa.Narrative.NoteTable.GddPhrasesAreOnDiskAndInTheTable` | §4 row 11 — `ESearchCase::IgnoreCase` cannot fold Cyrillic (`Char.h:76-84`) |

Then: re-run this lane from Step 2 (the build is already green; only re-build if `Source/` moves),
finish the ≤6 sabotage batches (§5/§5b), then the RHI population, then this receipt. `-SkipLint`
must not be used to get past anything.

---

# §9–§11 — attempt 5, the sabotage batches, and the final populations (2026-12-09)

> §6–§8 above are the attempt-4 record and its "what the next attempt needs" list. **Both are
> superseded by this section**: attempt 5 built green on the first try, the ten attempt-4 reds
> were cleared by their owners (§5c), and every recipe in §5/§5b was executed below.
>
> **Every citation in §9–§11 is a line in a log copy on disk, counted in this session by
> `run_suite.ps1 -AnalyzeLog` or by a direct `grep -c` of `Result={Success}` / `Result={Fail}` /
> `Result={None}` lines. Nothing is inherited.**

## 9. Attempt 5 — the green baseline

Attempt 5 opened on the tree §5c measured (the four owner fixes landed 20:15–20:32 the same
evening; no `Source/` edit by this lane before the batches).

- **Build:** `_staging/w17_build.log` — `:9` `LINT: PASS - 0 findings across 71 translation
  units.` · `:218` `Result: Succeeded` · `:220` `BUILD_EXIT=0`.
- **Full `-nullrhi` population:** `_staging/testrun_w17_nullrhi.log.copy` — banner `:2861`
  `Found 351 automation tests based on 'GrandpaNight+NightWithGrandpa'`; **351 found /
  350 Success / 1 Fail / 0 `Result={None}`**, `MISSING 0`. The single red is `:5722`
  `Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels}
  Path={NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels}` — the
  project's **by-design** red (§4 Tests row). Analyzer: `STATE COMPLETE-FAILED`, `EXITCODE 1`,
  both attributable to that one by-design test.
- **This is the gate baseline the batches needed:** a green tree apart from one red that the
  project documents as intentional, so any additional red in a batch run is the sabotage.

## 10. The sabotage batches — 50 recipes, 48 falsified, 1 control, 1 finding

**Rule applied, verbatim from the brief:** recipes whose edits touch disjoint files/lines were
grouped into ≤6 batches; every batch ran against one lint-free sabotage rebuild
(`_staging/w17_sab_build.ps1`), and every restore went back through the canonical lint gate
(`.buildfix/build-msvc.ps1`, `-SkipLint` never used). **Any recipe whose test did not go red in
its batch was re-run alone before being called a finding**, and **a recipe that cannot fail is a
finding against the lane, not a green**.

| Batch | Recipes | Red in batch | Proven by solo re-run | Non-falsifying | Green evidence |
|---|---|---|---|---|---|
| Cloth sidecar (data-only) | S1–S7 | S1–S6 | — | — (S7 is the must-stay-green control) | S7 solo Success; final RHI :4785 |
| HUD | R1–R9 | R1, R2, R4–R9 (8) | R3 | — | `w17hudgreen` 18/18 |
| Difficulty | S1–S10 | S1, S3–S10 (9) | S2 | — | `w17b2green` 5/5, `w17s2green` 5/5 |
| Gameplay | A1, B1–B8 | A1, B1, B8, B3, B5, B6 (6; B2's witness shared) | B2, B4 | **B7 — finding against `w17_gameplay_receipt.md`** | `w17b3green` 30/30 |
| UI2 + narrative | U1–U4, narr 1–7/9–11 (14) | all 14 (+1 predicted collateral) | — | — | `w17b4green` 42/42 |
| Narr 8 | narr 8 | narr 8 | — | — | `w17narr8green` 1/1 |

**Totals: 50 recipes executed. 48 falsified with their own named assertion. 1 control that must
stay green (S7) and stayed green. 1 recipe that could not fail (B7), recorded below as a finding
against its lane, not as a green.**

### 10.1 Cloth sidecar batch — S1–S7 (data-only; no compile)

The sidecar is data, so this batch needed no rebuild; the same test
`GrandpaNight.Cloth.SimSheetProvenance` carries every assertion, each naming its own defect.
Red run `_staging/testrun_w17sab_cloth_nullrhi.log.copy`: banner `:2848` `Found 1 automation
tests` · 0 Success / 1 Fail.

| # | Change | Red line (log copy) |
|---|---|---|
| S1 | `counts.verts_used` 5198→5197 | `:2866` `the sidecar records counts.verts_used=5197 but the asset's 2D sim mesh has 5198 vertices` |
| S2 | `counts.tris` 9258→9257 | `:2867` `the sidecar records counts.tris=9257 but the asset's sim mesh has 9258 faces` |
| S3 | `nonmanifold_edges` 0→1 | `:2891` `the sheet reports 1 non-manifold edge(s).` |
| S4 | delete `fully_pinned` | `:2889` `the sidecar has no numeric fully_pinned count; the pin mask cannot be verified.` |
| S5 | `AUTHORED IN-PROJECT`→`AUTHORED ELSEWHERE` | `:2890` `the sidecar's licence no longer records AUTHORED IN-PROJECT.` |
| S6 | compact `bounds_cm_predicted.x` onto one line | `:2879` `the sidecar now contains the COMPACT form for "x" inside bounds_cm_predicted` |
| S7 | compact `bounds_m.x` (CONTROL — must stay green) | none. Solo run `_staging/testrun_w17sab_cloth_s7_nullrhi.log.copy` `:2857` `Found 1`, 1 `Result={Success}` — the scoped tripwire does not fire on its own object. |

Restore: `_staging/geo/GN_CloakCloth_sim.pin.json` sha256
`4502be7a6bf8825e66fd46e2ad7b615d3368f897201925083f6b83699e59b5e4` (re-measured this session).

### 10.2 HUD batch — R1–R9 (8 in batch, R3 solo)

Red run `_staging/testrun_w17sab_hud1_nullrhi.log.copy`: banner `:2856` `Found 18 automation
tests` · 10 Success / 8 Fail.

| # | Change (`GNHudWidget.cpp`) | Red line (log copy → test source line) |
|---|---|---|
| R1 | `:913` `return Normalized < 1.0f;`→`return false;` | `:2900` `one fraction below full shows it even with the light off` (GNHudWidgetTests.cpp:771) |
| R2 | `:922` `CeilToInt(`→`FloorToInt(` | `:2886` `any fraction of a cell lights it - ceil, not round` (813) |
| R3 | `:936` `if (Band == Critical)`→`if (false)` | **solo** `_staging/testrun_w17sab_r3_nullrhi.log.copy` `:2871` `the critical band's lit cell is #A32B1E` (873) — `:2856` `Found 3`, 2 Success / 1 Fail |
| R4 | `:970` `(Phase < 0.5f)`→`(Phase < 0.0f)` | `:2893` `the low band starts ON` (932) |
| R5 | `:1080` Engage→Release | `:2914` `a full engage takes 0.18 s` (1013) |
| R6 | `:1081` `ListenMaxOpacity`→`999.0f` | `:2921` `the envelope never exceeds the spec's 0.82` (1097) |
| R7 | `:91` `0.12f`→`0.10f` | `:2928` `12 % of height at full envelope` (1163) |
| R8 | `:1162` `return bCrouched;`→`return false;` | `:2907` `crouching shows the crouch line` (1301) |
| R9 | `:826` `0.5f + 0.5f * Sin(`→`0.5f - 0.5f * Sin(` | `:2983` `at the opacity peak the scale is 1.06` (1383) |

Green: `_staging/testrun_w17hudgreen_nullrhi.log.copy` `:2881` `Found 18`, **18 Success / 0
Fail**, analyzer `PASS[0] COMPLETE`, `EXITCODE 0`.

### 10.3 Difficulty batch — S1–S10 (9 in batch, S2 solo)

Red run `_staging/testrun_w17sab_b2_nullrhi.log.copy`: banner `:2861` `Found 5 automation
tests` · 0 Success / 5 Fail (every difficulty test red).

| # | Change (`GNDifficultyProfile.cpp` unless noted) | Red line (log copy → test source) |
|---|---|---|
| S1 | `MakeNormal` AttackDistanceCm 220→260 | `:2885` `Normal.AttackDistanceCm == GNThreat.h:103` to be 220, **was 260** (217) — preset side |
| S2 | **PRODUCT:** `GNThreat.h:103` 220→260 | **solo** `_staging/testrun_w17sab_s2_nullrhi.log.copy` `:2869` same assertion **to be 260, was 220** (217). The pair inverts because `TestEqual(What, Actual, Expected)` reads Expected from the live header — that inversion *is* the binding proof. `:2856` `Found 1`, 0/1 |
| S3 | `ChargeTimeoutSeconds` 12→0 | `:2886` `Normal.ChargeTimeoutSeconds == GNThreat.cpp:2363` to be 12, was 0 (254) |
| S4 | `MakeEasy` HearingRangeCm 3000→5000 | `:2916` `HearingRangeCm rises with difficulty` (290) |
| S5 | `MakeNightmare` ChargeSpeed 680→300 | `:2917` `ChargeSpeedCmPerSec rises with difficulty` (299) + `:2920` `Nightmare: a charge is faster than a stalk` (351) |
| S6 | Park row first arg 1.00→1.05 | `:2893` `Park SpeedScale` to be 1.0, was 1.05 (413) + `:2895` `Park speed identity` (444) |
| S7 | `ScaleHearingRange`→`return BaseRangeCm;` | `:2896` `Factory hearing 4000 x 0.85 = 3400` was 4000 (463) + `:2897` Home ×0.60 (487) |
| S8 | Home row Retreat→Wander | `:2894` `Home starts in the authored state` (424) |
| S9 | `MakeEasy` FlashlightLethalRangeCm 900→800 | `:2878` `Easy keeps the GDD-pinned 9 m kill radius` (522) |
| S10 | add `float NewKnob` to `FGNDifficultyPreset` | `:2904`–`:2908` five `is authored (> 0)` lines incl. four `NewKnob` + `:2909` `the preset sweep saw all 22 float fields in all 4 rows` to be 88, **was 92** (125/136) |

Greens: `_staging/testrun_w17b2green_nullrhi.log.copy` `:2854` `Found 5`, 5/5, `PASS[0]`;
`_staging/testrun_w17s2green_nullrhi.log.copy` `:2860` `Found 5`, 5/5, `PASS[0]`.

### 10.4 Gameplay batch — A1, B1–B8 (6 red in batch; B2 and B4 solo; B7 finding)

Red run `_staging/testrun_w17sab_b3_nullrhi.log.copy`: banner `:2856` `Found 30 automation
tests` · 22 Success / 8 Fail. The 8 failing tests: `ReleasingRestoresWander`,
`StagingIsScopedToCS03`, `StagedHoldPinsTheMark`,
`StagedHoldSuspendsAndRestoresPerception`, `BatteryBandCrossesItsThresholdsInTheLastMinutes`,
`DefaultScriptRespectsItsConstraints`, `BatteryCoversTheNightExactlyAtZeroHeadroom`,
`PacingBudgetAfterChaseTwo`.

| # | Change | Red line (log copy → test source) |
|---|---|---|
| A1 | `GrandpaNightGameMode.h:516` 80→60 s/hour | `:3507` `a full night is 480 s` to be 480, **was 360** (GameplayHomeTests.cpp:1707) · `:3509` battery-covers-the-night · `:3510` headroom to be 0, was 120 → `BatteryCoversTheNightExactlyAtZeroHeadroom`; `:3519` `one real minute twenty is one game hour` to be 80, was 60 · `:3520`–`:3524` CHASE_2/Phase-4/Home-window → `PacingBudgetAfterChaseTwo`; **collateral** `:3275` `the sprint hold (82.0..98.0 s) is entirely inside CHASE_1 (60.0..80.0 s)` → `DefaultScriptRespectsItsConstraints` |
| B1 | `GNThreat.cpp:2039` `if (bStagedHold)`→`if (false && bStagedHold)` | `:3159` `after 5 ticks the guard has re-pinned him to the mark: (0.00, 0.00, -0.14) vs authored (624.0, 1197.0, 348.2)` + `:3160` Z-hold → `StagedHoldPinsTheMark` (exactly the receipt's expected message) |
| B8 | same line as B1 (second witness test) | `:3068` `while staged, the tick guard pulls him back to the mark` → `ReleasingRestoresWander` (GNCutsceneEndpointTests.cpp:2029) |
| B2 | `GNThreat.cpp:1962` drop `bStagedHold \|\|` | batch `:3194` `a SPRINT (1.6500) delivered while staged does NOT promote him` + `:3195` — **but this test also carries B3's witness, so the batch cannot attribute it**; **SOLO** `_staging/testrun_w17sab_gpB2_nullrhi.log.copy` `:2843` `Found 1`, fail `:2881`, witnesses `:2888`/`:2889` identical — B2 alone produces them. Solo green after restore: `_staging/testrun_w17gpB2green_nullrhi.log.copy` `:2856` `Found 1`, `:2894` `Result={Success}`, `PASS[0]`, `EXITCODE 0` (canonical rebuild `_staging/w17_restore_gpB2_build.log` `:9` LINT PASS 0/71, `:217` `Result: Succeeded`, `:219` `BUILD_EXIT=0`) |
| B3 | delete `GNThreat.cpp:1562` `Perception->Deactivate();` | `:3193` `BeginStagedHold deactivates the perception component` to be false (GNThreatPerceptionTests.cpp:549) — uniquely B3's (component state, not the handler) |
| B4 | delete `GNThreat.cpp:1608` `Perception->Activate();` | **masked in the batch by construction** (B3's deletion leaves the component active, so "release reactivates" cannot fail in the combined tree) → **SOLO** `_staging/testrun_w17sab_b47_nullrhi.log.copy` `:2943` `release reactivates the perception component` to be true (GNThreatPerceptionTests.cpp:564) |
| B5 | `GrandpaNightGameMode.cpp:1108` `if (CutsceneName != CS03DawnName)`→`if (false)` | `:3121` `CS_01_Gate is NOT staged: CS_03_Dawn is the only row in the mark table` + `:3122`/`:3123` → `StagingIsScopedToCS03` |
| B6 | `GrandpaNightGameMode.cpp:1095` mark→(0,0,0) | `:3124` `and it is the authored mark, not wherever he spawned: (0.00, 0.00, 0.00) vs (624.0, 1197.0, 348.2)` → `StagingIsScopedToCS03` |
| **B7** | delete `GNThreat.cpp:1624` `bHasNoiseLocation = false;` | **NO RED — FINDING.** Applied in the batch and again alone (`testrun_w17sab_b47_nullrhi.log.copy`), where `ReleasingRestoresWander` is `:2905` `Result={Success}` while the line is deleted. The receipt's expected red (`the pre-cut noise did NOT promote him on release … expected Stalk, got Charge`) does not occur. Static analysis of the commit condition, the release path, the GM/player validity and the fixture's tick semantics did not explain it; product code was not instrumented (lane rules). **The product behaviour is correct; the lane's falsification claim for this recipe is wrong.** Exact reason `UNVERIFIED`. |

Green: `_staging/testrun_w17b3green_nullrhi.log.copy` `:2855` `Found 30`, **30 Success / 0
Fail**, `PASS[0] COMPLETE`, `EXITCODE 0`.

### 10.5 UI2 + narrative batch — U1–U4 and narr 1–7, 9–11 (14 recipes)

Disjoint files/lines; narr 6 and narr 8 kept apart (they share the `IntroNotByWindow` row), and
narr 8 ran solo afterwards (§10.6). Red run `_staging/testrun_w17sab_b4_nullrhi.log.copy`:
banner `:2855` `Found 42 automation tests` · **27 Success / 15 Fail** (14 witnesses + 1 predicted
collateral).

| # | Change | Red line (log copy → test source) |
|---|---|---|
| U1 | `GNMenuSystem.cpp:3533-3536` delete the `GNIA_Interact` early-return | `:3109` `GNIA_Interact rebindability matches the design: The two values are not equal.` + `:3110` `seven verbs are editable…` to be 7, **was 8** (GNMenuWidgetTests.cpp:5304/:5317) → `RebindRuleMatrix` |
| U2 | `:3776` after `Mapping.Key = Wanted;` add `Mapping.Modifiers.Reset();` | `:3093` `the mapping kept its modifier` to be 1, **was 0** (5438) → `RebindAppliesInPlaceAndKeepsModifiers` |
| U3 | `GNSubtitleWidget.cpp:125` drop `* Scale` | `:3313` `the 1.2x step scales the 28 px line to 33.6` (5580) → `SubtitleScalePersistsAndDraws` |
| U4 | `GNMenuWidget.cpp:2317` `bRowSelectable = Binding->bRebindable;`→`= true;` | `:2948` `Move is displayed but not editable` to be false (5704) → `ControlsPageBuildsAndCaptures` |
| 1 | `GNNoteTable.cpp:39` 1983 BodyEn→`TEXT("")` | `:3404` `'factory_workorder_1983' has an EN body` to be false (GNNarrativeTests.cpp:429) → `NoteTable.RowsAreWellFormed` |
| 2 | `:28` «всё чисто»→«чисто» | `:3390` `'factory_workorder_1979' quotes the GDD phrase 'проверил карусели, всё чисто' verbatim` → `NoteTable.GddPhrasesAreOnDiskAndInTheTable` |
| 3 | `:77` tower z 1620→100 | `:3397` `the rounds board is at Z4 deck height (z=100)` (610) → `NoteTable.PlacementMatchesTheLevelGeometry` |
| 4 | `GNNoteSubsystem.cpp` drop `Collected.Contains` guard | `:3381` `the second read is not a first time` to be false (657) → `NoteSubsystem.CollectsOnce` |
| 5 | `GNNoteActor.cpp:104` `MarkCollected` call→`(void)Notes;` | `:3357` `the note counts as collected` (742) → `NoteActor.ReadsThroughTheCharacterHook` |
| 6 | `GNPhoneCallMap.cpp` `IntroNotByWindow` Grandma02→Grandma01 | `:3472` `EGNPhoneBeat::IntroNotByWindow plays the design's line` to be `Grandma02`, **was `Grandma01`** + collateral `:3473` `no two beats share one line` to be 4, was 3 → `PhoneMap.BeatsNameTheDesignsLines` |
| 7 | `GNPhoneCallMap.cpp:133` drop `bPlayerInZone &&` (kept `(void)bPlayerInZone;` for a clean compile) | `:3480` `a player outside the row's zone is refused` to be false (897) → `PhoneMap.GateIsTimeCutsceneAndZone` |
| 9 | `GNVoiceSubsystem.cpp:708-714` delete the `GetActiveLineId() != None` guard | `:3425` `a phone beat refuses to cut an active line` to be false (1021) → `PhoneCall.RefusesToCutAnActiveLine`. Coupling recorded: `grandma_01 is still the active line` PASSED only because narr 6 pointed that row at Grandma01 too; the refusal assertion is the witness that held. |
| 10 | `Character/GNCharacter.cpp:354` `return EKeys::R;`→`EKeys::T;` | `:3335` `the read row's key cap is the interact key` to be `"T"`, **was `"R"`** + `:3336`/`:3337` (1095) → `Interaction.KeyIsFreeAndInTheLegend`. Collateral (predicted — this is exactly the legend-vs-context invariant narr 10 breaks): `ControlsLegendMatchesTheRealBindings` fail `:2913`, errors `:2915`–`:2918`. |
| 11 | `GNPhoneCallSubsystem.cpp` delete the success-path `Fired.Add(Row.Beat);` | `:3458` `IntroShift is latched` to be true + `:3459` `one beat fired in total` to be 1, **was 0** (1170/1176) → `PhoneCallSubsystem.EvaluateBeatsFiresEachRowOnce`. Nuance: the receipt's predicted assertion (`a second pass at the same second fires nothing`) did NOT fail — the subsystem's own active-line `break` refuses the second pass even without the latch; the latch-tracking assertions are what caught it. The recipe IS falsifying; its predicted red text is imprecise. Narr 9 did not leak into this test for the same reason. |

Green: `_staging/testrun_w17b4green_nullrhi.log.copy` `:2844` `Found 42`, **42 Success / 0
Fail**, `PASS[0] COMPLETE`, `EXITCODE 0`.

### 10.6 Narr 8 solo — the one recipe kept out of the batch

`IntroNotByWindow` `AtSeconds` 16.0→13.0 (shares the row with narr 6, hence apart).
Red `_staging/testrun_w17sab_narr8_nullrhi.log.copy`: `:2856` `Found 1`; fail `:2867`; witness
`:2869` `grandma_02 starts after grandma_01 ends in both languages (gap 1.00 s, longest take
3.35 s)` + `:2870`. Green `_staging/testrun_w17narr8green_nullrhi.log.copy` `:2855` `Found 1`,
1/1, `PASS[0]`, `EXITCODE 0`.

### 10.7 Restore integrity — proven per batch, not asserted

- Every sabotage target was byte-backed-up before its edit (`cp -p`, sha256 pair recorded), and
  restored with `cp` + `touch` (a restored file that keeps its old mtime is never recompiled —
  the mtime trap this project documents).
- After the B4 restore: **10/10 files byte-identical** to their backups; the tracked
  `git diff` sha256 `828b5f8c192fa52e3206eea9615394c532ebd170835194e0632fa74aa6d76d99` = the
  pre-batch snapshot `_staging/w17_sab_batch4.patch`, **exactly**.
- After the final (gameplay-B2) restore: the Source-only extraction of the whole diff hashes
  `3cfaae904eefdf1d06658bf944b9954ec571b85130687aea6f5abb1d97b6812e` **identically to the
  pre-batch snapshot's** — the only delta between the two whole-tree patches is the
  `generated_utc` / `db_timestamp_utc` fields of the two tracked lint artifacts
  (`_staging/lint/lint_report.json`, `.txt`), which the lint gate rewrites by design on every
  canonical run (12 delta lines, all timestamps).
- `GNThreat.cpp` back to `861f0a683591307295896e53efb4dda52362085e53c2bd19aaef7c89d98e09e1`;
  the cloth sidecar back to `4502be7a…`; `GNPhoneCallMap.cpp` back to `5895157609b0…`.
- Each batch's green line is a run of the **restored** tree after a canonical lint-gated
  rebuild — never the sabotaged build.

## 11. Final populations and tree state at lane close

**Both populations were measured on the fully restored merged tree.**

| Population | Log copy | Banner | Found | Success | Fail | None | MISSING | Only red |
|---|---|---|---|---|---|---|---|---|
| `-nullrhi` | `_staging/testrun_w17_nullrhi.log.copy` | `:2861` | **351** | **350** | **1** | 0 | **0** | `:5722` `EscapeAndLoseGatesResolveAgainstRealLevels` (by design) |
| RHI | `_staging/testrun_w17final_rhi_rhi.log.copy` | `:3623` | **358** | **357** | **1** | 0 | **0** | `:6520` same test (by design) |

- Deltas against the pre-wave baselines this project records (302/301/1 `-nullrhi`,
  309/308/1 RHI): **+49 in both populations** — the same number, which is the cross-check.
  Arithmetic against the wave's forecast: +45 forecast + 4 ui2 tests = 49 (arithmetic, not a
  receipt; the rosters are the authority).
- `PASS[0] COMPLETE` on every analyzer-verified batch green run (§10): `b2green`, `s2green`,
  `hudgreen`, `b3green`, `b4green`, `narr8green`, `gpB2green`. The cloth-S7 control run was
  counted from its own single `Result={Success}` line only (a named filter run, not
  analyzer-scored). The two population runs are `COMPLETE-FAILED` with `EXITCODE 1`
  **solely** because of the one by-design red, and both have `found == verdict` and
  `MISSING 0`, so no test was lost or abandoned.
- **Tree, as measured:** the working tree this lane built, ran and restored is the one §7
  lists — `git status --porcelain Source/` = **46 entries** (38 `M` + 8 `??`) at every
  checkpoint of this section. This lane made **zero net `Source/` changes**: every file it
  touched for a sabotage was restored byte-identically, and the only files it leaves altered
  are the two lint report artifacts the gate rewrites on every run.
- **The commit is the orchestrator's, not this lane's:** `2df8f86937e9ed4c10c70edbb3a43e6cd4a480a6`
  `2026-12-09 03:10:53 +0500` — *"w17 checkpoint: nine-lane implementation wave, 50-recipe
  sabotage campaign, both suite populations green"* — made from exactly the tree above. **No
  commit and no push were made by this lane; no stash, no index operation.**
- **Post-checkpoint drift, recorded so nobody reads the current status as a failed restore:**
  after the commit, a **separate audio lane** landed seven further `Source/` entries (5 `M`:
  `GNAudioDirector.cpp`/`.h`, `GNAudioPlayMap.cpp`/`.h`, `Tests/GNAudioDirectorTests.cpp`; 2
  `??`: `Tests/GNAudioCarouselTests.cpp`, `Tests/GNAudioWorldCleanupTests.cpp`; mtimes
  `03:11`–`03:12`, i.e. after `03:10:53`). `git status --porcelain Source/` therefore now reads
  **7**, and those files are **not measured by this lane and not covered by any count above** —
  they postdate the last canonical build (`_staging/w17_restore_gpB2_build.log`, finished
  03:08) and its green run (`testrun_w17gpB2green_nullrhi.log.copy`, 03:11, which used the
  03:08 binary). The next build lane must re-count before quoting 351/350/1 or 358/357/1 as
  claims about the current working tree.
- **That re-count was partially taken, and it measures the drift's shape without touching the
  committed tree:** a full `-nullrhi` population re-run on the SAME 03:08 binary
  (`_staging/testrun_w17final2_nullrhi.log.copy`; wrapper
  `_staging/w17_final2_nullrhi_wrapper.log`) found **351 found / 348 Success / 3 Fail /
  MISSING 0**. The roster is **identical** (351 vs 351 unique `Path=` entries, `diff` empty —
  the binary did not change), and the two extra reds are **exactly the two tests that
  inventory `Audio/Generated` on disk**: `GrandpaNight.Audio.ClipInventory` — `Expected 'every
  file in Audio/Generated is registered — orphans: Carousel_Running, Carousel_SpinUp,
  Carousel_Stop' to be 0, but it was 3` (`GNAudioDirectorTests.cpp(1990)`, `:3359`) — and
  `GrandpaNight.Audio.VoiceIsolation` — `Expected 'Audio/Generated holds 49 clips (verified by
  listing the directory)' to be 49, but it was 52` (`GNAudioDirectorTests.cpp(1844)`,
  `:3826`). The three WAVs are the audio lane's untracked
  `Audio/Generated/Carousel_{Running,SpinUp,Stop}.wav`, mtimes `2026-12-09 03:12:04 +0500`,
  and that lane also modified `GNAudioDirectorTests.cpp` in the same drift window —
  presumably to register them. **The committed tree's counts are unaffected** (both
  assertions pass there: `testrun_w17_nullrhi.log.copy` is green on exactly these two), and
  no audio-lane file was touched to take this measurement. **What the audio lane owes its own
  proof of:** a rebuild carrying its registry update, after which these two go green again.

**Artifacts added by attempt 5 and the batches:** `_staging/w17_build.log` ·
`_staging/testrun_w17_nullrhi.log.copy` · `_staging/w17_sab_build.ps1` ·
`_staging/w17_run_named.ps1` · `_staging/w17_sab_batch4.patch` (snapshot) and
`_staging/w17_sab_batch4_{applied,restored}.patch` · `_staging/w17_sab_gpB2_restored.patch` ·
every `_staging/w17_sab_*_{nullrhi,*}build.log` · the eleven `_staging/testrun_w17sab_*` runs
(ten red logs plus the cloth-S7 control green) and their `.copy` siblings · the seven
`_staging/testrun_w17*green_nullrhi.log.copy` analyzer-verified greens (`b2green`, `s2green`,
`hudgreen`, `b3green`, `b4green`, `narr8green`, `gpB2green`) · `_staging/w17_final2_nullrhi_wrapper.log`
and `_staging/testrun_w17final2_nullrhi.log.copy` (the post-drift measurement above) ·
`_staging/testrun_w17final_rhi_rhi.log.copy` · the ten `_staging/w17_sab_batch4_*.bak` byte
backups · `_staging/w17_sab_gpB2_GNThreat.cpp.bak` · `_staging/w17_sab_narr8_GNPhoneCallMap.cpp.bak`.
