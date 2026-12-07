"""W41 lamp eyes-gate: capture the 11 lamp actors + 3 PlayerStart/overview frames via MCP.

WHY THIS EXISTS
---------------
cmd_004 drove `unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, <name>)` for
9 stations x 3 frames and produced ZERO files anywhere:
    [W41LAMP4] W41LAMP4_DONE stations=9 copied=0 loads=0 ticks=688 cam_api=EditorLevelLibrary
(one live NightWithGrandpa.log instance, the line directly above the EOS heartbeat band).
Two naming forms were tried -- a bare unique name (the art_pass_park.py:1018-1019 recipe,
which historically DID land files in FPaths::ScreenShotDir()) and an absolute path -- and
both wrote nothing, with no engine rejection line.  So the route is dead in this build
state, and the eyes gate has to come from the one capture path this repo has PROVEN since
the 30-09 tooling pass: MCP CaptureViewport (docs/topic/tooling-contracts.md sec.3,
_staging/build/capture_eyes_gate.py:1500-1585).

WHAT MAKES THIS SELF-VERIFYING (no frame is handed over unless it is vouched for)
  * SetCameraTransform -> GetCameraTransform READ-BACK with a < 1.0 cm gate.  A camera
    aimed somewhere else renders something plausible; delta_cm is the only way to tell.
    (Same guard as capture_eyes_gate.py:1537-1539.)
  * SETTLE_FRAMES captures per station, gated on a mean-luminance RAMP, not a wall-clock
    sleep: r.DefaultFeature.AutoExposure is ON, and one frame before it converges is a
    black frame (Research/CAPTURE_EXPOSURE_ARTIFACT.md; tooling-contracts.md sec.5 once
    read 3.5-4.0 mean luminance for six frames in which Grandpa was not in shot at all).
  * THE PNG DECODER IS PROVEN BEFORE IT IS USED.  _selftest_decoder() encodes a PNG of a
    known colour with this file's own encoder, decodes it with this file's own decoder, and
    asserts the mean luminance to 0.01.  A decoder that cannot reproduce a known value
    cannot be trusted to report an UNKNOWN one, and "0.0 mean luminance" from a broken
    decoder is indistinguishable from a black frame.

CONTRACTS HONOURED (docs/topic/tooling-contracts.md sec.3)
  A. CaptureViewport needs ALL SIX annotations keys, every call.
  E. The endpoint answers text/event-stream, so the JSON is on a `data:` line (w17_mcp handles).
  F. Loopback must not go through a proxy (w17_mcp opens with an empty ProxyHandler).
  G. Base64 never leaves this process and is never printed.
  H. set_actor_transform treats omitted fields as identity -- THIS SCRIPT NEVER CALLS IT.

READ-ONLY: no level edit, no asset write, no save.  Writes PNGs under Research/evidence/
and one ledger JSON under _staging/.
"""
import base64
import json
import math
import os
import struct
import sys
import zlib

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

OUT_DIR = r"E:\GNight\Research\evidence\lamp_w41"
LEDGER = r"E:\GNight\_staging\w41_lamp_shots.json"
TOOLSET_APP = "EditorToolset.EditorAppToolset"
SCENE = "editor_toolset.toolsets.scene.SceneTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"

SETTLE_FRAMES = 3
SETTLE_GAP_S = 0.7
CAM_GATE_CM = 1.0
NEAR_BLACK = 6.0

ANNOTATIONS = {
    "gridSpacing": 100,
    "gridExtent": 0,
    "gridHeight": 0,
    "maxLabelDistance": 0,
    "classFilter": {"refPath": "/Script/Engine.StaticMeshActor"},
    "maxLabels": 0,
}

# ---------------------------------------------------------------------------
# PNG: encoder (self-test only) + decoder (the instrument)
# ---------------------------------------------------------------------------


def _chunk(typ, data):
    return (struct.pack(">I", len(data)) + typ + data
            + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF))


def _encode_png(w, h, rgb):
    """8-bit RGB, one uniform colour, filter 0.  Self-test input only."""
    rows = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + _chunk(b"IDAT", zlib.compress(rows, 6))
            + _chunk(b"IEND", b""))


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def png_stats(blob):
    """-> dict(width,height,channels,mean_lum,min_lum,max_lum,crc_ok).

    Raises on anything it cannot prove: bad signature, non-8-bit, interlaced, a chunk CRC
    that does not match, or an unknown colour type.  A silent wrong number is worse than a
    loud failure here, because the number decides whether a frame is called black.
    """
    if blob[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG (signature mismatch)")
    pos, ihdr, idat = 8, None, []
    while pos + 8 <= len(blob):
        (ln,) = struct.unpack(">I", blob[pos:pos + 4])
        typ = blob[pos + 4:pos + 8]
        data = blob[pos + 8:pos + 8 + ln]
        (crc,) = struct.unpack(">I", blob[pos + 8 + ln:pos + 12 + ln])
        if (zlib.crc32(typ + data) & 0xFFFFFFFF) != crc:
            raise ValueError("chunk %r CRC mismatch" % typ)
        if typ == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", data)
        elif typ == b"IDAT":
            idat.append(data)
        elif typ == b"IEND":
            break
        pos += 12 + ln
    if ihdr is None:
        raise ValueError("no IHDR")
    w, h, depth, ctype, comp, filt, interlace = ihdr
    if depth != 8:
        raise ValueError("bit depth %d is not supported by this decoder" % depth)
    if interlace != 0:
        raise ValueError("interlaced PNG is not supported by this decoder")
    channels = {0: 1, 2: 3, 4: 2, 6: 4}.get(ctype)
    if channels is None:
        raise ValueError("colour type %d is not supported" % ctype)
    raw = zlib.decompress(b"".join(idat))
    stride = w * channels
    if len(raw) != (stride + 1) * h:
        raise ValueError("decompressed size %d != expected %d" % (len(raw), (stride + 1) * h))
    prev = bytearray(stride)
    total, lo, hi = 0.0, 255.0, 0.0
    off = 0
    for _y in range(h):
        f = raw[off]
        line = bytearray(raw[off + 1:off + 1 + stride])
        off += 1 + stride
        if f == 1:
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif f == 3:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif f == 4:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                c = prev[i - channels] if i >= channels else 0
                line[i] = (line[i] + _paeth(a, prev[i], c)) & 0xFF
        elif f != 0:
            raise ValueError("unknown row filter %d at row %d" % (f, _y))
        prev = line
        for x in range(w):
            p = x * channels
            if channels >= 3:
                r, g, b = line[p], line[p + 1], line[p + 2]
            else:
                r = g = b = line[p]
            lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
            total += lum
            if lum < lo:
                lo = lum
            if lum > hi:
                hi = lum
    n = w * h
    return {"width": w, "height": h, "channels": channels, "crc_ok": True,
            "mean_lum": round(total / n, 4), "min_lum": round(lo, 3),
            "max_lum": round(hi, 3)}


def _selftest_decoder():
    """Prove the decoder on a KNOWN colour before it is pointed at an unknown frame."""
    rgb = (100, 150, 200)
    want = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    blob = _encode_png(7, 5, rgb)
    st = png_stats(blob)
    if abs(st["mean_lum"] - want) > 0.01:
        raise AssertionError("decoder self-test: mean %.4f != %.4f" % (st["mean_lum"], want))
    if abs(st["min_lum"] - want) > 0.01 or abs(st["max_lum"] - want) > 0.01:
        raise AssertionError("decoder self-test: min/max %.3f/%.3f != %.3f"
                             % (st["min_lum"], st["max_lum"], want))
    return {"passed": True, "known_rgb": rgb, "expected_lum": round(want, 4),
            "decoded_mean_lum": st["mean_lum"], "size": [st["width"], st["height"]]}


# ---------------------------------------------------------------------------
# Stations.  A shot NAME is a contract: the same name always means the same camera pose.
# Positions/dimensions are the W41 census, re-measured this session:
#   4 plaza housings, actor scale 1.808318, local box 70.4336 x 38.6493 x 387.0555 cm
#     -> world 127.4 x 69.9 x 699.9 cm, so centre z = 349.96 and the post spans 0..700.
#   7 wall sconces, scale 1.000000, centre z = 170.
# ---------------------------------------------------------------------------


def _look(cam, target):
    dx, dy, dz = target[0] - cam[0], target[1] - cam[1], target[2] - cam[2]
    horiz = math.hypot(dx, dy)
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, horiz)) if horiz > 1e-6 else (-90.0 if dz < 0 else 90.0)
    return {"location": {"x": cam[0], "y": cam[1], "z": cam[2]},
            "rotation": {"pitch": pitch, "yaw": yaw, "roll": 0.0},
            "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}


STATIONS = []
for _slug, _xy in (("plaza_ne", (989.949, 989.949)), ("plaza_nw", (-989.949, 989.949)),
                   ("plaza_sw", (-989.949, -989.949)), ("plaza_se", (989.949, -989.949))):
    _n = math.hypot(*_xy)
    _u = (_xy[0] / _n, _xy[1] / _n)
    _t = (_xy[0], _xy[1], 349.96)
    _c = (_xy[0] + _u[0] * 1200.0, _xy[1] + _u[1] * 1200.0, 349.96 + 210.0)
    STATIONS.append((_slug, _look(_c, _t)))

for _slug, _x, _y in (("sconce_05", -1200.0, 1460.0), ("sconce_06", 0.0, 1460.0),
                      ("sconce_07", 1200.0, 1460.0), ("sconce_08", -1200.0, -1110.0),
                      ("sconce_09", 1200.0, -1110.0), ("sconce_10", -1760.0, 400.0),
                      ("sconce_11", 1760.0, 400.0)):
    _t = (_x, _y, 170.0)
    _c = (_x - (1400.0 if _x > 0 else (-1400.0 if _x < 0 else 0.0)),
          _y - (1400.0 if _y > 0 else (-1400.0 if _y < 0 else 0.0)),
          620.0)
    STATIONS.append((_slug, _look(_c, _t)))

# PlayerStart_1 is the object name; its LABEL is PlayerStart_PIEGate (W41 census, by CLASS).
# The eyes gate must look at what a player sees from the authored start, so both the authored
# yaw (180) and a plaza-facing aim are captured.
STATIONS.append(("ps1_authored", {"location": {"x": -2500.0, "y": 4400.0, "z": 284.0},
                                  "rotation": {"pitch": 0.0, "yaw": 180.0, "roll": 0.0},
                                  "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}))
STATIONS.append(("ps1_plaza", _look((-2500.0, 4400.0, 284.0), (0.0, 0.0, 200.0))))
STATIONS.append(("plaza_overhead", _look((0.0, 0.0, 3000.0), (0.0, 0.0, 0.0))))


# ---------------------------------------------------------------------------
# MCP
# ---------------------------------------------------------------------------

m = MCP()
m.connect()


def rv(resp):
    return json.loads(resp["result"]["content"][0]["text"]).get("returnValue")


def call(tool, args):
    r = m.call(TOOLSET_APP, tool, args)
    if "error" in r and r["error"]:
        raise RuntimeError("%s: %s" % (tool, json.dumps(r["error"])[:300]))
    return rv(r)


def image_bytes(return_value):
    """Trap C: the payload is returnValue.image.data; .image is a DICT (len 2)."""
    if not isinstance(return_value, dict):
        return None, "returnValue is %s, not an object" % type(return_value).__name__
    img = return_value.get("image")
    if not isinstance(img, dict):
        return None, "returnValue.image is %s (keys: %s)" % (
            type(img).__name__, ",".join(sorted(return_value.keys()))[:200])
    data = img.get("data")
    if not isinstance(data, str):
        return None, "returnValue.image.data is %s" % type(data).__name__
    try:
        return base64.b64decode(data), None
    except Exception as exc:
        return None, "image.data is not decodable base64 (%s, %d chars)" % (
            type(exc).__name__, len(data))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    ledger = {"map_expected": MAP, "stations": {}, "errors": [],
              "decoder_selftest": None, "shot_dir": OUT_DIR}

    ledger["decoder_selftest"] = _selftest_decoder()
    print("DECODER SELF-TEST PASS %s" % json.dumps(ledger["decoder_selftest"]))

    cur = rv(m.call(SCENE, "get_current_level", {}))
    if isinstance(cur, str) and cur.strip().startswith("{"):
        cur = json.loads(cur)
    ledger["assert_current_level"] = cur
    if cur != MAP:
        print("FATAL: current level %r != %r" % (cur, MAP))
        return 2
    print("MAP ASSERT PASS (get_current_level) = %s" % cur)

    for slug, xf in STATIONS:
        rec = {"requested": xf, "cam_delta_cm": None, "frames": [], "error": None,
               "png": None}
        try:
            call("SetCameraTransform", {"transform": xf})
            got = call("GetCameraTransform", {})
            loc = (got or {}).get("location") or {}
            d = math.sqrt(sum((float(loc.get(k, 0.0)) - xf["location"][k]) ** 2
                              for k in ("x", "y", "z")))
            rec["cam_delta_cm"] = round(d, 3)
            if d > CAM_GATE_CM:
                rec["error"] = ("camera read-back %.1f cm off -- frame is not the frame that "
                                "was asked for" % d)
        except Exception as exc:
            rec["error"] = "camera: %s: %s" % (type(exc).__name__, str(exc)[:200])

        last_blob = None
        for i in range(SETTLE_FRAMES):
            if rec["error"]:
                break
            try:
                ret = call("CaptureViewport", {
                    "captureTransform": xf,
                    "annotations": dict(ANNOTATIONS),
                    "bShowUI": False,
                })
            except Exception as exc:
                rec["error"] = "capture %d: %s: %s" % (i + 1, type(exc).__name__,
                                                       str(exc)[:200])
                break
            blob, why = image_bytes(ret)
            if blob is None:
                rec["error"] = "capture %d: %s" % (i + 1, why)
                break
            try:
                st = png_stats(blob)
            except Exception as exc:
                rec["error"] = "capture %d decode: %s: %s" % (i + 1, type(exc).__name__, exc)
                break
            st["bytes"] = len(blob)
            rec["frames"].append(st)
            last_blob = blob
            if i < SETTLE_FRAMES - 1:
                import time as _t
                _t.sleep(SETTLE_GAP_S)

        if last_blob is not None and rec["error"] is None:
            path = os.path.join(OUT_DIR, "%s.png" % slug)
            with open(path, "wb") as f:
                f.write(last_blob)
            rec["png"] = path
            rec["png_bytes"] = len(last_blob)
            ramp = [fr["mean_lum"] for fr in rec["frames"]]
            rec["ramp"] = ramp
            rec["settled"] = len(ramp) >= 2 and abs(ramp[-1] - ramp[-2]) <= 0.75
            if ramp[-1] <= NEAR_BLACK:
                rec["verdict"] = "NEAR-BLACK"
            elif not rec["settled"]:
                rec["verdict"] = "EXPOSURE-NOT-SETTLED"
            else:
                rec["verdict"] = "FRAME-OK"
        elif rec["error"]:
            rec["verdict"] = "FAIL"
        ledger["stations"][slug] = rec
        print("STATION %-16s delta=%s verdict=%s bytes=%s ramp=%s err=%s" % (
            slug, rec["cam_delta_cm"], rec.get("verdict"),
            rec.get("png_bytes"), rec.get("ramp"), rec["error"]))
        if rec["error"]:
            ledger["errors"].append("%s: %s" % (slug, rec["error"]))

    with open(LEDGER, "w", encoding="utf-8") as f:
        json.dump(ledger, f, indent=1)
    ok = sum(1 for s in ledger["stations"].values() if s.get("verdict") == "FRAME-OK")
    print("LEDGER %s" % LEDGER)
    print("W41LAMPSHOTS DONE stations=%d frame_ok=%d errors=%d" % (
        len(ledger["stations"]), ok, len(ledger["errors"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
