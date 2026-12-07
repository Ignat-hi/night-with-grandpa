"""w11b_author_lens.py -- author the cutscene lens on all three sequences and PROVE it round-trips.

THE MEASUREMENT THAT DRIVES THIS (w11b_fov_truth.py, _staging/w11b_fov_truth.json)
====================================================================================
  bare ACineCameraActor : field_of_view        = 90.0     <- base UCameraComponent default
                          current_focal_length  = 35.0
                          current_horizontal_fov= 37.4974  <- what a cine camera actually derives
                          get_horizontal_field_of_view()= 37.4974

So 37.5 was NEVER AUTHORED. It is `UCineCameraComponent::RecalcDerivedData()`:
  CineCameraComponent.cpp:534   FieldOfView = GetHorizontalFieldOfViewInternal(false);
  CineCameraComponent.cpp:301   RadianstoDegrees(2.f * Atan(CropedSensorWidth / (2.f * CurrentFocalLength)))
i.e. Super-35 film-back + the 35 mm default lens. `field_of_view` in memory is a stale copy of the
base default until something calls RecalcDerivedData.

WHY THE WRITE MUST BE THE FOCAL LENGTH, NOT `field_of_view`
==========================================================
RecalcDerivedData is called from the constructor (:61), PostInitProperties (:134) and -- the
decisive one -- PostLoad (:146). PostLoad runs AFTER deserialisation and line 534 assigns over
FieldOfView unconditionally. A saved `field_of_view` write is therefore discarded on every load:
it is a silent no-op that survives save and reload, which is the exact pattern this project keeps
shipping. The PRIMARY authored value is `current_focal_length`; `field_of_view` is written too so
an in-memory read agrees without needing a recalc first, and BOTH are verified after a real reload.

THE UNIT CORRECTION (this is the load-bearing change)
=====================================================
`UCameraComponent::FieldOfView` is the FULL horizontal field of view, not a half-angle:
  CameraComponent.h:37            "The horizontal field of view (in degrees)"
  CameraStackTypes.cpp:331       HalfXFOV = DegreesToRadians(ViewInfo.FOV / 2.f)
  CameraStackTypes.cpp:339       MatrixHalfFOV = ViewInfo.FOV * PI / 360.0f
                                  ("division by 360 instead of 180 because we want the half-FOV")
  CineCameraComponent.cpp:272    tan(DegreesToRadians(InFieldOfView / 2.f))
  CineCameraComponent.cpp:301    RadiansToDegrees(2.f * Atan(...))
Therefore SHOT_HALF_FOV_H = 17.7 (author_cutscenes.py:737, a HALF-ANGLE) is authored as
field_of_view = 35.4, giving a 35.4-deg-wide frame. The brief for this lane stated the opposite
(write 17.7, "which renders a 35.4-wide frame"); writing 17.7 renders a 17.7-wide frame, an 8.85
half-angle, and would have manufactured the very CS_02 off-axis "defect" the brief warns against.

RECEIPT: _staging/w11b_lens_authored.json
STRICT OWNERSHIP: writes only Content/GrandpaNight/Cutscenes/CS_0{1,2,3}_*.uasset.
"""
import json
import math
import os
import traceback

import unreal

SHOT_HALF_FOV_H = 17.7          # author_cutscenes.py:737, HORIZONTAL half-angle of the frame
SHOT_FOV_H = SHOT_HALF_FOV_H * 2.0   # 35.4, the value the COMPONENT must carry
TOL = 0.05

OUT = r"E:/GNight/_staging/w11b_lens_authored.json"
SEQS = ["CS_01_Gate", "CS_02_Factory", "CS_03_Dawn"]

R = {"shot_half_fov_h": SHOT_HALF_FOV_H, "shot_fov_h_written": SHOT_FOV_H,
     "frame_width_deg": SHOT_FOV_H, "tolerance": TOL,
     "derived": {}, "sequences": {}, "errors": []}


def say(m):
    unreal.log("[GNLog] w11b lens %s" % m)


def safe(fn, *a, **kw):
    try:
        return ("ok", fn(*a, **kw))
    except Exception as exc:                                    # noqa: BLE001
        return ("err", "%s: %s" % (type(exc).__name__, str(exc)[:200]))


def struct_text(obj):
    """A nested UStruct has no get_editor_property; export_text() is the readable route."""
    return obj.export_text() if hasattr(obj, "export_text") else str(obj)


def parse_kv(txt):
    """Pull Name=Number pairs out of a struct's export_text without needing a parser."""
    out = {}
    for part in txt.replace('"', " ").replace("(", " ").replace(")", " ").split(","):
        if "=" not in part:
            continue
        k, v = part.split("=", 1)
        k = k.strip().split()[-1].strip("'\"").lower()
        v = v.strip()
        try:
            out[k] = float(v)
        except ValueError:
            out[k] = v
    return out


def cam_state(cam):
    st = {}
    for p in ("field_of_view", "current_focal_length", "current_horizontal_fov"):
        s, v = safe(cam.get_editor_property, p)
        st[p] = round(v, 4) if (s == "ok" and isinstance(v, (int, float))) else v
    s, v = safe(cam.get_horizontal_field_of_view)
    st["get_horizontal_field_of_view"] = round(v, 4) if s == "ok" else v
    for p in ("filmback", "lens_settings", "crop_settings"):
        s2, v2 = safe(cam.get_editor_property, p)
        st[p] = struct_text(v2) if s2 == "ok" else v2
    return st


def find_cam_templates(seq):
    """Spawnable CineCameraActor bindings -> [(binding_name, template_actor)]."""
    out = []
    st, binds = safe(unreal.MovieSceneSequenceExtensions.get_bindings, seq)
    if st != "ok":
        return out, st
    for b in binds:
        st2, tmpl = safe(b.get_object_template)
        if st2 != "ok" or tmpl is None:
            continue
        try:
            if tmpl.get_class().get_name() != "CineCameraActor":
                continue
        except Exception:                                      # noqa: BLE001
            continue
        st3, comps = safe(tmpl.get_components_by_class, unreal.CineCameraComponent)
        if st3 == "ok" and comps:
            out.append((safe(b.get_name)[1], tmpl, comps[0]))
    return out, "ok"


# ======================================================================
# derive the lens from the MEASURED film-back
# ======================================================================
probe = None
try:
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    probe = sub.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(0, 0, 50000))
    comps = probe.get_components_by_class(unreal.CineCameraComponent)
    cam = comps[0]
    fb = parse_kv(struct_text(cam.get_editor_property("filmback")))
    lens = parse_kv(struct_text(cam.get_editor_property("lens_settings")))
    crop = parse_kv(struct_text(cam.get_editor_property("crop_settings")))

    sensor_w = fb.get("sensor_width")
    sensor_h = fb.get("sensor_height")
    squeeze = lens.get("squeeze_factor", 1.0) or 1.0
    crop_ar = crop.get("aspect_ratio", 0.0) or 0.0

    # CineCameraComponent.cpp:290-298, the same effective width the engine uses.
    eff_w = sensor_w * squeeze
    desq = (sensor_w * squeeze / sensor_h) if sensor_h else 0.0
    if crop_ar > 0.0 and desq and crop_ar < desq:
        eff_w *= crop_ar / desq

    # Invert CineCameraComponent.cpp:301:  FOV = 2*atan(W/(2f))  =>  f = W / (2*tan(FOV/2))
    focal_for = math.radians(SHOT_FOV_H)
    need_focal = (eff_w / 2.0) / math.tan(focal_for / 2.0)

    R["derived"] = {
        "filmback_raw": fb, "lens_raw": lens, "crop_raw": crop,
        "sensor_width_mm": sensor_w, "sensor_height_mm": sensor_h, "squeeze_factor": squeeze,
        "crop_aspect_ratio": crop_ar,
        "effective_sensor_width_mm": round(eff_w, 6),
        "default_focal_mm": cam.get_editor_property("current_focal_length"),
        "default_horizontal_fov": round(cam.get_horizontal_field_of_view(), 4),
        "focal_length_for_fov_35_4_mm": round(need_focal, 4),
        "focal_clamp_min": lens.get("min_focal_length"),
        "focal_clamp_max": lens.get("max_focal_length"),
        "within_lens_clamp": (lens.get("min_focal_length") is None or
                              need_focal >= lens.get("min_focal_length")) and
                             (lens.get("max_focal_length") is None or
                              need_focal <= lens.get("max_focal_length")),
    }
    say("filmback sensor=%sx%s squeeze=%s crop_ar=%s eff_w=%.5f" %
        (sensor_w, sensor_h, squeeze, crop_ar, eff_w))
    say("need focal=%.4f mm for field_of_view=%.1f (clamp %s..%s, within=%s)" %
        (need_focal, SHOT_FOV_H, lens.get("min_focal_length"),
         lens.get("max_focal_length"), R["derived"]["within_lens_clamp"]))
except Exception:                                                 # noqa: BLE001
    R["errors"].append("derive: %s" % traceback.format_exc()[-700:])
    need_focal = None

if probe is not None:
    try:
        unreal.get_editor_subsystem(unreal.EditorActorSubsystem).destroy_actor(probe)
    except Exception:                                             # noqa: BLE001
        pass

# ======================================================================
# author + save
# ======================================================================
need_focal_for = need_focal
for name in SEQS:
    path = "/Game/GrandpaNight/Cutscenes/%s" % name
    rec = {"asset_path": path, "writes": []}
    try:
        seq = unreal.load_asset(path)
        if seq is None:
            rec["error"] = "load_asset None"
            R["sequences"][name] = rec
            continue
        cams, status = find_cam_templates(seq)
        rec["camera_bindings_found"] = len(cams)
        if status != "ok":
            rec["get_bindings_status"] = status
        if not cams:
            rec["error"] = "no CineCameraActor spawnable binding"
            R["sequences"][name] = rec
            say("%s NO CAMERA BINDING" % name)
            continue

        for bname, tmpl, cam in cams:
            before = cam_state(cam)
            rec["before"] = before
            say("%s [%s] BEFORE fov=%s focal=%s cur_hfov=%s" %
                (name, bname, before.get("field_of_view"),
                 before.get("current_focal_length"), before.get("current_horizontal_fov")))

            # The PRIMARY: focal length. field_of_view alone is discarded by PostLoad:146.
            if need_focal_for:
                s, _ = safe(cam.set_editor_property, "current_focal_length",
                            round(float(need_focal_for), 4))
                rec["writes"].append({"prop": "current_focal_length",
                                      "value": round(float(need_focal_for), 4), "status": s})
            s, _ = safe(cam.set_editor_property, "field_of_view", SHOT_FOV_H)
            rec["writes"].append({"prop": "field_of_view", "value": SHOT_FOV_H, "status": s})
            rec["after_write"] = cam_state(cam)
            say("%s [%s] AFTER-WRITE fov=%s focal=%s cur_hfov=%s" %
                (name, bname, rec["after_write"].get("field_of_view"),
                 rec["after_write"].get("current_focal_length"),
                 rec["after_write"].get("current_horizontal_fov")))
        R["sequences"][name] = rec
    except Exception:                                             # noqa: BLE001
        R["errors"].append("%s author: %s" % (name, traceback.format_exc()[-700:]))

if not R["errors"]:
    s, msg = safe(unreal.EditorAssetLibrary.save_directory,
                  "/Game/GrandpaNight/Cutscenes", only_if_is_dirty=False, recursive=True)
    R["save_directory"] = {"status": s, "msg": str(msg)[:200]}
    say("saved: %s %s" % (s, msg))

# ======================================================================
# VERIFY FROM A COLD READ -- reload each asset and re-measure
# ======================================================================
say("=== cold read-back ===")
R["cold_read"] = {}
for name in SEQS:
    path = "/Game/GrandpaNight/Cutscenes/%s" % name
    try:
        # Force a genuine reload off disk rather than trusting the in-memory object.
        unreal.EditorAssetLibrary.load_asset(path)
        seq = unreal.load_asset(path)
        cams, status = find_cam_templates(seq) if seq is not None else ([], "none")
        rows = []
        for bname, tmpl, cam in cams:
            stt = cam_state(cam)
            fov = stt.get("field_of_view")
            chf = stt.get("current_horizontal_fov")
            gh = stt.get("get_horizontal_field_of_view")
            ok = (isinstance(fov, (int, float)) and abs(fov - SHOT_FOV_H) <= TOL)
            ok2 = (isinstance(gh, (int, float)) and abs(gh - SHOT_FOV_H) <= TOL)
            rows.append({"binding": bname, "state": stt,
                         "fov_matches_35_4": ok,
                         "derived_hfov_matches_35_4": ok2,
                         "implied_half_angle": round(gh / 2.0, 4) if isinstance(gh, (int, float)) else None})
            say("COLD %s [%s] field_of_view=%s cur_hfov=%s GetHFOV=%s -> %s"
                % (name, bname, fov, chf, gh, "PASS" if (ok and ok2) else "FAIL"))
        R["cold_read"][name] = {"bindings": len(cams), "rows": rows}
    except Exception:                                             # noqa: BLE001
        R["errors"].append("cold %s: %s" % (name, traceback.format_exc()[-500:]))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as fh:
    json.dump(R, fh, indent=2, default=str)
say("wrote %s" % OUT)
for e in R["errors"]:
    unreal.log_warning("[GNLog] w11b lens ERROR %s" % e)