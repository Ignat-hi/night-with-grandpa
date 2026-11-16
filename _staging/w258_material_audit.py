"""w258_material_audit.py -- read the three Grandpa materials as a graph, not as a texture list.

WHY THIS EXISTS. The cape still renders as pale, hard-edged, high-specular foil in the frame of
record (Saved/shots/w228_b_front.png). A previous pass refuted "flat white plastic" by showing that
GN_Cloth *references* T_GNCloth_BaseColor_Dark, T_GNCloth_Normal and T_GNCloth_ORM. A referenced
texture is not a connected texture, and a connected texture is not a correct channel: the ORM layout
is R=AmbientOcclusion, G=Roughness, B=Metallic, so feeding that single sample into Metallic pushes
AO (near 1.0 over cloth) into Metallic and the cloth renders as metal foil. This script answers the
only question that matters -- what is actually plugged into each material property, and from which
channel -- because that is a fact of the asset, not of the lighting.

WHAT IT RECORDS, per material:
  * shading model, blend mode, two-sided, and whether it is used with skeletal meshes
  * for every material property (base colour, metallic, specular, roughness, normal, AO, emissive):
    the class of the node feeding it, its texture if it is a texture sample, its parameter name if
    it is a parameter, and the sample's channel/coordinate mode
  * the full expression list with class names, texture names and any scalar/vector defaults, so a
    "the map exists but sits unconnected in the graph" case is visible rather than inferred

Defensive by design: every reflected call is wrapped, and the names that do exist are written to the
report, because four earlier instruments in this project died on a guessed API name and each cost a
launch. Nothing here needs a rendered frame, so the broken screenshot path cannot affect it.

Run: UnrealEditor.exe <project> -ExecutePythonScript="E:/GNight/_staging/w258_material_audit.py"
Writes _staging/w258_material_audit.json
"""

import json
import os

import unreal

OUT = r"E:/GNight/_staging/w258_material_audit.json"

MATS = [
    ("GN_Cloth", "/Game/GN_Character/GN_Cloth.GN_Cloth"),
    ("GN_Metal", "/Game/GN_Character/GN_Metal.GN_Metal"),
    ("GN_Face", "/Game/GN_Character/GN_Face.GN_Face"),
]

# MaterialProperty values worth reporting; guarded because a missing member is silent in Python.
PROPS = [
    ("base_color", "MP_BASE_COLOR"),
    ("metallic", "MP_METALLIC"),
    ("specular", "MP_SPECULAR"),
    ("roughness", "MP_ROUGHNESS"),
    ("normal", "MP_NORMAL"),
    ("ambient_occlusion", "MP_AMBIENT_OCCLUSION"),
    ("emissive_color", "MP_EMISSIVE_COLOR"),
    ("opacity", "MP_OPACITY"),
    ("opacity_mask", "MP_OPACITY_MASK"),
]

R = {"materials": {}, "errors": [], "api": {}, "material_editing_library": []}

mel = unreal.MaterialEditingLibrary
R["material_editing_library"] = sorted([n for n in dir(mel) if not n.startswith("_")])

# Which reflected members actually exist -- recorded once so the next run does not have to guess.
for n in ("get_material_expressions", "get_num_material_expressions", "get_material_expression",
          "get_material_property_input_node", "get_inputs_for_material_expression",
          "get_material_input_node_output_name", "get_connected_expressions",
          "recompile_material", "layout_material_expressions"):
    R["api"][n] = hasattr(mel, n)


def tex_name(node):
    try:
        t = node.get_editor_property("texture")
        return t.get_name() if t else None
    except Exception:
        return None


def param_name(node):
    for p in ("parameter_name", "texture_parameter_name"):
        try:
            v = node.get_editor_property(p)
            if v:
                return str(v)
        except Exception:
            pass
    return None


def describe(node):
    """One node, described by what it is and, for a sampler, which texture it reads."""
    if node is None:
        return None
    d = {"class": None}
    try:
        d["class"] = node.get_class().get_name()
    except Exception as e:
        R["errors"].append("describe class: " + str(e)[:120])
    for attr in ("desc", "channel", "sampler_type", "const_coordinate", "mip_value_mode",
                 "rgba", "r", "g", "b", "a", "value", "parameter_name"):
        try:
            v = node.get_editor_property(attr)
            if v is not None and not isinstance(v, (unreal.Object)):
                d[attr] = v
        except Exception:
            pass
    tn = tex_name(node)
    if tn:
        d["texture"] = tn
    pn = param_name(node)
    if pn:
        d["param"] = pn
    return d


def expressions_of(mat):
    """Return (list_of_nodes, method_note). Tries the two shapes this Python API has shipped in."""
    out = []
    if hasattr(mel, "get_material_expressions"):
        try:
            out = list(mel.get_material_expressions(mat) or [])
            if out:
                return out, "get_material_expressions"
        except Exception as e:
            R["errors"].append("get_material_expressions: " + str(e)[:140])
    if hasattr(mel, "get_num_material_expressions") and hasattr(mel, "get_material_expression"):
        try:
            n = mel.get_num_material_expressions(mat)
            for i in range(n):
                try:
                    out.append(mel.get_material_expression(mat, i))
                except Exception:
                    pass
            return out, "get_num/get_material_expression n=%d" % n
        except Exception as e:
            R["errors"].append("num/get_expression: " + str(e)[:140])
    # Last resort: the expression collection on the asset itself.
    try:
        out = list(mat.get_editor_property("expressions") or [])
        return out, "material.expressions"
    except Exception as e:
        R["errors"].append("material.expressions: " + str(e)[:140])
    return [], "none"


for name, path in MATS:
    m = unreal.load_asset(path)
    if m is None:
        R["errors"].append("load_asset returned None for " + path)
        continue
    entry = {"path": path, "class": None, "props": {}, "expressions": []}
    try:
        entry["class"] = m.get_class().get_name()
    except Exception:
        pass
    for p in ("shading_model", "blend_mode", "two_sided", "used_with_skeletal_mesh",
              "used_with_static_lighting", "opacity_mask_clip_value", "dithered_lod_transition"):
        try:
            v = m.get_editor_property(p)
            entry[p] = str(v)
        except Exception:
            pass

    for label, enum_name in PROPS:
        try:
            prop = getattr(unreal.MaterialProperty, enum_name)
        except Exception:
            entry["props"][label] = {"error": "MaterialProperty.%s missing" % enum_name}
            continue
        node = None
        err = None
        try:
            node = mel.get_material_property_input_node(m, prop)
        except Exception as e:
            err = str(e)[:160]
        entry["props"][label] = {"node": describe(node), "error": err}

    nodes, how = expressions_of(m)
    entry["expr_api"] = how
    for n in nodes:
        entry["expressions"].append(describe(n))

    R["materials"][name] = entry

with open(OUT, "w") as fh:
    fh.write(json.dumps(R, indent=1, default=str))

print("=" * 78)
print("w258 material audit")
print("MaterialEditingLibrary members: %d" % len(R["material_editing_library"]))
print("api presence: " + json.dumps(R["api"]))
for name, e in R["materials"].items():
    print("-" * 78)
    print("%s  class=%s  shading=%s  blend=%s  two_sided=%s"
          % (name, e.get("class"), e.get("shading_model"), e.get("blend_mode"), e.get("two_sided")))
    for label, p in e["props"].items():
        n = p.get("node")
        if p.get("error"):
            print("  %-18s ERROR %s" % (label, p["error"]))
        elif n is None:
            print("  %-18s <nothing connected>" % label)
        else:
            bits = [str(n.get("class"))]
            if n.get("texture"):
                bits.append("tex=" + str(n["texture"]))
            if n.get("param"):
                bits.append("param=" + str(n["param"]))
            if n.get("channel"):
                bits.append("channel=" + str(n["channel"]))
            if n.get("rgba"):
                bits.append("rgba=" + str(n["rgba"]))
            if "value" in n:
                bits.append("value=" + str(n["value"]))
            if "r" in n or "g" in n or "b" in n:
                bits.append("rgb=(%s,%s,%s)" % (n.get("r"), n.get("g"), n.get("b")))
            print("  %-18s %s" % (label, "  ".join(bits)))
    print("  expressions (%d via %s):" % (len(e["expressions"]), e.get("expr_api")))
    for x in e["expressions"]:
        bits = [str(x.get("class"))]
        if x.get("texture"):
            bits.append("tex=" + str(x["texture"]))
        if x.get("param"):
            bits.append("param=" + str(x["param"]))
        if x.get("desc"):
            bits.append("desc=" + str(x["desc"]))
        print("    " + "  ".join(bits))
if R["errors"]:
    print("-" * 78)
    for err in R["errors"][:20]:
        print("  ERR " + err)
print("=" * 78)
print("WROTE " + OUT)

try:
    unreal.SystemLibrary.quit_editor()
except Exception as e:
    print("quit_editor unavailable: %s" % e)
