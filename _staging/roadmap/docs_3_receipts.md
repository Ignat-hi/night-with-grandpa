# DOC-3 — latest receipts and the UNVERIFIED register

Repo root `E:\GNight`. Measured 2026-12-07 against HEAD `b0cb55e` (working tree clean
except `_staging/roadmap/`). Read: `BUILD_REPORT.md`, `Research/RESEARCH_INDEX.md`,
`_staging/w99_review_LEDGER.md`, `Research/handover_2026-11-26.md`, and the ten newest
receipt-like files under `Research/` + `_staging/`. Every count below was re-derived
from the file, not inherited.

## Summary

- **The current authority is the w99 wave, not `BUILD_REPORT.md` or `AGENTS.md`.** HEAD is
  `b0cb55e` on UE **5.9** (CL 60738873); the same build produced the final suite receipt.
- **Final suite: 270 found / 268 Success / 2 Fail, MISSING 0** (`-nullrhi`). Independently
  counted from the run's own lines: 268 `Result={Success}`, 2 `Result={Fail}`, 270
  `Test Completed.`, one `**** TEST COMPLETE`.
- **Both reds are by design, not two product bugs.** `Cloth.SimConstraintsAreAuthored` is red
  until `CA_GN_Cloak` is re-authored (E1 staged, never run); the chase-geometry gate is a
  documented red-on-purpose contract whose residual is level geometry.
- **Migration status is "build-green, not gameplay-verified".** Editor and Shipping both
  build green, 673/673 content packages resaved; no RHI suite, no PIE, no cook/pak, and no
  render-gate frame exists on 5.9.
- **The w99 review wave is real work with gate evidence:** 32 read-only reports, 468 reported /
  463 unique findings (62 HIGH), implemented in five file-exclusive waves, each gated by a
  build and a suite run. B4's headline "38 FIXED" is an arithmetic slip (33 FIXED / 1 PARTIAL
  / 5 DEFERRED; its tables are authoritative).
- **The highest-value next action is E1** — everything is staged (driver, wrapper, brief,
  acceptance gates) and it should turn one of the two reds green.
- **The docs are pre-migration.** `AGENTS.md` contains **zero** occurrences of "5.9" and zero
  of "w99"; `BUILD_REPORT.md`'s newest block is 2026-10-04 and its title still says UE 5.8.3;
  `README.md` mtime 2026-10-17; `RESEARCH_INDEX.md` is a 2026-09-25 snapshot of 30 documents.
- **`BUILD_REPORT.md` §0.13.9 does not exist.** Four files cite it as the UNVERIFIED register;
  the file's sections are only §0.1–§0.5. The pointer chain is broken, not the register "empty".

## DONE / FIXED

Confidence: **HIGH** = gate receipt (build/suite log line); **MED** = verified at source plus a
green build/suite, no behavioural run; **CLAIMED** = lane report only.

| Item | Evidence citation | Confidence |
|---|---|---|
| UE 5.9 Editor build green | `_staging/w99_build_editor_2.log:86-89` `Result: Succeeded`, 15 actions, 77.75 s (quoted `Research/handover_2026-11-26.md:162`) | HIGH |
| UE 5.9 Shipping link green | `_staging/w99_build_shipping_1.log:138-141` `Result: Succeeded`, 83 actions, 320.36 s; on disk `Binaries/Win64/GrandpaNight-Win64-Shipping.exe` 190,835,712 B, mtime Dec 6 19:26 | HIGH |
| Content resaved to 5.9 | `_staging/w99_resave_runner3.log:32` `RESAVE_LOG loading=673 resaving=673 saved=673 critical_errors=0` | HIGH |
| 9 NVIDIA plugin manifests 5.8.0→5.9.0 | `_staging/w99_review_LEDGER.md:145` (attempt 1 gated on `EngineVersion 5.8.0`; "fixed to 5.9.0"); `Config/DefaultEngine.ini:373` comment | HIGH |
| Final w99 suite | `_staging/testrun_w99w5_nullrhi.log:2862` `Found 270 automation tests based on 'GrandpaNight+NightWithGrandpa'`; 268/2/270 by my count; `:7268` `**** TEST COMPLETE. EXIT CODE: -1 ****` | HIGH |
| Every wave gate build-green | wave2 `_staging/w99_wave2_build2.log` (`Result: Succeeded`, 34/34 actions); wave3 `w99_wave3_build3.log`; wave4 `w99_wave4_build2.log:63`; wave5 `w99_wave5_build3.log:60` `Result: Succeeded` | HIGH |
| Review triage complete | `_staging/w99_review_REGISTRY.md` rev 2; `w99_review_LEDGER.md:16-22` `468 reported / 463 unique = 62 HIGH / 159 MED / 240 LOW / 2 INFO / 5 routed-ungraded` | HIGH |
| Settings BUG-1 (pre-fix profile loads as player-owned) | `Source/GrandpaNight/GNGameUserSettings.cpp:2273` `return bGNDLSSSurfaceOwned && GNDLSSOwnershipSchema >= GNDLSSOwnershipSchemaCurrent;`; `:3194` `bGNDLSSSurfaceOwned = GIsRunning;`; regression test green `testrun_w99w5:7187` `Result={Success} Name={PreFixProfileLoadsConfigOwned}` | HIGH (fix + green test); load-bearing by revert **not** proven |
| Settings R2 — ownership latch moved after refusals | `GNGameUserSettings.cpp:2293-2294` `⛔ R2 — THE LATCH IS NOT AT THE TOP ANY MORE`; refusal arms `:2310`, `:2322`, accepted latch `:2336-2337` | MED |
| Settings R1 — delegate handle stored + guarded | `GNGameUserSettings.cpp:846` `if (!HasAnyFlags(RF_ClassDefaultObject) && !EngineLoopInitCompleteHandle.IsValid())`; `:852` `AddUObject`; `:858` `⛔ R1 — ONLY THE ACTIVE SETTINGS OBJECT MAY APPLY` | MED |
| Settings N1 — three enum switches got refusal arms | `GNGameUserSettings.cpp:1807`, `:1887`, `:1969`, each headed `N1 —` | MED |
| B18 / RV17-M4 — legend rows carry their own action identity | `Source/GrandpaNight/GNCharacter.h:105` `ActionName`; `GNCharacter.cpp:362` written by construction; suite green `testrun_w99w5:6909` `RowCarriesItsOwnAction` | HIGH |
| B19 / RV21-3 — loading lockup rows published by the product | `Source/GrandpaNight/GNLoadingScreen.h:940` `GNLoadingLockupRows()`; `.cpp:700`; commit `a4edfc3` says the test asserts the design's running sum | MED |
| B13-06 — a refused CloseMenu cannot run on NightResult | `Source/GrandpaNight/GNMenuSystem.cpp:992-997` guard `result-page-owns-the-frame`, RAII depth latch `:966-974`; both sanctioned exits `:1424-1428`, `:1458-1462`; ledger `:623-634` | MED |
| B12 — 5.9 shared Lumen cvar reconciled; settings receipt test green | `testrun_w99w5:7153` `Result={Success} Name={MenuRowsEmitCVarReceipts}`; mechanism ledger `:295-307` (`bGILumenBackendChosen`) | HIGH |
| B15 — physmat refusal test declares its expected Error log | `Source/GrandpaNight/Tests/GNPhysicalMaterialTests.cpp:332` `AddExpectedError`; ledger `:414-416` | HIGH |
| Plugins: B10/B11 51 findings confirmed fixed; P1 dead permutation removed | ledger `:518-533` `51 findings, ALL CONFIRMED-FIXED, 0 new defects`; P1 `DILATE_MOTION_VECTORS|FDilateMotionVectorsDim` = 0 hits, ledger `:468-485` | MED |
| Navmesh live pair is 44 / 196, and the mesh renders to it | `Config/DefaultEngine.ini:936` `AgentRadius=44.000000,AgentHeight=196.000000`; `GNThreat.cpp:891` `InitCapsuleSize(44.0f, 98.0f)`; suite green `testrun_w99w5:6160`, `:6183` | HIGH (values measured; no 5.9 bake log) |

## OPEN / NOT DONE

| Item | Last-known state | Evidence citation | What remains |
|---|---|---|---|
| **E1 — cloak sim-constraint repair** | RED; 693 of 3716 dynamic verts untethered, all 3023 tethers anchor on a dynamic vertex | `testrun_w99w5:3876` `Result={Fail} Name={SimConstraintsAreAuthored}`; `:3877` `untethered=693 bad_anchor=3023`; package `_staging/w99_E1_brief.md:13-38`; **no `_staging/w99_e1_clothfix.log` exists** | Run `_staging/w99_e1_clothfix_go.ps1`; accept on `untethered==0`, `badAnchor==0`, byte-idempotence |
| **Chase geometry gate** | RED on purpose; the residual is level geometry | `testrun_w99w5:4958`; `Source/GrandpaNight/Tests/GNChaseTests.cpp:2164` `CONTRACT NOT EXERCISED … RED on purpose` | Map-backed fixture (load `L_ParkNight`/`L_TowerNight` once) or a PIE CHASE_2 ladder climb |
| **RHI-population suite** | Not run in the whole w99 wave | Dec `_staging/testrun_*` files are all `-nullrhi`; last RHI measurement is 5.8-era `263/262/1` (`AGENTS.md:699`) | Run the suite without `-nullrhi`; render tests are ABSENT under nullrhi |
| **PIE / gameplay on 5.9** | NOT RUN | `Research/handover_2026-11-26.md:526` `PIE / gameplay on 5.9: NOT RUN`; no December PIE log on disk | A park night with a real pawn; re-prove chases, nav, audio |
| **Cook / package on 5.9** | NOT RUN | handover `:527` `Cook/package on 5.9: NOT RUN`; 6 `.pak` files exist, newest 2026-11-23 (`_ship/Beta1`); no December pak | Cook + package; archive a 5.9 build |
| **Render gate on the w99 UI work** | Not performed | 0 PNGs under `Research/` + `_staging/` newer than 2026-12-01 (measured) | Capture and read the changed screens (AGENTS §4.1) |
| **Docs updated per evidence** | Not done | `AGENTS.md`: 0 hits "5.9", 0 hits "w99", 8 hits "192"; `BUILD_REPORT.md:1` `UE **5.8.3**`, newest block `:3` `2026-10-04`; `README.md` mtime Oct 17; `RESEARCH_INDEX.md` Sep 25 | Rewrite engine/version/test/nav/cloth claims; wave-5 plan `:85` already lists it |
| **B4 deferrals (6)** | 5 DEFERRED + 1 PARTIAL | ledger `:76` | RV07-F6 (unused `PlayerForward`), RV07-F7 (inert `StimuliSource`), RV08-4 (listen/sprint economy), RV08-5 (chase stamina not restored), RV08-10 (`UpdateFloorContainment` ignores its param), RV10-F10 (`FloorZ` has no rescue) |
| **B6 deferrals (3)** | DEFERRED | ledger `:78` | RV15-F7 (dead `FGNMenuStyle`), RV15-F10 (unread `FAppearance` fields), RV15-F11 (two button styles) |
| **RV18-F16** | PARTIAL | ledger `:75`; `_staging/w99_review_RV18.md:486` | In-suite idempotency / duplicate-key / asset-size coverage — needs the re-author run |
| **RV13-1 / RV13-9** | REPORT-ONLY / DEFERRED | ledger `:77` | Product decision on the output-stage fold; binaural auto-path needs an owner-chosen settings row |
| **B9 generator outputs** | Code fixed, artifacts unchanged | ledger `:82` `Code-only: the shipped WAVs and the painted face texture are unchanged until the generators are re-run — owner decision` | Re-run generators or accept |
| **Resave visual pass + engine restore** | Commandlet only; engine install modified | handover `:520-522`, `:535` (~5,414 engine packages rewritten by attempt 2) | Open the four levels in 5.9 and look; decide on a launcher verify/reinstall |
| **V1 residuals D1/D2 + R3** | Not in the S1 brief | ledger `:561-570` | Config-owned branch and live-read getter arms are unreachable in the shipped build; `bVerify=false` OFF writes are a documented risk |
| **Ask-eyes skill (Track 3)** | Docs name the old model/server; receipt missing | handover `:417`+ item 10, `:556` (promised `Research/eyes_skill_upgrade_2026-11-26.md` does not exist) | Update `SKILL.md`/`REFERENCE.md`, run end-to-end, write the receipt |
| **189 launch scripts on the dead 5.8 path** | Fail closed ("path not found") | ledger `:51-63` | Retarget only when a lane needs one; not a mass edit |
| **Cloak visual verdict by a human** | Not done | `Research/w300_cloak_and_196cm_2026-11-23.md:204` `A human has not looked at the cloak on a monitor` | LO looks at the shipped frames / PIE |

## CONFLICTS / UNVERIFIED

- **`BUILD_REPORT.md` §0.13.9 is a dead pointer.** `AGENTS.md:809` ("Nine-item `UNVERIFIED`
  register: `BUILD_REPORT.md` §0.13.9"), `AGENTS.md:833`, `README.md:891`, `README.md:2122`,
  `docs/topic/known-false-claims.md:62`, `docs/topic/levels-and-art.md:111` all cite it; the
  current file has only §0.1–§0.5 (`grep '^## 0.'` → `:1554, :2345, :2417, :2445, :2585`).
  Treat the register as lost, not as "all clear".
- **`AGENTS.md` §2.4 is wrong twice.** It says `44/192` and `InitCapsuleSize(44.0f, 96.0f)`
  (`AGENTS.md:220`) and "File is **919 lines**" (`:49`); live is `44/196`
  (`Config/DefaultEngine.ini:936`) with a 938-line ini and `InitCapsuleSize(44.0f, 98.0f)`
  (`GNThreat.cpp:891`). The config's own comment was fixed to say 44/196 (`:928-936`).
- **`BUILD_REPORT.md` is two months and one engine stale.** Title `UE **5.8.3**`; newest receipt
  2026-10-04 with suite `207/203/4`; it still calls `CA_GN_Cloak` a `5 279 B` stub — the asset
  is now **1,401,344 B** (mtime Dec 6 19:56).
- **`RESEARCH_INDEX.md` is a 2026-09-25 snapshot** (30 docs; there are now 60+ `.md`), and it
  still repeats retracted claims (e.g. "controls are not bound", retracted 2026-09-26 at its own
  `:129`).
- **The ledger stops before the wave-5 gate.** Its last line (`:749`) is B18; the wave-5 suite
  receipt is commit `b0cb55e`, whose only payload is `_staging/testrun_w99w5_nullrhi.log.copy`.
- **The first wave-5 commit message is superseded.** `_staging/w99_wave5_commit_msg.txt` says S1
  and B19 "were interrupted mid-lane"; follow-up `a4edfc3` completed them and `w99_wave5_build3.log:60`
  is green. Do not quote the interruption as final state.
- **S1's regression test is green but its load-bearing status is unproven.** No revert log exists
  for `PreFixProfileLoadsConfigOwned`; w92/w93/w98 all have revert receipts, w99's S1 does not.
- **`270` is a `-nullrhi` roster only.** Render tests are ABSENT from it, so no RHI count can be
  paired with it; no post-migration RHI number exists.
- **The last runtime gameplay proofs are 5.8-era.** `w92_end_of_night` (2026-11-05),
  `w93_chase_lure` (2026-11-05), `w98_grandpa_artifacts` (2026-11-08), `w299`/`w300`
  (2026-11-22/23) were all measured before the 5.9 migration; none has been re-run on 5.9.
- **Observed, not explained:** `testrun_w99w5:7267` `Shutting down. ExitCode=-1 GIsCriticalError=0`.
  The verdict rests on the two explicit `Result={Fail}` lines, not on this field.

## Notes for the synthesizer

1. **Source ranking:** `_staging/w99_review_LEDGER.md` + `testrun_w99w5_nullrhi.log` + commits
   `a4edfc3`/`b0cb55e` > `Research/handover_2026-11-26.md` > w92/w93/w98/w299/w300 (5.8 runtime)
   > `BUILD_REPORT.md` / `AGENTS.md` / `README.md` (pre-migration; numbers unusable).
2. **The only suite number to quote is `270 found / 268 Success / 2 Fail`, `-nullrhi`, MISSING 0.**
   Everything else (262/261/1, 269/267/2, 207/203/4, 100/100, 178/178, 184/184) is superseded.
3. **Do not report "2 failing tests" as two defects.** One is a staged asset repair (E1); the
   other is an intentional red whose text says the residual is level geometry.
4. **Describe the migration as "build-green, gameplay-unverified".** Shipping links but no pak,
   no PIE, no render, no RHI suite on 5.9.
5. **E1 is the cheapest real win** and is fully specified: `_staging/w99_E1_brief.md`,
   `_staging/w99_e1_clothfix.py`, `_staging/w99_e1_clothfix_go.ps1`.
6. **Treat the docs as a work item, not a source.** `§0.13.9`, 44/192, the 5,279 B cloak and the
   262/261/1 suite are four concrete false pointers a roadmap must not inherit.
7. **When a roadmap line needs evidence, prefer gate logs over lane reports.** Lane reports are
   self-reported; the orchestrator verified them at source (grep/read), but only the build/suite
   logs are behavioural receipts.
