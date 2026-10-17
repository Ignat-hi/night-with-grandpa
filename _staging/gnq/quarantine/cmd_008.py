import unreal, json, math

PLAN = r"E:\GNight\_staging\w42_tower_fix_plan.json"
OUT  = r"E:\GNight\_staging\w43_tower_fix_applied.json"
P    = "/Game/GrandpaNight/Maps/L_TowerNight"

ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

cur = ues.get_editor_world()
wname = cur.get_name() if cur else None
emit("world=%r" % (wname,))
emit("map_name_assert=%r" % (wname,))
if wname != "L_TowerNight":
    emit("FATAL wrong world")
    raise SystemExit

plan = json.load(open(PLAN, encoding="utf-8"))
acts = eas.get_all_level_actors()
by_label = {}
for a in acts:
    try:
        by_label[a.get_actor_label()] = a
    except Exception:
        pass

def fwd(rot):
    # UE forward = rotator rotated +X (1,0,0)
    r = math.radians(rot.roll); p = math.radians(rot.pitch); y = math.radians(rot.yaw)
    cr, sr = math.cos(r), math.sin(r); cp, sp = math.cos(p), math.sin(p); cy, sy = math.cos(y), math.sin(y)
    # FRotator::Vector for (1,0,0)
    x = cp * cy
    yv = cp * sy
    z = sp
    return [round(x, 4), round(yv, 4), round(z, 4)]

before_cnt = len([x for x in acts if isinstance(x, unreal.StaticMeshActor)])
applied, missing = [], []
for row in plan:
    lab = row["label"]
    a = by_label.get(lab)
    if a is None:
        missing.append(lab); continue
    r0 = a.get_actor_rotation()
    loc = a.get_actor_location()
    new = unreal.Rotator(roll=row["new"][0], pitch=row["new"][1], yaw=row["new"][2])
    a.set_actor_rotation(new, False)
    r1 = a.get_actor_rotation()
    applied.append({
        "label": lab, "mesh": row["mesh"],
        "loc": [round(loc.x,3), round(loc.y,3), round(loc.z,3)],
        "before_rot": [round(r0.roll,4), round(r0.pitch,4), round(r0.yaw,4)],
        "after_rot":  [round(r1.roll,4), round(r1.pitch,4), round(r1.yaw,4)],
        "before_fwd": fwd(r0), "after_fwd": fwd(r1),
    })

saved = None
dirty = None
try:
    dirty = les.is_current_level_dirty()
except Exception as ex:
    emit("is_dirty EXC %r" % (ex,))
try:
    saved = les.save_current_level()
except Exception as ex:
    emit("save EXC %r" % (ex,))

acts2 = eas.get_all_level_actors()
after_cnt = len([x for x in acts2 if isinstance(x, unreal.StaticMeshActor)])

for r in applied:
    emit("FIX %-24s %s -> %s   fwd %s -> %s" % (
        r["label"], r["before_rot"], r["after_rot"], r["before_fwd"], r["after_fwd"]))
for m in missing:
    emit("MISSING %s" % m)

json.dump({"world": wname, "applied": applied, "missing": missing,
           "sm_before": before_cnt, "sm_after": after_cnt,
           "dirty_before_save": dirty, "save_return": saved},
          open(OUT, "w", encoding="utf-8"), indent=1)
emit("applied=%d missing=%d sm_before=%d sm_after=%d dirty=%r save=%r" % (
    len(applied), len(missing), before_cnt, after_cnt, dirty, saved))
emit("wrote %s" % OUT)
emit("FIXCMD DONE")
