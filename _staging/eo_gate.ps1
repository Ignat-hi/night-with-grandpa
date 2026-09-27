param([string]$Lvl)
. "$PSScriptRoot\eo.ps1"
$dir='E:\GNight\Research\shots'

function Shot([string]$out,[double]$cx,[double]$cy,[double]$cz,[double]$pit,[double]$yaw) {
  $tr=@{location=@{x=$cx;y=$cy;z=$cz};rotation=@{pitch=$pit;yaw=$yaw;roll=0};scale=@{x=1;y=1;z=1}}
  # valid class path that matches nothing in frame -> labeled=0, clean plate
  $ann=@{gridSpacing=0;gridExtent=0;gridHeight=0;classFilter='/Script/Engine.SkeletalMeshActor'}
  $raw=Invoke-UE 'EditorToolset.EditorAppToolset' 'CaptureViewport' @{captureTransform=$tr;annotations=$ann}
  $inner=($raw|ConvertFrom-Json).returnValue
  if ($inner -is [string]) { $inner=$inner|ConvertFrom-Json }
  if (-not $inner.image.data) { Write-Output "FAIL $out"; return }
  [IO.File]::WriteAllBytes($out,[Convert]::FromBase64String($inner.image.data))
  $b=[IO.File]::ReadAllBytes($out)
  $w=[int]$b[16]*16777216+[int]$b[17]*65536+[int]$b[18]*256+[int]$b[19]
  $h=[int]$b[20]*16777216+[int]$b[21]*65536+[int]$b[22]*256+[int]$b[23]
  Write-Output ("OK {0}  {1}x{2}  {3} B  labeled={4}  cam=({5},{6},{7}) p{8} y{9}" -f (Split-Path $out -Leaf),$w,$h,$b.Length,($inner.labeledActors|Measure-Object).Count,$cx,$cy,$cz,$pit,$yaw)
}

if ($Lvl -eq 'park') {
  Shot "$dir\EO_GATE_L_ParkNight.png" 74.0 74.0 146.0 0.0 -135.0
} else {
  Shot "$dir\EO_GATE_L_FactoryNight.png" -5526.0 5526.0 146.0 0.0 135.0
}
