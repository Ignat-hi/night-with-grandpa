# agent2/imgtool.ps1 — gate-frame analysis: silhouette bbox, interior change, side-light split.
Add-Type -AssemblyName System.Drawing

function Load-Bitmap ($path) {
  $bmp = [System.Drawing.Bitmap]::FromFile($path)
  $rect = New-Object Drawing.Rectangle 0,0,$bmp.Width,$bmp.Height
  $d = $bmp.LockBits($rect, 'ReadOnly', 'Format32bppArgb')
  $buf = New-Object byte[] ($d.Stride * $bmp.Height)
  [Runtime.InteropServices.Marshal]::Copy($d.Scan0, $buf, 0, $buf.Length)
  $bmp.UnlockBits($d)
  $ps = [pscustomobject]@{ W = $bmp.Width; H = $bmp.Height; Stride = $d.Stride; Buf = $buf; Bmp = $bmp }
  $ps
}

function Compare-Frames {
  <# Two frames, same size.
     Returns: total, changed, pct, meanDelta, bbox of changed region, INTERIOR changed count
     (changed pixels at least $Erode px inside the changed mask -> limb/torso motion, not
     silhouette sweep from translation), and left/right luminance split inside the mask. #>
  param($PathA, $PathB, [int]$Threshold = 12, [int]$Erode = 10)

  $A = Load-Bitmap $PathA
  $B = Load-Bitmap $PathB
  if ($A.W -ne $B.W -or $A.H -ne $B.H) {
    $A.Bmp.Dispose(); $B.Bmp.Dispose()
    return [pscustomobject]@{ error = "size mismatch $($A.W)x$($A.H) vs $($B.W)x$($B.H)" }
  }
  $w = $A.W; $h = $A.H; $n = $w * $h
  $ba = $A.Buf; $bb = $B.Buf
  $mask = New-Object byte[] $n
  $lumA = New-Object double[] $n
  $changed = 0; $sum = 0L
  $minX = $w; $maxX = -1; $minY = $h; $maxY = -1
  for ($y = 0; $y -lt $h; $y++) {
    $ro = $y * $A.Stride; $ri = $y * $w
    for ($x = 0; $x -lt $w; $x++) {
      $i = $ro + $x * 4
      $d = [Math]::Max([Math]::Abs([int]$ba[$i] - [int]$bb[$i]),
            [Math]::Max([Math]::Abs([int]$ba[$i+1] - [int]$bb[$i+1]),
                        [Math]::Abs([int]$ba[$i+2] - [int]$bb[$i+2])))
      $lumA[$ri + $x] = 0.299 * $ba[$i] + 0.587 * $ba[$i+1] + 0.114 * $ba[$i+2]
      $sum += $d
      if ($d -ge $Threshold) {
        $mask[$ri + $x] = 1; $changed++
        if ($x -lt $minX) { $minX = $x }; if ($x -gt $maxX) { $maxX = $x }
        if ($y -lt $minY) { $minY = $y }; if ($y -gt $maxY) { $maxY = $y }
      }
    }
  }
  # erode the mask by $Erode px (chebyshev) to isolate interior change
  $interior = 0
  for ($y = $Erode; $y -lt $h - $Erode; $y++) {
    $ro = $y * $A.Stride; $ri = $y * $w
    for ($x = $Erode; $x -lt $w - $Erode; $x++) {
      if ($mask[$ri + $x] -eq 1) {
        $ok = $true
        for ($k = -$Erode; $k -le 0 -and $ok; $k += $Erode) {
          if ($mask[$ri + $x + $k] -eq 0 -or $mask[$ri + $w * $k + $x] -eq 0) { $ok = $false }
        }
        if ($ok) { $interior++ }
      }
    }
  }
  # luminance split over the mask of frame A
  $sumL = 0.0; $nL = 0; $sumR = 0.0; $nR = 0
  if ($maxX -ge 0) {
    $mid = [int](($minX + $maxX) / 2)
    for ($y = $minY; $y -le $maxY; $y++) {
      $ri = $y * $w
      for ($x = $minX; $x -le $maxX; $x++) {
        if ($mask[$ri + $x] -eq 1) {
          if ($x -lt $mid) { $sumL += $lumA[$ri + $x]; $nL++ } else { $sumR += $lumA[$ri + $x]; $nR++ }
        }
      }
    }
  }
  $A.Bmp.Dispose(); $B.Bmp.Dispose()
  $res = [ordered]@{
    width = $w; height = $h; totalPixels = $n
    changedPixels = $changed
    pctChanged = [Math]::Round(100.0 * $changed / $n, 3)
    meanAbsDelta = [Math]::Round($sum / $n, 4)
    threshold = $Threshold
    maskBBox = if ($maxX -ge 0) { "$minX,$minY - $maxX,$maxY" } else { 'none' }
    maskHeightPx = if ($maxY -ge 0) { $maxY - $minY + 1 } else { 0 }
    maskHeightPctOfFrame = if ($maxY -ge 0) { [Math]::Round(100.0 * ($maxY - $minY + 1) / $h, 2) } else { 0 }
    interiorChangedPixels = $interior
    pctInteriorOfFrame = [Math]::Round(100.0 * $interior / $n, 3)
    erodePx = $Erode
    meanLumLeft =  if ($nL) { [Math]::Round($sumL / $nL, 2) } else { 0 }
    meanLumRight = if ($nR) { [Math]::Round($sumR / $nR, 2) } else { 0 }
    lumSplitRatio = if ($nR -gt 0) { [Math]::Round(($sumL / [Math]::Max($nL,1)) / [Math]::Max(($sumR / $nR), 0.01), 3) } else { 0 }
  }
  [pscustomobject]$res
}
