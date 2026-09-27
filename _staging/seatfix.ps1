# seatfix.ps1 - prove and apply the mesh-seating fix.
#
# Bug: BP_Threat's CharacterMesh0 has RelativeLocation.Z = 0 while
# CollisionCylinder.CapsuleHalfHeight = 96. The skeletal mesh's origin is at its
# feet, so the feet land on the capsule CENTRE instead of its base: Grandpa floats
# 96 cm. Correct value is -CapsuleHalfHeight = -96.
#
# Captures the identical camera before and after so the drop is measurable.
. E:\GNight\_staging\unreal_mcp_lib.ps1

$SHOTS = 'E:\GNight\Research\shots'
$INST  = '/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0.CharacterMesh0'
$CDO   = '/Game/GN_Character/BP_Threat.Default__BP_Threat_C:CharacterMesh0'
$BP    = '/Game/GN_Character/BP_Threat'

# side-on camera, far enough to hold the whole capsule, centred on it
$CAM = @{
  location = @{ x = 0.0; y = 210.0; z = 380.0 }
  rotation = @{ pitch = -9.1; yaw = 270.0; roll = 0 }
  scale    = @{ x = 1; y = 1; z = 1 }
}
function Shoot([string]$p) {
  $raw = Invoke-UE 'EditorToolset.EditorAppToolset' 'CaptureViewport' `
    @{ captureTransform = $CAM; annotations = @{ gridSpacing=0; gridExtent=0; gridHeight=0; classFilter=$null } }
  $inner = ($raw | ConvertFrom-Json).returnValue
  if ($inner -is [string]) { $inner = $inner | ConvertFrom-Json }
  [IO.File]::WriteAllBytes($p, [Convert]::FromBase64String($inner.image.data))
}
function Get-RL([string]$ref) {
  $r = Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'get_properties' `
        @{ instance = @{ refPath = $ref }; properties = @('RelativeLocation') }
  if ($r -match '"returnValue":"(.*)"}\s*$') { return ($Matches[1] -replace '\\"','"') }
  return 'UNREADABLE'
}
function Set-RL([string]$ref,[double]$z) {
  $v = '{"RelativeLocation":{"x":0,"y":0,"z":' + $z.ToString([Globalization.CultureInfo]::InvariantCulture) + '}}'
  $r = Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'set_properties' `
        @{ instance = @{ refPath = $ref }; values = $v }
  Write-Output ("   set {0} -> {1}" -f $ref.Split(':')[-1], ($r -replace '\s+',' '))
}
function DiffPct($a,$b) {
  ((& pwsh -NoProfile -File E:\GNight\_staging\imgdiff.ps1 -A $a -B $b) | Select-String 'DiffPercent') -replace '[^0-9.]',''
}

$before = "$SHOTS\S1_seat_before.png"
$after  = "$SHOTS\S2_seat_after.png"

Write-Output ('instance RelativeLocation BEFORE : ' + (Get-RL $INST))
Write-Output ('CDO      RelativeLocation BEFORE : ' + (Get-RL $CDO))
Write-Output ''
Shoot $before
Write-Output 'captured before'

Set-RL $INST -96
Start-Sleep -Milliseconds 800
Write-Output ('instance RelativeLocation NOW    : ' + (Get-RL $INST))
Shoot $after
Write-Output 'captured after'
Write-Output ''
Write-Output ('imgdiff before vs after = ' + (DiffPct $before $after) + ' %   (same camera, only the 96 cm seat changed)')
