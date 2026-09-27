# BP_WIRING_PLAN — next wave (editor OPEN)

Target: `BP_Threat` at `/Game/GN_Character/BP_Threat.BP_Threat`, graph `EventGraph`.
Toolset name is the **fully-qualified** string (see `RISKS.md` §R0).

**Target architecture — minimal, do NOT build a second parallel Switch.**
The graph already has a working `Event OnStateChanged → SwitchEnum_1 → 5×PlayAnimation` chain
(AF-2 in `ROOT_CAUSE.md`). It only needs an unconditional entry that feeds `SwitchEnum_1.Selection`
at spawn. Two options; **Option A is recommended**.

---

## 0. Tool signatures (verbatim from the BlueprintTools/ObjectTools describe dumps)

Source: `C:\Users\Ignat\AppData\Local\Temp\pi-mcp-output-yMl0j8\output-f8a92354.txt`
(79,480 B, 53 tools) + `tpdo.txt:4200-4252` (ObjectTools). `refPath` is a soft-object-path string.
Every tool returns `{"returnValue": ...}`; **`returnValue: null` means "call dispatched", NOT
"semantic success"** — `connect_pins` does not type-check pins (see AF-1). Always re-read.

### `connect_pins` — BlueprintTools
```json
{"output_pin":{"title":"PinID","type":"object","required":["direction","index_id","node"],
  "properties":{"direction":{"type":"string","enum":["EGPD_Input","EGPD_Output"]},
                "index_id":{"type":"integer"},
                "node":{"type":"object","required":["refPath"],
                        "properties":{"refPath":{"type":"string"}}}}},
 "input_pin":{ ...same PinID shape... }}
required: ["output_pin","input_pin"]
```
`output_pin` = **source**, `input_pin` = **destination**. A `PinID` = `{direction, index_id, node:{refPath}}`.

### `create_node` — BlueprintTools  (this is the "add_node" the brief means; **`add_node` does not exist**)
```json
{"graph":{"type":"object","required":["refPath"],"properties":{"refPath":{"type":"string"}}},
 "type_id":{"type":"string"},
 "pos":{"title":"IntPoint","type":"object","required":["x","y"],
        "properties":{"x":{"type":"integer"},"y":{"type":"integer"}}},
 "declaring_class":{"default":null,"type":"object","required":["refPath"],
                    "properties":{"refPath":{"type":"string"}}}}
required: ["graph","type_id","pos"]
```
Doc: *"Eg `'Development|PrintString'`, `'Utilities|Operators|Add'`, … an event like
`'AddEvent|EventBeginPlay'`, or a named custom event with `'AddEvent|Custom|MyEventName'`.
Only set `declaring_class` when you need to disambiguate nodes that share the same `type_id`."*

### `get_node_infos` — BlueprintTools
```json
{"nodes":{"type":"array","items":{"type":"object","required":["refPath"],
          "properties":{"refPath":{"type":"string"}}}}}
required: ["nodes"]
```
Returns per node: `output_pins[]` / `input_pins[]`, each with `value`, `connected_pins[]`,
`pin_id{direction,index_id,node.refPath}`, `type_id`, `name`; plus `position` and `type_id`.
`value` is the **default pin value** — that is how you read `NewAnimToPlay` and `bLooping`.

### `get_pin_value` / `set_pin_value` — BlueprintTools
```json
get:  {"pin": <PinID>}                                        required:["pin"]
set:  {"pin": <PinID>, "value":{"type":"string"}}              required:["pin","value"]
```
*"Must be an input pin that supports default values."* Object-reference format is
`"/Game/Path/To/Asset.Asset"`.

### `get_graph` / `list_graphs` / `get_default_object` / `compile_blueprint` — BlueprintTools
```json
list_graphs:      {"blueprint":{"refPath":str}}                                        required:["blueprint"]
get_graph:        {"blueprint":{"refPath":str}, "graph_name":{"type":"string"}}         required:["blueprint","graph_name"]
get_default_object:{"blueprint":{"refPath":str}}                                       required:["blueprint"]
compile_blueprint:{"blueprint":{"refPath":str}, "warnings_as_errors":{"type":"boolean","default":false}}
                                                                                       required:["blueprint"]
```

### `get_properties` / `set_properties` / `list_properties` / `reset_properties` — ObjectTools
```json
get_properties:  {"instance":{"refPath":str}, "properties":["str",...]}   required:["instance","properties"]
list_properties: {"instance":{"refPath":str}}                             required:["instance"]
set_properties:  {"instance":{"refPath":str}, "values":{"type":"STRING"}}  required:["instance","values"]
reset_properties:{"instance":{"refPath":str}, "properties":["str",...]}   required:["instance","properties"]
```
> **`set_properties.values` is a JSON-formatted STRING, not an object.** This caused 4 wasted
> calls on Sep 15 (`tpdo.txt:743,768,787,813` → *"input param `values` is required … but is
> missing"*). Correct shape:
> `{"instance":{"refPath":"…"},"values":"{\"AnimationMode\":\"AnimationSingleNode\"}"}`

### Supporting BlueprintTools
```json
find_nodes:   {"graph":{"refPath":str}, "title":{"type":"string"},
               "node_class":{"default":null, "refPath":str}, "entry_points_only":{"type":"boolean","default":false}}
              required:["graph","title"]      # "" title matches any
find_node_types: {"graph":{"refPath":str}, "type_id_filter":{"type":"string"},
                  "context_pins":[ <PinID>,... ]}  required:["graph","type_id_filter","context_pins"]
get_node_type_pins: {"graph":{"refPath":str}, "type_id":{"type":"string"}} required:["graph","type_id"]
get_connected_subgraph: {"node":{"refPath":str}}        required:["node"]   # whole reachable chain
break_pins:   {"output_pin":<PinID>, "input_pin":<PinID>}  required:["output_pin","input_pin"]
delete_node:  {"node":{"refPath":str}}                 required:["node"]
arrange_nodes:{"nodes":[{"refPath":str},...]}          required:["nodes"]
set_node_position: {"node":{"refPath":str}, "pos":{"x":int,"y":int}} required:["node","pos"]
add_event:    {"blueprint":{"refPath":str}, "event_name":{"type":"string"},
               "position":{"x":int,"y":int} (default {0,0})}  required:["blueprint","event_name"]
              # IDEMPOTENT — returns existing node if one with that name exists
```

### NOT IN DUMPS
- **`save_assets`** — toolset `editor_toolset.toolsets.asset.AssetTools` (from the real call at
  `tpdo.txt:2736`). Param name `asset_paths` (array of strings) is known from that call; it
  returned a *tool-level* error (`Asset does not exist: /Game/GN_Character/BP_Threat`), proving
  the tool name is right. **Full schema NOT IN DUMPS — discover at runtime** via
  `describe_toolset("editor_toolset.toolsets.asset.AssetTools")`.
- `find_assets` (used at `tpdo.txt:2898` to canonicalise paths) — **NOT IN DUMPS.**
- `get_actor_transform` — lives in `editor_toolset.toolsets.actor.ActorTools`, **NOT IN DUMPS.**

### Meta-tools (all toolsets)
```json
list_toolsets:     {}
describe_toolset:  {"toolset_name": "<FULLY-QUALIFIED name>"}
call_tool:         {"tool_name": str, "toolset_name": str (optional), "arguments": object (opt)}
```

---

## 1. MANDATORY — inspect current state FIRST (nothing else before this)

The Sep-15 session's 4 `connect_pins` calls were **never compiled and never saved**
(`tpdo.txt` ends at line 8923 mid-batch; no `compile_blueprint`, no `save_assets`). But the
asset on disk was rewritten **2026-09-25 20:01:22**, so an unlogged session touched it. The
graph's real contents are **unknown**. Assume nothing.

```
call_tool { toolset_name:"editor_toolset.toolsets.blueprint.BlueprintTools",
            tool_name:"list_graphs",
            arguments:{ blueprint:{ refPath:"/Game/GN_Character/BP_Threat.BP_Threat" } } }
```
Success = `EventGraph` present. (Expect also `UserConstructionScript` — confirmed in the asset
name table as `UserConstructionScript.K2Node_FunctionEntry_0`.)

```
call_tool { … BlueprintTools, tool_name:"get_graph",
            arguments:{ blueprint:{refPath:"/Game/GN_Character/BP_Threat.BP_Threat"},
                        graph_name:"EventGraph" } }
```
Success = a `refPath` for the graph. **That exact string is `GRAPH` for every later call.**

```
call_tool { … BlueprintTools, tool_name:"find_nodes",
            arguments:{ graph:GRAPH, title:"" } }
```
Success = the full node roster. Cross-check against the Sep-15 record
(`tpdo.txt:6960-6977`): `K2Node_Event_0/1/2/7/8/9`; `K2Node_SwitchEnum_1`; `K2Node_CallFunction_1..7`;
`K2Node_VariableGet_0..3`. **Any `K2Node_SwitchEnum_0`, `K2Node_SwitchEnum_2`, or
`K2Node_CallFunction_0` (GetThreatState) = debris from the dead session → see §6 rollback.**

```
call_tool { … BlueprintTools, tool_name:"get_connected_subgraph",
            arguments:{ node:{refPath:"/Game/GN_Character/BP_Threat.BP_Threat:EventGraph.K2Node_Event_0"} } }
```
If `K2Node_Event_0` is absent, substitute the BeginPlay node from `find_nodes`.
Success = BeginPlay plus everything reachable. **This is the authoritative connection map** —
it shows `connected_pins` on every pin, which is how you tell "wired" from "wired to the wrong pin".

```
call_tool { … BlueprintTools, tool_name:"get_node_infos",
            arguments:{ nodes:[ {refPath:…EventGraph.K2Node_SwitchEnum_1},
                               {refPath:…EventGraph.K2Node_CallFunction_1},
                               {refPath:…EventGraph.K2Node_CallFunction_2},
                               {refPath:…EventGraph.K2Node_CallFunction_3},
                               {refPath:…EventGraph.K2Node_CallFunction_4},
                               {refPath:…EventGraph.K2Node_CallFunction_5},
                               {refPath:…EventGraph.K2Node_CallFunction_7} ] } }
```
Success = for each PlayAnimation node, `input_pins[2].name=="NewAnimToPlay"` with
`value=="/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk.GN_Grandpa_Anim_GN_Endo_GN_Walk"` for
`_1/_2/_5`, `…_Charge…` for `_3`, `…_Grab…` for `_4`; and `input_pins[3].name=="bLooping"`
`value=="true"` for `_1/_2/_3/_5`, `"false"` for `_4`. **Record any deviation — that IS your
work list.** Also confirm `input_pins[0]` (`execute`) on `_1.._5` is fed by `SwitchEnum_1`
outputs 0..4 and that each `input_pins[1]` (`self`) is fed by a `K2Node_VariableGet`.

**Do not proceed past §1 with an unverified map. AF-1 shows one already-landed call put exec
into a `Selection` pin and returned `null`.**

---

## 2. The 5-state → 4-anim mapping

`EGNThreatState` is fixed by `Source/GrandpaNight/GNGameTypes.h:9-16`; there are **5** states and
**4** sequences (no `Retreat` or `Attack` sequence exists). `Idle` is therefore used by nothing
in the state chain.

> ### ⚠ PROPOSAL — not fact, not previously approved
> The task brief proposed `Wander→Idle`. **I recommend against it.** During `Wander` Grandpa is
> *almost always translating*: `GNThreat.cpp:219-234` issues `MoveToLocation` every tick the
> path-following component reports `Idle`, at `WanderSpeed = 170` cm/s. An Idle pose at
> 170 cm/s is exactly the skating artifact the previous session was trying to eliminate — the
> transcript reached the same conclusion at `tpdo.txt:2601` (*"the mesh walks around the park
> but plays the IDLE animation … static glide"*) and `tpdo.txt:2686`.
> **This table also matches the pin values already saved on disk** (`tpdo.txt:7680`:
> `_1 (Walk now), _2 (Walk), _3 (Charge), _4 (Grab), _5`). Reverting `_1` to `Idle` would
> re-introduce a fixed bug.

| State | Enum idx | `SwitchEnum_1` out pin | Call node | Anim sequence | `bLooping` | Why |
|---|---|---|---|---|---|---|
| Wander | 0 | `Wander` | `K2Node_CallFunction_1` | `GN_Grandpa_Anim_GN_Endo_GN_Walk` | `true` | constant translation @170 cm/s (`GNThreat.cpp:219-234`) |
| Stalk | 1 | `Stalk` | `K2Node_CallFunction_2` | `GN_Grandpa_Anim_GN_Endo_GN_Walk` | `true` | creeping @260 cm/s (`GNThreat.cpp:236-239`) |
| Charge | 2 | `Charge` | `K2Node_CallFunction_3` | `GN_Grandpa_Anim_GN_Endo_GN_Charge` | `true` | sprint @520 cm/s (`GNThreat.cpp:241-246`) |
| Attack | 3 | `Attack` | `K2Node_CallFunction_4` | `GN_Grandpa_Anim_GN_Endo_GN_Grab` | `false` | terminal lunge, one-shot (`GNThreat.cpp:130-138`) |
| Retreat | 4 | `Retreat` | `K2Node_CallFunction_5` | `GN_Grandpa_Anim_GN_Endo_GN_Walk` | `true` | fleeing @260 cm/s (`GNThreat.cpp:252-260`) |

Unused: `GN_Grandpa_Anim_GN_Endo_GN_Idle` — assign it to **nothing** in the state chain.

**AF-4 side-fix, same wave:** `K2Node_CallFunction_7` (driven by `Event OnScaredOff`, not by the
Switch) is pinned to `Idle`/`bLooping=true` (`tpdo.txt:7271-7275`) and must be re-pinned to
`Walk`/`true`, or the dedicated Retreat path will still skate.

---

## 3. Option A (RECOMMENDED) — one connection, reuse `SwitchEnum_1`

`SwitchEnum_1` already has 5 branches wired and already receives `NewState` from
`Event OnStateChanged` (`tpdo.txt:7005-7012`). The **only** missing piece is an exec source
that reaches it at spawn with the initial state.

**Simplest correct form — 2 steps, zero new Switch:**

**A1. Add a `GetThreatState` call node.**
```
call_tool { toolset_name:"editor_toolset.toolsets.blueprint.BlueprintTools",
            tool_name:"find_node_types",
            arguments:{ graph:GRAPH, type_id_filter:"GetThreatState", context_pins:[] } }
```
Success = a `type_id` containing `GetThreatState`. **If this returns nothing, STOP and fall back
to Option B** — do not guess a `type_id`.

```
call_tool { … BlueprintTools, tool_name:"create_node",
            arguments:{ graph:GRAPH, type_id:"<type_id from A1>",
                        pos:{ x:-400, y:0 } } }
```
Success = returns the new node refPath, e.g. `…:EventGraph.K2Node_CallFunction_8`.
(`GetThreatState` is `BlueprintPure` — `GNThreat.h:81-82` — so it has **no exec output**.)

**A2. Wire BeginPlay → GetThreatState → SwitchEnum_1.Selection.**
```
call_tool { … BlueprintTools, tool_name:"connect_pins",
  arguments:{ output_pin:{ direction:"EGPD_Output", index_id:0, node:{refPath:GETSTATE} },
              input_pin:{ direction:"EGPD_Input",  index_id:1, node:{refPath:"/Game/GN_Character/BP_Threat.BP_Threat:EventGraph.K2Node_SwitchEnum_1"} } } }
```
> `SwitchEnum_1.input 1` is `Selection`. **Writing here BREAKS the existing
> `Event_7.NewState → SwitchEnum_1.Selection` link.** That is intentional and correct: after this,
> `Selection` is driven by the live state read at BeginPlay. Later transitions keep arriving via
> `Event OnStateChanged` → `SwitchEnum_1.execute` **only if you also do A3**. Read §3 note.

```
call_tool { … BlueprintTools, tool_name:"connect_pins",
  arguments:{ output_pin:{ direction:"EGPD_Output", index_id:1, node:{refPath:"/Game/GN_Character/BP_Threat.BP_Threat:EventGraph.K2Node_Event_0"} },
              input_pin:{ direction:"EGPD_Input",  index_id:0, node:{refPath:SWITCH1} } } }
```
> `SwitchEnum_1.input 0` is `execute`. **`Event_0` output index 1 is `then`.** This is the exact
> call AF-1 says the dead session got wrong (it used `index_id: 1` on the input — the `Selection`
> pin). **Assert `index_id: 0` on the input side.**

> ### ⚠ Two exec sources on one node
> After A3, `SwitchEnum_1.execute` has **two** sources (`Event_7.then` and `Event_0.then`). A UE
> exec input holds one link, so **A3 will silently break A2.** Options:
> - **A-alt (recommended):** skip A2's exec wire entirely — do **A1**, then **A3-replace**: break
>   `Event_7.then → SwitchEnum_1.execute` with `break_pins`, then connect `Event_0.then →
>   SwitchEnum_1.execute`. `Event_7.NewState → Selection` is then orphaned but harmless. Net:
>   BeginPlay is the sole driver; later transitions rely on A2's live `GetThreatState` read only
>   at spawn — **so later state changes would no longer change the anim.** ✗ Not acceptable.
> - **A-final (RECOMMENDED, 3 sources, 1 target — use a `Switch` on the *event* instead):** keep
>   `Event_7 → SwitchEnum_1` fully intact, and add a **second, independent** chain for spawn only.
>   That is Option B below. It is the reason Option B is actually the cleaner architecture.

**Revised recommendation: execute Option B.** Option A cannot cleanly give one node two exec
sources in Blueprint, and any single-source variant loses either the initial anim or the
transitions. Option B keeps the two triggers on separate exec targets.

## 4. Option B (EXECUTE THIS) — parallel spawn-only chain, reusing the 5 PlayAnimation nodes

Keeps `Event_7 → SwitchEnum_1 → _1.._5` untouched for transitions, and adds a *second* path
that fires once at BeginPlay. The two never collide because each PlayAnimation node's `execute`
pin is fed by whichever switch ran last — a PlayAnimation node has no memory of the previous
caller, so re-firing is harmless.

**B1. Create the state reader.**
```
find_node_types { graph:GRAPH, type_id_filter:"GetThreatState", context_pins:[] }
create_node     { graph:GRAPH, type_id:"<from B1 search>", pos:{x:-400,y:0} }
```
Expect `…:EventGraph.K2Node_CallFunction_8`. Call it **`GETSTATE`**.

**B2. Create the switch.** The recorded working type_id is
`Утилиты|Контрольисполнения|Switch|SwitchonEGNThreatState` (`tpdo.txt:7246`, Cyrillic —
`Утилиты`=Utilities, `Контрольисполнения`=FlowControl). Confirm it still resolves before use:
```
find_node_types { graph:GRAPH, type_id_filter:"SwitchonEGNThreatState", context_pins:[] }
```
```
create_node { graph:GRAPH, type_id:"<exact string returned>",
              pos:{x:0,y:0}, declaring_class:{refPath:"/Script/GrandpaNight.GNThreat"} } }
```
`declaring_class` disambiguates the enum owner. Expect `…:EventGraph.K2Node_SwitchEnum_0`
(or `_2`). Call it **`SWITCHNEW`**.
Verify it has 7 inputs (execute, Selection, 5 branches) and 5 named branch outputs:
```
get_node_type_pins { graph:GRAPH, type_id:"<same type_id>" }
```
**If the new switch does not expose outputs named `Wander/Stalk/Charge/Attack/Retreat`, its
`Selection` enum property is unset — `set_pin_value { pin:{EGPD_Input, index_id:1, SWITCHNEW},
value:"Wander" }` then re-read with `get_pin_value`.** (A switch with an unconfigured enum
degrades to a pass-through; this is the classic silent failure.)

**B3. The 7 connections — issue in this order, one per call, sequentially.**
The tool executes on the game thread serially; never overlap calls.

| # | `output_pin` (source) | `input_pin` (destination) | Note |
|---|---|---|---|
| 1 | `GETSTATE` out `index_id:0` (return value) | `SWITCHNEW` in `index_id:1` (**Selection**) | pure node has no exec |
| 2 | `Event_0` out `index_id:1` (`then`) | `SWITCHNEW` in `index_id:0` (**execute**) | **the AF-1 bug — must be 0** |
| 3 | `SWITCHNEW` out `index_id:0` (`Wander`) | `K2Node_CallFunction_1` in `index_id:0` (`execute`) | replaces `SwitchEnum_1`'s link |
| 4 | `SWITCHNEW` out `index_id:1` (`Stalk`) | `K2Node_CallFunction_2` in `index_id:0` | replaces |
| 5 | `SWITCHNEW` out `index_id:2` (`Charge`) | `K2Node_CallFunction_3` in `index_id:0` | replaces |
| 6 | `SWITCHNEW` out `index_id:3` (`Attack`) | `K2Node_CallFunction_4` in `index_id:0` | replaces |
| 7 | `SWITCHNEW` out `index_id:4` (`Retreat`) | `K2Node_CallFunction_5` in `index_id:0` | replaces |

> **Connections 3-7 re-point the 5 PlayAnimation nodes from `SwitchEnum_1` to `SWITCHNEW`.**
> That is intentional and is the whole point: `SWITCHNEW` is now driven by BeginPlay, and since
> it reads the **live** state via `GetThreatState`, re-pointing loses nothing — but only if
> connection 1 and 2 both landed. If you stop early, the graph is broken.
> **Mitigation: issue all 7, then `get_node_infos` all 7 nodes and confirm before compiling.**

Fully expanded form of connection 2 (the critical one):
```json
{"output_pin":{"direction":"EGPD_Output","index_id":1,
               "node":{"refPath":"/Game/GN_Character/BP_Threat.BP_Threat:EventGraph.K2Node_Event_0"}},
 "input_pin":{"direction":"EGPD_Input","index_id":0,
              "node":{"refPath":"<SWITCHNEW refPath>"}}}
```
toolset `editor_toolset.toolsets.blueprint.BlueprintTools`, tool `connect_pins`.

**B4. Re-verify all 5 branches landed.**
```
get_node_infos { nodes:[ GETSTATE, SWITCHNEW, _1, _2, _3, _4, _5 ] }
```
Success = `SWITCHNEW.input 0.connected_pins` contains `Event_0`; `SWITCHNEW.input 1.connected_pins`
contains `GETSTATE`; outputs 0-4 each name a `CallFunction_N.input 0`.

**B5. Pin values** — only if §1 showed deviations. Do **not** blindly re-set.
```
set_pin_value { pin:{ direction:"EGPD_Input", index_id:2, node:{refPath:…K2Node_CallFunction_1} },
                value:"/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk.GN_Grandpa_Anim_GN_Endo_GN_Walk" }
```
Repeat for `_2`,`_5` → `…_Walk`; `_3` → `…_Charge`; `_4` → `…_Grab`. Then
```
set_pin_value { pin:{direction:"EGPD_Input", index_id:3, node:{refPath:…K2Node_CallFunction_4}}, value:"false" }
```
and `"true"` for `_1`,`_2`,`_3`,`_5`,`_7`. **AF-4:** also set `_7` pin 2 → `…_Walk` and pin 3 → `true`.

**B6. `AnimationMode` — OPTIONAL, do last.** Per AF-3 there is **no AnimBP and none is needed**;
`PlayAnimation` forces `AnimationSingleNode` itself. Set it only as belt-and-braces:
```
call_tool { toolset_name:"editor_toolset.toolsets.object.ObjectTools", tool_name:"get_properties",
  arguments:{ instance:{ refPath:"/Game/GN_Character/BP_Threat.BP_Threat:Default__BP_Threat_C" },
              properties:["AnimationMode"] } }
```
Confirm the exact CDO refPath with `get_default_object { blueprint:{refPath:"/Game/GN_Character/BP_Threat.BP_Threat"} }`
first, and enumerate with `list_properties` — **do not guess the path** (the UMGToolSet rule in
the `unreal-mcp` skill: *"Property names vary per class and CANNOT be guessed"*). The
`AnimationMode` read on a live PIE instance worked at `tpdo.txt:5358-5366`, so the property
exists and is top-level (not nested). Its sibling `AnimationData` **is** a struct and returns
as a sub-object — that is where `animToPlay` lives. Write only via the string form:
```
set_properties { instance:{refPath:"<CDO>"}, values:"{\"AnimationMode\":\"AnimationSingleNode\"}" }
```
Skip on any error; it is not required for the fix.

**B7. Compile — NEVER DURING LIVE PIE.**
```
call_tool { toolset_name:"EditorToolset.EditorAppToolset", tool_name:"IsPIERunning", arguments:{} }
```
If `true` → `StopPIE` **first**. The Sep-15 Ensure at `GNThreat.cpp:51` was caused by compiling
during live PIE (`tpdo.txt:2841-2858`).
```
call_tool { toolset_name:"editor_toolset.toolsets.blueprint.BlueprintTools",
            tool_name:"compile_blueprint",
            arguments:{ blueprint:{refPath:"/Game/GN_Character/BP_Threat.BP_Threat"},
                        warnings_as_errors:false } }
```
Success = `returnValue: null` **and** no compiler errors in the log. Then read the log for
`LogBlueprint` / `Error` entries — `null` alone is not proof.

**B8. Save.**
```
call_tool { toolset_name:"editor_toolset.toolsets.asset.AssetTools", tool_name:"save_assets",
            arguments:{ asset_paths:["/Game/GN_Character/BP_Threat"] } }
```
Success = `returnValue` with no `Asset does not exist` error. **If that error appears, the bare
package path is wrong** — this exact failure is recorded at `tpdo.txt:2737` and was never
resolved. Try, in order: `"/Game/GN_Character/BP_Threat.BP_Threat"`, then
`find_assets` for `BP_Threat` to obtain the canonical path (**`find_assets` is NOT IN DUMPS** —
discover via `describe_toolset` on AssetTools). Confirm the write by checking the file mtime
outside the editor.

---

## 5. PIE verification — must distinguish "animating" from "gliding"

**Probe (decisive, no eyes needed).** Start PIE, select the threat, then:
```
get_properties {
  instance:{ refPath:"/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0.CharacterMesh0" },
  properties:["AnimationData","AnimationMode","bEnableAnimation","SkeletalMesh","GlobalAnimRateScale"] }
```
> Note the level lives at `/Game/GrandpaNight/Maps/L_ParkNight` (**not** `/Game/GN_Character`),
> and the actor is `BP_Threat_C_0` (confirmed in `Research\.actors_raw.txt`).
> `bAnimationRunning` and `AnimScriptInstance` **cannot be read** — they errored on Sep 15
> (`tpdo.txt:5368-5372`). Do not include them.

**PASS requires BOTH:**
1. `AnimationData.animToPlay` != `"None"` — the Sep-15 failure signature was
   `{"animToPlay":"None", …}` (`tpdo.txt:5403`)
2. `AnimationMode` == `"AnimationSingleNode"` — proof `PlayAnimation` executed
   (`PlayAnimation` sets this; the `AnimationBlueprint` reading was the tell)

`bSavedPlaying:true` and `bSavedLooping:true` are **already true in the broken state** and prove
nothing (`tpdo.txt:5403`) — ignore them.

**Walking proof (frame pairs).** The old run used 0.7 s pairs and got 0.02-0.96 % changed pixels —
indistinguishable from a static pose. Use a stricter test:
- Capture 3 frames at **1.0 s** intervals with the camera **locked** (same `SetCameraTransform`
  each time, threat centred).
- Threshold: **>3 %** changed pixels in the threat's bounding band, and the changed-pixel
  **centroid must stay centred** (translation alone shifts the silhouette edge outward; limb
  motion changes pixels *inside* the silhouette).
- Report the band pixel count so the percentage is interpretable — 189/19656 was ambiguous
  because the threat's true silhouette size was never measured (`tpdo.txt:2334-2341`).
- Cross-check: log `get_actor_transform` for `BP_Threat_C_0` at t0/t1. Movement is real
  (319 cm / 10 s baseline) and independent, so a *moving* actor with *<3 %* interior change is
  a confirmed glide.

**Then eyes — by the main thread's native vision, not `ask-eyes.ps1`.** Frame the mesh tight and
look for limb displacement between frames. The old VLM path repeatedly mis-aimed and returned
`NOT VISIBLE`; that tooling problem is fixed and `ask-eyes.ps1` is off-limits.

**Negative test (proves the fix is load-bearing):** in the same PIE session, confirm
`animToPlay` is non-None *at spawn* (t≈0), before any state transition. That is the exact gap
`SetState(Wander)`'s early return leaves.

---

## 6. ROLLBACK

### 6.0 Immediate safety net — **already done**
`backup\BP_Threat.uasset.20260925-200122` is a byte-identical copy of the pre-change asset
(SHA256 `8ED31DB6EAACFD344E197A1755FF975AC9F52FD0B0AC4022BA1892D14B077FB9`, 79,202 B, asset mtime
2026-09-25 20:01:22). Restoring is a file copy with the editor **closed**:
```powershell
Copy-Item "E:\GNight\_staging\animfix\backup\BP_Threat.uasset.20260925-200122" `
          "E:\GNight\Content\GN_Character\BP_Threat.uasset" -Force
```
This is the fastest, most complete rollback available. Reopen the editor afterwards.

### 6.1 Graph-level rollback (editor open, asset still healthy)
- `break_pins { output_pin:<X out>, input_pin:<Y in> }` to detach a specific link.
- `delete_node { node:{refPath:<orphan>}}` to drop debris from the dead session
  (`K2Node_SwitchEnum_0` / `_2`, `K2Node_CallFunction_0`).
- **Do not delete `SwitchEnum_1` or `CallFunction_1..7`** — they carry the working chain and the
  anim-asset pin values. Re-wiring 5 pin values costs 6 calls; restoring from backup costs a
  restart.
- If the graph is unrescuable mid-session: `read_graph_dsl` / `write_graph_dsl` exist but
  `read_graph_dsl` returned empty on Sep 15 (`tpdo.txt:7832-7833`) — **treat as unreliable.**

### 6.2 Corrupted asset
1. Close the editor.
2. Restore from `backup\BP_Threat.uasset.20260925-200122` (§6.0). **Primary recovery.**
3. Reopen, verify the graph via §1, then redo §3-§4 from a known state.
4. `Content/` is not a git repo — there is no `git checkout`. The backup is the only restore point.

### 6.3 Should we rehearse in a duplicated scratch asset? — **NO. Wire in place.**

Considered and rejected, with reasons:
- **A scratch BP cannot be PIE-verified.** `L_ParkNight` holds a placed `BP_Threat_C_0`. Wiring
  `BP_Threat_Scratch` proves nothing until the level actor's class is swapped — and `Content/`
  is off-limits to me, so the rehearsal would be unverifiable *and* would require edits I am
  forbidden to make. A rehearsal you cannot test is not a rehearsal.
- **It doubles the graph surgery.** Every `connect_pins` would be issued twice; the AF-1 pin-index
  trap would have to be dodged twice.
- **The backup already de-risks it completely.** A byte-identical copy is a *stronger* guarantee
  than a scratch asset, because restore is a file copy rather than a re-derivation.
- **Wiring in place is only 2 node creations + 7 connections**, all of them individually
  reversible with `break_pins`, followed by a `get_node_infos` audit before any compile. A compile
  that produces errors is **not saved** until `save_assets`, so a bad graph can simply be
  abandoned in memory and re-done.

**The one rule that replaces the rehearsal: do not call `save_assets` until `compile_blueprint`
returns clean *and* `get_node_infos` confirms all 7 links on the right pins.**
