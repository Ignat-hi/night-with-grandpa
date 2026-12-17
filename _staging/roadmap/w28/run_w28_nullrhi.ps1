# run_w28_nullrhi.ps1 -- bounded nullrhi runner for a w28 probe script (pwsh 7).
#
# Same rails as w27's run_w27_nullrhi.ps1: kill -> re-arm PackageRestoreData ->
# launch UnrealEditor.exe -unattended -nullrhi -ForceEnablePython
# -ExecutePythonScript=<py> -DDC=(ProjectPak,InstalledProjectPak,...) (the
# ZenLocal/Installed graph fails with "no writable nodes" on this host, the
# failing attempt is preserved at w28/factory_rotator_probe_run.log) -> poll the
# -abslog tail for the caller's marker with a deadline -> copy the log with a
# bounded retry -> kill -> prove alive=0 -> print the marker-prefixed lines and
# error-ish lines from the COPY -> print the JSON verdict.
#
# !! DO NOT RUN THIS WHILE ANY OTHER LANE HOLDS AN EDITOR !!
# The precondition step kills EVERY UnrealEditor / UnrealEditor-Cmd process.
#
# EXIT CODES
#   0  marker found, a PASS verdict line in the copy, JSON exists, alive=0
#   1  the script did not finish, verdict not PASS, JSON missing, or an editor survived
#   2  precondition / infrastructure failure
param(
    [Parameter(Mandatory = $true)][string] $Script,
    [Parameter(Mandatory = $true)][string] $Marker,
    [Parameter(Mandatory = $true)][string] $Json,
    [Parameter(Mandatory = $true)][string] $Log,
    [string] $LinePrefix = '[FROTP] ',
    [int] $TimeoutSeconds = 900
)

$ErrorActionPreference = 'Continue'
$EXE   = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
$UPROJ = 'E:\GNight\NightWithGrandpa.uproject'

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

Say '=== w28 nullrhi probe preconditions ==='
if (-not (Test-Path -LiteralPath $EXE))    { Say "FATAL: no editor at $EXE"; exit 2 }
if (-not (Test-Path -LiteralPath $Script)) { Say "FATAL: no script at $Script"; exit 2 }
if (-not (Test-Path -LiteralPath $UPROJ))  { Say "FATAL: no project at $UPROJ"; exit 2 }
$src = ''
try { $src = [string](Get-Content -LiteralPath $Script -Raw -Encoding UTF8 -ErrorAction Stop) } catch { $src = '' }
if (-not $src.Contains($Marker)) {
    Say "FATAL: marker '$Marker' not present in $Script -- refusing to launch"
    exit 2
}
Say "marker check: OK ('$Marker' present in $Script)"
Say "script : $Script"
Say "log    : $Log"
Say "json   : $Json"

Say ''
Say '=== kill any zombie editor (WARNING: this kills ANY live editor, incl. another lane''s) ==='
$z = Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue
if ($z) {
    Say ("killing: " + (($z | ForEach-Object { "$($_.ProcessName):$($_.Id)" }) -join ', '))
    $z | Stop-Process -Force
}
Start-Sleep -Seconds 6
$still = Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue
if ($still) { Say 'FATAL: an editor survived Stop-Process'; exit 2 }
Say 'no editor process is running'

$prd = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path -LiteralPath $prd) {
    try {
        $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($prd)).TrimStart([char]0xFEFF)
        $t2 = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
        if ($t2 -ne $t) {
            [System.IO.File]::WriteAllBytes($prd, [System.Text.Encoding]::Unicode.GetBytes($t2))
            Say 'PackageRestoreData: RestoreEnabled true -> false'
        } else { Say 'PackageRestoreData: already disarmed' }
    } catch { Say ("PackageRestoreData: re-arm failed (continuing): " + $_.Exception.Message) }
} else { Say 'PackageRestoreData: absent (nothing to re-arm)' }

if (Test-Path -LiteralPath $Log)  { Remove-Item -LiteralPath $Log  -Force -ErrorAction SilentlyContinue }
if (Test-Path -LiteralPath $Json) { Remove-Item -LiteralPath $Json -Force -ErrorAction SilentlyContinue }

$pyPath = $Script -replace '\\', '/'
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
$env:W28_ABSLOG = $Log

Say ''
Say '=== launch (-nullrhi probe run) ==='
Say ("argv : " + ($argList -join ' '))
try {
    $proc = Start-Process -FilePath $EXE -ArgumentList $argList -PassThru -WindowStyle Normal -ErrorAction Stop
} catch { Say ("FATAL: editor launch failed: " + $_.Exception.Message); exit 2 }
Say ("editor pid = " + $proc.Id)

$start = Get-Date
$deadline = $start.AddSeconds($TimeoutSeconds)
$done = $false
$exited = $false
while ((Get-Date) -lt $deadline) {
    $up = [bool](Get-Process UnrealEditor -ErrorAction SilentlyContinue)
    $kb = if (Test-Path -LiteralPath $Log) { [int]((Get-Item -LiteralPath $Log).Length / 1024) } else { 0 }
    $lastSeen = ''
    if (Test-Path -LiteralPath $Log) {
        $tail = Read-Tail $Log
        if ($tail -eq '') { $lastSeen = 'log tail unreadable (bounded retry next tick)' }
        else {
            if ($tail.Contains($Marker)) { $done = $true }
            $last = ($tail -split "`r?`n" | Where-Object { $_.Contains($LinePrefix) } | Select-Object -Last 1)
            if ($last) { $lastSeen = ($last -replace ('^.*' + [regex]::Escape($LinePrefix.Trim()) + '\s*'), '') }
        }
    }
    Say ("t=$([int]((Get-Date) - $start).TotalSeconds)s up=$up log_kb=$kb last=[$lastSeen]")
    if ($done) { break }
    if (-not $up -and [int]((Get-Date) - $start).TotalSeconds -gt 60) { $exited = $true; break }
    Start-Sleep -Seconds 5
}
Say "=== poll finished done=$done editor_exited=$exited ==="
Start-Sleep -Seconds 6
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$copy = "{0}.{1}.copy" -f $Log, $stamp
$copied = $false
for ($i = 0; $i -lt 20; $i++) {
    try { Copy-Item -LiteralPath $Log -Destination $copy -Force -ErrorAction Stop; $copied = $true; break }
    catch { Start-Sleep -Milliseconds 1500 }
}
Say "log copy: $copy  copied=$copied"
$lines = @()
if ($copied) { $lines = [System.IO.File]::ReadAllLines($copy) }

Say ''
Say '=== probe lines (from the COPY) ==='
$verdictOk = $false
if ($copied) {
    $sel = $lines | Where-Object { $_.Contains($LinePrefix) }
    $sel | ForEach-Object { Say ($_ -replace ('^.*' + [regex]::Escape($LinePrefix.Trim()) + '\s*'), '') }
    Say ("lines total = " + @($sel).Count)
    $vline = $sel | Where-Object { $_ -match 'VERDICT (PASS|FAIL)' } | Select-Object -Last 1
    if ($vline) { $verdictOk = [bool]($vline -match 'VERDICT PASS') }
    Say ("verdict line: " + $vline)
} else { Say 'NO COPY -- claims below are UNVERIFIED' }

Say ''
Say '=== python / engine errors in the same log ==='
if ($copied) {
    $errs = $lines | Where-Object {
        $_.Contains('LogPython: Error') -or $_.Contains('Traceback (most recent call last)') -or
        $_.Contains('Fatal error')
    }
    $errs | Select-Object -First 60 | ForEach-Object { Say $_ }
    Say ("error-ish lines total = " + @($errs).Count)
}

Say ''
Say '=== kill editor and prove alive=0 ==='
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 5
$alive = @(Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue).Count
if ($alive -gt 0) { Say "WARN: $alive editor process(es) survived the post-run kill" } else { Say 'editor alive=0' }

Say ''
Say '=== JSON summary ==='
$jsonOk = $false
if (Test-Path -LiteralPath $Json) {
    try {
        $J = Get-Content -LiteralPath $Json -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
        $jsonOk = $true
        Say ("verdict=$($J.verdict) errors=$(@($J.errors).Count) keys=" + (($J.PSObject.Properties.Name | Select-Object -First 30) -join ','))
    } catch { Say ("json parse failed: " + $_.Exception.Message) }
} else { Say "json missing: $Json" }

$doneLine = $null
if ($copied) { $doneLine = $lines | Where-Object { $_.Contains($Marker) } | Select-Object -Last 1 }
Say ''
Say '=== w28 probe RESULT ==='
Say "done=$done verdict_ok=$verdictOk json_ok=$jsonOk alive=$alive"
Say "json : $Json"
Say "log  : $copy"
if (-not $done) { exit 1 }
if (-not $verdictOk) { exit 1 }
if (-not $jsonOk) { exit 1 }
if ($alive -gt 0) { exit 1 }
exit 0
