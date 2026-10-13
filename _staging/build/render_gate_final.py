# -*- coding: utf-8 -*-
"""
render_gate_final.py -- the capture run, with the two bugs from run 1 and run 2 fixed.

WHAT RUN 2 (render_gate_diag.py) MEASURED, and what this file therefore does differently
----------------------------------------------------------------------------------------
  FIX 1  the console syntax.  `unreal.SystemLibrary.execute_console_command` WORKS in
         this editor, but `set <cvar> <value>` is the WRONG syntax and silently does
         nothing.  Measured, in the editor, with read-back:
             set r.ScreenPercentage 77   -> readback 0    (NO EFFECT)
             r.ScreenPercentage 77       -> readback 77   (WORKS)
             set ShowFlag.Lighting 0     -> readback 2    (NO EFFECT)
             ShowFlag.Lighting 0         -> readback 0    (WORKS)
             SHOW_Lighting 0             -> readback 0    (WORKS)
         Run 1 used `set ` throughout, which is why every gizmo flag still read 2 and
         why the whole gizmo phase silently did nothing.  This file uses the bare form
         and READS EVERY FLAG BACK, failing the run if any is not what was asked.

  FIX 2  light_color is an FColor, not an FLinearColor.  Run 1 died with
         "Cannot nativize 'LinearColor' as 'Color'".  Fixed to unreal.Color(255,255,255,255).

  ALSO MEASURED, AND IT CHANGES THE METHOD
  -----------------------------------------
  A 20 000-unit directional light made the image DARKER, not brighter: mean 59.59 ->
  34.34, and the PNG payload collapsed 1.04 MB -> 0.43 MB.  Auto-exposure pulls the
  exposure down when the scene gets brighter, so an intensity bomb is the wrong
  instrument.  The right instrument is the EXPOSURE OVERRIDE, which is why the
  material read here turns EyeAdaptation off outright: that removes auto-exposure
  from the image instead of fighting it, and it makes the settle curve FLAT, which is
  itself the proof that exposure is no longer contaminating the measurement.
  For the lit read the light intensity is SWEPT and chosen from measurements, not
  guessed, and the chosen value is printed.

  IS THERE A VIEW MODE?  No, and this is a measured negative, not an assumption.
  `viewmode material`, `viewmode 8`, `viewmode lit`, `viewmode 1` were each issued and
  the image mean measured before and after.  Deltas were -8.60%, -6.89%, -4.80% and
  -0.11%, against a frame-to-frame noise band of 63.19/57.88/60.40 and
  56.64/60.66/55.21 inside single 3-frame grabs.  The deltas are inside the noise, so
  all four are indistinguishable from a no-op: the editor viewport's view mode is not
  reachable by console command, by MCP tool, or by Python API (40/40 toolsets scanned;
  unreal.LevelEditorSubsystem and unreal.EditorLevelLibrary both lack a view-mode
  setter).  What IS reachable is the thing a MATERIAL view mode exists to provide --
  the UNLIT ALBEDO -- via ShowFlag.Lighting 0, which is the same show flag UE's own
  Material/Unlit view modes set.  So this run delivers the material READ and does not
  claim to have set a view mode.

  Same offer, cheaper: unreal.SceneCaptureSource.SCS_BASE_COLOR exists in 5.8 and is a
  true base-colour pass, but there is no pixel read-back to get it out of the editor
  (unreal.KismetRenderingLibrary is absent, measured False), so it is not used.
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
LOG = os.path.join(SHOTS, "render_gate_final_log.txt")
MCP = "http://127.0.0.1:8000/mcp"
PROTO = "2025-06-18"
TSET = "EditorToolset.EditorAppToolset"
ATOOLS = "editor_toolset.toolsets.asset.AssetTools"
TIMEOUT = 180
SETTLE = 5
ANNOT = {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0,
         "maxLabelDistance": 0,
         "classFilter": {"refPath": "/Script/Engine.StaticMeshActor"},
         "maxLabels": 0}

# The unlit / MATERIAL read.  Lighting is the switch that matters; the rest are the
# companions UE's own LM_Material view mode sets.  Tonemapper is deliberately LEFT
# OUT of the forced-off set here and handled as a separate, measured variable.
UNLIT_CORE = ["ShowFlag.Lighting", "ShowFlag.LightingOnlyOverride",
              "ShowFlag.DynamicShadows", "ShowFlag.LightShafts",
              "ShowFlag.EyeAdaptation", "ShowFlag.PostProcessing",
              "ShowFlag.Bloom", "ShowFlag.ColorGrading",
              "ShowFlag.Fog", "ShowFlag.Atmosphere"]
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
_light_actor = [None]
_light_comp = [None]


def log(m=""):
    _lines.append(str(m))
    try:
        unreal.log("[RGF] " + str(m))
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
    t0 = time.time()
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
        return {"error": "bd=%d ct=%d" % (bd, ct), "mean": -1.0}
    ch = 3 if ct == 2 else 4
    dec = zlib.decompress(idat)
    stride = w * ch
    bpp = ch
    prev = bytearray(stride)
    tot = 0.0
    n = 0
    crush = 0
    dark = 0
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
            l = (line[o] * 299 + line[o + 1] * 587 + line[o + 2] * 114) // 1000
            tot += l
            n += 1
            if l < 8:
                crush += 1
            elif l < 40:
                dark += 1
            gx = (x * GX // w) if w else 0
            row[gx] += l
            crow[gx] += 1
        prev = line
    mean = (tot / n) if n else 0.0
    return {"w": w, "h": h, "b64": len(b64), "mean": round(mean, 2),
            "crush": round(crush / float(n), 4),
            "dark": round(dark / float(n), 4),
            "grid": [[int(gs[a][b] / gc[a][b]) if gc[a][b] else -1
                      for b in range(GX)] for a in range(GY)],
            "dec": round(time.time() - t0, 2)}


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
    """Never block the game thread.  Measured deadlock otherwise (run 1)."""
    t = submit(lambda: call(toolset, tool, args))
    if not (yield from await_ticket(t, limit)):
        raise RuntimeError("%s.%s never returned" % (toolset, tool))
    if t.error:
        raise RuntimeError("%s.%s: %s" % (toolset, tool, t.error))
    return t.value


def connect():
    sid, raw = _post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                      "params": {"protocolVersion": PROTO, "capabilities": {},
                                 "clientInfo": {"name": "render-gate-final",
                                                "version": "1"}}})
    _sse(raw)
    if not sid:
        raise RuntimeError("no Mcp-Session-Id")
    return sid


# ------------------------------------------------------------- exec / cvar (FIX 1)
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
    """Set a show flag and READ IT BACK.  Bare `name value` is the working syntax;
    `set name value` is a silent no-op (measured)."""
    try:
        unreal.SystemLibrary.execute_console_command(world(), "%s %d" % (name, v))
    except Exception as exc:                              # noqa: BLE001
        log("   exec %s %d raised %s" % (name, v, type(exc).__name__))
    try:
        return unreal.SystemLibrary.get_console_variable_string_value(name)
    except Exception:                                     # noqa: BLE001
        return "<unreadable>"


def flags(names, v, label):
    """Set a group and verify every member.  Returns (ok, readback dict)."""
    rb = {}
    bad = []
    for n in names:
        got = flag(n, v)
        rb[n] = got
        if str(got) != str(v):
            bad.append("%s=%s" % (n, got))
    log("  %-34s -> %s" % (label, "ALL %d SET TO %d" % (len(names), v)
                           if not bad else "MISMATCH: " + ", ".join(bad)))
    return (not bad), rb


# ------------------------------------------------------------------- capture
def cap(xf):
    v = call(TSET, "CaptureViewport",
             {"captureTransform": xf, "annotations": ANNOT, "bShowUI": False})
    b = ""
    nl = 0
    if isinstance(v, dict):
        b = (v.get("image") or {}).get("data") or ""
        nl = len(v.get("labeledActors") or [])
    return b, nl


def shoot(tag, loc, yaw, pitch, note, settle=SETTLE):
    xf = {"location": {"x": loc[0], "y": loc[1], "z": loc[2]},
          "rotation": {"pitch": pitch, "yaw": yaw, "roll": 0},
          "scale": {"x": 1, "y": 1, "z": 1}}
    log("")
    log("  CAPTURE %-24s cam (%.0f, %.0f, %.0f) yaw %.1f pitch %+.1f"
        % (tag, loc[0], loc[1], loc[2], yaw, pitch))
    log("     %s" % note)
    curve = []
    b64 = ""
    nlab = 0
    for i in range(settle):
        yield from gcall(TSET, "SetCameraTransform", {"transform": xf})
        t = submit(lambda: cap(xf))
        if not (yield from await_ticket(t)):
            fail("%s frame %d hung" % (tag, i))
            return None
        if t.error:
            fail("%s frame %d: %s" % (tag, i, t.error))
            return None
        b, nl = t.value
        nlab = nl
        if not b:
            time.sleep(0.8)
            log("     frame %d/%d EMPTY" % (i + 1, settle))
            continue
        b64 = b
        m = png_metrics(b)
        curve.append(m["mean"])
        log("     frame %d/%d  %dx%d b64=%d mean=%7.2f crush<8=%5.1f%% dark8-40=%5.1f%%"
            % (i + 1, settle, m["w"], m["h"], m["b64"], m["mean"],
               100 * m["crush"], 100 * m["dark"]))
    log("     SETTLE FRAMES = %d of %d requested (gate minimum 3)" % (len(curve), settle))
    log("     mean curve: %s" % " ".join("%.2f" % c for c in curve))
    if len(curve) >= 3:
        lo, hi = min(curve[-3:]), max(curve[-3:])
        log("     last-3 spread = %.3f%% of max -> %s"
            % ((hi - lo) / max(hi, 1e-6) * 100.0,
               "FLAT / SETTLED" if (hi - lo) / max(hi, 1e-6) * 100.0 < 1.0
               else "still moving"))
    if not b64:
        fail("%s: NO FRAME" % tag)
        return None
    p = os.path.join(SHOTS, tag + ".txt").replace("\\", "/")
    yield from gcall(ATOOLS, "write_file", {"file_path": p, "content": b64})
    m = png_metrics(b64)
    log("     -> Saved/shots/%s.txt  labeledActors=%d" % (tag, nlab))
    log("     12x7 block-mean luminance grid:")
    for r in m["grid"]:
        log("       " + " ".join("%3d" % v for v in r))
    return m


# ------------------------------------------------------------------- the work
def discover():
    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = subs.get_all_level_actors()
    sma = []
    for a in actors:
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
        sma.append({"a": a, "mesh": m.get_name(), "loc": a.get_actor_location(),
                    "hz": abs(b.box_extent.z) * 2.0,
                    "hx": abs(b.box_extent.x) * 2.0,
                    "hy": abs(b.box_extent.y) * 2.0, "mats": mats})
    floor = None
    for r in sma:
        if r["mesh"] == "SM_FactoryFloor_v2":
            floor = r
            break
    walls = [r for r in sma if 850.0 <= r["hz"] <= 950.0 and abs(r["loc"].z) < 100.0]
    walls.sort(key=lambda r: r["loc"].y)
    wall = walls[0] if walls else None
    drums = [r for r in sma if 86.0 <= r["hz"] <= 90.0
             and "MetalPlates" in " ".join(r["mats"])]
    drums.sort(key=lambda r: (r["loc"].x, r["loc"].y))
    drum = drums[0] if drums else None
    log("  level StaticMeshActors: %d" % len(sma))
    if floor:
        log("  FLOOR %s  %.0f x %.0f cm  loc=(%.0f, %.0f, %.0f)  mats=%s"
            % (floor["mesh"], floor["hx"], floor["hy"], floor["loc"].x,
               floor["loc"].y, floor["loc"].z, floor["mats"]))
    if wall:
        log("  WALL  %s  height %.0f cm (%.2f m)  loc=(%.0f, %.0f, %.0f)  mats=%s"
            % (wall["mesh"], wall["hz"], wall["hz"] / 100.0, wall["loc"].x,
               wall["loc"].y, wall["loc"].z, wall["mats"]))
        log("        %d other 9 m walls on the floor perimeter were available"
            % (len(walls) - 1))
    if drum:
        log("  DRUM  %s  full height %.2f cm  loc=(%.0f, %.0f, %.0f)  mats=%s"
            % (drum["mesh"], drum["hz"], drum["loc"].x, drum["loc"].y,
               drum["loc"].z, drum["mats"]))
    if not floor:
        fail("no SM_FactoryFloor_v2")
    if not wall:
        fail("no 9 m perimeter wall")
    if not drum:
        fail("no 88 cm metal-plate drum")
    return floor, wall, drum


def spawn_light(x, y, z, intensity):
    cls = unreal.load_class(None, "/Script/Engine.DirectionalLight")
    a = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
        cls, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=-58.0, yaw=40.0))
    comp = a.get_component_by_class(unreal.DirectionalLightComponent)
    comp.set_editor_property("intensity", intensity)
    comp.set_editor_property("light_color", unreal.Color(255, 255, 255, 255))
    try:
        comp.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    except Exception:                                     # noqa: BLE001
        pass
    _light_actor[0] = a
    _light_comp[0] = comp
    return comp


def run():
    log("=" * 78)
    log("RENDER GATE FINAL  2026-09-30")
    log("=" * 78)
    ok = unreal.EditorLoadingAndSavingUtils.load_map(
        os.path.join(MAPS, "L_FactoryNight.umap"))
    log("  load_map(L_FactoryNight) -> %s" % bool(ok))
    time.sleep(2.0)

    log("")
    log("SUBJECTS, measured off the loaded level")
    floor, wall, drum = discover()
    if not (floor and wall and drum):
        return 1

    fx, fy = floor["loc"].x, floor["loc"].y
    wx, wy = wall["loc"].x, wall["loc"].y
    yaw = 0.0
    cam = (700.0, -1600.0, 150.0)
    dx, dy = wx - cam[0], wy - cam[1]
    yaw = (180.0 + math.degrees(math.atan2(dy, dx))) % 360.0
    log("  camera anchor (700, -1600, 150) looking at the 9 m wall -> yaw %.1f deg"
        % yaw)
    cam_wide = (700.0, -1200.0, 165.0)
    dx, dy = wx - cam_wide[0], wy - cam_wide[1]
    yaw_wide = (180.0 + math.degrees(math.atan2(dy, dx))) % 360.0

    dl = drum["loc"]
    dyaw = 0.0
    dcam = (dl.x - 250.0, dl.y, dl.z + drum["hz"] * 0.5 + 18.0)
    log("  drum camera (%.0f, %.0f, %.0f) yaw %.1f -- 250 cm back, aimed at the "
        "drum's mid height" % (dcam[0], dcam[1], dcam[2], dyaw))

    # ------------------------------------------------------------- GIZMOS FIRST
    log("")
    log("PHASE A  gizmos out -- every flag read back, bare `name value` syntax")
    try:
        unreal.EditorLevelLibrary.select_nothing()
        log("  EditorLevelLibrary.select_nothing() ok")
    except Exception as exc:                              # noqa: BLE001
        log("  select_nothing failed: %s: %s" % (type(exc).__name__, exc))
    sel = yield from gcall(TSET, "GetSelectedActors", {})
    log("  selected actors now: %d" % (len(sel) if isinstance(sel, list) else -1))
    if isinstance(sel, list) and sel:
        fail("actors still selected: %d" % len(sel))
    okg, _ = flags(GIZMO, 0, "gizmo / editor-chrome flags")
    if not okg:
        fail("not every gizmo flag reached 0")
    for f in ("AxisWidget", "OriginAxis", "OriginPoint", "OriginLighting"):
        rb = flag("ShowFlag.%s" % f, 0)
        log("  ShowFlag.%-16s -> %s" % (f, rb))
    log("  annotation grid suppressed by gridSpacing=0/gridExtent=0 and maxLabels=0")

    # ------------------------------------------------------- LIGHT INTENSITY SWEEP
    log("")
    log("PHASE B  light intensity sweep -- chosen from measurement, not guessed")
    log("  (run 2 measured that 20 000 units makes the image DARKER: 59.59 -> 34.34,")
    log("   because auto-exposure pulls down.  So the lit read needs a moderate value.)")
    comp = spawn_light(fx + 600.0, fy + 600.0, 1800.0, 0.0)
    log("  temp DirectionalLight spawned (in memory only, never saved): %s"
        % _light_actor[0].get_name())
    sweep = []
    for inten in (0.0, 300.0, 1200.0, 4000.0, 9000.0):
        comp.set_editor_property("intensity", inten)
        xf = {"location": {"x": cam[0], "y": cam[1], "z": cam[2]},
              "rotation": {"pitch": -36.0, "yaw": yaw, "roll": 0},
              "scale": {"x": 1, "y": 1, "z": 1}}
        ms = []
        for i in range(3):
            yield from gcall(TSET, "SetCameraTransform", {"transform": xf})
            t = submit(lambda: cap(xf))
            if not (yield from await_ticket(t)) or t.error or not t.value[0]:
                continue
            ms.append(png_metrics(t.value[0])["mean"])
        if ms:
            mm = ms[-1]
            sweep.append((inten, mm))
            log("     intensity %8.0f -> mean %7.2f  (3 frames: %s)"
                % (inten, mm, " ".join("%.1f" % x for x in ms)))
    # pick the value whose mean sits nearest mid-grey: readable, not crushed, not blown
    best = None
    for inten, mm in sweep:
        score = abs(mm - 96.0)
        if best is None or score < best[0]:
            best = (score, inten, mm)
    chosen = best[1] if best else 300.0
    log("  CHOSEN intensity = %.0f  (mean %.2f, nearest mid-grey of 96; recorded method)"
        % (chosen, best[2] if best else -1))
    comp.set_editor_property("intensity", chosen)

    # --------------------------------------------------------- MATERIAL / UNLIT
    log("")
    log("PHASE C  MATERIAL READ -- unlit albedo.  This is NOT a view mode; the view")
    log("  mode is unreachable (measured, run 2).  This is the read a view mode exists")
    log("  to provide, reached through the same show flag the view mode sets.")
    oku, rb = flags(UNLIT_CORE, 0, "unlit/material flags")
    if not oku:
        fail("not every unlit flag reached 0")
    log("  EyeAdaptation is in that set, so auto-exposure is OUT of the image entirely")
    log("  and the settle curve must come out FLAT.  That flatness is the evidence.")
    comp.set_editor_property("intensity", 0.0)
    log("")
    log("  -- 2x2 CONTROL: is the image independent of the light? --")
    log("     A1 unlit + light 0        A2 unlit + light %.0f   (must be IDENTICAL)" % chosen)
    m_a1 = yield from shoot("rgA1_unlit_light0", cam, yaw, -36.0,
                            "CONTROL A1: unlit, temp light 0")
    comp.set_editor_property("intensity", chosen)
    m_a2 = yield from shoot("rgA2_unlit_lightON", cam, yaw, -36.0,
                            "CONTROL A2: unlit, SAME temp light that moves the lit "
                            "capture")
    if m_a1 and m_a2:
        d = abs(m_a2["mean"] - m_a1["mean"]) / max(m_a1["mean"], 1e-6) * 100.0
        log("  >>> A: unlit mean %.2f -> %.2f = %.2f%% from a %.0f-unit light swing"
            % (m_a1["mean"], m_a2["mean"], d, chosen))
        if d < 1.0:
            log("  >>> A VERDICT: LIGHT-INDEPENDENT. The albedo is being read"
                " directly, so the darkness of this level cannot hide it.")
        else:
            fail("unlit image still responds to light by %.2f%%" % d)

    log("")
    log("  -- the material captures of record --")
    m_floor = yield from shoot("rgC1_unlit_floor", cam, yaw, -36.0,
                               "floor beside the %.0f cm (%.1f m) wall, UNLIT albedo"
                               % (wall["hz"], wall["hz"] / 100.0))
    m_wide = yield from shoot("rgC2_unlit_floor_wide", cam_wide, yaw_wide, -20.0,
                              "eye height 165 cm, UNLIT albedo, floor + wall + props")

    log("")
    log("  -- the same two with the TONEMAPPER left ON, to measure whether turning it")
    log("     off is what makes the unlit read legible --")
    tmoff = flag("ShowFlag.Tonemapper", 0)
    flag("ShowFlag.Tonemapper", 1)
    log("  ShowFlag.Tonemapper 0 -> %s, then set to 1" % tmoff)
    m_tm = yield from shoot("rgC3_unlit_floor_tonemap", cam, yaw, -36.0,
                            "same pose, UNLIT but tonemapper ON")
    flag("ShowFlag.Tonemapper", 0)

    # ------------------------------------------------------------------- LIT READ
    log("")
    log("PHASE D  LIT READ -- all flags restored, the chosen light does the work")
    flags(UNLIT_CORE, 2, "flags restored to 2 (no override)")
    flag("ShowFlag.Tonemapper", 2)
    rb = {n: flag(n, 2) for n in UNLIT_CORE + GIZMO}
    bad = [k for k, v in rb.items() if str(v) != "2"]
    log("  verify every flag back at 2: %s" % ("OK" if not bad else "STUCK: %s" % bad))
    comp.set_editor_property("intensity", 0.0)
    m_b1 = yield from shoot("rgD1_lit_light0", cam, yaw, -36.0,
                            "CONTROL B1: LIT, temp light 0")
    comp.set_editor_property("intensity", chosen)
    m_b2 = yield from shoot("rgB2_lit_lightON", cam, yaw, -36.0,
                            "CONTROL B2: LIT, temp light %.0f" % chosen)
    if m_b1 and m_b2:
        d = abs(m_b2["mean"] - m_b1["mean"]) / max(m_b1["mean"], 1e-6) * 100.0
        log("  >>> B: lit mean %.2f -> %.2f = %.2f%% from the same light" % (m_b1["mean"], m_b2["mean"], d))
        if d > 4.0:
            log("  >>> B VERDICT: the light MOVES the lit image, which is what makes")
            log("      A's flat response meaningful rather than a dead capture.")
        else:
            fail("lit control barely responded (%.2f%%)" % d)
    m_lit = yield from shoot("rgD3_lit_floor", cam, yaw, -36.0,
                             "floor beside the wall, LIT, temp light %.0f" % chosen)
    yield from shoot("rgD4_lit_floor_wide", cam_wide, yaw_wide, -20.0,
                     "eye height 165 cm, LIT, temp light %.0f" % chosen)

    # ------------------------------------------------------------------ THE DRUM
    log("")
    log("PHASE E  THE DRUM -- a scale read and a material read from ONE image")
    log("  mesh %s, full height %.2f cm, material %s"
        % (drum["mesh"], drum["hz"], drum["mats"]))
    log("  the floor plane is in the lower third of every drum frame, so apparent size")
    log("  is readable against a surface whose real size is known (the %.0f cm wall)."
        % wall["hz"])
    flags(UNLIT_CORE, 0, "unlit for the drum material read")
    comp.set_editor_property("intensity", 0.0)
    m_dfu = yield from shoot("rgE1_unlit_drum", dcam, dyaw, -8.0,
                             "drum at 250 cm, UNLIT albedo, scale + material in one")
    flags(UNLIT_CORE, 2, "flags restored for the lit drum read")
    flag("ShowFlag.Tonemapper", 2)
    comp.set_editor_property("intensity", chosen)
    m_dfl = yield from shoot("rgE2_lit_drum", dcam, dyaw, -8.0,
                             "drum at 250 cm, LIT, temp light %.0f" % chosen)

    # ------------------------------------------------------------------- CLEANUP
    log("")
    log("CLEANUP")
    try:
        unreal.get_editor_subsystem(
            unreal.EditorActorSubsystem).destroy_actor(_light_actor[0])
        log("  temp light %s destroyed" % _light_actor[0].get_name())
    except Exception as exc:                              # noqa: BLE001
        log("  destroy failed: %s" % exc)
    for n in UNLIT_CORE + GIZMO + ["ShowFlag.Tonemapper", "ShowFlag.AxisWidget",
                                  "ShowFlag.OriginAxis", "ShowFlag.OriginPoint",
                                  "ShowFlag.OriginLighting"]:
        try:
            unreal.SystemLibrary.execute_console_command(world(), "%s 2" % n)
        except Exception:                                 # noqa: BLE001
            pass
    stuck = []
    for n in UNLIT_CORE + GIZMO:
        v = unreal.SystemLibrary.get_console_variable_string_value(n)
        if str(v) != "2":
            stuck.append("%s=%s" % (n, v))
    log("  every forced flag returned to 2: %s" % ("OK" if not stuck else stuck))
    try:
        dirty = unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()
        log("  dirty map packages: %d %s"
            % (len(dirty), [d.get_name() for d in dirty]))
    except Exception as exc:                              # noqa: BLE001
        log("  dirty check unavailable: %s" % exc)
    log("  NO LEVEL WAS SAVED AND NO ASSET WAS TOUCHED.")

    log("")
    log("=" * 78)
    log("SUMMARY OF NUMBERS")
    log("=" * 78)
    for nm, m in (("A1 unlit light0", m_a1), ("A2 unlit lightON", m_a2),
                  ("B1 lit light0", m_b1), ("B2 lit lightON", m_b2),
                  ("C1 unlit floor", m_floor), ("C2 unlit wide", m_wide),
                  ("C3 unlit tonemap", m_tm), ("D3 lit floor", m_lit),
                  ("E1 unlit drum", m_dfu), ("E2 lit drum", m_dfl)):
        if m:
            log("  %-18s mean=%7.2f  crush<8=%5.1f%%  dark8-40=%5.1f%%  b64=%d"
                % (nm, m["mean"], 100 * m["crush"], 100 * m["dark"], m["b64"]))
    log("")
    log("  settle frames per capture: %d   (gate minimum 3)" % SETTLE)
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
        log("PUMP ABORTED -- stopped, not retried:")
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
log("render_gate_final: pump registered")
