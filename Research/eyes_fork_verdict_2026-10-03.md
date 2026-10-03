# Objective #7 — "emissive eyes DONE (flicker chain wired + pixel-verified)"

**VERDICT: the claim is PARTLY TRUE, and the "pixel-verified" half is FALSE.**

The emissive chain is real, wired, and reaching visible pixels. The verification that was
reported as proving it was measuring the wrong pixels, and the numbers it produced are not
evidence for the claim. Objective #7 cannot be marked done.

| Claim component | Verdict | Evidence |
|---|---|---|
| "flicker chain wired" | **TRUE** | `MP_EMISSIVE_COLOR` connected; graph walked from its own pins |
| "emissive eyes present and visible" | **TRUE** | Two emissive points found, 13.72 cm apart, light-independent |
| "pixel-verified" | **FALSE** | The gate's rect is not on the eyes; c1 fails on all three correct rects |
| Objective #7 status | **NOT DONE** | Cannot pass as written; the threshold is not the obstacle |

---

## The fork: (A) instrument or (B) content

**(A) — the INSTRUMENT was wrong.** Grandpa's face is fine. His eyes are visible, emissive,
and facing roughly 90–135° to the actor's own `+X`.

What decided it, in order:

1. **The gate photographed the right profile, not the face.** Its `POSE_OVERRIDE` is
   `az: 270.0`. Re-derived from the live actor transform (yaw 45.0°) that places the camera at
   **exactly −90.0° from his nose** — his right side. The front is `az=0`. The gate never took it.

2. **Its rect was ~100 px above and left of the eyes anyway.** The forced rect `(739, 426)`
   was derived by eye from a magnified crop. Projecting the live `jaw` bone (`z=193.5`) into that
   exact camera gives screen `y≈431` — so the rect sits on the jaw. The eyes are at `y≈528`.
   Both facts are in the same frame, 100 px apart.

3. **The mesh was never identified.** `eyes_flicker_gate_e4_result.json` records
   `mesh.meshes == []`, because the gate read the antagonist's mesh with
   `comp.get_editor_property("static_mesh")`, which does not exist on a `SkeletalMeshComponent`.
   Correct property: the mesh is `/Game/GN_Character/GN_Grandpa`.

4. **The emissive is real.** See below. It was simply never measured.

---

## The emissive chain: wired, and provably emissive

Walked from `GN_Face`'s own property pins:

```
MP_EMISSIVE_COLOR <- Multiply
  <- Multiply
      <- TextureSample  /Game/GN_Character/antag_eye_mask_4k   (4320x4320)
      <- ScalarParameter  EyeEmissive = 8.0
  <- Clamp <- Add <- Add <- Multiply <- Sine <- Multiply <- Time
                                <- Sine <- Multiply <- Time
MP_BASE_COLOR     <- TextureSample  /Game/GN_Character/antag_face_4k   (4320x4320)
MP_ROUGHNESS      <- Lerp(0.5, 0.05, eye_mask)
```

`MP_EMISSIVE_COLOR` is connected. Two `Time` → `Sine` terms are the flicker. So
**"flicker chain wired" is TRUE.**

**And the emission is measured, not inferred.** Diffuse response scales with light; emission does
not. Same two pixels, three light intensities:

| added PointLight | pixel at `(817,531)` | pixel at `(714,525)` |
|---|---|---|
| 0 cd | 240.0 | 241.30 |
| 2000 cd | 243.89 | 245.00 |
| 8000 cd | 242.0 | 241.89 |

Movement across a 0 → 8000 cd change: **3.89 and 3.11 out of 255**, and the 8000 cd value is
*lower* than the 2000 cd one — i.e. the response is flat to within noise and does not even track
the light monotonically. These pixels are lit by the
material, not by the scene. The rig has **no `eye` or `lid` bones** (25 bones, face-hint set =
`root, pelvis, spine_01..03, neck, head, jaw, clavicle_L, clavicle_R`), which is consistent: the
emissive eye is a region of the head mesh's material, not a separate skinned mesh.

---

## Where the eyes actually are

Fine azimuth sweep at 70 cm, added light at **0**, peak pairs inside the projected head box:

| az | side | max | pair separation | verdict |
|---|---|---|---|---|
| 270 | RIGHT | 242 | **13.72 cm** | **pair** |
| 300 | RIGHT | 239 | 12.00 cm | pair |
| 315 | RIGHT | 238 | 8.70 cm | pair |
| 330 | RIGHT | 241 | — | single |
| 345 | FRONT | 179 | — | single |
| 000 | FRONT | 157 | — | single |
| 015 | FRONT | 253 | — | single |
| 045 | LEFT | 29 | — | nothing |

**Best pair: az=270, peaks at `(817,531)` and `(714,525)`, 13.72 cm apart, both at 242/255.**
At 7.505 px/cm that is **103 px of separation.**

`Research/evidence/eyes_face_truth_f1/f1_sweep_az270_head_x4.png` — what this actually is: two
pale, horizontally-elongated glowing patches on a dark hood, one either side of a vertical seam,
at the same height. They read as eyes. Not two teeth, not a spine.

---

## Criterion 1 on the correct rectangles

A 60×60 patch **cannot hold this pair**: the pair is 103 px apart at this camera distance. The
prior lane's header measured "~50 px apart, which does fit" and kept 60×60 — that was measured
at 150 cm; at 70 cm the separation is 103 px, and the patch was never re-derived when moving the
camera changed it. All three rects below were run; the 0.15–0.45 band was not widened.

| rect | size | c1 `(max−min)/mean` | verdict | c4 | verdict |
|---|---|---|---|---|---|
| `EYE_SCR_L` (60×60 on screen-left eye) | 60×60 | **0.08355** | FAIL | 1.0871 | PASS |
| `EYE_SCR_R` (60×60 on screen-right eye) | 60×60 | **0.10221** | FAIL | 1.10457 | PASS |
| `BOTH` (sized to hold the pair) | 103×103 | **0.04256** | FAIL | 1.04352 | PASS |

**c1 fails on 0 of 3. On every correctly-placed rectangle the flicker depth is 2–4× below the
band.** Best case 0.102 against a floor of 0.15.

Each series was preceded by a discarded 6-frame exposure settle. This matters: an early series of
mine ran un-settled and read frame means of `43.93, 37.99, 19.85, 19.13, …` — a 2.2× auto-exposure
ramp — which put c1 at **1.0442** and made a dead eye look violently alive. Settled, it drops to
0.13. `Research/CAPTURE_EXPOSURE_ARTIFACT.md` is the governing rule and it bit a third time.

---

## The sampling defect: it binds, and it is not the capture tool

Attributed per-term, not guessed:

| term | measured | vs 0.5 s nominal |
|---|---|---|
| `CaptureViewport` per call | **0.341 s** min, 0.369 s mean | **under** |
| pure-Python PNG decode | **0.553 s** mean | **the binding cost** |
| measured gap | **0.834 s** | 1.7× over |

(`RESULT["sampling"]` holds the *last* of the three series, 0.870 s on the 103×103 `BOTH` rect,
which decodes 59 % more rows. The 0.834 s figure is the `EYE_SCR_L`/`EYE_SCR_R` runs and is the
one that compares like-for-like with the gate's 2.363 s, since both are 60×60 patches.)
| numpy in the editor's Python | **available, 1.26.4** | — |

The prior lane reported a "0.643 s/call floor". **That is not a floor** — `CaptureViewport`
measures 0.341 s here. The cadence is reachable by the tool alone; the overshoot is
`H.png_pixels`, a per-byte Python unfilter loop. Switching the series to a partial-row decode
(`_png_pixels_partial`, stopping after the patch's last row) took the decode 0.96 s → 0.55 s and
the gap **2.363 s → 0.834 s**, a 2.8× improvement.

**0.5 s is still not reached.** Closing the remaining 0.33 s needs the numpy path, which is
available and therefore worth doing. Until then: **E4 criterion 1 at the 0.5 s cadence the plan
specifies remains UNVERIFIED** — 0.834 s cannot resolve a 7.3 Hz micro-flicker term, and aliasing
at 0.83 s could move c1 in either direction.

---

## Threshold integrity

`0.15–0.45` was **not** widened, in any run, on any rect. It failed, and that is the result.
The tempting move — reporting c1 = 0.1467 from a single run (an earlier revision of this lane
did exactly that, from a `PAIR` rect that straddled both peaks plus dark hood) and rounding it up
to "essentially passing" — is the same error as the original gate, one level up.

---

## What is still open

- **Criterion 1 does not pass on any rectangle.** The honest options are (i) raise `EyeEmissive`
  so the modulation depth clears 0.15, or (ii) find where the `Time`/`Sine` terms are attenuated
  between the mask multiply and the clamp. **Not decided here** — that is a content change and
  `GN_Face` was not written by this lane.
- **Criterion 1 at a true 0.5 s cadence** — needs the numpy decode path.
- **The face is never lit well.** Every exposure ladder rung failed its acceptance band
  (`face p50` in 12–190 **and** `p98 ≤ 248`); the chosen rung reported `p50=4.70`. This limits
  every visual judgement here and is recorded as a calibration MISS, not a pass.
- **The camera faces roughly 90–135° from the actor's `+X`.** Whether the *animation* should turn
  him toward the player is a design call, not a measurement, and is untouched.

## Files

- Gate under audit: `_staging/build/eyes_flicker_gate_e4.py` (prior lane's)
- This lane's script: `_staging/build/eyes_face_truth_f1.py`
- Launcher: `_staging/launch_eyes_face_truth_f1.ps1`
- Transcript + every number: `_staging/build/eyes_face_truth_f1_result.json`
- Images: `Research/evidence/eyes_face_truth_f1/`

**No `.uasset`, `.umap`, `Config/`, or `Source/` file was written by this lane.** `GN_Face` was
read only; `BP_Threat.uasset` was not touched; the temporary `PointLight` was destroyed
(`destroy_actor` → `True`) and the level was never saved. The test suite was not run because no
C++ changed.