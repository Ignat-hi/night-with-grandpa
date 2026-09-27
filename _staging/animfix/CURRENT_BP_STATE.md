# BP_Threat — LIVE graph dump (ground truth, read-only)

**Captured:** 2026-09-25 ~21:50 local, from the live editor (PID 18420) over the MCP bridge.
**Asset:** `/Game/GN_Character/BP_Threat`
**Method:** `BlueprintTools.find_nodes` (19 nodes) -> `BlueprintTools.get_node_infos` (all 19 at
once). Raw payload: `E:\GNight\_staging\animfix\node_infos.json`.
Rendered pin map: `E:\GNight\_staging\animfix\node_map.txt`.
**Editor UI language is Russian**, so `type_id`s are localized (`Добавитьсобытие` = Add Event,
`Событие` = Event, `Исполнение` = exec, `Делегировать` = delegate).

> This file is read-only reconnaissance. Nothing was modified, compiled, or saved.

---

## 0. VERDICT ON THE REGRESSION THEORY — **MOSTLY REFUTED**

The previous analysis held three claims. Ground truth:

| claim | verdict | evidence |
|---|---|---|
| a connection was written into the Switch's `Selection` enum pin instead of `exec` | **REFUTED for the live chain** | `K2Node_SwitchEnum_1` input `[0] execute` is fed by `K2Node_Event_7#1` and input `[1] Selection` by `K2Node_Event_7#2`. Both correct. The `Selection` pin *also* still displays the stale default value `'Wander'`, which is what made it look hijacked — it is cosmetic residue, not a miswire. |
| two connections stole `CallFunction_1/2.execute` from a working `OnStateChanged` chain | **REFUTED** | `K2Node_CallFunction_1.execute` <- `K2Node_SwitchEnum_1#0` (Wander); `K2Node_CallFunction_2.execute` <- `K2Node_SwitchEnum_1#1` (Stalk). Both are correctly downstream of Switch outputs, not stolen from the event. |
| the graph is a partially-wired regression needing repair-or-rebuild | **REFUTED as a broken chain — but there IS real damage, of a different kind** | The `OnStateChanged` chain is complete and correct. What is actually wrong is below. |

**The fix is a REPAIR, and much smaller than a rebuild.** Concretely: delete 2 orphan nodes,
re-point 2 anim pins, optionally wire `BeginPlay`. Do **not** rebuild the graph.

---

## 1. Graphs in the blueprint

`list_graphs` -> exactly 2:
- `/Game/GN_Character/BP_Threat.BP_Threat:UserConstructionScript`
- `/Game/GN_Character/BP_Threat.BP_Threat:EventGraph`

`UserConstructionScript` is the untouched default. All 19 nodes below are in `EventGraph`.

---

## 2. The 19 EventGraph nodes

| node | type_id (localized) | plain english |
|---|---|---|
| `K2Node_Event_0` | `Добавитьсобытие\|СобытиеBeginPlay` | Event BeginPlay |
| `K2Node_Event_1` | `Добавитьсобытие\|Коллизия\|СобытиеActorBeginOverlap` | Event ActorBeginOverlap |
| `K2Node_Event_2` | `Добавитьсобытие\|СобытиеTick` | Event Tick |
| `K2Node_Event_7` | `Добавитьсобытие\|Grandpa\|State\|СобытиеOnStateChanged` | Event OnStateChanged |
| `K2Node_Event_8` | `Добавитьсобытие\|Grandpa\|Attack\|СобытиеOnAttackLunge` | Event OnAttackLunge |
| `K2Node_Event_9` | `Добавитьсобытие\|Grandpa\|Retreat\|СобытиеOnScaredOff` | Event OnScaredOff |
| `K2Node_VariableGet_1` | `\|GetMesh` | get Mesh |
| `K2Node_VariableGet_2` | `\|GetMesh` | get Mesh |
| `K2Node_VariableGet_3` | `\|GetMesh` | get Mesh |
| `K2Node_SwitchEnum_0` | `Утилиты\|Контрольисполнения\|Switch\|SwitchonEGNThreatState` | Switch on EGNThreatState **(ORPHAN)** |
| `K2Node_SwitchEnum_1` | `Утилиты\|Контрольисполнения\|Switch\|SwitchonEGNThreatState` | Switch on EGNThreatState **(LIVE)** |
| `K2Node_CallFunction_0` | `Grandpa\|State\|GetThreatState` | Get ThreatState **(ORPHAN)** |
| `K2Node_CallFunction_1` | `Компоненты\|Анимация\|PlayAnimation` | PlayAnimation (Wander) |
| `K2Node_CallFunction_2` | `Компоненты\|Анимация\|PlayAnimation` | PlayAnimation (Stalk) |
| `K2Node_CallFunction_3` | `Компоненты\|Анимация\|PlayAnimation` | PlayAnimation (Charge) |
| `K2Node_CallFunction_4` | `Компоненты\|Анимация\|PlayAnimation` | PlayAnimation (Attack) |
| `K2Node_CallFunction_5` | `Компоненты\|Анимация\|PlayAnimation` | PlayAnimation (Retreat) |
| `K2Node_CallFunction_6` | `Компоненты\|Анимация\|PlayAnimation` | PlayAnimation (AttackLunge) |
| `K2Node_CallFunction_7` | `Компоненты\|Анимация\|PlayAnimation` | PlayAnimation (ScaredOff) |

Note the numbering: `_0` is the orphan, `_1` is the live one. Numbering is creation order, so the
orphan pair was created FIRST and the live chain added afterwards — consistent with a botched first
attempt that was then redone correctly.

---

## 3. Switch nodes — exact pin map (asked for explicitly)

**There are 2, not 1.** Both are `Switch on EGNThreatState` (class `K2Node_SwitchEnum`; the
`SwitchEnum` node class renders as a "Switch on X" in the editor).

### `K2Node_SwitchEnum_1` — the LIVE one, pos (560, 0)
```
IN  [0] execute   : exec            <== K2Node_Event_7#1   (OnStateChanged.then)     CORRECT
IN  [1] Selection : EGNThreatState  <== K2Node_Event_7#2   (OnStateChanged.NewState) CORRECT
                    (default value on the pin still reads 'Wander' — cosmetic residue)
OUT [0] Wander  : exec  ==> K2Node_CallFunction_1#0
OUT [1] Stalk   : exec  ==> K2Node_CallFunction_2#0
OUT [2] Charge  : exec  ==> K2Node_CallFunction_3#0
OUT [3] Attack  : exec  ==> K2Node_CallFunction_4#0
OUT [4] Retreat : exec  ==> K2Node_CallFunction_5#0
```
**`exec` is input index 0. `Selection` is input index 1.** This is the answer to the pin-map
question — do not guess indices.

### `K2Node_SwitchEnum_0` — the ORPHAN, pos (-100, 200)
```
IN  [0] execute   : exec              (NOT connected)
IN  [1] Selection : EGNThreatState    (NOT connected; default value 'Wander')
OUT [0..4] Wander/Stalk/Charge/Attack/Retreat : exec   (all NOT connected)
```
Dead weight. Paired with `K2Node_CallFunction_0` (GetThreatState) at pos (-400,200) whose
`ReturnValue` is also unconnected — an abandoned `GetThreatState -> Switch` attempt.

---

## 4. `CallFunction_N` PlayAnimation nodes — anim asset per node, exec status

All 7 have their `execute` **connected**. All have `self` correctly wired from a `GetMesh`.
All seven have their output `then` **unconnected** (fine — nothing needs to follow).

| node | fed by | `NewAnimToPlay` (pin idx 2) | `bLooping` (pin idx 3) | correct? |
|---|---|---|---|---|
| `CallFunction_1` | SwitchEnum_1#0 `Wander` | `GN_Grandpa_Anim_GN_Endo_GN_Walk` | `true` | **yes** |
| `CallFunction_2` | SwitchEnum_1#1 `Stalk` | `GN_Grandpa_Anim_GN_Endo_GN_Walk` | `true` | **NO — duplicate of Wander** |
| `CallFunction_3` | SwitchEnum_1#2 `Charge` | `GN_Grandpa_Anim_GN_Endo_GN_Charge` | `true` | **yes** |
| `CallFunction_4` | SwitchEnum_1#3 `Attack` | `GN_Grandpa_Anim_GN_Endo_GN_Grab` | `false` | yes |
| `CallFunction_5` | SwitchEnum_1#4 `Retreat` | `GN_Grandpa_Anim_GN_Endo_GN_Walk` | `true` | **NO — should be Idle** |
| `CallFunction_6` | Event_8#1 `OnAttackLunge.then` | `GN_Grandpa_Anim_GN_Endo_GN_Grab` | `false` | yes |
| `CallFunction_7` | Event_9#1 `OnScaredOff.then` | `GN_Grandpa_Anim_GN_Endo_GN_Idle` | `true` | yes |

Pin index map for every PlayAnimation node (identical across all 7):
`[0] execute` (exec) · `[1] self` (SkeletalMeshComponent) · `[2] NewAnimToPlay` (AnimationAsset) ·
`[3] bLooping` (bool).

`VariableGet_1.Mesh` fans out to `CallFunction_1/2/3/4/5#1` — all five `self` pins from one getter.
`VariableGet_2` -> `CallFunction_6#1`. `VariableGet_3` -> `CallFunction_7#1`.

### The real defect: only 4 anim assets exist, and 2 states share one
`find_assets /Game/GN_Character 'GN_Grandpa_Anim'` returns exactly four:
```
/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk
/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle
/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Grab
/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Charge
```
**There is no `Stalk` animation asset.** So `Stalk` and `Retreat` cannot be given unique anims
without new art. Sensible repair using what exists:
`Wander -> Walk`, `Stalk -> Idle`, `Charge -> Charge`, `Attack -> Grab`, `Retreat -> Idle`.
(Or produce a Stalk anim in Blender and re-export — that is the only way to make Stalk distinct.)

---

## 5. Event presence & connectivity

| event | present | `then` connected to |
|---|---|---|
| `OnStateChanged` (`Event_7`) | **yes** | `K2Node_SwitchEnum_1#0` — **fully wired** |
| `BeginPlay` (`Event_0`) | yes | **NOTHING — dead stub** |
| `ActorBeginOverlap` (`Event_1`) | yes | **NOTHING — dead stub** |
| `Tick` (`Event_2`) | yes | **NOTHING — dead stub** |
| `OnAttackLunge` (`Event_8`) | yes | `K2Node_CallFunction_6#0` — fully wired |
| `OnScaredOff` (`Event_9`) | yes | `K2Node_CallFunction_7#0` — fully wired |

`Event_0` `BeginPlay` being dead means **nothing kicks off the anim state machine at startup.**
The chain depends entirely on `GNThreat` C++ broadcasting `OnStateChanged` after construction.
`GNThreat.cpp:51-57` has the `IsAlreadyBound` guard (compiled 25.09, not yet PIE-verified) — worth
confirming it does not *suppress* the first broadcast. If `BeginPlay` in C++ sets the initial state
without broadcasting, no animation plays at all until the first state change.

---

## 6. Default-object properties

CDO refPath: `/Game/GN_Character/BP_Threat.Default__BP_Threat_C`

Components on the CDO:
```
CollisionCylinder, Arrow, CharacterMesh0, Perception, StimuliSource, CharMoveComp
```
**The skeletal mesh component is named `CharacterMesh0`, not `Mesh`.** (`/Game/GN_Character/BP_Threat.BP_Threat:BP_Threat_C.Mesh`
is rejected: *"not valid Object for property 'instance'"*.) The CDO *does* expose a `mesh` property
(skinned mesh) as well, but the animatable component to target is `CharacterMesh0`.

RefPath used for all mesh queries:
`/Game/GN_Character/BP_Threat.Default__BP_Threat_C:CharacterMesh0`

| property | value |
|---|---|
| `AnimationMode` | **`AnimationBlueprint`** |
| `SkeletalMeshAsset` | `/Game/GN_Character/GN_Grandpa.GN_Grandpa` |
| `SkinnedAsset` | `/Game/GN_Character/GN_Grandpa.GN_Grandpa` |
| `animBlueprintGeneratedClass` | **`None`** |
| `animationData.animToPlay` | `None` |
| `animationData.bSavedLooping` | `true` |
| `animationData.bSavedPlaying` | `true` |

**Gotcha:** `AnimToPlay`, `Visibility`, `PlayRate`, `bLoopAnimation` **cannot be read** — they
report *"the following properties could not be read"*. That is expected, not a bug: those belong
to `EAnimationMode::AnimationSingleNode` and the component is in `AnimationBlueprint` mode, where
they do not exist. `animToPlay` nested inside `animationData` is the readable form.

**`AnimationMode = AnimationBlueprint` with `animBlueprintGeneratedClass = None` is a real
inconsistency.** The component claims to be driven by an Anim Blueprint, but no AnimBP is assigned.
`PlayAnimation()` still works in that state (it pushes a dynamic instance onto the component), so
the graph is not blocked by it — but the mode should be set to `AnimationSingleNode` (or an AnimBP
created) so the property model matches the intent. That is a design call, not a crash.

### Side finding: the Blender export DID land
`get_asset_class '/Game/GN_Character/GN_Grandpa'` -> **`SkeletalMesh`**. Full set present in
`/Game/GN_Character` (13 assets):
```
BP_Threat, GN_Grandpa (SkeletalMesh), GN_Grandpa_Skeleton, GN_Grandpa_PhysicsAsset,
GN_Face, GN_Metal, GN_Cloth, antag_face_4k, antag_eye_mask_4k,
GN_Grandpa_Anim_GN_Endo_{Walk,Idle,Grab,Charge}
```
`GNThreat` is using the real imported skeletal mesh (`CharacterMesh0.SkeletalMeshAsset`), not
primitives. This contradicts the assumption in `AGENTS.md` §3.1 that wiring it up is outstanding.

---

## 7. Cosmetic issue

All five Switch-driven `PlayAnimation` nodes sit at the **identical position (840, 200)** and
`Event_0` and `Event_7` both sit at **(0, 0)** — they overlap in the graph editor. `arrange_nodes`
fixes this; it has no runtime effect but anyone opening this blueprint will hit a pile of
superimposed nodes.

---

## 8. Precise repair list (for the agent that owns wiring)

1. Delete `K2Node_SwitchEnum_0` and `K2Node_CallFunction_0` (both fully orphaned).
2. `set_pin_value` on `K2Node_CallFunction_2` pin (`direction:EGPD_Input`, `index_id:2`) ->
   `/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle.GN_Grandpa_Anim_GN_Endo_GN_Idle`
   (or author a real Stalk anim first).
3. `set_pin_value` on `K2Node_CallFunction_5` pin (`direction:EGPD_Input`, `index_id:2`) ->
   `/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle.GN_Grandpa_Anim_GN_Endo_GN_Idle`
4. Optional: connect `K2Node_Event_0` (`then`, OUT index 1) -> `K2Node_SwitchEnum_1` `execute`
   (IN index 0) with a `GetThreatState` feeding `Selection` — **or** simply
   `Event_0#1 -> CallFunction_1#0` to seed the Wander anim at BeginPlay.
   ⚠ Watch the input index: `execute` is index 0, `Selection` is index 1. A connection written to
   the wrong index is exactly the failure mode the previous session suspected.
5. Decide `AnimationMode`: set to `AnimationSingleNode` (with `AnimToPlay`) or assign an AnimBP.
6. `compile_blueprint`, then `save_assets` with `asset_paths` as an **array**.
7. `arrange_nodes` for legibility.
8. Then PIE-verify: the `IsAlreadyBound` guard in `GNThreat.cpp` is compiled but has never run in PIE.
