# q.ps1 - one-shot query wrapper.  Usage:
#   pwsh -File q.ps1 <toolset> <tool> '<json args>'
# Prints the raw text payload from the tool.
param(
  [Parameter(Mandatory=$true,Position=0)][string]$Toolset,
  [Parameter(Mandatory=$true,Position=1)][string]$Tool,
  [Parameter(Position=2)][string]$ArgsJson = '{}'
)
$ErrorActionPreference = 'Stop'
. E:\GNight\_staging\unreal_mcp_lib.ps1
$a = $ArgsJson | ConvertFrom-Json -AsHashtable
Invoke-UE $Toolset $Tool $a
