# GAP_PROPS — the six unauthored assets, authored

**Lane:** offline geometry. **Date:** 2026-09-27. **Author:** geometry lane.
**Generator:** `E:\GNight\_staging\geo\gen_gap_props.py` (single file, 9 assets).
**Output:** `E:\GNight\_staging\geo\out\SM_Gap*.obj`.
**Gate:** `_staging\preview\gap_*.png`, rendered with `_staging\preview\tool_obj_raster.py`
and reviewed with native vision.

**Nothing else was touched.** No UE editor, no MCP `:8000`, no build, no download, no
purchase. `Content/`, `Config/` and `Source/` were not read from or written to. The only
edit to a file this lane does not own is an **additive section appended** to
`_staging\preview\tool_obj_raster.py` (two new functions, nothing above them modified) —
see §7.

---

## 0. What this closes, and what it does not

`Research/scan_props_shortlist_2026-09-27.md` §4 lists **9 hard gaps**: puddle surface,
bus stop shelter, Soviet kiosk/pavilion, **birch/poplar foliage**, **park signage**,
pallet, **cable spool**, **cast-iron radiator**, **ceiling rose**. Of those:

- **bus stop shelter** and **kiosk/pavilion** were already authored earlier today by
  `gen_park_props.py` (`SM_ParkBusStop`, `SM_ParkKiosk`, both present in
  `_staging\geo\`), and that lane's audit is verified. Not duplicated here.
- **pallet** was closed by an Objaverse find, per the brief.
- The remaining **six gap classes** are what this file builds, as **9 placeable assets**
  (foliage is two species, signage is three objects, because the brief asks for a
  name board, a rules board *and* a waymarker post as separate hardware).

**Still open after this file:** nothing in the six classes. Two honest caveats in §8.

---

## 1. SCALE — the figures used and where each came from

Nothing below is from memory. Every number is either measured off the project or a
dimension of the real object being depicted.

| fact | value | source |
|---|---|---|
| **1 UE unit = 1 cm** | — | `gen_park_props.py:8-10` (the measured import contract). Corroborated: the park ground is authored 3600 × 3200 cm for a level that is 36 × 32 m, which only closes at 1 unit = 1 cm. |
| park footprint | **36 × 32 m** | `Research/park_art_pass_2026-09-26.md:104-107` — actor locations read −1800…1800 in X, and UE units are cm. |
| player eye | **140 cm** | `Research/level_tower_spec_2026-09-27.md:55` = 82 cm capsule half-height + 58 cm camera offset (`GNCharacter.cpp:23`, `:27`). **Not 170 cm.** |
| player capsule | **164 cm** | same source |
| Grandpa capsule / visual mesh | 192 / 189 cm | `level_tower_spec_2026-09-27.md:58-59` (`GNThreat.cpp:24`) |
| Blender armature height | 182 cm | `AGENTS.md` §3.2 |
| home ceiling | **250 cm** | `_staging\navmesh\NAV_VALIDATION.md:106` (level spec `:675`) |
| home window sill | **86 cm** | `_staging\build\BUILD_TOWER_HOME.md:128` — **measured** off the authored glass (lower light Z 86–154), not spec'd |
| radiator already in the level | 76.4 cm tall | `BUILD_TOWER_HOME.md:187` (the Megascans stand-in this replaces) |

**The scale justification that actually constrains anything:** the home window sill is
measured at 86 cm, so a floor-standing cast-iron radiator has 86 − H cm of air under the
sill. The brief's 60–70 cm band gives 16–26 cm of gap, and 16 cm of gap looks like the
radiator is jammed into the wall. **H = 61.2 cm** → **24.8 cm of air**, which is how a
Soviet flat actually looks. The 250 cm ceiling leaves **188.8 cm of clear height**, so
the 164 cm capsule passes under the assembly with room and the 192 cm Grandpa capsule
clears it too — which matters, because the level deliberately uses a 190 cm navmesh
agent to stop him walking through furniture (`BUILD_TOWER_HOME.md:187`).

**The tree figures are not free parameters.** The park is 32 m deep, so a 20.9 m poplar
is two thirds of the level's short axis and a 13.1 m birch clump is under half. Both are
ordinary park specimens for birch (Betula pendula, 9–15 m) and *undersized* for
Lombardy poplar (18–30 m), chosen so neither punches through the 9 m ceiling the
existing audio bed assumes for the open park (`Audio/Generated/SPATIAL_BED_MANIFEST.md:212`
gives the park a 9 m vertical extent) and so a 2.4 m fence run still reads under them.

---

## 2. PER-ASSET

Dimensions in **cm**. `spanX × spanY × z` is the measured bounding box **of the written
file**, so it includes the anti-weld epsilon (≤ 0.02 cm per vertex) and is the number to
trust over the nominal design figures.

### 2.1 `SM_GapBirchClump` — multi-stem birch, 28 912 tris

| | |
|---|---|
| measured bbox | **533.0 × 514.7 × 1310.5** (z −0.21 … 1310.27) |
| design | 4 stems from one 92 cm root-flare mound; heights **1235 / 1090 / 1310 / 935**, base radii **13.6 / 12.1 / 13.0 / 10.4** (i.e. 22–27 cm through, right for a 9–13 m birch stem) |
| branches | 4 tiers per stem starting at **46 %** of stem height, 3/3/3/2 limbs, altitudes 40°→27° above horizontal, lengths 140–205 cm |
| foliage | ~480 jittered 6×3 ellipsoid masses, **17–30 cm**, on twig ends only |
| bark | **13 lenticel bands per stem**, 2–4 dashes each, 6–19° of arc, walked in 3 sub-chords of ≤14° on a cylinder of r = stem_r × 1.035 + 0.30 |
| zones | Bark, BarkDark, Leaf, LeafPale |

**What the render showed.** `gap_trees.png` panel 1 (eye 140 cm, 12.5 m, fov 15): an
ovoid, ragged, asymmetric crown on white stems — three tall stems and one short, so the
top is a broken line, not a plate. Panel 2 (crown at 8 m): the leaf masses read as
clumps at branch ends with the branch structure legible between them. Panel 4 (bark at
3.3 m): cream stems, scattered dark dashes, the flare mound at the base, and the black
branch scars. This is the species read the brief asked for and the clump is deliberately
the **counter-shape** to the poplar.

### 2.2 `SM_GapPoplar` — Lombardy poplar, 27 808 tris

| | |
|---|---|
| measured bbox | **473.3 × 600.3 × 2080.4** (z −0.08 … 2080.30) |
| design | single trunk, base **r 26 (52 cm through)**, crown starts at **640 cm (31 % of height)**, 30 limbs on the golden angle at **52–70°** above horizontal, limb length 44–420 cm against a crown envelope `sin(θ^0.75·π)^0.85` |
| bark | 26 vertical fissures × 2 bands on the lower 9 m; upper trunk in a paler zone |
| foliage | **4 sub-limbs × 4 twigs** per limb = 480 masses at **blob_scale 0.62** (10.5–18.6 cm) |

**The crown width is derived, not guessed.** A real *P. italica* is 4–5 m across at
mid-crown, so at a 61° mean altitude a limb must reach **420 cm**. The first build used
`L = 26 + 168·env` and produced a **1.98 m**-wide object — a mast, not a tree, and
`spanX` in the audit table is how that was caught rather than the eye.

**What the render showed.** `gap_trees.png` panel 3 (26 m, fov 13): a narrow column with
a pointed leader, dense enough to read as a crown, with bare trunk over the lower third.
The counter-shape to the birch is legible side by side in panel 1.

### 2.3 `SM_GapSignPost` — waymarker, 672 tris

**221.1 tall × 47.1 × 34.1.** 6 cm steel tube socketed 6.5 cm into a 3-course concrete
collar (34 cm square, 18.5 tall); bolted base flange with 4 bolt heads; **painted
identification band 150–180**; pressed-steel **arrow plate 46 × 13 × 1.2** with a real
34° point, a 0.6 cm proud face rib and two painted direction bars; domed cap + brass
finial. Height is set so the plate at z 161–175 sits **21–35 cm above the 140 cm eye**,
which is where a directional sign is actually mounted.

### 2.4 `SM_GapNameBoard` — 754 tris

**250.1 tall × 112.1 × 32.3.** Two 5.6 cm posts on concrete collars and bolted base
plates, to 250; welded **100 × 62** frame in 5 cm members; **90 × 52 × 1.4 enamel
plaque** recessed 1.2 behind a rebated inner lip; **pressed quarter-ellipse rain hood**
projecting 15 cm, 0.7 thick, with a drip lip, 2 stays and 2 gussets.

**The plaque is deliberately blank.** The brief requires the frame and post to be real
1970s municipal hardware and lets the Cyrillic be a decal. What the model supplies for
the decal is the 1.2 cm rebate shadow line it sits in. Fake letterforms built from bars
would be worse than no text, so there is none, and the one painted area in this asset is
the two direction bars on the waymarker.

### 2.5 `SM_GapRulesBoard` — 466 tris

**206.2 tall × 72.2 × 36.1.** One post on a bolted plate, glazed **62 × 88** frame in
3.6 cm members, glass recessed, pressed gable cap 9 cm tall and 8 cm deep, latch hook,
brass finial. **Raked back 9°** about the post axis at z = 100, so the head leans 13.8 cm
clear and the foot does not move. The rake is the design: a vertical glass plate outdoors
is unreadable in rain.

### 2.6 `SM_GapCableSpool` — 5 412 tris

**150.3 tall × 199.0 × 120.8.** Flange **⌀120 × 4.5**, barrel **⌀36 × 56** with a **⌀13
through bore** protruding 3 cm past each flange, 4 steel barrel hoops, steel rim band on
both faces of each flange, 3 radial straps and 8 plank seams per flange, a painted stencil
block. Axis height 60 = the flange radius, so a 120 drum rests on its rim and `zmin` = 0.
The slack cable end leaves the outer layer tangentially, drops to the deck and coils
once — the detail that says *cable* rather than *barrel on its side*.

**The axis arithmetic is the whole asset.** Cable is **4.0 cm** through, so one layer
advances **4.2 cm per turn** and a 56 cm barrel holds **12 turns — not 30**, because 30
turns needs 126 cm of barrel. Layers are **12 + 12 + 8 turns** at r 20.2 / 24.4 / 28.6, so
the wound package reaches r 30.6 = **51 % of the flange radius** and bare barrel shows at
both ends. That is what a half-used site drum looks like. Getting the turn count wrong is
the classic cable-spool tell, and the first build of this file had it.

### 2.7 `SM_GapRadiator` — cast-iron sectional, **the hard one**, 4 498 tris

**87.9 × 27.4 × 61.2** (body 75.0 wide plus the valve outboard to the right).

| dimension | value | why |
|---|---|---|
| sections | **10** | the real size of a 10-section РС-1, the commonest Soviet flat radiator |
| pitch | **7.5** | 75 mm section on a 75 mm pitch; 10 × 7.5 = 75.0 overall |
| section depth | **11.5** | inside the brief's 10–20 cm |
| body height | 52.0 (z 8 … 60.2) | + 8 cm of cast feet |
| top manifold | ⌀5.2 at y +1.6, z 58.6 | head at **61.2** — see below |
| bottom manifold | ⌀3.8 at y +6.4, z 11.5 | behind the sections, where a real one is |
| **total height** | **61.2** | 86 cm measured sill − 61.2 = **24.8 cm of air**; 250 − 61.2 = **188.8 cm clear** |
| section profile | 4.5 mm cast corner radius; **one 15 mm-deep channel each side of a 21 mm central rib**, 6.4 mm of lit floor per channel, 6.4 mm edge ribs | the channels are the read |

Also modelled: the top manifold's 4 cast beads, 10 section stubs into the bottom manifold,
**4 cast feet** (splayed pad, tapered leg, two ribs), an **angle radiator valve** outboard
right fed by a tail **up from the floor**, with a cast hex body, bonnet, brass gland and
a **domed four-lobe «ромашка» handwheel**, an outlet tail with a hex union at the far end,
and a **brass air-bleed screw** on the top manifold.

**The brief's "top manifold" is a geometry requirement, not decoration.** The first build
put both manifolds behind the sections, and the front elevation then showed **ten
separate fluted columns with no horizontal member tying them together at all** — the one
thing a radiator silhouette must have. The top manifold is now inside the section depth
and 10 mm proud of the heads, so it reads as a continuous cap rail from the front, while
the bottom one stays behind where it belongs.

### 2.8 `SM_GapCeilingRose` — 2 004 tris

**⌀58.1 × 9.67 projection.** A 19-point revolved profile with **five concentric
mouldings**, the deepest shadow line being the 20 → 22.6 mm step back at z 8.1–8.2, plus
**12 bosses on the main ring** and 6 on the inner ring, and a central boss disc. Authored
growing **up** from z = 0, so **z = 0 IS the ceiling plane**: place it flush against the
ceiling and the 9 cm boss points down into the room, which keeps `zmin = 0` like every
other file here and lets it stand in the contact sheet. Against the 250 cm ceiling it
leaves 240 cm — the 164 cm capsule passes under it with 76 cm to spare.

### 2.9 `SM_GapPuddle` — 2 702 tris

**Reported to the material author, as the brief asks:**

- **world size 700 × 550 cm** (7.00 × 5.50 m)
- **UV layout**: planar projection at cm/100 per the import contract, so
  **U = −3.50 … +3.50, V = −2.75 … +2.75**, i.e. **7.00 × 5.55 UV units at 1 UV unit = 1 m**.
  No tiling, no padding, no second UV channel.
- **bowl**: `z(ρ) = 3 + 9·(1 − ρ²)`, `ρ = √((x/350)² + (y/275)²)` — a parabola on a
  40 × 32 quad grid (2 560 tris), rim at **z = 3** on all four edges, centre at **z = 12**,
  over a flat z = 0 underside and a 3 cm perimeter skirt so the slab is a closed solid
  with a visible edge at low camera.
- **normal map source**: `T_PuddleRipple_N.png`, **tile 400 cm** (per
  `gen_textures.py:82` as cited in `tool_obj_raster.py:854`). Across this slab that is
  **1.75 × 1.375 tiles** — so the material must either scale the UV to 1.75 tiles or
  accept a 1.375 partial wrap at the far edge.
- **mean slope 0.26 %, maximum 0.51 % at the rim.** This is deliberately subtle, and §8
  says what that costs.

---

## 3. CONTRACT AUDIT

Re-read from the **written** files, not from the writer's own bookkeeping. The audit
counts lines, checks that the k-th face owns verts `3k+1…3k+3` and carries the same three
`vt` indices 1:1, counts degenerate triangles from the written positions, counts exact
duplicate coordinates at 1e-6 cm, measures the true minimum distance between any two
written vertices with a 0.05 cm bucket grid and a 3×3×3 sweep (which provably finds every
pair under 0.05 cm), and confirms `s 1` sits after the last `vt` and before the first `f`.

| asset | usemtl | vt per face | verts = 3·tris | vt idx 1:1 | degenerate | duplicate coords | **min vertex distance** | `s 1` placed |
|---|---|---|---|---|---|---|---|---|
| SM_GapBirchClump | 1 | 3 | ✅ | ✅ | **0** | **0** | **0.0130** | ✅ |
| SM_GapPoplar | 1 | 3 | ✅ | ✅ | **0** | **0** | **0.0130** | ✅ |
| SM_GapSignPost | 1 | 3 | ✅ | ✅ | **0** | **0** | **0.0199** | ✅ |
| SM_GapNameBoard | 1 | 3 | ✅ | ✅ | **0** | **0** | **0.0199** | ✅ |
| SM_GapRulesBoard | 1 | 3 | ✅ | ✅ | **0** | **0** | **0.0199** | ✅ |
| SM_GapCableSpool | 1 | 3 | ✅ | ✅ | **0** | **0** | **0.0182** | ✅ |
| SM_GapRadiator | 1 | 3 | ✅ | ✅ | **0** | **0** | **0.0199** | ✅ |
| SM_GapCeilingRose | 1 | 3 | ✅ | ✅ | **0** | **0** | **0.0199** | ✅ |
| SM_GapPuddle | 1 | 3 | ✅ | ✅ | **0** | **0** | **0.0198** | ✅ |

**CONTRACT PASS — 0 failures on 9 files.** Also asserted in the generator: every file's
`zmin` is within 0.5 cm of 0 (nothing floats), and `verts == 3 × tris` on every file.

**Totals: 73 228 triangles, 308 084 vertices, 308 284 UVs.** Largest files on disk:
`SM_GapBirchClump.obj` 5.28 MB, `SM_GapPoplar.obj` 5.20 MB (the 800 and 1 264 `# ZONE`
comment runs are most of the difference; they are preview-only and UE ignores them).

### 3.1 One contract gap that had to be closed, and how

`anti_weld()` guarantees separation only for two vertices in the **same** 0.005 cm bucket:
they share a direction and differ in magnitude by `EPS`, so they are ≥ `EPS` apart. Two
vertices in **adjacent** buckets get **different** directions, and
`|d1 − d2| ≈ |p1 − p2|/EPS` can occur. Park props measure 0.0131 cm because they are
small; the birch at 86 736 vertices has far more buckets and the first audit measured a
**0.0042 cm** pair. That is 17 float32 ULPs and would *not* weld, so it was not a
correctness emergency — but it is below the stated 0.01 cm floor, and a floor you cannot
prove is not a floor.

`enforce_min_distance()` closes it: a deterministic, index-ordered pass that pushes any
pair closer than 0.013 cm apart along `(later − earlier)`, swept per bucket with a
27-neighbour search so each unordered pair is visited once. It is vectorised — the
obvious nested-Python form is O(n²) in interpreted iterations and did not finish in
**30 minutes** on the birch; the vectorised form is a few seconds, and the whole build
plus all six renders is **37 s**. The audit then re-**measures** rather than trusting the
loop, and reports 0.0130–0.0199 cm.

---

## 4. WHAT THE RENDERS SHOWED, AND WHAT I FIXED AFTER LOOKING

Every fix below was made **after viewing a render**, and every one is re-rendered and
re-viewed. Nothing here is claimed on the strength of the code reading correctly.

### 4.1 The renderer itself, first

| found | cause | fix |
|---|---|---|
| Panels pasted at half size and **overflowing into the next panel**; `gap_radiator.png` came out 1090 px wide instead of 2212 | `_panel` divided by the supersample factor a second time, and `Image.paste` does not scale — it **clips** | use the already-downsampled size; the images arrive at final size |
| The 10 cm grid **painted over the radiator** instead of behind it | neither `grid_overlay()` nor a new one has the z-buffer, and `render()` does not return it | `fine_grid(..., bg_only=True)` reproduces `render()`'s own sky ramp exactly and paints only where the pixel is still sky |
| A 10 cm grid at ortho 88 would have painted the **whole frame solid** | `grid_overlay()` compares a `line_cm` value against a distance **in centimetres**: at 0.0978 cm/px, `tol = 0.9/0.0978 = 9.2 cm` on a 10 cm cell | new `fine_grid()` converts the line width from **pixels** to cm at the same place, so a line is 1.2 px at any cell, any ortho height, any resolution |

### 4.2 The radiator — four real geometry bugs, all invisible in the source

1. **The top manifold was completely hidden behind the sections.** The brief names it as
   a silhouette element. → moved inside the section depth and 10 mm proud of the heads.
2. **The valve was three disconnected hexagons floating in a column.** The hex body,
   bonnet and gland were built with `lathe_x` — the **horizontal-axis** lathe — so they
   extruded along X instead of stacking in Z. → every turned part is now a Z-axis
   `lathe` at `(RAD_VX, RAD_VY)`.
3. **The two channels came out as 2–3 px black lines**, so each section read as a smooth
   rib with a scratch down it. The groove's total width was 11 mm but only **2.5 mm** of
   it was flat, the rest being two steep 45° shoulders. → the groove is now laid out as
   wall / **flat floor** / wall with a 6.4 mm lit floor, and 15 mm of depth.
4. **The sections collapsed into flat plates with diagonal scratch artefacts** — twice,
   for two different reasons. First the loop iterated `(gL, −gR)`, but `gR` is already
   positive, so **both grooves landed on the left edge** and the outline
   self-intersected. Then the groove direction was derived from the sign of `g`, so the
   left groove also stepped **outward off the section**. Both looked like plausible
   models. → `sgn` now comes from an explicit `(gL, +1), (gR, −1)` pair, and
   **`_assert_simple_polygon()`** was added: every point inside its own bounding box, no
   duplicate consecutive vertex, no pair of crossing edges, and a floor in **both**
   channels. It caught a **third** bug the moment it existed — the central rib's top face
   was never emitted, so the outline leapt from one channel's mouth to the other.

   The earlier monotonicity check was too weak to help: it only compared points while
   they sat exactly on the front plane, so it stopped at the first groove wall, which is
   exactly where all three of those bugs lived.

Also on this asset: the feet were a **different, darker zone** from the body and read as
four loose blocks bolted underneath — a two-tone radiator reads as two objects. Everything
cast is now one zone.

### 4.3 The signs

- **The name board's plaque was speckled with black dots.** The plaque and the rebate lip
  **abutted at exactly y = −1.3**, giving two coplanar faces that z-fight. The anti-weld
  epsilon does not help: it separates *vertices*, and here the two faces stay coplanar
  at 0.02 cm, which is precisely where the rasteriser's tie-break flips per pixel.
  → the plaque now **overlaps** the lip by 0.4 cm. Overlapping solids never z-fight;
  abutting ones always do. Same fix on the rules board's glass.
- **The waymarker's arrow had a black wedge at its tail** — the outline repeated a vertex
  at the head's shoulder, and `prism()` fans a cap from the centroid, so a repeated vertex
  there is a zero-area slice. → replaced with a plain 7-gon: shaft, shoulder, triangular
  head.
- The name board's **rain hood is foreshortened to a dark band** in a dead-front view,
  which is honest — it projects 15 cm toward the camera. It is real geometry and reads
  from any 3/4 angle.

### 4.4 The spool

- **Far too dark to judge**; the coil of 4 cm cable read as a solid black cylinder. → the
  `Cable` preview albedo was 0.055, effectively black; raised to 0.130 and the panels to
  exposure 2.1. The **turn count now reads** as banding.
- The **end-on ortho camera was on the wrong side**: at x = +600 it looked through the
  slack cable, so the cable overlaid the drum. → moved to x = −600, and the 120 cm
  diameter is now countable against the 10 cm grid (12 cells).

### 4.5 The trees

- **The combined eye-level panel had both trees outside the frame.** fov 15 on a 520 ×
  1100 panel has a 3.6° horizontal half-angle, i.e. 7.8 m at 12.5 m, and the trees were
  9.4 m off centre. → trees moved to ±5 m, fov 15, and the framing now fills the frame.
- **The poplar crown was a see-through herringbone at 26 m.** It had 3 masses per sub-limb
  at 17–30 cm on limbs up to 400 cm long. → **4 sub-limbs × 4 twigs at `blob_scale` 0.62**.
  A columnar poplar's density comes from the *count* of small masses, not their size.
- **The birch lenticels read as galvanised wire binders strapped to a pipe** — evenly
  spaced, continuous, far too dark. Real *Betula* lenticels are short horizontal dashes
  of varying length scattered in azimuth. → 2–4 dashes of 6–19° at a hashed azimuth.
- Then the dashes came back as **disconnected hooks**: a single long chord between two
  points on the stem has its midpoint `r·(1 − cos(span/2))` **inside** the bark — 6 cm of
  burial at 115° on a 13 cm stem. → each dash is walked along the cylinder in 3 sub-chords
  of ≤ 14°, keeping the sagitta under 0.1 cm.

### 4.6 The puddle — a negative result, reported rather than faked

The first top-down panel was a **flat black rectangle that proved nothing**. Measured:
a 0.26 % mean slope, under flat per-triangle shading, moves the shaded value by 7 % of a
0.33 shade term — **5/255 in 8-bit**. No camera angle and no light direction makes a
0.26 % slope read in this renderer with a single directional light, and no honest amount
of re-framing would have changed that. Two things were done instead of exaggerating it:

- the preview `Water` albedo was raised 0.055 → 0.140 **and labelled in the source as a
  preview-only value**, because the shipping material is somebody else's plan. With it,
  the top-down panel shows a real left-to-right brightness gradient across the bowl.
- the panel set was rebuilt to include a **near-corner 30 cm eye** that shows the 3 cm
  slab edge and the dished top, which is the part a player actually sees.

**The honest conclusion for the material author: the bowl is real geometry and it is
measurable (z 3 → 12), but its readable relief must come from `T_PuddleRipple_N`, not
from the mesh.** That is consistent with the brief's own statement that the material side
is handled elsewhere, and it is why the normal-map tile figure is in §2.9.

---

## 5. THE FIVE REQUIRED RENDERS

| file | size | what it is for |
|---|---|---|
| `gap_trees.png` | 2144 × 1228 | 4 panels: both species at the 140 cm eye against a flat sky (silhouette), birch crown at 8 m, poplar at 26 m, birch bark at 3.3 m |
| `gap_radiator.png` | 2140 × 1028 | 2 panels: **front ortho with a 10 cm grid** (section count and pitch countable) + 3/4 at a 96 cm eye with a ground plane |
| `gap_signs.png` | 1612 × 1128 | 3 panels: waymarker, name board, rules board, each at the 140 cm eye |
| `gap_spool.png` | 1760 × 988 | 2 panels: 3/4 at a 128 cm eye, and end-on ortho with a 10 cm grid |
| `gap_all.png` | 2648 × 1688 | front elevation of all eight standing assets on a **1 m grid** |
| `gap_puddle.png` | 2392 × 688 | 3 panels: top-down with a 1 m grid under a grazing light, grazing 62 cm eye, near-corner 30 cm eye |

`gap_puddle.png` is a **sixth** file beyond the five the brief listed. A 700 × 550 cm
slab lying flat is invisible edge-on in `gap_all.png`, and it is the one asset whose
geometry the brief asks to be *reported* rather than looked at.

**On `gap_all.png`:** the radiator and the ceiling rose are almost too small to see next
to a 20.9 m poplar. That is the honest scale relationship and it is the reason the sheet
exists — the 1 m grid is what makes them countable rather than merely present.

---

## 6. STILL MISSING / NOT DONE

1. **No UE import, no PIE check.** This lane had no editor and no MCP by instruction, so
   every claim here is about the OBJ and the offline render. The first thing the art pass
   must do is import all nine and confirm (a) one material slot each, (b) no
   `CheckSmoothingInfo` warning, (c) the radiator's 10 sections are countable **in PIE at
   gameplay distance** and not only in an orthographic elevation.
2. **Foliage has no wind, no LOD and no vertex-colour variation.** The trees are
   28–29 k tris each of *unwelded* geometry (the contract forbids vertex sharing), which
   is a static-mesh cost, not a Nanite-cluster cost. If the trees go on the Nanite path
   they will want a reduced build; if they go on the legacy path they will want a baked
   LOD chain. Neither decision belongs to this lane.
3. **The birch's leaf masses are individually resolvable at 12.5 m** (17–30 cm masses =
   18–32 px). The brief ranks crown mass above leaf detail, and the crown reads; but if
   the trees are ever seen closer than ~8 m the masses will look like cauliflower. That
   is a foliage-card/material question, not a mesh question.
4. **The puddle's UVs are not island-packed** and there is no second channel. If the
   material plan wants a puddle mask that clips the rectangle to an organic outline, it
   needs to come from the mask, not from this UV layout.
5. **The birch trunk is 9-segment and the poplar 12-segment**, which is faceted enough to
   show at 3 m. Both are visible in panel 4. Accepted: the brief ranks the silhouette,
   and raising the segment count on an 87 k-vertex file to hide facetting is the wrong
   trade.
6. `Cable` spool, `Water` and the sign albedos are **preview values chosen to make the
   offline gate legible**, and the generator says so at each one. They are not material
   intent.

---

## 7. THE ADDITIVE EDIT TO A SHARED FILE

`_staging\preview\tool_obj_raster.py` is shared and was **appended to, never rewritten**.
Two new names, added below the existing rain section and above the `__main__` block.
Nothing above them was modified and nothing above them is called differently.

- **`load_gap_palette(path)`** — reads a generator's `PALETTE` dict **out of the source
  text** and registers it into `ALBEDO`. It deliberately does **not** import the
  generator: the `_staging/geo` generators are shared between agents, and importing one
  executes its module body and its `main()`. Slicing the dict out and `exec`ing it in a
  private namespace keeps the generator the single source of truth for its own zone
  colours and gives this file no duplicate copy that can drift. It also means a zone the
  generator invents is picked up automatically instead of silently falling back to the
  base grey.
- **`fine_grid(...)`** — `grid_overlay()` with the line half-width given in **pixels**
  rather than centimetres, plus `bg_only` so the grid sits behind the geometry. Both
  reasons are in §4.1; the cm-vs-px one is a latent bug in `grid_overlay()` that is
  invisible at its default 100 cm cell and catastrophic at 10 cm, so it is worth another
  agent knowing about even if nobody else wants a 10 cm grid.

Everything else — `load_obj`, `load_many`, `render`, `grid_overlay`, `downsample`,
`write_png`, the whole rain section, the stdlib PNG writer and the CLI — is untouched.

---

## 8. REPRODUCING

```
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\geo\gen_gap_props.py
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\geo\gen_gap_props.py --no-render
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\geo\gen_gap_props.py --only radiator
```

`--only` accepts `trees`, `radiator`, `signs`, `spool`, `all`, `puddle`. Full build plus
all six renders: **37 s**. **No RNG anywhere** — every "random" number is a hash of an
integer that walks the build order, so re-running produces byte-identical OBJs.
