[CmdletBinding()]
param(
    # EMERGENCY BYPASS ONLY: -SkipLint runs the build without the clang-tidy gate.
    [switch]$SkipLint
)

$ErrorActionPreference = 'Continue'
# MSVC fallback build: MSVC 14.44.35207 (not banned), bAllowLTCG=true in Target.cs -> /GL + /LTCG
# -2022 selects the Visual Studio 2022 (MSVC) compiler per UEBuildWindows.cs CommandLine("-2022")

$RepoRoot = Split-Path -Parent $PSScriptRoot
$LintScript = Join-Path $PSScriptRoot 'lint.ps1'
$LintReport = Join-Path $RepoRoot '_staging\lint\lint_report.txt'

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

& "E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat" GrandpaNightEditor Win64 Development "-Project=E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022
exit $LASTEXITCODE
