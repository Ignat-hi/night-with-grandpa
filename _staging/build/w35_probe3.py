"""W35 probe 3 - find the REAL axis-conversion property and test it on cm33.

probe2 threw on FbxImportUI.convert_scene / .use_t0_as_ref_pose -> those live elsewhere
(UFbxSceneImportOptions / the skeletal import data).  Dump the candidate holders, then
import cm33 with the axis conversion forced both ways and read the bounds.

The live asset is Z-up: half_extent (35.62, 25.83, 96.03), origin (1.27, 0.53, 93.54).
The cm33 temp import came out Y-up: (35.62, 96.03, 25.83), origin (1.27, 93.54, -0.53).
"""
import json

import unreal

OUT = r"E:\GNight\_staging\w35_probe3.json"
DEST = "/Game/TempW35c"
res = {"errors": [], "props": {}}


def out(m):
    unreal.log("[W35c] " + str(m))
    print("[W35c] " + str(m), flush=True)


ui = unreal.FbxImportUI()
# what holders exist, and what on them mentions axis/convert?
for holder in ("scene_import_options", "skeletal_mesh_import_data",
               "static_mesh_import_data", "material_import_data"):
    try:
        obj = ui.get_editor_property(holder)
        names = [x for x in dir(obj) if not x.startswith("_")]
        hits = [x for x in names if ("axis" in x.lower() or "convert" in x.lower()
                                     or "scene" in x.lower() or "t0" in x.lower())]
        res["props"][holder] = {"class": obj.get_class().get_name(), "hits": sorted(hits)}
        out("%s = %s  hits=%s" % (holder, res["props"][holder]["class"], sorted(hits)))
    except Exception as exc:  # noqa: BLE001
        res["props"][holder] = "ERR %s" % type(exc).__name__
        out("%s ERR %s" % (holder, type(exc).__name__))

uihits = sorted([x for x in dir(ui) if ("axis" in x.lower() or "convert" in x.lower()
                                        or "t0" in x.lower() or "scene" in x.lower())])
res["props"]["FbxImportUI"] = uihits
out("FbxImportUI hits=%s" % uihits)


def find(name):
    ead = unreal.EditorAssetLibrary
    for p in [str(x) for x in ead.list_assets(DEST, True, False)]:
        if p.split(".")[-1] == name:
            return ead.load_asset(p)
    return None


def import_cm33(name, convert_scene, force_front_x_axis=None):
    ui2 = unreal.FbxImportUI()
    ui2.set_editor_property("import_mesh", True)
    ui2.set_editor_property("import_as_skeletal", True)
    ui2.set_editor_property("import_animations", False)
    ui2.set_editor_property("import_materials", False)
    ui2.set_editor_property("import_textures", False)
    ui2.set_editor_property("create_physics_asset", False)
    try:
        sio = ui2.get_editor_property("scene_import_options")
        sio.set_editor_property("convert_scene", convert_scene)
        if force_front_x_axis is not None:
            sio.set_editor_property("force_front_x_axis", force_front_x_axis)
        res["props"].setdefault("applied", []).append(
            "convert_scene=%s frontX=%s" % (convert_scene, force_front_x_axis))
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("%s sio: %s: %s" % (name, type(exc).__name__, exc))
    smi = ui2.get_editor_property("skeletal_mesh_import_data")
    for prop, val in [("use_t0_as_ref_pose", False), ("convert_scene_unit", False)]:
        try:
            smi.set_editor_property(prop, val)
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s smi.%s: %s" % (name, prop, type(exc).__name__))
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm33.fbx")
    t.set_editor_property("destination_path", DEST)
    t.set_editor_property("destination_name", name)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("replace_existing_settings", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", False)
    t.set_editor_property("options", ui2)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    return find(name), find(name + "_Skeleton")


def summarize(tag, mesh, sk):
    d = {}
    if sk is not None:
        rp = sk.get_reference_pose()
        bad, first = [], None
        for bn in [str(x) for x in rp.get_bone_names()]:
            t = rp.get_ref_bone_pose(bn)
            s = max(abs(t.scale3d.x), abs(t.scale3d.y), abs(t.scale3d.z))
            if abs(s - 1.0) > 0.01:
                bad.append([str(bn), round(s, 4)])
            if str(bn) == "pelvis":
                l = t.translation
                first = [round(l.x, 4), round(l.y, 4), round(l.z, 4)]
        d["bad_scales"] = bad
        d["pelvis_t"] = first
    if mesh is not None:
        b = mesh.get_bounds()
        e, o = b.box_extent, b.origin
        d["half_extent"] = [round(e.x, 2), round(e.y, 2), round(e.z, 2)]
        d["origin"] = [round(o.x, 2), round(o.y, 2), round(o.z, 2)]
        d["z_up"] = abs(e.z - 96.03) < 2.0
    out("%s bad=%s pelvis=%s half=%s z_up=%s" % (tag, d.get("bad_scales"), d.get("pelvis_t"),
                                                 d.get("half_extent"), d.get("z_up")))
    return d


CASES = [("cm33_convTRUE", True, None),
         ("cm33_convFALSE", False, None),
         ("cm33_convTRUE_frontX", True, True)]
for tag, cs, fx in CASES:
    try:
        m, s = import_cm33("Probe_W35c_" + tag, cs, fx)
        res[tag] = summarize(tag, m, s)
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("%s: %s: %s" % (tag, type(exc).__name__, exc))
        out("%s FAILED %s" % (tag, exc))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("PROBE_W35C_DONE wrote %s" % OUT)
