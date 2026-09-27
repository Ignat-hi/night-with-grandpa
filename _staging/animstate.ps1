# animstate.ps1 - sample the PIE SkeletalMeshComponent's animation state over time.
# Uses the nested `animationData.*` paths documented in animfix/CURRENT_BP_STATE.md
# (the flat animToPlay / bPlaying are not readable UPROPERTYs).
. E:\GNight\_staging\unreal_mcp_lib.ps1

$COMP = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0.CharacterMesh0'
$ACT  = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0'

Invoke-UE 'EditorToolset.EditorAppToolset' 'StartPIE' `
  @{ options = @{ bSimulate = $false; playMode = 'PlayMode_InViewPort'; warmupSeconds = 3 } } | Out-Null
Start-Sleep -Seconds 3

$props = @('AnimationMode','animationData.animToPlay','animationData.bSavedLooping',
           'animationData.bSavedPlaying','PlayRate','bPauseAnims','bVisible')

for ($i = 0; $i -lt 10; $i++) {
  $t0 = Get-Date
  $r  = Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'get_properties' `
         @{ instance = @{ refPath = $COMP }; properties = $props }
  $p  = ($r | ConvertFrom-Json).returnValue
  $tr = (Invoke-UE 'editor_toolset.toolsets.actor.ActorTools' 'get_actor_transform' `
         @{ actor = @{ refPath = $ACT } } | ConvertFrom-Json).returnValue
  $anim = $p.'animationData.animToPlay'
  $animName = if ($anim) { ($anim.refPath -split '\.')[-1] } else { '<none>' }
  '{0,2}  mode={1,-20} anim={2,-34} loop={3,-6} savedPlaying={4,-6} rate={5,-5} | x={6,8:N1} y={7,8:N1} yaw={8,7:N2}' -f `
    $i, $p.AnimationMode, $animName, $p.'animationData.bSavedLooping', `
    $p.'animationData.bSavedPlaying', $p.PlayRate, `
    $tr.location.x, $tr.location.y, $tr.rotation.yaw
  Start-Sleep -Milliseconds 900
}

Invoke-UE 'EditorToolset.EditorAppToolset' 'StopPIE' @{} | Out-Null
Write-Output 'PIE stopped'
