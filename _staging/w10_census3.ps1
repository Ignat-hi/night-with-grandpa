# w10_census3.ps1 -- census L_HomeDawn, with a POSITIVE CONTROL on the filter itself.
#
# WHY THIS FILE EXISTS: w10_census2.ps1 returned 0 actors for ALL SEVENTEEN classes. That is not a
# census result, it is the project's trap 6 wearing a census's clothes: `find_actors` was called
# with `name = ''`, and "matches nothing" and "nothing is there" are the same sentence. The level
# demonstrably has actors -- w7_scout/ holds nine renders of its furniture, and the AGENTS.md
# section 4 row for L_HomeDawn names SM_Home_Ground, TP_Stairwell and HZ_H2_Corridor as authored.
#
# So the filter itself needs a control before any count from it means anything:
#   POSITIVE CONTROL  -- a query whose answer is known in advance. `SM_Home*` MUST return >= 1,
#                        because SM_Home_Floor / SM_Home_Ground are authored and committed. If the
#                        control returns 0 the instrument is broken and every other number in
#                        this file is void.
#   EMPTY-STRING ARM  -- kept, and reported, precisely because it is the arm that returned 0 last
#                        time. Publishing the contrast is how the instrument earns the reader's
#                        trust for the numbers that do mean something.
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
Write-Output "map asserted: $want   (editor world name)"
$log = 'E:\GNight\Saved\Logs\NightWithGrandpa.log'
if (Test-Path $log) {
    $l = Read-LiveLog $log
    $h = $l | Select-String -Pattern ([regex]::Escape($want)) | Select-Object -Last 3
    Write-Output "engine log copy lines (independent channel 3):"
    $h | ForEach-Object { Write-Output ("  {0}: {1}" -f $_.LineNumber, $_.Line.Trim()) }
}
Start-Sleep -Seconds 3

function Find-Actors($name, $type) {
    $a = @{ name = $name; tag = ''; collision_channels = @() }
    if ($type) { $a['actor_type'] = @{ refPath = $type } }
    try { return [string](Mcp-Call -Toolset $SCENE -Tool 'find_actors' -Arguments $a -Timeout 300 -Id 90) }
    catch { return "EXC " + $_.Exception.Message }
}

Write-Output ""
Write-Output "=== ARM A: the empty-name filter that returned 0 last time ==="
$a = Find-Actors '' $null
Write-Output ("  name=''            -> len {0}" -f $a.Length)
Write-Output ("  paths matched      -> {0}" -f ([regex]::Matches($a, '"path"\s*:')).Count)

Write-Output ""
Write-Output "=== ARM B: POSITIVE CONTROL, a pattern whose answer is known ==="
$ctl = Find-Actors 'SM_Home*' $null
$nCtl = ([regex]::Matches($ctl, '"path"\s*:')).Count
Write-Output ("  name='SM_Home*'    -> len {0}, paths {1}" -f $ctl.Length, $nCtl)
[System.IO.File]::WriteAllText('E:\GNight\_staging\w10_ctrl_smhome.txt', $ctl)
$ctlNames = [regex]::Matches($ctl, '"name"\s*:\s*"([^"]+)"') | ForEach-Object { $_.Groups[1].Value }
Write-Output ("  names: " + ($ctlNames -join ', '))

Write-Output ""
Write-Output "=== ARM C: wildcard census ==="
foreach ($pat in @('*','SM_*','TP_*','HZ_*','BP_*','GN_*','*_*')) {
    $c = Find-Actors $pat $null
    $n = ([regex]::Matches($c, '"path"\s*:')).Count
    Write-Output ("  name='{0,-8}'  -> paths {1}" -f $pat, $n)
    if ($pat -eq '*') {
        [System.IO.File]::WriteAllText('E:\GNight\_staging\w10_census_star.txt', $c)
        $cn = [regex]::Matches($c, '"name"\s*:\s*"([^"]+)"') | ForEach-Object { $_.Groups[1].Value }
        $cc = [regex]::Matches($c, '"class"\s*:\s*"([^"]+)"') | ForEach-Object { $_.Groups[1].Value }
        Write-Output ("     distinct names: {0}" -f ($cn | Sort-Object -Unique).Count)
        Write-Output "     BY CLASS:"
        $cc | Group-Object | Sort-Object Count -Descending | ForEach-Object { Write-Output ("       {0,5}  {1}" -f $_.Count, $_.Name) }
    }
}

Write-Output ""
Write-Output "VERDICT: positive control returned $nCtl paths."
if ($nCtl -eq 0) { Write-Output '  INSTRUMENT BROKEN - the label filter matches nothing. Stopping; no count below is trustworthy.'; exit 1 }
Write-Output '  instrument live.'
