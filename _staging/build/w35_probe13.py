"""W35 probe13: settle the ONE conflict that decides the whole apply shape.

Two of my own prior measurements disagree about the LIVE skeleton:
  note A (w35_apply_live dry + earlier dump): live GN_Grandpa_Skeleton ref pose has
      bad_scales=[['GN_Endo',100.0]] and metre locals (pelvis [0,-0.95,0], spine_02 [0,-0.1612,0])
  note B (probe7 live row):                   bad=[]  (no bad scales)
Both were run in earlier sessions. A zero (or an empty bad[] list) is not a result until the
instrument is proven on a known-positive control IN THE SAME PROCESS, so this probe prints:
  (1) the LIVE skeleton ref pose, every bone's local t / r / s, plus a named bad-scale list
      computed over ALL 25 bones and over only the bones the instrument can actually see
  (2) the LIVE 4 anims' frame-0 pose, max scale (expect 100.0 -- the defect)
  (3) an in-process positive control: import cmanim2 fresh and dump ITS skeleton ref pose
      (expect all scales 1.0, composed chain 118.12) and ITS anims' frame-0 scale (expect 1.0)
  (4) the clothing entry on the live mesh vs on a cmanim2-imported mesh
      (decides whether a mesh replacement forces a C++ cloak re-bind)
  (5) a full enumeration of the temp folder, so no "not created" zero is unproven

Read-only against live assets; the only writes are a fresh temp import under /Game/TempW35o
with save=False.  Nothing is saved.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_probe13.json"
T = "/Game/TempW35o"
B = r"E:\GNight\_staging\blender\out"
CMANIM2 = B + r"\GN_Grandpa_v43_cmanim2.fbx"
SUF = ("Idle", "Walk", "Charge", "Grab")

LIVE_SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton"
LIVE_MESH = "/Game/GN_Character/GN_Grandpa_v43"
LIVE_ANIMS = ["/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_" + s for s in SUF]

# documented 25-bone order and parents (GN_Endo 0, root 1, pelvis 2, spine_01 3, spine_02 4,
# spine_03 5, neck 6, head 7, jaw 8, clavicle_L 9, clavicle_R 10, upperarm_L 11, upperarm_R 12,
# lowerarm_L 13, lowerarm_R 14, hand_L 15, hand_R 16, finger_L 17, finger_R 18, thigh_L 19 <-2,
# shin_L 20 <-19, foot_L 21 <-20, thigh_R 22 <-2, shin_R 23 <-22, foot_R 24 <-23)
PARENT = {0: None, 1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 6, 8: 7, 9: 7, 10: 7, 11: 9,
          12: 10, 13: 11, 14: 12, 15: 13, 16: 14, 17: 15, 18: 16, 19: 2, 20: 19, 21: 20,
          22: 2, 23: 22, 24: 23}
CHAIN_TO_SPINE02 = [0, 1, 2, 3, 4]

res = {"t": {}, "errors": []}


def out(m):
    unreal.log("[W44] " + str(m))
    print("[W44] " + str(m), flush=True)


def note(k, m):
    res["errors"].append("%s: %s" % (k, m))


def ptr(o):
    try:
        return str(o.get_path_name()) if o is not None else None
    except Exception as exc:  # noqa: BLE001
        note("ptr", type(exc).__name__)
        return None


def nums(v):
    try:
        return [round(float(v.x), 6), round(float(v.y), 6), round(float(v.z), 6)]
    except Exception:  # noqa: BLE001
        try:
            return [round(float(v.roll), 6), round(float(v.pitch), 6), round(float(v.yaw), 6)]
        except Exception:  # noqa: BLE001
            return str(v)


def pose_bones(pose):
    try:
        return [str(x) for x in pose.get_bone_names()]
    except Exception as exc:  # noqa: BLE001
        note("get_bone_names", type(exc).__name__)
        return []


def dump_pose(pose):
    """per-bone local t/r/s + named bad scales + composed z of the chain to spine_02."""
    names = pose_bones(pose)
    per = {}
    bad = []
    for i, bn in enumerate(names):
        try:
            t = pose.get_ref_bone_pose(bn)
        except Exception as exc:  # noqa: BLE001
            bad.append([bn, "get_ref_bone_pose " + type(exc).__name__])
            continue
        try:
            tr = t.translation
        except Exception:  # noqa: BLE001
            tr = None
        try:
            rr = t.rotation
        except Exception:  # noqa: BLE001
            rr = None
        try:
            ss = t.scale3d if hasattr(t, "scale3d") else t.scale
        except Exception:  # noqa: BLE001
            ss = None
        s_l = nums(ss) if ss is not None else None
        per[str(i) + ":" + bn] = {"t": nums(tr) if tr is not None else None,
                                  "r": nums(rr) if rr is not None else None, "s": s_l}
        if s_l is not None and (abs(s_l[0] - 1.0) > 1e-3 or abs(s_l[1] - 1.0) > 1e-3
                                or abs(s_l[2] - 1.0) > 1e-3):
            bad.append([bn, s_l])
    by_name = {}
    for k, v in per.items():
        by_name[k.split(":", 1)[1]] = v
    comp = 0.0
    for idx in CHAIN_TO_SPINE02:
        if idx < len(names):
            tv = by_name.get(names[idx], {}).get("t")
            if tv:
                comp += (tv[0] ** 2 + tv[1] ** 2 + tv[2] ** 2) ** 0.5
    return {"n_bones": len(names), "bad_scales": bad, "per_bone": per,
            "composed_chain_to_spine02_cm": round(comp, 4),
            "named": {b: by_name.get(b) for b in ("GN_Endo", "root", "pelvis", "spine_01", "spine_02")}}


def anim_frame0(pkg):
    a = unreal.load_asset(pkg)
    if a is None:
        return "NOT_LOADED"
    try:
        d = dump_pose(a.get_anim_pose_at_frame(0, unreal.AnimPoseEvaluationOptions()))
        return {"named": d["named"], "bad_scales": d["bad_scales"]}
    except Exception as exc:  # noqa: BLE001
        note("anim_frame0." + pkg.rsplit("/", 1)[-1], "%s: %s" % (type(exc).__name__, exc))
        return "EXC " + type(exc).__name__


# ---- (1) the LIVE skeleton ------------------------------------------------------------
out("--- (1) LIVE skeleton ref pose %s" % LIVE_SKEL)
ls = unreal.load_asset(LIVE_SKEL)
if ls is None:
    note("live_skel", "NOT_LOADED")
    res["t"]["live_skeleton"] = "NOT_LOADED"
else:
    res["t"]["live_skeleton"] = dump_pose(ls.get_reference_pose())
    d = res["t"]["live_skeleton"]
    out("   n_bones=%d bad_scales=%s composed_chain_to_spine02_cm=%s"
        % (d["n_bones"], d["bad_scales"], d["composed_chain_to_spine02_cm"]))
    out("   named=%s" % json.dumps(d["named"], default=str))

# ---- (2) the LIVE anims' frame-0 pose -------------------------------------------------
out("--- (2) LIVE anim frame-0 pose (expect max scale 100.0 = the defect)")
res["t"]["live_anim_frame0"] = {}
for a in LIVE_ANIMS:
    r = anim_frame0(a)
    res["t"]["live_anim_frame0"][a.rsplit("/", 1)[-1]] = r
    if isinstance(r, dict):
        endo = r["named"].get("GN_Endo")
        out("   %s GN_Endo=%s bad=%s" % (a.rsplit("/", 1)[-1], endo, r["bad_scales"]))
    else:
        out("   %s -> %s" % (a.rsplit("/", 1)[-1], r))

# ---- (3) in-process positive control: a cmanim2 import --------------------------------
out("--- (3) CONTROL: import cmanim2 -> %s/A13" % T)
ui = unreal.FbxImportUI()
ui.set_editor_property("import_mesh", True)
ui.set_editor_property("import_as_skeletal", True)
ui.set_editor_property("import_animations", True)
ui.set_editor_property("import_materials", False)
ui.set_editor_property("import_textures", False)
ui.set_editor_property("create_physics_asset", False)
smi = ui.get_editor_property("skeletal_mesh_import_data")
for prop, val in [("use_t0_as_ref_pose", False), ("convert_scene_unit", False)]:
    try:
        smi.set_editor_property(prop, val)
    except Exception as exc:  # noqa: BLE001
        note("smi." + prop, type(exc).__name__)
t = unreal.AssetImportTask()
t.set_editor_property("filename", CMANIM2)
t.set_editor_property("destination_path", T)
t.set_editor_property("destination_name", "A13")
t.set_editor_property("replace_existing", True)
t.set_editor_property("replace_existing_settings", True)
t.set_editor_property("automated", True)
t.set_editor_property("save", False)
t.set_editor_property("options", ui)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])

C_SKEL = T + "/A13_Skeleton"
cs = unreal.load_asset(C_SKEL)
if cs is None:
    note("control_skel", "NOT_LOADED")
    res["t"]["control_skeleton"] = "NOT_LOADED"
else:
    res["t"]["control_skeleton"] = dump_pose(cs.get_reference_pose())
    d = res["t"]["control_skeleton"]
    out("   CONTROL n_bones=%d bad_scales=%s composed_chain_to_spine02_cm=%s"
        % (d["n_bones"], d["bad_scales"], d["composed_chain_to_spine02_cm"]))
    out("   CONTROL named=%s" % json.dumps(d["named"], default=str))

res["t"]["control_anim_frame0"] = {}
for s in SUF:
    p = T + "/A13GN_Endo_GN_" + s
    r = anim_frame0(p)
    res["t"]["control_anim_frame0"][s] = r
    out("   CONTROL anim %s -> %s" % (s, (r["named"].get("GN_Endo") if isinstance(r, dict) else r)))

# ---- (4) clothing entry: live mesh vs a cmanim2-imported mesh --------------------------
out("--- (4) clothing entries (does a mesh replacement force a C++ re-bind?)")
for label, mp in (("live", LIVE_MESH), ("control_A13", T + "/A13")):
    m = unreal.load_asset(mp)
    entry = {"loaded": m is not None}
    if m is not None:
        for i in range(0, 8):
            try:
                c = m.get_editor_property("mesh_clothing_assets")
                entry["mesh_clothing_assets"] = [ptr(x) for x in (c or [])]
            except Exception as exc:  # noqa: BLE001
                entry["mesh_clothing_assets"] = "EXC " + type(exc).__name__
            try:
                entry["section0_clothing"] = ptr(m.get_section_clothing_asset(0, i))
            except Exception as exc:  # noqa: BLE001
                entry["section0_clothing"] = "EXC " + type(exc).__name__
            break
    res["t"]["clothing_" + label] = entry
    out("   %s -> %s" % (label, json.dumps(entry, default=str)))

# ---- (5) full enumeration of the temp folder (no unproven zero) ----------------------
out("--- (5) full enumeration of %s" % T)
try:
    names = list(unreal.EditorAssetLibrary.list_assets(T, recursive=False, include_folder=False))
    res["t"]["temp_assets"] = [str(x).split("/")[-1].split(".")[0] for x in names]
except Exception as exc:  # noqa: BLE001
    note("list_assets", "%s: %s" % (type(exc).__name__, exc))
    res["t"]["temp_assets"] = "EXC"
out("   count=%s names=%s" % (
    len(res["t"]["temp_assets"]) if isinstance(res["t"]["temp_assets"], list) else "?",
    res["t"]["temp_assets"]))

ls_bad = res["t"]["live_skeleton"]["bad_scales"] if isinstance(res["t"]["live_skeleton"], dict) else None
cs_bad = res["t"]["control_skeleton"]["bad_scales"] if isinstance(res["t"]["control_skeleton"], dict) else None
ctrl_ok = cs_bad == [] and isinstance(res["t"]["control_skeleton"], dict) \
    and abs(res["t"]["control_skeleton"]["composed_chain_to_spine02_cm"] - 118.1245) < 0.05
live_anim_bad = [k for k, v in res["t"]["live_anim_frame0"].items()
                 if isinstance(v, dict) and v["bad_scales"]]
ctrl_anim_bad = [k for k, v in res["t"]["control_anim_frame0"].items()
                 if isinstance(v, dict) and v["bad_scales"]]
res["gates"] = {
    "instrument_proven_control_scale1": ctrl_ok,
    "live_skeleton_needs_skeleton_work": bool(ls_bad),
    "live_skeleton_bad_count": len(ls_bad) if ls_bad is not None else None,
    "live_anims_carry_100": live_anim_bad,
    "control_anims_clean": ctrl_anim_bad,
    "control_clothing_entries": res["t"].get("clothing_control_A13", {}).get("mesh_clothing_assets"),
    "live_clothing_entries": res["t"].get("clothing_live", {}).get("mesh_clothing_assets"),
}
out("GATES %s" % json.dumps(res["gates"], default=str))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % res["errors"])
out("PROBE_W35O_DONE wrote %s" % OUT)
