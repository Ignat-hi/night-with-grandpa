# run_w10a.ps1 -- W10a: launch the UE 5.9 editor ONCE, run the Python pack, capture
# the receipt lines, then (after the editor is dead) run the RHI suite population.
#
# SHAPE, and where each piece comes from:
#   kill -> re-arm PackageRestoreData -> launch -> poll the -abslog with a deadline
#     _staging/w99_e1_clothfix_go.ps1:10-63 -- proven on UE 5.9 on 2026-12-07.
#   -unattended is LOAD-BEARING, not tidiness: without it the editor stops at the
#     "Target Upgrade Required" modal (gated by !FApp::IsUnattended() at
#     LaunchEngineLoop.cpp:6743) and answering No calls EngineExit() before any
#     script runs.  The whole block is quoted at w99_e1_clothfix_go.ps1:27-35.
#   full-RHI boot ~9 min: do NOT pass -nullrhi.  The render checks need RHI.
#   log copy with a bounded retry, then read the COPY: run_suite.ps1's own rule --
#     the engine holds -abslog open after death, and a swallowed throw becomes a
#     0-from-null verdict.
#   the suite runs in a SEPARATE PROCESS (`pwsh -File run_suite.ps1`): its exit
#     codes are 0..5 and `exit` inside a same-process call would take this script
#     with it.
#
# WHAT IT DOES NOT DO: it does not build, it does not lint, and it does not touch
# Source/, Config/, Content/ or the editor.  Build-green is a PRECONDITION the
# orchestrator owns; pass -BuildLog to make this script verify it, or read the WARN.
#
# Exit codes: 0 = master done and suite PASS (or skipped)
#             1 = the Python pack did not finish
#             2 = precondition / infrastructure failure
#             3 = suite ran and did not PASS
param(
    [string] $Log = 'E:\GNight\_staging\roadmap\w10a\w10a_editor.log',
    [int]    $TimeoutSeconds = 3600,
    [string] $BuildLog = '',
    [switch] $SkipSuite,
    [string] $SuiteTag = 'w10a_rhi',
    [int]    $SuiteTimeoutSeconds = 3600
)

$ErrorActionPreference = 'Continue'
$HERE   = 'E:\GNight\_staging\roadmap\w10a'
$MASTER = Join-Path $HERE 'w10a_master.py'
$JSON   = Join-Path $HERE 'w10a_master.json'
$EXE    = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
$UPROJ  = 'E:\GNight\NightWithGrandpa.uproject'
$SUITE  = 'E:\GNight\_staging\run_suite.ps1'

function Say($m) { Write-Output $m }

Say '=== W10a preconditions ==='
if (-not (Test-Path $EXE))   { Say "FATAL: no editor at $EXE"; exit 2 }
if (-not (Test-Path $MASTER)){ Say "FATAL: no master script at $MASTER"; exit 2 }
if (-not (Test-Path $UPROJ)) { Say "FATAL: no project at $UPROJ"; exit 2 }
Say "editor : $EXE"
Say "master : $MASTER"

# --- build-green precondition -------------------------------------------------
# Deliberately a WARN when no log is supplied: this script cannot prove a build it
# did not see, and inventing a failure would block a run the orchestrator has
# already gated.  With -BuildLog it is a hard check.
if ($BuildLog -ne '') {
    if (-not (Test-Path $BuildLog)) { Say "FATAL: -BuildLog not found: $BuildLog"; exit 2 }
    $bl = [System.IO.File]::ReadAllLines($BuildLog)
    $ok = @($bl | Where-Object { $_.Contains('Result: Succeeded') }).Count
    Say "build log: $BuildLog  'Result: Succeeded' lines = $ok"
    if ($ok -lt 1) { Say 'FATAL: the build log does not contain Result: Succeeded'; exit 2 }
} else {
    Say 'WARN: -BuildLog not supplied -- build-green is UNVERIFIED by this script.'
    Say '      The orchestrator must have seen Result: Succeeded before this launch.'
}

# --- no zombie editor: kill -> wait -> VERIFY (never launch over one) ---------
Say ''
Say '=== kill any zombie editor ==='
$z = Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue
if ($z) {
    Say ("killing: " + (($z | ForEach-Object { "$($_.ProcessName):$($_.Id)" }) -join ', '))
    $z | Stop-Process -Force
}
Start-Sleep -Seconds 6
$still = Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue
if ($still) { Say 'FATAL: an editor survived Stop-Process; not launching over it'; exit 2 }
Say 'no editor process is running'

# --- re-arm PackageRestoreData (the 5.9 crash-recovery dialog) ----------------
$prd = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $prd) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($prd)).TrimStart([char]0xFEFF)
    $t2 = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    if ($t2 -ne $t) {
        [System.IO.File]::WriteAllBytes($prd, [System.Text.Encoding]::Unicode.GetBytes($t2))
        Say 'PackageRestoreData: RestoreEnabled true -> false'
    } else {
        Say 'PackageRestoreData: already disarmed'
    }
} else {
    Say 'PackageRestoreData: absent (nothing to re-arm)'
}

# --- fresh log + fresh json ---------------------------------------------------
if (Test-Path $Log)  { Remove-Item $Log  -Force -ErrorAction SilentlyContinue }
if (Test-Path $JSON) { Remove-Item $JSON -Force -ErrorAction SilentlyContinue }

# --- launch -------------------------------------------------------------------
# `py <file>` via -ExecCmds is the route MEASURED to work on this 5.9 install
# (w99_e1_clothfix_go.ps1:39, E1 receipt).  -ExecutePythonScript= is the flag the
# brief names; it is documented by PythonScriptPlugin but was not exercised on 5.9
# here, so it is left commented rather than presented as proven.
$execCmd = '-ExecCmds="py E:/GNight/_staging/roadmap/w10a/w10a_master.py"'
# alternative, UNVERIFIED on 5.9: '-ExecutePythonScript=E:/GNight/_staging/roadmap/w10a/w10a_master.py'
Say ''
Say '=== launch (full RHI; boot ~9 min) ==='
Say "argv: $execCmd"
Start-Process -FilePath $EXE `
    -ArgumentList "`"$UPROJ`"", '-nosplash', '-unattended', '-nopause', '-NoLiveCoding', `
                  $execCmd, "-abslog=$Log" `
    -WindowStyle Normal

# Read only the tail.  A PIE night writes tens of MB; ReadAllText every 5 s for
# 30 minutes would be gigabytes of I/O for one marker.  The FileShare.ReadWrite
# open is the mcp.ps1 pattern -- .NET's default FileShare.Read would fail against
# the engine's live handle.
function Read-Tail([string]$path, [int]$maxBytes = 262144) {
    try {
        $fs = [System.IO.File]::Open($path, 'Open', 'Read', 'ReadWrite')
        try {
            $len = $fs.Length
            $startAt = [Math]::Max(0, $len - $maxBytes)
            $fs.Seek($startAt, 'Begin') | Out-Null
            $buf = New-Object byte[] ($len - $startAt)
            $read = $fs.Read($buf, 0, $buf.Length)
            return [System.Text.Encoding]::UTF8.GetString($buf, 0, $read)
        } finally { $fs.Dispose() }
    } catch { return '' }
}

$start = Get-Date
$deadline = $start.AddSeconds($TimeoutSeconds)
$done = $false
$exited = $false
while ((Get-Date) -lt $deadline) {
    $up = [bool](Get-Process UnrealEditor -ErrorAction SilentlyContinue)
    $kb = if (Test-Path $Log) { [int]((Get-Item $Log).Length / 1024) } else { 0 }
    $marker = ''
    $pump = 'no'
    if (Test-Path $Log) {
        $tail = Read-Tail $Log
        if ($tail -eq '') { $marker = 'log tail unreadable (bounded retry next tick)' }
        else {
            if ($tail.Contains('[w10a] MASTER DONE')) { $done = $true }
            $last = ($tail -split "`r?`n" | Where-Object { $_.Contains('[w10a] PHASE') } | Select-Object -Last 1)
            if ($last) { $marker = ($last -replace '^.*\[w10a\] ', '') }
            # A registered pump is the ONE launch-time risk that is silent otherwise:
            # no pump => no [w10a] lines at all, which looks identical to a slow boot.
            if ($tail.Contains('pump registered')) { $pump = 'YES' }
        }
    }
    Say ("t=$([int]((Get-Date) - $start).TotalSeconds)s up=$up pump=$pump log_kb=$kb last=[$marker]")
    if ($done) { break }
    if (-not $up -and [int]((Get-Date) - $start).TotalSeconds -gt 60) { $exited = $true; break }
    Start-Sleep -Seconds 5
}
Say "=== poll finished done=$done editor_exited=$exited ==="

# --- copy the log, THEN read the copy (bounded retry) -------------------------
Start-Sleep -Seconds 10
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$copy  = "E:\GNight\_staging\roadmap\w10a\w10a_editor_$stamp.log.copy"
$copied = $false
for ($i = 0; $i -lt 20; $i++) {
    try { Copy-Item $Log $copy -Force -ErrorAction Stop; $copied = $true; break }
    catch { Start-Sleep -Milliseconds 1500 }
}
Say "log copy: $copy  copied=$copied"

$lines = @()
if ($copied) { $lines = [System.IO.File]::ReadAllLines($copy) }

Say ''
Say '=== [w10a] receipt lines ==='
if ($copied) {
    $sel = $lines | Where-Object { $_.Contains('[w10a]') }
    $sel | Select-Object -First 400 | ForEach-Object { Say $_ }
    Say ("[w10a] lines total = " + @($sel).Count)
} else {
    Say 'NO COPY -- the log could not be read; every claim below is UNVERIFIED'
}

Say ''
Say '=== python / engine errors in the same log ==='
if ($copied) {
    $errs = $lines | Where-Object {
        $_.Contains('LogPython: Error') -or $_.Contains('Traceback (most recent call last)') -or
        $_.Contains('Fatal error') -or $_.Contains('LogPython: Error:')
    }
    $errs | Select-Object -First 120 | ForEach-Object { Say $_ }
    Say ("error-ish lines total = " + @($errs).Count)
}

# --- kill the editor, then verify --------------------------------------------
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 5
if (Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) {
    Say 'WARN: an editor process survived the post-run kill'
}

$master_ok = $false
if ($copied) {
    $doneLine = $lines | Where-Object { $_.Contains('[w10a] MASTER DONE') } | Select-Object -Last 1
    if ($doneLine) {
        Say "MASTER: $doneLine"
        $master_ok = $doneLine.Contains('ok=1')
    }
}
if (-not $done) { Say 'MASTER DID NOT FINISH: the Python pack stopped early -- partial json only' }

# --- suite population (separate process; its own timeout) --------------------
$suiteCode = -1
if ($SkipSuite) {
    Say ''
    Say '=== suite SKIPPED (-SkipSuite) ==='
} elseif (-not (Test-Path $SUITE)) {
    Say "WARN: no suite script at $SUITE"
} else {
    Say ''
    Say "=== RHI suite: $SUITE -Tag $SuiteTag -Rhi ==="
    $pwsh = 'C:\Program Files\PowerShell\7\pwsh.exe'
    if (-not (Test-Path $pwsh)) { $pwsh = 'pwsh' }
    $sp = Start-Process $pwsh -PassThru -NoNewWindow -ArgumentList @(
        '-NoProfile', '-File', $SUITE, '-Tag', $SuiteTag, '-Rhi',
        '-TimeoutSeconds', "$SuiteTimeoutSeconds"
    )
    $sdeadline = (Get-Date).AddSeconds($SuiteTimeoutSeconds + 300)
    while (-not $sp.HasExited -and (Get-Date) -lt $sdeadline) { Start-Sleep -Seconds 10 }
    if (-not $sp.HasExited) {
        Say 'suite exceeded its own timeout + 300 s; killing it'
        Stop-Process -Id $sp.Id -Force -ErrorAction SilentlyContinue
        $suiteCode = 124
    } else {
        $suiteCode = $sp.ExitCode
    }
    Say "suite exit code = $suiteCode  (0 PASS / 1 TESTS FAILED / 2 INFRA / 3 EMPTY / 4 INCOMPLETE / 5 CRASHED)"
}

Say ''
Say '=== W10a RESULT ==='
Say "master_finished=$done master_ok=$master_ok suite_exit=$suiteCode"
Say "json : $JSON"
Say "log  : $copy"
if (-not $done)      { exit 1 }
if (-not $master_ok) { exit 1 }
if ($suiteCode -ne -1 -and $suiteCode -ne 0) { exit 3 }
exit 0
