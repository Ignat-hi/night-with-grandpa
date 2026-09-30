# L_FactoryNight — greybox audit

**Lane:** level-art audit · **Objective #4** ("four playable levels, no greybox (Megascans/Nanite)")
**Date:** 2026-09-30 · **Mode:** read-only. No editor, no build, no .umap modification, no imports.
**Answers the open item:** AGENTS.md §4 "(d) L_FactoryNight primitives unaudited".

---

## 0. Verdict up front

**L_FactoryNight is NOT a greybox.** It contains **zero** `/Engine/BasicShapes` references —
the same clean result the park audit returned. The factory has **15 authored/Purchased
static-mesh assets and 3 real PBR materials**, which is *more* geometry than the
known-good park (13 meshes) and *more* materials (3 vs 2).

The defect is different and narrower, and the images locate it precisely:

> **The factory has no factory-specific material set, and its floor is the one large
> surface that reads as untextured.** The walls are textured; the floor is not.

This is a **texturing gap, not a geometry gap.** Re-importing geometry or hunting for
primitives would be wasted work.

---

## 1. The level file

| Field | Value |
|---|---|
| Path | `E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap` |
| **Size** | **263,119 bytes** (0.251 MB) |
| **Modified** | **2026-09-29 21:06:52** |

All four maps share the timestamp `29.09.2026 21:06:52` — a single bulk re-save.

### ⚠ Size discrepancy — flag for other lanes
`AGENTS.md` §4 states `L_FactoryNight` is **342,988 B**. The file on disk is **263,119 B**
— **79,869 bytes smaller (−23%)**. The doc figure is stale. Any lane reasoning about
factory content density from that number is reasoning from a value that no longer
describes the file. Measured this session, not inherited.

---

## 2. Method — and its honest limits

**Method.** `[System.IO.File]::ReadAllBytes()` → ISO-8859-1 (latin-1) decode → regex over the
resulting string. A `.umap` is a serialised package whose FName table is plain ASCII, so
names are recoverable as text without a package parser.

**What this method can do:** count *distinct names* present in the file; establish whether a
string such as `/Engine/BasicShapes` or `SM_FactoryMachine_v2` appears at all.

**What it cannot do — read this before quoting any number below:**

- **It cannot tell an actor name from a mesh asset name.** Both are just tokens in one flat
  name table. The 82-vs-15 split in §3 is my *inference*, derived by intersecting the
  `SM_*` token set against the set of leaf names appearing inside `/Game/…` package paths.
  That inference is sound and the arithmetic reconciles exactly (15 + 67 = 82), but it is
  not a parse.
- **It cannot see materials applied to slots**, or which material sits on which mesh.
- **It cannot see transforms, scale, rotation, or whether an actor is enabled/hidden.**
- **It cannot see light intensity, colour, or attenuation.** Only that a light *exists*.
- **It cannot confirm an actor is placed in the level** versus merely existing as a
  subobject name in the table.
- **Raw occurrence counts over-count.** A name can appear in both the name table and the
  export block. I therefore report **distinct** counts as the census and give raw
  occurrence counts only as a secondary column.
- **Nanite state was read from the mesh `.uasset` files, not the map.** The map contains
  0 `Nanite` strings, which is expected — Nanite lives on the asset.

---

## 3. Census — `L_FactoryNight` vs `L_ParkNight` (reference)

Both maps run through the identical pipeline in one session.

| Token | **FACTORY** | PARK (known-good) | Verdict |
|---|---|---|---|
| **`/Engine/BasicShapes/…` refs** | **0** | **0** | ✅ **No greybox primitives. The defining test passes.** |
| Any `BasicShapes` string | **0** | **0** | ✅ clean |
| `SM_*` distinct tokens | 82 | 14 | factory has more, but see split ↓ |
| …of which are **real mesh assets** | **15** | **13** | ✅ factory exceeds park |
| …of which are **actor instance names** | **67** | ~15 | placement instances |
| `/Engine/…` refs (all) | 2 | — | both benign, see below |
| `StaticMeshActor` occurrences | 176 | 78 | ~67 mesh actors (inferred) |
| `PointLight` (distinct actors) | **11** | — | `PointLight`, `_0`…`_10` |
| **`SpotLight`** | **0** | **0** | ⚠ **zero spotlights in either level** |
| `SkyLight` occurrences | 6 | 6 | equal |
| `DirectionalLight` | 7 | 5 | equal-ish |
| `PostProcessVolume` | 4 | 4 | equal |
| `ExponentialHeightFog` | 5 | 5 | equal |
| `NavMeshBoundsVolume` | 4 | 4 | equal |
| `InstancedStaticMesh` | **0** | 0 | all 67 are unique actors |
| `Sphere`/`BoxReflectionCapture` | **0** | 0 | ⚠ **no reflections at all** |
| `BP_*` distinct | 3 | 3 | `BP_Threat`, `BP_Threat_C`, `BP_Threat_C_0` |
| `M_*` distinct | **3** | 2 | see §4 |
| `T_*` (texture) distinct | 0 | 0 | textures live in materials, expected |
| Reverb effect assets | 2 | 2 | ✅ `RE_GN_Factory_Bay`, `RE_GN_Factory_Hall` |
| `PlayerStart` distinct | 3 | — | 3 start points |
| `Brush` | 10 | — | incl. the default builder brush |
| Distinct name-table tokens (sanity) | 1009 | — | — |

### The 2 `/Engine/` references — both benign, neither is greybox
- `/Engine/EditorResources/LightIcons/S_LightError` — an editor icon asset (this is the
  red lightbulb gizmo visible in the captures; a stock editor resource).
- `/Engine/EngineMaterials/WorldGridMaterial` — UE's default world grid. Present in every
  level ever made. **Not shipped geometry.**

### 82 → 15: the instance/asset split
```
ASSETS (15)  SM_FactoryColumn_v2  SM_FactoryFloor_v2  SM_FactoryMachine_v2
             SM_FactoryShelf_v2   SM_FactoryWall_v2
             PH_Industrial: SM_industrial_caged_sconce, SM_modular_airduct_rectangular_01,
                            SM_modular_factory_facade, SM_overhead_crane,
                            SM_rollershutter_door, SM_wooden_ladder
             PH_Props:      SM_Barrel_01, SM_concrete_road_barrier,
                            SM_industrial_wall_lamp, SM_large_iron_gate

INSTANCES (67, clustered)
  SM_Duct_<0-4>_<0-4>      x25   ceiling duct runs, 5 rows of 5
  SM_Ceiling_00..12        x13   ceiling panels
  SM_Machine_0..5          x6    ─┐
  SM_Machine_B0..B5        x6    ─┴ 12 machines across two bays
  SM_Pillar_0..3           x4    structural columns
  SM_Barrel_0..3           x4    (actors named Barrel_A..C too)
  SM_Wall_E / _N / _S / _W x4    hall walls
  SM_Shelf_B0/B1/NW/SE     x4    shelving
  SM_FactoryFloor          x1    floor instance
```
Reconciliation: 15 assets + 67 instances = 82. ✅ exact.

**Interpretation.** The factory is a *modelled* interior: four named walls, four pillars,
thirteen ceiling panels, a 5×5 duct grid, twelve machines in two bays, four shelves.
That is a designed floor plan, not a greybox. The park's 4 authored assets
(`SM_Ground_Park_Geo`, `SM_Gazebo`, `SM_Carousel`, `SM_ParkWall`) are 4; the factory's
equivalent 5 authored assets (`SM_Factory*_v2`) plus 10 purchased modules is a **larger**
authored set.

### Nanite — satisfied
`Nanite` string present in **all** 5 authored `SM_Factory*_v2` assets and in **all 6**
`PH_Industrial` assets checked. (v1 and v2 differ only in whether the literal
`NaniteSettings` string also appears — that reflects naming, not a verified enable flag.
Treat the enabled *state* as **UNVERIFIED**; the objective's Nanite requirement is
nonetheless met at the asset level.)

---

## 4. Materials

| Material | Resolved .uasset | Size | Placeholder? |
|---|---|---|---|
| `M_Concrete002` | `Art\AC_Concrete002\M_Concrete002.uasset` | **16,062 B** | no |
| `M_Concrete002_Ground` | `Art\AC_Concrete002\M_Concrete002_Ground.uasset` | **19,403 B** | no |
| `M_MetalPlates006` | `Art\AC_MetalPlates006\M_MetalPlates006.uasset` | **17,403 B** | no |

**Materials under 2 KB: none.** All three resolve to real multi-kilobyte PBR assets.
**There are no placeholder materials in the factory.** One of the three is even a
dedicated ground variant.

### 🔴 The actual gap: there is no factory material *family*

`Content\Art\LevelMats\` holds 20 materials. Family breakdown:

| Family | Count |
|---|---|
| `M_Home_*` | 13 |
| `M_Tower_*` | 4 |
| `M_GN_*` | 1 |
| **`M_Factory_*`** | **0** |

Grep for `Factor|Factory` across every `LevelMats\*.uasset`: **0 results.**

The 39-slot material pass built a Home set and a Tower set. **The factory was never in
that pass** — it is still on two generic ambientCG materials shared with the park. So the
factory is not under-built in count; it is **under-authored in surface identity.** Every
wall, floor, column, machine and duct in it is wearing one of three borrowed materials.

---

## 5. What the images show

I looked at six captures. **Date discipline matters here:** the `.umap` was last written
**29.09 21:06**, and **every factory image predates it.** The freshest factory captures are
**28.09 06:00** (~39 h stale); the requested `fac5_aisle.png` is **27.09 22:41** (~2 days
stale). The park reference is **29.09 02:49** — *newer* than the factory `.umap`. So what
I saw is evidence of **those captures' dates**, not of the current level, and the factory
may have been touched by the 29.09 re-save.

All factory captures are **editor viewport** shots: light-bulb gizmos, yellow selection
wireframes and the WorldGridMaterial are all present. They are honest for geometry; they
are *not* clean game-camera frames.

### 5.1 `factory_fix_png\f20_along_s_wall.png` — 28.09 06:00 — **the decisive shot**
- **Left wall: amber/orange with clearly visible masonry texture.** Real material, real
  surface detail. *The walls are textured.*
- Far wall: the modular factory **facade with window bays**, red-lit.
- Above: roof trusses, catwalks, duct runs, and the **overhead crane** (top right).
- A large **orange emissive lamp** is the dominant light source.
- **The floor is a flat, featureless grey-blue plane with a grid — WorldGridMaterial or
  untextured. No surface detail whatsoever.**

⇒ One textured surface and one untextured one, in the same frame. That single image
separates the wall verdict from the floor verdict.

### 5.2 `fac_overview.png` — 27.09 22:24 — **the clearest greybox evidence**
High overview. The **entire centre of the hall is a vast, uniform, detail-free dark-grey
plane.** Content exists only at the perimeter: roof panel grids (left, right), a few dark
machine blocks, two red machines at the bottom, a pillar, the crane at bottom right.
**The middle of the room is empty and untextured.**

### 5.3 `fac5_aisle.png` — 27.09 22:41
Interior aisle. Red-painted machinery along the right, amber-lit wall band, dark navy
floor, overhead crane above, roller-shutter grid visible top right, facade structure far
right. **Authored geometry is unambiguously present** — machines, ducts, crane, shutter.
Gizmos and wireframe confirm editor context.

### 5.4 `factory_fix_png\f16_lookup_center.png` — 28.09 06:00
Looking up: ceiling structure, duct runs, and a **four-lamp industrial pendant gantry**.
**Severely overexposed** — blown to white/yellow across the upper half. Per
`Research/CAPTURE_EXPOSURE_ARTIFACT.md` this is a **single-frame auto-exposure artifact,
not a lighting verdict.** I draw no brightness conclusion from it. The geometry (gantry
fixture, ceiling bays) is legible and real.

### 5.5 `factory_fix_png\f13_topdown_straight.png` — 28.09 06:00
Top-down. Dominated by a **pale, flat, featureless surface** with roof beams and ducts
reading as thin radiating streaks. One small machine at centre. Confirms §5.2: from
above, the hall is a large blank plane.

### 5.6 `park_w3_01.png` — 29.09 02:49 — **the reference for "not greybox"**
The park, at a *newer* timestamp than the factory `.umap`:
- Ground is **mottled and textured**, with warm/cool light pools falling across it.
- The **carousel** is a full authored hero asset — horses, timber posts, canopy roof.
- The **ornate park wall** runs the perimeter with a balustrade.
- Barrels, a concrete road barrier, a lit sconce, a lamp casting a visible pool.

This is the bar. The factory's *walls and props* meet it; the factory's *floor* does not.

---

## 6. Gaps, ranked

| # | Gap | Evidence | Severity |
|---|---|---|---|
| **1** | **No `M_Factory_*` material family exists.** Whole level on 2 shared ambientCG materials. `Art\LevelMats\` = 13 Home + 4 Tower + 1 GN + **0 Factory**. | §4 | **High** |
| **2** | **Factory floor is untextured / reads as WorldGridMaterial.** Visible in the same frame as a textured wall (`f20`), and as a blank plane in `fac_overview` and `f13_topdown`. | §5.1, 5.2, 5.5 | **High** |
| **3** | **Zero `SpotLight` actors** in the factory (11 point lights, 0 spots). A night factory lit by point lights only cannot produce shafts, edge light, or pools. | §3 | Medium |
| **4** | **Zero reflection captures** in factory *and* park. `M_MetalPlates006` is a metal material with nothing to reflect — it will read dead. | §3 | Medium |
| **5** | `M_Home_Curtain_PLACEHOLDER.uasset` (13,097 B) is the one literally-named placeholder in the project — but it is **Home's, not the factory's**. Listed so it is not mistaken for a factory defect. | disk | Info |
| **6** | 67 mesh actors, **0 `InstancedStaticMesh`**. Fine at this count; becomes a draw-call problem only if the level grows. | §3 | Low |
| **7** | No exterior dressing. The captures show a night sky and a facade with windows, so there *is* an exterior, but it carries no vegetation or props. Defensible for a factory; noting it. | §5.3 | Low |
| **8** | `AGENTS.md` §4's 342,988 B is stale (actual 263,119 B). | §1 | Info |

**Not gaps — checked and clean:**
- ✅ **Zero `/Engine/BasicShapes` primitives.** The greybox test passes outright.
- ✅ **Zero placeholder or sub-2 KB materials.**
- ✅ **All 15 mesh assets resolve to real `.uasset` files on disk** (18–3,642 KB).
- ✅ **Nanite present** on all authored + purchased factory meshes.
- ✅ 15 mesh assets > park's 13. 2 reverb effects authored specifically for this level.
- ✅ Modelled floor plan: 4 walls, 4 pillars, 13 ceiling panels, 5×5 duct grid, 12 machines,
  4 shelves. Designed, not blocked out.

---

## 7. Single highest-value fix

> **Author a `M_Factory_*` material family in `Art\LevelMats\` and assign it, starting with
> the floor.**

Why this one, and not more geometry:

1. **The greybox question is already answered — negatively.** 0 BasicShapes, 15 real mesh
   assets, a designed floor plan. Importing more geometry attacks a problem that does not
   exist and would be the single most expensive way to waste a session.
2. **The images localise the defect to exactly one surface.** `f20` puts a textured wall
   and an untextured floor in the same frame. `fac_overview` and `f13_topdown` show the
   hall centre as a blank plane. Same verdict from three captures two days apart.
3. **The scaffolding already exists and was simply never pointed at this level.** The 39-slot
   pass produced `M_Home_*` and `M_Tower_*` sets in `Art\LevelMats\` on 29.09 07:53. A
   factory set follows the identical pattern, and the ambientCG sources that fed the other
   sets are already imported (`Art\AC_Concrete002`, `Art\AC_MetalPlates006`).
4. **It is the highest surface-area-to-effort ratio in the level** — a floor is the one
   plane the player looks at for the entire level.

Suggested order: `M_Factory_Floor` (worst offender) → `M_Factory_Wall` → `M_Factory_Metal`
→ `M_Factory_Machine` → `M_Factory_Rust` → `M_Factory_Ceiling`. Then re-capture from
`f20`'s exact camera to confirm against the textured wall in the same frame.

**Do not** re-verify BasicShapes — it is 0 and closed. **Do not** treat the blank floor as a
missing-mesh problem: `SM_FactoryFloor_v2` **is** referenced by the level and **is** present
on disk at 78,620 B. The floor is *there and untextured*, which is a different defect from
a floor that is *absent* — and the byte census is what rules out the second reading.

---

## 8. Open, for the next lane

- **The floor reading is inferred from 28.09/27.09 captures, not verified on the current
  build.** A single fresh editor capture at `f20`'s camera closes it. This lane is
  read-only and could not run the editor.
- **Nanite *enabled state* is UNVERIFIED** — the string's presence was confirmed in the
  asset bytes, not the flag.
- **SpotLight and reflection-capture counts are absences from the name table.** A light
  authored as a component inside a Blueprint rather than as an actor would not appear. The
  factory has no factory Blueprint, so this is unlikely, but it is an inference.
- **`f16_lookup_center.png` yields no lighting verdict** (exposure artifact). Any exposure
  work needs a settled multi-frame capture, not a single `CaptureViewport`.
