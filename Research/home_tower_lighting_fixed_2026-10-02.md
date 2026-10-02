# Home + Tower lighting: 139 -> 53, and the amber wash is gone

Closes the loop opened by `Research/home_tower_lighting_census_2026-10-02.md`, which measured
the cause and refused to guess. This is the change, the measured result, and the picture.

## What was changed

`_staging/fix_home_tower_lighting.py`, both levels saved to disk (verified with `git status`,
not by the script's own "saved" message — see the note below).

**1. Fixture colour, 18 lights.** Every interior point light in Home (8) and every point and
spot light in Tower (10) was `rgb=255/133/46` — a saturated orange, roughly 2500 K pushed much
further. Now `255/200/150`, a warm incandescent.

**2. `exposure_offset = -1.6`** on the existing unbound `PostProcessVolume_0` in both levels,
with `b_override_exposure_offset`. That volume had **zero** overrides enabled, so before this
nothing at all was being done about exposure, contrast, vignette or saturation in any level.

**Intensity was deliberately NOT touched.** The census had shown Factory runs four times darker
with lights 20–100× stronger, so intensity was the wrong first lever. It was left as the
authorised next step — and the re-capture below shows it is now the step that remains.

## The measured result — the gate moved

Per-frame mean Rec.601 luminance, same cameras, same harness:

| frame | before | after | change |
|---|---|---|---|
| Home close_texture | 139.32 | **53.09** | −62 % |
| Home void_check | 140.83 | **56.49** | −60 % |
| Home exterior | 149.70 | **58.81** | −61 % |
| Tower close_texture | 136.25 | **51.47** | −62 % |

Clipping stayed negligible throughout: 0.044 %–0.404 %, against 0.17 %–1.40 % before. So this
is a genuine exposure reduction, not a crush — nothing is being clipped to make the number look
better.

**This is NOT the target yet.** The goal written down was ~20–40, and the frames sit at 51–59.
Stated as partial rather than rounded up.

One frame, Tower `catwalk_void`, returned **`OK-BUT-DRIFTING`** and carries no verdict. Auto
exposure was still moving when the frame was taken, so its luminance is a snapshot of the eye
adapting and not of the scene — the same rule that excluded three frames last pass.

## What the picture shows

Home `close_texture`, before → after:

- **Before:** every surface crushed into one amber band, shadows filled, no colour anywhere.
  Mean luminance 139.32.
- **After:** cool blue-grey plaster walls with visible surface texture, a bare bulb that now
  reads as an actual *source* with warm falloff across the ceiling, a dark window onto night
  with warm spill along the mullions, wood plank flooring with real grain, and a genuinely dark
  alcove.

The thing that matters is not the number. **There is somewhere dark for Grandpa to come from
now.** That is the difference between a lit room and a night-survival horror scene, and it is
the entire point of the census finding that hue — not intensity — was carrying the wash.

## What the change exposed next

The walls now read as heavy blue speckle rather than plaster. That is almost certainly an
over-strong normal map on `T_PaintedPlaster017_NormalDX` (material `M_Home_Walls`), and it was
invisible while the frame was blown out at 139 — a default-detail read cannot be judged under a
wash. It is `UNVERIFIED`; the fix is a normal-strength reduction, not a texture reimport, and it
should be judged on a re-capture rather than assumed.

## A tooling constraint, measured, that shapes what is possible

**Only 7 `b_override_*` flags exist on `PostProcessSettings` in UE 5.8:**

```
b_override_exposure_offset
b_override_eye_adaptation_high_percent
b_override_eye_adaptation_low_percent
b_override_eye_adaptation_max_brightness
b_override_eye_adaptation_min_brightness
b_override_eye_adaption_speed_down
b_override_eye_adaption_speed_up
```

So **vignette, colour contrast and colour saturation overrides cannot be set from Python at
all** — the `FOverrideBitField` that gates them is not exposed. The values can be written and
will simply be ignored. That is why this pass produced a genuine exposure shift and no vignette
or grading, and it is why those two levers need the editor UI rather than a script.

Two name corrections found by probing rather than assuming, both of which would have reported
success while setting nothing:

- `exposure_compensation` **does not exist** in 5.8; the property is `exposure_offset`.
- `color_contrast` and `color_saturation` are **`Vector4`**, not floats.

## Three failed saves, and why the script had to be trusted less than `git status`

`EditorLoadingAndSavingUtils.save_map` was called three wrong ways, and every failure landed
**after** the light colours were already changed in memory — so each attempt printed a
plausible per-level progress line and persisted nothing:

| attempt | error |
|---|---|
| `save_map(package)` | `required argument 'asset_path' (pos 2) not found` |
| `save_map(package, package)` | `Cannot nativize 'str' as 'World'` |
| — | `save_map` wants a **World object**; `EditorAssetLibrary.save_asset` is the path |

`EditorAssetLibrary.save_asset` is used instead, and the result was confirmed by
`git status --short Content/GrandpaNight/Maps` showing both `.umap` files modified. **A
per-level "saved" line is a claim; the working tree is the evidence.**

## Next step, named

Home and Tower judgeable frames are at **51–59** against a target of **20–40**. The authorised
step 3 is now live: trim interior point/spot intensity, which the census showed is a real lever
*after* hue and exposure are handled. Re-capture and read the number. Do not push
`exposure_offset` much further alone — the clipping is already near zero and further pull
starts crushing the dark areas rather than widening the range.