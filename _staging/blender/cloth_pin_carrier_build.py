# cloth_pin_carrier_build.py -- emit the cloak FBX with a solver-readable pin.
#
# usage:
#   blender --background --factory-startup --python cloth_pin_carrier_build.py
#
# WHY THIS SCRIPT EXISTS
#   cloth_split_for_sim.py ships GN_Cloak_Sim.fbx carrying NO pin. That is not
#   a bug in the splitter's logic -- its .blend is correct, 2757 verts at
#   0.1700..1.0000 across 158 distinct values -- it is a limit of Blender 5.2's
#   FBX exporter, proven by three controls in pin_name_mechanism_test.py:
#
#     A  vertex group "GN_ClothPin", armature exported      -> DROPPED
#     B  the same 2757 weights written into bone group "head" -> SURVIVES
#     C  as-is, armature excluded                            -> DROPPED
#
#   => the exporter emits a vertex group only when its name matches an armature
#      bone. "GN_ClothPin" matches nothing, so the group is discarded silently:
#      no warning, no error, a smaller file that looks fine.
#
#   The name cannot simply be changed to a bone name, because the cloth solver
#   does not want a bone name. SimulationMaxDistanceConfigNode.h:25
#       FChaosClothAssetWeightedValue MaxDistance = { true, 0.f, 100.f,
#                                                    TEXT("MaxDistance") };
#   looks up a weight map called exactly "MaxDistance", and :20-22 falls back
#   to "all particles ... zero weight" when it finds none -- i.e. a cloak with
#   no pin at all, which falls off the character on the first frame.
#
# WHAT IT DOES
#   Carries the pin in a vertex-COLOUR channel named "MaxDistance". Colour
#   layers are per-corner mesh data, not bone-addressed, so FBX always keeps
#   them. Validated by pin_carrier_fix_test.py: 2757/2757 verts recovered,
#   0 lost, 0 spurious, max abs error 0.003432 against an 8-bit step of 0.003922.
#
#   The source vertex group is LEFT IN PLACE in the .blend. The colour channel
#   is added alongside it, so this is additive and reversible, and the .blend on
#   disk is never saved.
#
# OUTPUT
#   out\GN_Cloak_Sim_PinFix.fbx   the mesh, ready for the editor lane
#   out\cloth_pin_carrier.json    the verification numbers
#
# The original out\GN_Cloak_Sim.fbx is NOT overwritten. The splitter's output is
# the 65/65-verified artefact for the topology work and must stay reproducible.

import json
import os
import shutil
import sys

import bpy  # module level: the helpers below are module functions

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
BLEND = os.path.join(OUT, "GN_Endo_v47_ClothSplit.blend")
DST = os.path.join(OUT, "GN_Cloak_Sim_PinFix.fbx")
REPORT = os.path.join(OUT, "cloth_pin_carrier.json")
WORK = os.path.join(OUT, "_pinfixtmp")

CLOAK = "GN_Cloak_Sim"
HOOD = "GN_Hood_Rigid"
PIN = "GN_ClothPin"
CHANNEL = "MaxDistance"
TOL = 1.0 / 255.0


def p(s=""):
    print(s, flush=True)


def rule(t):
    p("")
    p("=" * 78)
    p(t)
    p("=" * 78)


def read_pin(ob):
    g = ob.vertex_groups.get(PIN)
    if g is None:
        return None, None
    w = {}
    for v in ob.data.vertices:
        for ge in v.groups:
            if ge.group == g.index and ge.weight > 0.0:
                w[v.index] = ge.weight
    return g, w


def export_cloak(path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name == CLOAK:
            o.select_set(True)
    for o in bpy.data.objects:
        if o.type == "ARMATURE":
            o.select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects[CLOAK]
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True,
        object_types={"ARMATURE", "MESH"}, apply_unit_scale=True,
        global_scale=1.0, apply_scale_options="FBX_SCALE_NONE",
        add_leaf_bones=False, primary_bone_axis="Y",
        secondary_bone_axis="X", mesh_smooth_type="OFF",
        use_mesh_modifiers=False, use_tspace=True, bake_space_transform=False,
        bake_anim=False, bake_anim_use_all_bones=False, path_mode="COPY",
        embed_textures=False, axis_forward="-Z", axis_up="Y")


def main():
    if not os.path.exists(BLEND):
        p("FATAL: %s missing" % BLEND)
        return 2
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)

    rep = {"source_blend": BLEND, "output_fbx": DST,
           "pin_vertex_group": PIN, "colour_channel": CHANNEL,
           "solver_weightmap_name": CHANNEL,
           "blender": bpy.app.version_string}

    rule("STEP 1  OPEN THE SPLITTER'S .blend (read-only; never saved)")
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    cloak = bpy.data.objects[CLOAK]
    hood = bpy.data.objects[HOOD]
    g, src = read_pin(cloak)
    if g is None or not src:
        p("FATAL: no pin on %s" % CLOAK)
        return 2
    nv = len(cloak.data.vertices)
    p("  %s : %d verts, %d pinned, weights %.4f..%.4f, %d distinct"
      % (CLOAK, nv, len(src), min(src.values()), max(src.values()),
         len(set(round(x, 4) for x in src.values()))))

    # The hood must NOT get a pin channel. It is excluded from simulation and
    # bone-driven; a MaxDistance channel on it would invite exactly the wrong
    # action in the editor.
    gh, hsrc = read_pin(hood)
    p("  %s : %d verts, %d pinned -- deliberately NOT given the channel"
      % (HOOD, len(hood.data.vertices), len(hsrc) if hsrc else 0))
    rep["cloak"] = dict(verts=nv, pinned=len(src),
                        wmin=round(min(src.values()), 4),
                        wmax=round(max(src.values()), 4),
                        distinct=len(set(round(x, 4) for x in src.values())))
    rep["hood"] = dict(verts=len(hood.data.vertices),
                       pinned=len(hsrc) if hsrc else 0,
                       channel_written=False)

    rule("STEP 2  ADD THE %r COLOUR CHANNEL" % CHANNEL)
    me = cloak.data
    if CHANNEL in me.color_attributes:
        me.color_attributes.remove(me.color_attributes[CHANNEL])
    attr = me.color_attributes.new(name=CHANNEL, type="FLOAT_COLOR",
                                   domain="POINT")
    for i in range(nv):
        w = src.get(i, 0.0)
        attr.data[i].color = (w, w, w, 1.0)
    p("  wrote %r as FLOAT_COLOR/POINT: %d non-zero, %d zero"
      % (CHANNEL, len(src), nv - len(src)))
    p("  the source group %r is untouched" % PIN)

    rule("STEP 3  EXPORT (splitter's exact arguments, both sheets untouched)")
    export_cloak(DST)
    p("  -> %s (%d bytes)" % (DST, os.path.getsize(DST)))
    with open(DST, "rb") as fh:
        blob = fh.read()
    counts = {n: blob.count(n.encode("ascii")) for n in
              ("LayerElementColor", CHANNEL, PIN, "LayerElementWeight",
               "GN_Cloak_Sim")}
    for k, v in counts.items():
        p("      %-22s %d" % (k, v))
    rep["fbx_bytes"] = os.path.getsize(DST)
    rep["fbx_string_counts"] = counts

    rule("STEP 4  VERIFY BY ROUND TRIP, ALL VERTEX INDICES")
    tmp = os.path.join(WORK, "verify.fbx")
    shutil.copyfile(DST, tmp)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=tmp)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes:
        p("  FATAL: nothing imported back")
        return 1
    ob = meshes[0]
    got = ob.data.color_attributes.get(CHANNEL)
    p("  mesh %s: %d verts (expected %d)" % (ob.name, len(ob.data.vertices), nv))
    p("  channel %r present: %s, domain %s" % (CHANNEL, got is not None,
                                               got.domain if got else "-"))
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
            vi = ob.data.loops[li].vertex_index
            v = el.color[0]
            if vi not in rec or v > rec[vi]:
                rec[vi] = v
    n_check = min(nv, len(rec))
    worst = 0.0
    worst_at = -1
    missing = spurious = unvisited = 0
    for i in range(n_check):
        a = src.get(i, 0.0)
        if i not in rec:
            unvisited += 1
            b = 0.0
        else:
            b = rec[i]
        if a > 0.0 and b <= 0.0:
            missing += 1
        if a <= 0.0 and b > 0.0:
            spurious += 1
        if abs(a - b) > worst:
            worst = abs(a - b)
            worst_at = i
    got_nz = sum(1 for i in range(n_check) if rec.get(i, 0.0) > 0.0)
    p("")
    p("  checked %d vertex indices (all of them: %s)"
      % (n_check, "yes" if n_check == nv else "NO -- INCOMPLETE"))
    p("  pinned recovered       : %d / %d" % (got_nz, len(src)))
    p("  pinned verts lost      : %d" % missing)
    p("  unpinned verts gained  : %d" % spurious)
    p("  indices with no value  : %d" % unvisited)
    p("  max |source - recovered| = %.6f at vertex %d" % (worst, worst_at))
    p("  8-bit colour step        = %.6f" % TOL)
    ok = (n_check == nv and missing == 0 and spurious == 0
          and unvisited == 0 and worst <= TOL * 1.5)
    p("")
    p("  ==> %s" % ("VERIFIED" if ok else "NOT VERIFIED"))
    rep.update(verified=ok, checked=n_check, recovered=got_nz,
               max_abs_error=round(worst, 6), lost=missing,
               spurious=spurious, unvisited=unvisited,
               quantisation_step=TOL)

    rule("HANDOFF NOTE FOR THE EDITOR LANE")
    p("  This file is the CLOAK ONLY. %s is a separate sheet and is NOT in" % HOOD)
    p("  it, by design: the hood is a closed torus with 0 boundary edges and")
    p("  cannot be simulated, so it is bone-driven and must not enter a cloth")
    p("  asset at all. See the apply document for the exclusion route.")
    p("")
    p("  On import into UE the FBX importer MUST have vertex colours enabled,")
    p("  or the %r channel is dropped on the UE side and the" % CHANNEL)
    p("  pin silently reverts to zero. That is the same class of silent loss")
    p("  this whole script exists to remove, so it is the read to make.")

    with open(REPORT, "w", newline="\n") as fh:
        json.dump(rep, fh, indent=1)
    p("")
    p("  -> %s" % REPORT)
    shutil.rmtree(WORK, ignore_errors=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
