# run_editor_script.ps1 -- bounded one-shot Unreal Python runner for the materials pack.
#
# WHY THIS EXISTS
# ---------------
# run_real.ps1 owns the ingest (dry preflight -> ingest -> slot dump).  A repair or a single
# read-only dump needs the same safety rails without the ingest: refuse a live editor, re-arm
# PackageRestoreData, launch with -abslog, poll a marker with a deadline, kill, prove zero
# editors remain, copy the log with a retry, and print the verdict line.  It never builds.
#
# The open/close events are printed as EDITOR_OPEN / EDITOR_CLOSED so a receipt can name the
# exact window during which this lane held the editor (AGENTS.md 2.1.5).

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$ScriptPath,
    [Parameter(Mandatory = $true)][string]$Tag,
    [string]$Marker = 'DONE',
    [string]$PassPattern = 'VERDICT:\s*PASS',
    [int]$TimeoutSeconds = 900,
    [switch]$Rhi,
    [string]$MaterialsDir = $PSScriptRoot,
    [string]$EditorExe = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe',
    [string]$Project = 'E:\GNight\NightWithGrandpa.uproject'
)

$ErrorActionPreference = 'Continue'

function Assert-NoEditor {
    # ⛔ [Console], NOT Write-Output: this function RETURNS a bool, and Write-Output inside it
    # would put the message into the return value.  A two-element array is TRUTHY in PowerShell,
    # so `if (-not (Assert-NoEditor ...))` would never fire and the launcher would happily start a
    # second editor.  Found in the 2026-12-08 repair run's wrapper log (it printed
    # `found=System.Object[]` and swallowed every progress line).  Do not "tidy" this back.
    param([string]$When)
    $procs = @(Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue)
    if ($procs.Count -gt 0) {
        $names = ($procs | ForEach-Object { "{0}#{1}" -f $_.ProcessName, $_.Id }) -join ', '
        [Console]::Out.WriteLine("REFUSING ({0}): editor process(es) alive: {1}" -f $When, $names)
        return $false
    }
    [Console]::Out.WriteLine("EDITOR_CHECK ({0}): none alive" -f $When)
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
        # [Console] for the same reason as Assert-NoEditor: a Write-Output here lands in the
        # function's return value, which is why the first run printed `found=System.Object[]`.
        [Console]::Out.WriteLine("  [{0}] t={1}s editor_up={2}" -f $Label, [int]((Get-Date) - $start).TotalSeconds, $up)
        if (-not $up -and [int]((Get-Date) - $start).TotalSeconds -gt 30) {
            [Console]::Out.WriteLine("  [{0}] editor exited before the marker appeared" -f $Label)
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
    Write-Output ("EDITOR_RUN VERDICT: FAIL cannot create {0}: {1}" -f $logDir, $_.Exception.Message)
    exit 1
}

if (-not (Test-Path -LiteralPath $ScriptPath -PathType Leaf)) {
    Write-Output ("EDITOR_RUN VERDICT: FAIL no script at {0}" -f $ScriptPath)
    exit 1
}
if (-not (Assert-NoEditor 'precondition')) { exit 2 }

# Re-arm the autosave restore dialog off (the E1 runner's fix; a restore prompt would block
# -unattended before the script runs).
$restore = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path -LiteralPath $restore) {
    try {
        $text = [string](Get-Content -LiteralPath $restore -Raw -ErrorAction Stop)
        $new = $text -replace '"RestoreEnabled"\s*:\s*true', '"RestoreEnabled": false'
        if ($new -ne $text) {
            Set-Content -LiteralPath $restore -Value $new -Encoding UTF8 -ErrorAction Stop
            Write-Output 'PackageRestoreData: RestoreEnabled=false re-armed'
        } else {
            Write-Output 'PackageRestoreData: already false'
        }
    } catch {
        Write-Output ("PackageRestoreData: re-arm failed (continuing): {0}" -f $_.Exception.Message)
    }
} else {
    Write-Output 'PackageRestoreData.json absent; nothing to re-arm'
}

$log = Join-Path $logDir ("{0}_{1}.log" -f $Tag, $stamp)
$copy = $log + '.copy'
if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue }

$argList = @(
    ('"{0}"' -f $Project),
    '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding',
    ('-ExecutePythonScript={0}' -f ($ScriptPath -replace '\\', '/')),
    ('-abslog={0}' -f $log)
)
if (-not $Rhi) { $argList += '-nullrhi' }

Write-Output ("EDITOR_OPEN tag={0} script={1} log={2} timeout={3}s rhi={4}" -f $Tag, $ScriptPath, $log, $TimeoutSeconds, [bool]$Rhi)
try {
    $proc = Start-Process -FilePath $EditorExe -ArgumentList $argList `
        -PassThru -WindowStyle Normal -ErrorAction Stop
} catch {
    Write-Output ("EDITOR_RUN VERDICT: FAIL editor launch failed: {0}" -f $_.Exception.Message)
    exit 1
}
Write-Output ("EDITOR_PID tag={0} pid={1}" -f $Tag, $proc.Id)

$found = Wait-ForMarker -LogPath $log -Marker $Marker -TimeoutSeconds $TimeoutSeconds `
    -Process $proc -Label $Tag
Write-Output ("MARKER tag={0} found={1} marker={2}" -f $Tag, $found, $Marker)
Start-Sleep -Seconds 10
try { if (-not $proc.HasExited) { $proc.Kill() } } catch { }
Stop-Editors
Start-Sleep -Seconds 3
$alive = @(Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue).Count
Write-Output ("EDITOR_CLOSED tag={0} alive={1}" -f $Tag, $alive)

if (-not (Copy-LogWithRetry -Source $log -Destination $copy)) {
    Write-Output ("LOG_COPY tag={0} FAILED -> {1}" -f $Tag, $copy)
    Write-Output ("EDITOR_RUN VERDICT: FAIL log copy failed (the engine still held the file)")
    exit 1
}
Write-Output ("LOG_COPY tag={0} OK -> {1}" -f $Tag, $copy)
$text = Read-Text $copy
foreach ($line in ($text -split "`r?`n")) {
    if ($line -match 'PHYSMAT_FIX VERDICT:|SLOT_DUMP VERDICT:|PHYSMAT_FAIL |PHYSMAT_TOTAL |PHYSMAT_ROSTER |SLOT_DUMP CONFORMANCE:|EDITOR_OPEN |wrote .*physmat_fix') {
        Write-Output ("  " + $line.TrimEnd())
    }
}

$pass = ($found -and ($text -match $PassPattern))
Write-Output ("EDITOR_RUN VERDICT: {0} tag={1} marker_found={2} alive_after={3}" -f $(if ($pass) { 'PASS' } else { 'FAIL' }), $Tag, $found, $alive)
if ($pass) { exit 0 }
exit 1
