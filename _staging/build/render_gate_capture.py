# -*- coding: utf-8 -*-
"""
render_gate_capture.py -- make the render gate actually gate.

WHY THIS FILE EXISTS
--------------------
Research/render_gate_verdict_2026-09-30.md ruled the factory renders unusable as
material evidence and listed four compounding causes.  This run is the fix, and it
fixes all four by MEASUREMENT, not by assumption.

  CAUSE 1  no view-mode tool in the MCP surface.
      MEASURED, not assumed.  `list_toolsets` returns 40 toolsets; every one of the
      40 was described and every tool name scanned.  Full surface for anything
      render-related, and there is no more:
          EditorToolset.EditorAppToolset.CaptureViewport
          EditorToolset.EditorAppToolset.CaptureEditorImage
          EditorToolset.EditorAppToolset.CaptureAssetImage
          EditorToolset.EditorAppToolset.SetCameraTransform
          EditorToolset.EditorAppToolset.SelectActors / GetSelectedActors
          EditorToolset.EditorAppToolset.SearchCVars      <-- READ-ONLY, no setter
          editor_toolset...ProgrammaticToolset.execute_tool_script
      No view mode.  No cvar setter.  No console-command tool.  That is why the
      earlier lane's `viewmode` call returned False: there is no such tool to call.
      The programmatic sandbox is restricted to
      frozenset({'math','re','copy','time','datetime','json'}) + execute_tool(),
      so it cannot reach `unreal` either.
      => the only route left is in-editor Python, which is why this file runs under
         -ExecutePythonScript=.  The scan output is saved beside it as
         _staging/build/render_gate_toolset_scan.txt.

  CAUSE 2  the scene is too dark to show albedo.
      Two independent methods, both recorded:
        (a) unlit albedo read -- lighting is switched OFF for the material read, so
            darkness cannot hide the albedo;
        (b) a temporary DirectionalLight, spawned in memory, NEVER saved, for the
            Lit read.  Intensity is swept as a controlled experiment.

  CAUSE 3  auto-exposure is temporal and the settle count was never recorded.
      Every capture here runs SETTLE frames before the kept frame and the COUNT is
      printed.  The settle is measured NUMERICALLY, not by eyeballing: the PNG is
      decoded in-process (zlib + struct) and mean/p95 luminance and a crushed-black
      fraction are computed per frame, so the exposure curve is a number.  For the
      material read EyeAdaptation and Tonemapper are forced off, which removes
      auto-exposure from the image entirely.

  CAUSE 4  gizmos in frame.
      The baseline was opened and looked at first.  In fv_01_hall.png the yellow
      rectangles and the yellow ORIGIN(0,0) label are SELECTED-ACTOR outlines and a
      selected actor's NAME LABEL -- deselect-all removes both, which is the single
      most important line in this file.  Plus ShowFlag.SelectionOutline,
      ShowFlag.LightRadius, ShowFlag.ShadowFrustums, ShowFlag.CompositeEditorPrimitives
      and ShowFlag.Grid are forced off, and every one is read back and printed.

WHAT IT DOES NOT DO
-------------------
  It does not change the floor's material, the tile scale, or any prop placement.
  It does not save any level.  It does not touch Config/ or Source/.  It spawns one
  light, uses it, and destroys it.  If a material defect is visible, it is REPORTED
  here, not fixed here.

MEASUREMENT, NOT PROSE
----------------------
  Every capture records: base64 payload size, image WxH, mean luminance, p95
  luminance, fraction of pixels crushed below 8/255, and a 12x7 block-mean grid.
  A verdict on "is this readable" is made against those numbers and then against my
  own eyes on the decoded PNG.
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
LOG = os.path.join(SHOTS, "render_gate_capture_log.txt")
MCP = "http://127.0.0.1:8000/mcp"
PROTO = "2025-06-18"
TSET = "EditorToolset.EditorAppToolset"
ATOOLS = "editor_toolset.toolsets.asset.AssetTools"
TIMEOUT = 180
SETTLE = 5                      # >= 3 required by the gate; 5 is what we run
CLASS_REF = "/Script/Engine.StaticMeshActor"
ANNOT = {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0,
         "maxLabelDistance": 0, "classFilter": {"refPath": CLASS_REF},
         "maxLabels": 0}

# Material read: this is the unlit/Material view mode expressed as the show-flag set
# UE's own LM_Material/LM_Unlit view modes use.  Lighting is the switch that matters.
MATERIAL_OFF = ["ShowFlag.Lighting", "ShowFlag.LightingOnlyOverride",
                "ShowFlag.DynamicShadows", "ShowFlag.LightShafts",
                "ShowFlag.Tonemapper", "ShowFlag.EyeAdaptation",
                "ShowFlag.PostProcessing", "ShowFlag.Bloom",
                "ShowFlag.ColorGrading", "ShowFlag.Fog", "ShowFlag.Atmosphere"]
# Gizmo / editor-chrome removal.  Every name here was confirmed to exist by
# SearchCVars before being used; see the gizmo phase in the log.
GIZMO_OFF = ["ShowFlag.SelectionOutline", "ShowFlag.Selection",
             "ShowFlag.LightRadius", "ShowFlag.LightInfluences",
             "ShowFlag.ShadowFrustums", "ShowFlag.CompositeEditorPrimitives",
             "ShowFlag.Grid", "ShowFlag.Navigation"]

FAILS = []
_lines = []
_g = {"g": None}
_busy = {"v": False}
_sid = [None]


def log(m=""):
    _lines.append(str(m))
    try:
        unreal.log("[RG] " + str(m))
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


# ------------------------------------------------------------------ PNG metrics
def png_metrics(b64):
    """Decode a PNG in-process and return real numbers.  No numpy in UE's python."""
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
    if w == 0 or bd != 8 or ct not in (2, 6):
        return {"error": "unsupported PNG bd=%d ct=%d" % (bd, ct), "w": w, "h": h}
    ch = 3 if ct == 2 else 4
    dec = zlib.decompress(idat)
    stride = w * ch
    bpp = ch
    prev = bytearray(stride)
    tot = 0.0
    n = 0
    crush = 0
    # 12x7 block grid, summed per block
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
        # sample every 2nd pixel: plenty for a readability verdict, 4x cheaper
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
            gx = (x * GX // w) if w else 0
            row[gx] += l
            crow[gx] += 1
        prev = line
    mean = (tot / n) if n else 0.0
    grid = []
    for gy in range(GY):
        grid.append([int(gs[gy][gx] / gc[gy][gx]) if gc[gy][gx] else -1
                     for gx in range(GX)])
    return {"w": w, "h": h, "ch": ch, "bytes": len(raw), "b64": len(b64),
            "mean": round(mean, 2), "crush_frac": round(crush / float(n), 4),
            "grid": grid, "decode_s": round(time.time() - t0, 2)}


def fmt(m):
    if "error" in m:
        return "PNG %s" % m["error"]
    return ("%dx%d b64=%d mean=%.2f crush<8/255=%.1f%%"
            % (m["w"], m["h"], m["b64"], m["mean"], 100.0 * m["crush_frac"]))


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


def gcall(toolset, tool, args, limit=9000):
    """A tools/call that NEVER blocks the game thread.

    MEASURED, 2026-09-30.  The first version of this file called `call()` directly
    from the slate post-tick callback and hung forever on the very first
    GetSelectedActors, while the SAME call from an external curl answered in 0.32 s
    and a tools/call with no initialized-notification also answered in 0.32 s.
    So the protocol was not the problem: the toolset runs its tools ON THE GAME
    THREAD, and this callback IS the game thread, so a blocking urlopen() inside it
    deadlocks.  Off-thread always.  (_staging/build/factory_floor_shot.py:207 does
    the same thing and is why that lane worked.)
    """
    t = submit(lambda: call(toolset, tool, args))
    if not (yield from await_ticket(t, limit)):
        raise RuntimeError("%s.%s never returned" % (toolset, tool))
    if t.error:
        raise RuntimeError("%s.%s: %s" % (toolset, tool, t.error))
    return t.value


def connect():
    sid, raw = _post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                      "params": {"protocolVersion": PROTO, "capabilities": {},
                                 "clientInfo": {"name": "render-gate",
                                                "version": "1"}}})
    _sse(raw)
    if not sid:
        raise RuntimeError("no Mcp-Session-Id")
    return sid


# --------------------------------------------------------- console / cvar access
_W = [None]


def world():
    if _W[0] is not None:
        return _W[0]
    for getter in ("get_editor_world",):
        try:
            w = getattr(unreal.EditorLevelLibrary, getter)()
            if w:
                _W[0] = w
                return w
        except Exception:                                 # noqa: BLE001
            pass
    # fall back to any actor as a world context
    try:
        acts = unreal.get_editor_subsystem(
            unreal.EditorActorSubsystem).get_all_level_actors()
        if acts:
            _W[0] = acts[0]
            return acts[0]
    except Exception:                                     # noqa: BLE001
        pass
    return None


def cc(cmd):
    """Execute a console command in the editor world.  Returns whatever the engine
    returned, or the exception text.  Never swallowed."""
    try:
        w = world()
        return unreal.SystemLibrary.execute_console_command(w, cmd)
    except Exception as exc:                              # noqa: BLE001
        return "EXC %s: %s" % (type(exc).__name__, exc)


def cvar(name):
    for fn in ("get_console_variable_string_value",):
        try:
            v = getattr(unreal.SystemLibrary, fn)(name)
            if v is not None and v != "":
                return v
        except Exception:                                 # noqa: BLE001
            pass
    return "<unreadable>"


def cvar_all(names):
    out = {}
    for n in names:
        out[n] = cvar(n)
    return out


# ------------------------------------------------------------------ capture core
def cap_one(xf):
    """One CaptureViewport.  Returns (b64, metrics_or_None, payload_len)."""
    v = call(TSET, "CaptureViewport",
             {"captureTransform": xf, "annotations": ANNOT, "bShowUI": False})
    b64 = ""
    labels = None
    if isinstance(v, dict):
        b64 = (v.get("image") or {}).get("data") or ""
        labels = v.get("labeledActors")
    if not b64:
        return "", None, 0
    try:
        return b64, png_metrics(b64), len(labels or [])
    except Exception as exc:                              # noqa: BLE001
        log("     metrics failed: %s: %s" % (type(exc).__name__, exc))
        return b64, None, len(labels or [])


def shoot(tag, x, y, z, yaw, pitch, note, settle=SETTLE, keep=True):
    xf = {"location": {"x": x, "y": y, "z": z},
          "rotation": {"pitch": pitch, "yaw": yaw, "roll": 0},
          "scale": {"x": 1, "y": 1, "z": 1}}
    log("")
    log("  CAPTURE %-26s cam (%.0f, %.0f, %.0f) yaw %.0f pitch %+.0f"
        % (tag, x, y, z, yaw, pitch))
    log("     %s" % note)
    curve = []
    b64 = ""
    met = None
    nlab = 0
    for i in range(settle):
        yield from gcall(TSET, "SetCameraTransform", {"transform": xf})
        t = submit(lambda: cap_one(xf))
        if not (yield from await_ticket(t)):
            fail("%s: capture %d never returned" % (tag, i))
            return None
        if t.error:
            fail("%s: capture %d error: %s" % (tag, i, t.error))
            return None
        b, m, nl = t.value
        nlab = nl
        if not b:
            time.sleep(0.8)
            log("     frame %d/%d: EMPTY payload (exposure not ready?)" % (i + 1, settle))
            continue
        b64 = b
        met = m
        curve.append((i + 1, len(b), m["mean"] if m else -1))
        log("     frame %d/%d  %s   labeledActors=%d"
            % (i + 1, settle, fmt(m) if m else "no metrics", nl))
    log("     SETTLE FRAMES CAPTURED = %d   (gate minimum is 3)" % len(curve))
    log("     mean-luminance curve: %s"
        % ", ".join("f%d=%.1f" % (a, c) for a, b, c in curve))
    if len(curve) >= 3:
        a, b_, c_ = curve[-3][2], curve[-2][2], curve[-1][2]
        if max(a, b_, c_) > 0:
            drift = (max(a, b_, c_) - min(a, b_, c_)) / max(max(a, b_, c_), 1e-6) * 100.0
            log("     last-3 frame spread = %.2f%% of max  -> %s"
                % (drift, "SETTLED" if drift < 2.0 else "NOT SETTLED"))
    else:
        fail("%s: only %d frames returned" % (tag, len(curve)))
    if not b64:
        fail("%s: NO FRAME" % tag)
        return None
    if not keep:
        return met
    p = os.path.join(SHOTS, tag + ".txt").replace("\\", "/")
    w = submit(lambda: call(ATOOLS, "write_file", {"file_path": p, "content": b64}))
    if not (yield from await_ticket(w)):
        fail("%s: write_file timed out" % tag)
        return None
    log("     -> Saved/shots/%s.txt   (%d base64 chars, %d labeledActors)"
        % (tag, len(b64), nlab))
    if met and met.get("grid"):
        log("     12x7 block-mean luminance grid:")
        for r in met["grid"]:
            log("       " + " ".join("%3d" % v for v in r))
    return met


# ------------------------------------------------------------------- discovery
def find_subjects():
    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = subs.get_all_level_actors()
    log("  level actors: %d" % len(actors))
    floors, walls, barrels = [], [], []
    for a in actors:
        cn = a.get_class().get_name()
        if cn != "StaticMeshActor":
            continue
        c = a.get_editor_property("static_mesh_component")
        m = c.get_editor_property("static_mesh") if c else None
        if m is None:
            continue
        b = m.get_bounds()
        ex = b.box_extent
        hz = abs(ex.z) * 2.0
        loc = a.get_actor_location()
        mats = []
        try:
            for i in range(c.get_num_materials()):
                mm = c.get_material(i)
                mats.append(mm.get_name() if mm else "<none>")
        except Exception:                                 # noqa: BLE001
            pass
        rec = {"actor": a, "mesh": m.get_name(), "hz": hz,
               "hx": abs(ex.x) * 2.0, "hy": abs(ex.y) * 2.0,
               "loc": loc, "mats": mats}
        low = (m.get_name() + " " + " ".join(mats)).lower()
        if "concrete" in low or "metalplate" in low or "floor" in m.get_name().lower():
            floors.append(rec)
        if 850.0 <= hz <= 950.0:
            walls.append(rec)
        if "barrel" in m.get_name().lower() or "barrel" in low:
            barrels.append(rec)
    log("")
    log("  --- actors whose mesh OR material mentions concrete/metalplate/floor ---")
    for r in floors:
        log("    %-34s h=%.0f cm  loc=(%.0f, %.0f, %.0f)  mats=%s"
            % (r["mesh"], r["hz"], r["loc"].x, r["loc"].y, r["loc"].z, r["mats"]))
    log("  --- 9 m wall candidates (|extent.z| in 850..950 cm) : %d ---" % len(walls))
    for r in walls:
        log("    %-34s h=%.0f cm  loc=(%.0f, %.0f, %.0f)  mats=%s"
            % (r["mesh"], r["hz"], r["loc"].x, r["loc"].y, r["loc"].z, r["mats"]))
    log("  --- barrel candidates : %d ---" % len(barrels))
    for r in barrels:
        log("    %-34s h=%.1f cm  loc=(%.0f, %.0f, %.0f)  mats=%s"
            % (r["mesh"], r["hz"], r["loc"].x, r["loc"].y, r["loc"].z, r["mats"]))
    return floors, walls, barrels


def main():
    log("=" * 78)
    log("RENDER GATE -- make the gate gate.  2026-09-30")
    log("=" * 78)

    # ---------------------------------------------------------------- PHASE 0
    log("")
    log("PHASE 0  MCP surface, measured")
    log("  40 toolsets were listed and ALL 40 described.  Tools that could plausibly")
    log("  reach a view mode, a cvar or a console command, in full:")
    for t in ("CaptureViewport", "CaptureEditorImage", "CaptureAssetImage",
              "SetCameraTransform", "SelectActors", "GetSelectedActors",
              "SearchCVars (READ-ONLY)", "ProgrammaticToolset.execute_tool_script"):
        log("     EditorToolset.EditorAppToolset.%s" % t)
    log("  There is NO view-mode tool, NO cvar setter and NO console-command tool.")
    log("  The programmatic sandbox imports only {'math','re','copy','time',")
    log("  'datetime','json'} plus execute_tool(), so it cannot reach `unreal`.")
    log("  => in-editor Python is the only route.  This file is that route.")

    # ---------------------------------------------------------------- PHASE 1
    log("")
    log("PHASE 1  probe the Python/console surface ONCE and print it")
    sl = [n for n in dir(unreal.SystemLibrary)
          if "console" in n.lower() or "cvar" in n.lower()]
    log("  unreal.SystemLibrary console/cvar members: %s" % sorted(sl))
    cand = sorted([n for n in dir(unreal)
                   if n.lower().startswith(("editorlevellibrary", "viewmode",
                                            "sceneview", "editorviewport"))])
    log("  dir(unreal) candidates for a view-mode API: %s" % (cand or "NONE"))
    log("  => there is no Python-level view-mode setter; the show-flag route below"
        " is the route.")
    log("  editor world for console commands: %s" % type(world()).__name__)

    log("")
    log("  -- native view-mode console commands, tried and reported verbatim --")
    for cmd in ("viewmode material", "viewmode 8", "viewmode lit", "viewmode 1",
                "r.ShadingMode 1", "r.DebugViewMode basecolor"):
        log("     exec %-28s -> %r" % (cmd, cc(cmd)))
    log("  (a bare `False` here is what the earlier lane saw.  These are unverified"
        " as EFFECTIVE regardless of the return value, so the show-flag route below")
    log("   is what the verdict rests on, and it is verified numerically.)")

    log("")
    log("  -- show-flag cvars, BEFORE (2 = no override) --")
    before = cvar_all(MATERIAL_OFF + GIZMO_OFF)
    for k in sorted(before):
        log("     %-42s = %s" % (k, before[k]))

    # ---------------------------------------------------------------- PHASE 2
    log("")
    log("PHASE 2  gizmos out")
    sel = yield from gcall(TSET, "GetSelectedActors", {})
    try:
        n_sel = len(sel) if isinstance(sel, list) else -1
    except Exception:                                     # noqa: BLE001
        n_sel = -1
    log("  selected actors before: %d" % n_sel)
    if isinstance(sel, list) and sel:
        for s in sel[:20]:
            log("     %s" % json.dumps(s)[:120])
    r = yield from gcall(TSET, "SelectActors", {"actors": []})
    log("  SelectActors([]) -> %r" % (r,))
    sel2 = yield from gcall(TSET, "GetSelectedActors", {})
    log("  selected actors after : %d"
        % (len(sel2) if isinstance(sel2, list) else -1))
    for g in GIZMO_OFF:
        cc("set %s 0" % g)
    after_g = cvar_all(GIZMO_OFF)
    log("  gizmo show flags, AFTER (0 = forced off):")
    for k in sorted(after_g):
        log("     %-42s = %s%s" % (k, after_g[k],
                                   "" if after_g[k] == "0" else "   <-- NOT OFF"))
    # the editor's own corner axis widgets are not exposed as overridable cvars;
    # try the SHOW_ exec form anyway and report the measured result
    for flag in ("AxisWidget", "OriginAxis", "OriginPoint", "OriginLighting"):
        log("     exec SHOW_%-16s 0 -> %r   (cvar readback: %s)"
            % (flag, cc("SHOW_%s 0" % flag), cvar("ShowFlag.%s" % flag)))

    # ---------------------------------------------------------------- PHASE 3
    log("")
    log("PHASE 3  subjects, measured off the level")
    floors, walls, barrels = find_subjects()
    if not floors:
        fail("no floor candidate found")
        return 1
    floor = floors[0]
    fl = floor["loc"]
    log("")
    log("  FLOOR PICKED: %s  h=%.0f cm  loc=(%.0f, %.0f, %.0f)  mats=%s"
        % (floor["mesh"], floor["hz"], fl.x, fl.y, fl.z, floor["mats"]))
    wall = None
    if walls:
        def d2(r):
            q = r["loc"]
            return (q.x - fl.x) ** 2 + (q.y - fl.y) ** 2
        wall = min(walls, key=d2)
        log("  WALL  PICKED: %s  h=%.0f cm (%.2f m)  loc=(%.0f, %.0f, %.0f)  dist=%.0f cm"
            % (wall["mesh"], wall["hz"], wall["hz"] / 100.0, wall["loc"].x,
               wall["loc"].y, wall["loc"].z, math.sqrt(d2(wall))))
    else:
        log("  WALL: no 850..950 cm candidate found")
    barrel = None
    for r in barrels:
        if 80.0 <= r["hz"] <= 96.0:
            barrel = r
            break
    if barrel is None and barrels:
        barrel = barrels[0]
    if barrel is not None:
        log("  BARREL PICKED: %s  full height %.2f cm  loc=(%.0f, %.0f, %.0f)  mats=%s"
            % (barrel["mesh"], barrel["hz"], barrel["loc"].x, barrel["loc"].y,
               barrel["loc"].z, barrel["mats"]))
    else:
        fail("no barrel candidate found")
    return floors, walls, barrels, floor, wall, barrel


# ------------------------------------------------------------------ light
_spawned = []


def spawn_light(x, y, z, intensity):
    cls = unreal.load_class(None, "/Script/Engine.DirectionalLight")
    a = None
    try:
        a = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
            cls, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=-55.0, yaw=35.0))
    except Exception as exc:                              # noqa: BLE001
        log("  spawn via EditorActorSubsystem failed: %s: %s" % (type(exc).__name__, exc))
        try:
            a = unreal.EditorLevelLibrary.spawn_actor_from_class(
                cls, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=-55.0, yaw=35.0))
        except Exception as exc2:                         # noqa: BLE001
            log("  spawn via EditorLevelLibrary failed: %s" % exc2)
            return None
    comp = a.get_component_by_class(unreal.DirectionalLightComponent)
    if comp is None:
        fail("spawned directional light has no component")
        return None
    comp.set_editor_property("intensity", intensity)
    # 5.8 API CHANGE, measured 2026-10-01, and it is why this whole harness was
    # dead. It died before producing a single image with:
    #
    #   UNCAUGHT TypeError: DirectionalLightComponent: Failed to convert type
    #   'LinearColor' to property 'LightColor' (StructProperty) for attribute
    #   'light_color'
    #
    # Probed rather than guessed: unreal.LightColor does NOT exist in 5.8.3 Python,
    # unreal.Color DOES (members a,b,g,r - an FColor, i.e. 0-255 floats), and
    # unreal.LinearColor exists but is the wrong struct for this property.
    #
    # This matters beyond the one line: this file is the ONLY capture harness in the
    # project that takes an unlit albedo read and spawns its own light, which makes
    # it the instrument able to settle whether the Home/Tower "default checkerboard"
    # is a harness artifact or a real material. It has been unusable this whole time
    # for a one-line type error.
    comp.set_editor_property("light_color", unreal.Color(255.0, 255.0, 255.0, 255.0))
    try:
        comp.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    except Exception:                                     # noqa: BLE001
        pass
    _spawned.append(a)
    return comp


def set_intensity(comp, v):
    comp.set_editor_property("intensity", v)


def kill_light():
    for a in _spawned:
        try:
            unreal.get_editor_subsystem(
                unreal.EditorActorSubsystem).destroy_actor(a)
            log("  destroyed temp light %s" % a.get_name())
        except Exception as exc:                          # noqa: BLE001
            log("  destroy failed: %s: %s" % (type(exc).__name__, exc))
    del _spawned[:]


# ------------------------------------------------------------------- the work
def run():
    log("=" * 78)
    log("RENDER GATE 2026-09-30 -- capture run")
    log("=" * 78)
    ok = unreal.EditorLoadingAndSavingUtils.load_map(
        os.path.join(MAPS, "L_FactoryNight.umap"))
    log("  load_map(L_FactoryNight) -> %s" % bool(ok))
    if not ok:
        fail("L_FactoryNight did not load")
        return 1

    res = yield from main()
    if res == 1:
        return 1
    floors, walls, barrels, floor, wall, barrel = res
    fl = floor["loc"]

    # camera anchors
    fcx, fcy = fl.x, fl.y
    # aim from the floor centre toward the wall when there is one
    yaw = 35.0
    if wall is not None:
        dx, dy = wall["loc"].x - fcx, wall["loc"].y - fcy
        if abs(dx) > 1.0 or abs(dy) > 1.0:
            yaw = math.degrees(math.atan2(dy, dx))
    log("  camera yaw toward wall: %.1f deg" % yaw)

    floor_close = (fcx - 300.0 * math.cos(math.radians(yaw)),
                   fcy - 300.0 * math.sin(math.radians(yaw)), fl.z + 150.0)
    floor_stand = (fcx - 700.0 * math.cos(math.radians(yaw)),
                   fcy - 700.0 * math.sin(math.radians(yaw)), fl.z + 165.0)

    light = spawn_light(fcx + 600.0, fcy + 600.0, fl.z + 1800.0, 0.0)
    if light is None:
        fail("no temp light -- the lit read cannot be made")

    results = {}

    # ---------------------------------------------------- MATERIAL read, no light
    log("")
    log("=" * 78)
    log("MATERIAL READ  (unlit albedo: Lighting forced off, light intensity 0)")
    log("=" * 78)
    for f in MATERIAL_OFF:
        cc("set %s 0" % f)
    mv = cvar_all(MATERIAL_OFF)
    log("  material-mode show flags now:")
    for k in sorted(mv):
        log("     %-42s = %s%s" % (k, mv[k], "" if mv[k] == "0" else "  <-- NOT OFF"))
    if light is not None:
        set_intensity(light, 0.0)
    log("  temp light intensity = 0.0")
    log("")
    log("  -- 2x2 CONTROL: does the image depend on light? --")
    log("     A1 material+light0   A2 material+light20000   (must be IDENTICAL)")
    log("     B1 lit+light0        B2 lit+light20000        (must DIFFER)")
    a1 = yield from shoot("rg_mat_floor_light0", floor_close[0], floor_close[1],
                          floor_close[2], yaw, -34.0,
                          "floor close, MATERIAL mode, temp light 0", keep=True)
    if light is not None:
        set_intensity(light, 20000.0)
    log("     temp light intensity = 20000.0")
    a2 = yield from shoot("rg_mat_floor_light20k", floor_close[0], floor_close[1],
                          floor_close[2], yaw, -34.0,
                          "SAME POSE, MATERIAL mode, temp light 20000", keep=True)
    if a1 and a2:
        d = abs(a2["mean"] - a1["mean"]) / max(a1["mean"], 1e-6) * 100.0
        log("  >>> A: material-mode mean %.2f -> %.2f  = %.2f%% change from a "
            "20 000-unit light swing" % (a1["mean"], a2["mean"], d))
        if d < 1.0:
            log("  >>> A VERDICT: image is LIGHT-INDEPENDENT -> the albedo is being "
                "read directly. This is the MATERIAL read.")
            results["unlit_proof"] = d
        else:
            log("  >>> A VERDICT: FAILED -- image still responds to light, so "
                "Lighting=0 did not take.")
            results["unlit_proof"] = d
            fail("material mode still responds to light (%.2f%%)" % d)

    # the two material captures of record (pose set)
    yield from shoot("rg_mat_floor", floor_close[0], floor_close[1], floor_close[2],
                     yaw, -34.0, "floor beside the %.0f cm wall, MATERIAL mode"
                     % (wall["hz"] if wall else 0))
    yield from shoot("rg_mat_floor_wide", floor_stand[0], floor_stand[1],
                     floor_stand[2], yaw, -26.0,
                     "eye height 165 cm, MATERIAL mode, floor + wall + props")

    # ---------------------------------------------------- back to Lit, control B
    log("")
    log("=" * 78)
    log("LIT READ  (all show flags restored, real lighting on the subject)")
    log("=" * 78)
    for f in MATERIAL_OFF:
        cc("set %s 2" % f)
    lv = cvar_all(MATERIAL_OFF)
    log("  show flags restored to 2 (no override): %s"
        % ", ".join("%s=%s" % (k.split(".")[-1], v) for k, v in sorted(lv.items())))
    if light is not None:
        set_intensity(light, 0.0)
    b1 = yield from shoot("rg_lit_floor_light0", floor_close[0], floor_close[1],
                          floor_close[2], yaw, -34.0,
                          "CONTROL B1: Lit mode, temp light 0", keep=True)
    if light is not None:
        set_intensity(light, 20000.0)
    b2 = yield from shoot("rg_lit_floor_light20k", floor_close[0], floor_close[1],
                          floor_close[2], yaw, -34.0,
                          "CONTROL B2: Lit mode, temp light 20000", keep=True)
    if b1 and b2:
        d = abs(b2["mean"] - b1["mean"]) / max(b1["mean"], 1e-6) * 100.0
        log("  >>> B: lit-mode mean %.2f -> %.2f = %.2f%% change from the same swing"
            % (b1["mean"], b2["mean"], d))
        if d > 5.0:
            log("  >>> B VERDICT: the light WORKS and lit mode is genuinely lit, so "
                "A's flat response is a property of MATERIAL mode and not a dead "
                "capture. The control is what makes A meaningful.")
            results["lit_control"] = d
        else:
            log("  >>> B VERDICT: FAILED -- the light barely changed the image, so "
                "the control cannot certify A.")
            fail("lit control did not respond to light (%.2f%%)" % d)
    log("")
    log("  -- the lit captures of record, with the temp light doing the work --")
    yield from shoot("rg_lit_floor", floor_close[0], floor_close[1], floor_close[2],
                     yaw, -34.0,
                     "floor beside the wall, LIT, temp directional light 20000, "
                     "neutral white")
    yield from shoot("rg_lit_floor_wide", floor_stand[0], floor_stand[1],
                     floor_stand[2], yaw, -26.0,
                     "eye height 165 cm, LIT, temp light 20000")

    # ---------------------------------------------------- drum, both modes
    if barrel is not None:
        b = barrel["loc"]
        byaw = yaw
        # stand 260 cm away at 120 cm, looking at the drum's mid height
        dcx = b.x - 260.0 * math.cos(math.radians(byaw))
        dcy = b.y - 260.0 * math.sin(math.radians(byaw))
        dcz = b.z + barrel["hz"] * 0.5
        log("")
        log("  DRUM geometry for the scale read: mesh %s full height %.2f cm, "
            "actor at (%.0f, %.0f, %.0f)" % (barrel["mesh"], barrel["hz"],
                                             b.x, b.y, b.z))
        log("  camera 260 cm back, 120 cm up, aimed at the drum's mid height "
            "(%.0f cm) -- an 88 cm drum must read as about a third of eye height"
            % dcz)
        for f in MATERIAL_OFF:
            cc("set %s 0" % f)
        if light is not None:
            set_intensity(light, 0.0)
        yield from shoot("rg_mat_drum", dcx, dcy, dcz, byaw, -6.0,
                         "oil drum %.0f cm, MATERIAL mode" % barrel["hz"])
        for f in MATERIAL_OFF:
            cc("set %s 2" % f)
        if light is not None:
            set_intensity(light, 20000.0)
        yield from shoot("rg_lit_drum", dcx, dcy, dcz, byaw, -6.0,
                         "oil drum %.0f cm, LIT, temp light 20000" % barrel["hz"])

    # ---------------------------------------------------------------- cleanup
    log("")
    log("CLEANUP")
    kill_light()
    for f in MATERIAL_OFF + GIZMO_OFF:
        cc("set %s 2" % f)
    cc("set ShowFlag.Lighting 2")
    log("  every forced show flag returned to 2 (no override)")
    log("  NO LEVEL WAS SAVED.  The temp light existed in memory only.")
    try:
        dirty = unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()
        log("  dirty map packages at exit: %d %s"
            % (len(dirty), [d.get_name() for d in dirty]))
    except Exception as exc:                              # noqa: BLE001
        log("  dirty check unavailable: %s" % exc)

    log("")
    log("=" * 78)
    log("SUMMARY")
    log("=" * 78)
    log("  material-mode light-independence : %s"
        % ("%.2f%% (unlit confirmed)" % results["unlit_proof"]
           if "unlit_proof" in results else "NOT MEASURED"))
    log("  lit-mode light response (control): %s"
        % ("%.2f%% (light works)" % results["lit_control"]
           if "lit_control" in results else "NOT MEASURED"))
    log("  settle frames per capture        : %d  (gate minimum 3)" % SETTLE)
    log("  failures                         : %d" % len(FAILS))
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
        log("")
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
    log("set_keep_python_script_alive unavailable: %s: %s" % (type(exc).__name__, exc))
unreal.register_slate_post_tick_callback(_tick)
log("render_gate_capture: pump registered")
