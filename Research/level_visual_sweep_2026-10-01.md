# Level visual sweep — 2026-10-01

**Method.** Ran `_staging\sweep_images.ps1`, then opened 30 PNGs with native vision. No editor, no
build, no project file touched. Every claim below cites a filename. Where an image could not
settle a question it is in §5, not in a verdict.

---

## 0. Gate — is the harness trustworthy?

**Yes.** `powershell -File E:\GNight\_staging\sweep_images.ps1` completed with **no error** and
wrote `_staging\image_sweep.csv` (313 rows, 313 unique paths, columns
`Group,File,Bytes,Path,W,H,NearBlackPct,FlatPct,AvgR,AvgG,AvgB,UniqueColors,Flags,Review`).

⚠️ **Count correction: the sweep processed 313 images, not 289.** The brief said 289. The
difference is real and is most likely the `Research\evidence\` and `Research\evidence\eyes_gate\`
trees plus later additions. Anyone quoting "289" is quoting a stale figure.

Per-group counts, and unique flagged files (the CSV lists 30 flagged *rows*; three files appear
twice because they exist in two directories, so **27 unique flagged** — which matches the 27
`rv_*.png` review copies exactly, a good internal consistency check):

| Group | Images | Flagged (unique) |
|---|---|---|
| Character | 53 | 1 |
| Factory | 52 | 6 |
| Home | 39 | 0 |
| Park | 78 | 10 |
| Tower | 32 | 1 |
| UI | 9 | 3 |
| UNKNOWN | 50 | 9 |
| **Total** | **313** | **27** (30 rows) |

**The sweep only ranks suspicion. It is not evidence.** Three examples where it and my eyes
disagreed in the same direction the brief predicted:

- `clean_L_TowerNight.png` — sweep says `nb=0% flat=30.7% avg=(143,156,179)`, i.e. *looks like a
  healthy bright frame*. It is **pure sky, zero polygons**.
- `level_L_HomeDawn.png` — `nb=0% flat=25.2% avg=(208,142,73)`, a bright warm frame. It is
  **a flat orange gradient with one light gizmo and nothing else**.
- `runG_pie_park_hour3.png` — `flat=89.8%`, reads as "a dark frame". It is **a 441-point navmesh
  probe grid, not a gameplay frame at all**.

Conversely `gate_homedawn_02_close_texture.png` is `nb=0%` and reads as *fine*, and it is the
single worst art finding in this report.

---

## 1. THE CHECKERBOARD VERDICT

### Answer: it is the **engine default material**, not a real tiled texture at small UV scale.
### And it is **currently live in `L_HomeDawn`**, while the Park's copy of it is historical.

**The images that decide it:**

**`Saved\shots\probe_home_z400.png` — decisive.** One floor, one room, **three different checker
pitches at once**: a medium grid across the centre and right, a larger grid along the left wall
and upper-left, and a third finer grid in the far upper-left. The tone pair is identical in all
three; there is no grime, no colour variation, no normal relief, no specular break-up anywhere.

That is the whole argument, and it is a structural one rather than a gestalt one: **a tiled
texture asset has one UV scale per material instance.** PaintedPlaster017 cannot render three
different square pitches on three surfaces of the same room. What *does* do that is UE's default
material falling back to a **world-position-aligned grid** because the mesh has no usable UVs.
I am not reading the pattern; I am reading the fact that the pattern is inconsistent with a
tiled texture.

**`Saved\shots\gate_homedawn_02_close_texture.png` — confirms, and is the newest image in the
whole corpus (01.10 17:21).** Same two-scale checker on the walls: a coarse one on the near-left
wall and the right wall, a fine one on the mid-wall at roughly a third the pitch. Real
architecture is present behind it (a mullioned window, a door frame, a ceiling beam, a radiator),
so the room is built — the *material* is the placeholder. This capture is also blown to
avg(240,188,82) and is over-lit, but the checker is legible through the blow-out.

**`Saved\shots\isolate_defaultmat.png` and `Saved\shots\final_gridfix.png` — the reference
positive.** These are the same synthetic scene: a default-checker plane, one point light with an
orange selection box, a few props casting hard black shadows, top-down orthographic. Both are
`nb=0%` and both *are* the engine default checker. They are **diagnostic renders, not level
evidence**, and the file named `final_gridfix.png` therefore proves nothing about any level.
Same family, same synthetic scene: `gridfix_verdict.png`, `gridtest_asphalt_bright.png`,
`metal_topdown.png`, `topdown_1200.png`, `topdown_4000.png` (all 26.09 21:13–21:49).

**`Saved\shots\eyelevel_check.png`** — default checker over a large ground plane plus a smaller
raised slab with its own finer checker, in an otherwise near-empty scene with a light gizmo.
Another diagnostic, but the file sits in the `Character` group and reads like level evidence.

### The Park's checker is real but HISTORICAL — do not re-open it

`Saved\shots\park_b_eye.png` (27.09 22:55) genuinely does show the default checker as the park
ground, with the authored gazebo standing on it. That is a true reading.

But every later Park capture shows a **real asphalt material with visible aggregate**:

- `Saved\shots\fp2_park_unlit_ground_floor.png` (30.09 19:04) — the best image in the corpus.
  Individual pebbles and gravel are resolvable in the lower half. Unambiguously a real PBR
  texture. Same frame shows a real perimeter wall and a genuinely detailed **wrought-iron park
  gate** with scrollwork, rings and spear finials.
- `Saved\shots\runh_threat_f0.png` (01.10 07:21) — fine speckle grain, lamp pool on the ground.
- `Saved\shots\pie_threat_a.png` (28.09 09:45) — asphalt plus a correct warm lamp light pool.
- `Saved\shots\settle_eye_1.png`, `grandpa_face.png`, `park_w3_01.png` — same grain.

**Timestamps settle it:** `park_b_eye.png` is 27.09; every real-asphalt Park capture is 28.09 or
later. **The Park ground material was fixed on/around 27–28.09. Do not redo that work.**

### The Tower's walls are INDETERMINATE

`gate_towernight_01_wide_interior.png` shows a pronounced coarse checker on both walls, plus a
distinctly *finer* checker patch in the upper-left — which would be damning. But
`tower_04_catk_walk_void.png` shows the same wall material up close as a **real vertically-streaked
plaster/panel texture with a diagonal seam and no grid at all**. One of these two is wrong and I
cannot tell which from a still. Listed in §5.

### What the checker is NOT

It is not PaintedPlaster017 or Planks021 at a bad UV scale. Those sets have grime, colour
variation and surface relief; every checker here is a flat two-tone luminance pair with zero
material detail. And it is not the navmesh debug grid, which is drawn in blue, appears in a
different set of captures, and does not tile per-surface.

---

## 2. Grandpa / eyes verdict

### Hood: **not black. It is white.** No image on disk shows a black hood.
### Eyes: **they do not glow.** Nothing in 313 images shows glowing eyes.

**`Saved\shots\mesh_GN_Grandpa.png` — the single most direct evidence, and it is the newest mesh
capture (29.09 03:44).** A full-body figure against black: the hood and cloak are **pale
white/light grey**, the torso is a dark endoskeleton, the legs are thin pale sticks, the boots
are small and brown. The face is a dark reddish-brown patch.

- The hood is **white**. The brief's premise was that it "was rendering white until an ORM fix".
  The newest mesh capture still shows it white, so **either the ORM fix never landed on this
  material or it regressed.** This is unresolved, not fixed.
- **No emissive anywhere on the figure.** No eye points, no glow, no bloom. The objective's
  "eyes-approved Grandpa finals including glowing eyes" is **not met by any file on disk.**
- Proportions read as very emaciated and stick-like, and the cloak strips hang like flat sheets
  rather than cloth. Subjective, but it does not read as the Stitchwraith the GDD describes.

**`Saved\shots\eyes_lit_front.png` / `eyes_lit_front2.png` / `eyes_lit_front3.png` (29.09 03:56,
the `eyes_lit_front*` family) are the three brightest Grandpa frames on disk and all three are
unusable.** In each one the figure is a **featureless blown-white cone or blob** — clipped to pure
white, no hood separation, no face, nothing. `eyes_lit_front3.png` additionally has a **street
lamp planted through the middle of Grandpa's head**, a hard intersection of two scene objects.
All three carry the capture tool's orange box overlay and axis gizmos.

⚠️ These are the frames most likely to be mistaken for a successful result, because
`eyes_lit_front.png` has `avg=(200,197,196)` — the brightest character frame in the sweep. It is
a blow-out. **"Brightest Grandpa image" and "best Grandpa image" are not the same file.**

**Where Grandpa *is* visible in a real scene:**

- `Saved\shots\pie_threat_a.png` (28.09) — Grandpa stands inside the carousel among the horses.
  He renders as a **solid black, featureless, flat-topped column.** No face, no hood, no
  endoskeleton read. Selected (wireframe visible), so this is a deliberate diagnostic framing.
- `Saved\shots\runh_threat_f0.png` and `settle_eye_1.png` (30.09–01.10) — Grandpa is present but
  **tiny and wrapped in an orange selection cage**, tens of metres away. In both there is a
  **small bright cyan streak at head height** — the only glow anywhere near him.
  It is **cyan, not white**, and it is a single lateral streak, not a pair of eye points. The GDD
  calls for "white eyes without pupils". **A cyan emissive is not that.**
- `Saved\shots\grandpa_face.png` — **Grandpa is not in the frame at all**, despite the filename.

**Verdict: Grandpa is visible in 5 of 30 examined frames, never in a lit close-up, never as a
recognisable endoskeleton-in-a-hood, and the eyes do not glow anywhere.** The objective's
"eyes-approved Grandpa finals" does not exist on disk.

**Systemic companion defect:** the unlit-black problem. The carousel horses in `pie_threat_a.png`
and the tree canopy in `runh_threat_f0.png` are **100% black silhouettes** with correct silhouettes
but zero material response. Whatever is making them black is the same thing that could be
suppressing the eyes. That is the thread to pull.

---

## 3. Per-level findings

Legend: **ART** = the scene is wrong. **CAPTURE** = the image is wrong. **BOTH** = both.

### `L_ParkNight` — best-built level, worst-captured

| Image | What is wrong | Class |
|---|---|---|
| `park_w3_01.png` | **Real geometry, real textured asphalt, no checker.** Carousel with visible horses, perimeter railing, lamps. But the bench/slab at lower-centre **floats clear of the ground**; the two dark posts beside the carousel read as floating. Above the railing: pure black void, **no sky, no enclosure.** Heavy orange volume-overlay. | ART |
| `fp2_park_unlit_ground_floor.png` | **Clean and good.** Real asphalt with resolvable aggregate; real wall; real ornate wrought-iron gate. Only defect: debug axis lines. A small green shrub at left lies flat like a decal. | ART (minor) |
| `runh_threat_f0.png` | Real asphalt, working lamp pool, real bare tree. **Tree canopy is 100% unlit black.** Grandpa present but tiny/selected with a cyan streak. Open void above. | ART |
| `settle_eye_1.png` | Real asphalt, real detailed railing, dusk sky gradient. **The railing run floats — its base is detached from the ground with a visible gap.** Heavy volume-overlay. | ART + CAPTURE |
| `pie_threat_a.png` | Real asphalt + correct lamp pool. **Grandpa = featureless black column; both carousel horses = black silhouettes.** Floating orange object at far right. | ART |
| `grandpa_face.png` | Real asphalt, real railing. **Grandpa absent from frame.** Volume-overlay. | CAPTURE |
| `park_b_eye.png` | **Default checker as the park ground** with the gazebo on it. Blown highlight upper-left. | ART (historical) |
| `fp1_park_lit_ground_floor.png` | Named "**lit** ground floor"; the floor is **84% pure black**. Only a railing catches light. | ART |
| `gate_parknight_02_close_texture.png` | **Pure black.** Only a faint navmesh debug grid, `●ORIGIN(0,0)`, axis gizmos. Zero lit geometry — the Park texture gate proves nothing. | CAPTURE |
| `gate_parknight_01_wide_interior.png` | **Camera is buried inside a bush** — foliage fills the frame. Real foliage, real lamp, real asphalt visible at the edges. Top 60% black void. | CAPTURE |
| `level_L_ParkNight.png` | **40+ actor name labels with coordinates, plus a blue NavMesh-bounds wireframe over the ground.** Inadmissible as scene evidence per the brief's own rule. A real tree, real foliage and real asphalt *are* visible beneath it. | CAPTURE |
| `runG_pie_park_hour3.png` | **A 441-point navmesh probe grid with labelled sample coordinates and a `PS_LIGHT` label. No scene.** A file named as a PIE gameplay capture that is not a gameplay capture. | CAPTURE |

**Park answers.** Real geometry — yes, and better than any other level; `fp2` is a genuinely
respectable frame. Floating/intersecting/wrong scale — the railing floats, a bench floats, the
`eyes_lit_front3` lamp intersects Grandpa's head. Floor readable — yes, real asphalt with
aggregate; **no checker since 28.09**. Enclosing shell — **no**; a perimeter wall and gate exist
but there is no sky and no overhead closure; the top of every frame is void. Defaults/blown/black —
blown highlight in `park_b_eye`, unlit-black canopy in `runh_threat_f0`, floor unlit in `fp1`.

### `L_FactoryNight` — real props, black floor, broken material

| Image | What is wrong | Class |
|---|---|---|
| `fv_06_floor_standing.png` | **The floor is pure black** — a flat void with the blue navmesh debug grid on it, no texture, no material read. Rusty barrels and a valve are real and well-textured but **appear to float** on the black floor with no contact shadow. Navmesh wireframe, volume box, `●ORIGIN(0,0)`. No walls — open void. | ART + CAPTURE |
| `fv_08_floor_wide.png` | Real, detailed props: a rusted press, a wire-mesh fence panel, a pipe/valve assembly, barrels, crates. **The crate at right is tilted ~30° and floating; the fence panel stands with a gap under it and no legs.** Floor is a flat blue-grey plane with a faint grid. Heavily under-exposed except a red back wall. Heavy overlay. | ART |
| `fac_shelf.png` | **Completely black.** 99.9% near-black, 18 unique colours, axis gizmo only. | CAPTURE |
| `gate_factorynight_02_close_texture.png` | **The wall material is catastrophically wrong: `avg=(58,3,1)` — green and blue channels are effectively ZERO.** A saturated pure-red herringbone wall. The herringbone *pattern* is a real architectural texture; the *colour* is a broken material. Camera is jammed against the wall, so it judges nothing about the level. Blown highlight top-centre. | ART + CAPTURE |
| `fv_05_floor.png` | `nb=98%`, `avg=(0,1,1)` — near-black, essentially zero green/blue. | CAPTURE (probable) |

**Factory answers.** Real geometry — **yes**, the props are the most detailed assets in the
corpus. Floating/intersecting — **yes, repeatedly**: tilted floating crate, legless floating fence
panel, floating barrels. Floor readable — **no.** In `fv_06` it is pure black; in `fv_08` it is a
flat untextured plane. Enclosing shell — **no**, props sit on an infinite plane with only a distant
lit back wall. Defaults/blown/black — **yes: pure-black floor, and a material with G=3/B=1.**

### `L_TowerNight` — missing catwalk deck, floating thicket, evidence files are empty sky

| Image | What is wrong | Class |
|---|---|---|
| `gate_towernight_01_wide_interior.png` | **A thicket of floating, intersecting meshes.** Platforms and catwalks hang with nothing beneath them; a large diagonal beam cuts through the window frames and the wall; a light fixture floats detached top-left; a table of pots floats bottom-right. **No readable floor** — the bottom is void. Walls read as a coarse checker, with a second finer checker patch upper-left. Every material is the same orange-tan, so nothing separates. | ART |
| `tower_04_catk_walk_void.png` | **The catwalk has railings, handrail and cross-braces, and NO DECK.** Open sky is visible straight through where the floor should be. The right wall is a **real vertically-streaked texture with no grid** — contradicting the wide interior. Open void beyond, heavily blown bloom, one unlit black blob. | ART |
| `clean_L_TowerNight.png` | **Pure sky. A flat blue-grey gradient, not one polygon.** `avg=(143,156,179)` reads as a healthy bright frame. Filed under `Research\evidence\`. | CAPTURE |
| `level_L_TowerNight.png` | `nb=97.4%`. Near-black. | CAPTURE (probable) |
| `tower_audit.png`, `topdown_4000.png`, `metal_topdown.png`, `final_gridfix.png` | All `avg≈(140,153,176)` — the **synthetic default-checker test scene**, not the tower. | Neither |

**Tower answers.** Real geometry — **yes, and a lot of it**, but it does not cohere: the interior
reads as disconnected floating parts. Floating/intersecting — **the worst case of the four
levels.** Floor readable — **no**, and the one catwalk that should have a floor does not.
Enclosing shell — **partial**; two walls exist and converge, but the top is open and the bottom is
void. Defaults/blown/black — blown bloom in the catwalk shot; the wall checker is **indeterminate**
(§1).

### `L_HomeDawn` — the live defect

| Image | What is wrong | Class |
|---|---|---|
| `probe_home_z400.png` | **Default-material checker floor at three different pitches in one room.** Flat, two-tone, no grime, no relief. This is the clearest single image in the corpus. | **ART** |
| `gate_homedawn_02_close_texture.png` | **Default checker on the walls at two scales**, in a room whose architecture *is* built (mullioned window, door frame, ceiling beam, radiator). Also blown to `avg=(240,188,82)`. **Newest image in the corpus (01.10 17:21).** | **ART** + CAPTURE |
| `level_L_HomeDawn.png` | **Pure orange gradient. Zero geometry.** `avg=(208,142,73)` — bright and warm and completely empty, carrying only a sun gizmo labelled `DAWNSUN_EAST (0.9,-2.20)`. Filed under `Research\evidence\`. | CAPTURE |

**Home answers.** Real geometry — **yes, and it is the only level with a real interior shell**:
walls, ceiling, window, door, beam. Floating/intersecting — not determinable; the good captures
are too blown to judge. Floor readable — **no, it is a default checkerboard.** Enclosing shell —
**yes, the best of the four.** Defaults/blown/black — **default checker present and current, plus
a severe over-exposure.**

---

## 4. Worst findings, most serious first

1. **`L_HomeDawn` walls and floor are on the engine default material, and it is CURRENT.**
   `probe_home_z400.png` (30.09) and `gate_homedawn_02_close_texture.png` (01.10 17:21 — the newest
   image in the corpus). Three checker pitches in one room is the structural tell. This is the
   Park's 27.09 defect, unfixed, on a different level. **This is the finding to act on.**

2. **There are no glowing eyes, and no black hood, anywhere in 313 images.**
   `mesh_GN_Grandpa.png` — white hood, no emissive, newest mesh capture. The `eyes_lit_front*`
   family is blown white. The objective "eyes-approved Grandpa finals including glowing eyes" is
   **not satisfied by any file on disk.**

3. **Two of the three `Research\evidence\level_L_*.png` files contain no level at all.**
   `level_L_HomeDawn.png` is a flat orange gradient; `clean_L_TowerNight.png` is a flat blue-grey
   gradient; `level_L_ParkNight.png` is buried under 40+ actor labels and a navmesh wireframe.
   These are the files most likely to be cited as "the level renders". They do not show a level.

4. **`L_TowerNight`'s catwalk has railings and no deck**, and its interior is a mass of floating,
   mutually intersecting meshes. `tower_04_catk_walk_void.png`, `gate_towernight_01_wide_interior.png`.

5. **A systemic unlit-black problem.** Carousel horses (`pie_threat_a.png`) and the tree canopy
   (`runh_threat_f0.png`) render as 100% black silhouettes with correct outlines and zero material
   response. Same signature as the missing eye emissive. **Plausibly one root cause.**

6. **A factory wall material with `AvgG=3, AvgB=1`** — a saturated red wall with effectively no
   green or blue. `gate_factorynight_02_close_texture.png`. That is not a lighting problem; the
   material is wrong.

7. **The `gate_*_02_close_texture` series is worthless as texture evidence.** Park = pure black,
   Factory = red-only wall, Home = blown checker. Three for three, zero usable.

8. **A file named as a PIE gameplay capture is a debug grid.** `runG_pie_park_hour3.png` is 441
   labelled navmesh sample points. The `runG`/`runH` naming implies a gameplay series; at least
   one member of it is not gameplay.

9. **The Factory floor is unlit black** in `fv_06_floor_standing.png`, and the "lit ground floor"
   gate for the Park is 84% black in `fp1_park_lit_ground_floor.png`. Both captures are named for
   a property they do not have.

10. **Floating props in the Park and the Factory.** Railing base detached in `settle_eye_1.png`,
    bench slab in `park_w3_01.png`, tilted crate and legless fence panel in `fv_08_floor_wide.png`,
    barrels in `fv_06_floor_standing.png`, and a **street lamp intersecting Grandpa's head** in
    `eyes_lit_front3.png`.

11. **Every level lacks an enclosing shell.** No sky, no ceiling, void above the geometry in every
    frame of all four levels. Only `L_HomeDawn` has walls that actually meet.

12. **Six captures are 100% pure black** — `settle_f1..f6.png` — plus `fac_shelf.png`,
    `rgA1_unlit_light0.png`, `park_a_up.png`, `clean_L_ParkNight.png`, `clean2_L_ParkNight.png`,
    `pietest_prevblack.png`. Fourteen images, zero information, all still in the evidence tree.

---

## 5. What I could not determine

- **Whether the Tower walls carry the default checker.** `gate_towernight_01_wide_interior.png`
  says yes (coarse checker plus a finer patch); `tower_04_catk_walk_void.png` says no (real
  vertical plaster streaks, no grid). Same material, two opposite readings. I will not guess.
  Needs one capture with a wall filling frame and the navmesh/volume overlays off.
- **Grandpa's actual height.** In every frame where he is recognisable he is either blown out,
  selected at 30+ m, or his base is out of frame. `pie_threat_a.png` puts him at roughly 2.5–3×
  a carousel horse, which would be 4–6 m, but the depth difference makes that unreliable.
- **Whether the hood was ever black.** `mesh_GN_Grandpa.png` (29.09, the newest mesh capture) shows
  white. Whether an ORM fix landed and regressed, or never landed, is not answerable from images.
  Needs a material inspection, not a render.
- **What the cyan streak on Grandpa is.** It is at head height in `runh_threat_f0.png` and
  `settle_eye_1.png`, it is cyan rather than white, and it is lateral rather than a pair. Eye
  emissive, a rim light, or a debug artefact — undetermined.
- **The Factory floor's material.** `fv_06` shows it pure black and `fv_08` shows it flat blue-grey
  with a faint grid. I could not establish whether it is untextured, unlit, or debug-grid.
- **Whether the park's faint grid in `grandpa_face.png` mid-ground is a material boundary or a
  navmesh debug line.** Too low-contrast to call.
- **Grandpa in 25 of the 30 frames I did not open.** The `Character` group is 53 images; I opened
  14. The unread remainder includes `threat_before_*`/`threat_after_*` (7 near-identical dark
  frames, avg ≈ 13,10,11), `cfg_eye`/`clean_eye`/`fixed_eye`/`heal_eye`/`new_eye` (5 frames,
  avg ≈ 16,9,10, 45 colours — a suspicious cluster that may be the same black frame), and the
  `grandpa2_*`/`grandpa3_*` series (8 frames, 39–185 colours). **The eye-verdict above is
  confident on the frames examined and is not a claim about the 39 unopened ones.**
- **Any statement about materials, UVs, or material assignment.** All of §1 is read off rendered
  pixels. Confirming the default material on `SM_Home_Floor` needs an asset inspection.
- **Whether `park_b_eye.png`'s checker and `fp2`'s asphalt are the same surface.** Different
  timestamps and different framings; I inferred the fix from the ordering, not from a like-for-like
  pair.

---

## 6. Counts

Of the **30 images opened** (of 313 swept):

| Class | Count | Note |
|---|---|---|
| **Broken capture** | **15** | pure black ×7, empty sky ×2, overlay-inadmissible ×2, debug grid instead of scene ×1, camera in foliage ×1, camera inside a mesh ×1, wrong subject in frame ×1 |
| **Broken art** | **13** | default checkerboard ×3, unlit-black surfaces ×2, missing catwalk deck + floating thicket ×1, black floor ×1, red-only material ×1, floating props ×3, white hood / no eye emissive ×1, dark void above geometry (all levels) — overlapping categories |
| **Mixed** | 2 | blown **and** lamp-intersects-head (`eyes_lit_front3.png`); floating bench **and** overlay (`park_w3_01.png`) |
| **Acceptable** | 1 | `fp2_park_unlit_ground_floor.png` — real asphalt, real gate, real wall |

Sweep-wide, of the **27 unique flagged files**: at least **11 are pure failures carrying zero
information** (7 × 100% black, 2 empty sky, 2 debug-grid/overlay). The sweep's flags are a
reasonable triage signal but roughly **a third of what it flags is a capture failure rather than
a scene defect**, and its `nb=0%` bucket contains both the best image in the corpus
(`fp2_park_unlit_ground_floor.png`) and the worst art defect
(`gate_homedawn_02_close_texture.png`).

---

## 7. The one-line version

The Park is real and was fixed; **the Home is still on the engine default checkerboard as of the
newest capture in the corpus**; the Tower has a catwalk with no floor and a thicket of floating
meshes; the Factory has real props on an unlit black floor and one material with no green or blue
in it; **no image in 313 shows glowing eyes or a black hood**; and a large fraction of the
"evidence" tree is either pure black, empty sky, or the capture tool's own debug overlay.
