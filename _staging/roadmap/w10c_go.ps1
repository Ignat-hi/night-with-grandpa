# w10c_go.ps1 -- the E1 wrapper shape (w99_e1_clothfix_go.ps1:8-72) for the
# unitsfix data steps. One driver per launch, as the runbook's steps are gated
# between launches and each probe is a fresh process reading the saved assets.
#
# -unattended IS LOAD-BEARING (Target Upgrade modal exits the engine before any
# ExecCmds run, LaunchEngineLoop.cpp:6743). -nullrhi for the data-side steps.
#
# Usage:
#   pwsh -NoProfile -File E:\GNight\_staging\roadmap\w10c_go.ps1 `
#        -Driver E:/GNight/_staging/unitsfix_probe_before.py -LogTag unitsfix_probe_before
param(
    [Parameter(Mandatory = $true)][string]$Driver,
    [Parameter(Mandatory = $true)][string]$LogTag,
    [int]$DeadlineSec = 540
)
$ErrorActionPreference = 'Continue'

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t2 = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    if ($t2 -ne $t) {
        [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t2))
        Write-Output 'PackageRestoreData: RestoreEnabled true -> false'
    } else { Write-Output 'PackageRestoreData: already disarmed' }
} else { Write-Output 'PackageRestoreData: absent' }

$log = "E:\GNight\_staging\$LogTag.log"
if (Test-Path $log) { Remove-Item $log -Force }
$exe = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
if (-not (Test-Path $exe)) { Write-Output "FATAL: no editor at $exe"; exit 2 }

Write-Output "=== launch driver=$Driver log=$log ==="
Start-Process -FilePath $exe `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-unattended', '-nopause', '-NoLiveCoding', '-nullrhi', `
                  ('-ExecCmds="py {0}"' -f $Driver), `
                  "-abslog=$log" `
    -WindowStyle Normal

# Poll a bounded TAIL, not the whole log: these logs run to tens of MB and
# Get-Content -Raw every 5 s is what makes a poll loop stall.
$start = Get-Date
$deadline = $start.AddSeconds($DeadlineSec)
$done = $false
while ((Get-Date) -lt $deadline) {
    $hit = $false
    if (Test-Path $log) {
        try { $t = Get-Content $log -Tail 400 -ErrorAction Stop } catch { $t = $null }
        if ($t) { foreach ($line in $t) { if ($line -match '\[UFX\] WROTE') { $hit = $true; break } } }
    }
    if ($hit) { $done = $true; break }
    $up = [bool](Get-Process UnrealEditor -ErrorAction SilentlyContinue)
    Write-Output "t=$([int]((Get-Date) - $start).TotalSeconds)s editor_up=$up"
    if (-not $up -and [int]((Get-Date) - $start).TotalSeconds -gt 30) {
        Write-Output 'editor exited before WROTE'
        break
    }
    Start-Sleep -Seconds 5
}
Write-Output "=== done=$done ==="
Start-Sleep -Seconds 10
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

Write-Output '=== receipt ==='
if (Test-Path $log) {
    Select-String -Path $log -Pattern '\[UFX\]|LogPython: Error|Traceback|Fatal error' |
        ForEach-Object { $_.Line }
} else {
    Write-Output "NO LOG AT $log"
}
if (-not $done) { exit 1 }
exit 0
