# verify_loop.ps1 -- run verify_loop.py inside a guarded editor lifecycle and
# fail the build on a red RESULT line.
#
# THE PROCESS GUARD IS REUSED VERBATIM from E:\GNight\_staging\rebuild_and_launch.ps1
# (lines 6-51). Same editor binary, same project, same MCP flags, same
# PackageRestoreData.json pre-arm, same /mcp HTTP-200 poll. Do not invent a
# second convention: that guard exists because of a documented failure mode --
#
#   The editor rewrites Saved/Autosaves/PackageRestoreData.json with
#   "RestoreEnabled": true whenever a session registers autosaves. On the next
#   boot it then restores those packages on the game thread, never enters
#   FEngineLoop::Tick, binds :8000 but never services HTTP, and every MCP call
#   times out. Proof and full post-mortem: Research/MCP_EDITOR_8000_DIAGNOSIS.md.
#
# WHAT IS DIFFERENT FROM rebuild_and_launch.ps1, AND WHY
#   * The build step is OPT-IN (-Build). This harness must be runnable without
#     recompiling, and a green RESULT block over a stale DLL would be a lie.
#   * -ExecutePythonScript is added. It is the only route that runs a script
#     while the editor KEEPS TICKING: FEditorPythonExecuter refuses it inside a
#     commandlet (EditorPythonExecuter.cpp:186-189) and drives it from an
#     FTickableEditorObject (:49-111). PIE needs ticks, so a commandlet
#     (-run=PythonScript) cannot work here even though commandlets do not tick
#     (PythonScriptPlugin.cpp:1385).
#   * The editor is allowed to exit on its own. verify_loop.py drops
#     keep-python-script-alive when it is finished, which makes
#     FExecuterTickable::Tick call RequestExit() ->
#     GEngine->HandleDeferCommand("QUIT_EDITOR") (EditorPythonExecuter.cpp:71-78
#     and :119-127). The wrapper waits for that rather than killing anything.
#
# EXIT CODES
#   0  every stage PASS or SKIP, RESULT block present
#   1  at least one stage FAIL
#   2  the editor exited but produced no RESULT block (harness crash or hang)
#   3  PRECONDITION V-0: the Python Editor Script Plugin is not enabled
#   4  the editor never came up, or :8000 never served HTTP
#
# USAGE
#   pwsh -File E:\GNight\_staging\build\verify_loop.ps1
#   pwsh -File E:\GNight\_staging\build\verify_loop.ps1 -Build      # compile first
#   pwsh -File E:\GNight\_staging\build\verify_loop.ps1 -TimeoutMin 25

[CmdletBinding()]
param(
    [switch]$Build,
    [int]$TimeoutMin = 20,
    [switch]$KeepEditor
)

$ErrorActionPreference = 'Continue'

# --- paths -----------------------------------------------------------------
$Project      = 'E:\GNight'
$Uproject     = "$Project\NightWithGrandpa.uproject"
$Editor       = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$Script       = 'E:\GNight\_staging\build\verify_loop.py'
$ResultFile   = 'E:\GNight\_staging\build\verify_loop_result.txt'
$LogDir       = "$Project\Saved\Logs"
$RestoreJson  = "$Project\Saved\Autosaves\PackageRestoreData.json"
$ResultBegin  = '=== BEGIN GN-VERIFY RESULT v1 ==='
$ResultEnd    = '=== END GN-VERIFY RESULT v1 ==='

function Say([string]$m) { Write-Output $m }

# ---------------------------------------------------------------------------
# 0. PRECONDITION V-0 -- the Python Editor Script Plugin.
#
# PythonScriptPlugin.uplugin declares "EnabledByDefault": false, and
# NightWithGrandpa.uproject:16-77 does not list it, so -ExecutePythonScript
# cannot run at all until it is enabled. -ForceEnablePython /
# -EnablePython (PythonScriptPlugin.cpp:110-153) only work once the plugin
# MODULE is loaded, which requires it to be enabled -- there is no command line
# that turns the plugin on from nothing. This check is deliberately fatal and
# early: without it the wrapper would sit for the whole timeout and then blame
# the harness.
# ---------------------------------------------------------------------------
Say '=== precondition ==='
$uprojectText = Get-Content -LiteralPath $Uproject -Raw
if ($uprojectText -notmatch '"PythonScriptPlugin"\s*:\s*true') {
    Say 'V-0 FAIL: the Python Editor Script Plugin is not enabled for this project.'
    Say '  evidence: PythonScriptPlugin.uplugin -> "EnabledByDefault": false'
    Say '             NightWithGrandpa.uproject   -> no "PythonScriptPlugin" entry'
    Say '  one-line fix (NOT applied by this script -- it is a .uproject edit):'
    Say '    add to the "Plugins" array in E:\GNight\NightWithGrandpa.uproject:'
    Say '      { "Name": "PythonScriptPlugin", "Enabled": true },'
    Say '  Research/pie_verification_plan_2026-09-27.md section 2 has the patch.'
    exit 3
}
if (-not (Test-Path -LiteralPath $Editor))    { Say "V-0 FAIL: no editor at $Editor"; exit 3 }
if (-not (Test-Path -LiteralPath $Script))     { Say "V-0 FAIL: no harness at $Script"; exit 3 }
Say 'V-0 ok: PythonScriptPlugin enabled, editor and harness present.'

# A stale result file would read as a green run. Delete it BEFORE the launch.
if (Test-Path -LiteralPath $ResultFile) {
    Remove-Item -LiteralPath $ResultFile -Force
    Say "removed stale $ResultFile"
}

# ---------------------------------------------------------------------------
# 1. ==== PROCESS GUARD, reused verbatim from rebuild_and_launch.ps1 ==========
# ---------------------------------------------------------------------------
Say '=== stopping editor ==='
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

if ($Build) {
    Say '=== build (-Build was requested) ==='
    Push-Location $Project
    $out = & "$Project\.buildfix\build-msvc.ps1" 2>&1
    Pop-Location
    $out | Select-String -Pattern 'error|Result:|Total execution' | Select-Object -Last 8
    $dll = "$Project\Binaries\Win64\UnrealEditor-GrandpaNight.dll"
    if (Test-Path $dll) {
        $f = Get-Item $dll
        Say ("DLL {0} bytes  {1}" -f $f.Length, $f.LastWriteTime)
    }
} else {
    Say '=== build skipped (pass -Build to compile first) ==='
}

Say '=== pre-arm RestoreEnabled=false ==='
$p = $RestoreJson
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    # UTF-16LE, no BOM - byte-identical in format to what the editor writes
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Say 'armed'
} else {
    Say ("no $p on disk - nothing to arm")
}

Say '=== launch ==='
$proc = Start-Process -FilePath $Editor `
    -ArgumentList "`"$Uproject`"", "-ModelContextProtocolStartServer", "-ModelContextProtocolPort=8000", `
                  "-ExecutePythonScript=`"$($Script -replace '\\','/')`"" `
    -WindowStyle Minimized -PassThru
Say ("editor pid {0}" -f $proc.Id)

# ---------------------------------------------------------------------------
# 2. Wait: :8000 must serve HTTP, AND the RESULT block must land.
#
# Both are checked in one loop because they answer different questions. A dead
# :8000 with no RESULT block is the PackageRestoreData stall above (exit 4). A
# dead :8000 WITH a RESULT block means the harness finished and the editor is
# on its way out, which is fine. The RESULT block is authoritative.
# ---------------------------------------------------------------------------
$deadline   = (Get-Date).AddMinutes($TimeoutMin)
$mcpOk      = $false
$resultSeen = $false
$logFile    = $null
$lastLogLen = 0
$stallTicks = 0

while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 10

    # newest log, so rotation cannot hide the block
    try {
        $logFile = Get-ChildItem -Path $LogDir -Filter 'NightWithGrandpa*.log' -File `
                    | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    } catch { $logFile = $null }

    if (-not $mcpOk) {
        try {
            $r = Invoke-WebRequest -Uri "http://127.0.0.1:8000/mcp" -Method Post `
                -Headers @{ Accept = 'application/json, text/event-stream' } `
                -Body '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"p","version":"1"}}}' `
                -TimeoutSec 8
            if ($r.StatusCode -eq 200) { Say 'MCP serving (HTTP 200)'; $mcpOk = $true }
        } catch {
            $stallTicks++
            if ($stallTicks -eq 6) {
                Say 'MCP still not serving after ~60s.'
                Say '  If this persists past 2 minutes the known cause is the'
                Say '  PackageRestoreData.json restore (see header). Confirm:'
                Say ("    Select-String -Path `"$RestoreJson`" -Pattern 'RestoreEnabled'")
            }
        }
    }

    if (Test-Path -LiteralPath $ResultFile) {
        $resultSeen = $true
        Say 'RESULT block written - waiting for the editor to quit on its own.'
        break
    }

    if ($proc.HasExited) {
        Say ("editor exited early with code {0}" -f $proc.ExitCode)
        break
    }
}

# The harness asks the editor to quit; give it a bounded grace period, then
# report rather than kill, so a hung editor stays inspectable.
$grace = (Get-Date).AddMinutes(3)
while (-not $proc.HasExited -and (Get-Date) -lt $grace) { Start-Sleep -Seconds 5 }
$editorExited = $proc.HasExited
if (-not $editorExited) {
    Say "editor (pid $($proc.Id)) did not exit within the grace period; leaving it running for inspection."
    if ($KeepEditor) { Say '-KeepEditor was set, so it stays up.' }
}

# ---------------------------------------------------------------------------
# 3. Read the evidence artifact and decide the exit code.
# ---------------------------------------------------------------------------
Say '=== RESULT ==='
if (-not (Test-Path -LiteralPath $ResultFile)) {
    Say "no RESULT block at $ResultFile"
    if ($logFile) {
        Say "--- last 40 GNVERIFY lines from $($logFile.FullName) ---"
        Select-String -Path $logFile.FullName -Pattern 'GNVERIFY' -ErrorAction SilentlyContinue |
            Select-Object -Last 40 | ForEach-Object { $_.Line }
    }
    if (-not $mcpOk) { Say 'the editor never served :8000 -- see exit code 4 in the header.'; exit 4 }
    exit 2
}

$block = Get-Content -LiteralPath $ResultFile -Raw
Write-Output $block

$lines     = $block -split "`r?`n"
$stageLines = @($lines | Where-Object { $_ -match '^STAGE ' })
$pass      = @($stageLines | Where-Object { $_ -match '^STAGE \S+ PASS(\s|$)' }).Count
$fail      = @($stageLines | Where-Object { $_ -match '^STAGE \S+ FAIL(\s|$)' }).Count
$skip      = @($stageLines | Where-Object { $_ -match '^STAGE \S+ SKIP(\s|$)' }).Count
$beginOk   = $block -match [regex]::Escape($ResultBegin)
$endOk     = $block -match [regex]::Escape($ResultEnd)

Say '--- stage lines ---'
$stageLines | ForEach-Object { Write-Output $_ }
Say '--- tally ---'
Say ("stages={0} pass={1} fail={2} skip={3} block_delimited={4}" -f `
     $stageLines.Count, $pass, $fail, $skip, ($beginOk -and $endOk))

if ($stageLines.Count -eq 0)  { Say 'RESULT block carried no STAGE lines.'; exit 2 }
if (-not ($beginOk -and $endOk)) { Say 'RESULT block delimiters missing or truncated.'; exit 2 }

# The expected failure is named, not tolerated blindly. S21 is the only stage
# designed to be red on the shipped code: FinishNight broadcasts Blueprint
# events and nothing else, and no Blueprint implements them. S17 USED to be on
# this list and was removed on 2026-09-27 when a parallel lane added the
# UE_LOG to AGNThreat::SetState (GNThreat.cpp:239) -- if it ever goes red again,
# that log line was removed and this list is not the reason.
$expectedFails = @('S21_TERMINAL_LOG_GAP')
$unexpected = @()
foreach ($l in $stageLines) {
    if ($l -match '^STAGE (\S+) FAIL(\s|$)') {
        $id = $Matches[1]
        if ($expectedFails -notcontains $id) { $unexpected += $id }
    }
}
if ($unexpected.Count -gt 0) {
    Say ("UNEXPECTED failures: {0}" -f ($unexpected -join ', '))
}
$stillFailing = @($expectedFails | Where-Object {
    $stageLines | Where-Object { $_ -match ('^STAGE ' + [regex]::Escape($_) + ' FAIL(\s|$)') }
})

Say ("fail={0} (of which documented-as-expected: {1})" -f $fail, $stillFailing.Count)

if ($fail -gt 0) { exit 1 }
exit 0
