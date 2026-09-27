. 'E:\GNight\_staging\unreal_mcp_lib.ps1'
$names = @(
  'EditorToolset.EditorAppToolset',
  'editor_toolset.toolsets.scene.SceneTools',
  'editor_toolset.toolsets.programmatic.ProgrammaticToolset',
  'editor_toolset.toolsets.blueprint.BlueprintTools',
  'editor_toolset.toolsets.object.ObjectTools',
  'editor_toolset.toolsets.asset.AssetTools',
  'editor_toolset.toolsets.actor.ActorTools',
  'AutomationTestToolset.AutomationTestToolset',
  'EditorToolset.LogsToolset',
  'PluginToolset.PluginToolset',
  'ConfigSettingsToolset.ConfigSettingsToolset',
  'ToolsetRegistry.AgentSkillToolset',
  'SemanticSearchToolset.SemanticSearchToolset',
  'editor_toolset.toolsets.skeletal_mesh.SkeletalMeshTools',
  'UMGToolSet.UMGToolSet',
  'editor_toolset.toolsets.primitive.PrimitiveTools',
  'editor_toolset.toolsets.material.MaterialTools',
  'editor_toolset.toolsets.static_mesh.StaticMeshTools'
)
$outDir = 'E:\GNight\_staging\toolsets'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
foreach ($n in $names) {
  $safe = $n -replace '[^A-Za-z0-9_.]', '_'
  $p = Join-Path $outDir "$safe.md"
  $txt = Invoke-UnrealMcp -Method 'tools/call' -Params @{ name='describe_toolset'; arguments=@{ toolset_name=$n } } -AsText
  $txt | Out-File -FilePath $p -Encoding utf8
  "WROTE $p len=$($txt.Length)"
}
