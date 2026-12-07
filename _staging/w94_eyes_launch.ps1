# w94_eyes_launch.ps1 -- boot the editor on the park, run the Grandpa eyes capture.
# Mirrors w74_shot_launch.ps1: the capture is a `py` console command, not
# -ExecutePythonScript (one-shot exits before the slate tick can run).
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w94_eyes_facts.json'
if (Test-Path $report) { Remove-Item $report -Force }
if (Test-Path 'E:\GNight\_staging\w94_eyes_sentinel.txt') { Remove-Item 'E:\GNight\_staging\w94_eyes_sentinel.txt' -Force }
Get-ChildItem 'E:\GNight\Saved\shots\w94_*.png' -ErrorAction SilentlyContinue | Remove-Item -Force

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
                  '-ExecCmds="py E:/GNight/_staging/w94_eyes.py"', `
                  '-log=E:\GNight\_staging\w94_eyes_editor.log' `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(420)
$state = 'none'
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    $have = (Get-ChildItem 'E:\GNight\Saved\shots\w94_*.png' -ErrorAction SilentlyContinue | Measure-Object).Count
    if (Test-Path $report) {
        try {
            $j = Get-Content $report -Raw | ConvertFrom-Json
            $state = "frame=$($j.frame) shots=$($j.shots.Count) files=$have errors=$($j.errors.Count) phase=$($j.phase)"
            if ($have -ge 4 -and "$($j.phase)" -eq 'done') { break }
            if ($j.errors -and ($j.errors -join '') -match 'WRONG MAP|no actor|no SkeletalMeshComponent') { break }
        } catch { }
    }
}
Write-Output "STOPPING: $state"
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4
if (Test-Path $report) { Get-Content $report -Raw }
