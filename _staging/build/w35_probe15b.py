"""probe15b: FRESH PROCESS read of the mesh saved by probe15a.

The claim under test: a mesh whose on-disk skeleton reference points at a path resolves to the
asset now occupying that path, even though a DIFFERENT object (new GUID) was placed there after
the referenced one was deleted, and even though the mesh itself was never saved again.

Reads only. Prints the mesh's skeleton, the anims' skeleton, and the resolved skeleton's ref pose.
"""
import io
import json
import os
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_probe15b.json"
FOLDER = "/Game/TempW35q"
A = FOLDER + "/A_live"
AS = A + "_Skeleton"
SUF = ("Idle", "Walk", "Charge", "Grab")
ANIMS = [FOLDER + "/BnewGN_Endo_GN_" + s for s in SUF]
DISK = r"E:\GNight\Content\TempW35q"

res = {"errors": []}


def out(m):
    unreal.log("[W48] " + str(m))
    print("[W48] " + str(m), flush=True)


def ptr(o):
    try:
        return str(o.get_path_name()) if o is not None else None
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("ptr: " + type(exc).__name__)
        return None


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
        bad = []
        for bn in names:
            sv = p.get_ref_bone_pose(bn).scale3d
            if max(abs(sv.x - 1.0), abs(sv.y - 1.0), abs(sv.z - 1.0)) > 1e-3:
                bad.append([bn, [round(sv.x, 6), round(sv.y, 6), round(sv.z, 6)]])
        return {"n": len(names), "bad": bad}
    except Exception as exc:  # noqa: BLE001
        return "EXC " + type(exc).__name__


out("--- file evidence (what is actually on disk)")
for n in ["A_live", "A_live_Skeleton", "Bnew", "Bnew_Skeleton"]:
    p = os.path.join(DISK, n + ".uasset")
    if os.path.isfile(p):
        with open(p, "rb") as fh:
            raw = fh.read()
        res.setdefault("disk", {})[n] = {
            "bytes": len(raw),
            "mentions_A_live_Skeleton": raw.count(b"A_live_Skeleton"),
            "mentions_Bnew_Skeleton": raw.count(b"Bnew_Skeleton"),
        }
    else:
        res.setdefault("disk", {})[n] = "ABSENT"
for k, v in res["disk"].items():
    out("   %s = %s" % (k, json.dumps(v)))

out("--- the claim under test")
res["asset_exists_mesh"] = bool(unreal.EditorAssetLibrary.does_asset_exist(A))
res["asset_exists_skel"] = bool(unreal.EditorAssetLibrary.does_asset_exist(AS))
res["fresh_mesh_skel"] = skel_of(A)
res["fresh_mesh_skel_object_valid"] = None
m = unreal.load_asset(A)
if m is not None:
    try:
        s = m.get_editor_property("skeleton")
        res["fresh_mesh_skel_object_valid"] = bool(unreal.SystemLibrary.is_valid(s)) if s is not None else False
    except Exception as exc:  # noqa: BLE001
        res["fresh_mesh_skel_object_valid"] = "EXC " + type(exc).__name__
res["fresh_skel_refpose"] = refpose(AS)
res["fresh_anims"] = {a.rsplit("/", 1)[-1]: skel_of(a) for a in ANIMS}

out("   fresh mesh.skeleton            = %s" % res["fresh_mesh_skel"])
out("   fresh mesh.skeleton valid      = %s" % res["fresh_mesh_skel_object_valid"])
out("   fresh resolved skel ref pose   = %s" % json.dumps(res["fresh_skel_refpose"], default=str))
out("   fresh anim skeleton ptrs       = %s" % json.dumps(res["fresh_anims"], default=str))

res["VERDICT"] = (
    "RESOLVES_BY_PATH" if res["fresh_mesh_skel"] == AS + ".A_live_Skeleton"
    else "DOES_NOT_RESOLVE")
out("VERDICT = %s" % res["VERDICT"])
out("errors=%s" % res["errors"])
out("PROBE15B_DONE -> %s" % OUT)
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
