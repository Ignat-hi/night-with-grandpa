# w99 — UE 5.9 Preview 2 install and build-environment verification

Date: 2026-12-06 · Lane: W99 engine verify (read-only) · Host: Windows 11, PowerShell 5.1 via Git Bash
Scope: E:\fortnite\UE_5.9 · Project: E:\GNight · Method: read-only PowerShell; no builds, no editor launches.

## Verdict

| # | Item | Verdict |
|---|---|---|
| 1 | Editor binaries | **PASS** — both real PE launchers, version `++UE5+Release-5.9-CL-60738873` |
| 2 | Build chain (UBT, bundled dotnet, UBA) | **PASS** — UBT dll + bundled SDK 10.0.203 run; UBA binaries present and were used |
| 3 | Cooking / packaging | **PASS** — UnrealPak, AutomationTool, InstalledBuild marker |
| 4 | Toolchain (MSVC / Windows SDK) | **PASS** — 14.44.35207 and 10.0.26100.0 both on disk |
| 5 | Engine source headers | **PASS**, with one relocation (ChaosClothAsset moved out of `Experimental\`) |
| 6 | Stale 5.8 references in `Intermediate` | **None found**; `Intermediate\ProjectFiles` does not exist |
| 7 | Disk figures | `Binaries` empty; `Intermediate` 3.78 GiB, regenerable; E: 13.0 GB free |

## 1. Editor binaries — PASS

| File | Size (B) | Last write | Proof |
|---|---|---|---|
| `E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe` | 546 232 | 26.11.2026 1:11:21 | MZ + PE headers valid; VersionInfo ProductName `UnrealEditor`, FileVersion `++UE5+Release-5.9-CL-60738873`; SHA256 `df5780e0e8a4427e3e4ed08fb63c1808d0b4b870148fd49766d6882bde05d6fa` |
| `E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe` | 546 232 | 26.11.2026 1:10:57 | same checks; distinct hash `af34d636b6a0cbcb91d0f826b56d28c51b3b6e9ebe6ed18546df52bc40fee511` |

Companion payload present: `UnrealEditor-Core.dll` 23 544 248 B, 26.11.2026 1:10:59. The small exe size is the
normal UE5 bootstrap; the code is in the DLLs. `Engine\Build\Build.version` reads 5.9.0 / CL 60738873 /
`++UE5+Release-5.9` / `IsPromotedBuild: 1`, as briefed.

## 2. Build chain — PASS

| Piece | Path | Size / result |
|---|---|---|
| Build.bat | `E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat` | 3 353 B, 26.11.2026 1:12:58; Epic © header, forwards args to UBT |
| RunUAT.bat | `E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat` | 4 937 B, 26.11.2026 1:12:58 |
| UBT | `E:\fortnite\UE_5.9\Engine\Binaries\DotNET\UnrealBuildTool\UnrealBuildTool.dll` | 3 348 920 B, 26.11.2026 1:08:24 (+ `.runtimeconfig.json` 748 B, `.deps.json` 57 365 B) |
| Bundled dotnet | `E:\fortnite\UE_5.9\Engine\Binaries\ThirdParty\DotNet\10.0\win-x64\dotnet.exe` | 178 400 B, 26.11.2026 1:08:42 |
| `dotnet --list-sdks` | bundled runtime | `10.0.203 [...\ThirdParty\DotNet\10.0\win-x64\sdk]`; runtimes 10.0.7 (NETCore / AspNetCore / WindowsDesktop) |
| UBA | `E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealBuildAccelerator\` | `UbaAgent.exe` 2 525 072 · `UbaCli.exe` 2 653 072 · `UbaCacheService.exe` 1 821 072 · `UbaHost.dll` 2 435 984 · `UbaDetours.dll` 1 332 624 · `UbaObjTool.exe` 876 944 · `UbaTest.exe` / `UbaTestApp.exe` / `UbaVisualizer.exe`, all 26.11.2026 1:10:53 |

The build log confirms the chain actually ran: `_staging\b59_editor.log:1` `Using bundled DotNet SDK version:
10.0 win-x64`, `:2` `Running UnrealBuildTool: dotnet "..\..\Engine\Binaries\DotNET\UnrealBuildTool\
UnrealBuildTool.dll" GrandpaNightEditor Win64 Development ...`, `:9` `UbaServer - Listening on 0.0.0.0:1345`,
tail `Total time in Unreal Build Accelerator local executor: 4607.58 seconds`.

## 3. Cooking / packaging — PASS

| Piece | Path | Size / result |
|---|---|---|
| UnrealPak | `E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealPak.exe` | 160 184 B, 26.11.2026 1:12:52 |
| AutomationTool | `E:\fortnite\UE_5.9\Engine\Binaries\DotNET\AutomationTool\AutomationTool.dll` | 34 232 B, 26.11.2026 1:06:26; 86 files in the folder |
| Automation scripts | `...\AutomationTool\AutomationScripts` | 16 entries |
| Install marker | `E:\fortnite\UE_5.9\Engine\Build\InstalledBuild.txt` | 6 B, content `UE_5.9` |

`SourceDistribution.txt` is absent — consistent with an installed build.

## 4. Toolchain — PASS

| Piece | Path | Result |
|---|---|---|
| Visual Studio 2022 Community | `C:\Program Files\Microsoft Visual Studio\2022\Community` | exists |
| MSVC toolset | `...\VC\Tools\MSVC\14.44.35207` | present (13.09.2026); `cl.exe` 677 736 B, 11.11.2026 0:05:55 |
| Windows SDK | `C:\Program Files (x86)\Windows Kits\10\Include\10.0.26100.0` | present; `um\Windows.h` 7 511 B, 12.09.2026 21:02:48. `10.0.22621.0` also installed |

Both SDK and MSVC are what the compile line in the build tree uses (`.rsp`: `/external:I ".../MSVC/
14.44.35207/INCLUDE"`, `.../10.0.26100.0/um|ucrt|shared|winrt`).

### State of the last build attempt (context, not an item verdict)

`_staging\b59_editor.log` is 525 lines and ends `Result: Failed (OtherCompilationError)` — the only `Result:`
line in the file. 18 diagnostics: 6 × `error C2338` at `Engine\Source\Runtime\Core\Public\String\
FormatStringSanErrors.inl(41,1)` and 12 × `error C7595` (`TCheckedFormatStringPrivate … call to immediate
function is not a constant expression`), in:

- `E:\GNight\Plugins\StreamlineCore\Source\StreamlineBlueprint\Public\StreamlineLibrary.h:169,203`
- `E:\GNight\Plugins\DLSS\Source\DLSSBlueprint\Private\DLSSLibrary.cpp:224,727`
- `E:\GNight\Plugins\NIS\Source\NISBlueprint\Private\NISLibrary.cpp:176`
- `E:\GNight\Source\GrandpaNight\Tests\GNFearToolsTests.cpp:1663`, `GNLoadingScreenTests.cpp:1643`, `GNModuleBoundaryTests.cpp:467`, `GNNThreatCollisionTests.cpp:1749`

This is UE 5.9's stricter `FormatStringSan` rejecting non-constant format strings / non-integral `%d` args. It
is the current migration blocker; no engine-side defect is implied.

## 5. Engine source headers — PASS (one relocation)

| Header | Result |
|---|---|
| `Engine\Source\Runtime\Core\Public\String\FormatStringSanErrors.inl` | 4 893 B, 26.11.2026 1:31:57 |
| `Engine\Source\Runtime\NavigationSystem\Public\NavigationSystem.h` | 83 229 B, 26.11.2026 1:32:02 (the UE5 module location) |
| `Engine\Runtime\Engine\Classes\AI\NavigationSystem.h` (pre-UE5 path) | absent, as expected |
| `Engine\Source\Runtime\Core\Public\CoreMinimal.h` | 5 289 B |
| `Engine\Source\Runtime\CoreUObject\Public\UObject\Object.h` | 84 814 B |

**ChaosClothAsset relocated.** `Engine\Plugins\Experimental\ChaosClothAsset` **does not exist**. The plugin is
now `E:\fortnite\UE_5.9\Engine\Plugins\ChaosClothAsset\`, split into modules `ChaosClothAsset`,
`ChaosClothAssetEngine`, `ChaosClothAssetTools`. `UChaosClothAsset` is declared at
`...\Source\ChaosClothAssetEngine\Public\ChaosClothAsset\ClothAsset.h:41` (public headers `ClothAsset.h`,
`ClothAssetBase.h`, `ClothComponent.h`, `ClothSimulationProxy.h`, collection headers, etc.). There is no file
named `ChaosClothAsset.h` any more.

The project is already aligned with this: `Source\GrandpaNight\GNClothCollectionAuthor.cpp:33` and
`Tests\GNClothAssetTests.cpp:100` include `"ChaosClothAsset/ClothAsset.h"`, and `GrandpaNight.Build.cs:153-172`
names modules `ChaosClothAsset` / `ChaosClothAssetEngine` with the non-Experimental plugin path in its comments.

## 6. Stale-reference audit of `Intermediate` — none found

- `E:\GNight\Intermediate\ProjectFiles`: **does not exist** (`Test-Path` false).
- `E:\GNight\Intermediate` contains only `Build`. `Build` = 184 files, all timestamped **30.11.2026
  19:13:40 – 20:11:06**, i.e. after the engine files (26.11.2026). Nothing predates the 5.9 install.
- There are **no text makefiles**. UE 5.x uses a binary makefile:
  `Intermediate\Build\Win64\x64\GrandpaNightEditor\Development\Makefile.bin`, 6 826 581 B, 30.11.2026
  19:13:51, created by the 5.9 run (`b59_editor.log:7` `Creating makefile for GrandpaNightEditor (no existing
  makefile)`).
- BuildRules: `Intermediate\Build\BuildRules\NightWithGrandpaModuleRules.dll` 19 456 B, 30.11.2026 19:13:44;
  its manifest `NightWithGrandpaModuleRulesManifest.json` records `"EngineVersion": "5.9.0"` and 30 source
  `Build.cs`/`Target.cs` paths under `E:\GNight`.
- Text scan (161 files: .h .cpp .rsp .json .sarif .deps .uhtmanifest .uhtpath .uhtsettings .uhttimestamps):

| Pattern | Files |
|---|---|
| `UE_5.8` | 0 |
| `C:\Users\Ignat\UE5.8` | 0 |
| `UE5.8` | 1 |
| `UE_5.9` | 19 |
| regex `5\.8` | 24 matches in 7 files |

- The single `UE5.8` hit is not build configuration: it is an authored doc comment copied by UHT into
  `Intermediate\Build\Win64\UnrealEditor\Inc\GrandpaNight\UHT\GNCutsceneEndpoint.gen.cpp` — the text
  `measured 2026-10-26 in C:\Users\Ignat\UE5.8`. Its origin is
  `E:\GNight\Source\GrandpaNight\GNCutsceneEndpoint.h:108` (a second historical citation at
  `GNLoadingScreen.h:52`). Both are documentation provenance, not include/link paths. Reporting only; no edit
  made.
- The `5.8` regex hits are likewise doc/comment strings inside generated `.gen.cpp` JSON blocks.
- Binary scans: `SourceFileCache.bin` contains `UE_5.9` (and not `UE5.8`); `ActionHistory.bin` and
  `NightWithGrandpaModuleRules.dll` contain neither.
- The 19 files carrying `UE_5.9` are exactly the UHT manifest (`"RootLocalPath": "E:\\fortnite\\UE_5.9"`),
  `TargetMetadata.json`, module `dep.json`s and the corresponding `.sarif`s — i.e. the tree was generated
  against the 5.9 engine, not 5.8.

**Recommendation.** UBT rewrites `Makefile.bin`, `.rsp`, `.dep.json` and the BuildRules manifest from the
current engine, so there is nothing to hand-clean for 5.8 staleness — there is none. Separately, this tree is
the residue of a **failed** 5.9 build and is 3.78 GiB; deleting `Intermediate\Build` is safe and fully
regenerable (cost: a full recompile, the last UBA run took 4607.58 s). All current objects postdate the engine
swap, so they are not cross-engine contaminated; keeping them is safe, deleting them buys the space.

## 7. Disk figures

| Path | Files | Size |
|---|---|---|
| `E:\GNight\Binaries` | **0** | 0 B — only an empty `Win64` directory (30.11.2026 19:13:52) |
| `E:\GNight\Intermediate` | 184 | **4 053 309 373 B = 3 865.5 MiB (3.78 GiB)** |

Intermediate breakdown (MiB):

| Subtree | Size |
|---|---|
| `Win64\x64\GrandpaNightEditor\Development\UnrealEd` (one shared PCH 2 617 114 624 B + obj) | 2 689.0 |
| `...\Development\CoreUObject` (PCH 565 641 216 B + obj) | 579.6 |
| `...\Development\Core` (PCH 415 694 848 B + obj) | 421.1 |
| `Win64\x64\UnrealEditor\Development\GrandpaNight` (module objs + UHT) | 156.6 |
| `Win64\UnrealEditor\Inc\GrandpaNight\UHT` | 2.9 |
| Build root caches (`SourceFileCache.bin`, `XmlConfigCache.bin`, `ActionHistory.bin`) | 5.9 |
| `Win64\GrandpaNightEditor` (uhtmanifest etc.) | 2.7 |

Free space measured: **E: 13.0 GB free** (434 GB used), **C: 74.6 GB free** (879.2 GB used).

Note: the empty `Binaries` is a fact of the tree, not proof the build never linked anything — the log shows
plugin DLL link steps `[112/166]`–`[137/166]` and then failed compiling `Module.GrandpaNight.7/8/9.cpp`, so the
run never reached the final project-module link. Whether `Binaries` was cleared afterwards is `UNVERIFIED`.

## UNVERIFIED

- Editor launch and PIE (lane forbids launching; binaries were checked as files only).
- Any successful build; the only log present ends `Result: Failed (OtherCompilationError)`.
- UBA / cook / pak functionality beyond file presence and the log's own use of UBA.
- Shipping target and any packaging run.
- Whether `Binaries` was emptied by a later cleanup or the link outputs went elsewhere.
