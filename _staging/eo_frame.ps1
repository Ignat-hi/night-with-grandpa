param([string]$Lvl)
. "$PSScriptRoot\eo.ps1"
$dir='E:\GNight\Research\shots'
$probe='E:\GNight\_staging\eo_probe'

function Grab([string]$out,[double]$x,[double]$y,[double]$z,[double]$p,[double]$yw) {
  $tr=@{location=@{x=$x;y=$y;z=$z};rotation=@{pitch=$p;yaw=$yw;roll=0};scale=@{x=1;y=1;z=1}}
  $ann=@{gridSpacing=0;gridExtent=0;gridHeight=0;classFilter=$null}
  $raw=Invoke-UE 'EditorToolset.EditorAppToolset' 'CaptureViewport' @{captureTransform=$tr;annotations=$ann}
  $inner=($raw|ConvertFrom-Json).returnValue
  if ($inner -is [string]) { $inner=$inner|ConvertFrom-Json }
  if (-not $inner.image.data) { return $null }
  [IO.File]::WriteAllBytes($out,[Convert]::FromBase64String($inner.image.data))
  return $out
}

if ($Lvl -eq 'park') {
  $tx=0.0; $ty=0.0; $tz=96.0; $yaw=45.0
} else {
  $tx=-5600.0; $ty=5600.0; $tz=96.0; $yaw=225.0
}
$lookZ = $tz + 50.0
"target=($tx,$ty,$tz) yaw=$yaw  lookZ=$lookZ"
$a=[math]::PI/180.0
foreach ($d in @(85,95,105,120)) {
  $cx = $tx + $d*[math]::Cos($yaw*$a)
  $cy = $ty + $d*[math]::Sin($yaw*$a)
  $cz = $lookZ
  $dirx = $tx-$cx; $diry = $ty-$cy; $dirz = $lookZ-$cz
  $h = [math]::Sqrt($dirx*$dirx+$diry*$diry)
  $yawc = [math]::Atan2($diry,$dirx)/$a
  
  $pitc = [math]::Atan2($dirz,$h)/$a
  $f = "$probe\${Lvl}_d$d.png"
  $null = Grab $f $cx $cy $cz $pitc $yawc
  if (Test-Path $f) {
    $m = & "$PSScriptRoot\imgdiff.ps1" -A $f -B $f
    $hh = ($m | Where-Object { $_ -like 'SubjectBoxHeightPct=*' }) -replace 'SubjectBoxHeightPct=',''
    $mw = ($m | Where-Object { $_ -like 'SubjectBoxWidthPct=*' })  -replace 'SubjectBoxWidthPct=',''
    $ml = ($m | Where-Object { $_ -like 'MeanLumaA=*' })          -replace 'MeanLumaA=',''
    "  d={0,4}cm  cam=({1,7:N0},{2,7:N0},{3,5:N0}) pitch={4,6:N1} yaw={5,6:N1}  H={6}%  W={7}%  luma={8}" -f $d,$cx,$cy,$cz,$pitc,$yawc,$hh,$mw,$ml
  }
}


