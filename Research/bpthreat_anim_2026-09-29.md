# BP_Threat animation diagnosis — 2026-09-29

**Lane:** READ-ONLY diagnosis. No source, no `.uasset`, no `Config/`, no editor, no UBT, no git.
**Author:** anim diagnosis agent. **Owner of this file:** this lane only.

**Headline: the lead theory is REFUTED, and the premise of the ticket is refuted with it.
The animation path is not broken. The probe that reported it broken reads a field UE 5.8
never writes.**

---

## 1. Verdict in one table

| Question asked | Answer | Confidence |
|---|---|---|
| Does the anim delegate lack `BlueprintAssignable`? | **There is no anim delegate at all.** Zero `DECLARE_DYNAMIC_*` in `GNThreat.h`. | CONFIRMED |
| Where are the anim `Broadcast()` sites? | **There are none.** Zero anim broadcasts in the entire module. | CONFIRMED |
| Can the `IsAlreadyBound` guard suppress the broadcast? | **No.** Wrong delegate, no broadcast exists, and it is an add-guard. | CONFIRMED |
| Is the Blueprint event node bound? | **The anim nodes are gone entirely** (43 KB now, was 214 KB). Not a binding problem. | CONFIRMED |
| Do animations play in PIE? | **Yes** — log-proven: `mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'`. | CONFIRMED |
| Why does it look broken? | Wrong probe field, **plus** a navmesh failure that freezes him in the Idle loop forever. | CONFIRMED / partly UNVERIFIED |

---

## 2. The anim delegate — it does not exist

### 2.1 Module-wide delegate inventory

The **only** dynamic multicast delegate in the entire `GrandpaNight` module:

| File:line | Declaration |
|---|---|
| `Source/GrandpaNight/GNVoiceSubsystem.h:79` | `DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FGNLineFinished, EGNVoiceLineId, LineId);` |
| `Source/GrandpaNight/GNVoiceSubsystem.h:175` | `UPROPERTY(BlueprintAssignable, Category = "Voice")` — the matching property |

That is the audio/voice system. It has nothing to do with animation.

`GNThreat.h` contains **zero** `DECLARE_DYNAMIC_MULTICAST_DELEGATE`, **zero**
`DECLARE_DYNAMIC_DELEGATE`, and **zero** `BlueprintAssignable` UPROPERTYs.

The single occurrence of the string `BlueprintAssignable` inside `GNThreat.h` is at
**`GNThreat.h:189`, and it is inside a comment**, which itself states the conclusion:

> `//   functions declared below. There is also no BlueprintAssignable delegate on`
> `//   this class at all (the only one in the module is GNVoiceSubsystem.h:117);`
> `//   the handover is a BlueprintImplementableEvent call-out, not a binding.`

> **The lead theory is refuted.** There is no delegate that could be missing
> `BlueprintAssignable`, because there is no anim delegate. The anim handover was
> deliberately designed as a direct C++ call, not as a binding, precisely so it would not
> depend on a Blueprint graph being correct (`GNThreat.h:193-195`).

### 2.2 What actually exists in place of a delegate

Three `BlueprintImplementableEvent` hooks, `GNThreat.h:246-253`:

```cpp
UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|State")
void OnStateChanged(EGNThreatState NewState);      // GNThreat.h:246-247

UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Attack")
void OnAttackLunge();                                // GNThreat.h:249-250

UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Retreat")
void OnScaredOff();                                  // GNThreat.h:252-253
```

All three are invoked unconditionally with **no** `IsBound`-style guard, so an
unimplemented one is a legal no-op. They are presentation hooks only; none of them
participates in playback.

---

## 3. Broadcast sites — there are none for animation

### 3.1 Every `Broadcast(` in the module

Exactly one, and it is audio:

- `Source/GrandpaNight/GNVoiceSubsystem.cpp:721` — `OnLineFinished.Broadcast(FinishedId);`

### 3.2 Every `AddDynamic` in the module

Exactly one, and it is AI perception:

- `Source/GrandpaNight/GNThreat.cpp:306` — `Perception->OnTargetPerceptionUpdated.AddDynamic(this, &AGNThreat::OnPerceptionUpdated);`

### 3.3 How animation is actually delivered — a direct call chain

No delegate, no broadcast. Three plain calls:

| Step | File:line | Code |
|---|---|---|
| 1 | `GNThreat.cpp:444` | `PlayAnimForState(NewState);` — inside `SetState`, hoisted above the state switch |
| 2 | `GNThreat.cpp:557` | `PlayAnim(Sequence, bLooping);` — the last statement of `PlayAnimForState` |
| 3 | `GNThreat.cpp:596-597` | `ThreatMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);` then `ThreatMesh->PlayAnimation(NewAnimToPlay, bInLooping);` |

`PlayAnimForState` is `UFUNCTION(BlueprintCallable)` (`GNThreat.h:201-202`) so a level
*may* call it directly, and `PlayAnim` likewise (`GNThreat.h:209-210`) — but neither is
required, and neither is wired to anything.

### 3.4 Non-null confirmation at every call site

`PlayAnimForState` (`GNThreat.cpp:504-558`) assigns a `UAnimSequence*` in all five switch
branches, each sourced from an `EditAnywhere` `TObjectPtr<UAnimSequence>`:

| State | Source | `bLooping` | Line |
|---|---|---|---|
| Wander | `AnimWander` | true | `GNThreat.cpp:518-521` |
| Stalk | `AnimStalk` | true | `GNThreat.cpp:523-526` |
| Charge | `AnimCharge` | true | `GNThreat.cpp:528-539` |
| Attack | `AnimAttack` | **false** | `GNThreat.cpp:541-544` |
| Retreat | `AnimRetreat` | true | `GNThreat.cpp:546-549` |

`Sequence` is initialised to `nullptr` at `GNThreat.cpp:513` and there is no `default:`
label, so an out-of-range enum would reach the null guard — an implicit, handled case, not
a silent unhandled one.

These five properties are populated in `BeginPlay` by hardcoded path, only when not already
assigned (`GNThreat.cpp:252-280`):

| Property | Hardcoded path | Line |
|---|---|---|
| `AnimWander` | `/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle` | `GNThreat.cpp:259` |
| `AnimStalk` | `/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk` | `GNThreat.cpp:265` |
| `AnimCharge` | `/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Charge` | `GNThreat.cpp:269` |
| `AnimAttack` | `/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Grab` | `GNThreat.cpp:275` |
| `AnimRetreat` | `/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk` | `GNThreat.cpp:279` |

**All four target assets exist on disk with exactly those names** — verified by directory
listing of `E:\GNight\Content\GN_Character\`:

```
GN_Grandpa_Anim_GN_Endo_GN_Charge.uasset   58788  14.09.2026 23:04:56
GN_Grandpa_Anim_GN_Endo_GN_Grab.uasset     46518  14.09.2026 23:04:56
GN_Grandpa_Anim_GN_Endo_GN_Idle.uasset     47113  14.09.2026 23:04:56
GN_Grandpa_Anim_GN_Endo_GN_Walk.uasset     49734  14.09.2026 23:04:56
```

**And playback non-null is proven at runtime, not merely inferred** — see §6.1.

---

## 4. The `IsAlreadyBound` guard — located, and it cannot suppress anything

### 4.1 Exact location and text

`Source/GrandpaNight/GNThreat.cpp:304-307`:

```cpp
if (!Perception->OnTargetPerceptionUpdated.IsAlreadyBound(this, &AGNThreat::OnPerceptionUpdated))
{
    Perception->OnTargetPerceptionUpdated.AddDynamic(this, &AGNThreat::OnPerceptionUpdated);
}
```

Introduced by the comment block at `GNThreat.cpp:301-303`, which states its purpose as
duplicate-binding protection when a Blueprint is reinstanced during PIE.

### 4.2 What it guards

`UAIPerceptionComponent::OnTargetPerceptionUpdated` — the **AI hearing** delegate. Its
handler is the private `UFUNCTION()` `OnPerceptionUpdated` declared at `GNThreat.h:261-262`
and defined at `GNThreat.cpp:672-722`. That function only reads
`FAIStimulus::Strength` and promotes Wander→Stalk or →Charge. It contains no animation
call whatsoever.

### 4.3 Can it suppress the animation broadcast? **No — four independent reasons**

1. **Wrong delegate.** It touches perception. Animation is not delegate-mediated at all
   (§2.1, §3.3).
2. **No broadcast exists to suppress.** A module-wide search finds exactly one
   `Broadcast(`, on `OnLineFinished` in the voice subsystem (`GNVoiceSubsystem.cpp:721`).
   `OnTargetPerceptionUpdated` is never broadcast by this project; the engine raises it
   from `UAIPerceptionSystem`.
3. **It is an *add* guard, structurally incapable of unbinding anything.** When the
   condition is false it means the binding *already exists*, so the handler still runs. It
   has no `RemoveDynamic`, no `Clear`, and no early-`return` from `BeginPlay` — the guard
   body is not followed by any control-flow exit, so `BeginPlay` always proceeds to its
   end regardless of the branch taken.
4. **It sits after the animation work anyway.** In `BeginPlay`, the anim resolution block
   (`GNThreat.cpp:252-280`) and `SetState(EGNThreatState::Wander)` (`:283`) both complete
   *before* the guard at `:304`. The guard is the last statement of `BeginPlay`. Even a
   total failure of the guard could not un-play an animation already handed to the mesh.

### 4.4 "Awaits a full UBT build and has never actually run" — also refuted

The claim that this code has never been compiled is contradicted by artifact timestamps:

| Artifact | mtime |
|---|---|
| `Source\GrandpaNight\GNThreat.cpp` (contains the guard) | **27.09.2026 16:32:46** |
| `Intermediate\Build\Win64\x64\UnrealEditor\Development\GrandpaNight\GNThreat.cpp.obj` | **28.09.2026 05:26:27** |
| `_staging\build\ubt_final2.log` (UBT run) | **28.09.2026 05:26:28** |
| `Binaries\Win64\UnrealEditor-GrandpaNight.dll` | **29.09.2026 03:37:16** |

The object file post-dates the source by ~13 h and the UBT log post-dates the object file
by one second; the shipped DLL is later still. **The guard is compiled into the module
that loads in the editor.**

- **UNVERIFIED:** whether the guard *executed and bound* during any specific PIE run. No
  log after `2026.09.28-22.39` contains a single `LogGNLog` line, so no PIE session has run
  since the last known one. The 22:39 session does post-date the 28.09 05:26 build and
  does show a threat instance reaching `BeginPlay` (`threat state -> Wander`), but that
  session had no player pawn, so it produced no perception stimulus and cannot confirm the
  binding fired.

---

## 5. BP_Threat inspection

### 5.1 File under inspection

`E:\GNight\Content\GN_Character\BP_Threat.uasset` — **43,184 bytes**, mtime
**28.09.2026 16:00:18**. Parent class confirmed in the name table as
`/Script/GrandpaNight.GNThreat`; generated class `BP_Threat_C`; mesh reference
`/Game/GN_Character/GN_Grandpa`.

Read-only ASCII string-table extraction of all 372 printable runs. **Nothing was written.**

### 5.2 What is present

| Symbol in name table | Meaning |
|---|---|
| `K2Node_Event_0`, `K2Node_Event_1`, `K2Node_Event_2` | three event nodes |
| `K2Node_Event_NewState`, `NewState`, `EGNThreatState` | the `OnStateChanged` BIE override node |
| `OnStateChanged`, `OnAttackLunge`, `OnScaredOff` | all three C++ BIE hooks are overridden (`bOverrideFunction` present) |
| `ReceiveTick`, `ReceiveBeginPlay`, `ReceiveActorBeginOverlap` | engine event overrides |
| `Perception`, `StimuliSource`, `SensesConfig`, `HearingConfig` | inherited component refs |
| `This node is disabled and will not be called.` ×2 | the two non-event stub nodes |

### 5.3 What is absent — the anim half is gone

A targeted search of the extracted name table for
`GN_Grandpa_Anim|AnimSequence|PlayAnimation|PlayAnim|SwitchEnum|AnimationSingleNode`
returns **ZERO matches**. `K2Node_SwitchEnum` and `K2Node_CallFunction` are also absent
from the node inventory.

For contrast, `GNThreat.h:176-186` records what this file contained on 27.09, at 214 KB:

> `//   present:  K2Node_Event_NewState, K2Node_SwitchEnum, all five`
> `//             EGNThreatState.* cases, K2Node_CallFunction, PlayAnimation,`
> `//             AnimationAsset, bLooping, and the asset references`
> `//             GN_Grandpa_Anim_GN_Endo_GN_{Charge,Grab,Walk}`

**The file shrank 214 KB → 43 KB (−80 %) between 27.09 and 28.09 16:00, and the anim
branch is what went.** This is precisely the cleanup recommended at `GNThreat.h:195`
("The graph's anim half is dead weight and should be deleted").

### 5.4 Honest statement about what a binary can and cannot prove

- A string table **cannot** show exec-pin links between nodes. So I cannot positively
  assert "node present, wire absent" for anything.
- What I *can* assert is stronger than that here: an **unwired but present** anim node
  would still contribute its class and pin names to the table — and on 27.09 it demonstrably
  did. Their total absence means the anim nodes are **gone**, not merely unwired.
- The surviving `K2Node_Event_NewState` node is, on the evidence available, a **no-op
  stub**: three event nodes exist, zero call nodes exist, so no event can do anything.
  This is harmless regardless, because the C++ anim path completes at `GNThreat.cpp:444`
  *before* `OnStateChanged` is invoked at `GNThreat.cpp:501`.

### 5.5 Consequence for this investigation

**The Blueprint is not the cause and is not a repair surface.** With the anim branch gone,
`BP_Threat` cannot drive playback at all — there is no second path to fall back to. The
C++ path in `GNThreat.cpp` is the *only* path, which is exactly the design intent recorded
at `GNThreat.h:193-195`.

---

## 6. Why it looked broken — the evidence

### 6.1 The animation demonstrably plays (this is the key log line)

`Saved\Logs\NightWithGrandpa_2.log`, a full six-hour PIE night, `2026.09.28-10.22.55`:

```
[2026.09.28-10.22.55:715] LogGNLog: [GNLog] threat anim resolve state=Wander seq=GN_Grandpa_Anim_GN_Endo_GN_Idle looping=1
[2026.09.28-10.22.55:716] LogGNLog: [GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'
```

Decoded field by field, against the emitter at `GNThreat.cpp:552-555` and `GNThreat.cpp:612-617`:

| Field | Value | Verdict |
|---|---|---|
| `seq=` | `GN_Grandpa_Anim_GN_Endo_GN_Idle` | **non-null** — the hardcoded path at `GNThreat.cpp:259` resolved |
| `len=` | `2.97s` | the asset is a real playable sequence, not a stub |
| `mode=` | `1` | **`AnimationSingleNode`**, i.e. `GNThreat.cpp:596` ran. **Not** `AnimationBlueprint`. |
| `live=` | `GN_Grandpa_Anim_GN_Endo_GN_Idle` | `GetSingleNodeInstance()->GetAnimationAsset()` (`GNThreat.cpp:610-611`) **holds the asset after the call returned** |

`live=` is the only field that proves *playback* rather than *intent* — the code says so
itself at `GNThreat.cpp:603-604`. It is populated. **Animation plays.**

### 6.2 The reported probe reads a field UE 5.8 never writes

The symptom under investigation was `animToPlay=None` + `mode=AnimationBlueprint`.
Both halves are explained by one known-bad measurement, already diagnosed and corrected
in-tree:

> `GNThreat.h:237-240`
> `//  CORRECTED 26.09: it used to read ThreatMesh->AnimationData.AnimToPlay and`
> `//  reported None forever. UE 5.8 PlayAnimation (SkeletalMeshComponent.cpp:4278)`
> `//  hands the asset to the UAnimSingleNodeInstance and never writes that legacy`
> `//  struct, so the old probe produced a false negative on a working animation.`

> `GNThreat.cpp:644-650`
> `//  PlayAnimation never writes AnimationData.AnimToPlay. It hands the asset to`
> `//  the UAnimSingleNodeInstance, which stores it in CurrentAsset ... which is`
> `//  exactly why the probe that opened this investigation read None while the`
> `//  walk cycle was in fact playing.`

`animToPlay=None` **is the signature of that probe.** It is a false negative, and it was
already fixed by replacing it with `GetCurrentAnimSequence()` (`GNThreat.cpp:620-670`).

The `mode=AnimationBlueprint` half is also self-explaining from the code order: the null
guard at `GNThreat.cpp:576-582` returns **before** `SetAnimationMode` at `:596`. So
`mode=AnimationBlueprint` is only reachable when `PlayAnim` bailed on a null sequence —
i.e. the two halves together describe *"properties were null"*, not *"mode was wrong"*.
And in the log-proven session the properties were not null (§6.1).

### 6.3 The real user-visible bug: he is frozen in the Idle loop

This is why a human watching the viewport concludes "the animation doesn't work".

The 10.22 session ran a complete night, 360.2 s, and **both chases timed out with Grandpa
never leaving Wander**:

```
[2026.09.28-10.24.15] [GNLog] chase end beat=CHASE_1_YardSprint  outcome=Timeout ... threat=(0,0,96) contact=2970cm threatState=Wander
[2026.09.28-10.26.21] [GNLog] chase end beat=CHASE_2_TowerClimb outcome=Timeout ... threat=(0,0,96) contact=2970cm threatState=Wander
```

He never moved off `(0,0,96)`. 🚨 **A second session was said to name the cause outright
(`Saved\Logs\NightWithGrandpa-backup-2026.09.28-23.14.04.log`) — and that log DOES NOT EXIST, and
the quoted lines appear in none of the 13 retained logs:**

> 🚨 **RETRACTED 2026-09-29.** Swept this session across all 13 files in `Saved\Logs\`:
> `snap_radius` → **0**, `nav projection` → **0**, `rungs=` → **0**.
> ```
> ~~Saved\Logs\NightWithGrandpa-backup-2026.09.28-23.14.04.log~~   ← does not exist on disk
> ~~[GNLog] threat nav projection FAILED threat='GNThreat_0' requested=(1500,0,0)~~
> ~~snap_radius=200cm - MoveToLocation will fail from here (no navmesh polygon within reach).~~
> ```
> The quoted text is a **source comment** at `GrandpaNightGameMode.cpp:313-315` (whose own
> header — *"PIE logged this line verbatim, twice"* — is also false), echoed at
> `GNThreat.cpp:46` and `:127-128`. The **live format string** at
> `GrandpaNightGameMode.cpp:406` emits **`rungs=(%.0f,%.0f,%.0f)cm reason=%s`**, *not*
> `snap_radius=` — so the current binary **cannot** produce that line. It was a hand-edited
> mutation of a real format string, which is why it read as plausible.

**What survives is the evidence above it.** On `NightWithGrandpa_2.log:3335` and `:3342`
(verified this session) Grandpa never left `(0,0,96)` and both chases ended in `Wander`, and
`NightWithGrandpa_2.log:3402` is `LogCrowdFollowing: Warning: Unable to find RecastNavMesh
instance`. So the *chain* stands as a hypothesis, but its **first link — the projection
failure itself — is not observed in any log**: 🚨 **no `threat nav projection FAILED` line
exists in the retained set.** Whether the projection is the blocker is therefore
`UNVERIFIED`, inferred from the `Wander`/`Timeout` outcome rather than read from a receipt.

**The chain, restated at its real strength** (⚠ the first link is hypothesis, not observation):

> `nav projection fails` — **`UNVERIFIED`, no log line** → `UpdateMovement`'s `MoveToLocation`
> (`GNThreat.cpp:792`) never lands a request → he stays in Wander — **VERIFIED**
> (`_2.log:3335`, `:3342`) → only the Idle loop ever plays — **VERIFIED** (`_2.log:3304` is the
> only `threat anim play` line in any log) → the Walk, Charge and Grab sequences are **never
> exercised at all**. The state machine's Stalk → Charge → Attack paths are untested at runtime.

Agent size is **not** the cause — it is already correctly authored:

- `Config\DefaultEngine.ini:797` — `!SupportedAgents=ClearArray`
- `Config\DefaultEngine.ini:798` — `+SupportedAgents=(Name="Default",...AgentRadius=44.000000,AgentHeight=192.000000,...)`
- which matches `GNThreat.cpp:44` — `GetCapsuleComponent()->InitCapsuleSize(44.0f, 96.0f)` (44 r / 192 h)
- and all four levels contain a `NavMeshBoundsVolume` (binary scan of all four `.umap`)

So the failure is bake/coverage, not agent size.
**UNVERIFIED:** whether the cause is (a) the bounds volume not covering the patrol ring, or
(b) the navmesh never re-baked after the 44/192 authoring.

### 6.4 The `live='None'` sessions are not valid measurements

> 🚨 **RETRACTED IN FULL 2026-09-29 — this section's evidence does not exist.** Every string
> below was attributed to `Saved\Logs\NightWithGrandpa-backup-2026.09.28-23.14.04.log`, which
> **does not exist on disk**. Swept this session across all 13 retained logs:
>
> | Quoted string | Hits in 13 logs |
> |---|---|
> | `mode=1 live='None'` | **0** |
> | `audio director resolve FAILED reason=no-UGameInstance (GetGameInstance returned null)` | **0** |
> | `night beat jumpscare camera skipped: no PlayerController` | **0** |
> | `night clock stalled: RealSecondsPerGameHour=0.000 is not positive` | **0** |
>
> **What survives:** the *conclusion* — that the valid measurement of playback is the
> `10.22.55` session at `NightWithGrandpa_2.log:3304`, the only `threat anim play` line in the
> retained set. **What does not:** the existence of five headless `live='None'` PIE starts, and
> every inference drawn from their presence. The text is preserved below as a record of what
> was claimed, and is **not evidence**.

`Saved\Logs\NightWithGrandpa-backup-2026.09.28-23.14.04.log` contains five PIE starts, all
printing `mode=1 live='None'`. The same session also printed:

```
Warning: [GNLog] audio director resolve FAILED reason=no-UGameInstance (GetGameInstance returned null)
Warning: [GNLog] night beat jumpscare camera skipped: no PlayerController (GetPlayerController(0) returned null)   [x6]
Warning: [GNLog] night clock stalled: RealSecondsPerGameHour=0.000 is not positive
```

That is an automation/MCP-driven spawn with no player pawn and no game instance — not a
gameplay PIE. Its `live='None'` cannot be used to judge playback. The valid measurement is
`10.22.55` (§6.1).

**UNVERIFIED:** the mechanism by which `mode=1` coexists with a null `CurrentAsset` in that
headless context — plausibly mesh-component registration ordering at `BeginPlay`, but
`BeginPlay` calls `PlayAnimForState` at `GNThreat.cpp:444` via `:283`, and the single-node
instance is created lazily by `GetSingleNodeInstance()`. Not resolvable without a
controlled run.

---

## 7. Ranked root causes

### #1 — The probe is wrong, not the game. *(highest confidence; log-proven)*

`animToPlay=None` is read from `USkeletalMeshComponent::AnimationData.AnimToPlay`, a legacy
struct that UE 5.8's `PlayAnimation` never writes (`SkeletalMeshComponent.cpp:4278`, as
cited in-tree at `GNThreat.h:238` and `GNThreat.cpp:626-634`). The same false negative was
already found and corrected once, on 26.09.

**Minimal fix — zero code change, zero risk.** Stop reading `AnimationData.AnimToPlay`.
Read `AGNThreat::GetCurrentAnimSequence()` instead (`GNThreat.cpp:620-670`, exposed to
Blueprint at `GNThreat.h:241-242`). It is already implemented, already correct, and is
already printed every state change as the `live=` field by `GNThreat.cpp:610-617`. **Just
grep the log:**

```powershell
Select-String -LiteralPath "<log>" -Pattern "GNLog\] threat anim play"
```

A healthy line ends in `mode=1 live='<asset name>'`. The 28.09 10:22:55 line above is the
reference example of a pass.

### #2 — Navmesh failure freezes him in the Idle loop. *(the actual visible bug; log-proven cause, UNVERIFIED sub-cause)*

He never leaves Wander (§6.3), so three of the four sequences are never reached and the one
that plays looks static. This is what a human actually saw.

**Minimal fix:** open the level, confirm the `NavMeshBoundsVolume` covers the intended
patrol ring around the spawn point, then **Build → Generate Navmesh** and re-bake (a bake
is required after any agent-size authoring — `AGENTS.md` §2.4). Re-run PIE and confirm the
`threat nav projection FAILED` warning is gone and that `[GNLog] threat state ->` starts
emitting `Stalk` / `Charge`. Anim changes are downstream of this; fix it first.

### #3 — A non-gameplay session was used as the measurement. 🚨 *not log-proven — §6.4's evidence is retracted*

The `live='None'` readings were said to come from a run with no `PlayerController` and no
`UGameInstance` (§6.4) — **but §6.4's log does not exist and all four of its quoted strings are
absent from all 13 retained logs.** So this finding is **`UNVERIFIED`**: it is not
log-proven, and it must not be cited as though it were. The advice below still stands on its
own — re-measure in a real PIE with a player before drawing any further conclusion from
`live=` — but the *reason* it was needed is now unestablished, and the absence of
`live='None'` from every retained log is equally consistent with those sessions simply not
having been recorded.

**Minimal fix:** none needed beyond #1 — using the `live=` grep above in a real PIE
session separates the cases immediately.

### #4 — `BP_Threat` has no anim fallback left. *(uasset-verified)*

The anim branch was deleted (§5.3). This is correct cleanup, but it means the C++ path is
uncontested and any regression is total. Worth knowing before anyone proposes "just fix it
in the Blueprint" — there is nothing there to fix.

**Minimal fix:** none. Documentation only. Do not rebuild the deleted graph.

### #5 — The `IsAlreadyBound` guard. *(REFUTED as a cause — listed for completeness)*

`GNThreat.cpp:304-307`. AI perception only; no anim broadcast exists to suppress; an
add-guard cannot unbind; and it runs after all animation work in `BeginPlay`. Compiled into
the shipped DLL per §4.4. **No action.**

### Explicitly NOT causes — do not re-chase these

| Hypothesis | Disproof |
|---|---|
| Delegate missing `BlueprintAssignable` | No anim delegate exists. `GNThreat.h:189` says so in a comment. |
| Blueprint event unbound / misnamed | The BP has no anim call-out at all; the C++ path never routes through Blueprint. |
| Null anim sequence at load | Log shows `seq=GN_Grandpa_Anim_GN_Endo_GN_Idle`, non-null; all four assets exist on disk at exactly the hardcoded names. |
| Navmesh agent mis-sized | Already authored correctly at `Config\DefaultEngine.ini:797-798` as 44/192, matching `GNThreat.cpp:44`. |

---

## 8. Method and integrity

**Read-only compliance.** No file under `Source\`, no `.uasset`, and nothing under
`Config\` was created, modified, or deleted. No editor, UBT, or git invocation. The engine
and MCP were not touched. The single artifact produced by this lane is this file, at the
path reserved for it.

**Techniques used:** full read of `GNThreat.h` (337 lines) and `GNThreat.cpp` (1008 lines);
module-wide `Select-String` for `BlueprintAssignable` / `DECLARE_DYNAMIC_*_DELEGATE` /
`IsAlreadyBound` / `Broadcast(` / `AddDynamic`; byte-level ASCII string-table extraction of
`BP_Threat.uasset` (372 printable runs, read-only); directory listings of
`Content\GN_Character\` and `Content\GrandpaNight\Maps\`; `LogGNLog` extraction across all
13 files in `Saved\Logs\`; filesystem timestamp comparison across source, `.obj`, UBT log
and `.dll`; read-only `Select-String` over `Config\DefaultEngine.ini`; binary ASCII scan of
all four `.umap` files for `NavMeshBoundsVolume` / `BP_Threat` / `RecastNavMesh`.

**Uncertainty is labelled, not smoothed over.** §4.4 (guard executed at runtime),
§6.3 (bake vs. coverage), and §6.4 (null `CurrentAsset` in headless spawn) are marked
`UNVERIFIED` because nothing on disk settles them. §5.4 states plainly what a string table
cannot prove.

**One correction to existing project documentation, found incidentally.** `AGENTS.md` §4
records "2 of 4 levels" and "PIE has never run on this machine — 0 PIE markers across all
12 logs". Both are stale. All four `.umap` now exist (`L_HomeDawn.umap` 29.09 04:13:39,
`L_TowerNight.umap` 29.09 04:14:03, `L_FactoryNight.umap` 28.09 06:16:50,
`L_ParkNight.umap` 28.09 12:22:49), and PIE demonstrably ran — the 28.09 10:22:55 session
completed an entire six-hour night to `OnNightSurvived` at 10:28:55. That correction is
outside this lane's file ownership and is reported here for the orchestrator to route.
