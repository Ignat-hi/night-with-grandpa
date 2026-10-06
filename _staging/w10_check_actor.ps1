$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'
$SCENE = 'editor_toolset.toolsets.scene.SceneTools'
$ACTOR = 'editor_toolset.toolsets.actor.ActorTools'
if (-not (Connect-Mcp)) { Write-Output 'MCP NOT CONNECTED'; exit 1 }

$g = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 180
Write-Output "level: $g"

# find the spawned actor
$all = [string](Mcp-Call -Toolset $SCENE -Tool 'find_actors' -Arguments @{ name='W10_ClothCtrl*'; tag=''; collision_channels=@() } -Timeout 300)
$refs = [regex]::Matches($all, '"refPath"\s*:\s*"([^"]+)"') | ForEach-Object { $_.Groups[1].Value }
Write-Output ("actors matching W10_ClothCtrl*: {0}" -f $refs.Count)
foreach ($p in $refs) {
    Write-Output "  $p"
    $t = Mcp-Call -Toolset $ACTOR -Tool 'get_actor_transform' -Arguments @{ actor = @{ refPath = $p } } -Timeout 180 -Id 55
    Write-Output "    get_actor_transform -> $t"
    $b = Mcp-Call -Toolset $ACTOR -Tool 'get_actor_bounds' -Arguments @{ actor = @{ refPath = $p } } -Timeout 180 -Id 56
    Write-Output "    get_actor_bounds    -> $b"
}

Write-Output ""
Write-Output "=== the set_actor_transform SCHEMA, read from the error ==="
$e = Mcp-Call -Toolset $ACTOR -Tool 'set_actor_transform' -Arguments @{} -Timeout 120 -Id 57
Write-Output ([string]$e)
