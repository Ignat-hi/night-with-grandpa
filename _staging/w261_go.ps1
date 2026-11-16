# w261_go.ps1 -- boot the park, start PIE, shoot the cloak with the corrected cloth material, kill it.
#
# Cloned from w95_cloak_pie.ps1 / the w228 run, with names changed only:
#   * `py <file>` as an ExecCmd, not -ExecutePythonScript: the one-shot route exits the editor before
#     a slate tick callback can run (recorded in pie_boot.py's header and w74_shot_launch.ps1).
#   * the editor is killed and given 6 s first, so the Live Coding mutex and the stale level state
#     cannot leak between runs.
#   * PackageRestoreData.json is re-armed: a stale autosave restore hangs the boot (the documented
#     MCP-restore guard).
#   * the queue is drained on phase=done before the editor dies: high-res screenshots are written
#     asynchronously and killing the editor early loses them (measured, six of six requested and one
#     written in an earlier pass).
$ErrorActionPreference = 'Continue'

$report   = 'E:\GNight\_staging\w261_cloth_mat2.json'
$sentinel = 'E:\GNight\_staging\w261_cloth_mat2_sentinel.txt'
Remove-Item $report, $sentinel -ErrorAction SilentlyContinue
Get-ChildItem 'E:\GNight\Saved\shots\w261_c_*.png' -ErrorAction SilentlyContinue | Remove-Item -Force

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\w261_pie.log'
Remove-Item $log -ErrorAction SilentlyContinue

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w261_cloth_mat2.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(720)
$state = 'none'
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    $have = (Get-ChildItem 'E:\GNight\Saved\shots\w261_c_*.png' -ErrorAction SilentlyContinue | Measure-Object).Count
    if (Test-Path $report) {
        try {
            $j = Get-Content $report -Raw | ConvertFrom-Json
            $state = "frame=$($j.frame) shots=$($j.shots.Count) files=$have errors=$($j.errors.Count) phase=$($j.phase)"
            if ("$($j.phase)" -eq 'done') {
                for ($i = 0; $i -lt 24; $i++) {
                    Start-Sleep -Milliseconds 1500
                    $n = (Get-ChildItem 'E:\GNight\Saved\shots\w261_c_*.png' -ErrorAction SilentlyContinue | Measure-Object).Count
                    if ($n -ge $j.shots.Count) { break }
                }
                break
            }
        } catch { }
    }
}
Write-Output "STOPPING: $state"
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4
Write-Output "--- frames on disk ---"
Get-ChildItem 'E:\GNight\Saved\shots\w261_c_*.png' -ErrorAction SilentlyContinue |
    Select-Object Name, Length | Format-Table -AutoSize | Out-String | Write-Output
if (Test-Path $report) { Get-Content $report -Raw }


