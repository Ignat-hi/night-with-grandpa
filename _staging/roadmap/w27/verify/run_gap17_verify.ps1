# run_gap17_probe.ps1 -- w27 post-fix verification run of the w26 GAP-17 probe (unmodified copy) (pwsh 7).
#
# One editor process, one synchronous read-only Python script
# (gap17_probe.py), one JSON result (gap17_probe_result.json).
# Shape copied from _staging/roadmap/w24/gap19/run_gap19.ps1 (kill -> re-arm
# PackageRestoreData -> launch -unattended -> poll the -abslog tail with a
# deadline -> copy the log with a bounded retry -> kill -> prove alive=0 ->
# print the receipt lines from the COPY) with the launch flags of the w23
# `file` route (_staging/roadmap/w23/editor/w23_run.ps1:405-429).
#
# !! DO NOT RUN THIS WHILE ANY OTHER LANE HOLDS AN EDITOR !!
# The precondition step below kills EVERY UnrealEditor / UnrealEditor-Cmd
# process on the machine, as run_gap19.ps1 does.  If the GAP-19 lane (or any
# other editor lane) is live, wait for it to finish first.  Your ownership is
# files only; running the probe is the orchestrator's call.
#
# LOAD-BEARING FLAGS ON THIS HOST (same as w19_run.ps1 / w23_run.ps1 / run_gap19.ps1)
# -----------------------------------------------------------------------------------
# -unattended        skips the "Target Upgrade Required" modal (LaunchEngineLoop.cpp:6743)
#                    that otherwise blocks before any Python runs.
# -nopause           suppresses the "press any key" pause on exit.
# -NoLiveCoding      no Live Coding mutex while the editor boots.
# -nosplash          no splash screen; irrelevant to the data path but standard here.
# -ForceEnablePython the Python plugin is enabled for this run.
# -ExecutePythonScript=<py>  the `file` route (w23_run.ps1:101-109): the editor
#                    runs the script synchronously and QUITS when the script ends
#                    (EditorPythonExecuter.cpp:71-78).  gap17_probe.py registers no
#                    slate callback and no keep-alive, so the editor exits by itself
#                    after the DONE line; the poll loop still handles a hang via the
#                    deadline and the post-run kill.
# -nullrhi           no render device needed for a data probe (w23 probe stages use
#                    rhi=$false); the w19 rotator constants are world-space numbers
#                    and do not depend on rendering.
# -DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal)
#                    LOAD-BEARING ON THIS HOST, measured 2026-12-10: the IPv6
#                    loopback stack is down (`ping -6 ::1` -> General failure) and
#                    the engine's Zen endpoint is hardcoded to [::1], so the default
#                    `Installed` DDC graph dies ~60 s in at
#                    DerivedDataCacheFactory.cpp:357 "Unable to use cache graph
#                    'Installed' ... no writable nodes available"
#                    (_staging/roadmap/w24/gap19/gap19_pie_20261210-204157.log.copy:1511).
#                    The value is the identical default w19_run.ps1:77 and
#                    w23_run.ps1:92 carry.
#
# NO BUILD, NO LINT, NO SOURCE/CONFIG/CONTENT CHANGE: this runner only launches the
# editor binary against the existing project, reads the log, and kills the editor.
# The probe itself never calls a save API; the only file it writes is
# gap17_probe_result.json.
#
# EXIT CODES (same convention as run_gap19.ps1)
#   0  probe printed `[w26] GAP17PROBE DONE ok=1`, JSON exists, editor alive=0
#   1  the probe did not finish, finished ok=0, JSON is missing, or an editor survived
#   2  precondition / infrastructure failure (missing exe/project/script, marker
#      contract absent from the script source, or an editor survived the zombie kill)
param(
    [string] $Log = 'E:\GNight\_staging\roadmap\w27\verify\gap17_verify.log',
    [int]    $TimeoutSeconds = 900
)

$ErrorActionPreference = 'Continue'
$HERE   = 'E:\GNight\_staging\roadmap\w27\verify'
$SCRIPT = Join-Path $HERE 'gap17_probe.py'
$JSON   = Join-Path $HERE 'gap17_probe_result.json'
$EXE    = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
$UPROJ  = 'E:\GNight\NightWithGrandpa.uproject'
$MARKER = '[w26] GAP17PROBE DONE'

function Say($m) { Write-Output $m }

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

Say '=== w26 GAP-17 probe preconditions ==='
if (-not (Test-Path -LiteralPath $EXE))    { Say "FATAL: no editor at $EXE"; exit 2 }
if (-not (Test-Path -LiteralPath $SCRIPT)) { Say "FATAL: no probe script at $SCRIPT"; exit 2 }
if (-not (Test-Path -LiteralPath $UPROJ))  { Say "FATAL: no project at $UPROJ"; exit 2 }
if (-not (Test-Path -LiteralPath $HERE))   { Say "FATAL: no output dir at $HERE"; exit 2 }

# FAIL-CLOSED marker contract (w23_run.ps1:269-289): the literal marker must exist in
# the probe's own source, so a wording drift is caught before an editor is spent.
$src = ''
try { $src = [string](Get-Content -LiteralPath $SCRIPT -Raw -Encoding UTF8 -ErrorAction Stop) } catch { $src = '' }
if (-not $src.Contains($MARKER)) {
    Say "FATAL: marker '$MARKER' not present in $SCRIPT -- refusing to launch"
    exit 2
}
Say "marker check: OK ('$MARKER' present in $SCRIPT)"

Say "editor : $EXE"
Say "project: $UPROJ"
Say "script : $SCRIPT"
Say "log    : $Log"
Say "json   : $JSON"

Say ''
Say '=== kill any zombie editor (WARNING: this kills ANY live editor, incl. another lane''s) ==='
$z = Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue
if ($z) {
    Say ("killing: " + (($z | ForEach-Object { "$($_.ProcessName):$($_.Id)" }) -join ', '))
    $z | Stop-Process -Force
}
Start-Sleep -Seconds 6
$still = Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue
if ($still) {
    Say 'FATAL: an editor survived Stop-Process; not launching over it'
    exit 2
}
Say 'no editor process is running'

# Re-arm the autosave restore dialog.  The file is UTF-16 in practice: read/write via
# Unicode over raw bytes, TrimStart U+FEFF (w23_run.ps1 header note 3).
$prd = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path -LiteralPath $prd) {
    try {
        $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($prd)).TrimStart([char]0xFEFF)
        $t2 = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
        if ($t2 -ne $t) {
            [System.IO.File]::WriteAllBytes($prd, [System.Text.Encoding]::Unicode.GetBytes($t2))
            Say 'PackageRestoreData: RestoreEnabled true -> false'
        } else {
            Say 'PackageRestoreData: already disarmed'
        }
    } catch {
        Say ("PackageRestoreData: re-arm failed (continuing): " + $_.Exception.Message)
    }
} else {
    Say 'PackageRestoreData: absent (nothing to re-arm)'
}

if (Test-Path -LiteralPath $Log)  { Remove-Item -LiteralPath $Log  -Force -ErrorAction SilentlyContinue }
if (Test-Path -LiteralPath $JSON) { Remove-Item -LiteralPath $JSON -Force -ErrorAction SilentlyContinue }

# No spaces in the DDC value: Start-Process joins the argument array with spaces.
$pyPath = $SCRIPT -replace '\\', '/'
$ddcArg = '-DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal)'
$argList = @(
    ('"{0}"' -f $UPROJ),
    '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding', '-ForceEnablePython',
    ('-ExecutePythonScript={0}' -f $pyPath),
    '-nullrhi',
    $ddcArg,
    ('-abslog={0}' -f $Log)
)
$env:W26_GAP17_ABSLOG = $Log
$env:W19_ABSLOG = $Log
$env:W10A_ABSLOG = $Log

Say ''
Say '=== launch (-nullrhi data probe) ==='
Say ("argv : " + ($argList -join ' '))
Say "abslog: $Log  (exported as W26_GAP17_ABSLOG / W19_ABSLOG / W10A_ABSLOG)"
try {
    $proc = Start-Process -FilePath $EXE -ArgumentList $argList -PassThru -WindowStyle Normal -ErrorAction Stop
} catch {
    Say ("FATAL: editor launch failed: " + $_.Exception.Message)
    exit 2
}
Say ("editor pid = " + $proc.Id)

$start = Get-Date
$deadline = $start.AddSeconds($TimeoutSeconds)
$done = $false
$exited = $false
$sawVerdict = ''
while ((Get-Date) -lt $deadline) {
    $up = [bool](Get-Process UnrealEditor -ErrorAction SilentlyContinue)
    $kb = if (Test-Path -LiteralPath $Log) { [int]((Get-Item -LiteralPath $Log).Length / 1024) } else { 0 }
    $lastSeen = ''
    if (Test-Path -LiteralPath $Log) {
        $tail = Read-Tail $Log
        if ($tail -eq '') {
            $lastSeen = 'log tail unreadable (bounded retry next tick)'
        } else {
            if ($tail.Contains($MARKER)) { $done = $true }
            $last = ($tail -split "`r?`n" | Where-Object { $_.Contains('[w26] GAP17PROBE') } | Select-Object -Last 1)
            if ($last) { $lastSeen = ($last -replace '^.*\[w26\] GAP17PROBE ', '') }
            $vm = ($tail -split "`r?`n" | Where-Object { $_.Contains('[w26] GAP17PROBE VERDICT ') } | Select-Object -Last 1)
            if ($vm -and $vm.Trim() -ne '') { $sawVerdict = $vm.Trim() }
        }
    }
    Say ("t=$([int]((Get-Date) - $start).TotalSeconds)s up=$up log_kb=$kb last=[$lastSeen]")
    if ($done) { break }
    if (-not $up -and [int]((Get-Date) - $start).TotalSeconds -gt 60) { $exited = $true; break }
    Start-Sleep -Seconds 5
}
Say "=== poll finished done=$done editor_exited=$exited verdict_seen=[$sawVerdict] ==="

Start-Sleep -Seconds 8
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$copy = Join-Path $HERE ("gap17_verify_{0}.log.copy" -f $stamp)
$copied = $false
for ($i = 0; $i -lt 20; $i++) {
    try { Copy-Item -LiteralPath $Log -Destination $copy -Force -ErrorAction Stop; $copied = $true; break }
    catch { Start-Sleep -Milliseconds 1500 }
}
Say "log copy: $copy  copied=$copied"

$lines = @()
if ($copied) { $lines = [System.IO.File]::ReadAllLines($copy) }

Say ''
Say '=== [w26] GAP17PROBE lines (from the COPY) ==='
if ($copied) {
    $sel = $lines | Where-Object { $_.Contains('[w26] GAP17PROBE') }
    $sel | ForEach-Object { Say $_ }
    Say ("GAP17PROBE lines total = " + @($sel).Count)
} else {
    Say 'NO COPY -- the log could not be read; every claim below is UNVERIFIED'
}

Say ''
Say '=== python / engine errors in the same log ==='
if ($copied) {
    $errs = $lines | Where-Object {
        $_.Contains('LogPython: Error') -or $_.Contains('Traceback (most recent call last)') -or
        $_.Contains('Fatal error')
    }
    $errs | Select-Object -First 120 | ForEach-Object { Say $_ }
    Say ("error-ish lines total = " + @($errs).Count)
}

Say ''
Say '=== kill editor and prove alive=0 ==='
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 5
$alive = @(Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue).Count
if ($alive -gt 0) {
    Say "WARN: $alive editor process(es) survived the post-run kill"
} else {
    Say 'editor alive=0'
}

Say ''
Say '=== JSON result summary ==='
$jsonOk = $false
if (Test-Path -LiteralPath $JSON) {
    try {
        $J = Get-Content -LiteralPath $JSON -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
        $jsonOk = $true
        Say ("verdict=$($J.verdict) ok=$($J.ok) probe_version=$($J.probe_version) pid=$($J.editor_pid) rhi=$($J.rhi_mode)")
        Say ("errors=$(@($J.errors).Count) all_maps_identity_ok=$($J.all_maps_identity_ok)")
        foreach ($m in @('L_ParkNight', 'L_FactoryNight', 'L_HomeDawn')) {
            $mi = $J.maps.$m
            if ($mi) { Say ("map $m all_ok=$($mi.all_ok) map_name_assert=$($mi.map_name_assert) load_form=$($mi.load_form)") }
            else     { Say ("map $m MISSING from json") }
        }
        foreach ($p in $J.steps.PSObject.Properties) {
            Say ("step $($p.Name) ok=$($p.Value.ok) errors=$($p.Value.error_count)")
        }
        if (@($J.errors).Count -gt 0) {
            Say '--- errors (first 40) ---'
            @($J.errors) | Select-Object -First 40 | ForEach-Object { Say ("  " + $_) }
        }
    } catch {
        Say ("json parse failed: " + $_.Exception.Message)
    }
} else {
    Say "json missing: $JSON"
}

$doneOk = $false
if ($copied) {
    $doneLine = $lines | Where-Object { $_.Contains($MARKER) } | Select-Object -Last 1
    if ($doneLine) {
        Say "DONE: $doneLine"
        $doneOk = $doneLine.Contains('ok=1')
    }
}

Say ''
Say '=== w26 GAP-17 probe RESULT ==='
Say "done=$done done_ok=$doneOk json_ok=$jsonOk alive=$alive"
Say "json : $JSON"
Say "log  : $copy"
if (-not $done)    { exit 1 }
if (-not $doneOk)  { exit 1 }
if (-not $jsonOk)  { exit 1 }
if ($alive -gt 0)  { exit 1 }
exit 0
