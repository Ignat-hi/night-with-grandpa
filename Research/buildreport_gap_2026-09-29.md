# BUILD_REPORT.md gap audit — 2026-09-29

**Lane:** read-only audit. No compiler, no editor, no UBT, no git, no `Config/` write.
**File under audit:** `E:\GNight\BUILD_REPORT.md` (190 168 B, 2 315 lines, last written 28.09.2026 08:22).
**Verdict in one line:** the report is **~4 days stale**. Its newest section (§0.13) is dated
2026-09-27; the build, the module, the content inventory, the level count, the navmesh fix, the
audio lane and the test suite all moved on 28–29.09. Two of the three premises in the briefing
are **false** and are corrected below rather than repeated.

---

## 0. The three briefed premises, verified

| Briefing says | Verdict | Evidence |
|---|---|---|
| "It claims engine 5.8.2" | ❌ **FALSE — the report says 5.8.3 everywhere.** | `BUILD_REPORT.md:1` `# BUILD REPORT — NightWithGrandpa (UE **5.8.3**)`; `:58`; `:1386`; `:1416-1418`. Only the **backup** `BUILD_REPORT.md.bak-20260925-220231:1` says 5.8.2, and `docs/topic/known-false-claims.md` §20 already records that tail as retracted. **Do not "fix" this.** |
| "It carries a stale module size (700416; later 701440; most recent 1 946 624)" | ⚠ **HALF TRUE.** 700 416 and 701 440 are already **RETIRED in place** (§0.12.2 `:806-840`, §9 `:2303-2304`). The report's *current* figure is **1 007 616 B, "briefing-supplied … not independently measured"** (`:815-821`, `:2303`). | Actual: **1 946 624 B, 2026-09-29 03:37:16** — measured this pass via `Get-ChildItem E:\GNight\Binaries\Win64`. Corroborated by `UnrealBuildTool\Log.txt:115` `Result: Succeeded` / `:116` `Total execution time: 29.98 seconds` (log started 03:36:47). ⚠ A sibling file claims **1 946 112 B / 30.36 s** (`_staging\build\wave3_findings_2026-09-29.md:159`) — that is a **different, earlier** run; the on-disk number is 1 946 624. |
| "It still carries DLSS claims that were later REFUTED (the `r.NGX.*` / `r.Streamline` ini cvars are inert dummies)" | ❌ **FALSE, and inverting this would re-assert a retraction.** The report's DLSS verdict is the **correct** one: DLSS SR, DLSS RR and Reflex **all work**; only FG/MFG are hardware-blocked. | `BUILD_REPORT.md:2199-2206` (§7.3) and `:1938-1943`; live confirmation `Saved\Logs\NightWithGrandpa.log:650-654` `Set CVar [[r.NGX.DLSS.Enable:1]] / .Preset:12 / DLSSRR.Preset:6 / DenoiserMode:1 / BuiltInDenoiserOverride:0`, `:2911` `NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1`, `:2937` `sl::ReflexState::lowLatencyAvailable=1`, `:3061` `DenoiseMode=DLSSRR`. The "inert dummies" claim is itself a **retraction** — `docs/topic/known-false-claims.md` §6 (plugin installed 25.09 22:49-22:50, the cited log predates it by 74 min) and §7 (`deferred - dummy variable created` means *deferred*, not dead). **The report is right; the briefing is stale.** |

---

## 1. Section-by-section: FALSE / STALE / UNVERIFIED

### 1.1 §0 header and §0.1 — "Current build receipt — 2026-09-26"

| Line | Claim | Current value | Evidence | Verdict |
|---|---|---|---|---|
| `:3` | "STATUS: CURRENT as of 2026-09-27" | Superseded by 28–29.09 work | — | **STALE** |
| `:58` | Engine 5.8.3 / CL 58210709 / `++UE5+Release-5.8` | **unchanged, still correct** | `Binaries\Win64\GrandpaNightEditor.target:15-20` (`PatchVersion 3`, `Changelist 58210709`, `BranchName ++UE5+Release-5.8`) | ✅ **VERIFIED** |
| `:61-62` | Exit code **0**, `Result: Succeeded`, 7.45 s | Build is still green, but **29.98 s**, 4 actions, and the newest receipt is 03:36:47 on 29.09 | `UnrealBuildTool\Log.txt:115-116`; `:53` `4 action(s)`; `:61-63` `[1/4] Compile GNTerminalStateTests.cpp`, `[2/4] Link .lib`, `[3/4] Link .dll` | **STALE** (verdict right, figures old) |
| `:63`, `:73`, `:99` | DLL **700 416 B** | **1 946 624 B**, mtime 2026-09-29 03:37:16 | measured this pass; `Binaries\Win64\UnrealEditor-GrandpaNight.dll` | **STALE — and already marked retired; the live figure in the report is 1 007 616, which is also wrong** |
| `:64-66` | `/GL` on compile, `/LTCG` on link, `bAllowLTCG` in both `Target.cs` | **still true** | `Intermediate\...\GrandpaNight.Shared.rsp:21-24` `/Ox /Ot /GF /GL`; `UnrealEditor-GrandpaNight.dll.rsp:14` `/LTCG`; `UnrealEditor-GrandpaNight.lib.rsp:4` `/LTCG`; `Source\GrandpaNightEditor.Target.cs:13` and `Source\GrandpaNight.Target.cs:13` `bAllowLTCG = true` | ✅ **VERIFIED** — but see §2.1, `/O2` is still not literally on the command line |
| `:82-95` (§0.1a) | "seven source files produced the current DLL" | **14 `.cpp` + 16 `.h` in the module, plus 7 test `.cpp` + 1 test `.h`** | `Source\GrandpaNight\` listing this pass; §1.1a | **STALE** — the file list the report certifies no longer resembles the tree |

### 1.2 §0.11 / §0.12 / §0.13 — the 27.09 passes

| Line | Claim | Current value | Evidence | Verdict |
|---|---|---|---|---|
| `:355`, `:692`, `:922`, `:2303` | DLL byte count `UNVERIFIED`, "second/third consecutive pass" | **Measured: 1 946 624 B** | this pass | **CLOSEABLE — the row should be closed, not carried a fourth time** |
| `:1024-1037` (§0.13.1) | Content = **72 `.uasset`** + **2 `.umap`** | **271 `.uasset` + 4 `.umap`** | `Content\` glob this pass: `Audio\SFX 49`, `Audio\Music 12`, `Audio_Lossy\SFX 49`, `Audio_Lossy\Music 12`, `GN_Character 21`, `Art\LevelMats 19` (+5 texture subfolders ×4), `Art\Home 18`, `Art\Tower 13`, `Art\Factory 11`, `Art\PH_Props 10`, `Art\PH_Industrial 10`, `Art\Park 5`, 3 × ambientCG 5. **4 maps**: `L_ParkNight`, `L_FactoryNight`, `L_TowerNight` (29.09 04:14), `L_HomeDawn` (29.09 04:13) | **FALSE — off by 199 assets and 2 whole levels** |
| `:1047-1050` | "Zero audio assets in `Content/`" | **FALSE — 61 audio `.uasset` (12 music + 49 SFX), plus a 61-file `Audio_Lossy` mirror** | `Content\Audio\Music\MUS_*.uasset` (5) + `MUS_Chase_1/2`, `MUS_Ambient_Park/Factory`, `MUS_Menu_Title`; `Content\Audio\SFX\` 49 `SoundWave`s; each `MUS_*` and `Footstep_Gravel_01` contains the string `SoundWave` | **FALSE** — the single most consequential stale row in the report |
| `:1123-1216` (§0.13.3) navmesh | "Live 144/35, nothing authored, `UNVERIFIED` — nothing is in `NavigationSystemV1 > SupportedAgents` yet" | **FIXED AND BAKED.** `DefaultEngine.ini:797-798` carries `!SupportedAgents=ClearArray` + `+SupportedAgents=(…AgentRadius=44.000000,AgentHeight=192.000000…)`; the boot log proves it took: `Saved\Logs\NightWithGrandpa_2.log:2941` `RebuildAll building NavData: Name Default class /Script/NavigationSystem.RecastNavMesh **agent radius 44.0**` | `Config\DefaultEngine.ini:772-799`; log `NightWithGrandpa_2.log:2941` | **STALE → now CLOSED.** §9 item 4 must be struck |
| `:1320`, `:1354` | Outcome 1 "4 playable levels" ❌ **2 of 4** | **4 of 4 exist as `.umap`** | `Content\GrandpaNight\Maps\` — `L_ParkNight.umap` 191 663 B, `L_FactoryNight.umap` 342 988 B, `L_TowerNight.umap` 109 063 B, `L_HomeDawn.umap` 102 542 B | **FALSE** — "does not exist as `.umap` at all" is refuted for both |
| `:1329` | Controls: `GNCharacter.cpp:180-186` (7 actions), `:188-207` (keys), `:229`, `:535`, `:541-550` (10 binds) | Line numbers **all moved again**: actions `:180-186` ✅, keys `:188-207` ✅, `AddMappingContext` `:229` ✅, `SetupPlayerInputComponent` **`:613`** (was 535), binds **`:619-628`** (was 541-550) | `Character\GNCharacter.cpp:130,171,180-186,188-207,229,613,619-628`; `EIC->BindAction` count = **10**; `EKeys::E` = **0 hits** | **STALE by ~78 lines on the bind block** |
| `:1330` | Outcome 11 "Audio in `Content/`" ❌ zero | ❌→ **false premise; audio IS imported and playing** | see §1.2 row above + `NightWithGrandpa_2.log:3252` `director up: registry=61 clips (generated=49 music=12)`, `:3308-3309` two `loaded … .wav` lines, `:3311` `MIXER state=Wander` | **FALSE** |
| `:1331` | Outcome 12 PhysicsAsset: **2 bodies** (`pelvis`, `spine_03`) on 24 bones | **Still 2 bodies on disk.** The 19-body rebuild was generated and then **NOT SAVED** | `Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset` string scan: `pelvis` ✅, `spine_03` ✅, `head`/`upperarm_L`/`thigh_L`/`spine_01` ❌ all ABSENT. `_staging\blender\out\physics_apply_report.json` → `"NOT SAVING -- 17 failure(s) above"`, `"verified": 2`, `"mismatched": [17 entries]` | ✅ **VERIFIED correct** — the report is right and the 28.09 attempt failed |
| `:1334` | Outcome 15: "two GPU crashes" | **12 crash bundles now**, still 2 `GPUCrash` + 2 `.nv-gpudmp` undecoded | `Saved\Crashes\` — 12 dirs; `CrashContext.runtime-xml` `<CrashType>`: 6 `Crash`, 3 `Assert`, 2 `Ensure`, 2 `GPUCrash`(14.09). New: `25F9B87A469` (29.09 04:38, AV read `0x64`), `835021A943C` (29.09 04:16, `NotNull.cpp:12`), `910FACF0443` (29.09 03:32, `Casts.cpp`) | **STALE — count 7→12** |
| `:1335` | Outcome 16: "Cutscenes / chases — **None exist**" | **Three cue assets exist in `Content/Audio/Music/`: `CS_INTRO_Arrival`, `CS_MIDPOINT_Discovery`, `CS_FINALE_Escape_Dawn`.** ⚠ They are `SoundWave`s, **not** `LevelSequence`s — a string scan of all 271 `.uasset` returns **0** `LevelSequence` hits. | `Content\Audio\Music\CS_*.uasset`; `"LevelSequence"` absent from every asset | **PARTLY FALSE** — the Sequencer half stands, the "no cutscene asset" half does not |
| `:1356-1369` (§0.13.9) | 9-item `UNVERIFIED` register | Item 4 (navmesh) now closed; item 6 (park roster) partly answered by `park_w3_01.png` + transform tables; item 9's DLSS part still open at `ScreenPercentage 100 → NGXPerfQuality=DLAA(5)` (`log:3061`) | — | **STALE register** |

### 1.3 §0.8 — the unreconciled floor gap

`:238-240` carries a **~30 m uncovered perimeter** in `L_FactoryNight` as an open defect, which
`CLAIMS_LEDGER.md:1891-1906` refuted by measurement. `docs/topic/known-false-claims.md` §13 records
that the two were never reconciled and flags it as an open contradiction. **This audit did not
re-measure it either** (read-only, no MCP). The row must now be resolved rather than carried a
fourth time — either by measurement or by deleting the refuted half. **Status: still UNRESOLVED.**

### 1.4 §1 / §1.1 / §1.1a / §1.2 / §1.3 — the superseded 25.09 receipt

These are explicitly marked "superseded history" (`:5-8`). The audit still has to note:

- `:1430-1461` §1.1: `Result: Succeeded`, 48.51 s, **459 264 B**. Historical. Fine as provenance.
- `:1466-1507` §1.1a: "**Seven of ten source files are uncompiled** … Highest-priority build risk."
  **Refuted by 4 days of green builds.** The 25.09 `.bak` copy of this text is the live hazard —
  it is the line an agent greps first.
- `:1546-1606` §1.3: the `/GL` + `/LTCG` proof. **Still valid** (rsp files confirmed above), but
  its timestamps (`25.09.2026 21:24:55`) and the `13/13` action list are historical.
- `:1608-1624` §1.3a: "`/Ox` is a **superset** of `/O2`, not a subset." **Correct and still
  correct.** Keep it. But note the outcome wording `/O2` is *not* literally on the command line —
  the flags are `/Ox /Ot /GF /GL` (`GrandpaNight.Shared.rsp:21-24`). Satisfied in the sanctioned
  UBT form, per §1.3a.

### 1.5 §4 — config, and two rows that are now line-number-wrong

| Line | Claim | Current | Evidence | Verdict |
|---|---|---|---|---|
| `:1787` | `AudioMaxChannels=32` at **`DefaultEngine.ini:26`** | Still line 26, still 32 | `Config\DefaultEngine.ini:26` | ✅ **VERIFIED** |
| `:1788` | Reflex cvars at `:441-442` | Now at **`:577-578`**, both `=1` | `DefaultEngine.ini:577-578` | **STALE line numbers** |
| `:1893-1896`, `:2200-2204` | `r.NGX.DLSS.Enable` at **`:360`**; `r.Shadow.Virtual.ResolutionLevel` at **`:341`** | DLSS block now at **`:485-503`**; `r.Shadow.Virtual.ResolutionLevel` at **`:408`** and still logs `deferred - dummy variable created` (`log:649`) | `DefaultEngine.ini:485,408`; `log:649` | **STALE line numbers**; the *verdicts* still hold |
| `:1938-1943` | DLSS SR/RR/Reflex work; FG hardware-blocked | **Still correct.** New evidence: `log:1515` `featuresToLoad = {kFeatureReflex, kFeatureDeepDVC, kFeatureDLSS_G}` but `:1546` `Disabling DLSS-G since it is not supported on current hardware` | `Saved\Logs\NightWithGrandpa.log:1515,1546` | ✅ **VERIFIED, and now with the FG mechanism named** |
| `:1961-1991` §4.2 | Duplicate `r.PathTracing`, `True` at `:102` vs `False` at `:243` | **RESOLVED.** The `True` line is gone: `r.PathTracing=False` at `:240` and again at `:407`; log `Set CVar [[r.PathTracing:0]]` (`:648`) | `DefaultEngine.ini:240,407`; `log:648` | **STALE — recommend closing §4.2's recommendation** |
| `:1993-2067` §4.3 | `gc.AssetClusteringEnabled` regression **still un-reverted** | **STILL UNREVERTED — and now provable at boot.** `DefaultEngine.ini:713` reads `gc.AssetClusteringEnabled=True` (the *dead* spelling), and `log:880` shows the live cvar `Set CVar [[gc.AssetClustreringEnabled:**0**]]` | `DefaultEngine.ini:713`; `log:880-881,883` | **STILL OPEN — the report's warning is correct and is now boot-proven rather than inferred** |
| `:2093-2136` §5 | `AudioMaxChannels` 32 vs the plan's 96 | Settled: 32 is correct. ✅ Also note the real ceiling moved: `+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=**8**)` at `:620` | `DefaultEngine.ini:620`; `log:648` | ✅ **VERIFIED** |

### 1.6 §7 / §9 — the risk and `UNVERIFIED` registers

- `:2194-2196` §7.1 "seven of ten source files uncompiled … rebuild before any PIE work" — **refuted**.
- `:2197-2198` §7.2 gc regression — **still open**, now boot-proven.
- `:2214-2217` §7.7 duplicate map — closed 27.09. Still closed. ✅
- `:2222-2225` §7.9 "two 2026-09-14 GPU crashes remain undiagnosed" — **still true**, but the count of
  bundles is 12, and three *new* non-GPU crashes appeared 28–29.09 (see §1.2).
- `:2295`, `:2296`, `:2303`, `:2304` — the `UNVERIFIED` register's own rows. The DLL-size row is now
  closable; the rest survive.

---

## 2. What the report is MISSING that the objective requires

### 2.1 Build receipt — exit code, LTO, engine identity

The report **does** carry `/GL` + `/LTCG` and engine 5.8.3 / CL 58210709. What it lacks is a
**receipt for the build that is actually on disk**. Required additions:

| Item | Value to record | Source |
|---|---|---|
| Newest `Result:` | `Succeeded` | `UnrealBuildTool\Log.txt:115` |
| Newest wall time | **29.98 s** (28.86 s in UBA) | `Log.txt:116`, `:68` |
| Newest actions | **4** — `Compile GNTerminalStateTests.cpp`, `Link .lib`, `Link .dll`, `WriteMetadata` | `Log.txt:53,61-66` |
| Newest DLL | **1 946 624 B**, mtime **2026-09-29 03:37:16** | measured; `Binaries\Win64\` |
| Toolchain | VS2022 **14.44.35228** / MSVC **14.44.35207**, SDK 10.0.22621.0, ISPC 1.24.0 | `Log.txt:48-50` |
| `/O2` wording | The literal flag is **`/Ox /Ot /GF /GL`**; `/O2` is not present. Satisfied in the sanctioned UBT form — §1.3a already says so and must be cited, not re-argued | `GrandpaNight.Shared.rsp:21-24`; report `:1608-1624` |
| **Exit code** | The report asserts exit 0 (`:61`, `:1439`) but has **no log line carrying an exit code** — UBT's log does not emit one. This is the same gap §9 row "shell exit code 6" records. It needs `$LASTEXITCODE` captured around the `Build.bat` call | — |

**Also absent: the failure history of the last 3 days.** The report's newest build narrative ends at
27.09. Since then: `ubt_wave3.log:11` UHT failure (`BlueprintReadOnly` on a private member);
`ubt_wave3b.log:21` `FormatStringSanErrors` not-enough-arguments; `ubt_wave4.log:23,29,51` three
compile errors (`C2556`/`C2040` on `CreateNewPreset`, `C4458` hiding `Threat`);
`ubt_wave4b.log:30-31` **`LNK2001` unresolved `IAudioProxyDataFactory::CreateNewProxyData`**;
and the fix that closed it — `AudioExtensions` added to `GrandpaNight.Build.cs:68` with the full
derivation at `:55-67`. Then green at `ubt_wave4c.log:30`. **That LNK2001 is the eighth row the
seven-row §0.12.3 defect table does not have**, and it is the most instructive one in the file
(a header-only check cannot find it; only the linker can).

### 2.2 D3D12 SM6 + Agility — **completely absent from the report**

`Select-String "D3D12|SM6|Agility"` on `BUILD_REPORT.md` returns **0 hits**. The project has the
evidence and the report omits it entirely:

```
NightWithGrandpa.log:546  LogRHI: Using Default RHI: D3D12
NightWithGrandpa.log:547  LogRHI: Using Highest Feature Level of D3D12: SM6
NightWithGrandpa.log:551  LogRHI: Checking if RHI D3D12 with Feature Level SM6 is supported by your system.
NightWithGrandpa.log:552  LogD3D12RHI: Found D3D12 adapter 0: NVIDIA GeForce RTX 3070 (10de:2488)
NightWithGrandpa.log:553  Max supported Feature Level 12_2, shader model 6.7, binding tier 3
NightWithGrandpa.log:561  LogD3D12RHI: DirectX Agility SDK runtime found.      ← the objective's exact phrase
NightWithGrandpa.log:563  LogRHI: RHI D3D12 with Feature Level SM6 is supported and will be used.
NightWithGrandpa.log:1189 LogD3D12RHI: Display: Creating D3D12 RHI with Max Feature Level SM6
```

Config side: `DefaultEngine.ini:14` `DefaultGraphicsRHI_DX12`, `:17` `D3D12TargetedShaderFormats=PCD3D_SM6`,
`:19` `VulkanTargetedShaderFormats=SF_VULKAN_SM6`, `:232` `r.RayTracing=True`, `:243` `r.Nanite.ProjectEnabled=True`.
Live: `log:722` `Set CVar [[r.RayTracing:1]]`, `:727` `r.Nanite.ProjectEnabled:1`, `:844` `r.Nanite.Foliage:1`,
`:1023` `r.Lumen.HardwareRayTracing.HitLighting.Allowed:1`, `:963` `r.Shadow.Virtual.MaxPhysicalPages:4096`.

**Outcome 2 is therefore entirely unevidenced in the report** — and it is one of the two the briefing
named. The counter-claim (`"never launched, uncalibratable"`, `:1336`) is also wrong for the
*build* half: `UGNNitCalibrationWidget` exists (`GNNitCalibration.h:548`) and 21 `GNNit` tests exist.
What is genuinely still open is *panel HDR capability* — two displays, neither confirmed.

### 2.3 DLSS / Reflex — correct but stale, and missing the FG evidence

The verdict is right (§0 above). Missing:

- **`kFeatureDLSS_G` behaviour.** `log:1515` lists DLSS-G in `featuresToLoad`; `log:1546` says
  `Disabling DLSS-G since it is not supported on current hardware`; `log:1637` `Feature dlssg, denial
  value 0 for Cms ID 86aa7b4`. The report says FG is Ada-only; the log says *this* runtime declined
  it. Both are true; the log line is the better evidence and is newer.
- **`r.Streamline.DLSSG.*` is in the ini** (`DefaultEngine.ini:536,543,547`) and the module
  depends on `StreamlineDLSSGBlueprint` (`GrandpaNight.Build.cs:29`) with a 7-line comment at
  `:23-28` explaining there is no cvar for the mode. **The report never mentions the DLSSG/FG lane.**
- **The `DLAA` caveat is now measured twice**: `log:3061` `ScaleX=1.000000, NGXPerfQuality=DLAA(5)`,
  and the report's own §0.13.9 item 9 keeps it open. Good — keep it open, it is real.

### 2.4 The navmesh fix — **the report says it is unfixed; it is fixed**

Report `:1204-1208` and §9 item 4 `:1364` both say *"Nothing is authored in
`NavigationSystemV1 > SupportedAgents` yet."* That is now **false**:

```
DefaultEngine.ini:797  !SupportedAgents=ClearArray
DefaultEngine.ini:798  +SupportedAgents=(Name="Default",…NavDataClass="/Script/NavigationSystem.RecastNavMesh",
                       AgentRadius=44.000000,AgentHeight=192.000000,AgentStepHeight=45.000000,…)
NightWithGrandpa_2.log:2941  RebuildAll building NavData: Name Default class
                           /Script/NavigationSystem.RecastNavMesh agent radius 44.0
```

> 🚨 **Corrected 2026-09-29 (class E — right line number, wrong file).** This block cited
> `NightWithGrandpa.log:2981`. That is the **live** log, and its `:2981` is
> `LogCore: Display: InsightsEditor module auto-connecting to local trace server...` — **not** the
> bake. `:2981` *was* correct in the **ten 23.x backup logs** (verified in all ten earlier the
> same day) — but ⚠ **all ten have since been deleted by the editor's own rotation, roughly one
> file per 90 s.** The citation that survives is **`NightWithGrandpa_2.log:2941`**, verified
> twice in this session. **Always name the full filename — and re-check it still exists**, or the
> citation is dead on arrival. ⚠ The live
> `NightWithGrandpa.log` is a moving target: its bake line read `:2997` early on 29.09 and
> `:2990` later the same day. Do not cite the live log by line number at all.
The ini even carries the full correction narrative at `:738-764`, including the `RecastNavMesh.cpp:4246`
quote and the note that a bare `+` would leave index 0 at the 35/144 default. **§0.13.9 item 4 must
be struck and replaced with the closing evidence.** Note the report's own framing was right: the fix
went into the correct section, and the `ClearArray` is present.

### 2.5 The audio 24-bit work — **the report predates an entire audio subsystem**

`Select-String` on `BUILD_REPORT.md` for `GNAudio24`, `GNSpatialDownmix`, `GNAudioPlayMap`,
`AudioExtensions`, `UGNFloatProceduralWave` → **0 hits each.** The report's audio section
(`:475-555`, §0.11.4) describes a project where *"24-bit is rejected outright"*, *"zero audio is
imported"*, and *"the blocker is wiring"*. All three are now historical:

| What exists | Evidence |
|---|---|
| `UGNFloatProceduralWave` + `UGNAudio24Subsystem` — a genuine 24-bit / 48 kHz C++ read feeding 32-bit float into the mixer, because a 24-bit master is **not** importable | `GNAudio24.h:88,105`; header `:1-8` states the reason outright |
| `UGNSpatialDownmixEffect : USoundEffectSubmixPreset` + kernel — the 7.1→binaural fold, written because the engine's own `ToStereoMatrix` zeroes LFE and attenuates centre 3.01 dB | `GNSpatialDownmix.h:431,469`; `GNSpatialDownmix.cpp`; `Research/verify_wave2_claims_2026-09-29.md:118-123` |
| `UGNAudioPlayMap : UBlueprintFunctionLibrary` — the night-beat map, `FireBeat` wired at `GrandpaNightGameMode.cpp:1492,1529,1539,1550-1551,1567` | `GNAudioPlayMap.h:140` |
| `UGNAudioDirector` — 61-clip registry, 18 footstep variants over 3 surfaces, 12 one-shots, 3 beds | `NightWithGrandpa_2.log:3252` |
| Head-radius correction 0.12 m → **0.0875 m** (Woodworth), with derivation in the comment | `Research/verify_wave2_claims_2026-09-29.md:127-141` |
| 12 MIT ACE-Step music cues rendered and format-verified | `Audio\Music\*.wav` = 12; `Audio\Rendered\GN_MUSIC_*` = 7 masters incl. the **12-ch archive** |
| 17 dead ini keys replaced with real ones (`+QualityLevels=MaxChannels=8`, `DefaultOcclusionCheckInterval=0.05`) | `DefaultEngine.ini:620,625`; `verify_wave2_claims:99-116` |
| Halo on the 10 MUSIC projects, removed from the 20 SFX — owner's routing rule, verified by scanning every `.rpp` | `verify_wave2_claims:165-183` |

**Report rows that are now FALSE and must be re-struck:** `:483` (24-bit rejected — true of the
*importer*, false as a project statement), `:545`/`:1047-1050`/`:1330` (zero audio in `Content/`),
`:712-714` (§0.11.8.11), `:1330` (outcome 11).

### 2.6 Test-suite counts — **the report has no test count at all**

Zero hits for `49 passed`, `52 total`, or any test tally. The facts:

| Metric | Value | Evidence |
|---|---|---|
| Test files | **7** (`.cpp` + `GNTestAccessors.h`) | `Source\GrandpaNight\Tests\` |
| `IMPLEMENT_SIMPLE_AUTOMATION_TEST` (+`_PRIVATE`) | **76** | per-file: AudioDirector 8, Chase 12, FearTools 14, NitMath 21, ThreatCollision 6, Subtitle 8, TerminalState 7 |
| Distinct test names last enumerated | **68** | `_staging\test_names.txt` (28.09 12:38 — **7.5 h older than the newest test file**, `GNTerminalStateTests.cpp` 29.09 03:36) |
| Last reported run | **49 passed / 3 failed / 52 total**, up from 40/12 | `wave3_findings_2026-09-29.md:160` — **UNVERIFIED**: no automation result line survives in any of the 13 `Saved\Logs\*.log`; `Select-String "LogAutomationCommandLine\|AutomationTest:.*(Succeeded\|Failed)"` → 0 hits everywhere |
| Root cause of the 3 failures | harness artefact — automation worlds have no `UGameInstance`; the same transitions succeed in real PIE | `wave3_findings:77-104`, and `NightWithGrandpa_2.log:3373` `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.004` |

**68 vs 76 is itself the finding**: `test_names.txt` predates the newest test additions and cannot be
the current roster. A fresh enumeration is the closing action, not a re-read of that file.

### 2.7 Other absent subsystems the report never mentions

| Subsystem | Evidence |
|---|---|
| `UGNFearTools` — battery/listen/peek verbs, 14 tests | `Tests\GNFearToolsTests.cpp`; report has **0** hits for "GNFearTools", "battery", "sprint", "stamina", "peek" |
| Chase system — `CHASE_1`/`CHASE_2` beats, drain plan, fall-death, 12 tests | `Tests\GNChaseTests.cpp`; `GrandpaNightGameMode.cpp:1539-1551`; report has 2 incidental "chase" hits |
| Stamina sprint with the exhaustion-frame fix | `wave3_findings:161-163` — `ApplySprintGait` was called before the pool was spent |
| 3 Sequencer-blocked cutscene cues + 5 stinger/state `SoundWave`s now in `Content` | `Content\Audio\Music\CS_*.uasset`, `STG_*.uasset` |
| Cloth split: **cloak IS simulable (824 boundary edges, 10 loops), hood is NOT (0 boundary edges)** — written out, measured | `_staging\blender\out\cloth_split_report.json` → `"GN_Cloak_Sim": "SIMULABLE: has a free hem"`, `"GN_Hood_Rigid": "NOT simulable: no free rim"`; `GN_Cloak_Sim_PinFix.fbx` 28.09 15:46 |
| AAA detail assets: `GN_Metal` + `T_GNMetal_{BaseColor,Normal,ORM}`, `T_GNCloth_{BaseColor,BaseColor_Dark,Normal,ORM}` | `Content\GN_Character\` — report has **0** hits for "PBR", "GN_Metal" |
| 19-body PhysicsAsset rebuild **attempted and failed** — 17 read-back mismatches, not saved | `physics_apply_report.json` → `"NOT SAVING -- 17 failure(s)"`, `"conclusion_holds": false` |
| Newest Blender scene is **`GN_Endo_v46_ClothPrep.blend`**, output `GN_Endo_v47_ClothSplit.blend` | `Art\WIP\` listing; `known-false-claims` §17 froze the record at **v44** — that row is now stale too |
| Park visual gate: first genuinely readable Park frame + a transform-sweep returning **zero** floating/tall actors | `Saved\shots\park_w3_01.png` 29.09 02:49; `wave3_findings:106-156` |

---

## 3. The 12 project OUTCOMES — where the report has NO evidence

The outcome list is `tpdo.txt:3274-3307` (12 numbered items, "ALL true at completion"). Mapped
against `BUILD_REPORT.md` as it stands:

| # | Outcome (`tpdo.txt`) | Report evidence | Verdict |
|---|---|---|---|
| **1** | Build exit 0, MSVC `/O2 /GL /LTCG` full LTO, no compiler/ABI failures, **BUILD_REPORT.md current** | §0.12.1 proves exit 0 for the **27.09** build; §1.3 proves `/GL`+`/LTCG` (still true). **But the report is not "current"** — 4 days stale, wrong DLL size, missing three later failures and their fixes | ⚠ **PARTIAL.** The build half holds; the **"BUILD_REPORT.md current" half fails by definition** — this document |
| **2** | D3D12 SM6 + Agility SDK stable in-editor under sustained RT; RT + PT + Lumen HW-RT user-selectable; Nanite on | **ZERO.** 0 hits for D3D12 / SM6 / Agility. The log lines exist and are quoted in §2.2 above | ❌ **NO EVIDENCE** |
| **3** | NVIDIA stack in menu: Reflex, DLSS 4.5 SR L + RR F, MFG/DMFG verified, Ampere limits documented, Lumen software fallback | §4.1 / §7.3 get the **cvar** verdicts right and cite `log:650-654, :2813, :2842, :3643`. **But:** those line numbers are from the 26.09 log; the current log has them at `:650-654, :2911, :2937, :3061`. **"In menu" is unevidenced** — §0.13.7 row 13 says the settings menu is **not built**. FG mechanism (`log:1515,1546,1637`) and `r.Streamline.DLSSG.*` are absent | ⚠ **PARTIAL — cvar half proven, menu half unevidenced, line numbers stale** |
| **4** | Four playable levels, no greybox | §0.13.7 row 1 says **2 of 4, "do not exist as `.umap` at all"**. **All four `.umap` now exist.** No-greybox: §0.13.7 row 2 correctly says `UNVERIFIED` both ways; `park_w3_01.png` (29.09 02:49) is newer than that verdict and a transform sweep found zero defects | ❌ **NO EVIDENCE** — and the report actively states the opposite |
| **5** | PIE loop verified: threat AI navigates/approaches with audio cues; listen/peek/flashlight-battery; timer to dawn; jumpscare/death; win/lose; main menu + pause + settings; 2 chases w/ stamina sprint; 3 Sequencer cutscenes w/ TTS | **PIE HAS NOW RUN** — `NightWithGrandpa_2.log:3248-3254` (`Created PIE world … UEDPIE_0_L_ParkNight`), `:3302-3304` (threat state Wander + anim resolve + play), `:3312` (subtitle widget in viewport), `:3333/3340/3342` (both chases start and end), `:3373` (`night survived state=Win`), `:3374` (`DawnWin` beat). The report's §0.13.7/§9 and `known-false-claims` §12 both say **"PIE has never run — 0 markers across 12 logs"**. My sweep of **13** logs returns **7 PIE markers**, all in `NightWithGrandpa_2.log` | ❌ **NO EVIDENCE, and the report's own "never-PIE" premise is now refuted** |
| **6** | All 44 XTTS lines playable in-engine RU/EN with synced subtitles; language switch | §0.9 covers the *parse* bugs (good history). Nothing since. 44 WAVs on disk, VoxCPM2 pack (`GNVoiceSubsystem.cpp:61`), subtitle widget in viewport at `NightWithGrandpa_2.log:3312`. Language switch: `SubtitleWidget` present, `GNSubtitleTests` 8 tests — no report coverage | ❌ **NO EVIDENCE** |
| **7** | Grandpa → FBX → UE SkeletalMesh wired to `GNThreat`; eyes-gate every iteration; PIE anim verification | §0.3/§0.7 are 26.09 and marked pixel-verified. **PIE anim verification is new**: `NightWithGrandpa_2.log:3303-3304` `threat anim resolve state=Wander seq=GN_Grandpa_Anim_GN_Endo_GN_Idle looping=1` + `threat anim play … len=2.97s mode=1 live=…`. Eyes-gate shots newer than the report: `Saved\shots\eyes_closeup_a1/b1`, `eyes_lit_front{,2,3}` 29.09 03:45–03:59. Mask fix: `antag.png` still unresolved per `:1327` | ❌ **NO EVIDENCE** for the current state |
| **8** | HDR nits calibration screen (paper-white/peak) + SDR fallback | §0.13.7 row 17: "**Never launched**, uncalibratable." Half-wrong: `UGNNitCalibrationWidget` **exists** (`GNNitCalibration.h:548`) and `GNNit` has 21 tests. The genuine blocker — neither display confirmed HDR-capable — stands | ❌ **NO EVIDENCE**, and the "never launched" half is **false** |
| **9** | Chaos Cloth hood/cloak (tattered, sim only in frame) | §0.13.7 row 6: hood is a sealed shell, 0 boundary edges. **Still exactly right for the hood** (`cloth_split_report.json` → `GN_Hood_Rigid … "NOT simulable"`), **and the cloak was split out as simulable** (824 boundary edges, 10 loops, `GN_Cloak_Sim_PinFix.fbx` 28.09 15:46) — the report has no trace of the split. `GN_Cloth.uasset` is still `BLEND_Opaque` (string scan: `BLEND_Opaque` present, `BLEND_Masked`/`TwoSided`/`ChaosClothAsset` **absent**) | ⚠ **PARTIAL** — the hood analysis holds, the cloak's 27/28.09 resolution is missing |
| **10** | AAA detail pass (metal/cloth/skin) | **ZERO.** Report has 0 hits for PBR / GN_Metal / detail-pass. On disk: `GN_Metal.uasset`, `T_GNMetal_{BaseColor,Normal,ORM}`, `T_GNCloth_{BaseColor,BaseColor_Dark,Normal,ORM}` | ❌ **NO EVIDENCE** |
| **11** | GDD.md + README.md: setup, controls, full free-asset provenance | §0.11.6 controls row is **line-number stale by ~78** (`:613`, `:619-628`, not `:535`, `:541-550`); §0.11.7 provenance is 27.09 and predates the voice-pack switch to VoxCPM2 and the 12 MIT music cues. `known-false-claims` §16 says `Audio\Voice_Upgrade\` "does not exist at all" — **it exists** (7 subdirs incl. `voxcpm2`, `_archive_xttsv2_cpml_20260928`) | ⚠ **PARTIAL / partly false** |
| **12** | Audio per plan: MetaSounds, 7.1.4 mix, reverb zones, rain/wind loops; REAPER + Halo Upmix + FabFilter | §0.11.4 is the 27.09 snapshot: *"24-bit rejected outright"*, *"zero audio imported"*, *"no MetaSound"*. All superseded — see §2.5. **61 audio assets now in `Content/`**, a `UGNSpatialDownmixEffect` fold, a 61-clip director playing in PIE, a 12-ch archive master, Halo routed per the owner's rule on 10/30 projects, `GNAudioPlayMap` beat firing. ⚠ Zero `MetaSoundSource` assets exist — the plan's MetaSound half is genuinely unmet, and the report's "no MetaSound" is the one audio sub-claim that survives | ❌ **NO EVIDENCE** for the current state |

**Count: 9 of 12 outcomes have no evidence in `BUILD_REPORT.md`** (2, 4, 5, 6, 7, 8, 10, 12 fully;
plus 1, 3, 9, 11 partial). Three of those nine (4, 5, 12) are cases where the report **states the
opposite of the truth**.

---

## 4. Correction plan — ordered, with the file/line to touch

Ordered by blast radius. Every step is a **mark, not a delete** — the project's own rule
(`known-false-claims.md` standing rules 1, 2, 8).

### Step 0 — one new section at the top, above §0
Add **§0.0 — CURRENT RECEIPT, 2026-09-29**, ~40 lines, and add a pointer in the `:10-20`
"Where to look" block. Contents: engine 5.8.3/CL 58210709; `Result: Succeeded` 29.98 s
(`Log.txt:115-116`); **DLL 1 946 624 B / 2026-09-29 03:37:16**; toolchain VS2022 14.44.35228 /
MSVC 14.44.35207 / SDK 10.0.22621.0 (`Log.txt:48-50`); `/Ox /Ot /GF /GL` + `/LTCG` (rsp); 76 tests
in 7 files; **271 `.uasset` + 4 `.umap`**; 61 audio assets; navmesh **44/192 baked**
(`NightWithGrandpa_2.log:2941`; the live log's line number moves);
D3D12 SM6 + Agility SDK (`log:546-563`); DLSS SR/RR/Reflex live
(`log:2911,2937,3061`), FG declined at runtime (`log:1546`).
**This single addition closes outcome 1's "current" requirement.**

### Step 1 — strike the four rows that assert the opposite of the truth
| Row | Change |
|---|---|
| `:1320` (outcome 1, "2 of 4 … do not exist") | Mark superseded; all four `.umap` exist with sizes. Keep the old text. |
| `:1047-1050`, `:545`, `:712-714`, `:1330` ("zero audio") | Mark superseded; 61 audio `.uasset` + 61 `Audio_Lossy`, director playing at `NightWithGrandpa_2.log:3252,3308-3309,3311`. |
| `:1204-1208` and §9 item 4 `:1364` (navmesh "nothing authored") | Mark **CLOSED**; cite `DefaultEngine.ini:797-798` + `NightWithGrandpa_2.log:2941` `agent radius 44.0`. |
| `known-false-claims.md` §12 "PIE has never run" | **This is the highest-value edit in the whole report and it is in the sibling file.** 7 PIE markers in `NightWithGrandpa_2.log:3248-3254`. The retraction's *method* was right; its *conclusion* is now false. Marking it here also un-breaks every "it fails in PIE" claim downstream. |

### Step 2 — close the four `UNVERIFIED` rows that are now closable
- `:2303` DLL size → 1 946 624 B, measured. **Delete the `Get-Item` instruction** — it has been
  carried three passes and the answer now exists.
- `:1204`/§9 item 4 navmesh → closed (§1.4 above).
- §9 item 6 (park roster) → partially closed by `park_w3_01.png` + the transform sweep; keep
  `UNVERIFIED` for the *lighting* half (no contact shadows), which is the real remaining finding.
- `:1308` `L_FactoryNight` mesh census → `Content\Art\Factory\` holds 11; still needs an in-editor
  missing-package check, so keep `UNVERIFIED` but update the file list.

### Step 3 — refresh the line-number citations (mechanical, 20 min)
`DefaultEngine.ini`: `:441-442`→`:577-578`; `:360`→`:485`; `:341`→`:408`; `:26` stays;
`gc.AssetClustreringEnabled` `:306`→`:713`.
`GNCharacter.cpp`: `:535`→`:613`; `:541-550`→`:619-628`; `:110`→`:130`; `:151`→`:171`;
`:160-166`→`:180-186`; `:168-187`→`:188-207`; `:209`→`:229`.
`NightWithGrandpa.log`: `:2813`→`:2911`; `:2842`→`:2937`; `:3643`→`:3061`; `:2526` (Lumen
`LightingMode` refusal) → **re-verify or drop**; `:341` and `:2533` (`r.Shadow.Virtual` ignored) →
`:963-971` now shows the VSM block landing.

### Step 4 — add the two new build-defect rows §0.12.3 lacks
Append to the seven-row table as **h** and **i**, keeping the format:
- **h** — `BlueprintReadOnly should not be used on private members` (`ubt_wave3.log:11`) — a UHT
  semantic error, not a C++ error; it aborts before a single `.cpp` is compiled.
- **i** — `LNK2001 … IAudioProxyDataFactory::CreateNewProxyData` (`ubt_wave4b.log:30-31`) — fixed
  by `AudioExtensions` in `Build.cs:68`, derivation at `:55-67`. **This is the same class as row g**
  and is the strongest argument in the file for "a header-only check cannot find a link error".

### Step 5 — add the missing §2.2/§2.5 subsections
A **D3D12 SM6 + Agility** block (8 log lines, quoted verbatim in §2.2 above) and an **audio-24-bit
substrate** block covering `GNAudio24`, `GNSpatialDownmix`, `GNAudioPlayMap`, `UGNAudioDirector`
(table in §2.5). Both are pure additions — the report currently has no section for either.

### Step 6 — add a test-count row
Insert into §0.13.7 as its own row: **76 automation tests in 7 files**, per-file breakdown;
`test_names.txt` is **stale by 7.5 h**; last run **49/3/52, UNVERIFIED** (no result line survives in
any of the 13 logs). Closing action: re-enumerate and capture the result line to a file.

### Step 7 — resolve the §0.8 floor gap
4 passes have now carried it as an open contradiction against a measurement that refutes it
(`known-false-claims.md` §13, `CLAIMS_LEDGER.md:1891-1906`). One MCP `get_bounds` + `get_actor_scale3d`
on `StaticMeshActor_10` closes it. Until then, mark it **"contradicted by measurement, not
re-measured"** rather than leaving it as a live defect.

---

## 5. What this audit did NOT establish

Marked `UNVERIFIED` rather than guessed, per `known-false-claims.md` standing rule 2.

1. **Whether the 3 failing tests still fail.** No automation result line exists in any of the 13
   `Saved\Logs\*.log`. The 49/3/52 figure is from `wave3_findings_2026-09-29.md:160` and is
   **self-reported**.
2. **Whether the 12 `.uasset` crash bundles share a root cause.** Types and dates are read from
   `CrashContext.runtime-xml`; no dump was decoded. The 2 `DEVICE_HUNG` bundles remain undecoded
   and the Nsight decoder is still available.
3. **The factory floor gap.** No MCP call was made; §0.8 is neither confirmed nor struck.
4. **Whether `L_FactoryNight` carries a missing-package reference.** Requires opening the map and
   reading the Message Log. `Content\Art\Factory\` has the 11 assets; that is all that is known.
5. **Whether DLSS actually upscales.** `log:3061` reports `ScaleX=1.000000, NGXPerfQuality=DLAA(5)`
   at `ScreenPercentage 100` — DLAA at native, not SR. Unchanged and still open.
6. **Whether either display is HDR-capable.** No WMI/hardware query was run in this lane.
7. **Whether the current build's exit code was 0 at the shell.** UBT's log carries no exit code.
   `Result: Succeeded` is verified; `$LASTEXITCODE` is not.
8. **Whether the Sequencer event-key limitation still holds in 5.8.3.** Carried from
   `sequencer_event_track_workaround.md:12-18`; the three `CS_*` assets are `SoundWave`s, so the
   limitation is consistent with disk but was not re-derived from engine source.

---

## 6. Files this audit read but did not modify

`BUILD_REPORT.md` · `AGENTS.md` · `docs/topic/known-false-claims.md` · `Research/DOCS_TRUTH_AUDIT.md` ·
`Research/verify_wave2_claims_2026-09-29.md` · `_staging/build/wave3_findings_2026-09-29.md` ·
`_staging/build/ubt_wave{3,3b,3c,4,4b,4c}.log` · `_staging/test_names.txt` ·
`_staging/blender/out/{cloth_split,physics_apply}_report.json` ·
`Binaries/Win64/*` · `Intermediate/.../*.rsp` · `Content/**` · `Source/**` ·
`Config/DefaultEngine.ini` (read only) · `Saved/Logs/*.log` (13) · `Saved/Crashes/*` (12) ·
`UnrealBuildTool/Log.txt` + 7 backups.

**Not touched:** the editor, UBT, git, `Config/`, and `BUILD_REPORT.md` itself.
**Created:** this file only — `E:\GNight\Research\buildreport_gap_2026-09-29.md`.
