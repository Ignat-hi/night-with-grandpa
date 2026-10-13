import unreal, math, os, json

R = []
def p(*a):
    s = " ".join(str(x) for x in a); R.append(s); unreal.log("[W11CAM] " + s)

MAP  = "/Game/GrandpaNight/Maps/L_HomeDawn"
SUBJ = (900.0, 700.0, 348.2)
HALF = 17.7
OUTD = r"E:\GNight\Research\evidence\cutscene_w11_vantage"
W = None; CAM = None; PC = None
STATE = {"phase": "boot", "t": 0.0, "wait": 0.0, "i": 0, "fov_native": None, "shots": []}

CANDS = [
    ("A_incumbent_1300_120_415", 1300.0, 120.0, 415.0),
    ("B_current_1550_60_415",    1550.0,  60.0, 415.0),
    ("C_1550_60_470",            1550.0,  60.0, 470.0),
    ("D_1550_120_470",           1550.0, 120.0, 470.0),
    ("E_1550_-290_470",          1550.0,-290.0, 470.0),
    ("F_1300_110_470",           1300.0, 110.0, 470.0),
]

def yaw_pitch_to(frm, to):
    dx, dy, dz = to[0]-frm[0], to[1]-frm[1], to[2]-frm[2]
    return (math.degrees(math.atan2(dy, dx)),
            math.degrees(math.atan2(-dz, math.hypot(dx, dy))))

def finish():
    try:
        with open(r"E:\GNight\_staging\w11_cam.txt", "w", encoding="utf-8") as fh:
            fh.write("\n".join(R))
    except Exception as e:
        unreal.log("WRITE FAIL %s" % e)
    unreal.log("[W11CAM] DONE")
    try: unreal.EditorLevelLibrary.editor_request_end_play()
    except Exception: pass

def tick(dt):
    global W, CAM, PC
    S = STATE; S["t"] += dt
    try:
        if S["phase"] == "boot":
            return True
        if S["phase"] == "waitcam":
            if not W:
                W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
                if not W: return True
                p("PIE world = %s" % W.get_name())
            if S["t"] < S["wait"]: return True
            try:
                cams = unreal.GameplayStatics.get_all_actors_of_class(W, unreal.CineCameraActor)
            except Exception as e:
                p("cam query ERR %s" % str(e)[:100]); S["phase"]="done"; finish(); return True
            if not cams:
                if S["t"] > 90.0:
                    p("FATAL no CineCameraActor after %.1fs" % S["t"])
                    S["phase"]="done"; finish()
                else:
                    p("  ...t=%.1fs waiting for the cutscene camera" % S["t"])
                return True
            CAM = cams[0]
            try:
                comp = CAM.get_component_by_class(unreal.CineCameraComponent)
                S["fov_native"] = float(comp.get_editor_property("field_of_view"))
            except Exception as e:
                p("native fov ERR %s" % str(e)[:80]); S["phase"]="done"; finish(); return True
            p("REAL CUTSCENE CAMERA = %s" % CAM.get_name())
            p("NATIVE field_of_view = %.4f  (frame %.1f deg wide)" % (S["fov_native"], 2.0*S["fov_native"]))
            p("CERTIFIED SHOT_HALF_FOV_H = %.4f  (frame %.1f deg wide)" % (HALF, 2*HALF))
            p("NATIVE/CERTIFIED = %.3fx  -> captures are taken at %.1f, NOT native"
              % (S["fov_native"]/HALF, HALF))
            try:
                pcs = unreal.GameplayStatics.get_all_actors_of_class(W, unreal.PlayerController)
                PC = pcs[0] if pcs else None
                p("player controllers = %d" % len(pcs))
            except Exception as e:
                p("pc ERR %s" % str(e)[:80]); PC = None
            S["phase"] = "settle"; S["t"] = 0.0; S["wait"] = 2.0
            return True
        if S["phase"] == "settle":
            if S["t"] < S["wait"]: return True
            S["phase"] = "shot"; S["t"] = 0.0; S["wait"] = 0.9
            return True
        if S["phase"] == "shot":
            if S["t"] < S["wait"]: return True
            nm, cx, cy, cz = CANDS[S["i"]]
            try:
                comp = CAM.get_component_by_class(unreal.CineCameraComponent)
                comp.set_editor_property("field_of_view", HALF)
                CAM.set_actor_location(unreal.Vector(cx, cy, cz))
                y, pi = yaw_pitch_to((cx, cy, cz), SUBJ)
                CAM.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=pi, yaw=y))
                if PC: PC.set_view_target(CAM)
                S["phase"] = "draw"; S["t"] = 0.0; S["wait"] = 0.7
            except Exception as e:
                p("shot %s ERR %s" % (nm, str(e)[:110]))
                S["phase"] = "advance"
            return True
        if S["phase"] == "draw":
            if S["t"] < S["wait"]: return True
            nm, cx, cy, cz = CANDS[S["i"]]
            os.makedirs(OUTD, exist_ok=True)
            path = os.path.join(OUTD, nm + ".png").replace("\\", "/")
            try:
                comp = CAM.get_component_by_class(unreal.CineCameraComponent)
                fov_read = float(comp.get_editor_property("field_of_view"))
                unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, CAM, path, False, False)
                y, pi = yaw_pitch_to((cx, cy, cz), SUBJ)
                p("SHOT %-26s at(%.0f,%.0f,%.0f) fov_read=%.3f rot(p%.2f y%.2f)"
                  % (nm, cx, cy, cz, fov_read, pi, y))
                S["shots"].append({"name": nm, "loc": [cx, cy, cz], "fov": fov_read,
                                  "pitch": pi, "yaw": y, "file": path})
            except Exception as e:
                p("capture %s ERR %s" % (nm, str(e)[:110]))
            S["phase"] = "advance"; S["t"] = 0.0; S["wait"] = 0.5
            return True
        if S["phase"] == "advance":
            if S["t"] < S["wait"]: return True
            S["i"] += 1
            if S["i"] >= len(CANDS):
                p("captured %d shots" % len(S["shots"]))
                S["phase"] = "done"; finish(); return True
            S["phase"] = "settle"; S["t"] = 0.0; S["wait"] = 0.4
            return True
    except Exception as e:
        p("TICK FATAL %s" % traceback_str()); S["phase"] = "done"; finish()
    return True

def traceback_str():
    import traceback; return traceback.format_exc()[-500:]

unreal.register_slate_post_tick_callback(tick)
p("post-tick registered")
try:
    unreal.EditorLevelLibrary.load_level(MAP)
except Exception as e:
    p("load_level EXC %s" % str(e)[:120])
EW = unreal.EditorLevelLibrary.get_editor_world()
p("assert1 level=%s" % EW.get_name())
p("assert2 package=%s" % EW.get_outer().get_name())
p("assert3 ok=%s" % ("L_HomeDawn" in EW.get_name() and "L_HomeDawn" in EW.get_outer().get_name()))
p("starting PIE")
unreal.EditorLevelLibrary.editor_play_simulate()
STATE["phase"] = "waitcam"; STATE["t"] = 0.0; STATE["wait"] = 6.0