# -*- coding: utf-8 -*-
r"""
w27_mobility_fix.py -- set every DIRECT light (Point/Spot/Directional/Rect) in the four
maps to MOVABLE so the engine's "Preview" Shadows Indicator can never be drawn.

WHY (measured 2026-12-17, receipts in _staging/roadmap/w27/)
------------------------------------------------------------
The post-floor-fix Factory frame shows the serif word "Preview" on the concrete floor.
w27_texprobe.py exported /Game/Art/AC_Concrete002/T_Concrete002_Color (clean concrete)
and /Engine/EditorMaterials/PreviewShadowIndicator (7 276 B, 512x512 -- literally the
word "Preview"), and the engine source names the path:
  LightRendering.cpp:1948  bDrawPreviewIndicator = EngineShowFlags.PreviewShadowsIndicator
                           && !LightSceneInfo.IsPrecomputedLightingValid()
                           && LightSceneProxy.HasStaticShadowing();
  LightFunctionRendering.cpp:291  RenderPreviewShadowsIndicator -> GEngine->
                           PreviewShadowsIndicatorMaterial (MD_LightFunction)
  LightComponent.cpp:1561  IsPrecomputedLightingValid() = GetLightComponentMapBuildData() != NULL
                           && HasStaticShadowing();  HasStaticShadowing() = Mobility != Movable
  ShowFlagsValues.inl:343  SHOWFLAG_FIXED_IN_SHIPPING(0, PreviewShadowsIndicator, SFG_Visualize)
                           -- Shipping never draws it; editor and Development accept the
                           default-true flag (ShowFlags.h Init() memset-true, not in the
                           off-by-default list).
w27_lightprobe.py measured ALL 20/13/11/12 light components in the four maps STATIONARY,
and a byte scan of all four .umap files finds 0 MapBuildData / LightBuildData /
PrecomputedLighting strings -- no map has ever had lighting built (no Lightmass pass
exists in this project's pipeline).  So every stationary light is permanently "unbuilt"
and any non-shipping view of it may draw the Preview overlay.

THE FIX: a fully dynamic lighting setup -- direct lights MOVABLE. HasStaticShadowing()
is then false, IsPrecomputedLightingValid() short-circuits true, and the indicator is
never drawn. No other property is changed (intensity / cast_shadows / colour / cones
are read back identical).

THIS SCRIPT (ONE editor session, -nullrhi, edits + saves)
  for each of L_FactoryNight, L_ParkNight, L_HomeDawn, L_TowerNight:
  1. load the map via EditorLoadingAndSavingUtils.load_map and assert identity three
     independent ways (get_current_level path, get_current_level_name, world path).
  2. enumerate every ULightComponent subclass on every actor
     (EditorActorSubsystem.get_all_level_actors -> get_components_by_class(LightComponent));
     SkyLightComponent is NOT a ULightComponent subclass and is left untouched.
  3. snapshot mobility / intensity / cast_shadows per component.
  4. for every component whose mobility != MOVABLE: comp.set_mobility(MOVABLE), read back.
  5. snapshot after-apply (props unchanged), save_current_level().
  6. RELOAD the map from disk (LevelEditorSubsystem.load_level) and read back: direct
     light count, all-MOVABLE, intensity / cast_shadows preserved, skylight count and
     mobility unchanged (snapshot before save too).
  idempotent: a second run finds changed=0 and saves nothing.

OUTPUT  E:\GNight\_staging\roadmap\w27\w27_mobility_fix_result.json
        log lines `[w27] W27MOBFIX ...`, final `[w27] W27MOBFIX DONE ok=<0|1> ...`
"""

import json
import os
import re
import sys
import time
import traceback

import unreal

FIX_VERSION = "w27-mobilityfix-1"
HERE_FALLBACK = r"E:\GNight\_staging\roadmap\w27"


def _here():
    try:
        p = os.path.dirname(os.path.abspath(__file__))
        if p:
            return p
    except Exception:
        pass
    return HERE_FALLBACK


HERE = _here()
OUT_JSON = os.path.join(HERE, "w27_mobility_fix_result.json")

MAPS = ["L_FactoryNight", "L_ParkNight", "L_HomeDawn", "L_TowerNight"]
MAP_PATH_FMT = "/Game/GrandpaNight/Maps/%s"
MOVABLE = unreal.ComponentMobility.MOVABLE

DONE_MARKER = "[w27] W27MOBFIX DONE"
PREFIX = "[w27] W27MOBFIX "

R = {
    "fix_version": FIX_VERSION,
    "editor_pid": None,
    "started_utc": None,
    "finished_utc": None,
    "engine_version": None,
    "command_line": None,
    "rhi_mode": None,
    "out_json": OUT_JSON,
    "maps": {},
    "errors": [],
    "meta_errors": [],
    "verdict": None,
    "ok": 0,
}


def iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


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
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True, default=str)
    os.replace(tmp, path)


_UEDPIE = re.compile(r"^UEDPIE_\d+_")


def short_map(s):
    if not s:
        return None
    t = str(s).replace("\\", "/").rsplit("/", 1)[-1]
    if "." in t:
        t = t.split(".", 1)[0]
    return _UEDPIE.sub("", t)


def plain(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    try:
        return str(v)
    except Exception:
        return repr(v)


def mob_name(m):
    """Enum -> short name ('MOVABLE'/'STATIONARY'/'STATIC').

    UE Python str() of an EnumBase is `<ComponentMobility.MOVABLE: 2>` (the w27
    lightprobe JSON keys carry that exact shape); a plain 'ComponentMobility.MOVABLE'
    is accepted too.  The first run of this script compared the raw string against
    'MOVABLE' and every post-set check read `MOVABLE: 2>` -- that run wrote NOTHING
    (it returned before save; the four .umap sha256s were re-measured unchanged).
    """
    s = str(plain(m))
    if "." in s:
        s = s.rsplit(".", 1)[-1]
    s = s.strip("<>").split(":", 1)[0].strip()
    return s


def editor_world(errs):
    try:
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        if ues is not None:
            w = ues.get_editor_world()
            if w is not None:
                return w
    except Exception as exc:
        errs.append("UnrealEditorSubsystem: %s" % exc)
    try:
        w = unreal.EditorLevelLibrary.get_editor_world()
        if w is not None:
            return w
    except Exception as exc:
        errs.append("EditorLevelLibrary: %s" % exc)
    return None


def all_level_actors(errs):
    try:
        eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        if eas is not None:
            acts = eas.get_all_level_actors()
            if acts is not None:
                return list(acts), "EditorActorSubsystem.get_all_level_actors"
    except Exception as exc:
        errs.append("EditorActorSubsystem: %s" % exc)
    try:
        acts = unreal.EditorLevelLibrary.get_all_level_actors()
        if acts is not None:
            return list(acts), "EditorLevelLibrary.get_all_level_actors"
    except Exception as exc:
        errs.append("EditorLevelLibrary: %s" % exc)
    return [], "NONE"


def load_and_assert(short, errs):
    """Load the map (unless already current) and assert identity three ways."""
    path = MAP_PATH_FMT % short
    ident = {
        "expected": short, "asset_path": path, "checked_utc": iso(),
        "map_before": None, "reloaded": False, "load_form": None,
        "way1_short": None, "way2_short": None, "way3_world_path_short": None,
        "checks": None, "all_ok": False,
    }
    w0 = editor_world([])
    before = None
    if w0 is not None:
        try:
            before = short_map(unreal.GameplayStatics.get_current_level_name(w0, False))
        except Exception:
            try:
                before = short_map(unreal.GameplayStatics.get_current_level_name(w0))
            except Exception as exc:
                errs.append("%s before get_current_level_name: %s" % (short, exc))
    ident["map_before"] = before
    if before == short:
        ident["load_form"] = "already current -- not reloaded"
    else:
        lw = None
        try:
            lw = unreal.EditorLoadingAndSavingUtils.load_map(path)
        except Exception as exc:
            errs.append("%s load_map raised: %s" % (short, exc))
        if lw is None:
            if not any("load_map" in e for e in errs):
                errs.append("%s load_map returned None" % short)
        else:
            ident["reloaded"] = True
            ident["load_form"] = "EditorLoadingAndSavingUtils.load_map(%s)" % path
    w = editor_world(errs)
    if w is not None:
        try:
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            lvl = les.get_current_level() if les is not None else None
            if lvl is not None:
                ident["way1_short"] = short_map(str(lvl.get_path_name()))
        except Exception as exc:
            errs.append("%s way1: %s" % (short, exc))
        try:
            ident["way2_short"] = short_map(str(unreal.GameplayStatics.get_current_level_name(w, False)))
        except Exception as exc:
            errs.append("%s way2: %s" % (short, exc))
        try:
            ident["way3_world_path_short"] = short_map(str(w.get_path_name()))
        except Exception as exc:
            errs.append("%s way3: %s" % (short, exc))
    checks = {
        "way1_get_current_level": ident["way1_short"] == short,
        "way2_get_current_level_name": ident["way2_short"] == short,
        "way3_world_path": ident["way3_world_path_short"] == short,
    }
    ident["checks"] = checks
    ident["all_ok"] = all(checks.values())
    if not ident["all_ok"]:
        errs.append("%s map identity assert failed: %s" % (short, checks))
    say("MAP %s identity_ok=%s load_form=%s way1=%s way2=%s way3=%s"
        % (short, ident["all_ok"], ident["load_form"], ident["way1_short"],
           ident["way2_short"], ident["way3_world_path_short"]))
    return (w if ident["all_ok"] else None), ident


def save_current_level(errs, label):
    attempts = []
    try:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        if les is not None and hasattr(les, "save_current_level"):
            rv = les.save_current_level()
            attempts.append({"route": "LevelEditorSubsystem.save_current_level", "return": plain(rv)})
            if rv is True:
                return True, "LevelEditorSubsystem.save_current_level", attempts
    except Exception as exc:
        attempts.append({"route": "LevelEditorSubsystem.save_current_level", "error": str(exc)})
    try:
        rv = unreal.EditorLevelLibrary.save_current_level()
        attempts.append({"route": "EditorLevelLibrary.save_current_level", "return": plain(rv)})
        if rv is True:
            return True, "EditorLevelLibrary.save_current_level", attempts
    except Exception as exc:
        attempts.append({"route": "EditorLevelLibrary.save_current_level", "error": str(exc)})
    errs.append("%s: save_current_level did not return True: %s" % (label, attempts))
    return False, None, attempts


def _prop(comp, name, errs, tag):
    try:
        return plain(comp.get_editor_property(name))
    except Exception as exc:
        errs.append("%s get %s: %s" % (tag, name, exc))
        return None


def enumerate_direct_lights(errs, tag):
    """Every ULightComponent subclass component in the level -> list of records."""
    acts, route = all_level_actors(errs)
    recs = []
    sky = []
    for a in acts:
        try:
            comps = a.get_components_by_class(unreal.LightComponent)
        except Exception as exc:
            errs.append("%s get_components_by_class: %s" % (tag, exc))
            continue
        for c in comps or []:
            try:
                cls = str(c.get_class().get_name())
                comp_name = str(c.get_name())
            except Exception as exc:
                errs.append("%s component name: %s" % (tag, exc))
                cls, comp_name = "?", "?"
            try:
                label = str(a.get_actor_label())
                aname = str(a.get_name())
            except Exception:
                label, aname = "?", "?"
            mob = c.get_editor_property("mobility")
            rec = {
                "actor_label": label,
                "actor_name": aname,
                "component_name": comp_name,
                "component_class": cls,
                "mobility": mob_name(mob),
                "intensity": _prop(c, "intensity", errs, tag),
                "cast_shadows": _prop(c, "cast_shadows", errs, tag),
            }
            recs.append((c, rec))
        try:
            shots = a.get_components_by_class(unreal.SkyLightComponent)
        except Exception as exc:
            errs.append("%s skylight class: %s" % (tag, exc))
            shots = []
        for sc in shots or []:
            try:
                sky.append({"actor_label": str(a.get_actor_label()),
                            "component_name": str(sc.get_name()),
                            "mobility": mob_name(sc.get_editor_property("mobility"))})
            except Exception as exc:
                errs.append("%s skylight rec: %s" % (tag, exc))
    return recs, sky, {"actors_total": len(acts), "route": route}


def tally(recs):
    t = {}
    for _, r in recs:
        t[r["mobility"]] = t.get(r["mobility"], 0) + 1
    return t


def run_map(short):
    errs = []
    m = {
        "map": short,
        "identity": None,
        "identity_reload": None,
        "census": None,
        "direct_total": 0,
        "mobility_before": {},
        "mobility_after_apply": {},
        "skylights_before": [],
        "skylights_after": [],
        "changed": 0,
        "changed_lights": [],
        "unchanged_already_movable": 0,
        "props_changed_by_apply": [],
        "save": None,
        "reload": {"performed": False},
        "errors": [],
        "ok": False,
    }
    world, ident = load_and_assert(short, errs)
    m["identity"] = ident
    if world is None:
        m["errors"] = errs
        return m

    recs, sky, census = enumerate_direct_lights(errs, short + "/before")
    m["census"] = census
    m["direct_total"] = len(recs)
    m["mobility_before"] = tally(recs)
    m["skylights_before"] = sky
    say("MAP %s direct_total=%d mobility_before=%s skylights=%s"
        % (short, len(recs), m["mobility_before"], sky))

    if len(recs) == 0:
        errs.append("%s: no direct light components found -- refusing to claim a fix" % short)

    before_by_key = {}
    for c, r in recs:
        key = r["actor_name"] + "/" + r["component_name"]
        before_by_key[key] = dict(r)
        if r["mobility"] != "MOVABLE":
            c.set_mobility(MOVABLE)
            after_mob = mob_name(c.get_editor_property("mobility"))
            if after_mob != "MOVABLE":
                errs.append("%s %s: mobility after set is %s" % (short, key, after_mob))
            inten_after = plain(c.get_editor_property("intensity"))
            cast_after = plain(c.get_editor_property("cast_shadows"))
            if inten_after != r["intensity"] or cast_after != r["cast_shadows"]:
                m["props_changed_by_apply"].append(
                    {"key": key, "intensity": [r["intensity"], inten_after],
                     "cast_shadows": [r["cast_shadows"], cast_after]})
            m["changed"] += 1
            m["changed_lights"].append(
                {"actor_label": r["actor_label"], "actor_name": r["actor_name"],
                 "component_name": r["component_name"], "component_class": r["component_class"],
                 "mobility_before": r["mobility"], "mobility_after": after_mob})
        else:
            m["unchanged_already_movable"] += 1
        r["mobility"] = mob_name(c.get_editor_property("mobility"))

    recs2 = [(c, r) for c, r in recs]
    m["mobility_after_apply"] = tally(recs2)
    say("MAP %s apply changed=%d already_movable=%d mobility_after_apply=%s props_changed=%d"
        % (short, m["changed"], m["unchanged_already_movable"], m["mobility_after_apply"],
           len(m["props_changed_by_apply"])))

    if errs:
        m["errors"] = errs
        return m

    # ---------------------------------------------------------------- save
    if m["changed"] > 0:
        serrs = []
        saved, route, attempts = save_current_level(serrs, short)
        m["save"] = {"saved": bool(saved), "route": route, "attempts": attempts}
        errs.extend(serrs)
        say("MAP %s SAVE saved=%s route=%s" % (short, saved, route))
        if not saved:
            m["errors"] = errs
            return m

        # ------------------------------------------------ reload from disk + read back
        rerrs = []
        reloaded = False
        try:
            les2 = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            rv = les2.load_level(MAP_PATH_FMT % short)
            reloaded = bool(rv)
        except Exception as exc:
            rerrs.append("%s reload load_level: %s" % (short, exc))
        if not reloaded:
            rerrs.append("%s reload: load_level did not return True" % short)
        world2, ident2 = load_and_assert(short, rerrs)
        m["identity_reload"] = ident2
        m["reload"] = {"performed": True, "world_ok": world2 is not None}
        if world2 is None:
            errs.extend(rerrs)
            m["errors"] = errs
            return m
        rrecs, rsky, rcensus = enumerate_direct_lights(rerrs, short + "/reload")
        after_tally = tally(rrecs)
        m["reload"].update({
            "census": rcensus,
            "direct_total": len(rrecs),
            "mobility_after_reload": after_tally,
            "skylights_after": rsky,
            "all_movable": all(r["mobility"] == "MOVABLE" for _, r in rrecs) and len(rrecs) > 0,
            "count_matches": len(rrecs) == m["direct_total"],
            "skylights_unchanged": rsky == sky,
        })
        rby = {}
        for c, r in rrecs:
            rby[r["actor_name"] + "/" + r["component_name"]] = r
        prop_mismatch = []
        for key, b in before_by_key.items():
            a = rby.get(key)
            if a is None:
                prop_mismatch.append({"key": key, "missing_after_reload": True})
                continue
            if a["intensity"] != b["intensity"] or a["cast_shadows"] != b["cast_shadows"]:
                prop_mismatch.append(
                    {"key": key,
                     "intensity": [b["intensity"], a["intensity"]],
                     "cast_shadows": [b["cast_shadows"], a["cast_shadows"]]})
            if a["component_class"] != b["component_class"]:
                prop_mismatch.append({"key": key, "class": [b["component_class"], a["component_class"]]})
        m["reload"]["props_preserved"] = (len(prop_mismatch) == 0)
        m["reload"]["prop_mismatch"] = prop_mismatch
        say("MAP %s RELOAD direct_total=%d all_movable=%s tally=%s props_preserved=%s skylights_unchanged=%s"
            % (short, len(rrecs), m["reload"]["all_movable"], after_tally,
               m["reload"]["props_preserved"], m["reload"]["skylights_unchanged"]))
        if not m["reload"]["all_movable"]:
            rerrs.append("%s reload: not all direct lights MOVABLE: %s" % (short, after_tally))
        if not m["reload"]["count_matches"]:
            rerrs.append("%s reload: direct light count %d != before %d" % (short, len(rrecs), m["direct_total"]))
        if not m["reload"]["props_preserved"]:
            rerrs.append("%s reload: properties changed: %s" % (short, prop_mismatch[:5]))
        if not m["reload"]["skylights_unchanged"]:
            rerrs.append("%s reload: skylight changed: %s -> %s" % (short, sky, rsky))
        errs.extend(rerrs)
    else:
        # nothing to write: every direct light is already MOVABLE
        m["reload"] = {"performed": False, "reason": "changed=0 (already idempotent state)"}
        say("MAP %s changed=0 -- already movable, not saved (idempotent)" % short)

    m["errors"] = errs
    m["ok"] = (len(errs) == 0 and m["changed"] >= 0
               and (m["changed"] == 0 or (
                   m["reload"].get("all_movable") is True
                   and m["reload"].get("props_preserved") is True
                   and m["reload"].get("skylights_unchanged") is True)))
    return m


def run():
    R["started_utc"] = iso()
    R["editor_pid"] = os.getpid()
    try:
        R["engine_version"] = str(unreal.SystemLibrary.get_engine_version())
    except Exception as exc:
        R["meta_errors"].append("engine_version: %s" % exc)
    try:
        R["command_line"] = str(unreal.SystemLibrary.get_command_line())
    except Exception as exc:
        R["meta_errors"].append("command_line: %s" % exc)
    cmd = (R.get("command_line") or "").lower()
    R["rhi_mode"] = "nullrhi" if "-nullrhi" in cmd else ("rhi" if cmd else "UNVERIFIED")
    say("BEGIN version=%s pid=%s rhi=%s here=%s"
        % (FIX_VERSION, R["editor_pid"], R["rhi_mode"], HERE))

    for short in MAPS:
        try:
            m = run_map(short)
        except Exception:
            tb = traceback.format_exc()
            m = {"map": short, "ok": False, "errors": ["fatal: " + tb.strip().splitlines()[-1]],
                 "fatal_traceback": tb}
            R["errors"].append("%s fatal: %s" % (short, tb.strip().splitlines()[-1]))
        R["maps"][short] = m
        for e in m.get("errors", []):
            R["errors"].append("%s: %s" % (short, e))

    R["finished_utc"] = iso()
    maps_ok = all(m.get("ok") for m in R["maps"].values()) and len(R["maps"]) == len(MAPS)
    total_changed = sum(int(m.get("changed", 0)) for m in R["maps"].values())
    if R["errors"] or not maps_ok:
        R["verdict"] = "FAIL"
    else:
        R["verdict"] = "PASS"
    R["ok"] = 1 if R["verdict"] == "PASS" else 0
    R["total_changed"] = total_changed

    wrote = False
    try:
        write_json(OUT_JSON, R)
        wrote = True
    except Exception as exc:
        R["errors"].append("write_json: %s" % exc)
    say("VERDICT %s ok=%d errors=%d changed=%d wrote_json=%s json=%s"
        % (R["verdict"], R["ok"], len(R["errors"]), total_changed, wrote, OUT_JSON))
    for e in R["errors"][:20]:
        say("ERR " + str(e))
    emit_done(R["ok"], "json=%s verdict=%s errors=%d changed=%d"
              % (OUT_JSON, R["verdict"], len(R["errors"]), total_changed))


def main():
    try:
        run()
    except Exception:
        tb = traceback.format_exc()
        short = tb.strip().splitlines()[-1] if tb.strip() else "exception"
        try:
            R["errors"].append("fatal: " + short)
            R["fatal_traceback"] = tb
            R["finished_utc"] = iso()
            R["verdict"] = "FAIL"
            R["ok"] = 0
            write_json(OUT_JSON, R)
        except Exception:
            pass
        try:
            unreal.log_error("[w27] W27MOBFIX FATAL\n" + tb)
        except Exception:
            pass
        try:
            print("[w27] W27MOBFIX FATAL: " + short)
            sys.stdout.flush()
        except Exception:
            pass
        emit_done(0, "json=%s verdict=FAIL" % OUT_JSON)


try:
    main()
except Exception:
    pass
