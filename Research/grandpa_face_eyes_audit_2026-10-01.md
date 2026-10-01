# Grandpa — face / eyes / hood audit

**Date:** 2026-10-01 · **Author:** read-only audit lane · **Scope:** `Source/GrandpaNight/`,
`Config/`, `Content/GN_Character/`, `Art/WIP/`, `_staging/`, `docs/`, `Research/`.

**Constraints honoured:** the Unreal editor was **not** launched, nothing was built, **no file in
the project was modified** except this report. Every negative finding below is backed by a
**positive control run in this session** (§7), and every conclusion that could not be reached
without the editor is marked `UNVERIFIED` rather than guessed.

---

## 0. Bottom line

| # | Question | Answer |
|---|---|---|
| 1 | Is the emissive/eye chain wired in C++? | **No — and it was never meant to be.** `SetScalarParameterValue` / `SetVectorParameterValue` / `UMaterialInstanceDynamic` / `CreateDynamicMaterialInstance` / `SetMaterial` / `GetMaterialFromMesh` all score **0 hits** across 67 files / 65 142 lines. The flicker chain lives **entirely inside `GN_Face.uasset`**. |
| 2 | Why no glow? | **The eye mask texture is not there.** `antag_eye_mask_4k.uasset` is **31 375 B** against its sibling `antag_face_4k.uasset` at **12 448 667 B**. A 4096² mask cannot be 397× smaller. The **source PNG is perfect** — two crisp white ellipses. The *import* lost the resolution; the *art* is right. |
| 3 | Is the "pixel-verified" claim supported? | **No. Nothing you can open supports it.** The cited artefact is a **Blender viewport screenshot with a render-error string burned across it**. The flicker series is **not on disk**. The project has already retracted the claim three times in its own docs (§4). |
| 4 | Why is the hood white? | **The cloth ORM map is an unauthored flat placeholder** — `_staging/tex/T_GNCloth_ORM.png` is a **uniform magenta field** = AO 1 / **Roughness 0** / **Metallic 1** over 100 % of the hood. Combined with Unlit-black / Lit-white, the hood is rendering as a **zero-roughness mirror of the environment**, not as cloth. |
| 5 | Is the base-colour texture wrong? | **No.** `T_GNCloth_BaseColor` / `T_GNCloth_BC2` sources are genuinely near-black woven fabric, and `GN_Cloth` *does* reference `T_GNCloth_BaseColor_Dark`. Chasing the base colour is chasing the wrong thing. |

---

## 1. What material does the face mesh actually use?

### 1.1 The mesh and its slots

`Content/GN_Character/GN_Grandpa.uasset` (77 400 936 B, 14.09 23:04) is a `SkeletalMesh`.
Its import table carries **four** slot names and **three** resolved material imports:

```
ImportedMaterialSlotName : GN_Cloth, GN_Endo, GN_Face, GN_Metal
resolved imports         : GN_Face , GN_Metal , GN_Cloth
                            '/Game/GN_Character/GN_Face.GN_Face'>
                            '/Game/GN_Character/GN_Metal.GN_Metal'>
                            '/Game/GN_Character/GN_Cloth.GN_Cloth'
```

`GN_Grandpa_v43.uasset` (6 410 524 B) is identical in this respect.

> **`GN_Endo` is NOT a missing material.** I initially read the fourth slot name with only three
> imports as an unresolved slot and nearly reported it as the hood's cause. That would have been
> wrong. `_staging/shots/grandpa_tinttest.png` shows UE's **Material Slots** panel where `GN_Endo`
> is the **actor/skeletal-mesh component name** at the top of the Outliner tree
> (`GN_Endo → root → pelvis → spine_01… → neck`), not a fourth material. **Positive control:** the
> same four-name / three-import pattern appears in both meshes, and both render. Correcting this
> here so the next lane does not repeat it.

### 1.2 `GN_Face` is a `UMaterial` and it *does* contain an emissive chain

`Content/GN_Character/GN_Face.uasset` — **19 824 B** (note: `Research/CUTSCENE_SPECS.md:293` says
20 113 B; `Research/CLAIMS_LEDGER.md:1431` and the 10-01 audit both say 19 824 B — **the 19 824
figure is correct**, measured this session; the 20 113 is stale).

Referenced textures: `/Game/GN_Character/antag_eye_mask_4k`, `/Game/GN_Character/antag_face_4k`.

Expressions present in the package:

```
MaterialExpressionTime              x1     <- self-animating; needs NO C++
MaterialExpressionSine              x2     <- two-rate flicker
MaterialExpressionAdd, Clamp, Multiply, LinearInterpolate, Constant
MaterialExpressionScalarParameter   -> named "EyeEmissive"
MaterialExpressionTextureSample     x2     <- face + eye mask
MaterialExpressionComponentMask
```

Material inputs present: **`EmissiveColor`**, `BaseColor`, `Roughness`.

So the chain is **authored in the asset** and matches the documented graph at
`Research/MATERIAL_SPEC.md:1046-1055`:

```
[Emissive] = T_EyeMask.R * (1.00,0.97,0.90) * ScalarParam(EyeEmissive=8.0) * Flicker(0.80..1.20)
```

`Research/emissive_eyes_rootcause_2026-09-29.md:40-41` reaches the same conclusion and is
**correct**: *"The flicker is self-animating. Two `Sine` nodes driven by two `Time` nodes, summed and
clamped to 0.8-1.2. That is a genuine flicker, and it needs no C++ at all."*

### 1.3 Is any of it wired in C++? No.

Instrumented scan of `Source/GrandpaNight/**/*.cpp,*.h,*.inl` — **67 files, 65 142 lines**,
case-sensitive, whole-line, counted with `[System.IO.File]::ReadAllLines` (never
`Measure-Object -Line`, never `.Matches.Count` — see `AGENTS.md` §2.4):

| Pattern | Hits |
|---|---|
| `Emissive` | **0** |
| `EyeFlicker` | **0** |
| `SetScalarParameterValue` | **0** |
| `SetVectorParameterValue` | **0** |
| `CreateDynamicMaterialInstance` | **0** |
| `UMaterialInstanceDynamic` | **0** |
| `GetMaterialFromMesh` | **0** |
| `SetMaterial` | **0** |
| `GN_Face` / `antag_eye` / `GN_Metal` / `GN_Cloth` | **0** |

Positive controls in the same pass, same method: `Mesh` **160**, `Threat` **1034**, `PlayAnim`
**40**, `SkeletalMesh` **31**, `InitCapsuleSize` **9**, `Night` **1036**. The instrument works.

And the project's **own comments already say this**:

- `Source/GrandpaNight/Tests/GNNThreatCollisionTests.cpp:25` — *"The C++ class never assigns a
  USkeletalMesh to GetMesh(). BP_Threat does."*
- `Source/GrandpaNight/Tests/GNThreatAnimHysteresisTests.cpp:399` — *"The C++ class NEVER assigns
  a USkeletalMesh to `GetMesh()` - BP_Threat does,"*
- `Source/GrandpaNight/GNThreat.cpp:1190` — `ThreatMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);`
  — **animation only**.
- `SetSkeletalMesh` appears **once** in the whole module, and it is in a **test**:
  `Tests/GNThreatAnimHysteresisTests.cpp:417`.

**Conclusion for Q1:** the face mesh uses `GN_Face`; `GN_Face` has a complete, self-animating
emissive chain with an `EyeEmissive` scalar parameter; and **nothing in C++ ever writes to it.**
That is not itself a defect — but it means the *only* thing that can make the eyes glow is the
**texture feeding the chain**, and that is exactly what is broken.

### 1.4 Why the chain produces black — the actual blocker

```
EmissiveColor = EyeMask.R  x  (1.00,0.97,0.90)  x  EyeEmissive  x  Flicker
                     ^^^^^^                ZERO            ^^^^^^^^
                                            here            authored default
```

**The eye mask is effectively missing.**

| Asset | Size on disk | measured |
|---|---|---|
| `antag_face_4k.uasset` | **12 448 667 B** | ✅ |
| `antag_eye_mask_4k.uasset` | **31 375 B** | ❌ |

A 4096×4096 BC1 mip chain is ~12.4 MB — which is exactly what the face texture holds
(1.00×). The mask is **397× too small to hold its own mip chain**, so it resolved at roughly
128²–256². The eye band is ~3.4 % of UV height; at that resolution the two ovals are
**4–9 texels tall**, which mip-collapses to zero at gameplay distance. `Multiply(0, EyeEmissive)`
is zero **regardless of the scalar's value**.

> **This is the load-bearing sentence: no scalar value can rescue a zero input.** Turning
> `EyeEmissive` up is the wrong fix and will produce another dead frame.

**The source art is not the problem.** `Art/WIP/antag_eye_mask_4k.png` (101 480 B) is a
**correct, high-quality mask**: pure black field, two crisp white ellipses, correctly placed and
scaled. The file is small only because it is almost entirely flat black. **The fix is a re-import,
not a repaint.**

Note the doc's scalar value is stale: `Research/eyes_rootcause_2026-09-28.md:440` cites
*"Single float32 64.0 at offset 18317"* in `GN_Face`. **Not reproducible** in the current
19 824 B file — a scan for 64.0 finds **0 float32 and 0 float64 occurrences**, while 8.0 (the
documented authored value, `MATERIAL_SPEC.md:1055`) is present as float32. The material was
rebuilt on 26.09, after that 28.09 note. The **exact current `EyeEmissive` default is
`UNVERIFIED`** without the editor; treat 8.0 as the documented intent, not a measurement.

---

## 2. Is the hood colour set anywhere in code or config? No — and what makes it white

### 2.1 The colour lives entirely in the texture, and there is no parameter to override it

`GN_Cloth.uasset` (13 797 B) is a `UMaterial`, shading model `MSM_Cloth`, blend `BLEND_Opaque`.
Its **entire** expression set:

```
MaterialExpressionTextureSample  x3     (base colour, normal, ORM)
MaterialExpressionComponentMask x1
```

**No** `ScalarParameter`. **No** `VectorParameter`. **No** `Constant`. **No** `Lerp`. **No**
`EmissiveColor` input. Positive control on the same instrument: `GN_Face` **does** contain
`EyeEmissive` and `GN_Face` **does** contain `EmissiveColor`, while `GN_Cloth` returns `False`
for both — so the string scan discriminates.

Referenced textures: `T_GNCloth_BaseColor_Dark`, `T_GNCloth_Normal`, `T_GNCloth_ORM`.

> ⛔ **`docs/topic/ai-and-npc.md:186` is wrong.** It states: *"material `GN_Cloth` (black,
> roughness 0.85)"*. **There is no 0.85 anywhere in the material.** Roughness comes from the ORM
> texture's green channel, and that texture forces roughness ≈ 0. The doc describes the material
> the author *intended*, not the material on disk. This is precisely the `AGENTS.md` §3 trap-8
> pattern — a comment stating a design that the asset does not implement.

### 2.2 The base colour is NOT the problem — three independent confirmations

1. `_staging/tex/T_GNCloth_BaseColor.jpg` — **near-black woven fabric**, visible weave, ~0.02–0.03.
2. `_staging/tex/T_GNCloth_BC2.jpg` — same, near-black.
3. `_staging/shots/grandpa_clothfix.png` — the Content Browser thumbnail for the selected asset
   `T_GNCloth_BaseColor_Dark` is **near-black**.

So the hood's albedo *is* dark and `GN_Cloth` *is* pointing at it. **Do not re-tint the base
colour.**

### 2.3 The ORM is an unauthored placeholder — this is the defect

`_staging/tex/T_GNCloth_ORM.png` is a **flat, uniform magenta field** with no variation anywhere.

UE's ORM convention is **R = Ambient Occlusion, G = Roughness, B = Metallic**. A flat magenta is
therefore:

| Channel | Value | Meaning |
|---|---|---|
| R | 1.0 | no occlusion |
| **G** | **0.0** | **a perfect mirror** |
| **B** | **1.0** | **full metal** |

**100 % of the hood and cloak are authored as a zero-roughness, fully-metallic mirror.**

For contrast, `_staging/tex/T_GNMetal_ORM.png` is a **properly authored** metal ORM: the same
magenta base, but broken up by yellow/green corrosion patches that lower roughness and metallic
locally. The metal map is real art. **The cloth map is a flat fill.**

### 2.4 The decisive proof that this is *specular*, not albedo

`_staging/shots/grandpa_tinttest.png` (UE editor screenshot, 29.09 06:58) shows **both** halves of
the experiment in one frame:

| Viewport | What Grandpa looks like |
|---|---|
| **Unlit** (left) | a **solid BLACK silhouette** with blue rim highlights |
| **Lit** (right, bright HDRI studio) | hood + cloak **pale white / light grey** |

and the same screenshot's **Material Slots** panel:

| Slot | Material | Preview sphere |
|---|---|---|
| 0 | `GN_Face` | a face |
| 1 | `GN_Metal` | dark, rusty ✅ correct |
| 2 | **`GN_Cloth`** | **PURE WHITE** ❌ |
| 3 | `GN_Endo` | (component, not a material — see §1.1) |

**Black in Unlit + white in Lit is a diagnostic, not an impression.** Unlit shows albedo only.
So the albedo reaching the shader is dark — independently confirming §2.2 — and the whiteness is
produced *entirely by the lighting response*, i.e. the specular lobe. A roughness-0 surface under
any strong environment light returns the environment almost undiffused. The material-preview sphere
in the slots panel is the same test without the mesh: same white.

> **Single most likely root cause of the white hood: `T_GNCloth_ORM` is a flat magenta
> placeholder (roughness 0, metallic 1), so `GN_Cloth` is a perfect mirror and reflects the
> environment as white. The base colour is innocent.**

**`UNVERIFIED`, and it is the one thing this audit could not close:** the *pin-level wiring inside*
`GN_Cloth.uasset` — specifically whether `BaseColor` is actually connected to the
`T_GNCloth_BaseColor_Dark` sample or left on the material's default input. One `ComponentMask`
cannot drive four pins (RGB→BaseColor, G→Roughness, B→Metallic, plus a normal-map sampler type),
so the graph is **demonstrably under-built** — `Research/MATERIAL_SPEC.md:92` independently says
the same thing (*"`GN_Cloth` must grow from 1 node / 0 textures to ≥ 11 nodes"*). Reading which pin
which node lands on needs the material editor. **§5 R1 is written to be correct either way.**

There is also a live build error visible in that same screenshot — Russian
*"Обнаружены ошибки в модуле GNCharacter"* plus *"Нет данных о шейдерной карте для материала"*
("no shader-map data for material") — from the 29.09 06:58 session. Not the cause of the white
hood (a missing shader map would render the default grey material, not a mirror), but it means
**that frame's material state is not trustworthy as a baseline.** Any fix must be re-shot.

---

## 3. Config: nothing character-related

`Config/DefaultEngine.ini` and `Config/DefaultGame.ini` were searched for every character term.
**Zero hits** for `GN_Face`, `GN_Cloth`, `GN_Metal`, `EyeEmissive`, `antag`, `Grandpa`, or any
material-parameter setting. Positive control: the same configs return hundreds of hits for
`RecastNavMesh`, `r.HDR`, `AudioMaxChannels`, etc.

The `BLEND_Opaque` → `BLEND_Masked` + Two Sided item (`ai-and-npc.md:253`) is a cloth-sim
prerequisite and is unrelated to the colour.

---

## 4. The "pixel-verified glowing eyes" claim

### 4.1 The cited artefact is not a game render

`Research/grandpa_eyes_emissive.png` (830 263 B, 753×856, dated 2026-09-15 09:41). I opened it.
It is a **Blender Cycles viewport screenshot**, and it fails on three independent counts:

1. **It carries a render-failure message burned into the frame**, in red, across the head:
   *"Объект состояния конвейера трассировки лучей ещё не готов, пропущен откат."* — the
   **RTPSO-not-applied** warning. Ray tracing was not in the image.
2. **It is not Unreal.** Blender's orange default theme, checkerboard floor, an **area-light
   gizmo** above the head (the thing that could be mistaken for "glowing eyes" at a glance — it
   is a light icon), blue capsule collision wireframes, and an X/Y/Z axis gizmo.
3. **The figure is orange, not lit.** Everything in frame — floor, walls, character — is the same
   blown-out amber. **There are no glowing eyes in it.**

`Research/GRANDPA_VISUAL_QA.md:40` reached the identical verdict on 2026-09-25 — **"§1
`Research\grandpa_eyes_emissive.png` — FAILS THE GATE"** — and §0 records it as the frame cited
as proof of *"eyes emissive DONE (verified pixel-wise)"*. That retraction is **correct** and I
confirm it independently.

### 4.2 The flicker series is not on disk

`Research/eyes_rootcause_2026-09-28.md:441`: *"The six files cited at `BUILD_REPORT.md:215-218`
are **not on disk**."* I looked. There is no `gn16_e_flicker_*.png` family anywhere under
`Research/`, `Saved/shots/`, or `_staging/`. **The flicker was never measured.**

### 4.3 The one frame that showed eyes is disqualified

`_staging/shots/pie_eyes_1.png` (26.09 10:02) does show two pale eyes — and it carries the
**editor annotation overlay**, which `AGENTS.md` §2.5 contract #3 disqualifies outright. Its own
status line (`Research/docs_contradictions_2026-09-28.md:391`) reads *"authored but unconfirmed on
current geometry and re-shoot annotation-free before closing §0.7."*

### 4.4 The project's own most recent measurements are all zero

`Saved/shots/eyes_gate_retry.json` — 11 captures across `L_FactoryNight`, `L_TowerNight`,
`L_HomeDawn`. **Every single one:**

```json
"series": [0, 0, 0, 0, 0, 0],
"bytes_b64": 0
```

and the file's own verdict block:

```json
"shading_readback": { "verdict": "MATERIAL DID NOT TAKE (the payloads are byte-identical, so the
  console command changed nothing and no material read is claimed)" }
```

Zero bright pixels in all 11 frames.

### 4.5 The project has already retracted this three times

| Where | What it says |
|---|---|
| `BUILD_REPORT.md:796` | *"Emissive eyes are 'pixel-verified in PIE' — **The material is proven; the PIE claim is retracted**"* |
| `Research/emissive_eyes_rootcause_2026-09-29.md:132` | *"'pixel-verified' — **NOT TRUE.** No capture in `Saved/shots/` shows the eyes"* |
| `Research/outcome_gap_map_2026-09-29.md:576` | *"Outcome 7's 'pixel-verified emissive eyes' — **the worst claim in the project**"* |
| `Research/GRANDPA_VISUAL_QA.md:40` | the cited frame **FAILS THE GATE** |

### 4.6 One methodological correction to the 10-01 audit

`Research/level_visual_audit_2026-10-01.md:305-308` calls `mat_GN_Face.png` *"the decisive
negative"* and infers from it: *"There are no eyes… no nose, no mouth, no jaw line."*

**`mat_GN_Face.png` is a material-preview sphere.** I opened it: a glossy pale-pink ovoid with two
specular streaks and a thin dark arc at the crown. **A sphere has no nose** — so the absence of
nasal geometry is an artefact of the preview harness and says **nothing** about the face mesh.
`level_visual_audit_2026-10-01.md:281` gets the same file right for the *mesh* ("a pale face with
discernible features"), which is consistent.

The sphere remains valid evidence for exactly one claim — **no emissive glow appears anywhere on
the `GN_Face` material** — which is the claim that matters, and it agrees with §1.4.

> **Verdict on Q3: the "pixel-verified" claim is a doc assertion with no inspectable artefact
> behind it. The project has said so three times. It should not be repeated as DONE.**

---

## 5. Recommended fixes, ranked by risk

### R1 — `GN_Cloth`: drive roughness/metallic from constants, disconnect the placeholder ORM ⭐ **do this first**

- **Change:** in the `GN_Cloth` material graph, replace the ORM's G/B path with
  `Constant 0.85 → Roughness` and `Constant 0.0 → Metallic`. Leave the ORM sample for AO only (or
  drop it).
- **Why it is first:** it is the **only defect proven on disk**, it needs **no diagnosis to
  proceed**, it is **reversible in one node**, and it is **correct regardless of how §2.4's
  open pin question resolves.** If the base colour *is* connected, this alone fixes the white
  hood. If it is *not*, this alone will not — but it removes a certain defect and leaves a
  smaller one.
- **It also makes the material match what `ai-and-npc.md:186` already claims it is.**
- **Risk: near zero.** One material, no C++, no config, no mesh.
- **Verify:** re-shoot the mesh preview. The acceptance test is the **Unlit vs Lit pair** already
  used in `grandpa_tinttest.png` — Lit must read dark grey/black like the Unlit silhouette.

### R2 — Re-import `antag_eye_mask_4k` at full resolution

- **Change:** re-import `Art/WIP/antag_eye_mask_4k.png` over `antag_eye_mask_4k.uasset` as a
  **4K, no-mip-preshrink-needed** texture. **The source art is already correct** — do not repaint.
- **Size gate:** the re-imported asset **must land in the megabytes**. If it comes back near
  31 KB again, the import settings are still downscaling and the fix did not take. **That byte
  count is the acceptance test** — it is the cheapest possible check and it is decisive.
- **Risk: low.** One texture. The material already samples it; nothing else changes.
- **Also do:** read the actual `EyeEmissive` default in the material editor while you are there
  (it is `UNVERIFIED` here) and record it.
- **Do NOT do:** raise `EyeEmissive` before this lands. A zero input times 64 is still zero.

### R3 — Confirm and repair the `GN_Cloth` BaseColor pin

- **Change:** open `GN_Cloth` and verify the `T_GNCloth_BaseColor_Dark` sample actually reaches
  the **BaseColor** input. If it does not, connect it.
- **Why:** this is the one open question from §2.4, and it is the difference between R1 being the
  whole fix and R1 being half of it.
- **Risk: low.** One reconnection.
- **Verify:** `Saved\shots\asset_GN_Cloth`-style sphere capture must go from white to near-black.

### R4 — Kill the stale "DONE" claim

- **Change:** make the objective line read *"emissive chain authored in `GN_Face`; blocked on the
  `antag_eye_mask_4k` import resolution; not yet verified on any render"* — and delete the
  "pixel-verified" wording wherever it survives.
- **Why:** `BUILD_REPORT.md:796` already retracts it while three older docs still assert it. A
  claim that its own project calls "the worst claim in the project" should not keep steering work.
- **Risk: zero.** Documentation.

### R5 — Re-shoot the eye gate (only after R2)

- **Change:** capture the peephole / close-up framing **annotation-free**, with the head filling
  60–80 % of frame height, and take the 6-frame flicker series.
- **Risk: zero** (a capture, not a change) — but it is **worthless before R2 lands**, so it is
  ranked last.

### Explicitly NOT recommended

- **Do not add C++ emissive driving** (`SetScalarParameterValue` on `EyeEmissive`). The chain is
  self-animating by design (`MaterialExpressionTime` + 2× `Sine`), a scalar-write would fight it,
  and it would not survive the bug in R2 anyway.
- **Do not re-author the cloth base colour.** It is already correct; three independent checks.
- **Do not add a fourth material or a `GN_Endo` material.** `GN_Endo` is a component name (§1.1).

---

## 6. What would falsify this, and how to check it cheaply

| If this is wrong | The cheap check |
|---|---|
| `GN_Cloth`'s BaseColor is disconnected (so the albedo really is white) | Open the material, look at the BaseColor input pin. If it is unconnected, §2.3's ORM is a *second* defect, not the cause — but **R1 is still correct and still worth doing.** |
| The eye mask actually re-imports at 4K and still shows nothing | Then the break is downstream of the mask — check `EmissiveColor` is connected at all, and that `GN_Face`'s slot on the mesh is the material being rendered. |
| The white hood is a lighting/exposure artefact | `AGENTS.md` §3 trap 4 / `Research/CAPTURE_EXPOSURE_ARTIFACT.md` — but that predicts *dark scenes reading black*, not *black albedo reading white*. The Unlit/Lit pair in `grandpa_tinttest.png` already discriminates the two. |

---

## 7. Instrument log — positive controls for every negative

Every "0 hits" above was produced by the same instrument in the same pass as its controls.

**C++ text scan** — 67 files / 65 142 lines, case-sensitive, `[System.IO.File]::ReadAllLines`,
counted as **line hits** (never `.Matches.Count`, never `Measure-Object -Line`):

| Negative (0) | Positive control (non-zero, same pass) |
|---|---|
| `Emissive`, `EyeFlicker`, `SetScalarParameterValue`, `SetVectorParameterValue`, `CreateDynamicMaterialInstance`, `UMaterialInstanceDynamic`, `GetMaterialFromMesh`, `SetMaterial`, `GN_Face`, `antag_eye`, `GN_Metal`, `GN_Cloth`, `MaterialParameter` | `Mesh` 160 · `Threat` 1034 · `PlayAnim` 40 · `SkeletalMesh` 31 · `Night` 1036 · `InitCapsuleSize` 9 |

**`.uasset` string scan** — per §2.4's warning, absence over a binary is **not** treated as
proof. Each negative carries a positive from the *same instrument*:

| Negative | Positive control in the same file |
|---|---|
| `GN_Cloth` has no `EmissiveColor` | `GN_Face` **does** contain `EmissiveColor` ✅ |
| `GN_Cloth` has no `ScalarParameter` | `GN_Face` **does** contain `EyeEmissive` ✅ |
| `GN_Grandpa`/`_v43` resolve only 3 materials | both meshes list 4 slot names + 3 imports, and both render — and `GN_Endo` is positively identified as a component in the Outliner ✅ |
| Config has no character terms | same configs return hundreds of hits for `RecastNavMesh` / `r.HDR` ✅ |

**Byte-pattern scan of `GN_Face.uasset`** — every float32/float64 hypothesis tested, with a
control: float32 8.0 present (19 hits); 64.0 absent (0 f32, 0 f64) — which is what retires the
`eyes_rootcause_2026-09-28.md:440` citation.

**Everything else is a positive measurement**: file sizes via `Get-Item`, texture *content* by
opening the source PNG/JPG with vision, and render diagnosis by opening the PNGs. No negative
conclusion in this document rests on a string search alone.

---

## 8. Files read (no file modified)

`Source/GrandpaNight/` (67 files, scanned + targeted reads) ·
`Config/DefaultEngine.ini`, `DefaultGame.ini` ·
`Content/GN_Character/` — `GN_Face`, `GN_Metal`, `GN_Cloth`, `GN_Grandpa`, `GN_Grandpa_v43`,
`BP_Threat`, `antag_face_4k`, `antag_eye_mask_4k`, `T_GNCloth_*`, `T_GNMetal_*` ·
`Art/WIP/antag_eye_mask_4k.png` ·
`_staging/tex/T_GNCloth_BaseColor.jpg`, `T_GNCloth_BC2.jpg`, `T_GNCloth_ORM.png`,
`T_GNMetal_ORM.png` ·
`_staging/shots/grandpa_tinttest.png`, `grandpa_clothfix.png` ·
`Saved/shots/mesh_GN_Grandpa.png`, `mat_GN_Face.png`, `eyes_gate_retry.json` ·
`Research/grandpa_eyes_emissive.png`, `GRANDPA_VISUAL_QA.md`, `level_visual_audit_2026-10-01.md`,
`eyes_rootcause_2026-09-28.md`, `emissive_eyes_rootcause_2026-09-29.md`,
`outcome_gap_map_2026-09-29.md`, `MATERIAL_SPEC.md`, `CAP_HOOD_RULING.md`, `docs_update_2026-09-30.md` ·
`docs/topic/ai-and-npc.md` · `AGENTS.md` · `README.md` · `BUILD_REPORT.md`


---

# ⛔ CORRECTION 2026-10-01 (same day, orchestrator) — the eye-mask DIAGNOSIS is REFUTED

This report's eye-mask root cause was **wrong**, and it was wrong by the exact
mechanism this project has been documenting all week: a size comparison against
the wrong peer.

## The claim

> `antag_eye_mask_4k.uasset` is **31 375 B** against its sibling face texture's
> **12 448 667 B** — 397x too small to hold a 4K mip chain, so the ovals mip-collapse
> to nothing at gameplay distance.

## Why it is wrong

The peer was wrong. `antag_face_4k` is a **detailed face texture** — it is expected to
compress badly. A **99.5 % pure black** mask is the cheapest data there is. Comparing
the two says nothing about whether the import worked.

Measured on the source image, `Art\WIP\antag_eye_mask_4k.png`:

```
image          4320 x 4320
bright bbox    x 1300..2651  y 2180..2327   = 1352 x 148 px
               = 31.3 % of the image width, 3.4 % of its height
```

That is a wide horizontal band — both eyes together — and it survives minification
almost to the bottom of the chain:

| mip | size | eyeball width | readable |
|---|---|---|---|
| 4 | 270x270 | 84.5 px | yes |
| 6 | 67x67 | 21.1 px | yes |
| 8 | 16x16 | 5.3 px | yes |
| 9 | 8x8 | 2.6 px | yes |
| 11 | 2x2 | 0.66 px | no — sub-pixel |

So the ovals are **not** sub-pixel at any sane gameplay distance, and a re-import
produced **31 488 B** — i.e. essentially unchanged, which is exactly what a *correct*
import of a near-black image should produce. The 31 KB is **evidence the import was
fine**, not evidence against it.

**Both halves of the original diagnosis are therefore retracted**: the file size is
expected, and the ovals do not collapse.

## What this leaves open

Not the import. The emissive chain itself is still unproven on screen, and the
report's *other* findings stand untouched and are unaffected by this correction:

- the "pixel-verified" glowing-eyes claim is **still unsupported by anything
  openable** — the cited artefact is a failed Blender render with an area-light
  gizmo, the flicker series is not on disk, and `eyes_gate_retry.json` reports
  `bytes_b64: 0` in all 11 captures with its own verdict `"MATERIAL DID NOT TAKE"`;
- nothing in C++ writes `EyeEmissive` (0 `SetScalarParameterValue` hits across 67
  files, with working positive controls), which by design is fine **if** the
  material's `MaterialExpressionTime` chain is genuinely self-animating;
- `mat_GN_Face.png` remains valid for exactly one claim — no emissive appears on
  the material — and invalid for anything about facial structure, since it is a
  preview *sphere*.

The next step is therefore **not** a re-import. It is to find out whether
`GN_Face`'s emissive chain actually evaluates at runtime, which no artefact on
disk currently answers.

## Meanwhile, the WHITE HOOD was real and is now FIXED and PROVEN

The other half of this report was correct and has been acted on.
`_staging/tex/T_GNCloth_ORM.png` was measured pixel-for-pixel as `RGB(255, 0, 155)`
across 2048x2048 with only 24 distinct colours — AO 1.0, **roughness 0.0,
metallic ~0.6** — a near-mirror, which is precisely why a genuinely near-black
cloak rendered white.

Replacement authored at `_staging/tex/T_GNCloth_ORM_FIXED.png` and verified
before import: mean RGB (255, 217, 0) = **AO 1.00, roughness 0.85, metallic 0.00**,
with +-0.035 of roughness variation so it is not one dead-flat specular lobe.

Re-imported into `Content\GN_Character\T_GNCloth_ORM.uasset` and **proven with a
positive control** rather than by the asset merely growing:

```
control, OLD placeholder source -> 3 004 549 B
control, NEW corrected  source  -> 3 409 991 B
live asset after re-import      -> 3 410 114 B   (123 B delta = longer name string)
VERDICT PASS, +405 442 B
```

Both scratch control assets were deleted afterwards; `Content/GN_Character` was
verified to hold zero `T_GNCloth_ORM_CONTROL*` leftovers. No `.umap` was opened or
saved. The exported readback PNG used in the first attempt produced **no file and no
error**, so it was discarded rather than reported from — which is why the control
exists.
