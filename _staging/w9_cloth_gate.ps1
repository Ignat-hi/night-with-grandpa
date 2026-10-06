# W9 JOB 2 render gate, take 2.
#
# WHY take 1 FAILED, so this file does not repeat it:
# CaptureViewport renders the LEVEL EDITING viewport (EditorAppToolset.cpp:1089
# `GCurrentLevelEditingViewportClient`), and the antagonist exists only in the PIE world. So
# 76 frames were taken of an EMPTY park -- the level-editing viewport never contained him.
# The evidence was a tree and the ORIGIN marker, and no character in any of them.
#
# The fix is to put the actor in the WORLD CaptureViewport actually renders. SceneTools
# add_to_scene_from_class spawns into the editor level, so the proxy is there to be seen.
# PIE is NOT started this time: it is what removed the actor from the rendered world, and a
# night is not needed to photograph a mesh.
#
# Lighting: the park is a night scene, so an unlit garment is indistinguishable from no
# garment. A bright PointLight is placed close to the subject. Auto-exposure is temporal, so
# several captures are taken per pose and only the LAST is kept -- a single frame after the
# light comes up is a measurement artifact (Research/CAPTURE_EXPOSURE_ARTIFACT.md).

param(
  [string]$ShotDir = 'E:\GNight\Research\evidence\cloth_w9',
  [int]   $PerPose = 4
)
$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'

$SCENE = 'editor_toolset.toolsets.scene.SceneTools'
$APP   = 'EditorToolset.EditorAppToolset'
$PRIM  = 'editor_toolset.toolsets.primitive.PrimitiveTools'

# The antagonist's authored spawn, measured from the log:
#   threat nav projection threat='BP_Threat_C_0' requested=(-2500,1500,116)
$TX = -2500.0; $TY = 1500.0; $TZ = 116.0

# ⛔ RAISED 350 cm ABOVE the park floor, and this is a MEASUREMENT fix, not a framing choice.
# Take 2 put the camera and the subject at the antagonist's ground position and every frame came
# back as an unlit WALL: the park has geometry between that spot and the camera, so a close-up
# at eye level photographs the occluder and not the character. The park floor is at z~20, so
# z=466 is open air above everything with nothing between camera and subject. Nothing is saved
# (no save_actor, no save_level), so this leaves no trace in L_ParkNight.umap.
$SUBJ_Z = $TZ + 350.0

# ClosER than take 1 by ~4x: the capsule is 192 cm tall, so 150-200 cm fills the frame and
# the garment can be judged, where 565 cm made him a speck.
$POSES = @(
  @{ n = 'front_3q'; d = @(140, -140, 20)  },
  @{ n = 'side';     d = @(0, -190, 0)     },
  @{ n = 'back';     d = @(-190, 0, 0)     },
  @{ n = 'front_lo'; d = @(130, -130, -60) }
)

$ANNOTATIONS = @{
  gridSpacing = 100; gridExtent = 0; gridHeight = 0; maxLabelDistance = 0
  classFilter = @{ refPath = '/Script/Engine.StaticMeshActor' }
  maxLabels   = 0
}
function PoseXf($d) {
  $dx = $d[0]; $dy = $d[1]; $dz = $d[2]
  @{
    location = @{ x = ($TX + $dx); y = ($TY + $dy); z = ($SUBJ_Z + $dz) }
    rotation = @{ pitch = (-[Math]::Atan2($dz, [Math]::Sqrt($dx*$dx+$dy*$dy)) * 180.0/[Math]::Pi)
                 yaw    = ([Math]::Atan2($dy, $dx) * 180.0/[Math]::Pi); roll = 0.0 }
    scale    = @{ x = 1.0; y = 1.0; z = 1.0 }
  }
}
function Save-Shot($Path, $Xform) {
  $raw = $null
  try { $raw = Mcp-Call -Toolset $APP -Tool 'CaptureViewport' `
          -Arguments @{ captureTransform = $Xform; annotations = $ANNOTATIONS; bShowUI = $false } -Timeout 180 } catch {}
  if (-not $raw) { return 'empty return' }
  $v = $null
  for ($k = 0; $k -lt 4; $k++) {
    try { $v = ([string]$raw).Trim() | ConvertFrom-Json } catch { break }
    if ($v -and $v.PSObject.Properties.Name -contains 'returnValue') { $v = $v.returnValue }
    if ($v -and $v.PSObject.Properties.Name -contains 'image' -and $v.image) { break }
    break
  }
  $data = $null
  if ($v -and $v.PSObject.Properties.Name -contains 'image' -and $v.image) { $data = $v.image.data }
  if (-not $data) {
    $m = [regex]::Matches([string]$raw, '"data"\s*:\s*"([A-Za-z0-9+/=]+)"') | Sort-Object { $_.Groups[1].Value.Length } -Descending
    if ($m.Count) { $data = $m[0].Groups[1].Value }
  }
  if (-not $data) { return 'no image.data' }
  try { [System.IO.File]::WriteAllBytes($Path, [Convert]::FromBase64String($data)) } catch { return "decode failed" }
  return $null
}

if (-not (Connect-Mcp)) { Write-Output 'MCP NOT CONNECTED'; exit 1 }
Write-Output 'MCP connected'

Mcp-Call -Toolset $SCENE -Tool 'load_level' -Arguments @{ level_path = '/Game/GrandpaNight/Maps/L_ParkNight' } -Timeout 300 | Out-Null
Start-Sleep -Seconds 6
$cur = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 120
Write-Output "get_current_level : $cur"
if ($cur -notmatch 'L_ParkNight') { Write-Output 'WRONG MAP - refusing'; exit 1 }

# ---- spawn the antagonist into the EDITOR world -------------------------------------
$bp = (Mcp-Call -Toolset 'editor_toolset.toolsets.asset.AssetTools' -Tool 'list_assets' `
        -Arguments @{ path = '/Game/GN_Character' } -Timeout 180 | Out-String)
Write-Output '--- spawn ---'
# add_to_scene_from_class takes a UCLASS refPath. A Blueprint's generated class is
# /Script/Engine.BlueprintGeneratedClass with the BP path as the outer, so the class refPath
# is the asset path itself for this toolset's convention; try the asset path form first.
$spawned = $null
foreach ($cls in @('/Game/GN_Character/BP_Threat.BP_Threat_C',
                   '/Game/GN_Character/BP_Threat.BP_Threat_C_C',
                   '/Game/GN_Character/BP_Threat')) {
  $r = Mcp-Call -Toolset $SCENE -Tool 'add_to_scene_from_class' -Arguments @{
        actor_type = @{ refPath = $cls }
        name       = "W9_ClothGate"
        xform      = @{ location = @{ x = $TX; y = $TY; z = $SUBJ_Z }
                        rotation = @{ pitch = 0.0; yaw = 0.0; roll = 0.0 }
                        scale    = @{ x = 1.0; y = 1.0; z = 1.0 } }
        snap_to_ground = $false
      } -Timeout 240
  Write-Output "  try '$cls' -> $r"
  if ($r -and "$r" -notmatch 'error|Error|failed' -and "$r" -match 'refPath') { $spawned = $r; break }
}
if (-not $spawned) { Write-Output 'COULD NOT SPAWN - stopping'; exit 2 }
Write-Output "spawned: $spawned"
$subjRef = ([regex]::Match("$spawned", '"refPath"\s*:\s*"([^"]+)"')).Groups[1].Value

# ---- a close, bright light ----------------------------------------------------------
Write-Output '--- light ---'
$lightRef = $null
foreach ($lc in @('/Script/Engine.PointLight', '/Script/Engine.DirectionalLight', '/Script/Engine.SkyLight')) {
  $light = Mcp-Call -Toolset $SCENE -Tool 'add_to_scene_from_class' -Arguments @{
        actor_type = @{ refPath = $lc }
        name       = 'W9_ClothGateLight'
        xform      = @{ location = @{ x = ($TX+120); y = ($TY-120); z = ($SUBJ_Z+120) }
                        rotation = @{ pitch = -40.0; yaw = 135.0; roll = 0.0 }
                        scale    = @{ x = 1.0; y = 1.0; z = 1.0 } }
        snap_to_ground = $false } -Timeout 240
  Write-Output "  $lc -> $light"
  if ($light -and "$light" -match 'refPath') { $lightRef = ([regex]::Match("$light", '"refPath"\s*:\s*"([^"]+)"')).Groups[1].Value; break }
}
if ($lightRef) {
  # ⛔ CONTRACT: light properties live on the COMPONENT, not the actor. Measured here:
  #   SetObjectProperties on the PointLight ACTOR -> "the following properties could not be set:
  #   intensity / use_temperature / temperature / attenuation_radius / light_color", five of
  #   them, none of them applied. ObjectTools.set_properties takes `instance` (not `obj`) and
  #   `values` as a JSON STRING.
  # So: ask the actor for its components, take the UPointLightComponent, and set THAT.
  $comps = Mcp-Call -Toolset 'editor_toolset.toolsets.actor.ActorTools' -Tool 'get_components' `
            -Arguments @{ actor = @{ refPath = $lightRef } } -Timeout 180
  Write-Output "  components: $comps"
  $compRef = $null
  $cm = [regex]::Matches("$comps", '"refPath"\s*:\s*"([^"]*LightComponent[^"]*)"')
  if ($cm.Count) { $compRef = $cm[0].Groups[1].Value }
  Write-Output "  light component: $compRef"
  if (-not $compRef) {
    # fall back to the conventional component path if the list came back in another shape
    $compRef = ($lightRef -replace '\.([A-Za-z_0-9]+)$', '.LightComponent0')
    Write-Output "  (fallback) $compRef"
  }
  foreach ($prop in @(@('intensity', 600000.0), @('use_temperature', $true), @('temperature', 5600.0),
                      @('attenuation_radius', 5000.0))) {
    $vals = @{ $prop[0] = $prop[1] } | ConvertTo-Json -Compress
    $o = Mcp-Call -Toolset 'editor_toolset.toolsets.object.ObjectTools' -Tool 'set_properties' -Arguments @{
          instance = @{ refPath = $compRef }
          values   = $vals } -Timeout 180
    Write-Output "    COMPONENT $($prop[0])=$($prop[1]) -> $o"
  }
}

# ---- settle, then capture each pose, keeping only the LAST of each ------------------
Start-Sleep -Seconds 10
if (-not (Test-Path -LiteralPath $ShotDir)) { New-Item -ItemType Directory -Path $ShotDir | Out-Null }
$keep = @()
foreach ($p in $POSES) {
  $xf = PoseXf $p.d
  for ($i = 0; $i -lt $PerPose; $i++) {
    $tmp = Join-Path $ShotDir ("w9tmp_{0}_{1}.png" -f $p.n, $i)
    $e = Save-Shot $tmp $xf
    if ($e) { Write-Output "  $($p.n) shot $i FAILED: $e"; break }
    Start-Sleep -Milliseconds 600
  }
  $final = Join-Path $ShotDir ("cloth_{0}.png" -f $p.n)
  Copy-Item (Join-Path $ShotDir ("w9tmp_{0}_{1}.png" -f $p.n, ($PerPose-1))) $final -Force
  Get-ChildItem $ShotDir -Filter "w9tmp_$($p.n)_*.png" | Remove-Item -Force
  $len = (Get-Item $final).Length
  $keep += [pscustomobject]@{ pose = $p.n; file = $final; bytes = $len }
  Write-Output ("  {0,-10} -> {1} ({2} bytes)" -f $p.n, $final, $len)
}
Write-Output ''
$keep | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath (Join-Path $ShotDir 'w9_render_gate_index.json') -Encoding utf8
Write-Output "kept $($keep.Count) frames in $ShotDir"