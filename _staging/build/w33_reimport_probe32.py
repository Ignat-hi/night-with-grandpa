"""W35 probe: import the cm32 variant (cm29-style cm node locals, Pose section
REMOVED) and test objective step 3's gate:

  * all 25 ref-bone scales == 1.0
  * composed spine_02 z == 118
  * zero import errors

Instrument note (AGENTS.md 2.5 / 3 trap 6): `Skeleton.get_reference_pose()` reads
the SKELETON asset the importer builds from the same FBX.  It is a valid
instrument for WHICH IMPORT PATH was taken (probe25 proved the no/garbage-pose
path yields node values verbatim with all scales 1.0), but it is NOT the mesh's
inline RefSkeleton member, which is what Chaos reads.  The runtime gate is a
separate run (Test 9 / probe17); this probe answers the path question only.

save=False: nothing persists.
"""
import json

import unreal

FBX = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm32.fbx"
DEST = "/Game/TempW33"
NAME = "Probe_CM32_v43"
OUT = r"E:\GNight\_staging\w33_reimport_probe32.json"

# expected cm layout, component-space z (objective step 3)
EXPECT_CS = {
    "pelvis": 95.0, "spine_01": 102.0, "spine_02": 118.0,
    "spine_03": 134.0, "neck": 148.0, "head": 158.0,
}
CHAIN = ["pelvis", "spine_01", "spine_02", "spine_03", "neck", "head"]


def out(m):
    unreal.log("[W35P32] " + str(m))
    print("[W35P32] " + str(m), flush=True)


# ---------------------------------------------------------------- quat compose
def qmul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (
        aw * bw - ax * bx - ay * by - az * bz,
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
    )


def qrot(q, v):
    # v' = q * v * q^-1, v as pure quat
    vq = (0.0, v[0], v[1], v[2])
    qi = (q[0], -q[1], -q[2], -q[3])
    r = qmul(qmul(q, vq), qi)
    return (r[1], r[2], r[3])


def rot_to_quat(rot):
    # unreal.Rotator -> quaternion (UE convention: roll,pitch,yaw intrinsic X,Y,Z)
    r = rot.roll * 3.141592653589793 / 180.0
    p = rot.pitch * 3.141592653589793 / 180.0
    y = rot.yaw * 3.141592653589793 / 180.0
    import math
    cr, sr = math.cos(r / 2), math.sin(r / 2)
    cp, sp = math.cos(p / 2), math.sin(p / 2)
    cy, sy = math.cos(y / 2), math.sin(y / 2)
    # UE: R = Ry * Rp * Rr composed as (X=roll, Y=pitch, Z=yaw)
    qx = (cr, sr, 0.0, 0.0)
    qy = (cp, 0.0, sp, 0.0)
    qz = (cy, 0.0, 0.0, sy)
    return qmul(qz, qmul(qy, qx))


def compose(pt, pq, ps, lt, lq, ls):
    ws = (ps[0] * ls[0], ps[1] * ls[1], ps[2] * ls[2])
    wq = qmul(pq, lq)
    sv = (ps[0] * lt[0], ps[1] * lt[1], ps[2] * lt[2])
    rv = qrot(pq, sv)
    wt = (pt[0] + rv[0], pt[1] + rv[1], pt[2] + rv[2])
    return wt, wq, ws


res = {"pose": {}, "errors": [], "exp_errors": [], "files": [], "names": []}

ui = unreal.FbxImportUI()
ui.set_editor_property("import_mesh", True)
ui.set_editor_property("import_as_skeletal", True)
ui.set_editor_property("import_animations", False)
ui.set_editor_property("import_materials", False)
ui.set_editor_property("import_textures", False)
ui.set_editor_property("create_physics_asset", False)
smi = ui.get_editor_property("skeletal_mesh_import_data")
for prop, val in [("use_t0_as_ref_pose", False), ("convert_scene_unit", False)]:
    try:
        smi.set_editor_property(prop, val)
        res.setdefault("sets", []).append("%s->%s" % (prop, val))
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("%s: %s" % (prop, type(exc).__name__))

task = unreal.AssetImportTask()
task.set_editor_property("filename", FBX)
task.set_editor_property("destination_path", DEST)
task.set_editor_property("destination_name", NAME)
task.set_editor_property("replace_existing", True)
task.set_editor_property("replace_existing_settings", True)
task.set_editor_property("automated", True)
task.set_editor_property("save", False)
task.set_editor_property("options", ui)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

ead = unreal.EditorAssetLibrary
listed = [str(x) for x in ead.list_assets(DEST, True, False)]
res["files"] = [p for p in listed if "Probe_CM32" in p]
for p in res["files"]:
    out("asset: " + p)

mesh = skel = None
for p in listed:
    if p.endswith("Probe_CM32_v43") and "Skeleton" not in p:
        mesh = ead.load_asset(p)
        res["pose"]["mesh_path"] = p
    if "Skeleton" in p and "Probe_CM32" in p:
        skel = ead.load_asset(p)
        res["pose"]["skel_path"] = p

if mesh is None:
    res["errors"].append("mesh not loadable")
else:
    try:
        res["pose"]["mesh_clothing_assets"] = [
            str(x) for x in mesh.get_editor_property("mesh_clothing_assets")
        ]
    except Exception as exc:  # noqa: BLE001
        res["exp_errors"].append("mesh_clothing_assets: %s" % type(exc).__name__)
    # Is the mesh's own ref pose readable from Python? (expected NO)
    for attr in ("get_reference_pose", "ref_skeleton"):
        try:
            val = getattr(mesh, attr)
            res["exp_errors"].append("mesh.%s READABLE -> %s" % (attr, type(val).__name__))
        except Exception as exc:  # noqa: BLE001
            res["exp_errors"].append("mesh.%s: %s" % (attr, type(exc).__name__))

if skel is None:
    res["errors"].append("skeleton not loadable")
else:
    rp = skel.get_reference_pose()
    try:
        names = [str(x) for x in rp.get_bone_names()]
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("get_bone_names: %s" % type(exc).__name__)
        names = []
    res["names"] = names
    out("bone count: %d" % len(names))
    locals_ = {}
    for bn in names:
        try:
            t = rp.get_ref_bone_pose(bn)
            loc = t.translation
            scl = t.scale3d if hasattr(t, "scale3d") else t.scale
            rot = t.rotation.rotator()
            locals_[bn] = {
                "t": (loc.x, loc.y, loc.z),
                "s": (scl.x, scl.y, scl.z),
                "r": (rot.roll, rot.pitch, rot.yaw),
            }
            out("  %-22s t=(%9.3f,%9.3f,%9.3f) s=(%6.3f,%6.3f,%6.3f) r=(%8.2f,%8.2f,%8.2f)" % (
                bn, loc.x, loc.y, loc.z, scl.x, scl.y, scl.z,
                rot.roll, rot.pitch, rot.yaw))
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s: %s" % (bn, type(exc).__name__))
    res["pose"]["locals"] = locals_

    bad = [(bn, v["s"]) for bn, v in locals_.items()
           if max(abs(v["s"][0] - 1), abs(v["s"][1] - 1), abs(v["s"][2] - 1)) > 1e-3]
    res["gate_scales_all_one"] = (len(bad) == 0)
    res["bad_scales"] = [[b[0], list(b[1])] for b in bad]
    out("bad_scales: %s" % json.dumps(res["bad_scales"]))

    # compose the chain in component space (parent accumulated)
    cs = {}
    parent = {}
    for bn in names:
        parent[bn] = None
    # parent = nearest ancestor present in the chain order we know; the chain is linear
    chain_ok = all(c in locals_ for c in CHAIN)
    res["chain_present"] = chain_ok
    if chain_ok:
        pt, pq, ps = (0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0), (1.0, 1.0, 1.0)
        for bn in CHAIN:
            v = locals_[bn]
            lt, lq, ls = v["t"], rot_to_quat(unreal.Rotator(
                pitch=v["r"][1], yaw=v["r"][2], roll=v["r"][0])), v["s"]
            wt, wq, ws = compose(pt, pq, ps, lt, lq, ls)
            cs[bn] = {"t": wt, "s": ws}
            out("  CS %-10s t=(%9.3f,%9.3f,%9.3f) s=(%6.3f,%6.3f,%6.3f)" % (
                bn, wt[0], wt[1], wt[2], ws[0], ws[1], ws[2]))
            pt, pq, ps = wt, wq, ws
        res["composed"] = {k: {"t": list(v["t"]), "s": list(v["s"])} for k, v in cs.items()}

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("wrote %s ; save=False so nothing persists" % OUT)
out("VERDICT scales_all_one=%s bad=%d chain=%s errors=%d" % (
    res.get("gate_scales_all_one"), len(res.get("bad_scales", [])),
    res.get("chain_present"), len(res["errors"])))
