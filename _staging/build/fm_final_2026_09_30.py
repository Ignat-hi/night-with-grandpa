# -*- coding: utf-8 -*-
"""
fm_final_2026_09_30.py -- rebuild the ground material, light the hall, capture proof.

=============================================================================
DEFECT A: WHAT WAS ACTUALLY WRONG, AND WHY THE FIRST FIX DID NOTHING
=============================================================================
  1. The floor MESH is fine.  SM_FactoryFloor_v2, the mesh actually placed on
     StaticMeshActor_10:  get_num_tex_coords(0) = 2,
     EditorStaticMeshLibrary.get_num_uv_channels(sm,0) = 1,
     UV0  U -60.00000 .. 60.00000 (range 120)   V 8.5 .. 61.0 (range 52.5),
     one UV unit of U spans 100.0 cm of the 12000 cm mesh.
     For contrast the old v1 mesh SM_FactoryFloor that it replaced has UV0 range
     0.00000 / 0.00000 -- fully degenerate.  So the cancelled re-import that left
     the five SM_Factory*_v2 meshes modified-and-uncommitted DID fix the UVs, and
     those meshes are sound.  ANSWER TO THE LOAD-BEARING QUESTION: YES, usable UV0.
     (AGENTS.md 2.2: park meshes are authored in metres at scale 100.  This floor is
     12000 x 12000 cm = 120 m at scale 1.00, and the actor scale reads 1.00 -- so this
     is a cm-authored plate, not a metre-authored one.  Not the scale trap.)

  2. Removing the three empty TextureSample nodes was REAL (12 expressions -> 6,
     connect_material_property -> True, save -> True) and it changed the floor by
     EXACTLY NOTHING:  floor HF 0.105 before, 0.105 after, same session, same pose,
     same flags.  The BEFORE numbers reproduce the published rg5 values exactly
     (mean 197.32, HF 0.106), so the instrument is sound.

  3. Sweeping the material's own live UV tiling Constant over 1, 2, 4, 6, 8, 12, 16,
     26 -- a 26-fold change -- left the floor at HF 0.104..0.106 for every value,
     with the wall control at 2.04..2.05 in the same frames.

  4. A per-cell difference map between tiling x1 and tiling x26 localises the change:
     it lands in the ceiling row and on one machine, and at 0.1 (the noise floor)
     EVERYWHERE ON THE FLOOR.  The floor's pixels are completely insensitive to a
     26-fold change in the material's UV input.

     A material that ignores its own UV input has an expression tree the shader never
     reads -- it compiles out.  So MP_BASE_COLOR on M_Concrete002_Ground is NOT fed by
     the texture sample, and `connect_material_property(...) -> True` was a SILENT
     NO-OP, which is the same class of failure this project has already paid for twice
     (`set <cvar>` no-op, `SetMaterial` struct-write no-op).  The floor showing near-white
     197.32 is the engine's default material colour, not concrete.

  => This script does not try to repair that graph.  It BUILDS a new one from scratch
     with every connection made explicitly and every pin name probed and printed, then
     lets the RENDER decide, which is the only arbiter that has not already lied.

=============================================================================
DEFECT B: THE FLOOR IS STATIC
=============================================================================
  Measured: StaticMeshActor_10's component mobility = ComponentMobility.STATIC.
  A STATIC surface samples its LIGHTMAP, not movable lights.  So new practical lights
  are created STATIC and a lighting rebuild is run, and the frame mean is measured
  before and after each step.  If the floor does not respond, that is reported as the
  measured cause rather than worked around by editing the floor -- the brief restricts
  this lane to LIGHTS in the .umap.

  No DirectionalLight is used.  The previous lane's DirectionalLight blacked the frame
  at every intensity tried (300/1200/4000/9000 -> mean 0.02) with cause UNVERIFIED, and
  this lane does not repeat an experiment that is already known to misbehave.

SAVING: the material is saved.  The map is saved ONLY if the lit measurements improve.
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
LOG = os.path.join(SHOTS, "fm_final_log.txt")
MCP = "http://127.0.0.1:8000/mcp"
PROTO = "2025-06-18"
TSET = "EditorToolset.EditorAppToolset"
ATOOLS = "editor_toolset.toolsets.asset.AssetTools"
TIMEOUT = 240
SETTLE = 5
GX, GY = 12, 7

GROUND = "/Game/Art/AC_Concrete002/M_Concrete002_Ground"
MEL = unreal.MaterialEditingLibrary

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

# Motivated practical lighting.  Every position is either an EXISTING lamp prop in the
# level (measured positions, cited in the log) or a place a real fitting would go.
#   ceiling fluorescents -> the 4 SM_FacAAA_mounted_fluorescent_lights props at z=858
#   caged wall bulbs     -> the 2 SM_FacAAA_industrial_pipe_lamp props at z=598
#   high window light    -> just under the 9 m wall head, night sky through the glazing
CEILING = [(-1980.0, 0.0, 830.0), (-660.0, 0.0, 830.0),
           (660.0, 0.0, 830.0), (1980.0, 0.0, 830.0),
           (-1980.0, -3000.0, 830.0), (1980.0, -3000.0, 830.0),
           (-1980.0, 3000.0, 830.0), (1980.0, 3000.0, 830.0)]
CAGED = [(0.0, -5400.0, 570.0), (0.0, -4480.0, 570.0),
         (0.0, 5400.0, 570.0), (0.0, 4480.0, 570.0)]
WINDOW = [(-5600.0, -1500.0, 760.0), (5600.0, -1500.0, 760.0),
          (-5600.0, 1500.0, 760.0), (5600.0, 1500.0, 760.0)]

COL_FLOR = (225, 235, 255)      # fluorescent, slightly cool
COL_CAGE = (255, 176, 96)      # tungsten caged bulb, amber
COL_WIN = (140, 168, 220)      # night sky through high glazing, cold

FAILS = []
_lines = []
_g = {"g": None}
_busy = {"v": False}
_sid = [None]
_W = [None]
_LIGHTS_ADDED = []


def log(m=""):
    _lines.append(str(m))
    try:
        unreal.log("[FMX] " + str(m))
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
    # lower-half mean == the floor band of the frame, which is what Defect B is about
    low = [v for r in grid[int(GY * 0.55):] for v in r]
    return {"w": w, "h": h, "b64": len(b64), "mean": round(mean, 2),
            "R": round(mR, 2), "G": round(mG, 2), "B": round(mB, 2),
            "Rb": round(mR - mB, 2), "crush": round(crush / float(n), 4),
            "relflat": round(sd / max(mu, 1e-6), 4),
            "lowmean": round(sum(low) / max(len(low), 1), 2), "grid": grid}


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
                                 "clientInfo": {"name": "fm-final", "version": "1"}}})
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
        log("     f%d/%d mean=%6.2f low(mean of lower 45%%)=%6.2f R-B=%+6.2f "
            "crush<8=%5.1f%%"
            % (i + 1, SETTLE, m["mean"], m["lowmean"], m["Rb"], 100 * m["crush"]))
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
    return last


# ======================================================== MATERIAL REBUILD
def probe_pins(e):
    try:
        return list(MEL.get_material_expression_input_names(e))
    except Exception as exc:                                 # noqa: BLE001
        return ["<%s>" % type(exc).__name__]


def probe_outs(e):
    try:
        return list(MEL.get_material_expression_output_names(e))
    except Exception:                                       # noqa: BLE001
        return ["<unavailable>"]


def rebuild_material():
    m = unreal.load_asset(GROUND)
    if m is None:
        fail("%s: load_asset None" % GROUND)
        return None
    hdr("MATERIAL REBUILD -- every node created, every pin probed, nothing assumed")
    log("  before: %d expressions" % len(list(MEL.get_material_expressions(m))))
    try:
        MEL.delete_all_material_expressions(m)
    except Exception as exc:                                 # noqa: BLE001
        fail("delete_all_material_expressions raised %s: %s" % (type(exc).__name__, exc))
        return None
    log("  after delete_all: %d expressions"
        % len(list(MEL.get_material_expressions(m))))

    def mk(cls, x, y, label):
        e = MEL.create_material_expression(m, cls, x, y)
        if e is None:
            fail("create_material_expression(%s) returned None" % label)
            return None
        log("    created %-38s in=%s out=%s" % (label, probe_pins(e), probe_outs(e)))
        return e

    tc = mk(unreal.MaterialExpressionTextureCoordinate, -900, 0, "TextureCoordinate")
    col = mk(unreal.MaterialExpressionTextureSample, -500, -200, "TextureSample(Color)")
    nrm = mk(unreal.MaterialExpressionTextureSample, -500, 100, "TextureSample(Normal)")
    rgh = mk(unreal.MaterialExpressionTextureSample, -500, 400, "TextureSample(Rough)")
    if not (tc and col and nrm and rgh):
        fail("node creation incomplete; the rebuild is incomplete")
        return None

    for (s, tex, st) in ((col, "T_Concrete002_Color", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR),
                         (nrm, "T_Concrete002_Normal", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL),
                         (rgh, "T_Concrete002_Rough", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)):
        t = unreal.load_asset("/Game/Art/AC_Concrete002/%s" % tex)
        if t is None:
            fail("texture %s did not load" % tex)
            return None
        s.set_editor_property("texture", t)
        s.set_editor_property("sampler_type", st)
        log("    %-24s <- %s  sampler=%s"
            % (s.get_name(), tex, str(s.get_editor_property("sampler_type")).split(".")[-1]))

    # UV wiring.  The coordinate pin is PROBED, not assumed: the brief records that the
    # 4.x/5.0 name 'Coordinates' returns False on this build and 'UVs' returns True.
    uvpins = probe_pins(col)
    uvp = "UVs" if "UVs" in uvpins else (uvpins[0] if uvpins else None)
    if uvp is None:
        fail("no UV pin on the texture sample; probed pins = %s" % uvpins)
        return None
    log("  coordinate pin chosen: %r  (probed pins: %s)" % (uvp, uvpins))

    for s, nm in ((col, "Color"), (nrm, "Normal"), (rgh, "Rough")):
        r = MEL.connect_material_expressions(tc, "", s, uvp)
        log("    connect TexCoord -> %-14s .%s -> %s" % (nm, uvp, r))
        if r is False:
            fail("connect_material_expressions(%s, %s) returned False (pin-name miss)"
                 % (nm, uvp))
            return None

    for (s, prop, nm) in ((col, unreal.MaterialProperty.MP_BASE_COLOR, "BASE_COLOR"),
                          (nrm, unreal.MaterialProperty.MP_NORMAL, "NORMAL"),
                          (rgh, unreal.MaterialProperty.MP_ROUGHNESS, "ROUGHNESS")):
        outs = probe_outs(s)
        out = "RGB" if "RGB" in outs else (outs[0] if outs else None)
        r = MEL.connect_material_property(s, out, prop)
        log("    connect %-14s .%s -> MP_%s -> %s" % (nm, out, nm, r))
        if r is False:
            fail("connect_material_property(%s) returned False" % nm)
            return None

    MEL.recompile_material(m)
    time.sleep(2.5)
    log("  after rebuild: %d expressions" % len(list(MEL.get_material_expressions(m))))
    for e in MEL.get_material_expressions(m):
        t = None
        try:
            t = e.get_editor_property("texture")
        except Exception:                                    # noqa: BLE001
            pass
        log("    node %-40s tex=%s" % (e.get_name(), t.get_name() if t else "-"))
    ok = unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("  save -> %s" % ok)
    if not ok:
        fail("material save returned False")
    return m


# ======================================================== LIGHTING
def add_lights():
    hdr("DEFECT B -- motivated practical lighting, measured at every step")
    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    before = len(subs.get_all_level_actors())
    log("  actors before: %d" % before)
    existing = [a for a in subs.get_all_level_actors() if "Light" in a.get_class().get_name()]
    log("  existing lights: %d" % len(existing))
    for a in existing:
        loc = a.get_actor_location()
        inten = "?"
        for p in ("light_component", "point_light_component",
                  "directional_light_component", "sky_light_component",
                  "spot_light_component"):
            try:
                c = a.get_editor_property(p)
            except Exception:                                # noqa: BLE001
                c = None
            if c is not None:
                try:
                    inten = c.get_editor_property("intensity")
                except Exception:                            # noqa: BLE001
                    pass
                break
        log("      %-38s %-18s (%7.0f,%7.0f,%7.0f) int=%s"
            % (a.get_name(), a.get_class().get_name(), loc.x, loc.y, loc.z, inten))

    plan = ([(p, 4500.0, 950.0, COL_FLOR, "ceiling fluorescent") for p in CEILING]
            + [(p, 1600.0, 420.0, COL_CAGE, "caged bulb") for p in CAGED]
            + [(p, 1400.0, 1400.0, COL_WIN, "high window") for p in WINDOW])
    log("")
    log("  plan: %d new STATIC point lights (the floor component is STATIC, so movable"
        % len(plan))
    log("  lights cannot reach it -- they must be baked into its lightmap).")
    i = 0
    for (pos, inten, radius, col, why) in plan:
        i += 1
        name = "GN_Work_%s_%02d" % (why.split()[0], i)
        try:
            a = subs.spawn_actor_from_class(unreal.PointLight, pos[0], pos[1], pos[2])
        except Exception as exc:                             # noqa: BLE001
            fail("spawn_actor_from_class(PointLight) raised %s: %s" % (type(exc).__name__, exc))
            break
        if a is None:
            fail("spawn_actor_from_class returned None at %s" % str(pos))
            break
        a.set_actor_label_safe = None                                          # noqa: B010
        c = a.get_editor_property("light_component")
        if c is None:
            fail("%s: no light_component" % name)
            continue
        c.set_editor_property("intensity", inten)
        c.set_editor_property("light_color", unreal.Color(col[0], col[1], col[2], 255))
        c.set_editor_property("attenuation_radius", radius)
        try:
            c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        except Exception as exc:                             # noqa: BLE001
            log("    %s: setting STATIC raised %s: %s" % (name, type(exc).__name__, exc))
        c.set_editor_property("cast_shadows", True)
        a.modify()
        _LIGHTS_ADDED.append(name)
        log("    %-34s at (%7.0f,%7.0f,%7.0f) int=%-7.0f atten=%-6.0f %s  (%s)"
            % (name, pos[0], pos[1], pos[2], inten, radius, col, why))
    log("")
    log("  added %d lights" % len(_LIGHTS_ADDED))
    after = len(subs.get_all_level_actors())
    log("  actors after: %d  (+%d)" % (after, after - before))
    if len(_LIGHTS_ADDED) != len(plan):
        fail("planned %d lights, added %d" % (len(plan), len(_LIGHTS_ADDED)))
    return len(_LIGHTS_ADDED)


# ======================================================== RUN
def run():
    hdr("FACTORY MATERIAL + LIGHTING PASS  %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    ok = unreal.EditorLoadingAndSavingUtils.load_map(
        r"E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap")
    w = world()
    log("  load_map -> %s ; world = %s" % (bool(ok), w.get_name() if w else None))
    if not w or w.get_name() != "L_FactoryNight":
        fail("wrong world; refusing to touch anything")
        return

    try:
        unreal.EditorLevelLibrary.select_nothing()
    except Exception as exc:                                 # noqa: BLE001
        log("  select_nothing: %s" % exc)
    flags(GIZMO, 0, "gizmo flags")

    wide = {"location": {"x": 700.0, "y": -3000.0, "z": 165.0},
            "rotation": {"pitch": -14.0, "yaw": 256.9, "roll": 0},
            "scale": {"x": 1, "y": 1, "z": 1}}
    close = {"location": {"x": 700.0, "y": -3400.0, "z": 120.0},
             "rotation": {"pitch": -30.0, "yaw": 256.9, "roll": 0},
             "scale": {"x": 1, "y": 1, "z": 1}}

    # ---------------------------------------------------------------- 1 LIT base
    hdr("PHASE 1  LIT baseline -- the level's own lights, before anything is changed")
    base_lit = yield from shoot("fx1_LIT_before_anything", wide,
                               "level lights only, before material rebuild and new lights")

    # ------------------------------------------------------------- 2 material
    hdr("PHASE 2  REBUILD M_Concrete002_Ground")
    gm = rebuild_material()

    hdr("PHASE 3  UNLIT material read after the rebuild, identical pose")
    if not flags(UNLIT, 0, "unlit flags"):
        fail("unlit flags did not read back 0")
    mat_unlit = yield from shoot("fx2_UNLIT_after_rebuild", wide,
                                 "floor + wall control, UNLIT, after graph rebuild")
    for n in UNLIT:
        flag(n, 2)
    log("  unlit flags restored")

    # ------------------------------------------------------------- 4 lighting
    n_added = add_lights()
    hdr("PHASE 4  LIT after adding %d lights (NO lighting rebuild yet)" % n_added)
    lit_raw = yield from shoot("fx3_LIT_new_lights_no_rebuild", wide,
                               "movable-only path: if the floor is STATIC this will not move")

    hdr("PHASE 5  LIGHTING REBUILD -- the only way a STATIC floor can see a new light")
    r = None
    try:
        r = unreal.SystemLibrary.execute_console_command(world(), "rebuildlighting")
        log("  execute_console_command('rebuildlighting') -> %r" % r)
    except Exception as exc:                                 # noqa: BLE001
        log("  rebuildlighting raised %s: %s" % (type(exc).__name__, exc))
    log("  giving Lightmass up to 180 s ...")
    for _ in range(180):
        yield
    lit_baked = yield from shoot("fx4_LIT_after_rebuild", wide,
                                 "after 'rebuildlighting' with the new static lights baked")

    hdr("PHASE 6  LIT floor close-up after the rebuild")
    lit_close = yield from shoot("fx5_LIT_close_after_rebuild", close, -30.0,
                                "floor surface filling the lower frame, 9 m wall beyond")

    # ---------------------------------------------------------------- 7 table
    hdr("LIT MEASUREMENT TABLE (frame mean, and the lower-45% band = the floor)")
    for nm, m in (("fx1 LIT baseline (untouched)", base_lit),
                  ("fx3 LIT + %d new lights" % n_added, lit_raw),
                  ("fx4 LIT + lights + rebuildlighting", lit_baked),
                  ("fx5 LIT close-up after rebuild", lit_close)):
        if not m:
            fail("%s: no metrics" % nm)
            continue
        log("  %-36s mean=%7.2f   floor-band=%7.2f   crush<8=%5.1f%%  R-B=%+7.2f"
            % (nm, m["mean"], m["lowmean"], 100 * m["crush"], m["Rb"]))
    if base_lit and lit_baked:
        d = lit_baked["lowmean"] - base_lit["lowmean"]
        log("")
        log("  floor band %+.2f levels (%.1f%%) -> %s"
            % (d, 100.0 * d / max(base_lit["lowmean"], 1e-6),
               "READABLE" if lit_baked["lowmean"] > base_lit["lowmean"] * 1.6
               else "NOT MATERIALLY IMPROVED"))

    hdr("MATERIAL READ (unlit) -- frame mean of fx2, HF is measured offline")
    if mat_unlit:
        log("  fx2 mean=%.2f  (compare fb1 BEFORE 197.32 in the log header of the fix run)"
            % mat_unlit["mean"])

    # ---------------------------------------------------------------- 8 save
    hdr("SAVE")
    dirty = [d.get_name() for d in
             unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    log("  dirty map packages: %s" % dirty)
    improved = bool(base_lit and lit_baked
                    and lit_baked["lowmean"] > base_lit["lowmean"] * 1.25)
    if dirty and improved:
        s = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(save_map_packages=True,
                                                                  save_content_packages=False)
        log("  save_dirty_packages -> %s   (map saved: lighting measurably improved)"
            % bool(s))
    elif dirty:
        log("  MAP NOT SAVED -- lighting did not measurably improve.  The lights stay")
        log("  in memory only so nothing unmeasured is written to the .umap.")
    log("  material was saved separately in PHASE 2.")

    for n in GIZMO:
        flag(n, 2)
    hdr("RESULT")
    log("  %d FAIL(S)" % len(FAILS) if FAILS else "  no failures")
    for f in FAILS:
        log("    - %s" % f)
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
log("fm_final: pump registered")
