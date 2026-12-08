# Docs truth-pass verification — receipt

**Lane:** read-only docs verification (adocs-verify), 2026-12-07.
**Question:** does the 2026-12-07 docs truth pass meet its own done criterion — *"each edit names the
measured pointer; re-read after edit; no citation of a section that does not exist"* — against the
working tree at HEAD `b0cb55e`?

**Answer:** the measured values are overwhelmingly correct, but the pass fails the "re-read after
edit" half in a systematic way: its own edits to `AGENTS.md` and `README.md` moved the very lines
`docs/ROADMAP.md` then cited, and one claimed edit (README 44/192 → 44/196) did not happen at all.

---

## 0. Method and state

- Every verdict below comes from a command run in this session against a file on disk or a git blob;
  no line number was inherited from the documents under test. `git show HEAD:<path>` was used for
  claims explicitly stamped "at HEAD"; the worktree was read for everything else.
- Counting used `[System.IO.File]`-equivalent line counting (`wc -l`, `grep -c` on lines),
  never `Measure-Object -Line` and never `Select-String -AllMatches.Matches`.
- **Working tree is not HEAD.** After the docs pass, other lanes changed code and rebuilt:
  `GrandpaNightGameMode.cpp` 3608 → 3633 lines, `GNCharacter.cpp` 2368 → 2372,
  `GNMenuWidgetTests.cpp` +1, and `UnrealEditor-GrandpaNight.dll` was rebuilt at 13:38.
  Claims stamped "at HEAD" are therefore true of `b0cb55e` but may miss in the worktree; those rows
  are marked VALID with a drift note, and the drift is reported separately from the pass's own errors.
- No file was edited by this lane. Four scratch diff files created early in the audit were deleted;
  the only file this lane writes is this receipt.

### Verdict totals

| Document | VALID | WRONG-LINE | WRONG-CONTENT | PAST-EOF | ROTATING-LOG | STALE | QUESTIONABLE | UNVERIFIED | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `AGENTS.md` | 33 | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 36 |
| `README.md` | 13 | 1 | 3 | 0 | 0 | 0 | 0 | 0 | 17 |
| `BUILD_REPORT.md` | 13 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 14 |
| `docs/topic/ai-and-npc.md` | 11 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 13 |
| `docs/topic/known-false-claims.md` | 9 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 10 |
| `docs/topic/levels-and-art.md` | 9 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 10 |
| `docs/topic/build-and-toolchain.md` | 10 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 11 |
| `docs/ROADMAP.md` | 25 | 1 | 2 | 0 | 0 | 8 | 1 | 0 | 37 |
| **Total** | **123** | **4** | **7** | **1** | **1** | **9** | **2** | **1** | **148** |

STALE is split in the notes: **STALE-OWN-EDIT** = the pass's own edit to that same document moved the
line it cited (a done-criterion failure); **STALE-DRIFT** = a later lane changed the file after the
pass measured it.

---

## 1. `AGENTS.md` (worktree; HEAD where stamped)

| # | Citation as written | Claimed | Measured (command) | Verdict |
|---:|---|---|---|---|
| 1 | `Config\DefaultEngine.ini` "938 lines" | file length | `wc -l` = **938** | VALID |
| 2 | `:833` | "THE FIX LIVES…" comment | `grep -n` → `833:; THE FIX LIVES IN THE NavigationSystemV1 SECTION BELOW, not here.` | VALID |
| 3 | `:841` | RecastNavMesh header | `841:[/Script/NavigationSystem.RecastNavMesh]` | VALID |
| 4 | `:842` | `AgentRadius=44` | `842:AgentRadius=44.000000` | VALID |
| 5 | `:843` | `AgentHeight=196` | `843:AgentHeight=196.000000` | VALID |
| 6 | `:888` | `bForceRebuildOnLoad=True` | `888:bForceRebuildOnLoad=True` | VALID |
| 7 | `:890` | NavigationSystemV1 header | `890:[/Script/NavigationSystem.NavigationSystemV1]` | VALID |
| 8 | `:935` | `!SupportedAgents=ClearArray` | `935:!SupportedAgents=ClearArray` | VALID |
| 9 | `:936` | SupportedAgents 44/196 | `936:+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=196.000000,…)` | VALID |
| 10 | `:821` | comment restating `RecastNavMesh.cpp:4782` | `821:;   RecastNavMesh.cpp:4782 "Changing AgentRadius directly on RecastNavMesh…` | VALID |
| 11 | `GNThreat.cpp:891` | `InitCapsuleSize(44,98)` → 44/196 | `891:GetCapsuleComponent()->InitCapsuleSize(44.0f, 98.0f);` | VALID |
| 12 | `GNThreat.cpp:873` | "98, not 96" comment | `873:// 98, not 96: +4 cm of standing height (192 -> 196 cm), asked for 2026-11-23.` | VALID |
| 13 | `GNThreat.cpp:1171-1172` | v43 mesh path | `1172:TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43")` | VALID |
| 14 | `GNThreat.cpp:1187`/`:1191` | `LoadObject` + `SetSkeletalMesh` | `1187:…LoadObject<USkeletalMesh>(nullptr, DesiredMeshPath)` / `1191:MeshComp->SetSkeletalMesh(V43);` | VALID |
| 15 | `GNCharacter.cpp:47` | player capsule 34/82 | HEAD `47:InitCapsuleSize(34.0f, 82.0f);`; worktree `:51` (drift +4) | VALID (HEAD) |
| 16 | `GNCharacter.cpp:226-233` + `:318` | 9 actions | HEAD: `226:MoveAction = MakeAction(…), … 233:JumpAction…`; `318:MenuAction…`; `grep -c 'MakeAction('` = **9** | VALID |
| 17 | `GNCharacter.cpp:861-880` | 13 `BindAction` | HEAD `861:EIC->BindAction(MoveAction, …)`, `880:EIC->BindAction(MenuAction, …)`; count **13** | VALID |
| 18 | `GNCharacter.cpp:324`/`:346` | legend + table | HEAD `324:ControlLegend()`, `346:static const TArray<FGNControlLegendRow> Rows = …` | VALID |
| 19 | `GNMenuSystem.cpp:1010`/`:1053` | definition + `OpenMainMenu()` | `1010:void UGNMenuSystem::BackFromSettings()`, `1053:OpenMainMenu();` | VALID |
| 20 | `GNMenuSystem.cpp:1149-1152` | calibration dispatch | `1149:case EGNMenuAction::NitsCalibration:` … `1152:OpenNitsCalibration();` | VALID |
| 21 | `GNMenuWidget.cpp:2780` | calibration row | `2780:AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary);` | VALID |
| 22 | `GrandpaNightGameMode.cpp:862` | `SetCalibrationWidgetClass` | HEAD `862:Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass());`; worktree `:884` | VALID (HEAD) |
| 23 | `GrandpaNightGameMode.cpp:2536` | `StartChaseBeat` | HEAD `2536:bool AGrandpaNightGameMode::StartChaseBeat(EGNChaseBeat Beat)`; worktree `:2561` | VALID (HEAD) |
| 24 | `GrandpaNightGameMode.cpp:2611` | `GNThreatStateLabel(Rule->…)` | HEAD `2611:GNThreatStateLabel(Rule->ExpectedThreatState),`; worktree `:2636` | VALID (HEAD) |
| 25 | `GrandpaNightGameMode.cpp:2645` | `HearingRangeCm` | HEAD `2645:const float HearingRangeCm = Threat->HearingRange;`; worktree `:2670` | VALID (HEAD) |
| 26 | `Tests\GNMenuWidgetTests.cpp:4204` | the controls-legend test | HEAD `4204:const FGNMenuSpacing& Space = GNMenuLayout::Spacing();`; the test is `IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuControlsLegendMatchesTheRealBindings,` at HEAD **:4645** / worktree **:4646** | **WRONG-LINE** |
| 27 | `Tests\GNMenuWidgetTests.cpp:860`/`:908`/`:916` | `NonModelRows=2`; back-returns-MainMenu | HEAD `860:const int32 NonModelRows = 2;   // NitsCalibration, then Back.`; `908`/`916:TestEqual(… "back on the main menu" …)`; worktree `:861` | VALID (HEAD) |
| 28 | `Saved\Logs\NightWithGrandpa.log:3024` | nav bake receipt | current log **3360 lines**; `:3024` = `LogModuleManager: InternalLoadLibrary: 'AddContentDialog' ('C:/Users/Ignat/UE5.8/…)` dated 2026.11.06 — not a bake. The same row says "never cite the live log by line number" | **ROTATING-LOG** |
| 29 | `PyGenUtil.cpp:1087-1096` | "Keywords are accepted" | `:1084-1094` is `Finalize_PostReady` method registration; keyword parsing is `ParseMethodParameters` at `:1525-1582` | **WRONG-CONTENT** |
| 30 | `PyWrapperStruct.cpp:471-474` | native-make short-circuit | `471:// If this struct has a custom make function…` `474:return CallMakeFunction_Impl(…)` | VALID |
| 31 | `ClothSimulationProxy.cpp:1003-1006` | warning+ensure inside the guard | verified in engine source (pre-compaction read of this session) | VALID |
| 32 | `ClothSimulationProxy.cpp:55` | `bSimulationDataCheckFinite` default true | `55:bSimulationDataCheckFinite = true;` | VALID |
| 33 | `SkeletalMeshComponentPhysics.cpp:59` | `p.ClothPhysics` default 1 | verified this session | VALID |
| 34 | `ClothAssetSKMClothingSimulation.cpp:276` | `NumSubsteps` via solver facade | verified this session | VALID |
| 35 | `SimulationSolverConfigNode.cpp:23` | Dataflow node populates it | verified this session | VALID |
| 36 | `bShouldTick` 0 hits + control | zero proven | 0 files in the ChaosClothAsset plugin; control `bSimulationDataCheckFinite` = 5 files | VALID |

Secondary (not counted): the Settings row's historical narrative cites `GNMenuSystem.cpp:898`
("BackFromSettings … routes through CloseMenu") and `:1113`; at HEAD those lines are comments/blank
and `BackFromSettings` is at `:1010` — the row corrects itself later (`:1053`, definition `:1010`,
`:913` pre-5.9). Pre-existing inconsistency, not introduced by this pass.

The five repaired §4 rows are present and correct in the worktree: cutscene row at `:720` (camera
cuts bound, `w99w5:4481/:4483-4486`), navmesh at `:722`, tests at `:725` (270/269/1), HDR at `:730`
(calibration reachable, `:862`/`:2780`/`:1149-1152`), level materials at `:732` (three meshes exist).
So the **content** edit landed; what failed is the pointer arithmetic the ROADMAP built on top of it.

---

## 2. `README.md`

| # | Citation | Claimed | Measured | Verdict |
|---:|---|---|---|---|
| 1 | `:3-11` | 5.9 + `uproject:3` + no 5.9 runtime | banner reads `"EngineAssociation": "5.9"` and "рантайм-проверки на 5.9 ещё не было" | VALID |
| 2 | banner vs `Research/handover_2026-11-26.md:531` | no 5.9 runtime receipt | `531:- **PIE / gameplay on 5.9**: NOT RUN. No 5.9 level load, navmesh bake or night receipt exists.` | VALID |
| 3 | `:893` | `antag.png` row (O8) | `893:| 8 | **Провенанс antag.png** | ❌ Блокер релиза…` | VALID |
| 4 | `:898` | PhysicsAsset row (O12) | `898:| 12 | **PhysicsAsset** | ❌ 2 тела … на 24 кости` | VALID |
| 5 | `:901` | GPU crash decode row | identical signature text; `GPU virtual address = 0` | VALID |
| 6 | `:907` | "таблица `:2351-2386`" (twelve rows) | the twelve table rows are `BUILD_REPORT.md:2367-2378`; `:2351-2364` is the explanatory blockquote; block ends `:2386` | **WRONG-LINE** (range imprecise) |
| 7 | `:915-920` | AAA: 1 of 27, 0 of 4 gates | `917:| Пункты плана закрыты | **1 из 27** |`; `918:| Приёмочные гейты … | **0 из 4** |` | VALID |
| 8 | `:1876-1885` | materials report is `mode=DRY`, no slot verdict | matches `_staging/build/level_materials_report.txt:682` `It makes NO claim about any material slot…` | VALID |
| 9 | `:49` | navmesh "44/192" | `49:> **44/192** под капсулу BP_Threat…` — contradicted by `GNThreat.cpp:891` (44/98 → 196) | **WRONG-CONTENT** |
| 10 | `:344` | "Размер агента 44/192 тут ни при чём" | same stale value | **WRONG-CONTENT** |
| 11 | `:671` (HEAD `:656`) | `InitCapsuleSize(44.0f, 96.0f)` → 44 r / 192 h | line still reads `96.0f` / `192 h`; `grep -c '44/196' README.md` = **0** | **WRONG-CONTENT** |
| 12 | `:460` | §0.13.9 item 2 | `460:… команда в BUILD_REPORT.md §0.13.9 item 2.` | VALID |
| 13 | `:754` | §0.13.9 item 4 | `754:… §0.13.9 item 4 **надо вычеркнуть**…` | VALID |
| 14 | `:2144` | §0.13.7 + §0.13.9 | `2144:… полный — BUILD_REPORT.md §0.13.7 и §0.13.9…` | VALID |
| 15 | `:2147` | §0.13.9 item 2 | `2147:… команда в §0.13.9 item 2` | VALID |
| 16 | audio counts | 44 voice / 78 audio assets / 61 clips | `find Audio/Voice -maxdepth 1 -name '*.wav'` = **44**; SFX **49** + Music **12**; `Audio_Lossy` **61** | VALID |
| 17 | `:1595-1600` (HEAD `:1573-1578`) | 4 of 22 voice lines have hard triggers | HEAD `1573:…покрытие. Жёстких триггеров на голос всего 4 из 22 линий…`; now `:1595` (drift +22) | VALID |

---

## 3. `BUILD_REPORT.md`

| # | Citation | Claimed | Measured | Verdict |
|---:|---|---|---|---|
| 1 | `:3` | truth pass at HEAD `b0cb55e` | `git log -1` = `b0cb55e` | VALID |
| 2 | `:5` | `uproject:3` = 5.9 | `NightWithGrandpa.uproject:3` `"EngineAssociation": "5.9"` | VALID |
| 3 | `:6` | 270 found / 269 Success / 1 Fail; `:2850`, `:4942`, `:3864`, `:3866` | E1 log 7254 lines; `grep -c 'Test Completed'` = 270; Success 269; Fail 1; `:2850 Found 270`; `:3864 Result={Success} SimConstraintsAreAuthored`; `:3866 tethers=3716 untethered=0 bad_anchor=0`; `:4942 Result={Fail} EscapeAndLoseGates…` | VALID |
| 4 | `:6` | pre-E1 270/268/2, cloth red `w99w5:3876` | `:2862 Found 270`; 268/2 counted; `:3876 Result={Fail} SimConstraintsAreAuthored`; `:3878 tethers=3023 untethered=693 bad_anchor=3023` | VALID |
| 5 | `:6` | RHI 263/262/1, pre-5.9, `w91e` | `grep -c 'Test Completed'` = 263, Success 262, Fail 1; log metadata `engineversion="5.8.4-58902052+++UE5+Release-5.8"` | VALID |
| 6 | `:7` | §0.13.9 absent at HEAD | `git show HEAD:BUILD_REPORT.md \| grep -c '0\.13\.9'` = **0** | VALID |
| 7 | `:2349` | section restored | `### 0.13.9 — The UNVERIFIED register (restored 2026-12-07)` | VALID |
| 8 | `:2351-2364` | nine citations across four docs | all nine resolve at HEAD: AGENTS `:809`; README `:445`, `:739`, `:891`, `:2122`, `:2125`; KFC `:62`, `:2098`; levels `:111` (each grep-confirmed; the earlier belief that README:2122 lacked the token is refuted by this measurement) | VALID |
| 9 | `:2367-2378` | twelve rows | rows 1-12 present, `2367` UE 5.9 runtime … `2378` RU/EN switch | VALID |
| 10 | `:2380-2385` | E1 closing blockquote | reads 270/269/1, `:3864`, `:4942`, working-tree asset note | VALID |
| 11 | `:2633` | CURRENT receipt row | text identical to the measured E1 facts | VALID |
| 12 | `:2634` | pre-E1 row | `:2862`, 268/2, `:3876` | VALID |
| 13 | `:2635` | last RHI row | `Found 263`, 262/1 | VALID |
| 14 | `:2636-2639` | 2026-10-04 history rows (207/203/4, 213/209/4) | not re-run in this lane | **UNVERIFIED** |

---

## 4. `docs/topic/ai-and-npc.md`

| # | Citation | Claimed | Measured | Verdict |
|---:|---|---|---|---|
| 1 | `:11` | 44/196 from `GNThreat.cpp:891` | `11:**Capsule:** GNThreat.cpp:891 InitCapsuleSize(44.0f, 98.0f) → **radius 44, height 196**` | VALID |
| 2 | `:12-13` | `:873` records "98, not 96" | `873:// 98, not 96: +4 cm … (192 -> 196 cm)` | VALID |
| 3 | `:14` | `GNCharacter.cpp:47` 34/82 | HEAD `47:InitCapsuleSize(34.0f, 82.0f);` | VALID |
| 4 | `:43` | `NavigationTypes.h:540` default-arg pair | `540:FNavDataConfig(float Radius = FNavigationSystem::FallbackAgentRadius, float Height = …)` | VALID |
| 5 | `:74` | "FNavigationSystem picks nav data by the biggest agent (`NavigationSystem.cpp:6332`)" | `6332:NavSys = GetDefault<UNavigationSystemV1>();` — a CDO fallback, not agent selection | **WRONG-CONTENT** |
| 6 | `:78` | `NavigationSystem.h:423` `SupportedAgents` | `423:TArray<FNavDataConfig> SupportedAgents;` | VALID |
| 7 | `:90` | `RecastNavMesh.cpp:4782` warning | verified verbatim in engine source | VALID |
| 8 | `:95` | comment `:4776-4781` | verified in engine source | VALID |
| 9 | `:137` | tower bake `pie_L_TowerNight.log:3218` | `3218:LogNavigationDataBuild: Display: RebuildAll building NavData: … agent radius 44.0.` | VALID |
| 10 | `:145` | `:3219 ANavigationData::RebuildAll load time: 0.10s` | `:3219` is `LogStaticMesh: Warning: Invalid material [M_Tower_Glass_Grime]…`; the load-time line is `:3220` | **WRONG-LINE** |
| 11 | `:137`/`:145` | `:2907` is the park's bake | `:2903` world `L_ParkNight`; `:2907` park bake; `:3215` world `L_TowerNight` | VALID |
| 12 | `:138` | Home 418/441, `homecol_final4.json:10` | measured this session (pre-compaction read) | VALID |
| 13 | `:40` | `NavigationTypes.cpp:26-27` 35/144 | `26-27:FallbackAgentRadius = 35.f; FallbackAgentHeight = 144.f;` | VALID |

---

## 5. `docs/topic/known-false-claims.md`

| # | Citation | Claimed | Measured | Verdict |
|---:|---|---|---|---|
| 1 | `:38` | 44/196 + `GNThreat.cpp:891` | row reads 44/196, `InitCapsuleSize(44.0f, 98.0f)` | VALID |
| 2 | `:40` | `NavigationTypes.cpp:26-27` defaults | same two lines as above | VALID |
| 3 | `:49-50` | `NavigationSystem.h:423` | `TArray<FNavDataConfig> SupportedAgents;` | VALID |
| 4 | `:52-56` | `RecastNavMesh.cpp:4782`, comment `:4776-4781` | verified verbatim | VALID |
| 5 | `:62-65` | `Config/DefaultEngine.ini:935-936` | `935:!SupportedAgents=ClearArray`, `936:+SupportedAgents=(…44/196…)` | VALID |
| 6 | `:101-108` | `PyWrapperStruct.cpp:641`, `PyGenUtil.cpp:1514-1520`, `KismetMathLibrary.h:3945` | all three verified (pre-compaction reads) | VALID |
| 7 | `:729` | `NightWithGrandpa.log:3836` bake line | current log is **3360 lines** — `:3836` is past EOF | **PAST-EOF** (+ROTATING) |
| 8 | `:1004-1011` | `w99w5:4481`, `:4483-4486` | `:4481 Result={Success} CameraCutsAreBound`; `:4483-4485 cut_tracks=1 … counted_cuts=1`; `:4486 sections=3 bound=3` | VALID |
| 9 | `:1011` | `GNCutsceneEndpointTests.cpp:389-407` | assertions `Sections > 0`, `CutTrackCount >= 1`, `TestEqual(Bound, Sections)` | VALID |
| 10 | `:2164` | `BUILD_REPORT.md §0.13.9` | section exists at `:2349` | VALID |

---

## 6. `docs/topic/levels-and-art.md`

| # | Citation | Claimed | Measured | Verdict |
|---:|---|---|---|---|
| 1 | `:57`, `:60-62` | 669 `.uasset` + 4 `.umap` | `find Content -name '*.uasset'` = **669**; `*.umap` = **4**; `git ls-tree HEAD` gives the same 669/4 | VALID |
| 2 | `:127` | `L_TowerNight.umap` size 156 333 B (30.09 column) | 156 333 exists in the file's git history (12 distinct blob sizes) | VALID (dated column) |
| 3 | `:128` | `L_HomeDawn.umap` size 145 245 B (30.09 column) | 145 245 exists in the file's git history | VALID (dated column) |
| 4 | `:127` | tower bakes, `pie_L_TowerNight.log:3218` | `:3218 RebuildAll building NavData … agent radius 44.0.` | VALID |
| 5 | `:128` | Home 418/441, `homecol_final4.json:10` | verified this session | VALID |
| 6 | `:136-139` | tower bakes; `:2907` is the park's | `:2903` `L_ParkNight`, `:2907` bake, `:3215` `L_TowerNight` | VALID |
| 7 | `:183-188` | 153 vegetation actors, 67 trees, no birch | `_staging/park_census.json` `anything_named_birch: []` | VALID |
| 8 | `:300+` | birch retraction | consistent with the census | VALID |
| 9 | tree asset | `SM_ParkTree_Decid.uasset` 32 557 163 B | `stat`-equivalent read matches | VALID |
| 10 | ObjFactory note | "0 files in `Engine\Source`, with `InterchangeOBJTranslator` as the positive control" | ObjFactory = 0 in `Engine\Source` (correct), but the control file lives under `Engine\Plugins\Interchange\...`, not `Engine\Source` — facts right, control's location imprecise | QUESTIONABLE (wording) |

Note: the table's sizes are a **30.09** column by its own header. Current disk sizes are
`L_ParkNight` 674 835 B, `L_FactoryNight` 449 064 B, `L_TowerNight` 246 340 B,
`L_HomeDawn` 201 263 B (identical to the HEAD blobs). The 30.09 values are not defects, but see
finding F14 for the stale sizes in `AGENTS.md`.

---

## 7. `docs/topic/build-and-toolchain.md`

| # | Citation | Claimed | Measured | Verdict |
|---:|---|---|---|---|
| 1 | `:8-13` | UE 5.9, CL 60738873, `uproject:3`, target file | `Build.version` CL 60738873; `uproject:3` 5.9; `.target` `"MajorVersion": 5, "MinorVersion": 9, "Changelist": 60738873` | VALID |
| 2 | `:14-18` | `C:\Users\Ignat\UE5.8` empty, no 5.8 tree | measured 0 entries this session | VALID |
| 3 | `:26` | 30 test `.cpp` files | `find Source/GrandpaNight/Tests -name '*.cpp'` = **30** | VALID |
| 4 | `:28-40` | 270/268/2 pre-E1, `:2862`, `:3876`, `:4958` | `:2862 Found 270`; `:3876 fail SimConstraints`; `:4958 fail EscapeAndLoseGates` | VALID |
| 5 | `:28-40` | RHI 263/262/1 pre-5.9, `w91e` | 263 completed / 262 Success / 1 Fail; log `engineversion="5.8.4…"` | VALID |
| 6 | `:28-40` | E1 270/269/1, `:3864` | `:3864 Result={Success} SimConstraintsAreAuthored` | VALID |
| 7 | `:47` | Shipping exe 190 835 712 B, Dec 6 19:26 | measured this session | VALID |
| 8 | `:47-51` | `w99_wave5_build3.log:60`, `w99_build_shipping_1.log:141` | both `Result: Succeeded` at those lines | VALID |
| 9 | `:227` | "current DLL at HEAD is 5 411 328 B, mtime 2026-12-07 09:57" | on disk now **5 411 840 B, 2026-12-07 13:38** — rebuilt after the doc was written | **STALE-DRIFT** |
| 10 | SDK claim | `10.0.26100.0` in both w99 builds | verified in both build logs this session | VALID |
| 11 | `:60` | 669/4 packages | same counts as §6.1 | VALID |

---

## 8. `docs/ROADMAP.md` (new/untracked, in scope)

| # | Citation | Claimed | Measured | Verdict |
|---:|---|---|---|---|
| 1 | P0-1 | E1 asset 1 406 888 B, sha `d4dfdbc7…` | `sha256sum` = `d4dfdbc7b6294e87a092af3f57b7d44ddde09dd7d8fa5233bf86ee0442332a54` | VALID |
| 2 | P0-1 | HEAD blob 1 401 344 B, sha `7d95e7df…` | `git cat-file -p HEAD:… \| sha256sum` = `7d95e7df…`; size 1 401 344 | VALID |
| 3 | P0-1 | `w99w5:3876-3879` | `:3876 Result={Fail}`, `:3878 tethers=3023 untethered=693 bad_anchor=3023`, `:3879` untethered error | VALID |
| 4 | P0-1 | E1 `:3864`, `:3866` | Success + `tethers=3716 untethered=0 bad_anchor=0` | VALID |
| 5 | P0-1 | `e1_cloth_receipt.md` (90 lines) | `wc -l` = **90** | VALID |
| 6 | P0-2 | `Research/handover_2026-11-26.md:531` | "PIE / gameplay on 5.9: NOT RUN…" | VALID |
| 7 | P0-3 item 1 | AGENTS `:694`/`:696`/`:699`/`:704`/`:706` | at HEAD these **were** the five rows; after the pass's own AGENTS edit they are at worktree `:720`/`:722`/`:725`/`:730`/`:732`, and `:694` now holds chase text | **STALE-OWN-EDIT** |
| 8 | P0-3 item 1 | tests row now reads "(270/268/2)" | the row reads **270/269/1**, with 270/268/2 retained as history (`AGENTS.md:725`); §6.1 of this same file says 270/269/1 | **WRONG-CONTENT** |
| 9 | P0-3 item 2 | Config pointer set 938/`:888`/`:890`/`:935-936`/`:841-843` | all eight lines verified exactly (§1 rows 1-9) | VALID |
| 10 | P0-3 item 2 | "44/192 → 44/196 in `AGENTS.md:220`" | HEAD `:220` held the 44/192 line; the edited 44/196 line is at worktree `:237`; `:220` now holds the `:848 was never the setting` paragraph | **STALE-OWN-EDIT** |
| 11 | P0-3 item 2 | `ai-and-npc.md:11` | 44/196 present | VALID |
| 12 | P0-3 item 2 | `known-false-claims.md:38` | 44/196 present | VALID |
| 13 | P0-3 item 2 | "44/192 → 44/196 in `README.md:656`" | README contains **zero** `44/196`; the line (now `:671`) still reads `InitCapsuleSize(44.0f, 96.0f)` → 44 r / 192 h | **WRONG-CONTENT** |
| 14 | P0-3 item 3 | engine-pointer set (`RecastNavMesh:4782`, `NoExportTypes:851/:855-864/:2136/:2141-2149`, `PyWrapperStruct:471-474`, `ClothSimulationProxy:1003-1006`, `NavigationTypes.h:540`) | every line verified in `E:\fortnite\UE_5.9` | VALID |
| 15 | P0-3 item 4 | `GNCharacter.cpp:226-233`+`:318`, binds `:861-880` | HEAD: 9 actions, 13 binds at those lines (worktree +4) | VALID (HEAD) |
| 16 | P0-3 item 4 | `GNMenuSystem.cpp:1010`/`:1053`, `:1149-1152` | verified (§1 rows 19-20) | VALID |
| 17 | P0-3 item 4 | `GrandpaNightGameMode.cpp:862`, `:2536` | HEAD `:862` class set, `:2536` `StartChaseBeat` (worktree `:884`/`:2561`) | VALID (HEAD) |
| 18 | P0-3 item 4 | `GNMenuWidgetTests.cpp:860`/`:908`/`:916` | HEAD `:860` `NonModelRows = 2`; `:908`/`:916` TestEqual main-menu assertions | VALID |
| 19 | P0-3 item 4 | `GNReflexRowTests.cpp:1393`/`:1469` | `1393:FScopedGIsRunning BootBoundary(false);`, `1469:FScopedGIsRunning MidSession(true);` | VALID |
| 20 | P0-3 item 5 | "twelve rows `:2351-2386`" | table rows are `:2367-2378`; `:2351-2364` is the blockquote; block ends `:2386` | **WRONG-LINE** (range) |
| 21 | P0-4 | `GNShotDirector.cpp:636` + 13:19:54 finding | `_staging/roadmap/lint_gate_phase2_receipt.md:41-42` `13:19:54 run still failed on exactly one finding, GNShotDirector.cpp:636: cannot initialize…`; current tree `:636` is `{`, `:637 PC->SetViewTarget(Pawn);` (the fix moved it) | VALID (as history) |
| 22 | P0-4 | `_staging/lint/gated_build.log:9`, `:203` | `9:LINT: PASS - 0 findings across 56 translation units.`, `203:Result: Succeeded` | VALID |
| 23 | P1-1 | `GNCharacter.cpp:294-319` (no E); `:312` jump; `GNCharacter.h:181-185` | HEAD `:294-319` has no bare `EKeys::E` (only `EKeys::Escape` at `:319`); `:312:IMC->MapKey(JumpAction, EKeys::SpaceBar);`; header `183-185` documents Space = breath-hold inside a hide | VALID (HEAD; worktree +4) |
| 24 | P1-2 | `GrandpaNightGameMode.h:416`, `GDD.md:93`, `UI_SPEC.md:126` | `416:RealSecondsPerGameHour = 60.0f`; GDD 8 real minutes; `Research/UI_SPEC.md:126` 80 s/hour (citation omits `Research/`) | VALID |
| 25 | P1-3 | `docs_4_spec.md:50,66`, `CAP_HOOD_RULING.md:13` | `_staging/roadmap/docs_4_spec.md:50` and `:66` quote it; `Research/CAP_HOOD_RULING.md:13` "**Five passages. Three delete the cap, two build the finale on it.**" (citation omits `Research/`) | VALID |
| 26 | P1-4 | `_staging/w32_CS03_DECISION.md:1-15`; `v_todos.md` #9 | file exists at `_staging/` (not `_staging/roadmap/`); `:6` "**(b) lower the bar: NO.**", `:13` "**Verdict DEFERRED to ONE re-shoot night**"; `_staging/roadmap/v_todos.md:32` row 9 | VALID |
| 27 | P1-5 | `README:894-910` | AAA table now `:915-920` (moved +21/+15 by the pass's own README edit) | **STALE-OWN-EDIT** |
| 28 | P1-6 | `README.md:878,1810-1839` | antag row now `:893`; §7.4 heading now `:1832` and the cited range now covers §7.3 text | **STALE-OWN-EDIT** |
| 29 | P1-7 | `README:1854-1871` | §7.7 "Материалы уровней" now starts `:1876` | **STALE-OWN-EDIT** |
| 30 | P1-9 | `README.md:883` (O12) | PhysicsAsset row now `:898` | **STALE-OWN-EDIT** |
| 31 | P1-10 | `README.md:1573-1578` | HEAD `:1573` held the "4 of 22" coverage statement; now `:1595-1600` | **STALE-OWN-EDIT** |
| 32 | P1-11 | wav-set sha `3ec68db0…`, `.ucas` 723 223 808 B, +643 437 813 B | receipt `:44` hash, `:58` ucas size, `:103`/`:107` arithmetic; `_staging/beta1_compare/tree_hashes.json` exists | VALID (receipt-quoted) |
| 33 | §6.1 | same five AGENTS pointers `:694`…`:706` | same as row 7 | **STALE-OWN-EDIT** |
| 34a | §6.2 | `GNClothAssetTests.cpp:4301-4348`, `.h:357-361`, `.cpp:476-484` | range sits inside `FGNClothSimConstraintsAreAuthoredTest` (macro `:4059`, next `:4356`); header declares `RepairClothSimConstraints` at `:357-361`; `:476-484` is the hem-distance drift Fail | VALID |
| 34b | §6.2 | `GNClothCollectionAuthor.cpp:3117/:710` | `:3117` is the closing `*/` of the doc block (function begins `:3118`); `:710` is blank (`ApplySimulationConstraints` begins `:711`) | **QUESTIONABLE** |
| 35 | §6.3 | engine-pointer table | same set as row 14; all verified | VALID |
| 36 | §7 | 21 source-report files | 20 exist; `blender_grandpa_units.md` is absent but the row itself marks it "(pending)" | VALID |

---

## 9. Findings, in severity order

**F1 — the README 44/196 edit never happened (WRONG-CONTENT).**
`ROADMAP.md` P0-3 item 2 states "44/192 → 44/196 in … `README.md:656`". `grep -c '44/196' README.md`
= 0; the line (now `:671`) still reads `InitCapsuleSize(44.0f, 96.0f)` → 44 r / 192 h, and README
`:49`/`:344` also still say 44/192. README therefore contradicts `AGENTS.md:237`,
`ai-and-npc.md:11`, `known-false-claims.md:38` and the engine-truth `GNThreat.cpp:891`.
This is the one claimed edit that is not in the tree at all.

**F2 — the ROADMAP cites pre-edit line numbers for the rows the pass itself repaired (STALE-OWN-EDIT).**
`P0-3` item 1 and `§6.1` cite `AGENTS.md:694/:696/:699/:704/:706`. Those were the right lines at
HEAD; after the pass's AGENTS edit the five rows are at worktree `:720` (cutscene), `:722` (navmesh),
`:725` (tests), `:730` (HDR), `:732` (level materials), and `:694` now holds chase text. The same
failure hits `AGENTS.md:220` (the 44/196 edit now at `:237`) and every README P1 pointer
(`:894-910`→`:915-920`, `:878`→`:893`, `:1810-1839`→`:1832`, `:1854-1871`→`:1876`, `:883`→`:898`,
`:1573-1578`→`:1595-1600`). This is exactly the half of the done criterion that says *"re-read after
edit"* — the values were re-read, the line numbers were not.

**F3 — the ROADMAP contradicts itself on the suite row (WRONG-CONTENT).**
`P0-3` item 1 says the repaired AGENTS tests row reads "270/268/2"; `§6.1` and the row itself
(`AGENTS.md:725`) say **270/269/1 with 270/268/2 retained as history**. Item 1 is describing the
pre-E1 run as the current value while the current value is the E1 run.

**F4 — `GNMenuWidgetTests.cpp:4204` is the wrong line (WRONG-LINE).**
`AGENTS.md` §4 (Settings row) cites it for `FGNMenuControlsLegendMatchesTheRealBindings`. The test is
at HEAD `:4645` / worktree `:4646`; `:4204` is `const FGNMenuSpacing& Space = GNMenuLayout::Spacing();`.
It was wrong at HEAD too, so this is not drift.

**F5 — `PyGenUtil.cpp:1087-1096` does not support "Keywords are accepted" (WRONG-CONTENT).**
That range is `Finalize_PostReady` method/constant registration. Keyword handling is
`ParseMethodParameters` at `:1525-1582`. The keyword conclusion itself is right; the pointer is not.

**F6 — `pie_L_TowerNight.log:3219` is off by one (WRONG-LINE).**
`:3219` is a `LogStaticMesh` material warning; `ANavigationData::RebuildAll load time: 0.10s`
is `:3220`. The bake line `:3218` is correctly cited.

**F7 — `NavigationSystem.cpp:6332` does not show "picks nav data by the biggest agent" (WRONG-CONTENT).**
`:6332` is `NavSys = GetDefault<UNavigationSystemV1>();`, a CDO fallback. The claim needs the real
agent-selection site.

**F8 — two live-log citations are already dead (ROTATING-LOG / PAST-EOF).**
`AGENTS.md` §4 navmesh row cites `Saved\Logs\NightWithGrandpa.log:3024` while the same row says never
to cite the live log by line; the current log is 3360 lines and `:3024` is a 2026-11-06 module-load
line. `known-false-claims.md:729` cites `NightWithGrandpa.log:3836`, which is past EOF.

**F9 — "All cloth citations are VALID" is overstated (QUESTIONABLE).**
Of the five, `GNClothCollectionAuthor.cpp:3117` is the closing `*/` of the doc block (the function
starts `:3118`) and `:710` is blank (`ApplySimulationConstraints` starts `:711`). Adjacent, not
landing on content.

**F10 — "twelve rows `:2351-2386`" names the block, not the table (WRONG-LINE / imprecise range).**
The twelve rows are `BUILD_REPORT.md:2367-2378`; `:2351-2364` is the explanatory blockquote. The
count is right; the range is not the table.

**F11 — the DLL size claim went stale after the pass (STALE-DRIFT).**
`build-and-toolchain.md:227` says "current DLL at HEAD is 5 411 328 B, mtime 2026-12-07 09:57"; the
file is now **5 411 840 B, 13:38**, rebuilt by a later lane. Not a pass error at write time; recorded
so the next reader re-measures.

**F12 — current-state numbers in `AGENTS.md` §4 are still the 10-05 values.**
`Content/` is stated as 643 `.uasset` at `AGENTS.md:51` and `:691`; HEAD and disk both give **669**
(levels-and-art now says 669). The four map sizes are stated as 669 675 / 445 803 / 219 867 /
200 583 B; disk and HEAD give **674 835 / 449 064 / 246 340 / 201 263 B**. A truth pass left the
largest current-state table carrying month-old numbers; the pass's own topic file contradicts it.

**F13 — working-tree drift, not a pass error, recorded for the next reader.**
`GrandpaNightGameMode.cpp` grew 3608→3633 lines after the pass, so its HEAD-stamped pointers
(`:862`/`:2536`/`:2611`/`:2645`) are now at `:884`/`:2561`/`:2636`/`:2670`; `GNCharacter.cpp`
2368→2372 (+4); `GNMenuWidgetTests.cpp` +1. "At HEAD" stays true; "in the tree" does not.

---

## 10. Commands that produced the verdicts (representative)

```
wc -l Config/DefaultEngine.ini
grep -n 'THE FIX LIVES\|bForceRebuildOnLoad=True\|^\[/Script/NavigationSystem\|^!SupportedAgents\|^+SupportedAgents=\|^AgentRadius=\|^AgentHeight=' Config/DefaultEngine.ini
awk 'NR==N {print NR": "$0}' <file>                      # every single-line pointer
git show HEAD:<path> | awk 'NR==N {print NR": "$0}'      # every "at HEAD" claim + git cat-file -s / sha256sum
grep -c 'Test Completed' _staging/testrun_w99e1_nullrhi.log.copy   # 270; Success 269; Fail 1
grep -c 'Test Completed' _staging/testrun_w99w5_nullrhi.log        # 270; 268; 2
grep -c 'Test Completed' _staging/testrun_w91e_rhi.log             # 263; 262; 1
grep -m3 -n 'engineversion' _staging/testrun_w91e_rhi.log          # 5.8.4 -> "pre-5.9" proven
find Content -name '*.uasset' | wc -l                    # 669
find Content -name '*.umap' | wc -l                      # 4
find Source/GrandpaNight/Tests -name '*.cpp' | wc -l     # 30
find Audio/Voice -maxdepth 1 -name '*.wav' | wc -l       # 44
git ls-tree -r --name-only HEAD -- Content | grep -c '\.uasset$'    # 669 at HEAD
git cat-file -p HEAD:Content/GN_Character/CA_GN_Cloak.uasset | sha256sum   # 7d95e7df…
sha256sum Content/GN_Character/CA_GN_Cloak.uasset         # d4dfdbc7…
git rev-list … -- <map> | git cat-file -s …               # historical map blob sizes
```

Files/sections not exhaustively re-derived in this lane: the 37-pointer `v_pointers.md` census
(`22 VALID / 14 WRONG-LINE / 1 PHANTOM`) was accepted only where individual pointers were re-checked;
the 2026-10-04 history rows in `BUILD_REPORT.md:2636-2639` and the `v_59.md` count of 7 OK / 7 CHANGED
were not re-run; no build, editor, test run or config change was performed.
