# cloth_split_for_sim.py -- make the cloth slot SAFE to simulate.
#
# usage:
#   blender --background --factory-startup --python cloth_split_for_sim.py -- [--commit]
#
# WHAT IT DOES, and why (every number below is measured by cloth_topology_recon.py
# from GN_Endo_v46_ClothPrep.blend, not assumed):
#
#   The GN_Cloth material slot is THREE disconnected sheets, not one garment:
#
#     sheet   V      F      area m2   boundary  Euler chi   genus
#     CLOAK   10330  19880  2.7168    824       -22         n/a (open)
#     HOOD    6372   12744  0.4066    0         0           1  <- CLOSED TORUS
#     ORPHAN  16     14     0.00015   16        1           n/a
#
#   The hood is chi = V-E+F = 0 with zero boundary edges, which is a closed
#   orientable surface of GENUS 1: a tube. It has NO free rim anywhere. A cloth
#   solver hangs from a free rim, so the hood has nothing to hang from, and a
#   closed tube under gravity cinches shut over the skull instead of draping.
#   Its face opening is a hole THROUGH the torus, not a boundary loop, so it
#   does not act as a rim either.
#
#   The fix chosen here is to take the hood OUT of the simulated set and leave it
#   on its existing bone weights (head / clavicle.L / clavicle.R / neck), and to
#   hand the solver only the one sheet that has a real hem. Concretely:
#
#     1. ORPHAN  -> deleted. 14 faces, 1.5 cm2, and all 16 of its vertices are
#        within 5 cm of the cloak, so it is a detached scrap that would flap on
#        its own with nothing to attach to.
#     2. HOOD    -> split out as GN_Hood_Rigid. Unmodified geometry and weights.
#        It is not simulated; it rides the skull.
#     3. CLOAK   -> split out as GN_Cloak_Sim, the ONLY simulated sheet.
#     4. GN_ClothPin is RE-AUTHORED on the cloak. The existing 481-vertex pin set
#        is 100% on the hood crown (dominant bone `head`, bbox z 1.871..1.896);
#        it is a sliver-repair set, not an attachment set. On a cloak-only sim it
#        would pin nothing that matters. The new set marks the shoulder ring,
#        which is the attachment the solver actually needs.
#
#   Outputs go to _staging\blender\out\. The project's Art\WIP tree is NOT written
#   to: promoting these files into Art\WIP\out is the main thread's call.
#
#   v46 is opened READ-ONLY and never saved over. With --commit a new .blend is
#   written into the out dir; without it the script measures and exits.

import bpy
import bmesh
import json
import math
import os
import sys

SRC = r"E:\GNight\Art\WIP\GN_Endo_v46_ClothPrep.blend"
OUTDIR = r"E:\GNight\_staging\blender\out"
DST_BLEND = os.path.join(OUTDIR, "GN_Endo_v47_ClothSplit.blend")
CLOAK_OBJ = "GN_Cloak_Sim"
HOOD_OBJ = "GN_Hood_Rigid"
PIN_GROUP = "GN_ClothPin"

# Pin profile on the cloak, measured against the cloak's own z extent.
# CLOTH_PREP.md / GN_chaos_cloth_spec_v43.md put the shoulder ring at
# z in [1.38, 1.52]; the cloak's measured top is 1.4402, so the ring is the top
# ~6 cm of the sheet. Weight 1.0 over the top band, linear to 0 over the falloff.
PIN_FULL_BAND = 0.030     # m below the cloak's top z -> weight 1.0
PIN_FALLOFF = 0.115       # m over which 1.0 -> 0.0

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
COMMIT = "--commit" in argv


def p(s=""):
    for ln in str(s).split("\n"):
        print("## " + ln, flush=True)


def rule(t):
    p("")
    p("=" * 78)
    p(t)
    p("=" * 78)


def edge_face_index(faces):
    m = {}
    for fi, vs in enumerate(faces):
        n = len(vs)
        for i in range(n):
            a, b = vs[i], vs[(i + 1) % n]
            m.setdefault((a, b) if a < b else (b, a), []).append(fi)
    return m


def dual_components(faces):
    efi = edge_face_index(faces)
    adj = {}
    for e, fl in efi.items():
        if len(fl) == 2 and fl[0] != fl[1]:
            adj.setdefault(fl[0], []).append(fl[1])
            adj.setdefault(fl[1], []).append(fl[0])
    seen, comps = set(), []
    for i in range(len(faces)):
        if i in seen:
            continue
        stack, comp = [i], []
        seen.add(i)
        while stack:
            u = stack.pop()
            comp.append(u)
            for v in adj.get(u, ()):
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        comps.append(sorted(comp))
    comps.sort(key=len, reverse=True)
    return comps


def topology(faces):
    efi = edge_face_index(faces)
    E = len(efi)
    F = len(faces)
    V = len({v for f in faces for v in f})
    b = sum(1 for e, fl in efi.items() if len(fl) == 1 and e[0] != e[1])
    nm = sum(1 for e, fl in efi.items() if len(fl) > 2)
    chi = V - E + F
    return dict(V=V, E=E, F=F, boundary=b, nonmanifold=nm, chi=chi,
                genus=(2.0 - b - chi) / 2.0)


def poly_area(co, f):
    a = 0.0
    for i in range(1, len(f) - 1):
        a += 0.5 * (co[f[i]] - co[f[0]]).cross(co[f[i + 1]] - co[f[0]]).length
    return a


def uv_read(layer, i):
    try:
        return tuple(layer.uv[i].vector)
    except (AttributeError, TypeError):
        return tuple(layer.data[i].uv)


def uv_write(layer, i, u, v):
    try:
        layer.uv[i].vector = (u, v)
    except (AttributeError, TypeError):
        layer.data[i].uv = (u, v)


def call_op(op, **kw):
    valid = {pr.identifier for pr in op.get_rna_type().properties}
    bad = sorted(k for k in kw if k not in valid)
    if bad:
        p("   [operator dropped kwargs: %s]" % bad)
    return op(**{k: v for k, v in kw.items() if k in valid})


def build_object(name, gnames, src_me, used, faces, weights, uv_corner, mats,
                 arm, src_parent, src_parent_inv, src_world, src_mods):
    """Create a new mesh object from a re-indexed subset of the source cloth.

    `gnames` is passed in rather than read off the source object, because the
    caller deletes that object first and a removed Object's RNA is dead."""
    co = [src_me.vertices[o].co.copy() for o in used]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(c) for c in co], [], [list(f) for f in faces])
    me.update(calc_edges=True)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)

    for m in mats:
        me.materials.append(m)
    for poly in me.polygons:
        poly.material_index = 0

    # ---- vertex groups ------------------------------------------------------
    # Preferred route is a bmesh deform layer, which is what prep_cloth.py used
    # on v45. In Blender 5.2 that route is unavailable: `layers.new()` on an
    # empty deform stack raises "is a singleton, use verify() instead". The
    # object-level `vertex_groups.new()/add()` fallback is the one that actually
    # runs here, and prep_cloth.py already proved it reproduces weights exactly.
    made = {}
    route = "bmesh-deform"
    bm = bmesh.new()
    try:
        bm.from_mesh(me)
        vl = bm.verts.layers.deform
        vl.verify()
        for gname in gnames:
            vl.new(gname)
        vl.verify()
        for i, o in enumerate(used):
            for gname, w in weights.get(o, {}).items():
                vl[gname].data[bm.verts[i]].weight = w
        bm.to_mesh(me)
    except Exception as ex:
        route = "vg.add fallback: %r" % (ex,)
    finally:
        bm.free()
    if route.startswith("vg.add"):
        for gname in gnames:
            if gname not in ob.vertex_groups:
                ob.vertex_groups.new(name=gname)
        for i, o in enumerate(used):
            for gname, w in weights.get(o, {}).items():
                ob.vertex_groups[gname].add([i], w, 'REPLACE')
    for g in ob.vertex_groups:
        made[g.name] = sum(1 for v in me.vertices
                           if any(gd.group == g.index and gd.weight > 0.0
                                  for gd in v.groups))
    p("  %s: groups=%d non-empty=%d  route=%s" % (name, len(made),
                                                   sum(1 for n in made.values() if n),
                                                   route))

    # ---- UV layers, SAME ORDER as the source so the active layer travels ----
    for li, lay_src in enumerate(src_me.uv_layers):
        lay = me.uv_layers.new(name=lay_src.name)
        n = 0
        for f in faces:
            for j in range(len(f)):
                uv_write(lay, n, uv_corner[n][0], uv_corner[n][1])
                n += 1
        if li == src_me.uv_layers.active_index:
            me.uv_layers.active_index = lay_index_of(me, lay_src.name)
    p("  %s: uv layers=%s active='%s'"
      % (name, [l.name for l in me.uv_layers],
         me.uv_layers.active.name if me.uv_layers.active else None))

    # ---- skinning ---------------------------------------------------------
    # `src_mods` arrives as (name, type, object, {attr:value}) tuples, copied
    # off the source object before it was deleted.
    for mname, mtype, mobj, attrs in src_mods:
        if mtype == 'ARMATURE':
            nm = ob.modifiers.new(mname, 'ARMATURE')
            nm.object = mobj
            for at, av in attrs.items():
                if hasattr(nm, at):
                    try:
                        setattr(nm, at, av)
                    except Exception:
                        pass
            p("  %s: armature modifier '%s' -> %s" % (name, nm.name, nm.object.name))
    ob.parent = src_parent
    ob.matrix_parent_inverse = src_parent_inv.copy() if src_parent_inv else None
    ob.matrix_world = src_world.copy()
    return ob, me


def lay_index_of(me, name):
    for i, l in enumerate(me.uv_layers):
        if l.name == name:
            return i
    return 0


def postprocess_obj(path, obj_name):
    """Force one `s 1` smoothing line and one usemtl, like the shipped contract."""
    if not os.path.exists(path):
        return 0
    with open(path, "r", errors="replace") as fh:
        lines = fh.read().split("\n")
    out, ins, fixed = [], False, 0
    for ln in lines:
        s = ln.rstrip()
        if s.startswith("mtllib"):
            continue
        if s.startswith("s ") and s.strip() != "s 1":
            s = "s 1"
            fixed += 1
        out.append(s)
        if not ins and s.startswith("o "):
            out.append("usemtl GN_Cloth")
            ins = True
    with open(path, "w", newline="\n") as fh:
        fh.write("\n".join(out))
    return fixed


def parse_obj(path):
    d = dict(v=0, vt=0, f=0, tri=0, o=[], usemtl=0, mtllib=0, s=[], ok=0, miss=0,
             zmin=None, zmax=None)
    vtset = set()
    with open(path, "r", errors="replace") as fh:
        for line in fh:
            t = line.split()
            if not t:
                continue
            if t[0] == "v":
                d["v"] += 1
                z = float(t[3])
                d["zmin"] = z if d["zmin"] is None else min(d["zmin"], z)
                d["zmax"] = z if d["zmax"] is None else max(d["zmax"], z)
            elif t[0] == "vt":
                d["vt"] += 1
                vtset.add((round(float(t[1]), 6), round(float(t[2]), 6)))
            elif t[0] == "f":
                d["f"] += 1
                if len(t) == 4:
                    d["tri"] += 1
                good = 0
                for q in t[1:]:
                    sg = q.split("/")
                    if len(sg) >= 2 and sg[1]:
                        good += 1
                d["ok" if good == len(t) - 1 else "miss"] += 1
            elif t[0] == "o":
                d["o"].append(t[1] if len(t) > 1 else "")
            elif t[0] == "usemtl":
                d["usemtl"] += 1
            elif t[0] == "mtllib":
                d["mtllib"] += 1
            elif t[0] == "s":
                d["s"].append(line.strip())
    d["vtset"] = len(vtset)
    return d


# ================================================================= main =======
def main():
    rule("SOURCE (read-only)")
    p("  %s exists=%s size=%s" % (SRC, os.path.exists(SRC), os.path.getsize(SRC)))
    bpy.ops.wm.open_mainfile(filepath=SRC)
    src = bpy.data.objects.get("GN_Cloth_Source")
    if src is None:
        p("!! GN_Cloth_Source missing")
        return 1
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    src_me = src.data
    src_me.calc_loop_triangles()
    faces_all = [tuple(pp.vertices) for pp in src_me.polygons]
    p("  source: V=%d F=%d  uv active='%s'  groups=%d  modifiers=%s"
      % (len(src_me.vertices), len(faces_all),
         src_me.uv_layers.active.name if src_me.uv_layers.active else None,
         len(src.vertex_groups), [(m.name, m.type) for m in src.modifiers]))

    # per-corner UV of the ACTIVE layer, in polygon order
    act = src_me.uv_layers.active
    uv_corner = []
    for pp in src_me.polygons:
        for j in range(len(pp.vertices)):
            uv_corner.append(uv_read(act, pp.loop_start + j))
    p("  active-layer corner UVs captured: %d" % len(uv_corner))

    # weights
    gnames = [g.name for g in src.vertex_groups]
    weights = {}
    for v in src_me.vertices:
        d = {}
        for ge in v.groups:
            if ge.weight > 0.0 and ge.group < len(gnames):
                d[gnames[ge.group]] = ge.weight
        if d:
            weights[v.index] = d
    p("  weighted source verts: %d / %d" % (len(weights), len(src_me.vertices)))

    # existing pin set, per sheet
    pg = src.vertex_groups.get(PIN_GROUP)
    pin_src = set()
    if pg:
        for v in src_me.vertices:
            for gd in v.groups:
                if gd.group == pg.index and gd.weight > 0.0:
                    pin_src.add(v.index)
    p("  existing %s: %d verts" % (PIN_GROUP, len(pin_src)))

    comps = dual_components(faces_all)
    rule("SHEET TOPOLOGY, BEFORE")
    all_co = [v.co.copy() for v in src_me.vertices]
    sheets = []
    for k, comp in enumerate(comps):
        fsub = [faces_all[i] for i in comp]
        t = topology(fsub)
        t["area"] = sum(poly_area(all_co, f) for f in fsub)
        vs = sorted({v for f in fsub for v in f})
        zs = [src_me.vertices[v].co.z for v in vs]
        t["k"] = k
        t["verts"] = vs
        t["faces"] = fsub
        t["z"] = (min(zs), max(zs))
        t["pinned"] = sum(1 for v in vs if v in pin_src)
        t["name"] = ("CLOAK", "HOOD", "ORPHAN")[k] if k < 3 else ("SHEET%d" % k)
        sheets.append(t)
    p("  sheets=%d" % len(sheets))
    p("  %-8s %-7s %-7s %-9s %-9s %-5s %-7s %-8s %-18s %s"
      % ("sheet", "V", "F", "area m2", "boundary", "chi", "genus", "nonman",
         "z range", "pinned"))
    for s in sheets:
        p("  %-8s %-7d %-7d %-9.4f %-9d %-5d %-7.1f %-8d [%.3f..%.3f] %d"
          % (s["name"], s["V"], s["F"], s["area"], s["boundary"], s["chi"],
             s["genus"], s["nonmanifold"], s["z"][0], s["z"][1], s["pinned"]))

    cloak = next(s for s in sheets if s["name"] == "CLOAK")
    hood = next(s for s in sheets if s["name"] == "HOOD")
    orphan = next(s for s in sheets if s["name"] == "ORPHAN")

    # ---------------------------------------------------------------- build --
    rule("BUILD -- split into %s (simulated) and %s (rigid), drop ORPHAN"
         % (CLOAK_OBJ, HOOD_OBJ))
    # Everything still needed off `src` is copied out here, because the object
    # itself is removed on the next line and its RNA dies with it.
    src_state = dict(gnames=list(gnames),
                     parent=src.parent,
                     parent_inv=src.matrix_parent_inverse.copy(),
                     world=src.matrix_world.copy(),
                     mods=[(m.name, m.type, m.object,
                            {a: getattr(m, a) for a in
                             ("use_vertex_groups", "use_bone_envelopes",
                              "use_deform_preserve_volume", "invert_vertex_group")
                             if hasattr(m, a)})
                           for m in src.modifiers])
    src_me = bpy.data.meshes.get("GN_Cloth_Source")
    bpy.data.objects.remove(src, do_unlink=True)
    p("  removed GN_Cloth_Source (its data is still readable, the object was not)")

    # Corner UVs are stored per polygon in `uv_corner`, so each source face needs
    # its starting offset. Build that once, plus a tuple->index lookup, then
    # slice the sheet's faces out of the flat corner list.
    starts, run = {}, 0
    for i, f in enumerate(faces_all):
        starts[i] = run
        run += len(f)
    pos_of = {}
    for i, f in enumerate(faces_all):
        pos_of.setdefault(f, i)

    made = {}
    for s, obj_name in ((cloak, CLOAK_OBJ), (hood, HOOD_OBJ)):
        used = s["verts"]
        remap = {o: n for n, o in enumerate(used)}
        sub = [tuple(remap[v] for v in f) for f in s["faces"]]
        sub_uv = []
        for f in s["faces"]:
            i = pos_of[f]
            sub_uv.extend(uv_corner[starts[i]:starts[i] + len(f)])
        mats = [m for m in src_me.materials if m is not None]
        ob, me = build_object(obj_name, src_state["gnames"], src_me, used, sub,
                              weights, sub_uv, mats, arm, src_state["parent"],
                              src_state["parent_inv"], src_state["world"],
                              src_state["mods"])
        made[s["name"]] = (ob, me, used, remap, sub, sub_uv)

    # ------------------------------------------------------- re-pin the cloak
    rule("PIN RE-AUTHORING on %s" % CLOAK_OBJ)
    cloak_ob, cloak_me, cloak_used, cloak_remap, cloak_faces, _ = made["CLOAK"]
    cz = [cloak_me.vertices[i].co.z for i in range(len(cloak_me.vertices))]
    ztop, zbot = max(cz), min(cz)
    p("  cloak z=[%.4f..%.4f]  (top is the shoulder ring, bottom is the hem)" % (zbot, ztop))
    w_full = ztop - PIN_FULL_BAND
    w_zero = ztop - PIN_FULL_BAND - PIN_FALLOFF
    p("  weight 1.0 for z >= %.4f ; linear 1->0 over [%.4f .. %.4f] ; 0 below"
      % (w_full, w_zero, w_full))
    # bucket the sheet so the profile is auditable rather than asserted
    hist = {}
    for v in cloak_me.vertices:
        b = round(v.co.z, 2)
        hist[b] = hist.get(b, 0) + 1
    p("  cloak z histogram (2 cm buckets, top 12):")
    for b in sorted(hist, reverse=True)[:12]:
        p("     z=%.2f  n=%d" % (b, hist[b]))

    if PIN_GROUP in cloak_ob.vertex_groups:
        cloak_ob.vertex_groups.remove(cloak_ob.vertex_groups[PIN_GROUP])
    npg = cloak_ob.vertex_groups.new(name=PIN_GROUP)
    band1 = band0 = free = 0
    for v in cloak_me.vertices:
        z = v.co.z
        if z >= w_full:
            w = 1.0
            band1 += 1
        elif z <= w_zero:
            w = 0.0
            free += 1
        else:
            w = (z - w_zero) / (w_full - w_zero)
            band0 += 1
        if w > 0.0:
            npg.add([v.index], min(1.0, w), 'REPLACE')
    p("  %s re-authored: %d verts pinned (band 1.0 = %d, falloff = %d, free = %d)"
      % (PIN_GROUP, band1 + band0, band1, band0, free))
    p("  -> %.2f%% of the cloak is pinned" % (100.0 * (band1 + band0) / max(len(cloak_me.vertices), 1)))

    # the hood keeps its old sliver pin set, untouched, as a record
    hood_ob, hood_me, hood_used, hood_remap, hood_faces, _ = made["HOOD"]
    if PIN_GROUP in hood_ob.vertex_groups:
        hood_ob.vertex_groups.remove(hood_ob.vertex_groups[PIN_GROUP])
    npg2 = hood_ob.vertex_groups.new(name=PIN_GROUP)
    nsp = sum(1 for o in hood_used if o in pin_src)
    for o in hood_used:
        if o in pin_src:
            npg2.add([hood_remap[o]], 1.0, 'REPLACE')
    p("  %s on %s: %d verts kept verbatim (inert -- the hood is not simulated)"
      % (PIN_GROUP, HOOD_OBJ, nsp))

    rule("TOPOLOGY, AFTER")
    p("  %-14s %-7s %-7s %-9s %-9s %-5s %-7s %-8s %s"
      % ("object", "V", "F", "boundary", "loops", "chi", "genus", "nonman", "verdict"))
    report = {}
    for nm in (CLOAK_OBJ, HOOD_OBJ):
        ob, me = bpy.data.objects[nm], bpy.data.objects[nm].data
        fs = [tuple(pp.vertices) for pp in ob.data.polygons]
        t = topology(fs)
        efi = edge_face_index(fs)
        bset = {e for e, fl in efi.items() if len(fl) == 1 and e[0] != e[1]}
        badj = {}
        for a, b in bset:
            badj.setdefault(a, set()).add(b)
            badj.setdefault(b, set()).add(a)
        left = set(bset)
        loops = 0
        while left:
            e0 = min(left)
            left.discard(e0)
            loops += 1
            # walk the component off whichever endpoint survives
            for seed in e0:
                stack = [seed]
                while stack:
                    u = stack.pop()
                    for n in badj.get(u, ()):
                        e = (u, n) if u < n else (n, u)
                        if e in left:
                            left.discard(e)
                            stack.append(n)
        zz = [v.co.z for v in ob.data.vertices]
        verdict = ("SIMULABLE: has a free hem" if t["boundary"] > 0
                   else "NOT simulable: no free rim")
        p("  %-14s %-7d %-7d %-9d %-9d %-5d %-7.1f %-8d %s"
          % (nm, t["V"], t["F"], t["boundary"], loops, t["chi"], t["genus"],
             t["nonmanifold"], verdict))
        p("       z=[%.4f..%.4f]" % (min(zz), max(zz)))
        report[nm] = dict(t, loops=loops, z=[min(zz), max(zz)], verdict=verdict)

    rule("ORPHAN")
    p("  %d faces / %d verts / %.1f cm2 at z=[%.4f..%.4f] -- DELETED, not exported."
      % (orphan["F"], orphan["V"], orphan["area"] * 1e4,
         orphan["z"][0], orphan["z"][1]))
    p("  objects now: %s" % [o.name for o in bpy.data.objects])

    # ---------------------------------------------------------------- export
    rule("EXPORT")
    os.makedirs(OUTDIR, exist_ok=True)
    written = {}
    if not COMMIT:
        p("  --commit NOT given: measuring only, no file written.")
        p("  (re-run with --commit to produce the .blend, .obj and .fbx)")
    else:
        bpy.ops.wm.save_as_mainfile(filepath=DST_BLEND, compress=False)
        written["blend"] = DST_BLEND
        p("  saved %s (%d bytes)" % (DST_BLEND, os.path.getsize(DST_BLEND)))

        # ONE sheet per file. The OBJ exporter writes every SELECTED object into
        # a single file, so selecting both and exporting twice produced two
        # byte-identical files containing BOTH sheets (10330+6372 = 16702 verts).
        # Selection must therefore be narrowed to the one object per call.
        def solo_select(nm, with_arm):
            bpy.ops.object.select_all(action='DESELECT')
            bpy.data.objects[nm].select_set(True)
            if with_arm and arm:
                arm.select_set(True)
            bpy.context.view_layer.objects.active = bpy.data.objects[nm]

        for nm in (CLOAK_OBJ, HOOD_OBJ):
            fbx = os.path.join(OUTDIR, nm + ".fbx")
            solo_select(nm, True)
            try:
                call_op(bpy.ops.export_scene.fbx, filepath=fbx, use_selection=True,
                        object_types={"ARMATURE", "MESH"}, apply_unit_scale=True,
                        global_scale=1.0, apply_scale_options="FBX_SCALE_NONE",
                        add_leaf_bones=False, primary_bone_axis="Y",
                        secondary_bone_axis="X", mesh_smooth_type="OFF",
                        use_mesh_modifiers=False, use_tspace=True,
                        bake_space_transform=False, bake_anim=False,
                        bake_anim_use_all_bones=False, path_mode="COPY",
                        embed_textures=False, axis_forward="-Z", axis_up="Y")
                written[nm + ".fbx"] = fbx
                p("  FBX %s (%d bytes)" % (fbx, os.path.getsize(fbx)))
            except Exception as ex:
                p("  FBX EXPORT FAILED %s: %r" % (nm, ex))

        for nm in (CLOAK_OBJ, HOOD_OBJ):
            ob = os.path.join(OUTDIR, nm + ".obj")
            solo_select(nm, False)
            p("  exporting %s (selection = [%s])" % (nm, nm))
            try:
                call_op(bpy.ops.wm.obj_export, filepath=ob, export_selected_objects=True,
                        up_axis="Z", forward_axis="Y", export_uv=True,
                        export_normals=False, export_materials=False,
                        export_pbr_extensions=False, apply_modifiers=False,
                        export_triangulated_mesh=False, export_object_groups=False,
                        export_vertex_groups=False, path_mode="AUTO")
                fx = postprocess_obj(ob, nm)
                written[nm + ".obj"] = ob
                p("  OBJ %s (%d bytes, %d smoothing line(s) forced to 's 1')"
                  % (ob, os.path.getsize(ob), fx))
            except Exception as ex:
                p("  OBJ EXPORT FAILED %s: %r" % (nm, ex))

    rule("EXPORT FILES -- re-parsed from disk")
    checks = {}
    for nm in (CLOAK_OBJ, HOOD_OBJ):
        ob = os.path.join(OUTDIR, nm + ".obj")
        if not os.path.exists(ob):
            p("  %s MISSING" % ob)
            continue
        d = parse_obj(ob)
        me = bpy.data.objects[nm].data
        p("  %s.obj : v=%d (mesh %d, match=%s)  f=%d (mesh %d, match=%s)  tri=%d"
          % (nm, d["v"], len(me.vertices), d["v"] == len(me.vertices),
             d["f"], len(me.polygons), d["f"] == len(me.polygons), d["tri"]))
        p("      vt=%d distinct=%d  usemtl=%d  mtllib=%d  s=%s"
          % (d["vt"], d["vtset"], d["usemtl"], d["mtllib"], d["s"]))
        p("      faces with vt on every corner = %d/%d  z=[%.6f..%.6f]"
          % (d["ok"], d["f"], d["zmin"], d["zmax"]))
        checks[nm] = d
        fbx = os.path.join(OUTDIR, nm + ".fbx")
        if os.path.exists(fbx):
            raw = open(fbx, "rb").read()
            bn = [b.name for b in arm.data.bones] if arm else []
            miss = [b for b in bn if raw.count(b.encode()) == 0]
            p("      FBX bytes=%d  bones present %d/%d  missing=%s"
              % (len(raw), len(bn) - len(miss), len(bn), miss))

    # ---------------------------------------------------------------- json
    js = os.path.join(OUTDIR, "cloth_split_report.json")
    with open(js, "w") as fh:
        json.dump(dict(
            source=SRC, commit=COMMIT, outdir=OUTDIR,
            pin_profile=dict(full_band_m=PIN_FULL_BAND, falloff_m=PIN_FALLOFF,
                             weight1_above_z=w_full, weight0_below_z=w_zero),
            before=[{k: s[k] for k in ("name", "V", "F", "boundary", "chi",
                                       "genus", "nonmanifold", "pinned", "z")}
                    | {"area": s["area"]} for s in sheets],
            after=report, files=written), fh, indent=1)
    p("  report -> %s" % js)

    rule("DONE")
    p("  src .blend untouched by this script; outputs in %s" % OUTDIR)
    return 0


rc = main()
print("## EXIT %d" % rc, flush=True)
