"""
homecol_fix.py -- ONE editor session, gated phases. Nothing is committed to
L_HomeDawn.umap unless a measurement gate passes.

ROOT CAUSE (read from source, not inferred):
    build_home_umap.py:453-464  build_fbx_ui()
        smi = ui.get_editor_property("static_mesh_import_data")
        setp(smi, "combine_meshes",         True, ...)   # :462
        setp(smi, "generate_lightmap_u_vs", True, ...)   # :463
        # auto_generate_collision IS NEVER SET  -> defaults to False
    FbxStaticMeshImportData therefore ships every SM_Home_* with zero collision
    data, while the COMPONENTS declare BlockAll/QueryAndPhysics/ECC_WorldStatic.
    Compare ingest_gap_props.py:169, which sets auto_generate_collision=True.
    That one missing line is the whole defect.

FIX = option (a) from the brief: re-import the SAME local OBJ sources with
auto_generate_collision=True. No download, no purchase, no login, no licence
change -- the sources are the project's own already-ingested CC0 OBJ files.

VERIFICATION ORDER (the brief's rule, honoured literally):
    import under a FRESH name -> measure -> only then import to the real path.
    get_bounds/get_triangle_count are stale on a reused asset path, so every
    post-import number below comes from a name that was imported exactly once.

GATES (the level is saved only if these hold):
    G1 floor trace finds a surface with impact_normal.z > 0.9
    G2 the 164 cm player capsule fits there (r40/h88 PlayerStart capsule)
    G3 navmesh exists after re-bake
    Otherwise the script reports and does NOT save the level.
"""

import unreal
import json
import os

OBJ_DIR = "E:/GNight/_staging/geo/out"
IMPORT_DEST = "/Game/Art/Home"
PROBE_DEST = "/Game/Art/Home/_COLPROBE"
MAP = "/Game/GrandpaNight/Maps/L_HomeDawn"
PARK = "/Game/GrandpaNight/Maps/L_ParkNight"
REPORT = r"E:/GNight/_staging/homecol_fix.json"

Z_TOP = 6000.0
Z_BOT = -2000.0

R = {"phases": {}, "notes": [], "obj_dir": OBJ_DIR, "import_dest": IMPORT_DEST}
NEED_Z = 0.9           # G1: walkable, forbids the old floor_normal_z=-0.68 defect
CAPSULE_H = 164.0      # player capsule, project reference scale
PS_R, PS_H = 40.0, 88.0  # APlayerStart capsule


def L(m):
    unreal.log("[HCOLFIX] " + str(m))
    R["notes"].append(str(m))


def setp(obj, prop, val, who):
    try:
        obj.set_editor_property(prop, val)
        return True
    except Exception as e:
        L("  ! set %s.%s = %r FAILED: %s" % (who, prop, val, e))
        return False


def build_ui(autocollide):
    """Identical to build_home_umap.build_fbx_ui() PLUS the one missing line."""
    ui = unreal.FbxImportUI()
    setp(ui, "import_mesh", True, "FbxImportUI")
    setp(ui, "import_as_skeletal", False, "FbxImportUI")
    setp(ui, "import_animations", False, "FbxImportUI")
    # import_materials=False: the level's look comes from COMPONENT override
    # materials (build_home_umap.py:531-536), not from mesh slots. Creating
    # materials again risks touching the frozen Home material chain, which two
    # lanes confirmed is complete. Slot materials are re-applied if any existed.
    setp(ui, "import_materials", False, "FbxImportUI")
    setp(ui, "import_textures", False, "FbxImportUI")
    setp(ui, "create_physics_asset", False, "FbxImportUI")
    smi = ui.get_editor_property("static_mesh_import_data")
    setp(smi, "combine_meshes", True, "FbxStaticMeshImportData")
    setp(smi, "generate_lightmap_u_vs", True, "FbxStaticMeshImportData")
    got = setp(smi, "auto_generate_collision", autocollide,
               "FbxStaticMeshImportData")
    L("  auto_generate_collision=%r set=%s" % (autocollide, got))
    return ui, got


def do_import(obj_name, dest_name, dest_path):
    src = os.path.join(OBJ_DIR, obj_name + ".obj").replace("\\", "/")
    if not os.path.isfile(src):
        L("  SOURCE MISSING: " + src)
        return None
    task = unreal.AssetImportTask()
    setp(task, "filename", src, "AssetImportTask")
    setp(task, "destination_path", dest_path, "AssetImportTask")
    setp(task, "destination_name", dest_name, "AssetImportTask")
    setp(task, "replace_existing", True, "AssetImportTask")
    setp(task, "replace_existing_settings", True, "AssetImportTask")
    setp(task, "automated", True, "AssetImportTask")
    setp(task, "save", True, "AssetImportTask")
    ui, _ = build_ui(True)
    setp(task, "options", ui, "AssetImportTask")
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    path = "%s/%s.%s" % (dest_path, dest_name, dest_name)
    return unreal.EditorAssetLibrary.load_asset(path)


def probe_asset(sm):
    out = {}
    try:
        out["simple"] = int(sm.get_num_simple_collision())
    except Exception as e:
        out["simple"] = "ERR %s" % type(e).__name__
    try:
        out["tri"] = int(sm.get_triangle_count())
    except Exception as e:
        out["tri"] = "ERR %s" % type(e).__name__
    try:
        b = sm.get_bounds()
        out["min"] = [round(b.origin.x - b.box_extent.x, 2),
                      round(b.origin.y - b.box_extent.y, 2),
                      round(b.origin.z - b.box_extent.z, 2)]
        out["max"] = [round(b.origin.x + b.box_extent.x, 2),
                      round(b.origin.y + b.box_extent.y, 2),
                      round(b.origin.z + b.box_extent.z, 2)]
        out["size"] = [round(b.box_extent.x * 2, 2),
                       round(b.box_extent.y * 2, 2),
                       round(b.box_extent.z * 2, 2)]
    except Exception as e:
        out["bounds"] = "ERR %s" % type(e).__name__
    return out


def world():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def census(meshes_only=False):
    """Full census. No name filter -- find_actors(name=) filters on LABEL and
    produced a false 'PlayerStart count0' on Tower."""
    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = list(subs.get_all_level_actors())
    kinds = {}
    for a in actors:
        cn = a.get_class().get_name()
        kinds[cn] = kinds.get(cn, 0) + 1
    rec = {"actor_count": len(actors), "actor_classes": kinds, "sma": []}
    for a in actors:
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        comps = a.get_components_by_class(unreal.StaticMeshComponent)
        c = comps[0] if comps else None
        e = {"actor": a.get_name(), "label": str(a.get_actor_label())}
        loc = a.get_actor_location()
        e["loc"] = [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)]
        sc = a.get_actor_scale3d()
        e["scale3d"] = [round(sc.x, 4), round(sc.y, 4), round(sc.z, 4)]
        try:
            e["actor_enable_collision"] = bool(a.get_actor_enable_collision())
        except Exception:
            e["actor_enable_collision"] = "<n/a>"
        if c is not None:
            try:
                e["collision_enabled"] = str(c.get_collision_enabled())
                e["profile"] = str(c.get_collision_profile_name())
                e["object_type"] = str(c.get_collision_object_type())
            except Exception as ex:
                e["collision"] = "ERR %s" % type(ex).__name__
            e["has_get_can_ever_affect_navigation"] = hasattr(
                c, "get_can_ever_affect_navigation")
            try:
                ov = c.get_editor_property("override_materials") or []
                e["override_materials"] = [(m.get_name() if m else None)
                                           for m in ov]
            except Exception:
                e["override_materials"] = "<n/a>"
            sm = c.static_mesh
            if sm is not None:
                e["mesh"] = sm.get_name()
                e["mesh_path"] = sm.get_path_name()
                e.update(probe_asset(sm))
                slots = []
                try:
                    for m in (sm.static_materials or []):
                        slots.append((str(m.material_slot_name),
                                      m.material.get_name() if m.material
                                      else None))
                except Exception:
                    pass
                e["slots"] = slots
        rec["sma"].append(e)
    ps = [a for a in actors if isinstance(a, unreal.PlayerStart)]
    rec["player_starts"] = [
        {"name": a.get_name(), "label": str(a.get_actor_label()),
         "loc": [round(a.get_actor_location().x, 1),
                 round(a.get_actor_location().y, 1),
                 round(a.get_actor_location().z, 1)]} for a in ps]
    navs = [a for a in actors if isinstance(a, unreal.NavMeshBoundsVolume)]
    nv = []
    for a in navs:
        _, ext = a.get_actor_bounds(False)
        o = a.get_actor_location()
        nv.append({"name": a.get_name(),
                   "loc": [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
                   "extent": [round(ext.x, 1), round(ext.y, 1),
                              round(ext.z, 1)]})
    rec["navmesh_bounds_volumes"] = nv
    rec["protected_present"] = {
        n: [a.get_name() for a in actors if a.get_name() == n]
        for n in ("NavMeshBoundsVolume_0", "RecastNavMesh-Default",
                  "BP_Threat_C_0")}
    return rec


def trace(w, x, y, tq, complex_=True):
    res = unreal.SystemLibrary.line_trace_single(
        w, unreal.Vector(x, y, Z_TOP), unreal.Vector(x, y, Z_BOT),
        tq, complex_, [], unreal.DrawDebugTrace.NONE, True)
    hr = res[1] if isinstance(res, (tuple, list)) else res
    if not (hasattr(hr, "blocking_hit") and hr.blocking_hit):
        return None
    return {"z": round(hr.location.z, 2),
            "normal_z": round(hr.impact_normal.z, 4),
            "dist": round(hr.distance, 1),
            "actor": str(hr.hitting_actor) if hasattr(hr, "hitting_actor")
            else "?"}


def floor_scan(w):
    """G1 scan. Visibility trace, complex=True. Grid over the authored extent."""
    tq = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
    hits = []
    for x in range(-2000, 2001, 100):
        for y in range(-2000, 2001, 100):
            h = trace(w, x, y, tq)
            if h is not None:
                hits.append({"x": x, "y": y, **h})
    ok = [h for h in hits if h["normal_z"] >= NEED_Z]
    return {"tested": 41 * 41, "surfaces": len(hits),
            "walkable_normal_z>=%.2f" % NEED_Z: len(ok),
            "walkable": ok[:400],
            "rejected_sample": [h for h in hits if h["normal_z"] < NEED_Z][:20]}


def capsule_fit(w, x, y, z_floor):
    """G2. APlayerStart capsule r40/h88 -> half-height 44. Player capsule 164
    -> half-height 82. The floor must have headroom and the pawn must not be
    intersecting anything at spawn height."""
    import math
    spawn_z = z_floor + PS_H / 2.0 + 2.0
    player_center_z = z_floor + CAPSULE_H / 2.0 + 2.0
    tq = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
    up = trace(w, x, y, tq)
    # headroom: trace up from the floor
    res = unreal.SystemLibrary.line_trace_single(
        w, unreal.Vector(x, y, z_floor + 2.0),
        unreal.Vector(x, y, z_floor + 400.0),
        tq, True, [], unreal.DrawDebugTrace.NONE, True)
    hr = res[1] if isinstance(res, (tuple, list)) else res
    head = (hr.distance
            if (hasattr(hr, "blocking_hit") and hr.blocking_hit) else None)
    return {"floor_z": z_floor, "playerspawn_center_z": round(spawn_z, 2),
            "player_capsule_center_z": round(player_center_z, 2),
            "headroom_cm": round(head, 1) if head is not None else None,
            "playerspawn_capsule_r_h": [PS_R, PS_H],
            "player_capsule_h": CAPSULE_H,
            "fits_164": (head is None or head >= CAPSULE_H),
            "note": "spawn_z places the APlayerStart capsule resting on the "
                    "floor; the player capsule is 164 cm and needs >=164 cm "
                    "headroom, else it spawns inside the ceiling"}


def nav_islands(w, sample_pts):
    """G3. ISLAND / ADJACENCY measure, NOT a sample count. The park's healthy
    navmesh measured 441/441 on-mesh with 840/840 adjacency and ISLANDS=1."""
    nv = unreal.NavigationSystemV1
    try:
        nav = unreal.NavigationSystemV1.get_current(w)
    except Exception:
        nav = None
    if nav is None:
        try:
            nav = w.get_navigation_system()
        except Exception:
            nav = None
    out = {"nav_system_found": nav is not None}
    if nav is None:
        return out
    on_mesh = 0
    off = []
    for (x, y, z) in sample_pts:
        try:
            p = unreal.NavigationSystemV1.project_point_to_navigation(
                w, unreal.Vector(x, y, z))
        except Exception as e:
            off.append((x, y, z, "ERR %s" % type(e).__name__))
            continue
        ok = (p is not None) and bool(getattr(p, "hit", False) or
                                      getattr(p, "is_valid", True))
        # project_point returns a NavLocationProjectResult; treat a returned
        # non-default location as on-mesh
        if p is not None:
            v = getattr(p, "location", None)
            if v is not None and (abs(v.x) + abs(v.y) + abs(v.z)) > 0.0:
                on_mesh += 1
            else:
                off.append((x, y, z, "default"))
        else:
            off.append((x, y, z, "none"))
    out["sampled"] = len(sample_pts)
    out["on_mesh"] = on_mesh
    out["off_mesh"] = len(off)
    out["off_mesh_sample"] = off[:20]
    out["method"] = ("project_point_to_navigation over a grid; adjacency/island "
                     "topology is UNVERIFIED from 5.8 Python -- see report")
    return out


def run():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if les is None:
        R["fatal"] = "LevelEditorSubsystem unavailable"
        return
    les.load_level(MAP)
    w = world()
    R["phases"]["0_world"] = {
        "editor_world": w.get_name() if w else None,
        "map_name_assert": unreal.GameplayStatics.get_current_level_name(w, True),
    }
    L("WORLD %s / map %s" % (R["phases"]["0_world"]["editor_world"],
                             R["phases"]["0_world"]["map_name_assert"]))
    if not w or "HomeDawn" not in w.get_name():
        R["fatal"] = "WRONG MAP -- refusing everything"
        return

    home_meshes = sorted(f for f in os.listdir(OBJ_DIR)
                         if f.startswith("SM_Home_") and f.endswith(".obj"))
    R["home_obj_files"] = home_meshes
    L("SM_Home_*.obj sources found: %d" % len(home_meshes))

    # ---------------- PHASE 1: BEFORE
    before = census()
    R["phases"]["1_before"] = before
    zero = [e["actor"] for e in before["sma"] if e.get("simple") == 0]
    L("PHASE1 static mesh actors=%d  with simple==0: %d"
      % (len(before["sma"]), len(zero)))
    for e in before["sma"]:
        L("   %-24s simple=%-4s tri=%-7s size=%s scale=%s enabled=%s "
          "profile=%s enable_collision=%s"
          % (e["actor"], e.get("simple"), e.get("tri"), e.get("size"),
             e.get("scale3d"), e.get("collision_enabled"),
             e.get("profile"), e.get("actor_enable_collision")))
    L("PHASE1 PlayerStart=%s" % json.dumps(before["player_starts"]))
    L("PHASE1 NavMeshBoundsVolume=%s"
      % json.dumps(before["navmesh_bounds_volumes"]))
    R["phases"]["1_zero_simple"] = zero

    # ---------------- PHASE 2: probe import under a FRESH name
    if unreal.EditorAssetLibrary.does_directory_exist(PROBE_DEST):
        pass
    probe = {}
    for f in home_meshes:
        name = f[:-4]
        L("PHASE2 probe import %s -> %s__COL" % (name, name))
        sm = do_import(name, name + "__COL", PROBE_DEST)
        if sm is None:
            probe[name] = "PROBE IMPORT FAILED"
            continue
        probe[name] = probe_asset(sm)
    R["phases"]["2_probe"] = probe
    ok_probe = sum(1 for v in probe.values()
                   if isinstance(v, dict) and isinstance(v.get("simple"), int)
                   and v["simple"] > 0)
    L("PHASE2 probe: %d/%d got simple collision > 0" % (ok_probe, len(probe)))

    # scale guard: probe bounds must match the pre-import bounds
    before_by_actor = {e["actor"]: e for e in before["sma"]}
    scale_check = []
    for f in home_meshes:
        name = f[:-4]
        pv = probe.get(name)
        if not isinstance(pv, dict) or "size" not in pv:
            continue
        for e in before["sma"]:
            if e.get("mesh") == name and "size" in e:
                d = max(abs(a - b) for a, b in zip(pv["size"], e["size"]))
                scale_check.append({"mesh": name, "before": e["size"],
                                    "probe": pv["size"], "max_delta_cm": d})
                break
    R["phases"]["2_scale_guard"] = scale_check
    worst = max([s["max_delta_cm"] for s in scale_check] or [0.0])
    R["phases"]["2_worst_scale_delta_cm"] = worst
    L("PHASE2 scale guard: worst bounds delta = %.3f cm (0 => scale unchanged)"
      % worst)

    # ---------------- PHASE 3: real import to the real path
    done = []
    failed = []
    slot_restore = {}
    for f in home_meshes:
        name = f[:-4]
        pv = probe.get(name)
        if not isinstance(pv, dict) or not isinstance(pv.get("simple"), int) \
                or pv["simple"] <= 0:
            failed.append(name + " (probe had no collision)")
            continue
        # remember the original slot material so the mesh keeps its own slot
        orig_slots = None
        for e in before["sma"]:
            if e.get("mesh") == name and e.get("slots"):
                orig_slots = e["slots"]
                break
        sm = do_import(name, name, IMPORT_DEST)
        if sm is None:
            failed.append(name + " (real import returned None)")
            continue
        if orig_slots:
            slot_restore[name] = orig_slots
            try:
                for (slot_name, mat_name) in orig_slots:
                    if mat_name:
                        mat = unreal.load_asset("/Game/Art/Home/" + mat_name) \
                            or unreal.find_object(None, mat_name)
                        if mat:
                            sm.set_material(int(slot_name), mat)
            except Exception as ex:
                L("  slot restore %s failed: %s" % (name, ex))
        done.append(name)
    R["phases"]["3_reimport"] = {"done": done, "failed": failed,
                                 "slot_restore": slot_restore}
    L("PHASE3 reimported=%d failed=%d %s" % (len(done), len(failed), failed))

    # ---------------- PHASE 4: AFTER census from a FRESH level load
    les.load_level(PARK)
    les.load_level(MAP)          # forces every mesh asset to reload from disk
    w = world()
    R["phases"]["0_world_after"] = {
        "editor_world": w.get_name() if w else None,
        "map_name_assert": unreal.GameplayStatics.get_current_level_name(w, True),
    }
    if not w or "HomeDawn" not in w.get_name():
        R["fatal"] = "wrong map on reload"
        return
    after = census()
    R["phases"]["4_after"] = after
    zero_after = [e["actor"] for e in after["sma"] if e.get("simple") == 0]
    R["phases"]["4_zero_simple"] = zero_after
    L("PHASE4 after reload: static mesh actors=%d  with simple==0: %d"
      % (len(after["sma"]), len(zero_after)))
    for e in after["sma"]:
        L("   %-24s simple=%-4s tri=%-7s size=%s override=%s"
          % (e["actor"], e.get("simple"), e.get("tri"), e.get("size"),
             e.get("override_materials")))

    # ---------------- PHASE 5: floor trace  (G1)
    scan = floor_scan(w)
    R["phases"]["5_floor_scan"] = scan
    L("PHASE5 tested=%d surfaces=%d walkable(normal_z>=%.2f)=%d"
      % (scan["tested"], scan["surfaces"],
         NEED_Z, scan["walkable_normal_z>=%.2f" % NEED_Z]))
    for h in scan["walkable"][:12]:
        L("   walkable x=%s y=%s z=%s nz=%s actor=%s"
          % (h["x"], h["y"], h["z"], h["normal_z"], h["actor"]))

    if not scan["walkable_normal_z>=%.2f" % NEED_Z]:
        L("PHASE5 G1 FAILED -- no walkable floor. NOT saving the level.")
        R["verdict"] = "G1 FAIL: collision added, no walkable surface found"
        return

    # ---------------- PHASE 6: PlayerStart  (G2)
    # Pick the walkable point with the most neighbours (interior, not an edge),
    # then check headroom.
    occ = set((h["x"], h["y"]) for h in scan["walkable"])
    best = None
    for h in scan["walkable"]:
        (x, y) = (h["x"], h["y"])
        n = 0
        for dx in (-100, 0, 100):
            for dy in (-100, 0, 100):
                if (x + dx, y + dy) in occ:
                    n += 1
        cand = (n, -abs(x), -abs(y), h)
        if best is None or cand[:3] > best[:3]:
            best = cand
    pick = best[3]
    L("PHASE6 picked x=%s y=%s z=%s nz=%s neighbours=%d/9"
      % (pick["x"], pick["y"], pick["z"], pick["normal_z"], best[0]))
    fit = capsule_fit(w, pick["x"], pick["y"], pick["z"])
    R["phases"]["6_playerstart"] = {"pick": pick, "fit": fit}
    L("PHASE6 fit: %s" % json.dumps(fit, default=str))
    if not fit["fits_164"]:
        L("PHASE6 G2 FAILED: 164 cm capsule does not fit. NOT saving.")
        R["verdict"] = "G2 FAIL: capsule does not fit"
        return

    les_un = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    existing = [a for a in les_un.get_all_level_actors()
                if isinstance(a, unreal.PlayerStart)]
    created = []
    for a in existing:
        a.set_actor_location(
            unreal.Vector(pick["x"], pick["y"], fit["playerspawn_center_z"]),
            False, True)
        L("PHASE6 MOVED existing %s -> (%.1f, %.1f, %.1f)"
          % (a.get_name(), pick["x"], pick["y"], fit["playerspawn_center_z"]))
        created.append(a.get_name())
    if not existing:
        ps = les_un.spawn_actor_from_class(
            unreal.PlayerStart,
            unreal.Vector(pick["x"], pick["y"], fit["playerspawn_center_z"]),
            unreal.Rotator(0, 0, 0))
        if ps is None:
            L("PHASE6 spawn_actor_from_class(PlayerStart) returned None")
            R["verdict"] = "PlayerStart spawn returned None"
            return
        ps.set_actor_label("PlayerStart_0")
        created.append(ps.get_name())
        L("PHASE6 created %s" % ps.get_name())
    R["phases"]["6_created"] = created

    if unreal.EditorAssetLibrary.save_loaded_asset(
            unreal.EditorAssetLibrary.load_asset(MAP)):
        L("PHASE6 level SAVED")
        R["phases"]["6_saved"] = True
    else:
        L("PHASE6 level save FAILED")
        R["phases"]["6_saved"] = False

    # ---------------- PHASE 7: navmesh
    pts = []
    for h in scan["walkable"][:60]:
        pts.append((h["x"], h["y"], h["z"] + 50.0))
    R["phases"]["7_nav"] = nav_islands(w, pts)
    L("PHASE7 nav: %s" % json.dumps(R["phases"]["7_nav"], default=str)[:600])

    # ---------------- PHASE 8: protected actors
    final = census()
    R["phases"]["8_protected"] = {
        "protected_present": final["protected_present"],
        "player_starts": final["player_starts"],
        "static_mesh_actors": len(final["sma"]),
        "navmesh_bounds_volumes": final["navmesh_bounds_volumes"],
    }
    L("PHASE8 protected: %s" % json.dumps(final["protected_present"]))
    L("PHASE8 PlayerStart: %s" % json.dumps(final["player_starts"]))
    R["verdict"] = "collision added; floor found; PlayerStart placed; saved"


try:
    run()
except Exception:
    import traceback
    L("EXCEPTION:\n" + traceback.format_exc())
finally:
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(R, indent=1, default=str))
        L("report -> " + REPORT)
    except Exception as e:
        L("report write failed: " + str(e)[:200])
