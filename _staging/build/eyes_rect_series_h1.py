# -*- coding: utf-8 -*-
r"""
eyes_rect_series_h1.py -- re-point the gate's eye rect at the eyes MEASURED by g2, and re-run
the E4 criteria there.  Fork A obligations only; it is not a second fork investigation.

WHAT g2 ESTABLISHED (its own dark pass, light at 0 cd, r=70 cm, aim at the head bone)
    az=270  eyes at centroids (726.7,335.2) and (805.3,339.8), peaks 251/247, areas 212/260 px
    az=285  eyes at (727.3,333.3) and (803.3,339.0)
    az=300  eyes at (732.3,332.6) and (801.9,340.1)
    separation 78.4 px at 6.0241 px/cm = 13.0 cm
    the projected HEAD bone is at (763,431) -- the eyes are ~95 px ABOVE it, at jaw height.

    So a rect placed at or near the head-bone projection lands ~95-120 px BELOW the eyes.  That is
    the instrument defect, stated in a frame measured here rather than inherited.

WHAT THIS SCRIPT DOES
    H1  Same spawn discipline as g2: census, and if the antagonist is absent from the editor world
        (it always is -- the GameMode spawns him) spawn a transient BP_Threat proxy, destroy it,
        never save the level, never write the asset.
    H2  Park the camera at az=270, r=70 cm, aimed at the measured EYE height (z=194, derived from
        the 95 px offset at 6.0241 px/cm above the head bone at z=178).
    H3  LOCATE the eyes in THIS frame from its own dark pass -- no hard-coded rectangle.  Then
        build three rects and measure all of them:
            EYE_SCR_L  60x60 on the screen-left eye
            EYE_SCR_R  60x60 on the screen-right eye
            BOTH       sized to hold the pair plus margin
            GATE_RECT  the gate's own (739,426) 60x60, unchanged, for the comparison
    H4  A 12-sample series on each rect at the best cadence the toolset can actually reach, with
        the cost attributed PER TERM so the 0.5 s requirement can be judged honestly.
    H5  c1/c2/c3/c4 against the gate's OWN thresholds.  0.15-0.45 is NOT widened.  A failing
        number is reported as a failing number.

THE SAMPLING DEFECT, attacked rather than restated
    The previous lane attributed the 2.363 s gap to a per-byte Python PNG unfilter loop, not to
    CaptureViewport (which it measured at 0.341-0.369 s).  This script therefore:
      * times CaptureViewport and the decode SEPARATELY, every sample;
      * decodes only the rows the rect needs (_rows(), stopping after the rect's last row), which
        is the whole win, since the unfilter loop is per-byte over the full 1526x862 frame;
      * uses numpy for the rect extraction when the editor's Python has it, and says which path it
        took rather than assuming.
    It does NOT pretend to reach 0.5 s.  If it does not, that is the finding.

RUN
    _staging\launch_eyes_rect_series_h1.ps1
"""

import sys

sys.dont_write_bytecode = True
sys.path.insert(0, r"E:\GNight\_staging\build")

import json                                                      # noqa: E402
import math                                                      # noqa: E402
import os                                                        # noqa: E402
import time                                                      # noqa: E402
import traceback                                                 # noqa: E402
import types                                                     # noqa: E402
import zlib                                                      # noqa: E402

import capture_eyes_gate_towerhome as H                          # noqa: E402
import eyes_flicker_gate_e4 as G                                 # noqa: E402

for _stream in ("stdout", "stderr"):
    try:
        getattr(sys, _stream).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

MODE = "REAL"
PROJECT = r"E:\GNight"
EVIDENCE_DIR = os.path.join(PROJECT, "Research", "evidence", "eyes_rect_series_h1")
RESULT_JSON = os.path.join(PROJECT, "_staging", "build", "eyes_rect_series_h1_result.json")
LEVEL_PACKAGE = "/Game/GrandpaNight/Maps/L_ParkNight"

HFOV_DEG = 60.0
AZ = 270.0                 # the azimuth g2 measured: -95.3 deg off his nose, his right
RADIUS_CM = 70.0
AIM_Z_CM = 194.0           # eye height derived from g2's 95 px offset at 6.0241 px/cm
SERIES_N = 12
TARGET_GAP_S = 0.5
EYE_PATCH = 60
GATE_RECT = (739, 426)     # the gate's own rect, carried over unchanged as a control
MAX_RECT_SIDE = 400

# The gate's thresholds.  Copied, not imported, so this file states plainly what it judged against.
C1_MIN, C1_MAX = 0.15, 0.45
C2_MAX = 0.08
C3_MIN_TURNS = 2
C4_MAX = 1.5

ROWS = []
SPAWNED_ACTOR = None
SPAWNED_LIGHT = None
RESULT = {"mode": None, "level": "L_ParkNight", "started_utc": None, "elapsed_s": None,
          "camera": {}, "locate": {}, "rects": {}, "series": {}, "criteria": {},
          "sampling": {}, "numpy": None, "warnings": [], "failures": [], "transcript": []}


def say(msg=""):
    line = H._scrub(msg)
    ROWS.append(line)
    try:
        print(line)
    except UnicodeEncodeError:
        print(line.encode("ascii", "replace").decode("ascii"))
    try:
        H.U.log(line)
    except Exception:
        pass


def warn(msg):
    RESULT["warnings"].append(msg)
    say("  WARN  " + msg)


def fail(msg):
    RESULT["failures"].append(msg)
    say("  FAIL  " + msg)


def note(msg):
    say("  NOTE  " + msg)


def banner(t):
    say("")
    say("=" * 78)
    say(t)
    say("=" * 78)


# ===========================================================================================
# PARTIAL PNG ROW DECODER -- the answer to the 0.5 s cadence, attempted rather than asserted.
# ===========================================================================================

try:
    import numpy as _np
    HAVE_NUMPY = True
except Exception:
    _np = None
    HAVE_NUMPY = False


def _chunk(blob, want):
    """Walk PNG chunks; return (width, height, bitdepth, colortype, idat_bytes)."""
    if blob[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    i, idat, w, h, bd, ct = 8, [], 0, 0, 0, 0
    while i + 8 <= len(blob):
        ln = int.from_bytes(blob[i:i + 4], "big")
        typ = blob[i + 4:i + 8]
        data = blob[i + 8:i + 8 + ln]
        if typ == want:
            # IHDR layout: width[0:4] height[4:8] bitdepth[8] colourtype[9] compression[10]
            # filter[11] interlace[12].  Reading height from data[1:5] yields a frame 390656 px
            # tall, which decodes the wrong rows entirely and silently reports a plausible-looking
            # patch mean where the eye peak is 251.
            w = int.from_bytes(data[0:4], "big")
            h = int.from_bytes(data[4:8], "big")
            bd = data[8]
            ct = data[9]
        elif typ == b"IDAT":
            idat.append(data)
        elif typ == b"IEND":
            break
        i += 12 + ln
    return w, h, bd, ct, b"".join(idat)


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def rows_luma(blob, y0, y1):
    """Luma for rows [y0, y1) ONLY.  Returns (list_of_rowlists, width, height).

    The full-frame decode the harness uses unfilters every byte of a 1526x862 image in pure Python
    on every sample.  A rect needs a few dozen rows, so this stops after y1 and never touches the
    rest.  The fallback path is byte-identical in arithmetic to the harness's own reader; it is
    only slower because it decodes the whole frame.
    """
    hdr = _chunk(blob, b"IHDR")
    if hdr is None:
        raise ValueError("not a PNG")
    w, h, bd, ct, idat = hdr
    if bd != 8:
        raise ValueError("bit depth %d unsupported" % bd)
    nch = {0: 1, 2: 3, 4: 2, 6: 4}.get(ct)
    if nch is None:
        raise ValueError("colour type %d unsupported" % ct)
    raw = zlib.decompress(idat)
    stride = w * nch
    prev = bytearray(stride)
    out = []
    y1 = min(y1, h)
    pos = 0
    for y in range(min(y1, h)):
        ft = raw[pos]
        pos += 1
        line = bytearray(raw[pos:pos + stride])
        pos += stride
        if ft == 1:
            for x in range(nch, stride):
                line[x] = (line[x] + line[x - nch]) & 255
        elif ft == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif ft == 3:
            for x in range(stride):
                a = line[x - nch] if x >= nch else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 255
        elif ft == 4:
            for x in range(stride):
                a = line[x - nch] if x >= nch else 0
                c = prev[x - nch] if x >= nch else 0
                line[x] = (line[x] + _paeth(a, prev[x], c)) & 255
        if y >= y0:
            if HAVE_NUMPY:
                # The gate's own rec601 (eyes_flicker_gate_e4.py:244-245) is
                # (r*299 + g*587 + b*114)/1000 -- note the 0.114 blue, which is NOT the textbook
                # Rec.601's 0.072.  Using the textbook weights here made this decoder read 4% lower
                # than the harness on the same pixels, so every number would be incomparable with
                # the thresholds it is being judged against.  Same formula, exactly.
                a = _np.frombuffer(bytes(line), dtype=_np.uint8).reshape(w, nch).astype(_np.float64)
                out.append((a[:, 0] * 299.0 + a[:, 1] * 587.0 + a[:, 2] * 114.0) / 1000.0
                           if nch >= 3 else a[:, 0])
            else:
                if nch >= 3:
                    out.append([(line[x * nch] * 299.0 + line[x * nch + 1] * 587.0
                                 + line[x * nch + 2] * 114.0) / 1000.0 for x in range(w)])
                else:
                    out.append([float(line[x * nch]) for x in range(w)])
        prev = line
        if pos >= len(raw) and y + 1 >= h:
            break
    return out, w, h


def patch_luma(blob, x0, y0, w, h):
    """Mean rec601 luma of a w x h rect at (x0,y0), 0-255.  Returns (value, timing dict)."""
    t0 = time.time()
    rows, fw, fh = rows_luma(blob, y0, y0 + h)
    t1 = time.time()
    if not rows or x0 + w > fw:
        return None, {"decode_s": round(t1 - t0, 4), "error": "rect outside frame"}
    acc = 0.0
    n = 0
    for r in rows:
        if HAVE_NUMPY:
            acc += float(r[x0:x0 + w].sum())
            n += w
        else:
            acc += sum(r[x0:x0 + w])
            n += w
    v = acc / n if n else None
    return v, {"decode_s": round(t1 - t0, 4), "path": "numpy" if HAVE_NUMPY else "python"}


def run(args, t0):
    banner("H1  EYE RECT SERIES -- re-point the gate's rect at the eyes g2 measured")
    H.need("unreal", H.require_editor())
    RESULT["engine"] = H.need("get_engine_version", H.probe(
        "get_engine_version", "SystemLibrary", "get_engine_version"))()
    RESULT["numpy"] = {"available": HAVE_NUMPY}
    say("  engine: %s   numpy in editor python: %s" % (RESULT["engine"], HAVE_NUMPY))
    try:
        H.MCP = H.McpClient()
    except Exception as exc:
        fail("could not construct the MCP client: %s: %s" % (type(exc).__name__, exc))
        return 1
    connected = False
    for attempt in range(1, H.MCP_REACH_ATTEMPTS + 1):
        try:
            t = H.MCP.connect_beg()
            sid = yield from H.wait_ticket(t)
            yield from H.wait_ticket(H.MCP.initialized_beg(sid))
            H.MCP.session_id = sid
            connected = True
            say("  MCP session %s (attempt %d)" % (sid[:12] + "...", attempt))
            break
        except Exception as exc:
            if attempt == H.MCP_REACH_ATTEMPTS:
                fail("MCP never answered: %s: %s" % (type(exc).__name__, H._scrub(str(exc))))
            yield from H.wait_seconds(H.MCP_REACH_GAP_S, " mcp-retry")
    if not connected:
        return 1
    try:
        os.makedirs(EVIDENCE_DIR, exist_ok=True)
    except OSError as exc:
        fail("cannot create %s: %s" % (EVIDENCE_DIR, exc))
        return 1

    if H.load_level(LEVEL_PACKAGE) is None:
        return 1
    yield from H.wait_seconds(1.5, " level-settle")

    # ---------------------------------------------------------------- H1  subject
    actor = None
    for a in H.level_actors():
        try:
            cls = a.get_class().get_name()
            lbl = str(a.get_name())
        except Exception:
            continue
        try:
            comps = list(a.get_components_by_class(H.U.SkeletalMeshComponent) or [])
        except Exception:
            comps = []
        if not comps:
            continue
        m = None
        try:
            m = comps[0].get_editor_property("skeletal_mesh")
        except Exception:
            m = None
        try:
            mp = m.get_path_name() if m is not None else ""
        except Exception:
            mp = ""
        if "GN_Grandpa" in mp or ("Threat" in lbl and mp):
            actor = (a, comps[0], cls, lbl)
            break
    if actor is None:
        warn("no antagonist in the editor world -- the GameMode spawns him, so an editor viewport "
             "has none.  SPAWNING a transient BP_Threat proxy; destroyed before this run returns; "
             "the level is never saved and BP_Threat.uasset is only read.")
        try:
            bp = H.U.load_asset("/Game/GN_Character/BP_Threat")
            gcls = bp.generated_class()
            v = H.U.Vector()
            v.x, v.y, v.z = -2500.0, 1500.0, 116.0
            r_ = H.U.Rotator()
            r_.pitch, r_.yaw, r_.roll = 0.0, 45.0, 0.0
            a = H.U.EditorLevelLibrary.spawn_actor_from_class(gcls, v, r_)
            if a is None:
                fail("proxy spawn returned None")
                return 1
            SPAWNED_ACTOR = a
            comps = list(a.get_components_by_class(H.U.SkeletalMeshComponent) or [])
            actor = (a, comps[0], a.get_class().get_name(), str(a.get_name()))
            RESULT["spawned_proxy"] = True
            say("  spawned proxy %s" % actor[3])
        except Exception as exc:
            fail("proxy spawn raised %s: %s" % (type(exc).__name__, exc))
            return 1
    else:
        RESULT["spawned_proxy"] = False
    act, comp, cls, lbl = actor
    loc = act.get_actor_location()
    yaw = float(act.get_actor_rotation().yaw)
    head = comp.get_bone_transform("head").translation
    centre = (head.x, head.y)
    say("  subject %s (%s) at (%.1f, %.1f, %.1f) yaw %.1f  head bone z=%.1f"
        % (lbl, cls, loc.x, loc.y, loc.z, yaw, head.z))

    # No light at all: every bright pixel must be the material's own emission, which is what the
    # claim is about.  The level's own lighting contributes and is reported, not subtracted.
    lit = lit_comp = None
    try:
        v = H.U.Vector()
        v.x, v.y, v.z = centre[0] + 170.0, centre[1], head.z + 45.0
        r_ = H.U.Rotator()
        r_.pitch, r_.yaw, r_.roll = -20.0, yaw + 180.0, 0.0
        lit = H.U.EditorLevelLibrary.spawn_actor_from_class(H.U.PointLight, v, r_)
        if lit is not None:
            SPAWNED_LIGHT = lit
            for cn in ("PointLightComponent", "LightComponentBase", "LightComponent"):
                c = getattr(H.U, cn, None)
                if c is None:
                    continue
                try:
                    got = list(lit.get_components_by_class(c) or [])
                except Exception:
                    got = []
                if got:
                    lit_comp = got[0]
                    break
            if lit_comp is not None:
                lit_comp.set_editor_property("intensity", 0.0)
                say("  added light intensity readback: %s cd (this pass is a DARK pass)"
                    % lit_comp.get_editor_property("intensity"))
            try:
                H.console_cmd(H.editor_world(), "ShowFlag.LightVisualization 0")
            except Exception:
                pass
    except Exception as exc:
        warn("light setup raised %s: %s" % (type(exc).__name__, exc))

    # ---------------------------------------------------------------- H2/H3  locate
    a = math.radians(yaw + AZ)
    cam = (centre[0] + RADIUS_CM * math.cos(a), centre[1] + RADIUS_CM * math.sin(a), AIM_Z_CM)
    aim = (centre[0], centre[1], AIM_Z_CM)
    say("")
    say("  camera az=%.0f r=%.0fcm aim z=%.0f -> (%.1f, %.1f, %.1f)"
        % (AZ, RADIUS_CM, AIM_Z_CM, cam[0], cam[1], cam[2]))
    xf = G.xf_at(cam, aim, HFOV_DEG)
    _g, _d, e = yield from H.set_camera(xf)
    if e:
        fail("camera read-back: %s" % e)
        return 1
    blob, series, err = yield from H.capture_settled(xf)
    if blob is None:
        fail("locate capture failed: %s" % err)
        return 1
    with open(os.path.join(EVIDENCE_DIR, "h1_locate_dark.png"), "wb") as fh:
        fh.write(blob)
    field = G.luma_field(blob)[2]
    fh_, fw_ = len(field), len(field[0])
    ppc = px_per_cm(RADIUS_CM, fh_, HFOV_DEG, fw_)
    # search window: generous, centred on frame centre (the camera is aimed at eye height)
    bx = max(0, fw_ // 2 - 300)
    by = max(0, fh_ // 2 - 300)
    an = analyse(field, bx, by, 600)
    # THE EYES ARE THE BRIGHTEST COMPACT THINGS IN A DARK FRAME.  Two earlier revisions of this
    # selector got this wrong in ways that produced plausible nonsense:
    #   * sorted candidates by AREA, so a 333 px editor axis line at peak 173 outranked the eyes
    #     at peak 251 and the rects landed on the red axis line;
    #   * accepted any aspect, so the light-influence lines (bboxes 186x34 and 159x7, aspect 5.5
    #     and 22.7) qualified as "blobs".
    # The eyes measured by g2 are 34x28 (aspect 1.21) and 27x12 (aspect 2.25) at peak 247-251.
    # So: sort by PEAK, require peak >= 100, and require a compact, roughly face-shaped bbox.
    MIN_EYE_PEAK = 100.0
    MAX_EYE_ASPECT = 3.0
    MIN_EYE_SIDE = 5

    def compact(c):
        bw, bh = c["bbox_px"][2], c["bbox_px"][3]
        if min(bw, bh) < MIN_EYE_SIDE:
            return False
        ar = float(bw) / float(bh)
        return (1.0 / MAX_EYE_ASPECT) <= ar <= MAX_EYE_ASPECT

    cands = [c for c in (an.get("components") or [])
             if c["peak_255"] >= MIN_EYE_PEAK and 20 <= c["area_px"] <= MAX_RECT_SIDE
             and compact(c)]
    cands.sort(key=lambda c: -c["peak_255"])
    blobs = cands
    say("")
    say("  frame %dx%d  %.4f px/cm  frame p50=%.2f  threshold=%.2f"
        % (fw_, fh_, ppc, an.get("p50_255", -1), an.get("threshold", -1)))
    say("  ALL components in the box, brightest first (the first ones may be editor overlays):")
    for c in (an.get("components") or [])[:8]:
        bw, bh = c["bbox_px"][2], c["bbox_px"][3]
        say("    peak %7.2f  area %5d  bbox %3dx%-3d aspect %5.2f  centroid %s%s"
            % (c["peak_255"], c["area_px"], bw, bh, float(bw) / float(bh),
               str(c["centroid_px"]), "" if compact(c) else "   <- rejected: not compact"))
    say("")
    say("  candidates: peak>=%.0f, 20<=area<=%d, aspect within 1/%.1f..%.1f  ->  %d"
        % (MIN_EYE_PEAK, MAX_RECT_SIDE, MAX_EYE_ASPECT, MAX_EYE_ASPECT, len(blobs)))
    for c in blobs[:6]:
        say("    peak %7.2f @ %-12s centroid %-12s area %4d bbox %s"
            % (c["peak_255"], str(c["peak_px"]), str(c["centroid_px"]), c["area_px"],
               str(c["bbox_px"])))
    RESULT["locate"] = {"frame": [fw_, fh_], "px_per_cm": ppc, "analysis": an,
                        "qualifying": blobs[:8]}
    if len(blobs) < 2:
        fail("fewer than two qualifying blobs in the aimed frame; cannot place rects by "
             "measurement.  The fork-A branch needs the eyes visible and they are not here.")
        return 1
    e1, e2 = blobs[0], blobs[1]
    if e1["centroid_px"][0] < e2["centroid_px"][0]:
        left, right = e1, e2
    else:
        left, right = e2, e1
    sep_px = abs(left["centroid_px"][0] - right["centroid_px"][0])
    say("  screen-left  eye centroid (%.1f, %.1f)" % tuple(left["centroid_px"]))
    say("  screen-right eye centroid (%.1f, %.1f)" % tuple(right["centroid_px"]))
    say("  horizontal separation %.1f px = %.2f cm" % (sep_px, sep_px / max(1e-6, ppc)))
    both_w = int(round(abs(right["bbox_px"][0] + right["bbox_px"][2]
                           - left["bbox_px"][0]))) + 16
    both_h = int(max(left["bbox_px"][3], right["bbox_px"][3])) + 16
    both_w = max(16, min(MAX_RECT_SIDE, both_w))
    both_h = max(16, min(MAX_RECT_SIDE, both_h))
    mid_x = int(round(0.5 * (left["bbox_px"][0] + right["bbox_px"][0] + right["bbox_px"][2])))
    mid_y = int(round(0.5 * (left["bbox_px"][1] + right["bbox_px"][1])))
    # Every rect is a 4-tuple (x, y, w, h).  An earlier revision mixed 3-tuples and 4-tuples and
    # died on rect[3] with an IndexError after the locate had already succeeded.
    rects = {
        "EYE_SCR_L": (int(round(left["centroid_px"][0])) - EYE_PATCH // 2,
                      int(round(left["centroid_px"][1])) - EYE_PATCH // 2, EYE_PATCH, EYE_PATCH),
        "EYE_SCR_R": (int(round(right["centroid_px"][0])) - EYE_PATCH // 2,
                      int(round(right["centroid_px"][1])) - EYE_PATCH // 2, EYE_PATCH, EYE_PATCH),
        "BOTH": (mid_x - both_w // 2, mid_y - both_h // 2, both_w, both_h),
        "GATE_RECT": (GATE_RECT[0], GATE_RECT[1], EYE_PATCH, EYE_PATCH),
    }
    RESULT["rects"] = {k: list(v) for k, v in rects.items()}
    say("")
    for k in ("EYE_SCR_L", "EYE_SCR_R", "BOTH", "GATE_RECT"):
        r = rects[k]
        say("  %-9s x=%4d y=%4d  %dx%d" % (k, r[0], r[1], r[2], r[3]))
    say("  the gate's own rect (739,426) is carried here UNCHANGED as the control")

    # ---------------------------------------------------------------- H4  series
    def series_for(label, rect):
        banner("H4  SERIES %s  rect=(%d,%d) %dx%d" % (label, rect[0], rect[1], rect[2], rect[3]))
        vals, caps, decs = [], [], []
        prev_t = None
        for i in range(SERIES_N):
            tc = time.time()
            raw = yield from H.wait_ticket(H.MCP.call_tool_beg(H.TOOLSET_APP, "CaptureViewport", {
                "captureTransform": xf, "annotations": dict(H.ANNOTATIONS), "bShowUI": False}))
            t_cap = time.time() - tc
            b2, why = H._image_bytes(H._parse_return(raw))
            if b2 is None:
                fail("%s sample %d: %s" % (label, i + 1, why))
                break
            v, tim = patch_luma(b2, rect[0], rect[1], rect[2], rect[3])
            if v is None:
                fail("%s sample %d: %s" % (label, i + 1, tim.get("error")))
                break
            now = time.time()
            gap = None if prev_t is None else (tc - prev_t)
            vals.append(v)
            caps.append(round(t_cap, 4))
            decs.append(tim["decode_s"])
            say("    %2d  luma=%8.4f  capture=%6.3fs  decode=%6.3fs  gap=%s"
                % (i + 1, v, t_cap, tim["decode_s"],
                   ("%6.3fs" % gap) if gap is not None else "  --  "))
            prev_t = now
            if i < SERIES_N - 1:
                # keep the REQUESTED cadence; the achieved gap is what gets reported
                already = time.time() - tc
                if already < TARGET_GAP_S:
                    yield from H.wait_seconds(TARGET_GAP_S - already, " series-gap")
        return vals, caps, decs

    out = {}
    for label in ("EYE_SCR_L", "EYE_SCR_R", "BOTH", "GATE_RECT"):
        vals, caps, decs = yield from series_for(label, rects[label])
        out[label] = {"values_255": vals, "capture_s": caps, "decode_s": decs}
        if len(vals) < 3:
            fail("%s produced only %d sample(s); no criterion can be evaluated on it"
                 % (label, len(vals)))
            continue
        # criteria
        n = float(H.NEAR_BLACK_MEAN)
        lo, hi = min(vals), max(vals)
        mean = sum(vals) / len(vals)
        c1 = (hi - lo) / mean if mean > 0 else float("inf")
        deltas = [abs(vals[k + 1] - vals[k]) for k in range(len(vals) - 1)]
        c2 = max(deltas) if deltas else 0.0
        turns = sum(1 for k in range(1, len(deltas))
                    if (deltas[k] - deltas[k - 1]) * (vals[k + 1] - vals[k]) < 0)
        c4 = (hi / lo) if lo > 0 else float("inf")
        say("")
        say("  %-9s lum%dx%d  min=%.4f max=%.4f mean=%.4f" % (label, rects[label][2],
                                                               rects[label][3], lo, hi, mean))
        say("    c1 (max-min)/mean = %.5f   band %.2f-%.2f   -> %s"
            % (c1, C1_MIN, C1_MAX, "PASS" if C1_MIN <= c1 <= C1_MAX else "FAIL"))
        say("    c2 max|delta|       = %.5f   <= %.2f        -> %s"
            % (c2, C2_MAX, "PASS" if c2 <= C2_MAX else "FAIL"))
        say("    c3 turning points   = %d        >= %d         -> %s"
            % (turns, C3_MIN_TURNS, "PASS" if turns >= C3_MIN_TURNS else "FAIL"))
        say("    c4 max/min          = %.5f   <= %.2f        -> %s"
            % (c4, C4_MAX, "PASS" if c4 <= C4_MAX else "FAIL"))
        out[label].update({"min": lo, "max": hi, "mean": mean, "c1": c1, "c2": c2,
                           "c3_turns": turns, "c4": c4,
                           "c1_verdict": "PASS" if C1_MIN <= c1 <= C1_MAX else "FAIL",
                           "c2_verdict": "PASS" if c2 <= C2_MAX else "FAIL",
                           "c3_verdict": "PASS" if turns >= C3_MIN_TURNS else "FAIL",
                           "c4_verdict": "PASS" if c4 <= C4_MAX else "FAIL"})
        with open(os.path.join(EVIDENCE_DIR, "h1_series_%s.png" % label), "wb") as f:
            f.write(blob)
    RESULT["series"] = out

    # ---------------------------------------------------------------- sampling summary
    allc = [v for r in out.values() for v in (r.get("capture_s") or [])]
    alld = [v for r in out.values() for v in (r.get("decode_s") or [])]
    if allc:
        mc, md = sum(allc) / len(allc), sum(alld) / len(alld)
        RESULT["sampling"] = {"capture_mean_s": round(mc, 4), "decode_mean_s": round(md, 4),
                              "combined_mean_s": round(mc + md, 4),
                              "target_gap_s": TARGET_GAP_S,
                              "reaches_target": (mc + md) <= TARGET_GAP_S,
                              "decode_path": "numpy" if HAVE_NUMPY else "python",
                              "note": "capture and decode are timed separately on every sample; "
                                      "the 60x60 rects decode only the rows they need"}
        banner("SAMPLING")
        say("  CaptureViewport mean %.4f s   decode mean %.4f s   combined %.4f s   target %.2f s"
            % (mc, md, mc + md, TARGET_GAP_S))
        say("  reaches the 0.5 s cadence: %s" % ((mc + md) <= TARGET_GAP_S))
        say("  decode path: %s" % ("numpy" if HAVE_NUMPY else "pure python"))
    return 0


def analyse(field, x0, y0, size):
    """Connected components over a box, thresholded at p99 (floor 6/255).  Local to this file."""
    fh = len(field)
    fw = len(field[0]) if fh else 0
    x1, y1 = min(x0 + size, fw), min(y0 + size, fh)
    vals = []
    for y in range(y0, y1):
        vals.extend(field[y][x0:x1])
    sv = sorted(vals)
    n = len(sv)

    def pct(p):
        return sv[min(n - 1, max(0, int(round(p * (n - 1)))))]
    thr = max(pct(0.99), 6.0)
    seen = [[False] * (x1 - x0) for _ in range(y1 - y0)]
    comps = []
    for yy in range(y1 - y0):
        for xx in range(x1 - x0):
            if seen[yy][xx] or field[y0 + yy][x0 + xx] < thr:
                continue
            stack = [(xx, yy)]
            seen[yy][xx] = True
            area, sx, sy, peak, ppx, ppy = 0, 0.0, 0.0, -1.0, 0, 0
            bx0 = bx1 = xx
            by0 = by1 = yy
            while stack:
                cx, cy = stack.pop()
                v = field[y0 + cy][x0 + cx]
                area += 1
                sx += cx
                sy += cy
                if v > peak:
                    peak, ppx, ppy = v, cx, cy
                bx0 = min(bx0, cx)
                bx1 = max(bx1, cx)
                by0 = min(by0, cy)
                by1 = max(by1, cy)
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < (x1 - x0) and 0 <= ny < (y1 - y0) \
                            and not seen[ny][nx] and field[y0 + ny][x0 + nx] >= thr:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            comps.append({"area_px": area, "peak_255": round(peak, 3), "peak_px": [ppx + x0, ppy + y0],
                          "centroid_px": [round(sx / area + x0, 1), round(sy / area + y0, 1)],
                          "bbox_px": [bx0 + x0, by0 + y0, bx1 - bx0 + 1, by1 - by0 + 1]})
    comps.sort(key=lambda c: -c["area_px"])
    return {"box": [x0, y0, size], "p50_255": round(pct(0.50), 3), "threshold": round(thr, 3),
            "component_count": len(comps), "components": comps[:10]}


def px_per_cm(depth_cm, h, hfov_deg=HFOV_DEG, w=None):
    ww = w or 1526
    vh = h
    th = math.tan(math.radians(hfov_deg) * 0.5)
    return (vh * 0.5) / (depth_cm * th * (float(ww) / float(vh)))


def dump():
    RESULT["elapsed_s"] = round(time.time() - (RESULT.get("_t0") or time.time()), 2)
    RESULT["transcript"] = ROWS
    RESULT["mcp_contracts_applied"] = H.MCP_CONTRACTS
    try:
        with open(RESULT_JSON, "w", encoding="utf-8") as fh:
            json.dump(RESULT, fh, indent=2, default=str)
    except OSError as exc:
        warn("could not write %s: %s" % (RESULT_JSON, exc))
    say("")
    say("RESULT JSON -> %s" % RESULT_JSON)
    if RESULT["failures"]:
        say("")
        say("*** %d FAILURE(S) recorded, not swallowed. ***" % len(RESULT["failures"]))


def main(argv):
    H.say = say
    H.warn = warn
    H.note = note
    H.fail = fail
    H.banner = banner
    RESULT["mode"] = MODE
    RESULT["started_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    RESULT["_t0"] = time.time()
    return run(None, RESULT["_t0"])


if __name__ == "__main__":
    try:
        _ret = main(sys.argv[1:])
        if isinstance(_ret, types.GeneratorType):
            def _wrapped():
                try:
                    code = yield from _ret
                except Exception as exc:
                    tb = traceback.format_exc()
                    RESULT["failures"].append("UNCAUGHT %s: %s" % (type(exc).__name__, exc))
                    RESULT["traceback"] = tb
                    say("  FAIL  UNCAUGHT %s: %s" % (type(exc).__name__, exc))
                    for ln in tb.strip().splitlines():
                        say("        " + ln)
                    code = 1
                try:
                    if SPAWNED_ACTOR is not None:
                        SPAWNED_ACTOR.destroy_actor()
                        say("  cleanup: destroyed the spawned BP_Threat proxy")
                    if SPAWNED_LIGHT is not None:
                        nm = SPAWNED_LIGHT.get_name()
                        SPAWNED_LIGHT.destroy_actor()
                        say("  cleanup: destroyed the temporary PointLight (%s) and ONLY that one"
                            % nm)
                except Exception as exc:
                    warn("cleanup raised %s: %s" % (type(exc).__name__, exc))
                dump()
                return code
            H.drive(_wrapped(), "eyes_rect_series_h1")
        else:
            dump()
            sys.exit(_ret)
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        dump()
        sys.exit(2)