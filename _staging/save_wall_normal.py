# Save the two materials whose graphs now carry GN_NORMAL_STRENGTH.
# Save is a SEPARATE step on purpose: it only happens after the compile gate passed in a prior run.
import unreal
for pkg in ['/Game/Art/LevelMats/M_Home_Walls', '/Game/Art/LevelMats/M_Home_Ceiling']:
    mat = unreal.load_asset(pkg)
    n = pkg.split('/')[-1]
    if mat is None:
        unreal.log('[GNLog] SAVE %s -> asset not found' % n)
        continue
    try:
        ok = unreal.EditorAssetLibrary.save_asset(pkg, only_if_is_dirty=False)
        unreal.log('[GNLog] SAVE %-18s -> %s' % (n, ok))
    except Exception as exc:
        unreal.log('[GNLog] SAVE %-18s -> FAILED %s' % (n, exc))
unreal.log('[GNLog] SAVE DONE')