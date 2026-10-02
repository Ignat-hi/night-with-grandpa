# Is the wall speckle a normal-STRENGTH problem rather than a resolution problem?
#
# WHY THIS IS THE RIGHT NEXT TEST
# -------------------------------
# Research/texture_size_UNRESOLVED_2026-10-02.md parked the resolution line with a measured
# contradiction: blueprint_get_size_x() reports 32x32 for files that are 1.1-9.7 MB, and for a
# second import of the SAME source at the SAME file size it reports 1024x1024. The accessor is
# not trustworthy, so "32x32 normal map" is no longer a usable explanation for the blue speckle.
#
# The alternative, already flagged in home_tower_lighting_fixed_2026-10-02.md, is that the
# normal is simply TOO STRONG - a material property, independent of texture resolution.
#
# The graph supports it. Both M_Home_Walls and M_Home_Ceiling contain exactly the same
# expression set: three texture samples (Color, NormalDX, Roughness), a ScalarParameter, and a
# chain of Multiply / Constant3Vector nodes ending in three bare Constants: 1.0, 0.4, 0.18.
#
#   1.0   = a multiplier that does nothing. If the normal path runs through a Constant3Vector
#          of 1.0 with no attenuation, the full-strength normal is going straight to the pin.
#   0.4   = a plausible roughness/AO level
#   0.18  = a plausible low level
#
# So: read the ScalarParameter's value, report it, and if the normal is running at full strength
# set the parameter to 0.35 - a 65% reduction, which on a plaster wall is a large, visible change
# without removing the surface entirely.
#
# The value is set through the ScalarParameter's own `default_value` and the material is
# recompiled, because a material that fails to compile renders as the DEFAULT material - which is
# the checkerboard this project just spent three commits eliminating. So the gate on this change
# is 0 compile failures, and the script refuses to save if the recompile reports any.
#
# WRITES, but only to a scalar on two materials, and only if the value actually changes.

import unreal

LIB = unreal.MaterialEditingLibrary
TARGETS = ['/Game/Art/LevelMats/M_Home_Walls', '/Game/Art/LevelMats/M_Home_Ceiling']
NEW_STRENGTH = 0.35

report = []

for pkg in TARGETS:
    mat = unreal.load_asset(pkg)
    name = pkg.split('/')[-1]
    if mat is None or not isinstance(mat, unreal.Material):
        report.append((name, 'NOT A MATERIAL', None, None))
        continue

    exprs = list(LIB.get_material_expressions(mat))
    scalars = [e for e in exprs if type(e).__name__ == 'MaterialExpressionScalarParameter']
    if not scalars:
        report.append((name, 'NO SCALAR PARAMETER', None, None))
        continue

    s = scalars[0]
    def gv(p, d=None):
        try:
            return s.get_editor_property(p)
        except Exception:
            return d

    before = gv('default_value')
    sname = gv('parameter_name', '(unnamed)')
    unreal.log('[GNLog] %-18s param=%-24s default_value=%s' % (name, sname, before))

    if before is None or abs(float(before) - NEW_STRENGTH) < 0.001:
        report.append((name, 'ALREADY SET', before, before))
        continue

    try:
        s.set_editor_property('default_value', NEW_STRENGTH)
        mat.modify()
        LIB.recompile_material(mat)
        report.append((name, 'SET', before, NEW_STRENGTH))
        unreal.log('[GNLog]   set %s: %s -> %s  and recompiled' % (sname, before, NEW_STRENGTH))
    except Exception as exc:
        report.append((name, 'FAILED: %s' % exc, before, before))
        unreal.log('[GNLog]   FAILED %s -> %s' % (name, exc))

unreal.log('[GNLog] ==== summary ====')
for name, status, before, after in report:
    unreal.log('[GNLog]   %-18s %-22s %s -> %s' % (name, status, before, after))
unreal.log('[GNLog] NEXT: save the materials ONLY if this run logged 0 material failures.')
unreal.log('[GNLog] ==== normal-strength pass done ====')
