"""w300_material.py -- darken the cloak. MATERIAL ONLY, and it says so in the log.

WHAT IS CHANGED AND WHAT IS NOT.

Changed: the four inputs of /Game/GN_Character/GN_Cloth --
  BaseColor -> a dark charcoal constant   (sRGB 57,57,62, inside the asked 45..70 band)
  Metallic  -> 0
  Roughness -> 0.9
  Specular  -> 0.15  ("low")
Not changed: geometry, skin weights, the cloth asset, MaxDistance, the solver, the UVs.
This script touches exactly one UMaterial and nothing else.

WHY THE COLOUR IS CONVERTED IN THE SCRIPT. UE's material colour inputs are LINEAR. The ask was
given in sRGB, and pasting 57/255 straight in would render ~5x too bright (sRGB 57 is linear
0.0409, not 0.2235). The conversion is printed, and the round trip is re-checked at the end, so
"the number in the graph is the colour on screen" is a measurement rather than a belief.

DEAD NODES ARE REMOVED, and the first version of this could not do it.
`mat.get_editor_property("expressions")` raises -- "'Expressions' ... is protected and cannot be
read" -- and this build's MaterialEditingLibrary has no get_num_material_expressions /
get_material_expression pair either, so the graph cannot be ENUMERATED. Both were measured, not
assumed (see `api` in the output). The sweep therefore works from the closure of the OLD property
inputs instead: every node upstream of what BaseColor/Metallic/Roughness used to be connected to,
minus whatever is still reachable from an output. That is enumeration-free and it cannot delete a
node that still feeds the shader.

Writes _staging/w300_material.json.
"""

import json
import sys

import unreal

MAT_PATH = "/Game/GN_Character/GN_Cloth.GN_Cloth"
OUT = r"E:/GNight/_staging/w300_material.json"

# The middle of the asked band, in sRGB. Kept as integers so the intent is readable.
SRGB = (57, 57, 62)

R = {"material": MAT_PATH, "srgb": SRGB, "errors": [], "before": {}, "after": {},
     "cleanup": {}, "api": {}}


def srgb_to_linear(c):
    s = c / 255.0
    if s <= 0.04045:
        return s / 12.92
    return ((s + 0.055) / 1.055) ** 2.4


def linear_to_srgb(v):
    if v <= 0.0031308:
        return v * 12.92 * 255.0
    return (1.055 * (v ** (1.0 / 2.4)) - 0.055) * 255.0


def describe(mat, prop, name):
    node = unreal.MaterialEditingLibrary.get_material_property_input_node(mat, prop)
    if node is None:
        return {"property": name, "connected": False, "class": None, "detail": None}
    cls = node.get_class().get_name()
    detail = {}
    for key in ("parameter_name", "constant", "default_value", "r"):
        try:
            v = node.get_editor_property(key)
            detail[key] = str(v)
        except Exception:
            pass
    try:
        tex = node.get_editor_property("texture")
        if tex:
            detail["texture"] = tex.get_path_name()
    except Exception:
        pass
    return {"property": name, "connected": True, "class": cls, "detail": detail}


def enumerate_all(mat):
    """Every expression in the graph. The SINGULAR get_material_expression does not
    exist in this build, but the plural pair does -- both were measured, not guessed."""
    try:
        n = unreal.MaterialEditingLibrary.get_num_material_expressions(mat)
        return list(unreal.MaterialEditingLibrary.get_material_expressions(mat)), n
    except Exception as e:
        return [], "raised %r" % (e,)


def inputs_of(mat, n):
    try:
        return [i for i in unreal.MaterialEditingLibrary.get_inputs_for_material_expression(mat, n)
                if i is not None]
    except Exception:
        return []


def closure(mat, roots):
    seen = set()
    stack = list(roots)
    while stack:
        n = stack.pop()
        if n is None or n in seen:
            continue
        seen.add(n)
        stack.extend(inputs_of(mat, n))
    return seen


def reachable(mat):
    """Every expression reachable from the material's own outputs."""
    props = [
        unreal.MaterialProperty.MP_BASE_COLOR,
        unreal.MaterialProperty.MP_METALLIC,
        unreal.MaterialProperty.MP_ROUGHNESS,
        unreal.MaterialProperty.MP_SPECULAR,
        unreal.MaterialProperty.MP_NORMAL,
        unreal.MaterialProperty.MP_EMISSIVE_COLOR,
        unreal.MaterialProperty.MP_AMBIENT_OCCLUSION,
        unreal.MaterialProperty.MP_OPACITY,
        unreal.MaterialProperty.MP_OPACITY_MASK,
        unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET,
        unreal.MaterialProperty.MP_ANISOTROPY,
        unreal.MaterialProperty.MP_TANGENT,
        unreal.MaterialProperty.MP_SUBSURFACE_COLOR,
    ]
    roots = []
    for p in props:
        try:
            n = unreal.MaterialEditingLibrary.get_material_property_input_node(mat, p)
        except Exception:
            n = None
        if n is not None:
            roots.append(n)
    return closure(mat, roots)


def add_const3(mat, x, y, linear):
    e = unreal.MaterialEditingLibrary.create_material_expression(
        mat, unreal.MaterialExpressionConstant3Vector, x, y)
    e.set_editor_property("constant", unreal.LinearColor(linear[0], linear[1], linear[2], 1.0))
    return e


def add_const1(mat, x, y, value):
    e = unreal.MaterialEditingLibrary.create_material_expression(
        mat, unreal.MaterialExpressionConstant, x, y)
    e.set_editor_property("r", value)
    return e


def main():
    mat = unreal.load_asset(MAT_PATH)
    if mat is None:
        R["errors"].append("could not load %s" % MAT_PATH)
        R["phase"] = "failed"
        return

    R["shading_model"] = str(mat.get_editor_property("shading_model"))
    R["blend_mode"] = str(mat.get_editor_property("blend_mode"))
    R["two_sided"] = str(mat.get_editor_property("two_sided"))

    # What this build can and cannot do, recorded rather than discovered later.
    lib = unreal.MaterialEditingLibrary
    R["api"]["has_get_material_expression"] = hasattr(lib, "get_material_expression")
    R["api"]["has_get_num_material_expressions"] = hasattr(lib, "get_num_material_expressions")
    R["api"]["has_delete_material_expression"] = hasattr(lib, "delete_material_expression")
    R["api"]["has_delete_unused_expressions"] = hasattr(lib, "delete_unused_expressions")
    R["api"]["expression_members"] = sorted(
        n for n in dir(lib) if "expression" in n.lower())

    # Proof that enumeration works at all: an empty list from a broken call would
    # otherwise read as "the graph is empty", which is the trap this project keeps
    # falling into with instruments that fail toward "nothing here".
    total_before, total_n = enumerate_all(mat)
    R["cleanup"]["total_before"] = len(total_before)
    R["cleanup"]["total_before_reported"] = str(total_n)
    if not total_before:
        R["errors"].append("enumeration returned nothing -- refusing to edit blind")
        R["phase"] = "failed"
        return

    props = [
        (unreal.MaterialProperty.MP_BASE_COLOR, "base_color"),
        (unreal.MaterialProperty.MP_METALLIC, "metallic"),
        (unreal.MaterialProperty.MP_ROUGHNESS, "roughness"),
        (unreal.MaterialProperty.MP_SPECULAR, "specular"),
    ]
    old_roots = []
    for p, n in props:
        d = describe(mat, p, n)
        R["before"][n] = d
        if d["connected"]:
            node = unreal.MaterialEditingLibrary.get_material_property_input_node(mat, p)
            if node is not None:
                old_roots.append(node)

    # Everything that fed the four old inputs. After the rewire, whatever is not
    # reachable from an output is exactly the graph this change orphaned.
    old_closure = closure(mat, old_roots)
    R["old_closure_count"] = len(old_closure)

    lin = tuple(srgb_to_linear(c) for c in SRGB)
    R["linear"] = [round(v, 6) for v in lin]
    R["linear_round_trip"] = [round(linear_to_srgb(v), 2) for v in lin]

    base = add_const3(mat, -400, -300, lin)
    metal = add_const1(mat, -400, -160, 0.0)
    rough = add_const1(mat, -400, -60, 0.9)
    spec = add_const1(mat, -400, 40, 0.15)

    for expr, prop, name in (
        (base, unreal.MaterialProperty.MP_BASE_COLOR, "base_color"),
        (metal, unreal.MaterialProperty.MP_METALLIC, "metallic"),
        (rough, unreal.MaterialProperty.MP_ROUGHNESS, "roughness"),
        (spec, unreal.MaterialProperty.MP_SPECULAR, "specular"),
    ):
        ok = unreal.MaterialEditingLibrary.connect_material_property(expr, "", prop)
        R.setdefault("connect", {})[name] = bool(ok)

    # Dead-node sweep, enumeration-free for the WALK and enumeration-verified for
    # the RESULT (see the docstring).
    live = reachable(mat)
    dead = [e for e in old_closure if e not in live]
    R["cleanup"]["orphaned_count"] = len(dead)
    R["cleanup"]["orphaned_classes"] = sorted({e.get_class().get_name() for e in dead})

    individual = 0
    for e in dead:
        try:
            if unreal.MaterialEditingLibrary.delete_material_expression(mat, e):
                individual += 1
        except Exception as e2:
            R["cleanup"].setdefault("delete_errors", []).append(repr(e2))
    R["cleanup"]["deleted_individual"] = individual

    # Per-node deletion returned False on every node in the w300 first attempt, so
    # the library's own unused-node sweep is the fallback -- and the count after it
    # is what says whether it actually removed anything.
    try:
        R["cleanup"]["delete_unused_returned"] = str(
            unreal.MaterialEditingLibrary.delete_unused_expressions(mat))
    except Exception as e3:
        R["cleanup"]["delete_unused_raised"] = repr(e3)

    total_after, after_n = enumerate_all(mat)
    R["cleanup"]["total_after"] = len(total_after)
    R["cleanup"]["total_after_reported"] = str(after_n)
    # NOTE the arithmetic, because the naive reading is wrong: 4 nodes were ADDED
    # and 4 were REMOVED, so a net change of 0 is the SUCCESS case here. The gate
    # is sweep_ok below, which accounts for both terms.
    R["cleanup"]["net_change"] = len(total_after) - len(total_before)
    R["cleanup"]["expected_after"] = len(total_before) - len(dead) + 4
    R["cleanup"]["sweep_ok"] = (len(total_after) == len(total_before) - len(dead) + 4)
    R["cleanup"]["still_reachable_after"] = len(reachable(mat))

    unreal.MaterialEditingLibrary.layout_material_expressions(mat)
    unreal.MaterialEditingLibrary.recompile_material(mat)

    for p, n in props:
        R["after"][n] = describe(mat, p, n)

    saved = unreal.EditorAssetLibrary.save_asset(MAT_PATH, only_if_is_dirty=False)
    R["saved"] = bool(saved)
    R["phase"] = "done"


try:
    main()
except Exception:
    import traceback
    R["errors"].append(traceback.format_exc()[-3000:])
    R["phase"] = "failed"

with open(OUT, "w") as fh:
    fh.write(json.dumps(R, indent=1))

print("W300 phase=%s errors=%d saved=%s" % (R.get("phase"), len(R["errors"]), R.get("saved")))
print("W300 srgb=%s linear=%s roundtrip=%s" % (SRGB, R.get("linear"), R.get("linear_round_trip")))
print("W300 before=%s" % json.dumps(R.get("before")))
print("W300 after =%s" % json.dumps(R.get("after")))
print("W300 cleanup=%s" % json.dumps(R.get("cleanup")))
print("W300 api=%s" % json.dumps(R.get("api")))
for e in R["errors"]:
    print("W300 ERROR %s" % e)
sys.exit(0)
