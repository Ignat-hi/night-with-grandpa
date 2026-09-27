param([string]$Tag='mv')
. "$PSScriptRoot\eo.ps1"
$dir='E:\GNight\Research\shots'

function Grab([string]$out,[double]$x,[double]$y,[double]$z,[double]$p,[double]$yw,[string]$cf) {
  $tr=@{location=@{x=$x;y=$y;z=$z};rotation=@{pitch=$p;yaw=$yw;roll=0};scale=@{x=1;y=1;z=1}}
  $ann=@{gridSpacing=0;gridExtent=0;gridHeight=0;classFilter=$cf}
  $raw=Invoke-UE 'EditorToolset.EditorAppToolset' 'CaptureViewport' @{captureTransform=$tr;annotations=$ann}
  $inner=($raw|ConvertFrom-Json).returnValue
  if ($inner -is [string]) { $inner=$inner|ConvertFrom-Json }
  if (-not $inner.image.data) { Write-Output "FAIL $out"; return }
  [IO.File]::WriteAllBytes($out,[Convert]::FromBase64String($inner.image.data))
  Write-Output ("OK {0} {1}B labeled={2}" -f (Split-Path $out -Leaf),(Get-Item $out).Length,($inner.labeledActors|Measure-Object).Count)
}

$t='/Game/GrandpaNight/Maps/UEDPIE_0_L_FactoryNight.L_FactoryNight:PersistentLevel.BP_Threat_C_0'
foreach ($k in 1..3) {
  $l=(Ue $script:TS_ACTOR 'get_actor_transform' @{actor=@{refPath=$t}} | ConvertFrom-Json).returnValue.location
  Write-Output ("live loc = {0:N1} {1:N1} {2:N1}" -f $l.x,$l.y,$l.z)
  Grab "$dir\eo_${Tag}_$k.png" -1500 1500 700 -7.0 137.0 $null
  Start-Sleep -Seconds 5
}

