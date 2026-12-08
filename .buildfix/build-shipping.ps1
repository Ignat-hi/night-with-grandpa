[CmdletBinding()]
param(
    # EMERGENCY BYPASS ONLY: -SkipLint runs the build without the clang-tidy gate.
    [switch]$SkipLint,
    # Diagnostic mode: print the resolved lint command, the exact Build.bat command
    # line, and which referenced paths exist; exit 0 without running either.
    [switch]$DryRun
)

$ErrorActionPreference = 'Continue'
# Shipping sibling of build-msvc.ps1, which gates the Editor Development build.
# Same lint preflight, same exit-code contract, same emergency bypass; the only
# difference is the UBT target:
#   build-msvc.ps1     -> GrandpaNightEditor Win64 Development
#   build-shipping.ps1 -> GrandpaNight       Win64 Shipping
# MSVC 14.44.35207 (not banned), bAllowLTCG=true in Target.cs -> /GL + /LTCG
# -2022 selects the Visual Studio 2022 (MSVC) compiler per UEBuildWindows.cs CommandLine("-2022")

$RepoRoot = Split-Path -Parent $PSScriptRoot
$LintScript = Join-Path $PSScriptRoot 'lint.ps1'
$LintReport = Join-Path $RepoRoot '_staging\lint\lint_report.txt'

$BuildBat = 'E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat'
$ProjectFile = 'E:\GNight\NightWithGrandpa.uproject'
$BuildArgs = @(
    'GrandpaNight'
    'Win64'
    'Shipping'
    "-Project=$ProjectFile"
    '-WaitMutex'
    '-2022'
)
# Display form only: the -Project token is quoted, as in the canonical invocation
# line. The invocation itself passes the same tokens through the array above.
$DisplayArgs = @($BuildArgs | ForEach-Object { if ($_ -like '-Project=*') { '"' + $_ + '"' } else { $_ } })
$BuildCommandLine = "$BuildBat $($DisplayArgs -join ' ')"
$LintCommandLine = '& "' + $LintScript + '"'

if ($DryRun) {
    Write-Host '=== DRY RUN: nothing is executed, nothing is built ===' -ForegroundColor Cyan
    Write-Host ''
    if ($SkipLint) {
        Write-Host 'Lint command:   SKIPPED by -SkipLint (emergency bypass)' -ForegroundColor Yellow
    } else {
        Write-Host "Lint command:   $LintCommandLine"
    }
    Write-Host "Build command:  $BuildCommandLine"
    Write-Host ''
    Write-Host 'Referenced paths:'
    foreach ($entry in @(
            @{ Kind = 'lint script'; Path = $LintScript }
            @{ Kind = 'Build.bat'; Path = $BuildBat }
            @{ Kind = '.uproject'; Path = $ProjectFile }
        )) {
        if (Test-Path -LiteralPath $entry.Path) {
            Write-Host ("  {0}  EXISTS   {1}" -f $entry.Kind, $entry.Path) -ForegroundColor Green
        } else {
            Write-Host ("  {0}  MISSING  {1}" -f $entry.Kind, $entry.Path) -ForegroundColor Red
        }
    }
    exit 0
}

if ($SkipLint) {
    Write-Host 'WARNING: -SkipLint is an EMERGENCY bypass; this build is NOT lint-gated.' -ForegroundColor Yellow
} else {
    if (-not (Test-Path -LiteralPath $LintScript)) {
        Write-Host "BUILD BLOCKED: lint gate script missing at $LintScript - restore it or rerun with -SkipLint" -ForegroundColor Red
        exit 2
    }
    & $LintScript
    $LintExit = $LASTEXITCODE
    if ($LintExit -ne 0) {
        if ($LintExit -eq 2) {
            Write-Host 'BUILD BLOCKED: lint gate could not run (compile database unavailable) - close the Unreal editor and retry, or rerun with -SkipLint' -ForegroundColor Red
        } elseif ($LintExit -eq 4) {
            Write-Host 'BUILD BLOCKED: lint toolchain/config error - see the lint output above, or rerun with -SkipLint' -ForegroundColor Red
        } else {
            $Findings = 'unknown'
            if (Test-Path -LiteralPath $LintReport) {
                # Read line hits, not Select-String .Matches: on this project the
                # latter has returned an empty collection for a present string.
                foreach ($Line in [System.IO.File]::ReadAllLines($LintReport)) {
                    if ($Line -match '^Findings:\s+(\d+)') { $Findings = $Matches[1]; break }
                }
            }
            Write-Host "BUILD BLOCKED: lint gate failed ($Findings findings) - fix them or rerun with -SkipLint" -ForegroundColor Red
        }
        Write-Host "  lint exit code: $LintExit; receipt: $LintReport" -ForegroundColor Red
        exit $LintExit
    }
}

Write-Host "BUILD: $BuildCommandLine" -ForegroundColor Cyan
& $BuildBat @BuildArgs
exit $LASTEXITCODE
