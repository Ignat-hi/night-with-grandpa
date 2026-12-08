# run_w10a_night2.ps1 -- the evasive PIE night, one launch, no suite.
#
# Shape copied from run_w10a.ps1 (which is the wrapper that produced Stage A's
# MASTER DONE ok=1): kill -> re-arm PackageRestoreData -> launch -unattended ->
# poll the -abslog tail with a deadline -> copy the log with a bounded retry ->
# kill -> print the receipt.  The differences are the driver script, the marker,
# and the absence of a suite section: this run changes no Source/Config/Content,
# so the tree is the one the gate suite already measured (309/308/1, -Rhi).
#
# -unattended is LOAD-BEARING: without it the editor stops at the "Target Upgrade
# Required" modal (LaunchEngineLoop.cpp:6743) before any script runs.
#
# Exit codes: 0 = night driver finished with an outcome line (survived OR failed)
#             1 = the driver did not finish, or reached no outcome
#             2 = precondition / infrastructure failure
param(
    [string] $Log = 'E:\GNight\_staging\roadmap\w10a\w10a_night2_editor.log',
    [int]    $TimeoutSeconds = 3600,
    [string] $BuildLog = ''
)

$ErrorActionPreference = 'Continue'
$HERE   = 'E:\GNight\_staging\roadmap\w10a'
$DRIVER = Join-Path $HERE 'w10a_night2.py'
$JSON   = Join-Path $HERE 'w10a_night2.json'
$EXE    = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
$UPROJ  = 'E:\GNight\NightWithGrandpa.uproject'

function Say($m) { Write-Output $m }

Say '=== W10a night2 preconditions ==='
if (-not (Test-Path $EXE))   { Say "FATAL: no editor at $EXE"; exit 2 }
if (-not (Test-Path $DRIVER)){ Say "FATAL: no driver at $DRIVER"; exit 2 }
if (-not (Test-Path $UPROJ)) { Say "FATAL: no project at $UPROJ"; exit 2 }
Say "editor : $EXE"
Say "driver : $DRIVER"

if ($BuildLog -ne '') {
    if (-not (Test-Path $BuildLog)) { Say "FATAL: -BuildLog not found: $BuildLog"; exit 2 }
    $bl = [System.IO.File]::ReadAllLines($BuildLog)
    $ok = @($bl | Where-Object { $_.Contains('Result: Succeeded') }).Count
    Say "build log: $BuildLog  'Result: Succeeded' lines = $ok"
    if ($ok -lt 1) { Say 'FATAL: the build log does not contain Result: Succeeded'; exit 2 }
} else {
    Say 'WARN: -BuildLog not supplied -- build-green is UNVERIFIED by this script.'
}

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

if (Test-Path $Log)  { Remove-Item $Log  -Force -ErrorAction SilentlyContinue }
if (Test-Path $JSON) { Remove-Item $JSON -Force -ErrorAction SilentlyContinue }

$execCmd = '-ExecCmds="py E:/GNight/_staging/roadmap/w10a/w10a_night2.py"'
# The driver's Watcher must read THE log this launch writes.  Run 1 hardcoded
# w10a_editor.log while this wrapper wrote w10a_night2_editor.log, so the Watcher
# tailed a stale Stage A file from 03:46 and reported chases=0/0 against a live
# night.  Exported here AND passed as -abslog below; the driver also parses the
# command line, so either channel alone is sufficient.
$env:W10A_ABSLOG = $Log
Say ''
Say '=== launch (full RHI; boot ~9 min, then one night up to 480 s) ==='
Say "argv: $execCmd"
Say "abslog: $Log  (exported as W10A_ABSLOG to the editor process)"
Start-Process -FilePath $EXE `
    -ArgumentList "`"$UPROJ`"", '-nosplash', '-unattended', '-nopause', '-NoLiveCoding', `
                  $execCmd, "-abslog=$Log" `
    -WindowStyle Normal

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
            if ($tail.Contains('[w10a] NIGHT2 DONE')) { $done = $true }
            $last = ($tail -split "`r?`n" | Where-Object { $_.Contains('[w10a] NIGHT2') } | Select-Object -Last 1)
            if ($last) { $marker = ($last -replace '^.*\[w10a\] ', '') }
            if ($tail.Contains('pump registered')) { $pump = 'YES' }
        }
    }
    Say ("t=$([int]((Get-Date) - $start).TotalSeconds)s up=$up pump=$pump log_kb=$kb last=[$marker]")
    if ($done) { break }
    if (-not $up -and [int]((Get-Date) - $start).TotalSeconds -gt 60) { $exited = $true; break }
    Start-Sleep -Seconds 5
}
Say "=== poll finished done=$done editor_exited=$exited ==="

Start-Sleep -Seconds 10
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$copy  = "E:\GNight\_staging\roadmap\w10a\w10a_night2_$stamp.log.copy"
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

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 5
if (Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) {
    Say 'WARN: an editor process survived the post-run kill'
}

$night_ok = $false
if ($copied) {
    $doneLine = $lines | Where-Object { $_.Contains('[w10a] NIGHT2 DONE') } | Select-Object -Last 1
    if ($doneLine) {
        Say "NIGHT2: $doneLine"
        $night_ok = $doneLine.Contains('ok=1')
    }
}

Say ''
Say '=== W10a night2 RESULT ==='
Say "driver_finished=$done night_ok=$night_ok"
Say "json : $JSON"
Say "log  : $copy"
if (-not $done)      { exit 1 }
if (-not $night_ok)  { exit 1 }
exit 0
