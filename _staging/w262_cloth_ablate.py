"""w262_cloth_ablate.py -- is the pale cloak the base colour, or is it not albedo at all?

Built from w261 by textual substitution; only the case table, the report path, the output prefix and an
ablation helper differ. The capture discipline is inherited unchanged: the camera is never moved, the
subject is placed 330 cm along the player camera's forward, the key light is at w74's calibration, and
every placement is given 60 frames so a mid-settle frame is not judged.

WHY. w259 corrected GN_Cloth's ORM wiring so metallic reads the ORM's B (0.00) and roughness its G
(0.85). Under a 12 000 cd key the cape's region measured p50 130 against a ground p50 78, and it is
still visibly brighter than the gravel with the key at 4 800. The texture it should be sampling
measures mean RGB (54, 54, 60) on disk. A 0.036-linear albedo cannot outshine gravel by diffuse
reflection under one light, so one of three things is true and only an experiment separates them: the
live texture is not the dark one, the UVs sample somewhere else, or the brightness is not albedo.

The last case in this run swaps slot 2 for a constant-colour material -- red, then near-black -- and
captures each. Red means the albedo path is live and the cause is the texture or the UVs. Pale either
way means the brightness is specular, sheen or emissive and the graph is where to look.

Writes _staging/w262_cloth_ablate.json and Saved/shots/w262_*.png. Both temporary materials are
deleted and the slot restored before PIE ends; nothing is saved, so the project is left as found.
"""

import json
import math

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w262_cloth_ablate.json"

DIST = 330.0          # camera-to-subject, cm. A 190 cm figure fills the frame at this range.
WAIT_FRAMES = 60      # frames the placement is held before the capture
GAP_FRAMES = 12        # frames between a capture and the next placement

OFF = {"front": 0.0, "34": 34.0, "side": 90.0, "back": 180.0,
       "ablate_red": 0.0, "ablate_dark": 0.0}

# Blend 1 (simulation) is the judged case; blend 0 (pure skinning) is the control, because the
# material has to look like cloth on the authored sheet too, not only on the simulated one.
CASES = [
    ("c_front", "front", 1.0),
    ("c_34", "34", 1.0),
    ("c_side", "side", 1.0),
    ("c_skin", "front", 0.0),
    # Material ablation, blend 0 so the sheet is the authored one and nothing is mid-settle:
    # a constant RED base colour, then a constant NEAR-BLACK one.
    ("d_red", "ablate_red", 0.0),
    ("e_dark", "ablate_dark", 0.0),
]

S = {"phase": "boot", "frame": 0, "errors": [], "shots": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cam": None, "idx": 0, "step": "place", "pin": None,
       "target": None, "blend": None, "rec": None}


def L(m):
    unreal.log("[w262] " + str(m))


def v3(v):
    try:
        return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
    except Exception:
        return None


def save():
    S["phase"] = _st["phase"]
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def hold():
    """Re-assert the subject's transform. Runs last in the tick, so it wins over the AI."""
    t = _st["target"]
    if t is None:
        return
    loc, rot = t
    try:
        _st["threat"].set_actor_location(loc, False, True)
        _st["threat"].set_actor_rotation(rot, False)
    except Exception as e:
        S["errors"].append("hold: " + str(e)[:100])


def set_blend(w):
    if _st["blend"] == w:
        return
    try:
        _st["comp"].set_editor_property("cloth_blend_weight", float(w))
        _st["blend"] = w
        S.setdefault("blend_readback", {})[str(w)] = float(
            _st["comp"].get_editor_property("cloth_blend_weight"))
        L("blend -> %.1f (read back %s)" % (w, S["blend_readback"][str(w)]))
    except Exception as e:
        S["errors"].append("blend %s: %s" % (w, str(e)[:120]))


def place(side):
    cam = _st["cam"]
    cl = cam.get_camera_location()
    cr = cam.get_camera_rotation()
    fwd = unreal.MathLibrary.get_forward_vector(cr)
    n = math.hypot(fwd.x, fwd.y)
    hx, hy = (fwd.x / n, fwd.y / n) if n > 1e-4 else (1.0, 0.0)
    base = _st["pin"]
    o = unreal.Vector(cl.x + hx * DIST, cl.y + hy * DIST, base.z)
    # Face the camera: the mesh's front is -Y in its local frame, so world front is
    # (sin yaw, -cos yaw) and solving that against the camera direction gives this yaw.
    yaw_face = math.degrees(math.atan2(cl.x - o.x, -(cl.y - o.y)))
    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_face + OFF[side])
    _st["target"] = (o, rot)
    hold()
    return {"side": side, "want": v3(o), "want_yaw": round(rot.yaw, 2),
            "cam": v3(cl), "cam_rot": [round(cr.pitch, 2), round(cr.yaw, 2), round(cr.roll, 2)]}


def measure(tag):
    try:
        text = str(unreal.GNClothAuthorLibrary.measure_cloth_simulation(_st["comp"], 40000))
    except Exception as e:
        S["errors"].append("measure %s: %s" % (tag, str(e)[:200]))
        return None
    keep = [ln for ln in text.split("\n") if "buf_" in ln or "count=" in ln]
    keep = [ln for ln in keep if "asset[2]" in ln] or keep[:2]
    L("MEASURE %s :: %s" % (tag, " | ".join(keep)[:600]))
    return " | ".join(keep)[:1200]


CLOTH_SLOT = 2
GN_CLOTH = "/Game/GN_Character/GN_Cloth.GN_Cloth"
ABLATIONS = {
    "ablate_red":  ("_w262_ablate_red",  unreal.LinearColor(0.8, 0.02, 0.02, 1.0), "red base colour"),
    "ablate_dark": ("_w262_ablate_dark", unreal.LinearColor(0.02, 0.02, 0.025, 1.0), "near-black base colour"),
}


def make_ablation(name, colour):
    """A throw-away DefaultLit material whose base colour is a constant, so the only thing that can
    carry the surface's brightness is the base colour itself."""
    path = "/Game/" + name
    existing = unreal.load_asset(path)
    if existing is not None:
        return existing
    factory = unreal.MaterialFactoryNew()
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = tools.create_asset(name, "/Game", None, factory)
    if mat is None:
        raise RuntimeError("create_asset returned None for " + path)
    expr = unreal.MaterialEditingLibrary.create_material_expression(
        mat, unreal.MaterialExpressionVectorParameter, -400, 0)
    expr.set_editor_property("parameter_name", "AblateColor")
    expr.set_editor_property("default_value", colour)
    unreal.MaterialEditingLibrary.connect_material_property(
        expr, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mat.set_editor_property("two_sided", True)
    unreal.MaterialEditingLibrary.recompile_material(mat)
    return mat


def apply_ablation(kind):
    name, colour, note = ABLATIONS[kind]
    try:
        mat = make_ablation(name, colour)
        _st["comp"].set_material(CLOTH_SLOT, mat)
        _st["ablation"] = {"kind": kind, "material": mat.get_name(), "note": note}
        S.setdefault("ablation", []).append(dict(_st["ablation"]))
        L("ablation slot %d <- %s (%s)" % (CLOTH_SLOT, mat.get_name(), note))
    except Exception as e:
        S["errors"].append("ablation %s: %s" % (kind, str(e)[:200]))


def clear_ablation():
    try:
        original = unreal.load_asset(GN_CLOTH)
        if original is not None:
            _st["comp"].set_material(CLOTH_SLOT, original)
            S["notes"].append("restored slot %d to GN_Cloth" % CLOTH_SLOT)
    except Exception as e:
        S["errors"].append("restore material: " + str(e)[:160])
    for name, _c, _n in ABLATIONS.values():
        path = "/Game/" + name
        try:
            if unreal.EditorAssetLibrary.does_asset_exist(path):
                unreal.EditorAssetLibrary.delete_asset(path)
                S["notes"].append("deleted " + path)
        except Exception as e:
            S["errors"].append("delete %s: %s" % (path, str(e)[:160]))


def on_tick(delta):
    if _st["busy"]:
        return
    _st["busy"] = True
    try:
        _tick()
    finally:
        _st["busy"] = False


def _tick():
    S["frame"] += 1
    if _st["phase"] in ("settle", "shoot"):
        hold()

    if _st["phase"] == "boot":
        _st["n"] += 1
        if _st["n"] < 30:
            return
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
        _st["phase"] = "find"
        save()
        return

    if _st["phase"] == "find":
        world = None
        try:
            world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        except Exception:
            pass
        if world is None:
            save()
            return
        _st["world"] = world
        try:
            unreal.GameplayStatics.set_game_paused(world, False)
        except Exception:
            pass
        threat = None
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    threat = a
                    break
            except Exception:
                continue
        if threat is None:
            S["errors"].append("no threat")
            _st["phase"] = "failed"
            save()
            return
        _st["threat"] = threat
        cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        _st["comp"] = cs[0] if cs else None
        _st["pawn"] = unreal.GameplayStatics.get_player_pawn(world, 0)
        _st["pc"] = unreal.GameplayStatics.get_player_controller(world, 0)
        _st["cam"] = unreal.GameplayStatics.get_player_camera_manager(world, 0)
        if None in (_st["pawn"], _st["pc"], _st["cam"], _st["comp"]):
            S["errors"].append("missing objects")
            _st["phase"] = "failed"
            save()
            return
        # The park at night is unlit at this range; an unlit frame cannot be judged.
        try:
            lights = _st["pawn"].get_components_by_class(unreal.SpotLightComponent)
            if lights:
                lights[0].set_mobility(unreal.ComponentMobility.MOVABLE)
                lights[0].set_visibility(True)
                lights[0].set_attenuation_radius(8000.0)
                lights[0].set_inner_cone_angle(48.0)
                lights[0].set_outer_cone_angle(70.0)
                lights[0].set_intensity(4800.0)
                S["light"] = "pawn spot set to 4800 (w74 calibration 0.044*d^2 at 330 cm)"
        except Exception as e:
            S["errors"].append("light: " + str(e)[:140])

        _st["pin"] = threat.get_actor_location()
        S["pin"] = v3(_st["pin"])
        S["scene"] = {
            "cam_loc": v3(_st["cam"].get_camera_location()),
            "cam_rot": [round(x, 2) for x in (
                _st["cam"].get_camera_rotation().pitch,
                _st["cam"].get_camera_rotation().yaw,
                _st["cam"].get_camera_rotation().roll)],
            "pawn": v3(_st["pawn"].get_actor_location()),
        }
        _st["phase"] = "settle"
        _st["n"] = 0
        L("pin=%s scene cam=%s" % (S["pin"], S["scene"]["cam_loc"]))
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < 20:
            save()
            return
        _st["phase"] = "shoot"
        _st["idx"] = 0
        _st["step"] = "place"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["idx"] >= len(CASES):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        tag, side, blend = CASES[_st["idx"]]

        if _st["step"] == "gap":
            _st["n"] += 1
            if _st["n"] < GAP_FRAMES:
                return
            _st["step"] = "place"
            _st["n"] = 0
            _st["idx"] += 1
            save()
            return

        if _st["step"] == "place":
            set_blend(blend)
            _st["rec"] = {"tag": tag, "side": side, "blend": blend, "frame": S["frame"]}
            _st["rec"]["place"] = place(side)
            if side.startswith("ablate"):
                apply_ablation(side)
            _st["step"] = "wait"
            _st["n"] = 0
            save()
            return

        if _st["step"] == "wait":
            _st["n"] += 1
            if _st["n"] < WAIT_FRAMES:
                save()
                return
            _st["step"] = "shot"
            save()
            return

        if _st["step"] == "shot":
            rec = _st["rec"]
            # Nothing is moved in this tick: the frame about to be captured is the one that has
            # been on screen for WAIT_FRAMES frames at this placement and this blend.
            try:
                a_loc = _st["threat"].get_actor_location()
                a_rot = _st["threat"].get_actor_rotation()
                rec["actual"] = v3(a_loc)
                rec["actual_yaw"] = round(float(a_rot.yaw), 2)
                want = rec["place"]["want"]
                rec["loc_err_cm"] = round(math.dist((a_loc.x, a_loc.y, a_loc.z),
                                                    (want[0], want[1], want[2])), 2)
                rec["yaw_err_deg"] = round(
                    (rec["actual_yaw"] - rec["place"]["want_yaw"] + 180.0) % 360.0 - 180.0, 2)
            except Exception as e:
                S["errors"].append("readback %s: %s" % (tag, str(e)[:140]))
            png = "%s/w262_%s.png" % (OUT, tag)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
                rec["png"] = png
            except Exception as e:
                S["errors"].append("shot %s: %s" % (tag, str(e)[:140]))
            rec["span"] = measure(tag)
            S["shots"].append(rec)
            L("SHOT %s blend=%.0f err=%.2fcm/%.2fdeg" % (tag, blend, rec.get("loc_err_cm", -1),
                                                        rec.get("yaw_err_deg", -1)))
            _st["step"] = "gap"
            _st["n"] = 0
            save()
            return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 12:
            save()
            return
        clear_ablation()
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception:
            pass
        _st["phase"] = "done"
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
