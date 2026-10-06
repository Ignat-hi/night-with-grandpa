# W9: call an EditorAppToolset image tool and write the returned base64 PNG to disk.
# CaptureViewport / CaptureAssetImage return returnValue.image.data as base64 PNG.
param(
  [Parameter(Mandatory = $true)][string] $ToolName,
  [string] $ArgumentsJson = '{}',
  [Parameter(Mandatory = $true)][string] $OutPng
)
$ErrorActionPreference = 'Continue'
$rawFile = [System.IO.Path]::ChangeExtension($OutPng, '.raw.txt')
& pwsh -File 'E:\GNight\_staging\w9_mcp.ps1' -ToolsetName 'EditorToolset.EditorAppToolset' `
  -ToolName $ToolName -ArgumentsJson $ArgumentsJson -OutFile $rawFile | Out-Null
$raw = Get-Content -LiteralPath $rawFile -Raw
$payload = $raw | ConvertFrom-Json
$txt = ($payload.result.content | ForEach-Object { $_.text }) -join ''
$inner = $txt | ConvertFrom-Json
$img = $inner.returnValue.image
if (-not $img) { $img = $inner.returnValue }
if (-not $img.data) { Write-Output "NO IMAGE. payload keys: $($inner.returnValue.PSObject.Properties.Name -join ',')"; exit 1 }
$bytes = [Convert]::FromBase64String($img.data)
[System.IO.File]::WriteAllBytes($OutPng, $bytes)
Write-Output ("wrote {0}  {1} bytes  mime={2}" -f $OutPng, $bytes.Length, $img.mimeType)