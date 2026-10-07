# `L_ParkNight` — where is the park, actually? Lane W12-3, 2026-10-06

**Status: the contradiction is resolved. There is no 100× error. The shipped geometry is in
one centimetre frame, the `ParkWall_*` ring is exactly where the plan says it is, and the
game spawns the player **outside that ring, outside the treeline, with the floor edge 35 m
west of him.**

Read §2 before quoting §3. §2 is the evidence; §3 is the consequence. §7 is the one thing
still open.

---

## 0. What I measured, and what I did not

| | |
|---|---|
| File measured | `Content\GrandpaNight\Maps\L_ParkNight.umap` |
| **Size I measured** | **666 675 B** |
| **mtime I measured** | **2026-10-01 08:15:18.817** |
| SHA256 (first 32) | `7b2fe2059a0f96fa63641c9a04d64dab` |
| Package magic | `0x9E2A83C1` at offset 0 |

⛔ **The `.umap` on disk is NOT the file `_staging\phaseb\v_park.json` verified.** That file
records `"bytes": 603021` and is itself stamped `01.10.2026 04:44:37` — **3 h 31 m before the
`.umap`'s mtime**. `v_park.json:5` is describing a different file. Every number inherited from
`v_park.json` is suspect for that reason alone, and its `header_offset_agrees: false` /
`name_count_field_offset: 396` (:10-11) is consistent with it having parsed the wrong layout
rather than a wrong file — **UNVERIFIED which**, because I did not re-run its script.

⛔ **Every `.umap`-derived number in this document is from the 666 675 B file above**, measured
this session. None is inherited.

⛔ **Two instruments from the last census are refuted here, not carried forward:**

- **`ParkWallLamp` does not exist.** `ParkWallLamp` ASCII occurrences: `L_ParkNight` **0**,
  `L_FactoryNight` **0**, `L_TowerNight` **0**, `L_HomeDawn` **0**. Phantom, confirmed.
- **The park does have walls.** 17 `ParkWall_*` segments, 6 `AAA_Chain_*` panels,
  `SM_large_iron_gate` — see §2.3, located 23/23 at their authored coordinates.
- **Buildings: genuinely none.** `building` / `kiosk` / `pavilion` ASCII occurrences in
  `L_ParkNight`: **0 / 0 / 0**.

⛔ **`_staging\park_census.json` cannot answer any coordinate question.** It records
`"property_read_errors": 339` against `actor_count: 314`, and **164 of its `"loc":` arrays are
empty with zero non-empty ones.** It establishes exactly two facts I use below: `PlayerStart`
count = **2**, and `map_confirm` = `L_ParkNight`. Every location in it is absent, not zero.

---

## 1. The candidate frames, enumerated

| # | Frame | Where it comes from | Status |
|---|---|---|---|
| **A** | **Plan centimetre frame** — ring at `x ±1800`, `y −1150..+1500`, inner faces `±1760 / −1110 / +1460`; floor 120 m | `art_pass_park_v2.py:231-264`, derived from the 30.09 probe | **CONFIRMED present in the shipped file — 17/17 + 6/6** |
| **B** | **Runtime PIE frame** — player at `(−2500, 4400, 100)` | 30 PIE logs, 103 occurrences | **CONFIRMED, and it is the same frame as A** |
| **C** | **Authored `PlayerStart_0`** — `(2100, −2100, 200)` | `art_pass_park_v2.py:251`; byte-scan `0x58e14` | **CONFIRMED present in the shipped file — but the game does not spawn here** |
| **D** | **Authored `PlayerStart_1`** — `(−2500, 4400, 124)` | commit `d0fe322`; byte-scan `0x58e8b`; `GNDawnGateTests.cpp:113` | **CONFIRMED — this is the one the game uses** |
| **E** | **Metres-at-scale-1 / 100× frame** | the §2.2 units rule | **REFUTED — see §2.5** |
| **F** | **Scripted death runs** — player at `(−1717, 1983, 101)` | 4 logs, §2.6 | **REAL but not the spawn** — UNVERIFIED what moves it there |

There were never three inconsistent *coordinate systems*. There were **three different actors**
(`PlayerStart_0` vs `PlayerStart_1` vs the plan's prose marker) all in **one** frame, plus
**one runtime selection** that picks the wrong one.

---

## 2. The evidence, strongest first

### 2.1 ⛔ The engine's own PIE line + the logged transform — the anchor

`_staging\w5_camcut_L_ParkNight_054040.log` (889 120 B, mtime 2026-10-05 05:48:06). Map
identity, from the engine, three ways:

```
:3237  LogPlayLevel: Creating play world package: /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight
:3239  LogPlayLevel: PIE: Created PIE world by copying editor world from
                     /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight to
                     /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight (0.026337s)
:3284  LogWorld: Bringing World /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight
                  up for play (max tick rate 3) at 2026.10.05-05.41.16
:3324  LogPython: [GNCAM] map_assert.world_path_name =
                     '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight'
```

Player transform, four chase-beat lines, **identical every time** (unattended PIE, no input):

```
:4990  chase start beat=CHASE_1_YardSprint   ... player=(-2500,4400,100) threat=(-2500,1816,113)
:5001  chase end   beat=CHASE_1_YardSprint   ... player=(-2500,4400,100) threat=(-2711,2036,115)
:5014  chase start beat=CHASE_2_TowerClimb   ... player=(-2500,4400,100) threat=(-1233,2810,115)
:5024  chase end   beat=CHASE_2_TowerClimb   ... player=(-2500,4400,100) threat=(-3458,1897,115)
```

⛔ **A plan document never overrides this section.** The inversion is what produced the
original contradiction: `art_pass_park_v2.py` was written to *match* a probe, the probe was
taken from a level that had no `PlayerStart` at all, and the plan's `PLAYER_START` therefore
describes a marker the game does not use.

### 2.2 Provenance — this spawn is a deliberate, dated edit, and the file size proves it

`git log --oneline -3 -- Content/GrandpaNight/Maps/L_ParkNight.umap` → `d0fe322`, and its
message says, verbatim:

> `Placed PlayerStart_1 at (-2500, 4400, 124). The errors vanish and the night is real.
> L_ParkNight 585,866 -> 666,675 B.`

⛔ **`666 675` is exactly the size I measured on disk.** The file I scanned is the output of
`d0fe322`, and that commit's stated coordinate is `(-2500, 4400, 124)`. This is the
strongest single link in the chain: it joins the runtime observation to a specific commit, to
a specific byte count.

Corroborated independently in shipped C++: `Source\GrandpaNight\Tests\GNDawnGateTests.cpp:112-115`

> `// The control's height, and a real one rather than a round number: z = 124`
> `// is L_ParkNight's authored PlayerStart_1 Z (AGENTS.md §4).`

### 2.3 The `.umap` byte scan — the ring is real, and it is at the plan's coordinates

UE 5 serialises `FVector` as **3 × `double`** (`FReal`). Verified empirically: the wall
transforms match as `f64` and **0 of them match as `float32`** — 17/17 `f64`, 0/17 `f32`.

**Instrument positive control (this is the load-bearing one).** A candidate triple is only a
real actor transform if its record has the same shape as a known-good one. Known-good =
`ParkWall_W0`, whose coordinate the plan and the prior census independently agree on. Raw
bytes:

```
ParkWall_W0   @0x9b3f5:  18 00 00 00 | 08 00 00 00 | 00 00 | 00 20 9c c0 .. | .. 00 00 | 94 00 00 00
AAA_Chain_01  @0x99f05:  18 00 00 00 | 08 00 00 00 | 00 00 | 00 40 9f c0 .. | .. 00 00 | 95 00 00 00
PlayerStart_1 @0x58e8b:  18 00 00 00 | 08 00 00 00 | 00 00 | 88 a3 c0 00 00 00 00 00 | 30 b1 40 00 00 00 00 00 | 00 5f 40 | 94 00 00 00
BP_Threat     @0x58d54:  18 00 00 00 | 08 00 00 00 | 00 00 | 88 a3 c0 00 00 00 00 00 | 70 97 40 00 00 00 00 00 | 00 5d 40 | 94 00 00 00
PlayerStart_0 @0x58e14:  18 00 00 00 | 08 00 00 00 | 00 00 | 68 a0 40 00 00 00 00 00 | 68 a0 c0 00 00 00 00 00 | 00 00 40 | 83 00 00 00
```

⛔ **The tag preamble `18 00 00 00 08 00 00 00 00 00` is byte-identical across all five**, and
the preceding 48 bytes (`93 00 00 00 … ab … b3 … 01 … 01 …`) match to the byte. The
`(−2500, 4400, 124)` triple is **the same kind of record as a wall segment**, 21 KiB earlier in
the same blob, not a coincidental float run.

⛔ **Instrument negative control.** I first tried a *stricter* test — a unit quaternion 32
bytes before the translation, unit scale 24 after. **It failed on all 12 known-good actors
including the walls.** That is the tagged-property serialiser omitting identity rotation and
unit scale, so only the translation is written. The test has **zero discriminating power in
this format** and I am not citing it. Recording it so nobody re-derives it as a pass.

**Ring, at the plan constants — 17/17:**

| Run | Plan constant | located |
|---|---|---|
| North `y = +1500` | `x = −1440, −720, 0, +720, +1440` | **5/5** |
| South `y = −1150` | `x = −1390, −570, +570, +1390` | **4/4** |
| West `x = −1800` | `y = −818.75, −156.25, +506.25, +1168.75` | **4/4** |
| East `x = +1800` | `y = −818.75, −156.25, +506.25, +1168.75` | **4/4** |

**Fence — 6/6:** `AAA_Chain_*` at `y = −2350`, `x = −2000, −1200, −400, +400, +1200, +2000`.
**Wall moss — 7/7** located at `x = ±1725`, i.e. 35 cm inboard of the `±1760` inner faces.
**Threat spawn — `BP_Threat_C_0` at `(−2500, 1500, 116)`** at `0x58d54`, matching
`art_pass_park_v2.py:253` and `GameplayParkTests.cpp:40-44`.

⛔ **`WALL_HALF_CM = 40` is independently confirmed by geometry, not inherited.**
`WALL_LOCAL_THICKNESS_CM = 0.8` (`art_pass_park_v2.py:238`) × actor scale 100 / 2 = **40 cm**,
and `probe bounds size_cm[1] for SM_ParkWall` is the source. Inner faces:
`±1800 − 40 = ±1760`, `+1500 − 40 = +1460`, `−1150 + 40 = −1110`. The moss strips at 35 cm
inboard corroborate to within 5 cm.

### 2.4 Both `PlayerStart` actors, in the same blob, ~200 bytes apart

`0x58e14` = `(2100, −2100, 200)` and `0x58e8b` = `(−2500, 4400, 124)` are **adjacent actor
records** — there is no other translation record between them, and the census says there are
exactly two `PlayerStart` actors. Attribution:

| Actor | Position | Evidence |
|---|---|---|
| `PlayerStart_0` | `(2100, −2100, 200)` | byte scan `0x58e14`; == plan `PLAYER_START` (`art_pass_park_v2.py:251`); `art_pass_park_v2.py:267` lists `PlayerStart_0` in `PROTECTED` |
| `PlayerStart_1` | `(−2500, 4400, 124)` | byte scan `0x58e8b`; commit `d0fe322`; `GNDawnGateTests.cpp:113`; **runtime, 103× across 30 logs** |

`z = 124 → 100`: the pawn drops 24 cm onto the floor. `GNCharacter.cpp:43`
`InitCapsuleSize(34.0f, 82.0f)` → half-height 82, so a pawn standing on a floor whose top is
at `z ≈ 18` reads `z = 100`. The floor is a 20 cm slab (`GROUND_LOCAL_SIZE_CM = 120.0` local
× 100 → 12 000 cm; 0.2 m thick per `art_pass_park_v2_result.txt`). **The player is standing on
floor. He is simply not inside the park.**

⛔ **Which start the engine picks, and why it rejects the other, is UNVERIFIED.** There is no
`ChoosePlayerStart` / `RestartPlayer` override — `GameplayTowerTests.cpp:874` states this and I
did not contradict it, but I also have no engine source on this machine to confirm which
default path runs, or whether `PlayerStart_0` is skipped for reachability, collision, or
ordering. **Do not assert a mechanism.**

### 2.5 ⛔ The 100× hypothesis is REFUTED — tested four ways, not dismissed

The park meshes *are* authored in metres at actor scale 100 (`art_pass_park_v2.py:226-228`),
so this was a live hypothesis and I treated it as one. It fails in every reading:

| Reading | Result |
|---|---|
| (a) player ÷ 100 | `(−25, 44)` m vs ring `x[−17.6, 17.6] y[−11.1, 14.6]` m → **still 7.4 m west, 29.4 m north** |
| (b) ring × 100 | ring becomes `y[−111 000, 146 000]` cm = **1.46 km** tall; the ground is 12 000 cm across → ring **1217×** the floor. Internally impossible |
| (c) player × 100 | `4.4 km` off a 120 m floor. Absurd |
| (d) both ÷ 100 | the *sign* is invariant under a positive scale factor; gaps become 7.4 m / 29.4 m. **No scalar reconciles them** |

⛔ **The decisive argument is structural, not arithmetic.** `PlayerStart_1`'s triple and
`ParkWall_W0`'s triple are **byte-identical records in the same export blob of the same file,
21 KiB apart** (§2.3). A 100× frame error cannot produce two records of one kind, in one
container, whose values agree to the centimetre on a coordinate the plan derived by a
completely separate route (probe bounds × 100). One frame. It is centimetres.

### 2.6 The park's player position is not even constant — and the fall is the proof

Cross-sweep of every `player=(…)` in 232 logs, attributed by the map name each log asserts:

| Population | Position | Occurrences | What it is |
|---|---|---|---|
| Park, unattended PIE | `(−2500, 4400, 100)` | **103**, 30 logs, 01-10→05-10 | the spawn. Includes the whole `soakpie_arm1` soak set |
| Park, scripted death runs | `(−1717, 1983, 101)` | 12, 4 logs (`runI/runJ`) | something teleports him. **UNVERIFIED what.** Note `−1717` is *inside* `PARK_X0` — this is not the spawn |
| Park, pre-`d0fe322` | `(0, 0, 0)` | thousands | **no `PlayerStart` existed**; this is the void |
| Park, walking **west** | `(−4090, 4400, 101)` → `(−5825, 4400, 101)` → `(−6462, 4400, −442)` → `(−7953, 4400, −10829)` → `(−8282, 4400, −14142)` → `(−27251, 4400, −445819)` | 17, 5 logs | **he walks off the world.** `y` stays 4400; only `x` moves |

⛔ **This is the strongest consequence evidence and it is in logs nobody has read for this.**
`pie_L_ParkNight_204938.log`, `pie_L_ParkNight_195118.log`, `pie_L_ParkNight_223254.log`,
`w4_pie_night.log`, `pie_w9reverb_045626.log`.

It also **independently pins the ground's half-extent to ≈6000 cm**, by triangulation on the
fall: standing at `x = −5825` (`z = 101`), fallen by `x = −6462` (`z = −442`). The floor edge is
between them, at ≈ `x = −6000` — which is exactly `120 000/2`. Two unrelated instruments, one
answer.

### 2.7 ⛔ The tests are anchored on the marker the game does not use

`Source\GrandpaNight\Tests\GameplayParkTests.cpp:45-46`

```
//   PlayerStart_0 (2100, -2100)      art_pass_park_v2.py:251
//   TargetPoint_0  (-2100, -2100)    art_pass_park_v2.py:252
```

and `:160-161` hard-code it as the class constants `PlayerStartX = 2100.0f`,
`PlayerStartY = -2100.0f`. `:890` then computes the level's objective distance from it.

⛔ **So the file that calls `X[−1760..1760] Y[−1110..1460]` "the playable envelope"** (`:37`,
`:50-53`) **is measuring an envelope and an objective that the shipped game never uses.** The
suite is green *and* the anchor is wrong. That is §3 trap 8 of `AGENTS.md` again — a
characterisation test that is faithful to a plan the level has since diverged from.

---

## 3. ⛔ The consequence — and it is worse than "the wall is decorative"

Measured against the ring's **inner faces** (`PARK_X0/X1/Y0/Y1`):

| Actor | Position | vs inner faces |
|---|---|---|
| **Player (spawn)** | `(−2500, 4400, 100)` | **740 cm WEST, 2940 cm NORTH** |
| `PlayerStart_1` (on disk) | `(−2500, 4400, 124)` | 740 W, 2940 N |
| `BP_Threat_C_0` (on disk) | `(−2500, 1500, 116)` | **740 cm WEST, 40 cm NORTH** |
| Threat, 4 logged coords | `(−2500,1816) (−2711,2036) (−1233,2810) (−3458,1897)` | **4/4 outside**; 356–1350 cm N, up to 1698 cm W |
| `PlayerStart_0` (on disk) | `(2100, −2100, 200)` | 340 cm EAST, 990 cm SOUTH — **in the apron, 250 cm inside the chain fence at `y = −2350`** |

> **Precision note on the briefed figures.** "2900 cm north, 700 cm west" is correct **against
> the wall centreline** (`±1800`, `+1500`). Against the **inner faces** — which is the boundary
> a player actually meets — it is **2940 cm north and 740 cm west.** Both are right; they are
> different lines and the report should say which.

Ring centre `(0, 175)`, half-diagonal `2179 cm`. The player is **4909 cm** from the centre —
**2.25× the ring radius.** The antagonist spawns **40 cm outside his own wall** and then walks
1000–1700 cm further out.

**Four shipped-quality defects follow, and they are not speculative:**

1. **The park has no boundary where it is played.** Every authored feature — 17 wall segments,
   the gate, 6 fence panels, 24 treeline actors — sits within `x ±2500`, `y −2350..+2500`. The
   playable region is the **north-west quadrant, unbounded**. A 1979 Soviet municipal park with
   no edge is a greybox with a wall in the wrong place.
2. **The floor ends.** The ground is 120 m; the playable area starts 44 m north of the ring's
   centre and runs **35 m west before the edge**, then nothing. **The logs already contain him
   falling to `z = −445 819`** (§2.6). This is not a theoretical hazard.
3. **The threat's home base is outside his own enclosure,** so `AI-and-npc` navmesh reasoning
   (`docs/topic/ai-and-npc.md`), the 400 cm no-plant disc at `(-2500,1500)`
   (`art_pass_park_v2.py:253-254`) and the wander radius all describe a disc that pokes through
   a wall.
4. **The hiding mechanic has nothing to hide behind.** Cover inside the ring is gazebo,
   carousel, statue, benches, planters; cover outside it is bare 120 m floor. ⛔ The
   hiding mechanic is **UNVERIFIED as existing at all** — I have no evidence it is implemented,
   only that it is claimed in `AGENTS.md` §4 and `GDD.md`.

**Bonus, and it is the reason `PlayerStart_0` should be deleted rather than moved:** the level's
stated design intent is *"why `L_ParkNight` needs a gate and not a timer"* — a 42 m walk from
`(2100, −2100)` to `TargetPoint_0 (−2100, −2100)` through the gate (`GameplayParkTests.cpp:890-902`).
The shipped spawn makes that walk **6512 cm**, and the straight line between them **crosses the
south wall at `x = −2158` and the north wall at `x = −2322`**, i.e. it goes *through* masonry
outside the ring's `x` span. The gate is not on the route any more. **`PlayerStart_0` is the
design; `PlayerStart_1` is the accident that displaced it.**

---

## 4. Which account is true — the ruling

**The shipped geometry is built in one centimetre frame, centred near the world origin, with
the floor at `z ≈ 18–20` and a 120 m square extent. The `ParkWall_*` ring, the fence, the
gate, the moss strips, `BP_Threat_C_0`, `TargetPoint_0` and BOTH `PlayerStart` actors are all
in that same frame, at the coordinates the plan states.**

**The runtime spawns the player at `PlayerStart_1` = `(−2500, 4400, 124)`, which is outside
the ring by 740 cm west and 2940 cm north, and 1900 cm beyond the outer treeline.**

Precedence applied, as briefed:

1. **Engine `UEDPIE_0_L_ParkNight` + logged player transform** → the spawn. Wins outright.
2. **Census** → counts only (`PlayerStart` = 2). ⛔ Its 339 property-read errors void its
   coordinate content.
3. **`.umap` byte scan** → the ring and both starts, 23/23 + 2/2, with a byte-shape control.
4. **Plan document** → last, and only to *name* things the file already proved.

⛔ **Never invert 4 over 1.** That inversion is the whole origin of this contradiction: a plan
written to match a probe of a level that had no `PlayerStart` inherited a marker that the game
has never used.

---

## 5. The refuted premises, carried forward correctly

| Prior claim | Verdict |
|---|---|
| `ParkWallLamp` exists | **FALSE.** 0 ASCII occurrences in all four `.umap`s |
| the park has no walls | **FALSE.** 17 `ParkWall_*` + 6 `AAA_Chain_*` + `SM_large_iron_gate`, 23/23 located |
| the park has buildings | **TRUE.** 0 occurrences of `building`/`kiosk`/`pavilion`. The gazebo is the largest roofed volume |
| the plan is the play space | **FALSE.** It describes `PlayerStart_0`, which the game does not use |
| the ring encloses the play space | **FALSE**, by 740 W / 2940 N |
| a 100× frame error reconciles it | **FALSE**, four ways (§2.5) |

---

## 6. Instrument ledger — every zero above is a proven zero

| Instrument | Control | Verdict |
|---|---|---|
| `f64` byte search, wall constants | 17/17 known-positive wall coords found; `ParkWall` ASCII 19 | **PROVED** |
| `f32` byte search, same | 0/17 — proves `FVector` is `double` in UE5 here | **PROVED** (as a negative) |
| record-shape signature | known-good `ParkWall_W0`/`AAA_Chain_01` byte-identical preamble | **PROVED** |
| unit-quaternion test | **failed on all 12 known-good actors** | **DISCARDED — zero power in this format** |
| `.umap` name counts | `ParkWall` 19, `AAA_Chain` 6, `AAA_Treeline` 23 read as expected | **UPPER BOUND** — a name table keeps every name ever referenced. Used only for `ParkWallLamp = 0` across four files, where a phantom would have had to be *deleted* to read zero |
| `park_census.json` locations | 164 `"loc": []`, 0 non-empty, 339 read errors | **VOID for coordinates** |
| `v_park.json` | 603 021 B vs 666 675 B measured; its own mtime 3 h 31 m older | **STALE — different file** |
| Log cross-sweep | 232 files, 3 other maps attributed (`L_FactoryNight` `(5600,−5600,89)`, `L_HomeDawn` `(700,400,334)`/`(−94,−10,80)`, `L_TowerNight` `(0,554,62)`) | **PROVED** — the instrument distinguishes maps |

⛔ **Not used, and not evidence:** `find_actors(name=…)` (LABEL filter), `line_trace_single`
(null 0/5 here), `find_path_to_location_synchronously` (0/840), `get_can_ever_affect_navigation`
(absent in 5.8 Python), `get_bounds()`-scale reasoning. **No editor was launched**, so every
item below is disk- or log-derived and nothing is editor-confirmed.

---

## 7. ⛔ The ONE blocking question for the engine lane

> **Run one `-ExecutePythonScript` on `L_ParkNight` that `load_level`s once, asserts the map
> name three ways, then makes a SINGLE pass over every level actor and emits JSON with:**
> **(a)** every `PlayerStart` and `TargetPoint`: label, `get_actor_location()`,
> `get_actor_rotation()`; **(b)** every actor whose `static_mesh` is `SM_ParkWall` /
> `SM_large_iron_gate` / an `AAA_Chain` mesh: `get_actor_location()` **and**
> `get_actor_bounds()`; **(c)** the `SM_Ground_Park_Geo` actor's `get_actor_bounds()`.

That single call closes every item still open here:

1. **`PlayerStart_0` vs `PlayerStart_1` attribution.** I have strong circumstantial evidence
   (§2.4) but attributed a triple to an actor by adjacency. One census settles it.
2. **Which start the engine selects, and whether `PlayerStart_0` is rejected for reachability
   or collision** — the only way to answer the mechanism question in §2.4 without guessing.
3. **The ring's true *world* bounds**, including each wall segment's real half-extent, so
   `WALL_HALF_CM = 40` stops being derived from the plan's own arithmetic and becomes a
   measurement.
4. **The ground's true extent**, confirming the `x = −6000` edge that §2.6 triangulated from a
   fall.
5. **Whether the north-west quadrant has any collision at all**, which decides defect #1 in §3.

⛔ **Why this must be one query and not five.** `EditorStartupMap` is the park already, but
`load_level` still has to be explicit and the map name asserted three ways — and per
`AGENTS.md` §3 trap 7, **load ONCE**; swapping worlds inside a slate callback produced
`EditorServer.cpp:1951 "World Memory Leaks"`. A single pass over one world is the only shape
that is both correct and cheap.

---

## 8. `UNVERIFIED` register

1. **Why the engine picks `PlayerStart_1`** — no `ChoosePlayerStart` override confirmed, no
   engine source on this machine. Mechanism unknown; **selection itself is not in doubt.**
2. **Whether `PlayerStart_0` is unreachable or merely deprioritised.**
3. **What moves the player to `(−1717, 1983, 101)`** in `runI/runJ_pie_death.log`. It is
   *inside* `PARK_X0` in x, which makes it look deliberate, not a spawn.
4. **The park floor's exact top `z`** — inferred as ≈18 from `InitCapsuleSize(34, 82)` and the
   `124 → 100` drop, not measured.
5. **Whether the hiding mechanic exists in code at all.**
6. **Every `.umap` number here is unauthenticated by an export-table parse.** I did not get the
   export table to parse (the `CustomVersionContainer` layout defeated me; `v_park.json` failed
   the same way). Attribution rests on the byte-shape control, which is strong but is not a
   name→offset join. **The blocking question in §7 replaces this.**
7. **The other three levels' spawn frames** are out of scope, though §2.6 gives their
   positions: Factory `(5600, −5600, 89)`, Home `(700, 400, 334)` and `(−94, −10, 80)`,
   Tower `(0, 554, 62)`. ⛔ Home has **two** — another multi-start case, unexamined.
8. **No render was taken and no eye was put on this.** §3 is a coordinate argument. It does not
   need a picture, but it has had none.

---

**Files read, none written:** `Content\GrandpaNight\Maps\L_ParkNight.umap` (scan only),
`_staging\build\art_pass_park_v2.py|.txt`, `_staging\w5_camcut_L_ParkNight_054040.log`,
`_staging\park_census.json`, `_staging\phaseb\v_park.json`, 232 logs under `_staging\` and
`Saved\Logs\`, `Source\GrandpaNight\Tests\GameplayParkTests.cpp`, `GNDawnGateTests.cpp`,
`GrandpaNightGameMode.cpp`, `GNCharacter.cpp`, `GNThreat.cpp`, `git show d0fe322`.