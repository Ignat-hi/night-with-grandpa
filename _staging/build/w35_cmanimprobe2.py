"""W35 cmanim probe 2: settle the SKELETAL MESH BOUNDS anomaly.

FINDING FROM PROBE 1 (`_staging/w35_cmanimprobe.json`): every gate passed EXCEPT the
mesh-bounds proxy -- the cmanim skeletal import read half=(49.22, 66.17, 162.55)
origin=(0.0, 18.68, 172.03) while the cm36 mesh-only import (probe6) read
half=(35.62, 25.83, 96.03) origin=(1.27, 0.53, 93.54).

The only flag that differed between those two runs is `import_animations`.
`LogInterchangeImport: MeshPayload (FBXSDK) ... [1 50938 25999]` is IDENTICAL for ORIG,
cm25, cm28, cm29, cm31..cm36 and cmanim (30 log lines checked), so the FBX geometry
payload did not change.  This probe asks WHY the reading differs, with ORIG as the
paired control on every channel.

Five imports, one editor session, all save=False:
  A  ORIG  Art/GN_Grandpa_v43.fbx   skeletal  anims=True   <- CONTROL for the reading
  B  cmanim                         skeletal  anims=False
  C  cmanim                         skeletal  anims=True
  D  ORIG                            static
  E  cmanim                          static    <- the brief's GO test (live magnitudes)

Decision:
  A == C  -> the reading is a property of the anims flag, not of my file.
  B == cm36's (35.62,25.83,96.03) -> anims are the only cause of the inflation.
  D == E  -> geometry byte-identical to ORIG as seen by a static import (GO).

Reads every bounds channel separately (`get_bounds`, `imported_bounds`, `extended_bounds`,
the two bound extensions, and the LOD0 vertex/triangle counts) so a difference cannot hide
behind an unlabelled aggregate.  No exception is swallowed silently: every one is recorded
in `errors`.
"""
import io
import json
import re
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_cmanimprobe2.json"
DEST = "/Game/TempW35h"
ORIG = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
CMANIM = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cmanim.fbx"
LIVE_SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton"
WATCH = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02")

res = {"errors": [], "imports": {}, "control": {}}
APX = unreal.AnimPoseExtensions
EAD = unreal.EditorAssetLibrary
NUM = r"([-+0-9.eE]+)"


def out(m):
    unreal.log("[W47] " + str(m))
    print("[W47] " + str(m), flush=True)


def note(w, m):
    res["errors"].append("%s: %s" % (w, m))


def bnd(b):
    if b is None:
        return None
    try:
        return {"half": [round(b.box_extent.x, 2), round(b.box_extent.y, 2),
                          round(b.box_extent.z, 2)],
                "origin": [round(b.origin.x, 2), round(b.origin.y, 2), round(b.origin.z, 2)],
                "sphere": round(b.sphere_radius, 2)}
    except Exception as exc:  # noqa: BLE001
        return {"err": "%s: %s" % (type(exc).__name__, exc)}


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
        rows[name] = e
    return rows, meta


def watch(rows, rnd=4):
    o = {}
    for b in WATCH:
        r = rows.get(b)
        o[b] = "absent" if r is None else {
            "s": [round(x, 4) for x in r["s"]],
            "t": [round(x, rnd) for x in r["t"]]}
    return o


def read_skel(p):
    skel = EAD.load_asset(p)
    v = {"path": p, "loaded": skel is not None}
    if skel is None:
        return v
    txt = skel.get_reference_pose().export_text()
    rows, meta = parse_pose(txt)
    v["n_bones"] = meta.get("n_groups")
    v["rows"] = watch(rows)
    bad = [b for b, r in rows.items() if max(abs(s - 1.0) for s in r["s"]) > 0.01]
    v["bad_scales"] = [[b, rows[b]["s"]] for b in bad]
    chain = sum(abs(rows[b]["t"][1]) for b in ("pelvis", "spine_01", "spine_02") if b in rows)
    v["composed_spine02"] = round(chain, 2)
    v["gates"] = {"bones_25": meta.get("n_groups") == 25, "scales_all_one": not bad,
                  "composed_118": abs(chain - 118.12) <= 0.35}
    return v


def read_bounds(p):
    """Every bounds channel, labelled, no silent swallow."""
    a = EAD.load_asset(p)
    v = {"path": p, "class": a.get_class().get_name() if a else None}
    if a is None:
        return v
    try:
        v["get_bounds"] = bnd(a.get_bounds())
    except Exception as exc:  # noqa: BLE001
        v["get_bounds"] = {"err": "%s: %s" % (type(exc).__name__, exc)}
    for prop in ("imported_bounds", "extended_bounds", "bounds",
                 "negative_bounds_extension", "positive_bounds_extension"):
        try:
            val = a.get_editor_property(prop)
        except Exception as exc:  # noqa: BLE001
            v[prop] = {"err": "%s" % type(exc).__name__}
            continue
        if hasattr(val, "box_extent"):
            v[prop] = bnd(val)
        else:
            v[prop] = (list(val) if hasattr(val, "__len__") and not isinstance(val, str)
                       else str(val))
    for fn in ("get_num_vertices", "get_num_triangles"):
        try:
            v[fn] = int(getattr(a, fn)(0))
        except Exception as exc:  # noqa: BLE001
            v[fn] = {"err": "%s" % type(exc).__name__}
    try:
        v["lod_count"] = int(a.get_editor_property("lod_info").__len__())
    except Exception as exc:  # noqa: BLE001
        v["lod_count"] = {"err": "%s" % type(exc).__name__}
    return v


def import_once(fbx, dest_name, skeletal=True, anims=True):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", skeletal)
    ui.set_editor_property("import_animations", anims)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    if skeletal:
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
    found = {"mesh": [], "skel": [], "anims": [], "other": []}
    for p in [str(x) for x in EAD.list_assets(DEST, True, False)]:
        bare = p.rsplit("/", 1)[-1].split(".")[0]
        if not bare.startswith(dest_name):
            continue  # an earlier case in this same session owns it
        obj = EAD.load_asset(p)
        if obj is None:
            found["other"].append(p + " [load=None]")
            continue
        cn = obj.get_class().get_name()
        found["mesh" if cn in ("SkeletalMesh", "StaticMesh") else
              ("skel" if cn == "Skeleton" else
               ("anims" if cn == "AnimSequence" else "other"))].append(p)
    return found


# ---- CONTROL: the live skeleton must still read the KNOWN defect -----------------------------
try:
    live = read_skel(LIVE_SKEL)
    res["control"]["live_skeleton"] = live
    rows = live.get("rows") or {}
    ge = rows.get("GN_Endo", {}).get("s")
    pel = rows.get("pelvis", {}).get("t")
    CONTROL_OK = (isinstance(ge, list) and abs(max(ge) - 100.0) < 1e-2
                  and isinstance(pel, list) and abs(abs(pel[1]) - 0.95) < 1e-3)
    out("CONTROL live skeleton GN_Endo=%s pelvis=%s" % (rows.get("GN_Endo"), rows.get("pelvis")))
except Exception as exc:  # noqa: BLE001
    note("control.live_skeleton", "%s: %s" % (type(exc).__name__, exc))
    CONTROL_OK = False
res["control"]["CONTROL_OK"] = CONTROL_OK
out("CONTROL_OK=%s (instrument reproduces the KNOWN live 100 + metre pelvis)" % CONTROL_OK)

# ---- five imports ----------------------------------------------------------------------------
CASES = [
    ("A_orig_skel_anims", ORIG, "Ref_Orig_Anims", True, True),
    ("B_cmanim_skel_noanim", CMANIM, "Probe_NoAnim", True, False),
    ("C_cmanim_skel_anims", CMANIM, "Probe_WithAnim", True, True),
    ("D_orig_static", ORIG, "Ref_Orig_Static", False, False),
    ("E_cmanim_static", CMANIM, "Probe_Stat", False, False),
]
for key, fbx, dest, skeletal, anims in CASES:
    out("=== %s  fbx=%s skeletal=%s anims=%s" % (key, fbx.rsplit("\\", 1)[-1], skeletal, anims))
    try:
        found = import_once(fbx, dest, skeletal=skeletal, anims=anims)
    except Exception as exc:  # noqa: BLE001
        note("import." + key, "%s: %s" % (type(exc).__name__, exc))
        out("  IMPORT FAILED %s" % exc)
        continue
    d = {"found": found,
         "anim_names": [p.rsplit("/", 1)[-1].split(".")[0] for p in found["anims"]]}
    out("  mesh=%s skel=%s anims=%s other=%s"
        % (found["mesh"], found["skel"], d["anim_names"], found["other"]))
    if found["skel"]:
        d["skel"] = read_skel(found["skel"][0])
        out("  SKEL bones=%s bad=%s composed=%s gates=%s"
            % (d["skel"].get("n_bones"), d["skel"].get("bad_scales"),
               d["skel"].get("composed_spine02"), d["skel"].get("gates")))
    d["bounds"] = [read_bounds(p) for p in found["mesh"]]
    for b in d["bounds"]:
        out("  BOUNDS %s [%s] get_bounds=%s verts=%s tris=%s"
            % (b["path"].rsplit("/", 1)[-1], b.get("class"), b.get("get_bounds"),
               b.get("get_num_vertices"), b.get("get_num_triangles")))
    res["imports"][key] = d

# ---- the diff that decides -------------------------------------------------------------------
try:
    A = res["imports"]["A_orig_skel_anims"]["bounds"][0]
    B = res["imports"]["B_cmanim_skel_noanim"]["bounds"][0]
    C = res["imports"]["C_cmanim_skel_anims"]["bounds"][0]
    D = res["imports"]["D_orig_static"]["bounds"][0]
    E = res["imports"]["E_cmanim_static"]["bounds"][0]
    verdict = {
        "A_skel_anims": A.get("get_bounds"),
        "B_skel_noanim": B.get("get_bounds"),
        "C_skel_anims": C.get("get_bounds"),
        "D_static_orig": D.get("get_bounds"),
        "E_static_cmanim": E.get("get_bounds"),
        "cm36_probe6_reference": {"half": [35.62, 25.83, 96.03], "origin": [1.27, 0.53, 93.54]},
        "A_eq_C_reading_is_anims_flag_not_my_file": A.get("get_bounds") == C.get("get_bounds"),
        "B_eq_cm36_reference": B.get("get_bounds") == {"half": [35.62, 25.83, 96.03],
                                                       "origin": [1.27, 0.53, 93.54],
                                                       "sphere": (B.get("get_bounds") or {}).get("sphere")},
        "D_eq_E_geometry_identical_to_ORIG": D.get("get_bounds") == E.get("get_bounds"),
        "verts_D": D.get("get_num_vertices"), "verts_E": E.get("get_num_vertices"),
        "tris_D": D.get("get_num_triangles"), "tris_E": E.get("get_num_triangles"),
    }
    res["verdict"] = verdict
    out("VERDICT %s" % json.dumps({k: v for k, v in verdict.items()
                                   if k not in ("A_skel_anims", "B_skel_noanim",
                                                "C_skel_anims", "D_static_orig",
                                                "E_static_cmanim")}, default=str))
except Exception as exc:  # noqa: BLE001
    note("verdict", "%s: %s" % (type(exc).__name__, exc))
    out("VERDICT FAILED %s" % exc)

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % res["errors"])
out("W35_CMANIMPROBE2_DONE wrote %s" % OUT)
