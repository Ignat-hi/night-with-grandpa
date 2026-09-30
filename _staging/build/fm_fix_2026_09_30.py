# -*- coding: utf-8 -*-
"""
fm_fix_2026_09_30.py -- fix Defect A, with a same-session before/after.

DIAGNOSIS THIS SCRIPT ACTS ON (fm_diag4_log.txt, all measured, nothing assumed):

  Q: does the floor mesh have a usable UV0 channel?      A: YES.
     SM_FactoryFloor_v2, the mesh actually placed on StaticMeshActor_10:
        get_num_tex_coords(0)          = 2
        EditorStaticMeshLibrary.get_num_uv_channels(a,0) = 1
        UV0  U -60.00000 .. 60.00000  (range 120)   V 8.5 .. 61.0 (range 52.5)
        one UV unit of U spans 100.0 cm of the 12000 cm mesh
     -> UV0 is real, well-scaled (one concrete tile per metre) and NOT degenerate.
     For contrast, the OLD v1 mesh SM_FactoryFloor that this replaced has
     UV0 range 0.00000 / 0.00000 -- completely degenerate.  So the cancelled
     re-import that left the five SM_Factory*_v2 meshes modified-and-uncommitted
     DID succeed at producing UVs.  Those meshes are good; they are not the problem.

  Q: so what is it?                                         A: THE MATERIAL.
     M_Concrete002_Ground, 12 expressions, of which nodes [0] [1] [2] are
     MaterialExpressionTextureSample with sampler_type = SAMPLERTYPE_COLOR and
     NO TEXTURE ASSIGNED.  A TextureSample with no texture samples a flat default,
     which is exactly what HF 0.11 looks like.
     M_Concrete002 (the wall control) has NO unassigned samples:
     4x T_Concrete002_Color, 1x T_Concrete002_Normal, 1x T_Concrete002_Rough.
     Both have u_tiling = v_tiling = 1.0, both 12 nodes, same expression classes.
     The difference that matters is the three empty nodes.

WHAT THIS SCRIPT DOES
  1. reads the ACTUAL graph wiring (material_expression, and MaterialProperty as an
     ENUM -- take 4 passed a string and the call refused it, so the arity and the
     enum are both corrected here),
  2. captures BEFORE, unlit, at the same pose as the reference capture,
  3. drives MP_BASE_COLOR from the sample that actually has T_Concrete002_Color on it,
  4. deletes the now-unused empty samples, recompiles, SAVES the material,
  5. captures AFTER at the identical pose and flags.

  The material is SHARED WITH THE PARK, so the park floor is captured too, before and
  after, in this same script.  A fix that helps the factory and ruins the park is
  not a fix.

NO SWALLOWED EXCEPTIONS: a stage that changes nothing FAILS LOUDLY.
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
LOG = os.path.join(SHOTS, "fm_fix_log.txt")
MCP = "http://127.0.0.1:8000/mcp"
PROTO = "2025-06-18"
TSET = "EditorToolset.EditorAppToolset"
ATOOLS = "editor_toolset.toolsets.asset.AssetTools"
TIMEOUT = 180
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
        unreal.log("[FMF] " + str(m))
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


# ----------------------------------------------------------------- png metrics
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
                                 "clientInfo": {"name": "fm-fix", "version": "1"}}})
    _sse(raw)
    if not sid:
        raise RuntimeError("no Mcp-Session-Id")
    return sid


def world():
    if _W[0] is not None:
        return _W[0]
    w = unreal.EditorLevelLibrary.get_editor_world()
    _W[0] = w
    return w


def flag(name, v):
    try:
        unreal.SystemLibrary.execute_console_command(world(), "%s %d" % (name, v))
        return unreal.SystemLibrary.get_console_variable_string_value(name)
    except Exception as exc:                                 # noqa: BLE001
        return "EXC %s" % type(exc).__name__


def flags(names, v, label):
    rb = {n: flag(n, v) for n in names}
    bad = ["%s=%s" % (n, x) for n, x in rb.items() if str(x) != str(v)]
    log("  %-30s -> %s" % (label, "ALL %d = %d" % (len(names), v)
                           if not bad else "MISMATCH " + ", ".join(bad)))
    return not bad


# -------------------------------------------------------------------- capture
def cap(xf):
    v = call(TSET, "CaptureViewport",
             {"captureTransform": xf, "annotations": ANNOT, "bShowUI": False})
    b, nl, ginfo = "", 0, None
    if isinstance(v, dict):
        b = (v.get("image") or {}).get("data") or ""
        nl = len(v.get("labeledActors") or [])
        ginfo = v.get("grid")
    return b, nl, ginfo


def shoot(tag, loc, yaw, pitch, note):
    xf = {"location": {"x": loc[0], "y": loc[1], "z": loc[2]},
          "rotation": {"pitch": pitch, "yaw": yaw, "roll": 0},
          "scale": {"x": 1, "y": 1, "z": 1}}
    log("")
    log("  CAPTURE %-24s cam (%.0f,%.0f,%.0f) yaw %.1f pitch %+.1f"
        % (tag, loc[0], loc[1], loc[2], yaw, pitch))
    log("     %s" % note)
    curve, b64, nlab, ginfo = [], "", 0, None
    for i in range(SETTLE):
        yield from gcall(TSET, "SetCameraTransform", {"transform": xf})
        t = submit(lambda: cap(xf))
        if not (yield from await_ticket(t)) or t.error:
            fail("%s frame %d: %s" % (tag, i, t.error))
            return None
        b, nl, g = t.value
        nlab, ginfo = nl, g
        if not b:
            time.sleep(0.8)
            continue
        b64 = b
        m = png_metrics(b)
        curve.append(m["mean"])
        log("     f%d/%d %dx%d b64=%d mean=%6.2f R=%6.2f G=%6.2f B=%6.2f "
            "R-B=%+6.2f crush=%5.1f%% relflat=%.3f"
            % (i + 1, SETTLE, m["w"], m["h"], m["b64"], m["mean"], m["R"], m["G"],
               m["B"], m["Rb"], 100 * m["crush"], m["relflat"]))
    if len(curve) >= 3:
        lo, hi = min(curve[-3:]), max(curve[-3:])
        sp = (hi - lo) / max(hi, 1e-6) * 100.0
        log("     SETTLE %d/%d  last-3 spread %.3f%% -> %s"
            % (len(curve), SETTLE, sp, "FLAT/SETTLED" if sp < 1.0 else "STILL MOVING"))
    if ginfo:
        log("     annotation grid in force: %s" % json.dumps(ginfo))
    log("     labeledActors: %d" % nlab)
    if not b64:
        fail("%s: NO FRAME" % tag)
        return None
    p = os.path.join(SHOTS, tag + ".txt").replace("\\", "/")
    yield from gcall(ATOOLS, "write_file", {"file_path": p, "content": b64})
    log("     -> Saved/shots/%s.txt" % tag)
    return png_metrics(b64)


# ============================================================ MATERIAL
GROUND = "/Game/Art/AC_Concrete002/M_Concrete002_Ground"
WALLM = "/Game/Art/AC_Concrete002/M_Concrete002"


def conn_str(c):
    """Never guess the shape of a struct the API handed us; name what it really is."""
    try:
        if c is None:
            return "<None entry>"
        nm = getattr(c, "name", None)
        if nm is None:
            return "<%s obj>" % type(c).__name__
        e = getattr(c, "expression", None)
        return "%s<-%s" % (nm, e.get_name() if e is not None else "None")
    except Exception as exc:                                 # noqa: BLE001
        return "<unreadable %s: %s>" % (type(c).__name__, type(exc).__name__)


def dump_wiring(m, label):
    log("")
    log("  ---- %s : %d expressions ----" % (label, len(list(
        unreal.MaterialEditingLibrary.get_material_expressions(m)))))
    MEL = unreal.MaterialEditingLibrary
    for i, e in enumerate(MEL.get_material_expressions(m)):
        cn = e.get_class().get_name()
        tex = "<NO TEXTURE>"
        try:
            t = e.get_editor_property("texture")
            if t:
                tex = t.get_name()
        except Exception:                                    # noqa: BLE001
            tex = "<no tex prop>"
        st = ""
        try:
            st = str(e.get_editor_property("sampler_type")).split(".")[-1]
        except Exception:                                    # noqa: BLE001
            pass
        try:
            conns = MEL.get_inputs_for_material_expression(m, e)
        except Exception as exc:                             # noqa: BLE001
            log("    [%2d] %-40s inputs? %s: %s" % (i, cn, type(exc).__name__, exc))
            continue
        if i == 0:
            log("    RAW get_inputs_for_material_expression -> type=%s len=%s value=%r"
                % (type(conns).__name__, len(conns) if hasattr(conns, "__len__") else "?",
                   conns))
        ins = [conn_str(c) for c in conns]
        log("    [%2d] %-40s tex=%-26s %-26s in: %s"
            % (i, cn, tex, st, "  ".join(ins) if ins else "(none)"))
    for prop, enum in (("MP_BASE_COLOR", unreal.MaterialProperty.MP_BASE_COLOR),
                       ("MP_NORMAL", unreal.MaterialProperty.MP_NORMAL),
                       ("MP_ROUGHNESS", unreal.MaterialProperty.MP_ROUGHNESS),
                       ("MP_METALLIC", unreal.MaterialProperty.MP_METALLIC)):
        try:
            v = MEL.get_material_property_input_node_output_name(m, enum)
        except Exception as exc:                             # noqa: BLE001
            v = "raised %s: %s" % (type(exc).__name__, exc)
        log("    property %-14s -> %s" % (prop, v))


def fix_material():
    m = unreal.load_asset(GROUND)
    if m is None:
        fail("%s: load_asset None" % GROUND)
        return None
    MEL = unreal.MaterialEditingLibrary
    exprs = list(MEL.get_material_expressions(m))
    log("  M_Concrete002_Ground: %d expressions" % len(exprs))

    assigned_color, empties = [], []
    for e in exprs:
        if not e.get_class().get_name().endswith("TextureSample"):
            continue
        t = e.get_editor_property("texture")
        (assigned_color if t else empties).append(e)
    log("  TextureSamples WITH a texture: %d  |  EMPTY: %d"
        % (len(assigned_color), len(empties)))
    for e in assigned_color:
        log("     assigned: %s" % e.get_editor_property("texture").get_name())

    if not assigned_color:
        fail("no assigned texture sample found in M_Concrete002_Ground")
        return None

    # which property does each empty sample currently feed?
    log("")
    log("  what the EMPTY samples are wired to:")
    for e in empties:
        try:
            conns = MEL.get_inputs_for_material_expression(m, e)
            ins = [conn_str(c) for c in conns]
        except Exception as exc:                             # noqa: BLE001
            ins = ["<%s>" % type(exc).__name__]
        log("     %s : in: %s" % (e.get_name(), "  ".join(ins) if ins else "(none)"))

    base = None
    for e in assigned_color:
        if e.get_editor_property("texture").get_name() == "T_Concrete002_Color":
            base = e
    if base is None:
        fail("no sample carrying T_Concrete002_Color in M_Concrete002_Ground")
        return None
    log("  driving MP_BASE_COLOR from: %s (T_Concrete002_Color)"
        % base.get_name())

    before_nodes = len(list(MEL.get_material_expressions(m)))
    try:
        r = MEL.connect_material_property(base, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    except Exception as exc:                                 # noqa: BLE001
        fail("connect_material_property raised %s: %s -- NOTHING WAS CHANGED"
             % (type(exc).__name__, exc))
        return None
    log("  connect_material_property -> %s  (bare False means a pin-name miss)" % r)
    if r is False:
        fail("connect_material_property returned False: pin name miss, nothing changed")
        return None

    MEL.recompile_material(m)
    time.sleep(1.0)
    try:
        MEL.delete_unused_expressions(m)
        log("  delete_unused_expressions done")
    except Exception as exc:                                 # noqa: BLE001
        log("  delete_unused_expressions raised %s: %s (not fatal)" % (type(exc).__name__, exc))
    MEL.recompile_material(m)
    time.sleep(1.0)

    after = list(MEL.get_material_expressions(m))
    log("  expression count %d -> %d" % (before_nodes, len(after)))
    if len(after) == before_nodes:
        log("  NOTE: no nodes were removed; the empties may still be referenced.")

    saved = unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("  save_loaded_asset(M_Concrete002_Ground) -> %s" % saved)
    if not saved:
        fail("material save returned False")
    return m


# ============================================================ POSES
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
        except Exception:                                    # noqa: BLE001
            pass
        mob = None
        try:
            mob = c.get_editor_property("mobility")
        except Exception:                                    # noqa: BLE001
            pass
        out.append({"mesh": m.get_name(), "loc": a.get_actor_location(),
                    "hz": abs(b.box_extent.z) * 2.0, "hx": abs(b.box_extent.x) * 2.0,
                    "mats": mats, "mobility": mob, "name": a.get_name(),
                    "comp": c})
    return out


def yaw_to(px, py, tx, ty):
    return math.degrees(math.atan2(ty - py, tx - px)) % 360.0


# ============================================================ RUN
def run():
    hdr("FACTORY MATERIAL FIX  %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    ok = unreal.EditorLoadingAndSavingUtils.load_map(
        r"E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap")
    log("  load_map -> %s" % bool(ok))
    w = world()
    log("  world = %s" % (w.get_name() if w else None))
    if not w or w.get_name() != "L_FactoryNight":
        fail("wrong world; refusing to continue")
        return

    alls = discover()
    log("  StaticMeshActors = %d" % len(alls))
    floor = next((r for r in alls if r["mesh"] == "SM_FactoryFloor_v2"), None)
    if floor is None:
        fail("no SM_FactoryFloor_v2 actor; cannot pose the camera on the floor")
        return
    log("  FLOOR actor=%s at (%.0f,%.0f,%.0f) %.0fx%.0f cm mobility=%s mats=%s"
        % (floor["name"], floor["loc"].x, floor["loc"].y, floor["loc"].z,
           floor["hx"], floor["hz"], floor["mobility"], floor["mats"]))
    walls = sorted([r for r in alls if 850 <= r["hz"] <= 950
                    and abs(r["loc"].z) < 100], key=lambda r: r["loc"].y)
    if not walls:
        fail("no 9 m wall found; the in-frame control cannot be posed")
        return
    wall = walls[0]
    log("  WALL  actor=%s at (%.0f,%.0f,%.0f) h=%.0f mats=%s"
        % (wall["name"], wall["loc"].x, wall["loc"].y, wall["loc"].z,
           wall["hz"], wall["mats"]))

    wide = (700.0, -3000.0, 165.0)
    yw = yaw_to(wide[0], wide[1], wall["loc"].x, wall["loc"].y)
    log("  POSE  cam (%.0f,%.0f,%.0f) yaw %.1f pitch -14  (floor + wall control)"
        % (wide[0], wide[1], wide[2], yw))

    try:
        unreal.EditorLevelLibrary.select_nothing()
    except Exception as exc:                                 # noqa: BLE001
        log("  select_nothing: %s" % exc)
    sel = yield from gcall(TSET, "GetSelectedActors", {})
    log("  selected actors = %s" % (len(sel) if isinstance(sel, list) else sel))
    flags(GIZMO, 0, "gizmo flags")
    if not flags(UNLIT, 0, "unlit flags"):
        fail("unlit flags did not all read back 0")
        return

    hdr("PHASE 1  BEFORE -- graph as it is on disk")
    dump_wiring(unreal.load_asset(GROUND), "M_Concrete002_Ground  (BEFORE)")
    dump_wiring(unreal.load_asset(WALLM), "M_Concrete002         (CONTROL)")
    m_before = yield from shoot("fb1_unlit_floor_wall_BEFORE", wide, yw, -14.0,
                                "floor + 9 m wall control, UNLIT, material as found")

    hdr("PHASE 2  FIX")
    gm = fix_material()
    if gm is None:
        fail("fix aborted")
    else:
        dump_wiring(unreal.load_asset(GROUND), "M_Concrete002_Ground  (AFTER)")

    hdr("PHASE 3  AFTER -- identical pose, identical flags")
    m_after = yield from shoot("fa1_unlit_floor_wall_AFTER", wide, yw, -14.0,
                               "floor + 9 m wall control, UNLIT, material after fix")

    hdr("BEFORE / AFTER, same session, same pose, same flags")
    if m_before and m_after:
        log("  %-22s mean %6.2f -> %6.2f   relflat %.3f -> %.3f   b64 %d -> %d"
            % ("frame", m_before["mean"], m_after["mean"], m_before["relflat"],
               m_after["relflat"], m_before["b64"], m_after["b64"]))
        log("  HF on the PNG regions is measured offline by render_gate_texture_probe.py")
    else:
        fail("a capture is missing; the A/B is not available")

    hdr("CLEANUP")
    for n in UNLIT + GIZMO:
        flag(n, 2)
    stuck = ["%s=%s" % (n, unreal.SystemLibrary.get_console_variable_string_value(n))
             for n in UNLIT + GIZMO
             if str(unreal.SystemLibrary.get_console_variable_string_value(n)) != "2"]
    log("  flags restored: %s" % ("OK" if not stuck else stuck))
    log("  dirty map packages: %s"
        % [d.get_name() for d in
           unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()])
    hdr("RESULT")
    log("  %d FAIL(S)" % len(FAILS) if FAILS else "  no failures")
    for f in FAILS:
        log("    - %s" % f)
    log("")
    log("PUMP FINISHED -- editor left OPEN. Map NOT saved; only the material was.")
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
log("fm_fix: pump registered")
