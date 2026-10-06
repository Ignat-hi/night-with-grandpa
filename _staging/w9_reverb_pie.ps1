<#
  W9 JOB 2 (render gate) + JOB 3 (reverb proof) in ONE PIE night.

  Modelled on _staging\run_level_pie.ps1 (the proven harness) but NOT a copy of it, for two
  reasons that make a separate file the honest choice:
    * that file hardcodes $CAPTURE_TRANSFORM to the park GATE (-2500,4400,400) and it is
      shared with other lanes; this run must frame the ANTAGONIST.
    * it does not enable LogAudio, and JOB 3 needs `Log LogAudio Verbose` at boot.

  WHY -LogCmds AND NOT A Config EDIT:
  JOB 3 offered "set it in DefaultEngine.ini temporarily and revert it". -LogCmds does the
  same job with ZERO risk of leaving a permanent Config change, and it is the engine's own
  documented switch (LogSuppressionInterface.cpp:665-666:
    -LogCmds="foo verbose, bar off"  - turns on the foo category and turns off the bar category).
  So Config/DefaultEngine.ini is NOT touched at all this wave. The verbosity receipt is
  printed from the engine's own echo so a silent no-op cannot be reported as a proof.

  WHY THE CAMERA IS PINNED TO A TRANSFORM:
  EditorAppToolset.cpp:1089 renders GCurrentLevelEditingViewportClient with the supplied
  transform, so this is a picture of a camera I chose -- NOT a picture of the game view.
  It answers exactly one question: is the cloak geometry on the mesh. It cannot answer any
  question about the cutscene's camera, and is not used for that.

  WHY THE BURST IS EARLY:
  the antagonist WALKS (threat state -> Wander/Stalk/Charge), so a fixed camera loses him.
  The burst therefore starts as soon as the PIE world exists, when he is still near his
  authored spawn at (-2500,1500,116).
#>
param(
  [int]   $NightSeconds      = 300,
  [int]   $CaptureSeconds    = 70,
  [string]$ShotDir           = 'E:\GNight\Research\evidence\cloth_w9',
  [string]$Tag               = 'w9reverb'
)
$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'

$proj    = 'E:\GNight\NightWithGrandpa.uproject'
$exe     = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$log     = "E:\GNight\_staging\pie_${Tag}_$(Get-Date -Format 'HHmmss').log"
$restore = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
$SCENE   = 'editor_toolset.toolsets.scene.SceneTools'
$APP     = 'EditorToolset.EditorAppToolset'

# The antagonist's authored spawn, from the measured log line
#   threat nav projection threat='BP_Threat_C_0' requested=(-2500,1500,116)
$TX = -2500.0; $TY = 1500.0; $TZ = 116.0
$HEAD = $TZ + 150.0

# All SIX annotation keys are mandatory (capture_eyes_gate_towerhome.py:326-333);
# maxLabels=0 / maxLabelDistance=0 / gridExtent=0 / gridHeight=0 draw nothing.
$ANNOTATIONS = @{
  gridSpacing = 100; gridExtent = 0; gridHeight = 0; maxLabelDistance = 0
  classFilter = @{ refPath = '/Script/Engine.StaticMeshActor' }
  maxLabels   = 0
}

# Camera poses computed from the spawn, so no yaw/pitch is hand-typed.
$POSES = @(
  @{ n = '01_front_3q'; e = @(400, -400, 40)    },
  @{ n = '02_side';     e = @(0, -560, 0)      },
  @{ n = '03_back';     e = @(-400, 0, 0)      },
  @{ n = '04_low_rear'; e = @(-250, 300, 60)   },
  @{ n = '05_above';    e = @(300, -300, 300)  }
)
function Get-Pose($dx, $dy, $dz) {
  $yaw   = [Math]::Atan2($dy, $dx) * 180.0 / [Math]::Pi
  $pitch = -[Math]::Atan2($dz, [Math]::Sqrt($dx*$dx + $dy*$dy)) * 180.0 / [Math]::Pi
  $dist  = [Math]::Sqrt($dx*$dx + $dy*$dy + $dz*$dz)
  return @{
    location = @{ x = ($TX + $dx); y = ($TY + $dy); z = ($TZ + $dz + 60) }
    rotation = @{ pitch = $pitch; yaw = $yaw; roll = 0.0 }
    scale    = @{ x = 1.0; y = 1.0; z = 1.0 }
    _dist    = [Math]::Round($dist,1)
  }
}

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 7
if (Test-Path $restore) {
  $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($restore)).TrimStart([char]0xFEFF)
  $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
  [System.IO.File]::WriteAllBytes($restore, [System.Text.Encoding]::Unicode.GetBytes($t))
}

Write-Output "=== W9 reverb + cloth capture ==="
Write-Output "  log : $log"

# -ExecCmds splits on COMMA ONLY (ParseExecCommands.cpp:28), so no spaces are needed here.
$exec    = '-ExecCmds=gn.night.autoplay,gn.night.verbdriver'
# One argv element WITH its own quotes: it contains spaces, and an unquoted value would be
# split by PowerShell (AGENTS.md 3 trap 5b).
$logcmds = '"-LogCmds=Log LogAudio Verbose"'

Start-Process -FilePath $exe -ArgumentList @(
  "`"$proj`"", '-log', "-abslog=$log", $exec, $logcmds,
  '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000',
  '-ResX=1280', '-ResY=720', '-windowed')

$ready = $false
for ($i = 0; $i -lt 45; $i++) {
  Start-Sleep -Seconds 10
  try { if ((Connect-Mcp) -and (Select-String -Path $log -Pattern 'autoplay armed' -Quiet)) { $ready = $true; break } } catch {}
}
if (-not $ready) { Write-Output '  EDITOR DID NOT COME UP'; exit 1 }
Write-Output '  editor up, MCP connected'

Mcp-Call -Toolset $SCENE -Tool 'load_level' -Arguments @{ level_path = '/Game/GrandpaNight/Maps/L_ParkNight' } -Timeout 300 | Out-Null
Start-Sleep -Seconds 8
$cur = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 120
Write-Output "  get_current_level : $cur"
if ($cur -notmatch 'L_ParkNight') { Write-Output '  WRONG MAP - refusing'; exit 1 }

$start = Get-Date
Mcp-Call -Toolset $APP -Tool 'StartPIE' `
  -Arguments @{ options = @{ playMode = 'PlayMode_InViewPort'; warmupSeconds = 3.0; bSimulate = $false } } `
  -Timeout 300 | Out-Null
Write-Output '  PIE requested'

$pieUp = $false
for ($i = 0; $i -lt 300; $i++) {
  $probe = @(); try { $probe = Read-LiveLog $log } catch { $probe = @() }
  if (@($probe | Where-Object { $_ -match 'UEDPIE_0_L_ParkNight' }).Count -gt 0) { $pieUp = $true; break }
  Start-Sleep -Milliseconds 200
}
if (-not $pieUp) { Write-Output '  NO PIE WORLD - refusing to claim anything'; exit 2 }
Write-Output '  PIE WORLD CONFIRMED: UEDPIE_0_L_ParkNight'

# ---- the capture burst, EARLY, at the antagonist's spawn --------------------------
if (-not (Test-Path -LiteralPath $ShotDir)) { New-Item -ItemType Directory -Path $ShotDir | Out-Null }
$began = Get-Date
$idx = @(); $k = 0; $fail = 0
Write-Output "  --- capture burst (antagonist spawn $TX,$TY,$TZ) ---"
while ($true) {
  $el = ((Get-Date) - $began).TotalSeconds
  if ($el -ge $CaptureSeconds) { break }
  $pose = $POSES[$k % $POSES.Count]
  $xf = Get-Pose @($pose.e)
  $xf.Remove('_dist')
  $k++
  $path = Join-Path $ShotDir ("cloth_{0:d2}_{1}.png" -f $k, $pose.n)
  $raw = $null
  try { $raw = Mcp-Call -Toolset $APP -Tool 'CaptureViewport' `
          -Arguments @{ captureTransform = $xf; annotations = $ANNOTATIONS; bShowUI = $false } -Timeout 180 } catch {}
  $data = $null
  if ($raw) {
    for ($j = 0; $j -lt 4; $j++) {
      try { $v = ([string]$raw).Trim() | ConvertFrom-Json } catch { break }
      if ($v -and $v.PSObject.Properties.Name -contains 'returnValue') { $v = $v.returnValue }
      if ($v -and $v.PSObject.Properties.Name -contains 'image') { $data = $v.image.data; break }
      break
    }
    if (-not $data) {
      $m = [regex]::Matches([string]$raw, '"data"\s*:\s*"([A-Za-z0-9+/=]+)"') | Sort-Object { $_.Groups[1].Value.Length } -Descending
      if ($m.Count) { $data = $m[0].Groups[1].Value }
    }
  }
  if ($data) {
    try { [System.IO.File]::WriteAllBytes($path, [Convert]::FromBase64String($data)) } catch { $data = $null }
  }
  if ($data) {
    $len = (Get-Item $path).Length
    $idx += [pscustomobject]@{ n = $k; pose = $pose.n; wall = (Get-Date).ToString('o'); tRel = [math]::Round($el,1); bytes = $len; file = $path }
    Write-Output ("    capture {0} [{1}] {2} bytes t+{3}s" -f $k, $pose.n, $len, [math]::Round($el,1))
  } else {
    $fail++
    Write-Output "    capture $k FAILED t+${el}s"
    if ($fail -ge 3) { Write-Output '    3 consecutive failures - ending burst, keeping the night'; break }
  }
  Start-Sleep -Milliseconds 400
}
$idx | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $ShotDir 'w9_capture_index.json') -Encoding utf8
Write-Output "  burst done: $($idx.Count) saved, $fail failed -> $ShotDir"

# ---- the night -------------------------------------------------------------------
$last = 0
while (((Get-Date) - $start).TotalSeconds -lt $NightSeconds) {
  Start-Sleep -Seconds 30
  $el = [int]((Get-Date) - $start).TotalSeconds
  $l = Read-LiveLog $log
  $done = @($l | Where-Object { $_ -match 'night survived state=|night ended state=|OnNightSurvived|OnNightFailed' })
  Write-Output "  t=${el}s lines=$($l.Count) finished=$($done.Count)"
  if ($done.Count) { break }
  if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) {
    Write-Output "  EDITOR PROCESS GONE at t=${el}s"; break
  }
}
try { Mcp-Call -Toolset $APP -Tool 'StopPIE' -Arguments @{} -Timeout 180 | Out-Null } catch {}
Start-Sleep -Seconds 5

$L = Read-LiveLog $log
Write-Output ''
Write-Output '=== RECEIPTS ==='
$cl = @($L | Where-Object { $_ -match 'LogInit: Command Line:' } | Select-Object -First 1)
if ($cl.Count) { Write-Output ('  ENGINE SAW : ' + ($cl[0] -replace '^.*Command Line:\s*', '')) }
function Show($label, $pat, $max = 6) {
  $h = @($L | Where-Object { $_ -match $pat })
  Write-Output ("  {0,-14} : {1}" -f $label, $h.Count)
  $h | Select-Object -First $max | ForEach-Object { Write-Output ('      ' + ($_ -replace '^\[[^\]]+\]\[[^\]]*\]Log[A-Za-z]+: ', '')) }
}
Show 'CmdEntries'  'Cmd: gn\.night\.|Cmd: Log '
Show 'SETREVERB'   'SetReverbSettings'
Show 'ReverbAny'   '[Rr]everb'
Show 'AudioVolume' 'AudioVolume|UAudioComponent.*[Rr]everb'
Show 'MAP'         'UEDPIE_0_L_ParkNight'
Show 'AUTOPLAY'    'autoplay armed|autoplay OK|GAVE UP'
Show 'MESH'        'threat mesh swapped'
Show 'THREATNAV'   'threat nav projection'
Show 'OUTCOME'     'night survived state=|night ended state=|OnNightSurvived|OnNightFailed'
Show 'AUDIOMIX'    '\[GNLog\] MIXER'
Show 'GNWARN'      'Warning: \[GNLog\]'
Write-Output "  log: $log"