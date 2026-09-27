# meshbounds2.ps1 - exact SkeletalMeshComponent world AABB.
# Hide every other bounds-bearing component, so the actor bound IS the mesh.
# Transient PIE instance only; nothing is saved.
. E:\GNight\_staging\unreal_mcp_lib.ps1

$BASE = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0'
function Get-B { (Invoke-UE 'editor_toolset.toolsets.actor.ActorTools' 'get_actor_bounds' @{ actor = @{ refPath = $BASE } } | ConvertFrom-Json).returnValue }
function Set-Bool([string]$comp,[string]$prop,[bool]$v) {
  Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'set_properties' `
    @{ instance = @{ refPath = "$BASE.$comp" }; values = ('{"' + $prop + '":' + $v.ToString().ToLower() + '}') } | Out-Null
}
function Fmt($b,$l) {
  Write-Output ("{0,-34} min=({1,9:N2},{2,8:N2},{3,8:N2}) max=({4,9:N2},{5,8:N2},{6,8:N2}) size=({7,7:N2},{8,6:N2},{9,6:N2})" -f `
    $l,$b.min.x,$b.min.y,$b.min.z,$b.max.x,$b.max.y,$b.max.z,($b.max.x-$b.min.x),($b.max.y-$b.min.y),($b.max.z-$b.min.z))
}

Invoke-UE 'EditorToolset.EditorAppToolset' 'StartPIE' `
  @{ options=@{ bSimulate=$false; playMode='PlayMode_InViewPort'; warmupSeconds=3 } } | Out-Null
Start-Sleep -Seconds 3

$tf = (Invoke-UE 'editor_toolset.toolsets.actor.ActorTools' 'get_actor_transform' @{ actor=@{refPath=$BASE} } | ConvertFrom-Json).returnValue
Write-Output ('actor loc=({0:N2},{1:N2},{2:N2}) yaw={3:N2}' -f $tf.location.x,$tf.location.y,$tf.location.z,$tf.rotation.yaw)
Write-Output ''

Fmt (Get-B) 'all components'

# knock out every other bounds contributor
Set-Bool 'CharacterMesh0'   'bVisible' $false
Set-Bool 'CollisionCylinder' 'bHiddenInGame' $true
Set-Bool 'CharMoveComp'      'bVisible' $false
Start-Sleep -Milliseconds 700
$only = Get-B
Fmt $only 'mesh only'

Write-Output ''
Write-Output '--- restore ---'
Set-Bool 'CharacterMesh0'   'bVisible' $true
Set-Bool 'CollisionCylinder' 'bHiddenInGame' $false
Set-Bool 'CharMoveComp'      'bVisible' $true
Start-Sleep -Milliseconds 500
Fmt (Get-B) 'restored'

Write-Output ''
if ($only.isValid) {
  $ox = ($only.min.x + $only.max.x)/2; $oy = ($only.min.y + $only.max.y)/2; $oz = ($only.min.z + $only.max.z)/2
  Write-Output ('MESH WORLD BOUNDS  Origin=({0:N2},{1:N2},{2:N2})  BoxExtent=({3:N2},{4:N2},{5:N2})' -f `
     $ox,$oy,$oz, ($only.max.x-$only.min.x)/2, ($only.max.y-$only.min.y)/2, ($only.max.z-$only.min.z)/2)
  Write-Output ('MESH HEIGHT = {0:N2} cm   (expected ~189 cm)' -f ($only.max.z-$only.min.z))
  Write-Output ('actor origin Z = {0:N2}  -> mesh spans {1:N2}..{2:N2} relative to actor origin' -f `
     $tf.location.z, ($only.min.z-$tf.location.z), ($only.max.z-$tf.location.z))
} else { Write-Output 'isValid=false - actor had no bounds left, so the mesh contributed nothing' }

Invoke-UE 'EditorToolset.EditorAppToolset' 'StopPIE' @{} | Out-Null
Write-Output ''
Write-Output 'PIE stopped, all properties restored, nothing saved'
