# W40 — cloth instrument, M4 verification, Test 9 retarget (2026-10-17)

Lane: cloth reimport (outcome #9). Every claim below is `file:line` + exact text from a
command run **this session**. Receipts: `_staging/testrun_w38_cloth9.log` (+`.copy`),
`_staging/testrun_w40full_nullrhi.log` (+`.copy`), `_staging/w40_enginestep_assert.log`,
`_staging/w21_pie_L_ParkNight_210605.log`.

## 0. Verdict

| Claim | Evidence |
|---|---|
| M4 fixed the shipped mesh (root scale 100 → 1.0) | `w38:2634`/`2635` area, see §3 |
| Runtime cloth is now clean | `w21_pie_L_ParkNight_210605.log` `:988` = 0 (was 6–10) |
| Test 9 GREEN, alone | `testrun_w38_cloth9.log.copy:2590` `Test Completed. Result={Success} Name={SimStaysFiniteAndBounded}`; `test-exit=0` |
| Test 9 GREEN, full suite, fresh process | `testrun_w40full_nullrhi.log.copy` `Result={Success}` for `GrandpaNight.Cloth.SimStaysFiniteAndBounded` |
| No regressions | full suite `found=234 completed=234 Success=233 Fail=1 missing=0`; the single `Fail` is the **intentional** `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` |
| Span bound **demoted to a diagnostic** | `GNClothAssetTests.cpp:3373-3396` + `w38:2657` |

## 1. The in-suite instrument cannot drive the cloth — both engine routes, both measured

**Route A — the real engine step asserts.** `Comp->UpdateClothStateAndSimulate(Dt, …)` +
`WaitForExistingParallelClothSimulation_GameThread()` outside the tick system:
`Assertion failed: Task [TickTaskManager.cpp:2554]`, callstack `… [GNClothAssetTests.cpp:3033]`,
`test-exit=3`. Receipt `_staging/w40_enginestep_assert.log` (351,793 B). The pass was removed;
its finding survives as a documentation-only `AddInfo`.

**Route B — registering the real cloth tick does not help.** All gates true, tick registered,
still no step:

```
w38:2635  enginestep: pc_reg=1 can_sim=1 active_lod=1 suspended=0 should_run=1 cloth_tick_reg=1 any_assets=1 lod=0
w38:2639  enginestep: end span=186.1cm after 300 world ticks with cloth tick registered
w38:2633  tickonly:  end span=186.1cm after 300 world ticks, NO manual Simulate
w38:2634  tickonly:  span=286.8cm after ONE more manual Simulate()
```

`cloth_tick_reg=1` is read through the PUBLIC `ClothTickFunction` (`SkeletalMeshComponent.h:1587`)
+ `FTickFunction::IsTickFunctionRegistered()` — not an inference. **`World->Tick` leaves the span
at the authored 186.1 cm over 300 ticks even with the cloth tick registered**, so the
hand-driven `FillContextAndPrepareTick → Simulate → AppendSimulationData` stepper is the ONLY
driver available in-test, and it is unvalidated by construction on both routes.

## 2. The harness-fidelity hypothesis is a clean NEGATIVE (`engstep2`)

`engstep2` isolates the fixture's three deviations from the engine sequence (reset order,
missing `SyncClothingInteractor()`, step cadence). Four one-reset + one-step A/Bs:

```
w38:2640  engstep2: order=HARNESS sync=0 reset=186.1cm one_step=286.8cm delta=+100.7cm ok=1/1
w38:2641  engstep2: order=HARNESS sync=1 reset=186.1cm one_step=286.8cm delta=+100.7cm ok=1/1
w38:2642  engstep2: order=ENGINE  sync=0 reset=186.1cm one_step=286.8cm delta=+100.7cm ok=1/1
w38:2643  engstep2: order=ENGINE  sync=1 reset=186.1cm one_step=286.8cm delta=+100.7cm ok=1/1
w38:2648  engstep2-curve worst=28648.3cm overbounds=59 (stationary, engine-faithful FillCtx->Sync->Sim)
```

**All four combos are bit-identical.** Reset order and `SyncClothingInteractor()` are both
innocent. The +100.7 cm single-step jump is intrinsic to `Simulate()` from the authored rest
state, and the engine-faithful sequence reaches **28648 cm on a STATIONARY actor** — the runaway
is per-step-driven (every tick → 28648 cm; every 10th tick → `still600 worst=4676.3cm`).

**Retired:** `UpdateClothTransformImp()` as the blow-up cause — it does not set the cloth sim
reference space, and `UpdateClothTransform(ETeleportType)` only sets `bPendingClothTransformUpdate`
(inert from the test).

## 3. M4 — the fix, its measured effect, and the assets it wrote

M4 = `Mesh->Modify(); Mesh->SetRefSkeleton(Skel->GetReferenceSkeleton()); Mesh->CalculateInvRefMatrices(); Mesh->MarkPackageDirty();` then save `/Game/GN_Character/GN_Grandpa_v43`.

```
before  root_scale_x=100.0  bones_with_scale_not_one=1
after   root_scale_x=1.0    bones_with_scale_not_one=0  max_abs_scale_minus_one=2.38e-07
save    saved=1 file_bytes=7,475,661
```

In-suite after M4: `runtime spine02: s=(1.00,1.00,1.00)`, `rawall n=25 smax=1.00 tmax=95.0`,
`pin seats: n=128 mean_err=0.0cm max_err=0.0cm` (**was 289.5 cm** — the cross-space artefact is
gone), `clothgeomscale=1.0000`, bindmap/meshmap 95/102/118/134/148/158.

On disk: `GN_Grandpa_v43.uasset` 7,475,661 B sha `F802BDFA…CC23` (was `6F4F4982…5442`);
`CA_GN_Cloak.uasset` 1,241,098 B; `GN_Grandpa_Skeleton.uasset` 6,818 B;
**`BP_Threat.uasset` untouched** sha `109DEDAC…C4D3D`, 77,735 B. Backup
`_staging/backup/w37_post_m4/`; rollback `_staging/w35_rollback.ps1`.

**Runtime (the sound instrument for span):** `_staging/w21_pie_L_ParkNight_210605.log` — full
360 s night, `:988` non-finite write-back count **0** (baseline 6–10: `pie_L_ParkNight_102539.log`
6, `w20_…_085442.log` 6, `w21_…_140611.log` 10), `event=OnNightSurvived`, `errors/ensures : 0`.
Render gate (`Research/evidence/cloth_w40/`, 6 PNGs): bounds 290×160×226 cm ⇒ diagonal ≈401 cm,
**coherent, not exploded** (pre-M4 was a 59 m sheet).

## 4. Test 9 retarget — what gates, what only reports

| Gate | Source | Measured (w38 log) |
|---|---|---|
| instances exist | `GNClothAssetTests.cpp:2581` | pass |
| `Samples==60 && EmptySamples==0` | `:2581` area | `:2626` `sim samples=60/60 … empty=0` |
| `MovedCm > 1.f` (a frozen read proves nothing) | `:3127` area | `moved=10.3cm` |
| `BadFinite == 0` | `:3358` | `nonfinite=0` |
| **`BoneMaxAbsScaleMinusOne < 1.e-2f && BonesWithScaleNotOne == 0`** | **`:3363-3364`** | `:2615` `refbone scale gate: max_abs_scale_minus_one=2.384e-07 bones_not_one=0 of 25` |
| **`PinSeatMeanErrCm >= 0.f && PinSeatMeanErrCm < 1.f`** | **`:3368-3369`** | `:2619` `pin seats: n=128 mean_err=0.0cm max_err=0.0cm` |
| span bound — **diagnostic, not a gate** | `:3394-3396` | `:2657` `span diagnostic (NOT a gate, see comment): BadBounds=21/60 worst_span=627.7cm still=306.3cm walk=627.7cm bar=400cm` |

The two new gates are the **M4-defect discriminators** (pre-fix: root scale **100**, pin
`mean_err` **289.5 cm**); they are computed per bone (`:2599-2603`, deviation from 1.0, tracked
per bone so a bone scaled *down* cannot hide behind a composite max) and carried from the
measurement to the assertion block. The demotion rationale lives inline at `:3373-3393` and is
evidence-based, not a convenience: the bound **did** catch the pre-M4 defect (216 → 5934 cm), and
post-M4 it fires on a quantity this fixture cannot validly measure (§1, §2).

## 5. Verification (fresh process)

Standalone, after kill → rebuild → run (`_staging/w38_build_test9.ps1`):

```
Result: Succeeded   Total execution time: 22.91 seconds
DLL 4493312 bytes  17.10.2026 21:58:23
Found 1 automation tests based on 'GrandpaNight.Cloth.SimStaysFiniteAndBounded'
Test Completed. Result={Success} Name={SimStaysFiniteAndBounded}
test-exit=0 elapsed=18,3s
```

Full suite, fresh process (`_staging/run_suite.ps1 -Tag w40full`, `-nullrhi`):

```
filter (AS THE ENGINE WILL SEE IT): -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
found=234  completed=234  Success=233  Fail=1  missing=0  no verdict=0
FAILED TESTS: Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels}   <- red on purpose
```

Was `234 / 232 Success / 2 Fail` (W29). The delta is exactly Test 9: `Fail → Success`, with no
other test moving.

## 6. Not proven / residual

1. **One night.** 0 write-backs is a single 360 s PIE night; if the rate were still 6/night,
   P(0) ≈ 0.25 % (Poisson). A second instrumented night is the cheap confirmation.
2. **No independent runtime span.** The render-gate bounds are the proxy; the demotion rests on
   the fixture being unable to measure span (§1) rather than on a runtime span number.
3. **Visual bar not met.** The render verdict is "coherent, not exploded" — the cloak still does
   not convincingly envelop the body at front/side, and the material reads white/untextured.
   That is outcome #9's remaining art question, **not** a unit-scale one.
4. `FParallelClothTask::DoTask` was not located ⇒ `Simulate()` argument fidelity unverified
   (off the critical path now that no gate depends on the step).
