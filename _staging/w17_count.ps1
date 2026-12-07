param([int]$WaitS = 0)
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
Write-Output "=== JOB 4: full playerstart lines ==="
$lines | Select-String -Pattern 'playerstart' | ForEach-Object { Write-Output $_.Line }
Write-Output ''
Write-Output '=== JOB 5: cloth write-back failures (full lines, all) ==='
$cloth = $lines | Select-String -Pattern 'Failed to write back clothing simulation data'
Write-Output ("COUNT = {0}" -f $cloth.Count)
$cloth | ForEach-Object { Write-Output ('  line ' + ($lines.IndexOf($_.Line) + 1) + ': ' + $_.Line) }
Write-Output ''
Write-Output '=== the ensure the brief said NOT to count (:989) ==='
$ens = $lines | Select-String -Pattern 'SimulationDataCheckFinite'
Write-Output ("ensure lines = {0}" -f $ens.Count)
$ens | Select-Object -First 3 | ForEach-Object { Write-Output ('  ' + $_.Line.Substring(0,[Math]::Min(150,$_.Line.Length))) }
Write-Output ''
Write-Output '=== night outcome ==='
$lines | Select-String -Pattern 'night survived|player=' | Select-Object -Last 4 | ForEach-Object { Write-Output $_.Line.Substring(0,[Math]::Min(190,$_.Line.Length)) }