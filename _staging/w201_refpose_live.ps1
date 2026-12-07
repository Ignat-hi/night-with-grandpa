# w201_refpose_live.ps1 -- launch the editor with the walk+camera capture, poll for its JSON, kill.
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w201_refpose_live.json'
if (Test-Path $report) { Remove-Item $report -Force }
Get-ChildItem 'E:\GNight\Saved\shots\w197_*.png' -ErrorAction SilentlyContinue | Remove-Item -Force

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\w201_refpose_live.log'
if (Test-Path $log) { Remove-Item $log -Force }

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w201_refpose_live.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(1500)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    $state = 'none'
    if (Test-Path $report) {
        try { $state = [string](Get-Content $report -Raw | ConvertFrom-Json).phase } catch { $state = 'unreadable' }
    }
    Write-Output ("poll {0} phase={1}" -f (Get-Date -Format HH:mm:ss), $state)
    if ($state -eq 'done' -or $state -eq 'failed') { break }
}
Start-Sleep -Seconds 6
Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
Write-Output "=== done ==="






