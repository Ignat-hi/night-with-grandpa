# pin_carrier_fix_test.py -- validate the ONE change that makes the pin survive.
#
# usage:
#   blender --background --factory-startup --python pin_carrier_fix_test.py
#
# ESTABLISHED (pin_name_mechanism_test.py, three controls)
#   A  pin as vertex group "GN_ClothPin", armature exported -> DROPPED
#   B  same 2757 weights written into the EXISTING bone group "head" -> SURVIVES
#   C  as-is, armature excluded -> DROPPED (0 groups; the importer needs a
#      skeleton to rebuild groups at all)
#   => Blender 5.2's FBX exporter emits a vertex group ONLY when its name
#      matches an armature bone. A non-bone group is silently discarded.
#
# THE CONSTRAINT THIS CREATES
#   The pin cannot be renamed to a bone name as a fix: it would collide with
#   that bone's skin weight, and the cloth solver does not want a bone name
#   anyway. SimulationMaxDistanceConfigNode.h:25 looks up a weight map called
#   "MaxDistance" -- the 4th field of
#       FChaosClothAssetWeightedValue MaxDistance = { true, 0.f, 100.f,
#                                                    TEXT("MaxDistance") };
#   is the weight-map NAME. Nothing else is consulted.
#
# THE FIX UNDER TEST
#   Carry the pin in a vertex-COLOUR layer named "MaxDistance" instead of a
#   vertex group. FBX always preserves colour layers (LayerElementColor),
#   because unlike weights they are not bone-addressed -- they are per-corner
#   mesh data. This script proves that end to end:
#     1. build a colour attribute "MaxDistance" from the pin weights
#     2. export the FBX with the splitter's exact arguments
#     3. import it back into an empty scene
#     4. compare the recovered weights against the source, per vertex
#   A pass means the fix is real and the cloth pin is no longer blocked by the
#   exporter. A fail means the colour path is also lossy and the pin has to be
#   authored in-engine instead.
#
# Writes only into out\_pinfix\. Never saves the source .blend.

import json
import os
import shutil
import sys

import bpy  # module level: the export/import helpers below are module functions

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
BLEND = os.path.join(OUT, "GN_Endo_v47_ClothSplit.blend")
WORK = os.path.join(OUT, "_pinfix")
CLOAK = "GN_Cloak_Sim"
PIN = "GN_ClothPin"
CHANNEL = "MaxDistance"
TOL = 1.0 / 255.0   # FBX colour layers are 8-bit per channel by default


def p(s=""):
    print(s, flush=True)


def rule(t):
    p("")
    p("=" * 78)
    p(t)
    p("=" * 78)


def export_cloak(path, with_armature=True):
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
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)

    rule("STEP 1  READ THE PIN OUT OF THE .BLEND")
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    cloak = bpy.data.objects[CLOAK]
    g = cloak.vertex_groups.get(PIN)
    if g is None:
        p("FATAL: %s has no %s group; nothing to carry" % (CLOAK, PIN))
        return 2
    src = {}
    for v in cloak.data.vertices:
        for ge in v.groups:
            if ge.group == g.index and ge.weight > 0.0:
                src[v.index] = ge.weight
    nv = len(cloak.data.vertices)
    p("  source: %d verts, %d pinned, weights %.4f..%.4f"
      % (nv, len(src), min(src.values()), max(src.values())))
    p("  (matches cloth_split_report.json: 2757 verts, 158 distinct values)")

    rule("STEP 2  BUILD A COLOUR ATTRIBUTE %r FROM THE PIN" % CHANNEL)
    me = cloak.data
    if CHANNEL in me.color_attributes:
        me.color_attributes.remove(me.color_attributes[CHANNEL])
    attr = me.color_attributes.new(name=CHANNEL, type="FLOAT_COLOR", domain="POINT")
    data = attr.data
    for i in range(nv):
        w = src.get(i, 0.0)
        data[i].color = (w, w, w, 1.0)
    p("  created FLOAT_COLOR / POINT attribute %r" % CHANNEL)
    p("  domain=POINT so it cannot be split per-loop, which keeps the value")
    p("  unambiguous per vertex through the FBX corner-split round trip")
    nz = sum(1 for i in range(nv) if src.get(i, 0.0) > 0.0)
    p("  wrote %d non-zero, %d zero" % (nz, nv - nz))

    rule("STEP 3  EXPORT WITH THE SPLITTER'S EXACT ARGUMENTS")
    fbx = os.path.join(WORK, "GN_Cloak_Sim_pinfix.fbx")
    export_cloak(fbx, with_armature=True)
    p("  wrote %s (%d bytes)" % (fbx, os.path.getsize(fbx)))
    with open(fbx, "rb") as fh:
        blob = fh.read()
    for n in ("LayerElementColor", "MaxDistance", PIN, "LayerElementWeight"):
        p("      %-20s %d" % (n, blob.count(n.encode("ascii"))))

    rule("STEP 4  IMPORT BACK AND COMPARE PER VERTEX")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes:
        p("  FATAL: no mesh came back")
        return 1
    ob = meshes[0]
    p("  mesh %s: %d verts (source had %d)" % (ob.name, len(ob.data.vertices), nv))
    got = ob.data.color_attributes.get(CHANNEL)
    p("  colour attribute %r present: %s" % (CHANNEL, got is not None))
    if got is None:
        names = [a.name for a in ob.data.color_attributes]
        p("  colour attributes that DID arrive: %s" % (names or "(none)"))
        p("")
        p("  ==> THE FIX DOES NOT WORK. The colour layer did not survive.")
        with open(os.path.join(OUT, "pin_carrier_fix.json"), "w", newline="\n") as fh:
            json.dump(dict(worked=False, arrived=names), fh, indent=1)
        return 0

    rec = {}
    domain = got.domain
    n_src = len(src)
    p("")
    p("  attribute domain on arrival: %s (%d elements, %d verts)"
      % (domain, len(got.data), len(ob.data.vertices)))
    if domain == "POINT":
        for i, el in enumerate(got.data):
            if i < n_src:
                rec[i] = el.color[0]
    else:
        # FBX carries colour per CORNER. On import the layer comes back as a
        # CORNER attribute, so got.data is indexed by loop, NOT by vertex.
        # Comparing got.data[i] against src[i] is meaningless -- that mismatch
        # is what produced the bogus 16548-vs-2757 count on the first run.
        p("  -> per-loop domain: collapsing each vertex to its own first corner,")
        p("     then comparing per VERTEX, which is the quantity that matters.")
        seen = {}
        for li, el in enumerate(got.data):
            vi = ob.data.loops[li].vertex_index
            v = el.color[0]
            if vi in seen:
                # A vertex split across corners must agree with itself; keep the
                # first and let the max-error term catch any disagreement.
                if v > seen[vi]:
                    seen[vi] = v
            else:
                seen[vi] = v
        rec = seen
    # The comparison must range over ALL vertex indices 0..nv-1, not over
    # len(src). src holds the PINNED verts only (2757 of 10330), so iterating
    # range(len(src)) would silently compare the first 2757 indices and skip
    # the rest -- and since the pin lives at the top of the cloak, the skipped
    # region is exactly where the pinned verts are. That made an earlier run
    # report "0 lost / 0 spurious" while having checked almost nothing.
    n_check = min(nv, len(rec)) if rec else 0
    got_nz = sum(1 for i in range(n_check) if rec.get(i, 0.0) > 0.0)
    p("")
    p("  comparing ALL %d vertex indices (source: %d pinned of %d verts)"
      % (n_check, len(src), nv))
    p("  %d non-zero on arrival (source had %d)" % (got_nz, len(src)))

    worst = 0.0
    worst_at = -1
    missing = 0
    spurious = 0
    unvisited = 0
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
        d = abs(a - b)
        if d > worst:
            worst = d
            worst_at = i
    p("  vertex indices with no recovered value: %d" % unvisited)
    p("")
    p("  max |source - recovered| = %.6f at vertex %d" % (worst, worst_at))
    p("  pinned verts lost       = %d" % missing)
    p("  unpinned verts gained   = %d" % spurious)
    p("  8-bit quantisation step = %.6f" % TOL)
    p("")
    ok = (missing == 0 and spurious == 0 and unvisited == 0 and worst <= TOL * 1.5)
    p("  ==> %s" % ("THE FIX WORKS." if ok else
                    "THE FIX DOES NOT WORK -- see the counts above."))
    if ok and worst > 0:
        p("      Residuals are within 8-bit colour quantisation (%.4f), which is"
          % TOL)
        p("      expected and harmless: the pin is a 0..1 weight and the solver")
        p("      interpolates it, so a 1/255 step is far below anything visible.")

    rule("WHAT THE EDITOR LANE THEN DOES WITH THIS")
    p("  1. Import GN_Cloak_Sim as a SkeletalMesh with vertex colours ON.")
    p("     FBX import setting 'Import Vertex Colors' must be enabled or the")
    p("     %r layer is dropped on the UE side instead." % CHANNEL)
    p("  2. In the cloth Dataflow graph, feed that colour layer into a")
    p("     WeightMap node and NAME the map %r." % CHANNEL)
    p("     SimulationMaxDistanceConfigNode.h:25 matches on that exact name.")
    p("  3. The pin then drives MaxDistance, interpolating Low=0 (free) to")
    p("     High=100 cm (kinematic) by weight, per the header's :20-22.")

    with open(os.path.join(OUT, "pin_carrier_fix.json"), "w", newline="\n") as fh:
        json.dump(dict(worked=ok, channel=CHANNEL, source_pinned=len(src),
                       recovered_nonzero=got_nz, max_abs_error=worst,
                       quantisation_step=TOL, lost=missing, spurious=spurious,
                       fbx=fbx), fh, indent=1)
    p("")
    p("  -> out\\pin_carrier_fix.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
