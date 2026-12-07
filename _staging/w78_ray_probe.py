# w78_ray_probe.py -- READ-ONLY. What is standing 1.5 m in front of the spawn?
#
# WHY. The packaged first frame (_staging/w77_b_spawn.png) is filled by a row of golden
# vertical bars about 1.5 m from the camera, and walking forward 3 s puts the gazebo and
# the plaza in view (_staging/w77_c_walk.png). So the spawn faces INTO the park correctly
# and something narrow sits between it and the plaza. _staging/w77_art_probe.json cannot
# name it: that probe dumped only unreal.StaticMeshActor instances, and a fence can be a
# Blueprint actor or an InstancedStaticMeshComponent, which are different classes.
#
# This probe therefore:
#   1. lists EVERY actor (any class) whose bounds intersect the box the camera looks
#      through, x [-350..350] y [-1150..-700] z [0..400];
#   2. marches a ray from the eye (0, -1000, 187) north and reports the FIRST actor whose
#      bounds the ray enters, with its class, label and mesh names -- the front-most object
#      is the one in the frame;
#   3. prints a class histogram, so "is the fence a BP?" is answered, not guessed.
#
# It never saves. The launcher hashes the .umap before and after and throws the JSON away
# if it moved, because a read that edited the level is not a read.

import json

import unreal

MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
OUT = r"E:\GNight\_staging\w78_ray_probe.json"

EYE = (0.0, -1000.0, 187.0)   # spawn (0,-1000,103.1) + eye height
BOX = (-350.0, 350.0, -1150.0, -700.0, 0.0, 400.0)

R = {}
_lines = []


def L(msg):
    _lines.append(str(msg))
    unreal.log("[W78RAY] " + str(msg))


def dump():
    R["notes"] = list(_lines)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(R, f, indent=1, default=str)


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def actors():
    return list(unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors())


def bounds_of(a):
    try:
        o, e = a.get_actor_bounds(False)
        return (o.x - e.x, o.y - e.y, o.z - e.z, o.x + e.x, o.y + e.y, o.z + e.z)
    except Exception:
        return None


def meshes_of(a):
    names = []
    try:
        comps = a.get_components_by_class(unreal.StaticMeshComponent)
    except Exception:
        comps = []
    for c in comps or []:
        try:
            sm = c.get_editor_property("static_mesh")
        except Exception:
            sm = None
        if sm:
            names.append(sm.get_path_name())
    return names


def run():
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    except Exception as e:
        L("keep-alive failed: %r" % (e,))

    w = world()
    cur = unreal.GameplayStatics.get_current_level_name(w)
    full = w.get_path_name()
    R["map_assert"] = {"requested": MAP, "level_name": cur, "full_path": full}
    L("map assert: %s | %s" % (cur, full))
    if "L_ParkNight" not in (cur + full):
        R["verdict"] = "MAP ASSERT FAILED"
        dump()
        return

    all_actors = actors()
    R["actor_count"] = len(all_actors)

    hist = {}
    for a in all_actors:
        k = "?"
        try:
            k = a.get_class().get_name()
        except Exception:
            pass
        hist[k] = hist.get(k, 0) + 1
    R["class_histogram"] = dict(sorted(hist.items(), key=lambda kv: -kv[1]))

    # (1) everything whose bounds intersect the view box
    in_box = []
    for a in all_actors:
        b = bounds_of(a)
        if b is None:
            continue
        if b[3] < BOX[0] or b[0] > BOX[1] or b[4] < BOX[2] or b[1] > BOX[3] or b[5] < BOX[4] or b[2] > BOX[5]:
            continue
        label = "?"
        try:
            label = a.get_actor_label()
        except Exception:
            pass
        # planar distance from the eye to this AABB in the XY plane
        dx = max(b[0] - EYE[0], 0.0, EYE[0] - b[3])
        dy = max(b[1] - EYE[1], 0.0, EYE[1] - b[4])
        in_box.append({
            "label": label,
            "class": a.get_class().get_name(),
            "aabb": [round(v, 1) for v in b],
            "dist_xy_cm": round((dx * dx + dy * dy) ** 0.5, 1),
            "meshes": meshes_of(a),
        })
    in_box.sort(key=lambda d: d["dist_xy_cm"])
    R["in_view_box"] = in_box[:40]
    L("actors intersecting the view box: %d" % len(in_box))
    for d in in_box[:12]:
        L("  %-30s %-28s d=%7.1f cm  meshes=%s"
          % (d["label"], d["class"], d["dist_xy_cm"], [m.split("/")[-1] for m in d["meshes"]][:2]))

    # (2) ray march north from the eye: the FIRST bounds entered is what fills the frame
    hits = []
    last = None
    for i in range(0, 61):
        t = 25.0 * i
        p = (EYE[0], EYE[1] + t, EYE[2])
        for a in all_actors:
            b = bounds_of(a)
            if b is None:
                continue
            if b[0] <= p[0] <= b[3] and b[1] <= p[1] <= b[4] and b[2] <= p[2] <= b[5]:
                label = "?"
                try:
                    label = a.get_actor_label()
                except Exception:
                    pass
                cls = a.get_class().get_name()
                if (label, cls) != last:
                    hits.append({"t_cm": t, "label": label, "class": cls,
                                 "meshes": [m.split("/")[-1] for m in meshes_of(a)][:3]})
                    last = (label, cls)
                break
    R["ray_north"] = hits
    L("ray from %s toward +Y:" % (EYE,))
    for h in hits[:14]:
        L("  t=%5.0f cm  %-30s %-28s %s" % (h["t_cm"], h["label"], h["class"], h["meshes"]))

    # (3) the gate leaf, so the retune is verified from the level rather than from the plan
    gate = []
    for a in all_actors:
        try:
            label = a.get_actor_label()
        except Exception:
            continue
        if "Gate" in label or "gate" in label:
            b = bounds_of(a)
            loc = a.get_actor_location()
            rot = a.get_actor_rotation()
            gate.append({"label": label, "class": a.get_class().get_name(),
                         "loc": [round(float(loc.x), 1), round(float(loc.y), 1), round(float(loc.z), 1)],
                         "yaw": round(float(rot.yaw), 1),
                         "aabb": [round(v, 1) for v in b] if b else None})
    R["gate_actors"] = gate

    R["verdict"] = ("read-only probe: %d actors, %d in the spawn view box, %d ray bands, "
                    "%d gate actors" % (len(all_actors), len(in_box), len(hits), len(gate)))
    L(R["verdict"])
    dump()


try:
    run()
except Exception:
    import traceback
    L("EXCEPTION:\n" + traceback.format_exc())
    R["verdict"] = "EXCEPTION"
    dump()
