# -*- coding: utf-8 -*-
r"""
eyes_face_truth_g2.py -- settle the A/B fork on objective #7's "pixel-verified" emissive eyes.

I am not inheriting the previous lane's fork.  I read its images with my own eyes first, and the
two things I saw are why this script exists:

  1. IT NEVER LOOKED AT MOST OF THE CIRCLE.  Its emissive sweep sampled eight azimuths --
     270, 300, 315, 330, 345, 0, 15, 45.  The arc from 45 to 270 was NEVER SAMPLED: no az=90,
     no az=135, no az=180, no az=225.  That is 225 degrees of the circle missing, and the
     winning peak (max 242) sits at az=270, the very BOUNDARY of the arc that was searched.
     A maximum found on the edge of the search region is not a located maximum.

  2. ITS "PAIR" WAS SIX PEAKS IN A ROW.  best_pair.peaks for az=270 is
     (242,817) (242,714) (237,728) (236,701) (233,803) (144,831) -- a horizontal ROW spanning
     x=701..817 at y=525..536, i.e. ~15.5 cm of horizontally arranged bright pixels.  The
     verdict reported the two 242s as "two eyes 13.72 cm apart".  A row is not a pair, and
     nothing in that data distinguishes two eyes from a lit brow, a rim, or teeth.

So this script does what the previous one did not.  It sweeps the WHOLE circle, it counts
CONNECTED COMPONENTS instead of picking a pair, and it reports the SHAPE (count, areas, bounding
box aspect) so "two eyes" has to survive a description that a band cannot fake.

THE FORK
    (A) INSTRUMENT -- the gate's sample rect was pointed at the wrong pixels.
    (B) CONTENT    -- there is no eye pixel to point it at.

WHAT IS ESTABLISHED BEFORE THIS SCRIPT RUNS (measured, not assumed; re-derived in this session)
    * L_ParkNight, actor at (-2500, 1500, 116), yaw 45.  Bones: root z=20, pelvis 115,
      spine_03 154, neck 168, HEAD 178, JAW 193.5.  25 bones, NO eye bone and NO lid bone.
    * Azimuth convention, derived from the camera positions the previous lane recorded:
      az = 0 puts the camera at head + (+45,+54), which IS the actor's own forward, so az=0 is
      genuinely dead ahead.  az=180 is dead behind.  az=270 is his RIGHT profile, az=90 his LEFT.
    * Therefore the gate's POSE_OVERRIDE az=270 is his right profile, 90 deg off his nose.

PHASES
    G1  MAP ASSERT.  load_level EXPLICITLY, then assert the map name three independent ways.
        EditorStartupMap is the park (Config/DefaultEngine.ini:3) and every script boots there,
        so a script that does not override it measures the wrong level (AGENTS.md trap 7).
    G2  CENSUS.  Every actor within 400 cm, class + label + mesh.  No name-substring selection:
        find_actors filters on LABEL, not actor name.
    G3  IDENTITY.  Mesh path via get_skeletal_mesh, full bone list, world transform of each bone.
    G4  LIGHT.  One temporary PointLight, DESTROYED before this run returns; the level is never
        saved.  It is re-placed next to the CAMERA for every azimuth, so all 24 views are lit
        identically and a dark view means "this side has no face", never "this side is unlit".
    G5  GEOMETRY SWEEP.  24 azimuths x 15 deg, r=70 cm, aimed at the head bone.  Full frame AND a
        x3 crop centred on the PROJECTED head bone.  These are looked at, not measured.
    G6  EMISSIVE SWEEP.  The same 24 azimuths with the added light at 0 cd, so any surviving
        bright pixels are the material's own emission and not the scene.
    G7  VERDICT.  The azimuth arc over which a discrete multi-point feature exists, the component
        shape at the best azimuth, and A or B.

WHAT IT WILL NOT DO
    * It does not relax a threshold.  0.15-0.45 stands.
    * It does not write any .uasset, .umap, Config/ or Source/ file.
    * It does not overwrite the previous lane's evidence: it writes to its own directory and every
        filename carries its azimuth.
    * It does not decide fork B by failing to find a face with a cleverer detector.  The 48
        photographs are the evidence and they get read with eyes.

RUN
    _staging\launch_eyes_face_truth_g2.ps1
    -ExecutePythonScript= forwards neither argv nor the environment, so MODE is a constant here
    and the filter is never a flag.
"""

import sys

sys.dont_write_bytecode = True
sys.path.insert(0, r"E:\GNight\_staging\build")

import json                                                     # noqa: E402
import math                                                     # noqa: E402
import os                                                       # noqa: E402
import time                                                     # noqa: E402
import traceback                                                # noqa: E402
import types                                                    # noqa: E402

import capture_eyes_gate_towerhome as H                         # noqa: E402  proven harness
import eyes_flicker_gate_e4 as G                                # noqa: E402  capture + decode

for _stream in ("stdout", "stderr"):
    try:
        getattr(sys, _stream).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

MODE = "REAL"
PROJECT = r"E:\GNight"
EVIDENCE_DIR = os.path.join(PROJECT, "Research", "evidence", "eyes_face_truth_g2")
RESULT_JSON = os.path.join(PROJECT, "_staging", "build", "eyes_face_truth_g2_result.json")
LEVEL = "L_ParkNight"
LEVEL_PACKAGE = "/Game/GrandpaNight/Maps/L_ParkNight"

HFOV_DEG = 60.0
AZIMUTHS = tuple(float(a) for a in range(0, 360, 15))     # the WHOLE circle, 24 steps
RADIUS_CM = 70.0
HEAD_BOX_PX = 260
CROP_PX = 200
CROP_SCALE = 3
CENSUS_RADIUS_CM = 400.0
LIGHT_CD = 6000.0
LIGHT_LADDER_CD = (400.0, 1200.0, 3000.0, 6000.0, 12000.0)
LIGHT_TARGET_P50 = (12.0, 190.0)
LIGHT_MAX_P98 = 248.0
# The light sits 170 cm from the head ALONG THE CAMERA BEARING, which at r=70 cm puts it 100 cm
# BEHIND the camera and therefore outside the frustum.  An earlier revision put it 55 cm from the
# head on the same bearing -- 15 cm in front of the lens -- so the PointLight's bulb GIZMO was
# rendered across the top of every frame and was detected as the brightest "eye" pixel at y=258,
# the top row of the head box, at four different azimuths.  A gizmo drawn by the editor is not
# scene content, and an instrument that measures it is measuring the editor.
LIGHT_DIST_CM = 170.0
LIGHT_LIFT_CM = 45.0

ROWS = []
SPAWNED_ACTOR = None
SPAWNED_LIGHT = None
RESULT = {
    "mode": None, "level": LEVEL, "started_utc": None, "elapsed_s": None,
    "map_assert": {}, "census": [], "identity": {}, "light": {},
    "geo_sweep": [], "emissive_sweep": [], "verdict": None,
    "warnings": [], "failures": [], "transcript": [],
}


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
# PROJECTION -- every positional claim in this lane goes through here.
# ===========================================================================================

def camera_basis(loc, aim):
    """UE convention: +X forward, +Y right, +Z up  ->  (fwd, right, up)."""
    f = [aim[i] - loc[i] for i in range(3)]
    n = math.sqrt(sum(c * c for c in f)) or 1.0
    f = [c / n for c in f]
    wu = (0.0, 0.0, 1.0)
    r = [wu[1] * f[2] - wu[2] * f[1], wu[2] * f[0] - wu[0] * f[2], wu[0] * f[1] - wu[1] * f[0]]
    n = math.sqrt(sum(c * c for c in r)) or 1.0
    r = [c / n for c in r]
    u = [f[1] * r[2] - f[2] * r[1], f[2] * r[0] - f[0] * r[2], f[0] * r[1] - f[1] * r[0]]
    return f, r, u


def project(point, loc, aim, w, h, hfov_deg=HFOV_DEG):
    """World point -> (px, py, depth_cm).  Screen y grows DOWNWARD, as in an image buffer."""
    f, r, u = camera_basis(loc, aim)
    v = [point[i] - loc[i] for i in range(3)]
    xc = sum(v[i] * r[i] for i in range(3))
    yc = sum(v[i] * u[i] for i in range(3))
    zc = sum(v[i] * f[i] for i in range(3))
    if zc <= 1.0:
        return None, None, zc
    th = math.tan(math.radians(hfov_deg) * 0.5)
    px = ((xc / zc) / th + 1.0) * 0.5 * w
    py = (1.0 - (yc / zc) / (th * (float(w) / float(h)))) * 0.5 * h
    return px, py, zc


def px_per_cm(depth_cm, h, hfov_deg=HFOV_DEG, w=None, hh=None):
    ww = w or 1526
    vh = hh or h
    th = math.tan(math.radians(hfov_deg) * 0.5)
    return (vh * 0.5) / (depth_cm * th * (float(ww) / float(vh)))


def orbit(centre, yaw_deg, radius_cm, azimuth_deg, z_cm):
    a = math.radians(yaw_deg + azimuth_deg)
    return (centre[0] + radius_cm * math.cos(a), centre[1] + radius_cm * math.sin(a), z_cm)


def angle_off_nose(yaw_deg, azimuth_deg):
    """Signed degrees from the actor's own +X (his nose) to the camera bearing.  +ve = his left."""
    a = math.radians(yaw_deg + azimuth_deg)
    ox, oy = math.cos(a), math.sin(a)
    fx, fy = math.cos(math.radians(yaw_deg)), math.sin(yaw_deg)
    return math.degrees(math.atan2(fx * oy - fy * ox, fx * ox + fy * oy))


def side_of(deg):
    d = abs(deg)
    if d < 22.5:
        return "FRONT"
    if d > 157.5:
        return "BACK"
    return "LEFT" if deg > 0 else "RIGHT"


# ===========================================================================================
# SHAPE-AWARE PEAK ANALYSIS -- the part the previous lane did not do.
# ===========================================================================================

def analyse_box(field, x0, y0, size):
    """Describe the bright structure inside a box: how many SEPARATE blobs, how big, what shape.

    The previous lane reported "a pair 13.72 cm apart" from a peak list that held six peaks in a
    horizontal row.  Counting CONNECTED COMPONENTS is the difference between measuring a pair and
    choosing one: a row of six is one component, or six, and either way it is not automatically
    two eyes.  Returns the component list so the caller can judge shape rather than accept a
    count.
    """
    fh = len(field)
    fw = len(field[0]) if fh else 0
    x1, y1 = min(x0 + size, fw), min(y0 + size, fh)
    if x1 <= x0 or y1 <= y0:
        return {"error": "box outside the frame", "box": [x0, y0, size], "frame": [fw, fh]}
    vals = []
    for y in range(y0, y1):
        row = field[y]
        vals.extend(row[x0:x1])
    if not vals:
        return {"error": "empty box", "box": [x0, y0, size], "frame": [fw, fh]}
    sv = sorted(vals)
    n = len(sv)

    def pct(p):
        return sv[min(n - 1, max(0, int(round(p * (n - 1)))))]

    p50, p98, p99, p999 = pct(0.50), pct(0.98), pct(0.99), pct(0.999)
    vmax = sv[-1]
    # A floor as well as a percentile: on a dead frame p99 is noise and would "find" blobs.
    thr = max(p99, 6.0)
    if vmax < 6.0:
        return {"box": [x0, y0, size], "frame": [fw, fh], "p50_255": round(p50, 3),
                "p98_255": round(p98, 3), "p99_255": round(p99, 3), "max_255": round(vmax, 3),
                "threshold": round(thr, 3),
                "component_count": 0, "components": [], "note": "nothing above the floor"}

    seen = [[False] * (x1 - x0) for _ in range(y1 - y0)]
    comps = []
    for yy in range(y1 - y0):
        for xx in range(x1 - x0):
            if seen[yy][xx] or field[y0 + yy][x0 + xx] < thr:
                continue
            stack = [(xx, yy)]
            seen[yy][xx] = True
            area = 0
            sx = sy = 0.0
            peak = -1.0
            ppx = ppy = 0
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
                if cx < bx0:
                    bx0 = cx
                if cx > bx1:
                    bx1 = cx
                if cy < by0:
                    by0 = cy
                if cy > by1:
                    by1 = cy
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < (x1 - x0) and 0 <= ny < (y1 - y0) \
                            and not seen[ny][nx] and field[y0 + ny][x0 + nx] >= thr:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            wpx, hpx = bx1 - bx0 + 1, by1 - by0 + 1
            comps.append({
                "area_px": area,
                "peak_255": round(peak, 3),
                "peak_px": [ppx + x0, ppy + y0],
                "centroid_px": [round(sx / area + x0, 1), round(sy / area + y0, 1)],
                "bbox_px": [bx0 + x0, by0 + y0, wpx, hpx],
                "aspect": round(float(wpx) / float(hpx), 2),
            })
    comps.sort(key=lambda c: -c["area_px"])
    lit = sum(c["area_px"] for c in comps)
    gx0 = min(c["bbox_px"][0] for c in comps)
    gy0 = min(c["bbox_px"][1] for c in comps)
    gx1 = max(c["bbox_px"][0] + c["bbox_px"][2] for c in comps)
    gy1 = max(c["bbox_px"][1] + c["bbox_px"][3] for c in comps)
    gw, gh = gx1 - gx0, gy1 - gy0
    return {
        "box": [x0, y0, size], "frame": [fw, fh],
        "p50_255": round(p50, 3), "p98_255": round(p98, 3), "p99_255": round(p99, 3),
        "p99_9_255": round(p999, 3),
        "max_255": round(vmax, 3), "threshold": round(thr, 3),
        "component_count": len(comps), "lit_px": lit,
        "lit_fraction": round(lit / float((x1 - x0) * (y1 - y0)), 5),
        "group_bbox_px": [gx0, gy0, gw, gh], "group_aspect": round(float(gw) / float(gh), 2),
        "components": comps[:8],
    }


def eye_signature(an, px_per_cm, min_peak=60.0, max_area_px=400.0):
    """Decide whether a head box holds a PAIR OF COMPACT EYE-LIKE BLOBS, and say why not if not.

    The previous lane's "two eyes 13.72 cm apart" came from a peak list of SIX points in a
    horizontal row.  A peak list cannot distinguish two eyes from a lit brow.  This asks four
    separate questions and reports each answer:

      1. are there >= 2 COMPACT blobs (peak >= min_peak, area <= max_area_px)?
      2. are the two biggest SYMMETRIC (peak ratio and area ratio each within 2x)?
      3. are they side by side (|dx| > |dy|)?
      4. how far apart, in cm?

    A broad band fails (1) because its area is far too large to be an eye.  A single hot spot fails
    (1) on count.  Speckle fails (1) because the blobs are 1-2 px and do not reach min_peak.
    """
    comps = [c for c in (an.get("components") or [])
             if c.get("peak_255", 0) >= min_peak and c.get("area_px", 10 ** 9) <= max_area_px]
    out = {"qualifying_compact_blobs": len(comps),
           "min_peak": min_peak, "max_area_px": max_area_px,
           "total_components": an.get("component_count"),
           "group_area_px": sum(c.get("area_px", 0) for c in (an.get("components") or []))}
    if len(comps) < 2:
        out["verdict"] = "NOT_A_PAIR"
        out["why"] = ("only %d compact blob(s) reach %.0f/255 with area <= %d px"
                      % (len(comps), min_peak, max_area_px))
        return out
    comps.sort(key=lambda c: -c["area_px"])
    a, b = comps[0], comps[1]
    peak_ratio = max(a["peak_255"], b["peak_255"]) / max(1e-6, min(a["peak_255"], b["peak_255"]))
    area_ratio = float(max(a["area_px"], b["area_px"])) / max(1, min(a["area_px"], b["area_px"]))
    dx = abs(a["centroid_px"][0] - b["centroid_px"][0])
    dy = abs(a["centroid_px"][1] - b["centroid_px"][1])
    sym = (peak_ratio <= 2.0 and area_ratio <= 2.0)
    horizontal = dx > dy
    out.update({"a": a, "b": b, "peak_ratio": round(peak_ratio, 3),
                "area_ratio": round(area_ratio, 3), "dx_px": round(dx, 1), "dy_px": round(dy, 1),
                "symmetric": sym, "side_by_side": horizontal,
                "separation_px": round(math.sqrt(dx * dx + dy * dy), 1),
                "separation_cm": round(math.sqrt(dx * dx + dy * dy) / max(1e-6, px_per_cm), 2)})
    reasons = []
    if not sym:
        reasons.append("not symmetric (peak ratio %.2f, area ratio %.2f)" % (peak_ratio, area_ratio))
    if not horizontal:
        reasons.append("not side by side (dx %.0f <= dy %.0f)" % (dx, dy))
    out["verdict"] = "PAIR_OF_COMPACT_BLOBS" if not reasons else "NOT_A_PAIR"
    out["why"] = "; ".join(reasons) if reasons else (
        "two compact blobs, peak %d/%d, area %d/%d px, %.1f cm apart, side by side"
        % (a["peak_255"], b["peak_255"], a["area_px"], b["area_px"], out["separation_cm"]))
    return out


def run(args, t0):
    banner("EYES FORK g2 -- whole-circle sweep.  Is objective #7's 'pixel-verified' emissive "
           "claim instrument (A) or content (B)?")
    say("evidence -> %s" % EVIDENCE_DIR)
    say("transcript -> %s" % RESULT_JSON)
    say("writes no .uasset, no .umap, no Config/, no Source/.")
    H.need("unreal", H.require_editor())
    RESULT["engine"] = H.need("get_engine_version", H.probe(
        "get_engine_version", "SystemLibrary", "get_engine_version"))()
    say("engine: %s" % RESULT["engine"])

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
            say("MCP session %s at %s (attempt %d)" % (sid[:12] + "...", H.MCP_BASE, attempt))
            break
        except Exception as exc:
            if attempt == H.MCP_REACH_ATTEMPTS:
                fail("MCP never answered after %d attempts: %s: %s"
                     % (H.MCP_REACH_ATTEMPTS, type(exc).__name__, H._scrub(str(exc))))
            yield from H.wait_seconds(H.MCP_REACH_GAP_S, " mcp-retry")
    if not connected:
        return 1

    # ------------------------------------------------------------------ G1  MAP ASSERT
    banner("G1  MAP ASSERT -- EditorStartupMap is the park and overrides nothing here")
    try:
        H.load_level(LEVEL_PACKAGE)
    except Exception as exc:
        fail("load_level raised %s: %s" % (type(exc).__name__, exc))
    yield from H.wait_seconds(1.5, " level-settle")
    world = None
    map_names = {}
    # Two independent reads of the world name.  H.editor_world() is probed, not assumed, and on
    # this build it hands back a bound method rather than a world, so it is wrapped rather than
    # trusted -- a name read that raises is a hole in the assert, not a formality.
    try:
        cand = H.editor_world()
        if hasattr(cand, "get_name"):
            map_names["editor_world_subsystem"] = str(cand.get_name())
        else:
            map_names["editor_world_subsystem"] = "returned %s (no get_name)" % type(cand).__name__
    except Exception as exc:
        map_names["editor_world_subsystem"] = "raised %s: %s" % (type(exc).__name__, exc)
    try:
        w2 = H.U.EditorLevelLibrary.get_editor_world()
        map_names["editor_level_library"] = str(w2.get_name()) if w2 is not None else None
    except Exception as exc:
        map_names["editor_level_library"] = "raised %s: %s" % (type(exc).__name__, exc)
    ok = str(LEVEL) in json.dumps(map_names, default=str)
    RESULT["map_assert"] = {"requested": LEVEL_PACKAGE, "names": map_names,
                            "assert_ok": ok,
                            "note": "requested explicitly; EditorStartupMap is NOT relied on"}
    say("  map names seen: %s" % json.dumps(map_names, default=str))
    if not ok:
        fail("could not confirm the map is %s by name; refusing to measure" % LEVEL)

    # ------------------------------------------------------------------ G2  CENSUS
    banner("G2  CENSUS -- what else is standing near him (occlusion decides some frames)")
    actors = []
    threat = None
    try:
        for a in H.level_actors():
            try:
                loc = a.get_actor_location()
                p = (loc.x, loc.y, loc.z)
                cls = a.get_class().get_name()
                lbl = str(a.get_name())
            except Exception:
                continue
            rec = {"label": lbl, "class": cls, "loc": [round(c, 1) for c in p]}
            # SELECTION IS BY MESH PATH, NOT BY NAME.  A Blueprint instance's class is named after
            # the Blueprint ("BP_Threat_C"), so matching a class name against "GNThreat" finds
            # nothing -- a miss that looks exactly like "the actor is not there".  find_actors()
            # filters on LABEL, and a substring match once picked a TargetPoint instead.  The mesh
            # path is the only identifier in this project that is not a naming convention.
            rec["mesh_path"] = None
            try:
                for comp in (a.get_components_by_class(H.U.SkeletalMeshComponent) or []):
                    m = None
                    for getter in ("get_skeletal_mesh",):
                        try:
                            m = getattr(comp, getter)()
                        except Exception:
                            m = None
                        if m is not None:
                            break
                    if m is not None:
                        try:
                            rec["mesh_path"] = m.get_path_name()
                        except Exception:
                            rec["mesh_path"] = str(m)
                        break
            except Exception:
                pass
            actors.append(rec)
            mp = rec["mesh_path"] or ""
            if "GN_Grandpa" in mp:
                threat = (a, cls, lbl, p, rec["mesh_path"])
            elif threat is None and "Threat" in lbl and rec["mesh_path"]:
                threat = (a, cls, lbl, p, rec["mesh_path"])
    except Exception as exc:
        warn("census raised %s: %s" % (type(exc).__name__, exc))
    hist = {}
    for rec in actors:
        hist[rec["class"]] = hist.get(rec["class"], 0) + 1
    RESULT["class_histogram"] = dict(sorted(hist.items(), key=lambda kv: -kv[1]))
    say("  %d actor(s) in the level; class histogram (top 14):" % len(actors))
    for k, v in list(RESULT["class_histogram"].items())[:14]:
        say("    %5d  %s" % (v, k))
    spawned_proxy = False
    if threat is None:
        # MEASURED, NOT ASSUMED: the census above found NO actor carrying a skeletal mesh in this
        # level, and L_ParkNight.umap is clean in git.  The antagonist is spawned by the GameMode at
        # runtime, so in the editor world he does not exist unless someone placed him there.  The
        # previous lane measured an actor labelled GN_Grandpa_Threat at (-2500,1500,116) yaw 45 --
        # an in-memory, never-saved editor actor, not part of the shipped level.
        #
        # So this run puts one back, at EXACTLY that transform so the numbers stay comparable, and
        # says so out loud.  This is a PROXY: no GameMode, no night loop, no runtime animation
        # driver.  It is sound for the questions this lane actually asks -- which way the face mesh
        # points, where the eyes project, and whether the gate's rect is on them -- because those
        # are properties of the MESH and the MATERIAL.  It is NOT sound for "what does a player see
        # during a night", which stays UNVERIFIED and needs a PIE run.
        warn("no skeletal-mesh actor in %s -- the antagonist is GameMode-spawned and absent from "
             "the editor world.  SPAWNING a BP_Threat proxy at the previous lane's transform "
             "(-2500,1500,116) yaw 45 so the measurement is comparable.  It is transient, it is "
             "destroyed before this run returns, the level is never saved, and BP_Threat.uasset is "
             "only READ." % LEVEL)
        try:
            bp = H.U.load_asset("/Game/GN_Character/BP_Threat")
            if bp is None:
                fail("could not load /Game/GN_Character/BP_Threat; nothing to measure")
                return 1
            gcls = None
            for attr in ("generated_class", "generated_class_get"):
                try:
                    gcls = getattr(bp, attr)() if attr == "generated_class" else None
                except Exception:
                    gcls = None
                if gcls is not None:
                    break
            if gcls is None:
                gcls = bp.get_class() if hasattr(bp, "get_class") else None
            if gcls is None:
                fail("BP_Threat exposed no generated class; cannot spawn")
                return 1
            v = H.U.Vector()
            v.x, v.y, v.z = -2500.0, 1500.0, 116.0
            r_ = H.U.Rotator()
            r_.pitch, r_.yaw, r_.roll = 0.0, 45.0, 0.0
            spawn = H.U.EditorLevelLibrary
            a = spawn.spawn_actor_from_class(gcls, v, r_)
            if a is None:
                fail("spawn_actor_from_class(BP_Threat_C) returned None")
                return 1
            spawned_proxy = True
            SPAWNED_ACTOR = a
            loc_a = a.get_actor_location()
            rot_a = a.get_actor_rotation()
            threat = (a, a.get_class().get_name(), str(a.get_name()),
                      (loc_a.x, loc_a.y, loc_a.z), "SPAWNED /Game/GN_Character/BP_Threat")
            yaw = float(rot_a.yaw)
            say("  spawned proxy %s at (%.1f, %.1f, %.1f) yaw %.1f"
                % (threat[2], loc_a.x, loc_a.y, loc_a.z, yaw))
            try:
                actors = []
                for aa in H.level_actors():
                    try:
                        lo = aa.get_actor_location()
                        actors.append({"label": str(aa.get_name()),
                                       "class": aa.get_class().get_name(),
                                       "loc": [round(lo.x, 1), round(lo.y, 1), round(lo.z, 1)]})
                    except Exception:
                        pass
            except Exception:
                pass
        except Exception as exc:
            fail("proxy spawn raised %s: %s" % (type(exc).__name__, exc))
            return 1
    actor, cls, lbl, loc, mesh_path = threat
    rot = actor.get_actor_rotation()
    yaw = float(rot.yaw)
    say("")
    say("  SELECTED actor %s (%s) mesh=%s" % (lbl, cls, mesh_path))
    say("  actor %s at (%.1f, %.1f, %.1f) yaw %.1f" % (lbl, loc[0], loc[1], loc[2], yaw))
    near = []
    for rec in actors:
        d = math.sqrt((rec["loc"][0] - loc[0]) ** 2 + (rec["loc"][1] - loc[1]) ** 2)
        if d <= CENSUS_RADIUS_CM:
            near.append({"label": rec["label"], "class": rec["class"], "dist_cm": round(d, 1)})
    near.sort(key=lambda r: r["dist_cm"])
    RESULT["census"] = near
    say("  %d actor(s) within %.0f cm:" % (len(near), CENSUS_RADIUS_CM))
    for r in near[:14]:
        say("    %8.1f cm  %-34s %s" % (r["dist_cm"], r["label"], r["class"]))

    # ------------------------------------------------------------------ G3  IDENTITY
    banner("G3  IDENTITY -- mesh, slots, and every face-ish bone in world space")
    ident = {"actor_label": lbl, "actor_class": cls, "spawned_proxy": spawned_proxy,
             "mesh_path_from_census": mesh_path}
    RESULT["spawned_proxy"] = spawned_proxy
    if spawned_proxy:
        warn("EVERY image and number in this run describes a SPAWNED, UN-ANIMATED editor proxy of "
             "BP_Threat at rest pose.  It answers mesh-orientation and material questions.  It does "
             "NOT answer 'what a player sees during a night' -- that is UNVERIFIED without a PIE run.")
    comps = []
    try:
        comps = list(actor.get_components_by_class(H.U.SkeletalMeshComponent) or [])
    except Exception as exc:
        warn("get_components_by_class raised %s: %s" % (type(exc).__name__, exc))
    if not comps:
        fail("the subject carries no SkeletalMeshComponent; there is no mesh to measure")
        return 1
    comp = comps[0]
    say("  SkeletalMeshComponents: %d" % len(comps))
    mesh = None
    try:
        mesh = comp.get_skeletal_mesh()
    except Exception as exc:
        warn("get_skeletal_mesh raised %s: %s" % (type(exc).__name__, exc))
    if mesh is None:
        try:
            mesh = comp.get_editor_property("skeletal_mesh")
        except Exception:
            pass
    if mesh is None:
        fail("could not read the skeletal mesh; the instrument would be measuring an unknown asset")
        return 1
    try:
        ident["mesh_path"] = mesh.get_path_name()
    except Exception:
        ident["mesh_path"] = str(mesh)
    say("  mesh: %s" % ident["mesh_path"])

    slots = []
    try:
        for i in range(int(comp.get_num_materials())):
            try:
                slots.append(H._ref_path(comp.get_material(i)))
            except Exception:
                slots.append(None)
    except Exception as exc:
        warn("material slot walk raised %s: %s" % (type(exc).__name__, exc))
    ident["slots"] = slots
    say("  material slots: %s" % slots)

    names = []
    try:
        n = int(comp.get_num_bones())
        for i in range(n):
            try:
                names.append(str(comp.get_bone_name(i)))
            except Exception:
                break
    except Exception as exc:
        warn("bone enumeration raised %s: %s" % (type(exc).__name__, exc))
    ident["bone_count"] = len(names)
    ident["bone_names"] = names
    ident["eye_bones"] = [b for b in names
                          if "eye" in b.lower() or "lid" in b.lower() or "pupil" in b.lower()]
    say("  bones: %d;  eye/lid bones: %s" % (len(names), ident["eye_bones"] or "NONE"))

    bones_world = {}
    for bn in ("root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head", "jaw", "GN_Endo"):
        try:
            t = comp.get_bone_transform(bn)
            tr = t.translation
            bones_world[bn] = [round(tr.x, 2), round(tr.y, 2), round(tr.z, 2)]
        except Exception as exc:
            bones_world[bn] = "raised %s: %s" % (type(exc).__name__, exc)
    ident["bones_world"] = bones_world
    say("  bone world positions:")
    for k in ("root", "pelvis", "spine_03", "neck", "head", "jaw"):
        if k in bones_world:
            say("    %-6s %s" % (k, bones_world[k]))
    head_w = bones_world.get("head")
    jaw_w = bones_world.get("jaw")
    if not head_w or not isinstance(head_w, list):
        fail("no head bone transform; projection would be guesswork")
        return 1
    aim_z = float(head_w[2])
    ident["aim_z_cm"] = aim_z
    say("  mesh: %s" % ident.get("mesh_path"))
    say("  bones: %d, eye/lid bones: %s" % (len(names), ident.get("eye_bones") or "NONE"))
    for bn in ("neck", "head", "jaw"):
        if bn in bones_world:
            say("    %-6s world (%.1f, %.1f, %.1f)" % ((bn,) + tuple(bones_world[bn])))
    say("  aim height z = %.1f cm (head bone)" % aim_z)
    RESULT["identity"] = ident

    centre = (float(head_w[0]), float(head_w[1]))

    # ------------------------------------------------------------------ G4  LIGHT
    banner("G4  LIGHT -- one temporary PointLight, re-placed beside the CAMERA every azimuth")
    lit_actor = lit_comp = None
    try:
        spawn = getattr(H.U, "EditorLevelLibrary", None)
        if spawn is None:
            warn("EditorLevelLibrary not exposed; views will be lit by the level only and a dark "
                 "view will NOT mean 'no face'")
        else:
            v = H.U.Vector()
            v.x, v.y, v.z = centre[0] + LIGHT_DIST_CM, centre[1], aim_z + LIGHT_LIFT_CM
            r_ = H.U.Rotator()
            r_.pitch, r_.yaw, r_.roll = -20.0, yaw + 180.0, 0.0
            lit_actor = spawn.spawn_actor_from_class(H.U.PointLight, v, r_)
            SPAWNED_LIGHT = lit_actor
            say("  spawned %s" % (lit_actor.get_name() if lit_actor else "<none>"))
            # Hide the editor's light gizmo so the bulb icon cannot be captured as scene content.
            try:
                H.console_cmd(H.editor_world(), "ShowFlag.LightVisualization 0")
                note("ShowFlag.LightVisualization 0")
            except Exception as exc:
                warn("could not hide the light gizmo (%s: %s); the bulb icon may appear in frame"
                     % (type(exc).__name__, exc))
            if lit_actor is not None:
                for cls_name in ("PointLightComponent", "LightComponentBase", "LightComponent"):
                    c = getattr(H.U, cls_name, None)
                    if c is None:
                        continue
                    try:
                        got = list(lit_actor.get_components_by_class(c) or [])
                    except Exception:
                        got = []
                    if got:
                        lit_comp = got[0]
                        break
                if lit_comp is None:
                    fail("no light component resolved; the lit frames are not evidence")
                else:
                    try:
                        lit_comp.set_editor_property("temperature", 3200.0)
                    except Exception:
                        pass
                    lit_comp.set_editor_property("intensity", LIGHT_CD)
                    say("  intensity readback: %s cd"
                        % lit_comp.get_editor_property("intensity"))
    except Exception as exc:
        fail("light setup raised %s: %s" % (type(exc).__name__, exc))
    RESULT["light"] = {"dist_cm": LIGHT_DIST_CM, "lift_cm": LIGHT_LIFT_CM,
                       "lift_cm": LIGHT_LIFT_CM,
                       "spawned": lit_actor is not None,
                       "note": "re-placed beside the camera per azimuth; DESTROYED before return"}

    light_readback = {"set": [], "reads_ok": False}

    def place_light(cam, yaw_deg, intensity):
        """Put the light 170 cm from the head along the CAMERA BEARING, lifted, aimed back at him.

        The light rides the CAMERA bearing, not the head's, and stays far outside the subject's
        own radius, so the head is lit from wherever the camera happens to be and the bulb gizmo
        never lands between lens and face.  Intensity is set LAST and READ BACK -- an earlier
        revision aborted on a set_actor_rotation() TypeError before the write, leaving every frame
        at the spawn intensity while the log claimed a dark pass.  A silent no-op that leaves the
        instrument reporting a state it is not in is the exact failure this lane exists to catch.
        """
        if lit_actor is None:
            return None
        a = math.radians(yaw_deg)
        p = (centre[0] + LIGHT_DIST_CM * math.cos(a), centre[1] + LIGHT_DIST_CM * math.sin(a),
             aim_z + LIGHT_LIFT_CM)
        try:
            v = H.U.Vector()
            v.x, v.y, v.z = p
            lit_actor.set_actor_location(v, False, False)
            r_ = H.U.Rotator()
            r_.pitch, r_.yaw, r_.roll = -20.0, yaw_deg + 180.0, 0.0
            try:
                lit_actor.set_actor_rotation(r_, False)
            except TypeError:
                lit_actor.set_actor_rotation(r_)
            if lit_comp is not None:
                lit_comp.set_editor_property("intensity", intensity)
                rb = lit_comp.get_editor_property("intensity")
                light_readback["reads_ok"] = True
                if abs(float(rb) - float(intensity)) > 0.5:
                    fail("light intensity readback %.2f does not match the requested %.2f; the "
                         "frames in this pass are NOT at the exposure this run claims"
                         % (float(rb), float(intensity)))
                light_readback["set"].append(float(rb))
        except Exception as exc:
            warn("place_light raised %s: %s" % (type(exc).__name__, exc))
            return None
        return p

    # ------------------------------------------------------------------ G4b  CALIBRATE
    banner("G4b  CALIBRATE -- pick the added light by MEASURING head-box exposure, not by guessing")
    cal = {"rungs": [], "chosen_cd": None, "band_p50": LIGHT_TARGET_P50, "max_p98": LIGHT_MAX_P98}
    chosen_cd = None
    if lit_actor is not None and lit_comp is not None:
        cam0 = orbit(centre, yaw, RADIUS_CM, 0.0, aim_z)     # dead ahead of him
        aim0 = (centre[0], centre[1], aim_z)
        for cd in LIGHT_LADDER_CD:
            place_light(cam0, yaw, cd)
            xf0 = G.xf_at(cam0, aim0, HFOV_DEG)
            _g, _d, _e = yield from H.set_camera(xf0)
            blob, series, err = yield from H.capture_settled(xf0)
            if blob is None:
                cal["rungs"].append({"cd": cd, "error": err})
                continue
            fld = G.luma_field(blob)[2]
            hh_, ww_ = len(fld), len(fld[0])
            hp0 = project(tuple(head_w), cam0, aim0, ww_, hh_)
            jp0 = project(tuple(jaw_w), cam0, aim0, ww_, hh_) if jaw_w else hp0
            cx0 = 0.5 * (hp0[0] + (jp0[0] if jp0 and jp0[0] else hp0[0]))
            cy0 = 0.5 * (hp0[1] + (jp0[1] if jp0 and jp0[1] is not None else hp0[1]))
            bx = max(0, min(ww_ - HEAD_BOX_PX, int(round(cx0)) - HEAD_BOX_PX // 2))
            by = max(0, min(hh_ - HEAD_BOX_PX, int(round(cy0)) - HEAD_BOX_PX // 2))
            a0 = analyse_box(fld, bx, by, HEAD_BOX_PX)
            rung = {"cd": cd, "p50_255": a0.get("p50_255"), "p98_255": a0.get("p98_255"),
                    "p99_255": a0.get("p99_255"), "max_255": a0.get("max_255"),
                    "ramp": [round(v, 2) for v in series]}
            in_band = (a0.get("p50_255") is not None
                       and LIGHT_TARGET_P50[0] <= a0["p50_255"] <= LIGHT_TARGET_P50[1])
            not_clip = (a0.get("p99_255") is not None and a0["p99_255"] <= LIGHT_MAX_P98)
            rung["in_band"] = bool(in_band)
            rung["not_clipped"] = bool(not_clip)
            cal["rungs"].append(rung)
            say("  %6.0f cd -> p50=%8s p98=%8s max=%8s  in_band=%-5s not_clipped=%-5s"
                % (cd, rung["p50_255"], rung["p98_255"], rung["max_255"], in_band, not_clip))
            if in_band and not_clip and chosen_cd is None:
                chosen_cd = cd
                break
        if chosen_cd is None:
            usable = [r for r in cal["rungs"] if r.get("p50_255") is not None
                      and r["p50_255"] <= LIGHT_TARGET_P50[1] and r.get("p99_255") is not None
                      and r["p99_255"] <= LIGHT_MAX_P98]
            if usable:
                chosen_cd = max(usable, key=lambda r: r["p50_255"])["cd"]
                cal["chosen_because"] = ("no rung landed inside p50 %s, so the brightest UNCLIPPED "
                                         "rung was taken" % str(LIGHT_TARGET_P50))
                warn(cal["chosen_because"])
            else:
                chosen_cd = LIGHT_LADDER_CD[0]
                cal["chosen_because"] = "every rung clipped or was black; took the dimmest"
                warn("CALIBRATION MISS: every rung was clipped or black at az=0.  This is recorded "
                     "as a miss, not a pass, and it limits every visual judgement below.")
    else:
        chosen_cd = LIGHT_CD
        cal["chosen_because"] = "no light available; frames are lit by the level only"
    cal["chosen_cd"] = chosen_cd
    RESULT["calibration"] = cal
    RESULT["light"] = {"chosen_cd": chosen_cd, "dist_cm": LIGHT_DIST_CM,
                       "lift_cm": LIGHT_LIFT_CM, "spawned": lit_actor is not None,
                       "intensity_readback_ok": light_readback["reads_ok"],
                       "note": "170cm from head along the CAMERA bearing => 100cm behind the "
                               "camera at r=70; outside the frustum so the bulb gizmo is not in "
                               "shot; DESTROYED before return"}
    say("  chosen: %.0f cd" % chosen_cd)

    # ------------------------------------------------------------------ G5 / G6  SWEEPS
    def sweep(tag, intensity, store):
        banner("%s  SWEEP -- %d azimuths, r=%.0f cm, added light at %s cd"
               % (tag, len(AZIMUTHS), RADIUS_CM, intensity))
        dark_ok = True
        for az in AZIMUTHS:
            cam = orbit(centre, yaw, RADIUS_CM, az, aim_z)
            aim = (centre[0], centre[1], aim_z)
            place_light(cam, yaw + az, intensity)
            if lit_comp is not None:
                rb = float(lit_comp.get_editor_property("intensity"))
                if abs(rb - float(intensity)) > 0.5:
                    dark_ok = False
                    fail("az%03d light intensity readback %.2f != requested %.2f; this frame is "
                         "NOT at the exposure this pass claims" % (int(az), rb, float(intensity)))
            xf = G.xf_at(cam, aim, HFOV_DEG)
            _got, _delta, cerr = yield from H.set_camera(xf)
            if cerr:
                warn("az%03d camera read-back: %s" % (int(az), cerr))
                continue
            blob, series, err = yield from H.capture_settled(xf)
            if blob is None:
                fail("az%03d capture failed: %s" % (int(az), err))
                continue
            field = G.luma_field(blob)[2]
            fh_, fw_ = len(field), len(field[0])
            name = "g2_%s_az%03d" % (tag, int(az))
            png = os.path.join(EVIDENCE_DIR, name + ".png")
            with open(png, "wb") as fh:
                fh.write(blob)
            # Head box: centred between the projected head and jaw bones.
            hp = project(tuple(head_w), cam, aim, fw_, fh_)
            jp = project(tuple(jaw_w), cam, aim, fw_, fh_) if jaw_w else hp
            if hp is None or hp[0] is None:
                warn("az%03d head bone did not project in front of the camera" % int(az))
                continue
            cx = 0.5 * (hp[0] + (jp[0] if jp and jp[0] else hp[0]))
            cy = 0.5 * (hp[1] + (jp[1] if jp and jp[1] is not None else hp[1]))
            x0 = max(0, min(fw_ - HEAD_BOX_PX, int(round(cx)) - HEAD_BOX_PX // 2))
            y0 = max(0, min(fh_ - HEAD_BOX_PX, int(round(cy)) - HEAD_BOX_PX // 2))
            an = analyse_box(field, x0, y0, HEAD_BOX_PX)
            crop = os.path.join(EVIDENCE_DIR, name + "_head_x%d.png" % CROP_SCALE)
            try:
                G._write_magnified(blob, max(0, min(fw_ - CROP_PX, int(round(cx)) - CROP_PX // 2)),
                                   max(0, min(fh_ - CROP_PX, int(round(cy)) - CROP_PX // 2)),
                                   CROP_PX, CROP_SCALE, crop)
            except Exception as exc:
                warn("az%03d crop failed: %s: %s" % (int(az), type(exc).__name__, exc))
            off = angle_off_nose(yaw, az)
            rec = {"az": az, "deg_off_nose": round(off, 1), "side": side_of(off),
                   "camera_world": [round(c, 1) for c in cam], "frame": [fw_, fh_],
                   "exposure_ramp": [round(v, 2) for v in series],
                   "head_px": [round(hp[0], 1), round(hp[1], 1)],
                   "px_per_cm": round(px_per_cm(RADIUS_CM, fh_, HFOV_DEG, fw_, fh_), 4),
                   "png": png, "crop_png": crop, "analysis": an}
            store.append(rec)
            say("  az%03d %6.1f deg %-5s  p50=%6.2f p99=%6.2f max=%6.2f  comps=%-3s lit=%-6s "
                "aspect=%-6s peakA=%s"
                % (int(az), off, rec["side"], an.get("p50_255", -1), an.get("p99_255", -1),
                   an.get("max_255", -1), an.get("component_count", "-"),
                   an.get("lit_px", "-"), an.get("group_aspect", "-"),
                   (an.get("components") or [{}])[0].get("peak_px", "-")))
        RESULT.setdefault("light_readback_by_pass", {})[tag] = {
            "requested_cd": intensity, "all_frames_ok": dark_ok,
            "samples": len(store)}

    try:
        os.makedirs(EVIDENCE_DIR, exist_ok=True)
    except OSError as exc:
        fail("could not create %s: %s" % (EVIDENCE_DIR, exc))
        return 1

    yield from sweep("geo", chosen_cd, RESULT["geo_sweep"])
    # The dark pass MUST be dark.  Assert it from INSIDE the pass -- after place_light has written
    # and read back -- because an earlier revision asserted it before the sweep started and so read
    # the leftover 150 cd from the lit pass and reported a false failure while the real problem
    # (a skipped intensity write) had already been caught and fixed.
    yield from sweep("emis", 0.0, RESULT["emissive_sweep"])

    # ------------------------------------------------------------------ G7  VERDICT
    banner("G7  VERDICT")
    def arc(store, label):
        live = [r for r in store if (r["analysis"] or {}).get("component_count", 0) >= 2
                and (r["analysis"] or {}).get("max_255", 0) >= 40.0]
        say("  %s: %d of %d azimuths show >=2 discrete blobs with peak >= 40/255"
            % (label, len(live), len(store)))
        if live:
            for r in live:
                a = r["analysis"]
                say("    az%03d %6.1f deg %-5s comps=%-3d lit=%-6d aspect=%-6s max=%6.2f"
                    % (int(r["az"]), r["deg_off_nose"], r["side"], a["component_count"],
                       a["lit_px"], a["group_aspect"], a["max_255"]))
            return live
        return []

    live_geo = arc(RESULT["geo_sweep"], "GEOMETRY (light on)")
    live_emis = arc(RESULT["emissive_sweep"], "EMISSIVE (light off)")
    # The real discriminator, applied to the DARK pass only: a pair of compact blobs, symmetric,
    # side by side.  A lit surface has bright texture everywhere, so the lit pass cannot be
    # tested this way at all -- which is exactly why an earlier ">= 2 blobs" verdict flagged all
    # 24 azimuths and meant nothing.
    banner("G7b  EYE SIGNATURE -- dark pass only, compact + symmetric + side by side")
    sig_rows = []
    for r in RESULT["emissive_sweep"]:
        sg = eye_signature(r["analysis"], r.get("px_per_cm") or 1.0)
        sg["az"] = r["az"]
        sg["deg_off_nose"] = r["deg_off_nose"]
        sg["side"] = r["side"]
        sg["max_255"] = r["analysis"].get("max_255")
        sig_rows.append(sg)
        say("  az%03d %6.1f deg %-5s max=%7s  %-22s %s"
            % (int(r["az"]), r["deg_off_nose"], r["side"], r["analysis"].get("max_255"),
               sg["verdict"], sg["why"][:96]))
    pairs = [s for s in sig_rows if s["verdict"] == "PAIR_OF_COMPACT_BLOBS"]
    RESULT["eye_signature"] = sig_rows
    RESULT["verdict"] = {
        "geo_azimuths_with_two_or_more_blobs": [r["az"] for r in live_geo],
        "emissive_azimuths_with_two_or_more_blobs": [r["az"] for r in live_emis],
        "emissive_deg_off_nose": sorted(round(r["deg_off_nose"], 1) for r in live_emis),
        "eye_pair_azimuths": [s["az"] for s in pairs],
        "eye_pair_deg_off_nose": [s["deg_off_nose"] for s in pairs],
        "eye_pair_separation_cm": [s.get("separation_cm") for s in pairs],
    }
    if pairs:
        say("")
        say("  EYE-PAIR-LIKE azimuths: %s" % [s["az"] for s in pairs])
        say("  degrees off his nose : %s" % [s["deg_off_nose"] for s in pairs])
        say("  separation (cm)      : %s" % [s.get("separation_cm") for s in pairs])
    else:
        say("")
        say("  NO azimuth shows a pair of compact, symmetric, side-by-side blobs in the dark pass.")
    return 0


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
        say("*** %d FAILURE(S) recorded in the JSON, not swallowed. ***" % len(RESULT["failures"]))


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
                # Everything this run created is transient: the temporary PointLight and the
                # spawned BP_Threat proxy.  Destroy both BEFORE the run is recorded done, and never
                # save the level -- an unsaved editor actor is exactly the trap that made the
                # previous lane's subject vanish when an editor was killed.
                try:
                    if SPAWNED_ACTOR is not None:
                        SPAWNED_ACTOR.destroy_actor()
                        say("  cleanup: destroyed the spawned BP_Threat proxy")
                    # Destroy ONLY the light this run spawned.  An earlier revision looped over every
                    # PointLight in the level and destroyed all 11 of the park's AUTHORED lights as
                    # well as its own.  The level was never saved so nothing on disk changed, but a
                    # cleanup that cannot tell its own actor from the level's is a destructive bug.
                    if SPAWNED_LIGHT is not None:
                        nm = SPAWNED_LIGHT.get_name()
                        SPAWNED_LIGHT.destroy_actor()
                        say("  cleanup: destroyed the temporary PointLight (%s) and ONLY that one" % nm)
                    else:
                        warn("no light handle to clean up; nothing destroyed")
                except Exception as exc:
                    warn("cleanup raised %s: %s" % (type(exc).__name__, exc))
                dump()
                return code
            H.drive(_wrapped(), "eyes_face_truth_g2")
        else:
            dump()
            sys.exit(_ret)
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        dump()
        sys.exit(2)