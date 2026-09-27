# fix_hood_apex.py  -- headless Blender geometry repair for GN_Endo hood apex.
# usage: blender --background --factory-startup --python fix_hood_apex.py -- <stage>
# stages: recon | fix
# NEVER writes to GN_Endo_v44.blend. Output -> GN_Endo_v45_ClothFixed.blend

import bpy, bmesh, sys, os, math, json
from mathutils import Vector

SRC = r"E:\GNight\Art\WIP\GN_Endo_v44.blend"
DST = r"E:\GNight\Art\WIP\GN_Endo_v45_ClothFixed.blend"
OUTDIR = r"E:\GNight\Art\WIP\out"
PREVIEW = r"E:\GNight\_staging\preview"

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STAGE = argv[0] if argv else "recon"
R = []
def p(s=""):
    for ln in str(s).split("\n"):
        R.append(ln)
        print("## " + ln, flush=True)

# ---------------------------------------------------------------- topology ---
def edge_face_index(mesh):
    """edge key -> list of polygon indices. Manual (no bpy API dependency)."""
    m = {}
    verts = mesh.vertices
    for pi, poly in enumerate(mesh.polygons):
        vs = poly.vertices
        n = len(vs)
        for i in range(n):
            a, b = vs[i], vs[(i + 1) % n]
            m.setdefault((a, b) if a < b else (b, a), []).append(pi)
    return m

def census(mesh):
    """boundary / wire / non-manifold edge + ordered boundary loop vertex counts."""
    efi = edge_face_index(mesh)
    boundary, wire, nonman = [], [], []
    for e in mesh.edges:
        k = (min(e.vertices), max(e.vertices))
        n = len(efi.get(k, ()))
        if n == 1:
            boundary.append(k)
        elif n == 0:
            wire.append(k)
        elif n > 2:
            nonman.append(k)
    # order boundary edges into loops
    adj = {}
    for a, b in boundary:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    seen, loops = set(), []
    for start in list(adj.keys()):
        if start in seen:
            continue
        loop, cur, prev = [], start, None
        while True:
            seen.add(cur)
            loop.append(cur)
            nxts = [v for v in adj[cur] if v != prev]
            if not nxts:
                break
            nxt = nxts[0]
            if nxt == start or nxt in seen:
                break
            prev, cur = cur, nxt
        loops.append(loop)
    return boundary, wire, nonman, loops, efi

def uv_report(mesh):
    if not mesh.uv_layers:
        return "no-uv-layer", 0, 0
    lname = mesh.uv_layers.active.name
    n = len(mesh.loops)
    have = 0
    uniq = set()
    for lp in mesh.loops:
        uv = mesh.uv_layers[lname].data[lp.index].uv
        have += 1
        uniq.add((round(uv[0], 6), round(uv[1], 6)))
    # per-face: every loop has a non-zero uv written?
    faces_ok = 0
    for poly in mesh.polygons:
        good = True
        for li in poly.loop_indices:
            uv = mesh.uv_layers[lname].data[li].uv
            if uv[0] == 0.0 and uv[1] == 0.0:
                good = False
        if good:
            faces_ok += 1
    return lname, have, faces_ok, len(uniq)

def obj_report(o):
    d = "  no mesh data"
    if o.type == "MESH":
        me = o.data
        uvr = uv_report(me)
        vgs = {g.index: (g.name, len([v for v in me.vertices
                                      if any(gd.group == g.index and gd.weight > 0.0
                                             for gd in v.groups)]))
               for g in o.vertex_groups}
        mods = [(m.name, m.type) for m in o.modifiers]
        d = ("  verts=%d edges=%d faces=%d\n"
             "  uv=%s\n"
             "  vgroups=%s\n"
             "  mods=%s\n"
             "  mats=%s\n"
             "  parent=%s  vgroups_total=%d"
             % (len(me.vertices), len(me.edges), len(me.polygons),
                uvr, vgs, mods,
                [m.name if m else None for m in o.data.materials],
                o.parent.name if o.parent else None, len(o.vertex_groups)))
    return d

# ---- region helpers: cloth is identified by MATERIAL SLOT, not object name ----
def slot_of(obj, matname):
    for i, m in enumerate(obj.data.materials):
        if m and m.name == matname:
            return i
    return None

def region_faces(obj, slot):
    return [poly for poly in obj.data.polygons if poly.material_index == slot]

def region_verts(obj, slot):
    s = set()
    for poly in obj.data.polygons:
        if poly.material_index == slot:
            s.update(poly.vertices)
    return sorted(s)

def region_census(obj, slot):
    """Boundary/non-manifold census restricted to one material slot.
    An edge is a region boundary when the faces around it include
    (a) exactly one face of the region, or (b) one face of the region plus
    faces from other slots -- the region is open there either way."""
    me = obj.data
    efi = edge_face_index(me)
    inreg = set(p.index for p in me.polygons if p.material_index == slot)
    boundary, nonman = [], []
    for e in me.edges:
        k = (min(e.vertices), max(e.vertices))
        faces = efi.get(k, ())
        nreg = sum(1 for f in faces if f in inreg)
        if nreg == 1:
            boundary.append(k)
        elif nreg > 2:
            nonman.append(k)
    adj = {}
    for a, b in boundary:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    seen, loops = set(), []
    for start in sorted(adj.keys()):
        if start in seen:
            continue
        loop, cur, prev = [], start, None
        while True:
            seen.add(cur)
            loop.append(cur)
            nxts = [v for v in adj[cur] if v != prev]
            if not nxts:
                break
            nxt = nxts[0]
            if nxt == start or nxt in seen:
                break
            prev, cur = cur, nxt
        loops.append(loop)
    return boundary, nonman, loops

def loop_stats(obj, loop):
    vs = [obj.data.vertices[v].co for v in loop]
    L = 0.0
    for j in range(len(loop)):
        L += (vs[j] - vs[(j + 1) % len(loop)]).length
    return (len(loop),
            min(v.x for v in vs), max(v.x for v in vs),
            min(v.y for v in vs), max(v.y for v in vs),
            min(v.z for v in vs), max(v.z for v in vs), L)


# ------------------------------------------------------------------- load ----
p("BLENDER %s" % bpy.app.version_string)
p("SRC exists: %s size=%s" % (os.path.exists(SRC),
                               os.path.getsize(SRC) if os.path.exists(SRC) else -1))
bpy.ops.wm.open_mainfile(filepath=SRC)
p("opened: %s" % bpy.data.filepath)
p("scene: %s  frame=%d  objects=%d" % (bpy.context.scene.name,
                                       bpy.context.scene.frame_current,
                                       len(bpy.data.objects)))
p("")

p("=== OBJECTS ===")
arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
p("armatures: %d  meshes: %d  other: %d"
  % (len(arms), len(meshes), len(bpy.data.objects) - len(arms) - len(meshes)))
for o in sorted(bpy.data.objects, key=lambda x: x.name):
    p("%-28s type=%-9s hide_viewport=%s" % (o.name, o.type, o.hide_viewport))
    p(obj_report(o))
p("")

p("=== ARMATURES ===")
for a in arms:
    p("armature '%s'  bones=%d  pose_bones=%d" % (a.name, len(a.data.bones), len(a.pose.bones)))
    p("  bones: %s" % ", ".join(b.name for b in a.data.bones))
    p("  bone count = %d" % len(a.data.bones))
    p("  display='%s' scale=%.4f" % (a.data.display_type, a.scale[0]))
p("")

MAIN = None
for o in bpy.data.objects:
    if o.type == "MESH":
        MAIN = o
        break

p("=== PER-MATERIAL BREAKDOWN (object %s) ===" % MAIN.name)
for i, m in enumerate(MAIN.data.materials):
    fs = [poly for poly in MAIN.data.polygons if poly.material_index == i]
    vv = set()
    ok = 0
    uv = MAIN.data.uv_layers.active
    for poly in fs:
        vv.update(poly.vertices)
        if all(uv.data[li].uv[0] != 0.0 or uv.data[li].uv[1] != 0.0 for li in poly.loop_indices):
            ok += 1
    zs = [MAIN.data.vertices[v].co.z for v in vv]
    ys = [MAIN.data.vertices[v].co.y for v in vv]
    p("slot %d %-10s faces=%-6d verts=%-6d faces_with_full_uv=%-6d z[%.4f..%.4f] y[%.4f..%.4f]"
      % (i, m.name if m else None, len(fs), len(vv), ok,
         min(zs) if zs else 0, max(zs) if zs else 0,
         min(ys) if ys else 0, max(ys) if ys else 0))
p("")

p("=== REGION BOUNDARY CENSUS PER MATERIAL SLOT ===")
for i, m in enumerate(MAIN.data.materials):
    b, nm, loops = region_census(MAIN, i)
    p("-- slot %d %s : boundary_edges=%d  nonmanifold=%d  loops=%d  sizes=%s"
      % (i, m.name if m else None, len(b), len(nm), len(loops),
         sorted((len(l) for l in loops), reverse=True)))
p("")

p("=== CLOTH SLOT BOUNDARY LOOPS IN DETAIL (GN_Cloth) ===")
CLOTH = slot_of(MAIN, "GN_Cloth")
cv = region_verts(MAIN, CLOTH)
cfaces = region_faces(MAIN, CLOTH)
p("cloth verts=%d faces=%d" % (len(cv), len(cfaces)))
b, nm, loops = region_census(MAIN, CLOTH)
for i, l in enumerate(loops):
    n, x0, x1, y0, y1, z0, z1, L = loop_stats(MAIN, l)
    p("loop[%2d] verts=%-4d x[% .4f..% .4f] y[% .4f..% .4f] z[% .4f..% .4f] perim=%.4fm  idx[0..4]=%s"
      % (i, n, x0, x1, y0, y1, z0, z1, L, l[:5]))
p("")

p("=== APEX MEASUREMENT (cloth region) ===")
zmax = max(MAIN.data.vertices[v].co.z for v in cv)
p("cloth zmax=%.6f  (scene zmax=%.6f)" % (zmax, max(v.co.z for v in MAIN.data.vertices)))
top = sorted(cv, key=lambda v: -MAIN.data.vertices[v].co.z)[:30]
p("top 30 cloth verts by Z:")
for v in top:
    co = MAIN.data.vertices[v].co
    p("   idx=%-6d (% .6f, % .6f, % .6f)" % (v, co.x, co.y, co.z))

neg = [v for v in cv if MAIN.data.vertices[v].co.x < 0]
pos = [v for v in cv if MAIN.data.vertices[v].co.x >= 0]
n_hi = max(neg, key=lambda v: MAIN.data.vertices[v].co.z)
p_hi = max(pos, key=lambda v: MAIN.data.vertices[v].co.z)
d = (MAIN.data.vertices[n_hi].co - MAIN.data.vertices[p_hi].co)
p("peak(-X) idx=%-6d (% .6f, % .6f, % .6f)" %
  (n_hi, MAIN.data.vertices[n_hi].co.x, MAIN.data.vertices[n_hi].co.y, MAIN.data.vertices[n_hi].co.z))
p("peak(+X) idx=%-6d (% .6f, % .6f, % .6f)" %
  (p_hi, MAIN.data.vertices[p_hi].co.x, MAIN.data.vertices[p_hi].co.y, MAIN.data.vertices[p_hi].co.z))
p(">>> PEAK-TO-PEAK  dist=%.6f m  dx=%.6f  dy=%.6f  dz=%.6f" % (d.length, d.x, d.y, d.z))

# closest pair inside the apex cap
for cap_h in (0.02, 0.04, 0.08):
    cap = [v for v in cv if MAIN.data.vertices[v].co.z > zmax - cap_h]
    best = None
    for i in range(len(cap)):
        for j in range(i + 1, len(cap)):
            dd = (MAIN.data.vertices[cap[i]].co - MAIN.data.vertices[cap[j]].co).length
            if best is None or dd < best[0]:
                best = (dd, cap[i], cap[j])
    if best:
        p("cap(%.0fcm) n=%-4d closest pair d=%.6f  idx %d %s  <->  idx %d %s"
          % (cap_h * 100, len(cap), best[0], best[1],
             tuple(round(c, 6) for c in MAIN.data.vertices[best[1]].co), best[2],
             tuple(round(c, 6) for c in MAIN.data.vertices[best[2]].co)))

# near-coincident vertex pairs near the apex -> doubled-vertex / degenerate test
p("near-coincident pair histogram, cloth region, z > zmax-0.12 (double-vertex test):")
cand = [v for v in cv if MAIN.data.vertices[v].co.z > zmax - 0.12]
p("   candidate verts = %d" % len(cand))
import collections
hist = collections.Counter()
pairs_tight = []
for i in range(len(cand)):
    a = MAIN.data.vertices[cand[i]].co
    for j in range(i + 1, len(cand)):
        dd = (a - MAIN.data.vertices[cand[j]].co).length
        for thr in (0.00002, 0.00005, 0.0001, 0.0002, 0.0005, 0.001, 0.0015):
            if dd < thr:
                hist[thr] += 1
        if dd < 0.0001:
            pairs_tight.append((dd, cand[i], cand[j]))
for thr in (0.00002, 0.00005, 0.0001, 0.0002, 0.0005, 0.001, 0.0015):
    p("   pairs < %-8.5f m : %d" % (thr, hist[thr]))
p("   exact-ish doubles (<0.1mm) = %d" % len(pairs_tight))
for dd, i1, i2 in pairs_tight[:12]:
    p("      DUP %.8f  idx %-6d %s <-> idx %-6d %s"
      % (dd, i1, tuple(round(c, 6) for c in MAIN.data.vertices[i1].co), i2,
         tuple(round(c, 6) for c in MAIN.data.vertices[i2].co)))
p("")

# which boundary loop contains the apex verts
p("apex verts -> boundary loop membership:")
apexset = set(top[:8])
for i, l in enumerate(loops):
    hit = apexset & set(l)
    if hit:
        n, x0, x1, y0, y1, z0, z1, L = loop_stats(MAIN, l)
        p("   loop[%d] verts=%d z[%.4f..%.4f] contains %d of the top-8 cloth verts %s"
          % (i, n, z0, z1, len(hit), sorted(hit)))
p("")

p("=== APEX FACE ADJACENCY (decisive: is the V bridged or open?) ===")
me = MAIN.data
# edge -> faces over the WHOLE mesh
efi_all = edge_face_index(me)
v2e = {}
for e in me.edges:
    a, b = e.vertices
    v2e.setdefault(a, []).append((min(a, b), max(a, b)))
    v2e.setdefault(b, []).append((min(a, b), max(a, b)))
for vi in (n_hi, p_hi, top[0], top[17]):
    v = me.vertices[vi]
    p("vert %d %s : linked edges=%d" % (vi, tuple(round(c, 6) for c in v.co), len(v2e.get(vi, []))))
    for k in v2e.get(vi, []):
        f = efi_all.get(k, ())
        p("   edge %s -> %d face(s) %s" % (k, len(f), f))
# is there ANY face containing both peaks?
both = [poly.index for poly in me.polygons
        if n_hi in poly.vertices and p_hi in poly.vertices]
p("faces containing BOTH apex peaks: %d  %s" % (len(both), both))
# faces whose bbox spans the gap (x from <0 to >0) above z=1.86
span = []
for poly in me.polygons:
    if poly.material_index != CLOTH:
        continue
    xs_ = [me.vertices[v].co.x for v in poly.vertices]
    zs_ = [me.vertices[v].co.z for v in poly.vertices]
    if min(xs_) < -0.005 < 0.005 < max(xs_) and min(zs_) > 1.85:
        span.append(poly.index)
p("cloth faces spanning x=0 above z=1.85 : %d  %s" % (len(span), span[:20]))
# what is the max z of any vertex with |x| < 0.005 ?
mid = [v.index for v in me.vertices if abs(v.co.x) < 0.005 and v.co.z > 1.80]
p("verts with |x|<0.005 and z>1.80 : %d" % len(mid))
for v in sorted(mid, key=lambda i: -me.vertices[i].co.z)[:12]:
    p("   idx=%-6d (% .6f, % .6f, % .6f)" % (v, me.vertices[v].co.x, me.vertices[v].co.y, me.vertices[v].co.z))
# vertex-group weights at the two peaks
def wreport(vi):
    o = []
    for g in MAIN.vertex_groups:
        for gd in me.vertices[vi].groups:
            if gd.group == g.index and gd.weight > 0.0:
                o.append("%s=%.4f" % (g.name, gd.weight))
    return ", ".join(o) if o else "<none>"
for vi in (n_hi, p_hi):
    p("weights @vert %d : %s" % (vi, wreport(vi)))
p("")

p("=== BOUNDS (before) ===")
def bbox(idxs):
    co = [MAIN.data.vertices[v].co for v in idxs]
    return ("x[%.6f..%.6f] y[%.6f..%.6f] z[%.6f..%.6f]"
            % (min(c.x for c in co), max(c.x for c in co),
               min(c.y for c in co), max(c.y for c in co),
               min(c.z for c in co), max(c.z for c in co)))
p("ALL   " + bbox(list(range(len(MAIN.data.vertices)))))
p("CLOTH " + bbox(cv))
p("FACE  " + bbox(slot_of and [v for f in cfaces for v in f.vertices]))
p("RECON-DONE")



# =============================================================================
#  STAGE 2 : PROBE  -- decisive hole-vs-crease test (ray cast + red backdrop)
# =============================================================================
SHOTCAM = bpy.data.objects.get("GN_ShotCam")
p("")
p("=== PROBE ===")
APEX = Vector(((MAIN.data.vertices[n_hi].co.x + MAIN.data.vertices[p_hi].co.x) * 0.5,
               (MAIN.data.vertices[n_hi].co.y + MAIN.data.vertices[p_hi].co.y) * 0.5,
               (MAIN.data.vertices[n_hi].co.z + MAIN.data.vertices[p_hi].co.z) * 0.5))
p("apex midpoint = (%.6f, %.6f, %.6f)" % (APEX.x, APEX.y, APEX.z))
if SHOTCAM:
    mw = SHOTCAM.matrix_world
    p("GN_ShotCam loc=%s rot(deg)=%s lens=%.1f"
      % (tuple(round(c, 4) for c in mw.translation),
         tuple(round(math.degrees(c), 2) for c in mw.to_euler()),
         SHOTCAM.data.lens))
    VIEW_DIR = (mw.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()
else:
    VIEW_DIR = Vector((0.0, -1.0, -0.12)).normalized()
p("view dir (from ShotCam) = (%.4f, %.4f, %.4f)" % (VIEW_DIR.x, VIEW_DIR.y, VIEW_DIR.z))

p("")
p("--- valley profile: max cloth z per x-slice (is the V a hole or a crease?) ---")
for i in range(-12, 11):
    xi = i * 0.0025
    sel = [v for v in cv if abs(MAIN.data.vertices[v].co.x - xi) < 0.0013]
    if sel:
        zb = max(MAIN.data.vertices[v].co.z for v in sel)
        p("   x=% .4f  n=%-4d  zmax=%.6f   depth_below_apex=%.2f mm" %
          (xi, len(sel), zb, (zmax - zb) * 1000.0))
    else:
        p("   x=% .4f  n=0" % xi)

p("")
p("--- RAY CAST through the apex from the camera side (-Y) ---")
dg = bpy.context.evaluated_depsgraph_get()
def ray_hits(origin, direction, limit=12):
    o = Vector(origin); d = Vector(direction).normalized()
    out = []
    for _ in range(limit):
        r = bpy.context.scene.ray_cast(dg, o, d)
        if not r[0]:
            break
        hit, loc, nrm, idx, obj, _m = r
        out.append((obj.name, idx, tuple(round(c, 5) for c in loc)))
        o = Vector(loc) + d * 0.0004
    return out

tot = miss = 0
per_ray_miss = 0
grid_report = []
NX, NZ = 25, 25
for ix in range(NX):
    row = []
    for iz in range(NZ):
        x = APEX.x + (ix - (NX - 1) / 2.0) * 0.0030
        z = APEX.z + (iz - (NZ - 1) / 2.0) * 0.0012 - 0.004
        o = (x, APEX.y - 0.30, z)
        hs = ray_hits(o, (0.0, 1.0, 0.0))
        tot += 1
        if not hs:
            miss += 1
            per_ray_miss += 1
            row.append("....")
        else:
            nm, fidx, loc = hs[0]
            mi = MAIN.data.polygons[fidx].material_index if fidx < len(MAIN.data.polygons) else -1
            row.append("C" if mi == CLOTH else ("M" if mi == 1 else ("F" if mi == 0 else "?")))
    grid_report.append("".join(row))
p("   ray grid %dx%d = %d rays aimed at the hood apex; C=cloth M=metal F=face .=NOTHING (real hole)"
  % (NX, NZ, tot))
p("   (rows = x ascending left->right, cols = z ascending top->bottom, z from %.4f to %.4f)"
  % (APEX.z + ((NZ - 1) / 2.0) * 0.0012 - 0.004, APEX.z - ((NZ - 1) / 2.0) * 0.0012 - 0.004))
for r in grid_report:
    p("   " + r)
p("   >>> RAYS THAT HIT NOTHING (through-holes): %d / %d" % (miss, tot))
samp = ray_hits((APEX.x + 0.004, APEX.y - 0.30, APEX.z - 0.004), (0.0, 1.0, 0.0))
p("   sample ray at apex centre: %d hit(s): %s" % (len(samp), samp))

p("")
p("--- edge length stats, cloth faces above z=1.84 (apex neighbourhood) ---")
els = []
for poly in MAIN.data.polygons:
    if poly.material_index != CLOTH:
        continue
    vs = poly.vertices
    if min(MAIN.data.vertices[v].co.z for v in vs) < 1.84:
        continue
    for i in range(len(vs)):
        a = MAIN.data.vertices[vs[i]].co
        b = MAIN.data.vertices[vs[(i + 1) % len(vs)]].co
        els.append((a - b).length)
els.sort()
p("   edges=%d  min=%.8f  p01=%.8f  p05=%.8f  median=%.8f  max=%.8f"
  % (len(els), els[0], els[len(els) // 100], els[len(els) // 20], els[len(els) // 2], els[-1]))
for thr in (0.0001, 0.00015, 0.0002, 0.0003, 0.0005, 0.001):
    p("   edges shorter than %.5f m : %d" % (thr, sum(1 for e in els if e < thr)))
p("")
p("--- degenerate edge census (whole cloth region) ---")
me2 = MAIN.data
selfloops = []
oneface = []
for e in me2.edges:
    a, b = e.vertices
    if a == b:
        selfloops.append(a)
for k, f in edge_face_index(me2).items():
    if len(f) == 1:
        mi = [me2.polygons[i].material_index for i in f]
        if CLOTH in mi:
            oneface.append((k, f, mi))
p("   self-loop edges (a==b): %d  verts=%s" % (len(selfloops), selfloops[:20]))
p("   cloth faces with a 1-face edge: %d" % len(oneface))
tiny = [(k, f) for k, f, mi in oneface
        if (me2.vertices[k[0]].co - me2.vertices[k[1]].co).length < 0.02]
p("   ...of which the free edge is < 2 cm long (sliver flaps): %d" % len(tiny))

p("")
p("--- PARITY RAY TEST: 625 camera rays, count cloth intersections ---")
CAMP = Vector((0.0, -2.5, 1.62))
def cloth_hits_from_cam(target):
    o = CAMP.copy()
    d = (Vector(target) - CAMP).normalized()
    n = 0
    for _ in range(24):
        r = bpy.context.scene.ray_cast(dg, o, d)
        if not r[0]:
            break
        if r[1].z > 1.80 and r[4] and r[4].name == MAIN.name:
            fi = r[3]
            if fi < len(me2.polygons) and me2.polygons[fi].material_index == CLOTH:
                n += 1
        o = Vector(r[1]) + d * 0.00002
    return n
PX, PZ = 25, 25
odd = even0 = even2 = 0
rows = []
for ix in range(PX):
    row = []
    for iz in range(PZ):
        x = APEX.x + (ix - (PX - 1) / 2.0) * 0.0026
        z = 1.8956 + (iz - (PZ - 1) / 2.0) * 0.0011 - 0.008
        n = cloth_hits_from_cam((x, APEX.y, z))
        if n == 0:
            even0 += 1; row.append("0")
        elif n % 2 == 1:
            odd += 1; row.append("O")
        else:
            even2 += 1; row.append("e")
    rows.append("".join(row))
p("   target window x[%.4f..%.4f] z[%.4f..%.4f], camera at %s"
  % (APEX.x - 12 * 0.0026, APEX.x + 12 * 0.0026, 1.8956 - 8 * 0.0011, 1.8956 + 4 * 0.0011, tuple(CAMP)))
p("   0 = ray sees NO cloth at all (through-hole / sky)")
p("   e = even number of cloth crossings (closed shell, correct)")
p("   O = ODD number of cloth crossings (unbalanced -> open boundary!)")
for r in rows:
    p("   " + r)
p("   >>> 0=%d  e=%d  O=%d   (total %d)" % (even0, even2, odd, even0 + even2 + odd))

# ------------------------------------------------------------------ render ---
def make_apex_render(path, tag, dist=0.24, lens=85.0):
    """Airtight hole detector: a VERTICAL red card behind the hood whose ray
    visibility is CAMERA-ONLY. It therefore contributes ZERO light, so any red
    pixel in the image is literal line of sight through a hole."""
    scn = bpy.context.scene
    bd_name = "GN_LOSCard"
    if bd_name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[bd_name], do_unlink=True)
    # vertical card in the XZ plane, 0.30 m behind the apex, facing -Y
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=1, y_subdivisions=1,
                                    size=0.6, location=(APEX.x, APEX.y + 0.30, APEX.z))
    bd = bpy.context.active_object
    bd.name = bd_name
    bd.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    m = bpy.data.materials.new("GN_LOSRed")
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        if nd.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(nd)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (1.0, 0.0, 0.0, 1.0)
    em.inputs[1].default_value = 1.0
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs[0])
    bd.data.materials.append(m)
    # camera rays ONLY: invisible to diffuse/glossy/transmission/shadow/volume
    for attr in ("visible_diffuse", "visible_glossy", "visible_transmission",
                 "visible_volume_scatter", "visible_shadow"):
        if hasattr(bd, attr):
            setattr(bd, attr, False)
    p("   LOS card at y=%.4f  camera-only visibility: %s"
      % (bd.location.y, {a: getattr(bd, a, "n/a") for a in
                         ("visible_diffuse", "visible_glossy", "visible_shadow")}))

    cam_name = "GN_ApexCam"
    if cam_name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[cam_name], do_unlink=True)
    cd = bpy.data.cameras.new(cam_name)
    cd.lens = lens
    cd.clip_start = 0.005
    cd.clip_end = 100.0
    cam = bpy.data.objects.new(cam_name, cd)
    scn.collection.objects.link(cam)
    cam.location = APEX - VIEW_DIR * dist
    cam.rotation_euler = (APEX - cam.location).to_track_quat("-Z", "Y").to_euler()
    scn.camera = cam
    p("   apex cam at %s  lens=%.0f  dist=%.3f -> covers %.4f m"
      % (tuple(round(c, 4) for c in cam.location), lens, dist,
         2.0 * dist * (18.0 / lens)))

    for ln in ("GN_PROBE_KEY", "GN_PROBE_FILL", "GN_PROBE_RIM"):
        if ln in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[ln], do_unlink=True)
    def add_light(name, kind, loc, energy, size, aim):
        d = bpy.data.lights.new(name, kind)
        d.energy = energy
        if kind == "AREA":
            d.size = size
        o = bpy.data.objects.new(name, d)
        scn.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return o
    add_light("GN_PROBE_KEY", "AREA", APEX + Vector((-0.35, -0.45, 0.40)), 90.0, 0.6, APEX)
    add_light("GN_PROBE_FILL", "AREA", APEX + Vector((0.45, -0.40, 0.05)), 45.0, 0.8, APEX)
    add_light("GN_PROBE_RIM", "AREA", APEX + Vector((0.05, 0.35, 0.45)), 60.0, 0.5, APEX)
    w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    scn.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.02, 0.022, 0.026, 1.0)
    bg.inputs[1].default_value = 1.0
    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = 64
    scn.cycles.use_denoising = True
    scn.render.resolution_x = 1000
    scn.render.resolution_y = 1000
    scn.render.resolution_percentage = 100
    scn.render.film_transparent = False
    scn.render.image_settings.file_format = "PNG"
    scn.render.image_settings.color_mode = "RGB"
    scn.view_settings.view_transform = "Standard"
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)
    p("   rendered %s -> %s" % (tag, path))
    return cam

def aim_cam(cam, aim, dist, view_dir):
    cam.location = Vector(aim) - Vector(view_dir).normalized() * dist
    cam.rotation_euler = (Vector(aim) - cam.location).to_track_quat("-Z", "Y").to_euler()

os.makedirs(PREVIEW, exist_ok=True)
p("")
p("--- APEX-REGION FACE TOPOLOGY (z > 1.885) ---")
hi = [poly for poly in MAIN.data.polygons
      if poly.material_index == CLOTH
      and min(MAIN.data.vertices[v].co.z for v in poly.vertices) > 1.885]
p("   cloth faces entirely above z=1.885 : %d" % len(hi))
allhi = [poly for poly in MAIN.data.polygons
         if poly.material_index == CLOTH
         and max(MAIN.data.vertices[v].co.z for v in poly.vertices) > 1.885]
p("   cloth faces touching z>1.885        : %d" % len(allhi))
for poly in allhi[:40]:
    vs = poly.vertices
    p("   f%-6d n=%d  %s" % (poly.index, len(vs),
      "  ".join("%d(%.4f,%.4f,%.4f)" % (v, MAIN.data.vertices[v].co.x,
              MAIN.data.vertices[v].co.y, MAIN.data.vertices[v].co.z) for v in vs)))
p("")
p("--- where does the hood surface sit at x=0 (the slot) as a function of y? ---")
for yv in [0.00, 0.02, 0.04, 0.05, 0.06, 0.08, 0.10, 0.14, 0.18, 0.22, 0.25]:
    sel = [v for v in cv if abs(MAIN.data.vertices[v].co.x) < 0.004
           and abs(MAIN.data.vertices[v].co.y - yv) < 0.006]
    if sel:
        p("   y=% .3f  n=%-4d  zmax=%.6f" %
          (yv, len(sel), max(MAIN.data.vertices[v].co.z for v in sel)))
    else:
        p("   y=% .3f  n=0" % yv)

p("")
p("--- BEFORE RENDERS (camera-only red LOS card: red == literal see-through) ---")
make_apex_render(os.path.join(PREVIEW, "apex_before.png"), "BEFORE front-level", dist=0.24)
_cam = bpy.data.objects["GN_ApexCam"]
aim_cam(_cam, APEX, 0.24, Vector((0.0, 1.0, -0.0082)))
bpy.context.scene.render.filepath = os.path.join(PREVIEW, "apex_before_top35.png")
bpy.ops.render.render(write_still=True)
p("   rendered BEFORE top35 -> %s" % bpy.context.scene.render.filepath)
aim_cam(_cam, APEX, 0.24, Vector((0.0, 1.0, -0.62)))
bpy.context.scene.render.filepath = os.path.join(PREVIEW, "apex_before_top35.png")
bpy.ops.render.render(write_still=True)
p("   rendered BEFORE looking-down-35deg -> %s" % bpy.context.scene.render.filepath)
aim_cam(_cam, APEX, 0.24, Vector((0.0, -1.0, -0.0082)))
bpy.context.scene.render.filepath = os.path.join(PREVIEW, "apex_before_rear.png")
bpy.ops.render.render(write_still=True)
p("   rendered BEFORE from BEHIND -> %s" % bpy.context.scene.render.filepath)
aim_cam(_cam, APEX, 0.24, VIEW_DIR)
bpy.context.scene.render.filepath = os.path.join(PREVIEW, "apex_before.png")
p("PROBE-DONE")


# =============================================================================
#  STAGE 3 : FIX
# =============================================================================
def call_op(op, **kw):
    valid = {pr.identifier for pr in op.get_rna_type().properties}
    bad = sorted(k for k in kw if k not in valid)
    if bad:
        p("   [operator dropped unsupported kwargs: %s]" % bad)
    return op(**{k: v for k, v in kw.items() if k in valid})

def vg_counts(ob):
    d = {}
    for g in ob.vertex_groups:
        n = 0
        for v in ob.data.vertices:
            for gd in v.groups:
                if gd.group == g.index and gd.weight > 0.0:
                    n += 1
                    break
        d[g.name] = n
    return d

def mesh_stats(ob):
    me = ob.data
    co = [v.co for v in me.vertices]
    return (len(me.vertices), len(me.edges), len(me.polygons),
            min(c.x for c in co), max(c.x for c in co),
            min(c.y for c in co), max(c.y for c in co),
            min(c.z for c in co), max(c.z for c in co))

if STAGE == "fix":
    p("")
    p("################  FIX ################")
    B_V, B_E, B_F, BX0, BX1, BY0, BY1, BZ0, BZ1 = mesh_stats(MAIN)
    vgB = vg_counts(MAIN)
    p("BEFORE  v=%d e=%d f=%d  x[%.6f..%.6f] y[%.6f..%.6f] z[%.6f..%.6f]"
      % (B_V, B_E, B_F, BX0, BX1, BY0, BY1, BZ0, BZ1))
    p("BEFORE  vgroups head=%d jaw=%d pelvis=%d total_groups=%d"
      % (vgB.get("head", 0), vgB.get("jaw", 0), vgB.get("pelvis", 0), len(vgB)))
    b_B, b_nm_B, loops_B = region_census(MAIN, CLOTH)
    p("BEFORE  cloth boundary_edges=%d nonmanifold=%d loops=%d" % (len(b_B), len(b_nm_B), len(loops_B)))
    zmax_before = BZ1

    # ---------------- FIX 1: weld near-coincident cloth verts at the apex ----
    p("")
    p("--- FIX 1: remove_doubles dist=0.0001 m, cloth verts with z>1.84 only ---")
    bm = bmesh.new()
    bm.from_mesh(MAIN.data)
    cloth_v = set()
    for f in bm.faces:
        if f.material_index == CLOTH:
            cloth_v.update(f.verts)
    cap = [v for v in cloth_v if v.co.z > 1.84]
    p("   candidate cloth verts above z=1.84 : %d" % len(cap))
    n0v, n0f, n0e = len(bm.verts), len(bm.faces), len(bm.edges)
    res = bmesh.ops.remove_doubles(bm, verts=cap, dist=0.0001) or {}
    tm = res.get("targetmap") or {}
    nmerge = sum(1 for k, v in tm.items() if k != v)
    p("   targetmap entries=%d  merged-away=%d" % (len(tm), nmerge))
    p("   bmesh before v=%d e=%d f=%d" % (n0v, n0e, n0f))
    p("   bmesh after  v=%d e=%d f=%d" % (len(bm.verts), len(bm.edges), len(bm.faces)))
    bm.to_mesh(MAIN.data)
    bm.free()
    MAIN.data.update()
    p("   welded %d vertices, %d faces removed" % (n0v - B_V, n0f - B_F))

    # ---------------- FIX 2: cloth UVs (currently ZERO) --------------------
    # NOTE: we deliberately NEVER enter edit mode here. A mode round-trip
    # invalidates the Python UVData reference taken before it, so writes land in
    # a detached block and a naive self-check then "confirms" the bogus write.
    # Everything below re-fetches me/uv from MAIN.data after every operation and
    # the final check is re-done from a freshly fetched reference.
    p("")
    p("--- FIX 2: generate real per-face UVs for the cloth (slot %d) ---" % CLOTH)
    if bpy.context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    def fresh_uv():
        m2 = MAIN.data
        return m2, m2.uv_layers.active
    def uv_coverage2(m2, u2):
        ok = 0
        uniq = set()
        for poly in m2.polygons:
            good = True
            for li in poly.loop_indices:
                c = u2.data[li].uv
                uniq.add((round(c[0], 6), round(c[1], 6)))
                if c[0] == 0.0 and c[1] == 0.0:
                    good = False
            if good:
                ok += 1
        return ok, len(uniq)
    me, uv = fresh_uv()
    c0, u0 = uv_coverage2(me, uv)
    p("   uv before: faces_with_full_uv=%d/%d distinct_uv=%d" % (c0, len(me.polygons), u0))
    faceUVbefore = {poly.index: [tuple(uv.data[li].uv) for li in poly.loop_indices]
                    for poly in me.polygons if poly.material_index != CLOTH}
    zs = [v.co.z for v in me.vertices]
    z0, z1 = min(zs), max(zs)
    mode = "none"
    c0b, _ = uv_coverage2(*fresh_uv())
    if c0b < len(me.polygons):
        me, uv = fresh_uv()
        written = 0
        for poly in me.polygons:
            if poly.material_index != CLOTH:
                continue
            for li in poly.loop_indices:
                c = me.vertices[me.loops[li].vertex_index].co
                uv.data[li].uv = (math.atan2(c.x, c.y) / (2.0 * math.pi) + 0.5,
                                  (c.z - z0) / (z1 - z0))
                written += 1
        MAIN.data.update()
        mode = "analytic-cylindrical (cloth only)"
        p("   wrote %d loop UVs, mode=%s" % (written, mode))
    else:
        mode = "already complete"
    # RESTORE every non-cloth loop UV from the pre-work snapshot so the
    # MediaPipe face-mask unwrap can never be disturbed.
    me, uv = fresh_uv()
    restored = 0
    for poly in me.polygons:
        if poly.material_index == CLOTH:
            continue
        snap = faceUVbefore.get(poly.index)
        if not snap:
            continue
        for k, li in enumerate(poly.loop_indices):
            want = snap[k]
            cur = uv.data[li].uv
            if abs(cur[0] - want[0]) > 1e-9 or abs(cur[1] - want[1]) > 1e-9:
                uv.data[li].uv = want
                restored += 1
    MAIN.data.update()
    me, uv = fresh_uv()
    bad = 0
    for poly in me.polygons:
        if poly.material_index == CLOTH:
            continue
        now = [tuple(uv.data[li].uv) for li in poly.loop_indices]
        if faceUVbefore.get(poly.index) != now:
            bad += 1
    p("   non-cloth loop UVs restored: %d ; non-cloth faces differing from original: %d (must be 0)"
      % (restored, bad))
    c2, u2 = uv_coverage2(me, uv)
    p("   FINAL uv (fresh read): faces_with_full_uv=%d/%d distinct_uv=%d"
      % (c2, len(me.polygons), u2))
    p("   uv mode used: %s" % mode)
    me = MAIN.data
    uv = me.uv_layers.active

    # ---------------- FIX 3: verify + report -------------------------------
    A_V, A_E, A_F, AX0, AX1, AY0, AY1, AZ0, AZ1 = mesh_stats(MAIN)
    vgA = vg_counts(MAIN)
    p("")
    p("AFTER   v=%d e=%d f=%d  x[%.6f..%.6f] y[%.6f..%.6f] z[%.6f..%.6f]"
      % (A_V, A_E, A_F, AX0, AX1, AY0, AY1, AZ0, AZ1))
    p("AFTER   vgroups head=%d jaw=%d pelvis=%d total_groups=%d"
      % (vgA.get("head", 0), vgA.get("jaw", 0), vgA.get("pelvis", 0), len(vgA)))
    p("APEX HEIGHT before=%.6f after=%.6f  DELTA=%.6f mm  (budget 10 mm)"
      % (zmax_before, AZ1, (AZ1 - zmax_before) * 1000.0))
    for ax, (b0, a0) in (("x", (BX0, AX0)), ("x", (BX1, AX1)),
                         ("y", (BY0, AY0)), ("y", (BY1, AY1)),
                         ("z", (BZ0, AZ0)), ("z", (BZ1, AZ1))):
        p("   bbox %s: %.6f -> %.6f  (delta %+.6f mm)" % (ax, b0, a0, (a0 - b0) * 1000.0))
    b_A, b_nm_A, loops_A = region_census(MAIN, CLOTH)
    p("AFTER   cloth boundary_edges=%d nonmanifold=%d loops=%d" % (len(b_A), len(b_nm_A), len(loops_A)))
    p("MODIFIERS still: %s" % [(m.name, m.type) for m in MAIN.modifiers])
    p("ARMATURE bones still: %d" % len(bpy.data.objects["GN_Endo"].data.bones))
    p("MATERIALS still: %s" % [m.name for m in MAIN.data.materials])

    # ---------------- AFTER RENDER (identical camera) ---------------------
    p("")
    p("--- AFTER RENDER (same fixed camera as BEFORE) ---")
    make_apex_render(os.path.join(PREVIEW, "apex_after.png"), "AFTER front-level", dist=0.24)
    _cam = bpy.data.objects["GN_ApexCam"]
    aim_cam(_cam, APEX, 0.24, Vector((0.0, 1.0, -0.62)))
    bpy.context.scene.render.filepath = os.path.join(PREVIEW, "apex_after_top35.png")
    bpy.ops.render.render(write_still=True)
    p("   rendered AFTER looking-down-35deg")
    aim_cam(_cam, APEX, 0.24, VIEW_DIR)
    bpy.context.scene.render.filepath = os.path.join(PREVIEW, "apex_after.png")

    # ---------------- clean probe objects, then save v45 -------------------
    for nm in ("GN_LOSCard", "GN_ApexCam", "GN_PROBE_KEY", "GN_PROBE_FILL", "GN_PROBE_RIM"):
        if nm in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[nm], do_unlink=True)
    for mn in ("GN_LOSRed",):
        if mn in bpy.data.materials:
            bpy.data.materials.remove(bpy.data.materials[mn])
    bpy.ops.object.select_all(action="DESELECT")
    p("")
    p("--- SAVE (new file; v44 untouched) ---")
    p("   v44 mtime/size on disk BEFORE save: %d bytes" % os.path.getsize(SRC))
    bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
    p("   saved %s (%d bytes)" % (DST, os.path.getsize(DST)))
    p("   v44 mtime/size on disk AFTER  save: %d bytes  (must be unchanged)"
      % os.path.getsize(SRC))

    # ---------------- EXPORT ----------------------------------------------
    p("")
    p("--- EXPORT ---")
    os.makedirs(OUTDIR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    MAIN.select_set(True)
    bpy.data.objects["GN_Endo"].select_set(True)
    bpy.context.view_layer.objects.active = MAIN

    fbx_path = os.path.join(OUTDIR, "GN_Endo_Cloth.fbx")
    try:
        call_op(bpy.ops.export_scene.fbx,
                filepath=fbx_path, use_selection=True,
                object_types={"ARMATURE", "MESH"},
                apply_unit_scale=True, global_scale=1.0,
                apply_scale_options="FBX_SCALE_NONE",
                add_leaf_bones=False,
                primary_bone_axis="Y", secondary_bone_axis="X",
                mesh_smooth_type="OFF", use_mesh_modifiers=False,
                use_tspace=True, bake_space_transform=False,
                bake_anim=False, bake_anim_use_all_bones=False,
                path_mode="COPY", embed_textures=False,
                axis_forward="-Z", axis_up="Y")
        p("   FBX written: %s (%d bytes)" % (fbx_path, os.path.getsize(fbx_path)))
    except Exception as ex:
        p("   FBX EXPORT FAILED: %r" % (ex,))
        fbx_path = None

    obj_path = os.path.join(OUTDIR, "GN_Endo_Cloth.obj")
    try:
        call_op(bpy.ops.wm.obj_export,
                filepath=obj_path, export_selected_objects=True,
                up_axis="Z", forward_axis="Y",
                export_uv=True, export_normals=False, export_materials=False,
                export_pbr_extensions=False, apply_modifiers=False,
                export_triangulated_mesh=False, export_object_groups=False,
                export_vertex_groups=False, path_mode="AUTO")
        p("   OBJ written: %s (%d bytes)" % (obj_path, os.path.getsize(obj_path)))
    except Exception as ex:
        p("   OBJ EXPORT FAILED: %r" % (ex,))
        obj_path = None

    # ---------------- VERIFY THE OBJ -------------------------------------
    if obj_path and os.path.exists(obj_path):
        p("")
        p("--- OBJ VERIFICATION (the measured export contract) ---")
        nv = nt = nn = nf = no = ng = nu = 0
        f_with_vt = 0
        f_missing_vt = 0
        vtset = set()
        usemtls = []
        usemtl_at = []
        bad_face = None
        first_v_line = None
        with open(obj_path, "r", errors="replace") as fh:
            for ln, line in enumerate(fh, 1):
                if line.startswith("v "):
                    nv += 1
                    if first_v_line is None:
                        first_v_line = line.strip()
                elif line.startswith("vt "):
                    nt += 1
                    tk = line.split()
                    try:
                        vtset.add((round(float(tk[1]), 6), round(float(tk[2]), 6)))
                    except Exception as ex:
                        p("   vt parse fail line %d: %r" % (ln, ex))
                elif line.startswith("vn "):
                    nn += 1
                elif line.startswith("f "):
                    nf += 1
                    parts = line.split()[1:]
                    okc = 0
                    for pp in parts:
                        seg = pp.split("/")
                        if len(seg) >= 2 and seg[1]:
                            okc += 1
                    if okc == len(parts):
                        f_with_vt += 1
                    else:
                        f_missing_vt += 1
                        if bad_face is None:
                            bad_face = (ln, line.strip()[:120])
                elif line.startswith("o "):
                    no += 1
                elif line.startswith("g "):
                    ng += 1
                elif line.startswith("usemtl"):
                    nu += 1
                    usemtls.append(line.strip())
                    usemtl_at.append(ln)
        p("   v=%d  vt=%d  vn=%d  f=%d  o=%d  g=%d  usemtl=%d" % (nv, nt, nn, nf, no, ng, nu))
        p("   faces carrying a vt index on EVERY corner : %d / %d  (%.4f%%)"
          % (f_with_vt, nf, 100.0 * f_with_vt / max(nf, 1)))
        p("   faces MISSING a vt index                  : %d" % f_missing_vt)
        if bad_face:
            p("   first offending face: line %d -> %s" % bad_face)
        p("   distinct vt coordinate pairs             : %d" % len(vtset))
        p("   -> constant-(0,0) UV0 would give 1 distinct pair; we have %d" % len(vtset))
        p("   Z-up check: first v line = %s" % first_v_line)
        p("   usemtl lines: %s" % (usemtls if usemtls else "none (matches antag_mask.obj contract)"))
    p("FIX-DONE")
# =============================================================================
#  STAGE 4 : VERIFY -- reopen v45 FROM DISK and re-check everything
# =============================================================================
if STAGE == "verify":
    p("")
    p("################  VERIFY (fresh process, read v45 from disk) ################")
    p("v45 exists=%s size=%d" % (os.path.exists(DST), os.path.getsize(DST) if os.path.exists(DST) else -1))
    bpy.ops.wm.open_mainfile(filepath=DST)
    p("reopened: %s" % bpy.data.filepath)
    O = None
    for o in bpy.data.objects:
        if o.type == "MESH":
            O = o
            break
    p("mesh object: %s  v=%d e=%d f=%d" % (O.name, len(O.data.vertices), len(O.data.edges), len(O.data.polygons)))
    p("armature : %s bones=%d" % ([a.name for a in bpy.data.objects if a.type == "ARMATURE"],
                                  len(bpy.data.objects["GN_Endo"].data.bones)))
    p("modifiers: %s" % [(m.name, m.type) for m in O.modifiers])
    p("materials: %s" % [m.name for m in O.data.materials])
    vg = vg_counts(O)
    p("vgroups  : %d groups; head=%d jaw=%d pelvis=%d" % (len(vg), vg.get("head", 0), vg.get("jaw", 0), vg.get("pelvis", 0)))
    uv = O.data.uv_layers.active
    ok = 0
    uniq = set()
    for poly in O.data.polygons:
        good = True
        for li in poly.loop_indices:
            c = uv.data[li].uv
            uniq.add((round(c[0], 6), round(c[1], 6)))
            if c[0] == 0.0 and c[1] == 0.0:
                good = False
        if good:
            ok += 1
    p("UV ON DISK: layer=%s faces_with_full_uv=%d/%d distinct_uv=%d"
      % (uv.name, ok, len(O.data.polygons), len(uniq)))
    CS = slot_of(O, "GN_Cloth")
    b, nm, loops = region_census(O, CS)
    p("cloth: verts=%d faces=%d boundary_edges=%d nonmanifold=%d loops=%d"
      % (len(region_verts(O, CS)), len(region_faces(O, CS)), len(b), len(nm), len(loops)))
    zs = [v.co.z for v in O.data.vertices]
    p("bbox z=[%.6f..%.6f]  (apex height)" % (min(zs), max(zs)))
    # sub-0.1mm edges remaining in the apex neighbourhood
    hi = [poly for poly in O.data.polygons if poly.material_index == CS
          and min(O.data.vertices[v].co.z for v in poly.vertices) > 1.84]
    els = []
    for poly in hi:
        vs = poly.vertices
        for i in range(len(vs)):
            els.append((O.data.vertices[vs[i]].co - O.data.vertices[vs[(i + 1) % len(vs)]].co).length)
    els.sort()
    p("apex edges=%d min=%.8f p01=%.8f median=%.8f max=%.8f  <0.1mm: %d  <0.15mm: %d"
      % (len(els), els[0], els[len(els) // 100], els[len(els) // 2], els[-1],
         sum(1 for e in els if e < 0.0001), sum(1 for e in els if e < 0.00015)))
    # re-export from the on-disk file so the OBJ numbers are not from memory
    os.makedirs(OUTDIR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    O.select_set(True)
    bpy.data.objects["GN_Endo"].select_set(True)
    bpy.context.view_layer.objects.active = O
    fbx_path = os.path.join(OUTDIR, "GN_Endo_Cloth.fbx")
    obj_path = os.path.join(OUTDIR, "GN_Endo_Cloth.obj")
    call_op(bpy.ops.export_scene.fbx, filepath=fbx_path, use_selection=True,
            object_types={"ARMATURE", "MESH"}, apply_unit_scale=True, global_scale=1.0,
            add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X",
            mesh_smooth_type="OFF", use_mesh_modifiers=False, use_tspace=True,
            bake_space_transform=False, bake_anim=False, path_mode="COPY",
            embed_textures=False, axis_forward="-Z", axis_up="Y")
    p("FBX re-exported: %d bytes" % os.path.getsize(fbx_path))
    call_op(bpy.ops.wm.obj_export, filepath=obj_path, export_selected_objects=True,
            up_axis="Z", forward_axis="Y", export_uv=True, export_normals=False,
            export_materials=False, apply_modifiers=False,
            export_triangulated_mesh=False, export_object_groups=False,
            export_vertex_groups=False, path_mode="AUTO")
    p("OBJ re-exported: %d bytes" % os.path.getsize(obj_path))
    nv = nt = nn = nf = no = nu = 0
    fv = fm = 0
    vtset = set()
    tris = quads = ngons = 0
    zmin = zmax = None
    with open(obj_path, "r", errors="replace") as fh:
        for line in fh:
            if line.startswith("v "):
                nv += 1
                t = line.split()
                zz = float(t[3])
                zmin = zz if zmin is None else min(zmin, zz)
                zmax = zz if zmax is None else max(zmax, zz)
            elif line.startswith("vt "):
                nt += 1
                t = line.split()
                vtset.add((round(float(t[1]), 6), round(float(t[2]), 6)))
            elif line.startswith("vn "):
                nn += 1
            elif line.startswith("f "):
                nf += 1
                parts = line.split()[1:]
                k = len(parts)
                if k == 3: tris += 1
                elif k == 4: quads += 1
                else: ngons += 1
                if all(len(pp.split("/")) >= 2 and pp.split("/")[1] for pp in parts):
                    fv += 1
                else:
                    fm += 1
            elif line.startswith("o "):
                no += 1
            elif line.startswith("usemtl"):
                nu += 1
    p("OBJ: v=%d vt=%d vn=%d f=%d (tri=%d quad=%d ngon=%d) o=%d usemtl=%d" % (nv, nt, nn, nf, tris, quads, ngons, no, nu))
    p("OBJ: faces with vt on EVERY corner = %d/%d (%.4f%%)  missing=%d" % (fv, nf, 100.0 * fv / max(nf, 1), fm))
    p("OBJ: distinct vt pairs = %d   (constant-(0,0) UV0 would be 1)" % len(vtset))
    p("OBJ: Z-up proof -> 3rd coord range z=[%.4f..%.4f] (height-like, and not near 0)" % (zmin, zmax))
    p("VERIFY-DONE")