# `L_HomeDawn` is unwinnable — diagnosis

**Lane W5-2 · read-only · 2026-10-05 · owner: the report file and nothing else.**

Every number in §3 was re-derived from a command run in this session. Every number in §4/§5/§6
that I could not run is marked `UNVERIFIED` rather than asserted.

---

## 0. VERDICT

> ### (a) **LEVEL-DESIGN / LEVEL-CONFIGURATION DEFECT.**
> ### NOT (b) a threat-behaviour defect. NOT (c) an instrument artefact.

The player is caught on `L_HomeDawn` because **the level places the pawn 300 cm from the
antagonist's spawn anchor, and `BP_Threat_C_0` in that level carries the class-default
`WanderRadius` of 1800 cm.** A random-walk patrol with an 1800 cm radius centred 300 cm from a
stationary pawn puts the pawn *inside the patrol patch*, and `Wander` is one of the three states
in which contact at `AttackDistance` is an instant kill. The night cannot reach the dawn gate
because it ends at **hour 0.497 of 6.0** — **8.3 % of the way to dawn.**

The single most important number in this report:

| Level | pawn (measured) | threat anchor (measured) | planar separation | vs `WanderRadius` 1800 cm | outcome |
|---|---|---|---|---|---|
| `L_ParkNight` | `(-2500, 4400, 100.3)` | `(-2500, 1500)` | **2900 cm** | pawn **1100 cm OUTSIDE** | Win @ 360.001 s |
| `L_FactoryNight` | `(5600, -5600, 200.0)` | `(-5600, 5600)` | **15839 cm** | pawn **14039 cm OUTSIDE** | Win @ 360.171 s |
| **`L_HomeDawn`** | **`(700, 400, 334.2)`** | **`(700, 700)`** | **300 cm** | **pawn 1500 cm INSIDE** | **Caught @ 29.844 s** |

Park and Factory put the player **outside** the patrol box, so an idle patrol can never touch
them — and both survive to dawn. Home puts the player **inside** it, so an idle patrol walks over
the player. That is the whole defect, and it is a number in a `.umap`, not a bug in `GNThreat`.

---

## 1. The instrument, and its control

**I proved the search instrument before trusting any zero.** `[System.IO.File]::ReadAllLines` was
used for every count (never `Select-String -AllMatches`, never `Measure-Object -Line`, per
AGENTS.md §2.4).

| Instrument check | Result |
|---|---|
| `dist_to_threat=` in `camcut_L_HomeDawn_032714.log` (13412 lines) | **1 hit** → instrument finds the string |
| `dist_to_threat=` in `camcut_L_HomeDawn_025631.log` (3807 lines) | **1 hit** |
| `PIE: Created PIE world` in `032714` | **1 hit at line 3241** |
| `threat nav projection` in `032714` | **1 hit at line 3293** |
| `pawn at start` in `032714` | **1 hit at line 3330** |
| `night survived` in `032714` | **0 hits** — **negative control is meaningful because the same instrument returns `night survived` on Park and Factory below** |
| `night failed` in `032714` | **1 hit at line 5140** |

⛔ **Single-session proof.** `032714` contains exactly one `Log file open` (line 1), one
`PIE: Created PIE world`, one threat projection, one `pawn at start`, one `night failed` and zero
`night survived`. The `pawn at start` at `:3330` and the `dist_to_threat` at `:5127` are therefore
**the same PIE session on the same map.** The log runs on to 22:40:37 with
`[GNCAM] HOLD_EDITOR set -- NOT quitting`, so the 8000 lines after the death are the harness idling,
not a second run.

---

## 2. What the numbers are, exactly

### 2.1 `dist_to_threat` is a 3-D distance, not a planar one

`GrandpaNightGameMode.cpp:1091`

```cpp
DistanceToThreat = FVector::Dist(Threat->GetActorLocation(), PlayerCharacter->GetActorLocation());
```

Full 3-D. The threat's actor Z was **348** in every one of the seven logged move requests in
`032714`, and the pawn's Z is **334.2**, so **ΔZ = 13.8 cm** and the Z term contributes
essentially nothing: a 192.4 cm reading is **191.9 cm planar**. This matters — a reader who
assumed a horizontal-only measure would be wrong by 0.7 cm here, but would be badly wrong on a
level where the two are on different floors.

### 2.2 The kill is a proximity kill that is live in `Wander`

`GNThreat.cpp:2141-2151`

```cpp
const bool bCanKillByProximity =
    State == EGNThreatState::Wander
    || State == EGNThreatState::Stalk
    || State == EGNThreatState::Charge;

if (bCanKillByProximity && DistToPlayer <= AttackDistance)
{
    SetState(EGNThreatState::Attack);
    return;
}
```

**`Wander` is one of the three states that kills on contact.** So a threat who has heard nothing
and is walking a patrol will still end the night by walking into the player. That is what happened.

### 2.3 `Wander` draws its goal from a box of ±`WanderRadius` around `SpawnAnchor`

`GNThreat.cpp:1909-1912`

```cpp
const FVector RandPoint = SpawnAnchor + FVector(
    RandStream.FRandRange(-WanderRadius, WanderRadius),
    RandStream.FRandRange(-WanderRadius, WanderRadius),
    0.0f);
```

`GNThreat.h:40-42` — `/** Wander patrol radius around spawn. */ float WanderRadius = 1800.0f;`
`GNThreat.cpp:1355` — `SpawnAnchor = GetActorLocation();` (BeginPlay, **after** the nav projection)
`GNThreat.h:145` — `float WanderSpeed = 170.0f;`
`GNThreat.h:102` — `float AttackDistance = 220.0f;`

⛔ **`WanderRadius` is a box half-width, not a radius.** The comment on `GNThreat.h:40` calls it a
"radius"; the code samples a square. Corner-to-corner reach is 1800·√2 = **2546 cm**. Any fix that
treats 1800 as a hard bound is wrong.

---

## 3. The receipts, verbatim, each from a command I ran in this session

```
camcut_L_HomeDawn_032714.log:3293
[2026.10.04-22.27.54:565][ 50]LogGNLog: [GNLog] threat nav projection threat='BP_Threat_C_0' requested=(700,700,92) projected=(700,700,260) standing=(700,700,356) capsule_half_height=96cm moved=1 rung=0 searched_extent=200cm travelled=168cm

camcut_L_HomeDawn_032714.log:3330
[2026.10.04-22.27.54:651][ 50]LogPython: [GNCAM] pawn at start = {"player_controller": "GNMenuPlayerController_0", "pawn_source": "PlayerController.get_controlled_pawn", "pawn": "GNCharacter_0", "pawn_class": "GNCharacter", "loc": [700.0, 400.0, 334.2]}

camcut_L_HomeDawn_032714.log:5122
[2026.10.04-22.28.32:099][762]LogGNLog: [GNLog] threat state -> Attack

camcut_L_HomeDawn_032714.log:5126
[2026.10.04-22.28.32:100][762]LogGNLog: [GNLog] night terminal state=Jumpscare trigger=threat_attack outcome=Pending night_hours=0.497 elapsed_s=29.844 event=None

camcut_L_HomeDawn_032714.log:5127
[2026.10.04-22.28.32:100][762]LogGNLog: [GNLog] night beat jumpscare duration=0.800s dist_to_threat=192.4cm attack_distance=220.0cm threat=BP_Threat_C_0 player=GNCharacter_0 teardown=0

camcut_L_HomeDawn_032714.log:5140
[2026.10.04-22.28.33:100][765]LogGNLog: [GNLog] night failed state=Lose trigger=jumpscare_handoff outcome=Caught night_hours=0.497 elapsed_s=29.844 event=OnNightFailed

camcut_L_HomeDawn_025631.log:3290
[2026.10.04-21.57.06:434][ 47]LogGNLog: [GNLog] threat nav projection threat='BP_Threat_C_0' requested=(700,700,92) projected=(700,700,260) standing=(700,700,356) capsule_half_height=96cm moved=1 rung=0 searched_extent=200cm travelled=168cm

camcut_L_HomeDawn_025631.log:3327
[2026.10.04-21.57.06:500][ 47]LogPython: [GNCAM] pawn at start = {"player_controller": "GNMenuPlayerController_0", "pawn_source": "PlayerController.get_controlled_pawn", "pawn": "GNCharacter_0", "pawn_class": "GNCharacter", "loc": [700.0, 400.0, 334.2]}

camcut_L_HomeDawn_025631.log:3573
[2026.10.04-21.57.25:847][132]LogGNLog: [GNLog] night beat jumpscare duration=0.800s dist_to_threat=185.1cm attack_distance=220.0cm threat=BP_Threat_C_0 player=GNCharacter_0 teardown=0

camcut_L_HomeDawn_025631.log:3586
[2026.10.04-21.57.26:854][135]LogGNLog: [GNLog] night failed state=Lose trigger=jumpscare_handoff outcome=Caught night_hours=0.171 elapsed_s=10.286 event=OnNightFailed
```

**The comparison levels — same log format, same harness, same night:**

```
camcut_L_ParkNight_031133.log:3297
[2026.10.04-22.12.07:123][696]LogGNLog: [GNLog] threat nav projection threat='BP_Threat_C_0' requested=(-2500,1500,116) projected=(-2500,1500,20) standing=(-2500,1500,116) capsule_half_height=96cm moved=0 rung=0 searched_extent=200cm travelled=96cm

camcut_L_ParkNight_031133.log:3334
[2026.10.04-22.12.07:191][696]LogPython: [GNCAM] pawn at start = {..., "loc": [-2500.0, 4400.0, 100.3]}

camcut_L_ParkNight_031133.log:5026
[2026.10.04-22.18.15:220][744]LogGNLog: [GNLog] night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000 elapsed_s=360.001 event=OnNightSurvived

camcut_L_FactoryNight_031925.log:3299
[2026.10.04-22.20.01:566][ 51]LogGNLog: [GNLog] threat nav projection threat='BP_Threat_C_0' requested=(-5600,5600,107) projected=(-5600,5600,10) standing=(-5600,5600,106) capsule_half_height=96cm moved=1 rung=0 searched_extent=200cm travelled=97cm

camcut_L_FactoryNight_031925.log:3336
[2026.10.04-22.20.01:633][ 51]LogPython: [GNCAM] pawn at start = {..., "loc": [5600.0, -5600.0, 200.0]}

camcut_L_FactoryNight_031925.log:5282
[2026.10.04-22.26.05:659][764]LogGNLog: [GNLog] night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.003 elapsed_s=360.171 event=OnNightSurvived
```

> **`camcut_L_ParkNight_034530.log` was LOCKED** (`being used by another process`) while I read it
> — the engine lane is mid-run. I therefore used `camcut_L_ParkNight_031133.log`, an earlier
> complete Park night with the same harness, rather than block on it. Naming the file in full,
> because these logs rotate.

### 3.1 Derived geometry (computed this session, invariant culture)

```
AttackDistance                  = 220 cm    [GNThreat.h:102]
SpawnAnchor -> pawn (planar)    = 300 cm    [(700,700) -> (700,400), exact]
WanderRadius (box half-width)   = 1800 cm   [GNThreat.h:42]
WanderSpeed                     = 170 cm/s  [GNThreat.h:145]
```

| Level | planar separation | pawn vs the ±1800 cm box |
|---|---|---|
| Park | \|4400 − 1500\| = **2900 cm** | **1100 cm outside** |
| Factory | √(11200² + 11200²) = **15839 cm** | **14039 cm outside** |
| Home | \|700 − 400\| = **300 cm** | **1500 cm inside** |

⛔ **Home is NOT a "spawns on top of the player" case.** 300 cm is **80 cm LARGER** than
`AttackDistance` = 220. The two do **not** spawn inside each other's kill radius. This is the
question the brief asked, and the answer is the opposite of the intuitive one: the defect is not
proximity at spawn, it is **coverage of the whole night by the patrol box.**

---

## 4. Is it "the player never moved" or "they spawned on top of each other"? — **neither, and I can rule both out**

### 4.1 The pawn did not move — proven from source, six independent ways

| Check | Command | Result |
|---|---|---|
| Does the harness move the pawn? | `Select-String cutscene_camcut_pie.py -Pattern 'set_actor_transform\|set_actor_location\|teleport\|set_location\|add_movement'` | **0 matches.** The script only *reads* `pawn.get_actor_location()` |
| Does the threat teleport? | `Select-String GNThreat.cpp -Pattern 'SetActorLocation\|SetActorTransform\|TeleportTo'` | **0 matches.** His only motion is `MoveToLocation` |
| Does the player teleport? | `Select-String GNCharacter.cpp -Pattern 'SetActorLocation\|SetActorTransform\|TeleportTo'` | **0 matches** |
| Does the cutscene receiver move the pawn? | `Select-String GNCutsceneReceiver.cpp -Pattern 'SetActorLocation\|MoveTo\|AddMovementInput\|SetActorTransform\|Teleport'` | **0 matches** |
| Does `gn.night.autoplay` drive input? | `GNMenuSystem.cpp:2529-2580` read in full | It calls `Menu->CloseMenu()` and unpauses. **That is the entire body.** |
| Was the verb driver armed? | `_staging/chain_L_HomeDawn.out` → `Cmd: ENTRIES : 2` = `gn.night.autoplay` + `py cutscene_camcut_pie.py` | **`gn.night.verbdriver` was NOT in the run** |

⛔ Note the run's own composition: **this was an unattended front-end-only run with no input driver
at all.** The pawn was a stationary capsule for the whole night. That is the correct instrument for
measuring *level* geometry, and it is why the comparison against Park and Factory is valid.

### 4.2 "The two spawned nearly on top of each other" — **REFUTED**

300 cm > 220 cm. At t = 0 the threat is **outside** kill range, and `camcut_L_HomeDawn_032714.log:3392`
shows him issuing his first Wander leg from his spawn, `actor=(700,700,348) → dest=(284,996,260)`.
He then had to *walk into* the player. The measured closing is consistent with that: in
`025631` he was at `actor=(-0,247,348)` at 21:57:22.514 — **716.7 cm** from a pawn at
`(700,400,334.2)` — and 3.333 s later `dist_to_threat=185.1` (`025631.log:3573`). Net closing of
≥ 531.6 cm in 3.333 s = **≥ 159.5 cm/s**, i.e. within 6 % of `WanderSpeed` = 170 cm/s
(`GNThreat.h:145`). That is a threat walking at full patrol speed into a stationary target.

### 4.3 The predicted time-to-contact, and it matches

Grandpa's Wander draws a uniform random point in a ±1800 cm square around `SpawnAnchor`. The pawn
sits 300 cm from the anchor. A leg whose *direction* falls inside the wedge subtended by the pawn's
kill radius will cross that radius.

```
half-angle  asin(220 / 300)          = 47.167 deg
wedge                                  = 94.333 deg
P(leg direction in wedge)             = 0.2620
E[leg length]  = a·(√2 + ln(1+√2))/3   = 1800 × 2.29559/3 = 1377.4 cm
E[leg time]    = 1377.4 / 170         = 8.102 s
E[legs to contact] = 1 / 0.2620        = 3.816
E[time to contact]                    = 30.92 s
```

**Every wedge leg really does reach the kill radius — verified by sampling 2001 directions
across the wedge (my first draft of this line gave the wrong reason, so here is the checked one):**

| Quantity | Value over the wedge |
|---|---|
| max perpendicular distance from the pawn to a wedge ray | **220.0 cm** (= the kill radius, at the wedge edge, by construction) |
| max contact parameter along the ray — i.e. the furthest the walk can be before contact | **300.0 cm** (the anchor→pawn distance; the pawn's own projection onto the ray) |
| min goal radius over the wedge, `r(θ) = a / max(\|cos θ\|, \|sin θ\|)` | **1800.0 cm** |

`300 cm ≪ 1800 cm`, and a goal drawn uniformly from a square is at distance `≥ a` along **every**
direction — it can never be short. So **all 26.2 % of wedge legs make contact**; there is no
short-leg escape. (Contact happens, at the very latest, 300 cm into a leg of at least 1800 cm.)

> ### MEASURED **29.844 s** vs PREDICTED **30.92 s** → ratio **0.965**, i.e. **3.5 %**.
> The second run, **10.286 s**, is 1.27 legs — an ordinary early draw (`P(first leg contacts) = 26 %`).

⚠️ **What this model does and does not claim.** It assumes straight-line legs at `WanderSpeed` on an
unconstrained plane. The measured legs are **shorter** — the seven logged `dist=` values in `032714`
are 518, 311, 569, 518, 210, 701, 1020 cm, **mean 549.6 cm**, because `GNProjectMoveDestination`
refused 5 of the projections in that run (`nav snap refused reason=no-polygon-in-slab`, five
occurrences at lines 3611, 3752, 4159, 4596, 4733) and snapped goals to the walkable house+ground.
Shorter legs predict a **shorter** expected contact time than 30.92 s, so 29.844 s is, if anything,
optimistic-consistent. **The magnitude of that correction is `UNVERIFIED`** — I have 7 sampled
positions and no navmesh polygon dump. The prediction is a consistency check, not a proof; the
**verdict rests on §3's geometry, not on this arithmetic.**

### 4.4 ⛔ Instrument artefact: ruled out, with the one thing I could not check

| Candidate artefact | Ruled out by |
|---|---|
| Wrong map measured | `chain_L_HomeDawn.out` records 5 `map_assert` lines all agreeing, plus the engine's own `LogPlayLevel: PIE: Created PIE world by copying editor world from /Game/GrandpaNight/Maps/L_HomeDawn` — and `map_all_three_agree: true` |
| Pawn at the engine fallback, not the authored start | `032714.log:3330` reads `(700,400,334.2)` = the authored `PlayerStart_0` XY exactly. **`SPAWN_WARN: NONE`** in the chain file. ⛔ **This REFUTES AGENTS.md §4's "Other levels' pawns" row**, which claims Home "spawns a pawn at the engine's fallback (−94, −10, 80)". That claim is wrong for the 2026-10-04 run. |
| A harness artefact moving the camera confused `dist_to_threat` | `GrandpaNightGameMode.cpp:1091` reads the **threat** and the **player** actor locations. The CineCameraActor never enters that expression. The `threat_d=` values in the `[GNCAM]` sample lines are a *different* field (camera→threat) and I did not use them for any verdict. |
| The nav probe with a zero extent (AGENTS.md §3 trap 6) | **I did not use `project_point_to_navigation` at all.** Every floor number in this report comes from `floor_impact_z=` in the engine's own move-request line. |

⛔ **`UNVERIFIED`:** Home's navmesh polygon extent. I sampled 7 positions spanning
x ∈ [−41, 700], y ∈ [256, 1197] and saw *goals* projected out to x = 908, y = 1216, y = −111,
x = −57 — but no polygon dump. Any fix value that depends on the walkable extent needs an
editor-side census, which this lane is not permitted to run.

---

## 5. The dawn gate — **never evaluated. Confirmed.**

The brief asked me to check the gate interaction specifically. The answer is sharper than "the gate
refused":

| Search | `camcut_L_HomeDawn_032714.log` | `camcut_L_HomeDawn_025631.log` |
|---|---|---|
| `ResolveWin` | **0** | **0** |
| `dawn_gate_` | **0** | **0** |
| `dawn_timer` | **0** | **0** |
| `night survived` | **0** | **0** |
| `night failed` | **1** (line 5140) | **1** (line 3586) |

**`EvaluateDawnGate` was never called, not once, in either Home night.** It is reached only from
`ResolveWin` (`GrandpaNightGameMode.cpp:1415`), and `ResolveWin` runs only when the clock reaches
hour 6.0. Home died at:

- `032714.log:5140` — `night_hours=0.497 elapsed_s=29.844`
- `025631.log:3586` — `night_hours=0.171 elapsed_s=10.286`

Night rate, from the two working levels: `6.003 h / 360.171 s` and `6.000 h / 360.001 s`. Home's
`0.497 h / 29.844 s` is the same rate. **Hour 6.0 is at ≈ 360.3 s. Home reached 8.3 % of it.**

> ### Home is unplayable end-to-end *independently* of the dawn gate.
> The gate is not the blocker and cannot be the blocker: on this level it is **unreachable code**.
> A gate that cannot execute cannot be the reason a night fails. The night fails **before** the gate,
> at 29.8 s, in `Wander`, at 192.4 cm.
>
> Corollary worth stating: had the gate *been* reached and had it passed, the same capture would have
> produced a false win — which is precisely the defect `EvaluateDawnGate` was written to close
> (`GrandpaNightGameMode.cpp:1285-1293`). **The gate's third condition is untested on Home and stays
> untested until the level is fixed.** Fix the level first; the gate's coverage is a second, separate
> follow-up.

---

## 6. The fix

### 6.1 ⛔ FIRST: the already-proposed fix is **necessary but NOT sufficient** — and this is the load-bearing finding

`Source/GrandpaNight/Tests/GameplayHomeTests.cpp:1183-1189` already proposes the per-instance
override set, verbatim:

```
NEEDS-PHASE-B item 2: BP_Threat_C_0 in L_HomeDawn must carry per-instance overrides.
Proposed and derived in report section 5 - HearingRange 1400, WanderRadius 500,
StalkAcceptanceRadius 160, RetreatDistance 700, FlashlightLethalRange 320,
FlashlightVerticalLethalRange 180, AttackDistance 150. All EditAnywhere, no C++
change, and no GNThreat.* edit
```

And that test is GREEN, asserting the *opposite* of playability on purpose —
`GameplayHomeTests.cpp:1087-1113` states it plainly: *"AGNThreat's tuning is authored for open
ground… Home is a two-room khrushchyovka flat"*, and `:1149` asserts
`WanderRadius 1800 cm exceeds the flat's diagonal`.

**⛔ Applying only that override set makes the measured number WORSE, not better.** Recomputed this
session:

| Config | `WanderRadius` | `AttackDistance` | anchor→pawn | P(leg) | **E[time to contact]** | survives 360 s? |
|---|---|---|---|---|---|---|
| shipped defaults | 1800 | 220 | 300 | 0.2620 | **30.9 s** | no |
| proposed override set **only** | 500 | 150 | 300 | 0.1667 | **13.5 s** | **no — it halves the survival time** |

Shrinking the box to 500 while the pawn sits 300 from the anchor leaves the pawn **still inside the
patch**, and halving the kill radius to 150 barely helps because the wedge only narrows to 60°.
**Anyone who applies the eight overrides and re-runs will see a *worse* capture and may conclude the
fix failed.** It did not fail; it was never sufficient.

For a 360 s night under each config, the required anchor→pawn separation is:

| Config | required separation | vs 300 cm shipped |
|---|---|---|
| a = 1800, k = 220 | **> 3114 cm** | 10.4× too small |
| a = 500, k = 150 | **> 7638 cm** | 25.5× too small |

⛔ **A 76 m separation does not exist in a two-room flat.** **No combination of `EditAnywhere`
tuning radii can make a stationary player survive 360 s on this level.** The only fix families that
work are geometric:

- **(A) put the pawn outside the patrol box** — `D > WanderRadius` makes contact probability
  *identically zero*, and is the only family that is robust rather than marginal.
- **(C) stop `Wander` from killing on contact** — a source edit (see §6.4).

### 6.2 RECOMMENDED — a `.umap` edit. Owner: **the editor lane.**

Two changes, both on `BP_Threat_C_0` in `E:\GNight\Content\GrandpaNight\Maps\L_HomeDawn.umap`.
**No C++ change. No `Config/` change. No change to `Content\GN_Character\BP_Threat.uasset` —
`Research/gameplay_home_2026-09-30.md:283` records that asset as SHA-pinned protected state and
forbids touching it; the overrides go on the `.umap`'s *instance*.**

| # | Actor / property | Current (measured) | Set to | Why |
|---|---|---|---|---|
| **1** | `BP_Threat_C_0` **transform** | `requested=(700,700,92)` → stood at `(700,700,348)` | **`(700, 1150, 346)`** (or any authored point with **planar distance to `(700,400)` > `WanderRadius`**) | Puts the pawn **outside** the patrol box → P(contact) = 0. With `WanderRadius` 500 this needs D > 500; 750 cm gives a 250 cm margin. |
| **2** | `BP_Threat_C_0` per-instance **`WanderRadius`** | `1800` (class default) | **`500`** | The box must fit the authored flat (550 × 400 cm, **diagonal 680 cm** — `GameplayHomeTests.cpp:346,348,360-363`; `√(550²+400²) = 680.07`). 1800 is 2.6× the diagonal. This is also the doc's own derivation: *"below the 550 cm long axis, so a patrol stays in the flat instead of leaving the level"* (`gameplay_home_2026-09-30.md:220`). |
| **3** | `BP_Threat_C_0` per-instance **`AttackDistance`** | `220` (class default, **proven unmodified** — see §6.3) | **`150`** | 150 cm against a 400 cm short axis is a room you can break line of sight in. The doc's own words: *"an attack across a 4 m room is a teleport, not a grab"* (`:222`). |
| 4–8 | `HearingRange` 1400 · `StalkAcceptanceRadius` 160 · `RetreatDistance` 700 · `FlashlightLethalRange` 320 · `FlashlightVerticalLethalRange` 180 | class defaults | as listed | Adopt the existing proposal. **These do not cause the capture** but they make the level a stealth level instead of a coin-flip. |
| — | `StalkSpeed` 260 · `ChargeSpeed` 520 | class defaults | **keep unchanged** | `gameplay_home_2026-09-30.md:226-227` keeps both to preserve the ratio to `WalkSpeed`, so "you can out-walk a stalk" still holds and Park is untouched. |

That is **7 changed values**, which is what `Research/gameplay_home_2026-09-30.md:217-227` actually
tabulates. ⛔ The same document's lane table at `:283` calls them "the eight overrides in §4" — its
§4 has **9 rows, of which `StalkSpeed` 260 and `ChargeSpeed` 520 are marked "keep"**. So the count
in §7's own cross-reference is off by one. Immaterial to the fix, but it is the kind of drift that
makes a later reader think a value is missing.

⛔ **`(700, 1150, 346)` is a PROPOSAL, not a verified value.** The Z is derived from the measured
floor (`floor_impact_z=250.0` + `capsule_half_height=96` → standing Z 346, matching the observed
actor Z of 348). The XY needs an editor-side check that `(700, 1150)` is **on the navmesh** — the
threat was last *observed* at `(624, 1197)`, which is near it, but I have no polygon dump. **Verify
before authoring**; if `(700,1150)` is off-mesh, the nav projection will silently relocate him and
the fix will not take. Note also that the current authored Z of **92** is **254 cm below** the
standing height of 346 — an independent, second authored-value defect on the same actor (the
existing `homecol_pie.json` records the PlayerStart at `z=81.0`, likewise ~253 cm low). **Fix the Z
at the same time or the projection will keep dragging him 168 cm at BeginPlay**
(`032714.log:3293`, `travelled=168cm`).

**Acceptance test:** a 360 s unattended Home night that reaches
`night survived state=Win trigger=dawn_timer … night_hours=6.000`. Until that line exists, Home is
still unplayable. ⛔ It also finally gives `EvaluateDawnGate`'s third condition its first live run.

### 6.3 Proof that the per-instance override was never applied

`attack_distance=` appears **4 times across all 37 files matching `_staging/camcut_*.log*`**, and
**every one of the 4 reads `220.0cm`**. The 4 are 2 distinct runs × 2 files each (each log has a
`.copy` twin made by the runner's bounded-retry copy):

```
camcut_L_HomeDawn_025631.log       n=1 vals=220.0
camcut_L_HomeDawn_025631.log.copy  n=1 vals=220.0
camcut_L_HomeDawn_032714.log       n=1 vals=220.0
camcut_L_HomeDawn_032714.log.copy  n=1 vals=220.0
total attack_distance= hits = 4
UNREADABLE (excluded from the count) = 0
```

`GNThreat.h:102` default is `220.0f`. So `BP_Threat_C_0` in `L_HomeDawn` carries **the unmodified
class default**, and the override set at `GameplayHomeTests.cpp:1183` was **proposed and never
authored.** This is direct, not inferred.

> **Note on the count itself, because this project has been burned by counts before.** My *first*
> pass at this scan reported 2 and silently skipped `camcut_L_ParkNight_034530.log`, which was locked
> by the engine lane. I re-ran it with a shared-read (`FileShare.ReadWrite`) handle and bounded
> retry, which is the pattern AGENTS.md §3 trap 5b prescribes, and the honest total is **4 of 37
> files, 0 unreadable**. The number changed because the *instrument* changed, not because the
> evidence did — which is precisely why the caveat belongs in the report rather than in a
> predecessor's head.

### 6.4 ALTERNATIVE — a source edit. Owner: **needs a design decision from LO first.**

`GNThreat.cpp:2141-2144` lets `Wander` kill on contact. On open ground that is a rare accident; in
a flat it is a certainty. Gating the proximity kill on `bHasNoiseLocation` (i.e. *he only takes you
if he has heard something*) would make an idle patrol harmless on every level and would fix Home
**without touching the `.umap` at all**.

⛔ **I am not proposing this as the fix.** It changes the antagonist's contract on **all four
levels** — Park and Factory both currently survive *with* the kill live in `Wander`, and this would
change their feel. It is a design decision, it needs the GDD read, and it needs a test proving
`Wander`-without-stimulus no longer kills. **Do not let a diagnosis lane make that call.**

---

## 7. Retractions this lane is retiring

| Claim | Status | Evidence |
|---|---|---|
| AGENTS.md §4 "Other levels' pawns": Home "spawns a pawn at the engine's fallback (−94, −10, 80)" | **REFUTED for the 2026-10-04 run** | `camcut_L_HomeDawn_032714.log:3330` — `loc: [700.0, 400.0, 334.2]`, the authored `PlayerStart_0` XY exactly; `SPAWN_WARN: NONE` |
| "Home's spawns are too close together" | **REFUTED as stated.** 300 cm > 220 cm `AttackDistance` | §3.1 |
| "The dawn gate refused the win on Home" | **REFUTED.** The gate never ran — 0 `ResolveWin`, 0 `dawn_gate_` | §5 |
| `dist_to_threat` is a planar distance | **REFUTED.** 3-D `FVector::Dist` | `GrandpaNightGameMode.cpp:1091` |
| `WanderRadius` is a disc radius | **REFUTED.** A ±half-width box; corner reach 2546 cm | `GNThreat.cpp:1909-1912` |

---

## 8. `UNVERIFIED` register — everything I could not check from this lane

1. **Home's navmesh polygon extent.** 7 sampled positions + 7 projected goals only. Needed before
   authoring change #1. Requires an editor-side census — **not available to this lane.**
2. **Whether `(700, 1150)` is on the navmesh.** Inferred from a nearby observed position
   `(624, 1197)`, not measured.
3. **The navmesh-clipping correction to E[time-to-contact].** 5 of 7 wander projections were refused
   in `032714`; I did not model how much shorter that makes the mean leg. Direction of the error is
   known (shorter ⇒ sooner), magnitude is not.
4. **The threat's exact path between the 7 logged move requests.** His effective straight-line speed
   over leg N1→N2 was **63.8 cm/s** against `WanderSpeed` 170 — so the legs are detoured or stalled,
   and **I explicitly did not use a straight-line kinematic fit for any verdict.** The 30.92 s
   prediction is presented as a consistency check only.
5. **The `[GNCAM]` `t=` sample clock.** The first five samples in `032714` are written out of order
   (t = 12.78, 13.21, 12.36, 11.95, 11.61 against ascending wall timestamps), so the harness's
   ticker clock is not trustworthy for the first burst. I used no sample from it.
6. **`L_TowerNight` behaviour.** Not measured here; out of scope. Its `PlayerStart` history is
   separate.
7. **Whether a real player, moving, would survive Home even after §6.2.** The arithmetic in §4.3 is
   for a **stationary** pawn. A moving player is strictly better off — but no measurement of that
   exists, and `gn.night.verbdriver` would be needed to produce one.
8. **Factory's and Park's own `AttackDistance`.** No `dist_to_threat` line exists on either (0 hits
   each — and the instrument is proven by its 2 hits on Home). Their per-instance tuning is
   `UNVERIFIED`; only their spawn separation is measured.
