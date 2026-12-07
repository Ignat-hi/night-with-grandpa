# RV24 implementation report — GNNit maths, calibration widget, Reflex receipts

Date: 2026-12-06 · Lane: RV24 (implementer)
Review under test: `_staging/w99_review_RV24.md` (12 findings: M1–M5, L1–L7)

**Files edited (all owned by this lane):**

| File | Diff |
|---|---|
| `Source/GrandpaNight/Tests/GNNitMathTests.cpp` | +258 / −240 |
| `Source/GrandpaNight/Tests/GNReflexRowTests.cpp` | +210 / −32 |
| `Source/GrandpaNight/Tests/GNNitCalibrationWidgetTests.cpp` | +125 / −17 |
| `Source/GrandpaNight/GNNitCalibration.cpp` | +17 / −8 |

`Source/GrandpaNight/GNNitCalibration.h` and `Source/GrandpaNight/GNNitCalibrationWidget.inl` were
**not edited** — no confirmed finding needed a change there (the header half of M2 was already
correct on disk, and M4/M5/L1 are exercised entirely through the public widget API).

**Not run, per lane rules:** UBT, the Unreal editor, and every test. Every verdict below is a
reading of current source and of the installed UE 5.9 engine headers, plus the most recent
recorded suite run (`_staging/testrun_w98b_nullrhi.log`, 262/261/1 under `-nullrhi` with the one
intentional `GNChase` red). The orchestrator must build and re-run; this report claims no compile.

---

## Findings

| ID | Verdict | What changed (or why rejected) | Runtime risk |
|---|---|---|---|
| **M1** | **CONFIRMED — fixed** | `GNNitMathTests.cpp:437-472`. Production takes the linear segment at `C <= 0.04045` (`GNNitCalibration.cpp:195-197`), so the old assertions compared the linear branch to itself with a 1e-7 tolerance wider than the 1.6e-9 branch gap. The test now probes `std::nextafter(knee)` (the first float where the power segment runs), asserts the branch selection at the knee with **zero** tolerance, and compares the power-segment value against the linear limit: measured float32 deltas 1.6e-9 (EOTF, tolerance 1e-7) and 2.6e-8 (OETF, tolerance 1e-6, ~38× headroom for another libm). `<cmath>` added at `:80`. | None — test-only. A wrong exponent moves the probe ~0.019, so the assertion is genuinely load-bearing. |
| **M2** | **CONFIRMED (test half) — fixed** | `GNNitMathTests.cpp:529-586`. The header was **already corrected** at `GNNitCalibration.h:367-414` (table at `:381-383`: 137 / 99 / 71), which the finding's premise did not credit; that part of the premise is rejected in the body. The test half was real: its header still described the defect as open and its body pinned the withdrawn un-gamma'd 32/64 arithmetic. Rewrote the block, deleted the dead-arithmetic assertions, kept the three production `LinearToSRGB` assertions and the rounded-code assertions, and added the header's third row (`-4 EV` → 0.2773042 / code 71). | None — test-only; it now fails if the header's corrected table drifts from the curve. |
| **M3** | **CONFIRMED — fixed; one sub-claim REJECTED** | `GNNitMathTests.cpp:52-70` (register rewritten: four tests, green, `testrun_w98b_nullrhi.log:5057/5063/5069/5075`), and the four test headers at `:1404`, `:1552`, `:1635`, `:1725` retracted "RED ON PURPOSE" and the "not applied because the files are outside the task's editable set" claims. Stale project pointers remapped: `:793→:1114`, `:186→:359`, `:199/:207→:372/:380`, `:238-241→:485-491`, `:601-605→:922-926`, `:119-126→:131-138`, `:100-118→:114-130`, `:410-415→:422-427`, `:125→:137`, `:61-68→:68-80`, header `:225-228→:432-439`, `:193-196` retired (header now self-corrects at `:273-289`). **REJECTED sub-claim:** the engine citations `Clamp :594`, `Max :949`, `Min :971` are **correct** in the installed UE 5.9 tree — measured: `UnrealMathUtility.h:594` is the `return` of `Clamp`, `GenericPlatformMath.h:949` and `:971` are the returns of `Max`/`Min`; the reviewer's "actual" numbers (`:592-595`, `:944-950`, `:966`) are declaration spans. No engine citation was changed. | None — comments and pointers only. |
| **M4** | **CONFIRMED — fixed** | `GNNitCalibrationWidgetTests.cpp:138-203`. The test never touched a button. It now reads the real tree (`WidgetTree->FindWidget`, `UButton::GetIsEnabled`) and asserts: all of Next/Measure/Apply greyed before the session; Next+Measure live and Apply greyed once `BeginCalibration` runs; after walking `HandleNext` to `Done` (bounded loop, branch-independent), Next+Measure greyed and Apply live. The comment records the product truth: Next/Measure **start** a session via `EnsureSessionStarted` (`GNNitCalibration.cpp:901-907`, `:1011`, `:1141`); only `ApplyCalibrationAndClose` refuses (`:1191-1194`). Includes added at `:42-50`. | Test-only. On an HDR-capable *project* `BeginCalibration` would take the HDR branch and call `BeginHDROutputCalibration`; unreachable in this build because `r.AllowHDR` is `ECVF_ReadOnly` default 0 and the gate at `GNNitCalibration.cpp:687-690` forces SDR. |
| **M5** | **CONFIRMED — fixed** | `GNNitCalibrationWidgetTests.cpp:283-315`. Replaced the "either answer is acceptable" block with the deterministic implication `!(bProjectBlocks && bHDRAvailable)` — justified by the policy gate at `GNNitCalibration.cpp:687-690` — and, when the project blocks HDR, read `GNCalibNoticeText` from the built tree and assert the copy credits the project *configuration* and does **not** use the display-blaming sentence (`GNNitCalibrationWidget.inl:508-513`). | Test-only. The copy assertions run only on a project-blocked machine (this one); on an HDR-enabled build the honest notice is a different sentence. |
| **L1** | **CONFIRMED — fixed** | `GNNitCalibrationWidgetTests.cpp:342-369`. The old zero was guaranteed by `BeginCalibration` resetting `LastMeasuredNits` (`GNNitCalibration.cpp:815`), not by the failure path — and `MeasurePatchNits` itself does **not** clear an existing number. Added the real contract: seed a value with `SubmitManualNits(180)`, call `HandleMeasure()` (fails, no live window), assert `LastMeasuredNits == 0` — the clearing at `GNNitCalibrationWidget.inl:590-593`. The raw-call assertions stay, relabelled as end state, and the reachability bail is described as a different contract (`GNNitCalibration.h:762-767`, `GNNitCalibration.cpp:1013-1016`). | None — test-only. |
| **L2** | **CONFIRMED — fixed** | `GNNitMathTests.cpp:1077-1108`. Rewrote the comment that attributed the floor-wins result to UE's `Clamp` shape: production resolves it explicitly with `SanitizeToDomain` at `GNNitCalibration.cpp:436-440`. Added two discriminating assertions a bare clamp would fail — a NaN policy floor → 100, a NaN display ceiling → 100 (`:1105-1108`). Citations to the header updated to `:432-439` / `:423-430`. | None — existing behaviour is what is now pinned. |
| **L3** | **CONFIRMED — fixed** | `GNNitMathTests.cpp:664-670`. Removed the bare `FMath::Log2(100) == 6.6438560` assertion (it pins the engine, cannot detect any change in this file) and reworded the block so the detecting assertions are named: the 100/203/1000-nit anchors. One assertion remains, evaluated through production at the 100-nit anchor. | None — test-only. |
| **L4** | **CONFIRMED — fixed** | `GNReflexRowTests.cpp:490-526`. Replaced the hand-copied `AllKinds[]` with reflection over `StaticEnum<EGNSettingKind>()`: every reflected member must appear exactly once, and `Rows.Num() == ReflectedKinds` closes the other direction (no extra/duplicate row). `_MAX` skipped defensively; generated header measured: 17 entries, no MAX today. Ordinal citation `:239-247→:241-248`. | None — product untouched. A new enum member can no longer hide from the test. |
| **L5** | **CONFIRMED — fixed** | `GNReflexRowTests.cpp:1049-1199`. (a) `TargetOption` starts at `INDEX_NONE` and an availability assertion replaces the silent default-to-0, which could select the row's current option. (b) The test now parses `changed=` from every receipt line of the row and requires at least one `changed=1`, with two documented exemptions: the Nanite skip measured *during this row* (`settings nanite SKIPPED`, `GNGameUserSettings.cpp:1438-1447`) and the Low-tier VSM↔CSM substitution (`:1449-1452`, only when neither side is RayTraced). The `after == live` cross-check and the ≥3-of-4 headline are kept. | This is the only test change that can newly fail on a differently configured machine: a selectable row with no second available option, or one that legitimately writes nothing outside the two exemptions, now fails instead of passing vacuously. On the recorded machine all four rows emit `changed=1` lines (`testrun_w98b_nullrhi.log:6789-6805`), so the run stays green. |
| **L6** | **CONFIRMED — fixed** | `GNReflexRowTests.cpp:419-460` adds `FUserSettingsFieldGuard`, restoring the live singleton's `GIMode` / `ReflectionsMode` / `ShadowsMode` / `NaniteEnabled`; test 6 now takes it plus a `FCVarRestorer` for the same ten cvars test 4 uses (`:963-987`), so the process no longer inherits the four committed choices. Comment cites `GNMenuSystem.cpp:1497-1503` and the setters at `GNGameUserSettings.h:463-472`, `:528`, `:536`. | Test-only. Residual: `SetNaniteEnabled` leaves the private `bGNNaniteSurfaceOwned` flag set (no setter); documented in the guard. |
| **L7** | **CONFIRMED — fixed (product)** | `GNNitCalibration.cpp:881-907`. `BeginCalibration` called `RefreshDisplay()` twice on the SDR branch (once inside the `else`, once unconditionally). The single call is now hoisted **before** both branch events, so exactly one refresh runs and it still precedes `OnSDRFallbackNotice` / `OnStepChanged`. | The only product change. Observable output is identical (the call is idempotent); the only ordering change is `RefreshDisplay` before `PushWorkingHdrValues` on the HDR branch, and `RefreshDisplay` reads none of the working values that `PushWorkingHdrValues` writes (`GNNitCalibrationWidget.inl:496-562`). Unreachable on this machine anyway (HDR policy gate). |

---

## Rejected with evidence

- **M3 sub-claim — the engine line citations are stale.** Measured against the installed UE 5.9
  headers: `E:\fortnite\UE_5.9\Engine\Source\Runtime\Core\Public\Math\UnrealMathUtility.h:594` is
  the `return` inside `Clamp`; `GenericPlatformMath.h:949` and `:971` are the `return`s of `Max`
  and `Min`. The reviewer's replacement numbers are the declaration spans, not the return lines.
  The citations were left as they are.

No finding was rejected outright: all twelve described real defects in the current files. The
counts below therefore reflect twelve fixes, with the single sub-claim above rejected.

---

## Verification performed (and not performed)

- Re-read every citation in the four test files against the current `.cpp`/`.h` before using it;
  the remaps are listed under M3.
- Checked each new symbol against the installed engine tree: `UUserWidget::WidgetTree` public,
  `UWidgetTree::FindWidget`, `UWidget::GetIsEnabled`, `UEnum::GetNameStringByIndex` / `GetValueByIndex`,
  `std::nextafter(float,float)`, `FMath::Clamp`/`Max`/`Min` return lines.
- Numeric checks run in float32 (numpy): knee continuity 1.63e-9 / 2.61e-8; OETF code values
  0.5370987 / 0.3885728 / 0.2773042 → codes 137 / 99 / 71.
- **Not** compiled and **not** executed. The one product change (L7) must be built by the
  orchestrator; the new M4/M5 widget assertions and the L5 `changed=` gate are the most likely
  places for a compile or environment surprise, and the new guards in L6 change teardown order.

---

**Fixed 12 of 12; rejected 0 findings (1 sub-claim inside M3 rejected with engine-source evidence).**
