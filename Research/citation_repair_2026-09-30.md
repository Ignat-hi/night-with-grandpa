# Citation repair — 2026-09-30

**Lane:** documentation truth (objective #11). **Files written: this one and `README.md`. Nothing
else touched** — `GDD.md`, `BUILD_REPORT.md`, `AGENTS.md`, `Source\` untouched. No editor launched,
no build run, no git.

**Predecessor:** `Research/citation_sweep_round2_2026-09-29.md` (inventory of 223 wrong
citations across the tree: 110 past-EOF, 52 wrong-by-replacement, 16 wrong-content, 13 phantom,
32 valid).

---

## 0. Method, and the traps I did not step into

All counting is `[System.IO.File]::ReadAllLines()` (physical lines, blanks included). `rg` is not
installed and was not used. `Select-String … .Matches.Count` was not used for any count. No
`Measure-Object -Line`. `rg` not attempted.

Two things had to be established before a single citation could be touched:

```
$ [System.IO.File]::ReadAllLines("E:\GNight\Saved\Logs\NightWithGrandpa.log").Count
3259
$ line 1
Log file open, 09/29/26 23:48:34
```

The live log is **3 259 lines** and opens `23:48:34` — a session that did not exist when this file
was written at 12:33. Every `NightWithGrandpa.log:NNNN` coordinate in the tree is therefore either
past EOF or resolving to an unrelated line, and **there is no number that is safe**, which is
stronger than sweep-2's rule ("it grows"). Sweep 2 measured replacement at 17:38; this session
independently hit the same wall and independently found the same class of answer.

`Saved\Logs\` now holds **15** `NightWithGrandpa*.log` (sweep 2 saw 14, and its whole `12.xx` set
is gone). Files present, with physical line counts, all re-read this session:

| File | Lines | Role |
|---|---:|---|
| `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` | 10 424 | **the anchor** — the only file with the 28.09 gameplay session and the boot lines |
| `NightWithGrandpa-backup-2026.09.29-16.24.46.log` | 4 545 | **newest full-night PIE** — discovered this session, never cited anywhere before |
| `NightWithGrandpa_2.log` | 3 211 | rotated; 0 `[GNLog]` lines |
| `NightWithGrandpa-backup-2026.09.29-15.52.03.log` | 3 907 | projection-gave-up session, then recovery |
| `NightWithGrandpa.log` | 3 259 | live, session `23:48:34`, 0 `[GNLog]` |
| `…-2026.09.29-14.16.42 / -14.28.43 / -14.30.22 / -15.01.00 / -15.07.51 / -15.14.59 / -15.18.15 / -16.35.12.log` | 3 359–4 611 | partial sessions |
| `NightWithGrandpa_2-backup-2026.09.25-23.30.09.log` | 2 892 | 26.09 boot, no gameplay |

**Token sweep across all 15** (line counting, per the rule above):

| Token | Hits |
|---|---:|
| `both-on-navmesh-but-no-path` | **0** |
| `cause=ok` | **84** (four 29.29 backups) |
| `on-mesh` / `threat_nav=` / `goal_nav=` | 84 |
| `searched_extent` / `projected=` / `rung=` | 5 |
| `night survived` | 2 (11.10.03 and **16.24.46**) |
| `music bed` / `voice=EGNVoiceLineId` / `stinger=` | 9 / 9 / 29 |
| `no-UGNAudioDirector` | 9, all in the 11.10.03 file |

---

## 1. Inventory of README.md, before this pass

Extracted with `(NightWithGrandpa[A-Za-z0-9_.\-]*?\.log):(\d+)` plus the shorthand `` `log:NNNN` ``
form, which is how most of the file cites the live log.

| Class | Count |
|---|---:|
| explicit `NightWithGrandpa*.log:NNNN` | 11 |
| distinct shorthand `log:NNNN` line numbers | 26 |
| shorthand citation sites | 29 |
| **total log-coordinate citation sites** | **40** |
| non-log coordinates (config, source, `_staging`) | ~120 |

Every one of the 11 explicit citations and **all 26** shorthand numbers were checked individually
below. Summary: **3 re-verified as-is, 7 rewritten to a verified file+line+text, 30 marked
`UNVERIFIED` or explicitly tombstoned as wrong-content.**

---

## 2. Explicit `NightWithGrandpa*.log:NNNN` in README — 11 sites, all adjudicated

| README line | Citation | Verdict | Action |
|---|---|---|---|
| 125 (old) | `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3373` | **VALID** — re-read: `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.004 elapsed_s=360.214 event=OnNightSurvived` | **kept**, plus a second verified night added |
| 125 (old) | `NightWithGrandpa_2.log … :3373` | **WRONG CONTENT class** — file is 3 211 lines, so `:3373` is past EOF, not "an empty line" | corrected: file has 0 `[GNLog]` lines at all |
| 125 (old) | `NightWithGrandpa.log:3855-3861`, `:3967` | **DEAD** — beyond EOF (3 259 lines) | content kept, coordinate marked `UNVERIFIED`, no number invented |
| 128 (old) | `NightWithGrandpa.log:3920`, `:3955`, `:3959` | **PHANTOM STRING** — `cause=both-on-navmesh-but-no-path` = 0 hits in 15 logs; and the numbers are past EOF | whole block rewritten on the real string `cause=ok` |
| 128 (old) | `NightWithGrandpa.log:3907` | **DEAD + wrong content** — `travelled=141cm` belongs to no surviving file | replaced with verified `16.24.46:3289` `travelled=95cm` |
| 128 (old) | `NightWithGrandpa.log:3836` | **DEAD** — past EOF | replaced with two verified bakes |
| 128 (old) | `:3942`, `:3956` | **DEAD** | dropped with the block |
| 282 (old) | `NightWithGrandpa.log:543`, `:650-654`, `:2813`, `:3643` | **DEAD / WRONG** — `:543` = `InternalLoadLibrary: 'RivermaxRendering'`, `:2813` = `Registering Toolset DataflowAgent…`, `:3643` past EOF | all four replaced by a verified table into the 11.10.03 file (`:543`, `:647`, `:2871`, `:3021`) |
| 418 (old) | `NightWithGrandpa_2.log:2997` | **VALID** (re-read) but it is a different session | kept, with the session id stated |
| 424 (old) | `NightWithGrandpa_2.log:2941` | **WRONG CONTENT** — re-read: `LogStreamline: FStreamlineCoreModule::StartupModule Enter` | named explicitly as wrong content (it is a legitimate "do not fix" citation now) |
| 424 (old) | `NightWithGrandpa.log:2981` | **DEAD / WRONG** — re-read: `LogEditorDataStorage: Initialized TEDS Compatibility.` | named explicitly as wrong content |

## 3. Shorthand `log:NNNN` — 26 distinct numbers, 29 sites

All 26 were tested against the live 3 259-line log and against the 15-file corpus. **All 26 are
dead.** Grouped by what the number was *meant* to say, and what replaced it:

| Dead number(s) | Was claimed to prove | Replacement written into README |
|---|---|---|
| `2536`, `2842`, `2832`, `2844` | Reflex supported | `11.10.03:2594` `SLisFeatureSupported(kFeatureReflex) -> (0, Result::eOk)`, `:2891`, `:2900` `lowLatencyAvailable=1` |
| `2813` | DLSS-SR=1 | `11.10.03:2871` |
| `2814` | denoiser swapped | `11.10.03:2872` `FDLSSDenoiserWrapper(Active) wrapping ScreenSpaceDenoiser` |
| `2799` | RR available | `11.10.03:2857` `DlssRRAvailable = 1` |
| `2527` | FG refused by hardware | `11.10.03:2585` `SLisFeatureSupported(kFeatureDLSS_G) -> (6, Result::eErrorNoSupportedAdapterFound)` |
| `2846` | Streamline alive | `11.10.03:2904` `NVIDIA Streamline supported 1` |
| `2388` | NIS loaded | `11.10.03:567-568` `'NISShaders'` / `'NISBlueprint'`, `:2881` `'NISCore'` |
| `1246`, `1248` | no SER / no LSS | `11.10.03:1245` `NVIDIA Shader Execution Reordering NOT supported!`, `:1247` `LSS not supported on this device.` |
| `650-654` | five `Set CVar` | `11.10.03:647` `Set CVar [[r.AntiAliasingMethod:4]]` (+ `:647-651` block) |
| `3643` | DLSS feature created | `11.10.03:3021` `Creating NGX DLSS Feature … ScaleX=1.000000, ScaleY=1.000000` |
| `964` | VSM page budget 4096 | `11.10.03:963` `Set CVar [[r.Shadow.Virtual.MaxPhysicalPages:4096]]` |
| `3934`, `3949`, `3970`, `3939`, `3952`, `3930`, `3943`, `3945`, `3957`, `3960`, `3965` | music beds, stinger, voice, empty `HourMark` beats | **`16.24.46`** — `:3491`/`:3841` beds, `:3496`/`:3844` voice, `:4366` stinger, `:3487`/`:3669`/`:3837`/`:4021`/`:4191`/`:4361` empty beats |
| `3196`, `3214`, `3255`, `3289`, `4214`, `3191`, `3837` | MCP calls all via programmatic toolset | **no replacement number** — fact kept as an observation, coordinate `UNVERIFIED` |
| `3305`, `3308`, `3311` | light props on component not actor | **no replacement** — fact kept, `UNVERIFIED` |
| `3847`, `4147`, `3921`, `3916` | null-return on editor-world actor paths | **no replacement** — fact kept, `UNVERIFIED` |
| `4155-4212`, `4368` | 41 `StaticMeshActor`, map saved | **no replacement** — replaced with what *is* on disk: `L_FactoryNight.umap` 263 119 B, mtime 29.09 21:06:52 |
| `3406-3570`, `3899-3939`, `3904` | FBX tangent A/B, smoothing warnings | **no replacement** — fact kept as an inference from the OBJ source, `UNVERIFIED` (the file they belonged to never existed) |
| `2526` | `LightingMode` write refused | **claim withdrawn, not the number** — see §5.3 |
| `1531`, `2545` | GPU-arch note; DeepDVC loaded | `UNVERIFIED`, not re-measured |

---

## 4. Non-log coordinates re-checked, and what was wrong

These are the *same failure class* — a coordinate into something that changed — and the audit brief
did not cover them, but the README carried them as load-bearing facts.

### 4.1 `Config/DefaultEngine.ini` — every cited line re-derived (864 lines, mtime 29.09 20:00:46)

| README claim | Actual on 30.09 | Action |
|---|---|---|
| `:797-798` = `!SupportedAgents=ClearArray` / `+SupportedAgents=(…44/192…)` | `:797-798` is a **comment about `bRequiresInitialRebuild`** | **corrected** to `:861` / `:862`, with header `:816` stated |
| `:128` = `r.Lumen.HardwareRayTracing.LightingMode` pinned `0x04` | `:128` is a comment; the pin **does not exist in any `Config\*.ini`** (only comments, incl. `:134` "REMOVED") | **claim withdrawn**; outcome-13 blocker rewritten |
| `:471` = `bSpatializeAllSources=True` | `:471` is a comment; the key appears **once, in a comment at `:603`**, documenting its own removal as a no-op | **corrected**, with the removal note quoted |
| `:370` = `r.NGX.DLSS.Preset=12` | `:370` = `r.PSOPrecache.ProxyCreationStrategy=1`; preset is at **`:495`** | corrected |
| `:243` = `r.PathTracing=False` | `:243` = `r.Nanite.ProjectEnabled=True`; PathTracing is at **`:240` and `:407`** | corrected |
| `:333-339` = the cvar-priority note | `:333` = `r.Substrate.OpaqueMaterialRoughRefraction=False`; the note is now at **`:144-148`** | corrected |
| `:345-347` = `r.TemporalAA.Upscaler=1` | `:345-347` = mobile forward-shading keys; the reasoning is at **`:410-414`** | corrected |
| `r.RayTracing.Shadows=True` / `r.Shadow.Virtual.Enable=1` / `r.MegaLights.EnableForProject=True` / `r.Lumen.HardwareRayTracing=True` in `[SystemSettings]` | **none of the four is in the file** — each has a `REMOVED` note at `:205-206`, `:199-203`, `:121-132` | §8 table rewritten to say so, with the notes quoted |

**New, correct, and previously uncited:** `bForceRebuildOnLoad=True` at **`:814`**, and the
29.09 measurement of which levels bake at all at **`:774-778`**. This is the single most useful
thing found in the whole pass and it is now the project's top blocker (§5.4).

### 4.2 `Source/GrandpaNight/Character/GNCharacter.{h,cpp}` — the file changed on 30.09

`GNCharacter.cpp` 1 687 lines (mtime 30.09 01:48:56), `GNCharacter.h` 1 095 lines (30.09 01:37:36).
The previous pass had verified these coordinates on 29.09. **All 20+ of them were wrong by 30.09.**

| Symbol | README (29.09) | Actual (30.09) |
|---|---|---|
| `InitializeInputBootstrap()` call | `:130` | **`:131`** |
| `CreateDefaultSubobject<UInputMappingContext>` | `:171` | **`:172`** |
| actions | `:180-186` (7) | **`:181-187` (8)** |
| key layout | `:188-207` | **`:189-215`** |
| `AddMappingContext` | `:229` | **`:243`** |
| `SetupPlayerInputComponent` | `:613` | **`:627`** |
| `BindAction` block | `:619-628` (10) | **`:633-645` (11)** |
| `InitCapsuleSize(34, 82)` | `:42` | **`:43`** |
| `MaxWalkSpeedCrouched` | `:68` | **`:69`** |
| `JumpZVelocity` / `AirControl` / `bCanWalkOffLedges` | `:112` / `:120` / `:124` | **`:113` / `:121` / `:125`** |
| `SetFlashlight` | `:393` | **`:783`** |
| `FlashlightIntensity` | `h:165` | **`h:570`** |
| `FlashlightRange` / `GetFlashlightRange` | `h:169` / `h:75` | **`h:574` / `h:150`** |
| `WalkSpeed` / `SprintSpeed` | `h:174` / `h:185` | **`h:693` / `h:705`** |
| `CrouchedNoiseMultiplier` | `h:267` | **`h:1058`** |
| `FallDeathHeight` | `h:1043` | **`h:1067`** |
| `EKeys::E` occurrences | 0 | **0 — still correct** |

**New fact, absent from every previous revision of README: an 8th action `GNIA_Menu` on `Esc`.**
`MakeAction(TEXT("GNIA_Menu"))` at `:214`, `MapKey(MenuAction, EKeys::Escape)` at `:215`,
`BindAction … HandleMenuToggle` at `:645`. Counts on disk: 8 `MakeAction`, 11 `IMC->MapKey`,
11 `EIC->BindAction`. A row was added to the controls table and `Esc` marked
**behaviour-in-PIE `UNVERIFIED`**.

Line-number history in that file, for whoever reads this next: **27.09 «off by 20» → 29.09 «off by
78» → 30.09 «off by 14».** Three passes, three different errors, same rule each time. I wrote that
history into README rather than only the newest number, because the *pattern* is the transferable
part.

### 4.3 `_staging/` artefacts — kept where the file survives, hedged where it is a timer

| Artefact | Re-read | Verdict |
|---|---|---|
| `round4_nav_logpython.txt` (212 lines, 29.09 07:56:18) | `:163` `The navmesh is still empty under the geometry, so the fix did not take.`; `:167-171` table; `:168` `L_ParkNight 100.0% 100.0% 0/44 0/44` | **coordinates VALID** and kept; the **conclusion is now contradicted** by a 13-hour-later bake, and README says so instead of presenting the older number as current |
| `build_round4_logpython.txt` (946 lines, 07:53:55) | `:871`/`:874`/`:886` `no .uasset found in /Game/Art/Tower or /Game/Art/Home`; `:905` `stage 5: 31/34 meshes repointed`; `:906` `FAIL stage 5 had 3 failures`; `:941` `REAL RUN COMPLETE -- 19.9 s, 0 warnings, 4 failures` | **VALID**, kept |
| `editor_lane_build_2026-09-29.txt` (32 lines, 07:39:25) | `:15` 5 actions; `:19-25`; `:30-31` `Result: Succeeded` / `27.67 seconds` | **VALID but superseded** — replaced by the Shipping receipt |
| `build\ubt_direct.log` (55 lines, 27.09 14:33) | `:7`, `:41`, `:45`, `:48`, `:53`, `:54` | **VALID**, kept, marked transient |
| `build\ubt_full.log` (12 lines, 27.09 14:23) | `:7` `Unable to build while Live Coding is active`; `:9` `Result: Failed (OtherCompilationError)`; `:10` `0.95 seconds` | **VALID**, kept, text pasted into §2 |
| `build\level_materials_report.txt` | **693 lines, mtime 29.09 10:38:09**, not 838/04:53; verdict line is `mode=DRY … no slot verdict (stages 5/5b need the editor)` | **the file was cited for a conclusion it does not contain** — §7.7 rewritten |
| `C:\…\UnrealBuildTool\Log.txt` (157 lines, 30.09 02:14) | `:41-43` are VS-install discovery lines, not `Generated code is up to date` | **WRONG CONTENT** — the "0 actions / target up to date" claim loses its only receipt and is now marked `UNVERIFIED` |
| `_staging/nav_patrol_report.txt` | **does not exist** | the verdict built on it is withdrawn |
| `_staging\build\patrol_measurement.txt` | 240 samples, all `err_ctrl: "no controller"`, all ranges 0.0, and the file itself prints `WORLD DOES NOT TICK` / `INCONCLUSIVE` / `Any 'x range = 0' produced that way is an ARTIFACT of the measurement` | **self-refuting** — quoted as such |
| `_staging\nav_stall_report.txt` | `x range=2197.6cm y range=992.2cm`, `max distance from start=1581cm`, `VERDICT moves_after_lift=YES` | **positive evidence the AI does move** |
| `_staging\nav_island_report.txt` | `agent_radius=44.0; agent_height=192.0`, `MICROHOP seeds on-mesh=10 30cm-path=10 200cm-path=10`, radial to 6 000 cm all `on=Y,path=Y`, every `FAILED_DEST … path=Y` | **navmesh is healthy** |

---

## 5. Factual corrections made to README.md

Beyond citations, these are claims this session established false or stale. Each is now backed by
a command run in this session.

### 5.1 Tests: 52 → 68, and SKIP was being counted as PASS
`_staging\testrun_pc.log` (3 772 lines, 30.09 02:05:23, `-nullrhi`): **68 `Result={Success}` / 0
`Result={Fail}`**, counted by group — `GNNit` 21 · `GNFarTools` 12 · `GNChase` 10 · **`Menu` 9** ·
**`Calibration` 7** · `GNTerminal` 5 · `GNThreat` 4. Two `SKIPPED: this process cannot render
(FApp::CanEverRender() is false)` markers mean the render tests assert nothing under `-nullrhi`;
they pass for real under `-RenderOffscreen` — `testrun_render3.log` 2 `Success`, 
`testrun_settings_render.log` 1 `Success`, both `**** TEST COMPLETE. EXIT CODE: 0 ****`. The old
"first clean run in project history" framing is withdrawn: it counted SKIPs as passes.

### 5.2 A Shipping build exists
`Binaries\Win64\GrandpaNight-Win64-Shipping.exe`, **180 350 976 B**, 30.09 02:09:47, plus `.exp`
84 201 B, `.lib` 145 682 B, `.pdb` 268 414 976 B, `.target` 123 602 B. Log
`_staging\build_shipping9.log` (38 lines, on disk): 8 actions, `Link [x64]
GrandpaNight-Win64-Shipping.exe`, `Result: Succeeded`, `Total execution time: 46.23 seconds`. The
build command is now in §2, with the honest caveat that no cook was run and the binary has not
been launched — so "it exists" is verified, "it is playable" is `UNVERIFIED`.
Editor DLL is now **2 452 480 B** (30.09 02:14:46), retiring the chain
`700 416 / 701 440 → 1 007 616 → 1 946 624 → 2 075 648 → 2 452 480`.

### 5.3 The main menu and the HDR calibration screen exist and have been rendered
`GNMenuWidget.cpp` 27 491 B, `GNMenuSystem.cpp` 61 935 B, `GNMenuPlayerController.cpp` 872 B,
`GNNitCalibration.cpp` 63 072 B. 16 green tests across `NightWithGrandpa.Menu.*` and
`NightWithGrandpa.Calibration.Widget.*`. Three PNGs on disk: `Saved\shots\gn_menu_main.png`
27 976 B, `gn_settings.png` 21 520 B, `gn_calib_screen.png` 56 091 B (two copied into
`Research\evidence\`). README's outcome 13 said "❌ Not done, no UMG widget" — that was a day stale.
The associated blocker changed too: `LightingMode` is no longer pinned anywhere, so the old
"14 WORKS / 1 SILENTLY IGNORED / 4 NOT IMPLEMENTED" tally needs recomputing and the refusal receipt
(`log:2526`) is dead twice over.

### 5.4 The open AI defect is not what README said, and the real one is new
The previous verdict ("navmesh disconnection, both points on mesh, `cause=ok` in prose but
`both-on-navmesh-but-no-path` in the quoted line") was built on a string with **zero occurrences in
15 logs**. The real live session
(`NightWithGrandpa-backup-2026.09.29-16.24.46.log`, 4 545 lines, a full night to
`OnNightSurvived` at `:4363`) shows `cause=ok`, `move=Moving`, 30 accepted move requests, capsule
`bottom_vs_mesh=-0.7cm`, `walkable=1`, and `nav_stall_report.txt` measures 1 581 cm of path. **The
antagonist moves. The "he does not move" claim had no measurement behind it — its supporting file
does not exist, and the file that does exist declares itself `INCONCLUSIVE` and blames its own
blocking loop.**

What is genuinely broken, found this session and absent from every previous README: **`L_TowerNight`
and `L_HomeDawn` bake no navmesh at all.** `DefaultEngine.ini:774-778` records the 29.09 measurement
— Park 3 build lines, Factory 2, **Tower 0**, **Home bounds `[0,0,0,0,0,0]` and 0** — the cause
(`bForceRebuildOnLoad` absent in those packages; `bRequiresInitialRebuild` is not a UPROPERTY), the
fix already in config at `:814`, and the reason it is invisible (the skip logs at Verbose, not
Display). Corroborated in a live log:
`NightWithGrandpa-backup-2026.09.29-15.52.03.log:3286-3326` — ten
`no-polygon-within-max-ladder-extent` failures then `GAVE UP after 10 attempts over 40.0s` — and
**in the same session, later, `:3436` the projection succeeds**, so a re-bake fixes it. This is now
priority 1 in §9.

### 5.5 Numbers that were simply wrong
| Item | Was | Now |
|---|---|---|
| Level sizes | 191 663 / 342 988 / 109 063 / 102 542 B | **216 250 / 263 119 / 156 333 / 145 245 B**, all mtime 29.09 21:06:52 |
| `Content/` inventory | 72 `.uasset` | **306** |
| Audio in `Content/` | 61, and separately "zero audio assets" | **78** in `Content\Audio` (+61 mirror); the "zero" line retracted |
| Crash bundles | 7 | **36** (17 `Ensure`, 12 `Crash`, 5 `Assert`, 2 `GPUCrash`) |
| `level_materials_report.txt` | 838 lines, 39/39 slots verified | **693 lines, `mode=DRY`, `no slot verdict`** |
| Cutscenes | "none exist" | **three `.uasset` exist; all `binding_count 0`** |
| VSM budget receipt | `log:964` | `11.10.03:963` |
| `bSpatializeAllSources` | live in ini | removed as a documented no-op |

### 5.6 One correction against my own earlier work
I claimed the two GPU crashes have "no breadcrumbs because DRED was off." I read both
`CrashContext.runtime-xml` this session: **`<GPUBreadcrumbs>` is present and densely populated**
(frame 7526/7528 and 1143/1144, with `RenderGraphExecute`, `LumenSceneUpdate`, `BasePass`,
`TemporalSuperResolution`, `PostProcessing`). What is missing is the **allocation history**
(`RHI.DREDHasBreadcrumbData=false`). The conclusion "decode the dumps" gets *stronger*, not weaker.
Both carry `GPUCrash.D3DDeviceRemovedReason` = `-2005270522` and `RHI.Aftermath=true` /
`RHI.DRED=false`.

### 5.7 A new conflict to record
`r.NGX.DLSS.Preset=12` lives in `[SystemSettings]` at `DefaultEngine.ini:495` and outranks any
in-game write, so the menu's DLSS row cannot win — while `LightingMode` (the row that *was* broken)
has been fixed. The §9 roadmap item is rewritten accordingly, and the one genuinely dead line left
in the file, `r.Shadow.Virtual.ResolutionLevel=2` at `:408`, is named.

---

## 6. What I deliberately did NOT do

- **Did not invent a single line number.** Every dead coordinate was either removed, or left in
  place *inside an explicit tombstone naming it as wrong*, or replaced by a number I read out of a
  file in this session.
- **Did not touch `GDD.md`, `BUILD_REPORT.md`, `AGENTS.md`, anything in `Source\`, or any
  `Config\`.** The same defects exist in those files — `BUILD_REPORT.md` alone still carries four
  references to the phantom `NightWithGrandpa_2.log:2941` bake, and `AGENTS.md` §2.4 has not
  digested any of §5.4 — but they belong to other lanes and I hold no ownership of them.
- **Did not run the editor or a build.** No `UnrealEditor.exe`, no UBT, no `rebuild_and_launch.ps1`.
  All runtime evidence is read from logs and artefacts already on disk.
- **Did not claim the Shipping build is playable.** It is not cooked and has not been run.
- **Did not close the "39/39 slots" question.** The report that asserted it is a dry run that says so
  itself. Marked `UNVERIFIED` with the command that would close it.

---

## 7. The rule, restated for whoever repairs the other 500 documents

`Research/citation_sweep_round2_2026-09-29.md` is right about its 223, and this session adds four
things to it:

1. **A coordinate is only evidence in a file that does not change.** `Saved\Logs\` is a slot, not a
   store — the name is reused for a different session, and backups are deleted mid-session. A
   `.uasset`, a config, a test log and a `_staging` report are files; `GNCharacter.cpp` and
   `DefaultEngine.ini` are **edited sources**, and a line number in them decays exactly as fast as
   a log line. §4.2 of this report is 20 coordinates that were correct on 29.09 and wrong on 30.09.
2. **A citation into a rotating log is a fiction, so the honest form is the pasted line.** Every
   replacement in §2 and §3 of this report carries the text, not just the number, precisely so that
   rotation cannot silently invalidate it.
3. **A document that contradicts itself is a warning about the instrument.** `patrol_measurement.txt`
   says `INCONCLUSIVE` in its own verdict; `level_materials_report.txt` says `no slot verdict` in
   its own verdict line. Both were quoted in README as proof of the opposite. **Read the file's own
   conclusion before citing its data** — that single habit would have caught most of §5.
4. **A phantom string is worse than a missing file, because a search reports `0` and `0` reads as
   a fact.** `both-on-navmesh-but-no-path` appears in `AGENTS.md` §2.4 and `docs/topic/known-false-claims.md`
   as the entire basis of the project's top open item, and it exists nowhere. Sweep 2 found it;
   I re-confirmed it independently across 15 logs. **The three tokens that do exist —
   `cause=ok`, `on-mesh`, `threat_nav=` — say the opposite of what the phantom said.**

---

*Documentation-truth lane, 2026-09-30. Two files written: this one and `README.md`. Every verdict
above carries a command from this session; nothing is inherited from a brief.*
