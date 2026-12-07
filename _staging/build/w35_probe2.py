"""W35 probe 2 — settle the axis question and prove the live defect at the ASSET level.

Three things, one editor session:
  1. LIVE skeleton (GN_Grandpa_v43_Skeleton): dump every ref-bone scale.  This is the
     POSITIVE CONTROL for the whole lane - if the shipped asset's root really carries
     scale 100, the defect is in the asset and not only in the runtime log line.
  2. cm33 imported with convert_scene=True  (UE rotates the declared Y-up scene)
  3. cm33 imported with convert_scene=False (raw Z-up verts kept, as the live asset has)

GATE: rows 2/3 show all 25 bone scales == 1.0 and composed spine_02 == 118.12; the
       bounds of whichever keeps (35.62, 25.83, 96.03) is the Z-up one = the live control.
"""
import json

import unreal

OUT = r"E:\GNight\_staging\w35_probe2.json"
DEST = "/Game/TempW35b"
WATCH = ("root", "pelvis", "spine_01", "spine_02", "neck", "head")

res = {"errors": []}


def out(m):
    unreal.log("[W35b] " + str(m))
    print("[W35b] " + str(m), flush=True)


def dump_skel(tag, skel):
    rp = skel.get_reference_pose()
    names = [str(x) for x in rp.get_bone_names()]
    bad, watch, tmax = [], {}, 0.0
    for bn in names:
        try:
            t = rp.get_ref_bone_pose(bn)
            loc, scl = t.translation, t.scale3d
            s = max(abs(scl.x), abs(scl.y), abs(scl.z))
            tmax = max(tmax, abs(loc.x), abs(loc.y), abs(loc.z))
            if abs(s - 1.0) > 0.01:
                bad.append([str(bn), round(s, 4)])
            if str(bn) in WATCH:
                rot = t.rotation
                watch[str(bn)] = {
                    "t": [round(loc.x, 4), round(loc.y, 4), round(loc.z, 4)],
                    "s": [round(scl.x, 4), round(scl.y, 4), round(scl.z, 4)],
                    "q": [round(rot.x, 4), round(rot.y, 4), round(rot.z, 4), round(rot.w, 4)],
                }
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s.%s: %s" % (tag, bn, type(exc).__name__))
    chain = 0.0
    for b in ("pelvis", "spine_01", "spine_02"):
        if b in watch:
            chain += abs(watch[b]["t"][1])
    d = {"bones": len(names), "names": names, "bad_scales": bad,
         "max_abs_t": round(tmax, 2), "composed_spine02_cm": round(chain, 2),
         "gate_scales_all_one": len(bad) == 0, "watch": watch}
    out("%s bones=%s bad_scales=%s composed=%.2f" % (tag, len(names), bad, chain))
    for bn, pv in watch.items():
        out("   %-9s t=%s s=%s q=%s" % (bn, pv["t"], pv["s"], pv["q"]))
    return d


def bounds(tag, mesh):
    try:
        b = mesh.get_bounds()
        e, o = b.box_extent, b.origin
        d = {"half_extent": [round(e.x, 2), round(e.y, 2), round(e.z, 2)],
             "origin": [round(o.x, 2), round(o.y, 2), round(o.z, 2)]}
        d["z_up"] = abs(e.z - 96.03) < 2.0 and abs(e.y - 25.83) < 2.0
        out("%s bounds half=%s origin=%s z_up=%s" % (tag, d["half_extent"], d["origin"], d["z_up"]))
        return d
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("%s bounds: %s" % (tag, type(exc).__name__))
        return {}


def find_mesh(name):
    ead = unreal.EditorAssetLibrary
    for p in [str(x) for x in ead.list_assets(DEST, True, False)]:
        if p.split(".")[-1] == name:
            return ead.load_asset(p)
    return None


def find_skel(name):
    ead = unreal.EditorAssetLibrary
    for p in [str(x) for x in ead.list_assets(DEST, True, False)]:
        if p.split(".")[-1] == name:
            return ead.load_asset(p)
    return None


def import_cm33(name, convert_scene):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("import_animations", False)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    for prop, val in [("convert_scene", convert_scene),
                      ("use_t0_as_ref_pose", True)]:
        try:
            ui.set_editor_property(prop, val)
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s.ui.%s: %s" % (name, prop, type(exc).__name__))
    smi = ui.get_editor_property("skeletal_mesh_import_data")
    for prop, val in [("use_t0_as_ref_pose", False), ("convert_scene_unit", False)]:
        try:
            smi.set_editor_property(prop, val)
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s.smi.%s: %s" % (name, prop, type(exc).__name__))
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm33.fbx")
    task.set_editor_property("destination_path", DEST)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", ui)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return find_mesh(name), find_skel(name + "_Skeleton")


# ---- 1. live positive control
try:
    live = unreal.load_asset("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43")
    skel = live.get_editor_property("skeleton")
    res["live_skeleton"] = dump_skel("LIVE", skel)
    res["live_mesh_bounds"] = bounds("LIVE", live)
except Exception as exc:  # noqa: BLE001
    res["errors"].append("live: %s: %s" % (type(exc).__name__, exc))
    out("LIVE FAILED %s" % exc)

# ---- 2/3. cm33 both axis settings
for tag, cs in [("cm33_axisON", True), ("cm33_axisOFF", False)]:
    try:
        out("--- %s convert_scene=%s" % (tag, cs))
        mesh, sk = import_cm33("Probe_W35b_" + tag, cs)
        d = dump_skel(tag, sk) if sk else {}
        d["bounds"] = bounds(tag, mesh) if mesh else {}
        res[tag] = d
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("%s: %s: %s" % (tag, type(exc).__name__, exc))
        out("%s FAILED %s" % (tag, exc))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("PROBE_W35B_DONE wrote %s" % OUT)
