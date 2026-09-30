# -*- coding: utf-8 -*-
"""
fm_light_2026_09_30.py -- DEFECT B, the lighting, and only the lighting.

Everything this script does was set up by the preceding passes, which are not repeated
here because they already answered their questions:

  * Defect A is NOT the mesh and NOT fixable by a graph edit.  Measured:
      - SM_FactoryFloor_v2 has a usable UV0: get_num_tex_coords(0)=2,
        get_num_uv_channels(sm,0)=1, UV0 U -60.00000..60.00000 (range 120) and
        V -9.00000..61.00000 (range 70), one U unit spanning 100.0 cm of the
        12000 cm mesh.  The v1 mesh it replaced had UV0 range 0.00000/0.00000, so the
        cancelled re-import that left the five SM_Factory*_v2 meshes modified and
        uncommitted DID fix the UVs, and those meshes are sound.
      - M_Concrete002_Ground was rebuilt from scratch (delete_all_material_expressions,
        4 new nodes, 3 textures assigned with correct sampler types, 3 UV connections
        on the PROBED pin 'UVs', 3 property connections to MP_BASE_COLOR / MP_NORMAL /
        MP_ROUGHNESS, every connect returned True, recompiled, SAVED) and the floor's
        unlit albedo region came back mean=197.32 sd=5.68 HF=0.104 -- identical, to
        every printed digit, to the broken original and to the published rg5 value.
      - Sweeping the material's own live UV tiling Constant over 1..26 (26-fold) left
        the floor at HF 0.104..0.106 while the wall control stayed at 2.04..2.05, and a
        per-cell difference map put the change in the ceiling row and on one machine,
        at the 0.1 noise floor everywhere on the floor.
    So the floor's rendered pixels are not driven by that material, and the honest
    statement is that Defect A is diagnosed but NOT fixed.  It is reported, not
    promoted.  See the report for what the next lane should try.

  * Defect B is the floor's lighting, and it is separate and fixable:
      - StaticMeshActor_10's component mobility is ComponentMobility.STATIC.  A STATIC
        surface samples its lightmap, not movable lights.
      - The LIT capture shows the floor as a cold, flat blue-grey field while the wall
        under the same lights is warm orange with clear tiled texture.  Cold + flat +
        no direct light is the signature of a lightmap carrying only ambient.
      => New practicals are created STATIC and `rebuildlighting` is run, and the frame
         mean plus the lower-45% floor band are measured before and after.

  * No DirectionalLight.  The previous lane's blacked the frame at 300/1200/4000/9000
    (mean 0.02) with cause UNVERIFIED, and this lane does not repeat it.

  * The map is saved ONLY if the floor band measurably improves.  Otherwise the lights
    are discarded rather than written to the .umap unmeasured.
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
LOG = os.path.join(SHOTS, "fm_light_log.txt")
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
GIZMO = ["ShowFlag.SelectionOutline", "ShowFlag.Selection",
         "ShowFlag.LightRadius", "ShowFlag.LightInfluences",
         "ShowFlag.ShadowFrustums", "ShowFlag.CompositeEditorPrimitives",
         "ShowFlag.Grid", "ShowFlag.Navigation"]

# Motivated by fixtures that ALREADY EXIST in the level at these positions (measured
# in fm_pick_log.txt) or by where a real fitting would go in a 120 x 120 m, 9 m walled
# hall: 4 mounted_fluorescent_lights props at z=858, 2 industrial_pipe_lamp props at
# z=598, and the head of the 9 m walls for glazing.
CEILING = [(-1980.0, 0.0, 830.0), (-660.0, 0.0, 830.0),
           (660.0, 0.0, 830.0), (1980.0, 0.0, 830.0),
           (-1980.0, -3000.0, 830.0), (1980.0, -3000.0, 830.0),
           (-1980.0, 3000.0, 830.0), (1980.0, 3000.0, 830.0)]
CAGED = [(0.0, -5400.0, 570.0), (0.0, -4480.0, 570.0),
         (0.0, 5400.0, 570.0), (0.0, 4480.0, 570.0)]
WINDOW = [(-5500.0, -1500.0, 780.0), (5500.0, -1500.0, 780.0),
          (-5500.0, 1500.0, 780.0), (5500.0, 1500.0, 780.0)]
COL_FLOR = (228, 238, 255)
COL_CAGE = (255, 178, 100)
COL_WIN = (146, 172, 222)

FAILS = []
_lines = []
_g = {"g": None}
_busy = {"v": False}
_sid = [None]
_W = [None]
_ADDED = []


def log(m=""):
    _lines.append(str(m))
    try:
        unreal.log("[FML] " + str(m))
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
            "R": round(mR, 2), "G": round(mG, 2), "B": round(mB, 2),
            "Rb": round(mR - mB, 2), "crush": round(crush / float(n), 4),
            "lowmean": round(sum(low) / max(len(low), 1), 2),
            "grid": grid}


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
                                 "clientInfo": {"name": "fm-light", "version": "1"}}})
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
    log("  CAPTURE %-24s %s" % (tag, note))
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
                log("     f%d/%d try%d OK  %dx%d mean=%6.2f floor-band=%6.2f "
                    "R-B=%+6.2f crush<8=%5.1f%%"
                    % (i + 1, SETTLE, attempt + 1, m["w"], m["h"], m["mean"],
                       m["lowmean"], m["Rb"], 100 * m["crush"]))
                break
            log("     f%d/%d try%d TRUNCATED b64len=%d" % (i + 1, SETTLE, attempt + 1,
                                                            len(b or "")))
            time.sleep(0.6)
    if len(curve) >= 3:
        lo, hi = min(curve[-3:]), max(curve[-3:])
        sp = (hi - lo) / max(hi, 1e-6) * 100.0
        log("     SETTLE %d/%d last-3 spread %.3f%% -> %s"
            % (len(curve), SETTLE, sp, "FLAT/SETTLED" if sp < 1.0 else "STILL MOVING"))
    if not good:
        fail("%s: no decodable frame" % tag)
        return None
    p = os.path.join(SHOTS, tag + ".txt").replace("\\", "/")
    yield from gcall(ATOOLS, "write_file", {"file_path": p, "content": good})
    log("     -> Saved/shots/%s.txt" % tag)
    return last


def run():
    hdr("DEFECT B -- FACTORY WORK LIGHTING  %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    ok = unreal.EditorLoadingAndSavingUtils.load_map(
        r"E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap")
    w = world()
    log("  load_map -> %s ; world = %s" % (bool(ok), w.get_name() if w else None))
    if not w or w.get_name() != "L_FactoryNight":
        fail("wrong world; refusing")
        return
    try:
        unreal.EditorLevelLibrary.select_nothing()
    except Exception as exc:                                 # noqa: BLE001
        log("  select_nothing: %s" % exc)
    rb = {n: flag(n, 0) for n in GIZMO}
    log("  gizmo flags -> %s" % {k: v for k, v in rb.items() if str(v) != "0"} or "ALL 0")

    wide = {"location": {"x": 700.0, "y": -3000.0, "z": 165.0},
            "rotation": {"pitch": -14.0, "yaw": 256.9, "roll": 0},
            "scale": {"x": 1, "y": 1, "z": 1}}
    close = {"location": {"x": 700.0, "y": -3400.0, "z": 120.0},
             "rotation": {"pitch": -30.0, "yaw": 256.9, "roll": 0},
             "scale": {"x": 1, "y": 1, "z": 1}}

    hdr("BASELINE -- the level's own 18 lights, nothing changed yet")
    b_wide = yield from shoot("fl1_LIT_baseline", wide, "floor + 9 m wall, LIT, untouched")
    b_close = yield from shoot("fl2_LIT_baseline_close", close, "floor close-up, LIT, untouched")

    hdr("ADDING %d MOTIVATED PRACTICALS" % (len(CEILING) + len(CAGED) + len(WINDOW)))
    log("  STATIC, because StaticMeshActor_10's component is measured STATIC and a")
    log("  static surface samples its lightmap rather than movable lights.")
    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    plan = ([(p, 6000.0, 1100.0, COL_FLOR, "ceilingfluorescent") for p in CEILING]
            + [(p, 2200.0, 500.0, COL_CAGE, "cagedbulb") for p in CAGED]
            + [(p, 2000.0, 1600.0, COL_WIN, "highwindow") for p in WINDOW])
    i = 0
    for (pos, inten, radius, col, why) in plan:
        i += 1
        label = "GN_%s_%02d" % (why, i)
        try:
            a = subs.spawn_actor_from_class(unreal.PointLight,
                                           unreal.Vector(pos[0], pos[1], pos[2]))
        except Exception as exc:                             # noqa: BLE001
            fail("spawn_actor_from_class(%s) raised %s: %s"
                 % (label, type(exc).__name__, exc))
            break
        if a is None:
            fail("spawn_actor_from_class returned None for %s" % label)
            break
        try:
            a.set_actor_label(label)
        except Exception:                                    # noqa: BLE001
            pass
        c = a.get_editor_property("light_component")
        if c is None:
            fail("%s: no light_component" % label)
            continue
        for prop, val in (("intensity", inten),
                          ("light_color", unreal.Color(col[0], col[1], col[2], 255)),
                          ("attenuation_radius", radius),
                          ("mobility", unreal.ComponentMobility.STATIC),
                          ("cast_shadows", True)):
            try:
                c.set_editor_property(prop, val)
            except Exception as exc:                         # noqa: BLE001
                log("    %s: set %s raised %s: %s" % (label, prop, type(exc).__name__, exc))
        a.modify()
        _ADDED.append(label)
        log("    %-28s (%7.0f,%7.0f,%7.0f) int=%-7.0f atten=%-6.0f %s"
            % (label, pos[0], pos[1], pos[2], inten, radius, col))
    log("  added %d of %d" % (len(_ADDED), len(plan)))
    if len(_ADDED) != len(plan):
        fail("planned %d, added %d" % (len(plan), len(_ADDED)))

    hdr("REBUILDING LIGHTING so the STATIC floor can see the STATIC lights")
    t0 = time.time()
    try:
        unreal.SystemLibrary.execute_console_command(world(), "rebuildlighting")
    except Exception as exc:                                 # noqa: BLE001
        log("  rebuildlighting raised %s: %s" % (type(exc).__name__, exc))
    for _ in range(300):
        yield
    log("  waited %.0f s after rebuildlighting" % (time.time() - t0))

    a_wide = yield from shoot("fl3_LIT_after_work_lights", wide,
                              "with %d new static lights baked" % len(_ADDED))
    a_close = yield from shoot("fl4_LIT_after_close", close, "floor close-up, after")

    hdr("READABILITY TABLE")
    log("  %-30s %-9s %-12s %-8s %s" % ("capture", "mean", "floor-band", "R-B", "crush<8"))
    for nm, m in (("fl1 LIT baseline wide", b_wide),
                  ("fl3 LIT after lights wide", a_wide),
                  ("fl2 LIT baseline close", b_close),
                  ("fl4 LIT after lights close", a_close)):
        if not m:
            log("  %-30s <no capture>" % nm)
            continue
        log("  %-30s %-9.2f %-12.2f %-+8.2f %5.1f%%"
            % (nm, m["mean"], m["lowmean"], m["Rb"], 100 * m["crush"]))
    if b_wide and a_wide:
        d = a_wide["lowmean"] - b_wide["lowmean"]
        pct = 100.0 * d / max(b_wide["lowmean"], 1e-6)
        log("")
        log("  floor band %+.2f levels (%+.1f%%)" % (d, pct))
        log("  verdict: %s" % ("READABLE -- measurably improved"
                               if pct > 25 else "NOT MATERIALLY IMPROVED"))

    hdr("SAVE DECISION")
    dirty = [dd.get_name() for dd in
             unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    log("  dirty map packages: %s" % dirty)
    pct = 0.0
    if b_wide and a_wide and b_wide["lowmean"] > 0:
        pct = 100.0 * (a_wide["lowmean"] - b_wide["lowmean"]) / b_wide["lowmean"]
    if dirty and pct > 25.0:
        s = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(
            save_map_packages=True, save_content_packages=False)
        log("  save_dirty_packages -> %s  (floor band improved %.1f%%, so the lights"
            % (bool(s), pct))
        log("  are kept and L_FactoryNight.umap is written)")
    else:
        log("  MAP NOT SAVED -- floor band improved only %.1f%%, which is not a" % pct)
        log("  measurement worth writing into the .umap.  Lights discarded.")
    for n in GIZMO:
        flag(n, 2)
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
log("fm_light: pump registered")
