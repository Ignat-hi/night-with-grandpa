# packaged_smoke.ps1 — the W8b section 4 packaged-exe smoke harness

Lane: W8b tooling (prep only). Date: 2026-12-07. HEAD at lane start: `b0cb55e` + the
uncommitted release working tree.

Files this lane owns and touched:

- created `E:\GNight\_staging\roadmap\packaged_smoke.ps1` (777 lines, ASCII only, 0 non-ASCII bytes)
- created `E:\GNight\_staging\roadmap\packaged_smoke_dryrun.log` (verbatim Shipping dry-run output)
- created `E:\GNight\_staging\roadmap\packaged_smoke_dryrun_dev.log` (verbatim Development dry-run output)
- created `E:\GNight\_staging\roadmap\packaged_smoke_dryrun_stub.log` (verbatim root-stub dry-run output)
- created this receipt
- created the empty output directory `E:\GNight\_staging\roadmap\shots\` (the harness writes
  every PNG there; the DryRun creates it so the first real run cannot fail on a missing dir)

Nothing else was modified. **No exe was launched, no build, no editor, no commit** — the lane
brief forbids it, and the launch path is therefore `UNVERIFIED` at runtime (see section 5).

## 1. Purpose

`_staging/roadmap/w8b_release_build_brief.md` section 4: launch the archived exe (bounded),
confirm the main menu renders, play one night to a terminal outcome where the build can report
one, screenshot, kill the tree. This script is that instrument. It prints only `CHECK name=value`
lines with values it actually measured, and ends with a single grep-able line:

```
OUTCOME=PASS log_found=1 menu=1 outcome=1 shot=<png> elapsed_s=... window=1 early_exit=0 code=0
```

## 2. Contract

| Parameter | Default | Meaning |
|---|---|---|
| `-Exe` | mandatory, must exist | the archived exe (real binary or root stub; both shapes detected) |
| `-Log` | `_staging\roadmap\packaged_smoke.log` | passed as `-abslog=`; deleted before launch for freshness |
| `-TimeoutSeconds` | 900 | hard deadline for the whole poll loop |
| `-LogGraceSeconds` | 20 | how long to wait for `-abslog` before recording its absence and falling back to window detection |
| `-MenuSettleSeconds` | 12 | settle time after the window appears before the menu screenshot |
| `-ExecCmds` | `gn.night.autoplay` | one engine exec string; omitted with `-NoExecCmds` |
| `-ClickPlay` | off | opt-in click on the Play row (client `-PlayClientX`/`-PlayClientY`, default `400,152`) |
| `-Tag` | `run` | filename tag for the PNGs |
| `-DryRun` | off | validate paths and the capture stack, launch nothing |

| Exit | Meaning |
|---|---|
| 0 | PASS — a menu-line or an outcome-line was observed in a log (or `-DryRun` completed) |
| 1 | NO_EVIDENCE — the run ended with no marker (by design for a Shipping build: it writes no log) |
| 2 | NO_WINDOW — the exe never produced a window |
| 3 | USAGE — exe path missing, or the capture stack failed to load |

## 3. Measured traps carried in (each with its receipt)

1. **A Shipping build compiles logging out.** `Source/GrandpaNight.Target.cs` documents
   `NO_LOGGING = !USE_LOGGING_IN_SHIPPING` and the `LNK2001 LogTemp` failure that makes
   `bUseLoggingInShipping` unusable here. The harness probes, RECORDS the absence, and never
   waits for a log that cannot exist.
2. **`-log` opens a console that becomes `MainWindowHandle`.** Measured in
   `_staging/w45_beta_smoke.ps1:225-232`: input and screen grabs then target the console while
   the game renders behind it. The harness passes `-abslog` only, never `-log`.
3. **A screenshot of a non-foreground window photographs whatever is in front.** Measured in
   `_staging/w45_beta_smoke.ps1:183-190` (a CurseForge page was captured and labelled
   "gameplay"). `Save-WindowShot` uses `CopyFromScreen` only when `Activate()` proved
   `GetForegroundWindow() == game hwnd`; the fallback is `PrintWindow(PW_RENDERFULLCONTENT)`,
   proven on this game's menu in `_staging/w73_back_fix_proof.ps1:97-112`. Every shot records
   which method produced it.
4. **The Development archive opens a TCP control listener on 1985 (Unreal Insights)** and the
   first launch can put a Windows Firewall prompt in front. The harness sends input only after
   the foreground is proven; otherwise it records `SKIPPED: could not foreground the game
   window` and does not type blind (w45 measured a blind driver scrolling the operator's browser
   with the game's space bar).
5. **`-ExecCmds` is compiled out of Shipping.** `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\
   Private\UnrealEngine.cpp:2551` wraps the ExecCmds queue in `#if !(UE_BUILD_SHIPPING)`.
   In a Development package it still runs; `gn.night.autoplay` is the project's own sanctioned
   unattended affordance (`Source/GrandpaNight/GNMenuSystem.cpp:3256`: "the same call the menu's
   Play row makes ... sets no game state and forges no outcome"). Default ON; `-NoExecCmds`
   omits it; passing it to Shipping is inert.
6. **Multiple exec commands are COMMA-separated, not semicolon-separated.**
   `_staging/run_level_pie.ps1:117-121` measured `;` arriving as ONE command line (nothing
   runs); the working editor form is `-ExecCmds=gn.night.autoplay,gn.night.verbdriver`. The
   default here is a single command, so no separator applies; the rule is documented beside the
   parameter for anyone overriding it.
7. **Kill by exact PID, never by name wildcard.** The harness records the PID tree from the
   started PID, calls `taskkill /PID <root> /T /F`, then falls back to `Stop-Process -Id` for
   every recorded tree PID still alive (a grandchild reparented after the root exits is exactly
   the case `/T` misses). Pre-existing `GrandpaNight*` processes are recorded read-only and
   never killed.
8. **`MainWindowHandle` is cached on the Process object** (w45 calls `Refresh()` in its wait
   loop). Without a refresh a healthy window reads as "never started"; the loop refreshes every
   poll.
9. **The root archive stub may exit before the game does**, so liveness and window discovery
   use the whole PID tree, not `Process.HasExited` alone.

## 4. Verification performed this session (all measured, none inherited)

### 4.1 AST parse, with a broken-input control

```
script: errors=0
control(broken input): errors=2
```

The zero is licensed by the control: the same `Parser::ParseFile`/`ParseInput` instrument
reports 2 errors on the deliberately broken input `function {`.

### 4.2 `-DryRun` against the existing packaged Shipping exe — exit 0

Command: `pwsh -NoProfile -File E:\GNight\_staging\roadmap\packaged_smoke.ps1 -Exe
E:\GNight\_ship\Beta1\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight-Win64-Shipping.exe -DryRun`

Verbatim (`_staging/roadmap/packaged_smoke_dryrun.log`):

```
CHECK mode=DRYRUN
CHECK exe=E:\GNight\_ship\Beta1\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight-Win64-Shipping.exe
CHECK exe_size_bytes=180971008
CHECK exe_sha256=195EFBA04CED641EB3D3040D9A8DEB07E42A6D8137FB0E499061D4723105E11A
CHECK work_dir=E:\GNight\_ship\Beta1\Windows\NightWithGrandpa
CHECK project_root=E:\GNight\_ship\Beta1\Windows\NightWithGrandpa
CHECK log_path=E:\GNight\_staging\roadmap\packaged_smoke.log
CHECK log_preexisting=False
CHECK default_log=E:\GNight\_ship\Beta1\Windows\NightWithGrandpa\Saved\Logs\NightWithGrandpa.log
CHECK default_log_prelen=0
CHECK timeout_s=900
CHECK log_grace_s=20
CHECK menu_settle_s=12
CHECK exec_cmds=gn.night.autoplay
CHECK click_play=False
CHECK shots_dir=E:\GNight\_staging\roadmap\shots
CHECK screen_primary={X=0,Y=0,Width=1920,Height=1080}
CHECK screen_count=2
CHECK launch_argv=(not launched: -DryRun)
OUTCOME=DRYRUN exe_ok=1 log_found=0 menu=0 outcome=0 shot=(none) elapsed_s=0 window=0
```

A second DryRun against the Development archive's real binary
(`_ship\Beta1Dev\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe`, 360,552,960 B,
exit 0; `_staging/roadmap/packaged_smoke_dryrun_dev.log`) resolves the same shape and proves
the stale-log guard reads a real pre-run length:

```
CHECK default_log=E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Saved\Logs\NightWithGrandpa.log
CHECK default_log_prelen=291179
```

291,179 is exactly the on-disk size of that archive's existing `NightWithGrandpa.log`, so the
harness will scan only bytes appended after the pre-run length — yesterday's menu line cannot
satisfy today's smoke. A third DryRun against the archive's ROOT STUB
(`_ship\Beta1Dev\Windows\GrandpaNight.exe`, 171,520 B, exit 0;
`_staging/roadmap/packaged_smoke_dryrun_stub.log`) measures both archive shapes resolving to
the same place:

```
CHECK work_dir=E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa
CHECK project_root=E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa
CHECK default_log_prelen=291179
```

### 4.3 Bad-exe usage path — exit 3

```
pwsh -File packaged_smoke.ps1 -Exe E:\GNight\_ship\does-not-exist.exe -DryRun
USAGE: exe not found: E:\GNight\_ship\does-not-exist.exe
exit=3
```

### 4.4 Marker regexes proven against a real packaged log

The four marker patterns were run over `_staging/w92_runE.log` (293,579 bytes, a packaged
Development night):

```
menu=3 survive=2 fail=0 play=1
control_needle=3
```

`survive=2` is expected for one terminal line: the line carries BOTH `night survived` and
`event=OnNightSurvived`, and the harness only needs `> 0`. The control needle (a substring of
the menu marker) returns the same 3, so the instrument demonstrably finds text in this log.

### 4.5 Capture stack

- PowerShell-side `[System.Drawing.Bitmap]` + `Graphics.CopyFromScreen` was probed on this
  pwsh 7.6: an 8x8 PNG saved (143 bytes), re-read, and removed. The bitmap work therefore
  lives in `Save-WindowShot`, not in the C# type.
- The first version put `Bitmap` in C# with `Add-Type -ReferencedAssemblies System.Drawing`
  and **failed to compile**: CS0234 (`System.Threading` missing), then CS1069 (Bitmap is
  type-forwarded to `System.Drawing.Common`), then CS0012 (`System.Private.Windows.Core`).
  Measured this session; the shipped script uses pure Win32 C# plus PS-side drawing.
- Nested-struct construction used by `Save-WindowShot` was probed:
  `nested_type=Q+R a=7`.

## 5. What was NOT verified — and must be the first thing W8b observes

- **The exe was never launched in this lane** (per the brief). Window discovery, menu shot,
  click, kill, and post-mortem read are AST-clean and dry-run-clean but have **not run against
  a live process**. Treat the first real invocation as the test of that path.
- **`gn.night.autoplay` in a packaged DEVELOPMENT build is `UNVERIFIED`.** All on-disk proof
  of the command is from the editor (`_staging/camcut_L_ParkNight_022354.log:3157` "autoplay
  armed on the core ticker", `:3278` "autoplay OK", whose Command Line carries
  `-ModelContextProtocolStartServer`, i.e. the editor). The engine code path is proven by
  source (`UnrealEngine.cpp:2551`, `UEngine::Init`), not by a packaged receipt.
- **The Play click default `(400,152)` is inherited from the w45 Beta0 measurement** and is a
  default, not a re-measurement. A miss is visible, not silent: no `menu play` line appears and
  no outcome is reached. If it misses, read the menu frame and pass a measured
  `-PlayClientX/-PlayClientY` (the w73 phase-1/phase-2 pattern).

## 6. How W8b should run it

**Shipping archive (the release target — no log possible):**

```
pwsh -NoProfile -File E:\GNight\_staging\roadmap\packaged_smoke.ps1 `
  -Exe E:\GNight\_ship\Roadmap\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight-Win64-Shipping.exe `
  -Tag w8b -TimeoutSeconds 900
```

Expect `log_found=0`, `window=1`, a menu PNG at roughly t+12 s, and **exit 1
NO_EVIDENCE by design** — the fail-closed rule cannot pass a run with no observable marker.
The screenshots are the evidence; the exit code says only that the binary cannot speak.

To actually play the night on Shipping, add `-ClickPlay` (Shipping has no `-ExecCmds`). The
final screenshot at the timeout is then the only outcome evidence (gameplay frame vs result
page); nothing is claimed beyond what the frame shows. The click is attempted at most 3 times,
only with a proven foreground.

**Development archive (if one is run for a log-bearing smoke):** the default
`-ExecCmds=gn.night.autoplay` starts the night with **no synthesized input**, and the terminal
line (`night survived` / `night failed`, `event=OnNightSurvived` / `OnNightFailed`) makes
exit 0 possible. For a MENU screenshot on that build, run once with `-NoExecCmds
-TimeoutSeconds 60`: autoplay dismisses the front end within a couple of seconds, so the
settled shot would otherwise show gameplay.
