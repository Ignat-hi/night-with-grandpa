# run_w27_capture.ps1 -- w27 post-fix RHI frame capture runner (pwsh 7).
#
# One editor process per map (W27_CAPTURE_MAP), one Python script
# (w27_capture.py) that keeps itself alive through a slate post-tick callback,
# captures the station list, writes capture_<MAP>_latest.json and prints
# `[w27] W27CAPTURE DONE ...`; the runner polls the -abslog tail with a deadline,
# copies the log, kills the editor, proves alive=0 and prints the receipt.
#
# READ-ONLY ON CONTENT: w27_capture.py saves no actor, asset or level.  The
# Factory floor-ablation station hides SM_FactoryFloor with
# AActor.set_is_temporarily_hidden_in_editor(True) and restores it
# (set_is_temporarily_hidden_in_editor(False)) before the station ends; that
# flag is editor-transient and nothing is saved.
#
# Launch shape = the w23 art_frames RHI route (w23_run.ps1): NO -nullrhi, plus
# -ResX=1280 -ResY=720 -windowed.  -DDC=(...) is load-bearing on this host.
#
# !! DO NOT RUN THIS WHILE ANY OTHER LANE HOLDS AN EDITOR !!
# The precondition step kills EVERY UnrealEditor / UnrealEditor-Cmd process.
#
# EXIT CODES
#   0  marker `[w27] W27CAPTURE DONE ok=1`, latest JSON verdict=PASS, alive=0
#   1  the script did not finish, ok=0, JSON missing/UNVERIFIED, or an editor survived
#   2  precondition / infrastructure failure
param(
    [ValidateSet('L_ParkNight', 'L_FactoryNight', 'L_HomeDawn', 'L_TowerNight')]
    [string] $Map = 'L_ParkNight',
    [string] $ScriptFile = 'w27_capture.py',
    [string] $JsonFile = '',
    [string] $Marker = '[w27] W27CAPTURE DONE',
    [string] $Log = '',
    [int]    $TimeoutSeconds = 900
)

$ErrorActionPreference = 'Continue'
$HERE   = 'E:\GNight\_staging\roadmap\w27'
$SCRIPT = if ([System.IO.Path]::IsPathRooted($ScriptFile)) { $ScriptFile } else { Join-Path $HERE $ScriptFile }
$JSON   = if ($JsonFile -ne '') { if ([System.IO.Path]::IsPathRooted($JsonFile)) { $JsonFile } else { Join-Path $HERE $JsonFile } } else { Join-Path $HERE ("capture_{0}_latest.json" -f $Map) }
$FRAMES = Join-Path $HERE 'frames'
$EXE    = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
$UPROJ  = 'E:\GNight\NightWithGrandpa.uproject'
$MARKER = $Marker
if ($Log -eq '') { $Log = Join-Path $HERE ("capture_run_{0}.log" -f $Map) }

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

Say '=== w27 RHI capture preconditions ==='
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
Say "map    : $Map"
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
try { New-Item -ItemType Directory -Force -Path $FRAMES | Out-Null } catch { }

$pyPath = $SCRIPT -replace '\\', '/'
$ddcArg = '-DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal)'
$argList = @(
    ('"{0}"' -f $UPROJ),
    '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding', '-ForceEnablePython',
    ('-ExecutePythonScript={0}' -f $pyPath),
    $ddcArg,
    '-ResX=1280', '-ResY=720', '-windowed',
    ('-abslog={0}' -f $Log)
)
$env:W27_CAPTURE_MAP = $Map
$env:W27_ABSLOG = $Log
$env:W19_ABSLOG = $Log
$env:W10A_ABSLOG = $Log

Say ''
Say '=== launch (RHI capture run) ==='
Say ("argv : " + ($argList -join ' '))
Say "env  : W27_CAPTURE_MAP=$Map  abslog=$Log (also W27_ABSLOG/W19_ABSLOG/W10A_ABSLOG)"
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
            $last = ($tail -split "`r?`n" | Where-Object { $_.Contains('[w27] ') } | Select-Object -Last 1)
            if ($last) { $lastSeen = ($last -replace '^.*\[w27\] ', '') }
            $vm = ($tail -split "`r?`n" | Where-Object { $_.Contains('W27 CAPTURE VERDICT') } | Select-Object -Last 1)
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
$copy = Join-Path $HERE ("capture_{0}_{1}.log.copy" -f $Map, $stamp)
$copied = $false
for ($i = 0; $i -lt 20; $i++) {
    try { Copy-Item -LiteralPath $Log -Destination $copy -Force -ErrorAction Stop; $copied = $true; break }
    catch { Start-Sleep -Milliseconds 1500 }
}
Say "log copy: $copy  copied=$copied"

$lines = @()
if ($copied) { $lines = [System.IO.File]::ReadAllLines($copy) }

Say ''
Say '=== [w27] lines (from the COPY) ==='
if ($copied) {
    $sel = $lines | Where-Object { $_.Contains('[w27] ') -or $_.Contains('W27 CAPTURE ') }
    $sel | ForEach-Object { Say $_ }
    Say ("W27 lines total = " + @($sel).Count)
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
Say '=== latest JSON summary ==='
$jsonOk = $false
$jsonPass = $false
if (Test-Path -LiteralPath $JSON) {
    try {
        $J = Get-Content -LiteralPath $JSON -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
        $jsonOk = $true
        $jsonPass = ($J.verdict -eq 'PASS')
        Say ("verdict=$($J.verdict) ok=$($J.ok) map=$($J.map) pid=$($J.editor_pid) rhi_mode=$($J.rhi_mode) frames=$($J.frames_saved)/$($J.frames_total) elapsed_s=$($J.elapsed_s)")
        foreach ($st in @($J.stations)) {
            Say ("station $($st.slug): status=$($st.status) png=$($st.png) src=$($st.source_png) cam_delta=$($st.camera_delta_cm)")
            if ($st.hide)    { Say ("  hide   : " + ($st.hide | ConvertTo-Json -Compress -Depth 6)) }
            if ($st.apply)   { Say ("  apply  : " + ($st.apply | ConvertTo-Json -Compress -Depth 6)) }
            if ($st.restore) { Say ("  restore: " + ($st.restore | ConvertTo-Json -Compress -Depth 6)) }
        }
    } catch {
        Say ("json parse failed: " + $_.Exception.Message)
    }
} else {
    Say "json missing: $JSON"
}

Say ''
Say '=== frames on disk ==='
if (Test-Path -LiteralPath $FRAMES) {
    Get-ChildItem -LiteralPath $FRAMES -Filter ("w27*{0}_*.png" -f $Map) | ForEach-Object {
        Say ("{0}  len={1}  mtime={2}" -f $_.FullName, $_.Length, $_.LastWriteTimeUtc.ToString('o'))
    }
}

$doneOk = $false
if ($copied) {
    $doneLine = $lines | Where-Object { $_.Contains($MARKER) } | Select-Object -Last 1
    if ($doneLine) {
        Say ("DONE: " + $doneLine)
        $doneOk = $doneLine.Contains('ok=1')
    }
}

Say ''
Say '=== w27 capture RESULT ==='
Say "done=$done done_ok=$doneOk json_ok=$jsonOk json_pass=$jsonPass alive=$alive map=$Map"
Say "json : $JSON"
Say "log  : $copy"
if (-not $done)    { exit 1 }
if (-not $doneOk)  { exit 1 }
if (-not $jsonOk)  { exit 1 }
if (-not $jsonPass) { exit 1 }
if ($alive -gt 0)  { exit 1 }
exit 0
