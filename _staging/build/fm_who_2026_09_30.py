# -*- coding: utf-8 -*-
"""
fm_who_2026_09_30.py -- WHICH SURFACE IS THE FLAT FIELD?

THE MEASUREMENT THAT FORCED THIS FILE
  M_Concrete002_Ground was rebuilt from scratch: delete_all_material_expressions, four
  new nodes created, the three T_Concrete002_* textures assigned with their correct
  sampler types, all three UV connections made on the PROBED pin name ('UVs' -- probed,
  not assumed), all three property connections made on MP_BASE_COLOR / MP_NORMAL /
  MP_ROUGHNESS.  Every connect call returned True.  Recompiled.  SAVED.

  The floor's unlit albedo region came back  mean=197.32  sd=5.68  HF=0.104
  which is the SAME value, to every printed digit, that the original broken material
  produced (197.32 / 5.68 / 0.105) and that the published rg5 capture produced
  (197.32 / 0.106).  A material that was just rebuilt from nothing cannot render a
  pixel-identical image to the material it replaced.

  => The flat field in the lower two thirds of that frame is NOT StaticMeshActor_10,
     whatever the material slot says.  The actor census disagrees: the only 120 m flat
     actor in L_FactoryNight is StaticMeshActor_10, mesh SM_FactoryFloor_v2,
     slot0 M_Concrete002_Ground, and there are 0 Brush actors.

  Two tests settle it, and neither of them is an argument:
    A  RAYCAST through the exact capture pose at the probe-rectangle centres, and at a
       grid of points across the lower frame, naming the actor, mesh, material slot and
       distance of whatever is hit.
    B  VISIBILITY ABLATION -- hide StaticMeshActor_10's component and re-capture the
       identical frame.  If the flat field vanishes, it is the floor.  If it remains,
       it is not, and the level has a surface the census never saw.  Visibility is
       restored immediately and the map is NOT saved, so this leaves nothing behind.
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
SETTLE = 3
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


def connect():
    sid, raw = _post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                      "params": {"protocolVersion": PROTO, "capabilities": {},
                                 "clientInfo": {"name": "fm-who", "version": "1"}}})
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
    log("  CAPTURE %-26s %s" % (tag, note))
    curve, b64, last = [], "", None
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
        last = m
        curve.append(m["mean"])
        log("     f%d/%d mean=%6.2f R-B=%+6.2f crush<8=%5.1f%%"
            % (i + 1, SETTLE, m["mean"], m["Rb"], 100 * m["crush"]))
    if len(curve) >= 3:
        lo, hi = min(curve[-3:]), max(curve[-3:])
        log("     SETTLE %d/%d last-3 spread %.3f%%"
            % (len(curve), SETTLE, (hi - lo) / max(hi, 1e-6) * 100.0))
    if not b64:
        fail("%s: NO FRAME" % tag)
        return None
    p = os.path.join(SHOTS, tag + ".txt").replace("\\", "/")
    yield from gcall(ATOOLS, "write_file", {"file_path": p, "content": b64})
    log("     -> Saved/shots/%s.txt" % tag)
    return last


CAM = (700.0, -3000.0, 165.0)
YAW, PITCH = 256.9, -14.0
ASPECT = 1526.0 / 862.0


def ray(px, py):
    """Camera ray for a pixel, matching the capture pose.  Returns (start, end)."""
    cy = math.cos(math.radians(YAW))
    sy = math.sin(math.radians(YAW))
    cp = math.cos(math.radians(PITCH))
    sp = math.sin(math.radians(PITCH))
    fwd = (cp * cy, cp * sy, sp)
    rx, ry, rz = fwd[1], -fwd[0], 0.0
    rl = math.sqrt(rx * rx + ry * ry) or 1.0
    rx, ry, rz = rx / rl, ry / rl, rz / rl
    ux = ry * fwd[2] - rz * fwd[1]
    uy = rz * fwd[0] - rx * fwd[2]
    uz = rx * fwd[1] - ry * fwd[0]
    ndx = (px / 1526.0) * 2.0 - 1.0
    ndy = 1.0 - (py / 862.0) * 2.0
    th = math.tan(math.radians(45.0)) * ndx
    tv = math.tan(math.radians(45.0)) * ndy / ASPECT
    d = (fwd[0] + rx * th + ux * tv, fwd[1] + ry * th + uy * tv,
         fwd[2] + rz * th + uz * tv)
    dl = math.sqrt(sum(c * c for c in d))
    return (unreal.Vector(*CAM),
            unreal.Vector(CAM[0] + d[0] / dl * 150000.0,
                          CAM[1] + d[1] / dl * 150000.0,
                          CAM[2] + d[2] / dl * 150000.0))


def trace_at(px, py, label):
    s, e = ray(px, py)
    try:
        res = unreal.SystemLibrary.line_trace_single(
            world(), s, e, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [],
            unreal.DrawDebugTrace.NONE, True)
    except Exception as exc:                                 # noqa: BLE001
        fail("trace px(%d,%d) raised %s: %s" % (px, py, type(exc).__name__, exc))
        return None
    if not isinstance(res, (list, tuple)) or not res[0]:
        log("    px(%4d,%3d) %-18s NO HIT" % (px, py, label))
        return None
    hr = res[1]
    a = None
    if hasattr(hr, "get_actor"):
        a = hr.get_actor()
    if a is None:
        try:
            a = hr.get_editor_property("actor")
        except Exception:                                    # noqa: BLE001
            a = None
    dist = "?"
    try:
        dist = "%.0f" % hr.get_editor_property("distance")
    except Exception:                                        # noqa: BLE001
        pass
    if a is None:
        log("    px(%4d,%3d) %-18s HIT but no actor; raw=%s" % (px, py, label, hr))
        return None
    extra = ""
    try:
        comp = a.get_editor_property("static_mesh_component")
        if comp:
            sm = comp.get_editor_property("static_mesh")
            mats = [comp.get_material(i).get_name() if comp.get_material(i) else "-"
                    for i in range(comp.get_num_materials())]
            extra = " mesh=%s mats=%s" % (sm.get_name() if sm else None, mats)
    except Exception:                                        # noqa: BLE001
        pass
    log("    px(%4d,%3d) %-18s HIT %-24s %-22s dist=%s%s"
        % (px, py, label, a.get_name(), a.get_class().get_name(), dist, extra))
    return a.get_name()


def run():
    hdr("WHICH SURFACE IS THE FLAT FIELD?  %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    ok = unreal.EditorLoadingAndSavingUtils.load_map(
        r"E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap")
    w = world()
    log("  load_map -> %s ; world = %s" % (bool(ok), w.get_name() if w else None))
    if not w or w.get_name() != "L_FactoryNight":
        fail("wrong world; refusing")
        return

    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    floor = None
    for a in subs.get_all_level_actors():
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        c = a.get_editor_property("static_mesh_component")
        sm = c.get_editor_property("static_mesh") if c else None
        if sm is not None and sm.get_name() == "SM_FactoryFloor_v2":
            floor = a
            break
    if floor is None:
        fail("no SM_FactoryFloor_v2 actor")
        return
    comp = floor.get_editor_property("static_mesh_component")
    log("  floor actor = %s" % floor.get_name())
    for p in ("visible", "bHiddenInGame", "bVisibleInReflectionCaptures",
              "bVisibleInRayTracing", "bRenderInMainPass", "bReceivesDecals"):
        try:
            log("    %-30s = %s" % (p, comp.get_editor_property(p)))
        except Exception as exc:                             # noqa: BLE001
            log("    %-30s raised %s: %s" % (p, type(exc).__name__, exc))
    for label, fn in (("get_collision_enabled()", lambda: comp.get_collision_enabled()),
                      ("get_collision_profile_name()",
                       lambda: comp.get_collision_profile_name())):
        try:
            log("    %-30s = %s" % (label, fn()))
        except Exception as exc:                             # noqa: BLE001
            log("    %-30s raised %s: %s" % (label, type(exc).__name__, exc))

    try:
        unreal.EditorLevelLibrary.select_nothing()
    except Exception as exc:                                 # noqa: BLE001
        log("  select_nothing: %s" % exc)
    flags(GIZMO, 0, "gizmo flags")
    if not flags(UNLIT, 0, "unlit flags"):
        fail("unlit flags did not read back 0")

    # ---------------------------------------------------------------- A: raycast
    hdr("TEST A  RAYCAST at the probe-rectangle centres and across the lower frame")
    log("  (all with the floor visible, so this is the same frame as every earlier capture)")
    log("")
    trace_at(1030, 630, "floor-rect centre")
    trace_at(900, 700, "floor-rect left")
    trace_at(1200, 750, "floor-rect right")
    trace_at(763, 500, "lower centre")
    trace_at(763, 750, "bottom centre")
    trace_at(400, 850, "bottom left")
    trace_at(1100, 850, "bottom right")
    trace_at(410, 135, "WALL rect centre")
    trace_at(200, 200, "wall left")

    xf = {"location": {"x": CAM[0], "y": CAM[1], "z": CAM[2]},
          "rotation": {"pitch": PITCH, "yaw": YAW, "roll": 0},
          "scale": {"x": 1, "y": 1, "z": 1}}

    # ---------------------------------------------------------- B: visibility off
    hdr("TEST B  VISIBILITY ABLATION -- hide the floor actor, shoot the same frame")
    before = yield from shoot("fw1_UNLIT_floor_VISIBLE", xf,
                              "floor actor visible (control for the ablation)")
    vis0 = comp.get_editor_property("visible")
    comp.set_editor_property("visible", False)
    log("  comp.visible %s -> %s" % (vis0, comp.get_editor_property("visible")))
    if comp.get_editor_property("visible") is not False:
        fail("could not hide the floor; the ablation is void")
    time.sleep(1.5)
    after = yield from shoot("fw2_UNLIT_floor_HIDDEN", xf,
                             "floor actor HIDDEN -- if the flat field survives, it is not the floor")
    comp.set_editor_property("visible", vis0)
    log("  comp.visible restored -> %s" % comp.get_editor_property("visible"))

    if before and after:
        hdr("ABLATION RESULT")
        log("  %-34s mean=%7.2f  R-B=%+7.2f  crush<8=%5.1f%%"
            % ("floor VISIBLE", before["mean"], before["Rb"], 100 * before["crush"]))
        log("  %-34s mean=%7.2f  R-B=%+7.2f  crush<8=%5.1f%%"
            % ("floor HIDDEN", after["mean"], after["Rb"], 100 * after["crush"]))
        d = after["mean"] - before["mean"]
        log("")
        log("  delta mean = %+.2f levels" % d)
        log("  OFFLINE CHECK: run render_gate_texture_probe.py on both PNGs.")
        log("  If the FLOOR region HF is unchanged with the floor hidden, the flat")
        log("  field is not the floor and the level contains a surface the actor")
        log("  census never saw.  The probe decides, not this line.")

    for n in UNLIT + GIZMO:
        flag(n, 2)
    log("")
    log("  dirty map packages: %s  (nothing was saved; visibility was restored)"
        % [d.get_name() for d in
           unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()])
    hdr("RESULT")
    log("  %d FAIL(S)" % len(FAILS) if FAILS else "  no failures")
    for f in FAILS:
        log("    - %s" % f)
    log("")
    log("PUMP FINISHED -- editor left OPEN.")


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
log("fm_who: pump registered")
