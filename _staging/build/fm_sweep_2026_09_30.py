# -*- coding: utf-8 -*-
"""
fm_sweep_2026_09_30.py -- sweep the ground material's UV tiling and MEASURE HF.

WHY THIS FILE EXISTS (the negative result that forced it)
  Removing the three empty TextureSample nodes from M_Concrete002_Ground was real and
  saved (12 expressions -> 6, connect_material_property -> True) and it changed the
  floor by EXACTLY NOTHING:

    fb1 BEFORE  floor mean=197.32 sd=5.68 HF=0.105   (reproduces the published
    fa1 AFTER   floor mean=197.32 sd=5.68 HF=0.105    rg5 197.32 / 0.106 exactly)

  Same session, same pose, same flags.  The wall control in the same frames moved
  slightly (HF 2.048 -> 2.046), so the images are not simply stale.  The floor is
  genuinely rendering a flat field either way.

  So the empty samples were dead weight, not the cause.  What is left, and what the
  brief lists as candidate 3, is TILING.  The mechanism, stated so it can be killed:
  the live chain is TextureCoordinate x Constant -> the samples' UVs.  If that Constant
  is ~26, one texture tile covers 1/26 m = 3.8 cm, so a 1-3 m patch of floor in frame
  contains 26-78 tiles of a 1K texture and the sampler drops to mip 5-7, which IS a
  flat average.  HF 0.1 is what a mipped-to-death texture looks like.  The wall tiles
  far more coarsely and therefore samples a sharp mip, which is why it reads.

  The brief says: "Is the UV tiling scale so large it reads as flat even when
  connected?"  Rather than reason about it, this script SWEEPS it and measures HF for
  each value at one fixed pose.  The value that wins is the value the evidence picks.

  NOTHING IS SAVED HERE.  The material is left dirty in memory; the editor is left
  OPEN and a human/next step saves the winner.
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
LOG = os.path.join(SHOTS, "fm_sweep_log.txt")
MCP = "http://127.0.0.1:8000/mcp"
PROTO = "2025-06-18"
TSET = "EditorToolset.EditorAppToolset"
ATOOLS = "editor_toolset.toolsets.asset.AssetTools"
TIMEOUT = 180
SETTLE = 5
GX, GY = 12, 7

GROUND = "/Game/Art/AC_Concrete002/M_Concrete002_Ground"
WALLM = "/Game/Art/AC_Concrete002/M_Concrete002"
TEX = "/Game/Art/AC_Concrete002/T_Concrete002_Color"

SWEEP = [1.0, 2.0, 4.0, 6.0, 8.0, 12.0, 16.0, 26.0]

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
        unreal.log("[FMS] " + str(m))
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
        elif typ == b"IDAT":
            idat += data
        elif typ == b"IEND":
            break
        pos += 12 + ln
    ch = 3 if ct == 2 else 4
    dec = zlib.decompress(idat)
    stride = w * ch
    bpp = ch
    prev = bytearray(stride)
    gs = [[0] * GX for _ in range(GY)]
    gc = [[0] * GX for _ in range(GY)]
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
        gy = (y * GY // h) if h else 0
        row, crow = gs[gy], gc[gy]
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
            "Rb": round(mR - mB, 2), "crush": round(crush / float(n), 4),
            "relflat": round(sd / max(mu, 1e-6), 4), "grid": grid}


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


def connect():
    sid, raw = _post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                      "params": {"protocolVersion": PROTO, "capabilities": {},
                                 "clientInfo": {"name": "fm-sweep", "version": "1"}}})
    _sse(raw)
    if not sid:
        raise RuntimeError("no Mcp-Session-Id")
    return sid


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
    log("  %-28s -> %s" % (label, "ALL %d = %d" % (len(names), v)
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
    log("  CAPTURE %-26s %s" % (tag, note))
    curve, b64 = [], ""
    for i in range(SETTLE):
        yield from gcall(TSET, "SetCameraTransform", {"transform": xf})
        t = submit(lambda: cap(xf))
        if not (yield from await_ticket(t)) or t.error:
            fail("%s frame %d: %s" % (tag, i, t.error))
            return None
        b = t.value
        if not b:
            time.sleep(0.8)
            continue
        b64 = b
        m = png_metrics(b)
        curve.append(m["mean"])
        log("     f%d/%d mean=%6.2f R-B=%+6.2f crush=%5.1f%% relflat=%.3f"
            % (i + 1, SETTLE, m["mean"], m["Rb"], 100 * m["crush"], m["relflat"]))
    if len(curve) >= 3:
        lo, hi = min(curve[-3:]), max(curve[-3:])
        sp = (hi - lo) / max(hi, 1e-6) * 100.0
        log("     SETTLE %d/%d last-3 spread %.3f%% -> %s"
            % (len(curve), SETTLE, sp, "FLAT/SETTLED" if sp < 1.0 else "STILL MOVING"))
    if not b64:
        fail("%s: NO FRAME" % tag)
        return None
    p = os.path.join(SHOTS, tag + ".txt").replace("\\", "/")
    yield from gcall(ATOOLS, "write_file", {"file_path": p, "content": b64})
    log("     -> Saved/shots/%s.txt" % tag)
    return png_metrics(b64)


# ============================================================ material plumbing
def live_tiling_material(m, label):
    """Report the TextureCoordinate/Multiply/Constant chain and return the Constant."""
    MEL = unreal.MaterialEditingLibrary
    log("")
    log("  ---- %s ----" % label)
    consts, mults, tcs = [], [], []
    for e in MEL.get_material_expressions(m):
        cn = e.get_class().get_name()
        if cn == "MaterialExpressionConstant":
            try:
                v = e.get_editor_property("r")
            except Exception as exc:                         # noqa: BLE001
                v = "raised %s" % type(exc).__name__
            consts.append((e, v))
        elif cn == "MaterialExpressionMultiply":
            mults.append(e)
        elif cn == "MaterialExpressionTextureCoordinate":
            tcs.append(e)
    log("  TextureCoordinate nodes: %d   Multiply: %d   Constant: %d"
        % (len(tcs), len(mults), len(consts)))
    for e, v in consts:
        log("    Constant %-38s r = %s" % (e.get_name(), v))
    for e in tcs:
        try:
            log("    TexCoord    %-38s u_tiling=%s v_tiling=%s index=%s"
                % (e.get_name(), e.get_editor_property("u_tiling"),
                   e.get_editor_property("v_tiling"),
                   e.get_editor_property("coordinate_index")))
        except Exception as exc:                             # noqa: BLE001
            log("    TexCoord read raised %s: %s" % (type(exc).__name__, exc))
    return consts, mults, tcs


def set_const(m, const_expr, value):
    const_expr.set_editor_property("r", float(value))
    unreal.MaterialEditingLibrary.recompile_material(m)
    time.sleep(2.5)


def texture_facts():
    t = unreal.load_asset(TEX)
    log("")
    log("  ---- %s ----" % TEX)
    if t is None:
        fail("%s: load_asset None" % TEX)
        return
    log("    class=%s  %dx%d" % (t.get_class().get_name(),
                                 t.blueprint_get_size_x(), t.blueprint_get_size_y()))
    for p in ("srgb", "compression_settings", "mip_gen_settings", "lod_group",
              "never_stream", "filter", "address_x", "address_y", "max_texture_size"):
        try:
            log("    %-20s = %s" % (p, t.get_editor_property(p)))
        except Exception as exc:                             # noqa: BLE001
            log("    %-20s raised %s: %s" % (p, type(exc).__name__, exc))


# ============================================================ run
def run():
    hdr("GROUND TILING SWEEP  %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    ok = unreal.EditorLoadingAndSavingUtils.load_map(
        r"E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap")
    w = world()
    log("  load_map -> %s ; world = %s" % (bool(ok), w.get_name() if w else None))
    if not w or w.get_name() != "L_FactoryNight":
        fail("wrong world; refusing")
        return

    gm = unreal.load_asset(GROUND)
    wm = unreal.load_asset(WALLM)
    if gm is None or wm is None:
        fail("material load failed")
        return
    texture_facts()
    gconst, gmult, gtc = live_tiling_material(gm, "M_Concrete002_Ground  (FLOOR)")
    wconst, wmult, wtc = live_tiling_material(wm, "M_Concrete002         (WALL CONTROL)")
    if len(gconst) != 1:
        fail("ground has %d Constant nodes, expected 1 after the node cleanup; "
             "the sweep would be ambiguous" % len(gconst))
        return
    target = gconst[0][0]
    log("")
    log("  ground live Constant = %s, current r = %s" % (target.get_name(), gconst[0][1]))

    try:
        unreal.EditorLevelLibrary.select_nothing()
    except Exception as exc:                                 # noqa: BLE001
        log("  select_nothing: %s" % exc)
    flags(GIZMO, 0, "gizmo flags")
    if not flags(UNLIT, 0, "unlit flags"):
        fail("unlit flags did not read back 0")
        return

    xf = {"location": {"x": 700.0, "y": -3000.0, "z": 165.0},
          "rotation": {"pitch": -14.0, "yaw": 256.9, "roll": 0},
          "scale": {"x": 1, "y": 1, "z": 1}}

    hdr("SWEEP -- unlit albedo, identical pose, one capture per tiling value")
    log("  (HF is measured offline from the saved PNG by render_gate_texture_probe.py;")
    log("   the frame mean here is only the settle guard.)")
    for k in SWEEP:
        set_const(gm, target, k)
        tag = "fs_tile_%s" % ("%g" % k).replace(".", "p")
        yield from shoot(tag, xf, "ground UV x %g" % k)

    hdr("RESULT -- nothing was saved; the material is dirty in memory only")
    log("  dirty packages: %s"
        % [d.get_name() for d in
           unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()])
    log("  %d FAIL(S)" % len(FAILS) if FAILS else "  no failures")
    for f in FAILS:
        log("    - %s" % f)
    for n in UNLIT + GIZMO:
        flag(n, 2)
    log("")
    log("PUMP FINISHED -- editor left OPEN.")
    return 0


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
    except Exception as exc:                                 # noqa: BLE001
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
    except Exception:                                         # noqa: BLE001
        log("PUMP ABORTED:")
        for ln in traceback.format_exc().splitlines():
            log("    " + ln)
        _g["g"] = "done"
    finally:
        _busy["v"] = False


try:
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
except Exception as exc:                                      # noqa: BLE001
    log("keep-alive unavailable: %s" % exc)
unreal.register_slate_post_tick_callback(_tick)
log("fm_sweep: pump registered")
