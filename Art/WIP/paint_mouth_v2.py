# Paint open whisper-mouth v2 — organic, per eyes-gate FIX list:
# soft feathered aperture (no hard seam), depth gradient + wet striations,
# gum line, 13 upper teeth (1 missing gap, 2 chipped) + 9 lower, yellowed/stained,
# tooth shadows cast into interior, inner-rim recess shadow on skin side.
# Idempotent: always repaints from the clean closed-mouth backup.
import math, random, sys

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
except ImportError:
    print("PIL_MISSING"); sys.exit(1)

BAK = "E:/GNight/Art/WIP/antag_face_4k_closed_backup.png"
OUT = "E:/GNight/Art/WIP/antag_face_4k.png"

img = Image.open(BAK).convert("RGBA")
W, H = img.size
print("base %dx%d (from closed backup)" % (W, H))

cx, cy = int(W * 0.50), int(H * 0.85)
half_w = int(W * 0.070)      # ~302 px
open_h  = int(H * 0.050)     # ~216 px

random.seed(911)
steps = 96

# ---------- 1) aperture mask: ragged organic ellipse, heavily feathered ----------
aper_mask = Image.new("L", img.size, 0)
am = ImageDraw.Draw(aper_mask)
pts = []
for i in range(steps):
    ang = 2 * math.pi * i / steps
    jit = random.uniform(0.93, 1.07)
    rx = half_w * jit
    ry = (open_h / 2) * jit
    x = cx + rx * math.cos(ang)
    y = cy + ry * math.sin(ang) - 0.10 * open_h * math.cos(ang) ** 2
    pts.append((x, y))
am.polygon(pts, fill=255)
aper_mask = aper_mask.filter(ImageFilter.GaussianBlur(14))

# ---------- 2) interior: vertical gradient (upper overhang shadow -> tongue hint) + wet striations ----------
interior = Image.new("RGBA", img.size, (0, 0, 0, 0))
idr = ImageDraw.Draw(interior)
top = cy - open_h // 2
bot = cy + open_h // 2 + open_h // 5
for yy in range(top - 6, bot + 6, 3):
    t = min(1.0, max(0.0, (yy - top) / max(1, (bot - top))))
    r = int(7 + 24 * t)
    g = int(4 + 13 * t)
    b = int(3 + 11 * t)
    idr.line([(cx - half_w - 24, yy), (cx + half_w + 24, yy)], fill=(r, g, b, 255))
for i in range(16):  # wet striations
    sx = cx + random.uniform(-0.8, 0.8) * half_w
    idr.line([(sx, top + random.uniform(0, 12)),
              (sx + random.uniform(-16, 16), bot - random.uniform(0, 34))],
             fill=(22, 10, 9, 70), width=2)
interior = interior.filter(ImageFilter.GaussianBlur(3))
base = Image.composite(interior, img, aper_mask)   # soft-blended aperture

# ---------- 3) inner-rim recess shadow on the skin side ----------
rim = Image.new("L", img.size, 0)
rd = ImageDraw.Draw(rim)
rpts = []
for i in range(steps):
    ang = 2 * math.pi * i / steps
    rx = half_w * 1.12
    ry = (open_h / 2) * 1.32
    rpts.append((cx + rx * math.cos(ang), cy + ry * math.sin(ang)))
rd.polygon(rpts, outline=255, width=28)
rim = rim.filter(ImageFilter.GaussianBlur(17))
rim_out = ImageChops.subtract(rim, aper_mask.point(lambda p: 255 if p > 40 else 0))  # only outside the mouth
recess = Image.new("RGBA", img.size, (44, 20, 16, 105))
base.paste(recess, (0, 0), rim_out)

# ---------- 4) gum line above upper teeth ----------
gum = Image.new("RGBA", img.size, (0, 0, 0, 0))
gd = ImageDraw.Draw(gum)
gpts = []
for i in range(steps // 2):
    ang = math.pi * i / (steps // 2)
    rx = half_w * 0.90
    ry = (open_h / 2) * 0.90
    gpts.append((cx + rx * math.cos(ang), cy - ry * math.sin(ang) + 8))
gd.line(gpts, fill=(112, 48, 42, 185), width=20)
gum = gum.filter(ImageFilter.GaussianBlur(6))
base = Image.alpha_composite(base, gum)

# ---------- 5) teeth: 13 upper (1 missing, 2 chipped) + 9 lower, yellowed/stained, arc-following ----------
teeth = Image.new("RGBA", img.size, (0, 0, 0, 0))
td = ImageDraw.Draw(teeth)
tsh = Image.new("RGBA", img.size, (0, 0, 0, 0))
tsd = ImageDraw.Draw(tsh)

UPPER_N = 13
MISSING = {9}
CHIPPED = {3, 7}
for i in range(UPPER_N):
    if i in MISSING:
        continue
    t = (i + 0.5) / UPPER_N
    ang = math.pi * t
    bx = cx + half_w * 0.84 * math.cos(ang)
    by = cy - (open_h / 2) * 0.86 * math.sin(ang) + 12
    tw = random.uniform(13, 24)
    th = random.uniform(36, 58) * (0.55 if i in CHIPPED else 1.0)
    stain = random.uniform(0.78, 1.0)
    col = (int(225 * stain), int(208 * stain), int(165 * stain * random.uniform(0.85, 1.0)))
    drift = random.uniform(-5, 5)
    skew = random.uniform(-4, 4)
    td.polygon([(bx - tw, by), (bx + tw, by - 2),
                (bx + tw * 0.4 + skew, by + th),
                (bx - tw * 0.5 + drift, by + th * 0.9)], fill=col + (240,))
    td.line([(bx - tw, by), (bx + tw, by - 2)], fill=(98, 52, 44, 150), width=3)  # root line
    tsd.ellipse([bx - tw * 1.3, by + th + 2, bx + tw * 1.3, by + th + 16], fill=(4, 2, 2, 150))  # cast shadow

LOWER_N = 9
for i in range(LOWER_N):
    t = (i + 0.5) / LOWER_N
    ang = math.pi + math.pi * t
    bx = cx + half_w * 0.64 * math.cos(ang)
    by = cy + (open_h / 2) * 0.88 * abs(math.sin(ang)) - 6
    tw = random.uniform(10, 19)
    th = random.uniform(16, 34)
    stain = random.uniform(0.72, 0.95)
    col = (int(218 * stain), int(200 * stain), int(158 * stain))
    drift = random.uniform(-4, 4)
    td.polygon([(bx - tw, by), (bx + tw, by + 1), (bx + drift, by - th)], fill=col + (235,))
    td.line([(bx - tw, by), (bx + tw, by + 1)], fill=(96, 50, 42, 140), width=2)

tsh = tsh.filter(ImageFilter.GaussianBlur(5))
teeth = teeth.filter(ImageFilter.GaussianBlur(1.1))
base = Image.alpha_composite(base, tsh)   # tooth shadows into interior
base = Image.alpha_composite(base, teeth)

# ---------- save ----------
out = base.convert("RGB")
out.save(OUT, "PNG")
print("painted -> " + OUT)

px = out.load()
dark = n = 0
for yy in range(cy - open_h, cy + open_h, 4):
    for xx in range(cx - half_w, cx + half_w, 4):
        r, g, b = px[xx, yy][:3]
        n += 1
        if (r + g + b) / 3 < 40:
            dark += 1
print("mouth dark ratio: %.1f%% (n=%d)" % (100.0 * dark / n, n))
