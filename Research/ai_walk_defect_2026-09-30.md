# The walk defect: he is not frozen. The freeze was fixed on 2026-09-29 and the fix is in the newest evidence.

**Date:** 2026-09-30 · **Lane:** AI-movement defect analysis · **Owns:** this file
**Read-only everywhere else.** No editor, no `UnrealEditor-Cmd`, no build, no `Source/` edit.

> Every `file:line` and every log line below was opened in **this** session with a command I ran
> here. Nothing is inherited from a brief, from `AGENTS.md`, or from a predecessor's notes. Where a
> claim cannot be checked on this machine it says `UNVERIFIED` and why.

---

## 0. Headline

**He walks. The premise of the brief is stale and internally conflated — it merges the move-request
count from a *fixed* session with the frozen coordinates from a report that has since been deleted.**

Three of the four evidence items in the brief have **zero occurrences in every log on disk**:

| Brief's evidence | Measured, this session |
|---|---|
| `movement 'Falling'` | **0 line hits in all 14 logs** in `Saved\Logs` |
| `Max iterations` (GetSimulationTimeStep) | **0 line hits in all 14 logs** |
| `_staging\nav_patrol_report.txt` | **Not on disk. Not in `HEAD`.** Deleted in commit `426eb69` |
| `move requests = 30` | **True — and it is the count from the session where he MOVES** |
| `pfc_dest` "about 25 distinct" | **17 distinct** over 90 samples |
| `loc` frozen at `(53.2,-106.4,113.3)` | **True, and real — but from the deleted pre-fix report** |

And the 93 cm that the brief treats as a suspension height is **the capsule's half-height, not a
height**. See §3.

---

## 1. Is he still frozen? **No.** Fixed, and measured in the newest PIE-with-threat evidence on disk

### 1.1 The proof: every move request has a different `actor=`

`Saved\Logs\NightWithGrandpa-backup-2026.09.29-16.24.46.log` — 30 `threat move request` lines. The
`actor=(x,y,z)` field differs on **all 30**. First and last of the run:

```
:3303  actor=(-2500,1500,115)  walkable=1 floor_normal_z=1.00 move=Moving partial=0 cause=ok
:3347  actor=(-2080,3120,115)  walkable=1 floor_normal_z=1.00 move=Moving partial=0 cause=ok
:3387  actor=(-4015,1741,115)  walkable=1 floor_normal_z=1.00 move=Moving partial=0 cause=ok
:3413  actor=(-2540,2125,115)  walkable=1 floor_normal_z=1.00 move=Moving partial=0 cause=ok
:3457  actor=(-3665, -223,115) walkable=1 floor_normal_z=1.00 move=Moving partial=0 cause=ok
:4354  actor=(-4112,1885,115)  walkable=1 floor_normal_z=1.00 move=Moving partial=1 cause=ok
```

Span across the session: **x −4149 … −2500 (1 649 cm), y −992 … +3120 (4 112 cm).**

Second, independent session, same signature — `NightWithGrandpa-backup-2026.09.29-15.52.03.log`,
13 move requests, all `walkable=1 floor_normal_z=1.00 move=Moving` (`:3448` … `:3887`).

### 1.2 Cross-check against the authored speed

`GNThreat.h:145` — `float WanderSpeed = 170.0f;`

`NightWithGrandpa-backup-2026.09.29-16.24.46.log:3489` → `:3508`, a `chase start`/`chase end` pair
3.00 s apart:

```
:3489  chase start  … player=(2100,-2100,101) threat=(-2730,1261,115) contact=5884cm
:3508  chase end    … player=(2100,-2100,101) threat=(-2489,1644,115) contact=5923cm
```

`(-2730,1261) → (-2489,1644)` is **452 cm in 3.00 s = 151 cm/s** against an authored 170 cm/s.
That is a character walking, with path curvature accounting for the shortfall. The same pair repeats
at `:3839` → `:3855` (2.00 s, `(-3844,886) → (-3709,1199)`, **326 cm = 163 cm/s**).

### 1.3 What is NOT in the newest evidence

`NightWithGrandpa-backup-2026.09.29-18.52.43.log` — 3 259 lines, `Log file open, 09/29/26
23:48:34` — contains **0** `threat move request` and **0** `LogGNLog` lines. It is an idle editor
session with no PIE. `16.35.12` loaded `L_ParkNight` but ran no PIE either (`:2996` `MAP LOAD`, then
no GNLog).

> **The live `NightWithGrandpa.log` is unreadable while the editor holds it** — `[IO.File]::ReadAllLines`
> returns `The process cannot access the file … because it is being used by another process`, on two
> separate attempts this session. An editor **is** open as I write this. So the live log is
> `UNVERIFIED` here, and every count in this report that covers it is from the read-only rotations
> instead. I did not touch the process.

> **So the newest evidence *with a threat in PIE* is the 16:12–16:18 session in `16.24.46.log`.**
> The two newer logs are not contradicting it — they are silent. Do not read silence as a
> regression, and do not cite the live log for this question: it rotates on every launch, as
> `AGENTS.md` §2.4 already says.

---

## 2. The `bAlwaysCheckFloor` experiment: **tried, measured, reverted, and correctly so**

| Question | Answer, measured this session |
|---|---|
| Is it in the code? | **No.** A grep of all of `GNThreat.cpp` (1 698 lines) for `AlwaysCheckFloor\|SetMovementMode\|SetSimulatePhysics\|SetEnableGravity\|GetGravityZ\|MaxSimulation\|AirControl\|bUseRVOAvoidance\|CustomMovement` returns **2 hits, both inside a comment** — `GNThreat.cpp:605` and `GNThreat.cpp:615`. Zero executable statements. |
| Is it in the logs? | **No.** `bAlwaysCheckFloor` = **0 line hits in all 14 logs**. Expected — a flag does not log — and worth stating so nobody "verifies" the experiment from a log again. |
| What is the evidence it was tried? | `GNThreat.cpp:605-649` — 45 lines of archaeology, and the only surviving record. |
| Why it was reverted | `GNThreat.cpp:618-633`: with the flag set, live PIE read **z = −133 236 cm** then **z = −154 570 cm** four seconds later — 21 333 cm in 4 s, still accelerating, world-bounds never destroying him. Moved to open park on the same mesh the player stood motionless on, he read **z = −1 229 cm at 1 s** and **z = −54 562 cm at 12 s**. |

**The revert was correct, and the reason matters more than the numbers.**

`bAlwaysCheckFloor` forces the floor *check*; it does not make the sweep find a *walkable* surface.
It confirmed the negative — there is no valid floor in that column — so gravity ran unopposed. That is
a **positive proof that the Carousel column had no walkable floor at all**, reached by a route that
cost a fall through the world. `GNThreat.cpp:629-633` states the reasoning and I re-derived it.

> ⚠ **Those z figures are `UNVERIFIED` from this lane.** They have **no surviving log on disk** —
> 0 occurrences in 14 logs. The only evidence is a code comment and
> `Research/threat_patrol_verified_2026-09-29.md:133-144`. That is a real gap in the register, not a
> disagreement: the numbers are almost certainly accurate, but they cannot be re-checked.

---

## 3. What held him at 113.3? **Nothing held him up. That is the whole answer.**

### 3.1 The 93 cm is the capsule's half-height, not a suspension height

`threat_nav_travel` is computed at `GNThreat.cpp:225` + `:232-233`:

```cpp
const FVector ThreatLoc = Threat.GetActorLocation();          // :225  capsule CENTRE
...
const float ThreatTravel = bThreatOnMesh
    ? FVector::Dist(ThreatLoc, ThreatProjected.Location)       // :233  centre → mesh
    : 0.0f;
```

`GetCapsuleComponent()->InitCapsuleSize(44.0f, 96.0f)` at `GNThreat.cpp:582`. A 96 cm half-capsule
**standing on** a mesh at z = 20 has its centre at z = 116 and therefore reads
`threat_nav_travel ≈ 95-96 cm`. The measured arithmetic closes exactly:

| | actor z | mesh z | `threat_nav_travel` | `bottom_vs_mesh` |
|---|---|---|---|---|
| frozen (pre-fix) | 113.3 | 20 | **93 cm** | **−2.7 cm** |
| fixed (post-fix) | 115 | 20 | **95 cm** | **−0.7 … −1.2 cm** |

115 − 93 = 2, and −2.7 − −0.7 = 2.0. **`threat_nav_travel` is an arithmetic restatement of the
half-height and moves with the capsule, not with the ground.** The brief's "z = 113.3 against a mesh
floor of z = 20 — 93.3 cm, the same magnitude as `threat_nav_travel=93cm`" is a coincidence that
*confirms* the metric is measuring the capsule, not a gap. Reading it as a suspension height is what
turns a 1.7 cm difference into a phantom 93 cm problem.

### 3.2 The number that actually discriminates

`bottom_vs_mesh` and `floor_normal_z` are read at `GNThreat.cpp:456-462` and `:479-484`:

```
frozen : walkable=0  floor_normal_z=-1.00  bottom_vs_mesh=-2.7cm
fixed  : walkable=1  floor_normal_z=+1.00  bottom_vs_mesh=-0.7…-1.2cm
```

`floor_normal_z = -1.00` is a **downward-facing surface — the underside of a platform.**
`UCharacterMovementComponent`'s floor test requires the impact normal to clear `WalkableFloorZ`
(default 0.7); −1.00 fails, so `CurrentFloor.bWalkableFloor` is false and he never leaves
`MOVE_Falling`. **But he also could not fall**, because he was wedged inside the collision of two
buildings. He was pinned by geometry, not held up by anything. The frozen report recovered from git
shows the third field that closes it: `pfc_dest` cycling across **17 distinct projected points**,
i.e. the path-following component was issuing and re-issuing valid goals the whole time and the
actor answered none of them.

### 3.3 There is no custom movement code at all

`GNThreat.cpp` contains **zero** occurrences of `SetMovementMode`, `SetSimulatePhysics`,
`SetEnableGravity`, `GetGravityZ`, `MaxSimulationIterations`, `AirControl`, `bUseRVOAvoidance`,
`CustomMovement` or `SetWorldLocation`. He runs the stock `UCharacterMovementComponent` with exactly
three constructor tweaks:

```
GNThreat.cpp:601   GetCharacterMovement()->MaxWalkSpeed = WanderSpeed;   // 170 cm/s
GNThreat.cpp:602   GetCharacterMovement()->bCanWalkOffLedges = false;
GNThreat.cpp:603   GetCharacterMovement()->JumpZVelocity = 0.0f;
```

Gravity is on. Physics simulation is on. The floor sweep is on. `bCanWalkOffLedges = false` is
consistent with a frozen agent and a walking one alike and is not implicated.

### 3.4 `GetSimulationTimeStep()` / `Max iterations 8`

**0 occurrences in all 14 logs**, so there is nothing in this project to explain.

For the record, generically: that warning is the physics substep solver reporting that it hit its
per-tick iteration cap while resolving contacts for a body whose movement mode is `Falling` — the
solver ran out of budget resolving a contact it could not satisfy. In a project with a character
that, if it occurred, would be worth reading as *"a falling character is jammed against something."*

> **`UNVERIFIED`, and it cannot be verified on this machine.** The engine source tree is absent —
> `E:\UnrealEngine`, `E:\UE_5.8`, `E:\Engine` all return `False`; `NightWithGrandpa.uproject`
> declares `"EngineAssociation": "5.8"`. So the same `UNVERIFIED` caveat `AGENTS.md` §2.4 already
> attaches to engine-source citations applies. **Do not cite an engine file:line for this.** The
> string is not in any log; it has no project referent.

---

## 4. State machine vs. locomotion — the separation, with evidence both ways

### (a) Can he be promoted through the state machine? **Never observed. Anywhere. Ever.**

`SetState` is the single funnel for every transition and logs every entry at `GNThreat.cpp:1014`:

```cpp
UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat state -> %s"), GNThreatStateName(NewState));
```

Measured across all 14 logs — `threat state ->` appears **only ever as `-> Wander`**, and every
instance is `BeginPlay`'s initial call at `GNThreat.cpp:877`. **Zero** `-> Stalk`, `-> Charge`,
`-> Attack`, `-> Retreat` in any log on disk. `chase noise` is also **0** in all 14 logs.

**The promotion code is sound.** `OnPerceptionUpdated` at `GNThreat.cpp:1293-1308` compares
`Stimulus.Strength` against `ChargeHearingThreshold = 0.75` (`GNThreat.h:67`) and
`StalkHearingThreshold = 0.3` (`GNThreat.h:51`); `TransitionCheck` at `:1657-1677` handles
Stalk→Charge; `bChargeOnLoudNoise = true` (`GNThreat.h:76`).

**Why it never fires — geometry, not code.** The only exit from `Wander` is a noise event
(`GNThreat.cpp:1648-1654` does nothing but clear the noise after 16 s). In every recorded session the
**player is stationary in automation**: `player=(2100,-2100,101)` on every single chase line.
Against `HearingRange = 4000.0` (`GNThreat.h:98`), audibility is linear —
`HearingRange × Loudness`, so a walk footstep (0.55) carries **2 200 cm** and a landing (0.90)
**3 600 cm**. The recorded threat-to-player distance is **5 884–6 652 cm**. The player is **2.7× too
far to be heard.** Promotion is currently unreachable *by construction of the harness*, and no change
to the AI will ever produce a green promotion line in these sessions.

### (b) Can he MOVE once promoted? **Yes. Movement is no longer the blocker — that premise is retracted.**

`UpdateMovement` issues `MoveToLocation` for `Wander` at `GNThreat.cpp:1450-1455`, and the
already-hoisted `bMoveIdle` guard (`:1369-1370`, rationale at `:1362-1368`) covers all four moving
states — the comment states explicitly that the Wander guard *"was still live in Stalk and Charge"*
and was hoisted so all four share it. `StalkSpeed = 260.0f` (`GNThreat.h:165`) is applied by
`SetState`'s switch, whose no-op guard is correct: the first call must always run the switch so the
speed lands (`:1000-1006`).

Stalk and Charge therefore issue move requests down the **same path that is measured working** in
§1. There is no separate, untested locomotion path for them.

### (c) ⚠ The false-progress warning — **inverted from the brief**

The brief's warning — *"a green Stalk/Charge would be a false progress signal because he cannot
move"* — **is no longer correct. He moves.** But there is a live false-progress signal of the
**opposite shape**, and this is the part worth taking away:

> **`[GNLog] threat state -> Charge` is not evidence that he closed on the player. It is evidence
> only that a stimulus crossed a threshold.** Promotion and locomotion are independent quantities and
> the log already carries both — on different lines. A session can print a promotion, a
> `result=RequestSuccessful`, `walkable=1`, `move=Moving` **and still have the antagonist walking
> away from the player for six hours.**

**That is not hypothetical — it is what the newest session shows:**

```
16.24.46.log:3489  chase start  threat=(-2730,1261,115)  contact=5884cm
16.24.46.log:3508  chase end    threat=(-2489,1644,115)  contact=5923cm     ← contact INCREASED
16.24.46.log:3839  chase start  threat=(-3844, 886,115)  contact=6652cm
16.24.46.log:3855  chase end    threat=(-3709,1199,115)  contact=6680cm     ← contact INCREASED
```

He moved 452 cm and 326 cm. `contact` went **up** both times, because he patrols around his spawn
anchor at (−2500,1500) while the player is parked 59 m away at (2100,−2100). He is not closing. The
same log even records the beat's own verdict: `outcome=LosesHim` at `:3508` and `:3855`.

**The three claims and the exact line that proves each:**

| Claim | The line that PROVES it | The line that would make it a LIE |
|---|---|---|
| "He was promoted" | `[GNLog] threat state -> Charge` (`GNThreat.cpp:1014`) | — |
| "He closed on the player" | `chase end … contact=NNNNcm` **smaller** than the `chase start` value | `contact` equal **or larger** across the pair — both recorded pairs are this |
| "He is walking" | ≥2 `threat move request` lines with **different** `actor=(x,y,z)`, each `walkable=1 move=Moving` | the same `actor=(x,y,z)` repeated — that is the frozen signature |
| "He is on the ground" | `walkable=1 floor_normal_z=+1.00 bottom_vs_mesh` within a few cm of 0 | `walkable=0` or `floor_normal_z` negative — the pre-fix signature |

---

## 5. Ranked root causes of the **original** freeze (all now fixed), with evidence for and against

### 1. ✅ CONFIRMED AND FIXED — spawn placement under `SM_Carousel` + `SM_Gazebo` at the park origin

- **For:** `walkable=0 floor_normal_z=-1.00 bottom_vs_mesh=-2.7cm` in the frozen record (downward
  surface = platform underside). `GNThreat.cpp:636-639` names both actors and their footprints
  (Carousel ±387 cm, Gazebo ±395 cm, both at the origin, where `BP_Threat_C_0` was hand-placed at
  (0,0,96)). The relocation is present in the newest session —
  `16.24.46.log:3289` `requested=(-2500,1500,115) standing=(-2500,1500,116) … moved=1 rung=0` — and
  `L_ParkNight.umap` is **216 250 B**, the post-relocation size, on disk now. Post-fix signature is
  `walkable=1 floor_normal_z=+1.00` on all 30 requests.
- **Against:** nothing. This is the only candidate with a clean before/after in the same instrument.

### 2. ✅ CONFIRMED AND FIXED — asynchronous Recast bake vs. a single `BeginPlay` attempt

- **For:** `NightWithGrandpa-backup-2026.09.29-15.01.00.log:3312-3351` — ten
  `nav projection FAILED (attempt N/10) … reason=no-polygon-within-max-ladder-extent`, then
  `:3352` `GAVE UP`, and **0 move requests for the entire session**. The retry text confirms the
  4 s / 10-attempt design. Tile build time in the healthy sessions: `16.24.46.log:3217`
  `build time: 13.50s`; `16.35.12.log:3222` `13.32s` — against a 6 s PIE warmup in the failing case.
- **Against:** it cannot explain `floor_normal_z=-1.00`. A late bake produces **no polygon**, never a
  downward-facing one. It is a real and separate defect, but not the stall.

### 3. ⚠️ PARTIALLY REAL, NOT THE CAUSE — navmesh baked above the collision surface

- **For:** documented at `GNThreat.cpp:640-643` — navmesh at z = 20 while `SM_Ground_Park`'s
  **render** top is z = 7.1 and its **collision** top is z = 20. The render-vs-collision gap is real.
- **Against:** a genuine 12.9 cm offset would print `bottom_vs_mesh ≈ +11`. It prints **−0.7 … −1.2 cm**
  in every healthy session — the capsule is 1 cm *into* the mesh, which is correct standing behaviour.
  The navmesh sits on the collision top, which is the surface the capsule actually uses. **Not the
  stall, and not a defect in the healthy case.**

### 4. ❌ NOT SUPPORTED — a capsule that never falls / `Falling` never resolves

- **For:** only the brief's citation — and `movement 'Falling'` has **0 line hits in 14 logs**.
- **Against:** `walkable=0` also has **0 line hits in 14 logs**, so no log anywhere records the state
  the brief describes. And the `bAlwaysCheckFloor` experiment is decisive *against* it: he fell
  **21 333 cm in 4 s and kept accelerating**, which proves gravity was running the whole time. He
  was **blocked**, not weightless.

### 5. ❌ RULED OUT — gravity disabled / a custom movement component

- **For:** nothing.
- **Against:** zero occurrences in source (§3.3). Stock `UCharacterMovementComponent`, three
  constructor tweaks, gravity default.

---

## 6. The decisive experiment — **one**, not a list

**Do not re-run the locomotion probe.** It has been run. `_staging\nav_stall_report.txt` (29.09
15:13, on disk) lifted him 13 cm and returned `x range=2197.6cm y range=992.2cm z range=2.0cm`,
`max distance from start=1581cm`, **`VERDICT moves_after_lift=YES`**. Locomotion is settled; a
teleport/lift probe can only re-measure a closed question.

**Run this instead — the promotion-with-contact-decay test, because it is the one thing that has
never been measured and it is the exact claim a future lane will want to close.**

> Open `L_ParkNight` in PIE for **one uninterrupted session** with the **player placed within 20 m of
> Grandpa's spawn anchor (−2500, 1500)** — the recorded `(2100,−2100)` is 59 m away and 2.7× outside
> the audible radius, which is why promotion has never once fired. Then produce **one** loud noise
> (a sprint, or a 135 cm drop per the fall-trick brief).
>
> **Acceptance is TWO numbers from the SAME run, and both are required:**
>
> 1. **Promotion proven** — `grep "threat state ->"` yields `Stalk` and `Charge`.
> 2. **Approach proven** — a `chase start` / `chase end` pair in which the `contact=` value on the
>    **`chase end`** line is **strictly smaller** than the one on `chase start`.
>
> **A run that prints `threat state -> Charge` while `contact` rises is a FAILURE of criterion 2,
> however green every state line is.**

**Why this is the decisive one.** Every prior promotion attempt is unfalsifiable: the player is out
of earshot, so a null result cannot distinguish "the AI never promoted" from "the AI had nothing to
hear." Moving the player inside `HearingRange × 0.55` converts an unreachable measurement into a
decisive one, and it costs one PIE session and no code.

---

## 7. A live defect this lane found, in the same subsystem

**The `GAVE UP` branch is both a false negative and a false statement, and it can still freeze the
night.** Both halves are in one file, about 3 min 42 s apart, for the same actor —
`NightWithGrandpa-backup-2026.09.29-15.52.03.log`:

```
:3326  Error: threat nav projection GAVE UP after 10 attempts over 40.0s. This is a real level
              fault, not a slow bake: … He will stand still for the rest of the night.
:3436  threat nav projection threat='BP_Threat_C_0' requested=(-2500,1500,115)
              projected=(-2500,1500,20) standing=(-2500,1500,116) … moved=1 rung=0
:3448  … then 13 move requests, all walkable=1
```

The Error is **wrong twice**: the bake did land, and he did not stand still. And the 40 s budget is
*not* the whole story — the tile build is 13.5 s, so something else re-armed the probe after the give-up
(most likely a level reload or a re-possession). Whatever the mechanism, the log refutes the message.

**The residual freeze path, and why it is dangerous:** because the retry gives up **permanently**, any
session with a slow bake emits `GAVE UP` and then produces **zero move requests for the rest of the
night** — the `15.01.00` shape (10 FAILED, 1 GAVE UP, 0 move requests). And that failure is *invisible
to every instrument this project owns*: **no `threat move request` line means the diagnostic at
`GNThreat.cpp:486-490` never runs, so there is no `walkable=0`, no `floor_normal_z`, no
`bottom_vs_mesh`.** A frozen antagonist from this path looks nothing like the freeze the brief
describes — it looks like silence.

### The fix, specified precisely enough to write. **Not written, per instructions.**

- **Retry budget —** `GNThreat.cpp`, the constants behind the `GAVE UP` string (log text at the site
  emitting `15.52.03.log:3286-3326`; 10 attempts × 4.0 s = 40 s). Either (a) make the re-probe
  **indefinite for the life of the level**, keyed off a successful
  `ProjectPointToNavigation` rather than a fixed attempt cap, or (b) at minimum **re-probe once on
  every `SetState` entry** (`:998`) so a late bake cannot freeze the night. A cap is only defensible
  if the give-up is recoverable.
- **`GAVE UP` message and severity —** same site. It should state *"the bake has not landed yet; he
  will not move until it does"*, and it should log at **`Warning`**, not `Error`: it is a transient
  condition with a **measured self-recovery 3 min 42 s later in the same log**. A red line for a
  condition that resolves itself is exactly how a real level fault gets lost in the noise.
- **No movement-flag change. `bAlwaysCheckFloor` must stay out** — §2. Forcing the floor check made
  this strictly worse and is a second, louder defect.
- **Do not "fix" the 12.9 cm navmesh/collision offset** — §5 candidate 3. The measured healthy
  state is `bottom_vs_mesh = −0.7 … −1.2 cm`, which is correct.

---

## 8. Interaction with the other open threads

- **Navmesh agent 44/192, baked — closed, and not implicated.** Re-measured on
  `Config\DefaultEngine.ini` this session, every line opened: **`:814`** `bForceRebuildOnLoad=True` ·
  **`:816`** `[/Script/NavigationSystem.NavigationSystemV1]` · **`:861`** `!SupportedAgents=ClearArray` ·
  **`:862`** `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=192.000000 …)` · file is 864 lines.
  ⛔ **`:766`** is `[/Script/NavigationSystem.RecastNavMesh]` and **`:767-768`** carry a *second*
  `AgentRadius=44` / `AgentHeight=192` — the **wrong** place, exactly as the file's own comment at
  `:762` warns. Cite `:816`/`:861-862`, never `:767-768`.
  Bake receipt `16.24.46.log:3024` `RebuildAll building NavData: Name Default class … agent radius
  44.0`. It played no part in the freeze: the freeze was a **floor-normal** fault, and the healthy and
  frozen sessions ran the *same* 44 cm agent.

- **`L_TowerNight` / `L_HomeDawn` bake no navmesh — `UNVERIFIED` from this lane, and I can narrow
  it.** A byte-scan of all four umaps shows **every one contains both a `NavMeshBoundsVolume` and a
  `RecastNavMesh` reference** (`L_TowerNight` 156 333 B, `L_HomeDawn` 145 245 B,
  `L_FactoryNight` 263 119 B, `L_ParkNight` 216 250 B). So the volumes **exist**; what is unverified
  is whether they *bake* anything. **`MAP LOAD FILE` across all 14 logs: Park in 8 sessions;
  Tower / Home / Factory only in three early sessions (14.28, 14.30, 15.01–15.07) that predate the
  nav diagnostic entirely.** No log on disk has ever loaded Tower or Home in PIE *with a threat*.
  The thing to check is the volume's **extents**, not its existence. I did not inherit
  `Research/home_navmesh_bake_failure_2026-09-29.md`'s numbers.

- **`both-on-navmesh-but-no-path` — confirmed phantom, and I widened the sweep.** **0 line hits
  across 211 `.log` files** in `Saved\Logs` and `_staging`, recursive. Instrument proven in the same
  run with the identical `[System.IO.File]::ReadAllLines` + `.Contains` method: `cause=ok` = **30
  line hits** in `16.24.46.log`. The healthy string is **`cause=ok`**. Nothing may be diagnosed from
  the phantom string.

- **⚠ Documentation integrity — a live hazard, not a nitpick.** `AGENTS.md` §2.4 and
  `Research/known-false-claims.md` both cite `_staging\nav_patrol_report.txt` as the freeze
  evidence. **That file is not on disk and not in `HEAD`; it was deleted in `426eb69`** ("Wave 17: he
  walks") at the very moment the freeze was declared fixed. It survives only in git history at
  `82b6a00` (102 lines, recovered and read for this report). I hit this myself: the brief pointed me at
  a file that does not exist, and the only reason the freeze is documented at all is a dangling git
  object. **Either restore it or mark every citation `SUPERSEDED — see 426eb69`, and strike the
  93 cm / `Falling` / `Max iterations` trio wherever it appears.**

---

## 9. Instrument note — I tripped this project's own trap, and it is worth recording

My first pass over the 14 logs reported `bAlwaysCheckFloor = 1` in two of them. **That was wrong.**
My pattern array had 13 entries and my label array had 12, so the last label silently consumed a
different pattern. `bAlwaysCheckFloor` is **0** in all 14 logs. The corrected, zip-aligned table is
what §0 and §2 use.

I hit it on a completely ordinary PowerShell loop — not on `Select-String -AllMatches`, not on
`Measure-Object -Line`. **The failure mode `AGENTS.md` §2.4 describes (a wrong *pointer*, never a
missing file) is not a `Select-String` bug; it is a general hazard for anyone assembling a count
table, and it survived my first two attempts at this analysis.** Counting line hits with
`[System.IO.File]::ReadAllLines` and printing the labels is not sufficient — the labels must be
*derived* from the same ordered collection as the patterns, or a human has to read both.

---

## 10. Files

| File | Status |
|---|---|
| `Research/ai_walk_defect_2026-09-30.md` | **created** (this file) |
| all `Source/GrandpaNight/**` | **read-only, untouched** |
| `Saved\Logs\*.log`, `_staging\*.txt` | read-only |
| `Config\*.ini`, `Content\**\*.umap` | read-only (byte-scan only) |
| `_staging\nav_patrol_report.txt` | **NOT restored** — read out of `82b6a00` for this report; restoring it is another lane's call, see §8 |

No editor, no `UnrealEditor-Cmd`, no build, no `Source/` edit this wave.
