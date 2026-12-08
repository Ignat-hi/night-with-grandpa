# Scratch poller for the sabotage lint-gate run. Prints state each round and
# returns after the deadline so a stuck run is visible instead of silent.
param(
    [int]$GatePid = 0,
    [int]$DeadlineSeconds = 150
)
$log = 'E:\GNight\_staging\roadmap\lintfix\sabotage_gate.log'
$err = 'E:\GNight\_staging\roadmap\lintfix\sabotage_gate.err.log'
$start = Get-Date
$deadline = $start.AddSeconds($DeadlineSeconds)
$proc = if ($GatePid -gt 0) { Get-Process -Id $GatePid -ErrorAction SilentlyContinue } else { $null }
while ((Get-Date) -lt $deadline) {
    if ($GatePid -gt 0 -and -not $proc) { break }
    Start-Sleep 10
    $proc = if ($GatePid -gt 0) { Get-Process -Id $GatePid -ErrorAction SilentlyContinue } else { $null }
    $elapsed = [int]((Get-Date) - $start).TotalSeconds
    Write-Output ("t={0}s running={1}" -f $elapsed, [bool]$proc)
}
if ($proc) { Write-Output 'STATE=STILL RUNNING' } else { Write-Output 'STATE=EXITED' }
Write-Output '--- stdout tail ---'
if (Test-Path $log) { Get-Content $log -Tail 25 }
Write-Output '--- stderr tail ---'
if (Test-Path $err) { Get-Content $err -Tail 10 }
