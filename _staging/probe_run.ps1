param([string]$PyArg = 'py E:/GNight/_staging/probe1.py', [int]$WaitSec = 120)
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$prj = 'E:\GNight\NightWithGrandpa.uproject'
$stamp = (Get-Date -Format 'yyyyMMdd-HHmmss')
$logs = 'E:\GNight\Research\logs'
if (-not (Test-Path $logs)) { New-Item -ItemType Directory -Path $logs -Force | Out-Null }
if (Test-Path 'E:\GNight\Saved\Logs\NightWithGrandpa.log') {
  Copy-Item 'E:\GNight\Saved\Logs\NightWithGrandpa.log' "$logs\boot_$stamp-prerestart.log" -Force
}
$old = Get-Process -Name UnrealEditor -ErrorAction SilentlyContinue
if ($old) { foreach ($p in $old) { Write-Output "killing PID $($p.Id)"; $p | Stop-Process -Force }; Start-Sleep -Seconds 5 }
$args = @($prj,'-ModelContextProtocolStartServer','-ModelContextProtocolPort=8000','-dred=2','-gpucrashdebugging',"-ExecCmds=$PyArg")
Write-Output "launching with: -ExecCmds=$PyArg"
$np = Start-Process -FilePath $exe -ArgumentList $args -PassThru -WindowStyle Normal
Write-Output "new PID $($np.Id)"
for ($i=0; $i -lt $WaitSec; $i++) {
  Start-Sleep -Seconds 5
  if (Select-String -Path 'E:\GNight\Saved\Logs\NightWithGrandpa.log' -Pattern 'PROBE_ROUND1_DONE' -Quiet -ErrorAction SilentlyContinue) {
    Write-Output "probe finished after ~$(($i+1)*5)s"; break
  }
}
Write-Output "--- python-related log lines ---"
Select-String -Path 'E:\GNight\Saved\Logs\NightWithGrandpa.log' -Pattern 'LogPython|PROBE_' -ErrorAction SilentlyContinue |
  Select-Object -Last 40 | ForEach-Object { "$($_.LineNumber): $($_.Line)" }
