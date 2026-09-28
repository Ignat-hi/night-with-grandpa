param(
    [Parameter(Mandatory = $true)][string]$Rpp,
    [int]$HaloHeaderLine = 156
)
$lines = Get-Content -LiteralPath $Rpp
$endIdx = ($HaloHeaderLine..$lines.Count | Where-Object { $lines[$_] -match '^\s*>\s*$' } | Select-Object -First 1)
$regions = New-Object System.Collections.Generic.List[string]
$cur = New-Object System.Text.StringBuilder
foreach ($ln in $lines[$HaloHeaderLine..($endIdx - 1)]) {
    $t = $ln.Trim(); if ($t -eq '') { continue }
    $i = 0
    while ($i -lt $t.Length) {
        if ($t[$i] -eq '=') {
            $p = 0; while (($i + $p) -lt $t.Length -and $t[$i + $p] -eq '=') { $p++ }
            [void]$cur.Append('=' * $p)
            if ($cur.Length -gt 0) { $regions.Add($cur.ToString()); [void]$cur.Clear() }
            $i += $p; continue
        }
        [void]$cur.Append($t[$i]); $i++
    }
}
if ($cur.Length -gt 0) { $regions.Add($cur.ToString()) }
$c = ($regions[1] -replace '[^A-Za-z0-9+/=]', '')
$p = (4 - ($c.Length % 4)) % 4; $c += ('=' * $p)
$b = [Convert]::FromBase64String($c)
$t = [System.Text.Encoding]::ASCII.GetString($b)
$xml = $t.Substring(16, [BitConverter]::ToUInt32($b, 12))
$p0 = [regex]::Match($xml, '<PRESET0\b[^>]*/>').Value
$names = @()
foreach ($m in [regex]::Matches($p0, '([A-Za-z_][A-Za-z0-9_]*)="([^"]*)"')) { $names += ,@($m.Groups[1].Value, $m.Groups[2].Value) }
Write-Output "PRESET0 has $($names.Count) attributes; REAPER exposes 2225 params (this is the leading audio block)."
Write-Output "index : attribute = currentValue"
for ($i = 0; $i -lt $names.Count; $i++) { Write-Output ("{0,3} : {1,-28} = {2}" -f $i, $names[$i][0], $names[$i][1]) }
