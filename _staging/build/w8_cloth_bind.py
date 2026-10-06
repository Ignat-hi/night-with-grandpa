"""W8 JOB 2 -- THE BIND. Called between the two MCP captures.

    BindClothAssetToSection(ClothAssetPath, SkeletalMeshPath, MeshLodIndex,
                            SectionIndex, ClothLodIndex, Failures)

The Python-visible signature is FIVE arguments. The sixth, `FString& Failures`, is an out
parameter and the bridge drops it: the first attempt passed six and the editor answered
"bind_cloth_asset_to_section() takes at most 5 arguments (6 given)". That is not a defect -- an
out param is a C++ convenience and the receipt it would have carried is the same information the
returned FGNClothAuthorResult already carries in its `failures` field.

SECTION 2 is measured, not chosen: w8_cloth_probe.py found GN_Grandpa has exactly three material
slots and exactly one of them holds GN_Cloth, at slot 2, which the C++ section census
independently reports as the smallest section ([2 mat=2 tris=4868 verts=2430] against
[0 mat=0 tris=463536 verts=360497]).

AFTER the bind the actor is destroyed and respawned. A USkeletalMeshComponent caches render
proxies, so an in-place mesh change can leave the viewport showing the pre-bind garment. A
respawn is what a fresh load of the saved asset does, so it is the honest thing to photograph.

Writes _staging/w8_cloth_bind.json
"""
import hashlib
import json
import os

import unreal

HERE = r"E:\GNight"
OUT = os.path.join(HERE, "_staging", "w8_cloth_bind.json")
MESH = "/Game/GN_Character/GN_Grandpa"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"
BP = os.path.join(HERE, "Content", "GN_Character", "BP_Threat.uasset")
MESH_FILE = os.path.join(HERE, "Content", "GN_Character", "GN_Grandpa.uasset")

MESH_LOD = 0
SECTION = 2
CLOTH_LOD = 0
SPOT = (-12000.0, -12000.0, 400.0)


def log(m):
    print("[W8BD] %s" % m)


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
        except Exception:  # noqa: BLE001
            continue
    raise RuntimeError("none of %s could be read from %r" % (list(names), obj))


def as_result(value):
    """Normalise what the bridge hands back to a struct with get_editor_property.

    BindClothAssetToSection declares a sixth parameter, `FString& Failures`, as an OUT parameter
    (AutoCreateRefTerm). The Python bridge drops out parameters, so the call takes FIVE
    arguments -- "takes at most 5 arguments (6 given)" -- and what comes back is a TUPLE rather
    than the struct every other function here returns. Feeding that tuple straight to summarise()
    raised "'tuple' object has no attribute 'get_editor_property'", and it raised AFTER the C++
    had already run, which is why the run looked like it had done nothing while the census showed
    clothing_assets_in_array had gone 0 -> 1. The failure reason is in that tuple and this is the
    function that reads it out.
    """
    if hasattr(value, "get_editor_property"):
        return value
    if isinstance(value, (tuple, list)):
        for item in value:
            if hasattr(item, "get_editor_property"):
                return item
    raise RuntimeError(
        "bind returned %r, which is neither a struct nor a tuple holding one" % (value,))


def summarise(value):
    result = as_result(value)
    out = []
    for s in result.get_editor_property("stages"):
        nums = {}
        n = s.get_editor_property("numbers")
        try:
            for k in n.keys():
                nums[str(k)] = float(n[k])
        except Exception as exc:  # noqa: BLE001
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


def main():
    rec = {
        "mesh": MESH, "cloth": CLOTH,
        "mesh_lod": MESH_LOD, "section": SECTION, "cloth_lod": CLOTH_LOD,
        "section_chosen_by": ("w8_cloth_probe.py: 1 of 3 material slots holds GN_Cloth, slot 2"),
        "bp_threat_sha_before": sha256(BP),
        "mesh_sha_before": sha256(MESH_FILE),
        "mesh_bytes_before": os.path.getsize(MESH_FILE),
    }
    lib = unreal.GNClothAuthorLibrary

    rec["census_before"] = {}
    for s in range(3):
        c = summarise(lib.census_cloth_binding(MESH, 0, s))
        rec["census_before"]["lod0_sec%d" % s] = c
        log("BEFORE lod0_sec%d  %s" % (s, binding_line(c)[0]))

    # ---- the bind --------------------------------------------------------------------------
    try:
        res = lib.bind_cloth_asset_to_section(
            CLOTH, MESH, MESH_LOD, SECTION, CLOTH_LOD)
        rec["bind"] = summarise(res)
        for st in rec["bind"]["stages"]:
            log("BIND %-16s %-4s %s" % (st["stage"], "ok" if st["passed"] else "FAIL",
                                         st["numbers"]))
        log("BIND failures: %r" % rec["bind"]["failures"][:500])
        rec["bound"] = bool(rec["bind"]["b_passed"])
    except Exception as exc:  # noqa: BLE001
        rec["bind"] = {"raised": str(exc)}
        rec["bound"] = False
        log("THE BIND RAISED: %s" % exc)

    # ---- after census, per section, with the ENGINE's own numbers ---------------------------
    rec["census_after"] = {}
    for s in range(3):
        c = summarise(lib.census_cloth_binding(MESH, 0, s))
        rec["census_after"]["lod0_sec%d" % s] = c
        note, nums = binding_line(c)
        log("AFTER  lod0_sec%d  %s  %s" % (s, note, nums))

    # ---- respawn so the render shows a fresh load of the saved asset ----------------------
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_class().get_name() == "SkeletalMeshActor":
            unreal.EditorLevelLibrary.destroy_actor(a)
    asset = unreal.load_asset(MESH)
    sma = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.SkeletalMeshActor,
        unreal.Vector(SPOT[0], SPOT[1], SPOT[2]),
        unreal.Rotator(0.0, 0.0, 0.0))
    sma.skeletal_mesh_component.set_skeletal_mesh(asset)
    sma.set_actor_transform(unreal.Transform(
        unreal.Vector(SPOT[0], SPOT[1], SPOT[2]),
        unreal.Rotator(0.0, 0.0, 0.0),
        unreal.Vector(1.0, 1.0, 1.0)), False, True)
    t = sma.get_actor_transform().translation
    rec["respawned_at"] = [float(t.x), float(t.y), float(t.z)]
    log("respawned the character at (%.1f, %.1f, %.1f)" % (t.x, t.y, t.z))

    rec["bp_threat_sha_after"] = sha256(BP)
    rec["mesh_sha_after"] = sha256(MESH_FILE)
    rec["mesh_bytes_after"] = os.path.getsize(MESH_FILE)
    rec["bp_threat_unchanged"] = rec["bp_threat_sha_before"] == rec["bp_threat_sha_after"]
    log("BP_Threat unchanged: %s" % rec["bp_threat_unchanged"])
    log("GN_Grandpa %d -> %d B" % (rec["mesh_bytes_before"], rec["mesh_bytes_after"]))

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=2)
    log("wrote %s" % OUT)


main()
