# ANIM THRASH IN `WANDER` — root cause, callers, patch, test

**Lane 9 · Phase A (no editor, no UBT) · written 2026-10-01**
**Status: DIAGNOSED AND PROVEN. The fix is one token. The test is authored and uncompiled.**

Every `file:line` and every log line below was produced in this session. Where a claim
could not be closed, it says `UNVERIFIED` and says why.

---

## 0. THE CORRECTION THIS LANE CARRIES

The standing item #7 premise — *"root-cause BP anim not executing in PIE (probe:
`animToPlay=None, mode=AnimationBlueprint` — check `GNThreat.h` delegate
declaration/BlueprintAssignable + BP event node)"* — **is false, and this session
confirms it from the log rather than by argument.**

| Claim | Verdict | Evidence produced this session |
|---|---|---|
| A BP anim delegate is missing | **FALSE** | `GNThreat.h:205-207` — "There is also no BlueprintAssignable delegate on this class at all (the only one in the module is GNVoiceSubsystem.h:117)". One `grep` for `BlueprintAssignable` across `Source/GrandpaNight` returns nothing in `GNThreat.h`. |
| A BP event node must be found | **FALSE / MOOT** | `GNThreat.h:196-200` records the measured name table of `BP_Threat.uasset`: `PlayAnimation`, `AnimationAsset`, `bLooping` **present**; `PlayAnim`, `PlayAnimForState`, category `Grandpa|Anim` **absent**. The BP calls the *engine's* node, and it is dead weight either way because the state change is routed through C++ (`GNThreat.cpp:1038`). |
| `animToPlay=None, mode=AnimationBlueprint` is the live defect | **FALSE — it is historical** | `GNThreat.cpp:1184-1189` names it as the symptom the code *prevents*: "with animationMode left as EAnimationMode::AnimationBlueprint and animClass null … which is precisely the 'animToPlay=None, mode=AnimationBlueprint' symptom that opened this investigation." `:1190` is the prevention. |
| Walk/charge/grab cycles play in PIE | **TRUE, and the log proves playback rather than intent** | 24,831 `threat anim play` lines, every one `mode=1`, and `live=` — read at `GNThreat.cpp:1204-1211` *after* `PlayAnimation` returned — equals the requested asset on all 24,831. |

**`mode=1` is `AnimationSingleNode`**, documented in-project at `GNThreat.cpp:1199-1200`.
`live=` is the only field that can distinguish *intent* from *playback*, and it agrees
with intent 100% of the time.

### The real defect, stated in one line

**The animation is not failing to play. It is being re-selected on 92% of every frame,
and each re-selection rewinds the sequence to time 0 — so Grandpa's legs never advance
past ~1% of the walk cycle for the entire six-hour night.**

Measured on `Saved/Logs/runH_pie_park.log` (28,341 lines):

- **24,831** `threat anim play` lines — **12,416 Idle / 12,415 Walk**, within **one** of each other.
- **24,831 distinct engine frames** carry a play line, and the **maximum number of play
  lines inside any single engine frame is 1**. ⇒ exactly one writer, once per frame.
- **1,999 flips in 1,999 consecutive play lines.** Perfect 1:1 alternation, zero exceptions.
- **74.98 fps** measured from the log's own frame field. **69.00 play lines/second** averaged.
- **23** `threat move request` lines and **1** `threat state -> Wander` line in the whole run.

A correct hysteresis would produce on the order of **2 switches per patrol leg ≈ 46**
for the night. It produced **24,831**. That is a factor of **~540**.

---

## 1. THE REAL CALL RATE, AND WHERE IT COMES FROM

⛔ **First, the correction the brief asked for:** the 11,551 / 11,549 split is a *log line
count*, and it does not mean 64 calls/second. Measured on the log on disk right now,
across every log in `Saved/Logs`, no file matches the brief's exact pair:

| File | Play | Idle | Walk |
|---|---|---|---|
| `runH_pie_park.log` | 24,831 | 12,416 | 12,415 |
| `runR_tower.log` | 22,706 | 11,354 | 11,352 |
| `runM_levels.log` | 19,877 | 9,940 | 9,937 |
| `runI_pie_death.log` | 14,519 | 7,260 | 7,259 |
| `runK_pie_death.log` | 6,640 | 3,321 | 3,319 |
| `runS_home.log` | 3,993 | 1,997 | 1,996 |
| `runG_pie_park.log` | 1,004 | 503 | 501 |

**The signature that matters is not the absolute number — it is that Idle and Walk are
within 1–2 of each other in every thrashing log, and 1.0 in four of them.** That is the
fingerprint of a two-cycle that emits one of each per iteration, and it is a far stronger
signal than a rate estimate.

### 1.1 The rate is 1 call per engine frame, at 100% duty

The log carries UE's `%3u` frame counter in the second bracket. Unwrapping it (it is
mod-1000) and pairing every play line with its frame:

```
PLAY LINES: 24831
consecutive play lines with frame delta == 1 : 24794
consecutive play lines with frame delta != 1 : 36
frames=26981  seconds=359.852  fps=74.98
play lines per second = 69.00
distinct engine frames carrying a play line: 24831
MAX play lines emitted within a SINGLE engine frame: 1
```

Raw, unedited, `runH_pie_park.log:3324-3330`:

```
3324: [2026.10.01-02.14.56:092][620]… threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'
3325: [2026.10.01-02.14.56:106][621]… threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Walk' looping=1 len=1.30s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Walk'
3326: [2026.10.01-02.14.56:118][622]… threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'
3327: [2026.10.01-02.14.56:133][623]… threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Walk' looping=1 len=1.30s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Walk'
```

**Frames 620, 621, 622, 623 — one play line each, timestamps 13–15 ms apart. Wall time
between frames 620 and 626 is 84 ms over 6 frames = 14.0 ms/frame = 71 fps; across the
whole run the frame counter gives 74.98 fps.**

### 1.2 Where the call comes from

`PlayAnim` has **exactly two call sites in the entire codebase** (measured by
`ReadAllLines` scan over all 55 `.h/.cpp/.inl` under `Source/GrandpaNight`):

1. `GNThreat.cpp:1151` — inside `PlayAnimForState`, which is called from **one** place,
   `GNThreat.cpp:1038` inside `SetState`.
2. `GNThreat.cpp:1426` — the hysteresis gate in `UpdateMovement`.

`UpdateMovement` is called from `Tick` at `GNThreat.cpp:1347`, and `Tick` is an
`AActor` tick: **once per frame**. The gate is a single `if` at `:1424`, so it can fire
**at most once per frame**.

⇒ **The observed 1-line-per-frame is the maximum the gate can produce, and the gate is
saturating it on 24,831 of 26,981 frames (92.1%).**

`SetState` is *not* a contributor. It early-outs on a no-op transition
(`GNThreat.cpp:1002-1004`: `if (bHasEnteredState && State == NewState) { return; }`), and
the log agrees: **`threat state -> Wander` appears exactly once in 28,341 lines**
(`runH_pie_park.log:3300`), and `threat anim resolve` exactly once (`:3301`).

The remaining 2,150 frames with no play line are the genuine path-`Idle` windows on
arrival, where the gate correctly does nothing.

### 1.3 The alternation is a two-cycle, not jitter

1,999 flips in 1,999 consecutive lines means the selection is **always the opposite of
what it was**. That is the arithmetic signature of `bShouldPatrol == !bWasPatrolling`,
which is §2.

### 1.4 What it looks like to a player — and this is the part that matters

The thrash is not cosmetic. Verified against the engine source on this machine:

```
SkeletalMeshComponent.cpp:4278  void USkeletalMeshComponent::PlayAnimation(UAnimationAsset* NewAnimToPlay, bool bLooping)
SkeletalMeshComponent.cpp:4286      SetAnimationMode(EAnimationMode::AnimationSingleNode);
SkeletalMeshComponent.cpp:4287      SetAnimation(NewAnimToPlay);
SkeletalMeshComponent.cpp:4288      Play(bLooping);
SkeletalMeshComponent.cpp:4302      SingleNodeInstance->SetAnimationAsset(NewAnimToPlay, false);
AnimSingleNodeInstanceProxy.cpp:213 void FAnimSingleNodeInstanceProxy::SetAnimationAsset(...)
AnimSingleNodeInstanceProxy.cpp:217     CurrentTime = 0.f;      <-- THE REWIND
```

**Every `PlayAnim` call resets `CurrentTime` to 0.** Concretely, from the log's own
`len=` fields (`runH_pie_park.log:3324-3330`):

| Sequence | `len` | Survives | Fraction of cycle ever shown |
|---|---|---|---|
| Walk | **1.30 s** | 1 frame = 13.3 ms | **≈ 1.0 %** |
| Idle | **2.97 s** | 1 frame = 13.3 ms | **≈ 0.45 %** |

So Grandpa is not "stuttering". He is **locked in the first frame of the walk cycle and
the first frame of the idle cycle, alternating between them ~70 times a second, for six
hours.** The code comment at `GNThreat.cpp:1391-1393` calls this "reads as a stutter" —
that understates it by an order of magnitude.

**Two engine facts I checked specifically because they were candidate mechanisms, and
both are DEAD:**

- ⛔ **"One-frame lag in `GetAnimationAsset()` would make `bWasPatrolling` read stale."**
  **REFUTED.** `UAnimSingleNodeInstance::GetAnimationAsset()` returns `CurrentAsset`
  directly and synchronously — `AnimSingleNodeInstance.cpp:99-102`, and
  `CurrentAsset` is written synchronously at `AnimSingleNodeInstance.cpp:30`. There is no
  proxy round-trip and no deferred apply. The project's own probe at
  `GNThreat.cpp:1204-1211` reading `live=` immediately after the call is sound.
- ⛔ **"The delays are read from a config/UPROPERTY the running instance does not hold."**
  **REFUTED by reading the declarations.** `WanderMovingAnimDelay` (`GNThreat.h:151`),
  `WanderIdleAnimDelay` (`:155`), `WanderMovingSeconds` (`:160`) and `WanderIdleSeconds`
  (`:161`) carry **no `UPROPERTY` macro** — compare `:144` (`WanderSpeed`) and `:145`,
  which do. They are plain members with in-class initialisers, and `public:` is in force
  from `GNThreat.h:28` to `:285`. **They cannot be overridden by a Blueprint or by
  config, and the live values are exactly 0.6f and 1.2f.** This mechanism is closed.

---

## 2. WHY THE HYSTERESIS DOES NOT HOLD — THE MECHANISM

### 2.1 The gate, quoted exactly

`GNThreat.cpp:1401-1428`:

```cpp
1401    if (State == EGNThreatState::Wander && AnimWander && AnimPatrol)
1402    {
1403        if (!bMoveIdle)
1404        {
1405            WanderIdleSeconds = 0.0f;
1406            WanderMovingSeconds += DeltaSeconds;
1407        }
1408        else
1409        {
1410            WanderMovingSeconds = 0.0f;
1411            WanderIdleSeconds += DeltaSeconds;
1412        }
1413
1419        const bool bWasPatrolling = (GetCurrentAnimSequence() == AnimPatrol);
1420        const bool bShouldPatrol = bWasPatrolling
1421            ? (WanderMovingSeconds < WanderIdleAnimDelay)
1422            : (WanderMovingSeconds >= WanderMovingAnimDelay);
1423
1424        if (bShouldPatrol != bWasPatrolling)
1425        {
1426            PlayAnim(bShouldPatrol ? AnimPatrol : AnimWander, /*bLooping*/ true);
1427        }
1428    }
```

### 2.2 The defect, in one sentence

⛔ **`GNThreat.cpp:1421` — the "stay patrolling" branch tests `WanderMovingSeconds`
(the MOVING accumulator) against `WanderIdleAnimDelay` (the IDLE delay), when it is
supposed to test `WanderIdleSeconds`. `WanderIdleSeconds` is therefore written at
`:1405` and `:1411` and read NOWHERE in the codebase — it is dead state, and the
author's own header comment describes a design that was never implemented.**

The intent is documented in the header and is unambiguous — `GNThreat.h:157-158`:

> "Accumulated time in each condition. Reset by the opposite transition…"

and `GNThreat.h:153-154`:

> "The matching OFF delay, in seconds. Deliberately about twice the ON delay so the two
> thresholds cannot be crossed in a single frame and thrash."

**The 2:1 ratio is correct. The accumulator it is compared against is the wrong one.**

### 2.3 The proof that this alone produces the observed log

Let `M = WanderMovingSeconds`. During continuous patrol the path following component
never reports `Idle`, so line `:1410` never runs and **M grows monotonically and is never
reset**. Once `M >= WanderIdleAnimDelay` (1.2 s — reached ~1.2 s into the first leg,
which is why the spam starts at frame 620, 83 frames after the move request at
`runH_pie_park.log:3321` frame 537):

| | branch taken | value | result |
|---|---|---|---|
| `bWasPatrolling == true` (live = Walk) | `:1421` | `M < 1.2` → **`false`** | `false != true` → **`PlayAnim(AnimWander)` = Idle** |
| `bWasPatrolling == false` (live = Idle) | `:1422` | `M >= 0.6` → **`true`** | `true != false` → **`PlayAnim(AnimPatrol)` = Walk** |

**⇒ `bShouldPatrol = !bWasPatrolling`, identically, forever. ⇒ the guard at `:1424` is
unconditionally satisfied. ⇒ the gate calls `PlayAnim` on every single frame and
alternates forever, until the path happens to report `Idle` for one frame and zeroes `M`.**

That is not a hypothesis about the log; it is the *only* arithmetic in the program that
yields a perfect 1:1 alternation, and the log shows 1,999 flips in 1,999 lines with zero
exceptions.

**The 0.6 s and 1.2 s delays are not "not holding". They are both permanently satisfied
in opposite directions and neither is doing any work.**

### 2.4 All five candidate mechanisms from the brief, checked and resolved

The brief asked me to check rather than assume. Measured outcomes:

| Candidate mechanism | Verdict | Evidence |
|---|---|---|
| Delays read from a config/UPROPERTY the instance does not hold | **REFUTED** | `GNThreat.h:151/155` have no `UPROPERTY`; plain members, `public:` from `:28` |
| A timestamp being reset under the comparison | **REFUTED** — and this is the finding | `WanderMovingSeconds` is reset at `:1410` only on `bMoveIdle`; it is *never* reset by the gate itself, so it climbs monotonically. `WanderIdleSeconds` is never read at all |
| Velocity / path-following input jittering at the threshold, each crossing restarting the timer | **REFUTED as the cause** | Only **23** move requests in the whole night (`runH_pie_park.log:3321, 3601, 3856, 4111, 4574, 5422, 6183, 7775, 10181, 10893, 11134, 11724, 14027, 15866, 16359, 18781, 20206, 21711, 22676, 24130, 25084, 26833, 28023`) — the input is *not* jittering per frame. **And the fix does not depend on the input being clean**: with the correct accumulator, a single-frame glitch cannot move either counter past a 0.6/1.2 s band |
| `AdvanceAnim` called more than once per tick | **REFUTED** | No symbol `AdvanceAnim` exists anywhere in the module (scan: 0 hits). The relevant function is `UpdateMovement`, and the max play lines per engine frame measured is **1** |
| The anim is re-selected by a path other than the hysteresis gate | **REFUTED for this run** | `SetState` fired once (`:3300`); `PlayAnimForState` fired once (`:3301`); one writer per frame, measured. **Residual risk flagged in §6.** |

### 2.5 One line I could not attribute — stated, not hidden

`runH_pie_park.log:3324` (frame 620) is the **first** gate-driven play line and it is
**IDLE**. By §2.3 an IDLE line requires `bWasPatrolling == true`, i.e. the mesh already
holding Walk — but the previous play line is `:3302` (frame 6536 unwrapped… frame 536
printed), which is Idle from `PlayAnimForState`. The two readings cannot both be true.

Reconciling it requires either a sub-`1.2 s` first crossing (the `M >= 0.6` Walk should
then have fired ~43 frames earlier and logged) or a third writer. The window contains a
documented hitch — `runH_pie_park.log:3323`, frame 538:
`GetSimulationTimeStep() - Max iterations 8 hit while remaining time 0.071047 >
MaxSimulationTimeStep (0.050)` — so the accumulated `M` at frame 620 is within ~1% of
the 1.2 s boundary and frame times in the window measure 13–15 ms.

**I am marking this single line `UNVERIFIED` and I am not building the diagnosis on it.**
It is **1 line in 24,831 (0.004%)**; the steady state is 24,000+ frames of unambiguous
alternation, and §2.3 is a closed-form proof that does not depend on the transient. What
would settle it: a `-ExecCmds` PIE run logging the two accumulators per tick, which is
exactly the instrumentation §6 asks Phase B to add.

---

## 3. EVERY CALLER OF THE ANIM-SELECTION PATH

Measured by scanning all 55 `.h/.cpp/.inl` files under `Source/GrandpaNight` with
`[System.IO.File]::ReadAllLines` and printing every line containing the symbol.

### 3.1 `PlayAnim` (`GNThreat.cpp:1154`, declared `GNThreat.h:226`)

| # | Call site | Reached from | Bypasses the hysteresis gate? |
|---|---|---|---|
| 1 | `GNThreat.cpp:1151` | `PlayAnimForState` (`:1098`) ← `SetState` (`:1038`) ← 11 `SetState` sites (`:877, :1303, :1307, :1313, :1608, :1614, :1641, :1661, :1676, :1683, :1691`) | **Not a bypass** — it is the state-change path, and `SetState` early-outs on a no-op (`:1002-1004`). Log: fired **once**. |
| 2 | `GNThreat.cpp:1426` | the gate in `UpdateMovement` ← `Tick` (`:1347`) | **The gate itself.** This is the writer. |

**There is no third caller in C++.** The declaration at `GNThreat.h:226` is
`UFUNCTION(BlueprintCallable, Category = "Grandpa|Anim")`, so a Blueprint *can* call it —
see the residual risk in §6.

### 3.2 `PlayAnimForState` (`GNThreat.cpp:1098`, declared `GNThreat.h:218`)

| # | Call site | Reached from | Bypasses the gate? |
|---|---|---|---|
| 1 | `GNThreat.cpp:1038` | `SetState` only | No — but note it is **unconditional inside `SetState`**: it runs on *every* accepted transition, including a transition *into* Wander, where it unconditionally selects `AnimWander` (Idle) at `:1113` and stomps whatever locomotion pose the gate had chosen. Measured harmless here (1 transition), but it is a latent second writer for the Wander case. |

### 3.3 `GetCurrentAnimSequence` (`GNThreat.cpp:1214`, declared `GNThreat.h:272`)

| # | Call site | Role |
|---|---|---|
| 1 | `GNThreat.cpp:1419` | the gate's `bWasPatrolling` — **inside** the gate, correct |
| 2 | `GNThreat.cpp:1172` | `PlayAnim`'s null-assignment warning, correct |

### 3.4 Verdict on "which one bypasses the gate"

**Within C++, none bypasses it — and that is exactly why the bug is so clean to state:
the gate is the only writer, and the gate is wrong.** The gate does not *fail to be
consulted*; it is consulted, evaluates to `!bWasPatrolling`, and fires every frame.

The one real bypass risk is outside C++ and is listed in §6.

---

## 4. THE PATCH

### 4.1 Primary fix — one token

**File: `Source/GrandpaNight/GNThreat.cpp` · line 1421 · one identifier.**

```diff
--- a/Source/GrandpaNight/GNThreat.cpp
+++ b/Source/GrandpaNight/GNThreat.cpp
@@ -1418,7 +1418,7 @@ void AGNThreat::UpdateMovement(float DeltaSeconds)
 		const bool bWasPatrolling = (GetCurrentAnimSequence() == AnimPatrol);
 		const bool bShouldPatrol = bWasPatrolling
-			? (WanderMovingSeconds < WanderIdleAnimDelay)
+			? (WanderIdleSeconds < WanderIdleAnimDelay)
 			: (WanderMovingSeconds >= WanderMovingAnimDelay);
```

That is the entire behavioural change. It is not a "proposed improvement" — it is the
line that §2.3 proves is wrong.

**Why this is sufficient, traced:** enter walk after 0.6 s of `!bMoveIdle` (`:1422`,
already correct); while walking, `WanderIdleSeconds` is pinned to 0 by `:1405`, so
`:1421` yields `0 < 1.2` = **true** = `bWasPatrolling` → **no call, walk holds
indefinitely**; on arrival `bMoveIdle` is true, `:1410` zeroes `WanderMovingSeconds` and
`:1411` grows `WanderIdleSeconds`; at 1.2 s `:1421` yields false → **one** switch to Idle;
thereafter `:1422` sees `0 >= 0.6` = false → Idle holds. **Two switches per patrol leg,
against 24,831 measured.**

**Bonus, not a side effect:** `WanderIdleSeconds` stops being dead code. It is currently
write-only, which is the signature that made this bug survive a 100/100-green test suite.

### 4.2 I am deliberately NOT adding a second guard

It is tempting to add an idempotence check ("do nothing if the target is already live").
**That would be dead code** and this project bans dead code. `bShouldPatrol !=
bWasPatrolling` at `:1424` already *is* that check, and it becomes a real one the moment
`:1421` reads the right accumulator. Adding a second comparison on the same condition
buys nothing and hides the next regression.

### 4.3 Documentation fix — the comment now lies

**File: `Source/GrandpaNight/GNThreat.cpp` · lines 1389-1393.** The comment says:

> "path status alone flaps every time a leg completes and a new one is issued, and
> swapping the sequence on each flap restarts the animation and reads as a stutter.
> 0.6 s inside and 1.2 s outside keeps one leg of travel from being enough to change the pose."

Two claims in that comment are contradicted by this session's evidence and should be
corrected while the file is open:

- **"path status alone flaps"** — REFUTED. 23 move requests in a 360 s night, one every
  ~15 s. The input is not flapping; the band was reading the wrong accumulator.
- **"reads as a stutter"** — REFUTED and understated. The sequence is rewound to zero on
  every call (`AnimSingleNodeInstanceProxy.cpp:217`), so the visible result is a frozen
  first frame at ≈1% of the cycle, not a stutter.

Suggested replacement text for `GNThreat.cpp:1391-1393`:

> `//  swapping the sequence on each call restarts it from zero — not a stutter: a
>  //  rewound sequence never advances (see FAnimSingleNodeInstanceProxy::SetAnimationAsset,
>  //  which sets CurrentTime = 0), so at 75 fps the pose is pinned to the first ~1% of
>  //  the cycle. 0.6 s inside and 1.2 s OUTSIDE keeps one leg of travel from being
>  //  enough to change the pose; the outside test MUST read WanderIdleSeconds, the
>  //  inside test WanderMovingSeconds. Reading the moving counter for both is what made
>  //  this fire every frame — see Research/anim_thrash_2026-10-01.md.`

### 4.4 Test-visibility: one extraction + one friend declaration

**⛔ The gate as shipped cannot be reached by any unit test.** It is welded to
`AIC->GetPathFollowingComponent()->GetStatus()` inside `UpdateMovement`
(`GNThreat.cpp:1369-1370`), and `UpdateMovement` is private (`GNThreat.h:295`) with an
early-out at `:1353-1357` when there is no controller. A test cannot set that status:
`UPathFollowingComponent::SetStatus` is **protected** (`PathFollowingComponent.h:444`),
and the obvious workaround — a `UCLASS` subclass of `UPathFollowingComponent` that
exposes it — **is impossible in a `.cpp`, because UHT only scans headers.**

I considered and rejected the fake-component route on measured grounds:
`AAIController::SetPathFollowingComponent` **is** public (`AIController.h:457`, and the
implementation is a bare pointer assignment, `AIController.cpp:1203-1212`, with no
registration side effects), and `RequestMove` **is** public virtual
(`PathFollowingComponent.h:248`). So a swap was possible — but it needs a new `.h` for
the subclass plus a live `AAIController` in every test, which is more moving parts than
a three-line extraction.

**So: extract the gate verbatim.** Pure code move, no behaviour change, and the buggy
lines stay the lines under test.

**File: `Source/GrandpaNight/GNThreat.cpp` · at `:1401`, and new function after `:1531`.**

```diff
--- a/Source/GrandpaNight/GNThreat.cpp
+++ b/Source/GrandpaNight/GNThreat.cpp
@@ -1401,7 +1401,7 @@ void AGNThreat::UpdateMovement(float DeltaSeconds)
 	if (State == EGNThreatState::Wander && AnimWander && AnimPatrol)
 	{
-		UpdateWanderAnimHysteresis(DeltaSeconds, bMoveIdle);
+		// body moved verbatim to UpdateWanderAnimHysteresis below
+	}
```

Concretely — replace the whole of `GNThreat.cpp:1401-1428` with the single call:

```cpp
	// The locomotion gate, extracted so a unit test can drive it without a
	// navmesh. A pure move: the body is the old :1401-1428 unchanged, and the one
	// behavioural change in this file is the accumulator at :1421.
	if (State == EGNThreatState::Wander && AnimWander && AnimPatrol)
	{
		UpdateWanderAnimHysteresis(DeltaSeconds, bMoveIdle);
	}
```

and add, after `UpdateMovement` ends at `GNThreat.cpp:1531`:

```cpp
void AGNThreat::UpdateWanderAnimHysteresis(float DeltaSeconds, bool bMoveIdle)
{
	// The body of the old GNThreat.cpp:1401-1428, verbatim, with the ONE fix:
	//
	//   -            ? (WanderMovingSeconds < WanderIdleAnimDelay)
	//   +            ? (WanderIdleSeconds   < WanderIdleAnimDelay)
	//
	// See Research/anim_thrash_2026-10-01.md. Read the moving accumulator for the
	// OFF delay and both branch tests become constants in opposite directions
	// during continuous patrol, `bShouldPatrol` collapses to `!bWasPatrolling`,
	// and the guard below fires on every frame: 24,831 anim switches in a
	// 360 s night, with every PlayAnim rewinding CurrentTime to 0
	// (AnimSingleNodeInstanceProxy.cpp:217), so the pose never left frame 1.
	//
	// bMoveIdle is passed in rather than read here so a test can supply it; the
	// only caller passes the same value the switch below uses.
	if (!bMoveIdle)
	{
		WanderIdleSeconds = 0.0f;
		WanderMovingSeconds += DeltaSeconds;
	}
	else
	{
		WanderMovingSeconds = 0.0f;
		WanderIdleSeconds += DeltaSeconds;
	}

	const bool bWasPatrolling = (GetCurrentAnimSequence() == AnimPatrol);
	const bool bShouldPatrol = bWasPatrolling
		? (WanderIdleSeconds < WanderIdleAnimDelay)
		: (WanderMovingSeconds >= WanderMovingAnimDelay);

	if (bShouldPatrol != bWasPatrolling)
	{
		PlayAnim(bShouldPatrol ? AnimPatrol : AnimWander, /*bLooping*/ true);
	}
}
```

**File: `Source/GrandpaNight/GNThreat.h` · two additions.**

```diff
--- a/Source/GrandpaNight/GNThreat.h
+++ b/Source/GrandpaNight/GNThreat.h
@@ -282,6 +282,13 @@ protected:
 	void OnScaredOff();
 
+	#if WITH_DEV_AUTOMATION_TESTS
+	// Drives the wander-animation hysteresis by hand, because the gate is welded to
+	// the path following component's status and a unit test has no navmesh. Matches
+	// the pattern at Character/GNCharacter.h:542-543 and
+	// GrandpaNightGameMode.h:508-509. The accessor is defined in
+	// Tests/GNThreatAnimHysteresisTests.cpp - `friend struct F;` is only a
+	// declaration, so Tests/GNTestAccessors.h needs no edit and no other lane's
+	// file is touched.
+	friend struct FGNThreatTestAccessor;
+	#endif
+
 protected:
 	virtual void BeginPlay() override;
@@ -293,6 +300,12 @@ private:
 
 	void SetState(EGNThreatState NewState);
 	void UpdateMovement(float DeltaSeconds);
+
+	/** The Wander idle<->walk locomotion band, split out of UpdateMovement so a
+	 *  unit test can step it with a hand-supplied path status. bMoveIdle mirrors
+	 *  the EPathFollowingStatus::Idle read at GNThreat.cpp:1370. */
+	void UpdateWanderAnimHysteresis(float DeltaSeconds, bool bMoveIdle);
+
 	void TransitionCheck(float DeltaSeconds);
```

`UpdateMovement` is private (`GNThreat.h:295`); `Tick` is protected (`:287`). The accessor
reaches `UpdateWanderAnimHysteresis` so the test drives **the real, shipping decision
code**, supplying the one input by hand.

**The four delay/accumulator members need no hook at all** — `public:` is in force from
`GNThreat.h:28` to `:285`, so the test reads *and writes* them directly. So do
`PlayAnim` (`:226`) and `GetCurrentAnimSequence` (`:272`).

### 4.5 Files to claim in Phase B

| Path | Change | Risk |
|---|---|---|
| `Source/GrandpaNight/GNThreat.cpp` | **1 token** (`:1401` block → call, new function after `:1531`, `:1421` fix inside it); comment block `:1389-1393` | Behaviour change. The only product edit in this lane |
| `Source/GrandpaNight/GNThreat.h` | +7-line friend block before `:285`; +6-line private declaration after `:295` | Compile-time only; the friend is guarded by `WITH_DEV_AUTOMATION_TESTS` and never seen by Shipping |
| `Source/GrandpaNight/Tests/GNThreatAnimHysteresisTests.cpp` | **NEW** (authored, this session) | Compile-time only |

⛔ **No other file. In particular: do not touch `Content/GN_Character/BP_Threat.uasset`
(WAVE_BRIEF §2, byte-identical to HEAD) and do not touch any existing test file.**
`FScopedTestWorld` from `GNNThreatCollisionTests.cpp:233` is in a .cpp-local namespace
(`:135`), so the new test carries its own copy rather than editing another lane's file —
see §5.6 for that trade-off stated honestly.

---

## 5. THE TEST

**New file: `Source/GrandpaNight/Tests/GNThreatAnimHysteresisTests.cpp`**
**Name root: `NightWithGrandpa.GNThreat.Anim.*`** — a prefix the corrected command
`Automation RunTests GrandpaNight+NightWithGrandpa` already selects (WAVE_BRIEF §7), so
**no source rename and no build-command change is needed.**

### 5.1 What the existing suite does NOT catch, precisely

⛔ **Measured: not one of the 11 test files under `Source/GrandpaNight/Tests/` contains
the string `GetCurrentAnimSequence`, `PlayAnim`, `AnimPatrol` or `AnimWander`.** There is
**no animation test in the project at all.** The 25 `GetDefault<AGNThreat>()` tests assert
CDO *tunables* (speed, hearing radius, stance-off) and the 3 world-backed ones assert
*collision*; none of them observes the mesh.

That is why **100 tests / 100 Success / 0 Fail** coexisted with an antagonist frozen on
frame 1 of his walk cycle for six hours. A test that only asserts "the right animation is
playing" would pass today, because the right animation *is* playing on every single line
of the log (`live=` matches intent 24,831/24,831). **A per-frame assertion is the only
kind that can see this bug.**

### 5.2 Test 1 — the gate does not flip on a stable input (the one that fails today)

`NightWithGrandpa.GNThreat.Anim.WanderHysteresisDoesNotFlipPerFrame`

Drives the **real** gate (`UpdateWanderAnimHysteresis`, §4.4) at 75 Hz over a 15.0 s
scripted timeline, and asserts the property that is violated, not a proxy for it.

```
   t= 0.00 .. 2.00 s   path Idle     (arrived, standing)
   t= 2.00 .. 7.00 s   path Moving   (one continuous 5.0 s leg)
   t= 7.00 ..10.00 s   path Idle
   t=10.00 ..15.00 s   path Moving
```

Block lengths are chosen so every block has an interior longer than the settle window
(wider delay + 0.25 s = 1.45 s at the authored defaults) — an idle block must clear that
*plus* the 1.2 s off-delay, which is why block 3 is 3.0 s and not 1.5 s.

Assertions:
- `InteriorSwitches[i] == 0` for all four blocks, sampled once per frame. **This is the
  load-bearing one.** Not "changes < N": *zero*. A single frame where the pose moves
  while the path status has not changed is the defect.
- `TotalSwitches == 4` — one per locomotion transition in the script.
- `TotalSwitches <= 8` — a frame budget carrying the measurement in its message.
- The pose **is** `AnimPatrol` at the end, and 0.8 s further of continuous moving does
  not move it. Without these, a gate that returned early — or whose `:1401` guard
  silently no-op'd — would score zero switches and *pass* the first two assertions.

### 5.3 Test 2 — the surgical pin for the wrong token

`NightWithGrandpa.GNThreat.Anim.IdleAccumulatorDrivesTheOffDelay`

This isolates the defect with no timeline at all. On a **patrolling** instance:

1. `WanderMovingSeconds = 5.0f` (far past `WanderIdleAnimDelay` = 1.2),
   `WanderIdleSeconds = 0.0f`, status `Moving`. Step once.
   **Assert: still on `AnimPatrol`.**
   → **FAILS TODAY.** The gate reads `WanderMovingSeconds` (5.0), `5.0 < 1.2` is false,
   and it drops to Idle — on frame one, with no reason.
2. `WanderIdleSeconds = 1.5f` (past the band), status `Idle`. Step once.
   **Assert: now on `AnimWander`.**
3. `WanderIdleSeconds = 0.0f` again, status `Idle`. Step once.
   **Assert: back to `AnimWander` and it STAYS** — stepping 30 more idle frames must
   produce zero further switches, which pins that the accumulator resets rather than
   latches.

Step 1 is the minimal reproduction of the entire bug. It is four lines, needs no world
tick, no navmesh, and no clock.

### 5.4 Test 3 — the delays come from the live instance

`NightWithGrandpa.GNThreat.Anim.DelaysAreReadFromTheLiveInstance`

Guards the mechanism the brief asked about, and pins it against a future CDO-constant or
config refactor.

1. Spawn a threat. Assert `HasActorBegunPlay()` — a world that silently failed to
   initialize would otherwise turn every later assertion into a no-op that passes.
2. Read `WanderMovingAnimDelay` / `WanderIdleAnimDelay` **off the instance** and assert
   `0.6f` / `1.2f`, and assert `WanderIdleAnimDelay > WanderMovingAnimDelay` (the 2:1
   ratio is the anti-thrash property named at `GNThreat.h:153-154`).
3. Assert they are **identical to the CDO** and separately assert they are **plain
   members, not reflected** — `FindFProperty<FProperty>(AGNThreat::StaticClass(),
   "WanderMovingAnimDelay") == nullptr`. That is a *compile-time* proof that no Blueprint
   or config can retune them, so the "read from a config/UPROPERTY" mechanism can never
   be reintroduced unnoticed.
4. **Set them on the instance to 1.5 / 3.0 and re-run Test 1's timeline.** Assert the
   transitions now land at the *new* times (first switch at 1.5 s, not 0.6 s).
   → If the gate ever reads a CDO constant or a config instead of the live members, the
   second run is byte-identical to the first and this **fails**.

### 5.5 Tests 4 and 5 — cheap contracts that remove the ambiguity

`NightWithGrandpa.GNThreat.Anim.PatrolAndStandstillAreDistinctAssets`
Pins that `AnimWander` and `AnimPatrol` both resolve and are **different** sequences.
`bWasPatrolling` at `:1419` is a pointer comparison; if the two ever aliased, the whole
gate would become a no-op and the defect would be invisible to a count-based test.

`NightWithGrandpa.GNThreat.Anim.PlayAnimRewindsToZero`
Pins the engine fact that turns a log-line count into a *visible* freeze:
`PlayAnim` must leave `ThreatMesh->GetSingleNodeInstance()->GetCurrentTime() == 0.0f`
(`AnimSingleNodeInstance.h:114`, impl `AnimSingleNodeInstance.cpp:344-347`, because
`FAnimSingleNodeInstanceProxy::SetAnimationAsset` sets `CurrentTime = 0.f` at
`AnimSingleNodeInstanceProxy.cpp:217`). This test is the one that would catch a future
engine-side change making a rewind cheaper — and it documents *why* 24,831 calls is a
defect and not a curiosity.

### 5.6 Honest note on the duplicated fixture

`FScopedTestWorld` (`GNNThreatCollisionTests.cpp:233`) sits in namespace
`GNNThreatCollisionTestPrivate` (`:135`) inside a `.cpp`, so it is **not reachable** from a
new translation unit. The new file therefore carries its own copy under its own namespace.

I chose that over hoisting the fixture into a shared `Tests/GNTestWorld.h` deliberately:
hoisting is the better end state, but it edits **two files owned by other lanes** and the
Wave Brief §1 makes file ownership absolute. **Recommendation for the orchestrator:** if
a fourth lane is free in Phase B, hoist `FScopedTestWorld` and `SkipWithReason` into
`Tests/GNTestWorld.h` and have all three world-backed threat test files include it. That
is a cleanup, not a blocker — the duplicated copy is correct as written.

### 5.7 What my tests catch that the existing suite does not

| Failure | Existing suite | This file |
|---|---|---|
| Gate flips on every frame (today) | **passes** — nothing asserts on the mesh | T1 `SequentialChangesInsideAnySteadyBlock == 0` → **fails** |
| Off-delay reads the moving accumulator (today) | **passes** — no anim test exists | T2 step 1 → **fails** |
| Delays read from CDO/config instead of the instance | **passes** — 25 tests read the CDO and would be *satisfied* by a CDO read | T3 step 4 → **fails** |
| `WanderIdleSeconds` deleted as "unused" | **passes** | T2 step 1 stops compiling / fails |
| `AnimPatrol` aliased to `AnimWander` | **passes** | T4 → **fails** |
| Sequence stops rewinding (engine change) | **passes** | T5 → **fails** |
| "The right animation is playing" | passes today **and** passes after the fix | — |

---

## 6. `NEEDS-PHASE-B` — executable without re-reading this report

Ordered. Each is a command or a click, not an investigation.

**B1 — BP_Threat has no second anim writer.** `PlayAnim` is
`UFUNCTION(BlueprintCallable)` (`GNThreat.h:226`) and `GNThreat.h:196-199` records that
`BP_Threat.uasset`'s EventGraph contains a live `PlayAnimation` node. I proved from the log
that in `runH_pie_park.log` **no second writer fired** (max 1 play line per engine frame,
24,831/24,831). I **cannot inspect the `.uasset` in Phase A**, so a Blueprint `Event Tick
→ Play Animation` remains a *possible* additional writer that this run did not exercise.
→ **Editor, one inspection:** open `BP_Threat` → EventGraph → search for `Event Tick` and
`Play Animation`. If an `Event Tick` drives `Play Animation`, it is writer #3 and must be
removed. **Do not save the asset** — WAVE_BRIEF §2 makes any write a critical failure.
Report the finding either way.

**B2 — Apply the patch and build.** Four edits, in this order:
1. `Source/GrandpaNight/GNThreat.cpp` — replace the `:1401-1428` block with the call from
   §4.4, and add `UpdateWanderAnimHysteresis` after `:1531`. **The one behavioural
   change is inside it: `WanderMovingSeconds` → `WanderIdleSeconds` on the old `:1421`.**
2. `Source/GrandpaNight/GNThreat.cpp` — replace the `:1389-1393` comment with the
   corrected text from §4.3.
3. `Source/GrandpaNight/GNThreat.h` — the two blocks from §4.4 (friend before `:285`,
   private declaration after `:295`).
4. Add `Source/GrandpaNight/Tests/GNThreatAnimHysteresisTests.cpp` (authored this
   session, §5).
5. `E:\GNight\_staging\rebuild_and_launch.ps1` — **run the script, do not hand-roll UBT**
   (AGENTS.md §2.3; it kills the editor, waits 6 s, builds, re-arms
   `PackageRestoreData.json`, relaunches, polls for a real HTTP 200).
6. Expect `Result: Succeeded` on both Editor and Shipping targets.

**B3 — Run the suite with the load-bearing `+`.**
```
-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
```
→ expect `Found 105 automation tests` — 100 existing plus the **5** in
`Tests/GNThreatAnimHysteresisTests.cpp`, which I counted mechanically this session
(5 distinct `IMPLEMENT_SIMPLE_AUTOMATION_TEST` names, all under
`NightWithGrandpa.GNThreat.Anim.*`). Per the brief's §7 rule, **the engine's `Found N` is
the count** — if it says 105 the tests were selected; if it says 100 they were not, and
a green run means nothing. Require `EXIT CODE: 0` **and** confirm all five
`NightWithGrandpa.GNThreat.Anim.*` names appear in `Test Completed` lines with
`Result={Success}`. A green run that did not *find* them is the §3-trap-5 failure mode.

**B3a — Read the two failure messages before believing a pass.** `WanderHysteresisDoesNotFlipPerFrame`
is the one that fails today, and it reports the measurement in its own text
(`a 15 s script at 75 fps must not spend more than a handful of frames switching the
animation (was N)`). If you see `Found 105` and `0 Fail` but that assertion is absent
from the report, the tests were skipped, not passed.

**B4 — Prove the fix in PIE, from the log.** Launch, play to `OnNightSurvived`, then on the
new log:
```powershell
$l=[System.IO.File]::ReadAllLines("E:\GNight\Saved\Logs\<new>.log")
($l | Where-Object { $_ -like '*GNLog*threat anim play*' }).Count
```
Expect **tens**, not tens of thousands: ≈2 switches per patrol leg × 23 legs ≈ **46**.
Acceptance: `Play <= 100` for a 360 s night. Also expect `threat state -> Wander` to still
be `1`.

**B5 — Close the §2.5 `UNVERIFIED`.** Temporarily log both accumulators per tick from
`GNThreat.cpp:1403-1412` (behind the existing `LogGNLog` channel) for one PIE run, confirm
`WanderMovingSeconds` climbs monotonically while `WanderIdleSeconds` stays 0, then **remove
the temporary logging**. This is the only way to attribute `runH_pie_park.log:3324`
exactly; it is one line out of 24,831 and does not gate the fix.

**B6 — Render gate (AGENTS.md §4.1).** This is a *render* defect, so a green suite is not
the finish line. Capture `L_ParkNight` PIE with Grandpa patrolling, **settle 5 frames per
capture** (WAVE_BRIEF §4 — auto-exposure is temporal and single-frame captures produced
this project's bogus "86.7–89% pure black" figures). Judge on: *does the walk cycle
actually cycle?* Open it with the `read` tool and look. **Commit the image to
`Research/evidence/`.**

### Two C++ traps in the new test, already checked — do not "fix" them

Both are verified against the installed 5.8.3 `AutomationTest.h` this session, and both
are load-bearing. If a Phase B build fails on either, **the fix is in the test, not the
overload** — the shapes are deliberate.

1. ⛔ **`TestEqual(TEXT("..."), SomeFloat, 0.0f)` picks the TEMPLATE, not the
   tolerance overload.** `AutomationTest.h:2034` is
   `TestEqual(const FString&, float, float, float Tolerance = UE_KINDA_SMALL_NUMBER)`,
   but `:2185` is an unconstrained `TestEqual(const TCHAR*, const ValueType&,
   const ValueType&)` that compares with `!=` — **no tolerance**. With a `TEXT("...")`
   first argument the template wins (exact `const TCHAR*` match beats a user-defined
   `FString` conversion), so a float assertion silently becomes exact-comparison.
   Every float assertion in the new file therefore passes an explicit `FString` **and**
   an explicit `FloatTolerance`, which forces `:2034` and excludes the 3-arg template.
2. ⛔ **`TestEqual` deduces ONE `ValueType` from both arguments** (`:2185`, and
   `TestNotEqual` at `:2412`). `AnimWander` is `TObjectPtr<UAnimSequence>` while
   `GetCurrentAnimSequence()` returns `UAnimSequence*`; passing one wrapped and one raw
   is a **template deduction failure**, not a comparison. Every pointer assertion calls
   `.Get()` on the `TObjectPtr` side.

Also verified, and safe: `TestNull` has both a `const TCHAR*` (`:2530`) and a
`const FString&` (`:2532`) form that the first-argument type disambiguates;
`TestNotNull` is a template on `const ValueType*` (`:2449`); and
`FindFProperty<T>(const UStruct*, const TCHAR*, ...)` is `UnrealType.h:7418`.

### Instruments I did NOT use, and why

My diagnosis depends on **none** of the three suspect instruments. For the record, and
because the brief asked me to say so rather than reason past them:

- ⛔ **`project_point_to_navigation` `query_extent` defaulting to `(0,0,0)`** — NOT USED.
  My mechanism is pure accumulator arithmetic and needs no navigation query.
- ⛔ **`line_trace_single` returning null 5/5** — NOT USED.
- ⛔ **`find_path_to_location_synchronously` linking 0/840** — NOT USED.

The one place a world-query *could* have contaminated this is the `threat move request`
lines, which report `threat_nav=on-mesh` on all 23 — and those are produced by
`GNProjectMoveDestination`, the project's own C++ helper, **not** by the MCP tool. I did
not use any MCP navigation tool, and I make **no claim about the park navmesh or the
Tower/Home coverage** in this report; that is another lane's, and per §5 of my brief and
AGENTS.md §2.4 the park navmesh is closed and healthy.

**I also make no claim about movement.** Grandpa's locomotion is untouched by this patch.

---

## 7. WHAT I DID NOT DO, WITH THE MEASURED REASON

- **Did not open the editor or run UBT.** Phase A, and another lane holds the engine.
- **Did not edit `Source/**`.** The patch is a diff in §4 only.
- **Did not compile the test.** It is transcribed against the real installed 5.8.3 source
  — every engine API it calls is cited — but **a citation is not a compile.**
  `UNVERIFIED: that GNThreatAnimHysteresisTests.cpp compiles.`
- **Did not inspect `BP_Threat.uasset`.** Phase A. → B1.
- **Could not attribute `runH_pie_park.log:3324`.** §2.5, 1 line in 24,831, does not gate
  the fix. → B5.
- **Did not commit.** WAVE_BRIEF §9.
- **Did not touch another lane's files.** `git status --porcelain` showed
  `Content/GrandpaNight/Maps/L_HomeDawn.umap` and `Source/GrandpaNight/GNMenuSystem.cpp`
  already modified by others before I started; I left both alone.

## 8. THE SHORT VERSION

`GNThreat.cpp:1421` compares **`WanderMovingSeconds`** — the accumulator that grows
*while he is moving* — against **`WanderIdleAnimDelay`**, the delay for being *idle*. So
the moment continuous patrol pushes that counter past 1.2 s, both branch tests become
constants in opposite directions, `bShouldPatrol` collapses to `!bWasPatrolling`, the
`!=` guard at `:1424` is unconditionally true, and the gate re-selects the animation on
**every frame at 75 fps** — 24,831 times a night instead of ~46. Because every
`PlayAnimation` rewinds `CurrentTime` to 0
(`FAnimSingleNodeInstanceProxy::SetAnimationAsset`, `AnimSingleNodeInstanceProxy.cpp:217`),
his legs never advance past **~1% of the 1.30 s walk cycle**.

`WanderIdleSeconds` is the variable that was supposed to be read at `:1421`. It is written
at `:1405` and `:1411` and **read nowhere in the codebase**. That is the whole bug, and
the fix is that one identifier. `WanderIdleSeconds` becoming read is also the tell that it
was never dead — the header comment at `GNThreat.h:157-158` describes exactly the design
that never got written, and 100/100 green tests never looked at the mesh.
