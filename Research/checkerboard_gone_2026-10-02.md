# Checkerboard: GONE, and looked at

`Research/checkerboard_CLOSED_2026-10-02.md` closed the **material** cause and said plainly
that a zero-warning log is not a picture. This is the picture.

## What the two renders show

**`checkerboard_gone_close_texture.png`** — a close camera on the factory floor. What is on
screen is a **real industrial diamond-plate tread**: normal-mapped bevels on every lozenge,
specular response along the raised edges, roughness variation between the plate faces and the
raised pattern, all under the factory's red emergency lighting. Camera `pitch=-3.0 yaw=-45.0`.

**`checkerboard_gone_exterior.png`** — a wide exterior of the whole factory volume. Building
shell, red interior lighting, rows of wall-mounted fixtures along two walls, catwalk/gantry
structures, a lit floor plane, night sky gradient, ground plane.

**No checkerboard in either.** And no default-material surface anywhere in frame.

## Why these two images are evidence, and not just pictures

The project's render gate exists because a dark scene reads as black and a temporal upscaler
can invent detail. Both sidecars confirm the confounds were removed before capture:

| | close_texture | exterior |
|---|---|---|
| `exposure_settled` | **True** (delta 0.00) | **True** (delta 0.01) |
| `frame_verdict` | **OK** | **OK** |
| mean luminance | 20.18 | 37.34 |
| `temporal_neutralised` | **True** | — |
| `temporal_active` | True (TSR, `r.AntiAliasingMethod=4`) | True |
| `r.TemporalAA.Upsampling` before→after | `1 → 0` **OK** | — |

`exposure_settled: True` is the trap from `Research/CAPTURE_EXPOSURE_ARTIFACT.md` — a single
frame captured before auto-exposure converges reads a dark scene as pure black, which is how
the earlier "park sky is 89% black" figures were manufactured. The harness settles the eye
first and reports the delta. `temporal_neutralised: True` means the upscale was disabled for
the capture, so the normal-map detail visible on the diamond tread is geometry and not TSR
guesswork.

The run log also carries the load-time half: **`Default Material will be used` = 0** and
**`Failed to compile Material` = 0** at capture time, with all four frames `OK`.

Receipts: `_staging/eyesgate_checker.log`, `_staging/build/capture_eyes_gate_ledger.json`,
and the per-shot sidecars in `Saved/shots/`.

## What changed, in one line

The material generator gave **every** texture-sample node `SAMPLERTYPE_COLOR`. The compiler
compares that against the texture's own sampler, refuses to compile on a mismatch, and UE
silently substitutes the default material — which is the checkerboard. 43 nodes across 19
materials were retyped from their own textures (`8258ea1`), on top of 15 textures whose sRGB
had been wrong (`05a67fe`).

## Scope of the claim

- **Home and Tower materials are proven to compile** (the load-time count covered all 38 art
  materials, and the 19 edited ones are Home/Tower/Concrete). The two renders above are
  **Factory**. Home and Tower have **not yet been photographed**, so for those two levels the
  claim is "0 compile failures", not "seen on screen".
- Materials outside `/Game/Art` — Grandpa's face, the character masters — were never touched
  and are `UNVERIFIED` for this defect.
- The grid is gone. What replaces it is the project's actual art, which is a different and
  still-open question about lighting and composition: the exterior reads very dark, and that is
  a look decision to be judged, not a defect.