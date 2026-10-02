# Revert the normal attenuation; keep the Wetness fix.
#
# Why revert: GN_NORMAL_STRENGTH was added to test "the normal is too strong". That hypothesis is
# now REFUTED - attenuating the normal moved a high-frequency metric by 1.4% and changed nothing
# visible, because the artifact was never high-frequency to begin with. It was a low-frequency
# blotchy SPECULAR sheen, and the cause was the Wetness scalar at 0.70.
#
# A change justified by a refuted hypothesis is not a neutral leftover. It flattens the wall by
# 65% for no measured benefit, so it goes back out. One change, one reason, both verified.
#
# The nodes are found BY NAME, not by position, and only if they carry the label this script
# wrote - so a legitimately authored node can never be deleted by accident.
import unreal
LIB = unreal.MaterialEditingLibrary

TARGETS = ['/Game/Art/LevelMats/M_Home_Walls', '/Game/Art/LevelMats/M_Home_Ceiling']
LABEL = 'GN_NORMAL_STRENGTH'

for pkg in TARGETS:
    mat = unreal.load_asset(pkg)
    n = pkg.split('/')[-1]
    before = len(LIB.get_material_expressions(mat))
    victims = []
    for e in LIB.get_material_expressions(mat):
        try:
            if LABEL in str(e.get_editor_property('desc')):
                victims.append(e)
        except Exception:
            pass
    for e in victims:
        LIB.delete_material_expression(mat, e)
    after = len(LIB.get_material_expressions(mat))
    LIB.recompile_material(mat)
    mat.modify()
    ok = unreal.EditorAssetLibrary.save_asset(pkg, only_if_is_dirty=False)
    unreal.log('[GNLog] %-18s %d -> %d (removed %d) saved=%s'
               % (n, before, after, len(victims), ok))
    for e in LIB.get_material_expressions(mat):
        try:
            if str(e.get_editor_property('parameter_name')) == 'Wetness':
                unreal.log('[GNLog] %-18s Wetness now %.4f' % (n, e.get_editor_property('default_value')))
        except Exception:
            pass
unreal.log('[GNLog] REVERT DONE')