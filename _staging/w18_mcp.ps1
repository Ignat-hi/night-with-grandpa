param(
  [Parameter(Mandatory=$true)][string]$Name,
  [string]$Json = '{}'
)
$ErrorActionPreference = 'Stop'
$base = 'http://127.0.0.1:8000/mcp'
$init = '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"w18","version":"0"}}}'
$r = Invoke-WebRequest -Uri $base -Method Post -ContentType 'application/json' -Headers @{Accept='application/json, text/event-stream'} -Body $init -NoProxy -TimeoutSec 30
$sid = $r.Headers['Mcp-Session-Id']
if ($sid -is [array]) { $sid = $sid[0] }
$h = @{Accept='application/json, text/event-stream'; 'Mcp-Session-Id'=$sid}
$null = Invoke-WebRequest -Uri $base -Method Post -ContentType 'application/json' -Headers $h -Body '{"jsonrpc":"2.0","method":"notifications/initialized"}' -NoProxy -TimeoutSec 30

$parsed = ConvertFrom-Json $Json
$body = '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"' + $Name + '","arguments":' + $Json + '}}'
$resp = Invoke-WebRequest -Uri $base -Method Post -ContentType 'application/json' -Headers $h -Body $body -NoProxy -TimeoutSec 900
$t = $resp.Content
if ($t -match '(?s)^data: (.*)$') { $t = $Matches[1] }
$obj = $t | ConvertFrom-Json
if ($obj.result.content) {
  foreach ($c in $obj.result.content) {
    if ($c.text) { Write-Output $c.text }
  }
} elseif ($obj.error) {
  $obj.error | ConvertTo-Json -Depth 10
} else {
  $t
}