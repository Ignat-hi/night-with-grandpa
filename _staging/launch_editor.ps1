param([string]$ExecRaw = 'py E:/GNight/_staging/probe2.py')
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$prj = 'E:\GNight\NightWithGrandpa.uproject'
$stamp = (Get-Date -Format 'yyyyMMdd-HHmmss')
$logs = 'E:\GNight\Research\logs'
if (-not (Test-Path $logs)) { New-Item -ItemType Directory -Path $logs -Force | Out-Null }
if (Test-Path 'E:\GNight\Saved\Logs\NightWithGrandpa.log') {
  Copy-Item 'E:\GNight\Saved\Logs\NightWithGrandpa.log' "$logs\boot_$stamp-prerestart.log" -Force
}
# Kill EVERY editor: two instances on one project fight over the asset registry and the log file.
Get-Process -Name UnrealEditor -ErrorAction SilentlyContinue | ForEach-Object {
  Write-Output "killing PID $($_.Id)"; Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue
}
Start-Sleep -Seconds 6
$still = Get-Process -Name UnrealEditor -ErrorAction SilentlyContinue
if ($still) { Write-Output "WARNING: still running: $($still.Id -join ',')" } else { Write-Output "all editors stopped" }
# The -ExecCmds value contains spaces, so it MUST stay quoted or the C runtime splits it in two.
$argstr = '"' + $prj + '" -ModelContextProtocolStartServer -ModelContextProtocolPort=8000 -dred=2 -gpucrashdebugging -ExecCmds="' + $ExecRaw + '"'
Write-Output "ARGLIST: $argstr"
Start-Process -FilePath $exe -ArgumentList $argstr -WindowStyle Normal | Out-Null
Start-Sleep -Seconds 3
Write-Output "launched. PID(s): $((Get-Process -Name UnrealEditor -ErrorAction SilentlyContinue).Id -join ',')"
