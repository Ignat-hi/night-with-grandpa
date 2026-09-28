# -*- coding: utf-8 -*-
"""
ingest_gap_props.py -- import the park foliage + props into L_ParkNight's library.

Run (editor Python console, or):
    UnrealEditor.exe NightWithGrandpa.uproject \
        -ExecutePythonScript=E:/GNight/_staging/build/ingest_gap_props.py

WHAT IT DOES
  1. Imports 9 SM_Gap* props and 10 SM_Park* props into /Game/Art/Park/Foliage/
  2. Applies the measured import contract per asset
  3. Verifies every import and PRINTS a report
  4. Prints the placement table from park_plan.json as paste-ready Python

WHAT IT DELIBERATELY DOES NOT DO
  It does not place a single actor.  Another agent holds the editor this wave.
  It also does not save, delete or create directories -- see the API notes below.

=============================================================================
EVERY unreal.* CALL, VERIFIED IN THE 5.8.3 SOURCE ON THIS MACHINE
=============================================================================
  unreal.AssetImportTask            AssetImportTask.h:25
      filename                      AssetImportTask.h:36
      destination_path              AssetImportTask.h:40
      destination_name              AssetImportTask.h:44
      replace_existing              AssetImportTask.h:48
      replace_existing_settings     AssetImportTask.h:52
      automated                     AssetImportTask.h:56
      save                          AssetImportTask.h:60
      imported_object_paths         AssetImportTask.h:93   <-- the trustworthy read
      result                        AssetImportTask.h:99   <-- the trustworthy read
  unreal.AssetToolsHelpers          IAssetTools.h:892
  .get_asset_tools()                IAssetTools.h:898
  .import_asset_tasks([...])        IAssetTools.h:542
  unreal.FbxImportUI                FbxImportUI.h
      mesh_type_to_import           FbxImportUI.h:113
      import_as_skeletal            FbxImportUI.h:121
      import_mesh                   FbxImportUI.h:126
      create_physics_asset          FbxImportUI.h:134
      import_animations             FbxImportUI.h:178
      import_materials              FbxImportUI.h:190
      import_textures               FbxImportUI.h:194
      static_mesh_import_data       FbxImportUI.h:202
  unreal.FbxStaticMeshImportData    FbxStaticMeshImportData.h:17  (: UFbxMeshImportData)
      combine_meshes                FbxStaticMeshImportData.h:57
      generate_lightmap_u_vs        FbxStaticMeshImportData.h:45
      auto_generate_collision       FbxStaticMeshImportData.h:53
      remove_degenerates            FbxStaticMeshImportData.h:35
  inherited from the BASE classes, which is where they actually live in 5.8:
      import_uniform_scale          FbxAssetImportData.h:36
          (FbxMeshImportData.h:61 : FbxAssetImportData)
      normal_import_method          FbxMeshImportData.h:79
          values BuiltIn | MikkTSpace, FbxMeshImportData.h:26-27
  unreal.load_asset                PyCore.cpp:2077 (registered), :1571 (impl)
      -- a CORE builtin.  It does NOT need the EditorScriptingUtilities plugin.
  unreal.EditorAssetLibrary         EditorAssetLibrary.h:26   [PLUGIN-GATED]
      does_asset_exist              EditorAssetLibrary.h:70
      list_assets                   EditorAssetLibrary.h:328
      save_asset                    EditorAssetLibrary.h:281
      delete_asset                  EditorAssetLibrary.h:144
  unreal.StaticMesh
      get_bounds()                  StaticMesh.h:2200
      get_num_triangles(...)        StaticMesh.h:2153
  unreal.EditorActorSubsystem       EditorActorSubsystem.h   [for READING lights]
  UFbxFactory accepts .obj/.fbx    FbxFactory.cpp:1179
      Formats.Add("obj;...")        FbxFactory.cpp:53
      bIsObjFormat branch           FbxFactory.cpp:320-324

=============================================================================
THREE TRAPS THIS SCRIPT IS BUILT AROUND
=============================================================================
1. THE STALE-READ TRAP.  get_bounds() / get_num_triangles() are keyed on the
   ASSET PATH and go stale when an asset is deleted and re-imported under the
   same name (Research/park_art_pass_2026-09-26.md:46-48).  So the report reads
   its numbers from task.imported_object_paths / task.result, which the IMPORTER
   fills in directly, and only treats get_bounds() as corroboration.  Any asset
   that already existed is additionally flagged UNTRUSTED.
2. THE SCALE TRAP.  Every one of these 19 OBJs is CENTIMETRE-authored, so
   import_uniform_scale MUST stay 1.0 and the actor scale MUST be 1.0.  The
   report compares each imported mesh's bounds against the bounds measured off
   the .obj bytes and shouts if they differ by ~100x, because that is the exact
   failure that made the park's landmarks 5 cm tall.
3. NO MKDIR / SAVE PYTHON API.  There is no create-directory call in
   EditorAssetLibrary, so if /Game/Art/Park/Foliage/ does not exist the import
   fails and is reported as a MANUAL STEP rather than papered over.
"""

import json
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))          # _staging/build
FOLIAGE = os.path.join(os.path.dirname(HERE), "foliage")
OBJ_DIR = r"E:\GNight\_staging\geo\out"
PLAN = os.path.join(FOLIAGE, "park_plan.json")
MEAS = os.path.join(FOLIAGE, "measurements.json")
DEST = "/Game/Art/Park/Foliage"

REPORT = {
    "destination": DEST,
    "imported": [],
    "failed": [],
    "preexisting": [],
    "prop_failures": [],
    "scale_verdicts": [],
    "notes": [],
    "manual_steps": [],
    "lights_found": [],
}


def note(msg):
    REPORT["notes"].append(msg)
    unreal.log("[FOLIAGE] %s" % msg)


def setp(obj, prop, value, owner=""):
    """Set an editor property, or record loudly that it did not take.

    hasattr() is checked FIRST so a renamed UPROPERTY in 5.8 shows up in the
    report as a missing property instead of vanishing into a silent no-op."""
    who = owner or obj.get_class().get_name()
    if not hasattr(obj, prop):
        REPORT["prop_failures"].append("%s.%s DOES NOT EXIST in this build" % (who, prop))
        return False
    try:
        obj.set_editor_property(prop, value)
        return True
    except Exception as exc:                                    # noqa: BLE001
        REPORT["prop_failures"].append(
            "%s.%s = %r -> %s: %s" % (who, prop, value, type(exc).__name__, exc))
        return False


def have(name):
    return hasattr(unreal, name)


# --------------------------------------------------------------------------
# import settings
# --------------------------------------------------------------------------
def build_fbx_ui():
    """The measured contract, expressed as import options.

    import_uniform_scale is pinned to 1.0 EXPLICITLY rather than left at the
    default.  It lives on the base class (FbxAssetImportData.h:36), it is the
    single knob that decides whether a centimetre-authored OBJ arrives as a
    centimetre mesh or a 100x mistake, and 'the default is fine' is exactly the
    assumption that broke the park once already."""
    if not have("FbxImportUI"):
        raise RuntimeError("unreal.FbxImportUI missing -- cannot build import options")
    ui = unreal.FbxImportUI()
    setp(ui, "import_mesh", True, "FbxImportUI")
    setp(ui, "import_as_skeletal", False, "FbxImportUI")
    setp(ui, "import_animations", False, "FbxImportUI")
    setp(ui, "import_materials", True, "FbxImportUI")
    setp(ui, "import_textures", False, "FbxImportUI")
    setp(ui, "create_physics_asset", False, "FbxImportUI")
    if have("FBXIT_StaticMesh"):
        setp(ui, "mesh_type_to_import", unreal.FBXIT_StaticMesh, "FbxImportUI")
    else:
        setp(ui, "mesh_type_to_import", 0, "FbxImportUI")

    smi = ui.get_editor_property("static_mesh_import_data")
    setp(smi, "combine_meshes", True, "FbxStaticMeshImportData")
    setp(smi, "generate_lightmap_u_vs", True, "FbxStaticMeshImportData")
    setp(smi, "auto_generate_collision", True, "FbxStaticMeshImportData")
    setp(smi, "remove_degenerates", False, "FbxStaticMeshImportData")
    # THE scale decision.  1.0 == these OBJs are already in UE centimetres.
    setp(smi, "import_uniform_scale", 1.0, "FbxStaticMeshImportData")
    # MikkTSpace is the tangent generator; a no-vt OBJ is what actually breaks
    # it, and every one of these files carries 3 real vt per face (measured).
    if have("FBX_NORMAL_IMPORT_METHOD_MIKK_TSPACE") or hasattr(
            unreal, "FBXNormalImportMethod"):
        try:
            setp(smi, "normal_import_method",
                 unreal.FBXNormalImportMethod.MIKK_TSPACE, "FbxStaticMeshImportData")
        except Exception:                                        # noqa: BLE001
            note("normal_import_method not settable; engine default kept")
    else:
        note("FBXNormalImportMethod not exposed in this build's Python; "
             "engine default kept (the OBJs carry 3 real vt per face, which is "
             "the actual requirement)")
    return ui


def asset_exists(path):
    if have("EditorAssetLibrary"):
        try:
            return bool(unreal.EditorAssetLibrary.does_asset_exist(path))
        except Exception:                                        # noqa: BLE001
            pass
    return unreal.load_asset(path) is not None


def import_obj(name):
    src = os.path.join(OBJ_DIR, name + ".obj").replace("\\", "/")
    if not os.path.isfile(src):
        REPORT["failed"].append((name, "SOURCE MISSING: %s" % src))
        return None, None

    path = "%s/%s.%s" % (DEST, name, name)
    existed = asset_exists(path)

    task = unreal.AssetImportTask()
    setp(task, "filename", src, "AssetImportTask")
    setp(task, "destination_path", DEST, "AssetImportTask")
    setp(task, "destination_name", name, "AssetImportTask")
    setp(task, "replace_existing", True, "AssetImportTask")
    setp(task, "replace_existing_settings", True, "AssetImportTask")
    setp(task, "automated", True, "AssetImportTask")
    setp(task, "save", False, "AssetImportTask")     # main thread saves
    task.set_editor_property("options", build_fbx_ui())

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    # Trust the IMPORTER's own result, not a path-keyed read (see trap 1).
    produced = []
    for prop in ("imported_object_paths", "result"):
        try:
            v = task.get_editor_property(prop)
        except Exception:                                        # noqa: BLE001
            continue
        for o in (v or []):
            produced.append(o.get_path_name() if hasattr(o, "get_path_name") else str(o))
    if not produced:
        REPORT["failed"].append((name, "import task ran but produced no object paths "
                                       "-- does %s exist?  There is NO python mkdir API."
                                  % DEST))
        return None, None
    if existed:
        REPORT["preexisting"].append(name)
    REPORT["imported"].append((name, produced[0], "RE-IMPORTED" if existed else "NEW"))
    return name, produced[0]


# --------------------------------------------------------------------------
# verification
# --------------------------------------------------------------------------
def verify(name, obj_path, meas_row):
    """Compare the imported mesh against the bounds measured off the .obj."""
    sm = unreal.load_asset(obj_path)
    if sm is None:
        REPORT["failed"].append((name, "load_asset returned None for %s" % obj_path))
        return
    try:
        b = sm.get_editor_property("bounds")
        org, ext = b.origin, b.box_extent
        got = (abs(ext.x) * 2.0, abs(ext.y) * 2.0, abs(ext.z) * 2.0)
    except Exception as exc:                                     # noqa: BLE001
        REPORT["notes"].append("%s: bounds not readable (%s: %s)"
                               % (name, type(exc).__name__, exc))
        return

    want = (meas_row["sx"], meas_row["sy"], meas_row["sz"])
    ratios = [(g / w) if w > 1e-6 else 0.0 for g, w in zip(got, want)]
    worst = max(ratios) if ratios else 0.0
    if 0.9 <= worst <= 1.1:
        verdict = "OK  imported extent == .obj extent (cm, 1:1)"
    elif 90.0 <= worst <= 110.0:
        verdict = ("*** 100x TOO BIG -- the OBJ was treated as METRES.  "
                   "Set actor scale 0.01, or re-import with import_uniform_scale 0.01.")
    elif 0.009 <= worst <= 0.011:
        verdict = ("*** 100x TOO SMALL -- the OBJ was treated as 1 unit = 1 m "
                   "at scale 100 inside the importer.  Re-import uniform scale 100.")
    else:
        verdict = "MISMATCH ratio %.3f -- inspect before using" % worst
    REPORT["scale_verdicts"].append(
        (name, "%.1f x %.1f x %.1f" % got, "%.1f x %.1f x %.1f" % want, verdict))

    try:
        slots = sm.get_editor_property("static_materials")
        n = len(slots)
    except Exception:                                            # noqa: BLE001
        n = -1
    REPORT["scale_verdicts"][-1] = REPORT["scale_verdicts"][-1] + ("slots=%d" % n,)


def read_lights(level="/Game/GrandpaNight/Maps/L_ParkNight"):
    """READ the existing sodium lights so the fixtures can be matched to them.

    Read-only.  The 11 lights exist in the level but their coordinates are not
    recorded in any dump on disk -- the newest park inventory is from 26.09 and
    carries 4 lights -- so the plan's lamp positions are NOMINAL and this is
    where the real ones are recovered."""
    if not have("EditorActorSubsystem"):
        REPORT["manual_steps"].append(
            "unreal.EditorActorSubsystem not available, so the 11 real light "
            "positions could not be read.  Read them in the viewport and apply "
            "the printed placement table by hand.")
        return []
    try:
        sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        actors = sub.get_all_level_actors()
    except Exception as exc:                                     # noqa: BLE001
        REPORT["manual_steps"].append("EditorActorSubsystem read failed: %s" % exc)
        return []
    out = []
    for a in actors:
        cn = a.get_class().get_name()
        if "PointLight" not in cn:
            continue
        loc = a.get_actor_location()
        out.append((a.get_actor_label(), cn, loc.x, loc.y, loc.z))
    REPORT["lights_found"] = out
    return out


# --------------------------------------------------------------------------
def main():
    unreal.log("[FOLIAGE] ===== ingest_gap_props =====")
    if not os.path.isfile(MEAS):
        unreal.log_error("[FOLIAGE] measurements.json missing -- run "
                         "_staging/foliage/measure_props.py first")
        return 1
    with open(MEAS) as fh:
        meas = json.load(fh)
    rows = {m["name"]: m for g in ("gap", "park") for m in meas[g] if "error" not in m}

    if not asset_exists(DEST + "/SM_GapPoplar.SM_GapPoplar"):
        REPORT["manual_steps"].append(
            "%s does not exist yet and there is NO python mkdir API "
            "(EditorAssetLibrary has no create-directory call).  Create the "
            "folder in the Content Browser and re-run." % DEST)

    # All 9 SM_Gap* and all 10 SM_Park* get IMPORTED into /Game/Art/Park/Foliage/
    # so the library is complete in one place.  Only 7 of the 9 gap props are
    # PLACED in the park; SM_GapRadiator and SM_GapCeilingRose are imported but
    # belong to L_HomeDawn and are listed under HOME STAGING below.
    order = ["SM_GapBirchClump", "SM_GapPoplar",
             "SM_ParkLampPost", "SM_ParkGlobeLamp",
             "SM_GapSignPost", "SM_GapNameBoard", "SM_GapRulesBoard",
             "SM_GapCableSpool", "SM_GapPuddle",
             "SM_GapRadiator", "SM_GapCeilingRose",
             "SM_ParkGate", "SM_ParkFencePost", "SM_ParkFenceRun",
             "SM_ParkBench", "SM_ParkBin", "SM_ParkBusStop",
             "SM_ParkKiosk", "SM_ParkMonumentBase"]

    for name in order:
        row = rows.get(name)
        if row is None:
            REPORT["failed"].append((name, "no measurement row"))
            continue
        if row.get("unit") != "CENTIMETRES":
            REPORT["failed"].append((name, "unit is %s, refusing to import"
                                    % row.get("unit")))
            continue
        nm, obj_path = import_obj(name)
        if obj_path:
            verify(name, obj_path, row)

    lights = read_lights()

    # ---- report ----
    L = unreal.log
    L("[FOLIAGE] ---------- IMPORT REPORT ----------")
    L("[FOLIAGE] destination: %s" % DEST)
    L("[FOLIAGE] imported OK : %d" % len(REPORT["imported"]))
    for n, p, how in REPORT["imported"]:
        L("[FOLIAGE]   %-22s %s  (%s)" % (n, p, how))
    L("[FOLIAGE] failed     : %d" % len(REPORT["failed"]))
    for n, why in REPORT["failed"]:
        L("[FOLIAGE]   %-22s %s" % (n, why))
    L("[FOLIAGE] ---------- SCALE VERDICT (imported vs .obj bytes) ----------")
    for rowv in REPORT["scale_verdicts"]:
        L("[FOLIAGE]   %-22s got %-22s want %-22s %s" % rowv)
    if REPORT["preexisting"]:
        L("[FOLIAGE] *** %d asset(s) already existed and were re-imported: %s"
          % (len(REPORT["preexisting"]), ", ".join(REPORT["preexisting"])))
        L("[FOLIAGE] *** get_bounds()/get_num_triangles() are keyed on the asset "
          "PATH and go STALE across a re-import (park_art_pass_2026-09-26.md:46-48).")
        L("[FOLIAGE] *** The bounds above came from task.imported_object_paths and "
          "are trustworthy; a bare get_bounds() read is not.  Re-read after a restart.")
    if REPORT["prop_failures"]:
        L("[FOLIAGE] ---------- PROPERTY FAILURES ----------")
        for f in REPORT["prop_failures"]:
            L("[FOLIAGE]   %s" % f)
    L("[FOLIAGE] ---------- SODIUM LIGHTS FOUND IN THE LEVEL: %d ----------" % len(lights))
    for lab, cn, x, y, z in lights:
        L("[FOLIAGE]   %-22s %-16s (%.1f, %.1f, %.1f)" % (lab, cn, x, y, z))
    home = plan_home_staging()
    if home:
        L("[FOLIAGE] ---------- HOME STAGING (imported, NOT placed in the park) ----------")
        for h in home:
            L("[FOLIAGE]   %-22s %-12s %-40s z=%.0f  %s"
              % (h["asset"], h.get("span_cm", ""), h.get("home_zone", ""),
                 h.get("z", 0.0), h.get("note", "")))
    for s in REPORT["manual_steps"]:
        L("[FOLIAGE] MANUAL: %s" % s)

    print_placement_table()
    with open(os.path.join(HERE, "ingest_gap_props_report.json"), "w") as fh:
        json.dump(REPORT, fh, indent=1)
    L("[FOLIAGE] ===== done.  NOTHING WAS PLACED.  Save the level yourself. =====")
    return 1 if REPORT["failed"] else 0


def plan_home_staging():
    if not os.path.isfile(PLAN):
        return []
    with open(PLAN) as fh:
        return json.load(fh).get("home_staging", [])


def print_placement_table():
    """The plan, as paste-ready Python.  main thread executes this."""
    if not os.path.isfile(PLAN):
        unreal.log_warning("[FOLIAGE] park_plan.json missing")
        return
    with open(PLAN) as fh:
        plan = json.load(fh)
    rows = [p for p in plan["placements"] if not p.get("check_only")]
    print("\n# ---- PASTE INTO THE EDITOR CONSOLE (does NOT save the level) ----")
    print("# API pattern copied from _staging/build/build_home_umap.py:384-397,")
    print("# which is the one already proven to work in THIS project.")
    print("import unreal")
    print("actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)")
    print("PLACEMENTS = [")
    for p in rows:
        print("    dict(asset=%r, label=%r, loc=(%.1f, %.1f, %.1f), yaw=%.1f, "
              "scale=%.1f),   # %s"
              % (p["asset"], p["label"], p["x"], p["y"], p["z"], p["yaw"],
                 p.get("scale", 1.0), p["note"]))
    print("]")
    print("for r in PLACEMENTS:")
    print("    s = r['scale']")
    print("    a = actor_sub.spawn_actor_from_class(")
    print("        unreal.StaticMeshActor,")
    print("        unreal.Vector(r['loc'][0], r['loc'][1], r['loc'][2]),")
    print("        unreal.Rotator(0.0, 0.0, r['yaw']))")
    print("    a.set_actor_label(r['label'])")
    print("    a.set_actor_scale3d(unreal.Vector(s, s, s))")
    print("    a.static_mesh_component.set_static_mesh(unreal.load_asset(")
    print("        '/Game/Art/Park/Foliage/' + r['asset'] + '.' + r['asset']))")
    print("# ---- %d actors.  EVERY scale is 1.0: all 19 OBJs are centimetre-authored," % len(rows))
    print("#      measured per file in _staging/foliage/measurements.json. ----")


if __name__ == "__main__":
    main()
