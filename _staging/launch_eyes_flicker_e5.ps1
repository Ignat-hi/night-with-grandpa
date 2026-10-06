# Launch the editor for the PASS E / E3 / E4 eyes-flicker gate.
#
# Modelled on _staging/rebuild_and_launch.ps1, with two DELIBERATE differences, both recorded:
#
#  1. NO BUILD STEP.  This lane changed no Source/ file -- it is a measurement lane, and
#     eyes_flicker_gate_e5.py is the only thing added (under _staging/).  UBT refuses to run
#     while an editor is live (AGENTS.md 2.3) and there is nothing to compile, so the build
#     step is omitted rather than run for form.
#
#  2. -ExecutePythonScript is added, because the harness runs INSIDE the editor process.
#     _staging/build/capture_eyes_gate_towerhome.py:47-50 records why this is the only shape
#     that works: -ExecutePythonScript= forwards neither argv nor the environment into the
#     script, so MODE is a constant in the file and the filter must never be a flag.
#
# The PackageRestoreData pre-arm is KEPT and is not optional.  rebuild_and_launch.ps1:3-5
# records the exact failure it prevents: with "RestoreEnabled": true the editor restores those
# packages on the game thread, never enters FEngineLoop::Tick, binds :8000 but never services
# HTTP -- and every MCP call in this harness times out against a port that looks healthy.
$ErrorActionPreference = 'Continue'

$script = "E:/GNight/_staging/build/eyes_flicker_gate_e5.py"
$result = "E:\GNight\_staging\build\eyes_flicker_gate_e5_result.json"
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

Write-Output "=== mark the previous result, if any, so a stale file cannot be read as this run ==="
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

Write-Output "=== poll for the run record (written by the harness's own _shutdown) ==="
$deadline = (Get-Date).AddSeconds(1500)
$done = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 15
    if (Test-Path $result) {
        # The result JSON is written LAST, after _shutdown has already dumped it, so its
        # existence means the run reached the end of its generator rather than being abandoned.
        $age = ((Get-Date) - (Get-Item $result).LastWriteTime).TotalSeconds
        if ($age -lt 60) { Write-Output "RESULT JSON WRITTEN (age ${age}s)"; $done = $true; break }
    }
    $p2 = Get-Process UnrealEditor -ErrorAction SilentlyContinue
    if (-not $p2) { Write-Output "editor is gone; run cannot continue"; break }
    $el = [int]((Get-Date) - $started).TotalSeconds
    # The engine holds the log open until it is fully dead, so ReadAllText on it throws "being
    # used by another process".  AGENTS.md 2.4 records both halves of that rule: copy with a
    # bounded retry, and never let the throw be swallowed into a silent zero.
    if (Test-Path $log) {
        $tmp = "C:\Users\Ignat\AppData\Local\Temp\opencode\gnlog_e5_poll.log"
        $copied = $false
        for ($a = 1; $a -le 5; $a++) {
            try { [System.IO.File]::Copy($log, $tmp, $true); $copied = $true; break }
            catch { Start-Sleep -Milliseconds 600 }
        }
        if ($copied) {
            $n = ([regex]::Matches([System.IO.File]::ReadAllText($tmp), 'LogPython')).Count
            Write-Output ("t={0}s  LogPython hits={1}  result={2}" -f $el, $n, (Test-Path $result))
        } else {
            Write-Output ("t={0}s  log locked, copy failed after 5 attempts (NOT a zero)" -f $el)
        }
    } else {
        Write-Output ("t={0}s  no log yet" -f $el)
    }
}

Write-Output "=== done=$done after $([int]((Get-Date) - $started).TotalSeconds)s ==="