# Cook wrapper receipt -- `_staging/w8b_build.ps1`

Lane: W8b, 2026-12-07. Read-only-plus-one-file: no cook, no build, no editor, no commit.
Sibling of `_staging/w48_beta1_build.ps1`, written because that script's line 18 points
RunUAT at a directory that is empty.

## 1. The defect being corrected

| | |
|---|---|
| `_staging/w48_beta1_build.ps1:18` | `$uat = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat'` |
| Measured 2026-12-07 | `C:\Users\Ignat\UE5.8` exists and is **empty** (0 entries, `ls -la` = `.` and `..` only). The batch file does not exist there. |
| Actual engine | `E:\fortnite\UE_5.9` (`NightWithGrandpa.uproject:3` reads `"EngineAssociation": "5.9"`) |
| Corrected `$uat` | `E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat` |

## 2. Files owned / written by this lane

| File | Status |
|---|---|
| `E:\GNight\_staging\w8b_build.ps1` | NEW, 99 lines, ASCII-only |
| `E:\GNight\_staging\roadmap\cook_script_receipt.md` | NEW (this file) |
| `E:\GNight\_staging\w8b_dry.log` | NEW, dry-run log artifact |

Nothing else was touched. No project file, config, source or content edit.

## 3. argv carried over from w48:30-46, verbatim

The array below is byte-for-byte the w48 array; only the `$uat` path changed.

| # | Argument |
|---|---|
| 1 | `BuildCookRun` |
| 2 | `-project=E:\GNight\NightWithGrandpa.uproject` |
| 3 | `-noP4` |
| 4 | `-platform=Win64` |
| 5 | `-clientconfig=$Config` |
| 6 | `-build` |
| 7 | `-cook` |
| 8 | `-stage` |
| 9 | `-pak` |
| 10 | `-archive` |
| 11 | `-archivedirectory=$Archive` |
| 12 | `-map=/Game/GrandpaNight/Maps/L_ParkNight+/Game/GrandpaNight/Maps/L_FactoryNight+/Game/GrandpaNight/Maps/L_TowerNight+/Game/GrandpaNight/Maps/L_HomeDawn` (built by the same `+=` concatenation as w48:25-28) |
| 13 | `-unattended` |
| 14 | `-utf8output` |
| 15 | `-nocompileeditor` |

Proxy handling carried over (w48:21-23): `$env:HTTP_PROXY = ''`, `$env:HTTPS_PROXY = ''`,
`$env:NO_PROXY = '127.0.0.1,localhost,::1,[::1]'`.

Log protocol, per brief: `START <ISO timestamp> ...` written with **replace** (`Set-Content`),
then `CMD <uat> <argv>` appended, then UAT output appended, then `EXITCODE=<code>` and
`exit $code`. Two deliberate differences from w48, both additive/defensive: the log is
written **UTF-8** (w48 wrote ASCII, which mangles the `-utf8output` stream), and `-DryRun`
plus an absolute-path check on `-Archive` are new parameters.

## 4. Parameters

| Parameter | Type | Notes |
|---|---|---|
| `-Config` | string, default `Shipping` | passed as `-clientconfig=$Config` |
| `-Archive` | string, **mandatory** | absolute path enforced via `[System.IO.Path]::IsPathRooted`; a relative path throws |
| `-Log` | string, **mandatory** | log file path |
| `-DryRun` | switch | prints the command, checks three paths, starts no process |

## 5. Validation (this session, 2026-12-07)

### 5.1 AST parse

```
AST_ERRORS=0
```

Command: `[System.Management.Automation.Language.Parser]::ParseFile("E:\GNight\_staging\w8b_build.ps1", ...)`
under PowerShell 7. **0 parse errors.**

### 5.2 Path existence (as reported by `-DryRun`)

| Check | Result |
|---|---|
| `RunUAT.bat` at `E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat` | EXISTS (4937 B, Nov 26 01:12) |
| `.uproject` at `E:\GNight\NightWithGrandpa.uproject` | EXISTS (2165 B, Nov 30 19:12) |
| Engine-derived `UnrealPak.exe` at `E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealPak.exe` | EXISTS (160184 B, Nov 26 01:12) |

`ENGINE_DIR` is derived from the UAT path (`Split-Path` x3), so the two cannot drift.

### 5.3 DryRun output, verbatim

Invocation:

```
pwsh -NoProfile -ExecutionPolicy Bypass -File E:\GNight\_staging\w8b_build.ps1
     -Archive E:\GNight\_ship\Roadmap -Log E:\GNight\_staging\w8b_dry.log -DryRun
```

Output:

```
BEFORE=0
DRYRUN -- no cook, no UAT process will be started
ENGINE_DIR E:\fortnite\UE_5.9\Engine
EXISTS  RunUAT.bat E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat
EXISTS  uproject E:\GNight\NightWithGrandpa.uproject
EXISTS  UnrealPak E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealPak.exe
CMD E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat BuildCookRun -project=E:\GNight\NightWithGrandpa.uproject -noP4 -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -archive -archivedirectory=E:\GNight\_ship\Roadmap -map=/Game/GrandpaNight/Maps/L_ParkNight+/Game/GrandpaNight/Maps/L_FactoryNight+/Game/GrandpaNight/Maps/L_TowerNight+/Game/GrandpaNight/Maps/L_HomeDawn -unattended -utf8output -nocompileeditor
CHILD_EXIT=0
AFTER=0
```

### 5.4 No RunUAT process spawned

`BEFORE=0`, `AFTER=0` -- the snapshot counts `UnrealPak.exe` processes, `cmd.exe` whose
command line contains `RunUAT`, and `dotnet.exe` whose command line contains `AutomationTool`.
Zero before, zero after, and `CHILD_EXIT=0`.

### 5.5 Dry-run log artifact

`_staging/w8b_dry.log` contains exactly two lines (replace semantics proven, no inherited lines):

```
DRYRUN 2026-12-07T15:17:29.9723894+05:00 config=Shipping archive=E:\GNight\_ship\Roadmap (no UAT process started)
CMD E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat BuildCookRun ... -nocompileeditor
```

### 5.6 Mandatory parameter is enforced

Invoking with `-DryRun` and no `-Archive` fails during parameter binding with the standard
`missing mandatory parameters: Archive` error; no process starts. (The harness console
rendered the Russian-locale message text as `?????`; the binding failure itself is the
observed behavior.)

## 6. UNVERIFIED -- what this lane did NOT do

| Item | Why |
|---|---|
| The first real cook | Out of scope for this lane by brief. **Nothing here proves BuildCookRun succeeds**; only that the wrapper parses, resolves the right engine, and does not mis-spawn. |
| UAT exit-code semantics | The wrapper forwards `$LASTEXITCODE` and exits with it, as w48 did. Whether UAT returns 0 on a successful archive was not exercised. |
| `-Archive` directory creation | `E:\GNight\_ship\Roadmap` does not need to exist for the dry run; whether UAT creates it on a real run is untested. |
| UTF-8 log vs UAT output encoding | Choice documented above; not yet observed against real UAT output containing non-ASCII. |
| 5.9 cook viability generally | Separate lanes (build/toolchain) own that question. |
