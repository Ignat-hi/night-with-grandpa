param(
    [Parameter(Mandatory = $true)][string]$Rpp,
    [int]$VstStartLine = 157,
    [string]$OutDir = "E:\GNight\_staging\audio\halo_chunk"
)

if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Force -Path $OutDir | Out-Null }

$lines = Get-Content -LiteralPath $Rpp
$end = ($VstStartLine..$lines.Count | Where-Object { $lines[$_] -match '^\s*>\s*$' } | Select-Object -First 1)
$body = $lines[($VstStartLine) .. ($end - 1)]   # 0-based: VstStartLine is 1-based header line

# REAPER wraps base64 at 80 chars/line. Each independent sub-region ends with '=' padding,
# which can fall mid-line. So: walk char-by-char, and cut a region whenever we hit '=' padding.
$regions = New-Object System.Collections.Generic.List[string]
$cur = New-Object System.Text.StringBuilder
foreach ($ln in $body) {
    $t = $ln.Trim()
    if ($t -eq '') { continue }
    $i = 0
    while ($i -lt $t.Length) {
        $c = $t[$i]
        if ($c -eq '=') {
            # count padding run
            $padLen = 0
            while (($i + $padLen) -lt $t.Length -and $t[$i + $padLen] -eq '=') { $padLen++ }
            [void]$cur.Append('=' * $padLen)
            $regions.Add($cur.ToString())
            [void]$cur.Clear()
            $i += $padLen
            continue
        }
        [void]$cur.Append($c)
        $i++
    }
}
if ($cur.Length -gt 0) { $regions.Add($cur.ToString()) }

Write-Output "found $($regions.Count) base64 regions (lines $($VstStartLine + 1)..$($end))"

$ri = 0
foreach ($r in $regions) {
    $clean = ($r -replace '[^A-Za-z0-9+/=]', '')
    $p = (4 - ($clean.Length % 4)) % 4
    $clean += ('=' * $p)
    try {
        $bytes = [Convert]::FromBase64String($clean)
    } catch {
        Write-Output ("region {0}: DECODE FAIL len={1}" -f $ri, $clean.Length)
        $ri++
        continue
    }
    $fn = Join-Path $OutDir ("region{0:D2}.bin" -f $ri)
    [System.IO.File]::WriteAllBytes($fn, $bytes)
    $ascii = -join ($bytes | Select-Object -First 48 | ForEach-Object { if ($_ -ge 32 -and $_ -le 126) { [char]$_ } else { '.' } })
    $hasXml = if ($ascii -match 'xml') { 'XML' } else { '' }
    Write-Output ("region {0}: {1} bytes  {2}  {3}" -f $ri, $bytes.Length, $hasXml, $ascii)
    $ri++
}
