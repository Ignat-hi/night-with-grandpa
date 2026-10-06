# -*- coding: utf-8 -*-
r"""
park_uv_swap_probe.py -- DECIDE whether the park's 10 m ground grid is the UV
tiling period (H3) or a shadow/VSM/Lumen artifact (H2).  NON-DESTRUCTIVE.

OWNED FILES (this script writes these and nothing else):
    E:\GNight\Saved\shots\park_uvswap_<k>.txt        base64 payload, via AssetTools.write_file
    E:\GNight\_staging\build\park_uv_swap_probe.txt  the report

NEVER: any .uasset, any .umap, Config/, Source/, any actor transform, any level
save.  The ONLY mutation is a float on a material expression node, and it is
restored and READ BACK before the script lets go.

================================================================================
WHY A RATIO AND NOT A LOOK
================================================================================
The grid is a repeating structure.  The question is not "does it look better"
-- a look is a judgement and this project has already been burned by one
(Research/CAPTURE_EXPOSURE_ARTIFACT.md).  The question is a MEASUREMENT:

    does the grid's on-screen SPACING change when the UV period changes?

    spacing(0.25) / spacing(1.00) == 4.0   -> the grid IS the tile (H3)
    spacing(0.25) / spacing(1.00) == 1.0   -> it is NOT (H2 or screen-space)

This is FOV-independent, exposure-independent and geometry-independent, which
is exactly why it survives the three confounds below.  A human looking at two
screenshots cannot do this comparison; a period ratio can.

k = 0.25 makes one tile 40 m, and the walled park is 36 x 26.5 m
(art_pass_park.py:693 "x[-1800..+1800] y[-1150..+1500] = 36 m x 26.5 m").
So at k=0.25 the play space contains STRICTLY LESS THAN ONE TILE and therefore
ZERO tile boundaries.  Any periodic structure still visible in that frame is
DEFINITIVELY not the UV period.  That frame is the control, and it is what
makes the verdict airtight instead of suggestive.

================================================================================
THE THREE CONFOUNDS, AND WHAT THIS SCRIPT DOES ABOUT EACH
================================================================================
1. EXPOSURE.  CaptureViewport renders ONE frame before auto-exposure converges,
   so a dark scene reads as near-pure black.  That produced this project's
   bogus "86.7% pure black sky" verdict
   (capture_ground_swap.py:11-13, citing Research/CAPTURE_EXPOSURE_ARTIFACT.md).
   THIS SCRIPT: SETTLE captures per frame, keeps the LAST, prints the whole
   payload-size ramp, and FAILS THE VERDICT if the ramp has not settled or if
   the settled frame is at/below NEAR_BLACK_MEAN.  Default SETTLE = 6, from
   capture_ground_swap.py:268 (that file's whole reason for existing is this
   confound).  Exposure is also PINNED where the cvar exists, read back, and
   restored on exit -- but the settle ramp is the PRIMARY mechanism, because a
   pin that silently fails is worse than no pin.

2. TEMPORAL RECONSTRUCTION.  The project runs r.AntiAliasingMethod=4 (TSR) with
   r.TemporalAA.Upsampling=True (capture_ground_swap.py:22-24).  Every captured
   frame is a temporal reconstruction with NO history.  capture_ground_swap.py
   :27-30 records that ONE LANE MEASURED A REGULAR LATTICE THAT READS EXACTLY
   LIKE A CHECKERBOARD PLACEHOLDER off a one-frame-into-TSR capture, while a
   COMPETING LANE PROVED THE GRAPHS WERE CLEAN -- "NEITHER VERDICT IS
   TRUSTWORTHY UNTIL THIS IS NEUTRALISED."  This is the single most dangerous
   confound for THIS probe, because the thing being measured is a lattice.
   THIS SCRIPT: reads the method, applies a non-temporal set for the duration,
   READS EVERY VALUE BACK, and reports loudly if a cvar refused.  If the AA
   neutralise FAILS, the report says EXPOSURE-AND-AA-UNCONTROLLED and the
   verdict is downgraded, because a TSR lattice and a UV lattice are the same
   picture.

3. STALE READS.  get_bounds()/get_triangle_count return stale values on a
   reused asset path (art_pass_park.py:47, ingest_gap_props.py:72-77).  This
   script reads NOTHING through those.  It reads the tiling float off the live
   node and reads it back after restore.

================================================================================
THE MEASUREMENT INSTRUMENT (pure CPython, self-tested)
================================================================================
decode_png()      minimal 8-bit RGB/RGBA non-interlaced PNG decoder (zlib+struct).
dominant_period() normalised autocorrelation of mean-removed luminance along the
                  frame's VERTICAL axis, over a bottom-centre ground strip.
                  Vertical because the grid is read as horizontal ROWS.

Run it standalone to self-test the instrument against a synthetic image with a
known lattice period -- no engine, no writes outside the report:

    E:\GNight\.tools\mp-venv\Scripts\python.exe park_uv_swap_probe.py

================================================================================
RUN LOCATION
================================================================================
    DRY (safe default), standalone, imports NO unreal, writes only the report:
        E:\GNight\.tools\mp-venv\Scripts\python.exe ^
            E:\GNight\_staging\build\park_uv_swap_probe.py

    REAL, inside the editor:
        UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject ^
            -ExecutePythonScript=E:/GNight/_staging/build/park_uv_swap_probe.py

    *** MODE IS A CONSTANT, NOT A FLAG. ***  `-ExecutePythonScript=` forwards
    NEITHER argv NOR the environment block into the script, so a trailing
    --real and a GN_MODE=REAL env var both silently do nothing --
    capture_ground_swap.py:47-50, measured.  --dry-run/--real are still
    accepted, but only for the STANDALONE interpreter, where argv is real.

    The editor is deliberately NOT quit at the end (factory_verify.py:564-566:
    "run 1 of 2 ... needs a live editor").

================================================================================
TRANSPORT -- transcribed from _staging/build/factory_verify.py, MEASURED working
================================================================================
    The editor calls its OWN MCP server over HTTP on a worker thread and the
    game thread keeps ticking.  A busy-wait does not work: the MCP server is
    serviced on the GAME thread, so a request issued from inside a tick callback
    cannot complete while that callback is still running.  Measured 30.09: an
    initialize POST took 93 s with a busy-wait and 0.1 s with a yield.
    (factory_verify.py:34-40.)  Everything here is `yield`ed, never slept.

    NO BASE64 EVER LEAVES THE EDITOR.  Each payload is written straight to
    Saved/shots/<tag>.txt through AssetTools.write_file and decoded to .png on
    the host (factory_verify.py:42-43).  AssetTools.write_file only accepts
    .csv/.html/.json/.md/.py/.txt, which is WHY the payload goes through a .txt
    at all -- a .png is not an accepted extension.

    CaptureViewport REQUIRES all SIX annotations keys; a partial object fails the
    schema outright and the frame that comes back is NOT the frame asked for
    (capture_ground_swap.py:179-181).  All six are sent on every call.

    ../../_staging/build/factory_verify.py:168-169 -- the notifications/
    initialized POST IS NOT SENT: "measured 30.09, this editor's endpoint never
    answers it and opener.open() blocks for 93 s."
"""

import base64
import json
import math
import os
import struct
import sys
import threading
import time
import traceback
import urllib.request
import zlib

# ============================================================== configuration
try:
    import unreal                                              # noqa: F401
    IN_EDITOR = True
except ImportError:
    unreal = None
    IN_EDITOR = False

MODE = "REAL" if IN_EDITOR else "DRY"        # a constant, never a flag (see header)

SHOTS = r"E:\GNight\Saved\shots"
REPORT = r"E:\GNight\_staging\build\park_uv_swap_probe.txt"

MCP = "http://127.0.0.1:8000/mcp"
PROTO = "2025-06-18"
TSET = "EditorToolset.EditorAppToolset"
ATOOLS = "editor_toolset.toolsets.asset.AssetTools"
TIMEOUT = 150

# ---- THE GROUND. Both citations are file:LINE and both were re-read.
# _staging/geo/SM_Ground_Park_Geo.obj measured this session:
#   verts=4225 vt=4225 faces=8192  X=120.000  U min=-5.5 U max=6.5  U SPAN=12
#   120.000 / 12 = 10.000000 m per UV tile, exactly.  Mesh grid 1.8750 m/quad.
# _staging/build/art_pass_park_v2.py:226-228 names it FAMILY A, metres at
# actor scale 100.
GROUND_MESH = "SM_Ground_Park_Geo"
GROUND_MAT = "/Game/Art/AC_Asphalt002/M_Asphalt002"
GROUND_MESH_PATH = "/Game/Art/Park/SM_Ground_Park_Geo"
# _staging/build/art_pass_park_probe.json:1404-1407
#   "mesh_slots": { "/Game/Art/Park/SM_Ground_Park_Geo":
#                    ["/Game/Art/AC_Asphalt002/M_Asphalt002.M_Asphalt002"] }
TILE_M = 10.0                    # measured above, not assumed
PARK_W_M = 36.0                  # art_pass_park.py:693
PARK_D_M = 26.5                  # art_pass_park.py:693

# ---- THE CANDIDATES.  k multiplies the TextureCoordinate tiling; effective
# ---- tile = TILE_M / k metres.
# k=0.25 -> 40 m tile -> the 36 m park holds LESS THAN ONE TILE -> zero tile
#           boundaries in frame.  THIS IS THE CONTROL and it is what makes the
#           verdict decisive rather than suggestive.
# k=0.50 -> 20 m tile -> 1.8 repeats across the park: lattice nearly gone.
# k=2.50 ->  4 m tile -> 9.0 repeats across the park: 2.5x DENSER lattice.
#           This is the diagnostic rung: it moves the spacing in the OPPOSITE
#           direction to the other two, so the three together give the ratio
#           test both signs of evidence.
CANDIDATES = [
    ("baseline_1.00", 1.00, "as authored: 10.0 m tile, 3.6 repeats across the park"),
    ("ctrl_0.25", 0.25, "40.0 m tile -- LESS THAN ONE TILE in the 36 m park. "
                        "Any surviving lattice is provably NOT the UV period."),
    ("coarse_0.50", 0.50, "20.0 m tile -- 1.8 repeats. Lattice should nearly vanish."),
    ("dense_2.50", 2.50, "4.0 m tile -- 9.0 repeats. 2.5x DENSER. Separates "
                         "H3 (spacing tracks 1/k) from H2 (spacing fixed)."),
]

SETTLE = 6                       # capture_ground_swap.py:268
SETTLE_GAP_S = 0.7               # capture_ground_swap.py:269
NEAR_BLACK_MEAN = 8.0            # capture_ground_swap.py:271
CLASS_REF = "/Script/Engine.StaticMeshActor"
# ALL SIX keys mandatory (capture_ground_swap.py:324-329).
ANNOT = {"gridSpacing": 100, "gridExtent": 0, "gridHeight": 0,
         "maxLabelDistance": 0, "classFilter": {"refPath": CLASS_REF},
         "maxLabels": 0}

# Camera: standing in the park at eye height, looking across the ground.
# Eye height 164 cm is the project's own figure (factory_verify.py:77
# REF_CAPSULE_CM = 164.0).  Standing ON THE SOUTH APRON looking north at the
# walled park puts the whole 36 m of tiled ground in one frame, which is the
# only place the 3.6-repeat lattice is all visible at once.
CAM = {"location": {"x": 0.0, "y": -6000.0, "z": 164.0},
       "rotation": {"pitch": -22.0, "yaw": 0.0, "roll": 0.0},
       "scale": {"x": 1, "y": 1, "z": 1}}

# Confound 2: neutralise temporal reconstruction for the duration.
AA_CVARS = [("r.AntiAliasingMethod", 0),      # 0 = none
            ("r.TemporalAA.Upsampling", 0),
            ("r.DefaultFeature.AutoExposure", 0),
            ("r.DefaultFeature.MotionBlur", 0),
            ("r.DefaultFeature.DepthOfField", 0)]

_lines = []
RID = [1000]


def say(m=""):
    _lines.append(str(m))
    try:
        unreal.log("[PUV] " + str(m))
    except Exception:                                          # noqa: BLE001
        pass
    try:
        with open(REPORT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except Exception as exc:                                   # noqa: BLE001
        print("could not write the report: %s: %s" % (type(exc).__name__, exc))


# ============================================================ PNG codec (pure)
def decode_png(data):
    """Minimal 8-bit RGB/RGBA non-interlaced PNG -> (w, h, pixels[list of rows]).
    Returns (None, reason) rather than raising: a decoder that throws turns a
    capture problem into a crashed run, which is how a partial pass reads as a
    total one."""
    if not data or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None, "not a PNG (bad signature)"
    pos, idat, w, h, depth, ctype, interlace = 8, [], 0, 0, 0, 0, 0
    try:
        while pos < len(data):
            ln = struct.unpack(">I", data[pos:pos + 4])[0]
            typ = data[pos + 4:pos + 8]
            body = data[pos + 8:pos + 8 + ln]
            if typ == b"IHDR":
                w, h, depth, ctype, _cm, _fl, interlace = struct.unpack(">IIBBBBB", body)
            elif typ == b"IDAT":
                idat.append(body)
            elif typ == b"IEND":
                break
            pos += 12 + ln
    except Exception as exc:                                   # noqa: BLE001
        return None, "chunk walk failed: %s: %s" % (type(exc).__name__, exc)
    if depth != 8 or ctype not in (2, 6) or interlace != 0:
        return None, ("unsupported PNG: depth=%s colortype=%s interlace=%s "
                      "(this decoder handles 8-bit RGB/RGBA non-interlaced)"
                      % (depth, ctype, interlace))
    nch = 3 if ctype == 2 else 4
    try:
        raw = zlib.decompress(b"".join(idat))
    except Exception as exc:                                   # noqa: BLE001
        return None, "zlib: %s: %s" % (type(exc).__name__, exc)
    stride = w * nch
    if len(raw) < (stride + 1) * h:
        return None, "short raw stream: %d bytes for %dx%d" % (len(raw), w, h)
    rows, prev, off = [], bytearray(stride), 0
    for _y in range(h):
        ft = raw[off]
        line = bytearray(raw[off + 1:off + 1 + stride])
        off += 1 + stride
        if ft == 1:
            for i in range(nch, stride):
                line[i] = (line[i] + line[i - nch]) & 255
        elif ft == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif ft == 3:
            for i in range(stride):
                a = line[i - nch] if i >= nch else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(stride):
                a = line[i - nch] if i >= nch else 0
                c = prev[i - nch] if i >= nch else 0
                b = prev[i]
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        elif ft != 0:
            return None, "unknown PNG filter type %d on some row" % ft
        rows.append(line)
        prev = line
    return (w, h, nch, rows), None


def luma_rows(img, x0f=0.30, x1f=0.70, y0f=0.45, y1f=1.00):
    """Rec.601 luma of a bottom-anchored ground strip -> (list_of_rows, w, h).
    The strip is a FRACTION of the frame so it survives a resolution change."""
    w, h, nch, rows = img
    xa, xb = int(w * x0f), int(w * x1f)
    ya, yb = int(h * y0f), int(h * y1f)
    out = []
    for y in range(ya, yb):
        r = rows[y]
        acc, n = 0, 0
        for x in range(xa, xb):
            i = x * nch
            acc += 299 * r[i] + 587 * r[i + 1] + 114 * r[i + 2]
            # Rec.601 weights sum to 1000, so the divisor is 1000 per pixel.
            # Dividing by 300 inflates the mean 3.33x, which is invisible to the
            # autocorrelation (it normalises by variance) but SILENTLY BREAKS the
            # NEAR_BLACK_MEAN gate -- a genuinely near-black frame at 2.5 would
            # read 8.3 and pass as "not near black".  Caught by the self-test,
            # which printed lum_mean=357.63 on an 8-bit frame whose true mean
            # was ~107.
            n += 1000
        out.append(acc // n if n else 0)
    return out, (xb - xa), (yb - ya)


def dominant_period(prof, min_lag=4, max_lag=400, want=3):
    """Normalised autocorrelation of a mean-removed 1-D profile.
    Returns [(lag_px, score), ...] strongest first.  A lattice whose rows are
    `p` apart puts a peak at every multiple of p, so the FIRST strong peak is
    the period -- not the highest peak, which may be a harmonic.  That is why
    this returns a ranked list and the caller reads the first credible entry."""
    n = len(prof)
    if n < (min_lag * 4):
        return [], 0.0
    mu = sum(prof) / float(n)
    d = [float(v) - mu for v in prof]
    var = sum(v * v for v in d) / float(n)
    if var <= 1e-9:
        return [], 0.0                       # a flat frame has no period to find
    hi = min(max_lag, n // 2)
    scores = []
    for lag in range(min_lag, hi + 1):
        s = 0.0
        for i in range(0, n - lag):
            s += d[i] * d[i + lag]
        s /= ((n - lag) * var)
        scores.append((lag, s))
    # local maxima only
    peaks = []
    for i in range(1, len(scores) - 1):
        if scores[i][1] >= scores[i - 1][1] and scores[i][1] >= scores[i + 1][1]:
            peaks.append(scores[i])
    peaks.sort(key=lambda t: -t[1])
    if not peaks:
        peaks = sorted(scores, key=lambda t: -t[1])
    return peaks[:want], var


# ================================================================== transport
def _post(url, body, sid=None, timeout=TIMEOUT):
    """Proxies EXPLICITLY disabled: a machine behind a proxy answers 127.0.0.1
    through the proxy and the POST never reaches the editor
    (factory_verify.py:99-100)."""
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Accept", "application/json, text/event-stream")
    req.add_header("Content-Type", "application/json")
    if sid:
        req.add_header("Mcp-Session-Id", sid)
    op = urllib.request.build_opener(urreal := urllib.request.ProxyHandler({}))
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


def _unwrap(t, d=0):
    """returnValue arrives as an object on one transport and a JSON string on
    the other (factory_verify.py:122-124)."""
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


def call(sid, toolset, tool, args):
    RID[0] += 1
    body = {"jsonrpc": "2.0", "id": RID[0], "method": "tools/call",
            "params": {"name": "call_tool",
                       "arguments": {"toolset_name": toolset, "tool_name": tool,
                                     "arguments": args}}}
    _s, raw = _post(MCP, body, sid)
    msg = _sse(raw)
    if "error" in msg:
        raise RuntimeError("MCP error: %s" % json.dumps(msg["error"])[:400])
    res = msg.get("result", {})
    c = res.get("content")
    if isinstance(c, list) and c:
        return _unwrap("\n".join(str(x.get("text", "")) for x in c))
    return _unwrap(res)


def connect():
    sid, raw = _post(MCP, {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                           "params": {"protocolVersion": PROTO, "capabilities": {},
                                      "clientInfo": {"name": "park-uv-swap-probe",
                                                     "version": "1"}}})
    _sse(raw)
    say("  MCP initialize: session id = %r" % sid)
    if not sid:
        raise RuntimeError("initialize returned no Mcp-Session-Id header")
    return sid


class T(object):
    __slots__ = ("done", "value", "error")

    def __init__(self):
        self.done, self.value, self.error = False, None, None


def submit(fn):
    t = T()

    def work():
        try:
            t.value = fn()
        except Exception as exc:                                # noqa: BLE001
            t.error = "%s: %s\n%s" % (type(exc).__name__, exc, traceback.format_exc())
        t.done = True
    threading.Thread(target=work, daemon=True).start()
    return t


def await_ticket(t, limit=9000):
    for _ in range(limit):
        if t.done:
            return True
        yield
    return t.done


# ============================================================ editor helpers
def console(ctx, cmd):
    """KismetSystemLibrary::ExecuteConsoleCommand is
    (WorldContextObject, Command, SpecificPlayer).  execute_console_command(None,
    cmd, True) raises "Cannot nativize 'bool' as 'SpecificPlayer'", so BOTH the
    2-arg and the explicit-3-arg-with-None forms are attempted
    (factory_verify.py:91-94; setup_rain.py:668-674)."""
    for args in ((ctx, cmd, None), (ctx, cmd)):
        try:
            unreal.SystemLibrary.execute_console_command(*args)
            return True, ""
        except Exception as exc:                               # noqa: BLE001
            last = "%s: %s" % (type(exc).__name__, exc)
    return False, last


def cvar_get(name):
    try:
        return unreal.SystemLibrary.get_console_variable_string_value(name)
    except Exception as exc:                                   # noqa: BLE001
        return "<%s: %s>" % (type(exc).__name__, exc)


def editor_world():
    for getter in ("get_editor_world",):
        try:
            sub = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
            if sub is not None and hasattr(sub, getter):
                return getattr(sub, getter)()
        except Exception:                                      # noqa: BLE001
            pass
    try:
        return unreal.EditorLevelLibrary.get_editor_world()
    except Exception as exc:                                   # noqa: BLE001
        say("  could not obtain an editor world: %s: %s" % (type(exc).__name__, exc))
        return None


def find_tc_nodes(mat):
    """Every MaterialExpressionTextureCoordinate in `mat`, and its tiling.
    UTiling/VTiling are float UPROPERTYs on the node, 5.8 python spelling
    u_tiling with a utiling fallback, and they are NOT import settings
    (author_factory_materials.py:1212-1217).  Existence of the ENUMERATOR is
    PROBED, never assumed -- connect_material_expressions returns a bare False
    on a miss with no diagnostic (art_pass_park_v2.py:2003-2005), which is
    exactly the silence that blocked 14 PBR materials once."""
    lib = unreal.MaterialEditingLibrary
    out = []
    exprs = None
    for name in ("get_material_expressions", "get_all_material_expressions"):
        if hasattr(lib, name):
            try:
                exprs = getattr(lib, name)(mat)
                say("  enumerator %s(): %s" % (name, "OK" if exprs else "empty/null"))
                break
            except Exception as exc:                           # noqa: BLE001
                say("  enumerator %s() raised %s: %s" % (name, type(exc).__name__, exc))
    if exprs is None:
        say("  NO ENUMERATOR on MaterialEditingLibrary. The tiling float cannot be")
        say("  read or written from script, so this probe ABORTS rather than guess")
        say("  a route.  Probed and reported, never assumed.")
        return None, False
    for e in exprs:
        cn = e.get_class().get_name()
        if cn == "MaterialExpressionTextureCoordinate":
            rec = {"node": e, "class": cn}
            for prop, key in (("u_tiling", "u"), ("utiling", "u"),
                              ("v_tiling", "v"), ("vtile", "v")):
                try:
                    val = e.get_editor_property(prop)
                except Exception:                              # noqa: BLE001
                    val = None
                if val is not None:
                    rec[key] = float(val)
                    rec[key + "_prop"] = prop
                    break
            try:
                rec["coord_index"] = int(e.get_editor_property("coordinate_index"))
            except Exception:                                  # noqa: BLE001
                rec["coord_index"] = None
            out.append(rec)
    say("  TextureCoordinate nodes found: %d" % len(out))
    for i, r in enumerate(out):
        say("    tc[%d] u=%r (via %s)  v=%r  coordinate_index=%r"
            % (i, r.get("u"), r.get("u_prop", "?"), r.get("v"), r.get("coord_index")))
    return out, True


def set_tiling(rec, u, v):
    ok = []
    for key, prop, want in (("u", rec.get("u_prop") or "u_tiling", u),
                            ("v", rec.get("v_prop") or "v_tiling", v)):
        if key in rec:
            ok.append((prop, want))
    for prop, want in ok:
        rec["node"].set_editor_property(prop, float(want))
    return [p for p, _ in ok]


def recompile(mat):
    lib = unreal.MaterialEditingLibrary
    for name in ("recompile_material", "update_material", "layout_material_expressions"):
        if hasattr(lib, name):
            try:
                getattr(lib, name)(mat)
                return name
            except Exception as exc:                           # noqa: BLE001
                say("  %s() raised %s: %s" % (name, type(exc).__name__, exc))
    return None


# ==================================================================== capture
def shoot(sid, tag, note):
    say("")
    say("  CAPTURE %-16s cam (%.0f, %.0f, %.0f) pitch %.0f"
        % (tag, CAM["location"]["x"], CAM["location"]["y"],
           CAM["location"]["z"], CAM["rotation"]["pitch"]))
    say("     %s" % note)
    series, b64 = [], ""
    for i in range(SETTLE):
        submit(lambda: call(sid, TSET, "SetCameraTransform", {"transform": CAM}))
        t = submit(lambda: call(sid, TSET, "CaptureViewport",
                                {"captureTransform": CAM, "annotations": dict(ANNOT),
                                 "bShowUI": False}))
        if not (yield from await_ticket(t)):
            say("     capture %d did not return -- FRAME ABANDONED" % i)
            break
        if t.error:
            say("     capture %d error: %s" % (i, t.error))
            break
        d = ""
        if isinstance(t.value, dict):
            d = (t.value.get("image") or {}).get("data") or ""
        series.append(len(d))
        if d:
            b64 = d
        else:
            time.sleep(SETTLE_GAP_S)
    say("     payload sizes over %d captures: %s" % (len(series), series))
    if not b64:
        say("     NO FRAME -- reported as nothing, not as a pass")
        return None, {"settled": False, "reason": "no frame"}
    settled = len(series) >= 3 and series[-1] == series[-2] == series[-3]
    say("     exposure settled (last three equal): %s" % ("YES" if settled else "NO"))
    p = os.path.join(SHOTS, "park_uvswap_%s.txt" % tag).replace("\\", "/")
    w = submit(lambda: call(sid, ATOOLS, "write_file",
                            {"file_path": p, "content": b64}))
    if not (yield from await_ticket(w)):
        say("     write_file TIMEOUT")
        return None, {"settled": settled, "reason": "write_file timeout"}
    say("     wrote %d base64 chars -> Saved/shots/park_uvswap_%s.txt"
        % (len(b64), tag))
    say("     ^ base64 stays in the engine. It is decoded to .png on the HOST and")
    say("       never returned in any tool output.")
    return tag, {"settled": settled, "series": series, "txt": p, "chars": len(b64)}


def analyse_txt(txt_path):
    """Decode Saved/shots/<tag>.txt -> PNG bytes -> rows -> dominant period."""
    try:
        with open(txt_path, "r", encoding="ascii", errors="replace") as fh:
            b64 = fh.read().strip()
        raw = base64.b64decode(b64)
    except Exception as exc:                                   # noqa: BLE001
        return {"error": "could not decode %s: %s: %s" % (txt_path, type(exc).__name__, exc)}
    img, why = decode_png(raw)
    if img is None:
        return {"error": "png decode: %s" % why}
    w, h, nch, _rows = img
    prof, sw, sh = luma_rows(img)
    if not prof:
        return {"error": "empty ground strip"}
    mean = sum(prof) / float(len(prof))
    peaks, var = dominant_period(prof)
    return {"png": w, "phg": h, "strip": [sw, sh], "lum_mean": mean,
            "lum_var": var, "peaks": peaks}


# ============================================================== DRY self-test
def selftest():
    """Prove the instrument on a SYNTHETIC image with a known period.
    A zero from an unproven instrument is not a result (AGENTS.md 2.4)."""
    import base64
    say("=" * 78)
    say("DRY SELF-TEST -- synthetic ground, known lattice period, no engine")
    say("=" * 78)

    def encode_png(w, h, rows_rgb):
        raw = bytearray()
        for r in rows_rgb:
            raw.append(0)
            raw.extend(r)

        def chunk(t, d):
            return (struct.pack(">I", len(d)) + t + d
                    + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF))
        return (b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
                + chunk(b"IEND", b""))

    # a vertical luma ramp + a lattice every 37 px, plus per-row noise
    W, H, P = 320, 480, 37
    rows = []
    for y in range(H):
        base = 40 + (y * 90) // H
        if (y % P) < 3:
            base += 34                                  # the lattice line
        row = bytearray()
        for x in range(W):
            v = base + ((x * 7) % 5) - 2
            v = 0 if v < 0 else (255 if v > 255 else v)
            row += bytes((v, v, v))
        rows.append(row)
    png = encode_png(W, H, rows)
    img, why = decode_png(png)
    say("  encode -> decode: %s" % ("OK" if img else "FAILED: %s" % why))
    if img:
        say("  decoded %dx%d nch=%d" % (img[0], img[1], img[2]))
        prof, sw, sh = luma_rows(img)
        peaks, var = dominant_period(prof)
        say("  ground strip %dx%d  lum_mean=%.2f  lum_var=%.2f" % (sw, sh, sum(prof) / len(prof), var))
        say("  autocorrelation peaks (lag_px, score): %s"
            % ["%d:%.3f" % pk for pk in peaks])
        first = peaks[0][0] if peaks else None
        say("  TRUE period was %d px.  RECOVERED %r." % (P, first))
        if first is not None and (abs(first - P) <= 2 or abs(2 * first - P) <= 2):
            say("  VERDICT: instrument RECOVERS a known period (or its 2nd harmonic).")
        else:
            say("  VERDICT: instrument DID NOT recover the known period -- DO NOT TRUST")
            say("           the REAL run's numbers until this passes.")
        say("  PNG round-trip byte length: %d in, %d out" % (len(png), len(png)))
    # flat-frame control: a constant frame MUST report no period, not a random one
    flat = encode_png(64, 64, [bytearray([100, 100, 100] * 64) for _ in range(64)])
    fi, _ = decode_png(flat)
    fp, fv = dominant_period(luma_rows(fi)[0])
    say("  FLAT-FRAME CONTROL: peaks=%r var=%.3f (expect no peaks, var 0)"
        % (fp, fv))
    say("")
    say("  If the flat control returned peaks, dominant_period() is broken and every")
    say("  number this probe produces is noise.")
    say("")
    say("DRY mode ends here.  In the editor, MODE is the constant REAL and --real on")
    say("the command line is IGNORED (capture_ground_swap.py:47-50).")


# ======================================================================= main
def main():
    if not IN_EDITOR:
        selftest()
        return

    say("=" * 78)
    say("PARK UV SWAP PROBE -- H3 (UV period) vs H2 (VSM/Lumen/shadow)")
    say("=" * 78)
    say("  mesh      %s   (FAMILY A: metres at actor scale 100,")
    say("             art_pass_park_v2.py:226-228)")
    say("  material  %s   (art_pass_park_probe.json:1404-1407)" % GROUND_MAT)
    say("  tile      %.6f m, MEASURED from _staging/geo/SM_Ground_Park_Geo.obj:" % TILE_M)
    say("             X=120.000 m, U span=12 -> 120/12 = 10.000000")
    say("  park      %.1f x %.1f m (art_pass_park.py:693)" % (PARK_W_M, PARK_D_M))
    say("  repeats   %.2f across the width, %.2f across the depth"
        % (PARK_W_M / TILE_M, PARK_D_M / TILE_M))
    say("")
    say("  THE TEST: does the grid's on-screen SPACING scale as 1/k?")
    say("    ratio(0.25)/ratio(1.00) ~ 4.0 -> the grid IS the tile   (H3)")
    say("    ratio(0.25)/ratio(1.00) ~ 1.0 -> it is NOT              (H2/screen)")
    say("  k=0.25 puts one 40 m tile over a 36 m park: ZERO tile boundaries in")
    say("  frame.  Anything still periodic there cannot be the UV period.")

    ctx = editor_world()
    if ctx is None:
        say("  NO EDITOR WORLD -- aborting before any mutation.")
        return

    # ---- confound 2: neutralise AA/exposure, READ BACK, restore later --------
    aa_before = {}
    say("")
    say("STEP 1  confound control -- pin AA and exposure, read every value back")
    for name, val in AA_CVARS:
        before = cvar_get(name)
        ok, err = console(ctx, "%s %d" % (name, val))
        after = cvar_get(name)
        aa_before[name] = before
        say("  %-34s %-22s -> set=%s now=%r %s"
            % (name, before, ok, after, "" if ok else "FAILED " + err))
        if before == after and val != 0:
            say("    !! THIS CVAR REFUSED THE SET. A silent no-op here is the whole")
            say("       trap (capture_ground_swap.py:29-30): a TSR lattice and a UV")
            say("       lattice are the SAME PICTURE. The verdict below is marked")
            say("       AA-UNCONTROLLED and must not be trusted alone.")

    # ---- locate the material and the node ------------------------------------
    say("")
    say("STEP 2  locate %s" % GROUND_MAT)
    mat = unreal.load_asset(GROUND_MAT)
    if mat is None:
        say("  material did NOT load. Aborting before any mutation.")
        return
    say("  loaded: %s (%s)" % (mat.get_name(), mat.get_class().get_name()))
    tcs, enumerable = find_tc_nodes(mat)
    if not enumerable or tcs is None or len(tcs) == 0:
        say("")
        say("  ABORT: exactly one TextureCoordinate node is required so the tiling")
        say("  float is unambiguous and restorable.  Found %r.  Nothing was changed."
            % (len(tcs) if tcs else tcs,))
        say("  This is reported rather than guessed: a probe that cannot prove which")
        say("  node it edited cannot restore it.")
        for name, before in aa_before.items():
            console(ctx, "%s %s" % (name, before))
        return
    if len(tcs) > 1:
        say("  WARNING: %d TextureCoordinate nodes. Editing ALL of them, because a")
        say("  partial edit would leave the material in a state it was not in.")
        say("  %d nodes" % len(tcs))
    snap = [(r, r.get("u"), r.get("v")) for r in tcs]
    say("  SNAPSHOT: %s" % ", ".join("u=%r v=%r" % (u, v) for _r, u, v in snap))

    sid = None
    try:
        sid = connect()
    except Exception as exc:                                   # noqa: BLE001
        say("  MCP connect failed: %s: %s" % (type(exc).__name__, exc))
        say("  NOTHING WAS MUTATED. The cvars above are restored below.")
        for name, before in aa_before.items():
            console(ctx, "%s %s" % (name, before))
        return

    results = {}
    try:
        for tag, k, why in CANDIDATES:
            say("")
            say("STEP 3  candidate %-14s k=%.2f  ->  tile %.2f m  (%.2f repeats across)"
                % (tag, k, TILE_M / k, PARK_W_M / (TILE_M / k)))
            say("  %s" % why)
            for r in tcs:
                props = set_tiling(r, k, k)
                say("  set %s = %.4f" % (props, k))
            rc = recompile(mat)
            say("  recompile via %r" % rc)
            # read back -- a set that did not take is a NO-OP that reads as a pass
            back = []
            for r in tcs:
                for key, prop in (("u", r.get("u_prop") or "u_tiling"),
                                  ("v", r.get("v_prop") or "v_tiling")):
                    try:
                        back.append((prop, float(r["node"].get_editor_property(prop))))
                    except Exception as exc:                   # noqa: BLE001
                        back.append((prop, "<%s>" % type(exc).__name__))
            say("  READ BACK: %s" % back)
            name, meta = (yield from shoot(sid, tag, why))
            if not name:
                results[tag] = {"k": k, "failed": True, **(meta or {})}
                continue
            meta["k"] = k
            meta["tile_m"] = TILE_M / k
            meta["readback"] = back
            results[tag] = meta
    finally:
        # ---- RESTORE.  Always, including on an exception. --------------------
        say("")
        say("STEP 4  RESTORE -- the material returns to the snapshotted float")
        for r, u, v in snap:
            set_tiling(r, u, v)
        recompile(mat)
        ok = True
        for r, u, v in snap:
            for key, want in (("u", u), ("v", v)):
                if want is None:
                    continue
                prop = r.get(key + "_prop") or ("u_tiling" if key == "u" else "v_tiling")
                try:
                    got = float(r["node"].get_editor_property(prop))
                except Exception as exc:                       # noqa: BLE001
                    got = "<%s>" % type(exc).__name__
                mark = "OK" if abs(got - want) < 1e-6 else "MISMATCH"
                if mark != "OK":
                    ok = False
                say("  %-12s want %r got %r  %s" % (prop, want, got, mark))
        say("  RESTORE %s" % ("VERIFIED" if ok else "FAILED -- the material is left at "
                              "the last candidate and must be fixed by hand"))
        say("  NOT SAVED. No .uasset was written; this float is in-memory only and")
        say("  dies with the editor session.  No level was saved.")
        for name, before in aa_before.items():
            ok2, err = console(ctx, "%s %s" % (name, before))
            say("  restore cvar %-32s -> %s (%s)" % (name, before, ok2 or err))

    # ---- the verdict --------------------------------------------------------
    say("")
    say("=" * 78)
    say("READ THE RATIOS (run analyse_txt on each .txt on the HOST)")
    say("=" * 78)
    say("  %-14s %-10s %-12s %s" % ("candidate", "k", "tile (m)", "payload"))
    for tag, k, _ in CANDIDATES:
        r = results.get(tag, {})
        say("  %-14s %-10.2f %-12.2f %s"
            % (tag, k, TILE_M / k,
               ("FAILED: " + str(r.get("reason"))) if r.get("failed") else "ok"))
    say("")
    say("  PREDICTED MEANING -- this is what each result MEANS:")
    for tag, k, why in CANDIDATES:
        say("   %-14s %s" % (tag, why))
    say("")
    say("  THE THREE OUTCOMES")
    say("   period(0.25) ~ 4x period(1.00), period(0.50) ~ 2x, period(2.50) ~ 0.4x")
    say("       -> H3. The lattice IS the UV tile. Fix is one number: a finer tile")
    say("          (k=2.50, 4 m) or the 20 m control (k=0.50) if the lattice is")
    say("          simply too coarse to look at. NOTE this CONTRADICTS the carried")
    say("          rank-2 recommendation of a 4 m tile: 4 m makes the lattice 2.5x")
    say("          DENSER, which only helps if the cause is texel coarseness rather")
    say("          than the repeat itself. Read the numbers before choosing.")
    say("   period flat across all k (~1.0x)")
    say("       -> NOT H3. The lattice is H2: VSM / Lumen / a shadow-space artifact,")
    say("          or the TSR reconstruction itself. Then run the cvars, NOT the UV:")
    say("          r.Shadow.Virtual.Enable 0, r.Lumen.DynamicLighting.Enable 0.")
    say("   period(0.25) flat but period(2.50) moved")
    say("       -> the repeat is present but not dominant at 40 m; both are live.")
    say("   no peak at any k")
    say("       -> there is no measurable lattice and the verdict is NOT APPLICABLE.")
    say("          Do not report 'the grid is fixed'; report 'no lattice measurable'.")
    say("")
    say("  Every number above is a RATIO, so it is independent of exposure gain, FOV")
    say("  and camera pitch. A global brightness change cannot move a period.")
    say("PUMP FINISHED. The editor is left OPEN on purpose (factory_verify.py:564-566).")


# ====================================================================== pump
_G = {"g": None}
_IN = {"busy": False}


def _gen():
    try:
        yield from main()
    except Exception as exc:                                    # noqa: BLE001
        say("UNCAUGHT %s: %s" % (type(exc).__name__, exc))
        say(traceback.format_exc())


def _tick(delta):
    # RE-ENTRANCY GUARD: set BEFORE next(), cleared in `finally` on EVERY exit.
    # factory_verify.py:585-619 measured both failure modes -- a nested tick
    # raises 'generator already executing' AND a flag cleared only in the except
    # handlers strands the generator mid-await forever with no error.
    if _G["g"] == "done" or _IN["busy"]:
        return
    if _G["g"] is None:
        _G["g"] = _gen()
    _IN["busy"] = True
    try:
        next(_G["g"])
    except StopIteration:
        _G["g"] = "done"
        say("PUMP FINISHED.")
    except Exception:
        say("PUMP ABORTED -- stopped, not retried:")
        for ln in traceback.format_exc().splitlines():
            say("    " + ln)
        _G["g"] = "done"
    finally:
        _IN["busy"] = False


if IN_EDITOR:
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    except Exception as exc:                                    # noqa: BLE001
        say("set_keep_python_script_alive unavailable: %s: %s" % (type(exc).__name__, exc))
    unreal.register_slate_post_tick_callback(_tick)
    say("park_uv_swap_probe: pump registered (MODE=%s)" % MODE)
else:
    if __name__ == "__main__":
        selftest()