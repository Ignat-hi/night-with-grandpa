# run_gap19.ps1 -- w24 GAP-19 certification lane: one editor, one driver, N PIE
# sessions. Shape copied from run_w10a_night2.ps1 (which produced the w10a
# night2 receipt): kill -> re-arm PackageRestoreData -> launch -unattended ->
# poll the -abslog tail with a deadline -> copy the log with a bounded retry ->
# kill -> prove alive=0 -> print the receipt lines from the COPY.
#
# -unattended is LOAD-BEARING: without it the editor stops at the "Target
# Upgrade Required" modal (LaunchEngineLoop.cpp:6743) before any script runs.
#
# -DDC=(...InstalledLocal) is LOAD-BEARING ON THIS HOST, measured 2026-12-10.
# Without it the first boot dies ~60 s in at
#   DerivedDataCacheFactory.cpp:357  "Unable to use cache graph 'Installed'
#   because it has no writable nodes available"
# (_staging/roadmap/w24/gap19/gap19_pie_20261210-204157.log.copy:1511), after
# ~31 s of `Unable to reach Local Unreal Zen Storage Server HTTP service at
# http://[::1]:8558: Failed: Could not connect to server (7)` (:1383).
# Root cause measured this session: the IPv6 loopback stack is DOWN on this
# host -- `ping -6 ::1` => "General failure", 100% loss, and a raw TCP connect
# to [::1]:8558 fails as NETWORK UNREACHABLE while 127.0.0.1:8558 fails as
# actively refused (_staging/roadmap/w24/gap19/ipv6_probe.ps1 output) -- and
# the engine's Zen endpoint is hardcoded to [::1], so the default `Installed`
# DDC graph can never have a writable node here. The value below is the same
# graph list every editor lane on this host has used since 2026-12-09
# (_staging/roadmap/w23/editor/w23_run.ps1:81-92 and
# _staging/roadmap/w19/w19_run.ps1:77 both carry the identical default with
# the identical reason; _staging/roadmap/w10a/cook_pack.ps1:84 records the same
# fatal for the cooker). It changes only which DDC stores are used -- no Zen
# node, no server, no IPv6 -- and touches nothing the GAP-19 arms measure.
# No -ModelContextProtocolStartServer flag is needed: the MCP server starts by
# itself (`Starting MCP server on port 8000`, proven w10a night2 log copy:2823,
# PIE START via MCP :3727).
#
# NO BUILD AND NO LINT: the tree is build-green (w23 merged gate: build
# `Result: Succeeded`, lint PASS 0/77, suites 404/403/1 -nullrhi and 411/410/1
# RHI). This lane changes no Source/Config/Content and must not rebuild.
#
# Exit codes: 0 = driver printed `[w23] GAP19 DONE ok=1`
#             1 = the driver did not finish (or finished ok=0)
#             2 = precondition / infrastructure failure
param(
    [string] $Log = 'E:\GNight\_staging\roadmap\w24\gap19\gap19_pie.log',
    [int]    $TimeoutSeconds = 5400
)

$ErrorActionPreference = 'Continue'
$HERE   = 'E:\GNight\_staging\roadmap\w24\gap19'
$DRIVER = Join-Path $HERE 'gap19_pie_driver.py'
$JSON   = Join-Path $HERE 'gap19_pie_result.json'
$EXE    = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
$UPROJ  = 'E:\GNight\NightWithGrandpa.uproject'

function Say($m) { Write-Output $m }

Say '=== w24 GAP-19 preconditions ==='
if (-not (Test-Path $EXE))   { Say "FATAL: no editor at $EXE"; exit 2 }
if (-not (Test-Path $DRIVER)){ Say "FATAL: no driver at $DRIVER"; exit 2 }
if (-not (Test-Path $UPROJ)) { Say "FATAL: no project at $UPROJ"; exit 2 }
Say "editor : $EXE"
Say "driver : $DRIVER"
Say "log    : $Log"
Say "json   : $JSON"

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

$execCmd = '-ExecCmds="py E:/GNight/_staging/roadmap/w24/gap19/gap19_pie_driver.py"'
# No spaces in the value: Start-Process joins the argument array with spaces.
$ddcArg  = '-DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal)'
# The driver's Live/LogTail must read THE log this launch writes. Exported here
# AND passed as -abslog below; w10a_common._resolve_log_path tries the env var
# first, then the editor command line (AGENTS.md section 3 trap 5b).
$env:W10A_ABSLOG = $Log
Say ''
Say '=== launch (full RHI; boot ~9 min, then up to 10 PIE sessions) ==='
Say "argv: $execCmd"
Say "ddc : $ddcArg  (IPv6 loopback is down on this host; see header)"
Say "abslog: $Log  (exported as W10A_ABSLOG to the editor process)"
Start-Process -FilePath $EXE `
    -ArgumentList "`"$UPROJ`"", '-nosplash', '-unattended', '-nopause', '-NoLiveCoding', `
                  $execCmd, $ddcArg, "-abslog=$Log" `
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
$sawVerdict = ''
while ((Get-Date) -lt $deadline) {
    $up = [bool](Get-Process UnrealEditor -ErrorAction SilentlyContinue)
    $kb = if (Test-Path $Log) { [int]((Get-Item $Log).Length / 1024) } else { 0 }
    $marker = ''
    $pump = 'no'
    if (Test-Path $Log) {
        $tail = Read-Tail $Log
        if ($tail -eq '') { $marker = 'log tail unreadable (bounded retry next tick)' }
        else {
            if ($tail.Contains('[w23] GAP19 DONE')) { $done = $true }
            $last = ($tail -split "`r?`n" | Where-Object { $_.Contains('[w23] GAP19') } | Select-Object -Last 1)
            if ($last) { $marker = ($last -replace '^.*\[w23\] GAP19 ', '') }
            if ($tail.Contains('pump registered')) { $pump = 'YES' }
            $vm = ($tail -split "`r?`n" | Where-Object { $_.Contains('GAP19 VERDICT:') } | Select-Object -Last 1)
            if ($vm -and $vm.Trim() -ne '') { $sawVerdict = $vm.Trim() }
        }
    }
    Say ("t=$([int]((Get-Date) - $start).TotalSeconds)s up=$up pump=$pump log_kb=$kb last=[$marker]")
    if ($done) { break }
    if (-not $up -and [int]((Get-Date) - $start).TotalSeconds -gt 60) { $exited = $true; break }
    Start-Sleep -Seconds 5
}
Say "=== poll finished done=$done editor_exited=$exited verdict_seen=[$sawVerdict] ==="

Start-Sleep -Seconds 10
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$copy  = "E:\GNight\_staging\roadmap\w24\gap19\gap19_pie_$stamp.log.copy"
$copied = $false
for ($i = 0; $i -lt 20; $i++) {
    try { Copy-Item $Log $copy -Force -ErrorAction Stop; $copied = $true; break }
    catch { Start-Sleep -Milliseconds 1500 }
}
Say "log copy: $copy  copied=$copied"

$lines = @()
if ($copied) { $lines = [System.IO.File]::ReadAllLines($copy) }

Say ''
Say '=== [w23] GAP19 receipt lines (from the COPY) ==='
if ($copied) {
    $sel = $lines | Where-Object { $_.Contains('[w23] GAP19') -or $_.Contains('GAP19 VERDICT:') }
    $sel | ForEach-Object { Say $_ }
    Say ("GAP19 lines total = " + @($sel).Count)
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

Say ''
Say '=== kill editor and prove alive=0 ==='
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 5
$alive = Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue
if ($alive) {
    $n = @($alive).Count
    Say "WARN: $n editor process(es) survived the post-run kill"
} else {
    Say 'editor alive=0'
}

$doneOk = $false
if ($copied) {
    $doneLine = $lines | Where-Object { $_.Contains('[w23] GAP19 DONE') } | Select-Object -Last 1
    if ($doneLine) {
        Say "DONE: $doneLine"
        $doneOk = $doneLine.Contains('ok=1')
    }
}

Say ''
Say '=== w24 GAP-19 RESULT ==='
Say "driver_finished=$done done_ok=$doneOk"
Say "json : $JSON"
Say "log  : $copy"
if (-not $done)      { exit 1 }
if (-not $doneOk)    { exit 1 }
exit 0
