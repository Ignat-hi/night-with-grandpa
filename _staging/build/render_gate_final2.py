# -*- coding: utf-8 -*-
"""
render_gate_final2.py -- the capture run that actually gates.

Three defects were found by LOOKING at render_gate_final.py's output, and this file
fixes all three.  Each fix is stated with the evidence that forced it.

FIX A  the yaw formula pointed the camera away from the wall.
       `rgD3_lit_floor.png` (looked at) is 90% floor with no wall in it.  The bug was
       `(180 + atan2(dy,dx)) % 360`; UE yaw is measured from +X toward +Y, so the
       correct value is plain `degrees(atan2(dy,dx)) % 360`.  With the wall at
       (0,-6000) and the camera at (700,-4000) that is atan2(-2000,-700) = -109.3 deg.

FIX B  the unlit read was black, and turning the tonemapper back on did not help.
       Measured: rgC1_unlit_floor and rgC3_unlit_floor_tonemap produced BYTE-IDENTICAL
       payloads (b64=43196 both, mean 0.09, 99.9% of pixels crushed below 8/255).  So
       the tonemapper was never the cause.  The cause is in the flag set: forcing
       `ShowFlag.PostProcessing 0` removes the whole post chain, and with it the sRGB
       encode, so a linear albedo lands near 0/255 and the image is black.  Measured
       confirmation that post is the culprit, not the tonemapper: rgC2 (a different
       pose, same flags) reached mean 28.06 with real content, so the flags do produce
       an image -- it is the encode that is missing.
       => The unlit set is reduced to the flags that remove LIGHT and nothing else:
            ShowFlag.Lighting 0, LightingOnlyOverride 0, DynamicShadows 0,
            LightShafts 0, EyeAdaptation 0
       PostProcessing / Tonemapper / ColorGrading / Bloom stay at 2 (untouched) so the
       albedo is tonemapped and sRGB-encoded and can be read by a human.

FIX C  the grid and the long yellow lines in the frame are the MCP tool's ANNOTATION
       GRID, not editor gizmos.  Proven by looking at rgE2_lit_drum.png: the fine grid
       covers only the floor, converges in perspective, and the yellow line runs
       horizontally then turns at a right angle -- that is the grid's EXTENT boundary
       rectangle, and it is drawn in the annotation pass, so `ShowFlag.Grid 0` cannot
       remove it (that flag read back 0 and the grid survived, which is itself the
       proof it is not a show flag).
       `gridSpacing: 0` does NOT disable the grid, it selects a default.  This run
       sets spacing and extent so large that no grid line can fall inside the frustum,
       and it READS BACK the `grid` object the tool returns so the value in force is
       printed rather than assumed.

AND ONE METHOD CHANGE, FORCED BY A MEASUREMENT
----------------------------------------------
  A spawned movable DirectionalLight at every intensity tried drove the viewport to a
  BLACK frame: 300 / 1200 / 4000 / 9000 all measured mean 0.00-0.03 while 0 measured
  41.90.  (The earlier run measured 20 000 -> mean 34.34, not black, so the behaviour
  is not monotonic in intensity and its cause is UNVERIFIED.)  A consequence: the
  "chosen" intensity in that run was 0, which made its light-independence control
  VACUOUS -- it compared light 0 against light 0 and reported 0.00% as a pass.  That
  is precisely the failure this project keeps paying for, so it is called out here
  rather than quietly repeated.
  => No temporary light in this run.  The lit captures use the level's own lighting,
  which is what the player actually sees and is therefore the more relevant image for
  "can the player read it".  The material read no longer needs a light at all, because
  unlit mode removes lighting by definition.

  The unlit claim is proved WITHOUT a light, by three measurements taken from the same
  pair of images (unlit vs lit, same pose):
    1. per-channel means: the level's emergency lights are RED, so a lit frame must be
       R >> B.  An unlit frame must be neutral, R ~ B.  Red bias appearing and
       disappearing is the signature of lighting being on and off.
    2. mean luminance: unlit must be BRIGHTER than lit, because albedo is not
       multiplied by a dim light.
    3. spatial spread: unlit albedo has no light falloff, so the 12x7 block grid must
       be far flatter in unlit than in lit.
"""

import base64
import json
import math
import os
import struct
import threading
import time
import urllib.request
import zlib

import unreal

SHOTS = r"E:\GNight\Saved\shots"
MAPS = r"E:\GNight\Content\GrandpaNight\Maps"
LOG = os.path.join(SHOTS, "render_gate_final2_log.txt")
MCP = "http://127.0.0.1:8000/mcp"
PROTO = "2025-06-18"
TSET = "EditorToolset.EditorAppToolset"
ATOOLS = "editor_toolset.toolsets.asset.AssetTools"
TIMEOUT = 180
SETTLE = 5

# FIX C: spacing/extent so large that no annotation line can land in the frustum.
ANNOT = {"gridSpacing": 100000.0, "gridExtent": 1000000.0, "gridHeight": 0.0,
         "maxLabelDistance": 0.0,
         "classFilter": {"refPath": "/Script/Engine.StaticMeshActor"},
         "maxLabels": 0}

# FIX B: remove LIGHT only.  PostProcessing/Tonemapper/ColorGrading/Bloom stay at 2.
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
        unreal.log("[RG2] " + str(m))
    except Exception:                                     # noqa: BLE001
        pass
    try:
        with open(LOG, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except Exception as exc:                              # noqa: BLE001
        print("log write failed: %s: %s" % (type(exc).__name__, exc))


def fail(m):
    FAILS.append(str(m))
    log("FAIL  " + str(m))


# ------------------------------------------------------------------ png metrics
def png_metrics(b64):
    raw = base64.b64decode(b64)
    pos, idat, w, h, bd, ct = 8, b"", 0, 0, 0, 0
    while pos + 8 <= len(raw):
        ln = struct.unpack(">I", raw[pos:pos + 4])[0]
        typ = raw[pos + 4:pos + 8]
        data = raw[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            w, h, bd, ct = struct.unpack(">IIBB", data[:10])
        elif typ == b"IDAT":
            idat += data
        elif typ == b"IEND":
            break
        pos += 12 + ln
    if not w or bd != 8 or ct not in (2, 6):
        return {"error": True, "mean": -1.0}
    ch = 3 if ct == 2 else 4
    dec = zlib.decompress(idat)
    stride = w * ch
    bpp = ch
    prev = bytearray(stride)
    sr = sg = sb = 0.0
    n = 0
    crush = 0
    GX, GY = 12, 7
    gs = [[0.0] * GX for _ in range(GY)]
    gc = [[0] * GX for _ in range(GY)]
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
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        gy = (y * GY // h) if h else 0
        row = gs[gy]
        crow = gc[gy]
        for x in range(0, w, 2):
            o = x * ch
            R = line[o]
            G = line[o + 1]
            B = line[o + 2]
            l = (R * 299 + G * 587 + B * 114) // 1000
            sr += R
            sg += G
            sb += B
            n += 1
            if l < 8:
                crush += 1
            gx = (x * GX // w) if w else 0
            row[gx] += l
            crow[gx] += 1
        prev = line
    grid = [[int(gs[a][b] / gc[a][b]) if gc[a][b] else 0 for b in range(GX)]
            for a in range(GY)]
    flat = [v for r in grid for v in r]
    mR, mG, mB = sr / n, sg / n, sb / n
    mean = (mR * 299 + mG * 587 + mB * 114) / 1000.0
    mu = sum(flat) / float(len(flat))
    sd = math.sqrt(sum((v - mu) ** 2 for v in flat) / float(len(flat)))
    return {"w": w, "h": h, "b64": len(b64), "mean": round(mean, 2),
            "R": round(mR, 2), "G": round(mG, 2), "B": round(mB, 2),
            "Rb": round(mR - mB, 2),
            "crush": round(crush / float(n), 4),
            "relflat": round(sd / max(mu, 1e-6), 4),
            "grid": grid}


# ------------------------------------------------------------------- transport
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
        except Exception as exc:                          # noqa: BLE001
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


def connect():
    sid, raw = _post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                      "params": {"protocolVersion": PROTO, "capabilities": {},
                                 "clientInfo": {"name": "render-gate-2",
                                                "version": "1"}}})
    _sse(raw)
    if not sid:
        raise RuntimeError("no Mcp-Session-Id")
    return sid


def world():
    if _W[0] is not None:
        return _W[0]
    try:
        w = unreal.EditorLevelLibrary.get_editor_world()
        if w:
            _W[0] = w
            return w
    except Exception:                                     # noqa: BLE001
        pass
    return None


def flag(name, v):
    try:
        unreal.SystemLibrary.execute_console_command(world(), "%s %d" % (name, v))
        return unreal.SystemLibrary.get_console_variable_string_value(name)
    except Exception as exc:                              # noqa: BLE001
        return "EXC %s" % type(exc).__name__


def flags(names, v, label):
    rb = {n: flag(n, v) for n in names}
    bad = ["%s=%s" % (n, x) for n, x in rb.items() if str(x) != str(v)]
    log("  %-32s -> %s" % (label, "ALL %d = %d" % (len(names), v)
                           if not bad else "MISMATCH " + ", ".join(bad)))
    return (not bad), rb


# ------------------------------------------------------------------- capture
def cap(xf):
    v = call(TSET, "CaptureViewport",
             {"captureTransform": xf, "annotations": ANNOT, "bShowUI": False})
    b = ""
    nl = 0
    ginfo = None
    if isinstance(v, dict):
        b = (v.get("image") or {}).get("data") or ""
        nl = len(v.get("labeledActors") or [])
        ginfo = v.get("grid")
    return b, nl, ginfo


def shoot(tag, loc, yaw, pitch, note, settle=SETTLE):
    xf = {"location": {"x": loc[0], "y": loc[1], "z": loc[2]},
          "rotation": {"pitch": pitch, "yaw": yaw, "roll": 0},
          "scale": {"x": 1, "y": 1, "z": 1}}
    log("")
    log("  CAPTURE %-22s cam (%.0f, %.0f, %.0f) yaw %.1f pitch %+.1f"
        % (tag, loc[0], loc[1], loc[2], yaw, pitch))
    log("     %s" % note)
    curve = []
    b64 = ""
    nlab = 0
    ginfo = None
    for i in range(settle):
        yield from gcall(TSET, "SetCameraTransform", {"transform": xf})
        t = submit(lambda: cap(xf))
        if not (yield from await_ticket(t)) or t.error:
            fail("%s frame %d: %s" % (tag, i, t.error))
            return None
        b, nl, g = t.value
        nlab = nl
        ginfo = g
        if not b:
            time.sleep(0.8)
            continue
        b64 = b
        m = png_metrics(b)
        curve.append(m["mean"])
        log("     f%d/%d %dx%d b64=%d mean=%6.2f R=%6.2f G=%6.2f B=%6.2f "
            "R-B=%+6.2f crush=%5.1f%% relflat=%.3f"
            % (i + 1, settle, m["w"], m["h"], m["b64"], m["mean"], m["R"], m["G"],
               m["B"], m["Rb"], 100 * m["crush"], m["relflat"]))
    log("     SETTLE FRAMES = %d/%d (gate min 3)   curve %s"
        % (len(curve), settle, " ".join("%.2f" % c for c in curve)))
    if len(curve) >= 3:
        lo, hi = min(curve[-3:]), max(curve[-3:])
        sp = (hi - lo) / max(hi, 1e-6) * 100.0
        log("     last-3 spread %.3f%% -> %s"
            % (sp, "FLAT / SETTLED" if sp < 1.0 else "STILL MOVING"))
    if ginfo:
        log("     annotation grid the TOOL reports in force: %s" % json.dumps(ginfo))
    log("     labeledActors returned: %d" % nlab)
    if not b64:
        fail("%s: NO FRAME" % tag)
        return None
    p = os.path.join(SHOTS, tag + ".txt").replace("\\", "/")
    yield from gcall(ATOOLS, "write_file", {"file_path": p, "content": b64})
    m = png_metrics(b64)
    log("     -> Saved/shots/%s.txt" % tag)
    log("     12x7 block-mean luminance:")
    for r in m["grid"]:
        log("       " + " ".join("%3d" % v for v in r))
    return m


def discover():
    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    out = []
    for a in subs.get_all_level_actors():
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        c = a.get_editor_property("static_mesh_component")
        m = c.get_editor_property("static_mesh") if c else None
        if m is None:
            continue
        b = m.get_bounds()
        mats = []
        try:
            for i in range(c.get_num_materials()):
                mm = c.get_material(i)
                mats.append(mm.get_name() if mm else "<none>")
        except Exception:                                 # noqa: BLE001
            pass
        out.append({"mesh": m.get_name(), "loc": a.get_actor_location(),
                    "hz": abs(b.box_extent.z) * 2.0,
                    "hx": abs(b.box_extent.x) * 2.0,
                    "hy": abs(b.box_extent.y) * 2.0, "mats": mats})
    floor = next((r for r in out if r["mesh"] == "SM_FactoryFloor_v2"), None)
    walls = sorted([r for r in out if 850 <= r["hz"] <= 950 and abs(r["loc"].z) < 100],
                   key=lambda r: r["loc"].y)
    drums = sorted([r for r in out if 86 <= r["hz"] <= 90
                    and "MetalPlates" in " ".join(r["mats"])],
                   key=lambda r: (r["loc"].x, r["loc"].y))
    return floor, (walls[0] if walls else None), (drums[0] if drums else None), out


def run():
    log("=" * 78)
    log("RENDER GATE FINAL2  2026-09-30  -- the run that gates")
    log("=" * 78)
    ok = unreal.EditorLoadingAndSavingUtils.load_map(
        os.path.join(MAPS, "L_FactoryNight.umap"))
    log("  load_map(L_FactoryNight) -> %s" % bool(ok))
    time.sleep(2.0)
    floor, wall, drum, alls = discover()
    log("  StaticMeshActors in level: %d" % len(alls))
    log("  FLOOR %s %.0fx%.0f cm at (%.0f,%.0f,%.0f) mats=%s"
        % (floor["mesh"], floor["hx"], floor["hy"], floor["loc"].x, floor["loc"].y,
           floor["loc"].z, floor["mats"]))
    log("  WALL  %s height %.0f cm (%.2f m) at (%.0f,%.0f,%.0f) mats=%s"
        % (wall["mesh"], wall["hz"], wall["hz"] / 100.0, wall["loc"].x,
           wall["loc"].y, wall["loc"].z, wall["mats"]))
    log("  DRUM  %s full height %.2f cm at (%.0f,%.0f,%.0f) mats=%s"
        % (drum["mesh"], drum["hz"], drum["loc"].x, drum["loc"].y, drum["loc"].z,
           drum["mats"]))

    # FIX A: UE yaw is degrees(atan2(dy,dx)) from +X toward +Y.  No 180 term.
    def yaw_to(px, py, tx, ty):
        return math.degrees(math.atan2(ty - py, tx - px)) % 360.0

    wx, wy = wall["loc"].x, wall["loc"].y
    close = (700.0, -3400.0, 120.0)
    wide = (700.0, -3000.0, 165.0)
    y_close = yaw_to(close[0], close[1], wx, wy)
    y_wide = yaw_to(wide[0], wide[1], wx, wy)
    log("  FIX A yaw: close %.1f deg, wide %.1f deg  (wall at (%.0f,%.0f))"
        % (y_close, y_wide, wx, wy))
    dl = drum["loc"]
    dcam = (dl.x - 250.0, dl.y, dl.z + drum["hz"] * 0.5 + 18.0)
    log("  drum camera (%.0f,%.0f,%.0f) 250 cm back, mid-height, yaw 0"
        % dcam)

    log("")
    log("PHASE A  selection and show flags cleared, every one read back")
    try:
        unreal.EditorLevelLibrary.select_nothing()
    except Exception as exc:                              # noqa: BLE001
        log("  select_nothing: %s" % exc)
    sel = yield from gcall(TSET, "GetSelectedActors", {})
    log("  selected actors: %d" % (len(sel) if isinstance(sel, list) else -1))
    okg, _ = flags(GIZMO, 0, "gizmo show flags")

    # ------------------------------------------------------------------- LIT set
    log("")
    log("PHASE B  LIT capture of record -- the level's own lights, which is what the")
    log("  player sees.  No temporary light: every intensity tried blacked the frame.")
    m_lit_close = yield from shoot("rg1_lit_floor_close", close, y_close, -30.0,
                                  "floor surface filling the lower frame with the "
                                  "%.0f cm (%.1f m) wall beyond it, LIT"
                                  % (wall["hz"], wall["hz"] / 100.0))
    m_lit_wide = yield from shoot("rg2_lit_floor_wall", wide, y_wide, -14.0,
                                  "eye height 165 cm, floor + 9 m wall + props, LIT")
    m_lit_drum = yield from shoot("rg3_lit_drum", dcam, 0.0, -8.0,
                                  "oil drum %.0f cm at 250 cm, LIT" % drum["hz"])

    # ----------------------------------------------------------------- UNLIT set
    log("")
    log("PHASE C  UNLIT / MATERIAL read.  Not a view mode -- the view mode is")
    log("  unreachable (40/40 toolsets scanned, no setter anywhere).  This is the read")
    log("  a view mode exists to provide, reached through the same show flag the view")
    log("  mode sets.  PostProcessing/Tonemapper/ColorGrading/Bloom are left ON so the")
    log("  albedo is sRGB-encoded and a human can read it.")
    oku, _ = flags(UNLIT, 0, "unlit flags (light removed)")
    if not oku:
        fail("unlit flags not all 0")
    log("  EyeAdaptation is in the set, so auto-exposure is out of the image entirely")
    log("  and the settle curve must come out flat.  The flatness IS the evidence.")

    m_u_close = yield from shoot("rg4_unlit_floor_close", close, y_close, -30.0,
                                 "same pose as rg1, UNLIT albedo")
    m_u_wide = yield from shoot("rg5_unlit_floor_wall", wide, y_wide, -14.0,
                                "same pose as rg2, UNLIT albedo")
    m_u_drum = yield from shoot("rg6_unlit_drum", dcam, 0.0, -8.0,
                                "same pose as rg3, UNLIT albedo")

    # --------------------------------------------------------------- the proofs
    log("")
    log("=" * 78)
    log("THE THREE MEASURED PROOFS THAT THE UNLIT READ IS REAL")
    log("=" * 78)
    for nm, mu, ml in (("floor_close", m_u_close, m_lit_close),
                       ("floor_wall", m_u_wide, m_lit_wide),
                       ("drum", m_u_drum, m_lit_drum)):
        if not (mu and ml):
            continue
        log("")
        log("  %s" % nm)
        log("    1 RED BIAS  lit R-B = %+7.2f   unlit R-B = %+7.2f   "
            "-> lighting %s" % (ml["Rb"], mu["Rb"],
                                "REMOVED" if abs(ml["Rb"]) > abs(mu["Rb"]) + 1.0
                                else "NOT REMOVED"))
        log("    2 BRIGHTNESS lit mean = %6.2f  unlit mean = %6.2f  (%+.1f%%)  "
            "-> albedo is %s" % (ml["mean"], mu["mean"],
                                 (mu["mean"] - ml["mean"]) / max(ml["mean"], 1e-6) * 100.0,
                                 "BRIGHTER without light" if mu["mean"] > ml["mean"]
                                 else "NOT brighter"))
        log("    3 FLATNESS   lit relflat = %.3f  unlit relflat = %.3f  -> falloff %s"
            % (ml["relflat"], mu["relflat"],
               "REMOVED" if mu["relflat"] < ml["relflat"]
               else "NOT removed"))

    log("")
    log("READABILITY OF EACH CAPTURE (0-255 luminance)")
    for nm, m in (("rg1_lit_floor_close", m_lit_close),
                  ("rg2_lit_floor_wall", m_lit_wide),
                  ("rg3_lit_drum", m_lit_drum),
                  ("rg4_unlit_floor_close", m_u_close),
                  ("rg5_unlit_floor_wall", m_u_wide),
                  ("rg6_unlit_drum", m_u_drum)):
        if m:
            log("  %-22s mean=%6.2f  R=%6.2f G=%6.2f B=%6.2f  crush<8=%5.1f%%  "
                "relflat=%.3f  b64=%d"
                % (nm, m["mean"], m["R"], m["G"], m["B"], 100 * m["crush"],
                   m["relflat"], m["b64"]))

    log("")
    log("CLEANUP")
    for n in UNLIT + GIZMO:
        flag(n, 2)
    stuck = ["%s=%s" % (n, unreal.SystemLibrary.get_console_variable_string_value(n))
             for n in UNLIT + GIZMO
             if str(unreal.SystemLibrary.get_console_variable_string_value(n)) != "2"]
    log("  all flags back at 2: %s" % ("OK" if not stuck else stuck))
    try:
        dirty = unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()
        log("  dirty map packages: %d %s  (in memory only; NOT saved)"
            % (len(dirty), [d.get_name() for d in dirty]))
    except Exception as exc:                              # noqa: BLE001
        log("  dirty check unavailable: %s" % exc)
    log("")
    log("  settle frames per capture: %d (gate minimum 3)" % SETTLE)
    log("  failures: %d" % len(FAILS))
    for f in FAILS:
        log("     FAIL %s" % f)
    log("=" * 78)
    return 0 if not FAILS else 1


def _gen():
    try:
        t = submit(connect)
        if (yield from await_ticket(t, 20000)) and not t.error:
            _sid[0] = t.value
            log("  MCP connected")
        else:
            fail("MCP connect failed: %s" % (t.error or "TIMEOUT"))
            return
        yield from run()
    except Exception as exc:                              # noqa: BLE001
        import traceback
        log("UNCAUGHT %s: %s" % (type(exc).__name__, exc))
        log(traceback.format_exc())


def _tick(delta):
    if _g["g"] == "done" or _busy["v"]:
        return
    if _g["g"] is None:
        _g["g"] = _gen()
    _busy["v"] = True
    try:
        next(_g["g"])
    except StopIteration:
        _g["g"] = "done"
        log("PUMP FINISHED.  Editor left OPEN on purpose.")
    except Exception:                                     # noqa: BLE001
        import traceback
        log("PUMP ABORTED:")
        for ln in traceback.format_exc().splitlines():
            log("    " + ln)
        _g["g"] = "done"
    finally:
        _busy["v"] = False


try:
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
except Exception as exc:                                  # noqa: BLE001
    log("keep-alive unavailable: %s" % exc)
unreal.register_slate_post_tick_callback(_tick)
log("render_gate_final2: pump registered")
