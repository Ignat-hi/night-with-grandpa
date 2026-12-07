# W34 pose audit (read-only): after FBX import, is POSE mode identity?
# If pose bones carry non-identity/stale transforms, the exported BindPose
# (pose-derived) disagrees with the rest-pose clusters -> UE's "2 different
# matrices / invalid bindings" warning and the garbage skeletal bounds.
import json

import bpy

OUT = r"E:\GNight\_staging\w34_poseaudit.json"
res = {"bones": {}, "pose_position": ""}

bpy.ops.import_scene.fbx(filepath=r"E:\GNight\Art\GN_Grandpa_v43.fbx",
                         use_anim=False)
arm = None
for ob in bpy.data.objects:
    if ob.type == "ARMATURE":
        arm = ob
        break
res["pose_position"] = arm.data.pose_position
for b in arm.pose.bones:
    # matrix_basis is the POSE OFFSET (identity == unposed). b.matrix includes
    # the rest offset by construction and is never zero -- the previous run's
    # flags (pose t == rest head on every bone) were that false positive.
    m = b.matrix_basis
    t = m.translation
    s = m.to_scale()
    ident = (abs(t.x) < 1e-6 and abs(t.y) < 1e-6 and abs(t.z) < 1e-6
             and abs(s.x - 1.0) < 1e-6 and abs(s.y - 1.0) < 1e-6
             and abs(s.z - 1.0) < 1e-6)
    # rotation part
    r = m.to_quaternion()
    rident = abs(r.w - 1.0) < 1e-6
    res["bones"][b.name] = {"pose_identity": bool(ident and rident),
                            "t": (round(t.x, 5), round(t.y, 5), round(t.z, 5)),
                            "rest_head": tuple(round(v, 4) for v in
                                               arm.data.bones[b.name].head_local)}
nbad = sum(1 for v in res["bones"].values() if not v["pose_identity"])
print("W34-POSEAIDIT pose_position=%s non_identity_pose_bones=%d/%d" % (
    res["pose_position"], nbad, len(res["bones"])), flush=True)
for bn, v in res["bones"].items():
    if not v["pose_identity"]:
        print("  NONIDENTITY", bn, v, flush=True)

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
print("W34-POSEAIDIT wrote", OUT, flush=True)
