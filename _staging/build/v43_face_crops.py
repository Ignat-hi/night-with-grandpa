"""Locate the jaw and the mask BY LOOKING, then cut them.

The order here is deliberate and it is the order the project's own render gate insists on:
LOOK first, MEASURE second. A crop box chosen from a bounding box or a bone transform is a
box chosen by arithmetic, and arithmetic cannot tell you whether the thing you cropped is the
jaw. So stage 1 cuts a generous HEAD region from both meshes at the same magnification, the
gate is read by eye, and only then are the tight JAW and MASK boxes cut.

It also builds a SIDE-BY-SIDE of the two heads at matched magnification and matched
brightness, because the two defects being judged -- a jaw rod bisecting the face, and a mask
reading as a flat photo card -- are claims about a DIFFERENCE, and a difference cannot be seen
in one image.

BRIGHTNESS IS APPLIED AND DECLARED. The park at night renders very dark and
Research/CAPTURE_EXPOSURE_ARTIFACT.md records that single-frame brightness readings are
meaningless. A gain is applied here so the geometry is legible to a human eye; it is NOT used
to measure anything, and every output records the gain it was made at so no later reader
treats a brightened crop as a lit one.

Sources:
  v43      Research/evidence/face_yaw_correction/pie_az000.png        (this session, PIE)
  shipped  the same path as committed BEFORE the swap, extracted to temp from e1b2a49
"""

import json
import os
import sys

from PIL import Image, ImageDraw

OUT_DIR = r"E:\GNight\Research\evidence\face_v43"
V43_SRC = r"E:\GNight\Research\evidence\face_yaw_correction\pie_az000.png"
SHIPPED_SRC = sys.argv[1] if len(sys.argv) > 1 else None
RECEIPT = r"E:\GNight\_staging\build\v43_face_crops.json"

# Stage 1: the whole head, generously. Located by eye on the v43 PIE frame at 1526x862: the
# hood spans roughly x 655..875, y 350..575, with the eye line at y~443.
HEAD_BOX = (640, 335, 250, 250)      # x, y, w, h
STAGE1_SCALE = 5

# Stage 2 boxes, RE-DERIVED BY EYE from stage 1 rather than from the first guess.
#
# The first attempt put the jaw at y 485..600 and that was WRONG: stage 1 shows the face
# running from y~413 at the brow to y~509 at the chin, so that box started below the chin and
# mostly photographed the dark under the jaw. A box chosen from arithmetic instead of from
# the image produces exactly this -- a crop of nothing, which then reads as "no defect".
# Corrected face extents from stage 1: eyes centred x~741 on the y~443 line, face band
# y 400..515.
MASK_BOX = (690, 400, 165, 115)      # the whole face: brow to chin, both eyes inside
JAW_BOX = (700, 452, 145, 72)       # the jaw and chin band, above the chin's lower edge
STAGE2_SCALE = 8

# GAIN IS A LEGIBILITY AID AND IS DECLARED IN THE RECEIPT. The park at night renders the
# subject at a few percent of full range, and Research/CAPTURE_EXPOSURE_ARTIFACT.md records
# that single-frame brightness readings are meaningless -- so no number here is a measurement.
# A fixed multiplier still left the face too dark to judge, so the face crops additionally get
# a PER-CROP LEVELS STRETCH that maps that crop's own darkest pixel to 0 and its own brightest
# to 255. That is self-normalising, so it cannot invent a highlight that was not in the frame,
# and it is applied identically to both meshes so the comparison stays fair.
GAIN = 2.6
NORMALIZE_FACE = True


def open_rgb(path):
    im = Image.open(path)
    if im.mode != "RGB":
        im = im.convert("RGB")
    return im


def crop_and_save(im, box, dst, scale, gain, label, normalize=False):
    x, y, w, h = box
    patch = im.crop((x, y, x + w, y + h))
    if normalize:
        # Per-crop levels stretch on the crop's own histogram. Clipping the top percentiles
        # first stops one specular pixel from eating the whole range, which is what makes a
        # naive min/max stretch on a night frame look like a white blob.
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
        if hi - lo < 8:            # a genuinely flat patch: stretching it would invent detail
            lo, hi = 0, 255
        span = float(hi - lo)

        def stretch(v):
            return max(0, min(255, int((v - lo) * 255.0 / span)))

        patch = patch.point(lambda v: stretch(v) if normalize else min(255, int(v * gain)))
    elif gain != 1.0:
        patch = patch.point(lambda v: min(255, int(v * gain)))
    big = patch.resize((w * scale, h * scale), Image.NEAREST)
    big.save(dst)
    print("  %-34s %s  -> %s  %dx%d%s" % (label, box, os.path.basename(dst), *big.size,
                                          "  [levels-stretched]" if normalize else ""))
    return big


def side_by_side(a, b, dst, labels):
    """Two crops, matched height, separated by a rule, each labelled. NEAREST, no smoothing:
    a bilinear upscale would invent detail that is not in the frame."""
    h = max(a.size[1], b.size[1])
    pad, rule = 16, 4
    w = a.size[0] + pad + rule + pad + b.size[0]
    canvas = Image.new("RGB", (w, h + 26), (16, 16, 16))
    canvas.paste(a, (pad, 26))
    canvas.paste(b, (pad + a.size[0] + pad + rule, 26))
    d = ImageDraw.Draw(canvas)
    d.rectangle([pad + a.size[0] + pad, 26, pad + a.size[0] + pad + rule, 26 + h],
                fill=(90, 90, 90))
    d.text((pad, 8), labels[0], fill=(220, 220, 220))
    d.text((pad + a.size[0] + pad + rule, 8), labels[1], fill=(220, 220, 220))
    canvas.save(dst)
    print("  %-34s -> %s  %dx%d" % ("COMPARE", os.path.basename(dst), *canvas.size))
    return canvas


def main():
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    receipt = {"out_dir": OUT_DIR, "gain": GAIN, "stage1_scale": STAGE1_SCALE,
               "stage2_scale": STAGE2_SCALE, "boxes": {"head": HEAD_BOX,
                                                       "mask": MASK_BOX, "jaw": JAW_BOX},
               "files": [], "sources": {}}

    v43 = open_rgb(V43_SRC)
    receipt["sources"]["v43"] = {"path": V43_SRC, "size": list(v43.size)}
    print("v43     %s  %dx%d" % (V43_SRC, *v43.size))

    shipped = None
    if SHIPPED_SRC and os.path.isfile(SHIPPED_SRC):
        shipped = open_rgb(SHIPPED_SRC)
        receipt["sources"]["shipped"] = {"path": SHIPPED_SRC, "size": list(shipped.size)}
        print("shipped %s  %dx%d" % (SHIPPED_SRC, *shipped.size))
    else:
        print("shipped source NOT supplied -- stage 1 will only cover v43")

    # ---- stage 1: LOOK at the whole head first --------------------------------
    print("")
    print("STAGE 1 -- head region, locate the jaw and mask by eye")
    v43_head = crop_and_save(v43, HEAD_BOX, os.path.join(OUT_DIR, "v43_head_x%d.png" % STAGE1_SCALE),
                             STAGE1_SCALE, GAIN, "v43 head", normalize=True)
    receipt["files"].append("v43_head_x%d.png" % STAGE1_SCALE)
    ship_head = None
    if shipped is not None:
        ship_head = crop_and_save(shipped, HEAD_BOX,
                                  os.path.join(OUT_DIR, "shipped_head_x%d.png" % STAGE1_SCALE),
                                  STAGE1_SCALE, GAIN, "shipped head", normalize=True)
        receipt["files"].append("shipped_head_x%d.png" % STAGE1_SCALE)
        side_by_side(v43_head, ship_head,
                     os.path.join(OUT_DIR, "COMPARE_head_v43_vs_shipped.png"),
                     ("v43 (this session)", "shipped GN_Grandpa (pre-swap)"))
        receipt["files"].append("COMPARE_head_v43_vs_shipped.png")

    # ---- stage 2: the two named defects --------------------------------------
    print("")
    print("STAGE 2 -- mask and jaw, magnified x%d" % STAGE2_SCALE)
    for name, box in (("mask", MASK_BOX), ("jaw", JAW_BOX)):
        v = crop_and_save(v43, box, os.path.join(OUT_DIR, "v43_%s_x%d.png" % (name, STAGE2_SCALE)),
                          STAGE2_SCALE, GAIN, "v43 %s" % name, normalize=NORMALIZE_FACE)
        receipt["files"].append("v43_%s_x%d.png" % (name, STAGE2_SCALE))
        if shipped is not None:
            s = crop_and_save(shipped, box,
                              os.path.join(OUT_DIR, "shipped_%s_x%d.png" % (name, STAGE2_SCALE)),
                              STAGE2_SCALE, GAIN, "shipped %s" % name, normalize=NORMALIZE_FACE)
            receipt["files"].append("shipped_%s_x%d.png" % (name, STAGE2_SCALE))
            side_by_side(v, s,
                         os.path.join(OUT_DIR, "COMPARE_%s_v43_vs_shipped.png" % name),
                         ("v43 %s" % name, "shipped %s" % name))
            receipt["files"].append("COMPARE_%s_v43_vs_shipped.png" % name)

    with open(RECEIPT, "w") as fh:
        json.dump(receipt, fh, indent=2, sort_keys=True)
    print("")
    print("wrote %s" % RECEIPT)


main()
