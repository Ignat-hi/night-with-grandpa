# posevibe.ps1 - decisive "is the pose animating?" test.
#
# Trick: bPauseAnims is a readable/writable UPROPERTY on USkeletalMeshComponent.
# With Grandpa held still and the camera locked, two captures of a PAUSED component
# measure this scene's pure TSR/AA noise floor. Two captures of an UNPAUSED component
# over the same wall-clock gap measure noise + however far the pose travelled.
# If unpaused >> paused, the pose is genuinely advancing: the walk cycle is playing.
. E:\GNight\_staging\unreal_mcp_lib.ps1

$SHOTS = 'E:\GNight\Research\shots'
$COMP   = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0.CharacterMesh0'
$ACT    = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0'

function Get-Tf  { (Invoke-UE 'editor_toolset.toolsets.actor.ActorTools' 'get_actor_transform' @{ actor = @{ refPath = $ACT } } | ConvertFrom-Json).returnValue }
function Get-Prop([string]$n) {
  $r = Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'get_properties' @{ instance = @{ refPath = $COMP }; properties = @($n) }
  if ($r -match '"returnValue":"(.*)"}\s*$') { return ($Matches[1] -replace '\\"','"') }
  return "UNREADABLE"
}
function Set-Pause([bool]$v) {
  # NB: in a PowerShell single-quoted string a double quote is just a double quote.
  # Writing '""x""' here would send literal doubled quotes and the tool rejects it.
  $j = '{"bPauseAnims":' + $v.ToString().ToLower() + '}'
  $r = Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'set_properties' `
        @{ instance = @{ refPath = $COMP }; values = $j }
  Write-Output ("    set_properties($j) -> " + ($r -replace '\s+',' '))
}
function Shoot([string]$path, $cam) {
  $raw = Invoke-UE 'EditorToolset.EditorAppToolset' 'CaptureViewport' `
    @{ captureTransform = $cam; annotations = @{ gridSpacing=0; gridExtent=0; gridHeight=0; classFilter=$null } }
  $inner = ($raw | ConvertFrom-Json).returnValue
  if ($inner -is [string]) { $inner = $inner | ConvertFrom-Json }
  [IO.File]::WriteAllBytes($path, [Convert]::FromBase64String($inner.image.data))
}

Invoke-UE 'EditorToolset.EditorAppToolset' 'StartPIE' `
  @{ options = @{ bSimulate = $false; playMode = 'PlayMode_InViewPort'; warmupSeconds = 3 } } | Out-Null
Start-Sleep -Seconds 3
Write-Output ("bPauseAnims at start = " + (Get-Prop 'bPauseAnims'))

# wait for him to hold still
$last = ''; $run = 0; $t = $null
for ($i = 0; $i -lt 45; $i++) {
  $c = Get-Tf
  $k = '{0:F2}|{1:F2}|{2:F2}' -f $c.location.x, $c.location.y, $c.location.z
  if ($k -eq $last) { $run++ } else { $run = 0 }
  $last = $k; $t = $c
  if ($run -ge 3) { break }
  Start-Sleep -Milliseconds 350
}
$yaw = [double]$t.rotation.yaw
Write-Output ('HELD STILL at ({0:N2},{1:N2},{2:N2}) yaw={3:N2}' -f $t.location.x,$t.location.y,$t.location.z,$yaw)

$D = 200.0
$a  = ($yaw + 50) * [Math]::PI / 180.0
$cam = @{
  location = @{ x = [double]$t.location.x + $D*[Math]::Cos($a);
               y = [double]$t.location.y + $D*[Math]::Sin($a);
               z = [double]$t.location.z + $D*0.122 }
  rotation = @{ pitch = -7.0; yaw = ($yaw + 230) % 360; roll = 0 }
  scale    = @{ x = 1; y = 1; z = 1 }
}
Write-Output ('CAMERA x={0:N1} y={1:N1} z={2:N1} yaw={3:N1}' -f $cam.location.x,$cam.location.y,$cam.location.z,$cam.rotation.yaw)

# ---- PAIR P: pose FROZEN (noise floor) ----
Set-Pause $true
Start-Sleep -Milliseconds 600
Write-Output ("bPauseAnims now = " + (Get-Prop 'bPauseAnims'))
$pA="$SHOTS\G1_paused_a.png"; $pB="$SHOTS\G2_paused_b.png"
$t0=Get-Date; Shoot $pA $cam; $t1=Get-Date; Shoot $pB $cam; $t2=Get-Date
$mA=Get-Tf; $mB=Get-Tf
$driftP = [Math]::Sqrt([Math]::Pow($mA.location.x-$mB.location.x,2)+[Math]::Pow($mA.location.y-$mB.location.y,2)+[Math]::Pow($mA.location.z-$mB.location.z,2))
Write-Output ('PAUSED  pair: gap A={0:N2}s  gap B={1:N2}s  drift={2:N2} cm' -f ($t1-$t0).TotalSeconds,($t2-$t1).TotalSeconds,$driftP)

# ---- PAIR U: pose RUNNING ----
Set-Pause $false
Start-Sleep -Milliseconds 600
Write-Output ("bPauseAnims now = " + (Get-Prop 'bPauseAnims'))
$uA="$SHOTS\G3_live_a.png"; $uB="$SHOTS\G4_live_b.png"
$t0=Get-Date; Shoot $uA $cam; $t1=Get-Date; Shoot $uB $cam; $t2=Get-Date
$mA=Get-Tf; $mB=Get-Tf
$driftU = [Math]::Sqrt([Math]::Pow($mA.location.x-$mB.location.x,2)+[Math]::Pow($mA.location.y-$mB.location.y,2)+[Math]::Pow($mA.location.z-$mB.location.z,2))
Write-Output ('LIVE    pair: gap A={0:N2}s  gap B={1:N2}s  drift={2:N2} cm' -f ($t1-$t0).TotalSeconds,($t2-$t1).TotalSeconds,$driftU)

Set-Pause $false
Invoke-UE 'EditorToolset.EditorAppToolset' 'StopPIE' @{} | Out-Null
Write-Output 'PIE stopped (bPauseAnims restored to false)'

Write-Output ''
Write-Output '=== POSE FROZEN  == pure noise floor of this scene ==='
& pwsh -NoProfile -File E:\GNight\_staging\imgdiff.ps1 -A $pA -B $pB | Select-String 'DiffPercent'
Write-Output ''
Write-Output '=== POSE RUNNING == noise + pose travel ==='
& pwsh -NoProfile -File E:\GNight\_staging\imgdiff.ps1 -A $uA -B $uB | Select-String 'DiffPercent'
