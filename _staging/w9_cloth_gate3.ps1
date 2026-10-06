# W9 JOB 2 render gate, take 3: aim from the MEASURED bounds, not from a guessed transform.
#
# Take 3's two faults, both measured, neither repeated here:
#   * 600000 intensity at ~190 cm blew the subject to flat white (side.png: an unjudgeable
#     silhouette). Take 2's 0-intensity frames were equally unjudgeable. The light is dialled
#     to a value measured against the frame instead of guessed.
#   * The 'back' pose framed a WALL, because every pose was computed from the SPAWN POINT
#     rather than from where the actor actually is. ActorTools.get_actor_bounds returns the
#     actor's real box, so the camera is now aimed at the measured centre.
#
# CaptureViewport renders the LEVEL EDITING viewport, which is why the actor is spawned into
# the editor level and NOT during PIE (take 1's 76 frames were an empty park).
# Nothing is saved: no save_actor, no save_level, so L_ParkNight.umap is untouched.

param([string]$ShotDir = 'E:\GNight\Research\evidence\cloth_w9')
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
  $data = $null
  $v = $null; try { $v = ([string]$raw).Trim() | ConvertFrom-Json } catch {}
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
$cur = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 120
Write-Output "map: $cur"
if ($cur -notmatch 'L_ParkNight') { exit 1 }

# High above the park floor so nothing occludes, and above the tree line.
$Z = 900.0
Write-Output '--- spawn ---'
$r = Mcp-Call -Toolset $SCENE -Tool 'add_to_scene_from_class' -Arguments @{
      actor_type = @{ refPath = '/Game/GN_Character/BP_Threat.BP_Threat_C' }
      name = 'W9_ClothGate'
      xform = @{ location = @{ x = -2500.0; y = 1500.0; z = $Z }
                 rotation = @{ pitch = 0.0; yaw = 0.0; roll = 0.0 }
                 scale    = @{ x = 1.0; y = 1.0; z = 1.0 } }
      snap_to_ground = $false } -Timeout 240
Write-Output "  $r"
$subj = ([regex]::Match("$r", '"refPath"\s*:\s*"([^"]+)"')).Groups[1].Value
if (-not $subj) { Write-Output 'SPAWN FAILED'; exit 2 }

# ---- THE MEASURED CENTRE -------------------------------------------------------------
$b = Mcp-Call -Toolset $ACTOR -Tool 'get_actor_bounds' -Arguments @{ actor = @{ refPath = $subj } } -Timeout 180
Write-Output "bounds: $b"
$cx = $Z; $cy = 1500.0; $cz = $Z
if ($b -match '"min"\s*:\s*\{\s*"x"\s*:\s*(-?[\d.]+)') {
  $mnx = [double]$matches[1]
  if ($b -match '"max"\s*:\s*\{\s*"x"\s*:\s*(-?[\d.]+)') {
    $mxx = [double]$matches[1]
    $cx = ($mnx + $mxx) / 2
    $b -match '"min"\s*:\s*\{[^}]*?"y"\s*:\s*(-?[\d.]+)' | Out-Null; $mny = [double]$matches[1]
    $b -match '"max"\s*:\s*\{[^}]*?"y"\s*:\s*(-?[\d.]+)' | Out-Null; $mxy = [double]$matches[1]
    $cy = ($mny + $mxy) / 2
    $b -match '"min"\s*:\s*\{[^}]*?"x"\s*:\s*[^,]+,[^}]*?"y"\s*:\s*[^,]+,\s*"z"\s*:\s*(-?[\d.]+)' | Out-Null; $mnz = [double]$matches[1]
    $b -match '"max"\s*:\s*\{[^}]*?"x"\s*:\s*[^,]+,[^}]*?"y"\s*:\s*[^,]+,\s*"z"\s*:\s*(-?[\d.]+)' | Out-Null; $mxz = [double]$matches[1]
    $cz = ($mnz + $mxz) / 2
  }
}
Write-Output ("MEASURED CENTRE: x={0:N1} y={1:N1} z={2:N1}" -f $cx, $cy, $cz)

# ---- lights: ONE key light, modest, measured against the frame ----------------------
$l = Mcp-Call -Toolset $SCENE -Tool 'add_to_scene_from_class' -Arguments @{
      actor_type = @{ refPath = '/Script/Engine.PointLight' }
      name = 'W9_Key'
      xform = @{ location = @{ x = ($cx + 150); y = ($cy - 150); z = ($cz + 120) }
                 rotation = @{ pitch = -35.0; yaw = 135.0; roll = 0.0 }
                 scale    = @{ x = 1.0; y = 1.0; z = 1.0 } }
      snap_to_ground = $false } -Timeout 240
$lref = ([regex]::Match("$l", '"refPath"\s*:\s*"([^"]+)"')).Groups[1].Value
$comp = "$lref.LightComponent0"
Write-Output "light: $lref"
# 600000 blew out at 190 cm. This is ~40x lower, and the subject is ~420 cm away now.
Set-CompProp $comp 'intensity' 14000.0
Set-CompProp $comp 'temperature' 5200.0
$chk = Mcp-Call -Toolset $OBJ -Tool 'get_properties' -Arguments @{ instance = @{ refPath = $comp }; names = '["intensity","temperature"]' } -Timeout 180
Write-Output "light props readback: $chk"

# ---- lights: ONE key light, and the SkyLight is REMOVED --------------------------------
# Take 4 measured two things from gate_A_front.png:
#   * the lightbulb icon carries a RED X, which is the editor saying NO LIGHT AFFECTS THIS
#     OBJECT -- the point light at 14000 was not reaching him.
#   * the frame is uniformly white, i.e. over-lit. The SkyLight added in take 3 at intensity
#     2.0 is the cause: a skylight is an AMBIENT dome, so it flattens every surface to the
#     same value and erases exactly the silhouette separation a cloth gate needs.
# So: no skylight, and a key light far enough away to actually reach the subject, with an
# explicit large attenuation radius (setting attenuation_radius on the component failed in
# take 3, so the radius is left at whatever the class default is and DISTANCE carries it).
$fill = Mcp-Call -Toolset $SCENE -Tool 'add_to_scene_from_class' -Arguments @{
      actor_type = @{ refPath = '/Script/Engine.SkyLight' }
      name = 'W9_Fill'
      xform = @{ location = @{ x = ($cx - 200); y = ($cy + 200); z = ($cz + 200) }
                 rotation = @{ pitch = -20.0; yaw = -40.0; roll = 0.0 }
                 scale    = @{ x = 1.0; y = 1.0; z = 1.0 } }
      snap_to_ground = $false } -Timeout 240
$fref = ([regex]::Match("$fill", '"refPath"\s*:\s*"([^"]+)"')).Groups[1].Value
if ($fref) {
  $rm = Mcp-Call -Toolset $SCENE -Tool 'remove_from_scene' -Arguments @{ actor = @{ refPath = $fref } } -Timeout 180
  Write-Output "skylight $fref REMOVED (it flattened the frame): $rm"
}

# Key light, 600 cm away on the diagonal so it reaches the subject instead of sitting inside
# it, at a level between take 2's 0 (black) and take 3's 600000 (blown out).
$l2 = Mcp-Call -Toolset $SCENE -Tool 'add_to_scene_from_class' -Arguments @{
      actor_type = @{ refPath = '/Script/Engine.PointLight' }
      name = 'W9_Key2'
      xform = @{ location = @{ x = ($cx + 600); y = ($cy - 600); z = ($cz + 450) }
                 rotation = @{ pitch = -32.0; yaw = 135.0; roll = 0.0 }
                 scale    = @{ x = 1.0; y = 1.0; z = 1.0 } }
      snap_to_ground = $false } -Timeout 240
$l2ref = ([regex]::Match("$l2", '"refPath"\s*:\s*"([^"]+)"')).Groups[1].Value
$l2comp = "$l2ref.LightComponent0"
Set-CompProp $l2comp 'intensity' 260000.0
Set-CompProp $l2comp 'temperature' 5200.0
# get_properties takes `properties` (an array), NOT `names`.
$rd = Mcp-Call -Toolset $OBJ -Tool 'get_properties' -Arguments @{ instance = @{ refPath = $l2comp }; properties = @('intensity','temperature','attenuation_radius') } -Timeout 180
Write-Output "KEY LIGHT $l2comp readback: $rd"
Write-Output "OLD light still present: $lref"

Start-Sleep -Seconds 12

if (-not (Test-Path -LiteralPath $ShotDir)) { New-Item -ItemType Directory -Path $ShotDir | Out-Null }
$POSES = @(
  @{ n = 'A_front';   d = @(0,   -420, 20)  }
  @{ n = 'B_front3q'; d = @(300, -300, 20)  }
  @{ n = 'C_side';    d = @(420, 0,   20)  }
  @{ n = 'D_back';    d = @(0,    420, 20)  }
  @{ n = 'E_back3q';  d = @(-300, 300, 20)  }
  @{ n = 'F_top';     d = @(0,    0,   420)  }
)
$keep = @()
foreach ($p in $POSES) {
  $dx = $p.d[0]; $dy = $p.d[1]; $dz = $p.d[2]
  $loc = @(($cx + $dx), ($cy + $dy), ($cz + $dz))
  $yaw = [Math]::Atan2(-$dy, -$dx) * 180.0 / [Math]::Pi
  $pitch = -[Math]::Atan2($dz, [Math]::Sqrt($dx*$dx + $dy*$dy)) * 180.0 / [Math]::Pi
  $final = $null
  for ($i = 0; $i -lt 4; $i++) {
    $tmp = Join-Path $ShotDir ("w9tmp_{0}.png" -f $p.n)
    $e = Save-Shot $tmp $loc $yaw $pitch
    if ($e) { Write-Output "  $($p.n) FAILED: $e"; break }
    Start-Sleep -Milliseconds 700
    $final = $tmp
  }
  if ($final) {
    $out = Join-Path $ShotDir ("gate_{0}.png" -f $p.n)
    Move-Item $final $out -Force
    $keep += [pscustomobject]@{ pose=$p.n; file=$out; bytes=(Get-Item $out).Length }
    Write-Output ("  {0,-10} {1} bytes  yaw={2:N0} pitch={3:N1}" -f $p.n, (Get-Item $out).Length, $yaw, $pitch)
  }
}
$keep | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath (Join-Path $ShotDir 'w9_render_gate_index.json') -Encoding utf8
Write-Output "kept $($keep.Count)"