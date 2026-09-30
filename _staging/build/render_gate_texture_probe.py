# -*- coding: utf-8 -*-
"""
render_gate_texture_probe.py -- turn "it looks like a flat fill" into a number.

WHY
---
The eyes gate can say "the floor albedo is a flat, untextured field while the wall
behind it shows a tiled texture", but this project does not accept a visual impression
as a measurement.  So the same PNG that was looked at is measured here, offline, with
no engine involved.

THE METRIC
----------
High-frequency energy: the mean absolute difference between horizontally adjacent
pixels, |I(x+1,y) - I(x,y)|, averaged over a rectangle.

  - a flat untextured fill has NO high-frequency content: the value sits at the
    quantisation floor (~0.0-0.5 levels), because a smooth gradient contributes almost
    nothing to a first difference;
  - a tiled concrete texture has aggregate, pores and stains: typically 3-20 levels.

This is deliberately insensitive to smooth shading gradients, which is the whole point:
it separates TEXTURE from LIGHTING.  A surface can be brightly or dimly lit and still
score ~0 if it is a flat colour.

Regions are given explicitly in pixel coordinates and were chosen by looking at the
image, avoiding the world-axis lines that survive every show flag.
"""

import base64
import os
import struct
import sys
import zlib

SHOTS = r"E:\GNight\Saved\shots"


def decode_png(path):
    raw = open(path, "rb").read()
    pos, idat, w, h, bd, ct = 8, b"", 0, 0, 0, 0
    while pos + 8 <= len(raw):
        ln = struct.unpack(">I", raw[pos:pos + 4])[0]
        typ = raw[pos + 4:pos + 8]
        data = raw[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            w, h, bd, ct = struct.unpack(">IIBB", data[:10])
        elif typ == b"IDAT":
            idat += data
        elif typ == b"IEND":
            break
        pos += 12 + ln
    ch = 3 if ct == 2 else 4
    dec = zlib.decompress(idat)
    stride = w * ch
    bpp = ch
    prev = bytearray(stride)
    rows = []
    p = 0
    for y in range(h):
        f = dec[p]
        p += 1
        line = bytearray(dec[p:p + stride])
        p += stride
        if f == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        rows.append(line)
        prev = line
    return w, h, ch, rows


def region_stats(w, ch, rows, x0, y0, x1, y1, label):
    tot = 0.0
    n = 0
    vals = []
    for y in range(y0, min(y1, len(rows))):
        line = rows[y]
        for x in range(x0, min(x1, w - 1)):
            o = x * ch
            o2 = (x + 1) * ch
            l0 = (line[o] * 299 + line[o + 1] * 587 + line[o + 2] * 114) // 1000
            l1 = (line[o2] * 299 + line[o2 + 1] * 587 + line[o2 + 2] * 114) // 1000
            tot += abs(l1 - l0)
            vals.append(l0)
            n += 1
    if not n:
        return None
    mu = sum(vals) / float(n)
    sd = (sum((v - mu) ** 2 for v in vals) / float(n)) ** 0.5
    return {"label": label, "px": n, "mean": round(mu, 2), "sd": round(sd, 2),
            "hf": round(tot / float(n), 3)}


def verdict(hf):
    if hf < 1.0:
        return "FLAT FILL (no texture)"
    if hf < 3.0:
        return "very weak / borderline"
    if hf < 8.0:
        return "TEXTURED"
    return "strongly textured / noisy"


# Regions for the floor+wall control pose, i.e. the identical camera transform the
# rg1..rg6 run used, so a capture made in the same pose is measured with the SAME
# rectangles and the numbers are directly comparable to the published before values.
CONTROL_REGIONS = [
    ("FLOOR  unlit albedo, M_Concrete002_Ground", 760, 460, 1300, 800),
    ("WALL   unlit albedo, M_Concrete002  (CONTROL)", 200, 70, 620, 200),
]


def run_jobs(jobs):
    for fn, regions in jobs:
        p = os.path.join(SHOTS, fn)
        try:
            w, h, ch, rows = decode_png(p)
        except Exception as exc:                          # noqa: BLE001
            print("%-28s DECODE FAILED: %s" % (fn, exc))
            continue
        print("%s   (%dx%d)" % (fn, w, h))
        for (lbl, x0, y0, x1, y1) in regions:
            s = region_stats(w, ch, rows, x0, y0, x1, y1, lbl)
            if not s:
                print("   %-42s  <empty region>" % lbl)
                continue
            print("   %-42s mean=%6.2f  sd=%6.2f  HF=%6.3f  -> %s"
                  % (s["label"], s["mean"], s["sd"], s["hf"], verdict(s["hf"])))
        print("")


def main():
    print("=" * 78)
    print("TEXTURE PROBE -- high-frequency energy, offline, on the decoded PNGs")
    print("=" * 78)
    print("HF = mean |I(x+1,y) - I(x,y)| over the region, 0-255 levels.")
    print("A flat colour scores at the quantisation floor; texture scores 3-20.")
    print("")

    if len(sys.argv) > 1:
        # CLI mode: measure the named PNGs at the control-pose rectangles, so a new
        # capture can be compared against the published rg* numbers without editing
        # this file's job table.
        print("CLI MODE -- control-pose regions: %s\n"
              % ", ".join(r[0] for r in CONTROL_REGIONS))
        run_jobs([(os.path.basename(a), CONTROL_REGIONS) for a in sys.argv[1:]])
        return 0

    jobs = [
        ("rg5_unlit_floor_wall.png", [
            ("FLOOR  unlit albedo, M_Concrete002_Ground", 760, 460, 1300, 800),
            ("WALL   unlit albedo, M_Concrete002", 200, 70, 620, 200),
        ]),
        ("rg4_unlit_floor_close.png", [
            ("FLOOR  unlit albedo, close", 500, 400, 1200, 800),
        ]),
        ("rg6_unlit_drum.png", [
            ("DRUM core, unlit albedo, M_MetalPlates006", 700, 270, 830, 470),
            ("DRUM mid-band, unlit albedo", 690, 330, 840, 420),
            ("FLOOR  unlit albedo, behind drum", 1000, 600, 1400, 800),
        ]),
        ("rg2_lit_floor_wall.png", [
            ("FLOOR  LIT (level lights)", 760, 460, 1300, 800),
            ("WALL   LIT (level lights)", 200, 70, 620, 200),
        ]),
        ("rg3_lit_drum.png", [
            ("DRUM core, LIT (level lights)", 700, 270, 830, 470),
        ]),
    ]
    run_jobs(jobs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
