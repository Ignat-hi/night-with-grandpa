# Park ground — what actually went wrong (2026-09-26, corrected)

Supersedes the earlier VSM theory in this file. **That theory was wrong.** The real
causes were two separate bugs, and the diagnostic trail is worth keeping because the
obvious explanations were all wrong.

## The one-line answer

**`get_actor_bounds` returns X/Y in CENTIMETRES but Z in METRES.** I read a ground of
"120" as 120 m, decided the ×120 actor scale was a greybox leftover, and "fixed" it to
1 — which shrank the ground to **1.2 m**, a speck invisible under the props. I then spent
a long stretch diagnosing a lighting/renderer problem that did not exist.

Unit cross-check that cracked it:

| actor | X read | Z read | authored |
|---|---|---|---|
| `SM_Gazebo` | 10.5, centred on 700 | **5.06** | 5.06 m tall |
| `ParkBarrel_A` | 79.3, centred on 420 | **87.34** | 88 cm tall |
| `SM_Ground_Park` @ scale 1 | **120** | ±0.15 | ±0.15 m relief |
| `SM_Ground_Park` @ scale 120 | **14400** | ±0.15 | → 144 m ✓ |

The gazebo is centred on X=700 (7 m, centimetres) yet its Z reads 5.06 (metres). Same
call, two unit systems. At scale 120 the ground measures 14400 → 144 m, which is correct.

`get_bounds` on the mesh asset is consistently **metres**; `get_actor_transform`
locations are **centimetres**. `get_actor_bounds` mixes the two. Never trust it alone —
cross-check against a known-size object.

## The second bug: I broke the materials and did not notice

Deleting `T_Asphalt002_*` / `T_Concrete002_*` to re-import them as power-of-two maps
**nulled every texture sample in both materials**. `M_Asphalt002` had three
`MaterialExpressionTextureSample` nodes, all with `Texture: None`, still wired to
BaseColor / Normal / Roughness. A null-sampling material renders black, so the park went
dark and I initially misread that as more lighting trouble.

Repair (verified by read-back):
- asphalt `Sample_0`→`T_Asphalt002_Color`, `_1`→`_Normal`, `_2`→`_Rough`
- concrete `_3`→Color (drives BaseColor), `_4`→Normal, `_5`→Rough
- concrete `_0/_1/_2` are **dead nodes** (UVs unwired, nothing reads them) — flagged for
  `delete_unused_expressions`, not yet done
- both materials recompiled

**Lesson: `import_file` refuses to overwrite, so "delete then re-import" is the only
route — and it silently unlinks every material that referenced the deleted asset.**
Check `get_dependencies` on a material after any texture replacement.

## What the checkerboard actually was

Two causes stacked, neither of them VSM:

1. **Duplicate overlapping floors.** `SM_Path_Ring` was a 40 m `/Engine/BasicShapes/Plane`
   disc. When I swapped its mesh to the 120 m ground it silently became a **second 48 m
   plane floating 12 cm above the first**, tiling at 4 m against the other's 12 m. Two
   coplanar periodic surfaces at different scales = moiré, and the upper one shadowing
   the lower is why it tracked `CastShadows`. Deleting `SM_Path_Ring` removed it.
2. **The 1.2 m ground.** At that size there was no large receiver at all, so "fixing" the
   scale made the whole thing worse and sent me hunting VSM.

## Hypotheses I tested and eliminated (all real, all wrong)

- Non-seamless texture — refuted: wrap edges differ *less* than interior columns (0.86×)
- `M_Asphalt002` graph — refuted: stock `DefaultMaterial` showed the same
- Material in general — refuted: metal showed it too, **top-down**
- NPOT + mip chain — refuted: re-authored all six maps to 1024² POT, artifact persisted
- Mesh resolution 251 vs 8190 tris — refuted: present in both
- Nanite on/off — refuted
- Fog off — refuted
- `ShadowBias` 0.5→5.5, `ShadowSlopeBias` 0.5→3.0 — refuted (so **not** acne)
- `DynamicShadowDistanceMovableLight` 40000→5000 — refuted
- `Skylight` intensity 2.2→0 — refuted
- `Moonlight.CastShadows` false→true — this *appeared* causal, but only because the 1.2 m
  ground meant there was nothing to receive light

## Method errors I made — do not repeat

1. **I read a grazing-angle shot as a material A/B.** "Metal renders clean" was captured
   at `pitch 5`; every artifact shot was `pitch -90`. Metal top-down shows it too. The
   artifact is angle-dependent. **Hold the camera identical when A/B-ing a variable.**
2. **I changed two variables at once** (light angle *and* `CastShadows`) and briefly
   credited the wrong one.
3. **I fixed a real bug in my own generator and called it the cause.** The ground OBJ
   swapped Y/Z on positions for the Z-up conversion but not on normals — genuine defect,
   fixed. But the relief is ±0.15 m over 74 m wavelengths (≈0.3°), so every normal was
   already ≈ +Z. **A real bug fixed is not automatically the bug you were hunting.**
4. **I assumed severity from the wrong camera**, nearly deprioritised the artifact
   without checking eye level, and one capture disproved that.
5. **I trusted a fresh `get_triangle_count` read.** Right after import it returns the
   *source file's* count (8190); later reads return the real welded count (251). Both are
   "consistent across three reads" and still disagree. Only a post-restart read is
   trustworthy.

## Final verified park state

- `SM_Ground_Park_Geo`, 8190 tris, **actor scale (120,120,1)** → 144 m, relief −0.151..0.071 m,
  `M_Asphalt002`, Nanite on, `CastShadow=false` on the component (so the moon still casts
  for props and Grandpa, but the ground does not self-shadow)
- `SM_ParkWall` ×17 perimeter segments (8.1 m run, 2.2 m tall, masonry + iron railing),
  5 north / 4 south with a gate gap at X=0 / 4 east / 4 west, `M_Concrete002`
- 11 point lights: 4 corner lamps (intensity 700, radius 2600) + 7 perimeter lamps
  (intensity 500, radius 1500), all sodium (1.0, 0.52, 0.18)
- `Moonlight` directional, intensity 7, colour (0.62, 0.68, 0.80), `CastShadows=true`
- `Skylight_Night` intensity 2.2, colour (0.60, 0.66, 0.78)
- 38 static mesh actors, **zero `/Engine/BasicShapes` users**
- Evidence: `E:\GNight\Saved\shots\scale_wide.png`, `scale_eye.png`

## Still open

- Lamp posts: 11 lights with no visible fixture geometry (`ParkWallLamp` is a wall-mounted
  prop floating at Z=150 with no wall).
- Perimeter wall is present and correctly placed but very dark; it needs its own lighting
  or a brighter material to read at gameplay distance.
- The ground's asphalt still reads slightly grainy at distance.
