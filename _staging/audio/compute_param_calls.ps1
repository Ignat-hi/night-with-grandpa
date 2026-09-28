param(
    [Parameter(Mandatory = $true)][string]$PresetFile,
    [Parameter(Mandatory = $true)][string]$BaselineRpp
)

# --- locate the Halo VST block (3rd <VST> in the track's FXCHAIN) ---
$lines = Get-Content -LiteralPath $BaselineRpp
$hdrIdx = -1
$n = 0
for ($i = 0; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -match '^\s*<VST "') {
        $n++
        if ($n -eq 3) { $hdrIdx = $i + 1; break }   # 1-based line number
    }
}
if ($hdrIdx -lt 0) { throw "Halo VST block not found in $BaselineRpp" }
Write-Output "  (Halo VST header at line $hdrIdx of $(Split-Path $BaselineRpp -Leaf))"
$endIdx = ($hdrIdx..$lines.Count | Where-Object { $lines[$_] -match '^\s*>\s*$' } | Select-Object -First 1)
$regions = New-Object System.Collections.Generic.List[string]
$cur = New-Object System.Text.StringBuilder
foreach ($ln in $lines[$hdrIdx..($endIdx - 1)]) {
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
$c = ($regions[1] -replace '[^A-Za-z0-9+/=]', ''); $p = (4 - ($c.Length % 4)) % 4; $c += ('=' * $p)
$b = [Convert]::FromBase64String($c)
$xml = [System.Text.Encoding]::ASCII.GetString($b).Substring(16, [BitConverter]::ToUInt32($b, 12))
$p0 = [regex]::Match($xml, '<PRESET0\b[^>]*/>').Value

$baseNames = @(); $baseVals = @{}
foreach ($m in [regex]::Matches($p0, '([A-Za-z_][A-Za-z0-9_]*)="([^"]*)"')) {
    $baseNames += $m.Groups[1].Value
    $baseVals[$m.Groups[1].Value] = $m.Groups[2].Value
}

# --- target factory preset ---
$raw = (Get-Content -LiteralPath $PresetFile -Raw) -replace '\s+', ' '
$el = [regex]::Match($raw, '<Parameters\b[^>]*>').Value
$tgt = @{}
foreach ($m in [regex]::Matches($el, '([A-Za-z_][A-Za-z0-9_]*)="([^"]*)"')) { $tgt[$m.Groups[1].Value] = $m.Groups[2].Value }

# structural keys govern channel layout / param map -- must NOT be changed
$structural = @('Routing', 'MixType', 'ParamMapVersion', 'TimecodeFramerate')
$eps = 1e-6

Write-Output "TARGET: $(Split-Path $PresetFile -Leaf)"
Write-Output "  (structural keys held fixed: $($structural -join ', '))"
$set = @(); $same = 0
for ($i = 0; $i -lt $baseNames.Count; $i++) {
    $k = $baseNames[$i]
    if ($structural -contains $k) { continue }
    if (-not $tgt.ContainsKey($k)) { continue }
    $bv = 0.0; $nv = 0.0
    # INVARIANT CULTURE IS MANDATORY: this console runs with a comma decimal separator,
    # so [double]::TryParse("0.805") fails and silently drops every fractional attribute.
    $bOk = [double]::TryParse($baseVals[$k], [System.Globalization.NumberStyles]::Float, [System.Globalization.CultureInfo]::InvariantCulture, [ref]$bv)
    $nOk = [double]::TryParse($tgt[$k], [System.Globalization.NumberStyles]::Float, [System.Globalization.CultureInfo]::InvariantCulture, [ref]$nv)
    if (-not ($bOk -and $nOk)) { continue }
    if ([Math]::Abs($nv - $bv) -lt $eps) { $same++; continue }
    $set += [pscustomobject]@{ idx = $i; name = $k; val = $nv; was = $bv }
}
foreach ($s in $set) {
    Write-Output ("  {0,3} : {1,-22} = {2,-14}  (was {3})" -f $s.idx, $s.name, $s.val, $s.was)
}
Write-Output "  set_param calls needed: $($set.Count)   (already matching: $same)"

