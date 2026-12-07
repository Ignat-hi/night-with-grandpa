# w99 review — REGISTRY (triage of RV01–RV32)

Revision 2 (final) — 2026-12-06. Compiled by the read-only triage lane; this file is the only write.
Supersedes revision 1 on disk, which predated RV03/RV32 and the team-lead ownership updates.

Inputs: all 32 `_staging/w99_review_RV*.md` reports (RV01–RV32), `_staging/w99_review_LEDGER.md`,
`_staging/w99_wave2_dispatch.md` (binding for wave-2 ownership and roster), and targeted re-reads
of the current source tree for the highest-severity claims (§5).

Inventory evidence: `Glob _staging/w99_review_RV*.md` now returns **32 files, RV01–RV32**.
Revision 1 called RV03/RV32 absent; both were delivered later, read in full this pass, and are
included. RV07, RV14, RV16, RV17, RV21 and RV31 were re-checked after their mid-write state; all
are complete (each ends with a `Found N issue(s)` line). **None is INCOMPLETE.**

**Number correction (this revision).** Revision 1's header said "30 reports, 411 findings —
58 HIGH / 141 MED / 212 LOW". That did not match its own per-lane table, which sums to
**423 findings — 59 HIGH / 150 MED / 213 LOW + 1 INFO**. The 411 was an arithmetic slip in the
header and was inherited into the LEDGER and the wave-2 dispatch; those references are stale.
With RV03 (11) and RV32 (34) added, the wave is **468 reported findings: 62 HIGH / 159 MED /
240 LOW / 2 INFO / 5 routed-ungraded**. Deduplicating the two corroborated groups (RV03-F7 =
RV17-L9; RV30/RV31's four shared findings) gives **463 unique findings**.

**Post-triage state, recorded the same day.** After this registry's sections were compiled, the
LEDGER records: **IMPL-RV24-NitReflex DONE 12/12, files released** (`_staging/w99_impl_RV24.md`;
one sub-claim rejected with engine evidence — §6) and **W99-Config-Implement DONE** (the two
routed RV32 findings are applied in the tree). That release satisfied the dispatch's B8b
condition and the LEDGER lists **B8b dispatched**, so the running set is B1, B2, B3, B4, B5, B6,
B8a, B8b, B9. RV24's twelve findings are recorded as implemented, not as a new batch, and the
Config lane's closure leaves RV32-L-18's three bullets orphaned (D9).

Severity normalisation: BLOCKER/CRITICAL/MAJOR→HIGH; MEDIUM/MED-LOW/LOW-MEDIUM→MED; LOW/NIT→LOW.
Counts below are each report's own findings, not the unique count, unless stated.

Per-finding detail (path, line, one-sentence claim, CODE/TEST) lives in the RV reports; this file
indexes them by lane, file cluster and batch. Cluster rows on `Source/GrandpaNight/*.cpp/.h` are
**CODE**; `Source/GrandpaNight/Tests/*` are **TEST**; `.tools/audio/*` and `Art/WIP/*` are
**TOOLING**; `Config/*.ini` is **CONFIG**.

---

## 1. Summary table

| Lane | Scope (files reviewed) | Complete? | Findings | H / M / L |
|---|---|---|---|---|
| RV01 | `GNClothCollectionAuthor.cpp/.h` | yes | 13 | 1 / 6 / 6 |
| RV02 | `GNGameUserSettings.cpp/.h` | yes | 10 | 2 / 4 / 4 |
| RV03 | `GNMenuWidget.cpp/.h` | yes | 11 | 1 / 1 / 8 (+1 INFO) |
| RV04 | `GrandpaNightGameMode.cpp/.h` | yes | 11 | 1 / 4 / 6 |
| RV05 | `GNAudioDirector.cpp/.h` | yes | 15 | 3 / 6 / 6 |
| RV06 | `GNMenuSystem.cpp/.h` | yes | 15 | 0 / 4 / 11 |
| RV07 | `GNThreat.cpp/.h` | yes | 12 | 0 / 3 / 9 |
| RV08 | `Character/GNCharacter.cpp/.h` | yes | 11 | 1 / 3 / 7 |
| RV09 | `GNLoadingScreen.cpp/.h` | yes | 11 | 4 / 3 / 4 |
| RV10 | `GNVerbDriver.cpp/.h` | yes | 16 | 0 / 9 / 7 |
| RV11 | `GNNitCalibration.cpp/.h` + `GNNitCalibrationWidget.inl` | yes | 16 | 5 / 6 / 5 |
| RV12 | `GNCutsceneEndpoint.cpp/.h`, `GNCutsceneReceiver.cpp/.h` | yes | 11 | 3 / 3 / 5 |
| RV13 | `GNPhysicalMaterialAuthor.cpp/.h`, `GNSpatialDownmix.cpp/.h` | yes | 20 | 7 / 6 / 7 |
| RV14 | `GNVoiceSubsystem`, `GNAudio24`, `GNAudioPlayMap` (.h/.cpp each) | yes | 12 | 0 / 3 / 9 |
| RV15 | `GNMenuButtonAnim.h/.cpp`, `GNMenuStyle.h/.cpp` | yes | 13 | 2 / 6 / 5 |
| RV16 | `GNUIStatics`, `GNHudWidget`, `GNSubtitleWidget`, `GNShotDirector`, `GNMenuPlayerController` | yes | 11 | 2 / 2 / 7 |
| RV17 | `Tests/GNMenuWidgetTests.cpp` | yes | 21 | 6 / 6 / 9 |
| RV18 | `Tests/GNClothAssetTests.cpp` | yes | 16 | 1 / 9 / 5 (+1 INFO) |
| RV19 | `Tests/GNAudioDirectorTests.cpp`, `GNAudioFootstepTests.cpp`, `GNAudioVolumeTests.cpp` | yes | 7 | 2 / 3 / 2 |
| RV20 | `Tests/GNChaseTests.cpp`, `GNTerminalStateTests.cpp` | yes | 12 | 1 / 4 / 7 |
| RV21 | `Tests/GNLoadingScreenTests.cpp`, `GameplayHomeTests.cpp` | yes | 17 | 1 / 8 / 8 |
| RV22 | `Tests/GameplayParkTests.cpp`, `GameplayFactoryTests.cpp` | yes | 24 | 4 / 11 / 9 |
| RV23 | `Tests/GNFearToolsTests.cpp`, `GNNThreatCollisionTests.cpp` | yes | 16 | 3 / 8 / 5 |
| RV24 | `Tests/GNNitMathTests.cpp`, `GNNitCalibrationWidgetTests.cpp`, `GNReflexRowTests.cpp` | yes | 12 | 0 / 5 / 7 |
| RV25 | `Tests/GNMenuButtonAnimTests.cpp`, `GNMenuWidgetRenderTests.cpp` | yes | 12 | 1 / 2 / 9 |
| RV26 | `Tests/GNCutsceneEndpointTests.cpp`, `GNSubtitleTests.cpp`, `GNDawnGateTests.cpp` | yes | 12 | 0 / 4 / 8 |
| RV27 | `Tests/GNVerbDriverTests.cpp`, `GNVerbDriverFallGuardTests.cpp`, `GNThreatAnimHysteresisTests.cpp`, `GNThreatPerceptionTests.cpp` | yes | 14 | 2 / 7 / 5 |
| RV28 | `Tests/GameplayTowerTests.cpp`, `GNMainMenuGateTests.cpp`, `GNHudWidgetTests.cpp`, `GNPhysicalMaterialTests.cpp`, `GNModuleBoundaryTests.cpp`, `GNTestAccessors.h` | yes | 12 | 3 / 5 / 4 |
| RV29 | `Plugins/DLSS/**`, `Plugins/DLSSMoviePipelineSupport/**` | yes | 20 | 3 / 5 / 12 |
| RV30 | `Plugins/StreamlineCore/**`, `Plugins/Streamline/**` | yes | 16 | 1 / 2 / 13 |
| RV31 | `Plugins/NIS/**`, `Plugins/Streamline{DLSSG,DeepDVC,NGXCommon,Reflex}/**`, StreamlineCore lane files | yes | 15 | 0 / 3 / 12 |
| RV32 | `.buildfix/*.ps1`, `.tools/audio/*.py`, `Art/WIP/*.py`, root `*.py`, `Config/*.ini`, `*.Target.cs`, `GrandpaNight.Build.cs`, `.uproject` | yes | 34 | 2 / 8 / 19 (+5 routed) |

Totals: **468 reported / 463 unique** — 62 HIGH · 159 MED · 240 LOW · 2 INFO · 5 routed-ungraded.
RV30 and RV31 overlap (D1); their per-lane counts are not additive for dispatch.

---

## 2. File ownership clusters (sorted by finding count, desc)

`OWNED` clusters are excluded from new dispatch. Counts are findings that name the file; a
finding that cites several files is listed under each but counted once in the lane total.

| # | File(s) — repo-relative | Finding IDs | n | Status / owner |
|---|---|---|---|---|
| 1 | `Plugins/StreamlineCore/**` + `Plugins/NIS/**` + `Plugins/Streamline{DLSSG,DeepDVC,NGXCommon,Reflex}/**` | RV30-F1..F16; RV31-1..15 (4 shared — D1) | 31 (27 unique) | **MIGRATION-OWNED (`Plugins/**`)** — B10, blocked |
| 2 | `Plugins/DLSS/**`, `Plugins/DLSSMoviePipelineSupport/**` | RV29-1..20 | 20 | **MIGRATION-OWNED** — B11, blocked |
| 3 | `Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp` | RV17-H1..H6, M1..M6, L1..L8 | 20 | free — B7 (wave 3) |
| 4 | `Source/GrandpaNight/GNNitCalibration.cpp/.h` + `GNNitCalibrationWidget.inl` | RV11-H1..H5, M1..M6, L1..L5; RV24-L7 (production) | 17 | released by IMPL-RV24 (DONE 12/12); B8b running |
| 5 | `Source/GrandpaNight/Tests/GNClothAssetTests.cpp` | RV18-F1..F16 | 16 | free — B1 |
| 6 | `Source/GrandpaNight/GNVerbDriver.cpp/.h` | RV10-F1..F16 | 16 | free — B4 |
| 7 | `Source/GrandpaNight/GNSpatialDownmix.cpp/.h` | RV13-1..13, 15, 16, 18 | 16 | free — B3 |
| 8 | `Source/GrandpaNight/GNAudioDirector.cpp/.h` | RV05-F1..F15 | 15 | free — B3 |
| 9 | `Source/GrandpaNight/GNMenuSystem.cpp/.h` | RV06-01..15 | 15 | **OWNED: W99-CVar-Migration** |
| 10 | `Source/GrandpaNight/Tests/GameplayParkTests.cpp` | RV22-A1..A14 | 14 | free — deferred (level wave) |
| 11 | `Source/GrandpaNight/GNClothCollectionAuthor.cpp/.h` | RV01-01..13 | 13 | free — B1 |
| 12 | `Source/GrandpaNight/GNMenuButtonAnim.h/.cpp` + `GNMenuStyle.h/.cpp` | RV15-F1..F13 | 13 | free — B6 |
| 13 | `Source/GrandpaNight/GNMenuWidget.cpp/.h` | RV03-F1..F11; RV17-L9 | 12 (11 unique) | free — B6 (product); RV03-F9's test strings belong to B7 |
| 14 | `Source/GrandpaNight/GNThreat.cpp/.h` | RV07-F1..F12 | 12 | free — B4 |
| 15 | `Source/GrandpaNight/GrandpaNightGameMode.cpp/.h` | RV04-01..11; RV16-F11 (clock opacity policy) | 12 | free — B2 |
| 16 | `Source/GrandpaNight/GNLoadingScreen.cpp/.h` | RV09-1..11 | 11 | free — B6 |
| 17 | `Source/GrandpaNight/Character/GNCharacter.cpp/.h` | RV08-1..11 | 11 | free — B4 |
| 18 | `Source/GrandpaNight/Tests/GameplayHomeTests.cpp` | RV21-4..9, 14..17 | 10 | free — deferred (level wave) |
| 19 | `Source/GrandpaNight/Tests/GameplayFactoryTests.cpp` | RV22-B1..B10 | 10 | free — deferred (level wave) |
| 20 | `Source/GrandpaNight/GNGameUserSettings.cpp/.h` | RV02-01..10 | 10 | **OWNED: W99-CVar-Migration** |
| 21 | `.tools/audio/sfx2_gen.py` | RV32-H-1, H-2, M-1, M-2, L-1..L-6 | 10 | free — B9 |
| 22 | `Source/GrandpaNight/Tests/GNFearToolsTests.cpp` | RV23-F3..F7, F10, F12, F15, F16 | 9 | free — B5 |
| 23 | `Source/GrandpaNight/GNCutsceneEndpoint.cpp/.h` | RV12-F2..F7, F10, F11; RV26-04 (product half) | 9 | free — B8a |
| 24 | `Source/GrandpaNight/Tests/GNChaseTests.cpp` | RV20-F1, F2, F4, F6..F8, F11, F12 | 8 | free — B2 |
| 25 | `Source/GrandpaNight/Tests/GNLoadingScreenTests.cpp` | RV21-1, 2, 3, 10..13 | 7 | free — B7 (wave 3) |
| 26 | `Source/GrandpaNight/Tests/GNNThreatCollisionTests.cpp` | RV23-F1, F2, F8, F9, F11, F13, F14 | 7 | free — B5 |
| 27 | `Source/GrandpaNight/Tests/GNMenuWidgetRenderTests.cpp` | RV25-1, 2, 4..7, 11 | 7 | free — B7 (wave 3) |
| 28 | `Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp` | RV26-01, 03, 05, 06, 07 (cutscene half), 10, 12 (cutscene half) | 7 | free — B8a |
| 29 | `Source/GrandpaNight/Tests/GNTerminalStateTests.cpp` | RV20-F3, F5, F9, F10 (+F4 shared) | 5 | free — B2 |
| 30 | `Source/GrandpaNight/Tests/GNVerbDriverTests.cpp` | RV27-01, 04, 05, 07, 12 | 5 | free — B5 |
| 31 | `Source/GrandpaNight/Tests/GNThreatAnimHysteresisTests.cpp` | RV27-02, 03, 08, 10, 14 | 5 | free — B5 |
| 32 | `Source/GrandpaNight/Tests/GameplayTowerTests.cpp` | RV28-4, 5, 6, 7, 9 | 5 | free — deferred (level wave) |
| 33 | `Source/GrandpaNight/Tests/GNMenuButtonAnimTests.cpp` | RV25-3, 8, 9, 10, 12 | 5 | free — B7 (wave 3) |
| 34 | `Source/GrandpaNight/Tests/GNNitMathTests.cpp` | RV24-M1, M2, M3, L2, L3 | 5 | released; RV24 fixed 12/12 |
| 35 | `Source/GrandpaNight/GNAudioPlayMap.cpp/.h` | RV14-02, 07, 08, 10 | 4 | free — B3 |
| 36 | `Source/GrandpaNight/GNVoiceSubsystem.cpp/.h` | RV14-01, 06, 11, 12 | 4 | free — B3 |
| 37 | `Source/GrandpaNight/Tests/GNDawnGateTests.cpp` | RV26-02, 07 (dawn half), 11, 12 (dawn half) | 4 | free — B2 |
| 38 | `Source/GrandpaNight/GNPhysicalMaterialAuthor.cpp/.h` | RV13-14, 17, 19, 20 | 4 | free — deferred with physical-material tests |
| 39 | `Source/GrandpaNight/GNSubtitleWidget.cpp/.h` | RV16-F6, F7, F10 (+F8 citations) | 3 | free — B6 |
| 40 | `Source/GrandpaNight/GNAudio24.cpp/.h` | RV14-03, 04, 05 | 3 | free — B3 |
| 41 | `Source/GrandpaNight/GNCutsceneReceiver.cpp/.h` | RV12-F1, F8, F9 | 3 | free — B8a |
| 42 | `Source/GrandpaNight/Tests/GNThreatPerceptionTests.cpp` | RV27-06, 09, 12 | 3 | free — B5 |
| 43 | `Source/GrandpaNight/Tests/GNTestAccessors.h` | RV27-09, 10; RV28-10 | 3 | free — B5 |
| 44 | `Source/GrandpaNight/Tests/GNNitCalibrationWidgetTests.cpp` | RV24-M4, M5, L1 | 3 | released; RV24 fixed |
| 45 | `Source/GrandpaNight/Tests/GNReflexRowTests.cpp` | RV24-L4, L5, L6 | 3 | released; RV24 fixed; now W99-CVar-Migration phase 2 |
| 46 | `Source/GrandpaNight/Tests/GNSubtitleTests.cpp` | RV26-08, 09 | 2 | free — B8a |
| 47 | `Source/GrandpaNight/GNUIStatics.cpp/.h` | RV16-F1, F2 (+F8 citations) | 2 | free — B6 |
| 48 | `Source/GrandpaNight/GNShotDirector.cpp/.h` | RV16-F4, F9 (+F8 citations) | 2 | free — B6 |
| 49 | `Source/GrandpaNight/Tests/GNMainMenuGateTests.cpp` | RV28-2, 3 (+RV16-F5 test half) | 2 | free — B7 (wave 3) |
| 50 | `Source/GrandpaNight/Tests/GNPhysicalMaterialTests.cpp` | RV28-1, 8 | 2 | free — deferred |
| 51 | `Source/GrandpaNight/Tests/GNModuleBoundaryTests.cpp` | RV28-11, 12 | 2 | free — deferred |
| 52 | `Source/GrandpaNight/Tests/GNVerbDriverFallGuardTests.cpp` | RV27-11, 13 | 2 | free — B5 |
| 53 | `.tools/audio/sfx2_verify.py` | RV32-L-7, L-8 | 2 | free — B9 |
| 54 | `.tools/audio/audit_audio.py` | RV32-M-5, L-11 (shared) | 2 | free — B9 |
| 55 | `.tools/audio/measure_wav.py` | RV32-L-10, L-11 (shared) | 2 | free — B9 |
| 56 | `Art/WIP/paint_eyes_v44.py` | RV32-M-3, L-12 | 2 | free — B9 |
| 57 | `Source/GrandpaNight/GNMenuPlayerController.cpp/.h` | RV16-F5 | 1 | free — B6 |
| 58 | `Source/GrandpaNight/GNHudWidget.cpp/.h` | RV16-F3 | 1 | free — B6 |
| 59 | `Art/WIP/{paint_mouth,cloth_measure_v44,eyes_inframe_v44,render_cycles}.py` | RV32-M-4, L-13, L-14 | 3 | free — B9 |
| 60 | `.tools/audio/{build_audio_sources,flac_probe,verify_srt,regen_subtitles}.py` | RV32-L-9, L-11 (shared) | 2 | free — B9 |
| 61 | root `verify_loop.py`, `emissive_headroom_gate_v43.py`; `Source/GrandpaNight/GrandpaNight.Build.cs` | RV32-L-15 | 1 | free — B9 |
| 62 | `.buildfix/build-msvc-shipping.ps1`, `.buildfix/make-junction.ps1` | RV32-L-16 | 1 | **MIGRATION-OWNED (`.buildfix/**`)** |
| 63 | `Config/DefaultEngine.ini`, `DefaultDeviceProfiles.ini`, `DefaultScalability.ini`, `DefaultInput.ini` | RV32-M-6, M-7, M-8, L-17, L-18, L-19 | 6 | **CONFIG-OWNED: W99-Config-Implement** — 5 already applied, L-18 partial (D9) |
| 64 | `_staging/audio/spatial/gen_spatial.py`, `_staging/audio/fold/gen_folddown.py`, `_staging/blender/make_cloth_plugin_diff.py`, `_staging/build/build_metasound_chooser.py`, `_staging/build/build_physical_materials.py` | RV32-R-1..R-5 | 5 | routed; dispatch assigns to B9 (D11) |

Cross-file findings (dispatched with the primary cluster, listed so the second file is not missed):
RV06-04/05 also cite `GrandpaNightGameMode.cpp`; RV20-F3 also cites `GNCharacter.cpp:2235`;
RV21-8 cites `GNAudioPlayMap.cpp`; RV22-A2/A14 cite `GNThreat.cpp`; RV24-L4 cites
`GNMenuSystem.cpp:1711-1742`; RV25-3/9 cite `GNMenuWidget.h/.cpp`; RV26-12 cites both cutscene
and dawn fixtures; RV27-07..09 cite `GNCharacter`/`GNThreat`; RV16-F8 cites four B6 product files;
RV16-F11 is a `GrandpaNightGameMode` finding, not a subtitle-widget one (rev-2 correction);
RV32-L-11/L-14 are single findings citing several tooling files.

---

## 3. Cross-cutting findings / orchestrator decisions

**D1 — RV30 and RV31 are one review of the same StreamlineCore surface.** The `ViewIndexToTag`
line is **one corroborated finding**: `Plugins/StreamlineCore/Source/StreamlineCore/Private/StreamlineDLSSG.cpp:295`
reads `if (const int32 ViewIndexToTag = CVarStreamlineViewIndexToTag->GetInt() != -1)` — the
initialiser is a bool comparison, so the value is 0/1, never the view index. RV30 grades it HIGH,
RV31 MEDIUM; record **HIGH** (the more severe lane). Other shared findings:
RV30-F6 = RV31-2 (`StreamlineReflex.cpp:125/:133`), RV30-F7 = RV31-11
(`StreamlineReflex.cpp:494-527`), RV30 §4 = RV31-3 (`numFramesToGenerate=0`). Combined unique
count = 27. All `Plugins/**` work is migration-owned and deferred to a later plugin wave
(`w99_wave2_dispatch.md`); B10 below is the ready batch once the surface is released.

**D2 — RV02 and RV06 target files under active rewrite by W99-CVar-Migration.**
`GNGameUserSettings.cpp` and `GNMenuSystem.cpp` are on the dispatch's global denylist. RV02's
cited regions already resolve to correction comments (`:1310-1325`, `:2410-2430`). Treat both
lanes as **re-validate at the post-migration lines before acting**, not as frozen work.

**D3 — The suite baseline is NOT green — three reds.** `_staging/testrun_w99_nullrhi.log.copy`
records found 262 / Success 259 / Fail 3:
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` (intentional) plus
`NightWithGrandpa.Settings.CVars.GraphicsRowsWriteTheirCVars` and
`...MenuRowsEmitCVarReceipts` (both in `Tests/GNReflexRowTests.cpp`). Per the LEDGER's measured
root cause, both new reds are one defect: `GNGameUserSettings.cpp` writes two CVars that UE 5.9
no longer registers (`r.Lumen.Reflections.HardwareRayTracing` at `:1385/:1391/:1397`;
`r.MegaLights.SoftwareRayTracing.Allow` at `:1530`, `:1648/:1655/:1665/:1674`), so
`SetGNCVarInt` returns false, `DidLastApplyTakeEffect()` goes false, and `CommitRow` returns
false for every row. Production half owned by W99-CVar-Migration (phase 1 DONE, build green);
IMPL-RV24 has since released `Tests/GNReflexRowTests.cpp` and the LEDGER records
W99-CVar-Migration **phase 2 dispatched 16:18** on it. No batch may claim a green baseline until
both clear.

**D4 — Coordinated fixes that go red if landed separately.**
- **Cloth:** RV01-04/05 (author verifies constraints from raw weight ratios) and RV18-F1 (test
  resolves the weight map the same wrong way) are one defect seen from both sides; B1 lands them
  together.
- **Play-map GDD refs:** RV14-02 (B3 changes `GNAudioPlayMap` rows) and RV21-8 (`GameplayHomeTests.cpp`
  pins the same strings at `:1348-1350`) are one coordinated edit. **The dispatch puts the product
  half in B3 and the pin in the deferred level wave — landing B3 alone turns the Home test red.**
  Decide: either B3 also takes the pin edit (file conflict with the deferred level wave, which is
  not running), or RV14-02 waits. Do not silently leave the suite red.
- **Menu contrast:** RV15-F4 and RV25-8 are the same rule-contrast numbers (12.18:1 is
  arithmetically impossible); RV15-F10 and RV17-H1 are the same `Look.Slab`/hover-wash diagnosis.
  B6 fixes the product first; B7 (wave 3) rewrites the assertions against B6's final behaviour.
  B6 may therefore leave the current UI test assertions red **on purpose** — do not "fix" the
  product to satisfy a backwards assertion (AGENTS.md §3 trap 8).
- **24-bit audio:** RV05 F1–F3 (live path) and RV14-03 (dead `GNAudio24` duplicate) are the same
  subsystem; both in B3.
- **Menu height arithmetic (new):** RV03-F2 (two-arg `FMargin(0, P)` paints padding above *and*
  below each row; `PageContentHeight` under-reports by +50 px on the 24-row Settings page) and
  RV03-F11 (the model omits the title bottom padding and the 1 px rule) are one gate. Fix
  `PageContentHeight` and the paint policy together; the render test's prose "~1200 px"
  (`GNMenuWidgetRenderTests.cpp:1143-1144`) is not evidence against the model's 1148.
- **Stale layout numbers (new):** RV03-F9's 18-row / 55 px / 1120 px claims are contradicted by
  the measured `settings page content: 1436 px for 24 rows` (`GNMenuWidgetTests.cpp:4489`) — the
  w89 controls-legend block (+288 px) is already counted there. Any layout change sized against
  1120 is sized against a page that no longer exists.

**D5 — `SkipWithReason` / `AddWarning + return true` is a suite-wide convention, not a file
defect.** RV23-F10, RV21-5, RV26-11, RV28-2/3 report it locally. Dispatch decision: **accepted
for this wave**; `run_suite.ps1` stays off-limits, but each batch replaces warn-and-pass fixture
guards with real failures where its own report identifies one.

**D6 — RV13's header/body tally disagrees.** Header says 1 CRITICAL / 7 HIGH / 6 MEDIUM / 6 LOW;
body tags yield 1 CRITICAL / 6 HIGH / 6 MEDIUM / 7 LOW. Count from the body (normalised here to
7/6/7). RV13-1 ("the output stage can never fold") raises a product decision — delete
`GNSpatialDownmix` or keep it as a no-op. B3 must report it, not act on it.

**D7 — Product fixes inside test-lane reports.** RV17-L9 and RV03-F7 are the same dead
`Page != InPage` at `GNMenuWidget.cpp:1405-1411`; B6 owns the file. RV26-04 is the production
mirror clamp in `GNCutsceneEndpoint.cpp:996-998` (seconds clamped against raw frame numbers);
B8a owns it. Both live in the batch that already owns the product file, so no extra ownership.

**D8 — 5.8 engine citations.** RV29/RV30/RV31 all cite the empty 5.8 tree in places; RV28 marks
engine claims UNVERIFIED. No plugin work this wave; when it runs, every engine citation is
re-read against `E:\fortnite\UE_5.9` first.

**D9 — RV32's Config findings are already applied in the working tree (verified this pass).**
`git diff --stat` shows `Config/DefaultEngine.ini` modified (27 insertions / 21 deletions) and the
file is now 938 lines.
- **M-6 STALE (applied):** grep of `UProjectPackagingSettings|BuildConfiguration|UsePakFile`
  across `DefaultEngine.ini` returns **0 matches**; lines 6-8 are a render-stack comment and
  `[/Script/WindowsTargetPlatform.WindowsTargetSettings]`. The inert block is gone.
- **M-7 STALE (applied):** `DefaultEngine.ini:812-815` now states `PreferredNavData` **is** a
  field and `NavDataClass` is separate at `:537`; `:818-826` cites the corrected 5.9 pointers
  `RecastNavMesh.cpp:1906`, `:1921-1922`, `:4782`.
- **M-8 STALE (applied):** `DefaultDeviceProfiles.ini:5` and `DefaultScalability.ini:5` both read
  `Engine:  UE 5.9  (E:\fortnite\UE_5.9)`.
- **L-17 STALE (applied):** `DefaultInput.ini:89-91` is now `-ConsoleKeys=Tilde` /
  `+ConsoleKeys=Tilde` / blank — no `+ConsoleKeys=ё`.
- **L-19 STALE (applied):** `DefaultEngine.ini:408` no longer holds
  `r.Shadow.Virtual.ResolutionLevel=2` (0 matches in the live file);
  `DefaultDeviceProfiles.ini:108-111` now says the dead line "is now removed".
- **L-18 PARTIAL — the only live Config work:** still wrong at `DefaultEngine.ini:371-373`
  ("Plugin descriptors declare EngineVersion 5.8.0 = exact match" — the installed descriptors
  read 5.9.0), `DefaultEngine.ini:913` ("editor-session-only on 5.8.3", citing
  `NavigationSystem.cpp:1059-1070`), and `DefaultDeviceProfiles.ini:197-198` ("project
  DefaultEngine.ini:90 sets 0" — `:90` is not that; the line was removed, per `:130`). The
  44/192 bullet is fixed: `DefaultEngine.ini:934` now says 44/196.
W99-Config-Implement is **DONE** (LEDGER: 10 audit findings + 2 RV32 Config findings, +21/−19;
the two routed findings are the applied M-6/M-7). **L-18's three bullets were not in its routed
scope and remain live with no current owner** — an explicit orchestrator decision is needed
(re-open a config lane for L-18, or record it as accepted known-stale comments). The other five
are verification-only and must not be edited again.

**D10 — RV32 H-1/H-2 are generator defects whose output may already be baked into shipped
audio.** H-1 (`sfx2_gen.py:480`, `:494`, `:888`, `peak_gain=0.0`) makes the water-entry bloop,
the puddle squelch and the carousel creak **digital silence**; H-2 (`:801-807`) multiplies dB
targets as linear gains, putting the carousel gear train ~13.5–15.5 dB **above** the brake it is
documented to sit under. B9 may fix the generator and regenerate to a scratch output only; it
must not touch `Content/` (wave-2 denylist). Decide: (a) regenerate and hand the WAVs to a
separate editor/import lane with the w49/w50 gates (ceiling −4 dBTP, effective-LUFS), or (b) if
the shipped assets came from a different pipeline, record that and keep B9 code-only.

**D11 — R-1..R-5 ownership.** RV32 routes the five `_staging/*.py` generators to the migration
owner; `w99_wave2_dispatch.md` assigns them to **B9**. This registry follows the dispatch
(`_staging/*.py` is not on the denylist, which names `_staging/*.ps1`) and requires B9 to
re-verify each constant on 5.9 — especially R-2's ResonanceAudio plugin path, which may have
moved between 5.8 and 5.9.

**D12 — The wave totals in the LEDGER and dispatch are stale.** They quote "30 reports, 411
findings" inherited from revision 1's bad header. Correct figures: 423 for the original 30
reports; **468 reported / 463 unique for all 32**. Any downstream count that still says 411
should be updated rather than cited.

---

## 4. Proposed implementer batches

Execution note: each batch owns its files exclusively; QC gate is the orchestrator's single build
gate plus the `-nullrhi` suite after the wave. Batches 1–8 are the dispatch's wave-2 roster.
Counts are finding instances assigned; RV26-07 and RV26-12 are split by file between B2 and B8a
and therefore appear in both lists while counting once in RV26's total.

| # | Objective (one line) | Files (exclusive) | Finding IDs | n |
|---|---|---|---|---|
| **B1** | Fix cloth authoring (solver config, constraint verification/classification, garment-slot fallback) and make the cloth tests resolve weight maps per engine semantics — one coordinated change | `GNClothCollectionAuthor.cpp/.h`; `Tests/GNClothAssetTests.cpp` | RV01-01..13; RV18-F1..F16 | 29 |
| **B2** | Fix night-flow defects (death fade 0→1 with hold, hour clock, chase trigger latch, FinishNight teardown, per-level clock opacity) and make chase/terminal/dawn fixtures drive real entry points | `GrandpaNightGameMode.cpp/.h`; `Tests/GNChaseTests.cpp`; `Tests/GNTerminalStateTests.cpp`; `Tests/GNDawnGateTests.cpp` | RV04-01..11; RV20-F1..F12; RV26-02, 07 (dawn half), 11, 12 (dawn half); RV16-F11 | 28 |
| **B3** | Repair the audio pipeline: 24-bit→16-bit frame/sample math, voice-loop re-queue, pooled-wave downgrade, ear-mode/duck/listener, dead `GNAudio24` subsystem, play-map GDD refs; unbreak the audio tests | `GNAudioDirector.cpp/.h`; `GNAudio24.cpp/.h`; `GNAudioPlayMap.cpp/.h`; `GNVoiceSubsystem.cpp/.h`; `GNSpatialDownmix.cpp/.h`; `Tests/GNAudioDirectorTests.cpp`; `Tests/GNAudioFootstepTests.cpp`; `Tests/GNAudioVolumeTests.cpp` | RV05-F1..F15; RV14-01..12; RV19-F1..F7; RV13-1..13, 15, 16, 18 | 50 |
| **B4** | Fix gameplay product: Look mapping (Mouse2D/MouseX/MouseY), flashlight 3D cone/lethal band/aim pitch, footstep noise, verb-driver hold/release/state readback, retreat move-idle guard, mesh placement | `Character/GNCharacter.cpp/.h`; `GNThreat.cpp/.h`; `GNVerbDriver.cpp/.h` | RV08-1..11; RV07-F1..F12; RV10-F1..F16 | 39 |
| **B5** | Make gameplay test assertions able to fail: battery tripwires, collision enablement/shape conjunction, anim per-clip metrics, perception commitment, verb hold self-compare, off-delay baseline | `Tests/GNFearToolsTests.cpp`; `Tests/GNNThreatCollisionTests.cpp`; `Tests/GNThreatAnimHysteresisTests.cpp`; `Tests/GNThreatPerceptionTests.cpp`; `Tests/GNVerbDriverTests.cpp`; `Tests/GNVerbDriverFallGuardTests.cpp`; `Tests/GNTestAccessors.h` | RV23-F1..F16; RV27-01..14; RV28-10 | 31 |
| **B6** | Fix UI/menu product: `FindChecked` crash, battery HUD bridge, band/refusal animation wiring, menu palette/contrast, Resolution Scale formatter, row-gap/page-height arithmetic, loading-lockup/rain geometry, HUD sRGB-as-linear, shot-director detach | `GNMenuButtonAnim.h/.cpp`; `GNMenuStyle.h/.cpp`; `GNUIStatics.cpp/.h`; `GNHudWidget.cpp/.h`; `GNSubtitleWidget.cpp/.h`; `GNShotDirector.cpp/.h`; `GNMenuPlayerController.cpp/.h`; `GNLoadingScreen.cpp/.h`; `GNMenuWidget.cpp/.h` | RV15-F1..F13; RV16-F1..F10; RV09-1..11; RV03-F1..F11 + RV17-L9 (F7≡L9) | 45 unique (46 instances) |
| **B7** | Replace tautological UI/render/loading assertions with ones that can fail (contrast band, legend census, accent-bar locator, hover diff, null-instance gates, dwell) — **WAVE 3, deferred per dispatch** | `Tests/GNMenuWidgetTests.cpp`; `Tests/GNMenuButtonAnimTests.cpp`; `Tests/GNMenuWidgetRenderTests.cpp`; `Tests/GNLoadingScreenTests.cpp`; `Tests/GNMainMenuGateTests.cpp` | RV17-H1..H6, M1..M6, L1..L8; RV25-1..12; RV21-1, 2, 3, 10..13; RV28-2, 3; RV03-F9 test-side strings | 41 |
| **B8a** | Fix cutscene/subtitle product and tests: `TObjectIterator` self-init, mirror clamp units, key index, mirror/receiver, fixture teardown, stale cutscene comments | `GNCutsceneEndpoint.cpp/.h`; `GNCutsceneReceiver.cpp/.h`; `Tests/GNCutsceneEndpointTests.cpp`; `Tests/GNSubtitleTests.cpp` | RV12-F1..F11; RV26-01, 03, 04, 05, 06, 07 (cutscene half), 08, 09, 10, 12 (cutscene half) | 21 |
| **B8b** | Fix Nit calibration product — **RUNNING, dispatched after IMPL-RV24's release** | `GNNitCalibration.cpp/.h` + `GNNitCalibrationWidget.inl` | RV11-H1..H5, M1..M6, L1..L5 | 16 |
| **B9** | Fix tooling/audio generators and helpers: silence/preset defects, dB-as-linear gain, inverted format check, loop joins, stale engine tags, dead code; retarget the five `_staging` generators to 5.9 | `.tools/audio/sfx2_gen.py`, `sfx2_verify.py`, `audit_audio.py`, `build_audio_sources.py`, `measure_wav.py`, `flac_probe.py`, `verify_srt.py`, `regen_subtitles.py`; `Art/WIP/paint_eyes_v44.py`, `paint_mouth.py`, `cloth_measure_v44.py`, `eyes_inframe_v44.py`, `render_cycles.py`; root `verify_loop.py`, `emissive_headroom_gate_v43.py`; `Source/GrandpaNight/GrandpaNight.Build.cs`; `_staging/audio/spatial/gen_spatial.py`, `_staging/audio/fold/gen_folddown.py`, `_staging/blender/make_cloth_plugin_diff.py`, `_staging/build/build_metasound_chooser.py`, `_staging/build/build_physical_materials.py` | RV32-H-1, H-2, M-1..M-5, L-1..L-15; R-1..R-5 | 27 |
| **B10** | Fix StreamlineCore/NIS/feature plugins — **blocked: `Plugins/**` migration-owned; later plugin wave** | `Plugins/StreamlineCore/**`, `Plugins/NIS/**`, `Plugins/Streamline{DLSSG,DeepDVC,NGXCommon,Reflex}/**`, `Plugins/Streamline/**` | RV30-F1..F16; RV31-1..15 (4 shared; ViewIndexToTag recorded once, HIGH) | 27 unique (31 instances) |
| **B11** | Fix DLSS/DLSSMoviePipelineSupport plugins — **blocked: `Plugins/**`** | `Plugins/DLSS/**`, `Plugins/DLSSMoviePipelineSupport/**` | RV29-1..20 | 20 |

Wave-2 roster (dispatch): **B1, B2, B3, B4, B5, B6, B8a, B9** = 8 implementers, exclusive files.
The LEDGER additionally records **B8b dispatched** after IMPL-RV24 completed 12/12 and released
its files, so 9 implementers run concurrently on disjoint file sets. Deferred: B7 (wave 3, needs
B6's final product behaviour), B10/B11 (Plugins release), plus the level-content tests
(RV22 24 + RV21 10 + RV28 9 + RV13 4 = 47) and the owner-held files in §6.

---

## 5. Spot-checks performed

### Revision 1 checks carried forward (15 findings, all confirmed)

| Finding | Cited line re-read | Result |
|---|---|---|
| RV02-01/02 | `GNGameUserSettings.cpp:1310-1325`, `:2410-2430` | cited regions exist but are now correction comments — file owner-active (D2) |
| RV04-01 | `GrandpaNightGameMode.cpp:3145-3150` | `StartCameraFade(1.0f, 0.0f, … bHold=false)` — confirmed inverted |
| RV05-F1 | `GNAudioDirector.cpp:218-238` | 24-bit narrows by 3-byte stride, writes `SampleCount*2` — confirmed |
| RV08-1 | `Character/GNCharacter.cpp:279-281` | Look → Mouse2D + MouseX + MouseY — confirmed |
| RV09-1 | `GNLoadingScreen.cpp:1096-1108` | `SetAlignment(0,1)` + positive `SetPosition` Y — confirmed |
| RV11-H1 | `GNNitCalibrationWidget.inl:402-403` | `StepText` written once at tree build — confirmed |
| RV12-F1 | `GNCutsceneReceiver.cpp:855` | `TObjectIterator<UGNCutsceneReceiver> It(It)` — confirmed |
| RV13-1 | `GNSpatialDownmix.cpp:180-191` | `IsBypass` = `DeviceChannels >= SubmixChannels` — confirmed |
| RV16-F1 | `GNUIStatics.cpp:395-424` | `FindChecked` on never-inserted key — confirmed |
| RV17-H2 | `Tests/GNMenuWidgetTests.cpp:1229-1234` | `< 4.0f` asserted for "distinguishable" — confirmed backwards |
| RV18-F1 | `Tests/GNClothAssetTests.cpp:3988-4013` | raw `MaxD[i] < threshold` — confirmed |
| RV22-A2 | `Tests/GameplayParkTests.cpp:746-757` + `GNThreat.cpp:2144-2176` | comment inverts the lethal band; product `SetState(Attack)` at ≤900 — confirmed |
| RV26-04 | `GNCutsceneEndpoint.cpp:992-998` | seconds clamped against frame `.Value` — confirmed |
| RV27-01 | `Tests/GNVerbDriverTests.cpp:806-815` | reference element compared to itself — confirmed |
| RV28-1 | `Tests/GNPhysicalMaterialTests.cpp:274-285` | `/Game/Art/LevelMats/PM_GN_Gravel` — confirmed wrong root |
| RV30-F1/RV31-1 | `StreamlineDLSSG.cpp:295` | `int32 = (GetInt() != -1)` — confirmed (one finding, D1) |
| RV29-5 | `NGXRHI.cpp:260` | SR warning guarded by the RR-found flag — confirmed |

### Revision 2 checks (new late-report findings, re-read this pass)

| Finding | Cited line re-read | Result |
|---|---|---|
| RV03-F1 | `GNMenuWidget.cpp:1307-1310` | confirmed `FText::AsNumber(Value * 0.01)` under a comment claiming "multiplying by 100"; percent steps 70–100 render 0.7–1 |
| RV03-F2 | `GNMenuWidget.cpp:2948-2951` | confirmed two-arg `FMargin(0.0f, SlotTopPaddingFor(Band))` with a "gap ABOVE this row" comment — vertical padding is applied top *and* bottom |
| RV03-F7 / RV17-L9 | `GNMenuWidget.cpp:1405-1411` | confirmed `Page = InPage;` immediately followed by `(Page != InPage) || …` — same dead term, one finding |
| RV32 H-1 | `sfx2_gen.py:136-158`, `:480`, `:494`, `:888` | confirmed `eq_shape` fills `H` with `peak_gain`; the three call sites pass `0.0`, so each layer is all-zero |
| RV32 H-2 | `sfx2_gen.py:795-807` | confirmed `y += g * at_rms(…, g)` with `g = -30/-34/-40`; dB constants multiplied as linear gains |
| RV32 M-5 | `audit_audio.py:239-243` | confirmed: fires when the header **is** `WAVE_FORMAT_EXTENSIBLE`, then asserts "real header audioFormat=1 plain PCM" |
| RV32 M-6 | `Config/DefaultEngine.ini` whole file | **STALE / REFUTED** — 0 matches for the packaging section; already deleted (D9) |
| RV32 M-7 | `Config/DefaultEngine.ini:812-826` | **STALE** — already carries the corrected `PreferredNavData` claim and the 5.9 `RecastNavMesh.cpp:1906/:1921-1922/:4782` pointers (D9) |
| RV32 M-8 | `DefaultDeviceProfiles.ini:5`, `DefaultScalability.ini:5` | **STALE** — both headers now read `UE 5.9 (E:\fortnite\UE_5.9)` (D9) |
| RV32 L-17 | `DefaultInput.ini:89-91` | **STALE** — `+ConsoleKeys=ё` is gone; file ends `+ConsoleKeys=Tilde` at `:90` (D9) |
| RV32 L-19 | `DefaultEngine.ini:408`; `DefaultDeviceProfiles.ini:108-111` | **STALE** — the VSM line is removed; the note now records the removal (D9) |
| RV32 L-18 | `DefaultEngine.ini:371-373`, `:913`, `:934`; `DefaultDeviceProfiles.ini:197-198` | **PARTIAL** — plugin "5.8.0 exact match", "editor-session-only on 5.8.3", and "DefaultEngine.ini:90 sets 0" still live; the 44/192→44/196 bullet is fixed (D9) |

No other spot-checked finding was refuted by the current tree. Two files remain owner-active
(`GNGameUserSettings.cpp`, `GNMenuSystem.cpp`) and are flagged for re-validation, not STALE.

---

## 6. STALE / deferred / incomplete

### Incomplete
**None.** All 32 reports exist and are complete; RV03/RV32 now included, RV07/RV14/RV16/RV17/
RV21/RV31 re-checked after their mid-write state.

### STALE (contradicted by the current tree)
- **RV32 M-6, M-7, M-8, L-17, L-19 — already applied; do not re-dispatch.** Evidence is in D9
  and §5. The working tree carries an uncommitted Config diff (27 insertions / 21 deletions);
  `DefaultEngine.ini` is 938 lines.
- **RV32 L-18 — partially applied.** Only three bullets remain live (D9); W99-Config-Implement
  has closed, so these three need an explicit owner decision.
- **RV24-M3's engine-line sub-claim — REJECTED with evidence** (`_staging/w99_impl_RV24.md:31-32`,
  `:45-51`): the original citations are correct in the installed UE 5.9 tree —
  `UnrealMathUtility.h:594` is the `return` inside `Clamp`, `GenericPlatformMath.h:949`/`:971`
  are the returns of `Max`/`Min`; the reviewer's replacement numbers are declaration spans.
  RV24-M2's "header is wrong" premise is likewise already correct on disk
  (`GNNitCalibration.h:367-414`) — only the test half was real. No RV24 finding was rejected
  outright.
- No other finding is marked STALE. RV03/RV32 findings other than the Config group match the
  current tree at the lines cited.

### Deferred until owner releases (no new implementer batch)
- **RELEASED — IMPL-RV24-NitReflex DONE 12/12** (`_staging/w99_impl_RV24.md`): M1, M2 (test
  half), M3, L2, L3 on `Tests/GNNitMathTests.cpp`; L4, L5, L6 on `Tests/GNReflexRowTests.cpp`;
  M4, M5, L1 on `Tests/GNNitCalibrationWidgetTests.cpp`; L7 (the only product change) on
  `GNNitCalibration.cpp`; `GNNitCalibration.h` and `GNNitCalibrationWidget.inl` were not edited.
  One sub-claim rejected with UE 5.9 header evidence (see STALE). Recorded as implemented, not
  placed in any new batch. The release is what unblocked B8b.
- **W99-CVar-Migration — RV02 (10) and RV06 (15):** `GNGameUserSettings.cpp/.h`,
  `GNMenuSystem.cpp/.h`. Phase 1 is DONE and build-green; phase 2 is running on the released
  `Tests/GNReflexRowTests.cpp` (D3). RV02/RV06 re-validate after it lands (D2).
- **W99-Config-Implement — CLOSED.** Its routed RV32 findings (M-6, M-7) are applied; L-18's
  three bullets were outside its scope and are now **unowned** — needs an orchestrator decision,
  not a deferred batch. The other five Config findings are verification-only; do not edit them
  again.
- **Migration lane (`Plugins/**`) — RV29 (20), RV30 (16), RV31 (15).** Combined unique 47;
  B10/B11 are ready when the surface is released.
- **`.buildfix/**` — RV32-L-16 (1).** Migration-owned; not in B9.
- **B8b — RV11 (16):** condition satisfied; the LEDGER records it dispatched and running (see §4).

### Deferred for sequencing (valid findings, no wave-2 slot)
- **B7 — UI/menu TEST assertions (41):** RV17 H1–H6/M1–M6/L1–L8, RV25, RV21-1/2/3/10–13,
  RV28-2/3. Wave 3, after B6's product behaviour is final; B6 may leave these red on purpose.
- **Level-content tests (47):** `GameplayParkTests.cpp` (RV22-A1..A14, 14),
  `GameplayFactoryTests.cpp` (RV22-B1..B10, 10), `GameplayHomeTests.cpp` (RV21-4..9, 14..17, 10),
  `GameplayTowerTests.cpp` (RV28-4..7, 9, 5), `GNPhysicalMaterialTests.cpp` (RV28-1, 8, 2),
  `GNModuleBoundaryTests.cpp` (RV28-11, 12, 2), `GNPhysicalMaterialAuthor.cpp/.h`
  (RV13-14, 17, 19, 20, 4). RV13-14/17/19/20 ride with the physical-material test rework.

### "No issues found" recorded as a result
- RV28: `GNHudWidgetTests.cpp` (6 tests) clean; `GNTestAccessors.h` structurally sound (two stale
  pointers only); `GNModuleBoundaryTests.cpp`'s tests themselves sound.
- RV24: the ST.2084/sRGB anchor arithmetic is sound (recomputed independently in Python; every
  tolerance has margin).
- RV20/RV21/RV26 each list a "verified good, do not churn" set (e.g. `StairwellSpineIsAuthored`,
  the half-open mirror predicate, `ContactMustBeEstablishedBeforeItCanBeLost`, the dawn blocks'
  three verdicts, the subtitle tolerance arithmetic).
- RV32: `.uproject` plugin resolution, both `.Target.cs` files, all three `.buildfix` build
  scripts' 5.9 `Build.bat` invocation, navmesh authoring (44/196 + `bForceRebuildOnLoad`) and the
  `DefaultGame.ini` packaging/voice-staging sections are correct — do not re-check as defects.
- RV07's "examined and cleared" list (state machine, hearing model, nav acceptance radius,
  projection ladder, `SetState`, anim hysteresis, face-yaw compensation, collision, possession,
  delegate binding) — the AI core is sound; only the 12 listed findings stand.
