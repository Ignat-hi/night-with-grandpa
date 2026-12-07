"""w74_mat_facts.py -- what are GN_Face / GN_Metal / GN_Cloth actually built from?

WHY THIS EXISTS. The render showed a white cloth hood covering the whole
character. "The texture is wrong" then has three very different causes and they
look identical on screen:
  (a) the material has no BaseColor texture at all and is rendering its default
      white constant;
  (b) it has a texture, but the cloth GEOMETRY is 100x oversized and stretched,
      so its UVs smear one texel across a metre;
  (c) the texture is fine and the lighting/pose is the problem.
Only the material graph can tell (a) and (b) apart, so this dumps the graph and
exports every texture it references to PNG for the eyes gate.

READ-ONLY. Nothing is set, swapped or saved; the editor is killed after the
report lands.
"""

import unreal
import os
import json

OUT = r"E:/GNight/Saved/shots/tex"
REPORT = r"E:/GNight/_staging/w74_mat_facts.json"

S = {"notes": [], "errors": [], "materials": [], "exports": []}

MATS = ["GN_Face", "GN_Metal", "GN_Cloth"]
PATHS = {
    "GN_Face": "/Game/GN_Character/GN_Face.GN_Face",
    "GN_Metal": "/Game/GN_Character/GN_Metal.GN_Metal",
    "GN_Cloth": "/Game/GN_Character/GN_Cloth.GN_Cloth",
}


def L(m):
    unreal.log("[W74M] " + str(m))


def save():
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def tex_names_of(node):
    """Every FName-ish property that could hold a texture on this node."""
    out = {}
    for prop in ("texture", "texture_object", "parameter_name"):
        try:
            v = node.get_editor_property(prop)
        except Exception:
            continue
        if v is None:
            continue
        try:
            out[prop] = v.get_name()
        except Exception:
            out[prop] = str(v)
    return out


def dump_material(key):
    entry = {"name": key, "expressions": [], "num_expressions": None}
    try:
        mat = unreal.load_asset(PATHS[key])
    except Exception as e:
        S["errors"].append("load %s: %s" % (key, str(e)[:150]))
        return entry
    if mat is None:
        S["errors"].append("load_asset returned None for " + key)
        return entry
    try:
        entry["class"] = mat.get_class().get_name()
    except Exception:
        pass
    for prop in ("blend_mode", "shading_model", "two_sided"):
        try:
            entry[prop] = str(mat.get_editor_property(prop))
        except Exception:
            pass

    try:
        exprs = unreal.MaterialEditingLibrary.get_material_expressions(mat)
    except Exception as e:
        S["errors"].append("get_material_expressions(%s): %s" % (key, str(e)[:150]))
        exprs = []
    entry["num_expressions"] = len(exprs)

    for ex in exprs:
        rec = {}
        try:
            rec["class"] = ex.get_class().get_name()
        except Exception:
            rec["class"] = "?"
        try:
            rec["name"] = ex.get_name()
        except Exception:
            pass
        rec.update(tex_names_of(ex))
        # constants matter: a BaseColor fed by a constant white is not a texture
        for prop in ("r", "g", "b", "a", "const_r", "const_g", "const_b"):
            try:
                rec[prop] = round(float(ex.get_editor_property(prop)), 3)
            except Exception:
                pass
        entry["expressions"].append(rec)

    # What actually drives BaseColor, as opposed to "what expressions exist".
    try:
        node = unreal.MaterialEditingLibrary.get_material_property_input_node(
            mat, unreal.MaterialProperty.MP_BASE_COLOR)
        if node is None:
            entry["base_color_input"] = "<NONE>"
        else:
            entry["base_color_input"] = {
                "class": node.get_class().get_name(),
                "props": tex_names_of(node),
            }
    except Exception as e:
        S["errors"].append("base color input(%s): %s" % (key, str(e)[:150]))

    try:
        names = unreal.MaterialEditingLibrary.get_texture_parameter_names(mat)
        entry["texture_parameters"] = [str(n) for n in names]
    except Exception as e:
        S["errors"].append("get_texture_parameter_names(%s): %s" % (key, str(e)[:120]))

    S["materials"].append(entry)
    return entry


def export_textures():
    """PNG every texture the graph names, so the eyes gate can see it."""
    try:
        unreal.EditorAssetLibrary.make_directory(OUT)
    except Exception:
        pass
    seen = set()
    for m in S["materials"]:
        for ex in m.get("expressions", []):
            tname = ex.get("texture") or ex.get("texture_object")
            if not tname or tname in seen:
                continue
            seen.add(tname)
            path = "/Game/Art/%s.%s" % (tname, tname)
            tex = None
            for cand in (path,
                         "/Game/GN_Character/%s.%s" % (tname, tname),
                         "/Game/%s.%s" % (tname, tname)):
                try:
                    tex = unreal.load_asset(cand)
                except Exception:
                    tex = None
                if tex is not None:
                    break
            if tex is None:
                S["notes"].append("texture %s: not found by any candidate path" % tname)
                continue
            dst = os.path.join(OUT, tname + ".png")
            try:
                task = unreal.AssetExportTask()
                task.object = tex
                task.filename = dst
                task.exporter = unreal.TextureExporter()
                task.automated = True
                task.replace_identical = True
                task.prompt = False
                ok = unreal.Exporter.run_asset_export_task(task)
                S["exports"].append({"texture": tname, "png": dst, "ok": bool(ok),
                                     "exists": os.path.exists(dst)})
            except Exception as e:
                S["errors"].append("export %s: %s" % (tname, str(e)[:180]))


_state = {"phase": "boot", "frame": 0}


def on_tick(delta):
    _state["frame"] += 1
    f = _state["frame"]
    S["phase"] = _state["phase"]
    if f < 20:
        save()
        return
    if _state["phase"] == "boot":
        try:
            w = unreal.get_editor_subsystem(
                unreal.UnrealEditorSubsystem).get_editor_world()
            S["editor_world"] = w.get_name() if w else None
        except Exception as e:
            S["errors"].append("world: " + str(e)[:120])
        for k in MATS:
            dump_material(k)
        export_textures()
        _state["phase"] = "done"
        S["phase"] = "done"
        L("DONE materials=%d exports=%d errors=%d"
          % (len(S["materials"]), len(S["exports"]), len(S["errors"])))
        save()
        return
    save()


try:
    unreal.register_slate_post_tick_callback(on_tick)
    L("tick callback registered")
except Exception:
    import traceback
    L("REGISTER FAILED:\n" + traceback.format_exc())
