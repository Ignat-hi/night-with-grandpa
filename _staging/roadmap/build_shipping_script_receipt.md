# build-shipping.ps1 — lint-gated Shipping build script

Lane: W8 L2 sibling script. Date: 2026-12-07. HEAD at lane start: `b0cb55e`.

Files this lane owns and touched:

- created `E:\GNight\.buildfix\build-shipping.ps1` (96 lines)
- created this receipt

Nothing else was modified. No build was run, no editor was opened, no commit was made.

## 1. Purpose

`.buildfix\build-msvc.ps1:45` gates only the Editor Development build
(`Build.bat GrandpaNightEditor Win64 Development`). The Shipping target had no
lint-gated entry point. `build-shipping.ps1` is a sibling, not an edit: it copies
`build-msvc.ps1`'s lint preflight and exit-code contract verbatim, then runs

```
E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat GrandpaNight Win64 Shipping "-Project=E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022
```

constructed from `$BuildArgs` at `build-shipping.ps1:25-32`, invoked at `:95`,
and exits `$LASTEXITCODE` at `:96`.

It adds one parameter `build-msvc.ps1` does not have: `-DryRun` (`:39-62`), which
prints the resolved lint command, the exact Build.bat command line, and the
existence of the three referenced paths (lint script, Build.bat, .uproject), then
exits 0 without running the lint gate or the build.

## 2. Exit-code contract mirrored (from `build-msvc.ps1:15-43`)

| Condition | Action |
|---|---|
| `-SkipLint` | yellow `WARNING: -SkipLint is an EMERGENCY bypass; this build is NOT lint-gated.` then build |
| `lint.ps1` missing beside the script | red `BUILD BLOCKED: lint gate script missing at <path> - restore it or rerun with -SkipLint`, **exit 2** |
| lint exits 2 | red `BUILD BLOCKED: lint gate could not run (compile database unavailable) - close the Unreal editor and retry, or rerun with -SkipLint`, **exit 2** |
| lint exits 4 | red `BUILD BLOCKED: lint toolchain/config error - see the lint output above, or rerun with -SkipLint`, **exit 4** |
| any other lint nonzero | parse `^Findings:\s+(\d+)` from `_staging\lint\lint_report.txt` (line hits via `ReadAllLines`, not `Select-String .Matches`), red `BUILD BLOCKED: lint gate failed (<n> findings) ...`, **exit with the lint code** |
| lint exit 0 | proceed to the Shipping build |

## 3. Verification performed (all measured this session)

### 3.1 AST parse

```
script: errors=0
control(broken input): errors=2
```

The zero is licensed by the control: the same `Parser::ParseFile`/`ParseInput`
instrument reports 2 errors on the deliberately broken input `function {`, so a
0 on `build-shipping.ps1` is a real clean parse.

### 3.2 Preflight block is byte-identical to `build-msvc.ps1`

Anchored extraction (case-sensitive `-ceq` compare of the full block from
`if ($SkipLint) {` through its closing `}`):

```
anchors: i1=14 i2=63 j1=44 j2=93
b1 lines=29  b2 lines=29
preflight blocks byte-identical (case-sensitive): True
```

i.e. `build-msvc.ps1:15-43` and `build-shipping.ps1:64-92` are the same 29 lines.

### 3.3 `-DryRun` output, verbatim

Command: `pwsh -NoProfile -File E:\GNight\.buildfix\build-shipping.ps1 -DryRun`

```
=== DRY RUN: nothing is executed, nothing is built ===

Lint command:   & "E:\GNight\.buildfix\lint.ps1"
Build command:  E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat GrandpaNight Win64 Shipping "-Project=E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022

Referenced paths:
  lint script  EXISTS   E:\GNight\.buildfix\lint.ps1
  Build.bat  EXISTS   E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat
  .uproject  EXISTS   E:\GNight\NightWithGrandpa.uproject
```

Exit code: 0. The printed Build.bat line carries the required target/platform/
config `GrandpaNight Win64 Shipping` and the quoted `-Project=` token.

Non-effects measured around that run: the dry run printed 0 lint/UBT lines
(`clang-tidy lint gate|UBT|Running clang-tidy` = 0 matches), and both
`_staging\lint\lint_report.txt` and `_staging\lint\lint_raw.log` kept their exact
mtime (`unchanged=True` for both) — the lint gate did not execute.

### 3.4 Lint exit-code paths, executed against stub `lint.ps1` scripts

The script was copied to a throwaway fake repo (`%TEMP%\gn_shipping_contract\repo\.buildfix\`)
with a stub `lint.ps1` beside it, so each failing path terminates before any
Build.bat invocation. Five cases, each checked for both exit code and its message:

| Case | Stub | Observed exit | Message match |
|---|---|---|---|
| A | no `lint.ps1` | 2 | `BUILD BLOCKED: lint gate script missing` ×1 |
| B | `exit 2` | 2 | `compile database unavailable` ×1 |
| C | `exit 4` | 4 | `lint toolchain/config error` ×1 |
| D | `exit 1`, receipt `Findings:       7` | 1 | `lint gate failed (7 findings)` ×1 |
| E | `exit 1`, no receipt | 1 | `lint gate failed (unknown findings)` ×1 |

All five pass. The temp directory was deleted afterwards.

### 3.5 `build-msvc.ps1` unchanged

SHA256 before and after this lane's work, identical:

```
60C52ADA15454EECB2E0F2EBFC1F517635169165277144446AC9FA43AA4FD0D4
```

`git status` shows `.buildfix/build-msvc.ps1` as `M` — that modification predates
this lane (it is present in the session-start git snapshot) and belongs to another
lane; this lane's hash pair proves it was not touched here. `git status` for this
lane's directory shows only `?? .buildfix/build-shipping.ps1` added.

## 4. NOT verified here (and why)

- **The first real gated Shipping build.** Running UBT is out of scope for this
  lane and forbidden by its brief; `GrandpaNight Win64 Shipping` build success on
  the current tree is the later lane's receipt. This script only reproduces the
  command line and the gate.
- **The lint-PASS → build path** (lint exit 0) was not executed end to end,
  because the next step is a real UBT build. The branch is inside the 29-line
  block proven byte-identical to `build-msvc.ps1`'s.
- **A real `-SkipLint` run** was not executed for the same reason; its warning
  line is likewise inside that identical block.
- **`lint.ps1`'s own NO-DATABASE message** (`lint.ps1:645`) says "rerun
  `.buildfix\build-msvc.ps1` with -SkipLint" — cosmetic mispointer when the gate
  is invoked from this sibling. `lint.ps1` is outside this lane's ownership and
  was not edited.
- **`-DryRun` exits 0 even when a referenced path is missing** — that is the
  specified behaviour (diagnostic mode); path existence is reported, not enforced.
