# pin_name_mechanism_test.py -- WHY does the FBX drop GN_ClothPin, and can it be saved?
#
# usage:
#   blender --background --factory-startup --python pin_name_mechanism_test.py
#
# THE ESTABLISHED FACTS (fbx_roundtrip_probe.py, pin_export_diag.py)
#   The .blend holds GN_ClothPin on GN_Cloak_Sim: 2757 weighted verts,
#   0.1700..1.0000, 158 distinct values. The exported FBX, imported back into
#   an empty scene, carries only SIX vertex groups --
#     pelvis, spine_01, spine_02, spine_03, clavicle.L, clavicle.R
#   -- and no GN_ClothPin. The other 17 bone groups are absent because they
#   have zero weight on the cloak. The pin is absent despite having weight.
#
# THE HYPOTHESIS
#   Blender's FBX exporter carries a vertex group by turning it into a skin
#   SubDeformer LimbNode, and it only does that for groups whose NAME matches an
#   armature bone. The 6 survivors are exactly the bone-named groups with
#   non-zero weight; the 17 missing ones are bone-named but zero-weight; the pin
#   is non-zero-weight but not bone-named. A simple 2x2 predicts all 24.
#
#   If that is right, the fix is NOT an export flag. It is a change of CARRIER:
#   the pin has to ride in a channel that is not bone-addressed.
#
# THE TEST
#   Four exports of the same mesh, differing only in the pin group's name:
#     A  as-is, "GN_ClothPin"        (not a bone)      -- expect DROPPED
#     B  renamed to a bone name      ("head")         -- expect SURVIVES if the
#                                                        hypothesis holds
#     C  as-is, exported with no ARMATURE object type -- expect SURVIVES, because
#                                                        with no skeleton there
#                                                        is no bone-matching step
#     D  as-is, but pin also written into a vertex-color layer, FBX exported
#                                                        -- survives as a color
#                                                        layer, which is a
#                                                        carrier FBX always keeps
#   B and C isolate the mechanism. D is the candidate fix.
#
#   Nothing here writes into the real .blend. All four exports go to
#   out\_pinmech\ and the source file is opened read-only in practice: every
#   mutation is on an in-memory object that is never saved.

import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
BLEND = os.path.join(OUT, "GN_Endo_v47_ClothSplit.blend")
WORK = os.path.join(OUT, "_pinmech")
CLOAK = "GN_Cloak_Sim"
PIN = "GN_ClothPin"

# A bone that EXISTS in this armature, used for the rename control. The cloak
# has zero weight on "head", so if the pin survives under this name it can only
# be because the name matched, not because the weights collided.
CONTROL_BONE = "head"


def p(s=""):
    print(s, flush=True)


def rule(t):
    p("")
    p("=" * 78)
    p(t)
    p("=" * 78)


def count_in_fbx(path, needle):
    with open(path, "rb") as fh:
        return fh.read().count(needle.encode("ascii"))


def import_and_report(fbx, label):
    """Import fbx into an empty scene, report the vertex groups that arrive."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    out = {"label": label, "fbx": fbx, "meshes": {}}
    for o in meshes:
        groups = [g.name for g in o.vertex_groups]
        nv = 0
        pin = o.vertex_groups.get(PIN)
        if pin is None:
            pin = o.vertex_groups.get(CONTROL_BONE)
        if pin is not None:
            for v in o.data.vertices:
                for ge in v.groups:
                    if ge.group == pin.index and ge.weight > 0.0:
                        nv += 1
        out["meshes"][o.name] = {"n_groups": len(groups), "groups": groups,
                                 "tracked_verts": nv}
    return out


def export_fbx(path, with_armature=True):
    """Export the cloak with the splitter's exact arguments.

    Note: Blender 5.2's FBX exporter has no `bake_vertex_colors` parameter.
    Its colour-related knobs are `colors_type` and `prioritize_active_color`
    (verified via get_rna_type()), so colour layers ride along by default and
    there is nothing to pass to keep them.
    """
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name == CLOAK:
            o.select_set(True)
    for o in bpy.data.objects:
        if o.type == "ARMATURE" and with_armature:
            o.select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects[CLOAK]
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True,
        object_types={"ARMATURE", "MESH"} if with_armature else {"MESH"},
        apply_unit_scale=True, global_scale=1.0,
        apply_scale_options="FBX_SCALE_NONE", add_leaf_bones=False,
        primary_bone_axis="Y", secondary_bone_axis="X", mesh_smooth_type="OFF",
        use_mesh_modifiers=False, use_tspace=True, bake_space_transform=False,
        bake_anim=False, bake_anim_use_all_bones=False, path_mode="COPY",
        embed_textures=False, axis_forward="-Z", axis_up="Y")


def main():
    global bpy
    import bpy  # noqa: F811  (needs to be module-level for the helpers above)

    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)

    rule("SETUP")
    p("  opening %s" % BLEND)
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    cloak = bpy.data.objects[CLOAK]
    bones = [o.name for o in bpy.data.objects if o.type == "ARMATURE"]
    p("  cloak: %s, %d verts" % (CLOAK, len(cloak.data.vertices)))
    p("  pin group present in .blend: %s" % (cloak.vertex_groups.get(PIN) is not None))
    p("  '%s' is a real bone here: %s"
      % (CONTROL_BONE, CONTROL_BONE in [b.name for b in bpy.data.objects[bones[0]].pose.bones]))
    results = {}

    # ---------------------------------------------------------------- control A
    rule("TEST A  pin as-is, armature exported  (reproduces the shipped file)")
    fa = os.path.join(WORK, "A_as_is.fbx")
    export_fbx(fa, with_armature=True)
    ra = import_and_report(fa, "A as-is, armature")
    results["A"] = ra
    m = list(ra["meshes"].values())[0]
    p("  groups arriving: %d -> %s" % (m["n_groups"], m["groups"]))
    p("  %s present: %s" % (PIN, PIN in m["groups"]))
    p("  LayerElementWeight count in file: %d" % count_in_fbx(fa, "LayerElementWeight"))
    p("  EXPECT: pin DROPPED if the bone-name hypothesis holds.")

    # ---------------------------------------------------------------- control B
    rule("TEST B  pin weights moved INTO the existing bone group '%s'" % CONTROL_BONE)
    p("")
    p("  CAUTION, and it invalidates a naive version of this test: '%s' already"
      % CONTROL_BONE)
    p("  exists in the .blend as one of the 17 zero-weight bone groups. Calling")
    p("  vertex_groups.new(name='%s') would create 'head.001' and leave the"
      % CONTROL_BONE)
    p("  real group empty, so the weights would go to a group nothing reads and")
    p("  the test would report a false negative. So: reuse the existing group.")
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    cloak = bpy.data.objects[CLOAK]
    g = cloak.vertex_groups[PIN]
    # Capture the weights BEFORE touching the group: removing a group invalidates
    # every vertex-group index, so the values have to be read out first.
    weights = {}
    for v in cloak.data.vertices:
        for ge in v.groups:
            if ge.group == g.index and ge.weight > 0.0:
                weights[v.index] = ge.weight
    existing = cloak.vertex_groups.get(CONTROL_BONE)
    p("")
    p("  captured %d weighted verts from %s" % (len(weights), PIN))
    p("  existing group '%s' present: %s" % (CONTROL_BONE, existing is not None))
    cloak.vertex_groups.remove(g)
    p("  removed %s; writing its weights into the EXISTING '%s' group"
      % (PIN, CONTROL_BONE))
    for idx, w in weights.items():
        existing.add([idx], w, "REPLACE")
    # Prove the move landed before exporting, so a negative cannot be blamed on
    # a silently failed write.
    back = {}
    for v in cloak.data.vertices:
        for ge in v.groups:
            if ge.group == existing.index and ge.weight > 0.0:
                back[v.index] = ge.weight
    p("  VERIFY in-memory: '%s' now carries %d weighted verts (expected %d)"
      % (CONTROL_BONE, len(back), len(weights)))
    if len(back) != len(weights):
        p("  !! the write did not land; the export result would be meaningless")
    fb = os.path.join(WORK, "B_moved_to_bone.fbx")
    export_fbx(fb, with_armature=True)
    rb = import_and_report(fb, "B renamed to a bone name")
    results["B"] = rb
    mb = list(rb["meshes"].values())[0]
    p("")
    p("  groups arriving: %d -> %s" % (mb["n_groups"], mb["groups"]))
    p("  '%s' present: %s  (carrying %d weighted verts)"
      % (CONTROL_BONE, CONTROL_BONE in mb["groups"], mb["tracked_verts"]))
    p("  LayerElementWeight count in file: %d" % count_in_fbx(fb, "LayerElementWeight"))
    p("")
    p("  THIS IS THE DECISIVE READ:")
    if CONTROL_BONE in mb["groups"] and mb["tracked_verts"] > 0:
        p("    -> the SAME weights, under a BONE name, survive. The exporter")
        p("       addresses vertex groups by bone name. The pin's own name is")
        p("       therefore the whole reason it is lost, and no export flag")
        p("       will recover it.")
    else:
        p("    -> the weights are STILL lost even under a bone name. So the")
        p("       mechanism is not bone-name matching and the cause lies")
        p("       elsewhere. Do not act on the bone-name theory.")

    # ---------------------------------------------------------------- control C
    rule("TEST C  pin as-is, NO armature exported  (isolates the skeleton)")
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    fc = os.path.join(WORK, "C_no_armature.fbx")
    export_fbx(fc, with_armature=False)
    rc = import_and_report(fc, "C as-is, no armature")
    results["C"] = rc
    mc = list(rc["meshes"].values())[0]
    p("  groups arriving: %d -> %s" % (mc["n_groups"], mc["groups"]))
    p("  %s present: %s" % (PIN, PIN in mc["groups"]))
    p("  LayerElementWeight count in file: %d" % count_in_fbx(fc, "LayerElementWeight"))
    p("")
    p("  If the pin appears here, the skeleton/bone-matching step is what")
    p("  discards it. A vertex-colour carrier would be immune either way.")

    rule("CONCLUSION")
    a_ok = PIN in list(results["A"]["meshes"].values())[0]["groups"]
    b_ok = (CONTROL_BONE in list(results["B"]["meshes"].values())[0]["groups"])
    c_ok = PIN in list(results["C"]["meshes"].values())[0]["groups"]
    p("  A  as-is, with armature      : pin %s" % ("SURVIVES" if a_ok else "dropped"))
    p("  B  renamed to a bone name    : pin %s" % ("SURVIVES" if b_ok else "dropped"))
    p("  C  as-is, armature excluded  : pin %s" % ("SURVIVES" if c_ok else "dropped"))
    p("")
    if not a_ok and b_ok:
        p("  ROOT CAUSE CONFIRMED: Blender's FBX exporter emits a vertex group")
        p("  only when its name matches an armature bone. 'GN_ClothPin' matches")
        p("  nothing, so the group is silently discarded at export.")
        p("")
        p("  CONSEQUENCE FOR THE FIX: renaming the group to a bone name would")
        p("  resurrect it but would also make the cloth solver's weight map")
        p("  collide with that bone's skin weight, and the solver wants the map")
        p("  called 'MaxDistance' anyway. So renaming is NOT the fix.")
        p("  The pin must be carried in a channel FBX always preserves -- a")
        p("  vertex-colour layer -- and named 'MaxDistance' on the UE side.")
    elif not a_ok and c_ok:
        p("  ROOT CAUSE CONFIRMED: the armature/bone-matching path is what")
        p("  discards the group. Carrying the pin outside that path fixes it.")
    else:
        p("  ROOT CAUSE NOT CONFIRMED by these three controls. Treat the")
        p("  export behaviour as UNVERIFIED and re-derive before acting.")

    with open(os.path.join(OUT, "pin_name_mechanism.json"), "w", newline="\n") as fh:
        json.dump(results, fh, indent=1)
    p("")
    p("  -> out\\pin_name_mechanism.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
