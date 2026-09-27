. E:\GNight\_staging\agent2\ue.ps1
. E:\GNight\_staging\agent2\imgtool.ps1
$ErrorActionPreference = 'Stop'

$TH    = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0'
$SHOTS = 'E:\GNight\Research\shots'
$HOMEPT = @{ x = 0; y = -800; z = 348 }
$ZMIN = 252.15; $ZMAX = 557.6
$ZC = ($ZMIN + $ZMAX) / 2          # 404.9
$HGT = $ZMAX - $ZMIN              # 305.45 cm
$SETTLE = 500                      # ms, let the render transform catch up

function Teleport ($x, $y) {
  Invoke-UE $ACT 'set_actor_transform' @{actor=@{refPath=$TH}; xform=@{
    location=@{x=$x; y=$y; z=$HOMEPT.z}; rotation=@{pitch=0; yaw=90; roll=0}; scale=@{x=1;y=1;z=1}}} | Out-Null
  Start-Sleep -Milliseconds $SETTLE
}
function Loc { (Invoke-UE $ACT 'get_actor_transform' @{actor=@{refPath=$TH}} | ConvertFrom-Json).returnValue.location }
function CamFor ($loc, $yaw, $dist) {
  $r = $yaw * [Math]::PI / 180
  @([Math]::Round($loc.x - $dist * [Math]::Cos($r), 1),
    [Math]::Round($loc.y - $dist * [Math]::Sin($r), 1),
    [Math]::Round($ZC, 1), 0.0, [Math]::Round($yaw, 1), 0.0)
}
$D = 218.0
"figure height from get_actor_bounds = $HGT cm ; D=$D cm -> expected frame fill = $([math]::Round(100*$HGT/(2*$D),1))%"

$results = @()
foreach ($yaw in 0, 90, 180, 270) {
  Teleport $HOMEPT.x $HOMEPT.y
  $l = Loc
  $b = Invoke-UE $ACT 'get_actor_bounds' @{actor=@{refPath=$TH}} | ConvertFrom-Json
  $cam = CamFor $l $yaw $D
  $bcz = [Math]::Round(($b.returnValue.min.z + $b.returnValue.max.z)/2, 1)
  "yaw {0,3}: actor=({1:N0},{2:N0}) boundsZ {3:N1}..{4:N1} cam={5}" -f $yaw,$l.x,$l.y,$b.returnValue.min.z,$b.returnValue.max.z,($cam -join ',')
  Grab "$SHOTS\agent2_y$($yaw.ToString('000')).png" $cam | Out-Null
  Start-Sleep -Milliseconds 120
  Teleport $HOMEPT.x $HOMEPT.y
  Grab "$SHOTS\agent2_y$($yaw.ToString('000'))b.png" $cam | Out-Null
  $c = Compare-Frames "$SHOTS\agent2_y$($yaw.ToString('000')).png" "$SHOTS\agent2_y$($yaw.ToString('000'))b.png"
  $results += [pscustomobject]@{ yaw=$yaw; bboxZ="$($b.returnValue.min.z)-$($b.returnValue.max.z)"; maskH_pct=$c.maskHeightPctOfFrame; splitLR=$c.lumSplitRatio; lumL=$c.meanLumLeft; lumR=$c.meanLumRight; pctChanged=$c.pctChanged }
}
"=== scan (0.12 s apart, teleported in place -> delta is limb motion only) ==="
$results | Format-Table -AutoSize | Out-String -Width 160
$results | Export-Csv 'E:\GNight\_staging\agent2\yaw_scan2.csv' -NoTypeInformation -Encoding utf8
