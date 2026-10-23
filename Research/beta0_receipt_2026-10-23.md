# BETA0 RECEIPT — first packaged build of Night with Grandpa

**Date:** 2026-10-23 · **Lane:** beta packaging (single engine lane, no editor held)
**Status:** IN PROGRESS — this file is extended as each phase completes. Every claim below is a
command run in this session; nothing is inherited from a brief.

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

| Item | Measured |
|---|---|
| exe | **180 832 256 B**, SHA256 `3BD1E11DF7FC9ADB06B28854843ED94D82688248A5EA319391227C2D3C6A19A5` |
| pak | IoStore split: **`pakchunk0-Windows.ucas` 626 452 896 B** (597.4 MiB payload) + `pakchunk0-Windows.pak` **12 561 651 B** + `pakchunk0-Windows.utoc` 468 484 B + `global.ucas` 3 528 960 B. The `.pak` is only the loose-file part, so quoting it alone as "the pak" reads about fifty times too small |
| loose `.uasset` in the archive | **0** - everything is in the pak |
| voice | **44 WAVs** + `subtitles.json` (9.5 MB) staged beside the exe |
| `D3D12Core.dll` | present (Agility SDK) |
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

### 6.4 The packaged night itself: UNPROVEN, not broken

**The night has never been started in the packaged build**, because no synthetic input on this
machine can activate a menu row. That is a gap in this receipt, and the following is the entire
chain that establishes it - each step measured, each negative proven with a control.

**The window cannot be activated by a click.** The foreground was held by a Chrome window
(`class='Chrome_WidgetWin_1' title='(4641) Discord | ...'`) for the whole session. Clicking the
game's **title bar** - an OS non-client area that no game code can refuse - did **not** move the
foreground, nor did clicking its client area:

```
--- 1. click the TITLE BAR at (960,139) (OS-handled, cannot be refused by UE) ---
foreground now: 2230506 class='Chrome_WidgetWin_1' title='(4641) Discord | ...'
is the game: False
--- 2. click the CLIENT AREA at (960,320) ---
is the game: False
```

That is the proof that injected mouse **button** events are consumed before the window manager sees
them, while injected **moves** are not: RustDesk runs four processes with an input hook.
`SwitchToThisWindow` does take the foreground, and afterwards `GetGUIThreadInfo` reports the game
thread holding all three:

```
foreground now: 20711550 class='UnrealWindow' title='NightWithGrandpa  '
is the game: True
game thread: active=20711550 focus=20711550 capture=20711550
```

So the input that *does* arrive is arriving at a focused window, and every later claim is not a
foreground artefact.

**Hover works, and it is the instrument that never lied.** The pointer reaching a row repaints
**35 520-36 824 px** of the menu band; a miss repaints **120-182 px**. Two rows measured against
each other are disjoint:

```
parked vs play    : 35642 px
parked vs settings: 35582 px
play vs settings  : 71102 px    <- about 2x, i.e. two different rows
```

Row geometry in client coordinates, read off the captures (the `PrintWindow` bitmap is the whole
window, so `client y = image y - 31`): `Играть` **137..167**, `Настройки` **169..197**, `Выход`
**202..231**.

**The press is delivered and the release is refused.** A press on the row renders a distinct
pressed state (**35 472 px** away from the hover state), and the release clears it - so both
messages are reaching the widget. The click still never fires, and the engine says why:

```
SButton.cpp:403  FReply SButton::OnMouseButtonUp(...)
SButton.cpp:408    const bool bMeetsPressedRequirements = (!bMustBePressed || (bIsPressed && bMustBePressed));
SButton.cpp:424    bool bEventOverButton = IsHovered();
SButton.cpp:431    if ( bEventOverButton ) { ... Reply = ExecuteOnClick(); }
```

`ExecuteOnClick` is gated on the button being **hovered at the instant of the release**. Six
instruments were tried against that gate, and all six are recorded because the negative is the
finding:

| # | Instrument | Result |
|---|---|---|
| 1 | real `mouse_event` press+release, zero gap | pressed, no click |
| 2 | `SendInput` press+release | pressed, no click |
| 3 | posted `WM_LBUTTONDOWN`/`UP`, 0 / 20 / 200 ms apart | pressed, no click |
| 4 | real move between press and release (re-arms hover) | row went red -> bright, i.e. **the move cancels the press** |
| 5 | posted move between press and release (no warp possible) | pressed, no click |
| 6 | `SendInput` as one burst of move+press+release | hover never landed (cursor warp), no click |

The keyboard path was tried too, because it has **no hover requirement**:

```
SButton.cpp:293  FReply SButton::OnKeyDown(...)
SButton.cpp:296    if (IsEnabled() && ...GetNavigationActionFromKey(InKeyEvent) == EUINavigationAction::Accept)
SButton.cpp:303      Reply = ExecuteOnClick();
```

and the front end does give a row real keyboard focus (`GNMenuWidget.cpp:2650`
`RowButton->SetUserFocus(OwningPlayer)`, from `ApplySlateFocus()` which is called when the menu is
built at `:2685`). Posted keys demonstrably reach the window - **Escape changed 1 806 px inside rows 150..290** (5 359 px across the wider band 90..290 - the same event over a bigger region) - but Enter, Space, Down and Up each changed **120-182 px**, which is the noise floor:

```
  Enter        scene changed 0 px vs the menu baseline
  Space        scene changed 0 px vs the menu baseline
  Down         scene changed 0 px vs the menu baseline
  ...
  Escape changed 5359 px of the menu band
```

**Why this is recorded as UNPROVEN rather than as a defect.** Two mechanisms fit every measurement
and they are not separable from outside the process:

- **(A)** the release is refused at `SButton.cpp:431` because `IsHovered()` is false at that
  instant - an artefact of synthetic input, which would mean a human click works and the build is
  fine;
- **(B)** the click fires, `ConfirmPlay` (`GNMenuSystem.cpp:941-963`) refuses, and the menu stays
  with the world paused - a real product bug in the packaged front end.

A started night would distinguish them (scene drift > 5000 px), which is why 6.3's control was
worth taking. **One real click from a human separates (A) from (B) in about two seconds**, and
that is the single highest-value follow-up on this build.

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
   `GetForegroundWindow` rather than assumed.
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
| 9 | **Activate with `SwitchToThisWindow`, never with a click or `SetForegroundWindow`** | Measured: `SetForegroundWindow` is refused, and a click - even on the OS-drawn title bar - cannot take the foreground on this desktop, because injected button events are consumed before the window manager sees them. `SwitchToThisWindow` takes it and the game thread then holds active, focus and capture (6.4) |
| 10 | **Never send a press without a verified landing and a measured hover** | The cursor warps for the first ~9 s and lands 100+ px away from the request without any error. Every press is now gated on `GetCursorPos` reading back the requested point and on a >=8000 px row repaint; "the press arrived" is proven by the pressed state rendering (6.4, 6.6) |
| 11 | **Report the packaged night as UNPROVEN, not as working and not as broken** | The front end renders, the pause is real, and no synthetic instrument can activate a row; both remaining explanations (a Slate hover gate on synthetic input, or a genuine refusal inside `ConfirmPlay`) fit every measurement. Shipping compiles logging out, so the pixels are the only output - a claim either way would be a guess dressed as a result (6.4) |
| 12 | **Capture with `PrintWindow(PW_RENDERFULLCONTENT)`, not a screen-region grab** | A screen-region grab returns whatever is on top, which is how a console window became "the game renders nothing" (5.6). `PrintWindow` renders the window's own content into the bitmap, so an occluded window still yields its real frame, and the title bar's presence is what lets client coordinates be derived (`client y = image y - 31`) |
