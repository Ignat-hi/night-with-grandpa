# copy_reports.ps1 -- preserve the level-materials reports before ANY ingest run.
#
# WHY.  Risk R17 in _staging/roadmap/design_materials.md section 5: every run of
# ingest_level_materials.py -- including a DRY preflight -- rewrites exactly two
# files:
#     E:\GNight\_staging\build\level_materials_report.txt
#     E:\GNight\_staging\build\level_materials_report.json
# because dump_reports() is on every exit path (ingest_level_materials.py:3137-3147,
# :3316).  The last real-run receipt is therefore destroyed by the next preflight.
#
# WHAT IT DOES.  Copies both reports into this directory with a UTC timestamp,
# verifies each copy by SHA256 against its source, and REFUSES to overwrite an
# existing copy unless -Force is given (a forced overwrite is announced).
#
# OPTIONAL.  -IncludeRound4Log also preserves
# E:\GNight\_staging\build_round4_logpython.txt, the 2026-09-29 failed-run log
# cited by design_materials.md section 2.1.  It is static evidence, not one of
# the two R17 files.
#
# EXIT CODES
#   0  PASS -- every requested file copied and hash-verified
#   1  FAIL -- a source is missing, a copy failed, or a hash differs
#   2  REFUSED -- a destination already exists and -Force was not given
#
# The two machine lines are
#   COPY_REPORTS VERDICT: PASS|FAIL copied=N ...
#   COPY_REPORTS DEST <path> sha256=<...> bytes=<...>

[CmdletBinding()]
param(
    [string]$Destination = $PSScriptRoot,
    [string]$Stamp = '',
    [switch]$IncludeRound4Log,
    [switch]$Force
)

$ErrorActionPreference = 'Continue'

$buildDir = 'E:\GNight\_staging\build'
$sources = @(
    [pscustomobject]@{ Tag = 'level_materials_report'; Path = (Join-Path $buildDir 'level_materials_report.txt') },
    [pscustomobject]@{ Tag = 'level_materials_report'; Path = (Join-Path $buildDir 'level_materials_report.json') }
)
if ($IncludeRound4Log) {
    $sources += [pscustomobject]@{
        Tag  = 'build_round4_logpython'
        Path = 'E:\GNight\_staging\build_round4_logpython.txt'
    }
}

if ([string]::IsNullOrWhiteSpace($Stamp)) {
    $Stamp = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + 'Z'
}

if (-not (Test-Path -LiteralPath $Destination -PathType Container)) {
    try {
        New-Item -ItemType Directory -Force -Path $Destination -ErrorAction Stop | Out-Null
    } catch {
        Write-Output ("COPY_REPORTS VERDICT: FAIL cannot create destination {0}: {1}" -f $Destination, $_.Exception.Message)
        exit 1
    }
}

$copied = 0
$failed = @()
$refused = @()

foreach ($src in $sources) {
    if (-not (Test-Path -LiteralPath $src.Path -PathType Leaf)) {
        Write-Output ("COPY_REPORTS MISSING {0}" -f $src.Path)
        $failed += $src.Path
        continue
    }

    $extension = [System.IO.Path]::GetExtension($src.Path)
    $leaf = "{0}_{1}{2}" -f $src.Tag, $Stamp, $extension
    $dest = Join-Path $Destination $leaf

    if ((Test-Path -LiteralPath $dest -PathType Leaf) -and (-not $Force)) {
        Write-Output ("COPY_REPORTS REFUSING to overwrite {0} (use -Force, or a new -Stamp)" -f $dest)
        $refused += $dest
        continue
    }
    if (Test-Path -LiteralPath $dest -PathType Leaf) {
        Write-Output ("COPY_REPORTS WARNING -Force overwrites {0}" -f $dest)
    }

    try {
        $hashBefore = (Get-FileHash -LiteralPath $src.Path -Algorithm SHA256 -ErrorAction Stop).Hash
        Copy-Item -LiteralPath $src.Path -Destination $dest -Force:$Force -ErrorAction Stop
        $hashAfter = (Get-FileHash -LiteralPath $dest -Algorithm SHA256 -ErrorAction Stop).Hash
        $bytes = (Get-Item -LiteralPath $dest -ErrorAction Stop).Length
    } catch {
        Write-Output ("COPY_REPORTS FAIL {0}: {1}" -f $src.Path, $_.Exception.Message)
        $failed += $src.Path
        continue
    }

    if ($hashBefore -ne $hashAfter) {
        Write-Output ("COPY_REPORTS HASH MISMATCH {0} -> {1}: source={2} copy={3}" -f $src.Path, $dest, $hashBefore, $hashAfter)
        $failed += $src.Path
        continue
    }

    $copied += 1
    Write-Output ("COPY_REPORTS DEST {0} sha256={1} bytes={2}" -f $dest, $hashAfter, $bytes)
}

if ($failed.Count -gt 0) {
    Write-Output ("COPY_REPORTS VERDICT: FAIL copied={0} failed={1} refused={2}" -f $copied, $failed.Count, $refused.Count)
    exit 1
}
if ($refused.Count -gt 0) {
    Write-Output ("COPY_REPORTS VERDICT: FAIL copied={0} failed=0 refused={1} (destinations already exist)" -f $copied, $refused.Count)
    exit 2
}
Write-Output ("COPY_REPORTS VERDICT: PASS copied={0} failed=0 refused=0 stamp={1}" -f $copied, $Stamp)
exit 0
