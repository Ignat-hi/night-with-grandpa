# -*- coding: utf-8 -*-
"""
fm_diag2_2026_09_30.py -- Defect A diagnosis, take 2.

WHY THIS FILE EXISTS
  fm_diag_2026_09_30.py proved the instrument: it PROBED before using, and the probe
  correctly reported that `EditorStaticMeshLibrary.get_lod_vertices` does not exist in
  5.8.3.  The failure then killed the later passes, which is a design bug in the
  diagnostic, not a finding.  So this take:

    * isolates every stage -- one failure no longer starves the others;
    * probes `MeshDescription`, which is what `dir(unreal)` actually offers
      (`MeshDescriptionBase`, `StaticMeshDescription`, `StaticMeshEditorSubsystem`);
    * reads the TextureCoordinate tiling, which the brief names as candidate cause #3;
    * prints full member lists so the next run needs no guessing.

DISCIPLINE: nothing is assumed. Every API is probed and printed. Every failure is
recorded with its own text, and a stage that yields no data FAILS LOUDLY.
"""

import time
import traceback

import unreal

OUT = r"E:\GNight\Saved\shots\fm_diag2_log.txt"
_lines = []
FAILS = []


def log(m=""):
    _lines.append(str(m))
    try:
        unreal.log("[FMD2] " + str(m))
    except Exception as exc:                                 # noqa: BLE001
        print("unreal.log failed: %s: %s" % (type(exc).__name__, exc))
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
    """Run one stage; a failure is recorded, never swallowed, and never fatal."""
    hdr(name)
    try:
        fn()
    except Exception as exc:                                 # noqa: BLE001
        fail("%s: %s: %s" % (name, type(exc).__name__, exc))
        for ln in traceback.format_exc().splitlines():
            log("      " + ln)


# ===================================================================== probes
def s_probe():
    log("UE version: %s" % unreal.SystemLibrary.get_engine_version())
    for cls in ("EditorStaticMeshLibrary", "StaticMeshEditorSubsystem",
                "MeshDescriptionBase", "StaticMeshDescription",
                "StaticMeshUtilitiesLibrary", "MeshDescription"):
        c = getattr(unreal, cls, None)
        log("")
        log("unreal.%s  present=%s" % (cls, c is not None))
        if c is None:
            continue
        names = sorted([n for n in dir(c) if not n.startswith("_")])
        log("  members (%d): %s" % (len(names), names))
    sm = getattr(unreal, "StaticMesh", None)
    if sm is not None:
        names = sorted([n for n in dir(sm) if not n.startswith("_")])
        log("")
        log("unreal.StaticMesh members (%d): %s" % (len(names), names))
    log("")
    log("MeshDescriptionBase UV/vertex-instance methods present:")
    mdb = getattr(unreal, "MeshDescriptionBase", None)
    if mdb is not None:
        for n in sorted([x for x in dir(mdb) if "uv" in x.lower()
                         or "vertex_instance" in x.lower()]):
            log("    %s" % n)


# ===================================================================== UV0
MESHES = [
    "/Game/Art/Factory/SM_FactoryFloor_v2",
    "/Game/Art/Factory/SM_FactoryFloor",
    "/Game/Art/Factory/SM_FactoryWall_v2",
    "/Game/Art/Factory/SM_FactoryColumn_v2",
    "/Game/Art/Factory/SM_FactoryMachine_v2",
    "/Game/Art/Factory/SM_FactoryShelf_v2",
]


def uv_of_md(md):
    """Try every MeshDescription UV route, print which one worked."""
    # Route A: get_vertex_instance_uv(VI, Vector2f) on a FRawMeshIndex
    for vi in range(0, 3):
        try:
            rvi = unreal.RawMeshIndex(vi)
        except Exception:                                    # noqa: BLE001
            rvi = None
    if md is None:
        return None, "no MeshDescription"

    vis = None
    for m in ("get_vertex_instances", "get_vertex_instance_count"):
        if hasattr(md, m):
            try:
                vis = md.get_vertex_instances() if m == "get_vertex_instances" \
                    else list(range(md.get_vertex_instance_count()))
                log("    MeshDescription.%s -> %d vertex instances" % (m, len(vis)))
                break
            except Exception as exc:                         # noqa: BLE001
                log("    MeshDescription.%s raised %s: %s" % (m, type(exc).__name__, exc))
    if not vis:
        fail("MeshDescription gave no vertex instances; UV0 UNVERIFIED")
        return None, "no vis"

    getter = None
    for cand in ("get_vertex_instance_uv", "get_vertex_instance_uvs"):
        if hasattr(md, cand):
            getter = cand
    if getter is None:
        fail("MeshDescription has no get_vertex_instance_uv; UV0 UNVERIFIED")
        return None, "no getter"

    out = {}
    for chan in (0, 1):
        us, vs = [], []
        for vi in vis[:4000]:
            try:
                if getter == "get_vertex_instance_uv":
                    v = md.get_vertex_instance_uv(vi, chan)
                else:
                    v = md.get_vertex_instance_uvs(vi)[chan]
            except Exception as exc:                         # noqa: BLE001
                log("    %s(chan=%d) raised %s: %s" % (getter, chan, type(exc).__name__, exc))
                break
            us.append(v.x)
            vs.append(v.y)
        if us:
            out[chan] = (min(us), max(us), min(vs), max(vs), len(us))
    return out, getter


def s_uv():
    for path in MESHES:
        log("")
        log("-" * 78)
        log("MESH %s" % path)
        a = unreal.load_asset(path)
        if a is None:
            fail("%s: load_asset returned None" % path)
            continue
        b = a.get_bounds()
        log("  full size  %.1f x %.1f x %.1f cm" %
            (abs(b.box_extent.x) * 2, abs(b.box_extent.y) * 2, abs(b.box_extent.z) * 2))
        log("  verts LOD0 = %s   LODs = %s"
            % (unreal.EditorStaticMeshLibrary.get_number_verts(a, 0),
               unreal.EditorStaticMeshLibrary.get_lod_count(a)))

        md = None
        route = ""
        for cand, args in (("get_mesh_description", (0,)),
                           ("get_mesh_description_lod", (0,))):
            if hasattr(a, cand):
                try:
                    md = getattr(a, cand)(*args)
                    route = "StaticMesh.%s%s" % (cand, args)
                    break
                except Exception as exc:                     # noqa: BLE001
                    log("  StaticMesh.%s raised %s: %s" % (cand, type(exc).__name__, exc))
        if md is None:
            sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
            for cand in ("get_mesh_description",):
                if hasattr(sub, cand):
                    try:
                        md = getattr(sub, cand)(a, 0)
                        route = "StaticMeshEditorSubsystem.%s(sm,0)" % cand
                        break
                    except Exception as exc:                 # noqa: BLE001
                        log("  sub.%s raised %s: %s" % (cand, type(exc).__name__, exc))
        log("  MeshDescription route: %s -> %s" % (route or "NONE FOUND", md))
        if md is None:
            fail("%s: no MeshDescription route; UV0 UNVERIFIED" % path)
            continue

        res, how = uv_of_md(md)
        log("  uv getter: %s" % how)
        if not res:
            fail("%s: UV0 unreadable (%s)" % (path, how))
            continue
        for chan in sorted(res):
            u0, u1, v0, v1, n = res[chan]
            nm = "UV%d" % chan
            log("  %s  n=%d  U %.4f .. %.4f (range %.4f)   V %.4f .. %.4f (range %.4f)"
                % (nm, n, u0, u1, u1 - u0, v0, v1, v1 - v0))
            if chan == 0:
                if (u1 - u0) < 1e-5 and (v1 - v0) < 1e-5:
                    fail("%s: UV0 DEGENERATE (range %.6f / %.6f) -- every sample "
                         "resolves to ONE texel. THIS IS DEFECT A."
                         % (path, u1 - u0, v1 - v0))
                else:
                    log("  => UV0 USABLE, but note the range against the 12 m size above")


# ===================================================================== graph
def mat_report(path):
    log("")
    log("-" * 78)
    log("MATERIAL %s" % path)
    log("-" * 78)
    m = unreal.load_asset(path)
    if m is None:
        fail("%s: load_asset returned None" % path)
        return
    log("  class=%s domain=%s blend=%s" % (m.get_class().get_name(),
                                            m.get_editor_property("material_domain"),
                                            m.get_editor_property("blend_mode")))
    for p in ("base_color", "normal", "roughness", "metallic"):
        try:
            ci = m.get_editor_property(p)
            log("  input %-11s linked=%s  -> %s" % (p, ci.is_linked(), ci.get_material_expression()))
        except Exception as exc:                             # noqa: BLE001
            log("  input %-11s raised %s: %s" % (p, type(exc).__name__, exc))

    exprs = None
    n_expr = None
    try:
        n_expr = unreal.MaterialEditingLibrary.get_num_material_expressions(m)
        log("  get_num_material_expressions -> %s" % n_expr)
    except Exception as exc:                                 # noqa: BLE001
        log("  get_num_material_expressions raised %s: %s" % (type(exc).__name__, exc))
    for cand, fn in (
        ("Material.get_editor_property('expressions')",
         lambda: list(m.get_editor_property("expressions"))),
        ("editor_only_data.expressions",
         lambda: list(m.get_editor_property("editor_only_data")
                      .get_editor_property("expressions"))),
    ):
        if exprs:
            break
        try:
            exprs = fn()
            log("  expression list route: %s -> %d" % (cand, len(exprs)))
        except Exception as exc:                             # noqa: BLE001
            log("  route %s raised %s: %s" % (cand, type(exc).__name__, exc))
    if not exprs:
        fail("%s: NO ROUTE to the expression list (n_expr=%s). Graph diff UNVERIFIED."
             % (path, n_expr))
        return

    log("  EXPRESSIONS (%d):" % len(exprs))
    for e in exprs:
        cn = e.get_class().get_name()
        try:
            ex = e.get_editor_property("material_expression_x")
            ey = e.get_editor_property("material_expression_y")
        except Exception:                                    # noqa: BLE001
            ex = ey = 0
        log("    %-40s at (%s, %s)" % (cn, ex, ey))
        for prop in ("texture", "sampler_type", "coordinates", "const_r", "const_g",
                     "const_b", "u_tiling", "v_tiling", "coordinate_index",
                     "parameter_name", "value", "r", "g", "b"):
            try:
                v = e.get_editor_property(prop)
            except Exception:                                # noqa: BLE001
                continue
            if v is None:
                continue
            if prop == "coordinates":
                log("        %-18s linked=%s -> %s" % (prop, v.is_linked(), v.get_material_expression()))
            elif prop == "texture":
                log("        %-18s %s" % (prop, v.get_path_name()))
            else:
                log("        %-18s = %s" % (prop, v))

    # texture size
    for e in exprs:
        if e.get_class().get_name().endswith("TextureSample"):
            try:
                t = e.get_editor_property("texture")
            except Exception:                                # noqa: BLE001
                t = None
            if t:
                try:
                    log("  texture %s: %dx%d  srgb=%s  mips=%s"
                        % (t.get_name(), t.blueprint_get_size_x(),
                           t.blueprint_get_size_y(),
                           t.get_editor_property("srgb"), t.get_editor_property("mip_gen_settings")))
                except Exception as exc:                     # noqa: BLE001
                    log("  texture size read failed: %s: %s" % (type(exc).__name__, exc))


def s_mat():
    for p in ("/Game/Art/AC_Concrete002/M_Concrete002_Ground",
              "/Game/Art/AC_Concrete002/M_Concrete002"):
        mat_report(p)


# ===================================================================== level
def s_level():
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    log("  world = %s   total actors = %d"
        % (unreal.EditorLevelLibrary.get_editor_world().get_name(), len(actors)))
    aaa = [a for a in actors if a.get_name().startswith("AAA_")]
    log("  AAA_* actors = %d" % len(aaa))
    from collections import Counter
    for k, v in sorted(Counter(a.get_class().get_name() for a in aaa).items()):
        log("      %-30s %d" % (k, v))
    fac, floors = set(), []
    lights = []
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
            fail("actor %s component read: %s: %s" % (a.get_name(), type(exc).__name__, exc))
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
        log("      %-34s mesh=%-24s loc=(%.0f,%.0f,%.0f) scale=(%.2f,%.2f,%.2f)"
            % (nm, mesh, loc.x, loc.y, loc.z, sc.x, sc.y, sc.z))
        for m2 in mats:
            log("           slot -> %s" % m2)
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
                except Exception as exc:                     # noqa: BLE001
                    log("        %s read failed: %s: %s" % (p, type(exc).__name__, exc))
                break
        loc = a.get_actor_location()
        log("      %-40s %-24s loc=(%.0f,%.0f,%.0f) intensity=%s color=%s"
            % (a.get_name(), cn, loc.x, loc.y, loc.z, inten, col))


# ===================================================================== main
def main():
    log("FACTORY MATERIAL DIAGNOSIS TAKE 2  %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    stage("0. FULL API PROBE", s_probe)
    stage("1. UV0 ON EVERY FACTORY MESH", s_uv)
    stage("2. MATERIAL GRAPH, floor vs wall control", s_mat)
    stage("3. LEVEL CENSUS", s_level)
    hdr("RESULT")
    if FAILS:
        log("  %d FAIL(S):" % len(FAILS))
        for f in FAILS:
            log("    - %s" % f)
    else:
        log("  no failures")
    log("")
    log("DONE")
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception as exc:                                 # noqa: BLE001
        print("quit_editor failed: %s: %s" % (type(exc).__name__, exc))


main()
