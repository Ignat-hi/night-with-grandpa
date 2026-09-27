# NAV_VALIDATION.md — offline navmesh validation

**Task:** validate the navmesh numbers and connectivity logic of `L_TowerNight`,
`L_HomeDawn` and `L_ParkNight` before anyone builds.
**Method:** no editor, no MCP:8000, no build, no file modified. Every number below
is either quoted from a spec with a `file:line`, read out of the compiled source,
or read out of `L_ParkNight.umap`'s binary. Nothing is estimated.
**Artefacts:** `_staging/navmesh/gen_navmesh_check.py` (validator + plot generator),
`_staging/preview/nav_tower.png`, `nav_home.png`, `nav_park.png`.

---

## 0. Headline

| | result |
|---|---|
| Tower traversal edges | **17 / 17 PASS** |
| Home traversal edges | **5 / 6 PASS** — the one FAIL is the front door, and it is a *design* FAIL, not a geometry one |
| The 178 cm gap | **VERIFIED CORRECT**, all three locks recomputed from source. Two claims in the spec are wrong about *which* lock does what. |
| Can Grandpa reach the player? | **No. Never. By construction.** That is the design. But CHASE_2 is a live blocker — see §4. |
| Volume coverage | **Tower FAIL** (clips the yard by 400 cm in X). **Home FAIL** (clips the 9 m stair by 200 cm). **Park UNVERIFIED** (agent values absent from the `.umap`). |
| Spec defects found | **9** (§8) |

### Correction to the brief

`Research/level_home_spec_2026-09-27.md` **does not exist.** There is no home spec
dated 2026-09-27 anywhere on disk. The home numbers live in
`Research/LEVELS_TOWER_HOMEDAWN_SPEC.md` (119 702 B, dated **2026-09-25**, two days
older than the tower spec). It is internally stale: it still carries the 120 cm
agent that the tower spec spent §5.3 correcting. See §7.2.

---

## 1. Machine-readable surface table

Authored as literals in `gen_navmesh_check.py` (`TOWER_SURFACES`, `TOWER_HOLES`,
`TOWER_SLOTS`, `TOWER_LADDERS`, `TOWER_EDGES`, `HOME_SURFACES`, `HOME_EDGES`,
`PARK_WALLS`). Units: **cm**, UE convention (1 unit = 1 cm). Z is the walk surface.

### 1.1 `L_TowerNight` walkable surfaces

| id | name | z | extent x0,y0 → x1,y1 | clear w × h | spec |
|---|---|---|---|---|---|
| T00_YARD | Yard (exterior) | 0 | −1500,−1200 → 1500,1200 | 3000 × open | D29 `:218` |
| T01_Z0 | Z0 pump hall | 0 | −550,−450 → 550,450 | 1100 × 240 | D3 `:192`, D5 `:194` |
| T02_Z1 | Z1 landing ring | 400 | −250,−250 → 250,250 | 180 × 240 | D2 `:191`, D8 `:197` |
| T03_Z2 | Z2 pump deck ring | 800 | −250,−250 → 250,250 | 180 × 240 | D2, D8 |
| T04_Z3 | Z3 valve gallery | 1200 | −250,−250 → 250,250 | 180 × 240 | D2, D8 |
| T05_Z4 | Z4 tank ring | 1600 | −500,−500 → 500,500 | 160 × open | D10 `:199` |
| T06_Z5 | Z5 tank interior | 1720 | −332,−332 → 332,332 | 664 × 240 | D13 `:202`, D16 `:205` |
| T07_Z6 | Z6 roof deck | 1980 | −440,−440 → 440,440 | 880 × open | D18 `:207`, D19 `:208` |
| T08_LAMP | Lamp room interior | 1980 | −110,−110 → 110,110 | 220 × **180** | D20 `:209` |
| T09_BRIDGE | Z7 bridge | 1980 | 440,−80 → 2640,80 | 160 × open | D22 `:211`, D23 `:212` |

### 1.2 `L_TowerNight` holes (no navmesh, by construction)

| id | name | extent | spec |
|---|---|---|---|
| T10_WELL | Ladder well, Z1–Z3 | 140 × 140, centred | D7 `:196` — a **real hole** in the grating, §4.5 `:961` |
| T11_TANK | Tank body | ⌀680 (r 340) at Z4 | D11 `:200` |

### 1.3 `L_TowerNight` service slots — the mechanic

| id | connects | extent | clear w × h | spec |
|---|---|---|---|---|
| TS1 | Z2 → Z1 | −45,105 → 45,195 | **90 × 178** | D26 `:215`, D27 `:216` |
| TS2 | Z3 → Z2 | −45,105 → 45,195 | **90 × 178** | " |
| TS3 | Z4 → Z3 | −45,105 → 45,195 | **90 × 178** | " |
| — | Z7 window | 2640,−65 → 2850,65 | **130 × 180**, sill flush at 1980 | D24 `:213` |

### 1.4 `L_TowerNight` ladders

| id | connects | x,y | rise | mesh | rung pitch |
|---|---|---|---|---|---|
| LAD0 | Z0 → Z1 | 0, 0 | 400 | `SM_Tower_Ladder_Caged` 60 W × 30 D × 420 H | **UNSPECIFIED** |
| LAD1 | Z1 → Z2 | 0, 0 | 400 | " | " |
| LAD2 | Z2 → Z3 | 0, 0 | 400 | " | " |
| LAD3 | Z3 → Z4 | 0, 0 | 400 | " | " |
| LAD4 | Z4 → Z5 | 0, 0 | 120 | Z-scaled 0.286 | " |
| LAD5 | Z5 → Z6 | 0, 0 | 240 | Z-scaled 0.571 | " |

Rises and scales: spec §2.2 `:244`. Mesh: `:385`, `:932`.
**Rung pitch is stated nowhere in either spec.** GOST practical range 250–300 mm.
This is `UNSPECIFIED` and must be fixed by the mesh author.

### 1.5 `L_HomeDawn` walkable surfaces

All sizes `[PROPOSED]` in the source; room table at `LEVELS_TOWER_HOMEDAWN_SPEC.md:485-494`.

| id | name | z | extent | clear w × h |
|---|---|---|---|---|
| H0 | Courtyard & well | 0 | −700,−550 → 700,550 | 1400 × open |
| H1 | Entrance vestibule | 0 | 700,−450 → 1020,−190 | 320 × 250 |
| H2 | Corridor | 900 | 700,−350 → 880,350 | **180** × 250 |
| H3 | Kitchen | 900 | 520,−350 → 840,−50 | 320 × 250 |
| H4 | Main room | 900 | 160,−50 → 700,410 | 540 × 250 |
| H5 | Grandmother's bedroom | 900 | −220,−50 → 160,290 | 380 × 250 |
| H6 | Ignat's window alcove | 900 | −220,290 → 20,450 | 240 × 250 |
| H7 | Bathroom | 900 | 160,−350 → 340,−190 | **180** × 250 |

**H1 carries a 9 m stairwell up to H2** — `:488`, "stairwell shaft rising 9 m to H2".
**This is the single most important number in the Home level and it is not
mentioned in §3.8, the NavMesh section.** See §5.2.

H0's well is `NavArea_Null` (`:679`). The front door is `NavArea_Null` while closed
(`:678`). Interior ceiling 250 cm (`:675`).

---

## 2. Edge validator — PASS/FAIL

`gen_navmesh_check.py` → `Report.edge()`. Four independent tests per edge:

```
navmesh exists?  net_w = clear_w − 2·AGENT_RADIUS   must be ≥ 0
                  and      clear_h ≥ AGENT_HEIGHT
                  and      net_w / TILE_SIZE ≥ 1.0        (voxel reality check)
player fits?     clear_w ≥ 2·PLAYER_R (68)  and  clear_h ≥ PLAYER_H (164)
Grandpa fits?    clear_w ≥ 2·GRANDPA_R (88) and  clear_h ≥ GRANDPA_H (192)
slope/step?      rise ≤ AGENT_MAX_STEP (35)
```

### 2.1 Tower — 17 / 17 PASS

```
E01  Rollershutter -> Z0 hall    w= 300 h= 240 | net 230 (4.79 vox) | P +232/+76  G +212/+48 | PASS
E02  Ladder LAD0 Z0->Z1          w=  60 h= 240 | rise 400           | navlink only       | PASS (NavLink only)
E03  Ladder LAD1 Z1->Z2          w=  60 h= 240 | rise 400           | navlink only       | PASS (NavLink only)
E04  Ladder LAD2 Z2->Z3          w=  60 h= 240 | rise 400           | navlink only       | PASS (NavLink only)
E05  Ladder LAD3 Z3->Z4          w=  60 h= 240 | rise 400           | navlink only       | PASS (NavLink only)
E06  Ladder LAD4 Z4->Z5          w=  60 h= 240 | rise 120           | navlink only       | PASS (NavLink only)
E07  Ladder LAD5 Z5->Z6          w=  60 h= 240 | rise 240           | navlink only       | PASS (NavLink only)
E08  Slot S1 Z2->Z1              w=  90 h= 178 | net  20 (0.42 vox) | P +22/+14  G +2/−14  | PASS (player only, no navmesh)
E09  Slot S2 Z3->Z2              w=  90 h= 178 | net  20 (0.42 vox) | P +22/+14  G +2/−14  | PASS (player only, no navmesh)
E10  Slot S3 Z4->Z3              w=  90 h= 178 | net  20 (0.42 vox) | P +22/+14  G +2/−14  | PASS (player only, no navmesh)
E11  Z6 bridge -> window         w= 130 h= 180 | net  60 (1.25 vox) | P +62/+16  G +42/−12 | PASS (player only, no navmesh)
E12  Shaft ring clear width       w= 180 h= 240 | net 110 (2.29 vox) | P +112/+76 G +92/+48  | PASS
E13  Z4 tank ring clear width     w= 160 h=open | net  90 (1.88 vox) | P +92/--   G +72/--   | PASS
E14  Z7 bridge clear width        w= 160 h=open | net  90 (1.88 vox) | P +92/--   G +72/--   | PASS
E15  Lamp room interior           w= 220 h= 180 | net 150 (3.12 vox) | P +152/+16 G +132/−12 | PASS (player only, no navmesh)
E16  Z5 tank interior             w= 664 h= 240 | net 594 (12.4 vox) | P +596/+76 G +576/+48  | PASS
E17  Z0 pump hall interior        w=1100 h= 240 | net1030 (21.5 vox) | P +1032/+76 G +1012/+48| PASS
```

Every intended traversal is either walkable, or walkable by the player and
navmesh-absent for Grandpa **on purpose**. The level's connectivity logic holds.

**E15 is worth naming:** the lamp room (D20, "180 clear > 164 capsule ✓") is
player-only. A 190 cm agent generates nothing inside it. That is consistent with
the design — Grandpa never climbs there anyway — but it should be stated, not
discovered.

### 2.2 Home — 5 / 6, and the FAIL is the level's mechanic

```
HE1  Courtyard -> vestibule door  w=  90 h= 200 | net  20 (0.42 vox) | P +22/+36  G +2/+8
     -> FAIL: no navmesh, but BOTH capsules pass.
HE2  Vestibule -> corridor        w= 180 h= 250 | net 110 (2.29 vox) | P +112/+86 G +92/+58  | PASS
HE3  Corridor width               w= 180 h= 250 | net 110 (2.29 vox) | P +112/+86 G +92/+58  | PASS
HE4  Bathroom width               w= 180 h= 250 | net 110 (2.29 vox) | P +112/+86 G +92/+58  | PASS
HE5  Window alcove width          w= 240 h= 250 | net 170 (3.54 vox) | P +172/+86 G +152/+58 | PASS
HE6  Stairwell rise 0->900        w= 200 h= 250 | rise 900, navlink  | P +112/+86 G +92/+58  | PASS
```

**HE1 is the whole Home level.** The door is 90 × 200. Both capsules physically
pass it (Grandpa by +2 cm laterally and +8 cm vertically). The **only** thing
keeping Grandpa out of the flat is the `NavArea_Null` swap at `:678`. If that swap
is not implemented, he walks in whenever he likes and the level has no mechanic.
This is the Home equivalent of the Tower's 178 cm band, and it rests on one
Blueprint call.

---

## 3. The 178 cm gap — arithmetic and edge cases

Capsules read from the compiled source, not from a doc:

```
GNCharacter.cpp:23   InitCapsuleSize(34.0f, 82.0f)   player   r 34  h 164
GNThreat.cpp:24      InitCapsuleSize(44.0f, 96.0f)   Grandpa  r 44  h 192
```

### 3.1 The three locks, recomputed

| lock | axis | arithmetic | verdict |
|---|---|---|---|
| 1 — collision | height | 178 − 164 = **+14** · 178 − 192 = **−14** | player fits, Grandpa does not |
| 1 — collision | height (window) | 180 − 164 = **+16** · 180 − 192 = **−12** | same rule, Z7 |
| 2 — Recast | height | 190 − 178 = **+12** · 190 − 180 = **+10** | no polygon generated |
| 3 — Recast | width | 90 − 2×35 = **20 cm** = 0.42 voxels | no polygon generated |

**The mechanic is sound. 178 is the right number** and the spec's justification
(`:1037`) is correct: Recast's clearance test is `>=`, so a 190 cm slot sitting
exactly on the agent height *could* generate. 178 is 12 under the agent and 14
under Grandpa — margin on both sides.

### 3.2 Edge cases found

**(a) Lock 3 is redundant on the slots, and the spec calls it a third independent
lock.** Once `Agent Height = 190 > 178` fails, the width test never runs. The 20 cm
net is belt-and-braces, not a second lock. It only matters if someone later drops
`Agent Height` below 178 — which is exactly what the Home spec proposes. See §7.2.

**(b) The 90 cm slot is only 2 cm wider than Grandpa's own 88 cm capsule.**
`90 − 88 = 2`. Lock 1 is therefore carried by the **height** alone; the width does
not exclude him. An art pass that widens `SM_Tower_ServiceSlot` by 10 cm (D27 is a
`[locked]` dimension but the mesh is newly authored, `:931`) silently deletes half
the mechanic and leaves only the navmesh lock. **Pin this in the mesh, do not
trust the spec.**

**(c) THE Z7 WINDOW IS DOUBLE-LOCKED AND THE SPEC CREDITS ONLY ONE LOCK.**
`D24` is 130 × 180. Against Grandpa's 88 cm capsule the width gives
`130 − 88 = +42` — **he passes the width physically.** Only the 180 height stops
him. Conversely, against the 70 cm nav agent the width leaves
`130 − 70 = 60 cm` = 1.25 voxels, so **navmesh is blocked by width, not height.**
Two locks, on two different axes, for two different reasons. `:1039` says "The same
number governs the Z7 window (180 cm), so the objective is the final exam on a rule
the level has taught for six decks" — true about the height, silent about the width.
Both are load-bearing and only one is documented.

**(d) 190 cm agent at a 178 cm gap on r = 35:** height test kills the polygon first;
width is never consulted. See (a).

---

## 4. Can Grandpa reach the player?

### 4.1 What he actually has

```
GNThreat.cpp:43   JumpZVelocity     = 0.0    cannot leave the floor
GNThreat.cpp:42   bCanWalkOffLedges = false  cannot drop off an edge
GNThreat.cpp:565/577/595           every state calls MoveToLocation (Recast only)
```

### 4.2 Every deck-to-deck route on the tower

| route | navmesh? | why |
|---|---|---|
| ladder wells ×6 | **NO** | the well is a real hole (§4.5); rungs are not a walkable surface |
| service slots S1/S2/S3 | **NO** | 178 < agent 190 |
| `NavLinkProxy` L0–L5 | **NO** | `bEnabled = False` at rest (`:1080-1085`) |
| the 4.10 m gate | **NO** | unjumpable at any gait (§2.3) |

### 4.3 Verdict

> **With the links disabled, Grandpa is confined to Z0 by construction. He can
> never reach a player above Z0. That is the design, not a defect** — spec §5.7
> `:1116-1126` states it and argues for it: *«Дед-эндоскелет ходит ВНИЗУ»* is the
> default behaviour of the already-compiled class. The height *is* the player's
> safety.

Encounters as staged (spec §1.2 `:105-113`):

| beat | z | staging |
|---|---|---|
| 3 | 0 → 400 | he does not follow; left on Z0 |
| **7 CHASE_2** | 1200 → 1980 | *"He climbs. You jump the decking."* — the **one** beat needing verticality |
| 9 | 1720 | Z5 tank — "Cannot follow, the 178 cm band" |
| 11 | 1980 | Z7 window — 180 cm |

### 4.4 ⚠ GAMEPLAY BLOCKERS — flagged

**BLOCKER 1 — CHASE_2 is a silent single point of failure.**
`:1087` sets every `NavLinkProxy` to `width = 60` while the agent is 70 cm across.
A 60 cm link is rejected by **every** agent in the level. Flipping `bEnabled` in
the Details panel is a no-op. The spec calls that load-bearing, and it is — but
it means CHASE_2 depends entirely on `BP_ChaseActivator` existing and setting
width and `Enabled` together.

**BLOCKER 2 — the links are registered with the WRONG agent properties.**
`:782-792` registers all six at `agent_radius=35, agent_height=190`. The links
exist **only** for Grandpa (the player climbs by `MOVE_Custom` + spline, `:1070`).
Grandpa's real capsule is **r 44 / h 192** (`GNThreat.cpp:24`). A link filtered at
h = 190 is compared against the querying pawn's 192. **Register them at r 44,
h 192** — the links should be authored in Grandpa's own metrics.

**BLOCKER 3 — `NavLink_L5` terminates inside solid steel.**
`:791` — `from (0,−300,1720)` `to (0,−300,1960)`. z = 1960 is D17, the *underside*
of the roof plate (`:207`). The walk surface is D18 at **z = 1980**. The link ends
20 cm short, inside the plate. Must end at 1980.

**BLOCKER 4 — `NavLink_L0` is outside its own ladder volume.**
Link at y = −70 (`:781`). `LadderVol_0` at y = −200, half-extent 80 → y ∈ [−280, −120]
(`:767`). The endpoint is 50–120 cm from any point the player can stand in while
on that ladder.

None of these are "he can never reach you" in the gameplay sense — the level
intends that. They are "CHASE_2 will not work" if nobody fixes the links.

---

## 5. Bounds volumes — the two hard FAILs

### 5.1 `L_TowerNight` — FAIL, clips the yard

Adopted (spec §5.1 `:1007`, `:1023-1025`): centre **(0, 0, 1050)**, half **(1100, 1100, 2400)**
→ x ±1100, y ±1100, z −1350 … +3450.

| requirement | needed | have | verdict |
|---|---|---|---|
| yard half-extent X (D29) | 1500 | 1100 | **SHORT 400** |
| yard half-extent Y (D29) | 1200 | 1100 | **SHORT 100** |
| Z4 deck half (D10) | 500 | 1100 | ok |
| roof deck half (D19) | 440 | 1100 | ok |
| lamp apex (D21) | 2200 | 3450 | ok |
| kill-Z margin | −1350 | −1350 | ok (exactly) |

**Two statements in §5.1 reason 3 are arithmetically wrong:**

1. *"(1100,1100) … enough for the yard."* D29 is 3000 × 2400 → half **1500 × 1200**.
   The volume is 1100 × 1100. It is short 400 in X and 100 in Y.
2. *"…and the first 1.6 m of the bridge."* The bridge starts at x = 440 (D23) and the
   volume ends at x = 1100, so it covers **660 cm = 6.6 m**, not 1.6 m.

Consequence: `WanderRadius = 1800` (`GNThreat.h:42`) around his anchor (−380, −300)
reaches x ∈ [−2180, 1420], y ∈ [−2100, 1500] — well outside. Those `MoveToLocation`
calls resolve to nothing. Not fatal (clumping near the anchor is explicitly
accepted, `:1059`) but it is not what the spec says.

**FIX — half-extent (1600, 1400, 2400), centre (0, 0, 1050) unchanged.**
Covers the yard with 100/200 cm spare, still reaches z = 3450. §5.1's other three
objections to `BUILD_ORDER.md:253` (the Z clip, the +400 X offset, the missing
kill-Z margin) all remain valid — only the yard claim changes.

### 5.2 `L_HomeDawn` — FAIL, clips the stairwell

Adopted (home spec §3.8 `:673`): centre (400, 0, 250), half (1600, 1400, 450)
→ x −1200 … 2000, y ±1400, **z −200 … +700**.

| requirement | needed | have | verdict |
|---|---|---|---|
| courtyard half X (H0 1400) | 700 | 1600 | ok |
| courtyard half Y (H0 1100) | 550 | 1400 | ok |
| interior half X (to x = 1020) | 620 | 1600 | ok |
| **stairwell 9 m rise (H1 → H2)** | **900** | **700** | **SHORT 200** |

The stairwell rises 900 cm (`:488`). The volume's top face is z = 700. H2 — the
corridor that is the spine of the level, `H0 → H1 → H2 → {H3|H5} → H4 → H6` (`:498`)
— sits at z = 900, **entirely outside the navmesh volume.** Every interior
TargetPoint would sit on nothing.

**FIX — half z 450 → 1100, centre z 250 → 550** → z ∈ [−550, +1650]. Covers 9 m of
stair, the 250 cm ceiling, and 750 cm of headroom above the H2 floor.

---

## 6. The exact RecastNavMesh configuration

Paste into `RecastNavMesh-Default` (one per level; **one agent, do not add a
second** — spec `:743`).

### 6.1 `L_TowerNight` — `RecastNavMesh-Default`

| property | value | reasoning |
|---|---|---|
| `Agent Radius` | **35** | `LEVELS_TOWER_HOMEDAWN_SPEC.md:408`. Player capsule r = 34 → 1 cm margin. UE's default 40 costs 10 cm more per side: on the 160 bridge, 40 leaves 80 net vs 35's 90. |
| `Agent Height` | **190** | ⚠ **corrected from 120.** `LEVEL_BUILD_MASTER.md:449` and `:452-458` are right: 190 is just under Grandpa's 192, so navmesh and capsule agree, **and** it is above the 178 band so the band becomes real passage for the player and navmesh-absent for Grandpa. **A 120 cm agent would generate navmesh through 178 cm slots and destroy the level's central mechanic.** |
| `Agent Max Slope` | **44** | `:410`. A comfortable stair flight; keeps the ladder volumes and the tank cone out of the walkable set. |
| `Agent Max Step Height` | **35** | `:411`. Clears the grating frame, the kick plate, and exactly one `SM_Tower_ServiceSlot` tread (D28). Above ~45 Recast generates ledges that read as "climbable" — the wrong signal in a level about not falling. |
| `Agent Max Climb` | **35** | matches the step height. **Do not raise for ladders — see §7.** |
| `Tile Size UU` | **24** ⚠ | spec says 48 (`:740`). 48 is too coarse here — see the voxel table below. |
| `Cell Height UU` | **4** | spec `:740` |
| `Region Min Size` | 8 | spec `:740` |
| `Region Merge Size` | 20 | spec `:740` |
| `Edge Max Error` | 16 | spec `:741` |
| `Edge Max Length` | 12 | spec `:741` |
| `Verts Per Poly` | 6 | spec `:741` |
| `Detail Sample Distance` | 100 | spec `:742` |

**`NavMeshBoundsVolume_Tower`**

| property | value |
|---|---|
| Location | **(0, 0, 1050)** |
| Box Extent | **(1600, 1400, 2400)** ⚠ corrected from (1100, 1100, 2400) |
| Brush Extent (for a box brush) | (3200, 2800, 4800) |
| `Edge Inset` | **45** (see the Z4 warning below) |
| `Packed` / runtime generation | Static, baked |

Resulting coverage: x −1600 … 1600, y −1400 … 1400, z −1350 … 3450.

### 6.2 `L_HomeDawn` — `RecastNavMesh-Default`

| property | value | reasoning |
|---|---|---|
| `Agent Radius` | **35** | same as the Tower; Ignat does not change between levels (`:674`) |
| `Agent Height` | **190** ⚠ | **not 120.** See §7.2 — the spec's stated reason is inverted. `LEVEL_BUILD_MASTER.md:450` already proposes 190. |
| `Agent Max Slope` | **44** | `:676` — courtyard steps and the threshold |
| `Agent Max Step Height` | **35** | `:677` — courtyard steps and the well kerb |
| `Agent Max Climb` | **35** | matches step height |
| `Tile Size UU` | **24** ⚠ | the 90 cm front door is 0.42 voxels at 48 |
| `Cell Height UU` | **4** | |
| remaining advanced | 8 / 20 / 16 / 12 / 6 / 100 | same as the Tower |

**`NavMeshBoundsVolume_Home`**

| property | value |
|---|---|
| Location | **(400, 0, 550)** ⚠ corrected from (400, 0, 250) |
| Box Extent | **(1600, 1400, 1100)** ⚠ corrected from (1600, 1400, 450) |
| `Edge Inset` | **30** (`LEVEL_BUILD_MASTER.md:450` — interiors are tighter) |

Resulting coverage: x −1200 … 2000, y −1400 … 1400, **z −550 … 1650**.
The volume includes the courtyard, as `:673` requires — Grandpa's `Retreat` moves
24 m and `Wander` uses `WanderRadius = 1800`.

**Dynamic blockers on Home** (both required, both are runtime, neither is geometry):
- front door → `NavArea_Null` while closed (`:678`)
- courtyard well → `NavArea_Null` (`:679`)
- `BP_Threat_C_0` on the stairwell landing H1 (`:680`)
- one `TargetPoint` per room (`:680`)

### 6.3 `L_ParkNight` — `RecastNavMesh-Default` ⚠ CHANGES REQUIRED

| property | value | status |
|---|---|---|
| `Agent Radius` | **35** | ⚠ currently **34** (see §9) |
| `Agent Height` | **190** | ⚠ currently **144** (see §9) |
| `Agent Max Slope` | 44 | |
| `Agent Max Step Height` | 35 | |
| `Agent Max Climb` | 35 | |
| `Tile Size UU` | 48 | 48 is fine here — nothing in the park is tighter than 35 m |
| `Cell Height UU` | 4 | |

**`NavMeshBoundsVolume_0`** — transform not decodable offline, see §9. Required
extent once known:

| property | value | reasoning |
|---|---|---|
| Location | **(0, 0, 200)** | level z spans −16.16 … 328.0 |
| Box Extent | **(2000, 1800, 400)** | park is 3600 × 3200; the 18 walls sit on the ±1800/±1600 line, so the volume must clear the **outer** face (±1840 / ±1640) plus margin |
| `Edge Inset` | **45** | `LEVEL_BUILD_MASTER.md:447` |

---

## 7. Ladder traversal

### 7.1 The premise does not hold, and here is the arithmetic

The brief asks for "Max Climb ≥ rung spacing". **Recast's Max Climb is a
ledge-**step** parameter**: it lets an agent step onto an adjacent walkable polygon
whose height differs by up to that much. A ladder rung is not a walkable polygon.
Raise Max Climb to the rung pitch and you get an agent that hops 30 cm ledges — you
do not get navmesh up a vertical plane.

The one way to get Recast up a ladder is to give it a **sloped** surface it can walk:

| rise | horizontal run needed at 44° max slope | ladder well is 140 × 140 |
|---|---|---|
| 400 cm (Z0→Z1 … Z3→Z4) | **414 cm** | does not fit |
| 240 cm (Z5→Z6) | 249 cm | does not fit |
| 120 cm (Z4→Z5) | 124 cm | barely, and 120 > step 35 anyway |

A 44° ramp ladder is impossible in this level's well by a factor of ~3. Even an
unclamped 90° vertical quad is not walkable, because 90 > `Agent Max Slope` 44.

**And the rung pitch is unspecified**, so the premise cannot even be checked
against a number. Both facts point the same way: Max Climb is not the mechanism.

### 7.2 Both options, with numbers

**OPTION A — raise `Agent Max Climb` to the rung pitch (e.g. 30 cm)**

```
Agent Max Climb = 30        (>= rung pitch, GOST 25-30 cm)
Agent Max Step  = 30        (must not exceed climb)
```
Cost: every kerb, kick plate, grating frame, cable tray and prop under 30 cm becomes
steppable by Grandpa, and the 45 cm edge inset starts doing all the real work. In a
level whose entire promise is *not falling*, that is the wrong trade.
**VERDICT: DOES NOT WORK. Reject.**

**OPTION B — explicit `NavLinkProxy`** (the spec's own choice, §5.5 `:1064-1089`)

```
Link Width       = 90 cm     >= Grandpa's 88 cm capsule, +2 margin
Link AgentRadius = 44 cm     GNThreat.cpp:24   -- NOT 35
Link AgentHeight = 192 cm    GNThreat.cpp:24   -- NOT 190
bEnabled at rest = False     all six
Enable moment    = CHASE_2 only, via ONE Blueprint function
```
**VERDICT: WORKS. RECOMMENDED.** It is the only mechanism that can carry a
vertical, and it keeps Max Climb at 35 so the deck-edge signal stays honest.

**OPTION C — custom nav data with climbing support** (community NavWalking /
NavClimbing plugins). Real, but it buys a third-party plugin dependency for one
level's mechanic, and `GNThreat.cpp:43` sets `JumpZVelocity = 0` so nothing would
drive it. **Reject.**

`BP_ChaseActivator` must set `AgentWidth = 90`, `AgentRadius = 44`,
`AgentHeight = 192` **and** `NavLinkProxy.Enabled = True` on all six in one
function. Never separately.

---

## 8. Voxel reality check — `Tile Size UU` 48 is too coarse

Recast works on a voxel grid; `TileSizeUU` is the cell size. A corridor's net width
in cells is `net / TileSizeUU`, and the erosion pass removes the outermost cells, so
a net band under ~2 cells is unreliable.

| corridor | clear | net | vox @48 | vox @24 | vox @16 |
|---|---|---|---|---|---|
| shaft ring D8 | 180 | 110 | 2.29 | 4.58 | 6.88 |
| Z4 tank ring D10 | 160 | 90 | **1.88** | 3.75 | 5.63 |
| Z7 bridge D22 | 160 | 90 | **1.88** | 3.75 | 5.63 |
| Z7 window width D24 | 130 | 60 | **1.25** | 2.50 | 3.75 |
| lamp room int D20 | 220 | 150 | 3.12 | 6.25 | 9.38 |
| slot width D27 | 90 | 20 | 0.42 | 0.83 | 1.25 |
| home corridor H2 | 180 | 110 | 2.29 | 4.58 | 6.88 |
| home front door | 90 | 20 | **0.42** | 0.83 | 1.25 |
| home bathroom H7 | 180 | 110 | 2.29 | 4.58 | 6.88 |
| home alcove H6 | 240 | 170 | 3.54 | 7.08 | 10.63 |

Four rows sit at or under 2 cells at the spec's 48, and three of those are
load-bearing: the **bridge** and the **window** are the objective, the **home door**
is the finale.

**RECOMMENDATION: `TileSizeUU = 24`, `CellHeightUU = 4`.** Keeps the Z4 ring and the
bridge at 3.75 cells, comfortably above the floor. Cost is 4× the tile count in a
22 × 28 m volume — trivial at this level's size.

**Also: the 45 cm edge inset erases the Z4 ring.**
`160 − 2×45 = 70 cm` net — *exactly* one agent diameter, i.e. 1.46 voxels at 48.
Without the inset the ring is 90 cm and Grandpa's 88 cm capsule fits. With it,
nothing generates. The inset's stated purpose (`:1050` — protecting Grandpa from
deck edges, keeping `FindRetrapDestination()` off the deck below) is sound in
general but is 15 cm too aggressive on a 160 cm ring. **Drop the Tower inset to
30 cm**, or accept that Z4 has no navmesh ring and route AI around it.

---

## 9. `L_ParkNight` — read out of the `.umap`, no editor

The `.umap` export text is plain inside the file. Read directly:

| item | value |
|---|---|
| `NavMeshBoundsVolume_0` | **present**, tag `NavMeshBounds_Park` |
| `RecastNavMesh-Default` | **present** |
| `BP_Threat_C_0` | present, parent `BP_Threat_C`, class `GNThreat` |
| `NavArea_Null` / `NavArea_LowHeight` / `NavArea_Default` | referenced |
| `DateModified` | 2026.09.27-00.26.13 |
| `LevelBoundsExtent` | **V(X=7200.00, Y=7200.00, Z=172.08)** |
| `LevelBoundsLocation` | **V(Z=155.92)** |

### 9.1 ⚠ The wall count is 18, not 17

`ParkWall_N0 N1 N2 N3 N4` (5) · `S0 S1 S2 S3` (4) · `W0 W1 W2 W3` (4) ·
`E0 E1 E2 E3 E4` (5) = **18** `ParkWall` actors. The brief said 17.

### 9.2 Agent height costs this level nothing — and that is the finding

z spans `155.92 − 172.08 = −16.16` to `155.92 + 172.08 = **328.0** cm`. The park is
**3.44 m tall and has no roof.** A 190 cm agent finds open sky above every surface,
so headroom is never the constraint here. The 172 cm Z extent is terrain relief plus
props, not a ceiling. Raising the Park from 144 to 190 buys nothing and costs
nothing.

### 9.3 ⚠ THE DEFECT: no agent values are serialised on the actor

The 514-byte export block for `RecastNavMesh-Default` contains **exactly one float32
in the 1–1000 range (32.0)** and no 34.0, 35.0, 144.0 or 190.0. The
`NavMeshBoundsVolume_0` block likewise carries no agent floats. **No
`AgentRadius` / `AgentHeight` override is serialised on either actor**, so both run
on `ARecastNavMesh` / `ANavMeshBoundsVolume` class defaults — in UE those are
**radius 34, height 144, step 45, climb 40**.

`h = 144` is **below the player's 164 cm capsule**. Recast would generate navmesh
under a 150 cm gap that the player physically cannot walk through, and under the
178 cm band, so the mechanic silently stops working anywhere in the Park with a
covered passage. This is exactly the failure `LEVEL_BUILD_MASTER.md:452-458`
rejects, and exactly what the Tower spec corrected. `LEVEL_BUILD_MASTER.md:447`
already proposes 35 / 190 for the Park — the actor just never got the values.

**Fix: set radius 35 / height 190 on `RecastNavMesh-Default` in this map.** Then
re-bake. This is also the "re-bake after art" that `:447` already asks for.

### 9.4 Plan coverage — yes, easily

The park is 3600 × 3200 (x ±1800, y ±1600). A 70 cm agent in an open field that
size is trivially covered if the volume is at least that big. Gazebo (r 395) and
Carousel (r 387) are obstacles, not chokepoints — the player walks round them on a
field thousands of cm clear. The 18 wall segments shrink the field to about
3520 × 3120, still trivial. **The volume must clear the outer face of the walls**,
so ±1840 / ±1640 minimum; ±2000 / ±1800 recommended (§6.3).

### 9.5 What I could not decode, and the exact command to confirm it

I could not recover the `NavMeshBoundsVolume_0` transform or the agent numbers to
certainty. The tagged-property stream needs the package's FName map, which is not
in a form I could index offline, and **I will not guess a number**. Main thread,
against the live editor — MCP toolset `EditorApp`, tool `execute_python`:

```python
import unreal

# 1) the two numbers that actually matter: the agent config
r = [a for a in unreal.EditorLevelLibrary.get_all_level_actors()
     if a.get_name() == 'RecastNavMesh-Default'][0]
c = r.get_editor_property('nav_data_config')
print('radius', c.get_editor_property('agent_radius'))
print('height', c.get_editor_property('agent_height'))
print('step  ', c.get_editor_property('agent_step_height'))
print('climb ', c.get_editor_property('agent_max_climb'))

# 2) the bounds volume: transform, scale, brush extent, inset
v = [a for a in unreal.EditorLevelLibrary.get_all_level_actors()
     if a.get_name() == 'NavMeshBoundsVolume_0'][0]
print('location', v.get_actor_location(), 'scale', v.get_actor_scale3d())
print('brush   ', v.brush_component.get_editor_property('bounds'))
print('inset   ', v.get_editor_property('edge_inset'))
```

Then, in PIE, `showdebug navigation` and confirm the green navmesh covers the field
and stops at the walls. If `height` prints 144, apply §6.3 and re-bake.

---

## 10. The visual gate — what the plots actually showed

Rendered with numpy + stdlib `zlib`/`struct` PNG writer, Python 3.13.15 /
numpy 2.5.3 at `E:\GNight\.tools\mp-venv\Scripts\python.exe`. No Pillow.
`_staging/preview/tool_obj_raster.py` (another agent's rasteriser) was left
untouched.

All three were opened with native vision. **The first render failed the gate and
was rebuilt.** What the eye caught, in order:

**`nav_tower.png` — v1, REJECTED.** A single stacked top-down plot. The decks
occluded each other: the Z4 tank disc buried the ladder well and slots S1/S2
entirely, the Z0 pump hall was invisible under the Z4 ring, and no corridor was
legible at all. The plot could not prove anything. Rebuilt as **four per-deck
panels** at 812 × 500 each, so every corridor is drawn at readable scale.

**`nav_tower.png` — v2, REJECTED.** Panels overflowed their rects: `Plan` was
deriving its pixel box from the whole canvas instead of the panel rect, so the roof
disc and the bottom-strip insets bled across panel borders. Fixed by giving `Plan`
an explicit pixel rect plus real canvas clipping.

**`nav_tower.png` — v3, REJECTED.** The tank disc rendered as an unfilled outline.
Unit test found a swapped tuple assignment in `Canvas.disc`'s clip path
(`y0, y1, x0, x1 = self._c(x0, y0, x1, y1)` — the x/y halves were exchanged), so
every clipped disc silently skipped its fill. Fixed; added the clip to the
stroke path too.

**`nav_tower.png` — v4, REJECTED.** Panel 4's height section was a solid pink block
drawn on top of the bridge plan. Rebuilt as an outline-only section in the free band
above the plan, with the opening filled and the two capsule heights as outlines, so
the 12 cm overrun is visible.

**`nav_tower.png` — FINAL. What is actually visible:**

- **Panel 1, Z0 ground.** Yard 3000 × 2400 in green. The red adopted volume box
  (2200 × 2200) sits visibly *inside* the green on all four sides — the 400 cm X and
  100 cm Y shortfall is directly readable. The blue recommended box encloses the
  yard. Both footprint pairs fit anywhere on the panel.
- **Panel 2, shaft.** 500 shaft green, 140 × 140 well as a black hole dead centre.
  The 180 dimension witness is drawn east of slot S1 and reads 180. **Inside the
  orange S1 slot the pink 88 cm square is visibly the same size as the corridor** —
  2 cm to spare — which is the finding from §3.2(b), drawn rather than asserted.
  On the ring itself both squares clear it with room.
- **Panel 3, Z4.** 1000 deck ring green, tank a solid dark-red disc r 340. Both
  footprints fit the 160 ring. The 45 cm inset line is drawn and the caption states
  the consequence: 160 − 90 = 70 = exactly one agent diameter.
- **Panel 4, objective run.** Roof stub, 160-wide bridge from x 440 with three
  footprint pairs comfortably inside it, orange 130 × 180 window at x 2640. In the
  section above, the orange 180 opening is topped by the pink 192 line and the white
  164 line stops below it — the mechanic, drawn.
- **Bottom strip.** The volume coverage table with the FAIL line.

**`nav_home.png` — v1, REJECTED.** H1 (the z = 0 vestibule) was drawn inside the
z = 900 interior panel and bled out the bottom of it. Removed H1 from that panel,
added the stair-arrival marker instead, and tightened the world window so all seven
interior rooms render inside.

**`nav_home.png` — FINAL.** Panel 1: courtyard, well as a red disc, orange 90 × 200
door with **both** the white and pink footprints inside it — the visual statement of
the HE1 FAIL. Panel 2: all seven rooms at z = 900, both footprints in every one.
Panel 3: a z-section showing the red adopted region topping out at 700 against the
green 900 stair, with the requirement table.

**`nav_park.png` — FINAL.** All 18 wall segments labelled around the perimeter
(N0–N4, S0–S3, W0–W3, E0–E4), gazebo and carousel as red discs, both footprints
fitting everywhere with acres of room, the blue required-volume box just outside the
white park box. **The plot's own conclusion is the point: nothing in the Park is
tight. The Park's problem is the agent, not the geometry.**

### 10.1 What the eye changed in the numbers

| what I saw | what I changed |
|---|---|
| decks occluding each other, rings unreadable | per-deck panels; no numeric change |
| tank disc unfilled (clip bug) | fixed the renderer; no numeric change |
| slot S1: pink square fills the 90 cm corridor | promoted §3.2(b) from a note to a **flagged risk** — the width lock is 2 cm |
| Z4 ring: 160 looks generous, inset line shows otherwise | promoted the **45 cm inset erasure** from a footnote to a **recommendation to drop the Tower inset to 30** |
| Home: both footprints fit the 90 cm door | confirmed the **HE1 FAIL** is the mechanic, and that it rests on one `NavArea_Null` call |
| Park: nothing tight anywhere | redirected the Park finding entirely to the **missing agent values** |

---

## 11. Defect register

| # | severity | defect | evidence | fix |
|---|---|---|---|---|
| 1 | **BLOCKER** | `RecastNavMesh-Default` in `L_ParkNight` has no serialised agent values → running at UE defaults r34 **h144**, below the player's 164 capsule | §9.3 | set 35 / 190, re-bake |
| 2 | **BLOCKER** | CHASE_2's six `NavLinkProxy` are 60 cm wide vs a 70 cm agent → `bEnabled` is a no-op for everyone | `:1087` | width 90 |
| 3 | **BLOCKER** | the same links are registered r35/h190; they exist only for Grandpa, whose capsule is r44/h192 | `:782-792` vs `GNThreat.cpp:24` | register r44 / h192 |
| 4 | **BLOCKER** | Home volume tops out at z 700; the stairwell rises 900 | `:673` vs `:488` | half z 450 → 1100, centre 250 → 550 |
| 5 | MAJOR | Tower volume half-extent 1100 × 1100 does not contain the 1500 × 1200 yard | §5.1 | half (1600, 1400, 2400) |
| 6 | MAJOR | `NavLink_L5` ends at z 1960, the roof plate underside; the walk surface is 1980 | `:791` vs D17/D18 | end at 1980 |
| 7 | MAJOR | `TileSizeUU` 48 puts four corridors under 2 voxels, three of them load-bearing | §8 | 24 |
| 8 | MAJOR | Home spec's 120 cm agent justification is inverted — a *shorter* agent generates *more* navmesh | `:675` | 190 |
| 9 | MINOR | 45 cm edge inset reduces the Z4 ring to exactly 70 cm net | §8 | 30 on the Tower |
| 10 | MINOR | `NavLink_L0` at y −70 lies outside `LadderVol_0` (y −280…−120) | `:781` vs `:767` | move the volume or the link |
| 11 | MINOR | rung pitch never specified | §7.1 | fix in the mesh |

### Doc conflicts resolved here

- `BUILD_ORDER.md:253` → **wrong**, already conceded by tower §5.1. Its other three
  objections stand.
- `LEVELS_TOWER_HOMEDAWN_SPEC.md:409` (agent height 120) → **wrong**, superseded by
  `LEVEL_BUILD_MASTER.md:449`. Same for `:675` on Home, which this document resolves
  the same way.
- `LEVEL_BUILD_MASTER.md:460-464` claims `bCanWalkOffLedges` is `false` on **both**
  pawns, citing `GNCharacter.cpp:49`. **The source says `true` at
  `GNCharacter.cpp:104`.** The master doc's claim is wrong for the player. The tower
  spec §5.3 `:1050` got this right and corrected the reasoning accordingly (the inset
  protects Grandpa, not the player). No navmesh number changes, but the doc is wrong
  and should be fixed.
- `level_home_spec_2026-09-27.md` → **does not exist**; home spec is
  `LEVELS_TOWER_HOMEDAWN_SPEC.md`, dated 2026-09-25.
- 18 perimeter walls, not 17.

### Not verified here

- Ladder rung pitch (`UNSPECIFIED` in both specs).
- Corridor bulkhead/transom heights on Home (`UNSPECIFIED` — the spec's stated
  mechanism for keeping Grandpa out of H2 has no dimension anywhere).
- `NavMeshBoundsVolume_0`'s actual transform in `L_ParkNight` (§9.5).
- Recast's exact link-filtering comparison (needs an in-editor probe; §7.2's
  r44/h192 recommendation is derived from the capsule values and is the safe choice
  either way).
- Wall segment thickness on the Park (assumed 30–40 cm for §9.4's arithmetic).

---

## 12. Copy-paste block

```
L_TOWERNIGHT
  RecastNavMesh-Default   AgentRadius 35   AgentHeight 190   AgentMaxSlope 44
                          AgentMaxStepHeight 35   AgentMaxClimb 35
                          TileSizeUU 24   CellHeightUU 4
  NavMeshBoundsVolume     Location (0, 0, 1050)   BoxExtent (1600, 1400, 2400)
                          EdgeInset 30
  6x NavLinkProxy         Width 90   AgentRadius 44   AgentHeight 192   Enabled False
  6x LadderVol            AreaClass NavArea_Null   tag Ladder   + spline
  3x ServiceSlot          90 W x 178 H x 105 D  -- mesh MUST stay 90 wide
  Z7 window               130 W x 180 H, sill flush at 1980

L_HOMEDAWN
  RecastNavMesh-Default   AgentRadius 35   AgentHeight 190   AgentMaxSlope 44
                          AgentMaxStepHeight 35   AgentMaxClimb 35
                          TileSizeUU 24   CellHeightUU 4
  NavMeshBoundsVolume     Location (400, 0, 550)   BoxExtent (1600, 1400, 1100)
                          EdgeInset 30
  FrontDoor               NavArea_Null while closed   (the level's only gate)
  CourtyardWell           NavArea_Null

L_PARKNIGHT
  RecastNavMesh-Default   AgentRadius 35   AgentHeight 190   AgentMaxSlope 44
                          AgentMaxStepHeight 35   AgentMaxClimb 35
                          TileSizeUU 48   CellHeightUU 4
  NavMeshBoundsVolume_0   Location (0, 0, 200)   BoxExtent (2000, 1800, 400)
                          EdgeInset 45     <-- confirm the existing transform first
  18x ParkWall  (N0-N4, S0-S3, W0-W3, E0-E4)
```
