#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""rebuild_physics_v2.py -- author GN_Grandpa_v43's PhysicsAsset to the design.

Design of record : E:/GNight/_staging/roadmap/design_physicsasset.md
                   (sections 2.2, 2.3, 3, 4 -- read it before editing this file)
Operator runbook : E:/GNight/_staging/roadmap/unitsfix_physics_runbook.md
Suite of record  : E:/GNight/_staging/testrun_w9_final2_nullrhi.log.copy (287/286/1)

WHAT THIS SCRIPT DOES (and the exact contract it implements)
------------------------------------------------------------
1. Measures the mesh in its own process -- 2 * GetBounds().BoxExtent.Z -- and
   derives S = capsule_height / mesh_height, the same expression the game uses
   (GNThreat.cpp:1280-1285). It never inherits 1.077722 from a document: it
   recomputes it and FAILS LOUDLY if the value drifts more than 0.001 from the
   value the table below was derived for (design risk 4: space drift).
2. Creates the physics asset exactly ONCE, with
       unreal.SkeletalMeshEditorSubsystem.create_physics_asset(mesh, True, 0)
   and refuses -- rc=3, nothing written -- if the target asset already has
   more than 2 bodies. A second generation pass over a populated asset does not
   refresh what it already has: FPhysicsAssetUtils::CreateNewBody returns the
   existing body for a known bone (PhysicsAssetUtils.cpp:1664-1668) while
   CreateNewConstraint appends a new joint every time (:1648). That is why the
   pre-check exists and why the constraint count is gated before any reshape.
3. Reshapes the 17 required QAP bodies (plus `neck` if the generator produced
   it) from the table below, emptying the two generated feet. It uses the
   WHOLE-STRUCT agg_geom write -- not a mutation of an element fetched from
   body.agg_geom, which is a copy and never reaches the asset (the 2026-09-28
   failure: "radius wrote 8.500 reads 3.000", physics_apply_report.json).
   The generator's per-element Center and Rotation are kept: FKSphylElem's axis
   is its own +Z (SphylElem.h:28-40) and the generator solved that axis from
   the mesh vertices; forcing a frame assumes the bone frame equals the
   element frame, which the measured bone matrix does not license.
4. Verifies BEFORE saving, saves the PhysicsAsset, and (when --save-mesh is on,
   the default) saves the v43 mesh so the new asset is linked on disk. The mesh
   save is the only write to GN_Grandpa_v43.uasset and it is guarded: the mesh
   clothing-asset count is read before and after, and the mesh is NOT saved if
   it changed (design V4.1: the E1 cloth repair must survive).
5. A second process re-reads everything from disk: --mode=readback prints body
   and constraint counts and every body's radius/length, compares them to the
   table (tolerance --tol-cm, default 0.10) and refuses to pass if the mesh is
   not linked to the new asset.

MODES
-----
  auto      default. If the target asset exists with >2 bodies -> readback
            gate (nothing written). Otherwise -> the write path. A single
            command is therefore safe to run twice: run 1 writes, run 2 is the
            fresh-process read-back gate.
  probe     read-only. Prints mesh height/S, the existing asset's bodies and
            constraints, and writes physicsasset_probe.json. Never writes an
            asset.
  write     forces the write path. REFUSES (rc=3) if the target asset already
            has >2 bodies.
  readback  forces the fresh-process gate. Never writes an asset.

ARGS (all optional; argv "--key=value", env GN_PHYSICS_<KEY>, else DEFAULT).
The editor does not always forward argv into a `py` ExecCmd -- every effective
value and its source is printed in BEGIN, so a silently-defaulted mode is
visible on line one, never inferred later.

EXIT / MARKERS
--------------
Every line starts with "[rebuild_physics_v2]". The run ends with
    [rebuild_physics_v2] RESULT rc=<n> <STATUS>
    [rebuild_physics_v2] DONE
and raises SystemExit(rc). A wrapper must grep RESULT/DONE in the -abslog; the
editor's own process exit code is not the gate.

NOT DONE HERE (deliberately; see the runbook's LATER section)
  * no Config/ edit (the GN_Endoskeleton profile block)
  * no Source/ edit (ApplyEndoskeletonCollision + the collision tests)
  * no build, no PIE, no suite run
  * no deletion of an existing asset, ever

NOTE: `import unreal` is deferred into _unreal() so this file can be checked
with `python -m py_compile` outside the editor. Do not move it to module level.
"""

import json
import os
import sys

PREFIX = "[rebuild_physics_v2]"

# ---------------------------------------------------------------------------
# DEFAULTS -- every one of these is overridable by --key=value or GN_PHYSICS_*.
# The mesh/asset pair is the v43 pair the design is written for.
# ---------------------------------------------------------------------------
DEFAULTS = {
    "mode": "auto",
    "mesh": "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43",
    "asset": "/Game/GN_Character/GN_Grandpa_v43_PhysicsAsset",
    "capsule_height_cm": 196.0,
    "save_mesh": True,
    "backup_dir": r"E:\GNight\_staging\roadmap\backup_physicsasset",
    "probe_out": r"E:\GNight\_staging\roadmap\physicsasset_probe.json",
    "tol_cm": 0.10,
}

VALID_MODES = ("auto", "probe", "write", "readback")

# ---------------------------------------------------------------------------
# THE TABLE -- design section 2.2. R177/L177 are the 177 cm world basis the
# table was authored on (_staging/blender/out/physics_table_24.md); the asset
# columns are R177 * (181.865133 / 177) = R177 * 1.027486, i.e. R_world / S
# for S = 196 / 181.865133. All values in cm. Element axis is bone-local +Z;
# Length is the CYLINDER length, total height = Length + 2 * Radius.
#
# `neck` is OPTIONAL: the generator welds it into its parent because its merged
# vertex span is below FPhysAssetCreateParams::MinBoneSize = 20
# (PhysicsAssetUtils.cpp:329-331). If it IS generated it is shaped like the
# rest; if not, Phase-1 acceptance is the 17 required QAP bodies.
# ---------------------------------------------------------------------------
QAP_TABLE = [
    # bone          R177    L177    R_asset  L_asset
    ("pelvis",       8.50,   0.00,   8.734,   0.000),
    ("spine_01",     7.00,   5.12,   7.192,   5.261),
    ("spine_02",     7.00,   5.12,   7.192,   5.261),
    ("spine_03",     7.00,   3.04,   7.192,   3.124),
    ("neck",         6.00,   1.05,   6.165,   1.079),   # optional body
    ("head",         8.00,   9.09,   8.220,   9.340),
    ("clavicle_L",   3.50,  12.25,   3.596,  12.587),
    ("upperarm_L",   3.20,  26.68,   3.288,  27.413),
    ("forearm_L",    2.80,  25.51,   2.877,  26.211),
    ("hand_L",       2.60,   9.86,   2.671,  10.131),
    ("thigh_L",      3.80,  36.42,   3.904,  37.421),
    ("shin_L",       3.20,  38.61,   3.288,  39.671),
    ("clavicle_R",   3.50,  12.25,   3.596,  12.587),
    ("upperarm_R",   3.20,  26.68,   3.288,  27.413),
    ("forearm_R",    2.80,  25.51,   2.877,  26.211),
    ("hand_R",       2.60,   9.86,   2.671,  10.131),
    ("thigh_R",      3.80,  36.42,   3.904,  37.421),
    ("shin_R",       3.20,  38.61,   3.288,  39.671),
]
QAP_SPEC = {row[0]: {"r177": row[1], "l177": row[2], "r": row[3], "l": row[4]}
            for row in QAP_TABLE}
QAP_ORDER = [row[0] for row in QAP_TABLE]
OPTIONAL_BONES = ("neck",)
REQUIRED_QAP = [b for b in QAP_ORDER if b not in OPTIONAL_BONES]     # 17
NC_FEET = ("foot_L", "foot_R")   # generated, then emptied (design 2.3/3.4)
NC_ALL = ("root", "jaw", "fingers_L", "fingers_R") + NC_FEET         # never bodies

BACKUP_FILES = ("GN_Grandpa_v43.uasset", "GN_Grandpa_PhysicsAsset.uasset")

TABLE_S = 1.077722              # 196 / 181.865133, design section 2.2
TABLE_MESH_HEIGHT_CM = 181.865133
S_DRIFT_TOL = 0.001

AGG_KEYS = ("sphyl_elems", "box_elems", "sphere_elems", "convex_elems",
            "tapered_capsule_elems", "level_set_elems")

_U = None
UNREAD = object()


# ---------------------------------------------------------------------------
# plumbing: deferred unreal, logging, argument parsing
# ---------------------------------------------------------------------------
def _unreal():
    """Import unreal on first use. Kept out of module scope on purpose."""
    global _U
    if _U is None:
        import unreal  # noqa: PLC0415 -- deferred so py_compile works
        _U = unreal
    return _U


def emit(msg):
    line = "%s %s" % (PREFIX, msg)
    try:
        print(line)
    except Exception:
        pass
    try:
        _unreal().log(line)
    except Exception:
        pass


def warn(msg):
    line = "%s %s" % (PREFIX, msg)
    try:
        print(line)
    except Exception:
        pass
    try:
        _unreal().log_warning(line)
    except Exception:
        pass


def error(msg):
    line = "%s %s" % (PREFIX, msg)
    try:
        print(line)
    except Exception:
        pass
    try:
        _unreal().log_error(line)
    except Exception:
        pass


def finish(rc, status, extra=""):
    """Final marker + SystemExit. rc must be nonzero on any failure."""
    tail = (" " + extra) if extra else ""
    emit("RESULT rc=%d %s%s" % (rc, status, tail))
    emit("DONE")
    raise SystemExit(rc)


def _coerce(key, raw):
    if key in ("capsule_height_cm", "tol_cm"):
        return float(raw)
    if key == "save_mesh":
        return str(raw).strip().lower() in ("1", "true", "yes", "on")
    return str(raw)


def parse_args(argv):
    opts = dict(DEFAULTS)
    src = {k: "DEFAULT" for k in DEFAULTS}
    toks = list(argv or [])
    i = 0
    while i < len(toks):
        tok = toks[i]
        if tok == "--":
            i += 1
            continue
        if tok.startswith("--"):
            body = tok[2:]
            if "=" in body:
                key, raw = body.split("=", 1)
            else:
                key = body
                if i + 1 < len(toks) and not toks[i + 1].startswith("--"):
                    raw = toks[i + 1]
                    i += 1
                else:
                    raw = ""
            key = key.strip().replace("-", "_")
            if key in opts:
                try:
                    opts[key] = _coerce(key, raw)
                    src[key] = "argv"
                except Exception as exc:      # noqa: BLE001
                    warn("ARGS bad value --%s=%r (%s); keeping %r"
                         % (key, raw, exc, opts[key]))
            else:
                warn("ARGS unknown option --%s ignored" % key)
        i += 1
    for key in opts:
        if src[key] != "DEFAULT":
            continue
        env = os.environ.get("GN_PHYSICS_" + key.upper())
        if env:
            try:
                opts[key] = _coerce(key, env)
                src[key] = "env"
            except Exception as exc:          # noqa: BLE001
                warn("ARGS bad env GN_PHYSICS_%s=%r (%s)"
                     % (key.upper(), env, exc))
    return opts, src


# ---------------------------------------------------------------------------
# reading uobject data without guessing
# ---------------------------------------------------------------------------
def read_prop(obj, name):
    """(value, how) or (UNREAD, why). Attribute first (the 5.9 path), then
    get_editor_property. Never raises, never returns a false zero."""
    if obj is None:
        return UNREAD, "object is None"
    try:
        return getattr(obj, name), "attr"
    except Exception as exc_attr:             # noqa: BLE001
        try:
            return obj.get_editor_property(name), "get_editor_property"
        except Exception as exc_gep:          # noqa: BLE001
            return UNREAD, ("unreadable (attr: %s; get_editor_property: %s)"
                            % (exc_attr, exc_gep))


def as_list(value):
    if value is None:
        return []
    try:
        return list(value)
    except TypeError:
        return []


def ptr_of(obj):
    if obj is None:
        return None
    try:
        return str(obj.get_path_name())
    except Exception:                          # noqa: BLE001
        return None


def pkg_path(path):
    """'/Game/X/Y.Y' -> '/Game/X/Y' (case preserved, for asset-library calls)."""
    if not path:
        return ""
    return str(path).split(".")[0].rstrip("/")


def package_of(path):
    """Lowercased package path, for comparisons only."""
    return pkg_path(path).lower()


def fmt_vec(value):
    if value is UNREAD or value is None:
        return "?"
    try:
        return "(%.3f,%.3f,%.3f)" % (float(value.x), float(value.y), float(value.z))
    except Exception:                          # noqa: BLE001
        return "?"


def fmt_rot(value):
    if value is UNREAD or value is None:
        return "?"
    try:
        return "(p=%.3f,y=%.3f,r=%.3f)" % (
            float(getattr(value, "pitch", 0.0)),
            float(getattr(value, "yaw", 0.0)),
            float(getattr(value, "roll", 0.0)))
    except Exception:                          # noqa: BLE001
        return "?"


def enum_key(value):
    """CollisionEnabled.QUERY_AND_PHYSICS -> QUERYANDPHYSICS (robust to the
    enum wrapper's exact repr, which UE Python does not guarantee)."""
    if value is UNREAD or value is None:
        return ""
    text = str(value).upper().split(".")[-1]
    for junk in (" ", "_", "-"):
        text = text.replace(junk, "")
    return text


def is_qap_enum(value):
    return enum_key(value) in ("QUERYANDPHYSICS", "QUERYANDPHYSIC")


def is_nc_enum(value):
    return enum_key(value) == "NOCOLLISION"


def resolve_enum(enum_name, candidates):
    u = _unreal()
    enum = getattr(u, enum_name, None)
    if enum is None:
        return None, "unreal.%s does not exist in this editor" % enum_name
    for cand in candidates:
        if hasattr(enum, cand):
            return getattr(enum, cand), cand
    real = [n for n in dir(enum) if not n.startswith("_")]
    return None, "none of %s on unreal.%s; members=%s" % (candidates, enum_name, real)


# ---------------------------------------------------------------------------
# mesh / cloth
# ---------------------------------------------------------------------------
def mesh_height_cm(mesh):
    """2 * BoxExtent.Z -- the exact expression GNThreat.cpp:1280-1281 uses."""
    try:
        bounds = mesh.get_bounds()
    except Exception as exc:                   # noqa: BLE001
        return None, "mesh.get_bounds() raised: %s" % exc
    extent, how = read_prop(bounds, "box_extent")
    if extent is UNREAD:
        return None, "BoxSphereBounds.box_extent %s" % how
    try:
        return 2.0 * float(extent.z), "ok"
    except Exception as exc:                   # noqa: BLE001
        return None, "box_extent.z unreadable: %s" % exc


def cloth_count(mesh):
    """len(mesh.mesh_clothing_assets) or None when the instrument is broken.
    None is NOT zero -- design V4.1 must be able to tell them apart."""
    try:
        arr = mesh.get_editor_property("mesh_clothing_assets")
    except Exception as exc:                   # noqa: BLE001
        warn("MESH mesh_clothing_assets unreadable: %s" % exc)
        return None
    try:
        return len(arr) if arr else 0
    except Exception as exc:                   # noqa: BLE001
        warn("MESH mesh_clothing_assets not sized: %s" % exc)
        return None


def mesh_physics_ptr(mesh):
    value, how = read_prop(mesh, "physics_asset")
    if value is UNREAD:
        warn("MESH physics_asset %s" % how)
        return None
    return ptr_of(value) if value is not None else None


# ---------------------------------------------------------------------------
# asset reading
# ---------------------------------------------------------------------------
def body_bone(bs):
    value, how = read_prop(bs, "bone_name")
    if value is UNREAD:
        return None, how
    return str(value), "ok"


def agg_arrays(bs):
    """All six element arrays as lists, or (None, why)."""
    geom, how = read_prop(bs, "agg_geom")
    if geom is UNREAD:
        return None, "agg_geom %s" % how
    out = {}
    for key in AGG_KEYS:
        arr, how2 = read_prop(geom, key)
        if arr is UNREAD:
            return None, "agg_geom.%s %s" % (key, how2)
        out[key] = as_list(arr)
    return out, "ok"


def body_collision(bs):
    di, how = read_prop(bs, "default_instance")
    if di is UNREAD:
        return UNREAD, "default_instance %s" % how
    value, how2 = read_prop(di, "collision_enabled")
    return value, how2


def read_constraints(pa):
    value, how = read_prop(pa, "constraint_setup")
    if value is UNREAD:
        return None, "constraint_setup %s" % how
    return as_list(value), how


def constraint_joint_names(constraints):
    names = []
    for con in constraints:
        di, _how = read_prop(con, "default_instance")
        if di is UNREAD:
            names.append("?")
            continue
        jn, _how2 = read_prop(di, "joint_name")
        names.append(str(jn) if jn is not UNREAD else "?")
    return names


def collect(pa):
    """Read the whole asset once. Returns (info, None) or (None, why)."""
    setups, how = read_prop(pa, "skeletal_body_setups")
    if setups is UNREAD:
        return None, "skeletal_body_setups %s" % how
    setups = as_list(setups)
    constraints, howc = read_constraints(pa)
    if constraints is None:
        return None, howc
    bodies = []
    for bs in setups:
        bone, hb = body_bone(bs)
        if bone is None:
            return None, "bone_name %s" % hb
        arr, ha = agg_arrays(bs)
        if arr is None:
            return None, "%s: %s" % (bone, ha)
        sphyl = None
        first = arr["sphyl_elems"][0] if arr["sphyl_elems"] else None
        if first is not None:
            rad, _ = read_prop(first, "radius")
            length, _ = read_prop(first, "length")
            center, _ = read_prop(first, "center")
            rot, _ = read_prop(first, "rotation")
            ctm, _ = read_prop(first, "contribute_to_mass")
            sphyl = {
                "radius": float(rad) if rad is not UNREAD and rad is not None else None,
                "length": float(length) if length is not UNREAD and length is not None else None,
                "center": fmt_vec(center),
                "rotation": fmt_rot(rot),
                "contribute": bool(ctm) if ctm is not UNREAD and ctm is not None else None,
            }
        ce, _hce = body_collision(bs)
        bodies.append({
            "bone": bone,
            "kinds": {k: len(v) for k, v in arr.items() if v},
            "shape_count": sum(len(v) for v in arr.values()),
            "sphyl": sphyl,
            "collision": ce if ce is not UNREAD else "UNREADABLE",
        })
    return {"bodies": bodies, "constraints": constraints}, None


# ---------------------------------------------------------------------------
# table comparison -- shared by in-process verify and fresh-process readback
# ---------------------------------------------------------------------------
def roster_check(names):
    have = set(names)
    missing = [b for b in REQUIRED_QAP if b not in have]
    missing += [b for b in NC_FEET if b not in have]
    extras = sorted(have - set(QAP_ORDER) - set(NC_FEET) - set(NC_ALL))
    return missing, extras


def say_shape(bone, entry, tol, label, fails):
    """One machine-greppable line per body + append failures."""
    if bone in QAP_SPEC:
        exp_r = QAP_SPEC[bone]["r"]
        exp_l = QAP_SPEC[bone]["l"]
        s = entry["sphyl"]
        if s is None or s["radius"] is None or s["length"] is None:
            fails.append("%s: no readable sphyl" % bone)
            emit("%s bone=%s shapes=%d sphyl=UNREADABLE FAIL" % (label, bone, entry["shape_count"]))
            return
        dr = abs(s["radius"] - exp_r)
        dl = abs(s["length"] - exp_l)
        coll_ok = is_qap_enum(entry["collision"])
        ok = (dr <= tol and dl <= tol and entry["shape_count"] == 1 and coll_ok)
        if not ok:
            why = []
            if entry["shape_count"] != 1:
                why.append("shapes=%d" % entry["shape_count"])
            if dr > tol:
                why.append("dR>%.3f" % tol)
            if dl > tol:
                why.append("dL>%.3f" % tol)
            if not coll_ok:
                why.append("collision=%s" % entry["collision"])
            fails.append("%s: %s" % (bone, ",".join(why)))
        emit("%s bone=%s shapes=%d R=%.4f L=%.4f expR=%.4f expL=%.4f "
             "dR=%.4f dL=%.4f coll=%s %s"
             % (label, bone, entry["shape_count"], s["radius"], s["length"],
                exp_r, exp_l, dr, dl, entry["collision"], "PASS" if ok else "FAIL"))
        return
    if bone in NC_FEET:
        ok = (entry["shape_count"] == 0 and is_nc_enum(entry["collision"]))
        if not ok:
            fails.append("%s: shapes=%d collision=%s (must be 0 / NoCollision)"
                         % (bone, entry["shape_count"], entry["collision"]))
        emit("%s bone=%s shapes=%d collision=%s %s"
             % (label, bone, entry["shape_count"], entry["collision"],
                "PASS" if ok else "FAIL"))
        return
    fails.append("%s: body is in no design list" % bone)
    emit("%s bone=%s UNEXPECTED FAIL" % (label, bone))


def verify_collected(info, tol, label):
    """Prints one line per body, returns (failures, counts)."""
    fails = []
    bodies = info["bodies"]
    names = [b["bone"] for b in bodies]
    by_name = {b["bone"]: b for b in bodies}

    missing, extras = roster_check(names)
    for bone in missing:
        fails.append("required body missing: %s" % bone)
    for bone in extras:
        fails.append("unexpected body: %s" % bone)

    for bone in QAP_ORDER:
        if bone in by_name:
            say_shape(bone, by_name[bone], tol, label, fails)
    for bone in NC_FEET:
        if bone in by_name:
            say_shape(bone, by_name[bone], tol, label, fails)
    for entry in bodies:
        if entry["bone"] not in QAP_SPEC and entry["bone"] not in NC_FEET:
            say_shape(entry["bone"], entry, tol, label, fails)

    cons = info["constraints"]
    if len(cons) == len(bodies) - 1:
        emit("%s constraints=%d bodies=%d gate=%d PASS"
             % (label, len(cons), len(bodies), len(bodies) - 1))
    else:
        fails.append("constraints=%d, expected bodies-1=%d"
                     % (len(cons), len(bodies) - 1))
        emit("%s constraints=%d bodies=%d gate=%d FAIL"
             % (label, len(cons), len(bodies), len(bodies) - 1))

    joints = constraint_joint_names(cons)
    readable = [j for j in joints if j != "?"]
    if readable:
        bad_joints = [j for j in readable if j not in set(names)]
        # Reported, not gated: this script's contract gates the COUNT (design
        # V1's C++ test owns the joint-name assertion). A '?' or an engine-side
        # NAME_None must not abort a correct write on a Python-side guess.
        emit("%s constraint_joints=%s%s"
             % (label, ",".join(readable),
                "" if not bad_joints else " WARN_unknown=%s" % ",".join(bad_joints)))

    counts = {
        "bodies": len(bodies),
        "constraints": len(cons),
        "qap": sum(1 for b in bodies if b["bone"] in QAP_SPEC),
        "nc": sum(1 for b in bodies if b["bone"] in NC_FEET),
        "neck": ("present" if "neck" in by_name else "absent"),
    }
    return fails, counts


# ---------------------------------------------------------------------------
# writing
# ---------------------------------------------------------------------------
def set_collision_enabled(bs, value):
    """Whole-struct write of DefaultInstance after mutating the copy.

    Mutating a struct returned by a property never reaches the asset (the same
    copy semantics that killed the radius write). Writing the whole struct back
    is the safe form; the in-place mutation is kept as a fallback for the case
    where the engine refuses the struct assignment. Returns (ok, how).
    """
    di, how = read_prop(bs, "default_instance")
    if di is UNREAD:
        return False, "default_instance %s" % how
    try:
        di.set_editor_property("collision_enabled", value)
    except Exception as exc:                   # noqa: BLE001
        return False, "collision_enabled write on the copy: %s" % exc
    try:
        bs.set_editor_property("default_instance", di)
        return True, "whole-struct"
    except Exception as exc:                   # noqa: BLE001
        return True, "in-place-only (whole-struct write failed: %s)" % exc


def write_qap_body(bs, bone, spec, CTF, CE_QAP):
    """The whole-agg_geom write pattern, design section 3.4."""
    u = _unreal()
    arr, why = agg_arrays(bs)
    if arr is None:
        return False, "cannot read current agg_geom: %s" % why
    sphyls = arr["sphyl_elems"]
    if len(sphyls) != 1:
        return False, ("expected exactly 1 generated sphyl, found %d (kinds=%s); "
                       "the table is sphyl-only and a hand-built element would "
                       "lose the generator's Rotation"
                       % (len(sphyls), {k: len(v) for k, v in arr.items() if v}))
    src = sphyls[0]
    center, hc = read_prop(src, "center")
    rot, hr = read_prop(src, "rotation")
    if center is UNREAD or rot is UNREAD:
        return False, "generated element frame unreadable (%s / %s)" % (hc, hr)

    elem = u.KSphylElem()
    elem.set_editor_property("name", bone)
    elem.set_editor_property("center", center)      # keep the generator's fit
    elem.set_editor_property("rotation", rot)       # keep the solved bone axis
    elem.set_editor_property("radius", spec["r"])
    elem.set_editor_property("length", spec["l"])
    elem.set_editor_property("contribute_to_mass", True)

    geom = u.KAggregateGeom()
    for key in AGG_KEYS:
        geom.set_editor_property(key, [])
    geom.set_editor_property("sphyl_elems", [elem])

    try:
        bs.set_editor_property("agg_geom", geom)
    except Exception as exc:                   # noqa: BLE001
        return False, "agg_geom whole-struct write raised: %s" % exc
    try:
        bs.set_editor_property("collision_trace_flag", CTF)
    except Exception as exc:                   # noqa: BLE001
        return False, "collision_trace_flag write raised: %s" % exc
    ok, how = set_collision_enabled(bs, CE_QAP)
    if not ok:
        return False, "collision_enabled: %s" % how
    return True, how


def empty_nc_body(bs, bone, CE_NC):
    """Feet: empty the geometry AND set the flag (design 2.5 item 1).

    `agg_geom.empty_elements()` is what the design names; the whole-struct
    empty assignment is added because an element fetched from a property is a
    copy. Both are attempted and the note records which ones ran.
    """
    u = _unreal()
    notes = []
    try:
        bs.agg_geom.empty_elements()
        notes.append("empty_elements() ok")
    except Exception as exc:                   # noqa: BLE001
        notes.append("empty_elements() failed: %s" % exc)
    geom = u.KAggregateGeom()
    for key in AGG_KEYS:
        geom.set_editor_property(key, [])
    try:
        bs.set_editor_property("agg_geom", geom)
    except Exception as exc:                   # noqa: BLE001
        return False, "agg_geom empty whole-struct write raised: %s" % exc
    ok, how = set_collision_enabled(bs, CE_NC)
    if not ok:
        return False, "collision_enabled: %s" % how
    emit("EMPTY bone=%s shapes=0 collision=NoCollision via=%s; %s"
         % (bone, how, "; ".join(notes)))
    return True, how


# ---------------------------------------------------------------------------
# receipt json (design 3.2 / 8)
# ---------------------------------------------------------------------------
def write_probe_json(opts, payload):
    path = opts["probe_out"]
    try:
        parent = os.path.dirname(path)
        if parent and not os.path.isdir(parent):
            os.makedirs(parent)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=1, default=str)
        emit("PROBE_JSON written=%s" % path)
    except Exception as exc:                   # noqa: BLE001
        error("PROBE_JSON could not write %s: %s" % (path, exc))


def probe_payload(opts, src, mesh_height, s_value, info, extra=None):
    payload = {
        "script": "rebuild_physics_v2.py",
        "mode": opts["mode"],
        "mode_source": src.get("mode"),
        "mesh": opts["mesh"],
        "asset": opts["asset"],
        "capsule_height_cm": opts["capsule_height_cm"],
        "mesh_height_cm": None if mesh_height is None else round(mesh_height, 6),
        "S": None if s_value is None else round(s_value, 6),
        "table_S": TABLE_S,
        "table_mesh_height_cm": TABLE_MESH_HEIGHT_CM,
        "s_drift_tol": S_DRIFT_TOL,
        "table": [
            {"bone": row[0], "R177": row[1], "L177": row[2],
             "R_asset": row[3], "L_asset": row[4]}
            for row in QAP_TABLE
        ],
    }
    if info is not None:
        payload["bodies"] = info["bodies"]
        payload["constraints"] = len(info["constraints"])
        payload["constraint_joints"] = constraint_joint_names(info["constraints"])
    if extra:
        payload.update(extra)
    return payload


# ---------------------------------------------------------------------------
# phases
# ---------------------------------------------------------------------------
def s_gate(mesh_height, s_value, capsule_cm):
    """Returns (ok, message). Design 3.2: stop if S drifted."""
    if mesh_height is None or s_value is None:
        emit("MESH height=UNREADABLE capsule=%.3f S=UNREADABLE FAIL" % capsule_cm)
        return False, "mesh bounds unreadable; cannot derive S"
    drift = abs(s_value - TABLE_S)
    ok = drift <= S_DRIFT_TOL
    emit("MESH height=%.6f cm capsule=%.3f S=%.6f table_S=%.6f drift=%.6f %s"
         % (mesh_height, capsule_cm, s_value, TABLE_S, drift, "PASS" if ok else "FAIL"))
    if not ok:
        return False, ("S %.6f differs from the table's %.6f by more than %.4f. "
                       "STOP: every R_asset in the table is R_world/S. Re-derive "
                       "R_asset = R177 * mesh_height / 177 before authoring. "
                       "Nothing was written." % (s_value, TABLE_S, S_DRIFT_TOL))
    return True, ""


def run_probe(opts, src, mesh):
    u = _unreal()
    height, why = mesh_height_cm(mesh)
    s_value = (opts["capsule_height_cm"] / height) if height else None
    emit("PHASE PROBE (read-only)")
    ok, why_s = s_gate(height, s_value, opts["capsule_height_cm"])
    info = None
    exists = u.EditorAssetLibrary.does_asset_exist(pkg_path(opts["asset"]))
    if exists:
        pa = u.load_asset(opts["asset"])
        if pa is None:
            error("PROBE asset exists but load_asset returned None: %s" % opts["asset"])
            return 4
        info, why_c = collect(pa)
        if info is None:
            error("PROBE %s" % why_c)
            return 4
        fails, counts = verify_collected(info, opts["tol_cm"], "PROBE")
        emit("PROBE SUMMARY bodies=%d constraints=%d qap=%d nc=%d neck=%s fails=%d"
             % (counts["bodies"], counts["constraints"], counts["qap"],
                counts["nc"], counts["neck"], len(fails)))
    else:
        emit("PROBE asset_exists=0 expected=%s" % opts["asset"])
    write_probe_json(opts, probe_payload(opts, src, height, s_value, info))
    if not ok:
        return 4
    return 0


def run_readback(opts, src, mesh):
    u = _unreal()
    height, _why = mesh_height_cm(mesh)
    s_value = (opts["capsule_height_cm"] / height) if height else None
    emit("PHASE READBACK (fresh process, no writes)")
    ok, why_s = s_gate(height, s_value, opts["capsule_height_cm"])
    fails_all = []
    if not ok:
        fails_all.append(why_s)

    if not u.EditorAssetLibrary.does_asset_exist(pkg_path(opts["asset"])):
        error("READBACK asset does not exist: %s" % opts["asset"])
        return 2
    pa = u.load_asset(opts["asset"])
    if pa is None:
        error("READBACK load_asset returned None: %s" % opts["asset"])
        return 4
    info, why_c = collect(pa)
    if info is None:
        error("READBACK %s" % why_c)
        return 4

    fails, counts = verify_collected(info, opts["tol_cm"], "READBACK")
    fails_all.extend(fails)

    link = mesh_physics_ptr(mesh)
    linked = package_of(link) == package_of(opts["asset"])
    emit("READBACK mesh_link=%s expected=%s %s"
         % (link, opts["asset"], "PASS" if linked else "FAIL"))
    if not linked:
        fails_all.append("mesh.physics_asset is %s, expected %s"
                         % (link, opts["asset"]))

    cloth = cloth_count(mesh)
    emit("READBACK mesh_clothing_assets=%s" % ("UNREADABLE" if cloth is None else cloth))

    emit("READBACK SUMMARY bodies=%d constraints=%d qap=%d nc=%d neck=%s fails=%d"
         % (counts["bodies"], counts["constraints"], counts["qap"],
            counts["nc"], counts["neck"], len(fails_all)))
    write_probe_json(opts, probe_payload(
        opts, src, height, s_value, info,
        {"readback_fails": fails_all,
         "mesh_link": link, "cloth_count": cloth}))

    if fails_all:
        for reason in fails_all:
            error("READBACK FAIL %s" % reason)
        return 4
    emit("READBACK PASS bodies=%d constraints=%d qap=%d nc=%d neck=%s"
         % (counts["bodies"], counts["constraints"], counts["qap"],
            counts["nc"], counts["neck"]))
    return 0


def run_write(opts, src, mesh):
    u = _unreal()
    emit("PHASE WRITE")

    # ---- precondition: backups (design 3.1 item 2) ------------------------
    missing = []
    for name in BACKUP_FILES:
        path = os.path.join(opts["backup_dir"], name)
        if not os.path.isfile(path) or os.path.getsize(path) <= 0:
            missing.append(name)
    if missing:
        error("ABORT backup precondition failed: %s missing or empty in %s. "
              "Copy these before launching the editor (runbook step 1): %s. "
              "Nothing was written."
              % (", ".join(missing), opts["backup_dir"], ", ".join(BACKUP_FILES)))
        return 2

    # ---- precondition: S (design 3.2) ------------------------------------
    height, _why = mesh_height_cm(mesh)
    s_value = (opts["capsule_height_cm"] / height) if height else None
    ok, why_s = s_gate(height, s_value, opts["capsule_height_cm"])
    if not ok:
        error("ABORT %s" % why_s)
        return 4

    # ---- precondition: existing asset (once-only semantics) --------------
    exists = u.EditorAssetLibrary.does_asset_exist(pkg_path(opts["asset"]))
    if exists:
        existing = u.load_asset(opts["asset"])
        if existing is None:
            error("ABORT target asset exists but will not load: %s. Nothing was "
                  "written." % opts["asset"])
            return 4
        info0, why0 = collect(existing)
        if info0 is None:
            error("ABORT existing asset cannot be measured (%s). Refusing to "
                  "generate over an asset I cannot count. Nothing was written."
                  % why0)
            return 4
        n0 = len(info0["bodies"])
        emit("PRECHECK asset_exists=1 bodies=%d constraints=%d"
             % (n0, len(info0["constraints"])))
        if n0 > 2:
            error("REFUSE target asset already has %d bodies (>2). "
                  "create_physics_asset on a populated asset does not refresh "
                  "it: CreateNewBody reuses the existing body by bone name "
                  "while CreateNewConstraint APPENDS a joint every run. "
                  "Nothing was written. Inspect with --mode=readback; delete "
                  "the asset only deliberately, outside this script." % n0)
            return 3
        warn("PRECHECK reuse: existing asset has %d bodies (<=2). Generation "
             "will reuse them by bone name; the constraint count is gated "
             "before any reshape and the run aborts if it is not bodies-1." % n0)
    else:
        emit("PRECHECK asset_exists=0")

    # ---- enums before anything is created (design 3.4) -------------------
    CE_QAP, why_q = resolve_enum(
        "CollisionEnabled", ["QUERY_AND_PHYSICS", "QUERY_AND_PHYSIC",
                             "QUERYANDPHYSICS", "QueryAndPhysics"])
    CE_NC, why_n = resolve_enum(
        "CollisionEnabled", ["NO_COLLISION", "NOCOLLISION", "NoCollision"])
    CTF, why_c = resolve_enum(
        "CollisionTraceFlag", ["USE_SIMPLE_AS_COMPLEX", "USESIMPLEASCOMPLEX",
                               "UseSimpleAsComplex", "CTF_USE_SIMPLE_AS_COMPLEX"])
    if CE_QAP is None or CE_NC is None or CTF is None:
        error("ABORT enum resolution failed before any write: CE_QAP=%s; "
              "CE_NC=%s; CTF=%s" % (why_q, why_n, why_c))
        return 4
    emit("ENUMS CE_QAP=%s CE_NC=%s CTF=%s" % (CE_QAP, CE_NC, CTF))

    cloth_before = cloth_count(mesh)
    link_before = mesh_physics_ptr(mesh)
    emit("MESH before: physics_asset=%s cloth=%s"
         % (link_before, "UNREADABLE" if cloth_before is None else cloth_before))

    # ---- create ONCE (design 3.3) ----------------------------------------
    try:
        pa = u.SkeletalMeshEditorSubsystem.create_physics_asset(mesh, True, 0)
    except Exception as exc:                   # noqa: BLE001
        error("ABORT create_physics_asset raised: %s" % exc)
        return 5
    if pa is None:
        error("ABORT create_physics_asset returned None. Read the engine log "
              "immediately above ('CreatePhysicsAsset failed: ...').")
        return 5
    created = ptr_of(pa)
    emit("CREATE returned=%s" % created)
    if package_of(created) != package_of(opts["asset"]):
        error("ABORT created at %s but the expected package is %s. The engine "
              "names the asset <MeshName>_PhysicsAsset; refusing to reshape an "
              "asset the design does not name. Nothing saved." % (created, opts["asset"]))
        return 4

    info, why1 = collect(pa)
    if info is None:
        error("ABORT post-create read failed: %s. Nothing saved; kill this "
              "editor without saving (design risk 3)." % why1)
        return 4
    names = [b["bone"] for b in info["bodies"]]
    missing, extras = roster_check(names)
    emit("ROSTER bodies=%d constraints=%d qap=%d nc=%d neck=%s extra=%s"
         % (len(names), len(info["constraints"]),
            sum(1 for n in names if n in QAP_SPEC),
            sum(1 for n in names if n in NC_FEET),
            "present" if "neck" in names else "absent",
            "none" if not extras else ",".join(extras)))
    if missing:
        error("ABORT generator did not produce required bodies: %s. The "
              "2026-09-28 measurement says only root/jaw/fingers_L/fingers_R/"
              "neck are absent. The v43 mesh differs -- STOP and re-derive; "
              "nothing saved." % ",".join(missing))
        return 4
    if extras:
        error("ABORT generator produced bodies the design does not describe: "
              "%s. Leaving them at their default is not safe and guessing a "
              "shape is worse. Nothing saved." % ",".join(extras))
        return 4
    if len(info["constraints"]) != len(names) - 1:
        error("ABORT constraints=%d but bodies-1=%d immediately after "
              "generation. That is the reused-asset constraint duplication "
              "this script exists to refuse. Nothing saved. Kill this editor "
              "without saving; if a populated asset existed on disk before "
              "this run, delete it deliberately and re-run."
              % (len(info["constraints"]), len(names) - 1))
        return 4

    # ---- reshape (design 3.4) --------------------------------------------
    setups_live, how_live = read_prop(pa, "skeletal_body_setups")
    if setups_live is UNREAD:
        error("ABORT cannot re-read skeletal_body_setups for the reshape: %s. "
              "Nothing saved." % how_live)
        return 4
    touched = []
    for bs in as_list(setups_live):
        bone, hb = body_bone(bs)
        if bone is None:
            error("ABORT bone_name unreadable during reshape: %s" % hb)
            return 4
        if bone in QAP_SPEC:
            spec = QAP_SPEC[bone]
            ok, how = write_qap_body(bs, bone, spec, CTF, CE_QAP)
            if not ok:
                error("ABORT reshape failed on %s: %s. Nothing saved; kill "
                      "this editor without saving (design risk 3)." % (bone, how))
                return 4
            emit("WRITE bone=%s R=%.3f L=%.3f via=%s" % (bone, spec["r"], spec["l"], how))
            touched.append(bone)
        elif bone in NC_FEET:
            ok, how = empty_nc_body(bs, bone, CE_NC)
            if not ok:
                error("ABORT emptying %s failed: %s. Nothing saved." % (bone, how))
                return 4
            touched.append(bone)
        else:
            error("ABORT reshape reached an undescribed body %r" % bone)
            return 4

    # ---- verify in-process BEFORE any save (design risk 3) ---------------
    info2, why2 = collect(pa)
    if info2 is None:
        error("ABORT in-process re-read failed: %s. Nothing saved." % why2)
        return 4
    fails, counts = verify_collected(info2, 0.01, "VERIFY")
    emit("VERIFY SUMMARY bodies=%d constraints=%d qap=%d nc=%d neck=%s fails=%d"
         % (counts["bodies"], counts["constraints"], counts["qap"],
            counts["nc"], counts["neck"], len(fails)))
    if fails:
        for reason in fails:
            error("VERIFY FAIL %s" % reason)
        error("ABORT in-process verification failed BEFORE SAVE. Nothing "
              "saved. Kill this editor without saving: the mesh's in-memory "
              "Pointer is the half-built asset (design risk 3).")
        return 4
    emit("VERIFY PASS bodies=%d constraints=%d" % (counts["bodies"], counts["constraints"]))

    # ---- save the PhysicsAsset -------------------------------------------
    try:
        saved = u.EditorAssetLibrary.save_loaded_asset(pa)
    except Exception as exc:                   # noqa: BLE001
        error("ABORT save_loaded_asset(pa) raised: %s" % exc)
        return 5
    if saved is False:
        error("ABORT save_loaded_asset(pa) returned False: %s" % created)
        return 5
    emit("SAVED asset=%s ok=%s" % (created, saved))

    # ---- save the mesh (the only write to GN_Grandpa_v43.uasset) ---------
    link_after = mesh_physics_ptr(mesh)
    cloth_after = cloth_count(mesh)
    linked = package_of(link_after) == package_of(opts["asset"])
    emit("MESH after: physics_asset=%s linked=%s cloth=%s"
         % (link_after, linked, "UNREADABLE" if cloth_after is None else cloth_after))

    mesh_saved = "0"
    if opts["save_mesh"]:
        if not linked:
            error("ABORT mesh is not linked to the new asset (bSetToMesh did "
                  "not land). Mesh NOT saved; the PhysicsAsset exists on disk "
                  "but is unlinked until the C++ runtime assignment is added.")
            return 4
        if cloth_before is not None and cloth_after is not None and cloth_before != cloth_after:
            error("ABORT cloth count changed %s -> %s. Mesh NOT saved. This is "
                  "design V4.1: the E1 cloth repair must survive. Restore the "
                  "mesh from %s and use the runtime assignment."
                  % (cloth_before, cloth_after, opts["backup_dir"]))
            return 4
        if cloth_before is None or cloth_after is None:
            warn("MESH cloth count unreadable before/after; proceeding with the "
                 "save, but the runbook's cloth suite gate is MANDATORY.")
        try:
            mesh_ok = u.EditorAssetLibrary.save_loaded_asset(mesh)
        except Exception as exc:               # noqa: BLE001
            error("ABORT save_loaded_asset(mesh) raised: %s" % exc)
            return 5
        if mesh_ok is False:
            error("ABORT save_loaded_asset(mesh) returned False")
            return 5
        mesh_saved = "1"
        emit("SAVED mesh=%s cloth=%s" % (opts["mesh"], cloth_after))
    else:
        warn("MESH not saved (--save-mesh=0): the asset exists but is unlinked "
             "on disk until the C++ runtime assignment lands.")

    write_probe_json(opts, probe_payload(
        opts, src, height, s_value, info2,
        {"write_rows": touched, "mesh_saved": mesh_saved,
         "mesh_link_before": link_before, "mesh_link_after": link_after,
         "cloth_before": cloth_before, "cloth_after": cloth_after}))

    emit("WRITE-COMPLETE bodies=%d constraints=%d qap=%d nc=%d neck=%s "
         "mesh_saved=%s" % (counts["bodies"], counts["constraints"],
                            counts["qap"], counts["nc"], counts["neck"],
                            mesh_saved))
    emit("NEXT: relaunch the editor and run the same command again; auto will "
         "take the READBACK path and must print 'READBACK PASS'. Then run the "
         "cloth suite gate (runbook step 6).")
    return 0


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    opts, src = parse_args(getattr(sys, "argv", []))
    mode = str(opts["mode"]).strip().lower()
    emit("BEGIN mode=%s argv_tail=%s"
         % (mode, list(getattr(sys, "argv", []) or [])[-4:]))
    emit("ARGS " + " ".join("%s=%r(%s)" % (k, opts[k], src[k])
                            for k in ("mode", "mesh", "asset", "capsule_height_cm",
                                      "save_mesh", "backup_dir", "probe_out", "tol_cm")))
    if mode not in VALID_MODES:
        error("ABORT unknown mode %r; valid=%s" % (mode, list(VALID_MODES)))
        finish(1, "USAGE-ERROR")
    u = _unreal()
    if not u.EditorAssetLibrary.does_asset_exist(pkg_path(opts["mesh"])):
        error("ABORT mesh does not exist: %s" % opts["mesh"])
        finish(2, "PRECONDITION-FAILED", "mesh_missing")
    mesh = u.load_asset(opts["mesh"])
    if mesh is None:
        error("ABORT load_asset(mesh) returned None: %s" % opts["mesh"])
        finish(2, "PRECONDITION-FAILED", "mesh_unloadable")
    emit("MESH loaded=%s" % ptr_of(mesh))

    if mode == "auto":
        chosen = "write"
        if u.EditorAssetLibrary.does_asset_exist(pkg_path(opts["asset"])):
            existing = u.load_asset(opts["asset"])
            pre, why = collect(existing) if existing is not None else (None, "load_asset=None")
            if pre is None:
                error("ABORT auto cannot measure the existing target asset "
                      "(%s); refusing to guess. Nothing was written." % why)
                finish(4, "VERIFICATION-FAILED", "precheck_unreadable")
            if len(pre["bodies"]) > 2:
                chosen = "readback"
                emit("AUTO target asset is populated (bodies=%d>2): taking the "
                     "READBACK gate, nothing will be written. Use --mode=write "
                     "to get the explicit refusal instead."
                     % len(pre["bodies"]))
            else:
                emit("AUTO target asset has %d bodies (<=2): taking the WRITE "
                     "path." % len(pre["bodies"]))
        else:
            emit("AUTO target asset absent: taking the WRITE path.")
        mode = chosen
        emit("AUTO resolved mode=%s" % mode)

    if mode == "probe":
        finish(run_probe(opts, src, mesh), "PROBE-COMPLETE")
    elif mode == "readback":
        rc = run_readback(opts, src, mesh)
        finish(rc, "READBACK-PASS" if rc == 0 else "READBACK-FAILED")
    else:
        rc = run_write(opts, src, mesh)
        finish(rc, "WRITE-COMPLETE" if rc == 0 else "WRITE-FAILED")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:                   # noqa: BLE001
        import traceback
        error("UNCAUGHT %s: %s" % (type(exc).__name__, exc))
        for line in traceback.format_exc().splitlines():
            error("TRACE %s" % line)
        raise SystemExit(6)
