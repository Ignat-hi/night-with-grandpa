"""w74_grandpa_shot.py (v3) -- eyes gate for "Grandpa's texture is wrong".

WHAT THIS ANSWERS
  * Renders the placed BP_Threat actor at close range in the EDITOR world, with a
    temporary key light, so the material is actually visible. The shipped build's
    own park is night-dark; a capture without a light is a capture of the dark.
  * Swaps the component to GN_Grandpa_v43 first, because that is the asset
    GNThreat::BeginPlay() hard-codes (GNThreat.cpp:1131/:1150) and the editor
    world otherwise shows the pre-BeginPlay mesh, GN_Grandpa. Judging the wrong
    asset is the failure mode this line prevents. The original mesh is restored
    afterwards.
  * Restores the scene: the temp light is destroyed and the original mesh put
    back, so the level is not left holding a change nobody asked for.

WHAT IT DOES NOT DO
  * Chaos Cloth does not simulate in the editor world. If the runtime blob is the
    cloak, these shots will look correct and that is the answer: the mesh and its
    materials are fine and the defect is the clothing simulation.
  * Auto-exposure is temporal (Research/CAPTURE_EXPOSURE_ARTIFACT.md), so the
    first shot runs after a long settle.

Writes: PNGs into Saved/shots, facts into _staging/w74_grandpa_facts.json.
"""

import unreal
import os
import json
import math
import sys

# The `py` console command can fire twice on this build (measured: two
# independent tick callbacks produced duplicated captures). A sentinel file is
# the only state that survives both module executions; the launcher deletes it.
SENTINEL = r"E:/GNight/_staging/w94_eyes_sentinel.txt"
if os.path.exists(SENTINEL):
    unreal.log("[W94EYES] second execution ignored")
    raise SystemExit
open(SENTINEL, "w").write("ran")

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w94_eyes_facts.json"
V43 = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"

S = {"frame": 0, "notes": [], "errors": [], "shots": [], "threat": {}, "slots": []}

# (label, anim_asset_name, distance_cm, height_offset_cm, yaw_offset_deg)
SHOTS = [
    ("w94_idle_250", "GN_Grandpa_Anim_GN_Endo_GN_Idle", 250.0, 0.0, 0.0),
    ("w94_walk_250", "GN_Grandpa_Anim_GN_Endo_GN_Walk", 250.0, 0.0, 0.0),
    ("w94_charge_250", "GN_Grandpa_Anim_GN_Endo_GN_Charge", 250.0, 0.0, 0.0),
    ("w94_grab_250", "GN_Grandpa_Anim_GN_Endo_GN_Grab", 250.0, 0.0, 0.0),
]
SETTLE_PER_SHOT = 10
FIRST_SETTLE = 60

_state = {"phase": "boot", "shot": 0, "settle": 0}


def L(m):
    unreal.log("[W74] " + str(m))


def save():
    try:
        S["phase"] = _state["phase"]
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def ew():
    try:
        return unreal.get_editor_subsystem(
            unreal.UnrealEditorSubsystem).get_editor_world()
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
            cn = a.get_class().get_name()
        except Exception:
            continue
        if "Threat" in cn:
            return a
    S["errors"].append("no actor whose class name contains 'Threat'")
    return None


def describe_slots(comp):
    S["slots"] = []
    try:
        n = comp.get_num_materials()
        S["threat"]["num_materials"] = n
        for i in range(n):
            m = comp.get_material(i)
            e = {"slot": i, "material": None, "class": None}
            if m is None:
                e["material"] = "<NONE>"
            else:
                e["material"] = m.get_name()
                e["class"] = m.get_class().get_name()
            S["slots"].append(e)
    except Exception as ex:
        S["errors"].append("materials: " + str(ex)[:200])


def set_camera(loc, rot):
    """The 5.8 reflected signature needs a third argument; the 4.26-era
    EditorLevelLibrary one does not. Try both, log which worked."""
    attempts = []
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    attempts.append(("LevelEditorSubsystem(3-arg)",
                     lambda: les.set_level_viewport_camera_info(loc, rot, "")))
    attempts.append(("LevelEditorSubsystem(2-arg)",
                     lambda: les.set_level_viewport_camera_info(loc, rot)))
    attempts.append(("EditorLevelLibrary",
                     lambda: unreal.EditorLevelLibrary.set_level_viewport_camera_info(loc, rot)))
    for name, fn in attempts:
        try:
            fn()
            S["camera_api"] = name
            return True
        except Exception as e:
            S["errors"].append("camera via %s: %s" % (name, str(e)[:140]))
    return False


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
        c.set_intensity(800.0)
        c.set_attenuation_radius(3000.0)
        c.set_light_color(unreal.LinearColor(1.0, 0.96, 0.9, 1.0))
        c.set_cast_shadows(False)
        S["notes"].append("key light spawned at %s" % [round(loc.x), round(loc.y), round(loc.z)])
        return light
    except Exception as e:
        S["errors"].append("key light: " + str(e)[:200])
        return None


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    # ---------------- boot: assert the map, find the actor, swap to v43 --------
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
            S["threat"]["location"] = [loc.x, loc.y, loc.z]
            sc = actor.get_actor_scale3d()
            S["threat"]["actor_scale"] = [sc.x, sc.y, sc.z]
            fwd = actor.get_actor_forward_vector()
            S["threat"]["forward"] = [fwd.x, fwd.y, fwd.z]
        except Exception as e:
            S["errors"].append("actor transform: " + str(e)[:150])

        comps = []
        try:
            comps = list(actor.get_components_by_class(unreal.SkeletalMeshComponent))
        except Exception as e:
            S["errors"].append("get_components_by_class: " + str(e)[:150])
        if not comps:
            S["errors"].append("no SkeletalMeshComponent on the threat")
            _state["phase"] = "failed"
            save()
            return
        comp = comps[0]

        try:
            S["threat"]["mesh_before_swap"] = comp.get_skeletal_mesh_asset().get_name()
        except Exception as e:
            S["errors"].append("mesh asset (before): " + str(e)[:150])
        S["notes"].append("slots before swap: " + json.dumps(S["slots"]))
        S["slots_before_swap"] = json.loads(json.dumps(S["slots"]))

        # Swap to the runtime mesh.
        try:
            v43 = unreal.load_asset(V43)
            if v43 is None:
                S["errors"].append("load_asset(v43) returned None")
            else:
                comp.set_skeletal_mesh(v43)
                S["threat"]["mesh_after_swap"] = comp.get_skeletal_mesh_asset().get_name()
                S["notes"].append("swapped to " + S["threat"]["mesh_after_swap"])
        except Exception as e:
            S["errors"].append("set_skeletal_mesh(v43): " + str(e)[:200])
        describe_slots(comp)
        _state["comp"] = comp
        _state["actor"] = actor
        _state["original_mesh"] = S["threat"].get("mesh_before_swap")

        try:
            bh = comp.get_socket_location("head")
            S["threat"]["bone_head"] = [bh.x, bh.y, bh.z]
        except Exception as ex:
            S["notes"].append("bone read failed: " + str(ex)[:100])

        # Head anchor. The v43 skeleton reads 'head' at z~1.5 because its pose is
        # not evaluated yet in the editor world (the composed bone transform is in
        # the ref pose, in METRES) - aiming there pointed the camera at the ground.
        # The actor's own capsule is the reliable datum: the threat capsule is
        # 44r/192h (GNThreat.cpp:850), so actor + 70 cm is the face.
        a = actor.get_actor_location()
        head = unreal.Vector(a.x, a.y, a.z + 70.0)
        S["notes"].append("head anchor = actor + 70 cm (bone read was %s)"
                          % (S["threat"].get("bone_head") or "rejected"))
        S["threat"]["head"] = [head.x, head.y, head.z]
        _state["head"] = head
        _state["fwd"] = actor.get_actor_forward_vector()

        _state["light"] = spawn_key_light(head, _state["fwd"], 300.0)
        try:
            unreal.EditorAssetLibrary.make_directory(OUT)
        except Exception:
            pass
        S["notes"].append("boot complete, settling")
        _state["phase"] = "settle"
        _state["settle"] = 0
        save()
        return

    # ---------------- settle before the first shot -----------------------------
    if _state["phase"] == "settle":
        _state["settle"] += 1
        if _state["settle"] >= FIRST_SETTLE:
            _state["phase"] = "shoot"
            _state["shot"] = 0
            _state["settle"] = 0
            S["notes"].append("first settle done at frame %d" % f)
        save()
        return

    # ---------------- one capture per shot ------------------------------------
    # ---------------- flush: let the screenshot writes land, then clean up -----
    if _state["phase"] == "flush":
        _state["settle"] += 1
        if _state["settle"] < 30:
            save()
            return
        try:
            if _state.get("light") is not None:
                unreal.EditorLevelLibrary.destroy_actor(_state["light"])
                S["notes"].append("key light destroyed")
        except Exception as e:
            S["errors"].append("destroy light: " + str(e)[:150])
        try:
            orig = S["threat"].get("mesh_before_swap")
            if orig and orig != S["threat"].get("mesh_after_swap"):
                path = "/Game/GN_Character/%s.%s" % (orig, orig)
                m = unreal.load_asset(path)
                if m is not None:
                    _state["comp"].set_skeletal_mesh(m)
                    S["notes"].append("restored original mesh " + orig)
        except Exception as e:
            S["errors"].append("restore mesh: " + str(e)[:150])
        _state["phase"] = "done"
        L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
        save()
        return

    if _state["phase"] == "shoot":
        i = _state["shot"]
        if i >= len(SHOTS):
            # The screenshot system renders on a LATER tick, so cleanup must not
            # run in the same frame as the last capture request: killing the
            # editor here loses the files (measured: two of six survived).
            _state["phase"] = "flush"
            _state["settle"] = 0
            save()
            return

        label, anim_name, dist, dz, yaw = SHOTS[i]
        head = _state["head"]
        fwd = _state["fwd"]

        if _state["settle"] == 0:
            # Play this shot's animation. USkeletalMeshComponent.play_animation
            # (seq, looping); then seek to mid so the frame is not frame 0.
            try:
                seq = unreal.load_asset("/Game/GN_Character/" + anim_name)
                comp = _state["comp"]
                if seq is None:
                    S["errors"].append("anim load None: " + anim_name)
                else:
                    comp.play_animation(seq, True)
                    S["notes"].append("playing %s len=%s" % (anim_name, seq.get_play_length() if hasattr(seq, "get_play_length") else "?"))
                    try:
                        comp.set_position(seq.get_play_length() * 0.5)
                    except Exception as ex:
                        S["errors"].append("set_position %s: %s" % (anim_name, str(ex)[:120]))
            except Exception as ex:
                S["errors"].append("play_animation %s: %s" % (anim_name, str(ex)[:150]))
            th = math.radians(yaw)
            dx = fwd.x * math.cos(th) - fwd.y * math.sin(th)
            dy = fwd.x * math.sin(th) + fwd.y * math.cos(th)
            loc = unreal.Vector(head.x + dx * dist, head.y + dy * dist, head.z + dz)
            rot = unreal.MathLibrary.find_look_at_rotation(loc, head)
            ok = set_camera(loc, rot)
            # Head-lamp: the key light rides with the camera, so every shot is lit
            # the same way and the character is never a silhouette.
            try:
                if _state.get("light") is not None:
                    _state["light"].set_actor_location(loc, False, False)
            except Exception as ex:
                S["errors"].append("move light: " + str(ex)[:120])
            png = os.path.join(OUT, label + ".png")
            if os.path.exists(png):
                os.remove(png)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, png)
                S["notes"].append("requested %s at cam=%s" % (label, [round(loc.x), round(loc.y), round(loc.z)]))
            except Exception as e:
                S["errors"].append("shot %s: %s" % (label, str(e)[:150]))
            _state["pending_png"] = png
            _state["settle"] = 1
            save()
            return

        # Wait for the FILE, not for a frame count: the screenshot system renders
        # and writes on its own schedule and silently drops overlapping requests
        # (measured: six requested, one written). Existence on disk is the only
        # evidence that a capture happened.
        _state["settle"] += 1
        pending = _state.get("pending_png")
        if pending and os.path.exists(pending):
            S["shots"].append(pending)
            S["notes"].append("landed shot %d %s (%d bytes)" % (i, label, os.path.getsize(pending)))
            L("SHOT " + pending)
            _state["shot"] = i + 1
            _state["settle"] = 0
        elif _state["settle"] > 400:
            S["errors"].append("shot %d %s never appeared on disk" % (i, label))
            _state["shot"] = i + 1
            _state["settle"] = 0
        save()
        return

    save()


try:
    unreal.register_slate_post_tick_callback(on_tick)
    L("tick callback registered")
except Exception:
    import traceback
    L("REGISTER FAILED:\n" + traceback.format_exc())
