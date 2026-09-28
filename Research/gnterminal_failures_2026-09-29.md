# `GNTerminalStateTests.cpp` — 3 failures, root cause, minimal fix

**Lane:** READ-ONLY diagnosis. No file under `Source/` was edited. No editor, UBT, git
or `Config/` was touched. No test run was performed by this lane.

**Date:** 2026-09-29
**Build under diagnosis:** whatever produced
`Saved/Logs/NightWithGrandpa-backup-2026.09.28-23.14.04.log` (run of 2026-09-28 22:39).

---

## 0. TL;DR — the brief's stated premise is wrong, and that changes the answer

The brief says:

> a `no-UGNAudioDirector` error REMAINS, **because the test world never builds the
> subsystem collection that provides the director** … therefore which
> subsystem-collection method the test world must call.

**That premise is false, and the run log disproves it directly.** The subsystem
collection *is* built, the director *is* created, and the game mode *does* resolve it.
The surviving `no-UGNAudioDirector` comes from a **different resolver in a different
file** that never looks at the fixture's game instance at all — it hard-codes
`GEngine->GetWorldContexts()[0]`, which in an editor automation run is the **editor
world**, not the test world.

Log evidence, same run:

```
NightWithGrandpa-backup-2026.09.28-23.14.04.log:3703
  [GNLog] audio director up director='GNAudioDirector_0'
  resolve=GetGameInstance->GetSubsystem (NOT GEngine->GetWorldContexts()[0])
```

That line can only be produced by `GrandpaNightGameMode.cpp:196`, i.e. only after
`GameInstance->GetSubsystem<UGNAudioDirector>()` returned non-null. It fires 13 times
across the 5 GNTerminal tests. The subsystem collection therefore exists.

**Consequence for the task list:** there is no subsystem-collection API to add, no
`InitializeSubsystems` / `CollectionInitialize` overload to choose (there is exactly
one), and **no fixture-side fix**. The remaining `no-UGNAudioDirector` is a
**production** defect in `GNAudioPlayMap.cpp`. See §3.

**And the bigger finding: fixing it will not turn any of the 3 tests green.** All 3
failures are caused by two unrelated things (§1, §5). Treat `no-UGNAudioDirector` as a
real bug worth fixing on its own merits — a `Warning`-level log line — not as the cause
of the red suite.

---

## 1. The 3 failing tests, and the exact assertion each emits

Source of truth: `Test Completed. Result={Fail}` lines in
`Saved/Logs/NightWithGrandpa-backup-2026.09.28-23.14.04.log`.

| # | Test (pretty name) | `IMPLEMENT_SIMPLE_AUTOMATION_TEST` | Log line |
|---|---|---|---|
| 1 | `NightWithGrandpa.GNTerminal.ReachabilityAndLogFormat` | `FGNTerminalReachabilityTest` — `GNTerminalStateTests.cpp:1186-1188` | `:4038` |
| 2 | `NightWithGrandpa.GNTerminal.DawnTimerIsTimeBasedAndWinsExactlyOnce` | `FGNDawnTimerTest` — `:1809-1811` | `:3846` |
| 3 | `NightWithGrandpa.GNTerminal.JumpscareHasADurationAndHandsOffToDeath` | `FGNJumpscareHandoffTest` — `:2036-2038` | `:3963` |

Passing in the same file, and the reason the audio failure is not the cause:

| Test | Log line |
|---|---|
| `NightWithGrandpa.GNTerminal.IdempotentUnderReentry` | `:3937` `Result={Success}` |
| `NightWithGrandpa.GNTerminal.WinAndLoseAreMutuallyExclusive` | `:4131` `Result={Success}` |

Both passing tests assert **only** through the game mode's audit ledger. Both failing
tests either assert through the **log sink** (tests 1 and 3) or trip a **fixture
false-positive** (test 2). That split is the whole diagnosis.

### 1.1 `ReachabilityAndLogFormat` — 8 errors, all on the LOG-SINK channel

Reported site numbers are from the binary that produced the log. The source file was
edited afterwards (`GNTerminalStateTests.cpp` mtime `2026-09-29 03:36:31`, log
`2026-09-28 22:39`), so sites are **stale by a small offset**; the mapping below is by
**message text**, which is authoritative.

| Log site | Message | Current source |
|---|---|---|
| `(1300)` | `Expected 'a state=Lose line exists to inspect' to be true` | `:1297-1299` |
| `(1302)` | `the LOSS line names its own trigger` | `:1300-1301` |
| `(1304)` | `the LOSS line names the elapsed night time on the game-hour scale` | `:1302-1303` |
| `(1306)` | `the LOSS line names the elapsed night time on the wall-clock scale` | `:1304-1305` |
| `(1308)` | `the LOSS line names the outcome` | `:1306-1307` |
| `(1308)` | `the LOSS line names the Blueprint event it fires alongside` | `:1308-1309` |
| `(1399)` | `a state=Win line exists to inspect` | `:1396-1398` |
| `(1401)` | `the WIN line names its trigger` | `:1399-1400` |
| `(1403)` | `the WIN line names the outcome` | `:1401-1402` |
| `(1403)` | `the WIN line carries the wall-clock field` | `:1403-1404` |
| `(1512)` | `a refusal line exists to inspect` | `:1509-1511` |
| `(1520)` | `but it does carry current_state=` | `:1518-1519` |
| `(1520)` | `and it carries night_over=0` | `:1520-1521` |

All are inside `if (World.RequireLogShape(...))` blocks and all read
`World.Sink->FirstContaining(...)`.

**Diagnosis of this test: the assertion channel, not the game.** The lines these
assertions are looking for are demonstrably in `Saved\Logs` for that same window
(`:3975-4039`), e.g.

```
[GNLog] night failed state=Lose trigger=jumpscare_handoff outcome=Caught
        night_hours=0.000 elapsed_s=0.000 event=OnNightFailed
[GNLog] night survived state=Win trigger=dawn_timer outcome=Survived
        night_hours=6.100 elapsed_s=61.000 event=OnNightSurvived
[GNLog] night terminal refused call=NotifyPlayerDied reason=death_path_already_ran
        current_state=Jumpscare night_over=0 elapsed_s=0.000
```

…and the ledger-count assertions in the *same* test (`state=Lose is written exactly
once`, `state=Win is written exactly once`, `night terminal refused` == 1) all
**passed** — so `LogTerminal`/`LogTerminalRefused` definitely ran. Only the
`FOutputDeviceRedirector` mirror missed them.

**The asymmetry that must be explained, and I could not.** In the same world, inside
the same sink lifetime:

- `FirstContaining(" state=Jumpscare")` → **non-empty** (assertion at `:1319` passed)
- `FirstContaining("night beat jumpscare duration=")` → **non-empty** (`:1337` passed)
- `FirstContaining(" state=Lose")` → **empty**
- `FirstContaining(" state=Win")` → **empty**
- `FirstContaining("night terminal refused")` → **empty**

Both lines that *were* captured are emitted **before the first `TickFrames()` call**;
every line that was missed is emitted **from inside `TickFrames()`**. A plausible
mechanism is the process-wide-redirector interleaving the fixture's own comment at
`GNTerminalStateTests.cpp:300-306, 407-438` describes, but **the mechanism is
UNVERIFIED** — I did not run it, and no log line settles it.

Note this directly contradicts the file header's claim at `:104-110` that
`Serialize` is *never* dispatched under the automation controller. In this run it
**was** dispatched, partially. `RequireLogShape` therefore returned `true` and the
assertions ran instead of being skipped loudly.

### 1.2 `DawnTimerIsTimeBasedAndWinsExactlyOnce` — 1 error, and it is a fixture bug

Single error, at reported site `(1979)`:

```
Error: TERMINAL AUDIT LEDGER IS EMPTY - every 'state=...' count in this block will
read 0, and none of them mean anything about the game. ... This is a defect in the
game mode, not in the observation channel: ...
```

`(1979)` is `World.TickFrames(120, 1.0f);` inside the `dawn_zero_rate_is_stalled`
block (`GNTerminalStateTests.cpp:1971-2023`). Chain:

1. `TickFrames` (`:808-815`) calls `VerifyObservationChannels()` on **every** call.
2. `VerifyAuditIsLive()` (`:891-912`) `AddError`s when `IsTerminalAuditLive()` is false.
3. That block **deliberately produces zero transitions** before its positive control
   at `:2015`. Its own comment at `:2002-2014` says so.
4. So the empty ledger is the test's design, and the fixture reports it as
   "a defect in the game mode".

**This is a false positive with a misleading message. Nothing about audio, the
subsystem, the director or the night clock is involved.** Full treatment in §5.1.

### 1.3 `JumpscareHasADurationAndHandsOffToDeath` — 2 errors, same cause as 1.1

| Log site | Message | Current source |
|---|---|---|
| `(2119)` | `a state=Death line exists to inspect` | `:2116-2118` |
| `(2124)` | `and it names the hand-off that produced it` | `:2119-2120` |

`World.Sink->FirstContaining(GNStateDeathToken)` returned empty. The `TestFalse` at
`:2124` (`the death line carries no result prose`) **passed**, because an empty string
contains nothing — which is the tell that the line is missing rather than malformed.

Every state assertion in this test reads the **ledger** and every one of them passed
(`Death was written exactly once`, `state=Lose` == 1, hand-off → `Lose`,
`IsNightOver`, `Outcome == Caught`). The beat and the hand-off are proven correct.

---

## 2. Where the director actually comes from

**It is a `UGameInstanceSubsystem`.** `GNAudioDirector.h:412-413`:

```cpp
UCLASS()
class GRANDPANIGHT_API UGNAudioDirector : public UGameInstanceSubsystem, public FTickableGameObject
```

There is **no** `ShouldCreateSubsystem` override anywhere in `Source/GrandpaNight`
(verified by grep), and it is not registered by any `UWorld::InitializeActorsForPlay`
path, and it is not a `UWorldSubsystem`. It is created by the game instance's
subsystem collection and nowhere else.

### Two resolvers exist, and they disagree

**A. The game mode's resolver — works.**
`GrandpaNightGameMode.cpp:158-200`, called from `BeginPlay` (`:155`):

```cpp
UGameInstance* const GameInstance = UGameplayStatics::GetGameInstance(this);   // :176
UGNAudioDirector* const Found = GameInstance->GetSubsystem<UGNAudioDirector>(); // :183
```

`UGameplayStatics::GetGameInstance` (`GameplayStatics.cpp`, verified on disk) is:

```cpp
UWorld* World = GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::LogAndReturnNull);
return World ? World->GetGameInstance() : nullptr;
```

It walks **out of `this`**, so it reaches *this actor's* world and that world's
`OwningGameInstance` (`World.h:4386-4389` → `OwningGameInstance`, `World.h:1483`).
The log line at `GrandpaNightGameMode.cpp:196` even names the distinction:
`resolve=GetGameInstance->GetSubsystem (NOT GEngine->GetWorldContexts()[0])`.

**B. The beat dispatcher's resolver — fails.**
`GNAudioPlayMap.cpp`, private helper at `:310-324`:

```cpp
UWorld* ResolveWorld()
{
    if (IsRunningDedicatedServer() || !GEngine) { return nullptr; }
    return GEngine->GetWorldContexts().Num() ? GEngine->GetWorldContexts()[0].World() : nullptr;   // :316
}

UGNAudioDirector* ResolveDirector()
{
    UWorld* World = ResolveWorld();                                                    // :321
    UGameInstance* GameInstance = World ? World->GetGameInstance() : nullptr;            // :322
    return GameInstance ? GameInstance->GetSubsystem<UGNAudioDirector>() : nullptr;      // :323
}
```

`UEngine::CreateNewWorldContext` **appends** (verified,
`Engine/Private/UnrealEngine.cpp`: `WorldList.Add(NewWorldContext);`), and
`GetWorldContexts()` returns `WorldList` verbatim (`Engine.h:3608`). The editor's
`EWorldType::Editor` context is created at engine startup, so **`[0]` is always the
editor world** in an editor automation run, and every test/PIE/game world sits at index
1+. `UWorld::GetGameInstance()` on the editor world returns null
(`OwningGameInstance` is null there), so `ResolveDirector()` returns null.

Four call sites produce the surviving message:

| Site | Message |
|---|---|
| `GNAudioPlayMap.cpp:353` | `BEAT %s gdd=%s skipped reason=no-UGNAudioDirector` |
| `GNAudioPlayMap.cpp:462` | `music stop skipped reason='%s' cause=no-UGNAudioDirector` |
| `GNAudioPlayMap.cpp:519` | `listen mode skipped reason=no-UGNAudioDirector` |
| `GNAudioPlayMap.cpp:525` | read-only `IsListenMode()` query |

**Decisive corroboration:** in that run there are
`reason=no-UGNAudioDirector` lines and **exactly zero `reason=no-world` lines**
(`Select-String 'reason=no-world'` → 0 hits across the whole log). `ResolveWorld()`
therefore succeeded — it returned *a* world — and the failure is strictly downstream
at `GetSubsystem`. Given a live `GNAudioDirector` demonstrably exists on the fixture's
game instance, the only consistent explanation is that the world it picked is not the
fixture's world.

**Bonus: the same `[0]` assumption is in a doc comment.**
`GNAudioDirector.h:408` advertises
`Cast<UGameInstance>(GEngine->GetWorldContexts()[0].World()->GetGameInstance())` as the
reachable route — which is wrong for the same reason. `GrandpaNightGameMode.cpp:196`
already names this as a mistake to avoid. Two places, one bug.

---

## 3. The engine API question, answered

The brief asked which `InitializeSubsystems` / `CollectionInitialize` overload applies
for a game-instance subsystem in a test world.

**None needs choosing, and none is missing.** The chain is already correct and
already runs:

| Step | Location (verified on disk) |
|---|---|
| `UGameInstance::Init()` last statement | `Engine/Private/GameInstance.cpp` — `SubsystemCollection.Initialize(this);` |
| the one and only entry point | `Subsystems/SubsystemCollection.h:20` — `ENGINE_API void Initialize(UObject* NewOuter);` |
| class discovery | `Subsystems/SubsystemCollection.cpp:257` — `GetDerivedClasses(BaseType, SubsystemClasses, true);` with `BaseType = UGameInstanceSubsystem::StaticClass()` (`SubsystemCollection.h:270-273`) |
| filtering + creation | `SubsystemCollection.cpp:403-476` (`AddAndInitializeSubsystems`), `:414` `ShouldCreateSubsystem`, `:516` `AddAndInitializeValidatedSubsystem` |
| read back | `GameInstance.h:439-443` — `GetSubsystem<T>()` → `SubsystemCollection.GetSubsystem<T>(T::StaticClass())` |
| tear down | `GameInstance.cpp` `Shutdown()` → `SubsystemCollection.Deinitialize()` |

Note the 5.8 signature change: `Initialize` takes a `UObject*`, not an
`FSubsystemCollectionBase&` (compare `SubsystemCollection.h:20` with the pre-5.8 form).
There is exactly one overload, so there is nothing to get wrong. `UGameInstance::Init()`
also does its `IsRunningCommandlet()`-gated work before the collection call, but the
collection call is **outside** that `if`, so it always runs.

The fixture's `GameInstance->Init()` at `GNTerminalStateTests.cpp:672` is therefore
**correct and sufficient**, and the log proves it fired.

What the fixture cannot do is set `UGameInstance::WorldContext` — see §5.2.

---

## 4. Minimal change — diff-shaped, NOT applied

### 4.1 The `no-UGNAudioDirector` fix — **production**, `GNAudioPlayMap.cpp`

There is **no fixture-side equivalent.** This is the only change that removes the
message. It fixes all four sites at once, because all four funnel through
`ResolveWorld()` / `ResolveDirector()`.

```diff
--- a/Source/GrandpaNight/GNAudioPlayMap.cpp
+++ b/Source/GrandpaNight/GNAudioPlayMap.cpp
@@ -308,12 +308,26 @@ namespace GNPlayMapPrivate
 	/** The world to play into, or null. Same guard the director uses. */
 	UWorld* ResolveWorld()
 	{
 		if (IsRunningDedicatedServer() || !GEngine)
 		{
 			return nullptr;
 		}
-		return GEngine->GetWorldContexts().Num() ? GEngine->GetWorldContexts()[0].World() : nullptr;
+
+		// Index 0 is the FIRST context this process ever created, not the first
+		// playable one. UEngine::CreateNewWorldContext APPENDS
+		// (UnrealEngine.cpp: WorldList.Add), and the editor's EWorldType::Editor
+		// context is created at startup, so [0] is the editor world in every
+		// editor run - and the editor world has no UGameInstance, so every
+		// GetSubsystem below returned null and every beat logged
+		// 'reason=no-UGNAudioDirector'. GrandpaNightGameMode.cpp:196 already names
+		// this trap in its own log line.
+		//
+		// Pick the first context whose world actually HAS a game instance. That
+		// is the same predicate ResolveDirector needs, and it makes the
+		// no-world branch below truthful instead of always-false.
+		for (const FWorldContext& Context : GEngine->GetWorldContexts())
+		{
+			UWorld* const Candidate = Context.World();
+			if (Candidate != nullptr && Candidate->GetGameInstance() != nullptr)
+			{
+				return Candidate;
+			}
+		}
+		return nullptr;
 	}
```

`GetWorldContexts()` is `const TIndirectArray<FWorldContext>&` (`Engine.h:3608`), which
range-iterates. No include change is needed (`GNAudioPlayMap.cpp` already reaches
`UGameInstance`/`UWorld` via its existing headers — **UNVERIFIED**, I did not compile).

Optional but worth doing in the same pass, since it is the same bug in a doc comment:

```diff
--- a/Source/GrandpaNight/GNAudioDirector.h
+++ b/Source/GrandpaNight/GNAudioDirector.h
@@ -405,7 +405,7 @@
  * Reachable without any actor plumbing:
- *     Cast<UGameInstance>(GEngine->GetWorldContexts()[0].World()->GetGameInstance())
- *         ->GetSubsystem<UGNAudioDirector>()
+ *     Cast<UGameInstance>(UGameplayStatics::GetGameInstance(AnyActorInThatWorld))
+ *         ->GetSubsystem<UGNAudioDirector>()
  * and from Blueprint: Get Game Instance Subsystem -> GNAudioDirector.
```

### 4.2 What NOT to do

- **Do not re-add a `no-UGameInstance` guard or a second `UGameInstance`.** Both
  regressions were already fixed and are working (`:650-681`).
- **Do not switch to `InitializeStandalone`.** Rejected and documented at
  `GNTerminalStateTests.cpp:655-671`: it creates a second world context and a dummy
  world, and with a transient-package outer it hard-crashes on
  `CastChecked<UEngine>` (`GetEngine()` is `CastChecked<UEngine>(GetOuter())`).
- **Do not "fix" it by making the fixture's context index 0.** There is no API for
  that, and it would be the same bug wearing a different hat.

---

## 5. Latent issues in the fixture that surface after §4

Listed strongest-first. §4 does **not** make any of the 3 tests pass.

### 5.1 `VerifyAuditIsLive()` is called from blocks that are *supposed* to be empty — this is failure #2

`TickFrames` (`GNTerminalStateTests.cpp:808-815`) calls
`VerifyObservationChannels()` after **every** tick batch. `VerifyAuditIsLive()`
(`:891-912`) hard-`AddError`s on an empty ledger and its message asserts
"This is a defect in the game mode, not in the observation channel."

The `dawn_zero_rate_is_stalled` block (`:1971-2023`) is the one phase of the file that
*expects nothing to be written* — its own comment at `:2002-2014` spells out that it
needs a positive control precisely because an empty expectation cannot be
distinguished from a dead channel. `TickFrames(120, 1.0f)` at `:1979` runs before the
control at `:2015`, so the latch fires and blames production for the test's own design.

Minimal shape of the fix (not applied): the check has to be per-claim, not per-tick.
Either move the `VerifyObservationChannels()` call out of `TickFrames` and into the
blocks that have a transition to show, or give the fixture a
`bExpectTransitions` flag the stalled block clears.

**This one is a genuine fixture defect and it is independently fixable right now.** It
will keep `DawnTimerIsTimeBasedAndWinsExactlyOnce` red no matter what happens to audio.

### 5.2 The fixture's `UGameInstance` has a null `WorldContext`, so the director never ticks

`UGameInstance::GetWorld()` is `WorldContext ? WorldContext->World() : NULL`
(`GameInstance.cpp`). `UGameInstance::Init()` does **not** assign `WorldContext` — only
`InitializeStandalone`, `InitializeForMinimalNetRPC` and `InitializeForPlayInEditor`
do. The fixture calls `Init()` directly (`GNTerminalStateTests.cpp:672`), so the game
instance's own back-pointer stays null.

Consequence, in production code:

```
GNAudioDirector.cpp:494-499
UWorld* UGNAudioDirector::GetTickableGameObjectWorld() const
{
    return GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr;
}
```

→ null world → **the engine skips the director's `Tick` for the entire test**. The
director is created, resolved and logged as up, and then never advances a single
crossfade. Nothing in the current 3 failures depends on that, so it is latent — but any
future assertion on crossfade progress, bed timers or the procedural wave would read
zero for the same reason these tests do, and the log would look healthy.

**The fixture cannot fix this.** `WorldContext` is `protected`
(`GameInstance.h:156`) with only a public const getter (`GameInstance.h:294`) and no
setter, and the project has no `UGameInstance` subclass (verified by grep). Fixing it
properly means either a project-side `UGameInstance` subclass with an
`AssignWorldContext`, or changing `GetTickableGameObjectWorld()` to go the other way
(`GetWorld()` off the world it is already parented into) — both are production changes
and neither is minimal.

### 5.3 The log-sink channel is half-live and nothing detects it

§1.1. `LogShapeIsObservable()` (`GNTerminalStateTests.cpp:921-924`) is
`Sink->NumCaptured() > 0` — a **binary** liveness test on a **partial** capture. Once
*any* `[GNLog]` line arrives, `RequireLogShape` (`:942-958`) returns `true` and every
format claim runs against an incomplete buffer. The result is 13 hard assertion errors
that all read like production defects and none of which are.

The file header at `:104-110` asserts the opposite extreme ("`Serialize` is never
dispatched ... five tests read 0"). Both statements are wrong for this runner, in
opposite directions. A channel that is partly live needs a *per-claim* admission test
(`CountContainingExact(ExpectedToken) > 0` before reading a line out of it), not a
per-run one. **Mechanism for the partial capture is UNVERIFIED** — no log line settles
it and I did not run it.

### 5.4 Teardown order leaves the director's pooled components orphaned

The destructor (`:714-760`) runs `GameInstance->Shutdown()` (`:727`) **before**
`RouteEndPlay` on the world's actors (`:737-746`) and `DestroyWorld` (`:752`). The
comment at `:720-724` calls this deliberate and correct. It is correct for the
*game instance* — but the director's pooled `UAudioComponent`s are parented to actors
that are still alive at `:727`, so they are destroyed *after* the director has already
run `Deinitialize()`. Every fixture world builds a fresh pool and every one is named
`GNAudioDirector_0` in the log, which means old instances are only reclaimed by GC, not
by the teardown path. Over a 52-test suite that is a pool rebuilt dozens of times per
run.

**UNVERIFIED** whether this actually leaks — it may be harmless if the components are
world-owned anyway. Flagged because it is the kind of thing that is invisible until
someone runs the suite under `-stompmalloc` or in a soak.

### 5.5 Two world contexts are created per fixture, and only one is used

`GEngine->CreateNewWorldContext` at `:580` plus `GameInstance->Init()`'s lack of a
context means the game instance is bound by `WorldContext->OwningGameInstance = ...`
(`:678`) — a **second**, unowned binding. `UGameInstance::GetWorldContext()` returns
null, so anything that asks the *game instance* where its world is gets nothing, while
anything that asks the *world* gets the game instance. The asymmetry is §5.2.

### 5.6 `SkipWithReason` returns `true` — an unusable fixture is a green test

`:799-805` registers a `CONTRACT NOT EXERCISED` **warning** and returns `true`. That is
a deliberate, documented choice (and the shared prefix makes it greppable), but it does
mean the suite can go 52/52 green with the terminal tests never having run at all.
Worth a standing `grep "CONTRACT NOT EXERCISED"` in whatever consumes this report.

---

## 6. Verification status

| Claim | Status |
|---|---|
| Which 3 tests fail, and with what message | **VERIFIED** — log `:3846`, `:3963`, `:4038` plus the `Error:` lines in each `BeginEvents`/`EndEvents` block |
| `UGNAudioDirector` is a `UGameInstanceSubsystem` | **VERIFIED** — `GNAudioDirector.h:412-413` |
| No `ShouldCreateSubsystem` override exists | **VERIFIED** — grep over `Source/GrandpaNight` |
| `UGameInstance::Init()` initialises the collection | **VERIFIED** — `GameInstance.cpp` + `SubsystemCollection.h:20` / `.cpp:216,257,403-476` |
| The director *is* created and resolved in the fixture | **VERIFIED** — `audio director up director='GNAudioDirector_0'` ×13, log `:3703` et al. |
| `ResolveWorld()` returns the editor world | **VERIFIED by elimination** — 0 × `reason=no-world`, N × `no-UGNAudioDirector`, live director on the test GI, `CreateNewWorldContext` appends |
| Which world is literally at `GetWorldContexts()[0]` in this run | **UNVERIFIED** at runtime — inference from `CreateNewWorldContext` appending + the editor context being created at startup. One-line confirmation for the editor lane: log the contexts in `ResolveWorld`. |
| Error sites `(1300)…(2124)` map to the given current line numbers | **PARTIAL** — mapped by **message text**, not by line number. The source was edited after the log (`mtime 2026-09-29 03:36:31` vs log `2026-09-28 22:39`), so numeric sites are stale by an offset that is **not** uniform. |
| The mechanism behind the partial sink capture | **UNVERIFIED** — see §1.1, §5.3 |
| §4.1 compiles | **UNVERIFIED** — not built. No Build.cs change is expected (`GNAudioPlayMap.cpp` already includes what it needs, to the best of a read-only reading). |
| §4.1 turns any of the 3 tests green | **NO**, by the analysis in §0 and §1. It only removes the `no-UGNAudioDirector` log spam. |
| §5.2 / §5.4 consequences | **UNVERIFIED** — reasoned from source, never observed at runtime. |

**Not done by this lane, by constraint:** no test run, no build, no editor, no edit to
any file under `Source/`, nothing in `Config/`.
