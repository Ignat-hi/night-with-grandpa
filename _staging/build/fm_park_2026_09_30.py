# -*- coding: utf-8 -*-
"""
fm_park_2026_09_30.py -- the shared-material check.

M_Concrete002_Ground is used by 3 actors in L_FactoryNight (StaticMeshActor_10
SM_FactoryFloor_v2, and StaticMeshActor_5/6 SM_concrete_road_barrier) and the brief
states it is SHARED WITH THE PARK.  This lane rebuilt that material from scratch and
SAVED it, so the park floor has to be measured, not assumed.

For each L_ParkNight actor using M_Concrete002_Ground:
  report mesh, size, UV0 range, mobility, and capture the park floor LIT and UNLIT at a
  pose that actually frames it, so the offline probe can put an HF number on it.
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
LOG = os.path.join(SHOTS, "fm_park_log.txt")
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
        unreal.log("[FMPK] " + str(m))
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
    try:
        raw = base64.b64decode(b64)
    except Exception:                                       # noqa: BLE001
        return None
    if len(raw) < 5000:
        return None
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
    if not idat or w < 16 or h < 16:
        return None
    ch = 3 if ct == 2 else 4
    try:
        dec = zlib.decompress(idat)
    except Exception:                                       # noqa: BLE001
        return None
    stride = w * ch
    if len(dec) < h * (stride + 1):
        return None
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
    low = [v for r in grid[int(GY * 0.55):] for v in r]
    mR, mG, mB = sr / n, sg / n, sb / n
    return {"w": w, "h": h,
            "mean": round((mR * 299 + mG * 587 + mB * 114) / 1000.0, 2),
            "Rb": round(mR - mB, 2), "crush": round(crush / float(n), 4),
            "lowmean": round(sum(low) / max(len(low), 1), 2)}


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
                                 "clientInfo": {"name": "fm-park", "version": "1"}}})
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
    curve, good, last = [], "", None
    for i in range(SETTLE):
        yield from gcall(TSET, "SetCameraTransform", {"transform": xf})
        b = ""
        for attempt in range(3):
            t = submit(lambda: cap(xf))
            if not (yield from await_ticket(t)) or t.error:
                fail("%s frame %d: %s" % (tag, i, t.error))
                return None
            b = t.value
            m = png_metrics(b) if b else None
            if m:
                good, last = b, m
                curve.append(m["mean"])
                log("     f%d/%d try%d OK %dx%d mean=%6.2f floor-band=%6.2f R-B=%+6.2f"
                    % (i + 1, SETTLE, attempt + 1, m["w"], m["h"], m["mean"],
                       m["lowmean"], m["Rb"]))
                break
            log("     f%d/%d try%d TRUNCATED" % (i + 1, SETTLE, attempt + 1))
            time.sleep(0.6)
    if len(curve) >= 3:
        lo, hi = min(curve[-3:]), max(curve[-3:])
        log("     SETTLE %d/%d last-3 spread %.3f%%"
            % (len(curve), SETTLE, (hi - lo) / max(hi, 1e-6) * 100.0))
    if not good:
        fail("%s: no decodable frame" % tag)
        return None
    p = os.path.join(SHOTS, tag + ".txt").replace("\\", "/")
    yield from gcall(ATOOLS, "write_file", {"file_path": p, "content": good})
    log("     -> Saved/shots/%s.txt" % tag)
    return last


def run():
    hdr("SHARED-MATERIAL CHECK: the PARK floor  %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    ok = unreal.EditorLoadingAndSavingUtils.load_map(
        r"E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap")
    w = world()
    log("  load_map -> %s ; world = %s" % (bool(ok), w.get_name() if w else None))
    if not w or w.get_name() != "L_ParkNight":
        fail("wrong world; refusing")
        return

    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = subs.get_all_level_actors()
    log("  L_ParkNight actors = %d" % len(actors))
    aaa = [a for a in actors if a.get_name().startswith("AAA_")]
    log("  actors named AAA_* = %d" % len(aaa))
    users, big = [], []
    for a in actors:
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        c = a.get_editor_property("static_mesh_component")
        sm = c.get_editor_property("static_mesh") if c else None
        if sm is None:
            continue
        names = []
        hit = False
        for i in range(c.get_num_materials()):
            mm = c.get_material(i)
            n = mm.get_name() if mm else "<none>"
            names.append(n)
            if n == "M_Concrete002_Ground":
                hit = True
        if hit:
            users.append((a, c, sm, names))
        bb = sm.get_bounds()
        if abs(bb.box_extent.x) * 2 > 3000 and abs(bb.box_extent.z) * 2 < 80:
            big.append((a, sm, names, bb))
    log("")
    log("  L_ParkNight actors using M_Concrete002_Ground: %d" % len(users))
    for (a, c, sm, names) in users:
        bb = sm.get_bounds()
        log("    %-28s mesh=%-26s %.0fx%.0fx%.0f cm loc=(%.0f,%.0f,%.0f) "
            "mobility=%s mats=%s"
            % (a.get_name(), sm.get_name(), abs(bb.box_extent.x) * 2,
               abs(bb.box_extent.y) * 2, abs(bb.box_extent.z) * 2,
               a.get_actor_location().x, a.get_actor_location().y,
               a.get_actor_location().z, c.get_editor_property("mobility"), names))
        md = None
        try:
            md = sm.get_static_mesh_description(0)
        except Exception as exc:                             # noqa: BLE001
            log("        MeshDescription raised %s: %s" % (type(exc).__name__, exc))
        if md is not None:
            nvi = md.get_vertex_instance_count()
            us, vs = [], []
            for i in range(min(nvi, 1200)):
                try:
                    v = md.get_vertex_instance_uv(unreal.VertexInstanceID(i), 0)
                except Exception:                            # noqa: BLE001
                    break
                us.append(v.x)
                vs.append(v.y)
            if us:
                log("        UV0 U %.4f..%.4f (range %.4f)  V %.4f..%.4f (range %.4f)"
                    % (min(us), max(us), max(us) - min(us),
                       min(vs), max(vs), max(vs) - min(vs)))
            else:
                log("        UV0 UNREADABLE")
    log("")
    log("  L_ParkNight large flat plates (>30 m, <80 cm thick): %d" % len(big))
    for (a, sm, names, bb) in big:
        log("    %-28s mesh=%-26s %.0f x %.0f cm at z=%.0f  mats=%s"
            % (a.get_name(), sm.get_name(), abs(bb.box_extent.x) * 2,
               abs(bb.box_extent.y) * 2, a.get_actor_location().z, names))

    log("")
    log("  EVERY StaticMeshActor in the park with its material -- so the park's actual")
    log("  ground surface is NAMED rather than guessed:")
    for a2 in actors:
        if a2.get_class().get_name() != "StaticMeshActor":
            continue
        c2 = a2.get_editor_property("static_mesh_component")
        sm2 = c2.get_editor_property("static_mesh") if c2 else None
        if sm2 is None:
            continue
        bb2 = sm2.get_bounds()
        nms = []
        for i in range(c2.get_num_materials()):
            mm = c2.get_material(i)
            nms.append(mm.get_name() if mm else "-")
        log("    %-26s %-30s %8.0f x %8.0f x %7.0f cm  z=%7.0f  %s"
            % (a2.get_name(), sm2.get_name(), abs(bb2.box_extent.x) * 2,
               abs(bb2.box_extent.y) * 2, abs(bb2.box_extent.z) * 2,
               a2.get_actor_location().z, ",".join(nms)))

    # pick the biggest M_Concrete002_Ground user (>=, not >, so the largest qualifies)
    target = None
    if users:
        rk = sorted(users, key=lambda u: abs(u[2].get_bounds().box_extent.x) * 2,
                    reverse=True)
        target = (rk[0][0], rk[0][2], rk[0][2].get_bounds())
        log("")
        log("  park's largest M_Concrete002_Ground user: %s (mesh %s)"
            % (target[0].get_name(), target[1].get_name()))
    if target is None:
        fail("no M_Concrete002_Ground actor in L_ParkNight")
        return
    a, sm, bb = target
    loc = a.get_actor_location()
    log("")
    log("  posing on the largest ground plate %s at (%.0f,%.0f,%.0f)"
        % (a.get_name(), loc.x, loc.y, loc.z))
    camx, camy = loc.x + 400.0, loc.y - 900.0
    camz = loc.z + 250.0
    xf = {"location": {"x": camx, "y": camy, "z": camz},
          "rotation": {"pitch": -22.0, "yaw": 24.0, "roll": 0},
          "scale": {"x": 1, "y": 1, "z": 1}}
    try:
        unreal.EditorLevelLibrary.select_nothing()
    except Exception as exc:                                 # noqa: BLE001
        log("  select_nothing: %s" % exc)
    for n in GIZMO:
        flag(n, 0)

    lit = yield from shoot("fp1_PARK_LIT_ground_floor", xf,
                           "park, LIT, M_Concrete002_Ground after this lane's rebuild")
    rb = {n: flag(n, 0) for n in UNLIT}
    bad = [k for k, v in rb.items() if str(v) != "0"]
    log("  unlit flags -> %s" % (bad if bad else "ALL 0"))
    unl = yield from shoot("fp2_PARK_UNLIT_ground_floor", xf,
                           "park, UNLIT albedo, same pose")
    for n in UNLIT + GIZMO:
        flag(n, 2)
    log("  flags restored")

    hdr("PARK TABLE")
    log("  %-30s %-9s %-12s %s" % ("capture", "mean", "floor-band", "R-B"))
    for nm, m in (("fp1 PARK LIT", lit), ("fp2 PARK UNLIT", unl)):
        if m:
            log("  %-30s %-9.2f %-12.2f %+.2f" % (nm, m["mean"], m["lowmean"], m["Rb"]))
    log("")
    log("  dirty packages: %s  (L_ParkNight is NOT in this lane's write scope and was"
        % [d.get_name() for d in
           unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()])
    log("  opened read-only; nothing is saved from this script)")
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
log("fm_park: pump registered")
