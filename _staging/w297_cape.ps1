# w297_cape.ps1 -- PIE visual gate for the v4 garment, same launch shape as w296.
# Shoots 6 frames (blend 0/1 x front/34/side) to Saved/shots/w297_*.png and writes
# _staging/w297_cape.json. Polls the script's own phase key.
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w297_cape.json'
if (Test-Path $report) { Remove-Item $report -Force }
Get-ChildItem 'E:\GNight\Saved\shots\w297_*.png' -ErrorAction SilentlyContinue | Remove-Item -Force

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

# the autosave restore popup owns the foreground and blocks -ExecCmds
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\w297_cape.log'
if (Test-Path $log) { Remove-Item $log -Force }

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w297_cape.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(900)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 8
    $state = 'none'
    if (Test-Path $report) {
        try { $j = Get-Content $report -Raw | ConvertFrom-Json; $state = $j.phase } catch { $state = 'unreadable' }
    }
    $n = 0
    if (Test-Path $report) {
        try { $n = (Get-Content $report -Raw | ConvertFrom-Json).shots.Count } catch { }
    }
    Write-Output ("poll {0} phase={1} shots={2}" -f (Get-Date -Format HH:mm:ss), $state, $n)
    if ($state -eq 'done') { Start-Sleep -Seconds 6; break }
}
Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
Write-Output "=== done ==="
