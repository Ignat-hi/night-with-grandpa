# RISKS — anim fix, next wave

Ranked worst-first. R0 is the one that silently wastes an entire wave.

---

## R0 — CRITICAL. Toolset names: the skill is wrong, the dumps are right

The `unreal-mcp` skill documents call shape as:
```json
{ "toolset_name": "ActorTools", "tool_name": "get_selected_actors", "arguments": {} }
```
and lists toolsets as `ActorTools`, `BlueprintTools`, `ObjectTools`, `EditorAppToolset`.

**The real names are fully qualified.** Every call recorded in `tpdo.txt` used e.g.
`editor_toolset.toolsets.blueprint.BlueprintTools`, `editor_toolset.toolsets.object.ObjectTools`,
`editor_toolset.toolsets.asset.AssetTools`, `editor_toolset.toolsets.actor.ActorTools`.
A short name will not resolve and will burn the wave.

**The one exception, confirmed twice:** PIE/screenshot tools use `EditorToolset.EditorAppToolset`
(`Research\.mcp_app_toolset.json` toolset `name` field, and the working `StopPIE` call at
`tpdo.txt:7928`). Note this is **not** `editor_toolset.toolsets.editor.EditorAppToolset`, and
`editor_toolset.toolsets.editor.EditorTools` is a *different* toolset. Do not guess which form
`EditorAppToolset` takes — `list_toolsets` first.

**Mitigation:** call `list_toolsets` as the very first action and use the strings it returns
verbatim. Treat every name in this document as a hypothesis to confirm.

## R1 — CRITICAL. The four "landed" connections contain a wrong-pin bug

`connect_pins` **does not type-check** and returns `{"returnValue": null}` regardless. One of the
four landed calls put `Event_0.then` (an exec pin) into `SwitchEnum_0.input index_id 1`, which
is `Selection`, not `execute` (`index_id 0`). The subsequent call overwrote it as a side effect,
leaving the new switch with **no exec source**. Two other calls re-pointed `CallFunction_1/2`
`execute` away from the working `SwitchEnum_1` — a UE exec input holds one link, so that is a
regression.

Full detail in `ROOT_CAUSE.md` AF-1. **Consequence: do not "finish the batch"** — resuming at
connection 5 assumes a sound base that does not exist. Re-inspect first (`BP_WIRING_PLAN.md` §1).

## R2 — HIGH. The on-disk graph is from an unlogged session

`Content\GN_Character\BP_Threat.uasset` mtime is **2026-09-25 20:01:22**, but `tpdo.txt` is the
Sep-15 transcript and its last four `connect_pins` calls were never compiled or saved. A session
exists that is not in the evidence. The real node set — does `SwitchEnum_0`/`_2` and
`CallFunction_0` (GetThreatState) exist as debris? is `Event_0` still unconnected? — is **unknown**.

The asset name table contains only `K2Node_SwitchEnum`, `K2Node_CallFunction`,
`K2Node_VariableGet`, `K2Node_Event_0/1/2`, `K2Node_Event_NewState`,
`K2Node_SwitchEnum_CmpSuccess` and no numbered `CallFunction_N`/`SwitchEnum_N` object names.
That is **not** evidence of absence: UE strips trailing digits from name-table entries, so
numbered object names are unrecoverable this way. This is exactly why §1 inspection is mandatory.

## R3 — HIGH. Compile failure from half-wired pins

Connections 3-7 in Option B re-point the five `PlayAnimation` nodes. If the wave dies after #3,
the graph is broken: `Wander` animates, `Stalk/Charge/Attack/Retreat` are orphaned from
`SwitchEnum_1` and driven by a switch with no exec. A Blueprint exec pin holding a link from a
node that can never execute compiles **cleanly** and fails only at runtime — the compiler will
not save you.

**Mitigation:** issue all 7, then `get_node_infos` on all 7 nodes, confirm, *then* compile.
`compile_blueprint` does not save — `save_assets` does. A failed wave that never calls
`save_assets` leaves the asset untouched.

## R4 — HIGH. Losing the saved Walk pin values

`_1`, `_2`, `_5` were set to `Walk` on Sep 15 and saved (asset rewritten Sep 25). Those values
are the *only* record of the fix for the "Wander/Stalk/Retreat play Idle → static glide" bug
(`tpdo.txt:2601`, `2686`). A bad recompile, a failed `save_assets` path, or a graph rebuild can
revert them to `Idle`, silently restoring an older bug that looks like a *new* one.

**Mitigation:** read the values in §1 and write them into the plan before touching anything. They
are re-settable with 6 `set_pin_value` calls if lost. **Do not** re-pin from memory — the
byte-level backup (SHA256 verified) is the ground truth.

## R5 — HIGH. `save_assets` path format is unresolved and its schema is NOT in the dumps

`tpdo.txt:2737`, verbatim:
```
save_assets {"asset_paths":["/Game/GN_Character/BP_Threat"]}
→ Error: Asset does not exist: /Game/GN_Character/BP_Threat
```
The same call reportedly worked in an earlier session (`tpdo.txt:2850`), and the cause was never
found — the session moved on to the Ensure. Candidates: object path
(`/Game/GN_Character/BP_Threat.BP_Threat`) or a path resolved via `find_assets`.
`save_assets` belongs to `editor_toolset.toolsets.asset.AssetTools`, which is **not** in either
JSON dump, so the full schema is unknown. `find_assets` is likewise undocumented in the dumps.

**Mitigation:** `describe_toolset("editor_toolset.toolsets.asset.AssetTools")` early, capture the
schema, and confirm the write by file mtime from outside the editor. If save keeps failing, the
graph work is still valid in memory — export the DSL or finish and save from the editor UI.

## R6 — MEDIUM. `AnimationMode` vs "no AnimClass" — a false contradiction

Tempting to read `AnimationMode=AnimationBlueprint` as "an AnimBP must be assigned". It is not:
`EAnimationMode::AnimationBlueprint` is enum value 0, the `USkeletalMeshComponent` CDO default.
**No AnimBP asset exists** — `Content/GN_Character` holds only the skeletal mesh, skeleton,
physics asset, and 4 AnimSequences; a recursive `*Anim*` scan of all of `Content/` returns only
those four. The transcript spiralled on this repeatedly (`tpdo.txt:5779-5821`, `6399-6406`,
`6602-6607`) before landing on the right note at `5819-5821`.

**Consequence:** this is **not** a second defect. `PlayAnimation()` sets
`AnimationSingleNode` itself. Setting `AnimationMode` in the BP is optional belt-and-braces —
do it last, and skip it entirely if it errors. `bSavedPlaying:true`/`bSavedLooping:true` were
**already true in the broken state** (`tpdo.txt:5403`) — they are not signal.

## R7 — MEDIUM. Property paths must be discovered, not guessed

`get_properties` rejects the whole call if **any** name is unreadable: `bAnimationRunning` and
`AnimScriptInstance` errored and took the rest of the batch down with them (`tpdo.txt:5368-5372`).
`set_properties.values` is a **JSON string**, not an object — four calls were lost to that
(`tpdo.txt:743, 768, 787, 813`). The `unreal-mcp` skill states the rule for UMG, and it holds
here: **property names vary per class and cannot be guessed; run `list_properties` first.**

Also note `AnimationData` is a **struct** and comes back as a sub-object (that is where
`animToPlay` lives), whereas `AnimationMode` is top-level. They are addressed differently.

## R8 — MEDIUM. Nested-menu path confusion

The level is `/Game/GrandpaNight/Maps/L_ParkNight` — **not** under `/Game/GN_Character`. The
threat actor is `BP_Threat_C_0` (`Research\.actors_raw.txt`), and the PIE world is prefixed
`UEDPIE_0_`. A probe built with the non-PIE path reads a stale or missing object and looks like
an anim failure.

## R9 — MEDIUM. The `IsAlreadyBound` guard is uncompiled and can re-fire the Ensure

`GNThreat.cpp:51-57` (mtime 2026-09-15 10:10:47) has never been built. Until the UBT build lands,
`BeginPlay` still calls a bare `AddDynamic` at what is now line 56. The Sep-15 crash
(`Ensure condition failed: InvocationList[ CurFunctionIndex ] != InDelegate`,
`ScriptDelegates.h:1551`, stack through `AGNThreat::BeginPlay()`) fires when a BP is recompiled
while PIE is live and the actor is re-instanced. That is a **crash**, not an anim bug, but it
will kill the session mid-wave.

**Mitigation — non-negotiable order:** `IsPIERunning` → `StopPIE` → `compile_blueprint` →
`save_assets` → `StartPIE`. Never compile during a live session.

## R10 — MEDIUM. Two PlayAnimation nodes may fight over the Retreat state

`K2Node_CallFunction_7` is driven by `Event OnScaredOff` and is pinned to `Idle`
(`tpdo.txt:7271-7275`), while `SwitchEnum_1.Retreat → CallFunction_5` is pinned to `Walk`. Both
fire on retreat. If `_7` is left on `Idle`, Grandpa will sometimes skate away at 260 cm/s
(`GNThreat.cpp:252-260`). Whichever call lands last wins — non-deterministic. Fix both
(`ROOT_CAUSE.md` AF-4).

## R11 — MEDIUM. The 5→4 mapping is a design proposal, not an approved spec

Four sequences, five states, and no `Retreat` or `Attack` sequence. `Idle` maps to nothing in the
state chain. The table in `BP_WIRING_PLAN.md` §2 is **my proposal**, chosen to match the pin
values already on disk and the fact that `Wander` translates at 170 cm/s. It is flagged as a
proposal deliberately — if LO wants `Wander→Idle` (a patrol that pauses), `_1` must be re-pinned
and the skating artifact returns.

## R12 — LOW-MEDIUM. Previous VLM-based verification was unreliable — now obsolete

The `qwen3-vl-8b` path mis-aimed the camera repeatedly and returned `NOT VISIBLE` on a subject
that was verifiably in frame (`tpdo.txt:2302`, `2232`). That produced contradictory readings and
burned hours. The tooling problem is solved: **the main thread's native vision is the image
gate from now on**, and `ask-eyes.ps1` / `llama-server` are off-limits for this work.

**This does not weaken the probe-based verification.** `animToPlay != "None"` **and**
`AnimationMode == "AnimationSingleNode"` are objective, engine-state facts that need no vision
at all. Prefer them; use eyes only to confirm the *look*.

## R13 — LOW. Editor must be the only thing holding the Live Coding mutex

Do not launch `UnrealEditor.exe` or run a UBT build during this wave — a build is in flight and
the mutex must stay free. If the editor fails to come up, that is a coordination issue, not a
reason to force-start it.

## R14 — LOW. Graph DSL is unreliable

`read_graph_dsl` returned empty on Sep 15 (`tpdo.txt:7832-7833`). Do not use DSL as a backup
mechanism. `write_graph_dsl` overwriting a graph whose read failed could destroy working state.
