# v44 eye rebuild.
# Base: antag_face_4k.png (the ONLY face texture on disk; the three face PNGs are
# byte-identical, so the v3 mouth paint never persisted -- see report).
# Writes NEW files only.
#
# Fixes:
#  1) flat 255,255,255 rectangles -> painted almond eyes (sclera, iris, pupil,
#     lid line, socket shadow) with SHARP canthi.
#  2) aperture bboxes land on the specified targets AFTER the 2.06 deg tilt,
#     so the interpupillary tilt is preserved by construction.
#  3) eye mask rebuilt from the SAME almond polygon, 1024^2, 8-bit.
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC_FACE = "E:/GNight/Art/WIP/antag_face_4k.png"
OUT_FACE = "E:/GNight/Art/WIP/antag_face_4k_v45eyes.png"
OUT_MASK = "E:/GNight/Art/WIP/antag_eye_mask_1024_v45.png"
OLD_MASK = "E:/GNight/Art/WIP/antag_eye_mask_4k.png"

W = H = 4320
S = W / 1080.0
random.seed(90210)

# ---------------------------------------------------------------- geometry ---
# targets given in the brief, at 4320
TGT = {
    "R": dict(x0=1278, x1=1677, y0=2171, y1=2303),
    "L": dict(x0=2275, x1=2678, y0=2204, y1=2342),
}
TILT_DEG = 2.06           # interpupillary axis, L lower than R
UPPER_FRAC = 0.585        # upper lid rises more than lower lid drops

def solve_aperture(tw, th, deg):
    """half-width a and total half-height h such that the ROTATED almond's
    axis-aligned bbox is exactly tw x th at the given tilt.

    The almond's extreme points are the two canthi (+-a, 0) and the two lid
    apexes (0, -b_up) / (0, +b_dn).  Under rotation by t about the centre:
        x-extent = 2a*cos(t)        (canthus wins, since a > b)
        y-extent = (b_up+b_dn)*cos(t)
    so both extents simply scale by cos(t).  (A centred-radial assumption here
    is what produced the 396x119 miss on the first attempt.)"""
    c = math.cos(math.radians(deg))
    return tw / (2.0 * c), th / c

def almond(cx, cy, a, b_up, b_dn, deg, n=192):
    """Almond = upper quad-Bezier lid + lower quad-Bezier lid meeting at sharp
    canthi. Control points at 2x the apex offset give apex exactly at t=0.5 and
    a steep, non-tangential tangent at each canthus (that is the 'sharp')."""
    t0 = math.radians(deg)
    ct, st = math.cos(t0), math.sin(t0)
    pts = []
    for i in range(n + 1):                       # upper lid, L -> R
        t = i / n
        m = 1.0 - t
        x = m * m * (-a) + 2 * m * t * 0.0 + t * t * (a)
        y = 2 * m * t * (-2.0 * b_up)
        pts.append((x, y))
    for i in range(1, n):                        # lower lid, R -> L
        t = i / n
        m = 1.0 - t
        x = m * m * (a) + 2 * m * t * 0.0 + t * t * (-a)
        y = 2 * m * t * (2.0 * b_dn)
        pts.append((x, y))
    out = []
    for (x, y) in pts:
        out.append((cx + x * ct - y * st, cy + x * st + y * ct))
    return out

EYES = {}
for k, g in TGT.items():
    tw = g["x1"] - g["x0"] + 1
    th = g["y1"] - g["y0"] + 1
    a, h = solve_aperture(tw, th, TILT_DEG)
    b_up = h * UPPER_FRAC
    b_dn = h * (1.0 - UPPER_FRAC)
    cx = (g["x0"] + g["x1"]) / 2.0
    # The almond is asymmetric (b_up != b_dn), so its axis-aligned bbox centre
    # is NOT the rotation centre: rotating lifts the bbox centre by
    # cos(t)*(b_up-b_dn)/2.  Compensate, or the aperture lands high.
    cy = (g["y0"] + g["y1"]) / 2.0 + math.cos(math.radians(TILT_DEG)) * (b_up - b_dn) / 2.0
    poly = almond(cx, cy, a, b_up, b_dn, TILT_DEG)
    EYES[k] = dict(cx=cx, cy=cy, a=a, b_up=b_up, b_dn=b_dn, poly=poly,
                   twh=(tw, th), bboxesrc=(g["x0"], g["x1"], g["y0"], g["y1"]))
    px = [p[0] for p in poly]; py = [p[1] for p in poly]
    print(f"[{k}] target {tw}x{th}  solved a={a:.2f} h={h:.2f} "
          f"(b_up {b_up:.2f} b_dn {b_dn:.2f})  canthus slope {math.degrees(math.atan2(2*b_up, a)):.1f}deg")
    print(f"     poly bbox x {min(px):.1f}-{max(px):.1f} (w {max(px)-min(px):.1f})  "
          f"y {min(py):.1f}-{max(py):.1f} (h {max(py)-min(py):.1f})")

# ---------------------------------------------------------------- load -------
img = Image.open(SRC_FACE).convert("RGB")
base = np.asarray(img).astype(np.float32)

# locate the old flat-white rects so we can erase exactly them
old_white = np.all(base >= 250, axis=2)
cols = old_white.sum(axis=0)
def runs(v, thr, minw):
    out = []; inr = False; s = 0
    for i, x in enumerate(v):
        if x > thr and not inr: inr = True; s = i
        elif x <= thr and inr:
            inr = False
            if i - 1 - s >= minw: out.append((s, i - 1))
    if inr and len(v) - 1 - s >= minw:      # a run reaching the last column, flushed
        out.append((s, len(v) - 1))
    return out
old_rects = runs(cols, 50, 100)
print("old white col runs:", old_rects)

# ------------------------------------------------------------- erase/inpaint --
# 1) blurred skin field  2) erase mask = dilated(old white) U dilated(new aperture)
blur = np.asarray(img.filter(ImageFilter.GaussianBlur(46))).astype(np.float32)

er = Image.new("L", (W, H), 0)
ed = ImageDraw.Draw(er)
for (x0, x1) in old_rects:
    ed.rectangle([x0 - 34, 2000, x1 + 34, 2420], fill=255)
for k, e in EYES.items():
    ed.polygon([(p[0], p[1]) for p in e["poly"]], fill=255)
er = er.filter(ImageFilter.GaussianBlur(26))
er_arr = np.asarray(er).astype(np.float32) / 255.0

# socket shadow: darken the whole neighbourhood, strongest just outside the
# aperture and toward the upper lid / outer canthus
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
sock = np.ones((H, W), np.float32)
for k, e in EYES.items():
    dx = (xx - e["cx"]) / (e["a"] * 1.55)
    dy = (yy - e["cy"]) / ((e["b_up"] + e["b_dn"]) * 2.35)
    r = np.sqrt(dx * dx + dy * dy)
    occ = 1.0 - 0.62 * np.clip(1.0 - (r - 0.42) / 0.72, 0.0, 1.0) ** 1.5
    # extra occlusion hugging the upper lid
    occ *= 1.0 - 0.30 * np.clip((-(yy - e["cy"]) / (e["b_up"] * 1.5) - 0.15), 0.0, 1.0)
    sock *= occ
sock = np.clip(sock, 0.0, 1.0)

skin = blur * sock[..., None]
out = base * (1.0 - er_arr[..., None]) + skin * er_arr[..., None]
canvas = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")

# ------------------------------------------------------------- paint the eyes -
def radial_map(layer_size, e, feather):
    """normalised elliptical radius + local frame, for one eye."""
    lx = np.arange(layer_size[0], dtype=np.float32)
    ly = np.arange(layer_size[1], dtype=np.float32)
    Y, X = np.meshgrid(ly, lx, indexing="ij")
    t = math.radians(TILT_DEG)
    ct, st = math.cos(t), math.sin(t)
    px = X - e["cx"]; py = Y - e["cy"]
    u = px * ct + py * st          # along eye axis
    v = -px * st + py * ct         # across eye axis (up positive)
    return u, v

for k, e in EYES.items():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    poly = [(p[0], p[1]) for p in e["poly"]]

    # ---- socket shadow just outside the almond (soft, on the skin) ----
    sh = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(sh)
    sd.polygon(poly, fill=255)
    sh = sh.filter(ImageFilter.GaussianBlur(46))
    sh = sh.point(lambda p: 255 - p)          # ring outside
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    ring = Image.new("RGBA", (W, H), (26, 13, 11, 0))
    ring.putalpha(sh.point(lambda p: int(p * 0.62)))
    lay = Image.alpha_composite(lay, ring)
    d = ImageDraw.Draw(lay)

    # ---- sclera: pale, warm, vertical gradient ----
    scl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sdr = ImageDraw.Draw(scl)
    top = e["cy"] - e["b_up"] * 1.15
    bot = e["cy"] + e["b_dn"] * 1.15
    steps = int(bot - top) + 2
    for i in range(steps):
        t = i / max(1, steps - 1)
        r = int(214 - 58 * t)
        g = int(198 - 62 * t)
        b = int(186 - 66 * t)
        sdr.line([(e["cx"] - e["a"] * 1.3, top + i), (e["cx"] + e["a"] * 1.3, top + i)],
                 fill=(r, g, b, 255))
    # corner falloff so the sclera dies into the socket
    cf = Image.new("L", (W, H), 0)
    cfd = ImageDraw.Draw(cf)
    cfd.polygon(poly, fill=255)
    cf = cf.filter(ImageFilter.GaussianBlur(30))
    scl.putalpha(cf)
    lay = Image.alpha_composite(lay, scl)

    # ---- veins ----
    vn = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vn)
    for i in range(26):
        side = random.choice((-1, 1))
        t0 = random.uniform(0.18, 0.82)
        x0 = e["cx"] + side * e["a"] * t0
        y0 = e["cy"] + random.uniform(-e["b_up"] * 0.75, e["b_dn"] * 0.75)
        ang = random.uniform(0, math.tau)
        ln = random.uniform(18, 62)
        x1 = x0 + math.cos(ang) * ln
        y1 = y0 + math.sin(ang) * ln * 0.55
        xm = (x0 + x1) / 2 + random.uniform(-14, 14)
        ym = (y0 + y1) / 2 + random.uniform(-10, 10)
        col = (128, 74, 66, random.randint(40, 92))
        vd.line([(x0, y0), (xm, ym), (x1, y1)], fill=col,
                width=random.choice((2, 2, 3)), joint="curve")
    vn = vn.filter(ImageFilter.GaussianBlur(1.6))
    vmask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vmask).polygon(poly, fill=255)
    vmask = vmask.filter(ImageFilter.GaussianBlur(14))
    vn.putalpha(Image.composite(vn.getchannel("A"),
                                Image.new("L", (W, H), 0), vmask.point(lambda p: p)))
    lay = Image.alpha_composite(lay, vn)

    # ---- iris + pupil, built in a small local tile for speed ----
    ir_r = min(e["b_up"], e["b_dn"]) * 1.30
    pad = int(ir_r * 2.6)
    tx0 = int(e["cx"] - pad); ty0 = int(e["cy"] - pad)
    ts = pad * 2
    tile = Image.new("RGBA", (ts, ts), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    icx = icy = ts / 2.0
    # iris: desaturated, dark.  NOT bright -- the emissive mask does the glowing,
    # so albedo stays low and the glow keeps an iris/pupil silhouette.
    for i in range(70):
        t = i / 69.0
        rr = ir_r * (1.0 - t)
        col = (int(30 + 44 * t), int(34 + 40 * t), int(38 + 34 * t), 255)
        td.ellipse([icx - rr, icy - rr, icx + rr, icy + rr], fill=col)
    # radial fibres
    for i in range(150):
        ang = random.uniform(0, math.tau)
        r0 = ir_r * random.uniform(0.30, 0.42)
        r1 = ir_r * random.uniform(0.86, 1.0)
        x0 = icx + math.cos(ang) * r0; y0 = icy + math.sin(ang) * r0
        x1 = icx + math.cos(ang) * r1; y1 = icy + math.sin(ang) * r1
        v = random.randint(-16, 22)
        td.line([(x0, y0), (x1, y1)], fill=(52 + v, 55 + v, 58 + v, 120), width=2)
    # collarette
    td.ellipse([icx - ir_r * 0.44, icy - ir_r * 0.44, icx + ir_r * 0.44, icy + ir_r * 0.44],
               outline=(74, 76, 76, 150), width=4)
    # limbal ring (dark outer edge) -> makes the iris sit IN the socket
    td.ellipse([icx - ir_r, icy - ir_r, icx + ir_r, icy + ir_r],
               outline=(14, 15, 17, 235), width=max(3, int(ir_r * 0.13)))
    # pupil: near-black void, slightly irregular
    pr = ir_r * 0.40
    for i in range(26):
        t = i / 25.0
        rr = pr * (1.0 - t)
        wob = 1.0 + 0.10 * math.sin(t * 5.0 + 1.1)
        td.ellipse([icx - rr * wob, icy - rr / wob, icx + rr * wob, icy + rr / wob],
                   fill=(7, 6, 8, 255))
    tile = tile.filter(ImageFilter.GaussianBlur(2.2))
    lay.alpha_composite(tile, (tx0, ty0))

    # ---- clip iris/pupil to the aperture (so lids cut the eyeball) ----
    apm = Image.new("L", (W, H), 0)
    ImageDraw.Draw(apm).polygon(poly, fill=255)
    lay.putalpha(Image.composite(lay.getchannel("A"),
                                 Image.new("L", (W, H), 0), apm))
    d = ImageDraw.Draw(lay)

    # ---- wet specular on the lower lid margin (meniscus) ----
    sp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    spd = ImageDraw.Draw(sp)
    spd.ellipse([e["cx"] - e["a"] * 0.80, e["cy"] + e["b_dn"] * 0.10,
                 e["cx"] - e["a"] * 0.10, e["cy"] + e["b_dn"] * 0.86],
                fill=(238, 232, 226, 120))
    sp = sp.filter(ImageFilter.GaussianBlur(11))
    lay = Image.alpha_composite(lay, sp)
    d = ImageDraw.Draw(lay)

    # ---- lid lines: dark, sharp, tapering to nothing at the canthi ----
    lid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lid)
    n = 200
    for i in range(n):
        t = i / (n - 1.0)
        m = 1.0 - t
        ux = m * m * (-e["a"]) + t * t * (e["a"])
        uy = 2 * m * t * (-2.0 * e["b_up"])
        tap = math.sin(math.pi * t) ** 0.55          # 0 at canthi, 1 mid
        wdt = max(1, int(round(1 + 12 * tap)))
        x = e["cx"] + ux * math.cos(math.radians(TILT_DEG)) - uy * math.sin(math.radians(TILT_DEG))
        y = e["cy"] + ux * math.sin(math.radians(TILT_DEG)) + uy * math.cos(math.radians(TILT_DEG))
        ld.ellipse([x - wdt, y - wdt, x + wdt, y + wdt],
                   fill=(24, 12, 11, int(215 * tap) + 20))
    for i in range(n):
        t = i / (n - 1.0)
        m = 1.0 - t
        ux = m * m * (e["a"]) + t * t * (-e["a"])
        uy = 2 * m * t * (2.0 * e["b_dn"])
        tap = math.sin(math.pi * t) ** 0.75
        wdt = max(1, int(round(1 + 5 * tap)))
        x = e["cx"] + ux * math.cos(math.radians(TILT_DEG)) - uy * math.sin(math.radians(TILT_DEG))
        y = e["cy"] + ux * math.sin(math.radians(TILT_DEG)) + uy * math.cos(math.radians(TILT_DEG))
        ld.ellipse([x - wdt, y - wdt, x + wdt, y + wdt],
                   fill=(38, 22, 20, int(130 * tap) + 16))
    lid = lid.filter(ImageFilter.GaussianBlur(1.5))
    lay = Image.alpha_composite(lay, lid)

    # ---- crisp canthi: single dark flicks at the two points ----
    cn = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cnd = ImageDraw.Draw(cn)
    t = math.radians(TILT_DEG)
    for sgn in (-1, 1):
        cxp = e["cx"] + sgn * e["a"] * math.cos(t)
        cyp = e["cy"] + sgn * e["a"] * math.sin(t)
        cnd.ellipse([cxp - 7, cyp - 6, cxp + 7, cyp + 6], fill=(16, 8, 8, 235))
    cn = cn.filter(ImageFilter.GaussianBlur(2.4))
    lay = Image.alpha_composite(lay, cn)

    canvas = Image.alpha_composite(canvas.convert("RGBA"), lay).convert("RGB")

canvas.save(OUT_FACE, "PNG")
print("wrote", OUT_FACE)

# --------------------------------------------------------------- the mask ----
# Built from the SAME almond polygon -> silhouette and aperture can never drift.
# Since 2026-12-06 the lid curves below evaluate that polygon's exact Bezier; the
# earlier sqrt-warp was a different curve, which is why the two could drift.
#
# PROFILE: measured as DEPTH INTO THE APERTURE (distance to the nearest lid,
# normalised), NOT as a centred radius.  A centred ramp goes to zero at the
# canthi and turns the almond back into the plain ellipse this rebuild exists
# to kill.  Depth-based profiling keeps the canthi sharp by construction.
#   solid to 55% of the minor radius, smooth falloff to 0 at the lid margin,
#   multiplied by a socket-occlusion term.
minor = np.full((H, W), 9.0, np.float32)
occ = np.ones((H, W), np.float32)
apm = np.zeros((H, W), np.float32)
for k, e in EYES.items():
    t = math.radians(TILT_DEG)
    ct, st = math.cos(t), math.sin(t)
    px = xx - e["cx"]; py = yy - e["cy"]
    u = (px * ct + py * st) / e["a"]          # -1..1 across the eye
    v = (-px * st + py * ct) / e["a"]         # same unit -> isotropic
    # Lid heights at this u, from the SAME Bezier that built the polygon:
    #   x = a(2t-1), y_up = -4*b_up*t*(1-t)
    # so with t = (u+1)/2 the lid is y_up = -(b_up/a)(1-u^2).  Using sqrt(t) here
    # (the old code) made the mask 2.4x flatter than the painted lid at the apex
    # and 4x at the canthi -- "the SAME almond polygon" was false by construction.
    tu = np.clip((u + 1.0) * 0.5, 0.0, 1.0)
    tl = np.clip((1.0 - u) * 0.5, 0.0, 1.0)
    y_up = -4.0 * (e["b_up"] / e["a"]) * tu * (1.0 - tu)
    y_dn =  4.0 * (e["b_dn"] / e["a"]) * tl * (1.0 - tl)
    depth = np.minimum(v - y_up, y_dn - v)    # >0 inside, 0 on the boundary
    inside = depth > 0.0
    apm = np.maximum(apm, inside.astype(np.float32))
    minor = np.minimum(minor, np.where(inside, depth, 9.0))
    # socket occlusion: heavier under the upper lid and at the outer canthus
    occ *= 1.0 - 0.34 * np.clip((0.55 - v) / 1.10, 0.0, 1.0)
    occ *= 1.0 - 0.16 * np.clip((u - 0.15) / 0.85, 0.0, 1.0)

dmin = min(EYES["R"]["b_up"], EYES["R"]["b_dn"]) / EYES["R"]["a"]
# SOLID_FRAC and the threshold history behind it were tuned against the OLD, 2.4x
# flatter lid curve (the sqrt-warp corrected above).  With the exact Bezier the
# aperture is taller: the maximum achievable depth is (b_up+b_dn)/(2a), not the
# min(b_up,b_dn)/(2a) this paragraph used to quote, so the solid core will be larger
# than the 0.64-peak measurement that chose 0.40.  The value is left at 0.40 and the
# mask MUST be re-measured on the next eyes-gated run; nothing here is re-derived.
SOLID_FRAC = 0.40
solid = SOLID_FRAC * dmin
ramp = np.clip(minor / solid, 0.0, 1.0)            # 1.0 when deep enough
ramp = ramp * ramp * (3.0 - 2.0 * ramp)            # smoothstep shoulder
core_max = float(ramp.max())
if core_max > 0:
    ramp = ramp / core_max
vals = np.clip(apm * ramp * occ, 0.0, 1.0)
# 1px feather so the 1024 downsample has no jaggies
vals = np.asarray(Image.fromarray((vals * 255).astype(np.uint8), "L")
                  .filter(ImageFilter.GaussianBlur(1.6))).astype(np.float32) / 255.0
full = Image.fromarray((vals * 255.0 + 0.5).astype(np.uint8), "L")
small = full.resize((1024, 1024), Image.LANCZOS)
small.save(OUT_MASK, "PNG")
print("wrote", OUT_MASK, small.size, small.mode)

sa = np.asarray(small).astype(np.float32) / 255.0
print()
print("=== VERIFY ===")
pv = np.asarray(Image.open(OUT_FACE).convert("RGB")).astype(np.float32)
print("flat-white(>=250) px left in eye band:",
      int((np.all(pv[2050:2450] >= 250, axis=2)).sum()), "(whole face had 110723)")
print("mask nonzero px:", int((sa > 0).sum()), "core(>=0.5):", int((sa >= 0.5).sum()),
      "max", int(sa.max() * 255))
mcols = (np.asarray(small) > 0).sum(axis=0)
mrows = (np.asarray(small) > 0).sum(axis=1)
print("mask col runs @1024:", runs(mcols, 3, 5), "row runs:", runs(mrows, 3, 3))
S2 = 4320.0 / 1024.0
for (x0, x1) in runs(mcols, 3, 5):
    print(f"   -> @4320  x {x0*S2:.0f}-{x1*S2:.0f} (w {(x1-x0+1)*S2:.0f})")
for (y0, y1) in runs(mrows, 3, 3):
    print(f"   -> @4320  y {y0*S2:.0f}-{y1*S2:.0f} (h {(y1-y0+1)*S2:.0f})")

# ------------------- VERIFY THE PAINTED RESULT, do not trust the inputs ------
# --- direct content probe: sample the five required elements by geometry ---
t_ = math.radians(TILT_DEG)
for nm, e in EYES.items():
    def at(u, v):
        """u,v in units of a, rotated into canvas space (v>0 = down)."""
        x = e["cx"] + (u * math.cos(t_) - v * math.sin(t_)) * e["a"]
        y = e["cy"] + (u * math.sin(t_) + v * math.cos(t_)) * e["a"]
        return pv[int(round(y)), int(round(x))].mean()
    bun = e["b_up"] / e["a"]; bdn = e["b_dn"] / e["a"]
    print(f"  {nm}: sclera outer (u -0.80) lum {at(-0.80, bdn*0.25):.0f} | "
          f"sclera inner (u +0.80) lum {at(0.80, bdn*0.25):.0f} | "
          f"IRIS ring (u 0.42) lum {at(0.42, 0.0):.0f} | "
          f"PUPIL (0,0) lum {at(0.0, 0.0):.0f} | "
          f"upper-lid line (u 0) lum {at(0.0, -bun*0.92):.0f} | "
          f"lower-lid line (u 0) lum {at(0.0, bdn*0.92):.0f} | "
          f"canthus -u lum {at(-0.985, 0.0):.0f} | canthus +u lum {at(0.985, 0.0):.0f}")
print()
print("=== aperture vs mask agreement (both derived from one polygon) ===")
for nm, e in EYES.items():
    px_ = [p[0] for p in e["poly"]]; py_ = [p[1] for p in e["poly"]]
    print(f"  {nm} aperture bbox x {min(px_):.1f}-{max(px_):.1f} (w {max(px_)-min(px_):.1f})  "
          f"y {min(py_):.1f}-{max(py_):.1f} (h {max(py_)-min(py_):.1f})  "
          f"| target {e['bboxesrc']} w {e['twh'][0]} h {e['twh'][1]}")
s2 = 4320.0 / 1024.0
mnz = np.asarray(small) > 0
mhalf = np.asarray(small) >= 128
for nm, bx in (("R", (280, 420)), ("L", (520, 660))):
    sub = mnz[480:580, bx[0]:bx[1]]
    cc = runs(sub.sum(axis=0), 1, 3); rr = runs(sub.sum(axis=1), 1, 3)
    if cc and rr:
        x0 = (bx[0] + cc[0][0]) * s2; x1 = (bx[0] + cc[0][1]) * s2
        y0 = (480 + rr[0][0]) * s2; y1 = (480 + rr[0][1]) * s2
        print(f"  {nm} mask>0 bbox @4320 x {x0:.0f}-{x1:.0f} (w {x1-x0:.0f})  y {y0:.0f}-{y1:.0f} (h {y1-y0:.0f})")
sub = mhalf[480:580, 280:420]
cc = runs(sub.sum(axis=0), 1, 2); rr = runs(sub.sum(axis=1), 1, 2)
if cc and rr:
    print(f"  R mask>=0.5 (solid core) @4320 w {(cc[0][1]-cc[0][0]+1)*s2:.0f}  h {(rr[0][1]-rr[0][0]+1)*s2:.0f}"
          f"   (minor radius {min(EYES['R']['b_up'], EYES['R']['b_dn']):.1f} px)")
