# Checkerboard: GONE on every level — and it had been hiding a lighting problem

`Research/checkerboard_gone_2026-10-02.md` showed the Factory free of the grid and said Home
and Tower were "0 compile failures, not seen on screen". This closes that, on every level, and
records what the fix exposed.

## Home and Tower, photographed

Eight frames captured, **0** `Default Material will be used`, **0** `Failed to compile
Material`. Five frames judgeable; three are `EXPOSURE-NOT-SETTLED` and are not judged.

**`gate_homedawn_02_close_texture.png`** — a room with wood-grain walls carrying visible normal
detail, plank flooring with per-board tonal variation, a mullioned window onto night, a ceiling
with its own texture, a bare hanging bulb, and a cabinet in an alcove. No checkerboard on any
surface.

**`gate_towernight_02_close_texture.png`** — a plaster wall with surface relief and a light
bloom, three pendant lamps with ribbed stems and specular metal shades, a catwalk railing, a
wooden trestle, a dark bench top. No checkerboard on any surface.

## The full measured picture, all four levels

Mean Rec.601 luminance per judgeable frame, from the sidecars:

| level | frames | mean luminance | clipped |
|---|---|---|---|
| **Park** | 9.13 (interior), 30.35 (exterior) | **9–30** | 0.000 % |
| **Factory** | 29.87 / 20.18 / 39.16 / 37.34 | **20–39** | 0.000 % |
| **Home** | 139.32 / 140.83 / 149.70 | **139–150** | 0.171–1.400 % |
| **Tower** | 136.25 / 141.06 | **136–141** | 0.247–0.516 % |

**The checkerboard is gone from all four.**

## What the fix exposed, and it is a real defect

**Home and Tower interiors are washed out.** They sit at **~140 mean luminance against the
Park's 9 and the Factory's 20–39** — four to fifteen times brighter than the darkest levels in
a game that is supposed to be a night-survival horror piece.

And it is **not clipping**: `frac_clipped` is 0.17 %–1.40 %, essentially nothing. These frames
are not blown out in the technical sense. They are **bright, warm and low-contrast** — every
surface compressed into the same amber band, shadows filled, nothing dark left to hide in.

**The checkerboard was hiding this.** A default-material surface reflects one flat tone and
carries no lighting variation, so a badly-lit room looked like a material bug. Now that real
materials render, the lighting is visible for what it is. Fixing the materials did not
introduce this problem; it **exposed** it, and it would have been found at the next art pass
regardless.

This is the honest sequence: material defect → fixed → real defect finally visible. Reading the
washed-out interiors as "the fix broke the lighting" would be wrong in both directions.

## Frames deliberately NOT judged

- **3 × `EXPOSURE-NOT-SETTLED`** — auto-exposure still converging, e.g. Home interior
  `99.78 -> 108.81 (delta 9.03 > 2.00) across 6 frames`, Tower interior `92.49 -> 96.99`,
  Tower void `120.08 -> 123.00`. A brightness read from these is a snapshot of the eye adapting,
  not of the scene — the trap in `Research/CAPTURE_EXPOSURE_ARTIFACT.md`.
- **2 × `NEAR-BLACK-CHECK-FRAME`** (Park interior, 0.56 and 6.58) — the harness refuses these
  and points at `docs/topic/tooling-contracts.md` §5: *an odd capture is a camera bug until
  proven otherwise, check that the subject is in frame before calling the scene dark.*

Neither class of frame may carry a verdict. They are listed so the omission is deliberate and
visible rather than a silent gap.

## Next step for the lighting, and it is a decision not a hunt

Home and Tower need the same treatment that reads as night: drop interior intensity, restore
shadow depth, and widen the value range so there is somewhere dark for Grandpa to come from.
That is a lighting-authoring decision with a measured target — Home and Tower judgeable frames
at **~20–40** mean luminance, not 140 — and it is `UNVERIFIED` until a re-capture moves the
number. Do not "fix" it by lowering auto-exposure alone: `exposure_settled` already proves the
eye has converged, so the scene really is that bright.