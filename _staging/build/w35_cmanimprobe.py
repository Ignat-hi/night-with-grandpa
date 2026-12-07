"""W35 cmanim probe: one editor session, TWO imports of the cmanim FBX.

Answers three questions in one run:
  1. NAMING RULE -- what are the imported AnimSequence asset names, and which token do they
     key off (destination_name or the skeleton asset name)?  Two imports with different
     destination_name isolate it.
  2. ANIM LEG -- does the imported anim read GN_Endo scale = 1.0 and cm locals?
     (the offline transform is proven: 900/900 curves, 300 T x100, 12 GN_Endo S 100->1, all
     300 R byte-identical -- _staging/build/w35_cmverify.py)
  3. MESH/SKELETON -- does the cm36 half still gate (25 bones, all scales 1.0, composed 118.12,
     Z-up cm bounds) when the anims ride along?

CONTROL (paired, same instrument): the LIVE 4 anims and LIVE skeleton must still read
GN_Endo s=(100,100,100) / pelvis t=(0,-0.95,0).  If that control ever reads 1.0/cm, the
instrument is broken and nothing below counts.

save=False: nothing persists.
"""
import io
import json
import re
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_cmanimprobe.json"
DEST = "/Game/TempW35g"
FBX = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cmanim.fbx"
LIVE_FOLDER = "/Game/GN_Character"
LIVE_SKEL = LIVE_FOLDER + "/GN_Grandpa_Skeleton"
LIVE_ANIMS = [LIVE_FOLDER + "/GN_Grandpa_Anim_GN_Endo_GN_" + s
              for s in ("Idle", "Walk", "Charge", "Grab")]
WATCH = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head")

res = {"errors": [], "imports": {}, "control": {}}
APX = unreal.AnimPoseExtensions
LIBS = unreal.AnimationLibrary
EAD = unreal.EditorAssetLibrary
NUM = r"([-+0-9.eE]+)"


def out(m):
    unreal.log("[W46] " + str(m))
    print("[W46] " + str(m), flush=True)


def note(w, m):
    res["errors"].append("%s: %s" % (w, m))


def split_top(payload):
    groups, depth, cur = [], 0, []
    for ch in payload:
        if ch == "(":
            depth += 1
            if depth == 1:
                cur = []
                continue
        elif ch == ")":
            depth -= 1
            if depth == 0:
                groups.append("".join(cur))
                continue
        if depth >= 1:
            cur.append(ch)
    return groups


def parse_pose(txt):
    meta = {}
    if not txt:
        return {}, meta
    m = re.search(r"BoneNames=\((.*?)\)", txt)
    names = re.findall(r'"([^"]+)"', m.group(1)) if m else []
    m = re.search(r"ParentBoneIndices=\(([^)]*)\)", txt)
    meta["parents"] = [int(x) for x in m.group(1).split(",")] if m else []
    meta["names"] = names
    m = re.search(r"LocalSpacePoses=\(", txt)
    if not m or not names:
        return {}, meta
    start = m.end()
    depth, i = 1, start
    while i < len(txt) and depth:
        if txt[i] == "(":
            depth += 1
        elif txt[i] == ")":
            depth -= 1
        i += 1
    groups = split_top(txt[start:i - 1])
    meta["n_groups"] = len(groups)
    rows = {}
    for gi, g in enumerate(groups):
        name = names[gi] if gi < len(names) else "#%d" % gi
        e = {"s": [1.0, 1.0, 1.0], "t": [0.0, 0.0, 0.0]}
        mm = re.search(r"Scale3D=\(X=" + NUM + ",Y=" + NUM + ",Z=" + NUM + r"\)", g)
        if mm:
            e["s"] = [float(mm.group(k)) for k in (1, 2, 3)]
        mm = re.search(r"Translation=\(X=" + NUM + ",Y=" + NUM + ",Z=" + NUM + r"\)", g)
        if mm:
            e["t"] = [float(mm.group(k)) for k in (1, 2, 3)]
        elif re.search(r"Translation\*=", g):
            e["t"] = "non-numeric"
        rows[name] = e
    return rows, meta


def watch(rows, rnd=4):
    o = {}
    for b in WATCH:
        r = rows.get(b)
        o[b] = "absent" if r is None else {
            "s": [round(x, 4) for x in r["s"]],
            "t": [round(x, rnd) for x in r["t"]] if isinstance(r["t"], list) else r["t"]}
    return o


def import_once(fbx, dest_name, anims=True):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("import_animations", anims)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    smi = ui.get_editor_property("skeletal_mesh_import_data")
    for prop, val in [("use_t0_as_ref_pose", False), ("convert_scene_unit", False)]:
        try:
            smi.set_editor_property(prop, val)
        except Exception as exc:  # noqa: BLE001
            note("%s.smi.%s" % (dest_name, prop), "%s: %s" % (type(exc).__name__, exc))
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx)
    task.set_editor_property("destination_path", DEST)
    task.set_editor_property("destination_name", dest_name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", ui)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    found = {"mesh": None, "skel": None, "anims": [], "other": []}
    for p in [str(x) for x in EAD.list_assets(DEST, True, False)]:
        obj = EAD.load_asset(p)
        if obj is None:
            found["other"].append(p)
            continue
        cn = obj.get_class().get_name()
        if cn == "SkeletalMesh":
            found["mesh"] = p
        elif cn == "Skeleton":
            found["skel"] = p
        elif cn == "AnimSequence":
            found["anims"].append(p)
        else:
            found["other"].append("%s [%s]" % (p, cn))
    return found


def read_skel(p):
    skel = EAD.load_asset(p)
    v = {"path": p, "loaded": skel is not None}
    if skel is None:
        return v
    txt = skel.get_reference_pose().export_text()
    rows, meta = parse_pose(txt)
    v["n_bones"] = meta.get("n_groups")
    v["rows"] = watch(rows)
    bad = [b for b, r in rows.items() if isinstance(r["s"], list)
           and max(abs(s - 1.0) for s in r["s"]) > 0.01]
    v["bad_scales"] = [[b, rows[b]["s"]] for b in bad]
    chain = 0.0
    for b in ("pelvis", "spine_01", "spine_02"):
        if b in rows and isinstance(rows[b]["t"], list):
            chain += abs(rows[b]["t"][1])
    v["composed_spine02"] = round(chain, 2)
    v["gates"] = {"bones_25": meta.get("n_groups") == 25,
                  "scales_all_one": not bad,
                  "composed_118": abs(chain - 118.12) <= 0.35}
    return v


def read_mesh(p):
    mesh = EAD.load_asset(p)
    v = {"path": p, "loaded": mesh is not None}
    if mesh is None:
        return v
    b = mesh.get_bounds()
    e = b.box_extent
    v["half_extent"] = (round(e.x, 2), round(e.y, 2), round(e.z, 2))
    v["origin"] = (round(b.origin.x, 2), round(b.origin.y, 2), round(b.origin.z, 2))
    v["gates"] = {"z_up_cm": (abs(e.z - 96.0) < 4.0 and abs(e.y - 25.8) < 4.0
                              and abs(e.x - 35.6) < 4.0)}
    return v


def read_anim(p, rnd=4):
    a = EAD.load_asset(p)
    v = {"path": p, "name": p.rsplit("/", 1)[-1].split(".")[0], "loaded": a is not None}
    if a is None:
        return v
    try:
        v["n_frames"] = int(LIBS.get_num_frames(a))
    except Exception as exc:  # noqa: BLE001
        note(p + ".get_num_frames", "%s: %s" % (type(exc).__name__, exc))
        v["n_frames"] = None
    try:
        v["length_s"] = round(float(LIBS.get_sequence_length(a)), 4)
    except Exception as exc:  # noqa: BLE001
        note(p + ".length", type(exc).__name__)
    try:
        v["skeleton"] = str(a.get_editor_property("skeleton"))
    except Exception:  # noqa: BLE001
        try:
            v["skeleton"] = str(a.skeleton)
        except Exception:  # noqa: BLE001
            v["skeleton"] = None
    frames = [0] + ([v["n_frames"] // 2] if v.get("n_frames") else [])
    for fr in frames:
        try:
            pose = APX.get_anim_pose_at_frame(a, fr, unreal.AnimPoseEvaluationOptions())
            rows, meta = parse_pose(pose.export_text())
            v["f%d" % fr] = {"n_groups": meta.get("n_groups"), "rows": watch(rows, rnd)}
        except Exception as exc:  # noqa: BLE001
            v["f%d" % fr] = {"err": "%s: %s" % (type(exc).__name__, exc)}
    v["gates"] = {}
    mid = v.get("f%d" % (v.get("n_frames", 0) // 2)) if v.get("n_frames") else None
    if mid and mid.get("rows") and mid["rows"].get("GN_Endo") not in (None, "absent"):
        ge = mid["rows"]["GN_Endo"]
        pel = mid["rows"].get("pelvis", {})
        v["gates"]["root_scale_one"] = max(abs(s - 1.0) for s in ge["s"]) < 0.01
        v["gates"]["pelvis_cm"] = (isinstance(pel.get("t"), list)
                                   and abs(abs(pel["t"][1]) - 95.0) < 1.0)
    return v


# ---- CONTROL ---------------------------------------------------------------------------------
ctl = {"live_skeleton": {}, "live_anims": {}}
try:
    live = read_skel(LIVE_SKEL)
    ctl["live_skeleton"] = live
    rows = live.get("rows") or {}
    ctl["expected_defect"] = {
        "GN_Endo_scale_100": abs(max(rows.get("GN_Endo", {}).get("s", [0]) or [0]) - 100.0) < 1e-2
        if isinstance(rows.get("GN_Endo", {}).get("s"), list) else False,
        "pelvis_metre": bool(isinstance(rows.get("pelvis", {}).get("t"), list)
                             and abs(abs(rows["pelvis"]["t"][1]) - 0.95) < 1e-3)}
    CONTROL_OK = (ctl["expected_defect"]["GN_Endo_scale_100"]
                  and ctl["expected_defect"]["pelvis_metre"])
    out("CONTROL live skeleton GN_Endo=%s pelvis=%s" % (rows.get("GN_Endo"), rows.get("pelvis")))
except Exception as exc:  # noqa: BLE001
    note("control.live_skeleton", "%s: %s" % (type(exc).__name__, exc))
    CONTROL_OK = False
ctl["CONTROL_OK"] = CONTROL_OK
out("CONTROL_OK=%s (instrument reproduces the KNOWN live 100 + metre pelvis)" % CONTROL_OK)

for a in LIVE_ANIMS:
    try:
        ctl["live_anims"][a.rsplit("/", 1)[-1]] = read_anim(a)
    except Exception as exc:  # noqa: BLE001
        note("control.live_anim." + a, "%s: %s" % (type(exc).__name__, exc))
res["control"] = ctl
for k, v in ctl["live_anims"].items():
    m = v.get("f%d" % (v.get("n_frames", 0) // 2)) if v.get("n_frames") else None
    if m and m.get("rows"):
        out("CONTROL live %-46s mid GN_Endo=%s pelvis=%s"
            % (k, m["rows"].get("GN_Endo"), m["rows"].get("pelvis")))

# ---- IMPORTS ---------------------------------------------------------------------------------
for dest_name in ("Probe_W35g_cmanim", "ZZ_ProbeName2"):
    out("=== import destination_name=%s" % dest_name)
    try:
        found = import_once(FBX, dest_name, anims=True)
    except Exception as exc:  # noqa: BLE001
        note("import." + dest_name, "%s: %s" % (type(exc).__name__, exc))
        out("  IMPORT FAILED %s" % exc)
        continue
    d = {"found": found,
         "anim_names": [p.rsplit("/", 1)[-1].split(".")[0] for p in found["anims"]],
         "other": found["other"]}
    out("  assets: mesh=%s skel=%s anims=%s other=%s"
        % (found["mesh"], found["skel"], d["anim_names"], found["other"]))
    if found["skel"]:
        d["skel"] = read_skel(found["skel"])
        out("  SKEL bones=%s bad=%s composed=%s gates=%s"
            % (d["skel"].get("n_bones"), d["skel"].get("bad_scales"),
               d["skel"].get("composed_spine02"), d["skel"].get("gates")))
        out("  SKEL rows=%s" % json.dumps(d["skel"].get("rows"), default=str))
    if found["mesh"]:
        d["mesh"] = read_mesh(found["mesh"])
        out("  MESH half=%s origin=%s gates=%s"
            % (d["mesh"].get("half_extent"), d["mesh"].get("origin"), d["mesh"].get("gates")))
    d["anims"] = []
    for p in found["anims"]:
        av = read_anim(p)
        d["anims"].append(av)
        mid = av.get("f%d" % (av.get("n_frames", 0) // 2)) if av.get("n_frames") else None
        out("  ANIM %-46s frames=%s len=%s" % (av["name"], av.get("n_frames"), av.get("length_s")))
        out("       skeleton=%s" % av.get("skeleton"))
        if mid and mid.get("rows"):
            out("       mid GN_Endo=%s pelvis=%s" % (mid["rows"].get("GN_Endo"),
                                                     mid["rows"].get("pelvis")))
        out("       gates=%s" % av.get("gates"))
    res["imports"][dest_name] = d

# ---- naming-rule diff ------------------------------------------------------------------------
try:
    a1 = res["imports"]["Probe_W35g_cmanim"]["anim_names"]
    a2 = res["imports"]["ZZ_ProbeName2"]["anim_names"]
    res["naming"] = {"dest1": a1, "dest2": a2,
                     "same_names": sorted(a1) == sorted(a2),
                     "note": ("names DO NOT depend on destination_name" if sorted(a1) == sorted(a2)
                              else "names DO depend on destination_name")}
    out("NAMING dest1=%s" % a1)
    out("NAMING dest2=%s" % a2)
    out("NAMING %s" % res["naming"]["note"])
except Exception as exc:  # noqa: BLE001
    note("naming", type(exc).__name__)

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % res["errors"])
out("W35_CMANIMPROBE_DONE wrote %s" % OUT)
