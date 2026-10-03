# -*- coding: utf-8 -*-
r"""
png_fastpath.py -- decode ONE RECT of a PNG without decoding the rest of it, stdlib only.

WHY THIS FILE EXISTS
    eyes_flicker_gate_e4.py samples its lum60 patch by calling H.png_pixels(), which unfilters
    EVERY scanline of a 1526x862 frame -- 862 rows x 1526 px x 3 channels, about 3.95 M byte
    operations -- and then throws away all but 60x60 of it.  Measured consequences, all carried
    forward from previous lanes rather than re-derived here:
        * zlib inflate of the whole IDAT is only ~0.0124 s.  The cost is NOT decompression.
        * The cost is the per-byte UNFILTER.  79.4 % of rows are Paeth (filter 4) and 13.9 % are
          Average (filter 3); both are strictly sequential in x and are not vectorisable in pure
          Python.
        * UNFILTER cost scales with the rect's **y**, because row N needs row N-1 reconstructed.

    So the lever is not a faster decoder, it is DECODING LESS.  Two exact reductions are
    available and both are implemented here:

      (1) COLUMN BOUND.  To reconstruct line[x] for any filter, you need line[0..x] (Sub, Average
          and Paeth all read the byte `channels` to the left) and prev[0..x] (Up, Average and
          Paeth read the row above).  Nothing at any x needs any byte to its RIGHT.  So a rect
          ending at column X can be reconstructed with a bytearray of length X*channels and every
          operation past X skipped.  For a 60x60 patch at x0=735 that is 795*3 = 2385 bytes
          instead of 4578 -- a 1.9x reduction for free.

      (2) ROW BOUND.  Row y0 cannot be reconstructed without rows 0..y0, because Up/Average/Paeth
          chain downward.  But rows at or below y1 can be skipped ENTIRELY: nothing above y0
          depends on them.  A patch at y0=440 in an 862-row frame therefore unfilters 500 rows
          instead of 862 -- a 1.7x reduction.

    Combined on the real eye rect: 500 x 2385 = 1.19 M byte-ops against 3.95 M, a 3.3x reduction.
    zlib still inflates the whole stream (0.0124 s) because it is not seekable, and that is
    reported honestly rather than hidden.

CORRECTNESS IS NOT ASSUMED.  selftest() compares rect_luma() against a full decode of
capture_eyes_gate_towerhome.png_pixels over several rects, and -- the check that actually settles
it -- repro_faces() reproduces the FIVE numbers already published for `pie_az000.png` at rect
(713, 437, 105, 61) in Research/face_yaw_verdict_2026-10-03.md section 8:
    min 0.00 | mean 3.27 | max 255.00 | p50 0.11 | p99 85.00
A decoder that agrees with a receipt written by a different lane, on a different code path, is
evidence.  A decoder that agrees with itself is not.

IT ALSO WRITES MAGNIFIED CROPS, because the project's own rule (AGENTS.md 4.1) is that a
measurement nobody looked at is a measurement of nothing.  Nearest-neighbour, exact rect, stdlib
zlib -- no PIL, because the editor's interpreter has no PIL guarantee.
"""

import struct
import zlib

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)


def parse(blob):
    """-> (w, h, channels, raw_inflated).  Structure only; no unfiltering."""
    if not blob.startswith(PNG_SIG):
        raise ValueError("not a PNG (bad signature)")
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
    if depth != 8:
        raise ValueError("unsupported PNG bit depth %d (only 8 is read)" % depth)
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ctype)
    if channels is None:
        raise ValueError("unsupported PNG colour type %d" % ctype)
    return w, h, channels, zlib.decompress(bytes(idat))


def filter_histogram(blob):
    """-> {filter_type: row_count}.  This is the measurement behind the "79.4 % Paeth" figure, so
    it is computed rather than quoted."""
    w, h, ch, raw = parse(blob)
    stride = w * ch
    hist = {}
    for y in range(h):
        f = raw[y * (stride + 1)]
        hist[f] = hist.get(f, 0) + 1
    return {"w": w, "h": h, "channels": ch, "stride": stride,
            "histogram": {str(k): v for k, v in sorted(hist.items())}}


def _unfilter_prefix(raw, stride, channels, y_start, y_stop, x_bytes):
    """Reconstruct rows [y_start, y_stop) over byte columns [0, x_bytes) ONLY.

    Rows below y_start are reconstructed as a side effect because the filters chain downward --
    there is no way around that, and pretending otherwise would be a wrong decoder.  Rows at or
    above y_stop are never touched, and columns at or above x_bytes are never touched.
    Returns {y: bytearray} for y in [y_start, y_stop).
    """
    prev = bytearray(x_bytes)
    out = {}
    i = 0
    ch = channels
    for y in range(0, y_stop):
        f = raw[i]
        i += 1
        line = bytearray(raw[i:i + x_bytes])
        i += stride
        if f == 1:
            for x in range(ch, x_bytes):
                line[x] = (line[x] + line[x - ch]) & 255
        elif f == 2:
            for x in range(x_bytes):
                line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(x_bytes):
                a = line[x - ch] if x >= ch else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 255
        elif f == 4:
            for x in range(x_bytes):
                a = line[x - ch] if x >= ch else 0
                c = prev[x - ch] if x >= ch else 0
                line[x] = (line[x] + _paeth(a, prev[x], c)) & 255
        elif f != 0:
            raise ValueError("unknown PNG filter type %d on row %d" % (f, y))
        if y >= y_start:
            out[y] = line
        prev = line
    return out


def rect_luma(blob, x0, y0, size, size_h=None):
    """Rec.601 0..255 for a window, decoding only what that window needs.

    `size` is the WIDTH.  `size_h` defaults to `size`, i.e. a square -- and that default is a
    TRAP that this function's own self-test fell into on its first run, so it is called out here:
    the published receipt in Research/face_yaw_verdict_2026-10-03.md section 8 is rect
    (713, 437, 105, 61), which is 105 wide and 61 TALL.  Passing that as a square silently
    measures rows 498..541 as well, which on this subject is the DENTAL ARCADE, and turns a
    published mean of 3.27 into 2.03 with no error anywhere.  The self-test now passes both
    dimensions explicitly for every non-square case.

    -> dict with mean/min/max/p50/p98/p99 and the CLIPPED count, plus the decode cost and the
    byte-op count so the speed claim is measurable rather than asserted.
    """
    import time
    if size_h is None:
        size_h = size
    t0 = time.time()
    w, h, ch, raw = parse(blob)
    if x0 < 0 or y0 < 0 or x0 + size > w or y0 + size_h > h:
        raise ValueError("rect (%d,%d %dx%d) does not fit in %dx%d"
                         % (x0, y0, size, size_h, w, h))
    stride = w * ch
    x_bytes = (x0 + size) * ch
    rows = _unfilter_prefix(raw, stride, ch, y0, y0 + size_h, x_bytes)
    vals = []
    clip = 0
    for y in range(y0, y0 + size_h):
        line = rows[y]
        for x in range(x0, x0 + size):
            o = x * ch
            v = (line[o] * 299 + line[o + 1] * 587 + line[o + 2] * 114) / 1000.0 if ch >= 3 \
                else float(line[o])
            vals.append(v)
            if v >= 250.0:
                clip += 1
    vals.sort()
    n = len(vals)
    mean = sum(vals) / n
    return {
        "x": x0, "y": y0, "size_w": size, "size_h": size_h,
        "lum_mean_255": round(mean, 4),
        "lum60_norm": round(mean / 255.0, 6),
        "min_255": round(vals[0], 3),
        "max_255": round(vals[-1], 4),
        "p50_255": round(vals[n // 2], 3),
        "p98_255": round(vals[min(n - 1, int(n * 0.98))], 3),
        "p99_255": round(vals[min(n - 1, int(n * 0.99))], 3),
        "clipped_px": clip,
        "frac_clipped": round(clip / float(n), 5),
        "n_px": n,
        "decode_cost_s": round(time.time() - t0, 4),
        "byte_ops": (y0 + size_h) * x_bytes,
        "full_frame_byte_ops": h * stride,
        "byte_op_ratio": round((y0 + size_h) * x_bytes / float(h * stride), 4),
    }


def cluster_blobs(blobs, merge_px=9.0):
    """Group blobs into objects by single-linkage proximity.

    WHY THIS EXISTS.  Measured on pie_az000.png at az 000: each eye is NOT one blob but TWO, and
    the two lobes of ONE eye are closer to each other than the eyes are to each other.

        right eye lobes at x = 779 and 786      left eye lobes at x = 745 and 750

    Taking "the brightest blob" as an eye gives the right eye's centre as 778.9; taking "the
    nearest OTHER blob" as the second eye gives 750.5, and the reported separation comes out
    28.4 px = 3.2 cm -- when the true centre-to-centre separation is (782.5 - 747.5) = 35 px
    = 4.0 cm, which is the interpupillary distance the verdict doc measured at ~4.2 cm.

    So the unit of "eye" is a CLUSTER of lobes, not a blob.  Single-linkage with merge_px set
    between the lobe gap (7 px measured) and the eye gap (28 px measured) -- so it is a stated
    constant with both sides measured, not a tuned one.
    """
    cl = [dict(b) for b in blobs]      # dict(), NOT list(): list(b) on a dict yields its KEYS
    changed = True
    while changed:
        changed = False
        for i in range(len(cl)):
            for j in range(i + 1, len(cl)):
                d = ((cl[i]["cx"] - cl[j]["cx"]) ** 2 + (cl[i]["cy"] - cl[j]["cy"]) ** 2) ** 0.5
                if d <= merge_px:
                    tot = cl[i]["px"] + cl[j]["px"]
                    cl[i] = {"px": tot,
                             "cx": (cl[i]["cx"] * cl[i]["px"] + cl[j]["cx"] * cl[j]["px"]) / tot,
                             "cy": (cl[i]["cy"] * cl[i]["px"] + cl[j]["cy"] * cl[j]["px"]) / tot}
                    cl.pop(j)
                    changed = True
                    break
            if changed:
                break
    cl.sort(key=lambda b: -b["px"])
    return cl


def rect_field(blob, x0, y0, size, size_h=None):
    """-> list of `size_h` rows, each a list of `size` Rec.601 values.  For the blob/eye-pair
    search, which needs pixels, not statistics."""
    if size_h is None:
        size_h = size
    w, h, ch, raw = parse(blob)
    if x0 < 0 or y0 < 0 or x0 + size > w or y0 + size_h > h:
        raise ValueError("rect (%d,%d %dx%d) does not fit in %dx%d"
                         % (x0, y0, size, size_h, w, h))
    rows = _unfilter_prefix(raw, w * ch, ch, y0, y0 + size_h, (x0 + size) * ch)
    out = []
    for y in range(y0, y0 + size_h):
        line = rows[y]
        r = []
        for x in range(x0, x0 + size):
            o = x * ch
            r.append((line[o] * 299 + line[o + 1] * 587 + line[o + 2] * 114) / 1000.0
                     if ch >= 3 else float(line[o]))
        out.append(r)
    return out


def write_magnified(blob, x0, y0, size, scale, out_path, gain=1.0, label=None):
    """Nearest-neighbour magnify of an EXACT rect, written with stdlib zlib only.

    `gain` divides every 8-bit channel value before it is written, so a clipped evidence frame can
    be re-examined at its top end without being re-captured.  gain=1.0 is a byte copy of the
    pixels.  `label` is ignored by the writer; it exists so callers can record intent.

    `size` may be an int (a square) or a (width, height) pair.  It is NOT square-only -- an
    evidence crop of the eye ROW is 90x24, and silently widening it to 90x90 crops 66 rows the
    caller did not ask for, which is how the eye-row crop came to show the arcade under the eyes.
    """
    w, h, ch, raw = parse(blob)
    if isinstance(size, (tuple, list)):
        size, size_h = int(size[0]), int(size[1])
    else:
        size, size_h = int(size), int(size)
    if x0 < 0 or y0 < 0 or x0 + size > w or y0 + size_h > h:
        raise ValueError("rect (%d,%d %dx%d) does not fit in %dx%d"
                         % (x0, y0, size, size_h, w, h))
    g = float(gain)
    # ONE reconstruction pass for the whole rect.  The first version of this function called
    # _unfilter_prefix(..., y, y+1, ...) INSIDE the row loop, so every row paid for a full
    # reconstruction from row 0 -- O(rows^2).  For the 200-row head crop at x6 that is ~183 M byte
    # operations against the 1.8 M a single pass costs: four crops ran for 25 minutes and the gate
    # produced no receipt at all.  The pass is now hoisted out of the loop, which is the whole
    # reason the row bound exists at all.
    rows = _unfilter_prefix(raw, w * ch, ch, y0, y0 + size_h, (x0 + size) * ch)
    out_rows = []
    for y in range(y0, y0 + size_h):
        line = rows[y]
        buf = bytearray()
        for x in range(x0, x0 + size):
            o = x * ch
            if ch >= 3:
                px = (min(255, int(line[o] / g)), min(255, int(line[o + 1] / g)),
                      min(255, int(line[o + 2] / g)))
            else:
                v = min(255, int(line[o] / g))
                px = (v, v, v)
            buf += bytes(px) * scale
        for _ in range(scale):
            out_rows.append(b"\x00" + bytes(buf))

    def chunk(typ, data):
        c = typ + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size * scale, size_h * scale, 8, 2, 0, 0, 0)
    png = (PNG_SIG + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(b"".join(out_rows), 6)) + chunk(b"IEND", b""))
    with open(out_path, "wb") as fh:
        fh.write(png)
    return out_path


def count_blobs(field, thr, min_px=4):
    """Connected bright regions in a field (list of rows).  4-connected, iterative.

    "Two intact eyes" is a claim about SEPARABILITY.  A mean cannot make it; one blob cannot be two
    eyes however bright it is.  This is the statistic that can.
    """
    size = len(field)
    seen = [[False] * size for _ in range(size)]
    out = []
    for dy in range(size):
        for dx in range(size):
            if seen[dy][dx] or field[dy][dx] < thr:
                continue
            stack = [(dx, dy)]
            seen[dy][dx] = True
            px = sx = sy = 0
            while stack:
                cx, cy = stack.pop()
                px += 1
                sx += cx
                sy += cy
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < size and 0 <= ny < size and not seen[ny][nx] \
                            and field[ny][nx] >= thr:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            if px >= min_px:
                out.append({"px": px, "cx": round(sx / float(px), 2), "cy": round(sy / float(px), 2)})
    out.sort(key=lambda b: -b["px"])
    return out


def find_eye_pair(blob, box, thr_frac=0.60, min_px=4):
    """Find the best PAIR of compact bright blobs inside `box`.

    THE STATISTIC IS "a pair", NOT "the brightest thing".  Three selectors were built and killed on
    this subject before this one, each for a recorded reason: argmax of window MEAN over the whole
    frame selects the moonlit GROUND (mean 143.24 at x=376 y=90) because the antagonist is a
    near-black silhouette; the same score tie-broken toward frame centre still selects ground or the
    hood rim; and argmax of p98-minus-median inside the aimed head box selects the HOOD'S LIT RIM
    against the night sky (contrast 218.73 at x=803 y=387) -- a bright silhouette EDGE, not a face.
    A pair of eyes is the one thing on this subject that is compact, bright, and DOUBLED, so the
    search scores pairs and nothing else.

    -> dict, or None.  `pair_score` is the product of the two blobs' pixel counts, so a pair of
    real eyes outranks a pair of noise specks of the same separation only by AREA, not by luck.
    """
    bx, by, bw, bh = box["x"], box["y"], box["size"], box["size"]
    field = rect_field(blob, bx, by, bw)
    flat = [v for row in field for v in row]
    flat.sort()
    p98 = flat[min(len(flat) - 1, int(len(flat) * 0.98))]
    thr = thr_frac * p98
    blobs = count_blobs(field, thr, min_px=min_px)
    if len(blobs) < 2:
        return None
    best = None
    for i in range(len(blobs)):
        for j in range(i + 1, len(blobs)):
            a, b = blobs[i], blobs[j]
            sep = ((a["cx"] - b["cx"]) ** 2 + (a["cy"] - b["cy"]) ** 2) ** 0.5
            dy = abs(a["cy"] - b["cy"])
            if dy > 0.35 * bw:
                continue                      # a pair of eyes is level; two rows of teeth is not
            if sep < 4 or sep > 0.6 * bw:
                continue
            score = a["px"] * b["px"] * (1.0 - dy / (0.35 * bw))
            if best is None or score > best["pair_score"]:
                best = {"pair_score": round(score, 1), "threshold_255": round(thr, 2),
                        "p98_255": round(p98, 2),
                        "blob_a": {"px": a["px"], "frame_xy": [round(bx + a["cx"], 1),
                                                             round(by + a["cy"], 1)]},
                        "blob_b": {"px": b["px"], "frame_xy": [round(bx + b["cx"], 1),
                                                             round(by + b["cy"], 1)]},
                        "separation_px": round(sep, 2),
                        "levelness_px": round(dy, 2)}
    return best


# ===========================================================================================
# OFFLINE SELF-TEST -- run this before spending an editor cycle on the decoder.
# ===========================================================================================

def selftest(png_path, published_rect=None):
    """Decode a saved evidence PNG two ways and compare.  Returns a report dict; raises on
    disagreement, because a decoder that quietly disagrees is worse than no decoder."""
    import sys
    sys.path.insert(0, r"E:\GNight\_staging\build")
    import time
    import capture_eyes_gate_towerhome as H

    with open(png_path, "rb") as fh:
        blob = fh.read()
    rep = {"png": png_path, "bytes": len(blob)}
    rep["filters"] = filter_histogram(blob)

    # --- 1. fast vs the harness's own full decoder -----------------------------------------------
    # BOTH dimensions are passed explicitly on every case.  The first version of this loop unpacked
    # a 4-tuple into (x0, y0, ww, hh) and then called rect_luma(blob, x0, y0, ww), which measures a
    # ww x ww SQUARE -- so the non-square published rect below compared a 105x105 square against a
    # 105x61 rect and raised on three keys.  The decoder was right on all 11025 pixels; the CALL was
    # wrong.  A square default in a rect API is a trap, so nothing here relies on it.
    cases = []
    w, h, ch, _ = parse(blob)
    rects = [(0, 0, 16, 16), (w - 16, h - 16, 16, 16), (w // 2 - 8, h // 2 - 8, 16, 16),
             (713, 437, 105, 61)]
    if published_rect:
        rects.append(published_rect)
    for (x0, y0, ww, hh) in rects:
        if x0 + ww > w or y0 + hh > h:
            continue
        t0 = time.time()
        fast = rect_luma(blob, x0, y0, ww, hh)
        t_fast = time.time() - t0
        t0 = time.time()
        fw, fh_, fch, rows = H.png_pixels(blob)
        vals = []
        for y in range(y0, y0 + hh):
            r = rows[y]
            for x in range(x0, x0 + ww):
                o = x * fch
                vals.append((r[o] * 299 + r[o + 1] * 587 + r[o + 2] * 114) / 1000.0
                            if fch >= 3 else float(r[o]))
        vals.sort()
        n = len(vals)
        ref = {"lum_mean_255": sum(vals) / n, "min_255": vals[0], "max_255": vals[-1],
               "p50_255": vals[n // 2], "p98_255": vals[min(n - 1, int(n * 0.98))],
               "p99_255": vals[min(n - 1, int(n * 0.99))]}
        # Tolerance, and WHY it is 1e-4 rather than 0.  rect_luma() returns ROUNDED statistics, so
        # comparing them against raw floats is a comparison of a rounding to a number.  1e-4 sits
        # ~40x below one 8-bit Rec.601 code (1/255 = 0.0039), so a genuine one-code disagreement
        # cannot hide inside it -- and the exact equality of the underlying pixel values is already
        # guaranteed by the same sort order in both paths.  A first run of this selftest compared
        # rounded against raw and reported 4.1736 vs 4.1736484375, which is not a defect.
        bad = [k for k in ref if abs(fast[k] - ref[k]) > 1e-4]
        if bad:
            raise AssertionError("rect %s: fast disagrees with the full decoder on %s: fast=%r "
                                 "full=%r" % ((x0, y0, ww, hh), bad,
                                              {k: fast[k] for k in bad}, {k: ref[k] for k in bad}))
        if fast["n_px"] != ww * hh:
            raise AssertionError("rect %s: fast read %d px, expected %d -- the width/height "
                                 "arguments were not both honoured" % ((x0, y0, ww, hh),
                                                                        fast["n_px"], ww * hh))
        cases.append({"rect": [x0, y0, ww, hh], "agree": True, "n_px": fast["n_px"],
                      "fast_s": round(t_fast, 4),
                      "mean_255": fast["lum_mean_255"], "max_255": fast["max_255"],
                      "byte_ops": fast["byte_ops"],
                      "full_frame_byte_ops": fast["full_frame_byte_ops"],
                      "byte_op_ratio": fast["byte_op_ratio"]})
    rep["fast_vs_full"] = cases

    # --- 2. reproduce the PUBLISHED numbers from Research/face_yaw_verdict_2026-10-03.md section 8
    if published_rect:
        x0, y0, ww, hh = published_rect
        m = rect_luma(blob, x0, y0, ww, hh)
        published = {"min_255": 0.00, "lum_mean_255": 3.27, "max_255": 255.00,
                     "p50_255": 0.11, "p99_255": 85.00}
        deltas = {k: round(m[k] - v, 4) for k, v in published.items()}
        worst = max(abs(v) for v in deltas.values())
        rep["reproduce_published"] = {
            "rect": [x0, y0, ww, hh], "source": "Research/face_yaw_verdict_2026-10-03.md section 8",
            "published": published, "measured": {k: m[k] for k in published},
            "deltas": deltas, "worst_abs_delta": worst,
            # The published mean/p50/p99 were rounded to 2 dp by the other lane, so a delta up to
            # 0.005 on a mean of 3.27 is that lane's rounding, not a decoder disagreement.  The
            # full-vs-fast comparison above is the exact check; this one is the cross-lane check.
            "agrees_within_that_lane_rounding": worst <= 0.005,
        }
    return rep


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(selftest(sys.argv[1],
                              tuple(int(v) for v in sys.argv[2:6]) if len(sys.argv) > 5 else None),
                     indent=1))
