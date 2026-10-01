<#
  Reusable direct-HTTP MCP client for the Unreal editor bridge.

  Three things this had to get right, each learned the hard way:
    1. The session id arrives as String[] of count 1 and must be forced to a
       scalar, or the header serialises wrongly and every call fails with
       "Unknown session id" while the handshake reports a valid id.
    2. $global: is used for the session id, not $script: - dot-sourced
       functions do not reliably share $script: scope, which produced exactly
       that same "Unknown session id" failure.
    3. Toolset names are FULLY QUALIFIED ("editor_toolset.toolsets.scene.SceneTools").
       The short names that appear inside describe_toolset output are NOT
       addressable, and describe_toolset's own "Available toolsets" list is the
       authoritative one - list_toolsets returns a longer catalog that includes
       names mentioned only inside descriptions. Guessing from list_toolsets is
       how "Toolset 'scene.SceneTools' not found" happened.
#>
$global:McpUri = 'http://127.0.0.1:8000/mcp'
$global:McpSid = $null
$global:McpErr  = $null

function Connect-Mcp {
    $b = '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"p","version":"1"}}}'
    $r = Invoke-WebRequest -Uri $global:McpUri -Method Post -ContentType 'application/json' `
         -Headers @{Accept='application/json, text/event-stream'} -Body $b -TimeoutSec 20
    $global:McpSid = [string]$r.Headers['mcp-session-id']
    if (-not $global:McpSid) { throw 'no mcp-session-id returned' }
    $null = Invoke-WebRequest -Uri $global:McpUri -Method Post -ContentType 'application/json' `
         -Headers (@{Accept='application/json, text/event-stream';'mcp-session-id'=$global:McpSid}) `
         -Body '{"jsonrpc":"2.0","method":"notifications/initialized"}' -TimeoutSec 20
    return $global:McpSid
}

function Mcp-Call {
    param([Parameter(Mandatory)][string]$Toolset,
          [Parameter(Mandatory)][string]$Tool,
          $Arguments = @{}, [int]$Id = 99, [int]$Timeout = 600)
    $payload = @{ jsonrpc='2.0'; id=$Id; method='tools/call';
                  params=@{ name='call_tool';
                            arguments=@{ toolset_name=$Toolset; tool_name=$Tool; arguments=$Arguments } }
                } | ConvertTo-Json -Depth 24 -Compress
    $r = Invoke-WebRequest -Uri $global:McpUri -Method Post -ContentType 'application/json' `
         -Headers (@{Accept='application/json, text/event-stream';'mcp-session-id'=$global:McpSid}) `
         -Body $payload -TimeoutSec $Timeout
    $j = $r.Content | ConvertFrom-Json
    if ($j.error) { $global:McpErr = $j.error.message; throw "MCP error: $($j.error.message)" }
    if ($j.result.content) { return $j.result.content[0].text }
    if ($j.result.structuredContent) { return ($j.result.structuredContent | ConvertTo-Json -Depth 24) }
    return $r.Content
}

function Get-ToolNames {
    param([Parameter(Mandatory)][string]$Toolset)
    $t = Mcp-Call -Toolset 'ToolsetRegistry.AgentSkillToolset' -Tool 'describe_toolset' `
                   -Arguments @{ toolset_name = $Toolset } -Timeout 180
    return ([regex]::Matches($t,'"name"\s*:\s*"([^"]+)"') |
            ForEach-Object { ($_.Groups[1].Value -replace '^.*\.','') } | Sort-Object -Unique)
}

<# Reads a log the editor still holds open for writing. #>
function Read-LiveLog {
    param([Parameter(Mandatory)][string]$Path)
    $fs = [System.IO.File]::Open($Path,'Open','Read','ReadWrite')
    try { $sr = New-Object System.IO.StreamReader($fs); return ($sr.ReadToEnd() -split "`r?`n") }
    finally { $fs.Dispose() }
}