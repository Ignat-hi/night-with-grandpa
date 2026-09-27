# Paint open whisper-mouth v3 — per V2 eyes-gate FIX list:
# 1) interior: strong vertical depth gradient + radial vignette + wet speckle
# 2) teeth: rounded, per-tooth VERTICAL GRADIENT (bright crown -> dark root),
#    per-tooth tilt, individual stains, chipped/missing; root lines + gum recession
# 3) blending: 30px feathered aperture edge + recess shadow
# Idempotent from the clean closed-mouth backup.
import math, random, sys

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
except ImportError:
    print("PIL_MISSING"); sys.exit(1)

BAK = "E:/GNight/Art/WIP/antag_face_4k_closed_backup.png"
OUT = "E:/GNight/Art/WIP/antag_face_4k.png"

img = Image.open(BAK).convert("RGBA")
W, H = img.size
cx, cy = int(W * 0.50), int(H * 0.85)
half_w = int(W * 0.070)
open_h  = int(H * 0.050)
random.seed(1337)

# ---------- aperture mask (30px feather) ----------
aper = Image.new("L", img.size, 0)
am = ImageDraw.Draw(aper)
pts = []
steps = 96
for i in range(steps):
    ang = 2 * math.pi * i / steps
    jit = random.uniform(0.93, 1.07)
    x = cx + half_w * jit * math.cos(ang)
    y = cy + (open_h / 2) * jit * math.sin(ang) - 0.10 * open_h * math.cos(ang) ** 2
    pts.append((x, y))
am.polygon(pts, fill=255)
aper = aper.filter(ImageFilter.GaussianBlur(30))
aper_hard = aper.point(lambda p: 255 if p > 60 else 0)

# ---------- interior: vertical gradient + radial vignette + wet speckle ----------
top, bot = cy - open_h // 2, cy + open_h // 2 + open_h // 5
interior = Image.new("RGBA", img.size, (0, 0, 0, 0))
idr = ImageDraw.Draw(interior)
for yy in range(top - 8, bot + 8):
    t = min(1.0, max(0.0, (yy - top) / max(1, bot - top)))
    # top: deep shadow (10,5,4) -> bottom: tongue hint (58,26,20)
    r = int(10 + 48 * t)
    g = int(5 + 21 * t)
    b = int(4 + 16 * t)
    idr.line([(cx - half_w - 40, yy), (cx + half_w + 40, yy)], fill=(r, g, b, 255))
# radial vignette inside mouth (darker toward lip edges)
vin = Image.new("L", img.size, 0)
vd = ImageDraw.Draw(vin)
vd.ellipse([cx - half_w, top, cx + half_w, bot], fill=255)
vin = vin.filter(ImageFilter.GaussianBlur(40))
interior = Image.composite(interior, Image.new("RGBA", img.size, (3, 1, 1, 255)), vin)
# wet speckle (saliva glints)
spk = ImageDraw.Draw(interior)
for i in range(140):
    sx = cx + random.uniform(-0.9, 0.9) * half_w
    sy = random.uniform(top + 8, bot - 8)
    b_ = random.randint(30, 70)
    spk.point((sx, sy), fill=(b_ + 30, int(b_ * 0.6), int(b_ * 0.5), 90))
interior = interior.filter(ImageFilter.GaussianBlur(2))
base = Image.composite(interior, img, aper)

# ---------- recess shadow ring on skin (outside aperture) ----------
rim = Image.new("L", img.size, 0)
rd = ImageDraw.Draw(rim)
rpts = []
for i in range(steps):
    ang = 2 * math.pi * i / steps
    rpts.append((cx + half_w * 1.14 * math.cos(ang), cy + (open_h / 2) * 1.36 * math.sin(ang)))
rd.polygon(rpts, outline=255, width=34)
rim = rim.filter(ImageFilter.GaussianBlur(24))
rim_out = ImageChops.subtract(rim, aper_hard)
base.paste(Image.new("RGBA", img.size, (40, 18, 15, 100)), (0, 0), rim_out)

# ---------- gum line: scalloped, receded, irregular ----------
gum = Image.new("RGBA", img.size, (0, 0, 0, 0))
gd = ImageDraw.Draw(gum)
gx = cx - half_w * 0.92
while gx < cx + half_w * 0.92:
    gw = random.uniform(26, 44)
    gpts_arc = []
    for k in range(9):
        t = k / 8.0
        gx2 = gx + gw * t
        arc = math.sin(t * math.pi) * random.uniform(4, 11)
        gy = cy - (open_h / 2) * 0.92 - 8 + arc
        gpts_arc.append((gx2, gy))
    gd.line(gpts_arc, fill=(116, 48, 42, 190), width=16)
    gx += gw * 0.82
gum = gum.filter(ImageFilter.GaussianBlur(7))
base = Image.alpha_composite(base, gum)

# ---------- teeth helper: rounded with vertical gradient ----------
def draw_tooth(draw, bx, by, tw, th, tilt, crown_col, root_col, up=True):
    n_sl = 7
    for s in range(n_sl):
        tt = s / (n_sl - 1.0)             # 0 crown -> 1 root
        sw = tw * (1.0 - 0.34 * tt)       # taper toward root
        col = tuple(int(crown_col[c] + (root_col[c] - crown_col[c]) * tt) for c in range(3))
        alpha = 250 - int(60 * tt)
        ytop = by + (th * tt) * (1 if up else -1)
        xoff = math.sin(tilt) * th * tt
        draw.ellipse([bx - sw + xoff, ytop - th / n_sl * 0.9,
                      bx + sw + xoff, ytop + th / n_sl * 0.9],
                     fill=col + (alpha,))
    # root line
    rl_x = bx + math.sin(tilt) * th
    draw.line([(bx, by), (rl_x, by + th * (1 if up else -1))],
              fill=(96, 52, 44, 130), width=2)

teeth = Image.new("RGBA", img.size, (0, 0, 0, 0))
tsh = Image.new("RGBA", img.size, (0, 0, 0, 0))
td = ImageDraw.Draw(teeth)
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
    by = cy - (open_h / 2) * 0.82 * math.sin(ang) + 14
    tw = random.uniform(12, 21)
    th = random.uniform(40, 62) * (0.55 if i in CHIPPED else 1.0)
    tilt = random.uniform(-0.16, 0.16)
    stain = random.uniform(0.66, 0.98)
    crown = (int(232 * stain), int(214 * stain), int(172 * stain * random.uniform(0.8, 1.0)))
    root = (int(150 * stain), int(108 * stain), int(82 * stain))
    draw_tooth(td, bx, by, tw, th, tilt, crown, root, up=True)
    tsd.ellipse([bx - tw * 1.4, by + th, bx + tw * 1.4, by + th + 18], fill=(5, 2, 2, 160))

LOWER_N = 9
for i in range(LOWER_N):
    t = (i + 0.5) / LOWER_N
    ang = math.pi + math.pi * t
    bx = cx + half_w * 0.62 * math.cos(ang)
    by = cy + (open_h / 2) * 0.84 * abs(math.sin(ang)) - 4
    tw = random.uniform(9, 16)
    th = random.uniform(18, 36)
    tilt = random.uniform(-0.14, 0.14)
    stain = random.uniform(0.6, 0.9)
    crown = (int(224 * stain), int(204 * stain), int(160 * stain))
    root = (int(140 * stain), int(98 * stain), int(74 * stain))
    draw_tooth(td, bx, by, tw, th, tilt, crown, root, up=False)
    tsd.ellipse([bx - tw * 1.3, by - th - 14, bx + tw * 1.3, by - th], fill=(6, 3, 2, 130))

tsh = tsh.filter(ImageFilter.GaussianBlur(6))
teeth = teeth.filter(ImageFilter.GaussianBlur(1.4))
base = Image.alpha_composite(base, tsh)
base = Image.alpha_composite(base, teeth)

out = base.convert("RGB")
out.save(OUT, "PNG")
print("painted v3 -> " + OUT)

px = out.load()
dark = n = 0
for yy in range(cy - open_h, cy + open_h, 4):
    for xx in range(cx - half_w, cx + half_w, 4):
        r, g, b = px[xx, yy][:3]
        n += 1
        if (r + g + b) / 3 < 40:
            dark += 1
print("mouth dark ratio: %.1f%% (n=%d)" % (100.0 * dark / n, n))
