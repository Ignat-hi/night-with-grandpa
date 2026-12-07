"""w97_anim_binding_probe.py -- do the four sequences belong to THIS mesh's skeleton?

WHY THIS EXISTS
  w96 proved the data model carries 25 bone tracks but ZERO position/scale keys, so
  the authored curves could not be read that way and the "does the anim scale the
  bones" question is still open. The other way the animated mesh can deform into
  blades while the reference pose is clean is a SKELETON MISMATCH: a sequence built
  for a different skeleton binds by bone NAME, unmatched bones stay at the reference
  pose, and the ones that match drive the wrong joints.

  This prints, for the shipped mesh, the old mesh, and all four sequences, the exact
  skeleton asset each one points at, plus bone counts where the API allows it.

RUN: UnrealEditor-Cmd.exe <uproject> -ExecutePythonScript=<this> -nullrhi -unattended -nosplash
"""

import unreal
import json

OUT = r"E:/GNight/_staging/w97_anim_binding.json"
R = {"pairs": [], "assets": {}}


def log(m):
    unreal.log("[W97ANIM] " + str(m))


def path_of(o):
    try:
        return o.get_path_name() if o else None
    except Exception as e:
        return "ERR:" + str(e)[:80]


def bone_count(skel):
    if not skel:
        return None
    for prop in ("bone_tree", "bone_tree_data"):
        try:
            bt = skel.get_editor_property(prop)
            for inner in ("bone_info",):
                try:
                    arr = bt.get_editor_property(inner)
                    return len(arr)
                except Exception:
                    pass
        except Exception:
            pass
    return None


def describe(p):
    a = unreal.load_asset(p)
    d = {"path": p, "loaded": a is not None}
    if a is None:
        return d
    d["class"] = a.get_class().get_name()
    skel = None
    for prop in ("skeleton", "target_skeleton"):
        try:
            v = a.get_editor_property(prop)
            if v:
                skel = v
                d["skeleton_prop"] = prop
                break
        except Exception as e:
            d.setdefault("errors", []).append(prop + ": " + str(e)[:60])
    d["skeleton"] = path_of(skel)
    d["skeleton_bones"] = bone_count(skel)
    try:
        d["play_length_s"] = round(float(a.get_play_length()), 3)
    except Exception:
        pass
    try:
        d["num_frames"] = a.get_editor_property("number_of_frames")
    except Exception:
        pass
    try:
        d["num_keys"] = a.get_editor_property("number_of_keys")
    except Exception:
        pass
    return d


MESH_V43 = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
MESH_OLD = "/Game/GN_Character/GN_Grandpa.GN_Grandpa"
SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton.GN_Grandpa_Skeleton"
ANIMS = [
    "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle.GN_Grandpa_Anim_GN_Endo_GN_Idle",
    "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk.GN_Grandpa_Anim_GN_Endo_GN_Walk",
    "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Charge.GN_Grandpa_Anim_GN_Endo_GN_Charge",
    "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Grab.GN_Grandpa_Anim_GN_Endo_GN_Grab",
]

for p in [MESH_V43, MESH_OLD, SKEL] + ANIMS:
    R["assets"][p] = describe(p)
    log("%s -> skeleton=%s bones=%s" % (p, R["assets"][p].get("skeleton"),
                                        R["assets"][p].get("skeleton_bones")))

v43_skel = R["assets"][MESH_V43].get("skeleton")
for a in ANIMS:
    R["pairs"].append({
        "anim": a,
        "anim_skeleton": R["assets"][a].get("skeleton"),
        "mesh_skeleton": v43_skel,
        "same_asset": R["assets"][a].get("skeleton") == v43_skel,
    })

# The mesh's own bone names, for a name-level comparison if the API allows it.
try:
    skm = unreal.load_asset(MESH_V43)
    ref = skm.get_editor_property("ref_skeleton")
    names = []
    for i in range(0, 200):
        try:
            names.append(str(ref.get_bone_name(i)))
        except Exception:
            break
    R["mesh_bone_names"] = names
    log("mesh bones (%d): %s" % (len(names), ", ".join(names)))
except Exception as e:
    R["mesh_bone_names_error"] = str(e)[:200]

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(R, f, indent=1)
log("wrote " + OUT)
