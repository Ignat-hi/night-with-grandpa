# nohooks_test.ps1 — kill RTSS/Afterburner/ThrottleStop/FanControl, relaunch editor, test MCP.
$ErrorActionPreference = 'Continue'

Write-Output "=== killing the GPU-utility hook stack ==="
foreach ($n in @('RTSSHooksLoader64','RTSS','MSIAfterburner','ThrottleStop','FanControl','RTSSHooksLoader32')) {
  $ps = Get-Process $n -EA SilentlyContinue
  if ($ps) { $ps | ForEach-Object { Write-Output ("  kill " + $_.Name + " " + $_.Id); Stop-Process -Id $_.Id -Force -EA SilentlyContinue } }
  else { Write-Output ("  " + $n + ": not running") }
}
Get-Process UnrealEditor,LiveCodingConsole,CrashReportClientEditor -EA SilentlyContinue | ForEach-Object { Stop-Process -Id $_.Id -Force -EA SilentlyContinue }
Start-Sleep 5

Write-Output ""
Write-Output "=== confirm gone ==="
$still = Get-Process -EA SilentlyContinue | Where-Object { $_.Name -match '(?i)throttle|afterburner|rtss|fancontrol' }
if ($still) { $still | ForEach-Object { Write-Output ("  STILL: " + $_.Name + " " + $_.Id) } } else { Write-Output "  all hook utilities gone" }

$log = "E:\GNight\Saved\Logs\NightWithGrandpa.log"
Write-Output ""
Write-Output "=== launch editor ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"','-ModelContextProtocolStartServer','-ModelContextProtocolPort=8000' `
  -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(240)
$ready = $false
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Seconds 6
  $p = Get-Process UnrealEditor -EA SilentlyContinue
  if (-not $p) { Write-Output "  editor DIED"; break }
  $init = (Select-String -Path $log -Pattern 'Engine is initialized' -EA SilentlyContinue | Measure-Object).Count
  $tickish = (Select-String -Path $log -Pattern 'MAP LOAD|Bringing World|LogLoad: \(Engine Initialization\)|Cmd:' -EA SilentlyContinue | Measure-Object).Count
  Write-Output ("  t={0} pid={1} cpu={2}s init={3} postInitActivity={4}" -f (Get-Date -Format HH:mm:ss), $p.Id, [math]::Round($p.CPU,1), $init, $tickish)
  if ($init -gt 0) { $ready = $true; break }
}
if (-not $ready) { Write-Output "=== never reached init ==="; return }

Write-Output ""
Write-Output "=== MCP initialize (via the working lib) ==="
. "E:\GNight\_staging\unreal_mcp_lib.ps1"
try {
  $r = Invoke-UnrealMcp -Method 'tools/list' -AsText
  if ($r -and $r.Trim().Length -gt 0) {
    Write-Output ("  *** MCP ALIVE *** tools/list returned {0} chars" -f $r.Length)
    Write-Output ("  " + ($r.Substring(0,[Math]::Min(300,$r.Length))))
  } else {
    Write-Output "  MCP returned EMPTY"
  }
} catch {
  Write-Output ("  MCP FAILED: " + $_.Exception.Message)
}

Write-Output ""
Write-Output "=== did the log progress past init this time? ==="
$all = Get-Content $log
Write-Output ("  total log lines = {0}" -f $all.Count)
$all | Select-Object -Last 6 | ForEach-Object { Write-Output ("  " + $_) }
