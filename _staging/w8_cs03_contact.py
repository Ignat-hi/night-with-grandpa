"""W8 JOB 1 -- contact sheet: is the antagonist visible in each CS_03_Dawn cine frame?

WHY A CONTACT SHEET AND NOT 28 SEPARATE READS
=============================================
The brief asks for an honest per-frame count and for the frames to be LOOKED at, not merely
measured. Reading 28 full 1280x720 frames is both expensive and, at that size, hard to judge --
the figure is a sliver. So this projects the antagonist's MEASURED position into screen space
using the camera transform each frame actually reported, crops a box around it, and tiles every
crop into ONE labelled sheet. One look at the sheet answers "is he in the frame" for every frame
at once, and each crop is large enough to judge.

THE PROJECTION IS NOT A GUESS
=============================
Both numbers come from the receipt: the camera's reported location and rotation, and the
threat's reported location. The horizontal half-FOV is 37.5 deg, read off `cine_fov` in the
same receipt, and the vertical half follows from the render aspect. So the crop lands where the
engine put him, which is what makes the sheet evidence rather than a pretty montage.

    x = W/2 + (tan(yaw_err)/tan(h_half)) * W/2
    y = H/2 - (tan(pitch_err)/tan(v_half)) * H/2

A crop still cannot tell "occluded" from "dark", so every crop is ALSO reported with its own
brightness statistics and the sheet is read by eye. Where the two disagree, the eye wins: the
instrument is here to make the frames legible, not to replace looking at them.

Writes _staging/w8_cs03_contact_sheet.png and _staging/w8_cs03_presence2.json
"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw

HERE = r"E:\GNight"
AX = os.path.join(HERE, "_staging", "w8_cs03_offaxis.json")
SHEET = os.path.join(HERE, "_staging", "w8_cs03_contact_sheet.png")
OUT = os.path.join(HERE, "_staging", "w8_cs03_presence2.json")

# Crop box around the projected point, in source pixels. 260x300 keeps a 2 m figure legible
# while still cropping away most of the room.
CW, CH = 260, 300

# What a human saw in the four frames opened full-size this session.
GROUND_TRUTH = {
    0: "present_occluded",       # pale figure above a dark beam
    8: "present_occluded",       # pale figure above the same beam
    17: "present_edge_sliver",    # sliver at the left border
    31: "absent",                 # roof and sky, nothing in it
}

# A subject occupies a tight fraction of its crop. A wall or a sky fills it. The number is a
# coarse guard against calling an empty crop "present"; the eye decides the rest.
SUBJECT_FRACTION_MIN = 0.06


def project(cam_loc, cam_rot, tgt, W, H, h_half_deg):
    hx = tgt[0] - cam_loc[0]
    hy = tgt[1] - cam_loc[1]
    hz = tgt[2] - cam_loc[2]
    horiz = math.hypot(hx, hy)
    bearing = math.degrees(math.atan2(hy, hx))
    err = bearing - cam_rot[1]
    while err > 180.0:
        err -= 360.0
    while err < -180.0:
        err += 360.0
    bearing_pitch = math.degrees(math.atan2(hz, horiz)) if horiz > 1e-6 else 0.0
    perr = bearing_pitch - cam_rot[0]
    h_half = math.radians(h_half_deg)
    v_half = math.atan(math.tan(h_half) / (W / float(H)))
    x = W / 2.0 + (math.tan(math.radians(err)) / math.tan(h_half)) * (W / 2.0)
    y = H / 2.0 - (math.tan(math.radians(perr)) / math.tan(v_half)) * (H / 2.0)
    return x, y, err, perr


def main():
    with open(AX, "r", encoding="utf-8") as fh:
        ax = json.load(fh)

    rows = ax["per_frame"]
    seen, uniq = set(), []
    for r in rows:
        key = (r["n"], r["cam_yaw"], tuple(r["threat_loc"]))
        if key in seen:
            continue
        seen.add(key)
        uniq.append(r)
    uniq.sort(key=lambda r: r["n"])

    W, H = 1280, 720
    h_half = ax["half_fov_h_deg"]

    tiles = []
    for r in uniq:
        im = Image.open(r["shot"]).convert("RGB")
        x, y, err, perr = project(r["cam_loc"], [r["cam_pitch"], r["cam_yaw"], 0.0],
                                  r["threat_loc"], W, H, h_half)
        cx = int(round(x))
        cy = int(round(y))
        x0 = max(0, min(W - CW, cx - CW // 2))
        y0 = max(0, min(H - CH, cy - CH // 2))
        crop = im.crop((x0, y0, x0 + CW, y0 + CH))

        # Mark where the projection landed, so a crop taken from off-frame is visible as such.
        d = ImageDraw.Draw(crop)
        mx, my = cx - x0, cy - y0
        d.line([(mx - 14, my), (mx - 5, my)], fill=(255, 0, 0), width=2)
        d.line([(mx + 5, my), (mx + 14, my)], fill=(255, 0, 0), width=2)
        d.line([(mx, my - 14), (mx, my - 5)], fill=(255, 0, 0), width=2)
        d.line([(mx, my + 5), (mx, my + 14)], fill=(255, 0, 0), width=2)

        g = np.asarray(crop.convert("L"), dtype=np.float32)
        # Contrast energy: a figure against a wall gives a wide spread of values, a flat wall or
        # a flat sky does not. Reported, not used as the verdict.
        contrast = float(g.std())
        tiles.append({"n": r["n"], "t": r["t"], "im": crop,
                      "off_axis_deg": r["off_axis_deg"],
                      "dist_cm": r["dist_cm"],
                      "sx": cx, "sy": cy,
                      "in_frame": 0 <= cx < W and 0 <= cy < H,
                      "contrast": round(contrast, 1),
                      "human": GROUND_TRUTH.get(r["n"])})

    COLS = 7
    PAD = 4
    LABEL = 16
    tw, th = tiles[0]["im"].size
    sheet_w = COLS * (tw + PAD) + PAD
    rows_n = (len(tiles) + COLS - 1) // COLS
    sheet_h = rows_n * (th + PAD + LABEL) + PAD
    sheet = Image.new("RGB", (sheet_w, sheet_h), (16, 16, 16))
    draw = ImageDraw.Draw(sheet)

    out_rows = []
    for i, t in enumerate(tiles):
        cx0 = PAD + (i % COLS) * (tw + PAD)
        cy0 = PAD + (i // COLS) * (th + PAD + LABEL)
        sheet.paste(t["im"], (cx0, cy0))
        draw.text((cx0 + 2, cy0 + th + 2),
                  "n%-2d %5.1fdeg %s" % (t["n"], t["off_axis_deg"],
                                        "" if t["in_frame"] else "OFF"),
                  fill=(230, 230, 230))
        out_rows.append({k: v for k, v in t.items() if k != "im"})

    sheet.save(SHEET)

    agree = sum(1 for t in tiles
                if t["human"] is not None
                and (t["contrast"] > 12.0) == (t["human"] != "absent"))
    checked = sum(1 for t in tiles if t["human"] is not None)
    summary = {
        "unique_states": len(tiles),
        "in_frame_count": sum(1 for t in tiles if t["in_frame"]),
        "ground_truth_frames": sorted(GROUND_TRUTH),
        "contrast_threshold": 12.0,
        "ground_truth_agreement": agree,
        "ground_truth_checked": checked,
        "sheet": SHEET,
        "sheet_size": [sheet_w, sheet_h],
        "per_frame": out_rows,
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    print("contact sheet -> %s (%dx%d)" % (SHEET, sheet_w, sheet_h))
    print("unique cine states: %d, projected in frame: %d"
          % (summary["unique_states"], summary["in_frame_count"]))
    print("ground-truth agreement on contrast: %d/%d" % (agree, checked))
    print("")
    print("  n    t      off_axis  sx    sy    contrast  human")
    for t in tiles:
        print("  %-4d %-6.2f %9.2f %-5d %-5d %9.1f  %s"
              % (t["n"], t["t"], t["off_axis_deg"], t["sx"], t["sy"],
                 t["contrast"], t["human"] or "-"))
    print("")
    print("wrote %s" % OUT)


main()
