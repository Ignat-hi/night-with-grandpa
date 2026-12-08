# w99_e1_clothfix_go.ps1 -- E1 lane: repair CA_GN_Cloak constraints in the 5.9 editor.
#
# Reuses the proven w95 shape (kill editor -> re-arm PackageRestoreData -> launch
# UnrealEditor with `-ExecCmds="py <driver>"` -> poll the log with a deadline ->
# kill the editor -> print the receipt), with two corrections:
#   * the engine path is E:\fortnite\UE_5.9 (w95's script hardcoded UE 5.8), and
#   * the driver passes hem=7.2, the CURRENT asset's resolved MaxDistance, not 60.
$ErrorActionPreference = 'Continue'

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$log = 'E:\GNight\_staging\w99_e1_clothfix.log'
if (Test-Path $log) { Remove-Item $log -Force }

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$exe = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
if (-not (Test-Path $exe)) { Write-Output "FATAL: no editor at $exe"; exit 2 }

Write-Output '=== launch ==='
# -unattended IS LOAD-BEARING. Without it the editor stops at a modal "Target Upgrade
# Required" dialog (Binaries/Win64/GrandpaNightEditor.target is V7/Shared, the 5.9 engine
# wants V8), and answering No calls EngineExit() before any ExecCmds run. The whole block
# is gated by `!FApp::IsUnattended()` at LaunchEngineLoop.cpp:6743, and run_suite.ps1:517
# already launches its suite with exactly this flag set for the same reason.
# -nullrhi matches the suite's -nullrhi population: the repair is a data-side operation
# (collection Build + SavePackage), and WITHOUT this flag the first attempt spent ~9 minutes
# compiling editor shaders before ExecCmds ran, then was killed mid-Build by the old 600 s
# deadline (asset on disk unchanged, mtime 06.12 19:56:47).
Start-Process -FilePath $exe `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-unattended', '-nopause', '-NoLiveCoding', '-nullrhi', `
                  '-ExecCmds="py E:/GNight/_staging/w99_e1_clothfix.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$start = Get-Date
$deadline = $start.AddSeconds(900)
$done = $false
while ((Get-Date) -lt $deadline) {
    if (Test-Path $log) {
        $t = Get-Content $log -Raw -ErrorAction SilentlyContinue
        if ($t -and $t -match 'w99e1\] DONE') { $done = $true; break }
    }
    $proc = Get-Process UnrealEditor -ErrorAction SilentlyContinue
    $up = [bool]$proc
    "t=$([int]((Get-Date) - $start).TotalSeconds)s editor_up=$up"
    if (-not $up -and [int]((Get-Date) - $start).TotalSeconds -gt 30) {
        Write-Output 'editor exited before DONE'
        break
    }
    Start-Sleep -Seconds 5
}
Write-Output "=== done=$done ==="
Start-Sleep -Seconds 10
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

Write-Output '=== receipt ==='
python -c "
l=open(r'E:\GNight\_staging\w99_e1_clothfix.log',encoding='utf-8',errors='replace').read().splitlines()
for line in l:
    if any(k in line for k in ('w99e1', 'LogGNCloth', 'LogPython: Error', 'Traceback', 'Fatal error')):
        print(line)
"
