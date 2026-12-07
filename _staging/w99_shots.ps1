# w99_shots.ps1 -- boot the park in PIE and shoot the cloak A/B (sim on / sim off).
# Same mutex + restore-data handling as w98_shots.ps1.
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w99_shots.json'
if (Test-Path $report) { Remove-Item $report -Force }
Get-ChildItem 'E:\GNight\Saved\shots\w99_*.png' -ErrorAction SilentlyContinue | Remove-Item -Force

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\w99_shots.log'
if (Test-Path $log) { Remove-Item $log -Force }

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w99_shots.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(900)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    $have = (Get-ChildItem 'E:\GNight\Saved\shots\w99_*.png' -ErrorAction SilentlyContinue | Measure-Object).Count
    $state = 'none'
    if (Test-Path $report) {
        try { $state = (Get-Content $report -Raw | ConvertFrom-Json).phase } catch { $state = 'unreadable' }
    }
    Write-Output ("poll {0} shots={1} phase={2}" -f (Get-Date -Format HH:mm:ss), $have, $state)
    if ($have -ge 8) { Start-Sleep -Seconds 20; break }
    if ($state -eq 'done' -or $state -eq 'failed') { break }
}
Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
Write-Output "=== done ==="
