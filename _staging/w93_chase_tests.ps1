# w93_chase_tests.ps1 -- narrow run of the chase tests only, so a compile or
# contract failure is found in ~90 s instead of after the whole suite.
#
# The -ExecCmds quoting is copied verbatim from run_suite.ps1:513 and is
# LOAD-BEARING. AGENTS.md §3 trap 5b: an unquoted value is split on spaces and
# the engine rebuilds a truncated filter that matches no test, prints nothing,
# and sits there until the timeout -- a silent skip wearing the costume of a
# hung editor.
#
# Counting follows the project's rules: ReadAllLines (never Measure-Object
# -Line), count LINES (never .Matches.Count), and never turn a read failure
# into a zero.
param(
  [string] $Tag = 'w93_chase',
  [switch] $Rhi,
  [int]    $TimeoutSeconds = 900
)

$ErrorActionPreference = 'Continue'

$exe  = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$proj = 'E:\GNight\NightWithGrandpa.uproject'
$log  = "E:\GNight\_staging\testrun_$Tag.log"

if (-not (Test-Path $exe))  { Write-Output "FATAL: no editor-cmd at $exe";  exit 2 }
if (-not (Test-Path $proj)) { Write-Output "FATAL: no project at $proj"; exit 2 }
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }

$filter = 'NightWithGrandpa.GNChase'
$exec   = '-ExecCmds="Automation RunTests ' + $filter + '; Quit"'

$argList = @(
  "`"$proj`"",
  '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding'
)
if (-not $Rhi) { $argList += '-nullrhi' }
$argList += $exec
$argList += "-abslog=`"$log`""

Write-Output "=== narrow suite: $filter -> $log ==="
Write-Output "    as the engine will see it: $exec"

$p = Start-Process -FilePath $exe -ArgumentList $argList -NoNewWindow -PassThru
if (-not $p.WaitForExit($TimeoutSeconds * 1000)) {
  Write-Output "FATAL: exceeded ${TimeoutSeconds}s; killing"
  try { $p.Kill(); $p.WaitForExit(30000) } catch { }
  exit 2
}

# The engine holds -abslog open until it is fully dead. Copy with a bounded
# retry, then read the copy.
$copy = "$log.copy"
$got = $false
for ($i = 0; $i -lt 20; $i++) {
  try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; $got = $true; break }
  catch { Start-Sleep -Milliseconds 1500 }
}
if (-not $got) { Write-Output "FATAL: log stayed locked after exit"; exit 2 }

$lines = [System.IO.File]::ReadAllLines($copy)
if ($null -eq $lines -or $lines.Length -eq 0) { Write-Output "FATAL: log is empty"; exit 2 }

$foundLine = $lines | Where-Object { $_ -match 'Found \d+ automation tests' } | Select-Object -First 1
$completed = @($lines | Where-Object { $_ -match 'Test Completed\. Result=\{' })
$fails     = @($lines | Where-Object { $_ -match 'Result=\{Fail\}' })

Write-Output "    log lines      : $($lines.Length)"
Write-Output "    found banner   : $foundLine"
Write-Output "    test completed : $($completed.Count)"
Write-Output "    failures       : $($fails.Count)"
foreach ($f in $fails) { Write-Output "    FAIL: $($f.Trim())" }

if ($completed.Count -eq 0) { Write-Output "VERDICT: EMPTY (0 tests ran)"; exit 3 }
if ($fails.Count -gt 0)     { Write-Output "VERDICT: TEST FAIL"; exit 1 }
Write-Output "VERDICT: PASS"
exit 0
