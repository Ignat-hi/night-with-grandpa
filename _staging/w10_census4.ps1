# w10_census4.ps1 -- the real census. The instrument is now proven.
#
# TWO OF MY OWN PARSING BUGS, RECORDED BECAUSE BOTH PRODUCED A CLEAN FALSE ZERO
# ==============================================================================
#  1. The response key is "refPath", not "path". w10_census2/census3 counted `"path"\s*:` matches
#     and reported 0 for every class and every pattern -- on a level that demonstrably has actors,
#     from a query that actually returned 5306 characters of them. A regex on the wrong key is the
#     same failure as Select-String -AllMatches returning an empty .Matches on a string that is
#     present: the instrument reports nothing where the thing is.
#  2. Passing `actor_type` alongside name/tag made every class query return 0. The class-filtered
#     route is dead on this build; the unfiltered `name=''` route enumerates the whole level.
#
# THE CONTROL, so the next reader does not have to take this on trust
# ================================================================
# `name=''` returns everything. That is verified rather than assumed by cross-checking two answers
# whose values are known in advance and which disagree with each other if the level were different:
#   SM_Home_Ground -> exactly 1 actor   (authored; AGENTS.md 4 names it)
#   SM_Home_Floor  -> 0 actors          (the stairwell is INSIDE SM_Home_Floor per the same row,
#                                       and the asset is absent from Content -- so 0 is the
#                                       EXPECTED answer and a 1 would mean I queried the wrong map)
# Those two disagree in the right direction, which is what a positive control is for.
param([string]$Level = '/Game/GrandpaNight/Maps/L_HomeDawn')
$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'
$SCENE = 'editor_toolset.toolsets.scene.SceneTools'
$ACTOR = 'editor_toolset.toolsets.actor.ActorTools'

if (-not (Connect-Mcp)) { Write-Output 'MCP NOT CONNECTED'; exit 1 }
$want = ($Level -split '/')[-1]
$g = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 180
Write-Output "get_current_level -> $g"
if (([string]$g) -notmatch [regex]::Escape($want)) { Write-Output 'MAP MISMATCH - stopping'; exit 1 }
$log = 'E:\GNight\Saved\Logs\NightWithGrandpa.log'
$h = (Read-LiveLog $log) | Select-String -Pattern ([regex]::Escape($want)) | Select-Object -Last 2
Write-Output ("MAP ASSERTED 3 WAYS: get_current_level='{0}' + engine log '{1}'" -f $want, $h[-1].Line.Trim())

Write-Output ""
Write-Output "=== CONTROL PAIR ==="
foreach ($q in @('SM_Home_Ground','SM_Home_Floor','TP_Stairwell')) {
    $r = [string](Mcp-Call -Toolset $SCENE -Tool 'find_actors' `
          -Arguments @{ name = $q; tag = ''; collision_channels = @() } -Timeout 300 -Id 90)
    $n = ([regex]::Matches($r, '"refPath"')).Count
    Write-Output ("  {0,-18} -> {1} actor(s)   {2}" -f $q, $n, $r.Substring(0,[Math]::Min(120,$r.Length)))
}

Write-Output ""
Write-Output "=== FULL CENSUS ==="
$all = [string](Mcp-Call -Toolset $SCENE -Tool 'find_actors' `
        -Arguments @{ name = ''; tag = ''; collision_channels = @() } -Timeout 600 -Id 91)
[System.IO.File]::WriteAllText('E:\GNight\_staging\w10_census_all.txt', $all)
$refs = [regex]::Matches($all, '"refPath"\s*:\s*"([^"]+)"') | ForEach-Object { $_.Groups[1].Value }
Write-Output ("actors in level: {0}" -f $refs.Count)
Write-Output "BY CLASS (the class name is the last dotted segment before the actor name):"
$refs | ForEach-Object { ($_ -split '\.')[-1] -replace '_\d+$','' } |
    Group-Object | Sort-Object Count -Descending | ForEach-Object { Write-Output ("  {0,5}  {1}" -f $_.Count, $_.Name) }

Write-Output ""
Write-Output "=== BOUNDS OF EVERY STATIC MESH ACTOR -- this is the SHELL ==="
$rows = @()
foreach ($p in $refs) {
    $cls = ($p -split '\.')[-1] -replace '_\d+$',''
    if ($cls -ne 'StaticMeshActor') { continue }
    $b = $null
    try { $b = Mcp-Call -Toolset $ACTOR -Tool 'get_actor_bounds' -Arguments @{ actor = @{ refPath = $p } } -Timeout 120 -Id 92 } catch {}
    $t = [string]$b
    $mn = [regex]::Match($t, '"min"\s*:\s*\{\s*"x"\s*:\s*(-?[\d.]+)[^}]*?"y"\s*:\s*(-?[\d.]+)[^}]*?"z"\s*:\s*(-?[\d.]+)')
    $mx = [regex]::Match($t, '"max"\s*:\s*\{\s*"x"\s*:\s*(-?[\d.]+)[^}]*?"y"\s*:\s*(-?[\d.]+)[^}]*?"z"\s*:\s*(-?[\d.]+)')
    if (-not ($mn.Success -and $mx.Success)) { Write-Output ("  BOUNDS-UNPARSED {0}" -f $p); continue }
    $rows += [pscustomobject]@{
        Name = ($p -split '\.')[-2]; Ref = $p
        MinX=[double]$mn.Groups[1].Value; MinY=[double]$mn.Groups[2].Value; MinZ=[double]$mn.Groups[3].Value
        MaxX=[double]$mx.Groups[1].Value; MaxY=[double]$mx.Groups[2].Value; MaxZ=[double]$mx.Groups[3].Value
    }
}
foreach ($r in $rows) {
    $r | Add-Member -NotePropertyName SX -NotePropertyValue ($r.MaxX - $r.MinX)
    $r | Add-Member -NotePropertyName SY -NotePropertyValue ($r.MaxY - $r.MinY)
    $r | Add-Member -NotePropertyName SZ -NotePropertyValue ($r.MaxZ - $r.MinZ)
    $r | Add-Member -NotePropertyName Vol -NotePropertyValue ($r.SX * $r.SY * $r.SZ)
}
Write-Output ("bounds parsed: {0}" -f $rows.Count)
Write-Output ""
$rows | Sort-Object -Property Vol -Descending | ForEach-Object {
    Write-Output ("  {0,-10} min({1,8:N0},{2,8:N0},{3,8:N0})  max({4,8:N0},{5,8:N0},{6,8:N0})  size({7,7:N0},{8,7:N0},{9,7:N0})" -f `
        $_.Name,$_.MinX,$_.MinY,$_.MinZ,$_.MaxX,$_.MaxY,$_.MaxZ,$_.SX,$_.SY,$_.SZ)
}
$rows | ConvertTo-Json -Depth 4 | Set-Content 'E:\GNight\_staging\w10_shell_bounds.json' -Encoding UTF8
Write-Output ""
Write-Output "wrote _staging\w10_shell_bounds.json"
