"""w176_probe.py -- why the w175 frames read cream, and where the +16 boundary edges are.

Two measurements, no renders:
 1. per-material-slot polygon and area histogram on the STAGED file, plus the bbox of each
    slot's geometry. If GN_Cloth owns the hood then the w175 render is an exposure problem;
    if GN_Face owns it then the slot mapping was lost somewhere.
 2. boundary edges in the head band traced into connected LOOPS, each with size and bbox, so
    the 110 boundary edges above z 150 are attributed to real curves instead of assumed.

Also dumps a few centre pixels of the existing head_front.png so "blown out" is a number.
"""

import bpy
import bmesh
import json
import os
import struct
import zlib

FBX = r"E:/GNight/_staging/w174_patched.fbx"
REPORT = r"E:/GNight/_staging/w176_probe.json"
R = {}


def log(m):
    print("[w176] " + str(m))


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
me = o.data

# ---- 1. slot histogram -----------------------------------------------------------------------
slots = []
for i in range(len(me.materials)):
    name = me.materials[i].name if me.materials[i] else "(none)"
    polys = [p for p in me.polygons if p.material_index == i]
    area = sum(p.area for p in polys)
    vids = set()
    for p in polys:
        vids.update(p.vertices)
    if vids:
        xs = [me.vertices[v].co.x for v in vids]
        ys = [me.vertices[v].co.y for v in vids]
        zs = [me.vertices[v].co.z for v in vids]
        bbox = [round(min(xs) * 100, 1), round(max(xs) * 100, 1),
                round(min(ys) * 100, 1), round(max(ys) * 100, 1),
                round(min(zs) * 100, 1), round(max(zs) * 100, 1)]
    else:
        bbox = None
    slots.append({"slot": i, "name": name, "polys": len(polys),
                  "area_cm2": round(area * 1e4, 1), "verts": len(vids), "bbox_cm": bbox})
    log("slot %d %-14s polys=%5d area=%9.1f cm2 verts=%5d bbox=%s" % (
        i, name, len(polys), area * 1e4, len(vids), bbox))
R["slots"] = slots

# the hood island: biggest cloth-material island by vert count in z > 140
bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
bm.faces.ensure_lookup_table()

# ---- 2. boundary loops in the head band ------------------------------------------------------
bnd = [e for e in bm.edges if len(e.link_faces) == 1]
head = [e for e in bnd if (e.verts[0].co.z + e.verts[1].co.z) / 2 > 1.40]
adj = {}
for e in head:
    a, b = e.verts[0].index, e.verts[1].index
    adj.setdefault(a, []).append(b)
    adj.setdefault(b, []).append(a)
seen, loops = set(), []
for start in sorted(adj):
    if start in seen:
        continue
    stack, comp = [start], set()
    seen.add(start)
    while stack:
        cur = stack.pop()
        comp.add(cur)
        for nb in adj[cur]:
            if nb not in seen:
                seen.add(nb)
                stack.append(nb)
    xs = [bm.verts[i].co.x * 100 for i in comp]
    ys = [bm.verts[i].co.y * 100 for i in comp]
    zs = [bm.verts[i].co.z * 100 for i in comp]
    n_edges = sum(len(adj[i]) for i in comp) // 2
    loops.append({"verts": len(comp), "edges": n_edges, "degrees": sorted({len(adj[i]) for i in comp}),
                  "bbox_cm": [round(min(xs), 1), round(max(xs), 1), round(min(ys), 1),
                              round(max(ys), 1), round(min(zs), 1), round(max(zs), 1)]})
loops.sort(key=lambda d: -d["edges"])
R["head_boundary_loops"] = loops
for L in loops:
    log("loop verts=%3d edges=%3d degrees=%s bbox=%s" % (L["verts"], L["edges"], L["degrees"], L["bbox_cm"]))

# is the face plate fully closed now? every face-material boundary edge should be gone
face_slot = next((s["slot"] for s in slots if s["name"].startswith("GN_Face")), 0)
plate_bnd = 0
for e in bnd:
    f = e.link_faces[0]
    c = (e.verts[0].co + e.verts[1].co) / 2
    if f.material_index == face_slot and c.z > 1.45:
        plate_bnd += 1
R["face_slot_boundary_edges_above_145"] = plate_bnd
log("boundary edges whose only face is the face slot, z>145: %d" % plate_bnd)
bm.free()

# ---- 3. what the w175 frames actually contain ------------------------------------------------
png = r"E:/GNight/Saved/shots/w175/head_front.png"


def png_pixels(path):
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat, w, h, bd, ct = 8, b"", 0, 0, 8, 6
    while pos < len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        typ = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            w, h, bd, ct = struct.unpack(">IIBB", body[:10])
        elif typ == b"IDAT":
            idat += body
        elif typ == b"IEND":
            break
        pos += 12 + ln
    raw = zlib.decompress(idat)
    ch = {0: 1, 2: 3, 4: 2, 6: 4}[ct]
    stride = w * ch
    out = []
    prev = bytearray(stride)
    p = 0
    for _y in range(h):
        ft = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if ft == 1:
            for i in range(ch, stride):
                line[i] = (line[i] + line[i - ch]) & 0xFF
        elif ft == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ft == 3:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ft == 4:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                b = prev[i]
                cc = prev[i - ch] if i >= ch else 0
                pp = a + b - cc
                pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - cc)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else cc)
                line[i] = (line[i] + pr) & 0xFF
        out.append(bytes(line))
        prev = line
    return w, h, ch, out


w, h, ch, rows = png_pixels(png)


def px(x, y):
    row = rows[y]
    i = x * ch
    return (row[i], row[i + 1], row[i + 2])


pts = {"hood_top_centre": (w // 2, int(h * 0.16)),
       "hood_left": (int(w * 0.30), int(h * 0.30)),
       "hood_right": (int(w * 0.70), int(h * 0.30)),
       "face_centre": (w // 2, int(h * 0.50)),
       "cheek_left": (int(w * 0.42), int(h * 0.55)),
       "shoulder_left": (int(w * 0.22), int(h * 0.86)),
       "metal_bar": (int(w * 0.50), int(h * 0.94)),
       "background": (int(w * 0.03), int(h * 0.03))}
R["w175_head_front_pixels"] = {k: px(*v) for k, v in pts.items()}
for k, v in R["w175_head_front_pixels"].items():
    log("px %-18s %s" % (k, v))

hist = {}
for y in range(0, h, 7):
    for x in range(0, w, 7):
        c = px(x, y)
        band = min(c) // 32
        hist[band] = hist.get(band, 0) + 1
R["w175_head_front_luma_hist"] = {str(k * 32) + "-" + str(k * 32 + 31): hist[k] for k in sorted(hist)}
log("luma histogram (min channel, 32-wide buckets): %s" % R["w175_head_front_luma_hist"])

with open(REPORT, "w") as f:
    json.dump(R, f, indent=1)
log("wrote " + REPORT)
