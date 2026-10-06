# run_regression.ps1 - the one regression run.
#
# THE `+` IS LOAD-BEARING. `Automation RunTests` is a PREFIX filter. Bare
# `NightWithGrandpa` cannot select the 16 tests rooted at GrandpaNight.* - they are
# not failed, not warned about, and not counted; the run still exits 0. The correct
# command selects both roots:
#     Automation RunTests GrandpaNight+NightWithGrandpa
#
# QUOTING (the PowerShell trap): the -ExecCmds value CONTAINS SPACES, so it has to
# reach the editor as one argument with literal double quotes. Passing an array to
# Start-Process -ArgumentList lets PowerShell split on whitespace and the editor
# receives a bare `Automation` - which then hangs ~7 minutes having found 0 tests,
# with exit code 0. So: build ONE argument string and use `\"` escapes, which the
# C runtime decodes back to real quotes.
#
# Baseline to hold: Found 161, 156 Success, 5 Fail.
# EXIT CODE -1 is EXPECTED and correct: UE returns non-zero precisely because tests
# failed. A 0 here would mean the prefix matched nothing.

$ErrorActionPreference = 'Continue'

$UPROJ  = 'E:\GNight\NightWithGrandpa.uproject'
$EDITOR = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$LOG    = 'E:\GNight\Saved\Logs\regression_run1.log'

Write-Output "=== stopping any editor (UBT/PIE share the Live Coding mutex) ==="
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 8

if (Test-Path $LOG) { Remove-Item $LOG -Force }

$exec = '-ExecCmds=\"Automation RunTests GrandpaNight+NightWithGrandpa; Quit\"'

Write-Output "=== launching regression ==="
Write-Output ("arg: " + $exec)
$p = Start-Process -FilePath $EDITOR -PassThru -ArgumentList @(
    "`"$UPROJ`"",
    '-unattended',
    '-nopause',
    '-nosplash',
    '-nullrhi',
    '-log',
    "-abslog=`"$LOG`"",
    $exec
)

$deadline = (Get-Date).AddSeconds(2400)
while (-not $p.HasExited -and (Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 20
}

if (-not $p.HasExited) {
    Write-Output "TIMED OUT after 2400 s - killing"
    Stop-Process -Id $p.Id -Force
    exit 1
}

Write-Output ("EXIT CODE: " + $p.ExitCode)

if (-not (Test-Path $LOG)) { Write-Output "NO LOG WRITTEN"; exit 1 }

# ReadAllLines, not Measure-Object -Line: Measure skips blank lines and
# under-counts, which is how a real count turns into a wrong one in this project.
$lines = [System.IO.File]::ReadAllLines($LOG)
Write-Output ("LOG LINES: " + $lines.Count)

$found = $lines | Select-String -Pattern 'Found \d+ automation tests'
Write-Output "--- discovery ---"
$found | Select-Object -Last 2 | ForEach-Object { Write-Output ("  " + $_.Line.Trim()) }

$done = $lines | Select-String -Pattern 'Test Completed\. Result=\{'
Write-Output ("COMPLETED LINES: " + $done.Count)
$s = ($done | Select-String -Pattern 'Success').Count
$f = ($done | Select-String -Pattern 'Fail').Count
Write-Output ("SUCCESS: " + $s)
Write-Output ("FAIL:    " + $f)

Write-Output "--- the failures, by name ---"
$done | Where-Object { $_.Line -match 'Fail' } | ForEach-Object { Write-Output ("  " + $_.Line.Trim()) }