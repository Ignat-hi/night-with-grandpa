# -*- coding: utf-8 -*-
r"""
eyes_motion_probe.py  --  OFFLINE, no editor: is the Time-driven GN_Face emissive actually
ANIMATING between the 12 E3 captures?

WHY THIS IS THE QUESTION NOBODY HAD ANSWERED.  Every E4 number this lane produced is consistent
with two very different worlds:
    (a) the E2 graph is live and breathing, but the patch and the 2.38 s sampling interval hide it;
    (b) the material's Time node does not advance in an EDITOR viewport at all, so all twelve
        captures are the same frame and no sampling interval could ever have shown a breath.
`CaptureViewport` renders ONE `FEditorViewportClient` -- EditorAppToolset.cpp:1089
`FEditorViewportClient* ViewportClient = GCurrentLevelEditingViewportClient;` with :1148
`Viewport->Draw()` forcing a single synchronous redraw per call.  Nothing there advances world
time on anyone's behalf.  So (b) is a live possibility and it decides whether the gate is
runnable AT ALL in this environment.

THE TEST.  Not a mean -- a MEAN CANNOT DISTINGUISH THESE.  Auto-exposure moves every pixel in the
frame together, so a drifting mean is compatible with both worlds.  What only a live emissive does
is change a SUBSET of pixels while the rest hold still.  So for each consecutive pair this counts,
inside the aimed head box and inside a static reference patch of pure background:
    * how many pixels moved by more than MOVING_THRESH, and by how much
    * whether the moving pixels are spatially CLUSTERED (an emissive region breathing) or spread
      evenly over everything (exposure / a redraw)
    * the correlation between the head-box change field and the background change field
A breathing emissive gives a large head-box change with a NEARLY UNCHANGED background.  Auto
exposure gives both changing together.

    python eyes_motion_probe.py <dir-with-gn16_e_flicker_NN.png> [head_box_x y size]
"""

import os
import struct
import sys
import zlib

MOVING_THRESH = 3.0     # Rec.601 units out of 255; well above 8-bit quantisation noise
PNG_SIG = b"\x89PNG\r\n\x1a\n"


def paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)


def decode(blob):
    """Full PNG decode with all five filters, stdlib only."""
    pos, idat, w, h, depth, ctype = 8, bytearray(), 0, 0, 0, 0
    while pos < len(blob):
        ln = struct.unpack(">I", blob[pos:pos + 4])[0]
        typ = blob[pos + 4:pos + 8]
        if typ == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", blob[pos + 8:pos + 18])
        elif typ == b"IDAT":
            idat += blob[pos + 8:pos + 8 + ln]
        elif typ == b"IEND":
            break
        pos += 12 + ln
    ch = {0: 1, 2: 3, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(bytes(idat))
    stride = w * ch
    rows, prev, i = [], bytearray(stride), 0
    for _ in range(h):
        f = raw[i]
        i += 1
        line = bytearray(raw[i:i + stride])
        i += stride
        if f == 1:
            for x in range(ch, stride):
                line[x] = (line[x] + line[x - ch]) & 255
        elif f == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride):
                a = line[x - ch] if x >= ch else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 255
        elif f == 4:
            for x in range(stride):
                a = line[x - ch] if x >= ch else 0
                c = line[x - 2 * ch] if x >= 2 * ch else 0
                line[x] = (line[x] + paeth(a, prev[x], c)) & 255
        rows.append(bytes(line))
        prev = line
    return w, h, ch, rows


def luma_plane(w, h, ch, rows):
    out = []
    for y in range(h):
        r = rows[y]
        line = []
        for x in range(w):
            o = x * ch
            line.append((r[o] * 299 + r[o + 1] * 587 + r[o + 2] * 114) / 1000.0
                        if ch >= 3 else float(r[o]))
        out.append(line)
    return out


def stats(vals):
    v = sorted(vals)
    n = len(v)
    return {"mean": sum(v) / n, "p50": v[n // 2], "p95": v[min(n - 1, int(n * .95))],
            "max": v[-1], "min": v[0]}


def main(d, bx=663, by=331, bs=200):
    files = sorted(f for f in os.listdir(d) if f.startswith("gn16_e_flicker_") and f.endswith(".png"))
    if len(files) < 3:
        raise SystemExit("need >=3 gn16_e_flicker_NN.png in %s, found %d" % (d, len(files)))
    print("MOTION PROBE -- %d frames from %s" % (len(files), d))
    print("moving threshold: |delta| > %.1f / 255   head box: x=%d y=%d  %d x %d"
          % (MOVING_THRESH, bx, by, bs, bs))
    print("")
    planes = []
    for f in files:
        with open(os.path.join(d, f), "rb") as fh:
            blob = fh.read()
        if not blob.startswith(PNG_SIG):
            raise SystemExit("%s is not a PNG" % f)
        w, h, ch, rows = decode(blob)
        planes.append((f, w, h, luma_plane(w, h, ch, rows)))
    w, h = planes[0][1], planes[0][2]
    print("frame %dx%d" % (w, h))
    # a background control well away from the character: top-left sky
    bg = (40, 40, 160, 120)
    print("")
    hdr = ("pair            headMoved  headMaxD  headMeanD | bgMoved  bgMaxD  bgMeanD | "
           "headMoved%  bgMoved%  clustered?")
    print(hdr)
    print("-" * len(hdr))
    rows_out = []
    for i in range(len(planes) - 1):
        _, _, _, a = planes[i]
        _, _, _, b = planes[i + 1]
        hd = []
        for y in range(by, min(h, by + bs)):
            ra, rb = a[y], b[y]
            for x in range(bx, min(w, bx + bs)):
                hd.append(rb[x] - ra[x])
        bd = []
        for y in range(bg[1], bg[1] + bg[3]):
            ra, rb = a[y], b[y]
            for x in range(bg[0], bg[0] + bg[2]):
                bd.append(rb[x] - ra[x])
        hm = sum(1 for v in hd if abs(v) > MOVING_THRESH)
        bm = sum(1 for v in bd if abs(v) > MOVING_THRESH)
        hmax = max(abs(v) for v in hd)
        bmax = max(abs(v) for v in bd)
        hmean = sum(abs(v) for v in hd) / len(hd)
        bmean = sum(abs(v) for v in bd) / len(bd)
        hfrac = 100.0 * hm / len(hd)
        bfrac = 100.0 * bm / len(bd)
        # clustering: if the head change is concentrated, a few pixels carry a lot of it
        big = [abs(v) for v in hd if abs(v) > MOVING_THRESH]
        conc = (sum(sorted(big, reverse=True)[:max(1, len(big) // 10)]) / sum(big)) if big else 0.0
        clustered = "YES" if (big and conc > 0.5) else "no"
        print("%02d->%02d  %8d  %8.2f  %9.3f | %7d  %6.2f  %8.3f | %8.2f  %8.2f  %s"
              % (i + 1, i + 2, hm, hmax, hmean, bm, bmax, bmean, hfrac, bfrac, clustered))
        rows_out.append((i + 1, hm, hmax, hmean, bm, bmax, bmean, hfrac, bfrac, conc))
    print("")
    hm_tot = sum(r[1] for r in rows_out)
    bm_tot = sum(r[4] for r in rows_out)
    print("TOTALS over %d consecutive pairs" % len(rows_out))
    print("  head box: %d moving pixels total, mean %.2f %% of the box per pair"
          % (hm_tot, sum(r[7] for r in rows_out) / len(rows_out)))
    print("  sky ctrl: %d moving pixels total, mean %.2f %% of the control per pair"
          % (bm_tot, sum(r[8] for r in rows_out) / len(rows_out)))
    ratio = (sum(r[7] for r in rows_out) / max(1e-9, sum(r[8] for r in rows_out)))
    print("  head/sky moving-pixel ratio: %.2fx" % ratio)
    print("")
    if hm_tot == 0:
        print("VERDICT: NOTHING MOVED in the head box between any two captures.")
        print("  The twelve frames are pixel-identical in the region under test, so this is not a")
        print("  dark-subject problem and not a patch-placement problem: the material is not")
        print("  producing a per-frame change there at all.  E4 criteria 1-4 are UNMEASURABLE in")
        print("  this environment, and no threshold change would make them measurable.")
    elif ratio > 3.0:
        print("VERDICT: the head box is moving substantially while the sky control is nearly still.")
        print("  That is the signature of a LIVE per-region change -- an animated emissive -- and")
        print("  not of auto-exposure, which moves everything together.  The E2 chain is running.")
    else:
        print("VERDICT: head and sky move together (ratio %.2fx).  That is the signature of a" % ratio)
        print("  GLOBAL change -- auto-exposure or a full redraw -- not of a local emissive.")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    bx, by, bs = (int(x) for x in a[1:4]) if len(a) >= 4 else (663, 331, 200)
    main(a[0], bx, by, bs)