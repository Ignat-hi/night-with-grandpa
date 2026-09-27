# eo.ps1 - Editor Owner helper (ASCII only). Dot-source this file.
. "$PSScriptRoot\unreal_mcp_lib.ps1"

$script:TS_SCENE = 'editor_toolset.toolsets.scene.SceneTools'
$script:TS_ACTOR = 'editor_toolset.toolsets.actor.ActorTools'
$script:TS_OBJ   = 'editor_toolset.toolsets.object.ObjectTools'
$script:TS_ASSET = 'editor_toolset.toolsets.asset.AssetTools'
$script:TS_BP    = 'editor_toolset.toolsets.blueprint.BlueprintTools'
$script:TS_APP   = 'EditorToolset.EditorAppToolset'

function Ue {
  param([string]$Toolset,[string]$Tool,[hashtable]$A=@{})
  Invoke-UE -Toolset $Toolset -Tool $Tool -ToolArgs $A
}

function Ref([string]$p) { return @{ refPath = $p } }
