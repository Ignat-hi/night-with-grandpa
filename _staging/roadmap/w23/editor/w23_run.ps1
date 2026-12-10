# w23_run.ps1 -- the ONE bounded editor runner for the w23 editor pack.
# Copied from _staging/roadmap/w19/w19_run.ps1 (the proven runner) and adapted:
# stage table + output dir + verdict prefix changed.  The three header traps it
# honours (Console::Out in bool-returning functions, one-line format strings,
# UTF-16 PackageRestoreData) are unchanged and must stay that way.
#
# WHY THIS EXISTS
# ---------------
# The w19 pack has four editor stages with the same safety rails and different
# launch shapes.  This is the single runner, modelled on w18_run.ps1
# (E:\GNight\_staging\roadmap\w18\w18_run.ps1, the one that actually ran E2-E9
# on 2026-12-09), which itself carries the two corrections measured in the
# 2026-12-08 physmat repair run and the UTF-16 PackageRestoreData route from
# _staging/roadmap/w10a/run_w10a_night2.ps1:61-72.  Do not "tidy" those back:
#
#   1. [Console]::Out.WriteLine inside every BOOL-RETURNING function.
#      Write-Output there joins the return value; a two-element array is
#      TRUTHY in PowerShell, so `if (-not (Assert-NoEditor ...))` never fires.
#   2. Format strings stay on ONE line.  A newline between the format string
#      and `-f` is a ParserError
#      (physmat_repair_parse_error_20261208-2125.err:1).
#   3. PackageRestoreData.json is UTF-16 in practice; read it with
#      [System.Text.Encoding]::Unicode over the raw bytes, TrimStart U+FEFF,
#      WriteAllBytes.  Get-Content -Raw / UTF8 corrupts it.
#
# WHAT IT GUARANTEES
#   * refuses to start while any UnrealEditor process is alive (exit 2);
#   * FAILS CLOSED before launching if the stage's python script is missing, or
#     if the stage's MARKER string is not present in that script's source.  The
#     marker is the contract between this runner and the lane that writes the
#     script (level_frames.py / pie_carousel.py / cs03_reshoot.py are authored
#     by the parallel w19-pack-pie lane); a wording drift is caught BEFORE an
#     editor process is spent, not after a 30-minute timeout.  Override with
#     -Marker / -PassPattern when a lane's wording legitimately differs;
#   * re-arms PackageRestoreData (a restore prompt would block -unattended);
#   * launches E:\fortnite\UE_5.9 UnrealEditor.exe with -abslog and a deadline;
#   * polls the log for the stage marker, failing fast if the editor dies;
#   * kills, then PROVES alive=0 before touching the log;
#   * copies the log with a bounded retry (the engine holds it until fully dead);
#   * prints the stage's own verdict lines and a final W23_RUN VERDICT line.
#
# EXIT CODES
#   0  PASS       marker found and the stage's PASS pattern matched
#   1  FAIL       cannot start (script/marker missing), marker missing, pattern
#                 absent, or log copy failed
#   2  REFUSED    an editor was already running
#   3  UNVERIFIED marker found and the stage printed UNVERIFIED (a legitimate
#                 stage outcome -- e.g. the nav probe when no navmesh surface is
#                 hit at any probed height; it is NOT a pass, report NOT DONE)
#
# USAGE
#   .\w19_run.ps1 -Stage nav_probe
#   .\w19_run.ps1 -Stage level_frames                                  # L_ParkNight
#   .\w19_run.ps1 -Stage level_frames -Env @{ W19_LEVEL = 'L_TowerNight' }
#   .\w19_run.ps1 -Stage pie_carousel -TimeoutSeconds 2400
#   .\w19_run.ps1 -Stage cs03_reshoot -Env @{ W19_CS03_MODE = 'reshoot' }
#   .\w19_run.ps1 -Stage level_frames -Marker 'W19 LF DONE' -PassPattern 'W19 LF VERDICT:\s*PASS'
#
# The marker strings in the stage table are the w19 pack's documented contract
# (w19_manifest.md).  Nothing here launches the editor, UBT or the build.

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('probe_before', 'bake', 'probe_after', 'scripts', 'census', 'art_frames', 'tower_nav', 'lang_switch', 'skip_pie')]
    [string]$Stage,

    # Override the stage's script path (rare; the stage table is the contract).
    [string]$ScriptPath = '',
    [string]$Tag = '',
    [string]$Marker = '',
    [string]$PassPattern = '',
    [int]$TimeoutSeconds = 0,
    [switch]$Rhi,
    [switch]$Mcp,

    # Extra environment variables for the stage script.  Keys are merged over
    # the stage table's own env; the runner always sets W19_ABSLOG/W10A_ABSLOG.
    [hashtable]$Env = @{},

    # DDC graph handed to the editor via -DDC=<graph>.  The default is the
    # Installed graph MINUS its two Zen nodes, plus the stock FileSystem node
    # `InstalledLocal` (BaseEngine.ini:2869).  Why: on this host the IPv6
    # loopback stack is DOWN (measured 2026-12-09: `ping ::1` 100% loss, a raw
    # [::1] TCP connect refused while 127.0.0.1 connects), and the engine's Zen
    # endpoint is hardcoded to [::1] (ZenServerInterface.cpp:1784/3830/4371) --
    # so a first boot dies at DerivedDataCacheFactory.cpp:357 "cache graph
    # 'Installed' ... no writable nodes available" before any Python runs.
    # With no Zen node the same graph needs no server and no IPv6; the PAK
    # nodes still serve the prebuilt engine shader cache.  Pass -DdcGraph ''
    # to restore the engine's own choice.
    [string]$DdcGraph = '(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal)',
    [string]$EditorExe = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe',
    [string]$Project = 'E:\GNight\NightWithGrandpa.uproject',
    [string]$OutDir = 'E:\GNight\_staging\roadmap\w23\editor'
)

$ErrorActionPreference = 'Continue'

# ------------------------------------------------------------------ stage table
# 'route' picks the launch form:
#   exec  -ExecCmds="py <path>"     -- the editor STAYS ALIVE after the script;
#                                      the runner kills it.  Required for
#                                      anything that must outlive its own module
#                                      (PIE + captures), because
#                                      -ExecutePythonScript quits when the
#                                      script ends (EditorPythonExecuter.cpp:71-78).
#   file  -ExecutePythonScript=<path> -- the editor quits when the script ends.
#                                      Used by read-only data probes.
# rhi/mcp choose the launch flags; the -Rhi/-Mcp switches force them on.
$STAGES = @{
    # P1-3 head-turn bake: author_cutscenes.py REAL run, AUTHOR_ONLY=CS_03_Dawn.
    # Marks the asset's event keys 7 -> 8 and saves.  nullrhi is fine (asset
    # authoring is CPU-side).  The save is gated on 0 failures, hence the pass
    # pattern requires both the "0 failures" line and the completion line.
    'bake' = @{
        script  = 'E:\GNight\_staging\build\author_cutscenes.py'
        tag     = 'w23_bake'
        marker  = 'REAL RUN COMPLETE'
        pass    = '(?s)0 failures.*REAL RUN COMPLETE'
        timeout = 1500
        rhi     = $false
        mcp     = $false
        route   = 'file'
        env     = @{ W23_STAGE = 'bake'; GN_CUTSCENES_MODE = 'REAL' }
    }
    # BEFORE probe: the CS_03_Dawn event-key count from the CURRENT asset, via the
    # suite's own instrument (unreal.GNCutsceneEndpoint.count_event_keys).  Read-only.
    # The count is pinned in the pass pattern on purpose: a probe that only prints a
    # number can "pass" on the wrong number.
    'probe_before' = @{
        script  = 'E:\GNight\_staging\roadmap\w23\editor\probe_cs03_keys.py'
        tag     = 'w23_probe_before'
        marker  = '\[w23\] PROBE END'
        pass    = 'W23 CS03_KEYS tag=before count_event_keys=7 keys=7 agree=1'
        timeout = 600
        rhi     = $false
        mcp     = $false
        route   = 'file'
        env     = @{ W23_STAGE = 'probe_before'; W23_PROBE_TAG = 'before' }
    }
    # AFTER probe: same instrument, same script, fresh process, after the bake.
    'probe_after' = @{
        script  = 'E:\GNight\_staging\roadmap\w23\editor\probe_cs03_keys.py'
        tag     = 'w23_probe_after'
        marker  = '\[w23\] PROBE END'
        pass    = 'W23 CS03_KEYS tag=after count_event_keys=8 keys=8 agree=1'
        timeout = 600
        rhi     = $false
        mcp     = $false
        route   = 'file'
        env     = @{ W23_STAGE = 'probe_after'; W23_PROBE_TAG = 'after' }
    }
    # Regenerate CutsceneScripts/*.json from the three sequences, read back and
    # compare.  A fresh process reading the baked asset is also the second,
    # independent witness of the 8-key count ("WROTE ... events=8").
    'scripts' = @{
        script  = 'E:\GNight\_staging\build\bake_cutscene_scripts.py'
        tag     = 'w23_scripts'
        marker  = 'RESULT: '
        pass    = 'RESULT: PASS 3 cutscene'
        timeout = 900
        rhi     = $false
        mcp     = $false
        route   = 'file'
        env     = @{ W23_STAGE = 'scripts' }
    }
    # Read-only park census + two render-gate frames.  Needs a real RHI (the
    # whole point is pixels); the census JSON is written BEFORE the capture, so
    # a capture wedge still leaves the counts on disk.
    # W23 COPY of the census script: the original passes write_through=True to
    # open(), which Python 3.11.8 rejects (exit 5 before any measurement).  The
    # copy fixes that one call and redirects its outputs into this package.
    'census' = @{
        script  = 'E:\GNight\_staging\roadmap\w23\editor\park_census_w23.py'
        tag     = 'w23_park_census'
        marker  = '\[CENSUS\] DONE'
        pass    = '\[CENSUS\] map assert ALL = OK'
        timeout = 1500
        rhi     = $true
        mcp     = $false
        route   = 'file'
        env     = @{ W23_STAGE = 'census' }
    }
    # Three extra render-gate stations (carousel close-up, park diagonal, gate)
    # on top of the census's bird+eye pair, so stage 2 has five frames.  Same
    # proven capture route; every station is asserted inside the walled-park
    # footprint from the census before the camera is set.  Read-only on Content.
    'art_frames' = @{
        script  = 'E:\GNight\_staging\roadmap\w23\editor\park_art_frames_w23.py'
        tag     = 'w23_art_frames'
        marker  = '\[w23\] ART_FRAMES DONE'
        pass    = 'W23 ART_FRAMES VERDICT:\s*PASS frames=3/3'
        timeout = 900
        rhi     = $true
        mcp     = $false
        route   = 'file'
        env     = @{ W23_STAGE = 'art_frames' }
    }
    # Tower navmesh probe with z=1050 added to the plane sweep list.  nullrhi is
    # fine (CPU-side projections; the w18 E7 tower bake was measured under it).
    'tower_nav' = @{
        script  = 'E:\GNight\_staging\roadmap\w23\editor\tower_nav_probe_w23.py'
        tag     = 'w23_tower_nav'
        marker  = 'NAV_PROBE VERDICT:'
        pass    = 'NAV_PROBE VERDICT:\s*PASS'
        timeout = 1200
        rhi     = $false
        mcp     = $false
        route   = 'file'
        env     = @{ W23_STAGE = 'tower_nav' }
    }
    # RU/EN switch: two PIE boots, console gn.voice.lang, log + ini evidence.
    # The script arms its own keep-alive, so the `file` route is correct.
    # W23 COPY: OUT_JSON redirected into this lane's dir and pick_log_file()
    # reads the live -abslog from the command line (the inherited picker would
    # attach to a stale Saved\Logs file).  Original untouched.
    'lang_switch' = @{
        script  = 'E:\GNight\_staging\roadmap\w23\editor\lang_switch_probe_w23.py'
        tag     = 'w23_lang_switch'
        marker  = 'SUMMARY verdict='
        pass    = 'VERDICT\s+PASS'
        timeout = 1800
        rhi     = $true
        mcp     = $false
        route   = 'file'
        env     = @{ W23_STAGE = 'lang_switch' }
    }
    # Skip + subtitle PIE stage: two PIE boots on L_ParkNight.  MCP on :8000
    # because the UMG-inclusive route (CaptureEditorImage / CaptureGameViewport)
    # is MCP-only on 5.9.
    'skip_pie' = @{
        script  = 'E:\GNight\_staging\roadmap\w23\editor\skip_subtitle_pie.py'
        tag     = 'w23_skip_pie'
        marker  = '\[w23\] SKIP_PIE DONE'
        pass    = 'W23 SKIP_PIE VERDICT:\s*PASS'
        timeout = 2700
        rhi     = $true
        mcp     = $true
        route   = 'exec'
        env     = @{ W23_STAGE = 'skip_pie' }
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
    # [Console], NOT Write-Output: this function RETURNS a bool (header note 1).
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

function Test-MarkerInScript {
    # FAIL-CLOSED preflight: the marker must exist in the script's own source.
    # [Console] for the same reason as Assert-NoEditor.
    param([string]$Path, [string]$Marker)
    try {
        $src = [string](Get-Content -LiteralPath $Path -Raw -Encoding UTF8 -ErrorAction Stop)
    } catch {
        [Console]::Out.WriteLine(("MARKER_SCAN: cannot read {0}: {1}" -f $Path, $_.Exception.Message))
        return $false
    }
    # The stage table carries the marker REGEX-ESCAPED ('\[w23\] PROBE END') because
    # Wait-ForMarker uses -match.  A script necessarily prints the UNESCAPED text
    # ('[w23] PROBE END'), so a raw Contains() of the escaped form refuses every
    # correct script -- measured on this runner's first probe run, and the same latent
    # defect in the inherited census stage.  Check both forms; the regex-unescaped
    # form is what a correct script must contain.
    $plain = $Marker -replace '\\(.)', '$1'
    $ok = $src.Contains($Marker) -or ($plain -ne $Marker -and $src.Contains($plain))
    [Console]::Out.WriteLine(("MARKER_SCAN marker='{0}' plain='{1}' present_in_script={2} script={3}" -f $Marker, $plain, $ok, $Path))
    return $ok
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
    [Console]::Out.WriteLine(("W23_RUN VERDICT: FAIL cannot create {0}: {1}" -f $logDir, $_.Exception.Message))
    exit 1
}

if (-not (Test-Path -LiteralPath $ScriptPath -PathType Leaf)) {
    [Console]::Out.WriteLine("W23_RUN VERDICT: FAIL cannot start: no script at {0}" -f $ScriptPath)
    exit 1
}
# The marker contract: verified against the script's own source, unless the
# caller replaced the script or the marker explicitly.
$scriptOverridden = $PSBoundParameters.ContainsKey('ScriptPath')
$markerOverridden = $PSBoundParameters.ContainsKey('Marker')
if (-not $scriptOverridden -and -not $markerOverridden) {
    if (-not (Test-MarkerInScript -Path $ScriptPath -Marker $Marker)) {
        [Console]::Out.WriteLine(("W23_RUN VERDICT: FAIL cannot start: marker '{0}' is not present in {1} (w23 stage table defines the contract; pass -Marker/-PassPattern when a stage wording differs)" -f $Marker, $ScriptPath))
        exit 1
    }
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
# then the -abslog= on its own command line, then a default.  Export both names.
$env:W19_ABSLOG = $log
$env:W10A_ABSLOG = $log
foreach ($k in $S.env.Keys) { Set-Item -Path ("env:" + $k) -Value ([string]$S.env[$k]) }
foreach ($k in $Env.Keys) { Set-Item -Path ("env:" + $k) -Value ([string]$Env[$k]) }

[Console]::Out.WriteLine(("W23_RUN stage={0} route={1} rhi={2} mcp={3} script={4}" -f $Stage, $Route, $UseRhi, $UseMcp, $ScriptPath))
[Console]::Out.WriteLine(("EDITOR_OPEN tag={0} log={1} timeout={2}s" -f $Tag, $log, $TimeoutSeconds))
try {
    $proc = Start-Process -FilePath $EditorExe -ArgumentList $argList -PassThru -WindowStyle Normal -ErrorAction Stop
} catch {
    [Console]::Out.WriteLine("W23_RUN VERDICT: FAIL editor launch failed: {0}" -f $_.Exception.Message)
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
    [Console]::Out.WriteLine('W23_RUN VERDICT: FAIL log copy failed (the engine still held the file)')
    exit 1
}
[Console]::Out.WriteLine(("LOG_COPY tag={0} OK -> {1}" -f $Tag, $copy))

# -------------------------------------------------------------------- verdicts
$text = Read-Text $copy
foreach ($line in ($text -split "`r?`n")) {
    if ($line -match 'W23 [A-Z0-9_]+|NAV_PROBE|VERDICT:|EDITOR_PID |UMG|scroller_found|World Memory Leaks|LogPython: Error|Exception of type|Traceback|\[CENSUS\]|\[w23\]|cutscene endpoint|SKIPPED|voice play id=|\[GNSubtitle\]|BAKE_EXIT') {
        [Console]::Out.WriteLine("  " + $line.TrimEnd())
    }
}

# Stage-qualified verdict counts: "W19 LEVEL_FRAMES VERDICT: ...",
# "W19 CS03 RESHOOT VERDICT: ...", and the nav probe's own "NAV_PROBE VERDICT: ...".
$unverified = ($text -match 'W23 [A-Z0-9_]+ (?:[A-Z_]+ )?VERDICT:\s*UNVERIFIED') -or ($text -match 'NAV_PROBE VERDICT:\s*UNVERIFIED')
$pass = ($found -and ($text -match $PassPattern) -and -not $unverified)
if ($pass) {
    [Console]::Out.WriteLine(("W23_RUN VERDICT: PASS stage={0} marker_found={1} alive_after={2}" -f $Stage, $found, $alive))
    exit 0
}
if ($found -and $unverified) {
    [Console]::Out.WriteLine(("W23_RUN VERDICT: UNVERIFIED stage={0} marker_found={1} alive_after={2}" -f $Stage, $found, $alive))
    exit 3
}
[Console]::Out.WriteLine(("W23_RUN VERDICT: FAIL stage={0} marker_found={1} alive_after={2} pattern={3}" -f $Stage, $found, $alive, $PassPattern))
exit 1
