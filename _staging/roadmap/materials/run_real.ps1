# run_real.ps1 -- the level-materials --real runner (design_materials.md section 4.4-4.5).
#
# ORDER IS THE CONTRACT:
#   0. REFUSE if any UnrealEditor / UnrealEditor-Cmd is alive.  Do not kill one
#      silently: a live editor may hold unsaved work and it holds the Live Coding
#      mutex (AGENTS.md section 2.3).
#   1. copy_reports.ps1 -- risk R17: every ingest run rewrites the two report
#      files (ingest_level_materials.py:3137-3147, :3316).  The previous receipt
#      is copied and hash-verified FIRST.
#   2. dry_preflight.ps1 -- must print INGEST_LEVEL_MATERIALS VERDICT: PASS
#      mode=DRY.  A FAIL stops the run.
#   3. Re-arm Saved/Autosaves/PackageRestoreData.json (the E1 runner's fix;
#      without it a target-upgrade modal can block before Python runs).
#   4. Launch the ingest inside the editor:
#        -unattended   load-bearing: the 5.9 target-upgrade modal is gated by
#                      !FApp::IsUnattended() (e1_cloth_receipt.md:54-58)
#        -nullrhi      data-side run; without it the E1 lane spent ~9 min
#                      compiling editor shaders before ExecCmds (id.:59-61).
#                      -Rhi drops the flag and, unless -IngestTimeoutSeconds was
#                      given, raises the deadline to 1800 s.
#        No --real: MODE = "REAL" (ingest_level_materials.py:176) already selects
#        the real pass.  The PASS check REQUIRES mode=REAL in the verdict line,
#        so a silently-dry run is caught.
#        GN_MATERIALS_FABRIC=1 unless -NoFabric: the env path is not gated on
#        MODE (ingest_level_materials.py:3381-3385) and flag tokens after
#        -ExecutePythonScript= have been lost before (:170-176).
#   5. Poll the -abslog with a deadline, kill the editor, copy the log with a
#      bounded retry (the engine holds -abslog open until fully dead --
#      AGENTS.md section 3 trap 5b), then read the COPY.
#   6. Launch slot_dump.py in a fresh editor and parse
#      SLOT_DUMP VERDICT + SLOT_DUMP CONFORMANCE.
#   7. Write a manifest with every log path and verdict.
#
# NEVER read the process exit code of an editor-driven run: under
# -ExecutePythonScript= the exit status is Unreal's, and a host teardown fault
# after the script returns hides it (ingest_level_materials.py:57-68,
# :3312-3315).  The verdict LINE is the receipt.
#
# EXIT CODES
#   0  PASS -- ingest PASS mode=REAL and dump PASS
#   1  FAIL -- ingest or dump missing/failed, or dry preflight failed
#   2  REFUSED -- an editor is alive, or the report copy refused
#   3  TIMEOUT -- ingest or dump exceeded its deadline
#
# No execution is performed by this file until an operator runs it.  It does not
# build, does not commit, and does not touch Config or Source.

[CmdletBinding()]
param(
    [string]$MaterialsDir = $PSScriptRoot,
    [string]$EditorExe = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe',
    [string]$Project = 'E:\GNight\NightWithGrandpa.uproject',
    [string]$IngestScript = 'E:\GNight\_staging\build\ingest_level_materials.py',
    [string]$DumpScript = (Join-Path $PSScriptRoot 'slot_dump.py'),
    [int]$PreflightTimeoutSeconds = 300,
    [int]$IngestTimeoutSeconds = 900,
    [int]$DumpTimeoutSeconds = 900,
    [switch]$NoFabric,
    [switch]$Rhi,
    [switch]$SkipDump
)

$ErrorActionPreference = 'Continue'

function Get-HostExe {
    if ($PSVersionTable.PSEdition -eq 'Core') {
        return (Join-Path $PSHOME 'pwsh.exe')
    }
    return (Join-Path $PSHOME 'powershell.exe')
}

function Invoke-ChildPowerShell {
    param(
        [string]$ScriptPath,
        [string[]]$ScriptArgs,
        [int]$ChildTimeoutSeconds,
        [string]$ChildLogPath
    )
    $hostExe = Get-HostExe
    $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ('"{0}"' -f $ScriptPath))
    foreach ($item in $ScriptArgs) {
        $argList += ('"{0}"' -f $item)
    }
    try {
        $child = Start-Process -FilePath $hostExe -ArgumentList $argList `
            -RedirectStandardOutput $ChildLogPath -RedirectStandardError ($ChildLogPath + '.err') `
            -PassThru -WindowStyle Hidden -ErrorAction Stop
    } catch {
        Write-Output ("CHILD_LAUNCH FAIL {0}: {1}" -f $ScriptPath, $_.Exception.Message)
        return 1
    }
    $deadline = (Get-Date).AddSeconds($ChildTimeoutSeconds)
    while (-not $child.HasExited) {
        if ((Get-Date) -gt $deadline) {
            try { $child.Kill() } catch { }
            Write-Output ("CHILD_TIMEOUT {0} after {1}s" -f $ScriptPath, $ChildTimeoutSeconds)
            return 124
        }
        Start-Sleep -Seconds 2
    }
    return $child.ExitCode
}

function Assert-NoEditor {
    param([string]$When)
    $procs = @(Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue)
    if ($procs.Count -gt 0) {
        $names = ($procs | ForEach-Object { "{0}#{1}" -f $_.ProcessName, $_.Id }) -join ', '
        Write-Output ("REFUSING ({0}): editor process(es) alive: {1}" -f $When, $names)
        Write-Output '  Close them yourself. This runner does not kill an editor it did not start.'
        return $false
    }
    Write-Output ("EDITOR_CHECK ({0}): none alive" -f $When)
    return $true
}

function Wait-ForMarker {
    param(
        [string]$LogPath,
        [string]$Marker,
        [int]$TimeoutSeconds,
        [System.Diagnostics.Process]$Process,
        [string]$Label
    )
    $start = Get-Date
    $deadline = $start.AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-Path -LiteralPath $LogPath) {
            $text = ''
            try { $text = [string](Get-Content -LiteralPath $LogPath -Raw -ErrorAction Stop) } catch { }
            if ($text -and ($text -match $Marker)) { return $true }
        }
        $up = $true
        try { $up = -not $Process.HasExited } catch { $up = $false }
        Write-Output ("  [{0}] t={1}s editor_up={2}" -f $Label, [int]((Get-Date) - $start).TotalSeconds, $up)
        if (-not $up -and [int]((Get-Date) - $start).TotalSeconds -gt 30) {
            Write-Output ("  [{0}] editor exited before the marker appeared" -f $Label)
            return $false
        }
        Start-Sleep -Seconds 5
    }
    return $false
}

function Copy-LogWithRetry {
    param([string]$Source, [string]$Destination)
    for ($attempt = 0; $attempt -lt 10; $attempt++) {
        try {
            Copy-Item -LiteralPath $Source -Destination $Destination -Force -ErrorAction Stop
            return $true
        } catch {
            Start-Sleep -Seconds 2
        }
    }
    return $false
}

function Read-Text {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return '' }
    try { return [string](Get-Content -LiteralPath $Path -Raw -ErrorAction Stop) } catch { return '' }
}

function Show-MatchingLines {
    param([string]$Text, [string]$Pattern, [int]$Limit = 80)
    $shown = 0
    foreach ($line in ($Text -split "`r?`n")) {
        if ($line -match $Pattern) {
            Write-Output ("  " + $line.TrimEnd())
            $shown += 1
            if ($shown -ge $Limit) { break }
        }
    }
    if ($shown -eq 0) { Write-Output '  (no matching lines)' }
}

function Stop-Editors {
    Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | ForEach-Object {
        try { Stop-Process -Id $_.Id -Force -ErrorAction Stop } catch { }
    }
}

$stamp = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + 'Z'
$logDir = Join-Path $MaterialsDir 'logs'
try {
    New-Item -ItemType Directory -Force -Path $logDir -ErrorAction Stop | Out-Null
} catch {
    Write-Output ("RUN_REAL VERDICT: FAIL cannot create {0}: {1}" -f $logDir, $_.Exception.Message)
    exit 1
}

# ---------------------------------------------------------------- step 0
if (-not (Assert-NoEditor 'precondition')) { exit 2 }

# ---------------------------------------------------------------- step 1
Write-Output ''
Write-Output '=== 1. preserve the two report files (risk R17) ==='
$copyScript = Join-Path $MaterialsDir 'copy_reports.ps1'
$copyLog = Join-Path $logDir ("copy_reports_{0}.log" -f $stamp)
$copyRc = Invoke-ChildPowerShell -ScriptPath $copyScript `
    -ScriptArgs @('-Destination', $MaterialsDir) -ChildTimeoutSeconds 120 -ChildLogPath $copyLog
$copyText = Read-Text $copyLog
Show-MatchingLines -Text $copyText -Pattern '^COPY_REPORTS' -Limit 20
if ($copyRc -ne 0) {
    Write-Output ("RUN_REAL VERDICT: FAIL report copy exit={0}" -f $copyRc)
    exit 2
}

# ---------------------------------------------------------------- step 2
Write-Output ''
Write-Output '=== 2. dry preflight (standalone, no editor) ==='
$preflightScript = Join-Path $MaterialsDir 'dry_preflight.ps1'
$preflightLog = Join-Path $logDir ("run_real_preflight_{0}.log" -f $stamp)
$preflightRc = Invoke-ChildPowerShell -ScriptPath $preflightScript `
    -ScriptArgs @('-MaterialsDir', $MaterialsDir, '-ReportsAlreadyCopied',
                  '-TimeoutSeconds', [string]$PreflightTimeoutSeconds) `
    -ChildTimeoutSeconds ($PreflightTimeoutSeconds + 60) -ChildLogPath $preflightLog
$preflightText = Read-Text $preflightLog
Show-MatchingLines -Text $preflightText -Pattern '^(DRY_PREFLIGHT|REPORT_COPY|  [a-z_]+ )' -Limit 30
if ($preflightRc -ne 0) {
    Write-Output ("RUN_REAL VERDICT: FAIL dry preflight exit={0}; no editor launched" -f $preflightRc)
    exit 1
}

# ---------------------------------------------------------------- step 3
Write-Output ''
Write-Output '=== 3. re-arm PackageRestoreData.json ==='
$restore = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path -LiteralPath $restore) {
    try {
        $restoreText = [System.Text.Encoding]::Unicode.GetString(
            [System.IO.File]::ReadAllBytes($restore)).TrimStart([char]0xFEFF)
        $restoreText = $restoreText -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
        [System.IO.File]::WriteAllBytes($restore, [System.Text.Encoding]::Unicode.GetBytes($restoreText))
        Write-Output 'PackageRestoreData: RestoreEnabled=false re-armed'
    } catch {
        Write-Output ("PackageRestoreData: re-arm failed (continuing): {0}" -f $_.Exception.Message)
    }
} else {
    Write-Output 'PackageRestoreData.json absent; nothing to re-arm'
}

# ---------------------------------------------------------------- step 4
Write-Output ''
Write-Output '=== 4. launch the real ingest ==='
if (-not (Test-Path -LiteralPath $EditorExe -PathType Leaf)) {
    Write-Output ("RUN_REAL VERDICT: FAIL no editor at {0}" -f $EditorExe)
    exit 1
}
if (-not (Test-Path -LiteralPath $IngestScript -PathType Leaf)) {
    Write-Output ("RUN_REAL VERDICT: FAIL no ingest script at {0}" -f $IngestScript)
    exit 1
}

if ($NoFabric) {
    Remove-Item Env:GN_MATERIALS_FABRIC -ErrorAction SilentlyContinue
    Write-Output 'fabric: OFF (-NoFabric) -- the curtain keeps M_Home_Curtain_PLACEHOLDER'
} else {
    $env:GN_MATERIALS_FABRIC = '1'
    Write-Output 'fabric: ON (GN_MATERIALS_FABRIC=1) -- the curtain keeps M_Home_Curtain_Fabric'
}

$effectiveIngestTimeout = $IngestTimeoutSeconds
if ($Rhi -and (-not $PSBoundParameters.ContainsKey('IngestTimeoutSeconds'))) {
    $effectiveIngestTimeout = 1800
}

$ingestLog = Join-Path $logDir ("ingest_real_{0}.log" -f $stamp)
$ingestCopy = $ingestLog + '.copy'
if (Test-Path -LiteralPath $ingestLog) { Remove-Item -LiteralPath $ingestLog -Force -ErrorAction SilentlyContinue }

$ingestArgs = @(
    ('"{0}"' -f $Project),
    '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding',
    ('-ExecutePythonScript={0}' -f ($IngestScript -replace '\\', '/')),
    ('-abslog={0}' -f $ingestLog)
)
if (-not $Rhi) { $ingestArgs += '-nullrhi' }
Write-Output ("INGEST_LAUNCH exe={0}" -f $EditorExe)
Write-Output ("INGEST_LAUNCH flags=unattended,nopause,nosplash,log,NoLiveCoding,{0}" -f $(if ($Rhi) { 'rhi' } else { 'nullrhi' }))
Write-Output ("INGEST_LAUNCH log={0} timeout={1}s" -f $ingestLog, $effectiveIngestTimeout)

try {
    $ingestProc = Start-Process -FilePath $EditorExe -ArgumentList $ingestArgs `
        -PassThru -WindowStyle Normal -ErrorAction Stop
} catch {
    Write-Output ("RUN_REAL VERDICT: FAIL editor launch failed: {0}" -f $_.Exception.Message)
    exit 1
}

$ingestFound = Wait-ForMarker -LogPath $ingestLog -Marker 'INGEST_LEVEL_MATERIALS VERDICT:' `
    -TimeoutSeconds $effectiveIngestTimeout -Process $ingestProc -Label 'ingest'
Write-Output ("INGEST_MARKER found={0}" -f $ingestFound)
Start-Sleep -Seconds 10
try { if (-not $ingestProc.HasExited) { $ingestProc.Kill() } } catch { }
Stop-Editors
Start-Sleep -Seconds 3

if (-not (Copy-LogWithRetry -Source $ingestLog -Destination $ingestCopy)) {
    Write-Output ("INGEST_LOG_COPY FAILED -> {0}" -f $ingestCopy)
} else {
    Write-Output ("INGEST_LOG_COPY OK -> {0}" -f $ingestCopy)
}
$ingestText = Read-Text $ingestCopy

$ingestMatch = [regex]::Match($ingestText, 'INGEST_LEVEL_MATERIALS VERDICT:[^\r\n]*')
$ingestLine = '<missing>'
if ($ingestMatch.Success) { $ingestLine = $ingestMatch.Value.Trim() }
$ingestPass = ($ingestMatch.Success `
    -and ($ingestMatch.Value -match 'VERDICT:\s*PASS') `
    -and ($ingestMatch.Value -match 'mode=REAL') `
    -and ($ingestMatch.Value -match 'failures=0') `
    -and ($ingestMatch.Value -match 'unfilled=0') `
    -and ($ingestMatch.Value -match 'engine_slots=0'))
$ingestDry = ($ingestMatch.Success -and ($ingestMatch.Value -match 'mode=DRY'))

Write-Output ''
Write-Output '=== ingest receipt (from the log COPY) ==='
Write-Output ("INGEST_VERDICT_LINE {0}" -f $ingestLine)
Write-Output ("INGEST_PASS {0}" -f $ingestPass)
if ($ingestDry) {
    Write-Output 'REFUSING TO CALL THIS A REAL RUN: the verdict line says mode=DRY.'
    Write-Output 'The run did nothing and the report was overwritten with a dry PASS.'
}
Show-MatchingLines -Text $ingestText -Pattern '(STAGE [1-7]|stage [1-5]|A\. stage 5|B\. /Engine/|slots on a /Engine/|slots reading None|meshes that could not be read|REAL RUN FINISHED)' -Limit 60
Write-Output ''

if (-not $ingestFound) {
    Write-Output ("RUN_REAL VERDICT: FAIL ingest marker not seen within {0}s" -f $effectiveIngestTimeout)
    exit 3
}

# ---------------------------------------------------------------- step 5
$dumpPass = $false
$conformancePass = $false
$dumpLine = '<skipped>'
$conformanceLine = '<skipped>'
$dumpLog = ''
$dumpCopy = ''
if ($SkipDump) {
    Write-Output '=== 5. slot dump SKIPPED (-SkipDump) ==='
} else {
    Write-Output '=== 5. read-only slot dump (V5.3 + V5.4) ==='
    if (-not (Test-Path -LiteralPath $DumpScript -PathType Leaf)) {
        Write-Output ("RUN_REAL VERDICT: FAIL no dump script at {0}" -f $DumpScript)
        exit 1
    }
    $dumpLog = Join-Path $logDir ("slot_dump_{0}.log" -f $stamp)
    $dumpCopy = $dumpLog + '.copy'
    if (Test-Path -LiteralPath $dumpLog) { Remove-Item -LiteralPath $dumpLog -Force -ErrorAction SilentlyContinue }
    if (-not (Assert-NoEditor 'before dump')) {
        Write-Output ("RUN_REAL VERDICT: FAIL an editor survived the ingest teardown")
        exit 2
    }

    $dumpArgs = @(
        ('"{0}"' -f $Project),
        '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding',
        ('-ExecutePythonScript={0}' -f ($DumpScript -replace '\\', '/')),
        ('-abslog={0}' -f $dumpLog)
    )
    if (-not $Rhi) { $dumpArgs += '-nullrhi' }
    Write-Output ("DUMP_LAUNCH exe={0} log={1} timeout={2}s" -f $EditorExe, $dumpLog, $DumpTimeoutSeconds)

    try {
        $dumpProc = Start-Process -FilePath $EditorExe -ArgumentList $dumpArgs `
            -PassThru -WindowStyle Normal -ErrorAction Stop
    } catch {
        Write-Output ("RUN_REAL VERDICT: FAIL dump launch failed: {0}" -f $_.Exception.Message)
        exit 1
    }
    $dumpFound = Wait-ForMarker -LogPath $dumpLog -Marker 'SLOT_DUMP VERDICT:' `
        -TimeoutSeconds $DumpTimeoutSeconds -Process $dumpProc -Label 'dump'
    Write-Output ("DUMP_MARKER found={0}" -f $dumpFound)
    Start-Sleep -Seconds 10
    try { if (-not $dumpProc.HasExited) { $dumpProc.Kill() } } catch { }
    Stop-Editors
    Start-Sleep -Seconds 3

    if (-not (Copy-LogWithRetry -Source $dumpLog -Destination $dumpCopy)) {
        Write-Output ("DUMP_LOG_COPY FAILED -> {0}" -f $dumpCopy)
    } else {
        Write-Output ("DUMP_LOG_COPY OK -> {0}" -f $dumpCopy)
    }
    $dumpText = Read-Text $dumpCopy
    $dumpMatch = [regex]::Match($dumpText, 'SLOT_DUMP VERDICT:[^\r\n]*')
    $confMatch = [regex]::Match($dumpText, 'SLOT_DUMP CONFORMANCE:[^\r\n]*')
    if ($dumpMatch.Success) { $dumpLine = $dumpMatch.Value.Trim() }
    if ($confMatch.Success) { $conformanceLine = $confMatch.Value.Trim() }
    $dumpPass = ($dumpMatch.Success -and ($dumpMatch.Value -match 'VERDICT:\s*PASS'))
    $conformancePass = ($confMatch.Success -and ($confMatch.Value -match 'CONFORMANCE:\s*PASS'))

    Write-Output ''
    Write-Output '=== dump receipt (from the log COPY) ==='
    Write-Output ("DUMP_VERDICT_LINE {0}" -f $dumpLine)
    Write-Output ("DUMP_CONFORMANCE_LINE {0}" -f $conformanceLine)
    Write-Output ("DUMP_PASS {0}" -f $dumpPass)
    Write-Output ("CONFORMANCE_PASS {0}" -f $conformancePass)
    Show-MatchingLines -Text $dumpText -Pattern '(MESH_TOTAL|LEVEL_TOTAL|MAP_ASSERT|TOTAL levels=|PROBLEM )' -Limit 60
    Write-Output ''
}

# ---------------------------------------------------------------- step 6
$manifest = Join-Path $logDir ("run_real_{0}.manifest.txt" -f $stamp)
$result = 'FAIL'
if ($ingestPass -and ($SkipDump -or ($dumpPass -and $conformancePass))) { $result = 'PASS' }
$manifestLines = @(
    ("stamp={0}" -f $stamp),
    ("result={0}" -f $result),
    ("fabric={0}" -f $(if ($NoFabric) { 'off' } else { 'on' })),
    ("nullrhi={0}" -f $(if ($Rhi) { 'false' } else { 'true' })),
    ("copy_log={0}" -f $copyLog),
    ("preflight_log={0}" -f $preflightLog),
    ("ingest_log={0}" -f $ingestLog),
    ("ingest_log_copy={0}" -f $ingestCopy),
    ("ingest_verdict={0}" -f $ingestLine),
    ("ingest_pass={0}" -f $ingestPass),
    ("dump_log={0}" -f $dumpLog),
    ("dump_log_copy={0}" -f $dumpCopy),
    ("dump_verdict={0}" -f $dumpLine),
    ("dump_conformance={0}" -f $conformanceLine),
    ("dump_pass={0}" -f $dumpPass),
    ("conformance_pass={0}" -f $conformancePass)
)
try {
    Set-Content -LiteralPath $manifest -Value $manifestLines -Encoding UTF8 -ErrorAction Stop
    Write-Output ("MANIFEST -> {0}" -f $manifest)
} catch {
    Write-Output ("MANIFEST write failed: {0}" -f $_.Exception.Message)
}

$ingestWord = 'FAIL'
if ($ingestPass) { $ingestWord = 'PASS' }
$dumpWord = 'FAIL'
if ($SkipDump) {
    $dumpWord = 'SKIPPED'
} elseif ($dumpPass) {
    $dumpWord = 'PASS'
}

$confWord = 'NOT-YET'
if ($SkipDump) { $confWord = 'SKIPPED' } elseif ($conformancePass) { $confWord = 'PASS' }

Write-Output ''
Write-Output ("RUN_REAL VERDICT: {0} ingest={1} dump={2} conformance={3} manifest={4}" -f $result, $ingestWord, $dumpWord, $confWord, $manifest)
if ($result -eq 'PASS') { exit 0 }
exit 1
