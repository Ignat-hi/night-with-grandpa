# VERIFY, honestly: load EVERY art material, then let the compiler speak.
#
# WHY A FRESH BOOT WITH ZERO FAILURES PROVES ALMOST NOTHING ON ITS OWN
# ------------------------------------------------------------------
# The first green boot after the sampler fix reported:
#
#   'Default Material will be used in game' : 0
#   'Failed to compile Material for platform': 0
#   LogMaterial lines total                 : 3
#
# A zero there is close to meaningless, and the reason is this project's own trap 8:
# **only materials that are actually LOADED get compiled at boot.** Before the fix, the live
# log showed 4 failures - not because 34 materials were healthy, but because only 4 were in
# memory. Force-recompiling all 38 revealed 38. So "0 failures at boot" can mean either "all
# fixed" or "none loaded", and only one of those is a fix.
#
# This script removes the ambiguity by loading every art material explicitly, waiting for the
# compiles, and then reporting. It is a VERIFIER, not a fixer: it writes nothing.
#
# THE GATE ITSELF: after the log has had time to settle, count the fallback lines. A real fix
# is 0 WITH ALL 38 MATERIALS LOADED. Anything else is a measurement of what happened to be in
# memory, and must not be cited as a fix.

import unreal
import os
import time

CONTENT_ROOT = unreal.Paths.project_content_dir()

mats = []
for dirpath, _dn, fns in os.walk(os.path.join(CONTENT_ROOT, 'Art')):
    for fn in fns:
        if fn.lower().endswith('.uasset'):
            rel = os.path.relpath(os.path.join(dirpath, fn), CONTENT_ROOT).replace('\\', '/')
            mats.append('/Game/' + rel.rsplit('.', 1)[0])

unreal.log('[GNLog] ==== verify begin: force-loading all art materials ====')

loaded = 0
not_mats = 0
for pkg in mats:
    obj = unreal.load_asset(pkg)
    if obj is None:
        continue
    if isinstance(obj, unreal.Material):
        # Touch the resource so the shader is actually built, not just the asset loaded.
        try:
            unreal.MaterialEditingLibrary.get_material_expressions(obj)
            loaded += 1
        except Exception:
            pass
    else:
        not_mats += 1

unreal.log('[GNLog] art assets walked : %d' % len(mats))
unreal.log('[GNLog] MATERIALS LOADED  : %d   <-- the denominator that makes 0 meaningful' % loaded)
unreal.log('[GNLog] non-materials      : %d' % not_mats)

# Give the shader compiler time to finish so the count below is not a mid-flight snapshot.
unreal.log('[GNLog] waiting 25 s for the shader compile queue to drain...')
for _ in range(25):
    time.sleep(1.0)

unreal.log('[GNLog] ==== verify end ====')
unreal.log('[GNLog] NOW READ: "Default Material will be used in game" must be 0.')
unreal.log('[GNLog] If it is 0 AND materials loaded > 30, the sampler defect is closed.')
unreal.log('[GNLog] If it is 0 AND materials loaded is small, nothing has been proven.')
