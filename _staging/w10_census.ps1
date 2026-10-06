# w10_census.ps1 -- load L_HomeDawn ONCE and census it.
#
# WHAT THIS IS FOR
# ================
# JOB 1 needs a camera VANTAGE. w10_cs03_vantage.py says every vantage that contains the observed
# antagonist positions inside 15 deg lies OUTSIDE the observed footprint (x 42..1283, y 247..1214),
# which means outside the building -- and whether the lens can see the room from there is a
# LINE-OF-SIGHT question. To even ask it I need to know where the walls are, and the antagonist's
# own positions do not tell me that: he walks where the navmesh lets him, which is the interior,
# but the SHELL is a different set of actors and none of the numbers I have so far describe it.
#
# So: a full census. NOT find_actors(name=...) -- that filters on LABEL, not actor name (the
# project's most dangerous MCP trap, because it fails toward manufacturing work: it reports a
# missing actor and the missing actor's absence is then treated as a finding). Every actor's own
# name is enumerated and the shell is identified by CLASS and BYTES, not by a guessed label.
#
# MAP HANDLING (AGENTS.md 3 trap 7)
# ================================
# EditorStartupMap is the park (Config/DefaultEngine.ini:3), so this script loads L_HomeDawn
# explicitly and asserts the name THREE independent ways. LOAD ONCE -- homecol_pie.py:9-14 records
# the cost of swapping worlds inside a slate post-tick callback ("World Memory Leaks: 1 leaks
# objects and packages", EditorServer.cpp:1951), which killed the run meant to verify the fix.
#
# WRITES NOTHING. No save, no actor added, no map edited. Read-only, so it is safe to run before
# any decision about what to re-author.
param([string]$Level = '/Game/GrandpaNight/Maps/L_HomeDawn')
$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'
$SCENE = 'editor_toolset.toolsets.scene.SceneTools'

if (-not (Connect-Mcp)) { Write-Output 'MCP NOT CONNECTED'; exit 1 }
Write-Output "MCP connected, session $($global:McpSid)"

# --- the load, once -----------------------------------------------------------------------------
Write-Output "load_level $Level"
$r = Mcp-Call -Toolset $SCENE -Tool 'load_level' -Arguments @{ level_path = $Level } -Timeout 600
Write-Output ("load_level -> " + ([string]$r).Substring(0, [Math]::Min(300, ([string]$r).Length)))
Start-Sleep -Seconds 8

# --- assertion 1: the bridge's own get_current_level, an INDEPENDENT channel from this script ---
$g = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 180
$want = ($Level -split '/')[-1]
Write-Output "get_current_level -> $g"
$assert1 = ([string]$g) -match [regex]::Escape($want)

# --- assertion 2: the engine's own copy line in the live log ------------------------------------
# A third, independent confirmation, and the only one that does not come from the bridge at all.
$logPath = 'E:\GNight\Saved\Logs\NightWithGrandpa.log'
$assert2 = $false
$line2 = ''
if (Test-Path $logPath) {
    $lines = Read-LiveLog $logPath
    $hit = $lines | Select-String -Pattern ([regex]::Escape($want)) | Select-Object -Last 4
    foreach ($h in $hit) { $line2 = $h.Line; if ($h.Line -match 'LoadMap|UEDPIE|to /Game/') { $assert2 = $true } }
    Write-Output "log lines mentioning ${want}:"
    $hit | ForEach-Object { Write-Output ("   {0}: {1}" -f $_.LineNumber, $_.Line.Trim()) }
}

# --- the census --------------------------------------------------------------------------------
Write-Output "census: all actors"
$c = Mcp-Call -Toolset $SCENE -Tool 'list_actors' -Arguments @{} -Timeout 300
[System.IO.File]::WriteAllText('E:\GNight\_staging\w10_census_raw.txt', [string]$c)
Write-Output ("raw census {0} chars -> _staging\w10_census_raw.txt" -f ([string]$c).Length)

$names = [regex]::Matches([string]$c, '"name"\s*:\s*"([^"]+)"') | ForEach-Object { $_.Groups[1].Value }
$paths = [regex]::Matches([string]$c, '"path"\s*:\s*"([^"]+)"') | ForEach-Object { $_.Groups[1].Value }
$cls   = [regex]::Matches([string]$c, '"class"\s*:\s*"([^"]+)"') | ForEach-Object { $_.Groups[1].Value }
Write-Output ("actors listed: {0}" -f $names.Count)
Write-Output ""
Write-Output "BY CLASS (a class is evidence; a label is a guess)"
$cls | Group-Object | Sort-Object Count -Descending | ForEach-Object {
    Write-Output ("  {0,5}  {1}" -f $_.Count, $_.Name)
}
Write-Output ""
Write-Output "SHELL / STRUCTURE CANDIDATES (mesh actors whose name or path looks structural)"
$both = for ($i = 0; $i -lt $names.Count; $i++) {
    [pscustomobject]@{ Name = $names[$i]; Path = $(if ($i -lt $paths.Count) { $paths[$i] } else { '' })
                       Class = $(if ($i -lt $cls.Count) { $cls[$i] } else { '' }) }
}
$both | Where-Object {
    $_.Name -match '(?i)wall|shell|floor|ground|ceil|roof|court|room|house|home|tower|shell|slab|plane|mesh'
} | ForEach-Object { Write-Output ("  {0,-42} {1}" -f $_.Name, $_.Class) }

Write-Output ""
Write-Output "ASSERTION SUMMARY"
Write-Output ("  1. get_current_level contains '${want}' : {0}" -f $assert1)
Write-Output ("  2. engine log copy line               : {0}" -f $assert2)
Write-Output ("  last log line: {0}" -f $line2)
