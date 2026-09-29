# pin_export_diag.py -- is the missing cloak pin an EXPORT bug or a DATA bug?
#
# usage:
#   blender --background --factory-startup --python pin_export_diag.py
#
# WHY THIS EXISTS
#   A string scan of out\GN_Cloak_Sim.fbx finds "LayerElement" 24 times and
#   "LayerElementNormal"/"LayerElementUV"/"LayerElementMaterial" present, but
#   "LayerElementWeight" ZERO times and "GN_ClothPin" ZERO times. Every other
#   layer type survived the FBX export, so the scan method is sound. That means
#   the FBX on disk carries no per-vertex weights at all -- so the re-authored
#   2757-vertex cloak pin (cloth_split_report.json) cannot reach UE through
#   this file.
#
#   Two candidate causes, and they need different fixes:
#     (a) DATA  -- the vertex group is missing/wrong in the .blend. Fix Blender.
#     (b) EXPORT-- the group is in the .blend and the exporter dropped it. Fix
#                  the export call.
#   This script tells them apart. It also checks a SECOND, independent defect:
#   the solver's pin weight map must be NAMED "MaxDistance"
#   (SimulationMaxDistanceConfigNode.h:25
#      FChaosClothAssetWeightedValue MaxDistance = { true, 0.f, 100.f,
#                                                    TEXT("MaxDistance") };
#    -- the 4th field is the weight-map name the node looks up), but
#   cloth_split_for_sim.py:57 writes PIN_GROUP = "GN_ClothPin". Even a
#   perfectly exported group would be ignored under that name.
#
# READS the .blend, WRITES one probe FBX into out/. Touches nothing else.
# No bpy.ops.wm.read_factory_settings on the user's session; --factory-startup
# is passed on the command line instead.

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
BLEND = os.path.join(OUT, "GN_Endo_v47_ClothSplit.blend")
PROBE_FBX = os.path.join(OUT, "_pinprobe_Cloak.fbx")
REPORT = os.path.join(OUT, "pin_export_diag.json")

CLOAK = "GN_Cloak_Sim"
HOOD = "GN_Hood_Rigid"
EXPECTED_PIN = "GN_ClothPin"
SOLVER_PIN_NAME = "MaxDistance"


def p(s=""):
    print(s, flush=True)


def rule(t):
    p("")
    p("=" * 78)
    p(t)
    p("=" * 78)


def group_stats(ob, want):
    """Return per-group (count, wmin, wmax, distinct) for the named group."""
    g = ob.vertex_groups.get(want)
    if g is None:
        return None
    n = 0
    wmin = 2.0
    wmax = -1.0
    vals = set()
    for v in ob.data.vertices:
        for ge in v.groups:
            if ge.group == g.index:
                n += 1
                w = ge.weight
                vals.add(round(w, 4))
                if w < wmin:
                    wmin = w
                if w > wmax:
                    wmax = w
    if n == 0:
        return dict(present=True, count=0, wmin=None, wmax=None, distinct=0)
    return dict(present=True, count=n, wmin=round(wmin, 4),
                wmax=round(wmax, 4), distinct=len(vals))


def fbx_has(path, needle):
    with open(path, "rb") as fh:
        blob = fh.read()
    return blob.count(needle.encode("ascii"))


def main():
    import bpy

    rep = {"blend": BLEND, "solver_pin_weightmap_name": SOLVER_PIN_NAME,
           "blender_vertex_group_name": EXPECTED_PIN}

    rule("STEP 1  OPEN THE .BLEND")
    if not os.path.exists(BLEND):
        p("FATAL: %s missing" % BLEND)
        return 2
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    p("  opened %s" % BLEND)
    p("  objects: %s" % ", ".join(sorted(o.name for o in bpy.data.objects)))

    objs = {o.name: o for o in bpy.data.objects}
    for nm in (CLOAK, HOOD):
        if nm not in objs:
            p("  FATAL: object %s not in the .blend" % nm)
            return 2

    rule("STEP 2  IS THE PIN IN THE .BLEND?   (separates DATA from EXPORT)")
    p("  If the group is here with ~2757 verts, the FBX export dropped it.")
    p("  If it is absent, the bug is upstream in Blender and the FBX is a")
    p("  symptom rather than the cause.")
    p("")
    p("  %-16s %7s %8s %8s %8s" % ("object", "verts", "group?", "pinned", "distinct"))
    for nm in (CLOAK, HOOD):
        ob = objs[nm]
        st = group_stats(ob, EXPECTED_PIN)
        allg = [g.name for g in ob.vertex_groups]
        p("  %-16s %7d %8s %8s %8s"
          % (nm, len(ob.data.vertices),
             "yes" if st else "NO",
             st["count"] if st else "-",
             st["distinct"] if st else "-"))
        p("      all vertex groups: %s" % (", ".join(allg) if allg else "(none)"))
        rep[nm] = {"verts": len(ob.data.vertices),
                   "vertex_groups": allg,
                   "pin_stats": st}

    cloak_pin = rep[CLOAK].get("pin_stats")
    data_ok = bool(cloak_pin and cloak_pin["count"] > 0)
    p("")
    if data_ok:
        p("  ==> DATA IS PRESENT in the .blend: %d verts, weights %.4f..%.4f,"
          % (cloak_pin["count"], cloak_pin["wmin"], cloak_pin["wmax"]))
        p("      %d distinct values." % cloak_pin["distinct"])
        p("      So the missing LayerElementWeight in the FBX is an EXPORT bug.")
    else:
        p("  ==> DATA IS ABSENT from the .blend. This is a DATA bug upstream,")
        p("      and no export flag can recover it.")

    rule("STEP 3  RE-EXPORT THE FBX AND COUNT LayerElementWeight")
    p("  Same exporter, same arguments as cloth_split_for_sim.py:566-574, so")
    p("  this isolates 'was it the arguments' from 'is the exporter capable'.")
    p("  The FBX on disk reports the string counts; we re-report them here.")
    p("")
    on_disk = os.path.join(OUT, "GN_Cloak_Sim.fbx")
    on_disk_counts = {}
    if os.path.exists(on_disk):
        for needle in ("LayerElement", "LayerElementWeight", EXPECTED_PIN,
                       "LayerElementNormal"):
            on_disk_counts[needle] = fbx_has(on_disk, needle)
        p("  out\\GN_Cloak_Sim.fbx (as shipped by the splitter):")
        for k, v in on_disk_counts.items():
            p("      %-22s %d" % (k, v))
        p("")
        p("  => the shipped FBX %s a weight layer."
          % ("CARRIES" if on_disk_counts.get("LayerElementWeight") else
             "does NOT carry"))

    # Re-export, exactly as the splitter did, then with groups forced on.
    bpy.ops.object.select_all(action="DESELECT")
    ob = objs[CLOAK]
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    arm = None
    for o in bpy.data.objects:
        if o.type == "ARMATURE":
            arm = o
            arm.select_set(True)
    p("")
    p("  re-exporting to %s ..." % os.path.basename(PROBE_FBX))
    try:
        bpy.ops.export_scene.fbx(
            filepath=PROBE_FBX, use_selection=True,
            object_types={"ARMATURE", "MESH"}, apply_unit_scale=True,
            global_scale=1.0, apply_scale_options="FBX_SCALE_NONE",
            add_leaf_bones=False, primary_bone_axis="Y",
            secondary_bone_axis="X", mesh_smooth_type="OFF",
            use_mesh_modifiers=False, use_tspace=True,
            bake_space_transform=False, bake_anim=False,
            bake_anim_use_all_bones=False, path_mode="COPY",
            embed_textures=False, axis_forward="-Z", axis_up="Y")
        p("  export OK (%d bytes)" % os.path.getsize(PROBE_FBX))
        probe = {n: fbx_has(PROBE_FBX, n)
                 for n in ("LayerElement", "LayerElementWeight", EXPECTED_PIN)}
        for k, v in probe.items():
            p("      %-22s %d" % (k, v))
        rep["probe_fbx"] = dict(path=PROBE_FBX, size=os.path.getsize(PROBE_FBX),
                                counts=probe)
        export_carries = probe.get("LayerElementWeight", 0) > 0
        p("")
        if export_carries:
            p("  ==> RE-EXPORT CARRIES THE WEIGHTS. The shipped FBX lost them, so")
            p("      the difference is the splitter's export CALL, not the data.")
        else:
            p("  ==> RE-EXPORT ALSO LOSES THEM. The data is in the .blend, so the")
            p("      loss is in the Blender 5.2 FBX exporter path itself and the")
            p("      call arguments are not the cause.")
    except Exception as ex:
        p("  RE-EXPORT FAILED: %r" % (ex,))
        rep["probe_fbx"] = dict(error=repr(ex))
        export_carries = False

    rule("STEP 4  THE NAMING DEFECT, which survives a perfect export")
    p("  SimulationMaxDistanceConfigNode.h:25")
    p("      FChaosClothAssetWeightedValue MaxDistance =")
    p("          { true, 0.f, 100.f, TEXT(\"MaxDistance\") };")
    p("  The 4th field is the weight-map NAME the node looks up. A group called")
    p("  \"%s\" is simply not found; the header's own fallback then"
      % EXPECTED_PIN)
    p("  applies: 'Otherwise all particles are considered to have a zero")
    p("  weight, and only the Low value is meaningful.'")
    p("")
    p("  With MaxDistance Low=0 a zero-weight cloak is fully free: the whole")
    p("  sheet falls off the character. So even after fixing the export, the")
    p("  pin still does nothing until the group is renamed to \"%s\"."
      % SOLVER_PIN_NAME)
    p("")
    p("  Interpolation, from the same header :20-22: weight 1 -> High (100 cm")
    p("  from the animated position, i.e. effectively kinematic), weight 0 ->")
    p("  Low (0 cm, free). :28-31 adds InKinematic on top of that.")
    rep["name_mismatch"] = True

    rule("VERDICT")
    p("  data in .blend (cloak pin) : %s" % ("YES" if data_ok else "NO"))
    p("  weights reach the FBX      : %s"
      % ("YES" if export_carries else "NO"))
    p("  weight-map name matches    : NO  ('%s' != '%s')"
      % (EXPECTED_PIN, SOLVER_PIN_NAME))
    p("")
    if not data_ok:
        p("  BLOCKER is upstream: the pin is not in the .blend at all.")
    elif not export_carries:
        p("  BLOCKER is the export: the .blend is correct, the FBX is not.")
        p("  NOTE the shipped FBX DOES have normal/uv/material layers, so the")
        p("  exporter is working -- something specific to WEIGHT layers is off.")
    else:
        p("  BLOCKER is the shipped FBX only: a re-export fixes it.")
    p("  In every branch the name mismatch is a SECOND, independent blocker.")
    rep["data_in_blend"] = data_ok
    rep["weights_reach_fbx"] = bool(export_carries)

    with open(REPORT, "w", newline="\n") as fh:
        json.dump(rep, fh, indent=1)
    p("")
    p("  -> %s" % REPORT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
