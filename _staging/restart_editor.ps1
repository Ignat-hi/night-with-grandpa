# restart_editor.ps1 - relaunch the editor exactly as it was running, with the MCP flags.
# Usage: pwsh -File restart_editor.ps1 [-WaitSec 90]
param([int]$WaitSec = 90)

$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$prj = 'E:\GNight\NightWithGrandpa.uproject'
$args = @($prj,'-ModelContextProtocolStartServer','-ModelContextProtocolPort=8000','-dred=2','-gpucrashdebugging')

$old = Get-Process -Name UnrealEditor -ErrorAction SilentlyContinue
if ($old) {
  foreach ($p in $old) { Write-Output "killing UnrealEditor PID $($p.Id)"; $p | Stop-Process -Force }
  Start-Sleep -Seconds 6
}

Write-Output "launching: $exe $($args -join ' ')"
$np = Start-Process -FilePath $exe -ArgumentList $args -PassThru -WindowStyle Normal
Write-Output "new PID $($np.Id) - waiting up to ${WaitSec}s for MCP :8000"

$ok = $false
for ($i = 0; $i -lt $WaitSec; $i++) {
  Start-Sleep -Seconds 3
  if (Test-NetConnection 127.0.0.1 -Port 8000 -InformationLevel Quiet -WarningAction SilentlyContinue) {
    $ok = $true
    Write-Output "MCP port 8000 is up after ~$($i*3+3)s"
    break
  }
}
if (-not $ok) { Write-Output 'TIMEOUT: MCP port 8000 did not open' }
