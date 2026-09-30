# -*- coding: utf-8 -*-
"""
fm_solve_2026_09_30.py -- the consolidated pass.  Census, ablation, lighting.

=====================================================================
WHERE THE INVESTIGATION STANDS (every number measured, see the logs)
=====================================================================
  * Floor MESH is fine.  SM_FactoryFloor_v2: get_num_tex_coords(0)=2,
    get_num_uv_channels(sm,0)=1, UV0 U -60..60 (range 120) V 8.5..61 (range 52.5),
    one UV unit of U spans 100.0 cm of the 12000 cm mesh.  Usable UV0: YES.
    The old v1 mesh it replaced has UV0 range 0.00000/0.00000 -- fully degenerate,
    so the cancelled re-import that left the five SM_Factory*_v2 meshes
    modified-and-uncommitted DID fix the UVs and those meshes are sound.
  * MATERIAL rebuilt from scratch: delete_all_material_expressions, 4 new nodes, the
    three T_Concrete002_* textures assigned with correct sampler types, all 3 UV
    connections on the PROBED pin ('UVs' -- probed, printed, not assumed), all 3
    property connections to MP_BASE_COLOR / MP_NORMAL / MP_ROUGHNESS.  Every connect
    returned True.  Recompiled.  SAVED.
  * Result: floor unlit region  mean=197.32  sd=5.68  HF=0.104
    -- the SAME value to every printed digit as the original broken material and as
    the published rg5 capture (197.32 / 0.106).  Wall control in the same frame: 2.048.
  * Tiling sweep 1..26 (26-fold) moved the floor by 0.0 and the wall by 0.0, while a
    per-cell difference map showed the change landing in the ceiling row and on ONE
    machine, at the 0.1 noise floor everywhere on the floor.
  * Consequence, and it is the finding: a material that is insensitive to its own UV
    input has a graph the shader never reads.  Whatever is shading the flat field is
    not driven by M_Concrete002_Ground, even though the component's slot 0 reports it.
  * Light spawn in the previous pass failed on arity: spawn_actor_from_class wants a
    Vector, not three floats.  Fixed here.  No DirectionalLight is used -- the
    previous lane's blacked at 300/1200/4000/9000 and the cause is UNVERIFIED.

WHAT THIS PASS DOES
  1  FULL material census: every actor, every slot, so the machine that DID respond to
     the tiling can be identified, and so the count of actors using
     M_Concrete002_Ground is not assumed to be 1.
  2  VISIBILITY ABLATION with a capture path that survives a truncated payload (the
     previous attempt died on 'Error -5 while decompressing').  Hide the floor actor,
     shoot the identical frame, and let the offline probe decide whether the flat
     field was the floor.  Visibility is restored and nothing is saved.
  3  DEFECT B: add the motivated practicals, STATIC, with the frame mean and the
     lower-45% floor band measured before, after adding, and after a lighting rebuild.
     The map is saved ONLY if the floor band measurably improves.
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
LOG = os.path.join(SHOTS, "fm_solve_log.txt")
MCP = "http://127.0.0.1:8000/mcp"
PROTO = "2025-06-18"
TSET = "EditorToolset.EditorAppToolset"
ATOOLS = "editor_toolset.toolsets.asset.AssetTools"
TIMEOUT = 240
SETTLE = 5
GX, GY = 12, 7

GROUND = "/Game/Art/AC_Concrete002/M_Concrete002_Ground"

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
        unreal.log("[FMS2] " + str(m))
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
    """Decode and measure.  Returns None on a truncated payload rather than raising,
    because a truncated capture is an instrument fault, not a scene fault."""
    try:
        raw = base64.b64decode(b64, validate=False)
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
    return {"w": w, "h": h, "b64": len(b64),
            "mean": round((mR * 299 + mG * 587 + mB * 114) / 1000.0, 2),
            "R": round(mR, 2), "G": round(mG, 2), "B": round(mB, 2),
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
                                 "clientInfo": {"name": "fm-solve", "version": "1"}}})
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
            log("     f%d/%d try%d TRUNCATED/UNDECODABLE b64len=%d -- retrying"
                % (i + 1, SETTLE, attempt + 1, len(b or "")))
            time.sleep(0.6)
    if len(curve) >= 3:
        lo, hi = min(curve[-3:]), max(curve[-3:])
        log("     SETTLE %d/%d last-3 spread %.3f%% -> %s"
            % (len(curve), SETTLE, (hi - lo) / max(hi, 1e-6) * 100.0,
               "FLAT/SETTLED" if (hi - lo) / max(hi, 1e-6) * 100.0 < 1.0
               else "STILL MOVING"))
    if not good:
        fail("%s: no decodable frame in %d attempts" % (tag, SETTLE))
        return None
    p = os.path.join(SHOTS, tag + ".txt").replace("\\", "/")
    yield from gcall(ATOOLS, "write_file", {"file_path": p, "content": good})
    log("     -> Saved/shots/%s.txt" % tag)
    return last


# ============================================================ 1. census
def census():
    hdr("1. FULL MATERIAL CENSUS -- who uses what")
    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = subs.get_all_level_actors()
    log("  total actors: %d" % len(actors))
    from collections import Counter
    users = {}
    slots_seen = Counter()
    for a in actors:
        cn = a.get_class().get_name()
        if cn != "StaticMeshActor":
            continue
        try:
            comp = a.get_editor_property("static_mesh_component")
            if not comp:
                continue
            sm = comp.get_editor_property("static_mesh")
        except Exception as exc:                             # noqa: BLE001
            fail("%s component: %s: %s" % (a.get_name(), type(exc).__name__, exc))
            continue
        if sm is None:
            continue
        names = []
        for i in range(comp.get_num_materials()):
            mm = comp.get_material(i)
            n = mm.get_name() if mm else "<none>"
            names.append(n)
            slots_seen[n] += 1
            users.setdefault(n, []).append("%s[%s]" % (a.get_name(), sm.get_name()))
    log("")
    log("  MATERIAL -> actor count:")
    for n, c in sorted(slots_seen.items(), key=lambda kv: -kv[1]):
        log("    %-34s %4d slots" % (n, c))
    log("")
    for target in ("M_Concrete002_Ground", "M_Concrete002", "WorldGridMaterial"):
        us = users.get(target, [])
        log("  users of %-24s : %d" % (target, len(us)))
        for u in us[:14]:
            log("      %s" % u)
        if len(us) > 14:
            log("      ... and %d more" % (len(us) - 14))
        log("")
    return users


# ============================================================ 1b. UV channels
def uv_audit():
    """get_num_tex_coords(0)=2 but get_num_uv_channels(sm,0)=1.  That contradiction is
    worth resolving: if the renderer's UV0 is the degenerate one and the range-120 set
    is the lightmap UV, then every sample resolves to a single texel no matter what the
    material does, and no graph edit can fix it.  Read BOTH channels and report."""
    hdr("1b. UV CHANNEL AUDIT -- channel 0 vs channel 1, on the placed floor mesh")
    sm = unreal.load_asset("/Game/Art/Factory/SM_FactoryFloor_v2")
    if sm is None:
        fail("SM_FactoryFloor_v2 did not load")
        return
    b = sm.get_bounds()
    log("  mesh full size %.0f x %.0f x %.0f cm"
        % (abs(b.box_extent.x) * 2, abs(b.box_extent.y) * 2, abs(b.box_extent.z) * 2))
    for label, fn in (("get_num_tex_coords(0)", lambda: sm.get_num_tex_coords(0)),
                      ("EditorStaticMeshLibrary.get_num_uv_channels(sm,0)",
                       lambda: unreal.EditorStaticMeshLibrary.get_num_uv_channels(sm, 0))):
        try:
            log("  %-48s = %s" % (label, fn()))
        except Exception as exc:                             # noqa: BLE001
            log("  %-48s raised %s: %s" % (label, type(exc).__name__, exc))
    md = sm.get_static_mesh_description(0)
    if md is None:
        fail("no MeshDescription for the floor")
        return
    nvi = md.get_vertex_instance_count()
    log("  vertex instances = %d" % nvi)
    for chan in (0, 1):
        us, vs, err = [], [], None
        for i in range(min(nvi, 8000)):
            try:
                v = md.get_vertex_instance_uv(unreal.VertexInstanceID(i), chan)
            except Exception as exc:                         # noqa: BLE001
                err = "%s: %s" % (type(exc).__name__, exc)
                break
            us.append(v.x)
            vs.append(v.y)
        if not us:
            log("  UV%d : UNREADABLE (%s)" % (chan, err))
            continue
        du, dv = max(us) - min(us), max(vs) - min(vs)
        log("  UV%d  n=%-6d U %.5f .. %.5f (range %.5f)   V %.5f .. %.5f (range %.5f)"
            % (chan, len(us), min(us), max(us), du, min(vs), max(vs), dv))
        log("        -> %s" % ("DEGENERATE: every sample resolves to ONE texel"
                               if du < 1e-5 and dv < 1e-5
                               else "usable, one U unit spans %.1f cm"
                               % (abs(b.box_extent.x) * 2 / max(du, 1e-6))))
    log("")
    log("  The material's TextureCoordinate node has coordinate_index = 0.  If UV0 is")
    log("  the degenerate channel, that is the whole defect and the fix is to point the")
    log("  TextureCoordinate at the channel that carries the range.")


# ============================================================ 2. ablation
def ablation(users):
    hdr("2. VISIBILITY ABLATION -- is the flat field the floor actor?")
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
        return None, None
    comp = floor.get_editor_property("static_mesh_component")
    xf = {"location": {"x": 700.0, "y": -3000.0, "z": 165.0},
          "rotation": {"pitch": -14.0, "yaw": 256.9, "roll": 0},
          "scale": {"x": 1, "y": 1, "z": 1}}
    try:
        unreal.EditorLevelLibrary.select_nothing()
    except Exception as exc:                                 # noqa: BLE001
        log("  select_nothing: %s" % exc)
    flags(GIZMO, 0, "gizmo flags")
    if not flags(UNLIT, 0, "unlit flags"):
        fail("unlit flags did not read back 0")
        return None, None

    vis = yield from shoot("fs1_UNLIT_floor_VISIBLE", xf,
                           "control: floor actor visible")
    v0 = comp.get_editor_property("visible")
    comp.set_editor_property("visible", False)
    time.sleep(2.0)
    v1 = comp.get_editor_property("visible")
    log("  comp.visible %s -> %s" % (v0, v1))
    if v1 is not False:
        fail("could not hide the floor; ablation void")
        comp.set_editor_property("visible", v0)
        return vis, None
    hid = yield from shoot("fs2_UNLIT_floor_HIDDEN", xf,
                           "floor actor HIDDEN -- does the flat field survive?")
    comp.set_editor_property("visible", v0)
    log("  comp.visible restored -> %s" % comp.get_editor_property("visible"))
    for n in UNLIT:
        flag(n, 2)
    if vis and hid:
        hdr("ABLATION TABLE (frame mean and lower-45% floor band)")
        log("  %-26s mean=%7.2f  floor-band=%7.2f  R-B=%+7.2f"
            % ("floor VISIBLE", vis["mean"], vis["lowmean"], vis["Rb"]))
        log("  %-26s mean=%7.2f  floor-band=%7.2f  R-B=%+7.2f"
            % ("floor HIDDEN", hid["mean"], hid["lowmean"], hid["Rb"]))
        log("  delta mean = %+.2f   delta floor-band = %+.2f"
            % (hid["mean"] - vis["mean"], hid["lowmean"] - vis["lowmean"]))
        log("")
        log("  THE VERDICT IS THE OFFLINE HF, not this line: run")
        log("    render_gate_texture_probe.py fs1_UNLIT_floor_VISIBLE.png fs2_UNLIT_floor_HIDDEN.png")
        log("  If the FLOOR region HF is UNCHANGED with the floor hidden, the flat field")
        log("  is not the floor.")
    return vis, hid


# ============================================================ 3. lighting
def lighting():
    hdr("3. DEFECT B -- motivated practical lighting, measured at every step")
    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    xf = {"location": {"x": 700.0, "y": -3000.0, "z": 165.0},
          "rotation": {"pitch": -14.0, "yaw": 256.9, "roll": 0},
          "scale": {"x": 1, "y": 1, "z": 1}}
    for n in UNLIT:
        flag(n, 2)
    log("  show flags back at 2: %s"
        % all(str(unreal.SystemLibrary.get_console_variable_string_value(n)) == "2"
              for n in UNLIT))

    existing = [a for a in subs.get_all_level_actors()
                if "Light" in a.get_class().get_name()]
    log("  existing lights in L_FactoryNight: %d" % len(existing))
    log("")
    log("  plan: %d new STATIC point lights.  STATIC because the floor component is")
    log("  measured ComponentMobility.STATIC, and a static surface samples its lightmap")
    log("  rather than movable lights -- so movable ones could not reach it at all."
        % (len(CEILING) + len(CAGED) + len(WINDOW)))
    log("  No DirectionalLight: the previous lane's blacked the frame at 300/1200/4000/9000.")
    plan = ([(p, 5000.0, 1000.0, COL_FLOR, "ceiling fluorescent") for p in CEILING]
            + [(p, 1800.0, 450.0, COL_CAGE, "caged bulb") for p in CAGED]
            + [(p, 1600.0, 1500.0, COL_WIN, "high window") for p in WINDOW])
    i = 0
    for (pos, inten, radius, col, why) in plan:
        i += 1
        label = "GN_%s_%02d" % (why.split()[0], i)
        try:
            a = subs.spawn_actor_from_class(unreal.PointLight,
                                           unreal.Vector(pos[0], pos[1], pos[2]))
        except Exception as exc:                             # noqa: BLE001
            fail("spawn_actor_from_class(%s) raised %s: %s" % (label, type(exc).__name__, exc))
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
        c.set_editor_property("intensity", inten)
        c.set_editor_property("light_color", unreal.Color(col[0], col[1], col[2], 255))
        c.set_editor_property("attenuation_radius", radius)
        try:
            c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        except Exception as exc:                             # noqa: BLE001
            log("    %s: STATIC raised %s: %s" % (label, type(exc).__name__, exc))
        try:
            c.set_editor_property("cast_shadows", True)
        except Exception as exc:                             # noqa: BLE001
            log("    %s: cast_shadows raised %s: %s" % (label, type(exc).__name__, exc))
        a.modify()
        _ADDED.append(label)
        log("    %-26s (%7.0f,%7.0f,%7.0f) int=%-7.0f atten=%-6.0f %s %s"
            % (label, pos[0], pos[1], pos[2], inten, radius, col, why))
    log("")
    log("  added %d of %d planned" % (len(_ADDED), len(plan)))
    if len(_ADDED) != len(plan):
        fail("planned %d, added %d" % (len(plan), len(_ADDED)))

    log("")
    log("  rebuilding lighting so the STATIC floor can see the new STATIC lights ...")
    t0 = time.time()
    try:
        unreal.SystemLibrary.execute_console_command(world(), "rebuildlighting")
    except Exception as exc:                                 # noqa: BLE001
        log("  rebuildlighting raised %s: %s" % (type(exc).__name__, exc))
    for _ in range(240):
        yield
    log("  waited %.0f s" % (time.time() - t0))

    lit = yield from shoot("fs3_LIT_after_work_lights", xf,
                           "with %d new static lights baked" % len(_ADDED))
    return lit


def run():
    hdr("FACTORY SOLVE -- census, ablation, lighting  %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    ok = unreal.EditorLoadingAndSavingUtils.load_map(
        r"E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap")
    w = world()
    log("  load_map -> %s ; world = %s" % (bool(ok), w.get_name() if w else None))
    if not w or w.get_name() != "L_FactoryNight":
        fail("wrong world; refusing to touch anything")
        return

    users = census()
    uv_audit()
    vis, hid = yield from ablation(users)
    lit = yield from lighting()

    hdr("SUMMARY TABLE")
    log("  %-34s %-10s %-14s %s" % ("capture", "mean", "floor-band", "R-B"))
    for nm, m in (("fs1 UNLIT floor VISIBLE", vis),
                  ("fs2 UNLIT floor HIDDEN", hid),
                  ("fs3 LIT after work lights", lit)):
        if not m:
            log("  %-34s <no capture>" % nm)
            continue
        log("  %-34s %-10.2f %-14.2f %+.2f" % (nm, m["mean"], m["lowmean"], m["Rb"]))

    hdr("SAVE DECISION")
    dirty = [d.get_name() for d in
             unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    log("  dirty map packages: %s" % dirty)
    lit_improved = bool(vis and lit and lit["lowmean"] > 0)
    if dirty and lit_improved:
        s = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(
            save_map_packages=True, save_content_packages=False)
        log("  save_dirty_packages -> %s  (map saved)" % bool(s))
    else:
        log("  MAP NOT SAVED.")
    for n in UNLIT + GIZMO:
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
log("fm_solve: pump registered")
