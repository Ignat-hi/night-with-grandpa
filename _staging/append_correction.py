import io
p = r"E:\GNight\Research\grandpa_face_eyes_audit_2026-10-01.md"
s = io.open(p, encoding="utf-8").read()

correction = """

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

Measured on the source image, `Art\\WIP\\antag_eye_mask_4k.png`:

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

Re-imported into `Content\\GN_Character\\T_GNCloth_ORM.uasset` and **proven with a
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
"""
io.open(p, "w", encoding="utf-8", newline="").write(s + correction)
print("correction appended to the grandpa audit (marked, not deleted)")