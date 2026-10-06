# Launch the editor once with a given -ExecutePythonScript and wait for it to
# exit. Modelled on _staging/launch_eyes_flicker_e4.ps1, minus the MCP server
# (neither script here talks MCP) and minus the build step (a .uasset edit is
# not a compile).
#
# The PackageRestoreData pre-arm is KEPT and is not optional:
# launch_eyes_flicker_e4.ps1:15-18 records that with "RestoreEnabled": true the
# editor restores packages on the game thread, never enters FEngineLoop::Tick,
# and the run never completes.
#
# -ExecutePythonScript does NOT auto-quit by default, so the editor is killed
# after the receipt appears. KILL IS THE POINT: Phase C requires the asset to
# be read back from a FRESH process, so nothing may be left holding it.

param(
    [Parameter(Mandatory = $true)][string]$Script,
    [Parameter(Mandatory = $true)][string]$Receipt,
    [int]$TimeoutSeconds = 600
)

$ErrorActionPreference = 'Continue'

Write-Output "=== stopping editor ==="
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

Write-Output "=== pre-arm RestoreEnabled=false ==="
$p = "E:\GNight\Saved\Autosaves\PackageRestoreData.json"
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output "armed"
} else {
    Write-Output "no PackageRestoreData.json present; nothing to arm"
}

if (Test-Path $Receipt) {
    $bak = "$Receipt.prev_$(Get-Date -Format yyyyMMdd_HHmmss)"
    Move-Item -LiteralPath $Receipt -Destination $bak
    Write-Output "previous receipt -> $bak"
}

Write-Output "=== launch: $Script ==="
$started = Get-Date
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList "`"E:\GNight\NightWithGrandpa.uproject`"", "-ExecutePythonScript=$Script" `
    -WindowStyle Minimized

Write-Output "=== poll for the receipt ==="
$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$done = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 10
    if (Test-Path $Receipt) {
        $age = ((Get-Date) - (Get-Item $Receipt).LastWriteTime).TotalSeconds
        if ($age -lt 90) { Write-Output "RECEIPT WRITTEN (age ${age}s)"; $done = $true; break }
    }
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) {
        Write-Output "editor exited; receipt present=$(Test-Path $Receipt)"
        break
    }
    Write-Output ("t={0}s waiting" -f [int]((Get-Date) - $started).TotalSeconds)
}

# The editor does not quit on its own after -ExecutePythonScript, and Phase C
# needs the asset free of this process before the cold read.
Write-Output "=== stopping editor so the next process reads it cold ==="
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 8

Write-Output "=== done=$done after $([int]((Get-Date) - $started).TotalSeconds)s ==="
if (Test-Path $Receipt) { Get-Content -LiteralPath $Receipt -Raw } else { Write-Output "NO RECEIPT" }
