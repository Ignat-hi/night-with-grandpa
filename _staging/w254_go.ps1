# w254_go.ps1 -- boot the editor on the park, run w254_closeups2.py in PIE, kill it.
#
# `py <file>` as an ExecCmd, not -ExecutePythonScript: the one-shot route exits the editor before
# a slate tick callback can run (recorded in pie_boot.py's header, w74_shot_launch.ps1, w95_cloak_pie.ps1).
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w254_closeups2.json'
Get-ChildItem 'E:\GNight\_staging\w254_shots\w254_*.png' -ErrorAction SilentlyContinue | Remove-Item -Force
if (Test-Path $report) { Remove-Item $report -Force }

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

# The documented MCP-restore guard: a stale autosave restore hangs the boot.
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\w254_closeups2.log'
if (Test-Path $log) { Remove-Item $log -Force }

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w254_closeups2.py"', `
                  "-abslog=$log" `
    -WindowStyle Minimized

$deadline = (Get-Date).AddSeconds(600)
$state = 'none'
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    $have = (Get-ChildItem 'E:\GNight\_staging\w254_shots\w254_*.png' -ErrorAction SilentlyContinue | Measure-Object).Count
    if (Test-Path $report) {
        try {
            $j = Get-Content $report -Raw | ConvertFrom-Json
            $state = "phase=$($j.phase) frame=$($j.frame) shots=$($j.shots.Count) files=$have errors=$($j.errors.Count)"
            if ("$($j.phase)" -eq 'done') {
                # high-res screenshots are written asynchronously; bounded window for the queue.
                for ($i = 0; $i -lt 30; $i++) {
                    Start-Sleep -Milliseconds 1500
                    $n = (Get-ChildItem 'E:\GNight\_staging\w254_shots\w254_*.png' -ErrorAction SilentlyContinue | Measure-Object).Count
                    if ($n -ge $j.shots.Count) { break }
                }
                break
            }
            if ("$($j.phase)" -eq 'failed') { break }
            $errs = @($j.errors)
            if ($errs.Count -gt 0 -and ($errs -join '') -match 'no threat|missing objects|WRONG MAP') { break }
        } catch { }
    }
}
Write-Output "STOPPING: $state"
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4
Write-Output "--- shots on disk ---"
Get-ChildItem 'E:\GNight\_staging\w254_shots\w254_*.png' -ErrorAction SilentlyContinue |
    Select-Object Name, Length | Format-Table -AutoSize | Out-String | Write-Output
if (Test-Path $report) { Get-Content $report -Raw }
