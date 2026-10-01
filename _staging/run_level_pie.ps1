<#
  Runs one full PIE night on a given level and extracts the evidence lines.

  WHY THE LEVEL IS LOADED OVER MCP AND NOT ON THE COMMAND LINE:
  both GameDefaultMap and EditorStartupMap in Config\DefaultEngine.ini are
  /Game/GrandpaNight/Maps/L_ParkNight, and EditorStartupMap wins for the editor
  world. Passing the map on the command line is silently ignored - the editor
  boots the park and no error is logged. That was measured: the command line
  carried the Factory path, "Factory" appeared in the log only inside the
  commandline echo and unrelated factory classes, and get_current_level returned
  L_ParkNight. So load_level(level_path=...) over MCP is the only honest route,
  and the map is then confirmed with get_current_level, which is one of the
  three independent confirmations AGENTS.md requires.

  Usage: run_level_pie.ps1 -MapName L_FactoryNight -NightSeconds 380
#>
param(
    [Parameter(Mandatory)][string]$MapName,
    [int]$NightSeconds = 380
)
$ErrorActionPreference = 'Continue'
# Every run gets its own file. An earlier version reused pie_<Map>.log and deleted
# it, which destroyed the 360 s full-night Tower receipt while a 200 s diagnostic
# run was in flight - the evidence doc then cited a file that no longer held the
# run it described. Never clobber a receipt.
$stamp = (Get-Date -Format 'HHmmss')
. 'E:\GNight\_staging\mcp.ps1'

$proj    = 'E:\GNight\NightWithGrandpa.uproject'
$exe     = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$mapPath = "/Game/GrandpaNight/Maps/$MapName"
$log     = "E:\GNight\_staging\pie_${MapName}_$stamp.log"
$restore = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
$SCENE   = 'editor_toolset.toolsets.scene.SceneTools'
$APP     = 'EditorToolset.EditorAppToolset'

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 7
if (Test-Path $restore) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($restore)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($restore, [System.Text.Encoding]::Unicode.GetBytes($t))
}

Write-Output "=== $MapName ==="
Start-Process -FilePath $exe -ArgumentList @(
    "`"$proj`"", '-log', "-abslog=$log", '-ExecCmds=gn.night.autoplay',
    '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000',
    '-ResX=1280', '-ResY=720', '-windowed')

$ready = $false
for ($i = 0; $i -lt 45; $i++) {
    Start-Sleep -Seconds 10
    try { if ((Connect-Mcp) -and (Select-String -Path $log -Pattern 'autoplay armed' -Quiet)) { $ready = $true; break } } catch {}
}
if (-not $ready) { Write-Output '  EDITOR DID NOT COME UP'; exit 1 }

Mcp-Call -Toolset $SCENE -Tool 'load_level' -Arguments @{ level_path = $mapPath } -Timeout 300 | Out-Null
Start-Sleep -Seconds 8
$cur = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 120
Write-Output "  get_current_level : $cur"
if ($cur -notmatch [regex]::Escape($MapName)) { Write-Output '  WRONG MAP - refusing to run PIE'; exit 1 }

$start = Get-Date
Mcp-Call -Toolset $APP -Tool 'StartPIE' `
        -Arguments @{ options = @{ playMode = 'PlayMode_InViewPort'; warmupSeconds = 3.0; bSimulate = $false } } `
        -Timeout 300 | Out-Null
Write-Output '  PIE started'

$last = 0
while (((Get-Date) - $start).TotalSeconds -lt $NightSeconds) {
    Start-Sleep -Seconds 30
    $el = [int]((Get-Date) - $start).TotalSeconds
    $l  = Read-LiveLog $log
    $done = @($l | Where-Object { $_ -match 'night survived state=|night ended state=|OnNightSurvived|OnNightFailed' })
    Write-Output "  t=${el}s  lines=$($l.Count)  finished=$($done.Count)"
    if ($done.Count) { break }
}
Write-Output "  elapsed: $([int]((Get-Date) - $start).TotalSeconds)s"
try { Mcp-Call -Toolset $APP -Tool 'StopPIE' -Arguments @{} -Timeout 180 | Out-Null } catch {}
Start-Sleep -Seconds 5

$L = Read-LiveLog $log
function Show($label, $pat, $max = 5) {
    $h = @($L | Where-Object { $_ -match $pat })
    if ($h.Count -eq 0) { Write-Output "  $label : NONE"; return }
    Write-Output "  $label : $($h.Count)"
    $h | Select-Object -First $max | ForEach-Object {
        Write-Output ('    ' + ($_ -replace '^\[[^\]]+\]\[[^\]]*\]Log[A-Za-z]+: ', ''))
    }
}
Show 'MAP_CONFIRM' 'UEDPIE_0_|to /Game/GrandpaNight/Maps/'
Show 'PAWN'       'player=|Couldn.t spawn Pawn|FindPlayerStart'
Show 'CUTSCENE'   'cutscene endpoint|cutscene mirrored'
Show 'VOICE'      'voice play|voice id table'
Show 'THREAT_NAV' 'threat move request'
Show 'CHASE'      'chase (start|end)'
Show 'OUTCOME'    'night survived state=|night ended state=|OnNightSurvived|OnNightFailed'
Show 'ANIM'       'threat anim play'
Show 'WARNINGS'   'Warning: \[GNLog\]'
Write-Output "  log: $log"
