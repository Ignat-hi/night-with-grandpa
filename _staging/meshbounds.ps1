# meshbounds.ps1 - isolate the SkeletalMeshComponent's own world bounds.
#
# `Bounds` is not a reflected UPROPERTY on USceneComponent, so get_properties cannot
# read it. Instead: take the actor's union bounds, hide the mesh (bVisible=false),
# take them again, and the difference is exactly the mesh's contribution.
# Done on a PIE instance so the placed level actor is never dirtied.
. E:\GNight\_staging\unreal_mcp_lib.ps1

$COMP = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0.CharacterMesh0'
$ACT  = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0'

function Get-B { (Invoke-UE 'editor_toolset.toolsets.actor.ActorTools' 'get_actor_bounds' @{ actor = @{ refPath = $ACT } } | ConvertFrom-Json).returnValue }
function Get-Tf { (Invoke-UE 'editor_toolset.toolsets.actor.ActorTools' 'get_actor_transform' @{ actor = @{ refPath = $ACT } } | ConvertFrom-Json).returnValue }
function Set-Vis([bool]$v) {
  Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'set_properties' `
    @{ instance = @{ refPath = $COMP }; values = ('{"bVisible":' + $v.ToString().ToLower() + '}') } | Out-Null
}
function Fmt($b, $label) {
  Write-Output ("{0,-26} min=({1,9:N2},{2,9:N2},{3,9:N2})  max=({4,9:N2},{5,9:N2},{6,9:N2})  size=({7,8:N2},{8,8:N2},{9,8:N2})" -f `
    $label, $b.min.x,$b.min.y,$b.min.z, $b.max.x,$b.max.y,$b.max.z, `
    ($b.max.x-$b.min.x), ($b.max.y-$b.min.y), ($b.max.z-$b.min.z))
}

Invoke-UE 'EditorToolset.EditorAppToolset' 'StartPIE' `
  @{ options = @{ bSimulate=$false; playMode='PlayMode_InViewPort'; warmupSeconds=3 } } | Out-Null
Start-Sleep -Seconds 3

# hold still so the numbers are comparable
$last=''; $run=0
for ($i=0; $i -lt 60; $i++) {
  $t = Get-Tf; $k = '{0:F2}' -f $t.location.x
  if ($k -eq $last) { $run++ } else { $run=0 }
  $last=$k
  if ($run -ge 3) { break }
  Start-Sleep -Milliseconds 300
}
$tf = Get-Tf
Write-Output ('actor loc = ({0:N2},{1:N2},{2:N2})  yaw={3:N2}' -f $tf.location.x,$tf.location.y,$tf.location.z,$tf.rotation.yaw)
Write-Output ''

$A = Get-B
Fmt $A 'A: mesh VISIBLE'

Set-Vis $false
Start-Sleep -Milliseconds 400
$B = Get-B
Fmt $B 'B: mesh HIDDEN'

Set-Vis $true
Start-Sleep -Milliseconds 400
$C = Get-B
Fmt $C 'A2: mesh VISIBLE again'

Write-Output ''
Write-Output '--- mesh contribution = the part of A that lies outside B ---'
foreach ($ax in 'x','y','z') {
  $lo = if ($A."min".$ax -lt $B."min".$ax) { $A."min".$ax } else { $B."min".$ax }
  $hi = if ($A."max".$ax -gt $B."max".$ax) { $A."max".$ax } else { $B."max".$ax }
  Write-Output ("   {0}: {1,9:N2} .. {2,9:N2}   extent {3,8:N2} cm" -f $ax.ToUpper(), $lo, $hi, ($hi-$lo))
}
Write-Output ''
Write-Output '--- per-axis overshoot of mesh over non-mesh bounds ---'
foreach ($ax in 'x','y','z') {
  $dn = $B."min".$ax - $A."min".$ax
  $up = $A."max".$ax - $B."max".$ax
  Write-Output ("   {0}: mesh reaches {1,8:N2} cm below / {2,8:N2} cm above the non-mesh bounds" -f $ax.ToUpper(), $dn, $up)
}

Invoke-UE 'EditorToolset.EditorAppToolset' 'StopPIE' @{} | Out-Null
Write-Output ''
Write-Output 'PIE stopped (bVisible restored to true; nothing saved)'
