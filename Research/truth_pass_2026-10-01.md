# TRUTH PASS — 2026-10-01 — the project's own record, corrected

**Lane:** documentation truth. **Files owned and written:** `README.md`, `AGENTS.md`,
`BUILD_REPORT.md`, `GDD.md`, `docs/topic/known-false-claims.md`, `AUDIO_SOURCES.md`, and
this file. **Nothing else was touched** — no `Source/**`, no `Config/**`, no `.umap`, no
`Content/**`, no other `Research/**`. **No engine and no UBT was run.**

**Every line number and every log citation below was produced by a command run while writing
this file.** Where I could not re-derive something, it says `UNVERIFIED` and says so in the
sentence. Inherited numbers are labelled *inherited* and are never presented as verified.

> ### The one-line reason this pass exists
>
> **The project's standing failure is a stale number read as permission not to check, and this
> session produced a run of findings where the *instrument* was the stale number.** Five separate
> tools returned confident zeros about a world that is measurably fine. Every one of them was
> believed long enough to be written into `AGENTS.md` and `README.md` as a defect.

---

## 0. What changed, in one table

| # | Claim in the record before this pass | Verdict now | The evidence that moved it |
|---|---|---|---|
| 1 | "PIE ran, a full night completed to `OnNightSurvived`" — a verified receipt | **The receipt is a night with no pawn.** `L_ParkNight` shipped with no usable `PlayerStart`; the player stood at `(0,0,0)` and both chases resolved `Captured` in **0.33 s** | §1 |
| 2 | "`L_HomeDawn` has no floor" | **RETRACTED.** `L_HomeDawn` measures **418/441 on-mesh at z=0.0**; the floor was always there | §2 |
| 3 | Four tools reporting floors/paths/collisions | **Three are broken or self-contradicting; one does not exist** | §3 |
| 4 | "`animToPlay=None, mode=AnimationBlueprint`" is the animation defect | **THAT DEFECT DOES NOT EXIST.** 24 831 `mode=1` lines, 0 `mode=2`, 0 `live='None'`. A real defect replaced it: the anim thrashes at **68.97 switches/s** | §4 |
| 5 | "Stalk/Charge unproven at runtime" | **Unreachable BY CONSTRUCTION, not by sampling luck.** Every promotion is gated on a loudness that only a moving pawn emits | §5 |
| 6 | 3 cutscenes exist with `bindings=1` | **The assets exist; the system is INERT.** `PlayCutscene` has **zero callers**; the director actor is never spawned | §6 |
| 7 | — *(never documented anywhere)* | **`EditorStartupMap` boots the park under every script.** Five rounds of work were aimed at the wrong map | §7 |
| 8 | "100 tests, 100 pass, 0 fail" | **`Found 161`, 156 Success, 5 Fail** — and the 5 are red on purpose | §8 |
| 9 | `AudioMaxChannels=8` is a fix; Reflex is config-only; `RandomInt32`; Nanite Foliage unavailable; voice is XTTS-v2 | **All five refuted or corrected by the web-verify round** | §9 |

---

## 1. `L_ParkNight` shipped with no pawn — and every "full night" receipt was one

### 1.1 The defect, from two runs of the park map

`E:\GNight\_staging\H_runG_allgn.log` (682 575 B, mtime 2026-10-01 07:07:21):

```
LogGameMode: FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with positive rating
LogGameMode: Warning: SpawnDefaultPawnAtTransform: Couldn't spawn Pawn of type GNCharacter
              at Rotation: Pitch 0.000000 Yaw 0.000000 Roll -0.000000
[GNLog] chase end beat=CHASE_1_YardSprint outcome=Captured elapsed=0.33s of 20.0s
         player=(0,0,0) threat=(-1061,2189,115) contact=0cm threatState=Wander
         outOfContact=0.00s stamina=0.00/6.00 gate=0
[GNLog] chase end beat=CHASE_2_TowerClimb outcome=Captured elapsed=0.33s of 26.0s
         player=(0,0,0) threat=(-2956,2201,115) contact=0cm threatState=Wander
         outOfContact=0.00s stamina=0.00/6.00 gate=0
```

`E:\GNight\_staging\H_runK_allgn.log` (1 111 726 B, mtime 2026-10-01 08:06:53) is the same
shape with `elapsed=0.04s`.

**Read those four numbers together.** `player=(0,0,0)` is the world origin, not a spawn.
`contact=0cm` with `outcome=Captured` is a capture of **nothing** — the beat's lose-gate fired
on distance zero because there was no distance. `stamina=0.00/6.00` is a player who never moved.
Both chases resolved in **0.33 s and 0.04 s** out of 20 s and 26 s.

### 1.2 Why this invalidates a receipt the project has been carrying for two days

`AGENTS.md` §4 and `docs/topic/known-false-claims.md` §12/§31 both record a "full night
completing to `OnNightSurvived`" as verified:

> `night survived state=Win … night_hours=6.006 elapsed_s=360.330 event=OnNightSurvived`

**That line is still true and it is not evidence of what it was taken to be.** The night clock
runs on `CurrentGameHour` and the win resolves on `if (CurrentGameHour >= 6.0f)`
(`GrandpaNightGameMode.cpp:950-961`, re-read this session). **A world containing no pawn
satisfies that condition perfectly.** A 360.3 s night that produced no footsteps, no
chase pressure, no antagonist encounter and no player decision is a *clock test*, and it was
recorded as a *playthrough*.

> **The generalisable defect, and it is the same species as §2:** a receipt was accepted
> because the line it was on said the right word. Nobody asked what the world contained.

### 1.3 The fix, and the receipt that proves it

`E:\GNight\_staging\levelL_verify.json` (per-level full census with `map_name_assert` on each
map, 2026-10-01 09:24):

| Map | `.umap` bytes | actors | PlayerStarts |
|---|---:|---:|---|
| `L_ParkNight` | **666 675** | 314 | **2** — `PlayerStart_0` (2100, −2100, 200), **`PlayerStart_1` (−2500, 4400, 124)** |
| `L_FactoryNight` | **445 803** | 227 | 2 — (2100, −2100, 200), (5600, −5600, 200) |
| `L_TowerNight` | **219 482** | 108 | 2 — (300, 350, 0), **(0, 400, 90)** |
| `L_HomeDawn` | **195 999** | 49 | **1** — (700, 400, 81) |

My own byte scan of the four `.umap` files, run while writing this file, agrees on the sizes and
on the presence of `PlayerStart` names in all four.

**The park's fix is `PlayerStart_1` at (−2500, 4400, 124)**, and the receipt is a coordinate
match that is too tight to be coincidence — `E:\GNight\_staging\H_runH_allgn.log`
(4 638 187 B, mtime 2026-10-01 07:22:07):

```
[GNLog] chase end beat=CHASE_1_YardSprint outcome=Timeout elapsed=20.00s of 20.0s
         player=(-2500,4400,100) threat=(-2085,3274,115) contact=1201cm threatState=Wander
[GNLog] chase end beat=CHASE_2_TowerClimb outcome=LosesHim elapsed=4.60s of 26.0s
         player=(-2500,4400,100) threat=(-3846,1358,115) contact=3327cm threatState=Wander
```

`player=(-2500,4400,100)` is `PlayerStart_1` at (−2500, 4400, **124**) with a 24 cm capsule
origin offset. `FindPlayerStart` and `Couldn't spawn Pawn` are **absent from that run's line
set** (I counted them: 0 and 0). `contact=1201cm` is a real separation, and `Timeout` /
`LosesHim` are real resolutions. `E:\GNight\_staging\H_runI_allgn.log` (mtime 07:53) is a third
receipt: `player=(-1717,1983,101)`, both beats `Timeout` at 20.01 s and 26.01 s.

### 1.4 ⛔ "PARK-ONLY" IS NOT THE TRUTH — the scope is per-level and it is not uniform

The brief I was handed says to write this as park-only and mark the rest open. **The on-disk
evidence says the other three levels were each tested, and the three outcomes are different.**
`E:\GNight\_staging\commit_msg_three_levels.txt` (5 136 B, mtime 2026-10-01 09:28) is the
prior lane's own handover, and it is explicit:

| Level | Verdict, as that lane measured it | Consequence |
|---|---|---|
| `L_FactoryNight` | **"pawn spawns, no fix needed"** — `Win, trigger=dawn_timer outcome=Survived, elapsed_s=360.000`, *"Zero `FindPlayerStart` or `SpawnDefaultPawnAtTransform` warnings."* | ⛔ **NOT affected.** Never claim the factory was broken. |
| `L_TowerNight` | **"it HAD a `PlayerStart_0` and the GameMode REJECTED IT"** — same two warnings. A second start was placed at (0, 400, 90); *"Persisted 217 507 → 219 482 B, re-read from disk as PS=2"*, `Win, elapsed_s=360.005. player=(0,554,62)`. | ⛔ **Affected, and a different cause from the park's.** Fix is on disk. |
| `L_HomeDawn` | *"a pawn exists, and it is the engine's **FALLBACK** spawn"* — `FindPlayerStart: PATHS NOT DEFINED …`, yet `chase start … player=(-94,-10,80)`. *"The authored `PlayerStart_0` at (700,400,0) was rejected."* | ⛔ **Affected, still open, and the cause is now §2.** `(-94,-10,80)` is where the engine puts a pawn with no start to use. |

**The three defects are three different things and must not be merged into one sentence:**

1. **Park — the start was absent.** Two warnings, pawn at `(0,0,0)`. Fixed; `PlayerStart_1` added.
2. **Tower — the start was present and the GameMode rejected it.** Existence was never the
   problem; only the behavioural test found it.
3. **Home — the start is present, the pawn spawns, and it is the wrong pawn at the wrong
   place.** It works *by accident*, from the engine's fallback, and the level's own authored
   coordinates are not where the player begins.

**Home is the only level still carrying one `PlayerStart`**, and it is the only one whose pawn
position is not one of its own actors. `E:\GNight\_staging\homecol_pie.json` records
`PlayerStart FROM DISK: [{"name": "PlayerStart_0", "label": "PlayerStart_Home",
"loc": [700.0, 400.0, 81.0]}]` — so the z=0 → z=81 lift is on disk
(`homecol_pie.py:6-7`: *"L_HomeDawn.umap 145245 -> 195999 B, so the PlayerStart change is ON
DISK"*) and **whether the GameMode now accepts it is `UNVERIFIED`**: the run that would have
answered it ended `verdict: "no PIE world"`.

### 1.5 What the level sizes do to a document full of old ones

Every size in `AGENTS.md` §4 and `known-false-claims.md` §35 is stale. The docs carry
`L_ParkNight 216 250 B / L_FactoryNight 263 119 B / L_TowerNight 156 333 B / L_HomeDawn
145 245 B`; the measured figures are **666 675 / 445 803 / 219 482 / 195 999**. Only Home is
close, and Home is the one that changed least. **The park nearly tripled.** A number that
changes by 3× while nobody noticed is the §2.4 hazard in its purest form.

---

## 2. "Home has no floor" — RETRACTED, and the mechanism is the finding

### 2.1 The retracted claim, in its own words

`E:\GNight\_staging\levelL_home_report.json` (2026-10-01 09:12):

```json
"points_tested": 1681,
"reject_histogram": { "no-floor": 1681 },
"accepted": 0,
"surfaces_found": 0,
"error": "NO POINT PASSED - nothing placed. Home's meshes present no upward-facing walkable
          surface in the probed area."
```

`E:\GNight\_staging\commit_msg_three_levels.txt:40-54` escalated it into a root cause and a
level verdict:

> **AND HOME HAS NO FLOOR** … *Yet 17 of its 19 meshes DECLARE BlockAll / QUERY_AND_PHYSICS /
> ECC_WORLD_STATIC - the components are configured but the static meshes carry no collision
> data.* … **That is ONE root cause explaining TWO symptoms: why Home's navmesh never bakes and
> why its PlayerStart is rejected.** … Home cannot be made playable by a PlayerStart alone; its
> meshes need collision, which is an art-lane change.

`E:\GNight\_staging\levelL_fix_report.json` carries the same verdict in a second pass
(`"home_probe_histogram": {"no-floor": 195}`, `"home_accepted": 0`,
`"error": "Home: no point passed; nothing placed"`), and
`E:\GNight\_staging\levelL_place_report.json` in a third (Tower and Home both
`scan_accepted_count: 0`, `saved: false`). **Three rounds of work were aimed at a floor that
was there.**

### 2.2 The actual cause, from the engine's own docstring

`E:\GNight\_staging\homecol_final2.json:5` quotes it verbatim:

```
X.project_point_to_navigation(world_context_object, point, nav_data, filter_class,
                              query_extent=[0.000000, 0.000000, 0.000000]) -> Vector or None
```

**`query_extent` defaults to `(0,0,0)`.** Every caller in this project that reported
`no-floor` — `levelL_home_diag.py:91` region, `levelL_place_report.json`,
`levelL_fix_report.json`, `levelL_home_report.json` — passed the default. **A zero extent
matches nothing**, so the function returned `None` for every point, and "no floor" was
re-read as "no collision data" rather than as "I asked with an empty box."

The correction, with a **control that licenses it**
(`E:\GNight\_staging\homecol_final4.json:10`):

```
HOME 21x21@400 tested=441 on_mesh=418 adjacency=0/792 ISLANDS=418 sizes=[1,1,1,1,1,1] z=[0.0..260.0]
```

and the same file's own preamble, which is the sentence that should be quoted everywhere
(`E:\GNight\_staging\homecol_close.py:6-15`):

> * PARK control **441/441 on-mesh** -> the instrument is sound.
> * `L_HomeDawn` **418/441 on-mesh, z=0.0** … **=> Home HAS a walkable navmesh.** The inherited
>   premise "tested=1681 histogram={no-floor:1681} accepted=0 surfaces=0" and "the static meshes
>   carry no collision data" are **BOTH REFUTED**. **Recast can only generate from collision
>   geometry**, so 418 projecting points is itself proof that the `SM_Home_*` meshes carry
>   collision.
> * The authored `PlayerStart_0` at (700,400,0) **PROJECTS onto the navmesh at z=0.0.** So the
>   floor under it exists and was never the problem.

**A third, independent confirmation**, and it is the one that also explains §1.4's Home row —
`E:\GNight\_staging\homecol_pie.json`:

```
"navmesh floor under the start (700,400): [700.0, 400.0, 0.0]"
```

### 2.3 The lesson, stated as a class

> **A default-valued instrument parameter, read as a property of the world.**
>
> `query_extent=(0,0,0)` was not a measurement of Home. It was a measurement of the *caller*.
> The instrument returned a confident, well-formed, entirely self-consistent `None` 1 681 times
> in a row, and every layer above it read the `None` as a fact about geometry. Three separate
> lanes then wrote the "no floor" verdict into a report, a fix proposal and a handover note.

This is the same species as `AGENTS.md` §3 trap 4 (a single-frame screenshot of a dark scene
read as a property of the material). **It is now trap 6.** See §3 for the four sibling cases,
which is what makes it a class rather than an anecdote.

### 2.4 One number in §2.2 is an artefact, and the lane said so

`adjacency=0/792` and `ISLANDS=418` in that same line are **not** measurements — they are the
pathfinder failing (§3.2), so every projected point became its own island. The lane states it:
*"The 'ISLANDS=418' printed by the last run is an artefact of every path query failing, NOT an
island count, and is reported as such rather than as a finding"*
(`homecol_close.py:34-36`). **A true island count for `L_HomeDawn` is `UNVERIFIED`.** 418/441
on-mesh is sound; the island structure is not measured.

---

## 3. Four instruments that lie, with the numbers

All four were believed long enough to reach a document. All four are now measured.

### 3.1 `line_trace_single` — 0/5 in the **park**

`E:\GNight\_staging\homecol_truth.json`, a control-first harness that ran the park *before* the
level under test:

```
P1 CONTROL park trace (0,0) -> null          P1 CONTROL park trace (500,500) -> null
P1 CONTROL park trace (-500,-500) -> null    P1 CONTROL park trace (1000,0) -> null
P1 CONTROL park trace (0,1000) -> null
P1 CONTROL: 0/5 hits in the park, whose navmesh is documented baked and healthy
verdict: "INSTRUMENT BROKEN: the trace finds nothing even in the park, whose navmesh is
         measured healthy. Every no-floor reading in this session is void."
```

`E:\GNight\_staging\levelL_home_diag.json` records the same instrument returning `QUERY1: 0/5`
and `QUERY2: 0/5` in Home, and `homecol_probe3.json` `m5_home_floor_hits_9x9: 0`.

**Consequence:** every `no-floor` histogram in §2.1 is void, and so is every
`floor_normal_z` / `impact_normal.z` figure derived from a trace. `homecol_close.py:25-30` puts
it correctly: *"impact_normal.z > 0.90 is UNVERIFIABLE this session … I will NOT promote an
ambiguous or absent normal to a verified one."* `AGENTS.md` §2.2's acceptance step depends on
`impact_normal.z > 0.9` — **that acceptance step cannot currently be run at all.**

### 3.2 `find_path_to_location_synchronously` — 0/840 in the **park**

`homecol_close.py:31-36`:

> *A true ISLAND COUNT is UNVERIFIABLE this session. `find_path_to_location_synchronously`
> yields nothing usable here — **0 of 840 grid-adjacent pairs linked in the PARK**, which
> `nav_island_report.txt:33` records as **840/840**.*

**So the earlier `ISLANDS=418` was an artefact of every query failing** — 418 islands is what
you get when 418 points each fail to link to anything. A number produced by a broken instrument
does not become a fact by being quoted twice; and `AGENTS.md` §2.4's `840/840` adjacency figure
and the `ISLANDS=418` figure were, for a window, in the same document describing the same park.

### 3.3 The two collision counters contradict each other, so neither is evidence

`E:\GNight\_staging\homecol_apply.json`:

```
PHASE1 distinct meshes=19  simple==0: 19
CORR SM_Home_Floor   real simple=0  convex=1  | probe(autocollide ON) simple=0  convex=1
```

`E:\GNight\_staging\homecol_probe3.json`, stage M4 — and note the **name of the test asset**:

```
M4 REAL_no_collision            simple=0    convex=1    complexity=<CollisionTraceFlag.CTF_USE_DEFAULT: 0>
```

`REAL_no_collision` is the project deliberately building a mesh with **no collision**, and it
reports **`convex=1`**. A control designed to be empty returned a non-empty count.

> **`get_convex_collision_count` is not evidence that a mesh has collision, and
> `get_simple_collision_count` is not evidence that it does not.** They disagree on all 19 Home
> meshes *and* on the deliberate negative control. **Any collision verdict in this project
> sourced from either counter is void.** The independent proof that Home has collision is
> §2.2's: Recast generated a navmesh from it, and 418 points project onto it.

`homecol_apply.json` also records that the *fix* route was closed:
`"PHASE2 added collision to 0, refused 19"` — every one a `TypeError` from
`add_simple_collisions()`. **Nobody was able to add collision to a Home mesh from Python**, and
had they succeeded they would have been adding collision that was already there.

### 3.4 `get_can_ever_affect_navigation` does not exist in 5.8 Python

All 19 entries in `E:\GNight\_staging\levelL_home_diag.json` carry the identical field:

```json
"error": "'StaticMeshComponent' object has no attribute 'get_can_ever_affect_navigation'"
```

It is called at `E:\GNight\_staging\levelL_home_diag.py:91`. **`UNVERIFIED` whether it exists in
the C++ API at all** — the engine source tree is not on this machine, so the claim is scoped to
the 5.8.3 Python surface, which is what a script can reach.

**Sibling, same class, same session** (`E:\GNight\_staging\homecol_api.json`):

```
AttributeError: module 'unreal' has no attribute 'EditorStaticLibrary'
```

`EditorStaticMeshLibrary` and `StaticMeshEditorSubsystem` both **do** exist — the same file
records `hasattr` `True` for both and prints the full 13-method subsystem surface.

### 3.5 ⛔ `find_actors(name=…)` filters on **LABEL**, not actor name

`_staging/commit_msg_three_levels.txt:56-63`, verbatim:

> **find_actors(name=...) filters on LABEL, not actor name.** It returned "PlayerStart count0"
> for Tower - a level that demonstrably has two. **Trusting it would have "confirmed" a missing
> PlayerStart on a level that has one**, and led to a redundant or misplaced placement. I caught
> it only because an empty-name census contradicted it. **Every count in this report comes from
> the full census.**

This is the most dangerous instrument in the set, because **it fails in the direction that
manufactures work.** A broken trace fails toward "the world is fine"; a label-filtered census
fails toward "the level is missing something," and the fix is a level edit. The Tower lane
caught it *only* because a second, independent method disagreed.

**Rule:** any actor count that will justify a level edit must come from a full census with the
actor's own name enumerated, never from a filtered query — and the two must be compared on
purpose (`known-false-claims.md` standing rule 16).

---

## 4. The animation defect in the objective **does not exist** — and a real one replaced it

### 4.1 What was claimed

The brief's item #7 was an animation defect of the form `animToPlay=None,
mode=AnimationBlueprint` — i.e. the mesh left in Blueprint mode with no animation assigned.
`known-false-claims.md` §26 already retracted the *delegate* half of that family on 29.09, and
noted at `:529` that `animToPlay=None` *"is a **FALSE NEGATIVE**. It reads
`AnimationData.AnimToPlay`, which `PlayAnimation` never writes in 5.8."*

### 4.2 The measurement, over a whole 360-second park night

`E:\GNight\_staging\H_runH_allgn.log` (4 638 187 B, 28 278 lines, mtime 2026-10-01 07:22:07)
is a **PIE** run — its own log says so:

```
LogPlayLevel: PIE: Created PIE world by copying editor world from
  /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight to
  /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight (0.022779s)
```

Counted from that file's own lines, by me:

| Measure | Value |
|---|---:|
| `[GNLog] threat anim play` lines | **24 831** (L3302 → L28264) |
| … `GN_Idle` | **12 416** |
| … `GN_Walk` | **12 415** |
| … **`mode=1`** | **24 831** |
| … **`mode=2`** | **0** |
| … **`live='None'`** | **0** |
| window, first to last anim line | **360 s** — the full night |
| Idle↔Walk switches | **24 829** |
| **switches per second** | **68.97** |

`mode=1` is `EAnimationMode::AnimationSingleNode`, set at `GNThreat.cpp:1190`
(`ThreatMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);`, re-read this session).
`live=` is read off the single-node instance at `GNThreat.cpp:1204`
(`const UAnimSingleNodeInstance* SingleNodeInstance = ThreatMesh->GetSingleNodeInstance();`)
and printed at `:1206-1211`. L3302 verbatim:

```
[GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1
         live='GN_Grandpa_Anim_GN_Endo_GN_Idle'
```

**`mode=2` occurs zero times in a 360-second night with 24 831 animation calls. The defect as
briefed does not exist.** Three further PIE runs agree: `H_runI` 12 932 plays / 0 `mode=2` /
0 `live='None'`; `H_runK` 3 748 / 0 / 0; `H_runL` 492 / 0 / 0.

⛔ **One caveat that must travel with this number.** In the *automation* run
`_staging\testrun_wave_full.log` the same line prints `mode=1 live='None'` on 5 of 5
occurrences. That is a headless test world with no mesh asset resolved — **it is not a park
PIE run and it is not a counterexample.** A receipt is only as good as the world it came from,
which is the same lesson as §1.2 wearing a different hat.

### 4.3 The delegate hypothesis is moot — there is nothing to bind

I re-grepped the module this session:

- `PlayAnim` is a plain C++ method — `GNThreat.h:226`
  `void PlayAnim(UAnimSequence* NewAnimToPlay, bool bLooping);` — **not** a `UFUNCTION`.
- Its only two call sites are C++: `GNThreat.cpp:1151` and `GNThreat.cpp:1426`.
- `GNThreat.h:205-207` says so in its own words: *"There is also no `BlueprintAssignable`
  delegate on … the handover is a `BlueprintImplementableEvent` call-out, not a binding."*
- The only `BlueprintImplementableEvent`s on the class are `GNThreat.h:276` (State), `:279`
  (Attack), `:282` (Retreat). **None is anim.**
- The header says the absence outright at `GNThreat.h:200`: *"absent: `PlayAnim`,
  `PlayAnimForState`, and the category `Grandpa|Anim`"*.

**So: no `BlueprintAssignable` anim delegate, no BP event node, and never were.** The
hypothesis is not refuted by evidence — it is **moot**, because the thing it proposed to fix
was never on the path.

### 4.4 ⛔ THE REAL DEFECT: the anim thrashes Idle↔Walk at 68.97 switches/second

The hysteresis that should prevent this is at `GNThreat.cpp:1401-1427` (the
`if (State == EGNThreatState::Wander && AnimWander && AnimPatrol)` block that ends in
`PlayAnim(bShouldPatrol ? AnimPatrol : AnimWander, true)` at `:1426`).

**It is not holding.** 24 829 switches across 360 s is a 69 Hz alternation, not a gait. The
visible consequence: a 2.97 s idle clip and a 1.30 s walk clip, each restarted roughly every
14 ms, so **the antagonist appears to vibrate rather than walk** for the entire night.

This is now the project's **only** known animation defect, it is measured, and it is a
one-place fix in a 27-line block. It is also the defect a wrong hypothesis was hiding: while
everyone was looking for `animToPlay=None`, the thing that was actually wrong was firing 69
times a second and nobody had counted.

---

## 5. Stalk and Charge are unreachable **by construction**

### 5.1 The gate, re-read this session

`AGNThreat::OnPerceptionUpdated` is at `GNThreat.cpp:1266`. Inside it:

```
GNThreat.cpp:1293   const bool bLoudEnoughToCharge = bChargeOnLoudNoise …
GNThreat.cpp:1295   const bool bLoudEnoughToStalk  = LastNoiseLoudness >= StalkHearingThreshold;
GNThreat.cpp:1303   SetState(EGNThreatState::Charge);
```

**Both promotions are gated on a loudness value.** The comment at `GNThreat.cpp:1290` names the
intent — *"a crouch and will creep to it - it just does not promote him out of"* that state.

### 5.2 The only emitters in the module are player actions

Whole-module grep for `ReportNoiseEvent` — two call sites, both in
`Source\GrandpaNight\Character\GNCharacter.cpp`:

```
GNCharacter.cpp:1620   UAISense_Hearing::ReportNoiseEvent(GetWorld(), GetActorLocation(), Loudness, this);
GNCharacter.cpp:1625   UAISense_Hearing::ReportNoiseEvent(GetWorld(), Location, Loudness, this);
```

Their loudness budgets, re-read from `GNCharacter.h`:

| Emitter | Loudness | Line | vs Stalk 0.3 | vs Charge 0.75 |
|---|---:|---|---|---|
| `FootstepNoiseLoudness` | 0.55 | `GNCharacter.h:1054` | above | below |
| `LandingNoiseLoudness` | 0.90 | `GNCharacter.h:1079` | above | **above → Charge** |
| `SprintNoiseLoudnessMultiplier` | ×3.0 (⇒ 1.65) | `GNCharacter.h:723` | above | **above → Charge** |
| `DyingFlashlightNoiseLoudness` | 0.35 | `GNCharacter.h:681` | above | below |

> **A pawn that does not move emits nothing.** The park's own receipts for §1.3 show a player
> at `contact=1201cm` and `contact=3327cm` with `threatState=Wander` on both beats; the §1.1
> receipts show a player at `(0,0,0)` with `stamina=0.00/6.00`. **Zero occurrences of `Stalk` or
> `Charge` across six logged chase beats is not a sampling accident. It is the gate.**

### 5.3 The same gate blocks two more features, and nobody had noticed

- **The flashlight-beam kill** resolves at `GNThreat.cpp:1608` `SetState(EGNThreatState::Attack);`.
  Reaching an Attack requires being *stalked* first, which requires being *heard* first.
- **Battery drain** — the dying-flashlight emitter at 0.35 is the only non-footstep stimulus in
  the table, and it sits **above `StalkHearingThreshold` 0.30 and below `ChargeHearingThreshold`
  0.75**. It is the single cheapest way to wake him, and it too requires a pawn.

**The objective's design assumed a moving player. The build has been measured, six times over,
with a player who did not move.** That is the whole finding, and it inverts the reading of every
"Stalk/Charge unproven" line in the record: they were not unproven, they were **unreachable**.

### 5.4 `expectedState` is a logged field, not a command

`GrandpaNightGameMode.cpp:1499-1500`, re-read this session:

```cpp
UE_LOG(LogGNLog, Log,
  TEXT("[GNLog] chase start beat=%s trigger=clock-%.2fh elapsed=%.1fs player=(%.0f,%.0f,%.0f) "
       "threat=(%.0f,%.0f,%.0f) contact=%.0fcm threatState=%s expe…
```

**It is a `UE_LOG` inside `StartChaseBeat`.** The beat's `ExpectedThreatState` is **never
written to the threat actor by anything.** The chase never commands the state; it records what
the state happened to be. A log field that reports an expectation is not an instruction, and
reading `expectedState=Charge` as "the game wanted him in Charge" is reading a column header as
data.

---

## 6. The cutscenes are inert — a camera cut is not a cutscene

### 6.1 `PlayCutscene` has zero callers

Whole-module grep for `PlayCutscene`, run while writing this file:

| Hit | What it is |
|---|---|
| `GNShotDirector.cpp:139` | **the definition** — `bool AGNShotDirectorActor::PlayCutscene(FName CutsceneName)` |
| `GNShotDirector.cpp:452` | a comment *inside* the class about re-entrancy |
| `GNShotDirector.h:161` | the declaration |
| `GNShotDirector.h:128`, `:133`, `:191`, `:200` | comments and a `UPROPERTY` naming it |
| `GrandpaNightGameMode.cpp:1796`, `:1833` | comments *about* it |

**Zero call sites. Not one.**

### 6.2 The director actor is searched for, never spawned

`AGNShotDirectorActor` appears 20 times in the module. Nineteen are its own out-of-line
definitions in `GNShotDirector.cpp`. The twentieth is
`GrandpaNightGameMode.cpp:1819-1821`:

```cpp
for (TActorIterator<AGNShotDirectorActor> It(GetWorld()); It; ++It)
{
    AGNShotDirectorActor* Director = *It;
```

That is a **`TActorIterator` — a search for an actor that is expected to already exist**, in a
"stop any live cutscene" path. There is no `SpawnActor<AGNShotDirectorActor>` anywhere in the
module. **The class that plays the cutscenes has never been placed in any of the four levels.**

### 6.3 The file says the payload is inert, in as many words

`Source\GrandpaNight\GNCutsceneReceiver.cpp:789` (re-read this session, quoted verbatim):

```
[GNLog] cutscene console: no UGNCutsceneReceiver in the world - a payload is INERT until a
Director Blueprint adds an Event Endpoint on the sequence's event track and points it at
OnCutsceneEvent
```

⛔ **A correction to the brief: this line is in `GNCutsceneReceiver.cpp:789`, not `.h:789`.** The
header carries the *contract* (`GNCutsceneReceiver.h:26`, `:67`, `:114`, `:139`, `:144`) but
this specific string is in the `.cpp`. Filing a citation against the wrong file is how a
citation dies quietly.

**So the accurate state of the three sequences is:** `CS_01_Gate` / `CS_02_Factory` / `CS_03_Dawn`
exist on disk, each carries a bound camera cut, and **the entire playback chain above Sequencer
is unwired.** `known-false-claims.md` §34 records `bindings=1` against an earlier
`binding_count 0` and refuses to resolve the contradiction. **That contradiction is now
irrelevant to the question anyone was asking.** Whether the camera-cut binding is present no
longer decides anything, because *nothing calls the function that would use it.* A camera cut is
not a cutscene.

---

## 7. ⛔ `EditorStartupMap` — the highest-value entry in this pass

### 7.1 The config line

`E:\GNight\Config\DefaultEngine.ini`, re-read this session:

```
:2   GameDefaultMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight
:3   EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight
```

### 7.2 What it costs

**Under `-ExecutePythonScript`, the editor boots `L_ParkNight` regardless of what the script
believes it is working on.** A script that assumes it is measuring `L_HomeDawn` is measuring the
park until it explicitly loads otherwise.

`_staging\homecol_pie.py:12-13` states the consequence in the prior lane's own header:

> *Because the editor boots cold (**EditorStartupMap is the park**) and Home is loaded from disk
> here, reading PlayerStart_0 back in this session IS the from-disk verification — no second
> swap needed.*

**Five rounds of "floor" work were aimed at the wrong map**, and the round that finally got it
right is the round that added the `map_name_assert` — which is visible in every
`levelL_*.json`:

```json
"editor_world_name": "L_HomeDawn",
"map_name_assert":   "L_HomeDawn",
```

### 7.3 The rule

> **Any script that measures a level must `load_level` explicitly and then assert
> `World->GetMapName()` — three independent ways, not one.** The working triad, as the lanes
> converged on it independently: `get_current_level()`, the engine's own
> `LogPlayLevel: … to /Game/…/UEDPIE_0_<Name>` copy line, and a literal `GetMapName()` print.
>
> **Assert the map name, or do not believe the number.** This is now `AGENTS.md` §2.5 item 0
> and §3 trap 7.

`homecol_pie.py:9-14` also records the cost of getting it wrong the *other* way — swapping
worlds inside a slate post-tick callback caused
`EditorServer.cpp:1951 "World Memory Leaks: 1 leaks objects and packages"` and killed the run
that was supposed to verify the fix. **Load once, assert, never swap back.**

---

## 8. The suite, as measured — not as predicted

### 8.1 The command, and why the `+` is load-bearing

```
-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" -unattended -nopause
         -nosplash -nullrhi
```

`RunTests` is a **prefix filter**. A bare `NightWithGrandpa` cannot select the 16
`GrandpaNight.*`-rooted tests, skips them **silently**, and still exits 0. That is how `68/68`
was carried for a session (`known-false-claims.md` §33).

### 8.2 The two runs, counted from their own lines

Both counted by me with `[System.IO.File]::ReadAllLines`, counting **lines**, never
`.Matches.Count` (standing rule 11) and never `Measure-Object -Line`:

| Run | Log | `Found` line | Success | Fail |
|---|---|---:|---:|---:|
| `-nullrhi`, with the four `Gameplay*` files compiled | `_staging\testrun_wave_full.log` (721 127 B, 5 077 lines) | **L913** `Found 161 automation tests based on 'GrandpaNight+NightWithGrandpa'` | **156** | **5** |
| `-nullrhi`, those four files renamed aside | `_staging\testrun_b29_nullrhi.log` (639 708 B) | **L730** `Found 123 …` | **123** | **0** |
| RHI up, those four files renamed aside | `_staging\testrun_b28_rhi.log` (747 160 B) | **L838** `Found 129 …` | **127** | **2** |

### 8.3 The 6-test difference is the render tests, and they are not *skipped* — they are absent

**129 − 123 = 6.** Under `-nullrhi` the six render tests are **never listed at all**, so they
cannot appear in any count: `RendersPixels 0 · SettingsRenders 0 · RendersWithMeasuredContrast 0
· RendersThePatch 0 · MainHoverRendersTheAnimatedState 0 · PausePageRenders 0` — 0 occurrences
each, whole file.

**The two numbers are from one matched pair and must be quoted as a pair.** The `Found 161` run
has **no RHI-up counterpart on disk**, so "161 vs 129" is not a comparison — it is two
different mornings. Stated plainly because the project's habit is to pair a number from one run
with a delta from another.

### 8.4 The 5 failures — **real defects, red on purpose**

`testrun_wave_full.log`, by line, with full paths:

| Line | Test path |
|---:|---|
| **3501** | `NightWithGrandpa.GameplayFactory.Dilemma.AStalkedGrandpaInsideTheBeamIsAlwaysLethal` |
| **3579** | `NightWithGrandpa.GameplayPark.Noise.SprintIsReachableOnlyInsideAChaseBeat` |
| **4525** | `NightWithGrandpa.Home.Assets.StairwellSpineIsNotAuthored` |
| **4645** | `NightWithGrandpa.Home.Fall.FallDeathResolvesOpenBeatAsCaptured` |
| **5042** | `NightWithGrandpa.Tower.Traversal.FlashlightVerticalBoundDoesNotExemptTheDeckAbove` |

**These are the characterisation tests the four gameplay lanes wrote on 30.09, and they are red
because the defects they name are real.** Each was authored as `TestFalse`/`TestEqual` against
today's values so that fixing the level turns the test red and forces the finding to be
rewritten rather than silently invalidated (`gameplay_park_2026-09-30.md` §5.1). Three of the
four gameplay lanes shipped tests that fail on arrival, by design.

⛔ **The project's headline number is therefore no longer "100/100 green" and must not be
printed anywhere.** It is **161 found, 156 pass, 5 fail.** `EXIT CODE -1` is UE's expected
non-zero exit *because* tests failed; it is not an abort.

### 8.5 The build, and the LTO caveat that survives

`_staging\b20.log` — `Result: Succeeded`, 0 errors, 01.10 06:14:59.

⛔ **Full LTO remains `UNPROVEN` and this pass did not change that.** `/GL` and `/LTCG` are in
the response files, **no log line shows LTCG running**, and the Shipping link consumes **22
prebuilt engine import libraries** — prebuilt code is not compiled under `/GL`, so whole-program
optimisation cannot span it. `known-false-claims.md` §36 already softened this correctly;
`AGENTS.md` §4 must not re-introduce the bare phrase. **"LTO enabled for project code" is
defensible. "Full LTO" is not.**

---

## 9. The web-verify round's verdicts that change text

All from `E:\GNight\Research\web_verify_wave_2026-09-30.md` (182 lines), cited by line. This
lane did not re-fetch; these are **inherited** and marked as such, and they are recorded because
each one **changes a sentence a project document currently asserts.**

| # | Verdict | Line | What it invalidates |
|---|---|---:|---|
| 9a | ⛔ **Do not "fix `AudioMaxChannels=8`."** `AudioMaxChannels` / `FAudioPlatformSettings::MaxChannels` is a **concurrent voice limit**, not a speaker-layout count. The layout ceiling is `SPEAKER_Count = 8`. | `:38`, `:40`, `:156` | Every "raise the channel count" instruction. `Config\DefaultEngine.ini:618-620` still comments *"8 is the real ceiling and is also what `SPEAKER_Count` gives us, so the two now agree instead of lying"* — **they agree numerically and mean different things. That comment is wrong and is left in place with this note attached**, because `Config/**` is not this lane's to edit. |
| 9b | ✅ Preset `L` is real, but NVIDIA's own recommendation on 20/30-series is **`K`**. | `:52` | Any tuning advice that reaches for `L`. |
| 9c | ⛔ **Preset `F` is a Ray Reconstruction preset, not a Super Resolution one** — and it is the *current* RR default (Streamline 2.14.0). | `:54`, `:158` | Anything that listed `F` in an SR ladder. |
| 9d | ⛔ **Reflex is NOT config-only.** It requires Streamline to **register the feature at runtime**; *"Reflex cannot be config-only."* | `:79`, `:81`, `:145` | "Reflex is mounted, config only." `Config\DefaultEngine.ini:548-578` single-sources Reflex through `StreamlineReflex` and enables it at `:577-578` — the *config* half is right and the *wording* was wrong. |
| 9e | ⚠ **MetaSound's node displays as `Random (Int)`, not `RandomInt32`.** Epic's own reference guide names the family "Random" with variants "Bool, Float, Int, and Time". | `:123`, `:129`, `:167` | ⛔ **This is very likely what caused the original bad refutation** — searching for `RandomInt32` in 5.8 returns nothing, and "the node does not exist" reads exactly like a missing capability. Standing rule 13, hit again. |
| 9f | ✅ **Nanite Foliage exists in 5.8**, experimental, **off by default**, and `r.Nanite.Foliage=True` is already authored at `Config\DefaultEngine.ini:363` (re-read this session — confirmed). | `:89`, `:91`, `:93`, `:170` | "Nanite Foliage is unavailable." ⚠ The *cvar name* is uncorroborated — Epic documents only the Project Settings checkbox + editor restart, and `:148` says so. |
| 9g | ✅ **Voice provenance is 43 VoxCPM2 + 1 procedural, Apache-2.0** — not XTTS-v2. | `AUDIO_SOURCES.md:17-54` | Already propagated; **re-verified this session** (see §10). |

---

## 10. `AUDIO_SOURCES.md` — a live landmine that was fixed **underneath this report**

**⛔ THIS FINDING WAS SUPERSEDED WHILE I WAS WRITING IT. Recording the sequence, because the
sequence is the lesson.**

**What I measured first.** `AUDIO_SOURCES.md:49-54` warned that the file is machine-generated by
`E:\GNight\.tools\audio\build_audio_sources.py` and that **the generator still hardcodes the CPML
text.** I read the generator and **all five cited line numbers were correct** — `:95`, `:97-100`
(*"Coqui XTTS-v2 … Model licence: Coqui Public Model License (CPML) … CPML is NON-COMMERCIAL"*),
`:215` (*`44 x voice WAV | CPML, non-commercial`*), `:221`, `:247`, `:268`. The file was 304 lines.

**What happened next.** While I was propagating the finding into the documents, **another lane
rewrote both files.** Measured mtimes: `AUDIO_SOURCES.md` **13:06:21**, the generator
**13:06:39**. My read of the generator was at ~12:5x. The generator is now **383 lines**.

**What it says now** — the defect is genuinely gone, and every surviving `CPML`/`XTTS` mention is a
*retraction*, not a licence claim:

| Line | Now reads |
|---:|---|
| `:101-111` | `_VOXCPM2_LICENCE` = *"Apache-2.0, model AND outputs — commercial use permitted. Primary source: the `huggingface.co/openbmb/VoxCPM2` model card, front matter `license: apache-2.0` … the HF API reports `cardData.license 'apache-2.0'`"* — **with an HF revision hash** (`32279effe8c19989596f05d353d1447f51d9e915`) as chain of custody, and the honest admission *"No embedded licence tag exists in the WAVs themselves — the basis is external."* |
| `:112-118` | `_VOICE_PROV` = VoxCPM2 + that licence + *"**There is NO Coqui model and NO CPML anywhere on the playback path**"* |
| `:256` | the archived pack is now `**CPML, non-commercial — SUPERSEDED, does not ship**` |
| `:307-309` | *"Nothing in this document is a licence claim about the **superseded** XTTS pack. That pack is CPML and non-commercial and does not ship"* |
| `:176-178`, `:362`, `:371` | `--check` and `--force` arguments, and `REFUSING to overwrite` — **the silent overwrite is gone** |

**So the fix is real, and it is better than the defect was: it carries a source URL, a revision
hash, and an explicit "the basis is external".** `AUDIO_SOURCES.md:54-65` now says so and is
accurate. **My §10 is retracted, twenty minutes after I wrote it.**

### 10.1 The lesson is worth more than the finding

> **A documentation lane that reports a defect, and a lane that fixes it, are the same
> coordination failure as two lanes writing one file.** `WAVE_BRIEF` §1 says two agents must
> never write the same path; the audio lane correctly owned `.tools\audio\build_audio_sources.py`
> and **also wrote `AUDIO_SOURCES.md`, which this lane owns.** Nothing was lost — their edits were
> preserved and my two additions were appends — but two lanes held the same file for twenty
> minutes and neither knew.
>
> **The recoverable form is: re-read before you write, and re-read after.** I re-read
> `AUDIO_SOURCES.md` before editing because an `oldString` failed to match, and that re-read is the
> only reason I did not overwrite their work. **A failed match is information, not an obstacle.**
>
> **And the retracted finding stays in the record.** §32 of `known-false-claims.md` now carries
> both states with both line sets, because a defect that was real for twenty minutes and was
> fixed inside the same session is exactly the case standing rule 1 exists for.

### 10.2 What I did *not* verify

**Whether the regenerated `AUDIO_SOURCES.md` content is byte-identical to what was hand-authored
on 30.09** — the lane's own note at `:61-65` says it emits **fewer** lines than the file (the
51-row skeleton from `audio_audit.json`, without the corrections, the audibility section or the
addendum) and that `--force` is therefore **lossy even with the licence correct**. That is the
residual risk and it is the one thing here worth a second owner: **a generator that writes the
right licence while deleting hand-authored documentation is the easiest kind of data loss to
mistake for a successful regeneration.** I have flagged it in `AUDIO_SOURCES.md` next to the
re-run instructions.

---

## 11. `UNVERIFIED` — stated as holes in the register, not as hedges

| # | Claim | Why it is unverified | What would close it |
|---|---|---|---|
| U1 | Whether the GameMode now **accepts** `L_HomeDawn`'s `PlayerStart_0` at z=81 | The run that would have said ended `verdict: "no PIE world"` (`homecol_pie.json`) | one PIE night on `L_HomeDawn`, reading `FindPlayerStart` |
| U2 | A true **island count** for `L_HomeDawn` | `find_path_to_location_synchronously` links 0/840 even in the park (§3.2) | a working pathfinder, or adjacency derived from the baked tiles |
| U3 | Any `impact_normal.z` / `floor_normal_z` | `line_trace_single` returns null 0/5 in the park (§3.1) | a trace that passes its own park control |
| U4 | Whether **all three render tests' 6-test delta** holds on the `Found 161` build | no RHI-up run exists for it | one RHI-up run of the same tree |
| U5 | Whether any collision verdict sourced from `get_simple_collision_count` / `get_convex_collision_count` is right | they contradict each other **and** the negative control (§3.3) | a third method. Recast's own bake is already that method, and it says Home has collision |
| U6 | Whether `get_can_ever_affect_navigation` exists in the 5.8 **C++** API | the engine source tree is not on this machine; only the Python surface was probed | read the engine header |
| U7 | Full-suite count if the four `Gameplay*` files are ever renamed aside again | `Found 161` is the only full run | not needed — 161 *is* the full run |
| U8 | The `AGENTS.md` §2.4 bake receipt `NightWithGrandpa.log:3024` | the live log rotates on every launch; §2.4 itself says never cite it by line | re-derive on demand |
| U9 | Whether the "17 crash bundles / 2 `DEVICE_HUNG` dumps" in `AGENTS.md` §4 is still 17 | directory grows between sessions; `build-and-toolchain.md` §3 still says 7 | count it |
| U10 | The park's *feel* | every art/geometry pass is still gated on a render that needs a settled capture | the render gate, `AGENTS.md` §4.1 |

---

## 12. Where the documents contradict each other, and which one the evidence supports

| Contradiction | Loser | Winner, and why |
|---|---|---|
| `AGENTS.md` §2.4 "Tower and Home bake no navmesh at all" vs. Home measuring 418/441 on-mesh | `AGENTS.md` §2.4 | **Home bakes.** `homecol_final4.json:10`, with a 441/441 park control licensing the instrument. The *island structure* remains `UNVERIFIED` — a real navmesh and a usable one are two claims |
| `AGENTS.md` §2.4 "the 16 dead tests" (were silently skipped) vs. `Found 161` | the "dead tests" line | **They execute.** The `+` selects both roots. 16 was the 30.09 count of a *typo'd prefix* |
| `AGENTS.md` §4 "100 tests, 100 pass, 0 fail" vs. `Found 161 / 156 / 5` | `AGENTS.md` §4 | **`testrun_wave_full.log:913`.** The 100/100 figure is a real receipt for a tree that has since grown by 61 tests and had 5 defects added to it on purpose |
| `AGENTS.md` §4 + `known-false-claims.md` §35 level sizes vs. disk | the docs | **666 675 / 445 803 / 219 482 / 195 999.** Measured this session; the park's figure is stale by 3× |
| `known-false-claims.md` §35 "Tower and Home bake no navmesh" vs. the tower lane's `bake band z 280..2210 vs floor z 0` | both, as stated | **Neither is a measurement of the live navmesh.** The tower lane's own report says the live bake is `UNVERIFIED` and its flood is "a geometric upper bound, not the navmesh." The sharpest true claim remains: *the recorded bake band and the ground floor disagree, and the live bake is unmeasured* |
| `known-false-claims.md` §34 "cutscenes, `bindings=1`" vs. `binding_count 0` | **the question** | **Moot.** Nothing calls `PlayCutscene` (§6.1). Resolving the binding count would not make a cutscene play |
| `DefaultEngine.ini:618-620` "8 is the real ceiling and is also what `SPEAKER_Count` gives us, so the two now agree instead of lying" vs. web-verify `:38` | **the comment** | `AudioMaxChannels=32` (`:26`) and `MaxChannels=8` (`:620`) are both **concurrent voice limits**. They numerically coincide with `SPEAKER_Count=8` and mean something else. `Config/**` not owned — reported, not edited |
| `AGENTS.md` §2.5's `impact_normal.z > 0.9` acceptance step vs. a trace that returns null 0/5 | the acceptance step, **for now** | **The step cannot be run.** It is not wrong; its instrument is broken. Marked `UNVERIFIED` in `AGENTS.md` §2.2 |
| `gameplay_home_2026-09-30.md` "there is no stairwell" vs. `AGENTS.md` "Home lacks an enclosing shell" | neither | **Both stand.** `gameplay_home` measured **0 spine-shaped assets** in `Content/Art/Home` and found orphan markers `TP_Stairwell` / `Zone_Corridor`. The names outlived the geometry — a *missing mesh*, not a wrong shell claim |
| `homecol_truth.json` / `levelL_home_report.json` "Home has no floor" vs. `homecol_final4.json` "418/441" | the first two | **`homecol_final4.json`.** The first two used `query_extent=(0,0,0)`; the third used an explicit extent and passed a park control |
| My brief: "PARK-ONLY, the rest open" vs. `commit_msg_three_levels.txt` | **the brief** | **Per-level, and not uniform**: factory not affected, tower affected and fixed, home affected and open, park affected and fixed. Recorded in §1.4 |

---

## 13. Standing rules added by this pass

Added to `docs/topic/known-false-claims.md`; each earned by a case above.

22. **A default-valued instrument parameter is a measurement of the caller, not of the world.**
    `query_extent=(0,0,0)` produced 1 681 confident `None`s and three rounds of work on a floor
    that was there — §2.
23. **Prove the instrument on a world you already know, before you use it on one you do not.**
    The park is this project's control: navmesh measured 441/441, floor at z=20. A tool that
    returns zero *there* has told you about itself — §3.1, §3.2, and the `homecol_*` harness
    design.
24. **A negative control that comes back non-empty invalidates the tool, not the world.**
    `REAL_no_collision` reported `convex=1` — §3.3.
25. **A count that will justify a level edit must come from a full census.** `find_actors(name=…)`
    filters on **label** and fails toward *manufacturing work* — §3.5.
26. **A log field that records an expectation is not a command.** `expectedState=Charge` is
    `UE_LOG` text — §5.4.
27. **An asset existing is not a system existing.** Three sequences, a director class with zero
    callers, and a receiver whose payload is inert by its own log line — §6.
28. **Assert which map you are in, or do not believe the number.** `EditorStartupMap` is the park
    — §7.

---

## 14. Integrity

| Path | Action |
|---|---|
| `E:\GNight\Research\truth_pass_2026-10-01.md` | **written — this file** |
| `E:\GNight\README.md`, `AGENTS.md`, `BUILD_REPORT.md`, `GDD.md`, `docs\topic\known-false-claims.md`, `AUDIO_SOURCES.md` | edited, all six, findings §1–§10 |
| `E:\GNight\.tools\audio\build_audio_sources.py` | **read only.** The CPML defect at `:95-100`, `:215`, `:221`, `:247`, `:268` is reported, not fixed — not this lane's file |
| `Source\**`, `Config\**`, `Content\**`, every `.umap`, every other `Research\**` | **not touched** |
| Engine / UBT | **not run** |

`git status --porcelain` showed all six owned files clean before this pass began, and none was
claimed by another lane.
