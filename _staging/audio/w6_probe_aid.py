"""W6 - probe AssetImportData's real property names (the previous attempt guessed them)."""
import unreal


def P(*a):
    print("[W6]", *a, flush=True)


a = unreal.EditorAssetLibrary.load_asset("/Game/Audio/SFX/Bucket_Drop.Bucket_Drop")
aid = a.get_editor_property("asset_import_data")
P("asset_import_data = %r  type=%s" % (aid, type(aid)))
P("")
P("=== dir() ===")
P(", ".join(sorted(n for n in dir(aid) if not n.startswith("__"))))
P("")
P("=== every readable property ===")
for n in sorted(dir(aid)):
    if n.startswith("__"):
        continue
    try:
        v = aid.get_editor_property(n)
        sv = str(v)
        if len(sv) > 200:
            sv = sv[:200] + "..."
        P("  OK  %-28s = %s" % (n, sv))
    except Exception:
        pass