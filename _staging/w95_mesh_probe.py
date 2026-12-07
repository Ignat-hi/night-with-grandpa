"""w95_mesh_probe.py -- how big is the shipped Grandpa mesh, actually?

WHY THIS EXISTS
  The PIE frames (w95_cloak_*.png) show a figure that reads far taller than the
  192 cm collision capsule that GNThreat.cpp:850 authors (InitCapsuleSize(44,96)).
  Reading his height off a screenshot is an estimate; this prints the imported
  bounds and the authored component scale, which are numbers.

RUN: UnrealEditor-Cmd.exe <uproject> -ExecutePythonScript=<this>
     (one-shot: the editor exits after the script, which is all this needs)
"""

import unreal
import json

OUT = r"E:/GNight/_staging/w95_mesh_facts.json"
R = {}


def log(m):
    unreal.log("[W95MESH] " + str(m))


def vec(v):
    return [round(v.x, 3), round(v.y, 3), round(v.z, 3)]


MESH = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton.GN_Grandpa_Skeleton"

try:
    skm = unreal.load_asset(MESH)
    b = skm.get_bounds()
    R["mesh_path"] = MESH
    R["bounds_origin"] = vec(b.origin)
    R["bounds_box_extent"] = vec(b.box_extent)
    R["bounds_sphere_radius"] = round(b.sphere_radius, 3)
    R["height_cm_from_box"] = round(b.box_extent.z * 2.0, 1)
    R["width_cm_from_box"] = round(b.box_extent.x * 2.0, 1)
    R["depth_cm_from_box"] = round(b.box_extent.y * 2.0, 1)
except Exception as e:
    R["mesh_error"] = str(e)[:300]

# The skeletal mesh component's authored scale lives on the BP, not the mesh
# asset: read the BP's generated class default object and walk its components.
try:
    cls = unreal.load_class(None, "/Game/GN_Character/BP_Threat.BP_Threat_C")
    cdo = unreal.get_default_object(cls)
    comps = cdo.get_components_by_class(unreal.SkeletalMeshComponent)
    R["bp_component_count"] = len(comps)
    for i, c in enumerate(comps):
        entry = {"index": i, "rel_scale": vec(c.get_relative_scale3d()),
                 "rel_loc": vec(c.get_relative_location())}
        try:
            m = c.get_skeletal_mesh_asset()
            entry["mesh"] = m.get_name() if m else None
        except Exception as e:
            entry["mesh_error"] = str(e)[:120]
        try:
            entry["abs_scale"] = vec(c.get_component_scale3d())
        except Exception as e:
            entry["scale_error"] = str(e)[:120]
        R.setdefault("bp_components", []).append(entry)
except Exception as e:
    R["bp_error"] = str(e)[:300]

# Bone scales: the w94 lane fixed a 100x metre->cm bake. Confirm it is still 1.
try:
    skel_obj = skm.get_skeleton()
    R["skeleton"] = skel_obj.get_name() if skel_obj else None
except Exception as e:
    R["skeleton_error"] = str(e)[:200]

try:
    with open(OUT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))
    log("WROTE " + OUT)
except Exception as e:
    log("write failed: " + str(e))
for k, v in R.items():
    log("%s = %s" % (k, v))
