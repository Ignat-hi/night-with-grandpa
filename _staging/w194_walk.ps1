# w194_walk.ps1 -- launch the editor once, run w194_walk.py, poll, kill.
# Same skeleton as w167_diag.ps1 / w155_diag.ps1: kill first (a live editor holds the Live Coding
# mutex and poisons anything after it), neutralise PackageRestoreData so the editor does not reopen
# a dirty state, then poll the JSON the script writes instead of guessing from a timeout.
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w194_walk.json'
if (Test-Path $report) { Remove-Item $report -Force }
Get-ChildItem 'E:\GNight\Saved\shots\w194_*.png' -ErrorAction SilentlyContinue | Remove-Item -Force

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\w194_walk.log'
if (Test-Path $log) { Remove-Item $log -Force }

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w194_walk.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(1200)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    $have = (Get-ChildItem 'E:\GNight\Saved\shots\w194_*.png' -ErrorAction SilentlyContinue | Measure-Object).Count
    $state = 'none'
    if (Test-Path $report) {
        try { $state = (Get-Content $report -Raw | ConvertFrom-Json).phase } catch { $state = 'unreadable' }
    }
    Write-Output ("poll {0} shots={1} phase={2}" -f (Get-Date -Format HH:mm:ss), $have, $state)
    if ($state -eq 'done' -or $state -eq 'failed') { break }
}
Start-Sleep -Seconds 6
Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
Write-Output "=== done ==="



