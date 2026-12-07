"""JOB 2 premise check, LIVE. The mount plan's finding 3 says 7 housing BASES are inside
a wall AABB. That came from the same census whose lamp rows proved wrong for rotation
AND for AABB, so it is re-measured here before any surgery.

If a 700 cm upright lamp really stands at the wall line, it is a visible defect
(a post through a 2.2 m wall) and JOB 2 is warranted. If not, JOB 2 is surgery on a
defect that does not exist and the honest answer is to leave the lamps alone.
"""
import sys, json
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP
SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
L = "/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel."
m = MCP(); m.connect()
def txt(r): return r["result"]["content"][0]["text"]
def rv(r): return json.loads(txt(r)).get("returnValue")

def find(l):
    h = rv(m.call(SCENE, "find_actors", {"name": l, "tag": "", "collision_channels": []}))
    assert len(h) == 1, (l, h)
    return h[0]["refPath"]
def xf(r): return rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": r}}))
def bn(r): return rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref_}})) if False else \
    rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": r}}))

WALLS = ["ParkWall_N0", "ParkWall_N2", "ParkWall_N4", "ParkWall_S0",
         "ParkWall_S3", "ParkWall_W2", "ParkWall_E2"]
LAMP_FOR = {"ParkWall_N0": 5, "ParkWall_N2": 6, "ParkWall_N4": 7,
            "ParkWall_S0": 8, "ParkWall_S3": 9, "ParkWall_W2": 10, "ParkWall_E2": 11}

rows = []
print("%-14s %-13s %-13s %-24s %-24s %s" %
      ("wall", "lamp", "lamp base XY", "wall AABB xy", "lamp AABB xy", "base inside?"))
for w in WALLS:
    wr = find(w); wb = bn(wr)
    i = LAMP_FOR[w]
    lr = find("AAA_Lamp_%02d" % i); lx = xf(lr); lb = bn(lr)
    lx0, ly0, lz0 = lx["location"]["x"], lx["location"]["y"], lx["location"]["z"]
    # base test: the actor ORIGIN (z=0), which is where the post meets the ground
    inside = (wb["min"]["x"] <= lx0 <= wb["max"]["x"]) and (wb["min"]["y"] <= ly0 <= wb["max"]["y"])
    # also: does the wall solid intersect the lamp's own AABB in 3D?
    ov = not (lb["max"]["x"] <= wb["min"]["x"] or lb["min"]["x"] >= wb["max"]["x"] or
              lb["max"]["y"] <= wb["min"]["y"] or lb["min"]["y"] >= wb["max"]["y"] or
              lb["max"]["z"] <= wb["min"]["z"] or lb["min"]["z"] >= wb["max"]["z"])
    print("%-14s %-13s (%7.1f,%7.1f) x[%8.1f..%8.1f] x[%8.1f..%8.1f]  origin=%s  AABB3D_overlap=%s"
          % (w, "AAA_Lamp_%02d" % i, lx0, ly0,
             wb["min"]["x"], wb["max"]["x"], wb["min"]["y"], wb["max"]["y"],
             inside, ov))
    rows.append({"wall": w, "lamp": "AAA_Lamp_%02d" % i, "lamp_xy": [lx0, ly0],
                 "wall_aabb": [wb["min"]["x"], wb["min"]["y"], wb["min"]["z"],
                               wb["max"]["x"], wb["max"]["y"], wb["max"]["z"]],
                 "lamp_aabb": [lb["min"]["x"], lb["min"]["y"], lb["min"]["z"],
                               lb["max"]["x"], lb["max"]["y"], lb["max"]["z"]],
                 "origin_inside_xy": inside, "aabb3d_overlap": ov})

n_in = sum(1 for r in rows if r["origin_inside_xy"])
n_ov = sum(1 for r in rows if r["aabb3d_overlap"])
print("\norigin inside wall XY: %d of 7      AABB 3D overlap with wall: %d of 7" % (n_in, n_ov))
json.dump(rows, open(r"E:\GNight\_staging\w17_job2_premise.json", "w"), indent=1)