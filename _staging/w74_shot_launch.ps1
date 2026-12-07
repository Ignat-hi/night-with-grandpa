# w74_shot_launch.ps1 -- boot the editor on the park, run the Grandpa capture, kill it.
#
# The capture is a `py <file>` console command, not -ExecutePythonScript: that
# route is one-shot and the editor exits before a slate tick callback can run
# (pie_boot.py's own header records the measurement).
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w74_grandpa_facts.json'
if (Test-Path $report) { Remove-Item $report -Force }
if (Test-Path 'E:\GNight\_staging\w74_shot_sentinel.txt') { Remove-Item 'E:\GNight\_staging\w74_shot_sentinel.txt' -Force }
Get-ChildItem 'E:\GNight\Saved\shots\grandpa_v43_*.png' -ErrorAction SilentlyContinue | Remove-Item -Force

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

# The documented MCP-restore guard: a stale autosave restore hangs the boot.
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w74_grandpa_shot.py"', `
                  '-log=E:\GNight\_staging\w74_shot_editor.log' `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(420)
$state = 'none'
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    $have = (Get-ChildItem 'E:\GNight\Saved\shots\grandpa_v43_*.png' -ErrorAction SilentlyContinue | Measure-Object).Count
    if (Test-Path $report) {
        try {
            $j = Get-Content $report -Raw | ConvertFrom-Json
            $state = "frame=$($j.frame) shots=$($j.shots.Count) files=$have errors=$($j.errors.Count) phase=$($j.phase)"
            # Evidence, not the script's own claim: six PNGs must EXIST on disk.
            if ($have -ge 6 -and "$($j.phase)" -eq 'done') { break }
            if ($j.errors -and ($j.errors -join '') -match 'WRONG MAP|no actor|no SkeletalMeshComponent') { break }
        } catch { }
    }
}
Write-Output "STOPPING: $state"
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4
if (Test-Path $report) { Get-Content $report -Raw }
