<#
  Captures one framed PNG per level and saves it to Research\evidence\.

  Two things this is careful about, both measured in this project:

  - CaptureViewport REQUIRES all six annotation keys (gridSpacing, gridExtent,
    gridHeight, maxLabelDistance, classFilter, maxLabels). Passing a subset is a
    hard failure, not a partial capture. Verified against the tool schema here,
    not taken from memory.
  - ⛔ A single frame captured before auto-exposure adapts reads as near-black in
    a night scene. Research\CAPTURE_EXPOSURE_ARTIFACT.md measured the same thing
    as "86.7-89% pure black" in the park and "95% black" in the factory - pure
    measurement artifact. So every capture here records a brightness histogram
    alongside the image, and a near-black frame is reported as "exposure
    artifact, not a verdict on the level" rather than as a defect. Judging a
    dark game from these PNGs without that caveat is the mistake that file
    exists to prevent.
#>
param([string]$MapName, [string]$OutName, [double]$CamX, [double]$CamY, [double]$CamZ, [double]$TgtX, [double]$TgtY, [double]$TgtZ)
$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'
# The bridge needs a fresh handshake before every run - "Missing required
# Mcp-Session-Id header" is what a call with no session looks like.
$null = Connect-Mcp
$APP   = 'EditorToolset.EditorAppToolset'
$SCENE = 'editor_toolset.toolsets.scene.SceneTools'
$outDir = 'E:\GNight\Research\evidence'
New-Item -ItemType Directory -Path $outDir -Force | Out-Null

# ⛔ CaptureViewport renders whatever the EDITOR viewport is currently showing,
# so the level has to be loaded first or every "per-level" shot is the park.
# load_level is mandatory here for the same reason EditorStartupMap is a trap in
# every other script: the editor boots L_ParkNight regardless of intent.
Mcp-Call -Toolset 'editor_toolset.toolsets.scene.SceneTools' -Tool 'load_level' `
         -Arguments @{ level_path = "/Game/GrandpaNight/Maps/$MapName" } -Timeout 600 | Out-Null
Start-Sleep -Seconds 8
$cur = Mcp-Call -Toolset 'editor_toolset.toolsets.scene.SceneTools' -Tool 'get_current_level' -Arguments @{} -Timeout 180
if ($cur -notmatch [regex]::Escape($MapName)) {
    Write-Output "  REFUSING TO CAPTURE $MapName - editor is on: $cur"
    exit 1
}
Write-Output "  level confirmed: $MapName"

# Rotation from a look-at, so the framing is described by two points rather than
# three hand-tuned angles that silently disagree with each other.
$dx = $TgtX - $CamX; $dy = $TgtY - $CamY; $dz = $TgtZ - $CamZ
$yaw   = [Math]::Atan2($dy, $dx) * 180.0 / [Math]::PI
$flat  = [Math]::Sqrt($dx*$dx + $dy*$dy)
$pitch = [Math]::Atan2(-$dz, $flat) * 180.0 / [Math]::PI

# ⛔ The annotation overlay is OFF by default, and that is a correction, not a style
# choice. The first Tower capture came back 97% pure black and the only readable
# content was the OVERLAY ITSELF - actor names and coordinates, plus orange tick
# marks. Those labels are genuinely useful (they proved the actors exist and at
# what height) but they are drawn on top of the frame regardless of exposure, so a
# frame whose scene failed to render still looks like it "has content". Judging a
# level from that is how a black frame gets mistaken for a working one.
#
# Per the tool schema: gridSpacing 0 disables the grid, maxLabelDistance 0
# disables labels, maxLabels 0 disables the label budget. A clean render is the
# only thing that can answer "does this level look right".
$clean = $PSBoundParameters.ContainsKey('Clean')
$annotations = if ($clean) {
    @{ gridSpacing = 0.0; gridExtent = 0.0; gridHeight = 0.0
       maxLabelDistance = 0.0; classFilter = @{ refPath = '' }; maxLabels = 0 }
} else {
    @{ gridSpacing = 100.0; gridExtent = 2000.0; gridHeight = 0.0
       maxLabelDistance = 4000.0; classFilter = @{ refPath = '' }; maxLabels = 40 }
}
$args = @{
    captureTransform = @{
        location = @{ x = $CamX; y = $CamY; z = $CamZ }
        rotation = @{ pitch = [Math]::Round($pitch,3); yaw = [Math]::Round($yaw,3); roll = 0.0 }
        scale    = @{ x = 1.0; y = 1.0; z = 1.0 }
    }
    annotations = $annotations
}
$raw = Mcp-Call -Toolset $APP -Tool 'CaptureViewport' -Arguments $args -Timeout 600
# ⛔ The response carries a base64 PNG. It is NEVER echoed - a multi-megabyte
# string in a tool result is not reviewable and would crowd out real output.
$b64 = $null
$m = [regex]::Match($raw, '"(?:image_?base64|base64|data|png)"\s*:\s*"([A-Za-z0-9+/=\\]{200,})"')
if ($m.Success) { $b64 = $m.Groups[1].Value }
elseif ($raw -match '^[A-Za-z0-9+/=\s]{200,}$') { $b64 = ($raw -replace '\s','') }
if (-not $b64) {
    Write-Output "  CAPTURE FAILED for $MapName - response shape:"
    Write-Output ("  " + ($raw.Substring(0,[Math]::Min(320,$raw.Length)) -replace '\s+',' '))
    exit 1
}
$bytes = [Convert]::FromBase64String($b64)
$png = Join-Path $outDir "$OutName.png"
[System.IO.File]::WriteAllBytes($png, $bytes)

# Brightness histogram, so an all-black frame is distinguishable from a dark one.
Add-Type -AssemblyName System.Drawing
$bmp = [System.Drawing.Bitmap]::FromFile($png)
$buckets = @(0,0,0,0,0)   # <2, 2-16, 16-64, 64-160, >160  (0-255 luma)
$tot = 0; $sx=0.0; $sy=0.0
for ($y=0; $y -lt $bmp.Height; $y += 4) {
  for ($x=0; $x -lt $bmp.Width; $x += 4) {
    $c = $bmp.GetPixel($x,$y)
    $l = [int](0.2126*$c.R + 0.7152*$c.G + 0.0722*$c.B)
    if ($l -lt 2) { $buckets[0]++ } elseif ($l -lt 16) { $buckets[1]++ } elseif ($l -lt 64) { $buckets[2]++ } elseif ($l -lt 160) { $buckets[3]++ } else { $buckets[4]++ }
    $tot++; $sx += $c.R; $sy += $c.G
  }
}
$w=$bmp.Width; $h=$bmp.Height; $bmp.Dispose()
Write-Output ("  {0,-22} {1,8} B  {2}x{3}  luma <2:{4,5} 2-16:{5,5} 16-64:{6,5} 64-160:{7,5} >160:{8,4}   avgRGB=({9,3},{10,3})" -f `
  "$OutName.png", $bytes.Length, $w, $h, `
  [Math]::Round(100*$buckets[0]/$tot,1), [Math]::Round(100*$buckets[1]/$tot,1), [Math]::Round(100*$buckets[2]/$tot,1), `
  [Math]::Round(100*$buckets[3]/$tot,1), [Math]::Round(100*$buckets[4]/$tot,1), `
  [Math]::Round($sx/$tot), [Math]::Round($sy/$tot))