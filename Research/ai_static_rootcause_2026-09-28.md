# AI static in PIE, and the audio-director skips — 2026-09-28

**Lane A9.** Scope: `Source/GrandpaNight/GrandpaNightGameMode.{h,cpp}` only.
**Citation convention:** project line numbers are as read at the start of this pass,
before this lane's own edits shifted `GrandpaNightGameMode.h` down by one line from
line 14 onward. Engine citations are 5.8.3 at `C:\Users\Ignat\UE5.8\UE_5.8`.

---

## 0. The evidence this is built on

`Saved/Logs/NightWithGrandpa_2.log`, PIE session **10:22:55.606 → 10:31:52.820**
(level `UEDPIE_0_L_ParkNight`). Nothing outside that window is used.

```
[10.22.55:600] [GNLog] director up: registry=61 clips (generated=49 music=12), ... path=E:/GNight/
[10.22.55:710] [GNLog] threat collision profile=Custom enabled=3 objectType=5 pawn=2 worldStatic=0 physicsBody=0
[10.22.55:715] [GNLog] threat state -> Wander
[10.22.55:716] [GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='...'
[10.22.55:755] [GNLog] loaded .../Park_Ambience.wav: 1 ch, 48000 Hz, 12.00 s (looped)
[10.22.55:760] [GNLog] MIXER state=EGNThreatAudioState::Wander xfade=0 beds=[rain:Park_Ambience@-6.0dB][wind:Wind_Bed_Low@-9.0dB][room:silent] ... pool=0/12 cached=2/2.20MB
[10.23.55:427] [GNLog] Warning: BEAT HourMark  gdd=GDD.md:49 skipped reason=no-UGNAudioDirector
[10.23.55:428] [GNLog] chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.2s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander expectedState=Charge ... gate=1
[10.24.15:427] [GNLog] chase end   beat=CHASE_1_YardSprint outcome=Timeout elapsed=20.00s of 20.0s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander outOfContact=0.00s stamina=6.00/6.00 gate=0
[10.25.55:428] [GNLog] chase start beat=CHASE_2_TowerClimb  trigger=clock-3.00h elapsed=180.2s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander expectedState=Stalk ... gate=1
[10.26.21:428] [GNLog] chase end   beat=CHASE_2_TowerClimb  outcome=Timeout elapsed=26.00s of 26.0s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander outOfContact=0.00s stamina=8.00/8.00 gate=0
[10.28.55:428] [GNLog] night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.004 elapsed_s=360.214
[10.31.52:820] LogCrowdFollowing: Warning: Unable to find RecastNavMesh instance while trying to create UCrowdManager instance
```

Editor-side nav build, same file, **before** PIE:

```
[08.59.30:708] LogNavigationDataBuild: Display: RebuildAll building NavData: Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.
[08.59.45:301] LogNavigationDataBuild: Display: FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build time: 14.56s
```

---

## 1. `reason=no-UGNAudioDirector` is a RESOLVER BUG, not a missing director

**The director is alive and mixing.** `director up: registry=61 clips` and the
`MIXER ... beds=[rain:...][wind:...]` line are both emitted from inside the
director itself, during the PIE session. The brief's premise — "the director class
exists but no instance exists in `L_ParkNight`" — is **false as written**: it is not
an actor, so it is not in the level, and it does not need to be.

### The class

`GNAudioDirector.h:395-396`

```cpp
UCLASS()
class GRANDPANIGHT_API UGNAudioDirector : public UGameInstanceSubsystem, public FTickableGameObject
```

It is **neither** a `UActorComponent` **nor** an `AActor`. It is a
`UGameInstanceSubsystem`, which the engine's `FSubsystemCollectionBase` instantiates
when the game instance is created — before any actor's `BeginPlay`. There is nothing
to spawn and nothing to attach. Spawning one by hand would create a **second** mixer.

### The two resolvers, side by side

| | code | PIE result |
|---|---|---|
| Director, own use | `GetGameInstance()->GetWorld()` (`GNAudioDirector.cpp`, `UGNAudioDirector::ResolveWorld`) | **works** — the `MIXER` line |
| Play map | `GEngine->GetWorldContexts()[0].World()->GetGameInstance()` (`GNAudioPlayMap.cpp:310-324`) | **fails** — every `BEAT` line |
| GameMode | `UGameplayStatics::GetGameInstance(this)->GetSubsystem<...>()` (was `GrandpaNightGameMode.cpp:1283-1290`) | works — unused in that session |

`GNAudioPlayMap.cpp:316`:

```cpp
return GEngine->GetWorldContexts().Num() ? GEngine->GetWorldContexts()[0].World() : nullptr;
```

World context **0** in a PIE session is the **editor** world. The editor world has no
game instance, so `ResolveDirector()` at `GNAudioPlayMap.cpp:322-323` returns
`nullptr`, and `FireBeat` logs `reason=no-UGNAudioDirector` at `:353` — a false
negative, naming a subsystem that is demonstrably running in the same frame.

The same `GetWorldContexts()[0]` defect is duplicated in the console helper at
`GNAudioDirector.cpp:2261-2275`, so `gn.beat <name>` from the PIE console will also
report nothing playing.

> **Not in this lane's file list.** `GNAudioPlayMap.cpp` is owned by another lane.
> The fix is one line in `GNPlayMapPrivate::ResolveWorld()` — resolve the play
> world, not the context array. Until it lands, every `BEAT` line is a false negative
> and no beat table row can be trusted as evidence either way.

---

## 2. Static AI — ranked root causes

### The observation, restated precisely

`threat=(0,0,96)` is **byte-identical** at game hour 1.00 and at 3.00. `contact=2970cm`
never moves. `[GNLog] threat state -> Wander` (10:22:55:715) is the **only** state
line in 360 s: no `-> Stalk`, no `-> Charge`, no `-> Attack`, no `-> Retreat`. Z=96 is
the centre of an R44/H192 capsule, i.e. a pawn standing on ground at Z=0, and
`GNThreat.h:320-325` records the world origin of `L_ParkNight` as the gazebo.

**Two independent failures, and only one of them is a defect.**

#### Not a defect: he never heard anything

`chase end ... stamina=6.00/6.00` and `stamina=8.00/8.00` — the pools are **full** at
both chase ends, and `player=(2100,-2100,101)` at both starts and both ends. The
harness player never moved and never sprinted, so it emitted no footstep noise,
`OnPerceptionUpdated` (`GNThreat.cpp:672`) never fired, and staying in `Wander` is
`GNThreat.cpp:711` working exactly as designed. The missing `Stalk`/`Charge` needs no
explanation beyond a stationary test pawn.

#### The defect: he does not walk, and the log is silent about it

### Rank 1 — no `AAIController` on the adopted `BP_Threat_C_0`, silent early-out

`GNThreat.cpp:757-763`:

```cpp
void AGNThreat::UpdateMovement(float DeltaSeconds)
{
    AAIController* AIC = Cast<AAIController>(GetController());
    if (!AIC)
    {
        return;                     // <-- NO LOG LINE
    }
```

This is the **only** branch in the entire AI that can freeze him with literally zero
log output. It produces exactly the observed signature: perfect stasis, no state
change, no new log line, for 360 s.

What the source says should prevent it:

- `GNThreat.cpp:67` `AIControllerClass = AAIController::StaticClass();`
- `GNThreat.cpp:68-69` `AutoPossessPlayer = Disabled; AutoPossessAI = PlacedInWorldOrSpawned;`
- Engine `Pawn.cpp:145-159` — `APawn::PostInitializeComponents` calls
  `SpawnDefaultController()` for `AutoPossessAI == PlacedInWorldOrSpawned`
  (`:153`), and `:148` `GIsEditor == false || World->IsGameWorld()` is satisfied by a
  PIE world.

**UNVERIFIED:** whether `BP_Threat`'s CDO overrides either property. `AIControllerClass`
is `EditDefaultsOnly` on `APawn`, so a Blueprint child can set it to `None` and nothing
in C++ would notice. Not checkable from source — `BP_Threat.uasset` is a binary, and
reading it needs the editor, which this lane is forbidden to open.

### Rank 2 — no registered navmesh in the PIE world, and every move failure is discarded

Every `MoveTo` in the project, with its return value:

| line | call | return checked? | failure logged? |
|---|---|---|---|
| `GNThreat.cpp:792` | `AIC->MoveToLocation(RandPoint, -1.0f)` — Wander | **no** | **no** |
| `GNThreat.cpp:803` | `AIC->MoveToLocation(LastKnownNoiseLocation, StalkAcceptanceRadius)` | **no** | **no** |
| `GNThreat.cpp:815` | `AIC->MoveToLocation(Player->GetActorLocation(), AttackDistance)` | **no** | **no** |
| `GNThreat.cpp:833` | `AIC->MoveToLocation(Destination, -1.0f)` — Retreat | **no** | **no** |

`EPathFollowingRequestResult::Failed` is discarded at all four. A world with no
navmesh and a world with a navmesh produce **byte-identical** logs. This is why the
diagnosis has to be decided by an added log line rather than by reading the old one.

Supporting evidence, and the reason this is ranked 2 and not 1:

- `Config/DefaultEngine.ini:746-750` — `[/Script/NavigationSystem.RecastNavMesh]` has
  **no `RuntimeGeneration` key**. `ANavigationData`'s constructor default is
  `LegacyGeneration` (engine `NavigationData.cpp:185`), resolved at load to
  `Static` (engine `NavigationData.cpp:231-233`). **Static in a game world means the
  saved chunks are used and never rebuilt** — a stale bake cannot recover at runtime.
- Engine `NavigationSystem.cpp:4636-4646` — in a non-editor world, a `Static` navdata
  with no bounds present is **not spawned at all**.
- The PIE window (10:22:55 → 10:31:52) contains **zero** `LogNavigationDataBuild`
  lines. That is *expected* for a Static navdata using saved data, so it is **not**
  proof of absence — but it also means nothing in PIE re-baked anything.
- `ARecastNavMesh::SetConfig` (engine `RecastNavMesh.cpp:1405-1431`) overwrites
  `AgentHeight`/`AgentRadius` from the new `FNavDataConfig` at registration
  (`:1420-1421`). The project changed the agent from 35/144 to 44/192 on 2026-09-28.
  **UNVERIFIED: whether `L_ParkNight` was re-baked and re-saved after that change.**
  If it was not, the saved chunks were built for a different agent.
- `LogCrowdFollowing: Warning: Unable to find RecastNavMesh instance` (log :3402) is
  emitted by `UCrowdManager::CreateCrowdManager` when `MyNavData == nullptr` after
  `UpdateNavData()` (engine `AIModule/Private/Navigation/CrowdManager.cpp:905`). It
  lands on the **teardown** frame, same instant as
  `BeginTearingDown for .../UEDPIE_0_L_ParkNight`, when nav data is already
  unregistered. It is **consistent with** navmesh absence and **does not prove** it.

### Rank 3 — the adopted Grandpa is off-navmesh (the one change this lane made)

`GrandpaNightGameMode.h:516-522` states the invariant without qualification:

> "Navmesh snap radius (cm) for the spawn point. Grandpa's only movement primitive is
> MoveToLocation, which fails from an off-navmesh point, so a spawn that lands a few
> cm inside a floor would leave him unable to walk at all. **Projected onto the
> navmesh before spawning.**"

`GNThreat.h:299-301` repeats it at the other end: `FindRetreatDestination` "Returns
false when nothing ahead of him is on the navmesh, in which case the caller must
issue no move request at all rather than a hopeless one."

**The implementation honoured that for one of the two ways a threat comes into
existence.** The spawn branch projects (`GrandpaNightGameMode.cpp:192-200`). The
adoption branch — the one `L_ParkNight` actually uses, because `BP_Threat_C_0` is
placed and `ThreatClass` has no default (`:159-161`) — returned at `:178` with the
actor exactly where the level author put it, unprojected. **The documented protection
did not exist for the only Grandpa this project ships.**

Z is worth noting: `GetActorLocation()` on an `ACharacter` is the capsule **centre**,
so `(0,0,96)` is 96 cm above the floor he is standing on. The projection's own query
extent is `DefaultQueryExtent Z=250` (`Config/DefaultEngine.ini:778`), so that alone
would not fail — but a gazebo platform authored at actor scale 100
(`AGENTS.md §2.2`) is exactly the geometry that carries no navmesh polygon.

**Fixed** — see the diff in the lane report. The projection failure is logged, because
it is the single most decisive line this diagnosis can produce: it separates "he is on
the navmesh and something else stopped him" from "there is no navmesh under him", and
nothing in `GNThreat` can tell those apart.

### Already EXCLUDED, with the citation that excludes it

| Hypothesis | Verdict | Evidence |
|---|---|---|
| Nav-agent size mismatch | **excluded** | config `AgentRadius=44.0` / `AgentHeight=192.0` (`DefaultEngine.ini:777-778`, with `!SupportedAgents=ClearArray` at `:777` so index 0 is the 44/192 row) == `InitCapsuleSize(44.0f, 96.0f)` at `GNThreat.cpp:44`. Editor build log confirms it took effect: `agent radius 44.0`. |
| Missing `UBlackboardComponent` / behaviour tree | **excluded** | neither exists anywhere in the module, and neither is needed: the state machine is hand-rolled in C++ (`SetState` at `GNThreat.cpp:404`). |
| AI Perception not configured | **excluded** | created at `GNThreat.cpp:48-59`, re-configured in `BeginPlay` at `:298-299` (needed because a Blueprint override is written after the C++ ctor), bound once at `:304-307`. |
| Wander target off-navmesh / zero | **excluded** | `SpawnAnchor + FRandRange(±WanderRadius)` at `GNThreat.cpp:788-791`; `SpawnAnchor` is set at `:282`; `WanderRadius=1800` (`GNThreat.h:42`). Non-zero and inside the origin's own 18 m box. |
| `MoveTo` never issued because `bMoveIdle` is stuck false | **not a cause of stasis** | if a request is outstanding he is *moving*; `threat=(0,0,96)` unchanged means no movement was ever produced. `:775-776` is a per-frame throttle, not a lock. |
| Chase / schedule machinery | **excluded** | CHASE_1 at 1.00 h, CHASE_2 at 3.00 h, dawn at 6.004 h, `outcome=Timeout` for the right elapsed-vs-duration reasons, `outOfContact=0.00s` correct for `2970 < 3000 < 4500`. All four beats behaved. |
| `bCanWalkOffLedges = false` / `JumpZVelocity = 0` (`GNThreat.cpp:64-65`) | **not a cause of stasis** | those forbid *leaving* walkable ground; they do not prevent walking on it. |

### Side observation, not a cause

`[GNLog] threat collision profile=Custom` — but `GNThreat.cpp:224-226` states the line
"must produce" `profile=PhysicsActor`. So `BP_Threat`'s construction script overrides
the mesh collision profile. Relevant to limb-vs-player blocking, **not** to navigation.
`ACharacter`'s movement capsule (R44/H96) is what drives navigation and that is
untouched. Flagging for whichever lane owns `BP_Threat`.

---

## 3. Next verification step — one line, one PIE session

```
grep "\[GNLog\] threat nav projection" Saved/Logs/NightWithGrandpa.log
```

- **`projected=...` with `moved=1`** → a navmesh polygon *does* exist under the gazebo.
  Rank 1 (`AAIController` missing) is then the only survivor, and the follow-up is
  `gn.` -free: add one line to `GNThreat::UpdateMovement` logging
  `GetController()->GetClass()->GetName()` when the cast fails. *(not this lane's file)*
- **`threat nav projection FAILED`** → there is **no navmesh under Grandpa** in PIE.
  Rank 2 confirmed; the fix is a level-side re-bake of `L_ParkNight` plus a re-save,
  because `RuntimeGeneration` is `Static` and cannot recover at runtime.
- **The line does not appear at all** → `SpawnThreat` never adopted and never spawned
  (the `ThreatClass` null path at `:182-186`); re-open the `list_actors` question.

Secondary confirmation in the same run:

```
grep "Unable to find RecastNavMesh" Saved/Logs/NightWithGrandpa.log
```

If it appears on a **frame that is not** the `BeginTearingDown` frame, navmesh absence
during play is proven outright.

## 4. What this lane changed

`Source/GrandpaNight/GrandpaNightGameMode.{h,cpp}` only. +176/-15 .cpp, +54 .h.
No other file was opened for writing. No editor, no UBT, no MCP, no commit.

| Change | Justification |
|---|---|
| `UPROPERTY(Transient) TObjectPtr<UGNAudioDirector> AudioDirector` + `ResolveAudioDirector()`, called from `BeginPlay` | `GNAudioDirector.h:395-396` — it is a `UGameInstanceSubsystem`, so there is nothing to spawn; the missing half of the brief was the *cache and the wire*, and the one log line that distinguishes a live mixer from a false-negative refusal. `IsValid` guard, per the brief. |
| `PlayJumpscareStinger` now uses `ResolveAudioDirector()` | removes the duplicated inline resolve; the two can no longer disagree about whether the mixer exists. |
| `NotifyThreatStateChanged` → `Audio->MirrorThreatState(NewState)` | `GNAudioDirector.h:426-436` names this exact function as the intended wiring and the wire did not exist. The 10:22:55 session shows one `MIXER` line and no second one in 6 minutes. The cast is safe by construction: `static_assert`s at `GNAudioDirector.h:121-126` pin the two enums element-for-element. |
| `ProjectAdoptedThreatOntoNavMesh()` on the adoption path | `GrandpaNightGameMode.h:516-522` states the invariant; the code implemented it only for the spawn branch. See §2 rank 3. |
