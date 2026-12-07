"""w95_mesh_cmp.py -- is 325 cm the shipped Grandpa, or a w94 regression?

WHY: the SKM probe measured GN_Grandpa_v43 at 325.1 cm tall (box extent z
162.554x2). The FBX it came from is authored for a 187.6 cm figure. This prints
the bounds of every Grandpa mesh in the project so the sizes can be compared
against each other instead of against a memory.
"""

import unreal
import json

OUT = r"E:/GNight/_staging/w95_mesh_cmp.json"
R = {}


def bounds(path):
    try:
        a = unreal.load_asset(path)
        if a is None:
            return {"path": path, "missing": True}
        b = a.get_bounds()
        return {"path": path,
                "origin": [round(b.origin.x, 2), round(b.origin.y, 2), round(b.origin.z, 2)],
                "extent": [round(b.box_extent.x, 2), round(b.box_extent.y, 2),
                           round(b.box_extent.z, 2)],
                "height_cm": round(b.box_extent.z * 2.0, 1),
                "sphere_radius": round(b.sphere_radius, 2)}
    except Exception as e:
        return {"path": path, "error": str(e)[:200]}


for p in ("/Game/GN_Character/GN_Grandpa.GN_Grandpa",
          "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"):
    R[p] = bounds(p)

# Every skeletal mesh under the character folder, so nothing is assumed absent.
try:
    names = unreal.EditorAssetLibrary.list_assets("/Game/GN_Character", True, False) or []
    R["assets"] = [str(n) for n in names]
except Exception as e:
    R["list_error"] = str(e)[:200]

with open(OUT, "w") as fh:
    fh.write(json.dumps(R, indent=1, default=str))
unreal.log("[W95CMP] wrote " + OUT)
for k, v in R.items():
    unreal.log("[W95CMP] %s = %s" % (k, v))
