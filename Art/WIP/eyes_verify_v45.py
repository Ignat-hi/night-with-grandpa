# Radial luminance profile through each painted eye: proves sclera/iris/pupil
# structure exists, with numbers. Read-only.
import math
import numpy as np
from PIL import Image

pv = np.asarray(Image.open("E:/GNight/Art/WIP/antag_face_4k_v45eyes.png")
                .convert("RGB")).astype(np.float32)
lum = pv.mean(axis=2)
TILT = 2.06
EY = {"R": dict(cx=1477.5, cy=2237.0, a=200.13, b_up=77.86, b_dn=55.23),
      "L": dict(cx=2476.5, cy=2273.0, a=202.13, b_up=81.37, b_dn=57.72)}
t = math.radians(TILT); ct, st = math.cos(t), math.sin(t)
for nm, e in EY.items():
    print(f"--- {nm} eye, radial profile along +u (toward the outer canthus) ---")
    row = []
    for frac in [i / 40.0 for i in range(-40, 41)]:
        u = frac
        x = int(round(e["cx"] + u * e["a"] * ct))
        y = int(round(e["cy"] + u * e["a"] * st))
        if 0 <= y < lum.shape[0] and 0 <= x < lum.shape[1]:
            row.append((u, lum[y, x]))
    # print a compact table every 4 samples
    s = ""
    for i in range(0, len(row), 4):
        u, v = row[i]
        bar = "#" * int(v / 6)
        s += f"u{u:+.2f}={v:5.1f} {bar:<18}| "
        if (i // 4) % 3 == 2:
            print("   " + s); s = ""
    if s:
        print("   " + s)
    vs = [v for _, v in row]
    print(f"    min {min(vs):.1f}  max {max(vs):.1f}  "
          f"dark(<40) samples {sum(1 for v in vs if v < 40)}/{len(vs)}  "
          f"bright(>90) samples {sum(1 for v in vs if v > 90)}/{len(vs)}")
