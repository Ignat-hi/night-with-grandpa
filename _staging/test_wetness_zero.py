# SINGLE-VARIABLE TEST: is the blotchy sheen the Wetness parameter?
#
# Context: the artifact I had been calling "speckle" is a LOW-FREQUENCY blotchy SPECULAR sheen,
# not high-frequency speckle. Attenuating the normal by 0.35 moved a Laplacian (high-frequency)
# metric by 1.4% - i.e. nothing - because the artifact was never high-frequency to begin with.
# The render then showed the walls reading as damp/wet, and M_Home_Walls carries Wetness=0.70
# while M_Home_Ceiling carries Wetness=0.0. That is the variable under test.
#
# M_Home_Walls: 0.70 -> 0.0 ONLY. Nothing else in either graph is touched.
# Build + recompile + save in ONE process. Verify in a fresh one.
import unreal
LIB = unreal.MaterialEditingLibrary

TARGET = '/Game/Art/LevelMats/M_Home_Walls'

mat = unreal.load_asset(TARGET)
unreal.log('[GNLog] Wetness test on M_Home_Walls')

for e in LIB.get_material_expressions(mat):
    if 'ScalarParameter' not in type(e).__name__:
        continue
    try:
        nm = str(e.get_editor_property('parameter_name'))
    except Exception:
        continue
    if nm != 'Wetness':
        continue
    before = e.get_editor_property('default_value')
    e.set_editor_property('default_value', 0.0)
    after = e.get_editor_property('default_value')
    unreal.log('[GNLog]   Wetness %.4f -> %.4f' % (before, after))

LIB.recompile_material(mat)
mat.modify()
ok = unreal.EditorAssetLibrary.save_asset(TARGET, only_if_is_dirty=False)
unreal.log('[GNLog]   recompiled, saved=%s' % ok)

# confirm from the in-memory graph what the value now reads
for e in LIB.get_material_expressions(mat):
    try:
        if str(e.get_editor_property('parameter_name')) == 'Wetness':
            unreal.log('[GNLog]   in-memory readback: Wetness=%.4f'
                       % e.get_editor_property('default_value'))
    except Exception:
        pass
unreal.log('[GNLog] WETNESS TEST DONE')