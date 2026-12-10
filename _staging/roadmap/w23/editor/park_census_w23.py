# W23 COPY of _staging/roadmap/editor/park_census.py, 2026-12-10.
# The original is untouched. Two changes only, both recorded at their site:
#   1. open_log(): write_through=True -> buffering=1. The original raises
#      TypeError on this engine's Python 3.11.8 and exits 5 before writing
#      anything (measured: logs/w23_park_census_20261210-132443Z.log.copy:3549).
#   2. OUT_DIR / SHOT_DIR redirected into the w23 package so every artifact of
#      this lane lives under _staging/roadmap/w23/editor/.
# Everything else, including the read-only contract, is unchanged.
"""
park_census.py -- READ-ONLY full actor census + two render-gate frames for L_ParkNight.

WHY THIS EXISTS
  The park art verdict is UNVERIFIED in both directions (AGENTS.md section 4): the only
  settled census is _staging/park_census.json from 2026-10-01 (153 vegetation actors,
  67 trees, no birch) and the map has been re-saved after the UE 5.9 migration. This
  script produces a fresh, exhaustive roster -- every actor with name, label, class,
  world transform, static-mesh asset path and world bounds -- plus a human summary
  (per-class counts, vegetation/tree/lamp counts, PlayerStarts) and two frames the
  render gate can judge with the read tool.

READ-ONLY
  It loads L_ParkNight once, then reads. It never moves, spawns, deletes, renames or
  saves an actor, asset or level. set_actor_transform is never called. The only
  mutable state is the transient editor viewport camera used to aim the two frames;
  nothing is saved.

MAP IDENTITY -- THREE INDEPENDENT ASSERTS
  1. unreal.GameplayStatics.get_current_level_name(editor_world)
  2. the editor world's own get_name() / get_path_name()
  3. the UWorld that unreal.EditorLoadingAndSavingUtils.load_map itself returned,
     checked by its own path -- an object independent of the editor-world getter.
  There is no LogPlayLevel line in an -ExecutePythonScript editor session (PIE never
  starts), so the load_map return object stands in for the third source.
  Config/DefaultEngine.ini:3 boots the park as EditorStartupMap; the load is
  explicit anyway, and happens exactly ONCE (AGENTS.md section 3 trap 7).

CAPTURE ROUTE -- WHY IT IS NOT CaptureViewport
  The brief's contract ("CaptureViewport requires all six annotations keys") is a
  5.8-era MCP tool. Measured on this machine, 2026-12-07:
    * CaptureViewport does not exist anywhere in the UE 5.9 tree, and
      UnrealEditor-EditorToolset.dll (E:\\fortnite\\UE_5.9) byte-scans 0 hits for it
      (ASCII and UTF-16), while CaptureEditorImage / CaptureAssetImage /
      SetCameraTransform / GetCameraTransform scan 1 each.
    * Its 5.9 successor is USceneCaptureToolset::CaptureEditorViewport (six-field
      FViewportAnnotationConfig, SceneCaptureToolset.h:91-116), but its UFUNCTIONs
      carry meta=(AICallable) only -- not BlueprintCallable/PythonCallable -- and
      PyGenUtil.cpp:2154-2157 refuses to bind those to Python.
    * The MCP surface itself is an HTTP server that dispatches tool calls ON THE GAME
      THREAD (ModelContextProtocolServer.cpp:1302 checkf(IsInGameThread), :1433
      AsyncTask to GameThread). A Python script already on the game thread blocking
      in urllib waiting for that dispatch deadlocks.
  So the in-process route is used: the project's proven capture gate --
  UnrealEditorSubsystem.set_level_viewport_camera_info + AutomationLibrary
  .take_high_res_screenshot across settle frames, harvesting the LAST frame from
  Saved/Screenshots (art_pass_park.py:900-1100, the pattern that produced the
  committed park_aaa_* frames). Exposure is TEMPORAL: one frame is not a measurement
  (Research/CAPTURE_EXPOSURE_ARTIFACT.md). This script only saves the PNGs; it makes
  no brightness claim.

USAGE
  In a full editor with a real RHI (NOT -run=pythonscript, which forces NullRHI):
    UnrealEditor.exe NightWithGrandpa.uproject -ExecutePythonScript="E:/GNight/_staging/roadmap/editor/park_census.py"
  Plan preview, no editor needed:
    python park_census.py --dry
  The --dry token must be on the PROCESS command line: `-ExecutePythonScript=<path>
  --dry` does not put --dry into sys.argv (measured, art_pass_park.py:346-365), so it
  is parsed out of SystemLibrary.get_command_line().

API FORMS (all verified against E:\\fortnite\\UE_5.9 source or a proven project script)
  * load_map            UEditorLoadingAndSavingUtils::LoadMap, FileHelpers.h:63-64,
                        BlueprintCallable; same call proven at w13_park_census.py:22.
  * all level actors    UEditorActorSubsystem::GetAllLevelActors,
                        EditorActorSubsystem.h:167-168, BlueprintCallable.
                        find_actors is NOT used: it filters LABEL, not object name.
  * editor world        UUnrealEditorSubsystem::GetEditorWorld,
                        UnrealEditorSubsystem.h:49-51, BlueprintCallable.
  * actor reads         AActor::K2_GetActorLocation (:1567), K2_GetActorRotation
                        (:1588), GetActorBounds (:1610), GetActorScale3D (:1709),
                        GetActorLabel (:2733), GetFolderPath (:2757) -- all
                        BlueprintCallable/BlueprintPure, all Python-exposed.
  * static mesh         AStaticMeshActor::StaticMeshComponent is a BlueprintReadOnly
                        UPROPERTY (StaticMeshActor.h:26-27); UStaticMeshComponent::
                        StaticMesh is BlueprintReadOnly (:135-136). The ACTOR's own
                        `static_mesh` reads None silently (w13_park_census.py:100-110),
                        so only the COMPONENT's property is used.
  * camera              UnrealEditorSubsystem::SetLevelViewportCameraInfo (:41-42) and
                        GetLevelViewportCameraInfo (:31-32).
  * screenshot          UAutomationBlueprintFunctionLibrary (UCLASS ScriptName=
                        "AutomationLibrary", AutomationBlueprintFunctionLibrary.h:74)
                        TakeHighResScreenshot (:144), BlueprintCallable.
  * keep alive          UEditorPythonScriptingLibrary SetKeepPythonScriptAlive,
                        EditorPythonScriptingLibrary.h:10-31, ScriptName=
                        "EditorPythonScripting".
  * tick                unreal.register_slate_post_tick_callback (PySlate.cpp:131),
                        the only in-editor per-frame callback the project uses.
  * Rotator             unreal.Rotator(pitch=..., yaw=..., roll=...) KEYWORDS.
                        FRotator has HasNativeMake=MakeRotator (NoExportTypes.h:851)
                        and MakeRotator's parameters are (Roll, Pitch, Yaw)
                        (KismetMathLibrary.h:2262-2265); positional args therefore
                        follow (roll, pitch, yaw) and are never used here.

OUTPUTS
  _staging/roadmap/editor/park_census_<ts>.json          full roster + summary
  _staging/roadmap/editor/park_census_<ts>.log           the same summary, flushed
  _staging/roadmap/editor/park_census_<ts>_capture.json  capture plan + results
  _staging/shots/park_census_<ts>_bird.png               bird's-eye frame
  _staging/shots/park_census_<ts>_eye.png                player-eye frame
"""

import json
import math
import os
import sys
import time
import traceback

MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
MAP_NAME = "L_ParkNight"

ROOT = r"E:\GNight"
OUT_DIR = r"E:\GNight\_staging\roadmap\w23\editor"
SHOT_DIR = r"E:\GNight\_staging\roadmap\w23\editor\frames"
SCREENSHOT_DIR = os.path.join(ROOT, "Saved", "Screenshots")

TS = time.strftime("%Y%m%d_%H%M%S")
CENSUS_JSON = os.path.join(OUT_DIR, "park_census_%s.json" % TS)
CAPTURE_JSON = os.path.join(OUT_DIR, "park_census_%s_capture.json" % TS)
LOG_PATH = os.path.join(OUT_DIR, "park_census_%s.log" % TS)

# Classification word lists -- the SAME heuristic as the 2026-10-01 census
# (_staging/park_census.py:32-34), so the new counts can be compared with the old
# ones. Every actor is still written to the JSON, so the heuristic can be re-run
# differently offline without re-opening the editor.
VEG_WORDS = ("tree", "birch", "foliage", "leaf", "leaves", "grass", "shrub",
             "bush", "weed", "fern", "branch", "canopy", "spruce", "pine", "fir")
TREE_WORDS = ("tree", "birch", "spruce", "pine", "fir")
LAMP_WORDS = ("lamp", "bulb", "sconce", "lantern")

# Capture settings. SETTLE_FRAMES is the number of frames requested per station;
# the LAST one is kept because auto-exposure is temporal
# (Research/CAPTURE_EXPOSURE_ARTIFACT.md). The first station pays WARMUP_TICKS
# because the viewport has just been handed a new world.
SHOT_W, SHOT_H = 1600, 900
SETTLE_FRAMES = 3
WARMUP_TICKS = 8
DRAIN_TICKS = 4
WRITE_SETTLE_S = 0.6          # a PNG younger than this may still be growing
CAPTURE_DEADLINE_S = 240.0    # wall-clock cap; the editor must never hang a lane
EYE_HEIGHT_CM = 165.0         # AGENTS.md section 2.2: the player capsule is 164 cm

_log = {"fh": None}


# --------------------------------------------------------------------------- log
def say(msg):
    """Print and write through to the log file. write_through=True means a killed
    editor still leaves everything printed so far on disk."""
    line = str(msg)
    try:
        print(line)
    except Exception:
        pass
    fh = _log.get("fh")
    if fh is not None:
        try:
            fh.write(line + "\n")
        except Exception as exc:  # noqa: BLE001 -- logging must never kill the run
            print("log write failed: %r" % (exc,))


def open_log():
    # W23 COPY, MEASURED 2026-12-10: the original passed write_through=True to the
    # builtin open(), which does not accept it on this engine's Python 3.11.8 --
    # `TypeError: 'write_through' is an invalid keyword argument for open()`, exit 5,
    # before a single census line was written. buffering=1 (line buffered) preserves
    # the stated intent: a killed editor still leaves every printed line on disk.
    _log["fh"] = open(LOG_PATH, "w", encoding="utf-8", buffering=1)


def close_log():
    fh = _log.get("fh")
    _log["fh"] = None
    if fh is not None:
        try:
            fh.close()
        except OSError:
            pass


def write_json(path, obj):
    """Write atomically: a reader never sees a half-written census."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, sort_keys=False)
        fh.flush()
    os.replace(tmp, path)


# ---------------------------------------------------------------------- dry mode
def dry_requested():
    """True iff --dry is a token on the process command line.

    -ExecutePythonScript=<path> --dry does NOT flow into sys.argv (measured,
    art_pass_park.py:346-365); SystemLibrary.get_command_line() is the only place
    the full command line survives. Outside the editor the import fails and
    sys.argv is all there is -- which is the normal way to preview this script.
    """
    blob = " ".join(sys.argv)
    try:
        import unreal
        blob += " " + str(unreal.SystemLibrary.get_command_line())
    except Exception:
        pass
    return "--dry" in blob.replace('"', " ").split()


def print_plan():
    print("park_census.py --dry  (plan only; no editor call, no file written)")
    print("  map requested       : %s" % MAP)
    print("  map load            : unreal.EditorLoadingAndSavingUtils.load_map, ONCE")
    print("  map asserts         : get_current_level_name(world) + world.get_name()/"
          "get_path_name() + load_map return path")
    print("  census              : EditorActorSubsystem.get_all_level_actors -- every actor,"
          " name/label/class/loc/rot/scale/mesh/bounds/folder")
    print("  census json         : %s" % CENSUS_JSON)
    print("  run log             : %s" % LOG_PATH)
    print("  capture json        : %s" % CAPTURE_JSON)
    print("  capture stations    : bird (largest ground slab, top-down) + eye"
          " (PlayerStart_0, %.0f cm above the ground slab)" % EYE_HEIGHT_CM)
    print("  capture route       : UnrealEditorSubsystem.set_level_viewport_camera_info +")
    print("                        AutomationLibrary.take_high_res_screenshot, %d settle"
          " frames, last kept" % SETTLE_FRAMES)
    print("  capture contract    : CaptureViewport (six annotations keys) does not exist in"
          " UE 5.9 and its successor is AICallable-only, not Python-callable -- documented"
          " in the module docstring")
    print("  shots               : %s/park_census_<ts>_{bird,eye}.png" % SHOT_DIR)
    print("  writes              : JSON + log + PNGs only; no actor, asset or level is"
          " touched or saved")


# ---------------------------------------------------------------------- helpers
def _v3(v):
    return {"x": round(float(v.x), 3), "y": round(float(v.y), 3),
            "z": round(float(v.z), 3)}


def _r3(r):
    # Reading fields only. Constructing a Rotator positionally would be (roll, pitch,
    # yaw); this script never constructs one except with keywords.
    return {"pitch": round(float(r.pitch), 3), "yaw": round(float(r.yaw), 3),
            "roll": round(float(r.roll), 3)}


def _match_words(words, *texts):
    blob = " ".join(t for t in texts if t).lower()
    return [w for w in words if w in blob]


def _first_vector_and_rotator(value):
    """Pull a Vector and a Rotator out of whatever shape a BlueprintPure with out
    params returned. get_level_viewport_camera_info may hand back (ok, loc, rot)
    or (loc, rot) depending on how the wrapper folds the return value; both are
    accepted and anything else yields (None, None)."""
    items = value if isinstance(value, (tuple, list)) else (value,)
    vec = None
    rot = None
    for it in items:
        if vec is None and it.__class__.__name__ == "Vector":
            vec = it
        elif rot is None and it.__class__.__name__ == "Rotator":
            rot = it
    return vec, rot


def _bounds_of(actor, errors):
    """(origin, extent) as dicts, or (None, None) with a counted error."""
    try:
        res = actor.get_actor_bounds(False)
    except Exception as exc:
        errors.append("get_actor_bounds: %r" % (exc,))
        return None, None
    if isinstance(res, (tuple, list)) and len(res) >= 2:
        try:
            return _v3(res[0]), _v3(res[1])
        except Exception as exc:
            errors.append("bounds unpack: %r" % (exc,))
            return None, None
    errors.append("get_actor_bounds returned %r" % (res,))
    return None, None


def _static_mesh_of(actor, errors):
    """The StaticMesh asset via the COMPONENT. Returns (mesh or None, component or None).

    The actor's own `static_mesh` reads None silently in this project's Python
    (w13_park_census.py:100-110 -- a zero that looks like a measurement), so only
    AStaticMeshActor::StaticMeshComponent (BlueprintReadOnly UPROPERTY,
    StaticMeshActor.h:26-27) -> UStaticMeshComponent::StaticMesh (:135-136) is used.
    """
    comp = None
    try:
        comp = actor.static_mesh_component
    except Exception as exc:
        errors.append("static_mesh_component attr: %r" % (exc,))
        try:
            comp = actor.get_editor_property("static_mesh_component")
        except Exception as exc2:
            errors.append("static_mesh_component property: %r" % (exc2,))
            return None, None
    if comp is None:
        return None, None
    try:
        return comp.static_mesh, comp
    except Exception as exc:
        errors.append("component.static_mesh attr: %r" % (exc,))
        try:
            return comp.get_editor_property("static_mesh"), comp
        except Exception as exc2:
            errors.append("component.static_mesh property: %r" % (exc2,))
            return None, None


def actor_record(actor):
    """One census row. Keyed failures are recorded, never swallowed."""
    rec = {}
    errs = []
    try:
        rec["name"] = actor.get_name()
    except Exception as exc:
        rec["name"] = ""
        errs.append("get_name: %r" % (exc,))
    try:
        rec["label"] = actor.get_actor_label()
    except Exception as exc:
        rec["label"] = ""
        errs.append("get_actor_label: %r" % (exc,))
    try:
        cls = actor.get_class()
        rec["class"] = cls.get_name()
        try:
            rec["class_path"] = cls.get_path_name()
        except Exception as exc:
            errs.append("class path: %r" % (exc,))
    except Exception as exc:
        rec["class"] = ""
        errs.append("get_class: %r" % (exc,))
    try:
        rec["folder"] = str(actor.get_folder_path())
        if rec["folder"] == "None":
            rec["folder"] = ""
    except Exception as exc:
        rec["folder"] = ""
        errs.append("get_folder_path: %r" % (exc,))
    try:
        rec["loc"] = _v3(actor.get_actor_location())
    except Exception as exc:
        errs.append("get_actor_location: %r" % (exc,))
    try:
        rec["rot"] = _r3(actor.get_actor_rotation())
    except Exception as exc:
        errs.append("get_actor_rotation: %r" % (exc,))
    try:
        rec["scale"] = _v3(actor.get_actor_scale3d())
    except Exception as exc:
        errs.append("get_actor_scale3d: %r" % (exc,))

    cls_name = rec.get("class", "")
    is_mesh_actor = cls_name.startswith("StaticMeshActor")
    if not is_mesh_actor:
        try:
            import unreal
            is_mesh_actor = isinstance(actor, unreal.StaticMeshActor)
        except Exception as exc:
            errs.append("isinstance: %r" % (exc,))
    if is_mesh_actor:
        mesh, _comp = _static_mesh_of(actor, errs)
        if mesh is not None:
            try:
                rec["mesh_path"] = mesh.get_path_name()
            except Exception as exc:
                errs.append("mesh path: %r" % (exc,))
            try:
                rec["mesh"] = mesh.get_name()
            except Exception as exc:
                errs.append("mesh name: %r" % (exc,))
        else:
            rec["mesh"] = None
    origin, extent = _bounds_of(actor, errs)
    if origin is not None:
        rec["bounds"] = {"origin": origin, "extent": extent}
        rec["aabb_min"] = {"x": round(origin["x"] - extent["x"], 3),
                           "y": round(origin["y"] - extent["y"], 3),
                           "z": round(origin["z"] - extent["z"], 3)}
        rec["aabb_max"] = {"x": round(origin["x"] + extent["x"], 3),
                           "y": round(origin["y"] + extent["y"], 3),
                           "z": round(origin["z"] + extent["z"], 3)}
    if errs:
        rec["errors"] = errs
    return rec


# ---------------------------------------------------------------------- census
def census(rep):
    """Enumerate, classify, summarise. Mutates `rep`; returns the actor list."""
    import unreal

    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if eas is None:
        rep["fatal"] = "EditorActorSubsystem unavailable"
        return None
    try:
        actors = list(eas.get_all_level_actors())
    except Exception as exc:
        rep["fatal"] = "get_all_level_actors: %r" % (exc,)
        return None

    records = []
    per_actor_errors = 0
    for a in actors:
        try:
            rec = actor_record(a)
        except Exception as exc:
            per_actor_errors += 1
            records.append({"name": "", "fatal": "%r" % (exc,),
                            "trace": traceback.format_exc()})
            continue
        if rec.get("errors"):
            per_actor_errors += len(rec["errors"])
        records.append(rec)
    records.sort(key=lambda r: (r.get("class", ""), r.get("name", "")))

    by_class = {}
    for r in records:
        cls = r.get("class") or "<unreadable>"
        by_class[cls] = by_class.get(cls, 0) + 1

    mesh_actors = [r for r in records if (r.get("class") or "").startswith("StaticMeshActor")
                   or r.get("mesh_path")]
    null_mesh = [r for r in mesh_actors if not r.get("mesh")]
    lights = [r for r in records if "Light" in (r.get("class") or "")]
    starts = [r for r in records if (r.get("class") or "").startswith("PlayerStart")]

    vegetation, trees, lamps = [], [], []
    for r in records:
        words = _match_words(VEG_WORDS, r.get("label"), r.get("mesh"), r.get("mesh_path"))
        if words:
            r["veg_match"] = words
            vegetation.append(r)
            if _match_words(TREE_WORDS, r.get("label"), r.get("mesh"), r.get("mesh_path")):
                trees.append(r)
        lw = _match_words(LAMP_WORDS, r.get("label"), r.get("mesh"), r.get("mesh_path"))
        if lw:
            r["lamp_match"] = lw
            lamps.append(r)

    def by_mesh(rows):
        out = {}
        for r in rows:
            key = r.get("mesh") or "<none>"
            out[key] = out.get(key, 0) + 1
        return dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))

    rep["actors"] = records
    rep["class_histogram"] = dict(sorted(by_class.items(), key=lambda kv: (-kv[1], kv[0])))
    rep["summary"] = {
        "actor_count": len(records),
        "static_mesh_actor_count": len(mesh_actors),
        "static_mesh_actors_with_null_mesh": len(null_mesh),
        "null_mesh_actor_names": [r.get("name") for r in null_mesh][:50],
        "light_actor_count": len(lights),
        "light_classes": sorted({r.get("class") for r in lights}),
        "vegetation_count": len(vegetation),
        "tree_count": len(trees),
        "lamp_prop_count": len(lamps),
        "playerstart_count": len(starts),
        "per_actor_errors": per_actor_errors,
        "vegetation_by_mesh": by_mesh(vegetation),
        "trees_by_mesh": by_mesh(trees),
    }
    rep["playerstarts"] = starts
    rep["vegetation"] = vegetation
    rep["trees"] = trees
    rep["lamps"] = lamps

    s = rep["summary"]
    say("[CENSUS] actors=%d  static_mesh_actors=%d  null_mesh=%d  per_actor_errors=%d"
        % (s["actor_count"], s["static_mesh_actor_count"],
           s["static_mesh_actors_with_null_mesh"], s["per_actor_errors"]))
    say("[CENSUS] vegetation=%d  trees=%d  lamp_props=%d  light_actors=%d  playerstarts=%d"
        % (s["vegetation_count"], s["tree_count"], s["lamp_prop_count"],
           s["light_actor_count"], s["playerstart_count"]))
    say("[CENSUS] class histogram: %s"
        % "  ".join("%s=%d" % (k, v) for k, v in rep["class_histogram"].items()))
    say("[CENSUS] vegetation by mesh: %s"
        % "  ".join("%s=%d" % (k, v) for k, v in s["vegetation_by_mesh"].items()))
    say("[CENSUS] trees by mesh: %s"
        % "  ".join("%s=%d" % (k, v) for k, v in s["trees_by_mesh"].items()))
    for p in starts:
        say("[CENSUS] PlayerStart %s label=%r loc=%s"
            % (p.get("name"), p.get("label"), p.get("loc")))
    return records


# ----------------------------------------------------------------- map identity
def assert_map(rep, loaded):
    """The three independent map asserts. Returns True when all three agree."""
    import unreal

    a1 = a2 = a2b = a3 = None
    world = None
    try:
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    except Exception as exc:
        ues = None
        rep["errors"].append("UnrealEditorSubsystem: %r" % (exc,))
    if ues is not None:
        try:
            world = ues.get_editor_world()
        except Exception as exc:
            rep["errors"].append("get_editor_world: %r" % (exc,))
    if world is not None:
        try:
            a2 = world.get_name()
            a2b = world.get_path_name()
        except Exception as exc:
            rep["errors"].append("world name: %r" % (exc,))
        try:
            a1 = unreal.GameplayStatics.get_current_level_name(world)
        except Exception as exc:
            rep["errors"].append("get_current_level_name: %r" % (exc,))
    if loaded is not None:
        try:
            a3 = loaded.get_path_name()
        except Exception as exc:
            rep["errors"].append("load return path: %r" % (exc,))

    rep["map_asserts"] = {
        "1_get_current_level_name": a1,
        "2_editor_world_name": a2,
        "2b_editor_world_path": a2b,
        "3_load_map_return_path": a3,
    }
    # The two path sources are full object paths ("/Game/.../L_ParkNight.L_ParkNight"),
    # so the object half is the check; a1/a2 are bare names.
    ok = (a1 == MAP_NAME and a2 == MAP_NAME
          and str(a2b or "").endswith("." + MAP_NAME)
          and str(a3 or "").endswith("." + MAP_NAME))
    rep["map_asserts"]["all_ok"] = bool(ok)
    say("[CENSUS] map assert 1 get_current_level_name = %r" % (a1,))
    say("[CENSUS] map assert 2 editor world name    = %r" % (a2,))
    say("[CENSUS] map assert 2b editor world path   = %r" % (a2b,))
    say("[CENSUS] map assert 3 load_map return path = %r" % (a3,))
    say("[CENSUS] map assert ALL = %s" % ("OK" if ok else "MISMATCH"))
    return bool(ok)


# ---------------------------------------------------------------- capture plan
def _slab_key(rec):
    b = rec.get("bounds")
    if not b:
        return -1.0
    return (b["extent"]["x"] * 2.0) * (b["extent"]["y"] * 2.0)


def build_stations(rep):
    """Two stations, both derived from the census data of THIS run (never from a
    stale hard-coded coordinate). Returns (stations, why_not)."""
    mesh_rows = [r for r in rep.get("actors", [])
                 if r.get("mesh_path") and r.get("bounds")]
    if not mesh_rows:
        return [], "no static-mesh actor with a readable mesh path and bounds"
    ground = max(mesh_rows, key=_slab_key)
    gmin = ground["aabb_min"]
    gmax = ground["aabb_max"]
    gcx = (gmin["x"] + gmax["x"]) / 2.0
    gcy = (gmin["y"] + gmax["y"]) / 2.0
    gtop = gmax["z"]
    half_diag = 0.5 * math.hypot(gmax["x"] - gmin["x"], gmax["y"] - gmin["y"])
    bird_z = gtop + max(1500.0, 1.1 * half_diag)
    stations = [{
        "slug": "bird",
        "kind": "bird_eye",
        "basis": "largest ground slab %r (%s)" % (ground.get("label"), ground.get("mesh")),
        "loc": {"x": round(gcx, 1), "y": round(gcy, 1), "z": round(bird_z, 1)},
        "rot": {"pitch": -89.0, "yaw": 0.0, "roll": 0.0},
    }]

    starts = rep.get("playerstarts") or []
    ps = None
    for s in starts:
        if s.get("name") == "PlayerStart_0":
            ps = s
            break
    if ps is None and starts:
        ps = starts[0]
    if ps is not None:
        loc = ps.get("loc") or {}
        px, py = float(loc.get("x", 0.0)), float(loc.get("y", 0.0))
        inside = (gmin["x"] <= px <= gmax["x"]) and (gmin["y"] <= py <= gmax["y"])
        eye_z = (gtop if inside else float(loc.get("z", 0.0))) + EYE_HEIGHT_CM
        yaw = math.degrees(math.atan2(gcy - py, gcx - px))
        basis = "PlayerStart %r at (%s, %s); ground %s" % (
            ps.get("name"), round(px, 1), round(py, 1),
            "slab top" if inside else "not under slab, start z used")
    else:
        px, py = gcx, gcy
        eye_z = gtop + EYE_HEIGHT_CM
        yaw = 0.0
        basis = "no PlayerStart; ground-slab centre"
    stations.append({
        "slug": "eye",
        "kind": "player_eye",
        "basis": basis,
        "loc": {"x": round(px, 1), "y": round(py, 1), "z": round(eye_z, 1)},
        "rot": {"pitch": 0.0, "yaw": round(yaw, 1), "roll": 0.0},
    })
    return stations, None


# ---------------------------------------------------------------- capture run
_cap = {"active": False}


def _probe_capture():
    """What the capture route actually has in THIS build -- measured, not assumed."""
    import unreal
    probe = {}
    al = getattr(unreal, "AutomationLibrary", None)
    probe["AutomationLibrary"] = al is not None
    probe["take_high_res_screenshot"] = bool(
        al is not None and hasattr(al, "take_high_res_screenshot"))
    probe["register_slate_post_tick_callback"] = hasattr(
        unreal, "register_slate_post_tick_callback")
    probe["EditorPythonScripting"] = hasattr(unreal, "EditorPythonScripting")
    try:
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    except Exception as exc:
        ues = None
        probe["UnrealEditorSubsystem_error"] = repr(exc)
    probe["UnrealEditorSubsystem"] = ues is not None
    probe["set_level_viewport_camera_info"] = bool(
        ues is not None and hasattr(ues, "set_level_viewport_camera_info"))
    probe["get_level_viewport_camera_info"] = bool(
        ues is not None and hasattr(ues, "get_level_viewport_camera_info"))
    probe["all_required"] = all(probe[k] for k in (
        "take_high_res_screenshot", "register_slate_post_tick_callback",
        "EditorPythonScripting", "set_level_viewport_camera_info"))
    return probe


def _set_camera(ues, station):
    """Aim the primary level viewport. Rotator keywords only (see module docstring)."""
    import unreal
    loc = station["loc"]
    rot = station["rot"]
    ues.set_level_viewport_camera_info(
        unreal.Vector(loc["x"], loc["y"], loc["z"]),
        unreal.Rotator(pitch=rot["pitch"], yaw=rot["yaw"], roll=rot["roll"]))


def _read_camera(ues):
    """Read back the primary level viewport camera, or a record of why not."""
    try:
        got = ues.get_level_viewport_camera_info()
    except Exception as exc:
        return {"error": repr(exc)}
    vec, rot = _first_vector_and_rotator(got)
    if vec is None:
        return {"raw": repr(got)}
    return {"loc": _v3(vec), "rot": _r3(rot) if rot is not None else None}


def _harvest(prefix, dst):
    """Copy the newest stable PNG whose filename starts with `prefix`.

    take_high_res_screenshot writes into FPaths::ScreenShotDir(), not to a path the
    caller chooses (art_pass_park.py:940-950), so the frame is searched for where
    the engine actually put it. Newest = the LAST settle frame, which is the one
    whose exposure has converged; earlier frames are deliberately discarded.
    """
    now = time.time()
    best = None
    for base, _dirs, files in os.walk(SCREENSHOT_DIR):
        for fn in files:
            if not fn.lower().endswith(".png") or not fn.startswith(prefix):
                continue
            p = os.path.join(base, fn)
            try:
                t = os.path.getmtime(p)
                sz = os.path.getsize(p)
            except OSError:
                continue
            if now - t < WRITE_SETTLE_S or sz < 2000:
                continue
            if best is None or t > best[0]:
                best = (t, p, sz)
    if best is None:
        return None, "no stable PNG with prefix %r under %s" % (prefix, SCREENSHOT_DIR)
    try:
        with open(best[1], "rb") as fh:
            data = fh.read()
    except OSError as exc:
        return None, "read %s: %r" % (best[1], exc)
    if len(data) != best[2]:
        return None, "PNG still changing: %s" % best[1]
    try:
        with open(dst, "wb") as fh:
            fh.write(data)
    except OSError as exc:
        return None, "write %s: %r" % (dst, exc)
    return dst, None


def _finish_capture(reason):
    import unreal
    cap = _cap
    if not cap.get("active"):
        return
    cap["active"] = False
    say("[CENSUS] capture finishing: %s" % reason)
    # Anything not reached gets an explicit status, never a silent gap.
    finished = ("FRAME-SAVED", "NO-FRAME", "CAMERA-FAILED", "DEADLINE")
    for st in cap["stations"]:
        if st.get("status") not in finished:
            st["status"] = "NOT-REACHED"
    try:
        write_json(CAPTURE_JSON, {
            "ts": TS,
            "map": MAP,
            "reason": reason,
            "probe": cap.get("probe"),
            "stations": cap["stations"],
            "shots": [s.get("png") for s in cap["stations"] if s.get("png")],
            "elapsed_s": round(time.time() - cap["t0"], 2),
        })
        say("[CENSUS] capture ledger -> %s" % CAPTURE_JSON)
    except Exception as exc:
        say("[CENSUS] capture ledger write FAILED: %r" % (exc,))
    handle = cap.get("handle")
    if handle is not None:
        try:
            unreal.unregister_slate_post_tick_callback(handle)
        except Exception as exc:
            say("[CENSUS] unregister tick failed: %r" % (exc,))
    say("[CENSUS] DONE")
    close_log()
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as exc:
        say("[CENSUS] keep-alive release failed: %r" % (exc,))


def _tick(_delta):
    """One step per editor frame on the game thread -- the only place exposure
    actually advances between captures."""
    cap = _cap
    if not cap.get("active"):
        return
    if time.time() - cap["t0"] > CAPTURE_DEADLINE_S:
        for st in cap["stations"]:
            if st.get("status") in (None, "pending", "running"):
                st["status"] = "DEADLINE"
        _finish_capture("deadline %.0fs" % CAPTURE_DEADLINE_S)
        return
    if cap["i"] >= len(cap["stations"]):
        _finish_capture("complete")
        return
    import unreal
    ues = cap["ues"]
    st = cap["stations"][cap["i"]]
    warm = WARMUP_TICKS if cap["i"] == 0 else 0
    end = warm + SETTLE_FRAMES + DRAIN_TICKS

    if cap["f"] == 0:
        st["status"] = "running"
        say("[CENSUS] station %r camera -> loc=%s rot=%s (%s)"
            % (st["slug"], st["loc"], st["rot"], st.get("basis")))
        try:
            _set_camera(ues, st)
        except Exception as exc:
            st["status"] = "CAMERA-FAILED"
            st["error"] = "set camera: %r" % (exc,)
            say("[CENSUS] station %r CAMERA-FAILED: %r" % (st["slug"], exc))
            cap["i"] += 1
            cap["f"] = 0
            return
        back = _read_camera(ues)
        st["camera_readback"] = back
        if back and "loc" in back:
            d = math.sqrt(sum((float(back["loc"][k]) - float(st["loc"][k])) ** 2
                              for k in ("x", "y", "z")))
            st["camera_delta_cm"] = round(d, 2)
            say("[CENSUS] station %r camera read-back delta = %.2f cm"
                % (st["slug"], d))

    if warm <= cap["f"] < warm + SETTLE_FRAMES:
        name = "park_census_%s_%s_f%d" % (TS, st["slug"], cap["f"])
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(SHOT_W, SHOT_H, name)
            st.setdefault("requests", []).append(name)
        except Exception as exc:
            st["error"] = "take_high_res_screenshot: %r" % (exc,)
            say("[CENSUS] station %r screenshot FAILED: %r" % (st["slug"], exc))

    cap["f"] += 1
    if cap["f"] >= end:
        dst = os.path.join(SHOT_DIR, "park_census_%s_%s.png" % (TS, st["slug"]))
        prefix = "park_census_%s_%s_f" % (TS, st["slug"])
        if "give_up_at" not in st:
            # The drain ticks can pass in well under WRITE_SETTLE_S, so a write that
            # is still landing would read as NO-FRAME. Retry a bounded grace period
            # instead of calling a slow write a missing frame.
            st["give_up_at"] = time.time() + 4.0
        path, why = _harvest(prefix, dst)
        if path is None and time.time() < st["give_up_at"]:
            return                      # stay on this station; harvest next tick
        st["png"] = path
        st["status"] = "FRAME-SAVED" if path else "NO-FRAME"
        st["error"] = st.get("error") or why
        say("[CENSUS] station %r %s %s"
            % (st["slug"], st["status"], path or why))
        cap["i"] += 1
        cap["f"] = 0


def start_capture(rep):
    """Register the tick callback, or record why no capture is possible."""
    import unreal
    stations, why = build_stations(rep)
    cap = {"active": False, "stations": stations, "i": 0, "f": 0,
           "t0": time.time(), "probe": None, "handle": None, "ues": None}
    _cap.update(cap)          # the ledger must see the probe even when capture fails
    probe = _probe_capture()
    cap["probe"] = probe
    _cap["probe"] = probe
    say("[CENSUS] capture probe: %s" % json.dumps(probe))
    if why:
        for st in stations:
            st.setdefault("status", "NOT-REACHED")
        say("[CENSUS] capture NOT STARTED: %s" % why)
        return False
    if not probe["all_required"]:
        for st in stations:
            st["status"] = "NOT-REACHED"
        say("[CENSUS] capture NOT STARTED: required route missing from this build")
        return False
    cap["ues"] = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    for st in stations:
        st["status"] = "pending"
    _cap.update(cap)
    _cap["active"] = True
    say("[CENSUS] capture plan: %s" % " | ".join(
        "%s loc=%s" % (s["slug"], s["loc"]) for s in stations))
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    except Exception as exc:
        say("[CENSUS] keep-alive failed: %r" % (exc,))
        _cap["active"] = False
        return False
    try:
        handle = unreal.register_slate_post_tick_callback(_tick)
    except Exception as exc:
        say("[CENSUS] register_slate_post_tick_callback failed: %r" % (exc,))
        _cap["active"] = False
        try:
            unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        except Exception:
            pass
        return False
    _cap["handle"] = handle
    say("[CENSUS] capture tick callback registered; waiting for %d frames per station"
        % (SETTLE_FRAMES + DRAIN_TICKS))
    return True


# -------------------------------------------------------------------------- run
def run():
    import unreal
    open_log()
    # W23 COPY: the redirect of SHOT_DIR into this package means the directory does
    # not exist yet, and both stations failed with
    #   write ...\frames\park_census_..._bird.png: FileNotFoundError(2, ...)
    # after successfully harvesting the engine-written PNG. Create it up front.
    try:
        os.makedirs(SHOT_DIR, exist_ok=True)
    except OSError as exc:
        say("[CENSUS] shot dir create failed: %r" % (exc,))
    rep = {
        "script": "park_census.py",
        "ts": TS,
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "map_requested": MAP,
        "engine_version": None,
        "command_line": None,
        "load_map": {"called": False, "once": True, "return": None},
        "errors": [],
    }
    try:
        rep["engine_version"] = str(unreal.SystemLibrary.get_engine_version())
    except Exception as exc:
        rep["errors"].append("get_engine_version: %r" % (exc,))
    try:
        rep["command_line"] = str(unreal.SystemLibrary.get_command_line())
    except Exception as exc:
        rep["errors"].append("get_command_line: %r" % (exc,))
    say("[CENSUS] begin ts=%s engine=%s" % (TS, rep["engine_version"]))
    say("[CENSUS] command line: %s" % (rep["command_line"] or "")[:400])

    # ---- load the map ONCE (AGENTS.md section 3 trap 7) ----------------------
    loaded = None
    try:
        loaded = unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    except Exception as exc:
        rep["errors"].append("load_map: %r" % (exc,))
    rep["load_map"]["called"] = True
    rep["load_map"]["return"] = repr(loaded)
    if loaded is None:
        say("[CENSUS] FATAL: load_map(%r) returned None" % MAP)
        write_json(CENSUS_JSON, rep)
        close_log()
        return 2
    say("[CENSUS] load_map -> %r" % (loaded,))

    if not assert_map(rep, loaded):
        say("[CENSUS] FATAL: map identity mismatch -- refusing to census the wrong world")
        write_json(CENSUS_JSON, rep)
        close_log()
        return 3

    # ---- the census ----------------------------------------------------------
    records = census(rep)
    if records is None:
        say("[CENSUS] FATAL: %s" % rep.get("fatal"))
        write_json(CENSUS_JSON, rep)
        close_log()
        return 4
    write_json(CENSUS_JSON, rep)
    say("[CENSUS] census json -> %s" % CENSUS_JSON)

    # ---- two frames for the render gate -------------------------------------
    try:
        started = start_capture(rep)
    except Exception as exc:
        say("[CENSUS] capture start failed: %r" % (exc,))
        say("[CENSUS] trace: %s" % traceback.format_exc())
        started = False
    if not started:
        # No tick callback will fire; finish the run here so the editor exits.
        for st in _cap.get("stations") or []:
            if st.get("status") in (None, "pending"):
                st["status"] = "NOT-REACHED"
        write_json(CAPTURE_JSON, {
            "ts": TS, "map": MAP, "reason": "capture not started",
            "probe": _cap.get("probe"),
            "stations": _cap.get("stations") or [],
            "shots": [], "elapsed_s": 0.0,
        })
        say("[CENSUS] DONE (no capture)")
        close_log()
    return 0


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if dry_requested():
        print_plan()
        return 0
    try:
        import unreal  # noqa: F401 -- probe: outside the editor there is nothing to do
    except Exception as exc:
        print("park_census.py must run inside the Unreal editor "
              "(-ExecutePythonScript). import unreal failed: %r" % (exc,))
        print("Use --dry for a plan preview outside the editor.")
        return 2
    try:
        return run()
    except Exception as exc:
        print("park_census.py FATAL: %r" % (exc,))
        print(traceback.format_exc())
        fh = _log.get("fh")
        if fh is not None:
            try:
                fh.write("FATAL: %r\n%s\n" % (exc, traceback.format_exc()))
            except OSError:
                pass
        close_log()
        return 5


if __name__ == "__main__":
    sys.exit(main())
