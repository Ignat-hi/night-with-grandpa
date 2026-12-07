<#  unreal_mcp_lib.ps1 — dot-sourceable streamable-HTTP MCP client for UE 5.9's ModelContextProtocol plugin. #>
$script:McpBase = 'http://127.0.0.1:8000/mcp'

function Invoke-McpRaw {
  param([string]$Url, [string]$Method, [string]$Body, [string]$SessionId)

  $tmpH = New-TemporaryFile; $tmpB = New-TemporaryFile
  # Body goes in via --data-binary @file: passing JSON with double quotes as a
  # native argv element gets mangled by Windows argument parsing ("Invalid JSON body!").
  $a = @('-s', '-D', $tmpH, '-o', $tmpB, '-X', $Method, $Url,
         '-H', 'Accept: application/json, text/event-stream',
         '-H', 'Content-Type: application/json')
  if ($Body) {
    $tmpJ = New-TemporaryFile
    [IO.File]::WriteAllText($tmpJ.FullName, $Body, (New-Object Text.UTF8Encoding $false))
    $a += @('--data-binary', "@$($tmpJ.FullName)")
  }
  if ($SessionId) { $a += @('-H', "Mcp-Session-Id: $SessionId") }
  & curl.exe @a | Out-Null
  if ($tmpJ) { Remove-Item $tmpJ -Force -ErrorAction SilentlyContinue }

  $headers = Get-Content $tmpH -Raw -Encoding utf8
  $bodyOut = Get-Content $tmpB -Raw -Encoding utf8
  Remove-Item $tmpH, $tmpB -Force -ErrorAction SilentlyContinue

  $sid = $null
  if ($headers -match '(?im)^Mcp-Session-Id:\s*(\S+)') { $sid = $Matches[1] }
  $json = $bodyOut
  if ($bodyOut -match '(?m)^data:\s*(\{.*\})') { $json = $Matches[1] }
  [pscustomobject]@{ SessionId = $sid; Headers = $headers; Raw = $bodyOut; Json = $json }
}

function Invoke-UnrealMcp {
  <#
    .SYNOPSIS  Open a fresh MCP session and issue one call.
    .PARAMETER Method      JSON-RPC method, e.g. 'tools/list' or 'tools/call'.
    .PARAMETER Params      The JSON-RPC 'params' object as a hashtable.
    .PARAMETER AsText      Return the tool result 'text' payload as a plain string.
  #>
  param(
    [Parameter(Position = 0)][string]$Method = 'tools/list',
    [hashtable]$Params = @{},
    [switch]$AsText
  )
  $ErrorActionPreference = 'Stop'

  $init = Invoke-McpRaw -Url $script:McpBase -Method 'POST' -Body (@{
    jsonrpc='2.0'; id=1; method='initialize'
    params=@{ protocolVersion='2025-06-18'; capabilities=@{}
               clientInfo=@{ name='unreal_mcp_lib'; version='1.0' } }
  } | ConvertTo-Json -Depth 10 -Compress)
  $sid = $init.SessionId
  if (-not $sid) { throw "MCP handshake failed (no Mcp-Session-Id):`n$($init.Raw)" }

  $null = Invoke-McpRaw -Url $script:McpBase -Method 'POST' -SessionId $sid -Body (
    @{ jsonrpc='2.0'; method='notifications/initialized' } | ConvertTo-Json -Depth 10 -Compress)

  $call = Invoke-McpRaw -Url $script:McpBase -Method 'POST' -SessionId $sid -Body (
    @{ jsonrpc='2.0'; id=2; method=$Method; params=$Params } | ConvertTo-Json -Depth 40 -Compress)

  if ($AsText) {
    try {
      $j = $call.Json | ConvertFrom-Json
      if ($j.result.content) { return (($j.result.content | ForEach-Object { $_.text }) -join "`n") }
      return $j | ConvertTo-Json -Depth 60
    } catch { return $call.Raw }
  }
  try { $call.Json | ConvertFrom-Json | ConvertTo-Json -Depth 60 } catch { $call.Raw }
}

function Invoke-UE {
  <# Convenience wrapper: call a toolset tool and return its text payload.
       Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'get_properties' @{...} #>
  param([string]$Toolset, [string]$Tool, [hashtable]$ToolArgs = @{})
  $p = @{ name = 'call_tool'
          arguments = @{ toolset_name = $Toolset; tool_name = $Tool; arguments = $ToolArgs } }
  Invoke-UnrealMcp -Method 'tools/call' -Params $p -AsText
}
