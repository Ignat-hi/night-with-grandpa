# animprobe.ps1 - read the PIE component's animation state, one property at a time,
# so an unreadable name degrades to a single reported line instead of killing the batch.
. E:\GNight\_staging\unreal_mcp_lib.ps1

$COMP = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0.CharacterMesh0'
$ACT  = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0'

Invoke-UE 'EditorToolset.EditorAppToolset' 'StartPIE' `
  @{ options = @{ bSimulate = $false; playMode = 'PlayMode_InViewPort'; warmupSeconds = 3 } } | Out-Null
Start-Sleep -Seconds 3

function Probe([string]$name) {
  $r = Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'get_properties' `
        @{ instance = @{ refPath = $COMP }; properties = @($name) }
  if ($r -match '"returnValue":"(.*)"}\s*$') {
    $v = $Matches[1] -replace '\\"','"' -replace '\\\\','\'
    return $v
  }
  return "UNREADABLE: " + ($r -replace '\s+',' ')
}

foreach ($i in 1..6) {
  $tr = (Invoke-UE 'editor_toolset.toolsets.actor.ActorTools' 'get_actor_transform' `
        @{ actor = @{ refPath = $ACT } } | ConvertFrom-Json).returnValue
  "--- sample $i  pos=({0:N1},{1:N1},{2:N1}) yaw={3:N2} ---" -f `
      $tr.location.x, $tr.location.y, $tr.location.z, $tr.rotation.yaw
  "    AnimationMode                 = " + (Probe 'AnimationMode')
  "    animationData.animToPlay      = " + (Probe 'animationData.animToPlay')
  "    animationData.bSavedLooping   = " + (Probe 'animationData.bSavedLooping')
  "    animationData.bSavedPlaying   = " + (Probe 'animationData.bSavedPlaying')
  "    animationData.bSavedStartTime = " + (Probe 'animationData.bSavedStartTime')
  "    PlayRate                      = " + (Probe 'PlayRate')
  Start-Sleep -Milliseconds 700
}

Invoke-UE 'EditorToolset.EditorAppToolset' 'StopPIE' @{} | Out-Null
Write-Output 'PIE stopped'
