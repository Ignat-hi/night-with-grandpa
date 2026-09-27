param([Parameter(Mandatory=$true,ValueFromRemainingArguments=$true)][string[]]$Names)

$ErrorActionPreference = "Stop"
$srcDir = "E:\GNight\Saved\shots"
$dstDir = "E:\GNight\_staging\shots"
Add-Type -AssemblyName System.Drawing

foreach ($n in $Names) {
    $src = Join-Path $srcDir "$n.txt"
    $dst = Join-Path $dstDir "$n.png"
    if (-not (Test-Path -LiteralPath $src)) { "MISSING $n"; continue }
    try {
        $b64 = (Get-Content -LiteralPath $src -Raw).Trim()
        [System.IO.File]::WriteAllBytes($dst, [Convert]::FromBase64String($b64))
    } catch { "B64FAIL $n : $($_.Exception.Message)"; continue }
    if (-not (Test-Path -LiteralPath $dst)) { "NOWRITE $n"; continue }
    try {
        $bmp = New-Object System.Drawing.Bitmap($dst)
        $w = $bmp.Width; $h = $bmp.Height
        $rect = New-Object System.Drawing.Rectangle(0, 0, $w, $h)
        $data = $bmp.LockBits($rect, [System.Drawing.Imaging.ImageLockMode]::ReadOnly, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
        $stride = $data.Stride
        $buf = New-Object byte[] ($stride * $h)
        [System.Drawing.Marshal]::Copy($data.Scan0, $buf, 0, $buf.Length)
        $bmp.UnlockBits($data)
        [double]$sum = 0.0; $mn = 255.0; $mx = 0.0; [long]$n2 = 0
        [int]$nearBlack = 0
        for ($y = 0; $y -lt $h; $y += 2) {
            $row = $y * $stride
            for ($x = 0; $x -lt $w; $x += 2) {
                $i = $row + $x * 4
                $bl = $buf[$i]; $g = $buf[$i + 1]; $r = $buf[$i + 2]
                $lum = 0.2126 * $r + 0.7152 * $g + 0.0722 * $bl
                $sum += $lum; $n2++
                if ($lum -lt $mn) { $mn = $lum }
                if ($lum -gt $mx) { $mx = $lum }
                if ($r -eq 0 -and $g -eq 0 -and $bl -eq 0) { $nearBlack++ }
            }
        }
        $mean = if ($n2 -gt 0) { $sum / $n2 } else { 0 }
        $pctBlack = if ($n2 -gt 0) { 100.0 * $nearBlack / $n2 } else { 0 }
        "{0} | {1}x{2} | min={3:N1} max={4:N1} mean={5:N2} pureBlack={6:N1}%" -f $n, $w, $h, $mn, $mx, $mean, $pctBlack
        $bmp.Dispose()
    } catch { "PNGFAIL $n : $($_.Exception.Message)" }
}
