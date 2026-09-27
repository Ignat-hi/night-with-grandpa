. E:\GNight\_staging\agent2\ue.ps1
. E:\GNight\_staging\agent2\imgtool.ps1
$ErrorActionPreference = 'Stop'

$TH    = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0'
$SHOTS = 'E:\GNight\Research\shots'
$HOMEPT = @{ x = 0; y = -800; z = 348 }
$SETTLE = 500
$FILL   = 0.70     # target: figure = 70% of frame height

function Teleport ($x, $y) {
  Invoke-UE $ACT 'set_actor_transform' @{actor=@{refPath=$TH}; xform=@{
    location=@{x=$x; y=$y; z=$HOMEPT.z}; rotation=@{pitch=0; yaw=90; roll=0}; scale=@{x=1;y=1;z=1}}} | Out-Null
  Start-Sleep -Milliseconds $SETTLE
}
function Bounds { (Invoke-UE $ACT 'get_actor_bounds' @{actor=@{refPath=$TH}} | ConvertFrom-Json).returnValue }

$rows = @()
foreach ($yaw in 0, 90, 180, 270) {
  Teleport $HOMEPT.x $HOMEPT.y
  $b  = Bounds
  $l  = (Invoke-UE $ACT 'get_actor_transform' @{actor=@{refPath=$TH}} | ConvertFrom-Json).returnValue.location
  $hgt = $b.max.z - $b.min.z
  $zc  = ($b.max.z + $b.min.z) / 2
  $D   = $hgt / (2 * $FILL)              # 90-deg FOV -> frame height = 2D
  $r   = $yaw * [Math]::PI / 180
  $cam = @([Math]::Round($l.x - $D * [Math]::Cos($r),1), [Math]::Round($l.y - $D * [Math]::Sin($r),1),
           [Math]::Round($zc,1), 0.0, [Math]::Round($yaw,1), 0.0)
  "yaw {0,3}: hgt={1:N1}cm zc={2:N1} D={3:N1}cm fill={4:N1}% cam={5}" -f $yaw,$hgt,$zc,$D,(100*$hgt/(2*$D)),($cam -join ',')

  $p1 = "$SHOTS\agent2_g$($yaw.ToString('000'))_a.png"
  $p2 = "$SHOTS\agent2_g$($yaw.ToString('000'))_b.png"
  Grab $p1 $cam | Out-Null
  Start-Sleep -Milliseconds 150
  Teleport $HOMEPT.x $HOMEPT.y
  Grab $p2 $cam | Out-Null
  $c = Compare-Frames $p1 $p2
  $rows += [pscustomobject]@{ yaw=$yaw; hgt_cm=[Math]::Round($hgt,1); dist_cm=[Math]::Round($D,1);
                             predictedFillPct=[Math]::Round(100*$hgt/(2*$D),1); measuredMaskH_pct=$c.maskHeightPctOfFrame;
                             pctChanged=$c.pctChanged; interiorPct=$c.pctInteriorOfFrame; splitLR=$c.lumSplitRatio }
}
"=== ANGLE SCAN (teleported in place, 0.15 s apart -> delta is limb motion, not translation) ==="
$rows | Format-Table -AutoSize | Out-String -Width 200
$rows | Export-Csv 'E:\GNight\_staging\agent2\yaw_scan3.csv' -NoTypeInformation -Encoding utf8
