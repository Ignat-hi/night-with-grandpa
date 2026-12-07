"""w11b_fov_truth.py -- MEASURE the cutscene camera FOV before authoring anything.

WHY THIS RUNS FIRST
===================
`author_cutscenes.py` gates every shot against SHOT_HALF_FOV_H = 17.7 (line 737) and its own
comment at :754-756 admits the relationship between that constant and the component's
`field_of_view` is UNVERIFIED. Two numbers were in circulation for that component value: a bare
CineCameraActor measured at 90.0, and W7 measuring cine_fov=37.5 on 59 live cutscene samples.
Both cannot be the authored value, and nothing in the authoring path writes it -- a grep of
every script under _staging/build finds `field_of_view` only in READ positions
(w5_camcut_pie.py:402, w7_camcut_pie.py:434, cutscene_camcut_pie.py:402).

So this script answers, with a log line for each:
  Q1  What does a BARE ACineCameraActor spawn with?
  Q2  Where does 37.5 live -- class default, film-back/focal-length derivation, or the asset?
  Q3  Does a raw set_editor_property('field_of_view', V) actually survive, or is it overwritten
      by UCineCameraComponent::RecalcDerivedData (CineCameraComponent.cpp:534 assigns
      FieldOfView = GetHorizontalFieldOfViewInternal(...), and it runs from the ctor :61,
      PostInitProperties :134 and PostLoad :146)?

Q3 matters more than it looks. On a CineCameraComponent the FOV is a DERIVED value, so a write
that does not also fix the focal length is not an authored lens -- it is a value that survives
until the next load and then reverts. That is the project's own "silent no-op that survives save
and reload" pattern, and it would make the certification gate certify a frame that never renders.

RECEIPT: _staging/w11b_fov_truth.json
STRICT OWNERSHIP: read-only. Writes no asset, no level, no sequence. Spawns one throwaway
CineCameraActor into the startup level and destroys it.
"""
import json
import math
import os
import traceback

import unreal

OUT = r"E:/GNight/_staging/w11b_fov_truth.json"

# ---- values under test -------------------------------------------------
SHOT_HALF_FOV_H = 17.7      # author_cutscenes.py:737, HORIZONTAL HALF-ANGLE
W7_MEASURED = 37.5          # w7_camcut_pie.py:434, read off the live cine camera component
BASE_CLASS_DEFAULT = 90.0   # UCameraComponent, CameraComponent.cpp:79

R = {"shot_half_fov_h": SHOT_HALF_FOV_H, "w7_measured": W7_MEASURED,
     "bare_spawn": {}, "write_roundtrip": {}, "sequences": {}, "errors": []}


def say(m):
    unreal.log("[GNLog] w11b fov %s" % m)


def safe(fn, *a, **kw):
    """Never let a probe crash the run. Returns ('ok', value) or ('err', 'Type: msg')."""
    try:
        return ("ok", fn(*a, **kw))
    except Exception as exc:                                    # noqa: BLE001
        return ("err", "%s: %s" % (type(exc).__name__, str(exc)[:160]))


def read_cam(cam):
    """Every field that can decide the rendered horizontal half-angle."""
    out = {}
    for prop in ("field_of_view", "current_focal_length", "aspect_ratio",
                 "current_horizontal_fov"):
        st, v = safe(cam.get_editor_property, prop)
        out[prop] = round(v, 4) if (st == "ok" and isinstance(v, (int, float))) else v
    for prop in ("filmback", "lens_settings", "crop_settings"):
        st, v = safe(cam.get_editor_property, prop)
        if st == "err":
            out[prop] = v
            continue
        sub = {}
        for p2 in ("sensor_width", "sensor_height", "sensor_aspect_ratio",
                   "squeeze_factor", "min_focal_length", "max_focal_length", "aspect_ratio"):
            st2, v2 = safe(v, "get_editor_property", p2) if hasattr(v, "get_editor_property") \
                else ("err", "no get_editor_property")
            sub[p2] = round(v2, 5) if (st2 == "ok" and isinstance(v2, (int, float))) else v2
        out[prop] = sub
    st, h = safe(cam.get_horizontal_field_of_view)
    out["get_horizontal_field_of_view"] = round(h, 4) if st == "ok" else h
    st, v = safe(cam.get_vertical_field_of_view)
    out["get_vertical_field_of_view"] = round(v, 4) if st == "ok" else v
    return out


def hfov_from_filmback(sensor_w, focal, squeeze=1.0):
    """UCineCameraComponent::GetHorizontalFieldOfViewInternal, CineCameraComponent.cpp:286-302.
    HFOV = 2*atan(CropedSensorWidth * 1 / (2*FocalLength)), CropedSensorWidth = width*squeeze."""
    if not sensor_w or not focal or focal <= 0:
        return None
    return math.degrees(2.0 * math.atan((sensor_w * squeeze) / (2.0 * focal)))


# ======================================================================
# Q1 -- bare spawn
# ======================================================================
say("Q1 bare CineCameraActor spawn")
actor = None
try:
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = sub.spawn_actor_from_class(
        unreal.CineCameraActor, unreal.Vector(0.0, 0.0, 50000.0))
    if actor is None:
        R["errors"].append("Q1: spawn_actor_from_class returned None")
    else:
        comps = actor.get_components_by_class(unreal.CineCameraComponent)
        say("Q1 components CineCameraComponent=%d" % len(comps))
        if not comps:
            R["errors"].append("Q1: no CineCameraComponent on the spawned actor")
        else:
            cam = comps[0]
            bare = read_cam(cam)
            bare["actor_class"] = actor.get_class().get_name()
            R["bare_spawn"] = bare
            say("Q1 BARE field_of_view=%.4f focal=%.4f  (base UCameraComponent default is %.1f)"
                % (bare.get("field_of_view") if isinstance(bare.get("field_of_view"), float) else -1,
                   bare.get("current_focal_length") if isinstance(bare.get("current_focal_length"), float) else -1,
                   BASE_CLASS_DEFAULT))

            # ---------------------------------------------------
            # Q3 -- does a raw property write survive RecalcDerivedData?
            # ---------------------------------------------------
            say("Q3 raw set_editor_property('field_of_view', %.1f) then force a recalc" % (SHOT_HALF_FOV_H * 2))
            steps = []
            st, _ = safe(cam.set_editor_property, "field_of_view", SHOT_HALF_FOV_H * 2.0)
            steps.append({"step": "set_editor_property(field_of_view=35.4)", "status": st})
            st, v = safe(cam.get_editor_property, "field_of_view")
            steps.append({"step": "immediate read-back", "status": st, "field_of_view": v})

            # RecalcDerivedData is what PostLoad runs (CineCameraComponent.cpp:146). Calling the
            # focal-length setter routes through it (:275-279), which is the same overwrite a
            # save+reload would perform.
            f = cam.get_editor_property("current_focal_length") \
                if cam.get_editor_property("current_focal_length") else 50.0
            st, _ = safe(cam.set_current_focal_length, f)
            steps.append({"step": "set_current_focal_length(same value) -> RecalcDerivedData",
                          "status": st})
            st, v = safe(cam.get_editor_property, "field_of_view")
            steps.append({"step": "read-back AFTER recalc", "status": st, "field_of_view": v})
            R["write_roundtrip"]["steps"] = steps

            # What focal length AUTHORS 35.4 on this film-back? SetFieldOfLength back-solves it
            # at CineCameraComponent.cpp:262-272; that inverse is the only way to author a lens
            # that survives PostLoad.
            fb = bare.get("filmback") or {}
            sw = fb.get("sensor_width")
            lz = bare.get("lens_settings") or {}
            sq = lz.get("squeeze_factor") or 1.0
            crop = bare.get("crop_settings") or {}
            ca = crop.get("aspect_ratio") or 0.0
            eff_w = sw * sq if sw else None
            if eff_w and ca > 0.0:
                desq = sw * sq / fb.get("sensor_height") if fb.get("sensor_height") else 0.0
                if desq and ca < desq:
                    eff_w *= ca / desq
            need_focal = (eff_w / 2.0) / math.tan(math.radians(SHOT_HALF_FOV_H)) \
                if eff_w else None
            R["write_roundtrip"]["effective_sensor_width_mm"] = round(eff_w, 5) if eff_w else None
            R["write_roundtrip"]["focal_length_for_half_fov_17_7_mm"] = \
                round(need_focal, 4) if need_focal else None
            R["write_roundtrip"]["lens_min_max"] = [lz.get("min_focal_length"), lz.get("max_focal_length")]
            say("Q3 need focal=%.4f mm for half-FOV %.1f (eff sensor width %.4f mm)"
                % (need_focal or -1, SHOT_HALF_FOV_H, eff_w or -1))
except Exception:                                                 # noqa: BLE001
    R["errors"].append("Q1 exception: %s" % traceback.format_exc()[-600:])

# ======================================================================
# Q2 -- where does 37.5 live?
# ======================================================================
say("Q2 read the three shipped sequences' spawnable camera templates")
try:
    for name in ("CS_01_Gate", "CS_02_Factory", "CS_03_Dawn"):
        path = "/Game/GrandpaNight/Cutscenes/%s" % name
        rec = {"asset_path": path}
        seq = unreal.load_asset(path)
        if seq is None:
            rec["error"] = "load_asset returned None"
            R["sequences"][name] = rec
            continue
        subsys = unreal.get_editor_subsystem(unreal.LevelSequenceEditorSubsystem)
        st, binds = safe(unreal.MovieSceneSequenceExtensions.get_bindings, seq)
        rec["get_bindings_status"] = st
        cams = []
        if st == "ok":
            for b in binds:
                st2, tmpl = safe(b.get_object_template)
                is_cam = False
                cls_name = None
                if st2 == "ok" and tmpl is not None:
                    try:
                        cls_name = tmpl.get_class().get_name()
                        is_cam = issubclass(tmpl.get_class(), unreal.CineCameraActor) \
                            if isinstance(tmpl.get_class(), type) else False
                    except Exception:                          # noqa: BLE001
                        is_cam = cls_name == "CineCameraActor"
                entry = {"binding_name": safe(b.get_name)[1], "template_status": st2,
                         "template_class": cls_name, "is_cine_camera": bool(is_cam)}
                if is_cam and tmpl is not None:
                    st3, comps = safe(tmpl.get_components_by_class, unreal.CineCameraComponent)
                    if st3 == "ok" and comps:
                        entry["camera"] = read_cam(comps[0])
                        c = entry["camera"]
                        say("Q2 %s field_of_view=%s focal=%s sensor_w=%s"
                            % (name, c.get("field_of_view"), c.get("current_focal_length"),
                               (c.get("filmback") or {}).get("sensor_width")))
                    else:
                        entry["camera_error"] = comps
                cams.append(entry)
        rec["bindings"] = cams
        R["sequences"][name] = rec
except Exception:                                                 # noqa: BLE001
    R["errors"].append("Q2 exception: %s" % traceback.format_exc()[-600:])

# ======================================================================
# cleanup -- leave the level as found
# ======================================================================
if actor is not None:
    try:
        unreal.get_editor_subsystem(unreal.EditorActorSubsystem).destroy_actor(actor)
        say("cleanup destroyed the probe actor")
    except Exception:                                             # noqa: BLE001
        R["errors"].append("cleanup failed: %s" % traceback.format_exc()[-300:])

# ======================================================================
# the two candidate readings, side by side -- the report must not pick one silently
# ======================================================================
R["engine_semantics"] = {
    "UCameraComponent::FieldOfView default": "CameraComponent.cpp:79 -> 90.0",
    "is_FOV_full_or_half": "FULL horizontal FOV",
    "proof": "CameraStackTypes.cpp:331 HalfXFOV = DegreesToRadians(ViewInfo.FOV / 2.f); "
             ":339 MatrixHalfFOV = ViewInfo.FOV * PI / 360.0f  ('division by 360 instead of 180 "
             "because we want the half-FOV'); header CameraComponent.h:37 'The horizontal field "
             "of view (in degrees)'; CineCameraComponent.cpp:301 "
             "RadiansToDegrees(2.f * Atan(CropedSensorWidth/(2.f*CurrentFocalLength)))",
    "half_angle_for_half_fov_17_7": "field_of_view must be 35.4, not 17.7",
    "half_angle_implied_by_w7_37_5": (W7_MEASURED / 2.0),
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as fh:
    json.dump(R, fh, indent=2, default=str)
say("wrote %s" % OUT)
for e in R["errors"]:
    unreal.log_warning("[GNLog] w11b fov ERROR %s" % e)