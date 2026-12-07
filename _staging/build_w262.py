"""Build w262 from w261: add a base-colour ablation to the capture run.

THE STANDING QUESTION. After w259 (metallic reads the ORM's B = 0.00, roughness its G = 0.85) the
cloak is still brighter than the gravel in the same frame -- p50 130 against a ground p50 78 in the
12 000 cd run, and visibly brighter still in the 4 800 cd run -- while the albedo it is supposed to
sample measures mean RGB (54, 54, 60) on disk. A surface with a 0.036-linear albedo cannot outshine
gravel under the same light by diffuse reflection, so either the surface is not albedo-driven at all,
or the live texture is not the dark one, or the sampled UVs are not the ones the artist intended.

THE EXPERIMENT, in one PIE session so the lighting is identical across all frames: after the four
normal cases, swap slot 2 (the cloth section) for a temporary material whose base colour is a constant
-- first RED, then near-black -- and capture each. The prediction is unambiguous:

  * turns red       -> base colour drives this surface, so the live texture or the UVs are the cause,
                       and the fix lives in the texture/UV, not in the shading model
  * stays pale      -> base colour does NOT drive it, so the brightness comes from specular, sheen or
                       an emissive path, and the material graph is where to look

Both temporary materials are deleted at the end of the run and the original material is put back on
the slot, so the project is left exactly as found. Nothing is saved: the swap is in-memory only.

Everything else is inherited from w261 unchanged, because it works: the camera is never moved (the
subject is placed 330 cm along the player camera's forward), the key light is at w74's calibration,
and each placement is given 60 frames to settle.
"""

import ast

SRC = r"E:/GNight/_staging/w261_cloth_mat2.py"
DST = r"E:/GNight/_staging/w262_cloth_ablate.py"

src = open(SRC, encoding="utf-8").read()


def sub(text, old, new):
    n = text.count(old)
    assert n == 1, "expected 1 occurrence, found %d for %r" % (n, old[:70])
    return text.replace(old, new)


# ---- report path, output prefix, log tag ---------------------------------------------------------
src = sub(src, 'REPORT = r"E:/GNight/_staging/w261_cloth_mat2.json"',
          'REPORT = r"E:/GNight/_staging/w262_cloth_ablate.json"')
src = sub(src, 'png = "%s/w261_%s.png" % (OUT, tag)', 'png = "%s/w262_%s.png" % (OUT, tag)')
src = sub(src, 'unreal.log("[w261] " + str(m))', 'unreal.log("[w262] " + str(m))')

# ---- two more placements, both of which substitute the cloth material -----------------------------
src = sub(src, 'OFF = {"front": 0.0, "34": 34.0, "side": 90.0, "back": 180.0}',
          'OFF = {"front": 0.0, "34": 34.0, "side": 90.0, "back": 180.0,\n'
          '       "ablate_red": 0.0, "ablate_dark": 0.0}')

OLD_CASES = """CASES = [
    ("c_front", "front", 1.0),
    ("c_34", "34", 1.0),
    ("c_side", "side", 1.0),
    ("c_skin", "front", 0.0),
]"""
NEW_CASES = """CASES = [
    ("c_front", "front", 1.0),
    ("c_34", "34", 1.0),
    ("c_side", "side", 1.0),
    ("c_skin", "front", 0.0),
    # Material ablation, blend 0 so the sheet is the authored one and nothing is mid-settle:
    # a constant RED base colour, then a constant NEAR-BLACK one.
    ("d_red", "ablate_red", 0.0),
    ("e_dark", "ablate_dark", 0.0),
]"""
src = sub(src, OLD_CASES, NEW_CASES)

# ---- the ablation itself -------------------------------------------------------------------------
HELPERS = '''
CLOTH_SLOT = 2
GN_CLOTH = "/Game/GN_Character/GN_Cloth.GN_Cloth"
ABLATIONS = {
    "ablate_red":  ("_w262_ablate_red",  unreal.LinearColor(0.8, 0.02, 0.02, 1.0), "red base colour"),
    "ablate_dark": ("_w262_ablate_dark", unreal.LinearColor(0.02, 0.02, 0.025, 1.0), "near-black base colour"),
}


def make_ablation(name, colour):
    """A throw-away DefaultLit material whose base colour is a constant, so the only thing that can
    carry the surface's brightness is the base colour itself."""
    path = "/Game/" + name
    existing = unreal.load_asset(path)
    if existing is not None:
        return existing
    factory = unreal.MaterialFactoryNew()
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = tools.create_asset(name, "/Game", None, factory)
    if mat is None:
        raise RuntimeError("create_asset returned None for " + path)
    expr = unreal.MaterialEditingLibrary.create_material_expression(
        mat, unreal.MaterialExpressionVectorParameter, -400, 0)
    expr.set_editor_property("parameter_name", "AblateColor")
    expr.set_editor_property("default_value", colour)
    unreal.MaterialEditingLibrary.connect_material_property(
        expr, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mat.set_editor_property("two_sided", True)
    unreal.MaterialEditingLibrary.recompile_material(mat)
    return mat


def apply_ablation(kind):
    name, colour, note = ABLATIONS[kind]
    try:
        mat = make_ablation(name, colour)
        _st["comp"].set_material(CLOTH_SLOT, mat)
        _st["ablation"] = {"kind": kind, "material": mat.get_name(), "note": note}
        S.setdefault("ablation", []).append(dict(_st["ablation"]))
        L("ablation slot %d <- %s (%s)" % (CLOTH_SLOT, mat.get_name(), note))
    except Exception as e:
        S["errors"].append("ablation %s: %s" % (kind, str(e)[:200]))


def clear_ablation():
    try:
        original = unreal.load_asset(GN_CLOTH)
        if original is not None:
            _st["comp"].set_material(CLOTH_SLOT, original)
            S["notes"].append("restored slot %d to GN_Cloth" % CLOTH_SLOT)
    except Exception as e:
        S["errors"].append("restore material: " + str(e)[:160])
    for name, _c, _n in ABLATIONS.values():
        path = "/Game/" + name
        try:
            if unreal.EditorAssetLibrary.does_asset_exist(path):
                unreal.EditorAssetLibrary.delete_asset(path)
                S["notes"].append("deleted " + path)
        except Exception as e:
            S["errors"].append("delete %s: %s" % (path, str(e)[:160]))


def on_tick(delta):
'''
src = sub(src, "\ndef on_tick(delta):\n", HELPERS)

# ---- apply on placement ---------------------------------------------------------------------------
src = sub(src, '            _st["rec"]["place"] = place(side)',
          '            _st["rec"]["place"] = place(side)\n'
          '            if side.startswith("ablate"):\n'
          '                apply_ablation(side)')

# ---- clean up before PIE ends ---------------------------------------------------------------------
src = sub(src, """        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()""",
          """        clear_ablation()
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()""")

HEAD = '''"""w262_cloth_ablate.py -- is the pale cloak the base colour, or is it not albedo at all?

Built from w261 by textual substitution; only the case table, the report path, the output prefix and an
ablation helper differ. The capture discipline is inherited unchanged: the camera is never moved, the
subject is placed 330 cm along the player camera's forward, the key light is at w74's calibration, and
every placement is given 60 frames so a mid-settle frame is not judged.

WHY. w259 corrected GN_Cloth's ORM wiring so metallic reads the ORM's B (0.00) and roughness its G
(0.85). Under a 12 000 cd key the cape's region measured p50 130 against a ground p50 78, and it is
still visibly brighter than the gravel with the key at 4 800. The texture it should be sampling
measures mean RGB (54, 54, 60) on disk. A 0.036-linear albedo cannot outshine gravel by diffuse
reflection under one light, so one of three things is true and only an experiment separates them: the
live texture is not the dark one, the UVs sample somewhere else, or the brightness is not albedo.

The last case in this run swaps slot 2 for a constant-colour material -- red, then near-black -- and
captures each. Red means the albedo path is live and the cause is the texture or the UVs. Pale either
way means the brightness is specular, sheen or emissive and the graph is where to look.

Writes _staging/w262_cloth_ablate.json and Saved/shots/w262_*.png. Both temporary materials are
deleted and the slot restored before PIE ends; nothing is saved, so the project is left as found.
"""

'''

src = HEAD + src[src.index("import json"):]
ast.parse(src)
open(DST, "w", encoding="utf-8").write(src)
print("wrote %s (%d bytes, syntax ok)" % (DST, len(src)))
for probe in ('"ablate_red"', "apply_ablation", "clear_ablation", "w262_%s.png", "WAIT_FRAMES = 60"):
    print("  %-18s %s" % (probe, probe in src))
