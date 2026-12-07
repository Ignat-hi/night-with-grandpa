import unreal, json

# ---- (a) runtime proof of Rotator positional arg order (closes web-lane UNVERIFIED)
try:
    r = unreal.Rotator(1.0, 2.0, 3.0)
    emit("ROTPROOF pos Rotator(1,2,3) -> roll=%r pitch=%r yaw=%r" % (r.roll, r.pitch, r.yaw))
except Exception as ex:
    emit("ROTPROOF pos EXC %r" % (ex,))
try:
    k = unreal.Rotator(roll=10.0, pitch=20.0, yaw=30.0)
    emit("ROTPROOF kw Rotator(roll=10,pitch=20,yaw=30) -> roll=%r pitch=%r yaw=%r" % (k.roll, k.pitch, k.yaw))
except Exception as ex:
    emit("ROTPROOF kw EXC %r" % (ex,))

# ---- (b) load L_TowerNight ONCE, assert the world name, then census rotations
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ew0 = ues.get_editor_world()
emit("world_before=%r" % (ew0.get_name() if ew0 else None,))
P = "/Game/GrandpaNight/Maps/L_TowerNight"
try:
    ok = les.load_level(P)
    emit("load_level(%s)=%r" % (P, ok))
except Exception as ex:
    emit("load_level EXC %r" % (ex,))

ew = ues.get_editor_world()
w_after = ew.get_name() if ew else None
emit("world_after=%r" % (w_after,))
emit("map_name_assert=%r" % (w_after,))

rows = []
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
try:
    acts = eas.get_all_level_actors()
except Exception as ex:
    acts = []
    emit("all_level_actors EXC %r" % (ex,))
for a in acts:
    try:
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        r = a.get_actor_rotation()
        s = a.get_actor_scale3d()
        mesh = None
        try:
            m = a.static_mesh_component.get_editor_property("static_mesh")
            mesh = m.get_name() if m else None
        except Exception:
            pass
        loc = a.get_actor_location()
        rows.append({"label": a.get_actor_label(), "mesh": mesh,
                     "loc": [round(loc.x, 3), round(loc.y, 3), round(loc.z, 3)],
                     "rot": [round(r.roll, 4), round(r.pitch, 4), round(r.yaw, 4)],
                     "scale": [round(s.x, 6), round(s.y, 6), round(s.z, 6)]})
    except Exception as ex:
        rows.append({"err": repr(ex)})

emit("sm_actor_rows=%d" % len(rows))
p = r"E:\GNight\_staging\w42_tower_rot_census.json"
with open(p, "w", encoding="utf-8") as f:
    json.dump({"map": w_after, "rows": rows}, f, indent=1)
emit("wrote %s" % p)
emit("CENSUS DONE")
