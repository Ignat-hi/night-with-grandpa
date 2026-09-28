param(
    [Parameter(Mandatory = $true)][string]$Nap,
    [Parameter(Mandatory = $true)][string]$BaselineXml   # the current PRESET0 element text
)

function Get-Attrs([string]$elementText) {
    $d = [ordered]@{}
    $rx = [regex]'([A-Za-z_][A-Za-z0-9_]*)="([^"]*)"'
    foreach ($m in $rx.Matches($elementText)) { $d[$m.Groups[1].Value] = $m.Groups[2].Value }
    return $d
}

$napRaw = (Get-Content -LiteralPath $Nap -Raw) -replace '\s+', ' '
$napEl = [regex]::Match($napRaw, '<Parameters\b[^>]*>').Value
$napA = Get-Attrs $napEl

$baseEl = [regex]::Match($BaselineXml, '<PRESET0\b[^>]*/>').Value
if ([string]::IsNullOrEmpty($baseEl)) { $baseEl = $BaselineXml }
$baseA = Get-Attrs $baseEl

Write-Output "NAP      : $(Split-Path $Nap -Leaf)"
Write-Output "  attribute count = $($napA.Count)"
Write-Output "BASELINE : current PRESET0 in project"
Write-Output "  attribute count = $($baseA.Count)"
Write-Output ""
Write-Output "--- attributes that DIFFER (nap vs baseline) ---"
foreach ($k in $napA.Keys) {
    if (-not $baseA.Contains($k)) { Write-Output ("  + {0} = {1}   (NOT IN BASELINE)" -f $k, $napA[$k]) }
    elseif ($baseA[$k] -ne $napA[$k]) {
        $b = [double]$baseA[$k]; $n = [double]$napA[$k]
        Write-Output ("  ~ {0,-26} {1,-24} -> {2,-24} delta={3}" -f $k, $baseA[$k], $napA[$k], [Math]::Round($n - $b, 6))
    }
}
Write-Output ""
Write-Output "--- in baseline but NOT in nap (will be PRESERVED from baseline) ---"
$missing = @($baseA.Keys | Where-Object { -not $napA.Contains($_) })
Write-Output ("  count = {0}: {1}" -f $missing.Count, (($missing | Select-Object -First 40) -join ', '))
