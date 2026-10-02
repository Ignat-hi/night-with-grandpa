# SUSTAINED-RT soak: repeated real PIE nights with the GPU actually loaded.
#
# WHY THIS FILE IS SEPARATE FROM soak_bindless_rt.ps1
# ---------------------------------------------------
# The first version of that instrument booted the editor and waited. It booted clean
# (SM6, Agility SDK, "Bindless is enabled (Configuration=RayTracing)", zero
# RHIInterruptThread, zero crash markers) and its verdict was IDLE - proves nothing.
# Line growth was 3203 lines at boot then ~3/min for eleven minutes.
#
# An idle editor does not exercise the GPU. So a soak has to RENDER A NIGHT. This file
# does that, and it reuses the machinery in run_level_pie.ps1 that already works:
# load_level over MCP (EditorStartupMap is the park and silently ignores a command-line
# map), get_current_level to confirm, StartPIE / StopPIE, and -ExecCmds=gn.night.autoplay.
#
# THE IDLE GUARD IS THE POINT
# ---------------------------
# The project's "17-hour RT soak" claim has no log on disk, and the 2h15m figure in
# ground_swap.log is an idle editor: 2566 lines in minute 13, then 28 across all of hour
# 14. A LONG-RUNNING EDITOR IS NOT A SOAK. So every 30 s interval here records line growth
# AND whether a night actually resolved, and the final verdict distinguishes:
#
#   RAN CLEAN  - nights resolved, log kept growing, no interrupt, no crash markers
#   IDLE       - the editor was up but the log stopped growing. Proves nothing.
#   CRASHED    - an RHIInterruptThread or a real GPU-crash marker appeared
#
# And a night that never starts PIE is reported as such rather than counted.
#
# ARMS (the confound the crash decode exposes)
# -------------------------------------------
# Both retained crashes are a null bindless WRITE under Configuration=RayTracing, on
# driver 616.92; the current driver is 617.14. Every artefact on record has bindless
# enabled only in that RT configuration, so "bindless" and "RT" have never been
# separated. Arm 2 and 3 exist to separate them. Arm 1 is the shipped baseline.
#
#   arm 1  RT on,  bindless on   (shipped)     -> does 617.14 still do it?
#   arm 2  RT on,  bindless OFF  -d3d12.Bindless=0
#   arm 3  RT OFF, bindless on   r.RayTracing=0
#
# If arm 1 crashes and arm 2 does not, the null bindless write is the mechanism and the
# fix is a config decision rather than a code hunt. If arm 3 also crashes, bindless alone
# is at fault. If all three run clean, the 616.92 fault is gone on 617.14 and the honest
# statement is that the retained dumps describe a fault the current driver no longer
# exhibits.
#
# USAGE
#   pwsh -File E:\GNight\_staging\soak_pie.ps1 -Arm 1 -Nights 3
#   pwsh -File E:\GNight\_staging\soak_pie.ps1 -Arm all -Nights 2
param(
  [ValidateSet('1','2','3','all')][string] $Arm = '1',
  [int]    $Nights = 3,
  [int]    $NightSeconds = 380,
  [string] $MapName = 'L_ParkNight'
)

$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'

$proj    = 'E:\GNight\NightWithGrandpa.uproject'
$exe     = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$restore = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
$SCENE   = 'editor_toolset.toolsets.scene.SceneTools'
$APP     = 'EditorToolset.EditorAppToolset'

# ⛔ $ArmConfig and $ArmList, never $Arms and $arms. PowerShell variable names are
# case-insensitive, so a `$arms` list silently overwrites a `$Arms` hashtable and the
# config lookup then returns null. That bug cost a whole wasted arm once.
$ArmConfig = @{
  '1' = @{ Name='RT on,  bindless ON  (shipped baseline)';                Cvars=@('r.RayTracing=1') }
  '2' = @{ Name='RT on,  bindless OFF (isolates bindless)';                Cvars=@('r.RayTracing=1','-d3d12.Bindless=0') }
  '3' = @{ Name='RT OFF, bindless ON  (isolates the RT configuration)';    Cvars=@('r.RayTracing=0') }
}
$ArmList = if ($Arm -eq 'all') { @('1','2','3') } else { @($Arm) }

# ⛔ The crash pattern must not match Aftermath COMING UP. A bare `Aftermath` counted
# "Aftermath initialized" and "Aftermath enabled" as crash markers on a healthy boot -
# a clean run read as a crash. This is the project's recurring disease in miniature: a
# substring match that means the opposite of the finding.
$CRASH = 'GPU crash|DXGI_ERROR_DEVICE_HUNG|DMA_PageFault|DEVICE_HUNG|Error_DMA_PageFault|nv-gpudmp|\.dmp\b'

function Sample([string]$Path) {
  # Copy first: the editor holds -abslog open and ReadAllLines throws "being used by
  # another process". A bare catch would return 0 lines and a zero from an exception is
  # not a measurement. Bounded retry, read the copy.
  if (-not (Test-Path $Path)) { return @() }
  $copy = "$Path.sample"
  for ($i = 0; $i -lt 6; $i++) {
    try { Copy-Item -LiteralPath $Path -Destination $copy -Force -ErrorAction Stop
          return [System.IO.File]::ReadAllLines($copy) } catch { Start-Sleep -Milliseconds 700 }
  }
  return @()
}

$summary = @()

foreach ($a in $ArmList) {
  $cfg = $ArmConfig[$a]
  if ($null -eq $cfg) { Write-Output "FATAL: no config for arm '$a'"; exit 2 }
  $stamp = (Get-Date -Format 'HHmmss')
  $log   = "E:\GNight\_staging\soakpie_arm${a}_$stamp.log"

  Write-Output ""
  Write-Output ("############ ARM {0} : {1} ############" -f $a, $cfg.Name)
  Write-Output ("  cvars: {0}" -f ($cfg.Cvars -join ' '))

  Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 7
  if (Test-Path $restore) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($restore)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($restore, [System.Text.Encoding]::Unicode.GetBytes($t))
  }

  # RHI UP. Never -nullrhi here; that would void the entire experiment.
  # Composite arguments by interpolation: ',' binds looser than '+' in PowerShell, so
  # inline `'-abslog="' + $log + '"'` becomes three elements and mangles the command line.
  $argList = @( ('"{0}"' -f $proj), '-log' )
  foreach ($c in $cfg.Cvars) { $argList += $c }
  $argList += ('-abslog="{0}"' -f $log)
  $argList += @('-ExecCmds=gn.night.autoplay',
                '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000',
                '-ResX=1280', '-ResY=720', '-windowed')

  $armT0 = Get-Date

  # ⛔ WHY THE EDITOR IS RELAUNCHED FOR EVERY NIGHT - measured, not guessed.
  # `gn.night.autoplay` is ONE-SHOT BY DESIGN. GNNightAutoplayTick returns false on
  # success (GNMenuSystem.cpp:1944), which removes the ticker, and the command's own help
  # text says "Dismiss the front end ONCE a game world exists". A run that passes it only
  # in -ExecCmds therefore dismisses the front end on the FIRST PIE session and never again.
  #
  # Measured 2026-10-02 with 5 nights in one editor: PIE world created 5 times
  # ("Creating play world package: .../UEDPIE_0_L_ParkNight" x5), but the whole log holds
  # ONE "autoplay armed" line and ONE "autoplay OK" line. Nights 2-5 therefore booted with
  # menu_open=1 paused=1, the world never ticked, and the night clock never advanced -
  # which is the exact failure the command's comment block describes at
  # GNMenuSystem.cpp:1810-1821. Result: 1 night of real load out of 5 requested.
  #
  # The MCP Toolsets plugin has NO console-exec capability (grepped
  # Engine\Plugins\Experimental\Toolsets for def *console / execute_console /
  # console_command / execute_python: zero hits), so autoplay cannot be re-issued over the
  # bridge. Relaunching per night is what run_level_pie.ps1 already does and what the
  # four-level receipts relied on.
  function Start-SoakEditor {
    # ⛔ PER-NIGHT LOG, or each boot TRUNCATES the previous night's receipt.
    # Measured 2026-10-02: a 4-night run reported "nights resolved 4" and "outcome lines
    # in log 1" in the same breath. The cause is not arithmetic - relaunching the editor
    # with the same -abslog overwrites it, so only the LAST night survived and the crash
    # scan covered one night while the timing summary implied four.
    #
    # This is the same failure as the early run_level_pie.ps1 that deleted the 360 s
    # Tower receipt with a 200 s diagnostic. Never clobber a receipt.
    $script:logForNight = if ($script:currentNight -eq 0) { $log } else { "$($log -replace '\.log$', "_n$($script:currentNight).log")" }

    Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 7
    if (Test-Path $restore) {
      $tt = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($restore)).TrimStart([char]0xFEFF)
      $tt = $tt -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
      [System.IO.File]::WriteAllBytes($restore, [System.Text.Encoding]::Unicode.GetBytes($tt))
    }
    $al = @($argList)
    $al = @($al | Where-Object { $_ -notmatch '^-abslog=' })
    $al += ('-abslog="{0}"' -f $script:logForNight)
    $pp = Start-Process -FilePath $exe -ArgumentList $al -WindowStyle Minimized -PassThru
    Write-Output "  editor pid=$($pp.Id)  log=$(Split-Path $script:logForNight -Leaf)"
    $ok = $false
    for ($i = 0; $i -lt 60; $i++) {
      Start-Sleep -Seconds 10
      if ($pp.HasExited) { Write-Output '  editor exited during boot'; break }
      try { if ((Connect-Mcp) -and (Select-String -LiteralPath $script:logForNight -Pattern 'autoplay armed' -Quiet)) { $ok = $true; break } } catch {}
    }
    return $ok
  }

  $script:currentNight = 0
  if (-not (Start-SoakEditor)) { Write-Output '  EDITOR DID NOT COME UP - arm void'; continue }

  # --- confirm the arm's cvars actually took, from the log, not from intent ---
  $boot = Sample $log
  $bindOn  = @($boot | Where-Object { $_ -match 'Bindless is enabled' })
  $bindOff = @($boot | Where-Object { $_ -match 'Bindless.{0,30}(disabled|not enabled)' })
  $sm6     = @($boot | Where-Object { $_ -match 'Feature Level SM6 is supported and will be used' })
  $agil    = @($boot | Where-Object { $_ -match 'Agility SDK runtime found' })
  $rtOn    = @($boot | Where-Object { $_ -match 'RayTracing.{0,30}(enabled|Active|=1)' })
  $rtOff   = @($boot | Where-Object { $_ -match 'RayTracing.{0,30}(disabled|off|=0)' })
  Write-Output ("  ARM VERIFIED FROM LOG: SM6={0} Agility={1} bindlessOn={2} bindlessOff={3} rtOn={4} rtOff={5}" -f `
                $(if($sm6.Count){'Y'}else{'N'}), $(if($agil.Count){'Y'}else{'N'}),
                $(if($bindOn.Count){'Y'}else{'N'}),  $(if($bindOff.Count){'Y'}else{'N'}),
                $(if($rtOn.Count){'Y'}else{'N'}),  $(if($rtOff.Count){'Y'}else{'N'}))

  $nightResults = @()
  for ($n = 1; $n -le $Nights; $n++) {
    Write-Output ("  --- night {0}/{1} ---" -f $n, $Nights)
    # From night 2 on, relaunch so autoplay is armed again for THIS PIE session.
    $script:currentNight = $n
    if ($n -gt 1) {
      if (-not (Start-SoakEditor)) { Write-Output '    relaunch failed - night void'; $nightResults += 'editor-dead'; continue }
    }
    $nl = $script:logForNight
    try { Mcp-Call -Toolset $SCENE -Tool 'load_level' -Arguments @{ level_path = "/Game/GrandpaNight/Maps/$MapName" } -Timeout 300 | Out-Null } catch { Write-Output '    load_level failed'; continue }
    Start-Sleep -Seconds 8
    $cur = ''
    try { $cur = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 120 } catch {}
    Write-Output ("    map: {0}" -f $cur)
    if ($cur -notmatch [regex]::Escape($MapName)) { Write-Output '    WRONG MAP - skipped'; $nightResults += 'wrongmap'; continue }

    $prev = 0; $rates = @(); $resolved = $false
    # ⛔ The outcome search must only see lines written AFTER this night started.
    # The first version matched the WHOLE log, so night 1's 'night survived state=' was
    # still sitting there and nights 2 and 3 "resolved" in 34 s each - a night cannot
    # finish in 34 s. Measured: 3 nights reported resolved while only ONE had run.
    # Same disease as the Aftermath regex: a match that means something other than what
    # the variable claims. The offset is taken BEFORE StartPIE and the search is
    # restricted to lines past it.
    $offset = (Sample $nl).Count
    $t0 = Get-Date
    try {
      Mcp-Call -Toolset $APP -Tool 'StartPIE' `
        -Arguments @{ options = @{ playMode = 'PlayMode_InViewPort'; warmupSeconds = 3.0; bSimulate = $false } } `
        -Timeout 300 | Out-Null
    } catch { Write-Output '    StartPIE failed'; $nightResults += 'nopie'; continue }

    while (((Get-Date) - $t0).TotalSeconds -lt $NightSeconds) {
      Start-Sleep -Seconds 30
      $l = Sample $nl
      $dt = 30
      $rates += [math]::Round(($l.Count - $prev) / $dt * 60, 0)
      $prev = $l.Count
      $fresh = @($l[$offset..([math]::Min($l.Count - 1, $offset + 4000))] |
                 Where-Object { $_ -match 'night survived state=|night ended state=|OnNightSurvived|OnNightFailed' })
      if ($fresh.Count) { $resolved = $true; break }
    }
    $el = [int]((Get-Date) - $t0).TotalSeconds
    try { Mcp-Call -Toolset $APP -Tool 'StopPIE' -Arguments @{} -Timeout 180 | Out-Null } catch {}
    Start-Sleep -Seconds 5

    $working = @($rates | Where-Object { $_ -ge 20 }).Count
    $maxSamples = [math]::Max($rates.Count, 1)
    Write-Output ("    elapsed={0}s resolved={1} samples={2} working={3} rates={4}" -f `
                  $el, $resolved, $rates.Count, $working, ($rates -join ','))
    # Record the ELAPSED SECONDS, not a formatted string. The first version appended
    # 'resolved=True;working=4/12' and later summed it with Measure-Object -Property
    # Length - on a STRING, Length is the CHARACTER COUNT. Two 364 s nights reported
    # "~1 min of GPU-active load", which is the opposite of a soak being understated.
    $nightResults += ('resolved={0};working={1}/{2};secs={3}' -f $resolved, $working, $maxSamples, $el)
  }

  # --- arm verdict: scan EVERY night's log, since each night has its own file ---
  $base = [System.IO.Path]::GetFileNameWithoutExtension($log)
  $allLogs = @(Get-ChildItem 'E:\GNight\_staging' -Filter ($base + '*.log') -ErrorAction SilentlyContinue)
  $L = @(); foreach ($f in $allLogs) { $L += (Sample $f.FullName) }
  $interrupt = @($L | Where-Object { $_ -match 'RHIInterruptThread' })
  $crash     = @($L | Where-Object { $_ -match $CRASH })
  $movReq    = @($L | Where-Object { $_ -match 'threat move request' })
  $chase     = @($L | Where-Object { $_ -match 'chase (start|end)' })
  $resolvedN = @($L | Where-Object { $_ -match 'night survived state=|night ended state=' })

  Write-Output ""
  Write-Output ("  ===== ARM {0} VERDICT =====" -f $a)
  Write-Output ("  nights run          : {0}" -f $Nights)
  $nightResults | ForEach-Object { Write-Output ("    - {0}" -f $_) }
  # Count DISTINCT nights resolved, from the per-night results rather than by counting
  # outcome lines in the log. Counting lines would report 1 even when 5 nights ran, and
  # would report 5 when one night logged its outcome twice.
  $resolvedCount = @($nightResults | Where-Object { $_ -match '^resolved=True' }).Count
  Write-Output ("  nights resolved     : {0}  (per-night, not outcome-line count)" -f $resolvedCount)
  Write-Output ("  outcome lines in log: {0}" -f $resolvedN.Count)
  Write-Output ("  threat move requests: {0}   (0 means the GPU had nothing to draw)" -f $movReq.Count)
  Write-Output ("  chase beats         : {0}" -f $chase.Count)
  Write-Output ("  RHIInterruptThread  : {0}" -f $interrupt.Count)
  Write-Output ("  crash markers       : {0}" -f $crash.Count)
  $crash | Select-Object -First 5 | ForEach-Object { Write-Output ('      ' + $_.Trim().Substring(0,[math]::Min(120,$_.Trim().Length))) }
  Write-Output ("  log lines           : {0}" -f $L.Count)
  # GPU-ACTIVE MINUTES, not wall-clock. A PIE session that starts and then logs
  # nothing is not load on the GPU, and counting its wall-clock is how a 26-minute
  # process ends up being cited as a 26-minute soak when 6 minutes of it drew anything.
  # Sum the secs= field of the nights that RESOLVED. Measure-Object -Property Length on a
  # string counts characters, which is how two 364 s nights once reported "~1 min".
  $gpuSecs = 0
  foreach ($r in $nightResults) {
    if ($r -match '^resolved=True') {
      if ($r -match 'secs=(\d+)') { $gpuSecs += [int]$Matches[1] }
    }
  }
  $gpuActiveMin = [math]::Round($gpuSecs / 60, 1)

  Write-Output ("  VERDICT             : {0}" -f $(
      if ($interrupt.Count -or $crash.Count) { 'CRASHED' }
      elseif ($resolvedCount -eq 0 -or $movReq.Count -eq 0) { 'IDLE / no gameplay - proves nothing' }
      elseif ($resolvedCount -lt $Nights) {
        # ⛔ The bug this replaced: the verdict tested only `-gt 0`, so ONE good night
        # out of five produced "RAN CLEAN under sustained load" while four nights drew
        # nothing. Measured 2026-10-02: 5 nights requested, 1 resolved, ~26 min of
        # wall-clock, ~6 min of actual GPU load. Report the fraction or report nothing.
        ('PARTIAL - {0}/{1} nights ran; only ~{2} min of GPU-active load. NOT a soak.' -f `
          $resolvedCount, $Nights, $gpuActiveMin)
      }
      else {
        ('RAN CLEAN under sustained load - {0}/{1} nights resolved, ~{2} min GPU-active.' -f `
          $resolvedCount, $Nights, $gpuActiveMin)
      }))
  Write-Output ("  wall-clock          : {0} min" -f [math]::Round(((Get-Date) - $armT0).TotalMinutes, 0))
  Write-Output ("  GPU-ACTIVE minutes  : ~{0}   <-- the only number that is a soak" -f $gpuActiveMin)
  Write-Output ("  log: {0}" -f $log)

  $summary += [pscustomobject]@{
    Arm=$a; Name=$cfg.Name; Resolved=$resolvedCount; Nights=$Nights; GpuMin=$gpuActiveMin; MovReq=$movReq.Count
    Interrupt=$interrupt.Count; Crash=$crash.Count
    Bindless=$(if($bindOn.Count){'on'}elseif($bindOff.Count){'off'}else{'?'})
    RT=$(if($rtOn.Count){'on'}elseif($rtOff.Count){'off'}else{'?'}); Log=$log
  }

  Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 6
}

Write-Output ""
Write-Output "==================== ALL ARMS SUMMARY ===================="
$summary | Format-Table -AutoSize | Out-String | ForEach-Object { $_.TrimEnd() }
$summary | ConvertTo-Json -Depth 3 | Set-Content 'E:\GNight\_staging\soak_pie_summary.json'
Write-Output ""
Write-Output "ONLY cite an arm whose verdict is 'RAN CLEAN under sustained load'. An IDLE arm"
Write-Output "proves nothing no matter how long it ran, and that is exactly how a 17-hour"
Write-Output "claim ended up with no log."