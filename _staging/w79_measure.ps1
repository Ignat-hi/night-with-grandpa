# w79_measure.ps1 -- after moving the threat's start, how long does an IDLE player survive,
# and does the first scripted beat still fire?
#
# The instrument is the same packaged Development build and the same real input as
# _staging/w77_run.ps1; the difference is that this run does NOTHING after Play and watches
# the clock. Before the move that was 11.2 s (w77_run_played_20261103.log:1935). The bar is
# that CHASE_1, which is due at 60 s, is reached at all - a scripted beat that fires into a
# `Jumpscare` state is a beat nobody will ever see.
#
# Frames are taken at +3 s (park), +20 s, +45 s and +75 s, so the verdict does not rest on a
# log line alone: if the menu is on screen at +45 s, the player was caught regardless of what
# the log says.

$ErrorActionPreference = 'Continue'
$SW = 'E:\GNight\_staging'
$probe = Join-Path $SW 'w75_probe.ps1'
$run = Join-Path $SW 'w77_run.ps1'

& powershell -NoProfile -ExecutionPolicy Bypass -File $run -Phase launch
Start-Sleep -Seconds 3
& powershell -NoProfile -ExecutionPolicy Bypass -File $probe -Tap 0xC0
Start-Sleep -Seconds 2
& powershell -NoProfile -ExecutionPolicy Bypass -File $run -Phase play -Y 151

Start-Sleep -Seconds 3
& powershell -NoProfile -ExecutionPolicy Bypass -File $probe -Shot (Join-Path $SW 'w79_a_3s.png')
Start-Sleep -Seconds 17
& powershell -NoProfile -ExecutionPolicy Bypass -File $probe -Shot (Join-Path $SW 'w79_b_20s.png')
Start-Sleep -Seconds 25
& powershell -NoProfile -ExecutionPolicy Bypass -File $probe -Shot (Join-Path $SW 'w79_c_45s.png')
Start-Sleep -Seconds 30
& powershell -NoProfile -ExecutionPolicy Bypass -File $probe -Shot (Join-Path $SW 'w79_d_75s.png')

$log = Join-Path $SW 'w77_run.log'
$keep = Join-Path $SW 'w79_after.log'
if (Test-Path $log) { Copy-Item $log $keep -Force }

& powershell -NoProfile -ExecutionPolicy Bypass -File $run -Phase kill | Out-Host

Write-Output ""
Write-Output "== timeline (verbatim GNLog lines, from $keep) =="
$lines = [System.IO.File]::ReadAllLines($keep)
for ($i = 0; $i -lt $lines.Count; $i++) {
    $l = $lines[$i]
    if ($l -match 'night terminal|chase start|chase end|night beat jumpscare|menu play|character floor datum|threat nav projection|night survived') {
        $ts = ($l -split '\]')[0].TrimStart('[')
        $msg = ($l -replace '^.*\[GNLog\]\s*', '') -replace '\s+', ' '
        if ($msg.Length -gt 150) { $msg = $msg.Substring(0, 150) + '...' }
        Write-Output ("  :{0}  {1}  {2}" -f ($i + 1), $ts, $msg)
    }
}
