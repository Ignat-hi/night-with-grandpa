param(
    [Parameter(Mandatory = $true)][string]$Path,
    [string]$OutDir = "E:\GNight\_staging\audio\halo_inflate",
    [int]$MinOutBytes = 64,
    [int]$MaxStreams = 4000
)

Add-Type -AssemblyName System.IO.Compression

if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Force -Path $OutDir | Out-Null }

$bytes = [System.IO.File]::ReadAllBytes($Path)
Write-Output "scanning $($bytes.Length) bytes for zlib/deflate streams..."

$found = 0
$idx = 0
$i = 0
$log = New-Object System.Collections.Generic.List[string]

while ($i -lt ($bytes.Length - 2) -and $found -lt $MaxStreams) {
    $b0 = $bytes[$i]
    $b1 = $bytes[$i + 1]
    # zlib header check: 0x78 followed by 0x01/0x5E/0x9C/0xDA, and (b0*256+b1) % 31 == 0
    if ($b0 -eq 0x78 -and ($b1 -eq 0x01 -or $b1 -eq 0x5E -or $b1 -eq 0x9C -or $b1 -eq 0xDA)) {
        $hdr = ($b0 * 256) + $b1
        if (($hdr % 31) -eq 0) {
            try {
                # Feed from this offset, allow trailing garbage
                $ms = New-Object System.IO.MemoryStream
                $sliceLen = [Math]::Min($bytes.Length - $i, 8MB)
                $ms.Write($bytes, $i, $sliceLen)
                $ms.Position = 0
                $ds = New-Object System.IO.Compression.DeflateStream($ms, [System.IO.Compression.CompressionMode]::Decompress)
                $out = New-Object System.IO.MemoryStream
                $buf = New-Object byte[] 65536
                while ($true) {
                    $r = $ds.Read($buf, 0, $buf.Length)
                    if ($r -le 0) { break }
                    $out.Write($buf, 0, $r)
                    if ($out.Length -gt 32MB) { break }
                }
                $len = $out.Length
                if ($len -ge $MinOutBytes) {
                    $name = "z{0:D4}_off{1:X8}_{2}.bin" -f $idx, $i, $len
                    [System.IO.File]::WriteAllBytes((Join-Path $OutDir $name), $out.ToArray())
                    $log.Add("{0}`toff=0x{1:X}`tout={2}" -f $name, $i, $len)
                    $found++
                    $idx++
                }
            } catch {
                # not a real zlib stream at this offset
            }
        }
    }
    $i++
}

$log | Set-Content -LiteralPath (Join-Path $OutDir "_index.txt") -Encoding UTF8
Write-Output "found $found decompressible streams >= $MinOutBytes bytes (scanned to offset 0x$($i.ToString('X')))"
