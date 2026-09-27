# raw_mcp2.ps1 — RAW TCP with a CORRECT, complete JSON body and matching Content-Length.
$ErrorActionPreference = 'Continue'

$log = "E:\GNight\Saved\Logs\NightWithGrandpa.log"
$p = Get-Process UnrealEditor -EA SilentlyContinue
if (-not $p) { Write-Output "editor not running; aborting"; return }
Write-Output ("editor alive pid={0}" -f $p.Id)

$body = '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"rawprobe","version":"1.0"}}}'
Write-Output ("body length = {0} chars" -f $body.Length)

$head = "POST /mcp HTTP/1.1`r`n" +
        "Host: 127.0.0.1:8000`r`n" +
        "Accept: application/json, text/event-stream`r`n" +
        "Content-Type: application/json`r`n" +
        "Content-Length: $($body.Length)`r`n" +
        "Connection: close`r`n`r`n"
$req = $head + $body

try {
  $client = New-Object System.Net.Sockets.TcpClient
  $iar = $client.BeginConnect("127.0.0.1", 8000, $null, $null)
  if (-not $iar.AsyncWaitHandle.WaitOne(5000)) { Write-Output "CONNECT TIMED OUT"; return }
  $client.EndConnect($iar)
  Write-Output "TCP connect OK"

  $stream = $client.GetStream()
  $stream.ReadTimeout = 15000
  $stream.WriteTimeout = 10000
  $bytes = [Text.Encoding]::ASCII.GetBytes($req)
  $stream.Write($bytes, 0, $bytes.Length)
  $stream.Flush()
  Write-Output ("sent {0} bytes (headers+body)" -f $bytes.Length)

  $buf = New-Object byte[] 16384
  $sb = New-Object Text.StringBuilder
  $t0 = Get-Date
  while (((Get-Date) - $t0).TotalSeconds -lt 15) {
    try { $n = $stream.Read($buf, 0, $buf.Length) } catch { Write-Output ("  read threw: " + $_.Exception.GetBaseException().Message); break }
    if ($n -le 0) { Write-Output "  server closed (0 bytes)"; break }
    [void]$sb.Append([Text.Encoding]::ASCII.GetString($buf, 0, $n))
    if ($sb.Length -gt 0) { Write-Output ("  RECEIVED {0} bytes" -f $sb.Length); break }
  }
  $s = $sb.ToString()
  if ($s.Length -eq 0) {
    Write-Output "  *** STILL nothing back. Server resets even a well-formed request. ***"
  } else {
    Write-Output "  --- response (first 700 chars, CRLF shown as |) ---"
    $show = $s.Substring(0, [Math]::Min(700, $s.Length))
    Write-Output ("  " + $show.Replace("`r`n", " | "))
  }
  $client.Close()
} catch { Write-Output ("FAILED: " + $_.Exception.GetBaseException().Message) }
