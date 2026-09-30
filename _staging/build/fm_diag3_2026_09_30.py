# -*- coding: utf-8 -*-
"""
fm_diag3_2026_09_30.py -- take 3.

WHAT TAKE 2 ESTABLISHED (and why this file is shaped the way it is)
  * `unreal.StaticMesh` HAS `get_static_mesh_description`, `get_num_tex_coords`,
    `create_static_mesh_description`.  Take 2 probed for `get_mesh_description`,
    which does not exist -- same class of miss as take 1's `get_lod_vertices`.
    Lesson applied: print the WHOLE member list, wrapped, so nothing is truncated
    and nothing has to be guessed next time.
  * `get_num_material_expressions` returns 12 for BOTH materials.  The raw-string
    census saw only 4 UNIQUE class names, so the graph is 12 nodes deep, not 4.
    Both materials have the same count -- which is the first real hint that the
    graphs are the same size.
  * THE LEVEL CENSUS WAS MEASURING THE WRONG LEVEL.  Take 2 opened with
    `world = L_ParkNight`.  131 actors, 0 AAA_*, 13 lights, all of them park
    lights.  Any statement about the factory from that pass would have been a lie.
    => This take OPENS L_FactoryNight FIRST and asserts the world name before it
       reports a single factory number.

  * Long member lists are WRAPPED at 90 chars.  The log is read back through a tool
    that truncates a line at 2000 characters, and take 2 lost real information to it.
"""

import time
import traceback

import unreal

OUT = r"E:\GNight\Saved\shots\fm_diag3_log.txt"
_lines = []
FAILS = []


def log(m=""):
    _lines.append(str(m))
    try:
        unreal.log("[FMD3] " + str(m))
    except Exception as exc:                                 # noqa: BLE001
        print("log: %s: %s" % (type(exc).__name__, exc))
    try:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except Exception as exc:                                 # noqa: BLE001
        print("log write failed: %s: %s" % (type(exc).__name__, exc))


def fail(m):
    FAILS.append(str(m))
    log("  **FAIL** " + str(m))


def hdr(t):
    log("")
    log("=" * 78)
    log(t)
    log("=" * 78)


def stage(name, fn):
    hdr(name)
    try:
        return fn()
    except Exception as exc:                                 # noqa: BLE001
        fail("%s: %s: %s" % (name, type(exc).__name__, exc))
        for ln in traceback.format_exc().splitlines():
            log("      " + ln)
        return None


def wrap(label, names, width=90):
    """Print a member list wrapped, so the 2000-char line cap can never eat it."""
    log("  %s  (%d members)" % (label, len(names)))
    line = "     "
    for n in names:
        if len(line) + len(n) + 2 > width:
            log(line)
            line = "     "
        line += " " + n
    log(line)


# =============================================================== 0. open the map
MAP = r"E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap"


def s_open():
    log("opening %s" % MAP)
    try:
        unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    except Exception as exc:                                 # noqa: BLE001
        try:
            unreal.EditorLevelLibrary.load_level(MAP)
        except Exception as exc2:                            # noqa: BLE001
            fail("load_map raised %s: %s / load_level raised %s: %s"
                 % (type(exc).__name__, exc, type(exc2).__name__, exc2))
            return
    w = unreal.EditorLevelLibrary.get_editor_world()
    nm = w.get_name() if w else "<None>"
    log("  world after load: %s" % nm)
    if nm != "L_FactoryNight":
        fail("world is %r, NOT L_FactoryNight. Every downstream number would be "
             "about the wrong level." % nm)


def world_ok():
    w = unreal.EditorLevelLibrary.get_editor_world()
    return bool(w) and w.get_name() == "L_FactoryNight"


# =============================================================== 1. full probe
def s_probe():
    wrap("unreal.MaterialEditingLibrary",
         sorted(n for n in dir(unreal.MaterialEditingLibrary) if not n.startswith("_")))
    wrap("unreal.StaticMeshDescription",
         sorted(n for n in dir(unreal.StaticMeshDescription) if not n.startswith("_")))
    wrap("unreal.GeometryScript_UVs",
         sorted(n for n in dir(unreal.GeometryScript_UVs) if not n.startswith("_")))
    for cls in ("RawMeshIndex", "MeshUVChannelInfo", "EditorStaticMeshLibrary"):
        c = getattr(unreal, cls, None)
        log("")
        log("unreal.%s present=%s" % (cls, c is not None))
        if c is not None:
            wrap("  members", sorted(n for n in dir(c) if not n.startswith("_")))


# =============================================================== 2. UV0
MESHES = [
    "/Game/Art/Factory/SM_FactoryFloor_v2",
    "/Game/Art/Factory/SM_FactoryFloor",
    "/Game/Art/Factory/SM_FactoryWall_v2",
    "/Game/Art/Factory/SM_FactoryColumn_v2",
    "/Game/Art/Factory/SM_FactoryMachine_v2",
    "/Game/Art/Factory/SM_FactoryShelf_v2",
]


def uv_readout(path):
    log("")
    log("-" * 78)
    log("MESH %s" % path)
    log("-" * 78)
    a = unreal.load_asset(path)
    if a is None:
        fail("%s: load_asset None" % path)
        return
    b = a.get_bounds()
    log("  full size %.1f x %.1f x %.1f cm ; verts LOD0=%s"
        % (abs(b.box_extent.x) * 2, abs(b.box_extent.y) * 2, abs(b.box_extent.z) * 2,
           unreal.EditorStaticMeshLibrary.get_number_verts(a, 0)))

    # The two counts that answer "is there a UV0 at all", from two independent APIs.
    for label, fn in (("StaticMesh.get_num_tex_coords()", lambda: a.get_num_tex_coords()),
                      ("EditorStaticMeshLibrary.get_num_uv_channels(a)",
                       lambda: unreal.EditorStaticMeshLibrary.get_num_uv_channels(a)),
                      ("has_vertex_colors", lambda: a.has_vertex_colors())):
        try:
            log("  %-52s = %s" % (label, fn()))
        except Exception as exc:                             # noqa: BLE001
            log("  %-52s raised %s: %s" % (label, type(exc).__name__, exc))

    md = None
    for label, fn in (("get_static_mesh_description(0)", lambda: a.get_static_mesh_description(0)),
                      ("get_static_mesh_description(-1)", lambda: a.get_static_mesh_description(-1))):
        try:
            md = fn()
            log("  MeshDescription via %s -> %s" % (label, md))
            if md is not None:
                break
        except Exception as exc:                             # noqa: BLE001
            log("  %s raised %s: %s" % (label, type(exc).__name__, exc))
    if md is None:
        fail("%s: no MeshDescription; UV RANGE unverified (counts above still stand)" % path)
        return

    nv = md.get_vertex_count()
    nvi = md.get_vertex_instance_count()
    log("  MeshDescription: vertices=%d vertex_instances=%d polys=%d tris=%d"
        % (nv, nvi, md.get_polygon_count(), md.get_triangle_count()))

    # find a UV getter, probing the real class
    getter = None
    for cand in ("get_vertex_instance_uv", "get_vertex_instance_uvs"):
        if hasattr(md, cand):
            getter = cand
    if getter is None:
        log("  NO get_vertex_instance_uv on the description class; "
            "UV range via this API is UNVERIFIED")
        fail("%s: MeshDescription exposes no UV getter in 5.8.3 Python" % path)
        return

    us, vs = [], []
    for i in range(min(nvi, 5000)):
        try:
            v = md.get_vertex_instance_uv(i, 0) if getter == "get_vertex_instance_uv" \
                else md.get_vertex_instance_uvs(i)[0]
        except Exception as exc:                             # noqa: BLE001
            log("    %s(vi=%d,0) raised %s: %s" % (getter, i, type(exc).__name__, exc))
            break
        us.append(v.x)
        vs.append(v.y)
    if not us:
        fail("%s: %s returned no samples" % (path, getter))
        return
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    log("  UV0 via %s  n=%d" % (getter, len(us)))
    log("     U %.5f .. %.5f   range %.5f" % (u0, u1, u1 - u0))
    log("     V %.5f .. %.5f   range %.5f" % (v0, v1, v1 - v0))
    size_x = abs(b.box_extent.x) * 2
    log("     -> over a %.0f cm span, one UV unit of U covers %.1f cm" %
        (size_x, size_x / max(u1 - u0, 1e-6)))
    if (u1 - u0) < 1e-5 and (v1 - v0) < 1e-5:
        fail("%s: UV0 DEGENERATE (range %.6f/%.6f) -- every sample resolves to ONE "
             "texel. THIS IS DEFECT A." % (path, u1 - u0, v1 - v0))
    else:
        log("  => UV0 USABLE")


def s_uv():
    for p in MESHES:
        uv_readout(p)


# =============================================================== 3. graph
def mat_report(path):
    log("")
    log("-" * 78)
    log("MATERIAL %s" % path)
    log("-" * 78)
    m = unreal.load_asset(path)
    if m is None:
        fail("%s: load_asset None" % path)
        return
    n = unreal.MaterialEditingLibrary.get_num_material_expressions(m)
    log("  get_num_material_expressions = %d" % n)

    exprs = None
    for label, fn in (
        ("get_material_expressions", lambda: unreal.MaterialEditingLibrary.get_material_expressions(m)),
        ("get_material_expression(0..n-1)",
         lambda: [unreal.MaterialEditingLibrary.get_material_expression(m, i) for i in range(n)]),
        ("get_material_expressions_at",
         lambda: unreal.MaterialEditingLibrary.get_material_expressions_at(m)),
    ):
        if exprs:
            break
        try:
            exprs = list(fn())
            log("  route %s -> %d" % (label, len(exprs)))
        except Exception as exc:                             # noqa: BLE001
            log("  route %-40s raised %s: %s" % (label, type(exc).__name__, exc))
    if not exprs:
        fail("%s: still no route to the expression list (n=%d)" % (path, n))
        return

    log("  NODES (%d):" % len(exprs))
    for e in exprs:
        cn = e.get_class().get_name()
        bits = []
        for prop in ("texture", "sampler_type", "u_tiling", "v_tiling",
                     "coordinate_index", "parameter_name", "const_r", "const_g",
                     "const_b", "r", "g", "b", "value"):
            try:
                v = e.get_editor_property(prop)
            except Exception:                                # noqa: BLE001
                continue
            if v is None:
                continue
            if prop == "texture":
                v = v.get_path_name()
            bits.append("%s=%s" % (prop, v))
        try:
            co = e.get_editor_property("coordinates")
            bits.append("coords_linked=%s->%s" % (co.is_linked(), co.get_material_expression()))
        except Exception:                                    # noqa: BLE001
            pass
        try:
            a_ = e.get_editor_property("a")
            bits.append("a_linked=%s->%s" % (a_.is_linked(), a_.get_material_expression()))
        except Exception:                                    # noqa: BLE001
            pass
        try:
            b_ = e.get_editor_property("b")
            bits.append("b_linked=%s->%s" % (b_.is_linked(), b_.get_material_expression()))
        except Exception:                                    # noqa: BLE001
            pass
        log("    %-42s %s" % (cn, "  ".join(bits)))


def s_mat():
    for p in ("/Game/Art/AC_Concrete002/M_Concrete002_Ground",
              "/Game/Art/AC_Concrete002/M_Concrete002"):
        mat_report(p)


# =============================================================== 4. level
def s_level():
    if not world_ok():
        fail("level census refused: wrong world. Not reporting factory numbers.")
        return
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    aaa = [a for a in actors if a.get_name().startswith("AAA_")]
    from collections import Counter
    log("  L_FactoryNight actors = %d ; AAA_* = %d" % (len(actors), len(aaa)))
    for k, v in sorted(Counter(a.get_class().get_name() for a in aaa).items()):
        log("      %-30s %d" % (k, v))
    fac, floors, lights = set(), [], []
    for a in actors:
        cn = a.get_class().get_name()
        if "Light" in cn:
            lights.append(a)
        if cn != "StaticMeshActor":
            continue
        try:
            comp = a.get_editor_property("static_mesh_component")
            sm = comp.get_editor_property("static_mesh") if comp else None
        except Exception as exc:                             # noqa: BLE001
            log("  actor %s component read raised %s: %s" % (a.get_name(), type(exc).__name__, exc))
            continue
        if sm is None:
            continue
        n = sm.get_name()
        if n.startswith("SM_FacAAA"):
            fac.add(n)
        if "Floor" in n:
            mats = []
            for i in range(comp.get_num_materials()):
                mm = comp.get_material(i)
                mats.append(mm.get_path_name() if mm else "<none>")
            floors.append((a.get_name(), n, a.get_actor_location(), a.get_actor_scale3d(), mats))
    log("  distinct SM_FacAAA_* meshes placed = %d" % len(fac))
    for n in sorted(fac):
        log("      %s" % n)
    log("  Floor actors = %d" % len(floors))
    for (nm, mesh, loc, sc, mats) in floors:
        log("      %-36s mesh=%-24s loc=(%.0f,%.0f,%.0f) scale=(%.2f,%.2f,%.2f)"
            % (nm, mesh, loc.x, loc.y, loc.z, sc.x, sc.y, sc.z))
        for m2 in mats:
            log("            slot -> %s" % m2)
    log("")
    log("  LIGHTS = %d" % len(lights))
    for a in lights:
        cn = a.get_class().get_name()
        inten = col = "?"
        for p in ("light_component", "point_light_component", "spot_light_component",
                  "directional_light_component", "sky_light_component"):
            try:
                comp = a.get_editor_property(p)
            except Exception:                                # noqa: BLE001
                comp = None
            if comp is not None:
                try:
                    inten = comp.get_editor_property("intensity")
                    c = comp.get_editor_property("light_color")
                    col = "R%d G%d B%d" % (c.r, c.g, c.b)
                    at = a.get_editor_property("attenuation_radius")
                except Exception:                            # noqa: BLE001
                    at = "?"
                break
        else:
            at = "?"
        loc = a.get_actor_location()
        log("      %-40s %-18s loc=(%.0f,%.0f,%.0f) int=%s color=%s atten=%s"
            % (a.get_name(), cn, loc.x, loc.y, loc.z, inten, col, at))


# =============================================================== main
def main():
    log("FACTORY MATERIAL DIAGNOSIS TAKE 3  %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    stage("0. OPEN L_FactoryNight", s_open)
    stage("1. FULL API PROBE", s_probe)
    stage("2. UV0 / TEXCOORD COUNTS", s_uv)
    stage("3. MATERIAL GRAPH floor vs wall", s_mat)
    stage("4. L_FactoryNight CENSUS", s_level)
    hdr("RESULT")
    log("  %d FAIL(S)" % len(FAILS) if FAILS else "  no failures")
    for f in FAILS:
        log("    - %s" % f)
    log("")
    log("DONE")
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception as exc:                                 # noqa: BLE001
        print("quit: %s: %s" % (type(exc).__name__, exc))


main()
