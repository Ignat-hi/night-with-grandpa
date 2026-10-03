# Launch the editor for eyes_face_truth_g2.py -- the whole-circle face/emissive sweep.
#
# Modelled on _staging/launch_eyes_face_truth_f1.ps1 and keeps its two deliberate choices:
#
#  1. NO BUILD STEP.  This lane changed no Source/ file.  UBT refuses to run while an editor is
#     live (AGENTS.md 2.3) and there is nothing to compile, so the build is omitted rather than
#     run for form.  If a build ever IS needed: kill -> E:\GNight\.buildfix\build-msvc.ps1 ->
#     relaunch, never a hand-rolled UBT invocation.
#
#  2. -ExecutePythonScript, because the harness runs INSIDE the editor process.
#     capture_eyes_gate_towerhome.py:47-50: -ExecutePythonScript= forwards neither argv nor the
#     environment into the script, so MODE is a constant in the .py and the filter must never
#     be a flag.
#
# The PackageRestoreData pre-arm is NOT optional.  rebuild_and_launch.ps1:3-5 records the exact
# failure it prevents: with "RestoreEnabled": true the editor restores those packages on the game
# thread, never enters FEngineLoop::Tick, binds :8000 but never services HTTP -- and every MCP
# call in this harness then times out against a port that looks healthy.
$ErrorActionPreference = 'Continue'

$script = "E:/GNight/_staging/build/eyes_face_truth_g2.py"
$result = "E:\GNight\_staging\build\eyes_face_truth_g2_result.json"
$log    = "E:\GNight\Saved\Logs\NightWithGrandpa.log"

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

Write-Output "=== retire any previous result so a stale file cannot be read as this run ==="
if (Test-Path $result) {
    $bak = "$result.prev_$(Get-Date -Format yyyyMMdd_HHmmss)"
    Move-Item -LiteralPath $result -Destination $bak
    Write-Output "previous result -> $bak"
}

Write-Output "=== launch ==="
$started = Get-Date
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList "`"E:\GNight\NightWithGrandpa.uproject`"", "-ModelContextProtocolStartServer", `
                  "-ModelContextProtocolPort=8000", "-ExecutePythonScript=$script" `
    -WindowStyle Minimized

Write-Output "=== poll for the run record (written by the harness's own cleanup, last) ==="
$deadline = (Get-Date).AddSeconds(2700)
$done = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 20
    if (Test-Path $result) {
        # The result JSON is written LAST, after cleanup, so its existence means the run reached
        # the end of its generator rather than being abandoned mid-way.
        $age = ((Get-Date) - (Get-Item $result).LastWriteTime).TotalSeconds
        if ($age -lt 90) { Write-Output "RESULT JSON WRITTEN (age ${age}s)"; $done = $true; break }
    }
    $p2 = Get-Process UnrealEditor -ErrorAction SilentlyContinue
    if (-not $p2) { Write-Output "editor is gone; run cannot continue"; break }
    $el = [int]((Get-Date) - $started).TotalSeconds
    # The engine holds the log open until it is fully dead, so ReadAllText on it throws "being
    # used by another process".  AGENTS.md 2.4: copy with a bounded retry, and never let the
    # throw be swallowed into a silent zero.
    if (Test-Path $log) {
        $tmp = "C:\Users\Ignat\AppData\Local\Temp\opencode\gnlog_g2_poll.log"
        $copied = $false
        for ($a = 1; $a -le 5; $a++) {
            try { [System.IO.File]::Copy($log, $tmp, $true); $copied = $true; break }
            catch { Start-Sleep -Milliseconds 600 }
        }
        if ($copied) {
            $txt = [System.IO.File]::ReadAllText($tmp)
            $n = ([regex]::Matches($txt, 'LogPython')).Count
            $sw = ([regex]::Matches($txt, 'az\d\d\d')).Count
            Write-Output ("t={0}s  LogPython={1}  sweeplines={2}  result={3}" -f $el, $n, $sw, (Test-Path $result))
        } else {
            Write-Output ("t={0}s  log locked, copy failed after 5 attempts (NOT a zero)" -f $el)
        }
    }
}

if (-not $done) {
    Write-Output "=== TIMEOUT or early exit.  The editor may still be running the sweep. ==="
} else {
    Write-Output "=== run complete ==="
}
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Select-Object Id, StartTime