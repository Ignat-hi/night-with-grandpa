param(
    [Parameter(Mandatory = $true)][string]$Path,
    [int]$MinLength = 4,
    [string]$OutFile = ""
)

$bytes = [System.IO.File]::ReadAllBytes($Path)
$results = New-Object System.Collections.Generic.List[string]

# --- ASCII / UTF-8-ish: printable runs ---
$sb = New-Object System.Text.StringBuilder
foreach ($b in $bytes) {
    if ($b -ge 0x20 -and $b -le 0x7E) {
        [void]$sb.Append([char]$b)
    } else {
        if ($sb.Length -ge $MinLength) { $results.Add($sb.ToString()) }
        [void]$sb.Clear()
    }
}
if ($sb.Length -ge $MinLength) { $results.Add($sb.ToString()) }

# --- UTF-16LE: printable runs, aligned on even and odd byte boundaries ---
foreach ($align in 0, 1) {
    $sb2 = New-Object System.Text.StringBuilder
    for ($i = $align; $i -lt $bytes.Length - 1; $i += 2) {
        $lo = $bytes[$i]
        $hi = $bytes[$i + 1]
        if ($hi -eq 0 -and $lo -ge 0x20 -and $lo -le 0x7E) {
            [void]$sb2.Append([char]$lo)
        } else {
            if ($sb2.Length -ge $MinLength) { $results.Add($sb2.ToString()) }
            [void]$sb2.Clear()
        }
    }
    if ($sb2.Length -ge $MinLength) { $results.Add($sb2.ToString()) }
}

$uniq = $results | Sort-Object -Unique
if ($OutFile -ne "") {
    $uniq | Set-Content -LiteralPath $OutFile -Encoding UTF8
    Write-Output "wrote $($uniq.Count) unique strings to $OutFile"
} else {
    $uniq
}
