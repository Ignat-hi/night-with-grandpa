"""
Probe the real API before using it, then re-point the level meshes.

THE FAILURE THAT PROMPTED THIS
The first attempt assumed StaticMeshEditorSubsystem.set_material existed. The
subsystem is present in 5.8.3 but does NOT expose that method:
    AttributeError: 'StaticMeshEditorSubsystem' object has no attribute 'set_material'
All 49 pairs resolved (0 missing meshes, 0 missing materials) and nothing was
written, so the mapping table is sound - only the setter was wrong.

That is the third time this session a tool has been assumed rather than probed
(get_current_level_name's world argument, load_level under -ExecutePythonScript,
and now this). So this script PROBES first, prints what it found, and only then
acts - and it tries the two plausible routes rather than betting the whole fix on
one.

ROUTE A  StaticMeshEditorSubsystem.<method that actually exists>
ROUTE B  write the mesh's own `static_materials` array, building the
         unreal.StaticMaterial structs in Python

Both are read back through a fresh get_editor_property call. A write that is not
re-read is the failure mode this file exists to avoid.

NOTHING IS LOADED AS A LEVEL. No .umap is opened or written.
"""

import json
import sys

import unreal

OUT = r"E:\GNight\_staging\meshmat_report.json"

PAIRS = [
    ("/Game/Art/Home/SM_Home_Walls",       "/Game/Art/LevelMats/M_Home_Walls"),
    ("/Game/Art/Home/SM_Home_Floor",       "/Game/Art/LevelMats/M_Home_Floor"),
    ("/Game/Art/Home/SM_Home_FloorWet",    "/Game/Art/LevelMats/M_Home_Floor_Wet"),
    ("/Game/Art/Home/SM_Home_Ceiling",     "/Game/Art/LevelMats/M_Home_Ceiling"),
    ("/Game/Art/Home/SM_Home_Roof",        "/Game/Art/LevelMats/M_Home_Roof"),
    ("/Game/Art/Home/SM_Home_Ground",      "/Game/Art/LevelMats/M_Home_Courtyard_Gravel"),
    ("/Game/Art/Home/SM_Home_Courtyard",   "/Game/Art/LevelMats/M_Home_Courtyard"),
    ("/Game/Art/Home/SM_Home_Well",        "/Game/Art/LevelMats/M_Home_Well"),
    ("/Game/Art/Home/SM_Home_WindowFrame", "/Game/Art/LevelMats/MI_Home_Window_Painted"),
    ("/Game/Art/Home/SM_Home_Door",        "/Game/Art/LevelMats/MI_Home_Door_Painted"),
    ("/Game/Art/Home/SM_Home_DoorInt",     "/Game/Art/LevelMats/MI_Home_DoorInt_Painted"),
    ("/Game/Art/Home/SM_Home_Glass",       "/Game/Art/LevelMats/M_Home_Glass_Dawn"),
    ("/Game/Art/Home/SM_Home_Curtain",     "/Game/Art/LevelMats/M_Home_Curtain_Fabric"),
    ("/Game/Art/Home/SM_Home_Radiator",    "/Game/Art/LevelMats/M_Home_Metal_Painted"),
    ("/Game/Art/Home/SM_Home_Samovar",     "/Game/Art/LevelMats/M_Home_Metal_Brass"),
    ("/Game/Art/Home/SM_Home_Bed",         "/Game/Art/LevelMats/MI_Home_Bed_Metal"),
    ("/Game/Art/Home/SM_Home_Chest",       "/Game/Art/LevelMats/MI_Home_Chest_Painted"),
    ("/Game/Art/Home/SM_Home_Stove",       "/Game/Art/LevelMats/MI_Home_Stove_Sooted"),
    ("/Game/Art/Home/SM_Home_Table",       "/Game/Art/LevelMats/MI_Home_Table_Wood"),

    ("/Game/Art/Tower/SM_Tower_ShaftShell",    "/Game/Art/LevelMats/M_Tower_Concrete"),
    ("/Game/Art/Tower/SM_Tower_ShaftShell_V2", "/Game/Art/LevelMats/M_Tower_Concrete"),
    ("/Game/Art/Tower/SM_Tower_Ground",        "/Game/Art/LevelMats/M_Tower_Concrete"),
    ("/Game/Art/Tower/SM_Tower_Plinth",        "/Game/Art/LevelMats/M_Tower_Concrete"),
    ("/Game/Art/Tower/SM_TowerShaft",          "/Game/Art/LevelMats/M_Tower_Concrete"),
    ("/Game/Art/Tower/SM_TowerPumpHall",       "/Game/Art/LevelMats/M_Tower_Concrete"),
    ("/Game/Art/Tower/SM_TowerDecks",          "/Game/Art/LevelMats/M_Tower_Concrete"),
    ("/Game/Art/Tower/SM_TowerRoofDeck",       "/Game/Art/LevelMats/M_Tower_Concrete"),

    ("/Game/Art/Tower/SM_Tower_AntennaMast",     "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_Tower_CableDrum",       "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_Tower_CableTray",       "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_Tower_ConduitRun",      "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_Tower_Gauge",           "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_Tower_Insulator",       "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_Tower_ServicesBracket", "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_Tower_Tank",            "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_Tower_ValveWheel",      "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_Tower_SignPlate",       "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_Tower_VentCap",         "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_Tower_VentLouvre",      "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_Tower_Winch",           "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_TowerFinial",           "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_TowerLadder",           "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_TowerBridge",           "/Game/Art/LevelMats/M_Tower_Metal"),
    ("/Game/Art/Tower/SM_TowerServiceSlot",      "/Game/Art/LevelMats/M_Tower_Metal"),

    ("/Game/Art/Tower/SM_TowerLampRoom_Glass", "/Game/Art/LevelMats/M_Tower_Glass_Grime"),
    ("/Game/Art/Tower/SM_TowerWindow_Glass",   "/Game/Art/LevelMats/M_Tower_Glass_Grime"),
    ("/Game/Art/Tower/SM_TowerWindow",         "/Game/Art/LevelMats/M_Tower_WindowGlow"),

    ("/Game/Art/Factory/SM_FactoryFloor_v2", "/Game/Art/AC_Concrete002/M_Concrete002_Ground"),
    ("/Game/Art/Factory/SM_FactoryFloor",    "/Game/Art/AC_Concrete002/M_Concrete002_Ground"),
]


def say(m):
    unreal.log("[MESHMAT2] " + str(m))


say("begin")
report = {"probe": {}, "pairs": [], "applied": 0, "failed": []}

# ---------- PROBE: what does the subsystem actually expose? ----------
try:
    smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    methods = sorted(m for m in dir(smes) if not m.startswith("_"))
    report["probe"]["subsystem_methods"] = methods
    say("StaticMeshEditorSubsystem exposes %d members:" % len(methods))
    say("  " + ", ".join(methods))
except Exception as exc:
    smes = None
    say("subsystem probe failed: %s" % exc)

# Does the struct type exist, and what fields does it take?
try:
    sm = unreal.StaticMaterial()
    fields = sorted(f for f in dir(sm) if not f.startswith("_"))
    report["probe"]["static_material_members"] = fields
    say("unreal.StaticMaterial members: %s" % ", ".join(fields))
except Exception as exc:
    report["probe"]["static_material_error"] = str(exc)
    say("unreal.StaticMaterial probe failed: %s" % exc)

# ---------- pick a setter that actually exists ----------
setter_name = None
for cand in ("set_material", "set_material_at_slot", "set_materials",
             "set_static_material", "set_material_slot"):
    if smes is not None and hasattr(smes, cand):
        setter_name = cand
        break
report["probe"]["chosen_setter"] = setter_name
say("chosen subsystem setter: %s" % setter_name)


def read_slots(mesh):
    try:
        return [str(m) for m in mesh.get_editor_property("static_materials")]
    except Exception as exc:
        return ["<unreadable: %s>" % exc]


def apply_route_a(mesh, mat):
    if not setter_name:
        raise RuntimeError("no subsystem setter available")
    return getattr(smes, setter_name)(mesh, mat, 0)


def apply_route_b(mesh, mat):
    slots = mesh.get_editor_property("static_materials")
    if not slots:
        # No array yet - build one, so a mesh with zero authored slots can still
        # take a material instead of silently staying grey.
        slots = [unreal.StaticMaterial()]
    sm = slots[0]
    sm.set_editor_property("material_interface", mat)
    slots[0] = sm
    mesh.set_editor_property("static_materials", slots)
    return True


for mpath, matpath in PAIRS:
    mesh = unreal.load_asset(mpath)
    mat = unreal.load_asset(matpath)
    rec = {"mesh": mpath, "material": matpath}
    if mesh is None or mat is None:
        rec["result"] = "MISSING"
        report["failed"].append(rec)
        say("FAIL  %-46s asset missing" % mpath)
        continue

    name = mesh.get_name()
    rec["before"] = read_slots(mesh)
    rec["slots"] = len(mesh.get_editor_property("static_materials") or [])

    done = False
    errors = []
    for label, fn in (("A", apply_route_a), ("B", apply_route_b)):
        try:
            fn(mesh, mat)
            mesh.modify()
            done = True
            rec["route"] = label
            break
        except Exception as exc:
            errors.append("%s: %s: %s" % (label, type(exc).__name__, exc))

    if not done:
        rec["result"] = "NO ROUTE WORKED"
        rec["errors"] = errors
        report["failed"].append(rec)
        say("FAIL  %-30s %s" % (name, " | ".join(errors)[:150]))
        report["pairs"].append(rec)
        continue

    # READBACK through a fresh property read.
    after = read_slots(mesh)
    rec["after"] = after
    mat_name = mat.get_name()
    if any(mat_name in a for a in after):
        rec["result"] = "APPLIED"
        report["applied"] += 1
        say("OK    %-30s route %s  slots=%s  -> %s" % (name, rec["route"], rec["slots"], mat_name))
    else:
        rec["result"] = "SET BUT NOT VISIBLE ON READBACK"
        report["failed"].append(rec)
        say("FAIL  %-30s set %s but readback %s" % (name, mat_name, after))
    report["pairs"].append(rec)

try:
    meshes = [m for m in (unreal.load_asset(p) for p, _ in PAIRS) if m is not None]
    saved = unreal.EditorAssetLibrary.save_loaded_assets(meshes, only_if_is_dirty=True)
    report["saved"] = str(saved)
    say("save_loaded_assets -> %s" % saved)
except Exception as exc:
    report["save_error"] = str(exc)
    say("save failed: %s" % exc)

with open(OUT, "w") as fh:
    json.dump(report, fh, indent=1, sort_keys=True)
say("SUMMARY pairs=%d applied=%d failed=%d" % (len(PAIRS), report["applied"], len(report["failed"])))
say("DONE")
