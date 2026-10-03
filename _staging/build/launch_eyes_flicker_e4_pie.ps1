# Launch the editor for eyes_flicker_gate_e4_pie.py.
#
# Modelled on _staging/build/launch_face_yaw_capture.ps1, carrying the three things that launcher
# does that the generic launch_py_once.ps1 does NOT, all of them load-bearing:
#
#  1. -ModelContextProtocolStartServer -ModelContextProtocolPort=8000.  Without these the editor
#     never binds :8000 and every CaptureViewport call times out.  The symptom is identical to
#     "MCP is down" and it has already cost one full run.
#
#  2. NO BUILD STEP.  This lane changed no Source/ file, so there is nothing to compile, and UBT
#     refuses to run while an editor is live anyway.  Per AGENTS.md 2.3 the order is
#     kill -> build -> relaunch; here the build leg is empty by design and that is stated here
#     rather than left to be rediscovered.
#
#  3. The PackageRestoreData pre-arm, which is NOT optional.  With "RestoreEnabled": true the
#     editor restores packages on the game thread, never enters FEngineLoop::Tick, binds :8000 but
#     never services HTTP -- and every MCP call times out against a port that looks healthy.
param(
    [string]$Script = "E:/GNight/_staging/build/eyes_flicker_gate_e4_pie.py",
    [string]$Result = "E:\GNight\_staging\build\eyes_flicker_gate_e4_pie_result.json",
    [int]$TimeoutSeconds = 1800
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
# The gate writes its mid-run CHECKPOINT to a SEPARATE file precisely so that this poll cannot fire
# on a partial run.  On top of that, the receipt must carry "done": true -- existence alone was not
# enough, and a checkpoint at the polled path stopped the editor ~20 s into the first successful run
# (elapsed_s 10, series_a empty, crops on disk, no numbers).
$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$done = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 20
    if (Test-Path $Result) {
        $age = ((Get-Date) - (Get-Item $Result).LastWriteTime).TotalSeconds
        if ($age -lt 120) {
            $ok = $false
            try { $ok = [bool]((Get-Content -LiteralPath $Result -Raw | ConvertFrom-Json).done) } catch { $ok = $false }
            if ($ok) { Write-Output "RESULT WRITTEN AND MARKED done (age ${age}s)"; $done = $true; break }
            Write-Output ("result file is young (age ${age}s) but not marked done -- still running")
        }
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
    Write-Output ("world={0}  rel_yaw={1}  derived_face_az={2}  az_override={3}" -f `
        $j.threat.world, $j.rel_yaw, $j.face_azimuth.derived_face_az_actor_deg, $j.pose_override.az)
    foreach ($f in $j.failures) { Write-Output "  FAILURE: $f" }
    foreach ($w in $j.warnings) { Write-Output "  WARN: $w" }
}
