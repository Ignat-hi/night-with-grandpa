r"""w37_census.py -- READ-ONLY. Which mesh carries the cloak binding, and what are the
ref-pose scales of the legacy mesh vs the M4-fixed v43 mesh?

WHY. _staging/build/cloth_author_receipt.json says the cloak's skin weights were transferred
from "/Game/GN_Character/GN_Grandpa.GN_Grandpa" and w8_cloth_bind.py:31 binds to
"/Game/GN_Character/GN_Grandpa" -- the LEGACY mesh -- while GNThreat.cpp:1131 hard-codes
GN_Grandpa_v43 as the runtime mesh. M4 fixed v43's inline RefSkeleton and P-A fixed
GN_Grandpa_Skeleton; the legacy mesh was never touched. If the cloak's weights/bind bake came
from a mesh whose root bone still carries scale 100, Chaos strips refbone scale to 1
(ChaosClothingSimulationCloth.cpp:1005-1006) and the pin seats are off by that factor -- the
same class of defect, now baked into the CLOTH ASSET instead of the mesh.

This script writes nothing. Every value is printed and written to a JSON receipt.
"""
import hashlib
import io
import json
import os
import sys
import traceback

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = r"E:/GNight"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"
MESHES = [
    ("legacy", "/Game/GN_Character/GN_Grandpa",
     ROOT + "/Content/GN_Character/GN_Grandpa.uasset"),
    ("v43", "/Game/GN_Character/GN_Grandpa_v43",
     ROOT + "/Content/GN_Character/GN_Grandpa_v43.uasset"),
]
CLOTH_FILE = ROOT + "/Content/GN_Character/CA_GN_Cloak.uasset"
OUT = ROOT + "/_staging/w37_census.json"


def log(m=""):
    print("[W37] %s" % m, flush=True)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def prop(obj, *names):
    for n in names:
        try:
            return obj.get_editor_property(n)
        except Exception:
            continue
    raise RuntimeError("none of %s readable from %r" % (list(names), obj))


def as_result(value):
    if hasattr(value, "get_editor_property"):
        return value
    if isinstance(value, (tuple, list)):
        for item in value:
            if hasattr(item, "get_editor_property"):
                return item
    raise RuntimeError("not a struct nor a tuple holding one: %r" % (value,))


def summarise(value):
    result = as_result(value)
    out = []
    for s in result.get_editor_property("stages"):
        nums = {}
        n = s.get_editor_property("numbers")
        try:
            for k in n.keys():
                nums[str(k)] = float(n[k])
        except Exception as exc:
            nums["_unreadable"] = str(exc)
        out.append({"stage": str(prop(s, "stage", "Stage")),
                    "passed": bool(prop(s, "passed", "b_passed", "bPassed")),
                    "numbers": nums,
                    "notes": str(prop(s, "notes", "Notes"))})
    return {"b_passed": bool(prop(result, "passed", "b_passed", "bPassed")),
            "asset_path": str(prop(result, "asset_path", "assetPath")),
            "failures": str(prop(result, "failures", "Failures")),
            "stages": out}


def binding_line(c):
    for st in c["stages"]:
        if st["stage"] == "binding":
            return st["notes"], st["numbers"]
    return "?", {}


def refpose_report(mesh_path):
    """The mesh's LINKED skeleton asset and its ref pose. Python cannot read the mesh's OWN
    inline RefSkeleton (established: no property of any name), so this is the skeleton side
    only -- reported with that limitation stated rather than hidden."""
    rep = {"mesh": mesh_path}
    mesh = unreal.load_asset(mesh_path)
    if mesh is None:
        rep["load"] = "FAILED"
        return rep
    rep["class"] = mesh.get_class().get_name()
    skel = None
    for name in ("skeleton",):
        try:
            skel = mesh.get_editor_property(name)
            break
        except Exception as exc:
            rep["skeleton_read_error"] = "%s: %s" % (name, exc)
    if skel is None:
        rep["skeleton"] = "<unreadable>"
        return rep
    rep["skeleton"] = skel.get_path_name()
    pose = None
    for getter in ("get_reference_pose",):
        try:
            pose = getattr(skel, getter)()
            break
        except Exception as exc:
            rep["refpose_read_error"] = "%s: %s" % (getter, exc)
    if pose is None:
        rep["refpose"] = "<unreadable>"
        return rep
    rep["refpose_n"] = len(pose)
    rows = []
    for i, x in enumerate(pose):
        try:
            t = x.translation
            s = x.scale3d
            rows.append({"i": i, "t": [round(float(t.x), 6), round(float(t.y), 6),
                                       round(float(t.z), 6)],
                         "s": [round(float(s.x), 6), round(float(s.y), 6),
                               round(float(s.z), 6)]})
        except Exception as exc:
            rows.append({"i": i, "err": str(exc)})
    rep["refpose"] = rows
    try:
        bad = [r for r in rows if "s" in r and max(abs(v - 1.0) for v in r["s"]) > 1e-4]
        rep["bones_with_scale_not_one"] = len(bad)
        rep["max_abs_scale_minus_one"] = max(
            [max(abs(v - 1.0) for v in r["s"]) for r in rows if "s" in r] or [0.0])
        rep["bad_scale_rows"] = [[r["i"], r["s"]] for r in bad[:6]]
    except Exception as exc:
        rep["scale_scan_error"] = str(exc)
    return rep


def main():
    log("editor world = %s" % unreal.EditorLevelLibrary.get_editor_world().get_name())
    lib = unreal.GNClothAuthorLibrary
    rec = {"cloth": CLOTH,
           "cloth_sha": sha256(CLOTH_FILE),
           "cloth_bytes": os.path.getsize(CLOTH_FILE)}

    log("")
    log("=== cloth asset census ===")
    try:
        ca = summarise(lib.census_cloth_asset(CLOTH))
        rec["census_cloth_asset"] = ca
        for st in ca["stages"]:
            log("  CA_GN_Cloak %-14s %-4s %s | %s" % (
                st["stage"], "ok" if st["passed"] else "FAIL", st["numbers"],
                st["notes"][:160]))
        log("  b_passed=%s failures=%r" % (ca["b_passed"], ca["failures"][:300]))
    except Exception:
        rec["census_cloth_asset"] = {"raised": traceback.format_exc()}
        log("  RAISED:")
        log(traceback.format_exc())

    for tag, mesh_path, mesh_file in MESHES:
        log("")
        log("=== %s : %s ===" % (tag, mesh_path))
        rec[tag] = {"mesh_path": mesh_path,
                    "mesh_sha": sha256(mesh_file),
                    "mesh_bytes": os.path.getsize(mesh_file)}
        try:
            rec[tag]["refpose"] = refpose_report(mesh_path)
            rp = rec[tag]["refpose"]
            log("  class=%s skeleton=%s" % (rp.get("class"), rp.get("skeleton")))
            log("  refpose_n=%s bones_with_scale_not_one=%s max_abs_scale_minus_one=%s" % (
                rp.get("refpose_n"), rp.get("bones_with_scale_not_one"),
                rp.get("max_abs_scale_minus_one")))
            if rp.get("bad_scale_rows"):
                log("  bad_scale_rows=%s" % rp["bad_scale_rows"])
            for r in (rp.get("refpose") or [])[:8]:
                log("    bone %-3s t=%s s=%s" % (r.get("i"), r.get("t"), r.get("s")))
        except Exception:
            rec[tag]["refpose"] = {"raised": traceback.format_exc()}
            log("  refpose RAISED:")
            log(traceback.format_exc())

        rec[tag]["binding"] = {}
        for s in range(3):
            try:
                c = summarise(lib.census_cloth_binding(mesh_path, 0, s))
                rec[tag]["binding"]["lod0_sec%d" % s] = c
                note, nums = binding_line(c)
                log("  bind lod0_sec%d %-4s %s | %s" % (
                    s, "ok" if c["b_passed"] else "FAIL", nums, note[:180]))
            except Exception:
                rec[tag]["binding"]["lod0_sec%d" % s] = {"raised": traceback.format_exc()}
                log("  bind lod0_sec%d RAISED:" % s)
                log(traceback.format_exc())

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=1)
    log("")
    log("wrote %s (%d B)" % (OUT, os.path.getsize(OUT)))


if __name__ == "__main__":
    main()
