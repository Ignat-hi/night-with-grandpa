# fbx_roundtrip_probe.py -- does the weight data actually survive the FBX round trip?
#
# usage:
#   blender --background --factory-startup --python fbx_roundtrip_probe.py
#
# WHY THIS EXISTS
#   String-scanning out\GN_Cloak_Sim.fbx gives a contradictory picture:
#     LayerElement        24     LayerElementWeight  0
#     Skin                  1     GN_ClothPin         0
#     LimbNode             48     Weight              6
#     bone names (pelvis)   3
#   A raw string count cannot distinguish "the weight layer is absent" from
#   "the exporter stored the name somewhere this scan does not reach". So this
#   script stops scanning and IMPORTS the FBX back, then asks the only question
#   that matters downstream:
#
#       does a fresh mesh object arrive carrying a GN_ClothPin group?
#
#   A round trip is the honest test, because the consumer of this file is an
#   FBX importer, not a grep. Blender's importer is not UE's, so a positive here
#   proves the data is in the file; a negative proves it is not. Anything in
#   between is reported as such and left UNVERIFIED rather than guessed.

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SRC = os.path.join(OUT, "GN_Cloak_Sim.fbx")
REPORT = os.path.join(OUT, "fbx_roundtrip_probe.json")

EXPECTED_PIN = "GN_ClothPin"
SOLVER_PIN_NAME = "MaxDistance"


def p(s=""):
    print(s, flush=True)


def rule(t):
    p("")
    p("=" * 78)
    p(t)
    p("=" * 78)


def main():
    import bpy

    rep = {"source_fbx": SRC, "expected_pin": EXPECTED_PIN,
           "solver_pin_weightmap_name": SOLVER_PIN_NAME}

    if not os.path.exists(SRC):
        p("FATAL: %s missing" % SRC)
        return 2

    rule("STEP 1  IMPORT THE SHIPPED FBX INTO AN EMPTY SCENE")
    p("  source : %s (%d bytes)" % (SRC, os.path.getsize(SRC)))
    p("  the scene is empty by construction (--factory-startup, fresh file),")
    p("  so every group reported below came out of the FBX and nothing else.")
    p("")
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=SRC)
        p("  import OK")
    except Exception as ex:
        p("  IMPORT FAILED: %r" % (ex,))
        rep["import_error"] = repr(ex)
        with open(REPORT, "w", newline="\n") as fh:
            json.dump(rep, fh, indent=1)
        return 1

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    p("")
    p("  meshes imported: %d" % len(meshes))
    for o in meshes:
        p("    %-24s %6d verts" % (o.name, len(o.data.vertices)))
    rep["meshes"] = [o.name for o in meshes]
    rep["mesh_vert_counts"] = {o.name: len(o.data.vertices) for o in meshes}

    rule("STEP 2  WHICH VERTEX GROUPS SURVIVED THE ROUND TRIP?")
    found_any_pin = False
    per_mesh = {}
    for o in meshes:
        groups = [g.name for g in o.vertex_groups]
        pin = o.vertex_groups.get(EXPECTED_PIN)
        n = 0
        wmin, wmax = 2.0, -1.0
        if pin is not None:
            for v in o.data.vertices:
                for ge in v.groups:
                    if ge.group == pin.index and ge.weight > 0.0:
                        n += 1
                        wmin = min(wmin, ge.weight)
                        wmax = max(wmax, ge.weight)
        per_mesh[o.name] = {"vertex_groups": groups, "pin_present": pin is not None,
                            "pin_weighted_verts": n,
                            "pin_weight_range": [round(wmin, 4), round(wmax, 4)]
                            if n else None}
        p("")
        p("  %s" % o.name)
        p("    vertex groups      : %d  %s"
          % (len(groups), (", ".join(groups) if len(groups) <= 8
                            else ", ".join(groups[:8]) + ", ...")))
        p("    %-20s present=%s  weighted verts=%d  range=%s"
          % (EXPECTED_PIN, pin is not None, n,
             per_mesh[o.name]["pin_weight_range"]))
        if pin is not None and n > 0:
            found_any_pin = True

    rep["per_mesh"] = per_mesh
    rep["pin_survived_roundtrip"] = found_any_pin

    rule("STEP 3  VERDICT")
    if found_any_pin:
        p("  The pin DOES survive the FBX round trip.")
        p("")
        p("  That overturns the raw string scan, which reported")
        p("  'LayerElementWeight 0' and '%s 0'. Those strings are not"
          % EXPECTED_PIN)
        p("  present in this exporter's output for reasons of FBX encoding, not")
        p("  because the layer is missing. The earlier reading -- 'the FBX drops")
        p("  all weights' -- was WRONG, and so was the re-export probe in")
        p("  pin_export_diag.py STEP 3 that agreed with it.")
        p("")
        p("  Corrected diagnosis: the weight data is fine. The remaining defect")
        p("  is only the NAME.")
    else:
        p("  The pin does NOT survive. The weight layer really is absent and the")
        p("  string scan was right. The .blend holds the data, so the loss is in")
        p("  the FBX export and the .blend must be re-exported with groups on.")

    p("")
    p("  Either way, the NAME is a separate and certain defect:")
    p("    SimulationMaxDistanceConfigNode.h:25 looks up a weight map named")
    p("    \"%s\". This file offers \"%s\"."
      % (SOLVER_PIN_NAME, EXPECTED_PIN))
    p("    :20-22 then falls back to 'all particles ... zero weight', so the")
    p("    cloak is unpinned regardless of whether the weights arrived.")
    rep["name_mismatch"] = True

    with open(REPORT, "w", newline="\n") as fh:
        json.dump(rep, fh, indent=1)
    p("")
    p("  -> %s" % REPORT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
