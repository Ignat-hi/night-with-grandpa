# AAA gates — decision matrix (P1-5)

**Lane:** read-only design lane. **Date:** 2026-12-07. **HEAD:** `b0cb55e`.
**Only write made:** this file. Nothing was edited, built, imported, or opened in the editor.
**Question put to the owner:** P1-5 (`docs/ROADMAP.md:237`) says AAA detail is 1 of 27 items and
0 of 4 gates, and that two gates are *structurally unreachable* (`GN_Face` has no Normal input and
is `MSM_DefaultLit`; `GN_Cloth` is `BLEND_Opaque`). Fix the materials, rewrite the gates, or defer?

**Method.** HEAD byte scans and name-table token counts of the `.uasset` files; the 2026-11-16 live
graph audit `_staging/w258_material_audit.json`; the project's own authoring scripts and specs; the
UE 5.9 engine source at `E:\fortnite\UE_5.9`. Every claim below carries `file:line` or an asset path.
Anything that needs a live editor read is marked `[UNVERIFIED]` with the check that would close it.

---

## 0. The finding, in six lines

1. **There is no "material creation code" in this project.** The three character materials were
   created by the FBX importer with `UMaterial`'s constructor defaults —
   `E:/fortnite/UE_5.9/Engine/Source/Runtime/Engine/Private/Materials/Material.cpp:1164-1165`:
   `BlendMode = BLEND_Opaque; ShadingModel = MSM_DefaultLit;`.
   `Source/` and `Config/` contain **zero** occurrences of either token (measured, 0 hits).
2. **`MSM_DefaultLit` is a shading model, not a blend mode.** README's row
   "`GN_Face`: blend mode — `MSM_DefaultLit`" (`README.md:920`) is a category error. The blend mode
   is `BLEND_Opaque`; the shading model is `MSM_DefaultLit`.
3. **`MSM_DefaultLit` does not block the Normal input.** It blocks *subsurface colour*, which is not
   an F4 metric. The Normal input is unconnected because **no face normal map exists on disk**, not
   because of the shading model.
4. **Exactly one criterion per gate is blocked, not the whole gate.**
   F4-3 (pores) is blocked — and is **already cut** by the project's own later spec
   (`Research/MATERIAL_SPEC.md:549`). C4-3 (fray jaggedness) is blocked by an absent mask asset, not
   by the blend mode; the blend-mode flip is a two-property edit that is visually inert on its own.
   The other criteria in both gates are runnable today.
5. **E4 is not "never executed."** The E4 harness ran at least four times on 2026-10-03 (05:26,
   13:47, 19:02, 20:51), always failing at least one criterion; five time-base experiments followed
   the same evening. **No run exists after the 2026-10-04 retune `04ce2dd`.** M3, C4 and F4 have no
   instrument and have never run.
6. **The checklist is 0 of 27, not 1 of 27.** `Research/aaa_detail_execution_plan.md` has 27
   `- [ ]` lines and **0** checked boxes (measured at HEAD, case-insensitive). The "1 of 27" in
   README and the roadmap is inherited.

The practical consequence: the label "structurally unreachable" is hiding two *small, specified*
defects. On the face it is the eye plates (F4-7, currently failing) and the missing albedo darken
(F4-5); on the cloth it is a missing mask bake, not a blend mode.

---

## 1. Measured state at HEAD

### 1.1 The three materials

| Asset | Size | Shading model (serialized) | Blend | Textures actually referenced |
|---|---|---|---|---|
| `Content/GN_Character/GN_Face.uasset` | 21 186 B | `MSM_DefaultLit` x1 | default opaque (no `BLEND_MASKED` token) | `antag_face_4k`, `antag_eye_mask_4k` |
| `Content/GN_Character/GN_Cloth.uasset` | 11 921 B | `MSM_Cloth` x2 | default opaque (no `BLEND_MASKED` token) | `T_GNCloth_Normal` only |
| `Content/GN_Character/GN_Metal.uasset` | 16 147 B | `MSM_DefaultLit` x1 | default opaque | `T_GNMetal_BaseColor`, `T_GNMetal_Normal`, `T_GNMetal_ORM` |
| `Content/GN_Character/GN_Face_2s.uasset` | 21 083 B | duplicate | — | not used by the mesh; only referenced as `DUP_FACE` in `_staging/w110_probe.py:52` |

Expression classes in the name tables, HEAD:
- `GN_Face`: Add, Clamp, Constant, LinearInterpolate, Multiply, ScalarParameter, Sine, TextureSample, Time.
- `GN_Cloth`: Constant, Constant3Vector, TextureSample (3 classes total).
- `GN_Metal`: ComponentMask, TextureSample.

The wire-level truth is the 2026-11-16 live audit `_staging/w258_material_audit.json`:
`GN_Face` Normal input `node: null` (`:273-276`), OpacityMask `null` (`:292-295`), Roughness from a
`LinearInterpolate` (`:266-271`), Emissive from a `Multiply` (`:281-286`), `MSM_DEFAULT_LIT`
(`:399`), `BLEND_OPAQUE` (`:400`), `two_sided True` (`:401`).
`GN_Cloth` Normal from `T_GNCloth_Normal` with `SAMPLERTYPE_NORMAL` (`:44-51`, `:82-88`), OpacityMask
`null` (`:67-70`), `MSM_CLOTH` (`:114`), `BLEND_OPAQUE` (`:115`), `two_sided True` (`:116`).
`GN_Metal` BaseColor/Metallic(G)/Roughness(B)/Normal wired (`:164-187`), `MSM_DEFAULT_LIT` (`:234`).
`[UNVERIFIED at HEAD]`: a live read of `blend_mode` / `shading_model` off the saved 5.9 assets. The
byte evidence (no non-default blend token; non-default shading tokens present) and the last live read
agree, but closing this costs one editor property read per material.

**Where the blend/shading values are changed, when anything changes them:**
- `_staging/build/setup_cloth.py:655-657` — the only line in the project that would set
  `BLEND_MASKED`, plus `two_sided=True` and `opacity_mask_clip_value=0.33`. **It has never been
  applied**: HEAD carries no mask token, and the script's own log line says why (`:662-663`):
  *"NOT SET: the OpacityMask *expression*. It needs T_Cloth_Tatter, which does not exist yet.
  Clip value alone masks nothing."*
- `_staging/w300_material.py:5-9` (commit `fabf85f`) — rewrote `GN_Cloth`'s inputs: BaseColor to a
  linear charcoal constant (sRGB 57,57,62), Metallic 0, Roughness 0.9, Specular 0.15; wiring at
  `:212-217`. This is why the cloth is now flat-shaded, not because it has no graph.
- `_staging/w111_fix_mat.py:1-7` — records the measured state it acted on (all three `BLEND_OPAQUE`,
  `GN_Cloth` `MSM_CLOTH`), and sets only `two_sided` on all three.

### 1.2 The texture set — what exists and what does not

| Needed | Exists? | Path / evidence |
|---|---|---|
| Cloth normal | **yes, wired** | `Content/GN_Character/T_GNCloth_Normal.uasset` (3 240 377 B) |
| Cloth ORM | yes, **not wired since `fabf85f`** | `T_GNCloth_ORM.uasset` (3 409 923 B) |
| Metal BaseColor / Normal / ORM | yes, wired | 2 161 416 B / 1 423 070 B / 6 459 765 B |
| Face base colour | yes, wired | `antag_face_4k.uasset` (12 448 785 B) |
| Face eye mask | yes, wired | `antag_eye_mask_4k.uasset` (31 297 B) |
| **Face normal / wrinkle / pore map** | **no** | `Content/GN_Character/` has no such asset; `_staging/tex/` has none (searched) |
| **Cloth tatter / weave mask** | **no** | none under `Content/` (searched `*Tatter*`, `*Weave*`); none in `_staging/tex/` |
| Master material / material instance | **no** | the three UMats are assigned directly to the mesh, slots 0/1/2 (`_staging/w98_mesh_materials.json:5-17`); there is no `M_Grandpa`, `M_GN_Metal` or `MI_GN_Metal` on disk |

Provenance gap for the imported cloth/metal maps: `Research/provenance_gap_2026-10-04.md:288`
(G9) — `T_GNCloth_*` / `T_GNMetal_*` carry no author/licence line, their sources are in the
gitignored `_staging/tex/`, and they are "presumed own". This is a release-hygiene item, not a gate
blocker, but it means a normal map derived from them inherits an unrecorded licence.

---

## 2. Premise corrections — P1-5 as written vs measured

| # | Claim as inherited | Verdict | Evidence |
|---|---|---|---|
| 1 | "AAA detail: 1 of 27 items closed" | **FALSE — it is 0 of 27** | 27 `- [ ]`, 0 `- [x]` in `Research/aaa_detail_execution_plan.md` (HEAD) |
| 2 | "`GN_Face`: blend mode — `MSM_DefaultLit`" | **Category error** — that is the shading model; blend is `BLEND_Opaque` | `README.md:920`; `w258_material_audit.json:399-400` |
| 3 | "`MSM_DefaultLit` => pore/SSS detail cannot run" | **Half true, wrongly attributed.** DefaultLit does not block Normal; it blocks SubsurfaceColor. SSS is not an F4 numeric criterion | `MATERIAL_SPEC.md:512-541`; plan `:253-263` |
| 4 | "Two of four gates structurally unreachable" | **Overstated: one criterion per gate is blocked.** F4-3 is already cut in the spec; C4-3 is blocked by an absent asset, not by geometry or by the blend mode | `MATERIAL_SPEC.md:549`; `setup_cloth.py:662-663` |
| 5 | "0 of 4 acceptance gates ever executed" | **FALSE for E4.** E4 ran at least four times on 2026-10-03, always failing >=1 criterion; never re-run after `04ce2dd` | `_staging/build/eyes_flicker_gate_e4_result.json:17,575-578`; `eyes_flicker_gate_e4_pie_result.json:848-863`; `git show -s 04ce2dd` |
| 6 | "`GN_Cloth`: `BLEND_Opaque`, making the masked pass impossible by blend mode" | **Mechanically true, causally backwards.** The blend mode is a two-property edit; the pass is impossible because the mask asset does not exist. Flip it today and nothing changes on screen | `ai-and-npc.md:299-310`; `setup_cloth.py:655-663` |
| 7 | "`GN_Cloth` is a 1-node placeholder" (`MATERIAL_SPEC.md:60,74`) | **STALE** — true on 2026-10-04, false at HEAD: one normal sample + 3 constants, `MSM_Cloth`, textured normal | HEAD token scan; `MATERIAL_SPEC.md:55-65` |

---

## 3. Blocker A — `GN_Face`, the F4 gate

### 3.1 What F4 actually requires

`Research/aaa_detail_execution_plan.md:248-263`:

| # | Criterion | Needs a Normal input? | Status at HEAD |
|---|---|---|---|
| F4-1 | Pearson identity >= 0.90 and >= corr_before − 0.02 | no | runnable |
| F4-2 | forehead high-freq variance >= 0.8x the raw 1080 master | no (BaseColor) | runnable |
| F4-3 | cheek `transitions63` 12–30 (pores) | not strictly; but no pore data exists | **cut by `MATERIAL_SPEC.md:549`** |
| F4-4 | wrinkle-band RMS contrast +30 % | no (BaseColor multiply) | runnable |
| F4-5 | VLM: DRIFTED check on identity | no | runnable |

`MATERIAL_SPEC.md:543-553` expands this to F4-1..7 and adds two criteria the plan lacks:
**F4-5** mean linear albedo of the face region 0.056 ± 0.008 (`:551`) and **F4-7** no visible
rectangular plate around either eye, which it marks `[VERIFIED] currently FAILING`
(`:553`, frame `v43_D_face_material.png`). Those two, not the Normal input, are the real face work.

Ground fact that settles the pore question: `E:\GNight\antag.png` is **1080x1080**, and
`Art\WIP\antag_face_4k.png` is **4320x4320 = 4x exactly** (both re-measured this session with PIL).
`MATERIAL_SPEC.md:288-313`: the 4K contains no texel the 1080 did not have; pores at 1 mm are
0.55 px at 1080 and cannot be recovered. A "pore normal" here is invented data.

### 3.2 Options

**A1 — Fix the material: add a first-party wrinkle normal (keep `MSM_DefaultLit`).**
- What changes: bake a cavity/wrinkle normal from `antag.png`, import as `TC_NORMALMAP`, wire to
  `MP_NORMAL` on `GN_Face`. This closes the *missing Normal input* without claiming pores.
  It does **not** satisfy F4-3 (cut) and is not required by F4-1/2/4/5; it supports F4-4's visual read.
- Files/scripts: new bake `_staging/build/author_face_wrinkle.py` (headless, PIL/numpy; writes a PNG
  into `_staging/tex/`), new import+wire `_staging/build/import_face_wrinkle.py` (editor Python,
  modelled on `w300_material.py:139-140,212-217`), destination
  `/Game/GN_Character/T_Face_Wrinkle_N`. Edit no C++.
- Editor steps: run the importer under `-ExecutePythonScript`; verify the sampler type is
  `SAMPLERTYPE_NORMAL`, sRGB off; `connect_material_property(node, "", MP_NORMAL)`; save; let the
  shader compile; read the pin back.
- Tests: a new `-nullrhi` automation test asserting `get_material_property_input_node(GN_Face,
  MP_NORMAL)` is non-null and its texture is `T_Face_Wrinkle_N` (the suite already loads
  `/Game/` assets in `GNClothAssetTests.cpp`, so the pattern exists). Render gate: F0/F4 frames.
- Risk: a high-pass of a 4x upscale amplifies interpolation (MATERIAL_SPEC:302-313); the bake
  inherits `antag.png`'s unresolved provenance (P1-6, `docs/ROADMAP.md:241`); one shader recompile.
- Owner sign-off: **not for the technique** (first-party, already specified at
  `aaa_detail_execution_plan.md:227-234`); **yes for anything that changes the face's look**, which
  the render gate covers.

**A1' — Fix the material by switching to `MSM_Subsurface`.** **Do not do this.**
`MATERIAL_SPEC.md:523-541` already priced it: SubsurfaceColor is inactive outside the Subsurface
model, but the plan's `Opacity = 0.35` makes the face 65 % see-through on the Substrate translucent
path and loses the deferred shadow path; at 0.056 albedo there is no energy for subsurface transport.
The spec's recommendation is to keep DefaultLit, wire nothing to SubsurfaceColor, and get the read
from roughness + Coat 0.10. The only thing DefaultLit "blocks" is an effect the project decided
against on measured grounds. If it is ever revisited it must be an A/B with a native-vision frame
(`MATERIAL_SPEC.md:540-541`), not a config flip.

**A2 — Rewrite the gate (ratify the spec).**
- What changes: delete F4-3 from `Research/aaa_detail_execution_plan.md:258-259` and note "cut: no
  pore data at 1080 (MATERIAL_SPEC §2.1)". Adopt the spec's F4-5 (albedo) and F4-7 (no plate) as the
  gate's real criteria. Update the checklist wording at `:441` if it implies pores.
- Visual claim lost: "skin micro-detail (pores) visible at closeup." That claim was never achievable
  from the source; the surviving claim is "wrinkles and identity, not a smooth doll face", which
  F4-2 and F4-4 already measure.
- Files: `Research/aaa_detail_execution_plan.md` only. No code, no assets.
- Tests: none (document). Risk: none technical; the risk is document drift if the spec and plan are
  not reconciled in the same commit.
- Owner sign-off: **yes** — it changes the acceptance criteria. But it ratifies a decision the
  project already made in `MATERIAL_SPEC.md:549`.

**A3 — Defer.**
- What it means: F4 stays "unreachable" and the two measurable face defects (F4-7 plate failing,
  F4-5 albedo undarkened) stay unnamed behind a blocker that is not the blocker.
- Files: none. Risk: the wrong diagnosis persists; the next lane re-derives it.
- Owner sign-off: none.

**Recommendation: A2 now, A1 as an authoring step.** Ratify the pore cut, then run F4 against the
current material to get a real baseline (F4-7 is expected to fail — that is useful). Bake the
wrinkle normal only if F4-4/F4-2 fail without it. Do not touch the shading model.

---

## 4. Blocker B — `GN_Cloth`, the C4 gate

### 4.1 What C4 actually requires

`Research/aaa_detail_execution_plan.md:187-200` (expanded to C4-1..8 at `MATERIAL_SPEC.md:869-878`):

| # | Criterion | Needs `BLEND_Masked`? | Status at HEAD |
|---|---|---|---|
| C4-1 | weave `transitions63` on a shoulder row >= 8 | no | runnable now (normal map is wired) |
| C4-2 | hood-patch stdev 0.008–0.05 | no | runnable now |
| C4-3 | fray `transitions63` across a hole boundary >= 4 | **yes, plus a mask asset** | blocked |
| C4-4 | >= 14 visible holes, not masked away | no (opaque cannot mask holes) | supply contested; see below |
| C4-5 | 2.5 m silhouette still reads as a hooded figure | no | runnable now |
| C4-6/7/8 (spec) | fold valleys darker; no back-face hole; no world-space crawl | no | runnable now |

**The mask supply is the contested number.** The plan asserts "mesh already has 14 geometric holes"
(`aaa_detail_execution_plan.md:155`); `MATERIAL_SPEC.md:874` marks the supply `[VERIFIED]` from
"101 hem faces deleted". The 2026-11-16 census of the working source measured **11 boundary loops:
ten at the tattered hem plus one 23-vertex notch**, and the hood is a watertight shell with **0**
boundary edges (`Research/w277_cloak_shape_2026-11-16.md:66-73`, `:93-107`). That census is of the
pre-import working blend, not of the shipped `GN_Grandpa_v43` mesh — `[UNVERIFIED]` for the shipped
mesh; the closing check is a boundary-loop census of `Art/GN_Grandpa_v43.fbx` (Blender headless).
If the shipped mesh has 10 loops, **C4-4's ">= 14" is arithmetically unsatisfiable**, which is the
same class of defect as the tower test's `340 > 400` (AGENTS §3 trap 8).

**The mask does not exist.** The target is `T_Cloth_Tatter` R/G/B (hole interior / 20 mm rim ring /
baked fibre noise) plus `T_Cloth_AO`, `MATERIAL_SPEC.md:837-843`. No such asset is on disk.

**A polarity trap is written into the two documents.** The plan says "where mask=0 (hole interior),
pixels discard" (`aaa_detail_execution_plan.md:165`). The spec's table says R = **"1 inside a real
hole"** (`MATERIAL_SPEC.md:839`) and its expression is `Max(R, G*Step(...))` (`:848`). Under UE's
"OpacityMask >= clip = visible" rule, those two produce opposite results: the first cuts holes, the
second keeps holes and cuts everything else. Whoever wires it must pick one and prove it on a frame
before saving. C4-4 exists to catch exactly this, which is why it must not be dropped.

### 4.2 Options

**B1 — Fix the material fully: Masked + baked tatter mask.**
- What changes: `blend_mode -> BLEND_MASKED`, `opacity_mask_clip_value = 0.33` (already 0.3333),
  `two_sided` stays true; author `T_Cloth_Tatter`; wire `MP_OPACITY_MASK` with corrected polarity.
- Files/scripts: `_staging/build/setup_cloth.py:655-657` already carries the property edit; a new
  Blender/Python bake `_staging/build/author_cloth_tatter.py` (rim rings from the shipped mesh's
  boundary loops + UV noise), a new import+wire script modelled on `w300_material.py`.
  Destination `/Game/GN_Character/T_Cloth_Tatter`, `/Game/GN_Character/T_Cloth_AO`.
- Editor steps: bake outside UE, import (R/G/B linear, sRGB off), wire the Max/Step chain, save,
  recompile; verify the cape still renders in the masked early-Z path.
- Tests: a `-nullrhi` test asserting `blend_mode == BLEND_MASKED`, `opacity_mask_clip_value == 0.33`,
  `get_material_property_input_node(MP_OPACITY_MASK)` non-null and pointing at `T_Cloth_Tatter`;
  then the C4 render gate. Load-bearing check: revert the mask node and the test must go red.
- Risk: wrong polarity deletes the whole cloak or nothing; a mask over a GPU-skinning skeletal mesh
  with `TwoSided` doubles the overdraw if the early-Z path refuses it (config permits it:
  `r.EarlyZPass=3` `Config/DefaultEngine.ini:277`, `r.EarlyZPassOnlyMaterialMasking=True` `:278`);
  masked materials lose some shadow/DOF paths (dithered shadows, depth-of-field edge fringing);
  the bake is worthless if the shipped mesh has too few rim loops above the hem.
- Owner sign-off: **yes** — visual quality plus a real perf trade on the largest mesh.

**B2 — Fix the material minimally: Masked + procedural UV noise (the plan's own fallback).**
- What changes: the same two properties, plus the plan's fallback (`aaa_detail_execution_plan.md:168`)
  — a `Noise`/`TexCoord[0]` chain into OpacityMask, no bake, no rim localization.
- Files: graph-edit script only; no new asset.
- Tests: same property test, weaker render claim.
- Risk: a uniform dither over the whole cloak reads as noise, not tatters; likely fails C4-4 and the
  VLM "frayed rather than cleanly cut" question. Worth at most a one-hour experiment, not a lane.
- Owner sign-off: no (it is an experiment); yes before shipping it.

**B3 — Rewrite the gate: re-point C4-3 at the geometric hem, or make it material-optional.**
- What changes: `aaa_detail_execution_plan.md:196` — either (a) measure `transitions63` across the
  *silhouette* of the hem tatters (geometry already supplies ten loops), or (b) mark C4-3
  "material-optional: alpha tatter not implemented; hem tatter is geometric". Keep C4-1/2/4/5 and the
  spec's C4-6/7/8. Also fix C4-4's ">= 14" to the measured loop count once the shipped-mesh census
  exists, so the criterion is satisfiable.
- Visual claim lost: "hole rims look frayed by the material" — replaced by "the hem silhouette is
  tattered", which is what the current geometry actually delivers.
- Files: `Research/aaa_detail_execution_plan.md`, `Research/MATERIAL_SPEC.md` (C4 table).
- Tests: none (document). Risk: the cloth's "tattered" look is then geometry-only; the material stays
  flat charcoal with a normal map.
- Owner sign-off: **yes** (acceptance change).

**B4 — Defer.**
- What it means: C4 cannot pass C4-3; the checklist stays at 0/27. But C4-1, C4-2 and C4-5 are
  runnable now and would answer a live question: **is the wired `T_GNCloth_Normal` doing anything at
  all under roughness 0.9 / specular 0.15 / flat charcoal?** Deferring hides that answer.
- Files: none. Owner sign-off: none.

**Recommendation: B3 now; B1 only if the owner wants the alpha-tatter look and the shipped-mesh
census shows enough rim loops to bake against.** Do not perform the blind blend flip: with no
OpacityMask expression the material renders identically and pays the masked path (the project already
says this at `docs/topic/ai-and-npc.md:304-307`).

---

## 5. The other two gates

### 5.1 M3 — metal wear (no harness exists, but no material work is needed)

**State.** `GN_Metal` is fully textured and wired (BaseColor, Normal, ORM -> ComponentMask G/B), slot
1 of `GN_Grandpa_v43` (`_staging/w98_mesh_materials.json:10-12`). It is `MSM_DefaultLit` /
`BLEND_Opaque` and none of the M3 criteria cares.

**Criteria.** `aaa_detail_execution_plan.md:124-132`: rust% 15–35 on the metal crop; |Δlum60| >= 0.15
between rust and clean patches; `transitions63` >= 8 across a rust patch; <= 3 bright pixels in a
100x100 flat-panel sample. `MATERIAL_SPEC.md:686-692` adds M3-5 (mean linear albedo 0.15–0.19),
M3-6 (metal < face < eyes at 2.5 m) and M3-7 (not orange-painted chrome).

**Headless pre-check (measured this session):** the source map `_staging/tex/T_GNMetal_BaseColor.jpg`
scores **rust 15.7 %** on the plan's classifier and **mean linear luminance 0.0731**. Rust coverage is
inside the band before any render; the other three need pixels.

**Instrument.** `_staging/build/capture_eyes_gate_towerhome.py` — deterministic camera, exposure
settle with a numeric ramp, non-temporal AA readback, per-actor material identity. It is the proven
closeup harness. `_staging/build/render_gate_capture.py` is the lit/unlit material-read variant if a
pure albedo patch is wanted. Neither is an M3 gate; the gate itself (4 patches + metric code +
native Read) must be written.

**What it needs to run:** editor + level load, 3/4 framing of skull/jaw/shoulders/hands, one lit and
one unlit capture, 4 sample patches, the metric snippet, and a native Read verdict on M3-7. No build,
no material edit. **Owner sign-off: no** (it is a measurement).

### 5.2 E4 — eye flicker (instrument exists; the material changed after the last run)

**State.** The harness exists and has run: `_staging/build/eyes_flicker_gate_e4.py`,
`eyes_flicker_gate_e4_pie.py`, `eyes_flicker_gate_e5.py`, `eyes_flicker_series_pie.py`.
Recorded 2026-10-03 results:
- `eyes_flicker_gate_e4_result.json:17` `started_utc 2026-10-03T05:26:01Z`; `:575-578`
  `numeric_criteria_passed: 3`, `numeric_verdict: FAIL`, `criterion_5: deferred to the image`.
- `eyes_flicker_gate_e4_pie_result.json:260,265` series A: c1 = 0.37801 PASS, c4 = 1.50113 FAIL;
  `:440,863` series B: c1 = 0.003 FAIL. The two series disagree depending on the sampling window.
- `eyes_flicker_series_pie_result.json:787-788` `verdict_c1 FAIL`, `verdict_c4 PASS`.

**No run after the 2026-10-04 retune.** `04ce2dd` "Author the eye breath: wire the Clamp window, and
retune base and amplitude to E4's band" is dated 2026-10-04; every result file above starts on
2026-10-03. So E4 is **not** "never executed"; it is "executed, failed, then the material was fixed
and never re-measured."

**Instrument limitation, stated because it affects criteria 1 and 3.** The plan's E3 protocol asks
for 12 captures **0.5 s apart** (`aaa_detail_execution_plan.md:294-297`). The harness records a
measured `gap_mean_s: 1.319`, `gap_min_s: 1.005`, `gap_max_s: 1.334`
(`eyes_flicker_gate_e4_pie_result.json:361-364`) because `CaptureViewport` costs ~0.66 s. Its own
note says the 0.22 Hz breath gets only ~3.4 samples/cycle, so the frequency estimate is MARGINAL
(`:380`). A re-run must either accept that caveat or capture a longer window; it must not claim a
0.5 s protocol it did not achieve.

**What it needs to run:** editor + PIE, camera locked 1.5 m from the face, flashlight off + sodium
rim, Grandpa Idle, 12 captures, the metric code, plus native Read verdicts on the closeup and the
2.5 m frame. The spec's corrected order puts two prerequisites first (`MATERIAL_SPEC.md:1099-1105`):
remove the eye paint plates (seq 1) and re-author `T_EyeMask` (seq 2) — the "flat LED/rectangle"
question is contaminated while the plate exists. **Owner sign-off: no** for the run; **yes** for the
mask re-author if it changes the face's look.

---

## 6. Headless vs editor-only

**Headless (no editor, can run in this lane or a `-nullrhi` suite):**
- `.uasset` byte scans, name-table token counts, file sizes/mtimes, git history.
- Source-image metrics with PIL: dimensions, rust %, mean linear luminance, transitions, stdev
  (this is how the 1080-vs-4K fact and the metal rust 15.7 % were established).
- Metric extraction from any PNG that already exists (native Read also runs on a PNG).
- The `-nullrhi` automation suite (`_staging/run_suite.ps1`; 270/269/1 at the last E1 receipt) can
  host assertions about material properties and pin wiring, because it runs the editor binary with
  RHI off and assets load. It cannot compile shaders or capture frames.

**Editor-only (needs a write lane and the single-editor rule, AGENTS §2.1):**
- Any `set_editor_property`, graph node creation, `connect_material_property`, asset save, shader
  compile (`w111_fix_mat.py:30-31` records that mutating a material triggers a compile and that doing
  it from a Slate tick callback crashed the editor).
- Texture import and sampler-type verification.
- Live graph reads (`MaterialEditingLibrary`) and live property reads — the only way to close
  `[UNVERIFIED at HEAD]` rows.
- `CaptureViewport`, camera placement, light spawning, PIE series (M3/C4/F4/E4 frames).
- Any visual verdict: native Read is headless in execution but needs frames the editor produced.

---

## 7. UNVERIFIED register (each with the check that closes it)

| Item | Why it matters | Named check |
|---|---|---|
| Live `blend_mode` / `shading_model` at HEAD on 5.9 | byte evidence is strong but not a property read | editor Python: `get_editor_property` on the three UMats |
| `GN_Face` Normal pin unconnected at HEAD | the last live read is 5.8.3 (2026-11-16); HEAD has no normal texture, but a constant could be wired | editor: `get_material_property_input_node(MP_NORMAL)` |
| Shipped `GN_Grandpa_v43` boundary-loop count | C4-4's ">= 14" is unsatisfiable if the shipped mesh has 10 loops | Blender headless census of `Art/GN_Grandpa_v43.fbx` |
| Whether the masked cape enters the early-Z pass | overdraw on the largest mesh | PIE + `r.EarlyZPass` dump / GPU profiler after B1 |
| M0/C0 baselines | no baseline frame exists for M3/C4; the plan's baselines predate the graph builds | capture with the harness before any gate run |
| `antag.png` provenance | P1-6; inherits to any derived normal | owner statement (`docs/ROADMAP.md:241`) |
| `T_GNCloth_*` / `T_GNMetal_*` licence | release hygiene | `provenance_gap_2026-10-04.md:288` G9 |

---

## 8. Decisions requested from the owner

1. **Face:** ratify the pore cut (A2) and adopt the spec's F4-5/F4-7 as the gate's real criteria?
   (Recommended: yes.) Bake a first-party wrinkle normal (A1) now, or only if F4-2/F4-4 fail?
2. **Cloth:** rewrite C4-3/C4-4 to match the geometry that exists (B3), or fund the full Masked +
   tatter-mask pass (B1)? (Recommended: B3 now; B1 only after the shipped-mesh census.)
3. **Gate runs:** authorize one editor lane to run M3 (new harness, no material change) and re-run E4
   against the post-`04ce2dd` graph. These are measurements, not art changes, and they would convert
   three `[UNVERIFIED]` rows into verdicts.
4. **Documents of record:** `README.md:918-927` and `docs/ROADMAP.md:237` must be corrected to
   0/27, "one blocked criterion per gate", and "E4 ran, failed, not re-run". This lane did not edit
   them (not owned); the correction belongs to whoever owns those files.
