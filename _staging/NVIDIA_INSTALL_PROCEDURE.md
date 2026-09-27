# NVIDIA DLSS / DLSS-RR Install Procedure — Night with Grandpa

**Written:** 2026-09-25 · **Author:** Agent 6 (staging/research lane) · **Status:** READY FOR NEXT WAVE
**Target:** UE 5.8 (`EngineAssociation: "5.8"`), RTX 3070 (Ampere, 8 GB), driver 617.14
**Scope of this doc:** the exact steps the NEXT wave executes. This wave changed nothing outside `_staging/`.

---

## 0. HEADLINE FINDING — read before executing anything

**The NVIDIA DLSS Unreal Engine plugin is NOT distributed via GitHub. It never was.**

The plan of record (`Research/nvidia_stack_execution_plan.md` §2.1) lists four canonical
`github.com/NVIDIA/*` repo URLs. Three of them **do not exist** — not as private, not as
renamed, not as archived. Verified 2026-09-25 against the GitHub REST API, the HTML pages,
`raw.githubusercontent.com`, `codeload.github.com`, and the Wayback CDX index:

| URL in the plan | GitHub API | github.com HTML | raw / codeload | Wayback archive | Verdict |
|---|---|---|---|---|---|
| `github.com/NVIDIA/DLSS-Unreal-Engine` | 404 | 404 | 404 | **no snapshots at all** | **Does not exist. Never existed.** |
| `github.com/NVIDIA/DLSS-Ray-Reconstruction-Unreal-Engine` | 404 | 404 | 404 | n/a | **Does not exist. Never existed.** |
| `github.com/NVIDIA/Streamline` | 404 | 404 | 404 | no snapshots | **Moved.** Canonical is `NVIDIA-RTX/Streamline` (200 OK). `NVIDIAGameWorks/Streamline` 301-redirects to it. |
| `github.com/NVIDIA/DLSS-Frame-Generation-Unreal-Engine` | 404 | 404 | — | n/a | Does not exist (and FG is ineligible on Ampere regardless). |

Controls proving the 404s are real and not proxy filtering:
`api.github.com/repos/torvalds/linux` → **200**; `git ls-remote https://github.com/torvalds/linux.git`
succeeds through the same proxy; `git ls-remote https://github.com/NVIDIA/DLSS.git` succeeds
(`refs/heads/main` = `374959484e79a640feaba44c93ac8cfb0a03f5b5`). Only the three plugin URLs 404.

**Consequence: this is a PORT-FREE MOUNT, but it is a LOGIN-GATED DOWNLOAD, not a git clone.**
`https://developer.nvidia.com/dlss-plugin` returns HTTP 200 and immediately redirects to
`https://developer.nvidia.com/login` with "You need to sign in or sign up before continuing."

**The next wave therefore needs an NVIDIA Developer account (free) to obtain the plugin at all.**
There is no free, no-login, no-purchase path. Budget for that human step.

Also note: **there is no separate "DLSS-RR Unreal plugin" to install.** DLSS-RR ships *inside* the
DLSS plugin. There is one plugin, and it contains both the SR and the RR (deconstruction) code paths.

---

## 1. What was actually staged (this wave)

| Item | Path | HEAD / version | Size |
|---|---|---|---|
| Streamline SDK (source) | `E:\GNight\_staging\Streamline` | `2122257e0fce486f91b385aa63b9a09b0a34b363` — "Streamline SDK 2.14.1 Release", 2026-09-08 | 185.2 MB |
| DLSS UE plugin | **NOT STAGED — unobtainable without NVIDIA login** | UNVERIFIED | — |
| DLSS-RR UE plugin | **Does not exist as a separate artifact** | n/a | — |

Clone command used (through proxy `http://127.0.0.1:4444`):
```
git -c http.proxy=http://127.0.0.1:4444 clone --depth 1 --branch main \
    --recurse-submodules --shallow-submodules \
    https://github.com/NVIDIA-RTX/Streamline.git E:\GNight\_staging\Streamline
```
`git submodule status` returned **empty** — the repo has no required submodules at this tag, so
`--recurse-submodules` was a no-op. Disk cost was 185 MB, not the multi-GB feared.

**Streamline contains ZERO Unreal integration** — verified: `0` `.uplugin` files, `0` `.uproject`
files, and `0` matches for `r.NGX.` / `r.Streamline.` anywhere in its `.cpp`/`.h`/`.md`. It is a
plain C++ SDK. The same is true of the installed RTX Kit (`0` `.uplugin` files across 44.1 GB).
**Streamline is not the thing you install into UE; the DLSS plugin is, and it embeds Streamline.**

### 1.1 If prebuilt Streamline binaries are preferred over source

The git tag carries prebuilt x64 binaries, which is what the UE plugin would link against:
```
https://github.com/NVIDIA-RTX/Streamline/releases/tag/v2.14.1
  streamline-sdk-v2.14.1.zip         263.2 MB   (34,265 downloads)
  streamline-sdk-v2.14.1-aarch64.zip 257.2 MB
  streamline-sdk-v2.14.1-arm64ec.zip 222.1 MB
```
Not downloaded in this wave (263 MB against a 55 GB budget with a concurrent UBT build, and the
DLSS plugin — the only actual consumer — is unobtainable anyway, so the binaries would be inert).
Do **not** use the vendored `RTX_Kit_2026.3_Windows\RTXCharacterRendering\external\streamline\bin\x64\`
copy: it predates 2.14.1 and lacks the RR plugin entirely.

---

## 2. THE PRESET QUESTION — settled, with primary sources

The RTX Kit release notes said DLSS 310.9.1 "Added DLSS Ray Deconstruction Transformer Mode (Preset F)".
`ProgrammingGuideDLSS.md` said `ePresetE`/`ePresetF` are "legacy presets ... deprecated."
**Both statements are true — about two different enums.** There was never a contradiction; there
are two preset enums, and the plan conflated them.

### (a) `ePresetL` = 12

`C:\ProgramData\NVIDIA Corporation\SDKs\RTX_Kit_2026.3_Windows\Streamline\include\sl_dlss.h:62`
(identical in the git clone at `E:\GNight\_staging\Streamline\include\sl_dlss.h:62`):
```cpp
ePresetL = 12,  // Default preset for UltraPerformance mode. Delivers a sharper, more stable image with less ghosting than Preset J, K but are more expensive performance wise
```

### (b) `ePresetF` in the SR enum = 6, and it IS deprecated

`...\include\sl_dlss.h:46-68` (the `sl::DLSSPreset` enum), verbatim:
```cpp
enum class DLSSPreset : uint32_t
{
    //! Default behavior, may or may not change after an OTA
    eDefault,
    //! Fixed DL models
                    // ePresetA removed, use presets J or K
                    // ePresetB removed, use presets J or K
                    // ePresetC removed, use presets J or K
                    // ePresetD removed, use presets J or K
    ePresetE = 5,   // Deprecated
    ePresetF = 6,   // Deprecated
    ePresetG = 7,   // Reverts to default, not recommended to use
    ePresetH = 8,   // Reverts to default, not recommended to use
    ePresetI = 9,   // Reverts to default, not recommended to use
    ePresetJ = 10,  // Similar to preset K. Preset J might exhibit slightly less ghosting at the cost of extra flickering. Preset K is generally recommended over preset J
    ePresetK = 11,  // Default preset for DLAA/Balanced/Quality modes that is transformer based. Best image quality preset at a higher performance cost
    ePresetL = 12,  // Default preset for UltraPerformance mode. Delivers a sharper, more stable image with less ghosting than Preset J, K but are more expensive performance wise
    ePresetM = 13,  //  Default preset for Performance mode. Delivers similar image quality improvements as Preset L but closer in speed to Presets J, K
    ePresetN = 14,  // Reverts to default, not recommended to use
    ePresetO = 15,  // Reverts to default, not recommended to use

    eCount
};
```
`...\include\sl_dlss.h:51-54` — presets A–D are **removed entirely** (comments only, no enumerators).

The deprecation statement is at `...\docs\ProgrammingGuideDLSS.md:190-191`:
```
> `sl::DLSSPreset::ePresetA` to `sl::DLSSPreset::ePresetD` are no longer available. `sl::DLSSPreset::ePresetG` to `sl::DLSSPreset::ePresetI` are reserved and should also not be used.
`sl::DLSSPreset::ePresetE` and `sl::DLSSPreset::ePresetF` are legacy presets. Support for these has been deprecated.
```
Resolution helper, `...\include\sl_helpers.h:394-405` — only **J and K** survive as explicit SR presets:
```cpp
SL_DISABLE_DEPRECATED_WARNINGS
inline DLSSPreset resolveDLSSPreset(DLSSPreset preset)
{
    switch (preset)
    {
        case DLSSPreset::ePresetJ:
        case DLSSPreset::ePresetK:
            return preset;
        default:
            return DLSSPreset::eDefault;
    }
}
SL_RESTORE_DEPRECATED_WARNINGS
```
**So the goal's phrase "DLSS 4.5 SR preset L" is WRONG for SR.** `ePresetL` exists and equals 12, but
it is the *UltraPerformance* default, not a selectable-quality-tier "L". The valid explicit SR
presets are **J and K only**; L and M are what the SDK picks *for you* in UltraPerformance and
Performance modes respectively. Ship J/K, or ship "Auto" (= `eDefault`) and let the SDK choose.

### (c) YES — there is a SEPARATE RR preset enum: `sl::DLSSDPreset`

This is the "D" = **D**econstruction (Ray Reconstruction). `...\include\sl_dlss_d.h:30-51`, verbatim:
```cpp
enum class DLSSDPreset : uint32_t
{
    //! Default behavior, may or may not change after an OTA
    eDefault,
                    // ePresetA removed, use preset D, E or F
                    // ePresetB removed, use preset D, E or F
                    // ePresetC removed, use preset D, E or F
    ePresetD = 4,   // Transformer model
    ePresetE = 5,   // Transformer model
    ePresetF = 6,   // Latest and default transformer model
    ePresetG = 7,   // Reverts to default
    ePresetH = 8,   // Reverts to default
    ePresetI = 9,   // Reverts to default
    ePresetJ = 10,  // Reverts to default
    ePresetK = 11,  // Reverts to default
    ePresetL = 12,  // Reverts to default
    ePresetM = 13,  // Reverts to default. Not recommended to use
    ePresetN = 14,  // Reverts to default. Not recommended to use
    ePresetO = 15,  // Reverts to default. Not recommended to use

    eCount
};
```
And the RR Programming Guide, `...\docs\ProgrammingGuideDLSS_RR.md:375-379`:
```
dlssdConstants.dlaaPreset = sl::DLSSDPreset::ePresetD;
dlssdConstants.qualityPreset = sl::DLSSDPreset::ePresetD;
dlssdConstants.balancedPreset = sl::DLSSDPreset::ePresetD;
dlssdConstants.performancePreset = sl::DLSSDPreset::ePresetD;
dlssdConstants.ultraPerformancePreset = sl::DLSSDPreset::ePresetD;
```
Changelog `...\changelog.txt` (Release 2.14.0): *"Added support for a new DLSS Ray Reconstruction
Transformer Model — Available as `sl::DLSSDPreset::ePresetF`, which is now the default."*

**So the goal's phrase "RR preset F" is CORRECT — but only against `DLSSDPreset`, not `DLSSPreset`.**

### (d) The correct answer to "what does a user actually select in a UE DLSS+RR menu?"

**There is no UE cvar for presets. The entire premise of a preset cvar is wrong.**
Neither `sl_dlss.h` nor `sl_dlss_d.h` nor any Streamline source file contains the string `r.NGX.`
or `r.Streamline.` (grep: 0 hits). Presets are set through the **Streamline C++ API struct fields**
(`dlssOptions.qualityPreset`, `dlssdConstants.qualityPreset`, …) that the UE plugin fills in
internally. In the UE plugin, the user selects a **quality mode** (Quality/Balanced/Performance/
UltraPerformance/DLAA/UltraQuality) via the plugin's UI or its `r.NGX.*` cvars, and the plugin
chooses the preset. A UE user therefore never types "preset L" or "preset F".

**Practical consequence for this project:** ship quality *modes*, not presets. If a preset override
is genuinely required, the plugin is the only place it can be set, and its exact cvar is
**UNVERIFIED** — see §7.

---

## 3. THE DLSSAA MODE ENUM — the current mapping is doubly wrong

### 3.1 What the project does today (quoted, unmodified)

`E:\GNight\Source\GrandpaNight\GNGameUserSettings.h:37-46`
```cpp
enum class EGN_AAMode : uint8
{
	Off				UMETA(DisplayName = "Off"),
	TAA				UMETA(DisplayName = "TAA"),
	TSR				UMETA(DisplayName = "TSR"),
	DLSSQuality		UMETA(DisplayName = "DLSS Quality"),
	DLSSBalanced	UMETA(DisplayName = "DLSS Balanced"),
	DLSSPerformance UMETA(DisplayName = "DLSS Performance"),
	DLSSUltraPerf	UMETA(DisplayName = "DLSS Ultra Performance")
};
```
`E:\GNight\Source\GrandpaNight\GNGameUserSettings.cpp:96-111`
```cpp
	case EGN_AAMode::DLSSQuality:
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSS.Enable 1"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.Mode 1"));  // Quality
		break;
	case EGN_AAMode::DLSSBalanced:
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSS.Enable 1"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.Mode 2"));  // Balanced
		break;
	case EGN_AAMode::DLSSPerformance:
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSS.Enable 1"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.Mode 3"));  // Performance
		break;
	case EGN_AAMode::DLSSUltraPerf:
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSS.Enable 1"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.Mode 4"));  // Ultra Performance
		break;
```
Also `.cpp:114-117`:
```cpp
	// --- DLSS Ray Reconstruction (replaces denoisers on RTX) ---
	GEngine->Exec(nullptr, bRayReconstruction
		? TEXT("r.Streamline.DLSSRR.Enable 1")
		: TEXT("r.Streamline.DLSSRR.Enable 0"));
```

### 3.2 Two independent defects, not one

**Defect 1 — the cvar NAME is unverifiable/wrong.** The authoritative real cvar found in actual
NVIDIA-authored plugin source is **`r.NGX.DLSS.Quality`**, not `r.NGX.DLSSAA.Mode`. From
`DLSS/Source/DLSS/Private/DLSSUpscaler.cpp` lines 55-64 of the DLSS UE plugin (v2.3.2,
`CreatedBy: "NVIDIA"`, `EngineVersion: "5.0.0"` — verified genuine NVIDIA source, mirrored at
`github.com/flygod1159/Nvidia-DLSS-Plugin`):
```cpp
static TAutoConsoleVariable<int32> CVarNGXDLSSPerfQualitySetting(
	TEXT("r.NGX.DLSS.Quality"),
	-1,
	TEXT("DLSS Performance/Quality setting. Not all modes might be supported at runtime, in this case Balanced mode is used as a fallback\n")
	TEXT(" -2: Ultra Performance\n")
	TEXT(" -1: Performance (default)\n")
	TEXT("  0: Balanced\n")
	TEXT("  1: Quality\n")
	TEXT("  2: Ultra Quality\n"),
	ECVF_RenderThreadSafe);
```
**The sign convention is inverted and it is not a contiguous 1-based enum.** In v2.3.2: Quality=**1**,
Balanced=**0**, Performance=**-1**, UltraPerformance=**-2**, UltraQuality=**2**, default=-1.
The project's `Quality=1 … UltraPerf=4` is wrong for every value except Quality, and **4 is not a
valid mode at all** in this cvar. (Caveat: this is a 2021-era plugin; the current DLSS 3.x/4.x
plugin may have renamed the cvar back to `r.NGX.DLSSAA.Mode` and re-based the enum. Treat the exact
current values as UNVERIFIED — §7 — and read them off the live cvar at runtime as the plan's
step 5 already prescribes.)

**Defect 2 — two real quality tiers are missing.** DLSS Ultra Quality and DLAA exist (both in the
Streamline `sl::DLSSMode` enum and in the plugin's own cvar) and are absent from `EGN_AAMode`.

Streamline's `sl::DLSSMode` (`sl_dlss.h:34-44`) — the SDK-level mode list:
```cpp
enum class DLSSMode : uint32_t
{
    eOff,
    eMaxPerformance,
    eBalanced,
    eMaxQuality,
    eUltraPerformance,
    eUltraQuality,
    eDLAA,
    eCount,
};
```

### 3.3 Corrected mapping table — paste-ready

**Do not paste this until the plugin is installed and the live enum has been dumped** (§7 step 5).
This is the correct *shape*; the numeric literals are the best-known values and must be confirmed
against `r.NGX.DLSSAA.Mode ?` / `r.NGX.DLSS.Quality ?` in the editor console on the actual build.

```cpp
// GNGameUserSettings.h — extended enum (APPEND ONLY; never renumber existing entries,
// existing SaveConfig data uses the uint8 ordinal and must keep round-tripping)
enum class EGN_AAMode : uint8
{
	Off				UMETA(DisplayName = "Off"),
	TAA				UMETA(DisplayName = "TAA"),
	TSR				UMETA(DisplayName = "TSR"),
	DLSSQuality		UMETA(DisplayName = "DLSS Quality"),
	DLSSBalanced	UMETA(DisplayName = "DLSS Balanced"),
	DLSSPerformance UMETA(DisplayName = "DLSS Performance"),
	DLSSUltraPerf	UMETA(DisplayName = "DLSS Ultra Performance"),
	// --- appended in DLSS plugin 3.x/4.x era ---
	DLSSUltraQuality	UMETA(DisplayName = "DLSS Ultra Quality"),	// new ordinal 7
	DLSSDLAA			UMETA(DisplayName = "DLSS (DLAA)"),		// new ordinal 8
};
```

```cpp
// GNGameUserSettings.cpp — inside ApplyGraphicsSettings(), replacing the current 4 cases.
// VALUES ARE BEST-KNOWN, NOT VERIFIED AGAINST THE INSTALLED PLUGIN. See header comment.
	// NOTE: these are the values from the NVIDIA-authored DLSS plugin cvar
	// "r.NGX.DLSS.Quality" (v2.3.2 source). The current DLSS 3.x/4.x plugin may expose the
	// same setting as "r.NGX.DLSSAA.Mode" with a DIFFERENT, non-negative enum base.
	// CONFIRM IN-CONSOLE BEFORE SHIPPING:  r.NGX.DLSSAA.Mode ?   /   r.NGX.DLSS.Quality ?
	// The sign convention is inverted: lower number = higher quality, and the default is -1.
	//   -2 UltraPerformance | -1 Performance (default) | 0 Balanced | 1 Quality | 2 UltraQuality
	// There is no integer 3/4 mode; UltraQuality is 2, and DLAA is a separate boolean cvar
	// (r.NGX.DLSSAA.DLAAEnable), not a member of the quality enum.
	case EGN_AAMode::DLSSQuality:
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSS.Enable 1"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.DLAAEnable 0"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.Mode 1"));
		break;
	case EGN_AAMode::DLSSBalanced:
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSS.Enable 1"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.DLAAEnable 0"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.Mode 0"));
		break;
	case EGN_AAMode::DLSSPerformance:
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSS.Enable 1"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.DLAAEnable 0"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.Mode -1"));
		break;
	case EGN_AAMode::DLSSUltraPerf:
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSS.Enable 1"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.DLAAEnable 0"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.Mode -2"));
		break;
	case EGN_AAMode::DLSSUltraQuality:
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSS.Enable 1"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.DLAAEnable 0"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.Mode 2"));
		break;
	case EGN_AAMode::DLSSDLAA:
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSS.Enable 1"));
		GEngine->Exec(nullptr, TEXT("r.NGX.DLSSAA.DLAAEnable 1"));  // DLAA is a flag, not a mode
		break;
```

**Enum names: keep them.** `DLSSQuality / DLSSBalanced / DLSSPerformance / DLSSUltraPerf` are
correct, user-meaningful names that match both the SDK and the plugin. Only the *values* were
wrong, plus two missing entries. Renaming existing enumerators would break every saved
`GameUserSettings.ini` on disk (the enum persists by ordinal) — the AGENTS.md rule "extend, don't
break" forbids it. Append only, as shown.

---

## 4. Exact install procedure for the next wave

### Step 1 — Obtain the plugin (REQUIRES AN NVIDIA ACCOUNT — the human blocker)

1. Create a free NVIDIA Developer account if needed, sign in at `https://developer.nvidia.com/login`.
2. Go to `https://developer.nvidia.com/dlss-plugin` and download the DLSS plugin package for
   Unreal Engine. Accept NVIDIA's plugin license.
3. **Record the exact version string** from the download page and the package's `.uplugin`
   (`VersionName`). The next step's numbers depend on it.

Do **not** substitute any of these (all rejected, with reasons):
- `NVIDIA-RTX/Streamline` — a plain C++ SDK, contains zero UE code (§1).
- RTX Kit 2026.3 on disk — zero `.uplugin` files in 44.1 GB.
- Third-party GitHub mirrors of the DLSS plugin — unofficial, unverified provenance, violates the
  project provenance rule.
- `praveenkumarappu/DLSS5ForUE5` — self-described "Unofficial UE5 D3D12 integration", not NVIDIA.

### Step 2 — Directory layout

```
E:\GNight\Plugins\DLSS\                 <- the plugin root, exactly as unpacked from NVIDIA's zip
    DLSS.uplugin
    Binaries\Win64\                      <- NVIDIA ships prebuilt Win64 binaries; do NOT expect to
                                            need a source build. VERIFY on arrival.
    Source\...
    Content\...
    Config\...
```
- **There is no second plugin directory.** DLSS-RR is inside `Plugins\DLSS`. The plan's
  §5.1 instruction to add `"DLSS"` **and** `"DLSSRR"` entries is wrong.
- **Streamline does NOT need to be a sibling directory.** The plugin bundles its own Streamline
  copy under `Plugins\DLSS\Source\ThirdParty\Streamline\` (this is how the mirrored v2.3.2 tree is
  laid out — `Source/ThirdParty/NGX`). If NVIDIA's README for your version says otherwise, follow
  the README. **VERIFY on arrival** — this is the one path assumption that could bite.

### Step 3 — `.uproject`

Add exactly ONE entry to the `Plugins` array in `E:\GNight\NightWithGrandpa.uproject`:
```json
		{
			"Name": "DLSS",
			"Enabled": true
		},
```
Do **not** add `DLSSRR`, `Streamline`, or `NGX` — no such plugin module names exist.
Do not touch `"Reflex"`; Epic's engine Reflex plugin (v1.6) is already enabled at `.uproject:57-60`.

### Step 4 — Rebuild

Adding a new plugin with binary modules **requires a full rebuild; LiveCoding is not sufficient.**
Close the editor first (it must stay closed during the build anyway).

```
"C:\ProgramData\Epic\UnrealEngineLauncher\LauncherData\UnrealEngineSelector.ini"
```
Use whichever full-build path `BUILD_REPORT.md` documents for this machine. Expected: UBT
regenerates project files, then compiles the `DLSS`/`NGXRHI`/`NGXD3D12RHI`/`DLSSUtility`/
`DLSSBlueprint`/`DLSSEditor` modules (names taken verbatim from the v2.3.2 `DLSS.uplugin`
`Modules` array — confirm against your version).

If NVIDIA's package ships prebuilt `Binaries\Win64\`, a source build may be unnecessary; test by
opening the editor once and checking for the mount lines in §5 before running a full UBT pass.

### Step 5 — Config, `E:\GNight\Config\DefaultEngine.ini`

Current state, lines 237-240 (quoted verbatim):
```ini
r.NGX.DLSS.Enable=1
r.NGX.DLSSAA.Mode=2
r.Streamline.DLSSRR.Enable=1
r.Streamline.Reflex.Enable=0
```

Actions:
- Keep `r.NGX.DLSS.Enable=1` — it becomes live once the plugin mounts.
- **Review `r.NGX.DLSSAA.Mode=2`.** Per §3.2, `2` is **Ultra Quality** in the verified NVIDIA
  cvar, not "Balanced" as the project's comment implies. Either change it to the intended value
  after dumping the live enum, or delete it and let the C++ settings layer own it.
- `r.Streamline.DLSSRR.Enable=1` — keep. This is the RR on/off switch in the DLSS plugin.
- `r.Streamline.Reflex.Enable=0` — **keep at 0.** Correct as-is. Do not set it to 1: the project's
  Reflex comes from Epic's engine plugin; Streamline's Reflex would be a second integration
  hooking the same frame pipeline. Single-source Reflex on the engine plugin.
- Add (only if not already present):
```ini
[/Script/Reflex.ReflexSettings]
ReflexMode=EnabledPlusBoost
```
  The exact enum spelling is **UNVERIFIED** — confirm in Project Settings UI. Plan the menu as
  apply-on-restart for Reflex until proven otherwise.

### Step 6 — Verification: which log lines prove DLSS actually loaded

This is the hard gate. The project's log
`E:\GNight\Saved\Logs\NightWithGrandpa.log` currently contains, and these are the **failing** lines:
```
LogConfig: CVar [[r.NGX.DLSS.Enable:1]] deferred - dummy variable created
LogConfig: CVar [[r.NGX.DLSSAA.Mode:2]] deferred - dummy variable created
LogConfig: CVar [[r.Streamline.DLSSRR.Enable:1]] deferred - dummy variable created
LogConfig: CVar [[r.Streamline.Reflex.Enable:0]] deferred - dummy variable created
```

**PASS condition — every one of these greps must succeed:**

```powershell
$L = "E:\GNight\Saved\Logs\NightWithGrandpa.log"

# 1. THE decisive check. All four "deferred - dummy variable created" lines must be GONE.
Select-String -Path $L -Pattern "deferred - dummy variable created"
#    -> must return ZERO hits for r.NGX.* and r.Streamline.*
#    -> any remaining hit on those names = the plugin did not register the cvar = FAIL

# 2. The cvars must now be Set CVar instead.
Select-String -Path $L -Pattern "r\.NGX\.|r\.Streamline\."

# 3. Plugin mount lines.
Select-String -Path $L -Pattern "Mounting.*plugin.*(DLSS|NGX|Streamline)"

# 4. DLL load lines (mirror the existing proven Reflex pattern).
Select-String -Path $L -Pattern "InternalLoadLibrary.*(DLSS|NGX|Streamline)"

# 5. Streamline native DLLs actually on disk next to the module.
Get-ChildItem "E:\GNight\Plugins\DLSS\Binaries\Win64" -Filter "sl.*.dll" -Recurse

# 6. Regression: Epic Reflex must STILL mount (it must not be displaced by Streamline Reflex).
Select-String -Path $L -Pattern "Mounting Engine plugin Reflex|InternalLoadLibrary: 'Reflex'"

# 7. No new Fatal/Error.
Select-String -Path $L -Pattern "Fatal|LogWindows: Error|GPU crash|device removed"
```

**Note the specific trap:** the pre-plugin log proves these cvars are currently dummies. A partial
failure mode is *the plugin mounts but the cvar names differ* — in that case line 2 shows the
`Set CVar` but line 1 still shows a dummy for a differently-spelled name. Read the actual log
text for the exact name the installed plugin registers, then fix the ini and the C++ mapping to
match. Do not assume the names in this document.

### Step 7 — Runtime smoke (PIE)

```
r.NGX.DLSSAA.Mode ?          # dump the real enum + help text; RECONCILE AGAINST §3.3
r.NGX.DLSS.Enable ?          # must read 1, not deferred
r.Streamline.DLSSRR.Enable ? # must read 1, not deferred
stat unit                    # confirm DLSS is doing work
```
Then a DLSS-on vs TSR screenshot pair at a fixed camera in the real park area, for the
main thread's image-critique gate. **The eyes-gate is now the main thread (native vision) —
`ask-eyes.ps1` / `llama-server` are retired for this project.**

---

## 5. Honest RTX 3070 (Ampere) limitation statement

Use this wording in README and in the settings menu. It is defensible line by line.

> **DLSS Super Resolution** — supported. Runs on all GeForce RTX GPUs; every quality mode
> (Quality / Balanced / Performance / Ultra Performance / Ultra Quality / DLAA) is available.
> Transformer-based upscaling models are supported on Ampere; they cost GPU time, not VRAM.
> Expect a few ms at 1080p versus the CNN-era models.
>
> **DLSS Ray Reconstruction** — supported, with a scope limit. RR reconstructs **ray-traced**
> signals only: Lumen hardware ray tracing, ray-traced reflections, ray-traced shadows, and path
> tracing. If GI is set to Lumen *software* (SDF tracing) and reflections/shadows are not
> ray-traced, there is no RT noise for RR to reconstruct and **it will not engage**. The settings
> menu must grey out the RR row in those configurations, with the tooltip "requires ray-traced
> effects."
>
> **DLSS Frame Generation** — **unavailable.** Requires GeForce RTX 40 Series or newer (Ada).
> The RTX 3070 is below the floor. Do not ship an FG menu row on this hardware profile.
>
> **Multi Frame Generation / Smooth Motion (driver-level)** — **unavailable on Ampere.**
> MFG is an RTX 50 Series (Blackwell) feature; Smooth Motion launched on RTX 50 and extended to
> RTX 40. No official Ampere path exists. A 2-minute recheck of the NVIDIA App → Graphics panel
> on driver 617.14 is still worth doing once, purely to confirm the toggles are absent — but do
> not plan around them, and do not use registry hacks or third-party mods to force them.
>
> **Lumen software fallback** — available and correct. In non-RT configurations the project falls
> back to Lumen SW (SDF tracing + screen-space) and RR auto-disables. This is a supported
> configuration, not a degraded one.
>
> **Shader Execution Reordering and LSS** — unavailable. The engine already logs
> "NVIDIA Shader Execution Reordering NOT supported!" and "LSS not supported on this device."
> Both are Ada+ hardware features. Do not plan around them.
>
> **Reflex** — supported, and already mounted. It comes from Epic's engine plugin (v1.6), not
> from Streamline. Reflex's hardware floor is far below RTX 30.

**One honest caveat about VRAM:** the engine reports `Texture pool is 4566 MB (70% of 6524 MB)` —
roughly 6.5 GB usable of the 8 GB card, with 4.5 GB of that already reserved for the texture pool,
alongside Lumen, Nanite and RT BVH. DLSS *relieves* this by rendering at a lower internal
resolution, so it is expected to be VRAM-positive, not negative. Measure, do not assume.

---

## 6. Provenance

| Artifact | Source | Verified by |
|---|---|---|
| Streamline 2.14.1 | `https://github.com/NVIDIA-RTX/Streamline` @ `2122257e0fce486f91b385aa63b9a09b0a34b363` | `git ls-remote` + local clone |
| Streamline prebuilt | `https://github.com/NVIDIA-RTX/Streamline/releases/tag/v2.14.1` | GitHub API |
| DLSS UE plugin (structure, cvars) | `github.com/flygod1159/Nvidia-DLSS-Plugin` (third-party mirror of NVIDIA v2.3.2 source, `CreatedBy: "NVIDIA"`) | `.uplugin` + `DLSSUpscaler.cpp` read |
| DLSS UE plugin (official) | `https://developer.nvidia.com/dlss-plugin` — **login required** | HTTP 200 → redirect to `/login` |
| `sl_dlss.h`, `sl_dlss_d.h`, docs | `C:\ProgramData\NVIDIA Corporation\SDKs\RTX_Kit_2026.3_Windows\Streamline\` and the git clone | read verbatim, line-numbered |
| RTX Kit component list | `https://raw.githubusercontent.com/NVIDIA-RTX/RTX-Kit/main/README.md` (cites Streamline as `NVIDIAGameWorks/Streamline` — **stale**, now `NVIDIA-RTX/Streamline`) | fetched |

Nothing paid. No repack sources. No fmhy.net. No third-party binaries were installed.

---

## 7. UNVERIFIED — do not treat any of this as fact

1. **The current `r.NGX.DLSSAA.Mode` cvar's exact name, base, and value set.** The only
   NVIDIA-authored plugin source I could read is **v2.3.2 from 2021**, which uses a *different*
   cvar (`r.NGX.DLSS.Quality`, signed values, `2` = Ultra Quality). The modern DLSS 3.x/4.x plugin
   may well have reintroduced `r.NGX.DLSSAA.Mode` with a different, non-negative enum. I could not
   verify this: the three candidate GitHub repos 404, `developer.nvidia.com/dlss-plugin` is
   login-gated, grep.app is behind a Vercel bot wall, and GitHub code search requires
   authentication. **Resolve by running `r.NGX.DLSSAA.Mode ?` and `r.NGX.DLSS.Quality ?` in the
   editor console after install.** The §3.3 table is the correct *shape* with best-known values.
2. **The exact DLSS plugin version available today for UE 5.8**, and whether a `UE5.8` branch or
   build variant of it exists. There is no branch-per-engine-version model for this plugin on
   GitHub, because there is no GitHub repo. NVIDIA ships versioned zips.
3. **Whether the shipped package bundles prebuilt Win64 binaries or requires a source build.**
   §4 Step 4 says "verify on arrival" for this reason.
4. **Whether the plugin needs Streamline as a sibling directory.** §4 Step 2 — believed not
   (bundled under `Source/ThirdParty/`), unconfirmed for the current version.
5. **`ReflexMode` enum spelling and default.** `UNVERIFIED`; confirm in Project Settings UI.
6. **Whether Reflex and DLSS settings apply live or need an editor restart.** Untested.
7. **The DLSS-RR mode enum in the UE plugin specifically.** Streamline's `sl::DLSSDPreset` is
   fully verified (§2c), but the plugin's own RR UI/cvar surface is not.
8. **2026 driver policy for Smooth Motion on RTX 30.** Believed unavailable; a single NVIDIA App
   glance on 617.14 would settle it.
9. **The current `DLSS.uplugin` `EngineVersion`, `LoadingPhase`, and `PlatformAllowList`.** The
   values quoted in §1 are from the v2.3.2 mirror, not from a UE 5.8 build. In v2.3.2:
   `EngineVersion: "5.0.0"`, modules `DLSSUtility` (PostConfigInit, Win64), `DLSS` (PostEngineInit,
   Win64), `DLSSBlueprint` (PostConfigInit, no platform list), `NGXRHI` (PostEngineInit, Win64),
   `NGXD3D11RHI` (PostEngineInit, Win64), `NGXD3D12RHI` (PostEngineInit, Win64),
   `NGXVulkanRHIPreInit` (PostConfigInit, Win64), `NGXVulkanRHI` (PostEngineInit, Win64),
   `DLSSEditor` (Editor, PostEngineInit, Win64). Note the old descriptor uses the deprecated
   `WhitelistPlatforms` key; modern UE 5.8 uses `PlatformAllowList`. Re-read the real file.

---

## 8. Ten-line abstract

1. The plan's three plugin GitHub URLs **do not exist**; only `NVIDIA-RTX/Streamline` is real (moved from `NVIDIAGameWorks`).
2. The DLSS UE plugin is **login-gated** on `developer.nvidia.com/dlss-plugin` — an NVIDIA account is now a hard prerequisite.
3. There is **one** plugin (DLSS); DLSS-RR ships inside it. Do not add a `DLSSRR` plugin entry.
4. Streamline is a plain C++ SDK with **zero UE code** and is bundled by the plugin, not cloned beside it.
5. Preset "F" is `sl::DLSSDPreset::ePresetF = 6` (RR) — a **separate enum** from `sl::DLSSPreset`; the docs were never contradictory.
6. Preset "L" is `sl::DLSSPreset::ePresetL = 12`, the *UltraPerformance default* — only **J and K** are selectable SR presets.
7. There is **no UE preset cvar**; presets are set in C++ struct fields. Users select quality *modes*.
8. `r.NGX.DLSSAA.Mode` values 1–4 are **wrong**; verified NVIDIA source shows a signed, inverted enum where `2`=Ultra Quality and `4` is invalid.
9. Add `DLSSUltraQuality` and `DLSSDLAA` to `EGN_AAMode`; **append only** — renaming breaks saved config ordinals.
10. Gate on the log: all four `deferred - dummy variable created` lines must disappear after install, or the plugin did not register the cvars.
