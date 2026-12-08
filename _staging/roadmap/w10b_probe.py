# -*- coding: utf-8 -*-
r"""w10b_probe.py -- READ-ONLY: is there a Python write route to a 5.9 PhysicsAsset?

CONTEXT (Stage B, 2026-12-08)
  `rebuild_physics_v2.py` aborted rc=4 because `PhysicsAsset` exposes no
  `skeletal_body_setups` through either Python channel.  The orchestrator confirmed
  this is 5.9 BY DESIGN: `UPhysicsAsset::SkeletalBodySetups` is `UPROPERTY(instanced)`
  with NO editor specifier
  (`E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Classes\PhysicsEngine\PhysicsAsset.h:212-213`),
  so `get_editor_property` cannot see it; the plain-attribute channel that worked on
  5.8 (`design_physicsasset.md:524`) is absent on the 5.9-created asset.

WHAT THIS ANSWERS, AND NOTHING ELSE
  On a FRESHLY CREATED `GN_Grandpa_v43_PhysicsAsset`, inside a throwaway editor:
    1. `type(asset)` and the `dir()` entries matching body|setup|constraint;
    2. `get_editor_property` on every plausible member name, each result/exception kept;
    3. `unreal.new_object(unreal.SkeletalBodySetup, outer=pa)` -- can a body setup be
       constructed under the asset at all (plus a no-outer control for diagnosis).
  It SAVES NOTHING.  The launcher kills the editor with Stop-Process, so the disk
  state is unchanged (the target asset is absent before and after; verified).

WHAT IT DOES NOT DO
  It does not rebuild the physics asset, does not touch the live assets, and does not
  "fix" Stage B.  A negative result defers Stage B to a C++-helper lane
  (Plan B-C++ per `design_physicsasset.md:326`/`:677`).

The create call is the one Stage B proved:
`unreal.SkeletalMeshEditorSubsystem.create_physics_asset(mesh, True, 0)`
(`_staging/build/rebuild_physics_v2.py:934`, logged `CREATE returned=...` in
`_staging/physicsasset_v2_run1.log`).
"""

import os
import sys

sys.path.insert(0, r"E:\GNight\_staging\roadmap\w10a")

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

C.NO_AUTORUN = True

REPORT = r"E:\GNight\_staging\roadmap\w10b_probe.json"
MESH_PATH = "/Game/GN_Character/GN_Grandpa_v43"
TARGET = "/Game/GN_Character/GN_Grandpa_v43_PhysicsAsset"
PROP_CANDIDATES = ["skeletal_body_setups", "SkeletalBodySetups", "body_setups",
                   "skeletal_body_setup", "constraints", "constraint_setup"]


def exists():
    return bool(C.attempt("probe.exists",
                          lambda: unreal.EditorAssetLibrary.does_asset_exist(TARGET)))


def run():
    R = {"started": C.iso(), "target": TARGET, "saved": False}
    yield from C.wait_for(
        lambda: C.ew() is not None and C.current_level_path() is not None,
        900.0, "editor world ready")

    R["pre_exists"] = exists()
    if R["pre_exists"]:
        R["fatal"] = "target already exists -- refusing to create over it"
    else:
        mesh = C.attempt("probe.mesh",
                         lambda: unreal.EditorAssetLibrary.load_asset(MESH_PATH))
        R["mesh"] = (str(C.attempt("probe.mesh.path", lambda: mesh.get_path_name()))
                     if mesh is not None else None)
        if mesh is None:
            R["fatal"] = "mesh %s did not load" % MESH_PATH
        else:
            pa = None
            try:
                pa = unreal.SkeletalMeshEditorSubsystem.create_physics_asset(
                    mesh, True, 0)
            except Exception as exc:                      # noqa: BLE001
                R["create_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
            R["created"] = (str(C.attempt("probe.created.path",
                                          lambda: pa.get_path_name()))
                            if pa is not None else None)
            if pa is None:
                R.setdefault("fatal", "create_physics_asset returned None")
            else:
                R["py_type"] = str(type(pa))
                R["class"] = str(C.attempt("probe.class",
                                           lambda: pa.get_class().get_name()))
                R["dir_matches"] = sorted(
                    d for d in dir(pa)
                    if any(k in d.lower() for k in ("body", "setup", "constraint")))

                props = {}
                for name in PROP_CANDIDATES:
                    try:
                        v = pa.get_editor_property(name)
                        props[name] = {"ok": True, "type": str(type(v)),
                                       "repr": repr(v)[:240]}
                    except Exception as exc:              # noqa: BLE001
                        props[name] = {"ok": False,
                                       "error": "%s: %s"
                                                % (type(exc).__name__,
                                                   str(exc)[:240])}
                R["get_editor_property"] = props

                newobj = {}
                cls = getattr(unreal, "SkeletalBodySetup", None)
                newobj["class_present"] = cls is not None
                if cls is not None:
                    try:
                        obj = unreal.new_object(cls, outer=pa)
                        newobj["outer_pa"] = {"ok": True, "repr": repr(obj)[:240]}
                    except Exception as exc:              # noqa: BLE001
                        newobj["outer_pa"] = {"ok": False,
                                              "error": "%s: %s"
                                                       % (type(exc).__name__,
                                                          str(exc)[:400])}
                    try:
                        obj2 = unreal.new_object(cls)
                        newobj["no_outer"] = {"ok": True, "repr": repr(obj2)[:160]}
                    except Exception as exc:              # noqa: BLE001
                        newobj["no_outer"] = {"ok": False,
                                              "error": "%s: %s"
                                                       % (type(exc).__name__,
                                                          str(exc)[:400])}
                R["new_object"] = newobj

    R["post_exists_in_memory"] = exists()
    R["note"] = "NOT SAVED; the launcher kills the editor without saving"
    R["finished"] = C.iso()
    C.write_json(REPORT, R)

    C.log("[w10b] PROBE class=%s py_type=%s"
          % (R.get("class"), R.get("py_type")))
    C.log("[w10b] PROBE created=%s pre_exists=%s post_exists_in_memory=%s"
          % (R.get("created"), R.get("pre_exists"),
             R.get("post_exists_in_memory")))
    C.log("[w10b] PROBE dir_matches=%s"
          % ",".join(R.get("dir_matches") or []))
    for name, v in (R.get("get_editor_property") or {}).items():
        C.log("[w10b] PROBE prop %s ok=%s %s"
              % (name, v.get("ok"), v.get("repr") or v.get("error")))
    no = R.get("new_object") or {}
    C.log("[w10b] PROBE new_object class_present=%s outer_pa=%s no_outer=%s"
          % (no.get("class_present"),
             (no.get("outer_pa") or {}).get("ok"),
             (no.get("no_outer") or {}).get("ok")))
    C.log("[w10b] PROBE DONE report=%s" % REPORT)
    return R


C.setup_stdout()
C.log("[w10b] probe: start pid=%s" % os.getpid())
C.Pump(run(), "w10b_probe").start()
