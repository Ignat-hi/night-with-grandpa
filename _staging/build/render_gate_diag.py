# -*- coding: utf-8 -*-
"""
render_gate_diag.py -- answer, by measurement, the questions that block the render gate.

Run 1 of render_gate_capture.py produced three findings that must be resolved before a
capture run can be trusted, and this file resolves exactly those three.  It captures
nothing it does not have to, and it prints a verdict per question.

  Q1  Does `unreal.SystemLibrary.execute_console_command` execute ANYTHING in this
      editor?  Run 1 issued `set ShowFlag.Grid 0` and every show flag still read back
      2, which is either a dead exec API or a wrong command syntax.  These are very
      different problems, so: exec a plain cvar and read it back.

  Q2  Which command syntax actually reaches a cvar / a show flag?  Six syntaxes are
      tried against one ordinary cvar and against ShowFlag.Lighting, each read back.

  Q3  Is there a real view-mode route at all?  `viewmode material` and `viewmode 8`
      are tried with a numeric before/after image mean, because exec returns None and
      a None return proves nothing.

  Q4  Fallback if no view mode: does an albedo read exist WITHOUT cvars?  A
      SceneCapture2D with CaptureSource = SCS_BaseColor is the base-colour buffer,
      which is exactly the MATERIAL read, and it needs no cvar at all.  This probes
      whether the enum member and the pixel read-back exist in 5.8.

  Q5  A DirectionalLight can be spawned and its intensity actually moved?  Run 1 died
      on `light_color`: the error was "Cannot nativize 'LinearColor' as 'Color'", so
      LightColor is an FColor, not an FLinearColor.  Fixed to unreal.Color and proven
      by a numeric image response.

Every MCP call goes through gcall() and every capture through a worker thread.  The
game thread must never block: run 1 deadlocked on exactly that, measured.
"""

import base64
import json
import os
import struct
import threading
import time
import urllib.request
import zlib

import unreal

SHOTS = r"E:\GNight\Saved\shots"
MAPS = r"E:\GNight\Content\GrandpaNight\Maps"
LOG = os.path.join(SHOTS, "render_gate_diag_log.txt")
MCP = "http://127.0.0.1:8000/mcp"
PROTO = "2025-06-18"
TSET = "EditorToolset.EditorAppToolset"
ATOOLS = "editor_toolset.toolsets.asset.AssetTools"
TIMEOUT = 180
ANNOT = {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0,
         "maxLabelDistance": 0,
         "classFilter": {"refPath": "/Script/Engine.StaticMeshActor"},
         "maxLabels": 0}

_lines = []
_g = {"g": None}
_busy = {"v": False}
_sid = [None]
_W = [None]


def log(m=""):
    _lines.append(str(m))
    try:
        unreal.log("[RGX] " + str(m))
    except Exception:                                     # noqa: BLE001
        pass
    try:
        with open(LOG, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except Exception as exc:                              # noqa: BLE001
        print("log write failed: %s: %s" % (type(exc).__name__, exc))


# ------------------------------------------------------------------ png metrics
def png_mean(b64):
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
        return -1.0
    ch = 3 if ct == 2 else 4
    dec = zlib.decompress(idat)
    stride = w * ch
    bpp = ch
    prev = bytearray(stride)
    tot = 0.0
    n = 0
    p = 0
    for y in range(0, h, 2):            # every 2nd row: ample for a mean
        p = y * (stride + 1)
        f = dec[p]
        p += 1
        line = bytearray(dec[p:p + stride])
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
        for x in range(0, w, 4):
            o = x * ch
            tot += (line[o] * 299 + line[o + 1] * 587 + line[o + 2] * 114) // 1000
            n += 1
        prev = line
    return round(tot / n, 3) if n else -1.0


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
            import traceback
            t.error = "%s: %s" % (type(exc).__name__, exc)
            t.error += "\n" + traceback.format_exc()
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
                                 "clientInfo": {"name": "render-gate-diag",
                                                "version": "1"}}})
    _sse(raw)
    if not sid:
        raise RuntimeError("no Mcp-Session-Id")
    return sid


# ------------------------------------------------------------------ exec / cvar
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


def cc(cmd):
    try:
        return repr(unreal.SystemLibrary.execute_console_command(world(), cmd))
    except Exception as exc:                              # noqa: BLE001
        return "EXC %s: %s" % (type(exc).__name__, exc)


def cvar_s(n):
    try:
        return unreal.SystemLibrary.get_console_variable_string_value(n)
    except Exception as exc:                              # noqa: BLE001
        return "EXC %s" % type(exc).__name__


def cvar_i(n):
    try:
        return unreal.SystemLibrary.get_console_variable_int_value(n)
    except Exception as exc:                              # noqa: BLE001
        return "EXC %s" % type(exc).__name__


def cvar_f(n):
    try:
        return unreal.SystemLibrary.get_console_variable_float_value(n)
    except Exception as exc:                              # noqa: BLE001
        return "EXC %s" % type(exc).__name__


# ------------------------------------------------------------------- capture
def cap(xf):
    v = call(TSET, "CaptureViewport",
             {"captureTransform": xf, "annotations": ANNOT, "bShowUI": False})
    b = ""
    if isinstance(v, dict):
        b = (v.get("image") or {}).get("data") or ""
    return b


POSE = {"location": {"x": 900.0, "y": 900.0, "z": 150.0},
        "rotation": {"pitch": -34.0, "yaw": 45.0, "roll": 0},
        "scale": {"x": 1, "y": 1, "z": 1}}


def grab(tag, save=False, settle=3):
    """settle frames then one kept frame; returns (b64, mean, mean_curve)."""
    curve = []
    b64 = ""
    for i in range(settle):
        yield from gcall(TSET, "SetCameraTransform", {"transform": POSE})
        t = submit(lambda: cap(POSE))
        if not (yield from await_ticket(t)):
            log("  %s: capture %d hung" % (tag, i))
            return "", -1.0, curve
        if t.error:
            log("  %s: capture %d error %s" % (tag, i, t.error.splitlines()[0]))
            return "", -1.0, curve
        if t.value:
            b64 = t.value
            m = png_mean(b64)
            curve.append(m)
            log("     %s frame %d/%d  mean=%.2f  b64=%d"
                % (tag, i + 1, settle, m, len(b64)))
    if save and b64:
        p = os.path.join(SHOTS, tag + ".txt").replace("\\", "/")
        yield from gcall(ATOOLS, "write_file", {"file_path": p, "content": b64})
        log("     -> Saved/shots/%s.txt (%d chars)" % (tag, len(b64)))
    return b64, (curve[-1] if curve else -1.0), curve


def run():
    log("=" * 78)
    log("RENDER GATE DIAGNOSTIC  2026-09-30")
    log("=" * 78)
    ok = unreal.EditorLoadingAndSavingUtils.load_map(
        os.path.join(MAPS, "L_FactoryNight.umap"))
    log("  load_map -> %s" % bool(ok))
    time.sleep(2.0)

    # ------------------------------------------------------------------- Q1 / Q2
    log("")
    log("Q1/Q2  does execute_console_command reach a cvar, and with what syntax?")
    log("  baseline r.ScreenPercentage = %s (int %s)"
        % (cvar_s("r.ScreenPercentage"), cvar_i("r.ScreenPercentage")))
    for cmd in ("set r.ScreenPercentage 77",
                "r.ScreenPercentage 77",
                "r.ScreenPercentage 78",
                "Set r.ScreenPercentage 79"):
        r = cc(cmd)
        log("  exec %-34s -> %-8s  readback int=%s str=%s"
            % (cmd, r, cvar_i("r.ScreenPercentage"), cvar_s("r.ScreenPercentage")))
    log("")
    log("  ShowFlag.Lighting baseline = %s" % cvar_s("ShowFlag.Lighting"))
    for cmd in ("set ShowFlag.Lighting 0",
                "ShowFlag.Lighting 0",
                "SHOW_Lighting 0",
                "show Lighting",
                "ShowFlag.Lighting 1"):
        r = cc(cmd)
        log("  exec %-34s -> %-8s  readback=%s" % (cmd, r, cvar_s("ShowFlag.Lighting")))
    log("  ShowFlag.Grid    baseline = %s" % cvar_s("ShowFlag.Grid"))
    for cmd in ("set ShowFlag.Grid 0", "ShowFlag.Grid 0", "SHOW_Grid 0"):
        r = cc(cmd)
        log("  exec %-34s -> %-8s  readback=%s" % (cmd, r, cvar_s("ShowFlag.Grid")))

    # ------------------------------------------------------------------------ Q3
    log("")
    log("Q3  is a real view mode reachable?  numeric before/after, exec returns None")
    _b, m0, _c = yield from grab("baseline", settle=3)
    log("  baseline mean = %.2f" % m0)
    for cmd in ("viewmode material", "viewmode 8", "viewmode lit", "viewmode 1"):
        cc(cmd)
        _b, m1, _c = yield from grab("after", settle=3)
        d = (m1 - m0) / max(m0, 1e-6) * 100.0
        log("  after %-20s mean=%8.2f   delta vs baseline = %+7.2f%%  %s"
            % (cmd, m1, d,
               "CHANGED" if abs(d) > 3.0 else "no change"))
    cc("viewmode lit")
    _b, mbase2, _c = yield from grab("relit", settle=3)
    log("  relit mean = %.2f" % mbase2)

    # ------------------------------------------------------------------------ Q5
    log("")
    log("Q5  can a DirectionalLight be spawned and its intensity moved?")
    light = None
    try:
        cls = unreal.load_class(None, "/Script/Engine.DirectionalLight")
        a = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
            cls, unreal.Vector(600.0, 600.0, 1800.0), unreal.Rotator(roll=0.0, pitch=-55.0, yaw=45.0))
        log("  spawned: %s" % (a.get_name() if a else None))
        comp = a.get_component_by_class(unreal.DirectionalLightComponent)
        log("  component: %s" % (type(comp).__name__ if comp else None))
        for prop, val in (("intensity", 0.0),):
            comp.set_editor_property(prop, val)
        log("  set intensity=0 ok -> readback %s"
            % comp.get_editor_property("intensity"))
        try:
            comp.set_editor_property("light_color",
                                     unreal.Color(255, 255, 255, 255))
            log("  set light_color=unreal.Color(255,255,255,255) ok  <-- FColor, "
                "not LinearColor (run 1's crash)")
        except Exception as exc:                          # noqa: BLE001
            log("  light_color FColor FAILED: %s" % exc)
        try:
            comp.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            log("  mobility MOVABLE ok")
        except Exception as exc:                          # noqa: BLE001
            log("  mobility failed: %s" % exc)
        light = comp
    except Exception as exc:                              # noqa: BLE001
        log("  light spawn FAILED: %s: %s" % (type(exc).__name__, exc))

    if light is not None:
        light.set_editor_property("intensity", 0.0)
        _b, l0, _c = yield from grab("light0", settle=3)
        log("  LIT, temp light intensity 0    -> mean %.2f" % l0)
        light.set_editor_property("intensity", 20000.0)
        _b, l1, _c = yield from grab("light20k", settle=3, save=True)
        log("  LIT, temp light intensity 20000 -> mean %.2f" % l1)
        if l0 > 0:
            d = (l1 - l0) / l0 * 100.0
            log("  >>> light response = %+.2f%%  -> %s"
                % (d, "LIGHT WORKS" if abs(d) > 5.0 else "NO RESPONSE"))
        try:
            unreal.get_editor_subsystem(
                unreal.EditorActorSubsystem).destroy_actor(a)
            log("  temp light destroyed")
        except Exception as exc:                          # noqa: BLE001
            log("  destroy failed: %s" % exc)

    # ------------------------------------------------------------------------ Q4
    log("")
    log("Q4  fallback albedo route that needs no cvar: SceneCapture2D / SCS_BaseColor")
    try:
        names = [n for n in dir(unreal.SceneCaptureSource)]
        log("  unreal.SceneCaptureSource members: %s" % names)
        base = [n for n in names if "BaseColor" in n]
        log("  BaseColor members: %s" % base)
    except Exception as exc:                              # noqa: BLE001
        log("  unreal.SceneCaptureSource unavailable: %s" % exc)
    for nm in ("KismetRenderingLibrary", "SceneCapture2D",
               "TextureRenderTarget2D", "EditorLevelLibrary"):
        log("  has unreal.%-26s %s" % (nm, hasattr(unreal, nm)))
    try:
        log("  unreal.EditorLevelLibrary members: %s"
            % [n for n in dir(unreal.EditorLevelLibrary) if not n.startswith("_")])
    except Exception as exc:                              # noqa: BLE001
        log("  EditorLevelLibrary dir failed: %s" % exc)
    for nm in ("LevelEditorSubsystem", "UnrealEditorSubsystem"):
        log("  has unreal.%-26s %s" % (nm, hasattr(unreal, nm)))
    if hasattr(unreal, "LevelEditorSubsystem"):
        try:
            log("  LevelEditorSubsystem members: %s"
                % [n for n in dir(unreal.LevelEditorSubsystem)
                   if not n.startswith("_")])
        except Exception as exc:                          # noqa: BLE001
            log("  dir failed: %s" % exc)

    log("")
    log("DIAG DONE")
    log("=" * 78)
    return 0


def _gen():
    try:
        t = submit(connect)
        if (yield from await_ticket(t, 20000)) and not t.error:
            _sid[0] = t.value
            log("  MCP connected")
        else:
            log("  MCP connect failed: %s" % (t.error or "TIMEOUT"))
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
        log("PUMP FINISHED")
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
log("render_gate_diag: pump registered")
