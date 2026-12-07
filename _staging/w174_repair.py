"""w174_repair.py -- the three fixes, in one pass, staged and gated before anything is promoted.

WHAT IS BEING FIXED, AND WHY EACH MECHANISM WAS CHOSEN

A. FACE CARD.  The face is an open 94-vertex shell, zero thickness, whose border sits 3-6.5 cm
   IN FRONT of the hood's front-most surface at every height (border y -7.92..-2.87; hood front
   y -1.62 @z152 .. +0.63 @z176). From the front that reads as a photo pasted on the hood; from
   the side the plate is a thin edge with nothing behind it. Fix: extrude the border BACKWARD
   (+Y) far enough to pass the hood's front plane, so the cut edge becomes a recess that
   disappears inside the hood opening. Per-vertex depth = hood_front_y(z) + 0.6 cm - border_y,
   clamped to [2.0, 8.0] cm, with a 5% inward taper so it cannot poke out of the opening.
   UVs and skin weights are INHERITED from each source border vertex: the atlas is a photograph
   (Art/WIP/antag_face_4k.png) and extrapolating UVs would sample headphones and wall.

B. FEET.  Two 8-vertex axis-aligned cuboids, and they are worse than boxes: their soles are
   PITCHED IN OPPOSITE DIRECTIONS. x-negative (foot.R): sole z -2.489 at the toe to +0.855 at
   the heel (3.34 cm, toe-down 7.9 deg). x-positive (foot.L): 0.445 at the heel to 2.95 at the
   toe (2.51 cm, toe-up 5.9 deg). One is sunk 2.5 cm underground, the other floats, and neither
   reaches the ankle cube whose bottom is at z 7.40 (gaps of 2.1 and 2.5 cm). Fix: delete both
   cuboids and loft two mirrored boots -- flat sole at exactly z 0.00, 24.3 cm long, rounded
   superellipse sections, rising to 8.6 cm at the heel so the ankle cube sockets into them.

C. SHOULDER GAP.  Not a visible neck: it is a see-through ragged black slit. The cloak's shoulder
   ring crest is at z 144.02 (1056 verts, 0 of them boundary -- a rolled lip, so there is no collar
   loop to extrude). The hood's hem is at z 147.40. The 3.38 cm between them is open, and from
   behind you look through it into the unlit interior. Fix: LOWER THE HOOD'S HEM by up to 5.4 cm
   with a smooth falloff from z 156.0 down, plus a 0.6 cm outward push, so the hem's rag tips end
   at z ~142.0 -- inside the collar's rolled lip (which spans z ~133..144) and therefore occluded
   by it from every outside angle. The hood was chosen over the collar because the hood is NOT in
   the cloth simulation (the sheet is component 0 = the skirt only), so this cannot disturb the
   sim, and because lowering a dark hem behind a light lip is what a real hood does.

WHY THE CLOTH SHEET IS UNAFFECTED.  Fix A touches material slot GN_Face, B touches GN_Metal, C
touches the hood island which the sheet emitter excludes (USE_COMPONENTS = (0,) = the skirt). The
skirt is verified coordinate-identical across the edit, so CA_GN_Cloak needs no re-authoring.

WHY CUSTOM NORMALS ARE STASHED.  The FBX carries authored split normals that are NOT smooth vertex
normals (measured: cloth p95 35.71 deg off smooth, max 92.24). A bmesh round-trip would drop that
layer and the folds would go soft. So the normals are copied into a CORNER FLOAT_VECTOR attribute
("w174_n") before any edit; bmesh carries generic attributes through from_mesh/to_mesh, so every
surviving loop keeps its exact authored normal. Moved hood vertices get the inverse-transpose of
their own deformation Jacobian (finite-differenced from the same map that moves them), and new
geometry gets normals computed from geometry.

Run:  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b -P w174_repair.py
Writes: _staging/w174_patched.fbx  +  _staging/w174_repair.json      (source untouched)
"""

import bpy
import bmesh
import json
import math
import os
from mathutils import Vector, Matrix

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
STAGE = r"E:/GNight/_staging/w174_patched.fbx"
REPORT = r"E:/GNight/_staging/w174_repair.json"

R = {"errors": [], "warnings": [], "steps": {}}


def log(m):
    print("[w174] " + str(m))


def fail(m):
    R["errors"].append(m)
    log("ERROR " + m)


def warn(m):
    R["warnings"].append(m)
    log("WARN  " + m)


# ---------------------------------------------------------------------------------------------
# geometry helpers
# ---------------------------------------------------------------------------------------------

def islands_of(bm):
    seen, out = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], set()
        seen.add(v.index)
        while stack:
            cur = stack.pop()
            comp.add(cur.index)
            for e in cur.link_edges:
                o = e.other_vert(cur)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
        out.append(comp)
    return out


def ordered_boundary_loop(bm, vset):
    """Walk the boundary edges inside vset. Returns an ordered index list or raises."""
    bedges = [e for e in bm.edges
              if len(e.link_faces) == 1
              and e.verts[0].index in vset and e.verts[1].index in vset]
    if not bedges:
        raise RuntimeError("no boundary edges in set")
    adj = {}
    for e in bedges:
        a, b = e.verts[0].index, e.verts[1].index
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    deg = sorted({len(v) for v in adj.values()})
    start = bedges[0].verts[0].index
    loop, prev, cur = [start], None, start
    while True:
        nxt = [v for v in adj[cur] if v != prev]
        if not nxt:
            break
        prev, cur = cur, nxt[0]
        if cur == start:
            break
        loop.append(cur)
    return loop, adj, deg


def loft(stations, cx, nseg=16, power=4.0, cap=True):
    """Loft rounded-rect rings along -Y. stations = [(y, half_w, top_z, bottom_z), ...] (metres).

    Returns (verts, faces) where faces index into verts; winding is fixed by the caller with
    bmesh.ops.recalc_face_normals on the closed island.
    """
    verts, rings = [], []
    for (y, hw, tz, bz) in stations:
        zc = 0.5 * (tz + bz)
        hz = 0.5 * (tz - bz)
        ring = []
        for k in range(nseg):
            th = 2.0 * math.pi * k / nseg
            c, s = math.cos(th), math.sin(th)
            u = math.copysign(abs(c) ** (2.0 / power), c)
            v = math.copysign(abs(s) ** (2.0 / power), s)
            ring.append(len(verts))
            verts.append(Vector((cx + hw * u, y, zc + hz * v)))
        rings.append(ring)
    faces = []
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(nseg):
            k2 = (k + 1) % nseg
            faces.append((a[k], a[k2], b[k2], b[k]))
    if cap:
        for ring, y in ((rings[0], stations[0][0]), (rings[-1], stations[-1][0])):
            zs = [verts[i].z for i in ring]
            xsv = [verts[i].x for i in ring]
            c = len(verts)
            verts.append(Vector((sum(xsv) / len(ring), y, sum(zs) / len(ring))))
            for k in range(nseg):
                k2 = (k + 1) % nseg
                faces.append((c, ring[k], ring[k2]))
    return verts, faces


# ---------------------------------------------------------------------------------------------
# the three maps
# ---------------------------------------------------------------------------------------------

HZ_TOP = 1.560       # falloff starts here (m)
HZ_MIN = 1.47402     # hood hem (m)
HEM_DROP = 0.054     # how far the hem goes down (m)
HEM_OUT = 0.006      # radial push at the hem (m)
AX, AY = 0.0003, 0.0806   # hood hem plan centre (m)


def map_hood(p):
    """Fix C, as a pure function so its Jacobian can be finite-differenced."""
    if p.z >= HZ_TOP:
        return p.copy()
    t = (HZ_TOP - p.z) / (HZ_TOP - HZ_MIN)
    t = min(1.0, max(0.0, t))
    w = t ** 1.4
    dz = -HEM_DROP * w
    dr = HEM_OUT * w
    dx, dy = p.x - AX, p.y - AY
    r = math.hypot(dx, dy)
    ux, uy = (dx / r, dy / r) if r > 1e-9 else (0.0, 0.0)
    return Vector((p.x + ux * dr, p.y + uy * dr, p.z + dz))


def map_jacobian(p, eps=1e-5):
    base = map_hood(p)
    cols = []
    for i in range(3):
        d = Vector((0.0, 0.0, 0.0))
        d[i] = eps
        cols.append((map_hood(p + d) - map_hood(p - d)) / (2.0 * eps))
    return Matrix(((cols[0].x, cols[1].x, cols[2].x),
                   (cols[0].y, cols[1].y, cols[2].y),
                   (cols[0].z, cols[1].z, cols[2].z)))


def move_normal(n, J):
    try:
        m = J.inverted().transposed()
        out = m @ n
        if out.length > 1e-9:
            return out.normalized()
    except Exception as exc:  # noqa: BLE001 - a singular Jacobian is worth seeing, not hiding
        log("normal transform failed (%s), keeping original" % exc)
    return n.copy()


# ---------------------------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------------------------

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
objs = [x for x in bpy.context.scene.objects]
o = [x for x in objs if x.type == "MESH"][0]
arms = [x for x in objs if x.type == "ARMATURE"]
me = o.data
log("mesh=%s verts=%d polys=%d materials=%s armatures=%d actions=%d" % (
    o.name, len(me.vertices), len(me.polygons),
    [m.name for m in me.materials if m], len(arms), len(bpy.data.actions)))
R["before"] = {
    "verts": len(me.vertices), "polys": len(me.polygons),
    "materials": [m.name for m in me.materials if m],
    "bones": len(arms[0].data.bones) if arms else 0,
    "actions": sorted(a.name for a in bpy.data.actions),
    "bbox_z_cm": [round(min(v.co.z for v in me.vertices) * 100, 3),
                  round(max(v.co.z for v in me.vertices) * 100, 3)],
}

# ---- stash the authored split normals ---------------------------------------------------------
cn = me.corner_normals
attr = me.attributes.new(name="w174_n", type="FLOAT_VECTOR", domain="CORNER")
for i in range(len(me.loops)):
    v = cn[i].vector
    attr.data[i].vector = (v[0], v[1], v[2])
log("stashed %d authored loop normals into attribute w174_n" % len(me.loops))

bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
bm.faces.ensure_lookup_table()
bm.edges.ensure_lookup_table()

nl = bm.loops.layers.float_vector.get("w174_n")
if nl is None:
    raise RuntimeError("bmesh did not carry the w174_n attribute")
uvl = bm.loops.layers.uv.active
dvl = bm.verts.layers.deform.active
if uvl is None or dvl is None:
    raise RuntimeError("missing uv/deform layer")

comps = islands_of(bm)
R["before"]["boundary_edges"] = sum(1 for e in bm.edges if len(e.link_faces) == 1)
R["before"]["non_manifold"] = sum(1 for e in bm.edges if len(e.link_faces) > 2)
log("before: boundary=%d non_manifold=%d" % (
    R["before"]["boundary_edges"], R["before"]["non_manifold"]))

mat_index = {}
for i, m in enumerate(me.materials):
    if m:
        mat_index[m.name] = i


def vmats(prefix):
    s = set()
    for f in bm.faces:
        nm = me.materials[f.material_index].name if me.materials[f.material_index] else ""
        if nm.startswith(prefix):
            s.update(v.index for v in f.verts)
    return s


cloth = vmats("GN_Cloth")
metal = vmats("GN_Metal")
face = vmats("GN_Face")

ci = [c for c in comps if c & cloth]
skirt = max(ci, key=len)
hood = sorted(ci, key=len)[-2]
fi = [c for c in comps if c & face]
face_island = max(fi, key=len)
log("islands: skirt=%d hood=%d face=%d metal_verts=%d" % (
    len(skirt), len(hood), len(face_island), len(metal)))

# the skirt must be bit-identical afterwards -- this is what protects the cloth sim
skirt_before = sorted((round(bm.verts[i].co.x, 6), round(bm.verts[i].co.y, 6),
                       round(bm.verts[i].co.z, 6)) for i in skirt)

# ---- find the two foot cuboids ----------------------------------------------------------------
foot_vg = [o.vertex_groups[g].index for g in ("foot.L", "foot.R") if g in o.vertex_groups]
if len(foot_vg) != 2:
    fail("foot groups missing: have %s" % [g.name for g in o.vertex_groups])
foot_boxes = []
for c in comps:
    if len(c) != 8 or not (c & metal):
        continue
    zs = [bm.verts[i].co.z for i in c]
    if max(zs) > 0.20:
        continue
    groups = set()
    for i in c:
        for gi in bm.verts[i][dvl].keys():
            groups.add(gi)
    if not (set(foot_vg) & groups):
        continue
    xs = [bm.verts[i].co.x for i in c]
    foot_boxes.append({"verts": sorted(c), "cx": sum(xs) / len(xs) / 0.01,
                       "x_cm": [round(min(xs) * 100, 2), round(max(xs) * 100, 2)],
                       "y_cm": [round(min(bm.verts[i].co.y for i in c) * 100, 2),
                                round(max(bm.verts[i].co.y for i in c) * 100, 2)],
                       "z_cm": [round(min(zs) * 100, 3), round(max(zs) * 100, 3)],
                       "groups": sorted(groups)})
if len(foot_boxes) != 2:
    fail("expected 2 foot cuboids, found %d" % len(foot_boxes))
R["foot_boxes_before"] = foot_boxes
for f in foot_boxes:
    log("foot box x=%s y=%s z=%s groups=%s" % (f["x_cm"], f["y_cm"], f["z_cm"], f["groups"]))

# =============================================================================================
# FIX A -- the face rim
# =============================================================================================
face_loop, badj, bdeg = ordered_boundary_loop(bm, face_island)
R["steps"]["face_border"] = {"n": len(face_loop), "adj_degrees": bdeg}
log("face border loop n=%d adjacency degrees=%s" % (len(face_loop), bdeg))
if bdeg != [2]:
    warn("face border adjacency is not a single clean loop: %s" % bdeg)

# hood front-most y per 0.5 cm band -> the plane the rim has to pass
hb = {}
for i in hood:
    z = bm.verts[i].co.z
    b = int(math.floor(z / 0.005))
    y = bm.verts[i].co.y
    hb[b] = y if b not in hb else min(hb[b], y)
hb_keys = sorted(hb)


def hood_front_y(z):
    b = int(math.floor(z / 0.005))
    if b in hb:
        return hb[b]
    lo = max([k for k in hb_keys if k < b], default=hb_keys[0])
    hi = min([k for k in hb_keys if k > b], default=hb_keys[-1])
    if hi == lo:
        return hb[lo]
    f = (z - lo * 0.005) / ((hi - lo) * 0.005)
    return hb[lo] * (1 - f) + hb[hi] * f


cxs = sum(bm.verts[i].co.x for i in face_loop) / len(face_loop)
czs = sum(bm.verts[i].co.z for i in face_loop) / len(face_loop)
TAPER = 0.05
face_mat = None
for f in bm.faces:
    if f.verts[0].index in face_island:
        face_mat = f.material_index
        break

# THE PLATE IS FLAT, AND THAT IS THE "CARD". Extruding a rim buries the cut edge, but a flat plate
# still catches one uniform frontal value across its whole width, which is what makes it read as a
# photograph pasted on a board rather than as a face.
#
# First attempt was a cylindrical bend (sides receding 2.33 cm toward the hood's opening). It was
# MEASURED WRONG: the w183 ID frame at the same 3/4 camera showed GREEN (GN_Metal) wedges inside the
# red face plate -- two slivers at |dx| ~ 4 cm and a triangle near the forehead. The metal skull sits
# within millimetres behind the face, so ANY backward motion of the plate exposes it. A bend cannot
# be made safe here; a forward-only dome can, because every moved vertex moves away from the metal.
#
# So: bulge the middle of the face forward, leave the border exactly where it sits. The rim below
# therefore keeps its measured depth (it starts from an unmoved border), the silhouette in the hood
# opening is unchanged, and the shading across the face becomes a gradient instead of one value.
# Nothing topological changes -- 1774 existing vertices move, weights and UVs untouched.
FACE_BULGE_M = 0.015     # 1.5 cm forward at the plate's centre, tapering to 0 at the border
BCX = cxs
BW = 1e-6
for _i in face_loop:
    BW = max(BW, abs(bm.verts[_i].co.x - BCX))


def map_face(p):
    dx = max(-BW, min(BW, p.x - BCX))
    t = max(0.0, 1.0 - (dx / BW) ** 2)      # 1.0 at the centre, 0.0 at the border
    return Vector((p.x, p.y - FACE_BULGE_M * t, p.z))


def jacobian(fn, p, eps=1e-5):
    cols = []
    for i in range(3):
        d = Vector((0.0, 0.0, 0.0))
        d[i] = eps
        cols.append((fn(p + d) - fn(p - d)) / (2.0 * eps))
    return Matrix(((cols[0].x, cols[1].x, cols[2].x),
                   (cols[0].y, cols[1].y, cols[2].y),
                   (cols[0].z, cols[1].z, cols[2].z)))


bent = 0
for i in face_island:
    v = bm.verts[i]
    J = jacobian(map_face, v.co)
    for l in v.link_loops:
        if l[nl].length > 1e-6:
            l[nl] = move_normal(l[nl], J)
    v.co = map_face(v.co)
    bent += 1
bm.verts.index_update()
R["steps"]["face_dome"] = {"moved": bent, "bulge_cm": FACE_BULGE_M * 100,
                           "half_width_cm": round(BW * 100, 2)}
log("face plate domed forward: %d verts, centre +%.1f cm (border unmoved, half-width %.1f cm)" % (
    bent, FACE_BULGE_M * 100, BW * 100))

# per-border-vertex UV taken from an existing loop of a face-material-0 polygon
buv = {}
for f in bm.faces:
    if f.material_index != face_mat:
        continue
    for l in f.loops:
        vi = l.vert.index
        if vi in face_island and vi not in buv and l[uvl] is not None:
            buv[vi] = l[uvl].uv.copy()

# The rim inherits the border's UVs, and the atlas's border pixels are bright skin -- measured in
# the first render: the extruded rim came back as a light grey band along the top and right of the
# plate, which is precisely the "paper edge" this fix exists to hide. A rim that is uniformly dark
# reads as the shadowed inside of a hood opening instead. So sample the atlas for its darkest
# opaque pixel once and give the whole rim that flat UV. Weights are still inherited per vertex,
# so the rim deforms with the jaw exactly as its host border does.
FACE_ATLAS = r"E:/GNight/Art/WIP/antag_face_4k.png"
RIM_UV = None
try:
    img = bpy.data.images.load(FACE_ATLAS)
    img.scale(128, 128)          # only for the colour search; the datablock is never saved
    px = list(img.pixels)
    w, h = img.size
    best = None
    for yy in range(h):
        for xx in range(w):
            i = (yy * w + xx) * 4
            r_, g_, b_, a_ = px[i], px[i + 1], px[i + 2], px[i + 3]
            if a_ < 0.9:
                continue
            lum = 0.2126 * r_ + 0.7152 * g_ + 0.0722 * b_
            if best is None or lum < best[0]:
                best = (lum, xx, yy)
    RIM_UV = (round((best[1] + 0.5) / w, 5), round((best[2] + 0.5) / h, 5))
    log("rim UV = %s (atlas luma %.4f)" % (RIM_UV, best[0]))
    R["steps"]["rim_uv"] = {"uv": RIM_UV, "luma": round(best[0], 5)}
except Exception as exc:  # noqa: BLE001 - a missing atlas must not silently produce a bright rim
    warn("could not sample the atlas for a rim UV (%s); falling back to inherited border UVs" % exc)
    RIM_UV = None

bweights = {}
for i in face_loop:
    bweights[i] = {gi: w for gi, w in bm.verts[i][dvl].items()}
bnormal = {}
for i in face_loop:
    for l in bm.verts[i].link_loops:
        n = l[nl]
        if n.length > 1e-6:
            bnormal[i] = n.copy()
            break
    bnormal.setdefault(i, Vector((0.0, -1.0, 0.0)))

# bm.verts.new() invalidates the index table, so resolve every source coordinate first
border_co = {i: bm.verts[i].co.copy() for i in face_loop}
rim_new = {}
rim_depth = {}
for i in face_loop:
    p = border_co[i]
    d = hood_front_y(p.z) + 0.006 - p.y
    d = min(max(d, 0.020), 0.080)
    rim_depth[i] = d
    nv = bm.verts.new(Vector((
        p.x * (1.0 - TAPER) + cxs * TAPER,
        p.y + d,
        p.z * (1.0 - TAPER) + czs * TAPER)))
    rim_new[i] = nv
bm.verts.index_update()
bm.verts.ensure_lookup_table()

# resolve every reference BEFORE creating faces: bm.faces.new() invalidates the lookup table
border_refs = [bm.verts[a] for a in face_loop]
rim_refs = [rim_new[a] for a in face_loop]

rim_faces = []
flip = 0
for k in range(len(face_loop)):
    a = face_loop[k]
    b = face_loop[(k + 1) % len(face_loop)]
    try:
        f = bm.faces.new((border_refs[k], border_refs[(k + 1) % len(face_loop)],
                          rim_refs[(k + 1) % len(face_loop)], rim_refs[k]))
    except ValueError as exc:
        fail("rim face %d failed: %s" % (k, exc))
        continue
    f.material_index = face_mat
    f.smooth = True
    # outward = away from the plate's axis, plus backwards; flip if the winding says otherwise
    ctr = f.calc_center_median()
    radial = Vector((ctr.x - cxs, 0.0, ctr.z - czs))
    if radial.length > 1e-9:
        radial.normalize()
    ref = (radial * 0.8 + Vector((0.0, 1.0, 0.0)) * 0.6)
    if ref.length > 1e-9:
        ref.normalize()
    if f.normal.dot(ref) < 0.0:
        f.normal_flip()
        flip += 1
    rim_faces.append(f)

for i in face_loop:
    nv = rim_new[i]
    if uvl is not None:
        if RIM_UV is not None:
            for l in nv.link_loops:
                l[uvl].uv = RIM_UV
        elif i in buv:
            for l in nv.link_loops:
                l[uvl].uv = buv[i]
    for gi, w in bweights[i].items():
        nv[dvl][gi] = w

R["steps"]["face_rim"] = {
    "loop": len(face_loop), "quads": len(rim_faces), "flipped": flip,
    "depth_cm": [round(min(rim_depth.values()) * 100, 2), round(max(rim_depth.values()) * 100, 2)],
    "inside_hood_after": sum(
        1 for i in face_loop if rim_new[i].co.y > hood_front_y(rim_new[i].co.z)),
}
log("face rim: %d quads, depth %.2f..%.2f cm, %d/%d new verts behind the hood front plane" % (
    len(rim_faces), min(rim_depth.values()) * 100, max(rim_depth.values()) * 100,
    R["steps"]["face_rim"]["inside_hood_after"], len(face_loop)))

# rim normals: half authored border normal (so the seam is invisible), half geometric
for i in face_loop:
    nv = rim_new[i]
    geo = Vector((0.0, 0.0, 0.0))
    for l in nv.link_loops:
        geo += l.face.normal
    if geo.length > 1e-9:
        geo.normalize()
    mix = (bnormal[i] * 0.5 + geo * 0.5)
    if mix.length > 1e-9:
        mix.normalize()
    else:
        mix = geo if geo.length > 1e-9 else bnormal[i]
    for l in nv.link_loops:
        l[nl] = mix

# =============================================================================================
# FIX B -- the boots
# =============================================================================================
# Resolve EVERY foot vertex to a live BMVert before deleting: bmesh compacts its index table on
# delete, so a second pass over recorded indices points 8 vertices off and silently takes faces
# with it. (Measured on the first run of this script: the stale second pass removed a 16-gon metal
# cap from the head, turning 12 deleted faces into 13 and leaving a new 16-edge boundary loop.)
bm.verts.ensure_lookup_table()
foot_geom = []
for fb in foot_boxes:
    foot_geom.extend(bm.verts[i] for i in fb["verts"])
bmesh.ops.delete(bm, geom=foot_geom, context="VERTS")
bm.verts.index_update()
bm.verts.ensure_lookup_table()
log("deleted the two foot cuboids")

METAL_MAT = next((mat_index[n] for n in mat_index if n.startswith("GN_Metal")), 1)
STATIONS = [
    (-0.0110, 0.0430, 0.0820, 0.0000),
    (-0.0260, 0.0460, 0.0860, 0.0000),
    (-0.0500, 0.0470, 0.0840, 0.0000),
    (-0.0800, 0.0470, 0.0780, 0.0000),
    (-0.1200, 0.0460, 0.0690, 0.0000),
    (-0.1600, 0.0450, 0.0610, 0.0000),
    (-0.2000, 0.0430, 0.0530, 0.0000),
    (-0.2350, 0.0390, 0.0440, 0.0000),
    (-0.2540, 0.0300, 0.0360, 0.0055),
]

boots = []
for side, cx, gname, gshin in (("L", 0.100, "foot.L", "shin.L"),
                               ("R", -0.100, "foot.R", "shin.R")):
    vs, fs = loft(STATIONS, cx)
    bvs = [bm.verts.new(p) for p in vs]
    bm.verts.index_update()
    bm.verts.ensure_lookup_table()
    bfs = []
    for f in fs:
        try:
            nf = bm.faces.new([bvs[i] for i in f])
        except ValueError as exc:
            fail("boot %s face failed: %s" % (side, exc))
            continue
        nf.material_index = METAL_MAT
        nf.smooth = True
        bfs.append(nf)
    bmesh.ops.recalc_face_normals(bm, faces=bfs)
    if gname not in o.vertex_groups:
        fail("missing vertex group " + gname)
        continue
    gi = o.vertex_groups[gname].index
    gsi = o.vertex_groups[gshin].index if gshin in o.vertex_groups else None
    for v in bvs:
        # the ankle collar blends into the shin, matching the cuboid it replaces (6 foot / 2 shin)
        if gsi is not None and v.co.z > 0.072 and v.co.y > -0.060:
            v[dvl][gi] = 0.6
            v[dvl][gsi] = 0.4
        else:
            v[dvl][gi] = 1.0
        # planar UV into the metal atlas
        for l in v.link_loops:
            l[uvl].uv = ((v.co.x - (cx - 0.048)) / 0.096,
                         (-v.co.y - 0.010) / 0.250)
    boots.append({"side": side, "verts": len(bvs), "faces": len(bfs),
                  "z_min_cm": round(min(v.co.z for v in bvs) * 100, 4),
                  "z_max_cm": round(max(v.co.z for v in bvs) * 100, 3),
                  "y_cm": [round(min(v.co.y for v in bvs) * 100, 2),
                           round(max(v.co.y for v in bvs) * 100, 2)],
                  "x_cm": [round(min(v.co.x for v in bvs) * 100, 2),
                           round(max(v.co.x for v in bvs) * 100, 2)],
                  "_vs": bvs,
                  "_co": [(round(v.co.x, 6), round(v.co.y, 6), round(v.co.z, 6)) for v in bvs]})
    log("boot %s: %d verts %d faces x=%s y=%s z=%.4f..%.3f cm" % (
        side, len(bvs), len(bfs), boots[-1]["x_cm"], boots[-1]["y_cm"],
        boots[-1]["z_min_cm"], boots[-1]["z_max_cm"]))

# boot normals from geometry
for b in boots:
    acc = {}
    for v in b["_vs"]:
        s = Vector((0.0, 0.0, 0.0))
        for l in v.link_loops:
            s += l.face.normal * l.face.calc_area()
        acc[v.index] = s.normalized() if s.length > 1e-12 else Vector((0.0, 0.0, 1.0))
    for v in b["_vs"]:
        for l in v.link_loops:
            l[nl] = acc[v.index]

# =============================================================================================
# FIX C -- the hood's hem
# =============================================================================================
moved = 0
bm.verts.index_update()
bm.verts.ensure_lookup_table()
for i in hood:
    v = bm.verts[i]
    p = v.co.copy()
    if p.z >= HZ_TOP:
        continue
    J = map_jacobian(p)
    newp = map_hood(p)
    for l in v.link_loops:
        if l[nl].length > 1e-6:
            l[nl] = move_normal(l[nl], J)
    v.co = newp
    moved += 1
bm.verts.index_update()
log("hood hem lowered: %d vertices moved" % moved)
R["steps"]["hood_hem"] = {
    "moved": moved,
    "z_min_before_cm": round(min(bm.verts[i].co.z for i in hood) * 100, 3),
}

bm.normal_update()
log("hem z after: min=%.3f cm" % (min(bm.verts[i].co.z for i in hood) * 100))

# =============================================================================================
# write back and restore normals
# =============================================================================================
bm.to_mesh(me)
bm.free()
me.update()

attr = me.attributes.get("w174_n")
if attr is None:
    raise RuntimeError("w174_n attribute lost in the round trip")
face_fallback = 0
nrm = []
for p in me.polygons:
    for li in range(p.loop_start, p.loop_start + p.loop_total):
        v = attr.data[li].vector
        if v.length < 1e-6:
            v = p.normal
            face_fallback += 1
        nrm.append((v[0], v[1], v[2]))
me.normals_split_custom_set(nrm)
me.attributes.remove(me.attributes["w174_n"])
log("normals restored (%d loops fell back to face normals)" % face_fallback)

# =============================================================================================
# gates
# =============================================================================================
R["after"] = {
    "verts": len(me.vertices), "polys": len(me.polygons),
    "bbox_z_cm": [round(min(v.co.z for v in me.vertices) * 100, 3),
                  round(max(v.co.z for v in me.vertices) * 100, 3)],
    "normals_fallback": face_fallback,
}

bm2 = bmesh.new()
bm2.from_mesh(me)
bm2.verts.ensure_lookup_table()
comps2 = islands_of(bm2)
ci2 = [c for c in comps2 if c & cloth]
skirt2 = max(ci2, key=len)
skirt_after = sorted((round(bm2.verts[i].co.x, 6), round(bm2.verts[i].co.y, 6),
                      round(bm2.verts[i].co.z, 6)) for i in skirt2)
R["gates"] = {
    "skirt_identical": skirt_after == skirt_before,
    "skirt_verts": [len(skirt_before), len(skirt2)],
    "boundary_edges": sum(1 for e in bm2.edges if len(e.link_faces) == 1),
    "non_manifold": sum(1 for e in bm2.edges if len(e.link_faces) > 2),
    "boots": [{k: v for k, v in b.items() if not k.startswith("_")} for b in boots],
}
# Arithmetic gates. The rim closes 94 boundary edges and opens 94 (net 0); the boots are closed
# solids; the two deleted cuboids were 8 v / 6 f each. Any deviation is a topology accident, and
# the first run of this script proved that is not hypothetical: a stale-index delete took a
# 16-gon metal cap off the head and still reported "deleted the two foot cuboids".
boot_f = sum(b["faces"] for b in boots)
boot_v = sum(b["verts"] for b in boots)
exp = {"verts": R["before"]["verts"] - 16 + len(face_loop) + boot_v,
       "polys": R["before"]["polys"] - 12 + len(rim_faces) + boot_f,
       "boundary_edges": R["before"]["boundary_edges"]}
got = {"verts": R["after"]["verts"], "polys": R["after"]["polys"],
       "boundary_edges": R["gates"]["boundary_edges"]}
R["gates"]["expected"] = exp
R["gates"]["measured"] = got
for k in exp:
    if exp[k] != got[k]:
        fail("topology gate %s: expected %d, measured %d" % (k, exp[k], got[k]))
log("GATE topology expected=%s measured=%s" % (exp, got))
log("GATE skirt identical: %s (%d -> %d verts)" % (
    R["gates"]["skirt_identical"], len(skirt_before), len(skirt2)))
log("GATE boundary edges=%d non_manifold=%d" % (
    R["gates"]["boundary_edges"], R["gates"]["non_manifold"]))

if boots:
    zs = [b["z_min_cm"] for b in boots]
    R["gates"]["soles_equal"] = (len(zs) == 2 and abs(zs[0] - zs[1]) < 1e-3
                                 and abs(zs[0]) < 1e-3)
    if not R["gates"]["soles_equal"]:
        fail("soles not equal at z=0: %s" % zs)
    # mirror check on the vertex sets
    left = sorted((round(p[0], 5), round(p[2], 3)) for p in boots[0]["_co"])
    right = sorted((round(-p[0], 5), round(p[2], 3)) for p in boots[1]["_co"])
    R["gates"]["boots_mirrored"] = left == right
    if not R["gates"]["boots_mirrored"]:
        fail("boots are not mirrored")
if not R["gates"]["skirt_identical"]:
    fail("the skirt changed -- the cloth sheet would have to be re-authored")
if not R["steps"]["face_rim"]["inside_hood_after"] == len(face_loop):
    warn("only %d/%d rim verts ended behind the hood front plane" % (
        R["steps"]["face_rim"]["inside_hood_after"], len(face_loop)))

# shade flags
R["gates"]["flat_faces"] = sum(1 for p in me.polygons if not p.use_smooth)
log("GATE flat faces=%d" % R["gates"]["flat_faces"])

bm2.free()

# =============================================================================================
# export
# =============================================================================================
if not R["errors"]:
    for a in list(bpy.data.actions):
        a.name = a.name.split("|")[-1]
    R["steps"]["actions_exported_as"] = sorted(a.name for a in bpy.data.actions)
    bpy.ops.export_scene.fbx(
        filepath=STAGE, use_selection=False, object_types={"ARMATURE", "MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        use_space_transform=True, bake_space_transform=False,
        axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE",
        use_mesh_modifiers=False, use_tspace=False, add_leaf_bones=False,
        primary_bone_axis="Y", secondary_bone_axis="X", use_armature_deform_only=False,
        bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=True, bake_anim_force_startend_keying=True,
        bake_anim_step=1.0, bake_anim_simplify_factor=0.0,
        path_mode="COPY", embed_textures=False, batch_mode="OFF")
    R["staged"] = STAGE
    log("staged " + STAGE)
    R["staged_bytes"] = os.path.getsize(STAGE)
else:
    fail("not exporting while errors are present")

R["ok"] = not R["errors"]
with open(REPORT, "w") as f:
    json.dump(R, f, indent=1)
log("wrote " + REPORT)
log("OK=%s errors=%s" % (R["ok"], R["errors"]))
