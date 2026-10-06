# w10_cloth_control2.ps1 -- JOB 2 control, REDONE after two bugs in the first attempt.
#
# WHAT THE FIRST ATTEMPT GOT WRONG, recorded because both bugs produce the SAME false answer
# ==============================================================================================
# A "no difference" result. That is the dangerous direction: an instrument that silently did
# nothing reports the same number as an instrument looking at something that is not there.
#
#  1. The argument is `xform`, not `transform`. Read off the schema:
#       {"required":["actor","xform"], "properties":{"actor":...,"xform":{"title":"ToolsetTransform",
#        ...},"worldspace":{...}}}
#     The first attempt passed `transform`, so the move was a no-op. The only reason this was
#     caught is that the bounds read-back was ALSO buggy (it assigned the same variable twice and
#     printed the min as the max), and two bugs disagreed loudly enough to be investigated.
#     A single bug would have gone through as a clean 0.00%.
#  2. `add_to_scene_from_class`'s `name` argument does NOT rename the actor. The spawn returned
#     `...BP_Threat_C_1`, so a find_actors for the name I asked for returns 0 -- and per the
#     project's rule that zero needs a positive control, here the control is the spawn's own
#     return value, which named a different actor than the one requested.
#
# THE CONTROL, NOW ACTUALLY RUN
# =============================
# Same camera, same light, same settle. Translate the actor 300 cm in X -- a move no reasonable
# person would call too small to see on a 2 m figure at 2.1 m. Verify the move TOOK by reading the
# bounds back and computing the delta, and ABORT if it is not what was asked for. A control whose
# own precondition is unverified is not a control.
#
# The noise floor is measured first, from two captures with nothing changed, because without it a
# non-zero result cannot be attributed. (It is already known to be large: the first attempt
# measured 0.58 mean-abs with 68% of pixels changing between two static captures.)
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
function Bounds($Ref) {
  $b = Mcp-Call -Toolset $ACTOR -Tool 'get_actor_bounds' -Arguments @{ actor = @{ refPath = $Ref } } -Timeout 180 -Id 71
  $t = [string]$b
  # FOUR separate variables this time. The first version reused one name for min and max.
  $mnx=[double]([regex]::Match($t,'"min"\s*:\s*\{\s*"x"\s*:\s*(-?[\d.]+)').Groups[1].Value)
  $mny=[double]([regex]::Match($t,'"min"\s*:\s*\{[^}]*?"y"\s*:\s*(-?[\d.]+)').Groups[1].Value)
  $mnz=[double]([regex]::Match($t,'"min"\s*:\s*\{[^}]*?"x"\s*:\s*[^,]+,[^}]*?"y"\s*:\s*[^,]+,\s*"z"\s*:\s*(-?[\d.]+)').Groups[1].Value)
  $mxx=[double]([regex]::Match($t,'"max"\s*:\s*\{\s*"x"\s*:\s*(-?[\d.]+)').Groups[1].Value)
  $mxy=[double]([regex]::Match($t,'"max"\s*:\s*\{[^}]*?"y"\s*:\s*(-?[\d.]+)').Groups[1].Value)
  $mxz=[double]([regex]::Match($t,'"max"\s*:\s*\{[^}]*?"x"\s*:\s*[^,]+,[^}]*?"y"\s*:\s*[^,]+,\s*"z"\s*:\s*(-?[\d.]+)').Groups[1].Value)
  return [pscustomobject]@{ MinX=$mnx; MinY=$mny; MinZ=$mnz; MaxX=$mxx; MaxY=$mxy; MaxZ=$mxz
                           CX=($mnx+$mxx)/2; CY=($mny+$mxy)/2; CZ=($mnz+$mxz)/2 }
}
function Move-To($Ref, $X, $Y, $Z) {
  # `xform`, and the COMPLETE transform every time: omitted fields are IDENTITY on this toolset
  # (AGENTS.md 2.5), which is how a scale-only call once zeroed 27 actors.
  return Mcp-Call -Toolset $ACTOR -Tool 'set_actor_transform' -Arguments @{
            actor = @{ refPath = $Ref }
            xform = @{ location = @{ x = $X; y = $Y; z = $Z }
                      rotation = @{ pitch = 0.0; yaw = 0.0; roll = 0.0 }
                      scale    = @{ x = 1.0; y = 1.0; z = 1.0 } } } -Timeout 180 -Id 72
}
function Set-CompProp($Ref, $Name, $Val) {
  $vals = @{ $Name = $Val } | ConvertTo-Json -Compress
  Mcp-Call -Toolset $OBJ -Tool 'set_properties' -Arguments @{ instance = @{ refPath = $Ref }; values = $vals } -Timeout 180 | Out-Null
}

if (-not (Connect-Mcp)) { Write-Output 'MCP NOT CONNECTED'; exit 1 }
$want = ($Level -split '/')[-1]
$g = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 180
if (([string]$g) -notmatch [regex]::Escape($want)) {
    Write-Output "loading $Level"
    Mcp-Call -Toolset $SCENE -Tool 'load_level' -Arguments @{ level_path = $Level } -Timeout 600 | Out-Null
    Start-Sleep -Seconds 8
    $g = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 180
    if (([string]$g) -notmatch [regex]::Escape($want)) { Write-Output 'MAP MISMATCH - stopping'; exit 1 }
}
Write-Output "MAP ASSERTED: $want"
if (-not (Test-Path -LiteralPath $OutDir)) { New-Item -ItemType Directory -Path $OutDir | Out-Null }

# Reuse the actor the first attempt already spawned, located by CLASS not by the name I asked for.
$all = [string](Mcp-Call -Toolset $SCENE -Tool 'find_actors' -Arguments @{ name=''; tag=''; collision_channels=@() } -Timeout 600)
$refs = [regex]::Matches($all, '"refPath"\s*:\s*"([^"]*BP_Threat[^"]*)"') | ForEach-Object { $_.Groups[1].Value }
Write-Output ("BP_Threat actors in the level: {0}" -f $refs.Count)
if ($refs.Count -lt 1) { Write-Output 'no BP_Threat to test with'; exit 1 }
$subj = $refs[-1]
Write-Output "subject: $subj   (the actor's OWN name, from the census -- not the name I passed)"

# light it
$b0 = Bounds $subj
$cx=$b0.CX; $cy=$b0.CY; $cz=$b0.CZ
Write-Output ("spawned bounds  x {0:N1}..{1:N1}  y {2:N1}..{1:N1}  z {3:N1}..{4:N1}" -f $b0.MinX,$b0.MaxX,$b0.MinY,$b0.MaxZ)
Write-Output ("centre ({0:N1}, {1:N1}, {2:N1})   size {3:N1} x {4:N1} x {5:N1} cm" -f $cx,$cy,$cz,($b0.MaxX-$b0.MinX),($b0.MaxY-$b0.MinY),($b0.MaxZ-$b0.MinZ))

$allRefs = [regex]::Matches($all, '"refPath"\s*:\s*"([^"]*W10_ClothCtrl_L[^"]*)"') | ForEach-Object { $_.Groups[1].Value }
if ($allRefs.Count -eq 0) {
    $l = Mcp-Call -Toolset $SCENE -Tool 'add_to_scene_from_class' -Arguments @{
          actor_type = @{ refPath = '/Script/Engine.PointLight' }
          xform = @{ location = @{ x = ($cx + 260); y = ($cy - 260); z = ($cz + 200) }
                     rotation = @{ pitch = -38.0; yaw = 135.0; roll = 0.0 }
                     scale = @{ x = 1.0; y = 1.0; z = 1.0 } }; snap_to_ground = $false } -Timeout 240
    $lref = ([regex]::Match("$l", '"refPath"\s*:\s*"([^"]+)"')).Groups[1].Value
    Set-CompProp "$lref.LightComponent0" 'intensity' 20000.0
    Set-CompProp "$lref.LightComponent0" 'temperature' 5000.0
    Write-Output "light: $lref"
} else { Write-Output "light already present: $($allRefs[-1])" }
Start-Sleep -Seconds 10

$camLoc = @(($cx + 150), ($cy - 150), ($cz + 10))
$camYaw = 135.0
$camPitch = -[Math]::Atan2(10, [Math]::Sqrt(150*150+150*150)) * 180.0/[Math]::Pi
function Settle-Capture($tag) {
    Start-Sleep -Seconds 4
    $null = Save-Shot (Join-Path $OutDir "$tag.png") $camLoc $camYaw $camPitch
    Start-Sleep -Seconds 2
    return (Join-Path $OutDir "$tag.png")
}

Write-Output ""
Write-Output "== PHASE 1  noise floor: identical pose, nothing changed"
$p1 = Settle-Capture 'ctl2_A_static'
$p2 = Settle-Capture 'ctl2_B_static'
Write-Output ("   {0} / {1}" -f (Split-Path -Leaf $p1), (Split-Path -Leaf $p2))

Write-Output ""
Write-Output "== PHASE 2  THE CONTROL: move +300 cm in X, VERIFIED by read-back"
Write-Output ("   moving to x = {0:N1} (from {1:N1})" -f ($cx + 300), $cx)
$mv = Move-To $subj ($cx + 300) $cy $cz
Write-Output ("   set_actor_transform said: {0}" -f ([string]$mv).Substring(0,[Math]::Min(200,([string]$mv).Length)))
Start-Sleep -Seconds 8
$b1 = Bounds $subj
$delta = $b1.CX - $cx
Write-Output ("   read-back centre x = {0:N1}   DELTA = {1:N1} cm  (asked for 300.0)" -f $b1.CX, $delta)
if ([Math]::Abs($delta - 300.0) -gt 5.0) {
    Write-Output "   *** THE MOVE DID NOT TAKE. The control would be meaningless; stopping rather than reporting a number from it. ***"
    exit 3
}
Write-Output "   move VERIFIED. Proceeding."
$p3 = Settle-Capture 'ctl2_C_moved300'

Write-Output ""
Write-Output "== PHASE 3  move BACK, to confirm the difference is reversible and not a drift"
Move-To $subj $cx $cy $cz | Out-Null
Start-Sleep -Seconds 8
$b2 = Bounds $subj
Write-Output ("   read-back centre x = {0:N1}   (delta from the +300 pose {1:N1} cm)" -f $b2.CX, ($b2.CX - $b1.CX))
$p4 = Settle-Capture 'ctl2_D_movedback'

Write-Output ""
Write-Output "captures -> $OutDir"
Write-Output "NOTE: level loaded, actors spawned/moved. Nothing is SAVED to Content/."
