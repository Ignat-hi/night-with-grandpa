# w16_wait.ps1 -- wait for a detached w16 process to exit (bounded), then print log tails.
param(
    [Parameter(Mandatory = $true)][string] $PidFile,
    [int]    $TimeoutSeconds = 1800,
    [string[]] $Tails = @()
)
$ErrorActionPreference = 'Continue'
$procId = Get-Content -LiteralPath $PidFile -ErrorAction Stop
try {
    Wait-Process -Id $procId -Timeout $TimeoutSeconds -ErrorAction Stop
    Write-Output "PROCESS_EXITED pid=$procId"
} catch {
    Write-Output "WAIT_ENDED pid=$procId reason=$($_.Exception.Message)"
}
foreach ($t in $Tails) {
    if (Test-Path -LiteralPath $t) {
        Write-Output "--- tail: $t ---"
        Get-Content -LiteralPath $t -Tail 12 -ErrorAction SilentlyContinue
    }
}
exit 0
