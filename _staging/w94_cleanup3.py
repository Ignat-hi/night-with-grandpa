"""W94 cleanup3: delete the two remaining broken anim packages, then fresh-import."""
import io
import json
import sys
import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

LIVE = "/Game/GN_Character"
for name in ("GN_Grandpa_Anim_GN_Endo_GN_Idle", "GN_Grandpa_Anim_GN_Endo_GN_Walk"):
    p = LIVE + "/" + name
    a = unreal.EditorAssetLibrary.load_asset(p)
    if a is not None:
        print("deleting broken", p, "->", unreal.EditorAssetLibrary.delete_asset(p))
    else:
        print("already missing:", p)
remaining = [str(x) for x in unreal.EditorAssetLibrary.list_assets(LIVE, False, False) if "GN_Grandpa_Anim" in str(x)]
print("remaining anims:", json.dumps(remaining))
