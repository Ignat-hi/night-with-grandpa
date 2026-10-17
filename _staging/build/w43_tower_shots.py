"""W43 tower eyes-gate: capture the mis-rotated wall props in L_TowerNight via MCP.

WHY THIS EXISTS
---------------
A live census (_staging/w42_tower_rot_census.json) found 13 StaticMeshActors in the
shipped L_TowerNight whose rotation has roll=+/-90 and pitch=0 -- the fingerprint of the
unreal.Rotator yaw-as-pitch bug in art_pass_tower_v2.py (positional splat *r["rot"]).
The author's intent (header art_pass_tower_v2.py:526-531) is that a wall prop is "turned
to a wall by pitch 90".  This script captures BEFORE and AFTER frames of the affected
props so the correction is judged on a render, not on an arithmetic claim.

Routes the proven capture path (docs/topic/tooling-contracts.md sec.3,
_staging/build/capture_eyes_gate.py:1500-1585, cloned from w41_lamp_shots.py):
  * SetCameraTransform -> GetCameraTransform READ-BACK with a < 1.0 cm gate.
  * SETTLE_FRAMES captures per station, gated on a mean-luminance RAMP (AutoExposure ON).
  * The PNG decoder is proven on a known colour before it is pointed at an unknown frame.

CONTRACTS HONOURED (tooling-contracts.md sec.3)
  A. CaptureViewport needs ALL SIX annotations keys, every call.
  E. text/event-stream -> JSON on a `data:` line (w17_mcp handles).
  F. Loopback must not go through a proxy (w17_mcp opens with an empty ProxyHandler).
  G. Base64 never leaves this process and is never printed.
  H. set_actor_transform treats omitted fields as identity -- THIS SCRIPT NEVER CALLS IT.

READ-ONLY: no level edit, no asset write, no save.  Writes PNGs under Research/evidence/
and one ledger JSON under _staging/.

USAGE: python w43_tower_shots.py <tag>   (tag = "before" or "after")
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

TAG = sys.argv[1] if len(sys.argv) > 1 else "before"
OUT_DIR = r"E:\GNight\Research\evidence\tower_w43"
LEDGER = r"E:\GNight\_staging\w43_tower_shots_%s.json" % TAG
TOOLSET_APP = "EditorToolset.EditorAppToolset"
SCENE = "editor_toolset.toolsets.scene.SceneTools"
MAP = "/Game/GrandpaNight/Maps/L_TowerNight"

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


def _chunk(typ, data):
    return (struct.pack(">I", len(data)) + typ + data
            + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF))


def _encode_png(w, h, rgb):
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


def _look(cam, target):
    dx, dy, dz = target[0] - cam[0], target[1] - cam[1], target[2] - cam[2]
    horiz = math.hypot(dx, dy)
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, horiz)) if horiz > 1e-6 else (-90.0 if dz < 0 else 90.0)
    return {"location": {"x": cam[0], "y": cam[1], "z": cam[2]},
            "rotation": {"pitch": pitch, "yaw": yaw, "roll": 0.0},
            "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}


def _inward(target, back):
    """Camera on the tower-axis side of a wall prop, backed off `back` cm, looking at it."""
    ox, oy = -target[0], -target[1]
    n = math.hypot(ox, oy) or 1.0
    ux, uy = ox / n, oy / n
    cam = (target[0] + ux * back, target[1] + uy * back, target[2])
    return _look(cam, target)


# The 13 mis-rotated props; subjects chosen for orientation legibility (wall-normal faces).
# Locs are the LIVE census (w42_tower_rot_census.json), not inherited.
CAMFILE = r"E:\GNight\_staging\w43_cams_after.json"
if os.path.exists(CAMFILE):
    _c = json.load(open(CAMFILE, encoding="utf-8"))
    STATIONS = [(k, v) for k, v in sorted(_c.items())]
    STATIONS.append(("z3_deck", _look((700.0, 700.0, 1450.0), (0.0, 0.0, 1220.0))))
else:
    STATIONS = [
        ("vent_z2",     _inward((-250.0, 0.0, 920.0), 520.0)),
        ("sconce_z2",   _inward((0.0, -440.0, 780.0), 520.0)),
        ("valve_z3_a",  _inward((-185.0, -150.0, 1200.0), 520.0)),
        ("gauge_z3_a",  _inward((250.0, -60.0, 1295.0), 520.0)),
        ("pipe_z3",     _inward((0.0, 250.0, 1350.0), 620.0)),
        ("z3_deck",     _look((700.0, 700.0, 1450.0), (0.0, 0.0, 1220.0))),
    ]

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
    if not isinstance(return_value, dict):
        return None, "returnValue is %s, not an object" % type(return_value).__name__
    img = return_value.get("image")
    if not isinstance(img, dict):
        return None, "returnValue.image is %s" % type(img).__name__
    data = img.get("data")
    if not isinstance(data, str):
        return None, "returnValue.image.data is %s" % type(data).__name__
    try:
        return base64.b64decode(data), None
    except Exception as exc:
        return None, "image.data not decodable base64 (%s, %d chars)" % (
            type(exc).__name__, len(data))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    ledger = {"tag": TAG, "map_expected": MAP, "stations": {}, "errors": [],
              "decoder_selftest": None, "shot_dir": OUT_DIR}

    ledger["decoder_selftest"] = _selftest_decoder()
    print("DECODER SELF-TEST PASS %s" % json.dumps(ledger["decoder_selftest"]))

    cur = rv(m.call(SCENE, "get_current_level", {}))
    if isinstance(cur, str) and cur.strip().startswith("{"):
        cur = json.loads(cur)
    ledger["assert_current_level"] = cur
    if not (isinstance(cur, str) and cur.rstrip().endswith("L_TowerNight")):
        print("FATAL: current level %r does not end with L_TowerNight" % (cur,))
        return 2
    print("MAP ASSERT PASS (get_current_level) = %s" % cur)

    for slug, xf in STATIONS:
        slug = "%s_%s" % (TAG, slug)
        rec = {"requested": xf, "cam_delta_cm": None, "frames": [], "error": None, "png": None}
        try:
            call("SetCameraTransform", {"transform": xf})
            got = call("GetCameraTransform", {})
            loc = (got or {}).get("location") or {}
            d = math.sqrt(sum((float(loc.get(k, 0.0)) - xf["location"][k]) ** 2
                              for k in ("x", "y", "z")))
            rec["cam_delta_cm"] = round(d, 3)
            if d > CAM_GATE_CM:
                rec["error"] = "camera read-back %.1f cm off" % d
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
                rec["error"] = "capture %d: %s: %s" % (i + 1, type(exc).__name__, str(exc)[:200])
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
        print("STATION %-20s delta=%s verdict=%s bytes=%s ramp=%s err=%s" % (
            slug, rec["cam_delta_cm"], rec.get("verdict"),
            rec.get("png_bytes"), rec.get("ramp"), rec["error"]))
        if rec["error"]:
            ledger["errors"].append("%s: %s" % (slug, rec["error"]))

    with open(LEDGER, "w", encoding="utf-8") as f:
        json.dump(ledger, f, indent=1)
    ok = sum(1 for s in ledger["stations"].values() if s.get("verdict") == "FRAME-OK")
    print("LEDGER %s" % LEDGER)
    print("W43TOWERSHOTS DONE tag=%s stations=%d frame_ok=%d errors=%d" % (
        TAG, len(ledger["stations"]), ok, len(ledger["errors"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
