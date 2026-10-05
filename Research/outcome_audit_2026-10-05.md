# Outcome audit — 12 outcomes, every requirement against its own evidence

**Lane W5-8 · READ-ONLY · 2026-10-05 · engine UE 5.8.3 CL 58210709**

Nothing was edited except this file. No editor, no MCP, no build, no UBT was launched; an
`UnrealEditor` (PID 105556, started 03:45:35) was live throughout and was left alone.

---

## 0. Method, and the two places my own instruments lied to me

Every number below came from a command run in this session. Where a citation is
`file:LINE`, the LINE half and the text half were read in the same command.

**Instrument failure #1 — my test counter reported a false zero.** My first pass matched
`Result=Success` and returned `completed=0` on all five logs. That zero was wrong: the engine
emits `Result={Success}` with braces. I proved the instrument on a known positive before
believing any count (`testrun_w4g1_rhi.log:3535`
`Test Completed. Result={Success} Name={ClipInventory} Path={GrandpaNight.Audio.ClipInventory}`,
225 `Test Completed` lines in 7 025). Every count in this report uses the corrected pattern.

**Instrument failure #2 — a live log is held open.** `camcut_L_ParkNight_034530.log` threw
`The process cannot access the file ... because it is being used by another process`. A count
of 0 from that is not a result. I cited the `.copy` sibling and said so.

**Instrument failure #3 — my own off-by-one, caught before it became a finding.** My first
`DefaultEngine.ini` pass printed `$lines[$n]` labelled `$n`, i.e. line `n+1` under line `n`'s
name, and I briefly read "AGENTS.md's `:3` is wrong" off it. Re-read with a hash
(`SHA256=C005CF3E…CEA82E`, 898 lines, mtime 2026-10-03 02:53:00): `:3` **is**
`EditorStartupMap=…/L_ParkNight.L_ParkNight` and `:26` **is** `AudioMaxChannels=32`. AGENTS.md
is right on both. Recording this because it is the exact disease under audit, and because the
next section is largely about other people committing it.

Counting rules used: `[System.IO.File]::ReadAllLines` + line iteration, never
`Measure-Object -Line`; `[regex]::Matches` over an ASCII projection of the bytes, never
`.Matches.Count` on a `Select-String`. Where a byte-scan returns 0, the same scan is shown
returning non-zero on a control string in the same file.

---

## 1. Build / LTO / BUILD_REPORT truth

| Requirement | Status | Evidence |
|---|---|---|
| Editor target builds green | **PROVEN** | `_staging/w4cloth_build2.log` (last lines): `Result: Succeeded`, `Link [x64] UnrealEditor-GrandpaNight.dll`, `Using Visual Studio 2022 14.44.35228 toolchain (…MSVC\14.44.35207)` |
| Shipping target builds green | **UNVERIFIED** | Binary exists: `Binaries\Win64\GrandpaNight-Win64-Shipping.exe`, **180 784 640 B, 04.10.2026 21:10:17**. **No log anywhere matches it.** Newest shipping receipt is `_staging/build_shipping_engfix.log` (`Result: Succeeded`, mtime **16:04:28** — five hours earlier). Searched: all 1 441 `_staging` entries recursive (window 20:55–21:20 → only PIE logs and `msg_*.txt`), `.buildfix/` (7 files, newest 14.10), `E:\GNight\*.log`, and the whole UBT rotation in `C:\Users\Ignat\AppData\Local\UnrealBuildTool\` (current `Log.txt` = 05.10 02:15:32; `Log-backup-2026.10.04-21.05.13.txt` is an **Editor** build, `GrandpaNightEditor Win64 Development`) |
| `/GL` on the compile line, `/LTCG` on the link | **UNVERIFIED** | 257 `_staging` log/txt/out files scanned since 03.10. **One** line contains `LTCG` anywhere: `_staging/msg_wave2.txt:38` — a commit message. No build log in the tree prints the flags. The "1161 objects / 35 LTCG" figure has no log receipt I can reach |
| No `/O2` anywhere | UNVERIFIED (not contradicted) | Same sweep found no `/O2`; absence of evidence, not a receipt |
| BUILD_REPORT.md is current | **UNMET** | Last commit `8c00cdf` **2026-10-02 20:27:13**. Commit `ee3cd5c`'s own message records that 201 receipts landed *after* it. The tree has since moved through at least 12 further commits (`aff22e7` … `0904ed0`) |

## 2. D3D12 SM6 + Agility + sustained RT + Nanite + crash dumps

| Requirement | Status | Evidence |
|---|---|---|
| D3D12 SM6 | **PROVEN** | `Saved/Logs/NightWithGrandpa.log:550` `LogRHI: Using Highest Feature Level of D3D12: SM6`; `:556` `Max supported Feature Level 12_2, shader model 6.7, binding tier 3` |
| DirectX Agility SDK | **PROVEN** | `NightWithGrandpa.log:564` `LogD3D12RHI: DirectX Agility SDK runtime found.` |
| RT available | **PROVEN** | `NightWithGrandpa.log:1235` `D3D12 ray tracing tier 1.1 and bindless resources are supported.`; `:1242` `Bindless is enabled (Configuration=RayTracing). Initializing allocators with 32768 Resource and 2048 Sampler descriptors`; `:725` `Set CVar [[r.RayTracing:1]]`; config `DefaultEngine.ini:232 r.RayTracing=True`, `:21 RayTracingMode=Full` |
| RT **user-selectable for GI** | **PARTIAL** | Row exists and is gated: `testrun_w4g1_rhi.log:6686` lists `Hardware Ray Tracing (composite) \| Global Illumination`; under nullrhi the same list at `testrun_w4g1_nullrhi.log:6085` renders `Hardware Ray Tracing (composite)  (Not available on this hardware)`. Config: `DefaultEngine.ini:196 r.Lumen.TraceMeshSDFs=1`, `:197 r.Lumen.ScreenTracingSource=1` |
| RT **user-selectable for reflections** | **PARTIAL** | Row present (`… \| Reflections`, both logs). Config `:195 r.Lumen.Reflections.HardwareRayTracing.Translucent.Refraction.EnableForProject=True`. No runtime line proves the row *writes* it |
| RT **user-selectable for shadows** | **UNMET as a cvar; PARTIAL as a row** | A `Shadows` row exists (`:6686`), but `DefaultEngine.ini:205-211` records that `r.RayTracing.Shadows` was **removed** because the log answered `GN settings: 'r.RayTracing.Shadows' did not take`. Whatever the row writes is not that cvar |
| Nanite on | **PARTIAL** | Config `:243 r.Nanite.ProjectEnabled=True`, `:363 r.Nanite.Foliage=True`; log `NightWithGrandpa.log:730 Set CVar [[r.Nanite.ProjectEnabled:1]]`. **No renderer-side confirmation line** — `Nanite` yields exactly 1 runtime hit in that log, the `Set CVar`. Worse, `testrun_w4g1_rhi.log:2872/2874/2876` raise MapCheck warnings `M_Park_Bark` / `M_Park_Shrub` / `M_Park_Conifer` `needed to set usage flag Nanite` |
| Sustained RT soak | **UNVERIFIED** | AGENTS.md cites `_staging/soak_pie.ps1 -Arm 1`, 4 nights. I did not re-run it (it needs the editor) and did not find its receipts by name in this session |
| Crash dumps not root-caused | **STALE CLAIM, and the dumps are 3 weeks cold** | Exactly 2 dumps exist: `Saved\Crashes\UECC-Windows-2A8DF38341C4FB0EE078C19918934802_0000\D3D12.0.2026.09.14-02.51.07.nv-gpudmp` (401 028 B) and `…4AA7F7FC…\D3D12.0.2026.09.14-03.14.52.nv-gpudmp` (451 748 B), both **14.09.2026**. AGENTS.md says they are decoded (`Error_DMA_PageFault`, GPU VA 0, driver 616.92). **I did not run the decoder; the diagnosis is UNVERIFIED by me** |

## 3. NVIDIA stack — DLSS SR/RR, Reflex, FG/MFG on Ampere

| Requirement | Status | Evidence |
|---|---|---|
| DLSS SR proven | **PROVEN, and the project's own comment about it is wrong** | `testrun_w4g1_rhi.log:3171` `Creating   NGX DLSS Feature  SrcRect=[0x0->1320x746], DestRect=[0x0->1526x862], ScaleX=0.865007, ScaleY=0.865429, NGXDLSSPreset=Preset L(12), NGXDLSSRRPreset=Preset F(6), NGXPerfQuality=MaxQuality(2), … DenoiseMode=DLSSRR`. `ScaleX=0.865 = 1320/1526` is a real upscale. ⛔ `DefaultEngine.ini:423` claims "at ScreenPercentage 100 the log correctly reports NGXPerfQuality=DLAA(5)" and `:426` concludes "`DLSS-SR=1` in the log as proof that upscaling is engaged" — those contradict each other, and the measured line is `MaxQuality(2)`, not `DLAA` |
| DLSS RR proven | **PROVEN** | Same line, `DenoiseMode=DLSSRR`, `NGXDLSSRRPreset=Preset F(6)`; config `:502 r.NGX.DLSS.DenoiserMode=1` |
| Preset L actually applied | **PROVEN** | `:3171` `NGXDLSSPreset=Preset L(12)`; config `:495 r.NGX.DLSS.Preset=12` |
| Reflex | **PARTIAL — and the newest evidence I have says it was OFF** | `NightWithGrandpa.log:2563` `Warning: GN settings: Reflex mode 1 was requested but 0 is in force. t.Streamline.Reflex.Auto is ECVF_ReadOnly and forces Reflex on while DLSS-G is active.` That log opens `10/04/26 22:27:51`. The newer `testrun_w4g1_rhi.log` (opens `10/05/26 02:17:01`) has **no** such warning and renders `NVIDIA Reflex` un-gated at `:6686` while nullrhi renders `NVIDIA Reflex  (Not available on this hardware)` at `:6085`. Positive evidence is only `LoadedFeatures = kFeatureReflex (3)` (`:1594`) and `lowLatencyAvailable=1` (`NightWithGrandpa.log:2846`) — *loaded* and *supported*, never *in force* |
| FG impossible on Ampere, documented honestly | **PROVEN** | `NightWithGrandpa.log:1438` `Disabling DLSS-G since it is not supported on current hardware`; `:2536` `SLisFeatureSupported(kFeatureDLSS_G) -> (6, Result::eErrorNoSupportedAdapterFound)`; `:1598` `LoadedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)` — DLSS-G absent. Menu row says so: `testrun_w4g1_rhi.log:6686` `DLSS Frame Generation  (Not available on this hardware)` |
| MFG impossible on Ampere | **UNVERIFIED (consistent)** | Only a comment: `DefaultEngine.ini:544` `; Dynamic Multi Frame Generation (DLSS 4.5, RTX 50 only)`; `:547 r.Streamline.DLSSG.DynamicResolutionMode=0`. No runtime line mentions MFG at all |

## 4. Four levels, no greybox

| Requirement | Status | Evidence |
|---|---|---|
| Four levels exist | **PROVEN** | `Content/GrandpaNight/Maps/`: `L_ParkNight.umap` 666 675 B · `L_FactoryNight.umap` 445 803 B · `L_TowerNight.umap` 219 867 B · `L_HomeDawn.umap` 147 520 B |
| Levels are populated | **PROVEN** | Byte-scan census, control strings non-zero in all four (`PlayerStart` 6/7/8/5, `Light` 70/50/47/43, `NavMeshBoundsVolume` 4/4/5/5): distinct `SM_*` names **132** (Factory) / **47** (Park) / **49** (Tower) / **19** (Home); `StaticMeshActor` string hits 394/580/156/40; each carries `BP_Threat_C_0` |
| **No greybox** | **UNVERIFIED** | An aesthetic judgement with no gate behind it. `L_HomeDawn` at 19 distinct meshes / 40 actor hits is the thinnest by 2.5× over the next level and I have no render of it in this session |
| ⛔ AGENTS.md's level sizes | **STALE** | AGENTS.md §4: Home `147 135 B`, Tower `219 482 B`. Measured **147 520** and **219 867**. (It self-warns "every size the previous version of this table carried is stale" — and this version's are too) |
| ⛔ AGENTS.md's `Content/` count | **STALE** | AGENTS.md §4: `306` `.uasset`. Measured **643** `.uasset` / 647 files under `Content` |

## 5. PIE loop — peek / listen / battery, and camera-cut framing

All rows below from `_staging/pie_L_ParkNight_223254.log` (3 529 lines, opens `Log file open,
10/04/26 22:33:01`) unless stated.

| Requirement | Status | Evidence |
|---|---|---|
| Full night runs to a win | **PROVEN** | `:3509` `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000 elapsed_s=360.006 event=OnNightSurvived` |
| Real pawn at the authored start | **PROVEN** | `:3320` `verbdriver resolved pawn=GNCharacter_0`; `:3328` (camcut log) `loc": [-2500.0, 4400.0, 100.3]` — the authored `PlayerStart_1` |
| All 9 movement verbs drive | **PROVEN** | `:3476` `verbdriver FINISHED beats_applied=9 beats_rejected=0 movement_hold_ticks=1900`. Beats at `:3365` jump, `:3380` hold-flashlight, `:3382` crouch, `:3383` walk, `:3388` walk, `:3408` peek, `:3433` sprint, `:3434` walk, `:3473` listen |
| Peek | **PROVEN** | `:3407` `peek start battery=465.01/480.00 drain=1.00/s max=2.5s lean=40cm` → `:3410` `peek end held=2.01s battery=463.00` |
| Listen | **PROVEN** | `:3472` `listen start stamina=6.00/6.00 drain=0.35/s poolBuys=17.1s fov=74` → `:3474` `listen end stamina=4.60/6.00 battery=392.99 (listening is free of the torch)` |
| Battery | **PROVEN** | `:3379` `flashlight on battery=480.00/480.00 (100%) band=full drain=1.00/s recover=2.00/s` → `:3468` `flashlight off battery=375.00/480.00 (78%)` |
| Escalation ladder observed live | **PROVEN** | `:3416` `threat state -> Wander`; `:3437` `threat state -> Charge`; `:3402` `MIXER state=EGNThreatAudioState::Stalk` |
| Threat navigates on-mesh | **PROVEN** | `:3444` `state=Charge result=RequestSuccessful … threat_nav=on-mesh goal_nav=on-mesh cause=ok … agent_vs_mesh=1.7cm walkable=1 floor_normal_z=1.00` |
| Voice + subtitle sync | **PROVEN (RU only)** | `:3428` `voice play id=grandpa_01 … lang=ru file=grandpa_01_ru.wav drift_ms=+0.00 subtitle_s=0.8700 audible=1`; `:3431` `[GNSubtitle] line bound: bound=1 chars=9 text='Тс-с-с...'`. **No `lang=en` line appears anywhere in this log** |
| Hour-mark SFX exists | **UNMET** | Six lines: `:3423`, `:3470`, `:3479`, `:3495`, `:3500`, `:3507` all read `BEAT name=HourMark … sfx=none-no-clock-tick-asset played=0`. The asset does not exist |
| **Camera cut takes the view target** | **PROVEN (contradicts the brief's "0/27")** | `camcut_L_ParkNight_034530.log.copy:5222` `VERDICT {"CAMERA_CUT_TOOK_VIEW_TARGET": true, "samples": 70, "cine_frames": 27, "pawn_frames": 43, … "errors": 1, "map_all_three_agree": true}`; `:5223` `cine_actor_names_in_world": ["CS_01_Gate_Cam_0"], "first_cine_t": 11.07, "last_cine_t": 22.07, "cine_span_s": 11.0` |
| **Camera-cut framing composed** | **UNMET — and I recomputed it myself** | I ran `python _staging/analyse_camcut_framing.py`. `L_ParkNight`: **0 of 27** frames contain him, off-axis **121.5°–127.6°**, distance 50.9–61.3 m. `L_FactoryNight`: **0 of 29**, 72.6°–103.1°, 58.6–68.3 m. `L_HomeDawn`: 15 of 32 in frustum, 14.2°–56.0°, 10.1–13.7 m |
| Both chases are valid receipts | **UNMET — the pawn leaves the world** | `:3455` `chase end beat=CHASE_1_YardSprint outcome=LosesHim elapsed=12.58s … player=(-8282,4400,-14142)` (**141 m below the map**); `:3481` `chase start beat=CHASE_2_TowerClimb … player=(-27251,4400,-427516)` (**4.27 km below**, at the *start*); `:3490` `chase end … player=(-27251,4400,-435547) … contact=436338cm`. Supporting: `:3449/3450/3457` `nav snap refused reason=no-polygon-in-slab desired_z=-3684.5 / -10871.6 / -18922.2`. AGENTS.md's `known-false-claims.md` §12-era receipts are void for the same reason |

### Two defects in the camera-cut receipt itself

1. **`result_L_FactoryNight.json` never finished.** `finished` is **empty** (the other two read
   `True`) and `errors` = **49**, of which 48 are
   `tick: TypeError: unregister_slate_post_tick_callback: Failed to convert argument 'function' to '_DelegateHandle'`
   — the exact bug `cutscene_camcut_receipt_2026-10-05.md` says was **fixed** ("Both fixed").
   The `0/29` Factory framing figure is computed from that unfinished artifact.
2. **`pie_started` is `false` in all three JSONs** while PIE demonstrably ran
   (`camcut_L_ParkNight_034530.log.copy:3324` `map_assert.world_path_name = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight'`).
   It is a field nobody writes. A `false` that reads as a measurement and is not one.

## 6. 44 voice lines RU/EN

| Requirement | Status | Evidence |
|---|---|---|
| 44 RU/EN voice files on disk | **PROVEN** | `Audio\Voice\`: **44** `.wav` = **22 `_ru`** + **22 `_en`**; speakers `grandma_01-04`, `grandpa_01-08`, `ignat_01-10` |
| ⛔ "44 voice lines" | **MISCOUNTED — there are 22 lines** | `Audio\Voice\subtitles.json` parses to an array of **22** objects, each `{file, file_en, speaker, text_ru, text_en, dur_ru, dur_en}`. 44 is the *file* count. Every doc that says "44 voice lines" (AGENTS.md §1, `AUDIO_SOURCES.md`, README) is counting WAVs |
| Lines play at runtime | **PARTIAL** | `pie_L_ParkNight_223254.log:3428` RU only, `:3438` `grandpa_03`, `:3484` `grandpa_01`. **No `lang=en` line exists in any log I read** |
| Folder contains only the 44 WAVs + `subtitles.json` | **UNMET — its own rule is broken** | `DefaultGame.ini:55` `⛔ THIS FOLDER MUST CONTAIN ONLY the 44 WAVs AND subtitles.json`. The folder holds **57** files: 44 wav + 5 json (`subtitles.json`, `_asr_audit.json`, `_durations.json`, `_sweep.json`, `_xtts_log.json`) + 3 `.srt` + 2 `.md` (`PACK_PROVENANCE.md`, `TTS_REPORT.md`) + 3 `.bak-*`. `DefaultGame.ini:63` stages the folder **recursively** (`DirectoriesToAlwaysStageAsNonUFS`), so all 57 ship — including `_xtts_log.json`, in a project whose headline correction is that the voice is VoxCPM2 and not XTTS |
| Voice resolves in a staged build | **UNVERIFIED** | The `"../Audio/Voice"` fix at `DefaultGame.ini:63` is well argued in its own 50-line comment; I have no staged-build log |

## 7. Grandpa endoskeleton — emissive headroom, single-eye E4, v43

| Requirement | Status | Evidence |
|---|---|---|
| ⛔ "Saturated" premise refuted | **PROVEN** | `_staging/build/w4_emissive_baseline.json` (generated 2026-10-04 22:28:11): `crest_luma = 72.29`, `crest_ceiling = 245`, `crest_below_ceiling = True`, `on_eye_core_maxima.max = 72.29` over `n = 34`. `clipped_px_per_sample` distinct values = `0` (all 34), `any_sample_clipped = []` |
| Headroom figure | **PROVEN but MISLABELLED** | 255 − 72.29 = **182.71**. The receipt field is `headroom_in_levels_255: 172.71` — that is 245 − 72.29, i.e. headroom **to the ceiling**, in a field named for full scale. The brief inherits 172.7 |
| Breath visible on the eye | **UNPROVEN — the gate itself withholds it** | Same JSON: `criterion_1.verdict = INVALID`, `why = patch was not spatially flat on 34/34 samples`; `criterion_4.verdict = INVALID`, `value = 1.01576413932323`, `why = no liveness: series max/min = 1.01576 < 1.020`. `liveness.live = False` |
| Single-eye **clipping** (E4) | **MEASURED, on 34 samples** | As above: one eye, 0 clipped on 34/34 |
| Single-eye **breath** (E4) | **UNVERIFIED** | Blocked by the two INVALID criteria above |
| v43 exists | **PROVEN** | `Content/GN_Character/GN_Grandpa_v43.uasset`, **6 403 631 B** (AGENTS.md says 6 410 524 — stale) |
| v43 is what ships | **UNMET** | Byte-scan of `BP_Threat.uasset` (77 735 B): `GN_Grandpa_v43` = **0**, `GN_Grandpa` = **8**. Control: `BP_Threat` also carries `SkeletalMesh` = 2. Same scan of `GN_Grandpa.uasset`: `GN_Grandpa_Skeleton` = 4 (so the scan does find names) |
| ⛔ **The emissive verdict is about a mesh the game does not use** | **NEW FINDING** | `w4_emissive_baseline.json` records `mesh = GN_Grandpa_v43`, `mesh_is_v43 = True`. The shipped `BP_Threat` references `GN_Grandpa`. **"Not saturated" has therefore not been established for the mesh in the game** — it has been established for the mesh on the shelf |

## 8. HDR nits calibration reachability

| Requirement | Status | Evidence |
|---|---|---|
| ⛔ AGENTS.md: "**ZERO callers** repo-wide" | **FALSE — there is one** | `Source/GrandpaNight/GrandpaNightGameMode.cpp:387` `Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass());` |
| ⛔ AGENTS.md: "no menu row maps to `EGNMenuAction::NitsCalibration`" | **FALSE — there is a row** | `GNMenuWidget.cpp:2258` `AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary);`; dispatch `GNMenuWidget.cpp:623`; handler `GNMenuSystem.cpp:860-863` `case EGNMenuAction::NitsCalibration: … OpenNitsCalibration();`; label `GNMenuSystem.h:145 NitsCalibration UMETA(DisplayName = "Nits Calibration")` |
| Row renders in a real widget tree | **PROVEN** | `testrun_w4g1_rhi.log:6686` — 22 rows, `… \| Nits Calibration \| Back` |
| Calibration screen renders | **PROVEN (RHI only)** | `NightWithGrandpa.Calibration.Widget.RendersThePatch` is one of the six tests that exist **only** in the RHI population (see §13) |
| HDR branch has runtime coverage | **UNMET** | `r.AllowHDR` appears in **no** file under `Config/`. `testrun_w4g1_rhi.log:4357` `r.AllowHDR is off in this build's configuration, so the screen will say the project has HDR switched out rather than blaming the display` |
| Why AGENTS.md is wrong | Timing, not error | `AGENTS.md` last commit `99099cf` **2026-10-03 04:35:14**; the fix commit `ba7981c` "Make the HDR nits calibration reachable from a player" is **2026-10-03 10:21:18** — six hours later. The document was simply not updated |

## 9. Chaos Cloth hood / cloak

| Requirement | Status | Evidence |
|---|---|---|
| Render group present, 4586 verts / 9000 faces | **PROVEN** | `testrun_w4cloth_rhi.log:3993` `render patterns=1  render verts=4586  render faces=9000  (sim2D=4586  simFaces=9000)`; `:3994` `empty=0  stride mismatch=0  DEGENERATE(bone0,w1)=0  out-of-skeleton=0  bad weight sum=0  skinned to a real bone=4586  zero tangents=0  non-white colours=0`; `:4010` `HasValidRenderData=1  HasRenderMesh=1  (4586 expected render verts)` |
| Asset size 1 241 042 B | **PROVEN** | `Content/GN_Character/CA_GN_Cloak.uasset` = 1 241 042 B, mtime 04.10.2026 22:04:32 |
| It is a cloth asset, not a material | **PROVEN** | `testrun_w4cloth_rhi.log:3963` `Test Completed. Result={Success} Name={AssetIsAClothAssetNotAMaterial}`; and `:3971` proves the *other* file is the impostor — `GN_Cloth.uasset is a UMaterial -- that mistake is already in Content` |
| Field name in the brief | **WRONG NAME, right value** | The log emits `HasValidRenderData=1`. The brief and the receipt both say `bAllRenderDataValid=1`. No log line carries that name |
| ⛔ **A cloak the antagonist is not wearing** | **NEW FINDING — this is the real state of outcome 9** | Byte-scan, control proven in every file: `CA_GN_Cloak` = **0** and `Clothing` = **0** in `GN_Grandpa.uasset` (77 400 936 B; control `GN_Grandpa_Skeleton` = 4), in `GN_Grandpa_v43.uasset` (control 4), and in `BP_Threat.uasset`. All four levels: `CA_GN_Cloak` = **0** (control `PlayerStart` 5–8). **Nothing references the asset** |
| Hood | **UNMET (half-delivered)** | `w4cloth_receipt.json`: `head_and_jaw: absent from BOTH classes, permanently -- the hood is a separate rigid mesh whose bottom edge is 147.40 cm, ABOVE this sheet's top of 144.0151 cm` |
| ⛔ README §1.3 "Chaos Cloth — НЕ НАЧАТ … `UChaosClothAsset` не существует НИГДЕ" | **CONTRADICTED** | `README.md:901-911`. A `UChaosClothAsset` exists, is configured, has a valid render group, and passes 8 cloth tests. The doc is three waves out of date |
| Suite state at that commit | **PROVEN, and RED** | `testrun_w4cloth_rhi.log` 213 found / 212 Success / 1 Fail, `**** TEST COMPLETE. EXIT CODE: -1 ****`. `testrun_w4cloth_nullrhi.log` 207 / 206 / 1, same exit code |

## 10. AAA art detail

| Requirement | Status | Evidence |
|---|---|---|
| "~5 %, 1 of 27 items" | **CONTRADICTED by the checklist itself** | `Research/aaa_detail_execution_plan.md` (443 lines) contains exactly **27** checkbox items and **every one is `- [ ]`**. Zero ticked. Lines 390–437 |
| "0 of 4 acceptance gates have ever run" | **CONSISTENT** | Follows from 0/27 ticked. `README.md:891` |
| `GN_Face` has no Normal input, `MSM_DefaultLit` | **UNVERIFIED** | I did not open `GN_Face.uasset` (21 187 B) in an editor. Not contradicted |
| `GN_Cloth` is `BLEND_Opaque` | **UNVERIFIED and now MOOT** | `GN_Cloth.uasset` is a `UMaterial` (`testrun_w4cloth_rhi.log:3971`) and **no mesh wears any cloth** (§9). The Masked-tatter gate cannot fail because there is nothing to gate |

## 11. GDD.md + README.md provenance

| Requirement | Status | Evidence |
|---|---|---|
| `antag.png` present | **PROVEN** | `E:\GNight\antag.png`, **2 445 436 B**, mtime 2026-09-13 — matches `README.md:1721` exactly |
| Derived face assets present | **PROVEN** | `Content/GN_Character/antag_face_4k.uasset` 12 448 667 B; `antag_eye_mask_4k.uasset` 31 488 B; 15 WIP sources under `Art/WIP/` |
| ⛔ Face legal status | **UNRESOLVED — correctly labelled as such** | `README.md:1722` status `не разрешена`; `README.md:2140` `LICENSE UNVERIFIED`; `README.md:1721` `нужно решение — LO`. The brief and the docs agree |
| Megascans licence | **UNRESOLVED — correctly labelled** | `README.md:1734` `LICENSE UNVERIFIED`; `README.md:1825` says the attribution block must not be published until it is |
| GDD.md cutscene contradiction | **STILL OPEN, but partly superseded** | `GDD.md:212-221` records `bindings=1` vs `binding_count 0` and asks for "one opening in the editor". Newer evidence settles the *behaviour* — the cut takes and releases the view target (`camcut_L_ParkNight_034530.log.copy:5222`) and the framing is 121.5°–127.6° off-axis — but the *track-content* question is still unopened. `GDD.md:217` "Содержание шотов не проверено" is now **measured**, and it is wrong |

## 12. Audio

| Requirement | Status | Evidence |
|---|---|---|
| 61 clips imported | **PROVEN** | `Content/Audio/SFX/` **49** + `Content/Audio/Music/` **12** = 61 `.uasset` |
| Clips actually play | **PROVEN** | `pie_L_ParkNight_223254.log:3426-3427` `loaded … MUS_Chase_1.wav … music bed clip='MUS_Chase_1' gain_db=-8.00 fade=4.00 … started=1`; `:3428` voice; `:3442` MIXER crossfade with a retiring bed; `:3510-3511` `STG_Win_Dawn … music one-shot … played=1`. Same night carries 8 `MIXER state=…` lines with real bed crossfades |
| 4 orphan MetaSounds | **PROVEN** | C++: 2 hits for `MS_GN_\|MetaSound` across all of `Source/`, **both comments** (`GNAudioDirector.h:35`, `:37`). Levels: `MS_GN_` = **0** in all four `.umap` (control `PlayerStart` 5–8). Assets: each file contains its own name **5×**, so the scan works |
| AGENTS.md: "the misleading comment is still there" | **STALE — it was cut** | `GNAudioDirector.h:35` now reads `? "the MetaSound families" WAS ITSELF THE FICTION, and it has been cut rather`, `:37` `2026-10-04 against the four MS_GN_* assets in Content/Audio/MetaSound/`. AGENTS.md cites `:29`; the text is at `:35`/`:37` |
| 7.1.4 impossible | **PARTIAL — the label survives** | `DefaultEngine.ini:654` `+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=32)`. A quality level is still *named* 7.1. I did **not** re-measure the WASAPI render channel count this session |
| `MaxChannels=8` voice-cull defect fixed | **PROVEN** | `DefaultEngine.ini:654 MaxChannels=32`; `:26 AudioMaxChannels=32`. (AGENTS.md's `:620` pointer is stale — the line moved to 654) |

---

## 13. Cross-cutting: the automation suite is RED and the counts in AGENTS.md are wrong

This belongs to outcome 1 ("BUILD_REPORT truth") and to every doc that quotes a test count.

| | found | Success | Fail | Result lines | exit |
|---|---|---|---|---|---|
| `testrun_w4g1_nullrhi.log` (`Log file open, 10/05/26 02:16:25`) | **219** | **218** | **1** | 219 | **`EXIT CODE: -1`** |
| `testrun_w4g1_rhi.log` (`Log file open, 10/05/26 02:17:01`) | **225** | **224** | **1** | 225 | **`EXIT CODE: -1`** |

The failing test is the same in both: `testrun_w4g1_nullrhi.log:4171`
`LogAutomationController: Error: Test Completed. Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels} Path={NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels}`,
and its own body at `:4173` says `CONTRACT NOT EXERCISED - this test is RED on purpose`.

**Rule 3 compliance — the delta is mine, not inherited.** Same build
(`Binaries\Win64\UnrealEditor-GrandpaNight.dll`, 05.10.2026 02:16:07; both logs opened after
it). Both counts come from each log's own `Test Completed` lines. The `+6` is enumerated by
name, and it is exactly the six render tests the nullrhi population **never lists**:
`Calibration.Widget.RendersThePatch`, `Loading.Widget.RendersWithMeasuredContrast`,
`Menu.Widget.MainHoverRendersTheAnimatedState`, `Menu.Widget.PausePageRenders`,
`Menu.Widget.RendersPixels`, `Menu.Widget.SettingsRenders`.

⛔ **AGENTS.md's header banner is false twice over.** It states *"The suite is GREEN in both
populations — 178/178 under `-nullrhi`, 184/184 with RHI up."* The populations are now 219 and
225, and neither is green.

---

## 14. Top 10 claims across all project docs I could NOT verify

Retraction candidates, worst first.

1. **"`/GL` is on the compile line and `/LTCG` is on the link line; 1126 of 1161 objects are
   NON-LTCG."** — The only occurrence of `LTCG` in 257 `_staging` files is `_staging/msg_wave2.txt:38`,
   a commit message. No build log in the tree carries the flags. *Nothing I can reach measures this.*
2. **"The Shipping target builds green; `GrandpaNight-Win64-Shipping.exe` 180 350 976 B, 30.09."** —
   The binary on disk is **180 784 640 B, 04.10.2026 21:10:17** and **no log anywhere corresponds
   to it**. The newest shipping receipt is five hours older. A binary with no build receipt is the
   one artefact nobody has re-derived.
3. **"The suite is GREEN in both populations — 178/178 and 184/184."** — Measured **219/218/1** and
   **225/224/1**, both `EXIT CODE: -1`. Wrong count and wrong verdict.
4. **AGENTS.md §2.4's navmesh line table — all five pointers.** Claimed `:816` (V1 header),
   `:861` (ClearArray), `:862` (SupportedAgents), `:814` (bForceRebuildOnLoad), `:766`
   (RecastNavMesh header), on a file AGENTS.md calls 864 lines. Measured on an **898-line** file:
   the real lines are **850, 895, 896, 848, 800**. The *values* (44/192) are right; the *pointers*
   are all wrong. And `:801-802` now carry real `AgentRadius=44.000000` / `AgentHeight=192.000000`
   under RecastNavMesh — the pair AGENTS.md labels "the WRONG lines".
5. **AGENTS.md's `GNThreat.cpp` pointers.** `:1537` (the anim-thrash fix, its flagship citation) is
   `break;`. `:1266` (the escalation gate) is a comment. `:1295` and `:1303` (the loudness gates)
   are a `TEXT()` and a comment. `GNCharacter.cpp:181-188` ("creates 9 input actions") is 8 lines
   of historical comment about "all 7 bindings". The `13 BindAction` count **is** correct — I counted it.
6. **"44 voice lines."** 44 is the WAV count; `subtitles.json` holds **22** entries. No runtime
   `lang=en` line exists in any log I read, so the English half is unexercised.
7. **"`BP_Threat` references `GN_Grandpa_v43`."** It does not: `GN_Grandpa_v43` = 0 hits,
   `GN_Grandpa` = 8. AGENTS.md states this correctly — but the emissive headroom receipt was taken
   on **v43**, so outcome 7's "not saturated" verdict describes the mesh that is not in the game.
8. **"Chaos Cloth hood/cloak — render group now present."** The render group is real and I verified
   every number. What is missing is any binding: `CA_GN_Cloak` = 0 and `Clothing` = 0 in both
   meshes, `BP_Threat`, and all four levels. A cloth asset nobody wears is the same failure shape
   as the 4 orphan MetaSounds the project already documents.
9. **"Sustained RT: 4/4 full nights, ~24.3 min GPU-active, 0 GPU-crash markers."** — Needs the
   editor; I did not re-run it and did not locate its receipts by name. UNVERIFIED, not refuted.
10. **"Crash dumps decoded: `Error_DMA_PageFault`, GPU VA 0, driver 616.92."** — The two dumps
    exist and are 3 weeks old (14.09.2026). I did not run the decoder. The brief's requirement
    "crash dumps **not** root-caused" is itself stale — AGENTS.md claims they now are.

*Honourable mention, verified but wrong:* the emissive receipt's `headroom_in_levels_255: 172.71`.
255 − 72.29 = **182.71**. 172.71 is headroom to the 245 ceiling, in a field named for full scale.
A number that survives into briefs because it is arithmetically plausible.

---

## 15. Where two project documents contradict each other

Beyond the standing `GDD.md:215-216`:

1. **`README.md:901-911` vs `_staging/w4cloth_receipt.json`.** README: *"Chaos Cloth — НЕ НАЧАТ …
   `UChaosClothAsset` не существует НИГДЕ в проекте."* The receipt and
   `testrun_w4cloth_rhi.log:3963/3993/4010` show a configured cloth asset with a valid
   4 586-vertex render group. **Direct contradiction; README is stale.**
2. **`README.md:890` vs `Research/aaa_detail_execution_plan.md`.** README: *"Пункты плана закрыты —
   **1 из 27**."* The plan has 27 checkboxes and **all 27 are unticked**. The document that owns the
   checklist says 0.
3. **`AGENTS.md` §4 (HDR) vs `GrandpaNightGameMode.cpp:387` + `GNMenuWidget.cpp:2258`.**
   AGENTS.md: *"ZERO callers repo-wide … no menu row maps to `EGNMenuAction::NitsCalibration` … a
   player can never open it."* Both exist, and the row renders
   (`testrun_w4g1_rhi.log:6686`). Explained by a 6-hour commit gap, but it is still a contradiction
   a reader will act on.
4. **`AGENTS.md` §4 (MetaSounds) vs `GNAudioDirector.h:35`.** AGENTS.md: *"`GNAudioDirector.h:29`
   already calls them 'the MetaSound families', which misleads the next reader."* That sentence was
   deleted on 2026-10-04 and replaced with a note that it *was* the fiction. AGENTS.md reports a
   fixed defect as open, at the wrong line.
5. **`DefaultEngine.ini:423-426` vs itself.** *"at ScreenPercentage 100 the log correctly reports
   NGXPerfQuality=DLAA(5)"* … *"`DLSS-SR=1` in the log as proof that upscaling is engaged."* Both
   cannot hold, and the measured line (`testrun_w4g1_rhi.log:3171`) says
   `NGXPerfQuality=MaxQuality(2)` with `ScaleX=0.865` — an upscale, not DLAA.
6. **`README.md:883-899` vs `README.md:901-911`, in one document.** §"AAA" says the checklist is
   1/27 with 0/4 gates and that two gates are *structurally unreachable*; the very next section
   says a `UChaosClothAsset` does not exist anywhere. The second makes the first's
   `GN_Cloth: BLEND_Opaque` gate vacuous — there is no cloth material on a garment.
7. **`cutscene_camcut_receipt_2026-10-05.md` vs `result_L_FactoryNight.json`.** The receipt says
   the slate-tick `TypeError` was *"Both fixed"*. The Factory artifact still carries **48** copies
   of it and `finished` is empty.
8. **`GDD.md:217` ("Содержание шотов не проверено") vs `Research/cutscene_camcut_receipt_2026-10-05.md`.**
   The framing has now been measured and is wrong on all three cuts. The GDD still says unchecked.

---

## 16. The three highest-value next actions, ranked by unblocking

### 1. Re-derive and re-stamp every line-number pointer in `AGENTS.md`, or delete the line numbers
**Why it is first.** AGENTS.md is the document every lane is told to trust, and it is the single
worst offender for the exact failure this project has retracted nine times. I found **all five**
navmesh pointers wrong, **all four** `GNThreat.cpp` pointers wrong, `GNCharacter.cpp:181-188`
wrong, `:29`→`:35` moved, `DefaultEngine.ini:620`→`:654` moved, three level sizes stale, the
`Content/` count stale by 337, and the suite banner wrong on both the number and the verdict.
This costs one lane one afternoon with `ReadAllLines` and a grep, and it converts the project's
central reference from a source of inherited numbers into a source of measured ones. Every other
lane that reads it after this stops laundering stale figures.

### 2. Bind `CA_GN_Cloak` to a skeletal mesh, and put the *shipped* mesh under the emissive gate
**Why.** Outcome 9 is the biggest gap between "asset exists" and "feature exists". The render group
is genuinely excellent — 4 586 verts, 9 000 faces, zero degenerate influences, a bone-influence
classifier with an authored pin-band gate — and it is **wearing nothing**: zero references from
`GN_Grandpa`, `GN_Grandpa_v43`, `BP_Threat`, and all four levels. Meanwhile outcome 7's "not
saturated" verdict was measured on `GN_Grandpa_v43`, which `BP_Threat` does not use. One lane, one
`.uasset` edit (add a clothing section to `GN_Grandpa`) plus a re-run of the existing
`emissive_headroom_gate_v43.py` against `GN_Grandpa`, converts two PARTIAL outcomes into two
PROVEN ones. The gate script already exists and already works; only the argument is wrong.

### 3. Fix the verb driver's fall-out-of-world, then re-run the four camcut nights on all three levels
**Why.** It is the only defect that makes *other* receipts worthless. `pie_L_ParkNight_223254.log`
loses the pawn to z = −141 m mid-`CHASE_1` and z = −4.36 km by `CHASE_2`, so both chases resolve
`LosesHim` on distance from a player who is not in the world — and the escalation-ladder numbers
derived from that night are contaminated by the project's own admission. It also means the one
level with a `Win` receipt (`L_ParkNight`) is the only level whose night was played by a pawn that
was in the world at all. Fixing it re-validates the chase receipts, the ladder counts, and the
three `HomeDawn`/`FactoryNight` framing tables at once — and `HomeDawn` in particular has **no win
at all** (caught at `elapsed_s=29.844`), so its dawn gate is currently unexercised.

---

*Every count in this report was produced by a command in this session. Where I could not produce
one, the cell says UNVERIFIED rather than repeating a figure I was handed. Two of my own
instruments produced false readings and are documented in §0; one of them (the off-by-one) would
have become a false retraction had I not caught it.*