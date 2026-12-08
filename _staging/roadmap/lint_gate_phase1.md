# Lint gate — Phase 1 report (2026-12-07)

Lane: `lint-gate` (W99 follow-up). Repo HEAD at start: `b0cb55e`.
Scope: make a clean clang-tidy run a gate on `build-msvc.ps1`. Phase 1 only —
no UBT, no editor, no build, no `Source/` edits. Everything that needs the real
compile database is Phase 2.

## 1. Deliverables

| Path | State | Purpose |
|---|---|---|
| `.buildfix/lint.ps1` | new | Lint runner + gate. DB management, bounded subprocesses, parallel clang-tidy, receipts, exit codes. |
| `.clang-tidy` | new | Conservative correctness seed set, per-check rationale, UE assert macros. |
| `.buildfix/build-msvc.ps1` | modified | Lint preflight (default ON), `-SkipLint` emergency bypass, fail-closed block path. Original Build.bat line and exit behaviour preserved. |
| `_staging/lint/selftest/` | new | Synthetic clean/finding fixtures + their compile DBs + receipts. |
| `_staging/lint/lint_report.txt` | generated | Machine receipt of the last gate run. |

Not touched: `Source/`, `Config/`, `Content/`, the Unreal editor, UBT, the e1-cloth lane.

## 2. Exact UBT GenerateClangDatabase invocation

Derivation, all read from engine source on this machine:

- Mode selection is `-Mode=<Name>` (`GlobalOptions.cs:89`; `IToolMode.cs:74`).
  The mode name is `GenerateClangDatabase` (`Modes/GenerateClangDatabase.cs:19`).
- `Build.bat` forwards `%*` verbatim to `dotnet UnrealBuildTool.dll`
  (`Engine/Build/BatchFiles/Build.bat:76-81`), so positional target/platform/config
  and `-Project=` can be passed through the batch entry as usual.
- The mode forces `-NoPCH -NoVFS` and disables unity builds (`GenerateClangDatabase.cs:98-100`),
  defaults the compiler to Clang when no `-Compiler=` is present (`:102-105`),
  runs code-generation actions by default (`:41-43`, `:117-132`), and writes
  `<OutputDir>/<OutputFilename>` (`:48-55`, `:174-190`).
- The mode uses `UnrealIntermediateEnvironment.GenerateClangDatabase`, whose
  intermediate folder gets the `GCD` suffix (`UEBuildTarget.cs:2054-2056`).
  That folder is separate from the normal MSVC build, so **code-gen actions must
  run** (`-ExecCodeGenActions` default true) or the UHT-generated headers the
  project includes will not exist for that environment. Do not pass
  `-NoExecCodeGenActions` on the first run.
- The written `directory` field is the engine source directory
  (`GenerateClangDatabase.cs:184`) while `file` is absolute; clang-tidy resolves
  by the absolute file path, so this is harmless.

Exact command the gate runs (`.buildfix/lint.ps1 -RefreshDb`):

```powershell
$env:LLVM_PATH = 'E:\!projects\clang'
& 'E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat' `
    -Mode=GenerateClangDatabase GrandpaNightEditor Win64 Development `
    "-Project=E:\GNight\NightWithGrandpa.uproject" `
    "-OutputDir=E:\GNight\_staging\lint" `
    -Compiler=Clang
```

No `-WaitMutex` on purpose: with the single-instance mutex held, UBT throws
immediately instead of hanging (`UnrealBuildTool.cs:456-462`,
`GlobalSingleInstanceMutex.AcquireNowOrThrow`). If the editor is open the gate
therefore fails closed with a clear message rather than waiting.

### Windows clang discovery (the question the brief asked)

`-Compiler=Clang` on Windows searches, in order (`MicrosoftPlatformSDK.cs:748-782`):

1. `%ProgramFiles%\LLVM` (`:751`);
2. the `LLVM_PATH` environment variable (`:755-759`);
3. Visual Studio's `VC\Tools\Llvm` (and `x64` / `ARM64`) (`:762-768`);
4. AutoSDK `Win64\LLVM\*` (`:772-782`).

It looks for `bin\clang-cl.exe` inside each root (`:1237-1241`) — so **`LLVM_PATH`
must point at the directory that contains `bin\`, not at `bin\` itself**.
`E:\!projects\clang` is not in the default list, but setting
`LLVM_PATH=E:\!projects\clang` exposes it. The binary check is
`bin\clang-cl.exe`, and `E:\!projects\clang\bin\clang-cl.exe` exists (measured).

Version gate: UBT requires at least `MinimumClangVersion` =
**18.1.8** (`Engine/Config/Windows/Windows_SDK.json:14`), with preferred ranges
20.1.x / 19.1.x / 18.1.x (`:8-13`). clang-tidy reports **LLVM 23.1.1**
(measured `clang-tidy --version`), so it clears the minimum but ranks below every
preferred range. UBT accepts it by the code path; whether the editor target
actually generates a database with a non-preferred clang is **UNVERIFIED until
Phase 2**.

## 3. `.clang-tidy` seed set

Design: correctness only, no style/modernize/readability churn, per-check
comments in the file. Enabled groups:

- `clang-analyzer-core.*` — null deref, use-after-free, divide-by-zero,
  uninitialized reads, stack-address escape.
- `clang-analyzer-cplusplus.NewDelete`, `NewDeleteLeaks` — use-after-delete,
  double-free, leaks.
- `clang-diagnostic-*` — compiler diagnostics as check names, so an uncompilable
  TU is a finding rather than a skip.
- `bugprone-use-after-move`, `-sizeof-expression`,
  `-suspicious-memset-usage`, `-suspicious-string-compare`,
  `-string-constructor`, `-string-integer-assignment`, `-assert-side-effect`,
  `-copy-constructor-init`, `-unhandled-self-assignment`,
  `-macro-repeated-side-effects`.

`bugprone-assert-side-effect.AssertMacros` is extended with UE's
`check/checkf/ensure/ensureMsgf/verify/verifyf` because all of those compile out
or degrade in Shipping — a side effect inside them is a real bug class.

`WarningsAsErrors: '*'` is safe because the `Checks:` list is closed; only
enabled checks can be upgraded.

**Measured calibration fact (already applied):** with `clang-diagnostic-*`
enabled, every clang-cl TU fails on
`argument unused during compilation: '/c' [clang-diagnostic-unused-command-line-argument]`
— clang-tidy runs the command in syntax-only mode, so `/c` is always "unused".
That is driver-mode artifact, not a code defect. It is explicitly excluded in
`.clang-tidy` with the measurement recorded there. Without this exclusion the
gate could never pass on any real UBT database.

## 4. Runner design (`.buildfix/lint.ps1`)

- **Bounded:** every subprocess has a hard timeout — version probe 30 s,
  config verify 60 s, DB generation 1800 s (`-DbTimeoutSeconds`), lint run
  3600 s (`-TimeoutSeconds`); sequential fallback bounds each file at 30-300 s
  plus an overall deadline. On timeout the process tree is killed
  (`taskkill /PID <pid> /T /F`).
- **DB management:** default `E:\GNight\_staging\lint\compile_commands.json`
  (outside tracked paths). `-RefreshDb` forces regeneration via UBT.
  Missing DB auto-generates. Stale DB (any file under `Source/` plus
  `.uproject`/`DefaultEngine.ini` newer than the DB) auto-regenerates; `-AllowStaleDb`
  downgrades that to a warning. A failed generation exits **2** (fail closed)
  with the log tail and the close-the-editor / `-SkipLint` message.
- **Deterministic file set:** enumerates `Source\GrandpaNight\**\*.cpp`, sorts
  ordinally, and requires **every** file to be present in the DB. A partial DB
  is exit 2 with the missing list — a stale DB that silently omits files is the
  same defect class as a test run that silently finds fewer tests.
- **Parallel:** `run-clang-tidy` through Python (`-I -X utf8`, isolated mode), jobs =
  `min(8, logical processors)`, `-clang-tidy-binary`, `-config-file`,
  `-header-filter`, `-source-filter`, `-warnings-as-errors=*`. Filters are
  separator-agnostic (`E:.GNight.Source.GrandpaNight.`) because UBT writes
  forward slashes, while clang and `os.path.abspath` produce backslashes.
  The runner's own file count is parsed and compared with the expected count;
  a short run is exit 2.
- **Sequential fallback** exists if Python/`run-clang-tidy` is unavailable.
- **Parsing:** finding lines `path:line:col: warning|error: msg [checks]`;
  `-warnings-as-errors` is dropped from the check list; `note:` lines are
  context. `Error while processing` and `Skipping … Compile command not found`
  become findings (`(runner-error)`, `(db-miss)`) when the file produced no
  located diagnostic, so a broken TU can never be a silent skip.
- **Receipts:** `lint_report.txt` with `Verdict`, `ExitCode`, `Findings`,
  counts by check, counts by file, and up to 200 detail lines; plus
  `lint_report.json`. **Every** exit path writes a receipt, including fail-closed
  ones, so the build script can never read a previous run's findings count.
- **Exit codes:** 0 clean · 1 findings · 2 DB unavailable/incomplete ·
  3 runner timeout/crash · 4 toolchain/config error.

## 5. Build gate (`.buildfix/build-msvc.ps1`)

- `param([switch]$SkipLint)` at the top; `-SkipLint` prints an explicit
  EMERGENCY-bypass warning and continues to Build.bat.
- Default path runs `lint.ps1` from `$PSScriptRoot` (cwd-independent), captures
  `$LASTEXITCODE`, and on non-zero:
  - exit 2 → `BUILD BLOCKED: lint gate could not run (compile database unavailable)
    - close the Unreal editor and retry, or rerun with -SkipLint`;
  - exit 4 → toolchain/config block message;
  - otherwise → `BUILD BLOCKED: lint gate failed (<N> findings) - fix them or
    rerun with -SkipLint`, with N read from the fresh receipt by line match
    (`[System.IO.File]::ReadAllLines` + `-match`), not
    `Select-String -AllMatches` (this project has measured that returning an
    empty `.Matches` for a present string).
- The original Build.bat invocation and `exit $LASTEXITCODE` are unchanged
  below the gate.

## 6. Selftest transcripts (real, this session)

Fixtures use synthetic **clang-cl** compile databases, i.e. the same driver mode
UBT's `-Compiler=Clang` will emit. This also proved clang-tidy 23.1.1 accepts a
clang-cl command line (no "unknown argument" error).

### 6.1 Clean case — must exit 0

```text
pwsh -NoProfile -File E:\GNight\.buildfix\lint.ps1 `
  -DbPath E:\GNight\_staging\lint\selftest\clean\compile_commands.json `
  -SourceRoot E:\GNight\_staging\lint\selftest\clean `
  -ReportPath E:\GNight\_staging\lint\selftest\clean_report.txt `
  -RawLogPath E:\GNight\_staging\lint\selftest\clean_raw.log -AllowStaleDb

=== clang-tidy lint gate ===
LINT: clang-tidy = E:\!projects\clang\bin\clang-tidy.exe (LLVM version 23.1.1)
LINT: 1 project translation units, all present in the compile database.
LINT: running clang-tidy in parallel (jobs=8) ...

LINT: PASS - 0 findings across 1 translation units.
LINT: receipt = E:\GNight\_staging\lint\selftest\clean_report.txt

CLEAN_EXIT=0
```

Receipt: `Verdict: PASS`, `Findings: 0`, `FilesLinted: 1`.

### 6.2 Deliberate finding — must exit non-zero and print it

```text
=== clang-tidy lint gate ===
LINT: clang-tidy = E:\!projects\clang\bin\clang-tidy.exe (LLVM version 23.1.1)
LINT: 1 project translation units, all present in the compile database.
LINT: running clang-tidy in parallel (jobs=8) ...

LINT: FAIL - 2 finding(s) across 1 translation units.
       1  bugprone-use-after-move
       1  clang-analyzer-core.NullDereference
LINT: receipt = E:\GNight\_staging\lint\selftest\finding_report.txt
LINT: raw output = E:\GNight\_staging\lint\selftest\finding_raw.log

FINDING_EXIT=1
```

Receipt detail (after stripping the `-warnings-as-errors` modifier):

```text
E:/GNight/_staging/lint/selftest/finding/finding.cpp:10:12: error [clang-analyzer-core.NullDereference] Dereference of null pointer (loaded from variable 'p')
E:/GNight/_staging/lint/selftest/finding/finding.cpp:17:29: error [bugprone-use-after-move] 'a' used after it was moved
```

### 6.3 Incomplete DB — must fail closed (no silent subset)

A synthetic DB containing 2 of 3 `.cpp` files produced:

```text
LINT GATE: compile database is incomplete: 1 of 3 project source files are absent.
  missing: E:\GNight\_staging\lint\probe\broken.cpp
  Regenerate with -RefreshDb. This gate fails CLOSED.
SCRIPT_EXIT=2
```

(The probe directory used for this test has been removed; the selftest fixtures
remain.)

### 6.4 Build gate, fail-closed path, from an unrelated cwd

A placeholder `_staging\lint\compile_commands.json` = `[]`, timestamped 2035 so
the staleness check could not trigger, was used to exercise `build-msvc.ps1`
without any chance of UBT running. Run from `C:\`:

```text
LINT GATE: compile database is incomplete: 56 of 56 project source files are absent.
  missing: E:\GNight\Source\GrandpaNight\Character\GNCharacter.cpp
  ... (first 10 shown)
  Regenerate with -RefreshDb. This gate fails CLOSED.
BUILD BLOCKED: lint gate could not run (compile database unavailable) - close the Unreal editor and retry, or rerun with -SkipLint
  lint exit code: 2; receipt: E:\GNight\_staging\lint\lint_report.txt
BUILD_SCRIPT_EXIT=2
```

No `Running UnrealBuildTool` line appeared — the build was not invoked. The
placeholder DB was deleted afterwards. Measured fact from this run:
**56 `.cpp` files** exist under `Source\GrandpaNight` (all currently absent from
any real DB because none has been generated yet). Phase 2 will lint 56 TUs.

## 7. Phase 2 checklist (after the e1-cloth editor lane finishes)

Preconditions: Unreal editor closed; the e1-cloth suite run finished; no other
lane owns `_staging\lint\`.

1. **Generate the DB** (first run has to execute codegen actions for the `GCD`
   intermediate environment; expect minutes, not seconds):

   ```powershell
   pwsh -NoProfile -File E:\GNight\.buildfix\lint.ps1 -RefreshDb
   ```

   Equivalent raw command is in §2. Watch `_staging\lint\db_generate.log`.
   Confirm `_staging\lint\compile_commands.json` exists and contains 56/56
   project files (the script enforces this and exits 2 otherwise).
2. **Measure findings on HEAD.** The same run lints after generating. Record the
   count by check and by file from `lint_report.txt`. Triage every finding:
   - real defect → fix in `Source/` (this is Phase 2; Phase 1 edited nothing);
   - UE-idiom or engine-header noise → remove that check from `.clang-tidy`
     with a one-line reason next to it;
   - a compile-error flood → the DB is wrong (codegen or clang compatibility),
     fix the DB, do not disable `clang-diagnostic-error`.
3. **Reach clean on HEAD.** `Findings: 0`, exit 0. If a check cannot be made
   clean without touching shipped behaviour that is out of scope, drop the
   check and say why — do not silence it with a per-file suppression unless the
   suppression is itself justified.
4. **Run the real build with the gate ON:**

   ```powershell
   pwsh -NoProfile -File E:\GNight\.buildfix\build-msvc.ps1
   ```

   Acceptance: a `LINT: PASS` line, then `Result: Succeeded` from UBT, then the
   script exits 0. Record both lines and the receipt timestamp.
5. **Prove the gate actually blocks:** temporarily reintroduce one known finding
   in a scratch TU that is part of the module (or run `lint.ps1 -DbPath` against
   the selftest finding DB to demonstrate exit 1), then confirm
   `build-msvc.ps1` prints the `BUILD BLOCKED: lint gate failed (2 findings)`
   line and exits 1 without invoking Build.bat. Revert.
6. **Only then** leave the gate enabled as the default. `-SkipLint` remains the
   documented emergency bypass.

## 8. UNVERIFIED until Phase 2 (execution-proven)

| Item | Why it is unverified | What settles it |
|---|---|---|
| UBT accepts clang 23.1.1 for `GrandpaNightEditor` | Version clears the minimum but is outside every preferred range (`Windows_SDK.json:8-14`); only `-Compiler=Clang` with `LLVM_PATH` set can prove it. | Step 1; check the exit code and `db_generate.log`. |
| `GenerateClangDatabase` succeeds for this project at all | The mode has never been run here; `bAllowLTCG = true` in `GrandpaNight.Target.cs` is an MSVC-oriented setting and its interaction with the clang toolchain is unmeasured. | Step 1 exit code. |
| DB generation duration | Codegen actions run for the engine modules too; unknown on this machine. | Time step 1; currently bounded at 1800 s. |
| All 56 TUs parse against UE 5.9 headers with clang 23 | clang-tidy's clang is newer than the engine's preferred 20.x; engine headers may use constructs it rejects. | Step 2: compile-error findings. |
| The seed set is clean on HEAD | Never run against real source. | Step 2-3. |
| UBT compile commands contain no other syntax-only artifacts (`/showIncludes`, response files) | Only a synthetic clang-cl DB was exercised. | Step 2 output. |
| The `BUILD BLOCKED: ... (<N> findings)` line with a real finding count | Only the exit-2 branch was exercised end-to-end; the findings branch needs a real DB. | Step 5. |
| The real build still succeeds with the gate ON | Phase 1 was forbidden to run UBT/build. | Step 4. |

## 9. Notes for the orchestrator

- The gate is **enabled by default** in `build-msvc.ps1`; until Phase 2 is
  complete, any lane that runs the build while no DB exists will get
  `BUILD BLOCKED: lint gate could not run ...` with the `-SkipLint` pointer.
  That is the intended fail-closed behaviour, but it means Phase 2 should run
  before the next build wave, or the wave should pass `-SkipLint` explicitly
  and say so.
- `_staging/lint/` holds only generated artifacts: DB, logs, receipts,
  selftest fixtures. Nothing in tracked paths except the three files in §1.
- No `Source/`, `Config/`, or `Content/` change was made by this lane.
