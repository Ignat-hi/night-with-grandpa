# Self-contained viewport capture + pixel-diff helper (no CLI param binding traps).
# Usage:  pwsh -File shot.ps1 -SpecFile shots.json
param([Parameter(Mandatory=$true)][string]$SpecFile)

. E:\GNight\_staging\unreal_mcp_lib.ps1

$specs = Get-Content -LiteralPath $SpecFile -Raw -Encoding utf8 | ConvertFrom-Json
$results = @()

foreach ($s in $specs) {
    $ann = @{ gridSpacing = 0; gridExtent = 0; gridHeight = 0; classFilter = $null }
    $tr  = @{
        location = @{ x = [double]$s.x; y = [double]$s.y; z = [double]$s.z }
        rotation = @{ pitch = [double]$s.pitch; yaw = [double]$s.yaw; roll = [double]$s.roll }
        scale    = @{ x = 1; y = 1; z = 1 }
    }
    $raw = Invoke-UE 'EditorToolset.EditorAppToolset' 'CaptureViewport' @{ captureTransform = $tr; annotations = $ann }
    $outer = $raw | ConvertFrom-Json
    # returnValue is ALREADY an object here - re-parsing stringifies it as @{...} and throws.
    $inner = $outer.returnValue
    if ($inner -is [string]) { $inner = $inner | ConvertFrom-Json }
    if (-not $inner.image.data) { Write-Output "FAIL $($s.out): no image"; continue }

    $bytes = [Convert]::FromBase64String($inner.image.data)
    [IO.File]::WriteAllBytes($s.out, $bytes)

    $w = [int]$bytes[16]*16777216 + [int]$bytes[17]*65536 + [int]$bytes[18]*256 + [int]$bytes[19]
    $h = [int]$bytes[20]*16777216 + [int]$bytes[21]*65536 + [int]$bytes[22]*256 + [int]$bytes[23]

    $results += [pscustomobject]@{
        out = $s.out; bytes = $bytes.Length; w = $w; h = $h
        fov = $inner.cameraFOV
        cam = "$([math]::Round($inner.cameraLocation.x,1)),$([math]::Round($inner.cameraLocation.y,1)),$([math]::Round($inner.cameraLocation.z,1))"
        rot = "p$([math]::Round($inner.cameraRotation.pitch,1))y$([math]::Round($inner.cameraRotation.yaw,1))"
        labeled = ($inner.labeledActors | Measure-Object).Count
    }
    if ($s.sleepAfter) { Start-Sleep -Milliseconds ([int]$s.sleepAfter) }
}
$results | Format-Table -AutoSize | Out-String -Width 200
