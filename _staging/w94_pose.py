"""W94 print: dump the imported FIXED skeleton's ref pose, node by node."""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w94_fixed_pose.json"
DEST = "/Game/TempW94"
SKEL = "/Game/TempW94/Probe94_FIXED_defaults_Skeleton.Probe94_FIXED_defaults_Skeleton"

EAD = unreal.EditorAssetLibrary
skel = EAD.load_asset(SKEL)
if skel is None:
    raise SystemExit("skeleton not loadable")
rp = skel.get_reference_pose()
names = [str(x) for x in rp.get_bone_names()]
rows = {}
for bn in names:
    ref = rp.get_ref_bone_pose(bn)
    sc = ref.scale3d if hasattr(ref, "scale3d") else ref.scale
    rot = ref.rotation.rotator()
    rows[bn] = {
        "t": [ref.translation.x, ref.translation.y, ref.translation.z],
        "s": [sc.x, sc.y, sc.z],
        "r": [rot.roll, rot.pitch, rot.yaw],
    }
print("bone count:", len(names))
bad = {k: v["s"] for k, v in rows.items() if any(abs(c - 1.0) > 1e-3 for c in v["s"])}
print("bad_scales:", json.dumps(bad))
for bn in ["GN_Endo", "root", "pelvis", "spine_02"]:
    if bn in rows:
        v = rows[bn]
        print("  %-12s t=(%10.4f,%10.4f,%10.4f) s=(%10.4f,%10.4f,%10.4f) r=(%8.2f,%8.2f,%8.2f)" % (
            bn, v["t"][0], v["t"][1], v["t"][2], v["s"][0], v["s"][1], v["s"][2],
            v["r"][0], v["r"][1], v["r"][2]))
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(rows, fh, indent=1)
print("wrote", OUT)
