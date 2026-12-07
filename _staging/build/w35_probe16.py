"""W35 probe16: FRESH-PROCESS verification of the live cloth refix applied by w35_apply_final.py.

Nothing is imported, deleted or saved here. This run only reads what a brand-new process sees
after the apply, which is the only thing that counts as evidence:

  * does GN_Grandpa_v43 -- whose file was NEVER rewritten -- resolve to the NEW skeleton?
  * are the 4 shipped anims at the shipped paths, on that skeleton, with frame-0 scale 1.0?
  * does CA_GN_Cloak point at the shipped skeleton?
  * did the mesh keep its 1 inline clothing entry (i.e. the binding survived)?
  * is every GN_Grandpa_Build* junk asset gone from both the registry and the disk?
"""
import io
import json
import os
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_probe16.json"
CHAR = "/Game/GN_Character"
CONTENT = r"E:\GNight\Content\GN_Character"
SUF = ("Idle", "Walk", "Charge", "Grab")
MESH = CHAR + "/GN_Grandpa_v43"
SKEL = CHAR + "/GN_Grandpa_Skeleton"
SKELPTR = SKEL + ".GN_Grandpa_Skeleton"
ANIMS = [CHAR + "/GN_Grandpa_Anim_GN_Endo_GN_" + s for s in SUF]
CLOAK = CHAR + "/CA_GN_Cloak"
CHAIN = ("pelvis", "spine_01", "spine_02")

res = {"errors": []}
ead = unreal.EditorAssetLibrary


def out(m):
    unreal.log("[W50] " + str(m))
    print("[W50] " + str(m), flush=True)


def note(k, e):
    res["errors"].append("%s: %s" % (k, e))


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


out("=== what this FRESH process sees after the apply (nothing is written here) ===")

mesh_skel = skel_of(MESH)
r = {
    "mesh_skel": mesh_skel,
    "mesh_valid": bool(unreal.load_asset(MESH) is not None),
    "skel_refpose": refpose(SKEL),
    "mesh_cloth": cloth_of(MESH),
    "cloak_skel": skel_of(CLOAK),
    "anims": {a.rsplit("/", 1)[-1]: {"exists": bool(ead.does_asset_exist(a)),
                                    "skel": skel_of(a), "frame0": frame0(a)} for a in ANIMS},
    "junk_registry": {n: bool(ead.does_asset_exist(CHAR + "/" + n))
                      for n in ("GN_Grandpa_Build", "GN_Grandpa_Build_Skeleton",
                                "GN_Grandpa_BuildGN_Endo_GN_Idle", "GN_Grandpa_BuildGN_Endo_GN_Walk",
                                "GN_Grandpa_BuildGN_Endo_GN_Charge", "GN_Grandpa_BuildGN_Endo_GN_Grab")},
    "disk": {},
}
for n in ("GN_Grandpa_v43", "GN_Grandpa_Skeleton", "CA_GN_Cloak", "GN_Grandpa_PhysicsAsset",
          "GN_Grandpa_Anim_GN_Endo_GN_Idle", "GN_Grandpa_Anim_GN_Endo_GN_Walk",
          "GN_Grandpa_Anim_GN_Endo_GN_Charge", "GN_Grandpa_Anim_GN_Endo_GN_Grab",
          "GN_Grandpa", "GN_Cloth"):
    p = os.path.join(CONTENT, n + ".uasset")
    r["disk"][n] = os.path.getsize(p) if os.path.isfile(p) else "ABSENT"
r["disk_junk"] = sorted(f for f in os.listdir(CONTENT) if f.startswith("GN_Grandpa_Build"))
res["fresh"] = r

out("mesh_skel            = %s" % mesh_skel)
out("mesh_valid           = %s" % r["mesh_valid"])
out("skel_refpose         = %s" % json.dumps(r["skel_refpose"], default=str))
out("mesh_cloth           = %s" % json.dumps(r["mesh_cloth"], default=str))
out("cloak_skel           = %s" % r["cloak_skel"])
for k, v in r["anims"].items():
    out("anim %-40s exists=%s skel=%s frame0=%s" % (k, v["exists"], v["skel"], v["frame0"]))
out("junk_registry        = %s" % json.dumps(r["junk_registry"]))
out("disk                 = %s" % json.dumps(r["disk"]))
out("disk_junk            = %s" % json.dumps(r["disk_junk"]))

rp = r["skel_refpose"]
gates = {
    "fresh_mesh_resolves_to_shipped_skeleton": mesh_skel == SKELPTR,
    "fresh_skeleton_defect_gone_no_bad_scales": isinstance(rp, dict) and rp["bad"] == [],
    "fresh_skeleton_composed_118": isinstance(rp, dict) and abs(rp["composed"] - 118.1245) < 0.05,
    "fresh_mesh_kept_one_clothing_entry": isinstance(r["mesh_cloth"], list) and len(r["mesh_cloth"]) == 1,
    "fresh_cloak_on_shipped_skeleton": r["cloak_skel"] == SKELPTR,
    "fresh_four_anims_at_shipped_paths": all(v["exists"] for v in r["anims"].values()),
    "fresh_anims_on_shipped_skeleton": all(v["skel"] == SKELPTR for v in r["anims"].values()),
    "fresh_anims_frame0_scale_one": all(isinstance(v["frame0"], float) and abs(v["frame0"] - 1.0) <= 0.01
                                        for v in r["anims"].values()),
    "junk_gone_registry": not any(r["junk_registry"].values()),
    "junk_gone_disk": r["disk_junk"] == [],
    "mesh_file_still_present": r["disk"]["GN_Grandpa_v43"] != "ABSENT",
}
res["gates"] = gates
for k, v in gates.items():
    out("GATE %s = %s" % (k, v))
res["verdict"] = "FRESH_OK" if all(gates.values()) else "FRESH_FAIL: " + str([k for k, v in gates.items() if not v])
out("VERDICT = %s" % res["verdict"])
out("errors=%s" % res["errors"])
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("PROBE16_DONE -> %s" % OUT)
