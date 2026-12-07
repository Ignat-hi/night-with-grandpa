"""W17 JOB 4: what overlaps the pawn capsule at PlayerStart_0?

The engine's own test (GrandpaNightGameMode.cpp:394-403):
    OverlapMultiByObjectType(Overlaps, Start.GetActorLocation(), FQuat::Identity,
        {ECC_WorldStatic}, FCollisionShape::MakeCapsule(Radius=34, HalfHeight=82), ...)
    return !bOverlapped

I cannot call OverlapMulti from MCP, but find_actors(bounds=..., collision_channels=...)
is the same query in AABB form. A box that CONTAINS the capsule gives a conservative
answer: box-empty => capsule-empty. Box-hit => narrow with a tighter box.

Capsule at (2100,-2100,200) r34 h82  ->  z 118..282, xy +/-34 of (2100,-2100).
Containing AABB: min (2066,-2134,118)  max (2134,-2066,282)
"""
import sys, json
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
m = MCP(); m.connect()


def txt(r):
    return r["result"]["content"][0]["text"]


ch = txt(m.call(SCENE, "get_collision_channels", {}))
print("collision channels:", ch[:1500])

LOC = (2100.0, -2100.0, 200.0)
R, H = 34.0, 82.0
box = {"min": {"x": LOC[0] - R, "y": LOC[1] - R, "z": LOC[2] - H},
       "max": {"x": LOC[0] + R, "y": LOC[1] + R, "z": LOC[2] + H},
       "isValid": True}
print("\ncontaining AABB:", json.dumps(box))

for chan in (["ObjectTypeQuery1"], ["WorldStatic"], []):
    try:
        r = m.call(SCENE, "find_actors",
                   {"name": "", "tag": "", "collision_channels": chan, "bounds": box})
        print("\nchannels=%s ->\n  %s" % (chan, txt(r)[:1500]))
    except Exception as e:
        print("channels=%s -> EXC %s" % (chan, e))