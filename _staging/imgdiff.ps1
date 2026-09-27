# Pixel-diff two PNGs. Reports % of pixels changed beyond a per-channel tolerance,
# plus the non-black subject bounding box so frame-fill % can be checked empirically.
# NOTE: bitmaps are copied into real byte[] via Marshal.Copy -- indexing an Int64
# Scan0 pointer in PowerShell silently returns the address itself, not a byte, which
# makes every comparison read identical garbage (a false 0% on any pair of images).
param(
  [Parameter(Mandatory=$true)][string]$A,
  [Parameter(Mandatory=$true)][string]$B,
  [int]$Tol = 12
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

$ia = [System.Drawing.Bitmap]::FromFile($A)
$ib = [System.Drawing.Bitmap]::FromFile($B)
if ($ia.Width -ne $ib.Width -or $ib.Height -ne $ib.Height) { throw "size mismatch $($ia.Width)x$($ia.Height) vs $($ib.Width)x$($ib.Height)" }

$w = $ia.Width; $h = $ia.Height
$rect = New-Object System.Drawing.Rectangle 0, 0, $w, $h
$fmt  = [System.Drawing.Imaging.PixelFormat]::Format32bppArgb

$ba = $ia.LockBits($rect, 'ReadOnly', $fmt)
$bb = $ib.LockBits($rect, 'ReadOnly', $fmt)
$stride = $ba.Stride
$bufA = New-Object byte[] ($stride * $h)
$bufB = New-Object byte[] ($stride * $h)
[System.Runtime.InteropServices.Marshal]::Copy($ba.Scan0, $bufA, 0, $bufA.Length)
[System.Runtime.InteropServices.Marshal]::Copy($bb.Scan0, $bufB, 0, $bufB.Length)
$ia.UnlockBits($ba); $ib.UnlockBits($bb)

$diff = 0; $total = $w * $h; $lumSum = 0.0
$minX = $w; $maxX = -1; $minY = $h; $maxY = -1

for ($y = 0; $y -lt $h; $y++) {
    $rowOff = $y * $stride
    for ($x = 0; $x -lt $w; $x++) {
        $o = $rowOff + ($x * 4)
        $aB = $bufA[$o]; $aG = $bufA[$o+1]; $aR = $bufA[$o+2]
        $bB = $bufB[$o]; $bG = $bufB[$o+1]; $bR = $bufB[$o+2]
        $l = 0.2126*$aR + 0.7152*$aG + 0.0722*$aB
        $lumSum += $l
        if ($l -gt 18) {
            if ($x -lt $minX) {$minX=$x}; if ($x -gt $maxX) {$maxX=$x}
            if ($y -lt $minY) {$minY=$y}; if ($y -gt $maxY) {$maxY=$y}
        }
        $d = [math]::Abs($aR-$bR) + [math]::Abs($aG-$bG) + [math]::Abs($aB-$bB)
        if ($d -gt $Tol) { $diff++ }
    }
}

$subjH = if ($maxY -ge $minY) { $maxY - $minY + 1 } else { 0 }
$subjW = if ($maxX -ge $minX) { $maxX - $minX + 1 } else { 0 }

$o2 = [pscustomobject]@{
    A                   = $A
    B                   = $B
    Size                = "${w}x${h}"
    DiffPixels          = $diff
    TotalPixels         = $total
    DiffPercent         = [math]::Round(100.0 * $diff / $total, 4)
    SubjectBox          = "x[$minX..$maxX] y[$minY..$maxY]"
    SubjectBoxPx        = "${subjW}x${subjH}"
    SubjectBoxHeightPct = [math]::Round(100.0 * $subjH / $h, 1)
    SubjectBoxWidthPct  = [math]::Round(100.0 * $subjW / $w, 1)
    MeanLumaA           = [math]::Round($lumSum / $total, 2)
    Tolerance           = $Tol
}
$o2.PSObject.Properties | ForEach-Object { "$($_.Name)=$($_.Value)" }
$ia.Dispose(); $ib.Dispose()
