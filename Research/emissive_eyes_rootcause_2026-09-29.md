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

## Why every previous capture missed it — a level finding, not a material one

`BP_Threat_C_0` sits at world origin `(0, 0, 96)`, and **the carousel is at the
world origin too.** The AABB confirms the overlap: the actor's bounds span
`x −50.7 … 240, y −80 … 80`, i.e. it is standing inside the carousel footprint.

That single fact invalidates the framing of every prior close-up. Any camera
placed near the head to inspect the face was looking *through carousel posts,
horses and canopy ribs* — which is exactly what the captures show: a black shape
with a pink wireframe and a second attempt where a vertical post filled the
frame. Nobody was looking at a dark face; they were looking at a face-sized gap
in a carousel.

This is also a **gameplay** finding, not only a capture one: Grandpa's adopted
spawn point is inside set dressing, which is a poor place for the antagonist to
appear and a poor place for the player to be able to read his face at all.

To get a clean look he was temporarily relocated to open ground at
`(1500, −1500, 96)` with a temporary point light, which produced
`eyes_lit_front3.png` — a correctly lit park, but the hood and cloth dominate
and the face is still too small and too occluded to read the eyes. **The level
was then restored exactly**: `BP_Threat_C_0` back to `(0, 0, 96)` rot `(0,0,0)`,
probe light deleted, verified zero `PointLight` actors remaining.

## What is still unexplained

In `Saved/shots/eyes_closeup_a1.png` the head renders as a **pure black
silhouette**. That matters more than it first appears: an emissive surface glows
regardless of scene lighting, so a black head means the emissive is not reaching
the pixels from that camera. Candidates, none yet proven:

1. **UV coverage.** The mask's eyes sit in the lower-middle of a square image.
   If the head's UV island does not sample that region, the emissive lands
   somewhere else on the mesh. The asset-preview streak is suggestive but is a
   sphere preview, not the real head, so it does not settle this. **This is the
   leading hypothesis** and it is checkable without rendering: compare the head
   island's UVs against the eye region's position in the mask.
2. **Scale.** The face occupies a small fraction of a 226 cm character whose hood
   and cloth are the visually dominant elements. Even a working emissive may be
   only a few pixels at gameplay distance, which would explain "no bright pixels"
   across wide shots while the chain is entirely correct.
3. Something in `BP_Threat` overriding the material per-instance.

Status: **`UNVERIFIED` — chain proven correct, on-screen behaviour not
reproduced.** What is now needed is not another blind camera move but a purpose
lit portrait: either a dedicated capture rig framing the head alone, or a UV
audit. Both are art tasks, and the second is cheaper and more decisive.

## Two changes this investigation justifies

1. **Move `BP_Threat_C_0` off the carousel.** It is inside set dressing, which
   hurts readability of the character in gameplay and blocks every capture
   attempt at his face.
2. **Enlarge the face / reduce hood dominance.** A 226 cm character whose head
   is a small fraction of the silhouette will not sell emissive eyes at gameplay
   distance, which is the distance that matters for a horror game.

Neither is a code fix. Both are the reason the objective's evidence gate has
never been satisfiable with the current art.

## Why this matters for the objective

Outcome #7 marks the eyes DONE and pixel-verified. On the evidence:

- "flicker chain wired" — **TRUE**, and better than described: it is
  material-driven with two Time-fed sines, so it needs no runtime drive.
- "pixel-verified" — **NOT TRUE.** No capture in `Saved/shots/` shows the eyes
  lit. The chain has never been observed doing its job.

Those are different claims and the second one is unmet. It should not be
recorded as DONE.
