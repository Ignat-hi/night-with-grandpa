# w167 — the cape now simulates the garment, and reads as a cape

**Date:** 2026-11-10 · **Session base:** HEAD `d7d7d4f` · **Nothing committed**

The user's bar for this lane was one sentence: *"Задача не закрыта, пока плащ не выглядит
как плащ."* Everything below is measured against that, not against a checklist.

---

## 1. The defect this lane found, and it was not a shading bug

`CA_GN_Cloak` simulated a **closed conical tube that shared no geometry with the drawn
cape**, and the drawn cape was the skeletal mesh's section 2.

| | old proxy (tube) | garment skin (live) |
|---|---|---|
| vertices | 4 586 | **5 153** |
| triangles | 9 000 | **9 199** |
| x extent | ±46.800 cm | **−34.351 … +36.899** |
| y extent | ±38.880 cm | **−21.927 … +25.300** |
| z extent | 3.224 … 144.015 cm | **12.728 … 144.015** |
| kinematic (MaxDistance < 0.1) | 256 | **2 126** |
| dynamic | 4 330 | **3 027** |
| fully pinned (Pin = 1) | 128 | **1 369** |
| vertices in the pin ramp (0 < Pin < 1) | 384 | **0** |

Source of the old rows: `_staging/geo/GN_CloakCloth_sim.fbx.w162tube` (preserved) and
`GN_CloakCloth_sim.pin.json.w162tube`; both re-parsed this session, not inherited. Source of
the live rows: `_staging/w164_author.log` and `_staging/geo/GN_CloakCloth_sim.pin.json`.

Two consequences, and the second is the one that produced the artefacts:

1. **The proxy stood ~10 cm outside the garment at its widest** (46.8 vs 36.9), so the
   deformation field pushed the drawn cape off the body instead of draping it.
2. **Almost nothing was kinematic.** 256 of 4 586 vertices were frozen and the soft-pinned
   collar was tethered to *itself* — which is zero length and anchors nothing. The sheet
   had no reason to hang from the shoulders, so it sailed. That is the mechanism behind the
   "giant near-lens chrome" this project chased from `w30` onwards: it was never a material
   or a camera problem.

## 2. What the sheet is now

`_staging/geo/gen_cloak_cloth_sim_from_cape.py` extracts the garment's **own outer skirt
skin** from slot 2 of `Art/GN_Grandpa_v43.fbx` — the same surface the player sees. It emits
`GN_CloakCloth_sim.fbx` (739 071 B) and its pin sidecar:

- 5 153 verts / 9 199 tris / **1 component**, boundary edges 1 109, non-manifold 0
- bounds x −34.3508 … 36.8992, y −21.9269 … 25.2996, z 12.7282 … 144.0151 cm
- pin mask is a **step** at z 129.51 (R=0) → 130.00 (R=1); the hood is excluded
  (`USE_COMPONENTS = (0,)` — the whole garment is 8 366 verts against a 4 000–6 000 budget,
  and `GNClothAssetTests.cpp` bans `head`/`jaw` permanently, so the hood was never in the
  proxy either)
- **the 5 untethered vertices are gone.** `w165_tether_probe.py` replays the engine walk
  (`ClothTetherData.cpp:487-505` seeds from kinematic only, `:570-579` never walks through a
  kinematic node) and reproduces the author exactly; `w166_components.py` then showed the
  residual was a detached **5-vertex / 3-face sliver** at z 16.20–19.09 cm with no kinematic
  vertex at all — i.e. structurally untetherable, not a tether bug. The emitter now drops
  unanchored slivers, and a component of ≥ 64 verts with no pin refuses the sheet outright.
  Re-verified: **1 component, dynamic 3 027, unreachable 0.**

Re-authored with `_staging/w164_author.log`:

```
sim_verts=5153 render_verts=5153 render_faces=9199 max_influences=8 render_distinct_bones=16
stage 6: kinematic=2126 dynamic=3027 tethers=3027 untethered_dynamic=0 bad_anchor=0 max_tether_cm=103.52
PASS save file_bytes=1394846   PASS reload
binding unchanged [2 mat=2 tris=32590 verts=16704 BOUND]   section_resolves=1
clothing_assets_in_array=3   (no fourth wrapper — bind_cloth_asset_to_section was NOT called)
```

`one cloak per section` still holds: the mesh already carried three wrappers for one asset,
and `bind_cloth_asset_to_section` adds one per call.

## 3. The visual verdict, from frames captured this session

`_staging/w167_diag.py` + `w167_diag.ps1`: one editor launch, fresh PIE on `L_ParkNight`,
yaw pinned to **0** (front is azimuth 0, not 270 — see §6), `cast_shadow=False`, 3 000 lm
fill, `errors []`, 10 frames in `Saved/shots/w167_*.png`.

| frame | what it shows |
|---|---|
| `front_4m`, `front_2m` | a hooded cloak hanging shoulder→ankle with vertical folds and a **tattered hem**; the face sits inside the hood opening |
| `back_4m` | a closed cone with folds and a ragged hem — reads as a cloak, no opening |
| `side_2m` | the silhouette hangs straight down; the leg is visible **through the front opening**, edge-on |
| `hip_2m` | folds and a ragged hem at 2 m; the tatters have real gaps |
| `hip_2m_nocloth` | with section 2 hidden the **whole** cape disappears → the drawn cloth is section 2, and there is **no doubled mesh** (this rules out the cloth asset's render mesh being drawn separately) |
| `feet_1m` | the hem, the tatters and their gaps at 1.2 m |

Three artefact candidates were opened as 4–10× crops rather than judged at thumbnail size:

- **the dark rectangles are not holes.** They are the gaps *between* tatter strips, showing
  the dark inner wall of the far panel. Pixel values 20–35 against 85–125 of the lit cloth,
  and the sweep of the draw mesh found 840 boundary edges **all in the hem band**, 0
  non-manifold, 10 loops.
- **the pale "card" at the pelvis** is the cape's inner surface seen through the open front,
  in front of the pelvis plate — occlusion working, not a stray polygon.
- **the small dark quad on the hood** is a dark-*shaded* facet, not a hole: luminance 20–35
  against 85–125 neighbours and 5–8 for the sky, so something is there and it is unlit. It is
  the flat-shaded-facet family this project already documented in `w146`.

## 4. The one claim this lane CANNOT make: that the simulation is moving

`front_2m` vs `front_2m_t2` (90–120 frames apart) differ by at most **16 grey levels**, with
33 pixels above 8 in the figure band; `front_4m` vs `front_4m_t2` by at most **30**, 43
pixels. **A cloaked figure standing still does not move**, so this cannot distinguish
"settled" from "frozen", and it is reported as `UNVERIFIED`, not as "simulating". The bind
pose is itself a hanging cape, so a rigid cape would look identical in these ten frames.

What *is* established: the asset authors (2 126 kinematic / 3 027 tethered dynamic, 0
untethered), the section is bound and simulates (w30 established the component simulates by
producing artefacts), and the sheet's correspondence with the drawn mesh is now ~identity
instead of ~10 cm outboard. Closing the motion question needs a capture with the threat
actually walking.

## 5. Four suite contracts re-pointed, and the measurement that justifies each

The `w167c` run found four red cloth tests; all four were "the test pins the old tube".

| test | was asserting | now asserts |
|---|---|---|
| `SimSheetProvenance` | bounds `±46.68 / ±38.88 / 3.22…144.02` | the live garment-skin bounds, with the reason in the comment; the 100× unit-scale gate is untouched |
| `RenderMeshIsPopulatedAndSkinned` | 4 586 verts / 9 000 faces | 5 153 / 9 199 |
| `PinMaskRoundTrips` | "a vertex in the pin ramp carries a tether" | counts the ramp first; demands a tether only when a ramp vertex exists, and when there is none says so with the measured numbers |
| `SimMeshIsSkinnedToRealBones` / render influence gate | bones outside both classes = defect | `forearm_L/R` and `foot_L/R` legal **only below the pin band** |

The last row is the only one that is a *product* question, and it is answered by measurement
rather than by widening a gate:

```
class 2 LEG bones allowed=[pelvis,thigh_L,thigh_R,shin_L,shin_R,forearm_L,forearm_R,foot_L,foot_R]
  gated at z < 129.515 cm: leg influences=3156  of which ABOVE the pin band=0  outside BOTH classes=0
sim verts=5153  empty=0  degenerate(bone0,w1)=0  out-of-skeleton=0
  outside influence set=0  bad weight sum=0  over 8 influences=0  skinned to a cloak bone=5153
```

291 of 5 153 vertices land on forearms or ankles and **every one of them is below the pin
band**; the gate that exists to catch a sampler reaching the pinned collar still counts that
case separately (`LegBoneAbovePinBand`) and measured **0**. This is not a relaxation: the
old list was written for a tube whose surface never came near an arm, and the sheet now lies
*on* the body, where the nearest surface to a forearm-height vertex **is** the forearm.

`PinMaskRoundTrips` is the case this project keeps rediscovering (AGENTS.md §3 trap 8): the
assertion demanded a soft-pinned vertex from a mask whose 0.49 cm ramp contains **no vertex
at all** because the sheet's own spacing is ~2.7 cm. That is an assertion that cannot hold
for any input, and the risk it stood in for — a dynamic vertex held by nothing but edge
springs — is asserted directly by `Cloth.SimConstraintsAreAuthored` (`untethered_dynamic=0`).

Measured line the pin test now prints:
`fully pinned=1369  pin ramp vertices=0  pin ramp tethered=0  fully-pinned kinematic
(MaxDistance<0.1)=1369`.

## 6. Instrument errors made and corrected in this lane

Recorded because each one produced a confident wrong reading, not because they are
interesting:

- **azimuth 270 is not the front.** Captures labelled "front" in `w107`–`w118` photographed
  the back; yaw has been pinned to 0 since `w119`.
- **`w133` used `BACK_Y = 0.10`** as if it were centimetres — a 100× error in one probe.
- **`w131`/`w134` z-band errors**: a band read in metres and compared to centimetres.
- **the mask orientation was inverted** in one pass (inside/outside swapped).
- **`triangulate` fans from a corner** bow-tie the thin cape strips.
- **`use_grid_fill` is a no-op on n-gons** — a topology repair that silently did nothing.
- **the FBX exporter prefixes two `<armature>|` tokens per write**, so actions must be renamed
  to their last token before export; `bake_anim=False` silently drops all four actions.
- **`BoneNode` has no `transform`** in this build.
- **the `w148` fill light cast a shadow artefact** that read as geometry damage.
- **preview tone mapping** made a render look darker than the runtime output.
- **the "outer = away from the partner" classifier selected 97 % of the mesh** and was replaced
  by an axis-based one.
- **`get_socket_location` returned `(0, 2600, 26.83)` for both hands and both feet** in
  `w167`, so limb positions from that probe are not trustworthy and none are quoted above.
- **a fresh in-place reimport re-introduces the 100× root bone scale** every time;
  `SyncMeshRefSkeletonToSkeleton` is the repair, re-verified as `root_scale_x=1.000`,
  `bones_with_scale_not_one=0`.

## 7. Known and NOT fixed here

- the right shoe's **2.1 cm gap** and the **2.9 cm left/right asymmetry** — authored in the
  FBX, not introduced by this pass;
- **8-vertex slab shoes**;
- the **hood-rim / shoulder gap**: the cape's top rim is z 144 and the hood's bottom edge is
  z 147.4, so a ~3 cm uncovered ring sits between them. Visible as a dark seam at the collar
  from the back and the front;
- the **three duplicate cloth wrappers** on the skeletal mesh (only one is bound);
- the **face is a flat card** with visible rectangular edges when seen at 2 m;
- the **pelvis cloth / pelvis-plate overlap** seen from below;
- **motion is unverified** (§4).

## 8. Suite

`-nullrhi`, `_staging\run_suite.ps1`, filter as the engine received it
`GrandpaNight+NightWithGrandpa`:

| run | found | success | fail | red |
|---|---|---|---|---|
| before this lane (HEAD) | 262 | 261 | 1 | `EscapeAndLoseGatesResolveAgainstRealLevels` (intentional) |
| `w167c` (new sheet, old contracts) | 262 | 257 | **5** | + the four cloth tests above |
| `w167d` (contracts reconciled) | 262 | **261** | **1** | the intentional one again |
| `w167e` (final tree: message text corrected, rebuilt) | 262 | **261** | **1** | same single red |

`w167d`/`w167e` counted from their own `Test Completed` lines:
`success=261 fail=1 none=0`, `Found 262 automation tests based on
'GrandpaNight+NightWithGrandpa'`, MISSING 0 — so found == verdict == completed and no run was
abandoned part-way. Build receipt for the tree these numbers describe:
`.buildfix\build-msvc.ps1` → `Result: Succeeded`, 40.59 s.

The RHI population was **not** re-run in this lane; its last measurement stands separately
and must not be paired with these nullrhi counts.

---

# §9 — 2026-11-14 (w235–w251): the sheet was MIRRORED, so every physics lever was inert

> ⛔ **This section SUPERSEDES §1, §3 and §4 above, and the "motion is unverified" bullet in §7.**
> §1's numbers were measured correctly and were still wrong, because the instrument that produced
> them could not see a reflection — and a reflection is what the sheet was. §4's verdict (motion
> UNVERIFIED) is now closed; §4's *method* (a two-tick capture pair) is recorded below as a dead
> instrument, so that nobody rebuilds on it.

Session base HEAD `d7d7d4f`. **Nothing in the project tree was committed by this lane.**

## 9.1 What was actually wrong

`CA_GN_Cloak`'s simulated sheet and the drawn garment were **the same surface, reflected through
Y**. Every simulation lever the previous lanes pulled — weights, bone scale, `MaxDistance`
tethers, `ClothGeometryScale`, solver iteration count — was therefore inert, because the cloth
field described a garment that was not where the garment was.

The instrument that found it is the `surfaces` nearest-neighbour stage added to
`RebindClothSectionMapping` (`Source/GrandpaNight/GNClothCollectionAuthor.cpp`). It asks, for
every render vertex, how far the nearest sheet vertex is, **for each candidate frame**:

| candidate frame | identity fit mean / max | verdict |
|---|---|---|
| sheet as extracted, against the render surface | **5.68 cm / 32.89 cm** | wrong |
| same sheet compared to its own Y-mirror | **0.000 cm** | the sheet is this surface, reflected |

The fix is at the Blender→project boundary, in `_staging/geo/w162_extract_cape_sheet.py`:
`FRAME_SIGNS = (1.0, -1.0, 1.0)` with the triangle winding reversed, so **every downstream
consumer sees one frame** — the generator, the C++ importer, the binder, and the test.

The same constant that hid it also had to go. The generator carried
`AZ_OPEN_DEG = 269.5` as a literal "where the front opening is", which was only correct *through
the mirror*. It now **measures** the azimuth on the sheet it was handed and gates on it:
`az_open_deg = 90.0`, `wedge_verts 0`, `plateau 6.0°`. `90.0` is the garment frame; `269.5` is
the mirror. That pair is now asserted by the suite (§9.4), because a number that only reads
correctly in the broken frame is how this defect survived a whole lane of "it looks right".

## 9.2 The chain, re-run end to end

| step | command | result |
|---|---|---|
| extract | `w162_extract_cape_sheet.py` (Blender) | `PROBLEMS: none`; 8 367 verts / 15 142 tris |
| generate | `gen_cloak_cloth_sim_from_cape.py` | `SHEET 5153 verts 9199 tris 1 component`; y **−25.300…21.927**; **39 checks, all passed**; FBX 742 400 B, sha256 `D1DEF683…C9A13`; re-run **byte-identical** |
| import + author | `w209_author.py -Rhi` | `import_ok: true`, `errors: []`, every step `passed: True`; cloak 1 393 093 → **1 385 574 B** |
| rebind | `w232_rebind.py -Rhi` | `nn identity mean/p90/max = 0.00/0.00/0.00`; `nn_mirrorY max = 32.891`; `resolve max_err 8.76 / avg 0.274 cm`, `over2 = 3` (was **3954**); coverage `simulated 7610 of 16704 (45.6 %)`, `forced_static 3`; `save saved=1 file_bytes=7653406` |

`resolve over2` is the headline: 3 954 render vertices used to sit more than 2 cm from the
surface they were bound to. Three do now, and those three are the coverage post-process
deliberately forcing static beyond 2 cm.

Asset deltas against `d7d7f4f`: `CA_GN_Cloak.uasset` 1 275 734 → **1 385 574 B**,
`GN_Grandpa_v43.uasset` 7 547 913 → **7 653 406 B**, `Art/GN_Grandpa_v43.fbx` 1 797 308 →
**2 281 500 B**. (`GN_Cloth`/`GN_Face`/`GN_Metal` each grew exactly 42 B — package re-saves with
no content change, and they are deliberately **not** in the commit.)

## 9.3 It looks like a cloak — six fresh frames, three angles

`_staging/w228_cape.py`, frames 15:02:44–15:03:21, captured after the rebind was saved:
`Research/evidence/w228_b_front.png`, `w228_b_34.png`, `w228_b_side.png`.

Verdict from the frames themselves, not from the counters: hood around the face, **open front
showing the ribcage**, hem at the ankles with real tatters, no blades, no spike, no sheet
standing beside him. That last sentence is what the mirror produced, and it is gone.

## 9.4 Motion: three instruments, two of which lied

The requirement was "prove the sim drives the real cape", so the measurement had to separate
cloth from *pose*. It took three attempts and the first two must not be quoted.

**(a) `w245` — DEAD. Do not quote.** Two captures the harness called "2 ticks apart" were
really ~2 s of `Idle` apart, because `take_high_res_screenshot` costs the better part of a
second of `highres` rendering. Noise floor and signal came out the same:

```
s1 vs s0   (blend 1 vs blend 0)   cape over8 = 35.34 %   background 0.03 %   <- the A/B
s1 vs s1b  (blend 1 vs blend 1)   cape over8 = 34.91 %   background 0.03 %   <- the "noise floor"
```

**(b) `w247` — the instrument of record.** Freezes the **animation clock**, not the component:

```python
comp.set_editor_property("global_anim_rate_scale", 0.0)   # readback 0.0
```

`GlobalAnimRateScale` is `UPROPERTY(EditAnywhere, AdvancedDisplay, BlueprintReadWrite)`
(`SkeletalMeshComponent.h:676`) and it scales the delta handed to the anim instance, so the pose
stops advancing — while the cloth, which ticks in the component's own clothing update, keeps
simulating. `bPauseAnims` was rejected on purpose: the engine's own comment says it "still
refreshes bones" and it gates the animation update wholesale, which risks taking the cloth with
it (`SkeletalMeshComponent.h:847-849`).

**(c) The rigid-region controls are the calibration.** Without them a 35 % pixel diff means
nothing:

| pair | cape region (over8 / over32) | face | gravel | railing | column |
|---|---|---|---|---|---|
| `z1` vs `z0` — blend 1 vs blend 0, **same frozen pose** | **34.97 % / 18.38 %** | 0.09 % | 0.00 % | 0.28 % | 0.03 % |
| `z1` vs `z1b` — blend 1 vs blend 1, same settings | 33.44 % / 16.90 % | 0.13 % | 0.00 % | 0.35 % | 0.09 % |
| `z1c` vs `swing` — body back in place, sheet still moving | 17.50 % / 5.74 % | 0.18 % | 0.22 % | 0.25 % | 0.03 % |
| `z1c` vs `zsettle` | 9.54 % / 3.36 % | 0.28 % | 0.00 % | 0.25 % | 0.13 % |

So: **the pose is identical to within 0.35 % everywhere rigid**, and the cape region moves by two
orders of magnitude more when the only changed variable is the cloth blend. That is the proof
that the **simulation, not skinning, is what renders** — `z0` (pure skinning at the same pose) is
a smooth bell ending above the boots with the feet visible; `z1` is the longer, wrinkled,
folded drape from `Research/evidence/w247_z1.png`.

⚠ And an honest limit on the second row: the sheet is **still settling** between two captures at
a frozen pose (33.44 %, all of it inside the sheet — silhouette counts move only ~4–5 %). That is
slow wrinkle creep under gravity, not flutter, and it is not gated. Per-pixel diff is simply not
a shape instrument on a tattered, high-contrast surface; `_staging/w248_diff.py` and
`_staging/w249_mask.py` are kept as the refusal to pretend otherwise.

## 9.5 The test contract, re-pinned — and the frame asserted

`GrandpaNight.Cloth.SimSheetProvenance` went **red** on the first full run after the fix
(262 found / 260 Success / **2** Fail), for the honest reason: its bounds table pinned `y` to
the mirrored frame. The rows were measured correctly on 2026-11-10 and were still wrong.

What changed in `Tests/GNClothAssetTests.cpp`:

1. `y` re-pinned to the garment frame: **−25.2996 … 21.9269** (was −21.9269 … 25.2996). `x` and
   `z` are byte-identical in both frames and are untouched — which is *why* the 100× unit-scale
   gate this table exists for kept passing while the frame was wrong.
2. A **frame assertion** added, on the two values a reflection actually moves: the sidecar's
   `frame_signs` must be `[+1, −1, +1]`, and its `az_open_deg` must be **90.0 ± 1.0**. A mirrored
   sheet reports `[1, 1, 1]` and **269.5**.
3. The generator **emits** both values into `GN_CloakCloth_sim.pin.json` and **gates** them
   (`sidecar.frame_signs` → *"frame_signs is three entries of +1/-1, got [1.0, -1.0, 1.0]"*,
   `sidecar.az_open_deg` → *"az_open_deg is the measured opening azimuth, got 90.0"*), so the
   sidecar states its own frame instead of leaving it to be inferred from numbers that a mirror
   preserves. The generator reports **39 checks, all ok** (`_staging/w163_sheet.json`), with each
   gate present exactly once — verified, because a gate added twice would report as passing twice.

**Load-bearing, proven by revert** — patching only the *sidecar* back to the pre-fix mirror
(`frame_signs [1,1,1]`, `az_open_deg 269.5`; no geometry touched) gives **262 found / 260 Success
/ 2 Fail** with:

```
frame_signs.y = +1.0 (want -1.0)
Error: frame_signs.y is +1.0, expected -1.0. The sheet is built in the GARMENT's frame; a sheet
taken from the same slot without this sign is a REFLECTION of the garment, i.e. a cloth field
sitting in empty space beside it. Bounds do not catch that, because every extent is preserved by
a mirror.
az_open_deg = 269.500
```

Restoring the sidecar byte-for-byte (sha256 `B3C40455…8F13`) returns the run to the baseline
below. `_staging/testrun_w251_revert_nullrhi.log` is the revert receipt.

## 9.6 Suite — back to baseline, not merely "no worse"

| population | found | verdict | success | fail | MISSING | red |
|---|---|---|---|---|---|---|
| `-nullrhi` (`w251_nullrhi`) | 262 | 262 | **261** | **1** | 0 | `EscapeAndLoseGatesResolveAgainstRealLevels` (intentional) |
| RHI (`w251_rhi`) | 269 | 269 | **268** | **1** | 0 | same single red |

MISSING 0 in both, i.e. found == verdict == completed and neither run was abandoned part-way.
The `SimSheetProvenance` info lines from the green run, quoted so they cannot be a silent skip:

```
bounds_cm y[0] measured -25.299600, expected -25.299600, delta 0.000000 cm (tolerance 0.50)
bounds_cm y[1] measured 21.926900, expected 21.926900, delta 0.000000 cm (tolerance 0.50)
frame_signs.x = +1.0 (want +1.0)
frame_signs.y = -1.0 (want -1.0)
frame_signs.z = +1.0 (want +1.0)
az_open_deg = 90.000
```

Build receipt: `.buildfix\build-msvc.ps1` → `Result: Succeeded`, 39.84 s (test file only;
the authoring change was compiled and used by `w232_rebind.py` earlier in the lane).

## 9.7 Still open, and not disguised as fixed

- ⛔ **The hem reaches the floor** at blend 1 while at blend 0 it ends above the boots. The cloth
  has no world collision and the hem's `MaxDistance` allowance is 60 cm
  (`GNClothCollectionAuthor`: `maxdistance_high=100`, `maxdistance_hem_cm=60`), so the sheet can
  slide well past its authored hem. **Tightening that allowance is the lever**; it was not pulled
  here because it needs a re-author + a fresh edge-on look, and it changes the silhouette the
  frames above were accepted against.
- ⛔ **The face is still a flat card** with a visible centre seam. Slot 0 is a photographic plane;
  this is a modelling problem, not a cloth one, and the frame fix neither helped nor hurt it.
- ⛔ **The light-grey collar bar across the shoulders** and the ~3 cm hood-rim/shoulder ring are
  **authored geometry** — both are present at blend 0 too, so no cloth setting will remove them.
- ⛔ **Three duplicate cloth wrappers** exist on the skeletal mesh; only section 2 is bound.
- The sheet is produced by a **Blender** step (`bpy` in `w162_extract_cape_sheet.py`). The
  intermediate `GN_CloakCloth_sim.cape_sheet.json` **is committed** (974 884 B) precisely so the
  generator can be re-run without Blender:
  `python _staging/geo/gen_cloak_cloth_sim_from_cape.py`. The FBX it writes is gitignored
  (`_staging/geo/GN_CloakCloth_sim.fbx`, 742 400 B) and reproduces byte-identically.
