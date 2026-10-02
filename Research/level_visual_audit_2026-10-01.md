# Level Visual Audit — what the renders actually show

**Pass type:** native-vision inspection of PNGs. Read-only; no editor, no build, no config touched.
**Date:** 2026-10-01
**Inputs:** `_staging\image_sweep.csv` (290 rows), `_staging\review\rv_*.png` (16), plus 29 full-size originals.
**Images opened:** 45.

## 0. Method, and the trap this pass had to avoid

The sweep's arithmetic was right every time it fired, but **the reason it fired was almost never the
reason the picture is bad**, and in 16 of 16 flagged *level* images the fault was the **capture**, not
the art. Meanwhile the three genuine art defects in the project sit in **unflagged** files with healthy
statistics.

Three concrete cases where the number and the image disagree:

| CSV said | The image actually is |
|---|---|
| `mesh_GN_Grandpa.png` `FLAT(91.5%)` | 91.5 % of the frame is **black background**. The subject is fine. **False positive.** |
| `park_b_eye.png` — *unflagged*, `AvgRGB(174,164,169)`, `Flat 7.7 %` | A carousel **intersecting a wall**, a **detached floating cylinder**, a **selected-actor wireframe**, and a **blown highlight**. Bright, statistically healthy, visually broken. |
| `tower_overview.png` — *unflagged*, `Flat 5 %`, 427 unique colours | **60 % covered by a blue debug grid and text labels** `*(8,-8)` … `PLAYERSTART_TOWER @(3,4,0)`. The best-materialled frame in the project, unusable as a render. |

Two of the four `eyes_lit_front*` frames and **four of the `grandpa_*` frames are not character shots at
all** — they are park vistas. `Group=Character` in the CSV is derived from the filename prefix, and the
prefixes lie.

---

## 1. Flagged-image table

`A` = the image cannot be used as evidence of the art. `C` = contaminated by editor debug overlays but
the geometry underneath is readable. `ART` = the fault is in the level.

### Park (9 flagged)

| Image | Group | What is wrong | Fault |
|---|---|---|---|
| `clean_L_ParkNight.png` | Park | 100 % black. Only content is a white text label and the axis gizmo. **Committed evidence.** | **A** — capture |
| `clean2_L_ParkNight.png` | Park | 100 % black, second white text label. Also committed. | **A** — capture |
| `park_aaa_mcp_wide.png` | Park | 100 % flat, uniform near-black. Nothing in frame but the axis gizmo. | **A** — capture |
| `parkwall_wide.png` | Park | 99.9 % flat. Black frame with a **mouse cursor arrow** mid-screen — an editor viewport with nothing in it. | **A** — capture |
| `park_a_up.png` | Park | 99.9 % black. One thin vertical orange line (a lamp post edge-on). Camera pointing at sky. | **A** — capture |
| `gateshot_park.png` | Park | 97.3 % black. One orange lit wedge in the upper-right corner; the other 96 % is void. | **A** — capture |
| `gate_parknight_02_close_texture.png` | Park | 94.5 % near-black / 99.8 % flat. A faint ground grid, an `ORIGIN` annotation and one lamp streak are all that survive. **Committed evidence.** Nothing about any texture is visible. | **A** — capture |
| `runG_pie_park_hour3.png` | Park | Not a render. A **blue wireframe grid of labelled points** `*(24,-16)`…`*(28,8)` plus a red axis line and the text `…P_LIGHT R=21 -Z1.8)`. A light-debug show-flag was left on in a 360 s PIE capture. **Zero level geometry.** | **A** — capture |
| `fp1_park_lit_ground_floor.png` | Park | Geometry *is* there (lit ground, a wall, a gate) but a **blue horizontal debug line spans the entire frame** and a **red diagonal debug line** crosses it. | **C** — capture |

### Factory (5 flagged)

| Image | Group | What is wrong | Fault |
|---|---|---|---|
| `fac_shelf.png` | Factory | **100 % black**, confirmed against the full-size original. Review copy renders white — that is a viewer artefact, the file is black. | **A** — capture |
| `fv_05_floor.png` | Factory | Not a render. A **navmesh wireframe grid** floating in void with red/green axis lines. Named "floor"; it shows no floor. Also committed as evidence. | **A** — capture |
| `rgA1_unlit_light0.png` | Factory | 99.9 % black. A handful of white hatch lines jammed into the top-right corner — camera aimed into the void. | **A** — capture |
| `fac_03_tasklight.png` | Factory | Real interior (ceiling structure, red lamps) crossed by a **blue vertical debug line and two yellow diagonals**. | **C** — capture |
| `fac_machines.png` | Factory | Real interior, symmetric, but a **selected actor's yellow wireframe box** sits dead centre of frame. | **C** — capture |

### Tower (1 flagged)

| Image | Group | What is wrong | Fault |
|---|---|---|---|
| `level_L_TowerNight.png` | Tower | **Zero rendered geometry.** A dark void with ~45 text labels listing actor names and coordinates: `SM_TOWER_SHAFTSHELL @(0,0,10)`, `TOWER_KIT_CABLE_Z2`, `LAMP_Z5A`, `TZ_SHAFT`, `NAVMESHBOUND_VOLUME_TOWER`, `TOWER_VENT_Z2`… **The Tower's only committed level render is an actor-name list.** | **A** — capture |

### Home (0 flagged) — see §3. The art defects here are the worst in the project and the sweep passed them.

### Character (1 flagged)

| Image | Group | What is wrong | Fault |
|---|---|---|---|
| `mesh_GN_Grandpa.png` | Character | Grandpa renders. The `FLAT(91.5%)` flag is the **black background** — sweep false positive. Real defect: the hood and cloak render **pale white/light grey**, not black. No eye glow at this size. | **ART** |

### Unflagged images that are broken anyway

| Image | Group | What is wrong | Fault |
|---|---|---|---|
| `cfg_eye.png` | Character | **Empty frame** — a maroon void with an orange volume wireframe and one white dot. Passed the sweep only because it is dark-*brown*, not black. | **A** — capture |
| `eyes_lit_front.png` | Character | **Blown to pure white** across the centre 60 %. No face. | **A** — capture |
| `eyes_lit_front2.png` | Character | **Blown to white** again, plus a stippled half-res column. | **A** — capture |
| `grandpa_med.png` | Character | **No character.** Park promenade vista. | **A** — capture (mis-filed) |
| `grandpa_face.png` | Character | **No character.** Same promenade, same framing. | **A** — capture (mis-filed) |
| `grandpa_close.png` | Character | **No character.** Same promenade. | **A** — capture (mis-filed) |
| `grandpa3_e4.png` | Character | **No character.** Same promenade. | **A** — capture (mis-filed) |
| `eyes_lit_front3.png` | Character | **No character.** Park vista with a lamp vista. Correctly exposed — and empty of the subject. | **A** — capture (mis-filed) |
| `park_b_eye.png` | Park | Carousel **clipping through a wall**, a **floating detached cylinder**, a selected-actor box, a blown highlight. | **C** + ART |
| `tower_overview.png` | Tower | Debug grid + `PLAYERSTART_TOWER` labels over 60 % of frame. | **C** — capture |
| `gn_home_start_floor.png` | Home | Blue navmesh grid + two orange volume boxes + a **blown white specular streak** on the floor. | **C** — capture |

---

## 2. Park — `L_ParkNight`

**Verdict: the most atmospheric level in the project, and the one with the worst evidence hygiene.**

**Readable baseline: `gn_park_start.png`.** A real asphalt/concrete plane with visible fine aggregate, a
correct horizon at ~164 cm eye height, a dark maroon night sky, and a foliage clump. This frame alone
proves the park's ground is real, textured, and at plausible scale.

**Also good:** `eyes_lit_front3.png` reads as a genuinely atmospheric night — gazebo with columns and
railing, a railed walkway, **two Soviet double-bulb street lamps** correctly sized against the ground,
a balustrade fence, a large blue-grey plane to a clean horizon. Warm orange lamps against cold ground.
This is deliberate and it works.

### Defects I can see

1. **Debug overlays are baked into the evidence set, systematically.** Orange volume-bounds boxes,
   blue navmesh grids, red hairline **spline curves** and yellow selection wireframes appear in
   `gn_park_start.png`, `fp2_park_unlit_ground_floor.png`, `fp1_park_lit_ground_floor.png`,
   `fp2`'s blue horizontal line, `gate_parknight_04_exterior.png`, `grandpa_med.png`,
   `grandpa_face.png`, `grandpa_close.png`, `grandpa3_e4.png`, `eyes_lit_front3.png`,
   `park_b_eye.png`, `runG_pie_park_hour3.png`. **Every "wide interior / ground floor" park capture I
   opened is contaminated.** The `ORIGIN(0,0)` text annotation is baked into at least
   `gate_parknight_04_exterior.png` and `gate_parknight_02_close_texture.png`.
2. **The ground plane ends in mid-air.** In `grandpa_med.png`, `grandpa_face.png`, `grandpa_close.png`
   and `gate_parknight_04_exterior.png` the blue-grey plane **stops in a hard straight line with black
   void above it**. It does not reach the horizon. In `grandpa3_e4.png` and `settle_eye_1.png` the same
   edge is visible. **This is a world-edge / void leak, and it is the most visible structural defect in
   the park.**
3. **A human-scale light-bulb prop stands on the walkway.** `eyes_lit_front3.png`, centre
   (x≈690–800): a **light-bulb mesh** — sphere on a ribbed cylindrical base — floating at roughly
   chest height on the promenade, beside a white draped shape and a speckled strip. The two real street
   lamps behind it are small and on tall posts. **A bulb at body scale in the middle of the path is a
   scale/placement defect**, not a light.
4. **Carousel geometry intersects the wall.** `park_b_eye.png`: the carousel roof, its rim blocks and
   its railed platform **pass through a large pale wall plane**; the support legs are hidden inside it.
   The wall also carries a **blown-out warm highlight** upper-left.
5. **A detached floating cylinder.** `park_b_eye.png`, far right (x≈1370–1450) — an untextured grey
   cylinder hanging in the air, clear of both the wall and the ground.
6. **A very pale, low-contrast material cast.** `park_b_eye.png` averages (174,164,169) — a washed-out
   desaturated pink-white. Against the deep-orange park captures this reads as a **different, flatter
   lighting state**, not a deliberate grade.
7. **No wetness.** The setting is "rain-soaked". Across `gn_park_start.png`, `grandpa_med.png`,
   `runh_threat_f0.png` and `settle_eye_1.png` the ground is **dry matte**. No puddle, no specular
   sheen, no reflection of the lamps. This is an art gap, not a capture artefact.
8. **The park start is an empty lot.** `gn_park_start.png` — the authored start position shows a
   ground plane, one small foliage clump, and **nothing else**. No props, no path furniture in view.

### Is the ground readable?

Yes. `gn_park_start.png` and `fp2_park_unlit_ground_floor.png` both show genuine aggregate texture. A
**faint regular seam grid is visible** in `gn_park_start.png` and `grandpa_med.png` — present but
subtle; not the dominant read.

### Enclosing shell?

No, and correctly so — it is an outdoor park. But the **ground plane's far edge against black** is the
artifact that reads as "open to void" in six frames.

---

## 3. Factory — `L_FactoryNight`

**Verdict: the most completely built level. Best enclosing shell, most props, best lighting intent.**

**Readable baselines: `fac_01_hall.png` and `fac_04_wallref.png`.** `fac_01_hall.png` shows a real
industrial interior: a square column on a black plinth, red-lit machinery and crates, a **red tool
cart** standing on the floor, a mezzanine with railings at left, a ceiling dense with pipe and duct,
warm amber spill. **The red + amber cast is deliberate and correct for the game.**

`fac_04_wallref.png` shows a long industrial wall running to a vanishing point, with corrugated ribs
and a repeating row of window openings, a roof canopy, and a real **staircase with treads** at
bottom-right. **Factory has an enclosing shell — wall, roof, windows, stairs.**

### Defects I can see

1. **The floor is an untextured flat plane.** In `fac_01_hall.png` the entire floor is a **uniform dark
   slate-blue with no texture whatsoever**, while the ceiling above it is dirty and textured. **The
   factory floor material is missing or untextured while the walls and ceiling have materials.** Note
   the honest complication: a blue debug grid is drawn over that floor, so part of what reads as
   "pattern" is the overlay. But the floor between the grid lines is flat and featureless.
2. **A selected-actor wireframe box sits in the centre of `fac_machines.png`**, and `fac_03_tasklight.png`
   is crossed by a blue line and two yellow diagonals. Same debug-overlay disease as Park.
3. **Blue navmesh debug grids cover the lower half of `fac_04_wallref.png`**, with green and red axis
   lines and an `ORIGIN(0,0)` annotation.
4. **Vertical streaking on the long wall.** `fac_04_wallref.png` — the corrugation material smears
   vertically rather than reading as ribs. Reads as a stretched or wrong-scaled texture.
5. **The floor does not read as reflective.** For a wet leather factory the floor is dry matte.

### Is the floor readable?

**No.** It is the one surface in the best-built level that carries no art. Everything else reads.

---

## 4. Tower — `L_TowerNight`

**Verdict: the best-built geometry in the project, and its only committed render is an empty text list.**

**Readable baseline: `tower_overview.png`** — *if you can see past the debug grid.* It shows a timber
structural frame in warm orange-brown (beams, joists, posts), a ridged roof deck, a **glazed skylight
panel** upper-right, a **brick pillar** with individually visible course lines down the centre, and
**pale plaster** filling the gaps between the timbers. **No checkerboard here. Real materials on every
visible surface.** This is the proof that the checkerboard below is *not* a global capture mode.

**Also strong: `gate_towernight_01_wide_interior.png` and `tow_04_wide.png`** — a shaft interior with a
central column, **catwalks, railings, a stair, a ladder, grating platforms and machinery**, all
properly shaded dark rust-brown. **The Tower's railings and ladder read at correct human scale against
a 164 cm capsule.** Tower's scale is fine.

### Defects I can see

1. **A hard-edged checkerboard on the large flat wall planes.** In `tow_04_wide.png` and
   `gate_towernight_01_wide_interior.png` the **two side walls are a tan/cream checkerboard** while
   every piece of structural geometry is correctly materialled. The checker **tiles at a different
   density on each surface** (left wall ≈ 60–90 px squares, back wall ≈ 48 px, ceiling ≈ 30 px) — the
   signature of the **engine default material on unscaled UVs**. I am calling this an **art defect
   (missing material on those planes)**; see §8 for the one alternative reading I cannot exclude.
2. **`tower_overview.png` is buried under debug.** A blue wireframe grid over the whole frame, a red
   vertical axis, a green line, a yellow diagonal, and text labels `*(8,-8)`…`*(4,8)`,
   `LAMP_Z1 @(3,0,6)`, `PLAYERSTART_TOWER @(3,4,0)`. **The one frame that proves Tower is properly
   materialled cannot be shown as art.**
3. **`level_L_TowerNight.png` — zero rendered geometry.** The only committed Tower level render is a
   list of actor names over a void (§1).
4. **Severe over-exposure in `tow_04_wide.png`.** AvgRGB (172,97,29). A blown white-orange light smear
   upper-left, large regions at full white-orange, and the whole frame washed to saturated tan.
5. **A row of soft round orange discs across the middle** (`tow_04_wide.png` x≈600–1000, y≈390–520;
   repeated in `gate_towernight_01_wide_interior.png`) — roughly ten overlapping soft circles in a
   horizontal band. That reads as a **bloom/lens artefact or a light-sprite texture**, not geometry.
6. **An editor gizmo floating in the scene** — a blue/teal diamond icon at (x≈845–890, y≈300–330) in
   `tow_04_wide.png`.

### Is the floor readable?

The Tower is a vertical level; there is no single ground floor in these frames. Surfaces that *are*
visible read correctly except the two checkerboard walls.

### Enclosing shell?

Yes — shaft walls, catwalks, roof structure, glazing.

---

## 5. Home — `L_HomeDawn`

**Verdict: the worst level in the project, and the sweep passed every one of its images.**

Nothing in Home is flagged. Home is where the art is worst.

**Readable baseline: `home_02_interior.png` (= `gate_homedawn_01_wide_interior.png`, byte-identical
scene).**

### Defects I can see

1. **Every wall and the ceiling are a tan/orange CHECKERBOARD.** `home_02_interior.png`,
   `gate_homedawn_01_wide_interior.png`, `home_01_curtain.png`. Large hard-edged squares, tiling at a
   **different density on each surface**. **This is the engine default material: no art texture is
   assigned to any interior surface of `L_HomeDawn`.**
2. **The level is an empty box.** The frame is ~80 % one flat wall. **No furniture, no doors, no
   windows, no props, no stairs visible.** `home_01_curtain.png` — named for a curtain — shows a wall
   of checkerboard and nothing else. AGENTS.md's "partially built" understates it: the interior shell
   carries no materials at all.
3. **The floor is a different, worse thing again.** `gn_home_start_floor.png`: the floor shows a
   **magnified pixelated checkerboard/dither** across its whole surface — the same fallback at even
   lower resolution than the walls.
4. **A long dark blade-shaped mesh lies half-buried in the floor** in `gn_home_start_floor.png`,
   running from bottom-centre to (x≈700, y≈205), pointed at the top, ~40 px wide. Symmetric, flat,
   intersecting the floor plane. **A mis-placed or z-fighting prop.**
5. **A hard blown white specular streak** on the floor at (x≈690–710, y≈300–450).
6. **The entire level is over-exposed.** AvgRGB (211,127,35) on `home_02_interior.png`,
   (208,125,35) on `gate_homedawn_01_wide_interior.png`, (240,188,82) on
   `gate_homedawn_02_close_texture.png`. The ceiling light is a blown smear and the whole frame is a
   saturated orange wash with no shadow detail.
7. **`gn_home_start_floor.png` is under a blue navmesh grid, two orange volume boxes and a blue
   gizmo.**
8. **One capture, four filenames.** `home_02_interior.png` and `gate_homedawn_01_wide_interior.png` are
   the same shot. The "gate" render set is one image repeated.

### Enclosing shell?

A box — left wall, back wall, right return, ceiling, and a sliver of floor. It encloses; it is simply
untextured and empty.

---

## 6. Character — Grandpa and the eyes

### Is Grandpa visible?

**Yes, in three images. Readably in only one.**

- **`mesh_GN_Grandpa.png` — the only clean full-body render.** Grandpa is visible: thin endoskeleton
  limbs, a draped cloak, a pale face with discernible features, against black. This is the one asset
  shot that shows what he actually is. **The cloak and hood render pale white/light grey, not black** —
  the design calls for a black hood, and as rendered he reads as a white-shrouded figure.
- **`runh_threat_f0.png` — Grandpa in-level, and this is the important one.** A 360 s PIE night on the
  park: a genuinely good frame (textured asphalt, a dark canopy upper-left, and an **excellent bare
  branched tree** at centre-right with individual twigs). Grandpa stands at (x≈570–620, y≈340–425) —
  **~50 × 85 px, 15–20 m out, inside a white/red wireframe capsule gizmo with a blue annotation arrow.**
  He is a pale smudge. **No face. No eyes.**
- **`threat_before_a1.png` / `threat_after_a1.png` — the only frames that name him.** The on-screen
  annotation reads `GN_GRANDPA_THREAT @(0,0,1)`. A dark hooded silhouette with a rounded cowl, pale
  hands visible at (x≈650–700) and (x≈790–830), and a **white wireframe capsule drawn over his head and
  torso** — an editor gizmo. **The face is solid black. No eyes. No glow.**
- `settle_eye_1.png` — Grandpa is the **~40 × 70 px dark capsule at (x≈1095–1135, y≈215–285)**,
  15–20 m out on the open ground. Unreadable.
- `pie_threat_a.png` — **no character.** Carousel interior; an orange humanoid shape sits at the
  extreme right edge (x≈1470–1520) which I cannot confirm is Grandpa rather than a prop.
- `eyes_closeup_a1.png` — the character is a **black silhouette with a white wireframe sphere drawn
  around its head** (x≈840–1070, y≈165–320). No face.

### Do the emissive eyes glow?

**No. In no image on disk do the eyes read as glowing. This objective is unfulfilled in the committed
visual evidence.**

- **`mat_GN_Face.png` is the decisive negative.** The face-material preview, 256×256, is a **shiny
  pale-pink ovoid with two specular streaks and a thin dark arc at the crown**. There are **no eyes** —
  no sockets, no sclera, no pupils, no iris geometry. **No nose, no mouth, no jaw line.** It is a
  featureless glossy dome. Neither the "white eyes without pupils" nor the "over-long jaw" is present.
- `eyes_lit_front.png` (AvgRGB 200,197,196) and `eyes_lit_front2.png` (117,113,112) — the two dedicated
  "glowing eyes" shots — are **blown to pure white**. A light source sits at or immediately in front of
  the camera. You cannot see a face, let alone eyes. **These are the frames that were supposed to prove
  the objective and they prove nothing.**
- `eyes_lit_front3.png` (60,53,55) is the only member of that family exposed correctly — and it contains
  **no character at all**.
- `threat_before_a1` / `threat_after_a1`, `runh_threat_f0`, `settle_eye_1`, `eyes_closeup_a1`: the face
  region is black in every one. **No emission is visible anywhere.**

### The before/after pair shows nothing

`threat_before_a1.png` and `threat_after_a1.png` are **visually near-identical** — same label, same
gizmo, same black face, same framing. NearBlack 65.2 % → 64.2 %, Flat 77.1 % → 77.0 %. **Whatever
change the "after" frame was taken to document is not visible in the images.** If those two were the
receipt for a face-material fix, they are not evidence of one.

### `cfg_eye.png` — the config eye-height shot is empty

A maroon void, one orange volume wireframe, one white dot, `Flat 50 %`. It passed the sweep because it
is dark *brown* rather than black — a reminder that `NearBlackPct` is a luma test, not an emptiness
test.

---

## 7. Worst findings, most serious first

1. **`mat_GN_Face.png` — the antagonist's face material is a featureless glossy dome. No eyes, no nose,
   no mouth, no jaw.** Combined with finding 2, the "eyes-approved Grandpa finals including glowing eyes"
   objective has **no supporting image anywhere on disk**.
2. **`eyes_lit_front.png` and `eyes_lit_front2.png` are blown to pure white.** The two frames that were
   meant to demonstrate glowing eyes are unusable. The third (`eyes_lit_front3.png`) is correctly
   exposed and contains no character. **The entire eyes-verification family fails.**
3. **In-level Grandpa is never readable.** Best case `runh_threat_f0.png`: 50 px tall, 20 m away, inside
   a wireframe gizmo. `threat_before/after_a1.png`: black face. **The face is black in every in-level
   frame.**
4. **`level_L_TowerNight.png` — the Tower's only committed level render is ~45 text labels over an empty
   void, with zero rendered geometry.**
5. **`L_HomeDawn` has no interior materials at all.** Every wall and ceiling surface is the default
   checkerboard (`home_02_interior.png`, `gate_homedawn_01_wide_interior.png`, `home_01_curtain.png`),
   the floor is a lower-resolution dither of the same, and the level is an empty box.
6. **`gate_parknight_02_close_texture.png` is committed project evidence and is 94.5 % near-black /
   99.8 % flat.** Nothing about any texture is visible in it. **`clean_L_ParkNight.png`,
   `clean2_L_ParkNight.png` and `fv_05_floor.png` are in the same state** — `fv_05_floor.png` is a
   navmesh wireframe, `clean*` are 100 % black with only a text label.
7. **Factory's floor carries no texture** (`fac_01_hall.png`) while its walls and ceiling do.
8. **Park's ground plane ends in mid-air against black void** in six frames (`grandpa_med.png`,
   `grandpa_face.png`, `grandpa_close.png`, `grandpa3_e4.png`, `gate_parknight_04_exterior.png`,
   `settle_eye_1.png`).
9. **A human-scale light-bulb prop stands on the park walkway** (`eyes_lit_front3.png`).
10. **Debug overlays are baked into the evidence set across every level** — orange volume boxes, blue
    navmesh grids, red spline curves, yellow selection wireframes, `ORIGIN(0,0)` text, in Park, Factory,
    Tower and Home captures alike.
11. **`park_b_eye.png`: carousel clipping through a wall, a floating detached cylinder, a blown
    highlight.** Statistically the healthiest frame in the Park set.
12. **Tower and Home are heavily over-exposed** (AvgRGB up to (240,188,82)), and `tow_04_wide.png` has a
    band of soft circular bloom artefacts plus a gizmo floating in the scene.
13. **`Group=Character` is unreliable** — `grandpa_med/face/close/grandpa3_e4/eyes_lit_front3` contain no
    character. Anyone auditing by CSV group will draw false conclusions.
14. **Park has no wetness anywhere** despite the rain-soaked setting.

---

## 8. What I could not determine from the images

- **Whether the checkerboard is a missing material or a capture diagnostic mode.** My reading is
  **missing material on those specific planes**, because (a) the tile density differs per surface, (b)
  it is absent in `tower_overview.png` where real materials show, and (c) Park and Factory never show
  it. But I cannot rule out a show-flag or material-preview mode active for that capture session. **A
  single lit editor render of `L_HomeDawn` would settle it in one shot.**
- **Whether the blue/green/red grid overlays are navmesh, light-attenuation, or spline debug.** I can
  see them; I cannot tell which visualisation each is from a PNG.
- **Whether the Tree/Hall ceiling is genuinely untextured or merely very dark.** Factory's floor is
  dark enough that a subtle material could be hiding in it.
- **Whether `pie_threat_a.png`'s orange figure at the right edge is Grandpa.** It is 50 px wide at the
  frame border.
- **The Tower's scale question is still open.** `tower_overview.png` annotates `PLAYERSTART_TOWER
   @(3,4,0)` at **z = 0**, and the camera sits up inside the roof structure. That is *consistent with*
   AGENTS.md §2.4's contradiction between a recorded bake band of z 280–2210 and a ground floor at z 0,
   but **an image cannot adjudicate a navmesh bake.**
- **Anything about the `antag.png` provenance, audio, or VLM/eye-approval provenance.** Out of scope for
  a PNG pass.
- **Whether `threat_before_a1` → `threat_after_a1` were meant to show a change.** If they were, the
  change is not in the pixels.
- **Park's 36 m × 32 m extent and the metre/centimetre scale rule (§2.2).** I could confirm the street
  lamps and railings are plausible against a 164 cm capsule, but **no frame shows the player capsule
  next to park geometry**, so the park's actor scale is not verified by this pass.
- **Total set health.** I opened 45 of 290 rows. The 8 `UNKNOWN`-group near-black captures
  (`settle_f1..f6`, `pietest_prevblack`, `runL_death_ui`) and the 7 UI frames were not reviewed; the
  UI findings in AGENTS.md §4.1 were not re-verified here.

---

## 9. Counts

Over the 45 images opened:

| | Count |
|---|---|
| **Broken captures — unusable as evidence of the art** | **16** |
| **Contaminated captures — debug overlays present, geometry underneath readable** | **7** |
| **Images showing a genuine ART defect** | **4 levels affected** (Home materials, Tower materials, Factory floor, Park props/scale) + `mesh_GN_Grandpa.png` cloak + `mat_GN_Face.png` face |
| Levels with a usable visual baseline | **4 of 4** (Park `gn_park_start.png`, Factory `fac_01_hall.png`, Tower `tower_overview.png`*, Home `home_02_interior.png`) |
| Levels whose only committed `level_*` evidence is unusable | **2** — Tower (`level_L_TowerNight.png`), and effectively Park (`clean_L_ParkNight.png`, `clean2_L_ParkNight.png`, `gate_parknight_02_close_texture.png`) |

\* contaminated by a debug grid; see finding 10.

**The single sentence:** every image the sweep flagged in a level group was a *capture* failure and not
an *art* failure — and the four real art defects (Home's missing materials, Tower's two checkerboard
walls, Factory's untextured floor, Park's floating bulb prop and void-terminated ground) all sit in
files the sweep passed.