# BETA0 RECEIPT — first packaged build of Night with Grandpa

**Date:** 2026-10-23 · **extended:** 2026-10-24, 10-25, **10-26** · **Lane:** beta packaging (single
engine lane, no editor held)
**Status:** **BETA0 VERIFIED, with two named unknowns — and one that was an unknown in the first pass
and is now a named, fixed defect.** The archive boots, the front end leaves on `Играть`, the night runs
360 s with input, `Esc` returns the pause page and its first row resumes it, subtitles and voice render
on the **Shipping** build, and the 12 music cues play. Every number below was re-derived rather than
carried forward. Still unknown: nobody has **heard** the audio, and the CS_03 dawn shot has **no camera
cut** (decision 3). Missing subtitles are no longer an unknown: they were a packaged-cook defect, named
and fixed in 6.9.1 — the event payload is `WITH_EDITORONLY_DATA`, so a cook stripped every string. Each
claim names the file or command it came from.

---

## 0. Why this receipt exists

`RunUAT BuildCookRun` has never been run in this project. Before today the only Shipping artifact
was a stale executable (`Binaries/Win64/GrandpaNight-Win64-Shipping.exe`, 06.10, 180,814,336 B)
that predated the October cloth, tower and lamp work. The beta deliverable is a *packaged*,
launchable build, verified from a fresh process.

---

## 1. First packaging attempt — and the defect it found

Command (the project's first ever):

```
RunUAT.bat BuildCookRun -project=E:\GNight\NightWithGrandpa.uproject -noP4 -platform=Win64
  -clientconfig=Shipping -build -cook -stage -pak -archive
  -archivedirectory=E:\GNight\_ship\Beta0
  -map=/Game/GrandpaNight/Maps/L_ParkNight+/Game/GrandpaNight/Maps/L_FactoryNight
      +/Game/GrandpaNight/Maps/L_TowerNight+/Game/GrandpaNight/Maps/L_HomeDawn
  -unattended -utf8output -nocompileeditor
```

Log: `_staging/w45_buildcookrun_beta0.log`. Result:

```
E:\GNight\Source\GrandpaNight\GrandpaNightGameMode.cpp(507,3): error C2039: 'GetActorLabel': is not a member of 'APlayerStart'
E:\GNight\Source\GrandpaNight\GrandpaNightGameMode.cpp(556,2): error C2039: 'GetActorLabel': is not a member of 'APlayerStart'
E:\GNight\Source\GrandpaNight\GNClothCollectionAuthor.cpp(4402,49): error C2039: 'GetImportedModel': is not a member of 'USkeletalMesh'
...
Result: Failed (OtherCompilationError)
```

**The Shipping configuration did not compile at HEAD.** The Development/editor build did, because
`AActor::GetActorLabel()` and `USkeletalMesh::GetImportedModel()` are `WITH_EDITOR` /
`WITH_EDITORONLY_DATA` only. The commit that introduced the first pair says so in its own subject
(`1d51631 … "both shipped uncompiled"`), and the second pair arrived with the M4 cloth lane
(`6d43e68`). This is exactly the class of defect packaging exists to surface: an editor-green tree
with no shippable target.

## 2. The fix

| File | Change | Why this shape |
|---|---|---|
| `Source/GrandpaNight/GrandpaNightGameMode.cpp` | new file-local `GNSpawnLabel(const AActor*)`: returns `GetActorLabel()` under `#if WITH_EDITOR`, `GetName()` otherwise; both call sites (`:507`, `:556`) now use it | the spawn diagnostic is worth keeping in a shipped night; the fallback is the actor's own name, not an empty string |
| `Source/GrandpaNight/GNClothCollectionAuthor.cpp` | the per-section table block in `CensusClothBinding` is wrapped in `#if WITH_EDITOR … #else … #endif` | `GetImportedModel()` / `FSkeletalMeshModel` / `FSkeletalMeshLODModel` / `FSkelMeshSection` are editor-only data. In Shipping the census records `lod_models = -1` (not `0`, which is a real answer) and still passes with the reason attached, because every other number in that census is runtime-readable |

## 3. Shipping build after the fix

```
Build.bat GrandpaNight Win64 Shipping -project=E:\GNight\NightWithGrandpa.uproject -waitmutex
…
[5/6] Link [x64] GrandpaNight-Win64-Shipping.exe
Result: Succeeded
Total execution time: 42.26 seconds
```

Log `_staging/w45_shipping_build.log`. Artifact:

```
GrandpaNight-Win64-Shipping.exe   180,857,344 B   23.10.2026 14:33:06
SHA256 AE3DCBE4A59CE95287DFA1AA7752500C78ECE333EAE71CCBAF685E88A783C098
```

(The 06.10 exe was 180,814,336 B; the delta is the two fixes plus the October source work.)

## 4. Packaging attempts

| # | Log | Outcome |
|---|---|---|
| 1 | `_staging/w45_buildcookrun_beta0.log` | **Shipping did not compile** (§1). Dead after 51 s. |
| 2 | `_staging/w45_buildcookrun_beta0b.log` | Compile fixed; cooked **806 of 813** packages, built all three shader libraries, then **failed at finalisation on one stale config key** (§4.1). 3 h 21 m. |
| 3 | `_staging/w45_buildcookrun_beta0c.log` | Config fixed; cook **green in 41.5 s** (`Success - 0 error(s), 0 warning(s)`, 813/813 packages, 100 % DDC hit) — then **staging failed on a Zen readiness probe** (4.3). |
| 4 | `_staging/w45_buildcookrun_beta0d.log` | Zen probe fixed by correcting the child environment (4.3). |

### 4.1 The config key that aborted a 3-hour cook

`Config/DefaultEngine.ini:659` read `DefaultOcclusionCheckInterval=0.050000`. The cook log says,
twice — once when it happened, once in the summary (`_staging/w45_buildcookrun_beta0b.log:160` and
`:9707`):

```
LogObj: Error: LoadConfig (/Script/Engine.Default__AudioSettings): import failed for DefaultOcclusionCheckInterval in: 0.050000
LogInit: Display: Failure - 1 error(s), 0 warning(s)
```

The property is **`FPerPlatformFloat`, not `float`** (`AudioSettings.h:187`; the member is `Default`,
`PerPlatformProperties.h:233-234`), so a bare scalar cannot import. The commandlet counts that error
and exits 1, which UAT reports as `Cook failed. … AutomationTool exiting with ExitCode=25
(Error_UnknownCookFailure)` — **after every package had already been cooked**. So the failure lands
at the finish line wearing the costume of a packaging fault, and the only evidence is one line in a
log 9 700 lines deep.

Fixed to `DefaultOcclusionCheckInterval=(Default=0.050000)` — the authored value is unchanged, only
the type form. Verified **without** spending another cook: a headless editor boot
(`_staging/w45_cfgcheck.log`, 2 560 lines) now contains **no** `import failed` and no `LoadConfig`
error. The instrument is proven on a known positive — the same grep against the old cook log finds
the string twice.

### 4.2 What the first full cook measured (receipt for the beta's shader coverage)

From `_staging/w45_buildcookrun_beta0b.log`:

```
Packages Cooked: 806, Packages Incrementally Skipped: 0, Packages Skipped by Platform: 7, Total Packages: 813
Shaders Compiled: 25 120        Jobs assigned 25 120, completed 25 120 (100%)
Materials Cooked: 171           Materials Translated: 447
CookWallTimeSec = 12124.87      (3 h 22 m)
```

Three shader libraries were built, and **one of them is Vulkan**:

```
Shader Library 'NightWithGrandpa_Chunk0' (PCD3D_SM5-PCD3D_SM5)   Total Shaders: 3287
Shader Library 'NightWithGrandpa_Chunk0' (PCD3D_SM6-PCD3D_SM6)   Total Shaders: 5154
Shader Library 'NightWithGrandpa_Chunk0' (SF_VULKAN_SM6-VULKAN_SM6) Total Shaders: 4822
```

⛔ The project has no `TargetedRHIs` in `Config/DefaultEngine.ini`, so Win64 cooks Vulkan SM6 too —
**4 822 shaders and 42.66 MB of shader code for an RHI this game never binds**. It is left in for
beta0 (changing the RHI set is a rendering-configuration decision with its own risk, and the cook is
already paid for); it is recorded here so the next cook is not a mystery. Trimming it is a post-beta
decision, not a silent optimization.

### 4.3 The Zen probe that fails because of an HTTP proxy

With the config fixed, the cook went green and the failure moved to staging:

```
ZenServer at [::1]:8558 not ready after StartZenServerForStage attempt 3/3; retrying.
Failed sending oplog request to Zen at [::1]:8558: ZenServer is not running (or is not responding), even after attempting to AutoLaunch (3 attempts).
AutomationTool exiting with ExitCode=1 (Error_Unknown)
BUILD FAILED
```

The server was **not** down. `UnrealPak` printed `Unreal Zen Storage Server HTTP service at
http://[::1]:8558 status: OK!` on all three attempts, and the server shut down only when UAT itself
exited (`zenserver.log`, `log ending at 2026-10-23T13:09:42.165Z` — the same second UAT gave up).

**Cause, measured.** `Saved/Cooked/Windows/ue.projectstore` records `"hostname": "[::1]"`, so UAT
probes `http://[::1]:8558/health/ready` (`ZenUtils.cs:309`) through a plain `new HttpClient()`
(`ZenUtils.cs:197`) — i.e. with the ambient proxy. This session carries
`HTTP_PROXY=http://127.0.0.1:4444` and `NO_PROXY=127.0.0.1,localhost`; `[::1]` is not bypassed, so
the probe is routed to the proxy and dies. The differential that pins the cause:

| Probe | Proxy environment | Result |
|---|---|---|
| `http://[::1]:8558/health/ready` | as inherited | **fails** (`HttpRequestException` → `SocketException`) |
| `http://127.0.0.1:8558/health/ready` | as inherited | **200** — this host *is* in `NO_PROXY` |
| `http://[::1]:8558/health/ready` | `HttpClient` with `UseProxy=false` | **200** |
| raw TCP `::1:8558` | — | connects; the server listens on `::` |

**Fix:** the packaging run clears `HTTP_PROXY`/`HTTPS_PROXY`/`ALL_PROXY` and sets
`NO_PROXY=127.0.0.1,localhost,::1,[::1]` for the UAT process only. Nothing in the project or the
build needs a proxy.

⛔ Not a beta-specific quirk: **any `BuildCookRun` on a machine with a loopback HTTP proxy fails at
staging against a perfectly healthy Zen server**, and the error text blames the server.

## 5. Packaged smoke test

### 5.1 The verifier was wrong before the build was

The first run of `_staging/w45_verify_stage.ps1` reported `VERDICT: STAGE-PROBLEMS — Audio\Voice
NOT staged anywhere near the exe -- the packaged game is MUTE`, and measured the payload at
**12 MB**. Both were defects in the *script*, not the archive:

| What the script did | Why it was wrong | What the archive actually holds |
|---|---|---|
| summed only `*.pak` | an IoStore build puts the bulk in `*.ucas` (597.43 MB) and keeps only the legacy tail in the `.pak` (11.98 MB) | 612.8 MB across `pak` + `ucas`, plus a 0.45 MB `.utoc` index |
| looked for `Audio\Voice` at four hardcoded depths from `$exe.Directory` | `$projectDir` was assigned the **exe's own folder** (`...\Binaries\Win64`), so all four candidates were one to three levels short | `Windows\NightWithGrandpa\Audio\Voice` — **44 WAVs, 9.5 MB, plus `subtitles.json`** |

Fixed to sum `.pak`+`.ucas`, require the `.utoc`, and locate any `Voice` directory holding WAVs
(preferring the one with `subtitles.json`). Re-run: **`VERDICT: STAGE-OK`**. The corrected script
was then proven able to fail — pointed at `...\Binaries` (a subtree with no payload) it returns
`STAGE-PROBLEMS` with four specific reasons: no `.pak`, no `.ucas`, no `.utoc`, no `Audio\Voice`.
*A green gate that cannot go red is not a gate.*

The archive is complete: 153 files, 1 310.8 MB, zero loose `.uasset`, exe `180,857,344 B`
SHA256 `AE3DCBE4A59CE95287DFA1AA7752500C78ECE333EAE71CCBAF685E88A783C098` (the Shipping artifact
from 3).

### 5.2 The crash: `0xC06D007E` at zero seconds

The packaged exe was launched with `-windowed -ResX=1280 -ResY=720 -nosplash -log
-abslog=E:\GNight\_staging\w45_beta0_packaged.log`. It produced **no log file at all** — the
`-abslog` path was never created — and left a crash bundle
(`%LOCALAPPDATA%\NightWithGrandpa\Saved\Crashes\UECC-Windows-D8C00A4D4D7E5B7FC21BAC87F1AF166D_0000`,
preserved at `_staging/w45_crash_optix/`):

```
ErrorMessage      = Unhandled Exception: 0xc06d007e
CrashType         = Crash
IsEnsure          = false
IsAssert          = false
SecondsSinceStart = 0
```

`0xC06D007E` is `VcppException(ERROR_SEVERITY_ERROR, ERROR_MOD_NOT_FOUND)` — the code raised by
`__delayLoadHelper2` when a **delay-loaded DLL cannot be found**. Zero seconds and no log file are
consistent: the fault is before the log subsystem opens.

UE's own crash handler suppresses the Windows Error Reporting event (no `Application` event and no
WER report exist for this crash), so the minidump is the only witness. `_staging/w45_dump_delayload.ps1`
parses it: 16 streams, exception stream at rva 1644, `exception_code=0xC06D007E`, `parameters=1`,
`param[0]=0x0000000000F7F2F0`, and the `DelayLoadInfo` at that address has `cb=72` — the size of a
real `DelayLoadInfo` on x64, which is what makes the pointer trustworthy rather than a guess.

### 5.3 Root cause: an import nothing stages

`dumpbin /imports` on the archived exe lists **16** delay-load DLLs. Exactly **one** is absent from
both the archive and `System32`:

```
d3d11.dll                     SYSTEM32      libvorbis_64.dll              ARCHIVE
d3d12.dll                     SYSTEM32      libvorbisfile_64.dll          ARCHIVE
XINPUT1_4.dll                 SYSTEM32      GFSDK_Aftermath_Lib.x64.dll   ARCHIVE
MFPlat.DLL                    SYSTEM32      dvp.dll                       ARCHIVE
MFReadWrite.dll               SYSTEM32      DirectML.dll                  ARCHIVE
MF.dll                        SYSTEM32      opencv_world455.dll           ARCHIVE
XAudio2_9.dll                 SYSTEM32      dbghelp.dll                   ARCHIVE
SHLWAPI.dll                   SYSTEM32      OptiXDenoiseBase.dll          **MISSING**
```

The file exists only in the engine tree:
`Engine\Plugins\Experimental\OptiXDenoise\Source\ThirdParty\OptiXDenoiseBase\lib\OptiXDenoiseBase.dll`.

Its build rule is the defect, and it is one line long
(`Source\ThirdParty\OptiXDenoiseBase\OptiXDenoiseBase.Build.cs`):

```csharp
PublicDelayLoadDLLs.Add("OptiXDenoiseBase.dll");
PublicAdditionalLibraries.Add(Path.Combine(ModuleDirectory, "lib", "OptiXDenoiseBase.lib"));
```

`PublicDelayLoadDLLs` writes the import into every consuming binary; **there is no
`RuntimeDependencies` entry anywhere in that module**, so nothing ever stages the DLL. Any project
that enables this plugin and packages a monolithic Shipping build gets an executable that
delay-loads a file no cook will copy. The plugin's own manifest says what it is for —
`"Description": "Denoising engine for the Unreal Path Tracer…"`, `"IsExperimental": true`,
`"EnabledByDefault": false` — and this project had it enabled explicitly
(`NightWithGrandpa.uproject`: `"Name": "OptiXDenoise", "Enabled": true`).

⛔ It is **not** used here. `Source/` and `Config/` contain **zero** references to the plugin; the
single `Optix` string in the project is `r.FSROptixQuality`, an FSR cvar name
(`GNGameUserSettings.cpp:491`). The game's denoising is DLSS Ray Reconstruction
(`nvngx_dlssd.dll`, staged), which is Streamline's and has nothing to do with OptiX.

### 5.4 The fix: disable the plugin, do not hand-copy the DLL

`NightWithGrandpa.uproject`: `"Name": "OptiXDenoise", "Enabled": false`.

Copying `OptiXDenoiseBase.dll` next to the exe would also boot the game, but it would ship a
path-tracer denoiser this game never invokes and would leave the unsatisfiable import in place for
the next clean build. Disabling removes the import from the link entirely — the root cause, not the
symptom. The plugin is experimental, off by default upstream, and referenced by nothing here.

### 5.5 A Shipping build cannot write a log at all, and the switch that would fix it does not link

The packaged game was launched with `-log -abslog=E:\GNight\_staging\w45_beta0_packaged.log`.
**No file appeared — not at that path, not under the archive, not under
`%LOCALAPPDATA%\NightWithGrandpa\Saved\Logs`.** That is by design, not a path bug:

```
Source/Runtime/Core/Public/Misc/Build.h:323
#define NO_LOGGING    !USE_LOGGING_IN_SHIPPING
```

`USE_LOGGING_IN_SHIPPING` is set from a target rule (`UEBuildTarget.cs:6459-6466`) that defaults
to **off** — `TargetRules.cs:1607-1611`, *"Whether to turn on logging for test/shipping builds"*,
`[RequiresUniqueBuildEnvironment]`, and `bUseLoggingInShipping` is only forced true for
cooked-editor targets (`TargetRules.cs:3511`, inside `SetDefaultsForCookedEditor`). So every
`UE_LOG` in this game is compiled out of the beta binary, and the packaged build is silent by
construction.

⛔ **Turning it on does not link in this project**, and the reason matters more than the error.
`bUseLoggingInShipping = true` in `GrandpaNight.Target.cs` produced:

```
UIHintExtractionPass.cpp.obj : error LNK2001: unresolved external symbol
    "struct FLogCategoryLogShaders LogShaders"
  Hint on symbols that are defined and could potentially match:
    "struct FNoLoggingCategory LogShaders"
Module.GrandpaNight.2.cpp.obj : error LNK2001: unresolved external symbol
    "struct FLogCategoryLogTemp LogTemp"
  Hint: "struct FNoLoggingCategory LogTemp"
E:\GNight\Binaries\Win64\GrandpaNight-Win64-Shipping.exe : fatal error LNK1120: 2 unresolved externals
```

`FLogCategory<T>` and `FNoLoggingCategory` are **different types**, so the objects compiled with
logging cannot link against a definition compiled without it. The build log shows why: **only 74
actions rebuilt** and Core was not among them — engine modules are shared with the `UnrealGame`
build environment, so a per-target definition change recompiles *this* module and the plugins but
reuses the engine's objects. Making it link needs a full engine rebuild for a unique build
environment, which is hours of work for a friends-only beta.

**Consequence for verification:** the packaged build's own log is not available, so every
log-derived check in `_staging/w45_beta_smoke.ps1` (`menu play RESUMED`, `OnNightSurvived`,
`chase start/end`, `voice=… played=1`) is inert against it. The driver was changed to detect the
missing log ~20 s after ENTER and fall back to a fixed drive schedule with screenshots, and the
packaged evidence in §7 is **visual**, with the log-based claims coming from the editor suite
instead. Recording this rather than quietly reporting a green verdict from a log that does not
exist is the point: the first version of the driver reported `NO LOG WRITTEN` and would have
printed a table of zeroes had the guard not been there.

### 5.6 The window handle was the console window, so the drive went nowhere and the frames were of another window

The first packaged night looked, on the evidence, like a game that boots the menu and then renders
**nothing**: the `t120` and `t240` captures were **byte-identical** (20 456 B each, SHA256
`1C9601425FD00E4D…`), and `t120` is a black rectangle with the exe path in its title bar and
console text along the bottom (`Addons`, `высокая урон`).

That was the **console**, not the game. The launch line carried `-log -abslog=…`, and in a
Shipping build those flags produce no log (5.5) but **do** make the engine allocate a console
window. That console becomes the process's `MainWindowHandle`, so:

- `SetForegroundWindow($h)` foregrounded the console, and every `keybd_event` in the drive
  schedule landed **there** — the console filled with typed characters while the game received
  no input at all. The walk/flashlight/sprint/peek schedule in the driver output is therefore a
  record of keys pressed into a console, not into the night;
- `Shot()` captures the *screen region* of the window rect, so every periodic frame was a picture
  of the console with the game hidden behind it.

The menu frame was correct only because it was taken 8 s after launch, while the game window was
still in front. **A screenshot of the wrong window is indistinguishable from a broken renderer**,
which is why this is recorded as an instrument defect rather than a footnote.

Fix, both parts measured in the rerun: drop `-log`/`-abslog` (they can only do harm in Shipping —
no log, but a console), and **assert** `MainWindowTitle` matches the game instead of trusting
`MainWindowHandle`. The driver now prints the title with the handle and warns when it is not
`NightWithGrandpa`.

## 6. The packaged build, measured from a fresh process

Everything below was measured on `_ship/Beta0/Windows/NightWithGrandpa/Binaries/Win64/GrandpaNight-Win64-Shipping.exe`
launched as a new process, captured with `PrintWindow(hwnd, hdc, PW_RENDERFULLCONTENT)`, and
diffed pixel by pixel against a parked reference. Nothing here is inferred from the editor, from
PIE, or from a build log.

### 6.1 What the archive is

`STAGE-OK`, from the verifier (5.1):

| Item | Measured (2026-10-24, post-fix archive) |
|---|---|
| exe | **180 826 112 B**, SHA256 `487615C3FB7EA4DAD780EF1BA6B20DBD50383259468A9B2C67FC702610411D64`, mtime **2026-10-24 14:59:58**. ⛔ The **pre-fix** archive measured 180 832 256 B, SHA256 `3BD1E11DF7FC9ADB06B28854843ED94D82688248A5EA319391227C2D3C6A19A5` - superseded by the front-end teardown fix (§6.4, §6.8), and that hash must not be quoted as the beta |
| pak | IoStore split: **`pakchunk0-Windows.ucas` 626 452 896 B** (597.4 MiB payload) + `pakchunk0-Windows.pak` **12 561 651 B** + `pakchunk0-Windows.utoc` 468 484 B + `global.ucas` 3 528 960 B + `global.utoc` 842 B. The `.pak` is only the loose-file part, so quoting it alone as "the pak" reads about fifty times too small. Byte-identical to the pre-fix archive, which is the expected result: the fix is C++ in the exe, not cooked content |
| archive total | **1 202,3 MB** on disk (whole `Windows\NightWithGrandpa` tree) |
| loose `.uasset` in the archive | **0** - everything is in the pak |
| voice | **44 WAVs**, 9 960 616 B, + `subtitles.json` **5 877 B** staged beside the exe |
| `D3D12Core.dll` | present at `Binaries\Win64\D3D12\x64\D3D12Core.dll` (**4 831 768 B**, with `d3d12SDKLayers.dll` 4 943 344 B beside it) - the path matters, because a check that looks only in `Binaries\Win64` reports it absent |
| `dxil.dll` / `dxcompiler.dll` | **absent**, and the build does not need them |

### 6.2 It boots, and the front end renders over live geometry

The packaged exe boots to the front end, and the front end is drawn **over the park**, not over a
black screen: the tree, the sconces and the ground are visible around and behind the menu
(`_staging/w45_postpress_b_hover.png`, `_staging/w45_v5_final.png`). The menu itself carries the
real localised strings - title `Ночь с Дедом`, subtitle `Night with Grandpa`, the `1979` plate, and
the three rows `Играть` / `Настройки` / `Выход`.

Two separate 90-360 s runs kept the process alive (`alive=True`), one of them measured at
`cpu_s=1895` over ~470 s wall clock, so the packaged process is **not** crashing on a timer.

### 6.3 The front end's pause is real in Shipping

This is the one piece of *gameplay* evidence the packaged build gave up without being played. With
the menu up, the scene below it is frozen and the freeze was measured, not assumed:

```
baseline scene drift over 3 s with the menu up: 0 px (0 means paused)
```

(`_staging/w45_pausecheck` output; region client y 320..700 = 380 rows x 1280 = 486 400 px; 537 600 was the wrong arithmetic and is corrected here, threshold 8 per channel.)
Repeated as a control at the top of `_staging/w45_postmove.ps1`: `baseline scene drift: 0 px`.
So the front end does hold the world paused, and the same measurement is what makes "the night
started" falsifiable: a started night moves that region by thousands of pixels.

### 6.4 The packaged night: the click worked all along, and the front end never left the screen

⛔ **This section replaces an earlier verdict of "the packaged night is UNPROVEN because the release
is refused". That verdict was wrong about the conclusion and wrong about the mechanism.** The old
text is preserved as a retraction in 6.4.1, because the way it was reached is the reusable lesson.
The packaged build is **playable**: the click is delivered, `ConfirmPlay` runs, the world unpauses and
the input mode goes game-only. What was broken is that `CloseMenu()` changed a **fact** and no code
changed a **pixel** - the front end stayed drawn over the running night, so every screenshot said
"the menu is still up" while the game underneath was live.

**Proof 1 - the click path is alive, and the proof is binary.** Clicking `Выход` (Quit) after the same
wake-and-hover sequence closed the process inside the first 2 s sample:

```
## hover_after_wake Play=64,1 Settings=64,1 Exit=90,4 (64 slab / 90 hovered / 44 pressed)
## target_row=2 hover_value=904 hover_confirmed=True
## CLICK Play at client=(400,219) screen=(720,375) foreground=True
## APP_EXITED t=0s exit_code=0
## CLICK_ACCEPTED (the row handler ran and the process left)
```

(`_staging/w45_click_final.ps1 -Row 2`, 2026-10-24 14:16. The printer's literal text is "CLICK Play"
and the row it clicked was `Выход`; `-Row` selects the row and the hover value 90,4 was measured on
row 2 before the click.) A dead widget cannot exit a process, so the pointer, the hover, the press,
the release, `SButton::ExecuteOnClick` and `UGNMenuSystem::TriggerAction` all work in Shipping.

**Proof 2 - `Играть` starts the night.** After clicking PLAY, holding `W` for 3 s moved the player and
a mouse sweep turned the camera, while the menu's title glyphs never changed:

```
## hover Play=90,4
## CLICK Play at client=(400,150)
## before_W   title_text_px=2055
## after_W    title_text_px=2055 px_changed=102448 left_edge=7742 lower_right=8404
## after_mousemove px_changed=144245 title_text_px=2055
## GAME_RUNNING (input moved the view: Play closed the screen and unpaused the world)
```

(`_staging/w45_playprobe.ps1`, 2026-10-24 14:52.) `px_changed` samples every second pixel and every
second row, so 102 448 is about a fifth of the frame; `left_edge` (x 0..150, y 400..700) and
`lower_right` (x 500..800, y 600..780) are park boxes **outside** the menu panel, so the change is not
the widget repainting.

Eyes-gated on `_staging/w45_playprobe/mvA.png` and `_staging/w45_playprobe/mvC.png`: the menu panel is
identical in both, and the park behind it has moved from a tree trunk filling the lower centre to open
foliage and sky. **The camera turned, and a paused world cannot turn a camera.**

**The control that makes the negative mean something.** With the front end up and settled, 30 s of
consecutive captures changed **0 px** above a 2-level threshold in the panel, the left edge and the
lower right (means 0.006 / 0.045 / 0.042; `_staging/w45_final/c000.png` against `c030.png`, PIL
diff). So "nothing moves" is what this build measures like when it is paused, and `W` producing
102 448 px against that control is not noise.

⚠ One number in the probe output is not a control and must not be read as one: the run printed
`## paused_baseline px_changed_over_3s=23251`, which was taken 2 s after the wake click while the
menu's entrance animation (`Reveal`) was still running. It measures the entrance, not the pause. The
settled control is the 0 px measurement above.

**The defect: the widget was never taken off the screen.** `UGNMenuSystem::SetScreen` is the one place
a screen changes, and before this fix it wrote only state:

```
GNMenuSystem.cpp:906   RequestPause(NewScreen != EGNMenuScreen::Closed);
GNMenuSystem.h:624     bool IsMenuOpen() const { return ActiveScreen != EGNMenuScreen::Closed; }
```

So `ConfirmPlay` (the `bNightAlreadyStarted` branch) -> `CloseMenu()` -> `SetScreen(Closed)` unpaused
the world and re-seated the input - the `IsMenuOpen()` gate above is exactly why `ApplyInputMode`
(`GNMenuSystem.cpp:1395`, `const bool bWantMenuInput = IsMenuOpen() || ...`) could do that correctly -
and **nothing hid `PresentedWidget`**. The only `RemoveFromParent()` on it outside `PresentScreen` is
in `Deinitialize`:

```
GNMenuSystem.cpp:665   void UGNMenuSystem::Deinitialize()
GNMenuSystem.cpp:677       PresentedWidget->RemoveFromParent();
```

...and the widget does not hide itself. Its whole `NativeTick` is the entrance animation -
`Reveal += (1.0f - Reveal) * GNMenuButtonAnim::SmoothAlpha(InDeltaTime, RevealInRate);` at
`GNMenuWidget.cpp:2847`, then `ApplyReveal()` at `:2848`. `ShowPage` (`GNMenuWidget.cpp:2431`) was
only ever called by `PresentMainMenu` (`GrandpaNightGameMode.cpp:772`), so the page never followed the
screen either: a pause would have shown `Играть/Настройки/Выход` over a paused night.

**The fix.** `SetScreen` now makes the presented widget follow the screen it just set - `Visible` for
any open screen, `Collapsed` for `Closed` - and calls `ShowPage` with the page that matches the new
screen. `PresentScreen` forces `Visible`, so a widget collapsed by an earlier close can be presented
again:

```
GNMenuSystem.cpp:101    #include "GNMenuWidget.h"
GNMenuSystem.cpp:917    // THE WIDGET FOLLOWS THE SCREEN. Until this existed, nothing did.
GNMenuSystem.cpp:963      MenuWidget->ShowPage(Page);
GNMenuSystem.cpp:970    UE_LOG(..., TEXT("[GNLog] menu widget visible=%d screen=%s"), ...)
GNMenuSystem.cpp:1240   // A PRESENTED widget is visible by definition.
```

**Collapsed, not removed, and that half is load-bearing.** `GNCharacter` binds Escape to
`OpenPauseMenu()` (`Source/GrandpaNight/Character/GNCharacter.cpp:774`), so a pause has to be able to
bring the same widget back. Destroying it would trade a stale frame for a paused world with no menu
and no cursor - a soft-lock in place of a stale overlay. Deriving the page from the screen fixes the
other half: `Esc` now shows the pause page rather than the title page's verbs.

**Why this took four rounds to see, and it is two different errors.** Every earlier packaged
measurement was taken against a window that had stopped repainting (`cpu_s` frozen at 20,4,
`title_text_px=0` for 200 s, 34 hover positions producing one identical frame - §6.6). Once a click
woke it, the reading was *still* wrong, for a different reason: "the menu is up" was true and was read
as "the click was refused". The falsifiable question was never *is the menu up* - it was *is the world
moving*, and the answer is yes.

#### 6.4.1 RETRACTED: "the packaged night is UNPROVEN because the release is refused"

Preserved as a retraction rather than deleted, because each claim below was reached by a defensible
measurement of the wrong quantity. The full old subsection is in the git history of this file
(`994f58d`); what follows is every claim it made and what refutes it.

| Old claim | Status | What refutes it, measured 2026-10-24 |
|---|---|---|
| "The window cannot be activated by a click; the foreground was held by Chrome for the whole session" | **Refuted as a blocker** | Both 14:15 and 14:16 runs print `foreground=True` at the instant of the click, after `ForceForeground` (`keybd_event(VK_MENU)` + `AttachThreadInput` + `SetForegroundWindow` + `BringWindowToTop` + `SetFocus`). The 2026-10-23 session lacked that call, not the capability. |
| "The press is delivered and the release is refused at `SButton.cpp:431` because `IsHovered()` is false at release" | **Refuted** | The Quit row exits the process (`APP_EXITED t=0s exit_code=0`). A refused release cannot run `ConfirmQuit`. |
| "Six instruments were tried and all six fail to click" | **Void** | Every one of them was run against a frame the app had stopped updating, or against a row whose handler could not visibly change anything. The same instruments click successfully now. |
| "`Escape` changed 1 806 px, while Enter/Space/Down changed 120-182 px (the noise floor)" | **Void as a keyboard finding** | By then the world was already running in game-only input, so keys went to the character, not the menu. In the same run the camera moved 144 245 px on a mouse sweep. |
| "Two mechanisms fit: (A) a synthetic-input artefact, or (B) `ConfirmPlay` refuses" | **Both wrong** | The actual mechanism was a third one: the screen closed, the world unpaused, the input mode went game-only - and the widget stayed on screen. |
| "A started night would distinguish them (scene drift > 5000 px)" | **Survives, and is the instrument that ended it** | The threshold is right. `W` produced 102 448 px and the mouse 144 245 px, against a settled 0 px control. |

The transferable rule, and the reason this is kept: **a screenshot answers "what is drawn", never "what
state is running".** The state was verified in the log the whole time (`menu play RESUMED`, `menu
state=Closed paused=0`) and the pixels contradicted it, and the pixels were the thing that was right -
about the *pixels*, not about the state.
### 6.5 All four maps boot and render in the packaged build

The front end cannot be operated (6.4), but the *levels* do not need it: the packaged build boots
whichever map it is told to boot, and the front end then draws over that map's geometry. So every
authored map can be shown in Shipping even while the night stays unplayable.

**All four were cooked.** The cook command line names them explicitly and the cook finished every
package it discovered:

```
-map=/Game/GrandpaNight/Maps/L_ParkNight+/Game/GrandpaNight/Maps/L_FactoryNight
     +/Game/GrandpaNight/Maps/L_TowerNight+/Game/GrandpaNight/Maps/L_HomeDawn
...
LogCook: Display: Cooked packages 813 Packages Remain 0 Total 813
```

**The saved-config root is NOT the game directory, and this cost a false conclusion.** The first
rotation attempt wrote `GameDefaultMap` into
`<GameDir>\Saved\Config\Windows\Engine.ini` and all four launches rendered the park, with the
pairwise diff coming back as **0 px** across every pair - which reads exactly like "the override
mechanism does not work". A cvar in the same file proved the file was never read: `r.SetRes=640x360w`
left the window at **1296 x 759 / client 1280 x 720**. The packaged build keeps its saved data in

```
C:\Users\Ignat\AppData\Local\NightWithGrandpa\Saved\Config\Windows\GameUserSettings.ini
```

and there is no `Saved` directory under the game directory at all. (`r.ScreenPercentage=10` was tried
first and is a **contaminated instrument** here: this project enables DLSS super resolution, which
owns the render resolution, so 10% and 100% buffers are indistinguishable.)

With the override written where the engine actually looks, the four launches separate cleanly. Scene
region only (client y 320..700 = 486 400 px, threshold 8 per channel):

| pair | px changed |
|---|---|
| park vs factory | **339 530** |
| park vs tower | **397 007** |
| park vs home | **448 242** |
| factory vs tower | **161 825** |
| factory vs home | **255 698** |
| tower vs home | **296 926** |

And the eyes, because a diff count cannot tell a correct level from a correctly *broken* one:

| level | what the frame shows | verdict |
|---|---|---|
| `L_ParkNight` | palms, tree trunks, ground shadow at the authored start | park |
| `L_FactoryNight` | dark red industrial interior, pipe runs, machinery silhouette, red floor strip | factory |
| `L_TowerNight` | cold blue-grey concrete, one large slab and a diagonal beam | tower |
| `L_HomeDawn` | brown room, a window, and a steel-framed skylight against a dawn sky | home |

The override file is removed in a `finally` block and the run reports `override removed: True`, so
the next launch is back to the shipped default. Captures are committed (force-added, because `*.png`
is globally gitignored) as `Research/evidence/beta0_packaged_L_ParkNight.png`,
`beta0_packaged_L_FactoryNight.png`, `beta0_packaged_L_TowerNight.png`,
`beta0_packaged_L_HomeDawn.png`, plus the front end over the park as
`Research/evidence/beta0_packaged_frontend_park.png`; the raw run output is
`_staging/w45_rotate_L_*.png`.

### 6.6 Instrument defects found and fixed here

These cost more time than the build did, and each one produced a *confident wrong answer* before it
was caught:

1. **`MainWindowHandle` was the console window** (5.6). Already recorded; the fix is to assert the
   window title, and every capture in 6.2-6.4 carries `class='UnrealWindow' title='NightWithGrandpa'`.
2. **`SetForegroundWindow` is refused on this desktop**, and the first press on a window that then
   has to be activated is eaten by Windows. Fixed with `SwitchToThisWindow`, verified by
   `GetForegroundWindow` rather than assumed. ⛔ **Qualified 2026-10-24:** a *bare*
   `SetForegroundWindow` is refused; `AttachThreadInput` on both the game and the current foreground
   thread, then `SetForegroundWindow` + `BringWindowToTop` + `SetFocus`, does take it, and the click
   is delivered afterwards (`foreground=True` at the instant of both the Play and the Quit click,
   6.4). `SwitchToThisWindow` was a valid workaround, not the only route, and the earlier "a click
   can never take the foreground" was a property of that call site.
3. **The cursor warps for the first ~9 s of the game's life.** Measured once a second for 16 s at a
   fixed screen point: (912,313), (353,0), (336,250), (984,407) - then seven exact landings in a
   row. Every cursor placement is now retried until `GetCursorPos` reads back the requested point.
4. **A function that logs with `Write-Output` returns an array**, so `$a = Snap ...` captured the
   log line and the path, and every `Diff()` then threw *Illegal characters in path* - the images
   were fine. Fixed by returning one object.
5. **`"$cand:"` is a scope-qualified variable reference**, not a string, and the parser error points
   at an unrelated line. `${cand}:` is the form that parses.
6. **A hover baseline can already contain the highlight**, which made a real hover measure 182 px
   and read as "hover is dead". The parked reference is now taken with the pointer deliberately
   away from every row, and the hover score is read against it.
7. **A settled menu renders byte-identical frames, so "identical capture" is not a frozen window.**
   The page is a static tree at rest: `NativeTick` advances `Reveal` toward 1 and calls `ApplyReveal`,
   and once the reveal has converged both are idempotent, so two captures 600 ms apart differ by
   **0 px**. That zero was twice read as "the app stopped repainting" and sent a search after a dead
   event loop that was not dead. The instrument that separates the two states is not a diff count but
   a **response**: a frozen window repaints only after a click, while a live one keeps a cadence -
   `wake t=2s px_changed_vs_prev=24210` with the front end up and animating, then a steady 78 370-117 970
   per 20 s once the night runs (`_staging/w45_betafix5_out.txt`, 19 samples). 6.4 cross-references
   this; it is listed here because it produced a wrong diagnosis, which is what this section is for.
8. ⛔ **A capture was called torn and it was not. The tell refuted itself under a pixel scan, and that
   is the sharpest instrument lesson here.** While watching for subtitles, one frame was described as
   carrying the window's own caption *repeated six times* across the top and was filed as a
   `PrintWindow` tear with its own evidence name. It is not torn. A scan of the title band (rows 6..26)
   of that exact file finds dark glyph pixels confined to `x <= 136` and **zero** non-white pixels past
   `x = 200`: one caption, in the position a clean frame puts it. Two independent files scan
   identically, and **155 of 155 captures across the six gate runs pass**
   `_staging/w45_tear_check.py` (verdict printed per file, `torn=0 of 155`), so there is no tear
   anywhere in the corpus. What the frame actually is: a near-black view into the palm canopy, **mean
   4.32**
   (item 10, `Research/evidence/beta0_canopy_view.png`). **A frame with almost no signal is exactly
   where the eye supplies structure**, and a repeated OS caption is the kind of detail that feels too
   specific to have been invented - which is why it survived one round of review. It was invented. The
   rule survives in a checkable form: a second caption *is* a tear, and it is countable, so count it
   (`w45_tear_check.py`, verdict per file) instead of asserting it.
9. **A whole-frame mean cannot see a flashlight, and this gate printed a false negative because of
   it.** `w45_beta_probe.ps1 -Torch` decided on `on_mean > off_mean * 1.5` and printed
   `TORCH_NO_MEASURABLE_EFFECT` for `28.49 -> 30.28` (+6%) on a run where the torch is plainly visible
   as a lit band on the tree trunk. A hand torch covers a few percent of a 1280x720 frame, so its
   contribution to the mean is capped by that percentage however bright it is. The instrument that
   works is a **local delta against controls the light cannot reach** (`_staging/w45_torch_band.py`):
   trunk band **25.61 -> 86.88 (3.39x)**, sky control **2.27 -> 2.28 (1.00x)**, ground control
   **58.68 -> 58.70 (1.00x)**, whole frame 28.51 -> 30.30 (1.06x). Both frames are committed as
   `Research/evidence/beta0_torch_off.png` / `beta0_torch_on.png`, and a fresh run on 2026-10-26
   reproduces it to two decimals (trunk **25.61 -> 86.89**, controls **1.00x**, `_staging/w45_betafix5`).
   **A threshold on a global statistic is a claim that the effect is global**, and the script no longer
   emits a verdict from the mean - it prints the two means and names the instrument that can decide.
10. **A whole-frame mean is a statement about where the camera points, not about how the scene is lit.**
   Same archive, same night, three poses:

   | frame | pose | mean (PIL, `w45_veil_measure.py`) |
   |---|---|---|
   | `beta0_night_settled.png` | spawn, moonlit ground and bark in frame | **28.61** |
   | `beta0_night_first_settled.png` | same pose, ~3.5 s after `Играть` | **28.61** |
   | `beta0_canopy_view.png` | turned up into the palm canopy | **4.32** (all 19 samples of a 360 s night) |

   Both are "the night", on the same binary, minutes apart. So a low mean cannot be read as a dark
   build, an uncalibrated exposure, or a broken light - and this is the third time a single-frame
   brightness number in this project has been given a meaning it cannot carry
   (`Research/CAPTURE_EXPOSURE_ARTIFACT.md`). It is also what dissolved the "the opening second is
   darker than the scene that follows" claim in 6.8: the first frame after `Играть` measures **28.61**,
   the same as the settled one, so there was nothing to explain.

### 6.7 The suite after the Shipping fixes

The two changes that make Shipping compile (`GNSpawnLabel` in `GrandpaNightGameMode.cpp`, and the
`#if WITH_EDITOR` guard in `GNClothCollectionAuthor.cpp`) do not touch gameplay, but "does not touch
gameplay" is a claim, so the suite was run at the current tree rather than at the last green one. It
was run with `_staging\run_suite.ps1 -Tag w45_beta0`, never by hand - the filter, the quoting and the
completeness check all live in that script (see its own header and AGENTS.md 3 trap 5/5b):

```
engine saw  : -unattended -nopause -nosplash -log -NoLiveCoding -nullrhi
              -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" -abslog=...
engine used : 'GrandpaNight+NightWithGrandpa'
found       : 234
verdict     : 234   (Success 233 + Fail 1)
no verdict  : 0
MISSING     : 0
roster      : 234 paths enumerated under the banner
STATE       : COMPLETE-FAILED
FAIL[1]     : NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels
```

That is 234/233/1 against a 234/233/1 baseline, with the same single failure - the test that is red
**on purpose** - so the packaging work introduced no regression. The script's own distinction matters
here: `COMPLETE-FAILED` is different from the `ABANDONED`/`INCOMPLETE` states it also detects, and
`found=234 completed=234 missing=0` is what makes the count a statement about a run that finished
rather than about a log that stops part-way.

The editor target was rebuilt for the same reason and for a second one: the `#if WITH_EDITOR` branch
of the cloth change is **never** compiled by a Shipping build, so the Shipping success said nothing
about it. `GrandpaNightEditor Win64 Development` gives `Result: Succeeded`, exit 0, 159/159 steps
(`_staging/w45_editor_build.log`), with the only warning being a pre-existing `C4996` on
`FImageUtils::CompressImageArray` in a test file this session did not touch.

**Re-run after the menu fix (2026-10-24).** Both targets were rebuilt and the suite was re-run at the
new tree, because the menu change is real gameplay code and the 6.7 baseline was taken before it:

```
Shipping  : exit=0, 53 s, exe 180 826 112 B, mtime 2026-10-24 14:59:58   (_staging/w45_fix_build_shipping.log)
Editor    : exit=0, 33 s, Result: Succeeded                              (_staging/w45_fix_build_editor.log)
suite     : found 234 / completed 234 / Success 233 / Fail 1 / missing 0  (_staging/run_suite.ps1 -Tag w45_menufix)
FAIL[1]   : NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels
```

234/233/1 against a 234/233/1 baseline with the same single intentional red: the menu change moved
nothing.

### 6.8 The fixed build, verified from a fresh process

Everything in 6.4 was measured on the **pre-fix** binary. This is the same gate re-run against the
archive the fix produced: rebuilt Shipping, recooked, re-archived, and the archived executable's hash
checked against the one the build emitted, so "the fix is in the archive" is a hash rather than a hope:

```
built   487615C3FB7EA4DAD780EF1BA6B20DBD50383259468A9B2C67FC702610411D64
archive 487615C3FB7EA4DAD780EF1BA6B20DBD50383259468A9B2C67FC702610411D64   identical=True
```

(`BuildCookRun` exit 0, `BuildCookRun time: 107.21 s`, `BUILD SUCCESSFUL`, `Packages Cooked: 806,
Packages Skipped by Platform: 7, Total Packages: 813`, in `_staging/w45_buildcookrun_beta0h.log`; the
run was made with `HTTP_PROXY`/`HTTPS_PROXY`/`ALL_PROXY` **removed** from the process and
`NO_PROXY=127.0.0.1,localhost,::1,[::1]` - without that, staging dies on the Zen probe a second time,
4.3.)

The whole gate, one fresh process, `_staging/w45_beta_probe.ps1 -Tag betafix5`, **run on 2026-10-26
and redirected to a file** so the numbers below are read from `_staging/w45_betafix5_out.txt` instead
of from a console scrollback:

```
## window=86968022 found_after=2s pid=28416
## foreground_is_game=True
## foreground_before_wake=True
## wake_click at client(30,690)
## wake t=0s title_text_px=2055 px_changed_vs_prev=n/a
## wake t=2s title_text_px=2055 px_changed_vs_prev=24210
## image bg=35 bands=149-149;166-195;198-227;235-265;
## rows_client=3
##   row[0] client 135..164
##   row[1] client 167..196
##   row[2] client 204..234
## hover Play=90,4 (64 slab / 90 hovered / 44 pressed)
## foreground_before_play_press=True
## CLICK Play at client=(400,150) screen=(720,306) foreground=True
## after_click t=0s title_text_px=0
## FRONT_END_CLOSED_AT=0s
## torch off_mean=28.49 on_mean=30.27 px_changed=122397
## torch mean_off=28.4871070969258 mean_on=30.2743374501856 - a MEAN CANNOT SEE A CONE; measure local bands (w45_torch_band.py)
## after_W px_changed=167522 title_text_px=0
## NIGHT_RUNNING (input moved the view)
## after_esc title_text_px=2055 image bg=35 bands=149-149;166-195;198-227;235-265;
## PAUSE_MENU_BACK (the widget was hidden, not destroyed)
## pause_rows=3
## foreground_before_resume_press=True
## resume_row_hover_lum=87,5
## after_resume_click title_text_px=0
## PAUSE_ROUNDTRIP_OK (hidden -> shown -> hidden)
## night t=0s   title_text_px=0 subtitle_band_text_px=0 px_changed_vs_prev=n/a mean=30.21
## night t=20s  title_text_px=0 subtitle_band_text_px=0 px_changed_vs_prev=115815 mean=30.21
## night t=40s  title_text_px=0 subtitle_band_text_px=0 px_changed_vs_prev=116786 mean=30.21
## night t=60s  title_text_px=0 subtitle_band_text_px=0 px_changed_vs_prev=117970 mean=30.22
## night t=80s  title_text_px=0 subtitle_band_text_px=0 px_changed_vs_prev=115880 mean=30.21
## ... (19 samples, every 20 s; px_changed 78 370-117 970, none of them zero)
## night t=360s title_text_px=0 subtitle_band_text_px=0 px_changed_vs_prev=116150 mean=30.14
## alive=True dir=E:\GNight\_staging\w45_betafix5
```

The same gate was run four times on this archive (`betafix1`-`betafix4`) with the same verdicts; the
one whose console was captured is `betafix4` (`_staging/w45_betafix4_out.txt`), and it agrees with the
block above on every gate. **The repeat is not decoration**: 6.8.1 records a click that was
occasionally declined, so a single green run would prove less than five.

**What each gate is worth.**

- `title_text_px` is the count of pixels brighter than 180 in the title's own box
  (`x 40..340, y 55..130`). It measured **2055** with the front end up and **0** after the click, and
  the transition happened inside the first 2 s sample - `FRONT_END_CLOSED_AT=0s`. Before the fix the
  same number stayed at **2055** after the same click, which is the entire defect in one field.
- The pre/post luminance cross-check is a **second instrument** (PIL, not the script's C#;
  `_staging/w45_veil_measure.py`, content area `x 4..1276, y 31..720` = **876 408 px**, the 31 px title
  bar excluded so it is comparable with the script's `Mean`). With the front end up the frame is a flat
  veil: **mean 43.87** and **873 652 of 876 408** pixels above 20. The first frame after `Играть` is
  **mean 28.61** with **365 335** above 20, and the night holds there (30.33 at `t=0`, 30.26 at
  `t=360 s`). The veil is gone, and it is gone as a measurement, not as an opinion.
- `Esc` puts it back: **mean 44.04**, again **873 652** pixels above 20, `title_text_px=2055`,
  `PAUSE_MENU_BACK`. The first row of the returned page hovers at **87,5**, clicking it clears the
  screen again (`title_text_px=0`) - `PAUSE_ROUNDTRIP_OK`, hide -> show -> hide on one widget.
- **The page is the pause page, and this is eyes-gated, not inferred.** `esc1.png` shows eyebrow
  `Пауза`, title `Ночь с Дедом / Night with Grandpa`, and rows **`Продолжить` / `Настройки` /
  `Бросить ночь`**; `hover.png`, captured two seconds earlier in the same process, shows eyebrow
  `1979` and rows **`Играть` / `Настройки` / `Выход`**. Two pages, one widget - which is what
  `ShowPage` was wired for (6.4, decision 14). Clicking row 0 could not prove this on its own, because
  `Играть` would also have closed the menu; the labels can.
- The night is **alive for the full 360 s**: 19 samples, every one changing **78 370-117 970** pixels
  against the previous sample (`t=120 s` is the quietest, still a fifth of the frame), `alive=True` at
  the end, no exit. The frame mean barely moves (30.33 at `t=0`, 30.26 at `t=360 s`), so nothing is
  fading out under the motion either.

**What the earlier run adds** (`-Tag betafix4`, 2026-10-25, `_staging/w45_betafix4_out.txt`) - kept
because two of its lines are evidence nothing else carries: the harness had to **take the foreground
from a foreign window** on that launch (`foreground_is_game=False` at start) and the click still landed
first time, and its torch line is the original **false negative** that 6.6 item 9 exists to explain:

```
## foreground_is_game=False
## foreground_before_wake=True
## foreground_before_play_press=True
## CLICK Play at client=(400,150) screen=(720,306) foreground=True
## FRONT_END_CLOSED_AT=0s
## torch off_mean=28.49 on_mean=30.28 px_changed=123345
## TORCH_NO_MEASURABLE_EFFECT            <-- FALSE NEGATIVE; the script no longer prints this
## after_W px_changed=166931
## NIGHT_RUNNING (input moved the view)
## PAUSE_MENU_BACK / pause_rows=3 / PAUSE_ROUNDTRIP_OK (hidden -> shown -> hidden)
## night t=0s .. t=360s: 19 samples, every one changing 97 051-218 611 px, alive=True
```

The foreground detail is one of the two measurements that retires the foreground explanation in 6.8.1.
The night numbers are higher than `betafix5`'s because that run's samples were taken while the view was
still being moved; both runs are non-zero on all 19 samples, which is the claim.

**Two things this run does NOT claim.**

1. **No subtitle was observed at any point in the ~27 s after `Играть`, and that is a measured absence,
   not a hole in the schedule.** The first version of this note blamed the sampling cadence: the intro
   cutscene **defers** its cue until the front end closes, so its four voice lines fire in the first
   seconds after `Играть`, while the nightly samples began about 30 s later. That was true and it is
   not the whole story, because two later instruments sampled that exact window densely:
   - the torch frames, captured at **+2 s and +4 s** after `Играть`, measure **0** px above 170 in the
     band and a band maximum of **131-132/255** (`w45_sub_band.py`);
   - `_staging/w45_subwatch.ps1` sampled every ~700 ms for **30 samples (~27 s)** from the instant the
     click landed: `SUBTITLE_BAND_HITS=0`, `narrow=0 wide=0` on every single sample, in **both** the
     receipt's band (`x 200..1080, y 600..700`) and a wider lower third (`x 160..1120, y 480..715`).
   - the gate itself now carries the same counter and reads `subtitle_band_text_px=0` on **19 of 19**
     nightly samples of the 2026-10-26 run (`_staging/w45_betafix5_out.txt`);
   - **The counter is not the problem.** In the same process, at the same threshold, the front end's
     title measures **2055 px** (positive control), and the band reads 0 both before and after the
     click.
   So no subtitle was drawn during that window in this build. **Which of the three candidate causes it
   is remains `UNVERIFIED`**: the cutscene's event track may not have run in the packaged build, it may
   have run with the subtitle widget failing to draw, or the voice lines may never have been dispatched
   because the audio path did not start them. Shipping compiles logging out (5.5), so the packaged
   build cannot name which. The mechanism itself is proven elsewhere - PIE logs sub-0.2 ms subtitle
   drift (`Research/evidence/pi_parknight_cutscene_2026-10-01.md`) - so this is a **packaging**
   question. It is carried in the beta note as an unknown, not advertised as a working feature.
   > ⛔ **RESOLVED 2026-10-26 — and all three candidates were wrong.** The cause was a fourth thing:
   > `FMovieSceneEvent::PayloadVariables` is `WITH_EDITORONLY_DATA`, so the cook kept the seven event
   > keys and stripped every payload string, and the packaged endpoint had nothing to dispatch
   > (`_staging/w45_devpost.log:1868` `REFUSED reason=payloads-editor-only-data ... event_keys=7
   > engine_bound=0`). Named, fixed and proven in Shipping in **6.9.1** — `SUBTITLE_BAND_HITS` goes
   > from `0` here to **8** there, with the lines visible in `_staging/w45_subpost/s006.png` and
   > `s009.png`. The paragraph above is kept because the method it demonstrates is the point: three
   > plausible causes, no instrument that could separate them, and a fourth cause that no amount of
   > log-reading in Shipping could ever have produced.
2. **Nobody has listened to the audio.** The 44 WAVs are staged and intact (6.1) and the PIE receipts
   log `played=1`, but a human has not heard the packaged build. `UNVERIFIED` by ear.

**What the frame after `Играть` shows, and the two things this section got wrong about it.** With the
torch off the park is **moonlit and legible** from the moment the front end leaves:
`Research/evidence/beta0_torch_off.png` shows a palm trunk with bark detail, a grass-textured ground,
and sharp palm-frond shadows, and `beta0_night_settled.png` / `beta0_night_first_settled.png` show the
same scene at 20 s and ~3.5 s after the click in a different launch. Two earlier readings of this
paragraph were wrong and are retracted rather than softened:

- ⛔ **"The night measures 4.73/255, close to black, because the flashlight is created at
  `SetIntensity(0)`."** The 4.73 came from a frame that is a normal very dark **view**, not from a dark
  build - and the frame itself was mis-filed as a torn capture first (6.6 item 8). Re-measured on the
  2026-10-26 run, the first frame after the click is **mean 28.61** and the night holds at 30.2-30.3
  (`w45_veil_measure.py`). The scene is not black and the flashlight's `SetIntensity(0)` does not make
  it so: what a player sees before pressing `F` is the moonlit park.
- ⛔ **"The first post-`Играть` frame is the un-adapted scene, so the opening second is darker than what
  follows."** There is no such gap in the data. In the same process, **4 s** after the click, the frame
  measures **28.61**; 20 s later it measures **30.33**; at 360 s, **30.26**. A 1.7-point difference is
  not "darker", and no adaptation measurement survives. **What actually produced the small means was
  the camera pose**, not the exposure: a pose turned up into the palm canopy measures **4.32** for all
  19 samples of a full night (6.6 item 10, `beta0_canopy_view.png`). Whole-frame mean is a statement
  about what is in front of the lens.

So the honest consequence for the player is the opposite of the old warning: the night is legible
immediately, and it gets **no brighter** by waiting.

**The torch works, and it took a local measurement to show it.** Comparing whole-frame means gave
`28.49 -> 30.27` (+6%) and the gate printed `TORCH_NO_MEASURABLE_EFFECT`. The frames say otherwise: the
cone's footprint on the trunk is bright warm-white against a bluish trunk
(`beta0_torch_on.png`), and measured as a local band against controls the light cannot reach -
trunk **25.61 -> 86.88 (3.39x)**, sky **2.27 -> 2.28 (1.00x)**, ground **58.68 -> 58.70 (1.00x)**
(`_staging/w45_torch_band.py`), reproduced to two decimals on 2026-10-26. A cone covers a few percent
of the frame, so a global mean cannot price it (6.6 item 9). `F` is a real light, and the beta note's
"press `F`" is now backed by pixels rather than by the keybind existing.

#### 6.8.1 A click that lands and is then declined - measured, and not explained away

The same gate was run repeatedly against the same archived binary, and the result was **not**
uniform. Two states were measured, and they are different states rather than a flaky score:

| state | row at `Down+150ms` | row at `Up+250ms` | title glyphs |
|---|---|---|---|
| front end leaves (the product working) | **58,5** | **2,9** | **0** |
| front end survives the click | **58,5** | **87,5** | **2055** |

The `58,5` in both rows is the important number: the press **is** delivered to the button in both.
The row is a three-state instrument - `64` idle, `90,4` hovered, `44..58` pressed (mid-animation) - so
a pressed reading cannot be produced by a lost press, by a lost hover, or by a capture that was never
taken.

**The engine names what declines it.** `SButton::OnMouseButtonUp` (`SButton.cpp:403`) requires
`bIsPressed` (`:408`) and, for the default `DownAndUp` click method, an **active mouse capture at the
instant of the release**: `bTriggerForMouseEvent = (InputClickMethod == MouseUp || HasMouseCapture())`
(`:438`). Capture loss would also have been visible: `OnMouseCaptureLost` calls `Release()`
(`:564-567`), which clears `bIsPressed` and fires `OnReleased` (`:598-606`) - so if the capture had
already been gone when the hold was sampled, the row would have been back at hover, not at `58,5`.
The capture was lost inside the last ~120 ms of the hold, between that sample and the release.

**No code path in this project can put the front end back.** `SetScreen` is deterministic, and the
only paths that set a non-`Closed` screen are `OpenMainMenu` (`GNMenuSystem.cpp:735`, whose only
caller is `PresentMainMenu` in `BeginPlay`, `GrandpaNightGameMode.cpp:738`), `OpenPauseMenu`
(`GNMenuSystem.cpp:775`, from the `Esc` binding), `OpenSettings`/`BackFromSettings`, and the
pause-page row. A re-presented menu would therefore require a level load - and the load branch is
unreachable while a menu is open, because `PresentMainMenu` sets the destination (`:716`) and the
night flag (`:723`) **before** it opens the menu (`:738`), and `bNightAlreadyStarted` is never reset
anywhere in the module (three references in total: setter, getter, field). So the click did not reach
`ConfirmPlay`; Slate declined it.

**The explanation written here first was wrong, and it is retracted.** It said a remote-desktop agent
(`RustDesk`) holding the foreground was consuming the press, and that re-asserting the foreground
fixed it. Two measurements kill that: (a) the failing runs print `foreground=True` at the instant of
the press - the window *was* the foreground window; and (b) a run staged so the harness *had* to take
the foreground from a foreign window (`notepad` thief, `fg_is_game=False`, then
`foreground_before_wake=True` after the forced activation) closed the front end **first time**, 3 of 3
(`_staging/w45_thief_*`). `GetForegroundWindow() == hwnd` is necessary and not sufficient.

**What is left is honest: it did not reproduce.** After the fix build the archived binary was launched
**11 times** in three harness variants - 4 with a `PrintWindow` capture inside the hold, 4 with no
capture inside the hold (in case the instrument was perturbing the thing it measured), and 3 with the
forced-foreground thief - and every one closed the front end on the **first** click, against 7 failures
in 15 attempts earlier the same day. That count is re-derived from the saved captures rather than from
a console token: `_staging/w45_title_box.py` reads the title box on every frame in all 11 directories,
and the pre-click frames measure **2041** px (front end drawn) while the attempt-1 release frame -
`a1_up.png` / `up_nograb.png` / `up.png` - measures **0** in every one. In the thief runs the mid-hold
`down.png` still measures **2041**, i.e. the press lands while the menu stays drawn and the *release*
decides, exactly as `SButton.cpp:438` says. **The cause is `UNVERIFIED`.** What is *not*
`UNVERIFIED` is where the failure lives: Slate declining a delivered click inside the last 120 ms of
the hold, not the menu's own state machine.

**What that changes for the beta.** Not the verdict - the gate passes from a fresh process and the
night runs. It changes two things a future lane is allowed to claim. A packaged run whose menu
survives a click must report **the press-state and the foreground at the press**, because the
three-state reading costs one capture and separates "the press never landed" from "Slate declined
it". And a single failure must be retried in the same process before anything is concluded about the
product, because one launch is not a sample. The beta note says the same thing to the player in one
line: if `Играть` does nothing, click it again.

⚠ **One instrument defect bit twice, and it is already in 6.6.** `w45_click_retry.ps1` logged from
inside a function that also returned a value, so the diagnostic line was captured into the return
value instead of being printed - §6.6 item 4. The consequence: the two failing runs of that series are
missing the field that would have named the cause at the time. **A logging call inside a
value-returning function is a silent data loss, not a style choice.**

### 6.9 Second packaged pass (2026-10-26): three defects the archive exposed, and the proof for each

The archive verified in 6.8 boots, plays a night and returns from `Esc`. It also had **three shipped
features doing nothing**, and none of them raised an error anywhere a player or a tester would look.
They share a shape: **invisible in the editor, silent at runtime, and each one makes a finished system
inert.** One of them voids 6.8 item 1 — the "no subtitle was observed" unknown that section 8 carried
as a caveat to the player.

| # | what the player would see | mechanism | fix |
|---|---|---|---|
| A | no subtitles, no voice, no sting in any cutscene | `FMovieSceneEvent::PayloadVariables` is `WITH_EDITORONLY_DATA`, so a cook strips every payload string | baked JSON script table generated from the sequences, staged UFS, read only when the engine bound zero events |
| B | **all 12 music cues silent** | `Audio/Music` was never staged; the director reads those WAVs as loose files | `+DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Music")` |
| C | (invisible to the player) 372 of 658 authored assets absent from the pak | uncooked and unreferenced families, not a runtime gap | audited, per-family, and recorded — see 6.9.3 |

#### 6.9.1 The cutscene script does not survive a cook, which is why no subtitle was ever drawn

Measured on the engine source that built this binary, not inferred from behaviour: the sequencer event
payload lives in `FMovieSceneEvent::PayloadVariables`, and that member sits **inside
`#if WITH_EDITORONLY_DATA`** —
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\MovieSceneTracks\Public\Channels\MovieSceneEvent.h:80`
(`#if WITH_EDITORONLY_DATA`) and `:84`
(`TMap<FName, FMovieSceneEventPayloadVariable> PayloadVariables;`). A cook keeps the track, the key
times and the object bindings and **strips every payload string**.

The packaged endpoint therefore saw the keys and nothing to say with them:

```
[2026.10.25-11.09.28:869][601]LogGNLog: Warning: [GNLog] cutscene endpoint REFUSED
  reason=payloads-editor-only-data cutscene='CS_01_Gate' event_keys=7 engine_bound=0
                                              _staging/w45_devpost.log:1868
```

`event_keys=7 engine_bound=0` is the whole defect in one line: seven events exist and none can be
dispatched. No voice line was requested, so no subtitle widget was ever asked to draw — **all three
candidate causes in 6.8 item 1 were wrong** ("the track did not run / the widget failed to draw / the
audio path did not start the lines"), because nothing ever asked the widget for anything.

**The fix is a baked script table generated from the sequences themselves.**
`_staging/build/bake_cutscene_scripts.py` opens each `ULevelSequence`, walks its `MovieSceneEventTrack`,
and writes one flat JSON per cutscene: the action, the six payload strings as literal text, and
`index` / `frame` / `time_seconds`. It cross-checks display time against tick time, because
`key.get_time()` defaults to `EMovieSceneTimeUnit::DISPLAY_RATE` and these sequences run a **24000/1**
tick resolution against a **30/1** display rate — an 800x error that is silent if the unit is assumed.
The generator passes the unit explicitly and asserts the two agree to <=1e-4 s.

The route is chosen at runtime and **only one route is ever live** (`GNCutsceneEndpoint.h:403`,
`Only one of the two routes is ever live: bUseScriptTable is set in`): the table is consulted only when
the engine bound zero events — `GNCutsceneEndpoint.cpp:759` `bool bTableMayDrive = bPreferScriptTable;`,
`:760` `#if !WITH_EDITORONLY_DATA`, `:769`
`ScriptTableEventCount = LoadScriptTable(CutsceneName, ScriptEvents, TableRefusal);`, `:773`
`bUseScriptTable = true;`. Editor and PIE keep the payload route they already proved, so the packaged
path can neither double-fire an event nor silently override an authored one.

| step | receipt |
|---|---|
| generator | `_staging/w46_bake.log:2308` `[bake] RESULT: PASS 3 cutscene(s)`, `:2309` `[bake] BAKE_EXIT=0`, `:2310` `Python script executed successfully`; 7 events each, with **4 / 3 / 2** voice lines |
| editor build | `_staging/w46_build_editor.log:47` `[1/8] Compile [x64] GNCutsceneEndpoint.cpp`, `:61` `Result: Succeeded`, `:62` `Total execution time: 32.55 seconds` |
| staged into the pak | `Config/DefaultGame.ini:164` `+DirectoriesToAlwaysStageAsUFS=(Path="../CutsceneScripts")`, proven by listing the finished pak — `_staging/w46_paklist_pak2.txt:1808` `"NightWithGrandpa/CutsceneScripts/CS_01_Gate.json" offset: 12369098, size: 533 bytes, ... compression: Oodle.`, `:1809` CS_02_Factory (546 B), `:1810` CS_03_Dawn (555 B), `:1832` `1827 files (11853608 bytes), (0 filtered bytes).` |
| Shipping rebuild | `_staging/w46_buildcookrun_shipping3.log:937` `BUILD SUCCESSFUL`, `:939` `AutomationTool exiting with ExitCode=0 (Success)` |

**Proof from a fresh packaged process.** Log proof has to come from the Development archive, because
Shipping compiles logging out (5.5, decision 6). One launch, one cutscene, end to end:

```
:1861 cutscene endpoint PLAN cutscene='CS_01_Gate' path='/Game/GrandpaNight/Cutscenes/CS_01_Gate'
      event_keys=7 engine_bound=0 driver=script-table table_events=7
      table='../../../NightWithGrandpa/CutsceneScripts/CS_01_Gate.json'
:1874 cutscene mirrored cutscene='CS_01_Gate' event_index=0 t=0.000s action='SetGameplayFlag'
      line_id='' flag='GN_InputLocked' accepted=1 driver=script-table
:1880 voice manifest ok pairs=22 files=44 rejected=0 path=.../Audio/Voice/subtitles.json
:1881 voice play id=grandpa_01 line=EGNVoiceLineId::Grandpa01 ordinal=11 lang=ru
      file=grandpa_01_ru.wav audio_s=0.8700 manifest_s=0.870 drift_ms=+0.00
      subtitle_s=0.8700 audible=1 chars=9
:1884 [GNSubtitle] line bound: bound=1 chars=9 text='Тс-с-с...'
:1890 music one-shot clip='CS_INTRO_Arrival' gain_db=0.00 pitch=1.00 played=1
:1907 cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=7 engine_bound=0
```

(`_staging/w46_dev_cutscene3.snap.log`; **seven** `cutscene mirrored` lines, the first at `:1874`, all
`accepted=1`. Note the `driver=script-table` field: the payload route is not what ran.)

**In Shipping there is no log, so the proof is pixels.** `_staging/w45_subwatch.ps1` launched the
archived **Shipping** exe, clicked `Играть`, and measured a text-thresholded count inside the subtitle
band (`x 200..1080, y 600..700`) plus a wider lower third every ~700 ms:

```
## sub s=1  narrow=197  wide=197    <== TEXT IN THE BAND
## sub s=5  narrow=1287 wide=1287   <== TEXT IN THE BAND
## sub s=6  narrow=1284 wide=1284   <== TEXT IN THE BAND      (_staging/w46_subpost_out.txt:14)
## sub s=7  narrow=1293 wide=1293   <== TEXT IN THE BAND
## sub s=8  narrow=1290 wide=1290   <== TEXT IN THE BAND
## sub s=9  narrow=1290 wide=1290   <== TEXT IN THE BAND      (_staging/w46_subpost_out.txt:17)
## sub s=10 narrow=447  wide=447    <== TEXT IN THE BAND
## SUBTITLE_BAND_HITS=8                                       (_staging/w46_subpost_out.txt:38)
```

Eyes-gated, not just counted: `_staging/w45_subpost/s006.png` shows
**"Только не шуми... он идёт на звук."** and `_staging/w45_subpost/s009.png` shows
**"До шести утра... всего шесть часов."**, both rendered by the archived Shipping executable. Before
the fix the same instrument read `SUBTITLE_BAND_HITS=0` with `narrow=0 wide=0` on 30 of 30 samples
(6.8 item 1); the counter's own positive control in the same process is the front end's title at
**2055 px** (`_staging/w46_subpost_out.txt:3`).

⚠ **One honest caveat about that harness window.** The same run's samples decay toward black from
s≈20 to s=29 (`mean=15.5` at s=20, `mean=0.07` at s=28), and the subtitle proof rests on **s=1..10**,
which is exactly when the first four voice lines fire. The decay is **not** a product black-out: it is
not reproduced by the full-night gate on the same archive (6.9.6), whose frames keep their content to
t=360 s, and its cause inside a 30-sample window in an idle desktop session is marked `UNVERIFIED`
rather than explained. It is recorded because a reader who opens `w45_subpost/s020.png` deserves the
reason it is dark.

#### 6.9.2 The music lane was never staged, so all 12 cues were silent

`GNAudioDirector` resolves music through the **real filesystem**, `<ProjectDir>/Audio/Music/*.wav`, the
same loose-file contract as the voice lines (6.1). `Config/DefaultGame.ini` staged `../Audio/Voice`
(`:63`) and `../Audio/Generated` (`:81`) and **not** `../Audio/Music`, so the director was asked for
cues that were not next to the exe:

```
:1888 LogStreaming: Warning: Failed to read file
      'E:/GNight/_ship/Beta0Dev/Windows/NightWithGrandpa/Audio/Music/CS_INTRO_Arrival.wav' error.
:1890 [GNLog] music one-shot clip='CS_INTRO_Arrival' gain_db=0.00 pitch=1.00 played=0
:1891 [GNLog] Warning: [GNLog] cutscene REFUSED at seq='CS_01_Gate' frame=48 action=PlaySting
      cue_id='CS_INTRO_Arrival' reason=director-refused
                                    (_staging/w46_dev_cutscene2.log:1888, :1890, :1891)
```

A second, independent cue failed the same way four seconds later —
`:1960` `Failed to read file '.../Audio/Music/MUS_Chase_1.wav' error.` — so this was the whole lane,
not one asset. The failure is **silent by design**: a missing music file logs a streaming warning and
the director refuses the cue, which is correct behaviour for a director and invisible to a player.

**Fix and proof:** one directive, `Config/DefaultGame.ini:107` `+DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Music")`. Both
archives now carry **12** WAVs, and the same packaged process reads them:

```
:1890 [GNLog] music one-shot clip='CS_INTRO_Arrival' gain_db=0.00 pitch=1.00 played=1
                                    (_staging/w46_dev_cutscene3.snap.log:1890)
```

`played=0 -> played=1` on the identical cue in the identical cutscene is the whole claim. The
directive is recursive, so the 286.8 MB lane includes ~123 MB of subdirectories the game never opens
(hysteresis loops and alternates); accepting that was cheaper and more honest than adding a second
cooked-asset playback path beside the loose-file one (decision 17).

#### 6.9.3 What the finished pak contains, and what is deliberately absent

Listed with `UnrealPak.exe <pak> -List` against the archived artefact (not against the staging
directory, which can disagree with what shipped):

| measurement | value |
|---|---|
| authored `.uasset` present | **286 of 658** on disk (`_staging/w46_paklist_shipping2.txt`) |
| absent | **372**, and they are four known families: **243** `Art/` (unreferenced imports and legacy routes), **61** `Audio_Lossy/`, **57** `Audio/` (`SFX` 49 + `MetaSound` 4 orphan menus + 4 misc), **10** `TempW35*` |
| maps | **4 of 4** — `L_ParkNight`, `L_FactoryNight`, `L_TowerNight`, `L_HomeDawn` |
| GN_Character | **29** entries |
| Cutscenes | **3** sequences + the 3 JSON script tables (above) |
| Audio/Music | **24** entries (12 cues + cues' subfolders) |
| PhysicalMaterials | **4** |
| loose payload | `Audio/Voice` 44 WAVs + `subtitles.json`, `Audio/Generated` 49, `Audio/Music` 12 |

**A miss only matters if a cooked map references it, and the runtime log is the instrument that
decides that.** The four-map rotation in 6.9.5 prints exactly **two** content-gap lines per map, and
they are the same benign pair on all four — a `ResonanceAudio` default submix that the plugin looks for
by name and this project does not use:

```
L_ParkNight   log_lines=1861  gap_lines=2
  LogStreaming: Warning: LoadPackage: SkipPackage: /ResonanceAudio/ResonanceSubmixDefault (0x30C8723EB0E7B477)
    - The package to load does not exist on disk or in the loader
  LogUObjectGlobals: Warning: Failed to find object 'Object /ResonanceAudio/ResonanceSubmixDefault.ResonanceSubmixDefault'
                                    (_staging/w46_rotate_out.txt:26-35, once per map)
```

#### 6.9.4 The suite after the change: no regression, and the cloth invariant is green

```
-nullrhi : found 234 / verdict 234 (Success 233 + Fail 1)   (_staging/w46_suite_nullrhi.txt:27-28)
RHI      : found 240 / verdict 240 (Success 239 + Fail 1)   (_staging/w46_suite_rhi.txt:42-43)
```

Both runs' single red is the same intentional one,
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`. The RHI population is
**better** than the recorded W29 baseline (240 / 238 / 2): the second red then was
`GrandpaNight.Cloth.SimStaysFiniteAndBounded`, and in this run it reports
`Result={Success}` (`_staging/testrun_w46post_rhi.log.copy:4138`). ⚠ That is a statement about the
**synthetic invariant**, not about the giant-chrome render defect, which is a runtime appearance
claim measured elsewhere and is untouched by anything in this pass.

#### 6.9.5 Four maps, four boots, four frames - from the packaged archive

The rotation launches the archived exe once per level (`-ExecCmds` map override), captures one frame
each, and compares the frames pairwise so "it booted" cannot be satisfied by four copies of the same
screen:

```
L_ParkNight      vs L_FactoryNight  : 339471 px      (of 486400)
L_ParkNight      vs L_TowerNight    : 396912 px
L_ParkNight      vs L_HomeDawn      : 448188 px
L_FactoryNight   vs L_TowerNight    : 161804 px
L_FactoryNight   vs L_HomeDawn      : 255778 px
L_TowerNight     vs L_HomeDawn      : 296776 px      (_staging/w46_rotate_out.txt:18-23)
```

Every pair differs by at least a third of the frame, so each map is its own scene. The Home frame was
eyes-gated (`_staging/w45_rotpost_L_HomeDawn.png`): the front end (`Играть / Настройки / Выход`) is
drawn over the house's geometry, with the roof line, windows and the gate readable.

#### 6.9.6 The full-night gate on the final archive, from a cold process

Two runs. The first one is kept because it failed, and the failure was not the product.

**Run 1 — `betafix6`, 01:45 — partial pass, then the gate broke itself.** The front end left at
**0 s on the first press**, `W` moved the view **208 955 px** (`NIGHT_RUNNING`), and `Esc`
re-presented a page that is drawn correctly — eyes-gated `_staging/w45_betafix6/esc1.png`: `Пауза`,
`Ночь с Дедом / Night with Grandpa`, and exactly three rows, `Продолжить` / `Настройки` /
`Бросить ночь`. Then the gate printed `PAUSE_ROUNDTRIP_FAILED (resume left the menu up)`, and every
"night" sample after it was **the front end**: `_staging/w45_betafix6/n000.png` is `1979 / Играть /
Настройки / Выход` with its third row hovered, the mean sits at 43.8 on all 19 samples, and each frame
is ~307 KB — the size of the menu captures, against ~900 KB for a park frame.

The cause was the probe, and it is the second instrument defect of this pass, in two parts:

- **It clicked the wrong row.** `pause_rows=1`: the detector kept only slab bands 20-60 px tall, and
  on the pause page rows 2 and 3 merge into one 82 px band (`bands=100-119;145-227;235-265`), so the
  single band it kept was the **third** row. It clicked that band's midpoint, client y 219, which is
  `Бросить ночь` — and abandoning the night correctly returns to the front end.
- **Its verdict could not have caught the mistake.** `title_text_px` reads **2064** on the pause page
  and **2055** on the front end, because both pages draw the game title across image y 55..130. So
  "the title is still drawn" was true both of "the pause page is up" and of "the night was thrown
  away", and the old check would have **passed** the second state if the click had produced it.

**The fix, in `_staging/w45_beta_probe.ps1`** (ASCII-only, `parse_errors=0`): the resume click is
anchored to the row rect measured on the front end *before* `PLAY` (`rows[0]`, client 135..164) — the
two pages are one widget with one row geometry, and the captures agree (front end row 0 at 135..164,
pause row 0 at 133..161) — a label must be measured in that band before any click is sent, the hover
is re-checked, and the verdict now requires **the world to take input**, not merely a title to be
absent.

**Run 2 — `betafix7`, 01:56, cold process, same archive** (`_staging/w46_betafix7_out.txt`):

```
## FRONT_END_CLOSED_AT=0s attempt=1
## after_W px_changed=208866 title_text_px=0
## NIGHT_RUNNING (input moved the view)
## after_esc title_text_px=2064 image bg=37 bands=100-119;146-227;235-265;
## pause_row0 client=135..164 label_text_px=397
## resume_row_hover_lum=87,5 target_client=(720,306) parsed=87.5
## after_resume_click title_text_px=0 vs_night_px=218707 input_moved_px=150510
## PAUSE_ROUNDTRIP_OK (pause page drawn, Resume dismissed it, the world took input)
## night t=0s .. t=360s  19 samples, px_changed 108 818-215 607, title_text_px=0 on every one
## alive=True dir=E:\GNight\_staging\w45_betafix7
```

Every sample of the night changes at least **108 818** px of a 486 400 px scene region, none reads a
title, and the process is alive at t=360 s. The frames separate the two states by size as well as by
pixels: the front-end captures are ~307 KB (`k000.png`, `live.png`), the resumed world is
**858-905 KB** (`esc2.png`, `walkC.png`, `n100..n360.png`). The six smaller night frames
(167-349 KB, `n000..n080`) are the camera pointing at the ground right after the resume's mouse warp —
the same rule as 6.6 item 10, that a whole-frame mean is where the camera points: the mean runs
**5.96 / 3.23 / 27.69 / 8.08 / 16.92** over the first five samples and settles at **28.81-28.82** from
t=100 s to t=360 s, against the **28.61** spawn mean recorded in 6.6 for the same scene.

So the beta's central claim is measured on the artefact that ships, not on the editor and not on an
earlier archive: the front end leaves on the first press of `Играть` in 0 s, the night answers input,
`Esc` brings back a page whose first row is `Продолжить`, that row dismisses it, and the night runs
the full 360 s with the process alive.

#### 6.9.7 This archive, measured

```
Shipping  _ship\Beta0\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight-Win64-Shipping.exe
          180 829 184 B   26.10.2026 00:38:42   sha256 3A22E9CD1636F05B09E7789978DD98C705C8C06EE706BCB37B80E872CAA3C1AF
          Content\Paks\pakchunk0-Windows.pak      12 565 945 B   sha256 42A23CDA72F0456236B760D4575DE1FD00FC6247F592106717D42830728C7057
          Content\Paks\pakchunk0-Windows.ucas    719 676 480 B   sha256 7C919E14978D1C160779C261B057CC22975BCB854EB69EA962F6E74341161EF8
          Content\Paks\pakchunk0-Windows.utoc        494 414 B   sha256 FF69BBB1F0E1DC50714CC3C4006C260A5DCB77B3C3CB8172F711BC63D897533C
          369 files, 1 683 317 746 B, 1605.3 MB   (written 2026-10-26 01:57 from the tree itself)
Development (diagnostic only)  _ship\Beta0Dev\...\GrandpaNight.exe
          360 203 264 B   sha256 53A33046FA4450F9C9ADCB644023EAE260EFF54D2A5916D76CFE7D4BB3E1328C
```

**The exe in the archive is the exe that compiled these sources — and that took three measurements,
because the last two `BuildCookRun` runs compiled nothing.** They did not need to:
`_staging/w46_buildcookrun_shipping3.log:17` `Invalidating makefile for GrandpaNight (DefaultGame.ini
modified)`, `:19` `Target is up to date`, `:28` `No build products were made` — the config change
invalidated UBT's makefile, UBT then found no source newer than its own output, and the run went
straight on to cook. So "the exe's timestamp postdates the build start" is **not** the proof available
here, and taken at face value it would read backwards: that log started at 00:53:43 while the exe is
stamped 00:38:42. What actually proves it:

| claim | measurement |
|---|---|
| the changed source is in the binary | `_staging/w46_buildcookrun_shipping.log:55` `[1/7] Compile [x64] GNCutsceneEndpoint.cpp`, `:66` `Output binary: E:\GNight\Binaries\Win64\GrandpaNight-Win64-Shipping.exe`, `:68` `Result: Succeeded`, `:69` `Total execution time: 50.75 seconds` |
| every current source predates it | newest file under `Source/` is `GNCutsceneEndpoint.cpp` at **00:31:58**; the exe is **00:38:42**, 180 829 184 B |
| the archived copy *is* that binary | `Binaries\Win64\GrandpaNight-Win64-Shipping.exe` and the archived one both hash **3A22E9CD1636F05B09E7789978DD98C705C8C06EE706BCB37B80E872CAA3C1AF** |

The pak's later mtime (`00:54:39`) is the cook and stage phases of that same run: content and staging
changed after the link, so the exe and the pak are written by different phases and are not expected to
share a timestamp. Every staged file and its size is in `_staging/w46_beta_manifest.txt`.

**The staging gate, re-run against this archive** (it was first satisfied in 5.1 on an earlier build;
this is the final artifact, `_staging/w46_stageverify_final.txt`, exit 0):

```
exe_bytes 180829184   exe_sha256 3A22E9CD1636F05B09E7789978DD98C705C8C06EE706BCB37B80E872CAA3C1AF
exe_mtime 2026-10-26T00:38:42
pak_count 1   ucas_count 2   utoc_count 2   pak_MB 701,7   toc_MB 0,47
loose_uasset 0   maps_dir_loose 0
voice_dir ...\NightWithGrandpa\Audio\Voice   voice_wav 44   voice_subtitles True   voice_MB 9,5
VERDICT: STAGE-OK
```

`loose_uasset 0` is the measurement that says the cook actually cooked rather than leaving a `Content/`
tree beside the exe, and `voice_wav 44` + `voice_subtitles True` is the hard gate from 5.1:
`UGNVoiceSubsystem` resolves those through the real filesystem, never through the pak, so a pak-only
archive would be a mute game.

#### 6.9.8 What the packaged run logs about the things packaging usually breaks

One 45 s packaged session with RHI up and logging compiled in (Development archive, decision 18),
1910 lines (`_staging/w46_dev_cutscene3.snap.log`):

**It reaches the game, and the map it reaches is the authored one.** The classic packaged failures in
this area are a GameMode that only exists in editor config and a default map that was never cooked; both
would show here, and neither does:

```
:1712 UEngine::Browse Started Browse: "/Game/GrandpaNight/Maps/L_ParkNight?Name=Player"
:1714 LogLoad: LoadMap: /Game/GrandpaNight/Maps/L_ParkNight?Name=Player
:1721 LogAudio: Display: Audio Device (ID: 1) registered with world 'L_ParkNight'.
:1723 LogLoad: Game class is 'GrandpaNightGameMode'
:1724 LogWorld: Bringing World /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight up for play (max tick rate 0)
```

`Config/DefaultEngine.ini:2` `GameDefaultMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight` is the
setting the archive is obeying, and `:1723` shows the GameMode resolved from the cook.

| what a package usually breaks | measured in that run |
|---|---|
| a cloth asset that exists only in editor data | `:1742` `LogChaosClothAsset: Display: [CA_GN_Cloak] Serialize: cooked load.` and `:1743` `LogSkeletalMesh: USkeletalMeshComponent: Recreating Clothing Actors for 'CharacterMesh0' with 'GN_Grandpa_v43'` — the cloak loads **from the cook** and is bound to the shipped mesh |
| plugins that do not mount outside the editor | `:303`..`:309` mount `DLSS`, `StreamlineDLSSG`, `StreamlineNGXCommon`, `DLSSMoviePipelineSupport`; `LogPluginManager: Error` = **0** |
| packages a loaded map asks for and the pak lacks | exactly **one**, twice: `:1563` `LogStreaming: Warning: LoadPackage: SkipPackage: /ResonanceAudio/ResonanceSubmixDefault (0x30C8723EB0E7B477) - The package to load does not exist on disk or in the loader` and `:1564` its `Failed to find object` twin. Same pair, once per map, in the four-map rotation (6.9.3); this project does not use that submix |
| shader/PSO failure on a first launch | **70** `LogRHI: Display: Encountered a new graphics PSO: N (PSOPrecacheState: Missed)` lines, first at `:1792` — precache **misses**, which are the ordinary first-launch path, and no pipeline-state failure line exists |
| crashes, asserts, ensures | `LogWindows: Error` **0**, `Fatal error` **0**, `Ensure condition failed` **0** — with the instruments proved against logs that carry them: `_staging/b41.log` holds `fatal error C1083`, `_staging/w45_devpost.log` holds one `Ensure condition failed` |
| the accepted cloth write-back skips | **0** in this window, instrument proved on `_staging/w44_cloth_postM4_night.log` (**6** hits). The known issue is a *rate* — about 6 per 360 s night — so a 45 s session is not expected to carry one, and this zero does not refute it |

That last row is the honest form of "the cloth defect is unchanged": the packaged build loads the
cooked cloth asset and binds it to the mesh, and the write-back skips remain a measured rate in a long
night rather than a packaging symptom.

## 7. Decisions taken this session

| # | Decision | Rationale |
|---|---|---|
| 1 | **Cook the four authored maps explicitly, not `-allmaps`** | `-allmaps` would also cook the orphan `Content/L_ParkNight.umap` that `BUILD_ORDER.md:398` warns about; four maps is the intended set |
| 2 | **Cloth non-finite write-backs: accepted as a documented known issue for beta0** | Measured impact: 6 skipped write-backs per 360 s night (`_staging/w44_cloth_postM4_night.log`, events at lines 3519/3639/3656/3664/3668/3673), all during `Wander`, roughly one per minute, **not** correlated with chases; no crash, no ensure storm; the six post-M4 render-gate frames show a coherent cloak. Each event skips one frame's pose write-back. Test 9 (synthetic invariant) is green. Root cause remains unmeasured — recorded as post-beta work, not silently dropped |
| 3 | **CS_03_Dawn: neither (a) lower filmres nor (b) lower the acceptance bar** | The bar (`eyes_clearly>=17 AND eyes_incl_slivers>=20`) is a pre-declared certification and was not met because the shot's own geometry is wrong: 6 of 55 samples sit beyond the 17.7° half-FOV (`_staging/w23_CS03_FRAMING.md`), a 22.39° excursion caused by the threat's body position, not by density. A priced remedy already exists — the 500 cm pullback to station `(1890,-305,443)`, yaw 133.19, +3.17° azimuth margin, figure ~124 px (`_staging/w24_HOLD_SOLVE.md`). Authoring that station and re-measuring against the **unchanged** bar is the honest path; lowering filmres would shrink the very pixels the bar counts, and lowering the bar is the project's known failure mode (a test made to agree with the code). Deferred until the editor lane is free |

| 4 | **Disable the `OptiXDenoise` plugin rather than stage its DLL** | Its `PublicDelayLoadDLLs` entry is an import with no `RuntimeDependencies` behind it, so every packaged build of this project ships an exe that delay-loads a file nothing stages (5.3). The plugin is an experimental **path-tracer** denoiser, is `EnabledByDefault: false` upstream, and is referenced **zero** times in `Source/` and `Config/`. Staging the DLL would boot the game while leaving the trap armed for the next clean build; disabling removes the import from the link |
| 5 | **Every UAT run clears `HTTP_PROXY`/`HTTPS_PROXY`/`ALL_PROXY` and sets `NO_PROXY=127.0.0.1,localhost,::1,[::1]`** | A loopback HTTP proxy in the environment makes UAT's Zen readiness probe fail against a healthy server, and the error text blames the server (4.3). Nothing in the build needs a proxy |
| 6 | **Ship with logging compiled out, and verify the packaged build visually** | `bUseLoggingInShipping = true` is the documented switch and it does not link here: engine modules are shared with `UnrealGame`, so the game module is recompiled with logging while Core keeps `FNoLoggingCategory`, and `LNK2001` names both types (5.5). A full engine rebuild for a unique build environment is not a beta-task cost. The consequence is stated plainly in 5.5: no log, so no log-derived claim about the packaged run |
| 7 | **The packaged smoke test drives on a fixed schedule, not on log markers** | The driver's `$levelSeen` gate read `menu play RESUMED` from the game log. With no log that gate can never open, and the first version of the loop then retried activation forever (`$elapsed = 91` kept `-ge 90` true) while `SendWait('{SPACE}')` threw *Keyword "SPACE" is not valid* every iteration. Both are fixed; the fallback is triggered by the absence of the log file, not by a timer guess |
| 8 | **Launch the packaged build with no `-log` and no `-abslog`** | In Shipping they cannot produce a log (5.5) and they *do* create a console window that steals `MainWindowHandle`, which silently redirected every keystroke and every capture (5.6). Removing them removes the whole failure class; the driver also asserts the window title now |
| 9 | **Activate with `ForceForeground` (AttachThreadInput + `SetForegroundWindow` + `BringWindowToTop` + `SetFocus`), then wake with one click** | ⛔ **Refuted 2026-10-24: clicks are delivered in Shipping, and the foreground can be taken.** `foreground=True` at the instant of both the Play and the Quit click, and the Quit click exited the process (`exit_code=0`). The 2026-10-23 conclusion came from a session with no `ForceForeground` call, and from frames the app had stopped repainting (6.4, 6.6). `SwitchToThisWindow` is no longer needed for activation, but the wake click is kept: it is what restarts a frozen window's painting |
| 10 | **Never send a press without a verified landing and a measured hover** | The cursor warps for the first ~9 s and lands 100+ px away from the request without any error. Every press is now gated on `GetCursorPos` reading back the requested point and on a >=8000 px row repaint; "the press arrived" is proven by the pressed state rendering (6.4, 6.6) |
| 11 | **Fix the front-end teardown, and prove the packaged night by INPUT rather than by the menu's absence** | `SetScreen` never made the presented widget follow the screen, so `CloseMenu()` unpaused the world and left the menu drawn: the night was running the whole time and no screenshot could say so. Fixed in `SetScreen`/`PresentScreen` (6.4). The verification instrument is now input - `W` moving the player 102 448 px against a settled 0 px paused control - because "the menu is gone" is a claim about a pixel and "the player moved" is a claim about the simulation (6.4, 6.8) |
| 12 | **Capture with `PrintWindow(PW_RENDERFULLCONTENT)`, not a screen-region grab** | A screen-region grab returns whatever is on top, which is how a console window became "the game renders nothing" (5.6). `PrintWindow` renders the window's own content into the bitmap, so an occluded window still yields its real frame, and the title bar's presence is what lets client coordinates be derived (`client y = image y - 31`) |
| 13 | **The front end is hidden on close, never destroyed** | `SetScreen` sets `Collapsed` for `Closed` and `Visible` + `ShowPage(...)` for every open screen; `PresentScreen` forces `Visible` so a re-present after a close is not stuck collapsed. Destroying it would break `Esc` -> `OpenPauseMenu()` (`GNCharacter.cpp:774`), which has to bring the same widget back, and would turn a stale overlay into a paused world with no menu and no cursor |
| 14 | **Tie the page to the screen instead of leaving it at whatever was last presented** | It was already wrong before the visibility fix and could not be seen while the widget never hid: a pause would have shown `Играть/Настройки/Выход` over a paused night, so the only visible escape would have been the wrong verb. `ShowPage` is now driven from `SetScreen`'s own transition, which is also the only place the screen changes |
| 15 | **A packaged `Development` build is a diagnostic, not a deliverable** | Shipping compiles logging out (5.5), so the packaged logs that name a menu decision can only come from a Development archive. The first attempt failed at IoStore staging on `too many sponsored processes attached` (Zen), which is an environment fault and not a code fault; the question it was meant to answer was settled first by the input probe, at a fraction of the cost (6.4) |
| 16 | **Ship the cutscene script as a JSON table generated from the sequences, not as a `UDataAsset`, and not by binding editor events** | The payload is `WITH_EDITORONLY_DATA` (6.9.1), so *something* must carry the strings into the cook. A hand-authored data asset is a second source of truth that drifts from the sequences silently; binding the events in the editor cannot be done from C++ and would need per-asset work in a lane that does not exist yet. The generator re-derives the table from the sequences (`bake_cutscene_scripts.py`, one command, fails loudly), and the runtime route is gated on `engine_bound == 0` so the editor path is byte-for-byte the path it already proved. Only one route can be live (`GNCutsceneEndpoint.h:403`), so the table can never override an authored payload |
| 17 | **Stage `../Audio/Music` as NonUFS instead of teaching `GNAudioDirector` a second, cooked-asset playback path** | The director already reads its cues as loose files in the editor, and the voice lines already ship that way (`:63`), so NonUFS keeps **one** loading path in both builds — the class of bug this pass is about is exactly "the editor path and the packaged path differ". The cost is accepted and measured: the directive is recursive, so 286.8 MB stages of which ~123 MB (subdirectories the game never opens) is dead weight in a 1.6 GB archive. The alternative was two code paths and a new silent-failure mode |
| 18 | **Every log-derived claim about the packaged build is made on the Development archive; the Shipping archive is judged by pixels and by input** | Shipping has logging compiled out and `bUseLoggingInShipping = true` does not link here (5.5, decision 6). Mixing the two would be the same error as pairing a test count from one run with a delta from another: the artefact that produces the log is not the artefact that ships |
| 19 | **The pause round trip is judged by the world taking input, and its first row is anchored to the rect measured on the front end** | `title_text_px` reads **2064** on the pause page and **2055** on the front end — one instrument, two states, nine pixels apart — so "the title is still drawn" was true both for "the pause page is up" and for "the night was thrown away", and the old verdict passed the second. The fix is two-part: click the row whose rect was measured before PLAY and prove a label is drawn there first, and require `W` to move the view after the resume. That is the same rule as decision 11 — a simulated pawn answering input is a claim about the game, a pixel title is a claim about a pixel (6.9.6) |
| 20 | **The two `L_TowerNight` frames stay labelled `EXPOSURE-NOT-SETTLED`, not "fixed" and not "explained"** | The tower frame is cold blue-grey and low-mean, and a whole-frame mean cannot separate "this level is cold and dim by design" from "a light is broken" (6.6 item 10 — the trap that produced three earlier false readings in this project). The instrument that *can* separate them is a lit/unlit pair at a fixed pose measured against controls the light cannot reach, which is how the torch was proved (6.6 item 9), and it has not been run on the tower. Nothing in the beta depends on the answer: the level boots, renders its own distinct scene (**397 007** px from the park, 6.5) and is not on the critical path of a night. The honest state is a label with its reason attached rather than a guess |

---

## 8. What the player gets

**The archive.** `_ship\Beta0\Windows\NightWithGrandpa\` - launch
`Binaries\Win64\GrandpaNight-Win64-Shipping.exe`. No console window (it is launched without
`-log`/`-abslog`, decision 8), no launcher, no install step. `_ship/` is gitignored, so the folder is
not in the repository; what is committed is the recipe and the receipts that verify it.

**Controls**, re-read from `Source\GrandpaNight\Character\GNCharacter.cpp` this session (`MapKey` at
`:230-264`, `BindAction` at `:699-718`):

| input | verb |
|---|---|
| `W A S D` or arrows | move |
| mouse | look |
| `F` | flashlight - starts **off** (`SetIntensity(0)`, `GNCharacter.cpp:58`) |
| `Left Shift` | sprint |
| `C` | crouch |
| `Q` | peek |
| `Left Ctrl` | listen |
| `Space` | jump |
| `Esc` | pause menu - `Продолжить` / `Настройки` / `Бросить ночь` |

**The loop as shipped.** `Играть` closes the front end and starts a night that runs **360 s** of wall
clock. The front end is **hidden, not destroyed**, so `Esc` re-presents the same widget as the pause
page and `Продолжить` hides it again - measured as a hide/show/hide round trip in 6.8, and eyes-gated by
the labels rather than by a click (`Играть` on one page, `Продолжить` on the other).

**What to expect, honestly.**

- **The night is dark but legible at the spawn**: moonlit ground, readable bark, hard frond shadows
  (`Research/evidence/beta0_torch_off.png`). Pointing the camera up into the canopy is near-black.
  That is the scene, not a defect (6.6 item 10).
- **Press `F`.** The torch is a real light: **3.39x** on the lit trunk band against **1.00x** on the sky
  and ground controls (`Research/evidence/beta0_torch_on.png`, 6.8).
- **If `Играть` does nothing, click it again.** A press delivered inside the last ~120 ms of the hold can
  be declined by Slate (`SButton.cpp:438` requires mouse capture on the release). It did not reproduce
  in 11 consecutive launches; one retry is the whole workaround (6.8.1).
- **Subtitles and voice now work in the packaged build, and the cause of their absence was named.**
  The sequencer event payload is `WITH_EDITORONLY_DATA`, so a cook kept the event times and stripped
  every string: the packaged endpoint had `event_keys=7 engine_bound=0` and nothing to dispatch
  (6.9.1). With the baked script table shipped, the archived **Shipping** exe draws the lines —
  `_staging/w45_subpost/s006.png` reads **"Только не шуми... он идёт на звук."**, `s009.png` reads
  **"До шести утра... всего шесть часов."** — and the band counter moves from
  `SUBTITLE_BAND_HITS=0` before the fix to **8** after it. The four intro voice lines fire in the first
  ten seconds after `Играть`.
- **The music plays.** All 12 cues were silent in the previous archive because `Audio/Music` was never
  staged; the same cue logged `played=0` then and `played=1` after (6.9.2). Nothing else about the
  music changed, which is what makes the pair a proof rather than a coincidence.
- **Nobody has listened to this build.** The 44 voice WAVs and the 12 music cues are staged and intact
  (6.1, 6.9.2) and the packaged build logs `audible=1` / `played=1` for them, but a human has not heard
  it. Verification by ear is `UNVERIFIED` (6.8).
- **One cloak frame in ~60 may skip a pose write-back.** Documented rather than silent: 6 events per
  360 s night, all while wandering, no crash (decision 2).
- **The CS_03 dawn cutscene has no camera cut.** Its event track mirrors its payloads correctly; the
  framing is the content that does not exist yet (decision 3).
