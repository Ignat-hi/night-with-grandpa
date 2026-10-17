import unreal, json, math

OUT = r"E:\GNight\_staging\w43_cams_after.json"
P   = "/Game/GrandpaNight/Maps/L_TowerNight"

ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

w = ues.get_editor_world()
wname = w.get_name() if w else None
emit("world=%r" % (wname,))
if wname != "L_TowerNight":
    emit("FATAL wrong world")
    raise SystemExit

SUBJECTS = ["Tower_Vent_Z2", "Tower_Sconce_Z2", "Tower_Valve_Z3_a",
            "Tower_Gauge_Z3_a", "Tower_Kit_PipeLamp_Z3", "Tower_Kit_PowerBox",
            "Tower_Sign_Z3", "Tower_Kit_UtilBox_Z3"]

def upvec(rot):
    r = math.radians(rot.roll); p = math.radians(rot.pitch); y = math.radians(rot.yaw)
    cr, sr = math.cos(r), math.sin(r); cp, sp = math.cos(p), math.sin(p); cy, sy = math.cos(y), math.sin(y)
    return (-cr*sp*cy - sr*sy, -cr*sp*sy + sr*cy, cr*cp)

def look(cam, target):
    dx, dy, dz = target[0]-cam[0], target[1]-cam[1], target[2]-cam[2]
    horiz = math.hypot(dx, dy)
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, horiz)) if horiz > 1e-6 else (-90.0 if dz < 0 else 90.0)
    return {"location": {"x": round(cam[0],3), "y": round(cam[1],3), "z": round(cam[2],3)},
            "rotation": {"pitch": round(pitch,4), "yaw": round(yaw,4), "roll": 0.0},
            "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}

by_label = {}
for a in eas.get_all_level_actors():
    try:
        by_label[a.get_actor_label()] = a
    except Exception:
        pass

out = {}
for lab in SUBJECTS:
    a = by_label.get(lab)
    if a is None:
        emit("MISSING %s" % lab); continue
    try:
        origin, extent = a.get_actor_bounds(False, False)
    except Exception as ex:
        emit("bounds EXC %s %r" % (lab, ex)); continue
    r = a.get_actor_rotation()
    n = upvec(r)   # face normal (mesh authored face-along-local-+Z)
    rad = math.sqrt(extent.x**2 + extent.y**2 + extent.z**2)
    d = max(300.0, rad * 2.2)
    c = (origin.x + n[0]*d, origin.y + n[1]*d, origin.z + n[2]*d)
    slug = lab.replace("Tower_", "").lower()
    out[slug] = look(c, (origin.x, origin.y, origin.z))
    emit("CAM %-22s origin=(%.1f,%.1f,%.1f) ext=(%.1f,%.1f,%.1f) n=(%.2f,%.2f,%.2f) d=%.0f cam=(%.1f,%.1f,%.1f)" % (
        lab, origin.x, origin.y, origin.z, extent.x, extent.y, extent.z, n[0], n[1], n[2], d, c[0], c[1], c[2]))

json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1)
emit("cams=%d -> %s" % (len(out), OUT))
emit("CAMCMD DONE")
