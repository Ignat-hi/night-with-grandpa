# verbose_mcp.ps1 — relaunch editor with HttpServerModule/HttpConnection verbose logging,
# then connect and read what the listener says about our connection.
$ErrorActionPreference = 'Continue'

Write-Output "=== kill leftovers ==="
Get-Process UnrealEditor,LiveCodingConsole,CrashReportClientEditor -EA SilentlyContinue | ForEach-Object {
  Write-Output ("  kill " + $_.Name + " " + $_.Id); Stop-Process -Id $_.Id -Force -EA SilentlyContinue
}
Start-Sleep 3

# Baseline log so we can diff only the NEW lines.
$log = "E:\GNight\Saved\Logs\NightWithGrandpa.log"
$baseline = 0
if (Test-Path $log) { $baseline = (Get-Content $log).Count }
Write-Output ("baseline line count = {0}" -f $baseline)

Write-Output "=== launch with verbose HTTP logging ==="
$exec = 'LogHttpServerModule Verbose, LogHttpConnection Verbose, LogHttp Verbose'
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"','-ModelContextProtocolStartServer','-ModelContextProtocolPort=8000',"-ExecCmds=$exec" `
  -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(220)
$ready = $false
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Seconds 6
  $p = Get-Process UnrealEditor -EA SilentlyContinue
  if (-not $p) { Write-Output "  editor DIED"; break }
  $init = (Select-String -Path $log -Pattern 'Engine is initialized' -EA SilentlyContinue | Measure-Object).Count
  Write-Output ("  t={0} pid={1} cpu={2}s init={3}" -f (Get-Date -Format HH:mm:ss), $p.Id, [math]::Round($p.CPU,1), $init)
  if ($init -gt 0) { $ready = $true; break }
}
if (-not $ready) { Write-Output "=== never reached init ==="; return }

Write-Output ""
Write-Output "=== did the verbose categories take effect? ==="
Select-String -Path $log -Pattern 'LogHttpServerModule|LogHttpConnection' -EA SilentlyContinue | Select-Object -Last 5 | ForEach-Object {
  $l = $_.Line.Trim(); if ($l.Length -gt 130) { $l = $l.Substring(0,130) }
  Write-Output ("  " + $_.LineNumber + ": " + $l)
}

$mark = (Get-Content $log).Count
Write-Output ""
Write-Output "=== raw TCP: connect + send valid request ==="
try {
  $client = New-Object System.Net.Sockets.TcpClient
  $iar = $client.BeginConnect("127.0.0.1", 8000, $null, $null)
  if (-not $iar.AsyncWaitHandle.WaitOne(5000)) { Write-Output "  CONNECT TIMEOUT"; return }
  $client.EndConnect($iar)
  Write-Output "  TCP connect OK"
  $body = '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"vprobe","version":"1.0"}}}'
  $req = "POST /mcp HTTP/1.1`r`nHost: 127.0.0.1:8000`r`nAccept: application/json, text/event-stream`r`nContent-Type: application/json`r`nContent-Length: $($body.Length)`r`nConnection: close`r`n`r`n" + $body
  $st = $client.GetStream(); $st.ReadTimeout = 10000; $st.WriteTimeout = 8000
  $b = [Text.Encoding]::ASCII.GetBytes($req); $st.Write($b,0,$b.Length); $st.Flush()
  Write-Output ("  sent {0} bytes" -f $b.Length)
  $buf = New-Object byte[] 8192
  try { $n = $st.Read($buf,0,$buf.Length); if ($n -gt 0) { Write-Output ("  GOT {0} bytes: {1}" -f $n, [Text.Encoding]::ASCII.GetString($buf,0,[Math]::Min(200,$n)).Replace("`r`n"," | ")) } else { Write-Output "  closed with 0 bytes" } }
  catch { Write-Output ("  reset: " + $_.Exception.GetBaseException().Message.Substring(0,[Math]::Min(90,$_.Exception.GetBaseException().Message.Length))) }
  $client.Close()
} catch { Write-Output ("FAILED: " + $_.Exception.GetBaseException().Message) }

Start-Sleep 3
Write-Output ""
Write-Output "=== NEW log lines produced BY THE CONNECTION (this is the payload) ==="
$all = Get-Content $log
if ($all.Count -gt $mark) {
  $all[$mark..($all.Count-1)] | ForEach-Object {
    $l = $_.Trim(); if ($l.Length -gt 150) { $l = $l.Substring(0,150) }
    Write-Output ("  " + $l)
  }
} else {
  Write-Output "  *** ZERO new log lines. The connection is dropped without ANY log output. ***"
  Write-Output "  That means the reset happens BELOW the logging threshold of these categories,"
  Write-Output "  i.e. in the socket accept path, not in UE's HTTP request handling."
}
