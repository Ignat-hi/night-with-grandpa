# Verify the renders are not black / not broken, and that the emissive registers
# exactly where the eye geometry projects.  Numbers only, no aesthetic calls.
import numpy as np
from PIL import Image

SHOTS = {
    "v44_shot1_dark_emissive_only": dict(eyes=[(589, 639, 693, 712), (712, 760, 700, 720)]),
    "v44_shot2_head_lit":            dict(eyes=[(589, 639, 693, 712), (715, 764, 700, 719)]),
    "v44_shot3_full_body":           dict(eyes=[]),
    "v44_shot4_rear_three_quarter":  dict(eyes=[]),
    "v44_shot5_material_pass":       dict(eyes=[(589, 644, 693, 712), (728, 782, 698, 718)]),
}
D = "E:/GNight/Art/WIP/"
for name, cfg in SHOTS.items():
    p = D + name + ".png"
    try:
        im = Image.open(p)
    except Exception as e:
        print(f"{name}: MISSING ({e})"); continue
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    lum = a.mean(axis=2)
    print(f"--- {name}.png  {im.size} {im.mode} ---")
    print(f"    frame lum: min {lum.min():.1f}  mean {lum.mean():.2f}  "
          f"p99 {np.percentile(lum,99):.1f}  max {lum.max():.1f}")
    print(f"    nonblack px (>2): {int((lum>2).sum())} / {lum.size} "
          f"({100.0*(lum>2).sum()/lum.size:.2f}%)")
    # is anything a flat wash (all one value -> render failed / camera inside geo)?
    print(f"    distinct lum values: {len(np.unique(lum[::7,::7]))}")
    for i, (x0, x1, y0, y1) in enumerate(cfg["eyes"]):
        sub = lum[y0:y1+1, x0:x1+1]
        ring = lum[max(0,y0-45):y0-8, x0:x1+1]
        print(f"    eye{i} px box mean {sub.mean():7.2f}  max {sub.max():6.1f}   "
              f"| surrounding band mean {ring.mean():6.2f}   "
              f"ratio {sub.mean()/max(ring.mean(),0.01):6.1f}x")
    # brightest 1% location, to confirm it is the face not a corner artefact
    thr = np.percentile(lum, 99.5)
    ys, xs = np.nonzero(lum >= thr)
    if len(xs):
        print(f"    brightest 0.5% centroid px ({xs.mean():.0f}, {ys.mean():.0f})  "
              f"bbox x {xs.min()}-{xs.max()} y {ys.min()}-{ys.max()}")
