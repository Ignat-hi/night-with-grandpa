# w10_scout.ps1 -- RENDER the candidate vantages, because the arithmetic cannot see a wall.
#
# WHY RENDER AND NOT TRUST w10_cs03_vantage.py
# =============================================
# That file certifies ANGLE and is blind to OCCLISION, and on this level the blindness is the whole
# problem. Its own output says every clear candidate sits within ~60 cm of a wall (x=1550 against
# floor edges at 1520 and 1587) and at z=415, which is INSIDE the ceiling slab spanning z 270..420.
# A camera inside a wall photographs a wall and a camera inside a ceiling photographs a ceiling,
# and both score perfectly on the cone.
#
# The project's own rule applies and it is quoted rather than paraphrased: "in-frustum is a claim
# about a field; visibility is a claim about the screen" (AGENTS.md 4.1). The render is the gate.
#
# WHAT IS AND IS NOT IN THESE PICTURES
# ====================================
# CaptureViewport renders the LEVEL-EDITING viewport. The census found one BP_Threat_C in the level,
# so a figure may or may not appear, and where he stands is NOT the authored path -- these images
# answer "is there floor and furniture between the lens and where he will be", and "does the room
# read", and nothing about timing. An empty spot and a pawn standing in it are the same pixels,
# which is exactly why this instrument cannot photograph the SHOT and only the ROOM.
#
# WRITES: PNGs into Research/evidence/cutscene_w10_vantage/ (committed evidence, not Saved/, which
# is gitignored -- a render nobody committed is a render that did not happen).
# Does NOT write the map. No actor is added, moved or deleted. Read-only apart from the PNGs.
param(
  [string]$OutDir = 'E:\GNight\Research\evidence\cutscene_w10_vantage',
  [string]$Json   = 'E:\GNight\_staging\build\w10_cs03_vantage.json'
)
$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'
$SCENE = 'editor_toolset.toolsets.scene.SceneTools'
$APP   = 'EditorToolset.EditorAppToolset'

# All six annotation keys are REQUIRED (AGENTS.md 2.5 contract 3). Omitting any one returns an
# error that reads like a camera failure.
$ANNOTATIONS = @{
  gridSpacing = 100; gridExtent = 0; gridHeight = 0; maxLabelDistance = 0
  classFilter = @{ refPath = '/Script/Engine.StaticMeshActor' }
  maxLabels   = 0
}

if (-not (Connect-Mcp)) { Write-Output 'MCP NOT CONNECTED'; exit 1 }

# MAP ASSERTED BEFORE ANY RENDER. EditorStartupMap is the park, so an unasserted capture is a
# picture of the wrong level and would look like a fine answer.
$want = 'L_HomeDawn'
$g = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 180
Write-Output "get_current_level -> $g"
if (([string]$g) -notmatch [regex]::Escape($want)) { Write-Output "MAP MISMATCH ($want) - stopping"; exit 1 }
$log = 'E:\GNight\Saved\Logs\NightWithGrandpa.log'
$h = (Read-LiveLog $log) | Select-String -Pattern ([regex]::Escape($want)) | Select-Object -Last 1
Write-Output ("MAP ASSERTED: get_current_level + engine log '{0}'" -f $h.Line.Trim())
Start-Sleep -Seconds 3

if (-not (Test-Path -LiteralPath $OutDir)) { New-Item -ItemType Directory -Path $OutDir | Out-Null }

function Save-Shot($Path, $Loc, $Yaw, $Pitch) {
    $xf = @{ location = @{ x = $Loc[0]; y = $Loc[1]; z = $Loc[2] }
            rotation = @{ pitch = $Pitch; yaw = $Yaw; roll = 0.0 }
            scale    = @{ x = 1.0; y = 1.0; z = 1.0 } }
    $raw = $null
    try { $raw = Mcp-Call -Toolset $APP -Tool 'CaptureViewport' `
            -Arguments @{ captureTransform = $xf; annotations = $ANNOTATIONS; bShowUI = $false } `
            -Timeout 300 } catch { return ('EXC ' + $_.Exception.Message) }
    if (-not $raw) { return 'empty' }
    $data = $null; $v = $null
    try { $v = ([string]$raw).Trim() | ConvertFrom-Json } catch {}
    if ($v) { if ($v.PSObject.Properties.Name -contains 'returnValue') { $v = $v.returnValue }
              if ($v -and $v.PSObject.Properties.Name -contains 'image' -and $v.image) { $data = $v.image.data } }
    if (-not $data) {
        $m = [regex]::Matches([string]$raw, '"data"\s*:\s*"([A-Za-z0-9+/=]+)"') |
             Sort-Object { $_.Groups[1].Value.Length } -Descending
        if ($m.Count) { $data = $m[0].Groups[1].Value }
    }
    if (-not $data) { return 'no data' }
    try { [System.IO.File]::WriteAllBytes($Path, [Convert]::FromBase64String($data)) } catch { return 'decode' }
    return $null
}

$poses = (Get-Content -Raw $Json | ConvertFrom-Json).render_poses
Write-Output ""
Write-Output ("rendering {0} poses" -f $poses.Count)
foreach ($p in $poses) {
    $out = Join-Path $OutDir ("{0}.png" -f $p.label)
    $err = $null
    # Two attempts: the first call after a viewport move is the one that most often returns a
    # frame captured before the move settled, and a stale frame is worse than no frame because it
    # is indistinguishable from a good one at a glance.
    for ($i = 0; $i -lt 2; $i++) {
        $err = Save-Shot $out $p.loc $p.yaw_deg $p.pitch_deg
        if ($err) { break }
        Start-Sleep -Seconds 2
        # discard the first, keep the second: the move has settled by then
        $tmp = "$out.first"
        Move-Item $out $tmp -Force
        $err = Save-Shot $out $p.loc $p.yaw_deg $p.pitch_deg
        if (Test-Path $tmp) { Remove-Item $tmp -Force }
        break
    }
    if ($err) { Write-Output ("  {0,-14} FAILED: {1}" -f $p.label, $err) }
    else {
        $len = (Get-Item $out).Length
        Write-Output ("  {0,-14} {1,9} bytes   union {2,5:N2}  path {3,5:N2}  dmin {4,5:N2} m  yaw {5,7:N2}" -f `
            $p.label, $len, $p.union_worst, $p.path_worst, $p.dmin_m, $p.yaw_deg)
    }
    Start-Sleep -Milliseconds 400
}
Write-Output ""
Write-Output "done -> $OutDir"
