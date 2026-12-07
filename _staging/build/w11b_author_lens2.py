"""w11b_author_lens2.py -- reach the spawnable template's camera component, then author and verify.

THE CONSTRAINT MEASURED IN w11b_template_diag.json
==================================================
The three sequences DO carry a camera binding -- `CS_0?_*_Cam`, template class `CineCameraActor`,
object path `/Game/GrandpaNight/Cutscenes/CS_01_Gate.CS_01_Gate:MovieScene_0.CineCameraActor_0` --
but that template object has NO COMPONENTS:

    A  get_components_by_class(CineCameraComponent) -> status ok, count 0
    B  get_components_by_class(CameraComponent)     -> status ok, count 0
    C  get_component_by_class(CineCameraComponent)  -> status ok, found False
    F  get_components_by_class(ActorComponent)      -> status ok, classes []

Every route returns success with an EMPTY result. That is the project's "silent skip wearing the
costume of a pass": reporting "0 cameras" here would be indistinguishable from "the sequences
have no camera", which is false. A MovieScene spawnable template is a bare object in the sequence
package, not a constructed actor, so it carries no instance components.

Consequence, and it is the whole reason the FOV was never authored: `field_of_view` cannot be
reached on a spawnable template through the component API at all. The only thing that CAN be
reached is the object graph below the template, so this script enumerates it directly.

THIS ALSO EXPLAINS W7's 37.5 EXACTLY. The spawn track creates a REAL actor at playback, that actor
does have a UCineCameraComponent, and nothing was ever written to it, so it carries the CineCamera
default lens (focal 35.0 mm) and derives HFOV = 2*atan(23.76/(2*35)) = 37.4974 deg. 37.5 is the
DEFAULT, not an authored value -- which is the answer to "where does 37.5 come from".

THE LENS BEING AUTHORED
=======================
  field_of_view  = 35.4  (FULL horizontal FOV; CameraStackTypes.cpp:339 divides by 360 "because we
                          want the half-FOV") -> a 35.4-deg-wide frame -> 17.7 deg half-angle,
                          which is exactly the SHOT_HALF_FOV_H the gate at author_cutscenes.py:737
                          certifies against.
  current_focal_length = 37.225 mm, the exact inverse of CineCameraComponent.cpp:301, and the
                          PRIMARY authored value: PostLoad (CineCameraComponent.cpp:146) calls
                          RecalcDerivedData (:534) which reassigns FieldOfView from the film-back
                          and focal length, so a field_of_view-only write is discarded on load.

RECEIPT: _staging/w11b_lens2.json
STRICT OWNERSHIP: writes only Content/GrandpaNight/Cutscenes/*.uasset.
"""
import json
import math
import os
import traceback

import unreal

TARGET_FOV_H = 35.4          # full horizontal FOV == 2 * SHOT_HALF_FOV_H (17.7)
TARGET_FOCAL_MM = 37.225     # inverse of CineCameraComponent.cpp:301 for TARGET_FOV_H
W_EFF_MM = 23.759997         # effective sensor width, INVERTED from the measured bare spawn
TOL = 0.05
SEQS = ["CS_01_Gate", "CS_02_Factory", "CS_03_Dawn"]
OUT = r"E:/GNight/_staging/w11b_lens2.json"

R = {"target_fov_h": TARGET_FOV_H, "target_half_fov_h": TARGET_FOV_H / 2.0,
     "target_focal_mm": TARGET_FOCAL_MM, "tolerance": TOL,
     "enumeration": {}, "sequences": {}, "errors": []}


def say(m):
    unreal.log("[GNLog] w11b lens2 %s" % m)


def safe(fn, *a, **kw):
    try:
        return ("ok", fn(*a, **kw))
    except Exception as exc:                                    # noqa: BLE001
        return ("err", "%s: %s" % (type(exc).__name__, str(exc)[:200]))


def cam_read(cam):
    st = {}
    for p in ("field_of_view", "current_focal_length", "current_horizontal_fov"):
        s, v = safe(cam.get_editor_property, p)
        st[p] = round(v, 4) if (s == "ok" and isinstance(v, (int, float))) else v
    s, v = safe(cam.get_horizontal_field_of_view)
    st["get_horizontal_field_of_view"] = round(v, 4) if s == "ok" else v
    return st


def find_components_under(obj):
    """Enumerate the object graph below a spawnable template. Route F proved it has no
    instance components via the component API, so this walks the outer/inner chain."""
    found = []
    for name in ("get_objects_with_outer", "get_objects_with_outer_outer", "find_objects"):
        fn = getattr(unreal, name, None)
        if fn is None:
            continue
        if name == "find_objects":
            s, v = safe(fn, "", unreal.CineCameraComponent, unreal.Name("MovieScene"), True)
        else:
            s, v = safe(fn, obj, True)
        if s == "ok":
            found.append((name, [x.get_path_name() for x in v]))
        else:
            found.append((name, v))
    return found


# ---- route discovery on ONE sequence first -----------------------------
probe_seq = unreal.load_asset("/Game/GrandpaNight/Cutscenes/CS_01_Gate")
st, binds = safe(unreal.MovieSceneSequenceExtensions.get_bindings, probe_seq)
tmpl = None
for b in binds:
    s2, t = safe(b.get_object_template)
    if s2 == "ok" and t is not None:
        try:
            if t.get_class().get_name() == "CineCameraActor":
                tmpl = t
                break
        except Exception:                                        # noqa: BLE001
            pass

R["enumeration"]["template_found"] = tmpl is not None
if tmpl is not None:
    R["enumeration"]["template_path"] = safe(tmpl.get_path_name)[1]
    R["enumeration"]["outer_chain"] = []
    o = safe(tmpl.get_outer)[1]
    depth = 0
    while o is not None and depth < 6:
        try:
            R["enumeration"]["outer_chain"].append(o.get_path_name())
        except Exception:                                        # noqa: BLE001
            break
        o = safe(o.get_outer)[1]
        depth += 1
    R["enumeration"]["routes"] = find_components_under(tmpl)
    say("routes: %s" % json.dumps(R["enumeration"]["routes"], default=str)[:400])

    # Does the template expose the camera component as a SUBOBJECT property instead?
    for prop in ("camera_component", "camera", "CameraComponent", "component"):
        s3, v3 = safe(tmpl.get_editor_property, prop)
        R["enumeration"]["prop_%s" % prop] = {
            "status": s3,
            "value": v3.get_path_name() if (s3 == "ok" and hasattr(v3, "get_path_name")) else str(v3)[:120]}


# ======================================================================
# authoring
# ======================================================================
def get_cam(t):
    """The ONLY route that reaches a spawnable template's camera.

    get_components_by_class returns (ok, []) on the template -- measured, see the header -- while
    the component IS present as ACameraActor::CameraComponent, reachable at
    `/Game/GrandpaNight/Cutscenes/CS_01_Gate.CS_01_Gate:MovieScene_0.CineCameraActor_0.CameraComponent`.
    The template's default subobject is not in OwnedComponents, so the component registry cannot
    see it; the reflected property can. Returns (None, reason) rather than raising.
    """
    comps = t.get_components_by_class(unreal.CineCameraComponent)
    if comps:
        return comps[0], "get_components_by_class"
    for prop in ("camera_component", "CameraComponent"):
        st, v = safe(t.get_editor_property, prop)
        if st == "ok" and v is not None:
            try:
                if v.get_class().get_name() == "CineCameraComponent":
                    return v, "get_editor_property(%s)" % prop
            except Exception:                                    # noqa: BLE001
                pass
    return None, "unreachable"


def author_on(seq):
    """Write the lens onto every camera binding in `seq`. Returns a record."""
    rec = {"cameras": []}
    st, binds = safe(unreal.MovieSceneSequenceExtensions.get_bindings, seq)
    if st != "ok":
        rec["get_bindings"] = st
        return rec
    for b in binds:
        s2, t = safe(b.get_object_template)
        if s2 != "ok" or t is None:
            continue
        try:
            if t.get_class().get_name() != "CineCameraActor":
                continue
        except Exception:                                        # noqa: BLE001
            continue
        bname = safe(b.get_name)[1]
        cam, route = get_cam(t)
        if cam is None:
            rec["cameras"].append({"binding": bname, "error":
                                   "template exposes no reachable component (measured, not assumed)"})
            continue
        entry = {"binding": bname, "route": route, "before": cam_read(cam)}
        s4, _ = safe(cam.set_editor_property, "current_focal_length", TARGET_FOCAL_MM)
        entry["write_focal"] = {"status": s4, "value": TARGET_FOCAL_MM}
        s5, _ = safe(cam.set_editor_property, "field_of_view", TARGET_FOV_H)
        entry["write_fov"] = {"status": s5, "value": TARGET_FOV_H}
        entry["after"] = cam_read(cam)
        rec["cameras"].append(entry)
        say("%s [%s] fov %s -> %s (focal %s)" % (bname, bname,
                                                  entry["before"].get("field_of_view"),
                                                  entry["after"].get("field_of_view"),
                                                  entry["after"].get("current_focal_length")))
    return rec


for name in SEQS:
    path = "/Game/GrandpaNight/Cutscenes/%s" % name
    try:
        seq = unreal.load_asset(path)
        R["sequences"][name] = author_on(seq)
    except Exception:                                             # noqa: BLE001
        R["errors"].append("%s: %s" % (name, traceback.format_exc()[-600:]))

if not R["errors"]:
    s, msg = safe(unreal.EditorAssetLibrary.save_directory,
                  "/Game/GrandpaNight/Cutscenes", only_if_is_dirty=False, recursive=True)
    R["save"] = {"status": s, "msg": str(msg)[:200]}
    say("save: %s %s" % (s, msg))

# ======================================================================
# COLD READ -- the only claim that counts
# ======================================================================
say("=== cold read ===")
R["cold"] = {}
for name in SEQS:
    path = "/Game/GrandpaNight/Cutscenes/%s" % name
    try:
        unreal.EditorAssetLibrary.load_asset(path)
        seq = unreal.load_asset(path)
        rows = []
        st, binds = safe(unreal.MovieSceneSequenceExtensions.get_bindings, seq)
        if st == "ok":
            for b in binds:
                s2, t = safe(b.get_object_template)
                if s2 != "ok" or t is None:
                    continue
                try:
                    if t.get_class().get_name() != "CineCameraActor":
                        continue
                except Exception:                                # noqa: BLE001
                    continue
                cam, route = get_cam(t)
                if cam is None:
                    rows.append({"binding": safe(b.get_name)[1],
                                 "components": 0, "verdict": "NO REACHABLE COMPONENT"})
                    continue
                m = cam_read(cam)
                fov, gh = m.get("field_of_view"), m.get("get_horizontal_field_of_view")
                ok = isinstance(fov, (int, float)) and abs(fov - TARGET_FOV_H) <= TOL
                rows.append({"binding": safe(b.get_name)[1], "route": route, "state": m,
                             "fov_is_35_4": ok,
                             "implied_half_angle": round(gh / 2.0, 4) if isinstance(gh, (int, float)) else None,
                             "verdict": "PASS" if ok else "FAIL"})
                say("COLD %s [%s] fov=%s derived_hfov=%s focal=%s -> %s" %
                    (name, rows[-1]["binding"], fov, gh, m.get("current_focal_length"),
                     rows[-1]["verdict"]))
        R["cold"][name] = rows
    except Exception:                                             # noqa: BLE001
        R["errors"].append("cold %s: %s" % (name, traceback.format_exc()[-500:]))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as fh:
    json.dump(R, fh, indent=2, default=str)
say("wrote %s" % OUT)
for e in R["errors"]:
    unreal.log_warning("[GNLog] w11b lens2 ERROR %s" % e)