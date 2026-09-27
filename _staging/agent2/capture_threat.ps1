. E:\GNight\_staging\agent2\ue.ps1
. E:\GNight\_staging\agent2\imgtool.ps1
$ErrorActionPreference = 'Stop'

$PIE = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0'
$SHOTS = 'E:\GNight\Research\shots'
if (-not (Test-Path $SHOTS)) { New-Item -ItemType Directory -Path $SHOTS | Out-Null }

"--- StopPIE / StartPIE (minimal warmup so the threat has not walked far) ---"
Invoke-UE $APP 'StopPIE' @{} | Out-Null; Start-Sleep 2
Invoke-UE $APP 'StartPIE' @{options=@{bSimulate=$false; playMode='PlayMode_InViewPort'; warmupSeconds=0.3}} | Out-Null
Start-Sleep -Seconds 4

function Get-Loc { ((Invoke-UE $ACT 'get_actor_transform' @{actor=@{refPath=$PIE}} | ConvertFrom-Json).returnValue.location) }

$L0 = Get-Loc
"t0 location: {0:N1} {1:N1} {2:N1}" -f $L0.x, $L0.y, $L0.z

# capsule centre -> feet z-88, head z+101 (ACharacter half-height 88, figure 189cm)
$targetZ = $L0.z + 25
$D = 145.0   # cm  -> 189/(2*D) = 65% of a 90-deg-FOV frame

# 3/4 view: rotate the facing vector 135 deg CCW so we are off the shoulder, side-lit read
$th = 63.7 * [Math]::PI / 180
$fx = [Math]::Sin($th); $fy = [Math]::Cos($th)
$c = [Math]::Cos(135 * [Math]::PI / 180); $s = [Math]::Sin(135 * [Math]::PI / 180)
$ox = $fx * $c - $fy * $s
$oy = $fx * $s + $fy * $c
$camX = $L0.x + $D * $ox
$camY = $L0.y + $D * $oy
$camZ = $targetZ
$yaw = [Math]::Atan2(-$oy, -$ox) * 180 / [Math]::PI
$tr = @([Math]::Round($camX,2), [Math]::Round($camY,2), [Math]::Round($camZ,2), -2.0, [Math]::Round($yaw,2), 0.0)
"camera: loc=({0}, {1}, {2})  rot=({3}, {4}, {5})" -f $tr

"--- frame A ---"
$A = Grab "$SHOTS\agent2_bpthreat_gate_A.png" $tr
"frame B (identical camera, +0.7 s) ---"
Start-Sleep -Milliseconds 700
$B = Grab "$SHOTS\agent2_bpthreat_gate_B.png" $tr
$L1 = Get-Loc
"t1 location: {0:N1} {1:N1} {2:N1}" -f $L1.x, $L1.y, $L1.z
$dx = [Math]::Sqrt([Math]::Pow($L1.x-$L0.x,2) + [Math]::Pow($L1.y-$L0.y,2))
"horizontal displacement A->B: {0:N1} cm" -f $dx

"--- frame C (tight pair for silhouette bbox, +0.12 s) ---"
Start-Sleep -Milliseconds 120
$C = Grab "$SHOTS\agent2_bpthreat_gate_C.png" $tr

$A; $B; $C
"--- analyse A vs B ---"
Compare-Frames "$SHOTS\agent2_bpthreat_gate_A.png" "$SHOTS\agent2_bpthreat_gate_B.png" | Format-List
"--- analyse A vs C (tight pair = true silhouette) ---"
Compare-Frames "$SHOTS\agent2_bpthreat_gate_A.png" "$SHOTS\agent2_bpthreat_gate_C.png" | Format-List
