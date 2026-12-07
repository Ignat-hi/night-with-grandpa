"""W35 apply (cloth refix) -- SAFE PLAN. Replaces the 100x/metre skeleton and the 100x anim
curves with the converted cmanim2 data, and NEVER WRITES GN_Grandpa_v43.uasset, so the live
mesh's inline cloth binding is untouched by construction.

Why that is possible -- measured THIS SESSION (probe15a/probe15b, [W47]/[W48]):
  A mesh saved with a valid skeleton reference and then NEVER saved again resolves, in a fresh
  process, to whatever asset now occupies that path -- even though the referenced object was
  deleted and a DIFFERENT object (new GUID) renamed onto the path.  probe15b: mesh file on disk
  mentions A_live_Skeleton x4 / Bnew_Skeleton x0; fresh read gives
  mesh.skeleton = /Game/TempW35q/A_live_Skeleton.A_live_Skeleton, valid=True, ref pose 25 bones
  bad=[].  VERDICT = RESOLVES_BY_PATH.

Every other primitive, all with an in-session control:
  rename_asset works iff the dest path is free; it moves the same UObject so dependents follow
      (probe10 Q1/Q2, probe11 P2, probe12 T5, probe14 step4, probe15a step5)
  delete_asset frees a REFERENCED asset's path and its disk .uasset   (probe11 P1/P3, probe12 T2,
      probe15a step3)
  a fresh dest import creates mesh + skeleton + 4 anims, all bound together, good data
      (probe12 T0, probe13 enumeration + control, probe14 step3, probe15a step4)
  cmanim2: 25 bones, bad scales [], composed chain to spine_02 = 118.1245 cm, anims frame-0
      max scale 1.0                              (probe13 control, probe14 step3, probe15a step4)
  the LIVE skeleton is 100x/metre and the LIVE anims carry 100x  (probe13 (1) and (2))
  the live mesh carries 1 inline clothing entry       (probe13 (4))

Sequence:
  0 preflight (read-only; aborts before ANY destructive call)
  1 delete the 4 live anims            (free the shipped anim paths)
  2 delete the live skeleton           (free the shipped skeleton path; the mesh's in-session ptr
                                        goes None and STAYS None -- we never save the mesh)
  3 import cmanim2 -> dest GN_Grandpa_Build: junk mesh + GOOD skeleton + 4 anims
  4 rename GN_Grandpa_Build_Skeleton -> GN_Grandpa_Skeleton   (the 4 anims follow)
  5 rename the 4 anims -> the shipped GN_Grandpa_Anim_GN_Endo_GN_* paths
  6 repoint CA_GN_Cloak.skeleton -> GN_Grandpa_Skeleton
  7 delete the junk mesh GN_Grandpa_Build
  8 verify + gates, then SAVE only {skeleton, 4 anims, CA_GN_Cloak}

Hard rules honoured: GN_Grandpa_v43.uasset is never written (SHA256 gated before/after);
BP_Threat.uasset is never touched (SHA256 gated before/after); nothing is saved unless every
gate passes.
"""
import hashlib
import io
import json
import os
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_apply.json"
PROG = r"E:\GNight\_staging\w35_apply_progress.log"
BACKUP = r"E:\GNight\_staging\backup\w35_pre_apply"
B = r"E:\GNight\_staging\blender\out"
CMANIM2 = B + r"\GN_Grandpa_v43_cmanim2.fbx"
SUF = ("Idle", "Walk", "Charge", "Grab")
CHAR = "/Game/GN_Character"
CONTENT = r"E:\GNight\Content\GN_Character"

MESH = CHAR + "/GN_Grandpa_v43"
SKEL = CHAR + "/GN_Grandpa_Skeleton"
BUILD = CHAR + "/GN_Grandpa_Build"
BUILD_SKEL = BUILD + "_Skeleton"
BUILD_ANIMS = [BUILD + "GN_Endo_GN_" + s for s in SUF]
ANIMS = [CHAR + "/GN_Grandpa_Anim_GN_Endo_GN_" + s for s in SUF]
CLOAK = CHAR + "/CA_GN_Cloak"
BP_THREAT = CHAR + "/BP_Threat"
EXPECT_COMPOSED = 118.1245
EXPECT_COMPOSED_M = 1.1812
# probe13's composed chain = |local t| of these three bones summed = the world height of spine_02:
# 95 + 7 + 16.1245 = 118.1245 cm (control) / 0.95 + 0.07 + 0.161245 = 1.1812 m (live defect).
CHAIN = ("pelvis", "spine_01", "spine_02")

res = {"steps": [], "errors": []}
ead = unreal.EditorAssetLibrary


def out(m):
    unreal.log("[W49] " + str(m))
    print("[W49] " + str(m), flush=True)


def step(n, m):
    res["steps"].append("STEP%d: %s" % (n, m))
    with open(PROG, "a", encoding="utf-8") as fh:
        fh.write("STEP%d %s\n" % (n, m))
    out("STEP%d %s" % (n, m))


def note(k, e):
    res["errors"].append("%s: %s" % (k, e))


def flush():
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)


def sha(p):
    if not os.path.isfile(p):
        return None
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest().upper()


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
        return "?"


def skel_of(pkg):
    o = unreal.load_asset(pkg)
    if o is None:
        return "NOT_LOADED"
    try:
        return ptr(o.get_editor_property("skeleton"))
    except Exception as exc:  # noqa: BLE001
        return "EXC " + type(exc).__name__


def refpose(pkg):
    o = unreal.load_asset(pkg)
    if o is None:
        return "NOT_LOADED"
    try:
        p = o.get_reference_pose()
        names = [str(x) for x in p.get_bone_names()]
        per, bad, comp = {}, [], 0.0
        for bn in names:
            t = p.get_ref_bone_pose(bn)
            tv, sv = nums(t.translation), nums(t.scale3d)
            per[bn] = {"t": tv, "s": sv}
            if isinstance(sv, list) and any(abs(c - 1.0) > 1e-3 for c in sv):
                bad.append([bn, sv])
        for bn in CHAIN:
            tv = per.get(bn, {}).get("t")
            if isinstance(tv, list):
                comp += (tv[0] ** 2 + tv[1] ** 2 + tv[2] ** 2) ** 0.5
        return {"n": len(names), "bad": bad, "composed": round(comp, 4),
                "chain": {b: per.get(b) for b in CHAIN},
                "named": {b: per.get(b) for b in ("GN_Endo", "root") + CHAIN}}
    except Exception as exc:  # noqa: BLE001
        note("refpose." + pkg.rsplit("/", 1)[-1], type(exc).__name__)
        return "EXC"


def frame0(pkg):
    a = unreal.load_asset(pkg)
    if a is None:
        return "NOT_LOADED"
    try:
        p = a.get_anim_pose_at_frame(0, unreal.AnimPoseEvaluationOptions())
        mx = 0.0
        for bn in [str(x) for x in p.get_bone_names()]:
            try:
                sv = p.get_ref_bone_pose(bn).scale3d
                mx = max(mx, abs(sv.x), abs(sv.y), abs(sv.z))
            except Exception:  # noqa: BLE001
                pass
        return round(mx, 6)
    except Exception as exc:  # noqa: BLE001
        note("frame0." + pkg.rsplit("/", 1)[-1], type(exc).__name__)
        return "EXC"


def cloth_of(pkg):
    m = unreal.load_asset(pkg)
    if m is None:
        return "NOT_LOADED"
    try:
        c = m.get_editor_property("mesh_clothing_assets")
        return [ptr(x) for x in (c or [])]
    except Exception as exc:  # noqa: BLE001
        return "EXC " + type(exc).__name__


def mentions(p, needle):
    if not os.path.isfile(p):
        return None
    with open(p, "rb") as fh:
        return fh.read().count(needle.encode("ascii"))


def imp(dest, anims):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("import_animations", bool(anims))
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    try:
        smi = ui.get_editor_property("skeletal_mesh_import_data")
        smi.set_editor_property("use_t0_as_ref_pose", False)
        smi.set_editor_property("convert_scene_unit", False)
    except Exception as exc:  # noqa: BLE001
        note("smi", type(exc).__name__)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", CMANIM2)
    t.set_editor_property("destination_path", CHAR)
    t.set_editor_property("destination_name", dest)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("replace_existing_settings", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", False)
    t.set_editor_property("options", ui)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])


# ============================ STEP 0: read-only preflight ============================
out("--- STEP0 preflight (read-only; aborts before any destructive call)")
pre = {
    "mesh_file": os.path.join(CONTENT, "GN_Grandpa_v43.uasset"),
    "skel_file": os.path.join(CONTENT, "GN_Grandpa_Skeleton.uasset"),
    "bp_file": os.path.join(CONTENT, "BP_Threat.uasset"),
}
pre["sha_mesh_before"] = sha(pre["mesh_file"])
pre["sha_bp_before"] = sha(pre["bp_file"])
pre["mesh_file_mentions_skel"] = mentions(pre["mesh_file"], "GN_Grandpa_Skeleton")
pre["bp_file_mentions"] = {s: mentions(pre["bp_file"], "GN_Grandpa_Anim_GN_Endo_GN_" + s) for s in SUF}
pre["mesh_exists"] = bool(ead.does_asset_exist(MESH))
pre["mesh_skel"] = skel_of(MESH)
pre["mesh_cloth"] = cloth_of(MESH)
pre["skel_exists"] = bool(ead.does_asset_exist(SKEL))
pre["skel_refpose"] = refpose(SKEL)
pre["cloak_exists"] = bool(ead.does_asset_exist(CLOAK))
pre["cloak_skel"] = skel_of(CLOAK)
pre["build_free"] = not bool(ead.does_asset_exist(BUILD))
pre["build_skel_free"] = not bool(ead.does_asset_exist(BUILD_SKEL))
pre["anims"] = {a.rsplit("/", 1)[-1]: {"exists": bool(ead.does_asset_exist(a)),
                                      "skel": skel_of(a), "frame0": frame0(a)} for a in ANIMS}
pre["converter_exists"] = os.path.isfile(CMANIM2)
pre["backup_files"] = sorted(os.listdir(BACKUP)) if os.path.isdir(BACKUP) else "MISSING"
res["step0_preflight"] = pre
for k, v in pre.items():
    out("   %s = %s" % (k, json.dumps(v, default=str)))
flush()

abort = []
if not pre["mesh_exists"] or not pre["sha_mesh_before"]:
    abort.append("live mesh missing on disk")
if not pre["mesh_file_mentions_skel"]:
    abort.append("GN_Grandpa_v43.uasset does not mention GN_Grandpa_Skeleton -- plan invalid")
if str(pre["mesh_skel"]).split(".")[-1] != "GN_Grandpa_Skeleton":
    abort.append("live mesh does not point at GN_Grandpa_Skeleton: %s" % pre["mesh_skel"])
if not isinstance(pre["mesh_cloth"], list) or len(pre["mesh_cloth"]) != 1:
    abort.append("live mesh clothing entries != 1: %s" % pre["mesh_cloth"])
if not pre["skel_exists"]:
    abort.append("live skeleton missing")
if not (isinstance(pre["skel_refpose"], dict) and pre["skel_refpose"]["bad"]):
    abort.append("live skeleton has NO bad scales -- defect not present, refusing to run")
if not (isinstance(pre["skel_refpose"], dict)
        and abs(pre["skel_refpose"]["composed"] - EXPECT_COMPOSED_M) < 0.01):
    abort.append("live skeleton composed != %.4f m: %s" % (EXPECT_COMPOSED_M,
                                                           pre["skel_refpose"].get("composed")
                                                           if isinstance(pre["skel_refpose"], dict) else "?"))
if not pre["cloak_exists"]:
    abort.append("CA_GN_Cloak missing")
if not pre["build_free"] or not pre["build_skel_free"]:
    abort.append("GN_Grandpa_Build collision")
if not all(v["exists"] for v in pre["anims"].values()):
    abort.append("not all 4 live anims exist")
if not all(isinstance(v["frame0"], float) and abs(v["frame0"] - 100.0) < 1.0
           for v in pre["anims"].values()):
    abort.append("live anims do not carry the 100x defect: %s"
                 % {k: v["frame0"] for k, v in pre["anims"].items()})
if not all(str(v["skel"]).split(".")[-1] == "GN_Grandpa_Skeleton" for v in pre["anims"].values()):
    abort.append("live anims do not point at GN_Grandpa_Skeleton")
if not pre["converter_exists"]:
    abort.append("cmanim2.fbx missing")
if not isinstance(pre["backup_files"], list) or len(pre["backup_files"]) < 11:
    abort.append("pre-apply backup incomplete: %s" % pre["backup_files"])
res["preflight_abort"] = abort
flush()
if abort:
    out("PREFLIGHT FAILED -- NOTHING TOUCHED: %s" % abort)
    out("APPLY_W35_ABORT")
    sys.exit(0)
out("   preflight OK -- proceeding")

# ============================ STEP 1: delete the 4 live anims ========================
step(1, "delete the 4 live anims (free the shipped anim paths)")
res["step1"] = {}
for a in ANIMS:
    try:
        rr = ead.delete_asset(a)
    except Exception as exc:  # noqa: BLE001
        note("step1." + a, type(exc).__name__)
        rr = "EXC"
    res["step1"][a.rsplit("/", 1)[-1]] = {"ret": str(rr), "exists": bool(ead.does_asset_exist(a))}
    out("   %s ret=%s exists=%s" % (a.rsplit("/", 1)[-1], rr,
                                    res["step1"][a.rsplit("/", 1)[-1]]["exists"]))
flush()

# ============================ STEP 2: delete the live skeleton =======================
step(2, "delete the live skeleton %s (free the shipped skeleton path)" % SKEL)
try:
    r2 = ead.delete_asset(SKEL)
except Exception as exc:  # noqa: BLE001
    note("step2", type(exc).__name__)
    r2 = "EXC"
res["step2"] = {"ret": str(r2), "exists": bool(ead.does_asset_exist(SKEL)),
                "mesh_skel_now": skel_of(MESH)}
out("   ret=%s exists=%s mesh.skel_now=%s" % (r2, res["step2"]["exists"],
                                             res["step2"]["mesh_skel_now"]))
out("   NOTE: mesh.skel_now=None is EXPECTED and harmless -- the mesh is never saved again, so")
out("         its on-disk reference to the path is untouched and resolves on reload (probe15b).")
flush()

# ============================ STEP 3: build the good assets ==========================
step(3, "import cmanim2 -> dest GN_Grandpa_Build (mesh+skeleton+4 anims)")
imp("GN_Grandpa_Build", True)
res["step3"] = {
    "build_mesh": bool(ead.does_asset_exist(BUILD)),
    "build_skel": bool(ead.does_asset_exist(BUILD_SKEL)),
    "build_skel_refpose": refpose(BUILD_SKEL),
    "build_anims": {a.rsplit("/", 1)[-1]: {"exists": bool(ead.does_asset_exist(a)),
                                           "skel": skel_of(a), "frame0": frame0(a)}
                    for a in BUILD_ANIMS},
}
out("   build_skel=%s refpose bad=%s composed=%s named=%s"
    % (res["step3"]["build_skel"],
       res["step3"]["build_skel_refpose"].get("bad") if isinstance(res["step3"]["build_skel_refpose"], dict) else "?",
       res["step3"]["build_skel_refpose"].get("composed") if isinstance(res["step3"]["build_skel_refpose"], dict) else "?",
       json.dumps(res["step3"]["build_skel_refpose"].get("named") if isinstance(res["step3"]["build_skel_refpose"], dict) else "?", default=str)))
for k, v in res["step3"]["build_anims"].items():
    out("   %s exists=%s skel=%s frame0=%s" % (k, v["exists"], v["skel"], v["frame0"]))
flush()
if not res["step3"]["build_skel"]:
    out("STEP3 FAILED -- no skeleton built; aborting (paths already freed; backups in %s)" % BACKUP)
    out("APPLY_W35_ABORT")
    sys.exit(0)

# ============================ STEP 4: skeleton into place ============================
step(4, "rename %s -> %s (the 4 anims follow)" % (BUILD_SKEL, SKEL))
try:
    r4 = ead.rename_asset(BUILD_SKEL, SKEL)
except Exception as exc:  # noqa: BLE001
    note("step4", type(exc).__name__)
    r4 = "EXC"
res["step4"] = {"ret": str(r4), "skel_exists": bool(ead.does_asset_exist(SKEL)),
                "build_skel_gone": not bool(ead.does_asset_exist(BUILD_SKEL)),
                "refpose": refpose(SKEL),
                "anims_skel_now": {a.rsplit("/", 1)[-1]: skel_of(a) for a in BUILD_ANIMS}}
out("   ret=%s skel_exists=%s refpose bad=%s composed=%s"
    % (r4, res["step4"]["skel_exists"],
       res["step4"]["refpose"].get("bad") if isinstance(res["step4"]["refpose"], dict) else "?",
       res["step4"]["refpose"].get("composed") if isinstance(res["step4"]["refpose"], dict) else "?"))
out("   anims_skel_now=%s" % json.dumps(res["step4"]["anims_skel_now"], default=str))
flush()
if not res["step4"]["skel_exists"]:
    out("STEP4 FAILED -- aborting before the anim renames")
    out("APPLY_W35_ABORT")
    sys.exit(0)

# ============================ STEP 5: anims into the shipped paths ===================
step(5, "rename the 4 anims to the shipped GN_Grandpa_Anim_GN_Endo_GN_* paths")
res["step5"] = {}
for src, dst in zip(BUILD_ANIMS, ANIMS):
    try:
        rr = ead.rename_asset(src, dst)
    except Exception as exc:  # noqa: BLE001
        note("step5." + src, type(exc).__name__)
        rr = "EXC"
    res["step5"][dst.rsplit("/", 1)[-1]] = {"ret": str(rr), "exists": bool(ead.does_asset_exist(dst)),
                                            "skel": skel_of(dst), "frame0": frame0(dst)}
    out("   %s ret=%s exists=%s skel=%s frame0=%s"
        % (dst.rsplit("/", 1)[-1], rr, res["step5"][dst.rsplit("/", 1)[-1]]["exists"],
           res["step5"][dst.rsplit("/", 1)[-1]]["skel"],
           res["step5"][dst.rsplit("/", 1)[-1]]["frame0"]))
flush()

# ============================ STEP 6: repoint the cloak ==============================
step(6, "repoint CA_GN_Cloak.skeleton -> %s" % SKEL)
try:
    ck = unreal.load_asset(CLOAK)
    ck.set_editor_property("skeleton", unreal.load_asset(SKEL))
    r6 = "set"
except Exception as exc:  # noqa: BLE001
    note("step6", type(exc).__name__)
    r6 = "EXC"
res["step6"] = {"ret": str(r6), "cloak_skel_now": skel_of(CLOAK)}
out("   ret=%s cloak.skel_now=%s" % (r6, res["step6"]["cloak_skel_now"]))
flush()

# ============================ STEP 7: delete the junk mesh ===========================
step(7, "delete the junk mesh GN_Grandpa_Build")
try:
    r7 = ead.delete_asset(BUILD)
except Exception as exc:  # noqa: BLE001
    note("step7", type(exc).__name__)
    r7 = "EXC"
res["step7"] = {"ret": str(r7), "exists": bool(ead.does_asset_exist(BUILD)),
                "skel_survived": bool(ead.does_asset_exist(SKEL))}
out("   ret=%s exists=%s skel_survived=%s" % (r7, res["step7"]["exists"],
                                             res["step7"]["skel_survived"]))
flush()

# ============================ STEP 8: verify + gates, then save ======================
step(8, "verify")
fin = {
    "sha_mesh_after": sha(pre["mesh_file"]),
    "sha_bp_after": sha(pre["bp_file"]),
    "skel_refpose": refpose(SKEL),
    "cloak_skel": skel_of(CLOAK),
    "mesh_cloth_now": cloth_of(MESH),
    "mesh_skel_in_session": skel_of(MESH),
    "anims": {a.rsplit("/", 1)[-1]: {"exists": bool(ead.does_asset_exist(a)),
                                    "skel": skel_of(a), "frame0": frame0(a)} for a in ANIMS},
    "junk_free": not bool(ead.does_asset_exist(BUILD)) and not bool(ead.does_asset_exist(BUILD_SKEL)),
}
res["step8_final"] = fin
rp = fin["skel_refpose"]
SKELPTR = SKEL + ".GN_Grandpa_Skeleton"
gates = {
    "defect_gone_all_scales_one": isinstance(rp, dict) and rp["bad"] == [],
    "defect_gone_composed_118": isinstance(rp, dict) and abs(rp["composed"] - EXPECT_COMPOSED) < 0.05,
    "four_anims_at_shipped_paths": all(v["exists"] for v in fin["anims"].values()),
    "anims_point_at_shipped_skeleton": all(v["skel"] == SKELPTR for v in fin["anims"].values()),
    "anims_frame0_scale_one": all(isinstance(v["frame0"], float) and abs(v["frame0"] - 1.0) <= 0.01
                                  for v in fin["anims"].values()),
    "cloak_points_at_shipped_skeleton": fin["cloak_skel"] == SKELPTR,
    "junk_assets_removed": fin["junk_free"],
    "MESH_FILE_UNTOUCHED": fin["sha_mesh_after"] == pre["sha_mesh_before"],
    "BP_THREAT_UNTOUCHED": fin["sha_bp_after"] == pre["sha_bp_before"],
}
res["gates"] = gates
for k, v in gates.items():
    out("   GATE %s = %s" % (k, v))
fin["saved"] = []
if all(gates.values()):
    step(8, "ALL GATES PASS -> saving skeleton + 4 anims + cloak (NOT the mesh, NOT BP_Threat)")
    for p in [SKEL, CLOAK] + ANIMS:
        try:
            fin["saved"].append([p.rsplit("/", 1)[-1], bool(ead.save_asset(p, only_if_is_dirty=False))])
        except Exception as exc:  # noqa: BLE001
            note("save." + p, type(exc).__name__)
            fin["saved"].append([p.rsplit("/", 1)[-1], "EXC"])
    out("   saved=%s" % json.dumps(fin["saved"], default=str))
    res["sha_mesh_after_save"] = sha(pre["mesh_file"])
    out("   mesh file sha after save = %s (must equal %s)"
        % (res["sha_mesh_after_save"], pre["sha_mesh_before"]))
    out("APPLY_W35_SAVED")
else:
    out("GATES FAILED -- nothing saved: %s" % [k for k, v in gates.items() if not v])
    out("APPLY_W35_GATES_FAILED")
flush()
out("errors=%s" % res["errors"])
out("APPLY_W35_DONE -> %s" % OUT)
