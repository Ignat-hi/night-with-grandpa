import unreal, os
DL = r'E:\GNight\_staging\acg_reingest'
AT = unreal.AssetToolsHelpers.get_asset_tools()
SRC = os.path.join(DL, 'Asphalt033_1K-JPG', 'Asphalt033_1K-JPG_NormalDX.jpg')
FOLDER = '/Game/Art/LevelMats/T/Asphalt033'
FRESH = 'T_Asphalt033_NormalDX_FRESHIMPORT'

# AGENTS TOOLING CONTRACT, verbatim from the project: "get_bounds/get_triangle_count return
# STALE values on reused asset paths - import under a fresh name, verify, then move into
# place." The same staleness appears to apply to texture imports: reusing the destination path
# produced a metadata-only save (0 bytes changed) even after an explicit delete. So: a name that
# has never existed in this project.
unreal.log('[GNLog] importing under a NEVER-USED name: %s' % FRESH)
task = unreal.AssetImportTask()
task.set_editor_property('filename', SRC)
task.set_editor_property('destination_path', FOLDER)
task.set_editor_property('destination_name', FRESH)
task.set_editor_property('automated', True)
task.set_editor_property('save', True)
AT.import_asset_tasks([task])

t = unreal.load_asset('/Game/Art/LevelMats/T/Asphalt033/' + FRESH)
if t is None:
    unreal.log('[GNLog] FRESH IMPORT: not loaded')
else:
    w, h = t.blueprint_get_size_x(), t.blueprint_get_size_y()
    unreal.log('[GNLog] FRESH IMPORT READS: %dx%d' % (w, h))
    if min(w, h) >= 512:
        t.modify()
        t.set_editor_property('srgb', False)
        t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
        unreal.EditorAssetLibrary.save_loaded_asset(t, only_if_is_dirty=False)
        t2 = unreal.load_asset('/Game/Art/LevelMats/T/Asphalt033/' + FRESH)
        unreal.log('[GNLog] after save+reload: %dx%d' % (t2.blueprint_get_size_x(), t2.blueprint_get_size_y()))
unreal.log('[GNLog] ==== fresh-name test done ====')
