# Outcome gap map — the 12 project outcomes, current state

**Lane:** READ-ONLY gap analysis. **Date:** 2026-09-29.
**Files written by this lane: exactly one** — this one. No editor, no UBT, no git, no `Config\`.

> **Citation rule obeyed** (`citation_integrity_2026-09-29.md` §4). Every log line below is
> `full-filename.log:LINE` + exact text, read by a command in this session. Anything I could not
> run is `UNVERIFIED` and labelled as such in the sentence, not in a footnote.
>
> **Counts use `[System.IO.File]::ReadAllLines()` / `Select-String`, never
> `Measure-Object -Line`** (the undercount trap, §0 Trap 1).

---

## 0. Five corrections to the brief, found before the audit

These change verdicts, so they come first.

### 0.1 🚨 `GNCutsceneReceiver.cpp` **has compiled.** The brief says it never has.

The brief states: *"a C++ receiver component exists but has never compiled."* **That is stale.**

```
Get-Content Intermediate\Build\Win64\x64\UnrealEditor\Development\GrandpaNight\Module.GrandpaNight.1.cpp
→ #include "E:/GNight/Source/GrandpaNight/GNCutsceneReceiver.cpp"
```

And the most recent build compiled that unity blob:

```
C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt:71
  [2/5] Compile [x64] Module.GrandpaNight.1.cpp
C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt:125
  Result: Succeeded
```
with `Module.GrandpaNight.1.cpp.obj` on disk at **29.09.2026 07:39:20** and
`UnrealEditor-GrandpaNight.dll` at **07:39:25**.

The C2248 error that `Research\eyes_gate_round3_2026-09-29.md:21-24` reports for
`GNCutsceneReceiver.cpp:711` is **fixed**. Anyone re-checking "does the receiver compile" is
re-deriving a closed item.

### 0.2 🚨 The three `CS_*` "cutscene" assets are **SoundWave music beds, not Sequencer sequences.**

The brief says "three cutscenes are scripted but never created". Half right, and the half that
matters is wrong:

```
Get-Content Content\Audio\Music\CS_INTRO_Arrival.uasset (first 8 KB, ASCII) →
  SoundWave, SOUNDGROUP_Music, ESoundAssetCompressionType
```

| Asset | Path | Class read out of the package | Size |
|---|---|---|---|
| `CS_INTRO_Arrival` | `Content\Audio\Music\` | **SoundWave** | 5 120 777 B |
| `CS_MIDPOINT_Discovery` | `Content\Audio\Music\` | **SoundWave** | 4 040 243 B |
| `CS_FINALE_Escape_Dawn` | `Content\Audio\Music\` | **SoundWave** | 8 153 655 B |

They are the three cutscene *music beds*, in the music folder, next to the other 9 music cues.
The `CS_` prefix is the only thing tying them to cutscenes. **There is no cutscene art, no
camera track, no LevelSequence anywhere in the project.**

A full scan of all **294** `.uasset` files for the strings `LevelSequence`, `MovieScene`,
`MetaSound`:

```
MovieScene   4   ← all four are AnimSequences: GN_Grandpa_Anim_GN_Endo_GN_{Idle,Walk,Charge,Grab}
LevelSequence 0
MetaSound      0
```

**Zero LevelSequence assets. Zero MetaSound assets.** Outcome 5's cutscenes and outcome 12's
MetaSounds are both at zero, not partial.

### 0.3 🚨 The material ingest **never ran for real.** The report is a DRY RUN.

The brief says "material ingest is green and reconciles 34 meshes / 42 actor-slots." The
*reconciliation* is green. The *ingest* did not happen.

```
_staging\build\level_materials_report.txt (last lines):
  [0e] SLOT ASSIGNMENT  --  34 meshes, 42 actor-slots
  actor-slots covered by the table: 42 of 42
  PREFLIGHT COMPLETE  --  0 warnings, 0 failures
  DRY RUN COMPLETE  --  0.2 s, nothing written
```

```
level_materials_report.json →
  materials: 0   instances: 0   slots: 0   unfilled: 0   failures: 0   warnings: 0
```

A report with **zero** materials and **zero** instances is a plan, not a result. The word
"COMPLETE" in `PREFLIGHT COMPLETE` refers to the preflight stage, not the ingest.

**However — and this is the mitigating fact — the materials ARE on disk and ARE assigned.** A
string scan of each `.umap` for embedded material names returns:

| Level | `.umap` bytes | distinct `M_` names | distinct `SM_` names |
|---|---|---|---|
| `L_ParkNight` | 191 515 | 16 | 14 |
| `L_FactoryNight` | 342 840 | 85 | 82 |
| `L_TowerNight` | 114 544 | 17 | 17 |
| `L_HomeDawn` | 106 475 | 20 | 20 |

`Content\Art\LevelMats\` holds **18** `M_*.uasset` + 6 `MI_*` + 1 `MPC_*`, all mtime
**29.09.2026 04:53:1x**, and `L_TowerNight`/`L_HomeDawn` reference `M_Tower_*` / `M_Home_*` by
name. So a **later** lane (or an earlier one) did the real assignment; this report file is simply
stale evidence of a dry run. **Verdict on outcome 4 changes to materially better than the brief
implies.** The reconciling report is a *plan*; the `.umap` contents are the *result*.

Three meshes are still missing per the report's own NOTE lines, and the scan confirms two of the
three were since added (`SM_Tower_Ground_W3`, `SM_Tower_ShaftShell_W3`, `SM_Home_Ground_W3` all
exist, mtime **06:53:40**). That gap closed.

### 0.4 The log set rotated again since the citation audit.

`citation_integrity_2026-09-29.md` §1 lists 13 logs, ten of them `…2026.09.28-23.xx` backups. As
of this session:

```
Get-ChildItem Saved\Logs\*.log →
  NightWithGrandpa.log                                              (live, 07:05:49)
  NightWithGrandpa-backup-2026.09.29-02.04.37.log
  NightWithGrandpa-backup-2026.09.29-02.02.59.log
  NightWithGrandpa-backup-2026.09.29-01.57.53.log
  NightWithGrandpa-backup-2026.09.29-01.55.26.log
  NightWithGrandpa-backup-2026.09.29-01.53.46.log
  NightWithGrandpa-backup-2026.09.29-01.51.37.log
  NightWithGrandpa-backup-2026.09.29-01.50.16.log
  NightWithGrandpa-backup-2026.09.29-01.47.07.log
  NightWithGrandpa-backup-2026.09.29-01.45.42.log
  NightWithGrandpa-backup-2026.09.29-01.42.07.log
  NightWithGrandpa_2.log                                    ← 10424 lines, unchanged
  NightWithGrandpa_2-backup-2026.09.25-23.30.09.log
```

**All ten `23.28` backups are gone.** Every `NightWithGrandpa-backup-2026.09.28-23.xx.log:2981`
citation in `BUILD_REPORT.md` and `README.md` is now unopenable, exactly as §3.2 of the citation
audit predicted. `NightWithGrandpa_2.log` is untouched at **10 424 physical lines** — the single
anchor for all gameplay evidence.

### 0.5 The build is green, and the newest evidence is not in `_staging`.

```
_staging\build\wave3_ubt.log:33   →  Result: Succeeded      (29.09 05:27)
C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt:125 →  Result: Succeeded   (29.09 07:39)
Binaries\Win64\UnrealEditor-GrandpaNight.dll                07:39:25
```

`_staging` records the 05:27 build. **UBT's own log records a newer green build at 07:39.** Anyone
reading only `_staging` is a full wave behind.

---

## 1. The 12 verdicts

| # | Outcome | Verdict | The single fact that decides it |
|---|---|---|---|
| 1 | Build exit 0, MSVC /O2 /GL /LTCG full LTO | **NOT STARTED** (build half ✅) | No **game** target has ever been built. `bAllowLTCG=true` is set, but LTCG only runs in Shipping/Test — and no `GrandpaNight.exe` exists anywhere. |
| 2 | D3D12 SM6 + Agility stable under RT; RT/PT/Lumen HW-RT user-selectable; Nanite on | **PARTIAL** | Config and menu enums exist; Agility is engine-side confirmed. **No sustained-RT in-editor evidence exists, and no PIE log line for any RT setting.** |
| 3 | NVIDIA stack in menu | **DONE** | Confirmed by brief and consistent with `DefaultEngine.ini:495/500/502/577/578`. Do not re-audit. |
| 4 | Four playable levels, no greybox | **PARTIAL** | All four exist and carry real geometry + 138 material assignments. **Zero PIE has ever run on Tower or Home.** |
| 5 | PIE loop verified end to end | **PARTIAL (thin)** | One PIE session exists, on `L_ParkNight` only, 28.09. Threat AI did not move. Chases both timed out. No cutscenes. No menu. |
| 6 | 44 voice lines RU/EN + subtitles + language switch | **NOT STARTED as an in-engine result** | 88 wavs and a manifest exist on disk. **No voice line has ever been observed playing in any log.** |
| 7 | Grandpa: emissive eyes pixel-verified; navmesh; walk/charge/grab in PIE; mouth design | **NOT STARTED** (see §3) | Only Idle ever played. Navmesh never traversed. **"Pixel-verified eyes" has no capture behind it — see §3.1.** |
| 8 | HDR nits calibration screen + SDR fallback | **PARTIAL** | `GNNitCalibration.cpp` implements 16 entry points including `CommitSDRValues()`. **Compiles. Never run. Never seen.** |
| 9 | Chaos Cloth hood/cloak, tattered, sim-in-frame | **NOT STARTED** | `GN_Cloth.uasset` exists (13 797 B) but plugins were added hours ago and there is no cloth run artifact. |
| 10 | AAA detail pass incl. whisper jaw interior reveal | **NOT STARTED** | No material named for a mouth interior exists in any of the 294 assets. |
| 11 | GDD + README: setup, controls, provenance | **PARTIAL** | Both exist and are large. README is 192 630 B and was edited at 06:59 today, but it is a status report carrying retracted claims. |
| 12 | Audio: MetaSounds, 7.1.4, reverb zones, rain/wind | **PARTIAL** | **Zero MetaSound assets.** 9 reverb assets exist. 7.1.4 is physically impossible on this hardware. |

**Tally: 1 DONE · 7 PARTIAL · 4 NOT STARTED.**

---

## 2. Per-outcome evidence

### Outcome 1 — Build /O2 /GL /LTCG full LTO — **NOT STARTED**

**What is true.** The module compiles and links. Verified twice this session:

```
_staging\build\wave3_ubt.log:33
  Result: Succeeded
C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt:41
  Building UnrealEditor - GrandpaNightEditor - Win64 - Development
C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt:125
  Result: Succeeded
```

**What is false.** The outcome says *"/O2 /GL /LTCG full LTO"*. Every build in this project's
history is `GrandpaNightEditor Win64 **Development**` — an unoptimized editor target.

```
Get-ChildItem E:\GNight -Recurse -Include "GrandpaNight.exe","GrandpaNight-Win64*.exe"
  → (no results)
Get-ChildItem E:\GNight\Intermediate\Build\Win64 -Directory
  → GrandpaNightEditor, UnrealEditor, x64          ← no "GrandpaNight" game-target dir
Get-ChildItem E:\GNight\Binaries\Win64
  → GrandpaNightEditor.target, UnrealEditor-GrandpaNight.{dll,pdb}, .modules   ← editor only
Select-String -Path _staging\build\*.log -Pattern "GrandpaNight Win64|Shipping|LTCG|WholeProgramOpt"
  → 0 hits
```

`Source\GrandpaNight\..\GrandpaNight.Target.cs:11` sets `bAllowLTCG = true`. **That is
permission, not proof.** In UE, `bAllowLTCG` only takes effect when the configuration enables
LTCG, which is Shipping/Test — never Development. No `Shipping` string appears in any build log.
`BUILD_REPORT.md` is 281 025 B and was written at 07:03 today, so it is *current*; it is simply
current about a Development build.

**Gap:** one command. `RunUAT BuildCookRun -target=GrandpaNight Win64 Shipping`. It has never been
run.

### Outcome 2 — D3D12 SM6 + Agility, RT/PT/Lumen-HW-RT selectability, Nanite — **PARTIAL**

**Proven.** Agility SDK and SM6 are real, from an actual boot log:

```
Saved\Logs\NightWithGrandpa_2-backup-2026.09.25-23.30.09.log:547
  LogRHI: Using Highest Feature Level of D3D12: SM6
Saved\Logs\NightWithGrandpa_2-backup-2026.09.25-23.30.09.log:552
  LogD3D12RHI: Found D3D12 adapter 0: NVIDIA GeForce RTX 3070 (VendorId: 10de, DeviceId: 2488, …
Saved\Logs\NightWithGrandpa_2-backup-2026.09.25-23.30.09.log:561
  LogD3D12RHI: DirectX Agility SDK runtime found.
```

That is the 25.09 log — the oldest surviving one. **It is the only Agility evidence in the tree.**

Config is authored and Nanite/RT are on:

```
Config\DefaultEngine.ini:14   DefaultGraphicsRHI=DefaultGraphicsRHI_DX12
Config\DefaultEngine.ini:17   +D3D12TargetedShaderFormats=PCD3D_SM6
Config\DefaultEngine.ini:21   RayTracingMode=Full
Config\DefaultEngine.ini:232  r.RayTracing=True
Config\DefaultEngine.ini:243  r.Nanite.ProjectEnabled=True
```

The menu surface exists as enums — `GNGameUserSettings.h:43` `EGN_GIMode`, `:55` `EGN_Reflections`,
`:147` `EGN_Shadows`, `:127` `EGN_AAMode`. GI, shadows **and** reflections each have a
dedicated enum, which is what the outcome asks for structurally.

**What is missing.** "Stable in-editor under sustained RT" is a *stability* claim. There is no
log line anywhere proving sustained RT, and **no PIE session since 28.09** to produce one:

```
Select-String Saved\Logs\*.log -Pattern "PIE: Created PIE world"
  → NightWithGrandpa_2.log:3250   (ONE hit, 28.09 10:22, L_ParkNight only)
```

Also note `DefaultEngine.ini:240` and `:407` both set `r.PathTracing=False` with the comment
*"Path tracing stays OFF: the game is Lumen-lit, not path-traced."* The outcome asks for Path
Tracing to be **user-selectable**. The code can write the cvar; the shipped default is off and it
has never been toggled at runtime.

### Outcome 3 — NVIDIA stack — **DONE** *(pre-verified; not re-derived)*

Consistent with the brief and with `Config\DefaultEngine.ini`:
`:495 r.NGX.DLSS.Preset=12` (L), `:500 r.NGX.DLSSRR.Preset=6` (F),
`:502 r.NGX.DLSS.DenoiserMode=1` (DLSSRR), `:577 t.Streamline.Reflex.Enable=1`,
`:578 t.Streamline.Reflex.Mode=1`, `:536-543` Streamline DLSS-G with FG correctly gated
(`DefaultEngine.ini:544-547` records `DynamicMultiFrameGeneration` is RTX 50 only). **Closed.**

### Outcome 4 — Four levels, no greybox — **PARTIAL**

All four exist, all four are non-trivial:

```
Content\GrandpaNight\Maps\
  L_ParkNight.umap      191 515 B   29.09 06:50:10
  L_FactoryNight.umap   342 840 B   29.09 06:50:10
  L_TowerNight.umap     114 544 B   29.09 06:53:42
  L_HomeDawn.umap       106 475 B   29.09 06:53:41
```

With 138 distinct material references and 133 distinct mesh references across the four (§0.3
table). `Content\Art\Tower\` holds 15 meshes, `Content\Art\Home\` holds 19. These are not
greyboxes.

**The gap is verification, not construction.** `L_TowerNight` and `L_HomeDawn` were last saved at
**06:53** today. The only PIE run in the entire project was on `L_ParkNight` on 28.09:

```
Saved\Logs\NightWithGrandpa_2.log:3250
  LogPlayLevel: PIE: Created PIE world by copying editor world from
  /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight to …UEDPIE_0_L_ParkNight… (0.017879s)
```

**Three of the four levels have never been played.**

### Outcome 5 — PIE loop — **PARTIAL, and thinner than it looks**

The one PIE session is real and I have read all 30 of its `[GNLog]` lines. Here is the honest
scorecard, item by item:

| Sub-item | Evidence | Verdict |
|---|---|---|
| Timer to dawn | `_2.log:3332/3337/3339/3344/3361/3372` — hours 1→6.004 | ✅ works |
| Win | `_2.log:3373` `night survived state=Win trigger=dawn_timer … event=OnNightSurvived` | ✅ works |
| 2 chases with stamina | `_2.log:3333` + `:3340` start; `:3335` + `:3342` end, `stamina=6.00/6.00` / `8.00/8.00` | ⚠️ fire, both time out |
| Listen/peek/flashlight-battery | bound in `GNCharacter.cpp:182-183, 198-199`; battery init `:243` | ❓ compiled, never exercised in a log |
| Threat AI approaches | `_2.log:3335` `threat=(0,0,96)` and `:3342` `threat=(0,0,96)` | ❌ **never moved** |
| Jumpscare / death | `GrandpaNightGameMode.cpp:542 TickJumpscare`, `:560 CommitDeath` | ❓ code only, no log line |
| Lose path | `GrandpaNightGameMode.cpp:38/41` enum states | ❓ code only |
| Main menu / pause / settings | **no UMG widget assets exist** | ❌ **nothing** |
| 3 Sequencer cutscenes | **0 LevelSequence assets** (§0.2) | ❌ **nothing** |

Two lines carry the most weight, quoted exactly:

```
Saved\Logs\NightWithGrandpa_2.log:3335
  [GNLog] chase end beat=CHASE_1_YardSprint outcome=Timeout elapsed=20.00s of 20.0s
  player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander
  outOfContact=0.00s stamina=6.00/6.00 gate=0
Saved\Logs\NightWithGrandpa_2.log:3342
  [GNLog] chase end beat=CHASE_2_TowerClimb outcome=Timeout elapsed=26.00s of 26.0s
  player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander
  outOfContact=0.00s stamina=8.00/8.00 gate=0
```

The player's coordinates are byte-identical across 206 seconds. **The game ran; the antagonist
did not.** That single fact is why outcomes 5 and 7 both fail, and it is the project's centre of
gravity.

**The menu finding is hard.** A scan of all 294 `.uasset` files for
`WBP|Widget|Menu|Pause|HUD|Settings` returns only two hits, both audio:

```
Content\Audio\Music\MUS_Menu_Title.uasset
Content\Audio_Lossy\Music\MUS_Menu_Title.uasset
```

A menu *track* exists. A menu *screen* does not. `GNUIStatics.cpp` contains **zero**
`CreateWidget` calls and zero `SetInputMode` calls — there is no UI to open. **The outcome's
"main menu + pause + settings" clause is at literal zero.**

### Outcome 6 — 44 voice lines — **NOT STARTED as an in-engine result**

**On disk:** `Audio\Voice\` holds **88** `.wav` (44 × RU/EN), 7 `.json`, 4 `.srt`.
The enum and mapping are real:

```
Source\GrandpaNight\GNVoiceSubsystem.h:57  enum class EGNVoiceLineId : uint8
  → 10 Ignat + 8 Grandpa + 4 Grandma = 22 ids
Source\GrandpaNight\GNVoiceSubsystem.cpp  VoiceIdToKey → 22 cases
```

**22 ids × 2 languages = 44 lines.** That reconciles.

**But:**

```
Get-ChildItem Content\Audio -Recurse -Directory →
  Attenuation 4, Music 12, Reverb 9, SFX 49      ← no Voice folder, 0 voice .uasset
```

The subsystem streams from `Audio/Voice/` at runtime via `USoundWaveProcedural`
(`GNVoiceSubsystem.cpp:2, 491, 569`) and reads `Audio/Voice/subtitles.json` (`:328`). That design
means **a packaged build would ship no voice at all** — the files live outside `Content/`. Whether
that is acceptable for a friends-distribution beta is the owner's call, not this lane's, but it
must be said plainly: there is no cook-safe voice path today.

**And the decisive gap:** there is no log line anywhere in which a voice line plays.

```
Select-String Saved\Logs\*.log -Pattern "\[GNLog\]" | Group-Object Filename
  → NightWithGrandpa_2.log : 30      (all other 12 files: 0)
```

The one voice-related line in the entire evidence base is:

```
Saved\Logs\NightWithGrandpa_2.log:3312
  LogGNLog: [GNLog] voice subtitle widget added to viewport
```

The widget mounted. **No line was ever requested, played, or subtitled.**

### Outcome 7 — Grandpa — **NOT STARTED.** See §3 for the eyes.

Animations exist as four AnimSequences and one demonstrably played:

```
Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_{Idle,Walk,Charge,Grab}.uasset
Saved\Logs\NightWithGrandpa_2.log:3303
  [GNLog] threat anim resolve state=Wander seq=GN_Grandpa_Anim_GN_Endo_GN_Idle looping=1
Saved\Logs\NightWithGrandpa_2.log:3304
  [GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1
  live='GN_Grandpa_Anim_GN_Endo_GN_Idle'
```

**Walk, Charge and Grab have never been selected**, because only `Wander` was ever entered
(`:3302 threat state -> Wander`). One state of four.

**Navmesh: the 44/192 authoring is done and must not be reopened.**

```
Saved\Logs\NightWithGrandpa_2.log:2941
  LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class
  /Script/NavigationSystem.RecastNavMesh agent radius 44.0.
Config\DefaultEngine.ini:798
  +SupportedAgents=(Name="Default",…,AgentRadius=44.000000,AgentHeight=192.000000,…)
```

**But movement is still broken, and the sub-cause is still `UNVERIFIED`:**

```
Saved\Logs\NightWithGrandpa_2.log:3402
  LogCrowdFollowing: Warning: Unable to find RecastNavMesh instance while trying to create
  UCrowdManager instance
```

```
Select-String Saved\Logs\*.log -Pattern "nav projection"  → 0
Select-String Saved\Logs\*.log -Pattern "snap_radius"    → 0
Select-String Saved\Logs\*.log -Pattern "rungs="          → 0
```

The `GNThreat.cpp` +306 lines of nav-failure logging that would diagnose this **are not in any
binary that has run.** `Research\eyes_gate_round3_2026-09-29.md:60-62` states this correctly and
I confirm it: the last PIE ran 28.09; the logging landed 29.09 05:32. **No instrumented PIE run has
happened since the instrument was added.** That is the single cheapest diagnostic available to
this project and it has not been taken.

**Mouth design:** a scan of all 294 `.uasset` for a mouth/jaw/interior material returns nothing.
`GNThreat.h:3` describes *"old, wet eyes"* in a comment. There is no mouth geometry, no interior
material, no closed-at-rest state anywhere on disk.

### Outcome 8 — HDR calibration — **PARTIAL**

The implementation is real and substantial. `GNNitCalibration.cpp` exports 16 engine-facing entry
points:

```
BeginCalibration():802   MeasurePatchNits(FVector2D, FVector2D):1001
SetWorkingPaperWhiteNits(float):968   SetWorkingPeakNits(int32):989
SubmitManualNits(float):1113   CommitSDRValues():1167
ApplyCalibrationAndClose():1178   QueryDisplayPeakNitsCeiling():724
IsHDRAvailable():648   IsReadBackAvailable():719   AdvanceToNextStep():1129
```

`GNGameUserSettings.h:379` `EGN_HDRCalibStep` with `:384` `PaperWhite` and `:386` `MeasuredPeak`
gives the outcome its two required stops. `GNNitCalibration.cpp:1001` does a real framebuffer
read-back through the HDR screenshot path, and `GrandpaNight.Build.cs` adds `Slate`, `SlateCore`,
`RenderCore`, `RHI` specifically so those symbols link.

**Both halves of the outcome — the screen and the SDR fallback — have the code. Neither has been
run once.** There is no log line, no screenshot, no user report. The brief's note that both
attached panels report HDR unsupported is consistent with `GNGameUserSettings.h:704-714`, which
documents that the engine's `SupportsHDRDisplayOutput()` returns TRUE on Windows regardless of
the actual panel. **So "unavailable" here is a property of the machine, not a defect in the code —
but it also means the screen cannot be validated on this hardware at all.**

### Outcome 9 — Chaos Cloth — **NOT STARTED**

The `.uproject` has three plugins, and I am quoting the file:

```json
{ "Name": "ChaosClothAsset",             "Enabled": true },
{ "Name": "ChaosClothAssetDataflowNodes","Enabled": true },
{ "Name": "ChaosClothAssetEditorCore",  "Enabled": true }
```

A cloth asset exists:

```
Content\GN_Character\GN_Cloth.uasset   13 797 B   26.09.2026 19:26:31
  package strings → GN_Cloth, GN_ClothEditorOnlyData, MSM_Cloth
  → referenced by GN_Grandpa.uasset and GN_Grandpa_v43.uasset
```

Textures exist (`T_GNCloth_{BaseColor,BaseColor_Dark,Normal,ORM}.uasset`).

**But the plugins were enabled at ~07:00 today** (`.uproject` mtime) and the cloth asset is from
**26.09** — four days older than the plugins that can load it. A search for any run artifact:

```
_staging\**\*setup_cloak_cloth*  →  no .log/.txt/.json/.md output exists
```

**No cloth has ever been simulated.** Nothing about tattering, and nothing about the "sim only in
frame" requirement. `GNThreat.cpp:438-448` is a block of `UNVERIFIED` comments reasoning about
whether Chaos Cloth will collide with the threat's physics body — **written before the plugins
existed.** That comment is now testable for the first time, and nobody has tested it.

### Outcome 10 — AAA detail pass / whisper jaw interior — **NOT STARTED**

No material, texture, or mesh in the 294-asset set corresponds to a mouth, jaw, throat, or oral
interior. `M_Home_Curtain_PLACEHOLDER` is the only asset in the project whose name admits it is a
placeholder, and its own report note says so:

```
level_materials_report.json → notes
  "M_SM_Home_Curtain is served by M_Home_Curtain_PLACEHOLDER and is FLAGGED as a
   placeholder, not fabric. Re-run with --allow-fabric for the real Fabric031 2K."
```

A **placeholder shipping in content** also violates `AGENTS.md` §2.6 (*"No greyboxes, no TODO
stubs"*). Flagging it here so the next art lane picks it up.

### Outcome 11 — GDD + README — **PARTIAL**

```
GDD.md          32 701 B   28.09 08:21
README.md      192 630 B   29.09 06:59
AUDIO_SOURCES.md 129 512 B  26.09
```

All three exist. GDD has 12 sections (§1 core loop → §12 chases). README has a build section at
`:531`, controls at `:562`, hardware limits at `:647-723`, audio at `:742`.

**Two honest problems.** First, `AUDIO_SOURCES.md` is from **26.09** — three days stale, and the
audio set has changed since (49 SFX + 12 music imported, `Audio_Lossy` mirror added). Second, and
more serious: this lane's own §0.4 found that README carries citations to
`NightWithGrandpa-backup-2026.09.28-23.xx.log` — **all ten of those files no longer exist.** README
also carries the `snap_radius` fabrication at `:91` and `:376`, which the citation audit already
struck elsewhere but which the README correction lane has not yet reached. **README is not yet
citable on its own terms.**

### Outcome 12 — Audio — **PARTIAL**

**What is proven at runtime** (the one PIE session):

```
Saved\Logs\NightWithGrandpa_2.log:3252
  [GNLog] director up: registry=61 clips (generated=49 music=12), footstep variants=18 over
  3 surfaces, one-shot pool=12, beds=3, spatial=1, path=E:/GNight/
Saved\Logs\NightWithGrandpa_2.log:3308
  [GNLog] loaded E:/GNight/Audio/Generated/Park_Ambience.wav: 1 ch, 48000 Hz, 12.00 s, 1125 KB,
  source 16-bit -> 16-bit (looped)
Saved\Logs\NightWithGrandpa_2.log:3309
  [GNLog] loaded E:/GNight/Audio/Generated/Wind_Bed_Low.wav: 1 ch, 48000 Hz, 12.00 s, 1125 KB,
  source 16-bit -> 16-bit (looped)
Saved\Logs\NightWithGrandpa_2.log:3311
  [GNLog] MIXER state=EGNThreatAudioState::Wander xfade=0
  beds=[rain:Park_Ambience@-6.0dB][wind:Wind_Bed_Low@-9.0dB][room:silent] retiring=0
  retiring_beds= [music:silent] pool=0/12 cached=2/2.20MB spatial=1 ear=0 listener=None
  step_gate=0.00s
```

Rain bed ✅, wind bed ✅, director up ✅, 61 clips registered ✅.

**What failed, seven times:**

```
Select-String Saved\Logs\NightWithGrandpa_2.log -Pattern "BEAT"  → 9 lines, 7 of them warnings
  :3331 :3336 :3338 :3343 :3360 :3371 :3374
  [GNLog] Warning: [GNLog] BEAT HourMark gdd=GDD.md:49 skipped reason=no-UGNAudioDirector
  [GNLog] Warning: [GNLog] BEAT ChaseOneStart gdd=GDD.md:173 skipped reason=no-UGNAudioDirector
  [GNLog] Warning: [GNLog] BEAT ChaseTwoStart gdd=GDD.md:174 skipped reason=no-UGNAudioDirector
  [GNLog] Warning: [GNLog] BEAT DawnWin gdd=GDD.md:53 skipped reason=no-UGNAudioDirector
```

**Every gameplay beat in the entire night played no audio.** Stingers and stingers-adjacent cues
were all skipped. Note the tension with `:3252` — the director *did* come up and report 61 clips,
yet the beat dispatcher could not find it. That is a **wiring bug, not a missing-asset problem**,
and it is arguably the cheapest high-value fix in the project: seven skipped beats in one
six-minute session.

**MetaSounds: zero.** Full scan, §0.2. `setup_metasound.py` exists (46 108 B, 29.09 06:39) with
**no run artifact**. The whole MetaSounds half of this outcome is unstarted.

**7.1.4:** `AGENTS.md` §4 records `SPEAKER_Count = 8` with no height speakers. Eight channels
cannot carry a 12-channel bed. **This outcome clause is physically impossible on the current
hardware** and should be re-scoped to 7.1 or documented as a hardware-gated exclusion, not
attempted.

**Reverb zones:** 9 assets in `Content\Audio\Reverb\`, and `author_audio_zones.py` (152 215 B,
07:33 today) has **no run artifact**. Unverified.

---

## 3. Thin-evidence claims — completed on assertion, not measurement

### 3.1 🚩🚩 Outcome 7's "pixel-verified emissive eyes" — **the worst claim in the project**

`BUILD_REPORT.md:406` reads, in full:

> **Status: DONE, flicker proven, pixel-verified in PIE.** Closed 2026-09-26 ~10:05.

**There is no capture behind this sentence.** What I could find:

- ~30 eye-named PNGs across `_staging\shots\` and `Saved\shots\`, spanning 26.09 → 29.09.
- **No report, JSON, measurement, or analysis artifact of any kind** that evaluates them.
- Four prior research notes, and **every single one is a failure or a negative result**:
  - `Research\emissive_eyes_rootcause_2026-09-29.md`
  - `Research\eyes_rootcause_2026-09-28.md`
  - `Research\eyes_gate_2026-09-28.md`
  - `Research\eyes_gate_capture_method_2026-09-29.md`
  - `Research\eyes_gate_materials_2026-09-29.md`
  - `Research\eyes_gate_round3_2026-09-29.md` — which opens, at `:6-8`:

    > **THE GATE DID NOT RUN.** Zero frames were captured. Section 6 states exactly why, with
    > the measured evidence. Nothing in this report claims a visual verdict, because no
    > visual evidence was produced. **That is deliberate.**

- `capture_eyes_gate.py` (90 638 B, 29.09 06:50) has **no output artifact**.

Meanwhile the negative evidence is strong and consistent:

```
Select-String Source\GrandpaNight\*.cpp,*.h -Pattern "Emissive|Eye|Iris|Pupil"
  → 14 hits, ALL of them either the English word in a prose comment or an unrelated
    identifier (Foot_eye, LookAt, by eye, LevelEyeHeight). ZERO material-slot writes.
```

**No C++ code assigns an emissive material to an eye.** And the exposure rule
(`AGENTS.md` §3 item 4) invalidates single-frame screenshots anyway — `Research\CAPTURE_EXPOSURE_ARTIFACT.md`
established that a one-frame capture of a dark scene reads as pure black, so even a real
screenshot could not have established "emissive eyes verified" without a lit-control comparison.

**Verdict: the `BUILD_REPORT.md:406` line is unsupported and should be struck.** The claim has
survived at least three sessions on the strength of ~30 PNGs nobody analysed. This is precisely
the failure class `citation_integrity_2026-09-29.md` §3.6 identified in
`gnterminal_failures_2026-09-29.md` — a document whose *conclusions*, not just its citations, are
unbacked.

### 3.2 `gnterminal_failures_2026-09-29.md` — still has no evidence base

Re-verified this session, and it has not improved:

```
Select-String Saved\Logs\*.log -Pattern "GNTerminal"                   → 0
Select-String Saved\Logs\*.log -Pattern "Test Completed"                → 0
Select-String Saved\Logs\*.log -Pattern "Test Completed. Result={Fail}" → 0
```

Three test files exist in `Source\GrandpaNight\Tests\` and `GNTerminalStateTests.cpp.obj` exists
(8 720 843 B, 29.09 03:37:10) — **so the tests compile.** Whether they pass is unknown and
unknowable from the logs. The note's "13 failures" and "no fixture-side fix" remain unsupported.
Its negative claim about the codebase would suppress real work if believed. **Strike or mark
`UNVERIFIED`.**

### 3.3 "Outcome 3 is DONE" — accepted, but the *evidence* is thinner than the verdict

I did not re-derive it, per instructions. One flag for the record: the `t.Streamline.Reflex.*`
claim rests on `DefaultEngine.ini` values and a comment block, not on a log line I can produce.
The DLSS-SR/RR half *is* log-backed elsewhere in the tree. **The verdict stands; the Reflex half
of its evidence is config-level only.**

### 3.4 "Navmesh 44/192 is done, do not redo it" — **confirmed, do not reopen**

`NightWithGrandpa_2.log:2941` and `DefaultEngine.ini:798`, both quoted in full above. Twelve
`agent radius` hits across the current log set. This is the best-evidenced claim in the project.
**Closed.**

### 3.5 "Material ingest is green" — **the reconciliation is green, the run was dry.** §0.3.

The `.umap` scan shows materials *are* assigned, so the outcome is fine — but the report file
cited as proof says `DRY RUN COMPLETE` and `materials: 0`. **Do not cite that report.**

### 3.6 "HDR plumbing implemented, calibration UNVERIFIED" — **accurate.** Outcome 8 stands as
PARTIAL and the two-panel limitation is a machine fact, not a code defect.

---

## 4. Critical path

Ordered by *unblocks per unit of effort*, not by outcome number. Six steps.

### Step 1 — ONE PIE run with the current binary. Unblocks 5, 7, and the whole diagnosis.

This is first because it is the cheapest action in the entire project and it converts five
`❓ code only` rows into measurements.

The current `UnrealEditor-GrandpaNight.dll` (07:39:25) contains `GNThreat.cpp`'s nav-failure
logging for the **first time in its history** — those +306 lines landed 05:32 and no PIE has run
since. One PIE session on `L_ParkNight` yields, from a single log file:

- whether the nav projection now succeeds or emits `rungs=`,
- whether Walk/Charge/Grab ever play,
- whether voice lines play and subtitle,
- whether jumpscare/lose fire,
- whether the seven `no-UGNAudioDirector` beats still skip.

**Do not skip it in favour of new features.** It costs one editor session and it is the only way
to stop guessing about the project's central defect.

### Step 2 — Fix the navmesh traversal. Blocks outcomes 5 and 7 outright.

`threat=(0,0,96)` in both chases, with the player stationary 2 970 cm away for 206 seconds. Until
Grandpa moves, the game is a walking simulator with a timer, and no amount of art or audio changes
that. The instrument from Step 1 tells you which of three causes it is: agent mismatch, missing
`NavMeshBoundsVolume` over the playable area, or the `UCrowdManager` warning at `:3402`.

**This is the single biggest blocker in the project.** Everything else is polish on a game whose
antagonist does not function.

### Step 3 — Build the main menu, pause, and settings screen. Blocks outcome 5's UI clause.

Currently at **literal zero**: no UMG widget assets exist, `GNUIStatics.cpp` has no
`CreateWidget` call. The C++ settings surface underneath is already substantial
(`EGN_GIMode`, `EGN_Reflections`, `EGN_Shadows`, `EGN_AAMode`, `EGN_QualityTier`,
`EGN_FrameGenMode`, `EGN_AudioQuality`, `EGN_HDRCalibStep` — all in `GNGameUserSettings.h`).
**The data layer is done and the presentation layer does not exist.** That is an unusually cheap
outcome to close and it is what makes the project a *game* rather than a tech demo.

### Step 4 — Create the three LevelSequences. Blocks outcome 5's cutscene clause.

Sequencer event authoring is possible in 5.8 (the engine-limitation belief is correctly
retracted), the `GNCutsceneReceiver` now **compiles** (§0.1), and the three music beds already
exist and are imported. The assets are simply not authored.

Cost is bounded: three sequences, one receiver, three music cues already in place.

### Step 5 — Widen the settings surface to GI + shadows + reflections, and add PIE runs on
`L_TowerNight` and `L_HomeDawn`. Blocks outcome 2's verification and outcome 4's playability.

The enums exist; what is missing is a run that proves the cvar writes land at runtime — the
precedence trap that `GNGameUserSettings.cpp:170-196` documents at length is precisely the kind of
thing that looks fine in source and silently does nothing. Two extra PIE sessions on the two
unplayed levels cover it.

### Step 6 — Build ONE optimized Game target. Blocks outcome 1 in its entirety.

`RunUAT BuildCookRun -target=GrandpaNight Win64 Shipping`. This is a single command that has
never been run, and until it is, the /O2 /GL /LTCG clause cannot be honestly marked even
partially. It will also surface the packaging consequence of §4-note: **voice lives in
`Audio\Voice\`, outside `Content\`, and will not cook.**

### Explicitly NOT on the critical path

- **Chaos Cloth (9).** Real work, but the plugins were enabled hours ago and need a restart plus
  a first-ever run. Not blocking anything.
- **MetaSounds (12).** No asset exists; a real authoring pass, not a wiring fix.
- **Jumpscare/death/lose (5).** Code exists at `GrandpaNightGameMode.cpp:542-560`. Step 1's PIE
  run tells you whether it already works before anyone writes anything.
- **Whisper jaw interior (10).** Blocked on a modelling/texture pass nobody has started.
- **Agility SDK verification (2).** Confirmed present at boot
  (`…23.30.09.log:561`); the missing part is *sustained-RT stability*, which needs a long PIE
  session, not new work.

---

## 5. Readiness judgement

**Is this a playable beta? No — but it is a beta's skeleton with its two organs missing, not a
prototype.** The engine runs, the C++ compiles and links, four real levels exist with 138
material assignments, 61 audio clips register, the dawn timer ticks to six and fires a win event,
and chases arm with a working stamina economy. Everything structural that was built was built
competently.

**The single biggest thing standing between here and a beta is that the antagonist does not
function: `threat=(0,0,96)` at `NightWithGrandpa_2.log:3335` and `:3342` means Grandpa has never
moved off spawn in any recorded session, and the diagnostic instrumentation written to explain
why has never been run.** Close behind, and cheaper: there is no main menu at all — not a rough
one, not a placeholder, zero widget assets — so there is no way to start the game, and no way to
reach the settings surface that outcome 3 spent a wave perfecting.

---

*Read-only lane. Exactly one file written: this one. Every verdict above is reproducible with the
commands shown inline; anything I could not run is marked `UNVERIFIED` in the sentence.*
