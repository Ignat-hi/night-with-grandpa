# w264 — the cloak's surface, measured: the ORM channels were swapped, and two of my own claims were wrong

**2026-11-16.** Lane: Grandpa's cloak, after `d675e87` (the Y-mirrored sim sheet). This pass did not
touch geometry. It audited the cloth **material graph**, measured what the material actually
samples, and re-shot the figure with a repaired capture instrument.

**Three claims are retracted in this file, and all three were mine:**

1. *"The cape is flat white plastic."* — Not a property of the surface. Measured on the two frames
   that contain the figure, the garment's surface median luminance is **89–92** against a bronze
   ribcage at **81** (ratio **1.10–1.13**) and a park backdrop at **10.4**, and in the side view
   **0 of 107 814 surface pixels** reach 245. It reads white because the backdrop is **10/255** and
   the key light is on the subject. §4.
2. *"The cloth albedo is a near-flat fill, 85× less detailed than the source."* — True of a file,
   **false of the material**. That file is an unbound sibling family. The bound albedo is
   `T_GNCloth_BC2.jpg` at 2048² with detail energy **7.115**, and its normal map is the full 2048
   JPG at **62.561**. §3 records how close I came to writing the wrong number into this document.
3. *"The ORM fix brightened the cape from p50 68 to 130."* — **Does not reproduce.** Under one
   consistent metric (surface median in the same window) the pre- and post-fix frames read **89.5 vs
   95.9**, and their ground controls match (85.3 vs 85.0), so the frames are the same lighting but
   different angles: the 68→130 pair measured two different surfaces. The direction of the change is
   fixed by the masks; its magnitude is **unmeasured**. §1.

**One defect in this file was real, and it is fixed:** `GN_Cloth` read **metallic from G** and
**roughness from B** of an ORM whose convention is `R=AO, G=Roughness, B=Metallic`. §1.

---

## §1 The defect: the ORM channels were swapped, so the cloak was a 85 %-metal mirror

`_staging/w258_material_audit.json`, produced by `_staging/w258_material_audit.py` under
`-nullrhi -ExecutePythonScript` (graph walk over every material property input, not a guess):

| property | node before the fix |
|---|---|
| `base_color` | `MaterialExpressionTextureSample(T_GNCloth_BaseColor_Dark, SAMPLERTYPE_COLOR)` |
| `normal` | `MaterialExpressionTextureSample(T_GNCloth_Normal, SAMPLERTYPE_NORMAL)` |
| `metallic` | `MaterialExpressionComponentMask(r=False, g=True, b=False, a=False)` |
| `roughness` | `MaterialExpressionComponentMask(r=False, g=False, b=True, a=False)` |
| `ambient_occlusion` | **nothing connected** |
| `specular` | **nothing connected** |

Material properties: `MSM_CLOTH`, `BLEND_OPAQUE`, `two_sided=True`,
`used_with_skeletal_mesh=True`.

The ORM map's own contents decide what those masks mean. `_staging/tex/T_GNCloth_ORM_FIXED.png`
(2048², the file the ORM asset is imported from — §3):

| channel | p01 | p50 | p99 | std | unique values |
|---|---|---|---|---|---|
| R (AO) | 255.0 | 255.0 | 255.0 | **0.00** | **1** |
| G (roughness) | 208.0 | 217.0 | 226.0 | 5.47 | 19 |
| B (metallic) | 0.0 | 0.0 | 0.0 | **0.00** | **1** |

So the shader was reading **metallic = G = 0.851** and **roughness = B = 0.000**. A mirror with 85 %
metalness, on a garment. That is the numbers behind what earlier passes called "chrome foil", and it
is also why the cape was *dark* before: a metallic surface reflects a park whose backdrop measures
10/255, so it returns almost nothing.

**Fix** (`_staging/w259_fix_cloth_orm.py`, run under `-nullrhi -ExecutePythonScript`): metallic mask
G→B, roughness mask B→G, `recompile_material`, then a **readback gate** rather than a hope —
`metallic.g=False, b=True`; `roughness.g=True, b=False`; `saved: true`; `errors: []`
(`_staging/w259_fix_cloth_orm.json`). Post-fix the shader reads **metallic 0.000** (B is a constant 0)
and **roughness 0.851** (G median).

**What the change does — stated from the masks, because there is no valid pixel A/B to over-read.**
The masks decide it: metallic goes from G (**0.851**) to B (**0.000**) and roughness from B
(**0.000**) to G (**0.851**), both read back from the graph after `recompile_material`. Physically
that is an 85 %-metal near-mirror becoming a rough dielectric.

⛔ **And the pixel figure an earlier pass quoted for this change does not reproduce.** A pre-fix frame
(`Saved/shots/w228_b_front.png`, 14.11) and a post-fix frame (`Saved/shots/w260_c_side.png`, 16.11)
were said to show cape p50 **68 → 130**. Measured with one consistent definition — surface median
(pixels > 55) inside the same `400…1149 × 200…830` window — they read **89.5 vs 95.9**, a **7 %**
difference rather than 91 %. The two frames' ground controls do match (p50 **85.3** vs **85.0**), so
the lighting is comparable, but the frames are "front" and "side": the same pixel box lands on
different parts of a garment at different angles. The 68→130 pair was two different surfaces. **The
direction is fixed by the masks; the magnitude is unmeasured.**

⛔ **`GN_Metal` has the identical swapped wiring and was deliberately NOT touched.** Its two channels
measure 0.30 / 0.39 — 0.09 apart — and no artefact has ever been measured on it. Changing it would be
a blind edit with no acceptance test.

---

## §2 "The AO you authored is unused" — true, and worthless as a fix

`ambient_occlusion` is indeed unconnected, and the ORM does carry AO in R. It would be easy to write
"wire the AO and the folds will read". **It would do nothing:** R is a **constant 255** across the
whole 2048² map (`std 0.00`, `unique 1`), so the AO input would multiply every texel by **exactly
1.000**.

The same near-constant status applies to metallic (constant 0) and, nearly, to roughness
(0.815…0.886, std 5.47). So the cloth's ORM is a **placeholder**, not a painted map: it carries the
three scalar values the material needs and no spatial information at all. All spatial shading must
therefore come from the albedo and the normal map — which is the next section, and the reason §4's
"flat" reading had to be checked instead of assumed.

---

## §3 What the material actually samples — read from the assets, not from the filenames

`_staging/w265_texture_probe.py` (`_staging/w265_texture_probe.json`) enumerates every `T_GN*` asset
under `/Game/GN_Character` and reads each one's **`asset_import_data`**, i.e. the file it was built
from:

| asset | dims | compression | imported from |
|---|---|---|---|
| `T_GNCloth_BaseColor` | 2048² | `TC_DEFAULT` | `_staging/tex/T_GNCloth_BaseColor.jpg` |
| **`T_GNCloth_BaseColor_Dark`** ← bound | 2048² | `TC_DEFAULT` | **`_staging/tex/T_GNCloth_BC2.jpg`** |
| **`T_GNCloth_Normal`** ← bound | 2048² | `TC_NORMALMAP` | **`_staging/tex/T_GNCloth_Normal.jpg`** |
| **`T_GNCloth_ORM`** ← bound | 2048² | `TC_MASKS` | **`_staging/tex/T_GNCloth_ORM_FIXED.png`** |
| `T_GNMetal_BaseColor` | 2048² | `TC_DEFAULT` | `_staging/tex/T_GNMetal_BaseColor.jpg` |
| `T_GNMetal_Normal` | 2048² | `TC_NORMALMAP` | `_staging/tex/T_GNMetal_Normal.jpg` |
| `T_GNMetal_ORM` | 2048² | `TC_MASKS` | `_staging/tex/T_GNMetal_ORM.png` |

Measured detail of the sources that are actually bound (mean |Laplacian| of luminance, a
high-frequency-energy proxy):

| file | size | lum p1 / p50 / p99 | detail | median RGB |
|---|---|---|---|---|
| `T_GNCloth_BC2.jpg` (bound albedo) | 2048² | 15.6 / 24.6 / 33.6 | **7.115** | (25, 24, 29) |
| `T_GNCloth_Normal.jpg` (bound normal) | 2048² | 84.8 / 136.9 / 185.1 | **62.561** | (127.5, 128.3, 239.6) |
| `T_GNCloth_ORM_FIXED.png` (bound ORM) | 2048² | 208 / 217 / 226 | 14.695 | (255, 217, 0) |
| `T_GNCloth_BaseColor.jpg` (unbound, brighter) | 2048² | 27.8 / 43.6 / 60.8 | 15.468 | (43.7, 42.7, 50.0) |

### The near-miss this section exists to record

On disk there is a second, similarly-named family: `_staging/tex/T_GN_Cloth_BaseColor.png` (1024²)
measures luminance **p1 51.6 / p50 54.6 / p99 58.1 — a range of 6.6 out of 255**, detail **0.182**;
`T_GN_Cloth_Normal.png` (1024²) has detail **17.4**. Those are 85× and 3.6× less than the real
sources.

I measured those two files first, and was one step from writing *"the deployed albedo is a flat
fill"* into this receipt with a number attached. The probe refuted it: **no asset in
`/Game/GN_Character` imports from either `T_GN_Cloth_*` PNG**, and the audit's bound node names
(`T_GNCloth_BaseColor_Dark`, `T_GNCloth_Normal` — no underscore after `GN`) belong to the other
family. Both numbers are true; only one of them is about the material.

Ordinary file size said the same thing and was ignored the first time: 109 896 B for a 1024² RGB PNG
*is* a constant image, which is exactly why it could not have been the cloth's albedo.

**What survives:** the bound albedo is real (detail 7.1) but **dark** — median **25/255** — and its
normal map is detailed. The cape is not featureless by asset construction.

---

## §4 The cape is not white, and the measurement says so

`_staging/w264_*` — six captures, all six files landed, `errors: []`, `await = 1`, `loc_err ≤ 0.01 cm`.
Only two of the six frames contain the figure, and both were measured.

**The garment surface**, defined as pixels inside the subject's bounding box with luminance > 55, so the
histogram describes the garment and not the gaps between its edges:

| frame | surface p50 | p95 | max | pixels ≥ 245 |
|---|---|---|---|---|
| yaw 90, 330 cm, blend 1 (cape fills the figure band) | **92.2** | 166.5 | 236.6 | **0.000 %** of 107 814 |
| yaw 34, 330 cm, blend 1 (front: cape panels + ribcage) | **88.9** | 175.7 | 252.0 | 0.016 % of 84 731 |

**Companions**, measured with region boxes that were checked against the row profile below:

| region | p50 | max | ≥ 245 |
|---|---|---|---|
| bronze ribcage | **81.0** | 213.1 | 0.0 % |
| metal leg, below the hem | 84.3 | 100.0 | 0.0 % |
| gravel, left / right of the figure | 44.1 / 66.7 | 115.7 / 148.6 | 0.0 % |
| park backdrop | **10.4** | 43.8 | 0.0 % |

A luminance profile through the figure at y = 500 reads
`600:73 660:176 680:78 700:89 720:78 740:87 760:80 800:175 820:74` — a body of values in the
**73–90** band with two specular hits at **175–176**.

So: the cape hangs at **1.10–1.13× the bronze ribcage beside it** and **8.5× the backdrop**, and it is
**not clipped** — in the side view, where the cape fills the frame band, **0 of 107 814 surface pixels
reach 245**. In the front view, 27 isolated 1–2 px neutral-white glints at y 342–344 (whole-frame
clipping: 61 px ≥ 250 of 1 315 412, **0.0046 %**) are the only pixels that high, and they are one row,
not a lit surface.

The "white plastic" impression is therefore a relative-brightness reading in a near-black park under a
key light placed at the subject — plus upscaling. It was never a property of the surface, and it is
retracted.

⛔ **One near-miss is recorded here because it is the kind this lane keeps making.** The first pass
used two hand-aimed boxes ("cape left panel" x 630–672, "cape right panel" x 808–852) and reported
p50 **21.3** and **10.1**. Those boxes straddled the cape's edge and the dark gap beside it, so they
measured the park, not the cape. The row profile is what caught it: the same stretch reads 78–89 where
the cape actually is. Two numbers, both "measured", one of them about nothing.

The honest residue that survives is narrower: at median **25/255** albedo with **roughness 0.851** and
only one effective light, the albedo's ±8 % variation lands at about **±2/255** in the final image. The
maps carry detail the lighting cannot show.

---

## §5 What the frames show, and the limits of the instrument

`_staging/w264_graded.png` (percentile-normalised per frame — **a viewing aid, not evidence of the
shipped look**) and `_staging/w264_montage.png` (ungraded). Kept as
`Research/evidence/w264_cloak_graded.png`.

**yaw 34, 330 cm, blend 1** — pointed hood over the face, the face photograph inside it, a cape
wrapping the body, a **90° open front** showing the bronze ribcage and pelvis, a hem with rectangular
tatters, thin metal legs below. No blades, no spikes, no tearing. The structure reads as a hooded
cloak.

**yaw 90, 330 cm, blend 1** — the cape as a pale column with a hard hem, and **two detached pale
plates** standing beside the silhouette with a visible gap between them and the body. **This is
unexplained and it is the one thing in this pass that looks like a real defect.** Recorded as open,
not diagnosed.

**The other four frames contain no figure at all** — only the gazebo, gravel and a tree's shadow. The
spiky star shadow visible in every frame including those four is a **park tree's shadow**, not the
cape's; it is present when the subject is absent, which settles that.

---

## §6 Geometry controls, so the material findings cannot be blamed on the mesh

**The sim sheet is a 270° wrap, not a flat plate** (`_staging/geo/GN_CloakCloth_sim.cape_sheet.json`,
8 367 verts):

| z band | verts | x extent | y extent | depth/width |
|---|---|---|---|---|
| 13–27 (hem) | 387 | 71.2 cm | 40.4 cm | 0.57 |
| 42–57 | 443 | 65.3 | 37.5 | 0.57 |
| 116–131 (chest) | 505 | 53.3 | 30.0 | 0.56 |
| 175–190 (hood crown) | 1 166 | 25.1 | 12.8 | 0.51 |

`az_open_deg = 90.0`, `frame_signs = [1, −1, 1]`, z span **12.7…189.6 cm**. A flat plate would read
depth/width ≈ 0.05; this is an ellipse.

**The garment's opening faces the same way as the head** (`_staging/w229_garment_shape.json`, 24
bins of 15°, slot 2 = 16 693 verts):

| band | garment occupancy | longest empty run |
|---|---|---|
| hem / shins / thighs | `##############........##` | 120° from **210°** (centre **270°**) |
| torso | `########################` | 0° |
| shoulder / hood | `#############..........#` | 150° from 195° |
| crown | `..########..............` | 240° from 150° |

Face centroid azimuth: **269.67°**, radius 5.29 cm, centroid z 161.37 cm.

210° + 60° = 270° and the face is at 269.67°. The old hypothesis that the garment is rotated ~90°
about the vertical relative to the body is **refuted by two numbers landing on the same azimuth**.

**The sim sheet has real UVs** — `_staging/geo/gen_cloak_cloth_sim_from_cape.py` authors one
`(azimuth, height)` pair per vertex, and its own checks are `uv.injective`, `uv.no_degenerate_tris`
and `fbx.uvindex_identity` (lines 283–322, 606). So the normal map has something to sample.

---

## §7 The capture instrument: 6/6 delivered files, 2/6 delivered frames

Two repairs were made this pass, then measured:

1. **An `await` step** (`_staging/build_w264.py`): after requesting a capture, keep holding the pose
   until the PNG exists with real bytes, instead of advancing on a frame count. This is the half of
   w74's lesson that w261 had missed.
2. **Per-case distance and per-case light**: the camera is never moved; the *subject* is placed along
   the camera's own forward at 120/175/330 cm, and the key light is scaled with w74's own calibration
   `I = 0.044·d²` so a 120 cm face shot is exposed like a 330 cm full-figure shot.

Result: **6 files, `errors: []`, `await = 1` frame each, `loc_err ≤ 0.01 cm`** — and **4 of the 6
frames contain no subject**. So the frame-count wait was **not** the cause; the previous explanation
in this lane was wrong too.

What the report cannot see: `place()` recomputes the target from the **live** camera on every case,
and `loc_err` compares the actor against *that* target. The pair therefore reads 0.00 cm while the
camera has drifted past the subject and left it outside the frustum. `w262` recorded the camera at
**x = 45.49** for one case whose window target was x = 0 — that drift, in a number.

**The next instrument fix, cheap and in-engine:** at capture time record
`unreal.GameplayStatics.project_world_to_screen` of the actor's chest, and re-place + retry when the
point leaves `[0, 1]`. That turns the report into a *predictor of frame content* instead of a claim
about placement. `project_world_to_screen` returns a bare `Vector2D` in this build, not a
`(bool, Vector2D)` pair.

**`w262`'s base-colour ablation is void** and stays void: a material created from Python needs
`used_with_skeletal_mesh = True` before it will render on a skeletal mesh, so the figure vanished and
only its shadow remained. Both temporary assets were deleted and the slot restored; no `Content/`
leftovers.

---

## §8 Suite: unchanged at baseline

`_staging/run_suite.ps1 -Tag w263_nullrhi` → `_staging/testrun_w263_nullrhi_nullrhi.log`:

- filter as the engine received it: `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"`
- **found 262 · verdict 262 (Success 261 + Fail 1) · MISSING 0** · roster 262 · crash lines 0
- the single red is the intentional
  `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`
- `EXITCODE 1`, `STATE COMPLETE-FAILED`

Baseline was 262 / 261 / 1. **The material change regressed nothing.**

---

## §9 What is still open

| item | state |
|---|---|
| The two **detached pale plates** beside the silhouette at yaw 90 | **unexplained.** The one thing here that looks like a real defect. Needs a frame with the subject reliably in view before it can be diagnosed |
| A **fair-exposure** verdict on the surface | **not possible with this harness.** The lamp is at the subject and the park backdrop is 10/255, so every surface reads pale. A verdict needs either the game's own lighting with eye adaptation settled, or an explicitly stated grade |
| Roughness **0.851 uniform**, albedo median **25/255** | measured, and the reason the maps' detail (7.1 / 62.6) does not show in a single-key-light frame. An art change, not a bug |
| `ambient_occlusion` unconnected | true, and **inert** — R is a constant 255. Do not "fix" it without authoring real AO |
| `GN_Metal`'s identical channel swap | deliberately untouched; its channels are 0.09 apart |
| `GN_Face` has **no normal map** | unchanged by this pass; reads as a photograph by material construction |

---

## Evidence index

- `_staging/w258_material_audit.py` / `.json` — property-input graph of `GN_Cloth`, `GN_Metal`, `GN_Face`
- `_staging/w259_fix_cloth_orm.py` / `.json` — the metallic/roughness mask swap + readback gate
- `_staging/w265_texture_probe.py` / `.json` — `asset_import_data` for all seven `T_GN*` textures
- `_staging/w264_cloth_views.py` / `.json`, `_staging/build_w264.py` — the six-view harness (`await`, per-case distance + light)
- `_staging/w264_montage.png` (ungraded), `_staging/w264_graded.png` (percentile-graded viewing aid)
- `Research/evidence/w264_cloak_graded.png` — committed copy of the graded frames
- `_staging/w229_garment_shape.json` — garment angular occupancy, 24 bins, face azimuth
- `_staging/geo/GN_CloakCloth_sim.cape_sheet.json` — the sim sheet's own geometry
- `_staging/testrun_w263_nullrhi_nullrhi.log` — the suite run
