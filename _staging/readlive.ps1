param([string]$Pattern = '[GNSUB]', [int]$Last = 40)
$log = 'E:\GNight\Saved\Logs\NightWithGrandpa.log'
try {
    $fs = [System.IO.File]::Open($log, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read,
        [System.IO.FileShare]::ReadWrite -bor [System.IO.FileShare]::Delete)
    $sr = New-Object System.IO.StreamReader($fs)
    $t = $sr.ReadToEnd(); $sr.Close(); $fs.Close()
} catch {
    Write-Output "LIVE READ FAILED: $($_.Exception.Message)"
    exit 1
}
$lines = $t -split "`r?`n"
Write-Output "lines=$($lines.Count)"
$h = @()
for ($i = 0; $i -lt $lines.Count; $i++) { if ($lines[$i] -like "*$Pattern*") { $h += $i } }
Write-Output "matches=$($h.Count)"
$h | Select-Object -Last $Last | ForEach-Object { Write-Output ("  {0}: {1}" -f ($_ + 1), $lines[$_]) }