# GEOMETRY_GAPS — audit findings, verdicts and evidence

**Pass date:** 2026-09-27
**Scope:** `_staging/geo/gen_tower.py`, `_staging/geo/gen_home.py`, the `SM_Tower*` /
`SM_WindowGlowPlane` / `SM_Home*` `.obj` files they write, and this report.
**Not touched:** Unreal Editor, MCP `:8000`, `Content/`, `Config/`, `Source/`, any
`.uasset` / `.umap`, `build_tower_umap.py`, `build_home_umap.py`, `tool_obj_raster.py`.
No build was run.

**Method.** Every number in the "before" column was measured by parsing the written
`.obj` files, not by reading the generators — the same technique that produced the
original audit, re-run here so the verdicts rest on the artefact rather than on the
author's intent. Where a claim did not survive that measurement, the verdict is
**JUSTIFIED**, not FIXED, and the evidence is given.

---

## 0. Units and the import contract — re-verified, unchanged

| | tower | home |
|---|---|---|
| unit | **CENTIMETRES** (confirmed: Z0 floor top at 0, finial apex at 2200.00) | **CENTIMETRES** (confirmed: floor 0, ceiling soffit 250.0, roof underside 270) |
| axes | Z-up, actor scale 1.0 | Z-up, actor scale 1.0 |
| face arity | 3 (triangles) — required, v/f = 3.00 | 4 (quads) — required, v/f = 2.00 |
| `usemtl` per file | exactly 1, all 13 files | exactly 1, all 18 files |
| `vt` per face | 3 real, all 13 files | 4 real, all 18 files |
| UV scale | `cm/100` → 1 texture tile = 1 m | `cm/100` → 1 tile = 1 m |
| vertex sharing between faces | none | none |
| duplicate vertex coordinates | **0** | **0** (was 37 in `SM_Home_Walls` — see §8) |
| degenerate triangles | **0** | n/a (quads; all 4 corners distinct) |
| plate coverage gate (`SM_TowerRoofDeck`) | top 1.0173, bottom 1.0347, both ≥ 0.9990 | n/a |

**Triangle counts**

| file | before | after | file | quads before | quads after |
|---|---|---|---|---|---|
| `SM_TowerPumpHall` | 408 | **696** | `SM_Home_Walls` | 825 | **1650** |
| `SM_TowerShaft` | 768 | 768 | `SM_Home_Floor` | 5 | **144** |
| `SM_TowerDecks` | 3540 | 3540 | `SM_Home_Ceiling` | 7 | **11** |
| `SM_Tower_Tank` | 1528 | 1528 | `SM_Home_Roof` | 6 | **132** |
| `SM_TowerRoofDeck` | 3564 | **4200** | `SM_Home_Radiator` | 732 | **835** |
| `SM_TowerLampRoom_Glass` | 96 | 96 | `SM_Home_Stove` | 130 | **348** |
| `SM_TowerFinial` | 206 | 206 | `SM_Home_Table` | 48 | **522** |
| `SM_TowerBridge` | 1020 | 1020 | `SM_Home_Curtain` | 108 | **288** |
| `SM_TowerWindow` | 168 | 168 | `SM_Home_Courtyard` | 25 | **49** |
| `SM_TowerWindow_Glass` | 36 | 36 | `SM_Home_Door` | 37 | 37 |
| `SM_TowerLadder` | 744 | 744 | `SM_Home_DoorInt` | 36 | 36 |
| `SM_TowerServiceSlot` | 96 | **120** | `SM_Home_WindowFrame` | 288 | 288 |
| `SM_WindowGlowPlane` | 12 | 12 | `SM_Home_Glass` | 32 | 32 |
| | | | `SM_Home_Bed` / `_Samovar` / `_Chest` / `_Well` / `_FloorWet` | 66 / 224 / 42 / 46 / 2 | unchanged |
| **tower total** | **12186** | **13110** (+924) | **home total** | **1672 quads** | **4752 quads** (+3080) |

---

## T1 — tank ⌀6.98 vs spec ⌀6.80 — **PARTLY FIXED, residual documented**

**Claim:** the tank measures 6.98 m; the spec says 6.80 m; check whether that is a
genuine over-build or an across-corners / across-faces convention on a 16-gon.

**Arithmetic, done first.** The tank is a **64-gon**, not a 16-gon, so the convention
difference the audit hypothesised is `2R(1 − cos(π/64))` = **0.82 cm**, not 18 cm.
The convention explanation does not hold, and I say so rather than adopting it.

**What the 6.98 actually was.** Two things stood outside the 680 shell:

| element | radius | z | verdict |
|---|---|---|---|
| tank wall shell | 332 → 340 | 1720–1960 | already ⌀680, correct |
| top rim band | 332 → **348** | 1952–1960 | **16 cm of unrequested over-build** — the whole of the measured 696 |
| manway coaming + hinged cover + 4 dogs | up to **353.38** | 1782–1888 | a bolted cover must stand proud |

**Fix applied.** The rim is now flush at `TANK_R`, so the shell's largest radius is
exactly 340.0.

| | before | after |
|---|---|---|
| shell X extent (measured) | −340.00 … 340.00 (680.00) but file bbox **696.00** | file bbox **680.00** |
| max radius, whole file | 348.04 | **353.38** (manway dogs only) |
| across faces, 64-gon @ R=340 | 679.18 | 679.18 |

**Residual, stated rather than hidden.** The manway dogs still reach r = 353.38, so
the *silhouette* of the tank is 706.8 across the dog corners. This is geometry that
has to exist — you cannot bolt a manway cover flush — and it is annotated in
`build_tank()`. The **spec number ⌀680 is now the measured tank diameter.**

---

## T2 — lamp room 2.40 vs spec 2.60 — **JUSTIFIED (measurement scope, no defect)**

**Claim:** the lamp room is 2.40 m; the spec says 2.60.

Measured off the written file:

| element | measured | what it is |
|---|---|---|
| curb band, z 1960–1980 | **260 × 260** | the lamp-room **exterior** width — the spec's 2.60 |
| frame, z 1986–2170 | 260 × 260 | posts at ±130, mullions, door lintel |
| glazing (`SM_TowerLampRoom_Glass`) | **240 × 240** | panes, correctly inset 10 cm per face |
| clear height | 1980 → 2160 = **180** | [D21]; the spec's "lamp room clear 180" |

The audit's 2.40 is the **glazing**, not the lamp room. [D20] "lamp room 260×260, int
220×220, h180" — 260 is a **width**, 180 is the height, and both are built. **No
change made.** The clear height was not touched: no head rail is placed inside
1980–2160, precisely so the 180 cm survives.

---

## T3 — roof deck "2.10 m lantern housing, walk surface at 19.60" — **JUSTIFIED, plus 2 real defects fixed**

**Claim:** `SM_TowerRoofDeck.obj` is a 2.10 m lantern housing; the walkable surface is
the tank roof at 19.60 m, a 20 cm error.

**The 2.10 m is the file's bounding box, and it is correct that it spans 210 cm.** The
file necessarily contains the lantern *frame*, which rises from the walk surface to
2170. Reading a bounding-box height and calling the file a lantern housing measures
the box, not the deck.

**What the file actually contains, measured:**

| probe | result |
|---|---|
| up-facing walk surface | **z = 1980.0** (exactly), 108 triangles, 608 105 cm² |
| deck plate radius span | 176.9 → **440.0** cm (⌀880 = [D19]) |
| 96-gon @ r440 full / − 100×100 hatch | 607 778 / 597 778 cm² — matches the measurement |
| triangles with centroid inside the 100×100 hatch at (0,−300) | **0** → the hatch is a real hole, not a painted one |
| guard rail | r 422–434, top rail **110 cm above the deck** ([D25]) |
| parapet upstand | 1980 → 2020, continuous except the bridge gap at ±0.28 rad |
| finial apex | **2200.00** ([D21]) |
| 1960 | the **underside** of the deck plate — 116 down-facing triangles, no up-facing walk surface. This is what the audit read as "the walkable surface". |

So the 20 cm error does not exist. **The deck is real and was already correct.**

**Two genuine defects found while proving that, both FIXED:**

1. **The lantern had no way in.** The glazing (`build_lamproom_glass`) leaves a 100 cm
   gap at y −50…+50 on the −X face and the spec's actor note says *"100 cm door
   opening on the −X face"* — but the Y-mullion loop emitted bars spanning the **full**
   x width (−lh…+lh), so the bar at yy = 0 ran straight down the middle of that
   doorway and split it into two 46 cm slots. A 164 cm capsule passes neither.
   **Fix:** each bar is now split into a between-the-faces span plus a +X stub; the
   −X face gets none. Re-measured: **0 blocking vertices** in the doorway volume
   (y −46…46, z 1982…2158, x −137…−118).
2. **The drain grate was buried inside its own sump.** Four bars were authored at
   1982–1989, inside a kerb box spanning 1978–1990 — 16 quads of solid geometry no
   camera can see. **Fix:** bars moved onto the kerb top, 1990–1997. Visible in
   `gaps_tower_deck.png` as separate bars.

**Also added** (§6): the missing `SM_Tower_Winch`.

---

## T5 — service slots at 695/1095/1495 — **FIXED**

**Claim:** 190 cm gap to the deck below; deck pitch is a uniform 400; they need to be at
578/978/1378.

**Arithmetic, confirmed independently.** Decks are `[400, 800, 1200, 1600]`, pitch
400. The enclosure is `SLOT_H = 178` tall. The only world Z at which it both sits *on*
a deck and keeps its full 178 clear is `deck + 178`:

```
400 + 178 = 578     800 + 178 = 978     1200 + 178 = 1378
```

Confirmed. The measured "before" was worse than the claim: mesh local Z −178…0 at
actor Z 695/1095/1495 gave world **517…695 / 917…1095 / 1317…1495**, i.e. a
**117 cm void** above the deck below (not 190) — a hole in the floor of a stair
enclosure you are meant to walk down.

**The lever.** The actor Z values live in `build_tower_umap.py:440-442`, which this
task must not edit, so **the mesh is the only place the error can be corrected.** All
three actor Z values sit exactly **295** above their deck, so one uniform local shift
lands all three. The mesh local origin stays "the top of the enclosure", which is the
convention that file's own comment documents.

| | before | after |
|---|---|---|
| mesh local Z | −178.0 … 0.0 | **−294.99 … −116.99** |
| mesh height | 178.0 | 178.0 (unchanged, [D26]) |
| S1 world | 517.0 … 695.0 | **400.0 … 578.0** |
| S2 world | 917.0 … 1095.0 | **800.0 … 978.0** |
| S3 world | 1317.0 … 1495.0 | **1200.0 … 1378.0** |
| void above deck | 117.0 cm ×3 | **+0.01 cm ×3** (0.1 mm — the per-element epsilon) |
| headroom above deck | −5.0 cm (sunk) | **178.0 cm ×3** |

**One honest note.** The spec's own actor table (§3, `level_tower_spec:233-235`) puts
S1's base at 800 with `origin="base"`, i.e. a 578 slot would sit one pitch lower than
the spec's S1. The task's target (578/978/1378) is self-consistent and reachable with
the fixed actor Z, and each enclosure now stands flush on the deck immediately below
it — which is what the finding asked for. Flagged, not silently absorbed.

---

## §6 — the 82 spec'd StaticMeshActors — **2 built, 47 correctly out of scope**

The audit reported "61 of 82 have no mesh". Parsed from the spec's actor table
(`ast`, both `TOWER_ACTORS` blocks, 138 `dict()` rows → **82 `StaticMeshActor`**), and
cross-referenced against `out/` with an **explicit** map rather than a filename match:

| | count |
|---|---|
| spec'd `StaticMeshActor` | **82** |
| have explicit geometry today (consolidated generator files) | **33** |
| **missing and tower-authored — my job** | **2** |
| missing, third-party Megascans — asset-acquisition, not geometry | **47** |

The "61 of 82" figure is an artefact of counting a **filename mismatch as missing
geometry**: the spec names `SM_Tower_DeckPlate_Grating`, `SM_Tower_ShaftFrame`,
`SM_Tower_Plinth`, `SM_Tower_ServiceSlot`, `SM_Tower_RoofDeck`, `SM_Tower_LampRoom`,
`SM_Tower_VentCap`, `SM_DryingShopWindow_Frame` — my generators consolidate these into
`SM_TowerDecks`, `SM_TowerShaft`, `SM_TowerServiceSlot`, `SM_TowerRoofDeck`,
`SM_TowerLampRoom_Glass`, `SM_TowerFinial`, `SM_TowerWindow`. All are built.

**The 2 tower-authored gaps, both FIXED:**

| spec actor | spec mesh | disposition |
|---|---|---|
| `Winch_Z6` | `SM_Tower_Winch` | **BUILT.** Bucket-line winch: base plate, 2 splayed A-frames with bearing caps, 68 cm drum + 2 flanges, gear housing, crank arm + handle, guide sheave on a post, and a 9-segment catenary rope run off to the hatch. 640 triangles. |
| `DripPan_Z0_01` | `SM_drip_catcher_pan` | **BUILT.** Galvanised tray at (250, −200) in the pump hall: 96×66, 14 cm deep, 5 cm lip, 9+5 wire grid, standpipe and outlet spout to the drainage channel. 288 triangles. |

**Why they went into existing files rather than new ones.** `build_tower_umap.py:369`
imports a **hard-coded 13-name list** which this task must not edit. A 14th `.obj`
would never reach the level — dead content. The winch is roof-deck furniture on the
deck that file already owns; the drip pan is a pump-hall floor element. Both merge into
the owning file, keeping one material and one draw call.

**Position correction.** The spec places the winch at (−300, 380) → r = **484 cm**, but
the roof deck is r = 440, so the spec actor stands **44 cm in mid-air off the outer
edge**. Same bearing (128.32°), pulled in to r = 350: clear of the lantern
(r = 130√2 = 184) and inboard of the rail (r = 426). Annotated in the source.

**The 47 not built** reference third-party Fab/Megascans assets (`SM_Barrel_01`,
`SM_industrial_caged_sconce` ×7, `SM_concrete_road_barrier` ×5, `SM_modular_pipes` ×4,
`SM_overhead_crane`, `SM_propane_tank`, `SM_fern_02`, `SM_nettle_plant`,
`SM_valve_handwheel`, `SM_modular_airduct_rectangular_01`, …). Those are asset
acquisition under the Priority-2 licence blockers, not geometry generation, and
`AGENTS.md` §5 is explicit that a purchase is a refusal. Left alone deliberately.

---

## H1 — "five of eight zones have zero geometry" — **REFUTED as stated; the zones were bare, and are now furnished**

**The claim does not survive measurement.** The audit's "one 1560 × 800 room" is
`SM_Home_Floor.obj`'s **bounding box**, and that box is correct. It is also not the
flat: `SM_Home_Floor` holds V1/V2/V4/V5/V6, while the two wet rooms (V3 kitchen, V7
bathroom) live in `SM_Home_FloorWet` **by design**, so no single file ever spans all
eight. A per-zone triangle census — every triangle assigned to the zone it is actually
in — found wall + floor + ceiling triangles in **all eight** zones.

**But the finding was pointing at something real:** the zones had shells and nothing
else. H4, spec §3.2's *"emotional centre … the dawn payoff room … the room the finale
camera looks across"*, contained **no furniture at all**. H3's window was over bare
wall. H7 was an empty tiled box. H1 had no stairwell.

**Built (into the 18 files the level builder actually imports — `build_home_umap.py:320`
hard-codes that list, so a 19th `.obj` would be dead content):**

| file | added |
|---|---|
| `SM_Home_Floor` | H1 stair flight: 7 treads, 17.86 rise × 20.57 going = **40.9°** (inside the spec's 44° navmesh limit), stringer, newels, a handrail following the flight at +95 |
| `SM_Home_Ceiling` | H1 soffit re-emitted as 4 bands **around** the stairwell opening |
| `SM_Home_Roof` | roof slab punched around the well, + 22 cm kerb, + 110 cm guard rail (posts, top rail, mid rail) — a real podъезд light shaft open to the sky |
| `SM_Home_Walls` | skirting (12 × 2.2) and cornice (7 × 2.6) on **both** faces of every wall, emitted from the *same* `seg()` walk that cuts the wall, so a run can never cross an opening; architrave casing (7 wide) round all 15 openings |
| `SM_Home_Table` | H4 sofa + 2 armchairs + low table, H5 dresser with work-order papers, H1 letterbox + hook rail + satchel + work-order shelf |
| `SM_Home_Stove` | kitchen east + west counter runs (88 high) with door fronts and handles, **sink** recessed under W_H3, draining board + tap + spout, 2 tiled splashbacks, 4 enamel plates on a drying rack, wall shelf |
| `SM_Home_Radiator` | H7 pedestal basin + bowl + tap + tiled splashback + mirror, and the spec's `Rusty Metal Can` (new `Mesh.tube()` primitive) |
| `SM_Home_Curtain` | curtains on the **five** windows that had none — spec §3.2 H4 demands them on *every* window |
| `SM_Home_Chest` | moved (20,200) → (186,197): the old spot was inside the new stair flight |

**Verification is now a build gate, not a human habit.** `verify_zones()` in
`gen_home.py` re-reads the written `.obj` files and **fails the build** if any zone
lacks wall/floor/ceiling, if the ceiling is not at 250/230, if the stairwell is
covered, or if any circulation link has a floor hole (10 cm lattice, up-facing floor
triangles only). Current output: **all 8 zones pass, 100.0 % floor coverage on every
zone, the H0→H1 stoop, the H6→H4 link and the stair well.**

---

## H3 — "there is no stairwell, but Grandpa's spawn needs one" — **FIXED, and the premise corrected**

**The stairwell belongs to H1, not H3.** Spec §3.2 H1: *"Entrance vestibule & landing
… 3.2 × 2.6 = ~8.3 m², **stairwell shaft rising 9 m to H2**"*. Spec §3.8: *"Required
actors: `BP_Threat_C_0` **on the stairwell landing (H1)**"*. H3 is the kitchen. The
audit asked for a stairwell in the wrong room.

**Built anyway, in the right one:** 7 treads rising north along H1's west wall inside a
**116 × 144** well, formed by the flat's own walls (`h1_west` at x = −12,
`vest_north` at y = 260) so it needs no extra lining. 9 m ≈ 3.6 storeys, so the
blockout models the first half-flight (125 = half a 250 cm storey) and the light well
above it, which is what a 1979 khrushchyovka podъезд actually is. The flights above
z = 250 are out of scope and are not faked.

**Where Grandpa spawns — stated, as asked:** `GN_SPAWN = (250, 60, 0)`, on the H1
landing just inside the front door, facing the flat. It is the open part of the
landing, clear of the stair well, the entrance door swing (x 150–240) and the corridor
doorway (x = 320, y 60–150). Spec §3.2 calls H1 *"Maximum — the only room he enters"*
and §3.8 puts him on this landing, so the spawn point and the built geometry now agree.

---

## H5 — bedroom window faces north — **ACCEPTED, with the lighting consequence stated**

**Confirmed.** `W_H5` is cut in `bed_north`, plane **y = 520**. The flat's true north
exterior wall is `north_b` at **y = 652**. Between them is a fully enclosed light well
**132 cm deep, 392 cm wide** (x 634–1026), walled on all four sides
(`bed_north` 520, `north_b` 652, `bed_west` 640, `bed_h4_wall` 1020).

**Why the second option was not taken.** Cutting an east-facing opening needs an east
**exterior** wall. H5 is x 640…1020, y 180…520; its east side is the partition
`bed_h4_wall` at x = 1020 opening into H4, and its west is `bed_west` at 640 opening
into H3/H7. The only way to give the bedroom an east exterior wall is to change the
room rectangle, which breaks the spec's own 3.8 × 3.4 m. **The spec's adjacency
genuinely leaves the bedroom a north exterior wall only**, so the honest verdict is to
accept it, not to invent geometry that contradicts the room table.

**Lighting consequence, precisely:**

- **No direct dawn in H5.** A north aperture at any keyframe receives no sun; the sun
  is in the east/south-east. The bedroom's own light is a soft, cool, top-lit wash
  down the light well — which is exactly what spec §3.2 asks for (*"One window, softer
  than H4"*), so this is arguably the spec working, not failing.
- **H5 is lit indirectly, from two places:** (a) the 100 cm cased opening
  `D_H5_H4` (x = 1020, y 300–400, z 0–210) admits H4's east-window bounce — H4's
  `W_H4a` at y 240–350 is directly behind it; (b) the bedroom door `D_H2_H5` admits the
  corridor's `W_H2` east light.
- **What this costs the finale.** The level's dawn key is H6's south window and H4's
  pair of east windows. H5 is one room removed from both, on the wrong side of the
  plan. It must be graded as a *cool* room and must not be relied on for any dawn
  read. Grandma's absence is spec'd as *"the level's quietest idea"* — a dim north
  bedroom serves that, but it is a lighting note for `LIGHTING_SPEC.md`, not a
  geometry fix.
- **Not changed.** No second opening was cut.

---

## §7 — two further defects found by looking at the renders, not by reading code

Both were invisible to a bounding-box audit and both are now build-gated.

| # | defect | evidence | fix |
|---|---|---|---|
| 1 | **H6, the level's finale vantage, could not be walked into.** H6's interior stops at y = 0 but H4's south wall stands at y = 168, and the `C_H4_H6` cased opening is cut in *that* wall. For 168 cm there was **no floor, no ceiling, no side walls** — H6 rendered as a detached box. | first `gaps_home_plan.png` render: a visible gap between H4 and H6; `gaps_home_plan.png` after the fix: a continuous neck | `V6_LINK = (1240, 1480, 0, 168)` added to the floor and ceiling; `h6_west` / `h6_east` extended y −172…180. Floor coverage on the link: **100.0 % of 408 sample points** |
| 2 | **The entrance step was in the wrong place and the ground between it and the door was void.** A 30 × 30 step at (0, −190)…(0, −160) is **150 cm west** of the door (`D_H1` at x 150–240), and nothing spanned y −160…−24. | caught by the new floor-coverage gate, not by eye | stoop landing 150 × 136 at (120, −160), two 2 cm risers, two cheeks. Coverage on the H0→H1 approach: **100.0 % of 126 sample points** |

A third, non-geometric defect was also corrected: `SM_Home_Walls` was emitting **37
exact duplicate vertex coordinates** because `_uniq()`'s nudge space was capped at 96
offsets and *ran out* once the trim runs started sharing corners between adjacent
segments. The nudge now walks a bounded lattice and loops until it finds a free
coordinate, so a duplicate cannot survive: worst-case displacement 0.072 cm = **0.72 mm**,
far above the 0.01 cm contract floor and far below visibility. Duplicate count is now
**0** across all 31 files.

---

## §8 — the four renders, and what they actually showed

All four were produced by importing `_staging/preview/tool_obj_raster.py` **without
modifying it** (preview tints are injected into its `ALBEDO` table at runtime; the
service slots get a preview-only red override because every tower file shares one
`usemtl` and the contract allows exactly one per file).

| image | what it proves | what I saw |
|---|---|---|
| `gaps_tower_deck.png` 1600×1000 | the deck from the **real** player eye height (spec: capsule half 82 + camera 58 = **140 cm**, not 170 → eye at 2120), standing on it | Walk surface fills the lower frame at foot level. **Guard rail legible all round** — posts, top rail, mid rail, kick, 110 cm. **Lantern** as a glazed box on posts with mullions and the finial cap plate. **Winch** on the right: drum, both flanges, A-frames, crank arm and handle, sheave. **Drain kerb + grate** mid-frame, bars individually visible on the kerb top (they were buried before the fix). **Hatch** as a dark quadrilateral bottom-centre with its 20 cm coaming — a real opening, you see through it. Winch rope running to it. |
| `gaps_tower_sections.png` 2400×1560, 1 m grid | deck 1980, finial 2200, slots at corrected rises | Magenta **2200** on the finial apex. Yellow **2160** on the lamp-room roof. Green **1980** along the deck plate, with the rail, winch and bridge all sitting on it. **Three red slot bars sit directly on the 400 / 800 / 1200 blue deck lines** with 178 cm of headroom above each — the corrected rises. *Limit, stated:* the shaft's X-bracing and ties at y = ±280 are nearer the camera than the slots at y = −52, so only the clear band of each slot shows; the 0.01 cm void and 178 cm headroom come from the numeric probe, not from this image. |
| `gaps_home_plan.png` 1900×2200, 1 m grid | all **eight** zones with real openings | All eight resolve: H0 courtyard with the well; H1 vestibule with the stepped stair treads; H2 corridor; H3 kitchen with both counter runs, the sink, the table and the samovar; H5 bedroom with the bed and dresser; H4 main with sofa, armchairs and low table; H7 bathroom with basin and can; H6 alcove — **joined to H4 by the new link corridor**, which is the visible difference from the pre-fix render. Door and window openings read as gaps in the wall bands. |
| `gaps_home_sections.png` 2600×780, 1 m grid | the 250 cm ceiling | True south elevation, `eye.z == look.z` so world Z maps linearly to screen Y. **Red 250 runs along the soffit top for the whole flat. Cyan 270** sits 20 cm above it on the roof underside. **Purple 230** marks the lower H6 alcove ceiling. **Yellow 125** crosses the stair head, and the stepped treads are visible at the left rising to meet it. |

Both elevation shots were **wrong on the first render and were fixed and re-rendered**:
`tool_obj_raster.render` documents `light` as *"L points TOWARD the light"*
(`tool_obj_raster.py:220`), and I had passed a travel direction, so every visible face
was back-lit and the frames came out at 0.26 ambient — a black image. The deck shot was
separately blown out to near-white at exposure 1.15 and was pulled back to 0.82.

---

## §9 — still missing

| item | why | whose job |
|---|---|---|
| 47 spec'd tower actors on third-party Megascans assets | asset acquisition; `AGENTS.md` §5 makes a purchase a refusal, and §5 also bars the licence strings being skipped | asset / licence pass (Priority 2) |
| Kitchen window `W_H3` is in an **interior** partition | **new finding, not fixed.** Spec §3.2 calls H3's window *"the strongest dawn source in the level (east-facing)"*, but `kit_east` at x = 640 is the partition between the kitchen and the **bedroom**. So the spec's single strongest dawn source is currently a window into H5, not onto the east façade. Out of the requested scope, and moving it changes the kitchen/bedroom wall topology — flagged, not silently altered. | lighting / level pass |
| Stair flights above z = 250 in the H1 shaft | the spec's flat is a single storey in circulation; 9 m of shaft is modelled as an open light well rather than five flights of fake geometry | intentional |
| Manway hardware exceeding the 353 cm radius on the tank | a bolted cover must stand proud of the shell | documented, accepted |
| Spec §3 actor table puts S1's base at 800, the task target puts it at 400 | the level builder's actor Z (695) is fixed and out of scope; see T5 | needs an LO/spec decision |
| `H4` still has no beech fern, dried flowers in a vase, or geranium on the sill | spec dressing, modelled as the low-table cuttings and the sofa; the plants themselves are `Megaplants` assets | asset pass |
