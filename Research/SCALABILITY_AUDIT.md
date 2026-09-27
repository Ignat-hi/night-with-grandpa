# SCALABILITY_AUDIT.md — the silent no-op audit of the sg.\* ladder

**Lane:** SCALABILITY AUDITOR · **Date:** 2026-09-26 · **Engine:** UE 5.8.3 (`++UE5+Release-5.8`, CL 58210709)
**Scope:** `Config/DefaultScalability.ini`, `Config/DefaultDeviceProfiles.ini`, and the engine's scalability
interlock. **Not touched:** `Source/`, `Content/`, `Audio/`, `DefaultEngine.ini`, `.uproject`.

---

## 0. TL;DR — the headline is good news, and there is a second headline

1. **The interlock is REAL.** `ConfigUtilities.cpp:337-346` does drop any `sg.*` key whose target cvar
   lacks `ECVF_Scalability`. Confirmed by reading the source, quoted verbatim in §1.
2. **The interlock is NOT silent.** It emits `ensureMsgf` + a `LogConfig` line at **`Log`** verbosity.
   The researcher's characterisation ("not an error, not a warning, and not a log line") is
   **REFUTED in that detail**. It *is* a log line — just an easy-to-miss one, and `ensureMsgf` is
   compiled out of Shipping/Test, where it becomes genuinely silent. **§1.3**
3. **`DefaultScalability.ini` has ZERO dropped keys.** 638 of 638 cvar keys are registered *and*
   carry `ECVF_Scalability`. **The tier dropdown does not lie.** §2
4. **The real ratio: 1580 of 11067 UE 5.8 cvars (14.28 %) carry `ECVF_Scalability`.** The other
   85.7 % *cannot* be set from a scalability ini at all. The tier system is narrow **by design** —
   but that number is the reason any future sg.\* key must be flag-checked before it is written. §1.5
5. **SECOND HEADLINE — the defect class is not dead, it has moved.** `DefaultScalability.ini` and
   `DefaultDeviceProfiles.ini` contained **six documented claims that were factually false**, and
   **one inverted cvar-precedence rule** that was actively causing a wrong safety call. Those are
   fixed. §3, §5
6. **DLSS is installed and live, and DLSS cannot be tiered through `sg.*` at all** — not one DLSS
   cvar carries `ECVF_Scalability`. This is the interlock biting for real, in the project's own
   preferred direction. §6
7. **The GTX 1080 CAN run this build.** The project already cooks SM5+SM6. The "SM6-only / dead
   target" claim was false. §7

---

## 1. The interlock

### 1.1 VERIFIED — quoted source

`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\Core\Private\Misc\ConfigUtilities.cpp:337-346`

```cpp
if(SetBy == ECVF_SetByScalability)
{
    if(!CVar->TestFlags(EConsoleVariableFlags::ECVF_Scalability) && !CVar->TestFlags(EConsoleVariableFlags::ECVF_ScalabilityGroup))
    {
        FString Msg =  FString::Printf(TEXT("Scalability.ini can only set ECVF_Scalability console variables ('%s'='%s' is ignored)"), Key, Value);
        ensureMsgf(false, TEXT("%s"), *Msg);
        UE_LOGF(LogConfig, Log, "%ls", *Msg);
        return;
    }
}
```

**The claim is correct.** `return` at line 344 means the value is discarded. The guard fires only
when `SetBy == ECVF_SetByScalability`, i.e. only for scalability-ini application.

Supporting definitions, `IConsoleManager.h:103-106` and `:150-187`:

| Flag | Value |
|---|---|
| `ECVF_Scalability` | `0x40` |
| `ECVF_ScalabilityGroup` | `0x80` |
| `ECVF_SetByMask` | `0xff000000` |

### 1.2 What happens to the other two cases (asked explicitly)

| Case | Behaviour | Source |
|---|---|---|
| **Registered, no flag** | **DROPPED.** `return` before `Set()`. | `ConfigUtilities.cpp:337-346` |
| **Never registered** | **NOT dropped.** A dummy is created carrying the value *and* the `SetBy` priority: `RegisterConsoleVariable(Key, Value, TEXT("IAmNoRealVariable"), (uint32)ECVF_Unregistered \| (uint32)ECVF_CreatedFromIni \| SetBy)`. It transfers when the real cvar registers. | `ConfigUtilities.cpp:412-426` |
| Registered *after* the ini was applied | The `else` branch runs, so **the flag test is never evaluated**. The interlock is therefore **order-dependent**: a cvar not yet registered at apply-time bypasses the check entirely. | same |

That third row is a real (if narrow) engine behaviour worth knowing: **the interlock only protects
cvars that are already registered when the scalability group is applied.**

### 1.3 PARTIAL REFUTATION — "silent" is wrong in detail

The brief states the drop is "not an error, not a warning, and not a log line." Two of those three
are wrong:

* It **is** a log line — `UE_LOGF(LogConfig, Log, ...)` at line 343. `Log` verbosity, not
  `Warning`, which is why weeks of boot-log reading missed it.
* It **is** an ensure — `ensureMsgf(false, ...)` at line 342, so in an editor/dev build it raises
  `Ensure condition failed`.

What *is* true: `ensureMsgf` is compiled out when `DO_CHECK=0` (Shipping/Test), so in a **shipped
build the drop is completely silent.** The defect class is real, and it is worst exactly where it
matters most.

**Grep that finds it:**
```powershell
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern "can only set ECVF_Scalability"
```

### 1.4 The researcher's other two refutations, re-confirmed

* `Set CVar` is gated on `bChanged` — `ConfigUtilities.cpp:368-388`. Absence of the line proves
  nothing. **CONFIRMED.**
* `CVar [[x]] deferred - dummy variable created` means the value is *parked*, not lost —
  `ConfigUtilities.cpp:421-422`. **CONFIRMED, and demonstrated live in this project** — see the
  `pcg.Quality` note in §2.3.

### 1.5 The ratio — the actual headline number

Single pass over `Engine/Source` + `Engine/Plugins` (117 367 files, 3 637 containing a
registration token), extracting every `TAutoConsoleVariable` / `FAutoConsoleVariableRef` /
`RegisterConsoleVariable` statement by balanced-paren walk and reading its flags argument:

| Metric | Count |
|---|---|
| Unique registered console-variable names | **11 067** |
| …carrying `ECVF_Scalability` | **1 580** |
| …not carrying it | **9 487** |
| **Ratio tierable from a scalability ini** | **14.28 %** |

So **85.7 % of the UE 5.8 cvar surface is invisible to the tier system by design.** This is not a
bug in the project's ini; it is the shape of the engine. But it means the correct rule for this
project is: *a cvar is not a scalability key until its flags argument has been read.*

---

## 2. The definitive per-key table

Machine-readable full table (650 rows, every occurrence):
`C:\Users\Ignat\AppData\Local\Temp\opencode\per_key_table.csv`
Columns: `Section | Key | Value | Verdict | Site | Flag | Consequence`

### 2.1 Verdict totals

| Verdict | Count | Meaning |
|---|---|---|
| **APPLIES** | **634** | Registered **and** carries `ECVF_Scalability`. The value is set. |
| **CONFIG-NOT-CVAR** | **12** | `PerfIndex*` keys in `[ScalabilitySettings]`. Not cvars — never reach the interlock. |
| **SILENTLY DROPPED** | **0** | — |
| **UNREGISTERED** | **4** | All four are `grass.DensityScale`, and all four are **false positives of my own scanner** — see §2.2. Effectively **0**. |

**Net: 638 of 638 cvar keys apply. The ladder is sound.**

### 2.2 Every SILENTLY DROPPED and UNREGISTERED key, by name

**SILENTLY DROPPED: none.**

**UNREGISTERED: `grass.DensityScale` ×4** (one per tier, `@0`–`@3`) — **and this is NOT a defect.**

* The only registration is `grass.densityScale`, lowercase `d` —
  `Engine/Source/Runtime/Landscape/Private/LandscapeGrass.cpp:131-135`:
  ```cpp
  static FAutoConsoleVariableRef CVarGrassDensityScale(
      TEXT("grass.densityScale"),
      GGrassDensityScale,
      TEXT("Multiplier on all grass densities."),
      ECVF_Scalability);
  ```
* `BaseScalability.ini:966,974,982,990,998` and this project both write the capital-D spelling.
* I hypothesised a case-mismatch no-op here. **The boot log refuted me:**
  `Saved/Logs/NightWithGrandpa.log:1127` → `LogConfig: Set CVar [[grass.DensityScale:1.0]]`
* `Set CVar` is only reachable inside `if(CVar)`, so `FindConsoleVariable` **did** resolve the
  capital-D spelling against the lowercase registration. **UE resolves console-object names
  case-insensitively** (registry is `TMap<FString, IConsoleObject*>`, `ConsoleManager.cpp:2581`,
  hashed with the case-folding `FCrc::StrCrc32`).
* **Also inherited from Epic:** the same capital-D spelling ships in `BaseScalability.ini` and in
  `AndroidScalability.ini` / `IOSScalability.ini`. It is not this project's bug, and it is not a bug.

### 2.3 The 12 CONFIG-NOT-CVAR keys

`PerfIndexThresholds_{ViewDistance,AntiAliasing,Shadow,GlobalIllumination,Reflection,PostProcess,
Texture,Effects,Foliage,Shading,Resolution}Quality` and `PerfIndexValues_ResolutionQuality`.

Not cvars. Read as config arrays by `Engine/Source/Runtime/Engine/Private/Scalability.cpp:217`:
```cpp
const FString ArrayKey = FString("PerfIndexThresholds_") + GroupName;
TArray<FString> PerfIndexThresholds;
GConfig->GetSingleLineArray(TEXT("ScalabilitySettings"), *ArrayKey, PerfIndexThresholds, GScalabilityIni);
```
They never enter `OnSetCVarFromIniEntry`, so the interlock cannot touch them. **Verdict: N/A, and
they do work.**

### 2.4 Positive and negative controls (run before any negative was believed)

The brief's standing rule — a negative is worthless without controls — was enforced twice, and it
caught a real error of mine. See §9.1.

| Control | Expected | Result |
|---|---|---|
| `r.Shadow.Virtual.Enable` | registered + flagged | PASS — `VirtualShadowMapArray.cpp:161` |
| `r.TSR.ShadingRejection.Flickering` | registered + flagged | PASS — `TemporalSuperResolution.cpp:174` (first scan **FAILED** this; §9.1) |
| `fx.Niagara.QualityLevel` | registered + flagged | PASS — `NiagaraPlatformSet.cpp:52` |
| `foliage.DensityScale` | registered + flagged | PASS — `HierarchicalInstancedStaticMesh.cpp:136` |
| `r.RayTracing.Enable` | registered, **no** flag | PASS |
| `r.RayTracing` | registered, **no** flag | PASS |
| `r.AntiAliasingMethod` | registered, **no** flag | PASS |
| `r.Nanite.ProjectEnabled` | registered, **no** flag | PASS |

### 2.5 Empirical corroboration from the boot log

`Saved/Logs/NightWithGrandpa.log` records a real `sg.*` application — level **@3**, lines 940-1134:

* 11 `Applying CVar settings from Section [...Quality@3] File [Scalability]` blocks
* **183** `Set CVar` lines, 183 unique
* **0** `can only set ECVF_Scalability` — i.e. **zero drops at runtime, matching the static audit**
* 1 `deferred - dummy variable created`: `pcg.Quality:3`

**On `pcg.Quality` — the researcher's refutation, demonstrated.** The log shows a dummy, which
would read as "dead". It is not: `pcg.Quality` is registered at
`Engine/Plugins/PCG/Source/PCG/Private/PCGSubsystem.cpp:61` with `ECVF_Scalability`. The dummy
simply means the PCG module had not registered it *yet* at apply time. This project has now produced
a live counter-example to the "dummy ⇒ dead" rule that a prior lane used to condemn cvars.

*Caveat, stated honestly:* the log file header reads `Log file open, 09/26/26 01:38:56` while the
scalability block is timestamped `2026.09.25-20.38.57`, and `DefaultScalability.ini` was last written
`25.09 21:41:44`. The log is a rotated/merged file, so the applied set reflects a *slightly earlier*
revision of the ini. It is used here as corroboration of **interlock behaviour** (which is
engine-side and revision-independent), not as the primary per-key evidence. The primary evidence is
the source-level flag scan in §1.5/§2.

*Caveat 2:* `LandscapeQuality@3` is also applied at line 1134 and is genuinely empty —
`BaseScalability.ini` ships no `[LandscapeQuality@N]` group (confirmed by enumerating all 66
section headers). The existing project comment saying so is **correct**.

---

## 3. Do the four tiers still differ after the drops?

**Yes — and since there are no drops, they differ exactly as authored.**

| Tier | Key rows | APPLIES | DROPPED | UNREG | CONFIG |
|---|---|---|---|---|---|
| `@0` Low | 115 | **114** | 0 | 0* | 0 |
| `@1` Medium | 161 | **160** | 0 | 0* | 0 |
| `@2` Reference | 179 | **178** | 0 | 0* | 0 |
| `@3` High+Ultra | 183 | **182** | 0 | 0* | 0 |

\* the 1 `grass.DensityScale` per tier is the §2.2 false positive and does apply.

### 3.1 Pairwise value divergence — no two tiers are the same

| Comparison | Keys with **different** values | Keys **identical** |
|---|---|---|
| `@0` vs `@1` | 57 | 58 |
| `@1` vs `@2` | 85 | 76 |
| `@2` vs `@3` | 91 | 88 |
| `@0` vs `@2` | 88 | 27 |
| `@0` vs `@3` | 101 | 14 |
| `@1` vs `@3` | 124 | 37 |

**No two tiers are effectively identical.** The closest pair is `@0`/`@1` (57 differing keys), and
the widest is `@1`/`@3` (124). The tier dropdown is honest for every one of the five target GPUs.

### 3.2 The one genuine design weakness (not a defect)

`@3` is shared by **High and Ultra** — 183 identical keys. Per `DefaultScalability.ini:21` the only
Ultra differentiator is the shipped `[ResolutionQuality]` preset (`ResolutionQuality=100.0`) versus
the 87 that `PerfIndexValues_ResolutionQuality` gives level 3. So Ultra buys **resolution, not
feature level**, on top of High. That is a deliberate, documented choice (the 2700X Plus is the
weaker CPU), not a bug — but it does mean the "Ultra" label describes resolution scaling only.
Flagged for the owner; no change made.

---

## 4. Do the tiers still differ — and the device-profile pinning question

`DefaultDeviceProfiles.ini` pins four feature cvars. **Confirmed present** (my first parse missed
them — `+CVars=` keys carry a `+` prefix my regex rejected; corrected):

```
+CVars=r.RayTracing=1
+CVars=r.RayTracing.Shadows=1
+CVars=r.Nanite.ProjectEnabled=1
+CVars=r.Shadow.Virtual.Enable=1
+CVars=r.AntiAliasingMethod=4
+CVars=r.MSAACount=2
```

**Yes, the settings menu may not be able to turn Ray Tracing or Nanite off — and the ini's own
comment said the opposite. That comment was wrong.**

### 4.1 The precedence rule, from source

`ConsoleManager.cpp:275-280`:
```cpp
bool CanChange(EConsoleVariableFlags SetBy) const
{
    uint32 OldPri = (uint32)Flags & ECVF_SetByMask;
    uint32 NewPri = (uint32)SetBy & ECVF_SetByMask;
    bool bRet = NewPri >= OldPri;
```
`IConsoleManager.h:152` states the enum is "sorted in override order (weak to strong)". Therefore:

```
ECVF_SetByScalability        0x02000000   weakest useful
ECVF_SetByGameSetting        0x03000000
ECVF_SetByProjectSetting     0x04000000
ECVF_SetBySystemSettingsIni  0x05000000
ECVF_SetByDeviceProfile      0x07000000   <-- BEATS SystemSettingsIni
ECVF_SetByCommandline        0x0D000000
ECVF_SetByCode               0x0E000000
ECVF_SetByConsole            0x10000000   strongest
```

**DeviceProfile (0x07) > SystemSettingsIni (0x05).** The researcher's precedence finding is
**CONFIRMED**. The `AGENT1 2026-09-26` note in `DefaultDeviceProfiles.ini` claimed the reverse and
is **REFUTED** — see §5.

`ConsoleManager.cpp:298-302` even special-cases the collision this project is exposed to:
```cpp
else if (NewPri == ECVF_SetByScalability && OldPri == ECVF_SetByDeviceProfile)
{
    // Set by a device profile and attempted to update in scalability,
    // not a warning but very helpful to know when this happens
    UE_LOGF(LogConsoleManager, Log, "%ls", *Message);
}
```

### 4.2 Does the pinning collide with the ladder today? No.

None of `r.RayTracing`, `r.RayTracing.Shadows`, `r.Nanite.ProjectEnabled`, `r.Shadow.Virtual.Enable`,
`r.AntiAliasingMethod`, `r.MSAACount` appears in `BaseScalability.ini` at all (checked all six
against all 201 shipped scalability keys). The ladder touches *neighbouring* cvars
(`r.Shadow.Virtual.MaxPhysicalPages`, `r.RayTracing.Scene.BuildMode`, …) which are distinct names, so
no `CanChange` rejection occurs. **The pins are currently inert with respect to the tiers.**

### 4.3 But they are NOT harmless — and the mechanism is *not* what I first wrote

**⚠ SELF-CORRECTION.** My first pass at this subsection concluded that all four pins are hard
`CanChange` pins. That is right for two of them and **wrong in mechanism for the other two.** I
checked the exact flags arguments and the boot log, and the picture splits in two.

**Class A — genuinely `ECVF_Scalability`, so the ladder *could* drive them and the pin blocks it:**

| cvar | Registration | Flags |
|---|---|---|
| `r.RayTracing.Shadows` | `Renderer/Private/LightRendering.cpp:84` | `ECVF_RenderThreadSafe \| ECVF_Scalability` |
| `r.Shadow.Virtual.Enable` | `Renderer/Private/VirtualShadowMaps/VirtualShadowMapArray.cpp:161` | `ECVF_Scalability` |

These are the real collision. A device-profile write at 0x07 beats a scalability write at 0x02, so
**if these are ever moved into an `sg.*` group, the device profile will silently win** — the exact
defect class of this audit, one precedence level up. They are correctly placed in the device profile
today, but the reason must be recorded, not assumed.

**Class B — `ECVF_ReadOnly`, so the device profile is the *only* mechanism that can set them:**

| cvar | Registration | Flags |
|---|---|---|
| `r.RayTracing` | `Renderer/Private/DeferredShadingRenderer.cpp:278` | `ECVF_RenderThreadSafe \| ECVF_ReadOnly` |
| `r.Nanite.ProjectEnabled` | `RenderCore/Private/RenderUtils.cpp:33` | `ECVF_ReadOnly \| ECVF_RenderThreadSafe` |

`OnSetCVarFromIniEntry` tests only `ECVF_Cheat` (`:335`, `:348`) — **it never tests `ECVF_ReadOnly`** —
so the ini path *can* set them, and did: `NightWithGrandpa.log:648` `Set CVar [[r.RayTracing:1]]`,
`:734` `Set CVar [[r.Nanite.ProjectEnabled:1]]`.

The console path **cannot**, and says so. Same log, 37 s later at 20:39:35, when C++ fired a console
command:
```
2661: Error: r.PathTracing is read only!
2673: Error: r.RayTracing is read only!
2675: Error: r.RayTracing.EnableOnDemand is read only!
2677: Error: r.Nanite.ProjectEnabled is read only!
```

**So the correct statement is stronger and more specific than "the menu cannot lift the pin":**

* Ray Tracing and Nanite are **`ECVF_ReadOnly` by engine design**. A settings-menu toggle can never
  change them, at *any* ini priority, because the console/exec path is refused outright. This is not
  a priority problem to be solved by editing the device profile — **the feature is simply not
  runtime-switchable**, and the only supported control is the ini line.
* Consequently `+CVars=r.RayTracing=1` / `+CVars=r.Nanite.ProjectEnabled=1` are **not removable in
  favour of a menu toggle** without a C++ change that removes `ECVF_ReadOnly` (engine-side).
* The remaining real decision is therefore narrower: **the menu must not advertise RT/Nanite
  toggles at all**, or it must present them as restart-required, compile-time-constant choices.
* The Pascal risk stands regardless (§7): on a GTX 1080 the ini asks for RT and Nanite that the
  hardware cannot provide, and the `sg.*` ladder cannot talk them back.

**Also corrected:** `r.AntiAliasingMethod` (`Engine/Private/SceneUtils.cpp:91`) and `r.MSAACount`
(`:101`) are ordinary non-scalability cvars with no ReadOnly flag; both were set from this device
profile (`log:647`, `log:761`) and both are legitimately menu-drivable via
`ECVF_SetByGameSetting`. They are not part of the pinning problem.

*Cross-check:* a concurrent lane editing `Source/GrandpaNight/GNGameUserSettings.cpp` during this
audit reached the same conclusion independently — its header comments record
`Error: r.RayTracing is read only!` and move `r.RayTracing.Shadows` / `r.Shadow.Virtual.Enable` /
`r.AntiAliasingMethod` to "C++ owned", and it uses `ECVF_SetByGameSetting` (x6), which is the correct
priority for DLSS per §6.2. **No contradiction. But note the C++ move only works for the Class A
pair — Class B is `ECVF_ReadOnly` and will refuse `Set` from C++ too.**

---

## 5. Changes made to the ini files

Backups (taken before any edit):

```
Config/DefaultScalability.ini.bak-20260926-032934        40 001 B
Config/DefaultDeviceProfiles.ini.bak-20260926-032934     16 567 B
```

**Both edits are comment-only.** Verified mechanically:

| File | key lines before | after | active keys |
|---|---|---|---|
| `DefaultScalability.ini` | 650 | 650 | identical |
| `DefaultDeviceProfiles.ini` | 14 | 14 | **identical** (`Compare-Object` on active key lines returns nothing) |

No cvar, no value, and no `+CVars` line was added, removed or altered. That is the correct outcome:
**there was nothing broken to fix.** The damage was entirely in the documentation, and in this
project a false doc is itself a tracked defect (`AGENTS.md` §5: "Правда в доках важнее удобства").

### 5.1 `DefaultScalability.ini` — 10 lines replaced by 62

| Was | Now |
|---|---|
| "There is NO DLSS plugin and NO Streamline plugin in this engine install (`Engine/Plugins/Runtime/Nvidia/` contains ONLY Reflex)" | Corrected. DLSS+Streamline are project plugins in `E:\GNight\Plugins\` (9 plugins, 46 DLLs, boot log 410-571). Notes the *still true* part: `EAntiAliasingMethod` has no DLSS member, and `r.NGX.DLSSAA.Mode` is genuinely invented. |
| — | **New:** the structural fact that no DLSS cvar carries `ECVF_Scalability`, so DLSS must never be written into an `sg.*` group. With the five registration sites. |
| — | **New:** a real-DLSS-cvar-name reference table for the settings menu / C++ layer. |
| "No DLSS anywhere: no plugin, no cvar, no `EAntiAliasingMethod` member" (AA block) | Replaced with an explicit statement that DLSS is *deliberately* absent and **why**, plus the corrected `SceneUtils.h` line number (`:51`, was `:44`). |

### 5.2 `DefaultDeviceProfiles.ini` — 60 lines replaced by 204

| Was | Now |
|---|---|
| **"a device-profile cvar … is WEAKER than `ECVF_SetBySystemSettingsIni`, so `[SystemSettings]` outranks it"** → pins filed as "currently harmless" | **REFUTED and reversed.** Full enum table + `CanChange` quote + `NewPri >= OldPri`. States plainly that the pins are hard and the menu cannot lift them. |
| "All four of LO's target GPUs that can run this game have RT cores" | "It is FIVE target GPUs… The GTX 1080 has NO RT cores", plus the SM5 finding (§7). |
| `[Windows_D3D12]` scope: "D3D12 FL12_0 / **Shader Model 6** support. … The GTX 1080 is NOT, and cannot be made to be" | Corrected: the build cooks SM5 **and** SM6; the 1080 can start it. Adds the open risk that the profile's unconditional `r.RayTracing=1` cannot be overridden by the ladder. |
| DLSS absence list: `r.NGX.DLSS.Enable` "no DLSS plugin in the install, no such cvar" etc. | Rows re-tagged `[NOW WRONG]` where the cvar exists (`r.NGX.DLSS.Enable` is **live**, log line 652). `r.NGX.DLSSAA.Mode` confirmed genuinely absent everywhere *including* `E:\GNight\Plugins`. Real names given. Rows genuinely absent are re-confirmed across all three trees. |
| Medium tier: "DLSS SR / RR / FG: NOT AVAILABLE. Would require the DLSS plugin, which is not in this engine install." | SR/RR available; FG marked **UNVERIFIABLE** with an explicit "do not gate the menu on a blog rule". |
| Reference tier: "Frame generation: NOT AVAILABLE. FG requires Ada/Blackwell. The 3070 is Ampere." | "NOT VERIFIED, not 'known unavailable'", with the §6.3 evidence. |
| Low tier: "Does not run this build. SM6-only cook + Maxwell. No config value in any file can change that." | **"CAN run this build"** + the itemised SM5 cost table. |
| AA section: "no DLSS plugin in this install" | "still no DLSS member in that enum… DLSS is a separate upscaler via `r.TemporalAA.Upscaler` + `r.NGX.DLSS.Enable`". `r.AntiAliasingMethod=4` stays TSR. |
| — | **New `--- DLSS / STREAMLINE ---` section**: why there are no `+CVars` DLSS lines and why there never will be in the scalability ini; where DLSS must live instead; the per-GPU availability table with verification status; and the Pascal exclusion rationale. |

**Deliberately NOT changed:** no `+CVars` line added or removed, despite §4.3. Removing the RT/Nanite
pins is a design decision with visible consequences, and the brief's own rule is that a missing fix
is better than a silent behaviour change. It is reported as a decision for the owner instead.

---

## 6. The five hardware targets + DLSS

### 6.1 Tier mapping — confirmed

| Owner target | Hardware | Tier | `@` level | Rows applying | Status |
|---|---|---|---|---|---|
| **Ultra** | 2700X Plus + RTX 5080, 16 GB | High+Ultra **+ ResolutionQuality=100** | `@3` | 182 | OK — but see §3.2 |
| **High** | R7 5700X3D + RTX 5070 | High | `@3` | 182 | OK |
| **Medium** | i5-12400F + RTX 4060, 8 GB | Medium | `@1` | 160 | OK |
| **Low** | i5-12100F + GTX 1080, 8 GB | Low | `@0` | 114 | OK as a floor; **runs the build** (§7) |
| **Reference** | i7-12700 + RTX 3070, 8 GB Ampere | Reference | `@2` | 178 | **DEFAULT — confirmed** |

Reference-as-default is confirmed: the boot log's live application was `sg.*@3` from auto-detection
at editor startup, while `DefaultDeviceProfiles.ini:262` and the `@2` block comments both designate
`@2` as the tier "every screenshot and every image-gate verdict is judged at". `@2` is the
authored reference tier. **Note the discrepancy honestly:** the last recorded boot applied `@3`, not
`@2`. If the intent is that the dev box runs `@2`, that is not currently enforced by config — the
editor's auto-detect chose 3. Worth an explicit `sg.*` pin in `GNGameUserSettings`.

### 6.2 DLSS is installed — evidence

```
E:\GNight\Plugins\  →  DLSS, DLSSMoviePipelineSupport, NIS, Streamline,
                       StreamlineCore, StreamlineDeepDVC, StreamlineDLSSG,
                       StreamlineNGXCommon, StreamlineReflex      (9 plugins, 46 DLLs)
```

Boot log `NightWithGrandpa.log`:
```
410: LogPluginManager: Mounting Project plugin DLSS
543: LogDLSSBlueprint: Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1
570: LogStreamlineShaders: Loaded Streamline plugin version 8.8.0-SL2.14.1
652: LogConfig: Set CVar [[r.NGX.DLSS.Enable:1]]        <-- LIVE (previously "deferred - dummy")
```

**This directly corrects the standing ledger.** `r.NGX.DLSS.Enable` is no longer an inert cvar.
The earlier "deferred - dummy variable created" verdict for it is now **REFUTED by the same log
line, in the same file** — a third live counter-example to the dummy⇒dead rule.

`EAntiAliasingMethod` (`SceneUtils.h:46-53`) still has **no** DLSS member — that part of the old
note was right: `AAM_None 0, AAM_FXAA 1, AAM_TemporalAA 2, AAM_MSAA 3, AAM_TSR 4, AAM_SMAA 5`.

### 6.3 DLSS per-GPU — with verification status

| GPU | DLSS SR | DLSS RR | Frame Gen | Multi Frame Gen | Verification |
|---|---|---|---|---|---|
| RTX 5080 (Ultra) | yes | yes | **UNVERIFIABLE** | **INFERRED yes** | SR/RR: RT cores present. MFG: inferred only — see §6.4 |
| RTX 5070 (High) | yes | yes | **UNVERIFIABLE** | no (inferred) | as above |
| RTX 4060 (Medium) | yes | yes | **UNVERIFIABLE** | no (inferred) | as above |
| RTX 3070 (Reference, Ampere) | yes | yes | **UNVERIFIABLE** | no (inferred) | as above |
| GTX 1080 (Low, Pascal) | **no** | **no** | no | no | **VERIFIED**: SR/RR are gated on RT cores (`UDLSSLibrary::IsRayTracingAvailable`); Pascal has none |

`r.NGX.DLSSAA.Mode` — the known-wrong name — **confirmed genuinely non-existent** across
`Engine/Source`, `Engine/Plugins` **and** `E:\GNight\Plugins`. The real names are
`r.NGX.DLSS.Preset` (`DLSSUpscaler.cpp:66-85`) and `r.NGX.DLSSRR.Preset` (`DLSSUpscaler.cpp:87`).

### 6.4 THE FG FLOOR — NVIDIA does not state it

I read NVIDIA's own DLSS-G guide, shipped **with the plugin**:
`E:\GNight\Plugins\StreamlineCore\Docs\ProgrammingGuideDLSS_G.md`

**§1.0 REQUIREMENTS, lines 41-46, verbatim:**
```
### 1.0 REQUIREMENTS

**NOTE:** DLSS-G requires the following Windows versions and settings. If any
requirement is not met, DLSS-G will be unavailable and Streamline will log an error:

* Minimum Windows OS version of Win10 20H1 (version 2004, build 19041 or higher)
* Display Hardware-accelerated GPU Scheduling (HWS) must be enabled via Settings :
  System : Display : Graphics : Change default graphics settings.
```

**That is the complete requirements list. There is no GPU, no architecture, and no CUDA-compute
floor in it.** Support is delegated to a runtime capability query — `ProgrammingGuideDLSS_G.md:133`
and `:174-190`:
* `slIsFeatureSupported(sl::kFeatureDLSS_G, adapterInfo)`
* `slGetFeatureRequirements(sl::kFeatureDLSS_G, requirements)`

The nearest thing to a floor is a code comment at `:156` —
`case sl::Result::eErrorNoSupportedAdapterFound: // cannot use this adapter (older or non-NVDA)` —
which describes a *result code*, not a stated requirement.

**The circumstantial evidence, stated as exactly that.** The execution-cost table,
`ProgrammingGuideDLSS_G.md:58-68`, profiles **only** RTX 4090 (Ada), RTX 5080 and RTX 5090
(Blackwell). And the `4x Cost (ms)` column is populated **only for the 50-series**; the 4090 rows
have `-`. That is *consistent with* MFG being RTX 50 only, and it is NVIDIA's own data — but a
performance profile is not a requirement statement, and I will not promote it to one.

Likewise for multi-frame generation, `:533` and `:545-547`:
> "Multi frame support is dependent on the hardware and system configuration…"
> "Dynamic multi frame support is dependent on the hardware and system… checking if
> `bIsDynamicMFGSupported` is `eTrue`."

Again: runtime query, no floor.

**VERDICT: `Frame Generation requires Ada/Blackwell` is `UNVERIFIABLE` from NVIDIA primary
sources.** The 7.89 MB PDF in `_staging` was not readable by this model (no PDF input) and my
literal-string extractor returned only ICC/image data because the text is CID-encoded; the
Markdown guide shipped in the plugin is the same NVIDIA content in a form I could read, and it
agrees with the PDF's section structure. **Do not restate the blog consensus as an NVIDIA
requirement. Gate the menu on `slIsFeatureSupported` / `IsStreamlineDLSSGSupported()` at runtime
instead** — the plugin already exposes exactly that
(`StreamlineCore.cpp:48,115,190,215`).

---

## 7. The SM5 cook question for the GTX 1080 — the "dead target" was wrong

**The brief's premise is refuted on both halves.**

### 7.1 The project already cooks SM5

The engine's own default plus the project's three lines:

| Source | Line | Content |
|---|---|---|
| `Engine/Config/BaseEngine.ini` | 3411 | `+D3D12TargetedShaderFormats=PCD3D_SM5` ← **shipped default** |
| `Config/DefaultEngine.ini` | 15 | `-D3D12TargetedShaderFormats=PCD3D_SM5` ← removes it |
| `Config/DefaultEngine.ini` | 16 | `+D3D12TargetedShaderFormats=PCD3D_SM5` ← **puts it straight back** |
| `Config/DefaultEngine.ini` | 17 | `+D3D12TargetedShaderFormats=PCD3D_SM6` |

`Config/DefaultEngine.ini:15-17` (read-only; **not modified** — another lane owns this file):
```
-D3D12TargetedShaderFormats=PCD3D_SM5
+D3D12TargetedShaderFormats=PCD3D_SM5
+D3D12TargetedShaderFormats=PCD3D_SM6
```
Array semantics: `-K=V` removes the matching `K=V` entry, `+K=V` adds one. Line 15 removes SM5 and
**line 16 re-adds it**, so line 15 is a **self-cancelling no-op leftover**. Net result: the cook
targets **`{PCD3D_SM5, PCD3D_SM6}`** — SM5 *and* SM6.

This is very much the shape of defect this project keeps finding, and it has now produced **two false
claims from two different lanes** (`AGENTS.md` §2.5, and `FOR_RESEARCHER.md` F3 line 95 / WAVE row 4).
Both read line 15 in isolation and missed line 16. (`-D3D11TargetedShaderFormats=PCD3D_SM5` on line 18
leaves D3D11 with no formats, but `DefaultGraphicsRHI=DefaultGraphicsRHI_DX12` on line 14 makes D3D11
irrelevant.)

*Caveat:* the config chain is verified by reading; "SM5 shaders are physically present in a cooked
build" is **not** verified by artefact, because no UBT run was permitted. One cook plus a look at
the `PCD3D_SM5` shader map would close it.

### 7.2 UE 5.8 still ships a live SM5 platform — CONFIRMED

`Engine/Config/Windows/DataDrivenPlatformInfo.ini:36-49`:
```
[ShaderPlatform PCD3D_SM5]
MaxFeatureLevel=SM5
ShaderFormat=PCD3D_SM5
bSupportsRayTracing=false        <-- stripped
bSupportsNanite=false            <-- stripped
bSupportsGPUScene=true
bSupportsLumenGI=true            <-- kept
bSupportsDistanceFields=true     <-- kept
bSupportsComputeFramework=true
bSupportsSSDIndirect=true
bSupportsAnisotropicMaterials=true
```
The researcher's claim is **VERIFIED**: SM5 is a live platform, stripped only of Nanite and RT.

### 7.3 What an SM5 cook costs on a GTX 1080

| Feature | GTX 1080 outcome | Why |
|---|---|---|
| D3D12 + feature level | **OK** | SM5 is a supported target |
| Lumen **software** GI | **OK** | `bSupportsLumenGI=true` |
| Distance-field AO / DF shadows | **OK** | `bSupportsDistanceFields=true` |
| Ray tracing / HW RT | **NO** | `bSupportsRayTracing=false`; Pascal has no RT cores |
| Nanite | **NO** | `bSupportsNanite=false`; needs SM6 |
| Virtual Shadow Maps | **NO** | SM6 path; CSM carries shadows instead |
| DLSS SR/RR/FG | **NO** | needs RT cores |
| TSR upscale | **OK** | no RT dependency — which is why `@0` keeps TSR |

**So the GTX 1080 is a valid, degraded target — not a dead one.** `DefaultScalability.ini`'s `@0`
block is the right floor for it, with one caveat now documented in the device profile: the
`r.Shadow.Virtual.MaxPhysicalPages=256` line is inert without VSM, and the unconditional
`+CVars=r.RayTracing=1` / `r.Nanite.ProjectEnabled=1` pins cannot be overridden by the ladder (§4.3).

### 7.4 Cost of adding SM5, and the decision

Nothing to add — SM5 is already in the cook. The open items are **decisions for the owner**, and I
have deliberately not touched `DefaultEngine.ini`:

1. **Delete the dead `-D3D12TargetedShaderFormats=PCD3D_SM5` on line 15** — it is immediately undone
   and only misleads the next reader (this is what produced the false "SM6-only" claim).
2. **Decide the RT/Nanite pin question** (§4.3) — the only real blocker to a clean Pascal tier.
3. **Accept or drop the Low tier as a shipping target.** With SM5 already cooked, keeping it costs
   only cook time and the Pascal testing matrix. *Recommendation: keep it — it is already paid for.*
4. If SM5 is ever *removed*, the GTX 1080 dies immediately and every "Low" claim in the docs
   becomes false again. That dependency is currently **undocumented anywhere** and should be
   recorded in `AGENTS.md`.

---

## 8. Fix summary

| # | Action | Status |
|---|---|---|
| 1 | Verify the interlock at `ConfigUtilities.cpp:337-346` | **VERIFIED**, quoted §1.1 |
| 2 | Refute "not a log line" | **REFUTED** — `LogConfig` line at `Log` verbosity, `ensureMsgf` in dev builds §1.3 |
| 3 | Build the cvar→flag map for all 195 unique keys | **DONE** — 182 registrations found, all flagged |
| 4 | Determine the tierable ratio | **DONE** — 1580 / 11067 = **14.28 %** |
| 5 | Per-key table, all 650 rows | **DONE** — `per_key_table.csv`, §2 |
| 6 | List every DROPPED / UNREGISTERED key | **DONE** — none; the 4 `grass.DensityScale` are scanner false positives, refuted by log:1127 |
| 7 | Remove/correct UNREGISTERED keys | **N/A** — none exist |
| 8 | Decide how to set flagless cvars | **N/A for `sg.*`** — none. Documented the DeviceProfile(0x07) > SystemSettingsIni(0x05) rule and corrected the inverted claim §4.1, §5.2 |
| 9 | Back up both ini files | **DONE** — `.bak-20260926-032934` |
| 10 | Do tiers still differ? | **YES** — 57-124 differing keys per pair, no two alike §3.1 |
| 11 | Verify the 4 device-profile pins | **CONFIRMED present**; and they are **hard pins** the menu cannot lift, contrary to the file's own comment §4 |
| 12 | Correct "There is NO DLSS plugin" | **DONE** — both files §5 |
| 13 | Check for DLSS cvars that don't exist | **DONE** — `r.NGX.DLSSAA.Mode` confirmed non-existent; real names given §6.3 |
| 14 | Verify the FG floor from NVIDIA | **UNVERIFIABLE** — NVIDIA states no floor §6.4 |
| 15 | Verify the SM5 gating | **VERIFIED**; and the SM6-only premise is **REFUTED** — SM5 is already cooked §7 |

---

## 9. What I could NOT verify, and my own errors

### 9.1 Two scanner bugs I caught myself (recorded because the ledger needs the negative examples)

1. **`Get-ChildItem -Recurse -Include` silently returned nothing** when rooted at
   `...\Engine` (it worked when scoped to a subdirectory). My first "positive control" for
   `r.RayTracing.Enable` therefore failed, and I nearly published a false negative. Replaced with a
   content-read pass. **This is the third time this project has nearly published a verdict from a
   scan that scanned nothing.**
2. **A 2500-character context window truncated flags** for cvars with long help text.
   `r.TSR.ShadingRejection.Flickering` has its `ECVF_Scalability` at
   `TemporalSuperResolution.cpp:174`, ~36 lines after the name literal. The window cut it off and I
   initially mis-flagged a real, working scalability key as unflagged. Fixed with a balanced-paren
   statement walk. **Lesson: for cvar flag extraction, parse the statement, never a fixed window.**

### 9.2 Genuinely unverified

| Item | Status |
|---|---|
| **DLSS Frame Generation architecture floor** | **UNVERIFIABLE.** NVIDIA's own guide states none (§6.4). Not repeated as a requirement. |
| **DLSS Multi Frame Generation = RTX 50 only** | **INFERRED**, from the empty `4x Cost` column for RTX 4090 in NVIDIA's own table. Not a stated requirement. |
| The 7.89 MB `_staging` FG PDF | **Not read.** This model has no PDF input, and my extractor hit CID-encoded text. The plugin's Markdown guide is the same NVIDIA content and is readable. Recorded as a gap. |
| `sg.*@3` vs `@2` as the dev-box default | **Discrepancy found, not resolved.** The last boot applied `@3`; the docs designate `@2`. Not a config error I can fix without touching `Source/`. |
| Exact `FString` hash/equality mechanism behind case-insensitive lookup | Established **behaviourally** (log:1127 + exhaustive enumeration showing only the lowercase registration exists) and the hash is the case-folding `FCrc::StrCrc32` (`Crc.h:43`). I did not locate the `TString::operator==` definition to close the last link. Immaterial to every verdict. |
| Whether the merged/rotated boot log reflects the current ini | **No** — log block timestamps predate the ini's last write. Used only as engine-behaviour corroboration (§2.5). |
| Per-GPU DLSS behaviour on the actual 5080/5070/4060/3070 | **No hardware measurement.** All rows are capability inferences. Only the Pascal exclusion is source-verified. |
| Cook time / package size delta for SM5 | **Not measured** (no UBT run permitted). §7.3 is a capability table, not a size estimate. |

### 9.3 Scope note on the scan

The 11 067-name census covers `Engine/Source` + `Engine/Plugins` (**not** `E:\GNight\Plugins`). That
is correct for the 195 project keys — none reference a DLSS cvar — but it means the 14.28 % ratio
describes the *engine*, excluding the 9 project plugins. The DLSS cvars were audited separately and
directly from their own source (§6.2, §6.3).

---

## 10. The one thing the orchestrator must know

**The `sg.*` ladder in this project is clean — 638/638 keys apply, zero drops, and all four tiers
genuinely differ. That closes the silent-no-op hunt for `DefaultScalability.ini`, and it closes
ledger item `O10`, which had named this exact check as "the highest-value *new* audit target the
project has".**

**The defect class did not die; it moved into the documentation, and into the device profile.**

Six documented claims in the two ini files were false, and one of them — the cvar-precedence rule —
was **inverted**, which had caused a live misfiling of four hard pins as "harmless". Those are fixed
and the reasoning is recorded so nobody simplifies them back. Two independent facts now protect this
knowledge:

* `ECVF_SetByDeviceProfile` (0x07) **outranks** `ECVF_SetBySystemSettingsIni` (0x05), because
  `CanChange` is a numeric `NewPri >= OldPri` (`ConsoleManager.cpp:280`). A device-profile `+CVars`
  entry therefore *does* win where an `sg.*` key cannot — which is exactly why DLSS is routed to
  C++/device-profile and never into a scalability group.
* **DLSS is installed and live, and not one DLSS cvar carries `ECVF_Scalability`** — so the
  interlock would silently eat any DLSS key written into a tier. That is the interlock biting in the
  project's own preferred direction, and it is the trap the next lane is most likely to fall into.

**And the one open decision that actually changes the product:** the four device-profile pins
(`r.RayTracing`, `r.RayTracing.Shadows`, `r.Nanite.ProjectEnabled`, `r.Shadow.Virtual.Enable`) are
unconditional and unbeatable by the tier ladder, which means **the settings menu cannot turn Ray
Tracing or Nanite off, and the Low tier cannot turn RT off for the GTX 1080.** That is a design
call for the owner, deliberately not silently patched. Related: the "SM6-only / GTX 1080 is a dead
target" claim was false — the build already cooks SM5, so the 1080 is a valid degraded tier.

---

## 11. Ledger cross-reference — what this lane changed in `FOR_RESEARCHER.md`

Appended (nothing existing was altered — verified against the pre-append divider):

| Ledger item | Change |
|---|---|
| **F17** (new) | The interlock is real — quoted, with the `Log`-line + `ensure` correction |
| **F18** (new) | `DefaultScalability.ini` is clean: 638/638 apply, 0 dropped, tiers differ — **closes `O10`** |
| **F19** (new) | Console names resolve case-insensitively; `grass.DensityScale` is not a no-op |
| **F20** (new) | Fourth live counter-example to "dummy ⇒ dead": `pcg.Quality` |
| **F21** (new) | **Headline ratio: 1580 / 11067 = 14.28 %** of cvars are tierable |
| **F22** (new) | **DLSS is live and cannot be tiered via `sg.*` at all** |
| **F23** (new) | The four device-profile pins are hard; **confirms F2 / REFUTED-2 — the ini comment was the wrong artefact** |
| **F24** (new) | The project already cooks SM5 |
| **REFUTED 8–11** (new) | "No log line", the inverted precedence comment, "there is NO DLSS plugin", "all four target GPUs have RT cores" |
| **F1 / REFUTED-1** | **Strengthened** with two on-disk counter-examples (F19, F20) |
| **F2 / REFUTED-2** | **Confirmed** — the ledger was right, `DefaultDeviceProfiles.ini` was wrong |
| **F3** | **Partly refuted** (Addendum A): the engine half stands, "this project is SM6-only" does not |
| **F11** | **Strengthened** with a fourth primary source — NVIDIA's own plugin-shipped guide — **closes `O1`** |
| **F14** | Not revised; local copies of the same docs now noted as the preferred source |
| **WAVE row 4** | Flagged for correction; tally becomes 13 confirmed / 6 refuted |
| **`O6`** | **Half-closed**: the "no SM5 fallback" absolute is refuted for this project; the device-profile runtime-downgrade half stays open |

Two ledger **open items were the explicit targets of this brief** — `O10` (the 650-key flag check) and
`O1` (the FG floor, where the ledger asked the orchestrator to extract docs "from the
already-downloaded plugin ZIP"). Both are closed. `O1`'s answer is that **the question has no NVIDIA
answer**, and the proof is the document NVIDIA ships inside the plugin this project installed.

