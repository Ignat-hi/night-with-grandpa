"""w100_probe.py -- measure Grandpa's real size in a live PIE world, and photograph him
through a camera this script owns.

WHY. w99_paint2.py isolated the three material sections successfully -- hiding section 1
(GN_Metal) removed the endoskeleton lattice while the cloth ribbons stayed, so the isolation
instrument is sound -- but the frames came back with the palm, the bench and the fence in
pixel-identical positions for shots requested at 400 cm and at 180 cm. The player pawn's
`set_actor_location` did nothing, which means every "close-up" this project has taken was
actually taken from the spawn camera. A framing that silently ignores the request is the same
disease as a test that cannot fail: it returns a picture and answers a different question.

So this run does two things a locked view cannot corrupt:

  1. NUMBERS. World-space bone locations read straight off the skeletal component
     (`get_bone_location`) plus the component's own world scale. If the skeleton's head sits
     500 cm above its root, the mesh is gigantic and the pictures are not lying; if the head
     sits 170 cm above the root, the skeleton is the right size and the lattice must be
     authored geometry.

  2. PICTURES FROM A CAMERA THIS SCRIPT PLACES. A `SceneCapture2D` spawned into the PIE world,
     positioned by look-at arithmetic at an exact distance, exported through
     `KismetRenderingLibrary.export_render_target`. The player's view is irrelevant to it.

Nothing is teleported and nothing is judged. Writes PNGs to Saved/shots and facts to
_staging/w100_probe.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w100_owner", None) is not None:
    unreal.log("[W100] second execution ignored")
    raise SystemExit
unreal._w100_owner = "w100_probe"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w100_probe.json"

BONES = ["root", "pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head",
         "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
         "thigh_l", "calf_l", "foot_l", "ball_l"]

# label, distance cm, height offset cm, section filter ("all" | 0 | 1 | 2), cloth on
SHOTS = [
    ("w100_all_500", 500.0, 90.0, "all", True),
    ("w100_all_500_nocloth", 500.0, 90.0, "all", False),
    ("w100_metal_500", 500.0, 90.0, 1, True),
    ("w100_clothgeo_500", 500.0, 90.0, 2, False),
    ("w100_face_500", 500.0, 90.0, 0, True),
    ("w100_all_250", 250.0, 90.0, "all", True),
    ("w100_all_800", 800.0, 90.0, "all", True),
]

S = {"frame": 0, "phase": "boot", "errors": [], "notes": [], "shots": [], "bones": {},
     "scale": {}, "cloth_toggles": [], "capture_api": {}}
_st = {"phase": "boot", "settle": 0, "shot": 0, "wait": 0,
       "threat": None, "comp": None, "pawn": None, "pc": None,
       "cap": None, "rt": None, "light": None}


def L(m):
    unreal.log("[W100] " + str(m))


def save():
    try:
        S["phase"] = _st["phase"]
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def gw():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    except Exception as e:
        S["errors"].append("get_game_world: " + str(e)[:150])
        return None


def v3(v):
    return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]


def find_threat(world):
    try:
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    return a
            except Exception:
                continue
    except Exception as e:
        S["errors"].append("actors: " + str(e)[:150])
    return None


def skel_comp(threat):
    try:
        comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        return comps[0] if comps else None
    except Exception as e:
        S["errors"].append("skel comp: " + str(e)[:120])
        return None


def read_scales(threat, comp):
    out = {}
    try:
        a = threat.get_actor_scale3d()
        out["actor_scale3d"] = [round(a.x, 4), round(a.y, 4), round(a.z, 4)]
    except Exception as e:
        out["actor_scale3d"] = "err " + str(e)[:80]
    try:
        t = comp.get_component_transform()
        out["comp_world_scale3d"] = v3(t.scale3d())
    except Exception as e:
        out["comp_world_scale3d"] = "err " + str(e)[:80]
    try:
        out["relative_scale3d"] = v3(comp.get_editor_property("relative_scale3d"))
    except Exception as e:
        out["relative_scale3d"] = "err " + str(e)[:80]
    S["scale"] = out
    L("SCALES " + json.dumps(out, default=str))
    return out


def read_bones(comp):
    """World-space bone positions: the only instrument that measures the rig itself."""
    out = {}
    try:
        names = list(comp.get_bone_names())
    except Exception as e:
        out["_error"] = "no get_bone_names: " + str(e)[:120]
        names = BONES
    try:
        out["_num_bones"] = len(names)
        out["_bone_names_head"] = list(names)[:40]
    except Exception as e:
        out["_num_bones"] = "err " + str(e)[:80]
    for b in BONES:
        try:
            loc = comp.get_bone_location(b, unreal.RelativeTransformSpace.RTS_WORLD)
            out[b] = v3(loc)
        except Exception as e:
            out[b] = "err " + str(e)[:60]
    # derived heights, so the claim is arithmetic rather than eyeballed
    try:
        root = out.get("root")
        head = out.get("head")
        if isinstance(root, list) and isinstance(head, list):
            out["_head_above_root_cm"] = round(head[2] - root[2], 2)
    except Exception:
        pass
    S["bones"] = out
    L("BONES " + json.dumps(out, default=str)[:1200])
    return out


def set_cloth(world, on):
    try:
        unreal.SystemLibrary.execute_console_command(world, "p.ClothPhysics %d" % (1 if on else 0))
        got = "?"
        try:
            got = str(unreal.SystemLibrary.get_console_variable_string_value("p.ClothPhysics"))
        except Exception as e:
            got = "read-err " + str(e)[:60]
        S["cloth_toggles"].append({"want": on, "readback": got})
        L("p.ClothPhysics -> %s (readback %s)" % (on, got))
    except Exception as e:
        S["errors"].append("cloth toggle: " + str(e)[:150])


def isolate(comp, which):
    if which == "all":
        try:
            for s in range(comp.get_num_materials()):
                comp.show_material_section(s, s, True, 0)
            return "all"
        except Exception as e:
            return "err " + str(e)[:120]
    try:
        for s in range(comp.get_num_materials()):
            comp.show_material_section(s, s, s == which, 0)
        return "only %s" % which
    except Exception as e:
        return "err " + str(e)[:120]


def make_camera(world):
    """A SceneCapture2D this script owns, so no player camera can ignore the framing."""
    if _st["cap"] is not None:
        return True
    try:
        try:
            cap = world.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(0, 0, 0),
                                               unreal.Rotator(0.0, 0.0, 0.0))
        except Exception:
            cap = unreal.GameplayStatics.spawn_actor_from_class(
                world, unreal.SceneCapture2D, unreal.Vector(0, 0, 0),
                unreal.Rotator(0.0, 0.0, 0.0))
        if cap is None:
            S["errors"].append("SceneCapture2D spawn returned None")
            return False
        rt = unreal.KismetRenderingLibrary.create_render_target2d(
            world, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8)
        if rt is None:
            S["errors"].append("create_render_target2d returned None")
            return False
        comp = cap.capture_component2d
        S["capture_api"] = {
            "has_capture_component2d": comp is not None,
            "has_capture_scene": hasattr(comp, "capture_scene"),
            "has_export": hasattr(unreal.KismetRenderingLibrary, "export_render_target"),
        }
        try:
            comp.set_editor_property("texture_target", rt)
        except Exception as e:
            S["errors"].append("set texture_target: " + str(e)[:140])
        try:
            comp.set_editor_property("fov_angle", 60.0)
        except Exception as e:
            S["errors"].append("set fov: " + str(e)[:140])
        try:
            comp.set_editor_property("capture_every_frame", False)
        except Exception:
            pass
        _st["cap"] = cap
        _st["rt"] = rt
        L("capture actor ready")
        return True
    except Exception as e:
        import traceback
        S["errors"].append("make_camera: " + traceback.format_exc()[-300:])
        return False


def place_camera(target, dist, height):
    """Look-at: the camera sits `dist` cm back on -Y and aims at the chest."""
    try:
        tgt = unreal.Vector(target[0], target[1], target[2] + height)
        cam = unreal.Vector(tgt.x, tgt.y - dist, tgt.z + 30.0)
        d = unreal.Vector(tgt.x - cam.x, tgt.y - cam.y, tgt.z - cam.z)
        yaw = math.degrees(math.atan2(d.y, d.x))
        pitch = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
        _st["cap"].set_actor_location(cam, False, False)
        _st["cap"].set_actor_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw), False)
        return True
    except Exception as e:
        S["errors"].append("place_camera: " + str(e)[:150])
        return False


def camera_light(dist):
    """A movable point light at the lens: the park is dark and a dark photo is not evidence."""
    try:
        if _st["light"] is None:
            w = gw()
            l = w.spawn_actor_from_class(unreal.PointLight, unreal.Vector(0, 0, 0),
                                         unreal.Rotator(0.0, 0.0, 0.0))
            c = l.point_light_component
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_attenuation_radius(max(1800.0, dist * 3.0))
            c.set_intensity(9000.0)
            _st["light"] = l
        cam = _st["cap"].get_actor_location()
        _st["light"].set_actor_location(unreal.Vector(cam.x, cam.y, cam.z + 60.0), False, False)
        return True
    except Exception as e:
        S["errors"].append("camera_light: " + str(e)[:150])
        return False


def shoot(name):
    try:
        comp = _st["cap"].capture_component2d
        comp.capture_scene()
        ok = unreal.KismetRenderingLibrary.export_render_target(
            gw(), _st["rt"], OUT, name + ".png")
        if not ok:
            S["errors"].append("export_render_target said False: " + name)
            return False
        return True
    except Exception as e:
        S["errors"].append("shoot %s: %s" % (name, str(e)[:200]))
        return False


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
        try:
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            name = w.get_name() if w else None
            S["editor_world"] = name
            if not name or "L_ParkNight" not in name:
                S["errors"].append("WRONG MAP: " + str(name))
                _st["phase"] = "failed"
                save()
                return
            les.editor_request_begin_play()
            _st["phase"] = "find"
        except Exception as e:
            import traceback
            S["errors"].append("boot: " + traceback.format_exc()[-300:])
            _st["phase"] = "failed"
        save()
        return

    if _st["phase"] == "find":
        world = gw()
        if world is None:
            save()
            return
        threat = find_threat(world)
        comp = skel_comp(threat) if threat is not None else None
        if threat is None or comp is None:
            save()
            return
        try:
            S["pawn"] = v3(unreal.GameplayStatics.get_player_pawn(world, 0).get_actor_location())
        except Exception as e:
            S["pawn"] = "err " + str(e)[:120]
        S["threat_loc"] = v3(threat.get_actor_location())
        read_scales(threat, comp)
        read_bones(comp)
        _st.update({"threat": threat, "comp": comp})
        ok = make_camera(world)
        S["camera_ok"] = ok
        _st["phase"] = "settle" if ok else "failed"
        save()
        return

    if _st["phase"] == "settle":
        _st["settle"] += 1
        if _st["settle"] >= 120:
            _st["phase"] = "shoot"
            _st["shot"] = 0
            _st["wait"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["shot"] >= len(SHOTS):
            _st["phase"] = "flush"
            _st["settle"] = 0
            save()
            return
        label, dist, height, which, cloth = SHOTS[_st["shot"]]
        loc = None
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
        if loc is None:
            save()
            return
        if _st["wait"] == 0:
            set_cloth(gw(), cloth)
            S.setdefault("iso_log", []).append({"label": label,
                                                "iso": isolate(_st["comp"], which)})
            place_camera(loc, dist, height)
            camera_light(dist)
        _st["wait"] += 1
        if _st["wait"] < 6:
            save()
            return
        _st["wait"] = 0
        # re-aim on the CURRENT location: he walks, and a camera aimed at where he was is a
        # photo of a fence
        place_camera(loc, dist, height)
        okname = shoot(label)
        # one measurement per shot, so a moving rig is documented rather than assumed
        try:
            head = _st["comp"].get_bone_location("head", unreal.RelativeTransformSpace.RTS_WORLD)
            root = _st["comp"].get_bone_location("root", unreal.RelativeTransformSpace.RTS_WORLD)
            span = round(head.z - root.z, 1)
        except Exception as e:
            span = "err " + str(e)[:60]
        S["shots"].append({"label": label, "png": os.path.join(OUT, label + ".png"),
                           "ok": okname, "dist": dist, "which": str(which), "cloth": cloth,
                           "threat_loc": loc, "head_above_root_cm": span, "frame": f})
        L("SHOT %s ok=%s head_above_root=%s" % (label, okname, span))
        _st["shot"] += 1
        save()
        return

    if _st["phase"] == "flush":
        _st["settle"] += 1
        if _st["settle"] < 30:
            save()
            return
        try:
            isolate(_st["comp"], "all")
            set_cloth(gw(), True)
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:150])
        _st["phase"] = "done"
        L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    S["notes"].append("tick callback registered")
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-500:])
    save()
