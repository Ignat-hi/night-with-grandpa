# Cloth + PhysicsAsset plan — 2026-09-28

**Owner:** cloth/physics lane. **Files I own:** `_staging\blender\*` and this file.
**Not touched:** `GNThreat.*`, any `.uasset`, any level, `DefaultEngine.ini`,
`NightWithGrandpa.uproject`, `Art\WIP\`.
**Mode:** headless Blender 5.2.1 (`--background --factory-startup`) + CPython.
**Editor:** never opened. **Build:** never run. **PIE:** never run (still 0 PIE
markers project-wide, so nothing here may be cited as PIE-verified).

> **The Blender MCP bridge on 127.0.0.1:9876 is DOWN** (connection refused, and
> no `blender` process is running). Per the brief's instruction I did not skip
> the work: every script below was validated in `--background` mode instead, and
> the two that matter were **run**, not just written. Outputs and their measured
> results are in §1.3 and §2.4.

---

## 0. TL;DR

1. **The hood is not a sealed shell. It is a closed surface of genus 1 — a
   torus.** `χ = V − E + F = 6372 − 19116 + 12744 = 0`, with **0** boundary
   edges, so `g = (2 − 0 − 0)/2 = 1`. It has no free rim anywhere, and its face
   opening is a hole *through* the torus, not a boundary loop. This refines the
   premise in the brief and in `CLOTH_PREP.md` §7.1.
2. **The face is not inside it.** Corrected cross-section measurement: the face
   centre is outside the hood at all eight heights, and the three front-facing
   rays score a flat 0. The hood's front is open. (The first measurement of this
   used a **broken** counter; the number above is the re-measured one, and
   `ray_crossings_control.py` is what caught it — §1.4.)
3. **Recommendation: option B — exclude the hood from simulation and let its
   existing bone weights drive it.** The cloak is the only simulated sheet.
   Reasoning in §1.1; the alternative cuts are argued against in §1.2.
4. **The pin group is currently wrong for any cloak-only plan.** The existing
   `GN_ClothPin` is 481 vertices, **100 % on the hood crown**, dominant bone
   `head`, bbox `z 1.8712…1.8956`. It is a sliver-repair set. Re-authored on the
   cloak to the shoulder ring: **2 757 vertices, 26.69 % of the sheet**, graded
   158 distinct weights, weight-1.0 ring at `z 1.4223…1.4402`.
5. **The orphan is not a floating scrap — it is welded to the cloak at exactly
   3 vertices by index** (`v13, v764, v765`). Correcting the brief. It is
   deleted, and deleting its *faces* is the correct operation: deleting its
   *vertices* would have opened three holes in the cloak.
6. **Cloth scripts ran. 65/65 independent checks pass**, plus 7/7 on the
   geometry control. The cloth slot is now
   two objects: `GN_Cloak_Sim` (824 boundary edges, 10 free rims, **simulable**)
   and `GN_Hood_Rigid` (0 boundary edges, genus 1, **not simulable**).
7. **The physics table is complete: 24 bodies, 18 `QueryAndPhysics` / 6
   `NoCollision`, 42.00 kg, zero joint gaps.** Spans are *measured* from the
   Blender armature, not estimated. Full table in §2.
8. **No C++ commandlet is needed** — a change from
   `_staging\build\PHYSICS_REBUILD.md` §4.5. The bones UE's generator skips
   (`jaw`, `fingers_L/R`, `foot_L/R`) are *exactly* the five this table marks
   `NoCollision`, so there is nothing to add.
9. **`PHYSICS_REBUILD.md` §6.3 is refuted by the current C++** and its proposed
   `GN_Endoskeleton` config profile is therefore **not needed**. See §4.2.
10. **Plugin:** the brief's premise is right that `ChaosClothAsset` is mounted,
   but incomplete — `MeshResizing` is also unmounted, and enabling
   `ChaosClothAssetDataflowNodes` alone gives the Dataflow node library without
   the Cloth Asset editor shell. **Add `ChaosClothAssetEditorCore`**; it pulls
   the other two in. Diff in §3, **unapplied**.

---

## 1. Cloth topology

### 1.1 The measurement, and what it decides

`cloth_topology_recon.py` was run against `GN_Endo_v46_ClothPrep.blend` in a
fresh process. It shares no code with the writer, on purpose
(`CLOTH_PREP.md:349-353` records why that rule exists here).

| sheet | V | E | F | boundary | non-man | χ | genus | area m² | z range | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| **CLOAK** | 10 330 | 30 232 | 19 880 | **824** | 0 | −22 | n/a | 2.7168 | 0.127…1.440 | **has a free hem** |
| **HOOD** | 6 372 | 19 116 | 12 744 | **0** | 0 | **0** | **1** | 0.4066 | 1.474…1.896 | **closed torus, no rim** |
| **ORPHAN** | 16 | 29 | 14 | 16 | 0 | 1 | n/a | 0.00015 | 0.133…0.142 | torn corner |

Two further measurements, because "0 boundary edges" alone does not tell you
*which* closed surface it is:

* **Horizontal cross-sections with an inside/outside parity test** at
  z = 1.50…1.89, probe = the face centre `(0, 0, z)`, 8 azimuthal rays per
  height. The corrected counter (§1.4) reports:

  | z | crossings per azimuth (+X, +X+Y, +Y, −X+Y, −X, −X−Y, −Y, +X−Y) | majority |
  |---|---|---|
  | 1.50 | 4 5 4 4 4 0 0 0 | **OUTSIDE** (7/8 even) |
  | 1.56 | 4 4 3 4 4 0 0 0 | **OUTSIDE** |
  | 1.62 | 4 4 4 4 3 0 0 0 | **OUTSIDE** |
  | 1.68 | 2 3 4 4 4 0 0 0 | **OUTSIDE** |
  | 1.74 | 0 5 4 4 0 0 0 0 | **OUTSIDE** |
  | 1.80 | 0 4 4 4 0 0 0 0 | **OUTSIDE** (8/8) |
  | 1.85 | 0 4 4 3 0 0 0 0 | **OUTSIDE** |
  | 1.89 | 0 0 0 0 0 0 0 0 | **OUTSIDE** (8/8; the crown is a sliver) |

  **The face centre is outside the hood at every height, and the three
  forward-facing azimuths (−X−Y, −Y, +X−Y = the front) score a flat 0.** The
  hood does not enclose the face and its front is open. A single odd value at
  one azimuth is a grazing ray passing through a mesh vertex, not a signal —
  the control in §1.4 shows that behaviour explicitly.
* **Azimuth histograms.** The crown (top 4 mm, 212 verts) exists **only at
  azimuth 67.5°–112.5°** — i.e. at the **back** (`+Y`; the face centroid is at
  y = −0.0435, so front is `−Y`). The bottom ring spans azimuth 0°–202° plus
  337°–360°. At face height the sheet has a **~170–177° void centred at 270°**,
  which is the front.

Put together: a closed genus-1 surface, not enclosing the face, wrapping the
back and sides, open frontally. **That is a tube bent into a ring — a hood.**
Genus 1 is not a defect; it is what a hood *is*: the handle is the hole your
head goes through.

**Why that blocks simulation.** A cloth solver attaches at a **free boundary**
(`MaxDistance = 0` weight map traces the rim) or at a fully-pinned region. The
hood has **no boundary of any kind**, and the face aperture is a hole through
the torus rather than a rim, so it does not serve as one. Under gravity a closed
tube has nothing to hang from: its cross-section is a closed loop that nothing
holds open, so it cinches shut over the skull. It will not drape. This is the
concrete form of the "ballooning" risk in the brief.

### 1.2 Why option B, against option A and option C

**Option A — open the seams.** This is the textbook answer and I want to be
precise about why I am not recommending it *for this mesh*.

Topologically it works: cutting a torus along **one non-contractible loop** (a
ring around the hole) yields an annulus — a tube with two free rims, which is
exactly the hood pattern, with the face opening and the neck opening as the rims.
That is correct in principle.

The problem is locating the cut. The correct seam is where the hood's front rim
and back rim were welded together during modelling, and **after the weld that
seam leaves no trace in the mesh**: the vertices are merged, so there is no UV
discontinuity, no separate material id, and no guaranteed crease. I looked for
one and the only high-curvature structure is the 4–5-blade crown ridge — which
`GN_ClothPin` already tracks, and which is a *stylised* crown feature, not a weld
line. A cut placed by guess has two failure modes, both of them silhouette
regressions in a game whose single most important read is the face under the
hood:

* cut down the **front** → the hood no longer covers the face, or opens across it;
* cut over the **crown** → the apex splits and the hood changes silhouette.

Cutting a closed surface open along a *guessed* curve is not a low-risk change.
It is also not obviously reversible without re-modelling the hood.

**Option C — pin-heavy.** On a closed surface, "pin a lot" degenerates into
option B with a solver tick attached. A 90 %-pinned torus is a rigid object; the
remaining 10 % is a small patch of a closed surface with no free edge, so it
flaps like a flag and cannot drape. It costs the most (a full cloth proxy, a
solver substep, self-collision on a closed shell) and delivers the least.

**Option B — exclude the hood, bone-drive it.** Chosen. Grounds:

1. **It produces a correct result immediately.** The hood already rides
   `head` (3 873 verts), `clavicle.L` (1 178), `clavicle.R` (1 177) and `neck`
   (144). It follows the skull rigidly today. Nothing regresses, and the solver
   never sees a closed shell, so the cinching failure is structurally impossible
   rather than merely unlikely.
2. **The gameplay read lives in the cloak, not the hood.** The cloak is the only
   sheet with a real hem: 824 boundary edges, 10 free rims, 2.72 m², and it is
   what the player watches swing during the 12-second looping Charge
   (`GNThreat.cpp:538`, `bLooping = true`). A hood that flutters on a metal
   skull is *less* frightening, not more — the menace is the still cowl over a
   face that does not move with the body.
3. **It matches the project's own shipping rule.** `GN_chaos_cloth_spec_v43.md`
   §6: *"no runtime cloth — bake once, apply the cache, ship the static cached
   mesh."* One cloth sheet to bake instead of two closed shells to babysit.
4. **It is fully reversible.** The hood object is preserved byte-for-byte in
   geometry and weights; if a later art pass exposes a real weld seam, the cut
   becomes a small, local operation on `GN_Hood_Rigid` alone, with `GN_Cloak_Sim`
   untouched.

**What the hood loses, stated honestly:** no lag, no secondary motion, no
overshoot on the head turn. If that turns out to matter, the fix is a *bone*
solution (a spring on `head`/`neck` in the AnimBP), not a cloth solution, and it
costs nothing at simulation time.

### 1.3 The script, and that I ran it

`_staging\blender\cloth_split_for_sim.py` — dry run by default, `--commit` to
write. Stages: measure → split → re-pin → measure again → export.

```
blender --background --factory-startup --python cloth_split_for_sim.py            # measure
blender --background --factory-startup --python cloth_split_for_sim.py -- --commit # write
```

**I ran both, plus an independent verifier.**

Measured results, read back from disk by a fresh process
(`cloth_split_verify.py`, which imports nothing from the writer):

| check | result |
|---|---|
| `GN_Cloak_Sim` | V 10 330, F 19 880, **boundary 824, 10 loops**, χ −22 → **SIMULABLE** |
| `GN_Hood_Rigid` | V 6 372, F 12 744, **boundary 0**, χ 0, **genus 1** → not simulable |
| cloak ∩ hood vertices | **0** — the split is genuinely disjoint |
| cloak + hood unique verts | **16 702** = 16 715 − 13 (the orphan's own verts) |
| non-manifold edges | **0** on both |
| `GN_ClothPin` on cloak | **2 757** verts, 158 distinct weights, max 1.0, weight-1.0 ring at z 1.4223…1.4402 |
| `GN_ClothPin` on hood | 481 verts, all 1.0, **unchanged** (kept as a record; inert) |
| UV layers | 2 on both, active = `GN_Cloth_UV0_TrimChart` on both |
| skinning | armature modifier → `GN_Endo` on both, parented, 24 vertex groups each |
| armature bones | **24** |
| `GN_Cloak_Sim.obj` | v 10 330, f 19 880, 1 `o`, 1 `usemtl`, 0 `mtllib`, exactly one `s 1`, 100 % faces carry `vt`, z 0.127282…1.440151 |
| `GN_Hood_Rigid.obj` | v 6 372, f 12 744, same contract, z 1.474019…1.895648 |
| both FBX | **24/24 bone names** present |
| **total** | **65 checks, 65 PASS, 0 FAIL** |

Outputs, all under `_staging\blender\out\` (I did not write into `Art\WIP\` —
promoting these is the main thread's call):

```
out\GN_Endo_v47_ClothSplit.blend   10 081 485 B
out\GN_Cloak_Sim.obj                1 222 910 B
out\GN_Hood_Rigid.obj                 758 052 B
out\GN_Cloak_Sim.fbx               2 761 132 B
out\GN_Hood_Rigid.fbx              1 762 988 B
out\cloth_split_report.json
```

**`Art\WIP\GN_Endo_v46_ClothPrep.blend` was verified byte-identical before and
after** (10 052 830 B both times). Nothing was faked and no `.blend` was
invented — v47 is a real file produced by a real run.

### 1.4 Three bugs the runs caught, kept for the record

**The parity test was wrong, and a control caught it.** This is the most
important entry here, so it is stated plainly: the first run of
`cloth_topology_recon.py` reported `0` crossings on all eight rays for every
height. That is impossible for a point inside a closed ring, so either the probe
was outside or the counter was broken — and the two look identical in the
output. `ray_crossings_control.py` exists to tell them apart, by feeding the
*same function* polygons whose containment is known. It found **three** defects:

1. **The counter was not a ray cast at all.** `ray_crossings()` was a
   point-in-polygon half-plane test. It returned **0 unconditionally** — it
   reported the centre of a 0.10 m circle as outside, with 0 crossings.
2. **The slice was built wrong.** Intersection *points* were closed with a
   modulo walk, which invents edges that are not in the mesh whenever the slice
   is more than one arc. Replaced with per-face clipping, so the ray is cast
   against real mesh edges and nothing is ever joined.
3. **A sign error in the Cramer solve.** `u` came out as
   `(dx*ry − dy*rx)/det` instead of `(ry*dx − rx*dy)/det`, so the `0 ≤ u < 1`
   interval test was applied to `−u`, accepting `(−1, 0]`. That both invented
   crossings and dropped real ones. Isolated by a probe 5 cm clear of a circle,
   which must score 0.

The verdict in §1.1 is the **re-measured** one, taken after the fix, and the
control now exits clean. The lesson generalises the one already recorded at
`CLOTH_PREP.md:349-353`: *a self-check that shares a reference with the writer
proves nothing* — and neither does a self-check whose failure modes you have not
probed. "0 everywhere" was not a weak result, it was a **broken measurement that
looked like a strong one.**

Note also what the control does *not* assert: per-azimuth equality. An exact
tangency flips one azimuth and nothing else, which is a property of hitting a
vertex, not a defect. The counter is validated on the **majority across
azimuths**, and on a torus — the hood's actual topology — at 5 probes with the
verdict correct at all of them and stable under ±1.3° of ray perturbation.

Two more, smaller:

* **The OBJ exporter writes every *selected* object into one file.** Selecting
  both sheets and exporting twice produced two byte-identical files containing
  *both* sheets (10 330 + 6 372 = 16 702 verts, z spanning 0.127…1.896). The
  first "successful" run was silently wrong. Fixed by narrowing the selection to
  one object per call; the verifier now checks `v`/`f` against the mesh and
  would have caught it.
* **`bmesh` deform layers are unavailable in Blender 5.2**: `layers.new()`
  raises *"is a singleton, use `verify()` instead"*. The fallback to
  object-level `vertex_groups.new()/add()` is the route that actually runs. Both
  sheets report which route they took.
* **The generator emitted un-parseable Python twice**, both times from a string
  literal split across two `append` calls. `physics_table_gen.py` now `ast.parse`s
  its own output and refuses to write it if it does not compile.

### 1.5 Pin profile, and why the old one had to be replaced

| | before | after |
|---|---|---|
| pinned verts | 481 | **2 757** |
| where | hood crown, z 1.8712…1.8956 | cloak shoulder ring, weight-1.0 band at z 1.4223…1.4402 |
| dominant bone | `head` 481/481 = 100 % | shoulder (`clavicle` / `spine_03` / `pelvis` blend) |
| weights | 1.0 only (binary) | 158 distinct values, 0.1700…1.0000 |
| share of its sheet | 7.2 % of the hood | **26.69 %** of the cloak |

Profile, derived from the cloak's own measured extent (`z 0.1273…1.4402`):

* `w = 1.0` for `z ≥ 1.4102` (top 3.0 cm) — **1 248 verts**
* linear `1.0 → 0.0` over `z ∈ [1.2952, 1.4102]` (11.5 cm) — **1 509 verts**
* `w = 0` below `z = 1.2952` — **7 573 verts free** (the hem)

The measured z histogram supports it: a dense ring of **1 056 verts at z ≈ 1.44**
is the collar band, thinning downward through 192/96/96/192/873. The falloff
starts inside real geometry, not in empty air.

---

## 2. The 24-bone physics table

### 2.1 The spans are measured, not estimated

`physics_bones_measure.py` read every bone's rest head/tail from the `GN_Endo`
armature in the same units the FBX exports. This is the offline equivalent of
the runtime measurement `PHYSICS_REBUILD.md` §3.1 asks for, and it is why the
table below is not a copy of that document's 11-body one.

`FKSphylElem` is a cylinder of `Length` capped by two hemispheres of `Radius`
(`SphylElem.h:35-40`), axis bone-local **+Z**, so
**total height = Length + 2 × Radius**, `Center = (0, 0, Length/2)`, and
`Length = span − 2R + 2 × 1.5 cm` (see §2.3).

### 2.2 The table

| # | bone | parent | span cm | R cm | L cm | total cm | collision | mass | contrib. mass | generator makes it |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | `root` | — | 95.00 | — | 0 | 0 | **NoCollision** | 0.00 | no | yes (cleared by applier) |
| 1 | `pelvis` | root | 7.00 | 8.50 | 0.00 | 17.00 | **QueryAndPhysics** | 3.83 | yes | yes |
| 2 | `spine_01` | pelvis | 16.12 | 7.00 | 5.12 | 19.12 | **QueryAndPhysics** | 3.32 | yes | yes |
| 3 | `spine_02` | spine_01 | 16.12 | 7.00 | 5.12 | 19.12 | **QueryAndPhysics** | 3.32 | yes | yes |
| 4 | `spine_03` | spine_02 | 14.04 | 7.00 | 3.04 | 17.04 | **QueryAndPhysics** | 2.84 | yes | yes |
| 5 | `neck` | spine_03 | 10.05 | 6.00 | 1.05 | 13.05 | **QueryAndPhysics** | 1.53 | yes | yes |
| 6 | `head` | neck | 22.09 | 8.00 | 9.09 | 25.09 | **QueryAndPhysics** | 5.92 | yes | yes |
| 7 | `jaw` | head | 15.36 | 4.00 | 10.36 | 18.36 | **NoCollision** | 1.18 | no | **no** |
| 8 | `clavicle_L` | spine_03 | 16.25 | 3.50 | 12.25 | 19.25 | **QueryAndPhysics** | 0.97 | yes | yes |
| 9 | `upperarm_L` | clavicle_L | 30.08 | 3.20 | 26.68 | 33.08 | **QueryAndPhysics** | 1.48 | yes | yes |
| 10 | `forearm_L` | upperarm_L | 28.11 | 2.80 | 25.51 | 31.11 | **QueryAndPhysics** | 1.07 | yes | yes |
| 11 | `hand_L` | forearm_L | 12.06 | 2.60 | 9.86 | 15.06 | **QueryAndPhysics** | 0.42 | yes | yes |
| 12 | `fingers_L` | hand_L | 13.07 | 2.00 | 12.07 | 16.07 | **NoCollision** | 0.28 | no | **no** |
| 13 | `thigh_L` | pelvis | 41.02 | 3.80 | 36.42 | 44.02 | **QueryAndPhysics** | 2.81 | yes | yes |
| 14 | `shin_L` | thigh_L | 42.01 | 3.20 | 38.61 | 45.01 | **QueryAndPhysics** | 2.06 | yes | yes |
| 15 | `foot_L` | shin_L | 21.39 | 3.00 | 18.39 | 24.39 | **NoCollision** | 0.94 | no | **no** |
| 16 | `thigh_R` | pelvis | 41.02 | 3.80 | 36.42 | 44.02 | **QueryAndPhysics** | 2.81 | yes | yes |
| 17 | `shin_R` | thigh_R | 42.01 | 3.20 | 38.61 | 45.01 | **QueryAndPhysics** | 2.06 | yes | yes |
| 18 | `foot_R` | shin_R | 21.39 | 3.00 | 18.39 | 24.39 | **NoCollision** | 0.94 | no | **no** |
| 19 | `clavicle_R` | spine_03 | 16.25 | 3.50 | 12.25 | 19.25 | **QueryAndPhysics** | 0.97 | yes | yes |
| 20 | `upperarm_R` | clavicle_R | 30.08 | 3.20 | 26.68 | 33.08 | **QueryAndPhysics** | 1.48 | yes | yes |
| 21 | `forearm_R` | upperarm_R | 28.11 | 2.80 | 25.51 | 31.11 | **QueryAndPhysics** | 1.07 | yes | yes |
| 22 | `hand_R` | forearm_R | 12.06 | 2.60 | 9.86 | 15.06 | **QueryAndPhysics** | 0.42 | yes | yes |
| 23 | `fingers_R` | hand_R | 13.07 | 2.00 | 12.07 | 16.07 | **NoCollision** | 0.28 | no | **no** |

**24 bodies · 18 QueryAndPhysics · 6 NoCollision · 41.998 kg** (target 42.0,
a thin steel frame + hood + heavy wool cloak). Per-row mass is derived from
capsule volume at fixed density and then normalised, so the column is
self-consistent rather than hand-picked.

Full per-row rationale, and the machine-readable table, are generated into
`_staging\blender\out\physics_table_24.md` and `.json` by
`physics_table_gen.py`. Do not hand-edit those; re-run the generator.

### 2.3 The gameplay reasoning, bone by bone

**`QueryAndPhysics` (18) — the player must not pass through these.**

* `upperarm` / `forearm` — the entire point of the rebuild. `GNThreat.cpp:162`
  sets `ECC_Pawn = ECR_Block` on the mesh, and the Charge extends these limbs
  toward the player. R 3.2 → Ø 6.4 cm is **0.95×** the anthropometric upper arm
  for a 177 cm frame (0.111 H = 19.6 cm girth → Ø 6.3 cm), so the rods are as
  thin as the metal they represent. `forearm` at R 2.8 is the limb that actually
  arrives first.
* `thigh` / `shin` — the legs are the easiest collision read in PIE precisely
  because Grandpa's R44 movement capsule (`GNThreat.cpp:44`) does not reach them
  laterally. 83.0 cm of measured bone, hip to ankle.
* `pelvis` — hips are the widest part of the trunk and the first thing the
  player walks into.
* `spine_01/02/03` + `neck` — the trunk. Also what the **cloak rests on**:
  `PHYSICS_REBUILD.md:62` records that with only a pelvis and a `spine_03`
  body, the collar at ~1.44 m had nothing to sit on and collapsed inward. A
  three-segment trunk plus a neck fixes that structurally.
* `clavicle_L/R` — kept specifically for the **cloth**. They are the shoulders
  the collar drapes over, and they are the reason the cloak has a plausible
  attachment rather than a collar floating in air.
* `head` — the silhouette. R 8.0 → Ø 16.0 cm deliberately as wide as the
  neck+spine cluster: a head wider than its own ribcage is the Stitchwraith
  read. This is the dimension most likely to be argued with, and it is argued
  with in `PHYSICS_REBUILD.md:110` too.
* `hand` — the grab happens here; the smallest body that still reads as a hand
  to a player walking into it.

**`NoCollision` (6) — these must not fight the animation or the level.**

* `root` — the rest bone spans z 0.00→0.95 m. It is a **scene offset, not a
  limb**, and it has no geometry. A capsule here would be a phantom 95 cm
  cylinder running up the inside of the body. This is the one NoCollision row
  the generator *will* create (its subtree is 591.8 cm), so the applier must
  explicitly clear it — it does.
* `jaw` — sits entirely inside the `head` capsule. A shape there adds a
  self-collision pair against `head` that can only fight the "тс-с-с" whisper
  articulation, and it would develop a phantom chin in any ragdoll. No mass, no
  shape.
* `fingers_L/R` — 13 cm rods at the tips of a Charge are the classic *"AI snags
  on a railing"* failure. The `hand` capsule already blocks the player, so they
  buy **zero** gameplay benefit while costing narrowphase on the most
  AI-active actor in the level.
* `foot_L/R` — an 18.4 cm rod sitting at z 0.03…0.21 m is exactly where every
  floor seam and grate in a rainy park lives, and the R44/H96 movement capsule
  already owns the floor (`GNThreat.cpp:119-129`). Blocking `WorldStatic` from a
  foot would re-introduce precisely the snagging that the narrowed channel
  table exists to prevent.

**Self-collision does not fight the animation, by construction.** Every
chain joint overlaps — measured, not assumed: **+6.0 cm** at all thirteen
non-branching joints and **+13.0 cm** at the pelvis ball — so there are no gaps
for a limb to slip through. The overlaps *would* be a problem if the skeleton
collided with itself, but `GNThreat.cpp:167` sets `ECC_PhysicsBody = ECR_Ignore`
on the mesh, so the animated skeleton never self-collides. The overlap is free.

**Why `JOINT_OVERLAP = 1.5 cm` exists.** Without it, `Length = span − 2R` drives
`spine_03` to **L 0.04 cm** and `neck` to **L 0.00 cm** — bare spheres, which is
a clamp artefact rather than a design. With it, `spine_03` is L 3.04 and `neck`
is L 1.05. `pelvis` still comes out a sphere (L 0) and that one **is** the
design: a 7 cm bone carrying a 17 cm-diameter hip ball.

### 2.4 Applying it — and why no C++ is needed

`_staging\blender\apply_physics_table_ue.py` (generated; verified to parse).
Run via `Tools ▸ Execute Python Script` with `PythonScriptPlugin` mounted.

**What it can and cannot do**, per `PHYSICS_REBUILD.md:213-224`:

| operation | from Python | evidence |
|---|---|---|
| regenerate the asset in place | **YES** | `SkeletalMeshEditorSubsystem.h:317-325` is `BlueprintCallable` and non-modal |
| write `AggGeom` / `FKSphylElem` | **YES** | `BodySetup.h:158`, `AggregateGeom.h:30-34`, `SphylElem.h:27-40` |
| set per-shape `bContributeToMass` | **YES** | `ShapeElem.h:157-158` `UPROPERTY(EditAnywhere)` |
| set per-shape / per-body `CollisionEnabled` | **YES** | `ShapeElem.h:162-163`, `BodyInstance.h:391-392`, both `EditAnywhere` |
| set `BoneName` | **NO** | `BodySetupCore.h:26-27` is `VisibleAnywhere` → `CPF_EditConst`; `PropertyAccessUtil.h:101,104` refuses it on both write paths. The applier only **reads** it. |
| add a body for a bone the generator skipped | **NO** — **and not needed here** | see below |

**Why the C++ escape hatch is unnecessary.** UE's generator runs with
`MinBoneSize = 20 cm` on the *subtree* length (`bIncludeChildBones = true`,
`PhysicsAssetUtils.h:44-63`). Resolving that by memoised recursion over the
measured skeleton:

* bones the generator **will not** produce: **5** — `jaw`, `fingers_L`,
  `fingers_R`, `foot_L`, `foot_R`;
* of those, bones this table wants `QueryAndPhysics` anyway: **NONE**.

The bones the generator skips are *exactly* the bones the design gives no
collision. So `PHYSICS_REBUILD.md:232-236`'s `UGNPhysicsFixCommandlet` has
nothing to do. The applier is pure Python and needs no rebuild.

**Correction to a citation in the process:** `PHYSICS_REBUILD.md:164` gives the
path of `ShapeElem.h` as `PhysicsCore\Public\`. The real path is
`Runtime\Engine\Classes\PhysicsEngine\ShapeElem.h`. The line numbers (157-158)
are right.

### 2.5 Stature — a fourth figure, measured

| source | figure | claimed as measured? |
|---|---|---|
| `Research\aaa_detail_execution_plan.md:9` | 189 cm | yes |
| `Research\DOCS_TRUTH_AUDIT.md` §G6 | 190 cm | no |
| `AGENTS.md` §3.2, `GDD.md` | 182 cm | no |
| **this pass, `physics_bones_measure.py`** | **177 cm skeleton / 186.6 cm silhouette** | **measured from bone rest positions** |

The skeleton runs from `foot_L` tail at z = 0.03 m to `head` tail at z = 1.80 m
= **1.77 m**. The hood crown reaches z = 1.8956, so the silhouette floor-to-crown
is **1.8656 m ≈ 186.6 cm** — closest to the documented 189 cm, but not equal to
it. **Every radius in §2.2 was checked against 177 cm, not 189 cm.** Any earlier
radius derived from 189 cm is about 6 % too small for this skeleton; I have not
re-derived the ones I did not need to.

Also measured, and contradicting `AGENTS.md` §3.2: the arm chain is
**0.966 m** shoulder-to-fingertip (clavicle 0.1625 + upperarm 0.3008 + forearm
0.2811 + hand 0.1206 + fingers 0.1007), not the documented 0.80 m.

---

## 3. `.uproject` — the exact edit, UNAPPLIED

I do not own `NightWithGrandpa.uproject`, so **nothing below has been applied.**
It needs an editor restart to take effect and is queued for the next restart
window.

### 3.1 What is actually mounted

Measured from the live boot log `Saved\Logs\NightWithGrandpa.log`
(28.09.2026 09:37, 308 plugins):

| plugin | mounted | note |
|---|---|---|
| `ChaosClothAsset` | **YES** | the brief's claim, confirmed. Not in the `.uproject`; arrives transitively (its `.uplugin` has `EnabledByDefault: false`, and `MovieRenderPipeline` — which *is* mounted — names it as a dependency) |
| `ChaosCloth` | YES | `ChaosClothAsset` dependency |
| `Dataflow` | YES | ditto |
| `GeometryProcessing` | YES | |
| `ChaosCaching` | YES | |
| `PythonScriptPlugin` | YES | the brief's claim, confirmed |
| **`ChaosClothAssetDataflowNodes`** | **NO** | the brief's claim, confirmed |
| **`MeshResizing`** | **NO** | **not in the brief, and it is a hard dependency of the node plugin** |
| `ChaosClothAssetEditorCore` | NO | holds the `ChaosClothAssetEditor` module — the actual editor shell |
| `ChaosClothAssetUsdDataflowNodes` | NO | would additionally require `USDImporter` (also unmounted) |
| `ChaosClothAssetToolset` | NO | `EnabledByDefault: false` and **absent from `AllToolsets`**' dependency list, so it is not pulled in despite the project enabling `AllToolsets` |

Two corrections to the brief's premise, both from the engine's own `.uplugin`
files:

1. **`MeshResizing` is also missing.** `ChaosClothAssetDataflowNodes.uplugin`
   lists it with `"Enabled": true`. Enabling the node plugin *does* pull it in
   transitively — the graph resolver does that — but the brief's "the only
   genuinely missing plugin" is incomplete.
2. **The node plugin is not sufficient on its own.** It is a Dataflow *node
   library*. The Cloth Asset editor you actually open lives in
   `ChaosClothAssetEditorCore` (module `ChaosClothAssetEditor`), which is not a
   dependency of the node plugin — it is the other way round.

Note also that all four candidates omit `EnabledByDefault` entirely (⇒
`EPluginEnabledByDefault::Unspecified`, `PluginDescriptor.h:28-31,124`), and the
boot log confirms Unspecified does **not** mean enabled: `MeshModelingToolsetExp`
and `BaseCharacterFXEditor` are equally unspecified, and one of them *is*
mounted (via `ChaosClothAssetEditorCore`'s absence being the only reason) while
`ChaosClothAssetDataflowNodes` is not. Explicit enablement is required.

### 3.2 RECOMMENDED diff — one entry, pulls in the other two

`NightWithGrandpa.uproject`, lines 76-77, tabs shown as `→`:

```diff
--- a/NightWithGrandpa.uproject
+++ b/NightWithGrandpa.uproject
@@ -74,6 +74,12 @@
 				"Win64",
 				"Linux"
 			]
-		}
+		},
+		{
+→→→"Name": "ChaosClothAssetEditorCore",
+→→→"Enabled": true
+		}
 	],
 	"TargetPlatforms": [
```

Dependencies it brings in, and their current state — **7 of 9 already
mounted**, the 2 it adds are the 2 that are missing:

| dependency | mounted now |
|---|---|
| `GeometryProcessing` | yes |
| `ChaosCaching` | yes |
| `ChaosClothAsset` | yes |
| `ChaosCloth` | yes |
| `MeshModelingToolsetExp` | yes |
| `BaseCharacterFXEditor` | yes |
| `Dataflow` | yes |
| **`ChaosClothAssetDataflowNodes`** | **no → becomes yes** |
| **`MeshResizing`** | **no → becomes yes** |

`EditorOnly` needs no `SupportedTargetPlatforms` (its module already carries
`TargetAllowList: ["Editor"]`). No `USDImporter`, so this does not drag in the
USD path.

### 3.3 The literal diff the brief asked for, as an alternative

If the node plugin alone is wanted, this is the smaller edit — but the editor
shell will still not open, so §1's plan cannot be executed in the UI:

```diff
@@ -74,6 +74,12 @@
 				"Win64",
 				"Linux"
 			]
-		}
+		},
+		{
+→→→"Name": "ChaosClothAssetDataflowNodes",
+→→→"Enabled": true
+		}
 	],
 	"TargetPlatforms": [
```

This also transitively mounts `MeshResizing`.

### 3.4 Ordering and the restart

`Plugins` is not strictly alphabetical today (`ModelContextProtocol`,
`AllToolsets`, `NVDECElectra`, …), so placement is cosmetic — the plugin browser
normalises the list on its next edit. **Both diffs require a full editor
restart**; a plugin enabled mid-session is not mounted. Since the physics
applier (§2.4) also wants a restart, they belong in the same window:

> kill editor → apply the `.uproject` diff → start editor → run
> `apply_physics_table_ue.py` → **close and reopen again** (because
> `UPhysicsAsset::PostLoad` rebuilds `BodySetupIndexMap`, per
> `PHYSICS_REBUILD.md:382`) → then judge in PIE.

**Do not** edit `.uproject` while the editor is open: it rewrites the file on
save and the two will race.

---

## 4. Mask / material note

Nothing was created — this is what is needed, and what is missing.

### 4.1 The cloth mesh needs Masked + Two Sided

`Research\chaos_cloth_setup_spec_2026-09-27.md` §0 item 9 records that
`GN_Cloth` is currently `BLEND_Opaque` and must become `BLEND_Masked` +
`Two Sided` before cloth works.

**Sequencing warning, and it is a real trap:** setting `BLEND_Masked` without an
**Opacity Mask** texture wired into the material makes UE fall back and warn,
and the surface renders wrong. So the order is:

1. Author the Opacity Mask texture first — or, to unblock the physics work
   immediately, drop a 4×4 pure-white texture in and set
   `OpacityMask.Connect(MaskedOpacity, "R")`. A constant-1 mask is *correct*
   here: the hem tatter is **real geometry**, not alpha (101 hem faces were
   deleted in Blender, per `MATERIAL_SPEC.md:718`), so there is nothing to cut.
2. Then set `Blend Mode = Masked`, `Two Sided = true`,
   `Opacity Mask Clip Value = 0.3333` (UE default; a hard alpha clip is what
   keeps cloth cheap).
3. Only then author the actual fray. `chaos_cloth_setup_spec` §0 item 8 and
   `MATERIAL_SPEC.md` §4.5 already specify this as a masked-alpha **rim** mask,
   not a hem cut — a cut would double-apply work the geometry already did.

For `GN_Hood_Rigid`, `Two Sided` is mandatory (it is a closed shell; with
one-sided shading its back faces would be invisible from inside). Masked is
*not* required there, since it is not simulated.

### 4.2 The hood interior must be dark, or the whisper reveal dies

This is the part that is genuinely missing, and it is a **shading** problem, not
a texture problem. With `Two Sided` enabled and a normal lit material, the inside
of the cowl is lit exactly as brightly as the outside — the pale wet face under
the hood reads as *unshadowed*, and the "тс-с-с" jaw reveal stops reading as a
face inside a dark hood. The mouth open in blackness is the whole image.

Cheapest correct fix, no new texture, no new mesh:

- `TwoSidedSign` → `if < 0` branch, `Lerp` the base colour to **near-black**
  (≈ `(0.008, 0.008, 0.010)` linear — not pure black, so the interior still has
  a faint form instead of a hole).
- Keep roughness high on the interior so it does not catch a specular
  highlight from a light that should never reach inside a cowl.
- Do **not** let the hood's shadow fully kill the face. Either exclude the hood
  from casting onto the face (a per-light `Light Function` or a shadow-group
  exception) or give the face material a small emissive floor. In a scene this
  dark this is the difference between "face in a hood" and "face deleted".
- Leave the **face's** specular alone — the wet shine on the cheeks and brow is
  what sells it, and it is the only highlight the player will see up close.

### 4.3 Two-sided is also a cloth-sim setting, not only a material one

`Two Sided` on the *material* and the cloth asset's own thickness are separate.
For the cloak, `GN_chaos_cloth_spec_v43.md` §4 proposes `Cloth thickness 0.3 cm`
and self-collision `Distance 0.6 cm`. Keep those; the cloak is a single layer
and self-collision is what stops the hem folding through itself on the Charge.

---

## 5. Findings in files I do not own — report only, no edits

### 5.1 `PHYSICS_REBUILD.md` §6.3 is refuted by the current C++

`PHYSICS_REBUILD.md:404-458` concludes:

> *"even with 11 perfect bodies, Grandpa's mesh will not block the player"*

and proposes a new `GN_Endoskeleton` collision profile in
`Config\DefaultEngine.ini` (`:446-456`) plus a `BP_Threat` preset change.

Its premise is that `ACharacter` puts the mesh on the **`CharacterMesh`** profile,
which is `QueryOnly` and ignores `Pawn` (`Character.cpp:130-132`,
`BaseEngine.ini:3112`). **That is no longer the whole story.**
`GNThreat.cpp:110` overrides the profile to **`PhysicsActor`**
(`QueryAndPhysics`, `ObjectTypeName = "PhysicsBody"`, blocks everything,
`BaseEngine.ini:3113`), `:162` sets `Pawn = ECR_Block` explicitly, and `:206`
re-applies the whole table in `BeginPlay` precisely because the constructor's
write is clobbered by `ApplyDeferredCollisionProfileName`. `GNThreat.cpp:317`
then sets the *movement capsule* to ignore `Pawn` — which only makes sense if
the **mesh** is the thing intended to block the player.

So the C++ already provides the mechanism, and the 2-body asset was the only
thing missing. **The `GN_Endoskeleton` profile is not needed, and the extra
editor restart it implies is not needed.** (I did not touch
`DefaultEngine.ini` regardless — I do not own it.)

§6.3's *other* point still stands and is orthogonal: writing
`DefaultInstance.CollisionProfileName` from Python does not make per-channel
responses reach the runtime, because resolution happens on the **component's**
instance. The applier therefore does not attempt it, and does not need to.

### 5.2 A comment in `GNThreat.cpp` will go stale after the rebuild

`GNThreat.cpp:140-146` justifies `PhysicsBody = ECR_Ignore` with:

> *"the rebuild's own body table has consecutive capsules overlapping by ~10 cm
> at the knee and ~11 cm at the hip (PHYSICS_REBUILD.md 3.3)"*

This table's measured overlaps are **+6.0 cm at every chain joint** and
**+13.0 cm at the pelvis**. The *conclusion* is unaffected (the overlaps are
harmless precisely because that line sets Ignore), but the numbers in the
comment will be wrong. I did not edit it. If the main thread wants the comment
kept truthful, that is a one-line edit at `GNThreat.cpp:141-143`.

### 5.3 Still `UNVERIFIED`, and it is explicitly labelled in the source

`GNThreat.cpp:148-156` says it is unknown whether Chaos Cloth consults the
component's channel table at all. **That remains unknown and this pass does not
resolve it** — cloth's internal collision against a PhysicsAsset is a geometry
test, not a channel query, so the reasoning in that comment is not sufficient to
answer it either way. Settling it needs the bake plus a PIE run
(`PHYSICS_REBUILD.md` §7 V3), which needs the editor.

---

## 6. What I could NOT verify without the editor

Stated plainly, because none of it may be cited as done.

| # | item | why it needs the editor | how to settle it |
|---|---|---|---|
| 1 | **The cloak actually simulating.** Every cloth claim here is about *topology* and *authoring*, not about solver output. Whether the hem drapes, settles, or jitters is unmeasured. | needs a cloth asset + a bake | build the cloth asset on `GN_Cloak_Sim`, bake, `stat ChaosClothAsset` |
| 2 | **That the hood would indeed cinch if simulated.** The *diagnosis* (no free boundary ⇒ nothing to hang from) is solid; the *symptom* is predicted, not observed. | needs a sim | build a throwaway cloth asset on `GN_Hood_Rigid`, bake, watch |
| 3 | **The physics table applied.** 24 rows are derived and internally consistent, but **no `.uasset` was written** — the applier has never been executed. | needs the editor | run `apply_physics_table_ue.py`, then check body count = 24 |
| 4 | **Whether UE's generator makes the bodies I predicted.** The subtree analysis is my arithmetic over measured bone lengths; UE uses `CalcBoneInfoLength` over the real 271 k-vertex mesh (`PhysicsAssetUtils.cpp:325-353`). Vertex density could push a borderline bone over 20 cm. | needs the editor | the applier logs the generated list and warns on any `QueryAndPhysics` row it cannot find |
| 5 | **The player actually being blocked by the arms.** Never PIE'd, project-wide. | needs PIE | `PHYSICS_REBUILD.md` §7 V2 steps 3-6 |
| 6 | **UE import scale of the new OBJ/FBX.** The exports carry Blender units (1 unit = 1 m); the OBJ third coordinate spans 0.127…1.440 as expected, and the FBX used byte-identical export settings to the shipped body export — but **the importer was not run.** | needs the editor | import, then compare the mesh bounds against the existing `GN_Grandpa` |
| 7 | **The Python enum spellings in the applier** (`unreal.CollisionEnabled.QUERY_AND_PHYSICS`, `unreal.CollisionTraceFlag.USE_SIMPLE_AS_COMPLEX`, `agg_geom.sphyl_elems`). No `unreal.py` stub exists in this engine install, so these are standard-convention spellings, **not** verified from disk. The applier's header prints the one-liner to confirm them. | needs the editor | run the two `dir()` lines in its header |
| 8 | **Whether `ChaosClothAssetEditorCore` actually opens the Cloth Asset editor on 5.8.3.** The dependency graph is read from the `.uplugin` files and the current mount list, which is solid; whether the editor UI is complete is a runtime question. | needs the editor + restart | after the §3.2 diff, check the plugin is mounted and the editor opens |
| 9 | **The material work in §4.** Nothing was authored or rendered. | needs the editor | author, then look |
| 10 | **Whether `GN_Cloak_Sim` re-imports into the existing `GN_Grandpa` without breaking the 24-bone contract.** The FBX carries all 24 bone names, but `GN_chaos_cloth_spec_v43.md` §7 records that a re-import invalidates painted cloth weights and the pin group. The pin group here is **generated**, not painted, so it can be regenerated — but the sequencing warning still stands. | needs the editor | import into a scratch path first, diff the bone list |

---

## 7. Reproduction

```powershell
$B = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
$S = 'E:\GNight\_staging\blender'

# --- cloth ---------------------------------------------------------------
& $B --background --factory-startup --python "$S\cloth_topology_recon.py"      # measure, writes nothing
& $B --background --factory-startup --python "$S\ray_crossings_control.py"     # CONTROL for the above
& $B --background --factory-startup --python "$S\cloth_split_for_sim.py"       # dry run
& $B --background --factory-startup --python "$S\cloth_split_for_sim.py" -- --commit
& $B --background --factory-startup --python "$S\cloth_split_verify.py"        # 65 checks, fresh process
& $B --background --factory-startup --python "$S\orphan_overlap.py"            # why 16702, not 16699

# --- physics -------------------------------------------------------------
& $B --background --factory-startup --python "$S\physics_bones_measure.py"     # measured spans
python "$S\physics_table_gen.py"                                               # table + applier
```

Files I created, all inside `_staging\blender\`:

| file | role |
|---|---|
| `cloth_topology_recon.py` | measures the 3 sheets, genus, cross-sections, seam structure. Writes nothing. |
| `ray_crossings_control.py` | **the control for the above.** Feeds its crossing counter polygons of known containment, including a torus. Caught 3 defects; 7/7 pass. |
| `cloth_split_for_sim.py` | the geometry change: split, drop the orphan, re-pin, export |
| `cloth_split_verify.py` | independent re-measure, shares no code with the writer |
| `orphan_overlap.py` | measures the orphan's 3 shared vertices |
| `physics_bones_measure.py` | measured 24-bone rest transforms + stature |
| `physics_table_gen.py` | derives the 24-body table; generates the applier and self-checks that it parses |
| `apply_physics_table_ue.py` | **generated** — run inside the editor |
| `out\*` | all generated artefacts |

Untouched and verified byte-identical: `Art\WIP\GN_Endo_v46_ClothPrep.blend`
(10 052 830 B), `Art\WIP\GN_Endo_v45_ClothFixed.blend`, `GNThreat.*`, every
`.uasset`, every level, `Config\DefaultEngine.ini`, `NightWithGrandpa.uproject`.
