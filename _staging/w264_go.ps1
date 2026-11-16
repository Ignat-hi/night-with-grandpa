# w264_go.ps1 -- boot the park, start PIE, shoot the cloak from six angles, kill it.
#
# Cloned from the proven PIE launcher. The load-bearing parts, each learned the hard way:
#   * `py <file>` as an ExecCmd, not -ExecutePythonScript: the one-shot route exits the editor before
#     a slate tick callback can run.
#   * the editor is killed and given 6 s first, so the Live Coding mutex and stale level state cannot
#     leak between runs.
#   * PackageRestoreData.json is re-armed: a stale autosave restore hangs the boot.
#   * the queue is drained on phase=done: high-res screenshots are written asynchronously and killing
#     the editor early loses them.
$ErrorActionPreference = 'Continue'

$report   = 'E:\GNight\_staging\w264_cloth_views.json'
$sentinel = 'E:\GNight\_staging\w264_cloth_views_sentinel.txt'
Remove-Item $report, $sentinel -ErrorAction SilentlyContinue
Get-ChildItem 'E:\GNight\Saved\shots\w264_v_*.png' -ErrorAction SilentlyContinue | Remove-Item -Force

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\w264_pie.log'
Remove-Item $log -ErrorAction SilentlyContinue

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w264_cloth_views.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(1500)
$state = 'none'
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    $have = (Get-ChildItem 'E:\GNight\Saved\shots\w264_v_*.png' -ErrorAction SilentlyContinue | Measure-Object).Count
    if (Test-Path $report) {
        try {
            $j = Get-Content $report -Raw | ConvertFrom-Json
            $state = "frame=$($j.frame) shots=$($j.shots.Count) files=$have errors=$($j.errors.Count) phase=$($j.phase)"
            if ("$($j.phase)" -eq 'done') {
                for ($i = 0; $i -lt 30; $i++) {
                    Start-Sleep -Milliseconds 1500
                    $n = (Get-ChildItem 'E:\GNight\Saved\shots\w264_v_*.png' -ErrorAction SilentlyContinue | Measure-Object).Count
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
Get-ChildItem 'E:\GNight\Saved\shots\w264_v_*.png' -ErrorAction SilentlyContinue |
    Select-Object Name, Length | Format-Table -AutoSize | Out-String | Write-Output
if (Test-Path $report) {
    python -c "import json;d=json.load(open(r'E:/GNight/_staging/w264_cloth_views.json',encoding='utf-8'));print('errors:',d.get('errors'));print('light:',d.get('light'));[print('%-12s dist=%s blend=%.0f landed=%s await=%s err=%scm'%(s['tag'],s.get('dist_cm'),s['blend'],s.get('landed'),s.get('await_frames'),s.get('loc_err_cm'))) for s in d['shots']]"
}
