$ErrorActionPreference = "Continue"
# home_actors_go.ps1 - launch the editor once to run home_actors.py.
#
# Same three guards as every prior level lane in this project:
#   1. no editor may be live (UBT refuses to run, and a stale world leaks)
#   2. PackageRestoreData.json RestoreEnabled is armed false, or the next boot
#      restores packages on the game thread, never ticks, and every MCP call
#      times out (rebuild_and_launch.ps1:24-32)
#   3. EditorStartupMap pins L_ParkNight, so the script must load_level itself
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 8
$p = "E:\GNight\Saved\Autosaves\PackageRestoreData.json"
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output "armed PackageRestoreData.json"
}
$json = "E:\GNight\_staging\home_actors.json"
if (Test-Path $json) { Remove-Item $json -Force }
$log = "E:\GNight\_staging\home_actors_run.log"
if (Test-Path $log) { Remove-Item $log -Force }
$before = (Get-Item "E:\GNight\Content\GrandpaNight\Maps\L_HomeDawn.umap").Length
Write-Output ("L_HomeDawn.umap before: $before B")
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList @("`"E:\GNight\NightWithGrandpa.uproject`"", "-log",
    "-abslog=$log",
    "-ExecutePythonScript=E:\GNight\_staging\home_actors.py",
    "-ResX=1280", "-ResY=720", "-windowed")
Write-Output "launched; waiting for the script to write its report"
$deadline = (Get-Date).AddSeconds(600)
$ok = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 10
    if (Test-Path $json) { $ok = $true; break }
}
if ($ok) { Write-Output "report written" } else { Write-Output "NO REPORT - timed out" }
if (Test-Path $json) { Get-Content $json -Raw | Write-Output }
Write-Output "--- HOMEACT log lines ---"
if (Test-Path $log) {
    # The editor still holds the log open, so ReadAllLines' default FileShare
    # fails with "being used by another process". Open it shared explicitly.
    $fs = [System.IO.File]::Open($log, 'Open', 'Read', 'ReadWrite')
    try {
        $sr = New-Object System.IO.StreamReader($fs)
        $txt = $sr.ReadToEnd()
    } finally { $fs.Dispose() }
    ($txt -split "`r?`n") | Select-String -Pattern 'HOMEACT' | Select-Object -First 40 |
        ForEach-Object { Write-Output ("  " + $_.Line.Trim()) }
}
$after = (Get-Item "E:\GNight\Content\GrandpaNight\Maps\L_HomeDawn.umap").Length
Write-Output ("L_HomeDawn.umap after: $after B  (delta " + ($after - $before) + " B)")
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
