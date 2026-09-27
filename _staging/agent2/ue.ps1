# agent2/ue.ps1 — thin call + capture helper for the UE 5.8 MCP bridge.
. E:\GNight\_staging\unreal_mcp_lib.ps1

$script:BP  = 'editor_toolset.toolsets.blueprint.BlueprintTools'
$script:OBJ = 'editor_toolset.toolsets.object.ObjectTools'
$script:AST = 'editor_toolset.toolsets.asset.AssetTools'
$script:APP = 'EditorToolset.EditorAppToolset'
$script:ACT = 'editor_toolset.toolsets.actor.ActorTools'
$script:SHOTDIR = 'E:\GNight\Research\shots'

function U ($toolset, $tool, $a) { Invoke-UE $toolset $tool $a }

# Call a tool and dump raw text to a file (keeps context small).
function Uq ($toolset, $tool, $a, $outFile) {
  $r = Invoke-UE $toolset $tool $a
  if ($outFile) { $r | Out-File -FilePath $outFile -Encoding utf8 }
  $r
}

# CaptureViewport -> PNG on disk. Optional explicit camera transform.
function Grab ($pngPath, $tr, $waitMs = 0) {
  if (-not (Test-Path -LiteralPath $script:SHOTDIR)) { New-Item -ItemType Directory -Path $script:SHOTDIR | Out-Null }
  $a = @{
    annotations = @{ gridSpacing = 0; gridExtent = 0; gridHeight = 0; maxLabelDistance = 0; classFilter = $null; maxLabels = 0 }
    bShowUI = $false
  }
  if ($tr) {
    $a['captureTransform'] = @{
      location   = @{ x = $tr[0]; y = $tr[1]; z = $tr[2] }
      rotation   = @{ pitch = $tr[3]; yaw = $tr[4]; roll = $tr[5] }
      scale      = @{ x = 1; y = 1; z = 1 }
    }
  }
  if ($waitMs -gt 0) { Start-Sleep -Milliseconds $waitMs }
  $r = Invoke-UE $script:APP 'CaptureViewport' $a
  $j = $r | ConvertFrom-Json
  $b64 = $j.returnValue.image.data
  if (-not $b64) { $b64 = $j.image.data }
  if (-not $b64) { throw "no image in CaptureViewport payload: $($r.Substring(0,[Math]::Min(400,$r.Length)))" }
  if ($b64 -match '^data:image') { $b64 = ($b64 -split ',', 2)[1] }
  [IO.File]::WriteAllBytes($pngPath, [Convert]::FromBase64String($b64))
  [pscustomobject]@{
    path  = $pngPath
    bytes = (Get-Item $pngPath).Length
    cam   = ("{0},{1},{2} / {3},{4},{5}" -f $j.returnValue.cameraLocation.x, $j.returnValue.cameraLocation.y, $j.returnValue.cameraLocation.z, $j.returnValue.cameraRotation.pitch, $j.returnValue.cameraRotation.yaw, $j.returnValue.cameraRotation.roll)
    fov   = $j.returnValue.cameraFOV
  }
}

# Pixel diff between two PNGs. Returns changed-pixel stats.
function DiffPng ($a, $b, $threshold = 12) {
  Add-Type -AssemblyName System.Drawing
  $ia = [System.Drawing.Bitmap]::FromFile($a)
  $ib = [System.Drawing.Bitmap]::FromFile($b)
  try {
    if ($ia.Width -ne $ib.Width -or $ia.Height -ne $ib.Height) {
      return [pscustomobject]@{ error = "size mismatch $($ia.Width)x$($ia.Height) vs $($ib.Width)x$($ib.Height)" }
    }
    $w = $ia.Width; $h = $ia.Height
    $ra = $ia.LockBits((New-Object Drawing.Rectangle 0,0,$w,$h), 'ReadOnly', 'Format32bppArgb')
    $rb = $ib.LockBits((New-Object Drawing.Rectangle 0,0,$w,$h), 'ReadOnly', 'Format32bppArgb')
    try {
      $ba = New-Object byte[] ($ra.Stride * $h)
      $rb2 = New-Object byte[] ($rb.Stride * $h)
      [Runtime.InteropServices.Marshal]::Copy($ra.Scan0, $ba, 0, $ba.Length)
      [Runtime.InteropServices.Marshal]::Copy($rb.Scan0, $rb2, 0, $rb2.Length)
      $changed = 0; $sumDelta = 0L
      for ($y = 0; $y -lt $h; $y++) {
        $ro = $y * $ra.Stride
        for ($x = 0; $x -lt $w; $x++) {
          $i = $ro + $x * 4
          $db = [Math]::Abs([int]$ba[$i]   - [int]$rb2[$i])
          $dg = [Math]::Abs([int]$ba[$i+1] - [int]$rb2[$i+1])
          $dr = [Math]::Abs([int]$ba[$i+2] - [int]$rb2[$i+2])
          $d = [Math]::Max($db, [Math]::Max($dg, $dr))
          $sumDelta += $d
          if ($d -ge $threshold) { $changed++ }
        }
      }
      $total = $w * $h
      [pscustomobject]@{
        width = $w; height = $h
        totalPixels = $total
        changedPixels = $changed
        pctChanged = [Math]::Round(100.0 * $changed / $total, 3)
        meanAbsDelta = [Math]::Round($sumDelta / $total, 4)
        threshold = $threshold
      }
    } finally { $ia.UnlockBits($ra); $ib.UnlockBits($rb) }
  } finally { $ia.Dispose(); $ib.Dispose() }
}
