param(
    [Parameter(Mandatory = $true)][string]$Path
)

# Fast check: does each output channel carry any signal at all? (no FIR, no dB)
$b = [System.IO.File]::ReadAllBytes($Path)
$pos = 12; $fmt = $null; $dataOff = -1; $dataLen = 0
while ($pos + 8 -le $b.Length) {
    $id = [System.Text.Encoding]::ASCII.GetString($b, $pos, 4)
    $sz = [BitConverter]::ToInt32($b, $pos + 4)
    if ($id -eq 'fmt ') { $fmt = @{ f = [BitConverter]::ToInt16($b, $pos + 8); ch = [int][BitConverter]::ToInt16($b, $pos + 10); r = [BitConverter]::ToInt32($b, $pos + 12); bits = [int][BitConverter]::ToInt16($b, $pos + 22) } }
    elseif ($id -eq 'data') { $dataOff = $pos + 8; $dataLen = $sz; break }
    $pos += 8 + $sz + ($sz % 2)
}
$ch = $fmt.ch; $bps = [int]($fmt.bits / 8)
$frames = [int]($dataLen / ($ch * $bps))
$isFloat = ($fmt.f -eq 3)
$peak = New-Object 'double[]' $ch
for ($i = 0; $i -lt $frames * $ch; $i++) {
    $o = $dataOff + $i * $bps
    if ($isFloat) { $x = [double][BitConverter]::ToSingle($b, $o) }
    elseif ($fmt.bits -eq 16) { $x = [double][BitConverter]::ToInt16($b, $o) / 32768.0 }
    elseif ($fmt.bits -eq 24) {
        $v = [int]$b[$o] -bor ([int]$b[$o + 1] -shl 8) -bor ([int]$b[$o + 2] -shl 16)
        if ($v -ge 8388608) { $v -= 16777216 }
        $x = $v / 8388608.0
    }
    elseif ($fmt.bits -eq 32) { $x = [double][BitConverter]::ToInt32($b, $o) / 2147483648.0 }
    else { $x = 0.0 }
    $c = $i % $ch
    $a = [Math]::Abs($x); if ($a -gt $peak[$c]) { $peak[$c] = $a }
}
$names = @('L', 'R', 'C', 'LFE', 'Ls', 'Rs', 'Lb', 'Rb', 'Lts', 'Rts', 'Ltm', 'Rtm')
$live = 0
$out = @()
for ($c = 0; $c -lt $ch; $c++) {
    $sil = if ($peak[$c] -lt 1e-7) { "SILENT" } else { "live" }
    if ($peak[$c] -ge 1e-7) { $live++ }
    $nm = if ($c -lt $names.Count) { $names[$c] } else { "ch$c" }
    $db = if ($peak[$c] -gt 1e-12) { "{0,7:N1}" -f (20 * [Math]::Log10($peak[$c])) } else { "   -inf" }
    $out += ("{0}:{1}({2})" -f $c, $sil, $db)
}
Write-Output ("ch=$ch  frames=$frames  LIVE CHANNELS = $live / $ch")
Write-Output ($out -join '  ')
if ($live -ge 3) { Write-Output "VERDICT: MULTICHANNEL UPMIX PRESENT" }
elseif ($live -eq 0) { Write-Output "VERDICT: TOTAL SILENCE" }
else { Write-Output "VERDICT: NO UPMIX (stereo passthrough only)" }
