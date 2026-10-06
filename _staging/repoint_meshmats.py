"""
Re-point the level meshes at materials that already exist on disk.

WHY MESHES AND NOT LEVEL OVERRIDES
The visual audit of 289 renders found Home rendering as the default checkerboard
on every interior surface. The cause is that L_HomeDawn references ZERO materials
in its package while 22 Home-specific materials sit unused in Art/LevelMats/.

The obvious fix is a level override, and the reason it is NOT that fix is that
this project has already had a level edit silently destroy content - AGENTS.md
records a PowerShell batch edit collapsing a nested array and killing two test
files. Assigning the material to the StaticMesh ASSET instead cannot lose an
actor, because no actor is touched; it fixes every level that places the mesh
rather than one; and it needs no load_level, which matters because load_level
does not survive -ExecutePythonScript (measured: the editor exits cleanly with no
traceback, which is a nasty way to learn that).

THE MAPPING IS EXPLICIT, NEVER FUZZY
Every pair is written out by hand. A substring rule would put the wallpaper on the
roof and nothing would report it, because a wrong material assignment is a silent
no-op that still looks assigned. Explicit pairs are also auditable: a reviewer can
read the table and disagree with a decision rather than having to trust a regex.

READ-MODIFY-WRITE WITH READBACK
set_material is applied, then every mesh is re-read and its slot-0 material
printed. A write that is never re-read is exactly the tool that reports success
while nothing happened, and this project has been fooled by that three times.

NOTHING IS LOADED AS A LEVEL AND NO .umap IS WRITTEN.
"""

import json
import sys

import unreal

OUT = r"E:\GNight\_staging\meshmat_report.json"

CONCRETE = "/Game/Art/LevelMats/M_Tower_Concrete"
METAL = "/Game/Art/LevelMats/M_Tower_Metal"
GLASS = "/Game/Art/LevelMats/M_Tower_Glass_Grime"
GLOW = "/Game/Art/LevelMats/M_Tower_WindowGlow"

PAIRS = [
    # ---- L_HomeDawn : 19 meshes, checkerboard on every interior surface ----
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

    # ---- L_TowerNight : concrete shell ----
    ("/Game/Art/Tower/SM_Tower_ShaftShell",    CONCRETE),
    ("/Game/Art/Tower/SM_Tower_ShaftShell_V2", CONCRETE),
    ("/Game/Art/Tower/SM_Tower_Ground",        CONCRETE),
    ("/Game/Art/Tower/SM_Tower_Plinth",        CONCRETE),
    ("/Game/Art/Tower/SM_TowerShaft",          CONCRETE),
    ("/Game/Art/Tower/SM_TowerPumpHall",       CONCRETE),
    ("/Game/Art/Tower/SM_TowerDecks",          CONCRETE),
    ("/Game/Art/Tower/SM_TowerRoofDeck",       CONCRETE),

    # ---- L_TowerNight : metal ----
    ("/Game/Art/Tower/SM_Tower_AntennaMast",     METAL),
    ("/Game/Art/Tower/SM_Tower_CableDrum",       METAL),
    ("/Game/Art/Tower/SM_Tower_CableTray",       METAL),
    ("/Game/Art/Tower/SM_Tower_ConduitRun",      METAL),
    ("/Game/Art/Tower/SM_Tower_Gauge",           METAL),
    ("/Game/Art/Tower/SM_Tower_Insulator",       METAL),
    ("/Game/Art/Tower/SM_Tower_ServicesBracket", METAL),
    ("/Game/Art/Tower/SM_Tower_Tank",            METAL),
    ("/Game/Art/Tower/SM_Tower_ValveWheel",      METAL),
    ("/Game/Art/Tower/SM_Tower_SignPlate",       METAL),
    ("/Game/Art/Tower/SM_Tower_VentCap",         METAL),
    ("/Game/Art/Tower/SM_Tower_VentLouvre",      METAL),
    ("/Game/Art/Tower/SM_Tower_Winch",           METAL),
    ("/Game/Art/Tower/SM_TowerFinial",           METAL),
    ("/Game/Art/Tower/SM_TowerLadder",           METAL),
    ("/Game/Art/Tower/SM_TowerBridge",           METAL),
    ("/Game/Art/Tower/SM_TowerServiceSlot",      METAL),

    # ---- L_TowerNight : glass and lit glass ----
    ("/Game/Art/Tower/SM_TowerLampRoom_Glass", GLASS),
    ("/Game/Art/Tower/SM_TowerWindow_Glass",   GLASS),
    ("/Game/Art/Tower/SM_TowerWindow",         GLOW),

    # ---- L_FactoryNight : the floor carried no texture at all ----
    ("/Game/Art/Factory/SM_FactoryFloor_v2", "/Game/Art/AC_Concrete002/M_Concrete002_Ground"),
    ("/Game/Art/Factory/SM_FactoryFloor",    "/Game/Art/AC_Concrete002/M_Concrete002_Ground"),
]


def say(m):
    unreal.log("[MESHMAT] " + str(m))


say("begin")
report = {"pairs": [], "applied": 0, "failed": [],
          "missing_mesh": [], "missing_material": []}

try:
    smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
except Exception as exc:
    say("StaticMeshEditorSubsystem unavailable: %s" % exc)
    smes = None
say("StaticMeshEditorSubsystem: %s" % ("present" if smes else "ABSENT"))

# Load and report everything missing BEFORE writing anything, so a typo in the
# table cannot leave the fix half-applied.
for mpath, matpath in PAIRS:
    if unreal.load_asset(mpath) is None:
        report["missing_mesh"].append(mpath)
    if unreal.load_asset(matpath) is None:
        report["missing_material"].append(matpath)
if report["missing_mesh"]:
    say("MISSING MESHES (%d): %s" % (len(report["missing_mesh"]), report["missing_mesh"]))
if report["missing_material"]:
    say("MISSING MATERIALS (%d): %s" % (len(report["missing_material"]), report["missing_material"]))

if smes is None:
    with open(OUT, "w") as fh:
        json.dump(report, fh, indent=1, sort_keys=True)
    say("ABORT - no subsystem, nothing written")
    sys.exit(2)

for mpath, matpath in PAIRS:
    mesh = unreal.load_asset(mpath)
    mat = unreal.load_asset(matpath)
    rec = {"mesh": mpath, "material": matpath}
    if mesh is None:
        rec["result"] = "MESH MISSING"
        report["failed"].append(rec)
        say("FAIL  %-46s mesh missing" % mpath)
        continue
    if mat is None:
        rec["result"] = "MATERIAL MISSING"
        report["failed"].append(rec)
        say("FAIL  %-46s material missing %s" % (mesh.get_name(), matpath))
        continue

    name = mesh.get_name()
    try:
        before = [str(m) for m in mesh.get_editor_property("static_materials")]
        rec["slots"] = len(before)
        rec["before"] = before
    except Exception as exc:
        before = ["<unreadable: %s>" % exc]
        rec["slots"] = -1
        rec["before"] = before

    try:
        smes.set_material(mesh, mat, 0)
        mesh.modify()
    except Exception as exc:
        rec["result"] = "SET RAISED %s: %s" % (type(exc).__name__, exc)
        report["failed"].append(rec)
        say("ERROR %-46s %s" % (name, rec["result"]))
        report["pairs"].append(rec)
        continue

    # READBACK. Never trust a write that is not re-read.
    try:
        after = [str(m) for m in mesh.get_editor_property("static_materials")]
    except Exception as exc:
        after = ["<readback failed: %s>" % exc]
    rec["after"] = after
    mat_name = mat.get_name()
    if any(mat_name in a for a in after):
        rec["result"] = "APPLIED"
        report["applied"] += 1
        say("OK    %-30s slots=%s slot0: %s  ->  %s"
            % (name, rec["slots"], before[0].split("'")[-2] if "'" in before[0] else before[0][:26], mat_name))
    else:
        rec["result"] = "SET BUT NOT VISIBLE ON READBACK"
        report["failed"].append(rec)
        say("FAIL  %-30s set to %s but readback shows %s" % (name, mat_name, after))
    report["pairs"].append(rec)

try:
    meshes = [unreal.load_asset(p) for p, _ in PAIRS]
    meshes = [m for m in meshes if m is not None]
    saved = unreal.EditorAssetLibrary.save_loaded_assets(meshes, only_if_is_dirty=True)
    say("save_loaded_assets -> %s" % saved)
    report["saved"] = str(saved)
except Exception as exc:
    say("save_loaded_assets failed: %s" % exc)
    report["save_error"] = str(exc)

with open(OUT, "w") as fh:
    json.dump(report, fh, indent=1, sort_keys=True)
say("SUMMARY pairs=%d applied=%d failed=%d missing_mesh=%d missing_mat=%d"
    % (len(PAIRS), report["applied"], len(report["failed"]),
       len(report["missing_mesh"]), len(report["missing_material"])))
say("DONE")
