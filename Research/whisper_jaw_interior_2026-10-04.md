# Whisper-jaw interior reveal — task #16, read-only lane, 2026-10-04

> **Lane:** READ-ONLY. No build, no tests, no editor, no `.uasset` touched. The only file written
> is this one. Every claim below carries `file:LINE` + exact text, or a byte / name-table match
> from a session-2026-10-04 command. `rg` is not installed; line counts are
> `[System.IO.File]::ReadAllLines`; every zero is paired with a known-positive control.
> Anything not checkable from bytes is marked **UNVERIFIED** rather than guessed.

---

## 0. HEADLINE — is an interior reveal possible on `GN_Face` as configured?

**No. Not as configured, and for two independent reasons — either one alone is sufficient.**

1. **Blend mode.** `GN_Face.uasset` (21 187 B) carries exactly one `BLEND_*` string:
   **`BLEND_Opaque`**. Its material inputs include `BaseColor`, `EmissiveColor`, `Roughness`,
   `Alpha` — and **`Opacity` and `OpacityMask` are both absent** (exact-match, §1.2). An opaque
   material writes every pixel of its own surface: there is no alpha test and no translucency, so
   the face plate can never become a hole. **An opaque material cannot reveal an interior. Ever.**
   Any route to a real reveal needs `BLEND_Masked` + a connected `OpacityMask`, or
   `BLEND_Translucent`.
2. **Geometry.** There is nothing behind the plate to reveal. The face is a **photo-projected
   mask** — `Research\GRANDPA_VISUAL_QA.md:167-170`: *"the mask is a grid built from the **478
   MediaPipe landmarks** of `antag.png`, and the grid was laid out over the **face-crop bounding
   box**."* No cavity mesh, no mouth interior, no inner teeth exist in any asset: zero files
   matching `*cavity*` / `*mouth*` / `*teeth*` under `Art\` or `_staging\` except the three
   **texture-painting scripts** and the `jaw*` renders (§3c).

**What *is* possible today on the material as-is:** a painted dark region. The graph already has
`Multiply`, `LinearInterpolate`, `ScalarParameter`, `Sine`, `Time`, `Clamp`, `Constant` and an
`Alpha` input, so `Lerp(BaseColor, near-black, MouthOpen × MouthMask)` needs no blend-mode change
and no new input. **That is not a reveal, it is a shadow on a photo — and it has already been
built, three times, and thrown away three times** (§3c, SHA256-proven).

⛔ **And the honest finding underneath it: two separate lanes already recorded that this
requirement is not written down anywhere.** `Research\CAP_HOOD_RULING.md:279-281`: *"I grepped
every `Research/*.md` for `cavity` / `полост` / `mouth interior` / `tongue` and the only hits are
**wrinkle-cavity in the texture-baking pipeline**… **There is no documentation of a
mouth-interior requirement anywhere in `Research/`.** Recording it as `UNVERIFIED`."* And
`Research\BEAT_SHEET.md:267`: *"| 12 | The dark mouth-interior cavity | **Not found in any Research
doc I read**… Stated as owed by todo #16 in my brief; **I could not corroborate it on disk.**
Treat as `UNVERIFIED`."* So the requirement's provenance is **the #16 brief itself** — it is a
lane instruction, not a GDD clause (§2.4).

---

## 1. What exists today — `GN_Face` read as bytes

### 1.1 The complete expression set

The classes below are the **only** `UMaterialExpression` subclasses the package references.
A material cannot instantiate a class it does not import, so this list is exhaustive, not a
sample.

| Class | Present |
|---|---|
| `MaterialExpressionAdd` | ✅ |
| `MaterialExpressionClamp` | ✅ |
| `MaterialExpressionCollection` | ✅ (MaterialParameterCollection sampler) |
| `MaterialExpressionConstant` | ✅ |
| `MaterialExpressionLinearInterpolate` | ✅ |
| `MaterialExpressionMultiply` | ✅ |
| `MaterialExpressionScalarParameter` | ✅ |
| `MaterialExpressionSine` | ✅ |
| `MaterialExpressionTextureSample` | ✅ |
| `MaterialExpressionTime` | ✅ |
| `MaterialExpressionEditorX` / `EditorY` / `Guid` | ✅ (editor-only bookkeeping) |

**Negatives, each with a positive control from the same array** (`BaseColor`, `BlendMode`,
`MaterialDomain` all returned PRESENT, so the instrument reads this array):

`MorphTarget` **absent** · `Morph` **absent** · `BlendShape` **absent** ·
`MaterialExpressionVertexInterpolator` **absent** · `WPO` **absent** ·
`WorldPositionOffset` **absent** · `OpacityMask` **absent** ·
`MaterialExpressionOpacityMask` **absent** · `MaterialExpressionSubtract` **absent** ·
`MaterialExpressionPower` **absent** · `MaterialExpressionSaturate` **absent** ·
`MaterialExpressionIf` **absent** · `MaterialExpressionSmoothStep` **absent** ·
`MaterialExpressionDistance` **absent** · `MaterialExpressionFresnel` **absent** ·
`MaterialExpressionNormal` **absent** · `MaterialExpressionAppendVector` **absent** ·
`MaterialExpressionDotProduct` **absent** · `MaterialExpressionDesaturation` **absent** ·
`MaterialExpressionDepthFade` **absent** · `MaterialExpressionScreenPosition` **absent** ·
`MaterialExpressionTextureSampleParameter2D` **absent**.

> ⚠️ **`bHasVertexInterpolator` and `bHasWorldPosition` DO appear in the name table.** They are
> **not** evidence of a vertex path. They are `UMaterial` bitfield *property names*, which a
> name table carries whether or not the value is set — the project's own Sequencer precedent,
> `AGENTS.md` §2.5: *"A package's NAME TABLE keeps every name ever referenced."* There is **no
> `MaterialExpressionVertexInterpolator` node**, which is the thing that would actually make
> vertex animation possible.

### 1.2 Inputs, blend mode, shading — exact-match

| Material input | In `GN_Face`? |
|---|---|
| `BaseColor` | ✅ PRESENT |
| `EmissiveColor` | ✅ PRESENT |
| `Roughness` | ✅ PRESENT |
| `Alpha` | ✅ PRESENT |
| **`Normal`** | ⛔ **ABSENT** |
| **`Opacity`** | ⛔ **ABSENT** |
| **`OpacityMask`** | ⛔ **ABSENT** |
| `Metallic` / `Specular` / `AmbientOcclusion` | ⛔ ABSENT |
| `SubsurfaceColor` | ⛔ ABSENT |
| `WorldPositionOffset` / `PixelDepthOffset` | ⛔ ABSENT |
| `Anisotropy` / `Tangent` / `EmissiveStrength` | ⛔ ABSENT |

- **Blend mode: `BLEND_Opaque`** — the only `BLEND_*` string in the package. `BlendMode` and
  `MaterialDomain` both PRESENT (controls). No `BLEND_Masked`, no `BLEND_Translucent`.
- `MD_Surface` · `MSM_DefaultLit` · `TLM_VolumetricNonDirectional`.
- **`GN_Face` has NO `Normal` input** — ⛔ this **confirms** the inherited claim from
  `AGENTS.md` §4 (AAA art detail row) and `AGENTS.md` §3 trap 8's note that pores and SSS
  "cannot run on it". `MaterialExpressionNormal` is absent *and* there is no `Normal` input to
  receive one, so even adding a normal node would have nowhere to go.

**Named parameters / nodes found (exact strings):**

| Name | Note |
|---|---|
| `FlickerMin` | Desc, verbatim: `E4 breath window FlickerMin (wired to the emissive Clamp)` |
| `FlickerMax` | Desc, verbatim: `E4 breath window FlickerMax (wired to the emissive Clamp)` |
| `EyeEmissive` | the eye emissive scalar |
| `ConstB` | a scalar parameter; **purpose UNVERIFIED** from bytes |
| `antag_face_4k` | texture, sampler `MDR_ColorNormalRoughness` |
| `antag_eye_mask_4k` | texture, the eye mask |

So the graph is, in plain terms: **two texture samples into BaseColor and Emissive, a Sine×Time
breath chain into a Clamp bounded by `FlickerMin`/`FlickerMax`, driving `EyeEmissive` into
`EmissiveColor`.** There is no mouth path, no cavity path, and no alpha path in it at all.

### 1.3 Is there any opacity / morph / vertex-animation path? Is there a blend shape?

| Question | Answer | Evidence |
|---|---|---|
| Any opacity path? | **No usable one.** `Alpha` exists as an input but `BLEND_Opaque` has no `Opacity`/`OpacityMask` to route it to. | §1.2 |
| Any morph path? | **No.** No morph expression class, and zero morph assets (§3b). | §1.1, §3b |
| Any vertex-animation path? | **No.** No `VertexInterpolator` node, no `WorldPositionOffset` input. | §1.1 |
| Is there a blend shape / `MorphTarget` asset? | **No — zero.** `MorphTargets` appears as a *property name* in `GN_Grandpa.uasset`; the array is empty. | §3b |

### 1.4 What must change for an interior reveal to be possible at all

Ordered, and **all four are required** — this is not a one-line material toggle:

1. **`GN_Face` → `BLEND_Masked`, with `OpacityMask` connected** to a small dedicated aperture
   mask. Do **not** repaint the 4K face for this: a 512² R8 texture is enough and the 4K is
   12 448 667 B of photographic skin that `GRANDPA_VISUAL_QA.md:263` has already **APPROVED** in
   its closed-mouth form.
2. **New geometry: a mouth cavity** — a closed pocket behind the aperture, plus optional endo
   teeth, skinned to the `jaw` bone. This is Blender work and it does not exist (§3a).
   `tpdo.txt:5688` already names the exact deliverable: *"(+ optional endo-teeth) behind jaw-bone
   reveal for the тс-с-с whisper (currently the open jaw shows no interior)."*
3. **A jaw-open pose authored on the rig** and reaching UE through the anim import (§3a).
4. **A trigger in C++** — there is none today, in any form (§6).

⚠️ **Interaction worth knowing before step 1:** `GRANDPA_VISUAL_QA.md:156-174` (defect 2) records
that the mask is *"a hard-edged rectangle of photographic face"* with visible straight side and
bottom edges and jagged silhouette steps. **If the plate edge is inside the frame, a masked
aperture will not be the thing you see — the rectangle will be.** Fixing the plate edge
(alpha-mask the mask to the head outline, per that document's own fix) is a prerequisite for the
reveal to read, not an optional extra.

---

## 2. What `jaw5` actually specified

### 2.1 `jaw5` EXISTS — it is a render family, not a written spec

**17 `jaw*` PNGs on disk**, all in `E:\GNight\Art\WIP`, all 2026-09-14 22:39–23:13. The three
named in the docs, plus the two crops and the gameplay frame:

| File | Bytes | mtime |
|---|---|---|
| `jaw5_closed.png` | 1 239 987 | 14.09.2026 23:09:45 |
| `jaw5_whisper.png` | 1 236 181 | 14.09.2026 23:09:46 |
| `jaw5_open.png` | 1 230 211 | 14.09.2026 23:09:48 |
| `jaw5_open_crop.png` | 1 801 061 | 14.09.2026 23:10:51 |
| `jaw5_whisper_crop.png` | 1 876 296 | 14.09.2026 23:10:51 |
| `jaw5_gameplay.png` | 1 036 301 | 14.09.2026 23:13:39 |

(Chain: `jaw_` 22:39 → `jaw2_` 22:43 → `jaw3_` 22:52 → `jaw4_` 23:01 → **`jaw5_` 23:09–23:13**,
per `Research\RESEARCH_INDEX.md:127` and `docs\topic\ai-and-npc.md:219-220`.)

### 2.2 The verdict of record — quoted

`Research\GRANDPA_VISUAL_QA.md:132` — the section heading:

> `## 2. `Art\WIP\jaw5_gameplay.png` — mouth correct, four defects`

`:137-138`:

> **✅ CLOSED MOUTH IS CORRECT — APPROVED, KEEP IT.** The jaw5 closed-mouth design is the current
> approved baseline. Nothing below is a request to change it.

`:263` — the baseline table:

> | Closed mouth (jaw5) | ✅ **APPROVED** — keep |

`:241-245` — ⛔ **the renders cannot show the thing this task is about**:

> **Second gap — the textures are in none of the renders.** The `jaw5_*` family is a **Blender
> render showing untextured materials**. The 4K face and eye textures … appear in **zero** of the
> Blender renders.

`:224`:

> **No verified visual frame of the current Grandpa exists.** The renders predate the asset.

`:233-236` — the renders are also a version behind:

> `GN_Grandpa.fbx` was exported at **23:01:56 on 14.09**, which is **5 h 44 m 05 s BEFORE** the
> live scene `GN_Endo_v40.blend` was saved at **04:46:01 on 15.09**. … **Therefore the
> `GN_Grandpa.uasset` imported into UE is v39-era geometry, not v40.**

### 2.3 What `jaw5` therefore does and does not authorise

✅ **Authorises, and this is binding:** closed mouth at rest. Any deliverable that shows an open
mouth in the rest pose is a **FAIL against an approved design**, not a creative choice.

❌ **Does not authorise, and I am not inventing it:** there is **no written `jaw5` specification
document.** What exists is a *visual record* — an approved closed rest pose and an open/whisper
variant — plus the mechanism note below. ⛔ **And no interior/cavity requirement is written down
anywhere in `Research\`** (§0, quoting `CAP_HOOD_RULING.md:279-281` and `BEAT_SHEET.md:267`).

### 2.4 The one real mechanism note — and it changes the shape of the work

`AGENTS.md.bak-20260925-213908:55` (the pre-restore backup; verbatim):

> - **Деформация челюсти:** маска имеет Armature-модификатор + vertex groups head/jaw
>   (градиент по линии рта z≈1.645) — подбородочная часть маски шевелится при открытии рта
>   (для «тс-с-с»).

*(Jaw deformation: the mask has an Armature modifier + head/jaw vertex groups, gradient along
the mouth line z≈1.645 — the chin part of the mask moves when the mouth opens, for the
"тс-с-с".)*

**This is the design's own answer to "how does the mouth open", and it is not a material trick:**
the mask's chin is weighted to the `jaw` bone in the rig, with a gradient at the mouth line.
**A morph target is therefore not what the design calls for** — the rig already carries the
mechanism. It also means the jaw-open must be authored as a **pose on the existing rig**.

### 2.5 One inherited claim that is REFUTED by disk

`Research\aaa_model_detail.md:10` (the todo #16 brief) claims:

> VLM gameplay-gate (2.5m) verdict: face + glowing eyes + open whisper mouth READ CORRECTLY.

⛔ **Refuted.** It is a VLM/`ask-eyes` verdict — which `AGENTS.md` §4.1 explicitly demotes: *"`ask-eyes.ps1` / Qwen3-VL is a fallback, not the gate."* It also contradicts the SHA256 finding in §3c (the painted open mouth is not on disk), and it is the same species of claim as the E4 lesson in §5. **Do not inherit it.**

---

## 3. The three routes, with evidence

### (a) Bone-driven jaw rotation — the design's own mechanism

**The bone is real.**
`GN_Grandpa_Skeleton.uasset` (6 794 B) full name table, 24 bones, exact strings:

```
root  pelvis  spine_01  spine_02  spine_03  neck  head  jaw  GN_Endo
clavicle_L  clavicle_R  upperarm_L  upperarm_R  forearm_L  forearm_R
hand_L  hand_R  fingers_L  fingers_R  thigh_L  thigh_R  shin_L  shin_R
foot_L  foot_R
```

Capital laterals. Controls on the same array: `head` **PRESENT**, `GN_Endo` **PRESENT**.

**It articulates in the rig, and the project has measured that it can.**
`Source\GrandpaNight\GNThreat.cpp:598-601` (verbatim):

> `*  The four forward-bearing bones - foot_L, foot_R`
> `*             (toes) and head, jaw (chin) - each read +90.000 deg, spread 0.000 deg.`
> `*  CONTROLS: pelvis->head 63.00 cm and pelvis->jaw 78.50 cm both match Blender exactly (0.00 cm`
> `*  delta), and both are rotation invariant, so they test the instrument rather than the idea.`

⛔ **`jaw` is the CHIN bone** (`:599`), forward-bearing, 78.50 cm from the pelvis. So rotating it
is a chin drop — correct for the mechanic.

**What drives it today — and this is the finding that matters.**
All four AnimSequences reference the right skeleton — `/Game/GN_Character/GN_Grandpa_Skeleton`
is **PRESENT** in each of Idle, Walk, Charge, Grab. But their bone names do **not** match the
skeleton:

| Asset | bone-like names | `head_CONTROL` | `jaw_CONTROL` |
|---|---|---|---|
| `…_Idle` | 25 | ✅ | ✅ |
| `…_Walk` | 26 | ✅ | ✅ |
| `…_Charge` | 25 | ✅ | ✅ |
| `…_Grab` | 25 | ✅ | ✅ |

Every anim track name is **`lowercase(skeleton bone) + "_CONTROL"`** — `clavicle_l_CONTROL`
against skeleton `clavicle_L`, `gn_endo_CONTROL` against `GN_Endo`. Meanwhile the Idle name table
also carries ControlRig machinery: `ControlRig`, `MovieScene`,
`Default__MovieSceneControlRigParameterSection`, `Sections`, `Tracks`, `TrackName`,
`ParentAsset`, `TrackColor`, `EditorData`, `bPopulated`, `Signature`, `RawDataGuid`, `EaseIn`,
`EaseOut`, `Easing`, `Linear`, `NumberOfSampledKeys`, `SequenceLength`, `ApplyMode`, `BlendType`.

And in that same array, exact-match: **`TrackToSkeletonMap` absent · `CompressedData` absent ·
`BoneTree` absent** (controls: `Skeleton` PRESENT, `AnimNotifyList` PRESENT,
`NumberOfSampledKeys` PRESENT, `SequenceLength` PRESENT).

> **Reading:** these anims carry a **ControlRig** section, not a classical bone-track map. The
> `_CONTROL` names are ControlRig control names, not skeleton bones.
>
> **Therefore:** whether `jaw_CONTROL` carries **any keyframe** is **UNVERIFIED**. Key data lives
> in a compressed binary blob that a string scan cannot read. I am not going to guess. Two
> possible readings remain open and both are consistent with the bytes:
> (i) the ControlRig drives the `jaw` bone and a jaw-open pose exists somewhere in the 4 clips;
> (ii) `jaw_CONTROL` is present as an unanimated control and **no jaw-open pose is authored at
> all.**
>
> **This is the single cheapest thing left to check and it is a 30-second editor question, not a
> research question: open `GN_Grandpa_Anim_GN_Endo_GN_Charge`, select `jaw_CONTROL`, and look.**
> Route (a)'s cost is entirely different depending on which answer you get.

⛔ **And a physics claim that is refuted.** `_staging\build\PHYSICS_REBUILD.md:116` states:

> **`jaw`, R 5.0, `bContributeToMass = false`.** The jaw articulates for the "тс-с-с" whisper, but
> a *collision* body for it adds nothing …

**There is no `jaw` body in the shipped PhysicsAsset.** `GN_Grandpa_PhysicsAsset.uasset` (5 248 B),
exact-match with controls: **`pelvis` PRESENT · `spine_03` PRESENT · `jaw` ABSENT · `head` ABSENT
· `neck` ABSENT · `clavicle_L` ABSENT**; `SkeletalBodySetups` PRESENT, 162 unique strings. That is
**2 bodies**, which matches `AGENTS.md` §4's *"2 bodies on 24 bones."* So `PHYSICS_REBUILD.md:116`
is a **stale/false claim** — do not use it as evidence that the jaw is wired for anything. (It is
not load-bearing for this task — a jaw collision body was explicitly argued to be useless — but it
is the fourth doc in this project that asserts something about the jaw which the asset does not
contain.)

> Verbatim, `_staging\build\PHYSICS_REBUILD.md:116` (531 physical lines; note the **hyphen**, not
> an em-dash, in "deleting it"):
>
> ```
> **`jaw`, R 5.0, `bContributeToMass = false`.** The jaw articulates for the "тс-с-с" whisper, but
> a *collision* body for it adds nothing - it sits inside the head capsule. It is kept (it costs
> one shape, and it keeps the auto-generated body rather than deleting it) but excluded from mass
> so a ragdoll does not develop a phantom 3 kg chin.
> ```

**Verdict (a):** the bone exists, is rigged, is the chin, and is the design's own mechanism
(§2.4). **A jaw-open pose is not proven to exist in any of the 4 anims — UNVERIFIED, and cheap to
resolve.** Either way the route requires **Blender authoring plus a re-import**, and the re-import
carries a real risk: the `jaw` → `jaw_CONTROL` naming split (§3a) means a re-export could rename
bones and silently break the mapping. **Verify the bone name after every import.**

### (b) Morph target / blend shape — **the pipeline does not support it**

**C++: absolute zero.** Across all **73** source files under `Source\`:

| Needle | Line-hits |
|---|---|
| `MorphTarget` | **0** |
| `SetMorphTarget` | **0** |
| `BlendShape` | **0** |
| `SkeletalMeshComponent` | 28 *(instrument control)* |
| `SetAnimationMode` | 2 *(control)* |
| `PlayAnimation` | 13 *(control)* |

**Assets: absolute zero.** All **21** `.uasset` in `Content\GN_Character\` scanned for
`/Game/.*Morph` → **0 hits**. *Instrument proven on a known-positive array first:* the same matcher
run over `GN_Grandpa_Skeleton.uasset` returns
`/Game/GN_Character/GN_Grandpa_Skeleton` **PRESENT**, and `/Game/.*Morph` on that same proven array
returns **0**.

⛔ **The only `Morph` hits in the entire `Content\` tree are Interchange *importer option
defaults* on static meshes** — e.g. `SM_Park_RockA.uasset` carries
`"bImportMorphTargets": true`, `"bMergeMorphTargetsWithSameName": true`. **Those are import
settings, not morph targets.** This is the `AGENTS.md` §2.5 lesson exactly: *"`bindings=1` … the
loaded track list has no camera cut track at all."* A name-table hit is not a value.

**Verdict (b): REJECT.** There is no morph asset, no C++ seam to drive one, and no precedent in
the project. Cost is the highest of the three: author a shape in Blender, re-import, write a new
C++ driving seam from zero, and add an editor pass. And it contradicts the design — §2.4 shows the
rig already carries the mechanism, so a morph target would be a second, parallel answer to a
question the rig has already answered.

### (c) Material-only dark interior — cheap, and **already built and discarded twice**

**Mechanically it is the cheapest thing on this page.** The graph already carries `Multiply`,
`LinearInterpolate`, `ScalarParameter`, `Sine`, `Time`, `Clamp`, `Constant`. A
`MouthOpen` scalar driving `Lerp(BaseColor, ~black, MouthOpen × MouthMask)` is a ten-node edit,
no blend-mode change, no C++, no geometry.

**But it has been done, and it failed the project's own eyes gate — twice.**

Three scripts on disk:

| Script | Lines | First line, verbatim |
|---|---|---|
| `Art\WIP\paint_mouth.py` | 107 | `# Paint open whisper-mouth (24 irregular teeth) onto the 4K face texture.` |
| `Art\WIP\paint_mouth_v2.py` | 149 | `# Paint open whisper-mouth v2 - organic, per eyes-gate FIX list:` |
| `Art\WIP\paint_mouth_v3.py` | 170 | `# Paint open whisper-mouth v3 - per V2 eyes-gate FIX list:` |

`paint_mouth_v3.py:1-6` — the scope of the attempt, verbatim:

> ```
> # Paint open whisper-mouth v3 — per V2 eyes-gate FIX list:
> # 1) interior: strong vertical depth gradient + radial vignette + wet speckle
> # 2) teeth: rounded, per-tooth VERTICAL GRADIENT (bright crown -> dark root),
> #    per-tooth tilt, individual stains, chipped/missing; root lines + gum recession
> # 3) blending: 30px feathered aperture edge + recess shadow
> # Idempotent from the clean closed-mouth backup.
> ```

`:14-21` — it painted **into the shipping texture path**:
`BAK = "…/antag_face_4k_closed_backup.png"` → `OUT = "…/antag_face_4k.png"`, aperture centred at
`(0.50W, 0.85H)`, `half_w = 0.070W`, `open_h = 0.050H`.

⛔ **The result is gone, and I can prove it.** SHA256, this session:

```
antag_face_4k.png                   4909A8F728F536E483757AA69EB8B2CDB9438FD2A705769983078FBD5A1A0E32
antag_face_4k_closed_backup.png     4909A8F728F536E483757AA69EB8B2CDB9438FD2A705769983078FBD5A1A0E32
antag_face_4k_v40_original.png      4909A8F728F536E483757AA69EB8B2CDB9438FD2A705769983078FBD5A1A0E32
[control] antag_face_4k_v44eyes.png 17DC7CF11A551387FC3B6378AD29C593A08F403E04EDDFF05A0695EDC66E7ACE
```

Three files byte-identical, control different. **The disk face texture IS the closed-mouth
original, and all three iterations of painted open mouth were thrown away.**

**Why, per the project's own record** — `tpdo.txt:1683`:

> the disk texture is now DIRTY (v3 cartoon paint per VLM)

and `tpdo.txt:1676-1680`:

> The jaw5_open verdict says the open jaw pose doesnt actually reveal the mouth/cavity (face
> plate stays closed-looking). That means the whisper "тс-с-с" state wont visually show an open
> mouth — the jaw animation moves structure around it.

⛔ **And a structural objection the scripts could not have solved.** A painted open mouth is open
**permanently**. `paint_mouth_v3.py` bakes it into the single 4K albedo, so it would be visible in
the **rest** pose too — a direct FAIL against `GRANDPA_VISUAL_QA.md:137`
(*"CLOSED MOUTH IS CORRECT — APPROVED, KEEP IT"*). Making it appear only on the whisper would
require either a second material, a runtime texture swap, or a runtime-generated mask — all
strictly more work than the honest geometric route, with a worse result.

⚠️ **The E4 trap, named.** A dark patch on a face is the exact shape of failure where a statistic
looks fine and the screen looks wrong. `Research\eyes_flicker_gate_e4_2026-10-03.md:195-198`,
verbatim:

> so the gate is measuring the shoulder. **This is a product defect and an instrument finding at
> once:** the emissive is authored so far above the displayable range that its own modulation cannot
> survive to screen, and a gate that asserts "no strobing, ratio ≤ 1.5" will keep passing on it for
> exactly that reason.

**A "is the mouth region dark enough" check would pass on a painted shadow for exactly the same
reason.** §5 forbids it.

**Verdict (c): REJECT.** It is the cheapest build and it has already failed twice. It cannot meet
the approved rest-pose design without becoming more complex than route (a).

---

## 4. Recommendation

### 4.1 Mesh-agnostic requirement — stated up front, because it is a trap

⛔ **The spec must work on whichever mesh ships, and the swap is live.** Measured this session:
`BP_Threat.uasset` references **`/Game/GN_Character/GN_Grandpa`** and **not** `GN_Grandpa_v43`
(BP_Threat's complete `/Game/GN_Character/` list: `GN_Cloth`, `GN_Face`, `GN_Grandpa`,
`GN_Grandpa_Anim_GN_Endo_GN_Charge`, `…_Grab`, `…_Walk`, `GN_Grandpa_PhysicsAsset`,
`GN_Grandpa_Skeleton`, `GN_Metal` — **no `v43`**). Independently,
`Research\eyes_flicker_gate_e4_2026-10-03.md:240-242`:

> `BP_Threat` references `GN_Grandpa`, not `GN_Grandpa_v43` (8 `GN_Grandpa` refs in
> `BP_Threat.uasset`; `GN_Grandpa_v43.uasset` 6 410 524 B unreferenced), so v43's fixes are not
> on screen.

**Both meshes reference `GN_Face`** — `GN_Face` PRESENT in `GN_Grandpa.uasset`'s `/Game/…` list,
so the material work is mesh-agnostic and survives the swap. ⛔ **The geometry work does not.**

⚠️ **The decimation risk is specific and large.** The FBX sizes differ by **6.6×**:

| FBX | Bytes | mtime |
|---|---|---|
| `Art\GN_Grandpa.fbx` | 11 941 484 | 14.09.2026 23:01:56 |
| `Art\GN_Grandpa_v43.fbx` | 1 797 308 | 26.09.2026 00:52:56 |

And the v43 audit already found **29× decimation on the face** plus a body doubling. A mouth
cavity is exactly the small, high-curvature interior feature that a decimator eats first.

> **RULE: author the cavity LAST — after the mesh swap settles — and gate it on a measured
> tri/vertex-count delta, not on "it looked right in the viewport."** This is the one place where
> "make the spec mesh-agnostic" and "do the Blender work now" genuinely conflict, and the
> conflict resolves in favour of waiting.

**Live Blender scenes available** (for whoever does the work): `Art\WIP\GN_Endo_v46_ClothPrep.blend`
10 052 830 B (27.09 17:15) is the newest full scene; `GN_Endo_v45_ClothFixed.blend` 5 821 983 B
(27.09 15:19); `GN_Endo_v43.blend` 1 242 976 B (25.09 23:41) matches the v43 mesh.

### 4.2 The route: **(a) bone-driven jaw + real cavity geometry**, gated on §5

**Do these four things, in this order. Nothing else.**

| # | Where | Work | Est. |
|---|---|---|---|
| 1 | **Editor, 30 s** | Open `GN_Grandpa_Anim_GN_Endo_GN_Charge`, select `jaw_CONTROL`, determine whether a jaw-open key exists. **This gates the cost of step 3.** | 0.5 min |
| 2 | **Blender** | Build the mouth cavity: a closed pocket behind the aperture + a ring of endo teeth, skinned to `jaw`. Exactly what `tpdo.txt:5688` names. | 2–4 h |
| 3 | **Blender** | Author the jaw-open pose on the existing rig (the `head`/`jaw` vertex-group gradient of `AGENTS.md.bak:55`), into the **Charge** clip — `BP_Threat` wires Charge/Grab/Walk; **Idle is not referenced by BP_Threat** and is the wrong host. | 1–2 h |
| 4 | **Editor, conditional** | `GN_Face` → `BLEND_Masked` + `OpacityMask` on a 512² R8 aperture mask. **Only if step 2's cavity intersects the plate and a hole is genuinely needed** — measure, don't assume. | 0–1 h |
| 5 | **C++** | One seam. `AGNThreat::PlayStateVoiceCue()` (`GNThreat.cpp:1077`) is the natural host; drive a material scalar and/or the anim. **No new class is needed.** | 1–2 h |

**Route cost comparison:**

| Route | Blender | C++ | Editor | Verdict |
|---|---|---|---|---|
| **(a) bone + cavity** | 3–6 h (cavity, teeth, pose) | 1–2 h (one seam) | 0–1 h | ✅ **RECOMMEND** |
| (b) morph | 3–5 h | 2–3 h (**from zero**) | 1 h | ❌ no infrastructure exists; contradicts the rig's own mechanism |
| (c) material-only | 0 | 0 | 1–2 h | ❌ built 3×, discarded 3×, cannot meet the approved rest pose |

### 4.3 Why (a) serves the «офигеть круто» bar for a friends-only beta

- It is the **only** route that produces an actual opening rather than a mark on a photograph, and
  at 1.5 m in a dark park that is the whole difference between a dummy and a face.
- It is the design's **own** mechanism (§2.4), not an invention — which is why it costs 3–6 h
  rather than a pipeline build.
- It survives the mesh swap **provided** step 2 happens after the swap (§4.1).
- Its risk is concentrated and *visible*: a cavity that reads as flat is one frame away from being
  caught, whereas (c)'s risk is invisible until someone plays it at 1.5 m.

**The honest caveat:** steps 2–3 are the only real Blender work in this entire task, and until
step 1's 30-second answer lands, **the total is either ~4 h or ~8 h.** Run step 1 first.

---

## 5. Eyes-gate acceptance criteria

**The gate is native vision via `read`.** `AGENTS.md` §4.1: *"Native vision is the gate —
`ask-eyes.ps1` / Qwen3-VL is a fallback, not the gate."* (`ask-eyes.ps1` is 2 060 B.) And the same
section's closing rule is the whole discipline here: *"a passing assertion is a claim about a
field; a render is the only claim about the screen."*

### 5.1 The machine check that IS allowed

**A mouth-darkness statistic is FORBIDDEN as a gate.** §3c and
`eyes_flicker_gate_e4_2026-10-03.md:195-198` are the reason: a criterion satisfied by saturated or
non-target pixels certifies nothing.

Two admissible machine checks, both claims about a transform or an asset — neither can be
satisfied by the wrong pixels:

- **M1** — `jaw` bone world transform differs between the rest frame and the open frame
  (non-zero rotation delta about the bone's local X). Proves the jaw moved.
- **M2** — a cavity mesh exists with **non-zero bounds behind the aperture**, and its tri count
  survives import (the §4.1 decimator check).

Then the eye judges the screen. M1 + M2 + a human look, in that order.

### 5.2 The five shots — exact camera, frame, and what must be visible

All in **PIE on `L_ParkNight`**, RHI up (⛔ not `-nullrhi` — these are render shots), textures
visible, materials frozen for the duration of the pass.

| ID | File | Camera | Frame | MUST be visible |
|---|---|---|---|---|
| **S1** | `Research/evidence/whisper_jaw/s1_rest.png` | Threat's authored head, **az 000** (the yaw-corrected facing — `GNThreat.cpp:610-616` measured `BP_Threat_C` at `relative_rotation.yaw = 180.0`, so az 000 is the frame where the face is square to camera), **1.5 m**, **25° FOV** | Mouth **closed**, at rest | A continuous closed mouth line. **No dark rectangle anywhere in the mouth region.** This is the shot that enforces `GRANDPA_VISUAL_QA.md:137`. |
| **S2** | `…/s2_open.png` | **Identical** camera, FOV, lights | The frame where the jaw is at **maximum** rotation | An actual **aperture** with a dark cavity **behind** it, **plus at least one tooth** catching a highlight. A flat black patch fails. |
| **S3** | `…/s3_transition.png` | Identical | 2–3 frames either side of maximum | The jaw **moving**. If S1→S2 changes abruptly with no in-between, the texture swapped rather than the geometry opening. |
| **S4** | `…/s4_gameplay_2m5.png` | **2.5 m**, full body | Open | The read is *"he opened his mouth"*, not *"there is a black mark on his face"*. This is the range `aaa_model_detail.md:10` used for its (refuted, §2.5) VLM claim. |
| **S5** | `…/s5_mesh_swap.png` | All four shots re-shot on the **live** mesh | — | ⛔ **A pass on `GN_Grandpa` is void for `v43`.** If the swap lands mid-task, S1–S4 are re-shot. |

**Also mandatory, once:** a **crop-and-magnify** of the S2 mouth region saved as evidence, and
**looked at** — the E4 gate's own patch was *"placed by eye from the frame and confirmed by
crop"* (`eyes_flicker_gate_e4_2026-10-03.md:227-228`), and that is the practice that caught the
failure. **Commit the PNGs** (`git add -f`, per `AGENTS.md` §4.1 and the E4 doc's `:248-258`
warning that `.gitignore:98` is `*.png`): *"a render nobody committed is a render that did not
happen."*

### 5.3 What a FAIL looks like — versus a harness bug

This task has a documented precedent of **four consecutive instrument bugs that all read as
passes.** `Research\eyes_flicker_gate_e4_2026-10-03.md` names them:

| # | Instrument bug | Verbatim |
|---|---|---|
| 1 | **Emissive saturation** — the measurement's target was in the tonemapper's shoulder, so the signal could not survive to screen | `:212-214` *"`EyeEmissive` defaults to **64.0** instead of the authored 8.0, so the eyes render at 233–238/255 in the tonemapper's shoulder and the 0.8–1.2 breathing compresses to ±2.5/255."* |
| 2 | **Sampling rate** — the instrument physically could not deliver the criterion it asserted | `:220-222` *"**Sampling.** `CaptureViewport` costs 0.643 s; E3 asks for 0.5 s. Either the gate accepts 2.4 s and drops criterion 2's 0.08 …"* and `:200-205` *"at 2.41 s that is 1.9 samples per cycle"* |
| 3 | **Patch placement** — three automatic selectors, all three wrong | `:223-227` *"**Patch placement.** Three automatic selectors were built and **all three fail on this subject** … argmax-of-mean over the whole frame selects the moonlit ground (mean 143.24) … argmax-of-`p98 − median` inside the aimed head box selects the hood's lit rim against the sky (contrast 218.73 at `(803,387)`)"* |
| 4 | **Shared-harness API bug** — returned a bound method, not the object | `:280-285` *"`capture_eyes_gate_towerhome.py:1170-1176` `editor_world()` returns the **bound method**, not a `UWorld`, because `probe_attr` at `:1167` does `return getattr(obj, attr)` and never calls it."* |

**A FAIL is a claim about the art.** Any one of these:

- S2 shows a **flat dark patch** with no depth cue, no cavity, no teeth.
- The "interior" is visibly **the same skin texture as the cheek** — i.e. the plate did not open,
  it was painted.
- The aperture is a **hard rectangle** — that is `GRANDPA_VISUAL_QA.md:156-174` defect 2
  returning, and it means the plate edge is the real problem.
- **S1 shows a dark mouth.** An open mouth at rest is a FAIL of an approved design, not a PASS.
- The cavity is visible **through the neck** or from an angle where it should be occluded.
- The jaw moves but **nothing else about the face moves** — a floating chin.

**A HARNESS BUG is a claim about the instrument.** Not a FAIL — fix the instrument and re-shoot:

- The aperture is **off-frame** or clipped. Framing, not art. Save the crop as evidence (`:227`).
- The frame is **near-black** — the `NEAR-BLACK-CHECK-FRAME` refusal, recorded at
  `Research\checkerboard_third_pass_2026-10-01.md:59` and hit **2×** in
  `checkerboard_gone_all_levels_2026-10-01.md:59`.
- **Auto-exposure has not converged.** `Research\CAPTURE_EXPOSURE_ARTIFACT.md` is the standing
  ruling: `CaptureViewport` renders one frame before the eye adapts, so a dark scene reads as pure
  black and single-frame brightness is unmeasurable. `checkerboard_gone_all_levels_2026-10-01.md:55-56`
  logs **3× `EXPOSURE-NOT-SETTLED`** (`99.78 -> 108.81` across 6 frames on Home). **Any S2 whose
  mean luminance is near-black is an exposure artifact until proven otherwise.**
- The analysed rect landed on the **hood rim or the ground** — bug 3 above.
- Two consecutive frames are **byte-identical**, which means the capture path returned a cached
  image.
- ⛔ **The map is not the one you think.** `AGENTS.md` §3 trap 7: `EditorStartupMap` is the park,
  and a measurement script must `load_level` explicitly and then assert the map name **three
  independent ways**. A shot taken on the wrong level is a harness bug.

**The rule that separates them:** *if you cannot say which pixels the instrument measured, it is a
harness bug until proven otherwise.* Bug 3 is the archetype — the harness was correct, the
rectangle was not, and the number it produced was about the hood.

---

## 6. The trigger — and a contradiction that must be settled first

### 6.1 There is NO code anywhere that opens a mouth

Searched across all **73** source files, with controls:

| Needle | Line-hits |
|---|---|
| `MorphTarget` | **0** |
| `SetMorphTarget` | **0** |
| `BlendShape` | **0** |
| `EnterCharge` | **0** |
| `GNDead` | **0** |
| `SetPawn` | **0** |
| `Grandpa01` | 9 |
| `PlayVoiceLine` | 54 *(control)* |
| `EGNVoiceLineId` | 154 *(control)* |
| `StalkHearingThreshold` | 31 *(control)* |

`jaw` in C++ appears **only** as audio clip names — `GNAudioDirector.cpp:288-289`:
`{ TEXT("Endo_Servo_Whine"), false, EGNClipLane::Generated }, { TEXT("Endo_Jaw_Open"), false, … },`
and `{ TEXT("Endo_Jaw_Clack"), … }` — plus comments (`GNAudioDirector.cpp:2537`,
`GNClothAssetTests.cpp:823`, `GNThreat.cpp:599-600`).

**So: the first thing to build is the hook.** There is no mouth, no jaw driver, and no material
parameter to move.

### 6.2 The whisper fires — from TWO different beats, playing TWO different lines

**Path 1 — the GDD's canonical «тс-с-с», wired and firing.**
`Source\GrandpaNight\GNAudioPlayMap.h:87`, verbatim:

> `GrandpaHush,				/**< "тс-с-с" — the chase/lunge incantation. GDD.md:66. */`

`GNAudioPlayMap.cpp:161-162`:

> ```cpp
> { EGNBeatCue::GrandpaHush, TEXT("GrandpaHush"), TEXT("GDD.md:66"),
>   NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandpa01 },
> ```

`:157-160` — the file's own comment on it:

> ```
> // "тс-с-с" — GDD.md:66 calls it his ONLY line, and this is the beat the
> // design puts it on. The canonical line, the one the GDD names, was the
> // one line the engine never fired. See the report for the owner question
> // about grandpa_03 / grandpa_08.
> ```

And it is on the chase beds too — `GNAudioPlayMap.cpp:244` (`MUS_Chase_1`) and `:258`
(`MUS_Chase_2`) both carry `EGNVoiceLineId::Grandpa01`. Confirmed live by
`Research\gdd_currency_audit_2026-10-01.md:53`: *"`grandpa_01` is the procedural hush
(`GNVoiceSubsystem.h:6-8`); fired as the chase-start voice — `GrandpaNightGameMode.cpp:2087-2090`"*.

**Path 2 — the AI state cue, which plays a DIFFERENT line on Charge.**
`Source\GrandpaNight\GNThreat.cpp:1077` `void AGNThreat::PlayStateVoiceCue()`, `:1095-1098`
verbatim:

> ```cpp
> case EGNThreatState::Charge:
> 	// "Come here, darling. Don't be afraid." — the lure, on the run-up.
> 	Line = EGNVoiceLineId::Grandpa03;
> 	break;
> ```

The full state map, `GNThreat.cpp:1090-1113`: **Stalk → `Grandpa02` · Charge → `Grandpa03` ·
Attack → `Grandpa08` · Retreat → `Grandpa06`** · Wander → early return (`// patrol is ambience`).

> ⛔ **So on Charge, C++ plays `Grandpa03` — "Come here, darling. Don't be afraid." — NOT the
> «тс-с-с» `Grandpa01`.** The brief's premise ("the whisper … immediately before a charge") does
> not match `GNThreat`'s behaviour. The «тс-с-с» is on the **chase beat**
> (`GrandpaNightGameMode.cpp:2087-2090`), which is a different beat from the AI entering `Charge`.

### 6.3 ⛔ Two open contradictions that gate this task — **both need LO, neither is mine to close**

**(i) `GDD.md:66` is a BLANK LINE, and the citation is stale.**
`GDD.md` is **233 physical lines** (`[System.IO.File]::ReadAllLines`, not `Measure-Object`;
`$g[65]` returns an empty string). `GDD.md:65` is the *"Одиннадцатилетний **Игнат** остаётся на
ночь"* paragraph and `GDD.md:67` is the grandmother's warning *«Если дедушка проснётся — не шуми.
Он всегда ходит, когда дождь»*. **`GDD.md:66` is the blank line between them** — so four call
sites point a design citation at whitespace. ⛔ This is the exact failure `AGENTS.md` §2.4 names:
*"Never report a zero without proving the instrument"* — and the same applies to a pointer that
lands on nothing.

The whisper is at **`GDD.md:110`** (control: `-match 'тс-с-с'` on `$g[109]` → **True**, and on
`$g[110]` → **True**):

> Тело (устаревшее описание, вытеснено §8): 190 см, ватник, кепка «почти отвалилась», резиновые
> сапоги 45 размера … **Шёпот-приговор: «тс-с-с» перед рывком — единственная реплика.**

and repeated at **`GDD.md:111`**: *«**Сохранилось в §8:** … **единственная реплика «тс-с-с»**.»*

The project's own history explains the drift: `Research\OWNER_DECISIONS_2026-09-28.md:39-40` and
`Research\audio_wiring_review_2026-09-28.md:172` both record a renumbering *`:61 → :66`* that was
correct **before** §8 was added. §8 has since moved it to `:110`. **`GNAudioPlayMap.h:87`,
`.cpp:153`, `.cpp:157` and `.cpp:161` all still cite `GDD.md:66`.** Stale pointers, not a design
error — but §2.4 of `AGENTS.md` is blunt about what that costs: *"A citation inherited from a
brief, a predecessor's notes, or another document is not evidence."*

**(ii) Is «тс-с-с» really his only line? — UNRESOLVED, and it decides where the jaw-open lives.**
`GDD.md:110` says *«единственная реплика»* (his only line). Disk says otherwise: `Grandpa01` …
`Grandpa08`, eight lines, seven of which are not «тс-с-с» — `GNVoiceSubsystem.cpp:191-198` maps
all eight, and `Research\CUTSCENE_SPECS.md:61`:

> **`subtitles.json` contains EIGHT Grandpa lines** — `grandpa_01` … `grandpa_08` — and seven of
> them are not «тс-с-с».

`Research\CUTSCENE_SPECS.md:49` heads it: *"⚠ A second GDD contradiction the previous agents
missed: is «тс-с-с» really his only line?"* — and `:447` still carries:

> | 3 | Is «тс-с-с» really his only line, given 8 recorded lines? | **Contradiction between
> `GDD.md:60-61` and `subtitles.json`.** … **LO ruling required; it gates VO in 2 of 3 sequences.** |

⛔ **This is the decision that blocks the implementation.** The jaw-open must hang off *one*
trigger, and there are two candidates that fire on different beats with different lines:

- **`GNAudioPlayMap` `EGNBeatCue::GrandpaHush`** — the GDD's canonical «тс-с-с», on the chase beat.
- **`AGNThreat::PlayStateVoiceCue()`'s `Charge` arm** — the AI state entry, which today plays
  `Grandpa03`.

**Recommendation: build it on `PlayStateVoiceCue()`'s Charge arm**, because that is where a
per-actor animation must fire anyway and it is C++-owned. But **record that this is a choice, not
a derivation** — if LO rules that «тс-с-с» is his only line, `Charge` must also switch to
`Grandpa01` (`Research\OWNER_DECISIONS_2026-09-28.md:187`: *"`Attack` and only move `Charge` to
`Grandpa01` — one line changed"*), and then the two paths collapse into one and the hook is
unambiguous. **One line of C++ either way.**

**Not the trigger, for the record:** `GNShotDirector.cpp:59`
`return GNNumberedLine(Number, EGNVoiceLineId::Grandpa01, 8);` maps numbered shot cues onto
Grandpa lines — but `AGNShotDirectorActor::PlayCutscene(FName)` has **zero callers**
(`AGENTS.md` §4), so that path is not live and should not host the jaw-open.

---

## 7. Open questions this lane could not close

| # | Question | Status | Cheapest resolution |
|---|---|---|---|
| 1 | Does `jaw_CONTROL` carry a keyframe in any of the 4 anims? | **UNVERIFIED** — key data is in a compressed blob, unreadable by string scan. `TrackToSkeletonMap` / `CompressedData` / `BoneTree` are all absent from the Idle name table; the anims carry a ControlRig section instead. | **30 s in the editor.** Gates §4 step 3's cost. |
| 2 | Does a cavity interior exist in any Blender scene not exported? | **UNVERIFIED** — no `*cavity*` / `*mouth*` / `*teeth*` file exists anywhere; and `GRANDPA_VISUAL_QA.md:236` says the newest geometry was never exported anyway. | grep the live `.blend` in step 2 |
| 3 | Is `GN_Face.Alpha` connected to anything? | **UNVERIFIED** — the name is present but connectivity lives in `PropertyConnectedMask`, not readable as a string. **Moot:** `BLEND_Opaque` gives it nothing to control. | none needed |
| 4 | Purpose of the `ConstB` scalar parameter | **UNVERIFIED** | one click in the material editor |
| 5 | Will the cavity survive v43's decimation? | **UNVERIFIED** — and unanswerable until the swap settles (§4.1). | measure the tri-count delta after import |
| 6 | Is «тс-с-с» his only line? | **OPEN — LO's call**, `CUTSCENE_SPECS.md:447` | one ruling |

---

## 8. Method, so the next reader can check this

**Instrument.** `GN_Face.uasset` and every other `.uasset` were read as **bytes**, with two
regex passes over `[System.Text.Encoding]::ASCII` and `.Unicode` for `[\x20-\x7E]{3,}` and
`[\x20-\x7E]{4,}`.

**The instrument was proved on a known-positive control BEFORE any negative was reported** —
`AGENTS.md` §2.4's rule, *"Never report a zero without proving the instrument."* Controls used:

| Control | Result |
|---|---|
| `NavigationSystemV1` found in `DefaultEngine.ini` | ✅ True |
| `DefaultEngine.ini` physical line count | 898 via `ReadAllLines` (not `Measure-Object`) |
| `head`, `GN_Endo` in the skeleton array | ✅ both True |
| `pelvis`, `spine_03` in the PhysicsAsset array | ✅ both True |
| `/Script/Engine.PhysicsAsset` matches the `/Game/…` matcher | ✅ 4 |
| `/Game/GN_Character/GN_Grandpa_Skeleton` on the morph matcher | ✅ True, and `/Game/.*Morph` on that same array → 0 |
| `SkeletalMeshComponent` / `SetAnimationMode` / `PlayAnimation` in C++ | ✅ 28 / 2 / 13 |
| `SHA256(antag_face_4k_v44eyes.png)` differs from the other three | ✅ 17DC… vs 4909… |

**Files written by this lane:** this file, and nothing else. **Files touched:** none. No build, no
test run, no editor, no `Config/`, no `.uasset`.

⚠️ **Working-tree caveat, stated once so the next reader does not inherit a stale pointer.**
`git status --short` at the time of writing reports **`M GDD.md`**, `M BUILD_REPORT.md`,
`M AUDIO_SOURCES.md`, `M .gitignore`, `M Source\GrandpaNight\GNMenuSystem.cpp`,
`M Content\GN_Character\antag_eye_mask_4k.uasset` and three modified
`Content\GrandpaNight\Cutscenes\CS_0*.uasset` — **other lanes are mid-flight in this working
tree.** Therefore every `GDD.md:NNN` line number in this document is a **working-tree** line
number, not a committed one, and `GDD.md` in particular may be renumbered again. **Cite the
quoted text, not the line number** — which is the whole argument of §6.3(i).
