# Park fall — diagnostic specification

**Lane W13-2 · read-only · 2026-10-06 · one file, no source/level/config edits.**
Every `file:LINE` below was produced by a command run in this session. Nothing is inherited
from a brief, a predecessor's note, or another document. Anything I could not establish is
marked `UNVERIFIED` and is written as a question, not a finding.

---

## 0. The headline, because it changes the shape of the job

**The 04-10 park fall has never been observed on a build that has the floor guard.** The guard
post-dates every park fall log by three hours. So "the floor guard is not stopping it" is not
a hypothesis this session can test from the logs — it is a claim about a binary that was
already replaced.

| Evidence | mtime | Source |
|---|---|---|
| `pie_L_ParkNight_195118.log` (3 fall lines) | 2026-10-04 **20:04:39** | `Get-Item` |
| `pie_L_TowerNight_205717.log` (2 fall lines) | 2026-10-04 **21:09:21** | `Get-Item` |
| `pie_L_ParkNight_204938.log` (3 fall lines) | 2026-10-04 **20:56:23** | `Get-Item` |
| `pie_L_ParkNight_223254.log` (3 fall lines) | 2026-10-04 **22:39:30** | `Get-Item` |
| **`GNVerbDriver.cpp` written** | 2026-10-05 **01:33:26** | `Get-Item` |
| **`Tests/GNVerbDriverFallGuardTests.cpp` written** | 2026-10-05 **01:36:03** | `Get-Item` |
| `pie_L_HomeDawn_212753.log` — **guard trips, healthily** | 2026-10-05 **16:28:55** | log line |
| `testrun_w10_nullrhi.log` — 9 `FINISHED` lines **with** `floor_guard_trips=` | 2026-10-06 08:30:16 | `Get-Item` |

Three independent confirmations, all measured this session:

**(a) The terminal receipt has two shapes and the falling logs have the old one.**
`AGNVerbDriver::GetFinishedLogLine()` (`GNVerbDriver.cpp:1401-1431`) appends a second
`FString::Printf` at `:1424-1428` carrying `floor_z= floor_margin= floor_probe_armed=
floor_probe_blocks= floor_guard_trips= movement_suppressed=`.

| Log | `verbdriver FINISHED` line-hits | of which carry `floor_guard_trips=` |
|---|---|---|
| `pie_L_ParkNight_195118.log` | 2 | **0** |
| `pie_L_ParkNight_204938.log` | 2 | **0** |
| `pie_L_ParkNight_223254.log` | 2 | **0** |
| `pie_L_TowerNight_205717.log` | 2 | **0** |
| `testrun_w10_nullrhi.log` | 9 | **9** |

The real terminal line in the falling park night is
`pie_L_ParkNight_223254.log:3476`:

```
LogGNLog: Display: [GNLog] verbdriver FINISHED beats_applied=9 beats_rejected=0 movement_hold_ticks=1900 t_script=124.00 night_s=360.0
```

Six tokens. The current code emits eleven. **That binary did not have `EnforceFloorGuard`.**

**(b) The guard's own three log lines are absent from every falling log, and present where
the guard exists.** Line-hits, counted with `[System.IO.File]::ReadAllLines`:

| File | `PAWN_BELOW_FLOOR` | `floor datum latched` | `movement SUPPRESSED` |
|---|---|---|---|
| `pie_L_ParkNight_195118.log` | **0** | **0** | **0** |
| `pie_L_ParkNight_204938.log` | **0** | **0** | **0** |
| `pie_L_ParkNight_223254.log` | **0** | **0** | **0** |
| `H_runH_allgn.log` (the good 360 s night) | **0** | **0** | **0** |
| `pie_L_HomeDawn_212753.log` | **1** | `UNVERIFIED` | `UNVERIFIED` |

⛔ Note the instrument trap in row 5. In `testrun_w10_nullrhi.log` the *same* trip appears twice —
`:5694` as `LogGNLog: Verbose:` and `:5703` as `LogAutomationController:` — because the
automation framework re-emits captured output. **A naive count says the guard tripped twice.
It tripped once.** Any lane counting guard trips must de-duplicate on the engine frame index,
not on the line.

**(c) The guard works, on a real night, on a different level.**
`pie_L_HomeDawn_212753.log:3406`:

```
LogGNLog: Error: [GNLog] verbdriver PAWN_BELOW_FLOOR trips=1 phase=advance-entry verb=walk
beat=4 label=walk-stalk t_script=22.74 loc=(1026.8,1437.7,176.5) rot=(pitch=0.00,yaw=66.82,
roll=-0.00) vel=(94.5,220.6,-501.8) falling=1 floor_z=334.2 margin=150.0 below_by=7.7
restore=(954.8,1269.6,334.2) movement_hold_ticks=139
```

`falling=1`, a real downward velocity, 7.7 cm below a 334.2 datum, and a restore point. That is
the guard doing exactly what `:1347-1372` says it does. **The guard is proven live in PIE. It is
unproven on the park, because no post-05-10 park night exists on disk** (sweep in §2.4).

> ⛔ **So the correct statement is `UNOBSERVED SINCE 2026-10-05`, not "the guard fails".**
> Quoting the park falls as evidence about the current guard is the same defect class as
> quoting a pre-`fb47eef` line number: a real fact attached to the wrong subject.

---

## 1. What falls, and where. The exact lines.

**The falling object is the player pawn. It is not the threat and it is not a prop.**

### 1.1 The eleven primary lines

Detector: `player=\(\s*-?[\d.]+\s*,\s*-?[\d.]+\s*,\s*-\d` over `_staging\*.log` + `_staging\*.txt`.

**`pie_L_ParkNight_195118.log`** (3 588 lines)
```
:3405: [GNLog] chase end beat=CHASE_1_YardSprint outcome=LosesHim elapsed=9.17s of 20.0s
       player=(-7953,4400,-10829) threat=(-2963,2048,115) contact=12255cm threatState=Wander ...
:3428: [GNLog] chase start beat=CHASE_2_TowerClimb trigger=clock-3.00h elapsed=180.0s
       player=(-28282,4400,-437818) threat=(-3743,1472,115) contact=438630cm ...
:3436: [GNLog] chase end beat=CHASE_2_TowerClimb outcome=LosesHim elapsed=2.00s of 26.0s
       player=(-28282,4400,-445819) threat=(-3685,1807,115) contact=446620cm ...
```

**`pie_L_ParkNight_204938.log`** (3 497 lines)
```
:3424: ... chase end beat=CHASE_1_YardSprint outcome=LosesHim elapsed=8.00s of 20.0s
       player=(-6462,4400,-442) threat=(-1180,2626,115) contact=5600cm threatState=Charge ...
:3449: ... chase start beat=CHASE_2_TowerClimb ... player=(-27262,4400,-427591)
       threat=(-2376,3091,115) contact=428432cm ...
:3457: ... chase end beat=CHASE_2_TowerClimb outcome=LosesHim elapsed=2.00s of 26.0s
       player=(-27262,4400,-435591) threat=(-2659,2902,115) contact=436403cm ...
```

**`pie_L_ParkNight_223254.log`** (3 529 lines)
```
:3455: ... chase end beat=CHASE_1_YardSprint outcome=LosesHim elapsed=12.58s of 20.0s
       player=(-8282,4400,-14142) threat=(-4159,4321,115) contact=14842cm threatState=Charge ...
:3481: ... chase start beat=CHASE_2_TowerClimb ... player=(-27251,4400,-427516)
       threat=(-2988,1932,115) contact=428326cm ...
:3490: ... chase end beat=CHASE_2_TowerClimb outcome=LosesHim elapsed=2.01s of 26.0s
       player=(-27251,4400,-435547) threat=(-3120,1700,115) contact=436338cm ...
```

**`pie_L_TowerNight_205717.log`** (3 534 lines) — ⛔ **a different level, a different axis**
```
:3437: ... chase start beat=CHASE_2_TowerClimb ... player=(16388,554,-421330)
       threat=(-1535,-2142,76) contact=421796cm ...
:3445: ... chase end beat=CHASE_2_TowerClimb outcome=LosesHim elapsed=2.00s of 26.0s
       player=(16388,554,-429330) threat=(-1665,-2456,76) contact=429796cm ...
```

### 1.2 Negative control — the threat never falls

`threat=\(\s*-?[\d.]+\s*,\s*-?[\d.]+\s*,\s*-\d` over **every** `.log` and `.txt` under
`Saved\Logs` and `_staging`: **0 line-hits.** The instrument is the same code path that returns
155 hits on the `player=` pattern (§7), so the zero is a result, not a broken tool.

In all eleven lines the threat sits at `z = 115` (park) or `z = 76` (tower) while the pawn is at
`z = -445 819`. **The threat is on his own navmesh and stays on it.**

### 1.3 Which object has a floor guard

**The pawn — but only while a `GNVerbDriver` exists.** The guard is a method on the *driver*,
not on the pawn: `AGNVerbDriver::EnforceFloorGuard(AGNCharacter& Pawn, …)` (`GNVerbDriver.cpp:1178`).
**It is not on `GNCharacter` at all.** ⛔ *Therefore a night played without `gn.night.verbdriver`
has no floor guard whatsoever*, whatever the driver source says.

Measured, same sweep:

| Log | `verbdriver` line-hits | `GNVerbDriver` | pawn z at chase lines |
|---|---|---|---|
| `pie_L_ParkNight_195118.log` | 25 | 1 | negative |
| `pie_L_ParkNight_204938.log` | 25 | 1 | negative |
| `pie_L_ParkNight_223254.log` | 25 | 1 | negative |
| **`H_runH_allgn.log`** (the good 360 s night) | **0** | **0** | **`(-2500,4400,100)`** |

`pie_L_ParkNight_223254.log:33` shows what armed it:

```
commandline="… -ExecCmds=gn.night.autoplay,gn.night.verbdriver -ModelContextProtocolStartServer …"
```

`H_runH_allgn.log` carries `gn.night.autoplay` (3 hits) and **no** `gn.night.verbdriver`. ⛔ **The
fall correlates perfectly with the driver being present, and the good receipt is a night without
it.** That is a correlation across four falling nights and one clean night, which is suggestive
and not proof — the driver is also the only thing that *moves* the pawn, so it is confounded with
"anything that moves the pawn". §3 separates those.

⛔ **A prior lane already wrote this down, in prose, two days ago** — `_staging/msg_ladder.txt:42`:
> *"The verb driver walks the pawn off the map; it never reaches the tower."*

That is correct and it is about the **Tower**, not the park. It has not been extended to the park.

---

## 2. The count: "17 hits across 5 logs" is not what the disk says

I did not inherit the number; I swept for it. Structural detector (§7), `ReadAllLines`,
line-hits, not `.Matches.Count`.

### 2.1 Breakdown

| Classification | Files | Line-hits | Independent? |
|---|---|---|---|
| **A — primary runtime PIE fall** | 4 (`195118`, `204938`, `223254` park; `205717` tower) | **11** | yes |
| **B — derivative quoting files** | 4 | **12** | **no** |
| **C — test-harness replays** | ~30 `testrun_*.log` | ~90 | **no** |
| | | | |
| A+B+C | 8 + ~30 | **~113** | |

**Class B — derivative, each quotes a class-A line:**
- `w4_pie_night.log:107,108,109` — a 129-line filtered excerpt of the `223254` night.
- `night_verbs_195117.txt:100,101,102` — a drive transcript; `:2` names its source
  (`log : E:\GNight\_staging\pie_L_ParkNight_195118.log`) and `:102` is the `-445 819` line.
- `msg_ladder.txt:39` — one line of prose quoting the **tower** log.
- `test_verb_driver_fall.log:49,51,53,94,95` — a prior lane's 395-line analysis note.
  `:94` says so explicitly: `_staging/pie_L_ParkNight_195118.log:3436`.

**Class C — one observation replayed ~30 times.** ⛔ This is the de-duplication that matters most:

```
Tests\GNVerbDriverFallGuardTests.cpp:438
    static const FVector MeasuredOffWorldLocation(-27251.0f, 4400.0f, -427516.0f);
Tests\GNVerbDriverFallGuardTests.cpp:503
    Pawn->SetActorLocation(FVector(-4090.0f, 4400.0f, FloorZ));
Tests\GNVerbDriverFallGuardTests.cpp:477
    const float FloorZ = 101.0f;   // the z a healthy night logged at :3425
```

`(-27251, 4400, -427516)` is **byte-identical** to `pie_L_ParkNight_223254.log:3481`. The test
fixture hard-codes the recorded coordinate and the recorded restore point. ⛔ **Every
`testrun_*.log` `PAWN_BELOW_FLOOR` hit is the fixture replaying one observation, not a fresh
one.** A lane that reported "~30 logs confirm the fall" would be reporting one fall thirty times.

ⓘ The fixture's own citation is **correct** — I checked it, because a wrong pointer is worse
than a wrong number. `pie_L_ParkNight_223254.log:3425` reads:
```
[GNLog] chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.0s
player=(-4090,4400,101) threat=(-950,2441,115) contact=3701cm threatState=Wander expectedState=Charge …
```
`FloorZ = 101` and the restore `-4090` both come from here, at t = 60 s, **before** the fall.

### 2.2 So what is the honest number

⛔ **11 fall lines, in 4 primary PIE logs, on 3 park + 1 tower.** If class B and C are excluded —
and they must be, because they are quotations and replays of those same 11 — that is the finding.

⛔ **"17 hits across 5 logs" is not reproducible from the disk by any classification I could
construct**, and I am not replacing it with a number of my own that is equally unanchored. The
readers who need 17 should be told: 3 park logs × 3 + tower × 2 = 11 primaries; adding
`w4_pie_night.log` (3) gives 14 across 5 logs; adding `night_verbs_195117.txt` (3) gives 17
across 6. ⛔ **No five-file grouping yields 17.** State 11, or state the grouping.

### 2.3 The y pin, explained

⛔ `y = 4400` in all nine park lines is **not** a mystery and **not** a boundary. It is
`PlayerStart_1`'s Y. The chase driver only presses verbs; it never steers, so the pawn walks
straight down its own facing axis with `y` fixed. `+4400` is the accident spawn's Y
(`-2500, 4400, 124`), and `restore=(-4090.0, 4400.0, 101.0)` carries the same Y because
`LastSafeLocation` is refreshed from grounded samples on the same straight line.

⛔ The tower's fall is at `y = 554`, `+x` — the same failure, rotated. **The `y` pin is the spawn,
and the march is a straight line off the mesh edge.**

### 2.4 The "3 logs" framing is wrong too — there are **four**

`pie_L_TowerNight_205717.log` falls at `player=(16388,554,-421330)`. ⛔ Any framing of this
defect as park-specific is already contradicted by a log on disk. The general statement is
**"a driven pawn walks off whatever level's floor ends first"**, and the park just happens to be
the level this lane was pointed at.

---

## 3. Candidate explanations, each with a discriminating measurement

Ordered by what is left to explain. Six are **closed by this session's measurements** — a lane
that spends a PIE run on any of them is spending it twice.

### CLOSED — do not spend a run on these

**C1 · "The threat falls."** ❌ REFUTED. §1.2: 0 line-hits on `threat=(…,−z)` across every log,
same instrument that returns 155 on the pawn pattern. The threat is a navmesh agent at z=115/76.

**C2 · "A prop is falling."** ❌ REFUTED. The only negative-Z actor coordinate in any log is the
`player=` field. `threat=` never is. No prop coordinate is logged at all, so a falling prop would
be **invisible to this evidence** — but it also would not explain a pawn at −445 819 cm.

**C3 · "`AWorldSettings::KillZ` should have caught it."** ❌ REFUTED, from engine source that is
**present on this machine**:
```
Engine\Source\Runtime\Engine\Private\WorldSettings.cpp:116   KillZ = -UE_OLD_HALF_WORLD_MAX1;
Engine\Source\Runtime\Engine\Private\WorldSettings.cpp:99    bEnableWorldBoundsChecks = true;
Engine\Source\Runtime\Engine\Private\Actor.cpp:2300-2349     AActor::CheckStillInWorld()
```
`CheckStillInWorld()` acts only when `GetActorLocation().Z < KillZ` (`Actor.cpp:2326`) or the root
bounds leave ±`HALF_WORLD_MAX` (`Actor.cpp:2336-2338`). ⛔ **The deepest recorded pawn Z is
−445 819 cm; KillZ is ≈ −2 097 152 cm.** The engine's own boundary is ~4.7× further down and can
never see this. Independently: a sweep for `Fell out of the world` and `KillZValue` across every
log returns **0 line-hits.** The engine was never asked to act.

**C4 · "The current floor guard fails on the falling path."** ❌ NOT SUPPORTED as stated — §0. The
falls predate the guard. The guard's arithmetic is also **verified exact** against the recorded
line: `GNVerbDriver.cpp:1298` is `Depth = (FloorZ - FloorMarginCm) - Location.Z`, and
`(101.0 - 150.0) - (-427516.0) = 427467.0`, which is the `below_by=427467.0` in
`testrun_w10_nullrhi.log:5694`. ⛔ **The formula is not the defect.**

**C5 · "`EnforceFloorGuard` is not reached, because it is not on the tick."** ❌ REFUTED —
⚠ and I nearly published this one, so it is worth recording. My first grep found
`EnforceFloorGuard` called only at `:428` (`advance-entry`), `:466` (`advance-exit`) and `:827`
(`beat`), and **never** in `Tick`. That reads exactly like "the guard does not tick". It is false:
`AGNVerbDriver::Tick` at `GNVerbDriver.cpp:121` ends with
`:147  AdvanceScriptTo(ScriptTimeSeconds + FMath::Max(DeltaSeconds, 0.0f), TargetPawn);`
and `AdvanceScriptTo` is what calls the guard at `:428` and `:466`. **It is per-frame.**
⛔ A grep that lists call sites but not the call *chain* will produce this false reading. The only
genuine early-out on the tick path is `Tick:134-145`, which returns while `World->IsPaused()`.

**C6 · "The verb driver's script does not steer, so it walks in a straight line off the mesh."**
✅ **CONFIRMED by the logs, and this is the mechanism.** `pie_L_ParkNight_223254.log:3388`:
```
verbdriver beat=4 verb=walk label=walk-stalk t_script=20.99 t_world=21.01 authored=21.00
hold=1 dur=3.00 state_readback=1 …
```
and `:3433`/`:3434` `verb=sprint label=chase1-sprint` / `verb=walk label=chase1-walk`, both
`hold=1 dur=16.00`. The driver presses verbs for a duration; it holds no position and has no
destination. The pawn walks its facing axis until the ground ends. `:3386` shows the same
`label=crouch-walk` closing at `held_ticks=542`.

### OPEN — these are what the PIE run has to settle

**H1 · The ground mesh's real actor transform and world bounds.**
⛔ **This is measurable right now, from the authored source, and it is the single most useful
number in this document.** Parsed from `_staging\geo\SM_Ground_Park_Geo.obj`, 4 225 vertices
(`ReadAllLines` = 20 875):

| axis | authored min | authored max | span |
|---|---|---|---|
| x | −60.0000 | +60.0000 | 120.0000 |
| y | −60.0000 | +60.0000 | 120.0000 |
| z | −0.151 | +0.071 | 0.222 |

Lattice step is **1.8750 units** (`:9` −58.1250 from `:8` −60.0000), 65×65 = 4 225 ✓.
⛔ **At the settled park frame (authored in metres, actor scale 100) that is a half-extent of
6 000 cm and a 187.5 cm lattice cell.** ⚠ The brief's framing put the lattice at "a 100 cm
tile"; **the authored mesh says 187.5 cm.** Measured value wins; flag it if it matters.

⛔ **And every single fall X is just past −6 000:** −6 462 · −7 953 · −8 282 · −27 251 ·
−27 262 · −28 282. **The brief's "≈6 000 cm half-extent" triangulation is confirmed from the
authored mesh, not inferred from the fall.** The brief said "do not re-derive"; this is a
confirmation, and it is now sourced.

> **Discriminating measurement (one call, read-only):** for the actor whose mesh is
> `SM_Ground_Park_Geo`, print `get_actor_transform()` — **location, rotation and scale as a
> complete tuple**, because `set_actor_transform` treats omitted fields as identity — and
> `mesh.get_bounds()`. Pass-through: world-space X/Y extent must be **11 856–12 000 cm** for the
> ±5 928 navmesh island to be legitimate, and **2 400 cm** if the scale is 20 rather than 100.
> ⛔ Also read `SM_Ground60.obj` (±30 000 → ±3 000 cm at scale 100): **if either of those two
> meshes is the one actually under the pawn, the whole ±6 000 story is wrong** and the fall has
> a different cause. This is a two-call falsification of the leading hypothesis and it costs
> seconds.

**H2 · The authored mesh top does not match the measured floor. ⛔ This is a new, unreported
discrepancy.**
The authored z range is −0.151 … **+0.071** units. At scale 100 that is **−15.1 … +7.1 cm**.
But the level's own running log measures the walkable floor far higher:
```
pie_L_ParkNight_223254.log:3422
  … nav_mesh=(-988,1971,20) walkable=1 floor_impact_z=16.7 floor_normal_z=1.00
  capsule_bottom_z=18.8 bottom_vs_mesh=-1.2cm
nav_island_report.txt:36
  island 0 n=441 x=[-5928,5928] y=[-5928,5928] z=[20,20]
```
⛔ **Measured floor 17–20 cm; the authored mesh's own maximum is 7.1 cm. A 10–13 cm gap.**
It reconciles *if* the actor sits at Z ≈ +13, and it does **not** reconcile at all if the actor
is at Z = 0. ⛔ **Nobody has measured this actor's Z, and every floor number in this project
depends on it.**
> **Discriminating measurement:** the same `get_actor_transform()` call as H1, and specifically
> `location.z`. Then one `line_trace_single` straight down from (−4 000, 4 400, 200) —
> ⛔ **but see §7: that instrument returns `null` 0/5 in this park and is NOT evidence.** Use
> `nav.project_point_to_navigation` with an **explicit non-zero `query_extent`** and read
> `nav_mesh.z` instead.

**H3 · A hole or seam between the ground and an apron.**
`SM_Ground_Park_Geo` is one continuous 65×65 lattice with no interior gap in the authored
vertices (min/max computed over all 4 225). ⛔ So the *authored mesh* has no hole. What is
`UNVERIFIED` is whether the level has a **second** ground/apron actor overlapping it, and
whether collision diverges from the render mesh.
> **Discriminating measurement:** a full actor census of `L_ParkNight` — every actor with its
> **own name enumerated**, not a `find_actors(name=…)` filter, which matches on **LABEL** and has
> previously reported "PlayerStart count 0" for a level that has two. Any actor whose mesh is a
> ground/apron/plane candidate gets `mesh.get_bounds()` in world space. Then sample the navmesh
> on a **radial ring** at 5 400 / 5 700 / 5 900 cm from the origin in all four directions. A
> coverage hole shows up as a non-monotonic `on-mesh` drop while the radius *increases*.

**H4 · The wall ring is decorative where it matters.** ✅ **STRONGLY SUPPORTED.**
`GameplayParkTests.cpp:37-39` states the authored plan:
```
//   Walled inner rect  X[-1760..1760] Y[-1110..1460]
//       _staging/build/art_pass_park_v2_plan.txt:115
//       ("walled park inner rect  X[-1760..1760] Y[-1110..1460] cm")
```
⛔ **That is a 3 520 × 2 570 cm rect sitting entirely inside a ±6 000 cm ground.** The wall ring
is an inner courtyard wall, ~4× smaller than the floor on each axis. ⛔ **It cannot be the world
boundary, and nothing at −6 000 stops anything.**

And the arithmetic the brief supplies is confirmed from the test file's own constants:
`ThreatSpawnX/Y = −2500/1500` (`:156-157`), `PlayerStartX/Y = 2100/−2100` (`:160-161`).

| | inside the walled rect? |
|---|---|
| `PlayerStart_0` (2100, −2100) | **yes** — inside X[−1760..1760] and Y[−1110..1460] |
| `ThreatSpawn` (−2500, 1500) | x outside by 740; y inside |
| `PlayerStart_1` (−2500, 4400) | **no** — 740 west **and 2 940 north** |

> **Discriminating measurement:** read the **world bounds of `SM_ParkWall`** (21 200 B asset) and
> compare against `X[−1760..1760] Y[−1110..1460]`. If the wall's world extent is the inner rect
> and its collision is `QueryOnly` or otherwise non-blocking, H4 is confirmed and §5's boundary
> options collapse to "there is currently no blocking geometry at all at x = −6 000".
> ⛔ Check `collision_enabled`, `collision_profile_name` and `can_character_step_up` **on the
> component**, not the actor.

**H5 · The guard's threshold, and whether its tick was reached on the park.** `UNVERIFIED` —
this is what the §4 probe exists for. What is known:
- The guard **is** on the tick path (C5) and **does** work in real PIE on Home (§0c).
- The guard has no per-frame counter. Read-only getters that exist:
  `GetFloorZ()` `GNVerbDriver.h:639` · `HasFloorDatum()` `:642` · `GetFloorMarginCm()` `:697` ·
  `GetFloorGuardTripCount()` `:709` · `GetFloorProbeBlockCount()` `:714` ·
  `GetFloorGuardTripLine()` `:730` · `GetLastSafePawnLocation()` `:734` ·
  `GetMovementHoldTicks()` `:615`.
- ⛔ **There is no getter for "how many times `EnforceFloorGuard` was entered."** To answer
  "was the tick reached" the probe needs one counter added — see §4.3. That is a `Source/**`
  edit and **this lane owns no source file**; it is specified, not made.

**H6 · The restore point is itself outside the walls.**
`restore=(-4090.0, 4400.0, 101.0)` — and `−4 090, 4 400` is **2 330 cm further west and the same
2 940 north** as the accident spawn. ⛔ **The guard's rescue point is on the apron, outside the
walled rect.** So even when the guard fires correctly, it returns the pawn to a position from
which the same straight-line walk resumes. ⛔ **A working guard and a fixed fall are compatible:
the guard restores, then the driver walks it off again.** This is a *product* question, not a bug,
and it is the strongest argument that §5's answer is not "rely on the guard".

**H7 · An unclamped ring between the navmesh edge and the mesh edge.**
`nav_island_report.txt:36`: the island is `x=[-5928,5928] y=[-5928,5928]`. The mesh is ±6 000.
⛔ **72 cm of walkable-looking ground carries no navmesh.** The threat cannot cross it (he is a
navmesh agent). **The pawn is not a navigation agent and has no such constraint.** So there is a
72 cm annulus that looks like floor to the player and is invisible to the AI — and the first fall
X, −6 462, is **434 cm past the navmesh edge and 462 cm past the mesh edge.**
> **Discriminating measurement:** `nav.project_point_to_navigation` at x = −5 900 / −5 950 /
> −6 000 / −6 050 / −6 100 on y = 4 400, **with an explicit non-zero `query_extent`**. Print
> `nav_mesh` for each. The transition point is the true walkable edge, and it is a number the
> boundary decision (§5) turns on directly.

---

## 4. The single decisive PIE probe

**One script. One editor run. One JSON line. It answers H1, H2, H3, H5 and H7 at once.**

### 4.1 The discipline — each clause earned

| Rule | Why, from this project |
|---|---|
| `load_level('/Game/GrandpaNight/Maps/L_ParkNight')` **explicitly** | `Config\DefaultEngine.ini:3` sets `EditorStartupMap` to the park, so the editor boots there regardless. **Load the level anyway.** |
| **Assert the map name THREE independent ways** | `unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()`, the engine's own `LogPlayLevel: … to /Game/…/UEDPIE_0_<Name>` line, and a literal `World->GetMapName()`-equivalent print. All three, in the output. |
| **LOAD ONCE.** No `load_level` inside a slate post-tick callback | `homecol_pie.py:9-14` recorded `EditorServer.cpp:1951 "World Memory Leaks: 1 leaks objects and packages"` from world-swapping inside a tick. It killed the run meant to verify the fix. |
| Never hand-roll `-ExecCmds` | `_staging\run_suite.ps1` carries the quoting. An unquoted filter reaches the engine as `GrandpaNight+N`, matches nothing, prints nothing, and sits there for 60 minutes (§3 trap 5b). |
| **kill → build → relaunch**, via the script | A live `UnrealEditor.exe` holds the Live Coding mutex; UBT then fails in ~1 s with **zero compile errors**. `_staging\rebuild_and_launch.ps1` does it. |
| Count with `[System.IO.File]::ReadAllLines` | §7. |

### 4.2 The query — one pass, six reads

Arm the night exactly as the four falling runs did, so the comparison is like-for-like:
`-ExecCmds="gn.night.autoplay; gn.night.verbdriver"` (note the `;`, note the quotes).

Then, every frame for the first 90 s, record **one row**:

```
frame,
pawn_x, pawn_y, pawn_z,          # pawn->GetActorLocation()
pawn_vel_x, pawn_vel_z,          # pawn->GetVelocity()      NOT Movement->Velocity
pawn_is_falling,                 # Move->IsFalling()
floor_z,                         # driver->GetFloorZ()
has_floor_datum,                 # driver->HasFloorDatum()
floor_margin,                    # driver->GetFloorMarginCm()
floor_guard_trips,               # driver->GetFloorGuardTripCount()
floor_probe_blocks,              # driver->GetFloorProbeBlockCount()
last_safe_x, last_safe_z,        # driver->GetLastSafePawnLocation()
movement_hold_ticks,             # driver->GetMovementHoldTicks()
guard_entries                    # <- the ONE new counter, see 4.3
```

**Stop and emit the JSON when any of these fires**, whichever comes first:
- `pawn_z < 0` → **the fall**;
- `pawn_guard_trips` goes 0 → 1 → **the guard fired**;
- `guard_entries` advances while `pawn_z` is unchanged for 10 consecutive frames → **the guard
  ran and chose not to act** (the `:1236-1241 bFalling → return false` path);
- `guard_entries` does **not** advance while `pawn_z` drops → **the tick was not reached.**

Before PIE, in the same run and the same level, take the four static reads: the ground actor's
**complete** transform and `mesh.get_bounds()` (H1), the same for `SM_ParkWall` (H4), and the
five-point `project_point_to_navigation` walk with an **explicit non-zero `query_extent`**
(H7). ⛔ **Not** `line_trace_single`, ⛔ **not** `find_path_to_location_synchronously`,
⛔ **not** `get_can_ever_affect_navigation` (does not exist in 5.8 Python), ⛔ **not**
`get_simple_collision_count` / `get_convex_collision_count` (they contradict each other and the
negative control came back non-empty). §7.

### 4.3 The one addition the probe needs — and who owns it

⛔ **The probe cannot answer "was the guard's tick reached" with what exists today.** Every getter
in §3-H5 is a *state* getter. There is no *call* counter.

Minimum viable addition, for whoever owns `GNVerbDriver.cpp` — **not this lane**:

```cpp
// GNVerbDriver.h, public:
int32 GetFloorGuardEntryCount() const { return FloorGuardEntryCount; }
// GNVerbDriver.cpp, in EnforceFloorGuard, first statement:
++FloorGuardEntryCount;
// GNVerbDriver.h, private, beside FloorGuardTrips at :972:
int32 FloorGuardEntryCount = 0;
```

Also append it to `GetFinishedLogLine()` (`:1418-1430`) so the harness receipt carries it — the
same reasoning the file already gives at `:1408-1417` for `floor_guard_trips`.

⛔ **⛔ And the new counter MUST be de-duplicated against the automation re-emit.** As §0(b)
showed, one guard trip is two log lines (`LogGNLog: Verbose:` and `LogAutomationController:`).
A lane that counts lines will report double.

### 4.4 The reading table

| `guard_entries` | `pawn_z` | Reading |
|---|---|---|
| advancing | dropping | **C5 holds; the guard is on the path and is failing to act.** Go to §3-H5's threshold: is `floor_z` sane for the park? |
| advancing | flat, below `floor_z − margin` | the `:1236-1241` `bFalling` early-out is swallowing it. **The guard returns `false` for exactly the case it exists to catch.** |
| **not advancing** | dropping | **the tick was not reached** — the driver's actor tick is off, or the driver is not ticking at all. |
| advancing | trips 0→1 | **the guard works.** The fall is then a *design* problem (§3-H6), not a defect. |

---

## 5. The boundary decision — the trade, not the pick

⛔ **I am not choosing.** Three options, what each costs, what each breaks, and the constraint
that decides it. The engine lane and the owner decide.

### The number the trade turns on

| Quantity | Value | Source |
|---|---|---|
| Authored ground half-extent | **6 000 cm** (±60 units × scale 100) | `SM_Ground_Park_Geo.obj`, parsed |
| **Navmesh island edge** | **5 928 cm** | `nav_island_report.txt:36` |
| Mesh edge minus navmesh edge | **72 cm** | derived |
| Wall ring (inner rect) | X ±1 760, Y −1 110…+1 460 | `GameplayParkTests.cpp:37-39` |
| Engine `KillZ` | ≈ **−2 097 152 cm** | `WorldSettings.cpp:116` |
| Engine horizontal bound | ±`HALF_WORLD_MAX` | `Actor.cpp:2336-2338` |

⛔ **Everything above is either measured or derived from measured values. The park has no
blocking geometry at its own edge, and the engine's boundary is 2.1 km below the floor.**

### Option A — extend the ground

- **Cost:** re-author `SM_Ground_Park_Geo` (or add an apron ring), re-import, re-place, and
  **re-bake the navmesh**. The `bForceRebuildOnLoad=True` at `Config\DefaultEngine.ini:869`
  makes the bake automatic, which means it is also automatic and **unreviewed**.
- **Breaks:** **every navmesh number.** The island is *defined* by the mesh; growing the mesh
  grows the island past 441 samples and changes the ±5 928 edge that H7's measurement turns on.
- **Receipts to re-take:** `ISLANDS=1`, `441/441`, `840/840`, `z=[20,20]`, the `RADIAL` ladder to
  6 000 cm, `agent_radius=44.0` — i.e. all of `_staging\nav_island_report.txt`, in both the editor
  and PIE worlds, plus the 360 s night and the framing receipt.
- **Also:** ⚠ it does **not** fix anything for the Tower, which falls at `(16388, 554)`. §2.4.

### Option B — add an uncrossable boundary

- **Cost:** one blocking actor, or a clamp in `GNCharacter`. If it is geometry, it must be
  authored in the park's metre frame at scale 100 (§2.2 of `AGENTS.md`) or it will be the
  scale defect the project already has a written history of.
- **Breaks:** depends entirely on **where** it goes — see the deciding constraint.
- **Cheapest variant:** ⛔ **set `WorldSettings.KillZ`** to a park-appropriate value (say −2 000 cm,
  well below the deepest legitimate geometry and well above the floor at +20). **This is a
  config value the engine already has a code path for** — `CheckStillInWorld()` → `FellOutOfWorld`
  (`Actor.cpp:2326-2331`). It needs **no new geometry, no navmesh change, no re-bake**, and it
  converts a 4.2 km fall into a bounded event. ⛔ **It kills the pawn, though** — it is a death,
  not a wall — so it is a *design* choice, and it must not fire during a legitimate drop (the
  park's stairwell is the documented case).
- **The floor guard is not this option.** It is a *clamp*, it lives on the **driver** not the
  pawn (§1.3), and §3-H6 shows it returns the pawn to the apron it just walked off.

### Option C — both

- **Cost:** A's full navmesh re-measurement **plus** B's design decision. Most expensive, and it
  is the only option that also addresses the Tower.

### ⛔ The constraint that decides it

> **Does the change touch the ±5 928 cm navmesh island?**
>
> - A boundary placed **at the mesh edge (±6 000)** leaves the island untouched → the navmesh
>   receipt **survives**.
> - A boundary placed **at the navmesh edge (±5 928)** sits exactly on the island boundary and
>   will erode or split it → `ISLANDS=1` and `441/441` **both die**.
> - Extending the ground (A) necessarily moves the island edge → **they die too**.
>
> ⛔ **And the navmesh receipt is *already* stale, independently of any of this.**
> `nav_island_report.txt` is dated **2026-09-29 13:46:41**; `L_ParkNight.umap` was written
> **2026-10-01 08:15:18**. ⛔ **The receipt predates the shipped level by two days.** So the
> honest statement is not "a boundary will invalidate the navmesh receipt" — it is
> **"the navmesh receipt does not currently describe the shipped level, and whatever is chosen
> must be measured again anyway."**

⛔ **One more constraint that should decide it outright:** `find_path_to_location_synchronously`
links **0/840** in this park (documented in `AGENTS.md` §2.5), which is why `ISLANDS=418` for Home
was an artefact. ⛔ **Whoever re-measures the navmesh must use the 21×21 GRID method from
`nav_island_report.txt:32-36`, not a pathfinder**, or the new receipt will be as wrong as the one
it replaces.

---

## 6. Receipts that go INVALID — the cost, listed

⛔ **Two of these are already invalid. That is a finding, not a consequence of the fix.**

### 6.1 Already invalid, before anyone changes anything

| Receipt | Dated | Shipped `.umap` | Status |
|---|---|---|---|
| `_staging\nav_island_report.txt` — `ISLANDS=1`, `441/441`, `840/840`, `x=[-5928,5928]` | 2026-09-29 13:46:41 | 2026-10-01 **08:15:18** | ❌ **predates the level** |
| `_staging\H_runH_allgn.log` — the 360 s "real pawn" night, `player=(-2500,4400,100)` | 2026-10-01 **07:22:07** | 2026-10-01 **08:15:18** | ❌ **predates the level** (by 53 min) |
| `_staging\w5_framing_verdict.txt` | 2026-10-05 07:14:07 | — | ✅ newer |
| `Research\evidence\pi_parknight_cutscene_2026-10-01.md` (cites `pie_cutscene.log`) | 2026-10-01 15:56:43 | — | ✅ newer |

⛔ **`L_ParkNight.umap` is 666 675 B, mtime 2026-10-01 08:15:18, and `git status --porcelain`
returns empty — it is clean and committed** (`d0fe322`, *"L_ParkNight had NO PlayerStart…"*).
⛔ **The `.umap` has not been touched since before every fall in §1.** The defect is
**reproducible against the level as it ships.** ⚠ The brief's warning about
`_staging/phaseb/v_park.json` recording 603 021 B is correct — that is a different file; do not
inherit either number, re-read the umap.

### 6.2 Invalidated by a boundary or a spawn change

| # | Receipt | What it asserts | Why it dies |
|---|---|---|---|
| 1 | `nav_island_report.txt` | `ISLANDS=1`, `sizes=[441]`, `840/840`, `x=[-5928,5928]`, `z=[20,20]`, `RADIAL …6000cm all on=Y` | island is *defined* by the walkable mesh; any boundary inside or a grown mesh moves it. Already stale — see 6.1. |
| 2 | The 360 s PIE night | a night that resolves end-to-end | ⛔ **measurably**: `CHASE_1` goes `20.00s of 20.0s` (clean) → `12.58 / 9.17 / 8.00s`; `CHASE_2` goes `26.00s of 26.0s` → **`2.01 / 2.00 / 2.00s`**. Measured across `H_runH_allgn.log`, `pie_cutscene.log`, `pie_L_ParkNight_{223254,195118,204938}.log`. |
| 3 | `pi_parknight_cutscene_2026-10-01.md` | `mirrored_events=6`, 4 voice lines, `drift_ms` +0.00…+0.19, dawn + `OnNightSurvived` | taken at **`(-2500,4400,100)` = the accident spawn** (`:13`). Move the spawn, or put a boundary between the spawn and the walk, and the cutscene endpoints / camera framing must be re-shot. |
| 4 | `GameplayParkTests.cpp` | — | ⛔ **`:160-161` hard-codes `PlayerStartX/Y = 2100 / −2100`, and `:45` names `PlayerStart_0`.** The game never uses that marker. ⛔ **A green suite is asserting an anchor that is not the one the pawn spawns at** — `park_census.json:11` records `"PlayerStart": 2`. Every park test that assumes (2100, −2100) is inside the walled rect is asserting about a level the player is not in. |
| 5 | `w5_framing_verdict.txt` | the framing | same trigger as 3. |
| 6 | The framing/camera verdict for all three cutscenes | `GDD.md:225-227` prose framing | spawn or boundary moves the sequencer endpoints. |
| 7 | `_staging\park_census.json` | `"PlayerStart": 2` | 2026-10-01 18:08, and it carries **no transforms** (only that count at `:11`). ⛔ Already insufficient for any of this work. |

⛔ **And one that is *not* invalidated, which is worth saying so nobody re-takes it:** the Tower
receipts are about a *different* fall (§2.4) and will **not** be fixed by a park boundary. Fixing
the park leaves `msg_ladder.txt`'s CHASE_2 problem exactly where it is.

---

## 7. Instrument ledger — what I proved, and what I refused to trust

### Proof run this session (run **before** any zero was reported)

`E:\GNight\Saved\Logs\NightWithGrandpa.log`, 3 253 lines by `ReadAllLines`:

```
PROOF  ReadAllLines (correct) = 3253 lines
       Measure-Object -Line   = 3252 lines   (delta = 1 UNDERCOUNT)
       raw regex Matches      = 0            (the documented broken pattern)
       line-hits /LogNavigationDataBuild/ = 2   <- KNOWN-POSITIVE CONTROL
       line-hits /LogTemp/               = 6   <- KNOWN-POSITIVE CONTROL
       line-hits /LogPlayLevel/          = 0   <- reported as ZERO, control above is non-zero
```

⛔ `/LogPlayLevel/ = 0` is a **true** zero in that file, and I only believe it because the same
instrument returned 2 and 6 on two strings I had confirmed present. **A zero with no control is
not a result.** That is the whole rule.

### Positive controls used for every negative claim in this document

| Claim | Pattern | Control on the same file, same code path |
|---|---|---|
| the threat never falls | `threat=(…,−z)` → **0** | `player=(…,−z)` → **155** |
| no park night has the guard | `PAWN_BELOW_FLOOR` → **0** in 3 park logs | → **1** in `pie_L_HomeDawn_212753.log` |
| the engine never fired KillZ | `Fell out of the world` → **0** | → **9** for `penetrat`, **812** for `BELOW_FLOOR` |
| the falling logs lack the guard counters | `FINISHED` with `floor_guard_trips=` → **0/2** | → **9/9** in `testrun_w10_nullrhi.log` |

### ⛔ Instruments that are NOT evidence here, and must not appear in the engine lane's probe

| Instrument | Measured failure | Use instead |
|---|---|---|
| `line_trace_single` | `null` at **0/5** in this park, whose navmesh measures 441/441 and whose floor is z=20 | `nav.project_point_to_navigation` **with explicit non-zero `query_extent`** |
| `find_path_to_location_synchronously` | links **0/840** where adjacency is documented 840/840 | the 21×21 GRID adjacency method, `nav_island_report.txt:33` |
| `get_can_ever_affect_navigation` | does not exist in 5.8 Python | nothing; infer from the bake |
| `get_simple_collision_count` / `get_convex_collision_count` | **contradict each other**; a mesh built deliberately collision-free reports `convex=1` | if Recast generated a navmesh, the geometry has collision |
| `find_actors(name=…)` | filters on **LABEL**; reported "PlayerStart count 0" for a level with two | full census, every actor's own name enumerated |
| `unreal.StaticMesh.get_bounds()` | no `bounds` via `get_editor_property`; `get_bounds()` returns one `BoxSphereBounds`, not a 2-tuple | unpack the single struct. ⛔ And **never** wrap it in `except: return None` — that turns a crash into a silent "bounds unreadable". |
| a `.umap` byte scan | **UPPER BOUND.** A name table keeps every name ever referenced | this is how `MovieSceneCameraCutTrack` "appeared" in an asset with no camera cut track, and how `AAA_Chain_01..06` read 6 hits with **no `.uasset` on the tree**. ⛔ **This document contains no `.umap` byte scan.** Its ground numbers come from the authored `.obj`. |
| counting `.Matches.Count` | `Select-String -AllMatches` returns an **empty** `.Matches` on a present string | count **line** hits with `ReadAllLines` |
| `Measure-Object -Line` | skips blank lines — **delta 1** on this file, and 32 on another in this project | `ReadAllLines` |
| one log line = one event | ⛔ a single guard trip emitted **two** lines (`LogGNLog: Verbose:` + `LogAutomationController:`) | de-duplicate on the engine frame index |

### ⛔ Engine source IS present. Three lanes were told otherwise and lost time.

```
C:\Users\Ignat\UE5.8\UE_5.8                                   PRESENT
  \Engine\Source\Runtime\Engine\Classes\GameFramework\WorldSettings.h        (1 090 lines)
  \Engine\Source\Runtime\Engine\Private\WorldSettings.cpp                    (1 248 lines)
  \Engine\Source\Runtime\Engine\Private\Actor.cpp                             (7 402 lines)
  \Engine\Source\Runtime\Engine\Private\Components\CharacterMovementComponent.cpp (14 025 lines)
  \Engine\Source\Runtime\Engine\Private\KismetSystemLibrary.cpp
```
⚠ Note the real paths are under `Classes\GameFramework\` and `Private\` — a naive
`Private\Engine\WorldSettings.h` returns `False` and reads as "no source". That is probably how the
"absent" claim survived. `author_cutscenes.py:716` still asserts absence; **it is wrong.**

---

## 8. What I did NOT do

- **No edits** to `Source/**`, `Content/**`, `Config/**`, `_staging/**`, or any existing
  Research file. **One new file written**: this one.
- **No build, no editor, no UBT, no MCP.** Zero editor lanes touched.
- **No root-cause claim.** §0 says the falls predate the guard; it does **not** say why the
  current guard would or would not stop it. That is §4's job and it needs a run.
- **No pick in §5.** The trade and the deciding constraint are stated; the choice is not mine.
- **Did not inherit** "17 hits across 5 logs", "≈6 000 cm", "a 10 m lattice = a 100 cm tile",
  178/178, 184/184, the `d220efd`/`ff6c9c1`/`79c43d0` set, or `_staging/phaseb/v_park.json`'s
  603 021 B. Where a measurement contradicted a brief figure (§3-H1's 187.5 cm lattice), I report
  the measurement and flag it.
- **Did not treat the test fixture as evidence of the fall** — `:438` replays one observation.
- ⛔ **Did not read another lane's in-flight artefacts**, so nothing here depends on them.
  Flagging their existence instead, because they may make §4 cheaper — `git status` at the time
  of writing shows untracked, **possibly incomplete** work from sibling 2026-10-06 lanes:
  `_staging/w13_park_census.json` + `w13_park_census.py` (**a park census — this is exactly §3-H1
  and §3-H3's static read**), `_staging/w13_probe.py`, plus
  `Research/park_play_space_resolution_2026-10-06.md` and
  `Research/playerstart_selection_probe_2026-10-06.md`, whose titles suggest overlap with §3-H6
  and the `GameplayParkTests.cpp:160` anchor. ⛔ **Consume them if and only if they are finished
  and cite their own receipts; do not treat a filename as a measurement.** If the census lands,
  §4's four static reads shrink to the five-point navmesh walk and the 90 s frame trace.

## 9. `UNVERIFIED` register

| # | Item | Needed |
|---|---|---|
| 1 | `SM_Ground_Park_Geo`'s **actor** transform (location, rotation, **scale**) | §4 static read — H1 |
| 2 | The 10–13 cm gap between the authored mesh top (+7.1 cm) and the measured floor (17–20 cm) | same read, `location.z` — H2 |
| 3 | Whether `SM_Ground60` / `SM_ParkGround` is the mesh actually underfoot | H1 falsification |
| 4 | Whether a second ground/apron actor overlaps | H3 census |
| 5 | The exact radial walkable edge (between 5 900 and 6 100 cm) | H7 |
| 6 | `SM_ParkWall`'s world bounds and whether its collision blocks a `Character` | H4 |
| 7 | Whether `EnforceFloorGuard`'s entry count rises while the pawn falls | §4.3 — **needs one source counter** |
| 8 | Whether the guard restores-then-re-walks on the park | §4.4, H6 |
| 9 | Whether the Tower's `(16388, 554)` fall has its own cause | separate lane |

---

### One-paragraph summary for the next lane

The player pawn — not the threat, not a prop — walks off the end of the park's ground mesh,
which is authored at **±6 000 cm** (`SM_Ground_Park_Geo.obj`, ±60 units × scale 100) while the
walled inner rect is only X ±1 760 / Y −1 110…+1 460, so **nothing blocks the walk** and the
engine's `KillZ` at ≈ −2 097 152 cm is 4.7× below the deepest recorded fall. **But every one of
those four fall logs predates the floor guard by ~3 hours**, carries the six-token `FINISHED`
line instead of the current eleven, and contains zero `PAWN_BELOW_FLOOR` lines — while the same
guard trips correctly on Home on 05-10 and its arithmetic is exact against the recorded
`below_by=427467.0`. So the correct status is **`UNOBSERVED SINCE 2026-10-05`**, not "the guard
fails", and the ~30 `testrun_*` hits are `GNVerbDriverFallGuardTests.cpp:438` replaying one
recorded coordinate rather than 30 observations. **Run §4 once.** It settles H1/H2/H3/H5/H7
together, and the boundary trade in §5 turns on one number: whether the change touches the
**±5 928 cm navmesh island** — a receipt that **already predates the shipped `.umap` by two
days** and must be re-measured with the GRID method regardless, because
`find_path_to_location_synchronously` links 0/840 in this park.