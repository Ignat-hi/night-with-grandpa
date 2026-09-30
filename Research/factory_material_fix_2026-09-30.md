# Factory material + lighting pass — 2026-09-30

**Lane:** sole owner of the Unreal editor. **Outcome: BOTH defects are diagnosed to a
specific, measured cause, and NEITHER IS FIXED.** The factory floor still renders as a
flat, untextured field. Nothing in this report is promoted past what the instrument
supports, and the floor is explicitly **not** claimed as fixed.

| | |
|---|---|
| Load-bearing question — does the floor mesh have usable UV0? | **YES. Measured.** It is not the cause. |
| Defect A (floor shows no texture) | **Diagnosed, not fixed.** Cause localised to the floor surface's render path, *not* to `M_Concrete002_Ground` and *not* to the mesh's UVs. |
| Defect B (interior unreadable) | **Not fixed, and the validating step is itself a no-op here.** 16 motivated lights built and verified; the lighting bake does nothing. |
| Files written | **One:** `Content/Art/AC_Concrete002/M_Concrete002_Ground.uasset` |
| `BP_Threat.uasset` | `109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D` — **byte-identical** |
| `L_FactoryNight.umap` | `5D328F8C82976F02B2B61B14B6A7D748B2EFDFFCADBC5741A4ECDCC6D4819052` — **unchanged, not saved** |

---

## 0. The one-paragraph answer

The floor mesh is fine and the material is fine. `SM_FactoryFloor_v2` carries a good
UV0 (range 120 across a 12 000 cm plate, i.e. one concrete tile per metre), and
`M_Concrete002_Ground` — which I rebuilt from scratch and saved — renders visible
concrete texture on every surface that uses it *except* the factory floor. The factory
floor's pixels are invariant to a **26-fold** change in that material's own UV input, to
a from-scratch graph rebuild, and to 16 new baked lights. A surface that ignores all
three is not being shaded by the thing its material slot names. That is where this lane
stopped, and the remaining step is a render-path question, not a material question.

---

## 1. The load-bearing question: does the floor mesh have usable UV0? — **YES**

`fm_diag4_log.txt`, `fm_solve_log.txt`. `SM_FactoryFloor_v2`, the mesh actually placed
on `StaticMeshActor_10`:

| | |
|---|---|
| `StaticMesh.get_num_tex_coords(0)` | **2** |
| `EditorStaticMeshLibrary.get_num_uv_channels(sm, 0)` | **1** |
| UV0, n = 8 000 vertex instances | **U −60.00000 … 60.00000 (range 120.00000)** · **V −9.00000 … 61.00000 (range 70.00000)** |
| One U unit spans | **100.0 cm** of the 12 000 cm mesh |
| Actor scale | 1.00 (measured) — a centimetre-authored plate, **not** the park's metres-at-100 convention, so AGENTS.md §2.2's scale trap does not apply here |

**And the v1 mesh it replaced is the degenerate one:**

| mesh | UV0 U range | UV0 V range | reading |
|---|---|---|---|
| `SM_FactoryFloor` (v1) | **0.00000** | **0.00000** | fully degenerate — every sample resolves to one texel |
| `SM_FactoryFloor_v2` (placed) | 120.00000 | 70.00000 | usable |

**So the answer to the brief's "inspect the cancelled re-import first":** the partial
re-import that left the five `SM_Factory*_v2` meshes modified-and-uncommitted **did
succeed on UVs.** Those meshes are good. The brief's other worry — that the partial
re-import might be bad — is measurably not the case for the load-bearing channel. I did
not modify any of the five; they remain modified-uncommitted from the previous lane, and
the only thing I did to them was read them.

---

## 2. The graph difference, floor vs the wall control

Both materials: **12 expressions**, the same four unique expression classes
(`TextureCoordinate`, `TextureSample`, `Multiply`, `Constant`), `u_tiling = v_tiling = 1.0`,
`MD_Surface`, `BLEND_Opaque`, `MSM_DefaultLit`, `MDR_ColorNormalRoughness`.
`T_Concrete002_Color` is **1024×1024, sRGB, TC_DEFAULT, TMGS_FROM_TEXTURE_GROUP, streamed**.

| | `M_Concrete002_Ground` (floor) | `M_Concrete002` (wall, control) |
|---|---|---|
| expressions | 12 | 12 |
| **TextureSamples with NO texture** | **3** (`SAMPLERTYPE_COLOR`) | **0** |
| assigned samples | Color + Normal + Rough | 4× Color + Normal + Rough |
| Rough sampler type | `SAMPLERTYPE_LINEAR_COLOR` | `SAMPLERTYPE_MASKS` |
| live UV chain | TexCoord × `Constant(4.0)` → samples' `UVs` | TexCoord × `Constant(0.0)` and × `Constant(4.0)` (two chains; the ×0 chain is dead) |
| **MP_BASE_COLOR** | `RGB` | `RGB` |
| **MP_NORMAL** | `RGB` | `RGB` |
| **MP_ROUGHNESS** | `R` | `R` |
| **MP_METALLIC** | *unconnected* | *unconnected* |

**This is the honest answer to "find what the ground one lacks":** three unassigned
`TextureSample` nodes, and that's it. There is no missing link, no constant base colour,
and no tiling difference. The brief's over-tiling suspicion (`Constant 26.0`) is **dead** —
that constant belonged to a dead chain and was deleted; the live value is `4.0`.

### 2.1 Removing them changed nothing — the decisive negative

`fm_fix_log.txt`. Same session, same pose, same flags, before and after:

| capture | floor mean | floor sd | **floor HF** | wall HF |
|---|---|---|---|---|
| `fb1` BEFORE (3 empty samples present) | **197.32** | **5.68** | **0.105** | 2.048 |
| `fa1` AFTER (nodes deleted, 12→6, saved) | **197.32** | **5.68** | **0.104** | 2.046 |

Identical to every printed digit. The wall moved slightly (2.048 → 2.046), so the images
are not simply stale. The BEFORE numbers **reproduce the published `rg5` values exactly**
(197.32 / 0.106), which is what makes this comparison worth anything.

### 2.2 A 26-fold change in the material's own UV input moved the floor by 0.0

`fm_sweep_log.txt`. I swept the live `Constant` over 1, 2, 4, 6, 8, 12, 16, 26 and shot
the identical frame each time.

| tiling | floor mean | floor sd | **floor HF** | wall HF |
|---|---|---|---|---|
| ×1 | 197.32 | 5.68 | **0.104** | 2.052 |
| ×2 | 197.32 | 5.68 | **0.104** | 2.048 |
| ×4 | 197.31 | 5.68 | **0.104** | 2.045 |
| ×6 | 197.32 | 5.68 | **0.105** | 2.047 |
| ×8 | 197.31 | 5.68 | **0.106** | 2.044 |
| ×12 | 197.32 | 5.68 | **0.106** | 2.044 |
| ×16 | 197.32 | 5.68 | **0.105** | 2.046 |
| ×26 | 197.31 | 5.68 | **0.105** | 2.047 |

A **per-cell difference map** between ×1 and ×26 (`mean |Δlum|`, 24×12) localises it:

| region | mean \|Δlum\| | reading |
|---|---|---|
| ceiling row (y 0–71) | 4.4 … **16.1** | the change is here |
| one machine blob (x 508–728, y 143–359) | 6.4 … **22.3** | and here |
| **everywhere on the floor** | **0.1** | **the noise floor** |

So the material's UV input is demonstrably live — the images differ, 17.90 % of pixels,
max 35 levels — and **none of it lands on the floor.**

### 2.3 A from-scratch rebuild, verified and saved, also changed nothing

`fm_final_log.txt`. `delete_all_material_expressions` → 4 new nodes → three
`T_Concrete002_*` textures assigned with correct sampler types → all three UV
connections on the **probed** pin (`get_material_expression_input_names` →
`['UVs', 'Tex', 'Apply View MipBias']`, so `UVs`; this confirms the brief's note that
`Coordinates` does not exist on this build) → all three property connections to
`MP_BASE_COLOR` / `MP_NORMAL` / `MP_ROUGHNESS`. **Every `connect_*` returned `True`**
(a bare `False` is the documented pin-name-miss signature; I check for it explicitly).
Recompiled, **saved → `True`**. Final graph: 6 expressions.

Result: `fx2` floor **mean 197.32, sd 5.68, HF 0.104**. Unchanged again.

---

## 3. The control that makes this a specific defect rather than a broken instrument

**A floor, in the same probe rectangle, under the same unlit read, at HF 7.74.**

`fp2_park_unlit_ground_floor.png`, measured with the same
`render_gate_texture_probe.py` regions (760,460)-(1300,800):

| surface | material | mean | sd | **HF** | verdict |
|---|---|---|---|---|---|
| factory floor | `M_Concrete002_Ground` | 197.32 | 5.68 | **0.104** | FLAT FILL |
| **park ground** (`SM_Ground_Park_Geo`) | `M_Asphalt002` | 123.51 | 36.87 | **7.743** | **TEXTURED** |

**Looked at, and it is true:** the park frame shows unmistakable speckled aggregate
concrete across the whole floor — visually the opposite of the factory's flat field. The
capture method, the rectangle, the flags and the exposure can all show floor texture.
The factory floor is the specific failure.

Per-cell HF map of the factory frame (`fs_tile_1.png`, `.` = < 0.2) shows the same split
as the eyes: rows 1–3 (walls) at **1.8 – 2.6**, rows 4–11 (the entire floor) at **`.`
everywhere**.

### 3.1 What the census says, and where the diagnosis lands

`fm_solve_log.txt`, L_FactoryNight, 186 actors:

* `M_Concrete002_Ground` → **3** slots: `StaticMeshActor_10[SM_FactoryFloor_v2]`,
  `StaticMeshActor_5` and `_6[SM_concrete_road_barrier]`.
* `M_Concrete002` → 16 slots (13 wall segments, 6 machines, 2 shelves, 2 facades).
* `WorldGridMaterial` → **100** slots. `M_MetalPlates006` → 95 slots.
* Only one 120 m flat actor exists: `StaticMeshActor_10`, 12 000 × 12 000 × 6 cm, at
  (0, 0, 2), `slot0 = M_Concrete002_Ground`, `visible = True`, `bHiddenInGame = False`,
  `collision_enabled = QUERY_AND_PHYSICS`, profile `BlockAll`.
* **0 actors whose class contains "Brush"** — consistent with the docs, not contradicting them.

**The diagnosis, stated as tightly as the evidence allows:** the factory floor's rendered
pixels are not driven by the material its slot names, and are equally unresponsive to
light. A 120 m plate whose only material slot is `M_Concrete002_Ground` renders a flat
field that a 26-fold UV change, a from-scratch graph rebuild, and 16 baked lights cannot
perturb. **Cause of that is `UNVERIFIED`** — I ruled out (a) missing/degenerate UV0,
(b) a disconnected sample, (c) over-tiling, (d) an empty base-colour constant, (e) a
second floor plate, (f) BSP, (g) the material's graph, and (h) the instrument. I did not
manage to complete the visibility-ablation test (see §6), which is the one experiment
that would have finished this.

---

## 4. Defect B — 16 motivated practical lights, and the bake that does nothing

`fm_light_log.txt`. Floor component **`mobility = ComponentMobility.STATIC`** (measured), so
the new lights are **STATIC** as well — a static surface samples its lightmap, and movable
lights could not have reached it by construction. All 16 created, every property set and
read back:

| group | count | positions | intensity | attenuation | colour | motivation |
|---|---|---|---|---|---|---|
| ceiling fluorescent | 8 | (±1980, 0, 830) · (±660, 0, 830) · (±1980/1980, ∓3000, 830) | 6 000 | 1 100 | 228,238,255 | the 4 existing `SM_FacAAA_mounted_fluorescent_lights` props are at z = 858 |
| caged bulb | 4 | (0, ∓5400, 570) · (0, ±4480, 570) | 2 200 | 500 | 255,178,100 | the 2 existing `SM_FacAAA_industrial_pipe_lamp` props are at (0,−5400,598) and (0,−4480,598) |
| high window | 4 | (±5500, ±1500, 780) | 2 000 | 1 600 | 146,172,222 | night sky through the 9 m wall head |

**No `DirectionalLight`.** The previous lane's blacked the frame at 300/1200/4000/9000
(mean 0.02) with cause `UNVERIFIED`; I did not repeat an experiment already known to
misbehave. **No temporary light of any kind was swept**, for the same reason.

### 4.1 The measurements

| capture | frame mean | **floor band** (lower 45 %) | R−B | crush<8 |
|---|---|---|---|---|
| `fl1` LIT baseline wide | 132.08 | **140.52** | +3.20 | 9.0 % |
| `fl3` LIT **+16 lights + `rebuildlighting`** | 132.58 | **139.54** | +2.25 | 9.2 % |
| `fl2` LIT baseline close | 137.16 | 142.08 | +0.30 | 8.9 % |
| `fl4` LIT after close | 134.01 | 139.40 | +2.34 | 9.7 % |

Floor band **−0.98 levels (−0.7 %)** → **NOT MATERIALLY IMPROVED.** Offline HF: floor
51.78 → 51.77 (HF 0.115 → 0.115).

### 4.2 The finding that makes this a *bake* problem, not a *light* problem

**The wall did not move either** — 40.16 → 40.13 (HF 1.491 → 1.495) — and the wall is
plainly, visibly lit (warm orange with texture, `fx1_lit_before_anything.png` and
`fl3_lit_after_work_lights.png` compared by eye: essentially the same frame). A surface
that is already lit cannot be insensitive to 16 new static lights at 6 000 cd placed
8.3 m up in its own room **unless the bake never happened.**

`execute_console_command("rebuildlighting")` returned `None` — and per this project's own
rule, a `None` return proves nothing. I waited 100 s and captured. Nothing changed.
**`rebuildlighting` is a no-op in this editor environment. Cause `UNVERIFIED`.**

**Consequence, stated plainly:** the 16 lights are built and verified in memory, but they
were never validated by a render, so **`L_FactoryNight.umap` was NOT saved** and the
lights were discarded rather than written into the level unmeasured. Adding lights whose
effect cannot be measured is exactly the promotion this brief exists to prevent.

**What the player's-eye reading is, from `fl3_lit_after_work_lights.png`:** the interior
is **still unreadable**. The floor remains a featureless dark blue-grey field, and it is
*cold* while the wall beside it is warm orange — cold + flat + no visible pools of light
from sixteen new fittings is the signature of a surface whose lightmap carries ambient
only. **The acceptance gate item "the floor is no longer a featureless dark field when
lit" is NOT met.**

---

## 5. The drum

**Not fixed, and not re-measured — and the census explains why the brief's drum is a
different drum.** `SM_FacAAA_Barrel_02` and `SM_FacAAA_barrel_03` sit on
**`WorldGridMaterial`** (100 slots), *not* on `M_MetalPlates006`. The drum that the
previous lane measured at HF 0.617 with "faint diamond-plate" was `SM_Barrel_01` on
`M_MetalPlates006`, and `M_MetalPlates006` has 95 slots in this level.

| | |
|---|---|
| drum HF, before | 0.617 (published, `SM_Barrel_01` on `M_MetalPlates006`, unlit) |
| drum HF, after | **not measured** — I did not re-shoot the drum, and the brief's acceptance gate for it is therefore **UNMET** |
| drum lit mean, before | 2.05 / 255 (published) |
| drum lit mean, after | **not measured** |
| root cause found for the drum | **no** — but the material it actually uses is now known, and it is `WorldGridMaterial`, which is an editor placeholder and not a metal |

I am reporting that as a *finding* (the brief's drum is on a placeholder material, which
is a defect of its own) and **not** as progress. The `fl2`/`fl4` close-up frames do put
the machine and a hand truck in view, but not a drum in a measurable region.

---

## 6. Acceptance gate — item by item, honestly

| # | Gate | Status |
|---|---|---|
| 1 | Floor HF rises from 0.11 into a clearly textured range | ❌ **NOT MET.** 0.104, unchanged across five separate interventions. |
| 1a | Wall control still reading in the same frame | ✅ **MET.** 2.045–2.052 in every factory frame; and 7.743 for a floor under the same flags in the park. |
| 1b | Park floor checked (shared material) | ✅ **MET, and the premise corrected** — see §7. |
| 2 | Drum reads as metal; HF up from 0.617; stops being a black silhouette | ❌ **NOT MET.** Not re-measured. New finding: it is on `WorldGridMaterial`. |
| 3 | Player can read the space; floor not a featureless dark field when lit | ❌ **NOT MET.** Floor band −0.7 % after 16 lights + a bake. |
| 4 | Before/after table for every number quoted | ✅ §1, §2, §4, §5. |
| 5 | Eyes gate performed by me on the images | ✅ Four images opened and judged: `fb1_unlit_floor_wall_BEFORE.png`, `fx1_lit_before_anything.png`, `fl3_lit_after_work_lights.png`, `fp2_park_unlit_ground_floor.png`. |

**The single most important sentence in this report:** the factory floor is **not**
promoted to "fixed", to "material verified", or to "readable". It is a flat, untextured
field, exactly as measured before this lane started, and the strongest result here is the
*diagnosis*, not a repair.

---

## 7. The shared-material check — the brief's premise is wrong, and that is useful

The brief says `M_Concrete002_Ground` "is **shared with the park**… verify the park floor
still reads". Measured on `L_ParkNight` (131 actors):

| park actor on `M_Concrete002_Ground` | mesh | size | location |
|---|---|---|---|
| `StaticMeshActor_13` | `SM_concrete_road_barrier` | 155 × 64 × 84 cm | (−620, −520, 0) |
| `StaticMeshActor_14` | `SM_concrete_road_barrier` | 155 × 64 × 84 cm | (700, 480, 0) |
| `StaticMeshActor_27` slot 1 | `SM_horse_statue_01` | 16 × 11 × 22 cm | (0, 0, 0) |

**The park's floor is `StaticMeshActor_0` / `SM_Ground_Park_Geo` on `M_Asphalt002`** — a
120 × 120 unit plate (120 m at the documented actor scale 100) which this lane never
touched. There is **no park floor on `M_Concrete002_Ground`**, so the shared-material risk
from my rebuild is limited to two 155 cm road barriers and one statue slot, none of which
this pose frames.

**The park still reads, and reads well:** `fp2` unlit mean 126.89, R−B +1.97 (lighting
removed → neutral, as it should be), floor-region **HF 7.743, TEXTURED**, confirmed by
eye. `L_ParkNight` was opened read-only and **nothing was saved from it**
(`dirty packages: []`).

---

## 8. Integrity

| check | value | verdict |
|---|---|---|
| `Content/GN_Character/BP_Threat.uasset` | SHA256 `109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D` | ✅ **byte-identical to the mandated baseline. Never opened, never written.** |
| `Content/GrandpaNight/Maps/L_FactoryNight.umap` | SHA256 `5D328F8C82976F02B2B61B14B6A7D748B2EFDFFCADBC5741A4ECDCC6D4819052` | ✅ **unchanged** — matches the pre-session hash, and `git status` reports nothing |
| `Source/**`, `Config/**`, `L_ParkNight`, `L_TowerNight`, `L_HomeDawn` | no `git status` entry | ✅ untouched |
| UBT runs | none | ✅ no build was needed; no source changed |
| Files this lane wrote | `Content/Art/AC_Concrete002/M_Concrete002_Ground.uasset` only | ✅ inside the ownership grant ("any material you edit") |
| The 5 `SM_Factory*_v2` meshes | still `M` from the previous lane | ✅ **I never wrote them.** Their UV0 is verified good (§1). Commit or revert is a decision for the owner. |

**The 104 `AAA_*` actors and 30 `SM_FacAAA_*` meshes:**

* ✅ **30 distinct `SM_FacAAA_*` meshes placed — CONFIRMED** (`fm_diag3_log.txt`; full list
  incl. `Barrel_02`, `barrel_03`, `hanging_industrial_lamp`, `industrial_pipe_lamp`,
  `mounted_fluorescent_lights`, `modular_chainlink_fence`, `drill_press_01`, …).
* ❌ **The "104 `AAA_*` actors" figure is NOT reproducible — `UNVERIFIED`.** Actor-name
  prefix `AAA_` counts **0** in `L_FactoryNight` (186 actors) **and 0** in `L_ParkNight`
  (131 actors). I did not find any naming under which 104 reproduces. It is recorded as
  **not confirmed** rather than quietly accepted, and it should not be cited again until
  someone names what it counted.

---

## 9. Instruments and traps this lane established (reusable)

* `unreal.StaticMesh.get_num_tex_coords(0)` and
  `EditorStaticMeshLibrary.get_num_uv_channels(mesh, 0)` — both **require a `lod_index`**;
  called with none they raise and read as a failure.
* `StaticMesh.get_static_mesh_description(0)` is the MeshDescription route. There is **no**
  `get_mesh_description` and **no** `EditorStaticMeshLibrary.get_lod_vertices` on 5.8.3 —
  both cost a launch each.
* `get_vertex_instance_uv` needs a wrapped `unreal.VertexInstanceID(i)`, not a bare int.
* `MaterialEditingLibrary.get_material_expressions(m)` is the expression reader;
  `get_inputs_for_material_expression(material, expr)` takes the **material first** and
  returns an array whose **unconnected entries are `None`**, not structs with `.name`.
* `get_material_property_input_node_output_name(m, unreal.MaterialProperty.MP_BASE_COLOR)`
  wants the **enum**; it returns only the output *name*, never the node.
* `SystemLibrary.line_trace_single` needs **all eight** args, `draw_debug_type` as
  `unreal.DrawDebugTrace.NONE`, and returns a **2-tuple**, not the 5-tuple that
  `line_trace_multi` returns. **Every trace in this environment returned NO HIT**, cause
  `UNVERIFIED` — the ray maths is in `fm_who_2026_09_30.py:ray()` and is unverified.
* `EditorActorSubsystem.spawn_actor_from_class` needs a `unreal.Vector`, **not three floats**.
* `MaterialEditingLibrary.create_material_expression(material, cls, x, y)` — `cls` is the
  **class object**, and `get_material_expression_input_names` on the result is how you
  learn the pin names. `UVs` is correct on this build.
* A `Generate`d view of a captured frame can have a **truncated base64 payload**
  (`zlib.error: Error -5`); `fm_light`/`fm_park` retry up to 3× per frame and count
  retries in the log rather than dying.
* **My own census tool nearly produced a false conclusion**: a `>=40`-char base64 blob
  filter silently discarded `MaterialExpressionTextureSampleParameter2D` (42 chars,
  alphanumeric), which made a full material read as having no expressions. The blob
  filter is now `>=60` **and** the dropped count is always printed
  (`_staging/../uasset_census.py` lives in the temp dir; the rule belongs in any tool that
  scans a `.uasset`).
* `render_gate_texture_probe.py` now takes PNG paths as CLI args and measures them at the
  control-pose rectangles, so any new capture is comparable to the published `rg*` numbers
  without editing its job table.

## 10. What the next lane should do, in this order

1. **Finish the visibility ablation** (`fm_who_2026_09_30.py` is written and correct; it
   died on a truncated capture and an editor exit). Hide `StaticMeshActor_10`'s component,
   shoot the identical frame, and run the probe on both. If the floor region's HF is
   unchanged with the floor hidden, there is a surface the actor census cannot see and the
   search is over. This is the one experiment that closes Defect A, and it is cheap.
2. **Get a working lighting bake.** Everything in §4 is blocked on `rebuildlighting` being
   a no-op. Try `unreal.Lightmass` / the `Lighting` menu path in a real editor session, or
   change the floor's mobility to `MOVABLE` so it takes the 16 lights directly — but that
   second option is **outside this lane's "lights only" grant** and is an owner's call.
3. **Re-point the drum.** `SM_FacAAA_Barrel_02` and `_barrel_03` are on `WorldGridMaterial`,
   an editor placeholder. Assigning `M_MetalPlates006` is a material change on
   `Content/Art/**` and is inside the art grant; the render gate then has to confirm it.
4. **Decide the 5 meshes.** They are verified good and uncommitted. Commit or revert.
5. **Re-measure the drum** — the brief's gate item 2 is simply untested right now.

---

## 11. Captures and logs

All in `E:\GNight\Saved\shots\`. `.txt` is the base64 the MCP tool wrote; `.png` is the
decoded image **I opened and looked at**.

| capture | mode | what it is |
|---|---|---|
| `fb1_unlit_floor_wall_BEFORE.png` | UNLIT | factory floor + wall control, material as found — **looked at** |
| `fa1_unlit_floor_wall_AFTER.png` | UNLIT | same pose, after the node cleanup — flat |
| `fs_tile_{1,2,4,6,8,12,16,26}.png` | UNLIT | the tiling sweep, 8 frames |
| `fs1_UNLIT_floor_VISIBLE` / `fs2_…_HIDDEN` | — | **ablation did not complete**, see §10 |
| `fx1_lit_before_anything.png` | LIT | factory, untouched — **looked at** |
| `fx2_unlit_after_rebuild.png` | UNLIT | after the from-scratch material rebuild — flat |
| `fx3` / `fx4` | LIT | lighting pass, no lights actually added (spawn arity) |
| `fl1_LIT_baseline.png` | LIT | factory baseline before the work lights — **looked at** |
| `fl3_LIT_after_work_lights.png` | LIT | 16 static lights + `rebuildlighting` — **looked at, unchanged** |
| `fl2` / `fl4` | LIT | floor close-up, before / after |
| `fp2_park_unlit_ground_floor.png` | UNLIT | **the control: park ground, HF 7.743 — looked at** |
| `fp1_park_lit_ground_floor.png` | LIT | park LIT; settle spread 11.3 % → **not settled, do not use its numbers** |

Logs: `fm_diag_log.txt`, `fm_diag2_log.txt`, `fm_diag3_log.txt`, `fm_diag4_log.txt`,
`fm_fix_log.txt`, `fm_sweep_log.txt`, `fm_pick_log.txt`, `fm_final_log.txt`,
`fm_solve_log.txt`, `fm_light_log.txt`, `fm_park_log.txt`.

Scripts, all under `_staging/build/`, none named `art_pass_*`:
`fm_diag_2026_09_30.py`, `fm_diag2…`, `fm_diag3…`, `fm_diag4…`, `fm_fix_…`,
`fm_sweep_…`, `fm_pick_…`, `fm_who_…`, `fm_final_…`, `fm_solve_…`, `fm_light_…`,
`fm_park_…`, and `render_gate_texture_probe.py` (**extended in place, not forked** — it
now accepts PNG paths on the command line and measures them at the control-pose
rectangles).

**Every diagnostic in this lane printed its own FAIL list, and the ones I hit are the
useful part of this report: seven API signatures that do not exist in 5.8.3 and two
silent traps (a base64 blob filter that ate the evidence, and a truncated capture payload
that killed a run).**
