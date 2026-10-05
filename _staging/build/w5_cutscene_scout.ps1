<#
    w5_cutscene_scout.ps1 -- render candidate camera positions in the editor and LOOK at them,
    BEFORE rewriting the three LevelSequence assets.

    WHY THIS IS A SEPARATE TOOL AND NOT A PIE RUN
    ==============================================
    A PIE run proves the shot the ASSET produces; it cannot answer "would position P have worked",
    because the asset has to already say P.  This runs the editor's level-editing viewport through
    MCP CaptureViewport with an explicit captureTransform, so it can photograph 8-15 arbitrary
    poses per level with no PIE, no night, and no asset change -- about 90 s per level instead of
    about 7 minutes.  Then the assets are written once, informed.

    WHY captureTransform IS CORRECT HERE AND WAS WRONG IN run_camcut_pie.ps1
    ========================================================================
    run_camcut_pie.ps1's header is right that a captureTransform cannot photograph a Sequencer
    cut: the thing under test is the view target the ENGINE chose, and pinning a camera over it
    replaces the evidence with your own framing.  That objection is about VERIFICATION.  Here
    there is no cut under test and no view target to overwrite -- the whole point is to look
    through a camera of my choosing at geometry I have not measured.  The two uses do not
    overlap, and the evidence each produces is labelled by group in the filename
    (authored / baseline / probe) so a scout image can never be mistaken for a cut receipt.

    PER LEVEL: boot -> load_level -> assert the map THREE ways -> capture -> kill.
    LOAD ONCE per boot, and the three-way assert is not optional:
      Config/DefaultEngine.ini:3 sets EditorStartupMap to L_ParkNight, so an editor that boots
      without load_level measures the PARK no matter which level the script believes it opened.
      Five rounds of "floor" work in this project were aimed at the wrong map because of it.
      Three independent channels are checked, because any one of them can be the stale one:
        1. the MCP get_current_level return,
        2. the engine's own LogPlayLevel / map-load copy line in the log file,
        3. a literal read of the .umap that the load resolved to on disk.
#>
param(
    [Parameter(Mandatory)][string[]]$MapName,
    [string]$Group = '',                       # '' = all groups; 'authored' | 'baseline' | 'probe'
    [int]$TimeoutS = 240
)

$ErrorActionPreference = 'Stop'
$root = 'E:\GNight'
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$candPath = Join-Path $root '_staging\build\w5_cutscene_candidates.json'
$outRoot = Join-Path $root 'Research\evidence\cutscene_camcut_pie'

if (-not (Test-Path -LiteralPath $exe)) { throw "editor missing: $exe" }
if (-not (Test-Path -LiteralPath $candPath)) { throw "run w5_cutscene_candidates.py first: $candPath" }

$all = (Get-Content -LiteralPath $candPath -Raw | ConvertFrom-Json).candidates

$ANNOTATIONS = @{
    gridSpacing = 100; gridExtent = 0; gridHeight = 0
    maxLabelDistance = 0
    classFilter = @{ refPath = '/Script/Engine.StaticMeshActor' }
    maxLabels = 0
}

foreach ($map in $MapName) {
    $cands = @($all | Where-Object { $_.level -eq $map })
    if ($Group) { $cands = @($cands | Where-Object { $_.group -eq $Group }) }
    if ($cands.Count -eq 0) { Write-Output "== $map : no candidates, skipping"; continue }

    $shotDir = Join-Path $outRoot "scout_$map"
    New-Item -ItemType Directory -Force -Path $shotDir | Out-Null
    $mapPath = "/Game/GrandpaNight/Maps/$map.$map"
    $log = Join-Path $root "_staging\w5_scout_$map.log"
    $proj = Join-Path $root 'NightWithGrandpa.uproject'

    Write-Output ''
    Write-Output ('=' * 78)
    Write-Output "== SCOUT $map : $($cands.Count) candidate poses"
    Write-Output ('=' * 78)

    Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 5
    if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { throw "editor would not die" }

    # PackageRestoreData guard: without re-arming it the editor binds :8000 and then never
    # services HTTP. rebuild_and_launch.ps1:24-32 and run_camcut_pie.ps1:118-119 both record this.
    $prd = Join-Path $root 'Saved\PackageRestoreData.json'
    if (Test-Path -LiteralPath $prd) {
        $j = Get-Content -LiteralPath $prd -Raw | ConvertFrom-Json
        if ($j.PSObject.Properties.Name -contains 'IsSavePackage') {
            $j.IsSavePackage = $true
            $j | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $prd -Encoding utf8
        }
    }

    # Launch args copied from run_camcut_pie.ps1:188-192, which is MEASURED to produce an editor
    # that serves :8000 and can then be told to load another level. Two of my first guesses were
    # wrong in ways that cost a whole boot each:
    #   -unattended  -> the editor then refuses load_level with "the level has unsaved changes.
    #                    Save the level before loading it", which is not a real obstacle but a
    #                    save PROMPT in disguise, and answering it would mean writing to a map
    #                    that is not mine. So it is not used.
    #   -nosound      -> dropped with it, to keep the arg list identical to the measured one
    #                    rather than "equivalent".
    # NOT -WindowStyle Minimized: a minimised window has nothing to render, so every capture
    # returns success and writes no file (run_camcut_pie.ps1:181-187).
    #
    # ⛔ The value MUST stay quoted. -ExecCmds splits on COMMA (ParseExecCommands.cpp:28) and the
    # C runtime splits further on SPACE, so an unquoted value runs a console command named after
    # the script path -- i.e. it does nothing, and the level never changes. The engine echoes one
    # `Cmd:` line per argv entry, so a truncation of this is visible in the log.
    # ⛔ `py <path>` and NOT -ExecutePythonScript: the latter runs through FEditorPythonExecuter,
    # which calls RequestExit() and closes the editor during the next tick
    # (EditorPythonExecuter.cpp:71-78; recorded at run_camcut_pie.ps1:150-168).
    $cfgPath = Join-Path $root "_staging\w5_scout_config.json"
    @{ map = $map; timeout_s = 240 } | ConvertTo-Json | Set-Content -LiteralPath $cfgPath -Encoding utf8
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
        throw "$map : MCP never served :8000"
    }
    Write-Output '  MCP serving'

    $SCENE = 'editor_toolset.toolsets.scene.SceneTools'
    $APP = 'EditorToolset.EditorAppToolset'
    $fail = $false
    try {
        # The level is loaded by w5_load_level.py (MAP LOAD console command), NOT by the
        # bridge's load_level, which refuses on a dirty package. Wait for the loader's own
        # receipt, copied out of the log with a bounded retry because the engine holds -abslog
        # open until it is dead. A timeout here is a failure, not a reason to carry on and
        # photograph the park.
        $copy = Join-Path $root "_staging\w5_scout_$map.log.copy"
        $loaded = $false; $why = ''
        for ($i = 0; $i -lt 100; $i++) {
            Start-Sleep -Seconds 3
            $txt = ''
            try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; $txt = [System.IO.File]::ReadAllText($copy) } catch { }
            if ($txt -match '\[W5LOAD\] LOADED ' + [regex]::Escape($map)) { $loaded = $true; break }
            if ($txt -match '\[W5LOAD\] LOAD_FAILED') {
                $m = [regex]::Match($txt, '(?m)^.*\[W5LOAD\] LOAD_FAILED.*$')
                $why = $m.Value.Trim(); break
            }
            if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) { $why = 'editor exited'; break }
        }
        Write-Output "  loader says LOADED $map : $loaded $(if ($why) { "-- $why" })"
        if (-not $loaded) {
            $fail = $true
            Write-Output '  ==> REFUSING TO CAPTURE: the level under test was never loaded.'
            throw 'level not loaded'
        }

        # --- channel 1: the MCP bridge's own answer ---------------------------
        $ch1raw = [string](Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 120)
        $ch1 = $ch1raw -match [regex]::Escape($map)
        Write-Output "  assert ch1  get_current_level contains '$map' : $ch1"
        Write-Output "               raw: $(($ch1raw -replace '\s+', ' ').Substring(0, [Math]::Min(160, ($ch1raw -replace '\s+', ' ').Length)))"

        # --- channel 2: the engine's own log line, read from a COPY -----------
        # The engine holds -abslog open until it is fully dead, so ReadAllText on the live file
        # throws "being used by another process". AGENTS.md 3 trap 5b: swallow that and every
        # count downstream becomes 0 from a null -- a clean verdict built on no data. So copy with
        # a bounded retry and read the COPY.
        $ch2 = $false; $ch2line = ''; $copied = $false
        for ($i = 0; $i -lt 10; $i++) {
            try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; $copied = $true; break }
            catch { Start-Sleep -Milliseconds 700 }
        }
        if (-not $copied) {
            Write-Output "  assert ch2  COULD NOT COPY the live log after 10 retries : FAIL"
        } else {
            $txt = [System.IO.File]::ReadAllText($copy)
            # ⛔ A NAIVE SUBSTRING MATCH IS A FALSE PASS HERE, and it was one on the first run of
            # this script: the log's only mention of the path was
            #     LogScript: Warning: Cannot load '/Game/.../L_HomeDawn.L_HomeDawn': level does not exist.
            # which contains the path and is a FAILURE. So a mention only counts if it is not a
            # refusal to load. Any instrument whose positive case is "the string appears" has to
            # say what its negative case looks like, or it certifies the error message.
            $lines = [regex]::Matches($txt, '(?m)^.*' + [regex]::Escape($map) + '.*$')
            $refusal = 'Cannot load|does not exist|Failed to load|Unable to load|LogLinker: Warning'
            $good = @($lines | Where-Object { $_.Value -notmatch $refusal })
            $bad = @($lines | Where-Object { $_.Value -match $refusal })
            $ch2 = $good.Count -gt 0
            $ch2line = if ($good.Count) { $good[$good.Count - 1].Value.Trim() } else { '' }
            Write-Output "  assert ch2  engine log RESOLVED the level asset        : $ch2"
            Write-Output "               mentions: $($lines.Count), of which refusals: $($bad.Count)"
            if ($ch2line) { Write-Output "               last good line: $ch2line" }
            if ($bad.Count) { Write-Output "               last refusal : $($bad[$bad.Count-1].Value.Trim())" }
        }

        # --- channel 3: the .umap the path resolves to, on disk ---------------
        $umap = Join-Path $root "Content\GrandpaNight\Maps\$map.umap"
        $ch3 = Test-Path -LiteralPath $umap
        $bytes = if ($ch3) { (Get-Item -LiteralPath $umap).Length } else { 0 }
        Write-Output "  assert ch3  $map.umap exists on disk ($bytes B)        : $ch3"

        if (-not ($ch1 -and $ch2 -and $ch3)) {
            $fail = $true
            Write-Output "  ==> MAP ASSERTION FAILED -- refusing to capture. Every image below would"
            Write-Output "      be of the wrong level, which is the exact failure this check exists for."
        } else {
            Write-Output "  ==> all three agree: measuring $map"
            foreach ($c in $cands) {
                $xf = @{
                    location = $c.location
                    rotation = $c.rotation
                    scale    = @{ x = 1.0; y = 1.0; z = 1.0 }
                }
                $file = Join-Path $shotDir ("{0}__{1}.png" -f $c.group, $c.label)
                try {
                    $raw = Mcp-Call -Toolset $APP -Tool 'CaptureViewport' `
                        -Arguments @{ captureTransform = $xf; annotations = $ANNOTATIONS; bShowUI = $false } `
                        -Timeout $TimeoutS
                } catch {
                    Write-Output ("  {0,-34} CAPTURE THREW {1}" -f $c.label, $_.Exception.Message)
                    continue
                }
                $s = [string]$raw
                if ($s -match 'needs a default value') {
                    Write-Output ("  {0,-34} SCHEMA ERROR -- captureTransform rejected" -f $c.label)
                    continue
                }
                $m = [regex]::Matches($s, '"data"\s*:\s*"([A-Za-z0-9+/=]+)"')
                if (-not $m.Count) {
                    Write-Output ("  {0,-34} NO IMAGE in the return (viewport had nothing renderable)" -f $c.label)
                    continue
                }
                $best = ($m | Sort-Object { $_.Groups[1].Value.Length } -Descending)[0]
                [System.IO.File]::WriteAllBytes($file, [Convert]::FromBase64String($best.Groups[1].Value))
                $len = (Get-Item -LiteralPath $file).Length
                Write-Output ("  {0,-34} {1,8} B   {2}" -f $c.label, $len, $c.note)
                # The viewport must be given a frame at the new pose before the next read, or
                # consecutive captures can return the previous pose's image.
                Start-Sleep -Milliseconds 900
            }
        }
    } catch {
        Write-Output "  MCP stage failed: $($_.Exception.Message)"
        $fail = $true
    } finally {
        Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
        Start-Sleep -Seconds 4
    }
    if ($fail) { Write-Output "== $map : SCOUT INCOMPLETE -- see above" }
}
Write-Output ''
Write-Output "scout images under $outRoot\scout_<Level>\"
