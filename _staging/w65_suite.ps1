# w65_suite.ps1 -- run the automation suite in BOTH populations, sequentially.
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.
#
# The two populations are not two runs of the same thing: under -nullrhi the
# render tests are never LISTED, so they cannot appear in any count. Pairing a
# count from one run with a delta from another is the documented way to get this
# project's test number wrong (AGENTS.md 3 trap 5), so both are run from the same
# build and each is counted from its own log by run_suite.ps1.
#
# NEVER hand-roll the -ExecCmds invocation: an unquoted filter is split on spaces
# and arrives truncated ("GrandpaNight+N"), which matches nothing, prints nothing
# and hangs for an hour looking like a slow machine (trap 5b).

$ErrorActionPreference = 'Stop'
$runner = 'E:\GNight\_staging\run_suite.ps1'
if (-not (Test-Path $runner)) { throw "suite runner not found: $runner" }

$log = 'E:\GNight\_staging\w65_suite_run.log'
if (Test-Path $log) { Remove-Item $log -Force }

function Run([string]$Name, [switch]$Rhi) {
    $argv = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $runner, '-Tag', $Name)
    if ($Rhi) { $argv += '-Rhi' }
    "SUITE $Name rhi=$([bool]$Rhi) start=$(Get-Date -Format o)" | Add-Content -Path $log -Encoding ASCII
    Write-Host "SUITE $Name rhi=$([bool]$Rhi)"
    & powershell.exe @argv
    $code = $LASTEXITCODE
    "SUITE $Name EXITCODE=$code end=$(Get-Date -Format o)" | Add-Content -Path $log -Encoding ASCII
    Write-Host "SUITE $Name EXITCODE=$code"
    return $code
}

# A non-zero exit is EXPECTED here: one test fails on purpose
# (NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels),
# so the exit code is recorded and NOT treated as a stop condition. What matters
# is found == verdict == completed, with MISSING 0.
$a = Run 'w65_nullrhi'
$b = Run 'w65_rhi' -Rhi

"NULLRHI_EXIT=$a RHI_EXIT=$b" | Add-Content -Path $log -Encoding ASCII
Write-Host "NULLRHI_EXIT=$a RHI_EXIT=$b"
exit 0
