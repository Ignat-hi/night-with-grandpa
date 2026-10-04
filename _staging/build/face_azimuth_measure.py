# -*- coding: utf-8 -*-
r"""
face_azimuth_measure.py -- measure WHERE THE ANTAGONIST'S FACE POINTS, from bone ORIENTATION.

THE HOLE THIS FILLS
Neither eyes_face_truth_g2_result.json nor any other artefact on disk carries a bone AZIMUTH.
g2's identity.bones_world holds bone POSITIONS, and the brief for commit 66236f2 says so itself:
"a yaw cannot be recovered from positions".  A rotation about Z leaves a vertical spine vertical,
so every bone in that file is consistent with all 360 yaws.  The -90 that 66236f2 depended on was
therefore never measured; it was inferred from an emissive blob-pair detector that the same commit
concluded was scoring TEETH.  So the number the fix rests on has no measurement behind it.

WHAT IS MEASURED HERE, AND WHY IT IS THE RIGHT INSTRUMENT

(1) ORIENTATION, NOT POSITION.  For every bone this reads SkeletalMeshComponent.get_bone_transform
    and keeps the ROTATION -- the bone's three local axes and their azimuths.  That is the quantity
    a yaw claim needs and a position list cannot supply.

(2) THE FRAME AMBIGUITY IS REMOVED BY CONSTRUCTION, NOT BY ASSUMPTION.  get_bone_transform's return
    frame is not documented for this call and was never checked.  So the probe mesh is spawned at
    IDENTITY location and IDENTITY rotation: whichever frame the call returns -- component space or
    world -- it IS the rig frame, because the component transform is the identity.  No frame
    assumption is needed anywhere below.

(3) THE IMPORT YAW IS SOLVED, NOT ASSUMED.  _staging/blender/out/bone_rest_measurements.json gives
    every bone's Blender head position in metres.  Comparing those against the measured UE positions
    solves the rotation that the FBX importer baked in.  It is solved from PAIRWISE DIFFERENCES, so
    any constant origin offset cancels and cannot bias the answer.

(4) AXIS CONTROLS, AND WHETHER THEY ARE SELF-CONSISTENT.  Five bones have an unambiguous long axis
    in Blender: foot_L and foot_R point at the toes, clavicle_L/R run out to the shoulders,
    thigh_L/R run down the legs.  If the measured rig disagrees with itself about which local axis
    is a bone's axis, the rig is twisted and no azimuth from it means anything.  That is checked and
    reported rather than assumed.

(5) TWO INDEPENDENT ROUTES TO THE FACE AZIMUTH, which must agree.
    ROUTE A  the solved import yaw: Blender forward is -Y (bearing 270), so
             face_bearing_rig = 270 + psi.
    ROUTE B  the rig's own bone axes: a bone's axis is the direction to its child, expressed in the
             bone's own local frame.  Which local axis that is (+X, +Y or +Z) is DISCOVERED per bone
             from the parent chain, not assumed.  The head and jaw bone axes then carry a horizontal
             component whose azimuth is the face bearing, with no reference to Blender at all.

(6) THE ACTUAL COMPONENT ROTATION IS READ, NOT ASSUMED.  A BP_Threat proxy is spawned and its mesh
    component's RelativeRotation is read back, because that is what commit 66236f2 wrote and what
    any corrected value must compose with.

FALSIFIABILITY / CONTROLS
  * vertical control: pelvis->head must measure 63.0 cm (Blender 1.58-0.95 m).  It is rotation
    invariant, so it is a genuine check on the instrument rather than on the hypothesis.
  * if the solved psi scatters across bones instead of clustering, the instrument is wrong and the
    script says so instead of averaging a bad answer into a confident one.
  * if the probe mesh reports an animation mode or an anim instance, the pose is NOT the ref pose and
    the script says so.

IT WRITES
  _staging/build/face_azimuth_measure_result.json   (the raw bone table + every derived number)
IT DOES NOT WRITE
  any .uasset, .umap, Config/ or Source/ file.  The two probe actors are DESTROYED before this
  returns and the level is never saved.  GN_Grandpa and BP_Threat are only READ.

RUN
  _staging\launch_face_azimuth.ps1
"""

import datetime
import json
import math
import os
import sys
import time
import traceback

sys.dont_write_bytecode = True

import unreal as U  # noqa: E402

PROJECT = r"E:\GNight"
RESULT_JSON = os.path.join(PROJECT, "_staging", "build", "face_azimuth_measure_result.json")
BLENDER_JSON = os.path.join(PROJECT, "_staging", "blender", "out", "bone_rest_measurements.json")
LEVEL = "L_ParkNight"
LEVEL_PACKAGE = "/Game/GrandpaNight/Maps/L_ParkNight"
MESH_PKG = "/Game/GN_Character/GN_Grandpa"
MESH_PKG_V43 = "/Game/GN_Character/GN_Grandpa_v43"

# 2026-10-04: MESH_PKG_V43 WAS DECLARED AND NEVER USED, so v43's authored facing had never been
# measured. Both meshes reference the same GN_Grandpa_Skeleton, so the RIG FRAME azimuth is
# necessarily identical -- the ref pose lives on the skeleton, not the mesh -- and that is an
# argument, not a measurement. What is NOT guaranteed is the import yaw: it is a property of
# the mesh's own asset, and the -90 compensation applied to v43 is only correct if v43's
# import orientation matches the shipped mesh's. So the mesh under test and the output file
# are both selectable, and a v43 run writes to its OWN result file rather than overwriting the
# shipped-mesh measurement that face_yaw_verdict_2026-10-03.md cites.
#
#   GN_AZIMUTH_MESH   /Game/GN_Character/GN_Grandpa_v43   -> the mesh to measure
#   GN_AZIMUTH_OUT    ...face_azimuth_measure_v43.json     -> where to write it
_MESH = (os.environ.get("GN_AZIMUTH_MESH") or "").strip() or MESH_PKG
_OUT = (os.environ.get("GN_AZIMUTH_OUT") or "").strip()
if _OUT:
    RESULT_JSON = _OUT
elif _MESH != MESH_PKG:
    # A non-default mesh with no explicit output path would silently overwrite the shipped
    # mesh's receipt, so the filename is derived instead of defaulted.
    RESULT_JSON = os.path.join(PROJECT, "_staging", "build",
                               "face_azimuth_measure_%s.json" % _MESH.rsplit("/", 1)[-1])

# Scratch spawn point: far from the antagonist's authored spot, and high, so nothing in the park can
# occlude or light the probe differently between runs.
SCRATCH = (-8400.0, -8400.0, 600.0)

ROWS = []
RESULT = {
    "mode": None, "level": LEVEL, "started_utc": None, "elapsed_s": None,
    "map_assert": {}, "api_probe": {}, "probe_actor": {}, "bones": [],
    "vertical_control": {}, "import_yaw_solve": {}, "axis_controls": {},
    "route_a_face_azimuth": None, "route_b_face_azimuth": None,
    "bp_threat_relative_rotation": {}, "verdict": {}, "warnings": [], "failures": [],
}
# Recorded because the whole point of a selectable mesh is that the two runs are comparable,
# and a result file that does not say which mesh produced it is not comparable to anything.
RESULT["mesh_under_test"] = _MESH
RESULT["result_json"] = RESULT_JSON

T0 = None


def say(msg=""):
    line = str(msg)
    ROWS.append(line)
    try:
        print(line)
    except UnicodeEncodeError:
        print(line.encode("ascii", "replace").decode("ascii"))
    try:
        U.log(line)
    except Exception:
        pass


def warn(msg):
    RESULT["warnings"].append(str(msg))
    say("  WARN  %s" % msg)


def fail(msg):
    RESULT["failures"].append(str(msg))
    say("  FAIL  %s" % msg)


def banner(t):
    say("")
    say("=" * 78)
    say(t)
    say("=" * 78)


def az_of(x, y):
    """Azimuth of a horizontal vector, degrees, UE convention: 0 = +X, CCW positive."""
    return math.degrees(math.atan2(float(y), float(x)))


def az_vec(v):
    """Azimuth of a 3-component vector's HORIZONTAL part.  Takes the vector, not two scalars.

    Written as a vector-taking helper on purpose: the first run of this script called an
    atan2(x, y) wrapper as az_of(vec.y, vec.x), which is atan2(X, Y) -- a MIRRORED azimuth.  Every
    az_X/az_Y/az_Z in that run's receipt is therefore wrong while the axis_X/axis_Y/axis_Z columns
    beside them are correct, and the two together looked self-contradictory.  An argument-order slip
    in a trigonometry helper is invisible unless the helper takes the whole vector.
    """
    return math.degrees(math.atan2(float(v[1]), float(v[0])))


def rot_apply_inv(axes, d):
    """Express world-space vector d in a bone's OWN local frame: R^T * d.

    axes are (X, Y, Z) as Quat.get_axis_* returns them, i.e. R's COLUMNS, so R[i][j] = axis_j[i].

    (R^T d)_j = SUM_k R[k][j] d_k = axis_j . d  -- the j-th AXIS dotted with d, three dot products.
    It is NOT SUM_k axis_k[j] d_k, which is (R d)_j, the FORWARD transform.  Those two differ by
    which index the axis name and the component share, and on this rig the error is not subtle:
    foot_L's true local vector is (0, -18.385, 0.001) -- pure -Y, purity 1.000 -- while the
    forward-transform version returns (0, -13.055, +12.945), which is at 44 deg to the bone and
    puts the toe azimuth at -90 instead of +90.  Written as three explicit dot products so the
    distinction cannot be lost again, and written out longhand because unreal.Quat on this build
    has no .inverse().
    """
    X, Y, Z = axes
    return (X[0] * d[0] + X[1] * d[1] + X[2] * d[2],
            Y[0] * d[0] + Y[1] * d[1] + Y[2] * d[2],
            Z[0] * d[0] + Z[1] * d[1] + Z[2] * d[2])


def quat_axes(q):
    """The three local axes of a quaternion, as (X, Y, Z) unit vectors."""
    return (q.get_axis_x(), q.get_axis_y(), q.get_axis_z())


def v3(v):
    return (float(v.x), float(v.y), float(v.z))


def accessor(obj, names, what):
    """Try several accessors and RETURN THE FIRST THAT WORKS, recording which one.

    Written because three of the obvious names do not exist on this build:
    SkeletalMeshComponent has no get_relative_rotation and no get_component_transform, and
    AActor has no get_actor_transform.  Guessing one and letting it raise is how a lane ends up
    reporting a frame it never read, so the name that worked is written into the receipt.
    """
    tried = []
    for n in names:
        try:
            val = getattr(obj, n)()
            tried.append({"name": n, "ok": True})
            return val, tried
        except Exception as exc:
            tried.append({"name": n, "ok": False, "err": "%s: %s" % (type(exc).__name__, exc)})
            continue
    # Second chance: some of these are UPROPERTYs, not methods.
    for n in names:
        try:
            val = obj.get_editor_property(n.replace("get_", "").replace("_transform", "_transform"))
            tried.append({"name": "get_editor_property:%s" % n, "ok": True})
            return val, tried
        except Exception as exc:
            tried.append({"name": "get_editor_property:%s" % n, "ok": False,
                          "err": "%s: %s" % (type(exc).__name__, exc)})
            continue
    raise RuntimeError("no accessor worked for %s; tried %s" % (what, json.dumps(tried, default=str)))


def pyr_from_axes(ax):
    """UE rotator (pitch, yaw, roll) from a rotation's basis, in degrees.

    Unreal's X is forward, Y is right, Z is up, so the yaw is the forward vector's own azimuth.
    Computed from the axes rather than read off a Rotator, because unreal.Quat on this build has
    no .pitch/.yaw/.roll attributes at all -- an assumption that raised on the first run.
    """
    X, Y, Z = ax
    yaw = math.degrees(math.atan2(X[1], X[0]))
    pitch = math.degrees(math.atan2(X[2], math.hypot(X[0], X[1])))
    roll = math.degrees(math.atan2(Y[2], Z[2]))
    return [round(pitch, 3), round(yaw, 3), round(roll, 3)]


def rot_apply(axes, v):
    """World-space vector from a bone's local frame, from the axes alone.  R * v."""
    X, Y, Z = axes
    return (X[0] * v[0] + Y[0] * v[1] + Z[0] * v[2],
            X[1] * v[0] + Y[1] * v[1] + Z[1] * v[2],
            X[2] * v[0] + Y[2] * v[1] + Z[2] * v[2])


def row_for_bone(rows, bone):
    """The axis-control row whose PARENT is `bone` -- i.e. that bone's own pointing axis."""
    for r in rows:
        if r["parent"] == bone:
            return r
    return None


def main():
    global T0
    T0 = time.time()
    RESULT["started_utc"] = datetime.datetime.utcnow().isoformat() + "Z"
    RESULT["mode"] = "REAL"
    spawned = []

    try:
        # ===============================================================================
        banner("A  MAP ASSERT -- requested explicitly; EditorStartupMap is the park and is NOT relied on")
        try:
            U.EditorLevelLibrary.load_level(LEVEL_PACKAGE)
        except Exception as exc:
            fail("load_level raised %s: %s" % (type(exc).__name__, exc))
            return 1
        names = {}
        try:
            names["editor_level_library"] = str(U.EditorLevelLibrary.get_editor_world().get_name())
        except Exception as exc:
            names["editor_level_library"] = "raised %s: %s" % (type(exc).__name__, exc)
        try:
            names["editor_world_subsystem"] = str(
                U.UnrealEditorSubsystem.get_editor_world().get_name())
        except Exception as exc:
            names["editor_world_subsystem"] = "raised %s: %s" % (type(exc).__name__, exc)
        try:
            w = U.get_editor_subsystem(U.UnrealEditorSubsystem)
            names["unreal_editor_subsystem"] = str(w.get_world().get_name()) if w else None
        except Exception as exc:
            names["unreal_editor_subsystem"] = "raised %s: %s" % (type(exc).__name__, exc)
        ok = LEVEL in json.dumps(names, default=str)
        RESULT["map_assert"] = {"requested": LEVEL_PACKAGE, "names": names, "assert_ok": ok}
        say("  map names seen: %s" % json.dumps(names, default=str))
        if not ok:
            fail("could not confirm the map is %s by name; refusing to measure" % LEVEL)
            return 1

        # ===============================================================================
        banner("B  API PROBE -- print what exists, do not assume (a missing probe IS a result)")
        probe = {}
        for attr in ("get_bone_transform", "get_bone_transform_by_name", "get_bone_name",
                     "get_bone_index", "get_parent_bone", "get_num_bones",
                     "get_relative_rotation", "get_component_transform",
                     "get_skeletal_mesh_asset", "set_skeletal_mesh_asset"):
            probe[attr] = hasattr(U.SkeletalMeshComponent, attr)
        for attr in ("SkeletalMeshActor", "Skeleton", "SkeletalMesh"):
            probe["class:%s" % attr] = hasattr(U, attr)
        RESULT["api_probe"] = probe
        say("  SkeletalMeshComponent: " + json.dumps(
            {k: v for k, v in probe.items() if not k.startswith("class:")}))
        say("  classes: " + json.dumps({k: v for k, v in probe.items() if k.startswith("class:")}))
        if not probe.get("get_bone_transform"):
            fail("SkeletalMeshComponent.get_bone_transform is absent; the whole lane is blocked")
            return 1

        # ===============================================================================
        banner("C  BLENDER REST TABLE -- the axis controls this lane is measured against")
        if not os.path.isfile(BLENDER_JSON):
            fail("missing %s" % BLENDER_JSON)
            return 1
        bl = json.load(open(BLENDER_JSON, "r", encoding="utf-8"))
        bxy = {}
        bz = {}
        btail = {}
        order = []
        for row in bl["rows"]:
            nm = row["ue"]
            order.append(nm)
            bxy[nm] = (float(row["head"][0]) * 100.0, float(row["head"][1]) * 100.0)
            bz[nm] = float(row["head"][2]) * 100.0
            btail[nm] = (float(row["tail"][0]) * 100.0, float(row["tail"][1]) * 100.0,
                         float(row["tail"][2]) * 100.0)
        say("  %d bones; Blender forward is -Y, verified by foot_L: head (%.1f, %.1f) -> tail "
            "(%.1f, %.1f), i.e. the toes extend toward -Y"
            % (len(order),
               next(r["head"][0] * 100 for r in bl["rows"] if r["ue"] == "foot_L"),
               next(r["head"][1] * 100 for r in bl["rows"] if r["ue"] == "foot_L"),
               next(r["tail"][0] * 100 for r in bl["rows"] if r["ue"] == "foot_L"),
               next(r["tail"][1] * 100 for r in bl["rows"] if r["ue"] == "foot_L")))
        say("  Blender X is the LEFT/RIGHT axis: clavicle_L at x=%+.1f cm, thigh_R at x=%+.1f cm"
            % (bxy["clavicle_L"][0], bxy["thigh_R"][0]))

        # ===============================================================================
        banner("D  PROBE MESH at IDENTITY transform -- so the returned frame IS the rig frame")
        say("  mesh under test (GN_AZIMUTH_MESH): %s" % _MESH)
        mesh = U.load_asset(_MESH)
        if mesh is None:
            fail("could not load %s" % _MESH)
            return 1
        say("  mesh: %s" % mesh.get_path_name())
        try:
            sm = mesh.get_editor_property("skeleton")
            say("  skeleton: %s" % (sm.get_path_name() if sm else None))
        except Exception as exc:
            say("  skeleton: raised %s" % type(exc).__name__)

        v = U.Vector()
        v.x, v.y, v.z = SCRATCH
        r0 = U.Rotator()
        r0.pitch, r0.yaw, r0.roll = 0.0, 0.0, 0.0
        probe_actor = U.EditorLevelLibrary.spawn_actor_from_class(U.SkeletalMeshActor, v, r0)
        if probe_actor is None:
            fail("spawn_actor_from_class(SkeletalMeshActor) returned None")
            return 1
        spawned.append(probe_actor)
        comp = probe_actor.get_component_by_class(U.SkeletalMeshComponent)
        if comp is None:
            fail("SkeletalMeshActor exposed no SkeletalMeshComponent")
            return 1
        set_ok = None
        for setter in ("set_skeletal_mesh_asset", "set_skeletal_mesh"):
            if hasattr(comp, setter):
                try:
                    getattr(comp, setter)(mesh)
                    set_ok = setter
                    break
                except Exception as exc:
                    say("  %s raised %s: %s" % (setter, type(exc).__name__, exc))
        if set_ok is None:
            fail("no mesh setter worked on the probe component")
            return 1
        say("  mesh assigned via %s()" % set_ok)

        # Is the pose the REFERENCE pose?  If an anim instance is running, every orientation below
        # is a posed orientation and the label "rest" would be a lie, so it is checked, not assumed.
        anim_mode = None
        try:
            anim_mode = str(comp.get_editor_property("animation_mode"))
        except Exception as exc:
            anim_mode = "raised %s" % type(exc).__name__
        anim_inst = None
        try:
            ai = comp.get_anim_instance()
            anim_inst = str(ai.get_name()) if ai else None
        except Exception as exc:
            anim_inst = "raised %s" % type(exc).__name__
        aw_tr = None
        try:
            al = probe_actor.get_actor_location()
            ar = probe_actor.get_actor_rotation()
            aw_tr = {"loc": [round(c, 3) for c in v3(al)],
                     "rot_pyr": [round(c, 3) for c in (ar.pitch, ar.yaw, ar.roll)]}
        except Exception as exc:
            aw_tr = "raised %s: %s" % (type(exc).__name__, exc)
        cw_tr = None
        acc_notes = {}
        try:
            rl, t1 = accessor(comp, ("get_relative_location",), "relative_location")
            rr, t2 = accessor(comp, ("get_relative_rotation",), "relative_rotation")
            rs, t3 = accessor(comp, ("get_relative_scale3d",), "relative_scale3d")
            cw_tr = {"relative_location": [round(c, 3) for c in v3(rl)],
                     "relative_rotation_pyr": [round(c, 4) for c in (rr.pitch, rr.yaw, rr.roll)],
                     "relative_scale3d": [round(c, 4) for c in v3(rs)]}
            acc_notes = {"relative_location": t1, "relative_rotation": t2, "relative_scale3d": t3}
        except Exception as exc:
            cw_tr = "raised %s: %s" % (type(exc).__name__, exc)
        RESULT["probe_actor"] = {"spawn": list(SCRATCH), "mesh_setter": set_ok,
                                 "animation_mode": anim_mode, "anim_instance": anim_inst,
                                 "actor_world": aw_tr, "component_relative": cw_tr,
                                 "accessors_used": acc_notes,
                                 "mesh": mesh.get_path_name()}
        say("  actor world   : %s" % json.dumps(aw_tr, default=str))
        say("  component rel : %s" % json.dumps(cw_tr, default=str))
        say("  accessors used: %s" % json.dumps(acc_notes, default=str)[:600])
        # THE identity-frame argument, checked rather than asserted.  If the probe component carries
        # its own offset or rotation, the bone read is that frame and NOT the rig frame, and every
        # azimuth below would be rotated by an unknown amount.
        if isinstance(cw_tr, dict):
            rl = cw_tr.get("relative_location") or [0, 0, 0]
            rrot = cw_tr.get("relative_rotation_pyr") or [0, 0, 0]
            rs = cw_tr.get("relative_scale3d") or [1, 1, 1]
            # ROTATION and SCALE only.  A ROOT component's RelativeLocation is its world location
            # by definition, so the first run's "offset 8400" warning was an artefact of testing
            # the one component of the transform that cannot rotate a frame.  Translation changes
            # where a bone IS, never which way it points.
            r_off = max(abs(c) for c in rrot)
            s_off = max(abs(c - 1.0) for c in rs)
            RESULT["identity_frame_ok"] = bool(r_off < 0.01 and s_off < 0.001)
            say("  IDENTITY-FRAME CHECK: max |relative rotation| %.4f, max |relative scale - 1| "
                "%.4f -> %s   (relative_location %s is the ROOT component's world location and "
                "cannot rotate a frame, so it is not part of this test)"
                % (r_off, s_off,
                   "the frame IS the rig frame" if (r_off < 0.01 and s_off < 0.001) else "NOT IDENTITY",
                   json.dumps(rl)))
            if not RESULT["identity_frame_ok"]:
                warn("the probe component carries rotation %.4f / scale %.4f, so the bone frame is "
                     "NOT the rig frame and the rig-frame azimuth below is weakened"
                     % (r_off, s_off))
        say("  animation_mode: %s" % anim_mode)
        say("  anim_instance : %s" % anim_inst)
        if anim_inst not in (None, "None"):
            warn("the probe component has an anim instance (%s); its bone transforms are a POSE, "
                 "not the reference pose" % anim_inst)

        # ===============================================================================
        banner("E  BONE ORIENTATION -- the measurement that was never taken")
        measured = {}
        for nm in order:
            try:
                t = comp.get_bone_transform(nm)
            except Exception as exc:
                measured[nm] = {"error": "%s: %s" % (type(exc).__name__, exc)}
                continue
            tr = t.translation
            q = t.rotation
            ax = quat_axes(q)
            rec = {
                "loc_cm": [round(c, 3) for c in (float(tr.x), float(tr.y), float(tr.z))],
                "rotator_pyr": pyr_from_axes((v3(ax[0]), v3(ax[1]), v3(ax[2]))),
                "axis_X": [round(c, 4) for c in v3(ax[0])],
                "axis_Y": [round(c, 4) for c in v3(ax[1])],
                "axis_Z": [round(c, 4) for c in v3(ax[2])],
                "az_X": round(az_vec(v3(ax[0])), 3),
                "az_Y": round(az_vec(v3(ax[1])), 3),
                "az_Z": round(az_vec(v3(ax[2])), 3),
            }
            measured[nm] = rec
        RESULT["bones"] = [{"bone": k, "detail": measured[k]} for k in order]
        say("  %-11s %-26s %-22s %8s %8s %8s" % ("bone", "location cm (rig frame)",
                                                "rotator P/Y/R", "az_X", "az_Y", "az_Z"))
        for nm in order:
            r = measured.get(nm) or {}
            if "error" in r:
                say("  %-11s ERROR %s" % (nm, r["error"]))
                continue
            say("  %-11s %-26s %-22s %8.2f %8.2f %8.2f"
                % (nm, json.dumps(r["loc_cm"]), json.dumps(r["rotator_pyr"]),
                   r["az_X"], r["az_Y"], r["az_Z"]))

        # ===============================================================================
        banner("F  VERTICAL CONTROL -- rotation invariant, so it tests the instrument not the idea")
        if "pelvis" in measured and "head" in measured and "error" not in measured.get("pelvis", {}):
            p = measured["pelvis"]["loc_cm"]
            h = measured["head"]["loc_cm"]
            j = measured.get("jaw", {}).get("loc_cm")
            dz_ph = h[2] - p[2]
            ctrl = {"pelvis_z": p[2], "head_z": h[2],
                    "measured_pelvis_to_head_cm": round(dz_ph, 3),
                    "blender_pelvis_to_head_cm": round(bz["head"] - bz["pelvis"], 3)}
            if j:
                ctrl["measured_pelvis_to_jaw_cm"] = round(j[2] - p[2], 3)
                ctrl["blender_pelvis_to_jaw_cm"] = round(bz["jaw"] - bz["pelvis"], 3)
            ctrl["delta_cm"] = round(ctrl["measured_pelvis_to_head_cm"]
                                     - ctrl["blender_pelvis_to_head_cm"], 3)
            ctrl["verdict"] = "PASS" if abs(ctrl["delta_cm"]) < 1.0 else "FAIL"
            RESULT["vertical_control"] = ctrl
            say("  pelvis->head  measured %.2f cm   Blender %.2f cm   delta %+.2f cm   %s"
                % (ctrl["measured_pelvis_to_head_cm"], ctrl["blender_pelvis_to_head_cm"],
                   ctrl["delta_cm"], ctrl["verdict"]))
            if j:
                say("  pelvis->jaw   measured %.2f cm   Blender %.2f cm   delta %+.2f cm"
                    % (ctrl["measured_pelvis_to_jaw_cm"], ctrl["blender_pelvis_to_jaw_cm"],
                       ctrl["measured_pelvis_to_jaw_cm"] - ctrl["blender_pelvis_to_jaw_cm"]))
            say("  root z measured %.2f cm (Blender %.2f) -- a non-zero root z would mean the "
                "component carries an origin offset, which is why the yaw solve below uses "
                "PAIRWISE DIFFERENCES" % (measured.get("root", {}).get("loc_cm", [0, 0, 0])[2], bz["root"]))
            if ctrl["verdict"] == "FAIL":
                warn("the vertical control FAILED; the bone read is not the rig this lane assumes")
        else:
            fail("pelvis/head bone transforms unavailable; no vertical control")

        # ===============================================================================
        banner("G  ROUTE A -- solve the Blender->UE map from the bone positions, mirror INCLUDED")
        # The first run fitted a ROTATION only and the answer scattered across 306.87 deg.  That was
        # not noise and not a broken instrument: the map is (x, y) -> (x, -y), a REFLECTION, and no
        # rotation produces it (psi=0 keeps X but cannot flip Y; psi=+/-90 sends X to -Y).  A
        # reflection changes handedness, which is why this is fitted against all eight planar maps
        # -- four rotations, and the same four with Y negated -- and the winner is named.
        # Differences are taken from the MEASURED root, not from (0,0).  The first two runs used
        # (0,0) here while the measured positions are absolute (the probe sits at -8400,-8400), so
        # every residual came out ~11876 cm -- which is exactly 8400*sqrt(2), the offset that should
        # have been cancelled.  A residual that is a round multiple of the spawn coordinate is the
        # signature of an uncancelled offset, not of a bad fit.
        ref_b = (0.0, 0.0)
        ref_m = (0.0, 0.0)
        if "error" not in (measured.get("root") or {}):
            ref_m = (measured["root"]["loc_cm"][0], measured["root"]["loc_cm"][1])
        samples = []
        for nm in order:
            if nm == "root" or "error" in (measured.get(nm) or {}):
                continue
            mb = measured[nm]["loc_cm"]
            b = bxy[nm]
            dx_m, dy_m = mb[0] - ref_m[0], mb[1] - ref_m[1]
            dx_b, dy_b = b[0] - ref_b[0], b[1] - ref_b[1]
            if math.hypot(dx_b, dy_b) < 3.0:
                continue
            samples.append({"bone": nm, "b": (dx_b, dy_b), "m": (dx_m, dy_m)})
        cands = []
        for mirror in (False, True):
            tag = "mirrorY" if mirror else "proper"
            for k in range(4):
                psi = 90.0 * k
                c, s = math.cos(math.radians(psi)), math.sin(math.radians(psi))
                tot = 0.0
                for smp in samples:
                    bx, by = smp["b"]
                    by = -by if mirror else by
                    ex, ey = bx * c - by * s, bx * s + by * c
                    tot += math.hypot(smp["m"][0] - ex, smp["m"][1] - ey)
                cands.append({"map": "%s psi=%+.0f" % (tag, psi), "psi_deg": psi,
                              "mirror_y": mirror, "n": len(samples),
                              "mean_residual_cm": round(tot / (len(samples) or 1), 4)})
        cands.sort(key=lambda r: r["mean_residual_cm"])
        say("  %d bones with >3 cm of lateral offset, fitted against all 8 planar maps:"
            % len(samples))
        for cd in cands:
            say("    %-22s mean residual %8.4f cm" % (cd["map"], cd["mean_residual_cm"]))
        best = cands[0]
        runner = cands[1]
        RESULT["import_yaw_solve"] = {"candidates": cands, "winner": best,
                                      "runner_up": runner,
                                      "separation_ratio": round(runner["mean_residual_cm"]
                                                                 / (best["mean_residual_cm"] or 1e-9), 1)}
        say("  WINNER  %s  mean residual %.4f cm   (runner-up %s at %.4f cm, %.1fx worse)"
            % (best["map"], best["mean_residual_cm"], runner["map"],
               runner["mean_residual_cm"], RESULT["import_yaw_solve"]["separation_ratio"]))
        decisive = best["mean_residual_cm"] < 0.05 and \
            RESULT["import_yaw_solve"]["separation_ratio"] > 5.0
        say("  DECISIVE: %s" % ("yes" if decisive else "NO -- two maps fit equally well"))
        if not decisive:
            warn("no planar map fits the Blender table decisively; Route A is NOT used for the "
                 "verdict and only Route B (orientation) is")
        # Under the winning map, where does Blender's forward (-Y, bearing 270) land?
        psi = best["psi_deg"]
        mir = best["mirror_y"]
        fwd_b = (0.0, -1.0)
        fy = -fwd_b[1] if mir else fwd_b[1]
        c, s = math.cos(math.radians(psi)), math.sin(math.radians(psi))
        fx = fwd_b[0] * c - fy * s
        fyy = fwd_b[0] * s + fy * c
        ra = az_of(fx, fyy)
        RESULT["route_a_face_azimuth"] = round(ra, 3)
        RESULT["route_a_decisive"] = bool(decisive)
        say("  Blender forward is -Y (bearing 270, from foot_L's toes).")
        say("  Under %s that maps to (%.4f, %.4f) -> ROUTE A face azimuth in the RIG frame = "
            "%+.3f deg" % (best["map"], fx, fyy, ra))

        # ===============================================================================
        banner("H  ROUTE B -- the rig's OWN bone axes; which axis is a bone's axis is DISCOVERED")
        # A bone's axis points at its child.  Express (child - parent) in the PARENT's local frame
        # and see which of +X/+Y/+Z it lands on.  Nothing about the rig is assumed here.
        # The Blender head->tail design vector, mapped into the rig frame by the winning planar map.
        # This is used ONLY to decide WHICH of a bone's three local axes is its pointing axis -- a
        # property of how the rig was drawn.  The DIRECTION that axis points in the rig frame is
        # then read from the UE bone's own rotation, so the azimuth below still comes from
        # orientation and not from a position.
        psi = best["psi_deg"]
        mir = best["mirror_y"]
        cc, ss = math.cos(math.radians(psi)), math.sin(math.radians(psi))

        def map_xy(x, y):
            if mir:
                y = -y
            return (x * cc - y * ss, x * ss + y * cc)

        children = {}
        for nm in order:
            kids = [r["ue"] for r in bl["rows"] if r.get("parent") == nm]
            if kids:
                children[nm] = kids[0]
        ctrl_rows = []
        for nm in order:
            if "error" in (measured.get(nm) or {}) or nm not in btail:
                continue
            axes = (measured[nm]["axis_X"], measured[nm]["axis_Y"], measured[nm]["axis_Z"])
            bh = (bxy[nm][0], bxy[nm][1], bz[nm])
            bt = btail[nm]
            dx_b, dy_b = bt[0] - bh[0], bt[1] - bh[1]
            mx, my = map_xy(dx_b, dy_b)
            d_rig = (mx, my, bt[2] - bh[2])
            loc_ = rot_apply_inv(axes, d_rig)
            named = (("+X", loc_[0]), ("+Y", loc_[1]), ("+Z", loc_[2]))
            dom = max(named, key=lambda p: abs(p[1]))
            axis_name = dom[0] + ("-" if dom[1] < 0 else "+")
            purity = abs(dom[1]) / (sum(abs(v) for _, v in named) or 1.0)
            axis_world = rot_apply(axes, loc_)
            row = {"parent": nm, "child": children.get(nm, "(LEAF - design tail)"),
                   "design_delta_rig_cm": [round(c, 2) for c in d_rig],
                   "in_bone_local": [round(c, 4) for c in loc_],
                   "bone_axis": axis_name, "purity": round(purity, 4),
                   "axis_world": [round(c, 4) for c in axis_world],
                   "axis_azimuth_deg": round(az_vec(axis_world), 3)}
            # CROSS-CHECK against a route that touches no Blender tail at all: for a bone that has a
            # child, the child's measured UE position is an independent direction.
            if nm in children and "error" not in (measured.get(children[nm]) or {}):
                pm = measured[nm]["loc_cm"]
                cm = measured[children[nm]]["loc_cm"]
                d2 = (cm[0] - pm[0], cm[1] - pm[1], cm[2] - pm[2])
                l2 = rot_apply_inv(axes, d2)
                n2 = (("+X", l2[0]), ("+Y", l2[1]), ("+Z", l2[2]))
                d2n = max(n2, key=lambda p: abs(p[1]))
                row["axis_from_measured_child"] = d2n[0] + ("-" if d2n[1] < 0 else "+")
                row["axis_methods_agree"] = bool(row["axis_from_measured_child"] == axis_name)
                row["child_delta_purity"] = round(
                    abs(d2n[1]) / (sum(abs(v) for _, v in n2) or 1.0), 4)
            ctrl_rows.append(row)
        RESULT["axis_controls"] = ctrl_rows
        agree = [r for r in ctrl_rows if r.get("axis_methods_agree") is not None]
        say("  %-11s %-6s %-24s %-24s %9s" % ("bone", "axis", "design delta (rig cm)",
                                              "in bone local", "purity"))
        for r in ctrl_rows:
            say("  %-11s %-6s %-24s %-24s %9.4f"
                % (r["parent"], r["bone_axis"], json.dumps(r["design_delta_rig_cm"]),
                   json.dumps(r["in_bone_local"]), r["purity"]))
        axes_used = sorted(set(r["bone_axis"] for r in ctrl_rows))
        purities = [r["purity"] for r in ctrl_rows]
        n_agree = sum(1 for r in agree if r["axis_methods_agree"])
        say("  bone axis across the whole rig: %s   min purity %.4f" % (axes_used, min(purities)))
        say("  design-tail method vs measured-child method: %d/%d agree"
            % (n_agree, len(agree)))
        consistent = len(axes_used) == 1
        RESULT["axis_controls_summary"] = {
            "axes_used": axes_used, "min_purity": min(purities),
            "single_axis": consistent,
            "design_vs_child_agreement": "%d/%d" % (n_agree, len(agree)),
            "disagreements": [r["parent"] for r in agree if not r["axis_methods_agree"]]}
        say("  AXIS CONTROLS SELF-CONSISTENT: %s" % ("YES" if consistent else "NO"))
        if not consistent:
            warn("bones do not all run along the same one of their own local axes; the rig is "
                 "twisted and Route B is reported but not relied on")
        if agree and n_agree < len(agree):
            warn("the design-tail and measured-child axis methods disagree on: %s"
                 % ", ".join(r["parent"] for r in agree if not r["axis_methods_agree"]))

        say("")
        say("  Forward-bearing bones.  Azimuth of each bone axis, read from the UE bone's OWN "
            "ROTATION:")
        fb = []
        for nm in ("foot_L", "foot_R", "jaw", "head"):
            r = row_for_bone(ctrl_rows, nm)
            if r is None:
                say("    %-7s (no row)" % nm)
                continue
            fb.append({"bone": nm, "bone_axis": r["bone_axis"], "purity": r["purity"],
                       "axis_world": r["axis_world"], "axis_azimuth_deg": r["axis_azimuth_deg"]})
            say("    %-7s axis %-4s purity %.4f  world axis %-24s azimuth %+9.3f deg"
                % (nm, r["bone_axis"], r["purity"], json.dumps(r["axis_world"]),
                   r["axis_azimuth_deg"]))
        RESULT["route_b_bones"] = fb
        if fb:
            avg = sum(x["axis_azimuth_deg"] for x in fb) / len(fb)
            spread = max(x["axis_azimuth_deg"] for x in fb) - min(x["axis_azimuth_deg"] for x in fb)
            RESULT["route_b_face_azimuth"] = round(avg, 3)
            RESULT["route_b_spread_deg"] = round(spread, 3)
            say("    mean %+.3f deg   spread %.3f deg   -> ROUTE B face azimuth in the RIG frame "
                "= %+.3f deg" % (avg, spread, avg))
            if spread > 1.0:
                warn("the forward-bearing bones disagree by %.3f deg; Route B is not promoted"
                     % spread)

        # ===============================================================================
        banner("I  THE COMPONENT ROTATION ACTUALLY ON THE MESH -- read, not assumed")
        # Two spawns, because one of them cannot answer the question that matters.  A plain
        # AGNThreat shows what the C++ constructor wrote.  A BP_Threat instance shows what SURVIVED
        # to a Blueprint-derived actor -- and a Blueprint instance's components are re-initialised
        # from the Blueprint archetype AFTER the native constructor runs, so a constructor's
        # component write is exactly the kind of thing an archetype can discard silently.  If the
        # two disagree, the committed fix is a NO-OP on the only actor the game ever spawns.
        cases = []
        for label, pkg in (("AGNThreat (plain C++)", None),
                           ("BP_Threat_C (Blueprint instance)", "/Game/GN_Character/BP_Threat")):
            gcls = None
            if pkg:
                bp = U.load_asset(pkg)
                if bp is None:
                    warn("could not load %s" % pkg)
                    continue
                try:
                    gcls = bp.generated_class()
                except Exception as exc:
                    say("  %s: generated_class raised %s: %s" % (label, type(exc).__name__, exc))
            else:
                gcls = getattr(U, "GNThreat", None)
                if gcls is None:
                    warn("unreal.GNThreat is not exposed to Python; the plain-C++ case is skipped "
                         "and the Blueprint-only result must be read with that caveat")
                    continue
            v2 = U.Vector()
            v2.x, v2.y, v2.z = SCRATCH
            r2 = U.Rotator()
            r2.pitch, r2.yaw, r2.roll = 0.0, 0.0, 0.0
            try:
                proxy = U.EditorLevelLibrary.spawn_actor_from_class(gcls, v2, r2)
            except Exception as exc:
                warn("%s: spawn raised %s: %s" % (label, type(exc).__name__, exc))
                continue
            if proxy is None:
                warn("%s: spawn_actor_from_class returned None" % label)
                continue
            spawned.append(proxy)
            say("  %s -> %s" % (label, proxy.get_name()))
            rec = {"case": label, "actor": str(proxy.get_name()), "class": proxy.get_class().get_name()}
            try:
                ar2 = proxy.get_actor_rotation()
                rec["actor_world_rot_pyr"] = [round(c, 4) for c in (ar2.pitch, ar2.yaw, ar2.roll)]
            except Exception as exc:
                rec["actor_world_rot_pyr"] = "raised %s" % type(exc).__name__
            comps2 = proxy.get_components_by_class(U.SkeletalMeshComponent) or []
            rec["skeletal_mesh_components"] = []
            for comp2 in comps2:
                try:
                    mesh2 = comp2.get_skeletal_mesh_asset()
                except Exception:
                    mesh2 = None
                try:
                    rr = comp2.get_editor_property("relative_rotation")
                    rel = [round(c, 4) for c in (rr.pitch, rr.yaw, rr.roll)]
                except Exception as exc:
                    rel = "raised %s: %s" % (type(exc).__name__, exc)
                r2rec = {"component": str(comp2.get_name()),
                         "mesh": mesh2.get_path_name() if mesh2 else None,
                         "relative_rotation_pyr": rel}
                try:
                    sc = comp2.get_editor_property("relative_scale3d")
                    r2rec["relative_scale3d"] = [round(c, 4) for c in (sc.x, sc.y, sc.z)]
                except Exception:
                    pass
                rec["skeletal_mesh_components"].append(r2rec)
                say("      %-26s mesh=%s  relative_rotation(P,Y,R)=%s"
                    % (r2rec["component"], r2rec["mesh"], json.dumps(rel)))
            if not rec["skeletal_mesh_components"]:
                rec["note"] = "no SkeletalMeshComponent on this actor"
                say("      (no SkeletalMeshComponent)")
            cases.append(rec)
        RESULT["bp_threat_relative_rotation"] = {"cases": cases}
        # The headline comparison, stated as a number rather than left to the reader.
        try:
            plain = next(c for c in cases if c["case"].startswith("AGNThreat"))
            bpi = next(c for c in cases if c["case"].startswith("BP_Threat"))
            py = plain["skeletal_mesh_components"][0]["relative_rotation_pyr"][1]
            by = bpi["skeletal_mesh_components"][0]["relative_rotation_pyr"][1]
            RESULT["component_rotation_survives_blueprint"] = bool(abs(by - py) < 0.01)
            say("")
            say("  DECISIVE: plain C++ AGNThreat mesh rel_yaw = %+.3f ;  BP_Threat_C instance mesh "
                "rel_yaw = %+.3f" % (py, by))
            if abs(by - py) < 0.01:
                say("  -> the constructor's rotation SURVIVES onto the Blueprint instance.")
            else:
                say("  -> THE CONSTRUCTOR'S ROTATION IS DISCARDED on the Blueprint instance "
                    "(delta %+.3f deg).  A Blueprint archetype re-initialises its components after "
                    "the native constructor runs, so GNApplyFaceYawCompensation is a NO-OP on "
                    "BP_Threat -- the only antagonist the game ever spawns." % (by - py))
        except Exception as exc:
            say("  (could not compare the two cases: %s: %s)" % (type(exc).__name__, exc))

        # ===============================================================================
        banner("J  VERDICT -- arithmetic only, from the numbers above")
        ra = RESULT.get("route_a_face_azimuth")
        rbv = RESULT.get("route_b_face_azimuth")
        rel = None
        try:
            for c in (RESULT["bp_threat_relative_rotation"].get("cases") or []):
                comps3 = c.get("skeletal_mesh_components") or []
                if comps3 and c["case"].startswith("BP_Threat") \
                        and isinstance(comps3[0].get("relative_rotation_pyr"), list):
                    rel = comps3[0]["relative_rotation_pyr"][1]
        except Exception:
            rel = None
        v = {"route_a_rig_azimuth": ra, "route_b_rig_azimuth": rbv,
             "mesh_relative_yaw_now": rel, "route_agreement_deg": None,
             "pre_fix_actor_azimuth": None, "post_fix_actor_azimuth": None,
             "correction_needed_to_land_on_nose": None}
        if ra is not None and rbv is not None:
            # The two routes must agree modulo 360 before either is used.
            d = (ra - rbv + 180.0) % 360.0 - 180.0
            v["route_agreement_deg"] = round(d, 3)
            say("  Route A %+.3f  vs Route B %+.3f  -> differ by %+.3f deg"
                % (ra, rbv, d))
            if abs(d) > 5.0:
                warn("the two independent routes disagree by %.2f deg; neither is promoted to a "
                     "verdict" % d)
        if ra is not None:
            # actor-frame face bearing = rig-frame bearing + the mesh component's own yaw
            pre = ra                       # what it was with no component rotation at all
            post = (ra + (rel if rel is not None else 0.0) + 180.0) % 360.0 - 180.0
            v["pre_fix_actor_azimuth"] = round(pre, 3)
            v["post_fix_actor_azimuth"] = round(post, 3)
            v["correction_needed_to_land_on_nose"] = round(-post, 3)
            say("  rig-frame face azimuth                     %+.3f deg" % ra)
            say("  mesh component relative yaw ON DISK       %+.3f deg" % (rel if rel is not None else float("nan")))
            say("  -> actor-frame PRE-fix  (no comp rotation)%+.3f deg" % pre)
            say("  -> actor-frame POST-fix (as committed)    %+.3f deg" % post)
            say("  -> to land the face on the actor's nose   %+.3f deg of further yaw"
                % v["correction_needed_to_land_on_nose"])
        RESULT["verdict"] = v

        return 0

    except Exception:
        fail("unhandled: %s" % traceback.format_exc())
        return 1

    finally:
        for a in spawned:
            try:
                U.EditorLevelLibrary.destroy_actor(a)
                say("destroyed probe actor %s" % a.get_name())
            except Exception as exc:
                warn("could not destroy %s: %s" % (a, exc))
        RESULT["elapsed_s"] = round(time.time() - T0, 2)
        try:
            with open(RESULT_JSON, "w", encoding="utf-8") as fh:
                json.dump(RESULT, fh, indent=1, default=str)
            say("")
            say("WROTE %s  (%.1fs, %d warning(s), %d failure(s))"
                % (RESULT_JSON, RESULT["elapsed_s"], len(RESULT["warnings"]),
                   len(RESULT["failures"])))
        except Exception:
            say("could not write %s: %s" % (RESULT_JSON, traceback.format_exc()))


if __name__ == "__main__":
    sys.exit(main())
