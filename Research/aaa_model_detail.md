# AAA Model Detail Brief — Grandpa Endoskeleton (todo #16)

> Written in main thread: glm subagents cold-excluded until 2026-09-15T01:42Z (honest 1024-token probe: 0 completion tokens).
> Applied AFTER structural SHIP (v40). All changes go through the per-iteration VLM eyes gate (`ask-eyes`).

## 0. Current state (what "functional-indie" looks like now)

- ONE skinned mesh `GN_Grandpa` (271k verts, 24 bones, 21 vertex groups) in UE 5.8 as SkeletalMesh + 4 AnimSequences (Idle/Walk/Charge/Grab) + PhysicsAsset.
- 3 materials: `GN_Face` (photo-projected 4K elderly face, white emissive eyes ×8, open-mouth painted), `GN_Metal` (flat grey Principled), `GN_Cloth` (flat dark cloth).
- VLM gameplay-gate (2.5m) verdict: face + glowing eyes + open whisper mouth READ CORRECTLY. Remaining complaints = detail level, not structure:
  1. Metal reads "toy-like, cartoonish joints/springs" → needs wear/rust/corrosion.
  2. Cloak reads "flat grey drape" → needs tattered weave, frayed holes, stains.
  3. Eyes read "flat rectangles, UI-like" → need organic glow (flicker/reflection).
  4. Skin lacks wrinkle depth (photo is 1970s resolution).
- Engine budget reality: RTX 3070 Ampere, Lumen+RT on, single antagonist seen closeup in dark park — hero-character treatment, not crowd.

## 1. What separates AAA from indie (metrics)

- **Polycount**: hero closeup horror antagonist 80-150k tris LOD0 (we have ~242k faces — fine; UE auto-LOD 4-5 levels via SkeletalMesh LOD settings; verify % triangle screen-size defaults). [UNCITED rule-of-thumb from character art talks]
- **Texel density**: hero character ~512-1024 px/m is crowd rule; CLOSEUP horror villain needs face at 2048+ effective. Our face bbox ≈ 0.17×0.22m mapped onto 4320px texture region ≈ 2800px/m — already AAA density. Body metal/cloth currently have NO textures (flat color) → give metal 1k-2k, cloth 2k procedural.
- **Material layering**: AAA hero = 3-5 stacked layers (base albedo + wear/edge + dirt/grime + detail normal + micro normal). We have 1 layer per material. Target: metal (albedo + rust layer + edge wear via curvature), cloth (weave normal + grime gradient + hole fraying), face (existing photo + pore normal from photo luminance + SSS approx).
- **Silhouette**: the "landmark" principle — recognizable from backlight silhouette alone. Our hood + wide shoulder hooks + long foot plates already give this; VLM confirms figure reads at 2.5m. Keep.

## 2. Metal detail pass (Blender 5.2, no sculpts needed)

1. **Procedural rust**: GN_Metal node tree — Noise (scale 12, detail 8) → ColorRamp (0.45/0.55 hard) → mix dark-red-brown rust (0.35, 0.12, 0.06) over grey base; second Noise (scale 40) for speckle pits, mix 10%. Metallic drops to 0.1 in rust zones (Math < 0.5 mix).
2. **Edge wear**: Bevel modifier (width 0.004, segments 2) on the whole joined mesh before export + Bent Normal / curvature → bright scratches on edges only (typical "used cobbler parts" read: handles and edges polished by hands, flat panels oxidized).
3. **Weld seams at joints**: small torus rows already exist as rods; add bump via a Stripes/Brick texture (scale 24) masked by vertex group of joint spheres → looks like weld beads. Cheap, no geometry.
4. **Panel lines**: Brick texture (scale 8, mortar 0.02) → darkened cracks at 15% — on SkullBox/shoulder plates only (rest is rods, no panels).
5. Bake NOTHING yet — keep procedural in Blender viewport, export base color maps + normal at FBX import time (UE material does final assembly). If bake needed: Cycles 128spp, denoise, 4K for face / 2K body.

## 3. Cloth AAA treatment (Blender + UE)

1. **Micro-weave normal**: procedural — two overlapping Stripes (0° and 90°, scale 300) multiplied → tiny checker weave; as normal-map via Bump node strength 0.15. Gives "fabric" read at closeup.
2. **Frayed hole edges** (LO asked for holes): current mesh already has 14 cloth holes. Fraying = ring of high-frequency noise alpha around each hole. Cheapest in-engine: radial gradient mask per hole baked to cloth alpha channel... simpler UE path: **material-side noise alpha threshold** — cloth opacity mask = Noise(scale 60) > 0.15 in a 2cm UV ring around holes → jagged frayed edges, zero geometry cost. If UV ring mapping is unclear, skip in Blender and do it in UE material with world-position noise.
3. **Grime gradient**: vertical Gradient (object-space Z) → dark mix 40% at bottom, 5% at shoulders — "trailing dirt" from walking through mud. Classic.
4. **Wrinkle map**: static wrinkles baked from cloth rest folds — we have lofted folds; capture them as normal via Cycles bake (2K) once. Optional; dynamic wrinkles need UE cloth (see 3b).
5. **(b) UE Chaos Cloth**: after #6 wiring, paint max-stiffness weights on shoulders/chest, zero at hem/hood edge; APEX cloth file not needed in 5.8 — use Cloth Config on SkeletalMesh section (cloth paint in UE editor Masked sections). LOD0 only. Runtime cost note: disable simulation when actor not in frustum (LO rule from #15).

## 4. Face pass (UE 5.8 material)

1. **SSS approximation**: Subsurface color = reddened dermis (0.55, 0.18, 0.14), weight 0.35 on nose/cheeks/ears (via luminance mask of the photo — bright skin areas get SSS). Dual-specular lobe: specular 0.5 + coat 0.2 roughness 0.35 → old-man waxy sheen.
2. **Wet/cold look**: clearcoat 0.3 + roughness variance (Noise scale 200 mapped 0.35-0.6) on nose/lips zones → rain-damp park night read.
3. **Pore normal**: derive from photo itself — high-pass the 4K face texture (unsharp with sigma 6 subtract) → tile as detail normal ×0.4 strength. Real pores of THIS man, no fake skin library.
4. **Wrinkle depth**: luminance<0.35 bands already form wrinkle lines in photo; amplify via cavity-like normal from blurred difference (bake 2K normal from face heightfield = photo luminance, strength 1.2).
5. **Eyes organic glow** (VLM complaint "UI rectangles"): Emission 8 → keep, but add (a) radial falloff mask so glow softens at eye corners, (b) subtle 0.5-3Hz flicker via Time node (sin*0.1+0.9 multiplier) — alive, not LED. (c) tiny reflection: coat on white eye zone with roughness 0.05.
6. Alt path (rejected for now): MetaHuman transfer — heavy pipeline, loses the stitched-photo horror identity; revisit only if LO wants realism jump.

## 5. UE 5.8 material/shader strategy

- 3 material instances off one parent "M_Grandpa" with material functions: MF_FacePhoto (UV-locked), MF_MetalWear (world-aligned noise rust), MF_ClothWeave. Per-section override: section 0 face, 1 metal, 2 cloth.
- Nanite: NOT for skeletal meshes (UE 5.8 skeletal Nanite still not production for hero closeup characters; keep classic LODs: auto 4 levels, screen-size 1.0/0.4/0.2/0.08).
- Shadows: single light source (flashlight) → contact shadows on, ray-traced shadows only within 8m for hero; self-shadowing quality 3-bone-influence fine (21 groups).
- Performance guard: 271k verts LOD0 + cloth sim only-in-frustum; cap skinning cache; shadow LOD at 0.4 screen size.

## 6. Ordered application plan (~10 steps, est.)

1. Metal rust+wear procedural in Blender GN_Metal (30 min) → eyes gate on 3/4 metal closeup render.
2. Bevel modifier + re-export FBX + UE re-import (20 min) → eyes gate full body.
3. Cloth weave+grime procedural (30 min) → eyes gate cloak closeup.
4. Hole fraying mask (UE material, 30 min) → eyes gate.
5. Face SSS + wet look in UE material (40 min) → eyes gate on POV render in PIE.
6. Pore/wrinkle normal from photo (45 min) → eyes gate.
7. Eye glow organic pass (flicker+radial falloff) (20 min) → eyes gate.
8. Chaos Cloth paint + config (1-2 h) → PIE loop walk test, eyes gate on motion.
9. LOD setup + shadow settings (30 min) → perf smoke (FPS log).
10. Final VLM full-suite: front/POV/walk/grab/whisper at gameplay range — all SHIP → close #16.

## 7. Sources
- Polycount wiki (texel density, material layering basics) [UNCITED offline knowledge — verify when web tools return]
- GDC "Rendering the Nightmare" style talks on hero horror characters [UNCITED]
- UE 5.8 docs: Chaos Cloth, SkeletalMesh LODs, Subsurface profile [UNCITED — verify against engine version]
- ArtStation breakdowns (Dead by Daylight killers, RE remakes) [UNCITED]
- NOTE: this brief written offline during glm outage; citation pass pending — mark verified claims when web access or subagent researchers return.
