import unreal, os
DL = r'E:\GNight\_staging\acg_reingest'
AT = unreal.AssetToolsHelpers.get_asset_tools()
PKG = '/Game/Art/LevelMats/T/Asphalt033/T_Asphalt033_NormalDX'
SRC = os.path.join(DL, 'Asphalt033_1K-JPG', 'Asphalt033_1K-JPG_NormalDX.jpg')
FOLDER = PKG.rsplit('/', 1)[0]
NAME = PKG.split('/')[-1]
unreal.log('[GNLog] source exists: %s (%d bytes)' % (os.path.exists(SRC), os.path.getsize(SRC)))

# THE HYPOTHESIS: replace_existing=True reuses the in-memory UTexture, and the mip data is
# never regenerated because the asset object already exists. Deleting first forces a NEW asset.
t0 = unreal.load_asset(PKG)
unreal.log('[GNLog] before   : %dx%d' % (t0.blueprint_get_size_x(), t0.blueprint_get_size_y()))

unreal.log('[GNLog] deleting the existing asset so nothing can be reused in memory...')
if not unreal.EditorAssetLibrary.delete_asset(PKG):
    unreal.log('[GNLog] DELETE FAILED')
else:
    unreal.log('[GNLog] deleted. re-load should now be None: %s' % (unreal.load_asset(PKG) is None))

task = unreal.AssetImportTask()
task.set_editor_property('filename', SRC)
task.set_editor_property('destination_path', FOLDER)
task.set_editor_property('destination_name', NAME)
task.set_editor_property('automated', True)
task.set_editor_property('save', True)
AT.import_asset_tasks([task])

t1 = unreal.load_asset(PKG)
if t1 is None:
    unreal.log('[GNLog] AFTER DELETE+IMPORT: not loaded')
else:
    w, h = t1.blueprint_get_size_x(), t1.blueprint_get_size_y()
    unreal.log('[GNLog] after    : %dx%d' % (w, h))
    # restore the sampler contract the material depends on
    try:
        t1.modify()
        t1.set_editor_property('srgb', False)
        t1.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
        unreal.EditorAssetLibrary.save_loaded_asset(t1, only_if_is_dirty=False)
        unreal.log('[GNLog] sampler restored: srgb=False TC_NORMALMAP')
    except Exception as exc:
        unreal.log('[GNLog] sampler restore failed: %s' % exc)
    t2 = unreal.load_asset(PKG)
    unreal.log('[GNLog] reloaded : %dx%d' % (t2.blueprint_get_size_x(), t2.blueprint_get_size_y()))
unreal.log('[GNLog] ==== delete-first test done ====')
