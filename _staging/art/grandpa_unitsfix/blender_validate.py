"""Validate Art/GN_Grandpa_v43_unitsfix.fbx against the shipped Art/GN_Grandpa_v43.fbx
with Blender as an independent FBX consumer.

For each file: fresh empty scene, default FBX import, then measure
  * armature object/mesh object world scale,
  * every bone's rest scale and rest head world position,
  * mesh vertex / polygon / UV / vertex-group counts,
  * raw and evaluated (post-modifier) mesh world bbox,
  * the evaluated mesh under every imported action at 3 sampled frames.

Then compare ORIG vs CANDIDATE.  Distances are printed in CENTIMETRES.
Blender's importer normalises node scale (both files import at 1.82 m), so the
bone-scale row is informational; the discriminating evidence is the raw-file
report written by make_unitsfix.py plus the world-space equality below.

Run:
  blender.exe -b --factory-startup --python-exit-code 2 --python blender_validate.py
Writes validate_report.json next to this script.
"""
import io
import json
import os
import sys

import bpy
import numpy as np

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ORIG = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
CAND = r"E:\GNight\_staging\art\grandpa_unitsfix\GN_Grandpa_v43_unitsfix.fbx"
OUT = os.path.join(HERE, "validate_report.json")

FAILS = []
R = {"orig": ORIG, "cand": CAND, "checks": {}}


def check(name, ok, detail=""):
    R["checks"][name] = {"pass": bool(ok), "detail": detail}
    print("%s %-52s %s" % ("PASS" if ok else "FAIL", name, detail))
    if not ok:
        FAILS.append("%s: %s" % (name, detail))
    return ok


def fresh_import(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if len(arms) != 1 or len(meshes) != 1:
        raise RuntimeError("expected 1 armature + 1 mesh from %s, got %d arm / %d mesh"
                           % (path, len(arms), len(meshes)))
    return arms[0], meshes[0]


def evaluated_world_verts(mesh_ob):
    dg = bpy.context.evaluated_depsgraph_get()
    oe = mesh_ob.evaluated_get(dg)
    me = oe.to_mesh()
    M = oe.matrix_world
    out = np.empty((len(me.vertices), 3), dtype=np.float64)
    for i, v in enumerate(me.vertices):
        p = M @ v.co
        out[i] = (p.x, p.y, p.z)
    oe.to_mesh_clear()
    return out


def bbox_cm(pts):
    lo = pts.min(axis=0) * 100.0
    hi = pts.max(axis=0) * 100.0
    return {"min_cm": lo.tolist(), "max_cm": hi.tolist(),
            "dims_cm": (hi - lo).tolist()}


def bind_action(arm, act):
    ad = arm.animation_data_create()
    ad.action = act
    slot = getattr(ad, "action_slot", "n/a")
    if slot != "n/a":
        try:
            slots = list(act.slots)
            if slots:
                ad.action_slot = slots[0]
        except Exception as exc:  # noqa: BLE001
            print("  (action_slot assignment skipped: %s)" % exc)
    return ad


def snapshot(path):
    arm, mesh = fresh_import(path)
    arm_loc, arm_rot, arm_scale = arm.matrix_world.decompose()
    mesh_loc, mesh_rot, mesh_scale = mesh.matrix_world.decompose()

    bones = {}
    for b in arm.data.bones:
        ws = arm.matrix_world @ b.head_local
        loc, rot, sca = b.matrix_local.decompose()
        bones[b.name] = {
            "head_cm": [ws.x * 100.0, ws.y * 100.0, ws.z * 100.0],
            "rest_scale": [sca.x, sca.y, sca.z],
        }

    raw = np.array([[ (mesh.matrix_world @ v.co).x, (mesh.matrix_world @ v.co).y,
                      (mesh.matrix_world @ v.co).z] for v in mesh.data.vertices])

    mods = [m.type for m in mesh.modifiers]
    rest_eval = evaluated_world_verts(mesh)

    actions = {}
    motion = {}
    for act in sorted(bpy.data.actions, key=lambda a: a.name):
        bind_action(arm, act)
        fr = act.frame_range
        frames = sorted({int(round(fr[0])), int(round((fr[0] + fr[1]) * 0.5)), int(round(fr[1]))})
        per = []
        for f in frames:
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            per.append(evaluated_world_verts(mesh))
        stacked = np.stack(per)
        motion[act.name] = float(np.max(np.linalg.norm(stacked - stacked[0], axis=2)) * 100.0)
        actions[act.name] = {"frames": frames, "verts_m": stacked, "motion_cm": motion[act.name]}

    snap = {
        "armature_object_scale": [arm_scale.x, arm_scale.y, arm_scale.z],
        "mesh_object_scale": [mesh_scale.x, mesh_scale.y, mesh_scale.z],
        "bones": bones,
        "bone_names": sorted(bones.keys()),
        "verts": len(mesh.data.vertices),
        "polys": len(mesh.data.polygons),
        "uv_layers": [u.name for u in mesh.data.uv_layers],
        "vertex_groups": len(mesh.vertex_groups),
        "modifiers": mods,
        "raw_bbox": bbox_cm(raw),
        "rest_eval_bbox": bbox_cm(rest_eval),
        "actions": actions,
        "action_names": sorted(actions.keys()),
    }
    return snap


print("Importing ORIGINAL %s" % ORIG)
A = snapshot(ORIG)
print("  bones=%d verts=%d polys=%d actions=%s"
      % (len(A["bones"]), A["verts"], A["polys"], A["action_names"]))
print("Importing CANDIDATE %s" % CAND)
B = snapshot(CAND)
print("  bones=%d verts=%d polys=%d actions=%s"
      % (len(B["bones"]), B["verts"], B["polys"], B["action_names"]))
print()

# ---------------------------------------------------------------- structure
check("bone_count_equal", len(A["bones"]) == len(B["bones"]),
      "%d vs %d" % (len(A["bones"]), len(B["bones"])))
check("bone_names_equal", A["bone_names"] == B["bone_names"],
      "sym diff=%s" % sorted(set(A["bone_names"]) ^ set(B["bone_names"])))
check("vertex_count_equal", A["verts"] == B["verts"], "%d vs %d" % (A["verts"], B["verts"]))
check("polygon_count_equal", A["polys"] == B["polys"], "%d vs %d" % (A["polys"], B["polys"]))
check("uv_layers_equal", A["uv_layers"] == B["uv_layers"], "%s vs %s" % (A["uv_layers"], B["uv_layers"]))
check("vertex_groups_equal", A["vertex_groups"] == B["vertex_groups"],
      "%d vs %d" % (A["vertex_groups"], B["vertex_groups"]))
check("armature_modifier_present", "ARMATURE" in B["modifiers"], "modifiers=%s" % B["modifiers"])

# ---------------------------------------------------------------- rest skeleton
# rest scale (informational: Blender normalises both files to 1)
worst_scale = 0.0
for n, b in B["bones"].items():
    worst_scale = max(worst_scale, max(abs(v - 1.0) for v in b["rest_scale"]))
check("candidate_bone_rest_scale_is_1", worst_scale <= 1e-4,
      "worst |scale-1| = %.3g (Blender normalises BOTH files; see raw-file report)" % worst_scale)

worst_scale_a = 0.0
for n, b in A["bones"].items():
    worst_scale_a = max(worst_scale_a, max(abs(v - 1.0) for v in b["rest_scale"]))
print("      (original bone rest scale worst |scale-1| = %.3g -- non-discriminating)" % worst_scale_a)

# per-landmark head positions
LANDMARKS = ["pelvis", "spine_02", "head", "hand.L", "hand.R", "foot.L", "foot.R"]
print()
print("per-landmark bone head world position, cm:")
print("  %-10s %-34s %-34s %8s" % ("bone", "original", "candidate", "delta"))
land_max = 0.0
for name in LANDMARKS:
    if name not in A["bones"] or name not in B["bones"]:
        check("landmark_%s_present" % name, False, "missing in one file")
        continue
    a = np.array(A["bones"][name]["head_cm"])
    b = np.array(B["bones"][name]["head_cm"])
    d = float(np.max(np.abs(a - b)))
    land_max = max(land_max, d)
    print("  %-10s (%9.4f,%9.4f,%9.4f) (%9.4f,%9.4f,%9.4f) %8.6f"
          % (name, a[0], a[1], a[2], b[0], b[1], b[2], d))
check("landmark_heads_match_0.01cm", land_max <= 0.01, "max delta %.6f cm" % land_max)

all_max = 0.0
worst_bone = ""
for n in A["bones"]:
    if n not in B["bones"]:
        continue
    d = float(np.max(np.abs(np.array(A["bones"][n]["head_cm"]) - np.array(B["bones"][n]["head_cm"]))))
    if d > all_max:
        all_max, worst_bone = d, n
check("all_bone_heads_match_0.01cm", all_max <= 0.01, "max delta %.6f cm (%s)" % (all_max, worst_bone))

# ---------------------------------------------------------------- mesh
dim_dev = float(np.max(np.abs(np.array(A["raw_bbox"]["dims_cm"]) - np.array(B["raw_bbox"]["dims_cm"]))))
check("mesh_raw_bbox_dims_match_0.01cm", dim_dev <= 0.01, "max dim delta %.6f cm" % dim_dev)
print("      original raw bbox  min=%s max=%s dims=%s"
      % (np.round(A["raw_bbox"]["min_cm"], 4).tolist(), np.round(A["raw_bbox"]["max_cm"], 4).tolist(),
         np.round(A["raw_bbox"]["dims_cm"], 4).tolist()))
print("      candidate raw bbox min=%s max=%s dims=%s"
      % (np.round(B["raw_bbox"]["min_cm"], 4).tolist(), np.round(B["raw_bbox"]["max_cm"], 4).tolist(),
         np.round(B["raw_bbox"]["dims_cm"], 4).tolist()))

rest_dev = float(np.max(np.abs(np.array(A["rest_eval_bbox"]["dims_cm"]) - np.array(B["rest_eval_bbox"]["dims_cm"]))))
check("mesh_evaluated_bbox_dims_match_0.01cm", rest_dev <= 0.01, "max dim delta %.6f cm" % rest_dev)

# ---------------------------------------------------------------- animation
check("action_names_equal", A["action_names"] == B["action_names"],
      "%s vs %s" % (A["action_names"], B["action_names"]))

print()
print("animated deformation (evaluated mesh, world cm):")
anim_worst = 0.0
for name in A["action_names"]:
    if name not in B["actions"]:
        continue
    fa = A["actions"][name]["frames"]
    fb = B["actions"][name]["frames"]
    check("anim_%s_frames_equal" % name, fa == fb, "%s vs %s" % (fa, fb))
    for i, f in enumerate(fa):
        va = A["actions"][name]["verts_m"][i]
        vb = B["actions"][name]["verts_m"][i]
        if va.shape != vb.shape:
            check("anim_%s_frame_%d_shape" % (name, f), False, "%s vs %s" % (va.shape, vb.shape))
            continue
        d = float(np.max(np.linalg.norm(va - vb, axis=1)) * 100.0)
        anim_worst = max(anim_worst, d)
        print("  %-28s frame %-4d motion_orig=%8.3f cm motion_cand=%8.3f cm  max|delta|=%10.6f cm"
              % (name, f, A["actions"][name]["motion_cm"], B["actions"][name]["motion_cm"], d))
check("animated_shapes_match_0.01cm", anim_worst <= 0.01, "worst frame delta %.6f cm" % anim_worst)

# motion sanity: each action must actually move something in BOTH files, else the
# comparison is vacuous
static = [n for n in A["action_names"]
          if A["actions"][n]["motion_cm"] < 0.01 or B["actions"].get(n, {"motion_cm": 0})["motion_cm"] < 0.01]
check("every_action_moves_the_mesh", not static, "static actions=%s" % static)

# ---------------------------------------------------------------- report
R["summary"] = {
    "bones": len(A["bones"]),
    "verts": A["verts"],
    "polys": A["polys"],
    "landmark_max_delta_cm": land_max,
    "all_bone_head_max_delta_cm": all_max,
    "raw_bbox_dim_delta_cm": dim_dev,
    "eval_bbox_dim_delta_cm": rest_dev,
    "anim_worst_delta_cm": anim_worst,
    "orig_raw_bbox": A["raw_bbox"],
    "cand_raw_bbox": B["raw_bbox"],
    "orig_eval_bbox": A["rest_eval_bbox"],
    "cand_eval_bbox": B["rest_eval_bbox"],
    "orig_object_scales": {"armature": A["armature_object_scale"], "mesh": A["mesh_object_scale"]},
    "cand_object_scales": {"armature": B["armature_object_scale"], "mesh": B["mesh_object_scale"]},
    "action_motion_cm": {n: {"orig": A["actions"][n]["motion_cm"],
                             "cand": B["actions"].get(n, {}).get("motion_cm")}
                         for n in A["action_names"]},
}
R["fails"] = FAILS
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(R, fh, indent=1)

print()
print("%d checks failed" % len(FAILS))
for f in FAILS:
    print("  - " + f)
print("wrote %s" % OUT)
sys.exit(1 if FAILS else 0)
