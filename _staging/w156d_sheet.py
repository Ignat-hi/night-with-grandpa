"""w156d: bounds of the 4,586-vertex sim sheet.

w156c proved the block sizes (Vertices 13,758 numbers = 4,586 verts; Normals 13,758; Colors
18,344 = x4; UV 9,172 = x2). Its own "clean block" test demanded parsed == declared*3, which
is wrong -- ASCII FBX declares the NUMBER COUNT, not the vertex count. This reads the block
again and reports the bounds, so the sheet can be compared with the cape on screen.

Writes _staging/w156d_sheet.json
"""
import json

SHEET = r"E:\GNight\_staging\geo\GN_CloakCloth_sim.fbx"
OUT = r"E:\GNight\_staging\w156d_sheet.json"

with open(SHEET, "r", encoding="utf-8", errors="replace") as fh:
    lines = fh.read().splitlines()

# locate the Vertices block
start = None
for i, ln in enumerate(lines):
    if ln.strip().startswith("Vertices: *"):
        start = i
        break

vals = []
j = start + 1
while j < len(lines):
    t = lines[j].strip()
    if t == "}":
        break
    if t.startswith("a:"):
        t = t[2:]
    for tok in t.replace(",", " ").split():
        try:
            vals.append(float(tok))
        except ValueError:
            pass
    j += 1

n = len(vals) // 3
xs, ys, zs = vals[0::3], vals[1::3], vals[2::3]
b = {"x": [round(min(xs), 2), round(max(xs), 2)],
     "y": [round(min(ys), 2), round(max(ys), 2)],
     "z": [round(min(zs), 2), round(max(zs), 2)]}

hist = {}
for z in zs:
    band = int(z // 20) * 20
    hist[band] = hist.get(band, 0) + 1

print("vertices:", n)
print("bounds (file units):", b)
print("extent:", {k: round(b[k][1] - b[k][0], 2) for k in b})
print("z bands:", min(hist), "->", max(hist), "count", len(hist))
for k in sorted(hist):
    if hist[k]:
        print(f"   {k:6d}..{k+20:6d}: {hist[k]}")

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump({"file": SHEET, "verts": n, "bounds": b,
               "extent": {k: round(b[k][1] - b[k][0], 2) for k in b},
               "z_hist_20": {str(k): hist[k] for k in sorted(hist)}}, fh, indent=2)
print("WROTE", OUT)
