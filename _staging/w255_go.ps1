# w255_go.ps1 -- boot the editor on the park, run w255_editor_shots.py, kill it.
#
# `py <file>` as an ExecCmd, not -ExecutePythonScript: the one-shot route exits the editor before
# a slate tick callback can run (recorded in pie_boot.py's header, w74_shot_launch.ps1,
# w95_cloak_pie.ps1).
#
# This pass is EDITOR-WORLD, not PIE: take_high_res_screenshot captures the editor LEVEL viewport
# (capture_subtitles_ui.py:466), so the viewport camera is placed explicitly and no pawn is involved.
$ErrorActionPreference = 'Continue'

$report   = 'E:\GNight\_staging\w255_editor_shots.json'
$sentinel = 'E:\GNight\_staging\w255_sentinel.txt'
$outdir   = 'E:\GNight\_staging\w255_shots'
$log      = 'E:\GNight\_staging\w255_editor_shots.log'

Get-ChildItem "$outdir\w255_*.png" -ErrorAction SilentlyContinue | Remove-Item -Force
New-Item -ItemType Directory -Force -Path $outdir | Out-Null
if (Test-Path $report)   { Remove-Item $report -Force }
if (Test-Path $sentinel) { Remove-Item $sentinel -Force }
if (Test-Path $log)      { Remove-Item $log -Force }

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

# The documented MCP-restore guard: a stale autosave restore hangs the boot.
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

Write-Output "=== launch ==="
# FOCUS MATTERS. The editor's "Use Less CPU in Background" throttle (default on) stops the level
# viewport rendering when the window is not foreground, and take_high_res_screenshot then never
# completes: measured 2127 slate ticks in 720 s (~3 fps) with 1 of 12 frames written. The PIE route
# in w253 wrote 12 of 12 while unfocused, because a game viewport renders regardless -- the editor
# level viewport does not. So the window is activated and re-activated while the run is in flight.
Add-Type -AssemblyName Microsoft.VisualBasic
$proc = Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w255_editor_shots.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal -PassThru

$focusDeadline = (Get-Date).AddSeconds(180)
while ((Get-Date) -lt $focusDeadline) {
    Start-Sleep -Seconds 3
    $proc.Refresh()
    if ($proc.MainWindowHandle -ne 0) {
        try { [Microsoft.VisualBasic.Interaction]::AppActivate($proc.Id) | Out-Null } catch { }
        Write-Output "foreground: editor window $($proc.MainWindowHandle)"
        break
    }
}

$deadline = (Get-Date).AddSeconds(720)
$state = 'none'
$tick = 0
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    $tick++
    if (($tick % 4) -eq 0 -and $proc.MainWindowHandle -ne 0) {
        try { [Microsoft.VisualBasic.Interaction]::AppActivate($proc.Id) | Out-Null } catch { }
    }
    $have = (Get-ChildItem "$outdir\w255_*.png" -ErrorAction SilentlyContinue | Measure-Object).Count
    if (Test-Path $report) {
        try {
            $j = Get-Content $report -Raw | ConvertFrom-Json
            $nshots = @($j.shots).Count
            $nerr   = @($j.errors).Count
            $state = "phase=$($j.phase) frame=$($j.frame) shots=$nshots files=$have errors=$nerr"
            if ("$($j.phase)" -eq 'done') {
                # The screenshot renders on a LATER tick; give the queue a bounded window.
                for ($i = 0; $i -lt 40; $i++) {
                    Start-Sleep -Milliseconds 1500
                    $n = (Get-ChildItem "$outdir\w255_*.png" -ErrorAction SilentlyContinue | Measure-Object).Count
                    if ($n -ge $nshots) { break }
                }
                break
            }
            if ("$($j.phase)" -eq 'failed') { break }
        } catch { }
    }
}
Write-Output "STOPPING: $state"
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4

Write-Output "--- frames on disk ---"
Get-ChildItem "$outdir\w255_*.png" -ErrorAction SilentlyContinue |
    Select-Object Name, Length | Format-Table -AutoSize | Out-String | Write-Output
if (Test-Path $report) { Get-Content $report -Raw }
