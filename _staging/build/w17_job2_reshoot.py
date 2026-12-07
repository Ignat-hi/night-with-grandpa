"""Re-shoot the JOB 2 probe with the camera ACTUALLY facing the wall.

UE convention, measured against this very render: yaw 0 faces +X (forward =
(cos yaw, sin yaw, 0)), NOT +Y. Probe A used yaw 0 and so looked along +X with
the N wall off to the right -- which is visible in the frame.
Face the N wall (at y=1460, camera at y<1460) => yaw 90.
"""
import sys, os, json, base64
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP
APP = "EditorToolset.EditorAppToolset"
OUT = r"E:\GNight\_staging\w17_evidence"
m = MCP(); m.connect()
def txt(r): return r["result"]["content"][0]["text"]
ANN = {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0,
       "maxLabelDistance": 0, "maxLabels": 0}

# the sconce under test: AAA_Lamp_05 at (-1200, 1460, 170), AABB y 1446..1460
SHOTS = [
    ("D_face_on",  (-1200.0, 1330.0, 175.0), 90.0, 0.0),    # dead on, eye level
    ("E_above",    (-1200.0, 1340.0, 260.0), 90.0, -22.0),  # down onto the wall face
    ("F_raking",   (-1080.0, 1380.0, 190.0), 55.0, -4.0),   # raking along the wall
    ("G_wide",     (-1200.0, 1150.0, 200.0), 90.0, -6.0),   # wider context
]
for tag, loc, yaw, pitch in SHOTS:
    for attempt in ("warmup", "shot"):
        tf = {"location": {"x": loc[0], "y": loc[1], "z": loc[2]},
              "rotation": {"roll": 0.0, "pitch": pitch, "yaw": yaw}}
        rr = m.call(APP, "CaptureViewport",
                    {"captureTransform": tf, "annotations": ANN, "bShowUI": False})
        try:
            img = json.loads(txt(rr))["returnValue"]["image"]
            raw = base64.b64decode(img["data"])
            fn = os.path.join(OUT, "J2_%s_%s.png" % (tag, attempt))
            open(fn, "wb").write(raw)
            print("%-12s %-7s -> %d B" % (tag, attempt, len(raw)))
        except Exception as e:
            print("%-12s %s FAILED %s" % (tag, attempt, e))