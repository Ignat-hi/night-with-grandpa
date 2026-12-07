"""W35 probe: import the candidate trees in ONE editor session and compare the
reference pose against the desired cm layout, with cm29 as the in-session control.

GATE (bones at scale 1, locals in cm):
  * 25 bones, names match the live set
  * EVERY ref-bone scale == 1.0  (this is the whole point: root must NOT be 100)
  * pelvis t=(0,-95,0), spine_01 t=(0,-7,0), spine_02 t=(0,-16.12,0),
    neck t=(0,-14.04,0), head t=(0,-10.05,0)   [UE = (x, -z, y) of the FBX cm global]
  * composed spine_02 = 95 + 7 + 16.1245 = 118.12 cm
  * mesh half-extent ~ (35.6, 25.8, 96.0) cm  (live control is the same instrument)

save=False: nothing persists.  One editor session, four imports.
"""
import json
import sys

import unreal

OUT = r"E:\GNight\_staging\w35_probe.json"
DEST = "/Game/TempW35"

LIVE_BONES = ["GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03",
              "neck", "head", "jaw", "clavicle_L", "upperarm_L", "forearm_L",
              "hand_L", "fingers_L", "clavicle_R", "upperarm_R", "forearm_R",
              "hand_R", "fingers_R", "thigh_L", "shin_L", "foot_L", "thigh_R",
              "shin_R", "foot_R"]

VARIANTS = [
    ("cm29", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm29.fbx",
     "CONTROL: cm nodes + x100 pose basis (the live defect)"),
    ("cm31", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm31.fbx",
     "cm nodes + pose basis /100"),
    ("cm32", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm32.fbx",
     "cm nodes + Pose node REMOVED"),
    ("cm33", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm33.fbx",
     "cm nodes + pose basis /100 + cluster TLink basis /100"),
]

WATCH = ("pelvis", "spine_01", "spine_02", "spine_03", "neck", "head")

res = {"variants": {}, "errors": []}


def out(m):
    unreal.log("[W35] " + str(m))
    print("[W35] " + str(m), flush=True)


def import_variant(fbx, name):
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
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s.%s: %s" % (name, prop, type(exc).__name__))
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx)
    task.set_editor_property("destination_path", DEST)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", ui)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    ead = unreal.EditorAssetLibrary
    mesh = skel = None
    for p in [str(x) for x in ead.list_assets(DEST, True, False)]:
        if p.endswith(name):
            mesh = ead.load_asset(p)
        elif "Skeleton" in p.split(".")[-1] and p.endswith(name + "_Skeleton"):
            skel = ead.load_asset(p)
    if skel is None:
        for p in [str(x) for x in ead.list_assets(DEST, True, False)]:
            if p.endswith(name + "_Skeleton"):
                skel = ead.load_asset(p)
    return mesh, skel


def read_variant(name, mesh, skel):
    v = {"mesh": mesh is not None, "skel": skel is not None}
    if skel is None:
        return v
    rp = skel.get_reference_pose()
    names = [str(x) for x in rp.get_bone_names()]
    v["bone_count"] = len(names)
    v["names_match_live"] = (names == LIVE_BONES)
    if names != LIVE_BONES:
        v["name_diff"] = [n for n in names if n not in LIVE_BONES]
    bad = []
    tmax = 0.0
    pose = {}
    for bn in names:
        try:
            t = rp.get_ref_bone_pose(bn)
            loc, scl = t.translation, (t.scale3d if hasattr(t, "scale3d") else t.scale)
            s = max(abs(scl.x), abs(scl.y), abs(scl.z))
            tmax = max(tmax, abs(loc.x), abs(loc.y), abs(loc.z))
            if abs(s - 1.0) > 0.01:
                bad.append((str(bn), round(s, 4)))
            if str(bn) in WATCH:
                pose[str(bn)] = {"t": (round(loc.x, 4), round(loc.y, 4), round(loc.z, 4)),
                                 "s": (round(scl.x, 4), round(scl.y, 4), round(scl.z, 4))}
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s.%s: %s" % (name, bn, type(exc).__name__))
    v["bad_scales"] = bad
    v["max_abs_translation"] = round(tmax, 2)
    v["watch"] = pose
    chain = 0.0
    for b in ("pelvis", "spine_01", "spine_02"):
        if b in pose:
            chain += abs(pose[b]["t"][1])
    v["composed_spine02_cm"] = round(chain, 2)
    v["gate_scales_all_one"] = (len(bad) == 0)
    v["gate_composed_118"] = abs(chain - 118.12) <= 0.35
    if mesh is not None:
        try:
            b = mesh.get_bounds()
            e = b.box_extent
            v["mesh_half_extent"] = (round(e.x, 2), round(e.y, 2), round(e.z, 2))
            v["mesh_origin"] = (round(b.origin.x, 2), round(b.origin.y, 2), round(b.origin.z, 2))
            v["gate_mesh_cm"] = (abs(e.z - 96.0) < 3.0 and abs(e.x - 35.6) < 3.0)
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s bounds: %s" % (name, type(exc).__name__))
    return v


try:
    live = unreal.load_asset("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43")
    lb = live.get_bounds()
    res["live_control"] = {"mesh_half_extent": (round(lb.box_extent.x, 2),
                                                round(lb.box_extent.y, 2),
                                                round(lb.box_extent.z, 2))}
    out("LIVE CONTROL half_extent=%s" % (res["live_control"]["mesh_half_extent"],))
except Exception as exc:  # noqa: BLE001
    res["errors"].append("live: %s" % type(exc).__name__)

for tag, fbx, desc in VARIANTS:
    out("--- importing %s : %s" % (tag, desc))
    try:
        mesh, skel = import_variant(fbx, "Probe_W35_" + tag)
        v = read_variant(tag, mesh, skel)
        v["desc"] = desc
        res["variants"][tag] = v
        out("  %s bones=%s scales_ok=%s composed=%.2f mesh=%s" % (
            tag, v.get("bone_count"), v.get("gate_scales_all_one"),
            v.get("composed_spine02_cm", -1), v.get("mesh_half_extent")))
        for bn, pv in (v.get("watch") or {}).items():
            out("     %-10s t=%s s=%s" % (bn, pv["t"], pv["s"]))
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("%s import: %s: %s" % (tag, type(exc).__name__, exc))
        out("  %s FAILED %s" % (tag, exc))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("PROBE_W35_DONE wrote %s" % OUT)
