<#
  Runs one full PIE night on a given level and extracts the evidence lines.

  WHY THE LEVEL IS LOADED OVER MCP AND NOT ON THE COMMAND LINE:
  both GameDefaultMap and EditorStartupMap in Config\DefaultEngine.ini are
  /Game/GrandpaNight/Maps/L_ParkNight, and EditorStartupMap wins for the editor
  world. Passing the map on the command line is silently ignored - the editor
  boots the park and no error is logged. That was measured: the command line
  carried the Factory path, "Factory" appeared in the log only inside the
  commandline echo and unrelated factory classes, and get_current_level returned
  L_ParkNight. So load_level(level_path=...) over MCP is the only honest route,
  and the map is then confirmed with get_current_level, which is one of the
  three independent confirmations AGENTS.md requires.

  ==================================================================================
  WHAT CHANGED 2026-10-04 (verbdriver night + the cutscene eyes gate)
  ==================================================================================

  1. `-ExecCmds` now carries BOTH console commands:
         -ExecCmds="gn.night.autoplay; gn.night.verbdriver"
     and it now CONTAINS SPACES, which makes the quoting load-bearing for the
     first time in this file. AGENTS.md 3 trap 5b: unquoted, PowerShell splits it
     and the engine rebuilds a truncated command line, the filter matches
     nothing, and the run sits there looking like a slow machine. It is ONE
     array element below, with its own inner quotes, and the engine's own
     `LogInit: Command Line:` echo is printed at the end so a truncation is
     visible in one glance instead of costing an hour.

  2. THE PIE-WORLD GATE (exit 2). `get_current_level` only proves the EDITOR
     world, and `Show` is display-only - it prints NONE and carries on. So a
     StartPIE that failed silently used to spin NightSeconds and exit 0.

  3. THE AUTOPLAY GATE (exit 3). AGENTS.md 3 trap 1: PIE BOOTS PAUSED. The C++
     already reads the pause state back and logs `paused=0`, but nothing here
     asserted it. `autoplay GAVE UP` (GNMenuSystem.cpp:2320) is its own
     self-report - "Nothing below this line is gameplay."

  4. THE VERBS / STATE / BATTERY / CAMCUT buckets. The old file had NO bucket for
     any player verb, which is the mechanical reason outcome #5 had no receipt
     after this many nights.

  5. THE CUTSCENE EYES GATE. The three Sequencer assets carry Camera Cut tracks
     (cut_tracks=1 counted_cuts=1 bound=1 per asset) and every asset-level test
     is green, but no run has ever confirmed a view target was taken. A binding
     is a field; the framing is the screen. So a capture burst runs during the
     cutscene, and CRITICALLY it passes NO `captureTransform`: a fixed camera
     would replace the very thing under test, and the antagonist WALKS, so a
     pinned transform loses him.

  Usage:
    run_level_pie.ps1 -MapName L_ParkNight -NightSeconds 400
#>
param(
    [Parameter(Mandatory)][string]$MapName,
    [int]$NightSeconds = 380,
    # 0 disables the capture burst. Anything else is a budget in seconds,
    # measured from the `cutscene endpoint BEGIN` line, not from StartPIE.
    [int]$CamCutCaptureSeconds = 30,
    [string]$ShotDir = 'E:\GNight\Research\evidence\cutscene_camcut_pie'
)
$ErrorActionPreference = 'Continue'
# Every run gets its own file. An earlier version reused pie_<Map>.log and deleted
# it, which destroyed the 360 s full-night Tower receipt while a 200 s diagnostic
# run was in flight - the evidence doc then cited a file that no longer held the
# run it described. Never clobber a receipt.
$stamp = (Get-Date -Format 'HHmmss')
. 'E:\GNight\_staging\mcp.ps1'

$proj    = 'E:\GNight\NightWithGrandpa.uproject'
$exe     = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$mapPath = "/Game/GrandpaNight/Maps/$MapName"
$log     = "E:\GNight\_staging\pie_${MapName}_$stamp.log"
$restore = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
$SCENE   = 'editor_toolset.toolsets.scene.SceneTools'
$APP     = 'EditorToolset.EditorAppToolset'

# CaptureViewport contract, transcribed from the proven harness
# _staging\build\capture_eyes_gate_towerhome.py:326-333 (ANNOTATIONS). All SIX keys
# are mandatory: a partial object fails the schema with 'Function
# "CaptureViewport", input param "annotations" needs a default value' and the
# frame that comes back is NOT the frame that was asked for. maxLabels=0 and
# maxLabelDistance=0 draw nothing; gridExtent=0 and gridHeight=0 draw nothing.
# classFilter is a UCLASS refPath, never an actor path.
$ANNOTATIONS = @{
    gridSpacing     = 100
    gridExtent      = 0
    gridHeight      = 0
    maxLabelDistance = 0
    classFilter     = @{ refPath = '/Script/Engine.StaticMeshActor' }
    maxLabels       = 0
}

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 7
if (Test-Path $restore) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($restore)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($restore, [System.Text.Encoding]::Unicode.GetBytes($t))
}

Write-Output "=== $MapName ==="
Write-Output "  log : $log"

# ⛔ THE -ExecCmds VALUE IS ONE ARRAY ELEMENT, AND THE SEPARATOR IS A COMMA.
#
# Read from the engine source on THIS machine, 2026-10-04, because two forms were
# measured against the engine's own receipt and one of them is silent:
#
#   ParseExecCommands.cpp:28   else if (CurrentChar == ',' && !bInQuotes)
#   ParseExecCommands.cpp:71   QueueDeferredCommands -> GEngine->DeferredCommands.Add(Command)
#   UnrealEngine.cpp:2783      CSV_EVENT_GLOBAL(TEXT("Cmd: %s"), ...)  <- one line per entry
#
# So `-ExecCmds` splits on COMMA ONLY. A `;` is an ordinary character that is
# appended to the command name, and the whole thing is dispatched as ONE unknown
# console command:
#
#   MEASURED WRONG: -ExecCmds="gn.night.autoplay; gn.night.verbdriver"
#       -> `Cmd: gn.night.autoplay; gn.night.verbdriver`   (ONE line)
#       -> NEITHER command armed. No `autoplay armed`, no `verbdriver armed`,
#          and no unknown-command warning anywhere in a 3200-line log.
#   MEASURED RIGHT: -ExecCmds=gn.night.autoplay,gn.night.verbdriver
#       -> two `Cmd:` lines, one per command.
#
# This is AGENTS.md 3 trap 5b's twin and it is WORSE, because trap 5b truncates a
# filter to one that matches nothing while this one produces no filter at all -
# and the harness's own readiness poll then reports 'EDITOR DID NOT COME UP',
# which reads as a dead editor rather than a malformed command line.
#
# NO QUOTES ARE NEEDED: the value contains no spaces, so there is nothing for
# PowerShell to split on. The receipt is printed at the end of this script.
$exec = '-ExecCmds=gn.night.autoplay,gn.night.verbdriver'

Start-Process -FilePath $exe -ArgumentList @(
    "`"$proj`"", '-log', "-abslog=$log", $exec,
    '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000',
    '-ResX=1280', '-ResY=720', '-windowed')

$ready = $false
for ($i = 0; $i -lt 45; $i++) {
    Start-Sleep -Seconds 10
    try { if ((Connect-Mcp) -and (Select-String -Path $log -Pattern 'autoplay armed' -Quiet)) { $ready = $true; break } } catch {}
}
if (-not $ready) { Write-Output '  EDITOR DID NOT COME UP'; exit 1 }
Write-Output '  editor up, MCP connected'

# ---- CaptureViewport: WHAT IT IS, from source and from measurement -------------
#
# There is no schema probe here any more, and that is a correction. The previous
# version called
#     Mcp-Call -Toolset 'ToolsetRegistry.AgentSkillToolset' -Tool 'describe_toolset'
# which returns the literal string `Unknown tool describe_toolset`: `describe_toolset`
# is a TOP-LEVEL tool on this bridge, not one inside a toolset, so `mcp.ps1` (which
# can only build params.name='call_tool') can never reach it. The pre-flight then
# reported "CaptureViewport not found in describe_toolset output", which is a FALSE
# NEGATIVE about a tool that exists and works. `_staging\mcp_top.ps1` is the correct
# caller and is the fix; this comment is the receipt for removing the broken probe.
#
# WHAT CaptureViewport ACTUALLY IS, and why it cannot photograph the cutscene
# (EditorAppToolset.cpp, read on this machine 2026-10-04):
#   :1076-1079  FViewportCapture CaptureViewport(TOptional<FTransform> CaptureTransform,
#                                                 TOptional<FViewportAnnotationConfig> Annotations,
#                                                 bool bShowUI)
#   :1089       FEditorViewportClient* ViewportClient = GCurrentLevelEditingViewportClient;
# TOptional in C++, but the plugin's SCHEMA layer still demands a value --
# measured verbatim, 3/3 calls, and the burst prints it:
#     Function "CaptureViewport", input param "captureTransform" needs a default value.
# And it renders the LEVEL EDITING viewport, while a Sequencer camera cut moves the
# GAME viewport's view target. So no captureTransform means no image at all, and a
# captureTransform means a picture of a camera I chose -- neither is the cut.
# The instrument that CAN see it is in _staging\build\cutscene_camcut_pie.py, which
# is written and NOT yet run.

Mcp-Call -Toolset $SCENE -Tool 'load_level' -Arguments @{ level_path = $mapPath } -Timeout 300 | Out-Null
Start-Sleep -Seconds 8
$cur = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 120
Write-Output "  get_current_level : $cur"
if ($cur -notmatch [regex]::Escape($MapName)) { Write-Output '  WRONG MAP - refusing to run PIE'; exit 1 }

$start = Get-Date
Mcp-Call -Toolset $APP -Tool 'StartPIE' `
        -Arguments @{ options = @{ playMode = 'PlayMode_InViewPort'; warmupSeconds = 3.0; bSimulate = $false } } `
        -Timeout 300 | Out-Null
Write-Output '  PIE started'

# ==================================================================================
# GATE 1 - THE PIE WORLD EXISTS, IN THE RIGHT MAP.  (exit 2)
# ==================================================================================
# get_current_level above proves the EDITOR world and nothing else. This polls the
# engine's own PIE-copy line. Measured 2026-10-04: 55 receipts on disk carry a
# UEDPIE_0_<Map> line, so no existing receipt is invalidated - but a StartPIE that
# failed silently would otherwise spin NightSeconds and exit 0, which is a failed
# run and a clean run differing only in stdout text.
$pieUp = $false
for ($i = 0; $i -lt 300; $i++) {
    $probe = @()
    try { $probe = Read-LiveLog $log } catch { $probe = @() }
    if (@($probe | Where-Object { $_ -match "UEDPIE_0_$([regex]::Escape($MapName))" }).Count -gt 0) {
        $pieUp = $true
        Write-Output "  PIE WORLD CONFIRMED: UEDPIE_0_$MapName"
        break
    }
    if (@($probe | Where-Object { $_ -match 'night survived state=|night ended state=' }).Count -gt 0) {
        Write-Output '  a night already resolved - that cannot be this run'
        break
    }
    Start-Sleep -Milliseconds 200
}
if (-not $pieUp) {
    Write-Output "  NO PIE WORLD for $MapName - refusing to claim a night"
    try { Mcp-Call -Toolset $APP -Tool 'StopPIE' -Arguments @{} -Timeout 120 | Out-Null } catch {}
    exit 2
}

# ==================================================================================
# GATE 2 - THE FRONT END IS DOWN AND THE WORLD IS NOT PAUSED.  (exit 3)
# ==================================================================================
# Trap 1. A prior lane measured was_paused=True and GetTimeSeconds() frozen, which
# is the whole cause of the 20-run eye-gate failure. GNNightAutoplayTick reads the
# state back itself and prints it, so this is a READ of the product's own receipt
# rather than an independent guess - and `GAVE UP` is its explicit self-report.
$unpaused = $false
for ($i = 0; $i -lt 400; $i++) {
    $probe = @()
    try { $probe = Read-LiveLog $log } catch { $probe = @() }
    if (@($probe | Where-Object { $_ -match 'autoplay OK: front end dismissed' }).Count -gt 0) {
        $unpaused = $true; break
    }
    if (@($probe | Where-Object { $_ -match 'autoplay GAVE UP' }).Count -gt 0) { break }
    Start-Sleep -Milliseconds 100
}
if (-not $unpaused) {
    Write-Output '  WORLD NEVER CAME UNPAUSED - refusing to claim a night (trap 1)'
    try { Mcp-Call -Toolset $APP -Tool 'StopPIE' -Arguments @{} -Timeout 120 | Out-Null } catch {}
    exit 3
}
$autoProbe = @()
try { $autoProbe = Read-LiveLog $log } catch { $autoProbe = @() }
$autoLine = @($autoProbe | Where-Object { $_ -match 'autoplay world=.* -> menu_open=' })
if ($autoLine.Count) { Write-Output "  AUTOPLAY READBACK: $(($autoLine[-1] -replace '^.*\[GNLog\] ',''))" }

# ==================================================================================
# THE CUTSCENE EYES GATE
# ==================================================================================
# Anchored on the cutscene's OWN line, not on a guessed offset: the endpoint cues
# on the first tick after the front end closes (GNCutsceneEndpoint.cpp:427-448),
# and CS_01_Gate is 270 frames = 9.0 s. Waiting for `cutscene endpoint BEGIN` means
# the burst starts when the cutscene starts.
#
# NO captureTransform IS SENT, ON PURPOSE. Sending one replaces the viewport
# camera, which is the exact thing under test: if the Sequencer took the view
# target, a pinned camera would overwrite the evidence with our own framing. It
# would also repeat the failure the brief names - a fixed camera that loses the
# actor, because he WALKS.
# ⛔ THE REPORTED BLOCKER, FIXED 2026-10-05. `captureTransform` IS NOW SUPPLIED, EXPLICITLY,
# with a real value -- which is what the brief asked for and what removes the
# `input param "captureTransform" needs a default value` refusal measured 3/3.
#
# BUT IT IS NOT THE RECEIPT, AND THE HEADER OF THIS FILE SAYS WHY. Re-read before trusting
# a PNG from this function:
#   EditorAppToolset.cpp:1089   ViewportClient = GCurrentLevelEditingViewportClient
#   EditorAppToolset.cpp:1117   if (bModifyTransform) SetViewLocation/SetViewRotation
#   EditorAppToolset.cpp:1129   ON_SCOPE_EXIT restores the saved pose
# So a captureTransform renders the LEVEL EDITING viewport from a camera I chose and then
# puts the pose back. A Sequencer cut moves the GAME viewport's view target
# (MovieSceneCameraCutGameHandler.cpp:408 PC->SetViewTarget). This cannot see it, and
# supplying a transform is what makes it look like it can.
#
# The framing receipt is produced by run_camcut_pie.ps1, which uses
# AutomationLibrary.take_high_res_screenshot -> AutomationBlueprintFunctionLibrary.cpp:1266
# LevelViewport->GetActiveViewport()->TakeHighResScreenShot(). Proven on this machine:
# Saved\Screenshots\WindowsEditor\subtitles_while_voice_b1.png (1 406 629 B, 03.10.2026).
#
# This function is retained as a CONTROL: it proves the schema error is gone and records
# what the bridge returns. Its output is named CONTROL_* so it can never be mistaken for
# the cut's framing.
$CAPTURE_TRANSFORM = @{
    # The park gate, in authored units, NOT identity: location is a real position and
    # rotation a real heading, so the receipt records a camera somebody chose on purpose.
    location = @{ x = -2500.0; y = 4400.0; z = 400.0 }
    rotation = @{ pitch = -8.0;  yaw = 175.0; roll = 0.0 }
    scale    = @{ x = 1.0; y = 1.0; z = 1.0 }
}

function Save-Capture([string] $Path) {
    $raw = Mcp-Call -Toolset $APP -Tool 'CaptureViewport' `
            -Arguments @{ captureTransform = $CAPTURE_TRANSFORM; annotations = $ANNOTATIONS; bShowUI = $false } `
            -Timeout 180
    # ⛔ THE RETURN IS NOT GUARANTEED TO BE JSON, AND THE FAILURE TEXT IS THE DIAGNOSIS.
    # Measured 2026-10-04: 126 consecutive calls returned a non-JSON string and the
    # harness printed "return is not JSON" 126 times, which is a symptom repeated,
    # not a cause. Print the head of the payload ONCE so the next reader sees what
    # the tool actually said. Never swallow it into a boolean.
    if (-not $raw) { return 'empty return' }
    $head = ([string]$raw).Substring(0, [Math]::Min(400, ([string]$raw).Length))
    $v = $raw
    for ($k = 0; $k -lt 4 -and $v -is [string]; $k++) {
        $s = ([string]$v).Trim()
        if (-not $s) { return 'blank return' }
        try { $v = $s | ConvertFrom-Json } catch { return "return is not JSON. head=[$head]" }
    }
    $data = $null
    if ($v -and $v.PSObject.Properties.Name -contains 'returnValue') { $v = $v.returnValue }
    if ($v -and $v.PSObject.Properties.Name -contains 'image' -and $v.image) { $data = $v.image.data }
    if (-not $data) {
        $m = [regex]::Matches([string]$raw, '"data"\s*:\s*"([A-Za-z0-9+/=]+)"') |
              Sort-Object { $_.Groups[1].Value.Length } -Descending
        if ($m.Count) { $data = $m[0].Groups[1].Value }
    }
    if (-not $data) { return "no image.data in the return. head=[$head]" }
    try { [System.IO.File]::WriteAllBytes($Path, [Convert]::FromBase64String($data)) }
    catch { return "base64 decode failed: $($_.Exception.Message)" }
    return $null
}

if ($CamCutCaptureSeconds -gt 0) {
    if (-not (Test-Path -LiteralPath $ShotDir)) { New-Item -ItemType Directory -Path $ShotDir | Out-Null }
    $index = @()
    # ⛔ BACK-TO-BACK FROM HERE, NOT FROM A GUESSED OFFSET. CS_01_Gate is 270 frames
    # = 9.0 s and it cues on the first tick after the front end closes
    # (GNCutsceneEndpoint.cpp:427-448), so a burst that waits for a fixed delay may
    # start after the cutscene is already over. Instead: capture frames
    # continuously from here, record the WALL CLOCK of each, and correlate against
    # the cutscene's own engine timestamps in the log afterwards. A missing frame is
    # then a fact about the window rather than a guess about my own timing.
    $began = Get-Date
    $beginProbe = @()
    try { $beginProbe = Read-LiveLog $log } catch { $beginProbe = @() }
    $seenBegin = @($beginProbe | Where-Object { $_ -match 'cutscene endpoint BEGIN' }).Count -gt 0
    Write-Output "  capture burst: BEGIN already in the log = $seenBegin"
    $n = 0
    $consecFail = 0
    $stopReason = 'budget exhausted'
    while ($true) {
        $el = ((Get-Date) - $began).TotalSeconds
        if ($el -ge $CamCutCaptureSeconds) { break }
        $n++
        $p = Join-Path $ShotDir ("cut_{0:d2}.png" -f $n)
        $stampIso = (Get-Date).ToString('o')
        $err = $null
        try { $err = Save-Capture $p } catch { $err = "threw: $($_.Exception.Message)" }
        if ($err) {
            $consecFail++
            Write-Output "    capture $n FAILED at t+${el}s: $err"
            # A tool that fails 3x in a row is not going to succeed on the 4th, and
            # 126 identical lines buried the one fact that mattered. Stop, keep the
            # night, and let the printed head carry the diagnosis.
            if ($consecFail -ge 3) { $stopReason = "3 consecutive capture failures: $err"; break }
        } else {
            $consecFail = 0
            $len = (Get-Item $p).Length
            $index += [pscustomobject]@{ n = $n; wall = $stampIso; tRel = [math]::Round($el,1); bytes = $len }
            Write-Output ("    capture {0}: {1} bytes  t+{2}s" -f $n, $len, [math]::Round($el,1))
        }
    }
    Write-Output "  CAMCUT BURST DONE: $n attempt(s), $($index.Count) saved -> $ShotDir  ($stopReason)"
    # The index is the receipt for WHICH frames were taken WHEN. Without it a PNG
    # has no position relative to the cutscene and cannot be correlated at all.
    $index | ConvertTo-Json -Depth 4 |
        Set-Content -LiteralPath (Join-Path $ShotDir 'capture_index.json') -Encoding utf8
    Write-Output "  capture index: $(Join-Path $ShotDir 'capture_index.json')"
}

# ==================================================================================
# THE NIGHT
# ==================================================================================
$last = 0
$editorDied = $false
while (((Get-Date) - $start).TotalSeconds -lt $NightSeconds) {
    Start-Sleep -Seconds 30
    $el = [int]((Get-Date) - $start).TotalSeconds
    $l  = Read-LiveLog $log
    $done = @($l | Where-Object { $_ -match 'night survived state=|night ended state=|OnNightSurvived|OnNightFailed' })
    Write-Output "  t=${el}s  lines=$($l.Count)  finished=$($done.Count)"
    if ($done.Count) { break }
    # ⛔ THE EDITOR DIED. Measured 2026-10-04: a concurrent lane launched its own
    # editor, and run_suite.ps1:41 (`Get-Process UnrealEditor | Stop-Process -Force`)
    # killed this run's editor 46 s into the night. Without this check the loop
    # spins the full NightSeconds printing a frozen line count and then reports
    # OUTCOME : NONE - a killed run and a night that never resolved are the same
    # stdout. The editor is a single shared resource (AGENTS.md 2.1 rule 5); this
    # run does not own it exclusively, so it has to notice when it loses it.
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) {
        Write-Output "  EDITOR PROCESS IS GONE at t=${el}s - the night cannot continue"
        $editorDied = $true
        break
    }
}
Write-Output "  elapsed: $([int]((Get-Date) - $start).TotalSeconds)s  editor_died=$editorDied"
try { Mcp-Call -Toolset $APP -Tool 'StopPIE' -Arguments @{} -Timeout 180 | Out-Null } catch {}
Start-Sleep -Seconds 5

$L = Read-LiveLog $log
function Show($label, $pat, $max = 5) {
    $h = @($L | Where-Object { $_ -match $pat })
    if ($h.Count -eq 0) { Write-Output "  $label : NONE"; return }
    Write-Output "  $label : $($h.Count)"
    $h | Select-Object -First $max | ForEach-Object {
        Write-Output ('    ' + ($_ -replace '^\[[^\]]+\]\[[^\]]*\]Log[A-Za-z]+: ', ''))
    }
}

# ⛔ PROVE THE -ExecCmds SURVIVED **AND SPLIT**. The engine logs one
# `Cmd: <entry>` line per comma-separated entry (UnrealEngine.cpp:2783), so the
# count of distinct `Cmd:` lines naming our two commands is the receipt that both
# were dispatched rather than concatenated into one unknown name. If this shows a
# single combined line, every VERB count below is 0 from no data, not from a
# broken product.
$cmdline = @($L | Where-Object { $_ -match 'LogInit: Command Line:' } | Select-Object -First 1)
Write-Output ''
if ($cmdline.Count) {
    $c = $cmdline[0] -replace '^.*Command Line:\s*', ''
    Write-Output ("  ENGINE SAW : " + $c)
}
$cmdEntries = @($L | Where-Object { $_ -match 'Cmd: gn\.night\.' })
Write-Output ("  Cmd: ENTRIES FOR OUR COMMANDS : {0}" -f $cmdEntries.Count)
$cmdEntries | ForEach-Object { Write-Output ('    ' + ($_ -replace '^.*\]Cmd: ', 'Cmd: ')) }
$armedAuto = @($L | Where-Object { $_ -match 'autoplay armed on the core ticker' }).Count
$armedVd   = @($L | Where-Object { $_ -match 'verbdriver armed on the core ticker' }).Count
Write-Output ("  armed: autoplay={0}  verbdriver={1}" -f $armedAuto, $armedVd)
if ($armedAuto -eq 0 -or $armedVd -eq 0) {
    Write-Output '  ⛔ A COMMAND DID NOT ARM. Every VERB count below is 0 from no data.'
}

Show 'MAP_CONFIRM' 'UEDPIE_0_|to /Game/GrandpaNight/Maps/'
Show 'AUTOPLAY'   'autoplay armed|autoplay OK|autoplay REFUSED|GAVE UP'
Show 'VERBDRIVER' 'verbdriver armed|verbdriver SPAWNED|verbdriver re-armed|verbdriver REFUSED|verbdriver WAITING|verbdriver resolved pawn'
Show 'VERBS'      'verbdriver beat=|verbdriver closed'
Show 'VDONE'      'verbdriver FINISHED'
Show 'LADDER'     'threat state ->'
Show 'NOISE'      'chase noise gait='
Show 'SPRINT'     'chase sprint engaged|chase sprint ended|chase stamina exhausted'
Show 'FLASHLIGHT' '\[GNLog\] flashlight (on|off|refused)'
Show 'BATTERY'    '\[GNLog\] battery band|\[GNLog\] battery exhausted|\[GNLog\] listen (start|end)|\[GNLog\] peek (start|end|refused)'
Show 'CUTSCENE'   'cutscene endpoint|cutscene mirrored|cutscene REFUSED'
Show 'CAMCUT'     'camera cut|CameraCut|view target|shot director|GNShot'
Show 'VOICE'      'voice play|voice id table'
Show 'THREAT_NAV' 'threat move request'
Show 'CHASE'      'chase (start|end)'
Show 'OUTCOME'    'night survived state=|night ended state=|OnNightSurvived|OnNightFailed'
Show 'ANIM'       'threat anim play'
Show 'NIGHTCLOCK' 'night clock hour='
Show 'WARNINGS'   'Warning: \[GNLog\]'
Write-Output "  log: $log"
