# run_w27_fix.ps1 -- w27 content-fix lane runner (pwsh 7).
#
# One editor process, one synchronous Python script (w27_fix.py), one JSON result
# (w27_fix_result.json).  Shape copied from run_gap17_probe.ps1 (w26): kill ->
# re-arm PackageRestoreData -> launch -unattended -> poll the -abslog tail with a
# deadline -> copy the log with a bounded retry -> kill -> prove alive=0 -> print
# the receipt lines from the COPY.
#
# !! DO NOT RUN THIS WHILE ANY OTHER LANE HOLDS AN EDITOR !!
# The precondition step below kills EVERY UnrealEditor / UnrealEditor-Cmd process
# on the machine, as run_gap17_probe.ps1 does.
#
# LOAD-BEARING FLAGS ON THIS HOST (same as run_gap17_probe.ps1)
#   -unattended -nopause -nosplash -log -NoLiveCoding -ForceEnablePython
#   -ExecutePythonScript=<py>  (the `file` route: the editor runs the script
#                              synchronously and QUITS when the script ends)
#   -nullrhi                   no render device needed for a data edit/save run
#   -DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal)
#                              load-bearing on this host (IPv6 loopback down)
#
# THIS RUNNER DOES WRITE: w27_fix.py edits and saves two mesh assets and three
# maps (see its header).  Before/after SHA256 are printed for the five targets so
# the disk change is visible in the wrapper log itself.
#
# EXIT CODES
#   0  script printed `[w27] W27FIX DONE ok=1`, JSON exists, editor alive=0
#   1  the script did not finish, finished ok=0, JSON is missing, or an editor survived
#   2  precondition / infrastructure failure
param(
    [string] $Log = 'E:\GNight\_staging\roadmap\w27\w27_fix.log',
    [int]    $TimeoutSeconds = 900
)

$ErrorActionPreference = 'Continue'
$HERE   = 'E:\GNight\_staging\roadmap\w27'
$SCRIPT = Join-Path $HERE 'w27_fix.py'
$JSON   = Join-Path $HERE 'w27_fix_result.json'
$EXE    = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
$UPROJ  = 'E:\GNight\NightWithGrandpa.uproject'
$MARKER = '[w27] W27FIX DONE'
$TARGETS = @(
    'E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap',
    'E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap',
    'E:\GNight\Content\GrandpaNight\Maps\L_HomeDawn.umap',
    'E:\GNight\Content\Art\PH_Props\SM_industrial_wall_lamp.uasset',
    'E:\GNight\Content\Art\PH_Industrial\SM_modular_factory_facade.uasset'
)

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

function Get-TargetHashes {
    $out = @{}
    foreach ($t in $TARGETS) {
        if (Test-Path -LiteralPath $t) {
            $h = (Get-FileHash -LiteralPath $t -Algorithm SHA256).Hash
            $l = (Get-Item -LiteralPath $t).Length
            $out[$t] = @{ hash = $h; len = $l; mtime = (Get-Item -LiteralPath $t).LastWriteTimeUtc.ToString('o') }
        } else {
            $out[$t] = @{ hash = 'MISSING'; len = 0; mtime = '' }
        }
    }
    return $out
}

Say '=== w27 content-fix preconditions ==='
if (-not (Test-Path -LiteralPath $EXE))    { Say "FATAL: no editor at $EXE"; exit 2 }
if (-not (Test-Path -LiteralPath $SCRIPT)) { Say "FATAL: no script at $SCRIPT"; exit 2 }
if (-not (Test-Path -LiteralPath $UPROJ))  { Say "FATAL: no project at $UPROJ"; exit 2 }
if (-not (Test-Path -LiteralPath $HERE))   { Say "FATAL: no output dir at $HERE"; exit 2 }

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

$hashBefore = Get-TargetHashes
Say ''
Say '=== target file hashes BEFORE ==='
foreach ($t in $TARGETS) {
    $h = $hashBefore[$t]
    Say ("{0}  len={1}  mtime={2}  {3}" -f $t, $h.len, $h.mtime, $h.hash)
}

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
$env:W27_ABSLOG = $Log
$env:W19_ABSLOG = $Log
$env:W10A_ABSLOG = $Log

Say ''
Say '=== launch (-nullrhi content-fix run) ==='
Say ("argv : " + ($argList -join ' '))
Say "abslog: $Log  (exported as W27_ABSLOG / W19_ABSLOG / W10A_ABSLOG)"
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
            $last = ($tail -split "`r?`n" | Where-Object { $_.Contains('[w27] W27FIX') } | Select-Object -Last 1)
            if ($last) { $lastSeen = ($last -replace '^.*\[w27\] W27FIX ', '') }
            $vm = ($tail -split "`r?`n" | Where-Object { $_.Contains('[w27] W27FIX VERDICT ') } | Select-Object -Last 1)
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
$copy = Join-Path $HERE ("w27_fix_{0}.log.copy" -f $stamp)
$copied = $false
for ($i = 0; $i -lt 20; $i++) {
    try { Copy-Item -LiteralPath $Log -Destination $copy -Force -ErrorAction Stop; $copied = $true; break }
    catch { Start-Sleep -Milliseconds 1500 }
}
Say "log copy: $copy  copied=$copied"

$lines = @()
if ($copied) { $lines = [System.IO.File]::ReadAllLines($copy) }

Say ''
Say '=== [w27] W27FIX lines (from the COPY) ==='
if ($copied) {
    $sel = $lines | Where-Object { $_.Contains('[w27] W27FIX') }
    $sel | ForEach-Object { Say $_ }
    Say ("W27FIX lines total = " + @($sel).Count)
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
Say '=== target file hashes AFTER ==='
$hashAfter = Get-TargetHashes
foreach ($t in $TARGETS) {
    $b = $hashBefore[$t]; $a = $hashAfter[$t]
    $chg = if ($b.hash -ne $a.hash) { 'CHANGED' } else { 'unchanged' }
    Say ("{0}  len={1}  mtime={2}  {3}  [{4}]" -f $t, $a.len, $a.mtime, $a.hash, $chg)
}

Say ''
Say '=== JSON result summary ==='
$jsonOk = $false
if (Test-Path -LiteralPath $JSON) {
    try {
        $J = Get-Content -LiteralPath $JSON -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
        $jsonOk = $true
        Say ("verdict=$($J.verdict) ok=$($J.ok) fix_version=$($J.fix_version) pid=$($J.editor_pid) rhi=$($J.rhi_mode)")
        Say ("errors=$(@($J.errors).Count) all_maps_identity_ok=$($J.all_maps_identity_ok)")
        foreach ($m in @('L_ParkNight', 'L_FactoryNight', 'L_HomeDawn')) {
            $mi = $J.maps.$m
            if ($mi) { Say ("map $m all_ok=$($mi.all_ok) map_name_assert=$($mi.map_name_assert) load_form=$($mi.load_form)") }
            else     { Say ("map $m MISSING from json") }
        }
        foreach ($p in $J.steps.PSObject.Properties) {
            Say ("step $($p.Name) ok=$($p.Value.ok) errors=$($p.Value.error_count)")
        }
        if ($J.materials_nanite) {
            foreach ($me in @($J.materials_nanite.meshes)) {
                Say ("nanite $($me.asset_path): pre_enabled=$($me.pre.enabled) post_enabled=$($me.post.enabled) action=$($me.action) saved=$($me.saved)")
            }
        }
        if ($J.park_rotators) {
            $pr = $J.park_rotators
            Say ("park: scanned=$($pr.scanned_actors) aaa_sm=$($pr.aaa_static_mesh_total) touched=$($pr.touched_count) skipped=$(@($pr.skipped).Count) untouched=$($pr.untouched_count) plan_mismatch=$(@($pr.untouched_plan_mismatch).Count) post_nonzero=$($pr.post.nonzero_pitch_or_roll_count) save=$($pr.save.saved)")
            Say ("park: plan_nonzero_yaw_missing=$(@($pr.plan_nonzero_yaw_labels_missing) -join ',')  saved_route=$($pr.save.route)")
        }
        if ($J.factory_lights) {
            $fl = $J.factory_lights
            Say ("factory_lights: matched=$(@($fl.matched_labels).Count) moved=$(@($fl.moved).Count) props_set=$(@($fl.props_set).Count) save=$($fl.save.saved) route=$($fl.save.route)")
        }
        if ($J.home_threat) {
            $ht = $J.home_threat
            Say ("home_threat: matched=$($ht.matched_count) touched=$(@($ht.touched).Count) save=$($ht.save.saved) route=$($ht.save.route)")
            foreach ($ta in @($ht.threat_actors)) {
                Say ("  threat $($ta.name) rot=$($ta.rotation) delta=$($ta.yaw_delta_vs_intent_stage_deg) mis_rotated=$($ta.mis_rotated)")
            }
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
Say '=== w27 content-fix RESULT ==='
Say "done=$done done_ok=$doneOk json_ok=$jsonOk alive=$alive"
Say "json : $JSON"
Say "log  : $copy"
if (-not $done)    { exit 1 }
if (-not $doneOk)  { exit 1 }
if (-not $jsonOk)  { exit 1 }
if ($alive -gt 0)  { exit 1 }
exit 0
