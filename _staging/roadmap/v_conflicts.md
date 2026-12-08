# V — documentation conflict adjudication (read-only lane)

HEAD `b0cb55e`, tree clean, measured 2026-12-07. Source of truth = the tree at HEAD, not either
document. Read-only lane; this file is the only write. Engine sources read at
`E:\fortnite\UE_5.9`. Counts below are line hits from `grep -c` / `ReadAllLines`, never
`.Matches.Count`.

## Summary

17 conflicts adjudicated. **16 resolved in favour of one side (or both-stale); 1 genuinely
unresolved** (LTO object count, needs a link log). Two sub-questions remain runtime/editor
questions rather than doc conflicts: cutscene framing quality and tower navmesh coverage.

The pattern: README is a 2026-10-05 snapshot and is wrong wherever the product moved after it;
AGENTS §4 is newer but contains stale rows (`:704`, `:694`, `:696`, `:699`, `:706`) that its own
§6 already retracts.

## Resolution table

| # | Conflict | Verdict | Evidence measured this lane | If unresolved |
|---|---|---|---|---|
| 1 | Trees: README says no tree meshes / birch blocker vs AGENTS 153 vegetation / 67 trees | **AGENTS right; README false** | Tree assets exist at HEAD: `Content/Art/Park/SM_ParkTree_Decid.uasset` 32 557 163 B, `SM_ParkTree_Broad.uasset` 5 481 047 B, `SM_ParkFir.uasset` 6 287 461 B (mtime Dec 6 19:56-19:57). `_staging/park_census.json`: `actor_count 314`, `vegetation_count 153`, `anything_named_birch []`. Recomputed tree actors = **67** over the artefact's 8 mesh names, **70** if `SM_ParkTree_Broad2` (3) is included. README.md:875 `Ни одного меша-дерева в Content/` refuted by file existence alone; Sketchfab 401 gated nothing | — |
| 2 | Chaos Cloth: README `UChaosClothAsset не существует НИГДЕ` vs AGENTS exists/bound | **AGENTS right on existence/binding; README false. AGENTS's "constraints FIXED" is regressed at HEAD** | `Content/GN_Character/CA_GN_Cloak.uasset` **1 401 344 B**, mtime 2026-12-06 19:56:47, sha256 `7d95e7dff30e2e71…`; byte scan `ChaosClothAsset` ×5, `Dataflow` ×4. `GN_Cloth.uasset` 11 921 B, `ChaosClothAsset` ×0. Tests at HEAD: `AssetIsAClothAssetNotAMaterial` Success (`testrun_w99w5_nullrhi.log:3818`), `AssetHasSimulationData` Success (`:3811`), `SimStaysFiniteAndSeated` Success (`:3928`), **`SimConstraintsAreAuthored` Fail** (`:3876`) `tethers=3023 untethered=693 bad_anchor=3023` (`:3878`). Binding last measured non-null: `Research/build_report_truthpass_2026-10-06.md:583` `GetSectionClothingAsset(0,2)` is now non-null, reproduced twice, on `GN_Grandpa_v43` | Re-measure `GetSectionClothingAsset` after the v4 re-import (`b7f214f`) if the binding itself is to be claimed at HEAD, not just "was bound in October" |
| 3 | v43 mesh: README `v43 НЕ ИСПОЛЬЗУЕТСЯ` vs AGENTS used from C++ | **AGENTS right; README false** | `Source/GrandpaNight/GNThreat.cpp:1171-1172` `static const TCHAR* const DesiredMeshPath = TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43");`; `:1187 LoadObject<USkeletalMesh>(…)`; `:1191 MeshComp->SetSkeletalMesh(V43);`, inside `AGNThreat::BeginPlay()` (starts `:1116`). Runtime receipt `_staging/w21_pie_L_ParkNight_140611.log:3340` `threat mesh swapped GN_Grandpa -> GN_Grandpa_v43; physics bodies now 2`. AGENTS's cited `:1131`/`:1150` have shifted to `:1172`/`:1191` | — |
| 4 | Cutscene camera tracks: README `binding_count 0` and AGENTS §4 `cut_tracks=0` / "camera missing content" | **BOTH DOCS STALE at HEAD — cuts now exist and are bound** | `_staging/testrun_w99w5_nullrhi.log:4481` `CameraCutsAreBound` **Success**; `:4483-4485` each asset `cut_tracks=1 (root-list only=0) counted_cuts=1`; `:4486` `camera cuts across the three assets: sections=3 bound=3`. The test now asserts non-vacuously: `GNCutsceneEndpointTests.cpp:389-393` `Sections > 0`, `:397-400` `CutTrackCount >= 1`, `:404-407` `TestEqual(Bound, Sections)`. The camera cut track lives in `Scene->GetCameraCutTrack()`, not `GetTracks()` (`:327-333`). Assets: `Content/GrandpaNight/Cutscenes/CS_0{1,2,3}_*.uasset` 18 050 / 18 190 / 18 166 B | Framing quality (does the cut compose him?) is a PIE/editor question — **NEEDS-RUNTIME**, not settled by the track list |
| 5 | Calibration reachability: AGENTS `:693` reachable vs AGENTS `:704` "ZERO callers"; README:884/888 same zero | **Reachable; `:704` and README false. AGENTS §6 item 3 (`:859-871`) is right** | Caller `Source/GrandpaNight/GrandpaNightGameMode.cpp:862` `Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass());`. Menu row `GNMenuWidget.cpp:2780` `AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary);`. Dispatch `GNMenuSystem.cpp:1149-1152 case EGNMenuAction::NitsCalibration: … OpenNitsCalibration();`. The `:704` "ZERO callers / no menu row" text is a stale §4 row contradicted by §6 item 3 in the same file | HDR branch still untested: `r.AllowHDR` is `ECVF_ReadOnly` default 0 — separate hardware question |
| 6 | Test count drift (68/0, 161/156/5, 234/233/1, 262/261/1, 270/268/2) | **Receipt of record: 270 found / 268 Success / 2 Fail, `-nullrhi`** | `_staging/testrun_w99w5_nullrhi.log:2862` `Found 270 automation tests based on 'GrandpaNight+NightWithGrandpa'`; `grep -c "Test Completed. Result={Success}"` = **268**; `grep -c "Test Completed. Result={Fail}"` = **2**; fails are `:3876 SimConstraintsAreAuthored` and `:4958 EscapeAndLoseGatesResolveAgainstRealLevels`. Stale: README.md:333 `68 … / 0`, README.md:241 `161 / 156 / 5`, AGENTS.md:699 `262 / 261 / 1`, AGENTS.md:896 `234 / 233 / 1`, `known-false-claims.md:949-955` `161 / 156 / 5`. The RHI population was not re-run this pass — never pair the two | — |
| 7 | Engine version: README:312 / AGENTS:74,84 say UE 5.8.3 | **Both stale; repo is 5.9** | `NightWithGrandpa.uproject:3` `"EngineAssociation": "5.9"`; commit `ce1fa9e` "UE 5.9 migration". Every 5.8 API/cvar citation is a hypothesis until re-run on 5.9 | — |
| 8 | Navmesh agent values: AGENTS `44 / 192` vs doc-2 `44 / 196` | **AGENTS stale; current authored value is 44 / 196** | `Config/DefaultEngine.ini:935 !SupportedAgents=ClearArray`, `:936 +SupportedAgents=(… AgentRadius=44.000000,AgentHeight=196.000000 …)`; `GNThreat.cpp:891 GetCapsuleComponent()->InitCapsuleSize(44.0f, 98.0f);` → 44 r / 196 h | — |
| 9 | Transform contract: KFC §4 "omitted fields are IDENTITY" vs AGENTS:419 refutation | **AGENTS:419 right; KFC §4 mechanism false on 5.9** | `PyWrapperStruct.cpp:641 PyGenUtil::ApplyParamDefaults(FuncParams.GetMemory(), InFuncDef.InputParams);`; `PyGenUtil.cpp:1514-1520` imports each `ParamDefaultValue`; `KismetMathLibrary.h:3945 static UE_INL_API FTransform MakeTransform(FVector Location, FRotator Rotation, FVector Scale = FVector(1,1,1));`. An omitted `scale` therefore defaults to (1,1,1), not (0,0,0). The 27-actor incident stays **unexplained**; the operational rule "send the complete transform" remains sound | — |
| 10 | Level materials: AGENTS:706 "Import the three `.obj` files" vs §6 item 4 "all exist" | **§6 item 4 right; `:706` stale** | `Content/Art/Tower/SM_Tower_Ground.uasset` 76 793 B, `SM_Tower_ShaftShell.uasset` 79 854 B, `Content/Art/Home/SM_Home_Ground.uasset` 76 612 B (mtime Dec 6 19:56-19:58). The importer run failed, not the assets | — |
| 11 | Tower navmesh: AGENTS:696 `UNVERIFIED both directions` vs KFC §52 `REFUTED, the tower bakes` | **KFC §52 right; AGENTS:696 stale** | `_staging/pie_L_TowerNight.log:2907` and `:3218` `RebuildAll building NavData: Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.` (two worlds). Scope: coverage fraction and island count remain unmeasured | Coverage/islands — **NEEDS-EDITOR** |
| 12 | "Only `Wander` reachable at runtime" (AGENTS:646-647) vs ladder observed | **AGENTS:646-647 stale; Charge reached on real input** | `_staging/w92_runC.log:2055` `chase noise gait=sprint loudness=1.6500 sprintMult=3.00`; `:2059` `threat state -> Charge`. `Stalk` on real input is still unproven (AGENTS:687) | `Stalk` + hearing distance/occlusion — **NEEDS-PIE** |
| 13 | GPU crash decode: README:886 "not decoded" vs AGENTS:701 decoded | **AGENTS right; README stale** | `Research/gpu_crash_decode_2026-10-01.md` exists and records both dumps: `Device state = Error_DMA_PageFault`, `Access Type = Write`, `GPU virtual address = 0`, `Adapter = GA104-A`. Diagnosis, not a fix | — |
| 14 | Audio provenance totals: README:1658 `0 YES` vs AGENTS:834 `44 YES / 4 NO / 3 REPLACE` | **AGENTS right; README stale (and README says so itself)** | `AUDIO_SOURCES.md:114-117`: `44 YES* — the 44 voice lines: VoxCPM2, Apache-2.0`, `4 NO`, `3 REPLACE`, `0 unclassified` | — |
| 15 | Controls counts: README:880 `8 actions / 11 BindAction` vs README:1199 + AGENTS `9 / 13` | **9 / 13 right; README:880 stale** | `GNCharacter.cpp:228-235` eight `MakeAction(...)` calls, plus `:318 MenuAction = MakeAction(TEXT("GNIA_Menu"), …)` = **9 actions**; `grep -c "EIC->BindAction"` = **13** | — |
| 16 | Shipping exe size: AGENTS:642 `180 968 960 B` (2026-11-22) vs on-disk | **On-disk measured; no HEAD Shipping build** | `Binaries/Win64/GrandpaNight-Win64-Shipping.exe` **190 835 712 B**, mtime Dec 6 19:26. The only HEAD build log is Editor (`_staging/w99_wave5_build3.log:1` `GrandpaNightEditor`, `:60 Result: Succeeded`) | Current Shipping target — **NEEDS-BUILD** |
| 17 | LTO object count: AGENTS:700 `1 161` vs KFC:1060 `1 162` | **Genuinely unresolved** | No committed link log or response file found that states the count; `grep -l "1162"` on `_staging/*.log` returned unrelated files. Both numbers are inherited from different measurement passes | Re-link Shipping with a saved object list / `/VERBOSE`, or recover the response file |

## Unresolved / NEEDS-*

- **#17 LTO 1 161 vs 1 162 — UNRESOLVED.** Needs the link's response file or a fresh verbose
  link. Do not quote either number as current.
- Cutscene framing quality — **NEEDS-RUNTIME**: the track/binding question is settled (#4), but
  whether each cut composes the antagonist still needs a PIE capture.
- Tower navmesh coverage/island count — **NEEDS-EDITOR**; only "it bakes" is settled (#11).
- HomeDawn pawn (authored start vs engine fallback), park art verdict, `antag.png` provenance —
  not adjudicable by a read-only source check; carried as UNVERIFIED by the docs themselves.

## Notes

1. **Name-table byte scans are corroboration only.** `CA_GN_Cloak` ×5 in `GN_Grandpa_v43.uasset`
   does not by itself prove a live binding (the package name table keeps every name ever
   referenced). Existence is proven by the loaded-asset tests; binding by the Oct-6 receipt
   (`GetSectionClothingAsset(0,2)` non-null). The two are not the same instrument.
2. **Cloth is the one regressed claim.** AGENTS:686's w98 "constraints FIXED" describes a
   1 275 734 B asset; the shipped asset is 1 401 344 B (v4 re-import, `b7f214f`) and fails the
   same invariants at HEAD. Existence/binding ≠ constraints authored.
3. **Test numbers are population-scoped.** 270/268/2 is `-nullrhi`; the RHI run was not
   repeated. Never mix a count from one population with a delta from the other.
4. **README's tree claim is refuted twice over** — by the asset files themselves and by the
   census — but the census is 2026-10-01 and records no locations for lamps. It proves
   existence/count, never placement.
5. **AGENTS §4 needs five row corrections, not a rewrite:** `:694` (cut camera now exists),
   `:696` (tower bakes, agent is 196), `:699` (270/268/2), `:704` (calibration reachable),
   `:706` (meshes exist). Its §6 already carries the retractions for `:704`/`:706`.
6. **This lane edited no doc.** Findings above are evidence for the synthesizer; the only file
   written is this receipt.
