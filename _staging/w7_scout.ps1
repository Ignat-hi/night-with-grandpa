<#
    w7_scout.ps1 -- render the CS_03_Dawn candidate vantages and LOOK at them, before the asset is
    rewritten.

    WHY THIS IS A SEPARATE TOOL AND NOT A PIE RUN
    ==============================================
    A PIE run proves the shot the ASSET produces; it cannot answer "would vantage A have worked",
    because the asset has to already say A. This drives the editor's level-editing viewport through
    MCP CaptureViewport with an explicit captureTransform, so it can photograph arbitrary poses
    with no PIE, no night, and no asset change.

    It is w5_cutscene_scout.ps1 with three changes, and each is a fix rather than a preference:
      1. -Candidates / -OutDir are parameters, so this lane does not have to overwrite the previous
         lane's candidate JSON and invalidate the images its own receipts cite.
      2. the images go under _staging/w7_scout/ rather than Research/evidence/, because they are
         DECISION INPUT for an asset that is not written yet. Promoting them to evidence is a
         separate, deliberate act -- AGENTS.md 4.1, "a render nobody committed is a render that did
         not happen", cuts the other way: a render nobody has decided about is not evidence yet.
      3. the MAP LOAD config file is w5_load_level.py's OWN hardcoded
         _staging/w5_scout_config.json (w5_load_level.py:45 -- it takes no path argument), so
         this lane writes that scratch file rather than cloning the loader. It is a per-boot
         scratch input, not a receipt: w5_cutscene_scout.ps1 overwrites it too, and nothing
         downstream reads it after the load.

    PER BOOT: load_level -> assert the map THREE ways -> capture -> kill. LOAD ONCE.
    EditorStartupMap is the park (Config/DefaultEngine.ini:3), so an editor that boots without
    load_level measures the PARK no matter what this script believes it opened. Three independent
    channels are checked because any one of them can be the stale one:
      1. the MCP get_current_level return,
      2. the engine's own map-load line in the log,
      3. a literal read of the .umap on disk.
    Channel 2 REJECTS a line that merely CONTAINS the level path: the log's only mention is
    sometimes "Cannot load '...': level does not exist", which contains the path and is a failure.
#>
param(
    [Parameter(Mandatory)][string]$MapName,
    [string]$Candidates = 'E:\GNight\_staging\build\w7_scout_candidates.json',
    [string]$OutDir = 'E:\GNight\_staging\w7_scout',
    [int]$TimeoutS = 240
)

$ErrorActionPreference = 'Stop'
$root = 'E:\GNight'
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$proj = Join-Path $root 'NightWithGrandpa.uproject'

if (-not (Test-Path -LiteralPath $exe)) { throw "editor missing: $exe" }
if (-not (Test-Path -LiteralPath $Candidates)) { throw "candidates missing: $Candidates" }

$cands = @((Get-Content -LiteralPath $Candidates -Raw | ConvertFrom-Json).candidates |
           Where-Object { $_.level -eq $MapName })
if ($cands.Count -eq 0) { throw "no candidates for $MapName in $Candidates" }

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$log = Join-Path $root '_staging\w7_scout.log'
$copy = "$log.copy"
$cfg = Join-Path $root '_staging\w5_scout_config.json'

Write-Output ('=' * 78)
Write-Output "== W7 SCOUT $MapName : $($cands.Count) poses -> $OutDir"
Write-Output ('=' * 78)

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 5
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { throw 'editor would not die' }

# PackageRestoreData guard: without re-arming it the editor binds :8000 and then never services
# HTTP (rebuild_and_launch.ps1:24-32 and w5_cutscene_scout.ps1:79-86 both record this).
$prd = Join-Path $root 'Saved\PackageRestoreData.json'
if (Test-Path -LiteralPath $prd) {
    $j = Get-Content -LiteralPath $prd -Raw | ConvertFrom-Json
    if ($j.PSObject.Properties.Name -contains 'IsSavePackage') {
        $j.IsSavePackage = $true
        $j | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $prd -Encoding utf8
    }
}

@{ map = $MapName; timeout_s = 240 } | ConvertTo-Json | Set-Content -LiteralPath $cfg -Encoding utf8

# `py <path>` and NOT -ExecutePythonScript: the latter runs through FEditorPythonExecuter, which
# calls RequestExit() and closes the editor on the next tick (EditorPythonExecuter.cpp:71-78).
# NOT -WindowStyle Minimized: a minimised window has nothing to render, so every capture returns
# success and writes no file.
$exec = '-ExecCmds="py ' + (Join-Path $root '_staging\build\w5_load_level.py') + '"'
Write-Output "  launch -ExecCmds=$exec"
Start-Process -FilePath $exe -ArgumentList @(
    "`"$proj`"", '-log', "-abslog=`"$log`"", $exec, '-ForceEnablePython',
    '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000',
    '-ResX=1280', '-ResY=720', '-windowed', '-NoLiveCoding'
) | Out-Null

. (Join-Path $root '_staging\mcp.ps1')
$up = $false
for ($i = 0; $i -lt 90; $i++) {
    Start-Sleep -Seconds 3
    try { if (Connect-Mcp) { $up = $true; break } } catch { }
}
if (-not $up) {
    Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
    throw 'MCP never served :8000'
}
Write-Output '  MCP serving'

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
$fail = $false
try {
    $loaded = $false; $why = ''
    for ($i = 0; $i -lt 100; $i++) {
        Start-Sleep -Seconds 3
        $txt = ''
        try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; $txt = [System.IO.File]::ReadAllText($copy) } catch { }
        if ($txt -match '\[W5LOAD\] LOADED ' + [regex]::Escape($MapName)) { $loaded = $true; break }
        if ($txt -match '\[W5LOAD\] LOAD_FAILED') {
            $m = [regex]::Match($txt, '(?m)^.*\[W5LOAD\] LOAD_FAILED.*$'); $why = $m.Value.Trim(); break
        }
        if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) { $why = 'editor exited'; break }
    }
    Write-Output "  loader says LOADED $MapName : $loaded $(if ($why) { "-- $why" })"
    if (-not $loaded) { $fail = $true; throw 'level not loaded' }

    # --- channel 1 ---------------------------------------------------------------
    $ch1raw = [string](Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 120)
    $ch1 = $ch1raw -match [regex]::Escape($MapName)
    Write-Output "  assert ch1  get_current_level contains '$MapName' : $ch1"

    # --- channel 2: the engine's own log, read from a COPY ------------------------
    # The engine holds -abslog open until it is dead, so ReadAllText on the live file throws
    # "being used by another process"; swallow that and every count downstream becomes 0 from a
    # null (AGENTS.md 3 trap 5b).
    $ch2 = $false; $ch2line = ''; $copied = $false
    for ($i = 0; $i -lt 10; $i++) {
        try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; $copied = $true; break }
        catch { Start-Sleep -Milliseconds 700 }
    }
    if ($copied) {
        $txt = [System.IO.File]::ReadAllText($copy)
        $lines = [regex]::Matches($txt, '(?m)^.*' + [regex]::Escape($MapName) + '.*$')
        $refusal = 'Cannot load|does not exist|Failed to load|Unable to load|LogLinker: Warning'
        $good = @($lines | Where-Object { $_.Value -notmatch $refusal })
        $ch2 = $good.Count -gt 0
        if ($good.Count) { $ch2line = $good[$good.Count - 1].Value.Trim() }
        Write-Output "  assert ch2  engine log RESOLVED the level asset        : $ch2"
        Write-Output "               mentions: $($lines.Count); last good: $ch2line"
    } else {
        Write-Output '  assert ch2  COULD NOT COPY the live log after 10 retries : FAIL'
    }

    # --- channel 3: the .umap on disk --------------------------------------------
    $umap = Join-Path $root "Content\GrandpaNight\Maps\$MapName.umap"
    $ch3 = Test-Path -LiteralPath $umap
    Write-Output "  assert ch3  $MapName.umap on disk ($((Get-Item -LiteralPath $umap).Length) B) : $ch3"

    if (-not ($ch1 -and $ch2 -and $ch3)) {
        $fail = $true
        Write-Output '  ==> MAP ASSERTION FAILED -- refusing to capture. Every image below would be'
        Write-Output '      of the wrong level, which is the exact failure this check exists for.'
        throw 'map assertion failed'
    }
    Write-Output "  ==> all three agree: measuring $MapName"
    foreach ($c in $cands) {
        $xf = @{
            location = $c.location
            rotation = $c.rotation
            scale    = @{ x = 1.0; y = 1.0; z = 1.0 }
        }
        $file = Join-Path $OutDir ("$($c.label).png")
        try {
            $raw = Mcp-Call -Toolset $APP -Tool 'CaptureViewport' `
                -Arguments @{ captureTransform = $xf; annotations = $ANNOTATIONS; bShowUI = $false } `
                -Timeout $TimeoutS
        } catch {
            Write-Output ("  {0,-32} CAPTURE THREW {1}" -f $c.label, $_.Exception.Message); continue
        }
        $s = [string]$raw
        if ($s -match 'needs a default value') {
            Write-Output ("  {0,-32} SCHEMA ERROR -- captureTransform rejected" -f $c.label); continue
        }
        $m = [regex]::Matches($s, '"data"\s*:\s*"([A-Za-z0-9+/=]+)"')
        if (-not $m.Count) {
            Write-Output ("  {0,-32} NO IMAGE (viewport had nothing renderable)" -f $c.label); continue
        }
        $best = ($m | Sort-Object { $_.Groups[1].Value.Length } -Descending)[0]
        [System.IO.File]::WriteAllBytes($file, [Convert]::FromBase64String($best.Groups[1].Value))
        Write-Output ("  {0,-32} {1,8} B   {2}" -f $c.label, (Get-Item -LiteralPath $file).Length, $c.note)
        # The viewport must be given a frame at the new pose before the next read, or consecutive
        # captures can return the PREVIOUS pose's image.
        Start-Sleep -Milliseconds 900
    }
} catch {
    Write-Output "  MCP stage failed: $($_.Exception.Message)"
    $fail = $true
} finally {
    Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 4
}
if ($fail) { Write-Output "== $MapName : SCOUT INCOMPLETE -- see above" }
else { Write-Output "== $MapName : $($cands.Count) poses captured" }
