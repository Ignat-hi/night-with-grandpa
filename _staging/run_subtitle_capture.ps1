param(
  [string]$Script = 'py E:/GNight/_staging/capture_subtitles_ui.py',
  [string]$Tag    = 'subtitle_ui',
  [int]$TimeoutS = 3300
)
$ErrorActionPreference = 'Continue'
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$prj = 'E:\GNight\NightWithGrandpa.uproject'
$log = 'E:\GNight\Saved\Logs\NightWithGrandpa.log'
$keep = "E:\GNight\_staging\$Tag`_session.copy.log"
$done = "==== subtitle_ui DONE ===="

# Preserve the previous log, then kill EVERY editor. Two instances on one project fight
# over the asset registry and the log handle, and a live editor holds the Live Coding mutex.
if (Test-Path $log) { Copy-Item $log "E:\GNight\Saved\Logs\pre_$Tag.log" -Force -ErrorAction SilentlyContinue }
Get-Process -Name UnrealEditor -ErrorAction SilentlyContinue | ForEach-Object {
  Write-Output "killing PID $($_.Id)"; Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue
}
Start-Sleep -Seconds 6
if (Get-Process -Name UnrealEditor -ErrorAction SilentlyContinue) {
  Write-Output "ABORT: an editor is still alive - Live Coding mutex would break UBT"
  exit 1
}
Write-Output "all editors stopped"

# The -ExecCmds value contains spaces, so it MUST stay quoted or the C runtime splits it.
# ⛔ TWO traps, both measured in this run:
#  1. gn.night.autoplay is NOT optional. It is a ONE-SHOT FAutoConsoleCommand
#     (GNMenuSystem.cpp:1948) that arms a core ticker dismissing the front end and
#     unpausing the world once a game world exists (GNMenuSystem.cpp:1927). Without it the
#     menu stays up, the world stays paused, the clock never advances and NO voice line
#     plays - measured: 8 min of hunting, 0 'voice play' lines.
#  2. ⛔ THE SEPARATOR IS A COMMA, NOT A SEMICOLON. ParseExecCommands.cpp:28 splits only on
#     ',' outside single quotes. A ';' joined string arrives as ONE command and matches
#     neither: the log echoed 'Cmd: gn.night.autoplay; py ...' as a single line and NOTHING
#     ran - not the console command and not the python script.
$argstr = '"' + $prj + '" -dred=2 -gpucrashdebugging -ResX=1600 -ResY=900 -windowed -ExecCmds="gn.night.autoplay,' + $Script + '"'
Write-Output "ARGLIST: $argstr"
Start-Process -FilePath $exe -ArgumentList $argstr -WindowStyle Normal | Out-Null
Start-Sleep -Seconds 3
Write-Output "launched PID(s): $((Get-Process -Name UnrealEditor -ErrorAction SilentlyContinue).Id -join ',')"

$deadline = (Get-Date).AddSeconds($TimeoutS)
$seen = $false
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Seconds 20
  # Bounded-retry copy: the engine holds -abslog open until it is dead, and a 0 from a
  # swallowed exception is a verdict built on no data.
  $lines = $null
  for ($t = 1; $t -le 6; $t++) {
    try { $lines = [System.IO.File]::ReadAllLines($log); break } catch { Start-Sleep -Milliseconds 500 }
  }
  if (-not $lines) { Write-Output "  (log unreadable this pass)"; continue }
  $hits = @(); for ($i = 0; $i -lt $lines.Count; $i++) { if ($lines[$i] -like "*$done*") { $hits += $i + 1 } }
  if ($hits.Count -gt 0) {
    $n = $hits[-1]
    Write-Output "DONE marker at line $n of $($lines.Count)"
    $lo = [Math]::Max(0, $n - 20)
    for ($i = $lo; $i -lt $lines.Count; $i++) {
      if ($lines[$i] -like "*[GNSUB]*") { Write-Output ("  {0}: {1}" -f ($i + 1), $lines[$i]) }
    }
    $seen = $true
    break
  }
  $tail = @(); for ($i = [Math]::Max(0, $lines.Count - 400); $i -lt $lines.Count; $i++) { if ($lines[$i] -like "*[GNSUB]*") { $tail += $i + 1 } }
  Write-Output ("  {0}  lines={1}  gnsub_lines={2}" -f (Get-Date -Format 'HH:mm:ss'), $lines.Count, $tail.Count)
}

Get-Process -Name UnrealEditor -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 8
# Copy AFTER the kill, with a bounded retry, then read the COPY.
$copied = $false
for ($t = 1; $t -le 20; $t++) {
  try { Copy-Item $log $keep -Force; $copied = $true; break } catch { Start-Sleep -Seconds 2 }
}
if ($copied) { Write-Output "log preserved: $keep ($((Get-Item $keep).Length) B)" }
else { Write-Output "LOG COPY FAILED - live log is locked and no copy was taken" }
if (-not $seen) { Write-Output "NOTE: DONE marker never appeared (timeout $TimeoutS s)" }
exit 0