"""W32 CS_03 vantage preview: render from the priced 500cm pullback station.
READ-ONLY (captures only, no writes, no save). Settles the roof-AABB question
by render, per the file's own convention (line-of-sight by render, not math).
"""
import base64
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

APP = "EditorToolset.EditorAppToolset"
ANNOT = {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0,
         "maxLabelDistance": 0,
         "classFilter": {"refPath": "/Script/Engine.StaticMeshActor"},
         "maxLabels": 0}

m = MCP()
m.connect()


def rv(r):
    try:
        return json.loads(r["result"]["content"][0]["text"]).get("returnValue")
    except Exception as exc:
        raise RuntimeError("unparseable MCP return: %s" % type(exc).__name__)


def shoot(tag, x, y, z, yaw, pitch, path):
    xf = {"location": {"x": x, "y": y, "z": z},
          "rotation": {"pitch": pitch, "yaw": yaw, "roll": 0.0},
          "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}
    b64 = ""
    for i in range(3):
        rv(m.call(APP, "SetCameraTransform", {"transform": xf}))
        v = rv(m.call(APP, "CaptureViewport",
                      {"captureTransform": xf, "annotations": ANNOT,
                       "bShowUI": False}))
        if isinstance(v, dict):
            b64 = (v.get("image") or {}).get("data") or ""
        print("%s settle %d: payload %d chars" % (tag, i, len(b64)), flush=True)
    if not b64:
        raise RuntimeError("%s: empty capture" % tag)
    with open(path, "wb") as fh:
        fh.write(base64.b64decode(b64))
    print("wrote", path, flush=True)


# priced station, solver pitch/yaw
shoot("pullback500", 1890.0, -305.0, 443.0, 133.19, -3.19,
      r"E:\GNight\_staging\w32_cs03_pullback500.png")
# control: current shipped station for comparison
shoot("current", 1550.0, 60.0, 415.0, 135.44, -4.19,
      r"E:\GNight\_staging\w32_cs03_current.png")
print("VANTAGE PREVIEWS DONE, NO SAVE", flush=True)
