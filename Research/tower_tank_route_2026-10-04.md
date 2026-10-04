# `L_TowerNight` — the tank is not a sealed vessel, and the hatch already exists

**Date:** 2026-10-04
**Lane:** READ-ONLY analysis. **One file created: this one.** No build, no test run, no editor, no
MCP call, no `Config/` edit, no `.uasset`/`.umap`/`.obj` written or modified. Engine source read at
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`.
**Read first, not re-derived:** `Research\tower_audit_2026-10-04.md` (864 lines),
`Research\tower_climb_route_2026-10-04.md` (750 lines),
`Research\climb_mechanic_spec_2026-10-04.md` (879 lines).

**Counting rules honoured:** `rg` never invoked. Every line count via
`[System.IO.File]::ReadAllLines`. **No `file:line` below is inherited from a brief** — every one was
re-read this session, and four were wrong (§7).

---

## 0. THE TWO ANSWERS, FIRST

### 0.1 ⛔ Is the tank closed? **NO. There is no lid and no solid floor.**

`SM_Tower_Tank` is **not a vessel**. Measured by three independent instruments (§1):

| what the prior lanes called it | what it is, measured exactly |
|---|---|
| "a **closed vessel** … a full interior floor at 1720 … a full face at 1960 … **no hatch**" | a **colander**: an open-topped, open-bottomed steel **ring** |

| element | exact measurement |
|---|---|
| "floor" at **z 1720** | a **40 cm-wide annular catwalk**, r **300.01 → 339.99**, area **80,188 cm²** = **99.7 %** of the annulus π(340²−300²)=80,398. **The Ø600 interior is 82.7 % hole.** |
| "roof" at **z 1960** | an **8 cm-wide rim ring**, r **332.00 → 340.04**, area **17,144 cm²** = **101 %** of π(340²−332²)=16,976. **The Ø664 interior is 96.3 % hole.** |
| "1224 verts at 1720 and 1224 at 1960 over ±340" ⇒ unbroken | **true, and irrelevant.** Those are the triangulations of the two annuli: 64 sectors at 2.81° pitch (floor) and 68 at 2.64° (rim). Vertex *count* cannot distinguish a ring from a disc; **area and radial extent can, and I measured both.** |

ⓔ **And the "no hatch" conclusion is not merely wrong — it is the mirror image of the truth.**
There is a **purpose-built access hatch**, 293 cm away, in the roof deck directly above.

### 0.2 ⛔ How does the player reach 1960? **Through a 100 × 100 cm hatch that is already cut, at (0, −300), with a 20 cm free step onto the roof deck at 1980.**

Measured by 1 cm sampling with **bisection to 1e-4 cm** on `SM_TowerRoofDeck.obj` (§1.3):

```
SM_TowerRoofDeck.obj, up-facing plane at z = 1980
   x [ -50.000, +50.000 ]    y [ -350.008, -249.988 ]
   -> 100.000 cm (X)  x  100.020 cm (Y),  centre (0.000, -299.998)
```

And it is not a hole in a surface — it is a **hatch**, with a lined throat and a raised coaming,
which I recovered from the geometry itself:

| part | triangles (exact z and y) |
|---|---|
| throat south wall | `z 1960.0..1980.0`, `x[-50,50]`, **`y = -350.0`** |
| throat north wall | `z 1960.0..1980.0`, `x[-50,50]`, **`y = -250.0`** |
| coaming, 20 cm proud of the deck | `z 1978.0..2000.0`, `x[-80,80]`, **`y = -350.0` and `y = -250.0`** |
| coaming returns | `z 1978..2000`, `x[-80,-50]` and **`x = -50, y[-350,-250]`** |

**Through-hole, not a pocket:** of **3,600** sample points strictly inside the hatch footprint,
**0** lie under any plate at z≈1960 (slab soffit), **0** under any plate at z≈1980 (deck floor), and
**0** inside any of the 12 coaming triangles. **It is clear from 1960 to 2000.**

**And the project's own generator calls it a hatch, by name, at three places** —
`_staging\geo\gen_level_shells.py:87`, `:161`, `:1508`:

> `:87` `//   (y -300..-100) NOR the roof-deck hatch (y -350..-250).  The upper`
> `:161` `//     neither this recess (y -300..-100) nor the roof-deck hatch (y -350..-250).`

ⓔⓔ **AND THE GENERATOR ALREADY DIAGNOSED THIS EXACT DEFECT AND FLAGGED IT. Read
`gen_level_shells.py:85-91` in full:**

> `85: //  PRE-EXISTING CONFLICT, NOT FIXED HERE: the ladder actors _15/_16 sit at`
> `86: //  OBJ y -42..28, which lines up with NEITHER the plinth recess`
> `87: //  (y -300..-100) NOR the roof-deck hatch (y -350..-250).  The upper`
> `88: //  circulation is already inconsistent in the built level and the plan`
> `89: //  forbids moving _11.._20 (plan:350), so this lane cuts the passage the`
> `90: //  geometry documents and leaves the ladder where it is. Flagged for the`
> `91: //  editor lane.`

ⓔ **The ladder's OBJ Y is −42..28 — which I measured independently from the committed roster**
(`Saved\shots\tower_rows_flat.txt`, `StaticMeshActor_16`, `Tower_Ladder_Z5_Z6`):
`loc=0,0,1720  s=1,1,0.571428571428571  bmin=-36.967700958252,-42,1720.00571582839
bmax=36.9677581787109,28,1960.00571986607`.
**Centre (0, −7). The hatch centre is (0, −300). The ladder is 293 cm away in Y.**

**This is not a new finding. It is a 2026-09-28 note that says "Flagged for the editor lane", and
the editor lane never moved it.** Nobody re-derived the tank afterwards, so the false "closed
vessel" reading survived two more lanes.

### 0.3 What that does to the brief's options

| option | verdict |
|---|---|
| **(a) cut an aperture** | ⛔ **MOOT AND UNNECESSARY.** You cannot cut a hole in a hole. **96.3 % of the tank's top is already open and 100.00 × 100.02 cm of the roof deck above it is already cut.** What is missing is not an aperture but a *climbable surface* through a shaft that is already clear. |
| **(b) lower the win to the 1592–1720 deck** | ✅ **NOT RECOMMENDED, and now provably unnecessary.** The gate is **floor-to-floor** (§3.3), the roof deck's floor is at **1980**, and **1980 ≥ 1960 with 20 cm to spare.** The win is reachable *as authored* once the ladder is under the hatch. Lowering it would delete the tower. |
| **(c) build the ladder verb** | ⚠ **Real, and needed for the five DECK gaps — but NOT for the tank.** The tank leg is two jumps and a step (§2.2). §3.2 shows what the verb is and is not for. |
| **(d) exterior route on the tank's flank** | ❌ **NOT NEEDED and worse** — the tank is a ring, so an exterior stair would have to climb the outside of an 8 cm rim from a Ø680 drum. **Superseded by the hatch.** |

---

## 1. RE-VERIFYING THE TANK, INDEPENDENTLY

### 1.1 The brief's path does not exist — first correction

The brief says read `E:\GNight\_staging\geo\SM_Tower_Tank.obj`. **That file does not exist.**
`Test-Path` = `False`. The file is one directory deeper:

```
E:\GNight\_staging\geo\out\SM_Tower_Tank.obj     338,183 B   mtime 2026-09-28 08:25:10
E:\GNight\_staging\geo\out\SM_TowerRoofDeck.obj  940,526 B   (and 27 sibling tower .obj)
```

### 1.2 Instrument 1 — exact vertex census and per-plane up/down census

No raster, no grid. Group all 4,584 vertices by exact Z, and classify every one of the 1,528
triangles by its **true** normalised normal (not the `sin θ` approximation `gameplay_tower.py:324`
uses).

`SM_Tower_Tank.obj` header, verbatim — this governs how the mesh may be measured:

> `# no vertex shared between faces; every element uniquely epsilon-`
> `# offset and every face shrunk 0.2 mm, so UE positional welding`
> `# cannot produce degenerate triangles.`

**Normal census over 1,528 non-degenerate triangles:**

| class | count |
|---|---|
| `nz ≥ 0.7` (up-facing) | **276** |
| `\|nz\| ≤ 0.3` (**vertical — walls, hoops, rungs, ladder**) | **1,232** |
| `nz ≤ −0.7` (down-facing) | **20** |
| sloped | **0** |

**So the tank is a real built object with 1,232 vertical faces.** It is not a stack of plates.
⛔ **Note for anyone reusing this: my first run printed "up-facing 1528 of 1528" because my filter
never tested `nz`. A face-normal filter that is not asserted against a known-vertical face will
silently accept everything.**

### 1.3 Instrument 2 — exact radial profile (the one that settles it)

For each flat up-facing plane: total triangle area, min/max vertex radius, and coverage against the
**full annulus** π(r₁²−r₀²). A ring cannot masquerade as a disc here.

```
SM_Tower_Tank.obj  --  ALL FLAT UP-FACING PLANES
  z          tris   area_cm2    r_min    r_max  full_annulus    cover%   shape
  1720.0     128    80188.1   300.01   339.99     80398.4      99.7%   ANNULUS
  1789.0       4      198.9   342.41   353.37     23958.7       0.8%   ANNULUS
  1874.0       2      815.2   340.69   352.63     26006.3       3.1%   ANNULUS
  1885.0       4      199.1   342.40   353.37     23966.6       0.8%   ANNULUS
  1888.0       2     1654.7   330.21   348.04     37993.7       4.4%   ANNULUS
  1960.0     136    17144.0   332.00   340.04     16975.8     101.0%   ANNULUS
```

ⓔ **Every up-facing plane in the tank is an ANNULUS. Not one reaches the axis.** The largest is the
floor at r 300–340. `cover%` of 99.7 % and 101.0 % says both are *complete* rings — there are no
missing sectors and no extra ones. **The tank is a colander and it is complete.**

### 1.4 The tank's complete inventory — every element, by Z band

Non-flat elements grouped by `(zmin, zmax)`, with radial extent and whether any up-facing plate sits
at their top:

| Z band | tris | radial extent | standable top? |
|---|---|---|---|
| 1712 → **1720** | 256 | r 300 → 340 | **YES — the 40 cm catwalk** |
| **1720 → 1960** | 288 | r 332 → 340 | the vessel wall (double-skinned: inner 328.9–329.9, outer 333.0–333.8 at z=1750) |
| 1772 → 1888 | 8 | r 330 → 348 | the **caged ladder** on the north wall |
| 1775 → 1789 | 16 | r 342 → 353 | ladder |
| **1780 → 1794** | **128** | **r 318 → 332** | ⛔ **NO up-facing plate at 1794** |
| 1786 → 1874 | 8 | r 341 → 353 | ladder |
| **1840 → 1854** | **128** | **r 318 → 332** | ⛔ **NO up-facing plate at 1854** |
| 1871 → 1885 | 16 | r 342 → 353 | ladder |
| 1900 → **1914** | **128** | **r 318 → 332** | ⛔ **NO up-facing plate at 1914** |
| **1952 → 1960** | 256 | r 332 → 340 | the **8 cm rim** |

ⓔ **The three "hoops" are 14 cm × 14 cm square-section RING BEAMS, not ledges.** Area check: a ring
at r_mid 325 of section 14 × 14 has lateral area `2π·325·14 · 2 (inner+outer) + 2·2π·325·14
(top+bottom)` = 57,178 cm². **Measured 57,021 cm².** They are closed beams with no walkable top, and
**they are the tank's worst problem — §2.3.**

### 1.5 Instrument 3 — exact scanlines and bisection (no raster at all)

Horizontal-plane crossings against all 1,528 triangles, paired into material segments, with anything
≤ 1 cm classified as the 0.2 mm shrink seam rather than material:

```
--- z= 1959.50  crossings= 544  material_segments=   6  material=    10.0 cm  OPENINGS= 266
        material: [-338.2..-336.1], [-335.3..-333.6], [-333.2..-332.0],
                  [ 332.0..333.2], [ 333.6..335.4], [ 336.1..338.2]
```

ⓔ **0.5 cm below the tank's "roof", the entire horizontal cross-section of the tank is 6 wall
segments totalling 10 cm of material, all of it at |x| 332–338. The 664 cm interior is empty.**

For flat plates a scanline is blind (a horizontal plane does not cross a horizontal triangle), so
for those I bisected the coverage function directly: 1 cm sampling, then 40 bisection steps on every
transition, giving **1e-4 cm** edges. On `SM_TowerRoofDeck.obj` z≈1980:

```
  X =    +0.0   MATERIAL : [-439.99..-50.00] w=389.99, [-50.00..50.00] w=100.00, [50.00..439.99] w=389.99
          OPENINGS : (none on this row)
  Y =    +0.0   MATERIAL : [-439.99..-350.01] w=89.98, [-249.99..440.00] w=689.98
          OPENINGS : [-350.01..-249.99] w=100.02      <-- the hatch
  X =  -300.0   OPENINGS : [-50.00..50.00] w=100.00    <-- the hatch
  X =  -260.0   OPENINGS : [-50.00..50.00] w=100.00
  X =  -340.0   OPENINGS : [-50.00..50.00] w=100.00
  X =  -380.0   MATERIAL : [-221.67..-50.00] ...       <-- hatch absent; plate's own edge at |x|=221.67
  Y =  +100.0   MATERIAL : [-428.24..428.23] w=856.47  <-- no hole on this column
```

ⓔ **Four rows through the aperture all return `[-50.00 .. 50.00] w = 100.00`, two rows above and
below it return solid material, and three columns return no hole. That is a rectangle, not a
speckle, and it is 100.000 × 100.020 cm.**

⚠ **A bug I introduced and caught, recorded because it is the same species as the five this project
already has:** my first interval pairing did `(t0,t1),(t2,t3),…` on the transition list. With an
**odd** number of transitions that silently *misaligns* every subsequent interval and drops the
last — and it produced a confident, wrong, "94 × 94 cm hole". Fixing it to track state from the
sample at `lo` gave 100.00 × 100.02. **A pairing bug reads exactly like a finding.**

### 1.6 ⛔ THE PRIOR LANE'S `743 vs 739.8` — THE ARITHMETIC, AND WHETHER IT DISCRIMINATES

**The arithmetic, as stated:** `739.8` is `(680/25)² = 739.84` — the **area of a full 680 × 680 face
expressed in 25 cm cells**. `743` was `hostable_cells` for the z=1960 bucket.

**It does not discriminate, and it is arithmetically incapable of doing so.** Three independent kills:

**Kill 1 — pure arithmetic, no code reading required.** The z=1960 up-facing surface is
**17,144 cm²** (§1.3, exact). `743 × 625 cm² = 464,375 cm²`. **The "hostable" figure is 27× the area
of the surface it claims to describe**, and it also exceeds the plate's own bounding box
(`680 × 680 = 462,400 cm²`). **No erosion of a 680 cm plate can return more cells than the plate has
cells.** A full plate would top out at `841` grid cells and a real erosion at
`((680−2·44)/25 + 1)² = 609`.

**Kill 2 — the code.** `gameplay_tower.py:352-355` in `_chamfer_distance`:

```python
dist = [[0.0 if mask[y][x] else big for x in range(w)] for y in range(h)]
...
    if dist[y][x] == 0.0:
        continue
```

ⓔⓔ **Every COVERED cell is assigned distance 0 and then skipped.** So the transform computes, for
each **uncovered** cell, its distance to the nearest **covered** cell — and `:469-472` then selects
`if row[i] >= need` with `need = 44/25 = 1.76`.

**The selection therefore picks cells that are NOT on the floor.** It is the exact complement of
what the docstring at `:353-358` says it does (*"a covered cell survives iff its distance exceeds
the agent radius"*). **The erosion is inverted.**

**Proof on a synthetic full 680 × 680 plate** (two triangles, cell 25, agent r 44), using the
project's own arithmetic:

```
grid 29x29 = 841 cells, need = 1.76
  covered (the surface)  = 729 cells
  reported 'hostable'    =  57 cells
  INTERSECTION            =   0            <<<
  hostable subset of surface?  False       <<< MUST be True for an erosion
  a correct erosion of a full 680 plate keeps at most ((680-2*44)/25+1)^2 = 609.1 cells
```

**`INTERSECTION = 0` is structural.** No geometry, at any resolution, can make that set a subset of
the surface. ⓔ **Every `hostable_cells` figure in `gameplay_tower_report.json` is a count of VOID.**

**Applied to the tank, reproducing the report's own code path:**

```
SM_Tower_Tank.obj z~1960   triangles surviving stage1's gate: 136
   grid 29x29 = 841 cells, need = 1.76
   REPORT SAYS hostable_cells = 743
   RECOMPUTED                  = 673          (differs - see below)
   covered (the ACTUAL surface) =  29 cells = 18,125 cm2
   hostable INTERSECT covered  =   0
   hostable SUBSET of surface? =   False
```

⚠ **I could not reproduce the exact integers (673 vs 743, 521 vs 572), and I say so rather than
paper over it.** Cause: `stage2` buckets by `abs(buckets[-1]["z"] - z) <= z_tol` in **triangle
iteration order** (`gameplay_tower.py:326` compares only against `buckets[-1]`), so its bucket
contents are order-dependent — the same defect the climb-route lane recorded at its §6.5. The two
structural facts that decide the question — `INTERSECTION = 0` and `covered = 29 of 841 cells` —
reproduce exactly, and neither depends on the integer.

ⓔ **So the reading was inverted end to end. `743` counts the Ø664 VOID; `739.8` counts the FLOOR.
Comparing them proved nothing, and the "unbroken face" conclusion was a false confirmation produced
by an instrument counting the wrong thing.**

### 1.7 ⛔ A SIXTH INSTRUMENT DEFECT, upstream of all of it

`gameplay_tower.py:233`:

```python
if abs(a[2] - b[2]) < 1e-6 and abs(a[2] - c[2]) < 1e-6:
    tris.append(((a[0], a[1]), (b[0], b[1]), (c[0], c[1]), a[2]))
```

ⓔ **`stage1` keeps only triangles that are EXACTLY axis-aligned in Z, to 1e-6 cm.** The OBJ header
says every vertex is *"uniquely epsilon-offset"*, so this gate is doing far more damage than it
looks. Measured across the whole tower:

```
  obj                              tris  flat<1e-6  flat<0.02   TRUE_up    kept%
  SM_TowerDecks.obj                3540       1196       1196       598    33.8%
  SM_TowerRoofDeck.obj             4200       1180       1180       666    28.1%
  SM_TowerShaft.obj                 768        168        168       128    21.9%
  SM_Tower_Tank.obj                1528        296        296       276    19.4%
  ...
  ALL 28 tower objs              235332      32658      33154     46413    13.9%
```

ⓔ **86.1 % of the tower's triangles never reach the instrument.** `flat<1e-6` and `flat<0.02` are
identical for every mesh, so the survivors are exactly flat and everything else is discarded. The
tank contributes **296 of 1,528** triangles; the other 1,232 vertical faces — every wall, every ring
beam, every ladder rung — are structurally invisible to it.

**Consequence for this lane's brief:** `gaps`, `links`, `ladder_islands`, `roof_reached`,
`gaps_player_cannot_clear: 6` and `worst_shortfall_cm: 274.4` are all downstream of a void count and
a 14 %-of-triangles sample. **They are not measurements of this level.** I did not re-derive them
because that is a different lane's job, and I flag them rather than silently relying on them.

### 1.8 ⛔ POSITIVE CONTROL — required before any zero here is believed

A hole detector is worthless without a mesh **known** to have a hole. Method: rasterise one Z
plane's up-facing triangles at 2 cm, one 3×3 binary close (to swallow the documented 0.2 mm shrink
seams), flood the **uncovered** cells inward from the grid border — anything uncovered but
unreached is an interior hole.

| mesh @ z | coverage | **interior holes found** |
|---|---|---|
| **`SM_TowerDecks` @ 400** (positive control) | 26.9 % of bbox | ⛔ **12** — incl. **110 × 432 cm** at x[108..216], **50 × 432 cm** at x[−154..−106], **22 × 432 cm** at x[−214..−194], and **20 × 132 cm** at x[−8..10] y[−64..66] |
| **`SM_TowerDecks` @ 1600** (negative control) | **98.8 %** | **0** — a genuinely solid plate |
| `SM_Tower_Shaft` @ 1196 | 4.0 % | 0 (its void is a full-width absence, not an enclosed hole) |
| **`SM_Tower_Tank` @ 1720** | 17.0 % | ⛔ **1 — 590 × 590 cm at x[−294..294] y[−294..294]** |
| **`SM_Tower_Tank` @ 1960** | **3.6 %** | ⛔ **1 — 654 × 654 cm at x[−326..326] y[−326..326]** |
| **`SM_TowerRoofDeck` @ 1980** | 78.5 % | ⛔ **1 — 94 × 94 cm at x[−46..46] y[−346..−254]** |
| `SM_TowerRoofDeck` @ 1984 | 5.0 % | 0 |

✅ **The instrument reports 12 holes on a mesh that has them and 0 on a mesh that does not. The two
zeros at `SM_TowerDecks @ 1600` and `SM_TowerRoofDeck @ 1984` are earned, and they license the
tank's two holes.**

⚠ The raster reads the tank's holes 6 cm/side **under** the exact radial measurement (654 vs
664.0; 590 vs 600.0) — cell-centre sampling at 2 cm plus the 3×3 close. **The exact figures in §1.3
and §1.5 supersede the raster everywhere they differ**, and I use the raster only for *hole/no-hole*
and for the positive control.

### 1.9 ⛔ `.obj` vs the in-engine mesh — is this the geometry that ships?

`Content\Art\Tower\SM_Tower_Tank.uasset` is 115,865 B, mtime **01.10.2026 20:53:59**; the `.obj` is
28.09. A stale `.obj` would invalidate everything above, so:

| | `StaticMeshActor_3` world bbox, roster 29.09 | `.obj` measured today |
|---|---|---|
| Tank | `bmin −339.999969482422, −339.999969482422, 1712.00146484375`<br>`bmax 339.999969482422, 352.578735351562, 1960.01000976562` | X −340.000000…340.000000 · Y −352.579…340.000 · Z 1712.001…1960.010 |
| Roof deck | `bmin −439.999816894531, −439.999816894531, 1960`<br>`bmax 439.999816894531, 439.999816894531, 2170.01025390625` | X ±440.000000 · Y ±440.000000 · Z 1960.000…2170.010 |

✅ **Agreement to float32 precision on all six faces of both meshes, across a 3-day gap and a
re-import.** The `.obj` is the shipped geometry. (The ladder roster row likewise matches
`SM_TowerLadder.obj`'s X ±36.968 exactly.)

---

## 2. THE ROUTE — WHAT EXISTS, WHAT IS MISSING, AND WHAT EACH OPTION COSTS

### 2.1 The authored vertical chain, measured

| leg | from → to | rise | what exists | verdict |
|---|---|---|---|---|
| Z0 → Z1…Z4 | 0 → 400 → 800 → 1200 → 1592 | 400 cm pitch | `Tower_Ladder_Z0_Z1 … Z3_Z4`, `Loc z` 0/400/800/1200, 420 cm each | 45 cm step vs 400 cm pitch ⛔ **needs (c) or stairs** |
| Z4 → tank | 1592 → 1720 | 128 | `Tower_Ladder_Z4_Z5`, `Loc z 1600`, **Z scale 0.285714**, lands `1600 + 420 × 0.285714 = 1720.0` | ⛔ **blocked by the shaft-shell cap, §2.4** |
| **tank → roof** | **1720 → 1980** | **260** | **catwalk + caged ladder + 100×100 hatch** | ✅ **the gap analysis below** |
| roof → window | 1980 → x 2610 | horizontal 2.6 m | `SM_TowerBridge` x 437…2644, z 1894…2163; `Tower_ShopWindow` x 2610…2692 | ✅ walkable; `GDD.md:204`'s objective |

### 2.2 ✅ The tank leg, step by step — 260 cm in five movements

**The five, with the clearance arithmetic for each:**

| # | movement | rise | evidence it fits |
|---|---|---|---|
| 1 | stand on the catwalk at **1720** | — | 40 cm wide annulus. ⛔ **see §2.3 — impassable as built** |
| 2 | onto the caged ladder's bottom landing at **1772** | **52** | ≤ apex **117.55** ✓. Head at `1720+164+52 = 1936`; clear of rib 3 (1900–1914) **only if the capsule stays at r > 332**, and the cage sits at r 324–353 ✓ |
| 3 | climb the cage to its top landing at **1888** | 116 | the cage's own rungs/landings; `1888` has a **1,655 cm²** up-facing plate, r 330.21–348.04 |
| 4 | out through the hatch to the deck at **1980** | **92** | ≤ apex **117.55** ✓. Plan clearance: hatch **100.00 cm** vs capsule **68 cm** → **32 cm total, 16 cm per side**. The capsule rises through a throat that is open 1960→2000, so its head at 2144 is in open air above the coaming |
| 5 | out of the well onto the roof deck | **20** | ≤ `MaxStepHeight` **45.000000** (`DefaultEngine.ini:896`, re-read today) → **a free step over the coaming** |

ⓔ **Both jumps (52 and 92 cm) are inside the player's shipped 117.55 cm apex, and both step-ups
(20 cm) are inside the 45 cm step height. The tank leg needs NO new mechanic and NO new geometry —
once §2.3 is resolved.**

**Why the gate is satisfied, exactly.** `GrandpaNightGameMode.cpp:157-166`, re-read today:

> `159: //     (PlayerLoc.Z - ChaseOrigin.Z) >= EscapeHeightCm`
> `162: // CENTRES, not feet. The capsule half-height is therefore subtracted twice`
> `163: // and cancels exactly: the gate is FLOOR TO FLOOR`

So `EscapeHeightCm = 1960.0f` (`:226`) is a **floor-to-floor rise of 1960 cm.** Standing on the roof
deck's floor at **1980** satisfies it with **20 cm to spare** — measured from the floor at chase
start, not from z=0, and the tank rim at 1960 satisfies it exactly, which is almost certainly where
the number came from.

### 2.3 ⛔ The tank's real blocker is not the top — it is the catwalk and the three ring beams

ⓔ **This is a finding no prior lane could have reached, because all three believed the tank had a
solid floor at 1720.**

**The catwalk is 40 cm wide. The player capsule is 68 cm in diameter. The nav agent is 88 cm.**
`GNCharacter.cpp` `InitCapsuleSize(34.0f, 82.0f)` → 68 cm; `AgentRadius = 44.000000`
(`DefaultEngine.ini:896`) → 88 cm. **Neither pawn fits a 40 cm ledge, let alone walks it.**

**And the three ring beams make it worse than merely narrow.** Measured: r **318.00 → 332.00**, i.e.
14 cm square section, at z 1780–1794, 1840–1854, 1900–1914 — 60–74 cm, 120–134 cm and 180–194 cm
above the catwalk floor. A player standing on the catwalk has a capsule from 1720 to **1884**, so
**ribs 1 and 2 pass through their body**, and both are on the catwalk's radial band.

| radial lane on the catwalk | clear width | vs 68 cm capsule |
|---|---|---|
| r 300 → 318 | **18 cm** | ⛔ |
| r 318 → 332 (the ribs) | 0 cm | ⛔ |
| r 332 → 340 | **8 cm** | ⛔ |

⛔ **There is no lane. Crouching does not help either** — `CrouchedHalfHeight` 40 cm gives an 80 cm
capsule, and rib 1 at 60–74 cm is still inside it. **The catwalk is impassable as authored, in
every posture, for both pawns.**

⚠ **Scope note, stated rather than hidden:** the *ladder* route (movements 2–5) starts on the cage's
own bottom landing at 1772 and does not require walking the full circumference — a player could
reach the cage's foot from the r 332–340 lane or by a 52 cm hop. So **§2.3 may be survivable without
editing the ribs**, but **it is not walkable**, and I am not going to call an 8 cm lane a route.
`UNVERIFIED` whether the cage's foot is reachable from the catwalk without the ribs being crossed;
that needs a PIE session with a real pawn.

### 2.4 ⛔ The 1592 → 1720 leg is blocked by the shaft-shell cap — `UNVERIFIED` for V2

`_staging\geo\gen_level_shells.py:61-74` (A1) added a cap at **z 1692–1712**, and **A2 — the hole that
would have let the ladder through it — was RETRACTED** at `:145-163`:

> `145: # A2 IS RETRACTED.  There is no hole.  It used to be:`
> `159: #  2. THE HOLE DID NOT EVEN SERVE THE LADDER IT WAS CUT FOR.  The A2 note`
> `160: #     concedes it: the ladder sits at OBJ y -42..28, which lines up with`
> `161: #     neither this recess (y -300..-100) nor the roof-deck hatch (y -350..-250).`

**`ceiling_coverage()`** (`gen_level_shells.py:358-397`) is the correct instrument and the generator
says so itself at `:364-365`: *"The old A1 fan had 11 points, all of them outside the hole, which is
exactly how a 2 % leak reported as 0."*

⚠ **I could not measure the cap on the shipped mesh.** The map references
**`SM_Tower_ShaftShell_V2`**; the only `.obj` on disk is `SM_Tower_ShaftShell.obj` (40 verts, 20
tris, local z −721…721, cap plate 1,081,600 cm² at local 721 → world 1712 at `SHELL_ACTOR =
(0.0, 0.0, 991.0)`). The audit already flagged V1 as possibly orphaned. **Whether V2 has a ladder
duct through 1692–1712 is `UNVERIFIED`, and the documented state is "solid, 98 % covered."** ⛔ So the
Z4→tank leg is blocked on paper, and the retraction's own reason 2 is *this lane's* question.

### 2.5 The four options, costed

#### (a) Cut an aperture — ⛔ MOOT. **0 h, because it is already done.**

There is nothing to cut. **96.3 % of the tank's top has no surface at all**, and the roof deck above
it already carries a **100.000 × 100.020 cm** lined, coamed, through-hole at (0, −300).

ⓔ **The authoring route that exists, for the record.** The project has **no boolean-subtract-with-void**
in its primitive set. It does not need one: `gen_level_shells.py` writes `.obj` quads directly
(`Mesh.box` / `m.beam` / `ring_flat` / `frame_flat`, `:309-327`), and the hatch's throat and coaming
are four `m.box` calls each. **If a bigger opening were ever wanted, it is four numbers in a
generator, not a modelling operation.** ⛔ **And it would break the seal visually** — you would be
looking down the tower's main light well from the roof deck. **Do not widen it.**

#### (b) Lower the win below the tank — ✅ NOT RECOMMENDED. **0.25 h, and it is a deletion.**

`EscapeHeightCm` is a single float at `GrandpaNightGameMode.cpp:226`. `Tower.EscapeRadiusCm = 0.0f`
at `:152`, so `:1644-1651` is a pure vertical gate with the horizontal term disabled outright.

**The argument FOR:** it is one token; it makes `CHASE_2` winnable the moment *any* vertical route
exists; it is robust to every unknown above.

**The argument AGAINST, and it is decisive:** ⛔ **it is not needed.** The gate is floor-to-floor and
the roof deck's floor is at **1980** — **20 cm above the gate.** Lowering it to, say, 1592 would
make the whole tower's climb irrelevant to its own win condition.

**And `GDD.md:204` says what the tower's climax is** (read with explicit UTF-8 this session — the two
prior lanes could not and marked it unread):

> `204: Вертикальный уровень: старая водонапорная башня завода. Дед-эндоскелет ходит ВНИЗУ — его шаги
> отзываются в железных настилах (дождь барабанит по крыше — вся башня гудит). Механика высоты: чем
> выше Игнат, тем тише он для Деда, но металл выдаёт скрипом. Цель: пролизть в окно сушильного цеха.`

**«Цель: пролизть в окно сушильного цеха» — the objective is to get through into the drying shop's
window.** That is `Tower_ShopWindow`, x **2610…2692**, z **1964…2230**, reached from the roof deck
across `SM_TowerBridge` (x 437…2644, z 1894…2163). **Lowering the win to a mid-tower deck deletes the
climb that the phase exists to be, and puts the win 2.6 m short of the objective.**

⛔ **`GDD.md:232`, verbatim:** `CHASE_2 (Фаза 3→4): вертикальная погоня по башне: Дед лезет следом по
лестнице, Игнат прыгает по настилам, падение = смерть.` — *"Grandpa climbs the ladder behind you."*
**A win below the top of the tower makes that sentence false.** See §3.

**Who should decide:** LO. But the recommendation is **do not lower it** — not because it is
expensive, but because it is **unnecessary** and it deletes the phase's own objective.

#### (c) Build the ladder verb — ⚠ Needed for the five DECK gaps. **Not for the tank.**

The seam is already sited and its cost already costed twice (19–34 h, then 20–37 h); I do not
re-derive it. What this lane adds:

ⓔ **It would NOT help inside the tank, and must not be aimed there.** The tank leg is two jumps
(52, 92 cm) and a 20 cm step — all inside the shipped 117.55 cm apex and 45 cm step. A climb verb
aimed at the tank would be solving a problem that the hatch already solved.

**Its real target is the deck chain**: 400 cm pitch vs 45 cm step, ×4, and
`Tower_Ladder_Z0_Z1 … Z3_Z4` are already placed base-to-summit with 20 cm overlaps. ⛔ **But note the
ladder's own clearance, measured:** `SM_TowerLadder.obj`'s stringers sit at x ±30.010 with distinct X
at ±30.0 / ±26.7 / ±25.0 / ±22.7, and its rungs are **53.97 cm long × 4.00 cm deep at a 30 cm pitch**.
**The clear gap between the stringers is ~45–50 cm against a 68 cm player capsule.** So a climb verb
**must** run kinematically with ladder collision suppressed — it cannot be a capsule that fits
between the rails. That is the normal implementation of `PhysCustom` and it is consistent with the
costed design, but it means the ladder's **collision setup is load-bearing** and is
`UNVERIFIED` (both count APIs are banned instruments).

#### (d) Exterior route on the tank's flank — ❌ NOT NEEDED, and geometrically worse.

The nav volume permits it: `NavMeshBoundsVolume_0`, `loc=(0,0,1050)`, `scale=(11,11,24)`,
`bmin=(−1100,−1100,−1350)`, `bmax=(1100,1100,3450)` — the tank's full height sits inside with
**1,220 cm to spare** (`tower_audit` §8.2's arithmetic, which I re-check and confirm).

But: the tank is a **ring**, not a drum, so an exterior stair would have to climb the outside of an
**8 cm rim** on a Ø680 shell, from the deck at 1592 to the roof deck at 1980 — **260 cm around a
circumscribed square of side 680**, needing a run of `6 × 43.33 / tan42° ≈ 289 cm` per flight and
therefore a **switchback tower bolted to the outside of the tank**, which changes the level's
silhouette (the thing the climb-route lane already flagged) and would be visible from the bridge.
**Superseded by a hatch that is already cut.** Cost: geometry 3–4 h, and it is strictly worse.

---

## 3. THE ANTAGONIST'S HALF

### 3.1 ⛔ The line has drifted a THIRD time. Re-derived today.

`GNThreat.cpp` is **2,146 lines** (`ReadAllLines`):

```
877: GetCharacterMovement()->bCanWalkOffLedges = false;
878: GetCharacterMovement()->JumpZVelocity = 0.0f;
850: GetCapsuleComponent()->InitCapsuleSize(44.0f, 96.0f);
229: static constexpr float GNNavProbeVerticalSnapCm = 200.0f;
168: static constexpr float GNNavProbeExtentCm = 200.0f;
659: return FVector(GNNavProbeExtentCm, GNNavProbeExtentCm, GNNavProbeVerticalSnapCm);
```

ⓔ **`JumpZVelocity = 0.0f` is `:878`.** History: `:694` (climb spec) → `:848` (climb route) →
**`:878`**. `InitCapsuleSize(44, 96)` is `:850`: `:582`/`:666` → `:820` → **`:850`**.
`GNNavProbeVerticalSnapCm = 200.0f` is **still `:229`** ✓ and the split-extent fix at `:659` is in
source ✓ — the climb-route lane's §7.2 refutation of the "uniform cube" premise **stands**.

### 3.2 Is an unwinnable-by-the-antagonist finale a bug or the design? — **The project answers both ways, in writing.**

**The GameMode says he follows you.** `GrandpaNightGameMode.cpp:116-122`, re-read today, ASCII:

> `116: //   Stalk, NOT Charge = he climbs a ladder behind you. StalkSpeed 260 is`
> `117: //                     half of ChargeSpeed, and a 520 cm/s endoskeleton on`
> `118: //                     a water-tower ladder is not a chase, it is a bug that`
> `119: //                     leaves no room for the traversal. This is the single`
> `120: //                     most important difference between the two beats:`
> `121: //                     CHASE_1 you outrun the noise, CHASE_2 you cannot`
> `122: //                     outrun him at all - you only have to not fall.`

ⓔ **"CHASE_2 you cannot outrun him at all — you only have to not fall."** That sentence is only
meaningful if **he is coming up behind you.** And `LoseDistanceCm = 3000.0f` (`:227`) with a **3D**
`GetChaseContactDistance()` means a climber at +1960 cm sits 1,960 cm away — **inside** the 3,000 cm
lose radius, so the chase deliberately *survives* the climb. **The code is built for a follower.**

**The GDD says he does not.** `GDD.md:204`: **«Дед-эндоскелет ходит ВНИЗУ»** — *the endoskeleton
walks BELOW* — and **«чем выше Игнат, тем тише он для Деда»** — *the higher you are, the quieter you
are to him.* ⛔ **And `GDD.md:232` contradicts `:204` in the same document:** «Дед лезет следом по
лестнице».

**So: `GDD.md` contradicts itself (as the tower audit already found for the phase list at `:77-79`
vs `:202-208`), and `GDD.md:232` agrees with the GameMode while `GDD.md:204` does not.**

### 3.3 ⛔ My reading, with evidence and a recommendation — **not a ruling**

ⓔ **It is a defect, and here is the discriminating argument.**

`GDD.md:204`'s «ходит ВНИЗУ» describes **ambient presence** — he is *at the bottom of the tower*,
his footsteps echoing through the decking, and height is what breaks his tracking. That mechanic is
**not implemented** (the tower audit §4.2: `HeightCm` has 42 hits, **all** in tests and in the
GameMode's own chase-height gate; loudness is not a function of Z anywhere), so today `:204` describes
nothing that runs.

`GDD.md:232` + `GrandpaNightGameMode.cpp:116-122` describe **the chase beat**, and they are the more
specific document. `:122` is a sentence about *gameplay feel* — "you only have to not fall" — and it
**cannot be true if he stays below**: if he cannot follow, the correct strategy is "climb", and the
`FallDeathHeight 150` clause (`:113-115`) becomes decorative.

⛔ **And the strongest single piece of evidence is the gate itself.** `EscapeHeightCm = 1960` is a
**floor-to-floor** test (`:157-166`). A gate that measures how high *you* got is only a chase if
something is coming up behind you. With `JumpZVelocity = 0.0f` (`GNThreat.cpp:878`) the answer is
**nothing is coming**, and the beat degenerates into a stair-climb timer.

**Recommendation — evidence, not a ruling, because this is a whole-product question:**

1. **`GDD.md:232` and `GrandpaNightGameMode.cpp:116-122` are the governing text.** Make the
   antagonist able to follow, slowly. The engine ships the seam — `NavLinkCustomInterface.h:70-73`'s
   `OnLinkMoveStarted` can intercept a vertical `FNavLink`'s traversal — and the project has **0**
   references to `NavLinkProxy` / `NavLinkCustom` / `OnLinkMoveStarted`, so nothing has been built
   and nothing is in the way.
2. **`GDD.md:204`'s height↔loudness mechanic is the better use of the same effort**, and it is the
   one thing on the tower that is *named in the phase's own first line*. Implementing it delivers
   `:204` without contradicting `:232`: he tracks you by ear, height makes you quieter, and the
   ladder's «металл выдаёт скрипом» gives you a reason to avoid it.
3. **⛔ Either way, this is LO's call and not mine.** A horror finale where the antagonist cannot
   follow you up is a legitimate and common design — but then `GDD.md:232` and
   `GrandpaNightGameMode.cpp:122` are both **wrong on paper** and should be amended, because a
   future lane will read them and re-derive this exact question. **The cheapest thing LO can do here
   is a one-line decision written into `GDD.md`, whichever way it goes.**

---

## 4. THE NAVMESH CONSEQUENCE OF EACH OPTION — AND AN ACCEPTANCE DESIGN THAT CANNOT REPEAT THE LAST FIVE BUGS

### 4.1 The three banned instruments, and what each would have said here

| banned | what it would have reported on the tank, and why that is wrong |
|---|---|
| `line_trace_single` | `null` 0/5 in the park; floor height and `impact_normal.z` unverifiable. It cannot distinguish the catwalk from the void below it. |
| `find_path_to_location_synchronously` | links 0/840 in the park; every island count from it is an artefact. ⛔ **It also cannot see the hatch**: a 100 cm square is narrower than the 88 cm agent × 2 plus clearance, and a path query never traverses a hole. |
| `project_point_to_navigation` **without an explicit `query_extent`** | defaults to `(0,0,0)`, matches nothing, produced **1,681** false "no floor" readings. On the tank it would report "no floor" at 3,600 of 3,600 hatch sample points — **the correct answer for the wrong reason.** |

### 4.2 ⛔ The design rule this produces

ⓔ **For this work, the primary instrument must be `.obj` geometry, read directly, at exact
resolution — because `SM_Tower_Tank.obj` and `SM_TowerRoofDeck.obj` are the shipped geometry (§1.9)
and the questions are all "is there a surface here", which is a geometry question.**

**Every projection that must still touch the navmesh passes an explicit extent ≥ `(50, 50, 250)`** —
which is `DefaultEngine.ini:896`'s own `DefaultQueryExtent=(X=50.000000,Y=50.000000,Z=250.000000)`,
re-read today, 898 lines, `:895 !SupportedAgents=ClearArray`.

**And the project's own test file already prescribes the correct navmesh method, at
`GameplayTowerTests.cpp:1163-1173`** (1,264 lines today) — verbatim:

> *"sample a 3D grid over the whole bounds volume, run ProjectPointToNavigation on each sample, and
> record BOTH the on-mesh count AND the adjacency link count between neighbouring samples. **A count
> without adjacency cannot distinguish one island from many.**"*

⚠ **But that prescribed method is now partly unusable:** its adjacency link is
`find_path_to_location_synchronously`, which is banned and links 0/840 in the park. **The test's
own skip message names a method built on an instrument that has since broken.** Recording it rather
than quietly substituting a different one.

### 4.3 Per option

| option | navmesh effect | nav work required |
|---|---|---|
| **(a) hatch, as authored** | **NONE.** A 100 cm square is **narrower than the 88 cm agent's working width**, so Recast will not generate a navmesh polygon in the throat — **correctly.** The catwalk (40 cm) and the rim (8 cm) are likewise unnaved. **The tank is a player-only space, by geometry.** | **zero.** Do **not** try to nav the tank. |
| **(b) lower the win** | none | zero |
| **(c) ladder verb** | **must not touch the player.** For the antagonist, `UNavLinkCustomComponent` per ladder is a separate, additive decision (§3.3) | 6 link actors, or 6 stairs |
| **(d) exterior stair** | a 42° flight inside ±1,100 **is** navmesh, and Recast walks it with `walkableClimb = 45` — **no code, no config** | rebake only |

ⓔ **A consequence worth stating plainly: with (a) alone, the antagonist provably cannot follow the
player into the tank — and that is a property of the geometry, not of his `JumpZVelocity`.** The
catwalk is 40 cm and the rim 8 cm against an 88 cm agent. §3's decision therefore **cannot be
deferred to a navmesh question**; it has to be made on the GDD.

---

## 5. RECOMMENDATION

### 5.1 The scores

| | geometry | code | editor lanes | tests | total | closes |
|---|---|---|---|---|---|---|
| **0. Move `Tower_Ladder_Z5_Z6` to (0, −300, 1720)** | **0** | **0** | **1** | 0 | **1 editor lane** | **the tank leg + the win gate** |
| **1. Widen the catwalk, or cut one ring beam** | 1–2 h | 0 | 1 | 1 h | **2–4 h** | makes the catwalk passable |
| **2. Re-cut the shaft cap (1692–1712) around the ladder** | 0.5–1 h | 0 | 1 | 1 h | **2–3 h** | the Z4 → tank leg |
| **3. Ladder verb (deck chain)** | 0–2 h | 13–22 h | 2–4 h | 3–5 h | **20–37 h** | the four 400 cm deck gaps |
| **4. Antagonist follows (nav link + his own climb)** | 0 | 6–11 h | 2 | 2–3 h | **10–16 h** | makes `:232`/`:122` true |
| **5. Height↔loudness mechanic** | 0 | 4–8 h | 0 | 2 h | **6–10 h** | makes `:204` true |
| ~~(a) cut an aperture~~ | — | — | — | — | **0 — already cut** | — |
| ~~(b) lower the win~~ | — | — | — | — | **0.25 h — a deletion** | — |

### 5.2 What I recommend, in order

1. **⛔ FIRST, and it is one transform: move `Tower_Ladder_Z5_Z6` from `(0, 0, 1720)` to
   `(0, −300, 1720)`.** It is already 240 cm long and already lands `1720 → 1960`. The hatch is
   already cut, lined and coamed at (0, −300). **The generator wrote this conflict down on 2026-09-28
   and flagged it for the editor lane; the editor lane never actioned it.** This is the highest
   yield-per-hour item in the entire tower by an order of magnitude, and it costs nothing but an
   editor lane. ⚠ **Its placement must be checked against the cage** — the ladder is 73.94 cm wide in
   a 100.00 cm throat, giving **13.03 cm per side in X and 8.0 cm in Y** at (0, −300); centring it
   (origin ≈ (0, −307)) balances that to ≈ 1 cm / 29 cm. **`UNVERIFIED` in-engine.**
2. **Then make the catwalk passable** (item 1). 40 cm against a 68 cm capsule is not a route, and
   three 14 cm ring beams at chest height leave an 18 cm lane. Cheapest honest fix: **delete one
   ring beam** (128 triangles, one generator loop) and **widen the annulus** from r 300 to r 280,
   which takes the lane to 38 cm — still under 68, so this is a *horror* fix, not a *walkway* fix, and
   that is the right answer for this game.
3. **Then re-cut the shaft cap** (item 2) so the Z4 → tank leg exists at all.
4. **Then the ladder verb** (item 3), aimed at the **four 400 cm deck gaps** — **never at the tank**,
   which the hatch already solved.
5. **⛔ And write the antagonist decision into `GDD.md` before anyone builds it.** §3.3.

### 5.3 What each does to horror pacing

- **Hatch only (items 0–2)** — the tower becomes a **committed single ascent**: a 40 cm catwalk over
  a 240 cm well, three unseen ring beams at chest height, then a 100 cm hole with a 20 cm curb. You
  emerge onto the roof and the bridge east to the window. **The player never chooses; they endure.**
  For a horror game that is the correct first version, and it is the cheapest one.
- **+ ladder verb (item 3)** — two routes per deck, and *that* is where the GDD's height mechanic
  gets its teeth: **the stair is fast and quiet, the ladder is slow and Grandpa hears it.** A real
  decision, made per 400 cm, in a game about being heard. **This is the version `GDD.md:204`
  describes and the version to build second.**
- **+ antagonist follows (item 4)** — the tower stops being an escape and becomes a **pursuit up a
  100 cm hole**, which is the strongest horror image available in this level and the one
  `GrandpaNightGameMode.cpp:122` was written for. **It also removes the player's only real tactic
  (climb away), so it should land after the level is traversable, not before.**

---

## 6. ACCEPTANCE CRITERIA — AND ⛔ WHAT A FAIL LOOKS LIKE VERSUS A HARNESS BUG

> ⛔ **This project has now had six instrument defects that all read as green passes** (§1.6, §1.7,
> plus the three AGENTS.md already records). **A criterion that cannot distinguish a defect from its
> own harness is not a criterion.** Every row below states both.

### 6.1 ⛔ BEFORE ANY OF IT — re-measure, because the prior numbers are void

| | |
|---|---|
| **PASS (static, no editor)** | A re-run of the geometry census prints, for `SM_Tower_Tank.obj`: `z 1720 tris=128 area=80188.1 r_min=300.01 r_max=339.99 cover=99.7% ANNULUS` and `z 1960 tris=136 area=17144.0 r_min=332.00 r_max=340.04 cover=101.0% ANNULUS`; and for `SM_TowerRoofDeck.obj`: an aperture of **100.000 × 100.020 cm** with bisection edges within `0.001 cm`. |
| **FAIL (real)** | Any of those three numbers changes after an art pass. |
| **⛔ HARNESS BUG** | A hole count from the 2 cm raster. It reads the tank's holes **6 cm per side under** the exact value (§1.8). **Never quote a raster edge.** |
| **⛔ HARNESS BUG** | **Any number taken from `gameplay_tower_report.json` without re-derivation** — `hostable_cells` counts void (§1.6) and `stage1` discards 86 % of triangles (§1.7). |

### 6.2 The ladder relocation (item 0) — the one that matters

| | |
|---|---|
| **PASS (static)** | `Tower_Ladder_Z5_Z6` world bbox reads `y` within `[−349, −279]` and `z` `[1720.006, 1960.006]`; and its footprint lies inside the hatch's `x[−50,50] y[−350.008,−249.988]` with **≥ 8 cm clearance on every side**. |
| **PASS (static)** | `1720 + 420 × 0.571429 = 1960.0057` still holds — **do not touch the Z scale.** |
| **FAIL (real)** | The ladder's `z` span no longer terminates at the throat soffit, i.e. `1960.006 − 1720.006 ≠ 240.000`. |
| **FAIL (real)** | The ladder's footprint crosses `x = ±50` or `y = −350.008` — it would be **embedded in the coaming**, which stands 20 cm proud from 1978 to 2000. |
| **⛔ HARNESS BUG** | A `bmin/bmax` from a roster that predates the move. `Saved\shots\tower_rows_flat.txt` is **29.09**; re-read the live map. |
| **⛔ HARNESS BUG** | Verifying clearance with `get_simple_collision_count` / `get_convex_collision_count`. **Both are banned and they contradict each other** — a mesh built deliberately collision-free reports `convex = 1`. **Neither is evidence of anything.** |

### 6.3 The win gate (the thing this lane exists to settle)

| | |
|---|---|
| **PASS (static, exact)** | `PlayerLoc.Z − ChaseOrigin.Z ≥ 1960.0f` holds with the player standing on the roof deck's floor at **1980.0**, i.e. a measured margin of **+20.0 cm**. |
| **PASS (PIE)** | `[GNLog] chase end beat=CHASE_2_TowerClimb outcome=Escape` with a `player=(x,y,19xx)` — **and the player's Z must be asserted to have changed.** |
| **FAIL (real)** | `outcome=LosesHim` / `Timeout` / `Captured` on `CHASE_2` **with a player whose Z rose**. |
| **⛔ HARNESS BUG — the masquerading success** | `chase end … outcome=LosesHim … player=(0,554,62)`. **A player Z that never left the spawn height is the out-of-contact rule firing on a motionless pawn**, not evidence about the climb. This is exactly what `_staging\pie_L_TowerNight.log:3484` is (`contact=3288cm` > `LoseDistanceCm = 3000` for `outOfContact=2.00s`), and two prior lanes read it as the climb failing. **Any counter must assert ΔZ, not the presence of an outcome.** |
| **⛔ HARNESS BUG** | A `0` from any sweep whose controls also return `0`. Run `PlayerStart` and `RecastNavMesh` in the same sweep; the factory's zero was earned that way. |

### 6.4 The catwalk (item 1)

| | |
|---|---|
| **PASS (static)** | A clear radial lane of **≥ 68 cm** exists on the catwalk at every Z from 1720 to 1884, i.e. no ring beam at r 318–332 intersects it. Currently the best lane is **18 cm**. |
| **PASS (PIE)** | A pawn walks the full circumference at z = 1720 and does not enter `MOVE_Falling`. |
| **FAIL (real)** | Any `Landed()` with `DropHeight > 150.0f` on the catwalk. |
| **⛔ HARNESS BUG** | Measuring clearance with `line_trace_single`. **It returns `null` 0/5 in the park.** |
| **⛔ HARNESS BUG** | Accepting "the capsule is 68 cm so an 18 cm lane is fine if you hug the wall". A capsule is a cylinder; there is no hugging. |

### 6.5 The shaft cap (item 2)

| | |
|---|---|
| **PASS (static)** | `ceiling_coverage()` — the generator's own exhaustive rasteriser (`gen_level_shells.py:358-397`) — reports the cap at 1692–1712 with **an opening covering the ladder's footprint**, at `res = 1.0`. Its own docstring (`:364-365`) records why a sampled fan is not acceptable: *"The old A1 fan had 11 points, all of them outside the hole, which is exactly how a 2 % leak reported as 0."* |
| **FAIL (real)** | `uncovered_cells == 0` where the ladder passes. |
| **⛔ HARNESS BUG** | Running the cap check against `SM_Tower_ShaftShell.obj` (V1, 20 tris) when the map references **`_V2`**. **There is no V2 `.obj` on disk — this measurement is `UNVERIFIED` and must be taken from the live mesh.** |
| **⛔ HARNESS BUG** | `ceiling_coverage()` fills each quad's **bounding box**, not the quad (`gen_level_shells.py:388-392`). Harmless for axis-aligned box framing, **over-covering for a diagonal one** — so it can only *under*-report a hole. Do not read a 100 % from it as proof. |

### 6.6 The antagonist's half (§3.3) — an acceptance criterion, not a build

| | |
|---|---|
| **PASS (documentation)** | `GDD.md` carries **one** unambiguous sentence on whether the antagonist follows the player up the tower, and `GrandpaNightGameMode.cpp:116-122` agrees with it. |
| **FAIL (real)** | The two documents continue to disagree — which is the state today. |
| **PASS (if he follows)** | `GNLogNavRequest … dest=(…,…,19xx)` with `walkable=1`, **and** the diagnostic tail present. The tail is built unconditionally (`GNThreat.cpp:426`, `:526-552`) because *"A diagnostic that only fires on the failure it is meant to explain is not a diagnostic"* — so **its absence means the log was folded, not that the numbers are unavailable.** |
| **FAIL (real)** | `result=RequestSuccessful` with the tail `walkable=0 floor_normal_z=-1.00`. |
| **FAIL (real)** | `goal_nav=on-mesh` with a large `goal_nav_travel` — the 200 cm probe grabbed a polygon far below. **`goal_nav=on-mesh` is a pass only when `goal_nav_travel` is small.** |
| **⛔ HARNESS BUG** | `GameplayTowerTests.cpp` ends some tests with `SkipWithReason` (`:1163`), so **a green run of that file is partly a skip.** And `GameplayTowerTests.cpp:58` cites `DefaultEngine.ini:862` for the agent block — **it is `:896`**, re-read today. |

---

## 7. CORRECTIONS TO THE THREE BRIEFS — all re-derived this session

| # | the brief's claim | what is actually there |
|---|---|---|
| **1** | ⛔ **`SM_Tower_Tank` is a closed vessel; no hatch.** "743 hostable cells vs 739.8 for a full face" ⇒ unbroken | ⛔ **REFUTED.** The floor is a **40 cm annulus** (r 300.01–339.99, 99.7 % of the annulus) and the "roof" is an **8 cm rim** (r 332.00–340.04). **96.3 % of the top and 82.7 % of the floor are open.** And there **is** a hatch: **100.000 × 100.020 cm at (0, −300)** in the roof deck, with a 1960–1980 throat and a 1978–2000 coaming, which the project's own generator calls *"the roof-deck hatch (y -350..-250)"* at `gen_level_shells.py:87`, `:161`, `:1508`. |
| **2** | ⛔ **"Route (a) closes 5 of 6 gaps and leaves `CHASE_2` unwinnable; the tank top at 1960 is the only way onto anything above it."** | ⛔ **REFUTED.** The roof deck's floor at **1980** is a standable surface (78.5 % coverage), the win gate is **floor-to-floor** and 1980 ≥ 1960 with **20 cm to spare**, and the only thing between 1720 and 1980 is **two jumps (52, 92 cm) inside the shipped 117.55 cm apex plus a 20 cm free step.** |
| **3** | ⛔ **"`SM_Tower_Tank.obj` … 1,224 verts at z=1720 and 1,224 at z=1960 over ±340 ⇒ no hatch"** | **True and non-discriminating.** Those are the triangulations of two annuli (64 sectors at 2.81°, 68 at 2.64°). **Vertex count cannot distinguish a ring from a disc; area and radial extent can.** |
| **4** | **`E:\GNight\_staging\geo\SM_Tower_Tank.obj`** | ⛔ **Does not exist.** It is `E:\GNight\_staging\geo\**out**\SM_Tower_Tank.obj`, 338,183 B, mtime 2026-09-28 08:25:10. |
| **5** | ⛔ **`GNThreat.cpp:694` → `:848` for `JumpZVelocity = 0.0f`** | ⛔ **`:878`.** Third derivation. File is **2,146 lines**. `InitCapsuleSize(44, 96)` is **`:850`** (history `:582`/`:666` → `:820` → `:850`). |
| **6** | "`bCanJump=False` at `DefaultEngine.ini:896` is inert" | ✅ **Confirmed verbatim today.** 898 lines; `:896` `+SupportedAgents=(Name="Default",…,AgentRadius=44.000000,AgentHeight=192.000000,AgentStepHeight=45.000000,…,bCanJump=False)`. `:895 !SupportedAgents=ClearArray`, `:850 [/Script/NavigationSystem.NavigationSystemV1]`, `:848 bForceRebuildOnLoad=True`. And `:801`/`:804` are the `RecastNavMesh` section's `AgentRadius=44` / `AgentMaxSlope=44`, **not** the `NavigationSystemV1` ones — the tower audit's correction **stands**. |
| **7** | "`ChaseOrigin` = the player at chase start ⇒ the threshold is z ≈ 2022" | ⚠ **Half right, and the correction matters.** `ChaseOrigin` at `:1502` ✓ and the gate at `:1644`/`:1646` ✓. **But `:157-166` proves both operands are capsule CENTRES, so the half-height cancels and the gate is FLOOR TO FLOOR.** The threshold is a **1960 cm rise**, not an absolute z. |
| **8** | "`EscapeHeightCm` … is a pure vertical gate" | ✅ **Confirmed and stronger:** `Tower.EscapeRadiusCm = 0.0f` at **`:152`**, so the `FVector::Dist2D` term at `:1652-1653` is not merely ignored for this row, it is **disabled**. |
| **9** | "`GDD.md` … whose Cyrillic I could not read through this console's encoding" | ✅ **Readable.** `[System.IO.File]::ReadAllLines(path, [System.Text.Encoding]::UTF8)` plus `[Console]::OutputEncoding = UTF8` returns it intact. **`:202`, `:204`, `:206`, `:208`, `:229`, `:231`, `:232`, `:233` all read.** The prior lane's "treat the GDD row as corroboration of placement only" is no longer necessary. |
| **10** | "`GDD.md:79` is where the tower is" (per the tower audit's own §11.3 correction) | ✅ **Confirmed:** `:202` `## 9. ФАЗА 3 — «ВОДОКАЧКА» (новая)`, `:204` the tower body. `:206` `## 10. ФАЗА 4 — «ДОМ» (новая, финал)`. |
| **11** | "All 6 deck gaps exceed the 45 cm step height. Rises 126, 370, 370, 392, 128, **240**." | ✅ **The five numbers reproduce** and the sixth **changes**: the 240 cm `1720 → 1960` leg is real, but its top is **1980**, not 1960, and it is **two 117.55 cm jumps**, not a 240 cm climb. **It is not in the same class as the other five.** |
| **12** | "`Tower_Ladder_Z5_Z6` … landing `1720 + 420 × 0.571429 = 1960.0`" | ✅ **Confirmed exactly** from the roster: `bmin=-36.967700958252,-42,1720.00571582839 bmax=36.9677581787109,28,1960.00571986607`. **And `gen_level_shells.py:85-91` already recorded that this position lines up with neither the plinth recess nor the roof-deck hatch, and flagged it for the editor lane.** |
| **13** | `GrandpaNightGameMode.cpp:164` cites `GNCharacter.cpp:42` for `InitCapsuleSize(34, 82)` | ⛔ **`:43`.** `GNCharacter.cpp` is **1,713 lines** today; `:43 GetCapsuleComponent()->InitCapsuleSize(34.0f, 82.0f);`. `:113 GetCharacterMovement()->JumpZVelocity = 480.0f;` ✓ unchanged. The GameMode's comment is off by one — harmless, but it is the fourth pointer in this exchange to have drifted. |

---

## 8. `UNVERIFIED` REGISTER

Marked, not guessed:

1. **The live `L_TowerNight` navmesh contents.** No editor. §4 predicts the tank is unnaved by
   geometry (40 cm and 8 cm against an 88 cm agent) — **that is a prediction, not a measurement.**
2. **`SM_Tower_ShaftShell_V2`'s cap at 1692–1712.** Referenced by the map; **no V2 `.obj` on disk.**
   The only file is V1 (20 tris). The documented state is "solid, 98 % covered"
   (`gen_level_shells.py:145-163`), so the Z4 → tank leg is blocked **on paper only**.
3. **`SM_TowerLadder`'s collision setup.** The clear gap between stringers is ~45–50 cm against a
   68 cm capsule, so a climb must be kinematic with collision suppressed. **Both count APIs are
   banned instruments, so this cannot be checked without a bake or a mesh read.**
4. **Whether the cage's foot at 1772 is reachable from the catwalk without crossing a ring beam.**
   §2.3 shows the catwalk has no 68 cm lane; the cage may be reachable without using it. **This is
   the single measurement that decides whether item 1 in §5.2 is required at all.**
5. **Exact ladder-in-hatch clearance.** Computed at 13.03 cm/side in X and 8.0 cm/side in Y at
   origin (0, −300). **A capsule climbing a ladder passes through the rails by design**, so this is
   only a *modelling* tolerance question — and it needs the live mesh.
6. **`Tower_ShopWindow` and `SM_TowerBridge` reachability.** The bridge at z 1980 and the window at
   x 2610 are consistent with `GDD.md:204`'s objective, and the audit measured the window as 1,510 cm
   outside the nav volume. **I did not measure the bridge's walkable surface this lane**, so
   "reachable" is `UNVERIFIED` — though if the tank leg closes, it is 2.6 m of flat deck.
7. **The three `gameplay_tower.py` defects were found by reading and arithmetic, not by repairing
   the script.** `stage3`'s inverted erosion (§1.6) and `stage1`'s 1e-6 gate (§1.7) are proven
   *structurally* — `hostable ∩ covered = 0` cannot be an artefact of bucketing order. **But no
   corrected script was written and no corrected report was generated.** That is a separate lane.

---

## 9. METHOD

**Created: this file, and nothing else.** No build, no test run, no editor, no MCP call, no
`Config/` edit, no `.uasset`/`.umap`/`.obj` written or modified. `rg` never invoked. Every line count
via `[System.IO.File]::ReadAllLines`. Analysis scripts lived in
`C:\Users\Ignat\AppData\Local\Temp\opencode` and are not part of the repo.

**Proved on known controls before being trusted:**

| claim | control | result |
|---|---|---|
| hole detector finds holes | `SM_TowerDecks @ 400` | ✅ **12 holes**, largest 110 × 432 cm |
| hole detector returns earned zeros | `SM_TowerDecks @ 1600`, 98.8 % coverage | ✅ **0 holes** |
| inverted erosion | synthetic full 680 × 680 plate | ✅ `covered=729`, `hostable=57`, **intersection 0** |
| radial profile separates ring from disc | annulus area vs measured area | ✅ 99.7 % / 101.0 % on both tank plates |
| bisection edges | four rows through the hatch agree | ✅ `[-50.000, +50.000]` ×4 |
| `.obj` = shipped geometry | roster world bbox vs `.obj`, both meshes | ✅ float32-exact on all six faces of both |
| roof-deck hole is through, not a pocket | 3,600 points, 4 plane sets | ✅ **0 blocked** by any |
| face-normal filter works | a known-vertical face class | ✅ 1,232 of 1,528 at `\|nz\| ≤ 0.3` |
| `GNNavProbeVerticalSnapCm` fix is in source | `GNThreat.cpp:229`, `:659` | ✅ unchanged at `:229` |

**Bugs I introduced and caught, recorded so they are not repeated:** an unfiltered face-normal
predicate that accepted all 1,528 triangles as "up-facing"; an interval pairing that silently
misaligned on an odd transition count and produced a confident, wrong hole size; a shell-variable
shadowing error; a `np.arange(cell and H)` typo; and a first raster that reported 0.0 % coverage
because it never filtered `nz`. **Five, and every one of them read as a clean number.** That is the
sixth data point for §6's premise, from inside this lane.
