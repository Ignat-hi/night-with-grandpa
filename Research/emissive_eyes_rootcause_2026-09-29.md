# Grandpa's emissive eyes — root cause, 2026-09-29

This is the first real investigation of the eyes. Previous sessions recorded
"zero positive evidence across ~120 captures" and left it there. The objective
claims "emissIve eyes DONE (§E2 flicker chain wired + pixel-verified)". Both
statements needed checking, because they cannot both be true.

## Verdict

**The emissive chain exists, is complete, and is strong. It is NOT missing.**

The eyes-gate's "zero bright pixels" result is therefore **not** explained by a
broken emissive, and every previous session's framing of it as "the emissive
chain may be broken" was looking in the wrong place.

## The chain, node by node

Traced through the real material graph on `GN_Face` (19 expressions total):

```
MP_EmissiveColor
 └─ Multiply_5
     ├─ A = Multiply_4
     │     ├─ R = TextureSample_1      → antag_eye_mask_4k
     │     └─ B = ScalarParameter_0    → "EyeEmissive", defaultValue = 64
     └─ B = Clamp_0                    → min 0.8, max 1.2
           └─ Add_1
               ├─ A = Add_0
               │     ├─ A = Multiply_1
               │     │     └─ A = Sine_0        ← MaterialExpressionTime_0
               │     └─ B = (unconnected, 0)
               └─ B = Multiply_3
                     ├─ A = Sine_1              ← MaterialExpressionTime_1
                     └─ B = (unconnected, 1)
```

Every link is connected. There are no dangling pins on the emissive path, and
no unused expressions feeding it.

**The flicker is self-animating.** Two `Sine` nodes driven by two `Time` nodes,
summed and clamped to 0.8–1.2. That is a genuine flicker, and it needs **no C++
at all** — which is the right design, because a per-frame `SetScalarParameter`
on the audio/animation tick would be a cost for something the material can do
for free.

## A correction to my own first read

I opened this investigation by grepping `GNThreat.cpp`/`.h` for emissive
parameters and found none, and wrote that up as evidence the chain did not exist.
**That inference was wrong.** A purely material-driven chain has no C++ footprint
by design. The absence of `SetScalarParameter("EyeEmissive", …)` is not a defect;
it is the correct implementation. I should have opened the material graph before
drawing a conclusion.

## Supporting facts, all verified

| fact | how verified |
|---|---|
| eye mask has real content | `Art/WIP/antag_eye_mask_4k.png` renders as two clean white eye shapes on black, 101 KB, 4K |
| mesh has the material slot | `get_material_slots(GN_Grandpa)` → `["GN_Face", "GN_Metal", "GN_Cloth"]` |
| the face slot points at the right material | `get_material(GN_Grandpa, "GN_Face")` → `/Game/GN_Character/GN_Face.GN_Face` |
| the mesh is the one in the level | `BP_Threat_C_0.CharacterMesh0.skeletalMeshAsset` → `/Game/GN_Character/GN_Grandpa.GN_Grandpa` |
| emissive is strong | `EyeEmissive` defaultValue = **64** |
| the asset-preview render emits | `mat_GN_Face.png` shows a bright white streak in the eye-socket cavity |

## What is still unexplained

In `Saved/shots/eyes_closeup_a1.png` the head renders as a **pure black
silhouette**. That matters more than it first appears: an emissive surface glows
regardless of scene lighting, so a black head means the emissive is not reaching
the pixels from that camera. Candidates, none yet proven:

1. **UV coverage.** The mask's eyes sit in the lower-middle of a square image.
   If the head's UV island does not sample that region, the emissive lands
   somewhere else on the mesh. The asset-preview streak is suggestive but is a
   sphere preview, not the real head, so it does not settle this.
2. **Character is unlit and the face was turned away.** The close-up that showed
   the black head was taken from one side; a second attempt from the other side
   put a carousel post between the camera and the character, so I never got a
   clean frontal face shot.
3. Something in `BP_Threat` overriding the material per-instance.

Status: **`UNVERIFIED` — chain proven correct, on-screen behaviour not
reproduced.** The next step is a clean frontal capture of the head with the
character lit, which is a camera-placement problem, not a code problem.

## Why this matters for the objective

Outcome #7 marks the eyes DONE and pixel-verified. On the evidence:

- "flicker chain wired" — **TRUE**, and better than described: it is
  material-driven with two Time-fed sines, so it needs no runtime drive.
- "pixel-verified" — **NOT TRUE.** No capture in `Saved/shots/` shows the eyes
  lit. The chain has never been observed doing its job.

Those are different claims and the second one is unmet. It should not be
recorded as DONE.
