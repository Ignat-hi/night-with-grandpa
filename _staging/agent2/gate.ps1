. E:\GNight\_staging\agent2\ue.ps1
. E:\GNight\_staging\agent2\imgtool.ps1
$ErrorActionPreference = 'Stop'

$TH    = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0'
$SHOTS = 'E:\GNight\Research\shots'
$FILL  = 0.70
$YAW   = 270      # camera to the +X side of the actor, looking -X  (side-lit read)

function TP ($x, $y, $z) {
  Invoke-UE $ACT 'set_actor_transform' @{actor=@{refPath=$TH}; xform=@{
    location=@{x=$x;y=$y;z=$z}; rotation=@{pitch=0;yaw=0;roll=0}; scale=@{x=1;y=1;z=1}}} | Out-Null
}
function Bnds { (Invoke-UE $ACT 'get_actor_bounds' @{actor=@{refPath=$TH}} | ConvertFrom-Json).returnValue }

# find the resting ground height: drop it, let it land, read bounds
TP 0 0 200; Start-Sleep -Milliseconds 1200
$b = Bnds
"landed bounds: min({0:N1},{1:N1},{2:N1}) max({3:N1},{4:N1},{5:N1})" -f $b.min.x,$b.min.y,$b.min.z,$b.max.x,$b.max.y,$b.max.z
$groundZ = $b.min.z
"groundZ = {0:N2}" -f $groundZ

for ($iter = 1; $iter -le 3; $iter++) {
  TP 0 0 ($groundZ + 90)          # +90 so it does not start intersecting; it settles immediately
  Start-Sleep -Milliseconds 350
  $b = Bnds
  $h  = $b.max.z - $b.min.z
  $zc = ($b.max.z + $b.min.z) / 2
  $cx = ($b.min.x + $b.max.x) / 2
  $cy = ($b.min.y + $b.max.y) / 2
  $D  = $h / (2 * $FILL)
  $r  = $YAW * [Math]::PI / 180
  $cam = @([Math]::Round($cx - $D * [Math]::Cos($r),1), [Math]::Round($cy - $D * [Math]::Sin($r),1),
           [Math]::Round($zc,1), 0.0, $YAW, 0.0)
  "iter {0}: h={1:N1} zc={2:N1} c=({3:N0},{4:N0}) D={5:N1} cam={6}" -f $iter,$h,$zc,$cx,$cy,$D,($cam -join ',')
  $p1 = "$SHOTS\agent2_gate_i$($iter)_a.png"
  $p2 = "$SHOTS\agent2_gate_i$($iter)_b.png"
  Grab $p1 $cam | Out-Null
  Start-Sleep -Milliseconds 700
  Grab $p2 $cam | Out-Null
  $c = Compare-Frames $p1 $p2 -Threshold 12
  "   delta A->B(0.7s): changed={0} px  {1}%  meanAbs={2}  interior={3}px ({4}%)" -f $c.changedPixels,$c.pctChanged,$c.meanAbsDelta,$c.interiorChangedPixels,$c.pctInteriorOfFrame
}
