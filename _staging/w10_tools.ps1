param([string]$Toolset = 'editor_toolset.toolsets.scene.SceneTools')
$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'
if (-not (Connect-Mcp)) { Write-Output 'MCP NOT CONNECTED'; exit 1 }

$t = Mcp-Call -Toolset 'ToolsetRegistry.AgentSkillToolset' -Tool 'describe_toolset' `
        -Arguments @{ toolset_name = $Toolset } -Timeout 180
[System.IO.File]::WriteAllText('E:\GNight\_staging\w10_describe_scene.txt', [string]$t)
$names = [regex]::Matches([string]$t, '"name"\s*:\s*"([^"]+)"') |
         ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique
Write-Output "TOOLS IN $Toolset : $($names.Count)"
$names | ForEach-Object { Write-Output "  $_" }

Write-Output ""
$reg = Mcp-Call -Toolset 'ToolsetRegistry.AgentSkillToolset' -Tool 'list_toolsets' -Arguments @{} -Timeout 180
[System.IO.File]::WriteAllText('E:\GNight\_staging\w10_toolsets.txt', [string]$reg)
$ts = [regex]::Matches([string]$reg, '"([\w.]*(?:[Aa]ctor|[Ss]cene|[Ll]evel|[Oo]bject|[Ww]orld)[\w.]*)"') |
      ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique
Write-Output "TOOLSETS matching actor/scene/level/object/world : $($ts.Count)"
$ts | ForEach-Object { Write-Output "  $_" }
