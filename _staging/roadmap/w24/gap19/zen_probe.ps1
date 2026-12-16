# zen_probe.ps1 -- w24 GAP-19 infrastructure probe (NOT part of the certification).
# Purpose: prove which local address(es) the auto-launched ZenServer binds on port
# 8558, and whether http://[::1]:8558 and http://127.0.0.1:8558 answer, using the
# engine's own argument set (read from zenserver.runcontext). Bounded; kills what
# it starts.
$ErrorActionPreference = 'Continue'
$ZEN  = 'C:/Users/Ignat/AppData/Local/UnrealEngine/Common/Zen/Install/zenserver.exe'
$LOG  = 'E:\GNight\_staging\roadmap\w24\gap19\zen_probe.log'
if (Test-Path $LOG) { Remove-Item $LOG -Force }
$args = @(
  '--port','8558',
  '--data-dir','C:\Users\Ignat\AppData\Local\UnrealEngine\Common\Zen\Data',
  '--http','asio',
  '--cache-bucket-limit-overwrites','--quiet',
  '--allow-external-oidctoken-exe=false',
  '--plugins-config','C:/Users/Ignat/AppData/Local/UnrealEngine/Common/Zen/Install/zen_plugins_v1.json',
  '--security-config-path','C:/Users/Ignat/AppData/Local/UnrealEngine/Common/Zen/Install/security-config.json',
  '--detach=false',
  "--abslog=$LOG"
)
Get-Process zenserver -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$p = Start-Process -FilePath $ZEN -ArgumentList $args -PassThru -WindowStyle Hidden
"started pid=$($p.Id)"
$deadline = (Get-Date).AddSeconds(45)
$listening = $false
while ((Get-Date) -lt $deadline) {
  if (Test-Path $LOG) {
    $t = Get-Content $LOG -Raw -ErrorAction SilentlyContinue
    if ($t -match 'Listening on port 8558') { $listening = $true; break }
    if ($p.HasExited) { break }
  }
  Start-Sleep -Milliseconds 500
}
"listening_marker=$listening exited=$($p.HasExited) pid_alive=$(-not $p.HasExited)"
Start-Sleep -Seconds 2
"--- sockets on 8558 (netstat) ---"
netstat -ano | Select-String ':8558'
"--- curl 127.0.0.1 ---"
$c4 = & curl.exe -s -m 5 -o NUL -w "http_code=%{http_code} ip=%{remote_ip}" http://127.0.0.1:8558/dashboard/ 2>&1
"$c4 exit=$LASTEXITCODE"
"--- curl [::1] ---"
$c6 = & curl.exe -s -m 5 -o NUL -w "http_code=%{http_code} ip=%{remote_ip}" "http://[::1]:8558/dashboard/" 2>&1
"$c6 exit=$LASTEXITCODE"
"--- curl localhost ---"
$cl = & curl.exe -s -m 5 -o NUL -w "http_code=%{http_code} ip=%{remote_ip}" http://localhost:8558/dashboard/ 2>&1
"$cl exit=$LASTEXITCODE"
"--- zen log tail ---"
if (Test-Path $LOG) { Get-Content $LOG -Tail 15 }
"--- kill ---"
Get-Process zenserver -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
$alive = Get-Process zenserver -ErrorAction SilentlyContinue
if ($alive) { "zenserver alive=$(@($alive).Count)" } else { "zenserver alive=0" }
