# raw_mcp.ps1 — relaunch editor, then probe with RAW TCP (no HTTP client involved)
$ErrorActionPreference = 'Continue'

Write-Output "=== kill leftovers ==="
Get-Process UnrealEditor,LiveCodingConsole,CrashReportClientEditor -EA SilentlyContinue | ForEach-Object {
  Write-Output ("  kill " + $_.Name + " " + $_.Id); Stop-Process -Id $_.Id -Force -EA SilentlyContinue
}
Start-Sleep 3

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"','-ModelContextProtocolStartServer','-ModelContextProtocolPort=8000' `
  -WindowStyle Normal

$log = "E:\GNight\Saved\Logs\NightWithGrandpa.log"
$deadline = (Get-Date).AddSeconds(200)
$ready = $false
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Seconds 6
  $p = Get-Process UnrealEditor -EA SilentlyContinue
  if (-not $p) { Write-Output "  editor DIED during startup"; break }
  $init = (Select-String -Path $log -Pattern 'Engine is initialized' -EA SilentlyContinue | Measure-Object).Count
  Write-Output ("  t={0} pid={1} cpu={2}s init={3}" -f (Get-Date -Format HH:mm:ss), $p.Id, [math]::Round($p.CPU,1), $init)
  if ($init -gt 0) { $ready = $true; break }
}

if (-not $ready) { Write-Output "=== never reached init ==="; return }

Write-Output ""
Write-Output "=== RAW TCP probe: write a literal HTTP request, read raw bytes ==="
try {
  $client = New-Object System.Net.Sockets.TcpClient
  $iar = $client.BeginConnect("127.0.0.1", 8000, $null, $null)
  if (-not $iar.AsyncWaitHandle.WaitOne(5000)) { Write-Output "  CONNECT TIMED OUT (5s)"; return }
  $client.EndConnect($iar)
  Write-Output "  TCP connect OK"

  $stream = $client.GetStream()
  $stream.ReadTimeout = 8000
  $req = "POST /mcp HTTP/1.1`r`nHost: 127.0.0.1:8000`r`nAccept: application/json, text/event-stream`r`nContent-Type: application/json`r`nContent-Length: 118`r`nConnection: close`r`n`r`n{`"jsonrpc`":`"2.0`",`"id`":1,`"method`":`"initialize`",`"params`":{`"protocolVersion`":`"2025-06-18`",`"capabilities`":{},"

  $bytes = [Text.Encoding]::ASCII.GetBytes($req)
  $stream.Write($bytes, 0, $bytes.Length)
  $stream.Flush()
  Write-Output ("  sent {0} bytes" -f $bytes.Length)

  $buf = New-Object byte[] 8192
  $total = 0
  $sb = New-Object Text.StringBuilder
  $deadlineRead = (Get-Date).AddSeconds(12)
  while ((Get-Date) -lt $deadlineRead) {
    try { $n = $stream.Read($buf, 0, $buf.Length) } catch { Write-Output ("  read error: " + $_.Exception.Message); break }
    if ($n -le 0) { Write-Output "  server closed connection (read 0)"; break }
    $total += $n
    [void]$sb.Append([Text.Encoding]::ASCII.GetString($buf, 0, $n))
    if ($total -gt 0) { Write-Output ("  got {0} bytes" -f $total); break }
  }
  if ($total -eq 0) { Write-Output "  *** NOTHING came back in 12s — server accepted TCP but never spoke HTTP ***" }
  else { Write-Output "  --- raw response head ---"; $s=$sb.ToString(); Write-Output ("  " + $s.Substring(0,[Math]::Min(400,$s.Length)).Replace("`r`n"," | ")) }
  $client.Close()
} catch {
  Write-Output ("  FAILED: " + $_.Exception.Message)
}
