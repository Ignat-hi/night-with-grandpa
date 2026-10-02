# Attenuate the wall normal: build, recompile AND save in ONE editor process.
#
# WHY THIS SCRIPT EXISTS IN THIS SHAPE
# ------------------------------------
# The first attempt at this fix ran the build in one editor process and the save in a second,
# with a kill in between. That looked like a safety measure - "save only after the gate passes" -
# and it silently discarded the entire edit. The in-memory graph had the new nodes; the package
# on disk never learned about them. The second process then faithfully saved an UNCHANGED graph,
# returned True, and rewrote the .uasset with a fresh thumbnail, so the bytes changed while the
# expression count did not.
#
# The detection that caught it: a fresh-process census returned 20 and 22 expressions, exactly
# the pre-edit counts, while git reported the blob hash had changed. Those two facts together are
# what a no-op save looks like. Neither alone would have.
#
# This is the fourth instance of the same species in this project:
#   e2dde89   texture resize    reported OK,        bytes unchanged
#   reingest  texture reimport  reported OK x31,    bytes unchanged
#   wetness   scalar parameter  reported set,       never saved
#   THIS ONE  material graph    reported built+saved, graph unchanged on disk
# The root cause is the same in every case: an IN-PROCESS success was reported as a DURABLE
# result. So this script saves in the same process that builds, and a SEPARATE fresh process is
# what verifies - never the one that did the work.
#
# THE GATES, in the order they can actually be trusted
#   Gate 1 (compile)  0 "Default Material will be used" and 0 "Failed to compile Material".
#                     A material that fails to compile renders as the DEFAULT material - the
#                     checkerboard three commits of work eliminated. Saving a broken material
#                     would be strictly worse than the speckle being fixed.
#   Gate 2 (durable)  a FRESH process must count 22 and 24 expressions and find the node names
#                     in the file bytes. This script cannot check its own work.
#   Gate 3 (visual)   the pixel change in a re-captured frame at the SAME camera pose.
#
# SCOPE: M_Home_Walls and M_Home_Ceiling only. No texture is reimported. BP_Threat is not touched.

import unreal

LIB = unreal.MaterialEditingLibrary
TARGETS = ['/Game/Art/LevelMats/M_Home_Walls', '/Game/Art/LevelMats/M_Home_Ceiling']
NORMAL_STRENGTH = 0.35
NODE_LABEL = 'GN_NORMAL_STRENGTH'

report = []

for pkg in TARGETS:
    mat = unreal.load_asset(pkg)
    name = pkg.split('/')[-1]
    if mat is None or not isinstance(mat, unreal.Material):
        unreal.log('[GNLog] %-16s NOT A MATERIAL, skipped' % name)
        continue

    before = len(LIB.get_material_expressions(mat))
    report.append('%s before=%d' % (name, before))

    # Idempotence: refuse to stack a second attenuator. Two Multiplies at 0.35 is a 0.12 normal
    # and nobody would be able to tell why.
    already = False
    for e in LIB.get_material_expressions(mat):
        try:
            if NODE_LABEL in str(e.get_editor_property('desc')):
                already = True
        except Exception:
            pass
    if already:
        unreal.log('[GNLog] %-16s already carries %s - not stacking' % (name, NODE_LABEL))
        report.append('%s already_present' % name)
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
            unreal.log('[GNLog] %-16s no NormalDX sample, skipped' % name)
            report.append('%s no_normal_sample' % name)
            continue

        mul = LIB.create_material_expression(mat, unreal.MaterialExpressionMultiply, -400, 300)
        try:
            mul.set_editor_property('desc', NODE_LABEL)
        except Exception as exc:
            # A label that cannot be written costs visibility, not correctness. Say so out loud
            # rather than letting the missing name be noticed later by someone hunting bytes.
            unreal.log('[GNLog] %-16s NOTE: could not set desc (%s); node is unnamed' % (name, exc))
        LIB.connect_material_expressions(sample, '', mul, 'A')

        const = LIB.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 460)
        try:
            const.set_editor_property('desc', NODE_LABEL + '_VALUE')
        except Exception:
            pass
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

        after = len(LIB.get_material_expressions(mat))
        LIB.recompile_material(mat)
        mat.modify()

        # SAVE IN THIS PROCESS. Same process that built it - see the header.
        saved = unreal.EditorAssetLibrary.save_asset(pkg, only_if_is_dirty=False)
        unreal.log('[GNLog] %-16s %d -> %d expressions, recompiled, saved=%s'
                   % (name, before, after, saved))
        report.append('%s %d->%d saved=%s' % (name, before, after, saved))
    except Exception as exc:
        unreal.log('[GNLog] %-16s FAILED: %s' % (name, exc))
        report.append('%s FAILED %s' % (name, exc))

unreal.log('[GNLog] ==== build+save done in ONE process ====')
for r in report:
    unreal.log('[GNLog]   %s' % r)
unreal.log('[GNLog] GATE 1 = compile errors in THIS run\'s log')
unreal.log('[GNLog] GATE 2 = a FRESH process must recount the expressions and find the bytes')
unreal.log('[GNLog] GATE 3 = the pixel change at the same camera pose')
unreal.log('[GNLog] DONE')