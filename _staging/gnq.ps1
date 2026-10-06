# gnq.ps1 - submit one script to the editor REPL and print its result.
#   .\gnq.ps1 -Id 001 -ScriptFile E:\GNight\_staging\gnq\scripts\census.py
# Waits for res_<Id>.txt, which the bootstrap writes AFTER exec returns.
param(
    [Parameter(Mandatory = $true)][string]$Id,
    [Parameter(Mandatory = $true)][string]$ScriptFile,
    [int]$TimeoutSec = 180
)
$qdir = 'E:\GNight\_staging\gnq'
$res = Join-Path $qdir "res_$Id.txt"
if (Test-Path $res) { Remove-Item $res -Force }
$cmd = Join-Path $qdir "cmd_$Id.py"
if (Test-Path $cmd) { Remove-Item $cmd -Force }
Copy-Item -LiteralPath $ScriptFile -Destination $cmd -Force

$deadline = (Get-Date).AddSeconds($TimeoutSec)
while ((Get-Date) -lt $deadline) {
    if (Test-Path $res) {
        Start-Sleep -Milliseconds 150
        $t = [System.IO.File]::ReadAllText($res)
        if ($t -match '__wrote__') {
            Write-Output $t
            Remove-Item $cmd -Force -ErrorAction SilentlyContinue
            exit 0
        }
    }
    Start-Sleep -Milliseconds 250
}
Write-Output "TIMEOUT after $TimeoutSec s waiting for $res"
exit 1