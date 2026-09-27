import sys, os, base64
from PIL import Image, ImageStat, ImageDraw

SRC = r"E:\GNight\Saved\shots"
DST = r"E:\GNight\_staging\shots"

def stats(im):
    g = im.convert("L")
    h = g.histogram()
    n = sum(h)
    mn = next(i for i, c in enumerate(h) if c)
    mx = len(h) - 1 - next(i for i, c in enumerate(reversed(h)) if c)
    mean = ImageStat.Stat(g).mean[0]
    pb = 100.0 * h[0] / n
    dark = 100.0 * sum(h[0:4]) / n
    return mn, mx, mean, pb, dark, n

def load(name):
    src = os.path.join(SRC, name + ".txt")
    dst = os.path.join(DST, name + ".png")
    if not os.path.exists(dst):
        if not os.path.exists(src):
            return None
        try:
            raw = open(src, "r").read().strip()
            with open(dst, "wb") as f:
                f.write(base64.b64decode(raw))
        except Exception as e:
            print("B64FAIL %s : %s" % (name, e)); return None
    try:
        im = Image.open(dst); im.load(); return im
    except Exception as e:
        print("PNGFAIL %s : %s" % (name, e)); return None

def sheet(names, out, cols=3, tw=500):
    ims = []
    for nm in names:
        im = load(nm)
        if im is None: continue
        th = int(im.height * tw / im.width)
        t = im.convert("RGB").resize((tw, th), Image.LANCZOS)
        d = ImageDraw.Draw(t)
        d.rectangle([0, 0, tw - 1, th - 1], outline=(0, 255, 0), width=2)
        d.rectangle([0, 0, 300, 16], fill=(0, 0, 0))
        d.text((4, 3), nm, fill=(0, 255, 255))
        ims.append(t)
    if not ims: return
    rows = (len(ims) + cols - 1) // cols
    w, h = ims[0].size
    S = Image.new("RGB", (w * cols, h * rows), (20, 20, 20))
    for i, t in enumerate(ims):
        S.paste(t, ((i % cols) * w, (i // cols) * h))
    S.save(os.path.join(DST, out + ".png"))
    print("SHEET %s -> %d tiles %dx%d" % (out, len(ims), S.width, S.height))

mode = sys.argv[1]
if mode == "stats":
    for name in sys.argv[2:]:
        im = load(name)
        if im is None:
            print("MISSING %s" % name); continue
        mn, mx, mean, pb, dark, n = stats(im)
        print("%-26s %dx%d min=%3d max=%3d mean=%6.2f pureBlack=%5.1f%% nearBlack=%5.1f%%" %
              (name, im.width, im.height, mn, mx, mean, pb, dark))
elif mode == "sheet":
    out = sys.argv[2]
    names = sys.argv[3:]
    sheet(names, out, cols=int(os.environ.get("COLS", "3")), tw=int(os.environ.get("TW", "500")))
