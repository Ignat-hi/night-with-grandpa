# READ-ONLY: reconcile the reported size against the real platform data, and find the cap.
#
# THE CONTRADICTION THIS RESOLVES
# -------------------------------
# Research/reingest_attempt2_FAILED_2026-10-02.md recorded two facts that do not fit together:
#
#   1. right after a re-import, the SAME process reads  T_Asphalt033_NormalDX  1024x1024  OK
#   2. the next clean boot reads                                32x32
#
# and the .uasset is 2 224 930 bytes, which is far too large for a real 32x32 texture with a
# full mip chain (a few KB). So either the size accessor is not reporting platform data, or the
# file holds a chain the accessor is not describing.
#
# WHAT TO READ, AND WHY EACH ONE
# ------------------------------
#   blueprint_get_size_x/y  - what the census has been trusting
#   get_resource_size_xy    - a second accessor, same question asked differently
#   LODGroup + its MaxTextureSize - the cap the import task's flags do NOT clear
#   TextureGroup settings   - irrelevant while mip_gen_settings is TMGS_FromTextureGroup?
#                             EVERY one of these textures has lod_group TEXTUREGROUP_WORLD_NORMAL_MAP
#
# The LODGroup is the prime suspect: `replace_existing_settings=True` clears the IMPORT TASK's
# stored settings, and a texture whose MaxTextureSize lives on the GROUP is not affected by that
# flag at all.
#
# READ-ONLY. It writes nothing, because a probe that writes cannot describe the state it found.

import unreal

TARGETS = [
    '/Game/Art/LevelMats/T/Asphalt033/T_Asphalt033_NormalDX',      # reported 32x32 fresh
    '/Game/Art/LevelMats/T/PaintedPlaster017/T_PaintedPlaster017_NormalDX',
    '/Game/Art/AC_Concrete002/T_Concrete002_Normal',                # KNOWN GOOD, control
    '/Game/Art/LevelMats/T_Fabric031_NormalDX',                     # largest .uasset on disk
]

unreal.log('[GNLog] ==== size reconciliation (READ ONLY) ====')

for pkg in TARGETS:
    t = unreal.load_asset(pkg)
    name = pkg.split('/')[-1]
    if t is None or not isinstance(t, unreal.Texture2D):
        unreal.log('[GNLog] %s -> MISSING or not Texture2D' % name)
        continue

    def call(obj, attr, *a):
        """Accessors are probed, not assumed: get_resource_size_x/y do not exist on Texture2D
        in 5.8 and calling one unguarded took the whole probe down on line 53 before it
        printed a single reading."""
        fn = getattr(obj, attr, None)
        if fn is None:
            return 'NO SUCH ACCESSOR'
        try:
            return fn(*a)
        except Exception as exc:
            return 'ERR(%s)' % str(exc)[:44]

    def g(fn, *a):
        try:
            return fn(*a)
        except Exception as exc:
            return 'ERR(%s)' % str(exc)[:40]

    bp = '%s x %s' % (g(t.blueprint_get_size_x), g(t.blueprint_get_size_y))
    # String concatenation, not %d: the probe returns SENTINELS like 'NO SUCH ACCESSOR'
    # when an accessor is absent, and %d raises "a real number is required, not str" on one.
    rs = '%s x %s' % (call(t, 'get_resource_size_x'), call(t, 'get_resource_size_y'))

    lod = str(g(t.get_editor_property, 'lod_group'))
    mipgen = str(g(t.get_editor_property, 'mip_gen_settings'))

    unreal.log('[GNLog] --- %s ---' % name)
    unreal.log('[GNLog]     blueprint_get_size   : %s' % bp)
    unreal.log('[GNLog]     get_resource_size     : %s' % rs)
    unreal.log('[GNLog]     lod_group             : %s' % lod)
    unreal.log('[GNLog]     mip_gen_settings      : %s' % mipgen)

    # The GROUP is where MaxTextureSize lives when the texture defers to it.
    grp = None
    try:
        grp = t.get_editor_property('texture_group')
    except Exception:
        pass
    if grp is None:
        # 5.8 may not expose texture_group; try to load the group asset by its name.
        try:
            grp = unreal.load_asset('/Engine/EngineResources/TextureGroups/' + lod.split('_')[-1])
        except Exception:
            grp = None
    if grp is not None:
        for prop in ('max_texture_size', 'srgb', 'compression_settings', 'min_lod_size'):
            try:
                v = grp.get_editor_property(prop)
                if hasattr(v, 'value'):
                    v = v.value
                unreal.log('[GNLog]     GROUP %-22s %s' % (prop, v))
            except Exception:
                pass
    else:
        unreal.log('[GNLog]     GROUP <not resolvable from Python>')

    # PlatformData is the ground truth for what is actually stored.
    try:
        pd = t.get_editor_property('platform_data')
        unreal.log('[GNLog]     platform_data        : %s' % type(pd).__name__)
        try:
            mips = pd.get_editor_property('mips')
            unreal.log('[GNLog]     mip count            : %s' % len(mips))
            if len(mips):
                m0 = mips[0]
                for p in ('size_x', 'size_y'):
                    try:
                        unreal.log('[GNLog]     mip0.%-15s : %s' % (p, m0.get_editor_property(p)))
                    except Exception:
                        pass
        except Exception as exc:
            unreal.log('[GNLog]     mips unreadable: %s' % str(exc)[:60])
    except Exception as exc:
        unreal.log('[GNLog]     platform_data unreadable: %s' % str(exc)[:60])

    try:
        unreal.log('[GNLog]     get_resource_size_bytes: %s' % t.get_resource_size_bytes(t, True))
    except Exception as exc:
        unreal.log('[GNLog]     get_resource_size_bytes: ERR %s' % str(exc)[:50])

unreal.log('[GNLog] ==== reconciliation done ====')
unreal.log('[GNLog] IF lod_group carries a max_texture_size smaller than 1024, THAT is the cap')
unreal.log('[GNLog] and the fix is the GROUP, not the import task.')