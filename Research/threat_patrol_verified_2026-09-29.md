# Grandpa moves. Measured, 2026-09-29.

For the first time in this project's history, `contact=` changes between a
`chase start` and its `chase end`, across a live PIE session, on the shipped
level, with no diagnostic script and no teleport.

## The acceptance criterion, and why it is the only one that counts

Everything else can be green while he stands still. A build can print a
successful move request, a valid path, both endpoints on-mesh, and still not move
a centimetre — which is exactly what happened for a year. So the bar set before
starting was:

> two `chase start` / `chase end` pairs whose `threat=(x,y,z)` differ from each
> other, with a correspondingly different `contact=NNNNcm`.

## The proof

Same session, both lines from `Saved\Logs\NightWithGrandpa.log`:

```
[GNLog] chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.0s
       player=(2100,-2100,101) threat=(-21,-184,113) contact=2858cm
       threatState=Wander expectedState=Charge

[GNLog] chase end beat=CHASE_1_YardSprint outcome=LosesHim elapsed=13.67s of 20.0s
       player=(2100,-2100,101) threat=(-2151,1217,115) contact=5392cm
       threatState=Wander outOfContact=3.00s
```

`contact` went **2858 cm → 5392 cm**. He moved ~2,534 cm and then lost the player,
which is the beat working as designed. `outcome=LosesHim` is a real outcome, not
the `outcome=Timeout threatState=Wander` pair every prior session produced.

## What the new diagnostic reports across a full patrol

Eleven move requests in one session, on the real level, no intervention:

```
actor=(-2500,1500,115)  walkable=1  bottom_vs_mesh=-0.7cm  floor_normal_z=1.00
actor=(-1936,45,115)     walkable=1  bottom_vs_mesh=-0.7cm  floor_normal_z=1.00
actor=(-1593,2831,115)   walkable=1  bottom_vs_mesh=-1.2cm  floor_normal_z=1.00
actor=(-3198,-57,115)    walkable=1  bottom_vs_mesh=-0.7cm  floor_normal_z=1.00
actor=(-2683,2547,115)   walkable=1  bottom_vs_mesh=-0.7cm  floor_normal_z=1.00
actor=(-998,1620,115)    walkable=1  bottom_vs_mesh=-1.0cm  floor_normal_z=1.00
actor=(-2205,2239,115)   walkable=1  bottom_vs_mesh=-0.7cm  floor_normal_z=1.00
actor=(-2935,1377,115)   walkable=1  bottom_vs_mesh=-0.7cm  floor_normal_z=1.00
actor=(-1918,1870,115)   walkable=1  bottom_vs_mesh=-0.7cm  floor_normal_z=1.00
actor=(-1975,1366,115)   walkable=1  bottom_vs_mesh=-0.7cm  floor_normal_z=1.00
actor=(-1467,1617,115)   walkable=1  bottom_vs_mesh=-0.7cm  floor_normal_z=1.00
```

Z is constant at 115 across a path spanning x −3198…−998 and y −57…2831 — he is
walking, not falling and not sliding. `movement 'Falling'` count for the whole
session: **0**.

Compare to the broken case, same instrument, earlier the same day:

```
actor=(53,-106,113)  walkable=0  bottom_vs_mesh=-2.7cm  floor_normal_z=-1.00
```

`walkable` 0 → 1, `floor_normal_z` −1.00 → 1.00. Those two fields are the whole
difference between standing under a carousel and walking across a park.

## There were TWO defects, and fixing either one alone changes nothing

Both were present simultaneously and both had to be fixed. Either alone still
leaves him inert.

### Defect 1 — he spawned underneath the Carousel and the Gazebo

`BP_Threat_C_0` is hand-placed at the park origin `(0,0,96)`. The park's
Carousel (±387 cm footprint) and Gazebo (±395 cm) are also at the origin.

Column comparison, read from the PIE world through the MCP bridge:

| Column | Actors beneath it |
|---|---|
| Player `(2100,-2100)` | `SM_Ground_Park` only |
| Threat spawn `(53,-106)` | `SM_Gazebo` + `SM_Ground_Park` + `SM_Carousel` |

The player's column has exactly one actor under it. His had three, two of them
buildings — and the capsule sweep found a surface with a **downward** normal
(`floor_normal_z=-1.00`), i.e. the underside of a platform, not the ground.

Fixed by relocating `BP_Threat_C_0` to `(-2500, 1500, 116)` — open park, on the
same kind of column the player stands on — and saving `L_ParkNight.umap`
(174,773 B → 216,250 B). The Z is the ground's collision top (z=20) plus the
96 cm capsule half-height, read from the actor rather than hardcoded.

### Defect 2 — the Recast bake is asynchronous, and one attempt at BeginPlay is not enough

A fresh editor launch with a **6 s** PIE warmup logged:

```
threat nav projection FAILED requested=(0,0,96) rungs=(200,600,1500)cm
  reason=no-polygon-within-max-ladder-extent
```

all three rungs empty, **zero** move requests for the entire session, actor never
left spawn. The same level, same build, same placed actor, with a **25 s** warmup
succeeded — the polygons arrived, just late:

```
RebuildAll building NavData: agent radius 44.0
FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build time: 12.89s
```

**12.89 s of tile work against a 6 s warmup.** The old code treated a failed
projection as a broken `NavMeshBoundsVolume` and gave up for the whole night. It
now retries on a 4 s timer for up to 10 attempts, keeps a weak pointer to the
actor so a teardown cannot dangle, and distinguishes the two cases in the log:

- lands after N attempts → "the bake was simply slower than BeginPlay"
- fails all 10 → `GAVE UP` at Error, naming it as a real level fault

Verified on a deliberately short **4 s** warmup, the exact case that used to
strand him: projection landed on **rung 0** on the first attempt (the bake had
already finished during editor load), and the session produced 11 move requests
with `walkable=1` throughout.

### A bug I introduced inside the retry, caught by its own output

The first version of the retry re-armed its own timer from inside the failure
branch and reset the attempt counter to 1 on every pass. Live output was 20+
identical `attempt 1/10` lines with `GAVE UP` count 0 — an unbounded loop in
which the budget was unreachable, so the "it really is a level fault" branch
could never fire. Fixed by making the counter caller-owned and arming the timer
only if not already active. Worth recording because the symptom looked like a
working retry system: it retried forever and never concluded.

## The regression I introduced and reverted, for the record

`bAlwaysCheckFloor = true` (the real name; the code comment had cited
`bAlwaysCheckForFloor`, which has zero occurrences in UE 5.8.3) was set in the
constructor on the theory that the `Falling` state meant a skipped floor check.
It is worse than no fix: the actor fell out of the world entirely, z −133,236 →
−154,570 cm in four seconds, world-bounds check never destroying him, yaw still
rotating because the path follower kept steering a falling actor. Moving him to
open park at the correct standing height did not save him; the player stood
motionless on the identical mesh throughout. Reverted, and the correct
conclusion is recorded in the source: stuck is bad, absent from the level
entirely is worse, and neither was the bug.

## Two instruments on this machine lie, and both nearly sent me the wrong way

- **`Select-String -AllMatches` returns an empty `.Matches` on present strings.**
  Counting `$_.Matches.Count` reports 0 hits for real evidence. A prior sweep's
  "zero occurrences of `on-mesh` / `cause=ok` / `searched_extent`" was
  instrument failure — all are at `NightWithGrandpa.log:3540` and `:3526`. `rg`
  is not installed. Count **line hits**. One string from that sweep is a genuine
  phantom: `both-on-navmesh-but-no-path`, 0 hits in all 14 logs.
- **`trace_world` is not a reliable probe for walkable ground.** It reported a
  floor at z=−2.2 under the player, whose capsule bottom actually rests at
  z=19.28. It also reported surfaces the capsule sweep disagrees with entirely.
  `ActorTools.get_actor_bounds` on the actors in a column is the trustworthy
  measurement — but note it returns **rendering** bounds, not collision. The park
  ground's render top is z=7.1 while its collision top is z=20, which is the
  navmesh plane. Using render bounds to "fix" the navmesh would have introduced
  a 12.9 cm error.

## Build and test state

- `Result: Succeeded`, exit 0, DLL 2,239,488 B.
- Automation: **52/52 `Result={Success}`, 0 fail, 0 not run.**

## What is still unproven

- The state machine only ever reached `Wander` in these runs, because the player
  stands still in automated PIE and the only exit from Wander is a noise event
  (`LastNoiseLoudness >= StalkHearingThreshold`, 0.3). `Stalk`/`Charge` need a
  moving player.
- Walk/charge/grab **animation** in PIE is still unproven. Movement is fixed;
  the anim state is a separate defect.
- Only `L_ParkNight` is verified. Factory, Tower and Home spawn placement has not
  been checked for the same "under a structure" class of fault.
