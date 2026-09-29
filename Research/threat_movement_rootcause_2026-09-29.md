# Why Grandpa does not move — measured, 2026-09-29

Every figure below was read in this session from a file on disk, with the exact
line quoted. Nothing here is inherited from a brief, a predecessor's note, or a
rotating log line number.

## The instrument came first, and it was broken

`GNThreat.cpp`'s movement diagnostic built its `move=`, `capsule_bottom_z=`,
`bottom_vs_mesh=`, `walkable=` and `floor_normal_z=` fields **only inside**

```cpp
if (Result == EPathFollowingRequestResult::Failed)
```

and the non-`Failed` branch logged at `Verbose`. So for a defect that produces
*successful* requests, the instrument was structurally incapable of printing. A
real 6-hour night produced **one** move-request line, which is why the stall
looked like a machine that had stopped asking rather than a character that could
not move.

Fixed: the diagnostic block is now unconditional (kept in its own scope so its
locals do not leak), the success branch logs at `Log`, and it carries the same
fields as the failure branch. A stationary predator is now the loudest thing in
the log.

## What the new instrument says

From a live PIE run in this session:

```
threat nav projection threat='BP_Threat_C_0' requested=(0,0,96)
  projected=(53,-106,20) standing=(53,-106,116) capsule_half_height=96cm
  moved=1 rung=0 searched_extent=200cm travelled=141cm

threat move request state=Wander result=RequestSuccessful dest=(1064,907,20)
  dist=1435cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=93cm
  goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok
  move=Moving partial=1 actor=(53,-106,113) nav_agent=(53,-106,17)
  nav_mesh=(53,-106,20) agent_vs_mesh=2.7cm walkable=0 floor_impact_z=-10.0
  floor_normal_z=-1.00 capsule_bottom_z=17.3 bottom_vs_mesh=-2.7cm
```

Read that carefully. The path is fine — `cause=ok`, both endpoints on-mesh, a
successful request, `move=Moving`, a real destination 1435 cm away. He is
issuing movement orders and walking nowhere.

Two fields carry the whole defect:

- **`walkable=0`** — the surface he is standing on is not a walkable floor.
- **`floor_normal_z=-1.00`** — the surface normal points **straight down**. That
  is the *underside* of something. He is under a platform, not on the ground.

## Why: he is under the Carousel

Column comparison, both read from the PIE world through the MCP bridge:

| Column | Actors beneath it |
|---|---|
| Player `(2100,-2100)` | `SM_Ground_Park` only (top face z = 7.1 cm) |
| Threat spawn `(53,-106)` | `SM_Gazebo` (footprint ±395 cm, z 0→506) · `SM_Ground_Park` · `SM_Carousel` (±387 cm, z 0→540) |

`BP_Threat_C_0` is hand-placed at the park origin `(0,0,96)`. The park's
Carousel and Gazebo are also at the origin. **Grandpa spawns underneath both
structures.** The player's column has exactly one actor under it; his has three,
and two of them are buildings.

## The Z disagreement

- `SM_Ground_Park` collision top face: **z = 7.1 cm**
- Recast navmesh polygon: **z = 20 cm**
- His resting capsule bottom: **z = 17.3 cm**

A 12.9 cm gap between the surface the capsule stands on and the polygon the
navmesh was baked from, and he rests 10.2 cm above the ground top. These three
numbers do not describe one consistent world, and that inconsistency is the
number to explain next. It is also why navmesh queries were useless as a
diagnostic: he reads `on-mesh` while standing on nothing walkable.

## A regression I introduced, measured, and reverted

`GrandpaNightGameMode.cpp:502-508` claimed the residual penetration "is handled
by `bAlwaysCheckForFloor` in the AGNThreat constructor".

**That symbol does not exist.** There is no `bAlwaysCheckForFloor` in the UE
5.8.3 source tree — it is the legacy pre-5.x spelling. The real property is
`bAlwaysCheckFloor` (`CharacterMovementComponent.h:1046`, documented at
`:1040-1043`). The fix had been written in a comment and never in code, so the
class compiled clean and did nothing.

I set it. **It made things strictly worse, and here is the measurement.** With
`bAlwaysCheckFloor = true`, in live PIE:

- two samples four seconds apart: `z = -133,236 cm` then `z = -154,570 cm` —
  a 21,333 cm drop in four seconds, still accelerating;
- the world-bounds check never destroyed him, so he simply left the level;
- yaw kept rotating (`-116.9°` → `-123.0°`) — the path follower was still
  steering him while he fell.

I then tested the obvious refutation — move him to genuinely open park, the
same column the player stands on all night, only `SM_Ground_Park` beneath, at
the correct standing height of 104 cm for a 96 cm half-capsule on that mesh's
`z = 7.1` top. He fell anyway: `z = -1,229 cm` one second later, `z = -54,562 cm`
twelve seconds later, while the player stood motionless at `z = 101.28 cm` on
that identical mesh for the whole session.

**Reverted.** Verified after a clean rebuild: he sits at exactly `(0,0,96)` and
stays there, and `movement 'Falling'` count is 0. Contained again.

The honest framing: the pre-existing behaviour was bad but *contained* — stuck
in the park for the whole night. Falling out of the world is strictly worse,
because the antagonist is then absent from the night entirely.

## A second, independent failure mode

A fresh editor launch with a 6-second PIE warmup produced a completely
different, and much clearer, line — and **zero** move requests and **zero**
`Falling` warnings for the whole session:

```
threat nav projection FAILED threat='BP_Threat_C_0' requested=(0,0,96)
  rungs=(200,600,1500)cm reason=no-polygon-within-max-ladder-extent
  - the NavMeshBoundsVolume does not cover this point, or the navmesh was
    never built there - Grandpa will stand still for the whole night
```

So there are two distinct, separately-proven ways he ends up inert, and neither
is "the navmesh is disconnected":

1. **The navmesh is not built at the spawn point yet** — the projection fails
   and he never issues a single move request. Bake completion is asynchronous
   and PIE was started 6 s after BeginPlay; the bake in the earlier session took
   **12.89 s** of tile work. Starting PIE before the bake lands produces a
   silent, completely inert antagonist.
2. **The navmesh is built, but he is under the Carousel** on a non-walkable
   downward-facing surface.

Both are real. Both must be fixed. Fixing only one leaves the other.

## Also corrected this session

- **`Select-String -AllMatches` is broken on this machine**: it returns an
  empty `.Matches` collection on strings that are genuinely present. A sweep
  counting `$_.Matches.Count` reports **0 hits for real evidence**. The
  2026-09-29 sweep's claim that `on-mesh`, `threat_nav=`, `goal_nav=`,
  `cause=ok`, `searched_extent`, `projected=` and `rung=` had zero hits was
  **instrument failure**, not stale data — all of them are present in
  `NightWithGrandpa.log` at line 3540 and 3526. `rg` is not installed either.
  Count **line hits**, never `.Matches.Count`. Exactly one string from that
  sweep is a genuine phantom: `both-on-navmesh-but-no-path`, 0 hits in all 14
  logs.
- **`trace_world` is not a reliable probe for walkable ground here.** It
  reported a floor at `z = -2.2` under the player, who in fact rests with his
  capsule bottom at `z = 19.28`. The MCP trace and the capsule sweep do not
  agree about which surface is walkable. Do not design a fix on trace hits.
  `ActorTools.get_actor_bounds` on the actors in a column is the trustworthy
  measurement.

## What a fixed build must print

| Grep in a NEW log | Must show |
|---|---|
| `threat nav projection` | `projected=` — **never** `FAILED` / `no-polygon-within-max-ladder-extent` |
| `threat move request` | many lines, at `Log`, not one per session |
| `walkable=` | `walkable=1` |
| `floor_normal_z=` | `>= 0.70` |
| `capsule_bottom_z=` | within a few cm of `bottom_vs_mesh=0`, and consistent with the mesh top |
| `movement 'Falling'` | 0 while stationary |

**The one decisive proof:** two `chase start` / `chase end` pairs whose
`threat=(x,y,z)` differ from each other, with a correspondingly different
`contact=NNNNcm`. A build can print every field above perfectly and still not
move him. **`contact` changing is the acceptance criterion.**

## Order of work

1. Ensure the navmesh bake completes before PIE can start, or gate the spawn on
   the projection succeeding. The 12.89 s bake versus the 6 s warmup is the
   whole of failure mode 1.
2. Move `BP_Threat_C_0` out from under the Carousel/Gazebo to open park, and
   re-save `L_ParkNight`.
3. Then explain the 12.9 cm disagreement between `SM_Ground_Park`'s top face
   (`z = 7.1`) and the Recast polygon (`z = 20`). That is a geometry question
   about the park, and it is the last unexplained.
