# W41 JOB 1 eyes-gate, revision 4 — ARE THE 11 LAMPS UPRIGHT AND MOUNTED?
#
# Run through the file-driven REPL (_staging/gnq_bootstrap.py): copy to
# E:\GNight\_staging\gnq\cmd_004.py and the live editor executes it on the next tick.
# Read-only: nothing is written to the level.
#
# WHAT REVISION 3 MEASURED AND WHY THIS ONE DIFFERS
#
#  A. THE CAPTURE PATH. `unreal.AutomationLibrary.take_high_res_screenshot(W, H, path)`
#     DOES NOT WRITE TO `path`. Revision 3 passed an absolute path and produced ZERO files
#     anywhere on disk -- not in the target dir, not in Saved/Screenshots, not as a
#     double-extension -- and the engine logged no rejection either: total silence. The
#     project's own working rig passes a BARE NAME
#     (_staging/build/art_pass_park.py:1018-1019 `"parkaaa_%s_f%d" % (label, f)`) and then
#     HARVESTS the PNG out of FPaths::ScreenShotDir() by walking the tree
#     (:889 SCREENSHOT_DIR, :1032 os.walk, :1041 requires size > 2000). Its comment at
#     :936-938 states the constraint outright. The measured ScreenShotDir on this build is
#     E:\GNight\Saved\Screenshots\WindowsEditor\ (one PNG there, 03.10.2026).
#     So: request with a bare unique name, then harvest by prefix and COPY.
#     art_pass_park.py:1012-1014 also records why the name must be unique per request:
#     a fixed name makes every capture overwrite the previous one, "which produced four
#     byte-identical captures".
#
#  B. THE PHASE MACHINE. Revision 3 logged `shot requested 00_plaza_wide_from_south` NINE
#     times inside one draw frame (log 3191-3199, frame [56], 17.35.57.314 -> .542) and then
#     skipped station 01 entirely, ending at `requested=17` for 9 stations. Slate post-tick
#     callbacks can fire many times between draws (delta_s ~0.025), so a state machine gated
#     on accumulated WALL TIME is not tick-stable here. This revision gates on the NUMBER OF
#     TICKS and hard-caps requests per station, so surplus ticks cannot multiply or skip a
#     station.
#
#  C. THE CAMERA. `ULevelEditorSubsystem::SetLevelViewportCameraInfo` is `(FVector, FRotator,
#     FName ViewportConfigKey)` with NO default (C:\Users\Ignat\UE5.8\...\LevelEditorSubsystem.h),
#     so the two-argument subsystem form rides on a TypeError -- measured, once per tick, and it
#     is also what w9_cloth_shot.py:50 and homecol_shot2.py:65 did. The two-argument
#     `unreal.EditorLevelLibrary.set_level_viewport_camera_info` is the form that works
#     (art_pass_park.py:1001) and revision 3 confirmed `cam_api=EditorLevelLibrary`.
#     The read-back needs the key: `get_level_viewport_camera_info(viewport_config_key)`.
#
#  D. EACH REGISTRATION UNREGISTERS THE PREVIOUS ONE. The handle is kept on the `unreal`
#     module, so re-running this file (or editing it while it is armed) can never leave a
#     second callback placing a camera against the first.
#
# Actor discovery is BY CLASS, not by label prefix. Revision 3 measured why that matters:
# the park's two starts are labelled `PS_Ignat` and `PlayerStart_PIEGate` while their OBJECT
# names are PlayerStart_0 / PlayerStart_1 -- a `PlayerStart_N` label pattern sees neither, and
# that is precisely how W18's "PlayerStart count 0" happened.

import os
import time

import unreal

TAG = "[W41LAMP4]"
OUT = r"E:/GNight/Research/evidence/lamp_w41/"
SHOT_DIR = r"E:/GNight/Saved/Screenshots"
PREFIX = "lamp41_"
LEVEL = "/Game/GrandpaNight/Maps/L_ParkNight"
EYE = 150.0
BOOT_TICKS = 20
WARM_TICKS = 10
SHOT_TICKS = 3          # capture on three successive ticks, harvest the newest
WRITE_SETTLE_S = 1.0    # a PNG younger than this is still being written
MAX_TICKS = 6000
HEARTBEAT = 40

# name, camera location, yaw, pitch
SHOTS = [
    ("00_plaza_wide_from_south", unreal.Vector(2600.0, -400.0, 900.0), 171.2, -12.9),
    ("01_plaza_ne_from_outside", unreal.Vector(2200.0, 2200.0, 700.0), -135.0, -11.6),
    ("02_plaza_ne_close", unreal.Vector(1600.0, 1600.0, 300.0), -135.0, 3.3),
    ("03_wall_north_bar", unreal.Vector(0.0, 900.0, 250.0), 90.0, -7.4),
    ("04_wall_north_west", unreal.Vector(-1000.0, 900.0, 250.0), 109.65, -7.7),
    ("05_wall_east_pair", unreal.Vector(1300.0, 400.0, 260.0), 0.0, -11.1),
    ("06_wall_south_pair", unreal.Vector(-1200.0, -700.0, 250.0), -90.0, -7.0),
]

S = {"n": 0, "pn": 0, "phase": "boot", "idx": 0, "loads": 0, "req": {}, "copied": {},
     "cam_api": None, "t_req": 0.0, "nonce": "%08x" % (int(time.time() * 1000) & 0xffffffff)}


def say(m):
    unreal.log("{} [{}] {}".format(TAG, S["nonce"], m))


def ew():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def place_cam(loc, pitch, yaw):
    v = unreal.Vector(loc.x, loc.y, loc.z)
    r = unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw)  # KEYWORDS: art_pass_park.py:1003-1007
    try:
        unreal.EditorLevelLibrary.set_level_viewport_camera_info(v, r)
        return "EditorLevelLibrary"
    except Exception as e:
        say("camera EditorLevelLibrary raised {}: {}".format(type(e).__name__, str(e)[:140]))
    try:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).set_level_viewport_camera_info(
            v, r, unreal.Name(""))
        return "LevelEditorSubsystem"
    except Exception as e:
        say("camera LevelEditorSubsystem raised {}: {}".format(type(e).__name__, str(e)[:140]))
    return None


def read_back_cam():
    """Known-positive control: a camera that did not move makes every station label a lie."""
    try:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        return str(les.get_level_viewport_camera_info(unreal.Name("")))[:180]
    except Exception as e:
        return "readback raised {}: {}".format(type(e).__name__, str(e)[:120])


def census():
    w = ew()
    say("way1_editor_world_name={}".format(w.get_name()))
    say("way2_package={}".format(w.get_outermost().get_name()))
    assert "L_ParkNight" in str(w.get_name()), "way1 is not the park"
    assert "L_ParkNight" in str(w.get_outermost().get_name()), "way2 is not the park"
    lamps, starts = [], []
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        cls = a.get_class().get_name()
        lbl = a.get_actor_label()
        t = a.get_actor_transform()
        if cls.startswith("PlayerStart"):
            starts.append((lbl, a.get_name(), t.translation.x, t.translation.y,
                           t.translation.z, a.get_actor_rotation().yaw))
        if lbl.startswith("AAA_Lamp_"):
            r = a.get_actor_rotation()
            lamps.append((lbl, r.roll, r.pitch, r.yaw, t.translation.x, t.translation.y,
                          t.translation.z, t.scale3d.x))
    lamps.sort()
    starts.sort()
    say("LAMP_COUNT={}".format(len(lamps)))
    for lbl, roll, pitch, yaw, x, y, z, sc in lamps:
        say("  {} roll={:.3f} pitch={:.3f} yaw={:.3f} loc=({:.1f},{:.1f},{:.1f}) scale={:.6f}"
            .format(lbl, roll, pitch, yaw, x, y, z, sc))
    say("PITCH_MAX_ABS={:.6f}".format(max([abs(l[2]) for l in lamps]) if lamps else -1.0))
    say("START_COUNT={}".format(len(starts)))
    for lbl, nm, x, y, z, yaw in starts:
        say("  label={} object={} loc=({:.1f},{:.1f},{:.1f}) yaw={:.3f}".format(lbl, nm, x, y, z, yaw))
    for lbl, nm, x, y, z, yaw in starts[:2]:
        SHOTS.append(("start_{}_{}".format(lbl, nm), unreal.Vector(x, y, z + EYE), yaw, -3.0))
    try:
        os.makedirs(OUT, exist_ok=True)
        say("out_dir={} ok".format(OUT))
    except Exception as e:
        say("out_dir FAILED {}: {}".format(type(e).__name__, e))
    try:
        roots = [r for r, _d, _f in os.walk(SHOT_DIR)]
        n = sum(len([f for f in fs if f.lower().endswith(".png")]) for _r, _d, fs in os.walk(SHOT_DIR))
        say("shot_dir_ok roots={} pngs={}".format(len(roots), n))
        for r in roots:
            say("  shot_root={}".format(r))
    except Exception as e:
        say("shot_dir walk FAILED {}: {}".format(type(e).__name__, e))
    say("cam_readback_probe={}".format(read_back_cam()))
    say("TOTAL_SHOTS={}".format(len(SHOTS)))


def harvest(name):
    """Copy the newest settled PNG for `name` out of ScreenShotDir. Returns bytes or None."""
    time.sleep(0.05)
    now = time.time()
    prefix = PREFIX + name + "_f"
    best = None
    for root, _dirs, files in os.walk(SHOT_DIR):
        for fn in files:
            if not (fn.startswith(prefix) and fn.lower().endswith(".png")):
                continue
            p = os.path.join(root, fn)
            try:
                t = os.path.getmtime(p)
                sz = os.path.getsize(p)
            except OSError:
                continue
            if sz > 2000 and now - t >= WRITE_SETTLE_S:
                if best is None or t > best[0]:
                    best = (t, p, sz)
    if best is None:
        say("HARVEST {} NOTHING (searched {} for prefix {})".format(name, SHOT_DIR, prefix))
        return None
    _t, src, sz = best
    dst = OUT + name + ".png"
    try:
        with open(src, "rb") as a:
            data = a.read()
        with open(dst, "wb") as b:
            b.write(data)
        S["copied"][name] = len(data)
        say("HARVEST {} bytes={} src={}".format(name, len(data), src))
        return len(data)
    except Exception as e:
        say("HARVEST {} copy FAILED {}: {}".format(name, type(e).__name__, str(e)[:140]))
        return None


def goto(phase):
    S["phase"] = phase
    S["pn"] = 0


def on_tick(delta):
    S["n"] += 1
    S["pn"] += 1
    if S["n"] % HEARTBEAT == 0:
        say("heartbeat n={} phase={} idx={}/{} copied={}".format(
            S["n"], S["phase"], S["idx"], len(SHOTS), len(S["copied"])))
    if S["n"] > MAX_TICKS:
        say("SAFETY_STOP n={} phase={} idx={}".format(S["n"], S["phase"], S["idx"]))
        return True

    if S["phase"] == "boot":
        if S["pn"] < 2:
            return False
        w = ew()
        if "L_ParkNight" not in str(w.get_name()):
            say("WRONG_MAP at boot: {} -> loading once".format(w.get_name()))
            S["loads"] += 1
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(LEVEL)
        else:
            say("MAP_OK at boot: {}".format(w.get_name()))
        goto("boot_wait")
        return False

    if S["phase"] == "boot_wait":
        if S["pn"] < BOOT_TICKS:
            return False
        census()
        say("cam_api={} want loc=({:.1f},{:.1f},{:.1f}) yaw={:.1f} pitch={:.1f}".format(
            place_cam(SHOTS[0][1], SHOTS[0][3], SHOTS[0][2]),
            SHOTS[0][1].x, SHOTS[0][1].y, SHOTS[0][1].z, SHOTS[0][2], SHOTS[0][3]))
        goto("warm")   # settle BEFORE the first shot: auto-exposure is temporal
        return False

    if S["phase"] == "warm":
        if S["pn"] < WARM_TICKS:
            return False
        goto("shoot")
        return False

    if S["phase"] == "shoot":
        name = SHOTS[S["idx"]][0]
        k = S["req"].get(name, 0)
        if k >= SHOT_TICKS:          # hard cap: surplus ticks cannot multiply requests
            goto("harvest")
            return False
        S["req"][name] = k + 1
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, "{}{}_f{}".format(PREFIX, name, k))
            S["t_req"] = time.time()
            say("request {}{}_f{}".format(PREFIX, name, k))
        except Exception as e:
            say("request {} FAILED {}: {}".format(name, type(e).__name__, str(e)[:160]))
            S["req"][name] = SHOT_TICKS
        return False

    if S["phase"] == "harvest":
        if S["pn"] < 3:
            return False
        name = SHOTS[S["idx"]][0]
        n = S["req"].get(name, 0)
        if name not in S["copied"] and n >= SHOT_TICKS and (time.time() - S["t_req"]) >= WRITE_SETTLE_S:
            got = harvest(name)
            if got is None and S["pn"] < 60:   # one retry window, bounded
                return False
        S["idx"] += 1
        if S["idx"] >= len(SHOTS):
            say("W41LAMP4_DONE stations={} copied={} loads={} ticks={} cam_api={}".format(
                len(SHOTS), len(S["copied"]), S["loads"], S["n"], S["cam_api"]))
            S["phase"] = "done"
            return True
        nxt = SHOTS[S["idx"]]
        S["cam_api"] = place_cam(nxt[1], nxt[3], nxt[2])
        say("station {} cam_api={} loc=({:.1f},{:.1f},{:.1f}) yaw={:.1f} pitch={:.1f}".format(
            nxt[0], S["cam_api"], nxt[1].x, nxt[1].y, nxt[1].z, nxt[2], nxt[3]))
        goto("warm")
        return False

    return True


# Unregister any callback a previous execution of this file left armed, so a re-run (or an
# edit while armed) can never have two cameras fighting for the viewport.
_prev = getattr(unreal, "_W41LAMP4_HANDLES", None)
if _prev:
    for h in _prev:
        try:
            unreal.unregister_slate_post_tick_callback(h)
            say("unregistered previous handle")
        except Exception as e:
            say("unregister raised {}: {}".format(type(e).__name__, str(e)[:100]))
try:
    _h = unreal.register_slate_post_tick_callback(on_tick)
    unreal._W41LAMP4_HANDLES = [_h]
    say("armed stations={} shot_dir={}".format(len(SHOTS), SHOT_DIR))
except Exception as e:
    say("arm failed {}: {}".format(type(e).__name__, e))
