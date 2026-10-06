# w10_probe_tools.ps1 -- find which tool names this bridge actually exposes.
#
# WHY THIS EXISTS INSTEAD OF A DISCOVERY CALL
# ===========================================
# mcp.ps1's Get-ToolNames assumes describe_toolset lives on ToolsetRegistry.AgentSkillToolset.
# On this session that toolset answers "Unknown tool describe_toolset", so the documented discovery
# channel is unavailable and the probe has to be direct. Probing by CALLING and reading the
# "Unknown tool X" reply is a legitimate instrument here: the error names the tool, so a miss is
# unambiguous and a hit is a real success. I record the misses rather than discarding them,
# because a list of what is ABSENT is also evidence (e.g. that there is no screenshot tool on the
# actor toolset, which bears directly on JOB 2).
$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'
if (-not (Connect-Mcp)) { Write-Output 'MCP NOT CONNECTED'; exit 1 }

$CANDIDATES = @(
  @{ ts = 'editor_toolset.toolsets.scene.SceneTools';       tools = @(
      'list_actors','get_all_actors','find_actors','get_actors','enumerate_actors',
      'get_current_level','load_level','get_level_bounds','get_world_bounds','capture_viewport') },
  @{ ts = 'editor_toolset.toolsets.actor.ActorTools';        tools = @(
      'get_actor_bounds','find_actors','list_actors','get_all_actors','spawn_actor',
      'delete_actor','set_actor_transform','get_actor_transform','get_actor_property',
      'set_actor_property','get_components','capture_viewport','take_screenshot') },
  @{ ts = 'editor_toolset.toolsets.object.ObjectTools';      tools = @(
      'get_properties','set_properties','get_property','list_properties') },
  @{ ts = 'EditorToolset.EditorAppToolset';                  tools = @(
      'CaptureViewport','TakeScreenshot','get_all_tools','list_tools') }
)

foreach ($c in $CANDIDATES) {
    Write-Output ""
    Write-Output "=== $($c.ts) ==="
    foreach ($tn in $c.tools) {
        $res = $null
        try { $res = Mcp-Call -Toolset $c.ts -Tool $tn -Arguments @{} -Timeout 60 -Id 77 }
        catch { $res = "EXC " + $_.Exception.Message }
        $s = [string]$res
        $unknown = ($s -match 'Unknown tool')
        $verdict = if ($unknown) { 'MISS' } else { 'HIT ' }
        $short = if ($s.Length -gt 150) { $s.Substring(0,150) } else { $s }
        Write-Output ("  {0} {1,-22} {2}" -f $verdict, $tn, $short.Replace("`r",' ').Replace("`n",' '))
    }
}
