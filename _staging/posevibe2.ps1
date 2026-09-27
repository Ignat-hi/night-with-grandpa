# posevibe2.ps1 - decisive "is the pose animating?" test, drift-gated.
#
# bPauseAnims is a readable/writable UPROPERTY on USkeletalMeshComponent, so:
#   PAUSED pair  = this scene's pure TSR/AA noise floor (pose provably not advancing)
#   LIVE   pair  = noise + however far the pose travelled
# Grandpa's AI wanders, and each CaptureViewport costs ~1 s, so every pair is
# measured for actor translation and only translation-free pairs are accepted.
. E:\GNight\_staging\unreal_mcp_lib.ps1

$SHOTS = 'E:\GNight\Research\shots'
$COMP   = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0.CharacterMesh0'
$ACT    = '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0'
$DRIFT_MAX = 2.0     # cm of actor translation we tolerate in an accepted pair

function Get-Tf { (Invoke-UE 'editor_toolset.toolsets.actor.ActorTools' 'get_actor_transform' @{ actor = @{ refPath = $ACT } } | ConvertFrom-Json).returnValue }
function Get-Prop([string]$n) {
  $r = Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'get_properties' @{ instance = @{ refPath = $COMP }; properties = @($n) }
  if ($r -match '"returnValue":"(.*)"}\s*$') { return ($Matches[1] -replace '\\"','"') }
  return 'UNREADABLE'
}
function Set-Pause([bool]$v) {
  Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'set_properties' `
    @{ instance = @{ refPath = $COMP }; values = ('{"bPauseAnims":' + $v.ToString().ToLower() + '}') } | Out-Null
}
function Shoot([string]$path, $cam) {
  $raw = Invoke-UE 'EditorToolset.EditorAppToolset' 'CaptureViewport' `
    @{ captureTransform = $cam; annotations = @{ gridSpacing=0; gridExtent=0; gridHeight=0; classFilter=$null } }
  $inner = ($raw | ConvertFrom-Json).returnValue
  if ($inner -is [string]) { $inner = $inner | ConvertFrom-Json }
  [IO.File]::WriteAllBytes($path, [Convert]::FromBase64String($inner.image.data))
}
function Wait-Still {
  $last=''; $run=0; $t=$null
  for ($i=0; $i -lt 60; $i++) {
    $c = Get-Tf
    $k = '{0:F2}|{1:F2}|{2:F2}' -f $c.location.x,$c.location.y,$c.location.z
    if ($k -eq $last) { $run++ } else { $run=0 }
    $last=$k; $t=$c
    if ($run -ge 3) { return $t }
    Start-Sleep -Milliseconds 300
  }
  return $t
}
function Cam-For($t) {
  $D=130.0; $a=([double]$t.rotation.yaw + 50)*[Math]::PI/180.0
  return @{
    location = @{ x=[double]$t.location.x + $D*[Math]::Cos($a); y=[double]$t.location.y + $D*[Math]::Sin($a); z=[double]$t.location.z + $D*0.122 }
    rotation = @{ pitch=-7.0; yaw=([double]$t.rotation.yaw + 230) % 360; roll=0 }
    scale    = @{ x=1; y=1; z=1 }
  }
}
function Drift($a,$b) {
  [Math]::Sqrt([Math]::Pow($a.location.x-$b.location.x,2)+[Math]::Pow($a.location.y-$b.location.y,2)+[Math]::Pow($a.location.z-$b.location.z,2))
}
function Try-Pair([bool]$paused,[string]$pa,[string]$pb) {
  for ($try=1; $try -le 5; $try++) {
    $t = Wait-Still
    $cam = Cam-For $t
    # read the transform immediately before EACH capture so drift spans the whole window
    $g0 = Get-Date
    $tfA = Get-Tf
    Shoot $pa $cam
    $tfB = Get-Tf
    Shoot $pb $cam
    $tfC = Get-Tf
    $g2 = Get-Date
    $d = Drift $tfA $tfC
    $flag = if ($d -le $DRIFT_MAX) { 'ACCEPT' } else { 'reject' }
    Write-Host ('  try {0}: total={1:N2}s drift={2:N2}cm  {3}' -f $try, ($g2-$g0).TotalSeconds, $d, $flag)
    if ($d -le $DRIFT_MAX) { return $true }
  }
  return $false
}
function DiffPct($a,$b) {
  $o = & pwsh -NoProfile -File E:\GNight\_staging\imgdiff.ps1 -A $a -B $b
  ($o | Select-String 'DiffPercent') -replace '[^0-9.]',''
}

Invoke-UE 'EditorToolset.EditorAppToolset' 'StartPIE' `
  @{ options = @{ bSimulate=$false; playMode='PlayMode_InViewPort'; warmupSeconds=3 } } | Out-Null
Start-Sleep -Seconds 3
Write-Output ('start bPauseAnims = ' + (Get-Prop 'bPauseAnims'))

Write-Output '--- POSE FROZEN (noise floor) ---'
Set-Pause $true;  Start-Sleep -Milliseconds 500
Write-Host ('  bPauseAnims = ' + (Get-Prop 'bPauseAnims'))
$okP = Try-Pair $true "$SHOTS\H1_paused_a.png" "$SHOTS\H2_paused_b.png"

Write-Output '--- POSE RUNNING ---'
Set-Pause $false; Start-Sleep -Milliseconds 500
Write-Host ('  bPauseAnims = ' + (Get-Prop 'bPauseAnims'))
$okL = Try-Pair $false "$SHOTS\H3_live_a.png" "$SHOTS\H4_live_b.png"

Set-Pause $false
Invoke-UE 'EditorToolset.EditorAppToolset' 'StopPIE' @{} | Out-Null
Write-Output 'PIE stopped (bPauseAnims left false)'

Write-Output ''
if ($okP) { Write-Output ('NOISE FLOOR (frozen pose) DiffPercent = ' + (DiffPct "$SHOTS\H1_paused_a.png" "$SHOTS\H2_paused_b.png")) }
else     { Write-Output 'NOISE FLOOR: no drift-free pair obtained' }
if ($okL) { Write-Output ('POSE RUNNING      DiffPercent = ' + (DiffPct "$SHOTS\H3_live_a.png" "$SHOTS\H4_live_b.png")) }
else     { Write-Output 'POSE RUNNING: no drift-free pair obtained' }
