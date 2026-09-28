# HOOD_FIX — GN_Endo hood apex: measurement, diagnosis, repair

**Date:** 2026-09-27 · **Mode:** headless Blender only (`--background`). No GUI, no UE, no MCP:8000, no build.
**Script:** `E:\GNight\_staging\blender\fix_hood_apex.py` (single file, stages `recon | probe | fix | verify`)

---

## 0. HEADLINE — THE BRIEF'S PREMISE IS REFUTED BY MEASUREMENT

> The brief states the hood has "TWO peaks with an open V-gap down the centre line — a cone-apex
> singularity with a **free boundary**", and that the sim "cannot be trusted until it is closed".

**There is no free boundary and no hole at the apex.** The cloth surface is closed and manifold
everywhere above the cloak hem. Six independent lines of evidence:

| # | Test | Result |
|---|---|---|
| 1 | Cloth-region boundary edges with z > 0.28 m | **0** (all 840 cloth boundary edges are at the hem, z 0.127–0.279) |
| 2 | Cloth non-manifold edges | **0** |
| 3 | Edge→face count at both apex peaks (idx 9904, 20141) | **exactly 2 faces on every edge** of both — interior vertices, not rims |
| 4 | Cloth faces containing both peaks / spanning x=0 above z=1.85 | **0 / 0** — no single face bridges the 39 mm, and no face crosses the centre line up there |
| 5 | **Parity ray test**, 625 camera rays through the apex, counting cloth crossings | `0 hits = 286`, `even = 339`, **`odd = 0`** — every ray that touches the cloth crosses it an even number of times = closed shell |
| 6 | Renders from 35° above and from behind | notch is a **continuous, closed, smooth valley**; no see-through anywhere |

The prior agent's *visual* read of `v44_shot5_material_pass.png` was correct — there **is** a
see-through V. Their *topological* label ("free boundary") was wrong. The V is a **silhouette
valley between two knife-edge front-rim tips**, and the see-through is real line of sight that
passes **over the hood's descending rear slope** and out of the silhouette. It is not a hole.

**I therefore did not fill, bridge or "close" the V.** Doing so would have altered the hood's
intended silhouette, which the brief explicitly forbids. I fixed the defects that are real.

---

## 1. ENVIRONMENT

- **Blender:** `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe` — **this is the one that worked** (first probe in the list, `Get-ChildItem 'C:\Program Files\Blender Foundation' -Recurse -Filter blender.exe`). Version **5.2.1 LTS**. `Get-Command blender` returned nothing (not on PATH). The `blendai_autostart.py` MCP bridge was **not** used.
- **.blend inventory:** **43** `.blend` files under `E:\GNight\Art` (all in `WIP`, none elsewhere).
  `GN_Endo_v44.blend` **is the newest** — 1 243 260 B, mtime **2026-09-26 01:04:10**; runner-up v43 = 25.09 23:41. Confirmed.
  `Art\GN_Grandpa.blend` **does not exist** (`Test-Path` → False), as the prior audit stated.

## 2. SCENE CENSUS (step 1)

- **Armature:** `GN_Endo` — **24 bones**, 24 pose bones:
  `root, pelvis, spine_01, spine_02, spine_03, neck, head, jaw, clavicle.L, upperarm.L, forearm.L, hand.L, fingers.L, clavicle.R, upperarm.R, forearm.R, hand.R, fingers.R, thigh.L, shin.L, foot.L, thigh.R, shin.R, foot.R`
- **One joined mesh** `GN_Grandpa` (parented to `GN_Endo`): **v=25 999, e=66 913, f=40 977**. So "the hood mesh" does not exist as a separate object — the cloth region is identified by **material slot**, which is exact.
- **Cloth-relevant vertex groups:** 23 groups = one per bone except `root`. `head` = 5 723, `jaw` = 1 739 (the mouth-line gradient the mask uses), `pelvis` = 6 092. `head`+`jaw` are on the hood/mask; the cloak rides `pelvis`.
- **Modifier:** `GN_Armature` (ARMATURE). **Materials:** `GN_Face`, `GN_Metal`, `GN_Cloth`.

| slot | material | faces | verts | faces w/ full UV | z range |
|---|---|---|---|---|---|
| 0 | `GN_Face` | 863 | 1 774 | 863 | 1.5145 … 1.7382 |
| 1 | `GN_Metal` | 7 452 | 7 498 | 7 452 | −0.0249 … 1.7455 |
| 2 | `GN_Cloth` | 32 662 | 16 727 | **0** | 0.1273 … 1.8956 |

⚠ **Pre-existing export-contract breach found:** the cloth — 32 662 faces, 80 % of the mesh — had
**zero UVs**. The measured contract cannot be met without generating them. Fixed in §5.

## 3. APEX MEASUREMENT (step 2) — measured, not guessed

Cloth z-max = **1.895648 m** = scene z-max.

| | vertex | coordinate (m) |
|---|---|---|
| peak −X | 9904 | (−0.021332, 0.056973, **1.895648**) |
| peak +X | 20141 | (+0.016655, 0.048042, **1.895608**) |

- **Peak-to-peak distance = 0.039023 m (39.02 mm)**; dx = −0.037987, dy = +0.008930, **dz = +0.000040 m (0.04 mm)**
- Both peaks at `head = 1.0000` weight
- Closest vertex pair inside the 20 mm apex cap: **0.000076 m**

**Height profile across the notch** (max cloth z per x-slice, ±1.3 mm bin):

| x (m) | −0.0250 | −0.0225 | −0.0100 | **0.0000** | +0.0100 | +0.0175 | +0.0200 |
|---|---|---|---|---|---|---|---|
| z-max | 1.8809 | **1.8956** | 1.8899 | **1.8874** | 1.8932 | **1.8956** | 1.8812 |
| depth below apex | 14.7 mm | 0.0 | 5.7 | **8.26 mm** | 2.4 | 0.04 | 14.4 mm |

So: two thin blades peaking 39.02 mm apart at the same height, with an **8.26 mm deep, 39 mm wide
valley** between them, and a 14 mm near-vertical drop outside each blade. Both tips agree in Z to
**40 microns** — that is a seam, not a design intent.

## 4. TOPOLOGY DIAGNOSIS (step 2/4)

The two tips are stitched together not by a rim but by a handful of **pathologically thin sliver
triangles** that dive ~20 mm to the dome. Measured examples:

```
f10118  20236(-0.0295,0.0410,1.8753)  20237(-0.0210,0.0555,1.8956)  20234(0.0304,0.0431,1.8755)
        ^ a 60 mm-wide triangle whose other two verts are 3 mm apart
f10117  20234(0.0304,0.0431,1.8755)  25006(-0.0211,0.0561,1.8956)  20232(0.0313,0.0456,1.8759)
        ^ left tip dragged 50 mm across to the right side
```

**This is the real cloth-solver blocker** — not a hole, but degenerate metric quality:

| apex neighbourhood (cloth faces above z=1.84) | before | after |
|---|---|---|
| edges | 5 430 | 5 358 |
| **min edge** | **0.00007648** | **0.00011307** |
| p01 edge | 0.00011704 | 0.00015305 |
| median edge | 0.00215044 | 0.00215091 |
| max edge | 0.03011638 | 0.03011638 |
| **edges < 0.10 mm** | **38** | **0** |
| edges < 0.15 mm | 88 | 44 |
| edges < 0.20 mm | 292 | — |
| edges < 0.30 mm | 580 | — |
| edges < 0.50 mm | 830 | — |
| edges < 1.00 mm | 1 156 | — |

A 60 mm edge sitting beside a 0.08 mm edge is a **750:1 stiffness ratio** in the same neighbourhood.
Chaos Cloth builds bending constraints from exactly these lengths; that is what diverges.

Also measured: **0 self-loop edges**; **840** cloth faces with a 1-face edge, of which **560** have a
free edge shorter than 2 cm (hem sliver flaps).

## 5. WHAT WAS CHANGED (step 3) — two edits, both non-silhouette

**FIX 1 — weld near-coincident apex vertices.**
`bmesh.ops.remove_doubles(dist=0.0001)` restricted to the **963 cloth vertices with z > 1.84 m**.
This is the prescribed "merge by distance" remedy for a doubled apex, applied at the only threshold
that touches true doubles and nothing else.

- bmesh **v 25 999 → 25 987 (−12)**, e 66 913 → 66 877 (−36), **f 40 977 → 40 953 (−24 degenerate slivers removed)**
- **All 38 sub-0.1 mm edges eliminated** (verified from disk in a fresh Blender process)
- Weights preserved via bmesh deform layers: `head` 5 723 → **5 711** (the 12 duplicates folded into their surviving targets), `jaw` **1 739 → 1 739**, `pelvis` **6 092 → 6 092**, **23 groups before and after**

**FIX 2 — generate the missing cloth UVs.** The cloth had none, so `vt` on 100 % of faces was
arithmetically impossible. `uv.smart_project` was attempted first and **silently no-opped** in
background mode (coverage unchanged at 8 315/40 953), so the analytic cylindrical projection was used
on cloth loops only: `u = atan2(x,y)/2π + 0.5`, `v = (z−z_min)/(z_max−z_min)`.

⚠ **A real bug I hit and fixed, worth recording:** the first implementation ran
`mode_set(EDIT) → smart_project → mode_set(OBJECT)`. The mode round-trip **invalidates the Python
`UVData` reference**, so the fallback wrote 100 % of its UVs into a detached block — and the
self-check, reading that same stale reference, cheerfully "confirmed" the write. The export then
carried only 2 924 `vt` (the original face/metal set). Rewritten to never enter edit mode and to
re-fetch `mesh`/`uv` from `object.data` after every operation; the final check is a fresh read, and
the OBJ is re-parsed from disk in a separate process. Lesson: **a UV self-check that shares a
reference with the writer proves nothing.**

**Explicitly NOT changed:** the V-valley (intended silhouette), the hem's 840 boundary edges (an open
cloak hem is *correct* for a cloth solver — free edges are what cloth wants), the face mask's
94-vertex boundary loop (a mask is meant to be an open shell), the 24 bones, the 3 materials.

## 6. BOUNDING BOX — before / after (all deltas measured)

| axis | before (m) | after (m) | delta |
|---|---|---|---|
| x min | −0.343508 | −0.343508 | **+0.000000 mm** |
| x max | +0.368992 | +0.368992 | **+0.000000 mm** |
| y min | −0.263645 | −0.263645 | **+0.000000 mm** |
| y max | +0.252996 | +0.252996 | **+0.000000 mm** |
| z min | −0.024894 | −0.024894 | **+0.000000 mm** |
| z max (apex) | 1.895648 | 1.895648 | **+0.000000 mm** (budget was 10 mm) |

Counts: v 25 999 → **25 987**, e 66 913 → **66 877**, f 40 977 → **40 953**.

## 7. BOUNDARY-LOOP CENSUS (step 4) — per material slot

| slot | material | boundary edges | non-manifold | loops |
|---|---|---|---|---|
| 0 | `GN_Face` | 94 | 0 | 1 loop of **94** verts (mask border — intended) |
| 1 | `GN_Metal` | **0** | 0 | none — fully closed |
| 2 | `GN_Cloth` | **840** | **0** | **51 loops**, all at the hem |

**Cloth loop sizes (vertex counts), hem only — z 0.1273 … 0.2787:**
`160, 88, 64, 56, 48, 48, 48, 40, 40, 36, 32, 24, 24, 16, 12, 8` (16 loops) · `4`×13 · `2`×11 · `1`×11 → **51 total, 840 edges**.

**Loops above z = 0.30 m: ZERO — before and after.** Identical before/after (840 / 0 / 51).
Classification: these are the cloak's scalloped hem — an intentionally open boundary that a cloth
solver needs. 560 of the 840 free edges are < 2 cm (hem sliver flaps) and are the next thing I would
tidy, but closing them would alter the hem silhouette, so I reported rather than touched them.

## 8. SAVED + EXPORTED (steps 5) — verified from disk in a separate process

**Saved:** `E:\GNight\Art\WIP\GN_Endo_v45_ClothFixed.blend` — 5 821 983 B.
**v44 verified untouched:** 1 243 260 B before *and* after the save run; mtime still 2026-09-26 01:04:10. v45 is the only new `.blend` under `Art`.

**`E:\GNight\Art\WIP\out\GN_Endo_Cloth.obj`** — 2 735 839 B

| check | value | verdict |
|---|---|---|
| `v` | 25 987 | ✅ |
| `vt` | **19 638** | ✅ |
| `vn` | 0 | matches reference contract |
| `f` | **40 953** (tri 33 054 · quad 6 988 · ngon 911) | ✅ |
| object groups `o` | **1** (`GN_Grandpa`) | ✅ "one group" |
| `g` | 0 | ✅ |
| `usemtl` | **0** | ✅ matches `antag_mask.obj` |
| **faces with `vt` on every corner** | **40 953 / 40 953 = 100.0000 %** | ✅ |
| faces missing a `vt` index | **0** | ✅ |
| **distinct `vt` pairs** | **19 188** | ✅ a constant-(0,0) UV0 would give **1** |
| Z-up | 3rd coord z = [−0.0249 … 1.8956] | ✅ Z-up confirmed |

The contract was reverse-engineered from the shipped `antag_mask.obj` (`o`=1, `usemtl`=0, `vn`=0,
`f v/vt` per corner, Z-up) and is matched exactly. **Flag for LO:** "one `usemtl` group" is realised
as **one `o` object group with zero `usemtl` lines**, because that is what the reference file does.
The 3 materials stay assigned on the object in the .blend/FBX; the OBJ is material-less by contract.

**`E:\GNight\Art\WIP\out\GN_Endo_Cloth.fbx`** — 1 407 884 B. Same object as the imported `GN_Grandpa`:

| check | value |
|---|---|
| bone names found | **24 / 24** (all listed in §2) |
| `LimbNode` | 48 |
| `Deformer` / `SubDeformer` | 51 / **24** |
| `Cluster` (skin binds) | **24** |
| settings | `add_leaf_bones=False`, `mesh_smooth_type=OFF`, `use_mesh_modifiers=False`, `bake_anim=False` |

**On "21 skin groups":** the actual count is **23 vertex groups** (one per bone except `root`),
measured in v44 and preserved 1:1 in v45. The doc figure of 21 is off by two; the 24-bone skeleton
itself is intact.

## 9. RENDERS (step 6) — and what I actually see

Fixed camera for the before/after pair: on the `GN_ShotCam` axis, **85 mm lens, 0.240 m from the
apex, covering 0.1016 m**, at `(-0.0023, -0.1875, 1.8976)`. Cycles CPU, 64 samples, denoised, 1000×1000.
Hole detector: a **vertical red card 0.30 m behind the hood with ray visibility forced to CAMERA ONLY**
(`visible_diffuse/glossy/transmission/volume_scatter/shadow = False`), so it emits **zero light** —
**any red pixel is literal line of sight, not bounce.**

| file | view | what I see |
|---|---|---|
| `apex_before.png` | front, level | Two white knife-edge tips; the V between them is **solid red = genuine see-through**. |
| `apex_after.png` | **same camera** | **Pixel-identical to the eye.** |
| `apex_diff_front.png` | difference map | 3 207 / 1 000 000 px differ = **0.3207 %**, max channel-sum delta **13 / 765 (1.7 %)**, mean **0.00444**. |
| `apex_before_top35.png` | 35° above | **The notch is a closed, smooth grey valley.** Red only *outside* the silhouette. |
| `apex_after_top35.png` | 35° above, after | Same — still closed. |
| `apex_before_rear.png` | from behind | **Fully closed dome, no red anywhere.** The valley is continuous surface. |

**Honest reading:** the V-gap is **still visible after the fix** — and it must be, because it is the
hood's silhouette, not a hole. The 35° and rear views prove the surface is closed; the level front
view proves the see-through is real line of sight over the rear slope. So:

- If the V were a hole, it would show red **from above and behind too.** It does not.
- A genuine closure is therefore **not** required, and forcing one would flatten the hood's intended
  two-point silhouette, which the brief forbids.

The fix is verified by the metric it targets: **38 → 0 sub-0.1 mm edges, 24 degenerate slivers
removed, apex height and bounding box unchanged to 0.000000 mm, silhouette unchanged to 0.32 % of
pixels.**

## 10. STILL OPEN

1. **The 39 mm tip-to-tip span is carried by slivers.** I removed the sub-0.1 mm doubles, but the
   60 mm sliver triangles of §4 remain — flattening them would change the silhouette. For the cloth
   sim this is a **settings** problem, not a mesh problem: raise the cloth self-collision distance
   above 39 mm for the hood region, or pin the two tips with collision shapes.
2. **560 hem free edges < 2 cm** and 11 single-vertex hem loops — degenerate hem fragments, reported
   not touched (hem silhouette). Worth a follow-up pass.
3. **The hood/cloak cannot be a single Chaos Cloth object as-is**: it is one joined 25 987-vert mesh
   with rigid-parented metal parts. Cloth needs the `GN_Cloth` slot extracted to its own object, with
   the `head`/`jaw`/`pelvis` weights driving pin groups. Not done — it changes object structure.
4. **The cloth UVs are an analytic cylindrical projection, not an artist unwrap.** They satisfy the
   stated contract (100 % coverage, 19 188 distinct pairs, no constant UV0) but will show a seam and
   poor texel density for a real cloth texture. If the cloth gets a fabric texture, re-unwrap properly.
5. `uv.smart_project` **silently no-ops in `--background`** on this mesh. Do not trust it headless.

---

### Reproduction

```powershell
$B='C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
$S='E:\GNight\_staging\blender\fix_hood_apex.py'
& $B --background --factory-startup --python $S -- recon    # census + apex measurement
& $B --background --factory-startup --python $S -- probe    # parity rays, LOS renders
& $B --background --factory-startup --python $S -- fix      # repair, save v45, export, render
& $B --background --factory-startup --python $S -- verify   # reopen v45 from disk, re-verify
```
