# Three-arm bindless/RT soak — the experiment the crash decode prescribes.
#
# WHY THIS EXISTS
# ---------------
# Research/gpu_crash_decode_2026-10-01.md decoded the only two retained GPU crashes and
# found an IDENTICAL signature in both, 23 minutes apart:
#
#   Device state            Error_DMA_PageFault
#   Access Type             WRITE
#   Client                  Graphics Processing Cluster
#   Fault Type              Failed to translate the virtual address
#   GPU virtual address     0
#
# A write to GPU VA 0 that fails to translate, with the GPC as client, is a null-pointer
# write on the GPU. And the live boot log says:
#
#   LogD3D12RHI: Bindless is enabled (Configuration=RayTracing).
#                Initializing allocators with 32768 Resource and 2048 Sampler descriptors
#
# while DefaultEngine.ini has r.RayTracing=True (L232) and
# bEnableNaniteBindlessShading=True / bEnableNaniteBindlessRasterization=True (L693-694).
#
# So the leading mechanism is a bindless descriptor resolving to null, and it is enabled
# BY DEFAULT. The confound is that every artefact on record has bindless enabled only
# with Configuration=RayTracing, so "bindless" and "the RT configuration" have never
# been separated. That is what these three arms do.
#
#   arm 1  RT on,  bindless on    <- baseline, the shipped configuration
#   arm 2  RT on,  bindless OFF   <- if the fault vanishes, bindless is the mechanism
#   arm 3  RT OFF, bindless on    <- and this separates "bindless" from "RT"
#
# THE IDLE TRAP, AND WHY THIS SCRIPT GUARDS IT
# --------------------------------------------
# The claim "we soaked for 17 hours" in rt_evidence.md has NO log on disk, and the 2h15m
# figure from ground_swap.log is an idle editor: 2566 lines in minute 13, then 28 lines
# across all of hour 14. A long-running editor is not a soak. So this script measures
# PROGRESS — log lines added per sample interval — and reports IDLE if the rate falls
# near zero. An idle arm is reported as IDLE, never as PASS.
#
# The other half of a soak is that it must actually render. A -nullrhi or
# -RenderOffscreen run would defeat the entire experiment, so this deliberately uses
# RHI up and says so.
#
# USAGE
#   pwsh -File E:\GNight\_staging\soak_bindless_rt.ps1 -Arm 1 -Minutes 20
#   pwsh -File E:\GNight\_staging\soak_bindless_rt.ps1 -Arm all -Minutes 20
param(
  [ValidateSet('1','2','3','all')][string] $Arm = '1',
  [int] $Minutes = 20
)

$ErrorActionPreference = 'Continue'

$exe  = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$proj = 'E:\GNight\NightWithGrandpa.uproject'

# ⛔ DO NOT name this `$Arms`. PowerShell variable names are CASE-INSENSITIVE, so a
# later `$arms = ...` list silently OVERWRITES this hashtable, and `$Arms['1']`
# then indexes a one-element array at position '1' and returns null. Measured:
# the arm printed an empty name, passed no cvars, and every verdict field read as
# zero while looking like a real run. It cost one wasted 12-minute arm before it
# was spotted. The list is `$ArmList`; the config is `$ArmConfig`. Keep them apart.
$ArmConfig = @{
  '1' = @{ Name='RT on,  bindless ON  (shipped baseline)'
          Cvars=@('r.RayTracing=1') }
  '2' = @{ Name='RT on,  bindless OFF (isolates bindless)'
          Cvars=@('r.RayTracing=1','-d3d12.Bindless=0') }
  '3' = @{ Name='RT OFF, bindless ON  (isolates the RT configuration)'
          Cvars=@('r.RayTracing=0') }
}

function Read-LogSafe([string]$Path) {
  # ⛔ COPY FIRST, THEN READ. The editor holds -abslog open with a share mode that
  # denies readers, so [System.IO.File]::ReadAllLines throws "being used by another
  # process" for the whole lifetime of the run — and a bare catch turns that into
  # @(), i.e. 0 lines, forever. A 12-minute arm then reported IDLE with zero bytes
  # while the log was in fact 461 KB / 3203 lines. Same trap as AGENTS 3 trap 5b
  # and the same fix as _staging/run_suite.ps1: copy with a bounded retry, read
  # the copy. A count of 0 that came from an exception is not a result.
  if (-not (Test-Path $Path)) { return @() }
  $copy = "$Path.sample"
  for ($i = 0; $i -lt 6; $i++) {
    try {
      Copy-Item -LiteralPath $Path -Destination $copy -Force -ErrorAction Stop
      return [System.IO.File]::ReadAllLines($copy)
    } catch { Start-Sleep -Milliseconds 700 }
  }
  # Could not copy even once: say so rather than reporting 0 as a measurement.
  Write-Warning "could not sample $Path (locked by the editor); this sample is NOT a zero"
  return @()
}

$ArmList = if ($Arm -eq 'all') { @('1','2','3') } else { @($Arm) }
$results = @()

foreach ($a in $ArmList) {
  $cfg = $ArmConfig[$a]
  $stamp = (Get-Date -Format 'HHmmss')
  $log   = "E:\GNight\_staging\soak_arm${a}_$stamp.log"

  Write-Output ""
  Write-Output "==================== ARM $a : $($cfg.Name) ===================="

  Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 6

  # RHI UP. Never -nullrhi here: that would make the whole experiment meaningless.
  #
  # ⛔ Build each composite argument as ONE element by interpolation.
  # PowerShell's ',' operator binds looser than '+', so `'-abslog="' + $log + '"'`
  # written inline inside an array literal silently became THREE elements --
  # '-abslog="', '<path>', '"' -- and the stray quote mangled the whole command
  # line. Measured: the arm ran 12 minutes, wrote 0 lines, and the idle guard
  # correctly refused to call it a pass. Interpolation cannot split.
  $argList = @(
    ('"{0}"' -f $proj),
    '-log'
  )
  foreach ($c in $cfg.Cvars) { $argList += $c }
  $argList += ('-abslog="{0}"' -f $log)

  $p = Start-Process -FilePath $exe -ArgumentList $argList -WindowStyle Minimized -PassThru
  Write-Output "  pid=$($p.Id)  ->  $log"
  Write-Output "  cmdline cvars: $($cfg.Cvars -join ' ')"

  $deadline = (Get-Date).AddMinutes($Minutes)
  $samples  = @()
  $lastCount = 0
  $died = $false
  $lastSampleTime = Get-Date

  while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 60
    if ($p.HasExited) { $died = $true; break }
    $n = @(Read-LogSafe $log).Count
    $dt = [int]((Get-Date) - $lastSampleTime).TotalSeconds
    if ($dt -gt 0) { $samples += [pscustomobject]@{ lines = $n; perMin = [math]::Round(($n - $lastCount) / $dt * 60, 0) } }
    $lastCount = $n
    $lastSampleTime = Get-Date
  }

  # --- verdict, from the log's own content ---
  $L = Read-LogSafe $log
  $interrupt = @($L | Where-Object { $_ -match 'RHIInterruptThread' })
  # ⛔ The crash regex must not match Aftermath INITIALISING. First version used a bare
  # `Aftermath` and therefore counted these two lines as crash markers on a perfectly
  # healthy boot:
  #     LogNvidiaAftermath: Aftermath initialized
  #     LogNvidiaAftermath: Aftermath enabled. Active feature flags:
  # That is the project's recurring disease in miniature: a substring match that means
  # the OPPOSITE of the finding, so a clean run reads as a crash and a real one hides.
  # Match only the things that actually indicate a fault, and require Aftermath to be
  # reporting a crash/dump rather than coming up.
  $gputhing  = @($L | Where-Object {
      $_ -match 'GPU crash|DXGI_ERROR_DEVICE_HUNG|DMA_PageFault|DEVICE_HUNG|Error_DMA_PageFault' -or
      $_ -match 'Aftermath.*(crash|dump|report|resolve)' -or
      $_ -match 'nv-gpudmp|\.dmp\b'
  })
  $bindlessOn = @($L | Where-Object { $_ -match 'Bindless is enabled' })
  $bindlessOff = @($L | Where-Object { $_ -match 'Bindless is (disabled|not)|bindless.{0,20}(off|false)' })
  $rtOn      = @($L | Where-Object { $_ -match 'RayTracing.*enabled|RayTracing: 1|RHI RayTracing' })
  $shader    = @($L | Where-Object { $_ -match 'Feature Level SM6' })
  $agility   = @($L | Where-Object { $_ -match 'Agility SDK' })
  $navmesh   = @($L | Where-Object { $_ -match 'NavData|RebuildAll' })

  # The idle guard. 60s of <20 new lines means the editor is sitting there.
  $workingMinutes = @($samples | Where-Object { $_.perMin -ge 20 }).Count
  $totalSamples   = [math]::Max($samples.Count, 1)
  $idleVerdict    = ($workingMinutes / $totalSamples) -lt 0.5

  Write-Output ""
  Write-Output "  --- ARM $a VERDICT ---"
  Write-Output ("  duration         : {0} min{1}" -f $Minutes, $(if ($died) { " (PROCESS EXITED EARLY at $([int]((Get-Date)-$deadline).TotalMinutes) min short)" } else { '' }))
  Write-Output ("  SM6              : {0}" -f $(if ($shader.Count)  { 'YES' } else { 'NO' }))
  Write-Output ("  Agility SDK      : {0}" -f $(if ($agility.Count) { 'YES' } else { 'NO' }))
  Write-Output ("  bindless enabled : {0}" -f $(if ($bindlessOn.Count)  { "YES ($($bindlessOn[0].Trim().Substring(0,[math]::Min(60,$bindlessOn[0].Trim().Length))))" } else { 'no' }))
  Write-Output ("  bindless off     : {0}" -f $(if ($bindlessOff.Count) { 'YES' } else { 'no' }))
  Write-Output ("  RT evidence      : {0}" -f $(if ($rtOn.Count) { 'present' } else { 'NONE IN LOG' }))
  Write-Output ("  RHIInterruptThread: {0}" -f $interrupt.Count)
  Write-Output ("  GPU crash markers: {0}" -f $gputhing.Count)
  $gputhing | Select-Object -First 5 | ForEach-Object { "      "+$_.Trim().Substring(0,[math]::Min(120,$_.Trim().Length)) }
  Write-Output ("  log lines        : {0}" -f $L.Count)
  Write-Output ("  progress samples : {0}" -f $samples.Count)
  $samples | ForEach-Object { "      {0,7} lines  ({1,5}/min)" -f $_.lines, $_.perMin }
  Write-Output ("  verdict          : {0}" -f $(if ($idleVerdict) { 'IDLE - this arm proves nothing, do not cite it' } elseif ($died) { 'PROCESS EXITED' } elseif ($interrupt.Count -or $gputhing.Count) { 'CRASHED' } else { 'RAN CLEAN' }))

  $results += [pscustomobject]@{
    Arm = $a; Name = $cfg.Name; Died = $died; Lines = $L.Count
    Interrupt = $interrupt.Count; GpuMarkers = $gputhing.Count
    BindlessOn = $bindlessOn.Count; SM6 = [bool]$shader.Count
    Idle = $idleVerdict; Log = $log
  }

  Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 5
}

Write-Output ""
Write-Output "==================== SUMMARY ===================="
$results | Format-Table -AutoSize | Out-String | ForEach-Object { $_.TrimEnd() }
Write-Output ""
Write-Output "READING IT: if arm 1 crashes and arm 2 does not, the null bindless write is the"
Write-Output "mechanism and the fix is a config decision, not a code hunt. If arm 3 also"
Write-Output "crashes, bindless alone is at fault. If all three run clean, the 616.92 fault"
Write-Output "is gone on 617.14 and the honest statement is that the retained dumps describe"
Write-Output "a fault the current driver no longer exhibits."
$results | ConvertTo-Json -Depth 3 | Set-Content "E:\GNight\_staging\soak_bindless_rt_summary.json"