# -*- coding: utf-8 -*-
"""
w27_lightprobe.py -- read-only dump of every light actor in L_FactoryNight:
class, label, component mobility, static-shadowing-relevant props.

WHY: after the floor flip the factory floor renders concrete, and the frame shows the
engine's tiled diagonal "Preview" watermark.  Engine source: LightRendering.cpp:1948

    bDrawPreviewIndicator = ViewFamily.EngineShowFlags.PreviewShadowsIndicator
                            && !LightSceneInfo.IsPrecomputedLightingValid()
                            && LightSceneProxy.HasStaticShadowing();

-- the "Preview Shadows Indicator" drawn for Stationary/Static lights whose lighting has
not been built.  The six AAA_Task_* spots are STATIONARY (w27_fix_result.json).  This
probe lists the mobility of EVERY light actor in the map so a fix touches exactly the
lights that carry static shadowing (and leaves movable ones alone).

Marker : [w27] W27LIGHTPROBE DONE   (ok=1 when the census ran and identity asserts held)

Run:
  pwsh -NoProfile -File _staging/roadmap/w27/run_w27_nullrhi.ps1 `
    -Script _staging/roadmap/w27/w27_lightprobe.py `
    -Marker "[w27] W27LIGHTPROBE DONE" `
    -Json _staging/roadmap/w27/w27_lightprobe_result.json `
    -Log _staging/roadmap/w27/w27_lightprobe.log -TimeoutSeconds 600
"""

import json
import os
import sys
import traceback
from datetime import datetime, timezone

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.environ.get("W27_LIGHT_OUT") or os.path.join(HERE, "w27_lightprobe_result.json")
DONE_MARKER = "[w27] W27LIGHTPROBE DONE"
PREFIX = "[w27] W27LIGHTPROBE "

MAP_SHORT = os.environ.get("W27_LIGHT_MAP") or "L_FactoryNight"
MAP_PATH = "/Game/GrandpaNight/Maps/" + MAP_SHORT

LIGHT_PROPS = ("mobility", "intensity", "attenuation_radius", "cast_shadows",
               "inner_cone_angle", "outer_cone_angle", "temperature", "use_temperature",
               "source_radius", "indirect_lighting_intensity", "dynamic_shadow_distance_movable_light",
               "light_color", "specular_scale", "affects_world")

R = {
    "probe_version": "w27-lightprobe-1",
    "editor_pid": os.getpid(),
    "started_utc": None,
    "finished_utc": None,
    "engine_version": None,
    "map_identity": None,
    "actors_total": 0,
    "lights": [],
    "errors": [],
    "verdict": "FAIL",
    "ok": 0,
}


def iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def say(msg):
    line = PREFIX + str(msg)
    try:
        unreal.log(line)
    except Exception:
        pass
    try:
        print(line)
        sys.stdout.flush()
    except Exception:
        pass


def emit_done(ok, extra=""):
    line = "%s ok=%d%s" % (DONE_MARKER, int(ok), (" " + extra) if extra else "")
    try:
        unreal.log(line)
    except Exception:
        pass
    try:
        print(line)
        sys.stdout.flush()
    except Exception:
        pass


def write_json(path, obj):
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, indent=2, sort_keys=True)
            fh.write("\n")
    except Exception as exc:
        say("write_json failed: %r" % (exc,))


def plain(v):
    if isinstance(v, (bool, int, float, str)) or v is None:
        return v
    try:
        return str(v)
    except Exception:
        return "<unreadable>"


def actor_rotation(actor):
    try:
        r = actor.get_actor_rotation()
        return {"pitch": float(r.pitch), "yaw": float(r.yaw), "roll": float(r.roll)}
    except Exception as exc:
        return {"err": str(exc)}


def actor_location(actor):
    try:
        l = actor.get_actor_location()
        return {"x": float(l.x), "y": float(l.y), "z": float(l.z)}
    except Exception as exc:
        return {"err": str(exc)}


def main():
    R["started_utc"] = iso()
    try:
        R["engine_version"] = str(unreal.SystemLibrary.get_engine_version())
    except Exception:
        pass
    say("engine=%s pid=%s" % (R["engine_version"], R["editor_pid"]))

    # --- load map + identity assert (3 ways) -----------------------------------
    try:
        w0 = unreal.EditorLevelLibrary.get_editor_world()
    except Exception:
        w0 = None
    before = None
    try:
        if w0 is not None:
            before = str(unreal.GameplayStatics.get_current_level_name(w0, False))
    except Exception:
        pass
    say("map before: %s" % before)
    if before is None or MAP_SHORT not in before:
        try:
            lw = unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH)
            say("load_map returned %s" % (lw is not None))
        except Exception:
            R["errors"].append("load_map raised: " + traceback.format_exc()[-400:])
    try:
        w = unreal.EditorLevelLibrary.get_editor_world()
    except Exception:
        w = None
    ident = {"expected": MAP_SHORT, "way1": None, "way2": None, "way3": None}
    try:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        lvl = les.get_current_level() if les is not None else None
        if lvl is not None:
            ident["way1"] = str(lvl.get_path_name())
    except Exception as exc:
        ident["way1_err"] = str(exc)
    try:
        if w is not None:
            ident["way2"] = str(unreal.GameplayStatics.get_current_level_name(w, False))
            ident["way3"] = str(w.get_path_name())
    except Exception as exc:
        ident["way2_err"] = str(exc)
    ident["ok"] = all(
        v and (MAP_SHORT in str(v)) for v in (ident["way1"], ident["way2"], ident["way3"]))
    R["map_identity"] = ident
    say("identity ok=%s way1=%s way2=%s way3=%s" % (
        ident["ok"], ident["way1"], ident["way2"], ident["way3"]))
    if not ident["ok"] or w is None:
        R["errors"].append("map identity assert failed")
        R["finished_utc"] = iso()
        write_json(OUT_JSON, R)
        emit_done(0, "json=%s verdict=FAIL" % OUT_JSON)
        return

    # --- census -----------------------------------------------------------------
    actors = []
    try:
        eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        actors = list(eas.get_all_level_actors())
    except Exception:
        try:
            actors = list(unreal.EditorLevelLibrary.get_all_level_actors())
        except Exception:
            R["errors"].append("actor census failed: " + traceback.format_exc()[-400:])
    R["actors_total"] = len(actors)
    say("actors_total=%d" % len(actors))

    for a in actors:
        try:
            cls = a.get_class().get_name()
        except Exception:
            continue
        if "Light" not in cls:
            continue
        rec = {
            "class": cls,
            "label": None,
            "name": None,
            "location": actor_location(a),
            "rotation": actor_rotation(a),
            "components": [],
        }
        try:
            rec["label"] = a.get_actor_label()
        except Exception:
            pass
        try:
            rec["name"] = a.get_name()
        except Exception:
            pass
        comps = []
        try:
            comps = list(a.get_components_by_class(unreal.LightComponentBase))
        except Exception as exc:
            rec["comp_err"] = str(exc)
        for c in comps:
            crec = {"component": c.get_name(), "class": c.get_class().get_name(),
                    "props": {}, "errors": []}
            for p in LIGHT_PROPS:
                try:
                    crec["props"][p] = plain(c.get_editor_property(p))
                except Exception as exc:
                    crec["errors"].append("%s: %s" % (p, str(exc)[:80]))
            try:
                crec["static_shadowing"] = bool(c.has_static_shadowing())
            except Exception as exc:
                crec["static_shadowing"] = "ERR:%s" % (str(exc)[:80],)
            rec["components"].append(crec)
        R["lights"].append(rec)
        mob = ",".join(str(x["props"].get("mobility")) for x in rec["components"]) or "?"
        say("LIGHT %-16s %-16s %-10s mobility=%s loc=%s" % (
            rec["class"], rec["label"], rec["name"], mob,
            rec["location"]))

    # quick tally
    tal = {}
    for rec in R["lights"]:
        for c in rec["components"]:
            m = str(c["props"].get("mobility"))
            tal[m] = tal.get(m, 0) + 1
    R["mobility_tally"] = tal
    say("mobility tally: %s" % json.dumps(tal))

    R["finished_utc"] = iso()
    R["ok"] = 1 if (not R["errors"] and len(R["lights"]) > 0) else 0
    R["verdict"] = "PASS" if R["ok"] else "FAIL"
    write_json(OUT_JSON, R)
    say("VERDICT %s ok=%d lights=%d errors=%d" % (
        R["verdict"], R["ok"], len(R["lights"]), len(R["errors"])))
    emit_done(R["ok"], "json=%s verdict=%s" % (OUT_JSON, R["verdict"]))


try:
    main()
except Exception:
    tb = traceback.format_exc()
    R["errors"].append("fatal: " + tb.strip().splitlines()[-1])
    R["fatal_traceback"] = tb
    R["finished_utc"] = iso()
    try:
        write_json(OUT_JSON, R)
    except Exception:
        pass
    try:
        unreal.log_error("[w27] W27LIGHTPROBE FATAL\n" + tb)
    except Exception:
        pass
    emit_done(0, "json=%s verdict=FAIL" % OUT_JSON)
