# w94_drop4_launch.ps1 -- boot the editor, run w94_drop4.py, kill on done.
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w94_drop4.json'
if (Test-Path $report) { Remove-Item $report -Force }
if (Test-Path 'E:\GNight\_staging\w94_drop4_sentinel.txt') { Remove-Item 'E:\GNight\_staging\w94_drop4_sentinel.txt' -Force }
Get-ChildItem 'E:\GNight\Saved\shots\w94_drop4.png' -ErrorAction SilentlyContinue | Remove-Item -Force

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w94_drop4.py"', `
                  '-abslog=E:\GNight\_staging\w94_drop4_editor.log' `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(900)
$state = 'none'
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    if (Test-Path $report) {
        try {
            $j = Get-Content $report -Raw | ConvertFrom-Json
            $have = 0
            if (Test-Path 'E:\GNight\Saved\shots\w94_drop4.png') { $have = 1 }
            $state = "frame=$($j.frame) shot=$have errors=$($j.errors.Count) phase=$($j.phase)"
            if ("$($j.phase)" -eq 'done') { break }
        } catch { }
    }
}
Write-Output "STOPPING: $state"
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4
if (Test-Path $report) { Get-Content $report -Raw }
