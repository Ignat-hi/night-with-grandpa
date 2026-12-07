param([int]$WaitS = 60)
# The editor holds -abslog/Saved\Logs open for the whole session, so ReadAllLines throws
# "being used by another process". Share the handle instead; report $null honestly.
function Read-Shared([string]$Path) {
    try {
        $fs = [System.IO.File]::Open($Path, 'Open', 'Read', 'ReadWrite')
        try { $sr = New-Object System.IO.StreamReader($fs); return $sr.ReadToEnd() }
        finally { $fs.Dispose() }
    } catch { return $null }
}
if ($WaitS -gt 0) { Start-Sleep -Seconds $WaitS }
$t = Read-Shared 'E:\GNight\Saved\Logs\NightWithGrandpa.log'
if ($null -eq $t) { Write-Output 'LOG UNREADABLE'; exit 2 }
$lines = $t -split "`r?`n"
Write-Output "live log lines: $($lines.Count)"
foreach ($p in 'LogPlayLevel', 'playerstart', 'night survived', 'OnNightSurvived', 'clothing simulation data') {
    $h = $lines | Select-String -Pattern $p
    Write-Output ("{0,-28} hits={1}" -f $p, $h.Count)
    $h | Select-Object -Last 3 | ForEach-Object { Write-Output ('    ' + $_.Line.Substring(0, [Math]::Min(160, $_.Line.Length))) }
}