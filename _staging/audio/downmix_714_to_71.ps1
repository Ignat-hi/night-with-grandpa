param(
    [Parameter(Mandatory = $true)][string]$InFile,     # 12-channel 7.1.4 WAV
    [Parameter(Mandatory = $true)][string]$OutFile,    # 8-channel 7.1 WAV
    [double]$HeightToSurround = 0.5,                    # -6.0 dB
    [double]$TopFrontToRear = 1.0                       # Lts->Lb, Rts->Rb unity
)

# 7.1.4 (Halo output order) : 0 L  1 R  2 C  3 LFE  4 Ls  5 Rs  6 Lb  7 Rb  8 Lts  9 Rts  10 Ltm  11 Rtm
# 7.1   output order         : 0 L  1 R  2 C  3 LFE  4 Ls  5 Rs  6 Lb  7 Rb
#
# Explicit, documented matrix (no energy addition, so the bed stays intact):
#   L   = L                     C    = C
#   R   = R                     LFE  = LFE
#   Ls  = Ls  + h * Ltm         Rs   = Rs  + h * Rtm      (top-rear folded into surrounds)
#   Lb  = Lb  + t * Lts         Rb   = Rb  + t * Rts      (top-front folded into rears)
# h = HeightToSurround, t = TopFrontToRear.  7.1.4-only channels (Lts/Rts/Ltm/Rtm) are consumed.

$b = [System.IO.File]::ReadAllBytes($InFile)
$pos = 12; $fmt = $null; $dataOff = -1; $dataLen = 0
while ($pos + 8 -le $b.Length) {
    $id = [System.Text.Encoding]::ASCII.GetString($b, $pos, 4)
    $sz = [BitConverter]::ToInt32($b, $pos + 4)
    if ($id -eq 'fmt ') { $fmt = @{ f = [BitConverter]::ToInt16($b, $pos + 8); ch = [int][BitConverter]::ToInt16($b, $pos + 10); r = [BitConverter]::ToInt32($b, $pos + 12); bits = [int][BitConverter]::ToInt16($b, $pos + 22) } }
    elseif ($id -eq 'data') { $dataOff = $pos + 8; $dataLen = $sz; break }
    $pos += 8 + $sz + ($sz % 2)
}
if ($fmt.ch -ne 12) { throw "expected 12 channels, got $($fmt.ch)" }
$bps = [int]($fmt.bits / 8)
$frames = [int]($dataLen / (12 * $bps))
$isFloat = ($fmt.f -eq 3)
Write-Output "INPUT : $InFile"
Write-Output "  $($fmt.ch) ch, $($fmt.r) Hz, $($fmt.bits) bit, $frames frames ($([Math]::Round($frames / $fmt.r, 3)) s)"

function GetSample([byte[]]$bb, [int]$o, [int]$bits, [bool]$fl) {
    if ($fl) { return [double][BitConverter]::ToSingle($bb, $o) }
    switch ($bits) {
        16 { return [double][BitConverter]::ToInt16($bb, $o) / 32768.0 }
        24 {
            $v = [int]$bb[$o] -bor ([int]$bb[$o + 1] -shl 8) -bor ([int]$bb[$o + 2] -shl 16)
            if ($v -ge 8388608) { $v -= 16777216 }
            return $v / 8388608.0
        }
        32 { return [double][BitConverter]::ToInt32($bb, $o) / 2147483648.0 }
        default { return 0.0 }
    }
}

$outBits = 24
$ob = $frames * 8 * 3
$ms = New-Object System.IO.MemoryStream
$bw = New-Object System.IO.BinaryWriter($ms)
$bw.Write([char[]]'RIFF'); $bw.Write([int](36 + $ob))
$bw.Write([char[]]'WAVE'); $bw.Write([char[]]'fmt ')
$bw.Write([int]16); $bw.Write([int16]1); $bw.Write([int16]8)
$bw.Write([int]$fmt.r); $bw.Write([int]($fmt.r * 8 * 3)); $bw.Write([int16]24); $bw.Write([int16]8)
$bw.Write([char[]]'data'); $bw.Write([int]$ob)

$buf = New-Object byte[] 3
$maxIn = 0.0; $maxOut = 0.0
for ($i = 0; $i -lt $frames; $i++) {
    $base = $dataOff + $i * (12 * $bps)
    $v = New-Object 'double[]' 12
    for ($c = 0; $c -lt 12; $c++) {
        $v[$c] = GetSample $b ($base + $c * $bps) $fmt.bits $isFloat
        $a = [Math]::Abs($v[$c]); if ($a -gt $maxIn) { $maxIn = $a }
    }
    $o = New-Object 'double[]' 8
    $o[0] = $v[0]
    $o[1] = $v[1]
    $o[2] = $v[2]
    $o[3] = $v[3]
    $o[4] = $v[4] + $HeightToSurround * $v[10]
    $o[5] = $v[5] + $HeightToSurround * $v[11]
    $o[6] = $v[6] + $TopFrontToRear * $v[8]
    $o[7] = $v[7] + $TopFrontToRear * $v[9]
    for ($c = 0; $c -lt 8; $c++) {
        $a = [Math]::Abs($o[$c]); if ($a -gt $maxOut) { $maxOut = $a }
        $q = [Math]::Max(-8388608.0, [Math]::Min(8388607.0, [Math]::Round($o[$c] * 8388608.0)))
        $iv = [int]$q
        $buf[0] = [byte]($iv -band 0xFF)
        $buf[1] = [byte](($iv -shr 8) -band 0xFF)
        $buf[2] = [byte](($iv -shr 16) -band 0xFF)
        $bw.Write($buf)
    }
}
$bw.Flush()
[System.IO.File]::WriteAllBytes($OutFile, $ms.ToArray())
$db = { param($x) if ($x -gt 1e-12) { 20 * [Math]::Log10($x) } else { -999 } }
Write-Output "OUTPUT: $OutFile"
Write-Output "  8 ch (7.1), $($fmt.r) Hz, 24-bit, $([Math]::Round($frames / $fmt.r, 3)) s, $($ms.Length) bytes"
Write-Output ("  input  max |s| : {0:N2} dBFS" -f (& $db $maxIn))
Write-Output ("  output max |s| : {0:N2} dBFS" -f (& $db $maxOut))
