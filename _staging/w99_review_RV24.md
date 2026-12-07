# w99 review — RV24 (read-only lane)

Date: 2026-12-06
Lane: `Source/GrandpaNight/Tests/GNNitMathTests.cpp` (1769 lines),
`Source/GrandpaNight/Tests/GNNitCalibrationWidgetTests.cpp` (299),
`Source/GrandpaNight/Tests/GNReflexRowTests.cpp` (1039).
Production code they exercise was read for cross-check; no source file was edited (lane contract).

Verification used, not assumed:

- `_staging/testrun_w98b_nullrhi.log` — every test in all three lane files reports
  `Result={Success}` (GNNit `:5015`–`:5135`, Calibration.Widget `:4067`–`:4099`,
  Settings `:6747`–`:6844`). The only red in the whole run is the intentional
  `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` at `:4611`.
- Production branches re-read in `GNNitCalibration.cpp`, `GNNitCalibration.h`,
  `GNNitCalibrationWidget.inl`, `GNMenuSystem.cpp`.
- UE 5.9 headers re-read in `E:\fortnite\UE_5.9` (`UnrealMathUtility.h`, `GenericPlatformMath.h`).
- ST.2084 anchors recomputed independently in Python (`NitsToPQ(100)=0.5080784215`,
  `PQToNits(0.5081)=100.02150`, `PQToNits(0.5806889)=203.00004`, `PQToNits(0.5)=92.245709`);
  every published-anchor tolerance in `GNNitMathTests.cpp:230`–`:288` is sound. No finding there.

---

## Findings

### M1 — The sRGB "continuity" checks are self-comparisons at the branch boundary (Medium)

**Where:** `Source/GrandpaNight/Tests/GNNitMathTests.cpp:429-430` and `:435-436`
(block comment `:423-427`).

**What:** The test evaluates `SRGBToLinear(0.04045f)` and compares it to `0.04045f / 12.92f`.
Production is `return (C <= 0.04045f) ? (C / 12.92f) : ...`
(`GNNitCalibration.cpp:195-196`), so the input lands in the linear branch by definition and the
assertion compares the function to the expression it is executing. `LinearToSRGB` has the same
shape at `GNNitCalibration.cpp:206-207`.

**Failure scenario:** corrupt the power-segment side of either curve (wrong exponent, wrong
offset) so the curve jumps at the knee. The test still passes, because it never evaluates the
power branch near the knee. The assertion cannot detect the discontinuity its comment says it
guards. Fix direction: evaluate just ABOVE the knee (e.g. `0.04046f` / `0.0031309f`) and compare
against the linear segment's limit, or assert the two one-sided limits against each other.

**Evidence:** test comment `:423-427`; production branch `GNNitCalibration.cpp:195-196`, `:206-207`.

**Confidence:** high.

---

### M2 — `ExposureBiasCodeLanding` records a fixed discrepancy and asserts literal arithmetic (Medium)

**Where:** `Source/GrandpaNight/Tests/GNNitMathTests.cpp:493-572`
(header `:496-525`, body `:532-569`).

**What:** The header says the header comment still carries the wrong code-32/code-64 figures and
that "the fix is to the comment only, and is out of scope for this file" (`:522-524`). That is
stale: `GNNitCalibration.h:368-416` already contains the corrected derivation
(`:371-382` shows the old figures quoted as superseded, `:381-382` gives 137/99). The test then
pins the WRONG un-gamma'd numbers as if they were a contract (`:537-540` is
`RoundToInt(Pow(2,-3)*255)==32` — pure arithmetic that cannot fail unless `FMath` is broken),
and `:562-563` compares two literals (`Abs(137-32) > 64`). Only `:550-556` exercises production
(`LinearToSRGB`).

**Failure scenario:** reintroduce the code-32/code-64 reasoning, or change the header's
justification, and this test stays green. It reports a defect that no longer exists while
asserting arithmetic instead of behaviour — the same "green test measuring nothing" shape the
project has retracted before.

**Evidence:** corrected header `GNNitCalibration.h:368-416` (re-read `:371-382`, `:415`);
test header `:496-525`; literal assertions `:537-540`, `:562-563`.

**Confidence:** high.

---

### M3 — The "RED ON PURPOSE" register is entirely false, and the stale citations are inside it (Medium)

**Where:** `Source/GrandpaNight/Tests/GNNitMathTests.cpp:52-60` (file header) and four test
headers: `:1369-1398` (NaNContract), `:1520-1562` (NaNNotSilentlyMaximised),
`:1615-1643` (InfContract), `:1709-1731` (ClampPeakNaNPaperWhite).

**What:** The file header says "Three tests below assert contracts that GNNit does not currently
meet. They are left failing" — there are four such blocks, and none of them fails. Test 18 says
"IT CURRENTLY FAILS for five functions" (`:1376`) and that the fix "is deliberately NOT applied"
(`:1395-1397`); test 19 says the guard "is not applied here because GNNitCalibration.h/.cpp are
outside this task's editable set" (`:1557-1561`); test 20 says "RED ON PURPOSE" (`:1616`) while
its own assertion at `:1698-1704` states the defect is fixed; test 21 says "The fix is one line
… and is not applied here" (`:1728-1730`). Production is hardened:
`SanitizeToDomain` (`GNNitCalibration.cpp:131-138`) is applied at `:229`, `:273`, `:291-292`,
`:317`, `:346`, `:409`, `:436-440`, and `:481-483`. Every one of these tests is green
(`_staging/testrun_w98b_nullrhi.log:5057`–`:5075`).

The same headers carry stale `file:line` citations that were re-read this session and are wrong:
`SignalToNits` call cited `:793`, actual `:1114`; accumulator cited `:199`, actual `:372`;
`ClampPeakNits` floor cited `:237`, actual `:481`. Engine citations are UE 5.8 lines against an
installed 5.9 tree: `Clamp` cited `:594`, actual `UnrealMathUtility.h:592-595`;
`Max` cited `:949`, actual `GenericPlatformMath.h:944-950`; `Min` cited `:971`, actual `:966`.

**Failure scenario:** the next reader treats a genuine regression as "one of the known reds", or
spends a lane "fixing" code that is already fixed. Either way the register stops being evidence,
which is precisely what `docs/topic/known-false-claims.md` and AGENTS.md's "truth in docs" rule
exist to prevent.

**Evidence:** suite receipts above; production lines above; engine headers as cited.

**Confidence:** high.

---

### M4 — `ButtonsGreyUntilActive` never touches a button, and its stated contract is not the product's (Medium)

**Where:** `Source/GrandpaNight/Tests/GNNitCalibrationWidgetTests.cpp:115-137`; file-header
promise `:26-28`.

**What:** The test constructs the widget and asserts one thing: `IsCalibrationActive()` is false
before `BeginCalibration`. It never calls `EnsureTree()`, so no tree is built, and it never reads
any button state. The file header promises "Apply and Next are greyed outside their valid
window" — no such assertion exists.

The body comment (`:130-132`) is also wrong about the product: "Next / Measure / Apply must all
refuse". `HandleNext` → `AdvanceToNextStep` → `EnsureSessionStarted` (`GNNitCalibration.cpp:1141`,
`:901-907`) → `BeginCalibration`, and `HandleMeasure` → `MeasurePatchNits` →
`EnsureSessionStarted` (`:1011`). Both START a session; only `Apply` refuses
(`GNNitCalibration.cpp:1191-1194`). The real pre-start guard is widget enablement:
`RefreshDisplay` sets `SetIsEnabled(bCalibrationActive && …)` on Next/Apply/Measure
(`GNNitCalibrationWidget.inl:550-560`), and `EnsureTree` calls `RefreshDisplay` at `:457`.

**Failure scenario:** delete the three `SetIsEnabled` lines (or invert them) and the suite stays
green. The screen then offers a live-looking Next/Measure before the session starts, and pressing
Next silently begins and advances the wizard — the exact "button that looks live" defect the file
says it exists to prevent. The test needs an accessor for button enablement (or to drive the
handlers and assert the model state), not just a model boolean.

**Evidence:** production lines above; `inl:457`, `:550-560`; suite green at
`_staging/testrun_w98b_nullrhi.log:4067`.

**Confidence:** high.

---

### M5 — The HDR gate test asserts neither gate relation and blesses both answers (Medium)

**Where:** `Source/GrandpaNight/Tests/GNNitCalibrationWidgetTests.cpp:184-235`
(only real assertion at `:231-232`; "either answer is acceptable" at `:221-225`).

**What:** The test reads `IsHDRBlockedByProjectPolicy()` and `IsHDRAvailable()`, logs the pair,
and explicitly declines to assert the implication its own comment names (`:214-216`). It asserts
only `IsReadBackAvailable() == false`.

Production makes the relation deterministic: `IsHDRAvailable()` begins
`if (!IsHDRAllowed()) { return false; }` (`GNNitCalibration.cpp:687-690`). Therefore
`bProjectBlocks ⇒ !bHDRAvailable` is true on every machine, including an HDR-capable one, and
the comment's "either answer is acceptable" is incorrect.

**Failure scenario:** remove the policy gate at `:687-690`. On this machine
(`r.AllowHDR` read-only, default 0) `IsHDRAvailable()` would then fall through to the DXGI query,
the screen would blame the display while the project has HDR switched off, and the test remains
green — the exact copy defect the file header (`:33-36`) says it prevents.

**Evidence:** production `:687-690`; test `:204-226`; suite green at
`_staging/testrun_w98b_nullrhi.log:4073`.

**Confidence:** high.

---

### L1 — `MeasureFailsCleanlyOutsideAWindow`'s zero assertion is guaranteed by the call itself, and it tests a different path than its comment claims (Low)

**Where:** `Source/GrandpaNight/Tests/GNNitCalibrationWidgetTests.cpp:237-261`
(comment `:253-256`, assertion `:260-261`); file header `:38-40`.

**What:** A fresh widget has `LastMeasuredNits == 0`, and `MeasurePatchNits` itself calls
`EnsureSessionStarted` → `BeginCalibration`, which resets `LastMeasuredNits = 0.0f`
(`GNNitCalibration.cpp:1011`, `:815`) before returning false. So "reports no number at all" is
true by construction of the call sequence, regardless of any clean-failure logic. The real
"clear the stale number" behaviour is in `HandleMeasure` (`GNNitCalibrationWidget.inl:590-593`)
and is never exercised — the test starts from zero, so it cannot tell clearing from non-clearing.

The comment also says "this test is that contract" about the reachability path
(`GNNitCalibration.h:744-749`), but in a commandlet the function returns earlier, at
`IsReadBackAvailable()` (`GNNitCalibration.cpp:1013-1016`).

**Failure scenario:** delete `LastMeasuredNits = 0.0f` in `HandleMeasure`; this test stays green,
and a failed re-measure leaves the previous number on screen reading as current.

**Evidence:** production lines above; `inl:590-593`; suite green at
`_staging/testrun_w98b_nullrhi.log:4087`.

**Confidence:** high.

---

### L2 — The `ClampPaperWhiteNits` comment explains a mechanism the code no longer uses (Low)

**Where:** `Source/GrandpaNight/Tests/GNNitMathTests.cpp:1049-1081` (especially `:1057-1067`
and `:1077-1081`).

**What:** The comment says the inverted-range result "hold[s], but for a reason the source does
not state": UE `FMath::Clamp`'s `Max(Min(X, MaxValue), MinValue)` fall-through, and pins the
assertion "because it is a property of the ENGINE's Clamp implementation". Production now
sanitises both bounds and resolves the conflict explicitly:
`Floor = SanitizeToDomain(...)`, `PolicyCeiling = SanitizeToDomain(...)`,
`Ceiling = FMath::Max(Floor, FMath::Min(PolicyCeiling, DisplayCeiling))`, then
`SanitizeToDomain(InNits, Floor, Ceiling)` (`GNNitCalibration.cpp:436-440`). The assertions are
correct; the stated reason is not, and a bare `FMath::Clamp` would pass the same assertions
while changing behaviour for other inputs.

**Failure scenario:** a maintainer "simplifies" the explicit Max/Min back to a bare `Clamp`,
trusting this comment; the pinned cases still pass but the bound sanitisation and NaN policy for
the bounds are lost.

**Evidence:** production `GNNitCalibration.cpp:436-440`; test `:1049-1081`.

**Confidence:** high on staleness; medium on exploitability (no current failing input).

---

### L3 — `EV100Reference` pins an engine constant and claims detection it cannot provide (Low)

**Where:** `Source/GrandpaNight/Tests/GNNitMathTests.cpp:647-653`.

**What:** `:650-651` tests production (`LuminanceToEV100(100) - Log2(100) == -log2(100)`), which
is fine. `:652-653` asserts `FMath::Log2(100.0f) == 6.6438560` — a property of `FMath`, not of
`GNNit`. The comment at `:648-649` says "If this number ever changes, the LuminanceMax in
LuminanceToEV100 has been changed", which is false for `:652-653`: changing the production
`LuminanceMax` does not change `FMath::Log2(100)`. The detecting assertion is the one above it.

**Failure scenario:** none today; the redundant assertion cannot fail for a product reason, so it
adds no coverage and the comment misattributes where the coverage lives.

**Evidence:** test `:647-653`; production `GNNitCalibration.cpp:211-230`.

**Confidence:** high.

---

### L4 — `RowIsListed`'s "every enum member" claim is checked against a hand-copied list, not the enum (Low)

**Where:** `Source/GrandpaNight/Tests/GNReflexRowTests.cpp:427-446` (claim at `:421-426`).

**What:** `AllKinds[]` hardcodes the 17 current members. Appending a member to `EGNSettingKind`
without adding it here and without adding a row to `GetDiscreteSettingRows()`
(`GNMenuSystem.cpp:1711-1742`) leaves the test green. The test's stated purpose — "a row dropped
from this list is a setting the player cannot reach" — is therefore unguarded for the only case
that can actually happen.

**Failure scenario:** add `EGNSettingKind::MotionBlur` (ordinal 17) and forget both the row list
and this array; the suite passes and the setting is unreachable by the player.

**Evidence:** test `:427-446`; production row list `GNMenuSystem.cpp:1711-1742`.

**Confidence:** high.

---

### L5 — The receipt test proves logging, not writing: `changed=` is never asserted (Low)

**Where:** `Source/GrandpaNight/Tests/GNReflexRowTests.cpp:937-1016`
(option choice `:940-949`; cross-check `:968-1016`; headline `:1024-1032`).

**What:** The test parses `after=` and compares it to the live cvar, but never parses `changed=`
and never requires that any cvar actually moved. A receipt that logs `before == after == live`
passes. That is not hypothetical: the GI probe in the shipped nullrhi run is exactly such a line
— `_staging/testrun_w98b_nullrhi.log:6789`
`row=GlobalIllumination name=r.DynamicGlobalIlluminationMethod before=1 after=1 changed=0` — and
the test still reports it as a proven receipt. Separately, `TargetOption` silently defaults to 0
if the loop finds no alternative (`:940-949`); nothing asserts a different, available option was
found, so the "select the option the row is NOT on" premise is unenforced.

`GraphicsRowsWriteTheirCVars` (`:642-797`) does assert the write sites directly, so the suite as
a whole is not blind to a refused write; this test's own claim ("prove the row writes",
`:849-871`) overstates what it checks.

**Failure scenario:** the `SetByCode`-flags trap documented in the same file at `:291-323` starts
refusing the apply writes again; every receipt becomes `changed=0` with `after == live`, and this
test reports "4 of 4 proven".

**Evidence:** test lines above; log line `:6789`; suite green at
`_staging/testrun_w98b_nullrhi.log:6807`.

**Confidence:** high.

---

### L6 — The fixture restores cvars and the ini, but not the settings singleton's fields (Low)

**Where:** `Source/GrandpaNight/Tests/GNReflexRowTests.cpp:264-341` (`FCVarRestorer`),
`:343-393` (`FUserConfigGuard`), used at `:646-672` and `:881-884`.

**What:** The file's own standard (`:256-263`) is that these tests write real process state that
200+ later tests inherit. `FCVarRestorer` restores the console variables and their priority
flags; `FUserConfigGuard` restores `Saved/Config/WindowsEditor/GameUserSettings.ini`. Neither
restores `UGNGameUserSettings`'s in-memory fields, which `MenuRowsEmitCVarReceipts` changes
through `SelectSetting` → `CommitRow` on the singleton returned by `ResolveSettings()`
(`GNMenuSystem.cpp:1497-1503`). The ini on disk reverts; the live object keeps the new GI /
reflections / shadows / Nanite choices for the rest of the process.

**Failure scenario:** a later test reads a current setting (a menu-describe or settings-tour
test) and sees whatever this test last selected rather than the state it set up; the failure lands
in another file and looks order-dependent. No current test is affected (suite green), so this is
latent.

**Evidence:** guard structs and use sites above; `ResolveSettings` `GNMenuSystem.cpp:1497-1503`.

**Confidence:** high on the gap; medium on it biting a current test.

---

### L7 — `BeginCalibration` refreshes the display twice on the SDR branch (Low, production)

**Where:** `Source/GrandpaNight/GNNitCalibration.cpp:893` and `:897`.

**What:** The `else` branch calls `RefreshDisplay()` at `:893`, then the function calls
`RefreshDisplay()` again unconditionally at `:897`. On the HDR branch only the second call runs;
on SDR — the branch this machine always takes — the widget tree is refreshed twice per
`BeginCalibration`, with `OnSDRFallbackNotice()` fired between the two. The refresh is idempotent,
so nothing is wrong on screen; one of the two calls is unnecessary work and the duplicate invites
a future edit to "fix" the wrong one.

**Evidence:** `GNNitCalibration.cpp:885-899` (re-read this session).

**Confidence:** high that the call is duplicated; low impact.

---

## Coverage / what was checked and found sound

- All three lane files read completely; production counterparts read in
  `GNNitCalibration.{h,cpp}`, `GNNitCalibrationWidget.inl`, `GNMenuSystem.{h,cpp}`,
  `GNGameUserSettings.{h,cpp}`.
- Published ST.2084 / sRGB anchors and every tolerance in `GNNitMathTests.cpp` verified by
  independent Python computation; all pass with margin (PQToNits(0.5)=92.245709 vs 92.2457±0.01;
  PQToNits(0.5806889)=203.00004 vs 203±0.01; PQToNits(0.5081)=100.02150 vs 100±0.05;
  NitsToPQ(0)=7.309559e-7; NitsToPQ(1000) exact 0.7518271 vs asserted 0.7518294±1e-5).
- Both Reflex populations verified from logs: grey under `-nullrhi`
  (`selectable=0 blocker=1 options=1 selected=0`) and armed with RHI up
  (`selectable=1 blocker=0 options=3 selected=0`, `_staging/testrun_w91e_rhi.log:7515`).
- Reflex ordinals (14/15/16), the `Num()<=1` grey gate (`GNMenuSystem.cpp:2178-2182`),
  `SelectSetting` refusal order (`:2304-2332`), and all four graphics-row cvar expectations
  match the production write sites.
- The log sink's positive control (`VerifyCaptureIsLive`, `GNReflexRowTests.cpp:191-198`) is
  real and prevents vacuous log assertions.
- UE 5.9 `FMath::Clamp` semantics are unchanged from the 5.8 behaviour the tests describe
  (`UnrealMathUtility.h:592-595`, `GenericPlatformMath.h:944-950`, `:966`); only the cited line
  numbers drifted (folded into M3).
- The suite is green in both populations and the only red is intentional; no lane test is
  currently red, so nothing here contradicts the receipts.

Found 12 issue(s). Report: `_staging/w99_review_RV24.md`.
