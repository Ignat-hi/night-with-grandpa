# -*- coding: utf-8 -*-
r"""
face_yaw_crops.py -- magnified crops of the hood cavity, before and after the yaw correction.

WHY THIS REUSES crop_magnify INSTEAD OF OPENING PIL DIRECTLY
crop_magnify.py already encodes the two things that make a crop of a night frame readable: it
re-reads the file it WROTE and reports the numbers from that artifact rather than from the
in-memory buffer, and its --brightness divisor is recorded in the output so a brightened crop can
never be mistaken for the render.  Both matter here, because the frames being cropped are a night
scene in which the antagonist's head sits at Rec.601 luminance of roughly 5-20/255 -- without a
divisor the crop is a black rectangle and "I looked and saw nothing" becomes indistinguishable from
"the tool failed".

So this file imports crop_magnify and calls its crop(), overriding only OUT_DIR, which crop_magnify
hardcodes to the e4 directory.  Nothing in crop_magnify is modified.

THE CROPS, and what each one is for
  asauthored_az270   the pre-correction state with the camera looking INTO the face (face azimuth
                     270, camera azimuth 270).  This is the state every earlier frame shows.
  corrected_az000    the post-correction state with the camera looking into the face (face azimuth
                     0, camera azimuth 0).
  e4_facehunt_270    Research/evidence/eyes_flicker_e4/e4_facehunt_yaw+270.png -- the ORIGINAL
                     disputed image, in which one lane read "two pale eye slits above a teeth band"
                     and another read "the dental arcade itself".  Cropped at x8, un-brightened,
                     because that frame is already bright.

The two "face toward camera" crops are NOT a lighting-controlled pair and must not be compared as
one: the camera sits at world bearing 315 in the asauthored pass and 45 in the corrected pass, and
the park's lamp is fixed in the world, so the two sides are lit differently.  That is stated here
because it is the same confound that made the e4-vs-e5 comparison unreadable.

RUN  python _staging\build\face_yaw_crops.py     (standalone; needs only Pillow)
"""

import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, r"E:\GNight\_staging\build")

import crop_magnify  # noqa: E402  reused verbatim; only OUT_DIR is redirected below

OUT_DIR = r"E:\GNight\Research\evidence\face_yaw_correction"
RECEIPT = r"E:\GNight\_staging\build\face_yaw_crops_result.json"
crop_magnify.OUT_DIR = OUT_DIR

EV = r"E:\GNight\Research\evidence"
NEW = os.path.join(OUT_DIR, "faceyaw_asauthored_az270.png")
COR = os.path.join(OUT_DIR, "faceyaw_corrected_az000.png")
E4 = os.path.join(EV, "eyes_flicker_e4", "e4_facehunt_yaw+270.png")
E5 = os.path.join(EV, "eyes_flicker_e5", "e5_facehunt_yaw+270.png")

# (src, out_name, x, y, w, h, scale, brightness, purpose)
SPEC = [
    (E4, "e4_facehunt_az270_head_x8.png", 700, 395, 150, 160, 8, 1.0,
     "THE DISPUTED IMAGE. Was the bright grid eye slits or the dental arcade?"),
    (E4, "e4_facehunt_az270_head_x8_bright2.png", 700, 395, 150, 160, 8, 2.0,
     "same crop, /2, to check whether anything is being clipped at the top end"),
    (NEW, "faceyaw_asauthored_az270_head_x6.png", 690, 380, 200, 180, 6, 5.0,
     "PRE-CORRECTION, camera looking into the face. Two bright side-by-side spots?"),
    (NEW, "faceyaw_asauthored_az270_face_x8.png", 730, 420, 110, 110, 8, 5.0,
     "PRE-CORRECTION, tight on the two bright spots."),
    (COR, "faceyaw_corrected_az000_head_x6.png", 630, 350, 200, 210, 6, 6.0,
     "POST-CORRECTION, camera looking into the face (his nose)."),
    (COR, "faceyaw_corrected_az000_face_x8.png", 660, 400, 120, 120, 8, 6.0,
     "POST-CORRECTION, tight on the face region."),
    (E5, "e5_facehunt_az270_head_x6.png", 690, 380, 200, 180, 6, 5.0,
     "E5's az270 at the same crop, for the exposure comparison against e4."),
]


def main():
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    rows = []
    for src, name, x, y, w, h, scale, bright, purpose in SPEC:
        dst = os.path.join(OUT_DIR, name)
        print("")
        print("=" * 78)
        print(purpose)
        print("  src %s" % os.path.basename(src))
        if not os.path.isfile(src):
            print("  MISSING: %s" % src)
            rows.append({"out": dst, "error": "source missing", "src": src})
            continue
        try:
            crop_magnify.crop(src, dst, x, y, w, h, scale, bright)
            rows.append({"out": dst, "src": src, "crop": [x, y, w, h], "scale": scale,
                         "brightness_divisor": bright, "purpose": purpose,
                         "bytes": os.path.getsize(dst)})
        except Exception as exc:
            print("  FAILED %s: %s" % (type(exc).__name__, exc))
            rows.append({"out": dst, "src": src, "error": "%s: %s" % (type(exc).__name__, exc)})
    with open(RECEIPT, "w", encoding="utf-8") as fh:
        json.dump({"out_dir": OUT_DIR, "crops": rows}, fh, indent=1)
    print("")
    print("=" * 78)
    print("%d/%d crops written to %s" % (sum(1 for r in rows if "error" not in r),
                                          len(rows), OUT_DIR))
    print("receipt: %s" % RECEIPT)


if __name__ == "__main__":
    main()
