param(
    [Parameter(Mandatory = $true)][string]$Rpp,
    [Parameter(Mandatory = $true)][int]$VstStartLine,   # 1-based line of the <VST "..."> header
    [string]$OutDir = ""                                # if set, write regionN.bin files
)

$lines = Get-Content -LiteralPath $Rpp
# header is at $VstStartLine (1-based). Body runs until the matching '>' line.
$end = ($VstStartLine..$lines.Count | Where-Object { $lines[$_] -match '^\s*>\s*$' } | Select-Object -First 1)
$body = $lines[$VstStartLine .. ($end - 1)]   # 0-based slice; $lines[$VstStartLine] is 1-based line VstStartLine+1

$regions = New-Object System.Collections.Generic.List[string]
$cur = New-Object System.Text.StringBuilder
foreach ($ln in $body) {
    $t = $ln.Trim()
    if ($t -eq '') { continue }
    $i = 0
    while ($i -lt $t.Length) {
        $c = $t[$i]
        if ($c -eq '=') {
            $padLen = 0
            while (($i + $padLen) -lt $t.Length -and $t[$i + $padLen] -eq '=') { $padLen++ }
            [void]$cur.Append('=' * $padLen)
            if ($cur.Length -gt 0) { $regions.Add($cur.ToString()); [void]$cur.Clear() }
            $i += $padLen
            continue
        }
        [void]$cur.Append($c)
        $i++
    }
}
if ($cur.Length -gt 0) { $regions.Add($cur.ToString()) }

Write-Output "VST header line $VstStartLine -> $($regions.Count) region(s), body ends line $end"
$ri = 0
foreach ($r in $regions) {
    $clean = ($r -replace '[^A-Za-z0-9+/=]', '')
    $p = (4 - ($clean.Length % 4)) % 4
    $clean += ('=' * $p)
    try { $bytes = [Convert]::FromBase64String($clean) } catch { Write-Output "  region $ri : DECODE FAIL"; $ri++; continue }
    if ($OutDir -ne '') {
        if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Force -Path $OutDir | Out-Null }
        [System.IO.File]::WriteAllBytes((Join-Path $OutDir "L$VstStartLine`_r$ri.bin"), $bytes)
    }
    $txt = [System.Text.Encoding]::ASCII.GetString($bytes)
    $head = -join ($bytes | Select-Object -First 40 | ForEach-Object { if ($_ -ge 32 -and $_ -le 126) { [char]$_ } else { '.' } })
    Write-Output "  region $ri : $($bytes.Length) bytes : $head"
    foreach ($pat in @('presname="([^"]*)"', 'PRESETNAME="([^"]*)"', 'FILENAME="([^"]*)"', 'PROGRAMNAME="([^"]*)"')) {
        foreach ($m in [regex]::Matches($txt, $pat)) { Write-Output "        $($m.Groups[1].Value)" }
    }
    $ri++
}
