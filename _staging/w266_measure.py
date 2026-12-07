"""w266_measure.py -- measure the six frames by the FIGURE'S OWN projected box, and grade a montage.

The box comes from `project_world_to_screen` of the actor's feet, chest and head, recorded at capture
time by w266_cloak_ab.py. That is the point of the whole exercise: w264's numbers were computed from
hand-aimed rectangles, and two of them measured the park instead of the cape.

Three things are printed:

  1. per shot  -- the box, the garment's surface stats, and the same ground patch every time (the
     camera never moves, so the ground is the exposure control)
  2. per pair  -- sim (blend 1) vs rigid (blend 0) inside one exposure, as pixels differing by >8 and
     >32 luminance, which is the metric w247 used. This only counts if the two shots really shared a
     placement, so the actor locations are compared first and the verdict says so.
  3. montage   -- _staging/w266_graded.png, each crop percentile-normalised (a VIEWING AID: it is not
     evidence of the shipped look, and the receipt says so).
"""

import json

import numpy as np
from PIL import Image, ImageDraw

REPORT = r"E:/GNight/_staging/w266_cloak_ab.json"
SHOTS = r"E:/GNight/Saved/shots"
MONTAGE = r"E:/GNight/_staging/w266_graded.png"

GROUND = (100, 600, 380, 820)


def lum_of(a):
    return 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]


def figure_box(shot, im):
    pts = [p for p in (shot.get("proj_head"), shot.get("proj_feet"), shot.get("proj_chest")) if p]
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0 = max(0.0, min(xs) - 0.07) * im.width
    x1 = min(1.0, max(xs) + 0.07) * im.width
    y0 = max(0.0, min(ys) - 0.04) * im.height
    y1 = min(1.0, max(ys) + 0.04) * im.height
    if x1 - x0 < 20 or y1 - y0 < 20:
        return None
    return (int(x0), int(y0), int(x1), int(y1))


def main():
    d = json.load(open(REPORT, encoding="utf-8"))
    print("errors : %s" % (d.get("errors") or "none"))
    print("proj sample: %s  (raw vs normalised shows which convention this build returns)"
          % d.get("proj_sample"))
    orig = d.get("light_orig") or {}
    print("game light at BeginPlay: %s  I=%.1f  atten=%.1f  cones=%.1f/%.1f  visible=%s" % (
        orig.get("class"), orig.get("intensity", -1), orig.get("atten", -1),
        orig.get("inner", -1), orig.get("outer", -1), orig.get("visible")))
    print()

    rows = []
    for s in d.get("shots", []):
        path = s.get("png")
        if not path:
            continue
        try:
            im = Image.open(path).convert("RGB")
        except Exception as e:
            print("%-14s UNREADABLE %s" % (s["tag"], e))
            continue
        a = np.asarray(im).astype(np.float32)
        lum = lum_of(a)
        box = figure_box(s, im)
        rec = {"shot": s, "im": im, "a": a, "lum": lum, "box": box}
        rows.append(rec)

        g = lum[GROUND[1]:GROUND[3], GROUND[0]:GROUND[2]]
        head = ("%-14s blend=%.0f exp=%-4s  chest=%s  in_frame=%s  light=%s" % (
            s["tag"], s.get("blend", -1), s.get("exposure"), s.get("proj_chest"),
            s.get("chest_in_frame"), (s.get("light") or {}).get("intensity")))
        print(head)
        print("   actor=%s  cam=%s  replaces=%s" % (s.get("actual"), s.get("cam_at_shot"),
                                                    s.get("replaces")))
        if box:
            sub = lum[box[1]:box[3], box[0]:box[2]]
            surf = sub[sub > 55]
            print("   box=%s  surface n=%d  p50=%.1f  p90=%.1f  max=%.1f  >=245=%.3f%%" % (
                box, surf.size, np.percentile(surf, 50) if surf.size else -1,
                np.percentile(surf, 90) if surf.size else -1,
                surf.max() if surf.size else -1,
                100.0 * (surf >= 245).mean() if surf.size else -1))
        else:
            print("   box=NONE (no usable projection: the frame content is unpredicted)")
        print("   ground p50=%.1f  mean=%.1f" % (np.percentile(g, 50), g.mean()))
        print()

    # --- sim vs rigid per exposure, only where both really shared a placement -------------
    print("=== sim (blend 1) vs rigid (blend 0), same exposure ===")
    by_exp = {}
    for r in rows:
        by_exp.setdefault(r["shot"].get("exposure"), {})[r["shot"].get("blend")] = r
    for exp, pair in by_exp.items():
        a, b = pair.get(1.0), pair.get(0.0)
        if not a or not b:
            print("%-5s : pair incomplete" % exp)
            continue
        la = a["shot"].get("actual")
        lb = b["shot"].get("actual")
        dist = -1.0
        if la and lb:
            dist = float(np.linalg.norm(np.array(la, dtype=float) - np.array(lb, dtype=float)))
        if a["box"] is None or b["box"] is None:
            print("%-5s : no box on one side" % exp)
            continue
        # shared box = intersection, so the comparison cannot be inflated by different cropping
        x0 = max(a["box"][0], b["box"][0]); y0 = max(a["box"][1], b["box"][1])
        x1 = min(a["box"][2], b["box"][2]); y1 = min(a["box"][3], b["box"][3])
        if x1 - x0 < 10 or y1 - y0 < 10:
            print("%-5s : boxes do not overlap" % exp)
            continue
        da = a["lum"][y0:y1, x0:x1]
        db = b["lum"][y0:y1, x0:x1]
        diff = np.abs(da - db)
        print("%-5s : placement delta=%.2f cm  over8=%.2f%%  over32=%.2f%%  mean=%.2f  (n=%d px)" % (
            exp, dist, 100.0 * (diff > 8).mean(), 100.0 * (diff > 32).mean(), diff.mean(), diff.size))

    # --- montage, graded for viewing ------------------------------------------------------
    cells = []
    for r in rows:
        s = r["shot"]
        box = r["box"] or (0, 0, r["im"].width, r["im"].height)
        crop = r["a"][box[1]:box[3], box[0]:box[2]]
        l = lum_of(crop)
        lo, hi = np.percentile(l, 2), np.percentile(l, 99.5)
        g = np.clip((crop - lo) / max(hi - lo, 1e-3), 0, 1) ** (1 / 1.8) * 255.0
        img = Image.fromarray(g.astype(np.uint8))
        scale = min(1.6, 520.0 / max(img.width, 1), 700.0 / max(img.height, 1))
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))),
                         Image.LANCZOS)
        cells.append((img, "%s  blend=%.0f  %s  I=%s" % (
            s["tag"], s.get("blend", -1), s.get("exposure"),
            (s.get("light") or {}).get("intensity"))))
    if cells:
        cw = max(c[0].width for c in cells)
        ch = max(c[0].height for c in cells)
        cols = 3
        rowsn = (len(cells) + cols - 1) // cols
        out = Image.new("RGB", (cw * cols, (ch + 22) * rowsn), (0, 0, 0))
        dr = ImageDraw.Draw(out)
        for i, (img, lbl) in enumerate(cells):
            x = (i % cols) * cw
            y = (i // cols) * (ch + 22)
            out.paste(img, (x, y + 22))
            dr.text((x + 4, y + 5), lbl, fill=(255, 255, 0))
        out.save(MONTAGE)
        print()
        print("montage: %s  %s" % (MONTAGE, out.size))


if __name__ == "__main__":
    main()
