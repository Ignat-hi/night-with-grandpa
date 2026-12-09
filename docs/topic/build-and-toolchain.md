# Build and toolchain

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> **Truth pass 2026-12-09** at HEAD `820b5bf`, against the status of record
> [`docs/ROADMAP.md`](../ROADMAP.md). Every figure below was re-derived from a file read in this
> session unless it is explicitly labelled **history** or **UNVERIFIED**. Where a number moves per
> build (link response files, DLL size, asset counts, crash bundles), the date is part of the number.
> Related: [`tooling-contracts.md`](tooling-contracts.md) · [`known-false-claims.md`](known-false-claims.md)

## 1. Engine and project

- **UE 5.9 at HEAD** (measured 2026-12-09), `++UE5+Release-5.9`, CL **60738873** —
  `E:\fortnite\UE_5.9\Engine\Build\Build.version` reads
  `"MajorVersion": 5, "MinorVersion": 9, "PatchVersion": 0, "Changelist": 60738873,
  "BranchName": "++UE5+Release-5.9"`. The project declares it:
  `NightWithGrandpa.uproject:3` `"EngineAssociation": "5.9"`, and
  `Binaries/Win64/GrandpaNightEditor.target` embeds `"MajorVersion": 5, "MinorVersion": 9,
  "PatchVersion": 0, "Changelist": 60738873` plus `"BuildSettingsVersion": "V8"`.
- **Install:** `E:\fortnite\UE_5.9` (CL 60738873). ⛔ **`C:\Users\Ignat\UE5.8` exists but is an
  EMPTY directory** (re-measured 2026-12-09: `ls -la` shows only `.`/`..`) — **there is no 5.8
  engine tree on this machine**, so no 5.8 source is readable at HEAD. The 5.8-era string — **UE
  5.8.3**, `++UE5+Release-5.8`, CL **58210709** — is **historical (pre-`ce1fa9e`)**. The old note
  stands as history: the Epic Launcher upgraded it on **2026-09-20**, several docs lagged, and
  **"5.8.2" must not be written** ([`known-false-claims.md`](known-false-claims.md) §20).
- **Editor process:** `UnrealEditor.exe`. Editor MCP server: HTTP **`http://127.0.0.1:8000/mcp`**,
  started with flags `-ModelContextProtocolStartServer -ModelContextProtocolPort=8000`
  (`_staging/rebuild_and_launch.ps1:36`; the w18 stage runner carries the same pair,
  `_staging/roadmap/w18/w18_run.ps1:391-392`). The `ModelContextProtocol` and `AllToolsets` plugins
  are enabled in the `.uproject`.
- ⛔ **Every `-ExecutePythonScript` run boots the PARK, not the map the script believes.**
  `Config/DefaultEngine.ini:3` sets
  `EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight` (re-read 2026-12-09). Any
  script that measures a level must `load_level` explicitly and assert the map name **three
  independent ways** — `get_current_level()`, the engine's own
  `LogPlayLevel: … UEDPIE_0_<Name>` copy line, and a literal `World->GetMapName()` print; the
  working pattern is in every `_staging/levelL_*.json` (`editor_world_name` +
  `map_name_assert`). ⛔ **Load once** — swapping worlds back and forth inside a slate post-tick
  callback leaks (`EditorServer.cpp:1951 "World Memory Leaks: 1 leaks objects and packages"`) and
  killed a verification run. Detail: [`known-false-claims.md`](known-false-claims.md) §45,
  [`tooling-contracts.md`](tooling-contracts.md).
- **C++ classes:** `GNCharacter`, `GNThreat`, `GNGameUserSettings`, `GNVoiceSubsystem`,
  `GrandpaNightGameMode`, `GNGameTypes.h`, plus `GNShotDirector`, `GNAudioDirector`,
  `GNNitCalibration`, `GNUIStatics`, `GNSubtitleWidget`, `GNMenuWidget` / `GNMenuSystem` /
  `GNMenuPlayerController`, `GNNitCalibrationWidget` (`GNNitCalibrationWidget.inl`), and
  **39** test `.cpp` files under `Source/GrandpaNight/Tests/` (measured 2026-12-09; this bullet
  said 30 on 2026-12-07 and 11 for most of the project's life).

### 1.2 The test denominator — current: 356/355/1 and 363/362/1 (2026-12-09)

> ⛔ **These are the counts of record. Never pair the two populations** — the 7-test gap is the
> render roster, which `-nullrhi` never lists.

| Population | Found | Success | Fail | MISSING | Evidence |
|---|---:|---:|---:|---:|---|
| `-nullrhi` | **356** | **355** | **1** | **0** | `_staging/w18merged_nullrhi_runner2.log:27-34` (`found 356 / verdict 356 (Success 355 + Fail 1) / MISSING 0`), red `:45`; log copy `_staging/testrun_w18merged_nullrhi.log.copy` (banner `:2842`; red `:5792`) |
| RHI | **363** | **362** | **1** | **0** | `_staging/w18merged_rhi_runner2.log:43-50`, red `:60`; log copy `_staging/testrun_w18merged_rhi.log.copy` (banner `:3646`; red `:6637`) |

Both were measured on the **merged w18 tree** on 2026-12-09 and both are **equal to HEAD
`29ec890`'s counts exactly**, so the w18 wave is suite-neutral (`docs/ROADMAP.md` §2). The only red
in each population is the documented by-design chase-geometry test
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` (contract:
`Tests/GNChaseTests.cpp`). **History, kept as history:** `-nullrhi` **302/301/1** (gate baseline,
`_staging/testrun_gate_baseline_nullrhi.log.copy:2833`), **287/286/1** (`final2`,
`_staging/testrun_w9_final2_nullrhi.log.copy:2844`), E1's **270/269/1**
(`_staging/testrun_w99e1_nullrhi.log.copy:2850`); RHI **309/308/1** (`w12` render fix,
`_staging/testrun_renderfix3_rhi.log.copy:3608`) and **294/291/3** (`_staging/testrun_rhi_w9_rhi.log.copy:3769`).

**The command and its quoting are load-bearing.** `RunTests` is a **prefix filter**: it matches
`NightWithGrandpa` and `GrandpaNight` only when both are named with a `+` separator —
`-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"`. Use `_staging\run_suite.ps1`,
which carries the quoting and fails loudly on a zero-found filter (trap 5b: an unquoted filter is
split by PowerShell and rebuilt truncated — `GrandpaNight+N` — which matches nothing and sits there
with no error and no count).

**The 5.8-era denominator problem, kept as history (closed 2026-09-30).** The suite once declared
**85** tests in **11** files, of which **16** were rooted `GrandpaNight.*` and were silently skipped
by the old filter; **68** ran and passed. The fix was the `+` separator, not a rename:
`Automation RunTests GrandpaNight+NightWithGrandpa` found **100** tests on 2026-09-30
(`_staging\testrun_full_100.log`). **A green automation run is a statement about the tests that were
found, never about the tests that exist.**

### 1.1 ⚠ The editor MCP silent-reset fix (SOLVED 2026-09-26)

> **If MCP goes silent again, check this file first.**

The editor would start, bind port 8000, and never enter `FEngineLoop::Tick()` — so it never
served HTTP. Cause: `Saved/Autosaves/PackageRestoreData.json` contained `"RestoreEnabled": true`,
and UE tried to restore **54 autosaved packages on the game thread at startup** and never got
there. Fix: `"RestoreEnabled": false` (autosave files themselves were not deleted; original
backed up to `_staging/PackageRestoreData.json.orig`).

**Proven by A/B/A:** `true` → reset, `false` → `HTTP 200` + `Mcp-Session-Id`, `true` → reset.

Full analysis with six refuted hypotheses: `Research/MCP_EDITOR_8000_DIAGNOSIS.md`.
`rebuild_and_launch.ps1` re-arms this on every relaunch (measured 2026-12-09: `:24-33`, UTF-16LE,
no BOM — the same encoding the editor writes).

## 2. Build

### 2.1 Toolchain — MSVC is the only working path

MSVC toolset **14.44.35207**, Windows SDK **10.0.26100.0** — measured in the w18 build banner,
`_staging/w18_build_editor_w1.log:26`:

```
Using Visual Studio 2022 14.44.35230 toolchain
(C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.44.35207)
and Windows 10.0.26100.0 SDK (C:\Program Files (x86)\Windows Kits\10).
```

`/Ox /Ot /GL` compile + `/LTCG` link, with `bAllowLTCG = true` in **both** `Target.cs`
(`Source/GrandpaNight.Target.cs:23`, `Source/GrandpaNightEditor.Target.cs:18` — re-read
2026-12-09; the `:13` this line carried had drifted).

> ⛔ **RETRACTED 2026-10-03 — "full LTO" is REFUTED, not merely unproven.** The earlier wording
> here ("**UNPROVEN** — *no log line shows LTCG running*") is withdrawn and replaced by a
> measurement. **The link response file exists and is regenerated by every link** — it is build
> state, gitignored (`.gitignore:15` `Intermediate/`), so the count dies at the next link and the
> date is part of the number.
>
> 1. ✅ **MEASURED 2026-12-09, on the current rsp — 1 213 objects, and the project side is 33/33
>    `/GL`.** The file is
>    `Intermediate\Build\Win64\x64\GrandpaNight\Shipping\GrandpaNight-Win64-Shipping.exe.rsp`
>    (**145 621 B, sha256 `e7cae92b…78dea`, 1 434 lines, Dec 9 16:58**, tied to the W18 Shipping
>    build — `Binaries/Win64/GrandpaNight-Win64-Shipping.exe`, 191 000 064 B, Dec 9 16:59). It
>    carries **1 213 unique `.obj` = 657 engine modules + 523 engine plugins + 24 project-plugin
>    + 9 project-tree** (3 SharedPCH + 6 `Module.GrandpaNight.N.cpp.obj`), **129 `.lib` tokens
>    (105 unique, zero engine import libraries)**, and **`/LTCG` once at `:15`**, no per-object
>    marker. **All 33 project-owned objects have a surviving compile rsp and all 33 carry `/GL`**
>    (3 SharedPCH directly; 30 through their module `.Shared.rsp` — `/GL` at `:25` in
>    `GrandpaNight.Shared.rsp`). The **1 180 engine-tree
>    objects have no surviving compile rsp** — their `/GL` status is **UNKNOWN, not proven
>    non-LTCG**.
> 2. **History (the 2026-12-07 receipt):** on the previous rsp (Dec 6 19:20, 150 427 B, 1 475
>    lines) the same analysis measured **1 254 unique `.obj`** — 657 + 523 + 57 + 17 — with
>    **74 of them** having a surviving compile rsp, all 74 `/GL`. The engine-tree population was
>    the same **1 180** then and now. ⛔ The 1 161 / 1 162 / 1 165 values are three
>    **2026-10-04 snapshots of this same file** (`BUILD_REPORT.md:1699-1714`, `:2681`), and the
>    **1 126 non-LTCG / 35 LTCG** split sums to the retired 1 161 — do not repair it by
>    arithmetic. Receipt: `_staging/roadmap/lto_count_receipt.md`.
> 3. ⚠ **`/O2` appears ZERO times in the current rsp.** The optimisation flags are **`/Ox /Ot`**.
>    **"Whole-program optimised" therefore does not mean `/O2` and must never be quoted as if it
>    did.**
>
> **Write it as: "the project module is whole-program optimised; LTO does not span the engine."**
> The engine boundary is structural, not a count: engine code arrives as **1 180 `.obj` files**,
> not as import libraries, so it is outside the whole-program unit regardless of any per-object
> flag that cannot be read. The bare phrase "full LTO" is not to travel into a summary as a fact.

> ⛔ **RETRACTED 2026-10-03 — "the Shipping link consumes 22 prebuilt engine import libraries" was
> attributed to the WRONG link.** The Shipping link consumes **105 unique libraries, of which ZERO
> are engine modules** (re-measured 2026-12-09). The **22** figure belongs to the **Editor** link
> (`UnrealEditor-*.lib`); its current rsp — regenerated Dec 9 16:44 by the w18 merged build —
> measures **13 `.obj`, 59 unique libs of which 34 are `UnrealEditor-*.lib`, `/LTCG` at `:14`**.
> That number is a moving target (the 2026-12-07 snapshot also read 34), so **never pair an Editor
> count with a Shipping count**. Pointed at the Shipping link, "22 prebuilt engine libraries" read
> as proof that prebuilt third-party code blocks LTO — and that inference is exactly what the
> measurement above replaces.

**Clang is a dead end — do not spend time on it.** Both installed versions (19.1.5 from VS2022,
23.1.1 standalone) fail at link time for the same reason: the engine is built with MSVC, and
the symbol `Windows::GetCurrentThreadId` does not exist in the C++ mangling. Analysis:
`BUILD_REPORT.md` §3.1. (Clang **19.1.5** is nevertheless the lint engine — it runs `clang-tidy`
over the compile database and does not link.)

### 2.1a Build settings — `BuildSettingsVersion.V8` (5.9's latest), landed 2026-12-07

Both targets carried `BuildSettingsVersion.V7` after the 5.9 migration. UBT's enum makes V8 the
5.9 default — re-read 2026-12-09 in
`E:\fortnite\UE_5.9\Engine\Source\Programs\UnrealBuildTool\Configuration\Rules\TargetRules.cs`:
the comment at `:180-182` (*"New defaults for 5.9: TargetRules.IncludeTestsFolder = false,
ModuleRules.bForceIncludeTestsFolder = false"*), `Latest = V8` at **`:189`**, and the derived
getter at **`:689`**. The engine said so at build time:

```
[Upgrade] Using backward-compatible build settings. ... IncludeTestsFolder = false =>
Folders named "Tests" at the root of a module or target are no longer included for compilation ...
[Upgrade] Suppress this message by setting 'DefaultBuildSettings = BuildSettingsVersion.V8;'
in GrandpaNightEditor.Target.cs ...                       <- _staging/w9_build_1.log, 2026-12-07 16:18
```

Both `Source/*.Target.cs` files now set V8 (`GrandpaNight.Target.cs:21`,
`GrandpaNightEditor.Target.cs:16`; the emitted `GrandpaNightEditor.target` records
`"BuildSettingsVersion": "V8"`). Verified the way the engine measures it: the next build re-parsed
the modified target (`Invalidating makefile for GrandpaNightEditor
(GrandpaNightEditor.Target.cs modified)`) and printed **no `[Upgrade]` block at all**
(`_staging/w9_build_sab.log`), with its lint preflight reading **60** project translation units —
**73** on the current tree after the w17/w18 test lanes (`_staging/lint/lint_report.txt:17-18`,
measured 2026-12-09).

What V8 changes here, and nothing else: `IncludeTestsFolder` defaults false for non-Editor
targets, so the Game/Shipping binary stops compiling `Source/GrandpaNight/Tests/`. The Editor
target keeps them unconditionally and the automation runner is `UnrealEditor-Cmd.exe`
(`_staging/run_suite.ps1`), so the suite population is unchanged. No
`bForceIncludeTestsFolder` override exists or is wanted. The C++ standard is untouched: V4 (5.3)
already made Cpp20 the default, and no V6–V8 default line changes it.

### 2.2 The command

```powershell
& "E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat" `
    GrandpaNightEditor Win64 Development `
    -Project="E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022
```

Or the wrapper `E:\GNight\.buildfix\build-msvc.ps1`, or
**`E:\GNight\_staging\rebuild_and_launch.ps1`**, which is the canonical path.

### 2.3 🔨 THE PROCESS TRAP — a live editor holds the Live Coding mutex

This is the most expensive habit in the project and it will be re-hit otherwise.

A running `UnrealEditor.exe` holds the Live Coding mutex, and **every** UBT invocation after it
fails **in under a second**:

```
Unable to build while Live Coding is active. Exit the editor and game, or press Ctrl+Alt+F11
if iterating on code in the editor or game

Result: Failed (OtherCompilationError)
Total execution time: 0.95 seconds
```
<sub>`_staging/build/ubt_full.log:7`, `:9`, `:10`</sub>

**Read that failure mode carefully, because it is actively misleading:**

- It fails in **under a second** (0.95 s measured) — a real compile never is.
- It reports **zero compile errors**. Nothing is wrong with the code.
- It reports `Result: Failed (**OtherCompilationError**)` — a bucket, not a diagnosis.
- The **exit code 6** quoted in an older session briefing is shell-level; **UBT's log does not
  carry exit codes**, so it could not be confirmed from disk. Treat the log text as the
  verified part.

**Why it happens.** A running `UnrealEditor.exe` holds the mutex. Any UBT invocation issued
while it is alive refuses at the top of the run, before the action graph is built.

**⚠ The trap is the *hand-rolled* build issued after the guarded script, not the script.**
`_staging/rebuild_and_launch.ps1` already does the right thing in the right order (line numbers
re-read 2026-12-09):

| Step | Line | What it does |
|---|---|---|
| 1 | `:9-10` | `Get-Process UnrealEditor \| Stop-Process -Force`, then `Start-Sleep -Seconds 6` |
| 2 | `:14` | **then** runs `.buildfix/build-msvc.ps1` |
| 3 | `:19-22` | prints `DLL <n> bytes <date>` — free measurement |
| 4 | `:24-33` | pre-arms `PackageRestoreData.json` to `RestoreEnabled: false` (UTF-16LE, no BOM) |
| 5 | `:36-51` | relaunches the editor with MCP flags, then polls for a real `HTTP 200` |

**The order, in full: kill → build → relaunch.** Do not use Live Coding for a change that
touches `Build.cs` or module dependencies — a dependency change cannot be hot-patched, and the
editor refuses the whole UBT run rather than doing the part it could.

**Read the result line, not the exit code alone.** `Result: Succeeded` + a plausible wall time
(single digits for a link, tens of seconds for a full compile) is a build. `Failed
(OtherCompilationError)` in under a second means step 1 was skipped.

### 2.4 Latest green build — 2026-12-09

**Editor:** `_staging/w18_build_editor_w1.log:178` `Result: Succeeded` (log mtime 2026-12-09
16:48; the DLL was written at 16:47). **Shipping:** `Binaries/Win64/GrandpaNight-Win64-Shipping.exe`
**191 000 064 B**, Dec 9 16:59, sha256 **`a47b7fe9…2e99f`** — measured this session.
**Release archive:** the W18 recook landed in `_ship\W18` — `BUILD SUCCESSFUL`, `EXITCODE=0`
(UAT log `_staging/roadmap/w10a/cook_w10a_Shipping.log:2722`/`:2725`,
`BuildCookRun time: 2299.17 s`), with its own measured artifacts in §2.4c below.

#### 2.4a The 5.8-era receipt, kept as history

> ⛔ **The receipt below is 5.8-era (late September).** `_staging/build/ubt_direct.log:53`
> `Result: Succeeded`; `:54` `Total execution time: 11.17 seconds`. A **link-only** pass:
> `[1/2] Link [x64] UnrealEditor-GrandpaNight.dll`,
> `[2/2] WriteMetadata GrandpaNightEditor.target` — the makefile was invalidated because
> `GrandpaNight.Build.cs` had been modified (`ubt_direct.log:7`).

⚠ **That log alone does not prove the new code compiled.** The proof that all four new pairs
(`GNShotDirector`, `GNAudioDirector`, `GNNitCalibration`, `GNUIStatics`) compile *and link* is a
separate 42-second pass that reported `Generated code is up to date.` / `Target is up to date` /
0 actions (`C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt:41-43`).

⚠ **`Log.txt` is overwritten by every UBT run.** The link pass's own log did not survive.
`ubt_direct.log` and `ubt_full.log` are stdout redirections and are all that is left.
**Always redirect UBT output to a file.**

#### 2.4b The cook/pak/archive command and its two host switches

The driver is `_staging/roadmap/w10a/cook_pack.ps1` (UAT `BuildCookRun -build -cook -stage -pak
-archive`). **Two host switches are required on this machine, both measured 2026-12-09**
(`cook_pack.ps1:81-105`), and they live in one argument:

```
-AdditionalCookerOptions=-DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal) -SkipZenStore
```

1. **`-DDC=(…)`** — without it the cook's `UnrealEditor-Cmd` fatals at boot with
   `[DerivedDataCacheFactory.cpp] [Line: 357] Unable to use cache graph 'Installed' because it has
   no writable nodes available`, after `ZenLocal: Unable to reach ZenServer HTTP service at
   [::1]`. Cause: the Installed graph's only writable nodes are Zen, and **this host's IPv6
   loopback stack is down** (`ping -6 ::1` → `General failure`, 100 % loss; measured 2026-12-09 —
   the same host defect the editor lanes hit). The PAK graph list is the one every passing editor
   run already uses; PAK nodes serve the prebuilt engine shader cache, no Zen, no IPv6.
2. **`-SkipZenStore`** — with the DDC fixed, the full cook then dies in the pak stage at
   `ZenStoreWriter.cpp:497` `Failed to delete oplog on the ZenServer`: the IoStore writer talks to
   the auto-launched ZenServer at `[::1]:8558`. The cooker honours the switch —
   `E:\fortnite\UE_5.9\Engine\Source\Editor\UnrealEd\Private\Commandlets\CookCommandlet.cpp:474`
   `!Switches.Contains(TEXT("SkipZenStore")) && (...)` — dropping
   `ECookByTheBookOptions::ZenStore` and cooking IoStore locally, the engine's own supported legacy
   path (`CopyBuildToStagingDirectory.Automation.cs:6565`).

Both reach the cooker because UAT appends `AdditionalCookerOptions` verbatim to the `-run=cook`
command line; the successful attempt's cooker line is visible at UAT log `:36` and carries both.
Attempts 1 and 2 both exited **25** (`Error_UnknownCookFailure`) with both artifacts MISSING;
attempt 3 (17:30:34→18:08:54 local) succeeded. ⛔ `au.compression.AsyncCompression=0` was measured
**not** to be the fix for a related crash band.

#### 2.4c What `_ship\W18` contains, measured 2026-12-09

| Artifact | Measured (this session) |
|---|---|
| launcher `_ship/W18/Windows/GrandpaNight.exe` | **174 080 B** — a GUI-subsystem forwarder |
| staged `…/NightWithGrandpa/Binaries/Win64/GrandpaNight-Win64-Shipping.exe` | **191 000 064 B**, sha256 `a47b7fe9…2e99f` — **byte-identical to the built binary** (both hashes re-run in this session) |
| `pakchunk0-Windows.pak` | **12 544 539 B** |
| IoStore | `pakchunk0-Windows.ucas` **737 215 904 B**, `.utoc` **507 016 B**; all four maps present in the `.utoc` (1 hit each) |
| packaged smoke | `alive_after_60s=True`, window title empty, abslog absent (Shipping compiles logging out — an UNVERIFIED marker, not a failure), `menu_lines=0` |

⛔ **What this does NOT prove: a packaged night over `_ship\W18`.** The smoke shows only that the
launcher starts, survives 60 s and owns a GUI subsystem; driving a night needs the w92 desktop-use
input automation and is **owed**. **History:** the 2026-12-07 waypoint archive `_ship\Roadmap`
(395 files / 1 845 358 436 B, exe 190 890 496 B sha256 `EF5596A4…4137`) is superseded by this
recook and must not ship; `Roadmap_attempt1` must not ship either.

### 2.5 Seven build defects — the traps

From `BUILD_REPORT.md` §0.12.3. The two *opposite* rules are the whole lesson:

- **`TObjectPtr` is a STRONG handle — test it as a pointer.** It has no `IsValid()`; `if (Comp)`
  is the test. (row c)
- **`TWeakObjectPtr::operator bool` is DELETED in 5.9 (unchanged from 5.8)** — re-read 2026-12-09
  at `E:\fortnite\UE_5.9\Engine\Source\Runtime\CoreUObject\Public\UObject\WeakObjectPtr.h:276`
  `explicit operator bool() const = delete;` — so it needs **`.IsValid()`**. (row d)
- **A missing `Build.cs` entry is a LINK error, not a compile error.** (row g) Every `.cpp`
  compiles clean, IntelliSense is silent, header review is silent, and the only instrument that
  ever finds it is the linker reporting `LNK2001`. **This is the row to remember** — it escapes
  source review entirely.

### 2.6 DLL size — retired figures

⛔ **5 411 328 B / mtime 2026-12-07 09:57 is retired.** The current DLL at HEAD is
**6 339 072 B, mtime 2026-12-09 16:47** — measured this session
(`Binaries/Win64/UnrealEditor-GrandpaNight.dll`), and it is the w18 merged 5.9 build. Also
retired, do not cite the old sizes: `700 416` (26.09 13:41:18), `701 440` (no source at all),
`459 264` (25.09 21:25:39), `1 007 616` (2026-09-27 14:33:13). Provenance: `BUILD_REPORT.md`
§0.12.2.

Close future sizes with
`Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll | Select Length, LastWriteTime`
— or just read it from the next `rebuild_and_launch.ps1` run, which prints `DLL <n> bytes <date>`
itself (`:19-22`).

### 2.7 The lint gate — hardened 2026-12-07, load-bearing, and it gates every build

`.buildfix/lint.ps1` is a **clang-tidy gate over the compile database**, run as the build
preflight. Re-verified 2026-12-09: **52 920 B, mtime 2026-12-07 20:10, sha256
`131adfe5…77fda88`** — frozen, and `.clang-tidy` was not touched (`6f1c7138…`). Receipt:
`_staging/roadmap/lint_gate_fix_receipt.md`.

What it guarantees:

- **Path-scoped verdict.** Only diagnostics under `Source/GrandpaNight` gate; out-of-scope rows
  are recorded (`OutOfScope:` line) and do not fail the run. Relative paths resolve against the
  DB's compile directories.
- **Response-file staleness.** Every `@"..."` in the DB — and recursively inside each response
  file — is walked; if the newest rsp is newer than the DB, the DB is stale and is regenerated
  (or the run warns under `-AllowStaleDb`). Measured: real DB `roots=145 expanded=171`
  (2026-12-07), `ResponseFiles: 184` on the 2026-12-09 merged tree.
- **BROKEN-DB guard, exit 5.** Two independent triggers, both distinct from a finding: an
  **engine-header flood** (`OutOfScope >= -EngineNoiseLimit`, default 10) or a **mid-run DB
  rewrite** (DB `LastWriteTimeUtc` changes between start and finish). The run then prints
  `LINT GATE: BROKEN DB, not findings` / `Verdict: BROKEN-DB` and `BrokenDb: True`, and never
  prints `PASS`.
- **Concurrency lock.** A named kernel mutex `Local\NightWithGrandpa.LintGate` is taken around
  the decide-and-regenerate section; a second gate waits up to `-LockTimeoutSeconds` (default
  600) and then fails closed with `Verdict: LOCKED`, exit 5. A kernel object cannot be left held
  by a crashed run, unlike a lock file.
- **Fail-closed completeness.** Every `.cpp` under `SourceRoot` must be in the DB, or the run
  reports `INCOMPLETE-DATABASE` and exits 2.
- **Exit codes:** `0` clean · `1` real findings · `2` no/incomplete DB · `3` runner error ·
  `4` toolchain · **`5` BROKEN-DB / LOCKED — a broken instrument, never a statement about the
  code.**

**Real-tree results.** The guarded gate's final 2026-12-07 run measured **PASS, 0 findings,
`OutOfScope: 0`, `FilesLinted: 60/60`, `BrokenDb: False`, exit 0**
(`_staging/roadmap/lintfix/guard_final.report.txt:3-22`, `GeneratedUtc 2026-12-07T15:13:49Z`).
The **latest** real-tree run — the merged w18 tree — measures **PASS, 0 findings, 73/73 files,
`ResponseFiles: 184`, `BrokenDb: False`, exit 0** (`_staging/lint/lint_report.txt:3-22`,
`GeneratedUtc 2026-12-09T11:44:31Z`). The 60 → 73 growth is the w17/w18 test files.

**Load-bearing, proven on temp copies:** injected null dereference → **exit 1**, naming
`clang-analyzer-core.NullDereference`; restored → **exit 0**; a 1-diagnostic engine-header flood
at `-EngineNoiseLimit 1` → **exit 5** `BROKEN-DB` (`lint_gate_fix_receipt.md` §4.1-§4.3). The
private DB the clean run used and the canonical `_staging/lint/compile_commands.json` are
**byte-identical** (sha256 `7a9e5467…`), so the PASS certifies the canonical DB's content.

⛔ **`-RefreshDb` before every lint is mandatory** (`lint.ps1:90` switch, `:843-845`). The
2026-12-07 17:43 "45 findings" red was a **broken instrument**: all 145 DB entries are
`clang-cl.exe @"<TU>.obj.rsp"`, the flags live in those rsp files, and the MSVC build rewrites
them in place — a gate run against a DB generated before a build compiles under flags the DB
was not generated with. The gate must also run under **`pwsh` 7**: under Windows PowerShell 5.1,
`Start-Process -PassThru` leaves `ExitCode` empty and the gate reports `TOOLCHAIN-ERROR`.

## 3. Crash inventory — 92 bundles / 66 processes (re-counted 2026-12-09); the 28.09/30.09 snapshot is history

### 3.0 The current population — 2026-12-08 triage plus the 2026-12-09 delta

**The 2026-12-08 triage** (`_staging/roadmap/ensure_triage_2026-12-08.md`, read-only lane; every
bundle parsed from its own `CrashContext.runtime-xml`) re-measured the population as **84 bundle
files / 58 distinct process GUIDs / 7 distinct defects — 81 Ensure, 2 Crash, 1 OutOfMemory,
0 Assert, 0 GPUCrash**, with every bundle engine **5.8.4**
(`++UE5+Release-5.8-CL-58902052`), i.e. pre-migration.

**Re-counted 2026-12-09 for this pass:** **92 bundle files / 66 process GUIDs**, at
**78 `_ship\Beta1Dev` + 2 `_ship\Beta0Dev` + 11 `Saved\Crashes` + 1 `_staging\w45_crash_optix`**.
The delta is **eight 5.9-era bundles** (`EngineVersion 5.9.0-60738873+++UE5+Release-5.9`), all
dated 2026-12-09 in `Saved\Crashes`, and every one is an **environment failure already recorded
in `docs/ROADMAP.md` §4**, not a new product defect:

| Time (local) | Type | Message | Process | Attribution |
|---|---|---|---|---|
| 13:06 | Assert | `DerivedDataCacheFactory.cpp:357` — cache graph 'Installed' has no writable nodes | `UnrealEditor` | the IPv6-down ZenLocal host defect |
| 16:49 | Assert | same DDC:357 | `UnrealEditor-Cmd` | same |
| 16:50 | Assert | same DDC:357 | `UnrealEditor-Cmd` | same |
| 17:00 | Assert | same DDC:357 | `UnrealEditor-Cmd` | cook attempt 1 |
| 17:12 | Assert | `ZenStoreWriter.cpp:497` `Failed to delete oplog on the ZenServer` | `UnrealEditor-Cmd` | cook attempt 2 |
| 15:37 | Crash | `EXCEPTION_ACCESS_VIOLATION writing address 0x24` | (E8 import burst) | w18 E8 runs 4-6, fresh-DDC build burst — `_staging/roadmap/w18/logs/w18_e8_import_20261209-103733Z.log.copy` (10:37:33Z = 15:37 local) |
| 15:46 | Crash | same AV writing 0x24 | (E8 import burst) | same |
| 15:48 | Crash | same AV writing 0x24 | (E8 import burst) | same |

So the current type totals are **81 Ensure · 5 Assert · 5 Crash · 1 OutOfMemory · 0 GPUCrash =
92**, and the eight new bundles are **not** part of the 84's 5.8-era defect set. The D1-D7 defect
table below is the triage of the 84 and is unchanged:

| id | Defect | Bundles | Class |
|---|---|---|---|
| **D1** | Chaos Cloth non-finite sim data (`bSimDataIsFinite`) | 46 | already diagnosed (w98/w30); last bundle 2026-11-07, constraint authoring landed 2026-11-08, **packaged unverified** |
| **D2** | **Audio components outered to the World survive `CleanupWorld`** — all `L_ParkNight` | 20 | **(c) PRODUCT — fixed-in-source, packaged verification owed.** The pre-fix path was `GNAudioDirector.cpp:2213` `NewObject<UAudioComponent>(World)` + `:2216` `bAutoDestroy=false`, with `FWorldDelegates::OnWorldCleanup` appearing **0** times. **Re-measured 2026-12-09:** the director now subscribes at `GNAudioDirector.cpp:492-493` (`OnWorldCleanup.AddUObject(this, &UGNAudioDirector::HandleWorldCleanup)`), handles at `:556`, and unsubscribes at `:549`; `Tests/GNAudioWorldCleanupTests.cpp` (373 lines) landed with it in `29ec890` (w20 wave 3). ⚠ `docs/ROADMAP.md` GAP-13 still says "D2 OPEN … no fix attempted" — that sentence predates `29ec890` and is stale |
| **D3** | Procedural-wave payload width ≠ declared format (`QueueAudio`) | 14 | **(c) PRODUCT — fixed-in-source (December change), unproven at runtime.** The packaged Nov binary contains 0 `GNFloatProceduralWave`, so it predates the fix |
| **D4/D5** | Interchange ensure + access violation, one process, 12 s apart | 2 | **(b) INSTRUMENT** — unscoped `ResavePackages` commandlet; attempt 3 (scoped) was green |
| **D6** | Cook OOM at 707/861 packages | 1 | (d) external / already diagnosed — commit/page-file exhaustion |
| **D7** | Shipping delay-load `OptiXDenoiseBase.dll` never staged | 1 | (a) diagnosed + fixed |

⛔ **The inherited 36 are gone from `Saved\Crashes`.** That folder held 3 bundles when the triage
was written (2026-12-06/07, 5.9-migration era); it now holds **11** (the eight above plus the two
2026-12-06 Interchange bundles and one 2026-12-07 OutOfMemory). A string sweep across the 84
5.8-era contexts for the four signatures the old inventory named (`RF_ClassDefaultObject`,
`InvocationList`, `PipelineStateCache`, `ScriptDelegates.h`) returned **0**. The honest register
entry for those four is **"pruned, not triaged"** — they cannot be triaged from disk because they
are not on disk.

**The two `GPUCrash` bundles from 14.09 are also not on disk** — **0 `.nv-gpudmp` files exist
anywhere in the tree** (re-measured 2026-12-09). They survive only as decoded JSON under
`_staging\aftermath\` and are analysed in `Research\gpu_crash_decode_2026-10-01.md` (§3.2).

### 3.1 The 28.09/30.09 snapshot, kept as history

`Saved/Crashes/` held **7 real bundles** when this section was written
(`glob Saved/Crashes/*/CrashContext.runtime-xml` → exactly 7). **By 30.09 the count was
re-measured at 15, each with a `.dmp`.** The honest formulation is **"stable AFTER the startup
crashes of 14.09"**, not "there were no crashes."

⚠ **The two counts are both correct for their dates and the heading now says so.** Do not
inherit either number — recount.

| Time | `CrashType` | Message / artefact |
|---|---|---|
| 14.09 02:27 | `Crash` | `EXCEPTION_ACCESS_VIOLATION` reading `0x0b8` |
| 14.09 02:38 | `Assert` | `Fatal error: PipelineStateCache.cpp] [Line: 730]` |
| 14.09 02:51 | **`GPUCrash`** | `D3D12.0.2026.09.14-02.51.07.nv-gpudmp`, `D3DDeviceRemovedReason -2005270522` |
| 14.09 03:02 | `Crash` | `EXCEPTION_ACCESS_VIOLATION` reading `0x0` |
| 14.09 03:14 | **`GPUCrash`** | `D3D12.0.2026.09.14-03.14.52.nv-gpudmp`, `-2005270522` |
| 15.09 10:07 | `Ensure` | `InvocationList[ CurFunctionIndex ] != InDelegate` — `ScriptDelegates.h:1551` |
| **26.09 05:03** | **`Assert`** | the seventh, newest, and the only one after 15.09 |

> ⚠ **The seventh bundle changes the diagnosis, not just the count.** It has `RHI.DRED=true`,
> whereas **both** GPU dumps were taken **with Aftermath but without DRED**
> (`RHI.DREDHasBreadcrumbData=false`) — which is exactly why there are no command-list
> breadcrumbs and no allocation history. The old claim "DRED was never enabled" is **wrong**;
> what is true is that **the two dumps that would have settled it were taken before DRED was
> enabled**, and that the later session enabled it and did not crash.
> Both dumps read as **`DEVICE_HUNG`** (`-2005270522` = `0x887A0006` as unsigned 32-bit) in the
> crash context — but the decoded Aftermath JSONs say **`Error_DMA_PageFault`**, which is the
> more specific and now-authoritative reading (§3.2).
>
> The 15.09 `Ensure` is closed by the `IsAlreadyBound` guard at `GNThreat.cpp:1517` (worktree,
> re-read 2026-12-09; the `:1495-1497` this line carried had drifted, and `:51-57` before that was
> the nav-projection comment), which **compiled 25.09 but has never been verified in PIE**
> (`BUILD_REPORT.md` §1.3).
> The 17-hour session in `rt_evidence.md` §45/§73 is real, and it began **after** the GPU
> crashes.

### 3.2 Decoding the two `.nv-gpudmp` — DONE 2026-10-01, and the dumps are gone

**The decoder was installed all along; the commands were never run until 2026-10-01.** They
produced a specific, actionable fault (`Research/gpu_crash_decode_2026-10-01.md`; JSON at
`_staging/aftermath/dump_4FB_0000.json`, 54 716 B, and `dump_802_0000.json`, 54 712 B):

| field | both dumps |
|---|---|
| Driver | **616.92** |
| Device state | **`Error_DMA_PageFault`** |
| Access type | **Write** |
| Client | **Graphics Processing Cluster** |
| Fault type | **Failed to translate the virtual address** |
| GPU virtual address | **0** |
| Adapter | **GA104-A** (the RTX 3070 die); engine reset true, adapter reset false |

A **write** to GPU virtual address **0** that fails to translate is a **null-pointer write on the
GPU**, and two identical signatures 23 minutes apart on one driver are one code path, not
hardware flakiness. A live boot log shows bindless enabled with `Configuration=RayTracing`
(32 768 resource / 2 048 sampler descriptors), which is the configuration in which a descriptor
that resolves to null lands on address 0.

⛔ **The reproduction commands cannot be re-run: the `.nv-gpudmp` files no longer exist.**
Re-measured 2026-12-09: **0** `.nv-gpudmp` anywhere under `Saved`, `_staging` or `_ship`. The
commands below are kept as the record of how the JSON was produced, not as a pending step:

```powershell
$af = 'C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-format.exe'
& $af -j "E:\GNight\Saved\Crashes\UECC-Windows-4AA7F7FC4A17527B5CBAA09B49CF84FB_0000\D3D12.0.2026.09.14-03.14.52.nv-gpudmp"
& $af -j "E:\GNight\Saved\Crashes\UECC-Windows-2A8DF38341C4FB0EE078C19918934802_0000\D3D12.0.2026.09.14-02.51.07.nv-gpudmp"
```

**Residual:** both dumps are driver **616.92**; the `rt_soak_arm1` evidence is driver **617.14**,
so "no crash on the soak" is evidence about a different driver. Whether 617.14 still has this
path is `UNVERIFIED` — a clean soak narrows it, nothing on disk closes it.

## 4. The git recovery repo

**`E:\GNight` is a git repository.** Its `.gitignore` states its own purpose in its header:
recovery of authored work — C++, config, cooked content, docs, and the scripts that generated
the content. It is **not** an archive of every byte on the machine; everything excluded is
either regenerated by a command in the repo or downloadable from a source the docs already
record. ⚠ The header itself still opens *"Unreal Engine 5.8 project"* — a stale label; the tree
is 5.9 (this file, §1).

**"If you add a path, put the reason next to it. 'Excluded' is a claim that someone can
reconstruct it; without a reason it is just data loss."**

Notable exclusions and their stated reasons (line numbers re-read 2026-12-09):
- `Saved/` — editor runtime state, with `!Saved/shots/` kept deliberately as visual evidence
  (`.gitignore:36-37`).
- `Binaries/`, `Intermediate/`, `DerivedDataCache/` — regenerated by UBT/the editor
  (`.gitignore:14-16`); `/_ship/` — packaged output, never source (`.gitignore:21`).
- `.tools/` (`.gitignore:42`) — re-fetchable tool and model trees; `.tts/` (`.gitignore:43`) —
  **raw TTS output**, because the shipped WAVs live in `Audio/Voice` and are tracked. ⚠ The
  `.tts/` comment still says "raw XTTS-v2 output" — a stale label: the voice model is **VoxCPM2**
  (§5, `known-false-claims.md` §33). The exclusion reason is right; the model name in it is not.
- `Plugins/**/Binaries/`, `*.dll`, `*.zip` (`.gitignore:48`) — re-installable from the NVIDIA
  package recorded in `Config/DefaultEngine.ini:389-392` (the comment block + the
  `2026.09.15_UE5.8_DLSS4.5Plugin_v8.8.0.zip, SHA256 05830BA4...E76E0A` record; the `:372` this
  line carried had drifted, and `:308-311` before it was `r.GPUCrashDebugging`/`vr.*`).
- `Audio/Rendered/*.wav`, `Audio/Raw/`, `Audio/QUARANTINE_NONSHIPPABLE/` (`.gitignore:81-93`) —
  the `.md` reports that *measure* the masters stay tracked, so the evidence survives without
  ~740 MB of bulk. **The four `NO`-status commercial tracks must not be in the repo either — the
  repo is shared.**
- `Audio/Voice` WAVs **are** tracked (the TTS output is the source of truth, not an
  intermediate; `Audio/Voice/subtitles.json` is game data, `.gitignore:189`).

⚠ `Content/` is **not** independently restorable: `_staging/animfix/BP_WIRING_PLAN.md:475`
records that there is no `git checkout` for it and the backup is the only restore point
(re-read 2026-12-09: *"`Content/` is not a git repo — there is no `git checkout`. The backup is
the only restore point."*).

## 5. Other tooling

- **Blender 5.2 + blend-ai MCP:** TCP server on `127.0.0.1:9876` (not running at this session's
  check, 2026-12-09). The `execute_blender_code` sandbox blocks `os`, `subprocess`, `open()` —
  scripts are bpy/bmesh/mathutils/math/json only. Scene files: `E:\GNight\Art\WIP\GN_Endo_v*.blend`.
  See [`ai-and-npc.md`](ai-and-npc.md) for the current scene.
- **VLM gate — the gate is native `Read`, and the local model was swapped under the docs.**
  `ask-eyes.ps1` / `llama-server` are **out of the role of mandatory image gate** since
  2026-09-25; the orchestrator looks at renders with **native vision via `read`**.
  - **Runtime state of record (2026-11-26, `_staging/roadmap/host_1_askeyes.md`):** the live
    server was `C:\Users\Ignat\.tools\llamacpp\b12728\llama-server.exe` (PID 15264) on
    `127.0.0.1:8081`, running **Qwen3.5-9B-UD-Q5_K_XL.gguf** + `mmproj-Qwen3.5-9B-BF16.gguf`
    with `-ngl 16 -c 4096 -np 1 --image-min-tokens 1024`; `/props` reported
    `"modalities":{"vision":true,"video":true}`. The hot-path script sends `model =
    "qwen3.5-9b"`. ⚠ **At this session's check (2026-12-09) port 8081 is closed** — the server
    is not running. The in-repo `.tools/ask-eyes.ps1:29` is an older copy that still says
    `model = "qwen3-vl"`.
  - **The skill's own docs are stale and owner-deprioritized:** `SKILL.md` / `REFERENCE.md` still
    describe `qwen3-vl-8b`, llama.cpp `b10950`, CUDA 13.3 and the old `E:\GNight\.tools\` paths
    (`host_1_askeyes.md` §findings). The render gate does not depend on them.
  - **⚠ Lesson worth keeping:** the first qwen3-vl look at `viewport_v5` showed garbage because
    it was an **unframed viewport** (small model in a corner, random angle), not because the
    scene was bad. **Before any render goes on trial: `view_selected` + MATERIAL shading.**
    This rule did not expire with the gate.
  - **VRAM policy:** 8 GB. With UE5 open, llama.cpp offloads the layer tail to RAM and works.
    Heavy inference → close UE5. Ollama is kept as a text-LLM fallback
    (`E:\GNight\.tools\ollama\`), but **vision via Ollama does not work in v0.34** — the
    Modelfile does not support mmproj. Vision = llama.cpp only.
- **MediaPipe venv:** `E:\GNight\.tools\mp-venv\Scripts\python.exe` (mediapipe 0.10.35; import
  `from mediapipe.tasks.python import vision`; `.task` model at
  `E:\GNight\.tools\face_landmarker.task` — both paths re-checked 2026-12-09). Used for 478
  landmarks of `antag.png` → `Art\WIP\antag_landmarks.txt`.
- **TTS — ⛔ the model label was wrong.** The 44 voice lines in `E:\GNight\.tts\` / `Audio\Voice`
  are **VoxCPM2, not XTTS-v2** (established by SHA256). Streamed WAV from disk in
  `GNVoiceSubsystem`. Do not regenerate without reason, and **do not cite the XTTS licence** —
  see `licensing-and-provenance.md`.
- **Proxy:** `http://127.0.0.1:4444` for all external downloads (`curl -x`). GitHub/HF/PyPI work
  through it. Measured open 2026-12-09.
- **LiteLLM proxy / console encoding:** the model stack on this machine routes through LiteLLM on
  `127.0.0.1:4000` (TokenRouter). Its launcher forces `PYTHONUTF8=1` and
  `PYTHONIOENCODING=utf-8` (`C:\Users\Ignat\.config\litellm\litellm-proxy.ps1:50-51`) because the
  Windows console is cp1252 and LiteLLM's box-drawing banner dies with `UnicodeEncodeError`
  before it opens a port. **Set the encoding in the launcher, not after the crash** — the same
  trap applies to any Python CLI that prints non-ASCII.
- **HF token, if needed:** `hf_<REDACTED:rotate+remove-from-history>` (access to unsloth repos).
  ⚠ Flagged 2026-12-09: this was a plaintext credential in a repo pushed to GitHub.
  **REDACTED in the working tree 2026-12-10** (the value here, and any copy of it); it still
  exists in **git history**, so the token must be **rotated** and history cleaned — that is an
  owner decision, and rotation is the only step that actually revokes it.

## 6. Quick commands

```powershell
# Blender (via MCP blend-ai) — is the TCP port alive?
(Test-NetConnection 127.0.0.1 -Port 9876).TcpTestSucceeded

# UE5 editor MCP (should be listening on :8000)
(Test-NetConnection 127.0.0.1 -Port 8000).TcpTestSucceeded

# AUDIT: cvar live? — a boot log CANNOT establish this in either direction.
#         The only correct method is SearchCVars <name> in the editor console.
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'Set CVar \[\[t\.Streamline|dummy variable created'

# AUDIT: the real NVIDIA plugin picture (evidence for rendering-and-dlss.md)
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'PluginBaseDir|DLSS supported|lowLatencyAvailable|NGX DLSS Feature'

# AUDIT: how many assets actually exist (684 .uasset + 4 .umap, measured 2026-12-09)
Get-ChildItem E:\GNight\Content -Recurse -Include *.uasset,*.umap -File | Measure-Object

# AUDIT: how many crash bundles (92 files / 66 processes on 2026-12-09; RECOUNT, do not inherit; see §3.0)
#        Saved/Crashes alone holds 11; _ship/Beta1Dev holds 78.
Get-ChildItem E:\GNight\Saved\Crashes -Directory | Measure-Object

# Decode the two .nv-gpudmp — ALREADY DONE 2026-10-01; the dumps no longer exist (§3.2).
#        The surviving evidence is _staging\aftermath\dump_4FB_0000.json / dump_802_0000.json.

# BUILD — kill the editor FIRST (Live Coding mutex: 0.95 s, zero compile errors)
& "E:\GNight\_staging\rebuild_and_launch.ps1"   # kill -> build -> relaunch, the canonical path
# manual equivalent: Stop-Process -Name UnrealEditor -Force; Start-Sleep 6; then Build.bat … -WaitMutex -2022

# RELEASE — cook/pak/archive with the two host switches (§2.4b)
& "E:\GNight\_staging\roadmap\w10a\cook_pack.ps1"   # -AdditionalCookerOptions=-DDC=(…) -SkipZenStore

# llama-server eyes (if you need it again; currently not running)
# Current runtime per host_1_askeyes.md: C:\Users\Ignat\.tools\llamacpp\b12728\llama-server.exe
#   -m C:\Users\Ignat\.tools\llamacpp\gguf\Qwen3.5-9B-UD-Q5_K_XL.gguf
#   --mmproj C:\Users\Ignat\.tools\llamacpp\gguf\mmproj-Qwen3.5-9B-BF16.gguf
#   -ngl 16 -c 4096 -np 1 --image-min-tokens 1024 --host 127.0.0.1 --port 8081

# Download / state
Get-Content E:\GNight\.tools\ollama\dl-status.txt -ErrorAction SilentlyContinue
Get-Content E:\GNight\.tools\llamacpp\server.log -Tail 12 -ErrorAction SilentlyContinue
```
