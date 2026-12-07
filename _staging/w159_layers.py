"""w159: is the cape one sheet or two? Layer classification of the real skirt.

w157/w158 established the shape: skirt z 12.73..144.02 open at the front by ~112 deg, hood
z 147.40..189.56 open at the face, 840 free boundary edges all at the hem, 0 non-manifold.
Two facts still decide whether a cloth sheet can be built from it at all:

  1. Whether the skirt is a SINGLE surface or a DOUBLE layer (outer + lining). The front
     opening has no boundary edges, which is what a solidified shell (a fold wall) looks
     like, and a two-layer shell would self-collide in a solver. The discriminator is the
     vertex normal projected on the outward radial direction: one peak at +1 means a single
     outward sheet; two peaks at +1 and -1 mean two concentric sheets.
  2. How many vertices the OUTER sheet has, because that is the candidate sim sheet and it
     has to fit the author's vertex budget.

Also reports, per z band, how many distinct radial clusters exist in a narrow azimuth slice
(0 deg +/- 4 deg) -- two clusters at the same z and azimuth is a second layer, a single
cluster is thickness noise.

Writes _staging/w159_layers.json
"""
import bpy
import json
import math

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
OUT = r"E:\GNight\_staging\w159_layers.json"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
me = bpy.data.objects["GN_Grandpa"].data

faces = [p for p in me.polygons if p.material_index == 2]
used = sorted({vi for p in faces for vi in p.vertices})
remap = {o: n for n, o in enumerate(used)}

verts = []
for i in used:
    v = me.vertices[i]
    verts.append((v.co.x * 100, v.co.y * 100, v.co.z * 100,
                  v.normal.x, v.normal.y, v.normal.z))

# components
parent = list(range(len(verts)))


def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


edges = set()
for p in faces:
    f = [remap[vi] for vi in p.vertices]
    for k in range(len(f)):
        a, b = f[k], f[(k + 1) % len(f)]
        edges.add((a, b) if a < b else (b, a))
for a, b in edges:
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra

comps = {}
for i in range(len(verts)):
    comps.setdefault(find(i), []).append(i)
ordered = sorted(comps.items(), key=lambda kv: -len(kv[1]))

out = {"source": FBX, "components": []}

for name, (root, idxs) in zip(("skirt", "hood"), ordered):
    cx = sum(verts[i][0] for i in idxs) / len(idxs)
    cy = sum(verts[i][1] for i in idxs) / len(idxs)
    dots = []
    outer = inner = side = 0
    for i in idxs:
        x, y, z, nx, ny, nz = verts[i]
        rx, ry = x - cx, y - cy
        rl = math.hypot(rx, ry)
        if rl < 1e-6:
            side += 1
            continue
        d = (nx * rx + ny * ry) / rl
        dots.append(d)
        if d > 0.35:
            outer += 1
        elif d < -0.35:
            inner += 1
        else:
            side += 1

    hist = {}
    for d in dots:
        b = round(d * 10) / 10
        hist[str(b)] = hist.get(str(b), 0) + 1

    # radial clusters in a narrow azimuth slice
    slices = []
    for z0 in (40.0, 60.0, 80.0, 100.0, 120.0):
        sel = []
        for i in idxs:
            x, y, z = verts[i][0], verts[i][1], verts[i][2]
            if z0 <= z < z0 + 4.0:
                a = math.degrees(math.atan2(y - cy, x - cx)) % 360.0
                if a < 4.0 or a > 356.0:
                    sel.append(round(math.hypot(x - cx, y - cy), 2))
        sel.sort()
        clusters = []
        for r in sel:
            if clusters and r - clusters[-1][1] < 1.0:
                clusters[-1][1] = r
                clusters[-1][2] += 1
            else:
                clusters.append([r, r, 1])
        slices.append({"z": z0, "n": len(sel), "clusters": clusters})

    out["components"].append({
        "name": name,
        "verts": len(idxs),
        "outer_facing": outer,
        "inner_facing": inner,
        "side_facing": side,
        "dot_hist": {k: hist[k] for k in sorted(hist, key=float)},
        "azimuth_slices": slices,
    })

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2)

for c in out["components"]:
    print(f"--- {c['name']}: {c['verts']} verts   outer {c['outer_facing']}"
          f"  inner {c['inner_facing']}  side {c['side_facing']}")
    print("    dot histogram:", c["dot_hist"])
    for s in c["azimuth_slices"]:
        cl = "  ".join(f"r{a:.2f}..{b:.2f}(n={n})" for a, b, n in s["clusters"])
        print(f"    z {s['z']:6.1f} n={s['n']:4d} clusters: {cl}")
print("WROTE", OUT)
