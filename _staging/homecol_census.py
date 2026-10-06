"""
homecol_census.py - STAGE 1: per-mesh collision census for L_HomeDawn.

WHY: runT_home.log:2667 probed L_HomeDawn and returned
    tested=1681 histogram={"no-floor": 1681} accepted=0 surfaces=0
across +/-40 m. A follow-up swept all 6 trace channels and all 6 object
channels at the pawn's real location (-94,-10,80) and got ZERO hits, yet
17 of 19 meshes DECLARE BlockAll / QueryAndPhysics / ECC_WorldStatic.
The components are configured; the STATIC MESHES carry no collision data.

MEASURED ROOT CAUSE (read from source this session):
    build_home_umap.py:453-464 build_fbx_ui() creates an unreal.FbxImportUI,
    sets import_mesh / import_as_skeletal / import_animations /
    import_materials / import_textures / create_physics_asset, then fetches
    static_mesh_import_data and sets EXACTLY TWO properties:
        combine_meshes            = True   (:462)
        generate_lightmap_u_vs    = True   (:463)
    auto_generate_collision is NEVER set, and FbxStaticMeshImportData
    defaults it to False. Compare ingest_gap_props.py:169, which DOES
    set auto_generate_collision=True -- that is the exact delta between the
    props that have collision and Home, which does not.

WHAT THIS SCRIPT DOES: measures, does not fix. It records for every
StaticMeshActor:
  * mesh asset name
  * get_num_simple_collision()   <- simple/primitive count (authoritative)
  * the complex-cookie state actually reachable from 5.8 Python
  * component collision_enabled / profile / object type / the full set of
    block+overlap channels
  * mesh bounds (origin + box_extent)  [NOT a scale check -- see note below]
  * component scale3d, so the reader can judge scale WITH the bounds

DOES NOT CALL get_can_ever_affect_navigation: it does not exist in 5.8
Python and aborted the prior lane's block (levelL_home_diag.py:90-91
called it). It is probed with hasattr() and reported, not called blindly.

SCALE NOTE: the project's own rule (AGENTS.md 2.2) is that mesh bounds do
not check scale. Bounds are recorded here only to characterise shape and
to size collision primitives; the authoritative scale evidence is
component scale3d plus a direct trace against the component.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/homecol_census.json"
MAP = "/Game/GrandpaNight/Maps/L_HomeDawn"

R = {"notes": [], "package": MAP}
TRACE_CHANNELS = [
    ("Visibility", "Camera", "WorldStatic"),
    ("Camera", "Camera", "WorldStatic"),
]


def L(m):
    unreal.log("[HCOL] " + str(m))
    R["notes"].append(str(m))


def has(obj, prop):
    return hasattr(obj, prop)


def getp(obj, prop, default="<n/a>"):
    try:
        return obj.get_editor_property(prop)
    except Exception as e:
        return "%s ERR %s" % (default, type(e).__name__)


def mesh_collision_census(sm):
    """What the MESH asset itself carries. This is the thing that is missing."""
    rec = {}
    rec["get_num_simple_collision"] = "<n/a>"
    try:
        rec["get_num_simple_collision"] = int(sm.get_num_simple_collision())
    except Exception as e:
        rec["get_num_simple_collision"] = "ERR %s" % type(e).__name__

    # body setup / agg geom reachability
    rec["has_get_body_setup"] = has(sm, "get_body_setup")
    rec["has_allow_cpu_access"] = has(sm, "allow_cpu_access")
    rec["collision_complexity_prop"] = str(
        getp(sm, "collision_complexity", "<absent>"))
    # the complex (per-triangle) flag lives on the BodySetup
    try:
        bs = sm.get_body_setup()
        if bs is None:
            rec["body_setup"] = None
        else:
            rec["body_setup"] = {
                "has_agg_geom": has(bs, "agg_geom"),
                "collision_trace_flag": str(
                    getp(bs, "collision_trace_flag", "<absent>")),
                "generate_mirrored_collision": str(
                    getp(bs, "generate_mirrored_collision", "<absent>")),
            }
    except Exception as e:
        rec["body_setup"] = "ERR %s" % type(e).__name__

    tri = "<n/a>"
    try:
        tri = int(sm.get_triangle_count())
    except Exception as e:
        tri = "ERR %s" % type(e).__name__
    rec["get_triangle_count"] = tri

    nb = "<n/a>"
    try:
        nb = int(sm.get_num_vertices(0))
    except Exception:
        pass
    rec["get_num_vertices"] = nb

    try:
        b = sm.get_bounds()
        rec["bounds_origin"] = [round(b.origin.x, 2), round(b.origin.y, 2),
                                round(b.origin.z, 2)]
        rec["bounds_box_extent"] = [round(b.box_extent.x, 2),
                                    round(b.box_extent.y, 2),
                                    round(b.box_extent.z, 2)]
        rec["bounds_full_size"] = [round(b.box_extent.x * 2, 2),
                                   round(b.box_extent.y * 2, 2),
                                   round(b.box_extent.z * 2, 2)]
    except Exception as e:
        rec["bounds"] = "ERR %s" % type(e).__name__

    mats = []
    try:
        for m in (sm.static_materials or []):
            mats.append(str(m.material_slot_name) + " -> " +
                        (m.material.get_name() if m.material else "None"))
    except Exception:
        pass
    rec["mesh_material_slots"] = mats
    return rec


def comp_collision_census(c):
    rec = {}
    for p in ("collision_enabled", "collision_profile_name",
              "collision_object_type", "generate_overlap_events",
              "can_character_step_up_on", "b_use_as_occluder" if False else
              "use_as_occluder", "mobility", "static_mesh"):
        rec[p] = str(getp(c, p, "<absent>"))
    blocks = {}
    try:
        for ch in unreal.CollisionChannel.__members__:
            try:
                blocks[ch] = str(c.get_collision_response_to_channel(
                    getattr(unreal.CollisionChannel, ch)))
            except Exception:
                pass
    except Exception as e:
        rec["channels"] = "ERR %s" % type(e).__name__
    rec["block_overlap_channels"] = blocks
    rec["has_get_can_ever_affect_navigation"] = has(
        c, "get_can_ever_affect_navigation")
    rec["has_get_collision_profile_name"] = has(c, "get_collision_profile_name")
    try:
        rec["collision_enabled_num"] = int(
            c.get_collision_enabled())
    except Exception:
        pass
    try:
        rec["object_type_num"] = int(c.get_collision_object_type())
    except Exception:
        pass
    try:
        s = c.get_world_transform().scale3d
        rec["component_scale3d"] = [round(s.x, 4), round(s.y, 4), round(s.z, 4)]
    except Exception:
        rec["component_scale3d"] = "<n/a>"
    return rec


def run():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if les is None:
        R["error"] = "LevelEditorSubsystem unavailable"
        return
    les.load_level(MAP)
    w = unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()
    R["editor_world"] = w.get_name() if w else None
    try:
        R["map_name_assert"] = unreal.GameplayStatics.get_current_level_name(
            w, True)
    except Exception as e:
        R["map_name_assert"] = "ERR %s" % type(e).__name__
    L("editor_world=%s  map=%s" % (R["editor_world"], R["map_name_assert"]))
    if not R["editor_world"] or "HomeDawn" not in R["editor_world"]:
        R["error"] = "WRONG MAP -- refusing to measure"
        L("WRONG MAP -- refusing to measure")
        return

    # ---- API probe: record what EXISTS so the report can cite it
    api = {}
    for cls_name in ("StaticMesh", "StaticMeshComponent", "BodySetup",
                     "CollisionProfile", "EditorLevelUtils",
                     "EditorStaticMeshLibrary", "StaticMeshEditorSubsystem"):
        api[cls_name] = has(unreal, cls_name)
    api["AssetTools.write_file"] = has(
        unreal.AssetToolsHelpers.get_asset_tools(), "write_file")
    R["api_probe"] = api
    L("api_probe " + json.dumps(api))

    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = list(subs.get_all_level_actors())
    R["actor_count"] = len(actors)

    # FULL census -- no name filter. find_actors(name=) filters on LABEL and
    # has already produced a false "PlayerStart count0" on Tower.
    census = []
    kinds = {}
    for a in actors:
        cn = a.get_class().get_name()
        kinds[cn] = kinds.get(cn, 0) + 1
    R["actor_classes"] = kinds
    L("actor classes: " + json.dumps(kinds))

    for a in actors:
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        comps = a.get_components_by_class(unreal.StaticMeshComponent)
        c = comps[0] if comps else None
        rec = {"actor": a.get_name(), "label": str(a.get_actor_label())}
        loc = a.get_actor_location()
        rec["actor_loc"] = [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)]
        sc = a.get_actor_scale3d()
        rec["actor_scale3d"] = [round(sc.x, 4), round(sc.y, 4), round(sc.z, 4)]
        try:
            rec["actor_enable_collision"] = bool(
                a.get_actor_enable_collision())
        except Exception:
            rec["actor_enable_collision"] = "<n/a>"
        if c is None:
            rec["error"] = "no StaticMeshComponent"
            census.append(rec)
            continue
        rec["component"] = comp_collision_census(c)
        sm = c.static_mesh
        if sm is not None:
            rec["mesh_asset"] = sm.get_path_name()
            rec["mesh"] = mesh_collision_census(sm)
        else:
            rec["mesh_asset"] = None
        # component override materials -- the material chain that must survive
        try:
            ov = c.get_editor_property("override_materials") or []
            rec["override_materials"] = [
                (m.get_name() if m else None) for m in ov]
        except Exception:
            rec["override_materials"] = "<n/a>"
        census.append(rec)

    R["static_mesh_actors"] = len(census)
    R["census"] = census

    # ---- roll-up
    with_simple = [r["actor"] for r in census
                   if r.get("mesh", {}).get("get_num_simple_collision", 0)
                   not in (0, "<n/a>") or isinstance(
                       r.get("mesh", {}).get("get_num_simple_collision", 0),
                       str)]
    zero_simple = [r["actor"] for r in census
                   if r.get("mesh", {}).get("get_num_simple_collision") == 0]
    R["meshes_with_0_simple"] = zero_simple
    R["meshes_with_simple_count_zero_len"] = len(zero_simple)
    L("static mesh actors=%d  with 0 simple collision=%d  with>0=%d"
      % (len(census), len(zero_simple), len(census) - len(zero_simple)))

    for r in census:
        m = r.get("mesh", {})
        L("  %-22s simple=%-4s tri=%-7s bounds=%s scale=%s collision_enabled=%s"
          % (r["actor"],
             m.get("get_num_simple_collision"),
             m.get("get_triangle_count"),
             m.get("bounds_full_size"),
             r.get("component", {}).get("component_scale3d"),
             r.get("component", {}).get("collision_enabled")))

    # ---- PlayerStart census by CLASS, not by name filter
    ps = [a for a in actors if isinstance(a, unreal.PlayerStart)]
    R["player_starts"] = [
        {"name": a.get_name(), "label": str(a.get_actor_label()),
         "loc": [round(a.get_actor_location().x, 1),
                 round(a.get_actor_location().y, 1),
                 round(a.get_actor_location().z, 1)]}
        for a in ps]
    L("PlayerStart count=%d %s" % (len(ps), json.dumps(R["player_starts"])))

    navs = [a for a in actors
            if isinstance(a, unreal.NavMeshBoundsVolume)]
    R["navmesh_bounds_volumes"] = []
    for a in navs:
        _, ext = a.get_actor_bounds(False)
        o = a.get_actor_location()
        R["navmesh_bounds_volumes"].append(
            {"name": a.get_name(),
             "loc": [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
             "extent": [round(ext.x, 1), round(ext.y, 1), round(ext.z, 1)]})
    L("NavMeshBoundsVolume count=%d %s"
      % (len(navs), json.dumps(R["navmesh_bounds_volumes"])))

    for must in ("BP_Threat_C_0",):
        R["protected_" + must] = [
            a.get_name() for a in actors if a.get_name() == must]

    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(R, indent=1, default=str))
        L("report -> " + REPORT)
    except Exception as e:
        L("report write failed: " + str(e)[:200])


try:
    run()
except Exception:
    import traceback
    L("EXCEPTION:\n" + traceback.format_exc())
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(R, indent=1, default=str))
    except Exception:
        pass
