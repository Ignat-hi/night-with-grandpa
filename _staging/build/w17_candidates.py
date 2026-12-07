"""JOB 4 step 2: pick a clear destination for AAA_ApronTree_07 BEFORE moving it.

Same instrument as the blocker query: find_actors(bounds=box, channels=[WorldStatic]).
For each candidate I test the volume the tree itself would occupy plus margin, so
the new spot is proven empty rather than assumed. The tree is NOT moved by this
script -- it only reports which candidates are clear.
"""
import sys, json, math
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
L = "/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel."
m = MCP(); m.connect()


def txt(r): return r["result"]["content"][0]["text"]
def hits(bx):
    box = {"min": bx[0], "max": bx[1], "isValid": True}
    r = m.call(SCENE, "find_actors", {"name": "", "tag": "",
                                     "collision_channels": ["ObjectTypeQuery1"],
                                     "bounds": box})
    v = json.loads(txt(r)).get("returnValue") or []
    return [h["refPath"].split(":")[-1] for h in v]


SPAN_X, SPAN_Y, SPAN_Z = 380.0, 190.0, 350.0   # half-extents + margin around the origin


def test(x, y):
    box = ({"x": x - SPAN_X, "y": y - SPAN_Y, "z": 0.0},
           {"x": x + SPAN_X, "y": y + SPAN_Y, "z": SPAN_Z})
    return hits(box)


# candidates: keep it on the apron, push it clear of the (2100,-2100) marker.
CANDS = [
    (2112.0, -2095.0, "CURRENT (the blocker)"),
    (2400.0, -1900.0, "+x +y"),
    (1750.0, -1900.0, "-x +y"),
    (2400.0, -2350.0, "+x -y"),
    (1750.0, -2350.0, "-x -y"),
    (2600.0, -2100.0, "+x"),
    (1600.0, -2100.0, "-x"),
    (2112.0, -2600.0, "-y"),
    (2112.0, -1650.0, "+y"),
    (3000.0, -2100.0, "far +x"),
]
res = {}
print("%-28s %-8s %s" % ("candidate", "clear?", "WorldStatic hits"))
for x, y, note in CANDS:
    h = test(x, y)
    res["%g_%g" % (x, y)] = {"note": note, "hits": h, "clear": len(h) == 0}
    print("%-28s %-8s %s" % ("(%g, %g) %s" % (x, y, note),
                             "YES" if not h else "no", h))

# and confirm the marker box itself is still blocked right now (positive control)
mk = ({"x": 2066.0, "y": -2134.0, "z": 118.0}, {"x": 2134.0, "y": -2066.0, "z": 282.0})
print("\nPOSITIVE CONTROL -- capsule box at PlayerStart_0 right now:", hits(mk))
json.dump(res, open(r"E:\GNight\_staging\w17_candidates.json", "w"), indent=1)