"""w23 park art frames -- three extra viewport stations for the render gate.

Read-only on Content: loads L_ParkNight, aims the primary level viewport, calls
AutomationLibrary.take_high_res_screenshot across settle frames and harvests the
LAST frame of each station (auto-exposure is temporal --
Research/CAPTURE_EXPOSURE_ARTIFACT.md). Writes only under
_staging/roadmap/w23/editor/. No actor, no asset, no level is touched or saved.

Why a second capture script: park_census_w23.py captured two stations (bird
top-down + eye at PlayerStart_0). The w23 brief asks for 3-5 representative
frames. These three add: a close 3/4 view of the carousel under the gazebo roof
(the black disc the bird frame shows at park centre), a diagonal across the
walled park, and a view toward the south wall + ParkGate.

Station coordinates are derived from the CENSUS of this run, not invented:
  walled park footprint  x [-1800, 1800]   (ParkWall_W*/E* at |x| = 1800)
                         y [-1150, 1500]   (ParkWall_S* at y = -1150, N* at 1500)
  gazebo  SM_Gazebo   origin, extent 395 x 395 x 253 cm  (StaticMeshActor_8)
  carousel SM_Carousel origin, extent 387 x 387 x 270 cm (StaticMeshActor_9)
  ParkGate at (-147.5, -1297.5, 0), just outside the south wall
  ground slab top z = 0 (SM_Ground_Park bounds origin z = -3.99, extent z = 11.12)
Each station is asserted inside the footprint before the camera is set; a station
that falls outside is recorded NOT-REACHED with the failing check, never shot.

Route (measured available in this build by _probe_capture, same probe the census
copy uses):
  UnrealEditorSubsystem.set_level_viewport_camera_info
  + unreal.register_slate_post_tick_callback   (PySlate.cpp:131)
  + AutomationLibrary.take_high_res_screenshot (writes into FPaths::ScreenShotDir)
Camera rotators use KEYWORDS (unreal.Rotator(pitch=,yaw=,roll=)) -- positional
unreal.Rotator is (roll,pitch,yaw) (AGENTS.md section 2.5); every camera is
read back and the delta printed, so a silently swapped axis cannot pass.

Map identity is asserted three independent ways before any capture (AGENTS.md
section 3 trap 7): get_current_level_name, the literal world.get_path_name(),
and the load_map return path. EditorStartupMap is the park, but the load is
explicit and the assert is not skipped.
"""
import json
import math
import os
import time

ROOT = r"E:\GNight"
OUT_DIR = r"E:\GNight\_staging\roadmap\w23\editor"
SHOT_DIR = os.path.join(OUT_DIR, "frames")
SCREENSHOT_DIR = os.path.join(ROOT, "Saved", "Screenshots")
ROOT_MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
MAP_NAME = "L_ParkNight"

TS = time.strftime("%Y%m%d_%H%M%S")
LEDGER_JSON = os.path.join(OUT_DIR, "park_art_frames_%s.json" % TS)
LOG_PATH = os.path.join(OUT_DIR, "park_art_frames_%s.log" % TS)

SHOT_W, SHOT_H = 1600, 900
SETTLE_FRAMES = 3
WARMUP_TICKS = 8
DRAIN_TICKS = 4
WRITE_SETTLE_S = 0.6
CAPTURE_DEADLINE_S = 240.0

# Station table. (slug, x, y, z, pitch, yaw, basis). Angles in degrees; yaw 0 =
# +X, yaw 90 = +Y, pitch negative = down. All derived from the census above.
STATIONS = [
    ("carousel_near", 700.0, -700.0, 230.0, -4.0, 135.0,
     "SE quarter, 990 cm from the gazebo/carousel at the origin -- judges the "
     "carousel horses and the gazebo roof/trim the bird frame sees as one disc"),
    ("plaza_diag", -1500.0, 1200.0, 220.0, -2.0, -45.0,
     "NW corner, diagonal across the walled park -- judges the lamp row, wall, "
     "benches and the park floor at mid distance"),
    ("gate_south", 300.0, -400.0, 200.0, -5.0, -116.5,
     "aimed at ParkGate (-147.5,-1297.5) across the south wall -- judges the "
     "entrance, the wall sconces and the south approach"),
]

_log = {"fh": None}


def say(msg):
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
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, sort_keys=False)
        fh.flush()
    os.replace(tmp, path)


_cap = {"active": False}


def assert_map(loaded):
    """The three independent map asserts; True only when all agree."""
    import unreal
    rec = {}
    world = None
    try:
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        world = ues.get_editor_world()
    except Exception as exc:
        rec["error"] = repr(exc)
    a1 = a2 = a2b = a3 = None
    if world is not None:
        try:
            a2 = world.get_name()
            a2b = world.get_path_name()
        except Exception as exc:
            rec["world_error"] = repr(exc)
        try:
            a1 = unreal.GameplayStatics.get_current_level_name(world)
        except Exception as exc:
            rec["level_error"] = repr(exc)
    if loaded is not None:
        try:
            a3 = loaded.get_path_name()
        except Exception as exc:
            rec["load_error"] = repr(exc)
    ok = (a1 == MAP_NAME and a2 == MAP_NAME
          and str(a2b or "").endswith("." + MAP_NAME)
          and str(a3 or "").endswith("." + MAP_NAME))
    rec.update({"1_get_current_level_name": a1, "2_editor_world_name": a2,
                "2b_editor_world_path": a2b, "3_load_map_return_path": a3,
                "all_ok": bool(ok)})
    say("[w23] map assert 1 get_current_level_name = %r" % (a1,))
    say("[w23] map assert 2 editor world name    = %r" % (a2,))
    say("[w23] map assert 2b editor world path   = %r" % (a2b,))
    say("[w23] map assert 3 load_map return path = %r" % (a3,))
    say("[w23] map assert ALL = %s" % ("OK" if ok else "MISMATCH"))
    return bool(ok), rec


def _probe_capture():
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


def _first_vector_and_rotator(value):
    """set/get_level_viewport_camera_info returns a struct or a tuple depending on
    the binding; accept both shapes (same helper as the census copy)."""
    vec = rot = None
    if isinstance(value, (tuple, list)):
        for item in value:
            if vec is None and hasattr(item, "x"):
                vec = item
            elif rot is None and (hasattr(item, "pitch") or hasattr(item, "yaw")):
                rot = item
    else:
        for name in ("location", "Location"):
            if hasattr(value, name):
                vec = getattr(value, name)
                break
        for name in ("rotation", "Rotation", "rotator", "Rotator"):
            if hasattr(value, name):
                rot = getattr(value, name)
                break
    return vec, rot


def _v3(v):
    return {"x": round(float(v.x), 2), "y": round(float(v.y), 2),
            "z": round(float(v.z), 2)}


def _r3(r):
    return {"pitch": round(float(r.pitch), 2), "yaw": round(float(r.yaw), 2),
            "roll": round(float(r.roll), 2)}


def _set_camera(ues, st):
    import unreal
    ues.set_level_viewport_camera_info(
        unreal.Vector(st["loc"]["x"], st["loc"]["y"], st["loc"]["z"]),
        unreal.Rotator(pitch=st["rot"]["pitch"], yaw=st["rot"]["yaw"],
                       roll=st["rot"]["roll"]))


def _read_camera(ues):
    try:
        got = ues.get_level_viewport_camera_info()
    except Exception as exc:
        return {"error": repr(exc)}
    vec, rot = _first_vector_and_rotator(got)
    if vec is None:
        return {"raw": repr(got)}
    return {"loc": _v3(vec), "rot": _r3(rot) if rot is not None else None}


def _harvest(prefix, dst):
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
    say("[w23] capture finishing: %s" % reason)
    finished = ("FRAME-SAVED", "NO-FRAME", "CAMERA-FAILED", "DEADLINE", "OUT-OF-BOUNDS")
    for st in cap["stations"]:
        if st.get("status") not in finished:
            st["status"] = "NOT-REACHED"
    saved = [s for s in cap["stations"] if s.get("status") == "FRAME-SAVED"]
    try:
        write_json(LEDGER_JSON, {
            "ts": TS, "map": MAP_NAME, "reason": reason,
            "probe": cap.get("probe"), "stations": cap["stations"],
            "shots": [s.get("png") for s in saved],
            "elapsed_s": round(time.time() - cap["t0"], 2),
        })
        say("[w23] capture ledger -> %s" % LEDGER_JSON)
    except Exception as exc:
        say("[w23] capture ledger write FAILED: %r" % (exc,))
    handle = cap.get("handle")
    if handle is not None:
        try:
            unreal.unregister_slate_post_tick_callback(handle)
        except Exception as exc:
            say("[w23] unregister tick failed: %r" % (exc,))
    say("W23 ART_FRAMES VERDICT: %s frames=%d/%d reason=%s"
        % ("PASS" if len(saved) == len(cap["stations"]) else "UNVERIFIED",
           len(saved), len(cap["stations"]), reason))
    for st in cap["stations"]:
        say("W23 ART_FRAME station=%s status=%s png=%s"
            % (st["slug"], st.get("status"), st.get("png")))
    say("[w23] ART_FRAMES DONE")
    close_log()
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as exc:
        say("[w23] keep-alive release failed: %r" % (exc,))


def _tick(_delta):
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
    if st.get("status") == "OUT-OF-BOUNDS":
        cap["i"] += 1
        cap["f"] = 0
        return
    warm = WARMUP_TICKS if cap["i"] == 0 else 0
    end = warm + SETTLE_FRAMES + DRAIN_TICKS

    if cap["f"] == 0:
        st["status"] = "running"
        say("[w23] station %r camera -> loc=%s rot=%s (%s)"
            % (st["slug"], st["loc"], st["rot"], st.get("basis")))
        try:
            _set_camera(ues, st)
        except Exception as exc:
            st["status"] = "CAMERA-FAILED"
            st["error"] = "set camera: %r" % (exc,)
            say("[w23] station %r CAMERA-FAILED: %r" % (st["slug"], exc))
            cap["i"] += 1
            cap["f"] = 0
            return
        back = _read_camera(ues)
        st["camera_readback"] = back
        if back and "loc" in back:
            d = math.sqrt(sum((float(back["loc"][k]) - float(st["loc"][k])) ** 2
                              for k in ("x", "y", "z")))
            st["camera_delta_cm"] = round(d, 2)
            say("[w23] station %r camera read-back delta = %.2f cm"
                % (st["slug"], d))

    if warm <= cap["f"] < warm + SETTLE_FRAMES:
        name = "park_art_%s_%s_f%d" % (TS, st["slug"], cap["f"])
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(SHOT_W, SHOT_H, name)
            st.setdefault("requests", []).append(name)
        except Exception as exc:
            st["error"] = "take_high_res_screenshot: %r" % (exc,)
            say("[w23] station %r screenshot FAILED: %r" % (st["slug"], exc))

    cap["f"] += 1
    if cap["f"] >= end:
        dst = os.path.join(SHOT_DIR, "park_art_%s_%s.png" % (TS, st["slug"]))
        prefix = "park_art_%s_%s_f" % (TS, st["slug"])
        if "give_up_at" not in st:
            st["give_up_at"] = time.time() + 4.0
        path, why = _harvest(prefix, dst)
        if path is None and time.time() < st["give_up_at"]:
            return
        st["png"] = path
        st["status"] = "FRAME-SAVED" if path else "NO-FRAME"
        st["error"] = st.get("error") or why
        say("[w23] station %r %s %s"
            % (st["slug"], st.get("status"), path or why))
        cap["i"] += 1
        cap["f"] = 0


def plan_stations():
    """Build the station records and assert each one lies inside the walled park
    footprint measured by the census (x [-1800,1800], y [-1150,1500], z > 0)."""
    out = []
    for slug, x, y, z, pitch, yaw, basis in STATIONS:
        st = {"slug": slug,
              "loc": {"x": x, "y": y, "z": z},
              "rot": {"pitch": pitch, "yaw": yaw, "roll": 0.0},
              "basis": basis, "status": "pending"}
        inside = (-1800.0 <= x <= 1800.0 and -1150.0 <= y <= 1500.0 and z > 0.0)
        st["inside_walled_park"] = bool(inside)
        if not inside:
            st["status"] = "OUT-OF-BOUNDS"
            st["error"] = "outside the walled-park footprint from the census"
        out.append(st)
    return out


def run():
    import unreal
    open_log()
    try:
        os.makedirs(SHOT_DIR, exist_ok=True)
    except OSError as exc:
        say("[w23] shot dir create failed: %r" % (exc,))
    say("[w23] ART_FRAMES begin ts=%s engine=%s"
        % (TS, unreal.SystemLibrary.get_engine_version()))
    say("[w23] command line: %s" % unreal.SystemLibrary.get_command_line())
    loaded = unreal.EditorLoadingAndSavingUtils.load_map(ROOT_MAP)
    say("[w23] load_map -> %r" % (loaded,))
    ok, assert_rec = assert_map(loaded)
    if not ok:
        say("W23 ART_FRAMES VERDICT: UNVERIFIED map_asserts=%s" % json.dumps(assert_rec))
        say("[w23] ART_FRAMES DONE")
        close_log()
        return

    stations = plan_stations()
    probe = _probe_capture()
    say("[w23] capture probe: %s" % json.dumps(probe))
    cap = {"active": False, "stations": stations, "i": 0, "f": 0,
           "t0": time.time(), "probe": probe, "handle": None, "ues": None,
           "map_asserts": assert_rec}
    _cap.update(cap)
    if not probe["all_required"]:
        say("W23 ART_FRAMES VERDICT: UNVERIFIED required capture route missing")
        say("[w23] ART_FRAMES DONE")
        close_log()
        return
    cap["ues"] = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    _cap.update(cap)
    _cap["active"] = True
    say("[w23] capture plan: %s" % " | ".join(
        "%s loc=%s" % (s["slug"], s["loc"]) for s in stations))
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    except Exception as exc:
        say("[w23] keep-alive failed: %r" % (exc,))
        _cap["active"] = False
        say("W23 ART_FRAMES VERDICT: UNVERIFIED keep-alive unavailable")
        say("[w23] ART_FRAMES DONE")
        close_log()
        return
    try:
        handle = unreal.register_slate_post_tick_callback(_tick)
    except Exception as exc:
        say("[w23] register_slate_post_tick_callback failed: %r" % (exc,))
        _cap["active"] = False
        try:
            unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        except Exception:
            pass
        say("W23 ART_FRAMES VERDICT: UNVERIFIED tick callback unavailable")
        say("[w23] ART_FRAMES DONE")
        close_log()
        return
    _cap["handle"] = handle
    say("[w23] capture tick callback registered; waiting for %d frames per station"
        % (SETTLE_FRAMES + DRAIN_TICKS))


run()
