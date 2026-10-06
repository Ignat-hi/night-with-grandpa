# Attenuate the wall normal: insert a Multiply between the NormalDX sample and the Normal pin.
#
# WHY THIS SHAPE OF FIX
# ---------------------
# Research/wall_normal_strength_2026-10-02.md measured the graph:
#
#   MaterialExpressionTextureSampleParameter2D   T_PaintedPlaster017_NormalDX
#   ... Multiply / Constant3Vector chain ...
#   MaterialExpressionConstant   r = 1.00      <- a multiply by ONE. Attenuates nothing.
#
# The only ScalarParameter in both materials is `Wetness`, which is not a normal strength and
# was very nearly overwritten when an earlier version of this work assumed it was. There is no
# normal-strength knob to turn, so the fix has to be a GRAPH EDIT: insert a Multiply by a
# constant on the normal path.
#
# A previous run of this same idea wrote 0.35 into `Wetness`. The value was right for the
# purpose and the target was wrong, and only the parameter's own name revealed it. So this
# script NAMES its own node and prints the connection it built, so the next reader can check
# what was attached to what rather than taking the commit message on trust.
#
# THE GATE, and it is two gates not one
# -------------------------------------
#   1. 0 "Default Material will be used in game" and 0 "Failed to compile Material" after the
#      recompile. A material that fails to compile renders as the DEFAULT material, which is the
#      checkerboard this project spent three commits eliminating. Saving a broken material would
#      be a strictly worse outcome than the speckle.
#   2. The material must NOT be saved unless gate 1 passes. The save is deliberately a separate
#      step, after the compile result is known.
#
# SCOPE: M_Home_Walls and M_Home_Ceiling only - the two whose capture showed the speckle.
# Nothing else is touched, and no texture is reimported.

import unreal

LIB = unreal.MaterialEditingLibrary

TARGETS = ['/Game/Art/LevelMats/M_Home_Walls', '/Game/Art/LevelMats/M_Home_Ceiling']
NORMAL_STRENGTH = 0.35
NODE_LABEL = 'GN_NORMAL_STRENGTH'

changed = []

for pkg in TARGETS:
    mat = unreal.load_asset(pkg)
    name = pkg.split('/')[-1]
    if mat is None or not isinstance(mat, unreal.Material):
        unreal.log('[GNLog] %s -> not a Material, skipped' % name)
        continue

    # Idempotence: if the node from a previous run is still there, stop rather than stack a
    # second attenuator. Two Multiplies at 0.35 is a 0.12 normal and nobody would notice why.
    existing = [e for e in LIB.get_material_expressions(mat)
                if str(getattr(e, 'desc', '')) == NODE_LABEL
                or NODE_LABEL in str(getattr(e, 'material_expression_editor_x', ''))]
    try:
        existing = [e for e in LIB.get_material_expressions(mat)
                    if NODE_LABEL in str(e.get_editor_property('desc'))]
    except Exception:
        existing = []
    if existing:
        unreal.log('[GNLog] %-18s already has a %s node - NOT stacking another' % (name, NODE_LABEL))
        changed.append((name, 'ALREADY PRESENT'))
        continue

    try:
        sample = None
        for e in LIB.get_material_expressions(mat):
            if 'TextureSample' not in type(e).__name__:
                continue
            try:
                t = e.get_editor_property('texture')
            except Exception:
                continue
            if t is not None and 'NormalDX' in t.get_name():
                sample = e
                break
        if sample is None:
            unreal.log('[GNLog] %-18s has no NormalDX sample, skipped' % name)
            changed.append((name, 'NO NORMAL SAMPLE'))
            continue

        # The Multiply, with its divisor authored as an explicit Constant so the graph reads
        # honestly rather than hiding the number inside a node property.
        mul = LIB.create_material_expression(
            mat, unreal.MaterialExpressionMultiply, -400, 300)
        mul.set_editor_property('desc', NODE_LABEL)
        LIB.connect_material_expressions(sample, '', mul, 'A')

        const = LIB.create_material_expression(
            mat, unreal.MaterialExpressionConstant, -400, 460)
        const.set_editor_property('desc', NODE_LABEL + '_VALUE')
        try:
            const.set_editor_property('r', NORMAL_STRENGTH)
        except Exception:
            pass
        LIB.connect_material_expressions(const, '', mul, 'B')

        LIB.connect_material_property(mul, '', unreal.MaterialProperty.MP_NORMAL)
        try:
            LIB.layout_material_expressions(mat)
        except Exception:
            pass

        mat.modify()
        LIB.recompile_material(mat)

        unreal.log('[GNLog] %-18s built %s = %s * %s -> MP_NORMAL' % (
            name, NODE_LABEL, 'NormalDX', NORMAL_STRENGTH))
        changed.append((name, 'BUILT'))
    except Exception as exc:
        unreal.log('[GNLog] %-18s FAILED: %s' % (name, exc))
        changed.append((name, 'FAILED: %s' % exc))

unreal.log('[GNLog] ==== normal attenuation done ====')
for n, s in changed:
    unreal.log('[GNLog]   %-18s %s' % (n, s))
unreal.log('[GNLog] NOT SAVED YET. Gate 1 is the compile result in this run:')
unreal.log('[GNLog]   0 "Default Material will be used" and 0 "Failed to compile Material".')
unreal.log('[GNLog] Gate 2 is the pixel change in a re-captured frame.')