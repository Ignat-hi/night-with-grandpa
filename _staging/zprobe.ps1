# zprobe.ps1 - isolate whether mesh visibility depends on RelativeLocation.Z.
. E:\GNight\_staging\unreal_mcp_lib.ps1
$INST = '/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0.CharacterMesh0'
$ACT  = '/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0'
$CAM  = @{
  location = @{ x = 0.0; y = 210.0; z = 380.0 }
  rotation = @{ pitch = -9.1; yaw = 270.0; roll = 0 }
  scale    = @{ x = 1; y = 1; z = 1 }
}
function Set-Z([double]$z) {
  $v = '{"RelativeLocation":{"x":0,"y":0,"z":' + $z.ToString([Globalization.CultureInfo]::InvariantCulture) + '}}'
  $r = Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'set_properties' `
        @{ instance = @{ refPath = $INST }; values = $v }
  Start-Sleep -Milliseconds 700
  return ($r -replace '\s+',' ')
}
function Bounds {
  (Invoke-UE 'editor_toolset.toolsets.actor.ActorTools' 'get_actor_bounds' @{ actor = @{ refPath = $ACT } } | ConvertFrom-Json).returnValue
}
function Shoot([string]$p) {
  $raw = Invoke-UE 'EditorToolset.EditorAppToolset' 'CaptureViewport' `
    @{ captureTransform = $CAM; annotations = @{ gridSpacing=0; gridExtent=0; gridHeight=0; classFilter=$null } }
  $inner = ($raw | ConvertFrom-Json).returnValue
  if ($inner -is [string]) { $inner = $inner | ConvertFrom-Json }
  [IO.File]::WriteAllBytes($p, [Convert]::FromBase64String($inner.image.data))
}
function SubjectLuma([string]$p) {
  # mean luminance of the central band where the character sits - a crude
  # "is there a dark silhouette here" probe, independent of the orange floor
  $o = & pwsh -NoProfile -File E:\GNight\_staging\imgdiff.ps1 -A $p -B $p
  ($o | Select-String 'MeanLuma') -replace '[^0-9.]',''
}

$SHOTS='E:\GNight\Research\shots'
foreach ($z in @(0, -96, -48)) {
  $r = Set-Z $z
  $b = Bounds
  $f = "$SHOTS\U_z$($z.ToString().Replace('-','m')).png"
  Shoot $f
  Write-Output ("Z={0,5}  set->{1}  boundsZ={2:N2}..{3:N2}  meanLuma={4}  -> {5}" -f `
     $z, $r, $b.min.z, $b.max.z, (SubjectLuma $f), (Split-Path $f -Leaf))
}

Write-Output ''
Write-Output '=== ground actor transform ==='
$g = (Invoke-UE 'editor_toolset.toolsets.scene.SceneTools' 'find_actors' @{ name='SM_GROUND'; tag=''; collision_channels=@() } | ConvertFrom-Json).returnValue
foreach ($a in $g) {
  $t = (Invoke-UE 'editor_toolset.toolsets.actor.ActorTools' 'get_actor_transform' @{ actor = @{ refPath = $a.refPath } } | ConvertFrom-Json).returnValue
  Write-Output ("   {0}  loc=({1:N1},{2:N1},{3:N1})" -f $a.refPath, $t.location.x,$t.location.y,$t.location.z)
  $gb = (Invoke-UE 'editor_toolset.toolsets.actor.ActorTools' 'get_actor_bounds' @{ actor = @{ refPath = $a.refPath } } | ConvertFrom-Json).returnValue
  Write-Output ("      boundsZ={0:N2}..{1:N2}" -f $gb.min.z, $gb.max.z)
}
