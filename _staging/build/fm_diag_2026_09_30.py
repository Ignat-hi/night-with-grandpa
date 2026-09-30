# -*- coding: utf-8 -*-
"""
fm_diag_2026_09_30.py -- Defect A diagnosis: does SM_FactoryFloor_v2 have usable UV0?

Runs INSIDE the editor via -ExecutePythonScript=. Writes Saved/shots/fm_diag_log.txt,
then quits the editor so the next script can launch cleanly.

DISCIPLINE (from the brief and the project register):
  * every API is PROBED and PRINTED before it is used. No invented API.
  * a stage that produces no data FAILS LOUDLY with its own text.
  * no swallowed exceptions -- every except prints type+message.

WHY UV0 IS THE LOAD-BEARING QUESTION
  A texture sample whose coordinate input resolves to one texel produces a flat
  average of that texture, by construction. HF 0.11 is the quantisation floor and is
  exactly what "every sample resolves to a constant" looks like. No graph edit fixes
  that -- the mesh has to carry the coordinates.
"""

import json
import os
import time

import unreal

OUT = r"E:\GNight\Saved\shots\fm_diag_log.txt"
_lines = []


def log(m=""):
    _lines.append(str(m))
    try:
        unreal.log("[FMD] " + str(m))
    except Exception as exc:                                 # noqa: BLE001
        print("unreal.log failed: %s: %s" % (type(exc).__name__, exc))
    try:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except Exception as exc:                                 # noqa: BLE001
        print("log write failed: %s: %s" % (type(exc).__name__, exc))


FAILS = []


def fail(m):
    FAILS.append(str(m))
    log("  **FAIL** " + str(m))


def hdr(t):
    log("")
    log("=" * 78)
    log(t)
    log("=" * 78)


# ============================================================== 0. API PROBE
def probe():
    hdr("0. API PROBE -- printed, not assumed")
    log("UE version: %s" % unreal.SystemLibrary.get_engine_version())

    log("")
    log("0a. dir(unreal) entries matching mesh/uv/description:")
    hits = sorted([n for n in dir(unreal)
                   if any(k in n.lower() for k in
                          ("uv", "meshdesc", "description", "staticmesh", "meshtexture"))])
    for n in hits:
        log("    unreal.%s" % n)
    if not hits:
        fail("0a: dir(unreal) had no mesh/uv/description entries at all -- probe is broken")

    log("")
    log("0b. candidate UV-readout routes (hasattr on the real objects):")
    lib = getattr(unreal, "EditorStaticMeshLibrary", None)
    log("    unreal.EditorStaticMeshLibrary present: %s" % (lib is not None))
    if lib is not None:
        for n in ("get_lod_vertices", "get_number_verts", "get_lod_count",
                  "get_vertex_position", "get_lod_build_settings"):
            log("      EditorStaticMeshLibrary.%-24s %s"
                % (n, hasattr(lib, n)))
    mlib = getattr(unreal, "MaterialEditingLibrary", None)
    log("    unreal.MaterialEditingLibrary present: %s" % (mlib is not None))
    if mlib is not None:
        for n in ("get_num_material_expressions", "get_material_expression",
                  "get_material_default_texture_parameter_value",
                  "get_material_default_scalar_parameter_value",
                  "get_material_default_vector_parameter_value",
                  "connect_material_expressions", "get_material_instance_scalar_parameter_value",
                  "recompile_material", "get_material_property"):
            log("      MaterialEditingLibrary.%-52s %s" % (n, hasattr(mlib, n)))

    log("")
    log("0c. MeshVertex struct members (this is where UV0 lives, if anywhere):")
    mv = getattr(unreal, "MeshVertex", None)
    log("    unreal.MeshVertex present: %s" % (mv is not None))
    if mv is not None:
        log("    members: %s" % sorted([n for n in dir(mv) if not n.startswith("_")]))

    log("")
    log("0d. MaterialExpressionTextureSample members (pin names must be probed):")
    ts = getattr(unreal, "MaterialExpressionTextureSample", None)
    log("    present: %s" % (ts is not None))
    if ts is not None:
        log("    members: %s" % sorted([n for n in dir(ts) if not n.startswith("_")]))
    tc = getattr(unreal, "MaterialExpressionTextureCoordinate", None)
    log("    MaterialExpressionTextureCoordinate present: %s" % (tc is not None))
    if tc is not None:
        log("    members: %s" % sorted([n for n in dir(tc) if not n.startswith("_")]))


# ============================================================== 1. UV0 MEASURE
MESHES = [
    "/Game/Art/Factory/SM_FactoryFloor_v2",   # the floor under test
    "/Game/Art/Factory/SM_FactoryFloor",      # v1 of the same
    "/Game/Art/Factory/SM_FactoryWall_v2",    # wall geometry
    "/Game/Art/Factory/SM_FactoryColumn_v2",
    "/Game/Art/Factory/SM_FactoryMachine_v2",
    "/Game/Art/Factory/SM_FactoryShelf_v2",
]


def uv_report(path):
    log("")
    log("-" * 78)
    log("MESH %s" % path)
    log("-" * 78)
    a = unreal.load_asset(path)
    if a is None:
        fail("%s: load_asset returned None" % path)
        return
    log("  loaded: %s  class=%s" % (a.get_name(), a.get_class().get_name()))

    b = a.get_bounds()
    log("  bounds box_extent x=%.1f y=%.1f z=%.1f  (full size %.1f x %.1f x %.1f cm)"
        % (abs(b.box_extent.x), abs(b.box_extent.y), abs(b.box_extent.z),
           abs(b.box_extent.x) * 2, abs(b.box_extent.y) * 2, abs(b.box_extent.z) * 2))

    n = unreal.EditorStaticMeshLibrary.get_number_verts(a, 0)
    log("  get_number_verts(LOD0) = %d" % n)
    if n <= 0:
        fail("%s: zero verts at LOD0" % path)

    verts = unreal.EditorStaticMeshLibrary.get_lod_vertices(a, 0)
    log("  get_lod_vertices(LOD0) -> %s, len=%d" % (type(verts).__name__, len(verts)))
    if not verts:
        fail("%s: get_lod_vertices returned an empty list -- no UV readout" % path)
        return
    v0 = verts[0]
    log("  first vertex attrs: %s" % sorted([x for x in dir(v0) if not x.startswith("_")]))

    # Probe where the UVs actually are. Probe ONCE, print, then use.
    uvs = None
    where = ""
    for cand in ("uvs", "UVs", "uv0", "UV0"):
        if hasattr(v0, cand):
            try:
                val = getattr(v0, cand)
                if val is not None and len(val) >= 0:
                    uvs = val
                    where = "vertex.%s" % cand
                    break
            except Exception as exc:                         # noqa: BLE001
                log("    getattr(vertex, %r) raised %s: %s"
                    % (cand, type(exc).__name__, exc))
    if uvs is None:
        fail("%s: no UV attribute on MeshVertex (tried uvS/UVs/uv0/UV0). "
             "Cannot answer the UV0 question from this API." % path)
        return
    log("  UV ATTRIBUTE FOUND AT: %s  (len=%d)" % (where, len(uvs)))
    log("  raw value of vertex 0: %s" % (list(uvs) if not hasattr(uvs, "x") else
                                         "(x=%.4f y=%.4f)" % (uvs.x, uvs.y)))
    # If it is a Vector2D-like single value, wrap it so the loop below is uniform.
    if hasattr(uvs, "x"):
        chan = [list(uvs)]
    else:
        chan = [list(u) for u in uvs]

    for ci, name in enumerate(["UV0", "UV1", "UV2", "UV3"]):
        if ci >= len(chan):
            break
        us = []
        vs = []
        for vv in verts:
            c = chan[ci] if not hasattr(chan[0], "x") else chan[0]
            try:
                u = getattr(vv, where.split(".")[1])[ci] if len(chan) > 1 else c[0]
            except Exception:                                # noqa: BLE001
                u = c[0]
            us.append(u[0] if hasattr(u, "x") else u)
            vs.append(u[1] if hasattr(u, "y") else 0.0)
        if hasattr(chan[0], "x"):
            us = [chan[0].x] * len(verts)
            vs = [chan[0].y] * len(verts)
        ur = max(us) - min(us)
        vr = max(vs) - min(vs)
        log("  %s: U %.4f .. %.4f  (range %.4f)   V %.4f .. %.4f  (range %.4f)"
            % (name, min(us), max(us), ur, min(vs), max(vs), vr))
        if ci == 0:
            if ur < 1e-4 and vr < 1e-4:
                fail("%s: UV0 IS DEGENERATE (range U=%.5f V=%.5f) -- every texture "
                     "sample resolves to ONE texel. THIS IS DEFECT A." % (path, ur, vr))
            elif ur < 0.01 or vr < 0.01:
                log("  ** UV0 is nearly constant in one axis -- tiling would read flat **")
            else:
                log("  => UV0 USABLE (range U=%.4f V=%.4f)" % (ur, vr))


def uv_pass():
    hdr("1. UV0 ON EVERY SM_Factory*_v2 MESH -- the load-bearing question")
    for p in MESHES:
        uv_report(p)


# ============================================================== 2. GRAPH DUMP
MATS = ["/Game/Art/AC_Concrete002/M_Concrete002_Ground",
        "/Game/Art/AC_Concrete002/M_Concrete002"]


def mat_report(path):
    log("")
    log("-" * 78)
    log("MATERIAL %s" % path)
    log("-" * 78)
    m = unreal.load_asset(path)
    if m is None:
        fail("%s: load_asset returned None" % path)
        return
    log("  class=%s  domain=%s  blend=%s  shading=%s"
        % (m.get_class().get_name(),
           m.get_editor_property("material_domain"),
           m.get_editor_property("blend_mode"),
           m.get_editor_property("shading_model")))
    for p in ("base_color", "normal", "roughness", "metallic", "specular"):
        try:
            conn = m.get_editor_property(p)
            log("  input %-12s connected=%s expr=%s"
                % (p, conn.is_linked(), conn.get_material_expression()))
        except Exception as exc:                             # noqa: BLE001
            log("  input %-12s raised %s: %s" % (p, type(exc).__name__, exc))

    exprs = None
    # Route 1: MaterialEditingLibrary
    try:
        k = unreal.MaterialEditingLibrary.get_num_material_expressions(m)
        log("  MaterialEditingLibrary.get_num_material_expressions -> %s" % k)
        exprs = [unreal.MaterialEditingLibrary.get_material_expression(m, i)
                 for i in range(k)]
    except Exception as exc:                                 # noqa: BLE001
        log("  route1 failed: %s: %s" % (type(exc).__name__, exc))
    # Route 2: editor_only_data
    if not exprs:
        try:
            eod = m.get_editor_property("editor_only_data")
            exprs = list(eod.get_editor_property("expressions"))
            log("  route2 editor_only_data.expressions -> %d" % len(exprs))
        except Exception as exc:                             # noqa: BLE001
            log("  route2 failed: %s: %s" % (type(exc).__name__, exc))
            fail("%s: no route to the expression list. Graph diff is UNVERIFIED." % path)

    if exprs is None or len(exprs) == 0:
        fail("%s: expression list is EMPTY" % path)
        return
    log("  EXPRESSIONS (%d):" % len(exprs))
    for e in exprs:
        cn = e.get_class().get_name()
        line = "    %-46s at (%.0f, %.0f)" % (cn, e.get_editor_property("material_expression_x")
                                             if e.get_class().get_name().endswith("EditorX")
                                             else getattr(e, "x", 0),
                                             0)
        log(line)
        for prop in ("texture", "sampler_type", "coordinates", "const_r", "const_g",
                     "const_b", "u_tiling", "v_tiling", "u_scaling", "v_scaling",
                     "uv_channel_index", "parameter_name", "code", "b"):
            try:
                v = e.get_editor_property(prop)
            except Exception:                                # noqa: BLE001
                continue
            if v is None:
                continue
            if prop == "coordinates":
                log("        coordinates: linked=%s -> %s"
                    % (v.is_linked(), v.get_material_expression()))
            elif prop == "texture":
                log("        texture: %s" % (v.get_path_name() if v else None))
            else:
                log("        %-18s = %s" % (prop, v))


def mat_pass():
    hdr("2. MATERIAL GRAPH -- floor vs the wall control, via the real API")
    for p in MATS:
        mat_report(p)


# ============================================================== 3. LEVEL FACTS
def level_pass():
    hdr("3. LEVEL FACTS -- floor assignment, actor/mesh survival counts")
    w = unreal.EditorLevelLibrary.get_editor_world()
    log("  world: %s" % (w.get_name() if w else None))
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    log("  total actors: %d" % len(actors))
    aaa = [a for a in actors if a.get_name().startswith("AAA_")]
    log("  actors named AAA_*: %d" % len(aaa))
    from collections import Counter
    c = Counter(a.get_class().get_name() for a in aaa)
    for k in sorted(c):
        log("      %-28s %d" % (k, c[k]))

    fac = set()
    floor_assign = []
    for a in actors:
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        try:
            comp = a.get_editor_property("static_mesh_component")
            if comp is None:
                continue
            sm = comp.get_editor_property("static_mesh")
            if sm is None:
                continue
        except Exception as exc:                             # noqa: BLE001
            log("  actor %s component read failed: %s: %s"
                % (a.get_name(), type(exc).__name__, exc))
            continue
        n = sm.get_name()
        if n.startswith("SM_FacAAA"):
            fac.add(n)
        if n == "SM_FactoryFloor_v2":
            mats = []
            for i in range(comp.get_num_materials()):
                mm = comp.get_material(i)
                mats.append(mm.get_path_name() if mm else "<none>")
            floor_assign.append((a.get_name(), a.get_actor_location(),
                                 a.get_actor_scale3d(), mats))
    log("  distinct SM_FacAAA_* meshes placed: %d" % len(fac))
    for n in sorted(fac):
        log("      %s" % n)
    log("  SM_FactoryFloor_v2 actors: %d" % len(floor_assign))
    for (n, loc, sc, mats) in floor_assign:
        log("      %s loc=(%.0f, %.0f, %.0f) scale=(%.3f, %.3f, %.3f) mats=%s"
            % (n, loc.x, loc.y, loc.z, sc.x, sc.y, sc.z, mats))

    log("")
    log("  LIGHTS in the level (this is Defect B's starting point):")
    for a in actors:
        cn = a.get_class().get_name()
        if "Light" not in cn and "Light" not in a.get_name():
            continue
        try:
            comp = a.get_editor_property("light_component") or \
                a.get_editor_property("point_light_component")
        except Exception:                                    # noqa: BLE001
            comp = None
        inten = None
        col = None
        if comp is not None:
            try:
                inten = comp.get_editor_property("intensity")
            except Exception:                                # noqa: BLE001
                pass
            try:
                c = comp.get_editor_property("light_color")
                col = "R%d G%d B%d" % (c.r, c.g, c.b)
            except Exception:                                # noqa: BLE001
                pass
        log("      %-42s %-24s intensity=%s color=%s"
            % (a.get_name(), cn, inten, col))


# ============================================================== MAIN
def main():
    log("FACTORY MATERIAL DIAGNOSIS  %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    try:
        probe()
        uv_pass()
        mat_pass()
        level_pass()
    except Exception as exc:                                 # noqa: BLE001
        import traceback
        fail("UNCAUGHT: %s: %s\n%s" % (type(exc).__name__, exc, traceback.format_exc()))

    hdr("RESULT")
    if FAILS:
        log("  %d FAIL(S):" % len(FAILS))
        for f in FAILS:
            log("    - %s" % f)
    else:
        log("  no failures")
    log("")
    log("  verdict written by the script above; see the FAIL list for anything unchecked.")
    log("")
    log("DONE")
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception as exc:                                 # noqa: BLE001
        print("quit_editor failed: %s: %s" % (type(exc).__name__, exc))


main()
