"""W6 - probe the REAL SoundWave property names in 5.8 Python.

Lesson from the previous probe: hasattr() on the CLASS is NOT a valid test for whether
get_editor_property() works - sound_group reported False and yet get_editor_property
returned a real SoundGroup. So probe with dir() + an actual get_editor_property call.
"""
import unreal


def P(*a):
    print("[W6]", *a, flush=True)


a = unreal.EditorAssetLibrary.load_asset("/Game/Audio/SFX/Bucket_Drop.Bucket_Drop")
b = unreal.EditorAssetLibrary.load_asset("/Game/Audio/Music/MUS_Chase_1.MUS_Chase_1")
P("loaded:", a.get_class().get_name(), b.get_class().get_name())

names = sorted(set(n for n in dir(a) if not n.startswith("__")))
P("=== dir() entries that look like settings (%d total) ===" % len(names))
CAND = ["volume", "pitch", "sound_group", "sound_group_object", "submix_sends",
        "attenuation_settings", "b_looping", "looping", "looping_mode",
        "sound_class_object", "b_enable_compression", "compression_quality",
        "b_allow_mid_pool_caching", "b_is_music", "override_sound_class_object",
        "duration", "num_channels", "sample_rate", "b_procedural",
        "sound_wave_settings", "channel_mixes", "b_may_differ_processing_for_speakers"]
for n in CAND:
    try:
        v = a.get_editor_property(n)
        s = str(v)
        if len(s) > 70:
            s = s[:70] + "..."
        P("  OK   %-34s = %s" % (n, s))
    except Exception as e:
        P("  FAIL %-34s   %s" % (n, str(e)[:80]))

P("")
P("=== full dir() of the instance (first 200) ===")
P(", ".join(names[:200]))

P("")
P("=== SoundGroup / SoundClass asset names ===")
for n in ("Master", "SFX", "Music", "Default", "Unset"):
    p = "/Game/Audio/SoundGroups/%s" % n
    P("  %-40s exists=%s" % (p, unreal.EditorAssetLibrary.does_asset_exist(p)))
P("  list /Game/Audio recursively:")
for x in unreal.EditorAssetLibrary.list_assets("/Game/Audio", recursive=True, include_folder=False):
    if "SoundGroup" in x or "SoundClass" in x:
        P("    %s" % x)