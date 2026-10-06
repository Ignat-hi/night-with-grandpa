$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'
if (-not (Connect-Mcp)) { Write-Output 'MCP NOT CONNECTED'; exit 1 }

Write-Output "=== find_actors full schema (call with empty object, read the error) ==="
try { Mcp-Call -Toolset 'editor_toolset.toolsets.scene.SceneTools' -Tool 'find_actors' -Arguments @{} -Timeout 120 | Out-Null }
catch { Write-Output ("EXC: " + $_.Exception.Message) }
$r = Mcp-Call -Toolset 'editor_toolset.toolsets.scene.SceneTools' -Tool 'find_actors' -Arguments @{} -Timeout 120 -Id 5
[System.IO.File]::WriteAllText('E:\GNight\_staging\w10_findactors_schema.txt', [string]$r)
Write-Output ([string]$r)

Write-Output ""
Write-Output "=== get_actor_bounds schema ==="
$r2 = Mcp-Call -Toolset 'editor_toolset.toolsets.actor.ActorTools' -Tool 'get_actor_bounds' -Arguments @{} -Timeout 120 -Id 6
Write-Output ([string]$r2)

Write-Output ""
Write-Output "=== find_actors with an empty-string name (does it mean 'no filter'?) ==="
$r3 = Mcp-Call -Toolset 'editor_toolset.toolsets.scene.SceneTools' -Tool 'find_actors' -Arguments @{ name = '' } -Timeout 300 -Id 7
$s3 = [string]$r3
Write-Output ("len=" + $s3.Length)
[System.IO.File]::WriteAllText('E:\GNight\_staging\w10_findactors_all.txt', $s3)
Write-Output ($s3.Substring(0, [Math]::Min(1200, $s3.Length)))
