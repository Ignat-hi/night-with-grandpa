<#
  w20_night.ps1 -- ONE instrumented 360 s PIE night on L_ParkNight, from a FRESH
  editor process, after the level save.

  Yields, in one run:
    J1  the spawn fix verified from a fresh process: `pawn_fits=1` and
        `playerstart SELECTED ... PlayerStart_0`, quoted as log:line
    J2  the trunk re-placement verified from the same fresh process
        (w20_trunk_verify_fresh.py, run over MCP between load_level and StartPIE)
    J4  the third full-night count of "Failed to write back clothing simulation data"
        -- ClothSimulationProxy.cpp:988, NOT the ensure at :989

  Everything load-bearing is copied from w17_night.ps1 / w16_cs03_sweep.ps1:
    * `load_level` is MANDATORY and explicit. EditorStartupMap is the park
      (Config/DefaultEngine.ini:3) and the command-line map argument is ignored --
      measured, the map only ever appears in the commandline echo.
    * load ONCE. `get_current_level` is sampled AFTER the load, not before.
    * the editor window is launched NORMAL: a minimised window has nothing to
      render, and the screenshot path then returns success while writing nothing.
    * PackageRestoreData.json is pre-armed, or the editor binds :8000 and never
      services HTTP (rebuild_and_launch.ps1:24-32).
    * NO rebuild. Source is unchanged, and UBT is the one thing that must not run.
    * the log is read with a SHARED handle and every count checks for $null -- a
      swallowed "being used by another process" turns every count into 0 from a
      null array, which is indistinguishable from a clean night.
#>
param(
    [int]$NightSeconds = 460,
    [string]$MapName = 'L_ParkNight',
    [int]$PollSeconds = 15,
    [switch]$NoKill
)
$ErrorActionPreference = 'Continue'

$proj = 'E:\GNight\NightWithGrandpa.uproject'
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$stamp = (Get-Date -Format 'HHmmss')
$log = "E:\GNight\_staging\w20_pie_${MapName}_$stamp.log"
$out = "E:\GNight\_staging\w20_pie_${MapName}_$stamp.out"

function Read-Text([string]$Path) {
    try {
        $fs = [System.IO.File]::Open($Path, 'Open', 'Read', 'ReadWrite')
        try { $sr = New-Object System.IO.StreamReader($fs); return $sr.ReadToEnd() }
        finally { $fs.Dispose() }
    } catch { return $null }
}

function Count-Lines([string[]]$Lines, [string]$Pat) {
    if ($null -eq $Lines) { return -1 }          # -1 is "no data", never 0
    $n = 0
    foreach ($l in $Lines) { if ($l -match $Pat) { $n++ } }
    return $n
}

if (-not $NoKill) {
    Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 6
}

$restore = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $restore) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($restore)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($restore, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output 'armed PackageRestoreData'
}

Write-Output "log: $log"
Start-Process -FilePath $exe -ArgumentList @(
    "`"$proj`"", '-log', "-abslog=`"$log`"",
    '-ExecCmds="gn.night.autoplay,gn.night.verbdriver"', '-ForceEnablePython',
    '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000',
    '-ResX=1280', '-ResY=720', '-windowed', '-NoLiveCoding'
)

. 'E:\GNight\_staging\mcp.ps1'
$SCENE = 'editor_toolset.toolsets.scene.SceneTools'
$APP = 'EditorToolset.EditorAppToolset'

$deadline = (Get-Date).AddSeconds(360)
$up = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 8
    try { if (Connect-Mcp) { $up = $true; break } } catch {}
}
if (-not $up) { Write-Output 'MCP NEVER SERVED - aborting rather than counting nothing'; exit 4 }
Write-Output 'MCP serving'

# ---- load the level EXPLICITLY, then assert the map name, then read J2 ---------
$mapPath = "/Game/GrandpaNight/Maps/$MapName"
Write-Output "load_level $mapPath"
Mcp-Call -Toolset $SCENE -Tool 'load_level' -Arguments @{ level_path = $mapPath } -Timeout 300 | Out-Null
Start-Sleep -Seconds 8
$cur = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 120
Write-Output "  get_current_level : $cur"
if ($cur -notmatch [regex]::Escape($MapName)) {
    Write-Output '  WRONG EDITOR WORLD - refusing to run this level night'
    exit 5
}

Write-Output 'J2 fresh-process trunk verification:'
python E:\GNight\_staging\build\w20_trunk_verify_fresh.py 2>&1 | ForEach-Object { Write-Output ('  ' + $_) }

Write-Output 'StartPIE (PlayMode_InViewPort)'
Mcp-Call -Toolset $APP -Tool 'StartPIE' `
    -Arguments @{ options = @{ playMode = 'PlayMode_InViewPort'; warmupSeconds = 3.0; bSimulate = $false } } `
    -Timeout 300 | Out-Null

Write-Output "waiting for the night to finish (max ${NightSeconds}s)..."
$deadline = (Get-Date).AddSeconds($NightSeconds)
$done = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds $PollSeconds
    $t = Read-Text $log
    if ($null -eq $t) { Write-Output '  (log locked, retrying)'; continue }
    if ($t -match 'night survived state=|night ended state=') { $done = $true; break }
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) {
        Write-Output '  editor exited'; break
    }
}
Start-Sleep -Seconds 6

# ---- copy the log with a bounded retry, then read the COPY -------------------
$copy = "$log.copy"
$got = $false
for ($i = 0; $i -lt 25; $i++) {
    try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; $got = $true; break }
    catch { Start-Sleep -Milliseconds 1500 }
}
if (-not $got) { Write-Output "FATAL: log stayed locked: $log"; exit 2 }
$L = [System.IO.File]::ReadAllLines($copy)
Write-Output ''
Write-Output "=== log lines: $($L.Count) ===   night_finished=$done"

# ---- the engine's own Cmd: echo proves the command line survived and split -----
$cmds = @($L | Where-Object { $_ -match 'Cmd: gn\.night' })
Write-Output ("Cmd: ENTRIES : {0}" -f $cmds.Count)
$cmds | ForEach-Object { Write-Output ('  ' + ($_ -replace '^.*Cmd: ', 'Cmd: ')) }

Write-Output ''
Write-Output '=== MAP, three independent ways ==='
Write-Output ("  MAP_CONFIRM (UEDPIE / LogPlayLevel) : {0}" -f (Count-Lines $L 'UEDPIE_0_L_ParkNight|LogPlayLevel.*to /Game/'))

Write-Output ''
Write-Output '=== J1: THE SPAWN ==='
$idx = 0
for ($i = 0; $i -lt $L.Count; $i++) {
    if ($L[$i] -match 'playerstart') { Write-Output ("  {0}:{1}" -f $log, ($i + 1)); Write-Output ('      ' + ($L[$i] -replace '^.*\[GNLog\]\s*', '')); $idx++ }
}
Write-Output ("  playerstart lines : {0}" -f $idx)
Write-Output ("  FindPlayerStart / Couldn't spawn   : {0}" -f (Count-Lines $L 'FindPlayerStart|Couldn''t spawn Pawn'))
$pawn = @($L | Where-Object { $_ -match 'pawn at start =' })
Write-Output ("  'pawn at start =' lines : {0}" -f $pawn.Count)
$pawn | Select-Object -First 3 | ForEach-Object { Write-Output ('      ' + ($_ -replace '^.*\[GNLog\]\s*', '')) }

Write-Output ''
Write-Output '=== J4: CLOTH (ClothSimulationProxy.cpp:988, NOT the :989 ensure) ==='
$c988 = Count-Lines $L 'Failed to write back clothing simulation data'
$c989 = Count-Lines $L 'Ensure condition failed: bSimDataIsFinite'
Write-Output "  :988 'Failed to write back clothing simulation data' : $c988"
Write-Output "  :989 ensure(bSimDataIsFinite) line                   : $c989   (dedupes - not counted)"
@($L | Where-Object { $_ -match 'Failed to write back clothing' }) | Select-Object -First 3 | ForEach-Object { Write-Output ('    ' + $_) }

Write-Output ''
Write-Output '=== NIGHT ==='
@($L | Where-Object { $_ -match 'night survived state=|night ended state=' }) | ForEach-Object { Write-Output ('  ' + ($_ -replace '^.*\[GNLog\]\s*', '')) }
Write-Output ("  chase start/end : {0}" -f (Count-Lines $L 'chase (start|end)'))
Write-Output ("  threat anim play : {0}" -f (Count-Lines $L 'threat anim play'))
Write-Output ("  voice play : {0}" -f (Count-Lines $L 'voice play'))
Write-Output ("  errors/ensures : {0}" -f (Count-Lines $L 'LogPython: Error|Traceback|ensure condition failed|World Memory Leaks'))

Write-Output ''
Write-Output "  log    : $log"
Write-Output "  copy   : $copy"
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Output 'editor stopped'