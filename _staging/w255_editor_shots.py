"""w255_editor_shots.py -- close-ups from the EDITOR world, with the camera this script places.

WHY THE PREVIOUS TWO ATTEMPTS ARE THROWN AWAY, MEASURED.

w253 pitched the pawn camera in PIE and used take_high_res_screenshot. The camera obeyed (11/12
shots within 0.00 deg of the requested pitch) and the actor obeyed (`loc_err_cm` 0.00 read in the
same tick), and yet every frame between 110 and 150 cm is empty while 330 cm contains the subject:

    w228_b_front  CONTROL              centre-band px >150   6855  2.003%
    w253_shoulders                                         163  0.048%
    w253_face34                                            166  0.049%
    w253_full (330 cm)                                    1475  0.431%
    w253_feet (looks like the lit gravel, not the subject) 7716  2.255%

w254 then tried the SceneCapture2D route and hit the same wall w100_probe.py hit: this build has no
`GameplayStatics.spawn_actor_from_class`, and `world.spawn_actor_from_class` raises too, so the
capture actor is never created.

The reason a PIE route kept failing is written in capture_subtitles_ui.py:466 -- the route
"take_high_res_screenshot -> editor LEVEL viewport" captures the EDITOR viewport. So this script
does what w74_grandpa_shot.py does and stops pretending the player camera is the instrument:

  * it renders the placed BP_Threat actor in the EDITOR world, so no pawn, no control rotation, no
    PIE, no viewport-follows-player ambiguity;
  * it places the level viewport camera explicitly with
    LevelEditorSubsystem.set_level_viewport_camera_info(loc, rot, "") and aims it with
    MathLibrary.find_look_at_rotation -- so the framing is stated, not inherited;
  * a temporary key light rides with the camera, because the park is night-dark and a capture
    without a light is a capture of the dark.

WHAT IS AND IS NOT VALID HERE. Chaos Cloth does not simulate in the editor world, so these frames
show the SKINNED pose. That is exactly right for the questions being asked -- the face card, the
shoulder ledge and the boots are authored geometry and material, and the cloth has already been
proven to drive the render at a frozen pose in w247. These frames must not be used to judge drape.

THE ANCHOR, AND WHY IT IS NOT THE BONE. w74's own note records the trap: the v43 skeleton reads
'head' at z~1.5 in the editor world because the pose is not evaluated and the composed bone
transform is in the REF POSE, in METRES -- aiming there pointed the camera at the ground. The
capsule is the reliable datum (44r/192h), so head = actor + 70 cm. Each shot then aims at
head + aim_dz, which is how the feet and the shoulders get framed without a second anchor.

THE SCREENSHOT QUEUE IS THE ONE THING THAT SILENTLY LOSES WORK. w74 measured "six requested, one
written" when requests overlap, and that the render lands on a later tick. So: one request in
flight, wait for the FILE on disk before the next, and never clean up in the same frame as the last
request. Every wait is bounded and a missing file is an error, not a silence.

MATERIAL SLOT ABLATION. Painting ONE slot with GN_Metal identifies what that slot contains by what
turns bronze -- the answer to "are the boots cloth?" and "is the shoulder ledge cloth?". This is
the editor world, so the change is made and reverted inside one script and never saved.

Writes PNGs to _staging/w255_shots and facts to _staging/w255_editor_shots.json.
"""

import json
import math
import os

import unreal

# `py` can fire twice on this build (measured in w74: two independent tick callbacks).
SENTINEL = r"E:/GNight/_staging/w255_sentinel.txt"
if os.path.exists(SENTINEL):
    unreal.log("[w255] second execution ignored")
    raise SystemExit
open(SENTINEL, "w").write("ran")

OUT = r"E:/GNight/_staging/w255_shots"
REPORT = r"E:/GNight/_staging/w255_editor_shots.json"
V43 = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
METAL = "/Game/GN_Character/GN_Metal.GN_Metal"

S = {"frame": 0, "notes": [], "errors": [], "shots": [], "threat": {}, "slots": []}

# (label, dist_cm, cam_dz, yaw_deg, aim_dz, fov, light_mult, slot_overrides)
#   head anchor = actor + 70 cm; aim_dz is relative to that anchor.
#   cam_dz is the lens height relative to the anchor too.
#
# LIGHT_MULT AND WHERE 0.044 COMES FROM, MEASURED, not guessed. One run of this harness at
# intensity 1500 with the light at the lens produced mean luminance 163 with 31% of pixels >=230
# and 7% clipped -- the cape read as a white column. w74's own frames, same harness, same materials,
# measure mean 53-72 with p99 94-232 and 0.0% clipped:
#
#     grandpa_v43_face_90        mean  56.5   p99  94.3   clip 0.0%
#     grandpa_v43_threequarter   mean  72.2   p99 231.7   clip 0.0%
#     grandpa_v43_front_300      mean  53.1   p99 196.3   clip 0.0%
#     w255 shoulders_130 (1500)  mean 163.4   p99 254.0   clip 7.0%   <- 3x too bright
#
# A point light at the lens is d cm from the subject, so illuminance goes as I/d^2; matching the
# good frames needs I = 0.044 * d^2. light_mult scales that per shot, so the face (the closest
# lens) gets a bracket at half power rather than a second guessed constant.
SHOTS = [
    ("w255_full_330",           330.0,   0.0,   0.0,    0.0, 55.0, 1.0, {}),
    ("w255_face_90",             90.0,  10.0,   0.0,    0.0, 28.0, 1.0, {}),
    ("w255_face_90_dim",         90.0,  10.0,   0.0,    0.0, 28.0, 0.5, {}),
    ("w255_face_90_34",          90.0,  10.0,  34.0,    0.0, 28.0, 0.5, {}),
    ("w255_shoulders_130",      130.0,  -6.0,   0.0,  -35.0, 42.0, 1.0, {}),
    ("w255_shoulders_130_34",   130.0,  -6.0,  34.0,  -35.0, 42.0, 1.0, {}),
    ("w255_shoulders_130_side", 130.0,  -6.0,  90.0,  -35.0, 42.0, 1.0, {}),
    ("w255_feet_120",           120.0, -55.0,   0.0, -140.0, 40.0, 1.0, {}),
    # ablation: what does each material slot actually contain?
    ("w255_abl2_shoulders",     130.0,  -6.0,   0.0,  -35.0, 42.0, 1.0, {2: METAL}),
    ("w255_abl0_shoulders",     130.0,  -6.0,   0.0,  -35.0, 42.0, 1.0, {0: METAL}),
    ("w255_abl2_feet",          120.0, -55.0,   0.0, -140.0, 40.0, 1.0, {2: METAL}),
    ("w255_abl0_feet",          120.0, -55.0,   0.0, -140.0, 40.0, 1.0, {0: METAL}),
]
LIGHT_COEF = 0.044      # I = LIGHT_COEF * d^2 for the light the lens carries, see table above
SETTLE_PER_SHOT = 10
FIRST_SETTLE = 60
SHOT_WAIT_FRAMES = 120  # then RETRY once, then record a miss -- never a silent 400-frame loss

_state = {"phase": "boot", "shot": 0, "settle": 0, "comp": None, "actor": None,
          "original_mesh": None, "orig_mats": {}, "metal": None, "pending": None}


def L(m):
    unreal.log("[w255] " + str(m))


def save():
    try:
        S["phase"] = _state["phase"]
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def ew():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception as e:
        S["errors"].append("get_editor_world: " + str(e)[:150])
        return None


def find_threat(world):
    try:
        actors = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor)
    except Exception as e:
        S["errors"].append("get_all_actors_of_class: " + str(e)[:150])
        return None
    for a in actors:
        try:
            if "Threat" in a.get_class().get_name():
                return a
        except Exception:
            continue
    S["errors"].append("no actor whose class name contains 'Threat'")
    return None


def set_camera(loc, rot):
    """The 5.8 reflected signature needs a third argument; try that first, log which worked."""
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    attempts = [
        ("LevelEditorSubsystem(3-arg)", lambda: les.set_level_viewport_camera_info(loc, rot, "")),
        ("LevelEditorSubsystem(2-arg)", lambda: les.set_level_viewport_camera_info(loc, rot)),
        ("EditorLevelLibrary", lambda: unreal.EditorLevelLibrary.set_level_viewport_camera_info(loc, rot)),
    ]
    for name, fn in attempts:
        try:
            fn()
            S["camera_api"] = name
            return True
        except Exception as e:
            S["errors"].append("camera via %s: %s" % (name, str(e)[:140]))
    return False


def describe_slots(comp):
    S["slots"] = []
    try:
        n = int(comp.get_num_materials())
        S["threat"]["num_materials"] = n
        for i in range(n):
            m = comp.get_material(i)
            e = {"slot": i, "material": m.get_name() if m else "<NONE>"}
            S["slots"].append(e)
            _state["orig_mats"][i] = m
        S["threat"]["mesh"] = comp.get_skeletal_mesh_asset().get_name()
    except Exception as ex:
        S["errors"].append("materials: " + str(ex)[:200])


def apply_slots(overrides):
    try:
        for i, m in _state["orig_mats"].items():
            _state["comp"].set_material(i, m)
    except Exception as e:
        S["errors"].append("restore mats: " + str(e)[:140])
    out = {}
    for i, _path in overrides.items():
        try:
            _state["comp"].set_material(int(i), _state["metal"])
            got = _state["comp"].get_material(int(i))
            out[str(i)] = got.get_name() if got else None
        except Exception as e:
            S["errors"].append("slot %s: %s" % (i, str(e)[:140]))
    return out


def spawn_key_light(head, fwd, dist):
    try:
        loc = unreal.Vector(head.x + fwd.x * dist * 0.45,
                            head.y + fwd.y * dist * 0.45,
                            head.z + 60.0)
        light = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.PointLight, loc, unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        if light is None:
            S["errors"].append("spawn_actor_from_class(PointLight) returned None")
            return None
        c = light.point_light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_intensity(1500.0)
        c.set_attenuation_radius(4000.0)
        c.set_light_color(unreal.LinearColor(1.0, 0.96, 0.9, 1.0))
        c.set_cast_shadows(False)
        S["notes"].append("key light at %s" % [round(loc.x), round(loc.y), round(loc.z)])
        return light
    except Exception as e:
        S["errors"].append("key light: " + str(e)[:200])
        return None


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    # ---------------- boot: assert the map, find the actor, swap to v43 -----------------
    if _state["phase"] == "boot":
        if f < 30:
            save()
            return
        w = ew()
        name = w.get_name() if w else None
        S["editor_world"] = name
        if not name or "L_ParkNight" not in name:
            S["errors"].append("WRONG MAP: " + str(name))
            _state["phase"] = "failed"
            save()
            return

        actor = find_threat(w)
        if actor is None:
            _state["phase"] = "failed"
            save()
            return

        try:
            S["threat"]["class"] = actor.get_class().get_name()
            S["threat"]["label"] = actor.get_actor_label()
            loc = actor.get_actor_location()
            S["threat"]["location"] = [round(loc.x, 2), round(loc.y, 2), round(loc.z, 2)]
            sc = actor.get_actor_scale3d()
            S["threat"]["actor_scale"] = [round(sc.x, 4), round(sc.y, 4), round(sc.z, 4)]
        except Exception as e:
            S["errors"].append("actor transform: " + str(e)[:150])

        comps = list(actor.get_components_by_class(unreal.SkeletalMeshComponent) or [])
        if not comps:
            S["errors"].append("no SkeletalMeshComponent on the threat")
            _state["phase"] = "failed"
            save()
            return
        comp = comps[0]
        _state["comp"] = comp
        _state["actor"] = actor

        try:
            S["threat"]["mesh_before_swap"] = comp.get_skeletal_mesh_asset().get_name()
        except Exception as e:
            S["errors"].append("mesh asset (before): " + str(e)[:150])

        # The shipped build's BeginPlay hard-codes v43 (GNThreat.cpp:1131/:1150); the editor world
        # otherwise shows the pre-BeginPlay mesh, and judging the wrong asset is the failure this
        # lines prevents. Restored at the end.
        try:
            v43 = unreal.load_asset(V43)
            if v43 is None:
                S["errors"].append("load_asset(v43) returned None")
            elif S["threat"].get("mesh_before_swap") != "GN_Grandpa_v43":
                comp.set_skeletal_mesh(v43)
        except Exception as e:
            S["errors"].append("set_skeletal_mesh(v43): " + str(e)[:200])
        describe_slots(comp)
        _state["original_mesh"] = S["threat"].get("mesh_before_swap")

        try:
            _state["metal"] = unreal.load_asset(METAL)
        except Exception as e:
            S["errors"].append("load metal: " + str(e)[:140])

        # what the editor thinks the mesh occupies, for the record (the ANCHOR stays actor+70)
        try:
            b = actor.get_actor_bounds(False)
            S["threat"]["actor_bounds"] = {"origin": [round(b[0].x, 2), round(b[0].y, 2), round(b[0].z, 2)],
                                           "extent": [round(b[1].x, 2), round(b[1].y, 2), round(b[1].z, 2)]}
        except Exception as e:
            S["notes"].append("actor bounds: " + str(e)[:120])

        a = actor.get_actor_location()
        head = unreal.Vector(a.x, a.y, a.z + 70.0)
        _state["head"] = head
        _state["fwd"] = actor.get_actor_forward_vector()
        S["threat"]["head_anchor"] = [round(head.x, 2), round(head.y, 2), round(head.z, 2)]
        _state["light"] = spawn_key_light(head, _state["fwd"], 300.0)
        try:
            unreal.EditorAssetLibrary.make_directory(OUT)
        except Exception:
            pass
        _state["phase"] = "settle"
        _state["settle"] = 0
        L("boot ok map=%s slots=%s mesh=%s" % (name, [s["material"] for s in S["slots"]],
                                              S["threat"].get("mesh")))
        save()
        return

    # ---------------- settle before the first shot -------------------------------------
    if _state["phase"] == "settle":
        _state["settle"] += 1
        if _state["settle"] >= FIRST_SETTLE:
            _state["phase"] = "shoot"
            _state["shot"] = 0
            _state["settle"] = 0
            S["notes"].append("first settle done at frame %d" % f)
        save()
        return

    # ---------------- one capture per shot ---------------------------------------------
    if _state["phase"] == "shoot":
        i = _state["shot"]
        if i >= len(SHOTS):
            _state["phase"] = "flush"
            _state["settle"] = 0
            save()
            return

        label, dist, cam_dz, yaw, aim_dz, fov, light_mult, overrides = SHOTS[i]
        head = _state["head"]
        fwd = _state["fwd"]

        if _state["settle"] == 0:
            th = math.radians(yaw)
            dx = fwd.x * math.cos(th) - fwd.y * math.sin(th)
            dy = fwd.x * math.sin(th) + fwd.y * math.cos(th)
            aim = unreal.Vector(head.x, head.y, head.z + aim_dz)
            loc = unreal.Vector(head.x + dx * dist, head.y + dy * dist, head.z + cam_dz)
            rot = unreal.MathLibrary.find_look_at_rotation(loc, aim)
            ok = set_camera(loc, rot)
            rec = {"label": label, "dist": dist, "cam_dz": cam_dz, "yaw": yaw, "aim_dz": aim_dz,
                   "fov": fov, "cam": [round(loc.x, 2), round(loc.y, 2), round(loc.z, 2)],
                   "aim": [round(aim.x, 2), round(aim.y, 2), round(aim.z, 2)],
                   "rot": [round(rot.pitch, 2), round(rot.yaw, 2), round(rot.roll, 2)],
                   "camera_set": ok, "slots_painted": apply_slots(overrides), "frame": f}
            _state["rec"] = rec
            # The key light rides with the camera, so every shot is lit the same way and the
            # character is never a silhouette -- but its intensity is set per distance, or the
            # close shots blow out (measured: 1500 at 130 cm gave mean 163, 7% clipped).
            try:
                if _state.get("light") is not None:
                    _state["light"].set_actor_location(loc, False, False)
                    inten = LIGHT_COEF * (dist ** 2) * light_mult
                    _state["light"].point_light_component.set_intensity(inten)
                    rec["light_intensity"] = round(inten, 1)
            except Exception as ex:
                S["errors"].append("move light: " + str(ex)[:120])
            png = os.path.join(OUT, label + ".png")
            if os.path.exists(png):
                os.remove(png)
            # (0, 0, path) -- the viewport-size path. An explicit 1600x900 goes through the tiled
            # high-res route, which drops requests when they overlap; w228 got 12/12 with (0, 0)
            # and the first run of this script lost 4 of 5 with (1600, 900).
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
                rec["requested"] = png
            except Exception as e:
                S["errors"].append("shot %s: %s" % (label, str(e)[:150]))
            _state["pending"] = png
            _state["attempt"] = 0
            _state["settle"] = 1
            save()
            return

        # Wait for the FILE, not for a frame count: overlapping requests are silently dropped
        # (w74 measured six requested, one written). Existence on disk is the only evidence.
        _state["settle"] += 1
        pending = _state.get("pending")
        if pending and os.path.exists(pending):
            rec = _state["rec"]
            rec["bytes"] = os.path.getsize(pending)
            S["shots"].append(rec)
            L("SHOT %s bytes=%d cam=%s aim=%s" % (rec["label"], rec["bytes"], rec["cam"], rec["aim"]))
            _state["shot"] = i + 1
            _state["settle"] = 0
            _state["pending"] = None
        elif _state["settle"] > SHOT_WAIT_FRAMES:
            att = int(_state.get("attempt", 0))
            if att < 2:
                # A dropped request is recovered, not counted as a lost frame.
                _state["attempt"] = att + 1
                _state["settle"] = 1
                png = _state.get("pending")
                if png and os.path.exists(png):
                    try:
                        os.remove(png)
                    except Exception:
                        pass
                try:
                    # Attempt 3 falls back to the tiled high-res path: (0, 0) needs a live window
                    # and (1600, 900) needs an idle queue, so neither route alone is reliable.
                    if att >= 1:
                        unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, png)
                        S["notes"].append("re-requested %s via 1600x900 (attempt %d)" % (label, att + 2))
                    else:
                        unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
                        S["notes"].append("re-requested %s via viewport size (attempt %d)" % (label, att + 2))
                except Exception as e:
                    S["errors"].append("re-request %s: %s" % (label, str(e)[:140]))
                save()
                return
            S["errors"].append("shot %d %s never appeared on disk after 3 requests" % (i, label))
            _state["shot"] = i + 1
            _state["settle"] = 0
            _state["pending"] = None
        save()
        return

    # ---------------- flush: let the last write land, then restore the scene ------------
    if _state["phase"] == "flush":
        _state["settle"] += 1
        if _state["settle"] < 40:
            save()
            return
        try:
            apply_slots({})
        except Exception as e:
            S["errors"].append("restore mats (flush): " + str(e)[:150])
        try:
            if _state.get("light") is not None:
                unreal.EditorLevelLibrary.destroy_actor(_state["light"])
        except Exception as e:
            S["errors"].append("destroy light: " + str(e)[:150])
        try:
            orig = _state.get("original_mesh")
            if orig and orig != S["threat"].get("mesh"):
                m = unreal.load_asset("/Game/GN_Character/%s.%s" % (orig, orig))
                if m is not None:
                    _state["comp"].set_skeletal_mesh(m)
                    S["notes"].append("restored original mesh " + orig)
        except Exception as e:
            S["errors"].append("restore mesh: " + str(e)[:150])
        _state["phase"] = "done"
        L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-400:])
    save()
