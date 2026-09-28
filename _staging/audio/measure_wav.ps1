param(
    [Parameter(Mandatory = $true)][string]$Path,
    [int]$Oversample = 4
)

function ToDb([double]$lin) {
    if ($lin -le 1e-12) { return [double]::NegativeInfinity }
    return 20.0 * [Math]::Log10($lin)
}

$b = [System.IO.File]::ReadAllBytes($Path)

# ---- parse RIFF ----
$pos = 12; $fmt = $null; $dataOff = -1; $dataLen = 0
while ($pos + 8 -le $b.Length) {
    $id = [System.Text.Encoding]::ASCII.GetString($b, $pos, 4)
    $sz = [BitConverter]::ToInt32($b, $pos + 4)
    if ($id -eq 'fmt ') {
        $fmt = @{
            format   = [BitConverter]::ToInt16($b, $pos + 8)
            channels = [int][BitConverter]::ToInt16($b, $pos + 10)
            rate     = [BitConverter]::ToInt32($b, $pos + 12)
            bits     = [int][BitConverter]::ToInt16($b, $pos + 22)
        }
    } elseif ($id -eq 'data') { $dataOff = $pos + 8; $dataLen = $sz; break }
    $pos += 8 + $sz + ($sz % 2)
}
$code = @{ 1 = 'PCM int'; 3 = 'IEEE float' }
Write-Output "FILE     : $Path"
Write-Output "  format : $($fmt.format) ($($code[[int]$fmt.format]))  channels=$($fmt.channels)  rate=$($fmt.rate)  bits=$($fmt.bits)"
Write-Output "  bytes  : $($b.Length)"

$ch = $fmt.channels
$bpf = $ch * ($fmt.bits / 8)
$frames = [int]($dataLen / $bpf)
$secs = $frames / [double]$fmt.rate
Write-Output ("  frames : {0}   duration: {1:N3} s" -f $frames, $secs)
if ($frames -le 0) { Write-Output "  NO AUDIO DATA"; exit 1 }

# ---- decode whole file into per-channel double arrays ----
$data = New-Object 'double[]' ($frames * $ch)
$isFloat = ($fmt.format -eq 3)
$bps = [int]($fmt.bits / 8)
for ($i = 0; $i -lt $frames * $ch; $i++) {
    $o = $dataOff + $i * $bps
    if ($isFloat) { $data[$i] = [double][BitConverter]::ToSingle($b, $o) }
    elseif ($fmt.bits -eq 16) { $data[$i] = [double][BitConverter]::ToInt16($b, $o) / 32768.0 }
    elseif ($fmt.bits -eq 24) {
        $v = [int]$b[$o] -bor ([int]$b[$o + 1] -shl 8) -bor ([int]$b[$o + 2] -shl 16)
        if ($v -ge 8388608) { $v -= 16777216 }
        $data[$i] = $v / 8388608.0
    }
    elseif ($fmt.bits -eq 32) { $data[$i] = [double][BitConverter]::ToInt32($b, $o) / 2147483648.0 }
    else { $data[$i] = 0.0 }
}

# ---- sample peak per channel ----
$sp = New-Object 'double[]' $ch
for ($c = 0; $c -lt $ch; $c++) {
    $m = 0.0
    for ($i = 0; $i -lt $frames; $i++) { $a = [Math]::Abs($data[$i * $ch + $c]); if ($a -gt $m) { $m = $a } }
    $sp[$c] = $m
}

# ---- true peak per channel: Oversample x zero-stuff + windowed-sinc FIR ----
# NT must be large: a short windowed-sinc has poor stopband rejection and reports
# impossible (>0 dBFS) inter-sample overshoots. 160 taps/side + unity DC normalisation.
$NT = 160
$L = 2 * $NT + 1
$h = New-Object 'double[]' $L
$fc = 0.5 / $Oversample
$sum = 0.0
for ($k = -$NT; $k -le $NT; $k++) {
    $x = $k / [double]$Oversample
    if ([Math]::Abs($x) -lt 1e-12) { $s = 2.0 * $fc }
    else { $s = [Math]::Sin(2.0 * [Math]::PI * $fc * $x) / ([Math]::PI * $x) }
    $a = [Math]::Abs($x) / $NT
    $w = if ($a -le 1.0) { 0.54 + 0.46 * [Math]::Cos([Math]::PI * $a) } else { 0.0 }
    $h[$k + $NT] = $s * $w
    $sum += $h[$k + $NT]
}
if ([Math]::Abs($sum) -gt 1e-12) { for ($k = 0; $k -lt $L; $k++) { $h[$k] = $h[$k] / $sum } }   # unity DC gain
$tp = New-Object 'double[]' $ch
for ($c = 0; $c -lt $ch; $c++) {
    $m = 0.0
    # output sample positions: for input n, phases p=0..Oversample-1 -> t = n + p/Oversample
    for ($n = $NT; $n -lt ($frames - $NT); $n++) {
        $base = $n * $ch + $c
        for ($p = 0; $p -lt $Oversample; $p++) {
            $frac = $p / [double]$Oversample
            $center = $n + $frac
            $s = 0.0
            for ($k = -$NT; $k -le $NT; $k++) {
                $idx = [int][Math]::Round($center) + $k
                if ($idx -lt 0 -or $idx -ge $frames) { continue }
                $s += $h[$k + $NT] * $data[$idx * $ch + $c]
            }
            $a = [Math]::Abs($s); if ($a -gt $m) { $m = $a }
        }
    }
    $tp[$c] = $m
}

Write-Output ""
Write-Output ("{0,-4} {1,12} {2,12}   channel" -f 'ch', 'sample dBFS', 'truepk dBTP')
$names = @('L', 'R', 'C', 'LFE', 'Ls', 'Rs', 'Lb', 'Rb', 'Lts', 'Rts', 'Ltm', 'Rtm')
for ($c = 0; $c -lt $ch; $c++) {
    $nm = if ($c -lt $names.Count) { $names[$c] } else { "ch$c" }
    Write-Output ("{0,-4} {1,12:N3} {2,12:N3}   {3}" -f $c, (ToDb $sp[$c]), (ToDb $tp[$c]), $nm)
}
$gmax = 0.0; $gch = -1
for ($c = 0; $c -lt $ch; $c++) { if ($tp[$c] -gt $gmax) { $gmax = $tp[$c]; $gch = $c } }
Write-Output ""
Write-Output ("MAX TRUE PEAK : {0:N3} dBTP  (ch {1})" -f (ToDb $gmax), $gch)
$gsp = 0.0
for ($c = 0; $c -lt $ch; $c++) { if ($sp[$c] -gt $gsp) { $gsp = $sp[$c] } }
Write-Output ("MAX SAMPLE PK : {0:N3} dBFS" -f (ToDb $gsp))
