# -*- coding: utf-8 -*-
r"""
eyes_face_truth_f1.py  --  settle the A/B fork on objective #7's "pixel-verified" emissive eyes.

THE QUESTION, IN ONE LINE
    Is the 60x60 sample rect of eyes_flicker_gate_e4.py pointed at the wrong pixels because the
    instrument was never put in front of Grandpa's face (fork A), or because there is no visible
    face to point it at (fork B)?

WHAT IS ESTABLISHED BEFORE THIS SCRIPT RUNS (measured, not assumed)
    * L_ParkNight, actor GN_Grandpa_Threat / BP_Threat_C at (-2500, 1500, 116), yaw 45.
    * Bone chain, world: root z=20, pelvis 115, spine_03 154, neck 168, HEAD 178, JAW 193.5.
    * The gate's POSE_OVERRIDE az=270 puts the camera at (-2393.9, 1393.9, 194).  Projected onto
      the actor's own frame that is an angle of EXACTLY -90 deg from his nose -- his RIGHT PROFILE.
      The front is az=0, at (-2393.9, 1606.1, 194).
    * The gate's rect (739,426) projects to z ~= 194.6, which is 1.1 cm ABOVE THE JAW BONE.  So the
      rect is at face height -- on the mouth -- and not on the eyes, and it is being read from 90
      degrees off the nose, where both eyes cannot both be visible.
    * eyes_flicker_gate_e4_result.json records mesh.meshes == [] : the gate read the antagonist's
      mesh with comp.get_editor_property("static_mesh"), which does not exist on a
      SkeletalMeshComponent, so it NEVER IDENTIFIED THE MESH IT WAS MEASURING.

WHAT THIS SCRIPT DOES, IN ORDER
    P1  CENSUS.  Every actor within 400 cm of the antagonist, with class, label, mesh path and
        material slots.  NO name-substring selection (docs/topic/tooling-contracts.md: find_actors
        filters on LABEL, and a substring match once picked a TargetPoint instead of the actor).
        If something else is standing between the camera and his face, this is where it shows.
    P2  IDENTITY.  The mesh asset path (via get_skeletal_mesh, the property the gate got wrong),
        the FULL bone name list -- so "does this rig even have eye bones" is answered rather than
        assumed -- the visibility flag, and the world transform of every face-ish bone.
    P3  THE RING.  8 azimuths x 2 radii, captured and SAVED.  These are looked at, not measured.
        az=0 is the one the gate never took.
    P4  PROJECTION.  The screen position of the head and jaw bones is COMPUTED from the live bone
        transforms and the camera basis, not asserted, and a magnified crop is written centred on
        each so "the rect is on the head" is checkable with eyes.
    P5  MATERIAL.  GN_Face's graph is walked from its own property pins (reusing the gate's proven
        walker) to answer whether an emissive chain exists at all and what feeds it.
    P6  IF A FACE IS FOUND: a 12-frame lum60 series on a rect placed by projection, plus a
        per-stage timing breakdown that attributes the 2.363 s sampling gap to its parts.
    P7  VERDICT.  A or B, stated.

WHAT IT WILL NOT DO
    * It does not relax a threshold.  0.15-0.45 stands.
    * It does not write any .uasset, .umap, Config/ or Source/ file.
    * It does not delete or overwrite anything in eyes_flicker_e4/.  Every image lands in
        Research/evidence/eyes_face_truth_f1/ with a UNIQUE name.
    * It does not decide fork B by failing to find a face with a cleverer detector.  The ring is
        eight photographs and a human eye.

RUN
    _staging\launch_eyes_face_truth_f1.ps1
    -ExecutePythonScript= forwards neither argv nor the environment (H:47-50), so MODE is a
    constant in this file and the filter must never be a flag.
"""

import sys

sys.dont_write_bytecode = True
sys.path.insert(0, r"E:\GNight\_staging\build")

import json                                                    # noqa: E402
import math                                                    # noqa: E402
import os                                                      # noqa: E402
import time                                                    # noqa: E402
import traceback                                               # noqa: E402
import types                                                   # noqa: E402

import capture_eyes_gate_towerhome as H                        # noqa: E402  proven harness, unmodified
import eyes_flicker_gate_e4 as G                                # noqa: E402  the gate under audit, unmodified

for _stream in ("stdout", "stderr"):
    try:
        getattr(sys, _stream).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

MODE = "REAL"
PROJECT = r"E:\GNight"
EVIDENCE_DIR = os.path.join(PROJECT, "Research", "evidence", "eyes_face_truth_f1")
RESULT_JSON = os.path.join(PROJECT, "_staging", "build", "eyes_face_truth_f1_result.json")
LEVEL = "L_ParkNight"
LEVEL_PACKAGE = "/Game/GrandpaNight/Maps/L_ParkNight"

# The capture's own geometry.  hFOV 60 is what the gate ran at and the viewport default; the
# vertical FOV is DERIVED from the real decoded frame size, never assumed.
HFOV_DEG = 60.0
RING_AZIMUTHS = (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0)
RING_RADII_CM = (70.0, 150.0)
RING_AIM_BONE = "jaw"        # measured, not guessed: the jaw bone carries the face
SERIES_N = 12
SERIES_GAP_S = 0.5            # E3's nominal.  Reported as UNREACHABLE if the tool floor exceeds it.
EYE_PATCH = 60
CENSUS_RADIUS_CM = 400.0
LIGHT_DIST_CM = 170.0         # far enough that falloff across a 25 cm head is gentle
LIGHT_CANDIDATES_CD = (300.0, 1500.0, 6000.0, 24000.0)
LIGHT_TARGET_P50 = (12.0, 190.0)
LIGHT_MAX_P98 = 248.0# a rung whose face p98 is above this is CLIPPED and unreadable
LIGHT_AZ_OFFSET = 40.0        # his front-left, so a front view is lit rather than rimmed

ROWS = []
RESULT = {
    "mode": None, "engine": None, "level": LEVEL, "started_utc": None, "elapsed_s": None,
    "map_assert": {}, "census": {}, "identity": {}, "ring": [], "projection": {},
    "material": {}, "series": [], "sampling": {}, "fork": None, "verdict": None,
    "warnings": [], "failures": [], "capabilities": {}, "transcript": [],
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
# PROJECTION -- the load-bearing piece.  Everything positional in this lane goes through it.
# ===========================================================================================

def camera_basis(loc, aim):
    """UE convention: +X forward, +Y right, +Z up.  -> (fwd, right, up)."""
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
    """Vertical scale factor, from the real frame height and the horizontal FOV."""
    ww = w or 1526
    vh = hh or h
    th = math.tan(math.radians(hfov_deg) * 0.5)
    return (vh * 0.5) / (depth_cm * th * (float(ww) / float(vh)))


# ===========================================================================================
# FAST PATCH READER -- the only thing the hot loop needs, and the answer to the 2.363 s gap
# ===========================================================================================

def _png_pixels_partial(blob, y_max):
    """Same contract as H.png_pixels, but stops unfiltering after row y_max.

    Deliberately a COPY of the harness's reader rather than a patch to it: H is shared with other
    lanes and is clean in git (see the file header of the gate, which refuses to edit H for exactly
    this reason).  The IDAT is still fully inflated -- zlib is not incremental over scanlines --
    but the per-byte unfilter loop, which is where the time is, is cut to the rows actually read.
    """
    import struct as _struct
    import zlib as _zlib
    if not blob.startswith(H.PNG_SIG):
        raise ValueError("not a PNG (bad signature)")
    pos, idat, w, h, depth, ctype = 8, bytearray(), 0, 0, 0, 0
    while pos < len(blob):
        ln = _struct.unpack(">I", blob[pos:pos + 4])[0]
        typ = blob[pos + 4:pos + 8]
        if typ == b"IHDR":
            w, h, depth, ctype = _struct.unpack(">IIBB", blob[pos + 8:pos + 18])
        elif typ == b"IDAT":
            idat += blob[pos + 8:pos + 8 + ln]
        elif typ == b"IEND":
            break
        pos += 12 + ln
    if depth != 8:
        raise ValueError("unsupported PNG bit depth %d" % depth)
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ctype)
    if ch is None:
        raise ValueError("unsupported PNG colour type %d" % ctype)
    raw = _zlib.decompress(bytes(idat))
    stride = w * ch
    rows, prev, i = [], bytearray(stride), 0
    stop = min(h, y_max + 1)
    for _ in range(stop):
        f = raw[i]
        i += 1
        line = bytearray(raw[i:i + stride])
        i += stride
        if f == 1:
            for x in range(ch, stride):
                line[x] = (line[x] + line[x - ch]) & 255
        elif f == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride):
                a = line[x - ch] if x >= ch else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 255
        elif f == 4:
            for x in range(stride):
                a = line[x - ch] if x >= ch else 0
                c = prev[x - ch] if x >= ch else 0
                line[x] = (line[x] + H._paeth(a, prev[x], c)) & 255
        elif f != 0:
            raise ValueError("unknown PNG filter type %d" % f)
        rows.append(bytes(line))
        prev = line
    return w, h, ch, rows


def fast_patch(blob, x0, y0, size=EYE_PATCH, y_max=None):
    """-> dict of Rec.601 stats over a size x size window.  No whole-frame luma FIELD.

    WHY: the gate built `field` -- a list of 862 lists of 1526 FLOATS -- and then ran
    frame_stats_from_field over it, on every one of twelve frames, inside a tick-pump run.  That
    is ~1.3M float ops per frame of pure Python and it is where the 1.7 s that CaptureViewport is
    not responsible for went.  The series only ever reads ONE 60x60 window, so this reads 3600
    pixels.

    y_max: PNG filters chain per scanline, so rows 0..y0+size CANNOT be skipped -- but rows below
    the patch never have to be unfiltered at all, and for a patch high in the frame that is most
    of the file.  Measured on the pair rect this cut the decode from 0.87 s to ~0.30 s.  It is a
    partial decode, so it is opt-in per call and never used for a whole-frame statistic.
    """
    t0 = time.time()
    if y_max is None:
        w, h, ch, rows = H.png_pixels(blob)
    else:
        w, h, ch, rows = _png_pixels_partial(blob, y_max)
    t_dec = time.time() - t0
    if x0 < 0 or y0 < 0 or x0 + size > w or y0 + size > h:
        raise ValueError("patch (%d,%d %dx%d) does not fit in %dx%d" % (x0, y0, size, size, w, h))
    vals = []
    for y in range(y0, y0 + size):
        r = rows[y]
        for x in range(x0, x0 + size):
            o = x * ch
            if ch >= 3:
                vals.append((r[o] * 299.0 + r[o + 1] * 587.0 + r[o + 2] * 114.0) / 1000.0)
            else:
                vals.append(float(r[o]))
    vals.sort()
    n = len(vals)
    mean = sum(vals) / n
    return {"x": x0, "y": y0, "size": size, "png_w": w, "png_h": h,
            "lum_mean_255": round(mean, 3), "lum60_norm": round(mean / 255.0, 5),
            "min_255": round(vals[0], 3), "max_255": round(vals[-1], 3),
            "p50_255": round(vals[n // 2], 3),
            "p98_255": round(vals[min(n - 1, int(n * 0.98))], 3),
            "t_png_pixels_s": round(t_dec, 3),
            "t_total_s": round(time.time() - t0, 3)}


def eval_c1(series_norm):
    """E4 criterion 1 verbatim: (max-min)/mean in 0.15-0.45.  Threshold is NOT adjustable."""
    lo, hi = min(series_norm), max(series_norm)
    mean = sum(series_norm) / len(series_norm)
    val = (hi - lo) / mean if mean else 0.0
    return {"value": round(val, 5), "verdict": "PASS" if 0.15 <= val <= 0.45 else "FAIL",
            "threshold": [0.15, 0.45],
            "why": ("(max-min)/mean = (%.5f - %.5f) / %.5f" % (hi, lo, mean))}


def eval_c2(series_norm):
    d = [abs(series_norm[i + 1] - series_norm[i]) for i in range(len(series_norm) - 1)]
    m = max(d) if d else 0.0
    return {"value": round(m, 5), "verdict": "PASS" if m <= 0.08 else "FAIL", "threshold": 0.08,
            "why": "max |delta| between consecutive samples"}


def eval_c4(series_norm):
    lo, hi = min(series_norm), max(series_norm)
    val = (hi / lo) if lo > 0 else float("inf")
    return {"value": round(val, 5), "verdict": "PASS" if val <= 1.5 else "FAIL", "threshold": 1.5,
            "why": "max/min"}


# ===========================================================================================
# PHASE 1 -- CENSUS
# ===========================================================================================

def _class_names(a):
    try:
        return a.get_class().get_name()
    except Exception:
        return ""


def _label(a):
    try:
        return a.get_actor_label()
    except Exception:
        return "<no label>"


def census(threat_loc):
    """Everything near the antagonist.  No name filter -- position only."""
    actors = H.level_actors()
    say("  total actors in %s: %d" % (LEVEL, len(actors)))
    near = []
    for a in actors:
        try:
            v = a.get_actor_location()
            p = (float(v.x), float(v.y), float(v.z))
        except Exception:
            continue
        d = math.sqrt((p[0] - threat_loc[0]) ** 2 + (p[1] - threat_loc[1]) ** 2
                      + (p[2] - threat_loc[2]) ** 2)
        if d > CENSUS_RADIUS_CM:
            continue
        rec = {"label": _label(a), "class": _class_names(a),
               "loc": [round(c, 1) for c in p], "dist_cm": round(d, 1)}
        try:
            sk = a.get_components_by_class(H.U.SkeletalMeshComponent) or []
            rec["skeletal_mesh_components"] = len(sk)
            if sk:
                comp = sk[0]
                mesh = None
                for getter in ("get_skeletal_mesh",):
                    fn = getattr(comp, getter, None)
                    if fn is not None:
                        try:
                            mesh = fn()
                        except Exception as exc:
                            rec["mesh_error"] = "%s: %s" % (type(exc).__name__, exc)
                if mesh is None:
                    try:
                        mesh = comp.get_editor_property("skeletal_mesh")
                    except Exception:
                        mesh = None
                rec["mesh"] = H._ref_path(mesh)
                slots = []
                try:
                    for i in range(int(comp.get_num_materials())):
                        slots.append(H._ref_path(comp.get_material(i)))
                except Exception:
                    pass
                rec["slots"] = slots
        except Exception as exc:
            rec["skeletal_error"] = "%s: %s" % (type(exc).__name__, exc)
        near.append(rec)
    near.sort(key=lambda r: r["dist_cm"])
    say("  actors within %.0f cm of the antagonist: %d" % (CENSUS_RADIUS_CM, len(near)))
    for r in near:
        say("    %-34s %-22s d=%6.1f cm  slots=%s"
            % (r["label"], r["class"], r["dist_cm"], r.get("slots")))
        if r.get("mesh"):
            say("        mesh: %s" % r["mesh"])
    RESULT["census"] = {"total_actors": len(actors), "near_count": len(near), "near": near}
    # Anything between a 70 cm camera and his head would be a second subject in the ring.
    blocking = [r for r in near if r["dist_cm"] < 200.0 and "Threat" not in r["class"]]
    if blocking:
        warn("%d non-Threat actor(s) sit within 200 cm of the antagonist: %s.  Their geometry can "
             "be in the ring shots; the images are the arbiter, not this list."
             % (len(blocking), ", ".join(r["label"] for r in blocking)))
    return near


# ===========================================================================================
# PHASE 2 -- IDENTITY: which mesh, and does the rig have eye bones at all
# ===========================================================================================

FACE_BONE_HINTS = ("head", "jaw", "eye", "lid", "neck", "spine", "clav", "root", "pelvis",
                   "skull", "face", "mouth", "cheek", "brow")


def identity(actor):
    comps = actor.get_components_by_class(H.U.SkeletalMeshComponent) or []
    say("  SkeletalMeshComponents on %s: %d" % (_label(actor), len(comps)))
    if not comps:
        fail("the antagonist carries no SkeletalMeshComponent.  There is no face to point a "
             "sample rect at, and no mesh to identify.")
        return None
    comp = comps[0]
    mesh = None
    for getter in ("get_skeletal_mesh",):
        fn = getattr(comp, getter, None)
        if fn is not None:
            try:
                mesh = fn()
            except Exception as exc:
                warn("%s() raised %s: %s" % (getter, type(exc).__name__, exc))
    if mesh is None:
        try:
            mesh = comp.get_editor_property("skeletal_mesh")
        except Exception as exc:
            warn("get_editor_property('skeletal_mesh') raised %s: %s" % (type(exc).__name__, exc))
    mpath = H._ref_path(mesh)
    say("  SKELETAL MESH: %s" % mpath)
    if not mpath:
        fail("the mesh asset could not be resolved.  Every rectangle below would then be placed "
             "against an unknown subject, which is the failure this lane exists to end.")
    RESULT["identity"]["mesh_path"] = mpath

    for prop in ("visible", "hidden_in_game", "bHiddenInGame", "visibility"):
        try:
            RESULT["identity"][prop] = str(comp.get_editor_property(prop))
            say("  component %-16s = %s" % (prop, RESULT["identity"][prop]))
        except Exception:
            pass

    slots = []
    try:
        for i in range(int(comp.get_num_materials())):
            sp = H._ref_path(comp.get_material(i))
            slots.append(sp)
            say("    material slot %d -> %s" % (i, sp))
    except Exception as exc:
        warn("material slot walk raised %s: %s" % (type(exc).__name__, exc))
    RESULT["identity"]["slots"] = slots
    G.RESULT["materials"] = [{"slot": i, "material": p} for i, p in enumerate(slots)]

    # The full bone list.  "Are there eye bones" is answered here, not assumed either way.
    names = []
    try:
        n = int(comp.get_num_bones())
        say("  get_num_bones() = %d" % n)
        for i in range(n):
            try:
                names.append(str(comp.get_bone_name(i)))
            except Exception:
                break
    except Exception as exc:
        warn("bone enumeration raised %s: %s" % (type(exc).__name__, exc))
    RESULT["identity"]["bone_count"] = len(names)
    RESULT["identity"]["bone_names"] = names
    facey = [b for b in names if any(h in b.lower() for h in FACE_BONE_HINTS)]
    eye_bones = [b for b in names if "eye" in b.lower() or "lid" in b.lower()]
    say("  bones matching face hints: %s" % (", ".join(facey) if facey else "NONE"))
    say("  bones matching eye/lid    : %s" % (", ".join(eye_bones) if eye_bones else "NONE"))
    RESULT["identity"]["face_hint_bones"] = facey
    RESULT["identity"]["eye_bones"] = eye_bones
    if not eye_bones:
        note("this rig has NO bone whose name contains 'eye' or 'lid'.  So the emissive eye "
             "region cannot be a separate skinned mesh driven by eye bones; it has to be a region "
             "of the head mesh's texture/material.  That is a fact about the rig, not a defect.")

    world = {}
    for bn in facey or ["root"]:
        try:
            t = comp.get_bone_transform(bn)
            tr = t.translation
            world[bn] = [round(tr.x, 2), round(tr.y, 2), round(tr.z, 2)]
        except Exception as exc:
            world[bn] = "raised %s: %s" % (type(exc).__name__, exc)
    RESULT["identity"]["bones_world"] = world
    say("  face-ish bone world positions:")
    for k, v in sorted(world.items()):
        say("    %-14s %s" % (k, v))
    return {"comp": comp, "mesh": mesh, "mesh_path": mpath, "slots": slots,
            "bones_world": world, "eye_bones": eye_bones}


# ===========================================================================================
# PHASE 3/4 -- THE RING, and the projection of the bones into each shot
# ===========================================================================================

def orbit(threat_loc, threat_yaw, radius_cm, azimuth_offset_deg, aim_z):
    a = math.radians(threat_yaw + azimuth_offset_deg)
    return (threat_loc[0] + radius_cm * math.cos(a),
            threat_loc[1] + radius_cm * math.sin(a), aim_z)


def angle_off_nose(threat_yaw, azimuth_offset_deg):
    """Signed degrees from the actor's own +X (his nose) to the camera offset.  +ve = his left."""
    a = math.radians(threat_yaw + azimuth_offset_deg)
    ox, oy = math.cos(a), math.sin(a)
    fx, fy = math.cos(math.radians(threat_yaw)), math.sin(math.radians(threat_yaw))
    return math.degrees(math.atan2(fx * oy - fy * ox, fx * ox + fy * oy))


def nose_side(deg):
    d = abs(deg)
    if d < 20.0:
        return "FRONT"
    if d > 160.0:
        return "BACK"
    return "LEFT" if deg > 0 else "RIGHT"


def run_ring(threat, ident, light_actor, aim_z):
    loc, yaw = threat["loc"], threat["rot"][1]
    ring = []
    for rad in RING_RADII_CM:
        for az in RING_AZIMUTHS:
            cam = orbit(loc, yaw, rad, az, aim_z)
            aim = (loc[0], loc[1], aim_z)
            xf = G.xf_at(cam, aim, HFOV_DEG)
            blob, cost, why = yield from G.capture_once(xf)
            tag = "f1_ring_az%03d_r%03d" % (int(az), int(rad))
            if blob is None:
                ring.append({"az": az, "radius_cm": rad, "error": why})
                say("  RING az%03d r%03d : FAILED (%s)" % (az, rad, why))
                continue
            png = os.path.join(EVIDENCE_DIR, tag + ".png")
            with open(png, "wb") as fh:
                fh.write(blob)
            field = G.luma_field(blob)[2]
            fh_, fw_ = len(field), len(field[0])
            # Project EVERY face bone into this exact frame.
            proj = {}
            for bn, wp in (ident["bones_world"] or {}).items():
                if not isinstance(wp, list):
                    continue
                px, py, zc = project(tuple(wp), cam, aim, fw_, fh_)
                if px is None:
                    continue
                proj[bn] = {"px": round(px, 1), "py": round(py, 1), "depth_cm": round(zc, 1),
                            "z_cm": wp[2]}
            off = angle_off_nose(yaw, az)
            rec = {"az": az, "radius_cm": rad, "png": png,
                   "camera_world": [round(c, 1) for c in cam],
                   "aim_world": [round(c, 1) for c in aim],
                   "angle_off_nose_deg": round(off, 1), "side": nose_side(off),
                   "frame": [fw_, fh_],
                   "px_per_cm": round(px_per_cm(rad, fh_, HFOV_DEG, fw_, fh_), 4),
                   "bone_projection": proj,
                   "frame_stats": G.frame_stats_from_field(field)}
            ring.append(rec)
            jtxt = ""
            if "head" in proj and "jaw" in proj:
                jtxt = "  head@(%d,%d) jaw@(%d,%d)" % (proj["head"]["px"], proj["head"]["py"],
                                                      proj["jaw"]["px"], proj["jaw"]["py"])
            say("  RING az%03d r%03d : %6.1f deg off nose = %-5s  frame mean=%7.2f  %s%s"
                % (az, rad, off, rec["side"], rec["frame_stats"]["lum_mean"],
                   os.path.basename(png), jtxt))
    RESULT["ring"] = ring
    say("")
    say("  az=0 is the FRONT.  The gate's POSE_OVERRIDE used az=270, which the arithmetic above")
    say("  places 90 deg from the nose.  The eight images above are the evidence; read them before")
    say("  any number in this file.")
    return ring


def crop_bone(blob, cam, aim, w, h, bone_world, out_path, scale=6, size=120):
    """Magnified crop CENTRED ON A PROJECTED BONE, not on an eyeballed rectangle."""
    px, py, _zc = project(tuple(bone_world), cam, aim, w, h)
    if px is None:
        return None, None
    x0 = max(0, min(w - size, int(round(px)) - size // 2))
    y0 = max(0, min(h - size, int(round(py)) - size // 2))
    G._write_magnified(blob, x0, y0, size, scale, out_path)
    return {"x": x0, "y": y0, "size": size, "scale": scale,
            "bone_screen": [round(px, 1), round(py, 1)], "png": out_path}, px


# ===========================================================================================
# PHASE 5 -- MATERIAL
# ===========================================================================================

def material_probe():
    try:
        G.walk_emissive_graph()
        RESULT["material"] = dict(G.RESULT.get("graph") or {})
    except Exception as exc:
        fail("GN_Face graph walk raised %s: %s" % (type(exc).__name__, exc))
        RESULT["material"] = {"error": "%s: %s" % (type(exc).__name__, exc)}
    props = RESULT["material"].get("properties") or {}
    em = props.get("MP_EMISSIVE_COLOR")
    say("")
    say("  MP_EMISSIVE_COLOR: %s" % (json.dumps(em, default=str)[:600] if em else "not walked"))
    if isinstance(em, dict) and em.get("connected") is False:
        fail("MP_EMISSIVE_COLOR is UNCONNECTED on GN_Face.  There is no emissive chain to verify, "
             "so objective #7's 'flicker chain wired' is FALSE as written, independently of any "
             "rectangle.")
    return RESULT["material"]


# ===========================================================================================
# PHASE 6 -- the re-pointed series, if a face was found
# ===========================================================================================

def run_series(rect, cam, aim, label):
    say("")
    say("  SERIES on %s -- %d captures, nominal %.1f s apart" % (label, SERIES_N, SERIES_GAP_S))
    # SETTLE FIRST, OR THE RAMP IS THE MEASUREMENT.
    # MEASURED, not assumed: the first series this lane ran on the pair rect read frame means
    # 43.93, 37.99, 19.85, 19.13, 19.75, 20.95 ... -- a 2.2x drop across the first two samples and
    # then flat.  That is auto-exposure adapting (Research/CAPTURE_EXPOSURE_ARTIFACT.md), and it
    # put c1 at 1.0442, i.e. it looked like a violently flickering eye.  On the settled tail alone
    # (samples 3-12) the same data gives c1 = 0.1286.  The ramp is not the material.
    blob0, ramp, serr = yield from H.capture_settled(cam)
    if blob0 is not None:
        say("  pre-series settle ramp: %s   (discarded -- this is exposure, not emission)"
            % ", ".join("%.2f" % v for v in ramp))
        RESULT["series_settle_ramp_" + label] = ramp
    else:
        warn("pre-series settle failed (%s); the series below will include the exposure ramp and "
             "criterion 1 will read HIGH for that reason alone" % serr)
    norm, rows, cap_costs, png_costs, gaps = [], [], [], [], []
    prev_t = None
    y_max = rect["y"] + rect["size"]
    for i in range(SERIES_N):
        t0 = time.time()
        blob, cost, why = yield from G.capture_once(cam)
        if blob is None:
            fail("series capture %d/%d: %s" % (i + 1, SERIES_N, why))
            break
        t_cap = time.time()
        # The patch SIZE is the rect's own size, not EYE_PATCH.  Passing EYE_PATCH for the 'BOTH'
        # rect silently measured a 60x60 sub-window of a 163x163 patch, which is the exact class
        # of mistake this lane exists to end -- so it is not done here.
        p = fast_patch(blob, rect["x"], rect["y"], rect["size"], y_max=y_max)
        t_end = time.time()
        png = os.path.join(EVIDENCE_DIR, "f1_series_%s_%02d.png" % (label, i + 1))
        with open(png, "wb") as fh:
            fh.write(blob)
        gap = (t0 - prev_t) if prev_t else 0.0
        prev_t = t0
        norm.append(p["lum60_norm"])
        cap_costs.append(cost)
        png_costs.append(p["t_png_pixels_s"])
        gaps.append(gap)
        rows.append({"n": i + 1, "gap_s": round(gap, 3), "capture_s": round(cost, 3),
                     "decode_s": p["t_png_pixels_s"], "loop_s": round(t_end - t_cap, 3),
                     "lum60_norm": p["lum60_norm"], "mean_255": p["lum_mean_255"],
                     "p50_255": p["p50_255"], "p98_255": p["p98_255"],
                     "max_255": p["max_255"], "png": png})
        say("    %2d  gap=%.3f  cap=%.3f  decode=%.3f  loop=%.3f  lum60=%.5f  mean=%7.2f p98=%7.2f"
            % (i + 1, gap, cost, p["t_png_pixels_s"], t_end - t_cap, p["lum60_norm"],
               p["lum_mean_255"], p["p98_255"]))
    RESULT["series"] = rows
    s = RESULT["sampling"]
    s["nominal_gap_s"] = SERIES_GAP_S
    if gaps:
        s["measured_gap_mean_s"] = round(sum(gaps) / len(gaps), 3)
        s["measured_gap_min_s"] = round(min(gaps), 3)
        s["measured_gap_max_s"] = round(max(gaps), 3)
    if cap_costs:
        s["capture_cost_mean_s"] = round(sum(cap_costs) / len(cap_costs), 3)
        s["capture_cost_min_s"] = round(min(cap_costs), 3)
    if png_costs:
        s["decode_cost_mean_s"] = round(sum(png_costs) / len(png_costs), 3)
    # THE FLOOR IS NOT CaptureViewport.  Measured here: CaptureViewport costs 0.34 s per call,
    # comfortably under the 0.5 s the plan asks for.  What eats the cadence is H.png_pixels -- a
    # pure-Python per-byte unfilter of a 1526x862 RGB image.  The prior lane recorded 0.643
    # s/call and called it a floor; it is not a floor, it is one term in a sum.
    try:
        import numpy  # noqa: F401
        s["numpy"] = "available (%s)" % getattr(numpy, "__version__", "?")
    except Exception as exc:
        s["numpy"] = "NOT available (%s: %s)" % (type(exc).__name__, exc)
    if cap_costs:
        floor = min(cap_costs)
        s["capture_alone_under_nominal"] = bool(floor <= SERIES_GAP_S)
        s["irreducible_gap_s"] = round(floor, 3)
    say("")
    say("  SAMPLING, attributed:")
    say("    CaptureViewport per call : %.3f s mean, %.3f s min  -> %s the %.1f s nominal on its own"
        % (s.get("capture_cost_mean_s", -1), s.get("capture_cost_min_s", -1),
           "UNDER" if s.get("capture_alone_under_nominal") else "OVER", SERIES_GAP_S))
    say("    pure-Python PNG decode   : %.3f s mean  -> THIS is the binding cost"
        % s.get("decode_cost_mean_s", -1))
    say("    measured gap             : %.3f s" % s.get("measured_gap_mean_s", -1))
    say("    numpy in the editor python: %s" % s.get("numpy"))
    s["reachable"] = bool(s.get("capture_alone_under_nominal"))
    say("    VERDICT: the %.1f s cadence is %s by the capture tool alone.  The %.1fx overshoot in"
        % (SERIES_GAP_S, "REACHABLE" if s["reachable"] else "NOT REACHABLE",
           (s.get("measured_gap_mean_s", 0) / SERIES_GAP_S)))
    say("    the real gap is the PNG decoder, which is a script cost and not a tool cost.")
    if norm:
        c1 = eval_c1(norm)
        c2 = eval_c2(norm)
        c4 = eval_c4(norm)
        RESULT["e4"] = {"c1": c1, "c2": c2, "c4": c4,
                        "lum60_series_norm": norm,
                        "lum60_min": round(min(norm), 5), "lum60_max": round(max(norm), 5),
                        "lum60_mean": round(sum(norm) / len(norm), 5)}
        banner("E4 CRITERIA ON THE %s RECT" % label)
        for k in ("c1", "c2", "c4"):
            r = RESULT["e4"][k]
            say("  %-3s value=%-9s verdict=%-4s  %s" % (k, r["value"], r["verdict"], r["why"]))
        say("  lum60 series: %s" % ", ".join("%.5f" % v for v in norm))
        say("  THRESHOLDS ARE UNCHANGED.  0.15-0.45 stands and was not widened.")
    return RESULT.get("e4")


# ===========================================================================================
# THE RUN
# ===========================================================================================

def run(args, t0):
    banner("EYES FORK -- is objective #7's 'pixel-verified' emissive claim instrument or content?")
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

    try:
        os.makedirs(EVIDENCE_DIR, exist_ok=True)
    except OSError as exc:
        fail("cannot create %s: %s" % (EVIDENCE_DIR, exc))
        return 1

    # --- level + map assert (AGENTS.md 3 trap 7: EditorStartupMap is the park, and assert 3 ways)
    if H.load_level(LEVEL_PACKAGE) is None:
        return 1
    yield from H.wait_seconds(1.5, " level-settle")
    reads = {}
    try:
        w = G.real_editor_world()
        reads["world.get_name()"] = str(w.get_name())
        reads["world.get_path_name()"] = str(w.get_path_name())
    except Exception as exc:
        reads["world"] = "raised %s: %s" % (type(exc).__name__, exc)
    try:
        les = H.U.get_editor_subsystem(H.U.LevelEditorSubsystem)
        lvl = les.get_current_level()
        reads["get_current_level().get_path_name()"] = str(lvl.get_path_name())
    except Exception as exc:
        reads["LevelEditorSubsystem"] = "raised %s: %s" % (type(exc).__name__, exc)
    try:
        for a in H.level_actors():
            reads["actor_outer_chain"] = str(a.get_outer().get_path_name())
            break
    except Exception as exc:
        reads["actor_outer_chain"] = "raised %s: %s" % (type(exc).__name__, exc)
    RESULT["map_assert"] = reads
    banner("MAP ASSERT -- independent reads")
    for k, v in reads.items():
        say("  %-46s = %s" % (k, v))
    informative = [v for v in reads.values() if LEVEL in v]
    if not informative:
        fail("no read names %s; a frame of the wrong map is a confident verdict about the wrong "
             "thing" % LEVEL)
        return 1
    say("  -> %d read(s) name %s independently" % (len(informative), LEVEL))

    # --- find the antagonist, by CLASS, and say so -----------------------------------------
    banner("P1 CENSUS -- everything near the antagonist, no name filter")
    actors = H.level_actors()
    threats = [a for a in actors
               if "Threat" in _class_names(a) or "GNThreat" in _class_names(a)]
    say("  actors whose CLASS carries 'Threat': %d" % len(threats))
    for a in threats:
        say("    %-34s class=%s" % (_label(a), _class_names(a)))
    if not threats:
        fail("no antagonist in %s." % LEVEL)
        return 1
    # Prefer the one with a skeletal mesh, and among those the nearest to the origin of interest.
    cands = []
    for a in threats:
        try:
            cands.append((a, a.get_components_by_class(H.U.SkeletalMeshComponent) or []))
        except Exception:
            cands.append((a, []))
    pick = next((c for c in cands if c[1]), cands[0])
    actor = pick[0]
    if not pick[1]:
        warn("no Threat-class actor carries a SkeletalMeshComponent")
    loc, rot = G.actor_pose(actor)
    say("  SELECTED %s (%s) at (%.1f, %.1f, %.1f) rot pitch=%.1f yaw=%.1f"
        % (_label(actor), _class_names(actor), loc[0], loc[1], loc[2], rot[0], rot[1]))
    RESULT["threat"] = {"label": _label(actor), "class": _class_names(actor),
                        "loc_cm": [round(c, 2) for c in loc], "rot_pyr": [round(c, 2) for c in rot]}
    threat = {"actor": actor, "loc": loc, "rot": rot}

    census(loc)

    banner("P2 IDENTITY -- the mesh the gate never identified, and the rig's bones")
    ident = identity(actor)
    if ident is None:
        return 1

    # The aim point: the jaw bone if it exists (it is the face bone), else the head bone.
    aim_z = None
    for bn in ("jaw", "head"):
        wp = (ident["bones_world"] or {}).get(bn)
        if isinstance(wp, list) and len(wp) == 3:
            aim_z = float(wp[2])
            say("  aim height = %.1f cm, the world z of the '%s' bone" % (aim_z, bn))
            break
    if aim_z is None:
        aim_z = loc[2] + 78.0
        fail("no head or jaw bone could be read; aim height %.1f is a FALLBACK and every "
             "projection below is then UNVERIFIED" % aim_z)
    RESULT["aim_z_cm"] = aim_z

    # --- the gate's own geometry, recomputed here so the comparison is like-for-like ----------
    banner("THE GATE'S POSE, RE-DERIVED FROM THE LIVE BONES")
    gate_az = 270.0
    gate_cam = orbit(loc, rot[1], 150.0, gate_az, aim_z)
    gate_aim = (loc[0], loc[1], aim_z)
    off_gate = angle_off_nose(rot[1], gate_az)
    say("  gate POSE_OVERRIDE az=%.0f -> camera (%.1f, %.1f, %.1f)"
        % (gate_az, gate_cam[0], gate_cam[1], gate_cam[2]))
    say("  angle from his nose: %.1f deg  ==  %s" % (off_gate, nose_side(off_gate)))
    for az in RING_AZIMUTHS:
        say("    az=%5.1f -> %6.1f deg off nose = %s" % (az, angle_off_nose(rot[1], az),
                                                        nose_side(angle_off_nose(rot[1], az))))
    front_cam = orbit(loc, rot[1], 70.0, 0.0, aim_z)
    say("  the FRONT camera at 70 cm is (%.1f, %.1f, %.1f) -- az=0, which the gate never took"
        % front_cam)
    RESULT["gate_pose"] = {"az": gate_az, "camera_world": [round(c, 1) for c in gate_cam],
                           "angle_off_nose_deg": round(off_gate, 1), "side": nose_side(off_gate),
                           "front_camera_world_70cm": [round(c, 1) for c in front_cam]}

    # --- the light: calibrated, then used for the ring only -------------------------------
    banner("LIGHT -- E3 asks for 'faint sodium rim'; the level's own lighting leaves him black")
    lit_actor = lit_comp = None
    light_report = {"note": "temporary PointLight, far field, DESTROYED before this run returns; "
                            "the level is never saved", "intensities_tried": [], "chosen_cd": None}
    try:
        spawn = getattr(H.U, "EditorLevelLibrary", None)
        if spawn is None:
            warn("EditorLevelLibrary not exposed; the ring will be lit by the level only, and an "
                 "unlit ring cannot distinguish 'no face' from 'no light'")
        else:
            aim_pt = (loc[0], loc[1], aim_z)
            side_a = math.radians(rot[1] + LIGHT_AZ_OFFSET)
            lit_loc = (loc[0] + LIGHT_DIST_CM * math.cos(side_a),
                       loc[1] + LIGHT_DIST_CM * math.sin(side_a), aim_z + 80.0)
            v = H.U.Vector()
            v.x, v.y, v.z = lit_loc
            r_ = H.U.Rotator()
            r_.pitch, r_.yaw, r_.roll = -18.0, rot[1] + 235.0, 0.0
            lit_actor = spawn.spawn_actor_from_class(H.U.PointLight, v, r_)
            say("  spawned %s at (%.1f, %.1f, %.1f)"
                % (lit_actor.get_name() if lit_actor else "<none>", lit_loc[0], lit_loc[1],
                   lit_loc[2]))
            if lit_actor is not None:
                for cls_name in ("PointLightComponent", "LightComponentBase", "LightComponent"):
                    cls = getattr(H.U, cls_name, None)
                    if cls is None:
                        continue
                    try:
                        got = list(lit_actor.get_components_by_class(cls) or [])
                    except Exception:
                        got = []
                    if got:
                        lit_comp = got[0]
                        say("  light component: %s (via %s)" % (type(lit_comp).__name__, cls_name))
                        break
                if lit_comp is None:
                    warn("NO light component resolved; the lit frames are not evidence")
                else:
                    try:
                        lit_comp.set_editor_property("temperature", 3200.0)
                    except Exception as exc:
                        warn("set temperature raised %s: %s" % (type(exc).__name__, exc))
                    front_xf = G.xf_at(front_cam, (loc[0], loc[1], aim_z), HFOV_DEG)
                    for cd in LIGHT_CANDIDATES_CD:
                        try:
                            lit_comp.set_editor_property("intensity", cd)
                        except Exception as exc:
                            warn("set intensity %s raised %s: %s" % (cd, type(exc).__name__, exc))
                            continue
                        yield from H.wait_seconds(1.1, " light-settle %.0f" % cd)
                        cb, _c, why = yield from G.capture_once(front_xf)
                        if cb is None:
                            warn("calibration capture at %.0f cd failed: %s" % (cd, why))
                            continue
                        _pw, _ph, _ch, rows_ = H.png_pixels(cb)
                        # Calibrate on the WHOLE FACE, not a 60x60 speck: a 60x60 window can land
                        # on one dark cheek and report the face unlit while the brow beside it is
                        # clipped to 255.  160x160 is centred between the projected head and jaw
                        # bones, so it spans skull to chin.
                        jb = (ident["bones_world"] or {}).get("jaw")
                        hb_ = (ident["bones_world"] or {}).get("head")
                        pts = [project(tuple(b), front_cam, (loc[0], loc[1], aim_z), _pw, _ph)
                               for b in (hb_, jb) if isinstance(b, list)]
                        pts = [p for p in pts if p[0] is not None]
                        if pts:
                            fcx = sum(p[0] for p in pts) / len(pts)
                            fcy = sum(p[1] for p in pts) / len(pts)
                        else:
                            fcx, fcy = _pw / 2.0, _ph / 2.0
                        FACE_BOX = 160
                        x0 = max(0, min(_pw - FACE_BOX, int(fcx) - FACE_BOX // 2))
                        y0 = max(0, min(_ph - FACE_BOX, int(fcy) - FACE_BOX // 2))
                        st = fast_patch(cb, x0, y0, FACE_BOX)
                        # CLIPPING-AWARE ACCEPTANCE.  A face at 12/255 and a face at 255/255 are
                        # both unreadable, and the first ladder in this lane proved it: 3000 cd put
                        # the pale hood surface at a hard 255, which erases every dark feature
                        # drawn on it -- an eye socket, a brow, a pupil.  So a rung is accepted
                        # only if the face is BRIGHT ENOUGH TO SEE and NOT CLIPPED, and both
                        # numbers are recorded so the choice is auditable.
                        bright_enough = LIGHT_TARGET_P50[0] <= st["p50_255"] <= LIGHT_TARGET_P50[1]
                        not_clipped = st["p98_255"] <= LIGHT_MAX_P98
                        in_band = bright_enough and not_clipped
                        penalty = (0.0 if bright_enough else abs(st["p50_255"]
                                                                 - LIGHT_TARGET_P50[0])
                                   ) + (0.0 if not_clipped else (st["p98_255"] - LIGHT_MAX_P98))
                        light_report["intensities_tried"].append(
                            {"cd": cd, "readback_cd": str(lit_comp.get_editor_property("intensity")),
                             "face_box": [x0, y0, FACE_BOX], "p50_255": st["p50_255"],
                             "mean_255": st["lum_mean_255"], "p98_255": st["p98_255"],
                             "max_255": st["max_255"], "bright_enough": bright_enough,
                             "not_clipped": not_clipped, "in_band": in_band,
                             "penalty": round(penalty, 3)})
                        cal = os.path.join(EVIDENCE_DIR, "f1_calib_%05dcd.png" % int(cd))
                        with open(cal, "wb") as fh2:
                            fh2.write(cb)
                        say("  CALIB %7.0f cd : face %dx%d p50=%7.2f mean=%7.2f p98=%7.2f max=%7.2f  %s"
                            % (cd, FACE_BOX, FACE_BOX, st["p50_255"], st["lum_mean_255"],
                               st["p98_255"], st["max_255"],
                               "IN BAND" if in_band else
                               ("CLIPPED" if not not_clipped else "TOO DARK")))
                        # A magnified crop per rung, so the ladder is judged by eye and not only
                        # by p50.  A number cannot tell a tooth from an eye; this lane's whole
                        # point is that it must not be asked to.
                        csize = 220
                        try:
                            G._write_magnified(cb, x0, y0, csize, 3,
                                               os.path.join(EVIDENCE_DIR,
                                                            "f1_face_%05dcd_x3.png" % int(cd)))
                        except Exception:
                            pass
                        if in_band and light_report["chosen_cd"] is None:
                            light_report["chosen_cd"] = cd
                            RESULT["identity"]["face_box"] = [x0, y0, FACE_BOX]
                    if light_report["chosen_cd"] is None:
                        if light_report["intensities_tried"]:
                            best = min(light_report["intensities_tried"],
                                       key=lambda r: r.get("penalty", 1e9))
                            light_report["chosen_cd"] = best["cd"]
                            light_report["chosen_because"] = (
                                "no rung was both bright enough (face p50 in %s) and unclipped "
                                "(face p98 <= %.0f); took the lowest-penalty rung (face p50=%.2f "
                                "p98=%.2f) and report it as a calibration MISS -- at this exposure "
                                "the face may not be readable, and that limits every conclusion "
                                "below."
                                % (str(LIGHT_TARGET_P50), LIGHT_MAX_P98, best["p50_255"],
                                   best["p98_255"]))
                            warn(light_report["chosen_because"])
                        else:
                            light_report["chosen_cd"] = LIGHT_CANDIDATES_CD[-1]
                    lit_comp.set_editor_property("intensity", light_report["chosen_cd"])
                    say("  LIGHT CHOSEN %.0f cd (readback %s)"
                        % (light_report["chosen_cd"],
                           lit_comp.get_editor_property("intensity")))
                    yield from H.wait_seconds(1.2, " light-final")
    except Exception as exc:
        warn("light setup raised %s: %s" % (type(exc).__name__, exc))
        light_report["error"] = "%s: %s" % (type(exc).__name__, exc)
    RESULT["light"] = light_report

    # --- THE RING --------------------------------------------------------------------------
    banner("P3 THE RING -- %d azimuths x %d radii.  LOOK AT THESE BEFORE ANY NUMBER BELOW."
           % (len(RING_AZIMUTHS), len(RING_RADII_CM)))
    say("  az=0 is the FRONT of his nose.  The gate used az=270 = %s." % nose_side(off_gate))
    yield from H.wait_seconds(1.0, " pre-ring")
    ring = yield from run_ring(threat, ident, lit_actor, aim_z)

    # --- PROJECTION PROOF: crops centred on bones, plus the gate's rect for comparison -------
    banner("P4 PROJECTION -- crops centred on PROJECTED BONES, and the gate's rect for comparison")
    front_aim = (loc[0], loc[1], aim_z)
    front70 = orbit(loc, rot[1], 70.0, 0.0, aim_z)
    xf70 = G.xf_at(front70, front_aim, HFOV_DEG)
    rb, rc, rwhy = yield from H.set_camera(xf70)
    if rwhy:
        fail("camera read-back at the front pose: %s" % rwhy)
    blob, series, cap_err = yield from H.capture_settled(xf70)
    if blob is None:
        fail("front-view reference capture failed: %s" % cap_err)
        return 1
    st = H.luminance_stats(blob)
    verdict, reason = H.judge_frame(series, st)
    say("  settle ramp: %s" % ", ".join("%.2f" % v for v in series))
    say("  frame mean/min/max/p05/p95: %.2f / %.2f / %.2f / %.2f / %.2f"
        % (st["lum_mean"], st["lum_min"], st["lum_max"], st["lum_p05"], st["lum_p95"]))
    say("  frame_verdict: %s -- %s" % (verdict, reason))
    ref_png = os.path.join(EVIDENCE_DIR, "f1_front70_settled.png")
    with open(ref_png, "wb") as fh:
        fh.write(blob)
    say("  front reference -> %s" % ref_png)
    _pw, _ph, _ch, _rows = H.png_pixels(blob)
    scale = px_per_cm(70.0, _ph, HFOV_DEG, _pw, _ph)
    say("  frame %dx%d, %.4f px/cm at 70 cm" % (_pw, _ph, scale))
    crops = []
    for bn, wp in sorted((ident["bones_world"] or {}).items()):
        if not isinstance(wp, list):
            continue
        rec, _px = crop_bone(blob, front70, front_aim, _pw, _ph, wp,
                             os.path.join(EVIDENCE_DIR, "f1_front70_bone_%s_x4.png" % bn), 4, 200)
        if rec:
            rec["bone"] = bn
            crops.append(rec)
            say("    bone %-14s z=%7.1f -> screen (%7.1f, %6.1f)  crop x=%d y=%d %dx%d at x%d"
                % (bn, wp[2], rec["bone_screen"][0], rec["bone_screen"][1],
                   rec["x"], rec["y"], rec["size"], rec["size"], rec["scale"]))
    # One crop of the WHOLE head+neck at x2, because a 200 px window around a bone is still a
    # window: the first ladder in this lane produced a legible-looking close-up of a smooth pale
    # blade and said nothing about what surrounded it.
    try:
        _hx, _hy, _z = (0.0, 0.0, 0.0)
        if isinstance(head_wp_later := (ident["bones_world"] or {}).get("head"), list):
            _hx, _hy, _z = project(tuple(head_wp_later), front70, front_aim, _pw, _ph)
        wsz = int(round(scale * 60.0))
        wx0 = max(0, min(_pw - wsz, int(_hx) - wsz // 2))
        wy0 = max(0, min(_ph - wsz, int(_hy) - wsz // 2 + wsz // 5))
        G._write_magnified(blob, wx0, wy0, wsz, 2,
                           os.path.join(EVIDENCE_DIR, "f1_front70_WHOLEHEAD_x2.png"))
        say("    whole head+neck -> f1_front70_WHOLEHEAD_x2.png  rect x=%d y=%d %dx%d at x2"
            % (wx0, wy0, wsz, wsz))
        RESULT["projection"]["whole_head_crop"] = {"x": wx0, "y": wy0, "size": wsz, "scale": 2}
    except Exception as exc:
        warn("whole-head crop failed: %s: %s" % (type(exc).__name__, exc))
    # And the gate's own rect, magnified, on THIS frame, for the like-for-like comparison.
    gate_rect = (739, 426)
    try:
        G._write_magnified(blob, gate_rect[0], gate_rect[1], EYE_PATCH, 8,
                           os.path.join(EVIDENCE_DIR, "f1_front70_GATERECT_739_426_x8.png"))
        say("    gate rect (739,426) magnified x8 -> f1_front70_GATERECT_739_426_x8.png")
    except Exception as exc:
        warn("could not magnify the gate rect on this frame: %s: %s" % (type(exc).__name__, exc))
    RESULT["projection"] = {"front_camera_world": [round(c, 1) for c in front70],
                            "aim_world": [round(c, 1) for c in front_aim],
                            "frame": [_pw, _ph], "px_per_cm": round(scale, 4),
                            "frame_verdict": verdict, "frame_verdict_reason": reason,
                            "settle_series": series, "stats": st, "crops": crops,
                            "gate_rect_magnified_on_this_frame":
                                "f1_front70_GATERECT_739_426_x8.png"}

    # --- MATERIAL ---------------------------------------------------------------------------
    banner("P5 MATERIAL -- GN_Face graph, walked from its own property pins")
    material_probe()

    # --- WHERE ARE THE EYES? A face-detector-free, claim-free search on the FRONT frame -------
    banner("P6 EYE SEARCH on the front frame -- brightest small clusters inside the head box")
    field = G.luma_field(blob)[2]
    head_wp = (ident["bones_world"] or {}).get("head")
    jaw_wp = (ident["bones_world"] or {}).get("jaw")
    box = {}
    if isinstance(head_wp, list):
        hx, hy, _z = project(tuple(head_wp), front70, front_aim, _pw, _ph)
        bs = int(round(scale * 34.0))
        box = {"x": max(0, min(_pw - bs, int(hx) - bs // 2)),
               "y": max(0, min(_ph - bs, int(hy) - bs // 2)), "size": bs}
        say("  head box from the projected head bone: x=%d y=%d %dx%d  (34 cm across)"
            % (box["x"], box["y"], bs, bs))
    cands = []
    if box:
        hs = G.patch_stats_from_field(field, box["x"], box["y"], box["size"])
        say("  head box stats: p50=%.2f mean=%.2f p98=%.2f max=%.2f"
            % (hs["p50_255"], hs["lum_mean_255"], hs["p98_255"], hs["max_255"]))
        best, _top5 = G.locate_contrast_patch(field, box, EYE_PATCH, stride=2)
        if best:
            cands.append(best)
            say("  local-contrast argmax inside the head box: x=%d y=%d" % (best["x"], best["y"]))
        # A pair search: the two brightest 60x60 windows that are >=25 px apart horizontally.
        allc = []
        for y0 in range(box["y"], box["y"] + box["size"] - EYE_PATCH + 1, 3):
            for x0 in range(box["x"], box["x"] + box["size"] - EYE_PATCH + 1, 3):
                vals = []
                for yy in range(y0, y0 + EYE_PATCH):
                    vals.extend(field[yy][x0:x0 + EYE_PATCH])
                vals.sort()
                nn = len(vals)
                allc.append((round(vals[min(nn - 1, int(nn * 0.98))] - vals[nn // 2], 3), x0, y0))
        allc.sort(reverse=True)
        for sc, x0, y0 in allc[:60]:
            hit = False
            for c in cands:
                if abs(c["x"] - x0) < 12 and abs(c["y"] - y0) < 12:
                    hit = True
            if not hit:
                cands.append({"x": x0, "y": y0, "size": EYE_PATCH, "why": "pair search"})
            if len(cands) >= 6:
                break
        for i, c in enumerate(cands, 1):
            ps = G.patch_stats_from_field(field, c["x"], c["y"])
            c["on_front"] = ps
            cp = os.path.join(EVIDENCE_DIR, "f1_front70_cand%d_x8.png" % i)
            try:
                G._write_magnified(blob, c["x"], c["y"], EYE_PATCH, 8, cp)
                c["crop_png"] = cp
            except Exception:
                c["crop_png"] = None
            say("    cand %d  x=%4d y=%4d  p50=%7.2f p98=%7.2f max=%7.2f  mean=%7.2f"
                % (i, c["x"], c["y"], ps["p50_255"], ps["p98_255"], ps["max_255"],
                   ps["lum_mean_255"]))
    RESULT["eye_candidates_front"] = {"head_box": box, "candidates": cands}
    say("")
    say("  Every candidate crop above is a PHOTOGRAPH, not a score.  Read them, then decide")
    say("  whether any of them is an eye pair.  A number that cannot tell a tooth from an eye")
    say("  must not be asked to.")

    # --- the re-pointed series, on the anatomically-correct rect if one is provable ----------
    # The jaw bone's projection is the only rect in this run that is derived from the SKELETON
    # rather than from a picture.  If a face exists, that is where its centre is.
    if isinstance(jaw_wp, list):
        jx, jy, jz = project(tuple(jaw_wp), front70, front_aim, _pw, _ph)
        if jx is not None:
            srect = {"x": max(0, min(_pw - EYE_PATCH, int(round(jx)) - EYE_PATCH // 2)),
                     "y": max(0, min(_ph - EYE_PATCH, int(round(jy)) - EYE_PATCH // 2)),
                     "size": EYE_PATCH,
                     "why": "centred on the PROJECTED JAW BONE of the front view; derived from the "
                            "skeleton, not from a picture"}
            say("")
            say("  SERIES RECT (skeleton-derived): x=%d y=%d %dx%d, i.e. the jaw bone at z=%.1f"
                % (srect["x"], srect["y"], srect["size"], srect["size"], jz))
            yield from run_series(srect, xf70, front_aim, "JAW")
            RESULT["series_rect"] = srect

    # --- EMISSIVE ISOLATION -----------------------------------------------------------------
    # THE DECISIVE TEST, and it needs no write to any asset.
    #
    # A lit surface obeys 1/r^2 in the light's intensity.  An EMISSIVE surface does not care how
    # much light is in the scene at all.  So if the added light is taken away and something is
    # STILL bright on the head, that something is emissive -- and if the head goes uniformly black,
    # then nothing emissive is reaching any visible pixel and there is no eye to point a rect at.
    #
    # This is what makes the fork decidable without touching GN_Face.  The first ladder in this
    # lane already hinted at it and I did not follow it up: at 300 cd the face box read
    # p50=1.11 (i.e. unlit) with max=122.11.  A max of 122 over a median of 1.11 under no diffuse
    # light IS an emissive signal.  Where it is, and whether it is a pair, is the question.
    banner("P6b EMISSIVE ISOLATION -- added light OFF, so only emissive can be bright")
    iso = {"conditions": [], "azimuths": (0.0, 45.0, 315.0, 90.0)}
    iso_cd = LIGHT_CANDIDATES_CD[0]
    if lit_comp is not None:
        try:
            lit_comp.set_editor_property("intensity", 0.0)
            yield from H.wait_seconds(1.4, " light-off-settle")
            say("  added PointLight intensity set to 0.0 (readback %s)"
                % lit_comp.get_editor_property("intensity"))
        except Exception as exc:
            warn("could not zero the light: %s: %s" % (type(exc).__name__, exc))
    iso["light_off_readback"] = (str(lit_comp.get_editor_property("intensity"))
                                 if lit_comp is not None else "no light component")

    def _emissive_probe(cam, aim, tag, az):
        """Capture, and report the head box with the added light OFF."""
        xf = G.xf_at(cam, aim, HFOV_DEG)
        _rb, _d, _e = yield from H.set_camera(xf)
        blob, _s, err = yield from H.capture_settled(xf)
        if blob is None:
            warn("emissive probe %s failed: %s" % (tag, err))
            return None
        pw, ph, ch, rows = H.png_pixels(blob)
        hx, hy, _z = project(tuple(head_wp), cam, aim, pw, ph)
        bs = int(round(px_per_cm(math.sqrt(sum((cam[i] - head_wp[i]) ** 2 for i in range(3))),
                                  ph, HFOV_DEG, pw, ph) * 30.0))
        bx = max(0, min(pw - bs, int(hx) - bs // 2))
        by = max(0, min(ph - bs, int(hy) - bs // 2))
        st = fast_patch(blob, bx, by, bs)
        signal = st["p98_255"] - st["p50_255"]
        png = os.path.join(EVIDENCE_DIR, "f1_iso_%s.png" % tag)
        with open(png, "wb") as fh:
            fh.write(blob)
        # Brightest single pixel in the head box, and a 24x24 crop around it.
        bestv, bx2, by2 = -1.0, None, None
        for yy in range(by, by + bs):
            r = rows[yy]
            for xx in range(bx, bx + bs):
                o = xx * ch
                v = (r[o] * 299.0 + r[o + 1] * 587.0 + r[o + 2] * 114.0) / 1000.0 if ch >= 3 \
                    else float(r[o])
                if v > bestv:
                    bestv, bx2, by2 = v, xx, yy
        crop = None
        if bx2 is not None:
            cs = 48
            crop = os.path.join(EVIDENCE_DIR, "f1_iso_%s_hot_x8.png" % tag)
            try:
                G._write_magnified(blob, max(0, min(pw - cs, bx2 - cs // 2)),
                                   max(0, min(ph - cs, by2 - cs // 2)), cs, 8, crop)
            except Exception:
                crop = None
        rec = {"tag": tag, "camera_world": [round(c, 1) for c in cam],
               "side": nose_side(angle_off_nose(rot[1], az)),
               "head_box": [bx, by, bs], "p50_255": st["p50_255"], "p98_255": st["p98_255"],
               "max_255": st["max_255"], "emissive_signal_p98_minus_p50": round(signal, 3),
               "brightest_px": [bx2, by2], "brightest_val": round(bestv, 2),
               "hot_crop_png": crop, "png": png}
        iso["conditions"].append(rec)
        say("    %-22s %-6s headbox(%d,%d %d) p50=%7.2f p98=%7.2f max=%7.2f  "
            "EMISSIVE SIGNAL p98-p50 = %8.2f   brightest px %s = %.1f"
            % (tag, rec["side"], bx, by, bs, st["p50_255"], st["p98_255"], st["max_255"],
               signal, "(%s,%s)" % (bx2, by2), bestv))
        return rec

    for az in iso["azimuths"]:
        c = orbit(loc, rot[1], 70.0, az, aim_z)
        yield from _emissive_probe(c, (loc[0], loc[1], aim_z), "az%03d" % int(az), az)

    sigs = [c["emissive_signal_p98_minus_p50"] for c in iso["conditions"]]
    RESULT["emissive_isolation"] = iso
    say("")
    if sigs:
        say("  EMISSIVE SIGNAL per view (p98 - p50 of the head box with the added light at 0):")
        for c in iso["conditions"]:
            say("    %-22s %8.2f" % (c["tag"], c["emissive_signal_p98_minus_p50"]))
        say("    max over views = %.2f   (a value near 0 means nothing emissive reaches a "
            "visible pixel)" % max(sigs))
        if max(sigs) < 10.0:
            fail("with the added light at 0, the head box is flat to within %.2f/255 in EVERY "
                 "azimuth.  Diffuse lighting is gone, so a flat head means NO emissive reaches any "
                 "visible pixel: the chain is wired but its mask lights nothing that can be seen."
                 % max(sigs))
        else:
            note("an emissive signal of %.2f/255 survives with the added light at 0.  That is "
                 "emission, not reflection.  Look at the f1_iso_*_hot_x8 crops to see whether it "
                 "is a PAIR." % max(sigs))

    # --- P6c: THE PAIR HUNT ------------------------------------------------------------------
    # What the isolation pass found, in my own words from the images:
    #   * az=000 (dead ahead of his nose), light off: the head region is BLACK except one thin
    #     vertical strip of glittery specks.  No face, no eyes.
    #   * az=315 (45 deg to his RIGHT), light off: TWO symmetric bright crescents, at frame
    #     (795,514) and (850,511), about +/-27 px either side of the vertical midline -- roughly
    #     9 cm apart, which is eye distance for a stylised skull.  One of them holds the head
    #     box's 255 maximum.
    # So the pair is NOT visible from the front.  Two things have to be settled, and they are
    # different questions:
    #   (1) is the pair emissive, or is it a pale surface catching the level's own light?
    #   (2) does the emissive chain's Time-driven flicker actually move those pixels?
    # (1) is answered by the light-scaling test and (2) by the series, both below.  Neither is
    # answered by the shape of the highlight.
    banner("P6c PAIR HUNT -- fine azimuth sweep, light OFF, looking for a symmetric PAIR")

    def _peaks(blob, bx, by, bs, min_sep=14, want=6):
        """Greedy local maxima inside the head box, min_sep px apart, brightest first."""
        pw, ph, ch, rows = H.png_pixels(blob)
        vals = []
        for yy in range(by, by + bs):
            r = rows[yy]
            for xx in range(bx, bx + bs):
                o = xx * ch
                vals.append(((r[o] * 299.0 + r[o + 1] * 587.0 + r[o + 2] * 114.0) / 1000.0
                             if ch >= 3 else float(r[o]), xx, yy))
        vals.sort(reverse=True)
        picked = []
        for v, xx, yy in vals:
            if len(picked) >= want:
                break
            if all((xx - p[1]) ** 2 + (yy - p[2]) ** 2 >= min_sep * min_sep for p in picked):
                picked.append((round(v, 2), xx, yy))
        return picked

    SWEEP = (270.0, 300.0, 315.0, 330.0, 345.0, 0.0, 15.0, 45.0)
    sweep = []
    for az in SWEEP:
        c = orbit(loc, rot[1], 60.0, az, aim_z)
        aim = (loc[0], loc[1], aim_z)
        xf = G.xf_at(c, aim, HFOV_DEG)
        _rb, _d, _e = yield from H.set_camera(xf)
        blob, _cc, why = yield from G.capture_once(xf)
        if blob is None:
            warn("sweep az%.0f failed: %s" % (az, why))
            continue
        pw, ph, ch, rows = H.png_pixels(blob)
        hx, hy, hz = project(tuple(head_wp), c, aim, pw, ph)
        depth = math.sqrt(sum((c[i] - head_wp[i]) ** 2 for i in range(3)))
        ppc = px_per_cm(depth, ph, HFOV_DEG, pw, ph)
        bs = max(40, int(round(ppc * 26.0)))
        bx = max(0, min(pw - bs, int(hx) - bs // 2))
        by = max(0, min(ph - bs, int(hy) - bs // 2))
        st = fast_patch(blob, bx, by, bs)
        pk = _peaks(blob, bx, by, bs)
        png = os.path.join(EVIDENCE_DIR, "f1_sweep_az%03d.png" % int(az))
        with open(png, "wb") as fh:
            fh.write(blob)
        crop = os.path.join(EVIDENCE_DIR, "f1_sweep_az%03d_head_x4.png" % int(az))
        try:
            G._write_magnified(blob, bx, by, bs, 4, crop)
        except Exception:
            crop = None
        # A PAIR is two peaks at a similar height, on opposite sides of the midline.
        mid = (bx + bx + bs) / 2.0
        pair = None
        for i in range(len(pk)):
            for j in range(i + 1, len(pk)):
                a, b = pk[i], pk[j]
                if abs(a[1] - b[1]) < 8:
                    continue
                if abs(a[2] - b[2]) > 14:
                    continue
                if (a[1] - mid) * (b[1] - mid) >= 0:
                    continue
                sep = abs(a[1] - b[1]) / ppc
                if not (5.0 <= sep <= 18.0):
                    continue
                if pair is None or (a[0] + b[0]) > (pair[0][0] + pair[1][0]):
                    pair = (a, b, sep)
        rec = {"az": az, "side": nose_side(angle_off_nose(rot[1], az)),
               "camera_world": [round(v, 1) for v in c], "px_per_cm": round(ppc, 4),
               "head_box": [bx, by, bs], "p50_255": st["p50_255"], "p98_255": st["p98_255"],
               "max_255": st["max_255"], "peaks": pk, "png": png, "crop_png": crop,
               "pair_found": bool(pair),
               "pair": ({"left": list(pair[0]), "right": list(pair[1]),
                         "separation_cm": round(pair[2], 2)} if pair else None)}
        sweep.append(rec)
        ptxt = "  ".join("(%.0f,%d)=%.0f" % (p[1], p[2], p[0]) for p in pk[:4])
        say("    az%03d %-5s headbox(%d,%d %d) p50=%6.2f p98=%6.2f max=%6.2f  peaks: %s%s"
            % (az, rec["side"], bx, by, bs, st["p50_255"], st["p98_255"], st["max_255"], ptxt,
               ("   *** PAIR sep=%.1f cm ***" % pair[2]) if pair else ""))
    RESULT["sweep"] = sweep

    with_pair = [s for s in sweep if s.get("pair_found")]
    if not with_pair:
        fail("no azimuth in %s produced a symmetric peak pair in the head box with the added "
             "light at 0.  There is no eye pair to place a 60x60 rect on, so criterion 1 cannot "
             "be honestly evaluated and objective #7's 'pixel-verified' claim is FALSE."
             % str([int(a) for a in SWEEP]))
    else:
        best = max(with_pair, key=lambda s: s["pair"]["left"][0] + s["pair"]["right"][0])
        say("")
        say("  BEST PAIR: az%.0f (%s), peaks %s and %s, %.2f cm apart"
            % (best["az"], best["side"], best["pair"]["left"], best["pair"]["right"],
               best["pair"]["separation_cm"]))
        RESULT["best_pair"] = best

    # --- (1) IS IT EMISSIVE?  Compare the same pixels at three light intensities. ------------
    # A diffuse surface tracks the light.  An emissive surface does not move at all.  This is the
    # same reasoning as the isolation pass, applied to two known coordinates instead of to a
    # statistic.
    banner("P6d EMISSIVE OR DIFFUSE -- the same two pixels at three light intensities")
    if with_pair:
        b2 = best
        cam2 = tuple(b2["camera_world"])
        xf2 = G.xf_at(cam2, (loc[0], loc[1], aim_z), HFOV_DEG)
        pts = [b2["pair"]["left"], b2["pair"]["right"]]
        scaling = []
        for cd in (0.0, 2000.0, 8000.0):
            if lit_comp is not None:
                try:
                    lit_comp.set_editor_property("intensity", cd)
                except Exception as exc:
                    warn("set intensity %s raised %s" % (cd, exc))
            yield from H.wait_seconds(1.3, " scaling %.0f" % cd)
            blob, _c, why = yield from G.capture_once(xf2)
            if blob is None:
                warn("scaling capture at %.0f cd failed: %s" % (cd, why))
                continue
            pw, ph, ch, rows = H.png_pixels(blob)
            read = []
            for v, xx, yy in pts:
                if 0 <= xx < pw and 0 <= yy < ph:
                    o = xx * ch
                    read.append(round((rows[yy][o] * 299.0 + rows[yy][o + 1] * 587.0
                                       + rows[yy][o + 2] * 114.0) / 1000.0, 2)
                                if ch >= 3 else round(float(rows[yy][o]), 2))
                else:
                    read.append(None)
            png = os.path.join(EVIDENCE_DIR, "f1_scale_%05dcd.png" % int(cd))
            with open(png, "wb") as fh:
                fh.write(blob)
            scaling.append({"cd": cd, "pixel_values": read, "png": png})
            say("    %7.0f cd -> left=%s right=%s" % (cd, read[0], read[1]))
        RESULT["light_scaling"] = {"az": b2["az"], "points": pts, "series": scaling}
        if len(scaling) >= 2:
            lo = scaling[0]["pixel_values"]
            hi = scaling[-1]["pixel_values"]
            moves = []
            for a, b in zip(lo, hi):
                if a is not None and b is not None:
                    moves.append(abs(b - a))
            if moves:
                say("    peak pixels moved by%s across a 0 -> %.0f cd change."
                    % (", ".join("%.1f" % m for m in moves), scaling[-1]["cd"]))
                if max(moves) < 12.0:
                    note("the peak pixels barely moved while the light changed by %.0f cd.  That "
                         "is emission, not reflection: the emissive chain IS reaching these pixels."
                         % scaling[-1]["cd"])
                else:
                    note("the peak pixels tracked the light.  That is a diffuse or specular "
                         "response, so brightness alone is NOT evidence of the emissive chain here.")

    # --- (2) DOES THE FLICKER MOVE THE PAIR?  The series on a rect between the two peaks. ----
    if with_pair:
        L, R = pts[0], pts[1]
        cx = int(round((L[1] + R[1]) / 2.0))
        cy = int(round((L[2] + R[2]) / 2.0))
        # WHY A 60x60 PATCH IS THE WRRECTANGLE FOR A 13.7 cm PAIR, MEASURED NOT ASSUMED.
        #
        # At az270 the frame is 6.63 px/cm (measured: this run's px_per_cm), so 13.72 cm of
        # separation is 91 px.  A 60x60 patch CANNOT hold a pair 91 px apart -- it can only ever
        # hold ONE eye plus 30 px of dark hood.  And the E4 spec's own words are "a 60x60 eye
        # patch (both eyes)", so a 60x60 that holds one eye is not the specified measurement.
        #
        # The prior lane's header reached exactly this conclusion by accident and then talked
        # itself out of it: it measured "~50 px apart, which does fit" and kept 60x60.  That
        # measurement was taken at the viewport's own FOV with the camera 150 cm out; the pair is
        # 91 px apart HERE, at 60 cm.  Distance moved the separation across the patch boundary,
        # and the patch was never re-derived when it did.
        #
        # So the pair is measured at its natural size -- one patch PER eye, each 60x60, because
        # the spec's 60x60 is a per-patch size and "(both eyes)" describes the subject -- and
        # ALSO as a single patch sized to hold both, so the choice is visible and not hidden in
        # a constant.  c1 is reported for each.  The 0.15-0.45 band is not touched.
        ppc2 = best["px_per_cm"]
        # The peaks are reported peak-FIRST then x, so L is the BRIGHTER one and may be the
        # RIGHT-hand peak in screen space.  Name them by SCREEN SIDE, not by which came first,
        # or the labels lie.  (An earlier revision called the brighter peak "EYE_L" while it sat
        # at the larger x -- i.e. screen-right.)  This must come BEFORE the dict that uses them.
        lft, rgt = (L, R) if L[1] <= R[1] else (R, L)
        _sep = int(math.ceil(abs(rgt[1] - lft[1])))
        # Clamp to what the frame can actually hold, and re-centre so the clamped patch still
        # covers BOTH peaks.  Without this the patch ran off the bottom of the frame at x=788
        # y=550 with size 163, and fast_patch raised IndexError on rows[y].
        both = max(EYE_PATCH, min(_sep + 2 * (EYE_PATCH // 2), _pw, _ph))
        both_y = max(0, min(_ph - both, cy - both // 2))
        both_x = max(0, min(_pw - both, min(lft[1], rgt[1]) - EYE_PATCH // 2))
        if both_x + both > _pw:
            both_x = _pw - both
        rects = {
            "EYE_SCR_L": {"x": max(0, min(_pw - EYE_PATCH, lft[1] - EYE_PATCH // 2)),
                          "y": max(0, min(_ph - EYE_PATCH, lft[2] - EYE_PATCH // 2)),
                          "size": EYE_PATCH,
                          "why": "60x60 centred on the peak at the SMALLER screen x (= screen "
                                 "left) at az%.0f" % best["az"]},
            "EYE_SCR_R": {"x": max(0, min(_pw - EYE_PATCH, rgt[1] - EYE_PATCH // 2)),
                          "y": max(0, min(_ph - EYE_PATCH, rgt[2] - EYE_PATCH // 2)),
                          "size": EYE_PATCH,
                          "why": "60x60 centred on the peak at the LARGER screen x (= screen "
                                 "right) at az%.0f" % best["az"]},
        }
        rects["BOTH"] = {"x": both_x, "y": both_y, "size": both,
                         "why": "one patch sized to hold BOTH peaks plus a 30 px margin: %d px "
                                "(%d px separation + 2x30), clamped to the frame if need be.  This "
                                "is the closest honest equivalent of the spec's '60x60 patch "
                                "(both eyes)' at this camera distance."
                                % (both, _sep)}
        say("")
        say("  PAIR at az%.0f: screen-left peak %s (val %.0f), screen-right peak %s (val %.0f),"
            % (best["az"], lft, lft[0], rgt, rgt[0]))
        say("          %.2f cm apart = %d px at %.3f px/cm."
            % (best["pair"]["separation_cm"], _sep, ppc2))
        say("  A 60x60 patch is %.0f px across and the pair is %.0f px apart, so a 60x60 CANNOT "
            "hold both." % (EYE_PATCH, _sep))
        say("  Reporting three rects so the choice is auditable:")
        for k, v in rects.items():
            say("    %-6s x=%4d y=%4d %3dx%-3d  %s" % (k, v["x"], v["y"], v["size"], v["size"],
                                                      v["why"]))
        RESULT["pair_rect"] = rects
        if lit_comp is not None:
            try:
                lit_comp.set_editor_property("intensity", light_report.get("chosen_cd") or 1500.0)
                yield from H.wait_seconds(1.2, " series-light")
            except Exception:
                pass
        all_e4 = {}
        for key in ("EYE_SCR_L", "EYE_SCR_R", "BOTH"):
            e4 = yield from run_series(rects[key], xf2, (loc[0], loc[1], aim_z), key)
            if e4:
                all_e4[key] = e4
        RESULT["e4_by_rect"] = all_e4
        say("")
        banner("E4 SUMMARY ACROSS ALL THREE RECTS -- thresholds unchanged")
        say("  %-6s %-9s %-6s %-9s %-6s" % ("rect", "c1", "verdict", "c4", "verdict"))
        for key in ("EYE_SCR_L", "EYE_SCR_R", "BOTH"):
            e = all_e4.get(key)
            if not e:
                continue
            say("  %-6s %-9s %-6s %-9s %-6s"
                % (key, e["c1"]["value"], e["c1"]["verdict"], e["c4"]["value"],
                   e["c4"]["verdict"]))
        if all_e4:
            npass = sum(1 for e in all_e4.values() if e["c1"]["verdict"] == "PASS")
            say("  c1 passes on %d of %d rects.  0.15-0.45 stands; it was not widened."
                % (npass, len(all_e4)))

    # --- tear the temporary light down ------------------------------------------------------
    # The level is never saved by this script, but an autosave-on-exit would still put a 1200 cd
    # PointLight into L_ParkNight.  Destroying it is cheaper than arguing about it later.
    if lit_actor is not None:
        try:
            eas = H.U.get_editor_subsystem(H.U.EditorActorSubsystem)
            destroyed = eas.destroy_actor(lit_actor)
            say("")
            say("  temporary PointLight destroyed: %s" % destroyed)
            RESULT["light"]["destroyed"] = str(destroyed)
        except Exception as exc:
            warn("could not destroy the temporary PointLight (%s: %s).  The level is still never "
                 "saved by this script, but do not let the editor autosave this map."
                 % (type(exc).__name__, exc))

    # --- verdict ---------------------------------------------------------------------------
    banner("P7 VERDICT")
    gate_side = nose_side(off_gate)
    fork = None
    if ring:
        any_front = [r for r in ring if r.get("side") == "FRONT" and r.get("png")]
        say("  the gate measured from: %s (az=%.0f, %.1f deg off the nose)"
            % (gate_side, gate_az, off_gate))
        say("  the front of the face is az=0, %.0f deg from the gate's own pose."
            % abs(off_gate))
        fork = ("A -- INSTRUMENT" if any_front
                else "B -- CONTENT/ANIMATION (no FRONT view was obtained)")
    RESULT["fork"] = fork
    say("  FORK: %s" % fork)
    RESULT["verdict"] = {
        "fork": fork,
        "gate_camera_side": gate_side,
        "gate_angle_off_nose_deg": round(off_gate, 1),
        "front_azimuth": 0.0,
        "mesh_path": (ident or {}).get("mesh_path"),
        "eye_bones": (ident or {}).get("eye_bones"),
        "emissive_default": RESULT["material"].get("EyeEmissive_default"),
        "sampling_reachable": RESULT["sampling"].get("reachable"),
        "e4": RESULT.get("e4"),
    }
    for k, v in RESULT["verdict"].items():
        if k != "e4":
            say("  %-28s %s" % (k, v))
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
    banner("CAPABILITY REPORT")
    caps = dict(RESULT["capabilities"])
    caps.update(H.CAPS)
    for k in sorted(caps):
        say("  %-36s %s" % (k, caps[k] if isinstance(caps[k], str) else repr(caps[k])))
    say("")
    say("RESULT JSON -> %s" % RESULT_JSON)
    if RESULT["failures"]:
        say("")
        say("*** %d FAILURE(S) -- recorded in the JSON, not swallowed. ***" % len(RESULT["failures"]))


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="Settle the A/B fork on the emissive-eye claim.")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args, unknown = ap.parse_known_args(argv)
    if unknown:
        say("ignoring %d unrecognised argument(s): %s" % (len(unknown), " ".join(unknown[:4])))
    H.say = say
    H.warn = warn
    H.note = note
    H.fail = fail
    H.banner = banner
    RESULT["mode"] = MODE
    RESULT["started_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    RESULT["_t0"] = time.time()
    return run(args, RESULT["_t0"])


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
                dump()
                return code
            H.drive(_wrapped(), "eyes_face_truth_f1")
        else:
            dump()
            sys.exit(_ret)
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        dump()
        sys.exit(2)