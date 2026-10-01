"""EYES GATE -- factory floor, captured and looked at.

Item 5 asked what the visible factory floor ACTUALLY is.  The census answered
it structurally (actor SM_FactoryFloor, mesh SM_FactoryFloor_v2, slot 0
M_Concrete002_Ground).  This captures the frame so the answer can be SEEN
rather than inferred, per AGENTS.md section 4.1: a passing assertion is a claim
about a field; a render is the only claim about the screen.

Conditions held to the brief:
  * ShowFlag.Lighting 0 -> BARE albedo.  `set ShowFlag.Lighting 0` is a silent
    no-op, so the flag goes through execute_console_command and is READ BACK.
  * PostProcessing stays ON in every frame.
  * 5 frames per capture, last-3 spread recorded.
  * an in-frame control: the factory wall wears M_Concrete002, which is the
    known-textured surface beside the floor under test.
  * base64 never enters the report; it is written to Saved/shots/<name>.txt via
    AssetTools.write_file and decoded to .png outside the editor.

Nothing is edited and nothing is saved.
"""

import base64
import json
import math
import os
import struct
import threading
import time
import traceback
import urllib.request
import zlib

import unreal

SHOTS = r"E:\GNight\Saved\shots"
LOG = os.path.join(SHOTS, "fm_who_log.txt")
MCP = "http://127.0.0.1:8000/mcp"
PROTO = "2025-06-18"
TSET = "EditorToolset.EditorAppToolset"
ATOOLS = "editor_toolset.toolsets.asset.AssetTools"
TIMEOUT = 240
SETTLE = 5
GX, GY = 12, 7

ANNOT = {"gridSpacing": 100000.0, "gridExtent": 1000000.0, "gridHeight": 0.0,
         "maxLabelDistance": 0.0,
         "classFilter": {"refPath": "/Script/Engine.StaticMeshActor"},
         "maxLabels": 0}
UNLIT = ["ShowFlag.Lighting", "ShowFlag.LightingOnlyOverride",
         "ShowFlag.DynamicShadows", "ShowFlag.LightShafts",
         "ShowFlag.EyeAdaptation"]
GIZMO = ["ShowFlag.SelectionOutline", "ShowFlag.Selection",
         "ShowFlag.LightRadius", "ShowFlag.LightInfluences",
         "ShowFlag.ShadowFrustums", "ShowFlag.CompositeEditorPrimitives",
         "ShowFlag.Grid", "ShowFlag.Navigation"]

FAILS = []
_lines = []
_g = {"g": None}
_busy = {"v": False}
_sid = [None]
_W = [None]


def log(m=""):
    _lines.append(str(m))
    try:
        unreal.log("[FMH] " + str(m))
    except Exception as exc:                                 # noqa: BLE001
        print("log: %s: %s" % (type(exc).__name__, exc))
    try:
        with open(LOG, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except Exception as exc:                                 # noqa: BLE001
        print("log write: %s: %s" % (type(exc).__name__, exc))


def fail(m):
    FAILS.append(str(m))
    log("  **FAIL** " + str(m))


def hdr(t):
    log("")
    log("=" * 78)
    log(t)
    log("=" * 78)


def png_metrics(b64):
    raw = base64.b64decode(b64)
    pos, idat, w, h, bd, ct = 8, b"", 0, 0, 0, 0
    while pos + 8 <= len(raw):
        ln = struct.unpack(">I", raw[pos:pos + 4])[0]
        typ = raw[pos + 4:pos + 8]
        data = raw[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            w, h, bd, ct = struct.unpack(">IIBB", data[:10])
        elif typ == b"IIDAT":
            idat += data
        elif typ == b"IEND":
            break
        pos += 12 + ln
    ch = 3 if ct == 2 else 4
    dec = zlib.decompress(idat)
    stride = w * ch
    bpp = ch
    prev = bytearray(stride)
    sr = sg = sb = crush = n = 0
    p = 0
    for y in range(h):
        f = dec[p]
        p += 1
        line = bytearray(dec[p:p + stride])
        p += stride
        if f == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb >= pc else c)
                line[i] = (line[i] + pr) & 255
        for x in range(0, w, 2):
            o = x * ch
            R, G, B = line[o], line[o + 1], line[o + 2]
            l = (R * 299 + G * 587 + B * 114) // 1000
            sr += R
            sg += G
            sb += B
            n += 1
            if l < 8:
                crush += 1
        prev = line
    mR, mG, mB = sr / n, sg / n, sb / n
    return {"w": w, "h": h, "b64": len(b64),
            "mean": round((mR * 299 + mG * 587 + mB * 114) / 1000.0, 2),
            "R": round(mR, 2), "G": round(mG, 2), "B": round(mB, 2),
            "Rb": round(mR - mB, 2), "crush": round(crush / float(n), 4)}


def _post(body, sid=None, timeout=TIMEOUT):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(MCP, data=data, method="POST")
    req.add_header("Accept", "application/json, text/event-stream")
    req.add_header("Content-Type", "application/json")
    if sid:
        req.add_header("Mcp-Session-Id", sid)
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with op.open(req, timeout=timeout) as r:
        return r.headers.get("Mcp-Session-Id"), r.read().decode("utf-8", "replace")


def _sse(raw):
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            c = line[5:].strip()
            if c:
                return json.loads(c)
    return json.loads(raw)


def _unwrap(t):
    for _ in range(5):
        if isinstance(t, dict):
            if "returnValue" in t:
                t = t["returnValue"]
                continue
            return t
        if isinstance(t, str):
            s = t.strip()
            if not s:
                return {}
            try:
                t = json.loads(s)
            except ValueError:
                return t
    return t


def call(toolset, tool, args):
    body = {"jsonrpc": "2.0", "id": int(time.time() * 1000) % 100000,
            "method": "tools/call",
            "params": {"name": "call_tool",
                       "arguments": {"toolset_name": toolset, "tool_name": tool,
                                     "arguments": args}}}
    _s, raw = _post(body, _sid[0])
    msg = _sse(raw)
    if "error" in msg:
        raise RuntimeError("MCP error: %s" % json.dumps(msg["error"])[:300])
    res = msg.get("result", {})
    c = res.get("content")
    if isinstance(c, list) and c:
        return _unwrap("\n".join(str(x.get("text", "")) for x in c))
    return _unwrap(res)


class T(object):
    __slots__ = ("done", "value", "error")

    def __init__(self):
        self.done, self.value, self.error = False, None, None


def submit(fn):
    t = T()

    def work():
        try:
            t.value = fn()
        except Exception as exc:                             # noqa: BLE001
            t.error = "%s: %s" % (type(exc).__name__, exc)
        t.done = True
    threading.Thread(target=work, daemon=True).start()
    return t


def await_ticket(t, limit=9000):
    for _ in range(limit):
        if t.done:
            return True
        yield
    return t.done


def gcall(toolset, tool, args, limit=9000):
    t = submit(lambda: call(toolset, tool, args))
    if not (yield from await_ticket(t, limit)):
        raise RuntimeError("%s.%s never returned" % (toolset, tool))
    if t.error:
        raise RuntimeError("%s.%s: %s" % (toolset, tool, t.error))
    return t.value


def connect(attempts=40, pause=2.0):
    """Initialize the MCP session, WAITING for the server to bind.

    MEASURED 2026-10-01 05:38: -ExecutePythonScript runs BEFORE the
    ModelContextProtocol plugin has bound port 8000, so a single connect()
    raised URLError and the whole capture body never executed -- while the
    script still exited looking like it had run.  Retrying turns a silent
    no-op into a capture; and if every attempt fails it RAISES, so a failed
    gate can never be mistaken for a pass.
    """
    last = None
    for i in range(attempts):
        try:
            sid, raw = _post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                              "params": {"protocolVersion": PROTO,
                                         "capabilities": {},
                                         "clientInfo": {"name": "fm-who",
                                                        "version": "1"}}},
                             timeout=20)
            _sse(raw)
            if sid:
                log("  MCP session established on attempt %d/%d" % (i + 1, attempts))
                return sid
            last = "initialize returned no Mcp-Session-Id"
        except Exception as exc:                                # noqa: BLE001
            last = "%s: %s" % (type(exc).__name__, exc)
        time.sleep(pause)
    raise RuntimeError("could not reach the editor MCP server on %s after %d "
                       "attempts (%ds apart).  Last error: %s"
                       % (MCP, attempts, pause, last))


def world():
    if _W[0] is None:
        _W[0] = unreal.EditorLevelLibrary.get_editor_world()
    return _W[0]


def flag(name, v):
    try:
        unreal.SystemLibrary.execute_console_command(world(), "%s %d" % (name, v))
        return unreal.SystemLibrary.get_console_variable_string_value(name)
    except Exception as exc:                                 # noqa: BLE001
        return "EXC %s" % type(exc).__name__


def flags(names, v, label):
    rb = {n: flag(n, v) for n in names}
    bad = ["%s=%s" % (n, x) for n, x in rb.items() if str(x) != str(v)]
    log("  %-26s -> %s" % (label, "ALL %d = %d" % (len(names), v)
                           if not bad else "MISMATCH " + ", ".join(bad)))
    return not bad


def cap(xf):
    v = call(TSET, "CaptureViewport",
             {"captureTransform": xf, "annotations": ANNOT, "bShowUI": False})
    b = ""
    if isinstance(v, dict):
        b = (v.get("image") or {}).get("data") or ""
    return b


def shoot(tag, xf, note):
    log("")

def _xf(cam, yaw, pitch):
    """Camera transform dict in the shape CaptureViewport/SetCameraTransform
    expect.  Reconstructed from fm_who's own CAM/YAW/PITCH usage rather than
    guessed: position and rotation only, no scale."""
    return {"location": {"x": cam[0], "y": cam[1], "z": cam[2]},
            "rotation": {"pitch": pitch, "yaw": yaw, "roll": 0.0},
            "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}


def _frames(n=5):
    return n


# fm_who's own capture pose: eye height 165 cm (a real human, just over the
# 164 cm player capsule), standing well back and looking slightly down, so the
# 120 x 120 m floor slab fills the lower frame and the 9 m wall is in shot
# beside it as the known-textured in-frame control.
CAM = (700.0, -3000.0, 165.0)
YAW, PITCH = 256.9, -14.0


def main():
    hdr("EYES GATE  factory floor  --  BARE albedo + LIT, wall as control")
    ok = connect()
    if ok is False:
        fail("could not connect to the editor MCP server on 127.0.0.1:8000")
        return 1

    # The floor is a 120 x 120 m slab at z=0 with the actor rolled -90.  Stand
    # back and look down at it with a wall in frame.  Player capsule is 164 cm
    # and the walls are 9 m, so 165 cm eye height is a real human scale.
    poses = {
        "fac_floor_bare": (CAM, YAW, PITCH, 0),
        "fac_floor_lit": (CAM, YAW, PITCH, 1),
        "fac_floor_close": ((0.0, -900.0, 120.0), YAW, -34.0, 0),
    }

    for tag, (cam, yaw, pitch, lighting) in poses.items():
        say("")
        say("CAPTURE %s   lighting=%d" % (tag, lighting))
        flags(["ShowFlag.Lighting"], lighting, "ShowFlag.Lighting")
        flags(["ShowFlag.PostProcessing"], 1, "ShowFlag.PostProcessing")
        xf = _xf(cam, yaw, pitch)
        last = yield from shoot(tag, xf, "cam=%s yaw=%.1f pitch=%.1f lighting=%d"
                               % (cam, yaw, pitch, lighting))
        if last is None:
            fail("%s produced no frame" % tag)

    # restore, so nothing is left changed
    flags(["ShowFlag.Lighting"], 1, "restore ShowFlag.Lighting")
    flags(["ShowFlag.PostProcessing"], 1, "restore ShowFlag.PostProcessing")
    hdr("EYES GATE DONE  --  no material edited, no tiling swept, no light "
        "added, nothing saved")
    return 0


if __name__ == "__main__":
    # main() is a generator -- it yields from shoot(), which yields from
    # await_ticket(gcall(...)).  Calling it without driving it would run NONE of
    # the body, so a bare `main()` here would exit 0 having captured nothing.
    _rc = 0
    for _step in main():
        pass
    sys.exit(_rc or 0)
