<#
  unreal_mcp.ps1 — minimal streamable-HTTP MCP client for the UE 5.9 ModelContextProtocol plugin.

  USAGE (one-shot, from PowerShell):
    .\unreal_mcp.ps1 -Method tools/list
    .\unreal_mcp.ps1 -Method tools/call -Params @{ name='list_toolsets'; arguments=@{} }
    .\unreal_mcp.ps1 -Raw                                   # dump every toolset + every tool schema

  The plugin requires a streamable-HTTP session: POST /mcp/initialize returns an
  Mcp-Session-Id header, and every subsequent request must echo it back. This script
  performs the full handshake once per invocation, then sends the call, then exits.
#>
[CmdletBinding()]
param(
  [Parameter(Position = 0)][string]$Method = 'tools/list',
  [hashtable]$Params = @{},
  [switch]$Raw
)

$ErrorActionPreference = 'Stop'
$Base = 'http://127.0.0.1:8000/mcp'
$Hdr  = @('Accept: application/json, text/event-stream', 'Content-Type: application/json')

function Invoke-Mcp {
  param([string]$Url, [string]$Method, $Body, [string]$SessionId)

  $tmpH = New-TemporaryFile
  $tmpB = New-TemporaryFile
  $args = @('-s', '-D', $tmpH, '-o', $tmpB, '-X', $Method, $Url) + $Hdr
  if ($Body)        { $args += @('-d', $Body) }
  if ($SessionId)   { $args += @('-H', "Mcp-Session-Id: $SessionId") }

  & curl.exe @args | Out-Null

  $headers = Get-Content $tmpH -Raw
  $bodyOut = Get-Content $tmpB -Raw
  Remove-Item $tmpH, $tmpB -Force -ErrorAction SilentlyContinue

  $sid = $null
  if ($headers -match '(?im)^Mcp-Session-Id:\s*(\S+)') { $sid = $Matches[1] }

  # Body may be plain JSON or an SSE frame ("event: message\ndata: {...}").
  $json = $bodyOut
  if ($bodyOut -match '(?m)^data:\s*(\{.*\})') { $json = $Matches[1] }

  [pscustomobject]@{ SessionId = $sid; Headers = $headers; Raw = $bodyOut; Json = $json }
}

# ---- 1. initialize (captures the session id) --------------------------------
$init = Invoke-Mcp -Url $Base -Method 'POST' -Body (@{
  jsonrpc = '2.0'; id = 1; method = 'initialize'
  params = @{
    protocolVersion = '2025-06-18'
    capabilities    = @{}
    clientInfo      = @{ name = 'unreal_mcp.ps1'; version = '1.0' }
  }
} | ConvertTo-Json -Depth 10 -Compress)

$SessionId = $init.SessionId
if (-not $SessionId) { Write-Error "Handshake failed - no Mcp-Session-Id. Response:`n$($init.Raw)"; exit 1 }
Write-Verbose "session: $SessionId"

# ---- 2. initialized notification (required by the MCP spec) -----------------
$null = Invoke-Mcp -Url $Base -Method 'POST' -SessionId $SessionId -Body (@{
  jsonrpc = '2.0'; method = 'notifications/initialized'
} | ConvertTo-Json -Depth 10 -Compress)

# ---- 3. the actual call ------------------------------------------------------
$call = Invoke-Mcp -Url $Base -Method 'POST' -SessionId $SessionId -Body (@{
  jsonrpc = '2.0'; id = 2; method = $Method; params = $Params
} | ConvertTo-Json -Depth 30 -Compress)

if ($Raw) { $call.Raw; return }

try { ($call.Json | ConvertFrom-Json) | ConvertTo-Json -Depth 60 }
catch { $call.Raw }
