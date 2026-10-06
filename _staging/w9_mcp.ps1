# W9 raw-HTTP MCP caller, call_tool shape.
# Skill shape: {"toolset_name": "...", "tool_name": "...", "arguments": {...}} via the
# `call_tool` meta-tool. -NoProxy because this machine's proxy eats loopback.
param(
  [Parameter(Mandatory = $true)][string] $ToolName,
  [string] $ToolsetName = '',
  [string] $ArgumentsJson = '{}',
  [string] $OutFile = ''
)
$ErrorActionPreference = 'Continue'
$uri = 'http://127.0.0.1:8000/mcp'

$init = '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"w9","version":"0"}}}'
$resp = Invoke-WebRequest -Uri $uri -Method Post -ContentType 'application/json' `
  -Headers @{ Accept = 'application/json, text/event-stream' } -Body $init -NoProxy -TimeoutSec 30
$sid = $resp.Headers['Mcp-Session-Id']
if ($sid -is [array]) { $sid = $sid[0] }
$h = @{ Accept = 'application/json, text/event-stream'; 'Mcp-Session-Id' = $sid }

$null = Invoke-WebRequest -Uri $uri -Method Post -ContentType 'application/json' -Headers $h `
  -Body '{"jsonrpc":"2.0","method":"notifications/initialized"}' -NoProxy -TimeoutSec 30

$callArgs = '{'
if ($ToolsetName) { $callArgs += '"toolset_name":' + (ConvertTo-Json $ToolsetName -Compress) + ',' }
$callArgs += '"tool_name":' + (ConvertTo-Json $ToolName -Compress)
$callArgs += ',"arguments":' + $ArgumentsJson + '}'
$body = '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"call_tool","arguments":' + $callArgs + '}}'

$r = Invoke-WebRequest -Uri $uri -Method Post -ContentType 'application/json' -Headers $h -Body $body -NoProxy -TimeoutSec 1800
$text = $r.Content
$payload = ($text -split "`n" | Where-Object { $_ -like 'data:*' } | ForEach-Object { $_.Substring(5).Trim() }) -join ''
if ([string]::IsNullOrWhiteSpace($payload)) { $payload = $text }
if ($OutFile) { Set-Content -LiteralPath $OutFile -Value $payload -Encoding UTF8; "wrote $OutFile ($($payload.Length) chars)" }
else { $payload }