# Named-test launcher for the w17 sabotage batches.
#
# WHY THIS EXISTS
# ---------------
# The brief permits "the suite (or the named test filter)" for a sabotage batch. The
# canonical _staging/run_suite.ps1 hardcodes the full population filter and is NOT
# edited (the population counts must keep coming from the canonical instrument), so
# this launcher replicates its execution path exactly -- the same exe, the same
# argument list, the same quoted single-argv -ExecCmds, the same bounded copy-retry --
# and only the filter string is a parameter.
#
# The verdict is NOT computed here. Run:
#   pwsh -NoProfile -File _staging\run_suite.ps1 -AnalyzeLog <the .copy this wrote>
# so the counting discipline is the canonical detector's, not a second implementation.
param(
  [Parameter(Mandatory = $true)][string] $Filter,
  [Parameter(Mandatory = $true)][string] $Tag,
  [switch] $Rhi,
  [int]    $TimeoutSeconds = 1800
)

$ErrorActionPreference = 'Continue'

$exe  = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$proj = 'E:\GNight\NightWithGrandpa.uproject'
if (-not (Test-Path $exe)) { Write-Output "FATAL: no UnrealEditor-Cmd at $exe"; exit 2 }

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4

$suffix = if ($Rhi) { 'rhi' } else { 'nullrhi' }
$log = "E:\GNight\_staging\testrun_${Tag}_${suffix}.log"
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }

# The SAME quoting contract as run_suite.ps1: the -ExecCmds value is ONE argv
# element carrying its own double quotes. The filter is inserted inside them.
$exec = '-ExecCmds="Automation RunTests ' + $Filter + '; Quit"'

$argList = @(
  "`"$proj`"",
  '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding'
)
if (-not $Rhi) { $argList += '-nullrhi' }
$argList += $exec
$argList += "-abslog=`"$log`""

Write-Output "=== named run: '$Filter' -> $log ==="
Write-Output "    argument as the engine should receive it:"
Write-Output ("      {0}" -f $exec)

$p = Start-Process -FilePath $exe -ArgumentList $argList -NoNewWindow -PassThru
$timedOut = $false
if (-not $p.WaitForExit($TimeoutSeconds * 1000)) {
  Write-Output ("FATAL: exceeded {0}s; killing" -f $TimeoutSeconds)
  $timedOut = $true
  try { $p.Kill(); $p.WaitForExit(30000) } catch { }
}

if (-not (Test-Path $log)) { Write-Output 'FATAL: no log written'; exit 2 }

# Same bounded copy-retry as run_suite.ps1: the engine holds -abslog open until it
# is fully dead, and a swallowed copy failure would turn every later count into a
# zero built on no data.
$copy = "$log.copy"
$got = $false
$lastCopyErr = ''
for ($i = 0; $i -lt 20; $i++) {
  try {
    Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop
    $got = $true
    break
  } catch {
    $lastCopyErr = $_.Exception.Message
    Start-Sleep -Milliseconds 1500
  }
}
if (-not $got) { Write-Output ("FATAL: log stayed locked: {0}" -f $lastCopyErr); exit 2 }

Write-Output ("copy: {0}" -f $copy)
Write-Output ("timedOut: {0}" -f $timedOut)
if ($timedOut) { exit 4 }
exit 0
