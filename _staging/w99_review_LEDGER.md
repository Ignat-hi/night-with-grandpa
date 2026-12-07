# w99 review ledger — read-only review lanes RV01–RV32

Recorded 2026-12-06 by the orchestrator. Each RV lane is read-only by operator
instruction and writes exactly one report to `_staging/w99_review_RVxx.md`.
Implementers spawned from these reports get exclusive file ownership; they
re-verify every finding against current on-disk code before editing and must not
touch migration-owned files (`*.uplugin`, `NightWithGrandpa.uproject`,
`.buildfix/*.ps1`, `_staging/*.ps1`, `Plugins/**`).

| Lane | Scope | Report | Findings | Implementer | Status |
|---|---|---|---|---|---|
| RV24 | Nit/Reflex/Calibration widget tests | `_staging/w99_review_RV24.md` | 12 (5 med, 7 low) | IMPL-RV24-NitReflex | implementer spawned 2026-12-06 |

## Wave 2 — review-fix dispatch (2026-12-06)

Plan and ownership decisions: `_staging/w99_wave2_dispatch.md` (binding); findings and
batch composition: `_staging/w99_review_REGISTRY.md` §3 — **revision 2 (final)**: all 32 reports
present and complete, **468 reported / 463 unique = 62 HIGH / 159 MED / 240 LOW / 2 INFO /
5 routed-ungraded**; 22 claims re-read, none refuted, 5 RV32 Config findings STALE (already
applied), RV24-M3's engine-line sub-claim REJECTED with 5.9 header evidence. ⚠ The v1 header's
"411 (58/141/212)" was an arithmetic slip (its own rows summed to 423); any downstream "411" is
stale. Two dedupe pairs: RV03-F7 ≡ RV17-L9, RV30/RV31 share 4.

Running: B1 Cloth, B2 NightFlow, B3 Audio, B4 Gameplay, B5 GameplayTests, B6 UIProduct.
**B8a Cutscene DONE** (5 files, +639/−196; all 11 RV12 + 10 RV26 rows fixed; RV26-02/11 and the
GNDawnGate rows deferred to B2). **B9 Tooling DONE** (see its row below). **B8b NitCalib reported
RV11 complete (+911/−116) but its compile blocker REGRESSED**: `Widget->WidgetTree` is now passed
raw to `TestNotNull` at FIVE sites (`Tests/GNNitCalibrationWidgetTests.cpp:169/:291/:370/:541/:581`,
its own RV11 edits added three), still C2672 on 5.9. Sent back for the `.Get()` transformation with
a grep-proof acceptance step; the build gate waits on it.
Deferred: B7 (menu tests — waits for B6's final product behaviour; registry D4 duplicate
diagnoses), Plugins RV29/30/31 (migration-owned surface), RV02/RV06 (CVar-owned files),
level-content tests (RV22/RV21-Home/RV28 level rows — sequential after B3's play-map refs).
Amendments: RV03 joins B6/B7; RV32 joins B9, its two Config findings routed to
W99-Config-Implement. Decisions D1–D8 recorded in the dispatch file; D5 accepted
(suite tally unchanged mid-migration).

## Wave 3 — prepared, gated on the wave-2 build + suite (2026-12-06)

`_staging/w99_wave3_dispatch.md` (binding). RV02 (10 findings, `GNGameUserSettings.*`) → **B12**;
RV06 (15, `GNMenuSystem.*` + one `HandleMenuToggle` edit in `GNCharacter.cpp` after B4) → **B13**;
plugin waves RV30/RV31 → **B10**, RV29 → **B11** (D1 dedupe, D8 re-read 5.9 citations); the three
unowned RV32-L-18 Config comment bullets → **B14** (comment-only); level-content tests → **B15**.
Decisions D9 (launch-apply contract: persisted AA/RR must be what runs; menu never lies), D10
(RR ⇔ DLSS invariant both directions), D11 (Esc: Settings → BackFromSettings, MainMenu documented
+ tested, NightResult inert), D12 (pause post-condition + input mode independent of pause).
**B7 stays wave 4** — B12/B13 change the semantics its assertions must measure. RV02/RV06 findings
re-validated against the post-CVar tree this session: anchors survive at shifted lines; RV02-10's
false "XTTS" claim is still live at `GNGameUserSettings.cpp:3408` and `:3542`.

## 5.8-path sweep after B9 (measured 2026-12-06)

`grep` over executable scripts (`.py/.ps1/.bat/.cmd`, excluding `Plugins/`, `_ship/`, `Saved/`)
finds **~200 `_staging` scripts still naming `C:\Users\Ignat\UE5.8`**. Split by what the reference
is: content-authoring scripts carry it in historical provenance **comments** only (harmless, do not
rewrite provenance), and **189 launch scripts** still call
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe`. ⛔ That path **no longer
exists** — `ls` confirms `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64` is absent, so those
scripts fail closed with "path not found" and cannot launch the wrong engine. The canonical
scripts (`run_suite.ps1`, `run_level_pie.ps1`, `rebuild_and_launch.ps1`, `soak_pie.ps1`) contain
**zero** 5.8 references. Decision: do not mass-edit the historical archive; retarget a script only
if a future lane needs to run it again. Recorded here so the next reader does not mistake the
count for un-migrated tooling.

## Implementer lanes (from reports / migration)

| Lane | Scope | Files (exclusive) | Status |
|---|---|---|---|
| IMPL-RV24-NitReflex | RV24's 12 findings | `Tests/GNReflexRowTests.cpp` (+210/−32), `Tests/GNNitMathTests.cpp` (+258/−240), `Tests/GNNitCalibrationWidgetTests.cpp` (+125/−17), `GNNitCalibration.cpp` (+17/−8) | **DONE 12/12**, report `_staging/w99_impl_RV24.md`; 1 sub-claim rejected with engine evidence; file released |
| W99-CVar-Migration | Fix the 2 new 5.9 suite reds (dead-CVar writes) | phase 1: 3 production files, build green (`w99c_cvar_build_editor_run1.log`, 15 actions, 82.18 s, `Result: Succeeded`); phase 2 running on the released test file | phase 1 DONE; phase 2 dispatched 16:18 |
| W99-Review-Triage | Read RV reports, cluster findings by file, propose implementer batches | `_staging/w99_review_REGISTRY.md` **revision 2 (final)** — 32 reports, 468 reported / 463 unique (62H/159M/240L/2 INFO/5 routed), 11 batches, 22 claims re-read none refuted (5 RV32 Config STALE, RV24-M3 sub-claim REJECTED) | **DONE**; v1's "411" corrected (its own rows summed to 423) |
| W99-Config-Implement | 10 audit findings + 2 RV32 Config findings | `Config/DefaultEngine.ini`, `DefaultGame.ini`, `DefaultInput.ini`, `DefaultScalability.ini`, `DefaultDeviceProfiles.ini` (+21/−19) | **DONE**; MCP-remap finding ALREADY CORRECT; ProjectID + packaging section verified moved by orchestrator |
| B8b NitCalib | RV11 (11 rows) | `GNNitCalibration.cpp/.h`, `Tests/GNNitCalibrationWidgetTests.cpp` (+911/−116 report; H4 verified separately below) | **DONE 2026-12-07**: the five `TestNotNull(Widget->WidgetTree)` sites (`Tests/GNNitCalibrationWidgetTests.cpp:169/:291/:370/:541/:581`) all pass `.Get()`; `grep -c 'TestNotNull(.*Widget->WidgetTree))'` = **0**; tree-wide sweep for the same raw-TObjectPtr pattern in `Tests/` = 0 remaining. H4 (`PersistSDRCalibrationToConfig`) verified correct incl. engine citations — see the note above |
| B2 NightFlow | RV04 (11) + RV20 (12) + RV26 dawn rows + RV16-F11 = 28 | 5 files (`GrandpaNightGameMode.cpp/.h`, `Tests/GNChaseTests.cpp`, `Tests/GNTerminalStateTests.cpp`, `Tests/GNDawnGateTests.cpp`), **+1022/−535** | **DONE 2026-12-07**: RV04-01..11 all FIXED (incl. RV04-06 `World->EncroachingBlockingGeometry` on the CDO — the corrected engine member — and the death-fade reversal `(0.0,1.0,hold=true)` with the PlayerCameraManager reasoning in the comment); RV20-F1..12 (F4 partial-tail deferred: two rows inside the red-on-purpose `FGNChaseEscapeGateNeedsALevelTest` still cite pre-edit GameMode lines); RV26-02/07/11/12 dawn half; **RV16-F11 documented, not implemented** (per-level clock-opacity route absent; one GameMode-wide value — B2 stated this plainly and offered the BlueprintCallable setter if wanted). Flags a cross-file defect in B6's `GNHudWidget.h:136-145` (comment promises a Blueprint route the setter does not expose) — routed to B6 |
| B1 Cloth | RV01 (13) + RV18 (16) | `GNClothCollectionAuthor.cpp/.h`, `Tests/GNClothAssetTests.cpp` — 3 files, **+1107/−469** | **DONE 2026-12-07**: RV01-01..13 all FIXED (RV01-07's fallback fixed at three points; its "copy the reskin limb gate" prescription **REJECTED** with measured evidence — the shipped v4 garment legally carries 2,894 sub-band leg influences, `Tests/GNClothAssetTests.cpp:1446-1508`); RV18-F1..F15 FIXED, F16 PARTIAL (duplicate-key detector fixed; idempotency/asset-size need a re-author run). ⚠ **EXPECTED RED at the gate: `NightWithGrandpa.Cloth.SimConstraintsAreAuthored`** — the corrected kinematic-set classification finds 693 untethered-dynamic vertices in the shipped `CA_GN_Cloak`; green needs the asset re-authored (outside a static lane). Also: test renamed `SimStaysFiniteAndBounded` → `SimStaysFiniteAndSeated` (F5, name made honest). Residuals: `GrandpaNight.Build.cs:213` stale citation (reassigned to B1 as a one-line fix), four 5.8 behavioural claims left UNVERIFIED |
| B4 Gameplay | RV07 (12) + RV08 (11) + RV10 (16) = 39 | `GNCharacter.cpp/.h`, `GNThreat.cpp/.h`, `GNVerbDriver.cpp/.h` — 6 files, **+896/−392** | **DONE 2026-12-07**: per-row totals **33 FIXED / 1 PARTIAL (RV10-F10) / 5 DEFERRED (RV07-F6, RV07-F7, RV08-4, RV08-5, RV08-10)** — the headline "38 FIXED" is an arithmetic slip; the tables are authoritative. Orchestrator verified at source: `GetViewRotation().Vector()` at `GNThreat.cpp:2245` (F1), `LogGNLog` at `:855` (F12), single `Mouse2D` look mapping `GNCharacter.cpp:294` (RV08-1), and the 192→196 block (`:890` call, `:1244`/`:1252`/`:1269` comments, only `192` at `:872`) — the orchestrator's addendum was pre-edit and is recorded STALE in the wave-2 dispatch |
| B3 Audio | RV05 (15) + RV14 (11) + RV19 + RV13 downmix subset | 10 source + 2 test files, **+1634/−875** | **DONE 2026-12-07** (headline RV05 15/15 FIXED; RV14 11 FIXED / 0 deferred at the pin: **the D4 pin edit was executed by B3** — `GameplayHomeTests.cpp:1317-1364`, 6/6, GddRef literals `GDD.md:163`→`208` matching the re-anchored rows at `GNAudioPlayMap.cpp:230/:235/:237`; orchestrator verified the pin still compares against `GetBeatName`/`GetBeatGddRef`, so a rename or ref change still fails it). Tail delivered inline: **RV14-06..12 all FIXED** (RV14-06's nine items incl. the mono-contract reattribution and the 0-XTTS sweep); **RV19-F1..F7 all FIXED** (F1 replaces a KNOWN-DEFECT narrative with real MIXER-line assertions; F5 reads RMS from WAV data chunks); **RV13: 11 FIXED / 1 REPORT-ONLY (RV13-1, product decision per D6) / 1 DEFERRED (RV13-9, binaural auto-path needs an owner-chosen settings row)**. Orchestrator verified RV13-2 (`Mixer->GetNumDeviceChannels()` and the voice-cap misuse explained), RV13-10 (ring 256 with headroom math), RV13-7 (`AddToRoot`/`RemoveFromRoot` pair). ⚠ `UGNAudio24Subsystem` deleted (RV14-03) — residue check: only two explanatory comments remain, zero code references |
| B6 UIProduct | RV15 (13) + RV16 (11) + RV17-L9 + RV03 product rows = 45 unique | 18 UI/product files, **+966/−583** (diffstat re-measured by orchestrator, exact match) | **DONE 2026-12-06/07**; HIGHs verified by orchestrator at source: RV03-F1 `GNMenuWidget.cpp:1335` `%d%%` (70-step renders `70%`), RV16-F1 `GNUIStatics.cpp:422` `FindOrAdd` replacing the crash-on-first-mapping `FindChecked`; RV15-F2 enablement verified safe — `HandleClicked` early-returns on `!bRowSelectable` (`:2189`) so a refused row presses only the refusal animation, and the Back-row soft-lock partition is documented at `:2113-2125`. RV16-F11 confirmed reassigned to B2 (not touched by B6). **Full report now on disk: `_staging/w99_impl_B6.md` (22,489 B) — counts 42 FIXED / 0 STALE / 0 REJECTED / 3 DEFERRED (RV15-F7, F10, F11)**, with RV09 rows, RV17-L9 and the expected-reds section §3.2 that drove the B7a dispatch below |
| B7a Fixtures (wave-2 addendum) | Mechanical fixture sync for B6's three documented reds: HUD colour fixtures, value-column overflow policy, lockup height | `Tests/GNHudWidgetTests.cpp`, `Tests/GNMenuWidgetTests.cpp`, `Tests/GNLoadingScreenTests.cpp` | **DONE 2026-12-07**: 3 files **+26/−14**. Orchestrator verified all three against product: HUD fixtures now `FromSRGBColor(FColor(0xC8,0xC2,0xB4,0xFF))`/`0xD8,0xC8,0x9A` matching `GNHudWidget.cpp:30-35`; value policy `MiddleEllipsis` at `:3942`/`:3978` matching `GNMenuWidget.cpp:1912`, label stays `Ellipsis` at `:3945`; `ExpectedLockupHeight = 220.0f` matching `GNLoadingScreen.cpp:245`. Pool/contrast pixel expectations deliberately untouched — wave-4 B7 needs a fresh render. ⚠ One pre-existing migration hunk (`static_cast<int32>(UE_ARRAY_COUNT(...))` at `:1650`) sat inside the loading diff; B7a left it untouched |
| B5 GameplayTests | RV23-F1..F16, RV27-01..14, RV28-10 (**premise correction: no RV07/RV20 in this brief**) | 7 test files, **+981/−508** (`GNFearToolsTests.cpp +559`, `GNNThreatCollisionTests.cpp +430`, `GNTestAccessors.h +74`, `GNThreatAnimHysteresisTests.cpp +232`, `GNThreatPerceptionTests.cpp +37`, `GNVerbDriverFallGuardTests.cpp +48`, `GNVerbDriverTests.cpp +109`) | **DONE 2026-12-07**: self-reported **FIXED 30 / STALE 0 / REJECTED 0 / DEFERRED 1** (RV23-F10 per D5). Orchestrator verified the RV23-F3 reflective both-directions block at `GNFearToolsTests.cpp:1797-1836` (declared⇒tabulated, tabulated⇒declared, cardinality equalities, per-action key presence). RV23-F14 sub-claim STALE confirmed by lane: production capsule is 44 R / 98 half = **196 cm**, hardcoded 180..205 band removed. ⚠ B5's harness forbids writing `.md` reports, so its full record exists only in the transcript; the RV27/RV28 tail was delivered inline and is complete: **RV27-02..14 all FIXED**, RV28-10 FIXED (protected-member citations re-read against 5.9 `AIPerceptionTypes.h:163/:167/:172/:178`). Orchestrator proved RV27-12's zero: `grep 'GNFarToolsTests'` over `Tests/` and the module returns no match (exit 1) |
| B8a Cutscene | RV12 (11) + RV26 (10) | `GNCutsceneEndpoint.cpp/.h`, `GNCutsceneReceiver.cpp`, `Tests/GNCutsceneEndpointTests.cpp`, `Tests/GNSubtitleTests.cpp` (+639/−196) | **DONE 2026-12-06**; F1 zero-arg `TObjectIterator` (:928), F2 bounds/FramesPerSecond (:1111-1114), F8 observed-state lock return (:643) all verified by orchestrator; `GNCutsceneReceiver.cpp` raw +251 is a 165-line whitespace reindent (`git diff -w` = 81/8). ⚠ Log change: refused `GN_InputLocked` now logs `accepted=0` (was `accepted=1`) — intended, no external test pins the old value |
| B9 Tooling (RV32) | 2 HIGH math + 3 MED + L-list in generators | `.tools/audio/sfx2_gen.py`, `audit_audio.py`, `Art/WIP/paint_eyes_v44.py`, `paint_mouth.py` (gitignored/tracked mix: +43/−17 in the two tracked Art files; 5 `_staging` generators +6/−6) | **DONE 2026-12-06**; H-1/H-2/M-1/M-4/M-5 verified by orchestrator at the reported lines; nothing executed (parse-compile only). ⚠ **Code-only: the shipped WAVs and painted face texture are unchanged until the generators are re-run — owner decision, not done.** |

### 5.9 dead-CVar root cause (measured 2026-12-06)

Suite on 5.9 (`_staging/testrun_w99_nullrhi.log.copy`, 7,279 lines): found 262 / Success 259 / Fail 3,
`MISSING 0`, `EXITCODE 1`. The known red is `EscapeAndLoseGatesResolveAgainstRealLevels`; the two NEW reds are
`GraphicsRowsWriteTheirCVars` and `MenuRowsEmitCVarReceipts`.

Both are one cause: `GNGameUserSettings.cpp` writes two CVars that UE 5.9 no longer registers —
`r.Lumen.Reflections.HardwareRayTracing` (:1385/:1391/:1397) and `r.MegaLights.SoftwareRayTracing.Allow`
(:1530, :1648/:1655/:1665/:1674). `SetGNCVarInt` returns false and calls `GNNoteUnapplied` on an unregistered
name (`GNGameUserSettings.cpp:635-643`), so `DidLastApplyTakeEffect()` goes false and `UGNMenuSystem::CommitRow`
(`GNMenuSystem.cpp:2524-2528`) returns false for EVERY row, even when the values were written correctly. Measured
in the failing block: the receipt reads `after=1, cvar holds 1` and the commit still returned false — the failure
is the return value, not the value. Engine source verified in `E:\fortnite\UE_5.9`:
- base `r.Lumen.Reflections.HardwareRayTracing` absent; only sub-cvars (`LumenReflectionTracing.cpp:196,:203`,
  `LumenReflectionHardwareRayTracing.cpp:25,:32,:39,:46,:53`); reflections follow the global
  `r.Lumen.HardwareRayTracing` (`LumenHardwareRayTracingCommon.cpp:18-31`, `:171-177`;
  gates at `LumenReflectionTracing.cpp:340,:1351`);
- `r.MegaLights.SoftwareRayTracing.Allow` absent; only `r.MegaLights.HardwareRayTracing`
  (`MegaLightsRayTracing.cpp:148-153`), required nonzero by `IsHardwareRayTracingSupported` (`:347-357`).

### B8b H4 verified by orchestrator (2026-12-07)

`PersistSDRCalibrationToConfig` (`GNNitCalibration.cpp:92-106`) and its comment block (`:89-90`,
"`GEngineIni` is the WRITABLE user engine ini (Saved/Config/...), never the project
Config/DefaultEngine.ini") are **correct on UE 5.9**, measured against engine source:
`GEngineIni` is a base name assigned by `ENUMERATE_KNOWN_INI_FILES` as `FString("Engine")`
(`ConfigCacheIni.cpp:6762-6764`); `Find("Engine")` resolves to the known-files branch
(`ConfigCacheIni.cpp:4399`), and `Flush` → `SaveBranch` writes to `Branch.IniPath`
(`:1341-1372`), which `GetDestIniFilename` sets to `{GeneratedConfigDir}/{Platform}/Engine.ini`
(`:6329-6357`) — and `GeneratedConfigDir` = `FPaths::ProjectSavedDir()/Config/`
(`GenericPlatformMisc.cpp:1766-1770`). So the write lands in gitignored `Saved/Config/`, never
the tracked project `Config/DefaultEngine.ini`. The four engine citations in the comment also
check out at the cited lines: `SystemSettings.cpp:31` (`GIniSectionGame = "SystemSettings"`),
`:80` (`ECVF_SetBySystemSettingsIni`), `:223` (`LoadFromIni(..., GEngineIni, ...)`), and
`ConfigCacheIni.h:1395` (the `Flush` declaration). No edit needed.

## Fix-wave lanes (not review lanes)

| Lane | Result | Evidence |
|---|---|---|
| W99-Streamline | 11 lines / 6 files, UE 5.9 FormatStringSan (%lld for int64; int32/uint32/uint64 casts for scoped enums; `%x`→`%llx` for 64-bit flags) | Editor build 2 + Shipping build green |
| W99-DLSS-NIS | 11 sites / 3 files (%d→%lld ×3; int32 casts ×8) | Editor build 2 + Shipping build green |
| W99-Tests-A/B | `static_cast<int32>(UE_ARRAY_COUNT(...))` in 4 test files | Editor build 2 green |
| W99-Tooling | 22 scripts retargeted to `E:\fortnite\UE_5.9`; zero dead 5.8 paths | `_staging/w99_ue59_engine_verify.md` |
| W99-Engine-Verify | Engine install items all PASS; Build.version 5.9.0 CL 60738873 | `_staging/w99_ue59_engine_verify.md` |
| W99-Source-Sweep | 0 HIGH / 0 MEDIUM / 0 LOW (1,470 call sites parsed) | `_staging/w99_ue59_source_format_sweep.md` |
| W99-Plugin-Sweep | Confirmed `EngineVersion` gate skips all 9 NVIDIA plugins unattended; 9 `.uplugin` fixed to 5.9.0 by orchestrator | `_staging/w99_ue59_plugin_sweep.md` |
| W99-Handover | `Research/handover_2026-11-26.md` 37,736 B / 527 lines (was 0) | file on disk |
| W99-Config-Audit | 10 findings: 3 REMOVED sections/keys, 1 RENAMED (`gc.AssetClustreringEnabled`), 1 DEPRECATED (MCP section remap), 1 INVALID config category, 1 INERT (`+ConsoleKeys=ё`), 2 STALE COMMENT; 2 UNVERIFIED. READ-ONLY, no edits | `_staging/w99_ue59_config_audit.md` | implementer pending (Config/ is editor-lane-owned; held until the resave releases it) |

## Migration build state

- Editor: `_staging/w99_build_editor_2.log` — `Result: Succeeded`, `BUILD_EXIT=0`, 15 actions, 77.75 s.
- Shipping: `_staging/w99_build_shipping_1.log` — `Result: Succeeded`, `BUILD_EXIT=0`, 83 actions, 320.36 s, `Binaries\Win64\GrandpaNight-Win64-Shipping.exe`.
- Content resave attempt 1 failed on the EngineVersion plugin gate (evidence preserved at `_staging/w99_resave_all_attempt1_plugin-skips.log`); attempt 2 running after the 9-manifest fix.

## Content resave attempts (2026-12-06)

| Attempt | Scope | Result | Evidence |
|---|---|---|---|
| 1 | unscoped | Died 1.8 min in on `GAllowLateShaderRegistration` — all 9 NVIDIA plugins skipped for `EngineVersion 5.8.0`; fixed to 5.9.0 | `_staging/w99_resave_all_attempt1_plugin-skips.log` |
| 2 | unscoped | Plugin gate cleared; loaded 5,444 / saved 5,419, of which only **4** were project content (all four maps: `L_TowerNight`, `L_ParkNight`, `L_HomeDawn`, `L_FactoryNight` — `Correctly saved`); crashed with `Critical error` on engine nDisplay content | `_staging/w99_resave_all_attempt2_engine-content.log` |
| 3 | `-PACKAGEFOLDER=E:\GNight\Content` | **SUCCEEDED**: loading=673, resaving=673, saved=673, critical_errors=0, 2.0 min, clean shutdown | `_staging/w99_resave_runner3.log` |

Side effect to disclose: attempt 2 resaved ~5,415 engine-install packages under `E:\fortnite\UE_5.9\Engine\...` to package version 1018 (the engine's own current version). The engine is not git-tracked; files are internally consistent with 5.9, but this modified the stock install. A launcher verify/reinstall would restore stock bytes.

## Wave-2 build gate — FAILED, then fix wave (2026-12-07)

`_staging/w99_wave2_build.log`: `Result: Failed (OtherCompilationError)`, 52 errors, five root
causes, each diagnosed at source before any fix was dispatched:

| # | Root cause | Sites | Owning fix lane |
|---|---|---|---|
| 1 | `LogGNLog` declared only in `GNAudioDirector.h:193`; a lane removed that include from `GNThreat.cpp`/`GNVerbDriver.cpp`, leaving 36 `UE_LOG(LogGNLog, …)` undeclared (C2065) | 2 cpp files | B3-Fix creates `Source/GrandpaNight/GNLog.h` (declaration), includes it from `GNAudioDirector.h`; B4-Fix includes it in both cpp files. Definition stays `GNAudioDirector.cpp:35` |
| 2 | `ReapplyActiveHolds()` in `GNVerbDriver.cpp` opens `{` at `:1091` and never closes before `GetBatteryChargeSeconds` at `:1212` (fatal C1075 + C2601/C2870/C3493 cascade) | 1 | B4-Fix inserts the missing `}` |
| 3 | `ClipMemoryBytes(**Pair.Value)` — one dereference too many where `Pair.Value` is a by-value `TSharedPtr` (C2100); the `**Pa`/`**Found` sites are correct and untouched | `GNAudioDirector.cpp:2778/2825/3153` | B3-Fix |
| 4 | `MakeRowButtonStyle` called unqualified inside `UGNMenuRowWidget::ApplyState` (C3861); function lives in `namespace GNMenuWidgetPrivate` (definition `:276`, qualified use `:1688`) | `GNMenuWidget.cpp:1975` | B6-Fix |
| 5 | `Body->GetCollisionResponseToChannel(ECC_Pawn)` on `const FBodyInstance*` (C2039); the 5.9 FBodyInstance accessor is `GetResponseToChannel` (`BodyInstance.h:1236`) | `Tests/GNNThreatCollisionTests.cpp:1213` | B5-Fix |
| 6 | `CanPawnFitAt(...) const` calls non-const `GetDefaultPawnClassForController` (C2662, `GameModeBase.h:84`) | `GrandpaNightGameMode.h:725` / `cpp:456` | B2-Fix drops `const` |

Five lanes dispatched in one parallel batch, file-exclusive: B3-Fix (GNAudioDirector.h/.cpp, new
GNLog.h), B4-Fix (GNThreat.cpp, GNVerbDriver.cpp), B6-Fix (GNMenuWidget.cpp), B5-Fix
(GNNThreatCollisionTests.cpp), B2-Fix (GrandpaNightGameMode.h/.cpp). All static, no build.

**Result: all five landed and were verified at source by the orchestrator** (grep/read, not lane
reports): one DECLARE (`GNLog.h:13`) + one DEFINE (`GNAudioDirector.cpp:35`), includes at
`GNThreat.cpp:6`/`GNVerbDriver.cpp:16`/`GNAudioDirector.h:173`; brace inserted at
`GNVerbDriver.cpp:1212` (whole-file 114/114, depth 0 at EOF, `GetBatteryChargeSeconds` back at
file scope `:1214`); `*Pair.Value` at `GNAudioDirector.cpp:2778/:2825/:3153` with `**Pa`/`**Pb`/
`**Found` (`:2832/:2833/:2852`) untouched; qualified call `GNMenuWidget.cpp:1975`;
`GetResponseToChannel` `GNNThreatCollisionTests.cpp:1213`; `CanPawnFitAt` non-const
(`GrandpaNightGameMode.h:725`/`cpp:456`, sole caller `cpp:623`).

**Rebuild gate: `Result: Succeeded`**, 0 compiler errors, 34/34 actions,
`UnrealEditor-GrandpaNight.dll` linked (`_staging/w99_wave2_build2.log`). Suite gate launched
next (`run_suite.ps1 -Tag w99e`, `-nullrhi`); wave 3 stays gated on its verdict.

## Suite gate — w99e: 269 found / 263 Success / 6 Fail (2026-12-07)

Baseline for classification: `_staging/testrun_w99_nullrhi.log.copy` (2026-12-06 19:59, pre-wave-2)
had exactly 3 reds: `EscapeAndLoseGatesResolveAgainstRealLevels`,
`GraphicsRowsWriteTheirCVars`, `MenuRowsEmitCVarReceipts`.

| Red | Classification | Evidence and owner |
|---|---|---|
| `EscapeAndLoseGatesResolveAgainstRealLevels` | red by design | known-intentional |
| `Cloth.SimConstraintsAreAuthored` | red until `CA_GN_Cloak` re-author | expected; 693 untethered vertices |
| `MenuRowsEmitCVarReceipts` | **pre-existing D3 red**, not a wave regression | baseline failed it at `GNReflexRowTests.cpp:952`; now fails the stricter assertion at `:1209` (`row=GlobalIllumination changed-lines=0 of 4`, after=1, live=1 — persisted `GIMode`/live-cvar disagreement; the D9 launch-apply contract). **Assigned to B12/D9** — must go green or report the engine-evidence case |
| `Audio.MixerStateDump` | **wave-2 regression (test)** | parser rewrite new in `git diff HEAD`; guard `DbAt + 3 != CloseAt` is impossible because `dB]` spans `d,B,]` so the `]` is `DbAt + 2`; all 15 bed-gain assertions failed in all 5 states while the id-selection assertions passed. Fix lane **G1** (`GNAudioDirectorTests.cpp`) |
| `Calibration.Widget.ButtonsGreyUntilActive` | **wave-2 regression (product)** | `GNNitCalibrationWidget.inl:657` `SetIsEnabled(bCalibrationActive)` omits the `!bAtEnd` term its own comment `:635-641` promises; Cancel was enabled on Done. Fix lane **G2** (`.inl:657`) |
| `GNNit.Clamping.PaperWhite` | **wave-2 regression (test)** | `GNNitMathTests.cpp:1106` expects 100 from `ClampPaperWhiteNits(250, NaN, 400, 1000)`; product returns 250, and 250 is correct per header `GNNitCalibration.h:443-450` + `SanitizeToDomain` (`!(NaN>100)` → floor 100; 250 in [100,400] passes). Fix lane **G3**: assert 250 for the in-range case and add `Clamp(50, NaN, …) == 100` to prove the fallback binds |

G1–G3 dispatched in parallel, file-exclusive. After they land: verify at source, rebuild, re-run
the suite; wave 3 launches on the amended gate (three-red set + G-fixes verified).

### G-lane outcomes (all verified at source by the orchestrator)

- **G1 (`GNAudioDirectorTests.cpp`)**: `:1076` `DbAt + 2 != CloseAt` (was `+ 3`), with the token
  arithmetic in the doc block. Replayed against the real line from the suite log:
  `[rain:Park_Ambience@-6.0dB]` → `CloseAt=26`, `DbAt=24`, `24+2==26`, `Atof("-6.0")`.
- **G2 (`GNNitCalibrationWidget.inl` + its test)**: the lane REFUTED the brief with measured
  evidence and the refutation was verified: `CancelCalibration`'s only guard is
  `!bCalibrationActive` (`GNNitCalibration.cpp:1472`); `AdvanceToNextStep` keeps the session
  active at Done ("reaching the end of the wizard is not consent", `:1284-1287`); the widget is
  modal (`GNMenuSystem.cpp:1300`). The wave-2 test assertion (and its comment) demanded a
  greyed-on-Done forced commit — AGENTS §3 trap 8, an assertion against a claim the code does not
  make. Resolution (a): product unchanged (`SetIsEnabled(bCalibrationActive)`), comment corrected
  at `.inl:635-641`, test now asserts Cancel LIVE at Done-by-Next (`Tests:235-236`) and greyed
  after `CancelCalibration()` (`:240-242`) — the real H5 state.
- **G3 (`GNNitMathTests.cpp`)**: `(250, NaN, 400, 1000)` expected 250 (was the unreachable 100;
  the sanitised floor must not disturb an in-range reading); added `(50, NaN, 400, 1000)` expected
  100 (proves the fallback binds). Assertions at `:1125-1126`/`:1127-1128`; unchanged
  display-ceiling case at `:1129-1130`. Follow-up sweep: 33 citation rows + 2 bare lists, 37 lines,
  0 stale explicit citations remain, 6 post-edit sample re-reads plus a post-sweep audit of all 37
  (caught one row it had wrongly counted as correct: `T556 h:381-383` → `h:392-394`). Five of the
  37 were `TEXT(...)` failure-message citations — citation text only, kept.

Rebuild after the fixes: `_staging/w99_wave2_build3.log` — **`Result: Succeeded`**, 0 errors, 7
actions. Suite re-run `_staging/testrun_w99f_nullrhi.log` — **269 found / 266 Success / 3 Fail,
MISSING 0**, and the three reds are EXACTLY the documented set: `Cloth.SimConstraintsAreAuthored`
(by design, until re-author), `EscapeAndLoseGatesResolveAgainstRealLevels` (by design),
`MenuRowsEmitCVarReceipts` (pre-existing D3 red, assigned to B12/D9). All three gate-fix repairs
(`MixerStateDump`, `ButtonsGreyUntilActive`, `PaperWhite`) are green. **WAVE-3 GATE MET** —
wave 3 launched (B10 B11 B12 B13 B14 B15).

## Wave-3 lane outcomes (verified at source by the orchestrator)

- **B10 (plugins, 28/28 unique findings fixed)** — 20 files, +305/−167 vs baseline file
  `_staging/w99_b10_baseline_diffstat.txt`. Sampled verified: `StreamlineDLSSG.cpp:286-287`
  read-before-test order; `StreamlineDXGISwapchainProxy.cpp:74-88` COM identity returns `this`
  for IID_IUnknown/IID_IDXGIObject/IDXGIDeviceSubObject; `NISLibrary.cpp:58-77` enum validation.
- **B11 (plugins, 19 FIXED / 1 DEFERRED)** — 16 files +145/−167. Verified: zero
  `check(!InDLSSState->DLSSFeature)` remain; `NGXVulkanRHI.cpp:451`
  `InBiasCurrentColorSubrectBase.Y = InArguments.SrcRect.Min.Y`; `DLSSUpscalerModularFeature.cpp:419`
  `return NullOpt;` in the Auto arm. DEFERRED: DILATE_MOTION_VECTORS shader-permutation removal
  (needs build validation; RV29 classes it cleanup) — scheduled with B16-era or wave-4 follow-ups.
- **B13 (menu/game mode, 11 FIXED + 1 handoff + 3 DEFERRED)** — verified: D11 per-screen Esc
  policy lives ONLY in `UGNMenuSystem::ToggleMenuFromEscape` (`GNMenuSystem.cpp:1004-1067`, declared
  `.h:652`, called only from `GNCharacter.cpp:930`; arms: Settings→`BackFromSettings` `:1028`,
  Pause→`CloseMenu` `:1036`, MainMenu→`CloseMenu` documented `:1039-1051`, NightResult inert
  `:1053-1060`). D12: `TryApplyPendingState` `:1773-1850` input-first `:1796-1801`, verify line
  `:1836`, reason plumbing `.h:1120`/cpp `:1898-1899`. **Handoff:** reject-CloseMenu-on-NightResult
  (finding 06) must land product (`GNMenuSystem.cpp:939`) + test (`GNMenuWidgetTests.cpp:2209-2211`)
  together in B7 — a lone product guard would redden the wave-4-owned green test.
- **B14 (Config, comment/citation scope only)** — four bullets verified: `DefaultEngine.ini:373`
  (9 uplugin manifests 5.8.0→5.9.0, zip remains 5.8), nav re-points `:902`/`:907`/`:913`,
  `DefaultDeviceProfiles.ini:196-198` LightingMode citation, `DefaultGame.ini:45-46` re-read.
- **B16 launched (follow-up lane)** — takes B13's three handoffs in files B13 does not own:
  04 (`PresentMainMenu` commits screen before resolving PC, `GrandpaNightGameMode.cpp:785`/`:843`/`:854`),
  05 (stale comment `:705-710` + dead guard `:845-852` vs real gate `ShouldPresentMainMenu:744`),
  13-last (`GNMenuPlayerController.h:8` stale SetGamePaused claim; real call `SetPause`,
  `GNMenuSystem.cpp:1807`, 5.9 `PlayerController.h:1751`/`:2184`). Owns
  `GrandpaNightGameMode.cpp/.h` + `GNMenuPlayerController.h` — no overlap with B12/B15.

### B16 outcome — 3/3 FIXED, verified at source by the orchestrator

- **04** — PC hoisted: `GrandpaNightGameMode.cpp:827-836` (before any mutation), setters
  `:842-862`, `OpenMainMenu()` at `:872`; the three un-hoistable widget failures roll the commit
  back via `Menu->CloseMenu()` at `:885` (`CreateWidget` null), `:908` (`AddToPlayerScreen` false),
  `:917` (`PresentScreen` refused); `MenuWidget = Widget` only at `:923` after the handoff. All
  four failure log lines preserved verbatim. `.h` untouched.
- **05** — stale comment `:705-711` now names the real gate (`ShouldPresentMainMenu` `:746`,
  called `:810`); second false comment (`:838-841`) rewritten (blocker list not consulted;
  `OpenMainMenu` cannot refuse); dead guard removed and replaced by the reachability proof
  `:864-871` (`OpenMainMenu` → `SetScreen` assigns `ActiveScreen` unconditionally, `:1123-1124`;
  `IsMenuOpen()` is exactly `ActiveScreen != Closed`, `.h:793`; UB = C++ instantiation, `.h:939-940`
  moot). `reason=subsystem-refused` = 0 hits in the file (grep verified).
- **13-last** — `GNMenuPlayerController.h:8-10` restated: `APlayerController::SetPause`, called
  `GNMenuSystem.cpp:1807`, **declared `PlayerController.h:669`**. ⛔ B13's `:1751` attribution was
  WRONG — that is `bShouldPerformFullTickWhenPaused` (`:1751`); orchestrator re-read 5.9 source:
  `SetPause` declaration `PlayerController.h:669` (doc `:666`). B16 caught the conflict.
- Extras: stale "5.8" label at `:898` corrected (5.9 `AddToViewport:342`/`AddToPlayerScreen:351`).
  **Follow-up dispatched**: two stale citations in `GNMenuSystem.cpp` (`:990` old PresentMainMenu
  range; `:997` old `:843`) re-pointed by B16 to `:787-942` / `:872`. ✅ Verified: both re-pointed,
  old strings 0 hits, comments only.

## B12 outcome — RV02-01..10 all FIXED, D9/D10 implemented, gate-red verdict (a)

Verified at source by the orchestrator (the claims below were re-read, not inherited):
- **RV02-01**: `SetToDefaults` `GNGameUserSettings.cpp:2965`, defaults `:2993-2994`
  (`AAMode = GNRepresentativeDLSSRow`, `bRayReconstruction = true`), probe-not-used rationale
  `:2983-2992` (ValidateSettings runs before the DLSS module loads), ownership `:3050`.
- **RV02-02**: latch `UPROPERTY(Config)` `h:2030-2031`; `PostInitProperties` `:824-846` binds
  `OnFEngineLoopInitComplete` `:841-845`; handler `:848-857` re-applies after all module phases.
- **RV02-03**: push `:2095` `Scalability::SetQualityLevels` BEFORE read-back `:2097-2105`
  (rationale `:2076-2094`).
- **RV02-05 / D10 both directions**: `SetAAMode` `:2146-2167` (RR off + log when row not DLSS);
  `SetRayReconstruction` `:2185-2229` (refusals `:2201-2216`, AA coerced to DLSS `:2218-2227`).
- **RV02-07**: `MusicLoudnessDb` re-asserted, rationale from `:3058`.
- **RV02-09**: `NoteAudioTierMiss` `:4011` → `GNNoteOutOfPassRefusal(G_AudioTierName)` `:4025`.
  RV02-10: ini pointers re-measured, version claims 5.9 (`h:1536`, `h:1726-1729`, `h:1816`).
- **⛔ THE GATE RED — verdict (a), and the mechanism is verified against the failing log.**
  Test id corrected: `NightWithGrandpa.Settings.CVars.MenuRowsEmitCVarReceipts`
  (`GNReflexRowTests.cpp:989`; the engine's own `Test Started` line at
  `_staging/testrun_w99e_nullrhi.log:7196` confirms). Root cause measured: 5.9's ONE shared
  `r.Lumen.HardwareRayTracing` — GI=LumenSW wrote 0 (`cpp:1729`), then the Reflections RayTraced
  arm wrote it back to 1 (`cpp:1810`) in the SAME apply, so GI's receipt read
  `before=1 after=1 changed=0` (`testrun_w99e_nullrhi.log:7201`). Fix in tree: reconciliation
  `cpp:1452-1468` — `bGILumenBackendChosen` (set by `SetGIMode` `h:480`, cleared by
  `SetReflectionsMode` `h:486`) makes the most-recently-touched row win; GI row commit calls
  `SetGIMode` (`GNMenuSystem.cpp:2650-2651`), reflections are coerced to Lumen with a log line,
  the RayTraced arm no longer runs, HWRayTracing ends 0 → `changed=1`. Test assertion UNTOUCHED
  (`:1220-1225` `ChangedLines > 0 || bDocumentedNoOp`; headline `:1241` `RowsProven >= 3`).
  Boot case preserved: flag false → GI coerced to LumenHW (documented hardware precedence).
- Residual UNVERIFIED (B12, no build/suite in-lane): fresh-profile boot write; persisted choice at
  launch; `OnFEngineLoopInitComplete` firing; MenuRows green in-suite; compilation of the 3 files.
  Diffstat (cumulative vs HEAD, includes the pre-existing CVar-migration baseline):
  `GNGameUserSettings.cpp +939/-?`, `.h +283`, `GNReflexRowTests.cpp +311/-?` — 1211 insertions,
  322 deletions total.

## B15 outcome — 46 FIXED / 1 PARTIAL / 0 STALE / 0 REJECTED (47 findings)

Verified at source by the orchestrator:
- **RV28-1** (`GNPhysicalMaterialTests.cpp`): refusal driven on the real asset
  `/Game/GrandpaNight/PhysicalMaterials/PM_GN_Gravel` `:331`; premise MEASURED from the live slot
  (`GetPhysicalMaterial` `:296-297`, `CountMaterialReferencers` `:298-299`); AddError + return on
  registry-unanswerable `:305-311` or not-shared `:312-319`; sharing token required
  (`owned_by_another_surface`/`material_shared` `:342-357`), `sharing_unverified` and earlier gates
  rejected by name `:358-361`; out-of-range safety belt `:325-326` asserted `:366-367`; receipt
  must EXIST before read `:371-377` (the old FindRef-on-absent-key 0.0f trap).
- **RV28-8**: header status rewritten to measured (five `Result={Success}` at
  `_staging/testrun_w99_nullrhi.log:4230/4239/4246/4259/4271` — line-exact verified by the
  orchestrator; `SharedMaterialIsRefused` was among them, green under the old trivial premise).
- **RV28-11** (`GNModuleBoundaryTests.cpp`): `IsForbiddenType` is `Type != TEXT("Runtime")`
  `:368-371`; synthetic non-Runtime control `:649-701` (Client, ClientOnly, Server, ServerOnly,
  Program, Uncategorized). **RV28-12**: per-block empty-error `:505-525`, `AddRange(new string[]`
  shape check `:127-141`, `CollectAllDependencies` `:371-405`.
- **RV13-14** (`GNPhysicalMaterialAuthor`): material packages saved `:876-908`; mesh saved only on
  slot-pointer change `:910-926`; `saved` counts packages `:925`.
- **RV13-17**: the sharing gate now measures with `CountPackageReferencers` `:189-207` /
  public `CountMaterialReferencers` `:336-352` (decl `.h:247`); ordinal-changing write refused on
  >1 referencer (`slot.material_shared`) or unanswerable registry
  (`slot.material_sharing_unverified`) `:730-761`; same-ordinal idempotent `:716-719`.
- **RV13-19**: `engine.default_physmat_missing` `:1030-1039`, `bLoaded` only after `:1056`.
- **RV13-20 PARTIAL**: 3 of 4 sub-items fixed (62/61/60 arithmetic `.h:34-37`; 5.9 call graph with
  `RebuildPhysicalMaterials` separate at `PhysicalMaterial.cpp:91-104`; four-asset truth).
  **DEFERRED, out-of-lane → wave 4**: `GNSpatialDownmix.cpp:63-64` angle label,
  `GNSpatialDownmix.h:486-496` GetMaxChannels doc, 5.8 citations at `GNSpatialDownmix.cpp:1-4`
  and both headers, plus `GNAudioDirector.cpp:1496` "zero PhysicalMaterial assets" — pointers have
  drifted again; the owning lane must re-point before quoting.
- **No new `IMPLEMENT_SIMPLE_AUTOMATION_TEST` functions** (suite count unchanged at 269); premises
  changed in place in `GNPhysicalMaterialSharedRefusalTest` (`:264/:268-380`), the census control
  (`:509`), both module-boundary tests (`:463`, `:593`).
- **AssetRegistry linkage**: `Engine.Build.cs:98` lists `AssetRegistry` in its dependency list
  ("Here until we update all modules…") — verified by the orchestrator; the transitive include and
  link path hold. Add the explicit module dependency at the next Build.cs touch (cleanup).
- Residual: compile untested in-lane; `SharedMaterialIsRefused` fails CLOSED by design (measured
  premise AddErrors rather than weakening).

**WAVE-3 ALL LANES COMPLETE.** Build gate launched (`_staging/w99_wave3_build.log`). Suite
expectation: 269 found, exactly TWO reds survive — `EscapeAndLoseGatesResolveAgainstRealLevels`
and `Cloth.SimConstraintsAreAuthored` — with `Settings.CVars.MenuRowsEmitCVarReceipts` turning
green via B12's reconciliation. Any other red is a wave-3 regression.

## Wave-3 build gate #1 — FAILED (OtherCompilationError), one file

`_staging/w99_wave3_build.log:258` `Result: Failed (OtherCompilationError)`. 102 actions ran;
plugins all compiled and linked. The ONLY compile errors are in `GNPhysicalMaterialAuthor.cpp`
at `:751-763` (B15's RV13-17 sharing gate):

- `C7595` consteval format check → `X(NotEnoughArguments, …)` on both new `FString::Printf`
  calls (`:750-755`, `:759-763`), plus `C4834`/`C2059` parser fallout at `:755`/`:763`.
- **Orchestrator measurement, so the lane does not re-derive it:** concatenated literal A is
  pure ASCII, 262 chars, `%` at 34 (`%s`), 42 (`%d`), 94 (`%s`) — 3 specifiers, 3 args.
  Literal B 169 chars, `%` at 22/30/36/56 — 4 specifiers, 4 args. Lengths match the
  compiler's array sizes (263 / 170 incl. NUL). The sibling call `:729-732` (5 specs, 5 args)
  uses the SAME mixed `TEXT("…")`+narrow-literal continuation style and compiles.
- **Diagnosis:** the NotEnoughArguments verdict is an artefact of these two expressions'
  literal splicing (mixed wide/narrow continuation), not of format content. Fix dispatched to
  B15: each format literal becomes a SINGLE `TEXT(...)` on one physical line, message text and
  arg lists unchanged. Rebuild follows the lane's report.

**Rebuild gate #2: `Result: Succeeded`** (`_staging/w99_wave3_build2.log`, 4 actions, 41.39 s,
0 errors). The single-line literal rewrite cleared the consteval failure — the splice was the
trigger, confirmed empirically. Suite gate launched (`run_suite.ps1 -Tag w99g`).

## Suite gate — w99g: 269 found / 266 Success / 3 Fail, MISSING 0

`_staging/testrun_w99g_nullrhi.log`, engine saw the filter INTACT (`GrandpaNight+NightWithGrandpa`).

| Red | Classification |
|---|---|
| `Cloth.SimConstraintsAreAuthored` | by design, until `CA_GN_Cloak` re-author |
| `EscapeAndLoseGatesResolveAgainstRealLevels` | by design |
| `PhysicalMaterial.SharedMaterialIsRefused` | **wave-3 regression (test)** — B15's RV28-1 rewrite |

✅ `Settings.CVars.MenuRowsEmitCVarReceipts` is **GREEN** — B12's reconciliation works.

**Diagnosis of the third red (measured, from the run's own output):** every assertion in the
rewritten body passes by construction — the log shows the measured premise (`M_Tower_Concrete,
ordinal 1, referenced by 12 on-disk packages`), the refusal text contains BOTH
`slot.material_owned_by_another_surface` and the safety-belt `slot.index_out_of_range`, 2
refused / 0 written / 0 saved, and the product's refusal receipt populates
`saved`/`slots_written` (`GNPhysicalMaterialAuthor.cpp:775-778`). The failing element is the
product's own `UE_LOG(LogGNPhysMat, Error, "physmat assign REFUSED …")` at `:784`: **UE
automation captures undeclared ERROR log output during a test and fails the test on it.** The
OLD test was green only because its refusal came from the `physmat.load_failed` guard
(`HEAD:GNPhysicalMaterialAuthor.cpp:506`), which returns WITHOUT an Error log. Fix dispatched
to B15: `AddExpectedError(TEXT("physmat assign REFUSED"), Contains, 1)` before the call
(5.9 signature verified `AutomationTest.h:1993`). Rebuild + re-run follows; if the red
persists after the declaration, the next instrument is the automation report export
(`Automation SetReportExportPath`) to get the per-assertion message.

## ✅ WAVE-3 GATE MET — w99h: 269 found / 267 Success / 2 Fail, MISSING 0

`_staging/testrun_w99h_nullrhi.log`; rebuild before it `_staging/w99_wave3_build3.log`
`Result: Succeeded`. The two surviving reds are EXACTLY the by-design set:
- `GrandpaNight.Cloth.SimConstraintsAreAuthored` — until `CA_GN_Cloak` re-author.
- `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` — by design.

Both wave-3 regressions fixed and green in-suite: `Settings.CVars.MenuRowsEmitCVarReceipts`
(B12 reconciliation) and `PhysicalMaterial.SharedMaterialIsRefused` (B15 — `AddExpectedError`
at `GNPhysicalMaterialTests.cpp:332`; the diagnosis was confirmed by the green re-run).
**Wave 3 closed.**

## Wave 4 launched (2026-12-07) — 7 lanes, file-exclusive

Dispatch record: `_staging/w99_wave4_dispatch.md`. Roster:
- **B7** — the 41 UI/render/loading TEST findings (RV17 H1-H6/M1-M6/L1-L8, RV25-1..12,
  RV21-1/2/3/10..13, RV28-2/3, RV03-F9 test-side strings) over the five menu/loading test
  files, **plus B13-06 product+test in one change**: reject generic `CloseMenu` on
  `NightResult` (`GNMenuSystem.cpp:939`) while flipping `GNMenuWidgetTests.cpp:2209-2212`.
  ⛔ Orchestrator-measured trap in the brief: `LeaveNight()` calls `CloseMenu()` itself at
  `:1367` (unpause-before-travel) and IS the result-row exit path proven in w73/w92 —
  B7 must design a sanctioned bypass (CloseMenuCore / leaving latch), and trace the
  deferred dismissal machinery `GNMenuSystem.cpp:3043-3160` for soft-lock regressions.
- **P1** — remove the dead `DILATE_MOTION_VECTORS` shader permutation (B11's deferral) in
  the DLSSUtility `VelocityCombinePass.cpp`; ⚠ two files share that name (DLSSUtility and
  StreamlineShaders — the second is report-only, out of edit scope).
- **A1** — RV13-20's deferred audio doc truth: `GNSpatialDownmix.cpp:1-4` 5.8 citations,
  `:63-64` angle label, `.h:486-496` GetMaxChannels doc, `GNAudioDirector.cpp:1496`
  "zero PhysicalMaterial assets" (verify the four-asset truth on disk first).
- **C1** — RV32 L-18 re-verification after B14's four fixed bullets; Config comment scope
  only, values reported not edited; final `git diff` must be comment-only lines.
- **W1** — mandatory web verification through proxy `127.0.0.1:4444`: AddExpectedError
  semantics, OnFEngineLoopInitComplete ordering, 5.9 consteval format sanitizer,
  5.9's documented DLSS/Streamline support level.
- **V1** (read-only) — audit B12's `GNGameUserSettings.cpp/.h` change: SetToDefaults
  coverage of every `UPROPERTY(Config)` field, reconciliation reachability in every
  mutation order, `bGNDLSSSurfaceOwned` ownership, dead branches, delegate double-bind.
- **V2** (read-only) — audit B10/B11 plugin fixes against RV29/30/31 + the ledger's claimed
  exemplars; regression hunt (COM refcounts, enum gaps, silent no-op guard replacements).

Next after lanes report: wave-4 build gate (`_staging/w99_wave4_build.log`) → suite →
**E1** (editor lane, cloth re-author; only after the gate is green — UBT refuses while the
editor holds the Live Coding mutex). E1 target: `CA_GN_Cloak`'s
`Cloth.SimConstraintsAreAuthored` red — the w98 constraint authoring appears to have been
wiped by the v4 cloak import (`b7f214f`/`fabf85f`), so E1 re-runs `ApplySimulationConstraints`
on the current asset and proves the test green.

### C1 outcome — RV32 L-18 CLOSED, all four bullets, ZERO edits

Lane made no edits; every bullet was already correct in the working tree after B14. Verified
at source by the orchestrator: `DefaultEngine.ini:373` (nine uplugin manifests 5.8.0→5.9.0,
zip remains 5.8 — lane proved the bump against `git show HEAD:Plugins/*.uplugin`), `:913`
(editor-session-only, citation `NavigationSystem.cpp:1062-1073` — re-read in
`E:\fortnite\UE_5.9`, `#if WITH_EDITOR` :1062 / reader :1063 / `#endif` :1073, exact),
`:934` (`index 0 is the 44/196 entry below` matches `:936`'s `AgentHeight=196.000000`),
`DefaultDeviceProfiles.ini:196-198` (LightingMode is reference-only; live config has no such
key — only three `.bak-*` backups carry it, which are not live config). Lane's own note: the
cumulative working-tree diff of these two files includes 9 non-comment lines from EARLIER
sessions (not from any review lane; B14 and C1 are both comment-only). Registry §5 L-18 row
is now fully closed out.

### P1 outcome — DILATE_MOTION_VECTORS cleanup LANDED (RV29 §16 / B11 deferral)

4 files under `Plugins/DLSS`: `VelocityCombinePass.cpp` (permutation class, domain, params,
signature, dead flag+ternary, Set, RDG event name), `VelocityCombinePass.h` (signature),
`VelocityCombine.usf` (193→96 lines; dead dilated branch incl. `#error` arm removed; live
path textually unchanged), `DLSSUpscaler.cpp` (single call site `:803-809` −2 args).
Orchestrator-verified at source: `DILATE_MOTION_VECTORS|FDilateMotionVectorsDim` = 0 hits in
`Plugins/DLSS`; domain is now `TShaderPermutationDomain<FSupportAlternateMotionVectorDim>`
only (`VelocityCombinePass.cpp:50`); signature ends `FIntRect InputViewRect`
(`.h:30`, `.cpp:88`); call site ends with `InputViewRect` (`DLSSUpscaler.cpp:808`); the .usf
keeps `#if SUPPORT_ALTERNATE_MOTION_VECTOR` (`:82-93`); the 3 remaining `TemporalJitterPixels`
hits are the NGX `JitterOffset` path in `DLSSUpscalerPrivate.h`, not the pass. Behavior-neutral:
the flag was `const false`, output extent was already `InputViewRect.Size()`.
⛔ Reported, NOT edited (outside Plugins/DLSS): the StreamlineCore `VelocityCombinePass.cpp`
is NOT the same defect — its dilate flag is caller-supplied from the live CVar
`r.Streamline.DilateMotionVectors` (default 0), so removing it would delete a supported
runtime feature, not dead code. RV29 §10 was already fixed by B11 (0 hits). Compile
validation rides the wave-4 build gate.

### W1 outcome — web verification through proxy 127.0.0.1:4444 (read-only, no project edits)

Routes: scrapling `make_request` via the proxy for ordinary sites; `browser_fetch_once`
(`solve_cloudflare: true`) via the proxy for `dev.epicgames.com` and NVIDIA forums (JS-only
shells); ddg `fetch_content` for Epic forum threads. curl not needed.

- **Claim 1 CONFIRMED.** Epic API ref (`FCoreDelegates`/`AddExpectedError`): the method
  "adds a regex pattern … that this test will expect to encounter in error or warning logs
  during its execution"; CompareType Contains/Exact, Occurrences 1, IsRegex true — matches
  our `AutomationTest.h:1993` anchor. Failure half stated in an Epic forum thread: "It now
  directly fails, because of the UE_LOG in the actual source code." B15's AddExpectedError
  diagnosis is corroborated.
- **Claim 2 CONFIRMED with a correction.** "OnFEngineLoopInitComplete — called at the very
  end of engine initialization, right before the engine starts ticking. This is not called
  for commandlets." Settings load is inside `UGameEngine::Init`, before that broadcast.
  ⛔ Correction accepted and re-verified by the orchestrator: `GameEngine.cpp:1252-1253` is
  `LoadSettings(); ApplyNonResolutionSettings();` — NOT `ApplySettings`. Ordering conclusion
  unchanged; any surviving comment saying "ApplySettings" at that pointer is stale wording.
- **Claim 3 — the mechanism is CONFIRMED, the "5.9 novelty" framing is REFUTED.** The
  consteval checked-format-string sanitizer (`TCheckedFormatString` / `FormatStringSan.h`)
  exists since 5.4 and the exact `TCheckedFormatStringPrivate` consteval error was already
  seen on 5.6; `NotEnoughArguments` is a known report class from the 5.4–5.6 era. Present
  in 5.9 (local `UnrealString.h.inl:1376`, `FormatStringSan.h:508`) — our two wave-3
  compile fixes stand (the mechanism fired), but do not write "5.9 introduced it".
- **Claim 4 — Epic documents NOTHING; NVIDIA documents 8.9.1 Beta for UE 5.9 Preview 2
  only** (SL 2.14.16 / NGX 310.9.16, "experimental and should not be used in shipping
  titles"; archive tops at 8.7.2 for 5.8/5.7/5.6/5.5). Our vendored plugins are
  `8.8.0-NGX310.9.1` / `8.8.0` with hand-bumped `EngineVersion: 5.9.0` — an older 5.8-era
  package upgraded locally, consistent with B14's Config note. "Bundled with the engine" is
  false: `Engine/Plugins/Runtime/Nvidia` holds only Reflex and GeForceNOWWrapper.

### V2 outcome — B10/B11 plugin fixes audited: 51 findings, ALL CONFIRMED-FIXED, 0 new defects

Read-only lane. Every RV29/RV30/RV31 finding re-read at its current line; no claimed-but-
absent and no wrong-pointer survived into the final verdict set. Orchestrator spot-checks:
`check(!InDLSSState->DLSSFeature)` = 0 across `Plugins/**`; `BeginRenderViewFamilyDeepDVC`
and `NumDLSSGInstances` = 0; `sl_helpers.h` carries the three-branch `SL_*` macro family
(`:40-55`). Bookkeeping corrections accepted: **RV29-16 is fixed in tree** (P1 this wave
independently confirmed: pass call site `DLSSUpscaler.cpp:803-808` passes only
`InputViewRect`, velocity files shrunk) — the ledger's earlier "DEFERRED" note is superseded
by this row; B10's count reconciles as 31 raw → 28 unique after exact dupes (F1=F31-1,
F6=F31-2, F7=F31-11), matching "28/28". Pre-existing (NOT regressions, already flagged):
dead `Show*DebugOnScreenMessages` settings hooks in `StreamlineLibraryDLSSG.cpp:49-60` /
`StreamlineLibaryDeepDVC.cpp:44-47`; `GetDLSSGIsVsyncSupportAvailable` lacks `TRY_INIT`
like its siblings. F10 was cured by rename+docs with the constant retained. Compile safety
for the plugin set rests on the wave-3 receipt (`w99_wave3_build3.log`), not this lane; the
wave-4 gate re-validates it with P1's removal included.

### V1 outcome — settings audit: 1 CONFIRMED BUG, 5 dead code, 3 risks, 3 nits

Read-only; both files full (cpp 4210 / h 2097 lines), engine evidence read directly. **Q1 CLEAN**
— all 17 `UPROPERTY(Config)` fields re-asserted in `SetToDefaults :2965-3088` (with stated
exclusions). **Q2 CLEAN** — reconciliation is the first act of every apply; both mutation
orders are already covered by tests (`GNReflexRowTests.cpp:791-797`, `:836-842`).

**BUG-1 — CONFIRMED by the orchestrator end-to-end at 5.9 source:** an upgraded (pre-fix)
profile loads `bGNDLSSSurfaceOwned = TRUE`, the opposite of what the header promises, and the
owner branch then applies the old stored AA row (the RV02-01 class the ownership design was
meant to close, alive for every existing profile).
- `UnrealEngine.cpp:17350-17356`: `NewObject` → **`SetToDefaults()`** → `LoadSettings()`.
- `GameUserSettings.cpp:628`: `LoadSettings` = `LoadConfig(GetClass(), *GGameUserSettingsIni)`.
- `Obj.cpp:3187-3194`: a key is imported only `if (FindSingleValue(...))` — absent keeps the
  current value.
- `GNGameUserSettings.cpp:3050`: `SetToDefaults` writes `bGNDLSSSurfaceOwned = true`;
  nothing in the file ever writes false outside the initialiser `.h:2031`.
- Header claim falsified: `.h:2024-2029` says pre-fix inis "load as false (config-owned)".
- Consequence chain (V1-measured): owner branch `:1546` → `TryApplyDLSSUpscaler` → unverified
  `SetGNCVarInt(G_DLSSEnableCVarNames[0], 0, false, Priority)` `:1322` writes
  `r.NGX.DLSS.Enable=0` at `ECVF_SetByCode` (`:1436`) over the shipped `Enable=1`
  (`DefaultEngine.ini:480`) on a machine whose player never opened the menu; RR coerced off
  `:1570-1577`; `SaveConfig` `:1961` persists the flag so every later run repeats it.
**→ WAVE-5 item**, single owner of `GNGameUserSettings.*` + tests: make absent-key load
match the stated design (or re-state the design) with a regression test that simulates a
pre-fix ini and fails on the current code.
- **D1/D2** follow from BUG-1: the config-owned branch (`:1587-1606`) and the live-read getter
  arms (`:2175-2181`, `:2235-2241`) are unreachable in the shipped build (five test
  constructors reach them by skipping SetToDefaults). D3 `:1810` duplicate Lumen write;
  D4/D5 trivia.
- **R1** delegate handle discarded, handler unguarded (`:841-845`, `:848-857`); dangling is
  safe (TWeakObjectPtr + ExecuteIfSafe) but late instances silently never get the post-module
  apply. **R2 — wave-5 item too:** `SetRayReconstruction` latches ownership at `:2189`
  BEFORE its refusal arms `:2201/:2209`, so a refused call still hands the surface over and
  the Config save persists it. **R3** the two OFF writes pass `bVerify=false` — documented
  deliberate (`:1313-1317`, `:1666-1669`), RISK not BUG.
- **N1** three enum switches lack a default arm (silent no-write on out-of-range persisted
  values); N2/N3 doc/efficiency only.

### A1 outcome — audio doc/citation truth (RV13-20 remainder): DONE, comment-only, 4 files

- **GNSpatialDownmix.cpp** — the 5.8-era claims corrected: `USubmixEffect`/`FSubmixEffectKernel`
  do not exist in 5.9 (grep over `Engine/Source` = 0; real API `USoundEffectSubmixPreset`
  `SoundEffectSubmix.h:24-31`/`:85`); "no binaural anything" reworded to "no binaural submix
  fold" (engine's only ITD support is per-source, `ITDSpatializationSourceSettings.h:10-24`);
  **the angle label fixed** — values 1.0 / 0.70710678 / 0.5 are sin(90°)/sin(135°)/sin(150°),
  so the old "L/R hard lateral (180°)" label was the error (orchestrator-checked arithmetic);
  ~10 engine pointers re-pointed from fresh 5.9 reads.
- **GNSpatialDownmix.h** — preamble 5.8 citations → 5.9; **GetMaxChannels doc was the wrong
  FUNCTION, not just a wrong line**: rewritten to `FMixerDevice::GetNumDeviceChannels`
  (`AudioMixerDevice.h:260`, `return PlatformInfo.NumChannels`) and now says outright that
  `FAudioDevice::GetMaxChannels` (`AudioDevice.h:655`; impl `AudioDevice.cpp:917`;
  `MaxChannels = MaxSources` `:500-501`) is the concurrent-VOICE cap. Orchestrator-verified
  at 5.9 source. Both downmix files now return **0 matches for "5.8"**.
- **GNAudioDirector.cpp:1494-1508** — "zero PhysicalMaterial assets" replaced with the
  measured truth (four assets; 669 `.uasset` under Content/; default set at
  `DefaultEngine.ini:794`; steps resolve to WetConcrete BY ASSIGNMENT; Gravel/MetalGrate
  authored but unassigned).
- **Scope extension — GNAudioDirector.h:661-701** — the mirrored stale claim corrected with
  the same facts; orchestrator-verified the new text is inside the `/** */` doc block
  (comment-only) and re-checked the Config claims: `[/Script/Engine.Engine]` `:773`, key at
  `:794`, `DefaultPhysMaterialName` is `Engine.h:1405`'s `FSoftObjectPath`,
  `[/Script/Engine.PhysicsSettings]` `:759` has no such property (its own W10 note `:774-779`
  says the same). The adjacent "no UPhysicalMaterial to author" clause was also corrected
  (contradicted its own next paragraph).
- Diff caveat, stated honestly by the lane: all four files carried pre-existing uncommitted
  changes from other lanes, so vs-HEAD numstat cannot isolate the lane's lines; isolation is
  by 26 exact-string comment-only replacements + marker-filtered diff (17 of 19 hunks at
  noncomment=0; the 2 remaining hunks were not enumerated before the report truncated —
  they fall in pre-existing migration regions per the exact-string method, and the composed
  blocks themselves were verified directly by the orchestrator).

### B7 outcome — 40 FIXED / 1 NOT FIXED (M4) / 1 NOT A DEFECT (L8) / RV21-3 documented

- **RV17**: H1–H6, M1–M3, M5–M6, L1–L7 FIXED (each with a named mutation that reddens it);
  L8 NOT A DEFECT — the 288 px legend pin is a documented deliberate decision (RV17 rates it
  Low); **M4 NOT FIXED** — swapping MappedKeys between crouch/sprint still passes; the cure
  is an action-identity field on `FGNControlLegendRow` (`GNCharacter.h:88-101`), outside the
  lane's file set.
- **RV25**: 1–12 FIXED in-file. Residual: the remaining stale pointers are in
  `GNMenuButtonAnim.h:194/:594` (another lane's file).
- **RV21**: 1, 2, 10, 11, 12, 13 FIXED; **RV21-3 NOT FIXED, documented** — the loading row
  table is still a test-side restatement; closing it needs a product accessor for the
  composed lockup row metrics (`GNLoadingScreen.h/.cpp`, outside the lane).
- **RV28-2/3** FIXED beyond the review's own fix; the empty-list assertion was REMOVED with
  proof it can never fail (an empty list cannot contain the name, so the name match answers
  false regardless — report-only now), replaced by mutation-sensitive name-match /
  out-of-list / already-open assertions. **RV03-F9** test-side strings FIXED.
- **B13-06 — VERIFIED BY THE ORCHESTRATOR AT SOURCE**: guard `GNMenuSystem.cpp:992-997`
  (`result-page-owns-the-frame`) backed by a file-scope RAII depth latch `:966-974`
  (`GNSanctionedResultExitDepth`; documented choice over CloseMenuCore: the header is not
  written by the lane and a new parameter would change a Blueprint-callable signature); both
  sanctioned exits open the scope and call the same public `CloseMenu()` — `LeaveNight`
  `:1424-1428`, `ConfirmQuit` `:1458-1462`. Test flipped at `GNMenuWidgetTests.cpp:2396-2401`
  (refusal + input ownership retained + outcome preserved). Deferred-dismissal trace: the
  autoplay route calls the SAME public close (`:3207`), and `TryApplyPendingState` writes only
  input mode/pause (`bInputModeDirty`, `bPauseRequested`) — never `ActiveScreen` — so no
  deferred state can resurrect a refused close. All 11 product `CloseMenu` call sites checked:
  none besides the two sanctioned ones can run on NightResult. Cosmetic leftover: a stray
  `*/` inside the line comment at `:991`.
- Files: the five test cpp files + `GNMenuSystem.cpp` (B13-06 only). **Test count delta 0**
  (0 added / 0 removed). UNVERIFIED in-lane: the new standalone-instance fixture in
  `GNMainMenuGateTests.cpp` was copied from the green fixture but never executed — the build
  gate + suite settle it.
- **Wave-5/6 residuals opened by this lane**: M4 action-identity lane (`GNCharacter.h/.cpp`,
  `GNMenuSystem.cpp` consumer, test file); RV21-3 product accessor (`GNLoadingScreen.h/.cpp`,
  `GNLoadingScreenTests.cpp`); RV25-9 pointer fix (`GNMenuButtonAnim.h`).

**WAVE-4 ALL LANES COMPLETE.** Build gate launched (`_staging/w99_wave4_build.log`). Suite
expectation after it: 269 found / 267 Success / 2 Fail (the two by-design reds), and B7's
flipped assertions + P1's plugin removal compile and stay green.

### Wave-4 build gate — ✅ `Result: Succeeded` (`w99_wave4_build.log:107`)

Zero errors. This compiles B7's six files (five test cpps + the `GNMenuSystem.cpp` guard and
latch), P1's `DILATE_MOTION_VECTORS` removal (incl. the modified `.usf`, which the editor's
shader compiler validates at launch, not UBT — the plugin's C++ compiles clean), and A1's
three audio files. C1 made zero edits. Suite gate (`-nullrhi`, tag `w99w4`) launched; the
pass condition is 269/267/2 with the two by-design reds unchanged and B7's flipped
`CloseMenu` test green.

### Wave-4 suite gate #1 — 269 / 266 / 3: ONE wave-4 regression, diagnosed to one engine trap

`_staging/testrun_w99w4_nullrhi.log` (via `w99_wave4_suite.out`): 269 found, 266 Success,
**3 Fail**, MISSING 0, COMPLETE-FAILED. The two by-design reds are there
(`Cloth.SimConstraintsAreAuthored`, `EscapeAndLoseGatesResolveAgainstRealLevels`); the third
is B7's: `GrandpaNight.Menu.ButtonAnim.EveryReachableStateMeetsWCAAG`.

- **Failing assertion** (`testrun_w99w4_nullrhi.log:4083`): "the page's own backdrop is the
  constant this ratio is measured against" — `GNMenuButtonAnimTests.cpp:527`,
  `PageCDO->GetBackdropColor().Equals(GNMenuButtonAnim::BackdropColor, 0.0f)`.
- **CAUSE, verified at 5.9 source by the orchestrator**: `FLinearColor::Equals(ColorB,
  Tolerance)` uses STRICT `<` per channel (`Runtime/Core/Public/Math/Color.h:342-345`), so a
  tolerance of `0.0f` makes `0 < 0` false **even for identical colours** — the assertion can
  never pass. Exact comparison is `operator==` / `operator!=` (`Color.h:332-339`).
- **Same-trap sweep**: `GNMenuWidgetTests.cpp:1339` asserts
  `!Palette.Value.Equals(Palette.Label, 0.0f)` — always false-then-negated → **always true**,
  a brand-new tautology (RV17-H2's first half). Dispatched to B7 with both sites: operator==
  / operator!= + a comment recording the strict-`<` trap.
- Everything else wave-4 is green in this run: B13-06's flipped assertions, P1's plugin
  removal compile, A1's files, and the new `GNMainMenuGateTests` standalone fixture executed
  without a failure. Rebuild + re-run follows B7's two-line fix.
- **B7's fix verified at source**: `GNMenuButtonAnimTests.cpp:530-531` now
  `GetBackdropColor() == GNMenuButtonAnim::BackdropColor` and
  `GNMenuWidgetTests.cpp:1343-1344` now `Palette.Value != Palette.Label`, each with a comment
  recording the strict-`<` trap and citing `Color.h:342-345` / `:332-339`. B7's sweep found
  no other colour-tolerance-0 comparison in its five files (the only other `Equals(`
  occurrence is `FString::Equals` with an explicit search-case — correct).

### ✅ WAVE-4 GATE MET — w99w4b: 269 found / 267 Success / 2 Fail, MISSING 0

Rebuild + re-run after B7's fix: `_staging/w99_wave4_build2.log:63` `Result: Succeeded`;
`_staging/testrun_w99w4b_nullrhi.log` = 269 / 267 / 2 with exactly the by-design pair:
`Cloth.SimConstraintsAreAuthored` and `EscapeAndLoseGatesResolveAgainstRealLevels`.
`EveryReachableStateMeetsWCAAG` is green, and the corrected H2 assertion executes its real
inequality. **Wave 4 closed.**

## Wave 5 launched (2026-12-07) — S1 + B18 + B19 (file-exclusive), E1 after the gate

- **S1** (settings): BUG-1 (pre-fix ini loads player-owned; header claim false — chain
  verified in the V1 entry), R2 (ownership latch before refusals), R1 (init-delegate handle +
  guard), D3/D4/D5 dead code, N1 default arms; regression test replaying the boot sequence
  with a temp ini. ⛔ The fix must not reopen RV02-01 — the tension between the engine-boot
  SetToDefaults (upgraded profile must NOT inherit ownership) and the menu's Restore Defaults
  (mid-session MUST own, or stale cvars) is the design problem of the lane.
- **B18** (M4): action identity on `FGNControlLegendRow` (`GNCharacter.h:88-101`), filled in
  `ControlLegend()`, consumed in the legend builder, asserted in the M4 test so swapping
  MappedKeys reddens. Files: `GNCharacter.h/.cpp`, `GNMenuSystem.cpp`, `GNMenuWidgetTests.cpp`.
- **B19** (RV21-3 + RV25-9): product accessor for the composed loading-lockup row metrics
  (`GNLoadingScreen.h/.cpp` + test rewrite), and the two stale pointers at
  `GNMenuButtonAnim.h:194/:594`.
**E1** (cloth, editor) launches only after the wave-5 build gate is green.

### E1 package prepared (2026-12-07) — waiting on the wave-5 gate

- **Pre-state, measured from the w99w4b suite log** (`testrun_w99w4b_nullrhi.log:3877`):
  `lod 0: verts=5198 kinematic=1482 dynamic=3716 tethers=3023 untethered=693 bad_anchor=3023
  max_tether=108.8cm hem_max_distance=7.2cm` — all 3023 tethers anchor on a dynamic vertex,
  693 dynamic vertices carry none. The red assertions are `:4319` (untethered) and `:4326`
  (bad anchor).
- **Entry point pinned:** `UGNClothAuthorLibrary::RepairClothSimConstraints`
  (`GNClothCollectionAuthor.h:357-361`, impl `.cpp:3117`) — in-place, idempotent, saves only
  after post-`Build` verification. `AuthorClothAsset` is NOT the right call: it rebuilds the
  whole bind chain, which the v4 asset (`b7f214f` lineage) must keep.
- **Hem argument is 7.2, not the 60 default:** the verifier tolerance is
  `|resolved − authored| ≤ 1.0 cm` (`.cpp:476-484`) and the current map resolves 7.2 on
  range [0,12]; passing 60 would be refused by design. Repair preserves the range because
  its range params default to −1 = keep (`.cpp:725-726`, RV01-05).
- **Driver package:** `_staging/w99_e1_clothfix.py` (two repair calls in one process,
  disk size+sha256 before/after1/after2, `IDEMPOTENT_BYTES`), `_staging/w99_e1_clothfix_go.ps1`
  (kill → re-arm PackageRestoreData → `E:\fortnite\UE_5.9\...\UnrealEditor.exe` with
  `-ExecCmds="py …"` → bounded log poll → kill → receipt), `_staging/w99_E1_brief.md`.
  ⛔ w95's wrapper hardcoded the UE 5.8 editor path; the 5.9 path is from `run_suite.ps1:482`.
- **Acceptance:** every test gate at `GNClothAssetTests.cpp:4306-4348` must hold on the
  library's own per-LOD line — kinematic>0, tethers>0, untethered==0, badAnchor==0,
  maxTether≤300, 0<hem≤12 — and the suite's `SimConstraintsAreAuthored` must go green
  in the orchestrator's own run.

### B18 — RV17-M4 closed (verified at source 2026-12-07)

- `FGNControlLegendRow::ActionName` at `GNCharacter.h:105` (doc :91-104), written by
  construction in the `Add` lambda at `GNCharacter.cpp:362`; the nine-row table at :373-386
  names each action at its own `Add`. Producer and table are one source, as required.
- Test extended in place (`GNMenuWidgetTests.cpp:4750-4811`): per-row forward pairing —
  every claimed key resolves to the row's OWN action (`:4784-4787`); reverse — the row claims
  exactly the keys that action binds (`:4801-4809`); one-row-per-action uniqueness
  (`:4769-4772`). The pre-existing set assertions stay (`:4712-4748`), and the misleading
  count comment is corrected at `:4813-4819`. This is the first assertion in the suite that
  can observe a `MappedKeys` swap.
- ⛔ **Brief corrected by the lane:** `AddControlsLegendSection` is `GNMenuWidget.cpp:2813`
  (decl `GNMenuWidget.h:802`), NOT `GNMenuSystem.cpp` — that file has zero legend matches.
  No consumer edit is needed (the builder reads whole rows from `ControlLegend()`; grep
  confirms it is the only consumer). Files touched are exactly the three owned.
- Test-count delta 0 (existing test extended). Suite proof comes with the wave-5 gate.
