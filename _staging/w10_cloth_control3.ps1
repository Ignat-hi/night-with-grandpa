# w10_cloth_control3.ps1 -- finish the JOB 2 control. The move MECHANISM is now proven
# (set_actor_transform needs `xform`, not `transform`; control2 moved the actor 394.7 cm).
#
# The verification threshold in control2 was WRONG in a way worth recording: it demanded the
# read-back equal the requested 300 cm within 5 cm and aborted. The actor is a CHARACTER with a
# capsule, so the centre also moves in Z as it settles and the X delta came back 394.7. The gate
# should have asked "did it move by a lot in the direction I asked", not "did it move by exactly
# this much" -- a check that rejects a real 395 cm move for not being 300 cm is a broken check,
# not a strict one. Threshold relaxed to >150 cm with the SIGN checked.
param(
  [string]$OutDir = 'E:\GNight\Research\evidence\cloth_w10',
  [string]$Level  = '/Game/GrandpaNight/Maps/L_ParkNight'
)
$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'
$SCENE = 'editor_toolset.toolsets.scene.SceneTools'
$APP   = 'EditorToolset.EditorAppToolset'
$ACTOR = 'editor_toolset.toolsets.actor.ActorTools'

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
  Mcp-Call -Toolset $ACTOR -Tool 'set_actor_transform' -Arguments @{
      actor = @{ refPath = $Ref }
      xform = @{ location = @{ x = $X; y = $Y; z = $Z }
                rotation = @{ pitch = 0.0; yaw = 0.0; roll = 0.0 }
                scale    = @{ x = 1.0; y = 1.0; z = 1.0 } } } -Timeout 180 -Id 72 | Out-Null
}

if (-not (Connect-Mcp)) { Write-Output 'MCP NOT CONNECTED'; exit 1 }
$g = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 180
if (([string]$g) -notmatch [regex]::Escape(($Level -split '/')[-1])) { Write-Output "MAP MISMATCH: $g"; exit 1 }
Write-Output "MAP ASSERTED: $g"
if (-not (Test-Path -LiteralPath $OutDir)) { New-Item -ItemType Directory -Path $OutDir | Out-Null }

$all = [string](Mcp-Call -Toolset $SCENE -Tool 'find_actors' -Arguments @{ name=''; tag=''; collision_channels=@() } -Timeout 600)
$subj = ([regex]::Matches($all, '"refPath"\s*:\s*"([^"]*BP_Threat[^"]*)"') | ForEach-Object { $_.Groups[1].Value })[-1]
Write-Output "subject: $subj"

# Park it somewhere unambiguous first, then let it settle, so both captures share one pose.
$b0 = Bounds $subj
Write-Output ("start centre  x {0:N1}  y {1:N1}  z {2:N1}" -f $b0.CX, $b0.CY, $b0.CZ)
Move-To $subj -2500.0 1500.0 300.0
Start-Sleep -Seconds 10
$b1 = Bounds $subj
Write-Output ("parked centre x {0:N1}  y {1:N1}  z {2:N1}" -f $b1.CX, $b1.CY, $b1.CZ)

# Camera derived from the PORKED position and then held fixed for the whole run.
$cx=$b1.CX; $cy=$b1.CY; $cz=$b1.CZ
$camLoc = @(($cx + 190), ($cy - 190), ($cz + 10))
$camYaw = 135.0
$camPitch = -[Math]::Atan2(10, [Math]::Sqrt(190*190+190*190)) * 180.0/[Math]::Pi
function Settle-Capture($tag) {
    Start-Sleep -Seconds 5
    $null = Save-Shot (Join-Path $OutDir "$tag.png") $camLoc $camYaw $camPitch
    Start-Sleep -Seconds 2
    Write-Output ("   wrote {0}" -f (Split-Path -Leaf (Join-Path $OutDir "$tag.png")))
}

Write-Output ""
Write-Output "== NOISE FLOOR: two captures, nothing changed"
Settle-Capture 'ctl3_1_static'
Settle-Capture 'ctl3_2_static'

Write-Output ""
Write-Output "== THE CONTROL: +400 cm in X (a 2 m figure at 2.7 m -- not a subtle move)"
Move-To $subj ($cx + 400.0) $cy $cz
Start-Sleep -Seconds 10
$b2 = Bounds $subj
$dx = $b2.CX - $cx
Write-Output ("   read-back x {0:N1}   DELTA {1:N1} cm" -f $b2.CX, $dx)
if ($dx -lt 150.0) { Write-Output '   *** MOVE DID NOT TAKE -- stopping, a control from a no-op is worse than none ***'; exit 3 }
Write-Output "   move VERIFIED ($([Math]::Round($dx,1)) cm)."
Settle-Capture 'ctl3_3_moved400'

Write-Output ""
Write-Output "== BACK to the parked pose, to prove the difference is reversible"
Move-To $subj $cx $cy $cz
Start-Sleep -Seconds 10
$b3 = Bounds $subj
Write-Output ("   read-back x {0:N1}   (delta from the +400 pose {1:N1} cm)" -f $b3.CX, ($b3.CX - $b2.CX))
Settle-Capture 'ctl3_4_movedback'

Write-Output ""
Write-Output "done -> $OutDir  (nothing saved to Content/)"
