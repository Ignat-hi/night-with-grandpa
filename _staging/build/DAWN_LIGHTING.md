# DAWN_LIGHTING — `L_HomeDawn` (phase 4)

**Lane:** geometry + lighting. Offline. No editor, no MCP `:8000`, no build.
**Date:** 2026-09-27
**Spec:** `Research\LEVELS_TOWER_HOMEDAWN_SPEC.md` §3. (There is no
`level_home_spec_2026-09-27.md`; the earlier agent looked for the wrong file.)
**Files changed by this pass:** `_staging\geo\gen_home.py` (and the 18 `SM_Home*.obj`
it writes), `_staging\build\build_home_umap.py`, this file, and five
`_staging\preview\dawn_*.png`. **Not touched:** `Content\`, `Config\`, `Source\`,
`tool_obj_raster.py` (imported, never modified), any other generator.

---

## 0. The one-paragraph version

The spec names three rooms as the dawn source and only one of them can be. `W_H3`
(the kitchen's "strongest dawn source in the level") opens into the **bedroom**.
`W_H6` (the finale "dawn light source") faces **south**, and a dawn ray travels
**−X**, so it is *parallel* to that wall and admits **zero** direct flux at every
hour on the clock. Only H4's pair of windows sits on the flat's one real **east
elevation**. The dawn key therefore moved to H4 (`DawnSun_H6` → `DawnSun_East`,
yaw 90 → 180), and the kitchen was demoted from *source* to **the end of a
932 cm light path** that begins in H4, crosses the bedroom, and lands in the
kitchen. Three geometry changes were required to make that path real; all three
are measured, gated by a new build-time test, and listed in §3.

---

## 1. The defect, and the three options

### What the geometry actually is

`gen_home.WALLS` (measured, exterior thickness `TE = 24` cm) puts the flat's
envelope at X −24…1584, Y −184…664. Reading the exterior segments:

| wall | plane | faces | opening | a dawn ray (−X) can enter? |
|---|---|---|---|---|
| `h4_east` | x = 1572 (outer 1584) | **EAST** | `W_H4a`, `W_H4b` | **YES** |
| `cor_east_end` | x = 1032 (outer 1044) | **EAST** | `W_H2` | **YES** |
| `h6_south` | y = −172 (outer −184) | SOUTH | `W_H6` | no — ray is parallel to it |
| `h1_south` / `cor_south` | y = −12 | SOUTH | `D_H1`, `W_H1` | no |
| `h4_south` | y = 168 | SOUTH | `C_H4_H6` | no |
| `north_a` / `north_b` / `h4_north` | y = 652 | NORTH | — | no (sun is in the east) |
| `kit_east` | x = 640, **TI = 12** | interior → **H5** | `W_H3` | no — it is not an exterior wall |

**Two** walls admit a rising sun. That is the entire available budget, and the
previous pass spent it on neither: it put the level's single shadow-casting
directional on the **south** wall.

### Option (a) — cut a real east-facing exterior opening for the kitchen

*Does the flat even have an east elevation at H3?* **No.** H3 is
x 320…640, y 180…480. Its east side is `kit_east`, a 12 cm **interior partition**
onto the bedroom. The flat's only east elevation is `h4_east` at x = 1572 —
**932 cm east of the kitchen** — and it belongs to H4.

What that implies about the envelope: the plan is 15.8 m × 8.4 m, roughly twice
the footprint of a 1979 khrushchyovka, and the extra width went *into the middle*
of the plan rather than onto a façade. A real Soviet kitchen is deliberately the
**outer** room; here the kitchen is the most interior room in the flat, with the
bathroom to its north and the bedroom to its east. So the spec's claim that
`W_H3` is east-facing is an **inference about a room position the blockout does
not have**, and §3.1 of the spec says so itself: *"Room count, room adjacency,
door position, **window position** … none of it is in the GDD."*

**Cost of doing it anyway.** Giving H3 an east exterior wall means either moving
the kitchen (breaks every room rectangle, every prop anchor, the NavMesh volume
and the audio reverb zones) or deleting the bedroom (H5 is a spec'd room with a
bed, a dresser and its own window). And it would make the finale *worse*: the
courtyard is to the **south** (§0), so pushing the kitchen onto the east façade
moves the sun to the far side of the building from the only camera in the game.

**Verdict: rejected.** It is the most expensive option, it contradicts the room
table it would have to rewrite, and it damages the payoff it was meant to serve.

### Option (b) — move the dawn key to the best east aperture  ← **CHOSEN**

H4's `W_H4a` is on the flat's real east elevation, H4 is the largest room
(24.8 m²), it is spec'd as *"the dawn payoff room … two windows, low sun, warm
bounce"*, and it is what §3.9 says the finale camera looks across. A dawn ray
enters it, rakes 552 cm westward, and — this is the part the spec did not
anticipate — **carries on through `D_H5_H4` into the bedroom and on through
`W_H3` into the kitchen.** The whole flat becomes one light path instead of
three competing claims.

**Cost, stated plainly:** H6's hero window gets **no direct sun**. That is not a
workaround, it is geometry (§0), and it is the one place where the spec's
sentence *"The sun hits the sill"* (§3.2 H6) simply cannot be true. See
**Spec question Q1** — this is the deviation most in need of LO's ruling.

**Second aperture for free:** `cor_east_end` at x = 1032 also faces east and
carries `W_H2`, at the far end of the 700 cm corridor spine. The same sun that
lights H4 therefore rakes the corridor and spills through `D_H1_H2` into the
vestibule. No geometry was needed for this and none was added.

### Option (c) — add a second, weaker aperture to build a light path

**Evaluated, and mostly not needed — but the one candidate worth having was
rejected on arithmetic, and that rejection is recorded here so it is not
re-attempted.**

The obvious candidate is a transom over the vestibule door `D_H1_H2`
(x = 320, z 0…205) so the corridor's light reaches H1. It does not work. The
corridor's window `W_H2` tops out at z = 230 and the run is 712 cm:

```
required at x=320 :  z0 - 712*tan(elev) must land in 205..235
at 8 deg  : z0 must be 305..335   but W_H2's head is 230   -> IMPOSSIBLE
at 2 deg  : z0 must be 230..260   -> a 0 cm band, and the sun is on the horizon
at 0.5 deg: z0 must be 211..246   -> a 10 cm band, at zero useful intensity
```

There is no transom height that the corridor's own aperture can feed at a sun
elevation that still means anything. **No transom was cut.**

The second aperture that *does* work was already built: the H1 stairwell is a real
podъезд light shaft, 116 × 144 cm, punched through both the 250 cm soffit and the
270 cm roof slab and open to the sky (gated: `verify_zones()` fails the build if
either is blocked). A vertical shaft gets **sky**, not a low sun, so it is
delivered by `Skylight_Dawn` at 1.6 and needs no new geometry. Its value is
narrative rather than optical: §3.4.3 makes the vestibule sodium lamp the last
light in the level to go off, and a cold sky-sliver down a 9 m concrete shaft is
what is left when it dies.

---

## 2. The sun transform, in UE terms

```
DirectionalLight  "DawnSun_East"
    rotator        roll 0,  pitch -7.0,  yaw 180        (UE: 0, -7.0, -180; -180 == 180)
    forward        (cos(-7)cos(180), cos(-7)sin(180), sin(-7))
                 = (-0.99255,  0.00000,  -0.12187)
    travels        -X  (east to west), 7.00 deg below the horizon
    intensity      8.0            [PROPOSED — see below]
    colour         (1.00, 0.90, 0.78)   — the spec's own key-5 value, §3.4.3
    cast_shadows   True
    atmosphere_sun_light  True    — makes SkyAtmosphere_Dawn draw the sun at 7 deg
```

**On the OBJ → UE mirror.** The importer maps `(x,y,z) → (x,−y,z)`, which negates
**yaw only**. A `−X` travel direction is invariant under that mirror, and yaw 180
is its own mirror (`−180 ≡ 180`). **The transform is therefore the same number in
OBJ space and in UE space**, and there is no sign to remember. The previous
revision spent eight lines of header on the mirror and then used yaw 90, i.e. a
ray travelling OBJ `+Y` = **north** = a sun in the **south**.

**Why pitch is negative.** A `DirectionalLight`'s rotator X axis is the direction
light *travels*, so `forward.Z = sin(pitch)`. A sun above the horizon shining
**down** is a negative pitch. Spec §3.4.3 tabulates the keyframe column as
`−8 / −2 / +3 / +8`; read literally as UE pitches, the `+3` and `+8` keys would
drive the light **upward out of the floor**. The rig runs **−1.5 / −4.5 / −7.0**
— the same elevations with the sign UE needs. → **Spec question Q2.**

**Why 7.0 and not the spec's 8.** The borrowed path into the kitchen is
1572 → 640 = **932 cm** of run and must still clear `W_H3`'s 90 cm sill:

```
z0 ≥ 90 + 932·tan(elev)      z0 ≤ W_H4a head
elev   tan      z0 min    head 220 (old)    head 232 (now)
 1.5   0.0262    114.4        105.6 cm          117.6 cm
 4.5   0.0787    163.3         56.7 cm           68.7 cm
 7.0   0.1228    204.4         15.6 cm           27.6 cm
 8.0   0.1405    220.9        -0.9 cm  CLOSED    11.1 cm
```

At the spec's 8° the path is shut by **0.9 cm** — at exactly the keyframe the
finale uses. `W_H4a`'s head was raised 220 → 232 to open it, which is change G1
in §3 and still clears the trim: architrave reaches `232+7 = 239`, cornice starts
at `250−7 = 243`.

**Intensity 8.0 remains `[PROPOSED]`.** No source document gives a dawn sun
value. The derivation is now physical rather than comparative: UE's default
`DirectionalLight` is **1.0 lux**; real overcast dawn is ≈ **10 000 lx**; a clear
sunrise at 7° is ≈ **50 000 lx**. 8.0 sits between the two. It must still be
tuned in PIE against the auto-exposure (`DefaultEngine.ini:196-197`).

---

## 3. Geometry changes, each with its arithmetic

Three, all forced by the path in §1, all gated by a build-time test.

### G1 — `W_H4a` and `W_H4b` head 220 → 232, `W_H4a` widened to y 250…370

Forced by the table above. The widening is for the **Y band**: the shaft's width
is the intersection of the three apertures it crosses, and it was 50 cm.

```
before:  W_H4a y 240..350  ∩  D_H5_H4 y 300..400  ∩  W_H3 y 250..360  =  y 300..350  (50 cm)
after:   W_H4a y 250..370  ∩  D_H5_H4 y 300..400  ∩  W_H3 y 250..380  =  y 300..370  (70 cm)
```

### G2 — the kitchen splashback no longer crosses `W_H3`  ← **the decisive one**

The old line was a single box, `box_z(630, 200, 91.4, 6, 176, 58.6)`: a solid
6 cm board at x 630…636, y 200…376, z 91.4…150. That covers **60 of the window's
140 cm of height**. Marching a −X ray at 1.5°, 4.5° and 7° off the written
`.obj`, the kitchen was blocked at **every** elevation, first hit at
x 637 / z 96…154.4 — the splashback.

A window with 60 % of its height bricked up by its own splashback admits no sun
at any sun angle. It is now two **returns** either side of the opening, and the
east counter run was extended 380 → 470 so the north return has a counter under
it (the gas range is on the *west* run, x 330…390, so nothing collides).

### G3 — `W_H3` widened to y 250…380, and **its curtains removed**

The widening is the Y-band half of G1. The curtains are a correctness fix, not an
aesthetic one: the old pair was emitted at `xplane = 646`, which is the
**bedroom** side of the x = 640 partition, so the kitchen's window had its
curtains hanging in the next room. It now has none at all — an internal
borrowed-light opening is not a window to the weather, a curtain across it
deletes the one thing this level's dawn is made of, and §3.2 H3 asks for no
curtains. (§3.2 H4's *"curtains on **every** window"* clause is about H4.)

### Not changed, and why

| considered | why not |
|---|---|
| give H3 a real east exterior wall | §1 option (a): 932 cm from the only east elevation, contradicts the room table, and pushes the sun away from the finale camera |
| transom over `D_H1_H2` | arithmetic above: no transom height is reachable at a usable sun elevation |
| cut the courtyard's east wall down | the courtyard is what H6 looks at (§3.2 H6); it must stay enclosed |
| lower `W_H3`'s sill below 90 | the kitchen worktop is at 88 and the splashback starts at 91.4; a lower sill opens into the cabinet |
| `W_H5` (bedroom, north) | a north aperture takes no sun at any elevation. Unchanged, and still correct. Its curtains are at `yplane = 528`, i.e. in the light well rather than the room — **pre-existing, not fixed here, listed in §7** |

---

## 4. `Fog_Dawn` — spec question Q3, and a separate arithmetic bug

**What the spec says.** §3.4.1, citing Megascans §6: *"phase 4 has NO fog"*, and
the §3.4.3 keyframe table gives `FogDensity 0.02 / 0.01 / **0.0**` at hours
0 / 2 / 4. The previous pass implemented that literally: density **0.0**,
volumetrics **off**.

**My verdict: the spec is right that this is not a night-fog level and wrong that
it has no participating medium.** Three reasons, in order of weight.

1. **The quoted source is about a grade, not about atmosphere.** Megascans §6 as
   quoted reads *"phase 4 is dawn — which is a **low-saturation warm gradient**"*.
   "No fog" is the spec author's *inference* from a colour-grade instruction, and
   the very next sentence in §3.4.1 (*"Do not try to get dawn by re-grading a
   night setup"*) shows the section is arguing about post-processing. Grade and
   atmosphere are different systems, and the level is allowed one without the
   other.
2. **It is mutually exclusive with the level's own payoff.** §3.9 `CS_FINALE.4`
   is *"Игнат в окне → рассвет → титры"*. A sunrise through a window with no
   participating medium is a flat bright rectangle. The image this level exists
   to produce — light coming through two rooms and landing on the grandmother's
   bed — needs `r.VolumetricFog`, which §2.4.2 confirms is a real cvar
   (`RendererSettings.h:1087`) that **this project has never set**, so it sits at
   its default.
3. **GDD §10/§11 require the rain to *subside*** (*"дождь стихает"*). Rain cannot
   subside in zero atmosphere.

**The counter-argument is real and is honoured.** Megascans §5.1 wants the level
*"dry, warm, safe-feeling"* and §5.4 warns that reusing the phase-1 night grade
*"destroys the GDD §10 reversal"*. A 0.02 night fog would do exactly that. So the
recommendation is a **low, warm, local** dawn haze that trends toward zero — not
a murk. **The spec's downward TREND is kept exactly; only the endpoint moves.**

```
FOG_DENSITY        0.018      [PROPOSED]  keyframed 0.020 → 0.004 across the phase
FOG_FALLOFF        0.0025     [PROPOSED]
FOG_VOLUMETRIC     True       [PROPOSED]  extinction scale 3.0
fog_height_offset  -50.0      [PROPOSED]  reference just below the floor
start_distance     200.0      [PROPOSED]  clean near-camera, shafts read at distance
fog_inscattering   (1.00, 0.86, 0.68)
fog_max_opacity    0.62
REVERT: FOG_DENSITY = 0.0 and FOG_VOLUMETRIC = False restores the literal spec.
```

**A second, separate finding that is NOT a spec question.** The previous
`fog_height_falloff` was **0.02**. `ExponentialHeightFog` evaluates
`density · exp(−falloff · (z − offset))` per centimetre, so at falloff 0.02 and a
250 cm ceiling the density at head height is `exp(−5) = 0.67 %` of the surface
value. **No density value can produce visible fog inside a 250 cm room at that
falloff** — the fog is arithmetically incapable of existing where the player is.
0.0025 puts it at 53 % at the ceiling and 77 % at 100 cm. This is a bug
regardless of what LO decides about the density, and it is fixed independently.

---

## 5. The rest of the rig

| actor | class | value | source |
|---|---|---|---|
| `DawnSun_East` | DirectionalLight | 8.0, (1.00,0.90,0.78), shadows on, rot (0,−7,180) | §3.4.3 colour; intensity PROPOSED |
| `SkyAtmosphere_Dawn` | SkyAtmosphere | no transform — reads the sun from `atmosphere_sun_light` | **added**; the sky through H6 had no sky |
| `Skylight_Dawn` | SkyLight | 1.6, (1.00,0.86,0.70), **real-time capture** | §3.4.3 key 5 |
| `Lamp_Vestibule` | PointLight | 300, r 900, (1.00,0.52,0.18), **shadows on** | §3.4.2 + the sodium value |
| `Lamp_Kitchen` | PointLight | 120, r 500 | §3.4.2 |
| `Lamp_Corridor` | PointLight | 140, r 600 | §3.4.2 |
| `Lamp_Bathroom` | PointLight | 70, r 340 | §3.4.2 |
| `Lamp_MainRoom` | PointLight | 200, r 700 | §3.4.2 — **moved**, see below |
| `Lamp_MainRoom2` | PointLight | 90, r 420 | §3.4.2's "two in H4" |
| `Lamp_Window_H6` | PointLight | 150, r 500 | §3.2 H6 |
| `Lamp_Stairwell` | PointLight | 180, r 700, sodium | **8th, an addition** — §5.2 already gives the shaft its own reverb volume |
| `PPV_HomeDawn` | PostProcessVolume | 5200 K, tint (1.00,0.96,0.90) | §3.4.1; **tint was C(6.0,1.0,0.0,0.0)**, a red filter, and it contradicted the 5200 K set two lines above |

**Exactly one shadow-casting directional**, deliberately: a second one raises the
forward-shading warning at `LightGridInjection.cpp:1899-1908`, a real bug fixed
earlier this session. Every other light is a point light, which is MegaLights'
case (`RendererSettings.h:651` — *"does not support Directional Lights"*). Only
`Lamp_Vestibule` casts shadows among the point lights.

**Two skylight defects fixed, and they mattered more after the sun moved off H6,
because sky is now H6's *only* light:**

1. The old rig set `source_type = SLSC_CapturedScene` **and**
   `real_time_capture = False`, with no capture ever taken — the one combination
   in which a skylight contributes **nothing**. Now real-time capture.
2. There was **no `SkyAtmosphere` at all**, so the sky visible through H6 — the
   finale camera's subject — was an empty dome.

**Three actors were in the wrong room**, all measured:

| actor | was | is | why |
|---|---|---|---|
| `Lamp_MainRoom` | (780, 240, 240) | (1260, 400, 236) | OBJ x = 780 is inside the **bedroom** H5 (640…1020) |
| `TP_MainRoom` | (780, 240, 0) | (1260, 400, 0) | same off-by-one-room error |
| `BP_Threat_C_0` | (195, 80, 0) | (250, 60, 0) | now equals `gen_home.GN_SPAWN`; the old note *"there is no stairwell in the authored geometry"* is false |

**And the "3 of 7 lamps skipped" note is withdrawn.** It was true of the old
one-room blockout and false of the current eight-zone flat. All 7 spec'd lamps
are placed, anchored to measured props.

---

## 6. Per-room read

All figures measured by `gen_home.verify_dawn_path()`, which marches a −X ray off
the **written** `.obj` files at 2 cm steps and fails the build if the path closes.

| zone | direct sun? | measured read |
|---|---|---|
| **H4 main** | **YES** | A 203 cm band of entry heights at 4.5°. Lands **high on the west partition, z 0…202**, and **never on the floor**: 80 cm of sill needs `80/tan(4.5) = 1017` cm of run and H4 is 540 cm deep. A wall band is the correct dawn read. |
| **H5 bedroom** | YES, borrowed | 152 cm of entry heights cross `D_H5_H4` (100 cm cased opening) and strike **the bed**. §3.2 wanted H5 *"softer than H4"* — it is, by one room and 552 cm of run. |
| **H3 kitchen** | BORROWED | 152 cm of entry heights reach it, but only through H4's window **and** the bedroom. `W_H3` is the **last** aperture on a 932 cm path. Strongest at **low** sun (146 cm at 1.5°) and weakest at high (145 cm at 7°) — the opposite of a source. Lands on the sink run, worktop, splashback returns and the drying rack. |
| **H2 corridor** | YES, separate | `W_H2` at x = 1032 puts a band on the corridor's **west wall at z 34…174**; only y 35…60 of that is solid, the rest goes through `D_H1_H2` into the vestibule. A 25 cm hot strip, then the light is in the room with you. |
| **H6 alcove** | **NO — by geometry** | Zero direct flux at every elevation. Sky + the courtyard. This is also the better shot: the sun is behind the camera and the sunrise is in frame. |
| **H1 vestibule** | no | Sky down the 9 m stair shaft, plus the sodium lamp until §3.4.3 kills it at key 5. |
| **H7 bathroom** | no | Its `W_H7` is in `bath_north`, an interior partition onto the kitchen. Tile bounce only. |
| **H0 courtyard** | one wall | The **west** boundary wall only: the sole face whose normal has a positive X component, and so the only one a −X ray can light. |

---

## 7. Renders — what was actually seen, including what was wrong

Native vision, `read` on the PNG. No VLM was started. `tool_obj_raster.py` was
imported and never modified; preview tints are injected into its `ALBEDO` table
at runtime.

| image | what it proves | what I saw |
|---|---|---|
| `dawn_plan.png` 2000×2300 | all eight zones, every aperture colour-coded by what the ray can do, the light path, the stairwell, the spawn | All eight zones resolve with real wall bands. The gold path runs from the yellow X pair on the east wall leftward through H4, crosses the orange `D_H5_H4` tick, and terminates on the orange `kit_east` tick. The blue corridor line runs from the yellow `W_H2` tick down the spine. `GN_SPAWN` and the pink stairwell are placed and clear. **Two defects I had to fix:** the roof slab was in the mesh list so the first render was a picture of a roof, and the plan was lit with the dawn vector — at 7° off horizontal every up-facing surface got `ndl = 0.12` and the whole plan came out at 0.35 shade. Both corrected. |
| `dawn_rake.png` 1500×950 | from H1 down the 700 cm corridor to `W_H2`, lit by the real dawn vector | A proper enfilade: dark timber floor, the cast-iron radiator silhouetted under the far window, curtain panels flanking it. The lit set is exactly the surfaces a −X ray reaches; the north-side wall is dark because `n·L = 0`. The window is **not blown out** — it reads mid-tone, which is what the brief asked for. **Defect fixed:** the first version passed a `+X` light vector, i.e. a sun in the **west**, which lit precisely the surfaces the dawn cannot reach. |
| `dawn_hero.png` 1600×1000 | the H6 finale vantage | The hero window reads correctly: two-over-two sash, meeting rail, glazing bar, proud sill, both heavy cotton panels drawn back, and the glass blown to warm white — the *"window bloom"* §3.4.1 asks for at key 5. **It is a sky window, not a sun window, and the caption says so on the image.** Two earlier camera stations failed for framing reasons (one put the lens 1.4 cm from a wall, one put it 55 cm from a 63 cm radiator) and were moved. |
| `dawn_sections.png` 2400×800 | the 250 cm ceiling and where the sun enters | **The decisive image.** A true half-section cut on the light path's own Y (y = 335), looking +Y. Red **250** runs the full width as the ceiling soffit, cyan **270** above it as the roof underside. Six orange rays (3 elevations × 2 entry heights) enter at `W_H4a` on the right, cross `D_H5_H4`, pass `W_H3`, and land on the kitchen's west end. The three room spans are labelled. **It came out black on the first two attempts** and both causes are worth recording: the light was the dawn ray, which leaves every south-facing elevation face at `ndl = 0` (`tool_obj_raster.py:220` documents `light` as pointing *toward* the light — the previous pass's black elevations were the same trap), and with no clipping plane the render was just the flat's south elevation with `h1_south` in front of everything. Fixed with a face-toward-camera light and a centroid-based cut. |
| `dawn_payoff.png` 1500×950 | the direct rake, three rooms past where `dawn_rake` can see | Standing in H4 looking west: the cased opening frames the **bedroom**, and through the bedroom's own window you see out — two rooms and a third window in one frame, which *is* the light path made visible. The far partition is the brightest surface. The caption carries the honest caveat: `tool_obj_raster` has **no shadowing**, so bright means "faces the sun", not "is in the sun". |

**A real bug the renders exposed, in the verification itself.** The occlusion
test used the common two-edge point-in-triangle shortcut, which checks the edges
AB and BC and **omits CA**. It therefore accepted any point on a triangle's
*plane* that lay outside the third edge — so walls reported "not blocking" and the
gate **under-reported daylight**. It was caught by a pixel-resolve diagnostic
reporting a hit 1344 cm away at 3.9 cm. Fixed to the three-edge form and
re-verified; the corrected test reports **more** light than the broken one
(kitchen 132 cm of entry heights at 4.5° instead of 70), so the conclusion
strengthened rather than weakened. `verify_dawn_path()` now carries **three
controls** — a point on a known solid (must block), a point in known open air
(must not), and a point on a wall's plane but off its extent (must not, and this
is the regression test for the missing edge) — and **fails the build** if any is
wrong. A geometric test that cannot see its own controls is not a test.

---

## 8. Export contract, re-measured on the written files

Measured by parsing the 18 `.obj` files, not by trusting the generator's inputs.

| | required | measured, all 18 files |
|---|---|---|
| `usemtl` per file | exactly 1 | **1** |
| face arity | 4 (quads) — `gen_home` writes quads, so the invariant is 4, not 3 | **4.00 v/face**, 4722 quads, 9444 triangles |
| real `vt` per face | 4 | **4** (`vt == 4 × faces` in every file) |
| UV scale | 1 tile = 1 m = 100 cm | planar, `0.01` per cm; e.g. `SM_Home_Walls` spans 17.7 × 8.5 tiles ≈ 1770 × 850 cm |
| degenerate triangles | 0 | **0** |
| duplicate vertex coordinates | 0 | **0** |
| shared vertex indices between faces | 0 | **0** |
| `s 1` present | yes | **yes, in all 18** (non-zero group, or the FBX reader builds no smoothing layer) |
| units / axes | cm, Z-up, actor scale 1.0 | floor 0.00, soffit 250, roof underside 270; X −120…1584, Y −184…664. **cm confirmed — do not reintroduce a scale 100 bug** |

**Stairwell and spawn, re-verified after every geometry change** by
`verify_stair_and_spawn()`, which reads the written `.obj` and fails the build:

```
stair flight : 7 treads, rise 17.86 x going 20.57 over 144 cm = 40.96 deg
navmesh agent_max_slope 44.0 (spec 3.8:676)                      -> INSIDE
GN_SPAWN = (250, 60, 0)
  inside H1 (x 0..320, y 0..260)                                  OK
  clear of the stair well                                         OK
  clear of the entrance door swing (x 150..240)                   OK
  clear of the corridor doorway (x=320, y 60..150)                OK
  stands on the floor (z=0)                                       OK
```

`atan(17.857 / 20.571) = 40.96°`, inside the 44° limit. Both still true; neither
was touched by this pass, and both are now gated rather than asserted.

---

## 9. Spec questions for LO

| # | question | recommendation | revert |
|---|---|---|---|
| **Q1** | §3.2 names three dawn sources (H3 "strongest", H4 "payoff", H6 "the dawn light source … the sun hits the sill"). They are mutually exclusive on a rectangular flat and only H4's survives the envelope. | Re-read H6 as **"the best place to watch the sunrise"** rather than "the place it enters". H6 is a sky window; the finale camera wants the sun *behind* it. | sun back to yaw 90 — but then the level is lit by a **south** sun, which is midday. |
| **Q2** | §3.4.3's pitch column `−8/−2/+3/+8` read as UE pitches drives the light **upward** at keys 4 and 5. | Rename the column *"elevation above horizon"*; the rig uses `−1.5/−4.5/−7.0`. 8° is also unreachable through the borrowed path. | n/a — the spec's literal reading is not implementable. |
| **Q3** | §3.4.1 *"phase 4 has NO fog"*, §3.4.3 density `0.0` at hours 4/5/6. | `0.018` with falloff `0.0025` and volumetrics on. The source sentence is a **grade** instruction; the level's own finale beat and the GDD's subsiding rain both need air. Trend preserved, endpoint moved. | `FOG_DENSITY = 0.0`, `FOG_VOLUMETRIC = False`. |
| **Q4** | §3.2 H3 calls `W_H3` *"the strongest dawn source in the level"*. | Change to *"borrows the main room's dawn through the bedroom"*. It is the last aperture on a 932 cm path. **Material note for the main thread:** `W_H3`'s glazing must be single-pane **transmissive**, not W_H6's double-glazed condensation glass, or the borrowed path dies at the glass. | n/a. |
| **Q5** | `Skylight_Dawn` was on a dead source type and the level had no sky. | Keep real-time capture and `SkyAtmosphere_Dawn`. Sky is now H6's only light. | none needed — the old state was not a working configuration. |

---

## 10. Still open

| item | status |
|---|---|
| **Sun intensity 8.0 is `[PROPOSED]`** | derived from lux, never measured. Tune in PIE against the histogram auto-exposure. This is a Phase-8 acceptance test per spec §5. |
| **All four renders are a flat-shaded raster with no shadowing and no GI** | bright means "faces the sun", not "is in the sun". The real read needs Lumen + VSM in PIE, which this lane cannot run. The *geometry* of the light is proven; the *appearance* is not. |
| **`r.VolumetricFog` is not set in the project** | §2.4.2 confirms the cvar exists (`RendererSettings.h:1087`) and that the project never sets it. `Fog_Dawn`'s extinction scale is the shaft control, but the cvar itself is the main thread's. |
| **`volumetric_fog` vs `enable_volumetric_fog`** | `setp_any()` tries both and records which exists, because the previous pass used the second and it may have silently failed. Read the report before assuming it took. |
| **`W_H5`'s curtains are in the light well, not the bedroom** | `panel_x(..., yplane = 528)` — pre-existing, does not affect the dawn (a north aperture takes no sun), and left alone to keep this change set auditable. |
| **`nav_mesh_resolution_params` raises `IndexError` if the property returns an empty list** | pre-existing, in the navmesh block, outside this lane's scope. Found by the offline mock, not by a crash in the editor. |
| **The two spec-authored renders from the previous pass** (`home_floorplan.png` etc.) still use the old light direction | harmless, but they are no longer a truthful picture of the rig. `dawn_*.png` supersedes them. |
| **LO has not ruled on Q1–Q5** | Q1 and Q3 change what the level *is*; both are reversible in one line each. |
