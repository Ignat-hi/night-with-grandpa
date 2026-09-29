"""cloth_pin_carrier_build.py, run on the DECIMATED cloak sheet.

Why a sibling script and not the original: cloth_pin_carrier_build.py hardcodes
BLEND/DST/REPORT to the 10,330-vertex source artefact. Running it as written
would OVERWRITE GN_Cloak_Sim_PinFix.fbx and cloth_pin_carrier.json -- i.e. destroy
the verified source. This runs the same stage against the coarse sheet and
writes to NEW names. decimate_cloth_sim.py is NOT modified.

Extra work the original did not have to do, because the source sheet came out of
Blender already skinned and the OBJ does not: the decimated OBJ carries NO
vertex groups. It gets
  * bone weights transferred by nearest source vertex (local space), and
  * the GN_ClothPin group transferred the same way -- carrying the AUTHORED pin
    values rather than a z re-derivation, which is then cross-checked against
    the analytic z profile.

NEVER saves the .blend.
"""

import json
import os
import sys

import bpy
from mathutils import Vector, kdtree

HERE = os.path.dirname(os.path.abspath(__file__))
DEC_OBJ = os.path.join(HERE, "GN_Cloak_Sim_Decimated.obj")
DST = os.path.join(HERE, "GN_Cloak_Sim_Decimated_PinFix.fbx")
REPORT = os.path.join(HERE, "cloth_pin_carrier_decimated.json")
WORK = os.path.join(HERE, "_pindec_tmp")

BLEND = os.path.join(HERE, "GN_Endo_v47_ClothSplit.blend")
CLOAK = "GN_Cloak_Sim"
NEW = "GN_Cloak_Sim_Dec"
PIN = "GN_ClothPin"
CHANNEL = "MaxDistance"
ARM = "GN_Endo"
TOL = 1.0 / 255.0
W1, W0 = 1.410151333808899, 1.295151333808899


def p(s=""):
    print(s, flush=True)


def rule(t):
    p("")
    p("=" * 74)
    p(t)
    p("=" * 74)


def read_obj(path):
    """Returns (verts, faces, uv_list, per_corner_uv_index). Own parser."""
    V, Fc, Fv, Fcuv, UV = [], [], [], [], []
    with open(path, "r", errors="replace") as fh:
        for ln in fh:
            t = ln.split()
            if not t:
                continue
            if t[0] == "v":
                V.append((float(t[1]), float(t[2]), float(t[3])))
            elif t[0] == "vt":
                UV.append((float(t[1]), float(t[2])))
            elif t[0] == "f":
                idx, uvi = [], []
                for q in t[1:]:
                    a = q.split("/")
                    idx.append(int(a[0]) - 1)
                    uvi.append(int(a[1]) - 1 if len(a) > 1 and a[1] else -1)
                for i in range(1, len(idx) - 1):
                    Fv.append((idx[0], idx[i], idx[i + 1]))
                    Fcuv.append((uvi[0], uvi[i], uvi[i + 1]))
    return V, Fv, Fcuv, UV


def analytic_w(z):
    if z >= W1:
        return 1.0
    if z <= W0:
        return 0.0
    return (z - W0) / (W1 - W0)


def main():
    for f in (DEC_OBJ, BLEND):
        if not os.path.exists(f):
            p("FATAL missing %s" % f)
            return 2
    if os.path.isdir(WORK):
        import shutil
        shutil.rmtree(WORK)
    os.makedirs(WORK)

    rep = {"decimated_obj": DEC_OBJ, "output_fbx": DST,
           "colour_channel": CHANNEL, "solver_weightmap_name": CHANNEL,
           "pin_vertex_group": PIN, "blender": bpy.app.version_string,
           "source_blend": BLEND}

    rule("STEP 1  OPEN THE SPLITTER'S .blend (read-only; never saved)")
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    src = bpy.data.objects[CLOAK]
    arm = bpy.data.objects[ARM]
    p("  %s : %d verts, %d vgroups, modifiers=%s"
      % (CLOAK, len(src.data.vertices), len(src.vertex_groups),
         [(m.name, m.type) for m in src.modifiers]))
    p("  %s : %d bones" % (ARM, len(arm.data.bones)))
    rep["source_verts"] = len(src.data.vertices)

    # source pin + bone weights, in LOCAL space
    gpin = src.vertex_groups.get(PIN)
    if gpin is None:
        p("FATAL: no %r group on the source" % PIN)
        return 2
    src_pin = {}
    for v in src.data.vertices:
        for ge in v.groups:
            if ge.group == gpin.index and ge.weight > 0.0:
                src_pin[v.index] = ge.weight
    p("  source pin: %d pinned, w %.4f..%.4f, %d distinct"
      % (len(src_pin), min(src_pin.values()), max(src_pin.values()),
         len(set(round(x, 4) for x in src_pin.values()))))

    src_mesh = src.data
    src_co = [v.co.copy() for v in src_mesh.vertices]
    bone_names = [g.name for g in src.vertex_groups if g.name != PIN]
    src_w = {i: {} for i in range(len(src_co))}
    for g in src.vertex_groups:
        if g.name == PIN:
            continue
        for v in src_mesh.vertices:
            for ge in v.groups:
                if ge.group == g.index and ge.weight > 0.0:
                    src_w[v.index][g.name] = ge.weight
    p("  %d bone weight groups captured (names must match %s bones or the"
      % (len(bone_names), ARM))
    p("    FBX exporter drops vertex groups that match no bone)")

    rule("STEP 2  BUILD THE COARSE SHEET FROM THE DECIMATED OBJ")
    V, F, FC, UV = read_obj(DEC_OBJ)
    p("  OBJ: %d verts, %d tris, %d vt" % (len(V), len(F), len(UV)))
    lo_src = [min(c[i] for c in src_co) for i in range(3)]
    hi_src = [max(c[i] for c in src_co) for i in range(3)]
    lo_obj = [min(c[i] for c in V) for i in range(3)]
    hi_obj = [max(c[i] for c in V) for i in range(3)]
    p("  source local bounds min %s max %s" % ([round(x, 5) for x in lo_src],
                                               [round(x, 5) for x in hi_src]))
    p("  obj    local bounds min %s max %s" % ([round(x, 5) for x in lo_obj],
                                               [round(x, 5) for x in hi_obj]))
    per_axis = [round(abs(lo_src[i] - lo_obj[i]), 5) for i in range(3)] + \
               [round(abs(hi_src[i] - hi_obj[i]), 5) for i in range(3)]
    p("  per-axis bounds delta: %s" % per_axis)
    p("  (x/y agree to ~1-3 cm; the whole delta is the z HEM, which the coarse")
    p("   sheet hangs lower -- that is the measured 8.5 cm deviation, not a")
    p("   frame error. Alignment is tested properly below, by nearest vertex.)")
    rep["bounds_delta_per_axis"] = per_axis

    # ALIGNMENT test: a wrong frame (rotated/mirrored) would put every coarse
    # vertex far from the sheet. Compare against the sheet's own size.
    kd = kdtree.KDTree(len(src_co))
    for i, c in enumerate(src_co):
        kd.insert(c, i)
    kd.balance()
    near, ndist = [], []
    for c in V:
        co, idx, d = kd.find(Vector(c))
        near.append(idx)
        ndist.append(d)
    ndist = sorted(ndist)
    size = max(hi_src[i] - lo_src[i] for i in range(3))
    p("")
    p("  ALIGNMENT: nearest-source-vertex distance")
    p("    min=%.5f  median=%.5f  max=%.5f m   (sheet is %.3f m tall)"
      % (ndist[0], ndist[len(ndist) // 2], ndist[-1], size))
    if ndist[-1] > 0.25 * size:
        p("  *** ABORT: max nearest distance is %.1f%% of sheet size -- the OBJ"
          % (100.0 * ndist[-1] / size))
        p("      is not in the source's local frame. Weight transfer would be")
        p("      meaningless.")
        rep["aborted"] = "frame_mismatch"
        return 3
    p("  ==> ALIGNED. Vertex coords used verbatim, no axis conversion.")
    rep["frame_aligned"] = True

    me = bpy.data.meshes.new(NEW)
    me.from_pydata(V, [], F)
    me.update()
    ob = bpy.data.objects.new(NEW, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = src.matrix_world.copy()
    p("  created %s : %d verts, %d polys" % (NEW, len(me.vertices), len(me.polygons)))
    if len(me.vertices) != len(V):
        p("  *** ABORT: %d != %d, importer altered the vertex count"
          % (len(me.vertices), len(V)))
        return 3
    rep["decimated_verts"] = len(me.vertices)

    # UVs -- the tattered look rides a material alpha mask, so UVs are not optional
    uvl = me.uv_layers.new(name="UVMap")
    for li, loop in enumerate(me.loops):
        c = FC[li // 3][li % 3]
        if 0 <= c < len(UV):
            uvl.data[li].uv = UV[c]
    p("  UVs: %d loops written (the alpha mask needs these)" % len(me.loops))

    rule("STEP 3  TRANSFER WEIGHTS BY NEAREST SOURCE VERTEX (local space)")
    p("  (KD-tree and alignment check already done in STEP 2)")
    rep["nearest_source_dist"] = {"min": ndist[0],
                                  "median": ndist[len(ndist) // 2],
                                  "max": ndist[-1]}

    bone_err, bone_cov = 0.0, 0
    for name in bone_names:
        g = ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name)
        for i, si in enumerate(near):
            w = src_w[si].get(name, 0.0)
            if w > 0.0:
                g.add([i], w, "REPLACE")
                if abs(w - src_w[si].get(name, 0.0)) > 1e-9:
                    bone_err += 1.0
                bone_cov += 1
    # coverage: is any coarse vert left with NO bone influence at all?
    orphan = 0
    for v in me.vertices:
        if not v.groups:
            orphan += 1
    p("  bone weights written: %d influences over %d groups; %d orphan verts"
      % (bone_cov, len(bone_names), orphan))
    rep["bone_influences"] = bone_cov
    rep["orphan_verts"] = orphan

    gp = ob.vertex_groups.get(PIN) or ob.vertex_groups.new(name=PIN)
    pin_val, pin_src = [], []
    for i, si in enumerate(near):
        w = src_pin.get(si, 0.0)
        pin_val.append(w)
        pin_src.append(si)
        if w > 0.0:
            gp.add([i], w, "REPLACE")
    n_pin = sum(1 for w in pin_val if w > 0.0)
    p("  %s carried by nearest vertex: %d of %d pinned (%.1f%%)"
      % (PIN, n_pin, len(pin_val), 100.0 * n_pin / len(pin_val)))
    rep["pin_carried"] = n_pin
    rep["pin_carried_fraction"] = n_pin / float(len(pin_val))
    p("  (source sheet: %d of %d pinned = %.1f%%)"
      % (len(src_pin), len(src_co), 100.0 * len(src_pin) / len(src_co)))

    # cross-check the carried pin against the analytic z profile
    agree, worst = 0, 0.0
    for i, c in enumerate(V):
        a = analytic_w(c[2])
        worst = max(worst, abs(a - pin_val[i]))
        if abs(a - pin_val[i]) < 0.02:
            agree += 1
    p("  cross-check vs analytic z profile: %d/%d agree within 0.02, max delta=%.4f"
      % (agree, len(V), worst))
    rep["pin_vs_analytic_agree"] = agree
    rep["pin_vs_analytic_max_delta"] = worst

    rule("STEP 4  SKIN IT THE SAME WAY AS THE SOURCE")
    ob.parent = arm
    mod = ob.modifiers.new("GN_Armature", "ARMATURE")
    mod.object = arm
    p("  parent=%s  modifier GN_Armature -> %s" % (ob.parent.name, mod.object.name))

    rule("STEP 5  ADD THE %r COLOUR CHANNEL" % CHANNEL)
    if CHANNEL in me.color_attributes:
        me.color_attributes.remove(me.color_attributes[CHANNEL])
    attr = me.color_attributes.new(name=CHANNEL, type="FLOAT_COLOR", domain="POINT")
    for i in range(len(me.vertices)):
        w = pin_val[i]
        attr.data[i].color = (w, w, w, 1.0)
    p("  wrote %r FLOAT_COLOR/POINT: %d non-zero, %d zero"
      % (CHANNEL, n_pin, len(pin_val) - n_pin))

    rule("STEP 6  EXPORT (splitter's exact arguments)")
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(
        filepath=DST, use_selection=True,
        object_types={"ARMATURE", "MESH"}, apply_unit_scale=True,
        global_scale=1.0, apply_scale_options="FBX_SCALE_NONE",
        add_leaf_bones=False, primary_bone_axis="Y",
        secondary_bone_axis="X", mesh_smooth_type="OFF",
        use_mesh_modifiers=False, use_tspace=True, bake_space_transform=False,
        bake_anim=False, bake_anim_use_all_bones=False, path_mode="COPY",
        embed_textures=False, axis_forward="-Z", axis_up="Y")
    p("  -> %s (%d bytes)" % (DST, os.path.getsize(DST)))
    with open(DST, "rb") as fh:
        blob = fh.read()
    names = ("LayerElementColor", CHANNEL, PIN, "LayerElementWeight", NEW,
             "GN_ClothPin")
    counts = {n: blob.count(n.encode("ascii")) for n in names}
    for k, val in counts.items():
        p("      %-22s %d" % (k, val))
    rep["fbx_bytes"] = os.path.getsize(DST)
    rep["fbx_string_counts"] = counts

    rule("STEP 7  VERIFY BY ROUND TRIP, ALL VERTEX INDICES")
    import shutil
    tmp = os.path.join(WORK, "verify.fbx")
    shutil.copyfile(DST, tmp)
    nv = len(me.vertices)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=tmp)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    p("  meshes imported: %s" % [o.name for o in meshes])
    if not meshes:
        p("  FATAL: nothing imported back")
        rep["verified"] = False
        with open(REPORT, "w", newline="\n") as fh:
            json.dump(rep, fh, indent=1)
        return 1
    rob = meshes[0]
    got = rob.data.color_attributes.get(CHANNEL)
    p("  mesh %s: %d verts (expected %d)" % (rob.name, len(rob.data.vertices), nv))
    p("  channel %r present: %s  domain=%s" % (CHANNEL, got is not None,
                                               got.domain if got else "-"))
    rg = [g.name for g in rob.vertex_groups]
    p("  vertex groups back: %d  (%s)" % (len(rg), rg[:6]))
    arms_back = [o.name for o in bpy.data.objects if o.type == "ARMATURE"]
    p("  armature back: %s" % arms_back)
    rep["roundtrip_verts"] = len(rob.data.vertices)
    rep["roundtrip_vgroups"] = len(rg)
    rep["roundtrip_group_names"] = rg
    # NB: `ob` is gone here -- read_factory_settings destroyed it. Only the
    # re-imported `rob` is valid past this point.
    rep["roundtrip_armature"] = bool(arms_back)
    rep["roundtrip_uv_layers"] = len(rob.data.uv_layers)
    p("  uv layers back: %d" % len(rob.data.uv_layers))
    if got is None:
        p("  ==> FAILED: the channel did not survive")
        rep["verified"] = False
        with open(REPORT, "w", newline="\n") as fh:
            json.dump(rep, fh, indent=1)
        return 1
    rec = {}
    if got.domain == "POINT":
        for i, el in enumerate(got.data):
            if i < nv:
                rec[i] = el.color[0]
    else:
        for li, el in enumerate(got.data):
            vi = rob.data.loops[li].vertex_index
            v = el.color[0]
            if vi not in rec or v > rec[vi]:
                rec[vi] = v
    n_check = min(nv, len(rec))
    worst, worst_at = 0.0, -1
    missing = spurious = unvisited = 0
    for i in range(n_check):
        a = pin_val[i] if i < len(pin_val) else 0.0
        b = 0.0 if i not in rec else rec[i]
        if a > 0.0 and b <= 0.0:
            missing += 1
        if a <= 0.0 and b > 0.0:
            spurious += 1
        if i not in rec:
            unvisited += 1
        if abs(a - b) > worst:
            worst = abs(a - b)
            worst_at = i
    got_nz = sum(1 for i in range(n_check) if rec.get(i, 0.0) > 0.0)
    p("")
    p("  checked %d vertex indices (all of them: %s)"
      % (n_check, "yes" if n_check == nv else "NO -- INCOMPLETE"))
    p("  pinned recovered       : %d / %d" % (got_nz, n_pin))
    p("  pinned verts lost      : %d" % missing)
    p("  unpinned verts gained  : %d" % spurious)
    p("  indices with no value  : %d" % unvisited)
    p("  max |carried - recovered| = %.6f at vertex %d" % (worst, worst_at))
    p("  8-bit colour step        = %.6f" % TOL)
    ok = (n_check == nv and missing == 0 and spurious == 0
          and unvisited == 0 and worst <= TOL * 1.5 and len(rg) > 0
          and bool(arms_back))
    p("")
    p("  ==> %s" % ("VERIFIED" if ok else "NOT VERIFIED"))
    rep.update(verified=ok, checked=n_check, recovered=got_nz,
               max_abs_error=round(worst, 6), lost=missing, spurious=spurious,
               unvisited=unvisited, quantisation_step=TOL)

    rule("HANDOFF NOTE FOR THE EDITOR LANE")
    p("  On import into UE the FBX importer MUST have vertex colours enabled,")
    p("  or the %r channel is dropped on the UE side and the pin silently" % CHANNEL)
    p("  reverts to zero -- the cloak falls off the character on frame one.")
    p("  A round trip through THIS Blender proves the channel survives Blender's")
    p("  FBX reader. It does NOT prove UE keeps it. That is still UNVERIFIED.")
    with open(REPORT, "w", newline="\n") as fh:
        json.dump(rep, fh, indent=1)
    p("  -> %s" % REPORT)
    shutil.rmtree(WORK, ignore_errors=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
