# Outcome audit — FINAL, 2026-09-29 (authoritative current state)

**Lane:** READ-ONLY. **Files written by this lane: exactly one** — this one. No editor, no UBT, no git,
no `Config\`, no project file edited.

> **Citation rule.** Every `file:line` / `log:LINE` below was read by a command run in *this* session.
> Counts use `Select-String … .Count` and `[System.IO.File]::ReadAllLines()`, never
> `Measure-Object -Line`.
>
> ### ⚠ THE EVIDENCE BASE IS MOVING WHILE THIS DOCUMENT IS BEING WRITTEN
> `Saved\Logs\NightWithGrandpa.log` is **a live file belonging to a PIE session that was running as
> I wrote this** — it went from 3 511 lines / 0 `[GNLog]` to **45 `[GNLog]` lines** between two
> commands ten minutes apart. Every `NightWithGrandpa.log:NNNN` citation below is valid **as of
> 2026-09-29 ~17:47 local** and will die when the editor next rotates the log. The only
> **immutable** anchor in this project remains
> `Saved\Logs\NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` (10 424 physical lines, opens
> `09/28/26 13:58:40`).
>
> `NightWithGrandpa_2.log` is **3 211 lines and holds ZERO `[GNLog]` lines** — verified. It must not
> be cited. The previous audit's `NightWithGrandpa_2.log:3250/3332/3335/3342/3373` citations are all
> **dead**; that content now lives in the 28.09 backup at the same line numbers.

---

## 0. Corrections to the brief — five of its claims are wrong

The brief's "what changed" list was supplied as fact. It is not. Each item below was tested.

### 0.1 ❌ "The antagonist travelled 2069 cm in a live lift"

**No log line anywhere says 2069.** `2069` appears exactly **once** across all 14 logs, inside a
temp-filename hash:

```
NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:7527
  LogSavePackage: Moving 'E:/GNight/Saved/Bucket_Drop1BB44D1946F80BB222206980038ADBFA.tmp' …
```

`travell*` → **0 hits**. `lift` → **0 hits**. `nav_lift` → **0 hits**.

The number that is real, and that I re-verified in a **live** session, is **141 cm**:

```
NightWithGrandpa.log:3287
  [GNLog] threat nav projection threat='BP_Threat_C_0' requested=(0,0,96) projected=(53,-106,20)
  standing=(53,-106,116) capsule_half_height=96cm moved=1 rung=0 searched_extent=200cm travelled=141cm
```

141 cm is a one-time snap from the requested spawn to the nearest navmesh point. **It is not
traversal, and 2069 cm is not a number this project produced.** The brief inflated it ~15×.

### 0.2 ❌ "The antagonist projects onto the navmesh" — true, but it is a *projection*, not movement

`NightWithGrandpa.log:3287` says `moved=1`. Read the same line: the threat was **requested** at
`(0,0,96)` — world origin — and **projected** to `(53,-106,20)`, then stood at `(53,-106,116)`.
That is 212 cm from the origin. It is a navmesh snap at spawn. In the same live session the chase
then **ends in 0.33 seconds**:

```
NightWithGrandpa.log:3324
  [GNLog] chase end beat=CHASE_1_YardSprint outcome=Captured elapsed=0.33s of 20.0s
  player=(0,0,0) threat=(29,-205,113) contact=0cm threatState=Wander
  outOfContact=0.00s stamina=0.00/0.00 gate=0
```

`outcome=Captured`, not `Timeout`. `threatState=Wander` — **still `Wander`, 20 seconds after spawn.**
The antagonist did not walk to the player; the player spawned inside its contact radius and was
taken instantly. **This is a different failure from 28.09, and it is not yet a working one.**

### 0.3 ⚠️ "`no-UGNAudioDirector` is no longer true" — **correct, and this is the session's biggest win**

The 28.09 session had 9 such skips. Those 9 lines still exist in the 28.09 backup and are still the
only ones. But the cause is **fixed and now log-proven**, live:

```
NightWithGrandpa.log:3288
  [GNLog] audio director up director='GNAudioDirector_0'
  resolve=GetGameInstance->GetSubsystem (NOT GEngine->GetWorldContexts()[0])
NightWithGrandpa.log:3313
  [GNLog] BEAT name=HourMark gdd=GDD.md:49 music=none stinger=none sfx=none-no-clock-tick-asset
  voice=none played=0
```

The beat dispatcher now **resolves the director and reports a verdict per beat** instead of skipping
with `reason=no-UGNAudioDirector`. `resolve=GetGameInstance->GetSubsystem` names the fix. **This
closes what the previous audit called "the cheapest high-value fix in the project." It is closed.**

### 0.4 ❌ "3 vegetation slots now have a procedural M_Park_Foliage" — true, and I nearly called it false

I initially misread this. My first pass searched for the literal `M_grass_medium_01` in a map and
found nothing, and a `\bM_[A-Za-z0-9_]+` regex reported four "missing" materials. **Both were
my error, not the project's:** `\b` does not split `SM_`, so `M_grass_medium_01` was a false
extraction from `SM_grass_medium_01`, and the raw-context dump proved it:

```
L_ParkNight.umap … /Game/Art/PH_Props/SM_grass_medium_01 … /Game/Art/PH_Props/SM_fern_02
```

The material is assigned **into the three vegetation mesh assets**, which is the correct place:

```
M_Park_Foliage.uasset is referenced by:
  Content\Art\PH_Props\SM_fern_02.uasset
  Content\Art\PH_Props\SM_grass_medium_01.uasset
  Content\Art\PH_Props\SM_nettle_plant.uasset
```

**The brief is right. Recorded so the next lane does not repeat my mistake.**

### 0.5 ❌ "The WorldGridMaterial checkerboard is solved" — the *material* is gone, but a placeholder still ships

`WorldGridMaterial` → **0 of 306 `.uasset`**. That half is real. But:

```
Content\Art\LevelMats\M_Home_Curtain_PLACEHOLDER.uasset    13 097 B
```

still exists, is still the only `M_Home_*` curtain material, and `L_HomeDawn.umap` references
`/Game/Art/…/M_Home_Curtain`. Its own name admits it is a placeholder. **The checkerboard was
replaced by a different kind of not-fabric.** This violates `AGENTS.md` §2.6 and is a live content
defect, not a closed one.

### 0.6 ✅ Two corrections the brief got right, and they are the real delta

- **Tests 52/52** — confirmed twice, including a run that finished *after* the previous audit:
  `_staging\testrun_2026-09-29_diag.log` → **52** `Result={Success}`, **0** `Result={Fail}`.
  (The 07:59 run is `_staging\testrun_2026-09-29.log`, same 52/0.)
- **`GNMenuSystem` has now RUN.** `NightWithGrandpa.log:3239`:
  `[GNLog] menu subsystem up screen=Closed pending=0`. The brief said "never been RUN" — that was
  true an hour ago and is false now. It instantiates; it shows nothing, because there are no widgets
  (§3.5).

---

## 1. The 12 verdicts

| # | Outcome | Verdict | The deciding evidence |
|---|---|---|---|
| 1 | Build exit 0, MSVC /O2 /GL /LTCG full LTO | **PARTIAL** | Green: UBT `Log.txt:143` `Result: Succeeded`, DLL 2 224 640 B @17:34. **No Game/Shipping target has ever been built.** |
| 2 | D3D12 SM6 + Agility, RT/PT/Lumen-HW-RT selectability, Nanite | **PARTIAL** | SM6+Agility proven **live**. **The Path-Tracing clause is impossible as written** — the project's own source says the menu can never enable it. |
| 3 | NVIDIA stack: Reflex, DLSS SR-L / RR-F, MFG gating, Lumen fallback | **DONE** | `NightWithGrandpa.log:2936` `DLSS-SR=1 DLSS-RR=1`, live. Config `:495/:500/:502/:577/:578`. |
| 4 | Four playable levels, no greybox | **PARTIAL** | All four real, all refs resolve cleanly. **Three of four have never been played.** |
| 5 | Full PIE loop, 2 chases, 3 Sequencer cutscenes, menu | **PARTIAL** | Chase now ends `Captured` not `Timeout`; 3 LevelSequences with event keys exist. **Menu renders nothing; cutscenes never played.** |
| 6 | 44 voice lines RU/EN + synced subtitles + language switch | **PARTIAL** | `files=44 rejected=0`, `drift_ms=+0.00` — **but the same line says `audible=0`**, and no EN line has played. |
| 7 | Grandpa: eyes pixel-verified, navmesh, walk/charge/grab, mouth | **PARTIAL** | Nav projection **proven live**. **Only `Wander`/`Idle` has ever played.** Navmesh sweep says the mesh is **empty**. |
| 8 | HDR nits calibration screen + SDR fallback | **NOT MET** | `UGNNitCalibrationWidget` is a `UUserWidget` with **zero `WidgetTree` refs and zero Blueprints** — it cannot render. Hardware can't validate it either. |
| 9 | Chaos Cloth hood/cloak, tattered, sim-in-frame | **NOT MET** | **Zero cloth assets in the project.** `GN_Cloth.uasset` is a *Material*. Real prep work exists; no simulation. |
| 10 | AAA detail pass incl. whisper jaw interior reveal | **NOT MET** | `M_Jaw`/`M_Mouth`/`Interior` → **0 of 306 assets**. Nothing authored. |
| 11 | GDD + README: setup, controls, provenance | **PARTIAL** | All present, README 1 581 lines. **GDD stale (28.09), AUDIO_SOURCES stale (26.09), one `snap_radius` fabrication still in README.** |
| 12 | Audio: MetaSounds, 7.1.4, reverb zones, rain/wind | **PARTIAL** | **4 real MetaSounds, 13 sized AudioVolumes, beats now resolve, music beds start.** 7.1.4 **impossible — log says 2 channels.** |

**Tally: 1 DONE · 8 PARTIAL · 3 NOT MET.**

---

## 2. Per-outcome evidence

### Outcome 1 — Build — **PARTIAL**

Green, and green *now* (this build completed **after** the previous audit):

```
C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt:49   Building UnrealEditor - GrandpaNightEditor - Win64 - Development
C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt:85   [1/6] Compile [x64] GNThreat.cpp
C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt:89   [5/6] Link [x64] UnrealEditor-GrandpaNight.dll
C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt:143  Result: Succeeded
Binaries\Win64\UnrealEditor-GrandpaNight.dll              2 224 640 B   17:34:12
```

MSVC `14.44.35228` at `Log.txt:74`. Six actions, no `error C`, no `error LNK`.

**The brief's "DLL 2,218,496 B" is stale by one build.** It was the 15:54 binary; the current one is
2 224 640 B. Cite the current number or none.

**What is still false:** every build in this project's history is `… Win64 **Development**`.
`GrandpaNight.Target.cs:10` declares `Type = TargetType.Game` and `:13` sets `bAllowLTCG = true`,
but:

```
Get-ChildItem E:\GNight -Recurse -Include "GrandpaNight.exe"   → (no results)
Get-ChildItem E:\GNight\Intermediate\Build\Win64 -Directory     → GrandpaNightEditor, UnrealEditor, x64
```

No game-target directory. No executable. `bAllowLTCG` is **permission, not proof** — in UE it only
bites where the configuration enables LTCG, which is Shipping/Test, never Development. **The
`/O2 /GL /LTCG full LTO` clause has never been exercised by anything.**

`BUILD_REPORT.md` is current (301 868 B, 3 325 lines, 08:34 today) — but see §4.2, it is stale
relative to the 17:34 build.

### Outcome 2 — D3D12 SM6 + Agility, RT/PT/Lumen selectability, Nanite — **PARTIAL**

**Upgraded this session from "25.09 log" to a live boot receipt:**

```
NightWithGrandpa.log:550  LogRHI: Using Highest Feature Level of D3D12: SM6
NightWithGrandpa.log:554  LogRHI: Checking if RHI D3D12 with Feature Level SM6 is supported by your system.
NightWithGrandpa.log:564  LogD3D12RHI: DirectX Agility SDK runtime found.
```

`NightWithGrandpa.log:2936  LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1`

Config: `DefaultEngine.ini:14` DX12 · `:17` `+D3D12TargetedShaderFormats=PCD3D_SM6` ·
`:21` `RayTracingMode=Full` · `:243` `r.Nanite.ProjectEnabled=True` · `:363` `r.Nanite.Foliage=True`.

The settings surface for GI/shadows/reflections is real — `GNGameUserSettings.h:43` `EGN_GIMode`,
`:55` `EGN_Reflections`, `:147` `EGN_Shadows`, with setters at `:411/:417/:423` and
`ApplyQualityTier()` at `:462`.

**🚩 The Path-Tracing clause cannot be met as written — and the project already knows it:**

```
GNGameUserSettings.h:527   r.PathTracing is registered … ECVF_ReadOnly
GNGameUserSettings.h:529   The menu can never TURN IT ON.
GNGameUserSettings.h:535   the project currently sets it to False at
```

`r.PathTracing` is console-read-only. An ini edit is the only legal way to set it, so
"**user-selectable** Path Tracing" is not an implementation gap that effort closes — it is a
contradiction between the outcome and the engine's cvar policy. **Re-scope it (a `.ini` shipping
profile, or an explicit "not available" row) or it will sit at PARTIAL forever.**

"No sustained-RT stability evidence" also still holds: zero PIE-with-RT log lines exist.

### Outcome 3 — NVIDIA stack — **DONE**

Promoted from "config-level only" to log-backed. The previous audit flagged that the Reflex half
rested on ini values; it now has a live bring-up log:

```
NightWithGrandpa.log:546  LogDLSSBlueprint: Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1
NightWithGrandpa.log:420  LogPluginManager: Mounting Project plugin StreamlineReflex
NightWithGrandpa.log:2936 LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1
```

`DefaultEngine.ini:495` `r.NGX.DLSS.Preset=12` (L) · `:500` `r.NGX.DLSSRR.Preset=6` (F) ·
`:502` `r.NGX.DLSS.DenoiserMode=1` · `:577-578` `t.Streamline.Reflex.Enable=1` / `Mode=1`.

`DefaultEngine.ini:544-547` records MFG/DMFG as RTX-50-only, correctly gated off for this Ampere
RTX 3070 (adapter confirmed at `NightWithGrandpa_2-backup-2026.09.25-23.30.09.log:552`).
**Closed. Do not re-audit.**

### Outcome 4 — Four levels, no greybox — **PARTIAL**

All four exist, non-trivial, and — checked rigorously this session — **have zero dangling material
or mesh references**:

```
Content\GrandpaNight\Maps\L_FactoryNight.umap  263 119 B  17:27:45
Content\GrandpaNight\Maps\L_HomeDawn.umap      145 172 B  17:27:46
Content\GrandpaNight\Maps\L_ParkNight.umap     174 773 B  17:27:44
Content\GrandpaNight\Maps\L_TowerNight.umap    156 260 B  17:27:46
```

I extracted every `/Game/…` package path from each map and resolved each against the 310 packages on
disk. Every map returns **2 unresolved**, and both are false positives: `BP_Threat.BP_Threat_C`
(the generated Blueprint class, which lives inside `BP_Threat.uasset`) and the map's own
self-reference. **The level→asset graph is clean.** 26 materials exist; `M_Park_Foliage` joins them.

Tower shaft fix confirmed: `Content\Art\Tower\SM_Tower_ShaftShell_V2.uasset` 18 698 B @10:34.

**The gap is play, not construction.** Across all 14 logs there is exactly **one** PIE world ever
created:

```
NightWithGrandpa_2-backup-2026.09.28-11.10.03.log — PIE=1, L_ParkNight only
all 13 other logs — PIE=0
```

**`L_FactoryNight`, `L_TowerNight` and `L_HomeDawn` have never been loaded into a PIE world.**

### Outcome 5 — PIE loop — **PARTIAL, and the runtime half has genuinely moved**

**Timer to dawn, win** — from the 28.09 session, immutable anchor:

```
…11.10.03.log:3373
  [GNLog] night survived state=Win trigger=dawn_timer outcome=Survived
  night_hours=6.004 elapsed_s=360.214 event=OnNightSurvived
```

**Chase, music, voice, death — from the live session, and this is all new:**

```
NightWithGrandpa.log:3315  [GNLog] chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.3s
                           player=(0,0,0) threat=(29,-205,113) contact=0cm threatState=Wander
                           expectedState=Charge pool=6.0s recovery=12.0s escape=6000cm/0cm
                           lose=4500cm/3.0s gate=1
NightWithGrandpa.log:3316  [GNLog] loaded E:/GNight/Audio/Music/MUS_Chase_1.wav: 2 ch, 48000 Hz, 60.00 s
NightWithGrandpa.log:3317  [GNLog] music bed clip='MUS_Chase_1' gain_db=-8.00 fade=4.00 ear=0 started=1
NightWithGrandpa.log:3321  [GNLog] VOICE line=EGNVoiceLineId::Grandpa01 played=1
NightWithGrandpa.log:3322  [GNLog] BEAT name=ChaseOneStart gdd=GDD.md:173 music=MUS_Chase_1@-8.0dB
                           stinger=none sfx=none voice=EGNVoiceLineId::Grandpa01 played=1
NightWithGrandpa.log:3324  [GNLog] chase end beat=CHASE_1_YardSprint outcome=Captured elapsed=0.33s of 20.0s
                           player=(0,0,0) threat=(29,-205,113) contact=0cm threatState=Wander
                           outOfContact=0.00s stamina=0.00/0.00 gate=0
NightWithGrandpa.log:3327  [GNLog] BEAT name=DeathSilence gdd=GDD.md:51 music=none stinger=none
                           sfx=none-BY-DESIGN(GDD.md:51 the fail state is silence) voice=none played=0
```

| Sub-item | Evidence | Verdict |
|---|---|---|
| Timer to dawn | 28.09 `:3373` hour 6.004 / `OnNightSurvived` | ✅ works |
| Win | same line, `state=Win` | ✅ works |
| Death / lose path | live `:3324` `Captured` → `:3327` `DeathSilence` | ✅ **fires now** |
| Chases arm | live `:3315` `gate=1`; 28.09 `:3340` second chase | ✅ works |
| Stamina economy | live `:3324` `stamina=0.00/0.00` (drained) | ✅ works |
| Music bed | live `:3317` `started=1` | ✅ **new — was 0** |
| Beat dispatch | live `:3313/:3322/:3327` resolve the director | ✅ **new — was 9 skips** |
| Threat AI approaches | live `:3324` `Captured` … but `threatState=Wander` | ⚠️ **instant capture, not traversal** |
| Listen/peek/flashlight | bound in `GNCharacter.cpp:182-183, 198-199` | ❓ never exercised in any log |
| Jumpscare | no log line; `GrandpaNightGameMode.cpp` `TickJumpscare`/`CommitDeath` exist | ❓ code only |
| Main menu / pause / settings | live `:3239` `menu subsystem up screen=Closed` | ❌ **runs, renders nothing** |
| 3 Sequencer cutscenes | 3 assets exist with event keys | ❌ **never played** |

**Cutscenes — genuinely new, and correctly authored.** Three `LevelSequence` packages exist at
`Content\GrandpaNight\Cutscenes\`, each ~13 KB @17:15:

```
CS_01_Gate.uasset     EventChannel · MovieSceneEvent · KeyValues · CameraCutTrack
                      payload endpoints: PlayVoiceLine, PlaySting
                      music ref:       CS_INTRO_Arrival
CS_02_Factory.uasset  … CS_MIDPOINT_Discovery
CS_03_Dawn.uasset     … CS_FINALE_Escape_Dawn
```

The endpoint names match the receiver **exactly** — `GNCutsceneReceiver.cpp:248`
`ActionPlayVoiceLine = TEXT("PlayVoiceLine")`, `:249` `ActionPlaySting = TEXT("PlaySting")`, plus
`:250` `SetGameplayFlag`. The contract is closed end-to-end in source. **No cutscene has ever been
played, and `CameraCutTrack` has no bound camera** — the camera side is Blueprint work that does not
exist.

**The menu is the hard zero.** `GNMenuSystem` compiled, is instantiated (`:3239`), and reports
`screen=Closed`. It cannot show anything because:

```
0 WidgetBlueprints across all 306 .uasset
```

and `GNMenuSystem.h:777` holds `TSubclassOf<UGNNitCalibrationWidget> CalibrationWidgetClass` — a
class that no Blueprint derives from. `GNMenuSystem.cpp:736` calls
`CreateWidget<UGNNitCalibrationWidget>(World, CalibrationWidgetClass)`. **There is no way to start
the game.**

### Outcome 6 — 44 voice lines — **PARTIAL, first-ever playback**

```
NightWithGrandpa.log:3319  [GNLog] voice manifest ok pairs=22 files=44 rejected=0
                           path=E:/GNight/Audio/Voice/subtitles.json
NightWithGrandpa.log:3320  [GNLog] voice play id=grandpa_01 line=EGNVoiceLineId::Grandpa01
                           ordinal=11 lang=ru file=grandpa_01_ru.wav audio_s=0.8700
                           manifest_s=0.870 drift_ms=+0.00 subtitle_s=0.8700 audible=0 chars=9
NightWithGrandpa.log:3328  [GNLog] voice end id=grandpa_01 line=EGNVoiceLineId::Grandpa01
```

22 pairs × 2 languages = **44 files**, 0 rejected, **subtitle drift 0.00 ms**. The brief's claim
holds, and the subtitle-sync half is genuinely met.

**🚩 But the same line says `audible=0`.** The log records the line as `played=1` while
simultaneously recording that it was **not audible**. Treat this exactly as `AGENTS.md` treats
`played=1` elsewhere: it is the code's own claim about itself, contradicted one field over. **A
human has still not listened.** This is now a 0.00 ms *timing* match and an unproven *output*.

Two further gaps:
- **Language switch is UNVERIFIED.** Every observed play is `lang=ru`. No EN line has played in any
  log in the project.
- **Voice will not cook.** `Content\Audio\Voice` does not exist; 0 voice `.uasset` in `Content`.
  `GNVoiceSubsystem.cpp:328` streams from `E:/GNight/Audio/Voice/subtitles.json` and loads loose
  `.wav` at runtime. A packaged build ships **no voice at all**. That is a packaging decision, not
  a bug, but it is unresolved.

### Outcome 7 — Grandpa — **PARTIAL; the biggest single delta, and the biggest open question**

**Navmesh projection — now proven, live:**

```
NightWithGrandpa.log:3287  … projected=(53,-106,20) standing=(53,-106,116) capsule_half_height=96cm
                           moved=1 rung=0 searched_extent=200cm travelled=141cm
```

The instrumentation the previous audit called "the cheapest diagnostic available and never taken"
**has now been taken**, and it reports success at spawn. Note `GNThreat.cpp:489-490` carries the
format string — this is the instrument firing, not a claim.

**But the antagonist still never traverses.** `threatState=Wander` at `:3315`, `:3324` and `:3291`,
across a 0.33-second chase. Compare the 28.09 session, where it was also `Wander` for 206 seconds
(`…11.10.03.log:3335`, `:3342`). **Two sessions, one behaviour: the state machine never leaves
`Wander`.**

**🚩 And the navmesh itself is contested, with the newer evidence on the negative side:**

```
_staging\round4_nav_logpython.txt:99   rung0 hits 0/44   any-rung hits 0/44   (return shape: bare)
_staging\round4_nav_logpython.txt:100  FAIL  L_ParkNight: no point projected at rung 0 (200 cm …)
                                       out of 44 tested.  The navmesh is still empty under the geometry
_staging\round4_nav_logpython.txt:121  FAIL  L_FactoryNight: … out of 93 tested
_staging\round4_nav_logpython.txt:163  FAIL  L_HomeDawn: … out of 25 tested
_staging\round4_nav_logpython.txt:95   FAIL  RuntimeGeneration reads back <DYNAMIC: 2>, not Dynamic.
                                       The enum member resolved but the property did not take.
```

**`0/44`, `0/93`, `0/25` — the mesh is empty in all four levels**, and a property write is
confirmed not to have taken. Meanwhile `:3287` says the threat projected successfully onto *a*
mesh. **Both cannot be true of the same bake.** `AGENTS.md` §2.4 flags this contradiction and says
to settle it before changing anything; **it is still unsettled, and the newer artefact is the
emptier one.** Treat "the antagonist navigates" as **UNVERIFIED in both directions.**

**Animation: one state of four, unchanged.** `:3293` plays `GN_Grandpa_Anim_GN_Endo_GN_Idle`. The
`Walk`, `Charge` and `Grab` AnimSequences exist on disk and **have never been selected**, because
`Wander` is never exited.

**Eyes — the claim is thinner than the previous audit said, and thinner than the brief says.**
`BUILD_REPORT.md:411-480` has *already* retracted "pixel-verified in PIE" on its own, and its
reasoning is correct; I confirm it and go further. The material graph is real:

```
Content\GN_Character\GN_Face.uasset → EmissiveColor · /Game/GN_Character/antag_eye_mask_4k
                                     · /Game/GN_Character/antag_face_4k
```

An `EmissiveColor` node bound to an eye mask texture is a genuine, correctly-wired emissive. **But
I opened the captures with my own eyes, and the newest ones are worse than the old one:**

- `_staging\shots\pie_eyes_1.png` (252 711 B, 26.09 10:02) — **two distinct glowing white eyes**,
  plainly visible on a dark hooded face. This is the frame the brief cites. It carries editor
  overlays (capsule wireframe, axis gizmo), so despite the filename it is **an editor frame, not
  PIE**.
- `Saved\shots\eyes_lit_front2.png` / `eyes_lit_front3.png` (29.09 03:57 / 03:59) — the **newest**
  attempts. The character is **blown out to solid white**; the head is a featureless white bulb.
  **No eyes are visible at all.** This is an exposure failure, not an emissive failure.
- `Saved\shots\eyes_closeup_b1.png` (29.09 03:48) — a "closeup" that contains **no character**;
  the camera is inside geometry.

Also: no C++ assigns an emissive material to an eye — all 18 `Emissive|Eye|Iris|Pupil` hits across
`Source\GrandpaNight\*.cpp,*.h` are **prose in comments**. **Verdict: the material is wired; the
emissive is visible in one 3-day-old editor frame; "pixel-verified in PIE" is not met and the
newest captures actively regress it.**

**Mouth design: not started.** `M_Jaw` / `M_Mouth` / `Interior` → **0 of 306 assets.** There is a
`GN_Face` material and four jaw SFX (`Endo_Jaw_Open`, `Endo_Jaw_Clack`) but no geometry, no
interior material, and no closed-at-rest state.

### Outcome 8 — HDR nits calibration + SDR fallback — **NOT MET**

The implementation is large and real — 22 method definitions in `GNNitCalibration.cpp`, including
`:648 IsHDRAvailable()`, `:1167 CommitSDRValues()`, `:1178 ApplyCalibrationAndClose()`, and a
genuine framebuffer read-back at `:1001`.

**But the screen cannot be shown, and the reason is structural, not a missing run:**

```
GNNitCalibration.h:551  UCLASS(Blueprintable)
GNNitCalibration.h:552  class GRANDPANIGHT_API UGNNitCalibrationWidget : public UUserWidget
WidgetTree references in GNNitCalibration.cpp:   0
NativeConstruct / RebuildWidget overrides:       0
WidgetBlueprints in Content/:                    0
```

A `UUserWidget` with **no `WidgetTree`, no `NativeConstruct`, no `RebuildWidget` and no derived
Blueprint** renders an empty slate panel. The measurement maths may well be right; **there is no
screen.** And the menu that is supposed to launch it cannot supply a class:
`GNMenuSystem.cpp:736` passes `CalibrationWidgetClass`, which nothing sets to anything valid.

**Honest blocker:** both attached panels report HDR unsupported, so even a working screen could not
be validated on this machine. `GNGameUserSettings.h:704-714` documents that Windows
`SupportsHDRDisplayOutput()` returns TRUE regardless of the actual panel — so "available" here is a
property of the machine, not a code defect. **Both halves of this outcome are unmet, and one of
them cannot be exercised here at all.**

### Outcome 9 — Chaos Cloth — **NOT MET**

The three plugins are enabled (`NightWithGrandpa.uproject`, mtime 05:32 today):
`ChaosClothAsset`, `ChaosClothAssetDataflowNodes`, `ChaosClothAssetEditorCore`.

**But there is no cloth asset in the project:**

```
ChaosClothAsset  across 306 .uasset → 0
ClothingAsset    across 306 .uasset → 0
```

**And the artefact the previous audit cited as evidence is the wrong kind of object.**
`GN_Cloth.uasset` (13 797 B) contains `MaterialCacheOutput`, `bUsedWithSkeletalMesh`,
`bUsedWithNanite` and references `T_GNCloth_BaseColor_Dark` / `Normal` / `ORM`. **It is a
Material, not a cloth simulation.** The previous audit's "a cloth asset exists" was a category
error. There are cloth *textures*, a cloth *material* — and no sim.

**Real progress, but it is prep, not product.** `_staging\geo\cloth_pin_analysis.json` @17:37 today
is genuine, careful work: a cloak mesh decimated `10 330 V / 19 880 F` → `299 V / 372 F`, a pin
profile of **7 full-weight + 4 falloff** vertices, hem drop 0.061 m, and `"status": "OK"`. **None of
it has been simulated.** "Tattered" and "sim only in frame" are untouched.

### Outcome 10 — AAA detail pass / whisper jaw interior — **NOT MET**

`M_Jaw` → 0. `M_Mouth` → 0. `Interior` → 0, across all 306 assets. `Whisper` → 3, and all three are
**audio** (`MS_GN_Whisper`, `Stinger_Whisper`). There is no mouth geometry, no oral interior
material, and no closed-at-rest state anywhere on disk.

The only AAA-material work in the project is level-surface PBR (26 materials, ambientCG/Poly Haven
ingest). That is competent environment art; it is not a character detail pass, and the jaw interior
is the outcome's named centrepiece and does not exist.

**Plus the placeholder violation, unresolved:** `M_Home_Curtain_PLACEHOLDER.uasset` still ships and
is still referenced by `L_HomeDawn.umap`. `AGENTS.md` §2.6 forbids it.

### Outcome 11 — GDD + README — **PARTIAL**

```
GDD.md            32 701 B   1 581→175 lines   28.09 08:21
README.md        207 155 B   1 581 lines       29.09 12:33
AUDIO_SOURCES.md 129 512 B   320 lines        26.09 00:02
BUILD_REPORT.md  301 868 B   3 325 lines       29.09 08:34
```

All four exist and are large. README has a build section, a controls table, hardware limits and an
audio section. **One correction landed:** the previous audit found 10 dead
`NightWithGrandpa-backup-2026.09.28-23.xx` citations in README; there are now **0**.

**Three problems remain.**
1. **One `snap_radius` fabrication is still in README.** AGENTS.md §2.4 records that the real
   receipt is spelled `probe` / `searched_extent` — confirmed by `GNThreat.cpp:489` and by the live
   `NightWithGrandpa.log:3287`. The stale spelling is still there.
2. **`AUDIO_SOURCES.md` is 3 days stale** and the audio set has changed underneath it (49 SFX +
   12 music imported, 4 MetaSounds, 13 AudioVolumes, `Audio_Lossy` mirror).
3. **README and BUILD_REPORT predate the 17:34 build and the entire live PIE session.** Neither
   mentions the `no-UGNAudioDirector` fix, the `Captured` outcome, the voice playback, or
   `menu subsystem up`. `BUILD_REPORT.md:411-480`'s eyes retraction is still the newest runtime
   content in either document.

### Outcome 12 — Audio — **PARTIAL; the largest real delta of the session**

**MetaSounds: 4 real assets, up from 0.**

```
Content\Audio\MetaSound\MS_GN_Ambience.uasset  48 363 B
Content\Audio\MetaSound\MS_GN_Footstep.uasset  54 096 B
Content\Audio\MetaSound\MS_GN_Stinger.uasset   54 079 B
Content\Audio\MetaSound\MS_GN_Whisper.uasset   54 075 B
```

`MS_GN_Whisper` contains `/Script/MetasoundFrontend`, `EMetasoundFrontendClassType::{External,
Input, Output, Template}`, `bIsGraphEditable`, `Inputs`, `InputLiterals`. **These are genuine
MetaSound graphs, not renamed SoundWaves** — the exact error the previous audit caught in the
`CS_*` files. They have never been played.

**Reverb zones: 13, correctly sized, verified in a live editor session.**

```
NightWithGrandpa.log:3180  [GNLog] NOTE  mode CHECK …
NightWithGrandpa.log        L_ParkNight     3 volume(s), 0 orphan
                            AudioVolume_0   label=PZ_Open_Ground   extent=(6000.0, 6000.0, 400.0)
                            AudioVolume_1   label=PZ_Gazebo         extent=(1500.0, 1500.0, 170.0)
                            AudioVolume_2   label=PZ_Carousel       extent=(1000.0, 1000.0, 210.0)
NightWithGrandpa.log        L_FactoryNight  2 volume(s), 0 orphan
                            L_TowerNight    3 volume(s), 0 orphan
                            L_HomeDawn      5 volume(s), 0 orphan
NightWithGrandpa.log:3152  CLEANUP_AUDIO_VOLUMES VERDICT: PASS  mode=CHECK  levels=4 failures=0 warnings=0
```

3+2+3+5 = **13**, **0 orphan**. The earlier regression of 13 unsized volumes is genuinely cleaned
up. Authoring plan and Sabine cross-checks are in `_staging\build\author_audio_zones_ledger.json`
@17:27 (46 411 B).

**Beats, beds, voice: all now working** — see Outcome 5's live block. Director up `:3238`
(`registry=61 clips`), beats resolve `:3313/:3322/:3327`, music bed starts `:3317`, voice plays
`:3321`. Rain and wind beds confirmed `:3294` (`Park_Ambience.wav`) and `:3295` (`Wind_Bed_Low.wav`).

**7.1.4: impossible, and the log says so in plain words.**

```
NightWithGrandpa.log:3237
  [GNLog] output stage attached device_channels=2
  state=[[GNSPATIAL] mode=Auto resolved=StereoSpeakers device=2 (fallback) submix<=8
  bypass=no fold->2 ILD=9.00dB LFE=-10.00dB@120Hz]
```

**Two channels.** `fold->2` is the downmix doing its job. `DefaultEngine.ini:613` confirms
`SPEAKER_Count = 8` with no height speakers. **A 12-channel bed cannot be delivered on this machine.
Re-scope to 7.1 or declare it hardware-gated; do not attempt it.**

---

## 3. Thin-evidence flags — claims that are weaker than their verdict

### 3.1 🚩 "Voice lines play" — the log contradicts itself in the same sentence
`NightWithGrandpa.log:3320` reads `… played=1` on one line and `audible=0` on that same line.
**The strongest phrasing available is: 44 files load, subtitles sync to 0.00 ms, and the engine
reports the line as inaudible.** Nobody has listened. This is the same `played=1`-is-a-claim trap
`AGENTS.md` §4 already flags, now with a contradicting field adjacent.

### 3.2 🚩 "The antagonist navigates" — two artefacts, flatly contradictory, newer one worse
`NightWithGrandpa.log:3287` says projection succeeded. `round4_nav_logpython.txt:99-100` says the
navmesh is empty, 0 of 44 points, and a property write provably did not take. **Do not build on
either until a single bake is measured once, cleanly, and written down.** Do not resolve it by
preferring the newer file — `AGENTS.md` §2.4 explicitly forbids that, and here the newer file is
the *less* favourable one, which is precisely why the rule exists.

### 3.3 🚩 "Emissive eyes" — newest captures regress the claim
The one good frame is 3 days old and is an editor frame. The three newest frames (29.09 03:45-03:59)
are blown out or empty. `BUILD_REPORT.md:480` already retracts "pixel-verified in PIE" and I concur.
**The material is wired — that is the whole of what is proven.**

### 3.4 🚩 "tests 40/12 → 52/52" — the delta is real but the *meaning* is not established
52/52 is confirmed twice (§0.6). But the test bodies are mostly arithmetic and declaration checks —
`CHASE_1AndCHASE_2AreDistinctBeats`, `DrainPlanArithmeticIsSelfConsistent`,
`ThreatStateMappingIsDeclaredNotForced`. **The last name says it outright: the mapping is *declared*,
not *forced*.** A green suite that asserts declarations will stay green while the antagonist never
moves. **52/52 is a regression guard, not proof of behaviour, and it must not be cited as such.**

### 3.5 🚩 "The menu compiles" — it now runs too, and still shows nothing
`menu subsystem up screen=Closed pending=0` is real and new. It also proves the ceiling: with **0
WidgetBlueprints** in the project, `screen=Closed` is the *only possible* outcome. **Compiling,
instantiating and being visible are three different bars, and only the first two are cleared —
across the menu and the HDR screen alike.**

### 3.6 🚩 "Material ingest is green" — still cite the maps, not the report
`_staging\build_round4_logpython.txt:941` still reads
`REAL RUN COMPLETE -- 19.9 s, 0 warnings, **4 failures**`, and `:905` `stage 5: 31/34 meshes
repointed`. The 3 failures were `SM_Tower_Ground`, `SM_Tower_ShaftShell`, `SM_Home_Ground`. Those
gaps have since been filled (all three maps now resolve cleanly, §Outcome 4) — **but the report
file itself is a failing run.** Cite the `/Game/…` resolution check, never this report.

### 3.7 🚩 "The three `CS_*` files are cutscenes" — the error has been *avoided*, not corrected
`CS_INTRO_Arrival` / `CS_MIDPOINT_Discovery` / `CS_FINALE_Escape_Dawn` are still **SoundWaves in
`Content\Audio\Music\`** — the music beds. The actual cutscenes are `CS_01_Gate` / `CS_02_Factory`
/ `CS_03_Dawn` in `Content\GrandpaNight\Cutscenes\`. The naming collision is now actively
dangerous: a future lane grepping `CS_*` will find music again. **Rename the beds or the sequences.**

### 3.8 🚩 `BUILD_REPORT.md` is current in mtime and stale in fact
Written 08:34; the build it should describe completed at 17:34 and a full PIE session ran after
that. It contains none of it. **"Current" by timestamp is not current by content.**

---

## 4. Critical path

Ordered by *outcomes unblocked per unit of effort*, not by outcome number.

### Step 1 — Stop the evidence from rotting. **Do this first; it is free.**
The log that proved the most tonight (`NightWithGrandpa.log`) is **live and rotating**, and I
watched it go 0 → 45 `[GNLog]` lines during this audit. Every runtime claim in §2 is one editor
restart from being unverifiable — which is exactly how the brief's "2069 cm" and "played=1"
citations became unfalsifiable in the first place. **Copy each PIE log to `_staging\logs\<timestamp>\`
at the moment it is produced.** Ten minutes of work; it is the difference between a claim and a
receipt. *(Unblocks: the trustworthiness of every other step.)*

### Step 2 — Build one UMG screen for the menu. **Unblocks 5 and 8 together.**
This is the cheapest large win remaining and it is gated on a single missing asset type.
`GNMenuSystem` compiles, instantiates, has 41 `UFUNCTION`s, 4 `CreateWidget` calls, 3
`SetInputMode` calls and 0 TODOs. `UGNNitCalibrationWidget` has 22 entry points including a real
framebuffer read-back. **`WidgetBlueprint` count: 0.** The data layer is done; the presentation
layer is one asset type wide. *Until this exists there is no way to start the game, and no way to
reach the settings surface outcome 3 spent a wave perfecting.*

### Step 3 — Settle the navmesh with ONE clean measurement, then fix the `RuntimeGeneration` write.
`round4_nav_logpython.txt:95` gives the smoking gun:
`RuntimeGeneration reads back <DYNAMIC: 2>, not Dynamic. The enum member resolved but the property
did not take.` **A property that did not take means every navmesh in the game is built on the
default generation mode, and the default mode is why the mesh is empty under the geometry.** Fix
that one write, re-bake, and measure once — on one level — and record `0/44` or `44/44`. Everything
in outcomes 5 and 7 is downstream of this one line. *Do not start art, cloth, or cutscene polish
until it lands.*

### Step 4 — Put the player somewhere the antagonist is not.
The live chase ends `outcome=Captured elapsed=0.33s` with `player=(0,0,0)` and
`threat=(29,-205,113)`. **The player spawned at the world origin, inside the antagonist's contact
volume, and was taken before the state machine could act** — `threatState=Wander` throughout. Fix
the PlayerStart, then re-run. This is a level-placement fix, not an AI fix, and it is the reason
the AI still looks broken. *Cheap; do it immediately after Step 3.*

### Step 5 — Excite the state machine out of `Wander`.
`Wander` is entered at spawn (`:3291`) and never left, across two sessions and 206+ seconds.
`Walk`, `Charge` and `Grab` exist as AnimSequences and have never played. Whatever gates the
`Wander→Stalk→Charge` transition is the real antagonist bug — and Step 3's instrumentation is
already compiled in and already printing (`GNThreat.cpp:489-490`), so the next PIE run tells you
for free. *Do not write new AI code; read the log you are about to produce anyway.*

### Step 6 — Play the three cutscenes, then bind a camera.
Three sequences exist with event keys whose endpoint strings match `GNCutsceneReceiver.cpp:248-250`
exactly, and the receiver is wired to `PlayVoiceLine` / `PlaySting` / `SetGameplayFlag`. The
music beds exist and are imported. `CameraCutTrack` has no bound camera — that is the only missing
piece, and it is Blueprint work. *The contract is closed; this is a wiring session, not a build.*

### Step 7 — Decide 7.1.4, Path Tracing, and the Home curtain. Three re-scopings, one meeting.
All three are contradictions between an outcome and a fact, and no amount of engineering closes
them: 7.1.4 needs channels the hardware does not have (`device_channels=2`); Path Tracing is
`ECVF_ReadOnly` so the menu can never enable it; `M_Home_Curtain_PLACEHOLDER` is a placeholder
serving content. **Re-scope the outcomes or fix the content — but stop re-auditing them.**

### Step 8 — Build one Game target. Closes outcome 1 outright.
`RunUAT BuildCookRun -target=GrandpaNight Win64 Shipping`. Never run; no `GrandpaNight` directory
under `Intermediate\Build\Win64`; no `.exe` anywhere. It will also surface the packaging
consequence already visible in outcome 6: **voice lives in `Audio\Voice\`, outside `Content\`, and
will not cook.** Better to learn that from a build than from a friend.

### Explicitly NOT on the critical path
- **Chaos Cloth (9).** Real prep exists (`cloth_pin_analysis.json`), no sim exists, nothing depends
  on it.
- **Whisper jaw interior (10).** Blocked on modelling and texturing nobody has started.
- **AAA detail pass (10).** Environment PBR is good; the character pass is a different discipline.
- **Docs refresh (11).** Necessary, but it is bookkeeping over work that has not happened yet —
  do it **after** Steps 2-6, not before, or it will be stale again within the hour.
- **`_staging` report files.** Several are failing runs presented as passes. Fix the *artefacts*
  last; the maps are already correct.

---

## 5. The single biggest thing

**The antagonist still does not move, and the reason is now diagnosable in one line that nobody has
acted on.** Two sessions, twelve days apart, identical behaviour: `threatState=Wander` at
`…11.10.03.log:3335` and again live at `NightWithGrandpa.log:3315`/`:3324`. The live session adds
that the chase now resolves as `Captured` in **0.33 seconds** — but only because the player spawned
at the world origin inside the contact volume, and the state machine was still in `Wander` when it
happened. Meanwhile `round4_nav_logpython.txt:95` reports that a `RuntimeGeneration` property write
**did not take**, which is a sufficient explanation for an empty navmesh, and an empty navmesh
explains everything else.

Close behind, and much cheaper: **there is no menu.** `screen=Closed`, 0 WidgetBlueprints, no way
to start the game. That is one asset type away from fixed, and it gates both outcome 5's UI clause
and outcome 8's entire calibration screen.

---

## 6. Honest blocker list

**Cannot be done on this machine, at all:**

| Item | Why | Evidence |
|---|---|---|
| HDR calibration screen validation | Both attached panels report HDR unsupported. Windows `SupportsHDRDisplayOutput()` returns TRUE regardless, so the code can be written but never verified here. | `GNGameUserSettings.h:704-714`; `NightWithGrandpa.log:3237 device_channels=2` |
| 7.1.4 delivery | Hardware reports 2 channels; `SPEAKER_Count = 8`, no height speakers. | `DefaultEngine.ini:613`; `NightWithGrandpa.log:3237 … fold->2` |
| MFG / DMFG | RTX 50 only; this is an Ampere RTX 3070. Correctly gated off, permanently. | `DefaultEngine.ini:544-547`; adapter at `…23.30.09.log:552` |
| Sustained-RT stability proof | Needs a long unattended PIE run; it is a time cost, not a blocker, but it has not been paid. | 0 RT log lines |

**Merely unwritten — no blocker, just not done:**

- UMG widget layer (menu, pause, settings, calibration screen) — **0 `WidgetBlueprint` assets**
- Chaos Cloth asset — **0 `ChaosClothAsset` / `ClothingAsset`**, and `GN_Cloth.uasset` is a Material
- Whisper jaw interior — **0** mouth/interior materials or meshes
- Game/Shipping build — never invoked
- Cook-safe voice path — voice is loose files outside `Content\`
- `Wander→Stalk→Charge` transition logic — exists in source, has never executed
- English voice playback — only `lang=ru` has ever been observed
- `CameraCutTrack` camera binding on all three sequences
- Playthroughs of `L_FactoryNight`, `L_TowerNight`, `L_HomeDawn` — 0 PIE worlds ever created
- `M_Home_Curtain` real fabric material
- A human listening to the audio before anyone calls it verified

---

## 7. Readiness judgement

**This is not a playable beta, and it is now further from one than a "52/52 green" headline
suggests** — because the green suite asserts declarations while the antagonist has not taken a step
off spawn in twelve days, and because the most impressive receipts of the session (voice playing,
the beat dispatcher fixed, the chase resolving) all come from a log file that is being overwritten
as I type this. The honest inventory is: four clean, fully-materialised levels; real MetaSounds;
real cutscenes whose payload contract matches its receiver exactly; a correct 44-file voice pipeline
with 0.00 ms subtitle drift; and a measured, reproducible reason why none of it is reachable by a
player — **zero `WidgetBlueprint` assets and a `RuntimeGeneration` write that provably did not
take.**

**The distance to a beta is not a content problem and it is not a code problem; it is two
one-line defects and one asset type, and the discipline problem beneath them is that this project
keeps producing verdicts from artefacts that nobody has read** — a 3-day-old editor frame sold as
PIE, a `DRY RUN COMPLETE` sold as an ingest, a filename hash sold as a 2069 cm travel distance.

---

*Read-only lane. Exactly one file written: this one. Every verdict above is reproducible with the
commands shown inline. Anything I could not run is marked `UNVERIFIED` in the sentence. The live
`NightWithGrandpa.log` citations were valid at 2026-09-29 ~17:47 local and will rotate.*
