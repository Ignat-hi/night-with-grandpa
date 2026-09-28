param(
    [string]$Out = "E:\GNight\_staging\audio\test_source_6s.wav",
    [double]$Seconds = 6.0,
    [int]$Rate = 48000,
    [double]$PeakDb = -6.0
)

# Stereo test signal designed to exercise a Halo upmix:
#  - hard centre (mono) "dialog" so the centre-extraction path has work to do
#  - hard-panned L/R "effects"
#  - wide decorrelated noise bed to give the diffuser something to spread
# Peak is normalised to about -6 dBFS so the -4 dBTP limiter genuinely engages.

$n = [int]($Seconds * $Rate)
$L = New-Object 'double[]' $n
$R = New-Object 'double[]' $n
$sr = [double]$Rate

# deterministic PRNG so the test is reproducible
$seed = 12345
function NextRand() {
    $script:seed = ($script:seed * 1103515245 + 12345) -band 0x7FFFFFFF
    return ($script:seed / 0x7FFFFFFF) * 2.0 - 1.0
}

for ($i = 0; $i -lt $n; $i++) {
    $t = $i / $sr
    # centre: 220 Hz + 440 Hz "voice" with vibrato, plus 1.5 kHz presence
    $vib = 1.0 + (0.01 * [Math]::Sin(2 * [Math]::PI * 5.0 * $t))
    $centre = 0.60 * [Math]::Sin(2 * [Math]::PI * 220.0 * $vib * $t) +
              0.22 * [Math]::Sin(2 * [Math]::PI * 440.0 * $t) +
              0.10 * [Math]::Sin(2 * [Math]::PI * 1500.0 * $t)
    # hard-panned effects: low left thump, high right shimmer
    $fxL = 0.45 * [Math]::Sin(2 * [Math]::PI * 70.0 * $t)
    $fxR = 0.30 * [Math]::Sin(2 * [Math]::PI * 3000.0 * $t)
    # wide decorrelated noise bed
    $bedL = 0.10 * (NextRand)
    $bedR = 0.10 * (NextRand)
    $L[$i] = $centre + $fxL + $bedL
    $R[$i] = $centre + $fxR + $bedR
}

# find peak and normalise to -6 dBFS
$peak = 0.0
foreach ($v in $L) { if ([Math]::Abs($v) -gt $peak) { $peak = [Math]::Abs($v) } }
foreach ($v in $R) { if ([Math]::Abs($v) -gt $peak) { $peak = [Math]::Abs($v) } }
$target = [Math]::Pow(10, $PeakDb / 20.0)
$g = $target / $peak
"source peak before norm: {0:F6}  -> gain {1:F4}" -f $peak, $g

# 32-bit float stereo WAV
$bytes = [int]($n * 2 * 4)
$ms = New-Object System.IO.MemoryStream
$bw = New-Object System.IO.BinaryWriter($ms)
$bw.Write([char[]]'RIFF'); $bw.Write([int](36 + $bytes))
$bw.Write([char[]]'WAVE'); $bw.Write([char[]]'fmt ')
$bw.Write([int]16); $bw.Write([int16]3); $bw.Write([int16]2)
$bw.Write([int]$Rate); $bw.Write([int]($Rate * 4)); $bw.Write([int16]8); $bw.Write([int16]32)
$bw.Write([char[]]'data'); $bw.Write([int]$bytes)
$buf = New-Object byte[] 4
for ($i = 0; $i -lt $n; $i++) {
    $v = [single]($L[$i] * $g); $b = [BitConverter]::GetBytes($v); [Array]::Copy($b, 0, $buf, 0, 4); $bw.Write($buf)
    $v = [single]($R[$i] * $g); $b = [BitConverter]::GetBytes($v); [Array]::Copy($b, 0, $buf, 0, 4); $bw.Write($buf)
}
$bw.Flush()
[System.IO.File]::WriteAllBytes($Out, $ms.ToArray())
"wrote $Out  ($($ms.Length) bytes, $Seconds s, $Rate Hz, 32-bit float stereo, peak -6 dBFS)"
