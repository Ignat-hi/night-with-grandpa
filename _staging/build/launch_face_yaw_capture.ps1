# Launch the editor for face_yaw_capture.py.
#
# Modelled on _staging/launch_eyes_flicker_e4.ps1, with the three things that launcher does that
# _staging/build/launch_py_once.ps1 does NOT, all of them load-bearing:
#
#  1. -ModelContextProtocolStartServer -ModelContextProtocolPort=8000.  Without these the editor
#     never binds :8000 and every CaptureViewport call times out.  The first run of this capture
#     failed with "MCP never answered; no frame can be captured without it" for exactly this
#     reason -- the generic launch_py_once.ps1 starts a plain editor.
#
#  2. NO BUILD STEP.  This lane changed no Source/ file.  UBT refuses to run while an editor is
#     live, and there is nothing to compile.
#
#  3. The PackageRestoreData pre-arm, which is NOT optional.  With "RestoreEnabled": true the
#     editor restores packages on the game thread, never enters FEngineLoop::Tick, binds :8000 but
#     never services HTTP -- and every MCP call times out against a port that looks healthy.
#     That failure looks exactly like "MCP is down".
param(
    [string]$Script = "E:/GNight/_staging/build/face_yaw_capture.py",
    [string]$Result = "E:\GNight\_staging\build\face_yaw_capture_result.json",
    [int]$TimeoutSeconds = 1500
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

if (Test-Path $Result) {
    $bak = "$Result.prev_$(Get-Date -Format yyyyMMdd_HHmmss)"
    Move-Item -LiteralPath $Result -Destination $bak
    Write-Output "previous result -> $bak"
}

Write-Output "=== launch (MCP server on :8000) ==="
$started = Get-Date
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList "`"E:\GNight\NightWithGrandpa.uproject`"", "-ModelContextProtocolStartServer", `
                  "-ModelContextProtocolPort=8000", "-ExecutePythonScript=$Script" `
    -WindowStyle Minimized

Write-Output "=== poll for the result ==="
$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$done = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 15
    if (Test-Path $Result) {
        $age = ((Get-Date) - (Get-Item $Result).LastWriteTime).TotalSeconds
        if ($age -lt 90) { Write-Output "RESULT WRITTEN (age ${age}s)"; $done = $true; break }
    }
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) {
        Write-Output "editor is gone; run cannot continue"; break
    }
    Write-Output ("t={0}s waiting" -f [int]((Get-Date) - $started).TotalSeconds)
}

Write-Output "=== stopping editor ==="
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 8

Write-Output "=== done=$done after $([int]((Get-Date) - $started).TotalSeconds)s ==="
if (Test-Path $Result) {
    $j = Get-Content -LiteralPath $Result -Raw | ConvertFrom-Json
    Write-Output ("elapsed={0}s  warnings={1}  failures={2}" -f $j.elapsed_s, $j.warnings.Count, $j.failures.Count)
    foreach ($k in $j.passes.PSObject.Properties.Name) {
        $p2 = $j.passes.$k
        Write-Output ("  pass {0,-12} rel_yaw={1,6}  face_az={2,7}  frames={3}" -f $k, $p2.rel_yaw, $p2.face_azimuth_actor_deg, $p2.frames.Count)
    }
    foreach ($f in $j.failures) { Write-Output "  FAILURE: $f" }
}
