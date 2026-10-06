<#
    w8_cloth.ps1 -- JOB 2, one editor boot: spawn the character, capture A, bind, capture B.

    WHY MCP AND NOT take_high_res_screenshot
    =========================================
    AutomationLibrary.take_high_res_screenshot dispatches a render TASK and returns. Polling for
    the file from inside the same synchronous Python call starves that task: the first attempt
    looped 40 times with no sleep and every capture came back 0 B. Over MCP the capture is a
    separate HTTP request, so the editor keeps ticking between the request and the file appearing
    -- which is the same reason every scout render in this project was taken this way.

    WHY ONE BOOT FOR BOTH CAPTURES
    ==============================
    Two boots would differ by auto-exposure and by whatever the previous boot left behind, and
    neither is the bind. Same actor, same rig, same transform, same boot: the only difference
    between A and B is the bind. That is the control the exposure artifact (AGENTS.md 3 trap 4)
    would otherwise destroy.

    THE SEQUENCE
    ============
      1. `py w8_cloth_spawn.py`  -- spawn GN_Grandpa on a lit rig. Reads the transform BACK.
      2. MCP CaptureViewport     -> A_before_unbound.png
      3. `py w8_cloth_bind.py`   -- the bind, then respawn so the render is a fresh load
      4. MCP CaptureViewport     -> B_after_bound.png
      5. hash BP_Threat and GN_Grandpa before and after

    NOT -ExecutePythonScript: FEditorPythonExecuter calls RequestExit() and closes the editor on
    the next tick. NOT -WindowStyle Minimized: a minimised window has nothing to render, so every
    capture reports success and writes no file.
#>
param([int]$TimeoutS = 900)

$ErrorActionPreference = 'Continue'
$root = 'E:\GNight'
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$proj = Join-Path $root 'NightWithGrandpa.uproject'
$log = Join-Path $root '_staging\w8cloth.log'
$copy = "$log.copy"
$outdir = Join-Path $root '_staging\w8_cloth'
New-Item -ItemType Directory -Force -Path $outdir | Out-Null

$SCENE = 'editor_toolset.toolsets.scene.SceneTools'
$APP = 'EditorToolset.EditorAppToolset'
# All SIX annotation keys are required by CaptureViewport on this build; omitting any one is a
# schema refusal, not a default (AGENTS.md 2.5 contract 3).
$ANNOTATIONS = @{
    gridSpacing = 100; gridExtent = 0; gridHeight = 0
    maxLabelDistance = 0
    classFilter = @{ refPath = '/Script/Engine.StaticMeshActor' }
    maxLabels = 0
}

function Read-Log {
    try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop } catch { }
    if (Test-Path -LiteralPath $copy) { return [System.IO.File]::ReadAllText($copy) }
    return ''
}

function Wait-Receipt([string]$rel, [int]$secs) {
    $full = Join-Path $root $rel
    for ($i = 0; $i -lt [int]($secs / 5); $i++) {
        Start-Sleep -Seconds 5
        if (Test-Path -LiteralPath $full) {
            $age = (Get-Date) - (Get-Item -LiteralPath $full).LastWriteTime
            if ($age.TotalSeconds -lt 120) { return $true }
        }
        if ((Read-Log) -match 'Traceback \(most recent call last\)') { return $false }
        if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) { return $false }
    }
    return $false
}

function Run-Py([string]$script, [string]$receipt) {
    # `py <path>` over ExecCmds: a second -ExecCmds on the command line would be truncated, which
    # is the failure that looks exactly like a hung editor (AGENTS.md 3 trap 5b). So this runs
    # the script through the editor's own console over MCP instead of relaunching.
    $exec = 'py ' + $script
    $null = Mcp-Call -Toolset $APP -Tool 'ExecuteConsoleCommand' `
        -Arguments @{ command = $exec } -Timeout 120
    return (Wait-Receipt $receipt 300)
}

function Capture([string]$tag, $location, [double]$pitch, [double]$yaw) {
    $xf = @{
        location = @{ x = $location[0]; y = $location[1]; z = $location[2] }
        rotation = @{ pitch = $pitch; yaw = $yaw; roll = 0.0 }
        scale = @{ x = 1.0; y = 1.0; z = 1.0 }
    }
    $file = Join-Path $outdir "w8_cloth_$tag.png"
    if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file -Force }
    try {
        $raw = [string](Mcp-Call -Toolset $APP -Tool 'CaptureViewport' `
                -Arguments @{ captureTransform = $xf; annotations = $ANNOTATIONS; bShowUI = $false } `
                -Timeout $TimeoutS)
    } catch {
        Write-Output "  $tag CAPTURE THREW $($_.Exception.Message)"
        return 0
    }
    $m = [regex]::Matches($raw, '"data"\s*:\s*"([A-Za-z0-9+/=]+)"')
    if (-not $m.Count) {
        Write-Output "  $tag NO IMAGE (viewport had nothing renderable)"
        return 0
    }
    $best = ($m | Sort-Object { $_.Groups[1].Value.Length } -Descending)[0]
    [System.IO.File]::WriteAllBytes($file, [Convert]::FromBase64String($best.Groups[1].Value))
    $len = (Get-Item -LiteralPath $file).Length
    Write-Output "  $tag -> $len B"
    # The viewport must be given a frame at the new pose before the next read, or consecutive
    # captures return the PREVIOUS pose's image.
    Start-Sleep -Milliseconds 1200
    return $len
}

Write-Output ('=' * 78)
Write-Output '== W8 JOB 2 : cloak bind, A/B in one boot'
foreach ($n in @('GN_Grandpa', 'BP_Threat', 'CA_GN_Cloak')) {
    $p = Join-Path $root "Content\GN_Character\$n.uasset"
    $f = Get-Item -LiteralPath $p
    Write-Output ("   BEFORE {0,-14} {1,9} B  {2}  {3}" -f $n, $f.Length,
        $f.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'),
        (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.Substring(0, 16))
}

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 5
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { throw 'editor would not die' }

# PackageRestoreData guard, without which the editor binds :8000 and never services HTTP.
$prd = Join-Path $root 'Saved\PackageRestoreData.json'
if (Test-Path -LiteralPath $prd) {
    $j = Get-Content -LiteralPath $prd -Raw | ConvertFrom-Json
    if ($j.PSObject.Properties.Name -contains 'IsSavePackage') {
        $j.IsSavePackage = $true
        $j | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $prd -Encoding utf8
    }
}

$spawn = Join-Path $root '_staging\build\w8_cloth_spawn.py'
$exec = '-ExecCmds="py ' + $spawn + '"'
Write-Output "== launch -ExecCmds=$exec"
$launched = Get-Date
Start-Process -FilePath $exe -ArgumentList @(
    "`"$proj`"", '-log', "-abslog=`"$log`"", $exec, '-ForceEnablePython',
    '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000',
    '-ResX=1280', '-ResY=720', '-windowed', '-NoLiveCoding'
) | Out-Null

. (Join-Path $root '_staging\mcp.ps1')
# 700 s, not 270 s. Measured on this box: with AllToolsets mounted the editor spends ~97 s in
# DerivedDataCache maintenance and is still not serving MCP at 4.5 min, and the log copy taken
# during boot shows no "Starting MCP server" line at all -- which reads as "MCP is broken" when
# it is only "MCP has not started yet".
$up = $false
for ($i = 0; $i -lt 235; $i++) {
    Start-Sleep -Seconds 3
    try { if (Connect-Mcp) { $up = $true; break } } catch { }
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) {
        Write-Output '== the editor exited before MCP came up'
        break
    }
}
if (-not $up) {
    Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
    throw 'MCP never served :8000'
}
Write-Output '== MCP serving'

$rc = Join-Path $root '_staging\w8_cloth_spawn.json'
if (Test-Path -LiteralPath $rc) { Remove-Item -LiteralPath $rc -Force }
# 700 s, not 420. Measured: with AllToolsets mounted the editor is still at frame 12 of boot at
# 11 s of log time and the `py` command lands far later; the run that looked like "the script
# did not run" was a wait that gave out while the editor was still booting.
#
# The freshness test is against LAUNCH TIME, not against now-minus-120s. The MCP connect wait
# above can burn three minutes on its own, by which point a perfectly good receipt written one
# minute into the boot is already "stale" -- and that is what made three consecutive runs report
# "the script did not run" while the log plainly showed it had. The receipt file is the only
# completion marker trusted, and it must simply be newer than the editor we launched.
$ok = $false
for ($i = 0; $i -lt 200; $i++) {
    Start-Sleep -Seconds 5
    if (Test-Path -LiteralPath $rc) {
        if ((Get-Item -LiteralPath $rc).LastWriteTime -gt $launched) { $ok = $true; break }
    }
    if ($i % 6 -eq 5) {
        $n = (Read-Log) -split "`n"
        Write-Output "   ...waiting for the spawn receipt ($([int](($i+1)*5))s, log $($n.Count) lines)"
    }
    if ((Read-Log) -match 'Traceback \(most recent call last\)') { break }
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) { break }
}
if (-not $ok) {
    Write-Output '== the spawn script did not land a receipt -- aborting before any capture'
    (Read-Log) -split "`n" | Where-Object { $_ -match 'W8SP|Traceback|LogPython: Error' } |
        Select-Object -First 25 | ForEach-Object { Write-Output ('   ' + $_.Trim()) }
    Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
    throw 'no spawn receipt'
}
$sp = Get-Content -LiteralPath $rc -Raw | ConvertFrom-Json
Write-Output "== spawn: map=$($sp.map) actor=$($sp.actor) at $($sp.actor_location -join ', ')"

# Which tools does this build actually expose? Run-Py depends on ExecuteConsoleCommand existing,
# and an assumed tool name that is absent fails as "no such tool", which reads like the editor
# being broken rather than the script naming something wrong.
try {
    $names = @(Get-ToolNames -Toolset $APP)
    Write-Output "== EditorAppToolset exposes $($names.Count) tools; ExecuteConsoleCommand present: $($names -contains 'ExecuteConsoleCommand')"
    Write-Output ("   " + ($names -join ', '))
} catch {
    Write-Output "== tool listing failed: $($_.Exception.Message)"
}

# Aim at the chest. The camera sits 8.6 m south of the rig, a little above the origin, looking
# very slightly down -- the same geometry as a coverage shot rather than a macro lens, so the
# cloak is judged in the scale it will actually be seen at.
$al = $sp.actor_location
$camX = [double]$al[0]
$camY = [double]$al[1] - 860.0
$camZ = [double]$al[2] + 130.0
$tgtZ = [double]$al[2] + 95.0
$dx = [double]$al[0] - $camX
$dy = [double]$al[1] - $camY
$dz = $tgtZ - $camZ
$pitch = [math]::Atan2($dz, [math]::Sqrt($dx * $dx + $dy * $dy)) * 180.0 / [math]::PI
$yaw = [math]::Atan2($dy, $dx) * 180.0 / [math]::PI
Write-Output ("== capture transform: loc ({0}, {1}, {2}) rot (pitch {3:N2} yaw {4:N2})" -f $camX, $camY, $camZ, $pitch, $yaw)

$a = Capture 'A_before_unbound' @($camX, $camY, $camZ) $pitch $yaw

$rc2 = Join-Path $root '_staging\w8_cloth_bind.json'
if (Test-Path -LiteralPath $rc2) { Remove-Item -LiteralPath $rc2 -Force }
$bindOk = Run-Py 'E:\GNight\_staging\build\w8_cloth_bind.py' '_staging\w8_cloth_bind.json'
Write-Output "== the bind script reported: $bindOk"
Start-Sleep -Seconds 2

$b = Capture 'B_after_bound' @($camX, $camY, $camZ) $pitch $yaw

Start-Sleep -Seconds 3
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4

Write-Output ''
Write-Output '== SCRIPT LOG LINES, verbatim from a COPY of the engine log'
$txt = Read-Log
$lines = $txt -split "`n"
$hit = @($lines | Where-Object { $_ -match '\[W8(SP|BD)\]' })
if ($hit.Count -eq 0) { Write-Output '   (no [W8SP]/[W8BD] lines -- nothing ran)' }
else { $hit | ForEach-Object { Write-Output ('   ' + ($_ -replace '^.*?(\[W8)', '$1')) } }
$fails = @($lines | Where-Object { $_ -match 'Traceback|LogPython: Error|Fatal error' })
Write-Output ''
Write-Output "== errors in the log: $($fails.Count)"
$fails | Select-Object -First 15 | ForEach-Object { Write-Output ('   ' + $_.Trim()) }

Write-Output ''
Write-Output '== AFTER'
foreach ($n in @('GN_Grandpa', 'BP_Threat', 'CA_GN_Cloak')) {
    $p = Join-Path $root "Content\GN_Character\$n.uasset"
    $f = Get-Item -LiteralPath $p
    Write-Output ("   AFTER  {0,-14} {1,9} B  {2}  {3}" -f $n, $f.Length,
        $f.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'),
        (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.Substring(0, 16))
}
Write-Output ''
Write-Output "== A_before_unbound : $a B"
Write-Output "== B_after_bound    : $b B"
