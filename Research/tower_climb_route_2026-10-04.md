# `L_TowerNight` — the climb route: vertical profile, the six gaps, three routes costed against THIS tower

**Date:** 2026-10-04
**Lane:** READ-ONLY analysis. **One file created: this one.** No build, no test run, no editor, no
`.uasset`, no `.umap`, no `Config/` edit. Engine source read at
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`.

**Read first, not re-derived:** `Research\tower_audit_2026-10-04.md` (864 lines, 12:36),
`Research\climb_mechanic_spec_2026-10-04.md` (879 lines, 12:23),
`Research\factory_second_floor_2026-10-04.md` (658 lines, 11:43). Their geometry work is used, not
repeated.

**Counting rules honoured:** `rg` never invoked (not installed); every line count via
`[System.IO.File]::ReadAllLines`, never `Measure-Object -Line`; every `file:line` below was
**re-read in this session**, none inherited. Four citations inherited from the briefs turned out to
be **stale** and are corrected in §7 — including one that changes the recommendation.

---

## 0. THE ANSWER, AND THE ONE FINDING THAT CHANGES IT

### 0.1 The six gaps need geometry — five of them, and the sixth needs a mechanic

| gap | rise | exceeds the 45 cm step? | by how much | what closes it |
|---|---|---|---|---|
| `114 → 240` | **126** | ✅ | **+81** | stair |
| `400 → 770` | **370** | ✅ | **+325** | stair |
| `800 → 1170` | **370** | ✅ | **+325** | stair |
| `1200 → 1592` | **392** | ✅ | **+347** | stair |
| `1592 → 1720` | **128** | ✅ | **+83** | stair |
| `1720 → 1960` | **240** | ✅ | **+195** | **ladder verb — a stair cannot fit** |

**Six of six exceed `AgentStepHeight = 45.000000`.** Not one is a navmesh-only gap: every one is a
real vertical void in the walkable surface.

### 0.2 ⛔ The finding: route (a) does not make `CHASE_2` winnable

**Five stairs close five gaps. The sixth cannot be a stair, and it is on the critical path to the
win.**

`SM_Tower_Tank.obj` (4 584 verts, Z **1712.00 … 1960.01**) is a **closed vessel**: a full interior
floor at **1720** (1 224 verts, ±340), a full face at **1960** (1 224 verts, ±340), and six wall
hoops between at **1780 / 1794 / 1840 / 1854 / 1900 / 1914** (192 verts each = a square ring at
±332). Interior clear height **240 cm**. There is **no hatch**: 743 hostable cells at z=1960 against
a full-footprint equivalent of 739.8, so the roof face is unbroken — a single 88 cm hatch would have
removed ~12 cells.

The player capsule is **164 cm** (`GNCharacter.cpp:43` `InitCapsuleSize(34.0f, 82.0f)`). A stair
rising inside a 240 cm vessel puts its upper treads at 1840 / 1880 / 1920, where the headroom to
the roof at 1960 is **120 / 80 / 40 cm** — a 164 cm capsule does not fit. **A stair is geometrically
impossible inside this tank.** The tank is a ladder-shaped problem and the ladder is already
authored: `Tower_Ladder_Z5_Z6`, `Loc z 1720`, Z scale **0.571429**, landing `1720 + 420 × 0.571429
= 1960.0`.

And it is mandatory, because the win gate is above it:

```
GrandpaNightGameMode.cpp:1644   if (Rule->EscapeHeightCm > 0.0f)
GrandpaNightGameMode.cpp:1646       if ((PlayerLoc.Z - ChaseOrigin.Z) >= Rule->EscapeHeightCm)
GrandpaNightGameMode.cpp:1502   ChaseOrigin = PlayerCharacter ? PlayerCharacter->GetActorLocation() : FVector::ZeroVector;
```

`ChaseOrigin` is the player's position **at chase start**, and `pie_L_TowerNight.log:3484` puts him
at `player=(0,554,62)`. So the win threshold is **z ≈ 2022, not 1960** — and the only surfaces above
1960 are 1980 / 1984 / 2000 / **2040** (all reachable by jump: gaps of 20 / 60 / 31 / 89 cm, every
one ≤ the 117.55 cm apex). **The tank top at 1960 is the only way onto any of them.**

**So: stairs alone = `CHASE_2_TowerClimb` still unwinnable. The ladder verb is not optional.**

### 0.3 Four of the six gaps are unjumpable at ANY `JumpZVelocity`

Route (c) is usually argued on taste. On this tower it is arithmetic, and it fails harder than the
brief assumed. To land on a surface `h` above, a jump needs `h + 164` cm of vertical space (the
capsule's feet rise `h`, its head rises `h + 164`). On this tower **the available headroom above
each "from" surface equals the rise itself**, because the decks are stacked with nothing between:

| gap | rise | headroom available | space a jump needs | verdict |
|---|---|---|---|---|
| `400 → 770` | 370 | **370** (deck Z2's lowest band, `SM_TowerDecks` 220×500, sits directly over the 560×560 Z1 plate) | **534** | ⛔ impossible |
| `800 → 1170` | 370 | **370** (same geometry one pitch up) | **534** | ⛔ impossible |
| `1200 → 1592` | 392 | **392** (`SM_TowerShaft` 1000×1000 covers the 560×560 Z3 plate in plan) | **556** | ⛔ impossible |
| `1720 → 1960` | 240 | **240** (the tank's own interior) | **404** | ⛔ impossible |

**Raising the jump does not make these pass. It makes the player's head hit the deck above.**

### 0.4 Three premises in the brief are stale or wrong

| premise | verdict |
|---|---|
| "`GNNavProbeExtentCm = 200.0f` is a **uniform cube**, so a deck goal projects DOWN and Grandpa reports success ~500 cm below the player" | ⛔ **REFUTED, and already fixed in source.** `GNThreat.cpp:229` now declares `GNNavProbeVerticalSnapCm = 200.0f` and `:710-711` passes `FVector(GNNavProbeExtentCm, GNNavProbeExtentCm, GNNavProbeVerticalSnapCm)`. `GNThreat.cpp` mtime **13:23:33**, i.e. **47 min after** the climb spec was written. §7.2 |
| "A real PIE run ended `outcome=LosesHim`" — implying the climb is unwinnable | ⚠ **The string is real; the inference is not.** `pie_L_TowerNight.log:3484` reads `player=(0,554,62)` — a player who **never moved** — and `contact=3288cm` against `LoseDistanceCm = 3000` for `outOfContact=2.00s`. The beat ended on the **out-of-contact** rule, not on the climb. §7.3 |
| "`GNThreat.cpp:694 JumpZVelocity = 0.0f`" | ⚠ **Stale pointer.** It is **`GNThreat.cpp:848`** today. §7.1 |

---

## 1. THE VERTICAL PROFILE

### 1.1 The instrument, and what it does and does not see

`_staging\build\gameplay_tower.py`, **930 lines**, phase `"A (no editor, no UBT)"`, output
`_staging\build\gameplay_tower_report.json` (230 529 B, 11 274 lines, **generated
2026-09-30T18:12:00Z**, file mtime **2026-09-30 23:12**).

Its own caveats, quoted (`gameplay_tower_report.json:14-19`):

> `:15` *"This is a GEOMETRIC UPPER BOUND on the navmesh, not the navmesh. It models flat up-facing
> surfaces, the agent radius and the agent step height, and nothing else."*
> `:16` *"A link this script CANNOT find is very likely really absent. That is the direction this
> instrument is trusted in."*

**That second line is what makes this report's use of it legitimate.** I need **absences**, and
absence is the direction this instrument is trusted in.

Two structural facts about it, both re-read this session:

- **`stage2_levels` (`gameplay_tower.py:301-334`) accepts only UP-FACING triangles** —
  `:324` `if nz / length < up_tol: continue` with `up_tol=0.7`, i.e. any face steeper than ~45.57°
  from horizontal is discarded outright. **So every "level" below is a genuine up-facing surface and
  not a ceiling underside.** This is what lets §2 call them floors.
- **`stage4_links` (`gameplay_tower.py:476-506`) links two levels only when they OVERLAP IN PLAN
  within `step_height`** — `:487` `if dz > step_height: break`, `:498` `overlap = a["cells"] & shifted`.
  A pure-geometry 2D test. **It calls no engine navigation API at all**, which is why it is the
  acceptance instrument in §6 and not one of the three banned ones.

### 1.2 Every hostable level, 56 of 568, with its plan extent and source mesh

`levels_with_hostable_area = 56`, re-counted from the JSON this session with `hostable_cells > 0`:
**56.** ✅ instrument agrees with its own report.

| Z (cm) | hostable cells | plan origin (X,Y) | span X×Y | source mesh |
|---|---|---|---|---|
| 0.00 | 559 | (−300, −300) | 600×600 | `SM_Tower_Plinth` |
| 0.01 | 898 | (−580, −480) | 1160×960 | `SM_TowerPumpHall` |
| 6.00 | 559 | (−300, −300) | 600×600 | `SM_Tower_Plinth` |
| 8.01 | 39 / 39 / 112 | (0,−100) / (−150,−100) / (10,−106) | 300×200 / 300×200 / 280×212 | `SM_Tower_CableTray`, `SM_Tower_SignPlate`, `SM_Tower_CableTray` |
| 10.01 | 1 | (−45, −45) | 90×90 | `SM_Tower_AntennaMast` |
| 11.00 | 643 | (−4000, −4000) | 8000×8000 | `SM_Tower_Ground` |
| 12.01 | 79 / 69 | (−150,−100) / (10,−96) | 300×200 / 280×192 | `SM_Tower_SignPlate`, `SM_Tower_CableTray` |
| 22.01 | 616 | (−289, −289) | 578×578 | `SM_Tower_Plinth` |
| 40.01 | 105 / 14 | (−150,−150) / (−128,−128) | 300×300 / 256×266 | `SM_Tower_VentLouvre` |
| 70.01 | 35 | (0, −96) | 300×192 | `SM_Tower_CableTray` |
| 103.00 | 52 | (−80, −80) | 160×160 | `SM_Tower_Gauge` |
| 110.01 | 14 | (0, −50) | 300×100 | `SM_Tower_ConduitRun` |
| **114.00** | **589** | **(−300, −300)** | **600×600** | **`SM_Tower_Plinth`** |
| 120.00 | 79 | (0, −65) | 300×130 | `SM_Tower_ConduitRun` |
| **240.01** | **1809** | **(−580, −510)** | **1160×1020** | **`SM_TowerPumpHall`** |
| 270.01 | 1148 | (−580, −510) | 1160×1020 | `SM_TowerPumpHall` |
| 276.01 | 2004 | (−580, −510) | 1160×1020 | `SM_TowerPumpHall` |
| 302.01 | 546 | (−290, −290) | 580×580 | `SM_TowerShaft` |
| 370.01 | 148 | (30, −250) | 220×500 | `SM_TowerDecks` |
| 396.01 | 546 | (−290, −290) | 580×580 | `SM_TowerShaft` |
| **400.01** | **280 / 74 / 74** | **(−280,−280) / (−102,−220) ×2** | **560×560 / 204×440 ×2** | **`SM_TowerDecks`** |
| 415.01 | 341 | (−282, −280) | 367×560 | `SM_TowerDecks` |
| **770.01** | **148** | **(30, −250)** | **220×500** | **`SM_TowerDecks`** |
| 796.01 | 546 | (−290, −290) | 580×580 | `SM_TowerShaft` |
| **800.01** | **280 / 74 / 74** | **(−280,−280) / (−102,−220) ×2** | **560×560 / 204×440 ×2** | **`SM_TowerDecks`** |
| 815.01 | 341 | (−282, −280) | 367×560 | `SM_TowerDecks` |
| **1170.01** | **148** | **(30, −250)** | **220×500** | **`SM_TowerDecks`** |
| 1196.01 | 546 | (−290, −290) | 580×580 | `SM_TowerShaft` |
| **1200.01** | **280 / 74 / 74** | **(−280,−280) / (−102,−220) ×2** | **560×560 / 204×440 ×2** | **`SM_TowerDecks`** |
| 1215.01 | 341 | (−282, −280) | 367×560 | `SM_TowerDecks` |
| **1592.01** | **1441 / 611** | **(−500, −500)** | **1000×1000** | **`SM_TowerShaft`, `SM_TowerDecks`** |
| 1596.01 | 546 | (−290, −290) | 580×580 | `SM_TowerShaft` |
| 1600.01 | 1 | (−500, −500) | 1000×1000 | `SM_TowerDecks` |
| **1720.00** | **572** | **(−340, −340)** | **680×680** | **`SM_Tower_Tank`** |
| 1720.01 | 11 | (−50, −300) | 100×200 | `SM_TowerDecks` |
| **1960.00** | **743** | **(−340, −340)** | **680×680** | **`SM_Tower_Tank`** |
| 1980.00 | 309 | (−50, −437) | 490×873.9 | `SM_TowerRoofDeck` |
| 1980.01 | 191 | (440, −60) | 2200×120 | `SM_TowerBridge` |
| 1984.01 | 1063 | (−436, −423.7) | 859.7×859.7 | `SM_TowerRoofDeck` |
| 2000.01 | 34 | (−80, −380) | 160×160 | `SM_TowerRoofDeck` |
| 2040.01 | 12 | (−407, −52) | 104×104 | `SM_TowerRoofDeck` |
| 2071.01 | 23 | (−269.7, 219.5) | 105×109.9 | `SM_TowerRoofDeck` |
| 2160.01 | 132 / 111 | (−130,−130) / (−110,−130) | 260×260 / 240×260 | `SM_TowerRoofDeck` |
| 2170.01 | 50 | (−130, −130) | 260×260 | `SM_TowerFinial` |

**Total vertical extent of the walkable surface: 0 → 2170 cm.**

### 1.3 Deck pitch, re-derived — and it is 400, except that 30 of each 400 is already a step

The four mid-tower deck plates are `SM_TowerDecks` at **400.01 / 800.01 / 1200.01** and the fourth
deck at **1592.01**. Pitch: `400 → 800 = 400.00`, `800 → 1200 = 400.00`, `1200 → 1592 = 392.00`
(the fourth deck sits 8 cm low).

**The stair-relevant number is not 400.** Each deck's lowest band is the **220×500 walkway at 30 cm
below its own plate** (770 vs 800; 1170 vs 1200). So the rise a stair must actually climb is
**370 cm, not 400** — and the remaining 30 cm back to the plate is a **free step** (30 ≤ 45).

### 1.4 All fifteen gaps, and the six that matter

`gaps_total = 15`, `gaps_player_cannot_clear = 6`, `worst_shortfall_cm = 274.4`.

**Positive control before I trust this array:** I independently rebuilt it from `ladder_islands`
using `stage7_gaps`' own rule (`gameplay_tower.py:635` `gap = upper["from_z"] - lower["to_z"]`,
`:643` `"player_clears": player_apex > gap`). Sorted the 28 islands by `from_z`, took consecutive
pairs, dropped non-positive gaps. Result: **15 gaps, 8 / 3 / 1 / 28 / 74 / 126 / 68 / 370 / 370 /
392 / 128 / 240 / 60 / 31 / 89 — identical, in order, to the shipped `gaps` array.** ✅

| # | from | to | rise | player apex 117.6 | clears? | shortfall |
|---|---|---|---|---|---|---|
| 1 | 0 | 8 | 8 | 117.6 | ✅ | — |
| 2 | 8 | 11 | 3 | 117.6 | ✅ | — |
| 3 | 11 | 12 | 1 | 117.6 | ✅ | — |
| 4 | 12 | 40 | 28 | 117.6 | ✅ | — |
| 5 | 40 | 114 | 74 | 117.6 | ✅ | — |
| **6** | **114** | **240** | **126** | 117.6 | ⛔ | **8.4** |
| 7 | 302 | 370 | 68 | 117.6 | ✅ | — |
| **8** | **400** | **770** | **370** | 117.6 | ⛔ | **252.4** |
| **9** | **800** | **1170** | **370** | 117.6 | ⛔ | **252.4** |
| **10** | **1200** | **1592** | **392** | 117.6 | ⛔ | **274.4** ← worst |
| **11** | **1592** | **1720** | **128** | 117.6 | ⛔ | **10.4** |
| **12** | **1720** | **1960** | **240** | 117.6 | ⛔ | **122.4** |
| 13 | 1980 | 2040 | 60 | 117.6 | ✅ | — |
| 14 | 2040 | 2071 | 31 | 117.6 | ✅ | — |
| 15 | 2071 | 2160 | 89 | 117.6 | ✅ | — |

**Six exceed `AgentStepHeight = 45.000000`** (`DefaultEngine.ini:896`). Excesses: **+81, +325, +325,
+347, +83, +195 cm.** Note that gaps 7 and 13–15 are *jump-clearable* — so once the six are closed
the remaining vertical circulation is free, and **the whole tower becomes one connected climb from
z=0 to z=2170.**

---

## 2. THE SIX UNCLEARABLE GAPS, CLASSIFIED

### 2.1 The gaps array carries no XY — and where each gap actually is in plan

⛔ **`gameplay_tower_report.json`'s `gaps` entries have only `from_z`, `to_z`, `gap_cm`,
`player_apex_cm`, `player_clears`, `player_shortfall_cm`, `threat_apex_cm`, `threat_clears`. There is
no X, no Y and no source mesh.** Same for `links` (`from_z`, `to_z`, `rise_cm`, `overlap_cells`) and
for `ladder_islands` (`from_z`, `to_z`, `levels`, `hostable_cells`).

So the brief's request for "its XY position" cannot be answered from the gaps array. It **is**
answerable from the `levels` array, which carries `origin`, `span_x`, `span_y` and `sources` per
level — and that is what §2.2 uses: each gap's plan footprint is the **XY overlap of its two bounding
hostable levels**, which is also exactly the region a stair must occupy.

### 2.2 Gap by gap

**Gap 6 — `114 → 240`, rise 126 cm.** Lower: `SM_Tower_Plinth`, **600×600 at (−300,−300)**, 589
hostable cells — the plinth's top face. Upper: `SM_TowerPumpHall`, **1160×1020 at (−580,−510)**,
1 809 cells. Overlap: the plinth lies wholly inside the hall's footprint, so the overlap is the whole
**600×600 plinth**.
*What is there:* `SM_TowerPumpHall.obj` has **zero vertices** with |x| ≤ 290 and |y| ≤ 290 above
z = 120 — the hall has a **hollow 500 cm core** (matching `tower_audit` §3.3's "500 cm clear core").
Its z-bands are −20 / −18 / −14 / −10 / −9 / −8 / −6 / −2 / 0 / 1 / 2 / 228 / 240 / 244 / 250 / 252 /
268 / 270 / 276, so 240 / 270 / 276 are the **tops of the hall walls**, not a ceiling over the
plinth. The void is open.
**Classification: needs a stair.** 126 cm in an open volume with ≥162 cm of headroom.

**Gap 8 — `400 → 770`, rise 370 cm.** Lower: `SM_TowerDecks` **560×560 at (−280,−280)** (280 cells)
plus two 204×440 bands at (−102,−220). Upper: `SM_TowerDecks` **220×500 at (30,−250)** — the deck-Z2
walkway, 148 cells. Overlap: **X ∈ [30, 250], Y ∈ [−250, 250]** (the walkway sits inside the plate's
plan). *What is there:* the shaft's 580×580 skin and the deck's own structure.
**Classification: needs a stair**, inside the shaft's 500 cm clear core.

**Gap 9 — `800 → 1170`, rise 370 cm.** Byte-identical geometry one pitch up.
**Classification: needs a stair.**

**Gap 10 — `1200 → 1592`, rise 392 cm.** Lower: `SM_TowerDecks` **560×560 at (−280,−280)**. Upper:
`SM_TowerShaft` **1000×1000 at (−500,−500)** (1 441 cells) + `SM_TowerDecks` 1000×1000 (611).
Overlap: the **entire 560×560 plate**. *What is there:* deck Z4, a full 1000×1000 plate — the widest
landing in the tower.
**Classification: needs a stair.**

**Gap 11 — `1592 → 1720`, rise 128 cm.** Lower: deck Z4 at 1592. Upper: `SM_Tower_Tank` **680×680
at (−340,−340)**, 572 cells. Overlap: **X,Y ∈ [−340, 340]**. *What is there:* the tank's underside
plate at z=1712 and its interior floor at 1720.
**Classification: needs a stair** onto the tank floor.

**Gap 12 — `1720 → 1960`, rise 240 cm.** Lower: `SM_Tower_Tank` **680×680 at (−340,−340)**, 572
cells. Upper: `SM_Tower_Tank`, same footprint, 743 cells. Overlap: the **entire 680×680**.
*What is there:* the tank's own interior — six wall hoops at 1780 / 1794 / 1840 / 1854 / 1900 / 1914
and a **solid** face at 1960.
**Classification: needs the LADDER VERB. A stair cannot fit.** Headroom over a tread at 1840 is
120 cm against a 164 cm capsule. §0.2.

### 2.3 The ladder contributes exactly nothing to the navigation graph — proved

ⓔ **138 levels in the report name a ladder mesh in `sources`. Every one has `hostable_cells = 0`
and `too_thin_for_agent = true`.** Six distinct ladder actors, `SM_TowerLadder_11` … `_16`, rungs at
a **30 cm** pitch (e.g. z = 32, 62, 92, 122, 152, 182, 212, 242 … for `_11`), rung faces spanning
**54×4 cm** and **73.9×40.9 cm** at the landings.

The report's own `ladder_can_host_agent: false` (`gameplay_tower_report.json:32`) with
`ladder_footprint_cm: [73.9, 70.0]` (`:33-36`) and `agent_diameter_cm: 88.0` (`:21`) is therefore
not a config claim — it is **138 measured zero rows.** And the 15 meshes that *do* contribute
hostable area are: `SM_TowerPumpHall` (4 levels, 5 859 cells), `SM_TowerShaft` (6, 4 171),
`SM_TowerDecks` (18, 3 374), `SM_Tower_Plinth` (4, 2 323), `SM_TowerRoofDeck` (7, 1 684),
`SM_Tower_Tank` (2, 1 315), `SM_Tower_Ground` (1, 643), `SM_Tower_CableTray` (4, 255),
`SM_TowerBridge` (1, 191), `SM_Tower_VentLouvre` (2, 119), `SM_Tower_SignPlate` (2, 118),
`SM_Tower_ConduitRun` (2, 93), `SM_Tower_Gauge` (1, 52), `SM_TowerFinial` (1, 50),
`SM_Tower_AntennaMast` (1, 1). **No ladder.**

**So widening `SM_TowerLadder` to 88 cm would not fix the navigation graph either** — it would only
give it rungs to stand on. The climb verb is what makes a ladder traversable, and Recast will never
walk one.

---

## 3. THREE ROUTES, COSTED AGAINST THIS TOWER

### 3.1 (a) Add geometry — five stairs, sized, in centimetres at scale 1

**Units: 1 UE unit = 1 cm, actor scale 1.0.** The tower is 100 % centimetre regime
(`tower_audit` §6.2, `Tower_Decks` world Z 1481.0 == `SM_TowerDecks.obj` span 1481.00).

**Constraints, all from `DefaultEngine.ini:896` re-read today (898 lines, `:895`
`!SupportedAgents=ClearArray`):** riser ≤ `AgentStepHeight` **45.000000**; pitch ≤ `agent_max_slope`
**44.000000**; headroom ≥ `AgentHeight` **192.000000**.

**Precedent, reused exactly:** `factory_second_floor_2026-10-04.md:276-278` measures the factory's
modelled flight at **rise 520 / run 577.5 / pitch 42.0° / riser 37.143**, and `:389` gives the mesh
`SM_FactoryFloor2_Stair  2652 verts / 884 tris / 658.9 × 591.9 × 645.9`. 42.0° leaves **2° of margin**
under 44 rather than sitting on the limit, and that is the number to copy.

| gap | rise | risers | riser | going | run | tread | pitch | **mesh bbox X × Y × Z (cm)** |
|---|---|---|---|---|---|---|---|---|
| 114 → 240 | 126 | 4 | **31.500** | 35.00 | 140.0 | 60 | 41.99° | **140 × 60 × 146** |
| 400 → 770 | 370 | 10 | **37.000** | 41.10 | 411.0 | 67 | 41.99° | **411 × 67 × 390** |
| 800 → 1170 | 370 | 10 | **37.000** | 41.10 | 411.0 | 67 | 41.99° | **411 × 67 × 390** |
| 1200 → 1592 | 392 | 11 | **35.636** | 39.60 | 435.6 | 65 | 41.98° | **436 × 65 × 412** |
| 1592 → 1720 | 128 | 4 | **32.000** | 35.50 | 142.0 | 61 | 42.03° | **142 × 61 × 148** |
| 1720 → 1960 | 240 | — | — | — | — | — | — | ⛔ **IMPOSSIBLE — §0.2** |

Every riser is ≤ 45 with ≥ 5 cm of margin (worst: 37.000, **8.0 cm** of margin). Going =
`riser / tan 42°`, `tan 42° = 0.900404`. Headroom is satisfied by a wide margin: deck-to-deck
structure is 370–392 cm apart and the agent is 192 cm.

⚠ **`tread = ceil(going + 25)` is not decoration — it is what makes the offline instrument in §6
able to see the flight.** `stage4_links` intersects 25 cm grid cell sets, so consecutive treads must
share **at least one full cell** in plan or no link is recorded, even though Recast would connect
them anyway through `walkableClimb`. See §6.4.

**Cost — geometry only:** a parametric generator in the shape of `gen_factory_floor2.py` (5 flights
from one function), **2.5–3.5 h**; a `verify()` that recomputes riser, going, pitch, headroom and
the plan overlap from the written `.obj`, the way the factory's does, **1–1.5 h**; import + place,
**1 editor lane**; rebake + PIE, **1 editor lane**. **Total ≈ 4–5 h of scripting + 2 editor lanes,
and it closes 5 of 6 gaps.**

**What it does not do:** the tank. And because the tank is the only way onto the roof deck
(§0.2), **five stairs leave `CHASE_2_TowerClimb` unwinnable.**

### 3.2 (b) The ladder verb — the climb spec's 19–34 h, confirmed and adjusted

**The spec's seam, re-derived in engine source this session.** All its engine citations check out:

| what | citation | text |
|---|---|---|
| the mode enum | `EngineTypes.h:1015-1045` | `:1039 MOVE_Flying` *"Flying, ignoring the effects of gravity"*; `:1042 MOVE_Custom` *"User-defined custom movement mode, including many possible sub-modes."* |
| the switch | `CharacterMovementComponent.h:1276` | `ENGINE_API virtual void SetMovementMode(EMovementMode NewMovementMode, uint8 NewCustomMode = 0);` |
| the sub-mode slot | `CharacterMovementComponent.h:238` | `uint8 CustomMovementMode;` |
| the hook to override | `CharacterMovementComponent.h:2007` | `ENGINE_API virtual void PhysCustom(float deltaTime, int32 Iterations);` |
| the speed cap | `CharacterMovementComponent.h:291` | `float MaxCustomMovementSpeed;` |
| the other Phys\* | `:1663 PhysFalling`, `:1995 PhysWalking`, `:1998 PhysNavWalking` | — |

**`MOVE_Custom` + `PhysCustom` is the correct choice and the spec's reasoning holds**: `MOVE_Flying`
still runs the full 3D collision sweep, so a climbing pawn would collide with the rungs; `MOVE_Swimming`
needs a volume; `MOVE_NavWalking` needs a ladder navmesh that will not exist. There is **no engine
`CMOVE_*` enum** — `CMOVE_` is **0** in `CharacterMovementComponent.h` and **0** across all 74
project sources — so the project would define its own `uint8`.

**The spec's four answers, unchanged and confirmed:**
- **Trigger volume** — its own actor per ladder, not a component on the mesh. **6 placements on the
  tower, not 7** (the factory's count): `Tower_Ladder_Z0_Z1` … `Z5_Z6`.
- **Who owns the pawn** — `AGNCharacter`, unchanged. The pawn creates and owns its own mapping
  context: `GNCharacter.cpp:172`
  `UInputMappingContext* IMC = CreateDefaultSubobject<UInputMappingContext>(TEXT("GNRuntimeIMC"));`
  The codebase's stated principle is one owner per fact — `GNCharacter.cpp:687-688` *"It writes no
  cvar and holds no copy of 'is the menu open' … a second copy here would be a second owner."*
  And `GNVerbDriver.h:160-162` states the contract a climb must honour: *"Every row is one public
  `AGNCharacter` call; there is no verb here that the player cannot also press."* The verb enum is
  `GNVerbDriver.h:179-204`, **16 enumerators / 11 player-facing verbs, none of them a climb.**
- **Fall bookkeeping** — `OnMovementModeChanged` keys on `IsFalling()` and a custom mode is not
  falling, so `FallStartZ` needs an explicit decision, not an omission.
- **Navmesh** — must not touch it for the player. §4.

**Cost: the spec's 19–34 h is CONFIRMED as the right order of magnitude, adjusted to 20–37 h** on
three deltas specific to this tower:

| delta | effect |
|---|---|
| **6** ladder volumes, not 7 | **−0.5 h** |
| ⛔ **`ATriggerVolume` = 0, `TriggerBox` = 0, `OnComponentBeginOverlap` = 0** across all 74 project sources (controls `EGNVerb` = 134, `GNIA_` = 25, both non-zero). The ladder trigger would be the **project's first overlap-driven system** — no precedent to copy. | **+1–2 h** |
| ⛔ **Uncosted by the spec: the climbing capsule must not collide with its own ladder.** `SM_TowerLadder` is **73.94 cm** wide against an **88 cm** capsule. A `MOVE_Custom` climb still sweeps collision, so either the ladder mesh needs its collision disabled / set to a non-blocking channel, or `PhysCustom` must ignore it. **The ladder's collision setup is `UNVERIFIED` — I have no editor and `get_simple_collision_count` / `get_convex_collision_count` are banned instruments (§6.1).** | **+1–2 h** |

**What it buys that stairs do not:** it closes **all six** gaps at once, because the ladder chain is
already continuous — `_11` 0→420, `_12` 400→820, `_13` 800→1220, `_14` 1200→1620, `_15` 1600→1720,
`_16` 1720→1960, **each overlapping the next by 20 cm**. It needs **zero new geometry**, and it
makes six already-placed actors mean something instead of being a 74 cm-wide piece of scenery.

### 3.3 (c) Raise `JumpZVelocity` — the value, and why it is worse than "bad for pacing"

**The arithmetic, from `ACharacter`'s own jump.** `GNCharacter.cpp:113`
`GetCharacterMovement()->JumpZVelocity = 480.0f;`, gravity 980 cm/s²
(`CharacterMovementComponent.cpp:677 GravityScale = 1.f`, engine `BaseEngine.ini:3407
DefaultGravityZ=-980.0`, and the project's ini has **zero** `Gravity` lines against that
control). Apex `= v²/2g`.

**Clearing the worst gap (274.4 cm):**

```
v0 = sqrt(2 * 980 * 274.4) = sqrt(537 824) = 733.36 cm/s      (shipped 480, ratio 1.528x)
apex 274.4 cm | airtime 1.4967 s | walk-jump 359.2 cm | sprint-jump 598.7 cm
```

**And it still does not work.** §0.3: four of the six gaps need more vertical space than exists
above them. 733.36 cm/s buys a 274.4 cm apex — and on gap 8 the available headroom is 370 cm, so the
player needs 534 cm of space to land on a surface 370 cm up and there is 370. **The head, not the
feet, is the limit.**

Two further nails, both the project's own:

- **`GameplayTowerTests.cpp:1228-1229` already asserts the window is EMPTY** —
  `FloorV0 = 496.95f` (clears the 126 cm gap), `CeilingV0 = 490.00f` (keeps the documented 240 cm
  Z7 ladder gate shut at a walk), `:1236` `FloorV0 > CeilingV0`. 733.36 is 1.50× over that ceiling.
  **And the arithmetic is right:** my independently computed `sqrt(2*980*126)` = **496.95**, matching
  the test exactly. (I hand-computed 497.43 first, from an arithmetic slip in my own head; the
  scripted figure is the one that stands.)
- **`FallDeathHeight = 150.0f`** means every jump *down* more than 150 cm kills. A jump strong enough
  to go up 274 cm guarantees that coming back down is lethal — **so route (c) would make the tower
  climbable only in one direction.**

**Cost: one token at `GNCharacter.cpp:113`, plus 2 assertions going red, plus reversing a design
constraint the project wrote down on purpose.** 0.5 h to type, 8–20 h to unpick. **Not recommended,
and now not for taste reasons — for geometric ones.**

---

## 4. THE ANTAGONIST'S HALF — WHY THIS IS A GAME DEFECT

`GrandpaNightGameMode.cpp:116-119`, the GameMode's own comment, quoted:

> `116` `*   Stalk, NOT Charge = he climbs a ladder behind you. StalkSpeed 260 is`
> `117` `*   half of ChargeSpeed, and a 520 cm/s endoskeleton on`
> `118` `*   a water-tower ladder is not a chase, it is a bug that`
> `119` `*   leaves no room for the traversal.`

**The design already assumes he climbs a ladder behind you.** Nothing in 74 source files lets him.

### 4.1 Stairs: Recast handles them, with no code and no config

| requirement | value | source |
|---|---|---|
| pitch | **42.0°** ≤ 44 | my §3.1 flights; `factory_second_floor_2026-10-04.md:278` |
| riser | **≤ 37.000** ≤ 45 | my §3.1 |
| headroom | ≥ 178 cm ≥ 192? | deck structure 370–392 cm apart, agent 192 |
| capsule | 44 r / 192 h | `GNThreat.cpp:820 GetCapsuleComponent()->InitCapsuleSize(44.0f, 96.0f);`, matching `AgentRadius=44.000000,AgentHeight=192.000000` at `DefaultEngine.ini:896` |

**Yes — Recast generates stairs automatically given `agent_max_slope` 44.** It voxelises the flight,
and `walkableClimb` comes from `AgentStepHeight` **45**, which is above every riser. `stage4_links`
in this project models the same rule (`:487` `if dz > step_height: break`) and would link the treads.
**`UPathFollowingComponent` then walks him up with `PhysWalking`. Nothing to write.**

### 4.2 His zero jump is not what blocks stairs — it is what blocks everything else

```
GNThreat.cpp:847   GetCharacterMovement()->bCanWalkOffLedges = false;
GNThreat.cpp:848   GetCharacterMovement()->JumpZVelocity = 0.0f;
```

For a stair he needs neither. For a ladder he needs both to change. **`JumpZVelocity = 0` is not the
ladder's problem — the ladder has no walkable polygon to jump *to*.**

### 4.3 A ladder *can* be a nav link — the engine ships the hook, and the project has never touched it

Read this session:

| file:line | text | what it means |
|---|---|---|
| `NavLinkCustomInterface.h:36` | `virtual void GetLinkData(FVector& LeftPt, FVector& RightPt, ENavLinkDirection::Type& Direction) const` | **the endpoints are `FVector` — a link is a 3D segment and can be vertical** |
| `NavLinkCustomInterface.h:70-73` | `/** Notify called when agent starts using this link for movement.`<br>` *  returns true = custom movement, path following will NOT update velocity until FinishUsingCustomLink() is called on it */`<br>`virtual bool OnLinkMoveStarted(class UObject* PathComp, const FVector& DestPoint) { return false; }` | **⛔ THIS is the answer.** A nav link can be vertical, and the agent's traversal of it can be intercepted and driven by project code |
| `NavLinkCustomInterface.h:79, :84` | `IsLinkUsingCustomReachCondition`, `HasReachedLinkStart` | the link also owns its own arrival test |
| `NavLinkDefinition.h:16-24` | `namespace ENavLinkDirection { enum Type : int { BothWays, LeftToRight, RightToLeft }; }` | **no verticality in the enum** — a link's *direction* is left/right ordering only, never "up" |
| `NavLinkCustomComponent.h:189` | `TEnumAsByte<ENavLinkDirection::Type> LinkDirection;` | a `UNavLinkCustomComponent` carries it |
| `NavLinkProxy.h:34` | `class ANavLinkProxy : public AActor, public INavLinkHostInterface, ...` | the placeable actor |

**So: yes, a ladder can be a nav link — as a vertical `FNavLink` segment with a
`UNavLinkCustomComponent` whose `OnLinkMoveStarted` returns `true` and drives Grandpa's own climb.
The engine provides the seam; the movement does not exist and must be written.**

**Project usage, with controls (74 files; `GNThreat` = 653 and `CharacterMovement` = 42 both
non-zero, so the scanner works):**

| term | hits |
|---|---|
| `NavLinkProxy` | **0** |
| `NavLinkCustom` / `UNavLinkCustomComponent` / `INavLinkCustomInterface` | **0** |
| `OnLinkMoveStarted` | **0** |
| `NavLinkDefinition` / `NavLink` | **0** |
| `MOVE_Custom` / `MOVE_Flying` / `SetMovementMode` / `CustomMovementMode` / `PhysCustom` / `CMOVE_` | **0** |
| `NavAgentProps` | **0** |

### 4.4 And the diagnostic half of the receipt is also stale

`GNLogNavRequest` still builds a **uniform** cube for its own diagnostic projections —
`GNThreat.cpp:290` `const FVector ProbeExtent(NavProbeExtent, NavProbeExtent, NavProbeExtent);` —
while the actual move request at `:710-711` uses the split extent. Both are 200 today so the
numbers coincide, but **if either constant is retuned the log will describe a different query from
the one the move used.** Worth fixing in the same pass; it is observability only.

### 4.5 What climbing away does to the chase rules

`GetChaseContactDistance()` is **3D** — `GrandpaNightGameMode.cpp:1382`
`return FVector::Dist(Threat->GetActorLocation(), PlayerCharacter->GetActorLocation());`
So a player who climbs to 2022 with Grandpa at z≈0 sits **2022 cm** away, against
`LoseDistanceCm = 3000` (`:227`) and `LoseGraceSeconds = 2.0` (`:228`) — **978 cm of margin. Climbing
does not accidentally lose the chase.** ✅ And it is winnable in time: `DurationSeconds = 26.0`
(`:148`) against a required mean vertical rate of `1960 / 26 = 75.38 cm/s`; a 42° stair at
`WalkSpeed 240` gives `240 × sin 42° = 160.6 cm/s` → **12.2 s**, and a 260 cm/s `Stalk` gives 174 cm/s
→ **11.3 s**.

---

## 5. RECOMMENDATION

### 5.1 The scores

| | geometry | code | editor lanes | tests | total | closes |
|---|---|---|---|---|---|---|
| **(a) 5 stairs** | 4–5 h | 0 | 2 | 1–2 h | **5–7 h** | **5 of 6 gaps. NOT the win.** |
| **(b) ladder verb** | 0–2 h (ladder collision) | 13–22 h | 2–4 h | 3–5 h | **20–37 h** | **6 of 6 gaps, and the win.** |
| **(c) jump to 733** | 0 | 0.5 h | 0 | 2 h red | **0.5 h typed, 8–20 h unpicked** | **0 of 6. Geometrically impossible.** |
| **(a)+(b)** | 4–5 h | 13–22 h | 3–5 h | 4–6 h | **25–42 h** | 6 of 6 **plus** a second, faster route |

### 5.2 What I recommend, in order

1. **(b) the ladder verb is the minimum viable fix, and it is not optional.** It is the only single
   change that makes `L_TowerNight` playable *and* `CHASE_2_TowerClimb` winnable, because the sixth
   gap is a closed 240 cm vessel that no stair fits inside (§0.2). The ladder chain is already
   authored base-to-summit with 20 cm overlaps; this route needs **no new geometry at all**.
2. **(a) the five stairs are worth doing anyway, and after (b), not instead of it.** They are 4–5 h
   of geometry, they turn the tower from a single vertical crawl into a **two-route** level, and the
   project's own `Z7` gate (`LEVELS_TOWER_HOMEDAWN_SPEC.md:400` via
   `GameplayTowerTests.cpp:1209-1214`) was written on the assumption that two routes exist. A stair is
   faster and quieter than a ladder — which is *exactly* the GDD's height mechanic waiting to be
   implemented (`tower_audit` §4.2, «чем выше Игнат, тем тише он для Деда»).
3. **(c) is refuted, not merely deprioritised.** Four of six gaps need more headroom than the tower
   has (§0.3). No value of `JumpZVelocity` closes them, and the one it *does* clear makes every
   descent a death.

### 5.3 What each does to horror pacing

- **Ladder only** — the tower is a slow, loud, committed ascent. `FallDeathHeight 150` means a
  missed rung is a 150 cm drop and often death. One route, no alternatives, no choice. This is the
  most frightening version and the least fair.
- **Stairs only** — fast and safe, and therefore **boring**, and it makes the tower a vertical
  corridor. It also cannot be completed (§0.2).
- **Both** — the player chooses per deck, and the choice is the horror: *the ladder is slow and
  Grandpa hears it; the stair is fast and silent but commits you to a longer walk past the open
  shaft.* That is a real decision, made per 400 cm, in a game about being heard. **This is the
  version the GDD describes and the version I recommend.**

### 5.4 ⚠️ What is LO's call, and I am not deciding it

- **Whether this game has a ladder verb at all.** It is the largest unbuilt mechanic in the project
  and two systems already assume it. The GameMode's own comment is quoted in full above and is
  ASCII-verified (`GrandpaNightGameMode.cpp:109-121`); the GDD's matching row is
  **`GDD.md:232`**, which I confirmed *exists* and carries the `CHASE_2` label on a **233-line**
  file, but whose Cyrillic I could not read through this console's encoding — so I quote the
  GameMode's ASCII and treat the GDD row as corroboration of placement only. **A horror game where
  you cannot climb feels completely different from one where you can, and that is a question about
  the whole product.** I have costed it (20–37 h), sited the seam, and proved the tank forces it.
- **Whether the tower should have one route or two** — which is really "ladder-only or ladder +
  stair", and it changes the pacing more than any other choice in this document.
- **Whether the tank climb is a ladder at all.** An external switchback stair bolted to the tank's
  flank would keep the verb out of the game — but it needs a ~427 cm run outside a 680×680 footprint
  that the roof deck already caps at x ≤ 424, so it is a real silhouette change, not a free
  alternative.

---

## 6. ACCEPTANCE CRITERIA

### 6.1 The banned instruments, and why this design cannot use them

⛔ **None of the three may appear in any acceptance step for this work.**

| banned | the false reading it has already produced here |
|---|---|
| `line_trace_single` | returns `null` 0/5 in the park — floor height and `impact_normal.z` unverifiable |
| `find_path_to_location_synchronously` | links 0/840 in the park; `ISLANDS=418` for Home was **entirely** an artefact of every query failing |
| `project_point_to_navigation` **without an explicit `query_extent`** | defaults to `(0,0,0)`, a zero extent matches nothing, and it produced **1 681** false "no floor" readings |

**Every projection must pass an extent ≥ `(50, 50, 250)`** — which is `DefaultEngine.ini:896`'s own
`DefaultQueryExtent=(X=50.000000,Y=50.000000,Z=250.000000)`.

**The primary instrument here avoids all three by construction: `gameplay_tower.py` reads `.obj`
files and calls no navigation API at all.** It is a pure geometry instrument, so it cannot inherit
any of these failure modes.

### 6.2 Route (b) — the ladder verb

| | |
|---|---|
| **PASS (static, no editor)** | `python _staging\build\gameplay_tower.py` still reports `gaps_player_cannot_clear: 6` — **and that is correct, not a failure.** A ladder is not a floor and `stage2` will never see it. The ladder route's static receipt is the ladder chain, not the gap count: `Tower_Ladder_Z0_Z1` … `Z5_Z6` at `Loc z` 0 / 400 / 800 / 1200 / 1600 / 1720, each 420 cm at Z scale 1.0 except `_15` **0.285714** and `_16` **0.571429**, and `1720 + 420 × 0.571429 = 1960.0` exactly. |
| **PASS (PIE)** | A 360 s night on `L_TowerNight` logs `[GNLog] threat move request … cause=ok` with a `dest` whose **Z is above 1500**, and a `chase end beat=CHASE_2_TowerClimb outcome=Escape`. |
| **FAIL (real)** | `outcome=LosesHim` or `Timeout` on CHASE_2 with a player who **moved**. |
| **FAIL (real)** | `goal_nav=off-mesh` while `threat_nav=on-mesh`. |
| **⛔ HARNESS BUG — the masquerading success** | `[GNLog] chase end … outcome=LosesHim … player=(x,y,62)` — **a player Z that never left the spawn height.** That is `:1670-1677`'s out-of-contact rule firing on a motionless player, which is **exactly what `pie_L_TowerNight.log:3484` is.** Do not read it as evidence about the climb. Any counter must assert the player's Z **changed**, not just that an outcome appeared. |
| **HARNESS BUG** | A count of 0 from a `NavLink*` sweep is only meaningful beside its controls (`PlayerStart`, `RecastNavMesh`) — the factory's zero was proved that way. And `night survived` must be **lower case with one space**; `"onnightsurvived"` contains no space and will not match. |

### 6.3 Route (a) — the stairs

| | |
|---|---|
| **PASS (static, no editor — this is the good one)** | Re-run `gameplay_tower.py` and read the `gaps` array. **Each closed flight must turn one `player_clears: false` row into `true` or remove it**, because `stage4_links` will now find treads ≤ 45 cm apart overlapping in plan. Target: **`gaps_player_cannot_clear` 6 → 1**, with the survivor being `1720 → 1960` (the tank) and `flood.roof_reached` still `false`. **That single expected-residual is the acceptance criterion's own control** — if the count goes to 0, the tank stair was built and something is wrong. |
| **PASS (PIE)** | `LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.` present in the tower's own world. **Baseline exists today: `pie_L_TowerNight.log:2907`, and a second at `:3218`.** ⚠ *The bake line proves a bake ran, not that a stair is in it* — it is a necessary, not a sufficient, signal. |
| **PASS (PIE, the real one)** | `[GNLog] threat move request … cause=ok` with `dest` Z above 400, **and** the diagnostic tail showing `walkable=1`. That tail is built unconditionally — `GNThreat.cpp:432-433` states why (*"A diagnostic that only fires on the failure it is meant to explain is not a diagnostic"*), `GNThreat.cpp:426` declares `FString DiagnosticText;` and `:526-552` fills `capsule_bottom_z`, `bottom_vs_mesh`, `walkable`, `floor_normal_z` — so its absence from a line means the log was folded (`GNThreat.cpp:366-370`), not that the numbers are unavailable. |
| **FAIL (real)** | `result=RequestSuccessful` with the tail `move=Idle partial=0 … walkable=0 floor_normal_z=-1.00`. |
| **FAIL (real)** | `goal_nav=on-mesh` with a large `goal_nav_travel` — the projection grabbed a polygon far from the goal. `goal_nav=on-mesh` is a pass **only** when `goal_nav_travel` is small. |
| **HARNESS BUG** | ⛔ **The offline instrument and Recast disagree about stairs, and the disagreement is directional.** `stage4_links` requires **plan overlap** between treads; Recast uses **`walkableClimb` = 45** and connects across a 37 cm riser even with zero plan overlap. So a flight authored with `tread == going` **passes in-engine and fails offline**. A residual offline gap on a flight that is provably ≤ 45 riser / ≤ 44 pitch is a **harness artefact, not a defect** — and it is why §3.1 specifies `tread = ceil(going + 25)`. |

### 6.4 Route (c) — and its acceptance signal is INVERTED

| | |
|---|---|
| **PASS** | `GetDefault<AGNCharacter>()->GetCharacterMovement()->JumpZVelocity ≥ 733.36`. |
| **FAIL (real)** — **and this is the SUCCESS signal for (c)** | `NightWithGrandpa.Tower.Traversal.NoJumpVelocityCanFixTheFirstGap` reports `Result={Fail}` on `N.PlayerJumpZVelocity < FloorV0` (`GameplayTowerTests.cpp:1247`). |
| **FAIL (real, and worse)** | `:1252` reports `WalkReach < 240.0f` failing — the Z7 ladder gate opened and the two-route design is gone. |
| **HARNESS BUG** | `GameplayTowerTests.cpp:1254` ends the test with `SkipWithReason`, so a green run of this file is partly a skip. And `ReadNumbers()` uses `GetDefault<>()`, so a `0.0` read here is not a null-pawn artefact. |

### 6.5 The acceptance trap nobody has written down yet

ⓔ **`gameplay_tower_report.json` loaded 36 actors (`actors_loaded: 36`), and the tower has 77
`StaticMeshActor`s.** Its own caveat `:18` says the embedded actor table is *"2026-09-29 state plus
the 30.09 mesh set placed at the identity"* and instructs *"Re-derive with `--actors` before trusting
a placement-level claim."* The map was **219 867 B** on 02.10; the report's map was **168 023 B** on
30.09.

So the 57 mesh actors added after 29.09 are **absent from the geometry this report is built on.**
Mostly props — and the audit independently confirms **no stair mesh exists among the tower's 48
assets** (`tower_audit` §3.3), which closes the worst case. **But the six-gap list is a 30.09
measurement and cannot be called final until `gameplay_tower.py --actors` is re-run against the
current map.** That re-run is the **first** acceptance step, before any geometry is authored.

⚠ **A second trap in the same file:** `ladder_islands` carries **28** entries but
`flood.levels_islands` reports **45**, because `stage2`'s bucketing is order-dependent (`:326`
compares only against `buckets[-1]`) and splits one plane into several levels at the same Z. Three
at 400 / 800 / 1200 and two at 1720 are such splits, and `stage4_links` never links two levels at
the same Z (`:489` `if dz <= 0.0: continue`). **The island count is inflated by same-Z splits; the
six *positive* gaps are not affected**, because a split produces `gap ≤ 0`, which `:636` discards.
Do not quote "28 islands" or "45 islands" as a geometry fact.

---

## 7. CORRECTIONS TO THE THREE BRIEFS

**7.1 — Stale source pointers, all re-derived.** `GNThreat.cpp:694 JumpZVelocity = 0.0f` → it is
**`:848`**. `InitCapsuleSize(44.0f, 96.0f)` at `:582` **and** at `:666` (the climb spec gives both)
→ it is **`:820`**. `GameplayTowerTests.cpp:798-818` for `NoJumpVelocityCanFixTheFirstGap` → the test
is at **`:1184`**, its arithmetic at **`:1218-1236`**; `:798` is now an audio-attenuation comment.
`GrandpaNightGameMode.cpp:975-986` (the climb spec's win-on-the-clock lines) — that file is now
**2 271 lines** and I did not re-verify those lines, so I neither confirm nor repeat them.
`DefaultEngine.ini` is **898 lines**, `:896` verified verbatim.

**7.2 — ⛔ The uniform-cube premise is REFUTED and the fix is already in the source.**
`GNThreat.cpp:229` `static constexpr float GNNavProbeVerticalSnapCm = 200.0f;`, used at `:710-711`
as `FVector(GNNavProbeExtentCm, GNNavProbeExtentCm, GNNavProbeVerticalSnapCm)`. The file's own
comment `:173-190` gives the refutation with two engine citations, **which I verified myself**:

- `DetourNavMeshQuery.cpp:1288-1292` — `:1288 const dtReal dSq = dtVdist2DSqr(referenceLocation,
  closestPtPoly);` scores 2D, then `:1289 const dtReal h = dtAbs(center[1] - closestPtPoly[1]);`
  `:1291 if (h > localExtents[1])` `:1292 continue;` **filters vertically before scoring.**
- `PImplRecastNavMesh.cpp:2006` calls `findNearestPoly2D`, then `:2013-2015` re-clamps the result
  against `ModifiedExtent.X/Y/Z` in **UE axes**.

⚠ One correction to that comment: it cites `PImplRecastNavMesh.cpp:2013` for the Z clamp; in the
current tree the X test is at **2013** and the **Z test is at 2015**. Content correct, line 2 off.

**7.3 — The `LosesHim` receipt does not show what it is cited for.** `pie_L_TowerNight.log:3484`:
`player=(0,554,62)` — the same z as the player's whole session, and neither authored start
(`(300,350,0)` / `(0,400,90)`). `contact=3288cm` > `LoseDistanceCm = 3000` for `outOfContact=2.00s`.
**The beat ended on the out-of-contact rule with a motionless player; nobody attempted the climb.**
`tower_audit` §10 and the climb spec §3.2.4 both read it as the climb failing. It is a pawn-spawn
and idle-input receipt.

**7.4 — The climb spec's factory route (b) recommendation does not transfer, and correctly so.** The
spec already says route (b) is right for `L_TowerNight` and wrong for the factory; what is new here
is **why**: the tower's sixth gap is a closed vessel. The spec's "the stair removes the blocker
entirely, and it exists" is true of the factory's open floor and **false of the tower's tank.**

**7.5 — Confirmed, not corrected.** The spec's engine citations all check out:
`EngineTypes.h:1015-1045`, `CharacterMovementComponent.h:238/:291/:1276/:1663/:1995/:1998/:2007`,
`CharacterMovementComponent.cpp:677/:682/:689/:751/:801/:13697`, `Character.cpp:313-315/:318`. Its
`FloorV0 = 496.95` is arithmetically correct. Its factory precedent (14 risers × 37.143 = 520, pitch
42.0°, riser ≤ 45) is correct.

**7.6 — ⛔ Three pointers I inherited from the climb spec and had to re-derive; all three were
wrong.** Recorded because this document nearly shipped them, and the failure mode is the project's
own recurring one:

| the spec's pointer | what is actually there |
|---|---|
| `GNCharacter.cpp:146-150` for *"why input lives on the PAWN and not on the PlayerController … two mapping contexts"* | `:146-150` is an **EnhancedInput-in-`BeginPlay` bug note** (7 bindings registered against null). The real citations are `:172` (the pawn creates its own `UInputMappingContext`) and `:687-688` (the one-owner principle) |
| `GNThreat.cpp:366-374` for *"a diagnostic that only fires on the failure it is meant to explain is not a diagnostic"* | `:366-374` is the **log-folding rate limiter**. The sentence is at **`:432-433`**; the tail is built at `:426` and `:526-552` |
| `GNVerbDriver.h:161-163` | the contract text is at **`:160-162`** |

The substance of all three survives. **The pointers did not.** Four of the five engine-side claims I
checked from that spec were exact, which is exactly why these three had to be checked too rather than
assumed — a brief that is 4/5 right is more dangerous than one that is 0/5.

**7.7 — Encoding limit, stated rather than hidden.** `GDD.md`'s Cyrillic cannot be read through this
console (it renders as `????`). I have quoted **no** Cyrillic from any source. Everything quoted from
`GrandpaNightGameMode.cpp` is ASCII, and I verified the `CHASE_2` row's *existence* at `GDD.md:232`
on a 233-line file without claiming to have read its text.

---

## 8. METHOD, AND WHAT IS MARKED `UNVERIFIED`

**Created: this file, and nothing else.** No build, no test run, no editor, no MCP call, no
`.uasset`/`.umap`/`.obj` written or modified. `rg` never invoked. Every line count via
`[System.IO.File]::ReadAllLines`.

**Proved on a known-positive control before being trusted:**

| claim | control | result |
|---|---|---|
| the `gaps` array | rebuilt from `ladder_islands` with `stage7_gaps`' own rule | ✅ **15 gaps, identical in order** |
| 56 hostable levels | re-counted `hostable_cells > 0` | ✅ 56 == `levels_with_hostable_area` |
| 568 levels / 105 links / 15 gaps | read from the JSON | ✅ all three match the report's own fields |
| the ladders contribute 0 | 138 ladder-sourced levels, all `host=0`, `thin=true` | ✅ not an inference — 138 rows |
| 74 project sources, term sweeps | `GNThreat` = 653, `CharacterMovement` = 42, `EGNVerb` = 134, `GNIA_` = 25 | ✅ all non-zero, so the 0s are earned |
| engine line numbers | every one read at the quoted line | ✅ |
| `MaxStepHeight` / `SetWalkableFloorZ` / `MaxWalkableFloorAngle` / `GravityScale` unoverridden | all **0**; `JumpZVelocity` = 42, `FallDeathHeight` = 36 | ✅ |
| tank is a closed vessel | `SM_Tower_Tank.obj` read directly: 1 224 verts at 1720 **and** 1 224 at 1960, same ±340 | ✅ no hatch |
| stair arithmetic | computed in-script, `tan 42° = 0.900404` | ✅ |

**Marked `UNVERIFIED` rather than guessed:**

- **`SM_TowerLadder`'s collision setup.** Whether it blocks the climbing capsule (§3.2's third delta)
  is unmeasured; the only valid check is a bake or a mesh read, and the two count APIs are banned.
- **The live `L_TowerNight` navmesh contents.** No editor. Whether a 42° flight rasterises is
  §6.3's PIE step and nothing else settles it.
- **Whether any of the 57 mesh actors added after 29.09 changes the six-gap list** (§6.5).
- **`BP_Threat`'s movement overrides.** A Blueprint re-initialises its components after the native
  constructor, so values authored on the Blueprint would not appear in `AGNThreat`'s CDO.
- **Headroom over gaps 6 and 11 (126 cm and 128 cm).** §0.3's impossibility proof covers the four
  large gaps, where consecutive structure is exactly one pitch apart. For these two the argument
  would depend on the shaft's hollow 500 cm core, which `gameplay_tower.py` does not model — so I
  have classified them as stair-shaped and left the jump question open rather than assert it.
- **Whether `Recast` honours a 46 cm slope through `NavWalkingSearchHeightScale=0.800000`** at
  `:896` in a way that affects the 42° flight. Unmeasured.

**Instruments deliberately not used, and why:** `line_trace_single`,
`find_path_to_location_synchronously`, bare `project_point_to_navigation`, `find_actors(name=…)`,
`get_simple_collision_count` / `get_convex_collision_count` — §6.1. **No `.umap` or `.uasset` was
re-scanned**: the geometry here is the audit's and the report's, plus four `.obj` files read
directly for the tank and the pump hall, which the audit had not resolved.