# -*- coding: utf-8 -*-
r"""
w27_fix.py -- w27 content-fix lane (ONE editor session, -nullrhi, edits + saves).

WHY THIS EXISTS
---------------
The w26 GAP-17 residual probe (READ-ONLY, _staging/roadmap/w26/gap17_probe/) measured
five findings against the live editor.  This script is the fix half, plus one
read-only diagnostic:

  FIX-A  materials_nanite  Disable Nanite on the two meshes that carry
                            M_Tower_Glass_Grime (BLEND_TRANSLUCENT) in a slot:
                              /Game/Art/PH_Props/SM_industrial_wall_lamp      (slot 1)
                              /Game/Art/PH_Industrial/SM_modular_factory_facade (slot 3)
                            Least look-changing repair: Nanite OFF (raster LOD0),
                            material and slot untouched.  Asset saved.
  FIX-B  park_rotators      L_ParkNight: every AAA_* StaticMeshActor whose live
                            rotation is a pure-pitch form (roll/pitch nonzero) gets
                            rotation (roll=0, pitch=0, yaw=intended_yaw).
                            The intended yaw is DERIVED from the live pure-pitch
                            form (the inverse of the pre-a2c685c positional
                            unreal.Rotator(pitch, yaw, roll) bug) and CROSS-CHECKED
                            against the v2 plan JSON (180 rows) or the generator
                            formulas (shrub / conifer, 18 rows).  A row that does
                            not verify is SKIPPED and recorded as an error.
                            Map saved.
  FIX-C  factory_lights     L_FactoryNight: AAA_Task_00..03 z -> 1502.808 (the
                            authored ceiling datum = ceil_z 1562.808 - 60, read off
                            AAA_Task_04/05), x/y untouched; AAA_Task_00 light
                            component properties -> the authored set
                            900 / 1400 / 22 / 46 / 2400 / use_temperature True /
                            cast_shadows True.  Rotations untouched (pitch -62 yaw 18
                            is the authored aim).  Map saved.
  FIX-D  home_threat        L_HomeDawn: BP_Threat_C_0 rotation -> (roll 0, pitch 0,
                            yaw -50.8), the w19 stage intent.  Map saved.
  DIAG   factory_floor_diag READ-ONLY: dumps the live M_Concrete002_Ground material
                            graph, property links, referenced textures, and the
                            floor actor's component state, so the flat-grey failure
                            can be judged from data rather than guessed.

NOTHING ELSE IS MODIFIED.  No other actor is touched; no other asset is saved.
The script is synchronous (no slate callback, no keep-alive): the editor quits
when main() returns.

MAP IDENTITY -- THREE INDEPENDENT ASSERTS PER MAP (same as gap17_probe.py)
  L_ParkNight is the EditorStartupMap -> already current, NOT reloaded.
  L_FactoryNight and L_HomeDawn are loaded explicitly once each via
  unreal.EditorLoadingAndSavingUtils.load_map.  If way1/way2/way3 disagree the
  map's section is NOT measured and no write is made to that map.

SAVE ROUTES (declared before the run)
  asset : unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)
  map   : unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
          (proven w18, w18_e9_carousel_tag.py:155 `save_current_level -> True`),
          fallback unreal.EditorLevelLibrary.save_current_level().

VERDICT RULE
  PASS     every fix step completed with zero errors, every touched actor/asset
           read back clean, every map identity check passed, errors == [].
  PARTIAL  at least one step ran but errors is non-empty; the JSON still carries
           every reading that succeeded.
  FAIL     fatal exception before the JSON was written (or no map was verifiable).
  ok=1 only for PASS.

OUTPUT
  E:\GNight\_staging\roadmap\w27\w27_fix_result.json
  log lines `[w27] W27FIX ...`, final line `[w27] W27FIX DONE ok=<0|1> ...`
"""

import json
import math
import os
import re
import sys
import time
import traceback

import unreal

# --------------------------------------------------------------------------- config
FIX_VERSION = "w27-fix-1"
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
OUT_JSON = os.path.join(HERE, "w27_fix_result.json")

MAP_PATHS = {
    "L_ParkNight": "/Game/GrandpaNight/Maps/L_ParkNight",
    "L_FactoryNight": "/Game/GrandpaNight/Maps/L_FactoryNight",
    "L_HomeDawn": "/Game/GrandpaNight/Maps/L_HomeDawn",
}
MAP_ORDER = ["L_ParkNight", "L_FactoryNight", "L_HomeDawn"]

NANITE_MESHES = [
    "/Game/Art/PH_Props/SM_industrial_wall_lamp",
    "/Game/Art/PH_Industrial/SM_modular_factory_facade",
]

PLAN_PATH = r"E:\GNight\_staging\build\art_pass_park_v2_plan.json"

FACTORY_TASK_PREFIX = "AAA_Task_"
FACTORY_LIGHT_EXPECTED = ["AAA_Task_%02d" % i for i in range(6)]
TASK_Z_FIX_LABELS = ["AAA_Task_00", "AAA_Task_01", "AAA_Task_02", "AAA_Task_03"]
TASK_LIGHT_Z = 1502.808
TASK00_PROPS = [
    ("intensity", 900.0),
    ("attenuation_radius", 1400.0),
    ("inner_cone_angle", 22.0),
    ("outer_cone_angle", 46.0),
    ("temperature", 2400.0),
    ("use_temperature", True),
    ("cast_shadows", True),
]

STAGE_YAW_DEG = -50.8
STAGE_YAW_TOL_DEG = 10.0
THREAT_TARGET_NAME = "BP_Threat_C_0"

FLOOR_ACTOR_LABEL = "SM_FactoryFloor"
FLOOR_MATERIAL_PATH = "/Game/Art/AC_Concrete002/M_Concrete002_Ground"

ROT_EPS_DEG = 0.01
YAW_TOL_DEG = 0.05

DONE_MARKER = "[w27] W27FIX DONE"
PREFIX = "[w27] W27FIX "

# ----------------------------------------------------------------------------- R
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
    "steps": {},
    "errors": [],
    "meta_errors": [],
    "verdict": None,
    "ok": 0,
}

# ------------------------------------------------------------------------- logging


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


# ------------------------------------------------------------------------- helpers
_UEDPIE = re.compile(r"^UEDPIE_\d+_")


def short_map(s):
    if not s:
        return None
    t = str(s).replace("\\", "/").rsplit("/", 1)[-1]
    if "." in t:
        t = t.split(".", 1)[0]
    return _UEDPIE.sub("", t)


def package_of(path):
    """'/Game/X/SM_Y.SM_Y' -> '/Game/X/SM_Y'; anything without an object suffix passes through."""
    if not path:
        return None
    p = str(path)
    base = p.rsplit("/", 1)[-1]
    if "." in base:
        p = p.rsplit(".", 1)[0]
    return p


def vec3(v):
    return {"x": round(float(v.x), 3), "y": round(float(v.y), 3), "z": round(float(v.z), 3)}


def rot3(r):
    return {"roll": round(float(r.roll), 3), "pitch": round(float(r.pitch), 3),
            "yaw": round(float(r.yaw), 3)}


def angle_delta(a, b):
    """Signed smallest difference a-b in degrees, in [-180, 180]."""
    d = (float(a) - float(b)) % 360.0
    if d > 180.0:
        d -= 360.0
    return d


def plain(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    try:
        return str(v)
    except Exception:
        return repr(v)


def enum_fields(prefix, v):
    out = {prefix: None, prefix + "_name": None, prefix + "_int": None}
    try:
        out[prefix] = str(v)
    except Exception:
        out[prefix] = repr(v)
    name = getattr(v, "name", None)
    if isinstance(name, str):
        out[prefix + "_name"] = name
    try:
        val = getattr(v, "value", None)
        if isinstance(val, int):
            out[prefix + "_int"] = int(val)
    except Exception:
        pass
    return out


def read_struct_field(st, candidates, errs, label, required=False):
    if isinstance(candidates, str):
        candidates = [candidates]
    last = None
    for n in candidates:
        try:
            return True, st.get_editor_property(n)
        except Exception as exc:
            last = exc
    if required:
        errs.append("%s: no readable field among %s (%s)" % (label, candidates, last))
    return False, None


def editor_world(errs):
    last = None
    try:
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        if ues is not None:
            w = ues.get_editor_world()
            if w is not None:
                return w
            last = "get_editor_world returned None"
    except Exception as exc:
        last = "UnrealEditorSubsystem: %s" % exc
    try:
        w = unreal.EditorLevelLibrary.get_editor_world()
        if w is not None:
            return w
        last = (last or "") + "; EditorLevelLibrary returned None"
    except Exception as exc:
        last = (last or "") + "; EditorLevelLibrary: %s" % exc
    errs.append("editor world unavailable: %s" % last)
    return None


def all_level_actors(errs):
    last = None
    try:
        eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        if eas is not None:
            acts = eas.get_all_level_actors()
            if acts is not None:
                return list(acts), "EditorActorSubsystem.get_all_level_actors"
    except Exception as exc:
        last = "EditorActorSubsystem: %s" % exc
    try:
        acts = unreal.EditorLevelLibrary.get_all_level_actors()
        if acts is not None:
            return list(acts), "EditorLevelLibrary.get_all_level_actors"
    except Exception as exc:
        last = (last or "") + "; EditorLevelLibrary: %s" % exc
    errs.append("all_level_actors failed: %s" % last)
    return [], "NONE"


def actor_basic(actor, errs):
    d = {"name": None, "label": None, "class": None, "class_path": None}
    try:
        d["name"] = str(actor.get_name())
    except Exception as exc:
        errs.append("get_name: %s" % exc)
    try:
        d["label"] = str(actor.get_actor_label())
    except Exception as exc:
        errs.append("get_actor_label: %s" % exc)
    try:
        cls = actor.get_class()
        d["class"] = str(cls.get_name())
        try:
            d["class_path"] = str(cls.get_path_name())
        except Exception as exc:
            errs.append("class.get_path_name: %s" % exc)
    except Exception as exc:
        errs.append("get_class: %s" % exc)
    return d


def static_mesh_component(actor, b, errs):
    comp = None
    try:
        comp = actor.get_editor_property("static_mesh_component")
    except Exception:
        comp = None
    if comp is None:
        try:
            comp = actor.static_mesh_component
        except Exception:
            comp = None
    if comp is None:
        try:
            comp = actor.get_component_by_class(unreal.StaticMeshComponent)
        except Exception:
            comp = None
    if comp is None and str(b.get("class") or "").startswith("StaticMeshActor"):
        errs.append("%s (%s): no StaticMeshComponent readable"
                    % (b.get("name"), b.get("label")))
    return comp


def component_mesh(comp, b, errs):
    last = None
    try:
        m = comp.get_editor_property("static_mesh")
        if m is not None:
            return m
    except Exception as exc:
        last = exc
    try:
        m = comp.static_mesh
        if m is not None:
            return m
    except Exception as exc:
        last = exc
    if last is not None:
        errs.append("%s component.static_mesh: %s" % (b.get("name"), last))
    return None


def actor_bounds(actor, b, errs):
    try:
        res = actor.get_actor_bounds(False)
    except Exception as exc:
        errs.append("%s get_actor_bounds: %s" % (b.get("name"), exc))
        return None
    origin = extent = None
    if isinstance(res, (tuple, list)) and len(res) >= 2:
        origin, extent = res[0], res[1]
    else:
        try:
            origin = res.origin
            extent = res.box_extent
        except Exception:
            errs.append("%s get_actor_bounds unexpected shape: %r" % (b.get("name"), res))
            return None
    try:
        ox, oy, oz = float(origin.x), float(origin.y), float(origin.z)
        ex, ey, ez = float(extent.x), float(extent.y), float(extent.z)
    except Exception as exc:
        errs.append("%s bounds fields: %s" % (b.get("name"), exc))
        return None
    return {
        "origin": {"x": round(ox, 3), "y": round(oy, 3), "z": round(oz, 3)},
        "extent": {"x": round(ex, 3), "y": round(ey, 3), "z": round(ez, 3)},
        "aabb_min": {"x": round(ox - ex, 3), "y": round(oy - ey, 3), "z": round(oz - ez, 3)},
        "aabb_max": {"x": round(ox + ex, 3), "y": round(oy + ey, 3), "z": round(oz + ez, 3)},
        "span_x": round(2.0 * ex, 3),
        "span_y": round(2.0 * ey, 3),
        "span_z": round(2.0 * ez, 3),
    }


def load_asset(path, errs, label):
    eal = getattr(unreal, "EditorAssetLibrary", None)
    if eal is not None and hasattr(eal, "load_asset"):
        try:
            a = eal.load_asset(path)
            if a is not None:
                return a, "EditorAssetLibrary.load_asset"
        except Exception as exc:
            errs.append("%s EditorAssetLibrary.load_asset(%s): %s" % (label, path, exc))
    try:
        a = unreal.load_asset(path)
        if a is not None:
            return a, "unreal.load_asset"
    except Exception as exc:
        errs.append("%s unreal.load_asset(%s): %s" % (label, path, exc))
    errs.append("%s could not load asset %s" % (label, path))
    return None, None


def color_dict(c):
    if c is None:
        return None
    d = {"str": plain(c)}
    for k in ("r", "g", "b", "a"):
        try:
            v = getattr(c, k)
            if isinstance(v, (int, float)):
                d[k] = round(float(v), 4)
            else:
                d[k] = plain(v)
        except Exception:
            pass
    return d


def read_prop(obj, names, errs, label):
    if isinstance(names, str):
        names = (names,)
    last = None
    for n in names:
        try:
            return obj.get_editor_property(n)
        except Exception as exc:
            last = exc
        try:
            return getattr(obj, n)
        except Exception as exc:
            last = exc
    errs.append("%s: no readable property among %s (%s)" % (label, list(names), last))
    return None


# ------------------------------------------------------------------ save routes
def save_asset(path, errs, label):
    """-> (ok, route).  Declared route: EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)."""
    eal = getattr(unreal, "EditorAssetLibrary", None)
    if eal is None or not hasattr(eal, "save_asset"):
        errs.append("%s: EditorAssetLibrary.save_asset unavailable" % label)
        return False, None
    try:
        rv = eal.save_asset(path, only_if_is_dirty=False)
        if rv:
            return True, "EditorAssetLibrary.save_asset(only_if_is_dirty=False)"
        errs.append("%s: save_asset(%s) returned %r" % (label, path, rv))
    except Exception as exc:
        errs.append("%s: save_asset(%s) raised: %s" % (label, path, exc))
    try:
        rv = eal.save_asset(path)
        if rv:
            return True, "EditorAssetLibrary.save_asset"
        errs.append("%s: save_asset(%s) (1-arg) returned %r" % (label, path, rv))
    except Exception as exc:
        errs.append("%s: save_asset(%s) (1-arg) raised: %s" % (label, path, exc))
    return False, None


def save_current_level(errs, label):
    """-> (ok, route, attempts)."""
    attempts = []
    try:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        if les is not None and hasattr(les, "save_current_level"):
            rv = les.save_current_level()
            attempts.append({"route": "LevelEditorSubsystem.save_current_level",
                             "return": plain(rv)})
            if rv is True:
                return True, "LevelEditorSubsystem.save_current_level", attempts
    except Exception as exc:
        attempts.append({"route": "LevelEditorSubsystem.save_current_level",
                         "error": str(exc)})
    try:
        rv = unreal.EditorLevelLibrary.save_current_level()
        attempts.append({"route": "EditorLevelLibrary.save_current_level",
                         "return": plain(rv)})
        if rv is True:
            return True, "EditorLevelLibrary.save_current_level", attempts
    except Exception as exc:
        attempts.append({"route": "EditorLevelLibrary.save_current_level",
                         "error": str(exc)})
    errs.append("%s: save_current_level did not return True: %s" % (label, attempts))
    return False, None, attempts


# ----------------------------------------------------------------- map identity
def ensure_map(short):
    """Load (unless already current) + assert identity 3 ways; store in R['maps'][short].

    -> (world_or_None, ident_dict, errs_list).  world is None unless all_ok.
    """
    errs = []
    expected = short
    path = MAP_PATHS[short]
    ident = {
        "expected": expected,
        "asset_path": path,
        "checked_utc": iso(),
        "map_before": None,
        "reloaded": False,
        "load_form": None,
        "load_returned_path": None,
        "way1_current_level_path": None,
        "way1_short": None,
        "way2_get_current_level_name": None,
        "way2_short": None,
        "way3_world_name": None,
        "way3_world_path": None,
        "way3_world_path_short": None,
        "checks": None,
        "all_ok": False,
        "map_name_assert": None,
    }
    _pre_errs = []
    w0 = editor_world(_pre_errs)
    before = None
    if w0 is not None:
        try:
            before = short_map(unreal.GameplayStatics.get_current_level_name(w0, False))
        except Exception as exc2:
            try:
                before = short_map(unreal.GameplayStatics.get_current_level_name(w0))
            except Exception as exc3:
                errs.append("before get_current_level_name: %s / %s" % (exc2, exc3))
    ident["map_before"] = before

    if before == expected:
        ident["load_form"] = "already current -- not reloaded"
    else:
        loaded_world = None
        try:
            loaded_world = unreal.EditorLoadingAndSavingUtils.load_map(path)
        except Exception as exc:
            errs.append("load_map(%s) raised: %s" % (path, exc))
        if loaded_world is None:
            if not any("load_map" in e for e in errs):
                errs.append("load_map(%s) returned None" % path)
        else:
            ident["reloaded"] = True
            ident["load_form"] = "EditorLoadingAndSavingUtils.load_map(%s)" % path
            try:
                ident["load_returned_path"] = str(loaded_world.get_path_name())
            except Exception as exc:
                errs.append("load_map return get_path_name: %s" % exc)

    w = editor_world(errs)
    if w is not None:
        try:
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            lvl = les.get_current_level() if les is not None else None
            if lvl is not None:
                p = str(lvl.get_path_name())
                ident["way1_current_level_path"] = p
                ident["way1_short"] = short_map(p)
            else:
                errs.append("way1: LevelEditorSubsystem.get_current_level returned None")
        except Exception as exc:
            errs.append("way1 get_current_level: %s" % exc)

        n = None
        try:
            n = unreal.GameplayStatics.get_current_level_name(w, False)
        except Exception as exc2:
            try:
                n = unreal.GameplayStatics.get_current_level_name(w)
            except Exception as exc3:
                errs.append("way2 get_current_level_name: %s / %s" % (exc2, exc3))
        if n is not None:
            ident["way2_get_current_level_name"] = str(n)
            ident["way2_short"] = short_map(str(n))

        try:
            ident["way3_world_name"] = str(w.get_name())
        except Exception as exc:
            errs.append("world.get_name: %s" % exc)
        try:
            wp = str(w.get_path_name())
            ident["way3_world_path"] = wp
            ident["way3_world_path_short"] = short_map(wp)
        except Exception as exc:
            errs.append("world.get_path_name: %s" % exc)
    else:
        errs.append("way1/way2/way3: no editor world after load")

    load_short = short_map(ident.get("load_returned_path")) if ident.get("load_returned_path") else None
    checks = {
        "way1_get_current_level": ident["way1_short"] == expected,
        "way2_get_current_level_name": ident["way2_short"] == expected,
        "way3_world_name": short_map(ident["way3_world_name"]) == expected,
        "way3_world_path": ident["way3_world_path_short"] == expected,
        "load_return_path": (load_short == expected) if ident["reloaded"] else None,
    }
    ident["checks"] = checks
    all_ok = bool(
        checks["way1_get_current_level"]
        and checks["way2_get_current_level_name"]
        and checks["way3_world_name"]
        and checks["way3_world_path"]
        and (checks["load_return_path"] is None or checks["load_return_path"] is True))
    ident["all_ok"] = all_ok
    ident["map_name_assert"] = expected if all_ok else None
    if not all_ok:
        errs.append("map identity assert failed for %s: checks=%s" % (expected, checks))
    if errs:
        ident["errors"] = list(errs)
    R["maps"][expected] = ident
    say("MAP %s identity_ok=%s map_name_assert=%s load_form=%s way1=%s way2=%s way3_name=%s way3_path=%s"
        % (expected, all_ok, ident["map_name_assert"], ident["load_form"],
           ident["way1_short"], ident["way2_short"], ident["way3_world_name"],
           ident["way3_world_path_short"]))
    return (w if all_ok else None), ident, errs


# ----------------------------------------------------------------------- nanite
def read_nanite(mesh, errs, tag):
    nan = {"route": None, "enabled": None, "fields": {}, "route_attempts": []}
    st = None
    try:
        smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        if smes is not None and hasattr(smes, "get_nanite_settings"):
            try:
                st = smes.get_nanite_settings(mesh)
                if st is not None:
                    nan["route"] = "StaticMeshEditorSubsystem.get_nanite_settings"
                    nan["route_attempts"].append("subsystem: ok")
                else:
                    nan["route_attempts"].append("subsystem: returned None")
            except Exception as exc:
                nan["route_attempts"].append("subsystem: failed: %s" % exc)
        else:
            nan["route_attempts"].append("subsystem: unavailable")
    except Exception as exc:
        nan["route_attempts"].append("subsystem: lookup failed: %s" % exc)
    if st is None:
        try:
            st2 = mesh.get_editor_property("nanite_settings")
            if st2 is not None:
                st = st2
                nan["route"] = "mesh.get_editor_property('nanite_settings')"
                nan["route_attempts"].append("property: ok")
            else:
                nan["route_attempts"].append("property: returned None")
        except Exception as exc:
            nan["route_attempts"].append("property: failed: %s" % exc)
    if st is None:
        errs.append("%s nanite_settings unreadable (%s)" % (tag, "; ".join(nan["route_attempts"])))
        return nan
    ok, val = read_struct_field(st, ["enabled", "b_enabled", "bEnabled"], errs,
                                "%s nanite.enabled" % tag, required=True)
    if ok:
        try:
            nan["enabled"] = bool(val)
        except Exception:
            nan["enabled"] = plain(val)
    for key, cands in (("explicit_tangents", ["explicit_tangents"]),
                       ("lerp_uvs", ["lerp_uvs", "lerp_u_vs"]),
                       ("separable", ["separable"]),
                       ("voxel_ndf", ["voxel_ndf"]),
                       ("voxel_opacity", ["voxel_opacity"]),
                       ("shape_preservation", ["shape_preservation"]),
                       ("position_precision", ["position_precision"]),
                       ("generate_fallback", ["generate_fallback"]),
                       ("fallback_target", ["fallback_target"]),
                       ("keep_percent_triangles", ["keep_percent_triangles"]),
                       ("trim_relative_error", ["trim_relative_error"])):
        ok2, val2 = read_struct_field(st, cands, errs, "%s nanite.%s" % (tag, key), required=False)
        if ok2:
            if key in ("explicit_tangents", "lerp_uvs", "separable", "voxel_ndf",
                       "voxel_opacity", "generate_fallback"):
                try:
                    val2 = bool(val2)
                except Exception:
                    val2 = plain(val2)
            elif not isinstance(val2, (bool, int, float, str)) and val2 is not None:
                val2 = plain(val2)
            nan["fields"][key] = val2
    return nan


def section_materials_nanite():
    errs = []
    sec = {"meshes": [], "errors": errs}
    for mpath in NANITE_MESHES:
        me = {"asset_path": mpath, "object_path": None, "load_route": None,
              "pre": None, "action": None, "apply_route": None, "apply_attempts": [],
              "set_errors": [], "post": None, "saved": False, "save_route": None,
              "grime_slot_indices": []}
        mesh, mroute = load_asset(mpath, errs, "mesh")
        me["load_route"] = mroute
        if mesh is None:
            sec["meshes"].append(me)
            continue
        try:
            me["object_path"] = str(mesh.get_path_name())
        except Exception as exc:
            errs.append("%s get_path_name: %s" % (mpath, exc))
        pre_errs = []
        pre = read_nanite(mesh, pre_errs, mpath)
        me["pre"] = pre
        me["pre_errors"] = pre_errs
        errs.extend(pre_errs)

        # grime slot indices (prove the slot binding did not change)
        try:
            slots = mesh.get_editor_property("static_materials")
            for i, sl in enumerate(slots or []):
                mi = None
                try:
                    mi = sl.get_editor_property("material_interface")
                except Exception:
                    mi = None
                mp = None
                if mi is not None:
                    try:
                        mp = str(mi.get_path_name())
                    except Exception:
                        mp = None
                if mp and "M_Tower_Glass_Grime" in mp:
                    me["grime_slot_indices"].append(i)
        except Exception as exc:
            errs.append("%s static_materials: %s" % (mpath, exc))

        if pre.get("enabled") is False:
            me["action"] = "already_disabled"
            say("NANITE mesh=%s pre_enabled=False action=already_disabled grime_slots=%s"
                % (mpath, me["grime_slot_indices"]))
            sec["meshes"].append(me)
            continue

        # ---- get the struct, flip enabled, apply
        st = None
        smes = None
        try:
            smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        except Exception as exc:
            me["apply_attempts"].append("subsystem lookup: %s" % exc)
        if smes is not None and hasattr(smes, "get_nanite_settings"):
            try:
                st = smes.get_nanite_settings(mesh)
            except Exception as exc:
                me["apply_attempts"].append("get_nanite_settings: %s" % exc)
        if st is None:
            try:
                st = mesh.get_editor_property("nanite_settings")
            except Exception as exc:
                me["apply_attempts"].append("mesh.nanite_settings: %s" % exc)
        if st is None:
            errs.append("%s: nanite settings struct unavailable for write" % mpath)
            sec["meshes"].append(me)
            continue

        set_ok = False
        set_last = None
        for field_name in ("enabled", "b_enabled", "bEnabled"):
            try:
                st.set_editor_property(field_name, False)
                set_ok = True
                me["apply_attempts"].append("struct field %s set False" % field_name)
                break
            except Exception as exc:
                set_last = exc
        if not set_ok:
            errs.append("%s: could not set nanite.enabled=False on the struct: %s" % (mpath, set_last))
            sec["meshes"].append(me)
            continue

        applied = False
        if smes is not None and hasattr(smes, "set_nanite_settings"):
            try:
                rv = smes.set_nanite_settings(mesh, st, True)
                applied = True
                me["apply_route"] = "StaticMeshEditorSubsystem.set_nanite_settings(mesh, st, True)"
                me["apply_attempts"].append("set_nanite_settings(3 args) -> %r" % (rv,))
            except Exception as exc1:
                me["apply_attempts"].append("set_nanite_settings(3 args) raised: %s" % exc1)
                try:
                    rv = smes.set_nanite_settings(mesh, st)
                    applied = True
                    me["apply_route"] = "StaticMeshEditorSubsystem.set_nanite_settings(mesh, st)"
                    me["apply_attempts"].append("set_nanite_settings(2 args) -> %r" % (rv,))
                except Exception as exc2:
                    me["apply_attempts"].append("set_nanite_settings(2 args) raised: %s" % exc2)
        if not applied:
            try:
                mesh.set_editor_property("nanite_settings", st)
                applied = True
                me["apply_route"] = "mesh.set_editor_property('nanite_settings', st)"
                me["apply_attempts"].append("mesh property fallback ok")
            except Exception as exc:
                me["apply_attempts"].append("mesh property fallback raised: %s" % exc)
        if not applied:
            errs.append("%s: no apply route worked: %s" % (mpath, me["apply_attempts"]))
            sec["meshes"].append(me)
            continue

        post = read_nanite(mesh, me["set_errors"], mpath)
        me["post"] = post
        errs.extend(me["set_errors"])
        if post.get("enabled") is not False:
            errs.append("%s: post-read nanite.enabled=%r (expected False)" % (mpath, post.get("enabled")))
        saved, sroute = save_asset(mpath, errs, mpath)
        me["saved"] = bool(saved)
        me["save_route"] = sroute
        me["action"] = "disabled_nanite"
        say("NANITE mesh=%s pre_enabled=%s post_enabled=%s apply=%s saved=%s grime_slots=%s"
            % (mpath, pre.get("enabled"), post.get("enabled"), me["apply_route"],
               me["saved"], me["grime_slot_indices"]))
        sec["meshes"].append(me)
    return sec


# ------------------------------------------------------------------------- park
def _derive_intended_yaw(rot):
    """Inverse of the pre-a2c685c positional unreal.Rotator(pitch, yaw, roll) bug.

    Live form A: roll 0, yaw 0, pitch = plan_yaw            -> intended yaw = pitch
    Live form B: roll 180, yaw 180, pitch = 180 - plan_yaw  -> intended yaw = 180 - pitch
    Checked offline against the 198 w26 probe rows: 180/180 v2-plan rows agree and
    18/18 non-plan rows match the generator formulas.
    """
    roll = float(rot["roll"])
    pitch = float(rot["pitch"])
    yaw = float(rot["yaw"])
    if abs(roll) <= ROT_EPS_DEG and abs(yaw) <= ROT_EPS_DEG:
        return pitch % 360.0, "formA_roll0_yaw0"
    if abs(abs(roll) - 180.0) <= ROT_EPS_DEG and abs(abs(yaw) - 180.0) <= ROT_EPS_DEG:
        return (180.0 - pitch) % 360.0, "formB_roll180_yaw180"
    return None, "UNRECOGNIZED"


_SHRUB_RE = re.compile(r"^AAA_Shrub_(\d+)$")
_CONIFER_RE = re.compile(r"^AAA_(Spruce|Pine)_(\d+)_(Trunk|Canopy)$")
_CONIFER_YAWS = (0.0, 90.0, 180.0, 270.0)


def section_park_rotators():
    errs = []
    sec = {
        "map": "L_ParkNight",
        "map_identity_ok": False,
        "actor_source": None,
        "scanned_actors": 0,
        "plan_path": PLAN_PATH,
        "plan_loaded": False,
        "plan_rows": 0,
        "plan_error": None,
        "plan_nonzero_yaw_labels_count": None,
        "plan_nonzero_yaw_labels_missing": [],
        "plan_nonzero_yaw_labels_missing_present_in_map_anywhere": [],
        "aaa_static_mesh_total": 0,
        "touched": [],
        "touched_count": 0,
        "skipped": [],
        "untouched_count": 0,
        "untouched_pure_yaw_count": 0,
        "untouched_rotzero_count": 0,
        "untouched_plan_mismatch": [],
        "save": {},
        "post": None,
        "errors": errs,
    }
    world, ident, ierrs = ensure_map("L_ParkNight")
    errs.extend(ierrs)
    sec["map_identity_ok"] = bool(ident.get("all_ok"))
    if world is None:
        return sec

    plan = {}
    try:
        with open(PLAN_PATH, "r", encoding="utf-8") as fh:
            pj = json.load(fh)
        rows = pj.get("plan") or []
        sec["plan_rows"] = len(rows)
        for r in rows:
            if r.get("name") is not None:
                plan[str(r["name"])] = float(r["yaw"])
        sec["plan_loaded"] = True
    except Exception as exc:
        sec["plan_error"] = str(exc)
        errs.append("plan load %s: %s" % (PLAN_PATH, exc))

    actors, src = all_level_actors(errs)
    sec["actor_source"] = src
    sec["scanned_actors"] = len(actors)

    aaa_labels_in_map = set()
    all_actor_labels = set()
    for actor in actors:
        b = actor_basic(actor, errs)
        label = str(b.get("label") or "")
        if label:
            all_actor_labels.add(label)
        if not str(b.get("class") or "").startswith("StaticMeshActor"):
            continue
        if not label.startswith("AAA_"):
            continue
        sec["aaa_static_mesh_total"] += 1
        aaa_labels_in_map.add(label)
        try:
            rot = rot3(actor.get_actor_rotation())
        except Exception as exc:
            errs.append("%s rotation: %s" % (label, exc))
            continue
        pitch_roll_nonzero = (abs(rot["pitch"]) > ROT_EPS_DEG or abs(rot["roll"]) > ROT_EPS_DEG)
        if not pitch_roll_nonzero:
            sec["untouched_count"] += 1
            if abs(rot["yaw"]) > ROT_EPS_DEG:
                sec["untouched_pure_yaw_count"] += 1
            else:
                sec["untouched_rotzero_count"] += 1
            if label in plan and abs(angle_delta(rot["yaw"], plan[label])) > YAW_TOL_DEG:
                sec["untouched_plan_mismatch"].append(
                    {"name": b.get("name"), "label": label, "live": rot,
                     "plan_yaw": round(plan[label] % 360.0, 3)})
            continue

        derived, form = _derive_intended_yaw(rot)
        if derived is None:
            sec["skipped"].append({"name": b.get("name"), "label": label, "rotation": rot,
                                   "reason": "unrecognized_rotator_form"})
            errs.append("%s: rotator form unrecognized: %s" % (label, rot))
            continue

        src_kind = None
        expected = None
        if sec["plan_loaded"] and label in plan:
            expected = plan[label] % 360.0
            src_kind = "v2_plan"
        else:
            m = _SHRUB_RE.match(label)
            if m:
                expected = (137.5 * int(m.group(1))) % 360.0
                src_kind = "art_pass_park_v2_shrub_formula"
            else:
                m2 = _CONIFER_RE.match(label)
                if m2:
                    if any(abs(angle_delta(derived, q)) <= YAW_TOL_DEG for q in _CONIFER_YAWS):
                        expected = derived
                        src_kind = "art_pass_park_conifer_axis_set"
        if src_kind is None:
            sec["skipped"].append({"name": b.get("name"), "label": label, "rotation": rot,
                                   "derived_yaw": round(derived, 3),
                                   "reason": "not_in_plan_or_known_formula"})
            errs.append("%s: not in v2 plan and not a known generator formula (derived %.2f)"
                        % (label, derived))
            continue

        if abs(angle_delta(derived, expected)) > YAW_TOL_DEG:
            sec["skipped"].append({"name": b.get("name"), "label": label, "rotation": rot,
                                   "derived_yaw": round(derived, 3),
                                   "expected_yaw": round(expected, 3), "verified_by": src_kind,
                                   "reason": "derived_vs_expected_mismatch"})
            errs.append("%s: derived yaw %.3f != expected %.3f (%s) -- NOT modified"
                        % (label, derived, expected, src_kind))
            continue

        try:
            actor.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=float(derived)), False)
        except Exception as exc:
            errs.append("%s set_actor_rotation: %s" % (label, exc))
            continue
        try:
            rb = rot3(actor.get_actor_rotation())
        except Exception as exc:
            errs.append("%s rotation readback: %s" % (label, exc))
            continue
        rb_ok = (abs(rb["roll"]) <= ROT_EPS_DEG and abs(rb["pitch"]) <= ROT_EPS_DEG
                 and abs(angle_delta(rb["yaw"], derived)) <= YAW_TOL_DEG)
        if not rb_ok:
            errs.append("%s: readback not clean: %s (want yaw %.3f)" % (label, rb, derived))
        sec["touched"].append({
            "name": b.get("name"), "label": label,
            "old_rotation": rot, "form": form,
            "derived_yaw": round(derived, 3), "expected_yaw": round(expected, 3),
            "verified_by": src_kind, "new_rotation": rb, "readback_ok": bool(rb_ok),
        })

    sec["touched_count"] = len(sec["touched"])
    if sec["plan_loaded"]:
        pn = sorted([n for n, y in plan.items()
                     if abs(angle_delta(y % 360.0, 0.0)) > YAW_TOL_DEG])
        sec["plan_nonzero_yaw_labels_count"] = len(pn)
        sec["plan_nonzero_yaw_labels_missing"] = [n for n in pn if n not in aaa_labels_in_map]
        sec["plan_nonzero_yaw_labels_missing_present_in_map_anywhere"] = [
            n for n in sec["plan_nonzero_yaw_labels_missing"] if n in all_actor_labels]

    say("PARK_ROTATORS scanned=%d aaa_sm=%d touched=%d skipped=%d untouched=%d (pure_yaw=%d zero=%d) plan_mismatch=%d"
        % (sec["scanned_actors"], sec["aaa_static_mesh_total"], sec["touched_count"],
           len(sec["skipped"]), sec["untouched_count"], sec["untouched_pure_yaw_count"],
           sec["untouched_rotzero_count"], len(sec["untouched_plan_mismatch"])))
    say("PARK_ROTATORS plan_nonzero_yaw_labels=%s missing_from_map=%s present_anywhere=%s"
        % (sec["plan_nonzero_yaw_labels_count"],
           sec["plan_nonzero_yaw_labels_missing"],
           sec["plan_nonzero_yaw_labels_missing_present_in_map_anywhere"]))

    # ---- save
    saved, sroute, attempts = save_current_level(errs, "L_ParkNight")
    sec["save"] = {"saved": bool(saved), "route": sroute, "attempts": attempts}
    say("PARK_ROTATORS save saved=%s route=%s" % (saved, sroute))

    # ---- post-scan: what still has nonzero pitch or roll in the whole map
    perr = []
    actors2, src2 = all_level_actors(perr)
    errs.extend(perr)
    post = {"actor_source": src2, "scanned": len(actors2), "nonzero_pitch_or_roll": []}
    for actor in actors2:
        try:
            r = rot3(actor.get_actor_rotation())
        except Exception as exc:
            errs.append("post-scan rotation: %s" % exc)
            continue
        if abs(r["roll"]) > ROT_EPS_DEG or abs(r["pitch"]) > ROT_EPS_DEG:
            b2 = actor_basic(actor, errs)
            post["nonzero_pitch_or_roll"].append(
                {"label": b2.get("label"), "name": b2.get("name"),
                 "class": b2.get("class"), "rotation": r})
    post["nonzero_pitch_or_roll_count"] = len(post["nonzero_pitch_or_roll"])
    sec["post"] = post
    say("PARK_ROTATORS post nonzero_pitch_or_roll=%d actors=%s"
        % (post["nonzero_pitch_or_roll_count"],
           ",".join("%s/%s" % (r.get("label"), r.get("class")) for r in post["nonzero_pitch_or_roll"])))
    if post["nonzero_pitch_or_roll_count"] != 1:
        errs.append("post-scan nonzero pitch/roll count=%d (expected exactly 1: Moonlight)"
                    % post["nonzero_pitch_or_roll_count"])
    return sec


# ---------------------------------------------------------------------- factory
def light_components_of(actor):
    """-> (list_of_components, last_error_note)."""
    last = None
    for cls_name in ("SpotLightComponent", "LightComponent"):
        cls = getattr(unreal, cls_name, None)
        if cls is None:
            continue
        try:
            found = actor.get_components_by_class(cls)
        except Exception as exc:
            last = "get_components_by_class(%s): %s" % (cls_name, exc)
            found = None
        if found:
            return list(found), None
    for prop in ("spotlight_component", "spot_light_component", "point_light_component", "light_component"):
        try:
            c = actor.get_editor_property(prop)
        except Exception as exc:
            last = "%s: %s" % (prop, exc)
            c = None
        if c is not None:
            return [c], None
    return [], last


def read_light_props(comp, errs, label):
    lrec = {"component_name": None, "component_class": None, "properties": {}, "read_errors": []}
    try:
        lrec["component_name"] = str(comp.get_name())
    except Exception as exc:
        lrec["read_errors"].append("get_name: %s" % exc)
    try:
        lrec["component_class"] = str(comp.get_class().get_name())
    except Exception as exc:
        lrec["read_errors"].append("get_class: %s" % exc)
    props = [
        ("intensity", ["intensity"]),
        ("attenuation_radius", ["attenuation_radius"]),
        ("inner_cone_angle", ["inner_cone_angle"]),
        ("outer_cone_angle", ["outer_cone_angle"]),
        ("light_color", ["light_color"]),
        ("temperature", ["temperature"]),
        ("use_temperature", ["use_temperature"]),
        ("cast_shadows", ["cast_shadows"]),
        ("mobility", ["mobility"]),
    ]
    for key, cands in props:
        ok = False
        val = None
        last = None
        for n in cands:
            try:
                val = comp.get_editor_property(n)
                ok = True
                break
            except Exception as exc:
                last = exc
        if not ok:
            lrec["read_errors"].append("%s: %s" % (key, last))
            errs.append("%s %s: %s" % (label, key, last))
            continue
        if key == "light_color":
            lrec["properties"][key] = color_dict(val)
        elif key in ("use_temperature", "cast_shadows"):
            try:
                lrec["properties"][key] = bool(val)
            except Exception:
                lrec["properties"][key] = plain(val)
        elif key == "mobility":
            lrec["properties"][key] = plain(val)
        else:
            try:
                lrec["properties"][key] = float(val)
            except Exception:
                lrec["properties"][key] = plain(val)
    return lrec


def _prop_matches(read_val, want):
    if isinstance(want, bool):
        return bool(read_val) is want
    try:
        return abs(float(read_val) - float(want)) <= 0.011
    except Exception:
        return False


def section_factory_lights():
    errs = []
    sec = {
        "map": "L_FactoryNight",
        "map_identity_ok": False,
        "actor_source": None,
        "scanned_actors": 0,
        "expected_task_z": TASK_LIGHT_Z,
        "z_fix_labels": list(TASK_Z_FIX_LABELS),
        "task00_expected_props": {k: v for k, v in TASK00_PROPS},
        "moved": [],
        "props_set": [],
        "lights": [],
        "verification": [],
        "save": {},
        "errors": errs,
    }
    world, ident, ierrs = ensure_map("L_FactoryNight")
    errs.extend(ierrs)
    sec["map_identity_ok"] = bool(ident.get("all_ok"))
    if world is None:
        return sec

    actors, src = all_level_actors(errs)
    sec["actor_source"] = src
    sec["scanned_actors"] = len(actors)

    matched = []
    for actor in actors:
        try:
            label = str(actor.get_actor_label())
        except Exception as exc:
            errs.append("get_actor_label: %s" % exc)
            continue
        if not label.startswith(FACTORY_TASK_PREFIX):
            continue
        matched.append(label)
        b = actor_basic(actor, errs)

        if label in TASK_Z_FIX_LABELS:
            try:
                loc0 = vec3(actor.get_actor_location())
            except Exception as exc:
                errs.append("%s location: %s" % (label, exc))
                loc0 = None
            if loc0 is not None and abs(loc0["z"] - TASK_LIGHT_Z) > 0.01:
                try:
                    actor.set_actor_location(
                        unreal.Vector(float(loc0["x"]), float(loc0["y"]), float(TASK_LIGHT_Z)),
                        False, True)
                    moved = True
                except Exception as exc:
                    errs.append("%s set_actor_location: %s" % (label, exc))
                    moved = False
                loc1 = None
                try:
                    loc1 = vec3(actor.get_actor_location())
                except Exception as exc:
                    errs.append("%s location readback: %s" % (label, exc))
                okz = (loc1 is not None and abs(loc1["x"] - loc0["x"]) <= 0.01
                       and abs(loc1["y"] - loc0["y"]) <= 0.01
                       and abs(loc1["z"] - TASK_LIGHT_Z) <= 0.01)
                sec["moved"].append({"label": label, "name": b.get("name"),
                                     "before": loc0, "after": loc1, "readback_ok": bool(okz)})
                if not okz:
                    errs.append("%s: location readback not clean: before=%s after=%s want z=%.3f"
                                % (label, loc0, loc1, TASK_LIGHT_Z))
                say("FACTORY_LIGHT_MOVE %s z %.3f -> %s ok=%s"
                    % (label, loc0["z"], loc1["z"] if loc1 else None, okz))

        comps, why_not = light_components_of(actor)
        if not comps:
            errs.append("%s: no LightComponent found (%s)" % (label, why_not))

        if label == "AAA_Task_00" and comps:
            comp = comps[0]
            for prop, val in TASK00_PROPS:
                ok = False
                last = None
                try:
                    comp.set_editor_property(prop, val)
                    ok = True
                except Exception as exc:
                    last = exc
                sec["props_set"].append({"label": label, "component": comp.get_name(),
                                         "prop": prop, "value": val, "ok": bool(ok),
                                         "error": None if ok else str(last)})
                if not ok:
                    errs.append("%s %s=%r: %s" % (label, prop, val, last))

        rec = {"label": label, "name": b.get("name"), "class": b.get("class"),
               "location": None, "rotation": None, "scale": None, "light_components": []}
        try:
            rec["location"] = vec3(actor.get_actor_location())
        except Exception as exc:
            errs.append("%s location: %s" % (label, exc))
        try:
            rec["rotation"] = rot3(actor.get_actor_rotation())
        except Exception as exc:
            errs.append("%s rotation: %s" % (label, exc))
        try:
            rec["scale"] = vec3(actor.get_actor_scale3d())
        except Exception as exc:
            errs.append("%s scale: %s" % (label, exc))
        for comp in comps:
            rec["light_components"].append(read_light_props(comp, errs, label))
        sec["lights"].append(rec)

    sec["matched_labels"] = sorted(matched)
    missing = [l for l in FACTORY_LIGHT_EXPECTED if l not in matched]
    sec["missing_expected_labels"] = missing
    if missing:
        errs.append("missing expected lights: %s" % missing)
    sec["lights"].sort(key=lambda r: (r.get("label") or "", r.get("name") or ""))

    # ---- verification of every light
    for lr in sec["lights"]:
        label = lr.get("label")
        z = (lr.get("location") or {}).get("z")
        z_ok = (z is not None and abs(float(z) - TASK_LIGHT_Z) <= 0.01)
        v = {"label": label, "z": z, "z_ok": z_ok}
        if label == "AAA_Task_00":
            props = {}
            for lc in lr.get("light_components") or []:
                props.update(lc.get("properties") or {})
            bad = []
            for prop, want in TASK00_PROPS:
                got = props.get(prop)
                if not _prop_matches(got, want):
                    bad.append({"prop": prop, "want": want, "got": got})
            v["task00_prop_mismatches"] = bad
            v["task00_props_ok"] = len(bad) == 0
            if bad:
                errs.append("AAA_Task_00 props still wrong after set: %s" % bad)
        v["ok"] = bool(z_ok and v.get("task00_props_ok", True))
        if not z_ok:
            errs.append("%s z=%r expected %.3f" % (label, z, TASK_LIGHT_Z))
        sec["verification"].append(v)

    say("FACTORY_LIGHTS matched=%d moved=%d props_set=%d"
        % (len(matched), len(sec["moved"]), len(sec["props_set"])))
    for lr in sec["lights"]:
        rot = lr.get("rotation") or {}
        loc = lr.get("location") or {}
        for lc in lr.get("light_components") or []:
            p = lc.get("properties") or {}
            col = p.get("light_color") or {}
            say("FACTORY_LIGHT label=%s loc=(%.1f,%.1f,%.3f) rot=(roll=%.2f,pitch=%.2f,yaw=%.2f) "
                "intensity=%s radius=%s inner=%s outer=%s temp=%s use_temp=%s shadows=%s "
                "color=(%s,%s,%s)"
                % (lr.get("label"),
                   float(loc.get("x", 0.0)), float(loc.get("y", 0.0)), float(loc.get("z", 0.0)),
                   float(rot.get("roll", 0.0)), float(rot.get("pitch", 0.0)), float(rot.get("yaw", 0.0)),
                   p.get("intensity"), p.get("attenuation_radius"),
                   p.get("inner_cone_angle"), p.get("outer_cone_angle"),
                   p.get("temperature"), p.get("use_temperature"), p.get("cast_shadows"),
                   col.get("r"), col.get("g"), col.get("b")))

    saved, sroute, attempts = save_current_level(errs, "L_FactoryNight")
    sec["save"] = {"saved": bool(saved), "route": sroute, "attempts": attempts}
    say("FACTORY_LIGHTS save saved=%s route=%s" % (saved, sroute))
    return sec


# ---------------------------------------------- factory floor diagnostic (read-only)
def _material_diag(mat, errs):
    out = {"object_path": None, "class": None, "blend_mode": None, "shading_model": None,
           "two_sided": None, "material_domain": None, "expressions": [],
           "property_links": {}, "textures": [], "recompile_errors": None}
    try:
        out["object_path"] = str(mat.get_path_name())
    except Exception as exc:
        errs.append("material.get_path_name: %s" % exc)
    try:
        out["class"] = str(mat.get_class().get_name())
    except Exception as exc:
        errs.append("material.get_class: %s" % exc)
    for prop in ("blend_mode", "shading_model", "two_sided", "material_domain"):
        try:
            v = mat.get_editor_property(prop)
            if prop in ("blend_mode", "shading_model", "material_domain"):
                d = enum_fields(prop, v)
                d[prop] = plain(v)
                out.update(d)
            else:
                out[prop] = bool(v)
        except Exception as exc:
            errs.append("material.%s: %s" % (prop, exc))

    mel = getattr(unreal, "MaterialEditingLibrary", None)
    if mel is None:
        errs.append("MaterialEditingLibrary unavailable")
        return out
    exprs = []
    try:
        exprs = list(mel.get_material_expressions(mat) or [])
    except Exception as exc:
        errs.append("get_material_expressions: %s" % exc)
    for i, ex in enumerate(exprs):
        row = {"index": i, "class": None, "name": None, "props": {}, "inputs_nonnull": []}
        try:
            row["class"] = str(ex.get_class().get_name())
        except Exception as exc:
            errs.append("expr[%d].get_class: %s" % (i, exc))
        try:
            row["name"] = str(ex.get_name())
        except Exception:
            pass
        for prop in ("texture", "sampler_type", "parameter_name", "u_tiling", "v_tiling",
                     "coordinate_index", "r", "g", "b", "a", "desc", "const_r",
                     "const_g", "const_b", "const_a"):
            try:
                v = ex.get_editor_property(prop)
            except Exception:
                continue
            if v is None or isinstance(v, (bool, int, float, str)):
                row["props"][prop] = plain(v)
            else:
                try:
                    row["props"][prop] = str(v.get_path_name())
                except Exception:
                    row["props"][prop] = plain(v)
        try:
            ins = mel.get_inputs_for_material_expression(mat, ex)
            ins_l = list(ins) if ins is not None else []
            for k, ent in enumerate(ins_l):
                if ent is None:
                    continue
                d = {"index": k}
                try:
                    d["str"] = str(ent)
                except Exception:
                    pass
                try:
                    v = getattr(ent, "expression", None)
                    if v is not None:
                        d["expression"] = "%s:%s" % (str(v.get_name()), str(v.get_class().get_name()))
                except Exception:
                    pass
                try:
                    d["output_index"] = plain(getattr(ent, "output_index", None))
                    d["input_name"] = plain(getattr(ent, "input_name", None))
                except Exception:
                    pass
                row["inputs_nonnull"].append(d)
            row["input_count"] = len(ins_l)
        except Exception as exc:
            row["inputs_error"] = str(exc)
        out["expressions"].append(row)

    try:
        members = [n for n in dir(unreal.MaterialProperty) if n.startswith("MP_")]
    except Exception as exc:
        members = []
        errs.append("MaterialProperty enum: %s" % exc)
    for n in members:
        try:
            pv = getattr(unreal.MaterialProperty, n)
            nm = mel.get_material_property_input_node_output_name(mat, pv)
            out["property_links"][n] = plain(nm)
        except Exception as exc:
            out["property_links"][n] = "ERR: %s" % exc

    # textures referenced by the expressions: can each one be loaded, and what is it?
    seen = set()
    for row in out["expressions"]:
        tp = (row.get("props") or {}).get("texture")
        if not tp or not isinstance(tp, str) or not tp.startswith("/Game/"):
            continue
        pkg = package_of(tp)
        if pkg in seen:
            continue
        seen.add(pkg)
        terr = []
        tex, troute = load_asset(pkg, terr, "texture")
        trec = {"path": pkg, "object_path": tp, "loaded": tex is not None,
                "route": troute, "class": None, "size_x": None, "size_y": None, "srgb": None}
        if tex is not None:
            try:
                trec["class"] = str(tex.get_class().get_name())
            except Exception:
                pass
            try:
                trec["size_x"] = int(tex.blueprint_get_size_x())
                trec["size_y"] = int(tex.blueprint_get_size_y())
            except Exception:
                pass
            try:
                trec["srgb"] = bool(tex.get_editor_property("srgb"))
            except Exception:
                pass
        out["textures"].append(trec)
        if tex is None:
            errs.append("floor material texture could not be loaded: %s" % pkg)
    return out


def section_factory_floor_diag():
    errs = []
    sec = {"map": "L_FactoryNight", "map_identity_ok": False, "material_path": FLOOR_MATERIAL_PATH,
           "material": None, "floor_actor": None, "read_only": True, "errors": errs}
    world, ident, ierrs = ensure_map("L_FactoryNight")
    errs.extend(ierrs)
    sec["map_identity_ok"] = bool(ident.get("all_ok"))
    if world is None:
        return sec

    mat, route = load_asset(FLOOR_MATERIAL_PATH, errs, "floor material")
    sec["material_load_route"] = route
    if mat is not None:
        sec["material"] = _material_diag(mat, errs)
        m = sec["material"]
        say("FLOOR_MAT class=%s blend=%s shading=%s two_sided=%s exprs=%d links=%s"
            % (m.get("class"), m.get("blend_mode"), m.get("shading_model"),
               m.get("two_sided"), len(m.get("expressions") or []),
               {k: v for k, v in (m.get("property_links") or {}).items()
                if v not in (None, "", "None")}))
        for row in m.get("expressions") or []:
            say("FLOOR_MAT_EXPR [%d] %s props=%s inputs=%s"
                % (row.get("index"), row.get("class"), row.get("props"),
                   row.get("inputs_nonnull")))
        for t in m.get("textures") or []:
            say("FLOOR_MAT_TEX path=%s loaded=%s class=%s size=%sx%s srgb=%s"
                % (t.get("path"), t.get("loaded"), t.get("class"),
                   t.get("size_x"), t.get("size_y"), t.get("srgb")))

    actors, src = all_level_actors(errs)
    sec["actor_source"] = src
    for actor in actors:
        try:
            label = str(actor.get_actor_label())
        except Exception:
            continue
        if label != FLOOR_ACTOR_LABEL:
            continue
        b = actor_basic(actor, errs)
        rec = {"name": b.get("name"), "label": label, "class": b.get("class"),
               "location": None, "rotation": None, "scale": None, "bounds": None,
               "component": {}}
        try:
            rec["location"] = vec3(actor.get_actor_location())
        except Exception as exc:
            errs.append("floor location: %s" % exc)
        try:
            rec["rotation"] = rot3(actor.get_actor_rotation())
        except Exception as exc:
            errs.append("floor rotation: %s" % exc)
        try:
            rec["scale"] = vec3(actor.get_actor_scale3d())
        except Exception as exc:
            errs.append("floor scale: %s" % exc)
        rec["bounds"] = actor_bounds(actor, b, errs)
        comp = static_mesh_component(actor, b, errs)
        if comp is not None:
            c = rec["component"]
            for prop in ("mobility", "cast_shadow", "visible", "affect_distance_field_lighting",
                         "override_materials", "static_mesh", "lightmap_type",
                         "override_light_map_resolution"):
                try:
                    v = comp.get_editor_property(prop)
                    if prop in ("override_materials",):
                        lst = []
                        for it in list(v or []):
                            lst.append(str(it.get_path_name()) if it is not None else None)
                        c[prop] = lst
                    elif prop == "static_mesh":
                        c[prop] = str(v.get_path_name()) if v is not None else None
                    else:
                        c[prop] = plain(v)
                except Exception as exc:
                    c[prop + "_error"] = str(exc)
        sec["floor_actor"] = rec
        say("FLOOR_ACTOR name=%s loc=%s rot=%s comp=%s"
            % (rec.get("name"), rec.get("location"), rec.get("rotation"), rec.get("component")))
    if sec["floor_actor"] is None:
        errs.append("floor actor label %s not found" % FLOOR_ACTOR_LABEL)
    return sec


# ------------------------------------------------------------------------ home
def section_home_threat():
    errs = []
    sec = {
        "map": "L_HomeDawn",
        "map_identity_ok": False,
        "actor_source": None,
        "scanned_actors": 0,
        "intent_stage_yaw_deg": STAGE_YAW_DEG,
        "stage_yaw_tol_deg": STAGE_YAW_TOL_DEG,
        "target_name": THREAT_TARGET_NAME,
        "touched": [],
        "matched_count": 0,
        "threat_actors": [],
        "save": {},
        "errors": errs,
    }
    world, ident, ierrs = ensure_map("L_HomeDawn")
    errs.extend(ierrs)
    sec["map_identity_ok"] = bool(ident.get("all_ok"))
    if world is None:
        return sec

    actors, src = all_level_actors(errs)
    sec["actor_source"] = src
    sec["scanned_actors"] = len(actors)

    target_found = False
    for actor in actors:
        b = actor_basic(actor, errs)
        blob = " ".join([
            b.get("label") or "", b.get("name") or "",
            b.get("class") or "", b.get("class_path") or "",
        ]).lower()
        if "threat" not in blob:
            continue
        rec = {
            "label": b.get("label"), "name": b.get("name"),
            "class": b.get("class"), "location": None, "rotation": None, "scale": None,
            "yaw_delta_vs_intent_stage_deg": None, "mis_rotated": None,
        }
        try:
            rec["location"] = vec3(actor.get_actor_location())
        except Exception as exc:
            errs.append("%s location: %s" % (b.get("name"), exc))
        if str(b.get("name")) == THREAT_TARGET_NAME:
            target_found = True
            old = None
            try:
                old = rot3(actor.get_actor_rotation())
            except Exception as exc:
                errs.append("%s pre rotation: %s" % (THREAT_TARGET_NAME, exc))
            try:
                actor.set_actor_rotation(
                    unreal.Rotator(roll=0.0, pitch=0.0, yaw=float(STAGE_YAW_DEG)), False)
            except Exception as exc:
                errs.append("%s set_actor_rotation: %s" % (THREAT_TARGET_NAME, exc))
            try:
                rb = rot3(actor.get_actor_rotation())
            except Exception as exc:
                errs.append("%s post rotation: %s" % (THREAT_TARGET_NAME, exc))
                rb = None
            ok = False
            if rb is not None:
                ok = (abs(rb["roll"]) <= ROT_EPS_DEG and abs(rb["pitch"]) <= ROT_EPS_DEG
                      and abs(angle_delta(rb["yaw"], STAGE_YAW_DEG)) <= 0.1)
            if not ok:
                errs.append("%s: rotation readback not clean: %s (old=%s want yaw %.2f)"
                            % (THREAT_TARGET_NAME, rb, old, STAGE_YAW_DEG))
            sec["touched"].append({"name": b.get("name"), "label": b.get("label"),
                                   "old_rotation": old, "new_rotation": rb,
                                   "readback_ok": bool(ok)})
        try:
            rec["rotation"] = rot3(actor.get_actor_rotation())
        except Exception as exc:
            errs.append("%s rotation: %s" % (b.get("name"), exc))
        try:
            rec["scale"] = vec3(actor.get_actor_scale3d())
        except Exception as exc:
            errs.append("%s scale: %s" % (b.get("name"), exc))
        if rec["rotation"] is not None:
            d_int = angle_delta(rec["rotation"]["yaw"], STAGE_YAW_DEG)
            rec["yaw_delta_vs_intent_stage_deg"] = round(d_int, 3)
            rec["mis_rotated"] = bool(abs(d_int) > STAGE_YAW_TOL_DEG)
        sec["threat_actors"].append(rec)

    sec["threat_actors"].sort(key=lambda r: (r.get("name") or "", r.get("label") or ""))
    sec["matched_count"] = len(sec["threat_actors"])
    if not target_found:
        errs.append("target actor %s not found among threat-matching actors" % THREAT_TARGET_NAME)
    say("HOME_THREAT scanned=%d matched=%d touched=%d"
        % (sec["scanned_actors"], sec["matched_count"], len(sec["touched"])))
    for r in sec["threat_actors"]:
        rot = r.get("rotation") or {}
        loc = r.get("location") or {}
        sc = r.get("scale") or {}
        say("HOME_THREAT_ACTOR name=%s label=%s class=%s loc=(%.1f,%.1f,%.1f) "
            "rot=(roll=%.2f,pitch=%.2f,yaw=%.2f) scale=(%.3f,%.3f,%.3f) "
            "delta_intent=%s mis_rotated=%s"
            % (r.get("name"), r.get("label"), r.get("class"),
               float(loc.get("x", 0.0)), float(loc.get("y", 0.0)), float(loc.get("z", 0.0)),
               float(rot.get("roll", 0.0)), float(rot.get("pitch", 0.0)), float(rot.get("yaw", 0.0)),
               float(sc.get("x", 0.0)), float(sc.get("y", 0.0)), float(sc.get("z", 0.0)),
               r.get("yaw_delta_vs_intent_stage_deg"), r.get("mis_rotated")))

    saved, sroute, attempts = save_current_level(errs, "L_HomeDawn")
    sec["save"] = {"saved": bool(saved), "route": sroute, "attempts": attempts}
    say("HOME_THREAT save saved=%s route=%s" % (saved, sroute))
    return sec


# ------------------------------------------------------------------- step runner
def run_step(name, fn):
    say("STEP %s BEGIN" % name)
    try:
        sec = fn()
    except Exception:
        tb = traceback.format_exc()
        lines = tb.strip().splitlines()
        short = lines[-1] if lines else "exception"
        msg = "step %s failed: %s" % (name, short)
        R["errors"].append(msg)
        R["steps"][name] = {"ok": False, "error_count": 1, "traceback": tb}
        R[name] = {"ok": False, "error": msg, "errors": [short]}
        say("STEP %s FAIL %s" % (name, short))
        return
    if not isinstance(sec, dict):
        sec = {"value": sec}
    local = list(sec.get("errors") or [])
    for e in local:
        R["errors"].append("%s: %s" % (name, e))
    sec["ok"] = len(local) == 0
    R[name] = sec
    R["steps"][name] = {"ok": bool(sec["ok"]), "error_count": len(local)}
    say("STEP %s %s errors=%d" % (name, "OK" if sec["ok"] else "PARTIAL", len(local)))


def run():
    R["started_utc"] = iso()
    R["editor_pid"] = os.getpid()
    R["out_json"] = OUT_JSON
    try:
        R["engine_version"] = str(unreal.SystemLibrary.get_engine_version())
    except Exception as exc:
        R["meta_errors"].append("engine_version: %s" % exc)
    try:
        R["command_line"] = str(unreal.SystemLibrary.get_command_line())
    except Exception as exc:
        R["meta_errors"].append("command_line: %s" % exc)
        try:
            R["command_line"] = " ".join(str(a) for a in sys.argv)
            R["meta_errors"].append("command_line: fell back to sys.argv")
        except Exception:
            pass
    cmd = (R.get("command_line") or "").lower()
    if "-nullrhi" in cmd:
        R["rhi_mode"] = "nullrhi"
    elif cmd:
        R["rhi_mode"] = "rhi"
    else:
        R["rhi_mode"] = "UNVERIFIED"
    say("BEGIN version=%s pid=%s rhi=%s here=%s"
        % (FIX_VERSION, R["editor_pid"], R["rhi_mode"], HERE))

    # Park is the EditorStartupMap -> fix first (no reload).  Assets are map-independent.
    # Factory loads once; floor diagnostic then sees factory still current (no reload).
    # Home loads once.
    run_step("park_rotators", section_park_rotators)
    run_step("materials_nanite", section_materials_nanite)
    run_step("factory_lights", section_factory_lights)
    run_step("factory_floor_diag", section_factory_floor_diag)
    run_step("home_threat", section_home_threat)

    maps_ok = True
    for m in MAP_ORDER:
        mi = R["maps"].get(m)
        if not mi or not mi.get("all_ok"):
            maps_ok = False
    R["all_maps_identity_ok"] = bool(maps_ok)
    R["finished_utc"] = iso()

    if R["errors"]:
        any_ok = any((v or {}).get("ok") for v in R["steps"].values())
        R["verdict"] = "PARTIAL" if any_ok else "FAIL"
    else:
        R["verdict"] = "PASS" if maps_ok else "FAIL"
    R["ok"] = 1 if R["verdict"] == "PASS" else 0

    wrote = False
    try:
        write_json(OUT_JSON, R)
        wrote = True
    except Exception as exc:
        R["errors"].append("write_json: %s" % exc)
    say("VERDICT %s ok=%d errors=%d all_maps_identity_ok=%s wrote_json=%s json=%s"
        % (R["verdict"], R["ok"], len(R["errors"]), R["all_maps_identity_ok"],
           wrote, OUT_JSON))
    emit_done(R["ok"], "json=%s verdict=%s errors=%d"
              % (OUT_JSON, R["verdict"], len(R["errors"])))


def main():
    try:
        run()
    except Exception:
        tb = traceback.format_exc()
        lines = tb.strip().splitlines()
        short = lines[-1] if lines else "exception"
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
            unreal.log_error("[w27] W27FIX FATAL\n" + tb)
        except Exception:
            pass
        try:
            print("[w27] W27FIX FATAL: " + short)
            sys.stdout.flush()
        except Exception:
            pass
        emit_done(0, "json=%s verdict=FAIL" % OUT_JSON)


try:
    main()
except Exception:
    _tb = traceback.format_exc()
    try:
        unreal.log_error("[w27] W27FIX FATAL\n" + _tb)
    except Exception:
        pass
    try:
        print("[w27] W27FIX FATAL")
    except Exception:
        pass
    try:
        emit_done(0, "verdict=FAIL")
    except Exception:
        pass
