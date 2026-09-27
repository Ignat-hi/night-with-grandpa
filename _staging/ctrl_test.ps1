# ctrl_test.ps1 — launch the VANILLA control project with MCP and see if it answers.
$ErrorActionPreference = 'Continue'
$proj = "C:\Users\Ignat\AppData\Local\Temp\opencode\MCPCtrl"

Write-Output "=== launch vanilla control project ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList "`"$proj\MCPCtrl.uproject`"",'-ModelContextProtocolStartServer','-ModelContextProtocolPort=8010' -WindowStyle Normal

$log = "$proj\Saved\Logs\MCPCtrl.log"
$deadline = (Get-Date).AddSeconds(220)
$ready = $false
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Seconds 6
  $p = Get-Process UnrealEditor -EA SilentlyContinue
  if (-not $p) { Write-Output "  editor DIED during startup"; break }
  $init = 0
  if (Test-Path $log) { $init = (Select-String -Path $log -Pattern 'Engine is initialized' -EA SilentlyContinue | Measure-Object).Count }
  $lis = 0
  if (Test-Path $log) { $lis = (Select-String -Path $log -Pattern 'Created new HttpListener' -EA SilentlyContinue | Measure-Object).Count }
  Write-Output ("  t={0} pid={1} cpu={2}s init={3} listener={4}" -f (Get-Date -Format HH:mm:ss), $p.Id, [math]::Round($p.CPU,1), $init, $lis)
  if ($init -gt 0) { $ready = $true; break }
}
if (-not $ready) { Write-Output "=== control project never reached init ==="; return }

Write-Output ""
Write-Output "=== raw TCP to the CONTROL project on port 8010 ==="
try {
  $client = New-Object System.Net.Sockets.TcpClient
  $iar = $client.BeginConnect("127.0.0.1", 8010, $null, $null)
  if (-not $iar.AsyncWaitHandle.WaitOne(5000)) { Write-Output "  CONNECT TIMEOUT"; return }
  $client.EndConnect($iar)
  Write-Output "  TCP connect OK"
  $body = '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"ctrl","version":"1.0"}}}'
  $req = "POST /mcp HTTP/1.1`r`nHost: 127.0.0.1:8010`r`nAccept: application/json, text/event-stream`r`nContent-Type: application/json`r`nContent-Length: $($body.Length)`r`nConnection: close`r`n`r`n" + $body
  $st = $client.GetStream(); $st.ReadTimeout = 12000; $st.WriteTimeout = 8000
  $b = [Text.Encoding]::ASCII.GetBytes($req); $st.Write($b,0,$b.Length); $st.Flush()
  $buf = New-Object byte[] 8192
  try {
    $n = $st.Read($buf,0,$buf.Length)
    if ($n -gt 0) { Write-Output ("  *** CONTROL MCP ALIVE *** got {0} bytes" -f $n); Write-Output ("  " + [Text.Encoding]::ASCII.GetString($buf,0,[Math]::Min(300,$n)).Replace("`r`n"," | ")) }
    else { Write-Output "  closed with 0 bytes (same symptom as GNight)" }
  } catch { Write-Output ("  reset: " + $_.Exception.GetBaseException().Message.Substring(0,[Math]::Min(80,$_.Exception.GetBaseException().Message.Length))) }
  $client.Close()
} catch { Write-Output ("FAILED: " + $_.Exception.GetBaseException().Message) }

Write-Output ""
Write-Output "=== control log: did it tick? ==="
if (Test-Path $log) {
  $all = Get-Content $log
  Write-Output ("  lines={0}" -f $all.Count)
  $all | Select-Object -Last 5 | ForEach-Object { Write-Output ("  " + $_) }
}
