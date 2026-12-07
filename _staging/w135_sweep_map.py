"""w135_sweep_map.py -- WHERE is the see-through, drawn instead of argued about.

w134's sweep counted 5,627 no-hit cells over a box wide enough to include the empty space
around the figure, so "no hit" alone cannot mean "hole": outside the silhouette every ray
misses too. What separates a hole from the outside is ENCLOSURE -- a hole is a no-hit region
surrounded by hits, the outside is a no-hit region touching the edge of the sweep.

So this is measurement only. It sweeps the whole front, writes the hit/no-hit mask to a PNG
so it can be looked at directly, and prints each no-hit region with the one flag that decides
the matter: whether that region reaches the border of the sweep. Nothing is edited.

Run headless:  blender -b -P w135_sweep_map.py
Writes _staging/w135_mask.png and _staging/w135_map.json.
"""

import bpy
import bmesh
import json
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
MASK = r"E:/GNight/_staging/w135_mask.png"
REPORT = r"E:/GNight/_staging/w135_map.json"

SW = {"x0": -0.40, "x1": 0.40, "z0": 0.05, "z1": 1.70, "step": 0.006}

R = {"errors": [], "grid": {}, "regions": [], "ascii": []}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
ob = max([o for o in bpy.context.scene.objects if o.type == "MESH"],
         key=lambda o: len(o.data.vertices))
deps = bpy.context.evaluated_depsgraph_get()

xs = []
x = SW["x0"]
while x <= SW["x1"]:
    xs.append(round(x, 4))
    x += SW["step"]
zs = []
z = SW["z0"]
while z <= SW["z1"]:
    zs.append(round(z, 4))
    z += SW["step"]

# mask[row][col] = True when the ray hits SOMETHING
mask = []
for z in zs:
    row = []
    for x in xs:
        hit = ob.ray_cast(Vector((x, -3.0, z)), Vector((0.0, 1.0, 0.0)),
                          depsgraph=deps)[0]
        row.append(bool(hit))
    mask.append(row)

cols, rows = len(xs), len(zs)
open_cells = [(c, r) for r in range(rows) for c in range(cols) if not mask[r][c]]
R["grid"] = {"cols": cols, "rows": rows, "step": SW["step"],
             "x": [xs[0], xs[-1]], "z": [zs[0], zs[-1]],
             "open_cells": len(open_cells), "hit_cells": rows * cols - len(open_cells)}

# ---- cluster the no-hit cells, 4-connected ---------------------------------------------------
seen = set()
regions = []
for seed in open_cells:
    if seed in seen:
        continue
    seen.add(seed)
    stack = [seed]
    comp = []
    while stack:
        c, r = stack.pop()
        comp.append((c, r))
        for nc, nr in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)):
            if 0 <= nc < cols and 0 <= nr < rows and (nc, nr) not in seen and not mask[nr][nc]:
                seen.add((nc, nr))
                stack.append((nc, nr))
    cc = [p[0] for p in comp]
    rr = [p[1] for p in comp]
    touches = (min(cc) == 0 or max(cc) == cols - 1 or min(rr) == 0 or max(rr) == rows - 1)
    regions.append({
        "cells": len(comp),
        "x": [xs[min(cc)], xs[max(cc)]],
        "z": [zs[min(rr)], zs[max(rr)]],
        "width_cm": round((xs[max(cc)] - xs[min(cc)]) * 100.0, 1),
        "height_cm": round((zs[max(rr)] - zs[min(rr)]) * 100.0, 1),
        "touches_sweep_border": touches,
    })

regions.sort(key=lambda r: -r["cells"])
R["regions"] = regions

# ---- ascii map, every 3rd cell, one line per 2 rows ------------------------------------------
ascii_rows = []
for r in range(0, rows, 2):
    line = []
    for c in range(0, cols, 3):
        line.append("." if mask[r][c] else "#")
    ascii_rows.append("".join(line))
R["ascii"] = ascii_rows

# ---- the same thing as a PNG, 1 px per cell --------------------------------------------------
img = bpy.data.images.new("w135", width=cols, height=rows, alpha=False)
px = [0.0] * (cols * rows * 4)
for r in range(rows):
    for c in range(cols):
        v = 0.0 if mask[r][c] else 1.0
        i = ((rows - 1 - r) * cols + c) * 4
        px[i] = v
        px[i + 1] = v
        px[i + 2] = v
        px[i + 3] = 1.0
img.pixels = px
img.filepath_raw = MASK
img.file_format = "PNG"
img.save()

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))

print("=== region table (cells desc) ===")
for reg in regions[:20]:
    print("cells=%5d  x=%7.3f..%7.3f (%5.1f cm)  z=%6.3f..%6.3f (%5.1f cm)  border=%s"
          % (reg["cells"], reg["x"][0], reg["x"][1], reg["width_cm"],
             reg["z"][0], reg["z"][1], reg["height_cm"], reg["touches_sweep_border"]))
print("mask ->", MASK)
