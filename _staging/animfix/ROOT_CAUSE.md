# ROOT CAUSE — Grandpa glides in reference pose (todo #6, Outcome 7)

**Verdict: CONFIRMED.** All 7 claims verified against source. Plus **4 additional findings**
the prior analysis missed — two of which change the plan materially.

No file outside `E:\GNight\_staging\animfix\` was created or modified.
A byte-level backup of the asset was taken: `backup\BP_Threat.uasset.20260925-200122`
(SHA256 `8ED31DB6EAACFD344E197A1755FF975AC9F52FD0B0AC4022BA1892D14B077FB9`, identical to
`Content\GN_Character\BP_Threat.uasset` at time of analysis, 79202 bytes).

---

## CLAIM 1 — `OnStateChanged` is a BlueprintImplementableEvent, not a delegate. **CONFIRMED**

`Source/GrandpaNight/GNThreat.h:96-97` (verbatim):

```cpp
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|State")
	void OnStateChanged(EGNThreatState NewState);
```

`Source/GrandpaNight/GNThreat.h:99-103` — the sibling hooks are the same shape:

```cpp
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Attack")
	void OnAttackLunge();

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Retreat")
	void OnScaredOff();
```

A `BlueprintImplementableEvent` has **no** multicast invocation list. The BP implements it
by *dropping an event node into its own EventGraph*; there is nothing for C++ to "broadcast"
and nothing for a BP to "bind" with `AddDynamic`. So the phrase in the transcript at
tpdo.txt:6460 — *"If `UPROPERTY(BlueprintAssignable)` is missing → BP can't bind → event never
fires"* — is a **wrong mental model**, not the bug. The event node in the graph *is* the
implementation; it needs no binding.

Whole-tree search of `Source/` (case-insensitive) for `anim`:

- **exactly 1 match**, and it is a comment — `GNThreat.h:94`: `// --- Blueprint hooks (audio/anim layer) ---`

Searches for `PlayAnimation`, `AnimationMode`, `AnimClass`, `animToPlay`,
`DYNAMIC_MULTICAST`, `BlueprintAssignable` across all of `Source/**/*.h` and `*.cpp`:

- **0 matches each.**

There is no animation code in C++ at all. The entire animation layer lives in `BP_Threat`.

## CLAIM 2 — initial member value. **CONFIRMED**

`Source/GrandpaNight/GNThreat.h:118` (verbatim):

```cpp
	EGNThreatState State = EGNThreatState::Wander;
```

## CLAIM 3 — `BeginPlay` calls `SetState(Wander)`. **CONFIRMED**

`Source/GrandpaNight/GNThreat.cpp:48-49` (verbatim):

```cpp
	SpawnAnchor = GetActorLocation();
	SetState(EGNThreatState::Wander);
```

## CLAIM 4 — `SetState` early-returns on no-change. **CONFIRMED**

`Source/GrandpaNight/GNThreat.cpp:106-114` (verbatim):

```cpp
void AGNThreat::SetState(EGNThreatState NewState)
{
	if (State == NewState)
	{
		return;
	}
	State = NewState;
	StateTimer = 0.0f;
	FlashlightExposureTimer = 0.0f;
```

## CLAIM 5 — therefore `OnStateChanged` never fires for the initial state. **CONFIRMED**

The call site is `Source/GrandpaNight/GNThreat.cpp:151` (verbatim, last line of the function):

```cpp
	OnStateChanged(NewState);
```

`State` is already `Wander` (Claim 2), so `SetState(Wander)` at line 49 returns at line 110
and line 151 is **unreachable for the spawn state**. The event therefore fires **zero times
at spawn**, only on the first *transition*. The chain

`Event OnStateChanged → Switch on EGNThreatState → PlayAnimation`

never executes, so `animToPlay` stays `None` and `AnimationMode` stays at its untouched value.

The probe that proves it (`tpdo.txt:5403`, verbatim return value):

```
{"returnValue":"{\"AnimationData\":{\"animToPlay\":\"None\",\"bSavedLooping\":true,
\"bSavedPlaying\":true,\"savedPosition\":0,\"savedPlayRate\":1},
\"AnimationMode\":\"AnimationBlueprint\",\"bEnableAnimation\":true,
\"SkeletalMesh\":{\"refPath\":\"/Game/GN_Character/GN_Grandpa.GN_Grandpa\"},
\"GlobalAnimRateScale\":1}"}
```

`PlayAnimation()` internally forces `AnimationMode = AnimationSingleNode`. Reading
`AnimationBlueprint` is therefore proof positive that **no `PlayAnimation` has ever executed
on `CharacterMesh0`** — it is not merely "the anim asset was null".

## CLAIM 6 — movement corroborates a static glide. **CONFIRMED**

`tpdo.txt:2118` (verbatim):

```
From t0 (-82, +97) to t1 (-55, -222) - the threat moved 319cm in 10 seconds (~32 cm/s =
walking speed!) and turned
```

`tpdo.txt:2122`: `Movement verified: 319cm displacement in 10s. The threat navigates.`

Movement is entirely independent of animation — it goes through
`AGNThreat::UpdateMovement` → `AAIController::MoveToLocation` (`GNThreat.cpp:206-262`) plus
`MaxWalkSpeed` set in `SetState` (`GNThreat.cpp:116-144`). A character translating at
~32 cm/s with a frozen reference pose is exactly the reported symptom.

Frame-pair pixel diff, `tpdo.txt:2334-2336` (verbatim):

```
left band: 189/19656 = 0.96% changed
center band: 4/19656 = 0.02% changed
right band: 3/19890 = 0.02% changed
```

0.7 s pairs, >40 RGB delta threshold. Near-zero change = no limb motion.

## CLAIM 7 — the `IsAlreadyBound` guard is unrelated to the anim bug. **CONFIRMED**

`Source/GrandpaNight/GNThreat.cpp:51-57` (verbatim):

```cpp
	// Guard against duplicate binding when the Blueprint is reinstanced while
	// an instance is still alive (e.g. recompile during PIE): AddDynamic would
	// trip the InvocationList ensure when the delegate already contains us.
	if (!Perception->OnTargetPerceptionUpdated.IsAlreadyBound(this, &AGNThreat::OnPerceptionUpdated))
	{
		Perception->OnTargetPerceptionUpdated.AddDynamic(this, &AGNThreat::OnPerceptionUpdated);
	}
```

It guards `Perception->OnTargetPerceptionUpdated` — the AI-perception delegate, unrelated to
`OnStateChanged` and unrelated to animation. File mtime of `GNThreat.cpp` is
**15.09.2026 10:10:47**, matching the claimed authoring timestamp. It has never been compiled
(`Source/` mtimes show `GNThreat.cpp` at 10:10:47 and nothing later; the shipped binary was
built from the pre-guard source).

Original crash, verbatim from `tpdo.txt:2743-2753`:

```
Ensure condition failed: InvocationList[ CurFunctionIndex ] != InDelegate
[File:...\Engine\Source\Runtime\Core\Public\UObject\ScriptDelegates.h] [Line: 1551]
Stack:
  ...ScriptDelegates.h:1551
  ...ScriptDelegates.h:1233
  ...UnrealEditor-GrandpaNight.dll!AGNThreat::BeginPlay() [E:\GNight\Source\GrandpaNight\GNThreat.cpp:51]
```

Line 51 in the pre-guard build was the bare `AddDynamic`. Trigger: the previous session ran
`compile_blueprint` **while PIE was live**, re-instancing `BP_Threat_C_0` so `BeginPlay` ran
again against a component that still held the binding (`tpdo.txt:2841-2858`, `2882-2890`).

**It does not fix the anim bug.** It fixes a crash that only occurs when a BP is recompiled
mid-PIE. The correct operational consequence is the *rule* already written at `tpdo.txt:2910`
— **never `compile_blueprint` during live PIE** — not a code change.

---

# ADDITIONAL FINDINGS (not in the prior analysis)

## AF-1 — SEVERE. The 4 "landed" connections contain a wrong-pin bug and would have destroyed working links

Recorded `SwitchEnum_1` pin layout (`tpdo.txt:7240-7246`, verbatim, trimmed):

```
input_pins: [ {..., "pin_id":{... "index_id":0 ...}, "type_id":"Исполнение", "name":"execute"},
              {..., "pin_id":{... "index_id":1 ...}, "type_id":"Перечисление EGNThreatState",
               "name":"Selection"} ]
```

So for `K2Node_SwitchEnum`: **input 0 = `execute`, input 1 = `Selection`**, and outputs
0..4 = `Wander`, `Stalk`, `Charge`, `Attack`, `Retreat`. Full recorded pin map:

| Node type | Output pins | Input pins |
|---|---|---|
| `K2Node_Event` | 0=`OutputDelegate`, 1=`then`(exec), 2+=event params | none |
| `K2Node_SwitchEnum` | 0=`Wander`, 1=`Stalk`, 2=`Charge`, 3=`Attack`, 4=`Retreat` | 0=`execute`, 1=`Selection` |
| `K2Node_CallFunction` (PlayAnimation) | 0=`then` | 0=`execute`, 1=`self`, 2=`NewAnimToPlay`, 3=`bLooping` |
| `K2Node_CallFunction` (GetThreatState) | 0=return value | 0=`self` |

Now the first landed call (`tpdo.txt:8825-8844`):

```
"input_pin":  { "index_id": 1, "node": ...K2Node_SwitchEnum_0 }
"output_pin": { "index_id": 1, "node": ...K2Node_Event_0 }
```

`Event_0.then → SwitchEnum_0.input 1` = **wired exec into the `Selection` enum pin**, not into
`execute`. It returned `{"returnValue":null}` (success at the transport level) because
`connect_pins` does not type-check.

The second landed call (`tpdo.txt:8849-8870`) then wrote
`GetThreatState.return → SwitchEnum_0.input 1` (the correct `Selection` pin), which in UE
**broke** the bogus link from call #1. Net result after #2: `Selection` correct, but
**`SwitchEnum_0.execute` (input 0) still has no source** — the whole new BeginPlay chain was
already dead before calls #3 and #4.

Calls #3 and #4 (`tpdo.txt:8875-8923`) connected `SwitchEnum_0.Wander→CallFunction_1.input 0`
and `SwitchEnum_0.Stalk→CallFunction_2.input 0`. Those exact input pins were **already fed by
`SwitchEnum_1`** (`tpdo.txt:7225-7231` verbatim:

```
"connected_pins":[{"direction":"EGPD_Input","index_id":0,
  "node":{"refPath":"...K2Node_CallFunction_1"}}] ... "name":"Wander"
"connected_pins":[{"direction":"EGPD_Input","index_id":0,
  "node":{"refPath":"...K2Node_CallFunction_2"}}] ... "name":"Stalk"
```

A UE exec input pin holds exactly **one** link, so those calls would have **replaced** the
working `Event OnStateChanged → SwitchEnum_1` path for Wander and Stalk, routing through a
switch with no exec source. That is a **regression**, not a partial fix.

**Implication for the next wave:** do not "finish the batch". Re-inspect and rebuild the
BeginPlay path from the recorded-correct pin indices (`execute` = input **0**).

## AF-2 — The graph already contains a complete, correct `OnStateChanged` chain

Recorded `get_node_infos` (`tpdo.txt:6983-7026`, `7225-7277`) shows the Sep-15 graph:

- `K2Node_Event_0` — `Добавитьсобытие|СобытиеBeginPlay`, `then` has `connected_pins: []` → **unconnected**
- `K2Node_Event_7` — `Добавитьсобытие|Grandpa|State|СобытиеOnStateChanged`
  - `then` → `SwitchEnum_1.input 0` ✅
  - `NewState` (value `"Wander"`) → `SwitchEnum_1.input 1` ✅
- `K2Node_SwitchEnum_1` — all 5 branches wired: 0→`_1`, 1→`_2`, 2→`_3`, 3→`_4`, 4→`_5` ✅
- `K2Node_CallFunction_6` — `PlayAnimation`, `self`←`VariableGet_2`, `NewAnimToPlay`=**Grab**, `bLooping`=false, exec←`Event_8` (OnAttackLunge) ✅
- `K2Node_CallFunction_7` — `PlayAnimation`, `self`←`VariableGet_3`, `NewAnimToPlay`=**Idle**, `bLooping`=true, exec←`Event_9` (OnScaredOff) ✅

So the graph is *not* missing the anim layer. It is missing **one thing**: something that calls
`OnStateChanged` for the initial state. The minimal correct fix is a **single** new connection
plus a way to read the state — not a second parallel Switch.

## AF-3 — `AnimationMode=AnimationBlueprint` is the enum DEFAULT; it is not evidence of an AnimBP

`EAnimationMode::AnimationBlueprint` is value 0, the CDO default for `USkeletalMeshComponent`.
The prior session circled this repeatedly (`tpdo.txt:5779-5821`, `6399-6406`, `6602-6607`) and
landed on the correct note at `tpdo.txt:5819-5821`:

> "if there's no AnimBP, AnimationMode default IS "AnimationBlueprint" (the enum default is
> AnimationBlueprint!). Hmm - AnimationMode alone doesn't prove an AnimBP."

**No AnimBP asset exists.** Verified: `Content/GN_Character` contains
`GN_Grandpa.uasset`, `GN_Grandpa_Skeleton.uasset`, `GN_Grandpa_PhysicsAsset.uasset`, and exactly
four `GN_Grandpa_Anim_GN_Endo_GN_{Idle,Walk,Charge,Grab}.uasset`. A recursive scan of all of
`Content/` for `*AnimBP*`, `*ABP*`, `*Anim*` returns **only those four sequences**.

Consequence: `AnimationMode` needs **no** manual fix. `PlayAnimation()` sets
`AnimationSingleNode` itself at runtime. Setting it in the BP is optional belt-and-braces; it
is **not** a second independent defect. Do not spend wave time on it before the wiring works.

## AF-4 — The dedicated `OnScaredOff` path still plays Idle, contradicting the Retreat branch

`CallFunction_7` (`Event OnScaredOff` → Retreat) is pinned to **Idle**, `bLooping=true`
(`tpdo.txt:7271-7275`). The previous session only rewired `_1`, `_2`, `_5` on the
`SwitchEnum_1` chain (`tpdo.txt:2680`, `2727-2731`). Meanwhile `Retreat` genuinely *moves*:
`GNThreat.cpp:252-260` calls `MoveToLocation(MyLoc + AwayFromPlayer * 2400.0f, -1.0f)` at
`StalkSpeed = 260`. So an Idle pose during a 260 cm/s retreat is a second skating artifact.
Must be reconciled in the same wave.

---

# WHAT IS **NOT** THE CAUSE

| Hypothesis | Verdict | Why |
|---|---|---|
| **Delegate name mismatch** (`OnStateChanged` vs something in the BP) | **NOT the cause** | It is a `BlueprintImplementableEvent`, resolved by the event node's `FunctionReference` at compile time, not by string binding. The recorded node `K2Node_Event_7` carries `type_id` `Добавитьсобытие\|Grandpa\|State\|СобытиеOnStateChanged` and was correctly bound to `SwitchEnum_1`. Names line up. |
| **`BlueprintAssignable` missing → BP can't bind** | **NOT the cause — wrong model** | `BlueprintImplementableEvent` needs no `UPROPERTY` and no `AddDynamic`. The BP implements it with a graph node. Absence of a multicast delegate is by design here. |
| **SwitchEnum branch ordering** | **NOT the cause** | `Source/GrandpaNight/GNGameTypes.h:9-16` (verbatim) fixes the order: `Wander`(0), `Stalk`(1), `Charge`(2), `Attack`(3), `Retreat`(4). The recorded switch node's output pin **names** match that order exactly (`Wander`,`Stalk`,`Charge`,`Attack`,`Retreat` at `tpdo.txt:7225-7239`). Ordering is correct. |
| **Anim-asset pin values were wrong** | **Was a real defect, but NOT the current blocker** | On Sep 15 the pins were `Idle/Idle/?/Idle/Idle`; `set_pin_value` changed `_1`,`_2`,`_5` → `Walk` and the result was saved (asset written Sep 25 20:01:22). Even with perfectly correct assets, a `None` `animToPlay` + `AnimationBlueprint` mode proves the node **never executed**. Pin values are necessary, not sufficient. |
| **Wrong mesh target** (`self` pin not `CharacterMesh0`) | **NOT the cause** | Recorded `CallFunction_1..7` all have `self` fed by `K2Node_VariableGet_{0..3}` of type `Skeletal Mesh Component` (`tpdo.txt:7253-7256`, `7267-7270`). The probe targeted `BP_Threat_C_0.CharacterMesh0` and the BP's `SkeletalMesh` resolves to `GN_Grandpa`. Target is right. |
| **`AnimationMode` set wrong on the component** | **NOT a cause** (see AF-3) | It is the untouched enum default. `PlayAnimation` overwrites it. No AnimBP exists to fight it. |
| **The C++ `IsAlreadyBound` guard** | **NOT a cause** (Claim 7) | Guards `OnTargetPerceptionUpdated`. Different delegate, different subsystem, no anim path. |
| **Skeletal mesh / skeleton broken** | **NOT a cause** | `PlayAnimation` would have errored and the `SkeletalMesh` property resolves fine to `GN_Grandpa`. The four sequences import against `GN_Grandpa_Skeleton`. |

# The one-line root cause

> `State` is initialised to `Wander` at `GNThreat.h:118`, so `SetState(Wander)` in `BeginPlay`
> (`GNThreat.cpp:49`) early-returns at `GNThreat.cpp:110` and never reaches
> `OnStateChanged(NewState)` at `GNThreat.cpp:151`. In a quiet PIE session Grandpa never leaves
> `Wander` (no stimulus → no `Wander→Stalk`; player far → no `Attack`; flashlight off → no
> `Retreat`), so the event fires **zero times in the entire session** and the BP's
> `PlayAnimation` chain never runs once.
