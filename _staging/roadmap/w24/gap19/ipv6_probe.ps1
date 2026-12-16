# ipv6_probe.ps1 -- w24 GAP-19: first-hand measurement of the IPv6 loopback stack,
# the premise behind the -DDC=(...InstalledLocal) launch flag documented in
# _staging/roadmap/w23/editor/w23_run.ps1:81-92. Bounded, read-only.
"--- ping -6 ::1 (2 probes) ---"
$p = ping.exe -6 -n 2 ::1 2>&1 | Out-String
$p
"--- raw TCP [::1]:8558 ---"
try {
  $c = New-Object System.Net.Sockets.TcpClient
  $c.Connect([System.Net.IPAddress]::IPv6Loopback, 8558)
  "connected=True"
  $c.Close()
} catch {
  $e = $_.Exception
  while ($e.InnerException) { $e = $e.InnerException }
  "connected=False " + $e.Message
}
"--- raw TCP 127.0.0.1:8558 ---"
try {
  $c = New-Object System.Net.Sockets.TcpClient
  $c.Connect([System.Net.IPAddress]::Loopback, 8558)
  "connected=True"
  $c.Close()
} catch {
  $e = $_.Exception
  while ($e.InnerException) { $e = $e.InnerException }
  "connected=False " + $e.Message
}
"--- zenserver running? ---"
$z = Get-Process zenserver -ErrorAction SilentlyContinue
if ($z) { "zenserver alive=$(@($z).Count)" } else { "zenserver alive=0 (port 8558 has no listener; connect failures above are EXPECTED)" }
