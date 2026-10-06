"""W6 - find a working way to get the embedded PCM out of a SoundWave."""
import unreal


def P(*a):
    print("[W6]", *a, flush=True)


tools = unreal.AssetToolsHelpers.get_asset_tools()
P("=== export_assets doc ===")
P(str(tools.export_assets.__doc__))
P("")
P("=== export-ish members on AssetTools ===")
for n in sorted(dir(tools)):
    if "export" in n.lower():
        P("   %s" % n)

P("")
P("=== exporter / format classes ===")
for n in sorted(dir(unreal)):
    if any(k in n.lower() for k in ("export", "wave", "sound")):
        P("   unreal.%s" % n)

P("")
P("=== SoundWave data-ish members ===")
a = unreal.EditorAssetLibrary.load_asset("/Game/Audio/SFX/Bucket_Drop.Bucket_Drop")
P("   type(obj) = %s" % type(a))
for n in sorted(dir(a)):
    if any(k in n.lower() for k in ("raw", "sample", "data", "pcm", "import")):
        P("   a.%s" % n)
for k in ("raw_sample_data", "raw_sample_data_trailer", "sample_rate",
          "num_channels", "duration", "total_samples", "asset_import_data",
          "use_bink_audio", "virtualization_mode"):
    try:
        v = a.get_editor_property(k)
        sv = str(v)
        P("   OK  %-28s = %s" % (k, sv[:60]))
    except Exception as e:
        P("   --  %-28s   %s" % (k, str(e)[:60]))

P("")
P("=== does a Scratch/SoundFactory re-import give us anything? ===")
P("   SoundFactory: %s" % hasattr(unreal, "SoundFactory"))
P("   AssetToolsHelpers.get_asset_tools().import_asset_tasks ok")

P("")
P("=== EditorAssetLibrary export-ish ===")
for n in sorted(dir(unreal.EditorAssetLibrary)):
    if any(k in n.lower() for k in ("export", "save")):
        P("   EditorAssetLibrary.%s" % n)