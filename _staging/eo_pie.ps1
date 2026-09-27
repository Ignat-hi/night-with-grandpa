param([string]$Tag = 'f1')
. "$PSScriptRoot\eo.ps1"
$dir = 'E:\GNight\Research\shots'
if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }

function Grab([string]$out,[double]$x,[double]$y,[double]$z,[double]$p,[double]$yw) {
  $tr = @{ location=@{x=$x;y=$y;z=$z}; rotation=@{pitch=$p;yaw=$yw;roll=0}; scale=@{x=1;y=1;z=1} }
  $ann = @{ gridSpacing=0; gridExtent=0; gridHeight=0; classFilter=$null }
  $raw = Invoke-UE 'EditorToolset.EditorAppToolset' 'CaptureViewport' @{ captureTransform=$tr; annotations=$ann }
  $inner = ($raw | ConvertFrom-Json).returnValue
  if ($inner -is [string]) { $inner = $inner | ConvertFrom-Json }
  if (-not $inner.image.data) { Write-Output "FAIL $out"; return $null }
  [IO.File]::WriteAllBytes($out, [Convert]::FromBase64String($inner.image.data))
  Write-Output ("OK {0}  {1} bytes  cam={2},{3},{4}  labeled={5}" -f (Split-Path $out -Leaf), (Get-Item $out).Length, $inner.cameraLocation.x, $inner.cameraLocation.y, $inner.cameraLocation.z, ($inner.labeledActors|Measure-Object).Count)
}

"PIE running: " + (Ue $script:TS_APP 'IsPIERunning' @{})
$r = Ue $script:TS_APP 'StartPIE' @{ options=@{ bSimulate=$true; playMode='PlayMode_Simulate'; warmupSeconds=3.0 } }
"StartPIE -> $r"
Start-Sleep -Seconds 4
"PIE running now: " + (Ue $script:TS_APP 'IsPIERunning' @{})

# Camera overlooking the NW quadrant where the threat spawns (-5600,5600,96)
$cx=-2000.0; $cy=2000.0; $cz=1500.0; $cp=-15.4; $cyw=135.0
Grab "$dir\eo_${Tag}_A.png" $cx $cy $cz $cp $cyw
Start-Sleep -Seconds 8
Grab "$dir\eo_${Tag}_B.png" $cx $cy $cz $cp $cyw
Start-Sleep -Seconds 8
Grab "$dir\eo_${Tag}_C.png" $cx $cy $cz $cp $cyw

"--- GetVisibleActors ---"
$va = Ue $script:TS_APP 'GetVisibleActors' @{}
$va | Out-File "E:\GNight\_staging\eo_visible_$Tag.json" -Encoding utf8
$va.ToString().Substring(0,[math]::Min(1200,$va.Length))
