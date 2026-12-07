"""w122_mat.py -- TOP-LEVEL asset probe. No PIE, no slate callback, no material mutation.

Three questions that the render cannot answer, and one that w121 failed to answer because
`SkeletalMaterial` has no `get_name` (the wrapper exposes `imported_material_interface`):

  A. WHICH material is in which section. w119_front_faceonly (hide metal + cloth) rendered NOTHING
     at all, which means the slot named GN_Face either carries no triangles or is not slot 0. The
     section indices used by show_material_section are assumed to match the slot order, and that
     assumption has now been contradicted once -- so read the slots and stop assuming.

  B. WHY THE CLOAK READS AS PALE PLASTIC. Under a 6000-lumen fill the garment is near-white with
     vertical streaks while the brief calls for a BLACK hood. Either the base colour is light, or
     there is no base-colour texture bound at all and the streaking is a stretched UV of a default.
     Read every scalar/vector/texture parameter on GN_Cloth and report what is actually bound.

  C. Whether the two_sided fix from w111 is still on disk, re-read rather than remembered.

Read-only. Writes _staging/w122_mat.json.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w122_mat.json"
S = {"errors": [], "materials": {}, "mesh": {}, "textures": {}}

ASSETS = ["/Game/GN_Character/GN_Cloth", "/Game/GN_Character/GN_Face",
          "/Game/GN_Character/GN_Metal"]
MESH = "/Game/GN_Character/GN_Grandpa_v43"


def name_of(o):
    try:
        return o.get_name()
    except Exception:
        pass
    try:
        return o.get_path_name()
    except Exception:
        return None


def probe_material(path):
    out = {}
    try:
        m = unreal.load_asset(path)
        if m is None:
            out["error"] = "load returned None"
            return out
        out["class"] = m.get_class().get_name()
        for p in ("blend_mode", "shading_model", "two_sided", "used_with_skeletal_mesh"):
            try:
                out[p] = str(m.get_editor_property(p))
            except Exception as e:
                out[p] = "ERR " + str(e)[:80]
        scalars, vectors, textures = [], [], []
        try:
            for i in range(m.get_num_scalar_parameters()):
                info = m.get_scalar_parameter_info(i)
                scalars.append({"name": info.get_editor_property("name").__str__(),
                                "value": m.get_scalar_parameter_value(info.get_editor_property("name"))})
        except Exception as e:
            out["scalar_err"] = str(e)[:150]
        try:
            for i in range(m.get_num_vector_parameters()):
                info = m.get_vector_parameter_info(i)
                n = info.get_editor_property("name")
                v = m.get_vector_parameter_value(n)
                vectors.append({"name": n.__str__(),
                                "value": [round(v.r, 3), round(v.g, 3), round(v.b, 3), round(v.a, 3)]})
        except Exception as e:
            out["vector_err"] = str(e)[:150]
        try:
            for i in range(m.get_num_texture_parameters()):
                info = m.get_texture_parameter_info(i)
                n = info.get_editor_property("name")
                tex = m.get_texture_parameter_value(n)
                textures.append({"name": n.__str__(), "texture": name_of(tex)})
        except Exception as e:
            out["texture_err"] = str(e)[:150]
        try:
            out["base_material"] = name_of(m.get_editor_property("parent"))
        except Exception as e:
            out["base_err"] = str(e)[:120]
        out["scalars"] = scalars
        out["vectors"] = vectors
        out["textures"] = textures
        # expressions: what is actually in the graph, by class name, so "no texture bound" is visible
        try:
            exprs = []
            for i in range(min(m.get_num_expressions(), 60)):
                e = m.get_expression(i)
                exprs.append({"i": i, "class": e.get_class().get_name(),
                              "text": name_of(e)})
            out["expressions"] = exprs
        except Exception as e:
            out["expr_err"] = str(e)[:150]
    except Exception as e:
        out["error"] = str(e)[:250]
    return out


def main():
    for p in ASSETS:
        S["materials"][p] = probe_material(p)
    try:
        sm = unreal.load_asset(MESH)
        S["mesh"]["path"] = MESH
        S["mesh"]["class"] = sm.get_class().get_name()
        mats = sm.get_editor_property("materials")
        slots = []
        for i, m in enumerate(mats):
            entry = {"slot": i}
            try:
                entry["imported"] = name_of(m.get_editor_property("imported_material_interface"))
            except Exception as e:
                entry["imported_err"] = str(e)[:120]
            try:
                entry["slot_name"] = m.get_editor_property("material_slot_name").__str__()
            except Exception as e:
                entry["slot_name_err"] = str(e)[:120]
            slots.append(entry)
        S["mesh"]["slots"] = slots
        b = sm.get_bounds()
        S["mesh"]["bounds"] = {"origin": [round(b.origin.x, 3), round(b.origin.y, 3),
                                          round(b.origin.z, 3)],
                               "box_extent": [round(b.box_extent.x, 3), round(b.box_extent.y, 3),
                                              round(b.box_extent.z, 3)]}
        try:
            S["mesh"]["lods"] = len(sm.get_editor_property("lod_info"))
        except Exception:
            pass
        try:
            S["mesh"]["skeleton"] = name_of(sm.get_editor_property("skeleton"))
        except Exception as e:
            S["mesh"]["skeleton_err"] = str(e)[:120]
        try:
            ca = sm.get_editor_property("mesh_clothing_assets")
            S["mesh"]["clothing_assets"] = [name_of(c) for c in ca]
            S["mesh"]["clothing_count"] = len(ca)
        except Exception as e:
            S["mesh"]["clothing_err"] = str(e)[:150]
    except Exception as e:
        S["errors"].append("mesh: " + str(e)[:250])

    with open(REPORT, "w") as fh:
        fh.write(json.dumps(S, indent=1, default=str))
    unreal.log("[W122] wrote " + REPORT)


main()
