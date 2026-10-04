# Reflex plugin mount audit — outcome #3

**Lane:** READ-ONLY analysis. **Date:** 2026-10-04. **Engine:** `C:\Users\Ignat\UE5.8\UE_5.8`
(5.8.3, CL 58210709, `++UE5+Release-5.8`, re-read this session).
**Nothing was built, run, opened, or modified.** The only file written is this one.
`NightWithGrandpa.uproject` was **read**; §4 gives the diff as text only.

---

## 0. THE ANSWER FIRST — is `EpicReflex` on disk? **NO. But the plugin you mean is.**

Two separate facts, and conflating them is the whole risk here.

1. **The literal string `EpicReflex` exists nowhere.** 0 line hits across **911** `.uplugin` files
   (whole engine tree + all project plugins). Control proved first: the same instrument found
   **2** Reflex filename hits. **There is no directory and no `.uplugin` named `EpicReflex`.**
2. **The plugin the objective describes IS on disk, under the name `Reflex`:**
   `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Runtime\Nvidia\Reflex\Reflex.uplugin`

`Reflex.uplugin:4,6,9` match the objective's phrase "**Epic plugin v1.6**" exactly:

```
4: 	"FriendlyName" : "Reflex",
6: 	"VersionName" : "1.6",
9: 	"CreatedBy" : "Epic Games, Inc.",
```

So the objective's *plugin* is real and present; the objective's *name* for it is wrong. The
mount entry must be `"Name": "Reflex"`. Writing `"EpicReflex"` produces a plugin that does not
exist and mounts nothing.

### ⛔ The finding that changes the remedy: it was already mounted once, and deliberately removed

`Config\DefaultEngine.ini:548-556` — a previous session did this work and reversed it:

```
548: ; --- Reflex: single-sourced through StreamlineReflex ---
549: ; The standalone Epic 'Reflex' plugin entry was REMOVED from the .uproject after
550: ; the plugin itself warned: "Reflex plugin enabled, which is incompatible with
551: ; the Reflex implementation provided by this Streamline UE plugin". That warning
552: ; is gone. Reflex.uplugin is EnabledByDefault:false and no longer referenced, so
553: ; the branch that consumes r.Streamline.UnregisterReflexPlugin is provably dead -
554: ; which is why the line below is inert and needs no fix. It is ECVF_ReadOnly and
555: ; cannot be set at runtime regardless.
556: r.Streamline.UnregisterReflexPlugin=0
```

**I verified that warning is real and not folklore.** It exists verbatim in NVIDIA's source, not
in the engine tree:

`E:\GNight\Plugins\StreamlineCore\Source\StreamlineCore\Private\StreamlineReflex.cpp:732`
```cpp
UE_LOG(LogStreamline, Log, TEXT("Reflex plugin enabled, which is incompatible with the Reflex implementation provided by this Streamline UE plugin"));
```

**Bottom line for outcome #3.** "Mount the Epic Reflex plugin" is **not** a missing mount — it is
a **reversal of a deliberate, evidence-backed decision**. Reflex is *already on* and working
through Streamline: `t.Streamline.Reflex.Enable=1` / `Mode=1` at `DefaultEngine.ini:577-578`.
Re-mounting gives one of two outcomes, both bad (proved in §3.4): a **fight** between two
registered tick-rate handlers, or a **silent no-op** where Streamline unregisters the plugin's
features. Outcome #3 as written should be re-scoped, not executed. See §7.

---

## 1. The non-mount claim, verified

`E:\GNight\NightWithGrandpa.uproject` — **93 lines total**, read in full
(`[System.IO.File]::ReadAllLines` → `total_lines=93`, independently matching the reader's line
count). The `Plugins` array is **lines 16-89**, verbatim, all **14** entries:

```
16: 	"Plugins": [
17: 		{
18: 			"Name": "ModelContextProtocol",
19: 			"Enabled": true
20: 		},
21: 		{
22: 			"Name": "AllToolsets",
23: 			"Enabled": true
24: 		},
25: 		{
26: 			"Name": "NVDECElectra",
27: 			"Enabled": true
28: 		},
29: 		{
30: 			"Name": "NVCodecs",
31: 			"Enabled": true,
32: 			"SupportedTargetPlatforms": [
33: 				"Win64",
34: 				"Linux"
35: 			]
36: 		},
37: 		{
38: 			"Name": "RivermaxMedia",
39: 			"Enabled": true,
40: 			"SupportedTargetPlatforms": [
41: 				"Win64",
42: 				"Linux"
43: 			]
44: 		},
45: 		{
46: 			"Name": "OptiXDenoise",
47: 			"Enabled": true
48: 		},
49: 		{
50: 			"Name": "RivermaxSync",
51: 			"Enabled": true,
52: 			"SupportedTargetPlatforms": [
53: 				"Win64",
54: 				"Linux"
55: 			]
56: 		},
57: 		{
58: 			"Name": "DLSS",
59: 			"Enabled": true
60: 		},
61: 		{
62: 			"Name": "Streamline",
63: 			"Enabled": true
64: 		},
65: 		{
66: 			"Name": "DLSSMoviePipelineSupport",
67: 			"Enabled": true
68: 		},
69: 		{
70: 			"Name": "ExternalGPUStatistics",
71: 			"Enabled": true,
72: 			"SupportedTargetPlatforms": [
73: 				"Win64",
74: 				"Linux"
75: 			]
76: 		},
77: 		{
78: 			"Name": "ChaosClothAsset",
79: 			"Enabled": true
80: 		},
81: 		{
82: 			"Name": "ChaosClothAssetDataflowNodes",
83: 			"Enabled": true
84: 		},
85: 		{
86: 			"Name": "ChaosClothAssetEditorCore",
87: 			"Enabled": true
88: 		}
89: 	],
```

- **`EpicReflex` does not appear.** ✅ claim confirmed.
- **`Reflex` does not appear either.** The array is *not* named for Reflex in any form.
- ✅ **`Streamline` IS mounted** (line 62) — and it is Streamline, not the Epic plugin, that owns
  Reflex in this project today.

### ⛔ Instrument proof (the required control)

| Probe | Result |
|---|---|
| Scope | **911** `.uplugin` files enumerated (engine + `E:\GNight\Plugins`) |
| **CONTROL** — `DLSS` in the uproject | **FOUND**, `NightWithGrandpa.uproject:58` → `"Name": "DLSS",` |
| **CONTROL** — `*Reflex*` filenames | **2** hits (see §2) |
| **TARGET** — `EpicReflex` string | **0** line hits |
| **TARGET** — `Reflex` string in uproject | **0** line hits |

The control passes on the *same file and same method*, so the zeros are real. Method: line-by-line
`ReadAllLines` + regex, counting **line hits**. No `.Matches.Count`, no `Measure-Object -Line`.

⚠️ **A path in the task brief does not exist.** `C:\Users\Ignat\UE5.8\UE_5.8\Plugins` → `False`
(`Test-Path`). Epic's layout puts plugins under `Engine\Plugins\...`. Had I searched only the
brief's path and reported "not on disk", that would have been a **false negative produced by a
nonexistent directory** — the exact zero-without-a-control failure this project keeps paying for.
The engine root itself is real and matches the recorded version exactly (`Build.version`:
`"PatchVersion": 3`, `"Changelist": 58210709`).

---

## 2. Is the Epic Reflex plugin on disk? — every path found

**Exactly one** `*Reflex*` `.uplugin` in the engine; the other is NVIDIA's Streamline one.

| # | Path | Identity |
|---|---|---|
| 1 | `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Runtime\Nvidia\Reflex\Reflex.uplugin` | **Epic Games' Reflex v1.6** — the objective's target |
| 2 | `E:\GNight\Plugins\StreamlineReflex\StreamlineReflex.uplugin` | NVIDIA Streamline Reflex 8.8.0 — **already mounted**, owns Reflex today |

Searches run over the whole engine tree + `E:\GNight\Plugins`:
`*Reflex*` directories → 6 hits, all under `...\Nvidia\Reflex\` (1 real + 5 `Intermediate` build
dirs). `*Reflex*.uplugin` → the 2 above. `EpicReflex` → 0.

### The target `.uplugin`, quoted (`Reflex.uplugin`, 26 lines, read in full)

```
1: {
2: 	"FileVersion" : 3,
3: 	
4: 	"FriendlyName" : "Reflex",
5: 	"Version" : 1,
6: 	"VersionName" : "1.6",
7: 	"Description" : "NVIDIA Reflex Latency Tracking and Tick Rate Handling",
8: 	"Category" : "Performance",
9: 	"CreatedBy" : "Epic Games, Inc.",
10: 	"CreatedByURL" : "https://epicgames.com",
11: 	"EnabledByDefault" : false,
12: 	
13: 	"Modules" :
14: 	[
15: 		{
16: 			"Name" : "Reflex",
17: 			"Type" : "ClientOnly",
18: 			"PlatformAllowList" : [ "Win64" ],
19: 			"PlatformArchitectureDenyList" :
20: 			[
21: 				"Win64:arm64",
22: 				"Win64:arm64ec"
23: 			]
24: 		}
25: 	]
26: }
```

Answering the four fields asked for, precisely:

| Field | Value | Line |
|---|---|---|
| `FileVersion` | `3` | `:2` |
| `FriendlyName` | `"Reflex"` | `:4` |
| `EngineVersion` | ⛔ **ABSENT — the field does not exist in this file** | — |
| `Modules` | one module: `Name: "Reflex"`, `Type: "ClientOnly"`, `PlatformAllowList: ["Win64"]` | `:13-25` |

⚠️ **`EngineVersion` is absent.** I will not invent one. For contrast, NVIDIA's own plugin *does*
carry it: `StreamlineReflex.uplugin:13` → `"EngineVersion": "5.8.0",`. The absence is normal for
an in-engine plugin and means **no engine-version gate applies**.

Two further facts that matter operationally:
- **`"EnabledByDefault" : false`** (`:11`) — it is inert until something mounts it. This is why
  "not in the `.uproject`" is genuinely equivalent to "not loaded".
- **`"Type" : "ClientOnly"`** (`:17`) — see the Build.cs risk note in §4.2.
- A prebuilt binary already exists: `...\Reflex\Binaries\Win64\UnrealEditor-Reflex.dll`, so the
  module has been compiled here before.

---

## 3. What EpicReflex actually provides

### 3.1 C++ module dependency — NOT required for a config-only change

`Reflex.Build.cs` (32 lines) — `PublicDependencyModuleNames` in full (`:11-18`):

```csharp
11: 			PublicDependencyModuleNames.AddRange([
12: 				"Core",
13: 				"Engine",
14: 				"RHI",
15: 				"CoreUObject",
16: 				"SlateCore",
17: 				"Slate"
18: 			]);
```

Plus `PrivateIncludePathModuleNames` = `D3D11RHI`, `D3D12RHI` (`:20-23`),
`AddEngineThirdPartyPrivateStaticDependencies(Target, "NVAPI")` (`:26`) and a private include of
`ThirdParty` for `reflexstats.h` (`:29`).

`IMPLEMENT_MODULE`, `ReflexModule.cpp:10`:

```cpp
10: IMPLEMENT_MODULE(FReflexModule, Reflex);
```

`StartupModule` (`:12-34`) registers **three `IModularFeature`s** and nothing else: a max-tick-rate
handler, latency markers, and stats latency markers.

### 3.2 Does it auto-register cvars? — four, and **not one is `r.Reflex.*`**

Exhaustive cvar scan of the plugin's own source (control: the same scan pattern). Every
`FAutoConsoleVariableRef` in the plugin:

| cvar | Declared at | Default |
|---|---|---|
| `t.DisableLatencyMarkers` | `ReflexLatencyMarkers.cpp:26` | `0` (`:24`) |
| `t.DisableCustomTickRateHandler` | `ReflexMaxTickRateHandler.cpp:25` | `0` (`:23`) |
| `t.DisableLatencyMarkerOptimize` | `ReflexMaxTickRateHandler.cpp:32` | `0` (`:30`) |
| `t.EnableReflexInEditor` | `ReflexMaxTickRateHandler.cpp:39` | `false` (`:37`) |

Quoted (`ReflexMaxTickRateHandler.cpp:37-42`):
```cpp
37: bool bEnableReflexInEditor = 0;
38: static FAutoConsoleVariableRef CVarEnableReflexInEditor(
39: 	TEXT("t.EnableReflexInEditor"),
40: 	bEnableReflexInEditor,
41: 	TEXT("Enable Reflex in the editor")
42: );
```

⛔ **There is no `r.Reflex.*` cvar and no on/off switch.** I searched the whole engine
(`Engine\Source\Runtime` + `Engine\Plugins\Runtime\Nvidia`) for `r.Reflex`: **control 320
`Reflex` line hits, target `r.Reflex` = 0 line hits.** These four cvars only *suppress*
behaviour; none *enables* Reflex. Enabling is done by a consumer calling the registered modular
feature. **So mounting this plugin cannot by itself turn Reflex on** — which is precisely what
outcome #3 assumes.

`ReflexOptions` and `IPluginReflexController`: **not present.** The interface names here are
`IMaxTickRateHandlerModule` and `ILatencyMarkerModule` (consumed at
`StreamlineReflex.cpp:748-749`).

### 3.3 Does it need a `[/Script/]` ini section? — **NO**

Scanned all `*.cpp`/`*.h` in the plugin for `GConfig`, `GetDefault`, `TryGetString`, `GGameIni`,
`GameIni`, `EngineIni`, `GEngine->Exec`: **0 hits**, against a proven control. The plugin reads
**no config at all**. Everything is cvar-driven.

### 3.4 ⛔ Conflict with the existing `t.Streamline.Reflex.*` path — CONFIRMED, and it is a fork

`StreamlineReflex.cpp:728-755` — the branch that fires the moment `Reflex` is enabled:

```cpp
728: 	TSharedPtr<IPlugin> ReflexPlugin = IPluginManager::Get().FindPlugin(TEXT("Reflex"));
729: 	const bool bIsReflexPluginEnabled = ReflexPlugin && (ReflexPlugin->IsEnabled() || ReflexPlugin->IsEnabledByDefault(false));
730: 	if (bIsReflexPluginEnabled)
731: 	{
732: 		UE_LOG(LogStreamline, Log, TEXT("Reflex plugin enabled, which is incompatible with the Reflex implementation provided by this Streamline UE plugin"));
733: 
734: 		if (CVarStreamlineUnregisterReflexPlugin.GetValueOnAnyThread() != 0)
735: 		{
736: 			UE_LOG(LogStreamline, Log, TEXT("Unregistering the Reflex plugin related modular features. The Reflex plugin Blueprint library is expected to continue to work 🤞."));
...
748: 			UnregisterFeatures(IMaxTickRateHandlerModule::GetModularFeatureName());
749: 			UnregisterFeatures(ILatencyMarkerModule::GetModularFeatureName());
750: 		}
751: 		else
752: 		{
753: 			UE_LOG(LogStreamline, Log, TEXT("It is recommended to either disable the Reflex plugin or set r.Streamline.UnregisterReflexPlugin to disable the incompatible parts of the Reflex plugin."));
754: 		}
755: 	}
```

`:728` is also the **hard proof of the mount name**: NVIDIA looks the plugin up as
`FindPlugin(TEXT("Reflex"))`. `"EpicReflex"` would never be found even if it existed.

The controlling cvar (`:33-39`):
```cpp
33: static TAutoConsoleVariable<bool> CVarStreamlineUnregisterReflexPlugin(
34: 	TEXT("r.Streamline.UnregisterReflexPlugin"),
35: 	true,
36: 	TEXT("The existing NVAPI based UE Reflex plugin is incompatible with the DLSS Frame Generation based implementation. ..."),
...
39: 	ECVF_ReadOnly);
```

**Default `true`, and `ECVF_ReadOnly`.** Therefore mounting `Reflex` lands in exactly one box:

| `r.Streamline.UnregisterReflexPlugin` | Outcome if `Reflex` is mounted |
|---|---|
| **`0`** (what this project sets, `DefaultEngine.ini:556`) | Warning + recommendation logged, **both** implementations stay registered → two tick-rate handlers and two latency-marker sets competing. **A fight.** |
| default `true` | Streamline **actively unregisters** the plugin's modular features → the mount is **inert**. A no-op. |

**Neither is "Reflex works via the Epic plugin."** Because the cvar is `ECVF_ReadOnly` it cannot be
flipped at runtime, so this is a boot-time decision only.

---

## 4. The exact diff (NOT applied)

### 4.1 `NightWithGrandpa.uproject`

**Insertion point: between line 88 (`\t\t}`) and line 89 (`\t],`)** — i.e. as the last entry of
the `Plugins` array, after `ChaosClothAssetEditorCore`. Placement is cosmetic to the engine; last
is chosen so the diff is unambiguous and future entries append cleanly.

```diff
--- a/NightWithGrandpa.uproject
+++ b/NightWithGrandpa.uproject
@@ -85,4 +85,8 @@
 		{
 			"Name": "ChaosClothAssetEditorCore",
 			"Enabled": true
+		},
+		{
+			"Name": "Reflex",
+			"Enabled": true
 		}
 	],
```

**`"Name"` is `Reflex`, not `EpicReflex`** — `Reflex.uplugin` filename and
`FindPlugin(TEXT("Reflex"))` at `StreamlineReflex.cpp:728`. No `SupportedTargetPlatforms` needed:
the module already carries `"PlatformAllowList" : [ "Win64" ]` (`Reflex.uplugin:18`).

⚠️ **Before applying, read §3.4.** As written this diff reproduces the exact state that
`DefaultEngine.ini:549` says was already tried and reversed.

### 4.2 `Source\GrandpaNight\GrandpaNight.Build.cs` — **no change required**

For "config only", **nothing**. The plugin loads itself; `GrandpaNight` never calls it. The
current file has no Reflex entry and would still build.

A dependency would only be needed if C++ code called `IMaxTickRateHandlerModule` /
`ILatencyMarkerModule` — which would mean `#include "ReflexMaxTickRateHandler.h"`. If that ever
happens, insert into `PrivateDependencyModuleNames` (`:34`), after `"UnrealEd"` (`:110`):

```diff
--- a/Source/GrandpaNight/GrandpaNight.Build.cs
+++ b/Source/GrandpaNight/GrandpaNight.Build.cs
@@ -107,5 +107,6 @@
   "Chaos",
   "ChaosClothAsset",
   "ChaosClothAssetEngine",
-  "UnrealEd"
+  "UnrealEd",
+  "Reflex"
   });
```

⚠️ **Risk, marked UNVERIFIED:** the module is `"Type" : "ClientOnly"` (`Reflex.uplugin:17`) while
`GrandpaNight` is `"Type": "Runtime"` (`NightWithGrandpa.uproject:9`). Depending a Runtime module
on a ClientOnly module is not valid for a target that loads Runtime modules on a server. This
project declares only `"TargetPlatforms": ["Windows"]` (`:90-92`) and builds Editor + Shipping
client, so it should be moot — **but I did not build it, so the server-target case is UNVERIFIED.**

---

## 5. The menu row

### 5.1 File ownership, confirmed empirically (`git status --porcelain`)

| File | State | Consequence |
|---|---|---|
| `Source/GrandpaNight/GNMenuWidget.cpp` | **CLEAN** | may be edited later |
| `Source/GrandpaNight/GNMenuSystem.cpp` | **` M` DIRTY, uncommitted** | ⛔ owned by another lane — **not written**; patch supplied as diff only |
| `Source/GrandpaNight/GNMenuSystem.h` | CLEAN | — |
| `Source/GrandpaNight/GrandpaNight.Build.cs` | CLEAN | — |

### 5.2 The enums

`GNMenuSystem.h:193-223` — `EGNSettingKind`, **14 members**, ordinals **0-13**:
`DisplayMode`(197) `Resolution`(199) `ResolutionScale`(201) `VSync`(202) `FrameRateLimit`(204)
`QualityTier`(206) `HardwareRayTracing`(208) `GlobalIllumination`(210) `Reflections`(211)
`Shadows`(212) `AntiAliasing`(216) `RayReconstruction`(218) `FrameGeneration`(220)
`HDROutput`(222). **No Reflex member.**

The comment at `:190-192` is load-bearing for how to add one:
> *"ordinal compatibility with configs already on player disks while only a handful are distinct
> behaviours, and re-deriving that collapse in a second place is how a menu drifts"*

**⇒ Append `Reflex` LAST (ordinal 14). Never insert mid-enum** — that renumbers every later
value and invalidates saved player configs.

`GNMenuSystem.h:227-236` — `EGNScalarKind`, 3 members (`HDRPaperWhiteNits`, `HDRPeakNits`,
`HDRUILevel`). Reflex is a boolean toggle, so it belongs in `EGNSettingKind`, **not** here. **No
`EGNScalarKind` change is needed.**

### 5.3 How the DLSS RR row is defined end to end — 5 sites

| # | What | File:line | DLSS RR text |
|---|---|---|---|
| 1 | enum member | `GNMenuSystem.h:218` | `RayReconstruction UMETA(DisplayName = "DLSS Ray Reconstruction"),` |
| 2 | stable name | `GNMenuSystem.cpp:273` | `case EGNSettingKind::RayReconstruction:	return TEXT("RayReconstruction");` |
| 3 | row list | `GNMenuSystem.cpp:1149` | `EGNSettingKind::RayReconstruction,` |
| 4 | row build | `GNMenuSystem.cpp:1429-1438` | options `{0,1}`, index from `IsRayReconstructionEnabled()`, greyed by `IsRayReconstructionAvailable()` |
| 5 | apply | `GNMenuSystem.cpp:1596-1601` | `Settings.SetRayReconstruction(Value != 0);` |

Row build verbatim (`GNMenuSystem.cpp:1429-1438`):
```cpp
1429: 	case EGNSettingKind::RayReconstruction:
1430: 		Row.OptionValues.Add(0);
1431: 		Row.OptionValues.Add(1);
1432: 		Row.SelectedIndex = Settings->IsRayReconstructionEnabled() ? 1 : 0;
1433: 		if (!Settings->IsRayReconstructionAvailable())
1434: 		{
1435: 			Row.bSelectable = false;
1436: 			Row.Blocker = EGNSettingBlocker::NotOnThisHardware;
1437: 		}
1438: 		break;
```

The settings-class end (`GNGameUserSettings.cpp:1571-1577`):
```cpp
1571: void UGNGameUserSettings::SetRayReconstruction(bool bEnabled)
1572: {
1573: 	// Same handover, different cvar: the denoiser mode is only meaningful while
1574: 	// DLSS is live, so deciding RR is deciding DLSS state too.
1575: 	bRayReconstruction = bEnabled;
1576: 	bGNDLSSSurfaceOwned = true;
1577: }
```

Persistence, `GNMenuSystem.cpp:1617` → `:1765 ApplyAndSaveSettings()` → `:1785
Settings->ApplySettings(false)`. Verified on disk:
`E:\GNight\Saved\Config\WindowsEditor\GameUserSettings.ini` (85 lines, 2398 B, 03.10.2026) has
`[/Script/GrandpaNight.GNGameUserSettings]` at `:38`, `AAMode=DLSSUltraPerf` at `:42`,
**`bRayReconstruction=True` at `:43`**, `FrameGenMode=Dynamic` at `:79`.

### 5.4 The label table — `GNMenuWidget.cpp` (CLEAN)

`GNMenuWidget.cpp:581-615` — `GNMenuTextForSetting`. English comes from the enum's
`UMETA(DisplayName)` (`:583-584`); Russian is the hand-written `switch` (`:595-614`). The DLSS rows
are **deliberately untranslated** (`:609-612`):

```cpp
609: 	// The two DLSS product names, deliberately NOT translated. See the note above
610: 	// the table.
611: 	case EGNSettingKind::RayReconstruction:	return English;
612: 	case EGNSettingKind::FrameGeneration:		return English;
```

Two more switches a Reflex row must join, both in `GNMenuWidget.cpp`:
- `OptionEnumFor` (`:45-57`) — a boolean row returns `nullptr`, so **no entry needed** (Ray
  Reconstruction is correctly absent).
- `IsBooleanRow` (`:60-73`) — **required**, add `case EGNSettingKind::Reflex:` beside
  `:66-68`.

### 5.5 What a Reflex row needs — the complete change list

| # | Change | File | Clean/Dirty |
|---|---|---|---|
| 1 | `Reflex UMETA(DisplayName = "NVIDIA Reflex")` appended after `HDROutput` | `GNMenuSystem.h` after `:222` | CLEAN |
| 2 | `case EGNSettingKind::Reflex: return TEXT("Reflex");` | `GNMenuSystem.cpp` after `:275` | ⛔ **DIRTY** |
| 3 | `EGNSettingKind::Reflex,` in `GetDiscreteSettingRows()` | `GNMenuSystem.cpp` after `:1151` | ⛔ **DIRTY** |
| 4 | row-build case (options `{0,1}` + availability gate) | `GNMenuSystem.cpp` after `:1438` | ⛔ **DIRTY** |
| 5 | apply case → `Settings.SetReflexEnabled(Value != 0)` | `GNMenuSystem.cpp` after `:1601` | ⛔ **DIRTY** |
| 6 | `case EGNSettingKind::Reflex:` in `IsBooleanRow` | `GNMenuWidget.cpp` `:60-73` | CLEAN |
| 7 | Russian label **or** deliberate `return English` | `GNMenuWidget.cpp` `:595-614` | CLEAN |
| 8 | `SetReflexEnabled` / `IsReflexEnabled` / `IsReflexAvailable` + `bReflexEnabled` property | `GNGameUserSettings.{h,cpp}` | CLEAN |

⛔ **Changes 2-5 all live in the DIRTY file.** `GNMenuSystem.cpp` is owned by another lane. It must
be handed over, or the row cannot be built. **I did not write it.**

⛔ **And item 8 is not a formality — the settings class has no Reflex support at all.**
`GNGameUserSettings.cpp` (3039 lines): **0** `Reflex` hits against a proven control of **281**
`Streamline|NGX|DLSS` hits. There is no cvar write, no property, no getter. A Reflex row would
render and toggle a field that nothing reads.

⛔ **Blocker on item 8 specifically.** The cvars it would need are
`t.Streamline.Reflex.Enable` (`StreamlineReflex.cpp:42`) and `.Mode` (`:74`) — registered
`ECVF_RenderThreadSafe`. The project's verified writer is `SetGNCVarInt` (`GNGameUserSettings.cpp:576`),
which writes then **reads back and warns on mismatch** (`:603-616`). Whether a
`ECVF_RenderThreadSafe` cvar survives that read-back through `IConsoleManager` is **UNVERIFIED** —
I did not build or run.

### 5.6 ⛔ Do the hard-coded row-count tests break? — **Split answer, and one DOES break**

**Tests that self-update (adding a row does NOT break them):**

- `GNMenuWidgetTests.cpp:815-819` — `ExpectedRows = NonModelRows + GetDiscreteSettingRows().Num() + GetScalarSettingRows().Num()`, compared to `GetRows().Num()`. Derived → follows automatically.
- `GNMenuWidgetRenderTests.cpp:1050-1051` — same derived construction.

**Test that WILL BREAK if Reflex is treated as a product name:**

`GNMenuWidgetTests.cpp:2293-2300` hard-codes all 14 members, then `:2327-2328`:
```cpp
2327: 	TestEqual(TEXT("exactly two settings are deliberately untranslated - the DLSS product "
2328: 		"names - so a third one appearing means a real gap"), Delegated, 2);
```
`Delegated` counts rows matching `:2311-2312` (`RayReconstruction || FrameGeneration`).

| Reflex label treatment | Result |
|---|---|
| Product name (returns `English`, like DLSS) | **`Delegated` → 3 ⇒ this assertion FAILS** unless `:2311-2312` is extended **and** the literal `2` at `:2328` becomes `3` |
| Translated (`return FText::AsCultureInvariant(TEXT("Низкая задержка"))`) | Passes — **but** the new kind is absent from `AllSettings[]`, so its label is never checked at all. A **coverage hole, not a green light.** |

Either way `AllSettings[]` (`:2293-2300`) should gain `EGNSettingKind::Reflex` so the row is
actually covered.

**One more constraint, easy to trip:** `GNMenuWidgetTests.cpp:1021-1033` asserts every row on the
settings page has a **distinct** label (`Labels.Num() == GetRows().Num()`). If the Reflex row were
labelled e.g. `"Низкая задержка"` and collided with anything, that fails.

---

## 6. Acceptance evidence — what actually proves Reflex is user-selectable

Per the project's own rule (§4.1 of AGENTS.md): *a passing assertion is a claim about a field; a
render is the only claim about the screen.* Three artifacts, and note that **two of the three are
about the Streamline path, not the Epic plugin** — because that is what a Reflex menu row would
actually drive today.

| # | Artifact | Exact expected content | File it lands in |
|---|---|---|---|
| 1 | **Saved settings** | `[/Script/GrandpaNight.GNGameUserSettings]` → `bReflexEnabled=True` after toggling on, `False` after off. Sibling of the proven `bRayReconstruction=True` (`:43`). | `E:\GNight\Saved\Config\WindowsEditor\GameUserSettings.ini` |
| 2 | **Live cvar read-back** | `t.Streamline.Reflex.Enable` = `1` (off `0`), and `.Mode` = `1`. Set by `SetGNCVarInt` at `ECVF_SetByGameSetting` (0x03). | console / `Saved\Logs\NightWithGrandpa.log` |
| 3 | **Failure-only log line** ⛔ | `GN settings: '%s' did not take - requested %d, effective %d. A stronger source owns it: ...` — `GNGameUserSettings.cpp:610-613`, category **`LogTemp`**, `Warning`. **There is NO success log** (`:596-617` returns silently on success). ⛔ Its **absence** is the only in-log success signal — per AGENTS.md §3 trap 5, absence is not an all-clear; confirm via #1. | `Saved\Logs\NightWithGrandpa.log` |
| 4 | **Conflict line — must be ABSENT** | `LogStreamline: Reflex plugin enabled, which is incompatible with the Reflex implementation provided by this Streamline UE plugin` (`StreamlineReflex.cpp:732`). **Non-appearance is the regression gate for §3.4.** | `Saved\Logs\NightWithGrandpa.log` |
| 5 | **Rendered row** | Settings page PNG showing the Reflex row, **legible and distinct**, and a `Back` row still reachable. Judge with the `read` tool (native vision is the gate). | `Research\evidence\` to survive; `Saved\shots\` is gitignored, and **a render nobody committed is a render that did not happen** |

⛔ **Ordering.** #4 must be checked **first**. If it is present, #1-#3 and #5 are describing a row
that is fighting another implementation, and #5 in particular could look perfect while the feature
is broken. A green settings page is not evidence that Reflex is what is running.

---

## 7. Recommendation

**Do not apply the §4.1 diff.** It reverses `DefaultEngine.ini:549`, whose stated cause I verified
verbatim in NVIDIA's source, and — per §3.2 — it still would not turn Reflex on, because the plugin
exposes no enable cvar and reads no config.

Three honest options, LO's call:

1. **Re-scope outcome #3 to what is true.** "Reflex (Epic plugin v1.6 mounted)" → *"Reflex ON via
   Streamline; Epic plugin deliberately NOT mounted, conflict documented."* That is already the
   shipped state (`DefaultEngine.ini:577-578`) and needs **zero** code. **Cheapest and truthful.**
2. **If a user-selectable Reflex row is the real goal** (and I think this is what outcome #3
   actually wants), that is a **menu + settings-class** task against the **Streamline** cvars, not
   a plugin-mount task. It needs `GNMenuSystem.cpp` handed over (§5.5), plus new
   `GNGameUserSettings` code (§5.5 item 8), plus the test edits in §5.6. Reflex is **already ON by
   default**, so the row's real job is *off/low-latency/boost* — which is `Mode` 0/1/2
   (`StreamlineReflex.cpp:77-79`), i.e. **a 3-option row, not a boolean**, and therefore not a
   `IsBooleanRow` member at all.
3. **Actually mount Epic Reflex** ⇒ requires **disabling Streamline's Reflex ownership** first,
   i.e. removing `Streamline`/`StreamlineReflex` from the mount set and losing DLSS-G's tie to
   Reflex. A large, deliberate reversal — not a config line.

### UNVERIFIED register for this lane

- Whether `t.Streamline.Reflex.Enable` (an `ECVF_RenderThreadSafe` cvar) survives the
  `SetGNCVarInt` read-back verification (`GNGameUserSettings.cpp:603-616`). Not built, not run.
- Whether depending on the `ClientOnly` `Reflex` module from the `Runtime` `GrandpaNight` module
  breaks any target. No server target declared; not built.
- Whether the currently-mounted Streamline Reflex path is live **right now** — §0's evidence is
  config and plugin source, not a boot log from this session. `DefaultEngine.ini:566` quotes
  `lowLatencyAvailable=1` as historical proof; I did not re-verify it in a current log, and per
  AGENTS.md §2.4 the live log rotates and must never be cited by line number.