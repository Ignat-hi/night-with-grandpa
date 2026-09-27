# gpa_burst.ps1 — clean, label-free burst captures of Grandpa (eyes-gate for the anim fix)
$ErrorActionPreference = 'Continue'
. "E:\GNight\_staging\unreal_mcp_lib.ps1"

$outDir = "E:\GNight\_staging\shots"
New-Item -ItemType Directory -Path $outDir -Force | Out-Null

# maxLabels = 0 -> no annotation labels at all (they were covering the subject)
$ann = @{ gridSpacing=0; gridExtent=0; gridHeight=0; maxLabelDistance=0; classFilter=$null; maxLabels=0 }

# Grandpa (BP_Threat_C_0) sits at the origin, 0,0,1. The gazebo SM_GAZEBO is also at
# ~the origin and is a closed shell, so the camera has to be outside it: back off
# along a diagonal and look back at the origin.
$views = @(
  @{ name='front';  loc=@{x=260;  y=0;    z=120}; rot=@{pitch=-4;  yaw=180; roll=0} },
  @{ name='side';   loc=@{x=0;    y=260;  z=120}; rot=@{pitch=-4;  yaw=270; roll=0} },
  @{ name='high';   loc=@{x=180;  y=180;  z=300}; rot=@{pitch=-22; yaw=225; roll=0} }
)

foreach ($v in $views) {
  $tr = @{ location=$v.loc; rotation=$v.rot; scale=@{x=1;y=1;z=1} }
  $raw = Invoke-UE 'EditorToolset.EditorAppToolset' 'CaptureViewport' @{ captureTransform=$tr; annotations=$ann; bShowUI=$false }
  $outer = $raw | ConvertFrom-Json
  $inner = $outer.returnValue
  if ($inner -is [string]) { $inner = $inner | ConvertFrom-Json }
  if (-not $inner.image.data) { Write-Output "FAIL $($v.name): no image"; continue }
  $bytes = [Convert]::FromBase64String($inner.image.data)
  $p = Join-Path $outDir ("gpa_clean_{0}.png" -f $v.name)
  [IO.File]::WriteAllBytes($p, $bytes)
  Write-Output ("  {0,-6} -> {1}  ({2:N0} bytes)" -f $v.name, $p, $bytes.Length)
}

Write-Output ""
Write-Output "=== now a TIME BURST from the front view, to see the pose change ==="
$tr = @{ location=@{x=260;y=0;z=120}; rotation=@{pitch=-4;yaw=180;roll=0}; scale=@{x=1;y=1;z=1} }
$hashes = @()
for ($i=1; $i -le 5; $i++) {
  $raw = Invoke-UE 'EditorToolset.EditorAppToolset' 'CaptureViewport' @{ captureTransform=$tr; annotations=$ann; bShowUI=$false }
  $outer = $raw | ConvertFrom-Json
  $inner = $outer.returnValue
  if ($inner -is [string]) { $inner = $inner | ConvertFrom-Json }
  $bytes = [Convert]::FromBase64String($inner.image.data)
  $p = Join-Path $outDir ("gpa_burst_{0}.png" -f $i)
  [IO.File]::WriteAllBytes($p, $bytes)
  $md5 = [BitConverter]::String((Get-FileHash $p -Algorithm MD5).Hash).Replace('-','')
  $hashes += $md5
  Write-Output ("  burst {0}: {1,8:N0} bytes  md5={2}" -f $i, $bytes.Length, $md5.Substring(0,12))
  Start-Sleep -Milliseconds 700
}
$uniq = ($hashes | Select-Object -Unique).Count
Write-Output ""
Write-Output ("  distinct frames out of 5: {0}" -f $uniq)
if ($uniq -ge 2) { Write-Output "  => the rendered image CHANGES between captures (pose is animating, or the scene is live)." }
else { Write-Output "  => frames are byte-identical: nothing is moving." }
