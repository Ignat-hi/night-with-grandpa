# w4_launch_emissive.ps1 -- launch ONE editor run of a PIE+MCP python gate, then kill it.
#
# WHY NOT _staging/build/launch_py_once.ps1
# -----------------------------------------
# That launcher passes only `-ExecutePythonScript`, with NO
# -ModelContextProtocolStartServer / -ModelContextProtocolPort=8000. The emissive gate
# REQUIRES the MCP bridge: it calls H.McpClient() and raises outright at
# emissive_headroom_gate_v43.py:1745 --
#     raise RuntimeError("MCP never answered; no frame can be captured without it")
# -- so without those two flags the run cannot capture a single frame. This launcher adds them.
#
# THE PackageRestoreData PRE-ARM IS KEPT, and it is not optional
# -------------------------------------------------------------
# With "RestoreEnabled": true the editor restores packages on the game thread, never enters
# FEngineLoop::Tick, binds :8000 but never services HTTP, and every MCP call times out. That is
# recorded at _staging/launch_eyes_flicker_e4.ps1:15-18. Same guard, same reason.
#
# KILL AT THE END IS THE POINT
# ----------------------------
# -ExecutePythonScript does not auto-quit, and a cold read must find the asset free of this
# process. The gate is read-only at the shipped value, but the kill is unconditional anyway.

param(
  [Parameter(Mandatory = $true)][string]$Script,
  [Parameter(Mandatory = $true)][string]$Receipt,
  [int]$TimeoutSeconds = 1500
)

$ErrorActionPreference = 'Continue'

Write-Output "=== stopping editor ==="
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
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

Write-Output "=== launch (MCP on :8000) ==="
Write-Output "    script: $Script"
$started = Get-Date
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList "`"E:\GNight\NightWithGrandpa.uproject`"", "-ModelContextProtocolStartServer", `
                "-ModelContextProtocolPort=8000", "-ExecutePythonScript=$Script" `
  -WindowStyle Minimized

Write-Output "=== poll for the receipt ==="
$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$done = $false
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Seconds 10
  if (Test-Path $Receipt) {
    $age = ((Get-Date) - (Get-Item $Receipt).LastWriteTime).TotalSeconds
    if ($age -lt 120) { Write-Output "RECEIPT WRITTEN (age ${age}s)"; $done = $true; break }
  }
  if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) {
    Write-Output "editor exited; receipt present=$(Test-Path $Receipt)"
    break
  }
  Write-Output ("t={0}s waiting" -f [int]((Get-Date) - $started).TotalSeconds)
}

Write-Output "=== stopping editor so the next process reads it cold ==="
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 8

Write-Output "=== done=$done after $([int]((Get-Date) - $started).TotalSeconds)s ==="
if (Test-Path $Receipt) { Write-Output "receipt: $Receipt ($((Get-Item $Receipt).Length) B)" }
else { Write-Output "NO RECEIPT" }