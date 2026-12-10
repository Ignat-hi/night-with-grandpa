# Rendering and DLSS

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> **Truth pass 2026-12-09 (w19 docs lane).** Re-pointed against the UE 5.9 tree and the merged w18
> receipts. ⛔ **The 2026-09-30 backup log this file used to anchor the NVIDIA stack is no longer on
> disk** (checked this session — `Saved/Logs/NightWithGrandpa-backup-2026.09.30-23.50.59.log` is
> absent). Every §2 line is re-anchored to **`_staging/dlss_game_preset12.log`** (2,735 lines,
> preserved, committed in `2249ad2`), read line by line this session. The worktree was being edited
> concurrently during this pass — line numbers are a snapshot; re-locate by symbol.
> Related: [`known-false-claims.md`](known-false-claims.md) · [`build-and-toolchain.md`](build-and-toolchain.md)

## 1. Hardware targets and quality tiers

> **Every target must be able to run a *different renderer*, not one renderer with different
> checkboxes.** Set by LO 2026-09-25.

| Target | CPU | GPU | VRAM | Renderer | Upscaler |
|---|---|---|---|---|---|
| **Ultra** | 2700X Plus | RTX 5080 | 16 GB class | `sg.*@3` + ResQual 100. Nanite + Lumen HW-RT + VSM + HW-RT shadows/reflections + DLSS SR/RR + **DLSS FG (MFG)** | DLSS Quality/Ultra |
| **High** | R7 5700X3D | RTX 5070 | 8 GB class | `sg.*@3`. Same + DLSS FG (Ada/Blackwell — available) | DLSS Balanced |
| **Medium** | i5-12400F | RTX 4060 | 8 GB | `sg.*@1`. Nanite + Lumen (Irradiance Volume — the cheapest final gather) + VSM, **no FG**, lower RT shadows | DLSS SR/RR |
| **Low** | i5-12100F | **GTX 1080** | 8 GB | ⛔ **RETIRED 2026-12-08 (owner ruling #5)** — will not run this build. `sg.*@0` remains the floor for **SM6 hardware without RT cores** (GTX 1660 / RTX 2050 class) | TSR |
| **Reference (dev)** | i7-12700 | RTX 3070 | 8 GB | Ampere: Nanite + Lumen HW-RT + VSM work, **FG unavailable**. `sg.*@2` is the declared default | DLSS SR/RR *(work; see the DLAA caveat)* |

**Dev box, read from the log** (`_staging/dlss_game_preset12.log:25`, `:540`, `:541`, `:566`,
`:1226`): i7-12700 / RTX 3070, **8017 MB** dedicated VRAM, feature level 12_2, SM 6.7,
`D3D12 ray tracing tier 1.1 and bindless resources are supported`, **driver 617.14**
(internal 32.0.16.1714), Windows 11 25H2 (10.0.26200.9550). ⛔ The `616.92` this line used to carry
was the **crash-dump** driver, not the dev-box driver (§6).

### 1.1 ⛔ The Low target is a dead end, and the owner has now retired it

LO set Low = `i5-12100F + GTX 1080`. **That pair cannot run this project, and no config changes
that.**

GTX 1080 is Pascal, compute capability 6.1, i.e. **SM 5.1**, and the project **cooks only SM6
shaders**. `Config/DefaultEngine.ini:16-19` (re-read this session):

```ini
-D3D12TargetedShaderFormats=PCD3D_SM5
+D3D12TargetedShaderFormats=PCD3D_SM5
+D3D12TargetedShaderFormats=PCD3D_SM6
-D3D11TargetedShaderFormats=PCD3D_SM5
```

No Nanite, no Lumen, no VSM, no hardware RT, no DLSS (DLSS requires RT cores) — and not even an
SM5 shader to build it with. **Device Profiles cannot help**, because the SM6 filter is not
configurable: it needs either a separate SM5 cook or a target change.

✅ **The target change was ruled 2026-12-08 — `_staging/roadmap/owner_rulings_2026-12-08.md:13`
(row 5): "Accept SM6-only. The 1080 is retired from supported targets; no SM5 cook."** That closes
the open decision this section used to carry. No engine work is owed; the README's target rows are
amended by the docs line, and `sg.*@0` stays as the SM6-without-RT floor. Analysis of the original
pairing: `Research/SCALABILITY_TIERS.md` §1.

### 1.2 What was actually built

`Config/DefaultScalability.ini` (11 `sg.*` groups × levels 0–3) and
`Config/DefaultDeviceProfiles.ini` (`Windows_D3D12` / `WindowsEditor_D3D12`).
Layout: `0` = Low floor for **SM6-capable hardware without RT cores** (TSR, CSM 512, Lumen off,
400 MB pool, foliage 0.2) · `1` = Medium · `2` = **Reference, the declared default on this box** ·
`3` = High and Ultra. Validation: 650 keys, 0 invalid, 7 cross-level (disclosed in the file).

> ⚠ **The box actually boots at `sg.*@3`** — the High/Ultra preset — **not the Reference `@2` the
> device profile claims.** Twelve `sg.*` groups all apply at `@3`
> (`Research/rtx_kit_ue58_adoption_map.md:334-346`); neither the editor device profile nor
> `[ScalabilitySettings]` states a level. **Consequence: no frame-time measured on this box can
> be attributed to the Reference tier.** Close it with
> `Get-Content "E:\GNight\Saved\Config\WindowsEditor\GameUserSettings.ini" | Select-String 'sg\.'`
> plus `GetAppliedScalabilityLevel()` — declared at `GNGameUserSettings.h:1031`, defined at
> `GNGameUserSettings.cpp:1161` (worktree, this pass). The `@3` vs `@2` attribution is still an
> open gap in `docs/ROADMAP.md` §6.5 (GAP-15).

### 1.3 The upscaler is TSR, not DLSS

`EAntiAliasingMethod` (`E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Public\SceneUtils.h:44-52`,
re-read this session) has **no DLSS member**:
`AAM_None, AAM_FXAA, AAM_TemporalAA, AAM_MSAA, AAM_TSR, AAM_SMAA` (ordinals 0–5).

**TSR is mandatory as the base** — DLSS is enabled *on top of it* via
`r.TemporalAA.Upscaler=1`, not as a separate enum member. ⛔ **There is no
`r.TemporalAA.Upscaler=1` setting in `DefaultEngine.ini` at all** — the string occurs once, in a
comment at **`:432`** (*"not a fallback: r.TemporalAA.Upscaler=1 is what lets the DLSS plugin take
the…"*; re-read this session). The ini comment cites `DLSSUpscalerModularFeature.cpp:300-302`
directly: *"The TSR is required for the DLSS."* TSR does not require RT cores, which is also why it
remains the right choice for the no-RT floor. The base method is `r.AntiAliasingMethod=4`
(`DefaultEngine.ini:406`).

## 2. The NVIDIA stack — feature by feature, with log evidence

Re-anchored 2026-12-09. **One preserved file carries every line below:
`_staging/dlss_game_preset12.log`** (2,735 lines; `Log file open, 10/03/26 03:09:35`; RHI up;
committed in `2249ad2`). It is the same run that produced the DLSS preset receipt.

> ⛔ **The anchors this table used before are dead, and it is the same class of defect the project
> keeps recording.** The previous pass re-anchored every row to
> `Saved/Logs/NightWithGrandpa-backup-2026.09.30-23.50.59.log` and called it "preserved". It is
> **no longer on disk** (checked 2026-12-09), and the live `Saved/Logs/NightWithGrandpa.log`
> rotates on every launch. A preserved log is only preserved while it exists — re-check the path,
> not just the line.

| Feature | Status | Proof |
|---|---|---|
| **Reflex** | ✅ **working now** | `t.Streamline.Reflex.Enable=1` + `t.Streamline.Reflex.Mode=1` (`DefaultEngine.ini:597-598`, re-read this session); both log `deferred - dummy variable created` at boot (`.log:645-646`, `:658-659`) and then take: `RegisterStreamlineReflexHooks Enter` **`:2341`** / `Leave` **`:2353`**, `sl::ReflexState::lowLatencyAvailable=1` **`:2351`**, `NVIDIA Streamline supported 1` **`:2355`**. ⚠ **The prefix is `t.`, not `r.`** — `r.Streamline.Reflex.*` is the old Epic plugin's namespace; the ini's own note at `:588-592` says every doc that used it "was naming a cvar that does not exist in this install". ✅ **The old "no menu row" note is superseded:** `EGN_ReflexMode` exists (`GNGameUserSettings.h:314`) and the row is **WORKS** in the RHI population (`_staging/roadmap/ui_recount_receipt.md:55`); it is greyed under `-nullrhi`, which has no Streamline (`:27`) |
| **DLSS SR** | ✅ **works — but at 100% screen percentage this is DLAA, not SR** | `E:\GNight\Plugins\DLSS\DLSS.uplugin` VersionName **8.8.0-NGX310.9.1**, EngineVersion **5.9.0** (manifest read this session); loaded at `.log:529`; `NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1` **`:2328`**. **DLSS 4.5 has no cvar that selects a quality mode** — the plugin derives it from the render-resolution fraction. At `r.ScreenPercentage.Default=100` (`DefaultEngine.ini:289`) the log honestly reports `NGXPerfQuality=DLAA(5)`, `ScaleX=ScaleY=1.0` (`_staging\dlss_game_preset12.log:2534`). `r.NGX.DLSS.Preset=12` selects the **neural model**, not the mode. ✅ **Preset L is now genuinely applied** — same receipt line reads `NGXDLSSPreset=Preset L(12)`; fix commit `2249ad2`; the pre-fix retraction is preserved below |
| **DLSS RR** | ✅ **working, and the strongest line in the log** | `r.NGX.DLSSRR.Preset=6` (`DefaultEngine.ini:520`), `r.NGX.DLSS.DenoiserMode=1` (`:522`); `DlssRRAvailable = 1` **`:2314`**; and decisively **`:2329` `FDLSSDenoiserWrapper(Active) wrapping ScreenSpaceDenoiser`** — the denoiser is genuinely swapped, not merely switched on. Also `DenoiseMode=DLSSRR` in the created feature at **`:2534`**. ✅ The RR half (`Preset F(6)`) is proven in 38/38 observations and was never part of the SR preset defect |
| **NVIDIA Image Scaling** | ✅ **plugin installed and loading** | `E:\GNight\Plugins\NIS\NIS.uplugin` VersionName **8.8.0**, EngineVersion **5.9.0**; `NISBlueprint` loaded at **`:554`**, `FNISCoreModule::StartupModule Enter/Leave` **`:2334-2336`**. ✅ **The entry point is no longer `UNVERIFIED`**: `UNISLibrary` at `Plugins/NIS/Source/NISBlueprint/Public/NISLibrary.h:47`, `IsNISSupported()` `:55`, `SetNISMode(UNISMode)` `:79`. What is missing is **not the technology but the control surface**: not one `r.NIS*` cvar in any ini, not one line in `GNGameUserSettings`. **One `SetNISMode` call is all it takes.** This is the only honest upscaler for the no-RT floor — it needs neither RT nor Tensor cores |
| **DLSS Frame Generation** | ❌ **plugin present, hardware refuses** | Requested (`r.Streamline.DLSSG.Enable=1`, `DefaultEngine.ini:556`; `Saved\Config\WindowsEditor\GameUserSettings.ini:79` `FrameGenMode=Dynamic`, re-read this session); `RequestedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5), kFeatureDLSS_G (1000)` **`:1569`** against `SupportedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)` **`:1571`** and the same `LoadedFeatures` **`:1573`** — `kFeatureDLSS_G` is in neither list; `SLisFeatureSupported(kFeatureDLSS_G) -> (6, Result::eErrorNoSupportedAdapterFound)` **`:2164`**; `SLgetFeatureVersion(kFeatureDLSS_G) versionSL = 2.14.1, versionNGX = 0.0.0` **`:2165`**. ⚠ **The `:2167` line `flags FeatureRequirementFlags::eHardwareSchedulingRequired\|eVulkanSupported\|eD3D12Supported` is a declaration of what DLSS-G requires, not the reason this adapter was rejected — reading it as the cause inverts the log.** Ada/Blackwell only. Harmless on 5070/5080 — the request expresses intent |
| **Multi Frame Generation** | ❌ Blackwell-exclusive (RTX 50) — and **not verifiable on this box either** | `bIsDynamicMFGSupported` is **never populated**, because DLSS-G never loads on an RTX 3070 (`eErrorNoSupportedAdapterFound`, above) and MFG support is resolved through that path. **This is not a pending check — the question was already answered negatively.** The project *does* request the setting: `Saved\Config\WindowsEditor\GameUserSettings.ini:79` `FrameGenMode=Dynamic`. ⚠ Writing "unverified" here would be a false open item; writing "verified unsupported" on 3070 hardware would be a claim about hardware this box is not |
| **Streamline** | ✅ alive as a stock plugin | `Plugins/StreamlineCore/StreamlineCore.uplugin` VersionName **8.8.0-SL2.14.1**, EngineVersion **5.9.0**; `NVIDIA Streamline supported 1` at **`.log:2355`** |
| **SER / LSS** | ❌ not on Ampere | `_staging/dlss_game_preset12.log:1239` `NVIDIA Shader Execution Reordering NOT supported!`, `:1241` `LSS not supported on this device.` |
| **DeepDVC** | 🟡 loaded, not configured | `StreamlineDeepDVC` mounts at **`:409`**; `SLisFeatureSupported(kFeatureDeepDVC) -> (0, Result::eOk)` **`:2182`**; not one project cvar. **Leave it off** — there is no content it would move |
| **FSR (FidelityFX)** | ❌ **absent from this engine build entirely** | No FSR plugin in `E:\GNight\Plugins` (listed this session: DLSS, DLSSMoviePipelineSupport, NIS, Streamline, StreamlineCore, StreamlineDLSSG, StreamlineDeepDVC, StreamlineNGXCommon, StreamlineReflex), no `r.FidelityFX.*` anywhere. `IsFSRAvailable()` returns false; the three FSR enum rows in `GNGameUserSettings.h` are **dead by design** |
| **Collaborative Texture Filtering / OMM / NTC / NVIGI / RTXCR** | ❌ not in this engine build | No cvar, no integration, no plugin. OMM requires RT, and RT requires the kit, which is absent |
| **NRD** | 🟡 interface exists, NRD itself not compiled | `r.PathTracing.Denoiser.Name` defaults to `NNEDenoiser`, and the help text says plainly: *"It is the corresponding name registered by a **denoiser plugin**"*. ⚠ **`r.Lumen.Intersight` and `r.RayTracing.Denoiser` do not exist — do not write them into any ini** |
| **MegaLights** | 🚧 **off at boot, and 5.9 removed its software path** | The ini line was removed 26.09 as a `0x04` pin (`DefaultEngine.ini:214-216`). ⛔ **5.9 removed MegaLights software tracing**: `r.MegaLights.SoftwareRayTracing.Allow` does not exist in this engine version, and the only tracing switch is `r.MegaLights.HardwareRayTracing` (registered `MegaLights\MegaLightsRayTracing.cpp:148-153`, default 1), which `IsHardwareRayTracingSupported` requires to be nonzero — **so with it at 0 MegaLights cannot render at all**. The single owner is `GNGameUserSettings.cpp:2032-2033` (`EnableForProject` gated on Nanite availability, `HardwareRayTracing` on `bNeedsHW`); the per-tier writes at `:2148`/`:2154`/`:2163`/`:2171` set `EnableForProject` only. ⚠ Its own note still reads *"requires Hardware Ray Tracing, and does not support Directional Lights"* — **and the rainy sky IS a directional light**, so the feature's key scenario here is inapplicable |
| **VSM / RT shadows** | 🚧 **off at boot** | C++ default `0` on both; ini lines removed 26.09. The VSM **page budget is already set to 4096** (`DefaultEngine.ini` quality groups) — paying for what does not run. ⚠ `rt_evidence.md:80` ("RT shadows alive") is stale; it predates the line removal. ✅ **CORRECTED 2026-12-07:** `DefaultDeviceProfiles.ini:278-280` does **not** claim VSM is in the `sg.*` groups — it says the per-tier VSM cost *is* `r.Shadow.Virtual.Enable` in the `[ShadowQuality@N]` groups (0x02), which the menu outranks normally, and that no replacement value is pinned on purpose because those groups already scale `MaxPhysicalPages` 256/512/2048/4096. The old "claims … that is false" sentence described a version of the file that no longer exists |
| **RTX Kit 2026.3** | ❌ **NOT INSTALLED on this machine** | Searched `C:\` (depth ≤2), `C:\Program Files\NVIDIA Corporation`, `C:\ProgramData`, `E:\` — **no `RTX Kit` folder anywhere.** Installed NVIDIA presence: Nsight Compute 2025.1.0 / Nsight Graphics 2026.3.1 / Nsight Systems 2024.6.2 + 2026.4.1 / NVIDIA App / Texture Tools / FrameViewSDK. **These are tools, not an SDK. Do not assert RTX Kit is installed until you have found the folder and shown its contents.** If it exists it is a *research bundle* for neural rendering, **not** a DLSS plugin |

### 2.1 Verbatim proof, one preserved file

All line numbers below are from `_staging/dlss_game_preset12.log` (2,735 lines), read this session.

```
 529: LogDLSSBlueprint: Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1
 636: LogConfig: Set CVar [[r.NGX.DLSS.Enable:1]]
 637: LogConfig: Set CVar [[r.NGX.DLSS.Preset:12]]
 638: LogConfig: Set CVar [[r.NGX.DLSSRR.Preset:6]]
 639: LogConfig: Set CVar [[r.NGX.DLSS.DenoiserMode:1]]
 640: LogConfig: Set CVar [[r.NGX.DLSS.BuiltInDenoiserOverride:0]]
 645: LogConfig: CVar [[t.Streamline.Reflex.Enable:1]] deferred - dummy variable created
 646: LogConfig: CVar [[t.Streamline.Reflex.Mode:1]] deferred - dummy variable created
1239: LogD3D12RHI: NVIDIA Shader Execution Reordering NOT supported!
1241: LogD3D12RHI: LSS not supported on this device.
1384: LogStreamlineRHI: sl::Preferences::featuresToLoad = {kFeatureReflex (3), kFeatureDeepDVC (5), kFeatureDLSS_G (1000)}
1415: LogStreamlineAPI: Warning: ... Disabling DLSS-G since it is not supported on current hardware
1569: LogStreamlineRHI: RequestedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5), kFeatureDLSS_G (1000))
1571: LogStreamlineRHI: SupportedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)
1573: LogStreamlineRHI: LoadedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)
2164: LogStreamlineRHI: SLisFeatureSupported(kFeatureDLSS_G) -> (6, Result::eErrorNoSupportedAdapterFound)
2165: LogStreamlineRHI: SLgetFeatureVersion(kFeatureDLSS_G)  versionSL = 2.14.1, versionNGX = 0.0.0 -> (0, Result::eOk)
2167: LogStreamlineRHI: FeatureRequirements kFeatureDLSS_G: flags ...eHardwareSchedulingRequired|...eVulkanSupported|...eD3D12Supported
2314: LogDLSSNGXRHI: Get NVSDK_NGX_Parameter_SuperSamplingDenoising_Available -> (1 ...), DlssRRAvailable = 1
2328: LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1
2329: LogDLSS: FDLSSDenoiserWrapper(Active) wrapping ScreenSpaceDenoiser
2341: LogStreamline: RegisterStreamlineReflexHooks Enter
2351: LogStreamline: FStreamlineLatencyBase::IsStreamlineReflexSupported sl::ReflexState::lowLatencyAvailable=1
2353: LogStreamline: RegisterStreamlineReflexHooks Leave
2355: LogStreamline: NVIDIA Streamline supported 1
2534: LogDLSSNGXRHI: Creating NGX DLSS Feature ... NGXDLSSPreset=Preset L(12),
      NGXDLSSRRPreset=Preset F(6), NGXPerfQuality=DLAA(5), ... DenoiseMode=DLSSRR
```

⚠ The `Log file open, 10/03/26 03:09:35` stamp leads the in-log `2026.10.02-22.09` timestamps by
about five hours — the same two-clock offset the project records elsewhere. Do not read the two
stamps as one clock.

> ⛔ **RETRACTED 2026-10-03 — the `NGXDLSSPreset=Preset L(12)` half of that last line was
> previously cited at `log:3643`, and it had never been observed.** MEASURED across every `*.log`
> on disk at that time: **389** `NGXDLSSPreset=` lines, **all 389** reading `Default(0)`; only
> **4** lines in the whole tree read `Preset L(12)`, and **all four files open `Log file open,
> 10/03/26`**. (The brief's narrower sweep counted 239 preserved observations, likewise all
> `Default(0)` — the two figures differ by scope, not by contradiction.) **Cause, measured:**
> `GNGameUserSettings.cpp` wrote `0` over the ini's `12`, so the project was running DLAA's
> default neural model, not preset L — i.e. the line above was cited as proof of a state the game
> was not in. The same class's current comment records the measured refusal —
> `GNGameUserSettings.cpp:1457-1459`: *"NightWithGrandpa.log:2525 records the class requesting
> preset 0 and getting 12, because the ini outranked it"*; that log instance has since rotated and
> the quotation survives only in the source comment.
>
> ✅ **Preset L is now genuinely applied** — `2249ad2` ("Three real product defects found by audit,
> fixed and verified"; `git show --stat` read this session: `Config/DefaultEngine.ini`,
> `GNGameUserSettings.cpp`, `GNNitCalibrationWidget.inl`, and the 2,735-line preset log itself).
> **The RR half (`Preset F(6)`) was never part of this defect and stays valid** — it is proven in
> 38/38 observations. Do not carry the retraction onto it.

**Net verdict: DLSS SR/RR and Reflex work. NIS is installed and waiting for one call. FG/MFG
are hardware limits on this box, not configuration.** The full map with log lines and a column
per LO target: `Research/rtx_kit_ue58_adoption_map.md` §1, §3, §7 (846 lines, complete).

**Scoreboard across every settings toggle: 14 WORKS · 5 SILENTLY IGNORED · 1 NOT IMPLEMENTED · 2 UNVERIFIED** of 22 player-visible rows (17 discrete + 5 scalar), re-derived from source 2026-12-07 — `_staging/roadmap/ui_recount_receipt.md` §2 carries the per-row apply path; the bucket members are listed at `:146`. The earlier 14/1/4 counted API-level switches (`Research/rtx_kit_ue58_adoption_map.md:463-487`), not rows on the Settings page; the two counts are different units. Three of the four NOT IMPLEMENTED are deliberately read-only cvars.

### 2.2 ⛔ `deferred - dummy variable created` does NOT mean "dead cvar"

This is the single most repeated misreading in the project. The line literally means *"the write
is deferred"* — the value and its `SetBy` priority are held by a dummy and transferred to the
real cvar when it registers (`ConsoleManager.cpp:3326-3346`).

A plugin's cvar is not registered until the plugin module loads, and that happens **after** the
`[SystemSettings]` pass — so **every** plugin cvar in this project logged `deferred` and then
worked. **The project's own proof, from the same preserved log:** `t.Streamline.Reflex.Enable`
and `.Mode` log `deferred` at **`:645-646`** (and again at `:658-659`), and **`:2351`/`:2355`**
prove Reflex then enabled and Streamline then loaded.

**The other side of the coin:** `Set CVar` is written **only on change**
(`ConfigUtilities.cpp:388`), so a cvar already holding the target value is not logged at all.
**A boot log cannot establish the state of a cvar in either direction.** The only correct
method is **`SearchCVars <name>`** in the editor console, which gives the value and its
`ECVF_SetBy`.

> ⚠ **One Research file still carries the retracted rule as live guidance:**
> `Research/SCALABILITY_TIERS.md:275-282` asserts *"Anything matching `deferred - dummy variable
> created` is dead"* — exactly the rule retracted above (re-read this session; the rule is still
> there). The correct version is at `Research/SCALABILITY_AUDIT.md:98,200`. **When reading
> `SCALABILITY_TIERS.md` treat that paragraph as refuted.** It is a Research file and outside the
> documentation line's edit scope, so the correction is recorded here rather than applied there.

### 2.3 ⛔ cvar precedence — the trap, and the resolution that landed

This is the most important caveat for the settings menu, and it belongs **in the UI**, not hidden.

| Who writes the cvar | Priority | What it means |
|---|---|---|
| `r.NGX.DLSS.Preset=12` in `Config/DefaultEngine.ini:515` under `[SystemSettings]` (header `:405`) | **`ECVF_SetBySystemSettingsIni` = 0x05** | outranks a plain game-setting write |
| `UGNGameUserSettings` at the old priority, `ECVF_SetByGameSetting` = **0x03** | loses, and yields **silently** | this was the measured failure |
| `UGNGameUserSettings` **now**, `ECVF_SetByCode` = **0x0E** — `GNGameUserSettings.cpp:1491` `AAWritePriority` | wins over 0x05, loses only to a manual console command (0x10) | the fix |

The mechanism is not a guess; the ini says it in its own comment (`DefaultEngine.ini:452-462`):
a value in `[SystemSettings]` (0x05) is **stronger** than a code write at `SetByGameSetting`
(0x03), and the refusal is recorded at VERBOSE — i.e. **not at all**
(`ConsoleManager.cpp:293-297`).

**What was measured.** The class requested preset 0 while the ini held 12, and the class's own
read-back was the only instrument that could see the loss — quoted above at
`GNGameUserSettings.cpp:1458-1459` (measured this pass; the block that explains why 0x0E and not
0x03 opens at `:1448`, `AAWritePriority = ECVF_SetByCode` at `:1491`). The first pass of this document listed **three honest
options** (remove the ini pin; lock the row; promise nothing). ⛔ **All three are superseded: the
project chose a fourth, and it landed in `2249ad2`.** `UGNGameUserSettings` now escalates its
AA/DLSS writes to **`ECVF_SetByCode` (0x0E)** *when the player has taken ownership of the surface*
— `bGNDLSSSurfaceOwned`, persisted with a schema version (`GNDLSSOwnershipSchema`), so:
- a player who never opens the menu gets the ini's shipped default bit for bit — the class writes
  none of those keys while it does not own them (`GNGameUserSettings.cpp:1481-1489`);
- once the player chooses an AA/upscaling row (or Ray Reconstruction, or Restore Defaults), the
  class owns them at 0x0E and the ini's 0x05 can no longer override the menu
  (`GNGameUserSettings.cpp:2253-2264` `SetAAMode`, latch at `:2261`, schema stamp at `:2264`);
- the ini values stay unchanged on purpose — deleting them would silently ship DLSS off for the
  player who never opens the menu (`DefaultEngine.ini:464-471`).

The AA row is **WORKS** in the current per-row audit, and RR is **WORKS**
(`_staging/roadmap/ui_recount_receipt.md:51-52`). The general lesson stands and is the reason the
paragraph is kept: **any cvar that is meant to belong to the player must not live in
`[SystemSettings]` unless its owning writer escalates above 0x05.** The same conflict already cost
one row: `r.Lumen.HardwareRayTracing` had to be moved out of `[SystemSettings]` into
`DefaultScalability.ini` for exactly this reason (`DefaultEngine.ini:417-427`). And
`r.RayTracing` / `r.Nanite.ProjectEnabled` the menu **cannot touch at all** — they are
`ECVF_ReadOnly` (`DefaultEngine.ini:407-415` proves the refusal in the boot log).

### 2.4 The one live defect of the same class — corrected twice

⛔ **CORRECTED 2026-12-09 — the setting is still not in the file, and the pointer moved.**
**`r.Lumen.HardwareRayTracing.LightingMode`** was pinned to `0x04`; the pin was **REMOVED**, and
**`DefaultEngine.ini:140`** records it verbatim (*"AGENT 2026-09-27 - REMOVED
`r.Lumen.HardwareRayTracing.LightingMode=0` …"*). The string now occurs only in comments — the
removal note at `:140` and the two retry excerpts at **`:156`/`:159`**; the `:130`/`:146`/`:149`
this row used to carry are stale. The historical shape stands: the class wrote `0x03` and the
write was **silently discarded** (`log:2526`). Structurally identical to the DLSS row that was
fixed.

⚠ **And a 5.9 correction sits on top of it** (`DefaultEngine.ini:422-426`, read this session):
*"NOTHING IN THIS FILE DECIDES THE PRE-SETTINGS VALUE. In 5.9 the engine default is 1
(`LumenHardwareRayTracingCommon.cpp:21`), and `DefaultScalability.ini` does NOT carry this cvar —
it only sets `r.Lumen.HardwareRayTracing.HitLighting.Allowed`. … OWNER DECISION PENDING."* So the
pre-settings value on this build is the engine default, not an authored project choice.

## 3. FPS targets

**Unmeasured. There is not one benchmark in this project.** Any number below is a target, not a
result:

`[TARGET — UNMEASURED]` Ultra 1080p → 60+ fps · High 1080p → 60 fps · Medium 1080p DLSS-Balanced
→ 60 fps · Low 1080p without RT → 60 fps.

This is still an open gap in `docs/ROADMAP.md` §6.5 (GAP-12, "FPS targets never measured"); it
needs a running build, not a document pass.

## 4. HDR

**The code exists and is registered:** `[/Script/Engine.Engine]
GameUserSettingsClassName=/Script/GrandpaNight.GNGameUserSettings` — now at
`Config/DefaultEngine.ini:826` (re-read this session) — was added 25.09 (`BUILD_REPORT.md` §5).
Without it `GetGNSettings()` returned `nullptr` and every setting was dead. HDR fields persist to
`Saved/Config/WindowsEditor/GameUserSettings.ini` (`HDRDisplayOutputNits=1000` at `:33`/`:73`,
`HDRPaperWhiteNits=203.000000` at `:34`/`:74`, re-read this session).

### 4.1 ✅ The calibration screen EXISTS, RENDERS, and IS REACHABLE

`GNNitCalibrationWidget.inl` builds a real 4-step wizard, and it was captured to PNG on
30.09 (`Research/evidence/gn_calib_screen.png`, 56,091 B, viewed with the `read` tool). It
contains this body text:

> *"HDR is switched off in this build's configuration, so the game is calibrating in SDR. This is
> a project setting, not a fault in your display."*

**Reachability, re-measured from the worktree this session (2026-12-09; the wave is editing these
files concurrently — re-locate by symbol if a line has moved):**

| Link | Location |
|---|---|
| class registration | `GrandpaNightGameMode.cpp:902` **in the working tree** `Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass())` — the comment calls it "its only caller". ⚠ Committed HEAD `820b5bf` has the same call at **`:893`** (measured with `git show HEAD:…`); a concurrent lane has inserted lines above it, so name the tree you mean |
| settings-page row | `GNMenuWidget.cpp:3049` `AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary)` |
| dispatch | `GNMenuSystem.cpp:1240-1243` `case EGNMenuAction::NitsCalibration: … OpenNitsCalibration();` |
| definitions | `GNMenuSystem.cpp:1591` `SetCalibrationWidgetClass`, `:1598` `OpenNitsCalibration()` |

> ⛔ **RETRACTED 2026-12-09 — "the calibration screen is UNREACHABLE / `SetCalibrationWidgetClass`
> has zero callers / no menu row maps to `NitsCalibration`" is FALSE, and it was produced by a
> broken instrument.** The zero came from `grep '\.Action ='`, which **cannot** match an
> `AddRow(Action, Band)` call — the same default-instrument class of error this project records at
> `AGENTS.md` §6 item 3. The screen has been reachable in the shipped code; the earlier claim
> contradicted a test that was green in both suite populations. The retraction is kept rather than
> deleted because it stood as "corrected" for two months.
>
> The 2026-10-03 block that first "corrected" this section is therefore itself corrected: *"The
> corrected order of blockers is: no entry point → then config"* was **wrong on the first half**.
> There is no entry-point blocker. What remains true from it: the SDR body text had no
> player-facing receipt, and the string must not be cited as a warning players have read.

⛔ **And `r.AllowHDR` is `ECVF_ReadOnly` with default `0`, so the HDR branch of that screen has
ZERO runtime coverage** — it is a code path, not a verified behaviour. On this host that costs
nothing for calibration, because there is no HDR target to measure (§4.2).

Render verdict (the 3 questions in `AGENTS.md` §4.1, on the 2026-09-30 capture): it **renders**,
`Apply` is correctly greyed with no measurement taken, and it is **partly unreadable** — the
title/status text is clipped at the left viewport edge. ⛔ **The near-illegible light-grey
`0% 20% … 100%` tick strip belongs to the LOADING screen, not this one — the calibration screen
never had tick labels.** That strip is retracted from this section rather than deleted, because it
was mis-attributed here first. No packaged-run calibration coverage exists (ROADMAP lists it as
owed).

### 4.2 ✅ Why nits still cannot be calibrated — now measured, not `UNVERIFIED`

This machine has **two** displays, and the identities are the reverse of what this section used to
say: **`\\.\DISPLAY1` is the ACR KG271** (DisplayPort, 1920×1080 @ 143.981 Hz) and
**`\\.\DISPLAY2` is the GSM "LG TV"** (HDMI, 1920×1080 @ 60 Hz).

> ✅ **SETTLED 2026-12-07 — `_staging/roadmap/hdr_edid_receipt.md`, read this session.** **Neither
> attached display is HDR-capable at the EDID or driver/OS level.** Both 256-byte EDIDs parse
> cleanly with valid checksums and **lack the CEA-861 HDR Static Metadata Data Block (extended tag
> `0x06`)** — no ST 2084/PQ, no HLG — and the Acer also lacks the Colorimetry block; the LG lacks
> the HDMI Forum VSDB. Three independent instruments agree: `DisplayConfigGetDeviceInfo` reports
> `highDynamicRangeSupported=0`, `highDynamicRangeUserEnabled=0`, `activeColorMode=0 (SDR)` for
> both targets, and the SDR white level is 80.00 nits on each.
>
> **Consequence:** `r.AllowHDR=0` (`ECVF_ReadOnly`) is **not** the reason HDR cannot be calibrated
> here — the OS and the EDIDs say there is no HDR target. The SDR fallback is correct on this
> machine. The read-only CVar would only become the binding constraint if an HDR display were
> attached, because the OS bit would then flip but the CVar cannot be toggled at runtime.

⚠ **What the receipt leaves `UNVERIFIED`:** panel capability beyond what the EDID advertises (a
vendor-specific mode reachable only through the monitor OSD), actual PQ/ST-2084 presentation, and
why the Acer's 10-bit-capable input currently runs 8 bits per channel. None of these changes the
SDR conclusion.

Plan: `Research/hdr_execution_plan.md` (todo #14). ⚠ **The brief `Research/hdr_nits_ue58.md`
does not exist** (re-checked this session). ⚠ The plan claims "1 attached monitor" — there are
**two**.

## 5. Render gates — V5.5 status (2026-12-09)

**The gate is native vision via `Read`** — owner decision 2026-12-07; ask-eyes is a fallback, not
the gate (`docs/ROADMAP.md` §1). Every verdict below is judged by the three questions:
*does it render at all · can the player leave it · can the player read it.* A passing assertion is
a claim about a field; a render is the only claim about the screen.

### 5.1 The two RHI render reds — fixed, diagnosed, and sabotage-proven (`w12`)

The 2026-12-07 RHI suite carried three reds. Two were render tests, and both are now **Success** in
`_staging/testrun_renderfix3_rhi.log.copy` — loading at `:7930`, menu at `:8179` — inside the
**309 found / 308 Success / 1 Fail, MISSING 0** population (the single red is the by-design
chase-geometry test). Receipt `_staging/roadmap/w12_render_fix_receipt.md`, read this session.

**Loading screen — one real product shortfall + two instrument/stale-rule defects.** The pool
comment claimed 2.44:1 while the same camera measured **1.72:1**; w12 re-derived the ring RGB
empirically and the final run measures **`:7948` `pool peak 2.50:1 inside GNLoadingPoolRect
(asked for >= 2.40:1 and < 3.00:1), outermost ring 1.07:1, 156400 px drawn below 3:1 inside the
rect`**. The one-cluster rule was structurally unsatisfiable against the seven-ring alpha falloff
designed 2026-12-06 and was replaced by a rect-scoped rule; the rain band was re-derived from the
measured transfer (the loading camera applies a gamma-0.5 lift on top of the sRGB encode, so the
authored depths render as `(160,164,170)/(174,179,185)/(190,194,200)`, not 89/109/127). **The
assertion is load-bearing by sabotage:** pool reverted → `_staging/testrun_sab1_rhi.log.copy:7952`
`pool peak 1.63:1` and the test red at `:7953`.

**Menu — INSTRUMENT, the product was always correct.** The bar is drawn at **x = 72..74**, 3 px,
`(31,17,18)`, R−B **+13**, against the slab at x=75..80 `(12,13,16)`, R−B **−4**; the menu render
is byte-identical to the last green run. The probe reported `GetCachedGeometry()` = `0.0x0.0`
because `SWidget::Paint` is the only writer of `DesktopGeometry`
(`SWidget.cpp:1548-1549` — re-measured this session: exactly **one** assignment in the file,
`:1549`, against one read at `:1172`), and the widget it resolved had never painted. w12 found the deeper
cause and fixed it: `UWidget` caches its Slate widget in a **`TWeakPtr`**, and the test handed
`FWidgetRenderer` a temporary `TSharedRef`, so the tree died when the helper returned. Holding the
drawn root alive returns the real geometry `(72.0,232.2 3.0x56.0)`; the pixel claim now derives its
column from `GNMenuLayout::Spacing()` and stays relational. Sabotage arm 3 restores the lifetime
bug and the probe fails loudly with `cached SWidget NULL`. **No product menu code changed.**

> ⛔ **Do not carry the old diagnosis forward as the whole story.** The 2026-12-07 diagnosis
> (`_staging/roadmap/render_fail_diagnosis.md` §2.5) correctly said the 0×0 was not a statement
> about the framebuffer, but marked the exact instance mismatch `UNVERIFIED`. w12 measured it:
> the tree was dead, not merely unpainted. Both statements are preserved; the receipt supersedes
> the `UNVERIFIED`.

### 5.2 The w18 E2 wave — front-end 4/4 and HUD 4/4, judged by native `Read`

`_staging/roadmap/w18/w18_wave_receipt.md` §E2 (read this session); run log
`_staging/roadmap/w18/logs/w18_e2_frames_20261209-004806Z.log.copy`.

- **`UMG front-end=4/4 (scroll_proof=True) hud=4/4`** — `:4707`; `W18 E2 VERDICT: PASS` — `:4716`.
- Front-end frames: `menu_main`, `menu_settings_top`, `menu_settings_bottom`, `loading_screen`.
  The settings scroller is found **and scrolled to its end** through the `GetPageScroller()` C++
  seam added for this gate.
- **Native `Read` verdicts:** `menu_main_win.png` renders the title («Ночь с Дедом / Night with
  Grandpa», 1979) and three legible rows (Играть / Настройки / Выход); `menu_settings_bottom_win.png`
  shows the settings rows plus the RU controls legend with «Назад» on screen at the scrolled
  bottom. Both pass the three questions.
- **HUD 4/4**, each captured **on its own beat line** with the pawn state read back at capture:
  `hud_base` on `verb=hold-flashlight label=torch-drain … flashlight_on=True battery=0.997`;
  `hud_crouch` on `label=crouch … crouched=True`; `hud_chase` on `chase start beat=CHASE_1_YardSprint
  … chase_active=True battery=0.857`; `hud_listen` on `label=listen … listening=True
  flashlight_on=False` (the listen verb forces the torch off — the frame shows it).
- Frames live under `_staging/shots/w18/`.
- ✅ **The loading screen was captured and judged — CLOSED 2026-12-10.** `loading_screen_win.png`
  exists (the `new_object` route works after both documented 5.9 routes proved dead) and now
  holds a native-`Read` **PASS** on the three §4.1 questions: title/status/percent legible, no
  clipping, no light-on-light — scope: the 100 % state only, intermediate tick labels stay
  covered by the render test (`_staging/roadmap/w18/w18_wave_receipt.md` E2 addendum).
- ⚠ The capture route is the **window** frame (`CaptureViewport: returned no image payload` per
  frame; the UMG/`CaptureGameViewport` route answers nothing on this build). That is a recorded
  instrument limitation, not a gate failure — the window frame is what `Read` judges.

### 5.3 V5.5 proper — the materials eyes gate — still not run

V5.5 is defined in `_staging/roadmap/materials/README.md:209-214`: capture each level after the
ingest run and compare against pre-run frames; **a single TSR/DLSS frame is valid for gross
absence only**, because a data fix that changed nothing in the frame is on record
(`Research/level_mesh_repoint_2026-10-01.md:72-86`). The w17 materials lane ran the real ingest
**PASS 47/47** but **did not run the eyes gate** — no before/after captures
(`_staging/roadmap/w17_materials_receipt.md` **§7 item 1**, "V5.5 eyes gate not run — no pre/post
captures of Tower"; ⛔ its §5 is the *slot* gate, not the eyes gate — do not confuse the two). In
the w18 wave the slot dump passed 4/4 after
its instrument fix, but that is the **data** gate, not V5.5; no pre-run frames exist, so V5.5 is
after-only by necessity (`_staging/roadmap/w18_editor_wave_brief.md:151`). **The look remains
unjudged.**

## 6. GPU crashes and the RT soak — decoded, then scoped

### 6.1 The signature

**`Research/gpu_crash_decode_2026-10-01.md`, read this session.** Both retained `.nv-gpudmp`
bundles decode cleanly, and they carry an **identical fault signature 23 minutes apart**:

| field | both dumps |
|---|---|
| Graphics API | Direct3D 12 |
| **Driver** | **616.92** |
| **Device state** | **`Error_DMA_PageFault`** |
| **Access Type** | **Write** |
| **Client** | **Graphics Processing Cluster** |
| **Fault Type** | **Failed to translate the virtual address** |
| **GPU virtual address** | **0** |
| Engine reset / adapter reset | true / false |
| Adapter | `GA104-A` (RTX 3070) |

A **write** to **GPU virtual address 0** that fails to translate is a **null-pointer write on the
GPU**. Two identical signatures is **one code path**, not random hardware flakiness. The engine
recovered but the adapter did not, which is why the editor hangs instead of falling back. The
leading mechanism is on by default and recorded in a live boot log: bindless is enabled with
`Configuration=RayTracing`, initializing allocators with 32768 resource and 2048 sampler
descriptors; a descriptor that resolves to null is the textbook shape.

⚠ **The driver has moved.** The dumps are **616.92**; the dev box runs **617.14** (§1). So a clean
run today is evidence about **617.14**, not about the driver the crashes happened on.

### 6.2 Arm-1 soak — 4/4 nights, ~24.3 min GPU-active, and its real scope

`Research/rt_soak_arm1_2026-10-02.md`, read this session. Arm 1 = shipped baseline (RT requested,
bindless on): **4/4 full nights** on `L_ParkNight`, 364 s each, **~24.3 min GPU-active / 27 min
wall-clock**, **0 `RHIInterruptThread`**, **0 GPU-crash markers** across all 13,802 lines of four
preserved logs, 122 threat move requests, 16 chase beats; SM6, Agility SDK, bindless and RT
verified **from the log**. The harness reports `RAN CLEAN under sustained load` only when all
nights resolve, because an idle editor is not a soak.

**Three scope limits, and they are the claim:**
1. **It is not a longer session than the previous best** (27 min). It is *four complete nights with
   receipts preserved*, which is a different and better kind of evidence — a single window can
   hide a fault that appears on the second world load.
2. **It says nothing about 616.92.** It is evidence about 617.14.
3. ⛔ **It ran with `r.RayTracing.Scene.BuildMode = 0`, so it did not build an RT scene.**
   Measured in the source this session: `Config/DefaultScalability.ini:256` sets
   `r.RayTracing.Scene.BuildMode=0` inside `[GlobalIlluminationQuality@2]` (section starts
   `:211`), and the Reference tier maps to level 2 (`GNGameUserSettings.cpp:2092-2099`) — while
   `@0/@1` also set 0 and `@3` sets 1 (`DefaultScalability.ini:162-164`, `:206`, `:305`). The
   boot log's `Ray tracing is enabled (dynamic)` reports the **requested mode**, not a built
   scene (`RenderUtils.cpp:1032` prints neither BuildMode nor scene existence). The class now
   writes `r.RayTracing.Scene.BuildMode` from `bNeedsHW` (`GNGameUserSettings.cpp:2024-2064`,
   landed at HEAD), **but no post-fix RT soak exists** — the arm-1 result predates the fix and
   therefore certifies the bindless/RHI path under a non-RT-scene configuration, not sustained RT
   scene construction.

**Arms 2 and 3 (`-d3d12.Bindless=0`, `r.RayTracing=0`) are therefore not yet warranted** — they
exist to separate bindless from the RT configuration and earn their keep only if arm 1 faults. A
post-BuildMode-fix soak with RT actually building is the missing receipt.

**Crash-bundle census, for scope:** the 2026-12-08 triage re-counted the reachable crash population
at **84 bundle files across 58 process GUIDs — 81 Ensure / 2 Crash / 1 OutOfMemory / 0 Assert /
0 GPUCrash**, every one on engine **5.8.4** (pre-migration). The two dumps above are separate
Sep-14 artefacts on 5.8-era 616.92; the 5.9 tree has no GPU-crash bundle in that population
(`_staging/roadmap/ensure_triage_2026-12-08.md`, summarised at `docs/ROADMAP.md` §6.5 GAP-13).
That is a floor, not a total — the inherited 36 bundles were pruned, not triaged.

## 7. The exposure measurement trap

**A single-frame screenshot cannot measure brightness in this project.** `r.DefaultFeature
.AutoExposure` is ON; both levels' `PostProcessVolume_0` is `bUnbound: true` but overrides
nothing tonal, so the eye adapts at runtime while `CaptureViewport` renders one instantaneous
frame that has not converged.

**This is what retires the "park sky is 86.7-89% pure black" and "factory interior ~95% black"
figures — they are measurement artifacts, not defects.** The rule, the measured A/B table and
the cheap programmatic settle check are in
[`Research/CAPTURE_EXPOSURE_ARTIFACT.md`](../../Research/CAPTURE_EXPOSURE_ARTIFACT.md); the
level-facing summary is in [`levels-and-art.md`](levels-and-art.md) §4. **Do not restate the
false numbers in any document.** It is also why the materials V5.5 gate treats a single
TSR/DLSS frame as valid for gross absence only (§5.3).
