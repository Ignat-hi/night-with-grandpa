# Paint open whisper-mouth (24 irregular teeth) onto the 4K face texture.
# Mouth located by VLM: closed lips center at (50%, 85%) of texture, width 14%.
# Design per GDD/AAA plan: open dark aperture, irregular elderly teeth, ragged organic edges.
import hashlib, math, os, random, shutil, sys

SRC = "E:/GNight/Art/WIP/antag_face_4k.png"
BAK = "E:/GNight/Art/WIP/antag_face_4k_closed_backup.png"
OUT = "E:/GNight/Art/WIP/antag_face_4k.png"

try:
    from PIL import Image, ImageDraw, ImageFilter
except ImportError:
    print("PIL_MISSING")
    sys.exit(1)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# CREATE-ONLY backup.  The old code copied SRC -> BAK on every run, so the second run
# replaced the clean face with the already-painted one and every v2/v3 run built on top
# of a painted mouth -- the exact double-paint the backup exists to prevent.
if not os.path.exists(BAK):
    shutil.copyfile(SRC, BAK)
    print("backup -> " + BAK)
elif _sha256(SRC) != _sha256(BAK):
    print("REFUSING: %s already differs from its backup %s (already painted).\n"
          "Restore the clean face from the backup, or use paint_mouth_v3.py."
          % (SRC, BAK))
    sys.exit(2)
else:
    print("backup already present and clean -> " + BAK)

img = Image.open(SRC).convert("RGBA")
W, H = img.size
print("size %dx%d" % (W, H))

# --- mouth geometry (texture coords, top-left origin) ---
cx = int(W * 0.50)          # 2160
cy = int(H * 0.85)          # 3672
half_w = int(W * 0.075)     # ~324 -> aperture ~648px wide
open_h  = int(H * 0.055)    # ~238px tall open aperture
lip_h   = int(H * 0.020)    # ~86px

random.seed(4242)

overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
d = ImageDraw.Draw(overlay)

# 1) dark aperture: ragged ellipse polygon
pts = []
steps = 72
for i in range(steps):
    ang = 2 * math.pi * i / steps
    jit = random.uniform(0.88, 1.12)
    rx = half_w * jit
    # mouth shape: wider than tall, slight downward bow
    ry = (open_h / 2) * jit * (1.0 + 0.12 * math.sin(ang))
    x = cx + rx * math.cos(ang)
    y = cy + ry * math.sin(ang) + 0.15 * lip_h * math.sin(ang)
    pts.append((x, y))
d.polygon(pts, fill=(8, 4, 4, 255))

# 2) upper teeth (~14): irregular triangles hanging from upper lip edge
tooth_cols = [(212, 202, 178), (198, 188, 165), (220, 212, 192), (188, 176, 150)]
for i in range(14):
    t = (i + 0.5) / 14.0
    ang = math.pi * t  # upper arc 0..pi (left to right on top)
    bx = cx + half_w * 0.82 * math.cos(ang)
    by = cy - (open_h / 2) * 0.95 * math.sin(ang) - 2
    tw = random.uniform(14, 26)      # tooth half-width
    th = random.uniform(30, 62)       # tooth length down
    col = tooth_cols[i % len(tooth_cols)]
    shade = random.uniform(0.85, 1.1)
    col = tuple(min(255, int(c * shade)) for c in col)
    drift = random.uniform(-4, 4)
    d.polygon([(bx - tw, by - 8), (bx + tw, by - 6), (bx + drift, by + th)], fill=col + (255,))

# 3) lower teeth (~10): shorter triangles pointing up from lower lip
for i in range(10):
    t = (i + 0.5) / 10.0
    ang = math.pi + math.pi * t  # lower arc
    bx = cx + half_w * 0.70 * math.cos(ang)
    by = cy + (open_h / 2) * 0.85 * abs(math.sin(ang)) + 2
    tw = random.uniform(12, 22)
    th = random.uniform(18, 40)
    col = tooth_cols[(i + 2) % len(tooth_cols)]
    shade = random.uniform(0.8, 1.05)
    col = tuple(min(255, int(c * shade)) for c in col)
    drift = random.uniform(-3, 3)
    d.polygon([(bx - tw, by + 6), (bx + tw, by + 5), (bx + drift, by - th)], fill=col + (255,))

# 4) soft inner shadow ring for depth
ring = Image.new("RGBA", img.size, (0, 0, 0, 0))
dr = ImageDraw.Draw(ring)
rpts = []
for i in range(steps):
    ang = 2 * math.pi * i / steps
    rx = half_w * 1.06
    ry = (open_h / 2) * 1.18
    rpts.append((cx + rx * math.cos(ang), cy + ry * math.sin(ang)))
dr.polygon(rpts, outline=(25, 12, 10, 160), width=18)

overlay = overlay.filter(ImageFilter.GaussianBlur(2.2))
ring = ring.filter(ImageFilter.GaussianBlur(9))

merged = Image.alpha_composite(ring, overlay)
out = Image.alpha_composite(img, merged).convert("RGB")
out.save(OUT, "PNG")
print("painted -> " + OUT)

# report quick stats of the mouth zone
px = out.load()
dark = n = 0
for yy in range(cy - open_h, cy + open_h, 4):
    for xx in range(cx - half_w, cx + half_w, 4):
        r, g, b = px[xx, yy][:3]
        n += 1
        if (r + g + b) / 3 < 40:
            dark += 1
print("mouth zone dark ratio: %.1f%% (n=%d)" % (100.0 * dark / n, n))
