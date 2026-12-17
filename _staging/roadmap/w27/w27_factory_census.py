"""w27 factory floor census -- which actor draws the flat grey plane?

Read-only, -nullrhi, one synchronous script.  Loads L_FactoryNight, enumerates
every actor, and writes w27_factory_census.json.

Context: w27_capture.py proved that hiding SM_FactoryFloor (StaticMeshActor_10,
mesh SM_FactoryFloor_v2, the only floor candidate in the w26 probe) leaves the
flat-grey plane in frame: the two ablation frames are pixel-identical on the
floor patch (meanRGB 41.5/42.1/43.9 in both; 99.5% of sampled pixels within
noise).  So the grey plane is something else -- this census asks what.

Sections written to the JSON
  class_counts            every actor class in the map
  sm_actors               every actor with StaticMeshComponent(s): label, name,
                          class, mesh, bounds/spans, numbered materials
                          (get_num_materials/get_material), override_materials,
                          visible/mobility/hidden flags (all reads guarded)
  big_xy                  span_x > 1500 and span_y > 1500 (any z span)
  covers_point            AABB covers (2100,-2100) in XY and spans z in [-100, 200]
  floor_or_ground_named   mesh/label/name contains floor or ground
  concrete002_users       effective material path contains Concrete002
  engine_material_users   effective material starts with /Engine/ or is null
  ray_traces              line_trace_single down from z=2000 to z=-200 at a 3x3
                          grid around (2100,-2100) +/- 400 and a wider ring,
                          recording hit actor/label/class/mesh/material + z
"""
import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(HERE, "w27_factory_census.json")
MAP_NAME = "L_FactoryNight"
ROOT_MAP = "/Game/GrandpaNight/Maps/L_FactoryNight"
TS = time.strftime("%Y%m%d_%H%M%S")

errors = []
lines = []


def say(msg):
    line = str(msg)
    lines.append(line)
    try:
        print("[w27] " + line)
    except Exception:
        pass


def write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, sort_keys=False)
        fh.flush()
    os.replace(tmp, path)


def _plain(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    try:
        return str(v)
    except Exception:
        return repr(v)


def _get(obj, name):
    """Read one editor property; returns (ok, value)."""
    try:
        return True, obj.get_editor_property(name)
    except Exception:
        return False, None


def _vec3(v):
    return {"x": round(float(v.x), 3), "y": round(float(v.y), 3),
            "z": round(float(v.z), 3)}


def _actor_bounds(actor, label):
    try:
        res = actor.get_actor_bounds(False)
    except Exception as exc:
        errors.append("%s get_actor_bounds: %r" % (label, exc))
        return None
    origin = extent = None
    if isinstance(res, (tuple, list)) and len(res) >= 2:
        origin, extent = res[0], res[1]
    else:
        try:
            origin = res.origin
            extent = res.box_extent
        except Exception:
            errors.append("%s bounds shape: %r" % (label, res))
            return None
    try:
        ox, oy, oz = float(origin.x), float(origin.y), float(origin.z)
        ex, ey, ez = float(extent.x), float(extent.y), float(extent.z)
    except Exception as exc:
        errors.append("%s bounds fields: %r" % (label, exc))
        return None
    return {
        "origin": {"x": round(ox, 3), "y": round(oy, 3), "z": round(oz, 3)},
        "extent": {"x": round(ex, 3), "y": round(ey, 3), "z": round(ez, 3)},
        "aabb_min": {"x": round(ox - ex, 3), "y": round(oy - ey, 3),
                     "z": round(oz - ez, 3)},
        "aabb_max": {"x": round(ox + ex, 3), "y": round(oy + ey, 3),
                     "z": round(oz + ez, 3)},
        "span_x": round(2.0 * ex, 3),
        "span_y": round(2.0 * ey, 3),
        "span_z": round(2.0 * ez, 3),
    }


def ray_traces(world):
    import unreal
    out = []
    chan = getattr(unreal.TraceTypeQuery, "TRACE_TYPE_QUERY1", None)
    ddt = getattr(unreal.DrawDebugTrace, "NONE", None)
    if chan is None or ddt is None:
        return {"error": "TraceTypeQuery/DrawDebugTrace not exposed", "traces": out}
    pts = []
    for dx in (-400.0, 0.0, 400.0):
        for dy in (-400.0, 0.0, 400.0):
            pts.append((2100.0 + dx, -2100.0 + dy, "start3x3"))
    for dx, dy in ((-1500.0, 0.0), (1500.0, 0.0), (0.0, -1500.0), (0.0, 1500.0),
                   (2500.0, 2500.0), (-2500.0, -2500.0)):
        pts.append((2100.0 + dx, -2100.0 + dy, "ring"))
    for x, y, tag in pts:
        rec = {"x": x, "y": y, "tag": tag, "hit": False}
        try:
            res = unreal.SystemLibrary.line_trace_single(
                world, unreal.Vector(x, y, 2000.0), unreal.Vector(x, y, -200.0),
                chan, False, [], ddt, False)
        except Exception as exc:
            rec["error"] = repr(exc)
            out.append(rec)
            continue
        hit = None
        if isinstance(res, (tuple, list)):
            for part in res:
                if part is not None and hasattr(part, "get_editor_property"):
                    hit = part
                    break
        elif res is not None and hasattr(res, "get_editor_property"):
            hit = res
        if hit is None:
            rec["raw_result_type"] = type(res).__name__
            out.append(rec)
            continue
        rec["hit"] = True
        try:
            rec["blocking"] = bool(hit.get_editor_property("blocking_hit"))
        except Exception:
            pass
        for fld in ("impact_point", "location"):
            try:
                p = hit.get_editor_property(fld)
                rec["impact"] = _vec3(p)
                break
            except Exception:
                try:
                    p = getattr(hit, fld)
                    rec["impact"] = _vec3(p)
                    break
                except Exception:
                    continue
        try:
            rec["distance"] = round(float(hit.get_editor_property("distance")), 2)
        except Exception:
            try:
                rec["distance"] = round(float(hit.distance), 2)
            except Exception:
                pass
        a = None
        try:
            a = hit.get_editor_property("hit_actor")
        except Exception:
            try:
                a = hit.hit_actor
            except Exception:
                a = None
        if a is not None:
            try:
                rec["hit_actor_label"] = str(a.get_actor_label())
                rec["hit_actor_name"] = str(a.get_name())
                rec["hit_actor_class"] = str(a.get_class().get_name())
            except Exception as exc:
                rec["hit_actor_error"] = repr(exc)
        else:
            rec["hit_actor"] = None
        hc = None
        try:
            hc = hit.get_editor_property("hit_component")
        except Exception:
            try:
                hc = hit.hit_component
            except Exception:
                hc = None
        if hc is not None:
            try:
                rec["hit_component_name"] = str(hc.get_name())
                rec["hit_component_class"] = str(hc.get_class().get_name())
                m = hc.get_editor_property("static_mesh")
                rec["hit_mesh"] = str(m.get_path_name()) if m is not None else None
            except Exception as exc:
                rec["hit_component_error"] = repr(exc)
        out.append(rec)
    return {"channel": str(chan), "draw_debug": str(ddt), "traces": out}


def main():
    import unreal
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    say("CENSUS begin map=%s ts=%s pid=%d" % (MAP_NAME, TS, os.getpid()))
    loaded = unreal.EditorLoadingAndSavingUtils.load_map(ROOT_MAP)
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    world = ues.get_editor_world()
    a1 = unreal.GameplayStatics.get_current_level_name(world)
    a2 = world.get_name()
    a2b = world.get_path_name()
    a3 = loaded.get_path_name() if loaded is not None else None
    ident = {"1_get_current_level_name": str(a1), "2_editor_world_name": str(a2),
             "2b_editor_world_path": str(a2b), "3_load_map_return_path": str(a3)}
    ident["all_ok"] = bool(a1 == MAP_NAME and a2 == MAP_NAME
                           and str(a2b).endswith("." + MAP_NAME)
                           and str(a3).endswith("." + MAP_NAME))
    say("MAP identity all_ok=%s" % ident["all_ok"])

    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = list(eas.get_all_level_actors())
    class_counts = {}
    sm_actors = []
    for actor in actors:
        label = None
        try:
            label = str(actor.get_actor_label())
        except Exception:
            label = "<nolabel>"
        cname = None
        cpath = None
        try:
            cls = actor.get_class()
            cname = str(cls.get_name())
            cpath = str(cls.get_path_name())
        except Exception as exc:
            errors.append("%s get_class: %r" % (label, exc))
        class_counts[cname or "?"] = class_counts.get(cname or "?", 0) + 1

        comps = []
        try:
            cs = actor.get_components_by_class(unreal.StaticMeshComponent)
            if cs:
                comps = [c for c in cs if c is not None]
        except Exception as exc:
            errors.append("%s get_components_by_class(SMC): %r" % (label, exc))
        if not comps:
            ok, c = _get(actor, "static_mesh_component")
            if ok and c is not None:
                comps = [c]
        if not comps:
            continue

        rec = {"label": label, "name": None, "class": cname, "class_path": cpath,
               "location": None, "rotation": None, "scale": None,
               "bounds": None, "components": []}
        try:
            rec["name"] = str(actor.get_name())
        except Exception:
            pass
        try:
            rec["location"] = _vec3(actor.get_actor_location())
        except Exception:
            pass
        try:
            rec["rotation"] = {"roll": round(float(actor.get_actor_rotation().roll), 3),
                               "pitch": round(float(actor.get_actor_rotation().pitch), 3),
                               "yaw": round(float(actor.get_actor_rotation().yaw), 3)}
        except Exception:
            pass
        try:
            rec["scale"] = _vec3(actor.get_actor_scale3d())
        except Exception:
            pass
        rec["bounds"] = _actor_bounds(actor, label)
        try:
            rec["temporarily_hidden_in_editor"] = bool(
                actor.is_temporarily_hidden_in_editor(False))
        except Exception:
            pass
        for ci, comp in enumerate(comps):
            crec = {"index": ci, "component_name": None, "component_class": None,
                    "mesh": None, "materials": [], "override_materials": []}
            try:
                crec["component_name"] = str(comp.get_name())
                crec["component_class"] = str(comp.get_class().get_name())
            except Exception:
                pass
            ok, m = _get(comp, "static_mesh")
            if ok and m is not None:
                try:
                    crec["mesh"] = str(m.get_path_name())
                except Exception as exc:
                    errors.append("%s mesh path: %r" % (label, exc))
            ok, mob = _get(comp, "mobility")
            if ok:
                crec["mobility"] = _plain(mob)
            ok, vis = _get(comp, "visible")
            if ok:
                crec["visible"] = bool(vis)
            ok, hid = _get(comp, "hidden_in_game")
            if ok:
                crec["hidden_in_game"] = bool(hid)
            try:
                n = int(comp.get_num_materials())
            except Exception as exc:
                n = 0
                errors.append("%s get_num_materials: %r" % (label, exc))
            for i in range(n):
                mp = None
                try:
                    mm = comp.get_material(i)
                    if mm is not None:
                        mp = str(mm.get_path_name())
                except Exception as exc:
                    errors.append("%s get_material(%d): %r" % (label, i, exc))
                crec["materials"].append({"slot": i, "path": mp})
            ok, ov = _get(comp, "override_materials")
            if ok and ov is not None:
                for i, m in enumerate(ov):
                    mp = None
                    if m is not None:
                        try:
                            mp = str(m.get_path_name())
                        except Exception:
                            pass
                    crec["override_materials"].append({"slot": i, "path": mp,
                                                       "is_null": m is None})
            rec["components"].append(crec)
        sm_actors.append(rec)

    big_xy = []
    covers_point = []
    fg_named = []
    concrete_users = []
    engine_users = []
    for rec in sm_actors:
        b = rec.get("bounds")
        meshes = [c.get("mesh") for c in rec["components"]]
        mats = []
        for c in rec["components"]:
            for m in c["materials"]:
                mats.append(m.get("path"))
            for m in c["override_materials"]:
                if not m.get("is_null"):
                    mats.append(m.get("path"))
        rec["_meshes"] = meshes
        rec["_mats"] = mats
        if b is not None:
            if b["span_x"] > 1500.0 and b["span_y"] > 1500.0:
                big_xy.append(rec["label"])
            mn, mx = b["aabb_min"], b["aabb_max"]
            if (mn["x"] <= 2100.0 <= mx["x"] and mn["y"] <= -2100.0 <= mx["y"]
                    and mn["z"] <= 200.0 and mx["z"] >= -100.0):
                covers_point.append(rec["label"])
        blob = " ".join([str(x) for x in meshes + [rec.get("label"), rec.get("name")]]).lower()
        if "floor" in blob or "ground" in blob:
            fg_named.append(rec["label"])
        for mp in mats:
            if mp and "Concrete002" in mp and rec["label"] not in concrete_users:
                concrete_users.append(rec["label"])
            if (mp is None) or mp.startswith("/Engine/"):
                if rec["label"] not in engine_users:
                    engine_users.append(rec["label"])

    say("CENSUS actors=%d classes=%s sm_actors=%d" % (len(actors), json.dumps(class_counts, sort_keys=True), len(sm_actors)))
    say("CENSUS big_xy=%d [%s]" % (len(big_xy), ",".join(big_xy)))
    say("CENSUS covers_point=%d [%s]" % (len(covers_point), ",".join(covers_point)))
    say("CENSUS floor_or_ground_named=%d [%s]" % (len(fg_named), ",".join(fg_named)))
    say("CENSUS concrete002_users=%d [%s]" % (len(concrete_users), ",".join(concrete_users)))
    say("CENSUS engine_material_users=%d [%s]" % (len(engine_users), ",".join(engine_users)))

    for rec in sm_actors:
        if rec["label"] in big_xy or rec["label"] in covers_point or rec["label"] in fg_named:
            b = rec["bounds"] or {}
            say("CENSUS_ACTOR label=%s name=%s class=%s mesh=%s span=(%.0f,%.0f,%.0f) aabb_z=(%.1f..%.1f) loc=%s rot=%s mats=%s"
                % (rec["label"], rec["name"], rec["class"],
                   ",".join(str(x) for x in rec["_meshes"]),
                   b.get("span_x", 0), b.get("span_y", 0), b.get("span_z", 0),
                   (b.get("aabb_min") or {}).get("z", 0), (b.get("aabb_max") or {}).get("z", 0),
                   json.dumps(rec.get("location")), json.dumps(rec.get("rotation")),
                   ",".join(str(x) for x in rec["_mats"])))

    rays = ray_traces(world)
    for t in rays.get("traces", []):
        say("CENSUS_RAY (%s) x=%.0f y=%.0f hit=%s actor=%s impact_z=%s"
            % (t.get("tag"), t.get("x", 0), t.get("y", 0), t.get("hit"),
               t.get("hit_actor_label"),
               (t.get("impact") or {}).get("z")))

    # drop private helper keys from the JSON copy
    sm_out = []
    for rec in sm_actors:
        r2 = dict(rec)
        r2.pop("_meshes", None)
        r2.pop("_mats", None)
        sm_out.append(r2)

    verdict_ok = bool(ident["all_ok"] and not errors)
    out = {
        "ts": TS, "started_utc": started,
        "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "editor_pid": os.getpid(), "map": MAP_NAME, "map_identity": ident,
        "actors_total": len(actors), "class_counts": class_counts,
        "sm_actors_count": len(sm_actors), "sm_actors": sm_out,
        "big_xy": big_xy, "covers_point": covers_point,
        "floor_or_ground_named": fg_named, "concrete002_users": concrete_users,
        "engine_material_users": engine_users,
        "ray_traces": rays, "errors": errors,
        "verdict": "PASS" if verdict_ok else "FAIL", "ok": 1 if verdict_ok else 0,
    }
    write_json(OUT_JSON, out)
    say("CENSUS VERDICT: %s ok=%d errors=%d json=%s"
        % (out["verdict"], out["ok"], len(errors), OUT_JSON))
    say("W27CENSUS DONE ok=%d json=%s verdict=%s errors=%d"
        % (out["ok"], OUT_JSON, out["verdict"], len(errors)))


main()
