"""W35 probe 5 - is the Y-up mesh a json2fbx artifact or an import setting?

Import the ORIGINAL Art/GN_Grandpa_v43.fbx with the exact probe settings and compare its
bounds to (a) the live asset (35.62, 25.83, 96.03 = Z-up) and (b) cm33 (35.62, 96.03, 25.83).

  orig Z-up  + cm33 Y-up  -> json2fbx/cmm29 chain rotated the vertex data.  Real regression.
  orig Y-up  + cm33 Y-up  -> an import SETTING (the live asset used another one).  Not cm33's fault.

Also dumps the raw Geometry min/max read straight from the FBX binary for the original, so
the answer does not depend on the importer at all.
"""
import json

import unreal

OUT = r"E:\GNight\_staging\w35_probe5.json"
DEST = "/Game/TempW35e"
res = {"errors": []}


def out(m):
    unreal.log("[W35e] " + str(m))
    print("[W35e] " + str(m), flush=True)


def find(name):
    ead = unreal.EditorAssetLibrary
    for p in [str(x) for x in ead.list_assets(DEST, True, False)]:
        if p.split(".")[-1] == name:
            return ead.load_asset(p)
    return None


def do(name, fbx):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("import_animations", False)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    smi = ui.get_editor_property("skeletal_mesh_import_data")
    for prop, val in [("use_t0_as_ref_pose", False), ("convert_scene_unit", False)]:
        smi.set_editor_property(prop, val)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", fbx)
    t.set_editor_property("destination_path", DEST)
    t.set_editor_property("destination_name", name)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("replace_existing_settings", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", False)
    t.set_editor_property("options", ui)
    unreal.AssetToolsHelper.get_asset_tools() if False else None
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    m, s = find(name), find(name + "_Skeleton")
    d = {}
    if m is not None:
        b = m.get_bounds()
        d["half_extent"] = [round(b.box_extent.x, 2), round(b.box_extent.y, 2),
                            round(b.box_extent.z, 2)]
        d["origin"] = [round(b.origin.x, 2), round(b.origin.y, 2), round(b.origin.z, 2)]
        d["z_up"] = abs(b.box_extent.z - 96.03) < 2.0
    if s is not None:
        rp = s.get_reference_pose()
        bad = []
        for bn in [str(x) for x in rp.get_bone_names()]:
            p = rp.get_ref_bone_pose(bn)
            sc = max(abs(p.scale3d.x), abs(p.scale3d.y), abs(p.scale3d.z))
            if abs(sc - 1.0) > 0.01:
                bad.append([str(bn), round(sc, 4)])
        d["bad_scales"] = bad
        d["bones"] = len([str(x) for x in rp.get_bone_names()])
    out("%s half=%s z_up=%s bad=%s" % (name, d.get("half_extent"), d.get("z_up"),
                                       d.get("bad_scales")))
    return d


for tag, fbx in [("ORIG", r"E:\GNight\Art\GN_Grandpa_v43.fbx"),
                 ("CM33", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm33.fbx")]:
    try:
        res[tag] = do("Probe_W35e_" + tag, fbx)
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("%s: %s: %s" % (tag, type(exc).__name__, exc))
        out("%s FAILED %s" % (tag, exc))

# --- raw vertex extent straight from the FBX binary, no importer involved
def raw_geom(path):
    """Read the Geometry Vertices/Z from the FBX without UE.

    Uses the Blender addon's parse_fbx from its own directory.
    """
    import os
    import sys
    d = r"C:\Program Files\Blender Foundation\Blender 5.2\5.2\scripts\addons_core\io_scene_fbx"
    if d not in sys.path:
        sys.path.insert(0, d)
    import parse_fbx  # noqa: E402
    with open(path, "rb") as fh:
        root, ver = parse_fbx.parse_fbx_buffer(fh.read(), use_namedtuple=True)
    found = {}

    def walk(e):
        nm = getattr(e, "id", b"")
        if isinstance(nm, bytes):
            nm = nm.decode("ascii", "replace")
        if nm == "Geometry":
            for ch in e.elems:
                cn = getattr(ch, "id", b"")
                if isinstance(cn, bytes):
                    cn = cn.decode("ascii", "replace")
                if cn == "Vertices":
                    v = ch.props[0]
                    xs = v[0::3]
                    ys = v[1::3]
                    zs = v[2::3]
                    found["verts"] = len(xs)
                    found["x"] = [round(min(xs), 3), round(max(xs), 3)]
                    found["y"] = [round(min(ys), 3), round(max(ys), 3)]
                    found["z"] = [round(min(zs), 3), round(max(zs), 3)]
                    return
        for ch in getattr(e, "elems", []) or []:
            walk(ch)

    walk(root)
    return {"version": ver, "geom": found, "size": os.path.getsize(path)}


for tag, fbx in [("ORIG", r"E:\GNight\Art\GN_Grandpa_v43.fbx"),
                 ("CM29", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm29.fbx"),
                 ("CM33", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm33.fbx")]:
    try:
        res.setdefault("raw", {})[tag] = raw_geom(fbx)
        out("RAW %s %s" % (tag, res["raw"][tag]["geom"]))
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("raw %s: %s: %s" % (tag, type(exc).__name__, exc))
        out("RAW %s FAILED %s" % (tag, exc))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("PROBE_W35E_DONE wrote %s" % OUT)
