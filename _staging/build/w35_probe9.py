"""W35 probe9: answer, with evidence, how an ANIMATION-ONLY FBX import picks its skeleton.

The live repair has to end with the 4 anim assets at their EXACT shipped paths
(/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_{Idle,Walk,Charge,Grab}) because BP_Threat
references Walk/Charge/Grab and BP_Threat is PROTECTED.  probe8 measured the import naming
rule: anim asset name == destination_name + stack label, no separator
("Probe_W35H_cmanim_a1" + "GN_Endo_GN_Walk").  So the questions are:

  Q1 anim-only import, dest "Probe_W35I_v43", into an EMPTY folder
     -> what is created, what are the names, and which skeleton do the anims point at?
  Q2 same, dest "Probe_W35I_Anim_"  (the shape that would reproduce the shipped names)
     -> does the trailing-underscore base name survive, and which skeleton is used?
  Q3 anim-only import into a folder that ALREADY holds mesh+skeleton from cm36 under the
     SAME dest  --- this is the live scenario
     -> do the anims attach to the existing <dest>_Skeleton?
  Q4 the pose API: anim.get_anim_pose_at_frame(0, AnimPoseEvaluationOptions()) and
     AnimationLibrary.get_bone_poses_for_frame(anim, 0, opts) -- which arity works, and do
     the imported anims' frame-0 bone SCALES come back 1.0 (the defect is a 100 scale)?

GATE for Q1-Q3: anim_count == 4, lengths == {Idle 2.9667, Walk 1.3, Charge 1.4667, Grab 0.7667}
GATE for Q4: the imported anims' frame-0 max bone scale is 1.0 within 0.01, for EVERY anim.

save=False. Nothing persists.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_probe9.json"
DEST = "/Game/TempW35i"
B = r"E:\GNight\_staging\blender\out"
CM36 = B + r"\GN_Grandpa_v43_cm36.fbx"
CMANIM2 = B + r"\GN_Grandpa_v43_cmanim2.fbx"
EXPECT_LEN = {"Idle": 2.9667, "Walk": 1.3, "Charge": 1.4667, "Grab": 0.7667}
WATCH = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "head")

res = {"steps": {}, "errors": []}


def out(m):
    unreal.log("[W40] " + str(m))
    print("[W40] " + str(m), flush=True)


def note(k, m):
    res["errors"].append("%s: %s" % (k, m))


def ui_for(import_mesh, with_anims):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", import_mesh)
    ui.set_editor_property("import_as_skeletal", import_mesh)
    ui.set_editor_property("import_animations", with_anims)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    smi = ui.get_editor_property("skeletal_mesh_import_data")
    for prop, val in [("use_t0_as_ref_pose", False), ("convert_scene_unit", False)]:
        try:
            smi.set_editor_property(prop, val)
        except Exception as exc:  # noqa: BLE001
            note("smi." + prop, type(exc).__name__)
    return ui


def do_import(fbx, dest_name, import_mesh, with_anims):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx)
    task.set_editor_property("destination_path", DEST)
    task.set_editor_property("destination_name", dest_name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", ui_for(import_mesh, with_anims))
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])


def ptr(o):
    try:
        return str(o.get_path_name()) if o is not None else None
    except Exception as exc:  # noqa: BLE001
        note("ptr", type(exc).__name__)
        return None


def collect(prefix):
    ead = unreal.EditorAssetLibrary
    paths = [str(x) for x in ead.list_assets(DEST, True, False)]
    v = {"prefix": prefix, "anims": [], "mesh": None, "skel": None}
    for p in paths:
        base = p.rsplit("/", 1)[-1].rsplit(".", 1)[-1]
        if not base.startswith(prefix):
            continue
        o = ead.load_asset(p)
        if isinstance(o, unreal.AnimSequence):
            a = {"name": base, "path": p}
            try:
                a["length"] = round(float(o.get_play_length()), 4)
            except Exception as exc:  # noqa: BLE001
                note("len." + base, type(exc).__name__)
            try:
                a["skeleton"] = ptr(o.get_editor_property("skeleton"))
            except Exception as exc:  # noqa: BLE001
                note("skel." + base, type(exc).__name__)
            v["anims"].append(a)
        elif isinstance(o, unreal.SkeletalMesh):
            v["mesh"] = p
        elif isinstance(o, unreal.Skeleton):
            v["skel"] = p
    v["anims"].sort(key=lambda a: a["name"])
    v["anim_count"] = len(v["anims"])
    return v


def pose_scales(anim):
    """Frame-0 bone scales.  Two API shapes are tried because probe8's guess was wrong."""
    got = {"api": None, "max_scale": None, "watch": {}}
    opts = unreal.AnimPoseEvaluationOptions()
    pose = None
    for api in ("instance", "library"):
        try:
            if api == "instance":
                pose = anim.get_anim_pose_at_frame(0, opts)
            else:
                pose = unreal.AnimationLibrary.get_bone_poses_for_frame(anim, 0, opts)
            got["api"] = api
            break
        except Exception as exc:  # noqa: BLE001
            note("pose.%s.%s" % (api, anim.get_name()), "%s: %s" % (type(exc).__name__, exc))
    if pose is None:
        return got
    mx = 0.0
    for bn in ([str(x) for x in pose.get_bone_names()] if hasattr(pose, "get_bone_names") else []):
        try:
            for meth in ("get_ref_bone_pose", "get_bone_pose"):
                try:
                    t = getattr(pose, meth)(bn)
                    break
                except Exception:  # noqa: BLE001
                    t = None
            if t is None:
                continue
            s = t.scale3d if hasattr(t, "scale3d") else t.scale
            smax = max(abs(s.x), abs(s.y), abs(s.z))
            mx = max(mx, smax)
            if str(bn) in WATCH:
                got["watch"][str(bn)] = {"s": [round(s.x, 4), round(s.y, 4), round(s.z, 4)],
                                         "t": [round(t.translation.x, 4),
                                               round(t.translation.y, 4),
                                               round(t.translation.z, 4)]}
        except Exception as exc:  # noqa: BLE001
            note("pose.bone.%s" % bn, type(exc).__name__)
    got["max_scale"] = round(mx, 6)
    return got


# ---------------- Q4 first: the live anims' frame-0 scales (the defect's own reading) ----
out("--- Q4 live anims frame-0 scales (defect value: GN_Endo 100)")
q4 = {}
for s in ("Idle", "Walk", "Charge", "Grab"):
    path = "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_" + s
    a = unreal.load_asset(path)
    if a is None:
        note("live." + s, "not loaded")
        continue
    q4[s] = pose_scales(a)
    out("   live %-7s api=%s max_scale=%s GN_Endo=%s" % (
        s, q4[s]["api"], q4[s]["max_scale"], (q4[s]["watch"].get("GN_Endo") or {}).get("s")))
res["steps"]["Q4_live_anim_pose"] = q4

# ---------------- Q1: anim-only, empty folder, dest Probe_W35I_v43 ----------------
out("--- Q1 anim-only import, dest=Probe_W35I_v43 (empty folder)")
try:
    do_import(CMANIM2, "Probe_W35I_v43", False, True)
    v = collect("Probe_W35I_v43")
    res["steps"]["Q1_anim_only_v43"] = v
    out("   mesh=%s skel=%s anims=%d" % (v["mesh"], v["skel"], v["anim_count"]))
    for a in v["anims"]:
        out("     %-42s len=%-7s skel=%s" % (a["name"], a.get("length"), a.get("skeleton")))
except Exception as exc:  # noqa: BLE001
    note("Q1", "%s: %s" % (type(exc).__name__, exc))
    out("   Q1 FAILED %s" % exc)

# ---------------- Q2: anim-only, dest Probe_W35I_Anim_ ----------------
out("--- Q2 anim-only import, dest=Probe_W35I_Anim_")
try:
    do_import(CMANIM2, "Probe_W35I_Anim_", False, True)
    v = collect("Probe_W35I_Anim_")
    res["steps"]["Q2_anim_only_animprefix"] = v
    out("   mesh=%s skel=%s anims=%d" % (v["mesh"], v["skel"], v["anim_count"]))
    for a in v["anims"]:
        out("     %-42s len=%-7s skel=%s" % (a["name"], a.get("length"), a.get("skeleton")))
except Exception as exc:  # noqa: BLE001
    note("Q2", "%s: %s" % (type(exc).__name__, exc))
    out("   Q2 FAILED %s" % exc)

# ---------------- Q3: mesh+skeleton first, then anim-only, SAME dest ----------------
out("--- Q3 mesh(cm36) then anim-only(cmanim2), same dest Probe_W35I_live")
try:
    do_import(CM36, "Probe_W35I_live", True, False)
    before = collect("Probe_W35I_live")
    out("   after mesh import: mesh=%s skel=%s anims=%d" % (
        before["mesh"], before["skel"], before["anim_count"]))
    do_import(CMANIM2, "Probe_W35I_live", False, True)
    after = collect("Probe_W35I_live")
    res["steps"]["Q3_mesh_then_anim"] = {"before": before, "after": after}
    out("   after anim import:  mesh=%s skel=%s anims=%d" % (
        after["mesh"], after["skel"], after["anim_count"]))
    for a in after["anims"]:
        out("     %-42s len=%-7s skel=%s" % (a["name"], a.get("length"), a.get("skeleton")))
    # frame-0 scales of the freshly imported anims
    pose = {}
    for a in after["anims"]:
        o = unreal.load_asset(a["path"])
        pose[a["name"]] = pose_scales(o)
        out("     %-42s api=%s max_scale=%s" % (a["name"], pose[a["name"]]["api"],
                                                pose[a["name"]]["max_scale"]))
    res["steps"]["Q3_pose"] = pose
    exp = {"Probe_W35I_liveGN_Endo_GN_" + k: v for k, v in EXPECT_LEN.items()}
    got = {a["name"]: a.get("length") for a in after["anims"]}
    res["gates"] = {
        "Q3_four_anims": (after["anim_count"] == 4),
        "Q3_lengths_match": all(n in got and abs((got[n] or 0) - L) <= 0.01
                                for n, L in exp.items()),
        "Q3_all_bound_to_imported_skeleton": all(
            a.get("skeleton") == (after["skel"] + "." + after["skel"].rsplit("/", 1)[-1])
            if after["skel"] else False for a in after["anims"]),
        "Q3_frame0_scales_one": all((p.get("max_scale") is not None
                                     and abs(p["max_scale"] - 1.0) <= 0.01)
                                    for p in pose.values()) if pose else False,
    }
    out("   GATES %s" % json.dumps(res["gates"], default=str))
except Exception as exc:  # noqa: BLE001
    note("Q3", "%s: %s" % (type(exc).__name__, exc))
    out("   Q3 FAILED %s" % exc)

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % res["errors"])
out("PROBE_W35I_DONE wrote %s" % OUT)
