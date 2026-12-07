"""W35 probe6: one editor session, five imports. Decide which rotation restore gives BOTH
the correct Z-up cm geometry AND every ref bone at scale 1.0.

  ORIG  : the ground-truth geometry control - probe5 measured half=[35.62,25.83,96.03],
          origin=[1.27,0.53,93.54], z_up=True, but bad=["GN_Endo",100.0]  <- the defect
  cm33  : units fixed (all scales 1.0) but the Model -90X was stripped -> Y/Z swapped
  cm34  : -90X restored on GN_Endo AND GN_Grandpa
  cm35  : -90X restored on GN_Endo only
  cm36  : -90X restored on GN_Grandpa only

GATES (a variant passes only if ALL four hold):
  * 25 bones, names match the live set
  * every ref-bone scale == 1.0
  * composed spine_02 (pelvis+spine_01+spine_02 |local y|) == 118.12 cm
  * mesh bounds Z-up cm: half ~ (35.6, 25.8, 96.0), origin ~ (1.3, 0.5, 93.5)

save=False: nothing persists.  Do not re-run this after the live asset is written.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_probe7.json"
DEST = "/Game/TempW35g"
B = r"E:\GNight\_staging\blender\out"

LIVE_BONES = ["GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03",
              "neck", "head", "jaw", "clavicle_L", "upperarm_L", "forearm_L",
              "hand_L", "fingers_L", "clavicle_R", "upperarm_R", "forearm_R",
              "hand_R", "fingers_R", "thigh_L", "shin_L", "foot_L", "thigh_R",
              "shin_R", "foot_R"]

VARIANTS = [
    ("cm36", B + r"\GN_Grandpa_v43_cm36.fbx",
     "GOOD control: node path, GN_Endo R=0, no anims"),
    ("cm29", B + r"\GN_Grandpa_v43_cm29.fbx",
     "cm node locals + pose records, no anims, bounds never measured"),
    ("cmanim", B + r"\GN_Grandpa_v43_cmanim.fbx",
     "TALL control: GN_Endo node R=0 vs anim R curve=-90 (DISAGREE)"),
    ("cmanim2", B + r"\GN_Grandpa_v43_cmanim2.fbx",
     "repaired by CURVES: GN_Endo R curve -> 0 (agrees with node, cm36 design)"),
    ("cmanim3", B + r"\GN_Grandpa_v43_cmanim3.fbx",
     "repaired by NODE: GN_Endo node R -> -90 (agrees with curve, ORIG design)"),
]

WATCH = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head")

res = {"variants": {}, "errors": []}


def out(m):
    unreal.log("[W37] " + str(m))
    print("[W37] " + str(m), flush=True)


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
            res["errors"].append("%s.smi.%s: %s" % (name, prop, type(exc).__name__))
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
    paths = [str(x) for x in ead.list_assets(DEST, True, False)]
    mesh = skel = None
    for p in paths:
        if p.endswith("." + name):
            mesh = ead.load_asset(p)
        elif p.endswith(name + "_Skeleton"):
            skel = ead.load_asset(p)
    return mesh, skel


def read_variant(name, mesh, skel):
    v = {"mesh": mesh is not None, "skel": skel is not None, "gates": {}}
    if skel is not None:
        rp = skel.get_reference_pose()
        names = [str(x) for x in rp.get_bone_names()]
        v["bone_count"] = len(names)
        v["names_match_live"] = (names == LIVE_BONES)
        if names != LIVE_BONES:
            v["names_diff"] = [n for n in names if n not in LIVE_BONES]
        bad, tmax, pose = [], 0.0, {}
        for bn in names:
            try:
                t = rp.get_ref_bone_pose(bn)
                loc = t.translation
                scl = t.scale3d if hasattr(t, "scale3d") else t.scale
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
        v["gates"]["scales_all_one"] = (len(bad) == 0)
        v["gates"]["names_match"] = v["names_match_live"]
        v["gates"]["composed_118"] = abs(chain - 118.12) <= 0.35
    if mesh is not None:
        try:
            b = mesh.get_bounds()
            e = b.box_extent
            v["mesh_half_extent"] = (round(e.x, 2), round(e.y, 2), round(e.z, 2))
            v["mesh_origin"] = (round(b.origin.x, 2), round(b.origin.y, 2),
                                round(b.origin.z, 2))
            v["gates"]["mesh_z_up_cm"] = (abs(e.z - 96.0) < 4.0 and abs(e.y - 25.8) < 4.0
                                          and abs(e.x - 35.6) < 4.0)
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s bounds: %s" % (name, type(exc).__name__))
    g = v["gates"]
    v["PASS"] = bool(g) and all(g.values())
    return v


try:
    live = unreal.load_asset("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43")
    lb = live.get_bounds()
    res["live_control"] = {"mesh_half_extent": (round(lb.box_extent.x, 2),
                                                round(lb.box_extent.y, 2),
                                                round(lb.box_extent.z, 2)),
                           "mesh_origin": (round(lb.origin.x, 2), round(lb.origin.y, 2),
                                           round(lb.origin.z, 2))}
    out("LIVE CONTROL half=%s origin=%s" % (res["live_control"]["mesh_half_extent"],
                                            res["live_control"]["mesh_origin"]))
except Exception as exc:  # noqa: BLE001
    res["errors"].append("live: %s: %s" % (type(exc).__name__, exc))

for tag, fbx, desc in VARIANTS:
    out("--- %s : %s" % (tag, desc))
    try:
        mesh, skel = import_variant(fbx, "Probe_W35G_" + tag)
        v = read_variant(tag, mesh, skel)
        v["desc"] = desc
        v["fbx"] = fbx
        res["variants"][tag] = v
        out("  %s bones=%s scales_ok=%s composed=%s half=%s PASS=%s" % (
            tag, v.get("bone_count"), v.get("gates", {}).get("scales_all_one"),
            v.get("composed_spine02_cm"), v.get("mesh_half_extent"), v.get("PASS")))
        out("  bad_scales=%s" % (v.get("bad_scales"),))
        for bn, pv in (v.get("watch") or {}).items():
            out("     %-10s t=%s s=%s" % (bn, pv["t"], pv["s"]))
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("%s import: %s: %s" % (tag, type(exc).__name__, exc))
        out("  %s FAILED %s" % (tag, exc))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
winners = [k for k, v in res["variants"].items() if v.get("PASS")]
out("SUMMARY pass=%s of %s   winner=%s" % (len(winners), len(res["variants"]), winners))
out("PROBE_W35G_DONE wrote %s" % OUT)

