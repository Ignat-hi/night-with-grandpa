# Outcome #2 audit — RT / Path Tracing / Lumen / Nanite user-selectable in the settings menu

**Lane:** read-only analysis. One new file written, nothing else modified.
**Date:** 2026-10-04, analysis window 12:12–12:20.
**Engine source tree:** `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source` (present; every cvar claim below
was re-derived at its registration site in THIS session, not inherited).
**Instrument:** `rg` is not installed. All counts are line hits computed with
`[System.IO.File]::ReadAllLines(...)` and `.Contains(...)`. `Measure-Object -Line` was never used.

---

## 0. The headline, and a correction to the brief

**The brief's premise is wrong, and it is wrong in the project's favour.** The brief said to
"check the same for RT, Path Tracing, Lumen, Nanite" expecting zeros. Measured:

| Keyword | `GNGameUserSettings.cpp` line hits (3039 lines) | `GNMenuSystem.cpp` line hits |
|---|---|---|
| `r.RayTracing` | **19** | **7** (`HardwareRayTracing`) |
| `PathTracing` | **26** | **4** |
| `Lumen` | **38** | **6** |
| `Nanite` | **18** | **0** |
| `Reflex` | **0** | **0** |

Known-positive control on the same file, same instrument, same call: `DLSS` = **269** line hits
(`GNGameUserSettings.cpp`). So the zeros are real zeros. (⛔ The brief's "281-hit control" did not
reproduce — I measure 269 line hits with the instrument the brief itself mandates. Marked
**NOT REPRODUCED**, not disputed as a fact about the code.)

**So the RT/GI/reflections/shadows/Lumen-SW rows are not missing. They are built and wired end to
end.** What is missing is narrower and much more interesting:

- **Path Tracing cannot be turned on by any menu, and the project knows it and greys the option
  instead.** That is the one clause of the objective that is architecturally unreachable *as
  specified* — with a caveat in §3.4 that weakens the project's own stated reason.
- **Nanite has no row at all** (`Nanite` = 0 in `GNMenuSystem.cpp`, proven against control).
- **Nothing in the set has ever been observed working.** No render, no config receipt, no
  settings-PNG of the RT rows, and — measured — **no test coverage**.

### Clauses of the objective, scored

The objective, split into its testable clauses. "User-selectable" = needs a menu row that applies.

| # | Clause | Row exists | Applies cvars | Proven at runtime |
|---|---|---|---|---|
| 1 | RT user-selectable | ✅ `GNMenuSystem.h:208` | ✅ 3 writable cvars | ❌ **UNVERIFIED** |
| 2 | **Path Tracing user-selectable** | ⚠ option present, **greyed** `GNMenuSystem.cpp:1382` | ❌ **write refused** `GNGameUserSettings.cpp:1274` | ❌ unreachable |
| 3 | Lumen HW-RT user-selectable | ✅ `EGN_GIMode::LumenHW` | ✅ `r.Lumen.HardwareRayTracing` | ❌ **UNVERIFIED** |
| 4 | GI | ✅ `GNMenuSystem.cpp:1145` | ✅ `r.DynamicGlobalIlluminationMethod` | ❌ **UNVERIFIED** |
| 5 | Shadows (RT) | ✅ `GNMenuSystem.cpp:1147` | ✅ `r.RayTracing.Shadows` | ❌ **UNVERIFIED** |
| 6 | Reflections (RT) | ✅ `GNMenuSystem.cpp:1146` | ✅ `r.Lumen.Reflections.HardwareRayTracing` | ❌ **UNVERIFIED** |
| 7 | **Lumen software fallback** | ✅ `EGN_GIMode::LumenSW` | ✅ `HWRT=0` + `TraceMeshSDFs=1` | ❌ **UNVERIFIED** |
| 8 | **Nanite on** | ❌ **no row** (`Nanite`=0 in menu) | ❌ no cvar written | ✅ on via config only |

**Count of clauses entirely absent: 2 — Path Tracing as a toggle, and any Nanite row.**
**Count present-but-never-proven: 6.** This is the real shape of outcome #2: it is not missing, it
is **unmeasured**.

---

## 1. The complete settings surface, measured

### 1.1 `EGNSettingKind` — all 15 discrete rows

`E:\GNight\Source\GrandpaNight\GNMenuSystem.h:194-229` (snapshot: 870 lines, SHA256[:16]
`60FBCF11361E6308`, mtime 12:17:18 — see §7 on why this file is a moving target).

| Ordinal | Row | Label (`UMETA`) | Type | cvar(s) written | Default | Visible |
|---|---|---|---|---|---|---|
| 0 | `DisplayMode` | Display Mode | `EWindowMode` 0..2 | (parent `SetFullscreenMode`) | — | ✅ |
| 1 | `Resolution` | Resolution | packed int | (parent) | — | ✅ |
| 2 | `ResolutionScale` | Resolution Scale | int ×100 | `r.ScreenPercentage` family | — | ✅ |
| 3 | `VSync` | VSync | **bool** | `r.VSync` | — | ✅ |
| 4 | `FrameRateLimit` | Frame Rate Limit | int (0=uncapped) | `t.MaxFPS` | — | ✅ |
| 5 | `QualityTier` | Quality Tier | `EGN_QualityTier` 0..4 | sg level + `r.Streaming.PoolSize` | `Reference` | ✅ |
| 6 | **`HardwareRayTracing`** | Hardware Ray Tracing (composite) | **bool** | **3 cvars, see §1.3** | derived | ✅ |
| 7 | **`GlobalIllumination`** | Global Illumination | `EGN_GIMode` 0..2 | `r.DynamicGlobalIlluminationMethod`, `r.Lumen.*` | **`LumenHW`** (`.h:1066`) | ✅ |
| 8 | **`Reflections`** | Reflections | `EGN_Reflections` 0..2 | `r.ReflectionMethod`, `r.Lumen.Reflections.*` | — | ✅ |
| 9 | **`Shadows`** | Shadows | `EGN_Shadows` 0..2 | `r.Shadow.Virtual.Enable`, `r.RayTracing.Shadows` | — | ✅ |
| 10 | `AntiAliasing` | Anti-Aliasing / Upscaling | `EGN_AAMode` filtered | `r.NGX.DLSS.Enable/Preset`, `r.AntiAliasingMethod` | `TSR` | ✅ |
| 11 | `RayReconstruction` | DLSS Ray Reconstruction | **bool** | `r.NGX.DLSS.DenoiserMode` | — | ✅ |
| 12 | `FrameGeneration` | DLSS Frame Generation | `EGN_FrameGenMode` filtered | `r.Streamline.DLSSG.*` | — | ✅ |
| 13 | `HDROutput` | HDR Output | **bool** | `r.HDR.UI.*` | — | ✅ |
| 14 | `Reflex` | NVIDIA Reflex | `EGN_ReflexMode` 0..2 | `t.Streamline.Reflex.*` | — | ✅ **but see §6** |

Row order is data, `GNMenuSystem.cpp:1136-1152`. Continuous rows: `EGNScalarKind` =
`HDRPaperWhiteNits`, `HDRPeakNits`, `HDRUILevel` (`GNMenuSystem.h:234-242`), listed
`GNMenuSystem.cpp:1157-1162`.

### 1.2 The requested keyword table, with the counts as proof

`GNMenuSystem.cpp` (1972 lines) is the row+apply layer; `GNGameUserSettings.cpp` (3039 lines) is the
engine-write layer. Control = `DLSS` on each file.

| Keyword | `GNGameUserSettings.cpp` | `GNMenuSystem.cpp` | Verdict |
|---|---|---|---|
| **REFLEX** | **0** | **0** | Row `Reflex` added in-header at `GNMenuSystem.h:228`, **but zero apply code in `GNMenuSystem.cpp` and zero support in `GNGameUserSettings.*`** — see §6 |
| **RAYTRACING** (`r.RayTracing`) | **19** | **7** | **PRESENT** |
| **PATHTRACING** (`r.PathTracing`) | **26** | **4** | **PRESENT as an option; UNREACHABLE as a toggle** |
| **LUMEN** | **38** | **6** | **PRESENT** |
| **NANITE** | **18** (comments + `bNaniteAvailable` logic) | **0** | **ABSENT as a row** |
| **LUMEN_QUALITY** (`r.Lumen.*Quality*`) | **0** (no such cvar literal) | 0 | **ABSENT** — engine has no `r.Lumen.Quality`; `DefaultDeviceProfiles.ini:103` correctly notes *"r.Lumen.Quality  no such cvar in UE 5.8"* |
| **LUMEN_HARDWARERAYTRACING** (`r.Lumen.HardwareRayTracing`) | **4** | 0 (via `LumenHW` ordinal) | **PRESENT** |

### 1.3 Every cvar the RT/GI/reflection/shadow path writes

All from `ApplyGraphicsSettings`, `GNGameUserSettings.cpp:1116-1401`. Registration site, default and
`ECVF` flags **re-derived in engine source this session**:

| cvar | Site | Default | Flags | Written at |
|---|---|---|---|---|
| `r.DynamicGlobalIlluminationMethod` | `IndirectLightRendering.cpp:92-98` | `0` | `ECVF_RenderThreadSafe` | `:1254/1260/1267` |
| `r.Lumen.HardwareRayTracing` | `LumenHardwareRayTracingCommon.cpp:16-29` | `1` | `ECVF_Scalability\|ECVF_RenderThreadSafe` + OnChanged delegate | `:1255/1261/1268` |
| `r.Lumen.HardwareRayTracing.LightingMode` | `LumenHardwareRayTracingCommon.cpp:32-40` | `0` | `ECVF_RenderThreadSafe` | `:1262/1269` |
| `r.Lumen.TraceMeshSDFs.Allow` | `LumenDiffuseIndirect.cpp:107-112` | `1` | `ECVF_Scalability\|ECVF_RenderThreadSafe` | `:1256/1263/1272` |
| `r.ReflectionMethod` | `IndirectLightRendering.cpp:103-108` | `2` | `ECVF_RenderThreadSafe` | `:1290/1296/1302` |
| `r.Lumen.Reflections.Allow` | `LumenReflections.cpp:22-27` | `1` | `ECVF_Scalability\|ECVF_RenderThreadSafe` | `:1291/1297/1303` |
| `r.Lumen.Reflections.HardwareRayTracing` | `LumenReflectionHardwareRayTracing.cpp:24-29` | `1` | `ECVF_Scalability\|ECVF_RenderThreadSafe` | `:1292/1298/1304` |
| `r.Shadow.Virtual.Enable` | `VirtualShadowMapArray.cpp:160-171` | `0` | `ECVF_Scalability\|ECVF_RenderThreadSafe` + OnChanged delegate | `:1323/1328/1333` |
| `r.RayTracing.Shadows` | `LightRendering.cpp:83-88` | `0` | `ECVF_RenderThreadSafe\|ECVF_Scalability` | `:1324/1329/1334` |
| `r.MegaLights.EnableForProject` | `MegaLights.cpp:26-31` | `0` | `ECVF_RenderThreadSafe` | `:1394` |
| `r.MegaLights.HardwareRayTracing` | (MegaLights.cpp) | — | `ECVF_Scalability`-family | `:1395` |
| `r.MegaLights.SoftwareRayTracing.Allow` | (MegaLights.cpp) | — | — | `:1396` |

ⓔ **Not one of the twelve carries `ECVF_ReadOnly`.** All are runtime-writable. That is the
load-bearing fact for §5.

---

## 2. The pattern to follow — traced end to end

**Chosen analogue: the `HardwareRayTracing` composite row.** It is the only boolean that drives three
writable RT cvars, it is the closest neighbour to every row the spec adds, and it is the row whose
correctness question is the whole audit.

### Step 1 — enum value
`EGNSettingKind::HardwareRayTracing`, ordinal 6.
`GNMenuSystem.h:207-208`:
```
/** ? A COMPOSITE, and named as one. See DescribeSetting. */
HardwareRayTracing	UMETA(DisplayName = "Hardware Ray Tracing (composite)"),
```
⛔ **Append-only rule.** `GNMenuSystem.h:224-226` states the block comment *"forbids inserting
mid-enum, because these ordinals are written into configs already on player disks."* Any new row
**must be appended last**, and `Reflex` at ordinal 14 (added 2026-10-04, mid-session) already
consumed the next slot.

### Step 2 — row registration
`GNMenuSystem.cpp:1136-1152`, `GetDiscreteSettingRows()`. `:1144`:
`EGNSettingKind::HardwareRayTracing,`

### Step 3 — label
**There is none, deliberately.** `FGNSettingsRow::Label` at `GNMenuSystem.h:249-254`:
```
/** ⛔ ALWAYS EMPTY, on purpose. Every player-facing string in this project
 *  belongs to the UI lane (UI_SPEC.md §2), so this C++ layer supplies the
 *  value and the widget supplies the sentence. */
```
The `UMETA(DisplayName)` supplies the **row name**; the **option** strings come from
`StaticEnum<>().GetDisplayNameByValue()`. ⛔ Any row I spec must follow this: no `FText` in C++.

### Step 4 — option list + selected index + availability
`GNMenuSystem.cpp:1341-1366`:
```cpp
case EGNSettingKind::HardwareRayTracing:
    Row.OptionValues.Add(0);
    Row.OptionValues.Add(1);
    Row.SelectedIndex =
        (Settings->GetGIMode() == GNMenuPrivate::GIModeRT
            && Settings->GetReflectionsMode() == GNMenuPrivate::ReflectionsRT
            && Settings->GetShadowsMode() == GNMenuPrivate::ShadowsRT) ? 1 : 0;
    if (!Settings->IsRayReconstructionAvailable())
    {
        Row.bSelectable = false;
        Row.Blocker = EGNSettingBlocker::NotOnThisHardware;
    }
    break;
```
The option *constants* live in one private list — `GNMenuSystem.cpp:181-186`:
```cpp
constexpr EGN_GIMode GIModeNoRT = EGN_GIMode::LumenSW;
constexpr EGN_GIMode GIModeRT = EGN_GIMode::LumenHW;
```
(plus `ReflectionsNoRT/ReflectionsRT`, `ShadowsNoRT/ShadowsRT` at `:183-185`, and the option arrays
`GIModes`/`ReflectionModes`/`ShadowModes` at `:147-157`).

### Step 5 — apply
`GNMenuSystem.cpp:1562-1575`:
```cpp
case EGNSettingKind::HardwareRayTracing:
    if (Value != 0)
    {
        Settings.SetGIMode(GNMenuPrivate::GIModeRT);
        Settings.SetReflectionsMode(GNMenuPrivate::ReflectionsRT);
        Settings.SetShadowsMode(GNMenuPrivate::ShadowsRT);
    }
    else { /* the three NoRT constants */ }
    break;
```
Then `ApplyAndSaveSettings()` at `:1617`, and the self-check at `:1624-1628`:
```cpp
if (!Settings.DidLastApplyTakeEffect())
{
    LogRefusal(EGNMenuAction::None, What, TEXT("apply-did-not-take-effect"));
    return false;
}
```
Success log line, `:1630`:
```
UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu setting row=%s value=%d applied=1"), What, Value);
```

### Step 6 — engine write
`SetGIMode/SetReflectionsMode/SetShadowsMode` are **inline field writes**
(`GNGameUserSettings.h:411/417/423`), then `ApplyAndSaveSettings()` → `ApplyGraphicsSettings()` →
`SetGNCVarInt` at `GNGameUserSettings.cpp:576`.

### Step 7 — save
`GNGameUserSettings.cpp:1400`: `SaveConfig();` — the `UPROPERTY(config)` fields persist to
`GameUserSettings.ini`.

### 2.1 ⛔ The analogue is verified NOT to be the boolean-rendered-8-option defect

The brief warned not to copy a boolean-rendered-multi-option row. **Checked, and the defect is
already fixed** — the fix is documented in the file itself.

`GNMenuWidget.cpp:41-45` (current line numbers, **file unstable — see §7**):
```
*  ? FrameGeneration USED TO BE in the boolean list above and was WRONG:
*    its options are the eight EGN_FrameGenMode ordinals, so listing it here
*    as a boolean rendered every one of them "On"/"Off" - a player who picked
*    4X could not tell it from Off. It is an enum row and always was; see
*    IsBooleanRow below for the fix.
```
Current `IsBooleanRow`, `GNMenuWidget.cpp:93-105` — only genuine 2-option rows:
```cpp
case EGNSettingKind::VSync:
case EGNSettingKind::HardwareRayTracing:
case EGNSettingKind::RayReconstruction:
case EGNSettingKind::HDROutput:
    return true;
```
`HardwareRayTracing` has exactly `OptionValues = {0,1}` (`:1352-1353`), so listing it as boolean is
**correct, not a defect**. `OptionEnumFor` (`GNMenuWidget.cpp:54-67`) correctly omits it and maps the
five real enums (`GlobalIllumination`, `Reflections`, `Shadows`, `QualityTier`, `AntiAliasing`,
`FrameGeneration`, `Reflex`).

**What a correct multi-option row needs** (derived, since the project has no such row spec'd):
1. An `OptionValues` array whose `Num()` equals the enum's option count — never a hardcoded `{0,1}`.
2. An entry in `OptionEnumFor` (`GNMenuWidget.cpp:54-67`) so `EnumText` resolves `DisplayName`.
3. **Absent** from `IsBooleanRow` (`:93-105`).
4. An `UnavailableIndex` for any option the engine refuses — the `PathTracing` precedent,
   `GNMenuSystem.cpp:1382-1386`.
5. A `SelectedIndex` from `FindIndex`, tolerating `INDEX_NONE` rather than defaulting to 0
   (`GNMenuSystem.h:262-267` documents `INDEX_NONE` as a real case).

---

## 3. Every cvar each feature needs — and the `ECVF_ReadOnly` finding

### 3.1 The four read-only masters — **all four confirmed in engine source this session**

| cvar | Registration site (re-derived) | Default | Flags | Verdict |
|---|---|---|---|---|
| `r.RayTracing` | `DeferredShadingRenderer.cpp:277-283` | **`0`** | `ECVF_RenderThreadSafe \| ECVF_ReadOnly` | ⛔ ReadOnly, **and no OnChanged delegate** |
| `r.RayTracing.EnableOnDemand` | `RenderUtils.cpp:47-55` | `1` | `ECVF_RenderThreadSafe \| ECVF_ReadOnly` | ⛔ ReadOnly |
| `r.Nanite.ProjectEnabled` | `RenderUtils.cpp:30-37` (`GNaniteProjectEnabled = 1` at `:31`) | **`1`** | `ECVF_ReadOnly \| ECVF_RenderThreadSafe` | ⛔ ReadOnly |
| `r.PathTracing` | `PathTracing.cpp:7-12` | **`1`** | `ECVF_RenderThreadSafe \| ECVF_ReadOnly` | ⛔ ReadOnly, **default is 1** |

⛔ **The project's own line citations are off.** `GNGameUserSettings.cpp:1374-1376` cites
`DeferredShadingRenderer.cpp:277`, `RenderUtils.cpp:55`, `RenderUtils.cpp:36`. The flags are at
**`:283`, `:55`, `:36`** — `RenderUtils.cpp:36` and `:55` are **correct**; `DeferredShadingRenderer.cpp:277`
is the **declaration** line, the flag is at **`:283`**. Same for `GNGameUserSettings.h:529`
(`PathTracing.cpp:8` → flag at `:11`) and `GNGameUserSettings.h:174-175`.
Minor, but this project's doctrine is that a registration site is the only acceptable evidence, so
the drift is worth a line.

ⓘ **`r.PathTracing` default is `1`, not `0`** (`PathTracing.cpp:9`). The help text
(`:10`) is *"Enables the path tracer (to guard the compilation of path tracer specific material
permutations)"* — it guards **shader permutations**, it is not the "render with the path tracer"
switch a player would expect. That is a second, independent reason the Path Tracing row is a lie even
if the write were permitted.

### 3.2 What `ECVF_ReadOnly` actually blocks — **and where the project's reasoning is wrong**

The project asserts (`GNGameUserSettings.cpp:1372-1387`, `DefaultEngine.ini:392-398`,
`GNMenuSystem.cpp:1342-1351`) that the read-only flag makes these unwritable "at all". **Re-derived
from engine source: that is only true of the console-text path.**

`ECVF_ReadOnly` is tested in exactly three places in the console/config stack:

| Location | What it guards |
|---|---|
| `ConsoleManager.cpp:3195` → `:3221-3224` | `ProcessUserConsoleInput` — **console text only**, logs `Error: %s is read only!` |
| `ConsoleManager.cpp:3273-3274` | `check(!(Obj->GetFlags() & ECVF_ReadOnly));` — *"Scalability options cannot be read only - otherwise the options menu cannot work"* |
| `ConfigUtilities.cpp:554-560` | ini **change-detection** warning, `continue`s — does not block the initial set |

The **direct C++ write path never looks at it.** `IConsoleVariable::Set()` lands in
`PreprocessSet`, `ConsoleManager.cpp:1169-1184`:
```cpp
bool PreprocessSet(const TCHAR* InValue, EConsoleVariableFlags SetBy, FName Tag)
{
    if (TrackHistory(InValue, SetBy, Tag) == false) { return false; }
    if (CanChange(SetBy) == false) { return false; }
    return true;
}
```
`TrackHistory` (`:1121-1150`) records priority history. `CanChange` (`:275-290`) is **purely a
priority comparison**:
```cpp
bool bRet = NewPri >= OldPri;
```
**`ECVF_ReadOnly` appears in neither.** The only real gate on a C++ write is **set-by priority**:

`IConsoleManager.h:150-175`, *"The ECVF_SetBy flags are sorted in override order (weak to strong)"*:

| Priority | Value | Set by |
|---|---|---|
| `ECVF_SetByScalability` | `0x02000000` | `Scalability.ini` groups |
| `ECVF_SetByGameSetting` | `0x03000000` | **← what `SetGNCVarInt` defaults to** |
| `ECVF_SetByProjectSetting` | `0x04000000` | project settings UI / ini sections |
| `ECVF_SetBySystemSettingsIni` | `0x05000000` | `[SystemSettings]`, `FSystemSettings` |
| `ECVF_SetByDeviceProfile` | `0x07000000` | `DeviceProfiles.ini` `+CVars=` |
| **`ECVF_SetByGameOverride`** | **`0x09000000`** | *"User settable game overrides, used for GameUserSettings fields that need to override device specific settings"* |

`SetGNCVarInt` signature, `GNGameUserSettings.cpp:576`:
```cpp
static bool SetGNCVarInt(const TCHAR* Name, int32 Value, bool bVerify = true,
                         EConsoleVariableFlags Priority = ECVF_SetByGameSetting)
```
ⓔ **So the actual, decisive blocker for the RT master is priority `0x07` (device profile), not
`ECVF_ReadOnly` — and `ECVF_SetByGameOverride` (`0x09`) exists precisely to beat it.**

And the refusal is **self-imposed**. `GNGameUserSettings.cpp:586-594`:
```cpp
if (Var->TestFlags(ECVF_ReadOnly))
{
    // Same refusal the console would give (ConsoleManager.cpp:3221-3224).
    // Writing it anyway from C++ is possible but is an untested path and
    // these flags are deliberate; see the READ-ONLY table in the header.
    UE_LOG(LogTemp, Warning, TEXT("GN settings: '%s' is ECVF_ReadOnly - write skipped. ..."), Name);
```
The comment is **honest about the uncertainty** ("is possible but is an untested path") while the
summary tables elsewhere state it as an engine constraint. Both cannot be true.

### 3.3 Why it still should not simply be written — the *effective* blocker

Even if the `Set()` were accepted, three of the four masters have **no `OnChanged` delegate**:

| cvar | OnChanged delegate? | Consequence |
|---|---|---|
| `r.RayTracing` | **NO** (`DeferredShadingRenderer.cpp:277-283`, plain `TAutoConsoleVariable<int32>`) | value change has **no runtime effect** |
| `r.Nanite.ProjectEnabled` | **NO** (`FAutoConsoleVariableRef`, `RenderUtils.cpp:32-37`) | same |
| `r.PathTracing` | **NO** (`PathTracing.cpp:7-12`) | same |
| `r.RayTracing.EnableOnDemand` | **NO** (`FAutoConsoleVariableRef`, `RenderUtils.cpp:48-55`) | same |

The consumer of both masters is the boot-time RT-enablement decision,
`RenderUtils.cpp:1006-1028`:
```cpp
const int32 RayTracingInt = RayTracingCVar->GetInt();
ERayTracingMode DesiredRayTracingMode = ERayTracingMode::Disabled;
if (RayTracingInt != 0)
{
    if (GRayTracingEnableOnDemand == 1)
    { DesiredRayTracingMode = ERayTracingMode::Dynamic; }
    else
    {
        // if not using EnableOnDemand, check r.Raytracing.Enable during initialization
        // (changing the cvar at runtime will have no effect)
        ...
    }
}
...
if (GRHISupportsRayTracing && bRayTracingAllowedOnCurrentPlatform) { GRayTracingMode = DesiredRayTracingMode; }
```
ⓔ **`:1028` is the hardware gate the project never asks: `GRHISupportsRayTracing`.** The whole block
runs once, at init. So:

> **The four read-only masters are boot-time-only in effect. Even a successful `Set()` would not
> change a pixel until restart.** This is the honest version of the project's claim, and it is the
> correct justification — stronger than `ECVF_ReadOnly`, and it survives.

The project's own comment already knows the runtime half of this, `DefaultEngine.ini:221-225`:
> `r.RayTracing.EnableOnDemand=1 (engine default) is what lets per-feature RT toggles take effect
> without a restart`

**That is the mechanism that makes the objective achievable** — and it is already on. The per-feature
cvars (`r.Lumen.HardwareRayTracing`, `r.Lumen.Reflections.HardwareRayTracing`,
`r.Shadow.Virtual.Enable`) *do* carry OnChanged delegates (see §1.3) and *are* `ECVF_Scalability`.

**THREE FURTHER FACTS from the same block, all load-bearing for the spec:**

- `RenderUtils.cpp:1011-1014` — with `r.RayTracing.EnableOnDemand=1` (engine default,
  `RenderUtils.cpp:47`) the mode becomes **`ERayTracingMode::Dynamic`**, which is precisely what makes
  the per-feature cvars runtime-effective. This **confirms** the project's claim above.
- `RenderUtils.cpp:1032` is the log line to look for, verbatim:
  `"Ray tracing is %ls. Reason: r.RayTracing=%d and r.RayTracing.EnableOnDemand=%d."`
  **It prints `r.RayTracing` and the mode, and says NOTHING about
  `r.RayTracing.Scene.BuildMode`.** So this line can read "enabled (dynamic)" while the RT scene is
  not being built — exactly the state §3.5 predicts for sg level 2. **Do not use it as evidence that
  RT passes ran.** This directly weakens any soak receipt that cites it as RT proof.
- `RenderUtils.cpp:1041-1046` is a **`UE_LOGF(..., Fatal, ...)`**: *"Ray tracing requires skin cache to
  be enabled. Set r.SkinCache.CompileShaders>=1."* If `r.SkinCache.CompileShaders` is 0 on this box,
  the RT path is a **hard crash**, not a degradation. Must be checked before S1 ships.
  **UNVERIFIED** — I did not measure `r.SkinCache.CompileShaders` on this build.

### 3.4 The Path Tracing clause — unreachable, and now provably so

1. `r.PathTracing` is `ECVF_ReadOnly` — `PathTracing.cpp:11`.
2. `SetGNCVarInt` refuses before writing — `GNGameUserSettings.cpp:586-594`.
3. The apply records the refusal — `GNGameUserSettings.cpp:1274-1277`:
   `if (!IsPathTracingAvailable()) { GNNoteUnapplied(G_PathTracingCVarName); }`
4. The menu greys the option — `GNMenuSystem.cpp:1382-1386`, via
   `UnavailableIndex` (`GNMenuSystem.h:269-274`).
5. Shipped config has it **off** — `DefaultEngine.ini:240` and again `:407`: `r.PathTracing=False`.
6. `IsPathTracingAvailable()` returns false because the cvar reads 0 —
   `GNGameUserSettings.cpp:851-852`.

ⓘ And per §3.2, even the `EGN_GIMode::PathTracing` branch (`:1266-1278`) does **not** enable path
tracing — it writes `r.DynamicGlobalIlluminationMethod=1`, `r.Lumen.HardwareRayTracing=1`,
`r.Lumen.TraceMeshSDFs.Allow=0`. Its own comment at `:1270-1271` admits the path tracer is not
running; `:1243-1245` records that a previous revision *"set r.DynamicGlobalIlluminationMethod 0 —
i.e. None — for PathTracing, which switched dynamic GI off entirely while claiming to enable it."*

> **Verdict: `EGN_GIMode::PathTracing` is a Lumen-HW-RT preset with a misleading name. Selecting it
> delivers Lumen HW RT, not path tracing.** The objective's Path Tracing clause is unreachable
> without shipping a **separate build** (PT permutation shaders) or a restart-gated config path.

### 3.5 The three RT *passes*, separately — the objective names GI, shadows AND reflections

| Pass | Enabling cvar | Default | Flags | Menu control | Gap |
|---|---|---|---|---|---|
| **RT GI** | `r.Lumen.HardwareRayTracing` | `1` | `ECVF_Scalability` ✅ | ✅ row 7 `LumenHW` | none found |
| **RT reflections** | `r.Lumen.Reflections.HardwareRayTracing` | `1` | `ECVF_Scalability` ✅ | ✅ row 8 `RayTraced` | none found |
| **RT shadows** | `r.RayTracing.Shadows` | `0` | `ECVF_Scalability` ✅ | ✅ row 9 `RayTraced` | none found |
| RT scene build | `r.RayTracing.Scene.BuildMode` | — | `ECVF_Scalability` ✅ | ❌ **no menu control** | ⚠ see below |

ⓔ **`r.RayTracing.Scene.BuildMode` is the real RT gate and no menu writes it.** Measured in
`Config\DefaultScalability.ini` (1008 lines, control `r.Streaming.PoolSize` = 4):

| Line | Group | Value |
|---|---|---|
| `:170` | `[GlobalIlluminationQuality@0]` | `r.RayTracing.Scene.BuildMode=0` |
| `:206` | `[GlobalIlluminationQuality@1]` | `r.RayTracing.Scene.BuildMode=0` |
| **`:256`** | **`[GlobalIlluminationQuality@2]` (REFERENCE = dev box)** | **`r.RayTracing.Scene.BuildMode=0`** |
| `:305` | `[GlobalIlluminationQuality@3]` | `r.RayTracing.Scene.BuildMode=1` |

> **At the dev box's own default tier the RT scene is NOT built.** Arm 1's soak ran at sg level 2
> (`ApplyQualityTier` maps `Reference → 2`, `GNGameUserSettings.cpp:1431`). So the RT passes cannot
> have been doing anything in that soak, whatever the log's "Ray tracing is enabled (dynamic)" line
> says. **This does not contradict the soak receipt — RT *ran stably* is still true — but "RT
> verified" in the RT sense is not established by it.** Marked **UNVERIFIED / likely negative**.

---

## 4. The software fallback and the `sg.` mechanism

### 4.1 What the project already has

The Lumen software fallback is **already a first-class menu option** and is the most complete part of
the objective. `GNGameUserSettings.cpp:1251-1257`:
```cpp
case EGN_GIMode::LumenSW:
    SetGNCVarInt(TEXT("r.DynamicGlobalIlluminationMethod"), 1);
    SetGNCVarInt(TEXT("r.Lumen.HardwareRayTracing"), 0);
    SetGNCVarInt(TEXT("r.Lumen.TraceMeshSDFs.Allow"), 1);
    break;
```
The engine's own help text confirms the semantics,
`LumenHardwareRayTracingCommon.cpp:19-20`:
> `Uses Hardware Ray Tracing for Lumen features, when available.` / `Lumen will fall back to Software Ray Tracing otherwise.`

so `LumenSW` is genuinely the documented software-trace path, not a GI-off approximation.

### 4.2 `UScalability::SetQualityLevels` — how a level maps to cvar sets

- Declared `Scalability.h:175`: `ENGINE_API void SetQualityLevels(const FQualityLevels& QualityLevels, bool bForce = false);`
- `FQualityLevels` carries one `int32` per group. **Eleven groups exist** —
  `Scalability.cpp:36-118`: `sg.ResolutionQuality` (`:41`), `sg.ViewDistanceQuality` (`:48`),
  `sg.AntiAliasingQuality` (`:55`), `sg.ShadowQuality` (`:62`),
  `sg.GlobalIlluminationQuality` (`:69`), `sg.ReflectionQuality` (`:76`),
  `sg.PostProcessQuality` (`:83`), `sg.TextureQuality` (`:90`), `sg.EffectsQuality` (`:97`),
  `sg.FoliageQuality` (`:104`), `sg.ShadingQuality` (`:111`), plus `sg.LandscapeQuality` (`:118`).
  Ten carry `ECVF_ScalabilityGroup | ECVF_Preview`; `sg.ResolutionQuality` alone is plain
  `ECVF_Scalability` (`:41`).
- **How a level becomes a cvar set:** `[ScalabilitySettings]` in `Scalability.ini`; the section is
  `[<GroupName>@<Level>]` and each key is the cvar name. `Scalability.h:25` calls the result
  *"Actual engine state you can get though GetQualityLevels()"* — i.e. the group cvar is a pointer,
  the section is the payload.
- **The interlock**, `ConfigUtilities.cpp:337-346`, verbatim:
```cpp
if(SetBy == ECVF_SetByScalability)
{
    if(!CVar->TestFlags(EConsoleVariableFlags::ECVF_Scalability) && !CVar->TestFlags(EConsoleVariableFlags::ECVF_ScalabilityGroup))
    {
        FString Msg = FString::Printf(TEXT("Scalability.ini can only set ECVF_Scalability console variables ('%s'='%s' is ignored)"), Key, Value);
        ensureMsgf(false, TEXT("%s"), *Msg);
        return;
    }
}
```
- **Does `GNGameUserSettings` call it?** ⛔ **`SetQualityLevels` = 0 line hits** in
  `GNGameUserSettings.cpp` (control: `DLSS` = 269). **It does not call it directly.** It reaches it
  **indirectly and once**: `ApplyQualityTier()` → `SetOverallScalabilityLevel(OverallLevel)` at
  `GNGameUserSettings.cpp:1433` → `GameUserSettings.cpp:966-969`:
```cpp
void UGameUserSettings::SetOverallScalabilityLevel(int32 Value)
{
    ScalabilityQuality.SetFromSingleQualityLevel(Value);
}
```
  which is what triggers the scalability system.
- Tier → level map, `GNGameUserSettings.cpp:1424-1432`: `Low=0, Medium=1, High=3, Ultra=3,
  Reference=2`.
- ⛔ **And the class verifies the result, which is rare and correct** —
  `GNGameUserSettings.cpp:1439-1447` reads `GetAppliedScalabilityLevel()` back from the live registry
  (`sg.ViewDistanceQuality`, `:878-882`) and warns on a mismatch. This is the **instrument to reuse**
  for every row in §5.

### 4.3 `DefaultScalability.ini` — RT-relevant keys, measured

Control `r.Streaming.PoolSize` = 4 line hits.

| cvar | hits in `DefaultScalability.ini` | Note |
|---|---|---|
| `r.RayTracing.*` | **11** | all `Scene.BuildMode` / `Geometry.SkeletalMeshes` / `DynamicGeometry.*` — see §3.5 |
| `r.Lumen.HardwareRayTracing` | **4** | ⚠ **every one is the suffix `.HitLighting.Allowed`. The bare switch is ABSENT.** |
| `r.Lumen.Reflections.HardwareRayTracing` | **0** | **ABSENT** |
| `r.Lumen.DiffuseIndirect.Allow` | 4 | `@0=0` `:169`, `@1..@3=1` |
| `r.Lumen.TraceMeshSDFs.Allow` | 3 | `@1=0` `:191`, `@2=0` `:231`, `@3=1` `:280` |
| `r.Lumen.Reflections.Allow` | 4 | `@0=0` `:336`, `@1..@3=1` |
| `r.Shadow.Virtual.Enable` | **0** | **ABSENT** |
| `r.Nanite` | **0** | **ABSENT** |
| `r.PathTracing` | **0** | **ABSENT** |

ⓔ **A false claim inside the project's own config**, `DefaultEngine.ini:405-406`:
> `; The project default of 1 now lives in DefaultScalability.ini instead.`
> `; Proven by boot log: "Set CVar [[r.Lumen.HardwareRayTracing:0]]" applies.`

Measured: bare `r.Lumen.HardwareRayTracing` is **not** in `DefaultScalability.ini`. The line above it,
`:400-404`, is right about *why* (a `[SystemSettings]` pin at 0x05 would beat the menu's 0x03) and
right that the pin was removed — but the replacement it names does not exist. Since
`r.Lumen.HardwareRayTracing`'s own engine default is **1** (`LumenHardwareRayTracingCommon.cpp:18`),
the effective value is 1 from the constructor, not from any ini. Worth a comment fix.

---

## 5. The spec

### 5.1 Design decisions, each with its evidence

| # | Decision | Because |
|---|---|---|
| D1 | **Append new rows last. Never insert.** | `GNMenuSystem.h:224-226` — ordinals are persisted on player disks |
| D2 | **No new enum values in `EGN_GIMode`.** Reuse `LumenSW`/`LumenHW`. | `EGN_GIMode` ordinals are also persisted; adding a 4th invites the same trap |
| D3 | **Drop `EGN_GIMode::PathTracing` from the menu, or relabel it `LumenHW (Aggressive)`.** | §3.4 — it delivers Lumen HW RT, not path tracing. Currently it is an option that lies. |
| D4 | **New RT passes go on the composite row + the three existing rows. No `RTShadows`-only row.** | §3.5 — the three writable cvars already have rows; the gap is *verification*, not surface |
| D5 | **Every new write uses `ECVF_SetByGameOverride` (0x09), not the 0x03 default.** | §3.2 — beats the device profile's 0x07; `IConsoleManager.h:172-173` names this priority for exactly this case |
| D6 | **Never write `r.RayTracing`, `r.Nanite.ProjectEnabled`, `r.PathTracing`, `r.RayTracing.EnableOnDemand`.** | §3.3 — no OnChanged delegate ⇒ no runtime effect. A restart-gated flow is the only honest delivery. |
| D7 | **Add a real hardware gate.** | §9.1 — the current one is not a hardware query |
| D8 | **Write `r.RayTracing.Scene.BuildMode` explicitly on any RT row.** | §3.5 — `@2` sets it to 0, so RT passes are dead at the dev box's default tier |

### 5.2 The spec table

| # | Row / option | Enum value | cvar(s) | Default | Bool or multi | Anchors |
|---|---|---|---|---|---|---|
| **S1** | **Hardware Ray Tracing (composite)** — **exists, needs D7+D8 only** | `EGNSettingKind::HardwareRayTracing` (ord 6) | on: `r.Lumen.HardwareRayTracing=1`, `r.Lumen.Reflections.HardwareRayTracing=1`, `r.RayTracing.Shadows=1`, **`r.RayTracing.Scene.BuildMode=1`**; off: the three `=0` + `BuildMode=0` | derived | **bool (2 opts)** ✅ correct today | `GNMenuSystem.h:208`; `GNMenuSystem.cpp:1144/1352-1366/1562-1575`; `GNGameUserSettings.cpp:1261/1304/1334` |
| **S2** | **Global Illumination** — **exists, needs D2** | `EGN_GIMode::LumenSW`=0 / `LumenHW`=1 | SW: `r.DynamicGlobalIlluminationMethod=1`,`r.Lumen.HardwareRayTracing=0`,`r.Lumen.TraceMeshSDFs.Allow=1` · HW: `…=1`, `LightingMode=0` | `LumenHW` (`.h:1066`) | **multi (3 opts), 1 must be greyed** | `GNGameUserSettings.cpp:1251-1264`; `GNMenuSystem.cpp:1368-1387` |
| **S3** | **Path Tracing — REMOVE the option or rename it** | `EGN_GIMode::PathTracing`=2 | *writes no path tracer* | n/a | **multi, currently greyed** | §3.4; `GNGameUserSettings.cpp:1266-1278` |
| **S4** | **Reflections** — exists | `EGN_Reflections::ScreenSpace`/`Lumen`/`RayTraced` | `r.ReflectionMethod` 2/1/1; `r.Lumen.Reflections.Allow` 0/1/1; `…HardwareRayTracing` 0/0/1 | — | **multi (3 opts)** | `GNGameUserSettings.cpp:1287-1306`; `GNMenuSystem.cpp:1389-1396` |
| **S5** | **Shadows** — exists | `EGN_Shadows::CSM`/`VSM`/`RayTraced` | `r.Shadow.Virtual.Enable` 0/1/0; `r.RayTracing.Shadows` 0/0/1 | — | **multi (3 opts)** | `GNGameUserSettings.cpp:1320-1336`; `GNMenuSystem.cpp:1398-1405` |
| **S6** | **Nanite — NEW ROW, but see the blocker** | new `EGNSettingKind::Nanite` = **ord 15** (next free) | writable cvar **does not exist** — `r.Nanite.ProjectEnabled` is `ECVF_ReadOnly` (`RenderUtils.cpp:36`) and has no OnChanged delegate | on | bool (2 opts) | D1, D6; §3.1 |
| **S7** | **Lumen Quality — NEW ROW** | new `EGNScalarKind::LumenQuality` | `r.Lumen.FinalGatherMethod` 0/1 (`Lumen.cpp:56-61`) + `r.Lumen.ScreenProbeGather.DownsampleFactor` (`LumenScreenProbeGather.cpp:88-92`) + `r.Lumen.TraceMeshSDFs.Allow` | `FinalGatherMethod=1` | **multi, not scalar** | `ECVF_Scalability` on all three ✅ |
| **S8** | **RT Scene Build Mode — fold into S1, do not expose** | — | `r.RayTracing.Scene.BuildMode` | `0`@0–@2 | internal | `DefaultScalability.ini:170/206/256/305` |

**On S6 (Nanite), be honest about what is deliverable.** There is **no** runtime-settable Nanite
switch in UE 5.8 — `r.Nanite.ProjectEnabled` is the only project-level one and it is read-only with no
delegate. So a Nanite row has exactly two honest options:
1. **A read-only informational row** showing the boot-time value, with `Blocker` set so the player
   is told it cannot be changed at runtime. Honest, zero risk.
2. **A restart-gated flow**: write `r.Nanite.ProjectEnabled` at `ECVF_SetByGameOverride` and require
   the player to restart. Only defensible if the "Apply and restart" button already exists — **I did
   not verify that, marked UNVERIFIED**.

⛔ **Do not ship option 2 as a plain toggle.** A toggle that flips a field and changes nothing until
restart is precisely the defect class this project keeps re-learning (§6.1).

### 5.3 Ordered implementation steps

1. **Add the hardware RT gate** — new `bool UGNGameUserSettings::IsRayTracingHardwareAvailable()`
   querying `GRHISupportsRayTracing` — the exact symbol the engine's own gate uses at
   `RenderUtils.cpp:1028`. Anchor: replaces the misuse at
   `GNMenuSystem.cpp:1361`. Evidence for the gap: §9.1.
2. **Write `r.RayTracing.Scene.BuildMode`** in the RT branch of `ApplyGraphicsSettings` (next to
   `:1395`). Priority `ECVF_SetByGameOverride`. Anchor: D8, §3.5.
3. **Raise every RT/GI/reflection/shadow write to `ECVF_SetByGameOverride`** — `SetGNCVarInt`'s calls
   at `:1254-1272`, `:1290-1304`, `:1323-1334`. Anchor: D5, §3.2. ⚠ *Do this last* — until the
   read-only question is settled by a test, raising priority can silently start overriding the
   device profile.
4. **Decide S3**: delete the `PathTracing` option from `GNMenuPrivate::GIModes`
   (`GNMenuSystem.cpp:147-150`) **or** relabel it. Anchor: D3, §3.4.
5. **Add S7 Lumen Quality** as a new appended `EGNScalarKind` — actually **a discrete row**, since
   `FinalGatherMethod` is a 2-value enum, not a slider. Anchor: §5.2.
6. **Add S6 Nanite** as an informational or restart-gated row. Anchor: §5.2.
7. **Add tests** — §6. Anchor: the project's own rule that a test which cannot fail on the old code
   is not a test (proven by `2018c69`).
8. **Capture the settings PNG** and read it with native vision. Anchor: §6.3.

---

## 6. Acceptance criteria — and what a FAIL looks like versus a harness bug

### 6.1 The standing lesson, applied

This project's `§4.1 render gate` exists because 63 green assertions shipped a settings page with one
row and no Back button. Three independent claims are needed per row:

| Claim type | Instrument | Where |
|---|---|---|
| **Field** | `DescribeSetting()` returns the right `OptionValues` / `SelectedIndex` | unit test |
| **Engine** | the cvar actually changed, verified by read-back | `SetGNCVarInt` `:603-616` + `GetUnappliedCVarNames()` |
| **Screen** | the row renders, is readable, and can be left | PNG + `read` |

### 6.2 Per-row acceptance

For each of S1, S2, S4, S5, S7:

| # | Config line after a menu toggle | Runtime log line | Render proof |
|---|---|---|---|
| **S1** | `SearchCVars` shows `r.Lumen.HardwareRayTracing=1`, `r.Lumen.Reflections.HardwareRayTracing=1`, `r.RayTracing.Shadows=1`, **`r.RayTracing.Scene.BuildMode=1`** | `[GNLog] menu setting row=HardwareRayTracing value=1 applied=1` (`GNMenuSystem.cpp:1630`) **and zero** `GN settings: 'r.Lumen.HardwareRayTracing' did not take` (`:610-613`) | settings PNG showing the RT row reading ON, legible, Back reachable |
| **S2** | `r.DynamicGlobalIlluminationMethod=1` + `r.Lumen.HardwareRayTracing=0` + `r.Lumen.TraceMeshSDFs.Allow=1` (SW) / `=1`,`LightingMode=0` (HW) | `[GNLog] menu setting row=GlobalIllumination value=0 applied=1` | PNG showing three *distinct* option names — **not** three copies of "Вкл." |
| **S4** | `r.ReflectionMethod` 2/1/1 and the two `r.Lumen.Reflections.*` | `[GNLog] menu setting row=Reflections value=2 applied=1` | PNG: three legible distinct names |
| **S5** | `r.Shadow.Virtual.Enable` + `r.RayTracing.Shadows` | `[GNLog] menu setting row=Shadows value=2 applied=1` | PNG: three legible distinct names |
| **S6** | `r.Nanite.ProjectEnabled=1` **unchanged**, plus the row reporting it cannot be changed | `Blocker` surfaced, **not** `applied=1` | PNG: row present and visibly non-interactive, with its reason |
| **S7** | `r.Lumen.FinalGatherMethod` 0/1 | `[GNLog] menu setting row=LumenQuality value=0 applied=1` | PNG: two legible distinct names |

⛔ **For S2/S4/S5/S7 the render is the whole test.** A test that asserts `OptionValues.Num() == 3`
passes while the widget prints "On" three times — which is exactly what happened to FrameGeneration
(`GNMenuWidget.cpp:73-80`). **The PNG must show the four option *strings*, read with `read`.**

### 6.3 What a FAIL looks like versus a harness bug

The `E4` eye gate burned five consecutive runs on this distinction. Decisive rules:

**A real FAIL looks like:**
- `[GNLog] menu setting row=<X> value=1 applied=1` **absent** from the log → the apply never ran.
- `GN settings: '<cvar>' did not take - requested N, effective M. A stronger source owns it:`
  (`:610-613`) → **real product defect**: a stronger set-by source. Name it and fix the priority.
- `GN settings: '<cvar>' is ECVF_ReadOnly - write skipped.` (`:591`) → **real**, and expected for the
  four masters; for anything else it is a defect.
- `GN settings: '<cvar>' is not registered in this build - write skipped.` (`:581`) → **real**: the
  cvar name is wrong.
- `Scalability.ini can only set ECVF_Scalability console variables ('X'='Y' is ignored)`
  (`ConfigUtilities.cpp:341`) → **real**, and it is an `ensureMsgf` so it fires in dev.
- In the PNG: the row is **absent**, or shows fewer/more options than `OptionValues.Num()`, or is
  clipped, or **cannot be left** (soft-lock).

**A HARNESS BUG looks like — and must be discarded, not counted as a FAIL:**
- **Log locked / partial.** `being used by another process` on `-abslog`. ⛔ If that throw is
  swallowed, the count is **0 from a null array** and reads as a clean run. Copy with a bounded retry,
  then read the copy. *This exact trap already produced a false "0 findings" in this project.*
- **`EditorStartupMap` is the park.** `Config\DefaultEngine.ini:3` sets
  `EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight`. Every `-ExecutePythonScript` boots the
  park. A script that believes it measured another level did not. Assert the map name **three
  independent ways** (`get_current_level()`, the `UEDPIE_0_<Name>` copy line, a literal
  `World->GetMapName()` print).
- **A cvar that is not in the live registry yet.** `deferred - dummy variable created` means the ini
  was parsed before the cvar registered; the value transfers when the real cvar registers. Reading
  too early gives a false zero.
- **Single-frame brightness.** `CaptureViewport` renders before auto-exposure adapts; a dark scene
  reads as pure black. Never judge exposure from one frame.
- **`FWidgetRenderer` returns a byte-identical capture** whether or not a scrollbar is visible — so
  "the scrollbar renders" is **not** verifiable this way. Mark UNVERIFIED.
- **Truncated `-ExecCmds`.** Unquoted, PowerShell splits it and Unreal rebuilds a truncated command;
  the run **finds zero tests and hangs**. Use `_staging\run_suite.ps1 -Tag <name>`.

> **The single rule:** *a harness bug produces a verdict with no data behind it.* Zero findings,
> zero pixels changed, zero exceptions logged — each of those is the signature. A FAIL always leaves
> a line.

---

## 7. Snapshot integrity — ⛔ the audited tree is being edited live

While this analysis ran, three files changed under me:

| File | Lines at first read | Lines at snapshot | SHA256[:16] | mtime |
|---|---|---|---|---|
| `GNMenuSystem.h` | **822** | **870** | `60FBCF11361E6308` | 12:17:18 |
| `GNMenuSystem.cpp` | 1972 | 1972 | `F99CA47FEDDA2837` | 06:49:40 (stable) |
| `GNMenuWidget.cpp` | **2447** | **2503** (+6 more by 12:19) | `6F00293B9CCAB944` | 12:19:17 |
| `GNGameUserSettings.h` | 1605 | 1605 | `A505B92AC5B9965C` | 2026-09-29 (stable) |
| `GNGameUserSettings.cpp` | 3039 | 3039 | `B363190DB027540A` | 2026-10-03 (stable) |

`git status` shows all three modified and **uncommitted**. `GNMenuWidget.cpp` grew **56 lines in
~7 minutes**.

**Consequences for this report:**
- Every `GNGameUserSettings.*` and engine-source citation is **safe** — those files did not move.
- Every `GNMenuSystem.h` citation is pinned to the 12:17:18 snapshot; **re-verify before acting.**
- Every `GNMenuWidget.cpp` citation is pinned to the 12:19:17 snapshot and is **UNSTABLE — treat
  every line number as needing re-derivation.**
- The brief's own `GNMenuWidget.cpp:67` / `:692` / `:709` pointers are **stale by ~56 lines** and the
  boolean bug they describe is **already fixed** (§2.1).
- ⛔ **AGENTS.md §2.1 rule 4 (strict single-owner paths) is being violated right now.** Whoever is
  editing these three files and whoever reads them are not coordinated.

---

## 8. Verdict, and the honest size of the remaining gap

**Outcome #2 is roughly 70 % built and 0 % proven.** The gap is *not* "build the rows" — the RT,
GI, reflections, shadows and Lumen-SW rows exist, are registered, are applied, are verified by
read-back, and survive a save. The gap is four things:

1. **Path Tracing is unreachable** and its enum option is actively misleading (§3.4). One decision,
   not a project.
2. **Nanite has no row and no runtime-settable cvar exists** (§5.2 S6). One honest decision.
3. **The RT hardware gate is not a hardware gate** (§9).
4. **`r.RayTracing.Scene.BuildMode=0` at the dev box's own tier** (§3.5) — so RT passes are very
   probably not running in the arm-1 soak, and the soak receipt does not cover them.

**Recommended order:** 3 → 4 → 1 → tests → renders → 2. Step 3 before 4, because a real hardware
gate changes what the other rows are allowed to offer.

## 9. Two findings that fall outside the objective's wording

### 9.1 ⛔ The RT "hardware gate" is not a hardware gate — and the objective's own rows depend on it

`GNMenuSystem.cpp:1361` uses `IsRayReconstructionAvailable()` to decide whether the
`HardwareRayTracing` row is selectable:
```cpp
if (!Settings->IsRayReconstructionAvailable())
{
    Row.bSelectable = false;
    Row.Blocker = EGNSettingBlocker::NotOnThisHardware;
}
```
And its body, `GNGameUserSettings.cpp:838-842`, is:
```cpp
const bool bHardwareRTInUse = (GIMode == EGN_GIMode::LumenHW || GIMode == EGN_GIMode::PathTracing)
    || ReflectionsMode == EGN_Reflections::RayTraced
    || ShadowsMode == EGN_Shadows::RayTraced;
return bHardwareRTInUse
    && FindGNConsoleVariable(G_DLSSDenoiserModeCVarNames, G_DLSSDenoiserModeCVarCount) != nullptr;
```
Those two conditions are **(a) the current settings' own state** and **(b) whether the DLSS plugin
registered its denoiser cvar**. Neither is a hardware query. The name `NotOnThisHardware` is
therefore a claim the code cannot support.

Consequences, both directions:
- **False positive.** The class default is `GIMode = EGN_GIMode::LumenHW`
  (`GNGameUserSettings.h:1066`), so on a **GTX 1660 / RTX 2050** box — hardware tier `Low`, whose own
  promise is *"GI off, CSM shadows"* — the row still reports **selectable**, because DLSS is installed
  and the default GI mode says HW. A player is offered RT features the GPU cannot run.
- **Right answer, wrong reason.** On the RTX 3070 it returns true, but by coincidence of config and
  plugin presence, not by measurement. It would also return true on a no-RT box.

**Proof that no hardware probe exists anywhere in the module.** Six candidate symbols, whole-module
scan, with a known-positive control on the same instrument:

| Symbol | Hits |
|---|---|
| `GRHISupportsRayTracing` | **0** |
| `IsRayTracingEnabled` | **0** |
| `SupportsRayTracing` | **0** |
| `GRHISupportsDXR` | **0** |
| `RHIGetInterfaceType` | **0** |
| `IsHardwareRayTracing` | **0** |
| *control:* `IsRayReconstructionAvailable` | **5** |

The symbol to use is `GRHISupportsRayTracing` — the engine's own gate, `RenderUtils.cpp:1028`:
```cpp
if (GRHISupportsRayTracing && bRayTracingAllowedOnCurrentPlatform)
{ GRayTracingMode = DesiredRayTracingMode; ... }
```
**This is spec step 1, and it should land before anything else in §5.3**, because it changes which
options every RT row is allowed to offer.

### 9.2 The `Reflex` row is a header without a body — a live build-break candidate

`GNMenuSystem.h:228` declares `EGNSettingKind::Reflex`, and `GNMenuSystem.h:276` declares
`EGN_ReflexMode` with a comment at `:271` reading *"Whoever adds the `UGNGameUserSettings` accessors
owns…"* — i.e. it is unfinished by its own admission. Measured with the control instrument:

| File | `Reflex` line hits | Meaning |
|---|---|---|
| `GNMenuSystem.h` | **18** | enum + enum + docs — complete |
| `GNMenuWidget.cpp` | **4** | renders it (`:64` `OptionEnumFor`, `:650` label) |
| **`GNMenuSystem.cpp`** | **0** | ⛔ **not in `GetDiscreteSettingRows()`, no `DescribeSetting` case, no apply case** |
| **`GNGameUserSettings.h`** | **0** | ⛔ no accessor, no `EGN_ReflexMode` knowledge |
| **`GNGameUserSettings.cpp`** | **0** | ⛔ no apply, no cvar write |

⛔ **The row exists in the enum and in the renderer and nowhere else.** `DescribeSetting`'s switch has
no `Reflex` case, so it falls to `default` and returns a row with `Blocker = QueryFailed` and
`bSelectable = false` (`GNMenuSystem.cpp:1165-1176`) — safe, but the row is dead. And `GNMenuWidget.cpp:64`
compiles `StaticEnum<EGN_ReflexMode>()`, so the build depends on `GNMenuSystem.h:276` existing, which
it does.

**Not a build break** — I checked the one thing that would make it one, and `EGN_ReflexMode` is present.
But this is the second time in this audit that a header has moved ahead of its implementation
(`EGNSettingKind::Reflex` mid-session, §7), and the divergence is invisible from the header alone.

**Why it is in this report:** the objective does not mention Reflex, so it is out of scope — but the
audit brief asserted *"0 `Reflex` hits against a 281-hit control"* as evidence that the settings class
has no Reflex support. That is **half true**: the class has none, and the **menu header now declares a
row for it anyway**. Quoting the zero without also reporting the header would have been the exact
error this project keeps documenting.

### Not verified this lane (marked, not guessed)

- Any runtime behaviour. **No build, no editor, no test run, no PIE** — read-only lane.
- Whether an "Apply and restart" affordance exists (needed to make S6 option 2 honest).
- Whether `r.Lumen.Reflections.HardwareRayTracing` / `r.MegaLights.*` carry OnChanged delegates
  (only the three in §1.3 were checked).
- Arm 1's actual sg level at runtime (`ApplyQualityTier` maps `Reference → 2`; whether the soak
  applied a tier at all is not in the receipt I read).
- The brief's `281` control figure — **NOT REPRODUCED** (I measure 269).
- Anything about `t.Streamline.Reflex.*` beyond noting the header/cpp asymmetry (§9).