"""W94 skdump: dump the NEW skeleton's full reference pose (locals) to JSON.
One-shot -ExecutePythonScript (no tick, no rendering)."""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w94_skel.json"
skel = unreal.EditorAssetLibrary.load_asset("/Game/GN_Character/GN_Grandpa_Skeleton")
print("[w94sk] skel=%s" % (skel.get_path_name() if skel else None))
rp = skel.get_reference_pose()
names = [str(x) for x in rp.get_bone_names()]
out = {"bones": []}
for bn in names:
    ref = rp.get_ref_bone_pose(bn)
    t = ref.translation
    # rotation: try common accessor spellings
    rot = None
    for attr in ("rotation", "rotator"):
        if hasattr(ref, attr):
            q = getattr(ref, attr)
            try:
                rot = q.rotator()
            except Exception:
                rot = None
            break
    out["bones"].append({
        "name": bn,
        "translation": [t.x, t.y, t.z],
        "rotation": ([rot.pitch, rot.yaw, rot.roll] if rot is not None else None),
        "scale": [ref.scale3d.x, ref.scale3d.y, ref.scale3d.z] if hasattr(ref, "scale3d") else None,
        "parent": ref.parent_index if hasattr(ref, "parent_index") else None,
    })
    print("[w94sk] %s t=[%.3f, %.3f, %.3f] r=%s s=%s" % (
        bn, t.x, t.y, t.z,
        ("[%.3f, %.3f, %.3f]" % (rot.pitch, rot.yaw, rot.roll)) if rot else "n/a",
        [round(v, 3) for v in (ref.scale3d.x, ref.scale3d.y, ref.scale3d.z)] if hasattr(ref, "scale3d") else "n/a"))
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1)
print("[w94sk] wrote %s bones=%d" % (OUT, len(names)))
