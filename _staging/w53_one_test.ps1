# w53_one_test.ps1 -- run ONE automation test by exact path, and report its verdict.
#
# WHY THIS EXISTS: run_suite.ps1 deliberately has no filter argument, because a suite
# count that came from a narrowed filter is not a suite count. But there IS a legitimate
# use for a narrowed run: proving that a single test is DISCRIMINATING -- that it fails on
# the code before a fix and passes after. That is one test's verdict, never a suite count,
# and this file keeps the two apart by printing the verdict of the one test only.
#
# The -ExecCmds quoting rule is copied from run_suite.ps1 and is load-bearing there for a
# measured reason (AGENTS.md 3 trap 5b): unquoted, PowerShell splits the value on spaces,
# the engine receives a truncated filter, finds nothing, prints nothing, and the run looks
# like a slow machine instead of a silent skip.
param(
    [Parameter(Mandatory = $true)][string] $Filter,
    [Parameter(Mandatory = $true)][string] $Tag,
    [switch] $Rhi
)

$ErrorActionPreference = 'Continue'

$exe  = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$proj = 'E:\GNight\NightWithGrandpa.uproject'
if (-not (Test-Path $exe)) { Write-Output "FATAL: no UnrealEditor-Cmd at $exe"; exit 2 }

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

$suffix = if ($Rhi) { 'rhi' } else { 'nullrhi' }
$log = "E:\GNight\_staging\onetest_${Tag}_${suffix}.log"
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }

$exec = '-ExecCmds="Automation RunTests ' + $Filter + '; Quit"'
$argList = @("`"$proj`"", '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding')
if (-not $Rhi) { $argList += '-nullrhi' }
$argList += $exec
$argList += "-abslog=`"$log`""

Write-Output "=== one test: $Filter  ->  $log ==="
$p = Start-Process -FilePath $exe -ArgumentList $argList -NoNewWindow -PassThru
if (-not $p.WaitForExit(900000)) {
    Write-Output "FATAL: exceeded 900s; killing"
    try { $p.Kill(); $p.WaitForExit(30000) } catch { }
}

if (-not (Test-Path $log)) { Write-Output 'FATAL: no log written'; exit 2 }

# Same bounded copy as run_suite.ps1: the engine holds -abslog open until it is fully dead,
# and a swallowed read exception becomes a zero that looks like a clean run.
$copy = "$log.copy"
$got = $false
for ($i = 0; $i -lt 20; $i++) {
    try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; $got = $true; break }
    catch { Start-Sleep -Milliseconds 1500 }
}
if (-not $got) { Write-Output 'FATAL: log stayed locked'; exit 2 }

$L = [System.IO.File]::ReadAllLines($copy)
$found    = @($L | Where-Object { $_ -match 'Found\s+(\d+)\s+automation tests based on' })
$started  = @($L | Where-Object { $_ -match 'Test Started\.' })
$done     = @($L | Where-Object { $_ -match 'Test Completed\.' })
$success  = @($done | Where-Object { $_ -match 'Result=\{Success\}' })
$failed   = @($done | Where-Object { $_ -match 'Result=\{(Fail|Failed)' })
$banner   = if ($found.Count) { [regex]::Match($found[0], 'Found\s+(\d+)\s+automation tests').Groups[1].Value } else { 'none' }

Write-Output ("  banner            : found={0}" -f $banner)
Write-Output ("  started/completed : {0} / {1}" -f $started.Count, $done.Count)
Write-Output ("  Success / Fail    : {0} / {1}" -f $success.Count, $failed.Count)
if ($failed.Count -gt 0) {
    $failed | ForEach-Object { Write-Output ("    RED  " + $_) }
    Write-Output '  EXITCODE 1'
    exit 1
}
if ($done.Count -eq 0) { Write-Output '  EXITCODE 3 (nothing ran -- the filter matched nothing)'; exit 3 }
Write-Output '  EXITCODE 0'
exit 0
