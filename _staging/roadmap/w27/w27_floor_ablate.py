"""w27 Factory floor ablation -- WHICH surface is the flat neutral-grey plane?

The w27 capture proved hiding SM_FactoryFloor (actor-level editor hide) leaves
the grey plane pixel-identical (mean RGB 41.5/42.1/43.9 both frames).  This
script runs a set of in-memory ablations at the same camera and screenshots each
one.  Nothing is saved: every action is restored when its station ends, and the
editor is killed after the run.

Hypotheses tested, one station each:
  ctl                    no change (control)
  hide_all_sm            all StaticMeshActor temporarily hidden in editor --
                         proves the hide route reaches the screenshot at all
  fog_zero               ExponentialHeightFog fog_density -> 0 (volumetric off)
  atmo_ground_green      SkyAtmosphere ground_albedo -> pure green -- if the grey
                         plane turns green it is the sky atmosphere's planet
                         ground term (default FColor(170,170,170) = grey)
  floor_flip             SM_FactoryFloor actor roll -90 -> +90 -- if the plate is
                         single-sided and culled from above, flipping makes it
                         visible (or makes it vanish if it was visible before)
  floor_moved_down       SM_FactoryFloor actor z -600
  floor_worldgrid        SM_FactoryFloor override material slot0 -> engine grid
  hide_all_sm_fog_zero   both at once -- if the plane persists with every static
                         mesh hidden and fog off, it is neither geometry nor fog

Also dumps the read-only environment (ExponentialHeightFog / SkyAtmosphere /
SkyLight / DirectionalLight components, PostProcessVolume flags) at startup.

Ledger: _staging/roadmap/w27/ablate_<MAP>_<TS>.json (+ _latest.json).
Frames: _staging/roadmap/w27/frames/w27ablate_<MAP>_<slug>.png.
"""
import json
import math
import os
import time

ROOT = r"E:\GNight"
OUT_DIR = r"E:\GNight\_staging\roadmap\w27"
FRAMES_DIR = os.path.join(OUT_DIR, "frames")
SCREENSHOT_DIR = os.path.join(ROOT, "Saved", "Screenshots")
MAP_NAME = (os.environ.get("W27_CAPTURE_MAP") or "L_FactoryNight").strip()
ROOT_MAP = "/Game/GrandpaNight/Maps/" + MAP_NAME

TS = time.strftime("%Y%m%d_%H%M%S")
LEDGER_JSON = os.path.join(OUT_DIR, "ablate_%s_%s.json" % (MAP_NAME, TS))
LATEST_JSON = os.path.join(OUT_DIR, "ablate_%s_latest.json" % MAP_NAME)
LOG_PATH = os.path.join(OUT_DIR, "ablate_%s_%s.log" % (MAP_NAME, TS))

SHOT_W, SHOT_H = 1600, 900
SETTLE_REQUESTS = 6
SETTLE_SPACING_S = 0.4
WARMUP_TICKS = 8
WRITE_SETTLE_S = 0.8
HARVEST_WAIT_S = 20.0
CAPTURE_DEADLINE_S = 360.0

CAM = {"x": 2100.0, "y": -2100.0, "z": 340.0, "pitch": -25.0, "yaw": 0.0}

# (slug, [ops], basis)
STATIONS = [
    ("ctl", [],
     "down pose, no change (control for all ablations)"),
    ("hide_all_sm", ["hide_all_sm"],
     "every StaticMeshActor temporarily hidden in editor"),
    ("fog_zero", ["fog_zero"],
     "ExponentialHeightFog fog_density -> 0 (volumetric fog off if enabled)"),
    ("atmo_ground_green", ["atmo_ground_green"],
     "SkyAtmosphere ground_albedo -> pure green"),
    ("floor_flip", ["floor_flip"],
     "SM_FactoryFloor actor rotation roll -90 -> +90"),
    ("floor_moved_down", ["floor_move_down"],
     "SM_FactoryFloor actor location z -600"),
    ("floor_worldgrid", ["floor_worldgrid"],
     "SM_FactoryFloor override material slot0 -> /Engine/EngineMaterials/WorldGridMaterial"),
    ("hide_all_sm_fog_zero", ["hide_all_sm", "fog_zero"],
     "all StaticMeshActors hidden AND fog_density 0"),
]

FOG_PROPS = [
    "fog_density", "fog_height_falloff", "fog_height", "fog_max_opacity",
    "start_distance", "fog_cutoff_distance", "second_fog_density",
    "second_fog_height_offset", "second_fog_height_falloff",
    "fog_inscattering_luminance", "directional_inscattering_luminance",
    "directional_inscattering_exponent", "directional_inscattering_start_distance",
    "b_enable_volumetric_fog", "volumetric_fog_scattering_distribution",
    "volumetric_fog_albedo", "volumetric_fog_emissive",
    "volumetric_fog_extinction_scale", "volumetric_fog_distance",
    "volumetric_fog_start_distance",
    "b_override_light_colors_with_fog_inscattering_colors",
]
ATMO_PROPS = [
    "bottom_radius", "ground_albedo", "atmosphere_height",
    "multi_scattering_factor", "rayleigh_scattering_scale",
    "mie_scattering_scale", "mie_absorption_scale", "mie_anisotropy",
    "other_absorption_scale", "sky_luminance_factor",
    "sky_and_aerial_perspective_luminance_factor", "height_fog_contribution",
    "transmittance_min_light_elevation_angle",
]
SKYLIGHT_PROPS = [
    "intensity", "light_color", "source_type", "real_time_capture",
    "indirect_lighting_intensity", "cast_shadows", "mobility",
    "volumetric_scattering_intensity", "lower_hemisphere_is_black",
    "light_source_angle",
]
DIRLIGHT_PROPS = [
    "intensity", "light_color", "mobility", "cast_shadows",
    "atmosphere_sun_light", "atmosphere_sun_light_index", "use_temperature",
    "temperature", "specular_scale", "diffuse_scale",
    "indirect_lighting_intensity", "volumetric_scattering_intensity",
]

_log: dict = {"fh": None}


def say(msg):
    line = str(msg)
    try:
        print(line)
    except Exception:
        pass
    fh = _log.get("fh")
    if fh is not None:
        try:
            fh.write(line + "\n")
        except Exception as exc:
            print("log write failed: %r" % (exc,))


def open_log():
    _log["fh"] = open(LOG_PATH, "w", encoding="utf-8", buffering=1)


def close_log():
    fh = _log.get("fh")
    _log["fh"] = None
    if fh is not None:
        try:
            fh.close()
        except OSError:
            pass


def write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, sort_keys=False)
        fh.flush()
    os.replace(tmp, path)


_cap: dict = {"active": False}
_held: dict = {}


def _plain(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    for keys in (("x", "y", "z"), ("pitch", "yaw", "roll"), ("r", "g", "b", "a")):
        if all(hasattr(v, k) for k in keys):
            out = {}
            for k in keys:
                try:
                    out[k] = round(float(getattr(v, k)), 4)
                except Exception:
                    out[k] = str(getattr(v, k))
            return out
    try:
        return str(v)[:200]
    except Exception:
        return None


def _getp(obj, name):
    try:
        return {"value": _plain(obj.get_editor_property(name))}
    except Exception as exc:
        return {"error": str(exc)[:160]}


def _first_comp(actor, cls, propnames):
    try:
        comps = list(actor.get_components_by_class(cls))
        if comps:
            return comps[0]
    except Exception:
        pass
    for pn in propnames:
        try:
            c = actor.get_editor_property(pn)
            if c is not None:
                return c
        except Exception:
            pass
    return None


def dump_env():
    import unreal
    out = {"actors": [], "errors": []}
    try:
        eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        actors = list(eas.get_all_level_actors())
    except Exception as exc:
        out["errors"].append("actors: %r" % (exc,))
        return out
    wanted = {"ExponentialHeightFog", "SkyAtmosphere", "SkyLight",
              "DirectionalLight", "PostProcessVolume"}
    for a in actors:
        try:
            cn = a.get_class().get_name()
        except Exception:
            continue
        if cn not in wanted:
            continue
        rec = {"class": cn}
        try:
            rec["label"] = str(a.get_actor_label())
        except Exception:
            pass
        try:
            rec["name"] = str(a.get_name())
        except Exception:
            pass
        try:
            rec["location"] = _plain(a.get_actor_location())
        except Exception:
            pass
        comp = None
        props = None
        if cn == "ExponentialHeightFog":
            comp = _first_comp(a, unreal.ExponentialHeightFogComponent, ("component",))
            props = FOG_PROPS
        elif cn == "SkyAtmosphere":
            comp = _first_comp(a, unreal.SkyAtmosphereComponent,
                               ("sky_atmosphere_component", "component"))
            props = ATMO_PROPS
        elif cn == "SkyLight":
            comp = _first_comp(a, unreal.SkyLightComponent, ("light_component",))
            props = SKYLIGHT_PROPS
        elif cn == "DirectionalLight":
            comp = _first_comp(a, unreal.DirectionalLightComponent,
                               ("directional_light_component", "light_component"))
            props = DIRLIGHT_PROPS
        elif cn == "PostProcessVolume":
            props = ["unbound", "blend_weight", "priority", "enabled"]
            rec["props"] = {k: _getp(a, k) for k in props}
            out["actors"].append(rec)
            continue
        if comp is not None:
            try:
                rec["comp_class"] = comp.get_class().get_name()
            except Exception:
                pass
            rec["props"] = {k: _getp(comp, k) for k in props}
        else:
            rec["comp_missing"] = True
        out["actors"].append(rec)
    return out


def assert_map(loaded):
    import unreal
    rec = {}
    world = None
    try:
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        world = ues.get_editor_world()
    except Exception as exc:
        rec["error"] = repr(exc)
    a1 = a2 = a2b = a3 = None
    if world is not None:
        try:
            a2 = world.get_name()
            a2b = world.get_path_name()
        except Exception as exc:
            rec["world_error"] = repr(exc)
        try:
            a1 = unreal.GameplayStatics.get_current_level_name(world)
        except Exception as exc:
            rec["level_error"] = repr(exc)
    if loaded is not None:
        try:
            a3 = loaded.get_path_name()
        except Exception as exc:
            rec["load_error"] = repr(exc)
    ok = (a1 == MAP_NAME and a2 == MAP_NAME
          and str(a2b or "").endswith("." + MAP_NAME)
          and str(a3 or "").endswith("." + MAP_NAME))
    rec.update({"1_get_current_level_name": a1, "2_editor_world_name": a2,
                "2b_editor_world_path": a2b, "3_load_map_return_path": a3,
                "all_ok": bool(ok)})
    say("[w27] map assert 1 get_current_level_name = %r" % (a1,))
    say("[w27] map assert 2 editor world name    = %r" % (a2,))
    say("[w27] map assert 2b editor world path   = %r" % (a2b,))
    say("[w27] map assert 3 load_map return path = %r" % (a3,))
    say("[w27] map assert ALL = %s" % ("OK" if ok else "MISMATCH"))
    return bool(ok), rec


def _v3(v):
    return {"x": round(float(v.x), 2), "y": round(float(v.y), 2),
            "z": round(float(v.z), 2)}


def _r3(r):
    return {"pitch": round(float(r.pitch), 2), "yaw": round(float(r.yaw), 2),
            "roll": round(float(r.roll), 2)}


def _set_camera(ues, st):
    import unreal
    ues.set_level_viewport_camera_info(
        unreal.Vector(st["loc"]["x"], st["loc"]["y"], st["loc"]["z"]),
        unreal.Rotator(pitch=st["rot"]["pitch"], yaw=st["rot"]["yaw"],
                       roll=st["rot"]["roll"]))


def _first_vector_and_rotator(value):
    vec = rot = None
    if isinstance(value, (tuple, list)):
        for item in value:
            if vec is None and hasattr(item, "x"):
                vec = item
            elif rot is None and (hasattr(item, "pitch") or hasattr(item, "yaw")):
                rot = item
    else:
        for name in ("location", "Location"):
            if hasattr(value, name):
                vec = getattr(value, name)
                break
        for name in ("rotation", "Rotation", "rotator", "Rotator"):
            if hasattr(value, name):
                rot = getattr(value, name)
                break
    return vec, rot


def _read_camera(ues):
    try:
        got = ues.get_level_viewport_camera_info()
    except Exception as exc:
        return {"error": repr(exc)}
    vec, rot = _first_vector_and_rotator(got)
    if vec is None:
        return {"raw": repr(got)}
    return {"loc": _v3(vec), "rot": _r3(rot) if rot is not None else None}


def _all_actors():
    import unreal
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    return list(eas.get_all_level_actors())


def _find_actor_by_label(label):
    for a in _all_actors():
        try:
            if a.get_actor_label() == label:
                return a
        except Exception:
            pass
        try:
            if a.get_name() == label:
                return a
        except Exception:
            pass
    return None


def _sm_actors():
    out = []
    for a in _all_actors():
        try:
            if a.get_class().get_name() == "StaticMeshActor":
                out.append(a)
        except Exception:
            pass
    return out


def _color_plain(c):
    out = {}
    for k in ("r", "g", "b", "a"):
        try:
            out[k] = int(getattr(c, k))
        except Exception:
            out[k] = str(getattr(c, k, None))
    return out


# ---- ops: each returns a record dict; apply=True applies, False restores ----


def op_hide_all_sm(apply):
    rec = {"op": "hide_all_sm", "apply": bool(apply)}
    actors = _sm_actors()
    rec["count"] = len(actors)
    ok = 0
    errs = []
    for a in actors:
        try:
            a.set_is_temporarily_hidden_in_editor(bool(apply))
            ok += 1
        except Exception as exc:
            if len(errs) < 4:
                errs.append(repr(exc))
    hid = 0
    for a in actors:
        try:
            if a.is_temporarily_hidden_in_editor(False):
                hid += 1
        except Exception:
            pass
    rec.update({"set_ok": ok, "errors": errs, "readback_hidden_count": hid})
    if apply:
        rec["ok"] = (ok == rec["count"]) and (hid == rec["count"])
    else:
        rec["ok"] = (ok == rec["count"]) and (hid == 0)
    return rec


def op_fog_zero(apply):
    import unreal
    rec = {"op": "fog_zero", "apply": bool(apply)}
    fog = None
    for a in _all_actors():
        try:
            if a.get_class().get_name() == "ExponentialHeightFog":
                fog = a
                break
        except Exception:
            pass
    rec["fog_found"] = fog is not None
    if fog is None:
        rec["ok"] = False
        return rec
    comp = _first_comp(fog, unreal.ExponentialHeightFogComponent, ("component",))
    rec["comp_found"] = comp is not None
    if comp is None:
        rec["ok"] = False
        return rec
    if apply:
        old_density = float(comp.get_editor_property("fog_density"))
        try:
            old_vol = bool(comp.get_editor_property("b_enable_volumetric_fog"))
        except Exception as exc:
            old_vol = None
            rec["vol_read_error"] = repr(exc)
        _held["fog_zero"] = {"density": old_density, "vol": old_vol}
        comp.set_fog_density(0.0)
        new_density = float(comp.get_editor_property("fog_density"))
        rec["old_density"] = old_density
        rec["new_density"] = new_density
        ok = abs(new_density) < 1e-9
        if old_vol:
            comp.set_volumetric_fog(False)
            try:
                rec["vol_after"] = bool(comp.get_editor_property("b_enable_volumetric_fog"))
            except Exception as exc:
                rec["vol_after_error"] = repr(exc)
        rec["ok"] = ok
    else:
        h = _held.get("fog_zero")
        if h is None:
            rec["ok"] = False
            rec["error"] = "no held fog state"
            return rec
        comp.set_fog_density(float(h["density"]))
        rec["restored_density"] = float(comp.get_editor_property("fog_density"))
        ok = abs(rec["restored_density"] - float(h["density"])) < 1e-6
        if h.get("vol"):
            comp.set_volumetric_fog(True)
            try:
                rec["vol_restored"] = bool(comp.get_editor_property("b_enable_volumetric_fog"))
            except Exception as exc:
                rec["vol_restore_error"] = repr(exc)
        rec["ok"] = ok
    return rec


def op_atmo_ground_green(apply):
    import unreal
    rec = {"op": "atmo_ground_green", "apply": bool(apply)}
    atmo = None
    for a in _all_actors():
        try:
            if a.get_class().get_name() == "SkyAtmosphere":
                atmo = a
                break
        except Exception:
            pass
    rec["atmo_found"] = atmo is not None
    if atmo is None:
        rec["ok"] = False
        return rec
    comp = _first_comp(atmo, unreal.SkyAtmosphereComponent,
                       ("sky_atmosphere_component", "component"))
    rec["comp_found"] = comp is not None
    if comp is None:
        rec["ok"] = False
        return rec
    if apply:
        old = comp.get_editor_property("ground_albedo")
        _held["atmo_ground_green"] = old
        rec["old"] = _color_plain(old)
        green = unreal.Color(r=0, g=255, b=0, a=255)
        comp.set_ground_albedo(green)
        new = comp.get_editor_property("ground_albedo")
        rec["new"] = _color_plain(new)
        rec["ok"] = int(new.g) == 255 and int(new.r) == 0 and int(new.b) == 0
    else:
        old = _held.get("atmo_ground_green")
        if old is None:
            rec["ok"] = False
            rec["error"] = "no held ground_albedo"
            return rec
        comp.set_ground_albedo(old)
        cur = comp.get_editor_property("ground_albedo")
        rec["restored"] = _color_plain(cur)
        rec["ok"] = _color_plain(cur) == _color_plain(old)
    return rec


def op_floor_flip(apply):
    import unreal
    rec = {"op": "floor_flip", "apply": bool(apply)}
    actor = _find_actor_by_label("SM_FactoryFloor")
    rec["found"] = actor is not None
    if actor is None:
        rec["ok"] = False
        return rec
    if apply:
        old = actor.get_actor_rotation()
        _held["floor_flip"] = old
        rec["old"] = _r3(old)
        actor.set_actor_rotation(unreal.Rotator(roll=90.0, pitch=0.0, yaw=0.0), False)
        new = actor.get_actor_rotation()
        rec["new"] = _r3(new)
        rec["ok"] = abs(float(new.roll) - 90.0) < 0.01
    else:
        old = _held.get("floor_flip")
        if old is None:
            rec["ok"] = False
            rec["error"] = "no held rotation"
            return rec
        actor.set_actor_rotation(old, False)
        cur = actor.get_actor_rotation()
        rec["restored"] = _r3(cur)
        rec["ok"] = (abs(float(cur.roll) - float(old.roll)) < 0.01
                     and abs(float(cur.pitch) - float(old.pitch)) < 0.01
                     and abs(float(cur.yaw) - float(old.yaw)) < 0.01)
    return rec


def op_floor_move_down(apply):
    import unreal
    rec = {"op": "floor_move_down", "apply": bool(apply)}
    actor = _find_actor_by_label("SM_FactoryFloor")
    rec["found"] = actor is not None
    if actor is None:
        rec["ok"] = False
        return rec
    if apply:
        old = actor.get_actor_location()
        _held["floor_move_down"] = {"x": float(old.x), "y": float(old.y), "z": float(old.z)}
        rec["old"] = _v3(old)
        actor.set_actor_location(
            unreal.Vector(float(old.x), float(old.y), float(old.z) - 600.0), False, False)
        new = actor.get_actor_location()
        rec["new"] = _v3(new)
        rec["ok"] = abs(float(new.z) - (float(old.z) - 600.0)) < 0.01
    else:
        old = _held.get("floor_move_down")
        if old is None:
            rec["ok"] = False
            rec["error"] = "no held location"
            return rec
        actor.set_actor_location(
            unreal.Vector(old["x"], old["y"], old["z"]), False, False)
        cur = actor.get_actor_location()
        rec["restored"] = _v3(cur)
        rec["ok"] = abs(float(cur.z) - old["z"]) < 0.01
    return rec


def _mat_path(m):
    if m is None:
        return None
    try:
        return str(m.get_path_name())
    except Exception:
        try:
            return str(m)
        except Exception:
            return None


def op_floor_worldgrid(apply):
    import unreal
    rec = {"op": "floor_worldgrid", "apply": bool(apply)}
    actor = _find_actor_by_label("SM_FactoryFloor")
    rec["found"] = actor is not None
    if actor is None:
        rec["ok"] = False
        return rec
    comp = None
    try:
        comp = actor.get_editor_property("static_mesh_component")
    except Exception as exc:
        rec["comp_error"] = repr(exc)
    if comp is None:
        rec["ok"] = False
        return rec
    if apply:
        old = None
        try:
            old = comp.get_material(0)
        except Exception as exc:
            rec["get_material_error"] = repr(exc)
        rec["old"] = _mat_path(old)
        grid = None
        for p in ("/Engine/EngineMaterials/WorldGridMaterial",
                  "/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial"):
            try:
                grid = unreal.EditorAssetLibrary.load_asset(p)
                if grid is not None:
                    rec["grid_asset"] = p
                    break
            except Exception as exc:
                rec.setdefault("load_errors", []).append(repr(exc))
        if grid is None:
            rec["ok"] = False
            rec["error"] = "WorldGridMaterial not loadable"
            return rec
        _held["floor_worldgrid"] = {"actor": actor, "old": old}
        comp.set_material(0, grid)
        now = None
        try:
            now = comp.get_material(0)
        except Exception as exc:
            rec["readback_error"] = repr(exc)
        rec["now"] = _mat_path(now)
        rec["ok"] = "WorldGridMaterial" in (rec["now"] or "")
    else:
        h = _held.get("floor_worldgrid")
        if h is None or h.get("old") is None:
            rec["ok"] = False
            rec["error"] = "no held material"
            return rec
        comp.set_material(0, h["old"])
        now = None
        try:
            now = comp.get_material(0)
        except Exception as exc:
            rec["readback_error"] = repr(exc)
        rec["restored"] = _mat_path(now)
        rec["ok"] = rec["restored"] == rec["old"]
    return rec


OPS = {
    "hide_all_sm": op_hide_all_sm,
    "fog_zero": op_fog_zero,
    "atmo_ground_green": op_atmo_ground_green,
    "floor_flip": op_floor_flip,
    "floor_move_down": op_floor_move_down,
    "floor_worldgrid": op_floor_worldgrid,
}

# restore order = reverse of apply order
RESTORE_ORDER = ["floor_worldgrid", "floor_move_down", "floor_flip",
                 "atmo_ground_green", "fog_zero", "hide_all_sm"]


def _apply_ops(st, apply):
    out = []
    names = st.get("ops", [])
    if apply:
        for n in names:
            fn = OPS.get(n)
            if fn is None:
                out.append({"op": n, "ok": False, "error": "unknown op"})
                continue
            try:
                out.append(fn(True))
            except Exception as exc:
                out.append({"op": n, "ok": False, "error": repr(exc)})
    else:
        for n in RESTORE_ORDER:
            if n in names:
                fn = OPS.get(n)
                try:
                    out.append(fn(False))
                except Exception as exc:
                    out.append({"op": n, "ok": False, "error": repr(exc)})
    return out


def _harvest(prefix, dst):
    now = time.time()
    best = None
    for base, _dirs, files in os.walk(SCREENSHOT_DIR):
        for fn in files:
            if not fn.lower().endswith(".png") or not fn.startswith(prefix):
                continue
            p = os.path.join(base, fn)
            try:
                t = os.path.getmtime(p)
                sz = os.path.getsize(p)
            except OSError:
                continue
            if now - t < WRITE_SETTLE_S or sz < 2000:
                continue
            if best is None or t > best[0]:
                best = (t, p, sz)
    if best is None:
        return None, None, "no stable PNG with prefix %r under %s" % (prefix, SCREENSHOT_DIR)
    try:
        with open(best[1], "rb") as fh:
            data = fh.read()
    except OSError as exc:
        return None, None, "read %s: %r" % (best[1], exc)
    if len(data) != best[2]:
        return None, None, "PNG still changing: %s" % best[1]
    try:
        with open(dst, "wb") as fh:
            fh.write(data)
    except OSError as exc:
        return None, None, "write %s: %r" % (dst, exc)
    return dst, best[1], None


def _ledger(cap, reason):
    saved = [s for s in cap["stations"] if s.get("status") == "FRAME-SAVED"]
    verdict = "PASS" if len(saved) == len(cap["stations"]) and cap.get("map_ok") else "UNVERIFIED"
    return {
        "ts": TS, "map": MAP_NAME, "reason": reason,
        "verdict": verdict, "ok": verdict == "PASS",
        "frames_saved": len(saved), "frames_total": len(cap["stations"]),
        "camera": CAM,
        "map_asserts": cap.get("map_asserts"),
        "env": cap.get("env"),
        "editor_pid": os.getpid(),
        "engine_version": cap.get("engine_version"),
        "command_line": cap.get("command_line"),
        "rhi_mode": cap.get("rhi_mode"),
        "shot_w": SHOT_W, "shot_h": SHOT_H,
        "settle_requests": SETTLE_REQUESTS, "settle_spacing_s": SETTLE_SPACING_S,
        "stations": cap["stations"],
        "shots": [s.get("png") for s in saved],
        "elapsed_s": round(time.time() - cap["t0"], 2),
    }


def _finish_capture(reason):
    import unreal
    cap = _cap
    if not cap.get("active"):
        return
    cap["active"] = False
    say("[w27] ablate finishing: %s" % reason)
    finished = ("FRAME-SAVED", "NO-FRAME", "CAMERA-FAILED", "DEADLINE")
    for st in cap["stations"]:
        if st.get("status") not in finished:
            st["status"] = "NOT-REACHED"
        if st.get("ops") and st.get("apply") and not st.get("restore"):
            try:
                st["restore"] = _apply_ops(st, False)
            except Exception as exc:
                st["restore_error"] = repr(exc)
    led = _ledger(cap, reason)
    try:
        write_json(LEDGER_JSON, led)
        write_json(LATEST_JSON, led)
        say("[w27] ablate ledger -> %s" % LEDGER_JSON)
    except Exception as exc:
        say("[w27] ablate ledger write FAILED: %r" % (exc,))
    handle = cap.get("handle")
    if handle is not None:
        try:
            unreal.unregister_slate_post_tick_callback(handle)
        except Exception as exc:
            say("[w27] unregister tick failed: %r" % (exc,))
    say("W27 ABLATE VERDICT: %s frames=%d/%d map=%s reason=%s"
        % (led["verdict"], led["frames_saved"], led["frames_total"], MAP_NAME, reason))
    for st in cap["stations"]:
        say("W27 ABLATE FRAME station=%s status=%s png=%s"
            % (st["slug"], st.get("status"), st.get("png")))
    say("[w27] W27ABLATE DONE ok=%d map=%s json=%s verdict=%s frames=%d/%d"
        % (1 if led["ok"] else 0, MAP_NAME, LEDGER_JSON, led["verdict"],
           led["frames_saved"], led["frames_total"]))
    close_log()
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as exc:
        say("[w27] keep-alive release failed: %r" % (exc,))


def _station_start(st, ues, cap):
    st["status"] = "running"
    if st.get("ops"):
        st["apply"] = _apply_ops(st, True)
        say("[w27] station %r APPLY %s" % (st["slug"], json.dumps(st["apply"])))
    say("[w27] station %r camera -> loc=%s rot=%s (%s)"
        % (st["slug"], st["loc"], st["rot"], st.get("basis")))
    try:
        _set_camera(ues, st)
    except Exception as exc:
        st["status"] = "CAMERA-FAILED"
        st["error"] = "set camera: %r" % (exc,)
        say("[w27] station %r CAMERA-FAILED: %r" % (st["slug"], exc))
        if st.get("ops") and st.get("apply"):
            st["restore"] = _apply_ops(st, False)
        st["phase"] = "done"
        cap["i"] += 1
        return
    back = _read_camera(ues)
    st["camera_readback"] = back
    if back and "loc" in back:
        d = math.sqrt(sum((float(back["loc"][k]) - float(st["loc"][k])) ** 2
                          for k in ("x", "y", "z")))
        st["camera_delta_cm"] = round(d, 2)
        say("[w27] station %r camera read-back delta = %.2f cm" % (st["slug"], d))
    st["phase"] = "warm"
    st["warm"] = WARMUP_TICKS


def _tick(_delta):
    cap = _cap
    if not cap.get("active"):
        return
    try:
        _tick_body(cap)
    except Exception as exc:
        say("[w27] tick exception: %r" % (exc,))
        cap["tick_error"] = repr(exc)
        _finish_capture("tick exception")


def _tick_body(cap):
    import unreal
    now = time.time()
    if now - cap["t0"] > CAPTURE_DEADLINE_S:
        for st in cap["stations"]:
            if st.get("status") in (None, "pending", "running"):
                st["status"] = "DEADLINE"
        _finish_capture("deadline %.0fs" % CAPTURE_DEADLINE_S)
        return
    if cap["i"] >= len(cap["stations"]):
        _finish_capture("complete")
        return
    ues = cap["ues"]
    st = cap["stations"][cap["i"]]
    phase = st.get("phase")
    if phase is None:
        _station_start(st, ues, cap)
        return
    if phase == "warm":
        st["warm"] -= 1
        if st["warm"] <= 0:
            st["phase"] = "req"
            st["req"] = 0
            st["next_t"] = time.time()
        return
    if phase == "req":
        if now < st["next_t"]:
            return
        name = "%s_%s_f%d" % (cap["name_tag"], st["slug"], st["req"])
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(SHOT_W, SHOT_H, name)
        except Exception as exc:
            st["error"] = "take_high_res_screenshot: %r" % (exc,)
            say("[w27] station %r screenshot FAILED: %r" % (st["slug"], exc))
        st.setdefault("requests", []).append(name)
        st["req"] += 1
        st["last_req_t"] = time.time()
        if st["req"] >= SETTLE_REQUESTS:
            st["phase"] = "harvest"
            st["give_up_at"] = st["last_req_t"] + HARVEST_WAIT_S
        else:
            st["next_t"] = st["last_req_t"] + SETTLE_SPACING_S
        return
    if phase == "harvest":
        prefix = "%s_%s_f" % (cap["name_tag"], st["slug"])
        dst = os.path.join(FRAMES_DIR, "w27ablate_%s_%s.png" % (MAP_NAME, st["slug"]))
        path, src, why = _harvest(prefix, dst)
        if path is None:
            if time.time() < st["give_up_at"]:
                return
            st["status"] = "NO-FRAME"
            st["error"] = st.get("error") or why
        else:
            st["status"] = "FRAME-SAVED"
            st["png"] = path
            st["source_png"] = src
        if st.get("ops") and st.get("apply"):
            st["restore"] = _apply_ops(st, False)
            say("[w27] station %r RESTORE %s" % (st["slug"], json.dumps(st["restore"])))
        say("[w27] station %r %s png=%s src=%s"
            % (st["slug"], st["status"], st.get("png"), st.get("source_png")))
        st["phase"] = "done"
        cap["i"] += 1
        cap["f"] = 0
        return


def plan_stations():
    out = []
    for slug, ops, basis in STATIONS:
        out.append({"slug": slug, "ops": list(ops), "basis": basis,
                    "loc": {"x": CAM["x"], "y": CAM["y"], "z": CAM["z"]},
                    "rot": {"pitch": CAM["pitch"], "yaw": CAM["yaw"], "roll": 0.0},
                    "status": "pending", "phase": None})
    return out


def run():
    import unreal
    open_log()
    try:
        os.makedirs(FRAMES_DIR, exist_ok=True)
    except OSError as exc:
        say("[w27] frames dir create failed: %r" % (exc,))
    engine = ""
    cmdline = ""
    try:
        engine = unreal.SystemLibrary.get_engine_version()
    except Exception:
        pass
    try:
        cmdline = unreal.SystemLibrary.get_command_line()
    except Exception:
        pass
    rhi_mode = "nullrhi" if "-nullrhi" in cmdline.lower() else "rhi"
    name_tag = "w27abl_%s_%s" % (MAP_NAME, TS)
    say("[w27] ABLATE begin map=%s ts=%s engine=%s rhi_mode=%s pid=%d"
        % (MAP_NAME, TS, engine, rhi_mode, os.getpid()))
    loaded = unreal.EditorLoadingAndSavingUtils.load_map(ROOT_MAP)
    say("[w27] load_map(%s) -> %r" % (ROOT_MAP, loaded))
    ok, assert_rec = assert_map(loaded)
    if not ok:
        say("W27 ABLATE VERDICT: UNVERIFIED map_asserts=%s" % json.dumps(assert_rec))
        say("[w27] W27ABLATE DONE ok=0 map=%s json=none verdict=UNVERIFIED frames=0/0"
            % (MAP_NAME,))
        close_log()
        return
    env = dump_env()
    say("[w27] env dump: %s" % json.dumps(env))
    stations = plan_stations()
    cap = {"active": False, "stations": stations, "i": 0, "f": 0,
           "t0": time.time(), "handle": None, "ues": None,
           "map_asserts": assert_rec, "map_ok": True, "name_tag": name_tag,
           "engine_version": engine, "command_line": cmdline, "rhi_mode": rhi_mode,
           "env": env}
    _cap.update(cap)
    cap["ues"] = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    _cap.update(cap)
    _cap["active"] = True
    say("[w27] ablate plan: %s" % " | ".join(
        "%s ops=%s" % (s["slug"], s["ops"]) for s in stations))
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    except Exception as exc:
        say("[w27] keep-alive failed: %r" % (exc,))
        _cap["active"] = False
        say("W27 ABLATE VERDICT: UNVERIFIED keep-alive unavailable")
        say("[w27] W27ABLATE DONE ok=0 map=%s json=none verdict=UNVERIFIED frames=0/0"
            % (MAP_NAME,))
        close_log()
        return
    try:
        handle = unreal.register_slate_post_tick_callback(_tick)
    except Exception as exc:
        say("[w27] register_slate_post_tick_callback failed: %r" % (exc,))
        _cap["active"] = False
        try:
            unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        except Exception:
            pass
        say("W27 ABLATE VERDICT: UNVERIFIED tick callback unavailable")
        say("[w27] W27ABLATE DONE ok=0 map=%s json=none verdict=UNVERIFIED frames=0/0"
            % (MAP_NAME,))
        close_log()
        return
    _cap["handle"] = handle
    say("[w27] ablate tick callback registered; %d stations, %d settle requests %.2fs apart"
        % (len(stations), SETTLE_REQUESTS, SETTLE_SPACING_S))


run()
