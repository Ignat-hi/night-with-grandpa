# w268_go.ps1 -- boot the park, start PIE, read the threat's RENDERED geometry, kill it.
# Numbers only: no screenshots, so this finishes shortly after the world settles.
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w268_probe.json'
Remove-Item $report -ErrorAction SilentlyContinue

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\w268_pie.log'
Remove-Item $log -ErrorAction SilentlyContinue

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w268_probe.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(900)
$state = 'none'
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 4
    if (Test-Path $report) {
        try {
            $j = Get-Content $report -Raw | ConvertFrom-Json
            $state = "phase=$($j.phase) frame=$($j.frame) errors=$($j.errors.Count)"
            if ("$($j.phase)" -eq 'done' -or "$($j.phase)" -eq 'failed') { break }
        } catch { }
    }
}
Write-Output "STOPPING: $state"
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

if (Test-Path $report) {
    Get-Content $report -Raw
} else {
    Write-Output "=== NO REPORT -- tail of the PIE log ==="
    if (Test-Path $log) { Get-Content $log -Tail 40 } else { Write-Output 'no log either' }
}
