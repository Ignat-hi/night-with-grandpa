param([Parameter(Mandatory = $true)][string[]]$Rpp)

foreach ($f in $Rpp) {
    Write-Output "================ $f ================"
    $lines = Get-Content -LiteralPath $f
    Write-Output "  lines: $($lines.Count)"

    # every VST header found
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match '^\s*<VST "') { Write-Output ("  VST header at line {0}: {1}" -f ($i + 1), $lines[$i].Trim().Substring(0, [Math]::Min(70, $lines[$i].Trim().Length))) }
    }

    # Halo is the 3rd VST -> find its body and validate
    $hdrIdx = -1
    $seen = 0
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match '^\s*<VST "') {
            $seen++
            if ($seen -eq 3) { $hdrIdx = $i; break }
        }
    }
    if ($hdrIdx -lt 0) { Write-Output "  !! Halo VST not found"; continue }

    $endIdx = ($hdrIdx..$lines.Count | Where-Object { $lines[$_] -match '^\s*>\s*$' } | Select-Object -First 1)
    $regions = New-Object System.Collections.Generic.List[string]
    $cur = New-Object System.Text.StringBuilder
    foreach ($ln in $lines[($hdrIdx + 1)..($endIdx - 1)]) {   # AFTER the <VST ...> header line
        $t = $ln.Trim(); if ($t -eq '') { continue }
        $i2 = 0
        while ($i2 -lt $t.Length) {
            if ($t[$i2] -eq '=') {
                $p = 0; while (($i2 + $p) -lt $t.Length -and $t[$i2 + $p] -eq '=') { $p++ }
                [void]$cur.Append('=' * $p)
                if ($cur.Length -gt 0) { $regions.Add($cur.ToString()); [void]$cur.Clear() }
                $i2 += $p; continue
            }
            [void]$cur.Append($t[$i2]); $i2++
        }
    }
    if ($cur.Length -gt 0) { $regions.Add($cur.ToString()) }
    Write-Output "  Halo chunk: $($regions.Count) region(s), body ends line $($endIdx + 1)"

    $ok = $true
    $idx = 0
    foreach ($r in $regions) {
        $c = ($r -replace '[^A-Za-z0-9+/=]', '')
        $p = (4 - ($c.Length % 4)) % 4; $c += ('=' * $p)
        try { $b = [Convert]::FromBase64String($c) } catch { Write-Output "  region $idx : BASE64 DECODE FAIL"; $ok = $false; $idx++; continue }
        $note = ''
        if ($idx -ge 1 -and $b.Length -ge 16) {      # only region 1+ use the [len][hdr][data] container
            $outer = [BitConverter]::ToUInt32($b, 0)
            $magic = -join ($b[8..11] | ForEach-Object { if ($_ -ge 32 -and $_ -le 126) { [char]$_ } else { '.' } })
            $inner = [BitConverter]::ToUInt32($b, 12)
            $note = "outerLen=$outer magic=$magic innerLen=$inner actualData=$($b.Length - 16)"
            # A VC2! block may be followed by further padded segments merged into the same
            # base64 run, so allow trailing bytes beyond the declared block.
            if ($magic -eq 'VC2!') {
                if ($outer -gt ($b.Length - 16)) { $note += "  <== OUTER EXCEEDS SEGMENT"; $ok = $false }
                if ($inner -gt $outer) { $note += "  <== INNER EXCEEDS OUTER"; $ok = $false }
                $note += "  (block=$($outer + 16) of $($b.Length) bytes, trailing=$($b.Length - 16 - $outer))"
            }
        }
        Write-Output "  region $idx : $($b.Length) bytes  $note"
        if ($idx -eq 1 -and $b.Length -ge 16) {
            $t = [System.Text.Encoding]::ASCII.GetString($b)
            $inner = [BitConverter]::ToUInt32($b, 12)
            $xml = $t.Substring(16, $inner)
            $fn = [regex]::Match($xml, 'FILENAME="([^"]*)"').Groups[1].Value
            $p0 = [regex]::Match($xml, '<PRESET0\b[^>]*/>')
            Write-Output "      FILENAME = '$fn'"
            # the FILENAME attribute must be immediately followed by '/>' then <PRESET0
            $fk = $xml.IndexOf('FILENAME="')
            $after = $xml.Substring($fk, 60) -replace '[^\x20-\x7E]', '.'
            Write-Output "      context   = $after"
            $expect = 'FILENAME="' + $fn + '"/><PRESET0 '
            if ($xml.Substring($fk, $expect.Length) -ne $expect) {
                Write-Output "      <== FILENAME TERMINATOR MALFORMED"; $ok = $false
            }
            Write-Output "      PRESET0 found = $($p0.Success), length = $($p0.Value.Length)"
            Write-Output "      xml block ends exactly at buffer end? $($t.Substring(16 + $inner, [Math]::Min(40, $t.Length - 16 - $inner)) -replace '[^\x20-\x7E]','.')"
            $att = ([regex]::Matches($p0.Value, '([A-Za-z_][A-Za-z0-9_]*)=')).Count
            Write-Output "      PRESET0 attribute count = $att"
            foreach ($k in @('Diffusion', 'Divergence', 'FadeFS', 'FadeSB', 'ShelfGain', 'LfeGain', 'Routing', 'MixType', 'ParamMapVersion')) {
                $m = [regex]::Match($p0.Value, ($k + '="([^"]*)"'))
                if ($m.Success) { Write-Output ("        {0,-16} = {1}" -f $k, $m.Groups[1].Value) }
            }
        }
        $idx++
    }
    Write-Output "  STRUCTURE VALID: $ok"
    Write-Output ""
}
