# Run the project's automation suite and report it HONESTLY.
#
# WHY THIS FILE EXISTS
# --------------------
# The test count in this project has been wrong four separate times, and every time
# for the same reason: the command did not select the tests that exist. AGENTS.md
# 3 trap 5 records the canonical failure -- `Automation RunTests NightWithGrandpa`
# cannot select the 16 tests rooted at `GrandpaNight.*`. They did not fail, did not
# warn, and appeared in no count, and the suite reported green.
#
#   * A GREEN AUTOMATION RUN IS A STATEMENT ABOUT THE TESTS THAT WERE FOUND,
#     NEVER ABOUT THE TESTS THAT EXIST.
#
# So this script does three things a bare invocation does not:
#
#   1. uses the two-root filter `GrandpaNight+NightWithGrandpa`. The `+` is
#      load-bearing. Do not shorten it to one root.
#   2. counts `Test Completed` lines out of the LOG, not the summary banner, and
#      separately counts the 6 render tests so a -nullrhi run's missing 6 cannot be
#      mistaken for 6 failures.
#   3. fails loudly if the found count is 0. A prefix that matches nothing is a
#      silent skip, and that is how a green suite once reported on 16 tests it
#      never ran.
#
# USAGE
#   pwsh -File E:\GNight\_staging\run_suite.ps1 -Tag peek            # -nullrhi
#   pwsh -File E:\GNight\_staging\run_suite.ps1 -Tag peek -Rhi       # with RHI up
param(
  [Parameter(Mandatory = $true)][string] $Tag,
  [switch] $Rhi,
  [int]    $TimeoutSeconds = 3600
)

$ErrorActionPreference = 'Continue'

$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$proj = 'E:\GNight\NightWithGrandpa.uproject'
if (-not (Test-Path $exe)) { Write-Output "FATAL: no UnrealEditor-Cmd at $exe"; exit 2 }

# UBT must not be running, and the editor holds the Live Coding mutex.
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4

$suffix = if ($Rhi) { 'rhi' } else { 'nullrhi' }
$log = "E:\GNight\_staging\testrun_${Tag}_${suffix}.log"
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }

# ⛔ THE -ExecCmds VALUE MUST BE ONE argv ELEMENT, WITH ITS OWN QUOTES.
#
# Measured 2026-10-02, and this is the trap this project has already been bitten by
# twice, so it is written down rather than remembered. Passing it unquoted makes
# PowerShell split it on spaces, and Unreal rebuilds a truncated command line:
#
#   BROKEN : -ExecCmds=Automation RunTests GrandpaNight+N
#   WORKING: -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
#
# The broken form's filter is literally `GrandpaNight+N`, which matches no test.
# It found ZERO tests, printed nothing, and sat there for 60 minutes before the
# timeout killed it — a silent skip wearing the costume of a hung editor. The
# quotes below are load-bearing. Do not "simplify" them away.
$exec = '-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"'

$argList = @(
  "`"$proj`"",
  '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding'
)
if (-not $Rhi) { $argList += '-nullrhi' }
# $exec is already a single quoted string; Start-Process passes it through intact.
$argList += $exec
$argList += "-abslog=`"$log`""

Write-Output "=== suite: $suffix  ->  $log ==="
Write-Output "    filter: Automation RunTests GrandpaNight+NightWithGrandpa"
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $exe -ArgumentList $argList -NoNewWindow -PassThru
if (-not $p.WaitForExit($TimeoutSeconds * 1000)) {
  Write-Output "FATAL: exceeded ${TimeoutSeconds}s; killing"
  try { $p.Kill(); $p.WaitForExit(30000) } catch { }
}
$sw.Stop()

if (-not (Test-Path $log)) { Write-Output "FATAL: no log written"; exit 2 }

# The engine holds -abslog open until it is fully dead, so reading it straight
# after Kill() throws "being used by another process" and every count below would
# silently become 0 from a null array — a green-looking verdict built on no data.
# Copy first, with a bounded retry, and read the COPY.
$copy = "$log.copy"
$got = $false
for ($i = 0; $i -lt 20; $i++) {
  try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; $got = $true; break }
  catch { Start-Sleep -Milliseconds 1500 }
}
if (-not $got) { Write-Output "FATAL: log stayed locked by the engine after the process exited"; exit 2 }

# Count from the log's own Test Completed lines. NEVER Measure-Object -Line (it
# skips blank lines and under-counts) and never .Matches.Count (it returns an empty
# .Matches on a genuinely present string, reporting 0 hits for real evidence).
$L = [System.IO.File]::ReadAllLines($copy)

$found = @($L | Where-Object { $_ -match "Found\s+(\d+)\s+automation tests" } |
  ForEach-Object { [int]([regex]::Match($_, 'Found\s+(\d+)').Groups[1].Value) })
$foundN = if ($found.Count) { $found[-1] } else { 0 }

$completed = @($L | Where-Object { $_ -match 'Test Completed' })
$success = @($completed | Where-Object { $_ -match 'Result=\{Success\}' })
$failed  = @($completed | Where-Object { $_ -match 'Result=\{(Fail|Failed)' })
$none    = @($completed | Where-Object { $_ -match 'Result=\{None' })

# The render tests are listed only with RHI up, so under -nullrhi they are ABSENT
# rather than skipped. Pairing a count from one population with a delta from the
# other is a known error in this project; both rows must come from one run.
$render = @($completed | Where-Object { $_ -match 'Render' })

Write-Output ""
Write-Output "=== VERDICT ($suffix) ==="
# Echo the filter AS THE ENGINE RECEIVED IT. If a quoting bug truncates it again,
# this line shows `GrandpaNight+N` and the 0-found verdict below is explained
# immediately, instead of costing an hour to discover.
$cmdline = @($L | Where-Object { $_ -match 'LogInit: Command Line:' } | Select-Object -First 1)
if ($cmdline.Count) {
  $c = $cmdline[0] -replace '^.*Command Line:\s*', ''
  Write-Output ("  engine saw    : " + $c.Substring(0, [Math]::Min(150, $c.Length)))
}
Write-Output ("  elapsed        : {0} s" -f [math]::Round($sw.Elapsed.TotalSeconds, 1))
Write-Output ("  found (filter) : {0}" -f $foundN)
Write-Output ("  Test Completed : {0}" -f $completed.Count)
Write-Output ("  Success        : {0}" -f $success.Count)
Write-Output ("  Fail           : {0}" -f $failed.Count)
Write-Output ("  no verdict     : {0}" -f $none.Count)
Write-Output ("  render tests   : {0}   (0 under -nullrhi means ABSENT, not skipped)" -f $render.Count)

if ($foundN -eq 0) {
  Write-Output ""
  Write-Output "  FAIL: the filter matched ZERO tests. That is a silent skip, not a pass."
  Write-Output "        Two ways this happens, both seen in this project:"
  Write-Output "          1. a truncated filter   - check the 'engine saw' line above for"
  Write-Output "             'GrandpaNight+N' with no 'ightWithGrandpa' after it"
  Write-Output "          2. a one-root filter    - 'GrandpaNight' alone cannot select the"
  Write-Output "             NightWithGrandpa.* tests. The '+' is load-bearing."
  exit 1
}
if ($failed.Count -gt 0) {
  Write-Output ""
  Write-Output "  FAILURES:"
  $failed | Select-Object -First 30 | ForEach-Object { "    $_" }
  exit 1
}
Write-Output ""
Write-Output "  PASS in this population. This says nothing about the other population."
exit 0
