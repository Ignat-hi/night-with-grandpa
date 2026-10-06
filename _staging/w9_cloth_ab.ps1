# W9 JOB 2 render gate: the A/B that actually answers the question.
#
# WHY AN A/B AND NOT A SINGLE FRAME
# Six single frames (settled_*.png) all show the figure, but none can distinguish "the cloth
# garment is drawing" from "that surface is the character's own body geometry". Only a
# difference against the SAME view with the binding absent can.
#
# The control is produced by `git checkout`-ing GN_Grandpa_v43.uasset, which restores the
# committed, UNBOUND bytes (the bind is mine and is the only thing that changed that file this
# wave -- `git status --porcelain` shows it as the single modified Content/GN_Character asset
# besides antag_eye_mask_4k, which was already dirty before this wave).
#
# The poses, the light and the settle are IDENTICAL between the two passes, so any pixel
# difference is attributable to the binding and nothing else.
#
# ⛔ CAVEAT THIS A/B CANNOT REMOVE, stated up front because it is the reason a single frame was
# never going to settle it: CaptureViewport renders the LEVEL EDITING viewport, where no
# UClothingAssetInteractor / cloth component is ticking. If the garment needs its component
# driven to draw, BOTH passes would show nothing and the A/B would read "no difference" --
# which would mean the INSTRUMENT is blind, not that the cloak is absent. So the verdict below
# distinguishes "cloak draws in the editor viewport" from "the editor viewport cannot show
# cloth", and only the first is a claim about the product.

param(
  [string]$ShotDir = 'E:\GNight\Research\evidence\cloth_w9',
  [string]$Label   = 'UNBOUND'
)
$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'
$SCENE = 'editor_toolset.toolsets.scene.SceneTools'
$APP   = 'EditorToolset.EditorAppToolset'
$ACTOR = 'editor_toolset.toolsets.actor.ActorTools'
$OBJ   = 'editor_toolset.toolsets.object.ObjectTools'

$ANNOTATIONS = @{
  gridSpacing = 100; gridExtent = 0; gridHeight = 0; maxLabelDistance = 0
  classFilter = @{ refPath = '/Script/Engine.StaticMeshActor' }
  maxLabels   = 0
}
function Save-Shot($Path, $Loc, $Yaw, $Pitch) {
  $xf = @{ location = @{ x = $Loc[0]; y = $Loc[1]; z = $Loc[2] }
          rotation = @{ pitch = $Pitch; yaw = $Yaw; roll = 0.0 }
          scale    = @{ x = 1.0; y = 1.0; z = 1.0 } }
  $raw = $null
  try { $raw = Mcp-Call -Toolset $APP -Tool 'CaptureViewport' `
          -Arguments @{ captureTransform = $xf; annotations = $ANNOTATIONS; bShowUI = $false } -Timeout 180 } catch {}
  if (-not $raw) { return 'empty' }
  $data = $null; $v = $null
  try { $v = ([string]$raw).Trim() | ConvertFrom-Json } catch {}
  if ($v) { if ($v.PSObject.Properties.Name -contains 'returnValue') { $v = $v.returnValue }
            if ($v -and $v.PSObject.Properties.Name -contains 'image' -and $v.image) { $data = $v.image.data } }
  if (-not $data) {
    $m = [regex]::Matches([string]$raw, '"data"\s*:\s*"([A-Za-z0-9+/=]+)"') | Sort-Object { $_.Groups[1].Value.Length } -Descending
    if ($m.Count) { $data = $m[0].Groups[1].Value }
  }
  if (-not $data) { return 'no data' }
  try { [System.IO.File]::WriteAllBytes($Path, [Convert]::FromBase64String($data)) } catch { return 'decode' }
  return $null
}
function Set-CompProp($Ref, $Name, $Val) {
  $vals = @{ $Name = $Val } | ConvertTo-Json -Compress
  Mcp-Call -Toolset $OBJ -Tool 'set_properties' -Arguments @{ instance = @{ refPath = $Ref }; values = $vals } -Timeout 180 | Out-Null
}
if (-not (Connect-Mcp)) { Write-Output 'MCP NOT CONNECTED'; exit 1 }
Mcp-Call -Toolset $SCENE -Tool 'load_level' -Arguments @{ level_path = '/Game/GrandpaNight/Maps/L_ParkNight' } -Timeout 300 | Out-Null
Start-Sleep -Seconds 6

$Z = 260.0
$r = Mcp-Call -Toolset $SCENE -Tool 'add_to_scene_from_class' -Arguments @{
      actor_type = @{ refPath = '/Game/GN_Character/BP_Threat.BP_Threat_C' }
      name = "W9_$Label"
      xform = @{ location = @{ x = -2500.0; y = 1500.0; z = $Z }
                 rotation = @{ pitch = 0.0; yaw = 0.0; roll = 0.0 }
                 scale    = @{ x = 1.0; y = 1.0; z = 1.0 } }
      snap_to_ground = $false } -Timeout 240
$subj = ([regex]::Match("$r", '"refPath"\s*:\s*"([^"]+)"')).Groups[1].Value
Write-Output "subject($Label): $subj"
$b = Mcp-Call -Toolset $ACTOR -Tool 'get_actor_bounds' -Arguments @{ actor = @{ refPath = $subj } } -Timeout 180
$mnx = [double]([regex]::Match("$b", '"min"\s*:\s*\{\s*"x"\s*:\s*(-?[\d.]+)').Groups[1].Value)
$mxx = [double]([regex]::Match("$b", '"max"\s*:\s*\{\s*"x"\s*:\s*(-?[\d.]+)').Groups[1].Value)
$mny = [double]([regex]::Match("$b", '"min"\s*:\s*\{[^}]*?"y"\s*:\s*(-?[\d.]+)').Groups[1].Value)
$mxy = [double]([regex]::Match("$b", '"max"\s*:\s*\{[^}]*?"y"\s*:\s*(-?[\d.]+)').Groups[1].Value)
$mnz = [double]([regex]::Match("$b", '"min"\s*:\s*\{[^}]*?"x"\s*:\s*[^,]+,[^}]*?"y"\s*:\s*[^,]+,\s*"z"\s*:\s*(-?[\d.]+)').Groups[1].Value)
$mxz = [double]([regex]::Match("$b", '"max"\s*:\s*\{[^}]*?"x"\s*:\s*[^,]+,[^}]*?"y"\s*:\s*[^,]+,\s*"z"\s*:\s*(-?[\d.]+)').Groups[1].Value)
$cx = ($mnx + $mxx)/2; $cy = ($mny + $mxy)/2; $cz = ($mnz + $mxz)/2
Write-Output ("bounds($Label) centre x={0} y={1} z={2}" -f $cx, $cy, $cz)
Write-Output "bounds size: {0:N1} x {1:N1} x {2:N1} cm" -f ($mxx-$mnx), ($mxy-$mny), ($mxz-$mnz)

$l = Mcp-Call -Toolset $SCENE -Tool 'add_to_scene_from_class' -Arguments @{
      actor_type = @{ refPath = '/Script/Engine.PointLight' }
      name = "W9_L$Label"
      xform = @{ location = @{ x = ($cx + 260); y = ($cy - 260); z = ($cz + 200) }
                 rotation = @{ pitch = -38.0; yaw = 135.0; roll = 0.0 }
                 scale    = @{ x = 1.0; y = 1.0; z = 1.0 } }
      snap_to_ground = $false } -Timeout 240
$lref = ([regex]::Match("$l", '"refPath"\s*:\s*"([^"]+)"')).Groups[1].Value
Set-CompProp "$lref.LightComponent0" 'intensity' 20000.0
Set-CompProp "$lref.LightComponent0" 'temperature' 5000.0
Start-Sleep -Seconds 12

if (-not (Test-Path -LiteralPath $ShotDir)) { New-Item -ItemType Directory -Path $ShotDir | Out-Null }
$POSES = @(
  @{ n = 'T1_front';  d = @(0,   -210, 10) }
  @{ n = 'T2_3q';     d = @(150, -150, 10) }
  @{ n = 'T3_side';   d = @(210, 0,   10) }
  @{ n = 'T4_back';   d = @(0,    210, 10) }
  @{ n = 'T6_torso';  d = @(0,   -150, 70) }
)
foreach ($p in $POSES) {
  $dx = $p.d[0]; $dy = $p.d[1]; $dz = $p.d[2]
  $loc = @(($cx + $dx), ($cy + $dy), ($cz + $dz))
  $yaw = [Math]::Atan2(-$dy, -$dx) * 180.0/[Math]::Pi
  $pitch = -[Math]::Atan2($dz, [Math]::Sqrt($dx*$dx+$dy*$dy)) * 180.0/[Math]::Pi
  $final = $null
  for ($i = 0; $i -lt 10; $i++) {
    $tmp = Join-Path $ShotDir ("w9ab_tmp_{0}.png" -f $p.n)
    $e = Save-Shot $tmp $loc $yaw $pitch
    if ($e) { Write-Output "  $($p.n) FAILED: $e"; break }
    Start-Sleep -Seconds 2
    $final = $tmp
  }
  if ($final) {
    $out = Join-Path $ShotDir ("ab_{0}_{1}.png" -f $p.n, $Label)
    Move-Item $final $out -Force
    Write-Output ("  {0,-10} {1} bytes -> {2}" -f $p.n, (Get-Item $out).Length, (Split-Path -Leaf $out))
  }
}
Write-Output "done($Label)"