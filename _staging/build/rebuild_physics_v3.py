#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""rebuild_physics_v3.py -- author GN_Grandpa_v43's PhysicsAsset to the design.

Design of record : E:/GNight/_staging/roadmap/design_physicsasset.md
                   (sections 2.2, 2.3, 3, 4 -- read it before editing this file)
Operator runbook : E:/GNight/_staging/roadmap/unitsfix_physics_runbook.md
Research (why v3): E:/GNight/_staging/roadmap/research_physicsasset_api_2026-12-08.md
C++ counterpart  : E:/GNight/Source/GrandpaNight/GNPhysicsAssetLibrary.{h,cpp}
Tests            : E:/GNight/Source/GrandpaNight/Tests/GNPhysicsAssetLibraryTests.cpp

WHAT CHANGED FROM v2, AND WHY IT IS NOT A STYLE CHANGE
------------------------------------------------------
v2 READ AND WROTE `pa.skeletal_body_setups` FROM PYTHON. That worked in 5.8 and does
not work in 5.9:
  * `UPhysicsAsset::SkeletalBodySetups` is `UPROPERTY(instanced)` with NO specifier
    (PhysicsAsset.h:212-213), same for `ConstraintSetup` (:219-220), and 5.9's Python
    glue gates property access on the editor/Blueprint flags (PyGenUtil.h:1260-1278).
    Both plain attribute access and `get_editor_property` fail in 5.9.
  * `FPhysicsAssetUtils` lives in the Developer module `PhysicsUtilities`
    (PHYSICSUTILITIES_API), which this project's GNModuleBoundaryTests.cpp:368-371
    forbids in the GrandpaNight dependency graph (`Type != TEXT("Runtime")`).
So the split is: THIS SCRIPT calls the engine generator once, and the project's own
WITH_EDITOR library does every read and every write:

    unreal.SkeletalMeshEditorSubsystem.create_physics_asset(mesh, True, 0)
    unreal.GNPhysicsAssetLibrary.apply_body_table(pa, specs)   # or apply_one_body per row
    unreal.GNPhysicsAssetLibrary.census_body_set(pa)           # read-back gate

`apply_body_table` takes FGNPhysicsBoneSpec rows read from the JSON sidecar
(default `_staging/roadmap/physics_table_v3.json`; written from the table embedded
below when the file is absent, so the numbers keep one machine-readable home).
The batch call is the primary path; if TArray-of-struct marshalling fails, the
script falls back to `apply_one_body` per row and merges the receipts.

WHAT THIS SCRIPT STILL DOES, EXACTLY LIKE v2
--------------------------------------------
1. Measures the mesh in its own process (2 * GetBounds().BoxExtent.Z) and derives
   S = capsule_height / mesh_height. It never inherits 1.077722: it recomputes it
   and FAILS if S drifts more than 0.001 (design risk 4).
2. Refuses (rc=3, nothing written) to call create_physics_asset over an asset that
   already has more than 2 bodies. 5.9 source says CreateNewBody/CreateNewConstraint
   dedupe by name (PhysicsAssetUtils.cpp:1631-1635, :1664-1668), but regeneration
   semantics over a populated asset are UNVERIFIED, so the pre-check stays.
3. Verifies BEFORE saving: census -> every capsule row's radius/length within
   --tol-cm, every NoCollision row empty, and constraints == bodies - 1 (the
   design's invariant; a mismatch is the constraint-duplication signature).
4. Saves the PhysicsAsset, then the mesh, with the cloth-count gate: the mesh is
   NOT saved if `mesh_clothing_assets` changed (design V4.1, the E1 cloth repair).
5. `--mode=readback` is a fresh-process gate: census from disk, same assertions,
   plus the mesh->asset link check.

MODES
-----
  auto      default. Target asset exists with >2 bodies -> readback (no writes).
            Otherwise -> write. Safe to run twice: run 1 writes, run 2 gates.
  probe     read-only census + S + JSON report. Never writes an asset.
  write     forces the write path. REFUSES (rc=3) on a >2-body target.
  readback  forces the fresh-process gate. Never writes an asset.

ARGS (all optional; argv "--key=value", env GN_PHYSICS_<KEY>, else DEFAULT).
Because the editor does not always forward argv into a `py` ExecCmd, every
effective value and its source is printed in BEGIN.

REQUIREMENT: the editor must be running a build that CONTAINS
UGNPhysicsAssetLibrary. If it is missing the script stops at rc=4 with the build
instruction instead of pretending this is a 5.8-style run.

EXIT / MARKERS
--------------
Every line starts with "[rebuild_physics_v3]". The run ends with
    [rebuild_physics_v3] RESULT rc=<n> <STATUS>
    [rebuild_physics_v3] DONE
and raises SystemExit(rc). Grep RESULT/DONE in the -abslog; the editor's process
exit code is not the gate.

NOT DONE HERE (deliberately)
  * no Config/ edit (the GN_Endoskeleton profile block)
  * no Source/ edit, no build, no PIE, no suite run
  * no deletion of an existing asset, ever

NOTE: `import unreal` is deferred into _unreal() so this file can be checked with
`python -m py_compile` outside the editor. Do not move it to module level.
"""

import json
import os
import sys

PREFIX = "[rebuild_physics_v3]"

# ---------------------------------------------------------------------------
# DEFAULTS -- every one is overridable by --key=value or GN_PHYSICS_*.
# ---------------------------------------------------------------------------
DEFAULTS = {
    "mode": "auto",
    "mesh": "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43",
    "asset": "/Game/GN_Character/GN_Grandpa_v43_PhysicsAsset",
    "table_json": r"E:\GNight\_staging\roadmap\physics_table_v3.json",
    "capsule_height_cm": 196.0,
    "save_mesh": True,
    "backup_dir": r"E:\GNight\_staging\roadmap\backup_physicsasset",
    "probe_out": r"E:\GNight\_staging\roadmap\physicsasset_probe_v3.json",
    "tol_cm": 0.10,
}

VALID_MODES = ("auto", "probe", "write", "readback")

# ---------------------------------------------------------------------------
# THE TABLE -- design section 2.2. IDENTICAL numbers to rebuild_physics_v2.py
# QAP_TABLE (:115-135), which derived them as R_asset = R177 * mesh_height / 177
# for S = 196 / 181.865133. All values in cm, MESH space. `Length` is the
# capsule CYLINDER length; total height = Length + 2 * Radius. `parent` is used
# ONLY when a row is created (bCreateIfMissing): the library refuses to create
# an unjointed body because that breaks constraints == bodies - 1.
#
# `neck` is optional: the generator welds it when its merged vertex span is
# below FPhysAssetCreateParams::MinBoneSize = 20. If generated -> shaped like
# the rest; if not -> it is created by the documented Plan B (which then needs
# the preview mesh's reference skeleton for the capsule frame -- the library
# refuses to guess).
#
# CORRECTED BY MEASUREMENT 2026-12-09 (E4W run, log
# logs/w18_e4_write_20261209-094023Z.log.copy:2822): a fresh generator run on
# this v43 mesh produced `bodies=15 constraints=14 neck=absent feet=none` --
# the HANDS are welded too, by the same MinBoneSize rule (their design length
# is 10.131 cm, under 20), so the original "17 required QAP bodies" premise was
# wrong for THIS mesh. hand_L/hand_R therefore move to the neck's path:
# required=False, create_if_missing=True, parent = forearm_L/R, shaped from
# the same design numbers. Phase-1 acceptance is measured, not assumed:
# 15 QAP-generated + 3 Plan-B-created (neck, hand_L, hand_R) = 18 bodies /
# 17 constraints, and every capsule row is still verified after the apply.
#
# feet are generated then emptied; root/jaw/fingers are never generated at all
# (design section 2.5). A missing NoCollision body is the EXPECTED state and is
# not a failure in the library or in this gate.
# ---------------------------------------------------------------------------
TABLE_ROWS = [
    # bone        role           radius   length   required create  parent
    {"bone": "pelvis",     "role": "capsule", "radius_cm": 8.734, "length_cm": 0.000, "required": True, "create_if_missing": False, "parent": None},
    {"bone": "spine_01",   "role": "capsule", "radius_cm": 7.192, "length_cm": 5.261, "required": True, "create_if_missing": False, "parent": "pelvis"},
    {"bone": "spine_02",   "role": "capsule", "radius_cm": 7.192, "length_cm": 5.261, "required": True, "create_if_missing": False, "parent": "spine_01"},
    {"bone": "spine_03",   "role": "capsule", "radius_cm": 7.192, "length_cm": 3.124, "required": True, "create_if_missing": False, "parent": "spine_02"},
    {"bone": "neck",       "role": "capsule", "radius_cm": 6.165, "length_cm": 1.079, "required": False, "create_if_missing": True,  "parent": "spine_03"},
    {"bone": "head",       "role": "capsule", "radius_cm": 8.220, "length_cm": 9.340, "required": True, "create_if_missing": False, "parent": "neck"},
    {"bone": "clavicle_L", "role": "capsule", "radius_cm": 3.596, "length_cm": 12.587, "required": True, "create_if_missing": False, "parent": "spine_03"},
    {"bone": "upperarm_L", "role": "capsule", "radius_cm": 3.288, "length_cm": 27.413, "required": True, "create_if_missing": False, "parent": "clavicle_L"},
    {"bone": "forearm_L",  "role": "capsule", "radius_cm": 2.877, "length_cm": 26.211, "required": True, "create_if_missing": False, "parent": "upperarm_L"},
    {"bone": "hand_L",     "role": "capsule", "radius_cm": 2.671, "length_cm": 10.131, "required": False, "create_if_missing": True, "parent": "forearm_L"},
    {"bone": "thigh_L",    "role": "capsule", "radius_cm": 3.904, "length_cm": 37.421, "required": True, "create_if_missing": False, "parent": "pelvis"},
    {"bone": "shin_L",     "role": "capsule", "radius_cm": 3.288, "length_cm": 39.671, "required": True, "create_if_missing": False, "parent": "thigh_L"},
    {"bone": "clavicle_R", "role": "capsule", "radius_cm": 3.596, "length_cm": 12.587, "required": True, "create_if_missing": False, "parent": "spine_03"},
    {"bone": "upperarm_R", "role": "capsule", "radius_cm": 3.288, "length_cm": 27.413, "required": True, "create_if_missing": False, "parent": "clavicle_R"},
    {"bone": "forearm_R",  "role": "capsule", "radius_cm": 2.877, "length_cm": 26.211, "required": True, "create_if_missing": False, "parent": "upperarm_R"},
    {"bone": "hand_R",     "role": "capsule", "radius_cm": 2.671, "length_cm": 10.131, "required": False, "create_if_missing": True, "parent": "forearm_R"},
    {"bone": "thigh_R",    "role": "capsule", "radius_cm": 3.904, "length_cm": 37.421, "required": True, "create_if_missing": False, "parent": "pelvis"},
    {"bone": "shin_R",     "role": "capsule", "radius_cm": 3.288, "length_cm": 39.671, "required": True, "create_if_missing": False, "parent": "thigh_R"},
    {"bone": "foot_L",     "role": "no_collision", "radius_cm": 0.0, "length_cm": 0.0, "required": False, "create_if_missing": False, "parent": "shin_L"},
    {"bone": "foot_R",     "role": "no_collision", "radius_cm": 0.0, "length_cm": 0.0, "required": False, "create_if_missing": False, "parent": "shin_R"},
    {"bone": "root",       "role": "no_collision", "radius_cm": 0.0, "length_cm": 0.0, "required": False, "create_if_missing": False, "parent": None},
    {"bone": "jaw",        "role": "no_collision", "radius_cm": 0.0, "length_cm": 0.0, "required": False, "create_if_missing": False, "parent": "head"},
    {"bone": "fingers_L",  "role": "no_collision", "radius_cm": 0.0, "length_cm": 0.0, "required": False, "create_if_missing": False, "parent": "hand_L"},
    {"bone": "fingers_R",  "role": "no_collision", "radius_cm": 0.0, "length_cm": 0.0, "required": False, "create_if_missing": False, "parent": "hand_R"},
]

CAPSULE_BONES = [r["bone"] for r in TABLE_ROWS if r["role"] == "capsule"]
REQUIRED_CAPSULE = [r["bone"] for r in TABLE_ROWS
                    if r["role"] == "capsule" and r.get("required")]
NC_BONES = [r["bone"] for r in TABLE_ROWS if r["role"] == "no_collision"]

BACKUP_MESH = "GN_Grandpa_v43.uasset"
BACKUP_ASSET = "GN_Grandpa_v43_PhysicsAsset.uasset"   # same name create_physics_asset picks

TABLE_S = 1.077722              # 196 / 181.865133, design section 2.2
TABLE_MESH_HEIGHT_CM = 181.865133
S_DRIFT_TOL = 0.001

_U = None
UNREAD = object()


# ---------------------------------------------------------------------------
# plumbing: deferred unreal, logging, argument parsing -- unchanged from v2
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
# object helpers -- unchanged from v2 where they still apply in 5.9
# ---------------------------------------------------------------------------
def read_prop(obj, name):
    """(value, how) or (UNREAD, why). Attribute first, then get_editor_property.
    Never raises, never returns a false zero. NOTE: this returns UNREAD for
    skeletal_body_setups in 5.9 BY DESIGN -- the body set is read through the
    C++ census, never through this helper."""
    if obj is None:
        return UNREAD, "object is None"
    try:
        return getattr(obj, name), "attr"
    except Exception as exc_attr:             # noqa: BLE001
        try:
            return obj.get_editor_property(name), "get_editor_property"
        except Exception as exc_ed:           # noqa: BLE001
            return UNREAD, "attr: %s; get_editor_property: %s" % (exc_attr, exc_ed)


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
# the bridge to UGNPhysicsAssetLibrary (the ONLY read/write path for body sets)
# ---------------------------------------------------------------------------
def library_class():
    u = _unreal()
    cls = getattr(u, "GNPhysicsAssetLibrary", None)
    if cls is None:
        error("ABORT unreal.GNPhysicsAssetLibrary does not exist in this editor. "
              "The editor is running a build that predates the library. Kill the "
              "editor, build the project (UBT), relaunch, and re-run. Nothing "
              "was written.")
        return None
    return cls


def library_func(cls, *candidates):
    for name in candidates:
        fn = getattr(cls, name, None)
        if fn is not None:
            return fn
    return None


def get_field(obj, names, default=None):
    """Read the first field that exists. The Python spelling of a UPROPERTY is
    not guaranteed across engine versions (snake_case attribute vs the raw
    FName), so every read tries the plausible attribute names and then
    get_editor_property with the raw C++ name. `default` must only be used
    where a default is safe -- never for a value this script gates on."""
    if obj is None:
        return default
    for name in names:
        try:
            return getattr(obj, name)
        except Exception:                      # noqa: BLE001
            pass
        try:
            return obj.get_editor_property(name)
        except Exception:                      # noqa: BLE001
            pass
    return default


def set_field(obj, names, value):
    """Write the first field that accepts the value; raise when none does,
    because a silently-unwritten radius is exactly the 2026-09-28 failure.
    get_editor_property's counterpart matches the UPROPERTY FName exactly, so
    the raw C++ names are in every candidate list as the fallback channel."""
    last = None
    for name in names:
        try:
            setattr(obj, name, value)
            return name
        except Exception as exc:               # noqa: BLE001
            last = exc
        try:
            obj.set_editor_property(name, value)
            return "ed:" + name
        except Exception as exc:               # noqa: BLE001
            last = exc
    raise RuntimeError("cannot set any of %s (%s)" % (list(names), last))


def resolve_role(candidates, label):
    """unreal.GNPhysicsBodyRole.CAPSULE / .NO_COLLISION -- resolved defensively."""
    u = _unreal()
    enum = getattr(u, "GNPhysicsBodyRole", None)
    if enum is None:
        return None, "unreal.GNPhysicsBodyRole does not exist in this editor"
    for cand in candidates:
        if hasattr(enum, cand):
            return getattr(enum, cand), cand
    real = [n for n in dir(enum) if not n.startswith("_")]
    return None, "none of %s on unreal.GNPhysicsBodyRole; members=%s" % (label, real)


def make_spec(row, role_value):
    u = _unreal()
    spec = u.GNPhysicsBoneSpec()
    used = [set_field(spec, ("bone_name", "BoneName"), str(row["bone"])),
            set_field(spec, ("role", "Role"), role_value),
            set_field(spec, ("radius_cm", "RadiusCm"), float(row.get("radius_cm") or 0.0)),
            set_field(spec, ("length_cm", "LengthCm"), float(row.get("length_cm") or 0.0)),
            set_field(spec, ("required", "b_required", "bRequired", "Required"),
                      bool(row.get("required", True))),
            set_field(spec, ("create_if_missing", "b_create_if_missing",
                             "bCreateIfMissing", "CreateIfMissing"),
                      bool(row.get("create_if_missing", False))),
            set_field(spec, ("parent_bone_name", "ParentBoneName"),
                      row.get("parent") or "None")]
    return spec, used


def census_call(cls, pa):
    """Read-only census through the library. Returns (result, how) or (None, why).
    A failed census is NEVER treated as an empty asset."""
    fn = library_func(cls, "census_body_set", "CensusBodySet")
    if fn is None:
        return None, "unreal.GNPhysicsAssetLibrary has no census_body_set"
    try:
        result = fn(pa)
    except Exception as exc:                   # noqa: BLE001
        return None, "census_body_set raised: %s" % exc
    if result is None:
        return None, "census_body_set returned None"
    passed = bool(get_field(result, ("passed", "b_passed", "bPassed"), False))
    if not passed:
        return None, "census_body_set reported failures: %s" % get_field(
            result, ("failures", "Failures"), "?")
    return result, "ok"


def census_rows(result):
    """[(bone, element_count, radius, length, collision, shape)] from a result."""
    rows = []
    for bone in get_field(result, ("bones", "Bones"), []) or []:
        rows.append({
            "bone": str(get_field(bone, ("bone_name", "BoneName"), "?")),
            "elements": int(get_field(bone, ("element_count", "ElementCount"), -1)),
            "radius": float(get_field(bone, ("radius_cm", "RadiusCm"), -1.0)),
            "length": float(get_field(bone, ("length_cm", "LengthCm"), -1.0)),
            "collision": str(get_field(bone, ("collision_enabled", "CollisionEnabled"), "?")),
            "shape": str(get_field(bone, ("shape_summary", "ShapeSummary"), "")),
        })
    return rows


def result_summary(result):
    return {
        "passed": bool(get_field(result, ("passed", "b_passed", "bPassed"), False)),
        "body_count": int(get_field(result, ("body_count", "BodyCount"), -1)),
        "constraint_count": int(get_field(result, ("constraint_count", "ConstraintCount"), -1)),
        "shaped_count": int(get_field(result, ("shaped_count", "ShapedCount"), -1)),
        "emptied_count": int(get_field(result, ("emptied_count", "EmptiedCount"), -1)),
        "created_count": int(get_field(result, ("created_count", "CreatedCount"), -1)),
        "missing_required_count": int(get_field(
            result, ("missing_required_count", "MissingRequiredCount"), -1)),
        "summary": str(get_field(result, ("summary", "Summary"), "")),
        "failures": str(get_field(result, ("failures", "Failures"), "")),
        "asset_path": str(get_field(result, ("asset_path", "AssetPath"), "")),
    }


def apply_table(cls, pa, rows, role_capsule, role_nc):
    """Batch apply_body_table, with the per-row apply_one_body fallback for a
    TArray-of-struct marshalling failure. Returns (summary, last_result, how)."""
    specs = []
    used_names = []
    for row in rows:
        role = role_capsule if row["role"] == "capsule" else role_nc
        spec, used = make_spec(row, role)
        specs.append(spec)
        used_names = used
    emit("SPEC field names: %s" % ",".join(used_names))

    batch = library_func(cls, "apply_body_table", "ApplyBodyTable")
    if batch is not None:
        # TArray<FStruct> is documented to marshal from a plain Python list;
        # unreal.Array is the explicit-typed form. Try both before the
        # per-row fallback, and name which one worked in the receipt line.
        attempts = [("list", list(specs))]
        try:
            typed = _unreal().Array(_unreal().GNPhysicsBoneSpec)
            for spec in specs:
                typed.append(spec)
            attempts.append(("unreal.Array", typed))
        except Exception:                      # noqa: BLE001
            pass
        for how, arg in attempts:
            try:
                result = batch(pa, arg)
            except Exception as exc:           # noqa: BLE001
                warn("APPLY apply_body_table(%s) raised: %s" % (how, exc))
                continue
            if result is not None:
                return result_summary(result), result, "batch/%s" % how
            warn("APPLY apply_body_table(%s) returned None" % how)
        warn("APPLY batch forms failed; falling back to per-row")
    else:
        warn("APPLY apply_body_table missing on the class; using per-row only")

    one = library_func(cls, "apply_one_body", "ApplyOneBody")
    if one is None:
        return None, None, "no apply entry point on unreal.GNPhysicsAssetLibrary"

    per_row = []
    fails = []
    last = None
    for row, spec in zip(rows, specs):
        try:
            result = one(pa, spec)
        except Exception as exc:               # noqa: BLE001
            fails.append("%s: raised %s" % (row["bone"], exc))
            continue
        last = result
        summary = result_summary(result)
        per_row.append({"bone": row["bone"], "summary": summary})
        if not summary["passed"]:
            fails.append("%s: %s" % (row["bone"], summary["failures"]))
    merged = result_summary(last) if last is not None else {}
    merged["passed"] = not fails and last is not None
    merged["failures"] = " | ".join(fails)
    merged["per_row"] = per_row
    return merged, last, "per-row fails=%d" % len(fails)


# ---------------------------------------------------------------------------
# the table sidecar
# ---------------------------------------------------------------------------
def write_table_json(path):
    payload = {
        "schema": "gn-physics-table/1",
        "provenance": {
            "design": "_staging/roadmap/design_physicsasset.md section 2.2",
            "numbers_from": "_staging/build/rebuild_physics_v2.py:115-135 (QAP_TABLE)",
            "basis": {"capsule_height_cm": 196.0,
                      "mesh_height_cm": TABLE_MESH_HEIGHT_CM,
                      "S": TABLE_S},
            "units": "cm, mesh space; Length is the capsule CYLINDER length",
        },
        "rows": TABLE_ROWS,
    }
    parent = os.path.dirname(path)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, sort_keys=False)
        fh.write("\n")


def load_table(opts):
    """(rows, how). Writes the sidecar from TABLE_ROWS when it is absent, then
    reads it back so the run always consumes the file, never the Python list."""
    path = opts["table_json"]
    wrote = False
    if not os.path.isfile(path) or os.path.getsize(path) <= 0:
        try:
            write_table_json(path)
            wrote = True
        except Exception as exc:               # noqa: BLE001
            return None, "cannot write sidecar %s: %s" % (path, exc)
    try:
        with open(path, "r", encoding="utf-8") as fh:
            payload = json.load(fh)
    except Exception as exc:                   # noqa: BLE001
        return None, "cannot read sidecar %s: %s" % (path, exc)
    rows = payload.get("rows")
    if not isinstance(rows, list) or not rows:
        return None, "sidecar %s has no rows[]" % path

    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            return None, "sidecar row is not an object: %r" % (row,)
        bone = row.get("bone")
        role = row.get("role")
        if not bone or role not in ("capsule", "no_collision"):
            return None, "sidecar row needs bone and role capsule|no_collision: %r" % (row,)
        if bone in seen:
            return None, "sidecar lists %s twice" % bone
        seen.add(bone)
        if role == "capsule" and float(row.get("radius_cm") or 0.0) <= 0.0:
            return None, "sidecar capsule row %s has radius %r" % (bone, row.get("radius_cm"))
    how = "%s rows=%d%s" % (path, len(rows), " (written from TABLE_ROWS)" if wrote else "")
    return rows, how


# ---------------------------------------------------------------------------
# gates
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


def verify_census(rows, tol, label):
    """Compare a census row list to the sidecar table. Returns (fails, counts)."""
    by_bone = {row["bone"]: row for row in rows}
    qap_present = [b for b in CAPSULE_BONES if b in by_bone]
    nc_present = [b for b in NC_BONES if b in by_bone]
    fails = []

    for row in rows:
        if row["bone"] not in set(r["bone"] for r in TABLE_ROWS):
            fails.append("%s: body the table does not name (elements=%d)"
                         % (row["bone"], row["elements"]))

    for spec in TABLE_ROWS:
        bone = spec["bone"]
        got = by_bone.get(bone)
        if spec["role"] == "capsule":
            if got is None:
                if spec.get("required"):
                    fails.append("%s: required capsule body missing" % bone)
                else:
                    emit("%s %s: absent optional capsule (OK)" % (label, bone))
                continue
            if got["elements"] != 1:
                fails.append("%s: elements=%d expected 1" % (bone, got["elements"]))
            if abs(got["radius"] - spec["radius_cm"]) > tol:
                fails.append("%s: radius %.4f expected %.4f" % (bone, got["radius"], spec["radius_cm"]))
            if abs(got["length"] - spec["length_cm"]) > tol:
                fails.append("%s: length %.4f expected %.4f" % (bone, got["length"], spec["length_cm"]))
            if "QUERYANDPHYSICS" not in got["collision"].upper().replace("_", ""):
                fails.append("%s: collision=%s expected QueryAndPhysics" % (bone, got["collision"]))
        else:
            if got is None:
                continue    # never-generated NC bone: the expected state
            if got["elements"] != 0:
                fails.append("%s: NoCollision body carries %d element(s)" % (bone, got["elements"]))
            if "NOCOLLISION" not in got["collision"].upper().replace("_", ""):
                fails.append("%s: collision=%s expected NoCollision" % (bone, got["collision"]))

    counts = {
        "bodies": len(rows),
        "constraints": -1,          # callers fill this from the census result
        "qap": len(qap_present),
        "nc": len(nc_present),
        "neck": "present" if "neck" in by_bone else "absent",
    }
    return fails, counts


# ---------------------------------------------------------------------------
# phases
# ---------------------------------------------------------------------------
def run_probe(opts, src, mesh, cls, rows_source):
    u = _unreal()
    height, _why = mesh_height_cm(mesh)
    s_value = (opts["capsule_height_cm"] / height) if height else None
    emit("PHASE PROBE (read-only)")
    ok, why_s = s_gate(height, s_value, opts["capsule_height_cm"])

    payload = {
        "mode": "probe",
        "argv_sources": src,
        "capsule_height_cm": opts["capsule_height_cm"],
        "mesh_height_cm": height,
        "S": s_value,
        "table_json": opts["table_json"],
        "table_rows": len(rows_source),
    }
    fails = []
    if not ok:
        fails.append(why_s)

    if u.EditorAssetLibrary.does_asset_exist(pkg_path(opts["asset"])):
        pa = u.load_asset(opts["asset"])
        if pa is None:
            error("PROBE asset exists but load_asset returned None: %s" % opts["asset"])
            return 4
        census, how = census_call(cls, pa)
        if census is None:
            error("PROBE census failed: %s" % how)
            return 4
        census_rows_list = census_rows(census)
        summary = result_summary(census)
        emit("PROBE SUMMARY bodies=%d constraints=%d"
             % (summary["body_count"], summary["constraint_count"]))
        for row in census_rows_list:
            emit("PROBE bone=%s elements=%d radius=%.4f length=%.4f collision=%s"
                 % (row["bone"], row["elements"], row["radius"], row["length"],
                    row["collision"]))
        payload["census"] = census_rows_list
        payload["census_summary"] = summary
    else:
        emit("PROBE asset_exists=0 expected=%s" % opts["asset"])
        payload["asset_exists"] = False

    payload["fails"] = fails
    write_json(opts["probe_out"], payload)
    if fails:
        for reason in fails:
            error("PROBE FAIL %s" % reason)
        return 4
    return 0


def run_readback(opts, src, mesh, cls, rows):
    u = _unreal()
    height, _why = mesh_height_cm(mesh)
    s_value = (opts["capsule_height_cm"] / height) if height else None
    emit("PHASE READBACK (fresh process, no writes)")
    fails_all = []
    ok, why_s = s_gate(height, s_value, opts["capsule_height_cm"])
    if not ok:
        fails_all.append(why_s)

    if not u.EditorAssetLibrary.does_asset_exist(pkg_path(opts["asset"])):
        error("READBACK asset does not exist: %s" % opts["asset"])
        return 2
    pa = u.load_asset(opts["asset"])
    if pa is None:
        error("READBACK load_asset returned None: %s" % opts["asset"])
        return 4
    census, why_c = census_call(cls, pa)
    if census is None:
        error("READBACK %s" % why_c)
        return 4
    census_rows_list = census_rows(census)
    summary = result_summary(census)
    fails, counts = verify_census(census_rows_list, opts["tol_cm"], "READBACK")
    counts["constraints"] = summary["constraint_count"]
    fails_all.extend(fails)

    if summary["body_count"] > 0 and summary["constraint_count"] != summary["body_count"] - 1:
        fails_all.append("constraints=%d but bodies-1=%d (design invariant)"
                         % (summary["constraint_count"], summary["body_count"] - 1))

    link = mesh_physics_ptr(mesh)
    linked = package_of(link) == package_of(opts["asset"])
    emit("READBACK mesh_link=%s expected=%s %s"
         % (link, opts["asset"], "PASS" if linked else "FAIL"))
    if not linked:
        fails_all.append("mesh.physics_asset is %s, expected %s" % (link, opts["asset"]))

    cloth = cloth_count(mesh)
    emit("READBACK mesh_clothing_assets=%s" % ("UNREADABLE" if cloth is None else cloth))

    emit("READBACK SUMMARY bodies=%d constraints=%d qap=%d nc=%d neck=%s fails=%d"
         % (counts["bodies"], counts["constraints"], counts["qap"], counts["nc"],
            counts["neck"], len(fails_all)))
    write_json(opts["probe_out"], {
        "mode": "readback",
        "argv_sources": src,
        "mesh_height_cm": height, "S": s_value,
        "census": census_rows_list, "census_summary": summary,
        "mesh_link": link, "cloth_count": cloth, "readback_fails": fails_all,
    })
    if fails_all:
        for reason in fails_all:
            error("READBACK FAIL %s" % reason)
        return 4
    emit("READBACK PASS bodies=%d constraints=%d qap=%d nc=%d neck=%s"
         % (counts["bodies"], counts["constraints"], counts["qap"], counts["nc"],
            counts["neck"]))
    return 0


def run_write(opts, src, mesh, cls, rows):
    u = _unreal()
    emit("PHASE WRITE")

    # ---- precondition: backups (design 3.1 item 2) ------------------------
    required = [BACKUP_MESH]
    if u.EditorAssetLibrary.does_asset_exist(pkg_path(opts["asset"])):
        required.append(BACKUP_ASSET)
    missing = []
    for name in required:
        path = os.path.join(opts["backup_dir"], name)
        if not os.path.isfile(path) or os.path.getsize(path) <= 0:
            missing.append(name)
    if missing:
        error("ABORT backup precondition failed: %s missing or empty in %s. "
              "Copy these before launching the editor (runbook step 1): %s. "
              "Nothing was written." % (", ".join(missing), opts["backup_dir"], ", ".join(required)))
        return 2

    # ---- precondition: S (design 3.2) ------------------------------------
    height, _why = mesh_height_cm(mesh)
    s_value = (opts["capsule_height_cm"] / height) if height else None
    ok, why_s = s_gate(height, s_value, opts["capsule_height_cm"])
    if not ok:
        error("ABORT %s" % why_s)
        return 4

    # ---- precondition: existing asset (once-only semantics) --------------
    if u.EditorAssetLibrary.does_asset_exist(pkg_path(opts["asset"])):
        existing = u.load_asset(opts["asset"])
        if existing is None:
            error("ABORT target asset exists but will not load: %s. Nothing was written."
                  % opts["asset"])
            return 4
        census0, why0 = census_call(cls, existing)
        if census0 is None:
            error("ABORT existing asset cannot be measured (%s). Refusing to "
                  "generate over an asset I cannot count. Nothing was written." % why0)
            return 4
        pre = result_summary(census0)
        emit("PRECHECK asset_exists=1 bodies=%d constraints=%d"
             % (pre["body_count"], pre["constraint_count"]))
        if pre["body_count"] > 2:
            error("REFUSE target asset already has %d bodies (>2). Regeneration "
                  "semantics over a populated asset are UNVERIFIED; nothing was "
                  "written. Inspect with --mode=readback; delete the asset only "
                  "deliberately, outside this script." % pre["body_count"])
            return 3
        warn("PRECHECK reuse: existing asset has %d bodies (<=2). Generation "
             "will reuse them by bone name; the constraint count is gated "
             "before any save." % pre["body_count"])
    else:
        emit("PRECHECK asset_exists=0")

    # ---- roles before anything is created --------------------------------
    ROLE_CAPSULE, why_rc = resolve_role(["CAPSULE", "Capsule"], "capsule")
    ROLE_NC, why_rn = resolve_role(["NO_COLLISION", "NOCOLLISION", "NoCollision"], "no_collision")
    if ROLE_CAPSULE is None or ROLE_NC is None:
        error("ABORT role enum resolution failed before any write: capsule=%s; "
              "no_collision=%s" % (why_rc, why_rn))
        return 4
    emit("ROLES CAPSULE=%s NO_COLLISION=%s" % (why_rc, why_rn))

    cloth_before = cloth_count(mesh)
    link_before = mesh_physics_ptr(mesh)
    emit("MESH before: physics_asset=%s cloth=%s"
         % (link_before, "UNREADABLE" if cloth_before is None else cloth_before))

    # ---- create ONCE -- ALWAYS through the engine call --------------------
    # Do not skip this when a small asset exists: create_physics_asset itself
    # reuses an existing asset of that name (SkeletalMeshEditorSubsystem.cpp
    # :1115-1131) and regenerates into it. Skipping the call would leave a
    # 1-2-body asset ungenerated and the roster gate would then blame the
    # generator for something this script never asked it to do. The >2-body
    # refusal above is what keeps a populated asset out of this path.
    reused = u.EditorAssetLibrary.does_asset_exist(pkg_path(opts["asset"]))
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
    emit("CREATE existed_before=%s returned=%s" % (reused, created))
    if package_of(created) != package_of(opts["asset"]):
        error("ABORT the asset is %s but the expected package is %s. Refusing to "
              "reshape an asset the design does not name. Nothing saved."
              % (created, opts["asset"]))
        return 4

    census1, why1 = census_call(cls, pa)
    if census1 is None:
        error("ABORT post-create census failed: %s. Nothing saved; kill this "
              "editor without saving (design risk 3)." % why1)
        return 4
    after_create = result_summary(census1)
    names = set(row["bone"] for row in census_rows(census1))
    missing = [b for b in REQUIRED_CAPSULE if b not in names]
    extras = sorted(names - set(r["bone"] for r in TABLE_ROWS))
    emit("ROSTER bodies=%d constraints=%d neck=%s hands=%s feet=%s extra=%s"
         % (after_create["body_count"], after_create["constraint_count"],
            "present" if "neck" in names else "absent",
            ",".join(b for b in names if b in ("hand_L", "hand_R")) or "none",
            ",".join(b for b in names if b in ("foot_L", "foot_R")) or "none",
            "none" if not extras else ",".join(extras)))
    if missing:
        error("ABORT generator did not produce required bodies: %s. A fresh v43 "
              "generator run measured 15 bodies (hands+neck welded by MinBoneSize); "
              "the accepted roster is those 15 generated + 3 Plan-B-created. A "
              "required body missing here that is NOT on the Plan-B rows means the "
              "mesh or the generator changed -- STOP and re-derive; nothing saved."
              % ",".join(missing))
        return 4
    if extras:
        error("ABORT generator produced bodies the design does not describe: %s. "
              "Leaving them at their default is not safe and guessing a shape is "
              "worse. Nothing saved." % ",".join(extras))
        return 4
    if after_create["body_count"] > 0 and after_create["constraint_count"] != after_create["body_count"] - 1:
        error("ABORT constraints=%d but bodies-1=%d immediately after generation. "
              "That is the constraint-duplication signature this script refuses. "
              "Nothing saved." % (after_create["constraint_count"], after_create["body_count"] - 1))
        return 4

    # ---- reshape through the C++ library ---------------------------------
    applied, _last, how_apply = apply_table(cls, pa, rows, ROLE_CAPSULE, ROLE_NC)
    if applied is None:
        error("ABORT no apply entry point worked: %s. Nothing saved." % how_apply)
        return 4
    emit("APPLY via=%s passed=%s shaped=%d emptied=%d created=%d missing_required=%d"
         % (how_apply, applied.get("passed"), applied.get("shaped_count", -1),
            applied.get("emptied_count", -1), applied.get("created_count", -1),
            applied.get("missing_required_count", -1)))
    if not applied.get("passed"):
        error("ABORT apply failed: %s. Nothing saved; kill this editor without "
              "saving (design risk 3)." % applied.get("failures"))
        return 4

    # ---- verify in-process BEFORE any save -------------------------------
    census2, why2 = census_call(cls, pa)
    if census2 is None:
        error("ABORT in-process census failed after apply: %s. Nothing saved." % why2)
        return 4
    final_rows = census_rows(census2)
    final_summary = result_summary(census2)
    fails, counts = verify_census(final_rows, 0.01, "VERIFY")
    counts["constraints"] = final_summary["constraint_count"]
    if final_summary["body_count"] > 0 and final_summary["constraint_count"] != final_summary["body_count"] - 1:
        fails.append("constraints=%d but bodies-1=%d (design invariant)"
                     % (final_summary["constraint_count"], final_summary["body_count"] - 1))
    emit("VERIFY SUMMARY bodies=%d constraints=%d qap=%d nc=%d neck=%s fails=%d"
         % (counts["bodies"], counts["constraints"], counts["qap"], counts["nc"],
            counts["neck"], len(fails)))
    if fails:
        for reason in fails:
            error("VERIFY FAIL %s" % reason)
        error("ABORT in-process verification failed BEFORE SAVE. Nothing saved. "
              "Kill this editor without saving.")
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
            error("ABORT mesh is not linked to the new asset (bSetToMesh did not "
                  "land). Mesh NOT saved; the PhysicsAsset exists on disk but is "
                  "unlinked until the C++ runtime assignment is added.")
            return 4
        if cloth_before is not None and cloth_after is not None and cloth_before != cloth_after:
            error("ABORT cloth count changed %s -> %s. Mesh NOT saved. This is "
                  "design V4.1: the E1 cloth repair must survive. Restore the mesh "
                  "from %s and use the runtime assignment."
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
        warn("MESH not saved (--save-mesh=0): the asset exists but is unlinked on "
             "disk until the C++ runtime assignment lands.")

    write_json(opts["probe_out"], {
        "mode": "write",
        "argv_sources": src,
        "mesh_height_cm": height, "S": s_value,
        "apply": applied, "apply_via": how_apply,
        "census": final_rows, "census_summary": final_summary,
        "mesh_saved": mesh_saved, "mesh_link_before": link_before,
        "mesh_link_after": link_after,
        "cloth_before": cloth_before, "cloth_after": cloth_after,
    })

    emit("WRITE-COMPLETE bodies=%d constraints=%d qap=%d nc=%d neck=%s mesh_saved=%s"
         % (counts["bodies"], counts["constraints"], counts["qap"], counts["nc"],
            counts["neck"], mesh_saved))
    emit("NEXT: relaunch the editor and run the same command again; auto will "
         "take the READBACK path and must print 'READBACK PASS'. Then run the "
         "cloth suite gate (runbook step 6).")
    return 0


def write_json(path, payload):
    try:
        parent = os.path.dirname(path)
        if parent and not os.path.isdir(parent):
            os.makedirs(parent)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, default=str)
            fh.write("\n")
        emit("JSON wrote=%s" % path)
    except Exception as exc:                   # noqa: BLE001
        warn("JSON write failed for %s: %s" % (path, exc))


# ---------------------------------------------------------------------------
# main -- same skeleton, markers and exit codes as v2
# ---------------------------------------------------------------------------
def main():
    opts, src = parse_args(getattr(sys, "argv", []))
    mode = str(opts["mode"]).strip().lower()
    emit("BEGIN mode=%s argv_tail=%s"
         % (mode, list(getattr(sys, "argv", []) or [])[-4:]))
    emit("ARGS " + " ".join("%s=%r(%s)" % (k, opts[k], src[k])
                            for k in ("mode", "mesh", "asset", "table_json",
                                      "capsule_height_cm", "save_mesh",
                                      "backup_dir", "probe_out", "tol_cm")))
    if mode not in VALID_MODES:
        error("ABORT unknown mode %r; valid=%s" % (mode, list(VALID_MODES)))
        finish(1, "USAGE-ERROR")

    u = _unreal()
    cls = library_class()
    if cls is None:
        finish(4, "PRECONDITION-FAILED", "library_missing")

    rows, how_rows = load_table(opts)
    if rows is None:
        error("ABORT table sidecar invalid: %s" % how_rows)
        finish(2, "PRECONDITION-FAILED", "table_invalid")
    emit("TABLE %s" % how_rows)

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
            if existing is None:
                error("ABORT auto: target asset exists but will not load; refusing "
                      "to guess. Nothing was written.")
                finish(4, "VERIFICATION-FAILED", "precheck_unreadable")
            census0, why0 = census_call(cls, existing)
            if census0 is None:
                error("ABORT auto cannot measure the existing target asset (%s); "
                      "refusing to guess. Nothing was written." % why0)
                finish(4, "VERIFICATION-FAILED", "precheck_unreadable")
            pre = result_summary(census0)
            if pre["body_count"] > 2:
                chosen = "readback"
                emit("AUTO target asset is populated (bodies=%d>2): taking the "
                     "READBACK gate, nothing will be written. Use --mode=write to "
                     "get the explicit refusal instead." % pre["body_count"])
            else:
                emit("AUTO target asset has %d bodies (<=2): taking the WRITE path."
                     % pre["body_count"])
        else:
            emit("AUTO target asset absent: taking the WRITE path.")
        mode = chosen
        emit("AUTO resolved mode=%s" % mode)

    if mode == "probe":
        finish(run_probe(opts, src, mesh, cls, rows), "PROBE-COMPLETE")
    elif mode == "readback":
        rc = run_readback(opts, src, mesh, cls, rows)
        finish(rc, "READBACK-PASS" if rc == 0 else "READBACK-FAILED")
    else:
        rc = run_write(opts, src, mesh, cls, rows)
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
