# Wait for a terminal night line in the live UE log, then print the night's receipt.
# Re-opens the log each poll: the editor holds a handle, and a StreamReader must be
# disposed per iteration - reusing one across polls silently reads from a closed
# reader and floods the output with "Cannot read from a closed TextReader".
param(
    [string]$Path = 'E:\GNight\Saved\Logs\runM_levels.log',
    [string]$Pattern = 'night survived|night failed',
    [int]$TimeoutSec = 600,
    [int]$PollSec = 20
)

function Get-Lines([string]$p) {
    $fs = [System.IO.File]::Open($p, 'Open', 'Read', 'ReadWrite')
    try {
        $sr = New-Object System.IO.StreamReader($fs)
        $t = $sr.ReadToEnd()
        $sr.Dispose()
    } finally { $fs.Dispose() }
    return ($t -split "`r?`n")
}

$deadline = (Get-Date).AddSeconds($TimeoutSec)
while ((Get-Date) -lt $deadline) {
    $L = Get-Lines $Path
    $hit = @($L | Where-Object { $_ -match $Pattern })
    if ($hit.Count -ge 1) {
        Write-Output ("LINES=" + $L.Count)
        Write-Output "--- night receipt ---"
        $hit | ForEach-Object { Write-Output ("  " + $_.Trim()) }
        Write-Output "--- player / chase / start lines ---"
        $L | Where-Object { $_ -match 'player=|chase start|FindPlayerStart|RestartPlayerAtPlayerStart' } |
            ForEach-Object { Write-Output ("  " + $_.Trim()) }
        exit 0
    }
    Write-Output ("...waiting, lines=" + $L.Count)
    Start-Sleep -Seconds $PollSec
}
Write-Output "TIMEOUT: no terminal line within $TimeoutSec s"
exit 1