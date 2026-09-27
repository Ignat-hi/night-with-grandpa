. E:\GNight\_staging\unreal_mcp_lib.ps1
$r = Invoke-UE 'editor_toolset.toolsets.blueprint.BlueprintTools' 'find_node_types' @{graph=@{refPath='/Game/GN_Character/BP_Threat.BP_Threat:EventGraph'}; type_id_filter='PrintString'; context_pins=@()}
[IO.File]::WriteAllText('E:\GNight\_staging\agent2\ps_raw.json', $r, (New-Object Text.UTF8Encoding $false))
$j = $r | ConvertFrom-Json
$j.returnValue[0] | Out-File 'E:\GNight\_staging\agent2\ps_typeid.txt' -Encoding utf8
Write-Output "written"
