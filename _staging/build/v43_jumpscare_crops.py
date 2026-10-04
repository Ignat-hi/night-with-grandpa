"""CROP THE JUMPSCARE FRAMING. Locate the head by eye first, then cut the jaw and the mask.

This exists because the 150 cm ring is the WRONG framing to judge the two defects the v43
swap was made to fix. The mesh argument is stated in triangles-per-pixel AT THE JUMPSCARE
FRAMING, and the 150 cm PIE ring produced a verdict that was half right for the wrong reason:
the mask dot-grid defect showed unmistakably, and NO jaw rod appeared in EITHER mesh -- which
is a fact about a 150 cm shot, not about the fix. Judging a jumpscare defect from a
conversation shot is the same error as judging the loading screen from a field assertion.

Stage 1 cuts a generous head region so the box is chosen BY LOOKING. Stage 2 cuts the mask and
the jaw from that region. Levels are stretched per crop, identically for both meshes, and the
stretch is declared: no number produced here is a measurement, and
Research/CAPTURE_EXPOSURE_ARTIFACT.md is the reason.

  GN_JSC_V43      path to the v43 jumpscare frame      (required)
  GN_JSC_SHIPPED  path to a shipped-mesh jumpscare frame (optional; enables the comparison)
"""

import json
import os

from PIL import Image, ImageDraw

OUT_DIR = r"E:\GNight\Research\evidence\face_v43"
RECEIPT = r"E:\GNight\_staging\build\v43_jumpscare_crops.json"

V43 = os.environ.get("GN_JSC_V43") or ""
SHIPPED = os.environ.get("GN_JSC_SHIPPED") or ""

# STAGE 1 -- generous. Filled from looking at the frame; deliberately loose so a misjudgement
# costs margin rather than the subject.
HEAD_BOX = (330, 60, 900, 760)
STAGE1_SCALE = 2

# STAGE 2 -- the mask carries the eyes and the surface between and below them; the jaw is the
# chin band and the mandible line below the eyes. Both are set from the stage 1 look.
MASK_BOX = (520, 300, 500, 260)
JAW_BOX = (540, 500, 460, 190)
STAGE2_SCALE = 4


def open_rgb(p):
    im = Image.open(p)
    return im.convert("RGB") if im.mode != "RGB" else im


def stretch(patch):
    """Percentile levels stretch on this crop's own histogram (0.5% each end).

    Percentile rather than min/max because one specular pixel would otherwise own the whole
    range on a night frame. Declared, and applied identically to both meshes.
    """
    grey = patch.convert("L")
    hist = grey.histogram()
    total = sum(hist)
    lo, hi = 0, 255
    acc = 0
    for v in range(256):
        acc += hist[v]
        if acc >= total * 0.005:
            lo = v
            break
    acc = 0
    for v in range(255, -1, -1):
        acc += hist[v]
        if acc >= total * 0.005:
            hi = v
            break
    if hi - lo < 8:
        lo, hi = 0, 255
    span = float(hi - lo)
    return patch.point(lambda v: max(0, min(255, int((v - lo) * 255.0 / span))))


def cut(im, box, dst, scale, label):
    x, y, w, h = box
    big = stretch(im.crop((x, y, x + w, y + h))).resize((w * scale, h * scale), Image.NEAREST)
    big.save(dst)
    print("  %-30s %s -> %s  %dx%d" % (label, box, os.path.basename(dst), *big.size))
    return big


def side_by_side(a, b, dst, la, lb):
    h = max(a.size[1], b.size[1])
    pad, rule = 16, 4
    w = a.size[0] + pad + rule + pad + b.size[0]
    canvas = Image.new("RGB", (w, h + 26), (16, 16, 16))
    canvas.paste(a, (pad, 26))
    canvas.paste(b, (pad + a.size[0] + pad + rule, 26))
    d = ImageDraw.Draw(canvas)
    d.rectangle([pad + a.size[0] + pad, 26, pad + a.size[0] + pad + rule, 26 + h],
                fill=(90, 90, 90))
    d.text((pad, 8), la, fill=(220, 220, 220))
    d.text((pad + a.size[0] + pad + rule, 8), lb, fill=(220, 220, 220))
    canvas.save(dst)
    print("  %-30s -> %s  %dx%d" % ("COMPARE", os.path.basename(dst), *canvas.size))
    return canvas


def main():
    if not V43 or not os.path.isfile(V43):
        print("GN_JSC_V43 not set or not a file; nothing to do")
        return
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)

    v = open_rgb(V43)
    s = open_rgb(SHIPPED) if SHIPPED and os.path.isfile(SHIPPED) else None
    print("v43     %s  %dx%d" % (V43, *v.size))
    if s is not None:
        print("shipped %s  %dx%d" % (SHIPPED, *s.size))
    else:
        print("shipped jumpscare frame NOT supplied -- v43 only")

    receipt = {"v43": V43, "shipped": SHIPPED or None,
               "boxes": {"head": HEAD_BOX, "mask": MASK_BOX, "jaw": JAW_BOX},
               "stage1_scale": STAGE1_SCALE, "stage2_scale": STAGE2_SCALE,
               "files": [], "note": "per-crop percentile levels stretch; not a measurement"}

    print("")
    print("STAGE 1 -- head, locate mask and jaw by eye")
    vh = cut(v, HEAD_BOX, os.path.join(OUT_DIR, "v43_jsc_head_x%d.png" % STAGE1_SCALE),
             STAGE1_SCALE, "v43 head")
    receipt["files"].append("v43_jsc_head_x%d.png" % STAGE1_SCALE)
    if s is not None:
        sh = cut(s, HEAD_BOX, os.path.join(OUT_DIR, "shipped_jsc_head_x%d.png" % STAGE1_SCALE),
                 STAGE1_SCALE, "shipped head")
        receipt["files"].append("shipped_jsc_head_x%d.png" % STAGE1_SCALE)
        side_by_side(vh, sh, os.path.join(OUT_DIR, "COMPARE_jsc_head_v43_vs_shipped.png"),
                     "v43 (55 cm)", "shipped (55 cm)")
        receipt["files"].append("COMPARE_jsc_head_v43_vs_shipped.png")

    print("")
    print("STAGE 2 -- mask and jaw at the jumpscare framing")
    for name, box in (("mask", MASK_BOX), ("jaw", JAW_BOX)):
        a = cut(v, box, os.path.join(OUT_DIR, "v43_jsc_%s_x%d.png" % (name, STAGE2_SCALE)),
                STAGE2_SCALE, "v43 %s" % name)
        receipt["files"].append("v43_jsc_%s_x%d.png" % (name, STAGE2_SCALE))
        if s is not None:
            b = cut(s, box, os.path.join(OUT_DIR, "shipped_jsc_%s_x%d.png" % (name, STAGE2_SCALE)),
                    STAGE2_SCALE, "shipped %s" % name)
            receipt["files"].append("shipped_jsc_%s_x%d.png" % (name, STAGE2_SCALE))
            side_by_side(a, b, os.path.join(OUT_DIR, "COMPARE_jsc_%s_v43_vs_shipped.png" % name),
                         "v43 %s (55 cm)" % name, "shipped %s (55 cm)" % name)
            receipt["files"].append("COMPARE_jsc_%s_v43_vs_shipped.png" % name)

    with open(RECEIPT, "w") as fh:
        json.dump(receipt, fh, indent=2, sort_keys=True)
    print("")
    print("wrote %s" % RECEIPT)


main()
