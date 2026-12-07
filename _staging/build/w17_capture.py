"""W17 JOB 3: the eyes gate. Render the park and LOOK at it.

Camera is the ACTUAL spawn. PlayerStart_1 is (-2500,4400,124) -- read live, not
typed in, so a moved marker cannot silently produce a render from somewhere else.
That start is OUTSIDE the wall ring (the ring is x +-1760..1840, y -1190..1540),
so the spawn view looks at the park from the apron; I add two interior views.

Auto-exposure trap (Research/CAPTURE_EXPOSURE_ARTIFACT.md): one cold frame is
unmeasurable. Each view is captured TWICE -- the first warms the eye adaptation,
the second is the one judged. Both are kept so the pair is the evidence.
"""
import base64
import sys, os, json
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
APP = "EditorToolset.EditorAppToolset"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
OUT = r"E:\GNight\_staging\w17_evidence"
os.makedirs(OUT, exist_ok=True)

m = MCP(); m.connect()


def txt(r): return r["result"]["content"][0]["text"]
def rv(r): return json.loads(txt(r)).get("returnValue")


assert rv(m.call(SCENE, "get_current_level", {})) == MAP

# ---- read the ACTUAL spawn transform live --------------------------------
# find_actors filters on LABEL. PlayerStart_1's LABEL is 'PlayerStart_PIEGate'
# (census starts[1].label); asking for the name returns []. Assert on the real name.
ps = rv(m.call(SCENE, "find_actors", {"name": "PlayerStart_PIEGate", "tag": "",
                                      "collision_channels": []}))
assert len(ps) == 1, ps
ref = ps[0]["refPath"]
assert ref.endswith("PlayerStart_1"), "resolved to %s, not PlayerStart_1" % ref
lab = rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
print("resolved ref:", ref, " label:", lab)
x = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
S = x["location"]
print("PlayerStart_1 LIVE loc = (%.1f, %.1f, %.1f)  yaw=%.1f"
      % (S["x"], S["y"], S["z"], x["rotation"]["yaw"]))

# eye height: the spawn origin is the capsule centre; put the camera there and
# face the park centre (0,0), i.e. yaw = atan2(-(0-Sx), ...) -- computed, not guessed.
import math
yaw_to_park = math.degrees(math.atan2(0.0 - S["y"], 0.0 - S["x"]))
VIEWS = [
    # name,                       location,               yaw
    ("01_spawn_warmup",  (S["x"], S["y"], S["z"]),        yaw_to_park),
    ("02_spawn_toward_park", (S["x"], S["y"], S["z"]),    yaw_to_park),
    ("03_apron_start_PS0",    (2100.0, -2100.0, 200.0),    math.degrees(math.atan2(0 + 2100, 0 - 2100))),
    ("04_interior_N_wall",    (0.0, -1000.0, 160.0),       0.0),   # face the N wall
    ("05_interior_plaza",     (0.0, 0.0, 300.0),           180.0),  # look down at plaza lamps
    ("06_plaza_lamp01",        (1400.0, 1500.0, 220.0),     math.degrees(math.atan2(989.95 - 1400, 989.95 - 1500))),
    ("07_deadtrunk01_check",   (1020.0, -522.0, 200.0),     math.degrees(math.atan2(-1020 - 1020, -522 + 522))),
]

# THE SIX ANNOTATION KEYS (AGENTS.md trap 3 -- and note the names are NOT booleans):
#   gridSpacing=0        -> no grid overlay ("pass 0 to disable the grid overlay, but
#                            keep drawing actor labels")
#   maxLabelDistance=0   -> no actor labels ("pass 0 to disable actor labels, but keep
#                            drawing the grid")
# Both together = a clean beauty frame. My first attempt used invented boolean key
# names (showGizmos etc.), the call succeeded, and the PNG came back with wireframes
# and actor labels burned in -- success is not correctness.
ANN = {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0,
       "maxLabelDistance": 0, "maxLabels": 0}
done = []
for name, loc, yaw in VIEWS:
    tf = {"location": {"x": float(loc[0]), "y": float(loc[1]), "z": float(loc[2])},
          "rotation": {"roll": 0.0, "pitch": -6.0, "yaw": float(yaw)}}
    for attempt in ("warmup", "shot"):
        r = m.call(APP, "CaptureViewport",
                   {"captureTransform": tf, "annotations": ANN, "bShowUI": False})
        t = txt(r)
        rec = {"view": name, "attempt": attempt, "transform": tf}
        fn = os.path.join(OUT, ("%s_%s.png" % (name, attempt)))
        # CaptureViewport returns base64 in the response; it does NOT write a file.
        # An instrument that returns success and writes nothing is the exact shape
        # this project keeps getting fooled by, so the file is decoded and checked here.
        try:
            img = json.loads(t)["returnValue"]["image"]
            raw = base64.b64decode(img["data"])
            with open(fn, "wb") as f:
                f.write(raw)
            rec["file"] = fn
            rec["bytes"] = len(raw)
            rec["mime"] = img.get("mimeType")
            rec["png_magic_ok"] = raw[:8] == b"\x89PNG\r\n\x1a\n"
            print("%-24s %-7s -> %d B  PNG magic=%s" % (name, attempt, len(raw),
                                                         rec["png_magic_ok"]))
        except Exception as e:
            rec["error"] = "%s: %s" % (type(e).__name__, e)
            rec["raw_head"] = t[:200]
            print("%-24s %-7s -> DECODE FAILED %s" % (name, attempt, rec["error"]))
        done.append(rec)

json.dump({"spawn_live": S, "views": done}, open(r"E:\GNight\_staging\w17_capture.json", "w"),
          indent=1, default=str)
print("\nwrote", len(done), "capture records ->", OUT)
print("files present:", sorted(os.listdir(OUT)))