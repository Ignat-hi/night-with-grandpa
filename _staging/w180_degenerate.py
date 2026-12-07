"""w180_degenerate.py -- find the faces that have area but no surface.

w179 proved a see-through gap in the hood at x ~+10.7 cm, z 170..176 cm: 34 of 126 rays through
that screen region hit NOTHING within 20 m, and the mirrored region on the other side misses none.
But the hood contributes zero boundary edges and the mesh has zero non-manifold edges, so the gap
is not an open hole in the usual sense -- the surface has to be present and yet not intersect.

A patch of collapsed (zero-area) faces does exactly that: the topology stays closed and 2-manifold,
and rays pass straight through where the surface ought to be. This measures face area per region
and clusters the degenerate ones, on the source file and on the staged file, so "pre-existing" is
a measurement rather than an alibi.

Run: blender -b -P w180_degenerate.py
"""

import bpy
import bmesh
import json

FILES = {"source": r"E:/GNight/Art/GN_Grandpa_v43.fbx",
         "staged": r"E:/GNight/_staging/w174_patched.fbx"}
OUT = r"E:/GNight/_staging/w180_degenerate.json"
R = {}


def log(m):
    print("[w180] " + str(m))


for tag, path in FILES.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
    me = o.data
    slots = [m.name if m else "(none)" for m in me.materials]
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bm.verts.ensure_lookup_table()

    tiny = [f for f in bm.faces if f.calc_area() < 1e-9]          # < 0.01 cm^2
    tiny_h = [f for f in tiny if f.calc_center_median().z > 1.40]
    log("%-7s faces=%d  area<0.01cm2: %d  (head band z>140: %d)" % (
        tag, len(bm.faces), len(tiny), len(tiny_h)))

    # cluster the degenerate faces by shared vertices
    by_v = {}
    for f in tiny:
        for v in f.verts:
            by_v.setdefault(v.index, []).append(f)
    seen, clusters = set(), []
    for f in tiny:
        if f.index in seen:
            continue
        stack, comp = [f], set()
        seen.add(f.index)
        while stack:
            cur = stack.pop()
            comp.add(cur)
            for v in cur.verts:
                for g in by_v.get(v.index, []):
                    if g.index not in seen:
                        seen.add(g.index)
                        stack.append(g)
        vs = set()
        for c in comp:
            vs.update(v.index for v in c.verts)
        xs = [bm.verts[i].co.x * 100 for i in vs]
        ys = [bm.verts[i].co.y * 100 for i in vs]
        zs = [bm.verts[i].co.z * 100 for i in vs]
        mats = {}
        for c in comp:
            nm = slots[c.material_index]
            mats[nm] = mats.get(nm, 0) + 1
        clusters.append({
            "faces": len(comp), "verts": len(vs), "slots": mats,
            "area_cm2": round(sum(c.calc_area() for c in comp) * 1e4, 5),
            "bbox_cm": [round(min(xs), 1), round(max(xs), 1), round(min(ys), 1),
                        round(max(ys), 1), round(min(zs), 1), round(max(zs), 1)],
        })
    clusters.sort(key=lambda c: -c["faces"])
    R[tag] = {"faces": len(bm.faces), "tiny": len(tiny), "tiny_head": len(tiny_h),
              "clusters": clusters[:14]}
    for c in clusters[:14]:
        log("   %-7s cluster faces=%3d verts=%3d slots=%s area=%.5f cm2 bbox=%s" % (
            tag, c["faces"], c["verts"], c["slots"], c["area_cm2"], c["bbox_cm"]))

    # and the reverse: does anything actually cover the notch screen block?
    # sample the mesh's faces whose centre projects into px 730..780, py 370..480
    import math
    from mathutils import Vector
    cam = bpy.data.cameras.new("c")
    cam.lens = 85
    ob = bpy.data.objects.new("c", cam)
    bpy.context.collection.objects.link(ob)
    ob.location = Vector((0.0, -1.55, 1.66))
    ob.rotation_euler = (Vector((0.0, -0.06, 1.63)) - ob.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    mw = ob.matrix_world.inverted()
    half = math.atan(18.0 / 85.0)
    near = []
    for f in bm.faces:
        p = f.calc_center_median()
        cp = mw @ p                       # camera space, looking down -Z
        if cp.z > -0.01:
            continue
        u = (cp.x / -cp.z) / half
        v = (cp.y / -cp.z) / half
        px = (u + 1.0) * 0.5 * 1100
        py = (1.0 - v) * 0.5 * 1100
        if 700 <= px <= 810 and 350 <= py <= 500:
            near.append({"px": round(px), "py": round(py),
                         "slot": slots[f.material_index],
                         "area_cm2": round(f.calc_area() * 1e4, 5),
                         "z_cm": round(p.z * 100, 1), "x_cm": round(p.x * 100, 1),
                         "y_cm": round(p.y * 100, 1)})
    R[tag]["faces_projecting_into_notch"] = len(near)
    R[tag]["notch_faces"] = sorted(near, key=lambda d: d["area_cm2"])[:12]
    log("   %-7s faces projecting into the notch block: %d" % (tag, len(near)))
    for n in sorted(near, key=lambda d: d["area_cm2"])[:6]:
        log("      px=%4d py=%4d %-9s area=%.5f cm2  x=%.1f y=%.1f z=%.1f" % (
            n["px"], n["py"], n["slot"], n["area_cm2"], n["x_cm"], n["y_cm"], n["z_cm"]))
    bm.free()

with open(OUT, "w") as f:
    json.dump(R, f, indent=1)
log("wrote " + OUT)
