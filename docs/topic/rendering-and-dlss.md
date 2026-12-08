# Rendering and DLSS

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> Related: [`known-false-claims.md`](known-false-claims.md) · [`build-and-toolchain.md`](build-and-toolchain.md)

## 1. Hardware targets and quality tiers

> **Every target must be able to run a *different renderer*, not one renderer with different
> checkboxes.** Set by LO 2026-09-25.

| Target | CPU | GPU | VRAM | Renderer | Upscaler |
|---|---|---|---|---|---|
| **Ultra** | 2700X Plus | RTX 5080 | 16 GB class | `sg.*@3` + ResQual 100. Nanite + Lumen HW-RT + VSM + HW-RT shadows/reflections + DLSS SR/RR + **DLSS FG (MFG)** | DLSS Quality/Ultra |
| **High** | R7 5700X3D | RTX 5070 | 8 GB class | `sg.*@3`. Same + DLSS FG (Ada/Blackwell — available) | DLSS Balanced |
| **Medium** | i5-12400F | RTX 4060 | 8 GB | `sg.*@1`. Nanite + Lumen (Irradiance Volume — the cheapest final gather) + VSM, **no FG**, lower RT shadows | DLSS SR/RR |
| **Low** | i5-12100F | **GTX 1080** | 8 GB | ⚠ **WILL NOT RUN THIS BUILD** — see below. `sg.*@0` is the floor for **SM6 hardware without RT cores** (GTX 1660 / RTX 2050 class) | TSR |
| **Reference (dev)** | i7-12700 | RTX 3070 | 8 GB | Ampere: Nanite + Lumen HW-RT + VSM work, **FG unavailable**. `sg.*@2` is the declared default | DLSS SR/RR *(work; see the DLAA caveat)* |

**Dev box, read from the log:** i7-12700 / RTX 3070, 8017 MB VRAM, feature level 12_2, SM 6.7,
`D3D12 ray tracing tier 1.1`, driver 616.92, Windows 11 25H2.

### 1.1 ⛔ The Low target is a dead end, not "low settings"

LO set Low = `i5-12100F + GTX 1080`. **That pair cannot run this project, and no config changes
that.**

GTX 1080 is Pascal, compute capability 6.1, i.e. **SM 5.1**, and the project **cooks only SM6
shaders**. `Config/DefaultEngine.ini:11` `-D3D12TargetedShaderFormats=PCD3D_SM5` removes SM5 explicitly (worktree; the old `:15` is `+VulkanTargetedShaderFormats=SF_VULKAN_SM6`):

```ini
-D3D12TargetedShaderFormats=PCD3D_SM5
+D3D12TargetedShaderFormats=PCD3D_SM6
-D3D11TargetedShaderFormats=PCD3D_SM5
```

No Nanite, no Lumen, no VSM, no hardware RT, no DLSS (DLSS requires RT cores) — and not even an
SM5 shader to build it with. **Device Profiles cannot help**, because the SM6 filter is not
configurable: it needs either a separate SM5 cook or an LO target change. **That is LO's
decision, not an agent's.** Analysis: `Research/SCALABILITY_TIERS.md` §1.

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
> plus `GetAppliedScalabilityLevel()` (`GNGameUserSettings.h:947` in the worktree, definition `GNGameUserSettings.cpp:1149`; the old `:524` is a DLSS/Streamline comment).

### 1.3 The upscaler is TSR, not DLSS

`EAntiAliasingMethod` (`SceneUtils.h:44`) has **no DLSS member**:
`AAM_None 0, AAM_FXAA 1, AAM_TemporalAA 2, AAM_MSAA 3, AAM_TSR 4, AAM_SMAA 5`.

**TSR is mandatory as the base** — DLSS is enabled *on top of it* via
`r.TemporalAA.Upscaler=1`, not as a separate enum member. ⛔ **There is no
`r.TemporalAA.Upscaler=1` setting in `DefaultEngine.ini` at all** — the string occurs once, in a
comment at `:407` (*"r.TemporalAA.Upscaler=1 is what lets the DLSS plugin take the…"*); the
`:345-347` this line used to cite are `r.GPUSkin.Limit2BoneInfluences` /
`r.SupportDepthOnlyIndexBuffers` / `r.SupportReversedIndexBuffers`. The ini
comment cites `DLSSUpscalerModularFeature.cpp:300-302` directly: *"The TSR is required for the
DLSS."* TSR does not require RT cores, which is also why it remains the right choice for the
no-RT floor.

## 2. The NVIDIA stack — feature by feature, with log evidence

Re-verified 2026-09-27 against the boot log
(`Saved/Logs/NightWithGrandpa.log`, session 2026-09-26 19:03).

> ⛔ **The Reflex / DLSS-G / DLSS-SR / DLSS-RR rows were re-anchored 2026-10-03, because their
> pointers were dead — the file they cite is the live log, which rotates on every launch.** The
> anchors below now read from a **preserved** log, named in full on every citation:
> **`Saved/Logs/NightWithGrandpa-backup-2026.09.30-23.50.59.log`** (3907 lines). Rows below
> §2.1 that still say bare `log:NNNN` are the un-re-anchored remainder.

| Feature | Status | Proof |
|---|---|---|
| **Reflex** | ✅ **working now** | `t.Streamline.Reflex.Enable=1` + `t.Streamline.Reflex.Mode=1` (`DefaultEngine.ini:572-573`, worktree; the old `:441-442` are log-line comments); hooks registered (`NightWithGrandpa-backup-2026.09.30-23.50.59.log:2838` `RegisterStreamlineReflexHooks Enter` / `:2850` `Leave`), `lowLatencyAvailable=1` (`:2848`), and `SLisFeatureSupported(kFeatureReflex) -> (0, Result::eOk)` at **`:2545` and `:2839`**. ⚠ **The prefix is `t.`, not `r.`** — `r.Streamline.Reflex.*` is the old Epic plugin's namespace and does not exist in this install. ⚠ **There is no menu row at all**: `EGN_ReflexMode` does not exist, and nobody has attempted to measure its effect in this project. ⛔ **Two old anchors in this row were wrong and are retracted rather than reused:** the former `log:2832` / `:2844` **no longer exist** (live-log rotation), and the former `log:2536` `SLisFeatureSupported(kFeatureReflex)` **is not a Reflex line at all — `:2536` is the DLSS-G line** (see the FG row) |
| **DLSS SR** | ✅ **works — but at 100% screen percentage this is DLAA, not SR** | `E:\GNight\Plugins\DLSS` v8.8.0-NGX310.9.1 (`NightWithGrandpa-backup-2026.09.30-23.50.59.log:546`); `:2821` `NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1`. **DLSS 4.5 has no cvar that selects a quality mode** — the plugin derives it from the render-resolution fraction. At `r.ScreenPercentage.Default=100` the log honestly reports `NGXPerfQuality=DLAA(5)`, `ScaleX=ScaleY=1.0` (`_staging\dlss_game_preset12.log:2534`). `r.NGX.DLSS.Preset=12` selects the **neural model**, not the mode |
| **DLSS RR** | ✅ **working, and the strongest line in the log** | `r.NGX.DLSSRR.Preset=6` (`DefaultEngine.ini:495`, worktree; `:375` is a comment about how the cvar names were read); `r.NGX.DLSS.DenoiserMode=1`; `DlssRRAvailable = 1` (`NightWithGrandpa-backup-2026.09.30-23.50.59.log:2807`); and decisively **`:2822` `FDLSSDenoiserWrapper(Active) wrapping ScreenSpaceDenoiser`** — the denoiser is genuinely swapped, not merely switched on. Also `DenoiseMode=DLSSRR` in a really-created feature at `_staging\dlss_game_preset12.log:2534` |
| **NVIDIA Image Scaling** | ✅ **plugin installed and loading** | `E:\GNight\Plugins\NIS` v8.8.0 / EngineVersion 5.8.0, listed in loaded plugins at `log:2388`. ⚠ What is missing is **not the technology but the control surface**: not one `r.NIS*` cvar in any ini, not one line in `GNGameUserSettings`. **One `UPNISLibrary` call is all it takes.** ⚠ **The exact entry point is `UNVERIFIED`** — `Get-ChildItem E:\GNight\Plugins\NIS\Source -Recurse -Filter *.h`. **This is the only honest upscaler for the Low tier** — it needs neither RT nor Tensor cores |
| **DLSS Frame Generation** | ❌ **plugin present, hardware refuses** | Requested (`r.Streamline.DLSSG.Enable=1`; `Saved\Config\WindowsEditor\GameUserSettings.ini:79` `FrameGenMode=Dynamic`); `NightWithGrandpa-backup-2026.09.30-23.50.59.log:2536` `SLisFeatureSupported(kFeatureDLSS_G) -> (6, Result::eErrorNoSupportedAdapterFound)`; `:1596` `SupportedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)` and `:1598` `LoadedFeatures =` the same pair — `kFeatureDLSS_G` is **in neither list**, though `:1594` shows it was `RequestedFeatures`. ⚠ **The real cause is a min-spec default, not a requirement flag:** `:2537` `SLgetFeatureVersion(kFeatureDLSS_G) versionSL = 2.14.1, versionNGX = 0.0.0` — the NGX model set is **empty**, so `:1438` logs `Disabling DLSS-G since it is not supported on current hardware`. The `:2539` line `flags FeatureRequirementFlags::eHardwareSchedulingRequired\|eVulkanSupported\|eD3D12Supported` is a **declaration of what DLSS-G requires**, not the reason this adapter was rejected — reading it as the cause inverts the log. Ada/Blackwell only. Harmless on 5070/5080 — the request expresses intent |
| **Multi Frame Generation** | ❌ Blackwell-exclusive (RTX 50) — and **not verifiable on this box either** | `bIsDynamicMFGSupported` is **never populated**, because DLSS-G never loads on an RTX 3070 (`eErrorNoSupportedAdapterFound`, above) and MFG support is resolved through that path. **This is not a pending check — the question was already answered negatively.** The project *does* request the setting: `Saved\Config\WindowsEditor\GameUserSettings.ini:79` `FrameGenMode=Dynamic`. ⚠ Writing "unverified" here would be a false open item; writing "verified unsupported" on 3070 hardware would be a claim about hardware this box is not |
| **Streamline** | ✅ alive as a stock plugin | `StreamlineCore` v8.8.0-SL2.14.1; `log:2846` `NVIDIA Streamline supported 1` |
| **SER / LSS** | ❌ not on Ampere | Boot log: `NVIDIA Shader Execution Reordering NOT supported!` (`log:1246`), `LSS not supported on this device.` (`log:1248`) |
| **DeepDVC** | 🟡 loaded, not configured | `StreamlineDeepDVC` in the plugin list, `log:2545`; not one project cvar. **Leave it off** — there is no content it would move |
| **FSR (FidelityFX)** | ❌ **absent from this engine build entirely** | No plugin, no `r.FidelityFX.*` anywhere. `IsFSRAvailable()` returns false; the three FSR enum rows in `GNGameUserSettings.h:153-155` are **dead by design** (worktree; `:130-132` is DLSS-mode help text) |
| **Collaborative Texture Filtering / OMM / NTC / NVIGI / RTXCR** | ❌ not in UE 5.8 | No cvar, no integration, no plugin. OMM requires RT, and RT requires the kit, which is absent |
| **NRD** | 🟡 interface exists, NRD itself not compiled | `r.PathTracing.Denoiser.Name` defaults to `NNEDenoiser`, and the help text says plainly: *"It is the corresponding name registered by a **denoiser plugin**"*. ⚠ **`r.Lumen.Intersight` and `r.RayTracing.Denoiser` do not exist in UE 5.8 — do not write them into any ini** |
| **MegaLights** | 🚧 **off at boot** | C++ default `0`; the ini line was removed 26.09 as a `0x04` pin; `Set CVar [[r.MegaLights.EnableForProject…]]` is **not in the log at all**. ⚠ Its own note reads *"requires Hardware Ray Tracing, **and does not support Directional Lights**"* — **and the rainy sky IS a directional light**, so the feature's key scenario here is inapplicable. Enabled only from the settings class (`GNGameUserSettings.cpp:2020-2021` — `r.MegaLights.EnableForProject` / `.HardwareRayTracing`, block `:2011-2021`; the old `:1200` is DLSS-preset help text) |
| **VSM / RT shadows** | 🚧 **off at boot** | C++ default `0` on both; ini lines removed 26.09. The VSM **page budget is already set to 4096** (`log:964`) — paying for what does not run. ⚠ `rt_evidence.md:80` ("RT shadows alive") is stale; it predates the line removal. ✅ **CORRECTED 2026-12-07:** `DefaultDeviceProfiles.ini:278-280` does **not** claim VSM is in the `sg.*` groups — it says the per-tier VSM cost *is* `r.Shadow.Virtual.Enable` in the `[ShadowQuality@N]` groups (0x02), which the menu outranks normally, and that no replacement value is pinned on purpose because those groups already scale `MaxPhysicalPages` 256/512/2048/4096. The old "claims … that is false" sentence described a version of the file that no longer exists |
| **RTX Kit 2026.3** | ❌ **NOT INSTALLED on this machine** | Searched `C:\` (depth ≤2), `C:\Program Files\NVIDIA Corporation`, `C:\ProgramData`, `E:\` — **no `RTX Kit` folder anywhere.** Installed NVIDIA presence: Nsight Compute 2025.1.0 / Nsight Graphics 2026.3.1 / Nsight Systems 2024.6.2 + 2026.4.1 / NVIDIA App / Texture Tools / FrameViewSDK. **These are tools, not an SDK. Do not assert RTX Kit is installed until you have found the folder and shown its contents.** If it exists it is a *research bundle* for neural rendering, **not** a DLSS plugin |

### 2.1 Verbatim boot-log proof

Two files, named. **Rows 543-654 and 2813-2814 are from the 26.09 session and keep their bare
`log:` prefix; the last two lines are the 03.10 receipt and are cited by full path.**

```
# 26.09 session (bare log:, per §2 header)
 543: LogDLSSBlueprint: Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1
 650: LogConfig: Set CVar [[r.NGX.DLSS.Enable:1]]
 651: LogConfig: Set CVar [[r.NGX.DLSS.Preset:12]]
 652: LogConfig: Set CVar [[r.NGX.DLSSRR.Preset:6]]
 653: LogConfig: Set CVar [[r.NGX.DLSS.DenoiserMode:1]]
 654: LogConfig: Set CVar [[r.NGX.DLSS.BuiltInDenoiserOverride:0]]
2813: LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1
2814: LogDLSS: FDLSSDenoiserWrapper(Active) wrapping ScreenSpaceDenoiser
3643: LogDLSSNGXRHI: Creating NGX DLSS Feature …  ⚠ RETRACTED below — this line's preset half
       did not read Preset L(12) in any log before 03.10
# Saved/Logs/NightWithGrandpa-backup-2026.09.30-23.50.59.log  (preserved, 3907 lines)
 546: LogDLSSBlueprint: Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1
2821: LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1
2822: LogDLSS: FDLSSDenoiserWrapper(Active) wrapping ScreenSpaceDenoiser
2807: LogDLSSNGXRHI: … DlssRRAvailable = 1
2848: LogStreamline: … sl::ReflexState::lowLatencyAvailable=1
# _staging/dlss_game_preset12.log  (03.10.26 03:09:35, 2735 lines)
2534: LogDLSSNGXRHI: Creating NGX DLSS Feature … NGXDLSSPreset=Preset L(12),
       NGXDLSSRRPreset=Preset F(6), NGXPerfQuality=DLAA(5), … DenoiseMode=DLSSRR
```

> ⛔ **RETRACTED 2026-10-03 — the `NGXDLSSPreset=Preset L(12)` half of that last line was
> previously cited at `log:3643`, and it had never been observed.** MEASURED across every `*.log`
> on disk: **389** `NGXDLSSPreset=` lines, **all 389** reading `Default(0)`; only **4** lines in
> the whole tree read `Preset L(12)`, and **all four files open `Log file open, 10/03/26`**.
> (The brief's narrower sweep counted 239 preserved observations, likewise all `Default(0)` — the
> two figures differ by scope, not by contradiction.) **Cause, measured:** `GNGameUserSettings.cpp`
> wrote `0` over the ini's `12`, so the project was running DLAA's default neural model, not
> preset L — i.e. the line above was cited as proof of a state the game was not in.
>
> ✅ **Preset L is now genuinely applied**, receipt above. **The RR half (`Preset F(6)`) was never
> part of this defect and stays valid** — it is proven in 38/38 observations. Do not carry the
> retraction onto it.

**Net verdict: DLSS SR/RR and Reflex work. NIS is installed and waiting for one line. FG/MFG
are hardware limits on this box, not configuration.** The full map with log lines and a column
per LO target: `Research/rtx_kit_ue58_adoption_map.md` §1, §3, §7 (846 lines, complete).

**Scoreboard across every settings toggle: 14 WORKS · 5 SILENTLY IGNORED · 1 NOT IMPLEMENTED · 2 UNVERIFIED** of 22 player-visible rows (17 discrete + 5 scalar), re-derived from source 2026-12-07 — `_staging/roadmap/ui_recount_receipt.md` §2 carries the per-row apply path. The earlier 14/1/4 counted API-level switches (`Research/rtx_kit_ue58_adoption_map.md:463-487`), not rows on the Settings page; the two counts are different units.
— three of the four NOT IMPLEMENTED deliberately, being read-only cvars.

### 2.2 ⛔ `deferred - dummy variable created` does NOT mean "dead cvar"

This is the single most repeated misreading in the project. The line literally means *"the write
is deferred"* — the value and its `SetBy` priority are held by a dummy and transferred to the
real cvar when it registers (`ConsoleManager.cpp:3326-3346`).

A plugin's cvar is not registered until the plugin module loads, and that happens **after** the
`[SystemSettings]` pass — so **every** plugin cvar in this project logged `deferred` and then
worked. **The project's own proof, from the same boot log:** `t.Streamline.Reflex.Enable`
logs `deferred` at `log:659-660`, and `log:2842` proves Reflex then enabled.

**The other side of the coin:** `Set CVar` is written **only on change**
(`ConfigUtilities.cpp:388`), so a cvar already holding the target value is not logged at all.
**A boot log cannot establish the state of a cvar in either direction.** The only correct
method is **`SearchCVars <name>`** in the editor console, which gives the value and its
`ECVF_SetBy`.

> ⚠ **One Research file still carries the retracted rule as live guidance:**
> `Research/SCALABILITY_TIERS.md:279-282` asserts *"Anything matching `deferred - dummy variable
> created` is dead"* — exactly the rule retracted above. The correct version is at
> `Research/SCALABILITY_AUDIT.md:98,200`. **When reading `SCALABILITY_TIERS.md` §… treat line
> :282 as refuted.** It is a Research file and outside the documentation line's edit scope, so
> the correction is recorded here rather than applied there.

### 2.3 ⛔ cvar precedence — why a menu row cannot own a value

This is the most important caveat for todo #3 (the settings menu), and it belongs **in the UI**,
not hidden.

| Who writes the cvar | Priority | What it means |
|---|---|---|
| `r.NGX.DLSS.Preset=12` in `Config/DefaultEngine.ini:490` (worktree; `:370` is a DLSS 4.5/Streamline comment) | **`[SystemSettings]` → `ECVF_SetBySystemSettingsIni` = 0x05** | **stronger than anything the menu can do** |
| `UGNGameUserSettings` via `SetGNCVarInt` | `ECVF_SetByGameSetting` = **0x03** | loses, and yields **silently** |
| `UGNUIStatics::SetSpatializationEnabled` | 0x03 — the same class of write | same reason |

The mechanism is not a guess; the ini says it in its own comment
(`DefaultEngine.ini:427-438`, under the `[SystemSettings]` header at `:386`; the old `:333-339`
are `r.Material.*` / `r.OIT.*` / `r.VRS.*` settings): a value in `[SystemSettings]` (0x05) is **stronger** than a
code write at `SetByGameSetting` (0x03), and the refusal is recorded at VERBOSE — i.e. **not at
all** (`ConsoleManager.cpp:293-297`).

**In plain terms for the UI:** choosing "DLSS" in the menu **will not work** while
`r.NGX.DLSS.Preset` sits in the ini at preset L (12). The row would display "DLSS" while the
render stayed on what the config dictated. **Exactly three honest options, and one must be
chosen:**
1. **Remove** `r.NGX.DLSS.Preset` from the ini and let the menu own the value (then the row works);
2. keep the preset in the ini and **lock/disable the row** with a "fixed by project" note;
3. leave it and **promise nothing in the menu** — which is what happens today.

**General lesson: any cvar that is meant to belong to the player must not live in
`[SystemSettings]`.** The same conflict already cost one row: `r.Lumen.HardwareRayTracing` had
to be moved out of `[SystemSettings]` into `DefaultScalability.ini` for exactly this reason
(`DefaultEngine.ini:427-438`). And `r.RayTracing` / `r.Nanite.ProjectEnabled` the menu **cannot
touch at all** — they are `ECVF_ReadOnly`.

### 2.4 The one live defect of the same class

⛔ **CORRECTED 2026-12-07 — the setting is no longer in the file.** **`r.Lumen.HardwareRayTracing.LightingMode`**
was pinned to `0x04`; the pin was **REMOVED**, and `DefaultEngine.ini:130` records it verbatim
(*"AGENT 2026-09-27 - REMOVED `r.Lumen.HardwareRayTracing.LightingMode=0` …"*). The string now
occurs only in comments — the removal note at `:130` and the two retry excerpts at `:146`/`:149`;
the old `:128` is a `DefaultScalability.ini` comment. The historical shape stands: the class writes
`0x03` and the write was **silently discarded** (`log:2526`). Structurally identical
to the DLSS row that was fixed.

## 3. FPS targets

**Unmeasured. There is not one benchmark in this project.** Any number below is a target, not a
result:

`[TARGET — UNMEASURED]` Ultra 1080p → 60+ fps · High 1080p → 60 fps · Medium 1080p DLSS-Balanced
→ 60 fps · Low 1080p without RT → 60 fps.

## 4. HDR

**The code exists and is registered:** `[/Script/Engine.Engine]
GameUserSettingsClassName=/Script/GrandpaNight.GNGameUserSettings` was added 25.09
(`BUILD_REPORT.md` §5) — without it `GetGNSettings()` returned `nullptr` and every setting was
dead. HDR fields persist to `Saved/Config/WindowsEditor/GameUserSettings.ini`
(`HDRDisplayOutputNits=1000`, `HDRPaperWhiteNits=203`).

### 4.1 🚧 The calibration screen EXISTS and RENDERS — and is **UNREACHABLE**

`GNNitCalibrationWidget.inl` builds a real 4-step wizard, and it was captured to PNG on
30.09 (`Research/evidence/gn_calib_screen.png`, viewed with the `read` tool). It contains this
body text:

> *"HDR is switched off in this build's configuration, so the game is calibrating in SDR. This is
> a project setting, not a fault in your display."*

⛔ **RETRACTED 2026-10-03 — "The blocker is config, not absence of UI" is WRONG, and so is
"it tells the player."** MEASURED: `SetCalibrationWidgetClass` has **zero callers repo-wide**, and
**no menu row maps to `EGNMenuAction::NitsCalibration`.** The widget is therefore reachable only
from a test. **The corrected order of blockers is: no entry point → then config.** A config fix
would change text no player can currently see; and the string above is **one no player has ever
read**, so it must not be cited as a user-facing warning. `AGENTS.md` §4, `known-false-claims.md`.

⛔ **And `r.AllowHDR` is `ECVF_ReadOnly` with default `0`, so the HDR branch of that screen has
ZERO runtime coverage** — it is a code path, not a verified behaviour.

Render verdict (the 3 questions in `AGENTS.md` §4.1): it **renders**, `Apply` is correctly
greyed with no measurement taken, and it is **partly unreadable** — the title/status text is
clipped at the left viewport edge. ⛔ **The near-illegible light-grey `0% 20% … 100%` tick strip
belongs to the LOADING screen, not this one — the calibration screen never had tick labels.**
That strip is retracted from this section rather than deleted, because it was mis-attributed here
first.

### 4.2 Why nits still cannot be calibrated

 This machine has **two** displays: `\\.\DISPLAY1`
(1920×1080, primary, GSM/LG) and `\\.\DISPLAY2` (1920×1080, ACR **Acer KG271**). Both currently
report `bUseHDRDisplayOutput=False`.

> ⚠ **`UNVERIFIED`:** the claim "both panels report HDR unsupported at the EDID level" **could not
> be confirmed.** WMI `WmiMonitorDescriptorMethods.Descriptor` returned **`NO DESCRIPTOR` on
> both** — raw EDID is not readable from this machine via WMI, and
> `BaseHardwareTargeting.ini` does not exist. Indirectly, `WmiMonitorListedSupportedSourceModes`
> shows no HDR modes, and the KG271 is a 2016 model with no HDR. **But the LG panel cannot be
> excluded.** Check in two minutes: Windows Settings → System → Display → Display, or read the
> EDID with a tool that has permission. **Until that is done, nits calibration is unverifiable on
> this hardware — that is a verification gap, not a feature.**

Plan: `Research/hdr_execution_plan.md` (todo #14). ⚠ **The brief `Research/hdr_nits_ue58.md`
does not exist.** ⚠ The plan claims "1 attached monitor" — there are **two**.

## 5. The exposure measurement trap

**A single-frame screenshot cannot measure brightness in this project.** `r.DefaultFeature
.AutoExposure` is ON; both levels' `PostProcessVolume_0` is `bUnbound: true` but overrides
nothing tonal, so the eye adapts at runtime while `CaptureViewport` renders one instantaneous
frame that has not converged.

**This is what retires the "park sky is 86.7-89% pure black" and "factory interior ~95% black"
figures — they are measurement artifacts, not defects.** The rule, the measured A/B table and
the cheap programmatic settle check are in
[`Research/CAPTURE_EXPOSURE_ARTIFACT.md`](../../Research/CAPTURE_EXPOSURE_ARTIFACT.md); the
level-facing summary is in [`levels-and-art.md`](levels-and-art.md) §4. **Do not restate the
false numbers in any document.**
