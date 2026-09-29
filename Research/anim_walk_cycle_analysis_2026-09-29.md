# Grandpa's walk cycle — root cause analysis

**Lane:** read-only animation diagnosis. **Date:** 2026-09-29.
**Scope:** why `BP_Threat_C_0` walks but does not play a walk cycle in PIE.
**Constraint honoured:** no editor, no UBT, no MCP :8000, no existing file modified.

---

## 0. Headline — the premise of the investigation is wrong

**He does animate. He animates with IDLE.**

`Source/GrandpaNight/GNThreat.cpp:1196-1201` emits a playback receipt, and the live logs carry it:

```
NightWithGrandpa-backup-2026.09.29-15.07.51.log:3327
[GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'
```

Read that line field by field — it is a complete, unambiguous playback confirmation:

| Field | Value | Meaning |
|---|---|---|
| `mode=1` | `EAnimationMode::AnimationSingleNode` | the component is in the one mode that needs no AnimBlueprint |
| `live='...Idle'` | `UAnimSingleNodeInstance::GetAnimationAsset()` returned the asset **after** `PlayAnimation` returned | the sequence is installed on the instance and being evaluated |
| `looping=1 len=2.97s` | — | it is cycling, not frozen on frame 0 |

The same log shows him **physically walking the whole session** — 12 move requests in that one PIE run, with his actor position advancing `(700,700,348)` → `(248,1124,348)` → `(884,1124,348)` → `(1226,866,348)`, all with `walkable=1` (`…-15.07.51.log:3353-3387`).

So the true statement is not *"the anim does not execute"*. It is:

> **He executes the Idle loop, for the entire session, while walking.** The walk cycle is bound to a state he never enters.

The root cause is a **one-line content binding**, not a code path, not a delegate, not a missing asset, and not a probe artefact. See §5.

---

## 1. Does a `GN_Walk` sequence exist on disk? — **YES**

All four sequences exist, in `Content\GN_Character\` (note: **not** in `Content\GrandpaNight\`, which contains only `Cutscenes/` and `Maps/`):

| File | Bytes | LastWriteTime |
|---|---|---|
| `E:\GNight\Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Idle.uasset` | 47,113 | 14.09.2026 23:04:56 |
| `E:\GNight\Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Walk.uasset` | **49,734** | 14.09.2026 23:04:56 |
| `E:\GNight\Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Charge.uasset` | 58,788 | 14.09.2026 23:04:56 |
| `E:\GNight\Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Grab.uasset` | 46,518 | 14.09.2026 23:04:56 |

Each was probed by ASCII name-table extraction, not by a text grep. All four contain the strings `AnimSequence` **and** `GN_Grandpa_Skeleton` — i.e. each is a real `UAnimSequence` bound to the correct skeleton, not an empty shell or a mis-import:

```
GN_Grandpa_Anim_GN_Endo_GN_Walk    bytes=49734  AnimSequence=True  GN_Grandpa_Skeleton=True
GN_Grandpa_Anim_GN_Endo_GN_Idle    bytes=47113  AnimSequence=True  GN_Grandpa_Skeleton=True
GN_Grandpa_Anim_GN_Endo_GN_Charge  bytes=58788  AnimSequence=True  GN_Grandpa_Skeleton=True
GN_Grandpa_Anim_GN_Endo_GN_Grab    bytes=46518  AnimSequence=True  GN_Grandpa_Skeleton=True
```

**There is no content gap.** The objective's fallback hypothesis ("if `GN_Walk` does NOT exist, that is the answer and the fix is a content gap") is **ruled out**. Do not import anything.

`GN_Grandpa_Skeleton.uasset` (6,794 B) and `GN_Grandpa.uasset` (77,400,936 B) are the matching skeleton and mesh.

---

## 2. The animation path, function by function

Everything is in `Source/GrandpaNight/GNThreat.{h,cpp}`. There are exactly **four** functions in the chain and **two** call sites.

### 2.1 `SetState(EGNThreatState)` — the single funnel — `GNThreat.cpp:988-1086`

The **only** call site of `PlayAnimForState` is line **1028**, deliberately hoisted *above* the state-specific `switch` so the sequence resolves while the mesh is still visible and ticking:

```cpp
// GNThreat.cpp:992-995  — the no-op guard
if (bHasEnteredState && State == NewState)
{
    return;
}
```
```cpp
// GNThreat.cpp:1004
UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat state -> %s"), GNThreatStateName(NewState));
// GNThreat.cpp:1028
PlayAnimForState(NewState);
```
```cpp
// GNThreat.cpp:1085  — the Blueprint hook runs LAST
OnStateChanged(NewState);
```

`bHasEnteredState` (`GNThreat.h:309`) exists so the very first `SetState(Wander)` at `GNThreat.cpp:867` does **not** early-out even though `State` already defaults to `Wander` (`GNThreat.h:303`).

### 2.2 `PlayAnimForState(EGNThreatState)` — the resolution table — `GNThreat.cpp:1088-1142`

The state → sequence mapping is a `switch` that reads five **`UPROPERTY` fields**, not literal paths:

```cpp
// GNThreat.cpp:1100-1134
switch (NewState)
{
case EGNThreatState::Wander:   Sequence = AnimWander;   bLooping = true;  break;   // :1102-1105
case EGNThreatState::Stalk:    Sequence = AnimStalk;    bLooping = true;  break;   // :1107-1110
case EGNThreatState::Charge:   Sequence = AnimCharge;   bLooping = true;  break;   // :1112-1123
case EGNThreatState::Attack:   Sequence = AnimAttack;   bLooping = false; break;   // :1125-1128
case EGNThreatState::Retreat:  Sequence = AnimRetreat;  bLooping = true;  break;   // :1130-1133
}
```
```cpp
// GNThreat.cpp:1136-1139  — the resolve log
UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat anim resolve state=%s seq=%s looping=%d"), ...);
// GNThreat.cpp:1141
PlayAnim(Sequence, bLooping);
```

`Charge` is `bLooping = true` (`:1122`) with a long comment at `:1114-1121` recording that it used to be `false`, which froze him on the last frame for the rest of a 12 s state. `Attack` is the only non-looping request (`:1127`) — Grab is the terminal one-shot.

The five properties are declared `GNThreat.h:215-228` (`AnimWander`, `AnimStalk`, `AnimCharge`, `AnimAttack`, `AnimRetreat`), all `EditAnywhere` `TObjectPtr<UAnimSequence>`.

### 2.3 The defaults that decide everything — `BeginPlay`, `GNThreat.cpp:836-864`

Because every level and the BP leave all five properties **null**, the C++ is the sole authority. This is the whole binding table:

```cpp
// GNThreat.cpp:836-839
auto ResolveDefault = [](const TCHAR* Path) -> UAnimSequence*
{
    return Cast<UAnimSequence>(StaticLoadObject(UAnimSequence::StaticClass(), nullptr, Path));
};
```
```cpp
// GNThreat.cpp:841-844     <-- ***THE BUG IS HERE***
if (!AnimWander)
{
    AnimWander = ResolveDefault(TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle.GN_Grandpa_Anim_GN_Endo_GN_Idle"));
}
// GNThreat.cpp:845-850
if (!AnimStalk)
{
    // Stalk reuses the walk cycle: creeping and walking are the same gait at
    // two speeds, and there is no separate Stalk sequence on disk.
    AnimStalk = ResolveDefault(TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk.GN_Grandpa_Anim_GN_Endo_GN_Walk"));
}
// GNThreat.cpp:851-854
if (!AnimCharge)   { AnimCharge  = ResolveDefault(TEXT(".../GN_Grandpa_Anim_GN_Endo_GN_Charge.GN_Grandpa_Anim_GN_Endo_GN_Charge")); }
// GNThreat.cpp:855-860
if (!AnimAttack)   { AnimAttack  = ResolveDefault(TEXT(".../GN_Grandpa_Anim_GN_Endo_GN_Grab.GN_Grandpa_Anim_GN_Endo_GN_Grab")); }
// GNThreat.cpp:861-864
if (!AnimRetreat)  { AnimRetreat = ResolveDefault(TEXT(".../GN_Grandpa_Anim_GN_Endo_GN_Walk.GN_Grandpa_Anim_GN_Endo_GN_Walk")); }
```

**The resolved mapping on disk today:**

| State | Sequence actually bound | Loop | What he looks like |
|---|---|---|---|
| `Wander` | **`GN_Idle`** (2.97 s) | yes | **sliding on his feet** |
| `Stalk` | `GN_Walk` | yes | walking |
| `Charge` | `GN_Charge` | yes | running |
| `Attack` | `GN_Grab` | no | lunge |
| `Retreat` | `GN_Walk` | yes | walking |

`Wander` — the *patrol* state, the one state in which he is definitionally **walking around** — is bound to **Idle**. The walk cycle is bound to `Stalk` and `Retreat`, which he never reaches (§4).

This also explains the gap against the objective: the objective records *"saved Walk pins for `Wander/Stalk/Retreat -> Walk`"*. **Those pins were never saved anywhere** (§6.2). Only `Stalk` and `Retreat` happen to be Walk, and only because C++ hardcodes them that way. `Wander` is Idle.

### 2.4 `PlayAnim(UAnimSequence*, bool)` — the actual call — `GNThreat.cpp:1144-1202`

```cpp
// GNThreat.cpp:1148-1152
USkeletalMeshComponent* ThreatMesh = GetMesh();
if (!ThreatMesh) { return; }
```
```cpp
// GNThreat.cpp:1160-1166
if (!NewAnimToPlay)
{
    const UAnimSequence* StillPlaying = GetCurrentAnimSequence();
    UE_LOG(LogGNLog, Warning, TEXT("[GNLog] threat anim resolve=None, mesh keeps '%s'"),
        StillPlaying ? *StillPlaying->GetName() : TEXT("None"));
    return;
}
```
```cpp
// GNThreat.cpp:1180-1181
ThreatMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);
ThreatMesh->PlayAnimation(NewAnimToPlay, bInLooping);
```
```cpp
// GNThreat.cpp:1194-1201  — the playback receipt
const UAnimSingleNodeInstance* SingleNodeInstance = ThreatMesh->GetSingleNodeInstance();
const UAnimationAsset* LiveAsset = SingleNodeInstance ? SingleNodeInstance->GetAnimationAsset() : nullptr;
UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat anim play '%s' looping=%d len=%.2fs mode=%d live='%s'"), ...);
```

The `SetAnimationMode` call at `:1180` is **redundant but harmless** — the engine does it itself (see §6.1). It is kept as a defensive explicit statement.

### 2.5 `GetCurrentAnimSequence()` — the corrected probe — `GNThreat.cpp:1204-1254`

Reads the single-node instance, **not** the legacy struct:

```cpp
// GNThreat.cpp:1237-1253
const USkeletalMeshComponent* ThreatMesh = GetMesh();
if (!ThreatMesh) { return nullptr; }
const UAnimSingleNodeInstance* SingleNodeInstance = ThreatMesh->GetSingleNodeInstance();
if (!SingleNodeInstance) { return nullptr; }
return Cast<UAnimSequence>(SingleNodeInstance->GetAnimationAsset());
```

---

## 3. Every gate that could stop an anim, with verdicts

Exhaustive. The anim chain has **no** velocity gate, **no** `bIsMoving` gate, **no** PathFollowing delegate, **no** timer, and **no** per-frame logic at all.

| # | Gate | Location | Verdict |
|---|---|---|---|
| G1 | No-op transition early-out `if (bHasEnteredState && State == NewState) return;` | `GNThreat.cpp:992-995` | **RULED OUT as a cause.** It cannot suppress the first entry (`bHasEnteredState` is false on the `BeginPlay` call, `:867`). It *does* mean a re-entry to the same state never re-plays — harmless. |
| G2 | Null-mesh guard `if (!ThreatMesh) return;` | `GNThreat.cpp:1149-1152` | **RULED OUT.** `live=` is non-`None`, so `GetMesh()` returned a valid component. |
| G3 | Null-sequence guard `if (!NewAnimToPlay) { warn; return; }` | `GNThreat.cpp:1160-1166` | **RULED OUT.** Never fired — the `threat anim resolve=None` warning has **0 line hits in all 14 logs**, and every session emitted a real `anim play` line instead. |
| G4 | Blueprint graph gate | `Content\GN_Character\BP_Threat.uasset` | **RULED OUT — no anim graph exists at all.** See §6.2. There is no anim node to fail. |
| G5 | `bEnableAnimation` (engine) — `if(!bEnableAnimation){ warning; return; }` | `SkeletalMeshComponent.cpp:4280-4284` | **RULED OUT.** The string `Animation is currently disabled` has **0 line hits in all 14 logs**, and playback is positively confirmed by `live=`. |
| G6 | Animation mode (`animClass` null + `AnimationBlueprint`) | would block at `PlayAnimation` | **RULED OUT.** `mode=1` proves `AnimationSingleNode` is active. This is exactly the failure the code comments at `:1168-1179` describe, and it is fixed. |
| G7 | Loop flag on the playing sequence | `GNThreat.cpp:1104/1109/1122/1127/1132` | **RULED OUT as a cause of "no walk".** `looping=1` on the Idle. The non-looping-freeze trap is real but only ever applied to `Attack`/Grab, correctly, and `Charge` was already fixed at `:1122`. |
| G8 | Skeleton mismatch (sequence would not evaluate) | n/a | **RULED OUT.** `live=` returns the asset and `mode=1`; all four sequences carry `GN_Grandpa_Skeleton` in their name tables. |
| G9 | State machine never leaving `Wander` | `GNThreat.cpp:1288-1630`, `TransitionCheck` | **CONFIRMED — but this is a *separate* defect, in the AI lane.** See §4. It is *not* an anim gate: it is the reason the wrong anim is the one that plays. |
| G10 | **Wrong sequence bound to `Wander`** | `GNThreat.cpp:843` | **CONFIRMED — THIS IS THE DEFECT.** The anim is issued, resolved, installed and playing. It is simply the wrong asset: Idle, in the one state where he walks. |

**On the "delegates" question specifically** (objective item 7 proposed checking "GNThreat.h delegate declaration/BlueprintAssignable + BP event node"):

- There is **no `BlueprintAssignable` delegate anywhere in `GNThreat.h`.** Grep of the whole module returns exactly one, and it is unrelated: `GNVoiceSubsystem.h:117`.
- The anim is driven by a **direct C++ call** to `USkeletalMeshComponent::PlayAnimation` (`GNThreat.cpp:1181`). No delegate, no event dispatch.
- Three `BlueprintImplementableEvent`s exist on the class — `OnStateChanged` (`GNThreat.h:246-247`), `OnAttackLunge` (`:249-250`), `OnScaredOff` (`:252-253`) — but only `OnStateChanged` is called on the anim path (`GNThreat.cpp:1085`), and it is called *after* `PlayAnimForState` has already run. `OnAttackLunge`/`OnScaredOff` fire at `:1047`/`:1076`.

**The prior session's conclusion is CONFIRMED**: the delegate theory was wrong, direct `PlayAnimation` works, and there is no anim delegate to break.

---

## 4. The second, separate defect: he never leaves `Wander`

Census of **every** `threat state ->` line across **all 14 logs on disk** (line-hit counting via `[System.IO.File]::ReadAllLines`, never `.Matches.Count`):

```
NightWithGrandpa_2-backup-2026.09.28-11.10.03.log  ::  Wander
NightWithGrandpa-backup-2026.09.29-13.48.47.log    ::  Wander
NightWithGrandpa-backup-2026.09.29-13.57.19.log    ::  Wander
NightWithGrandpa-backup-2026.09.29-14.05.31.log    ::  Wander
NightWithGrandpa-backup-2026.09.29-14.12.43.log    ::  Wander
NightWithGrandpa-backup-2026.09.29-14.16.42.log    ::  Wander
NightWithGrandpa-backup-2026.09.29-15.01.00.log    ::  Wander
NightWithGrandpa-backup-2026.09.29-15.07.51.log    ::  Wander
NightWithGrandpa-backup-2026.09.29-15.07.51.log    ::  Wander
TOTAL state transitions logged = 9     (9 PIE sessions)
```

**Non-`Wander` transitions: `-> Stalk` / `-> Charge` / `-> Attack` / `-> Retreat` = 0 in all 14 logs.**

The GameMode's own chase system confirms the mismatch from the other side — it *expects* Charge and *gets* Wander (`…-15.07.51.log:3365`, `:3378`):

```
[GNLog] chase start  beat=CHASE_1_YardSprint ... threat=(564,259,348) contact=760cm threatState=Wander expectedState=Charge ...
[GNLog] chase end    beat=CHASE_1_YardSprint outcome=Timeout elapsed=20.00s of 20.0s ... threatState=Wander outOfContact=0.00s ...
```

**Consequence for this lane:** the walk cycle cannot be observed in PIE by waiting for `Stalk`. `Stalk` is the only other state bound to `GN_Walk`, and it is unreachable. The `Walk` sequence is reachable **only** if `Wander` is repointed at it. That makes the fix in §5 both the fix and the only way to make the walk cycle observable.

This AI defect is **out of scope for this lane** and is flagged, not fixed. Do not conflate it with the anim binding.

---

## 5. The minimal fix

### 5.1 The one-line change that makes the walk cycle play

**File:** `E:\GNight\Source\GrandpaNight\GNThreat.cpp`
**Line:** `843` (inside the `if (!AnimWander)` block opened at `841`)

**From:**
```cpp
AnimWander = ResolveDefault(TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle.GN_Grandpa_Anim_GN_Endo_GN_Idle"));
```
**To:**
```cpp
AnimWander = ResolveDefault(TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk.GN_Grandpa_Anim_GN_Endo_GN_Walk"));
```

This makes the binding match the objective's stated intent (`Wander/Stalk/Retreat -> Walk`) and matches `AnimRetreat` at `:863`, which already resolves `GN_Walk`.

**No asset import is needed. The sequence is already on disk at the exact path the string names** — `E:\GNight\Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Walk.uasset`, 49,734 B, and `StaticLoadObject` with a null `Outer` (`GNThreat.cpp:838`) resolves `/Game/GN_Character/<Name>.<Name>` directly, as it already does for the other four.

**Requires:** a C++ recompile. The other lane owns the build.

### 5.2 What becomes unused, and why that is correct

`GN_Idle` (47,113 B) becomes unreferenced. **Do not delete it.** It is currently the only thing on screen, so it must survive the edit; and the correct follow-up is a locomotion gate (§5.3) that uses it when he is *not* moving. Deleting it now would leave no idle for a stationary spawn.

### 5.3 Recommended follow-up (NOT minimal — separate change, do not bundle)

The C++ anim is purely **state-driven**: it fires once per transition and never again. There is no velocity awareness anywhere in the chain (§3). So after §5.1, he will play `Walk` continuously — including while standing still, which reads as "moonwalking in place" whenever the path-following component reports `Idle`.

If that matters, the clean follow-up is a speed gate in `Tick` (`GNThreat.cpp:1326-1339`), which currently only calls `UpdateMovement` and `TransitionCheck`:

```cpp
// AGNThreat::Tick, GNThreat.cpp:1326-1339
Super::Tick(DeltaSeconds);
if (!bEnabled) { return; }
StateTimer += DeltaSeconds;
UpdateMovement(DeltaSeconds);
TransitionCheck(DeltaSeconds);
```

i.e. compare `GetVelocity().Size2D()` against a small threshold and swap `AnimWander` between `GN_Walk` and `GN_Idle`, calling `PlayAnim(...)`. **This is a design decision for the owner — it is not required to make the walk cycle play, and it must not be folded into the one-line fix.**

### 5.4 What must NOT be "fixed"

- **Do not** add a delegate. There is no anim delegate, and the direct call is proven working (`mode=1 live=…`).
- **Do not** re-add a `PlayAnimation` graph to `BP_Threat`. Its anim half is already gone (§6.2); the C++ path is the intended design (`GNThreat.h:193-195`).
- **Do not** touch `mode`/`animClass` on the mesh. `mode=1` is already correct.
- **Do not** import or convert any animation.

---

## 6. Evidence appendix

### 6.1 Engine contract — every claim in the code's own comments re-verified

Engine source **is** present at `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\` (a prior lane reported it absent; it was looking in the wrong place). All five citations in `GNThreat.cpp:1206-1236` are exact:

`Engine\Source\Runtime\Engine\Private\Components\SkeletalMeshComponent.cpp` (5,767 lines):
```
:4278  void USkeletalMeshComponent::PlayAnimation(class UAnimationAsset* NewAnimToPlay, bool bLooping)
:4280    if(!bEnableAnimation)
:4282      UE_LOGF(LogAnimation, Warning, "PlayAnimation: Animation is currently disabled");
:4283      return;
:4286    SetAnimationMode(EAnimationMode::AnimationSingleNode);
:4287    SetAnimation(NewAnimToPlay);
:4288    Play(bLooping);

:4291  void USkeletalMeshComponent::SetAnimation(UAnimationAsset* NewAnimToPlay)
:4299    UAnimSingleNodeInstance* SingleNodeInstance = GetSingleNodeInstance();
:4300    if (SingleNodeInstance)
:4302      SingleNodeInstance->SetAnimationAsset(NewAnimToPlay, false);
```

`Engine\Source\Runtime\Engine\Classes\Animation\AnimSingleNodeInstance.h`:
```
:34   TObjectPtr<class UAnimationAsset> CurrentAsset;
:75   virtual void SetAnimationAsset(UAnimationAsset* NewAsset, bool bIsLooping=true, float InPlayRate=1.f);
:78   virtual UAnimationAsset* GetAnimationAsset() const;
```

`Engine\Source\Runtime\Engine\Private\Animation\AnimSingleNodeInstanceProxy.cpp` (701 lines) — the non-looping freeze, cited at `GNThreat.cpp:1117`:
```
:606    // if it's not looping, just set play to be false when reached to end
:607    if (!Proxy->bLooping)
:610      if ((CombinedPlayRate < 0.f && Proxy->CurrentTime <= 0.f) || (CombinedPlayRate > 0.f && Proxy->CurrentTime >= Sequence->GetPlayLength()))
:612        Proxy->SetPlaying(false);
```

`USkeletalMeshComponent::PlayAnimation` does **not** write `AnimationData.AnimToPlay` — confirmed, it goes through `UAnimSingleNodeInstance::CurrentAsset` at `:4302`. This is the structural reason the old probe reported `None` forever.

### 6.2 `BP_Threat.uasset` — the anim graph is GONE

`E:\GNight\Content\GN_Character\BP_Threat.uasset`, **43,184 bytes**, last written **28.09.2026 16:00:18** (the spawn-relocation edit). 674 distinct strings recovered from the name table.

**Present:** `K2Node_Event_NewState`, `K2Node_Event_0`, `K2Node_Event_1`, `K2Node_Event_2`, `K2Node_FunctionEntry`, `ExecuteUbergraph_BP_Threat`, `ReceiveBeginPlay`, `OnStateChanged`, `NewState`, `Grandpa|State`, `EGNThreatState`, `EnabledState`, `ENodeEnabledState::Disabled`, `/Script/GrandpaNight.GNThreat`, `/Game/GN_Character/GN_Grandpa` (the **mesh**, assigned to the component).

**ABSENT — and this is the load-bearing part:**
- any `GN_Grandpa_Anim_*` reference — **zero**
- `PlayAnimation`, `AnimationAsset`, `bLooping`, `NewAnimToPlay`
- `K2Node_SwitchEnum`
- `PlayAnim`, `PlayAnimForState`, `Grandpa|Anim`
- any `BlueprintAssignable`

So the anim half of the graph described at `GNThreat.h:174-191` **no longer exists** in the current file. The header's own conclusion at `:193-195` — *"The graph's anim half is dead weight and should be deleted"* — has been carried out. The C++ path is the only anim path, and it works.

### 6.3 No level overrides any anim property

ASCII name-table extraction of all four maps:

| Map | Bytes | `GN_Grandpa_Anim*` refs | `BP_Threat_C` | `AnimWander` |
|---|---|---|---|---|
| `L_ParkNight.umap` | 174,793 | **0** | yes | **no** |
| `L_FactoryNight.umap` | 263,066 | **0** | yes | **no** |
| `L_TowerNight.umap` | 132,877 | **0** | yes | **no** |
| `L_HomeDawn.umap` | 145,245 | **0** | yes | **no** |

All four levels place a `BP_Threat_C` instance and **none** carries an anim property override. This is why `ResolveDefault` (`GNThreat.cpp:836-864`) is the *sole* authority on what plays, and why line `843` is the whole bug.

### 6.4 Instrument discipline

Per the known machine traps, every count in this report was produced with:
- `[System.IO.File]::ReadAllLines()` — counts physical lines including blanks;
- `Where-Object { $_ -like '*pattern*' }` piped to `@(...)` and `.Count` on the resulting **line array** — never `Select-String -AllMatches` `.Matches.Count`, which is empty on this machine;
- no `rg` (not installed).

A **zero** reported here is a measured line-count zero against those instruments, on files whose non-zero behaviour was independently demonstrated (e.g. `threat anim play` = 9 hits, `threat anim resolve` = 9 hits, on the same files where `animToPlay` = 0).

---

## 7. What a fixed PIE run must print

The next lane must **prove**, not assume. Grep `Saved\Logs\NightWithGrandpa*.log` for these exact substrings.

### 7.1 The proof that the fix landed (mandatory, immediate)

```
threat anim resolve state=Wander seq=GN_Grandpa_Anim_GN_Endo_GN_Walk looping=1
threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Walk' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Walk'
```

Two things must change from the current baseline, and **both** are load-bearing:
- `seq=` must read `..._Walk`, not `..._Idle`;
- `live='GN_Grandpa_Anim_GN_Endo_GN_Walk'` must be non-`None` — this is the field that proves *playback* rather than *intent*.

`mode=1` must remain `1`. If it reads `0`, the `SetAnimationMode` at `:1180` regressed.

### 7.2 The walk must be concurrent with the move (this is what "animating" means)

In the **same log, interleaved**, there must be at least one:

```
threat move request state=Wander result=RequestSuccessful ... walkable=1 ...
```

with the `actor=(x,y,z)` field differing between two successive move-request lines. This proves the walk cycle and the physical walk were happening at once — the pairing the current build never produces, because `GN_Idle` plays whether he moves or not.

### 7.3 The negatives that must stay zero

Any hit in these is a **failure**, not a warning:

```
threat anim resolve=None, mesh keeps '...'      -> 0 hits   (null sequence: G3)
Animation is currently disabled                -> 0 hits   (bEnableAnimation: G5)
```

### 7.4 Not expected yet — do not treat as a regression

```
threat state -> Stalk
threat state -> Charge
threat state -> Attack
threat state -> Retreat
```

Currently **0 in all 14 logs** (§4). After the one-line fix these will **still** be 0, because the state machine defect is separate and out of this lane's scope. A run showing only `-> Wander` with `seq=..._Walk` and `live='..._Walk'` is a **PASS** for this lane. Do not hold the anim fix hostage to the AI fix, and do not hold the AI fix hostage to this one.

### 7.5 Exact commands for the next lane

```powershell
$L = [System.IO.File]::ReadAllLines("E:\GNight\Saved\Logs\NightWithGrandpa.log")
"lines = $($L.Count)"                                        # prove the instrument first
for($i=0;$i -lt $L.Count;$i++){
  if($L[$i] -like '*threat anim*' -or $L[$i] -like '*threat state ->*' -or $L[$i] -like '*threat move request*'){
    "  :$($i+1)  $($L[$i].Trim())"
  }
}
```

---

## 8. Verdict summary

| Question | Answer |
|---|---|
| Does `GN_Walk` exist on disk? | **YES** — `Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Walk.uasset`, 49,734 B, real `AnimSequence` on `GN_Grandpa_Skeleton` |
| Is the anim request issued? | **YES** — every PIE session, at `SetState(Wander)` |
| Is it playing? | **YES** — `mode=1 live='...'` proves the asset is installed on the single-node instance |
| Direct call, delegate, or BP event? | **Direct C++ call** to `USkeletalMeshComponent::PlayAnimation` (`GNThreat.cpp:1181`). No anim delegate exists. |
| Is there a gate stopping it? | **No gate is stopping playback.** The gate that decides *which* animation is `:843` — and it picks Idle. |
| Is `animToPlay=None` a real failure? | **No — a false negative from a retired probe.** See §9. |
| The actual defect | **`GNThreat.cpp:843` binds `Wander` (the patrol/walking state) to `GN_Idle` instead of `GN_Walk`.** |
| Fix | One line. Repoint to `GN_Grandpa_Anim_GN_Endo_GN_Walk`. Rebuild. No content import. |

---

## 9. The `animToPlay=None` / `mode=AnimationBlueprint` probe

**Finding code location:** the string `animToPlay` is emitted by **no line in this project**.
Measured line-hit count across all 14 logs: **0**.

It is a **MCP property-bridge artifact**, not a log field. The original probe read the legacy struct `USkeletalMeshComponent::AnimationData.AnimToPlay` (type `FSingleAnimationPlayData`) through the property bridge. Two independent facts make that read always fail:

1. `USkeletalMeshComponent::PlayAnimation` **never writes it**. Verified at `SkeletalMeshComponent.cpp:4278-4289` — it calls `SetAnimation`, which at `:4302` hands the asset to `UAnimSingleNodeInstance::SetAnimationAsset`, storing it in `CurrentAsset` (`AnimSingleNodeInstance.h:34`). `FSingleAnimationPlayData` is legacy and untouched by this path.
2. `AnimationData` is not a reflected/Blueprint-visible property, so the bridge could not reliably read it regardless.

`mode=AnimationBlueprint` was likewise a snapshot of the component's *pre-fix* `AnimationMode` (raw value `0`), taken before `SetAnimationMode(AnimationSingleNode)` at `GNThreat.cpp:1180` took effect — the exact hazard documented at `:1174-1179`.

**Verdict: both fields were false negatives from a measurement bug, and the prior session's conclusion is confirmed.** The code now says so in its own comments:

> *"That was a MEASUREMENT bug, not a playback bug."* — `GNThreat.cpp:1208`

The corrected probe is `GetCurrentAnimSequence()` (`GNThreat.cpp:1204-1254`), which reads `GetSingleNodeInstance()->GetAnimationAsset()` — *"This is the accessor the engine itself uses, so it cannot drift again."* (`GNThreat.cpp:1236`). Its output is the `live=` field in the `:1196` log line, and it is non-`None` in every real session.

**Practical consequence:** never re-introduce an `AnimationData.AnimToPlay` read. Grep for `live=` in the `:1196` line instead. And note that the current symptom — *Idle while walking* — would **never** have been caught by any `animToPlay` probe, because that probe reports on *whether something plays*, not *whether the right thing plays*. `seq=` and `live=` together are the only fields that catch this class of bug.

---

*Read-only lane. One file created: `Research/anim_walk_cycle_analysis_2026-09-29.md`. No existing file modified. No editor, build, or MCP session touched.*
