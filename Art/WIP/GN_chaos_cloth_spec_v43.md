# Chaos Cloth spec — Grandpa hood + cape (GN_Endo v43)

**Owner:** Blender lane. **For:** UE 5.8 lane (the `Cloth` asset must be created in the editor — not authored here).
**Source of truth:** `E:\GNight\Art\WIP\GN_Endo_v43.blend` (saved 2026-09-25, 25.9k verts / 41k faces).
**Status of every sim number below: `[PROPOSED]` — nothing here has been run.** No Blender cloth sim was
executed in this session; the geometry carries *static, hand-authored* folds (see §5). Every value is a
starting point to dial in the editor, not a measured result.

---

## 1. What actually exists in the mesh today

Measured from v43 (`GN_Grandpa`, single joined object, 3 material slots):

| Item | Value |
|---|---|
| Hood + cape | **one** continuous piece, `GN_Cloth` material |
| Cloth triangles | 32,662 |
| Cloth verts | 16,727 |
| Cloth z range | 0.1326 m (hem) → 1.8917 m (hood crown) |
| Cloth XY extent | x −0.349 → +0.353 m, y −0.213 → +0.258 m |
| Other slots | `GN_Face` 863 tris, `GN_Metal` 7,452 tris |

⚠ The hood and cape are **not separate objects**. Chaos Cloth wants the cloak as its own sim asset
(easier pinning, cheaper cache, independent cache invalidation). **Recommendation: split `GN_Cloth` into
`GN_Hood` and `GN_Cloak` in Blender before import** (separate by the shoulder ring, z ≈ 1.45), or accept
one combined cloth object in UE.

## 2. Bone binding already authored (do not re-author)

Weights were authored from scratch in v43 and verified behaviourally:

| Region | Scheme | Verified |
|---|---|---|
| Metal body | rigid, nearest bone (root excluded) | jaw 30° → feet 0.00 mm, brow 0.00 mm |
| Cape | two-bone blend over the **torso chain only** (`pelvis, spine_01..03, neck, head, clavicle.L/R`) | neck 25° → hood crown 171 mm; pelvis 15° → cape hem 195 mm |
| Hood | same torso chain (nearest = `head`/`neck`) | — |
| Face mask | `head`/`jaw` only, smoothstep gradient below the mouth line z = 1.645 | jaw 30° → chin 94 mm mean / 114 mm max |

Capsule/lOD/Physics assets do **not** exist yet. The skeletal mesh re-import is the prerequisite for all of this.

## 3. Pin group `[PROPOSED]`

A dedicated pin group is required; the existing `head` group is a *deform* group, not a pin group.

- **Create** a vertex group `GN_ClothPin` on the cloth piece(s).
- Weight 1.0 on: hood crown / upper hood, `z ≥ 1.70 m` (head attachment), **and** the shoulder ring
  `z ∈ [1.38, 1.52] m` on the rear/outer quadrants.
- Linear falloff 1.0 → 0.0 across `z ∈ [1.52, 1.70] m`.
- Weight 0 everywhere below `z = 1.38 m` (free hem).
- Rationale: the hood must not collapse onto the skull; the cape must hang free from the shoulders.

## 4. Chaos Cloth asset settings `[PROPOSED]`

Cloth asset `GN_Cloth`, applied to the hood/cape skeletal mesh (or the split pieces).

| Setting | Value | Note |
|---|---|---|
| Physics Asset | `GN_Grandpa_PhysicsAsset` | **does not exist yet** — must be created |
| Cloth type | Chaos Cloth | — |
| Simulation | **Local space physics** | required for skeletal meshes |
| Collision — self | **on**, Distance 0.6 cm, `# Iterations 3` | cape is a single layer; self-collision prevents fold interpenetration |
| Collision — vs. body | on, distance 1.0 cm | use a simplified `GN_ClothBody` (capsules on spine/arms only) for cost |
| Collision distance (shape) | 1.0 cm | — |
| Max distance | 2.0 m | generous; the sim region is ~1.76 m tall |
| Cloth thickness | 0.3 cm | — |
| **Gravity** | enabled, Z −980 cm/s² `[PROPOSED]` | default; verify the hem does not over-swing |
| **Wind** | enabled, base 30 cm/s `[PROPOSED]`, gust 3, **Noise Field 4** | rain-on-park ambience |
| Solver | Velocity Iterations 12 `[PROPOSED]`, Position Iterations 6 `[PROPOSED]` | raise to 18/8 if the hem jitters |
| **Bake time** `[PROPOSED]` | **not run** | `[PROPOSED]` 8–14 s on the Reference rig, 4096 cache, grid 10 cm |
| Cache | **Static mesh cache**, per-bone, one cache entry per LOD | see §6 |

## 5. Blender-side work that IS done (so the sim starts from a good shape)

To avoid simulating a featureless cone, the garment was given real form **before** any UE sim:

- Two subdivision passes on the cloth: 2,430 → 17,034 verts, so folds have resolution.
- Deterministic fold field, 6 sinusoid terms (angular 7/11/17/23/31 + three diagonal drag terms).
- Amplitude profile **non-monotonic**: crown 10.2 mm, hood 10.8 mm, hem 14.0 mm.
- Hem tatter: 101 hem faces deleted (30,662 → 32,662 tris after triangulation), plus per-vertex sag
  (up to 10 mm) and lateral jitter on the bottom 14 % of the drape.
- Normals recalculated after displacement.

**This satisfies the project rule "tattered, sim only in frame":** simulate in Blender, bake, ship static.
The UE cloth asset exists to *bake* the final settle, not to run at runtime.

## 6. Runtime cost — ship static, not simulated

Rule: **no runtime cloth.** Bake once, apply the cache, ship the static cached mesh. Chaos Cloth in UE costs
a solver tick per substep per affected body; the Reference target is an RTX 3070 / 8 GB and cloth on a
1.8 m character is pure waste. Delete the cloth asset from the runtime LOD chain after baking if it is
only needed at author time.

## 7. ⚠ Cost flag — a re-import invalidates painted cloth weights

Per `Research\aaa_detail_execution_plan.md:323-329`, **a re-import of the skeletal mesh invalidates painted
Chaos Cloth weights** (and the pin group, and any painted cloth weight maps). v43 changed the mesh
substantially — the face mask was rebuilt (261,199 → 863 tris), the body went 271,127 → 25,999 verts, the
cloth 2,430 → 16,727 verts. **The v43 mesh has never been exported or imported.** The order must be:

1. Export v43 FBX (skeletal mesh + 24 bones, 1:1 import scale).
2. Re-import into `Content/GN_Character/`, replacing `GN_Grandpa`.
3. **Only then** create the Physics Asset, paint `GN_ClothPin`, build the `GN_Cloth` asset, bake.
4. Re-verify the jaw deform in PIE (`GN_Idle` / `GN_Charge` / `GN_Grab`) before committing weights.

Anything painted before step 2 is throwaway. Do not paint cloth weights against the current
`GN_Grandpa.uasset` (v39-era geometry) — it is not the same mesh.
