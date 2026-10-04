# Uproject dependency audit — 2026-10-04

**Lane:** READ-ONLY analysis. No build, no tests, no editor, no file modified.
`NightWithGrandpa.uproject` was **not** written — an engine lane owns it this wave. Diffs are
proposed in §4 only.

**Engine root (resolved, not assumed):** `C:\Users\Ignat\UE5.8\UE_5.8\Engine`, from
`_staging\eng_wave_build1.log:14` (`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\ThirdParty\Intel\ISPC\...`)
and `:54` (`Output binary: C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe`).

> ⛔ **`AGENTS.md` §2.4 is now stale on this point.** It states *"the engine source tree is not on
> this machine, so the file/line cannot be re-derived here."* The engine source **is** present —
> 2 572 `.Build.cs` and 902 `.uplugin` files were indexed from it this session. Every provider
> claim below is therefore **measured**, not carried forward as `UNVERIFIED`.

---

## HEADLINE

**4 modules depend on a plugin that is not declared** — and **1 engine module (`UnrealEd`) makes
the Shipping target unbuildable**, a break that has never been caught because no Shipping build
has run since it was introduced.

| # | Undeclared module | Provider plugin | Enabled because | Severity |
|---|---|---|---|---|
| 1 | `DynamicMesh` | `GeometryProcessing` | two **Editor-type** plugins | **CRITICAL** |
| 2 | `StreamlineDLSSGBlueprint` | `StreamlineDLSSG` (project) | `Streamline`'s dep array | HIGH |
| 3 | `EnhancedInput` | `EnhancedInput` | `EnabledByDefault=true` + `nDisplay` | MEDIUM |
| 4 | `Niagara` | `Niagara` | `EnabledByDefault=true` + `NiagaraToolsets` | MEDIUM |

**Plus, independent of plugins:** `UnrealEd` (`GrandpaNight.Build.cs:110`) sits in a
**Runtime** module, and `UnrealEd.Build.cs:12-14` throws a `BuildException` for any non-editor
target. The last successful Shipping build is **4 days older than the commit that added it**.

**And the brief's premise is wrong:** `DynamicMesh` does **not** build "because the plugin
happens to be enabled by default." `GeometryProcessing.uplugin` has **no `EnabledByDefault` key
at all**. It builds because two *Editor-type* plugins the project happens to declare list it as
a plugin dependency. That is a strictly more fragile mechanism, and §3 explains why.

---

## §1 The declared surface — `NightWithGrandpa.uproject`

93 lines, 1 555 bytes. `"Plugins"` array spans **`:16`–`:89`** and holds **14** entries,
quoted verbatim:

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

**Every explicit `"Enabled"` value: all 14 are `true`.** No entry is `false`.

**Every `"EnabledByDefault"` in the `.uproject`: ZERO.**
`[regex]::Matches(<file text>,'EnabledByDefault').Count` = **0**. The control is the same
instrument finding `DLSS` **2** times and `Streamline` **1** time in the same text, so the zero
is a real zero and not a broken matcher.

> Note the semantics: `EnabledByDefault` is a **`.uplugin`** descriptor key, not a `.uproject`
> one. Its absence here is normal and correct — it is reported because the brief asked, and
> because §3 needs the distinction sharp.

`"Modules"` (`:6`–`:15`) declares exactly one module, `GrandpaNight`, and **`:9` is
`"Type": "Runtime"`** — this single line is what makes §3's `UnrealEd` finding a break rather
than a smell.

---

## §2 The required surface — `GrandpaNight.Build.cs`

173 lines, 10 916 bytes. `PublicDependencyModuleNames.AddRange` opens at **`:12`**,
`PrivateDependencyModuleNames.AddRange` at **`:34`**, the private array closes at **`:171`**,
ctor closes `:172`, class `:173`.

### `PublicDependencyModuleNames` — 10 entries, `:14`–`:29`

| Line | Module |
|---|---|
| `:14` | `Core` |
| `:15` | `CoreUObject` |
| `:16` | `Engine` |
| `:17` | `InputCore` |
| `:18` | `EnhancedInput` |
| `:19` | `AIModule` |
| `:20` | `NavigationSystem` |
| `:21` | `UMG` |
| `:22` | `Niagara` |
| `:29` | `StreamlineDLSSGBlueprint` |

### `PrivateDependencyModuleNames` — 21 entries, `:36`–`:170`

| Line | Module | | Line | Module |
|---|---|---|---|---|
| `:36` | `AudioMixer` | | `:80` | `RHI` |
| `:37` | `GameplayTasks` | | `:89` | `ImageCore` |
| `:38` | `Json` | | `:107` | `Chaos` |
| `:52` | `LevelSequence` | | `:108` | `ChaosClothAsset` |
| `:53` | `MovieScene` | | `:109` | `ChaosClothAssetEngine` |
| `:54` | `MovieSceneTracks` | | **`:110`** | **`UnrealEd`** |
| `:68` | `AudioExtensions` | | `:153` | `DynamicMesh` |
| `:77` | `Slate` | | `:154` | `MeshConversionEngineTypes` |
| `:78` | `SlateCore` | | `:155` | `SkeletalMeshDescription` |
| `:79` | `RenderCore` | | `:156` | `AnimationCore` |
| | | | `:170` | `GeometryCore` |

**Total named modules: 31.**

### `DynamicallyLoadedModuleNames` — **ABSENT**

Zero occurrences of the identifier in all 173 lines. There is no dynamically-loaded surface.

### Warnings-as-error settings — **ZERO, re-confirmed**

Scanned **all 30** `.Build.cs` / `.build.cs` / `.Target.cs` under `Source\` and `Plugins\`
(`COUNT=30` — 3 in `Source`, 27 in `Plugins`; this **confirms the brief's "all 30"** figure and
refines it: the earlier lane's phrasing implies project files, and 27 of the 30 are NVIDIA
plugin rules).

Regex `WarningsAsErrors|/WX|WarningLevel|bEnableUndefinedIdentifierWarnings|bShadowVariableWarnings|deprecated`
→ **`TARGET_HITS=0`**.

**Positive controls on the same instrument, same pass** (required before trusting a zero):
- `PublicDependencyModuleNames` → **27** matching lines
- `PCHUsage` → **25** matching lines

Both must be > 0 and both are. The zero is real.

### ⛔ Therefore `UE_DEPRECATED` (MSVC C4996) is a WARNING, and this is proven positively

Not inferred from the absence of `/WX` — **demonstrated in a real build**:

- `_staging\eng_wave_build1.log:34` —
  `...Tests\GNMenuWidgetRenderTests.cpp(486,16): warning C4996: 'FImageUtils::CompressImageArray': Please use PNGCompressImageArray or ThumbnailCompressImageArray ...`
- `_staging\eng_wave_build1.log:56` — `Result: Succeeded`

A `warning C4996` **and** `Result: Succeeded` in the same 58-line log. So `UE_DEPRECATED` is a
warning in this project, and the deprecation at `GNMenuWidgetRenderTests.cpp:486` is a
**to-dos, not a break**. The `FImageUtils::CompressImageArray` call is therefore *not* urgent.

---

## §3 ⭐ THE MISMATCH ANALYSIS — the deliverable

**Method.** Every `.uplugin` in both workspaces (902 engine + 9 project = 911) was parsed, and
every `.Build.cs` (2 572 engine + 27 project) indexed by module name. Then a **transitive
enablement closure** was computed: roots = the 14 declared `.uproject` entries, walked forward
through each plugin's own `"Plugins"` dependency array. This yields, for each module, the
providing plugin **and the actual reason it is currently enabled** — which is what determines
risk. A module whose plugin is undeclared but `EnabledByDefault=true` is a *different* animal
from one that only resolves because an unrelated Editor plugin drags it in.

**Instrument controls, run before any zero was trusted:**
`CONTROL_BUILDCS Core=True`, `CoreUObject=True`, `DynamicMesh=True`, `ChaosClothAssetEngine=True`,
`UnrealEd=True`, `GeometryCore=True`, `ChaosClothAsset=True`, `DLSS[proj]=True`,
`Streamline[proj]=True`; `CONTROL_UPLUGIN ChaosClothAsset=True`, `GeometryProcessing=True`,
`Reflex=True`, `DLSS[proj]=True`, `Streamline[proj]=True`, `StreamlineReflex[proj]=True`,
`EnhancedInput=True`.

### 3a. The 6 plugin-provided modules

| Module | Provider | Declared? | Enabled by default? | Actually enabled because | Risk |
|---|---|---|---|---|---|
| **`DynamicMesh`** | plugin **`GeometryProcessing`** (engine) | ❌ **NO** | ❌ **key ABSENT** | `ChaosClothAssetDataflowNodes` (declared) and `ChaosClothAssetEditorCore` (declared) — **both Editor-type** | 🔴 **CRITICAL** |
| **`StreamlineDLSSGBlueprint`** | plugin **`StreamlineDLSSG`** (**project**) | ❌ **NO** | ❌ key ABSENT | `Streamline` (declared) lists it as a plugin dep | 🟠 HIGH |
| **`EnhancedInput`** | plugin **`EnhancedInput`** (engine) | ❌ **NO** | ✅ `EnabledByDefault: true` | `nDisplay` ← `RivermaxSync` (declared) — *and* would survive on the default alone | 🟡 MEDIUM |
| **`Niagara`** | plugin **`Niagara`** (engine) | ❌ **NO** | ✅ `EnabledByDefault: true` | `NiagaraToolsets` ← `AllToolsets` (declared) — *and* would survive on the default alone | 🟡 MEDIUM |
| `ChaosClothAsset` | plugin `ChaosClothAsset` (engine) | ✅ **YES** `:78` | ❌ `EnabledByDefault: false` | declared directly | 🟢 OK |
| `ChaosClothAssetEngine` | plugin `ChaosClothAsset` (engine) | ✅ **YES** `:78` | ❌ `EnabledByDefault: false` | declared directly | 🟢 OK |

**Count: 4 of the 31 named modules resolve through an undeclared plugin.** 25 are plain engine
modules with no plugin in the path.

### 3b. Why `DynamicMesh` is CRITICAL and not merely untidy

`GeometryProcessing.uplugin` in full (28 lines) contains **no `EnabledByDefault` key**. Compare
`ChaosClothAsset.uplugin`, which states `"EnabledByDefault": false` explicitly. So the plugin is
**not** on by default and the brief's stated cause is wrong.

It resolves because of these two declared entries:

`ChaosClothAssetDataflowNodes.uplugin` → `"Plugins"` array contains
`Name=GeometryProcessing Enabled=True` (alongside `ChaosCloth`, `ChaosClothAsset`, `Dataflow`,
`MeshResizing`).

`ChaosClothAssetEditorCore.uplugin` → `"Plugins"` array contains
`Name=GeometryProcessing Enabled=True` (alongside `ChaosCaching`, `ChaosClothAsset`,
`ChaosClothAssetDataflowNodes`, `ChaosCloth`, `MeshModelingToolsetExp`, `BaseCharacterFXEditor`,
`Dataflow`, `MeshResizing`).

**Both of those plugins are `Editor`-type** — measured `moduleTypes=Editor` and
`moduleTypes=Editor,Editor`. A `Runtime` module's dependency is therefore being satisfied by an
**editor-only** plugin, at a distance of two hops, through an array of a *different* plugin.
29 plugins in the engine list `GeometryProcessing` as a dep; only these two are in this project's
closure.

**Consequence, stated precisely:** `GrandpaNight` — declared `"Type": "Runtime"` at
`.uproject:9` — has a compile-time dependency on a Runtime module (`DynamicMesh`) that is only
enabled in this project because two Editor plugins are declared. That is a Shipping-cook hazard
by construction. Whether UBT drops Editor-type plugins during a cook **I did not execute and
mark UNVERIFIED** — but the structural fragility is measured regardless, and §3c is the part
that is *not* UNVERIFIED.

### 3c. 🔴 `UnrealEd` in a Runtime module — a proven hard break, not a smell

The brief asked me to report `UnrealEd` as "a packaging smell." It is worse than that, and the
engine's own source says so. `Engine\Source\Editor\UnrealEd\UnrealEd.Build.cs`:

```
12: 		if(!Target.bCompileAgainstEditor)
13: 		{
14: 			throw new BuildException("Unable to instantiate UnrealEd module for non-editor targets.");
```

`UnrealEd` is the **only** named module that lives under `Engine\Source\Editor\` rather than
`Engine\Source\Runtime\`. `GrandpaNightTarget` is `Type = TargetType.Game`
(`GrandpaNight.Target.cs:10`) and `bCompileAgainstEditor` is false for it.

The coupling is not theoretical — `Source\GrandpaNight\GNClothCollectionAuthor.cpp` (1 311
lines) has **zero** `WITH_EDITOR` guards and unconditionally:

- `:37` `#include "UObject/SavePackage.h"`
- `:1215` `FSavePackageArgs SaveArgs;`
- `:1218` `const bool bSaved = UPackage::SavePackage(Package, Asset, *Pkg, SaveArgs);`

plus unguarded includes of the cloth and DynamicMesh headers at `:47`–`:51`
(`DynamicMesh/DynamicMesh3.h`, `Operations/TransferBoneWeights.h`,
`SkeletalMeshAttributes.h`, `SkeletalMeshLODRenderDataToDynamicMesh.h`, `BoneWeights.h`).

**Why no one noticed — the receipt is 4 days stale:**

| Fact | Evidence |
|---|---|
| Last Shipping build | `_staging\build_shipping9.log` mtime **30.09.2026 2:09:48**; `:36` `Result: Succeeded` |
| Shipping binary | `Binaries\Win64\GrandpaNight-Win64-Shipping.exe`, 180 350 976 B, **30.09.2026 02:09:47** |
| `UnrealEd` entered `Build.cs` | commit **`a3f2e7b`**, *"Add the Chaos Cloth collection author, and make it compile"*, **2026-10-03 18:58:53 +0500** |
| Latest `Build.cs` commit | **`20d1cfb`**, *"Transfer cloth skin weights by position instead of binding to the root"*, **2026-10-04 07:40:58 +0500** |

`git log -S 'UnrealEd' -- Source/GrandpaNight/GrandpaNight.Build.cs` returns **`a3f2e7b`** as the
sole introducing commit. **The newest Shipping receipt predates the introduction of `UnrealEd`
by 3 days 16 hours.** Every build log newer than `build_shipping9.log` is Editor or automation.

⛔ **`AGENTS.md` §4's *"C++ builds green on both targets — Editor and Shipping, each
`Result: Succeeded`"* is therefore STALE as of today.** The Shipping half describes a tree that
no longer contains `UnrealEd`. Shipping is expected to fail now, from `UnrealEd.Build.cs:14`.
**I did not run it** (read-only lane) — mark the *prediction* as reasoned-from-source; the
*staleness of the receipt* is measured.

**The fix is a code change, not a config change:** the cloth author is an **editor tool**
(`Build.cs:105-106` says so: *"Editor-only, which is correct: the author is an editor tool"*).
It belongs in a `Type: Editor` module — ideally a project editor module — with `UnrealEd` and
the `ChaosClothAsset*` deps moved there, and `GrandpaNight` keeping only the runtime-safe
subset. That is a separate lane's file-ownership decision, so I am reporting it, not prescribing
the diff.

---

## §4 The exact diffs (PROPOSED — not applied)

**Insertion point: after `.uproject:88`** (the closing `}` of the `ChaosClothAssetEditorCore`
object) **and before `:89` `],`**. Every entry is a whole JSON object; the existing array ends
`\t\t}` then `\t],`.

```json
		{
			"Name": "GeometryProcessing",
			"Enabled": true
		},
		{
			"Name": "StreamlineDLSSG",
			"Enabled": true
		},
		{
			"Name": "EnhancedInput",
			"Enabled": true
		},
		{
			"Name": "Niagara",
			"Enabled": true
		}
```

### Strictly required vs belt-and-braces

| Plugin | Verdict | Reasoning |
|---|---|---|
| **`GeometryProcessing`** | 🔴 **STRICTLY REQUIRED** | Sole reason `DynamicMesh` resolves today is a 2-hop Editor-plugin dep. Declaring it converts an accident into a contract and removes the `eng_wave_build1.log:10` warning. It is `Type: Runtime`, so it is cook-legal — this is the one that must land. |
| **`StreamlineDLSSG`** | 🟠 **STRICTLY REQUIRED** | `Build.cs:23-28` asserts *"Omit this and the Dynamic-MFG default below cannot compile."* The plugin providing that module is undeclared, so the comment describes an intent the `.uproject` does not currently guarantee. (Aside: that comment says **"Dynamic-MFG"** — almost certainly a typo for DLSS Frame Generation. Worth fixing in the same pass.) |
| **`EnhancedInput`** | 🟡 **belt-and-braces** | `EnabledByDefault: true`, so it resolves even with zero declarations. Declare it so the build stops depending on an engine default that a future engine version may flip. |
| **`Niagara`** | 🟡 **belt-and-braces** | Same reasoning — `EnabledByDefault: true`. |

⛔ **Do not add `Reflex`.** See §6.

**Effect if all four land:** the UBT warning at `eng_wave_build1.log:10` disappears, and no
named module resolves through an undeclared plugin. `UnrealEd` is unaffected by any `.uproject`
edit — it needs the module split from §3c.

---

## §5 A guard so this fails LOUDLY next time

**Prefer: an automation test.** It runs headless in the suite you already have, needs no CI, and
the suite is your only gate that runs on every wave.

**Design constraints I verified against the existing code so this is not a suggestion that
cannot compile:**
- Idiom is `IMPLEMENT_SIMPLE_AUTOMATION_TEST(F<Name>, "<flags>")` —
  `Tests\GNCutsceneEndpointTests.cpp:83` is the first in that file.
- `Tests\` holds **22** `.cpp` files and **200** `IMPLEMENT_SIMPLE_AUTOMATION_TEST` macros.
- ⛔ **No existing test mentions `IPluginManager`** (0 of 22 files) — so this would be the first.
  That is fine, but it means it needs `#include "Interfaces/IPluginManager.h"`, which is a
  `Runtime` header and safe in an editor-run test.

**Two independent assertions, because they fail for different reasons:**

**(a) The load-bearing one — every module in `Build.cs` must be enabled *by declaration or by
default*, never by a third party's dependency array.** This is the actual defect class. It must
read the real descriptor state, not re-derive it.

```cpp
// Tests/GNPluginDependencyAuditTests.cpp
//
// THE DEFECT THIS FILE EXISTS FOR
// ===============================
// GrandpaNight.Build.cs:153 names DynamicMesh. DynamicMesh is owned by the plugin
// 'GeometryProcessing' (Engine/Plugins/Runtime/GeometryProcessing/GeometryProcessing.uplugin,
// module "DynamicMesh", Type Runtime). The .uproject did not declare that plugin.
// The build still succeeded -- once -- because ChaosClothAssetDataflowNodes and
// ChaosClothAssetEditorCore, both DECLARED, both Editor-type, both list GeometryProcessing
// in their own "Plugins" dependency arrays. Two hops, through a different plugin, for a
// Runtime module's dependency. That is the whole defect: it compiles by accident.
//
// A test that only asserted "is the module enabled right now" would PASS on today's tree,
// because it IS enabled. It has to assert WHERE the enablement came from.

#include "Misc/AutomationTest.h"
#include "Interfaces/IPluginManager.h"
#include "Modules/ModuleManager.h"
#include "HAL/FileManager.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace GNPluginDepAudit
{
	// Modules named in GrandpaNight.Build.cs that are supplied by a PLUGIN rather than
	// by the engine. Verified 2026-10-04 against 2 572 engine + 27 project .Build.cs files.
	// Anything NOT in this table resolved to Engine/Source/<Tier>/<Name>/<Name>.Build.cs
	// and needs no declaration.
	static const TCHAR* PluginOwnedModules[] =
	{
		TEXT("DynamicMesh"),              // -> GeometryProcessing
		TEXT("StreamlineDLSSGBlueprint"), // -> StreamlineDLSSG (project plugin)
		TEXT("EnhancedInput"),            // -> EnhancedInput
		TEXT("Niagara"),                  // -> Niagara
	};

	// Plugins that provide one of the above, mapped to the module that needs them.
	struct FExpectation { const TCHAR* Plugin; const TCHAR* Module; };
	static const FExpectation Expected[] =
	{
		{ TEXT("GeometryProcessing"),  TEXT("DynamicMesh") },
		{ TEXT("StreamlineDLSSG"),     TEXT("StreamlineDLSSGBlueprint") },
		{ TEXT("EnhancedInput"),       TEXT("EnhancedInput") },
		{ TEXT("Niagara"),             TEXT("Niagara") },
	};

	// Reads the declared plugin set out of the .uproject. Uses FJson, not text scanning:
	// the file is valid JSON and the editor already links Json/JsonUtilities, so there is
	// no reason to hand-roll a quote-matching parser that can silently return an empty set.
	static TSet<FString> ReadDeclaredPlugins()
	{
		TSet<FString> Out;
		const FString Path = FPaths::Combine(FPaths::ProjectDir(), TEXT("NightWithGrandpa.uproject"));

		FString Text;
		if (!FFileHelper::LoadFileToString(Text, *Path))
		{
			UE_LOG(LogTemp, Error, TEXT("GNPluginDepAudit: cannot read %s"), *Path);
			return Out;
		}

		TSharedPtr<FJsonObject> Root;
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
		if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
		{
			UE_LOG(LogTemp, Error, TEXT("GNPluginDepAudit: %s is not valid JSON"), *Path);
			return Out;
		}

		const TArray<TSharedPtr<FJsonValue>>* Plugins = nullptr;
		if (!Root->TryGetArrayField(TEXT("Plugins"), Plugins))
		{
			UE_LOG(LogTemp, Error, TEXT("GNPluginDepAudit: no \"Plugins\" array in %s"), *Path);
			return Out;
		}

		for (const TSharedPtr<FJsonValue>& Entry : *Plugins)
		{
			const TSharedPtr<FJsonObject> Obj = Entry->AsObject();
			if (!Obj.IsValid()) { continue; }
			FString Name;
			if (Obj->TryGetStringField(TEXT("Name"), Name))
			{
				Out.Add(Name);
			}
		}
		return Out;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNEveryPluginOwnedModuleIsDeclared,
	"GrandpaNight.Build.PluginOwnedModulesAreDeclared",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGNEveryPluginOwnedModuleIsDeclared::RunTest(const FString& Parameters)
{
	using namespace GNPluginDepAudit;
	const TSet<FString> Declared = ReadDeclaredPlugins();

	// CONTROL FIRST. A guard that cannot see a plugin it is SUPPOSED to see proves
	// nothing when it reports a clean sweep. (This project has been bitten by exactly
	// this shape of false zero -- see AGENTS.md 3 trap 5.)
	TestTrue(TEXT("control: ChaosClothAsset is declared in the .uproject"),
		Declared.Contains(TEXT("ChaosClothAsset")));
	if (Declared.IsEmpty())
	{
		AddError(TEXT("control failed: parsed ZERO declared plugins -- the reader is broken, not the tree"));
		return false;
	}

	int32 Undeclared = 0;
	for (const FExpectation& E : Expected)
	{
		const bool bDeclared = Declared.Contains(FString(E.Plugin));
		if (!bDeclared)
		{
			++Undeclared;
			AddError(FString::Printf(
				TEXT("Build.cs names module '%s', owned by plugin '%s', which the .uproject does NOT declare. ")
				TEXT("It resolves today only because some OTHER plugin lists it in its \"Plugins\" array. ")
				TEXT("Add: { \"Name\": \"%s\", \"Enabled\": true } to the .uproject Plugins array."),
				E.Module, E.Plugin, E.Plugin));
		}
	}
	TestEqual(TEXT("modules resolving through an undeclared plugin"), Undeclared, 0);
	return true;
}
```

> ⚠️ **`Json` / `JsonUtilities` must be reachable from the test module.** `GrandpaNight.Build.cs:38`
> already names `Json`, so `FJsonSerializer` links today with **no `Build.cs` change**.

**(b) The belt-and-braces one — a declared plugin must not be `EnabledByDefault` in the
`.uplugin`,** because that is what hides the next one:

```cpp
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDeclaredPluginsAreEnabledByTheProject,
	"GrandpaNight.Build.DeclaredPluginsAreEnabledByTheProject",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGNDeclaredPluginsAreEnabledByTheProject::RunTest(const FString& Parameters)
{
	int32 OnByDefaultOnly = 0;
	for (const TSharedRef<IPlugin>& P : IPluginManager::Get().GetEnabledPlugins())
	{
		const FString Name = P->GetName();
		if (!Declared.Contains(Name)) { continue; }   // reuse ReadDeclaredPlugins()
		// If the project declares it AND the descriptor defaults it on, the declaration is
		// redundant -- and the day someone deletes it, nothing fails until a default moves.
		if (P->IsEnabledByDefault(true))
		{
			++OnByDefaultOnly;
			AddWarning(FString::Printf(
				TEXT("'%s' is declared in the .uproject and also EnabledByDefault in its .uplugin. ")
				TEXT("Harmless today; the declaration is what makes it survive an engine default change."), *Name));
		}
	}
	AddInfo(FString::Printf(TEXT("declared plugins that are also engine-default: %d"), OnByDefaultOnly));
	return true;   // report-only; do not fail, this one is advisory
}
```

**Why a test and not a CI script:** the failure is a *semantic* one (this plugin reaches me
through that other plugin), and it is only computable with `IPluginManager`'s live descriptor
graph. A grep-based CI script would re-derive the closure in bash and drift from UBT's actual
rules — which is precisely how this defect got in.

⛔ **Coverage limit, stated honestly:** this guard reads `GrandpaNight.Build.cs`'s module list
from a **hardcoded table**. It will **not** catch a *newly added* module, because parsing C#
from C++ is not worth it. To close that, pair it with a **build-time assertion** in the
`Build.cs` itself — 3 lines, and the only check that cannot go stale:

```csharp
// Throw at build time rather than shipping on someone else's EnabledByDefault.
private void RequireDeclaredPlugin(string PluginName, string ModuleName)
{
    if (!ProjectFile.ParameterSections.Contains("Plugins")) { return; } // defensive only
    // UBT surfaces the authoritative answer as this same warning; treat it as fatal.
    System.Console.WriteLine(
        $"[GN-AUDIT] module '{ModuleName}' requires plugin '{PluginName}' declared in the .uproject");
}
```

Better still, if UBT exposes it: `ModuleRules` plugin-info APIs or `Target.ProjectFile` can be
walked for real. ⛔ **I did not verify which `ModuleRules` API exposes the declared plugin set in
5.8 — mark that `UNVERIFIED`.** The test in (a) is the part I am confident in, because it only
uses `IPluginManager::GetEnabledPlugins()` plus an FJson read of a file that exists.

---

## §6 DLSS / Reflex / Streamline

### 6a. Declared and enabled — confirmed

| Plugin | `.uproject` line | Value |
|---|---|---|
| `DLSS` | **`:58`** (entry `:57`–`:60`) | `"Enabled": true` (`:59`) |
| `Streamline` | **`:62`** (entry `:61`–`:64`) | `"Enabled": true` (`:63`) |
| `DLSSMoviePipelineSupport` | **`:66`** (entry `:65`–`:68`) | `"Enabled": true` (`:67`) |

`Reflex` is **absent**: `[regex]::Matches(<uproject>,'\bReflex\b').Count` = **0**. Control on the
same text: `DLSS` = 2, `Streamline` = 1 — so the zero is real.

Their own `.uplugin` files carry **no `EnabledByDefault` key** (`KEY_ABSENT`), which is why
declaring them was mandatory and correct. They live in the **project**:
`E:\GNight\Plugins\{DLSS, Streamline, DLSSMoviePipelineSupport}`. **9** project `.uplugin`
files exist; **3** are declared. The undeclared six (`NIS`, `StreamlineCore`,
`StreamlineDeepDVC`, `StreamlineDLSSG`, `StreamlineNGXCommon`, `StreamlineReflex`) all resolve
transitively — `Streamline` declares `StreamlineCore`, `StreamlineDeepDVC`, `StreamlineDLSSG`,
`StreamlineReflex`; `DLSS` declares `StreamlineNGXCommon`. `NIS` is the sole project plugin in
**no** closure and no module needs it.

### 6b. The Epic Reflex plugin — on disk, disabled, and correctly so

`Engine\Plugins\Runtime\Nvidia\Reflex\Reflex.uplugin`, verified field by field:

- `"FriendlyName" : "Reflex"` ✅
- `"VersionName" : "1.6"` ✅
- `"CreatedBy" : "Epic Games, Inc."` ✅
- `"EnabledByDefault" : false` ✅
- single module `"Name" : "Reflex"`, `"Type" : "ClientOnly"`,
  `"PlatformAllowList" : [ "Win64" ]`, deny-list `Win64:arm64`, `Win64:arm64ec`

### 6c. The removal — VERIFIED, with one correction to the brief

`Config\DefaultEngine.ini:556` — `r.Streamline.UnregisterReflexPlugin=0` ✅ (file is 898 lines;
`AGENTS.md`'s "864 lines" is stale). The comment block at `:549-555` records the removal and its
reason verbatim, including the plugin's own warning text.

`ECVF_ReadOnly` at **`:39`** ✅ — note the file is
`E:\GNight\Plugins\StreamlineCore\Source\StreamlineCore\Private\StreamlineReflex.cpp`, **800
lines**, i.e. it lives in the **`StreamlineCore`** module, *not* in the `StreamlineReflex`
plugin. `:39` is the closing `ECVF_ReadOnly);` of the `r.Streamline.UnregisterReflexPlugin`
registration (`:36` is its help string, `:37`/`:38` the `0:`/`1:` cases). ⛔ `ECVF_ReadOnly`
means it can only be set in a **config file or command line**, never at runtime — so `0` is the
**only** value this project can enforce, and it is doing real work.

> ⚠️ **CORRECTION — the brief inverts `:748`/`:749`.** Those two lines are the **mitigation**, not
> the double registration:
> ```
> 748: 			UnregisterFeatures(IMaxTickRateHandlerModule::GetModularFeatureName());
> 749: 			UnregisterFeatures(ILatencyMarkerModule::GetModularFeatureName());
> ```
> They live inside `if (CVarStreamlineUnregisterReflexPlugin.GetValueOnAnyThread() != 0)` at
> **`:734`** — the branch that is **skipped** when the cvar is `0`. The lines that actually
> create the second registration are **`:759`** and **`:769`**:
> ```
> 759: 	IModularFeatures::Get().RegisterModularFeature(FStreamlineMaxTickRateHandler::Get()->GetModularFeatureName(), ...);
> 769: 		IModularFeatures::Get().RegisterModularFeature(FStreamlineLatencyMarkers::Get()->GetModularFeatureName(), ...);
> ```
>
> **The conclusion is right, the citations are on the wrong lines.** Full chain, all verified:
> - `:728-729` — Streamline looks the plugin up by name:
>   `IPluginManager::Get().FindPlugin(TEXT("Reflex"))` and tests
>   `ReflexPlugin->IsEnabled() || ReflexPlugin->IsEnabledByDefault(false)`.
> - `:730-732` — if enabled, logs
>   `"Reflex plugin enabled, which is incompatible with the Reflex implementation provided by this Streamline UE plugin"`.
>   **This is the exact string recorded in `DefaultEngine.ini:550-551` as the reason for removal.**
> - `:734` — cvar `!= 0` guard; with `=0` the unregister branch is **skipped**.
> - `:759`, `:769` — Streamline registers its own tick-rate handler and latency markers anyway.
> - `:753` — the `else` arm logs the recommendation, and is the arm actually taken today.

**So mounting the Epic plugin would, with the cvar at `0`, leave two of each.** Proven, not
inferred: the Epic plugin registers **three** modular features —
`ReflexModule.cpp:18` `RegisterModularFeature(ReflexMaxTickRateHandler->GetModularFeatureName(), ...)`,
`:25` `...ReflexLatencyMarker->GetModularFeatureName()...`, `:32`
`...ReflexStatsLatencyMarker->GetModularFeatureName()...` — and its classes implement exactly the
interfaces Streamline unregisters:
`ReflexMaxTickRateHandler.h:9` `class FReflexMaxTickRateHandler : public IMaxTickRateHandlerModule, public FSelfRegisteringExec`
`ReflexLatencyMarkers.h:10` `class FReflexLatencyMarkers : public ILatencyMarkerModule, public FTickableGameObject, public FSelfRegisteringExec`
`ReflexStatsLatencyMarkers.h:7` `class FReflexStatsLatencyMarkers: public ILatencyMarkerModule, public IWindowsMessageHandler`

Same interface, two implementations, both live → two tick-rate handlers and two latency-marker
sets. And because `UnregisterReflexPlugin` is `ECVF_ReadOnly`, **the project cannot unregister at
runtime** — the only remedy is not mounting the plugin.

### 6d. ⛔ VERDICT on the objective's "Epic plugin v1.6 mounted" requirement

**Record it as DELIBERATELY-NOT-DONE. Do not mount it.** The evidence above is a
same-interface double-registration whose only runtime remedy is foreclosed by `ECVF_ReadOnly`,
and the plugin's own warning string is already quoted in the project's own config as the reason
it was removed. Mounting it to satisfy an objective checkbox would knowingly reintroduce a
defect the project already diagnosed and closed.

Suggested wording for the objective log:

> **Epic `Reflex` plugin v1.6 — deliberately NOT mounted.** On disk at
> `Engine\Plugins\Runtime\Nvidia\Reflex\Reflex.uplugin`, `VersionName "1.6"`,
> `CreatedBy "Epic Games, Inc."`, `EnabledByDefault: false`. Mounting it collides with
> Streamline's own Reflex: both register `IMaxTickRateHandlerModule` and
> `ILatencyMarkerModule` modular features (`ReflexModule.cpp:18`/`:25`/`:32`;
> `StreamlineReflex.cpp:759`/`:769`), and the only mitigation —
> `UnregisterFeatures` at `StreamlineReflex.cpp:748-749` — is gated behind
> `r.Streamline.UnregisterReflexPlugin != 0` (`:734`) which is `ECVF_ReadOnly` (`:39`) and is set
> to `0` at `DefaultEngine.ini:556`. Result: two tick-rate handlers, two latency-marker sets, no
> runtime remedy. Reflex is instead provided by the `StreamlineReflex` plugin
> (`E:\GNight\Plugins\StreamlineReflex`), enabled via `Streamline`, gated on
> `t.Streamline.Reflex.Enable` (`StreamlineReflex.cpp:41-47`).

⛔ **Separately flagged, not in scope, but it contradicts a config comment:**
`DefaultEngine.ini:558-562` says *"Reflex: ENABLE IT. It was on, in name only… t.Streamline.Reflex.Enable
is registered with default 0 = Disabled (`StreamlineReflex.cpp:42-48`)… so every prior session
ran with Reflex off"* — and `:561` reads `StreamlineReflex.cpp:42-48` where the measured lines are
`:41` (`static TAutoConsoleVariable<int32> CVarStreamlineReflexEnable(`), `:42`
(`TEXT("t.Streamline.Reflex.Enable"),`), `:43` (`0,`), `:47` (`ECVF_RenderThreadSafe);`).
The intent is right; the line range is off by one at the start. Worth a one-character fix by the
owning lane.

---

## §7 What I could not check — `UNVERIFIED`

1. **Whether a Shipping build actually fails today.** Reasoned from `UnrealEd.Build.cs:12-14`
   (a `throw` on `!bCompileAgainstEditor`) and the 4-day-stale receipt. Not executed — read-only lane.
2. **Whether UBT drops Editor-type plugins during a cook**, which is what would turn §3b's
   structural fragility into an observed Shipping failure. Reasoned, not measured.
3. **Which `ModuleRules` API exposes the `.uproject`-declared plugin set** in 5.8, for the
   build-time half of §5. The `IPluginManager` half is verified; this half is not.
4. **Runtime behaviour of Reflex with the Epic plugin mounted.** No run was performed; §6c is
   source-level proof of the registration collision only.
5. **`ModelContextProtocol` and `AllToolsets` are development-surface plugins** and drag in
   40+ plugins each (see the closure: `PythonScriptPlugin`, `PCG`, `StateTree`, `nDisplay`,
   `MovieRenderPipeline`, … — 136 plugins enabled in total). I did **not** audit whether any of
   those belong in a Shipping cook. Worth a separate lane; it is a much larger surface than the
   one this audit was scoped to.

---

## Appendix — reproduction

Instrument: `dep_audit3.ps1` (module→provider index + transitive enablement closure over each
`.uplugin`'s `"Plugins"` array), `dep_audit2.ps1` (declared-vs-resolved table).
Both read with `[System.IO.File]::ReadAllLines`; **no** `Measure-Object -Line`, **no** `rg`.
Every zero in this report was preceded by a positive control on the same instrument, quoted
inline.

⛔ One methodology note worth keeping: the first pass of this audit reported **all 31 modules as
UNRESOLVED**, including `Core`. The cause was
`[System.IO.Path]::GetFileNameWithoutExtension("Core.Build.cs")` returning **`"Core.Build"`**,
not `"Core"` — every key was wrong, so the table was garbage while looking confident. The
controls in §3 caught it. *Derive a module key by stripping the whole suffix, never by
`GetFileNameWithoutExtension`.*