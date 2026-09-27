# finalize.ps1 - put the seat fix back to -96, save, and take the proof frames.
. E:\GNight\_staging\unreal_mcp_lib.ps1
$INST = '/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0.CharacterMesh0'
$CDO  = '/Game/GN_Character/BP_Threat.Default__BP_Threat_C:CharacterMesh0'
$ACT  = '/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0'
$SHOTS= 'E:\GNight\Research\shots'

function Get-RL([string]$ref) {
  $r = Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'get_properties' `
        @{ instance = @{ refPath = $ref }; properties = @('RelativeLocation') }
  if ($r -match '"returnValue":"(.*)"}\s*$') { return ($Matches[1] -replace '\\"','"') }
  return 'UNREADABLE'
}
function Set-RL([string]$ref,[double]$z) {
  $v = '{"RelativeLocation":{"x":0,"y":0,"z":' + $z.ToString([Globalization.CultureInfo]::InvariantCulture) + '}}'
  Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'set_properties' `
    @{ instance = @{ refPath = $ref }; values = $v } | Out-Null
  Start-Sleep -Milliseconds 600
}
function Shoot([string]$p, $cam) {
  $raw = Invoke-UE 'EditorToolset.EditorAppToolset' 'CaptureViewport' `
    @{ captureTransform = $cam; annotations = @{ gridSpacing=0; gridExtent=0; gridHeight=0; classFilter=$null } }
  $inner = ($raw | ConvertFrom-Json).returnValue
  if ($inner -is [string]) { $inner = $inner | ConvertFrom-Json }
  [IO.File]::WriteAllBytes($p, [Convert]::FromBase64String($inner.image.data))
}

Write-Output ('instance before : ' + (Get-RL $INST))
Write-Output ('CDO      before : ' + (Get-RL $CDO))
Set-RL $INST -96
Set-RL $CDO  -96
Write-Output ('instance after  : ' + (Get-RL $INST))
Write-Output ('CDO      after  : ' + (Get-RL $CDO))

Write-Output ''
Write-Output 'save_assets:'
$s = Invoke-UE 'editor_toolset.toolsets.asset.AssetTools' 'save_assets' `
      @{ asset_paths = @('/Game/GN_Character/BP_Threat','/Game/GrandpaNight/Maps/L_ParkNight') }
Write-Output ('   ' + ($s -replace '\s+',' '))
Start-Sleep -Seconds 5

Write-Output ''
Write-Output 'is_dirty after save:'
foreach ($a in @('/Game/GN_Character/BP_Threat','/Game/GrandpaNight/Maps/L_ParkNight')) {
  $d = Invoke-UE 'editor_toolset.toolsets.asset.AssetTools' 'is_dirty' @{ asset_path = $a }
  Write-Output ("   {0,-42} {1}" -f $a, ($d -replace '\s+',' '))
}

Write-Output ''
$b = (Invoke-UE 'editor_toolset.toolsets.actor.ActorTools' 'get_actor_bounds' @{ actor=@{refPath=$ACT} } | ConvertFrom-Json).returnValue
Write-Output ("actor bounds Z = {0:N2} .. {1:N2}   (capsule is 250..442, half-height 96)" -f $b.min.z, $b.max.z)

# proof frames: side and three-quarter, sized to ~65-75% frame height
$side = @{ location=@{x=0.0;y=130.0;z=364.0};   rotation=@{pitch=-6.6;yaw=270.0;roll=0}; scale=@{x=1;y=1;z=1} }
$tq   = @{ location=@{x=-92.0;y=-92.0;z=364.0}; rotation=@{pitch=-6.6;yaw=45.0;roll=0};  scale=@{x=1;y=1;z=1} }
Shoot "$SHOTS\V1_PROOF_side.png"       $side
Shoot "$SHOTS\V2_PROOF_side_repeat.png" $side
Shoot "$SHOTS\V3_PROOF_threeq.png"     $tq
Write-Output ''
Write-Output 'captured V1/V2/V3'
