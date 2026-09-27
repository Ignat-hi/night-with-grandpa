# GRANDPA — VISUAL QA RECORD

> **The gate is the orchestrator reading the PNG.** This file records what the gate saw and why.
> `ask-eyes.ps1` / `llama-server` are **retired as the gate** — they remain installed and
> available as a secondary opinion, but they are **non-blocking**. Nothing in this file is gated
> on their output.
>
> Project rule (LO): *"use eyes after every iteration."* As of 2026-09-25 that gate is native
> vision on the orchestrator, and it is a **hard gate**: an iteration is not done because a number
> was written down, it is done because a frame was looked at and passed.
>
> Written 2026-09-25 22:06 by Agent 8. Scope: this file plus `BUILD_REPORT.md`. No render, log,
> crash bundle, or asset was modified or deleted.

---

## 0. Why this file exists — a "verified" milestone that was not verified

The previous iteration recorded this as a completed item:

> *"eyes emissive DONE (verified pixel-wise)"*

**That claim does not stand. It is recorded here as `UNVERIFIED` and it is not deleted from the
project history — it was made, and here is why it fails.**

The frame cited as its proof is `E:\GNight\Research\grandpa_eyes_emissive.png`. It is 830,263 B,
dated **2026-09-15 09:41:56**, and it is **753 × 856 px**. Reading it directly, it fails on three
independent counts, any one of which is disqualifying:

1. **The frame carries an on-screen error that means RT was not in the image** (§1).
2. **The evaluable region is too small to judge, and the error text runs across it** (§1).
3. **It is not a game frame at all — it is an uncropped editor viewport** with gizmos, collision
   wireframes and a lighting overlay still visible (§1.3).

Nothing in the image supports a pixel-wise judgement of the emissive eyes. The number was recorded
without the frame being gated. **No verified visual frame of the current Grandpa exists** — see §4.

---

## 1. `Research\grandpa_eyes_emissive.png` — **FAILS THE GATE**

Verified: 753 × 856 px, 830,263 B, 2026-09-15 09:41:56.

### 1.1 The RTPSO warning — RT was not contributing

Across the frame, in red, at head height:

```
Объект состояния конвейера трассировки лучей ещё не применён
```

*"The ray tracing pipeline state object has not yet been applied."*

**This is the RTPSO-not-applied warning. Ray tracing was not applied to this render.** Any claim
about how Grandpa looks under RT lighting, RT contact shadows, or RT reflections cannot be
supported by this frame — the technology that would produce those effects was not in the image.

It also lands on the exact failure recorded on **2026-09-14 at 02:38**, crash bundle
`Saved\Crashes\UECC-Windows-E724CFD64EBCA671F519EBB4267C579C_0000`:

| Evidence | Value |
|---|---|
| `CrashType` | `Assert` |
| `ErrorMessage` | `Fatal error: [File:…\Runtime\RHI\Private\PipelineStateCache.cpp] [Line: 730]` |
| Last PSO error | `LogD3D12RHI: Error: Failed to create pipeline state with combined hash 313372C39B5FE535, error 8007000e.` |
| Follow-on | `Failed to create compute PSO …` → `Failed to create compute pipeline with hash 80FE0A15D85BCF89.` → `Shader compilation failures are Fatal.` |
| `8007000e` | `E_OUTOFMEMORY` |
| RTPSO compiles before the failure | **52** (`Compiled … for RTPSO in …ms`, the last a run of `OcclusionRGS` compiles) |
| Physical memory at boot | `7791.95 MB used, 24714.00 MB free, 32505.95 MB total` |

So: PSO creation failed with **out-of-memory** while **24.7 GB of RAM was free** — the failure is
in video/driver memory, not system RAM — after 52 RTPSO compiles.

**The part that matters for this file: the same failure was visible on screen at the time, and
nobody read it.** The RTPSO warning is not a subtle diagnostic. It is rendered in red across the
middle of the viewport. It was on screen during the session that produced the "verified pixel-wise"
claim, and the frame was gated anyway. **This is the single most important lesson in this
document: an on-screen error message is a gate failure, not decoration.**

### 1.2 Framing — the evaluable region is too small

Measured off the frame by eye — these are estimates against the 856 px frame height, not
pixel-differentiated measurements, and are accurate to roughly ±5 %:

| Measurement | Value |
|---|---|
| Whole figure (top of hood → hem of cloak) | **~69 %** of frame height |
| **Head** — the only region where emissive eyes can be judged | **~17 %** of frame height (~145 px of 856) |
| The RTPSO error text | runs **horizontally across the head**, at exactly the height of the eyes |

The overall figure is reasonably framed, but **the thing being verified is the eyes, and the eyes
occupy well under a fifth of the frame with a red error string laid across them.** Whatever number
was recorded, it could not have come from examining those pixels. Under the protocol in §5 the
subject must fill 60–80 % of frame height *for the region under test*; the head here is ~17 %.

Lighting compounds it: the frame is **backlit and uniformly orange-washed**, so the head is a
low-contrast silhouette against a bright orange field. Form, surface, and value relationships are
all flattened. A flat orange wash is precisely the condition under which defect #3 in §2 (the
value mismatch) becomes invisible — which is likely how that defect survived unremarked.

### 1.3 It is an editor viewport, not a game frame

The frame is a raw editor viewport capture with the UI overlays still on:

- a **light-bulb icon** top-centre (lighting/exposure control) and two more at the frame edges;
- a **transform gizmo** (blue Z axis, lower centre) and a **world-axis indicator** bottom-left;
- **two large blue wireframe capsules** around the lower body — collision/capsule debug shapes;
- a **UE template greybox** environment: checkerboard floor, plain white cylinder, untextured
  walls, no lighting build.

**This is the exact failure mode already recorded for `viewport_v5` in §5.6** — an un-cropped
viewport was read as the scene state. It happened again here, ten days later, on a different image.
The environment behind the model is a stock template blockout, which also corroborates the
standing note that the world-origin sector of `L_ParkNight` is still UE template leftovers.

### 1.4 Verdict

| Question | Answer |
|---|---|
| Are the emissive eyes visible and correct? | **CANNOT BE DETERMINED from this frame** |
| Is the emissive chain verified? | **NO — `UNVERIFIED`** |
| Was RT contributing? | **NO** (RTPSO-not-applied) |
| Is the frame usable as a gate? | **NO** |
| Does it falsify a working emissive implementation? | **No — it proves nothing either way.** The eyes may well work. They are unverified, not broken. |

The last row is the important distinction. Retracting "DONE" does not mean the emissive work is
bad; it means nobody has looked at it properly. Re-render under §5 and the question gets answered
in one pass.

---

## 2. `Art\WIP\jaw5_gameplay.png` — mouth correct, four defects

Verified: **1024 × 1024 px**, 1,036,301 B, **2026-09-14 23:13:39** — the newest render in the
`jaw5_*` family and the most recent visual work on Grandpa by file timestamp.

**✅ CLOSED MOUTH IS CORRECT — APPROVED, KEEP IT.** The jaw5 closed-mouth design is the current
approved baseline. Nothing below is a request to change it.

Framing note: the figure spans roughly the lower 67 % of frame height but is **cut off at the
bottom edge** — legs and feet are outside the frame. Under §5 this is not a full-body shot either.

### Defect 1 — the vertical JawRod bisects the face ❌

A single metal rod runs **vertically from above the forehead, down the centre of the face plate,
past the chin, to the sternum.** It visibly crosses the face between the eyes and continues down
the chest.

It reads as **a bolt driven through the skull**, which is a grotesque joke, not a threat. It also
draws the eye to the exact centre of the face and bisects the mask the way a construction line
bisects a drawing.

**Fix:** the rod must sit **behind** the face plate or **below the jaw line** — never across the
face. If it needs to run head-to-sternum for structure, it belongs in the torso only.

### Defect 2 — the mask reads as a flat photo card ❌

The face is a **hard-edged rectangle of photographic face** with:

- visible **straight bottom edge** cutting horizontally across the chin;
- visible **straight side edges**;
- **stepped, jagged edges** where the silhouette breaks;
- clearly visible **plane corners** — the mask reads as a flat quad, not a surface;
- lighter **overlapping rectangular patches** at the lower cheek/jaw area that read as separate
  plates rather than continuous skin.

**Cause (structural, and it is known):** the mask is a grid built from the **478 MediaPipe
landmarks** of `antag.png`, and the grid was laid out over the **face-crop bounding box**. A
rectangular bbox produces a rectangle. So the process guarantees a photo rectangle — the visible
artefact is not a shading bug, it is the construction method showing through.

**Fix:** either cut the silhouette (alpha-mask the mask to the actual head/face outline rather
than the bbox rectangle), or apply a soft alpha falloff at the border so the photo edge dissolves
into the hood. Do not ship the rectangle.

### Defect 3 — value mismatch: the face is a lantern, not a threat ❌

The face is by a wide margin **the brightest thing in frame** — near-white photographic skin,
pale and luminous. Everything else is mid-grey.

Declared values (from project config/art declaration — **these are declared, not measured from
this render**): face ≈ **0.8 albedo**, hood ≈ **0.035 albedo**. That is a ~23× ratio.

**Why this is a gameplay defect and not a taste issue:** in a night game lit by sodium lamps, the
face becomes the brightest object on screen **at any distance**. A 23× albedo ratio means the
antagonist is a light source you can track across a black park — the exact opposite of the
intent. It reads as a lantern because it *is* one, optically.

**The design rule this establishes: the emissive eyes should be the only bright thing.** The face
must sit *below* the hood in value, not above it. If the eyes are the payoff, nothing else in the
frame may compete with them.

### Defect 4 — hood and cloak untextured; ribcage reads as a coiled spring ❌

**4a — Hood and cloak have no surface at all.** Flat, smooth, uniform grey. **Zero folds, zero
tatter, zero weave, zero wear** — despite `GN_Cloth` being declared roughness 0.85 with
sinusoidal folds. The cloak is a smooth tapered slab; the hood is a smooth pointed cone. Whatever
is declared in the material is not reaching these renders (see §3 on why).

**4b — The ribcage reads as a coiled spring.** Three evenly-spaced **flat rings** stacked in the
chest cavity around a central rod, with regular uniform spacing. Unmistakably a **slinky / spring
/ coil**, not a ribcage. Real ribs are asymmetric, tapered, and irregular.

**Together 4a and 4b pull the whole design off target:** from *skeletal* toward *appliance*.
Smooth cone hood + smooth slab cloak + regular coil spring = a coat stand or a floor lamp, not a
figure. The endoskeleton idea only lands when the surfaces are organic and irregular.

**Additional observations from the same frame** (recorded, not ranked — same family as the above):

- The **shoulders** are two chrome spheres on a cross-bar — reads as a coat hanger / scarecrow
  armature, not shoulders.
- The **hands** read as splayed rods/forks.
- The **cloak** is a hollow tapered shell with an open bottom, so the silhouette is a cone over a
  wire armature.
- The **hood** is a smooth closed cone — reads as a closed umbrella or a bullet nose.

None of these is fatal alone. Together they are one coherent problem: **everything non-organic
reads as manufactured.** Fixing cloth surface + rib irregularity should move most of it.

---

## 3. Render-family staleness — the whole visual record is behind the model

**No verified visual frame of the current Grandpa exists.** The renders predate the asset.

| Artifact | Timestamp | Consequence |
|---|---|---|
| `Art\WIP\viewport_v7.png` | 2026-09-14 **07:21** | **Start of the chain, not the end.** Cited for 12 days as if it were the latest word. |
| `Art\GN_Grandpa.fbx` | 2026-09-14 **23:01:56** | The file exported to UE |
| `Art\WIP\GN_Endo_v40.blend` | 2026-09-15 **04:46:01** | **The live Blender scene** |
| `Art\WIP\jaw5_*.png` | 2026-09-14 23:09–23:13 | The newest renders |

**The critical gap:** `GN_Grandpa.fbx` was exported at **23:01:56 on 14.09**, which is
**5 h 44 m 05 s BEFORE** the live scene `GN_Endo_v40.blend` was saved at **04:46:01 on 15.09**.

**Therefore the `GN_Grandpa.uasset` imported into UE is v39-era geometry, not v40.** The newest
geometry in the project has never been exported or imported. Every judgement about Grandpa's
current appearance is being made against renders of a model that is one version behind the live
scene and roughly a day behind the uasset.

**Second gap — the textures are in none of the renders.** The `jaw5_*` family is a **Blender
render showing untextured materials**. The 4K face and eye textures
(`antag_face_4k.uasset`, `antag_eye_mask_4k.uasset`, 12,448,667 B) are wired on the **uasset**,
and they appear in **zero** of the Blender renders. That is why §2 defect 4a shows no cloth
surface — these frames cannot show it, because the frames are not textured.

**Third gap — the emissive chain has never been seen in a real frame.** The emissive eyes exist on
the uasset; the only frame that was supposed to show them (§1) had RT disabled, the head at 17 %
of frame height, and a red error string across the face.

**The conclusion, stated once so it can be quoted:** *the newest Grandpa imagery on disk is a
Blender render of untextured, v39-era geometry, shot under a flat wash; the current v40 model has
never been exported, and no frame has ever been gated.* Any statement of the form "Grandpa looks
*X*" is currently unsupported.

---

## 4. Baseline going into the next iteration

| Item | State |
|---|---|
| Emissive eyes | **`UNVERIFIED`** — claim retracted, work not disproven |
| Closed mouth (jaw5) | ✅ **APPROVED** — keep |
| JawRod through face | ❌ open |
| Mask rectangular photo edge | ❌ open |
| Face/hood value mismatch | ❌ open |
| Hood + cloak untextured | ❌ open |
| Ribcage coil regularity | ❌ open |
| v40 exported to UE | ❌ **not started** |
| 4K textures shown in any gate frame | ❌ **not started** |
| Textured, correctly-lit, correctly-framed frame of current Grandpa | ❌ **does not exist** |

**Order of work implied by the table:** re-export v40 → get textures visible in a frame → fix the
four defects → then re-verify the emissive eyes, once, properly. Verifying the eyes before the
textures and export are fixed repeats the mistake this file exists to correct.

---

## 5. GATE PROTOCOL — for the next iteration

Binding for every future Grandpa visual check. Ordered; do not skip.

### 5.1 Framing

- The subject must fill **60–80 % of frame height**.
- "The subject" means **the region under test**, not the whole silhouette. Judging eyes requires the
  head at 60–80 % of frame height. A model at 15 % is **not gateable**, whatever else is true of it.
- **Crop before judging.** Frame the head, not the viewport. Un-cropped viewport is a known failure
  mode — see §5.6.

### 5.2 Lighting

- **Side or three-quarter front. Never backlit, never top-lit.**
- Rationale, learned the hard way: the flat orange backlight wash in §1.2 flattened the head into a
  silhouette and **hid defect #3 (the value mismatch) completely**. A defect that a bad light
  conceals is a defect the gate must be structured to catch. The protocol exists to make the
  lighting incapable of hiding anything.
- Values must be readable as values. If form, surface, and value relationships cannot be judged,
  the lighting is wrong and the shot is void.

### 5.3 Read the frame before judging it

- **Read and clear any on-screen error or warning text before judging the image.** A red message
  across the viewport is a **gate failure**, not background.
- Specifically: **an RTPSO warning means RT is not in the frame**, and every claim about RT
  appearance from that frame is void.
- No judgement is recorded against a frame that carries an unresolved on-screen error. This is the
  rule that would have caught §1.

### 5.4 One shot per defect region

Fix the framing problem by shooting the region, not by zooming the model in one take:

| Shot | Framing | Judges |
|---|---|---|
| **Head and shoulders** | face at 60–80 % of frame height | JawRod bisecting the face; mask rectangular border, jagged edges, plane corners; eye/nose block |
| **Full body** | whole figure, **feet inside frame** | ribcage coil regularity; hood and cloak surface (folds, tatter, weave); shoulder spheres; hands |
| **Three-quarter rear** | figure turned away, cape in profile | cape silhouette; whether the cloak reads as cloth or as a smooth shell |

Three shots, three regions. Each is judged only on what it can actually show.

### 5.5 The gate itself

- **The gate is the orchestrator reading the PNG.**
- `ask-eyes.ps1` / `llama-server` (llama.cpp b10950 CUDA 13.3,
  `E:\GNight\.tools\llamacpp\`, Qwen3-VL-8B) are **retired as the gate**. They stay installed and
  documented as a **non-blocking secondary opinion**. Passing or failing them blocks nothing, and
  a pass from them never marks work done.
- A verdict must name **the file, the shot, and the specific defect** it clears. "Eyes DONE" with
  no defect named is not a verdict.

### 5.6 Retained hard-won lesson — frame before judging

*An un-cropped viewport produced a garbage verdict on `viewport_v5`: the small model in a corner,
shot from a random angle, was read as the state of the scene. It was not the scene state.*

**Frame before judging — always.** This did not age out when the VLM gate was retired; it is why
the gate is now a human-grade reviewer with eyes on the actual subject. It has now recurred on a
second image (§1.3, `grandpa_eyes_emissive.png`), which is why it is written down here rather than
left as a footnote. A viewport is not a shot until something is framed inside it.

---

## 6. `UNVERIFIED` register

| Claim | Status | Why |
|---|---|---|
| Emissive eyes implemented correctly | **`UNVERIFIED`** | No gateable frame exists (§1). Not disproven — untested. |
| "eyes emissive DONE (verified pixel-wise)" | **RETRACTED** | The cited frame fails on RTPSO, framing, and viewport-overlays (§1). The claim was recorded, not earned. It is preserved in history rather than deleted. |
| Which geometry is in `GN_Grandpa.uasset` | `UNVERIFIED` — *believed v39-era* | Inferred from FBX vs blend timestamps (5 h 44 m gap). The uasset's internal import date was not read. |
| Declared albedos 0.8 (face) / 0.035 (hood) | **declared, not measured** | From project declarations. The observed brightness relationship in §2 defect 3 is measured-by-eye from the render, which is the part the defect rests on. |
| `GN_Cloth` roughness 0.85 + sinusoidal folds | **declared, not verified in any frame** | No textured render exists (§3). The folds may be correct in the material and simply absent from Blender renders. |
| Render-family timestamps | **VERIFIED** | Read from disk this session. |
| RTPSO/PSO crash chain and 52 RTPSO compiles | **VERIFIED** | Read from `Saved\Crashes\UECC-Windows-E724CFD64EBCA671F519EBB4267C579C_0000` — `CrashContext.runtime-xml` + its `NightWithGrandpa.log`. |
| Both frames' pixel dimensions | **VERIFIED** | `grandpa_eyes_emissive.png` 753×856; `jaw5_gameplay.png` 1024×1024. |
