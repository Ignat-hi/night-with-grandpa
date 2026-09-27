# animtest.ps1 - PIE animation probe.
# Waits for Grandpa to hold still, then captures a matched pair of frames
# 700 ms apart plus a back-to-back control pair from the SAME camera.
# Back-to-back  = this scene's TSR/AA jitter noise floor.
# 700 ms apart  = noise floor + whatever the pose did in that time.
param(
  [double]$Dist   = 200,
  [double]$OffDeg = 50,        # degrees off the character's facing axis
  [int]   $GapMs  = 700
)
$ErrorActionPreference = 'Stop'
. E:\GNight\_staging\unreal_mcp_lib.ps1

$SHOTS = 'E:\GNight\Research\shots'
$ACTOR = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0'

function Get-Transform {
  $r = Invoke-UE 'editor_toolset.toolsets.actor.ActorTools' 'get_actor_transform' @{ actor = @{ refPath = $ACTOR } }
  ($r | ConvertFrom-Json).returnValue
}

# --- 1. start PIE ---
Invoke-UE 'EditorToolset.EditorAppToolset' 'StartPIE' `
  @{ options = @{ bSimulate = $false; playMode = 'PlayMode_InViewPort'; warmupSeconds = 3 } } | Out-Null
Start-Sleep -Seconds 3
Write-Output "PIE started: $((Invoke-UE 'EditorToolset.EditorAppToolset' 'IsPIERunning' @{} | ConvertFrom-Json).returnValue)"

# --- 2. poll until the transform holds still 3 samples in a row ---
$stable = $null
for ($i = 0; $i -lt 40; $i++) {
  $t = Get-Transform
  $key = '{0:F2}|{1:F2}|{2:F2}|{3:F2}' -f $t.location.x, $t.location.y, $t.location.z, $t.rotation.yaw
  if ($key -eq $script:lastKey) { $script:stableCount++ } else { $script:stableCount = 0 }
  $script:lastKey = $key
  if ($script:stableCount -ge 3) { $stable = $t; break }
  Start-Sleep -Milliseconds 400
}
if (-not $stable) { Write-Output 'FAIL: never held still'; Invoke-UE 'EditorToolset.EditorAppToolset' 'StopPIE' @{} | Out-Null; exit 1 }

$yaw = [double]$stable.rotation.yaw
Write-Output ('HELD STILL at x={0:F2} y={1:F2} z={2:F2} yaw={3:F2}' -f `
  $stable.location.x, $stable.location.y, $stable.location.z, $yaw)

# --- 3. camera: stand $OffDeg off his facing axis, at $Dist ---
$a = ($yaw + $OffDeg) * [Math]::PI / 180.0
$cx = [double]$stable.location.x + $Dist * [Math]::Cos($a)
$cy = [double]$stable.location.y + $Dist * [Math]::Sin($a)
$cz = [double]$stable.location.z + $Dist * 0.122
$cyaw = ($yaw + $OffDeg + 180) % 360
$cpitch = -7.0
Write-Output ('CAMERA x={0:F1} y={1:F1} z={2:F1} pitch={3} yaw={4:F1}' -f $cx,$cy,$cz,$cpitch,$cyaw)

function Shoot([string]$path) {
  $tr = @{
    location = @{ x = $cx; y = $cy; z = $cz }
    rotation = @{ pitch = $cpitch; yaw = $cyaw; roll = 0 }
    scale    = @{ x = 1; y = 1; z = 1 }
  }
  $raw = Invoke-UE 'EditorToolset.EditorAppToolset' 'CaptureViewport' `
    @{ captureTransform = $tr; annotations = @{ gridSpacing=0; gridExtent=0; gridHeight=0; classFilter=$null } }
  $inner = ($raw | ConvertFrom-Json).returnValue
  if ($inner -is [string]) { $inner = $inner | ConvertFrom-Json }
  [IO.File]::WriteAllBytes($path, [Convert]::FromBase64String($inner.image.data))
  return $inner.cameraLocation
}

# --- 4. control pair: two captures back to back, same camera, no gap ---
$a1 = "$SHOTS\F1_pie_ctrl_a.png"
$a2 = "$SHOTS\F2_pie_ctrl_b.png"
Shoot $a1 | Out-Null
Shoot $a2 | Out-Null
$t1 = Get-Transform
Start-Sleep -Milliseconds $GapMs
# --- 5. test pair: 700 ms gap, same camera ---
$b1 = "$SHOTS\F3_pie_t0.png"
$b2 = "$SHOTS\F4_pie_t700.png"
Shoot $b1 | Out-Null
Start-Sleep -Milliseconds $GapMs
Shoot $b2 | Out-Null
$t2 = Get-Transform

$mv = [Math]::Sqrt([Math]::Pow($t1.location.x-$t2.location.x,2) + [Math]::Pow($t1.location.y-$t2.location.y,2) + [Math]::Pow($t1.location.z-$t2.location.z,2))
Write-Output ('DRIFT across the 700 ms window: {0:F2} cm   yaw {1:F2} -> {2:F2}' -f $mv, $t1.rotation.yaw, $t2.rotation.yaw)

Invoke-UE 'EditorToolset.EditorAppToolset' 'StopPIE' @{} | Out-Null
Write-Output 'PIE stopped'
Write-Output ''
Write-Output '=== CONTROL (back-to-back, same camera) = this scene noise floor ==='
& pwsh -NoProfile -File E:\GNight\_staging\imgdiff.ps1 -A $a1 -B $a2 | Select-String 'DiffPercent|SubjectBoxHeightPct'
Write-Output ''
Write-Output "=== TEST (${GapMs} ms apart, same camera) ==="
& pwsh -NoProfile -File E:\GNight\_staging\imgdiff.ps1 -A $b1 -B $b2 | Select-String 'DiffPercent|SubjectBoxHeightPct'
