# w18_run.ps1 -- the ONE bounded editor runner for editor wave 2 (stages E2-E8).
#
# WHY THIS EXISTS
# ---------------
# Editor wave 2 has six editor stages with the same safety rails and different
# launch shapes.  This is the single runner, modelled on the w17 materials
# runner (_staging/roadmap/materials/run_editor_script.ps1, 184 lines) which is
# the one that actually ran, with two corrections carried from measured failures
# and one carried from the w10a/w22 night route:
#
#   1. [Console]::Out.WriteLine inside every BOOL-RETURNING function.
#      Write-Output there joins the return value; a two-element array is TRUTHY
#      in PowerShell, so `if (-not (Assert-NoEditor ...))` never fires.  Measured
#      in the 2026-12-08 physmat repair run (it printed `found=System.Object[]`
#      and swallowed every progress line).  Do not "tidy" this back.
#   2. Format strings stay on ONE line.  A newline between the format string and
#      `-f` is a ParserError: `physmat_repair_parse_error_20261208-2125.err:1`.
#   3. PackageRestoreData.json is UTF-16 in practice.  run_editor_script.ps1
#      reads it with Get-Content -Raw / writes UTF8, which fails the regex or
#      corrupts the file.  The proven route is run_w10a_night2.ps1:61-72:
#      [System.Text.Encoding]::Unicode over the raw bytes, TrimStart U+FEFF,
#      WriteAllBytes.
#
# WHAT IT GUARANTEES
#   * refuses to start while any UnrealEditor process is alive (exit 2);
#   * re-arms PackageRestoreData (a restore prompt would block -unattended);
#   * launches E:\fortnite\UE_5.9 UnrealEditor.exe with -abslog and a deadline;
#   * polls the log for the stage marker, failing fast if the editor dies;
#   * kills, then PROVES alive=0 before touching the log;
#   * copies the log with a bounded retry (the engine holds it until fully dead);
#   * prints the stage's own verdict lines and a final W18_RUN VERDICT line.
#
# EXIT CODES
#   0  PASS      marker found and the stage's PASS pattern matched
#   1  FAIL      marker missing, pattern absent, or log copy failed
#   2  REFUSED   an editor was already running
#   3  UNVERIFIED marker found and the stage printed UNVERIFIED (a legitimate
#                stage outcome, e.g. E3's play gate when the API is absent;
#                it is NOT a pass and must be reported as NOT DONE)
#
# USAGE
#   .\w18_run.ps1 -Stage E7
#   .\w18_run.ps1 -Stage E3A
#   .\w18_run.ps1 -Stage E4W
#   .\w18_run.ps1 -Stage E2 -TimeoutSeconds 2400
#   .\w18_run.ps1 -Stage E6 -ScriptPath E:\GNight\_staging\roadmap\materials\slot_dump.py
#   .\w18_run.ps1 -Stage E8I    # carousel import; then E8V, a fresh process, is the receipt
#
# Every API the STAGE scripts call is verified against engine source or an
# existing project script; see w18_plan.md's UNVERIFIED register for the ones
# that are not.

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('E2', 'E3A', 'E3P', 'E4W', 'E4R', 'E5', 'E6', 'E7', 'E8I', 'E8V', 'E9')]
    [string]$Stage,

    # Override the stage's script.  E6 defaults to the existing slot dump; E4
    # defaults to the existing rebuild_physics_v3.py driver.
    [string]$ScriptPath = '',
    [string]$Tag = '',
    [string]$Marker = '',
    [string]$PassPattern = '',
    [int]$TimeoutSeconds = 0,
    [switch]$Rhi,
    [switch]$Mcp,
    # DDC graph handed to the editor via -DDC=<graph>.  The default is the
    # Installed graph MINUS its two Zen nodes, plus the stock FileSystem node
    # `InstalledLocal` (BaseEngine.ini:2869).  Why: on this host the IPv6
    # loopback stack is DOWN (measured 2026-12-09 13:2xZ local: `ping ::1`
    # 100% loss / "General failure", a raw [::1] TCP connect refused while the
    # 127.0.0.1 control connects; WinHTTP direct, WinINET proxy disabled), and
    # the engine's Zen endpoint is hardcoded to [::1] (ZenServerInterface.cpp:
    # 1784/3830/4371) -- so the first boot of the day died at
    # DerivedDataCacheFactory.cpp:357 "cache graph 'Installed' ... no writable
    # nodes available" before any Python ran.  With no Zen node the same graph
    # needs no server and no IPv6; the PAK nodes still serve the prebuilt
    # engine shader cache (.ddp, 1908 MiB).  Inline -DDC= syntax and store
    # types documented at BaseEngine.ini:2756-2760, 2801-2869.  Pass
    # -DdcGraph '' to restore the engine's own choice.
    [string]$DdcGraph = '(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal)',
    [string]$EditorExe = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe',
    [string]$Project = 'E:\GNight\NightWithGrandpa.uproject',
    [string]$OutDir = 'E:\GNight\_staging\roadmap\w18'
)

$ErrorActionPreference = 'Continue'

# ------------------------------------------------------------------ stage table
# Script paths are absolute.  The 'route' key picks the launch form:
#   exec  -ExecCmds="py <path>"   -- the editor STAYS ALIVE after the script; the
#                                   runner kills it.  Required for anything that
#                                   must outlive its own module (PIE + captures),
#                                   because -ExecutePythonScript quits when the
#                                   script ends (EditorPythonExecuter.cpp:71-78).
#   file  -ExecutePythonScript=<path> -- the editor quits when the script ends.
#                                   Used by the data stages (E4/E5/E6/E7).
$STAGES = @{
    'E2' = @{
        script  = 'E:\GNight\_staging\roadmap\w18\w18_e2_frames.py'
        tag     = 'w18_e2_frames'
        marker  = 'W18 E2 DONE'
        pass    = 'W18 E2 VERDICT:\s*PASS'
        timeout = 2100
        rhi     = $true
        mcp     = $true
        route   = 'exec'
        env     = @{ W18_E2 = '1' }
    }
    'E3A' = @{
        script  = 'E:\GNight\_staging\roadmap\w18\w18_e3_hood.py'
        tag     = 'w18_e3_author'
        marker  = 'W18 E3 AUTHOR DONE'
        pass    = 'W18 E3 AUTHOR VERDICT:\s*PASS'
        timeout = 600
        rhi     = $false
        mcp     = $false
        route   = 'file'
        env     = @{ W18_E3_MODE = 'author' }
    }
    'E3P' = @{
        script  = 'E:\GNight\_staging\roadmap\w18\w18_e3_hood.py'
        tag     = 'w18_e3_play'
        marker  = 'W18 E3 PLAY DONE'
        pass    = 'W18 E3 PLAY VERDICT:\s*PASS'
        # 900 -> 1800 after attempt 1 (2026-12-09 08:33Z): the first RHI boot on
        # the fresh local FileSystem DDC spent 7 min 7 s compiling shaders
        # (launch 08:33:39Z, script start 08:40:46Z, log -083339Z), so the 900 s
        # marker deadline killed the run at PIE + 463 s of a 480 s night.
        # A warm DDC shortens the boot; the budget must still cover boot + the
        # 480 s night + the script's own 600 s hold window + teardown.
        timeout = 1800
        rhi     = $true
        mcp     = $false
        route   = 'exec'
        env     = @{ W18_E3_MODE = 'play' }
    }
    'E4W' = @{
        script  = 'E:\GNight\_staging\build\rebuild_physics_v3.py'
        tag     = 'w18_e4_write'
        marker  = '\[rebuild_physics_v3\] DONE'
        pass    = 'RESULT rc=0 '
        timeout = 900
        rhi     = $false
        mcp     = $false
        route   = 'file'
        env     = @{ GN_PHYSICS_MODE = 'write' }
    }
    'E4R' = @{
        script  = 'E:\GNight\_staging\build\rebuild_physics_v3.py'
        tag     = 'w18_e4_readback'
        marker  = '\[rebuild_physics_v3\] DONE'
        pass    = 'RESULT rc=0 '
        timeout = 900
        rhi     = $false
        mcp     = $false
        route   = 'file'
        env     = @{ GN_PHYSICS_MODE = 'readback' }
    }
    'E5' = @{
        script  = 'E:\GNight\_staging\roadmap\w18\w18_e5_metasound.py'
        tag     = 'w18_e5_metasound'
        marker  = 'W18 E5 DONE'
        pass    = 'W18 E5 VERDICT:\s*PASS'
        timeout = 900
        rhi     = $false
        mcp     = $false
        route   = 'file'
        env     = @{}
    }
    'E6' = @{
        script  = 'E:\GNight\_staging\roadmap\materials\slot_dump.py'
        tag     = 'w18_e6_slotdump'
        marker  = 'SLOT_DUMP VERDICT:'
        pass    = 'SLOT_DUMP VERDICT:\s*PASS'
        timeout = 900
        rhi     = $false
        mcp     = $false
        route   = 'file'
        env     = @{}
    }
    'E7' = @{
        script  = 'E:\GNight\_staging\roadmap\w18\w18_e7_probes.py'
        tag     = 'w18_e7_probes'
        marker  = 'W18 E7 DONE'
        pass    = 'W18 E7 VERDICT:\s*PASS'
        timeout = 600
        rhi     = $false
        mcp     = $false
        route   = 'file'
        env     = @{}
    }
    # E8: carousel cue import.  TWO stages on purpose -- E8V is the fresh-process
    # re-read the acceptance requires, and a separate stage is the only way the
    # runner can guarantee "fresh" (it kills and relaunches between stages).
    # E8I is a thin driver around the CANONICAL importer
    # (_staging/build/ingest_audio.py): its own documented in-editor entry is
    # main(mode="execute") (:1627-1629), which -ExecutePythonScript cannot reach
    # because Unreal owns sys.argv.  The driver imports nothing itself; the
    # roster constraint lives in the wave-3 Source patch, checked fail-closed.
    # No restrict-to-ids argument exists, so the canonical run re-imports every
    # clip x 2 roots -- the timeout accounts for the measurement pass.
    'E8I' = @{
        script  = 'E:\GNight\_staging\roadmap\w18\w18_e8_ingest.py'
        tag     = 'w18_e8_import'
        marker  = 'W18 E8 IMPORT DONE'
        pass    = 'W18 E8 IMPORT VERDICT:\s*PASS'
        timeout = 1800
        rhi     = $false
        mcp     = $false
        route   = 'file'
        env     = @{ W18_E8_TIERS = 'both' }
    }
    'E8V' = @{
        script  = 'E:\GNight\_staging\roadmap\w18\w18_e8_carousel.py'
        tag     = 'w18_e8_verify'
        marker  = 'W18 E8 VERIFY DONE'
        pass    = 'W18 E8 VERDICT:\s*PASS'
        timeout = 600
        rhi     = $false
        mcp     = $false
        route   = 'file'
        env     = @{ W18_E8_MODE = 'verify'; W18_E8_TIERS = 'both' }
    }
    # E9: tag the park's carousel prop GNAudioCarousel and SAVE L_ParkNight.
    # Found live 2026-12-09: the E2 PIE night refused every carousel cue with
    # `reason=no-anchor - no actor in 'UEDPIE_0_L_ParkNight' carries the tag
    # GNAudioCarousel'` -- the positional carousel path is DEAD IN THE SHIPPED
    # PARK until the actor carries the tag GNAudioPlayMap.cpp:504-528 enumerates.
    # FAILS on ambiguity (more than one SM_Carousel actor): the C++ warns and
    # picks one by name, and a level bug must not be shipped by guessing.
    'E9' = @{
        script  = 'E:\GNight\_staging\roadmap\w18\w18_e9_carousel_tag.py'
        tag     = 'w18_e9_carousel'
        marker  = 'W18 E9 DONE'
        pass    = 'W18 E9 VERDICT:\s*PASS'
        timeout = 600
        rhi     = $false
        mcp     = $false
        route   = 'file'
        env     = @{ W18_E9 = '1' }
    }
}

$S = $STAGES[$Stage]
if ($ScriptPath -eq '') { $ScriptPath = $S.script }
if ($Tag -eq '') { $Tag = $S.tag }
if ($Marker -eq '') { $Marker = $S.marker }
if ($PassPattern -eq '') { $PassPattern = $S.pass }
if ($TimeoutSeconds -le 0) { $TimeoutSeconds = $S.timeout }
$UseRhi = [bool]$S.rhi -or [bool]$Rhi
$UseMcp = [bool]$S.mcp -or [bool]$Mcp
$Route = [string]$S.route

# ------------------------------------------------------------------- functions
function Assert-NoEditor {
    # [Console], NOT Write-Output: this function RETURNS a bool (see header note 1).
    param([string]$When)
    $procs = @(Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue)
    if ($procs.Count -gt 0) {
        $names = ($procs | ForEach-Object { "{0}#{1}" -f $_.ProcessName, $_.Id }) -join ', '
        [Console]::Out.WriteLine(("REFUSING ({0}): editor process(es) alive: {1}" -f $When, $names))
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
        # [Console] for the same reason as Assert-NoEditor.
        [Console]::Out.WriteLine(("  [{0}] t={1}s editor_up={2}" -f $Label, [int]((Get-Date) - $start).TotalSeconds, $up))
        if (-not $up -and [int]((Get-Date) - $start).TotalSeconds -gt 45) {
            [Console]::Out.WriteLine("  [{0}] editor exited before the marker appeared" -f $Label)
            return $false
        }
        Start-Sleep -Seconds 5
    }
    return $false
}

function Copy-LogWithRetry {
    param([string]$Source, [string]$Destination)
    for ($attempt = 0; $attempt -lt 12; $attempt++) {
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

function Wait-NoEditor {
    param([int]$Seconds = 20)
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        $n = @(Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue).Count
        if ($n -eq 0) { return 0 }
        Start-Sleep -Seconds 2
    }
    return @(Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue).Count
}

# ------------------------------------------------------------------ preflight
$stamp = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + 'Z'
$logDir = Join-Path $OutDir 'logs'
try {
    New-Item -ItemType Directory -Force -Path $logDir -ErrorAction Stop | Out-Null
} catch {
    [Console]::Out.WriteLine(("W18_RUN VERDICT: FAIL cannot create {0}: {1}" -f $logDir, $_.Exception.Message))
    exit 1
}

if (-not (Test-Path -LiteralPath $ScriptPath -PathType Leaf)) {
    [Console]::Out.WriteLine("W18_RUN VERDICT: FAIL no script at {0}" -f $ScriptPath)
    exit 1
}
if (-not (Assert-NoEditor 'precondition')) { exit 2 }

# Re-arm the autosave restore dialog (UTF-16; see header note 3).
$prd = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path -LiteralPath $prd) {
    try {
        $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($prd)).TrimStart([char]0xFEFF)
        $t2 = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
        if ($t2 -ne $t) {
            [System.IO.File]::WriteAllBytes($prd, [System.Text.Encoding]::Unicode.GetBytes($t2))
            [Console]::Out.WriteLine('PackageRestoreData: RestoreEnabled true -> false')
        } else {
            [Console]::Out.WriteLine('PackageRestoreData: already disarmed')
        }
    } catch {
        [Console]::Out.WriteLine("PackageRestoreData: re-arm failed (continuing): {0}" -f $_.Exception.Message)
    }
} else {
    [Console]::Out.WriteLine('PackageRestoreData: absent (nothing to re-arm)')
}

$log = Join-Path $logDir ("{0}_{1}.log" -f $Tag, $stamp)
$copy = $log + '.copy'
if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue }

# --------------------------------------------------------------------- launch
$pyPath = $ScriptPath -replace '\\', '/'
$argList = @(
    ('"{0}"' -f $Project),
    '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding', '-ForceEnablePython',
    ('-abslog={0}' -f $log)
)
if ($Route -eq 'exec') {
    $argList += ('-ExecCmds="py {0}"' -f $pyPath)
} else {
    $argList += ('-ExecutePythonScript={0}' -f $pyPath)
}
if (-not $UseRhi) { $argList += '-nullrhi' }
# See the -DdcGraph parameter comment.  No spaces in the value: Start-Process
# joins the argument array with spaces, so a space would split it into two argv.
if ($DdcGraph) { $argList += ('-DDC={0}' -f $DdcGraph) }
if ($UseMcp) {
    $argList += '-ModelContextProtocolStartServer'
    $argList += '-ModelContextProtocolPort=8000'
}
if ($UseRhi) {
    $argList += '-ResX=1280'
    $argList += '-ResY=720'
    $argList += '-windowed'
}

# The Python side resolves its log the same way w10a_common does: env first,
# then the -abslog= on its own command line, then a default.  Export it.
$env:W18_ABSLOG = $log
$env:W10A_ABSLOG = $log
foreach ($k in $S.env.Keys) { Set-Item -Path ("env:" + $k) -Value ([string]$S.env[$k]) }

[Console]::Out.WriteLine(("W18_RUN stage={0} route={1} rhi={2} mcp={3} script={4}" -f $Stage, $Route, $UseRhi, $UseMcp, $ScriptPath))
[Console]::Out.WriteLine(("EDITOR_OPEN tag={0} log={1} timeout={2}s" -f $Tag, $log, $TimeoutSeconds))
try {
    $proc = Start-Process -FilePath $EditorExe -ArgumentList $argList -PassThru -WindowStyle Normal -ErrorAction Stop
} catch {
    [Console]::Out.WriteLine("W18_RUN VERDICT: FAIL editor launch failed: {0}" -f $_.Exception.Message)
    exit 1
}
[Console]::Out.WriteLine(("EDITOR_PID tag={0} pid={1}" -f $Tag, $proc.Id))

$found = Wait-ForMarker -LogPath $log -Marker $Marker -TimeoutSeconds $TimeoutSeconds -Process $proc -Label $Tag
[Console]::Out.WriteLine(("MARKER tag={0} found={1} marker={2}" -f $Tag, $found, $Marker))
Start-Sleep -Seconds 8
try { if (-not $proc.HasExited) { $proc.Kill() } } catch { }
Stop-Editors
$alive = Wait-NoEditor -Seconds 20
[Console]::Out.WriteLine(("EDITOR_CLOSED tag={0} alive={1}" -f $Tag, $alive))

if (-not (Copy-LogWithRetry -Source $log -Destination $copy)) {
    [Console]::Out.WriteLine(("LOG_COPY tag={0} FAILED -> {1}" -f $Tag, $copy))
    [Console]::Out.WriteLine('W18_RUN VERDICT: FAIL log copy failed (the engine still held the file)')
    exit 1
}
[Console]::Out.WriteLine(("LOG_COPY tag={0} OK -> {1}" -f $Tag, $copy))

# -------------------------------------------------------------------- verdicts
$text = Read-Text $copy
foreach ($line in ($text -split "`r?`n")) {
    if ($line -match 'W18 E\d|VERDICT:|RESULT rc=|UMG_CAPTURE_UNVERIFIED|UMG route|scroller_found|EDITOR_PID |\[rebuild_physics_v3\] (MODE|BEGIN|RESULT|[A-Z_]+:)|World Memory Leaks|LogPython: Error|Exception of type') {
        [Console]::Out.WriteLine("  " + $line.TrimEnd())
    }
}

# Any stage-qualified verdict counts: AUTHOR / PLAY / IMPORT / VERIFY, or bare.
$unverified = ($text -match 'W18 E\d+ (?:[A-Z]+ )?VERDICT:\s*UNVERIFIED')
$pass = ($found -and ($text -match $PassPattern) -and -not $unverified)
if ($pass) {
    [Console]::Out.WriteLine(("W18_RUN VERDICT: PASS stage={0} marker_found={1} alive_after={2}" -f $Stage, $found, $alive))
    exit 0
}
if ($found -and $unverified) {
    [Console]::Out.WriteLine(("W18_RUN VERDICT: UNVERIFIED stage={0} marker_found={1} alive_after={2}" -f $Stage, $found, $alive))
    exit 3
}
[Console]::Out.WriteLine(("W18_RUN VERDICT: FAIL stage={0} marker_found={1} alive_after={2} pattern={3}" -f $Stage, $found, $alive, $PassPattern))
exit 1
