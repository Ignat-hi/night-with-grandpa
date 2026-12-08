# Scratch poller for a detached run_gate.ps1 run. Prints state each round.
param(
    [Parameter(Mandatory = $true)][string]$Tag,
    [int]$DeadlineSeconds = 150
)
$root = 'E:\GNight\_staging\roadmap\lintfix'
$log = Join-Path $root "$Tag.log"
$err = Join-Path $root "$Tag.err.log"
$status = Join-Path $root "$Tag.status.txt"
$start = Get-Date
$deadline = $start.AddSeconds($DeadlineSeconds)
while ((Get-Date) -lt $deadline -and -not (Test-Path -LiteralPath $status)) {
    Start-Sleep 10
    $elapsed = [int]((Get-Date) - $start).TotalSeconds
    Write-Output ("t={0}s status={1}" -f $elapsed, (Test-Path -LiteralPath $status))
}
if (Test-Path -LiteralPath $status) {
    Write-Output 'STATE=EXITED'
    Get-Content -LiteralPath $status
} else {
    Write-Output 'STATE=STILL RUNNING'
}
Write-Output '--- stdout tail ---'
if (Test-Path $log) { Get-Content $log -Tail 25 }
Write-Output '--- stderr tail ---'
if (Test-Path $err) { Get-Content $err -Tail 10 }
