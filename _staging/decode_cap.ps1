# Decode a base64 capture written by the ProgrammaticToolset into a real PNG.
# The base64 is deliberately never returned through MCP into the orchestrator's
# context - it is written to disk by the sandbox and decoded here.
param(
    [Parameter(Mandatory = $true)][string]$B64,
    [Parameter(Mandatory = $true)][string]$Png
)
if (-not (Test-Path $B64)) { Write-Output "MISSING $B64"; exit 1 }
$t = [System.IO.File]::ReadAllText($B64).Trim()
# Tolerate a stray data: prefix and any whitespace the writer introduced.
if ($t -match '^data:image/[^;]+;base64,(.*)$') { $t = $Matches[1] }
$t = $t -replace '\s', ''
$bytes = [Convert]::FromBase64String($t)
$dir = Split-Path -Parent $Png
if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
[System.IO.File]::WriteAllBytes($Png, $bytes)
$f = Get-Item $Png
Write-Output ("WROTE {0}  {1} bytes" -f $f.FullName, $f.Length)

# Confirm it is a real PNG by signature, not just by extension.
$sig = $bytes[0..7] | ForEach-Object { $_.ToString('X2') }
Write-Output ("PNG SIGNATURE: " + ($sig -join ' '))
if (($sig -join '') -ne '89504E470D0A1A0A') { Write-Output 'NOT A VALID PNG'; exit 1 }
Write-Output 'VALID PNG'