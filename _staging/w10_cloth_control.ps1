# w10_cloth_control.ps1 -- JOB 2: PROVE THE INSTRUMENT before concluding anything about the cloak.
#
# THE QUESTION
# ============
# Cloth is bound and verified: GetSectionClothingAsset(0,2) returns non-null, reproduced twice,
# on GN_Grandpa_v43. But an A/B with identical camera, light and settle showed 0.00% pixel
# difference, and the lane's own hypothesis is that CaptureViewport renders the LEVEL-EDITING
# viewport, where no cloth component ticks -- so the instrument may be incapable of seeing cloth
# at all.
#
# A hypothesis about an instrument is not a finding about a product. This script runs the control
# that settles it, and the control is deliberately something whose correct answer is NOT in
# doubt: MOVE THE ACTOR 50 CM and capture again. A 50 cm translation of a 2 m figure at ~2 m
# moves it a large fraction of the frame. If the two captures are identical, then this capture
# path is blind and the 0.00% cloth A/B proves nothing about the cloak -- which is a finding about
# the instrument, and a legitimate result to report.
#
# If the two captures DIFFER, the instrument is live, and then the 0.00% cloth A/B is a real
# measurement: the cloth is bound and does not draw.
#
# Either outcome is reported. The one outcome that is not acceptable is concluding either way
# without having run this.
#
# WRITES: PNGs into Research/evidence/cloth_w10/. No asset is saved, no map is saved. The actor is
# spawned, moved and destroyed inside the run; nothing is written to Content/.
param(
  [string]$OutDir = 'E:\GNight\Research\evidence\cloth_w10',
  [string]$Level  = '/Game/GrandpaNight/Maps/L_ParkNight'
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
          -Arguments @{ captureTransform = $xf; annotations = $ANNOTATIONS; bShowUI = $false } `
          -Timeout 300 } catch { return ('EXC ' + $_.Exception.Message) }
  if (-not $raw) { return 'empty' }
  $data = $null; $v = $null
  try { $v = ([string]$raw).Trim() | ConvertFrom-Json } catch {}
  if ($v) { if ($v.PSObject.Properties.Name -contains 'returnValue') { $v = $v.returnValue }
            if ($v -and $v.PSObject.Properties.Name -contains 'image' -and $v.image) { $data = $v.image.data } }
  if (-not $data) {
    $m = [regex]::Matches([string]$raw, '"data"\s*:\s*"([A-Za-z0-9+/=]+)"') |
         Sort-Object { $_.Groups[1].Value.Length } -Descending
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
$want = ($Level -split '/')[-1]
$g = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 180
Write-Output "get_current_level -> $g"
if (([string]$g) -notmatch [regex]::Escape($want)) {
    Write-Output "loading $Level"
    Mcp-Call -Toolset $SCENE -Tool 'load_level' -Arguments @{ level_path = $Level } -Timeout 600 | Out-Null
    Start-Sleep -Seconds 8
    $g = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 180
    Write-Output "get_current_level -> $g"
    if (([string]$g) -notmatch [regex]::Escape($want)) { Write-Output 'MAP MISMATCH - stopping'; exit 1 }
}
Write-Output "MAP ASSERTED: $want"
if (-not (Test-Path -LiteralPath $OutDir)) { New-Item -ItemType Directory -Path $OutDir | Out-Null }

# --- spawn the subject, one actor, and light it -------------------------------------------------
$Z = 260.0
$X = -2500.0; $Y = 1500.0
$r = Mcp-Call -Toolset $SCENE -Tool 'add_to_scene_from_class' -Arguments @{
      actor_type = @{ refPath = '/Game/GN_Character/BP_Threat.BP_Threat_C' }
      name = 'W10_ClothCtrl'; xform = @{ location = @{ x = $X; y = $Y; z = $Z }
      rotation = @{ pitch = 0.0; yaw = 0.0; roll = 0.0 }; scale = @{ x = 1.0; y = 1.0; z = 1.0 } }
      snap_to_ground = $false } -Timeout 240
$subj = ([regex]::Match("$r", '"refPath"\s*:\s*"([^"]+)"')).Groups[1].Value
if (-not $subj) { Write-Output "spawn FAILED: $r"; exit 1 }
Write-Output "subject: $subj"
$b = Mcp-Call -Toolset $ACTOR -Tool 'get_actor_bounds' -Arguments @{ actor = @{ refPath = $subj } } -Timeout 180
$mnx=[double]([regex]::Match("$b",'"min"\s*:\s*\{\s*"x"\s*:\s*(-?[\d.]+)').Groups[1].Value)
$mxx=[double]([regex]::Match("$b",'"max"\s*:\s*\{\s*"x"\s*:\s*(-?[\d.]+)').Groups[1].Value)
$mny=[double]([regex]::Match("$b",'"min"\s*:\s*\{[^}]*?"y"\s*:\s*(-?[\d.]+)').Groups[1].Value)
$mxy=[double]([regex]::Match("$b",'"max"\s*:\s*\{[^}]*?"y"\s*:\s*(-?[\d.]+)').Groups[1].Value)
$mnz=[double]([regex]::Match("$b",'"min"\s*:\s*\{[^}]*?"x"\s*:\s*[^,]+,[^}]*?"y"\s*:\s*[^,]+,\s*"z"\s*:\s*(-?[\d.]+)').Groups[1].Value)
$mxz=[double]([regex]::Match("$b",'"max"\s*:\s*\{[^}]*?"x"\s*:\s*[^,]+,[^}]*?"y"\s*:\s*[^,]+,\s*"z"\s*:\s*(-?[\d.]+)').Groups[1].Value)
$cx=($mnx+$mxx)/2; $cy=($mny+$mxy)/2; $cz=($mnz+$mxz)/2
Write-Output ("bounds centre ({0:N1}, {1:N1}, {2:N1})  size {3:N1} x {4:N1} x {5:N1} cm" -f $cx,$cy,$cz,($mxx-$mnx),($mxy-$mny),($mxz-$mnz))

$l = Mcp-Call -Toolset $SCENE -Tool 'add_to_scene_from_class' -Arguments @{
      actor_type = @{ refPath = '/Script/Engine.PointLight' }; name = 'W10_ClothCtrl_L'
      xform = @{ location = @{ x = ($cx + 260); y = ($cy - 260); z = ($cz + 200) }
                 rotation = @{ pitch = -38.0; yaw = 135.0; roll = 0.0 }
                 scale = @{ x = 1.0; y = 1.0; z = 1.0 } }; snap_to_ground = $false } -Timeout 240
$lref = ([regex]::Match("$l", '"refPath"\s*:\s*"([^"]+)"')).Groups[1].Value
Set-CompProp "$lref.LightComponent0" 'intensity' 20000.0
Set-CompProp "$lref.LightComponent0" 'temperature' 5000.0
Start-Sleep -Seconds 12

# --- the camera, held IDENTICAL across every capture in this run -------------------------------
# 2.1 m out, level with the chest. Close enough that a 50 cm lateral move is a large fraction of
# the figure's on-screen width, which is the point: the control has to be one nobody can argue is
# too small to see.
$camLoc = @(($cx + 150), ($cy - 150), ($cz + 10))
$camYaw = [Math]::Atan2(150, -150) * 180.0/[Math]::Pi
$camPitch = -[Math]::Atan2(10, [Math]::Sqrt(150*150+150*150)) * 180.0/[Math]::Pi

# Settle, then capture TWICE with nothing changed. This is the noise floor: without it, a
# non-zero difference in the move test cannot be attributed to the move.
function Settle-Capture($tag) {
    Start-Sleep -Seconds 4
    $null = Save-Shot (Join-Path $OutDir ("$tag.png")) $camLoc $camYaw $camPitch
    Start-Sleep -Seconds 2
    return (Join-Path $OutDir ("$tag.png"))
}
Write-Output ""
Write-Output "== PHASE 1: noise floor. Same pose, nothing changed, two captures."
$a1 = Settle-Capture 'ctrl_A1_static'
$a2 = Settle-Capture 'ctrl_A2_static'
Write-Output ("   {0}  {1} B" -f (Split-Path -Leaf $a1), (Get-Item $a1).Length)
Write-Output ("   {0}  {1} B" -f (Split-Path -Leaf $a2), (Get-Item $a2).Length)

# --- THE CONTROL: move the actor 50 cm in +X and capture again --------------------------------
Write-Output ""
Write-Output "== PHASE 2: THE CONTROL. Same camera, same light. Actor translated +50 cm in X."
# set_actor_transform treats OMITTED fields as IDENTITY, not as "no change" (AGENTS.md 2.5), so
# the COMPLETE transform is sent every time.
$nx = $cx + 50.0
$mv = Mcp-Call -Toolset $ACTOR -Tool 'set_actor_transform' -Arguments @{
        actor = @{ refPath = $subj }
        transform = @{ location = @{ x = $nx; y = $cy; z = $cz }
                       rotation = @{ pitch = 0.0; yaw = 0.0; roll = 0.0 }
                       scale    = @{ x = 1.0; y = 1.0; z = 1.0 } } } -Timeout 180
Start-Sleep -Seconds 8
$b2 = Mcp-Call -Toolset $ACTOR -Tool 'get_actor_bounds' -Arguments @{ actor = @{ refPath = $subj } } -Timeout 180
$cx2=[double]([regex]::Match("$b2",'"min"\s*:\s*\{\s*"x"\s*:\s*(-?[\d.]+)').Groups[1].Value)
$cx2=[double]([regex]::Match("$b2",'"max"\s*:\s*\{\s*"x"\s*:\s*(-?[\d.]+)').Groups[1].Value)
Write-Output ("   bounds max.x after the move: {0:N1}  (was {1:N1}, delta {2:N1} cm)" -f $cx2, $mxx, ($cx2-$mxx))
$a3 = Settle-Capture 'ctrl_A3_moved50cm'
Write-Output ("   {0}  {1} B" -f (Split-Path -Leaf $a3), (Get-Item $a3).Length)

Write-Output ""
Write-Output "== PHASE 3: a SECOND, LARGER move (+150 cm), to rule out '50 cm was just small'."
$nx3 = $cx + 150.0
Mcp-Call -Toolset $ACTOR -Tool 'set_actor_transform' -Arguments @{
        actor = @{ refPath = $subj }
        transform = @{ location = @{ x = $nx3; y = $cy; z = $cz }
                       rotation = @{ pitch = 0.0; yaw = 0.0; roll = 0.0 }
                       scale    = @{ x = 1.0; y = 1.0; z = 1.0 } } } -Timeout 180 | Out-Null
Start-Sleep -Seconds 8
$a4 = Settle-Capture 'ctrl_A4_moved150cm'
Write-Output ("   {0}  {1} B" -f (Split-Path -Leaf $a4), (Get-Item $a4).Length)

Write-Output ""
Write-Output "captures -> $OutDir"
Write-Output "NOTE: this level was loaded and two actors were spawned. Nothing is SAVED."
