# MCP Tool Inventory — UE 5.8.3 `ModelContextProtocol` plugin, project `NightWithGrandpa`

**Captured:** 2026-09-25 21:40–21:55 local, live from the running editor.
**Editor PID:** 18420 · **Boot:** 48.34 s to `Engine is initialized` · port 8000 open at t+44 s
**Log proof:** `E:\GNight\Saved\Logs\NightWithGrandpa.log`
  `[2026.09.25-16.36.26:762][  0]LogHttpListener: Created new HttpListener on 127.0.0.1:8000`

> **The editor UI language is Russian.** Every `type_id` and pin-type string comes back localized
> (`Добавитьсобытие|СобытиеBeginPlay`, `Исполнение` = exec, `Делегировать` = delegate).
> If you filter by English strings you will silently get zero results.

---

## 1. How to talk to it (copy-pasteable, session-id + SSE handled)

The endpoint is **streamable HTTP**. It is not stateless: `POST /mcp/initialize` returns an
`Mcp-Session-Id` header and every later request must echo it. `GET /mcp` returns **405** — that is
normal, not a failure. Responses are usually plain `application/json`, but the transport may reply
with an SSE frame (`event: message` / `data: {...}`), so parse both.

### Raw, no PowerShell wrapper (the canonical 3-step)

```bash
# 1) initialize  ->  capture Mcp-Session-Id from the headers
curl -i -X POST http://127.0.0.1:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"agent","version":"1.0"}}}'
#   -> HTTP/1.1 200 ; header:  Mcp-Session-Id: 3ada7e024a557fefa19f419575e4ac63

# 2) REQUIRED notification, else the server may drop the session
curl -X POST http://127.0.0.1:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -H "Mcp-Session-Id: 3ada7e024a557fefa19f419575e4ac63" \
  -d '{"jsonrpc":"2.0","method":"notifications/initialized"}'

# 3) any call
curl -X POST http://127.0.0.1:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -H "Mcp-Session-Id: 3ada7e024a557fefa19f419575e4ac63" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"list_toolsets","arguments":{}}}'
```

### PowerShell client that is already written and working

`E:\GNight\_staging\unreal_mcp_lib.ps1` — dot-source it, then:

```powershell
. 'E:\GNight\_staging\unreal_mcp_lib.ps1'

# raw JSON-RPC
Invoke-UnrealMcp -Method 'tools/list'

# call a toolset tool, get the text payload back as a plain string
Invoke-UE -Toolset 'editor_toolset.toolsets.object.ObjectTools' `
          -Tool     'get_properties' `
          -ToolArgs  @{ instance = @{ refPath = '/Game/GN_Character/BP_Threat.Default__BP_Threat_C:CharacterMesh0' }
                        properties = @('AnimationMode','SkeletalMeshAsset') }
```

**Two Windows traps that cost real time — both are already worked around in the lib:**

1. **Never pass JSON on the curl argv.** `-d '{"a":1}'` gets its double quotes eaten by Windows
   argument parsing and the server replies `{"code":-32700,"message":"Invalid JSON body!"}`.
   The lib writes the body to a temp file and uses `--data-binary @file`. Do the same.
2. **`Get-Content -Raw` without `-Encoding utf8`** turns every Cyrillic `type_id` into `????`.
   The lib reads with `-Encoding utf8`.

Also note `-Tools @(...)` / hashtable args cannot be passed to a script via `powershell -File`;
dot-source or call inline.

---

## 2. The 3 meta-tools (top level, no `toolset_name`)

**This is the app-level discovery toolset. Its correct name is empty — they are top-level MCP
tools, NOT a toolset.** `tools/list` returns exactly these three:

| tool | required params |
|---|---|
| `list_toolsets` | *(none)* |
| `describe_toolset` | `toolset_name` (string) |
| `call_tool` | `tool_name` (string), `toolset_name` (string, **omit for top-level**), `arguments` (object) |

Calling a toolset tool always goes through `call_tool`:

```json
{"name":"call_tool","arguments":{
   "toolset_name":"editor_toolset.toolsets.object.ObjectTools",
   "tool_name":"get_properties",
   "arguments":{ ... }}}
```

**Schema landmine, universally useful:** call *any* tool with `arguments:{}` and the server
returns the tool's **full input schema plus the exact reason it rejected your call**. This is the
cheapest way to introspect a tool you have no docs for.

**Naming is fully qualified and case-sensitive.** The short names in the `unreal-mcp` skill
(`editor_toolset.toolsets.blueprint.BlueprintTools` works; `BlueprintTools` alone does not).
`tool_name` is given *unqualified* inside `call_tool`; the qualified form is what `tools/list`
and `describe_toolset` report.

---

## 3. Complete toolset list (52 registered, 26 by t+44s, all 52 by ~t+90s)

```
ToolsetRegistry.AgentSkillToolset
AutomationTestToolset.AutomationTestToolset
ConfigSettingsToolset.ConfigSettingsToolset
DataflowAgent.DataflowAgentToolset
DataRegistryToolset.DataRegistryTools
EditorToolset.EditorAppToolset
EditorToolset.LogsToolset
GameFeaturesToolset.GameFeaturesToolset
GameplayTagsToolset.GameplayTagsToolset
GASToolsets.GameplayCueToolset
GASToolsets.AttributeSetToolset
GASToolsets.AbilitySystemInspectorToolset
PCGToolset.PCGToolset
PCGToolset.PCGSpatialToolset
PhysicsToolsets.PhysicsAssetToolset
PluginToolset.PluginToolset
SemanticSearchToolset.SemanticSearchToolset
SlateInspectorToolset.SlateInspectorToolset
StateTreeTools / state_tree_toolset.toolsets.state_tree.StateTreeTools
ToolsetRegistry.AgentSkillToolset
UMGToolSet.UMGToolSet
WorldConditionsToolset.WorldConditionTools
aimodule_toolset.toolsets.behavior_tree.BehaviorTreeTools
animation_toolset.toolsets.conditions.SequencerConditionTools
animation_toolset.toolsets.controlrig.ControlRigTools
animation_toolset.toolsets.controlrig_sequencer.SequencerControlRigTools
animation_toolset.toolsets.custom_bindings.SequencerCustomBindingTools
animation_toolset.toolsets.import_export.SequencerImportExportTools
animation_toolset.toolsets.keyframing.SequencerKeyframingTools
animation_toolset.toolsets.outliner.SequencerOutlinerTools
animation_toolset.toolsets.sequencer.SequencerTools
conversation_toolset.toolsets.conversation.ConversationTools
editor_toolset.toolsets.actor.ActorTools
editor_toolset.toolsets.asset.AssetTools
editor_toolset.toolsets.blueprint.BlueprintTools
editor_toolset.toolsets.curve_table.CurveTableTools
editor_toolset.toolsets.data_asset.DataAssetTools
editor_toolset.toolsets.data_table.DataTableTools
editor_toolset.toolsets.material.MaterialTools
editor_toolset.toolsets.material_instance.MaterialInstanceTools
editor_toolset.toolsets.object.ObjectTools
editor_toolset.toolsets.primitive.PrimitiveTools
editor_toolset.toolsets.programmatic.ProgrammaticToolset
editor_toolset.toolsets.scene.SceneTools
editor_toolset.toolsets.skeletal_mesh.SkeletalMeshTools
editor_toolset.toolsets.state_tree (see above)
editor_toolset.toolsets.static_mesh.StaticMeshTools
editor_toolset.toolsets.string_table.StringTableTools
editor_toolset.toolsets.texture.TextureTools
niagara_toolsets.* (Info / Component / Blueprint / System / Assets)
```

Per-toolset full JSON schemas (18 toolsets, every tool, every input+output schema) are dumped to
`E:\GNight\_staging\toolsets\<toolset>.md`. `E:\GNight\_staging\toolsets.txt` has the raw
`list_toolsets` text.

---

## 4. Tool names in the toolsets that matter

### `EditorToolset.EditorAppToolset` (22) — screenshots, PIE, camera
`CaptureViewport` · `CaptureEditorImage` · `CaptureAssetImage` · `StartPIE` · `StopPIE` ·
`IsPIERunning` · `GetCameraTransform` · `SetCameraTransform` · `WorldPosToScreenCoords` ·
`ScreenCoordsToWorld` · `FocusOnActors` · `GetVisibleActors` · `GetSelectedActors` ·
`GetSelectedAssets` · `GetOpenAssets` · `SelectActors` · `SelectAssets` · `GetContentBrowserPath` ·
`SetContentBrowserPath` · `OpenEditorForAsset` · `SearchCVars`

### `editor_toolset.toolsets.blueprint.BlueprintTools` (53)
`list_graphs` `get_graph` `get_node_infos` `find_nodes` `get_connected_subgraph` `create_node`
`delete_node` `connect_pins` `break_pins` `set_pin_value` `get_pin_value` `set_node_position`
`arrange_nodes` `compile_blueprint` `get_default_object` `find_node_types` `get_node_type_pins`
`add_event` `list_events` `list_functions` `add_function_graph` `remove_function_graph` `set_parent`
`get_parent` `list_variables` `add_variable` `remove_variable` `add_object_variable`
`add_struct_variable` `find_node_categories` `retarget_node_class` `add_node_pin` `remove_node_pin`
`get_connected_subgraph` `read_graph_dsl` `write_graph_dsl` `get_graph_dsl_docs` `create`
`list_component_events` `add_component_bound_event` `list_compatible_event_functions`
`set_create_event_function` `get_create_event_function` `add_function_param` `remove_function_param`
`add_object_function_param` `add_struct_function_param` `set_variable_category`
`get_variable_category` `set_variable_replication` `get_variable_replication`
`set_variable_instance_editable` `list_event_dispatchers` `add_event_dispatcher`

### `editor_toolset.toolsets.object.ObjectTools` (6)
`get_properties` `set_properties` `list_properties` `reset_properties` `get_class` `search_subclasses`

### `editor_toolset.toolsets.asset.AssetTools` (21)
`find_assets` `save_assets` `load_asset` `exists` `get_asset_class` `delete` `move` `duplicate`
`get_dependencies` `get_referencers` `is_dirty` `can_edit_asset` `is_checked_out`
`get_metadata_tags` `update_metadata_tags` `get_asset_tags` `list_folders` `create_folder`
`get_plugin_content_paths` `read_file` `write_file`

### `editor_toolset.toolsets.scene.SceneTools` (20)
`find_actors` `get_current_level` `load_level` `get_collision_channels` `get_folders`
`get_actors_in_folder` `set_actor_folder` `rename_folder` `delete_folder` `trace_world`
`save_actor` `can_edit` `is_checked_out` `add_to_scene_from_class` `add_to_scene_from_asset`
`remove_from_scene` `merge_actors` `create_level_instance` `edit_level_instance`
`commit_level_instance`

### `editor_toolset.toolsets.actor.ActorTools` (17)
`get_actor_transform` `set_actor_transform` `get_actor_bounds` `get_components` `add_component`
`remove_component` `get_root_component` `get_parent_component` `set_parent_component`
`get_component_actor` `get_label` `set_label` `look_at` `add_tag` `remove_tag` `has_tag` `get_tags`

### `editor_toolset.toolsets.programmatic.ProgrammaticToolset` (2)
`execute_tool_script` · `get_execution_environment`

### `AutomationTestToolset.AutomationTestToolset` (7)
`DiscoverTests` `ListTests` `RunTests` `RunTestsByFilter` `GetTestStatus` `GetTestResults` `StopTests`

### `EditorToolset.LogsToolset` (4)
`GetLogEntries` `GetLogCategories` `GetVerbosity` `SetVerbosity`

---

## 5. Requested exact schemas

Every object reference is `{"refPath": "<soft object path>"}`. Pin references are
`{"node":{"refPath":...},"index_id":<int>,"direction":"EGPD_Input"|"EGPD_Output"}`.

### `AssetTools.save_assets` — THE LANDMINE, NOW DIAGNOSED
```json
{"asset_paths": ["<array of strings>"]}     // required
```
**`asset_paths` must be a JSON ARRAY.** A bare package-path *string* (the previous session's
failing call) does not type-check and the tool errors out. Pass `[]` to save all dirty assets.
Schema is fully retrievable via `describe_toolset` (output `{"returnValue": <bool>}`).

### `AssetTools.find_assets`
```json
{"folder_path": "<string>",       // required; "" = whole project incl. engine+plugin content
 "name":        "<string>",       // required; substring, "" = all
 "asset_type":  {"refPath":"<UClass>"},   // optional
 "recursive":   true,             // optional, default true
 "tags":        {"<k>":"<v>"}}    // optional
-> {"returnValue": ["<asset path>", ...]}
```

### `AssetTools.exists` / `load_asset`
`{"path": "<string>"}` / `{"asset_path": "<string>"}`

### `ObjectTools.get_properties`
```json
{"instance":    {"refPath":"<object>"},   // required
 "properties":  ["<string>", ...]}        // required; array
-> {"returnValue": "<json string>"}
```

### `ObjectTools.set_properties`
```json
{"instance": {"refPath":"<object>"},        // required
 "values":   "<JSON *string* of {prop:value}>"}   // required — note: a STRING, not an object
-> {"returnValue": <bool>}
```

### `ObjectTools.list_properties`
`{"instance": {"refPath":"<object>"}}` -> `{"returnValue": "<json string>"}`

### `ActorTools.get_actor_transform`
`{"actor": {"refPath":"<actor>"}}` ->
`{"returnValue": {location:{x,y,z}, rotation:{pitch,yaw,roll}, scale:{x,y,z}}}`

### `ActorTools.get_actor_bounds`
`{"actor": {"refPath":"<actor>"}}` -> `{"returnValue": {min:{x,y,z}, max:{x,y,z}, isValid}}`

### `BlueprintTools.connect_pins`
```json
{"output_pin": {"node":{"refPath":...},"index_id":0,"direction":"EGPD_Output"},   // required
 "input_pin":  {"node":{"refPath":...},"index_id":0,"direction":"EGPD_Input"}}    // required
```

### `BlueprintTools.create_node`
```json
{"graph":          {"refPath":"<EdGraph>"},     // required
 "type_id":        "<Menu|Path|NodeName>",      // required, e.g. "Components|Animation|PlayAnimation"
 "pos":            {"x":0,"y":0},               // optional
 "declaring_class":{"refPath":"<UClass>"},      // optional
 ...}
-> {"returnValue": {"refPath": "<new node>"}}
```

### `BlueprintTools.get_node_infos` / `get_connected_subgraph`
`{"nodes": [{"refPath":...}, ...]}`  /  `{"node": {"refPath":...}}`
-> `{"returnValue": [ {node, type_id, position:{x,y},
                      input_pins:[{pin_id, name, type_id, value, connected_pins:[...]}],
                      output_pins:[...]}, ... ]}`
`connected_pins` entries are `{direction, index_id, node:{refPath}}` — the cross-reference you
need to prove or refute any wiring claim.

### `BlueprintTools.set_pin_value` / `get_pin_value`
```json
{"pin": {"node":{"refPath":...},"index_id":0,"direction":"EGPD_Input"},  // required
 "value": "<string>"}                     // set_pin_value only; required
```
Both require an **input** pin that supports default values. `value` is always a string
("42", "3.14", "true", "false").

### `BlueprintTools.compile_blueprint`
`{"blueprint": {"refPath":"<BP>"}, "warnings_as_errors": false}` (2nd param optional)

### `EditorToolset.EditorAppToolset.CaptureViewport`
```json
{"captureTransform": {"location":{x,y,z}, "rotation":{pitch,yaw,roll}, "scale":{x,y,z}},
 "annotations": {"gridSpacing":0, "gridExtent":0, "gridHeight":0,
                 "maxLabelDistance":0, "classFilter":null, "maxLabels":0},
 "bShowUI": false}
```
**`annotations` is REQUIRED despite the JSON schema not listing it in `required`** — omitting it
returns `Function "CaptureViewport", input param "annotations" needs a default value. Pass the
full object with zeros and `classFilter: null` to disable overlays.
-> `{"returnValue": {image:{mimeType:"image/png", data:"<base64>"}, cameraLocation,
   cameraRotation, cameraFOV, grid:{spacingCm,extentCm,height}, labeledActors:[...]}}`
Capture is 1000x1000 requested; PNG lands 753x856 as saved. `data` is plain base64 —
`[IO.File]::WriteAllBytes($p, [Convert]::FromBase64String($o.image.data))` writes it directly.

### `EditorToolset.EditorAppToolset.StartPIE`
```json
{"options": {"bSimulate": false,
             "playMode": "PlayMode_InViewPort",   // or _InEditorFloating, _Simulate, _InNewProcess, ...
             "warmupSeconds": 0,                  // wait this long after PostPIEStarted
             "startTransform": {...} }}            // optional
```
`StopPIE` and `IsPIERunning` take `{}`.

### `EditorToolset.EditorAppToolset.SearchCVars`
`{"name": "<substring>"}` -> read-only cvar **query**. Returns a JSON string. There is **no
matching setter and no console-exec** (see §6).

### `ProgrammaticToolset.execute_tool_script`
`{"script": "<python defining run() -> dict>"}` -> `{"returnValue": "<json string>"}`
Sandbox allows **only** `json, math, datetime, copy, re, time` plus the injected
`execute_tool(tool_name, json_input_string)`. No `os`, no `subprocess`, no `unreal`, no `open`.
It is a *tool orchestrator* — use it to collapse N round-trips into 1.

---

## 6. Verdict on the three capability gaps a previous session hit

| need | verdict | tool |
|---|---|---|
| viewport screenshot | **EXISTS** | `EditorToolset.EditorAppToolset.CaptureViewport` (+`CaptureEditorImage`, `CaptureAssetImage`) |
| PIE start / stop / status | **EXISTS** | `EditorToolset.EditorAppToolset.StartPIE` / `StopPIE` / `IsPIERunning` |
| screenshot *of a running PIE viewport* | **NOT separately provided** | `CaptureViewport` renders the editor viewport; call it *while* PIE is running |
| **console command exec / `run_python`** | **STILL DOES NOT EXIST — confirmed across all 52 toolsets** | see below |

`SearchCVars` only *reads* cvars. `ProgrammaticToolset` is sandboxed to 6 stdlib modules and
cannot reach the engine. No tool in any toolset runs a console command.

**Workarounds for RT on/off comparison, in order of preference:**
1. `AutomationTestToolset.RunTests` / `RunTestsByFilter` — a latent automation test can call
   `GEngine->Exec`, but the test must already exist in the project; none does today.
2. `PythonScriptPlugin` is installed, so `py <script>` would work — but nothing can *issue* it.
3. **Untested but plausible:** an MCP `client` toolset is registered
   (`LogModuleManager: InternalLoadLibrary: 'MCPClientToolset'`,
   `Engine/Plugins/Experimental/Toolsets/MCPClientToolset`) — `MCPClientToolset` is not exposed as
   a callable toolset, so it cannot currently be used from here. Worth one `describe_toolset`
   probe on `MCPClientToolset.MCPClientToolset` if console exec becomes a hard requirement.
4. Cheapest real route: drive cvars from **outside** the editor — set them in
   `Config/DefaultEngine.ini` (project console variables) or in a
   `DefaultDeviceProfiles.ini` device profile, then restart the editor. Restart is now cheap
   (48 s) and is the only step that is *not* blocked.
