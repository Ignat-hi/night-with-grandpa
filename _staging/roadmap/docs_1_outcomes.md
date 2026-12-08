# DOC-1 — README.md outcome & status extraction

Source: `E:\GNight\README.md`, 2 295 lines / 318 629 B, read in full this lane. HEAD `b0cb55e`, tree clean. The §1.3 outcome table begins at **README.md:861** (18 rows, ordered 1–11, 18, 12–17); the brief's "~900 lines" is stale — the file is 2 295 lines. Read-only lane: no measurement was re-run; **EVIDENCED** = README names a receipt/log/test/file for it, **CLAIMED** = assertion only, **OPEN** = README marks it unresolved.

## Summary

- README is a **2026-10-05 snapshot** (latest in-text date) carrying its own retraction chain; HEAD is the UE 5.9 / w99 tree, so every `file:line` and UE 5.8 API claim in it is at best historical.
- §1.3 has **18 outcome rows**: 4 can be marked DONE (O9 build, O11 audio import, O14 RT, O18 voice files); **14 remain OPEN** (O1–O8, O10, O12, O13, O15, O16, O17).
- The two release blockers README will not soften: **`antag.png` provenance is UNRESOLVED** (README.md:878, 1810-1839) and **39/39 level-material slots are UNVERIFIED** (README.md:1854-1871).
- §1.3's own numbers are internally inconsistent: O10 says 8 actions/11 `BindAction` (README.md:880) while §3 says 9/13 (README.md:1199); O7 says voice is CPML (README.md:877) while §6.7 says the CPML blocker was removed (README.md:1621).
- Big cross-document conflicts vs AGENTS.md §4: **trees** (README says none in Content; AGENTS:695 says 153 vegetation actors/67 trees), **Chaos Cloth** (README says no `UChaosClothAsset`; AGENTS:686 says the asset exists, is bound and simulates), **v43** (README says unused; AGENTS:649 says used from C++), **cutscenes/chases** (README says chases don't exist; AGENTS:694 says driven in packaged builds), **GPU crash decode** (README says not decoded; AGENTS:701 says decoded).
- Calibration-screen reachability is a **three-way contradiction**: README:884/888 says zero callers, AGENTS:693 says reachable (`GameMode.cpp:736`, `MenuWidget.cpp:2639`, `MenuSystem.cpp:929-932`), and AGENTS:704 repeats "ZERO callers repo-wide". Not resolved here.
- Test count is the most volatile number in the repo: README:333 says **68/0**, README:241 says **161/156/5**, AGENTS:699 says **262/261/1**, HEAD commit `b0cb55e` says **270 found / 268 Success / 2 Fail**. Never quote one without population + date.
- Many ✅ rows carry a ⛔ correction 1–20 lines below them; the correction is the current claim. This is by design: the file preserves retractions.

## DONE / FIXED

| Item | Evidence citation | Confidence |
|---|---|---|
| O9 — C++ builds green, Dev + Shipping | README.md:879 `Result: Succeeded ... Shipping ... 180 350 976 Б`; `_staging/build_shipping9.log`; README.md:313 | EVIDENCED (binary size/date superseded — see C10) |
| O11 — Audio imported in `Content/` | README.md:881 `Content/Audio/ = 78 аудиоассетов` (SFX 49, Music 12, Reverb 9, MetaSound 4, Attenuation 4); mirror 61; README.md:1560-1564 `music bed ... started=1`, `played=1` | EVIDENCED |
| O18 — Voice: 44 lines on playback path, 44/44 subtitle match | README.md:882 `44/44 совпадают с subtitles.json, расхождений ... ноль`; README.md:1720 `VoxCPM2, Apache-2.0` | EVIDENCED (RU/EN toggle open) |
| O14 — RT stack alive on RTX 3070 | README.md:885 `✅ Жив`; README.md:2064-2075 `r.RayTracing=True`, Nanite, Substrate, VTextures ✅ | CLAIMED (tier caveat C-notes) |
| Controls bound in C++ (9 actions incl. Esc pause) | README.md:421 `Управление ЗАБИНДИЕНО`; README.md:1175-1186 table; README.md:1185 `Esc ... пауза / главное меню` | EVIDENCED (counts conflict C11) |
| Main menu + calibration screen render | README.md:299 `Собраны в C++ ... отрендерены в PNG`; README.md:884 (27 976 / 21 520 / 56 091 B) | EVIDENCED render only (reachability C6) |
| Three cutscene level-sequences exist | README.md:887 `CS_01_Gate, CS_02_Factory, CS_03_Dawn` (17 699 / 17 842 / 17 815 B) | EVIDENCED existence only (binding 0, C7) |
| Navmesh agent 44/192 authored + baked; Park healthy | README.md:702-740 bake receipt `agent radius 44.0`; README.md:334 `441/441` park control; AGENTS.md:696 `on-mesh=441/441 (100%), 840/840 adjacency, ISLANDS=1` | EVIDENCED |
| Home navmesh bakes (retraction of "no floor") | README.md:334 `Home ПЕЧЁТ — 418/441 ... при парковом контроле 441/441`; README.md:153-157 (query_extent bug) | EVIDENCED |
| Grandpa walks | README.md:778-780 `VERDICT moves_after_lift=YES`, `x range=2197.6cm`, `max distance from start=1581cm` | EVIDENCED |
| PIE full 360 s night with a real pawn | README.md:331 `player=(-2500,4400,100)` in `H_runH_allgn.log`; README.md:127-130 | EVIDENCED (start point superseded — note N4) |
| DLSS preset L actually applied | README.md:553-556 `NGXDLSSPreset=Preset L(12), NGXDLSSRRPreset=Preset F(6)`, commit `2249ad2` | EVIDENCED |
| Audio 8-voice silent culling fixed | README.md:1431-1437 `Исправлено коммитом 2249ad2`; README.md:1507 | EVIDENCED |
| Mesh-scale fix applied | README.md:628 `Фикс применён 27.09 и подтверждён скриншотом` (`park_scale100.png`) | CLAIMED (actor counters unverified, README.md:634) |
| 49 SFX + 12 music + 4 REAPER folds on disk | README.md:1537-1539; README.md:450-460 | EVIDENCED |
| 196 downloads verified byte-for-byte | README.md:1961 `196/196 PASS`, `221 979 609` B | EVIDENCED |
| Factory 10 meshes exist in `Content/Art/Factory/` | README.md:476-518 `10 фабричных мешей`; blocker #1 closed | EVIDENCED |
| "Full LTO" refuted by measurement | README.md:313/879 `/O2 — 0 из 98`, `/GL — 26`, `/LTCG — 3`; `35` of `1161` objects | EVIDENCED |

## OPEN / NOT DONE

| Item | Last-known state | Evidence citation | What remains |
|---|---|---|---|
| O1 — 4 playable levels | 4/4 exist and open; 39/39 material slots unconfirmed; Home spawn open per row; Tower navmesh UNVERIFIED | README.md:871 | open both Tower/Home, capture frames, eyes; Tower bake band vs floor z0; Home lacks H1–H7 zones; Tower missing 61 of 82 prop actors |
| O2 — Park is not a greybox | 🚧 strongly advanced, verdict `UNVERIFIED`; only proof `park_native.png` is 20 h stale | README.md:872 | fresh `list_actors` roster after save, or open `park_scale100.png` / `park_D_sky.png` with eyes |
| O3 — Park sky | ⏳ `UNVERIFIED`; "86.7–89 % black" is an exposure artifact, not a sky defect | README.md:873 | capture after exposure settles (>=10 s or 3rd frame) |
| O4 — Factory interior | ⏳ `UNVERIFIED`; floor-gap claim refuted by measurement but `BUILD_REPORT.md` §0.8 still open | README.md:874 | settled-exposure frame; reconcile the two records (README.md:874 says contradiction is recorded, not guessed) |
| O5 — Trees in the park | ❌ "Ни одного меша-дерева в `Content/`"; 5 CC BY birches on Sketchfab, anonymous download HTTP 401 | README.md:875 | LO decision on one free account; fallback `SM_GapBirchClump` exists but is simple (CONFLICT C3) |
| O6 — Hood drapes | ❌ hood is a closed shell: 12 744 faces / 6 372 verts / **0 boundary edges**; not sharing verts with cloak | README.md:876 | cut the seam; geometry rework, not settings (CONFLICT C4) |
| O7 — 44 voice lines shippable | 🟡 for friends "да, с атрибуцией"; for sale no; blocker text still cites CPML | README.md:877 | internal contradiction C12; confirm current package terms before quoting |
| O8 — `antag.png` provenance | ❌ release blocker; photo of an identifiable private person, no attribution | README.md:878, 1810-1839 | LO must name origin and basis; face not shippable in any form until then |
| O10 — Controls fully verified | 🚧 "ПРОВЕРЕНО 8 из 11"; Esc behavior in PIE untested; row says 8 actions/11 BindAction | README.md:880 | PIE synthetic-key delivery (README.md:1263-1265); recount actions (C11) |
| O12 — PhysicsAsset | ❌ 2 bodies (`pelvis`, `spine_03`) on 24 bones; `CharacterMesh` QueryOnly; Pawn ignores Pawn | README.md:883 | rebuild asset; add `GN_Endoskeleton` collision profile in `Config/` |
| O13 — Menu / settings page | 🚧 built + rendered; README says calibration unreachable, `SetCalibrationWidgetClass` zero callers; toggle tally 14 WORKS / 1 IGNORED / 4 NOT IMPLEMENTED needs recount | README.md:884 | per README: one menu row or one call; live check of `r.Lumen.HardwareRayTracing.LightingMode` write (C6) |
| O15 — Two GPU crashes diagnosed | ⏳ "Всё ещё нет": both `GPUCrash`, `D3DDeviceRemovedReason -2005270522` = `DEVICE_HUNG`; Aftermath without DRED; breadcrumbs present, allocation history absent | README.md:886, 1060 | decode command is "two commands, two minutes" (CONFLICT C8) |
| O16 — Cutscenes / chases | 🚧 3 level-sequences exist, `binding_count 0` all three; camera binding fails on Guid→struct; "Погони по-прежнему не существуют" | README.md:887, 563-583 | fix `FMovieSceneObjectBindingID`; then author 2 chases (CONFLICT C7) |
| O17 — HDR nits calibrated | 🚧 screen built/rendered, never calibrated; README orders blockers: (1) no entry point, (2) displays, (3) `r.AllowHDR` ReadOnly=0 | README.md:888, 1386-1394 | menu entry; panel HDR check; HDR branch has zero runtime coverage |
| AAA detail | 1 of 27 plan items; 0 of 4 acceptance gates ever ran; `GN_Face` has no Normal input (`MSM_DefaultLit`); `GN_Cloth` is `BLEND_Opaque` | README.md:894-910 | two gates structurally unreachable by material/blend mode; do not read checklist as progress |
| Chaos Cloth (subsection) | "НЕ НАЧАТ"; `UChaosClothAsset` "не существует НИГДЕ"; `GN_Cloth.uasset` is a `UMaterial`; staged source has 7 blockers | README.md:912-924 | per README: start from geometry; `ChaosClothAssetDataflowNodes` absent (CONFLICT C4) |
| Level materials 39/39 slots | `UNVERIFIED`; only `--real` run ends `FAIL stage 5 had 3 failures`, `31/34 meshes repointed`; newest report is `mode=DRY` with `no slot verdict` | README.md:1854-1871, 871 | import `SM_Tower_Ground`, `SM_Tower_ShaftShell`, `SM_Home_Ground`; rerun `--real`; grep `WorldGridMaterial` in saved packages |
| RU/EN language switch | `UNVERIFIED`; subtitles/durations match, no PIE switch run in any log | README.md:882, 1583-1586 | PIE run toggling language |
| Voice trigger coverage | only 4 of 22 voice lines have hard triggers (`GNThreat.cpp:371,376,382,387`) | README.md:1573-1578 | wire remaining 18; lines play only via cutscene/beat paths |
| Footstep matrix | 18 of 75: 3 surfaces × 6 variants, no state axis; WetAsphalt, WoodPlank, StandingWater absent | README.md:1652-1655 | 5 surfaces × 5 states × >=3 variants |
| Sangam + rain FLAC | 4 Sangam tracks `REPLACE` (commercial album); 3 rain FLAC provenance unconfirmed, `REPLACE` | README.md:1613-1620, 1634-1636, 1752 | replace/resource; non-commercial does not make Sangam redistributable |
| Fab / Megascans licenses | Quixel Fab Standard License, Epic account required; 17 third-party sellers `LICENSE UNVERIFIED` | README.md:1754-1755, 1843-1850 | read licenses or switch to ambientCG CC0 |
| NIS | plugin installed and loads (`NISShaders`/`NISBlueprint`/`NISCore`), zero `r.NIS*` cvar, no settings row | README.md:1336, 2210 | one `UPNISLibrary` call; exact entry point `UNVERIFIED` |
| Frame Gen / MFG | FG fails `eErrorNoSupportedAdapterFound`; MFG structurally untestable on RTX 3070 because DLSS-G never loads | README.md:1337-1338 | hardware-limited, not a config task |
| FPS targets | "Не измерены. Ни одного бенчмарка в проекте нет." | README.md:1361-1364 | benchmark each tier; all current numbers are `[TARGET — UNMEASURED]` |
| 16 new Ensure bundles | 29.09, `Ensure condition failed: false || !HasAnyFlags(RF_ClassDefaultObject)`, asset-save class; not covered by `IsAlreadyBound` guard | README.md:1060, 2212-2214 | triage each `ErrorMessage` |
| Shipping exe playability | exe exists; Cook not checked; `GameUserSettingsClassName` points at a module class | README.md:1090-1093 | launch the binary / verify cook |
| Low target GTX 1080 | cannot run this build: Pascal SM 5.1 vs SM6-only cook; no config can fix it | README.md:1283-1302 | LO decision: SM5 cook or change target GPU |
| VSM / RT shadows / MegaLights | off by default (C++ default 0, ini lines removed 26.09); MegaLights excludes directional lights, i.e. the rainy sky | README.md:2066-2071, 2077-2091 | enable via settings class; core scenario unsupported |
| `sg.*@3` vs Reference `@2` | dev box loads High/Ultra `sg.*@3`, not device-profile `@2` | README.md:885, 1315-1318 | frame-time measurements cannot be attributed to Reference tier |
| Park world origin | world origin is the UE template (rocket, spheres, checkerboard floor), not the park | README.md:2102-2114 | fresh roster/screenshot after save; real geography not recorded on disk |
| HDR panel capability | WMI returned `NO DESCRIPTOR` on both displays; Acer KG271 no HDR, LG not excluded | README.md:1394 | check Windows HDR settings / EDID with rights |
| Tests (current state) | row says 68/0 (30.09); same file says 161/156/5 (01.10) | README.md:333 vs 241 | rerun via `_staging\run_suite.ps1` on current HEAD (C2) |

## CONFLICTS / UNVERIFIED

- **C1 — Engine version.** README.md:312 `UE 5.8.3, ++UE5+Release-5.8`; `.uproject` `EngineAssociation` reads **5.9** (measured this lane); HEAD `ce1fa9e` "UE 5.9 migration". AGENTS.md:74/84 also says 5.8.3 — both docs stale. Not resolved.
- **C2 — Test count, four values.** README.md:333 `68 Result={Success} / 0 Result={Fail}` (30.09); README.md:241 `161 найдено / 156 Success / 5 Fail` (01.10); AGENTS.md:699 `262 / 261 / 1` (2026-11-08); HEAD commit `b0cb55e` subject `270 found / 268 Success / 2 Fail on a4edfc3`. Different populations/dates; never pair one with another.
- **C3 — Trees.** README.md:875 `Ни одного меша-дерева в Content/` and Sketchfab-401 blocker; AGENTS.md:695 `153 vegetation actors, 67 of them trees ... There is no birch anywhere ... the HTTP 401 blocker never gated anything`. Direct contradiction.
- **C4 — Chaos Cloth.** README.md:876 `Chaos Cloth НЕ НАЧАТ` and README.md:916 `UChaosClothAsset не существует НИГДЕ`; AGENTS.md:686 `CA_GN_Cloak.uasset (1 241 042 B) byte-scans as ChaosClothAsset ×4`, bound and simulating, w98 constraint fix (`1 275 734 B`). README's "not started" is superseded at HEAD.
- **C5 — `GN_Grandpa_v43` usage.** README.md:407-412 `v43 НЕ ИСПОЛЬЗУЕТСЯ`, `BP_Threat` references `GN_Grandpa`; AGENTS.md:649 `the claim that v43 is UNUSED is REFUTED from C++` — `GNThreat.cpp:1131` hard-codes v43, `:1150` `SetSkeletalMesh(V43)`. No branch/fallback.
- **C6 — Calibration reachability, three-way.** README.md:884/888 `ноль вызывающих ... ни одна строка меню`; AGENTS.md:693 `The calibration screen IS reachable ... REFUTED` (`GrandpaNightGameMode.cpp:736`, `GNMenuWidget.cpp:2639`, `GNMenuSystem.cpp:929-932`); AGENTS.md:704 `SetCalibrationWidgetClass has ZERO callers repo-wide`. AGENTS contradicts itself; README matches one half.
- **C7 — Cutscenes / chases.** README.md:887 `binding_count 0` and `Погони по-прежнему не существуют`; AGENTS.md:694 `THE THREE SEQUENCERS NOW HAVE A CALLER (8bd1597)`, `mirrored_events=6` in PIE, and w92/w93 packaged-build chases with full arc. Camera cuts still missing as content.
- **C8 — GPU crash decode.** README.md:886 `Всё ещё нет` and README.md:1060 `ни один ещё не декодирован`; AGENTS.md:701 `DECODED ... Device state = Error_DMA_PageFault ... GPU virtual address = 0 ... GA104-A`. README predates the decode.
- **C9 — Level sizes / git state.** README.md:244/871 `L_HomeDawn ... 147 622 Б` and `грязный в git`; AGENTS.md:679 `L_HomeDawn 200 583 B`, `committed clean` after `0ada07f`; Park `669 675 B` at `bd0f3e7` vs README `666 675 B`. Sizes are moving targets; README values are 2026-10-05.
- **C10 — Shipping binary.** README.md:317/332/879 `180 350 976 Б, 30.09 02:09:47`; AGENTS.md:642 `180 968 960 B (rebuilt 2026-11-22 18:54:26 by the w299 cook ...)`. README size superseded.
- **C11 — Controls counts.** README.md:880 `8 actions ... 11 BindAction` vs README.md:1199 `Девять actions, тринадцать BindAction` (same file); AGENTS.md:99/643 `9 input actions`, `13 BindAction`. File lengths cited as 1 687 / 1 760 lines in different passages.
- **C12 — Voice license, internal to README.** README.md:877 blocker `Голос — CPML, non-commercial`; README.md:1621 `СНЯТ 2026-09-29: активный пакет — VoxCPM2, Apache-2.0`; README.md:1720 `VoxCPM2, Apache-2.0`. Row 7 was not updated with §6.7.
- **C13 — Home navmesh, internal to README.** README.md:334 `Home ПЕЧЁТ — 418/441`; README.md:789 `Tower и Home не пекут навмеш вообще`; README.md:871 says the "Home doesn't bake" claim is retracted. Historical block left in place.
- **C14 — Audio provenance totals.** README.md:1658 `0 YES, 48 NO, 3 REPLACE`; AGENTS.md:834 `44 YES / 4 NO / 3 REPLACE`; README.md:1662 itself says the registry is a 25.09 snapshot and outdated after VoxCPM2 + ACE-Step.
- **C15 — Document horizon.** README's newest receipt is 2026-10-05; AGENTS.md §4 carries receipts to 2026-11-22 and w99; `a4edfc3`/`ce1fa9e` are the UE 5.9 migration. Every README `file:line`, UE-5.8 engine-source citation and "current" count is UNVERIFIED at HEAD.
- **C16 — PIE start point (supersession, not contradiction).** README.md:331 presents `PlayerStart_1` at (−2500,4400,124) as the fix; AGENTS.md:698 says W18 cleared `PlayerStart_0`, and a fresh relaunch proves `PlayerStart_0` is operative (`pawn_fits=1`), `PlayerStart_1` only the fallback. README predates W18.
- **C17 — Explicit UNVERIFIED register (README's own markers):** park not-greybox (872), park sky (873), factory interior (874), Tower navmesh both directions (245/334/871), 39/39 level-material slots (871/1854), RU/EN switch (882), HDR panel EDID (1394), live write of `r.Lumen.HardwareRayTracing.LightingMode` (884), NIS entry point (1336), DeepDVC content (1340), frame-time attribution (885), `antag.png` provenance (878), rain FLAC licenses (1752), Fab/Megascans licenses (1754-1755), Shipping exe playability (1090-1093).

## Notes for the synthesizer

- Treat README §1.3 as the **outcome register of record for the 2026-10-05 state**, not for HEAD. Prefer AGENTS.md §4 + the `b0cb55e` commit receipt for anything after 2026-10-05, and keep the conflict visible rather than silently choosing a winner.
- Row labels are unreliable in isolation: several ✅/⛔ rows are immediately corrected by an inline blockquote (e.g. O5, O6, O9 LTO, O10, O13). Quote the correction, never the row marker alone.
- README's own definition of completion is strict: "любой отложенный или непроверенный пункт НЕ считается завершённым" (README.md:890-892). Apply it — items marked `UNVERIFIED` belong in OPEN even when a file exists.
- Highest-value OPEN items that are genuinely unblocked (README's own ranking): decode `.nv-gpudmp` (README.md:2216-2218), fresh park actor roster / look at the two PNGs (README.md:2134-2135), fix cutscene camera binding (README.md:2203-2208), rerun level-material `--real` (README.md:1916-1917).
- The `BUILD_REPORT.md` is self-declared stale by 4 days relative to README (README.md:2242); do not use it as a tie-breaker for any §1.3 row without re-reading `Research/buildreport_gap_2026-09-29.md`.
