# AAA Detail-Pass EXECUTION PLAN — Grandpa Endoskeleton (todo #16)
Path: `E:\GNight\Research\aaa_detail_execution_plan.md` | Rev 1.0 | Author: researcher subagent (glm lane)
Date: 2026-09-15. Written after glm 429-pacing policy (batched single-turn deliverable).

## 0. Scope, ground facts, and the eyes gate

**Subject:** one skinned mesh `GN_Grandpa` — UE 5.8 SkeletalMesh at `/Game/GN_Character/GN_Grandpa`
(271k verts, 24 bones, 21 skin groups, 3 material slots: `GN_Face` / `GN_Metal` / `GN_Cloth`),
Stitchwraith-style endoskeleton in black tattered hood, 189 cm tall (import scale 1:1 verified),
placed as `BP_Threat` in `L_ParkNight`. 4 AnimSequences (Idle/Walk/Charge/Grab) + PhysicsAsset.
Target of passes 1–4 = **UE-side material graphs on the existing SkeletalMesh** (per supervisor fact).

**HARD RULE — LO EYES GATE.** Every visual iteration below is gated by the local VLM eyes skill:
```
& E:\GNight\.tools\ask-eyes.ps1 -Image <path> -Prompt "<specific check>" -MaxTokens 600
```
No step is marked done without (a) the ask-eyes verdict and (b) the numeric metric passing. Both.

**Forensics metrics toolkit (PowerShell, run ad hoc, no new files).** The project's acceptance style
is luminance deltas + pixel-transition counts. Exact snippets (substitute `x0,y0` patch origin):

Mean luminance of a 60×60 patch (HSL GetBrightness, 0–1 scale):
```powershell
powershell -NoProfile -Command "Add-Type -AssemblyName System.Drawing; $b=[System.Drawing.Bitmap]::FromFile('E:\GNight\Research\gn16_shot.png'); $s=0.0; for($x=0;$x -lt 60;$x++){for($y=0;$y -lt 60;$y++){$s+=$b.GetPixel($x0+$x,$y0+$y).GetBrightness()}}; 'lum60={0:N4}' -f ($s/3600)"
```
Pixel-transition count along a 63-px row (edge/texture visibility, threshold 0.03):
```powershell
powershell -NoProfile -Command "Add-Type -AssemblyName System.Drawing; $b=[System.Drawing.Bitmap]::FromFile('E:\GNight\Research\gn16_shot.png'); $p=@(); for($x=0;$x -lt 63;$x++){$p+=$b.GetPixel($x0+$x,$y0).GetBrightness()}; $t=0; for($i=1;$i -lt 63;$i++){ if([math]::Abs($p[$i]-$p[$i-1]) -gt 0.03){$t++} }; 'transitions63=' + $t"
```
Rust-coverage heuristic classifier (rust-red pixel: `R−G>0.08 and R−B>0.12 and R>60` in 0–255 RGB):
```powershell
powershell -NoProfile -Command "Add-Type -AssemblyName System.Drawing; $b=[System.Drawing.Bitmap]::FromFile('E:\GNight\Research\gn16_shot.png'); $n=0; $tot=0; for($x=0;$x -lt $b.Width;$x+=2){for($y=0;$y -lt $b.Height;$y+=2){$c=$b.GetPixel($x,$y);$tot++; if(($c.R-$c.G -gt 20) -and ($c.R-$c.B -gt 30) -and ($c.R -gt 60)){$n++}}}; 'rust%={0:N1}' -f (100*$n/$tot)"
```
Pearson identity correlation (64×64 downsample of render vs `antag.png`):
```powershell
powershell -NoProfile -Command "Add-Type -AssemblyName System.Drawing; $r=[System.Drawing.Bitmap]::FromFile('render.png'); $a=[System.Drawing.Bitmap]::FromFile('E:\GNight\Art\antag.png'); function S($im){$v=@(); for($i=0;$i -lt 64;$i++){for($j=0;$j -lt 64;$j++){ $v+=$im.GetPixel([int]($i*$im.Width/64),[int]($j*$im.Height/64)).GetBrightness()}}; $v}; $p=S $r; $q=S $a; $mp=($p|Measure-Object -Average).Average; $mq=($q|Measure-Object -Average).Average; $num=0.0;$dp=0.0;$dq=0.0; for($k=0;$k -lt $p.Count;$k++){$num+=($p[$k]-$mp)*($q[$k]-$mq); $dp+=[math]::Pow($p[$k]-$mp,2); $dq+=[math]::Pow($q[$k]-$mq,2)}; 'corr={0:N3}' -f ($num/[math]::Sqrt($dp*$dq))"
```
**Capture protocol** (from rt_evidence.md §10): EditorToolset `CaptureViewport` via MCP
(`captureTransform` + `annotations` both required; zeroed annotations = clean capture), or manual
viewport screenshot. PIE captures for eye-flicker only (needs animation of Time). There is NO
console-exec MCP tool — flicker needs no cvar (Time node is material-internal).

**Iteration discipline:** each sub-step = capture → metric → ask-eyes → adjust. Max 3 retries per
step, then log the failure and continue to next step (do not stall the lane); unresolved gates go
into the final-gap list.

---

## 1. PASS M — Metal wear: rust patches, scratches, edge wear

### M0. Baseline capture (do this first, once)
1. Editor: focus `/Game/GN_Character/GN_Grandpa` (BP_Threat in L_ParkNight), camera at 3/4 closeup
   of skull cage + shoulder plates + rods, ~1.2 m distance, flashlight-style key light from front-left.
2. Save `E:\GNight\Research\gn16_m0_metal_before.png`.
3. Metric: `lum60` on two 60×60 patches (flat panel zone A, edge zone B) + `transitions63` on a
   rod diagonal. Log values — these are the "before" numbers every later metric is compared against.

### M1. Blender 5.2 procedural rust+wear (GN_Metal Principled BSDF)
All node values exact. Principled input names use the 4.x+ refactored naming (Metallic, Roughness,
Coat Weight, Sheen Weight, Emission Strength) — verify identical in 5.2 before wiring.

**Node graph (Shader Editor on GN_Metal):**
- `Texture Coordinate` (UV) → `Mapping` (Scale 1,1,1).
- **Macro rust patches:** `Noise Texture A` (Scale 12, Detail 8, Roughness 0.45, Distortion 0)
  `Fac` → `Math Add` with `Noise Texture C` (Scale 3, Detail 4, Roughness 0.5) `Fac` × 0.15
  → `ColorRamp RustMask` (Constant interpolation; stops: 0.45 black / 0.55 white) — hard-edged
  patches with irregular borders.
- **Rust color:** `Noise Texture B` (Scale 40, Detail 2) → `ColorRamp RustVar` (Linear;
  0.0→dark rust (0.21, 0.07, 0.04), 1.0→bright rust (0.42, 0.15, 0.07)) → Mix into rust albedo.
- **Base Color:** `Mix Color` (Fac=RustMask): A = existing flat grey base (use current value,
  ≈ (0.32, 0.33, 0.35)), B = RustVar color.
- **Speckle pits:** `Noise Texture B` `Fac` → `Math Greater Than 0.6` → multiply into RustMask
  (`Math Multiply`), so pits only appear inside rust → mix 10% darkening (`Mix Color` Fac 0.1,
  B=(0.10,0.05,0.03)).
- **Metallic:** `Mix` (Fac=RustMask): A=1.0, B=0.1 (rust kills metalness).
- **Roughness:** `Mix` (Fac=RustMask): A=0.35 (worn clean metal), B=0.85 (rust matte).
- **Pitting (Voronoi):** `Voronoi Texture` (F1, Scale 28, Randomness 1.0) → `Distance` →
  `ColorRamp PitMask` (0.25 black / 0.35 white, Constant) → into `Bump` node (Strength 0.05,
  Distance 1m) → Principled `Normal`. Pits read as micro-dents under flashlight.
- **Scratches (stretched noise):** `Texture Coordinate` → `Mapping` (Scale 12, 0.25, 1) →
  `Noise Texture S` (Scale 8, Detail 2) → `ColorRamp ScratchMask` (0.50 black / 0.52 white,
  Constant) → thin streak mask. Reveal: `Mix Color` (Fac=ScratchMask): B=(0.72, 0.73, 0.75),
  roughness `Mix` B=0.25, metallic 1.0 — bright bare-metal scratches over rust.
- **Edge wear:** `Geometry → Pointiness` → `ColorRamp EdgeMask` (0.55 black / 0.75 white, Constant)
  → gate ScratchMask (`Math Multiply`) so bright polish appears on EDGES ONLY ("cobbler parts worn
  by hands: handles/edges polished, flat panels oxidized"). Pointiness needs mesh density — 271k
  verts qualifies. Fallback if Pointiness reads noisy on thin rods: `Ambient Occlusion` node
  inverted (1−AO) as EdgeMask.
- **Panel lines (SkullBox + shoulder plates only):** `Brick Texture` (Scale 8, Mortar Size 0.02,
  Bias 0.0) → mortar → darken 15% + Bump 0.03, masked by skull/shoulder vertex group. Skip on rods
  (no panels there).

**Bake (bake-only path — RECOMMENDED primary):**
- NO mesh modifier, NO re-export (protects #6 SHIP and the 4 anims; see §5).
- Bake from GN_Metal to 2K maps: `Diffuse (Base Color)` → `T_Metal_BC_2K`; combined
  RustMask → `T_Metal_RustM_2K` (grayscale R); Normal from Bump chain → `T_Metal_N_2K`;
  Roughness → `T_Metal_Rough_2K`. Cycles, 128 samples, Denoise ON, Margin 8 px, Selected→Active
  with a slightly inflated cage if artifacts appear. Import into `/Game/GN_Character/Textures/`.
- **Option B (geometric bevel) — only if eyes gate demands true edge glints:** `Bevel`
  modifier (Width 0.004, Segments 2, Profile 0.7) + `Weighted Normal` modifier (Face Area, Weight
  100), apply modifiers at FBX export, re-import to UE, then RE-VERIFY: 24 bones + 21 skin groups
  intact, Idle/Walk/Charge/Grab still play, full-body ask-eyes gate. Option B MUST run before #15
  Chaos Cloth (see §5) — after that, never re-import without redoing cloth paint.

### M2. UE 5.8 material graph variant — `M_GN_Metal` (classic Material Editor nodes)
Blend Mode: Opaque | Shading Model: Default Lit | Usage: Used with Skeletal Mesh ✓.
- `Texture Sample T_Metal_BC_2K` → **Base Color**.
- `Texture Sample T_Metal_Rough_2K` → `Lerp(Roughness 0.35, Roughness 0.85, T_Metal_RustM_2K.R)`
  → **Roughness** (this mirrors the Blender mix; if T_Metal_Rough_2K already encodes it, use it
  directly).
- **Metallic:** `Lerp(Metallic 0.9, Metallic 0.12, T_Metal_RustM_2K.R)` → **Metallic**.
- **Normal:** `Texture Sample T_Metal_N_2K` (Normal-compressed, sRGB OFF) → **Normal**.
- **Scratch sparkle boost (UE-only extra):** `Lerp(0.0, 0.35, ScratchChannel)` add into Roughness
  negative → keep small (flashlight glints on scratches).
- Scalar params: `RustMetallicMin=0.12`, `CleanRough=0.35`, `RustRough=0.85`.
- Material instance `MI_GN_Metal` off parent `M_Grandpa` (see brief §5) for per-pass tuning
  without recompile.

### M3. Gate — ask-eyes + measurable acceptance
Capture `gn16_m1_metal_after.png` (same 3/4 framing as M0). Then:
```
& E:\GNight\.tools\ask-eyes.ps1 -Image E:\GNight\Research\gn16_m1_metal_after.png -Prompt "Examine the metal endoskeleton (skull cage, jaw, spine rods, shoulder plates, hands) in this render. 1) Does the metal read as aged and used - rust patches, pitting, scratches - rather than clean toy-like plastic? 2) Are rust patches mostly on flat panels while edges/handles look polished brighter? 3) List any zones still reading as flat clean grey. End with verdict SHIP or BROKEN plus reasons." -MaxTokens 600
```
**Acceptance metrics (all must pass):**
1. Rust coverage: `rust%` on the metal-region crop ∈ **15–35%** (below 15 = still toy; above 35 =
   derelict-metal-canonical drift).
2. Luminance delta: `lum60`(rust patch) vs `lum60`(clean panel patch): **|Δ| ≥ 0.15** (supervisor
   benchmark). Compare against M0 baseline where Δ was ~0.
3. Pitting/scratch visibility: `transitions63` on a 63-px row across a rust patch: **≥ 8**
   (M0 baseline on clean grey expected < 3).
4. Edge-vs-panel: bright pixels (lum > 0.8) inside a 100×100 flat-panel sample: **≤ 3** (polish
   confined to edges, not scattered noise).
If ask-eyes says SHIP but any metric fails, trust the metric, tune ColorRamp stops ±0.05, re-gate.

---

## 2. PASS C — Cloth weave, tatter/holes alpha, sheen/subsurface

### C0. Baseline capture
Cloak+hood closeup (~1 m, shoulder + hem + one hole in frame) → `gn16_c0_cloth_before.png`;
metrics `lum60` (hood top patch), `transitions63` (hem row) — expect < 3 (flat).

### C1. Weave normal map
**Blender (bake once):**
- `Wave Texture A` (Type Bands, Direction X, Scale 350, Distortion 0, Detail 0) `Fac` →
  `Math Less Than 0.5` → thread mask X; `Wave Texture B` (Direction Y, same values) → mask Y;
  `Math Multiply` → checker weave mask → `Bump` (Strength 0.12–0.15, Distance 1 m) → bake 2K
  `T_Cloth_Weave_N_2K` (tiling). At 189 cm cloak this ≈ 1.5 mm thread pitch — reads at closeup,
  invisible at 2.5 m (correct: fabric microstructure must not crawl at gameplay range).
- **CC0 alternative:** ambientCG/PolyHaven fabric weave normal (CC0) — see §6 provenance table.
- **UE graph (`M_GN_Cloth`):** `BlendAngleCorrectedNormals(BaseNormal T_Cloth_Base_N, DetailNormal
  T_Cloth_Weave_N_2K, tiling 8×)` → **Normal**; weave visibility scalar `WeaveStrength=0.4`.

### C2. Tatter/holes alpha (frayed hole edges)
Mesh already has 14 geometric holes in the cloth sheets. Fraying = jagged bite-marks around hole
rims, material-side, zero geometry cost.
**Blender (bake the ring mask — RECOMMENDED, avoids world-space noise crawl on skeletal meshes):**
- For each of the 14 holes: select rim ring (2 cm) in UV/geometry → vertex-color or mask layer
  `RingMask` → bake 2K grayscale `T_Tatter_RingM_2K` (1 = ring).
- Also bake `T_HoleM_2K` (1 = inside-hole, for the UE dither bite).
**UE graph:**
- Blend Mode: **Masked**; `Opacity Mask` = `Max(T_HoleM_2K.R, T_Tatter_RingM_2K.R ×
  Step(NoiseThreshold, T_Tatter_Noise_2K.R))` where `T_Tatter_Noise_2K` is a baked 2K noise
  (scale ~60 in Blender), `NoiseThreshold=0.15` param. Inside the ring the noise punches tiny
  stringy holes → frayed rim. Where mask=0 (hole interior), pixels discard.
- **UV-space only — never AbsoluteWorldPosition noise on a skeletal mesh** (world-space noise
  slides across the surface when bones animate = shimmer artifact). If the bake path stalls,
  fallback = material Noise node keyed on `TexCoord[0]` (UV-locked, no crawl), scale 60.
- Fray roughness boost: `Lerp(Roughness 0.62, 0.9, T_Tatter_RingM_2K.R)` — frayed fibers matte.

### C3. Sheen + subsurface values for the black cloak
- **Base Color:** (0.035, 0.033, 0.040) near-black (keep — VLM already reads the silhouette).
- **Roughness:** 0.62 base ± 0.08 weave variance: `Roughness = 0.62 + (T_Cloth_Weave_N_2K.R − 0.5) × 0.16`.
- **Specular:** 0.35.
- **Sheen (UE 5.5+ layered Principled variant):** add a Sheen layer — Weight **0.35**, Sheen Color
  (0.18, 0.17, 0.19), Sheen Roughness **0.55** [UNCITED: verify exact layer/node names in UE 5.8
  material editor before wiring].
- **Sheen fallback (classic nodes, guaranteed in 5.x):** `Fresnel(Exponent 2.2)` ×
  (0.05, 0.048, 0.055) × `RimGain=0.25` → add into Emissive? No — keep honest: add a Clear Coat 2.0
  shading model pass on a duplicate section OR emulate grazing catch with
  `Fresnel → Lerp(BaseColor, (0.07,0.068,0.08), Fresnel)` (cheap rim lightening, reads as fabric
  grazing sheen at night).
- **Subsurface:** near-black fabric — SSS costs energy for nothing; recommended **0**. If LO
  wants fuzz light-bleed on hood rim in flashlight: Subsurface Weight **0.03**, Subsurface Radius
  (0.4, 0.3, 0.2), color (0.02,0.02,0.02) — A/B both, eyes gate decides.

### C4. Gate — ask-eyes + metrics
Capture `gn16_c1_cloth_after.png` (same framing as C0). Then:
```
& E:\GNight\.tools\ask-eyes.ps1 -Image E:\GNight\Research\gn16_c1_cloth_after.png -Prompt "Look at the black cloak and hood fabric. 1) At this closeup, is a woven fabric microstructure visible (threads/weave, not flat plastic)? 2) Do the hole edges look frayed and tattered rather than cleanly cut? 3) Does the cloak still read as a dark silhouette at night (not a grey sheet)? 4) Any shimmering or crawling noise artifacts on the fabric? End with verdict SHIP or BROKEN plus reasons." -MaxTokens 600
```
**Acceptance metrics:**
1. Weave visible: `transitions63` along a shoulder-surface row: **≥ 8** (C0 baseline < 3).
2. Not noise-mush: luminance stdev of a 60×60 hood patch ∈ **0.008–0.05** (compute with two-pass
   sum/sumsq snippet variant; above 0.05 = mush, below 0.008 = still flat).
3. Fray jaggedness: `transitions63` across one hole boundary row: **≥ 4** (clean cut = 1–2).
4. Holes intact: count visible holes in the closeup ≥ 14 total across captures (mesh holes not
   accidentally masked away by Opacity Mask logic — check `Max()` polarity).
5. Gameplay-range silhouette regression: 2.5 m full-body capture → eyes gate
   `"...does the black hooded silhouette still read as a tall threatening figure?"` must stay SHIP.

---

## 3. PASS F — Skin pores + wrinkle depth, PRESERVING antag.png identity

**Identity rule (top of pass):** `antag.png` is the identity source. Only ADD high-frequency
detail; never blur, never replace low frequencies. No external skin texture libraries on the face.

### F0. Baseline identity capture
POV closeup of face (~0.5 m, flashlight on, PIE or editor with same framing as the VLM-approved
gameplay gate) → `gn16_f0_face_before.png`. Run the Pearson `corr` snippet (render vs
`E:\GNight\Art\antag.png`) → log `corr_before` (expected ≥ 0.90 already, since GN_Face is the
photo). Run `transitions63` on a cheek row → log (expected < 5 = smooth, the VLM complaint).

### F1. Pore detail normal (derived from the photo itself)
- **Blender prep:** load the 4K face texture → `Separate/Color` → `Convert to Luminance` →
  `Blur` (Gaussian, sigma 6) → `Math Subtract` (L − L_blur) = **high-pass** → `ColorRamp`
  (0.4 black / 0.6 white, Linear) → `Bump` (Strength 0.4) → bake 2K `T_Face_Pore_N_2K`
  (only inside the face UV region; multiply by face-UV-box mask so pores never spill onto the
  metal jaw or hood).
- **UE graph (`M_GN_Face`):** `BlendAngleCorrectedNormals(BaseNormal = flat/T_Face_Bake_N,
  DetailNormal = T_Face_Pore_N_2K)` → **Normal**, `DetailStrength = 0.4` scalar param.
- **Optional bump-offset (A/B, eyes-gated):** `BumpOffset` with height = high-pass texture,
  `HeightRatio = 0.012` — adds true parallax pores at extreme closeup; REJECT if it smears under
  jaw animation (ask-eyes will catch smear; see F4). Default OFF.

### F2. Wrinkle enhancement (luminance-band amplification, low-freq untouched)
- **Cavity:** luminance `Blur sigma 3` minus original → dark wrinkle bands (`ColorRamp`
  −0.05 / 0.05 around 0.5, contrast 2.0) → bake `T_Face_Wrinkle_Cav_2K`.
- **UE:** Base Color = photo RGB `Multiply Lerp(1.0, 0.78, T_Face_Wrinkle_Cav_2K.R)` — wrinkle
  darkening **15–25%**, floor at ×0.75 minimum so photo never crushes.
- **Wrinkle normal:** same cavity → `Bump Strength 0.6` (NOT 1.2 — 1.2 grooves on a 70s-res photo
  read as carved plastic; 0.6 is the safe start, raise to max 1.0 only if eyes gate says "still
  smooth"), blend under the pore detail.
- **Anti-smear guarantee:** the L (sigma ≥ 16) low-frequency layer is never modified — wrinkle
  mult applies only to the high-pass band. Metric-enforced in F4 (identity corr).

### F3. SSS approximation + wet night skin (UE values, concrete)
- Shading Model: **Subsurface** (classic) — `Subsurface Color = (0.55, 0.18, 0.14)`,
  **Opacity = 0.35 × BrightSkinMask** (mask = smoothstep 0.45–0.75 on photo luminance: nose,
  cheeks, ears get SSS; forehead less).
- **Specular 0.5**; dual-lobe waxy sheen: **Coat Weight 0.2, Coat Roughness 0.35** (UE ClearCoat
  model if needed; or classic: single specular 0.5 is acceptable, coat optional).
- **Wet/cold rain look:** Coat Weight 0.3 on lips/nose zone; Roughness =
  `Lerp(0.35, 0.60, T_Noise200)` where T_Noise200 is a 2K noise baked at scale 200 — mottled
  dampness, not uniform wet.

### F4. Gate — ask-eyes + metrics
Capture `gn16_f1_face_after.png` (same framing as F0). Then:
```
& E:\GNight\.tools\ask-eyes.ps1 -Image E:\GNight\Research\gn16_f1_face_after.png -Prompt "Compare this elderly face render to the reference photo identity. 1) Is it unmistakably the SAME person - same eye shape, nose, mouth proportions? Answer SAME or DRIFTED with specifics. 2) Is skin micro-detail now visible: pores, creases, wrinkle depth - versus a smooth doll face? 3) Any over-smoothing, melting, plastic look, or blur? 4) Do nose/cheeks read slightly translucent and wet, like skin in night rain? End with verdict SHIP or BROKEN plus reasons." -MaxTokens 600
```
**Acceptance metrics:**
1. **Identity preserved (hard gate):** Pearson `corr` (render vs antag.png, 64×64 low-pass) ≥
   **0.90** and `corr_after ≥ corr_before − 0.02` (no identity regression).
2. **No smear (hard gate):** high-frequency variance of a 60×60 forehead patch ≥ **0.8 ×** the
   same patch variance measured on the raw antag.png photo (detail added, never removed).
3. **Pores visible:** `transitions63` on the cheek row: BEFORE < 5 → AFTER target **12–30**
   (below 12 = still doll; above 30 = noise mush).
4. **Wrinkle contrast:** local RMS contrast across a known wrinkle band (e.g., nasolabial) up
   **≥ +30%** vs F0 baseline.
5. If ask-eyes answers DRIFTED on point 1 → immediately revert F2 wrinkle mult to 1.0 and re-gate;
   identity always wins over detail.

---

## 4. PASS E — Eye flicker: organic emissive breathing 0.8–1.2

### E1. Prep — eye mask texture
Author `T_EyeMask_4K` from the existing GN_Face 4K texture: eye-white pixels = channels all > 0.92
→ `Math GreaterThan 0.9` per channel, AND them, then `Blur` 8 px + threshold 0.25 → feathered
soft-edge mask (bakes the radial falloff the brief wanted — corners soften, center solid). Bake R
channel 4K. This kills the "flat rectangle" read structurally, not just with flicker.

### E2. UE node graph (`M_GN_Face`, Emissive chain — exact)
```
[Time] ──> [Multiply 1.382]        // 6.283 × 0.22 = breathing 0.22 Hz (~13 breaths/min)
        ──> [Sin] ──> [Multiply 0.2] ──> [Add 1.0]                     = Breath (0.8 … 1.2)
[Time] ──> [Multiply 45.87]        // 6.283 × 7.3 = 7.3 Hz micro-shimmer
        ──> [Sin] ──> [Multiply 0.03]                                  = Micro (±0.03)
[Add: Breath + Micro] ──> [Clamp(min 0.8, max 1.2)]                    = Flicker   ← hard clamp = breathing range guaranteed
[Emissive] = T_EyeMask_4K.R × (1.0, 0.97, 0.90) × ScalarParam EyeEmissive(8.0) × Flicker
```
- **Per-eye desync:** left-eye micro path uses `[Time + 0.27]` (Add 0.27 before the ×45.87) gated
  by a left/right eye UV split — eyes never pulse in unison (uncanny-dead look avoided).
- **Wet reflection:** `Roughness = Lerp(0.5, 0.05, T_EyeMask_4K.R)` — flashlight glints off the
  eye; **Metallic = 0** in eye zone.
- Scalar params (Material Instance, live-tunable in PIE): `EyeEmissive=8.0`,
  `BreathAmp=0.2`, `BreathSpeed=0.22`, `MicroAmp=0.03`, `MicroSpeed=7.3`.
- Effective emissive = 8.0 × [0.8…1.2] = **6.4–9.6** → stays above bloom threshold (alive glow),
  and never exceeds 1.2× base (no strobe).
- No noise node, no world position — pure Time math: safe on skeletal mesh, zero crawl.

### E3. Flicker measurement protocol (PIE)
PIE, camera locked 1.5 m from Grandpa's face (jumpscare range), flashlight OFF + faint sodium rim
light, Grandpa Idle anim. Take **12 viewport captures 0.5 s apart** (CaptureViewport loop), save
`gn16_e_flicker_01..12.png`. For each: `lum60` on a 60×60 eye patch (both eyes), build the series.

### E4. Gate — ask-eyes + metrics
Run ask-eyes on TWO frames far apart in the cycle (e.g., 01 and 07) together, plus one closeup:
```
& E:\GNight\.tools\ask-eyes.ps1 -Image E:\GNight\Research\gn16_e_flicker_01.png -Prompt "Look at the eyes of this hooded figure. 1) Do the eyes read as an organic, living glow - soft feathered falloff, faint wet reflection - rather than flat LED or UI rectangles? 2) Any visible strobing or hard flicker artifacts? Note the eye luminance you observe. End with verdict SHIP or BROKEN plus reasons." -MaxTokens 600
```
**Acceptance metrics (from the 12-frame series):**
1. **Breathing visible:** (max − min) / mean of eye-patch luminance ∈ **0.15–0.45**. Below 0.15 =
   dead LED (the VLM complaint), above 0.45 = strobing (epilepsy/cheap-horror risk).
2. **Not strobe:** frame-to-frame |Δ| ≤ **0.08** at 0.5 s sampling (no hard jumps).
3. **Periodic, not random:** sign changes of the Δ-series over 12 frames ≥ **2** (sinusoidal
   breathing shows ≥ 2 turning points).
4. **Range clamp held:** max(eye lum) / min(eye lum) ≤ **1.5** effective (0.8–1.2 multiplier + noise
   ≈ ≤1.5 with paint variance).
5. **Silhouette intact:** pupils still absent/white-cataract (GDD §1), eyes still read at 2.5 m
   (repeat the brief's gameplay-range eyes check once).

---

## 5. ORDER OF OPERATIONS vs todo #6 (structure SHIP) and #15 (Chaos Cloth)

**Facts:** #6 structural SHIP is essentially done — mesh lives in UE at
`/Game/GN_Character/GN_Grandpa`, facing just fixed, anims play. #15 Chaos Cloth (hood/cloak sim)
comes AFTER the material passes. Hard rules why:

1. **Cloth paint binds to the current SkeletalMesh import.** Any re-import of GN_Grandpa
   (Option B bevel re-export in M1) invalidates the Chaos Cloth painted weights → re-paint from
   zero. Therefore ALL geometry-affecting exports must land BEFORE #15. This is why Pass M
   defaults to the **bake-only path** (no re-export at all) — texture bakes don't touch geometry,
   so even they are safe after #15, but we keep all of #16 before #15 anyway (point 4).
2. **Tatter alpha (C2) defines the hem silhouette the cloth weights are tuned against.** Chaos
   Cloth tuning (max stiffness shoulders/chest, zero at hem/hood edge, per brief §3.5) is judged
   visually on the FINAL cloth look — if frayed alpha changes after weights are painted, the
   motion gate must be re-run. Land C2 before #15.
3. **Static gates are cheaper than motion gates.** Every material pass is verified on editor
   captures (no PIE, no sim). Chaos Cloth (the only pass needing PIE motion) runs last, on a
   frozen, fully-approved material set — if something breaks in PIE, the material stack is already
   exonerated.
4. **Risk isolation:** materials cannot break the 4 AnimSequences or the PhysicsAsset; cloth
   config can (sim-vs-PhysicsAsset conflicts, gravity settings). Materials first = stable base.

**The sequence (execute in this order):**
| Seq | Step | Blocks #15? | Gate |
|---|---|---|---|
| 0 | Baseline captures M0/C0/F0/E-series plan (§§1–4) | — | metrics logged |
| 1 | **Pass M** metal wear (bake-only primary; Option B bevel re-export ONLY here if eyes demands it, full re-verify of anims+skin groups) | Yes (geometry opt.) | M3 |
| 2 | **Pass C** cloth weave + tatter + sheen | Yes (visual baseline for weights) | C4 |
| 3 | **Pass F** face pores/wrinkles/SSS (material-only) | No (but keep order) | F4 |
| 4 | **Pass E** eye flicker (material-only) | No | E4 |
| 5 | **Full-suite static gate:** front / POV / walk / grab / whisper-frames at gameplay range — ALL SHIP → freeze materials | Yes (freeze) | 5-frame eyes suite |
| 6 | **#15 Chaos Cloth:** paint max-stiffness shoulders/chest, zero hem/hood edge; Cloth Config on SkeletalMesh section, LOD0 only; disable sim when actor out of frustum (LO rule); motion eyes gate in PIE | — | motion gate (out of scope here) |
| 7 | LOD setup (auto 4 levels, screen-size 1.0/0.4/0.2/0.08) + shadow settings + FPS perf smoke | — | perf log |

**Standing constraint to write into the project todo:** after #15 lands, **NO re-import of
GN_Grandpa without re-doing the Chaos Cloth paint.** If a later todo needs mesh changes, it must
re-run M3 + C4 gates plus re-paint.

---

## 6. Free-asset provenance (CC0) — per map type

**Status of this section:** web tools were NOT callable from this researcher's runner (ddg-search
and scrapling MCP tools absent from the callable interface; supervisor authorized bounded-web-
then-fallback). All specifics below are therefore **[UNCITED]** and must be verified by the
executor in a browser (10-minute task) before download. The verification recipe is exact.

**IDENTITY RULE:** NO external skin/face textures — face stays 100% photo-derived from antag.png
(GDD §8: the face IS the horror). CC0 assets are for METAL and CLOTH only, and even there as
tiled micro-detail layers, not identity.

| Map type | Need for | CC0 source (verify) | License claim | Status |
|---|---|---|---|---|
| Fabric weave Normal+Rough (+AO/Displacement) | C1 weave | ambientCG — category "Fabric", filter Normal+Roughness (site by Lennart Demes, all CC0) [UNCITED — verify badge on asset page] | CC0 public domain, attribution optional | [UNCITED] |
| Fabric weave alt | C1 weave | PolyHaven — textures library, fabric category [UNCITED] | CC0 | [UNCITED] |
| Rusty metal Albedo (color REFERENCE for ColorRamp rust picks, not direct tiling) | M1 rust tuning | ambientCG — "Metal" category, rust/painted-rust family [UNCITED] | CC0 | [UNCITED] |
| Scratched/brushed metal Normal | M1 scratch realism | ambientCG metal scratched [UNCITED] | CC0 | [UNCITED] |
| General PBR alt hub | M1/C1 | CGBookcase (cgbookcase.com, CC0) [UNCITED] | CC0 | [UNCITED] |
| Skin pores/SSS | F1 | **NOT USED** — identity rule; pores derive from antag.png only | — | N/A by rule |

**Verification recipe per asset (executor, browser):** open the asset page → confirm license badge
says **CC0** (ambientCG and PolyHaven both show per-asset license) → download 2K maps (only the
channels we use: Normal, Roughness, Albedo, AO) → record into this file's appendix: asset name,
URL, license, download date, file SHA256 (`Get-FileHash -Algorithm SHA256`). No attribution is
legally required for CC0, but this project's provenance table (README) should still list them.
**Default stance: procedural-baked (M1/C1 recipes) — CC0 assets are the fallback/break-glass
option**, because every procedural bake is identity-consistent with our UVs and license-proof.

---

## 7. FINAL SUMMARY CHECKLIST (verify the plan against this)

Pass M — Metal wear:
- [ ] M0 baseline captures + metrics logged (rust% before ≈ 0, Δlum ≈ 0)
- [ ] M1 Blender node graph: NoiseA s12/d8 → ColorRamp 0.45/0.55; NoiseB s40 speckle >0.6;
      Voronoi s28 PitMask 0.25/0.35; scratches Mapping 12/0.25/1 → Noise s8 → 0.50/0.52;
      Pointiness EdgeMask 0.55/0.75; rough 0.35↔0.85, metallic 1.0↔0.1
- [ ] M1 bakes 2K: T_Metal_BC / RustM / N / Rough (Cycles 128spp, denoise, margin 8)
- [ ] M2 UE graph M_GN_Metal: Lerp metallic 0.9→0.12, rough 0.35→0.85 by RustM
- [ ] M3 ask-eyes SHIP (aged not toy; polish on edges) + metrics: rust% 15–35, Δlum60 ≥ 0.15,
      transitions63 ≥ 8 on rust patch, ≤3 bright pixels on flat panel
- [ ] Option B bevel (0.004/2 segs + Weighted Normals) used ONLY if gated — and if so, anims
      re-verified SHIP and step ran BEFORE #15

Pass C — Cloth:
- [ ] C0 baseline logged (transitions63 < 3 on flat hem)
- [ ] C1 weave: Wave X+Y s350 → Bump 0.12–0.15 → T_Cloth_Weave_N_2K; UE BlendAngleCorrectedNormals
      tiling 8×, WeaveStrength 0.4
- [ ] C2 tatter: T_Tatter_RingM_2K + T_HoleM_2K baked; UE Opacity Mask = Max(Hole, Ring ×
      Step(0.15, Noise)); NO world-position noise (UV/object-space only)
- [ ] C3 values: BaseColor (0.035,0.033,0.040), Rough 0.62 ± 0.08 weave, Spec 0.35; Sheen 0.35 /
      color (0.18,0.17,0.19) / rough 0.55 [UNCITED node names — verify 5.8] or Fresnel fallback;
      SSS default 0
- [ ] C4 ask-eyes SHIP + metrics: weave transitions63 ≥ 8, hood stdev 0.008–0.05, hole-boundary
      transitions ≥ 4, ≥14 holes visible, 2.5 m silhouette gate still SHIP

Pass F — Face:
- [ ] F0 identity baseline: corr_before logged (≥ 0.90), cheek transitions63 < 5
- [ ] F1 pore normal from photo high-pass (Blur sigma 6 subtract) → T_Face_Pore_N_2K, detail
      strength 0.4, UV-box masked to face region only
- [ ] F2 wrinkles: cavity (Blur sigma 3) → albedo darken ×0.78–0.75 floor, wrinkle bump 0.6
      (max 1.0), low-freq never touched
- [ ] F3 SSS: Subsurface Color (0.55,0.18,0.14), opacity 0.35 × bright-skin mask; Spec 0.5;
      Coat 0.2/0.35; wet Coat 0.3 + rough noise 0.35–0.60
- [ ] F4 ask-eyes SAME (identity) + SHIP + metrics: corr ≥ 0.90 and ≥ corr_before − 0.02;
      forehead high-freq variance ≥ 0.8× photo; cheek transitions63 12–30; wrinkle RMS +30%
- [ ] No external skin assets used (identity rule)

Pass E — Eyes:
- [ ] E1 T_EyeMask_4K (threshold 0.9 + blur 8px + rethreshold 0.25 feather)
- [ ] E2 graph: Time → Sin×0.2+1.0 breathing 0.22 Hz; micro 7.3 Hz ×0.03; Clamp 0.8–1.2; left
      eye +0.27 s desync; Roughness lerp 0.5→0.05 on mask; params EyeEmissive 8.0
- [ ] E3 12 PIE captures 0.5 s apart, eye-patch lum60 series
- [ ] E4 ask-eyes SHIP (organic, not LED/strobe) + metrics: (max−min)/mean 0.15–0.45; per-frame
      Δ ≤ 0.08; ≥2 sign changes; max/min ≤ 1.5; 2.5 m eye read intact

Ordering:
- [ ] All of M/C/F/E done BEFORE #15 Chaos Cloth; Option-B re-export (if any) before #15
- [ ] 5-frame full-suite static gate (front/POV/walk/grab/whisper) all SHIP → materials frozen
- [ ] #15 after: cloth paint + config + motion gate (separate lane)
- [ ] Constraint logged: no GN_Grandpa re-import after #15 without re-paint + re-gate

Provenance:
- [ ] CC0 table verified in browser (badges, URLs, SHA256 log) or items stay [UNCITED]
- [ ] Face = antag.png only (no third-party skin assets) — enforced

--- END OF PLAN (todo #16 execution plan; next lane: run Pass M step 0) ---
