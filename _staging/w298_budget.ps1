# w298_budget.ps1 -- PIE visual gate for the v4 garment, same launch shape as w296.
# Shoots 6 frames (blend 0/1 x front/34/side) to Saved/shots/w298_*.png and writes
# _staging/w298_cape.json. Polls the script's own phase key.
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w298_cape.json'
if (Test-Path $report) { Remove-Item $report -Force }
# the budget stage's own report must go too, or its stale `failed` phase breaks the poll below
if (Test-Path 'E:\GNight\_staging\w298_budget.json') { Remove-Item 'E:\GNight\_staging\w298_budget.json' -Force }
Get-ChildItem 'E:\GNight\Saved\shots\w298_*.png' -ErrorAction SilentlyContinue | Remove-Item -Force

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

# the autosave restore popup owns the foreground and blocks -ExecCmds
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\w298_budget.log'
if (Test-Path $log) { Remove-Item $log -Force }

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w298_budget.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(900)
$budget = 'E:\GNight\_staging\w298_budget.json'
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 8
    $state = 'none'
    if (Test-Path $report) {
        try { $j = Get-Content $report -Raw | ConvertFrom-Json; $state = $j.phase } catch { $state = 'unreadable' }
    }
    # a failure in the budget stage never reaches the shooter, so watch it too -- the first
    # run of this script sat here for the full 900 s with phase=none while the editor idled
    $bst = ''
    if (Test-Path $budget) {
        try { $bst = (Get-Content $budget -Raw | ConvertFrom-Json).phase } catch { $bst = 'unreadable' }
    }
    $n = 0
    if (Test-Path $report) {
        try { $n = (Get-Content $report -Raw | ConvertFrom-Json).shots.Count } catch { }
    }
    Write-Output ("poll {0} phase={1} shots={2} budget={3}" -f (Get-Date -Format HH:mm:ss), $state, $n, $bst)
    if ($state -eq 'done') { Start-Sleep -Seconds 6; break }
    if ($bst -eq 'failed') { Write-Output 'BUDGET STAGE FAILED'; break }
}
Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
Write-Output "=== done ==="

