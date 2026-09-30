# -*- coding: utf-8 -*-
"""
fm_diag4_2026_09_30.py -- take 4.  The decisive pass.

WHAT TAKE 3 ESTABLISHED
  * DEFECT A IS THE MATERIAL, NOT THE MESH -- almost certainly.
    M_Concrete002_Ground carries THREE MaterialExpressionTextureSample nodes with
    NO TEXTURE ASSIGNED (sampler_type SAMPLERTYPE_COLOR, no `texture=` field) before
    the three correctly-assigned Color/Normal/Rough samples.  A TextureSample with no
    texture samples a flat default -> HF 0.11 exactly.
    M_Concrete002 (the wall) has NO unassigned samples: 4x Color, 1x Normal, 1x Rough.
    So the two graphs differ, and the difference is findable, and it is NOT the node
    count (12 and 12) nor the expression classes nor the tiling (u=v=1.0 in both).
  * Two API calls in take 3 were called with the wrong arity and are retried here:
      sm.get_num_tex_coords()                        -> needs (lod_index)
      EditorStaticMeshLibrary.get_num_uv_channels(a) -> needs (a, lod_index)
  * `get_vertex_instance_uv` needs a wrapped FVertexInstanceID, not a bare int.
  * MaterialEditingLibrary has the wiring reader take 3 did not use:
      get_inputs_for_material_expression, get_material_expression_input_names,
      get_material_expression_output_names, get_input_node_output_name_for_material_expression
    That is what turns "12 nodes" into "BaseColor is fed by the 1st sample, which has
    no texture".
  * CENSUS, on the right level this time (L_FactoryNight, 186 actors):
      30 distinct SM_FacAAA_* meshes, 1 floor actor StaticMeshActor_10 ->
      SM_FactoryFloor_v2 -> M_Concrete002_Ground, 18 lights.
      `AAA_*` ACTORS = 0.  The 30 is the mesh count; the "104 AAA_* actors" figure in
      the brief is NOT reproduced by the actor-name prefix and is left UNVERIFIED
      rather than quietly accepted.
"""

import time
import traceback

import unreal

OUT = r"E:\GNight\Saved\shots\fm_diag4_log.txt"
_lines = []
FAILS = []


def log(m=""):
    _lines.append(str(m))
    try:
        unreal.log("[FMD4] " + str(m))
    except Exception as exc:                                 # noqa: BLE001
        print("log: %s: %s" % (type(exc).__name__, exc))
    try:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except Exception as exc:                                 # noqa: BLE001
        print("log write: %s: %s" % (type(exc).__name__, exc))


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


# ================================================================== 1. UV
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
    sx = abs(b.box_extent.x) * 2
    log("  full size %.1f x %.1f x %.1f cm ; verts LOD0=%s"
        % (sx, abs(b.box_extent.y) * 2, abs(b.box_extent.z) * 2,
           unreal.EditorStaticMeshLibrary.get_number_verts(a, 0)))

    ntc = None
    for label, fn in (
        ("StaticMesh.get_num_tex_coords(0)", lambda: a.get_num_tex_coords(0)),
        ("EditorStaticMeshLibrary.get_num_uv_channels(a,0)",
         lambda: unreal.EditorStaticMeshLibrary.get_num_uv_channels(a, 0)),
    ):
        try:
            v = fn()
            log("  %-52s = %s" % (label, v))
            if "get_num_tex_coords" in label:
                ntc = v
        except Exception as exc:                             # noqa: BLE001
            log("  %-52s raised %s: %s" % (label, type(exc).__name__, exc))
    if ntc == 0:
        fail("%s: get_num_tex_coords(0) == 0  ->  NO TEXCOORD CHANNELS AT ALL. "
             "This mesh cannot show any texture. THIS IS DEFECT A." % path)

    md = a.get_static_mesh_description(0)
    if md is None:
        fail("%s: no MeshDescription" % path)
        return
    nvi = md.get_vertex_instance_count()
    log("  MeshDescription vertex_instances=%d" % nvi)

    us, vs = [], []
    err = None
    for i in range(min(nvi, 6000)):
        try:
            vid = unreal.VertexInstanceID(i)
            v = md.get_vertex_instance_uv(vid, 0)
        except Exception as exc:                             # noqa: BLE001
            err = "%s: %s" % (type(exc).__name__, exc)
            break
        us.append(v.x)
        vs.append(v.y)
    if not us:
        fail("%s: get_vertex_instance_uv(VertexInstanceID, 0) failed: %s" % (path, err))
        return
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    log("  UV0  n=%d" % len(us))
    log("     U %.5f .. %.5f   range %.5f" % (u0, u1, u1 - u0))
    log("     V %.5f .. %.5f   range %.5f" % (v0, v1, v1 - v0))
    du, dv = u1 - u0, v1 - v0
    if du < 1e-5 and dv < 1e-5:
        fail("%s: UV0 DEGENERATE (%.6f / %.6f) -- every sample resolves to ONE "
             "texel. THIS IS DEFECT A." % (path, du, dv))
        return
    if du > 1e-5:
        log("     -> one UV unit of U spans %.1f cm of the %.0f cm mesh" % (sx / du, sx))
    log("  => UV0 USABLE (range U=%.4f V=%.4f)" % (du, dv))


def s_uv():
    for p in MESHES:
        uv_readout(p)


# ================================================================== 2. wiring
def mat_report(path):
    log("")
    log("-" * 78)
    log("MATERIAL %s" % path)
    log("-" * 78)
    m = unreal.load_asset(path)
    if m is None:
        fail("%s: load_asset None" % path)
        return
    exprs = list(unreal.MaterialEditingLibrary.get_material_expressions(m))
    log("  %d expressions" % len(exprs))
    for i, e in enumerate(exprs):
        cn = e.get_class().get_name()
        tex = None
        try:
            t = e.get_editor_property("texture")
            tex = t.get_path_name() if t else "<NO TEXTURE ASSIGNED>"
        except Exception:                                    # noqa: BLE001
            tex = "<no texture property>"
        st = None
        try:
            st = e.get_editor_property("sampler_type")
        except Exception:                                    # noqa: BLE001
            pass
        try:
            ins = list(unreal.MaterialEditingLibrary.get_material_expression_input_names(e))
        except Exception as exc:                             # noqa: BLE001
            ins = ["<%s>" % type(exc).__name__]
        try:
            outs = list(unreal.MaterialEditingLibrary.get_material_expression_output_names(e))
        except Exception:                                    # noqa: BLE001
            outs = ["?"]
        log("")
        log("  [%2d] %-42s sampler=%s" % (i, cn, st))
        log("       texture = %s" % tex)
        log("       outputs = %s" % outs)
        for nm in ins:
            try:
                conns = unreal.MaterialEditingLibrary.get_inputs_for_material_expression(e)
                break
            except Exception as exc:                         # noqa: BLE001
                log("       get_inputs_for_material_expression raised %s: %s"
                    % (type(exc).__name__, exc))
                conns = None
        if conns:
            for c in conns:
                log("       input '%s' linked -> %s" % (c.name, c.expression))

    # which node drives each material property
    log("")
    log("  PROPERTY -> NODE:")
    for prop in ("base_color", "normal", "roughness", "metallic", "specular",
                 "ambient_occlusion"):
        for fn, label in (
            (lambda: unreal.MaterialEditingLibrary.get_material_property_input_node_output_name(m, prop),
             "get_material_property_input_node_output_name"),
        ):
            try:
                v = fn()
                log("    %-18s %s -> %s" % (prop, label, v))
            except Exception as exc:                         # noqa: BLE001
                log("    %-18s %s raised %s: %s" % (prop, label, type(exc).__name__, exc))
            break


def s_mat():
    for p in ("/Game/Art/AC_Concrete002/M_Concrete002_Ground",
              "/Game/Art/AC_Concrete002/M_Concrete002"):
        mat_report(p)


# ================================================================== 3. tail of MEL
def s_probe_tail():
    names = sorted(n for n in dir(unreal.MaterialEditingLibrary) if not n.startswith("_"))
    log("MaterialEditingLibrary members 55..100:")
    line = "     "
    for n in names[55:]:
        if len(line) + len(n) + 2 > 90:
            log(line)
            line = "     "
        line += " " + n
    log(line)
    log("")
    log("probes:")
    for n in ("VertexInstanceID", "VertexID", "MaterialProperty"):
        log("  unreal.%s present = %s" % (n, getattr(unreal, n, None) is not None))


# ================================================================== main
def main():
    log("FACTORY MATERIAL DIAGNOSIS TAKE 4  %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    try:
        unreal.EditorLoadingAndSavingUtils.load_map(
            r"E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap")
    except Exception as exc:                                 # noqa: BLE001
        log("load_map raised %s: %s" % (type(exc).__name__, exc))
    w = unreal.EditorLevelLibrary.get_editor_world()
    log("world = %s" % (w.get_name() if w else None))
    if not w or w.get_name() != "L_FactoryNight":
        fail("wrong world; refusing to report factory numbers")

    stage("1. API TAIL PROBE", s_probe_tail)
    stage("2. UV0, CORRECT ARITY", s_uv)
    stage("3. MATERIAL WIRING, floor vs wall", s_mat)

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
