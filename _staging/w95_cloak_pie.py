"""w95_cloak_pie.py -- the eyes gate for the cloak constraint repair.

WHAT THIS ANSWERS, and why it is PIE and not the editor world:
  The defect was a Chaos Cloth SIMULATION defect -- the cloak stretched from a
  ~144 cm sheet into 6 m sails. `w94_eyes.py` says it outright: Chaos Cloth does
  not simulate in the editor world. So a material/mesh capture cannot see this
  at all; the sim has to be running. PIE is a game world: the pawn spawns,
  GNThreat::BeginPlay() swaps in GN_Grandpa_v43, and the clothing simulation
  ticks.

HOW IT FRAMES HIM (v2 -- v1 was wrong twice, both measured):
  v1 pinned the threat and rotated HIM per shot. The AI controller rewrites the
  actor's rotation every tick, so front/side/back came back as the same picture.
  v2 pins the threat's LOCATION only and walks the PLAYER around him, aiming the
  control rotation at his chest. The camera is ours; the AI cannot touch it.

  v1 also tried to spawn a fill light and failed: UGameplayStatics exposes
  neither SpawnActorFromClass nor BeginDeferredActorSpawnFromClass to Python
  (`BlueprintInternalUseOnly="true"`, GameplayStatics.h:67-69). v2 uses the
  pawn's own USpotLightComponent (`GNCharacter.h:116-117`) -- a real game light,
  and it cannot trip the flashlight dilemma because AGNThreat reads
  `Player->IsFlashlightOn()` (GNThreat.cpp:2089), a bool we never set.

WHAT IT DOES NOT DO:
  * It does not change the threat's mesh, materials or clothing asset.
  * It does not judge anything. It writes PNGs and numbers; the verdict is a
    vision read of the frames.

Writes PNGs into Saved/shots/w95_cloak_*.png and facts into
_staging/w95_cloak_facts.json.
"""

import unreal
import os
import json
import math

SENTINEL = r"E:/GNight/_staging/w95_cloak_sentinel.txt"
# The `py` console command can execute this file more than once in the same
# interpreter. A file sentinel cannot stop that -- the write is buffered -- so
# the guard is an attribute on the `unreal` module, which survives re-execution.
if getattr(unreal, "_w95_cloak_owner", None) is not None:
    unreal.log("[W95CLOAK] second execution ignored")
    raise SystemExit
unreal._w95_cloak_owner = "w95_cloak_pie"
with open(SENTINEL, "w") as _sf:
    _sf.write("ran")

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w95_cloak_facts.json"

# The threat is pinned here for the whole shoot (a flat spot on the carousel
# plaza, measured from the v1 run: feet on the ground at z=20, actor centre 116).
PIN = (0.0, -680.0, 116.0)
PAWN_Z = 101.28            # the pawn's authored spawn z, same plaza

# (label, camera angle around him in degrees, distance cm, aim height cm)
# The aim heights are REPLACED at runtime from the measured mesh bounds: a
# screenshot cannot tell you how tall a character is, and assuming 192 cm (his
# capsule) framed only his shins twice.

HOLD = 45           # frames the camera is held before the shot
FIRST_SETTLE = 150  # frames of PIE before the first shot (auto-exposure, cloth settle)

S = {"frame": 0, "phase": "boot", "notes": [], "errors": [], "shots": [], "threat": {}}
_st = {"phase": "boot", "settle": 0, "shot": 0, "hold": 0, "light": None, "busy": False,
       "threat": None, "pawn": None, "pc": None}


def L(m):
    unreal.log("[W95CLOAK] " + str(m))


def save():
    try:
        S["phase"] = _st["phase"]
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def game_world():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    except Exception as e:
        S["errors"].append("get_game_world: " + str(e)[:150])
        return None


def find_threat(world):
    try:
        actors = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor)
    except Exception as e:
        S["errors"].append("get_all_actors_of_class: " + str(e)[:150])
        return None
    for a in actors:
        try:
            cn = a.get_class().get_name()
        except Exception:
            continue
        if "Threat" in cn:
            return a
    return None


def camera(pc):
    """Camera location/rotation with a measured fallback chain."""
    try:
        pcm = unreal.GameplayStatics.get_player_camera_manager(pc.get_world(), 0)
        if pcm is not None:
            return pcm.get_camera_location(), pcm.get_camera_rotation(), "pcm"
    except Exception as e:
        S["errors"].append("pcm: " + str(e)[:120])
    return None, None, "none"


def flashlight_on(pawn):
    """Turn the player's own spot light on as a fill. bFlashlightOn stays false,
    so AGNThreat's flashlight dilemma (GNThreat.cpp:2089) never sees it."""
    try:
        comps = pawn.get_components_by_class(unreal.SpotLightComponent)
    except Exception as e:
        S["errors"].append("get_components_by_class: " + str(e)[:150])
        return None
    if not comps:
        S["errors"].append("pawn has no SpotLightComponent")
        return None
    c = comps[0]
    try:
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_visibility(True)
        c.set_intensity(25000.0)
        c.set_attenuation_radius(3000.0)
        c.set_inner_cone_angle(45.0)
        c.set_outer_cone_angle(65.0)
        c.set_light_color(unreal.LinearColor(1.0, 0.98, 0.94, 1.0))
        S["notes"].append("flashlight fill on: intensity=25000 cones=45/65 radius=3000")
        return c
    except Exception as e:
        S["errors"].append("flashlight setup: " + str(e)[:200])
        return None


def bounds_of(actor):
    try:
        o, ext = actor.get_actor_bounds(False)
        return {"origin": [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
                "extent": [round(ext.x, 1), round(ext.y, 1), round(ext.z, 1)]}
    except Exception as e:
        return {"error": str(e)[:120]}


def place_camera(pawn, pc, angle_deg, dist, aim_z):
    """Put the pawn on a circle around PIN and frame `aim_z` at the centre.

    MEASURED this session, two failed assumptions behind this shape:
      * the player camera sits ~58 cm ABOVE the pawn's own z (camera manager read
        159.3 for a pawn placed at 101.28), and
      * `set_control_rotation` moves the view HORIZONTALLY only -- a +14.3 deg
        pitch produced the same downward framing as -7.5 deg.
    So the vertical framing is corrected by moving the pawn up/down by the
    measured miss, using the camera's REAL pitch from the camera manager. The
    correction is re-applied every tick of the hold, which makes it converge.
    """
    a = math.radians(angle_deg)
    zoff = _st.get("zoff", 0.0)
    loc = unreal.Vector(PIN[0] + math.cos(a) * dist,
                        PIN[1] + math.sin(a) * dist,
                        PAWN_Z + zoff)
    pawn.set_actor_location(loc, False, False)
    yaw = (angle_deg + 180.0) % 360.0
    cam, rot, _how = camera(pc)
    pitch_real = rot.pitch if rot is not None else 0.0
    if cam is not None:
        ray_z = cam.z + dist * math.tan(math.radians(pitch_real))
        delta = aim_z - ray_z
        _st["zoff"] = zoff + max(-60.0, min(60.0, delta))
        S["last_aim"] = {"cam_z": round(cam.z, 1), "cam_pitch": round(pitch_real, 2),
                         "ray_z": round(ray_z, 1), "delta": round(delta, 1),
                         "zoff": round(_st["zoff"], 1)}
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    return loc, pitch_real, (cam.z if cam is not None else PAWN_Z)


def bone_report(comp):
    """Where the RENDERED skeleton actually is, in world cm.

    Bounds can be inflated by a stray vertex; bones cannot. The min/max bone z is
    the character's real standing height, and the head bone's z is the number
    every framing decision needs.
    """
    out = {"bones": 0, "how": None}
    try:
        names = list(comp.get_bone_names())
    except Exception as e:
        out["error"] = str(e)[:200]
        return out
    out["bones"] = len(names)
    lo = hi = None
    lo_name = hi_name = None
    head = {}
    for n in names:
        loc = None
        for how in ("plain", "bonespaces", "transformspace"):
            try:
                if how == "plain":
                    loc = comp.get_bone_location(n)
                elif how == "bonespaces":
                    loc = comp.get_bone_location(n, unreal.BoneSpaces.WORLD)
                else:
                    loc = comp.get_bone_location(n, unreal.TransformSpace.WORLD)
                out["how"] = how
                break
            except Exception:
                continue
        if loc is None:
            continue
        if lo is None or loc.z < lo:
            lo, lo_name = loc.z, n
        if hi is None or loc.z > hi:
            hi, hi_name = loc.z, n
        ln = n.lower()
        if "head" in ln or "skull" in ln or "jaw" in ln:
            head[n] = [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)]
    if lo is not None:
        out["min_z"] = round(lo, 1)
        out["min_z_bone"] = lo_name
        out["max_z"] = round(hi, 1)
        out["max_z_bone"] = hi_name
        out["height_cm"] = round(hi - lo, 1)
    out["head_bones"] = head
    return out


def measure_mesh(threat):
    """World-space bounds and scale of the component that is actually rendered.

    A screenshot cannot answer "how tall is he" -- the first two passes framed
    his shins because they assumed the 192 cm capsule. This reads the number and
    the shot list is built from it.
    """
    out = {"actor_scale": None, "components": []}
    try:
        s = threat.get_actor_scale3d()
        out["actor_scale"] = [round(s.x, 4), round(s.y, 4), round(s.z, 4)]
    except Exception as e:
        out["actor_scale_error"] = str(e)[:120]
    try:
        comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
    except Exception as e:
        out["components_error"] = str(e)[:120]
        return out
    for i, c in enumerate(comps):
        e = {"index": i}
        try:
            m = c.get_skeletal_mesh_asset()
            e["mesh"] = m.get_name() if m else None
        except Exception as ex:
            e["mesh_error"] = str(ex)[:100]
        for label, fname in (("world_scale", "get_component_scale3d"),
                             ("bounds", "get_bounds")):
            fn = getattr(c, fname, None)
            if fn is None:
                e[label + "_error"] = "no attribute " + fname
                continue
            try:
                v = fn()
                if label == "bounds":
                    e["world_origin_z"] = round(v.origin.z, 1)
                    e["world_height_cm"] = round(v.box_extent.z * 2.0, 1)
                    e["world_xy_extent"] = [round(v.box_extent.x, 1),
                                            round(v.box_extent.y, 1)]
                    e["sphere_radius"] = round(v.sphere_radius, 1)
                else:
                    e["world_scale"] = [round(v.x, 4), round(v.y, 4), round(v.z, 4)]
            except Exception as ex:
                e[label + "_error"] = str(ex)[:100]
        out["components"].append(e)
        try:
            e["bones"] = bone_report(c)
        except Exception as ex:
            e["bone_error"] = str(ex)[:150]
    return out


def build_shots(mesh):
    """Shot list in cm, from the actor standing in the world.

    The mesh-bounds route is dead in this build: SkeletalMeshComponent exposes
    neither get_bounds nor get_component_scale3d, and the ASSET bounds are the
    wrong number anyway now that the component carries a derived scale (the mesh
    is 325.1 cm raw and is drawn at 192). `bounds_before_pin` is the actor's own
    drawn extent, so it is the framing datum -- and it is also the receipt that
    the scale correction landed: it was 325 before the fix and is ~192 after.
    """
    h = 192.0
    c = 116.0
    b = S["threat"].get("bounds_before_pin") or {}
    ext = b.get("extent")
    org = b.get("origin")
    if ext and org:
        h = float(ext[2]) * 2.0
        c = float(org[2])
        S["shot_plan_source"] = "actor_bounds"
    for comp in mesh.get("components", []):
        bones = comp.get("bones") or {}
        if bones.get("height_cm"):
            h = bones["height_cm"]
            c = (bones["min_z"] + bones["max_z"]) * 0.5
            S["shot_plan_source"] = "bones"
            break
    S["shot_plan"] = {"height_cm": round(h, 1), "centre_z": round(c, 1)}
    return [
        ("full_a000", 0.0, max(260.0, 1.45 * h), c),
        ("full_a090", 90.0, max(260.0, 1.45 * h), c),
        ("full_a180", 180.0, max(260.0, 1.45 * h), c),
        ("torso_a000", 0.0, 0.62 * h, c + 0.12 * h),
        ("head_a000", 0.0, 0.42 * h, c + 0.32 * h),
        ("torso_a090", 90.0, 0.62 * h, c + 0.12 * h),
    ]


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        w = ues.get_editor_world()
        name = w.get_name() if w else None
        S["editor_world"] = name
        if not name or "L_ParkNight" not in name:
            S["errors"].append("WRONG MAP: " + str(name))
            _st["phase"] = "failed"
            save()
            return
        # 5.8: LevelEditorSubsystem has EditorPlaySimulate, EditorRequestBeginPlay,
        # EditorRequestEndPlay, IsInPlayInEditor -- and NO editor_play_in_viewport.
        started = None
        for nm, fn in (
            ("editor_request_begin_play", lambda: les.editor_request_begin_play()),
            ("editor_play_simulate", lambda: les.editor_play_simulate()),
        ):
            try:
                fn()
                started = nm
                break
            except Exception as e:
                S["errors"].append("%s: %s" % (nm, str(e)[:160]))
        if started is None:
            _st["phase"] = "failed"
            save()
            return
        S["notes"].append("PIE start requested via " + started)
        S["pie_entry"] = started
        _st["phase"] = "find"
        save()
        return

    if _st["phase"] == "find":
        gw = game_world()
        if gw is None:
            save()
            return
        pawn = pc = None
        try:
            pawn = unreal.GameplayStatics.get_player_pawn(gw, 0)
            pc = unreal.GameplayStatics.get_player_controller(gw, 0)
        except Exception as e:
            S["errors"].append("player: " + str(e)[:150])
        threat = find_threat(gw)
        if pawn is None or pc is None or threat is None:
            if f % 60 == 0:
                S["notes"].append("find f=%d pawn=%s pc=%s threat=%s"
                                  % (f, pawn is not None, pc is not None, threat is not None))
            save()
            return
        # World has no get_map_name() in 5.8 (measured: AttributeError).
        try:
            S["map_name"] = gw.get_name()
        except Exception as e:
            S["map_name"] = "<unreadable: %s>" % str(e)[:80]
        S["threat"] = {"class": threat.get_class().get_name(),
                       "label": threat.get_actor_label(),
                       "bounds_before_pin": bounds_of(threat)}
        try:
            S["threat"]["mesh"] = measure_mesh(threat)
        except Exception as e:
            S["errors"].append("measure_mesh: " + str(e)[:200])
            S["threat"]["mesh"] = {"components": []}
        S["shots_list"] = build_shots(S["threat"]["mesh"])
        S["pawn"] = [pawn.get_actor_location().x, pawn.get_actor_location().y,
                     pawn.get_actor_location().z]
        _st["threat"] = threat
        _st["pawn"] = pawn
        _st["pc"] = pc
        _st["light"] = flashlight_on(pawn)
        S["notes"].append("found at f=%d, settling %d frames" % (f, FIRST_SETTLE))
        _st["phase"] = "settle"
        _st["settle"] = 0
        save()
        return

    if _st["phase"] == "settle":
        _st["settle"] += 1
        if _st["settle"] >= FIRST_SETTLE:
            _st["phase"] = "shoot"
            _st["shot"] = 0
            _st["hold"] = 0
            S["notes"].append("settle done at f=%d" % f)
        save()
        return

    if _st["phase"] == "shoot":
        if _st["shot"] >= len(S["shots_list"]):
            _st["phase"] = "flush"
            _st["settle"] = 0
            save()
            return
        label, angle, dist, aim_z = S["shots_list"][_st["shot"]]
        if _st["hold"] == 0:
            _st["zoff"] = 0.0
        # Pin his location every tick: the AI may walk him away, and a capture of
        # an empty plaza is not a capture of the cloak.
        _st["threat"].set_actor_location(
            unreal.Vector(PIN[0], PIN[1], PIN[2]), False, False)
        loc, pitch, cam_z = place_camera(_st["pawn"], _st["pc"], angle, dist, aim_z)
        _st["hold"] += 1
        if _st["hold"] < HOLD:
            save()
            return
        if _st.get("busy"):
            # take_high_res_screenshot RE-ENTERS this callback (MEASURED: nine
            # SHOT lines on one frame, all the same label). Advance the state
            # machine BEFORE the call and refuse re-entry.
            return
        png = os.path.join(OUT, "w95_cloak_%s_f%d.png" % (label, f))
        _st["shot"] += 1
        _st["hold"] = 0
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": label, "png": png, "dist_cm": dist,
                               "angle_deg": angle, "aim_z": aim_z,
                               "cam_pitch": round(pitch, 2), "cam_z": round(cam_z, 1),
                               "camera_loc": [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)],
                               "aim": S.get("last_aim"),
                               "threat_bounds": bounds_of(_st["threat"])})
            L("SHOT " + png)
        except Exception as e:
            S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
            L("SHOT FAILED " + label + ": " + str(e))
        _st["busy"] = False
        save()
        return

    if _st["phase"] == "flush":
        _st["settle"] += 1
        if _st["settle"] < 120:
            save()
            return
        try:
            if _st["light"] is not None:
                _st["light"].set_intensity(0.0)
                S["notes"].append("flashlight fill restored to 0")
        except Exception as e:
            S["errors"].append("restore light: " + str(e)[:150])
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
            S["notes"].append("end play requested")
        except Exception as e:
            S["errors"].append("end play: " + str(e)[:150])
        _st["phase"] = "done"
        S["notes"].append("DONE")
        L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    S["notes"].append("tick callback registered")
    L("registered")
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-500:])
    L("DRIVER EXCEPTION:\n" + traceback.format_exc())
    save()
