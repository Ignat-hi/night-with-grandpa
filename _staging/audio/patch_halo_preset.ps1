param(
    [Parameter(Mandatory = $true)][string]$SourceRpp,
    [Parameter(Mandatory = $true)][string]$DestRpp,
    [Parameter(Mandatory = $true)][string]$NapPath,        # the factory .nap to apply
    [string]$PresetDisplayName = '',                       # defaults to filename minus .nap
    [int]$HaloHeaderLine = 157
)

function Get-Regions([string[]]$bodyLines) {
    $regions = New-Object System.Collections.Generic.List[string]
    $cur = New-Object System.Text.StringBuilder
    foreach ($ln in $bodyLines) {
        $t = $ln.Trim(); if ($t -eq '') { continue }
        $i = 0
        while ($i -lt $t.Length) {
            if ($t[$i] -eq '=') {
                $padLen = 0
                while (($i + $padLen) -lt $t.Length -and $t[$i + $padLen] -eq '=') { $padLen++ }
                [void]$cur.Append('=' * $padLen)
                if ($cur.Length -gt 0) { $regions.Add($cur.ToString()); [void]$cur.Clear() }
                $i += $padLen; continue
            }
            [void]$cur.Append($t[$i]); $i++
        }
    }
    if ($cur.Length -gt 0) { $regions.Add($cur.ToString()) }
    return ,$regions
}

function Decode-Region([string]$r) {
    $c = ($r -replace '[^A-Za-z0-9+/=]', '')
    $p = (4 - ($c.Length % 4)) % 4; $c += ('=' * $p)
    return [Convert]::FromBase64String($c)
}
function Encode-Region([byte[]]$b) {
    return [Convert]::ToBase64String($b)
}

$lines = Get-Content -LiteralPath $SourceRpp
$hdrIdx = $HaloHeaderLine - 1
$endIdx = ($hdrIdx..$lines.Count | Where-Object { $lines[$_] -match '^\s*>\s*$' } | Select-Object -First 1)
$bodyLines = $lines[($hdrIdx + 1)..($endIdx - 1)]   # AFTER the <VST ...> header line
$regions = Get-Regions $bodyLines
Write-Output "Halo chunk: $($regions.Count) region(s)"

# --- patch region 1 (the MYPLUGINSETTINGS payload) ---
$bytes = Decode-Region $regions[1]
$txt = [System.Text.Encoding]::ASCII.GetString($bytes)
$st = $txt.IndexOf('<MYPLUGINSETTINGS')
$en = $txt.IndexOf('</MYPLUGINSETTINGS>')
if ($st -lt 0 -or $en -lt 0) { throw "MYPLUGINSETTINGS not found in region 1" }
$blk = $txt.Substring($st, $en + '</MYPLUGINSETTINGS>'.Length - $st)

# baseline PRESET0 attributes (ordered)
$p0m = [regex]::Match($blk, '<PRESET0\b[^>]*/>')
if (-not $p0m.Success) { throw "PRESET0 not found" }
$p0 = $p0m.Value
$baseAttr = [ordered]@{}
foreach ($m in [regex]::Matches($p0, '([A-Za-z_][A-Za-z0-9_]*)="([^"]*)"')) { $baseAttr[$m.Groups[1].Value] = $m.Groups[2].Value }
Write-Output "baseline PRESET0: $($baseAttr.Count) attributes"

# target .nap Parameters attributes
$napRaw = (Get-Content -LiteralPath $NapPath -Raw) -replace '\s+', ' '
$napEl = [regex]::Match($napRaw, '<Parameters\b[^>]*>').Value
if (-not $napEl) { throw "no <Parameters> in $NapPath" }
$napAttr = @{}
foreach ($m in [regex]::Matches($napEl, '([A-Za-z_][A-Za-z0-9_]*)="([^"]*)"')) { $napAttr[$m.Groups[1].Value] = $m.Groups[2].Value }
Write-Output "nap $(Split-Path $NapPath -Leaf): $($napAttr.Count) attributes"

# overlay: the plugin REJECTS a state whose ParamMapVersion is not its own current one
# (verified: a 0.002 block was discarded outright and Halo re-serialised its own state).
# So: keep the baseline structural keys and the current ParamMapVersion, and override only
# the sound-design values -- and skip pure float-precision noise.
$keepBaseline = @('Routing', 'MixType', 'ParamMapVersion', 'TimecodeFramerate')
$noiseEps = 1e-6
$merged = [ordered]@{}
foreach ($k in $baseAttr.Keys) { $merged[$k] = $baseAttr[$k] }
$overridden = @()
$skippedNoise = 0
$skippedKeep = 0
foreach ($k in $napAttr.Keys) {
    if ($keepBaseline -contains $k) { $skippedKeep++; continue }
    if ($merged.Contains($k)) {
        $b = 0.0; $n = 0.0
        $isNum = [double]::TryParse($merged[$k], [ref]$b) -and [double]::TryParse($napAttr[$k], [ref]$n)
        if ($isNum -and [Math]::Abs($n - $b) -lt $noiseEps) { $skippedNoise++; continue }
        $overridden += $k
    }
    $merged[$k] = $napAttr[$k]
}
$merged['PRESETNAME'] = ''
Write-Output "overridden $($overridden.Count) values; skipped $skippedKeep structural, $skippedNoise precision-noise; total $($merged.Count)"
Write-Output "  ParamMapVersion kept at $($merged['ParamMapVersion']), Routing kept at $($merged['Routing']), MixType kept at $($merged['MixType'])"

$newP0 = '<PRESET0 ' + (($merged.GetEnumerator() | ForEach-Object { "$($_.Key)=""$($_.Value)""" }) -join ' ') + '/>'

# FILENAME
if ($PresetDisplayName -eq '') { $PresetDisplayName = [System.IO.Path]::GetFileNameWithoutExtension($NapPath) }
$newBlk = $blk
$newBlk = $newBlk -replace '(<PRESETDATA\b[^>]*?)FILENAME="[^"]*"', "`${1}FILENAME=""$PresetDisplayName"""
# CRITICAL: re-match PRESET0 against the *edited* block -- the FILENAME replace changes its length,
# so the index captured from $blk is stale and the splice would land off-by-N.
$p0m2 = [regex]::Match($newBlk, '<PRESET0\b[^>]*/>')
if (-not $p0m2.Success) { throw "PRESET0 not found after FILENAME replace" }
if ($env:GN_DEBUG) {
    $dk = $newBlk.IndexOf('PRESETDATA')
    Write-Output ("DEBUG after FILENAME replace: '" + ($newBlk.Substring($dk, 80) -replace '[^\x20-\x7E]', '.') + "'")
    Write-Output ("DEBUG newBlk.Length = " + $newBlk.Length + "  oldBlk.Length = " + $blk.Length)
}
$newBlk = $newBlk.Substring(0, $p0m2.Index) + $newP0 + $newBlk.Substring($p0m2.Index + $p0m2.Length)
Write-Output "new FILENAME = $PresetDisplayName"
Write-Output "new PRESET0 length = $($newP0.Length) (was $($p0.Length))"

# reassemble region 1, patching the length fields in the container header
$newTxt = $txt.Substring(0, $st) + $newBlk + $txt.Substring($st + $blk.Length)
$newBytes1 = [System.Text.Encoding]::ASCII.GetBytes($newTxt)
$oldLen = $bytes.Length
$newLen = $newBytes1.Length
$delta = $newLen - $oldLen
$oldPrefix = [BitConverter]::ToUInt32($bytes, 0)
$oldInner = [BitConverter]::ToUInt32($bytes, 12)
if ($oldPrefix -ne ($oldLen - 16)) {
    Write-Output "WARNING: outer prefix $oldPrefix != len-16 $($oldLen - 16) -- inspect before trusting"
}
Write-Output "region1: $oldLen -> $newLen bytes (delta $delta); outerLen $oldPrefix -> $($oldPrefix + $delta); innerLen $oldInner -> $($oldInner + $delta)"
$newPrefix = [uint32]($oldPrefix + $delta)
$newInner = [uint32]($oldInner + $delta)
[Array]::Copy([BitConverter]::GetBytes($newPrefix), 0, $newBytes1, 0, 4)
[Array]::Copy([BitConverter]::GetBytes($newInner), 0, $newBytes1, 12, 4)
$regions[1] = Encode-Region $newBytes1

# --- re-emit the rpp: everything before the Halo header, the patched chunk, then the tail ---
$out = New-Object System.Collections.Generic.List[string]
for ($i = 0; $i -lt $hdrIdx; $i++) { $out.Add($lines[$i]) }   # project header, track/FXCHAIN, Gullfoss + Pro-L #1
$out.Add($lines[$hdrIdx])                                      # the Halo <VST ...> header line
$indent = '        '
foreach ($r in $regions) {
    $b64 = ($r -replace '[^A-Za-z0-9+/=]', '')
    for ($i = 0; $i -lt $b64.Length; $i += 128) {          # REAPER wraps VST3 chunk base64 at 128 chars
        $len = [Math]::Min(128, $b64.Length - $i)
        $out.Add($indent + $b64.Substring($i, $len))
    }
}
for ($i = $endIdx; $i -lt $lines.Count; $i++) { $out.Add($lines[$i]) }

[System.IO.File]::WriteAllLines($DestRpp, $out, (New-Object System.Text.UTF8Encoding($false)))
Write-Output "WROTE $DestRpp  ($($out.Count) lines; source had $($lines.Count))"
