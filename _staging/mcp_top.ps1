# mcp_top.ps1 -- call a TOP-LEVEL MCP tool (list_toolsets / describe_toolset /
# call_tool) by its real name.
#
# WHY THIS FILE EXISTS
# --------------------
# `_staging\mcp.ps1` only knows how to build `params.name = 'call_tool'`, i.e. it
# can only reach tools INSIDE a toolset. But `tools/list` on this bridge returns
# exactly three top-level tools, and two of them are the registry:
#
#   list_toolsets      describe_toolset      call_tool
#
# So `Mcp-Call -Toolset 'ToolsetRegistry.AgentSkillToolset' -Tool 'describe_toolset'`
# -- which is what `_staging\mcp.ps1:Get-ToolNames` and the pre-flight block in
# `run_level_pie.ps1` both do -- returns the string `Unknown tool
# describe_toolset`, and the pre-flight then reports "CaptureViewport not found",
# which is a FALSE NEGATIVE about a tool that exists and works. Measured
# 2026-10-04: two wrong readings in one session from the same wrong assumption.
#
# TWO MORE MEASURED RULES, both learned here
# ------------------------------------------
# * Toolset names are PLUGIN-PREFIXED and must be fully qualified. The served
#   list contains `ConfigSettingsToolset.ConfigSettingsToolset`,
#   `AutomationTestToolset.AutomationTestToolset`,
#   `EditorToolset.EditorAppToolset`, ... A short name is "Unknown toolset".
#   Note `AIModuleToolset` is NOT served at all: the only AIModule entry is
#   `aimodule_toolset.toolsets.behavior_tree.BehaviorTreeTools`, so there is no
#   perception inspector on this bridge.
# * A parameter must NOT be named `$Args` -- that collides with PowerShell's
#   automatic `$args` and the call fails with a conversion error that reads like
#   an MCP problem. Hence `-ToolArgumentsJson`.
#
# USAGE
#   pwsh -File E:\GNight\_staging\mcp_top.ps1 -Tool describe_toolset `
#        -ToolArgumentsJson '{"toolset_name":"EditorToolset.EditorAppToolset"}'
param(
  [Parameter(Mandatory = $true)][string] $Tool,
  [string] $ToolArgumentsJson = '{}',
  [int] $TimeoutSeconds = 180
)
$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'
$null = Connect-Mcp

$toolArgs = @{}
if ($ToolArgumentsJson -and $ToolArgumentsJson.Trim() -ne '{}') {
  $toolArgs = $ToolArgumentsJson | ConvertFrom-Json -AsHashtable
}

$payload = @{
  jsonrpc = '2.0'; id = 21; method = 'tools/call'
  params = @{ name = $Tool; arguments = $toolArgs }
} | ConvertTo-Json -Depth 16 -Compress

$response = Invoke-WebRequest -Uri $global:McpUri -Method Post -ContentType 'application/json' `
  -Headers (@{ Accept = 'application/json, text/event-stream'; 'mcp-session-id' = $global:McpSid }) `
  -Body $payload -TimeoutSec $TimeoutSeconds

$body = $response.Content
# The bridge answers text/event-stream for some calls and application/json for
# others on the SAME endpoint. Unwrap SSE when it is there.
if ($body -match '^event:') {
  $body = (($body -split "`n") | Where-Object { $_ -like 'data:*' } |
           ForEach-Object { $_.Substring(5).Trim() }) -join ''
}
$parsed = $body | ConvertFrom-Json
if ($parsed.result.content) { Write-Output $parsed.result.content[0].text }
else { Write-Output ($parsed | ConvertTo-Json -Depth 16) }
