# dry_preflight.ps1 -- run ingest_level_materials.py in DRY mode, standalone.
#
# WHY THIS EXACT COMMAND.  The invocation is the one the script documents for
# itself (ingest_level_materials.py:35-37, :3329-3334) and the one
# design_materials.md section 4.1 specifies:
#
#   E:\GNight\.tools\mp-venv\Scripts\python.exe
#       E:\GNight\_staging\build\ingest_level_materials.py --dry-run
#
# No editor, no UBT.  --dry-run is passed EXPLICITLY because MODE = "REAL"
# (ingest_level_materials.py:176): a bare invocation would run the real pass.
#
# ⛔ A DRY RUN REWRITES THE TWO REPORT FILES.  dump_reports() is on the dry path
# (ingest_level_materials.py:3137-3147, :3316), so this script copies them first
# (risk R17).  It calls copy_reports.ps1 by default; run_real.ps1 passes
# -ReportsAlreadyCopied because it copies them itself before this call.
#
# WHAT A DRY PASS PROVES: the 7 CC0 zips are intact, the texture names reconcile
# across stages, and all 47 table meshes now exist.  WHAT IT DOES NOT PROVE:
# anything about a material slot.  Never quote a DRY PASS as a slot verdict.
#
# EXIT CODES
#   0  PASS -- exit 0 plus every expected dry-run line found
#   1  FAIL -- python missing, ingest missing, non-zero exit, or a check failed
#   2  REFUSED -- the report copy refused/failed
#   3  TIMEOUT -- the dry run exceeded -TimeoutSeconds

[CmdletBinding()]
param(
    [string]$MaterialsDir = $PSScriptRoot,
    [string]$PythonExe = 'E:\GNight\.tools\mp-venv\Scripts\python.exe',
    [string]$IngestScript = 'E:\GNight\_staging\build\ingest_level_materials.py',
    [int]$TimeoutSeconds = 300,
    [switch]$ReportsAlreadyCopied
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

$logDir = Join-Path $MaterialsDir 'logs'
try {
    New-Item -ItemType Directory -Force -Path $logDir -ErrorAction Stop | Out-Null
} catch {
    Write-Output ("DRY_PREFLIGHT VERDICT: FAIL cannot create {0}: {1}" -f $logDir, $_.Exception.Message)
    exit 1
}
$stamp = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + 'Z'
$log = Join-Path $logDir ("dry_preflight_{0}.log" -f $stamp)
$errLog = $log + '.err'

if (-not $ReportsAlreadyCopied) {
    $copyScript = Join-Path $MaterialsDir 'copy_reports.ps1'
    $copyLog = Join-Path $logDir ("copy_reports_{0}.log" -f $stamp)
    $copyRc = Invoke-ChildPowerShell -ScriptPath $copyScript `
        -ScriptArgs @('-Destination', $MaterialsDir) -ChildTimeoutSeconds 120 -ChildLogPath $copyLog
    $copyText = ''
    if (Test-Path -LiteralPath $copyLog) {
        try { $copyText = [string](Get-Content -LiteralPath $copyLog -Raw -ErrorAction Stop) } catch { }
    }
    foreach ($line in ($copyText -split "`r?`n")) {
        if ($line -match '^COPY_REPORTS') { Write-Output ("  " + $line) }
    }
    Write-Output ("REPORT_COPY exit={0}" -f $copyRc)
    if ($copyRc -ne 0) {
        Write-Output 'DRY_PREFLIGHT VERDICT: FAIL the two report files were not preserved; refusing to overwrite them'
        exit 2
    }
} else {
    Write-Output 'REPORT_COPY skipped (run_real.ps1 already preserved the two reports)'
}

if (-not (Test-Path -LiteralPath $PythonExe -PathType Leaf)) {
    Write-Output ("DRY_PREFLIGHT VERDICT: FAIL no python at {0}" -f $PythonExe)
    exit 1
}
if (-not (Test-Path -LiteralPath $IngestScript -PathType Leaf)) {
    Write-Output ("DRY_PREFLIGHT VERDICT: FAIL no ingest script at {0}" -f $IngestScript)
    exit 1
}

Write-Output ("DRY_PREFLIGHT launch python={0}" -f $PythonExe)
Write-Output ("DRY_PREFLIGHT ingest={0} mode=--dry-run log={1}" -f $IngestScript, $log)
if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue }
if (Test-Path -LiteralPath $errLog) { Remove-Item -LiteralPath $errLog -Force -ErrorAction SilentlyContinue }

try {
    $proc = Start-Process -FilePath $PythonExe `
        -ArgumentList @(('"{0}"' -f $IngestScript), '--dry-run') `
        -RedirectStandardOutput $log -RedirectStandardError $errLog `
        -PassThru -WindowStyle Hidden -ErrorAction Stop
} catch {
    Write-Output ("DRY_PREFLIGHT VERDICT: FAIL launch failed: {0}" -f $_.Exception.Message)
    exit 1
}

$start = Get-Date
$deadline = $start.AddSeconds($TimeoutSeconds)
$timedOut = $false
while (-not $proc.HasExited) {
    if ((Get-Date) -gt $deadline) {
        $timedOut = $true
        try { $proc.Kill() } catch { }
        break
    }
    Write-Output ("  [dry_preflight] t={0}s running" -f [int]((Get-Date) - $start).TotalSeconds)
    Start-Sleep -Seconds 2
}
if ($timedOut) {
    Write-Output ("DRY_PREFLIGHT VERDICT: FAIL timeout after {0}s" -f $TimeoutSeconds)
    exit 3
}
$exitCode = $proc.ExitCode

$text = ''
if (Test-Path -LiteralPath $log) {
    try { $text = [string](Get-Content -LiteralPath $log -Raw -ErrorAction Stop) } catch { }
}
$errText = ''
if (Test-Path -LiteralPath $errLog) {
    try { $errText = [string](Get-Content -LiteralPath $errLog -Raw -ErrorAction Stop) } catch { }
}

$verdictMatch = [regex]::Match($text, 'INGEST_LEVEL_MATERIALS VERDICT:\s*(PASS|FAIL)[^\r\n]*')
$verdictLine = '<missing>'
if ($verdictMatch.Success) { $verdictLine = $verdictMatch.Value.Trim() }

$checks = [ordered]@{}
$checks['python_exit_zero'] = ($exitCode -eq 0)
$checks['preflight_complete'] = $text.Contains('PREFLIGHT COMPLETE')
$checks['every_row_has_mesh_asset'] = $text.Contains('every row in the tables has its mesh asset')
# The denominators are DERIVED from the ingest tables (TOTAL_ACTOR_SLOTS), so this
# check recomputes from the line the ingest printed instead of matching a literal.
# A hardcoded "42 of 42" here would report FAIL on a genuinely green run after any
# table extension (the 2026-12-08 one moved it to 69 of 69).
$slotCoveredMatch = [regex]::Match($text, 'actor-slots covered by the table:\s*(\d+) of (\d+)')
$checks['actor_slots_covered'] = ($slotCoveredMatch.Success `
    -and [int]$slotCoveredMatch.Groups[2].Value -gt 0 `
    -and [int]$slotCoveredMatch.Groups[1].Value -eq [int]$slotCoveredMatch.Groups[2].Value)
$checks['verdict_pass'] = ($verdictMatch.Success -and $verdictMatch.Groups[1].Value -eq 'PASS')
$checks['mode_dry'] = ($verdictMatch.Success -and $verdictMatch.Value -match 'mode=DRY')
$checks['failures_zero'] = ($verdictMatch.Success -and $verdictMatch.Value -match 'failures=0')

Write-Output ''
Write-Output '=== dry-preflight checks ==='
foreach ($key in $checks.Keys) {
    Write-Output ("  {0,-26} {1}" -f $key, $(if ($checks[$key]) { 'OK' } else { 'FAIL' }))
}
Write-Output ("  verdict_line              {0}" -f $verdictLine)

Write-Output ''
Write-Output '=== report files this dry run rewrote (preserved copies hold the previous receipt) ==='
foreach ($line in ($text -split "`r?`n")) {
    if ($line -match 'level_materials_report\.(txt|json)') {
        Write-Output ("  " + $line.Trim())
    }
}
if ($text -match 'wrote no \.uasset, no \.umap and no Config') {
    Write-Output '  confirmed by the script: no .uasset, no .umap, no Config'
}

$allOk = $true
foreach ($key in $checks.Keys) {
    if (-not $checks[$key]) { $allOk = $false }
}

Write-Output ''
if ($allOk) {
    Write-Output ("DRY_PREFLIGHT VERDICT: PASS exit={0} mode=DRY log={1}" -f $exitCode, $log)
    exit 0
}
if ($errText.Trim().Length -gt 0) {
    Write-Output '=== stderr (first 20 lines) ==='
    $errLines = @($errText -split "`r?`n")
    for ($i = 0; $i -lt [Math]::Min(20, $errLines.Count); $i++) {
        Write-Output ("  " + $errLines[$i])
    }
}
Write-Output ("DRY_PREFLIGHT VERDICT: FAIL exit={0} log={1}" -f $exitCode, $log)
exit 1
