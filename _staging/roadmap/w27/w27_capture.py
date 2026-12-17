"""w27 capture -- post-fix RHI frames for the render gate.

Read-only on Content: loads ONE map (env W27_CAPTURE_MAP, default L_ParkNight),
aims the primary level viewport at a fixed station list, calls
AutomationLibrary.take_high_res_screenshot across settle requests (6 requests,
0.4 s apart -- auto-exposure is temporal, Research/CAPTURE_EXPOSURE_ARTIFACT.md)
and harvests the LAST stable frame of each station.  Writes only under
_staging/roadmap/w27/ (ledger + log + frames/) and Saved/Screenshots (engine
side).  No actor, no asset, no level is saved.

Stations (all cameras derived from w19/w23 ledgers, not invented):
  L_FactoryNight  playerstart           (2100,-2100,340) yaw 0    -- w19/w25 AFTER camera
                  playerstart_down      same position, pitch -25
                  playerstart_down_floor_hidden
                                        same camera as playerstart_down, actor
                                        SM_FactoryFloor temporarily hidden in the
                                        editor (floor ablation: what is behind the
                                        flat-grey plane?)
  L_HomeDawn      playerstart           (700,400,482) yaw -142.1 -- w19/w25 AFTER camera
  L_ParkNight     playerstart           (0,-1000,243.1) yaw 90  -- w19 AFTER camera
                  carousel_near         w23 station (700,-700,230) pitch -4 yaw 135
                  plaza_diag            w23 station (-1500,1200,220) pitch -2 yaw -45
                  gate_south            w23 station (300,-400,200) pitch -5 yaw -116.5
  L_TowerNight    playerstart           (300,350,140) yaw -131 -- w19 AFTER camera
                  (added 2026-12-17 for the w27_mobility_fix re-capture)

Route (the w23-proven route, measured available in this build):
  UnrealEditorSubsystem.set_level_viewport_camera_info
  + unreal.register_slate_post_tick_callback
  + AutomationLibrary.take_high_res_screenshot
  + EditorPythonScripting.set_keep_python_script_alive
Camera rotators use KEYWORDS (unreal.Rotator(pitch=,yaw=,roll=)); every camera is
read back and the delta printed, so a silently swapped axis cannot pass.
Map identity is asserted three independent ways before any capture.
"""
import json
import math
import os
import time

ROOT = r"E:\GNight"
OUT_DIR = r"E:\GNight\_staging\roadmap\w27"
FRAMES_DIR = os.path.join(OUT_DIR, "frames")
SCREENSHOT_DIR = os.path.join(ROOT, "Saved", "Screenshots")
MAP_NAME = (os.environ.get("W27_CAPTURE_MAP") or "L_ParkNight").strip()
ROOT_MAP = "/Game/GrandpaNight/Maps/" + MAP_NAME

TS = time.strftime("%Y%m%d_%H%M%S")
LEDGER_JSON = os.path.join(OUT_DIR, "capture_%s_%s.json" % (MAP_NAME, TS))
LATEST_JSON = os.path.join(OUT_DIR, "capture_%s_latest.json" % MAP_NAME)
LOG_PATH = os.path.join(OUT_DIR, "capture_%s_%s.log" % (MAP_NAME, TS))

SHOT_W, SHOT_H = 1600, 900
SETTLE_REQUESTS = 6
SETTLE_SPACING_S = 0.4
WARMUP_TICKS = 8
WRITE_SETTLE_S = 0.8
HARVEST_WAIT_S = 20.0
CAPTURE_DEADLINE_S = 300.0

# (slug, x, y, z, pitch, yaw, basis[, opts])
STATIONS_BY_MAP = {
    "L_FactoryNight": [
        ("playerstart", 2100.0, -2100.0, 340.0, 0.0, 0.0,
         "PlayerStart_0 PS_Ignat (2100,-2100,200) + eye 140, yaw 0 -- same camera as the w19/w25 AFTER frame"),
        ("playerstart_down", 2100.0, -2100.0, 340.0, -25.0, 0.0,
         "same position, pitched -25 deg down toward the floor in front of the spawn"),
        ("playerstart_down_floor_hidden", 2100.0, -2100.0, 340.0, -25.0, 0.0,
         "same camera as playerstart_down, actor SM_FactoryFloor temporarily hidden in editor (floor ablation)",
         {"hide_labels": ["SM_FactoryFloor"]}),
    ],
    "L_HomeDawn": [
        ("playerstart", 700.0, 400.0, 482.0, 0.0, -142.1,
         "PlayerStart_0 PlayerStart_Home (700,400,342) + eye 140, yaw -142.1 -- same camera as the w19/w25 AFTER frame"),
    ],
    "L_ParkNight": [
        ("playerstart", 0.0, -1000.0, 243.1, 0.0, 90.0,
         "PlayerStart_0 PS_Ignat (0,-1000,103.1) + eye 140, yaw 90 -- same camera as the w19 AFTER frame"),
        ("carousel_near", 700.0, -700.0, 230.0, -4.0, 135.0,
         "w23 station: SE quarter, 990 cm from the gazebo/carousel at the origin"),
        ("plaza_diag", -1500.0, 1200.0, 220.0, -2.0, -45.0,
         "w23 station: NW corner, diagonal across the walled park"),
        ("gate_south", 300.0, -400.0, 200.0, -5.0, -116.5,
         "w23 station: aimed at ParkGate (-147.5,-1297.5) across the south wall"),
    ],
    "L_TowerNight": [
        ("playerstart", 300.0, 350.0, 140.0, 0.0, -131.0,
         "PlayerStart_0 (300,350,0) + eye 140, yaw -131 -- same camera as the w19 AFTER frame (level_frames_L_TowerNight.json)"),
    ],
}

_log: dict = {"fh": None}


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
        except Exception as exc:  # logging must never kill the run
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


_cap: dict = {"active": False}


def assert_map(loaded):
    """Three independent map asserts; True only when all agree."""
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
    say("[w27] map assert 1 get_current_level_name = %r" % (a1,))
    say("[w27] map assert 2 editor world name    = %r" % (a2,))
    say("[w27] map assert 2b editor world path   = %r" % (a2b,))
    say("[w27] map assert 3 load_map return path = %r" % (a3,))
    say("[w27] map assert ALL = %s" % ("OK" if ok else "MISMATCH"))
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


def _find_actor_by_label(label):
    import unreal
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors():
        try:
            if a.get_actor_label() == label:
                return a
        except Exception:
            pass
        try:
            if a.get_name() == label:
                return a
        except Exception:
            pass
    return None


def _apply_hide(st, hide):
    """Hide (hide=True) or restore the actors in st['hide_labels'].

    Primary route: AActor.set_is_temporarily_hidden_in_editor (Actor.h:2627,
    UFUNCTION BlueprintCallable -- the editor viewport's own eye toggle).
    Fallback: StaticMeshComponent.set_visibility.  Records route + read-back so
    a failed ablation is visible in the ledger, never silent.
    """
    res = {"hide": bool(hide), "ok": True, "labels": []}
    for label in st.get("hide_labels", []):
        rec = {"label": label, "ok": False, "route": None}
        actor = _find_actor_by_label(label)
        rec["found"] = actor is not None
        if actor is not None:
            try:
                rec["actor_name"] = str(actor.get_name())
            except Exception:
                pass
            if hasattr(actor, "set_is_temporarily_hidden_in_editor"):
                try:
                    actor.set_is_temporarily_hidden_in_editor(bool(hide))
                    rec["route"] = "actor.set_is_temporarily_hidden_in_editor"
                    if hasattr(actor, "is_temporarily_hidden_in_editor"):
                        try:
                            rec["readback_is_temporarily_hidden_in_editor"] = bool(
                                actor.is_temporarily_hidden_in_editor(False))
                        except Exception as exc:
                            rec["readback_error"] = repr(exc)
                    rec["ok"] = True
                except Exception as exc:
                    rec["tdi_error"] = repr(exc)
            if not rec["ok"]:
                comp = None
                try:
                    comp = actor.get_editor_property("static_mesh_component")
                except Exception as exc:
                    rec["comp_prop_error"] = repr(exc)
                if comp is not None and hasattr(comp, "set_visibility"):
                    try:
                        comp.set_visibility(not bool(hide), False)
                        rec["route"] = "component.set_visibility"
                        try:
                            rec["readback_visible"] = bool(
                                comp.get_editor_property("visible"))
                        except Exception as exc:
                            rec["readback_error"] = repr(exc)
                        rec["ok"] = True
                    except Exception as exc:
                        rec["vis_error"] = repr(exc)
        if not rec["ok"]:
            res["ok"] = False
        res["labels"].append(rec)
    return res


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
        return None, None, "no stable PNG with prefix %r under %s" % (prefix, SCREENSHOT_DIR)
    try:
        with open(best[1], "rb") as fh:
            data = fh.read()
    except OSError as exc:
        return None, None, "read %s: %r" % (best[1], exc)
    if len(data) != best[2]:
        return None, None, "PNG still changing: %s" % best[1]
    try:
        with open(dst, "wb") as fh:
            fh.write(data)
    except OSError as exc:
        return None, None, "write %s: %r" % (dst, exc)
    return dst, best[1], None


def _ledger(cap, reason):
    saved = [s for s in cap["stations"] if s.get("status") == "FRAME-SAVED"]
    verdict = "PASS" if len(saved) == len(cap["stations"]) and cap.get("map_ok") else "UNVERIFIED"
    return {
        "ts": TS, "map": MAP_NAME, "reason": reason,
        "verdict": verdict, "ok": verdict == "PASS",
        "frames_saved": len(saved), "frames_total": len(cap["stations"]),
        "map_asserts": cap.get("map_asserts"), "probe": cap.get("probe"),
        "editor_pid": os.getpid(),
        "engine_version": cap.get("engine_version"),
        "command_line": cap.get("command_line"),
        "rhi_mode": cap.get("rhi_mode"),
        "shot_w": SHOT_W, "shot_h": SHOT_H,
        "settle_requests": SETTLE_REQUESTS, "settle_spacing_s": SETTLE_SPACING_S,
        "stations": cap["stations"],
        "shots": [s.get("png") for s in saved],
        "elapsed_s": round(time.time() - cap["t0"], 2),
    }


def _finish_capture(reason):
    import unreal
    cap = _cap
    if not cap.get("active"):
        return
    cap["active"] = False
    say("[w27] capture finishing: %s" % reason)
    finished = ("FRAME-SAVED", "NO-FRAME", "CAMERA-FAILED", "DEADLINE")
    for st in cap["stations"]:
        if st.get("status") not in finished:
            st["status"] = "NOT-REACHED"
        if st.get("hide_labels") and st.get("hide") and not st.get("restore"):
            try:
                st["restore"] = _apply_hide(st, False)
            except Exception as exc:
                st["restore_error"] = repr(exc)
    led = _ledger(cap, reason)
    try:
        write_json(LEDGER_JSON, led)
        write_json(LATEST_JSON, led)
        say("[w27] capture ledger -> %s" % LEDGER_JSON)
    except Exception as exc:
        say("[w27] capture ledger write FAILED: %r" % (exc,))
    handle = cap.get("handle")
    if handle is not None:
        try:
            unreal.unregister_slate_post_tick_callback(handle)
        except Exception as exc:
            say("[w27] unregister tick failed: %r" % (exc,))
    say("W27 CAPTURE VERDICT: %s frames=%d/%d map=%s reason=%s"
        % (led["verdict"], led["frames_saved"], led["frames_total"], MAP_NAME, reason))
    for st in cap["stations"]:
        say("W27 CAPTURE FRAME station=%s status=%s png=%s"
            % (st["slug"], st.get("status"), st.get("png")))
    say("[w27] W27CAPTURE DONE ok=%d map=%s json=%s verdict=%s frames=%d/%d"
        % (1 if led["ok"] else 0, MAP_NAME, LEDGER_JSON, led["verdict"],
           led["frames_saved"], led["frames_total"]))
    close_log()
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as exc:
        say("[w27] keep-alive release failed: %r" % (exc,))


def _station_start(st, ues, cap):
    st["status"] = "running"
    if st.get("hide_labels"):
        st["hide"] = _apply_hide(st, True)
        say("[w27] station %r HIDE %s" % (st["slug"], json.dumps(st["hide"])))
    say("[w27] station %r camera -> loc=%s rot=%s (%s)"
        % (st["slug"], st["loc"], st["rot"], st.get("basis")))
    try:
        _set_camera(ues, st)
    except Exception as exc:
        st["status"] = "CAMERA-FAILED"
        st["error"] = "set camera: %r" % (exc,)
        say("[w27] station %r CAMERA-FAILED: %r" % (st["slug"], exc))
        if st.get("hide_labels") and st.get("hide"):
            st["restore"] = _apply_hide(st, False)
        st["phase"] = "done"
        cap["i"] += 1
        return
    back = _read_camera(ues)
    st["camera_readback"] = back
    if back and "loc" in back:
        d = math.sqrt(sum((float(back["loc"][k]) - float(st["loc"][k])) ** 2
                          for k in ("x", "y", "z")))
        st["camera_delta_cm"] = round(d, 2)
        say("[w27] station %r camera read-back delta = %.2f cm" % (st["slug"], d))
    st["phase"] = "warm"
    st["warm"] = WARMUP_TICKS


def _tick(_delta):
    cap = _cap
    if not cap.get("active"):
        return
    try:
        _tick_body(cap)
    except Exception as exc:
        say("[w27] tick exception: %r" % (exc,))
        cap["tick_error"] = repr(exc)
        _finish_capture("tick exception")


def _tick_body(cap):
    import unreal
    now = time.time()
    if now - cap["t0"] > CAPTURE_DEADLINE_S:
        for st in cap["stations"]:
            if st.get("status") in (None, "pending", "running"):
                st["status"] = "DEADLINE"
        _finish_capture("deadline %.0fs" % CAPTURE_DEADLINE_S)
        return
    if cap["i"] >= len(cap["stations"]):
        _finish_capture("complete")
        return
    ues = cap["ues"]
    st = cap["stations"][cap["i"]]
    phase = st.get("phase")
    if phase is None:
        _station_start(st, ues, cap)
        return
    if phase == "warm":
        st["warm"] -= 1
        if st["warm"] <= 0:
            st["phase"] = "req"
            st["req"] = 0
            st["next_t"] = time.time()
        return
    if phase == "req":
        if now < st["next_t"]:
            return
        name = "%s_%s_f%d" % (cap["name_tag"], st["slug"], st["req"])
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(SHOT_W, SHOT_H, name)
        except Exception as exc:
            st["error"] = "take_high_res_screenshot: %r" % (exc,)
            say("[w27] station %r screenshot FAILED: %r" % (st["slug"], exc))
        st.setdefault("requests", []).append(name)
        st["req"] += 1
        st["last_req_t"] = time.time()
        if st["req"] >= SETTLE_REQUESTS:
            st["phase"] = "harvest"
            st["give_up_at"] = st["last_req_t"] + HARVEST_WAIT_S
        else:
            st["next_t"] = st["last_req_t"] + SETTLE_SPACING_S
        return
    if phase == "harvest":
        prefix = "%s_%s_f" % (cap["name_tag"], st["slug"])
        dst = os.path.join(FRAMES_DIR, "w27_%s_%s.png" % (MAP_NAME, st["slug"]))
        path, src, why = _harvest(prefix, dst)
        if path is None:
            if time.time() < st["give_up_at"]:
                return
            st["status"] = "NO-FRAME"
            st["error"] = st.get("error") or why
        else:
            st["status"] = "FRAME-SAVED"
            st["png"] = path
            st["source_png"] = src
        if st.get("hide_labels") and st.get("hide"):
            st["restore"] = _apply_hide(st, False)
            say("[w27] station %r RESTORE %s" % (st["slug"], json.dumps(st["restore"])))
        say("[w27] station %r %s png=%s src=%s"
            % (st["slug"], st["status"], st.get("png"), st.get("source_png")))
        st["phase"] = "done"
        cap["i"] += 1
        cap["f"] = 0
        return


def plan_stations():
    out = []
    for row in STATIONS_BY_MAP.get(MAP_NAME, []):
        slug, x, y, z, pitch, yaw, basis = row[:7]
        opts = row[7] if len(row) > 7 else {}
        st = {"slug": slug,
              "loc": {"x": float(x), "y": float(y), "z": float(z)},
              "rot": {"pitch": float(pitch), "yaw": float(yaw), "roll": 0.0},
              "basis": basis, "status": "pending", "phase": None}
        if opts.get("hide_labels"):
            st["hide_labels"] = list(opts["hide_labels"])
        out.append(st)
    return out


def run():
    import unreal
    open_log()
    try:
        os.makedirs(FRAMES_DIR, exist_ok=True)
    except OSError as exc:
        say("[w27] frames dir create failed: %r" % (exc,))
    engine = ""
    cmdline = ""
    try:
        engine = unreal.SystemLibrary.get_engine_version()
    except Exception:
        pass
    try:
        cmdline = unreal.SystemLibrary.get_command_line()
    except Exception:
        pass
    rhi_mode = "nullrhi" if "-nullrhi" in cmdline.lower() else "rhi"
    name_tag = "w27cap_%s_%s" % (MAP_NAME, TS)
    say("[w27] CAPTURE begin map=%s ts=%s engine=%s rhi_mode=%s pid=%d"
        % (MAP_NAME, TS, engine, rhi_mode, os.getpid()))
    if MAP_NAME not in STATIONS_BY_MAP:
        say("W27 CAPTURE VERDICT: UNVERIFIED unknown map %r" % (MAP_NAME,))
        say("[w27] W27CAPTURE DONE ok=0 map=%s json=none verdict=UNVERIFIED frames=0/0"
            % (MAP_NAME,))
        close_log()
        return
    loaded = unreal.EditorLoadingAndSavingUtils.load_map(ROOT_MAP)
    say("[w27] load_map(%s) -> %r" % (ROOT_MAP, loaded))
    ok, assert_rec = assert_map(loaded)
    if not ok:
        say("W27 CAPTURE VERDICT: UNVERIFIED map_asserts=%s" % json.dumps(assert_rec))
        say("[w27] W27CAPTURE DONE ok=0 map=%s json=none verdict=UNVERIFIED frames=0/0"
            % (MAP_NAME,))
        close_log()
        return

    stations = plan_stations()
    probe = _probe_capture()
    say("[w27] capture probe: %s" % json.dumps(probe))
    cap = {"active": False, "stations": stations, "i": 0, "f": 0,
           "t0": time.time(), "probe": probe, "handle": None, "ues": None,
           "map_asserts": assert_rec, "map_ok": True, "name_tag": name_tag,
           "engine_version": engine, "command_line": cmdline, "rhi_mode": rhi_mode}
    _cap.update(cap)
    if not probe["all_required"]:
        say("W27 CAPTURE VERDICT: UNVERIFIED required capture route missing")
        say("[w27] W27CAPTURE DONE ok=0 map=%s json=none verdict=UNVERIFIED frames=0/0"
            % (MAP_NAME,))
        close_log()
        return
    cap["ues"] = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    _cap.update(cap)
    _cap["active"] = True
    say("[w27] capture plan: %s" % " | ".join(
        "%s loc=%s" % (s["slug"], s["loc"]) for s in stations))
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    except Exception as exc:
        say("[w27] keep-alive failed: %r" % (exc,))
        _cap["active"] = False
        say("W27 CAPTURE VERDICT: UNVERIFIED keep-alive unavailable")
        say("[w27] W27CAPTURE DONE ok=0 map=%s json=none verdict=UNVERIFIED frames=0/0"
            % (MAP_NAME,))
        close_log()
        return
    try:
        handle = unreal.register_slate_post_tick_callback(_tick)
    except Exception as exc:
        say("[w27] register_slate_post_tick_callback failed: %r" % (exc,))
        _cap["active"] = False
        try:
            unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        except Exception:
            pass
        say("W27 CAPTURE VERDICT: UNVERIFIED tick callback unavailable")
        say("[w27] W27CAPTURE DONE ok=0 map=%s json=none verdict=UNVERIFIED frames=0/0"
            % (MAP_NAME,))
        close_log()
        return
    _cap["handle"] = handle
    say("[w27] capture tick callback registered; %d stations, %d settle requests %.2fs apart"
        % (len(stations), SETTLE_REQUESTS, SETTLE_SPACING_S))


run()
