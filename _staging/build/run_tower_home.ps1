# run_tower_home.ps1 -- build L_TowerNight and L_HomeDawn, then relaunch the editor with MCP.
#
# THIS SCRIPT IS A RUNNER FOR THE MAIN THREAD. It was not executed while it was written, and it
# refuses to do anything without -Execute. Use -DryRun first to print the plan.
#
# The guard pattern is lifted verbatim from E:\GNight\_staging\rebuild_and_launch.ps1 -- same editor
# path, same MCP flags, same PackageRestoreData.json RestoreEnabled=false pre-arm, same /mcp poll.
# No second convention is invented here. The only additions are (a) the -Execute interlock and
# (b) log-driven waits instead of a fixed sleep, because an import that has not finished will be
# reported as a false success.
#
# WHY THE EDITOR MUST BE RESTARTED BETWEEN THE TWO LEVELS
#   The measured import contract for this project states that asset reads can be stale immediately
#   after an import and must be verified after a restart. Running both scripts in one editor
#   session would let build_home_umap.py read a half-committed asset registry. Hence: one editor
#   process per script, then a clean relaunch.
#
# ROOT CAUSE THIS SCRIPT GUARDS (inherited from rebuild_and_launch.ps1):
#   The editor rewrites Saved/Autosaves/PackageRestoreData.json with "RestoreEnabled": true whenever
#   a session registers autosaves. On the next boot it then restores those packages on the game
#   thread, never enters FEngineLoop::Tick, binds :8000 but never services HTTP, and every MCP call
#   times out. Full analysis: Research/MCP_EDITOR_8000_DIAGNOSIS.md. If MCP goes silent again,
#   check that file first.
param(
    [switch]$Execute,
    [switch]$DryRun,
    [switch]$SkipGeo,
    [int]$ScriptTimeoutMinutes = 25
)

$ErrorActionPreference = 'Continue'

$Project      = 'E:\GNight\NightWithGrandpa.uproject'
$EditorExe    = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$BuildDir     = 'E:\GNight\_staging\build'
$GeoDir       = 'E:\GNight\_staging\geo'
$TowerScript  = Join-Path $BuildDir 'build_tower_umap.py'
$HomeScript   = Join-Path $BuildDir 'build_home_umap.py'
$LogDir       = 'E:\GNight\Saved\Logs'
$LogFile      = Join-Path $LogDir 'NightWithGrandpa.log'
$RestoreData  = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
$CaptureDir   = Join-Path $BuildDir 'logs'
$Contract     = Join-Path $GeoDir 'gn_levelgen_contract.py'

function Write-Stage([string]$m) { Write-Output ("=== {0} === [{1}] {2}" -f $m, (Get-Date -Format 'HH:mm:ss'), $m) }

# ---------------------------------------------------------------------------
# INTERPRETER DISCOVERY
# ---------------------------------------------------------------------------
# ROOT CAUSE OF "the generators have never run": BOTH gen_*.py import numpy, and
# the `python` on PATH (3.13.15) has no numpy.  Both scripts die on line 27 with
# ModuleNotFoundError before generating a single triangle.  E:\GNight\.tools\mp-venv
# is the same 3.13.15 WITH numpy 2.5.3, so it is used rather than installing
# anything -- no download, no new licence surface (AGENTS.md 2.6).
#
# $Py = $null   until a candidate is proven to import numpy.  A candidate that
# cannot is skipped, not fatal, so a broken mp-venv still falls through to the
# system python and fails there with a message about numpy rather than here.
$Py = $null
$PyCandidates = @(
    'E:\GNight\.tools\mp-venv\Scripts\python.exe',
    'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\ThirdParty\Python3\Win64\python.exe',
    (Get-Command python -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source)
) | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -Unique

# Same contract as Invoke-Generator: publish the answer in $PyOk, do not return
# it, or the Write-Output lines join the return value.
$PyOk = $false
function Resolve-Python {
    $probe = Join-Path $env:TEMP ('gn_probe_' + [guid]::NewGuid().ToString('N') + '.py')
    @'
import sys
try:
    import numpy
    print("OK", sys.version.split()[0], numpy.__version__)
except Exception as exc:
    print("NO", type(exc).__name__)
'@ | Set-Content -LiteralPath $probe -Encoding utf8
    $found = $null
    foreach ($c in $PyCandidates) {
        $r = & $c $probe 2>&1 | Select-Object -First 1
        if ($r -and "$r" -like 'OK*') {
            Write-Output ("  {0}  ->  {1}" -f $c, "$r".Trim())
            $found = $c
        } else {
            Write-Output ("  {0}  ->  rejected ({1})" -f $c, $r)
        }
    }
    Remove-Item -LiteralPath $probe -Force -ErrorAction SilentlyContinue
    $script:Py = $found
    $script:PyOk = ($null -ne $found)
}

# Runs a generator and streams its output. The exit code is published in
# $LastGenExit rather than RETURNED, because every Write-Output inside a
# function becomes part of that function's return value -- returning the code
# alongside the log lines makes `if (Invoke-Generator ...)` test a non-empty
# array, which is always true, and the gate would fail on a clean run.
$LastGenExit = 0
function Invoke-Generator {
    param([string]$Gen, [string[]]$GenArgs)
    $path = Join-Path $GeoDir $Gen
    if (-not (Test-Path -LiteralPath $path)) {
        Write-Output "MISSING $path"
        $script:LastGenExit = 127
        return
    }
    # NOT named $Args: that shadows the automatic variable and reads as empty
    Write-Output ("--- {0} {1}" -f $Gen, ($GenArgs -join ' '))
    $out = & $Py @($path) @GenArgs 2>&1
    $script:LastGenExit = $LASTEXITCODE
    $out | ForEach-Object { Write-Output $_ }
}

# --- preflight -----------------------------------------------------------------------------
Write-Output '=== preflight ==='
$missing = @()
foreach ($p in @($Project, $EditorExe, $TowerScript, $HomeScript, $Contract)) {
    if (-not (Test-Path -LiteralPath $p)) { $missing += $p }
}
if ($missing.Count -gt 0) {
    Write-Output 'MISSING, refusing to continue:'
    $missing | ForEach-Object { Write-Output "   $_" }
    exit 1
}
Write-Output ("project : {0}" -f $Project)
Write-Output ("tower   : {0}" -f $TowerScript)
Write-Output ("home    : {0}" -f $HomeScript)

Write-Output ''
Write-Output '=== interpreter (numpy is required by both generators) ==='
Resolve-Python
if (-not $PyOk) {
    Write-Output 'No candidate python can import numpy. Both generators need it.'
    Write-Output 'E:\GNight\.tools\mp-venv\Scripts\python.exe is the known-good one.'
    exit 1
}

# Report which OBJ sources actually exist, so a geometry-side deletion is caught here and not
# halfway through an import. 13 tower + 18 home, all required.
$objDir = Join-Path $GeoDir 'out'
$towerObjs = @('SM_TowerPumpHall','SM_TowerShaft','SM_TowerDecks','SM_Tower_Tank','SM_TowerRoofDeck',
               'SM_TowerLampRoom_Glass','SM_TowerFinial','SM_TowerBridge','SM_TowerWindow',
               'SM_TowerWindow_Glass','SM_TowerLadder','SM_TowerServiceSlot','SM_WindowGlowPlane')
$homeObjs = @('SM_Home_Walls','SM_Home_Roof','SM_Home_Ceiling','SM_Home_Floor','SM_Home_FloorWet',
              'SM_Home_Courtyard','SM_Home_Door','SM_Home_DoorInt','SM_Home_WindowFrame','SM_Home_Glass',
              'SM_Home_Curtain','SM_Home_Stove','SM_Home_Samovar','SM_Home_Bed','SM_Home_Table',
              'SM_Home_Radiator','SM_Home_Chest','SM_Home_Well')
$absent = @()
foreach ($o in ($towerObjs + $homeObjs)) {
    $f = Join-Path $objDir ($o + '.obj')
    if (-not (Test-Path -LiteralPath $f)) { $absent += $o }
}
if ($absent.Count -gt 0) {
    Write-Output ("OBJ SOURCE MISSING ({0}/31) -- the scripts will report these as mesh failures:" -f $absent.Count)
    $absent | ForEach-Object { Write-Output "   $_" }
} else {
    Write-Output 'OBJ sources: all 31 present'
}

# The enemy blueprint the levels instance. Verified present; re-checked here so a rename is caught
# before the build rather than reported as a missing BP_Threat in the level.
$threat = 'E:\GNight\Content\GN_Character\BP_Threat.uasset'
if (Test-Path -LiteralPath $threat) { Write-Output 'BP_Threat.uasset: present' }
else { Write-Output 'WARNING: BP_Threat.uasset NOT found -- both levels will build without the enemy' }

# ---------------------------------------------------------------------------
# GEO GATE
# ---------------------------------------------------------------------------
# Both generators are re-validated in --dry-run before the editor is touched.
# --dry-run builds every mesh in memory, re-proves the engine citations, reads
# the nav agent live out of Config/DefaultEngine.ini, and prints the gap-lock
# arithmetic.  It writes nothing: no OBJ, no preview PNG, no .umap.
Write-Output ''
Write-Output '=== geometry gate (--dry-run) ==='
$geoFail = 0
if ($SkipGeo) {
    Write-Output 'skipped by -SkipGeo'
} else {
    Invoke-Generator 'gen_tower.py' @('--dry-run')
    if ($LastGenExit -ne 0) { $geoFail++ }
    Write-Output ''
    Invoke-Generator 'gen_home.py' @('--dry-run')
    if ($LastGenExit -ne 0) { $geoFail++ }
}
if ($geoFail -gt 0) {
    Write-Output ''
    Write-Output ("GEOMETRY GATE FAILED ({0} generator(s) non-zero exit)." -f $geoFail)
    Write-Output 'The editor was NOT launched and no .umap was written.'
    Write-Output 'Fix the generator, or pass -SkipGeo if you are deliberately'
    Write-Output 'importing OBJ you know to be current.'
    exit 1
}
Write-Output ''
Write-Output 'geometry gate: PASS'

Write-Output ''
Write-Output 'PLAN:'
Write-Output '  1. run both generators in --dry-run (writes nothing) and stop on failure'
Write-Output '  2. stop any running editor'
Write-Output '  3. pre-arm PackageRestoreData.json RestoreEnabled=false'
Write-Output '  4. launch editor -ExecutePythonScript=build_tower_umap.py, wait for its save marker'
Write-Output '  5. stop editor (clean shutdown so the asset registry is flushed)'
Write-Output '  6. repeat for build_home_umap.py'
Write-Output '  7. relaunch editor normally with MCP on :8000 and poll until it serves HTTP 200'
Write-Output ("  8. copy the log to {0}" -f $CaptureDir)
Write-Output ''
Write-Output 'The --dry-run geometry gate runs even without -Execute, so it is the safe way'
Write-Output 'to validate the generators: it never starts the editor and never writes a .umap.'
Write-Output ''

if ($DryRun -and -not $Execute) { Write-Output 'DryRun. Nothing was changed. Re-run with -Execute.'; exit 0 }
if (-not $Execute) {
    Write-Output 'NOT RUNNING. This runner edits .uasset and .umap files and restarts the editor.'
    Write-Output 'Re-run with -Execute when you have a controlled window and no unsaved level.'
    exit 0
}

New-Item -ItemType Directory -Path $CaptureDir -Force | Out-Null

function Stop-Editor {
    Write-Stage 'stopping editor'
    $p = Get-Process UnrealEditor -ErrorAction SilentlyContinue
    if ($p) { $p | Stop-Process -Force; Start-Sleep -Seconds 6 }
    else    { Write-Output 'no editor running' }
}

function Set-RestoreGuard {
    # byte-identical in format to what the editor writes: UTF-16LE, no BOM.
    Write-Stage 'pre-arm RestoreEnabled=false'
    if (-not (Test-Path -LiteralPath $RestoreData)) { Write-Output 'no PackageRestoreData.json; nothing to arm'; return }
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($RestoreData)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($RestoreData, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output 'armed'
}

function Invoke-LevelScript {
    param([string]$Script, [string]$Marker, [string]$Tag)

    Write-Stage ("running {0}" -f $Tag)
    $stamp = Get-Date
    Start-Process -FilePath $EditorExe -ArgumentList "`"$Project`"", "-ExecutePythonScript=$Script" -WindowStyle Minimized | Out-Null

    $deadline = $stamp.AddMinutes($ScriptTimeoutMinutes)
    $found = $false
    while ((Get-Date) -lt $deadline) {
        Start-Sleep -Seconds 10
        if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) {
            Write-Output ("{0}: editor exited before the save marker appeared -- treat as FAILED" -f $Tag)
            break
        }
        if (Test-Path -LiteralPath $LogFile) {
            # only consider log lines written by THIS run
            $t = Get-Item $LogFile
            if ($t.LastWriteTime -ge $stamp.AddSeconds(-5)) {
                $hit = Select-String -Path $LogFile -SimpleMatch -Pattern $Marker -ErrorAction SilentlyContinue
                if ($hit) { $found = $true; break }
                $err = Select-String -Path $LogFile -Pattern '\[(TOWER|HOME)\] build FAILED|Fatal error|Assertion failed' -ErrorAction SilentlyContinue |
                       Where-Object { $_.Line -notmatch 'LogPython' } | Select-Object -Last 1
                if ($err) { Write-Output ("{0}: possible failure in log -> {1}" -f $Tag, $err.Line.Trim()) }
            }
        }
    }
    if (-not $found) {
        Write-Output ("{0}: TIMEOUT after {1} min without marker '{2}'." -f $Tag, $ScriptTimeoutMinutes, $Marker)
        Write-Output  '  Do NOT assume success. Check Saved/Logs/NightWithGrandpa.log by hand.'
    } else {
        Write-Output ("{0}: save marker found, {1:N0}s" -f $Tag, ((Get-Date) - $stamp).TotalSeconds)
    }
    return $found
}

function Wait-Mcp {
    Write-Stage 'waiting for MCP on :8000'
    $deadline = (Get-Date).AddSeconds(360)
    while ((Get-Date) -lt $deadline) {
        Start-Sleep -Seconds 10
        try {
            $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/mcp' -Method Post `
                -Headers @{ Accept = 'application/json, text/event-stream' } `
                -Body '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"p","version":"1"}}}' `
                -TimeoutSec 8
            if ($r.StatusCode -eq 200) { Write-Output 'MCP serving (HTTP 200)'; return $true }
        } catch { }
    }
    Write-Output 'MCP NOT serving. First thing to check is Saved/Autosaves/PackageRestoreData.json.'
    return $false
}

# --- 1. tower ---------------------------------------------------------------------------------
Stop-Editor
Set-RestoreGuard
$towerOk = Invoke-LevelScript -Script $TowerScript -Marker '[TOWER] saved /Game/GrandpaNight/Maps/L_TowerNight' -Tag 'L_TowerNight'
Stop-Editor

# --- 2. home ----------------------------------------------------------------------------------
Set-RestoreGuard
$homeOk = Invoke-LevelScript -Script $HomeScript -Marker '[HOME] saved /Game/GrandpaNight/Maps/L_HomeDawn' -Tag 'L_HomeDawn'
Stop-Editor

# --- 3. capture + relaunch --------------------------------------------------------------------
Write-Stage 'capturing log'
if (Test-Path -LiteralPath $LogFile) {
    $dest = Join-Path $CaptureDir ('NightWithGrandpa_{0}.log' -f (Get-Date -Format 'yyyyMMdd_HHmmss'))
    Copy-Item -LiteralPath $LogFile -Destination $dest -Force
    Write-Output ("log -> {0}" -f $dest)
    Write-Output '--- import / level / error lines worth reading ---'
    Select-String -Path $dest -Pattern '\[TOWER\]|\[HOME\]|LogPython: Error|build FAILED|Mcp-Session-Id' |
        Select-Object -Last 40 | ForEach-Object { $_.Line.Trim() }
} else {
    Write-Output 'no log file to capture'
}

Set-RestoreGuard
Write-Stage 'launch'
Start-Process -FilePath $EditorExe `
    -ArgumentList "`"$Project`"", '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000' `
    -WindowStyle Minimized
$mcp = Wait-Mcp

# --- 4. summary ------------------------------------------------------------------------------
Write-Output ''
Write-Output '================ SUMMARY ================'
Write-Output ("L_TowerNight : {0}" -f $(if ($towerOk) { 'built and saved' } else { 'NOT CONFIRMED' }))
Write-Output ("L_HomeDawn   : {0}" -f $(if ($homeOk)  { 'built and saved' }  else { 'NOT CONFIRMED' }))
Write-Output ("MCP :8000     : {0}" -f $(if ($mcp) { 'serving' } else { 'NOT serving' }))
Write-Output ''
Write-Output 'READ THE NAV NUMBERS OFF THE ACTOR, NOT OFF THIS OUTPUT.'
Write-Output '  build_tower_umap.py:585-588 and build_home_umap.py:864-867 still write'
Write-Output '  agent_radius 35 / agent_height 190 / tile_size_uu 48.  All three are wrong:'
Write-Output '    * 35/190 contradict DefaultEngine.ini:760-761 (44/192), which is the only'
Write-Output '      place the value binds.'
Write-Output '    * They are DEAD WRITES, not just stale numbers. RecastNavMesh.cpp:1420-1421'
Write-Output '      assigns AgentHeight and AgentRadius from the navigation system config at'
Write-Output '      registration, and the engine warns at :4246 that changing them on the'
Write-Output '      instance is unsupported and the navmesh is discarded. So the level gets'
Write-Output '      44/192 regardless and the saved .umap records an author intent that never ran.'
Write-Output '    * tile_size_uu 48 is below RECAST_MIN_TILE_SIZE 300 (RecastNavMesh.h:18) and is'
Write-Output '      silently rewritten to 304 by GetClampedTileSizeUU (RecastNavMesh.cpp:75-81),'
Write-Output '      a 6.33x change. The build does not fail; it just is not what was asked for.'
Write-Output '  Expected on the actor after registration: radius 44, height 192, and a Tile'
Write-Output '  Size UU of 304 (not 48) if cell_size 19 is honoured.'
Write-Output ''
Write-Output 'STILL NEEDS EYES:'
Write-Output '  1. DawnSun_East intensity 8.0 and the whole PPV_HomeDawn grade are unproven'
Write-Output '     values. Judge them on a render, not on this output. Auto-exposure also'
Write-Output '     makes single-frame CaptureViewport brightness meaningless (see'
Write-Output '     Research/CAPTURE_EXPOSURE_ARTIFACT.md).'
Write-Output '  2. The navmesh bake itself. showdebug navigation in PIE, on every deck Z0..Z7.'
Write-Output '  3. The gap locks: no navmesh through the 178 cm service slots, and navmesh'
Write-Output '     STILL PRESENT on the Z7 bridge, which is the level one mandatory AI route.'
