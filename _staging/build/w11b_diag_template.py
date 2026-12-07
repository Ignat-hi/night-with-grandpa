"""w11b_diag_template.py -- why did the sequence templates report zero camera components,
and what is the measured effective sensor width?

Two independent problems from w11b_author_lens.py:
  1. `parse_kv(struct_text(filmback))` returned nothing for sensor_width, so the derivation
     crashed on None. The parse is unnecessary: HFOV = 2*atan(W/(2f)) is INVERTIBLE from the
     pair already measured on a bare spawn (focal 35.0 mm, HFOV 37.4974 deg).
  2. find_cam_templates() matched the binding by template_class but then got zero components
     back, so it reported 0 cameras. The binding EXISTS (w11b_fov_truth.json: binding_name
     CS_01_Gate_Cam, template_class CineCameraActor). So the failure is in how the TEMPLATE's
     components are reached, not in the sequence.

This script diagnoses (2) across every plausible route and prints which one works, and measures
(1) from the probe actor. Read-only apart from the throwaway probe actor.

RECEIPT: _staging/w11b_template_diag.json
"""
import json
import math
import os
import traceback

import unreal

OUT = r"E:/GNight/_staging/w11b_template_diag.json"
SEQS = ["CS_01_Gate", "CS_02_Factory", "CS_03_Dawn"]
R = {"sensor": {}, "template_routes": {}, "errors": []}


def say(m):
    unreal.log("[GNLog] w11b diag %s" % m)


def safe(fn, *a, **kw):
    try:
        return ("ok", fn(*a, **kw))
    except Exception as exc:                                    # noqa: BLE001
        return ("err", "%s: %s" % (type(exc).__name__, str(exc)[:180]))


# ======================================================================
# (1) effective sensor width, INVERTED from the measured bare spawn
# ======================================================================
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
probe = sub.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(0, 0, 50000))
comps = probe.get_components_by_class(unreal.CineCameraComponent)
cam = comps[0]
f0 = float(cam.get_editor_property("current_focal_length"))
hfov0 = float(cam.get_horizontal_field_of_view())
# HFOV = 2*atan(W/(2f))  ->  W = 2*f*tan(HFOV/2)
W = 2.0 * f0 * math.tan(math.radians(hfov0) / 2.0)
TARGET = 35.4
f_target = W / (2.0 * math.tan(math.radians(TARGET) / 2.0))
R["sensor"] = {
    "measured_focal_mm": f0,
    "measured_get_horizontal_field_of_view": round(hfov0, 4),
    "implied_effective_sensor_width_mm": round(W, 6),
    "target_field_of_view": TARGET,
    "focal_length_for_target_mm": round(f_target, 4),
    "check": "HFOV at focal %.4f -> %.4f (want %.2f)" % (
        f_target, math.degrees(2 * math.atan(W / (2 * f_target))), TARGET),
    "clamp_min": safe(cam.get_editor_property, "lens_settings")[1],
    "clamp_max": safe(cam.get_editor_property, "lens_settings")[1],
}
say("W=%.6f mm, focal for FOV %.1f = %.4f mm" % (W, TARGET, f_target))
sub.destroy_actor(probe)

# ======================================================================
# (2) how do you reach a SPAWNABLE TEMPLATE's camera component?
# ======================================================================
for name in SEQS:
    path = "/Game/GrandpaNight/Cutscenes/%s" % name
    rec = {}
    seq = unreal.load_asset(path)
    st, binds = safe(unreal.MovieSceneSequenceExtensions.get_bindings, seq)
    if st != "ok":
        rec["get_bindings"] = st
        R["template_routes"][name] = rec
        continue
    for b in binds:
        st2, tmpl = safe(b.get_object_template)
        if st2 != "ok" or tmpl is None:
            continue
        try:
            cls_name = tmpl.get_class().get_name()
        except Exception:                                        # noqa: BLE001
            cls_name = "<unknown>"
        if cls_name != "CineCameraActor":
            continue
        entry = {"template_class": cls_name, "routes": {}}

        # Route A: the one that returned zero before.
        st3, c1 = safe(tmpl.get_components_by_class, unreal.CineCameraComponent)
        entry["routes"]["A_get_components_by_class_CineCameraComponent"] = {
            "status": st3, "count": len(c1) if st3 == "ok" else None,
            "msg": str(c1)[:120] if st3 != "ok" else None}

        # Route B: base CameraComponent.
        st4, c2 = safe(tmpl.get_components_by_class, unreal.CameraComponent)
        entry["routes"]["B_get_components_by_class_CameraComponent"] = {
            "status": st4, "count": len(c2) if st4 == "ok" else None}
        if st4 == "ok" and c2:
            entry["routes"]["B_component_class"] = c2[0].get_class().get_name()

        # Route C: single-component accessor.
        st5, c3 = safe(tmpl.get_component_by_class, unreal.CineCameraComponent)
        entry["routes"]["C_get_component_by_class"] = {
            "status": st5, "found": c3 is not None if st5 == "ok" else None,
            "msg": str(c3)[:120] if st5 != "ok" else None}

        # Route D: is it reachable as a plain object at all?
        st6, path6 = safe(tmpl.get_path_name)
        entry["routes"]["D_path"] = {"status": st6, "value": str(path6)[:160]}

        # Route E: the binding itself exposes the template's component?
        st7, has = safe(hasattr, tmpl, "get_components_by_class")
        entry["routes"]["E_hasattr_get_components_by_class"] = has

        # Route F: what happens if we ask for ALL components?
        st8, c4 = safe(tmpl.get_components_by_class, unreal.ActorComponent)
        entry["routes"]["F_all_ActorComponent"] = {
            "status": st8,
            "classes": [x.get_class().get_name() for x in c4] if st8 == "ok" else None}

        say("%s A=%s B=%s C=%s" % (name,
                                   entry["routes"]["A_get_components_by_class_CineCameraComponent"]["count"],
                                   entry["routes"]["B_get_components_by_class_CameraComponent"]["count"],
                                   entry["routes"]["C_get_component_by_class"]))
        rec = entry
    R["template_routes"][name] = rec

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as fh:
    json.dump(R, fh, indent=2, default=str)
say("wrote %s" % OUT)
for e in R["errors"]:
    unreal.log_warning("[GNLog] w11b diag ERROR %s" % e)