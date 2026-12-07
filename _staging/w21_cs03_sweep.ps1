<#
  run_camcut_pie.ps1 -- one PIE night on one level, with a capture burst during that
  level's cutscene, and a receipt that pairs every PNG with a field reading.

  ==================================================================================
  WHAT THIS LANE OWNS AND WHY THE OLD SCRIPT'S captureTransform WAS WRONG TO OMIT
  ==================================================================================
  The reported blocker was `input param 'captureTransform' needs a default value`, 3/3
  calls, 0 images. That is an MCP-BRIDGE schema refusal on EditorAppToolset's
  CaptureViewport. The fix the brief asks for -- supply captureTransform with a real value
  -- is implemented at the bottom of this file, deliberately, AND it cannot be the receipt.
  Measured on this engine, today:

    EditorAppToolset.cpp:1076-1079   TOptional<FTransform> CaptureTransform, ...
    EditorAppToolset.cpp:1089        FEditorViewportClient* ViewportClient =
                                        GCurrentLevelEditingViewportClient;
    EditorAppToolset.cpp:1117-1121  if (bModifyTransform) { SetViewLocation(...);
                                        SetViewRotation(...); }
    EditorAppToolset.cpp:1129-1135  ON_SCOPE_EXIT restores the saved pose

  Two independent reasons a captureTransform cannot photograph a Sequencer cut:
    1. It renders the LEVEL EDITING viewport. SLevelViewport.cpp:4991 swaps that for the
       PIE viewport when playing InViewport and restores it at :5192. So the client
       CaptureViewport reads is the editor's, not the one MovieSceneCameraCutGameHandler
       drives (that one calls PC->SetViewTarget at :408).
    2. A supplied transform OVERWRITES the view pose and then puts it back. The thing
       under test is the view target the ENGINE chose. Pinning a camera of my own
       replaces the evidence with my own framing -- which is why passing identity would
       have produced a plausible-looking PNG of the editor viewport and proved nothing.

  So the receipt is produced by AutomationLibrary.take_high_res_screenshot instead, which
  routes through AutomationBlueprintFunctionLibrary.cpp:1266
  `LevelViewport->GetActiveViewport()->TakeHighResScreenShot()`. PROVEN on this machine:
  Saved\Screenshots\WindowsEditor\subtitles_while_voice_b1.png, 1 406 629 B, 03.10.2026.

  CaptureViewport is still called at the bottom, WITH an explicit transform, so the
  reported error is provably gone and what it returns is on the record as a control. Its
  output is named CONTROL_* so it can never be mistaken for the cut's framing.

  ==================================================================================
  THE THREE CUTSCENES ARE ON THREE DIFFERENT LEVELS
  ==================================================================================
  GNCutsceneEndpoint.cpp:148-169 `CutsceneForLevel`:
      L_ParkNight    -> CS_01_Gate
      L_FactoryNight -> CS_02_Factory
      L_HomeDawn     -> CS_03_Dawn
      L_TowerNight   -> NAME_None, BY DESIGN
  One level resolves to exactly one cutscene, so three receipts need three runs. "Capture
  all three on the park" is not expressible; this script takes -MapName and runs once per
  level.

  MEASURED playback lengths (probe2, so the burst is sized from data, not a guess):
      CS_01_Gate     270 frames @ 30 fps =  9.0 s
      CS_02_Factory  300 frames @ 30 fps = 10.0 s
      CS_03_Dawn     330 frames @ 30 fps = 11.0 s

  Usage:
    pwsh -File .\_staging\run_camcut_pie.ps1 -MapName L_ParkNight
#>
param(
    [Parameter(Mandatory)][string]$MapName,
    [int]$NightSeconds = 420,
    [int]$WindowSeconds = 0,      # 0 -> measured cutscene length + 14 s
    [double]$SampleGap = 0.30,
    [switch]$Quick,               # burst only, no full night
    [switch]$NoCaptureTransformControl,
    # ⛔ W20 JOB 3. The pre-declared bar is eyes_clearly >= 17 AND
    # eyes_incl_slivers >= 20, i.e. at least 20 frames inside one night. At the
    # 1280x720 the W16 harness hardcoded at :136-137 the screenshot hitch means the
    # burst never got there (w18_RECEIPT.md JOB 2). filmres is now a PARAMETER and
    # defaults to the staged 640x360 (w18_cs03_sweep_config.json:11-12) instead of
    # being a constant. Nothing else about the run changes.
    [int]$ShotW = 640,
    [int]$ShotH = 360
)
$ErrorActionPreference = 'Continue'

$proj = 'E:\GNight\NightWithGrandpa.uproject'
$exe  = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$cfg  = 'E:\GNight\_staging\w21_cs03_sweep_config.json'
$shot = 'E:\GNight\_staging\w16_pie'
$stamp = (Get-Date -Format 'HHmmss')
$log  = "E:\GNight\_staging\w21_sweep_${MapName}_$stamp.log"

# The level -> cutscene map, transcribed from CutsceneForLevel. Kept here rather than in
# Python so a wrong entry is wrong in one visible place.
$Map = @{
    'L_ParkNight'    = @{ cs = 'CS_01_Gate';    sec = 9.0  }
    'L_FactoryNight' = @{ cs = 'CS_02_Factory'; sec = 10.0 }
    'L_HomeDawn'     = @{ cs = 'CS_03_Dawn';    sec = 11.0 }
}
if (-not $Map.ContainsKey($MapName)) {
    Write-Output "ABORT: $MapName has no cutscene by design (L_TowerNight returns NAME_None)."
    Write-Output "  Known: $($Map.Keys -join ', ')"
    exit 1
}
$cs = $Map[$MapName].cs
$csSec = [double]$Map[$MapName].sec
# ⛔ THE WINDOW IS SIZED FROM THE MEASURED CUT LENGTH **PLUS THE MEASURED CUE LATENCY**,
# not from the cut length alone. `csSec + 14` truncated two of the three cuts:
#   CS_01_Gate    cut  9.0 s, cued at t=13.59 -> needed 22.6, window was 23.0  (just fit)
#   CS_02_Factory cut 10.0 s, cued at t=15.66 -> needed 25.7, window was 24.0  (1.7 s LOST)
#   CS_03_Dawn    cut 11.0 s, cued at t=21.26 -> needed 32.3, window was 25.0  (7.3 s LOST)
# The cue latency is not a constant: the endpoint waits for IsMenuOpen() to go false
# (GNCutsceneEndpoint.cpp:442-445), and how long that takes varies per level. Measured
# spread across the three runs: 13.6 s .. 21.3 s. So the allowance has to exceed the WORST
# observed latency plus the cut, and the receipt says how much of the cut was actually
# sampled (`cine_span`) so a truncation can never hide again.
$window = if ($WindowSeconds -gt 0) { $WindowSeconds } else { $csSec + 34.0 }

# The editor holds -abslog open for the whole run, so ReadAllLines throws "being used by
# another process" until it is dead. A swallowed throw turns every count into 0 from a null
# array (AGENTS.md 2.4), so the read shares a handle and returns $null on failure -- and
# every caller checks for $null rather than counting a null array.
function Read-Text([string]$Path) {
    try {
        $fs = [System.IO.File]::Open($Path, 'Open', 'Read', 'ReadWrite')
        try { $sr = New-Object System.IO.StreamReader($fs); return $sr.ReadToEnd() }
        finally { $fs.Dispose() }
    } catch { return $null }
}

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 5

# ⛔ THE PackageRestoreData GUARD. Without it the editor binds :8000 and then never
# services HTTP (launch_editor_mcp.ps1:3-4, rebuild_and_launch.ps1:24-32).
$restore = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $restore) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($restore)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($restore, [System.Text.Encoding]::Unicode.GetBytes($t))
}

if (-not (Test-Path $shot)) { New-Item -ItemType Directory -Path $shot -Force | Out-Null }

$conf = [ordered]@{
    map          = $MapName
    cutscene     = $cs
    cs_seconds   = $csSec
    window_s     = $window
    night_s      = $NightSeconds
    sample_gap_s = $SampleGap
    shot_w       = $ShotW
    shot_h       = $ShotH
    full_night   = (-not $Quick)
    # Hold the editor open after the probe finishes, so the captureTransform CONTROL below
    # can still reach :8000. MEASURED: without this the control always reported
    # "connection refused (127.0.0.1:8000)" because the probe had already quit the editor.
    hold_editor  = $true
}
$conf | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $cfg -Encoding utf8

Write-Output "=== $MapName / $cs ==="
Write-Output "  window ${window}s (cut ${csSec}s + 34s cue-latency allowance)   night ${NightSeconds}s"
Write-Output "  log : $log"

# ⛔⛔ WHY `py` AND NOT -ExecutePythonScript. This cost two whole runs and is the most
# important line in this file.
#
# -ExecutePythonScript runs the script through FEditorPythonExecuter, which then does
# (EditorPythonExecuter.cpp:71-78, read on this machine):
#     if (bIsRunning) { if (!GetKeepPythonScriptAlive()) { RequestExit(); return; } }
# and RequestExit() (:119-127) defers `QUIT_EDITOR`. The keep-alive flag is
# UEditorPythonScriptingLibrary::SetKeepPythonScriptAlive, whose own docstring says
# "If this is false (default), it will close the editor during the next tick".
#
# MEASURED, twice: both runs ended with `LogExit: Exiting.` / `Log file closed` ~30 s in,
# immediately after the first field sample, with ZERO `[W7CAM] t=` lines ever written. The
# flag is also NOT settable from Python here -- `unreal.EditorPythonScriptingLibrary` does
# not exist, because the header lives in the plugin's Private/EditorUtilities/ folder.
#
# Every other probe script in this repo finishes inside a second, which is why none of them
# ever hit it. A slate post-tick callback is the first thing here that needs the editor to
# SURVIVE its own script.
#
# `py` is the same PythonScriptPlugin entry point (FPythonCommandExecutor,
# PythonScriptPlugin.cpp:322-327) with none of the quit logic: -ExecCmds entries are queued
# as deferred commands (ParseExecCommands.cpp:75) and dispatched through UEngine::Exec,
# whose fallback is IConsoleManager::Get().ProcessUserConsoleInput (UnrealEngine.cpp:5722).
#
# -ExecCmds SPLITS ON COMMA ONLY (ParseExecCommands.cpp:28). There are no commas here, but
# there IS a space between `py` and the path, so the whole value MUST stay quoted or the C
# runtime splits it into separate argv entries and the editor runs a console command named
# after the path. The engine echoes one `Cmd:` line per entry (UnrealEngine.cpp:2783) and
# the harness below counts them, so a truncation is visible in one glance.
$exec = '-ExecCmds="gn.night.autoplay,py E:\GNight\_staging\w21_cs03_sweep_probe.py"'

# ⛔ NOT `-WindowStyle Minimized`. That was measured, and it is the reason a previous run's
# 75 take_high_res_screenshot fires produced 0 files: the call returned a valid
# AutomationEditorTask every time and no error, because a minimised window has nothing to
# render, and AutomationBlueprintFunctionLibrary.cpp:1266 screenshots
# `LevelViewport->GetActiveViewport()`. An instrument that returns success and writes
# nothing is the exact shape this project keeps getting fooled by, so the window is
# launched NORMAL from here on.
Start-Process -FilePath $exe -ArgumentList @(
    "`"$proj`"", '-log', "-abslog=`"$log`"", $exec, '-ForceEnablePython',
    '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000',
    '-ResX=1280', '-ResY=720', '-windowed', '-NoLiveCoding'
)

# Wait for the Python probe to arm, which it logs on its first line.
$armed = $false
for ($i = 0; $i -lt 90; $i++) {
    Start-Sleep -Seconds 5
    if (-not (Test-Path $log)) { continue }
    $t = Read-Text $log
    if ($null -eq $t) { continue }
    if ($t -match '\[W7CAM\] armed\.') { $armed = $true; break }
    if ($t -match '\[W7CAM\] RUN ERROR|\[W7CAM\] COULD NOT WRITE') { break }
}
if (-not $armed) { Write-Output '  PROBE NEVER ARMED - see log'; exit 3 }

# ==================================================================================
# LOAD THE LEVEL AND START PIE OVER MCP, in that order and before anything else.
#
# `load_level` is mandatory and not optional: EditorStartupMap is the park
# (Config/DefaultEngine.ini:3), so the editor boots L_ParkNight whatever this script
# believes, and the command line's map argument is silently ignored. Measured previously:
# the command line carried the Factory path, "Factory" appeared in the log only inside the
# commandline echo, and get_current_level returned L_ParkNight.
#
# playMode=PlayMode_InViewPort is not a preference, it is the whole experiment. Python
# cannot do it (LevelEditorSubsystem has no editor_play_in_viewport in 5.8 -- probe2), and
# on `editor_play_simulate` there is no local player: MEASURED, the view target was
# `SpectatorPawn` for all 75 samples and the pawn was None, so
# MovieSceneCameraCutGameHandler.cpp:406-409 had no controller to SetViewTarget on. InViewport
# also swaps the level viewport to the PIE viewport (SLevelViewport.cpp:4991), which is what
# the screenshot API reads.
# ==================================================================================
. 'E:\GNight\_staging\mcp.ps1'
$SCENE = 'editor_toolset.toolsets.scene.SceneTools'
$APP   = 'EditorToolset.EditorAppToolset'
try {
    $deadline = (Get-Date).AddSeconds(300)
    $up = $false
    while ((Get-Date) -lt $deadline) {
        try { if (Connect-Mcp) { $up = $true; break } } catch {}
        Start-Sleep -Seconds 6
    }
    if (-not $up) { Write-Output '  MCP NEVER SERVED :8000 - cannot start PIE'; exit 4 }
    Write-Output '  MCP serving'

    $mapPath = "/Game/GrandpaNight/Maps/$MapName"
    Mcp-Call -Toolset $SCENE -Tool 'load_level' -Arguments @{ level_path = $mapPath } -Timeout 300 | Out-Null
    Start-Sleep -Seconds 8
    $cur = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 120
    Write-Output "  get_current_level : $cur"
    if ($cur -notmatch [regex]::Escape($MapName)) {
        Write-Output "  WRONG EDITOR WORLD - refusing to claim this level's cutscene"
        exit 5
    }

    # ⛔ REWRITE THE CONFIG WITH THE LOADED LEVEL. This is the third map assertion and it
    # has to be captured HERE, not at script start.
    # MEASURED on L_FactoryNight: the probe's `editor_world` read 'L_ParkNight' and
    # `all_three_agree` came back False -- not because the level was wrong (MCP's
    # get_current_level said L_FactoryNight and the PIE path name said UEDPIE_0_
    # L_FactoryNight) but because this script runs BEFORE load_level, while the editor is
    # still on EditorStartupMap. An assertion sampled in a phase where it cannot be true is
    # a gate that does not work, so the loaded level is handed to the probe explicitly and
    # comes from an independent channel (the MCP bridge) rather than the probe's own Python.
    $conf.editor_world_confirmed = $MapName
    $conf | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $cfg -Encoding utf8
    Write-Output "  config rewritten with editor_world_confirmed=$MapName"

    Mcp-Call -Toolset $APP -Tool 'StartPIE' `
        -Arguments @{ options = @{ playMode = 'PlayMode_InViewPort'; warmupSeconds = 3.0; bSimulate = $false } } `
        -Timeout 300 | Out-Null
    Write-Output '  PIE started (PlayMode_InViewPort)'
} catch {
    Write-Output "  MCP stage failed: $($_.Exception.Message)"
    exit 6
}

$deadline = (Get-Date).AddSeconds($NightSeconds + 200)
$closed = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 20
    if (-not (Test-Path $log)) { continue }
    $t = Read-Text $log
    if ($null -eq $t) { continue }
    if ($t -match '\[W7CAM\] STATE ') { $closed = $true; break }
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) {
        Write-Output '  editor exited'; break
    }
}
if (-not $closed) { Write-Output '  probe never reported STATE' }
Start-Sleep -Seconds 8

# ==================================================================================
# THE captureTransform CONTROL. Called AFTER the night, against the level-editing
# viewport, WITH an EXPLICIT transform: it proves the reported schema error is gone and
# records what a bridge capture returns. It is NOT the framing receipt -- see the header.
# ==================================================================================
if (-not $NoCaptureTransformControl) {
    Write-Output ''
    Write-Output '=== captureTransform CONTROL (level-editing viewport, NOT the cut) ==='
    . 'E:\GNight\_staging\mcp.ps1'
    try {
        $null = Connect-Mcp
        $ANNOTATIONS = @{
            gridSpacing = 100; gridExtent = 0; gridHeight = 0
            maxLabelDistance = 0
            classFilter = @{ refPath = '/Script/Engine.StaticMeshActor' }
            maxLabels = 0
        }
        # An explicit, real transform: the park gate in authored units, NOT identity.
        $xf = @{ location = @{ x = -2500.0; y = 4400.0; z = 400.0 }
                 rotation = @{ pitch = -8.0; yaw = 175.0; roll = 0.0 }
                 scale    = @{ x = 1.0; y = 1.0; z = 1.0 } }
        Write-Output '  PASSED captureTransform location=(-2500.0,4400.0,400.0) rotation=(-8.0,175.0,0.0) scale=(1,1,1)'
        $raw = Mcp-Call -Toolset 'EditorToolset.EditorAppToolset' -Tool 'CaptureViewport' `
                -Arguments @{ captureTransform = $xf; annotations = $ANNOTATIONS; bShowUI = $false } `
                -Timeout 180
        $head = ([string]$raw).Substring(0, [Math]::Min(300, ([string]$raw).Length))
        if ($raw -match 'needs a default value') {
            Write-Output "  SCHEMA ERROR STILL PRESENT: $head"
        } else {
            Write-Output "  schema error GONE. return head = $head"
            $m = [regex]::Matches([string]$raw, '"data"\s*:\s*"([A-Za-z0-9+/=]+)"')
            if ($m.Count) {
                $best = ($m | Sort-Object { $_.Groups[1].Value.Length } -Descending)[0]
                $p = Join-Path $shot 'CONTROL_captureTransform_levelviewport.png'
                [System.IO.File]::WriteAllBytes($p, [Convert]::FromBase64String($best.Groups[1].Value))
                Write-Output "  control image: $p ($((Get-Item $p).Length) B) -- LEVEL EDITING VIEWPORT, not the cut"
            } else {
                Write-Output '  no base64 image in the return (viewport had no renderable scene)'
            }
        }
    } catch {
        Write-Output "  control skipped: $($_.Exception.Message)"
    }
    # The probe held the editor open for exactly this. Kill it here, or the next run's
    # Stop-Process does it at the cost of a 5 s wait plus a confusing log.
    Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 4
}

# ==================================================================================
# THE REPORT. Copied with a bounded retry: the engine holds -abslog open until it is dead,
# and a swallowed "being used by another process" turns every count into 0 from a null
# array (AGENTS.md 2.4).
# ==================================================================================
$copy = "$log.copy"
$got = $false
for ($i = 0; $i -lt 20; $i++) {
    try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; $got = $true; break }
    catch { Start-Sleep -Milliseconds 1500 }
}
if (-not $got) { Write-Output "FATAL: log stayed locked: $log"; exit 2 }

$L = [System.IO.File]::ReadAllLines($copy)
Write-Output ''
Write-Output "=== log lines: $($L.Count) ==="

function Show($label, $pat, $max = 6) {
    $h = @($L | Where-Object { $_ -match $pat })
    if ($h.Count -eq 0) { Write-Output "  $label : NONE"; return 0 }
    Write-Output "  $label : $($h.Count)"
    $h | Select-Object -First $max | ForEach-Object { Write-Output ('    ' + ($_ -replace '^.*\[GNLog\]\s*', '')) }
    return $h.Count
}

# ⛔ PROVE THE -ExecCmds SURVIVED **AND SPLIT** (UnrealEngine.cpp:2783 logs one Cmd: line
# per comma-separated entry). One combined line means every count below is 0 from no data.
$cmds = @($L | Where-Object { $_ -match 'Cmd: (gn\.night\.|py\s)' })
Write-Output ("  Cmd: ENTRIES : {0}" -f $cmds.Count)
$cmds | ForEach-Object { Write-Output ('    ' + ($_ -replace '^.*Cmd: ', 'Cmd: ')) }

Write-Output ''
Write-Output '=== MAP (three independent ways + the engine''s own UEDPIE line) ==='
Show 'MAP_ASSERT' 'map_assert'
Show 'MAP_CONFIRM' 'UEDPIE_0_|LogPlayLevel.*to /Game/'
Write-Output ''
Write-Output '=== PAWN (the dawn gate) ==='
Show 'PAWN_START' 'pawn at start ='
Show 'SPAWN_WARN' 'FindPlayerStart|Couldn.t spawn Pawn'
Write-Output ''
Write-Output '=== CUTSCENE ==='
Show 'CS' 'cutscene endpoint'
Write-Output ''
Write-Output '=== THE SAMPLES (one field line each, paired with a PNG) ==='
$s = @($L | Where-Object { $_ -match '\[W7CAM\] t=\s' })
Write-Output ("  sample lines : {0}" -f $s.Count)
$s | Select-Object -First 8 | ForEach-Object { Write-Output ('    ' + ($_ -replace '^.*\[W7CAM\]\s*', '')) }
if ($s.Count -gt 8) {
    Write-Output '    ...'
    $s | Select-Object -Last 4 | ForEach-Object { Write-Output ('    ' + ($_ -replace '^.*\[W7CAM\]\s*', '')) }
}
Write-Output ''
Show 'CUT_SUMMARY' '\[W7CAM\] CUT '
Show 'VERDICT'     '\[W7CAM\] VERDICT '
Write-Output ''
Write-Output '=== PRODUCT BUCKETS (the night itself) ==='
Show 'AUTOPLAY'  'autoplay armed|autoplay OK|autoplay GAVE UP'
Show 'THREAT'    'threat anim play|threat state ->|threat move request'
Show 'CHASE'     'chase (start|end)'
Show 'NIGHT'     'night survived state=|night ended state=|OnNightSurvived'
Show 'WARNINGS'  'Warning: \[GNLog\]'
$bad = @($L | Where-Object { $_ -match 'LogPython: Error|Traceback|ensure condition failed|World Memory Leaks' })
Write-Output ("  errors/ensures : {0}" -f $bad.Count)
$bad | Select-Object -First 10 | ForEach-Object { Write-Output ('    ' + ($_ -replace '^.*Log\w+: ', '')) }

Write-Output ''
Write-Output '=== PNGs ON DISK ==='
$pngs = @(Get-ChildItem -LiteralPath $shot -Filter "*_W21_*.png" -ErrorAction SilentlyContinue |
          Sort-Object Name)
Write-Output ("  W21 PNGs in w16_pie : {0}" -f $pngs.Count)
$pngs | Select-Object -First 5 | ForEach-Object { Write-Output ("    {0}  {1} B" -f $_.Name, $_.Length) }
if ($pngs.Count -gt 5) { Write-Output "    ... ($($pngs.Count) total)" }

$res = "E:\GNight\_staging\w21_result_${MapName}.json"
if (Test-Path $res) {
    $j = Get-Content -LiteralPath $res -Raw | ConvertFrom-Json
    Write-Output ''
    Write-Output '=== VERDICT FROM result.json ==='
    $j.verdict | ConvertTo-Json -Depth 5
} else {
    Write-Output "  NO result_${MapName}.json -- the probe did not finish"
}
Write-Output ''
Write-Output "  log: $log"
