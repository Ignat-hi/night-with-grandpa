"""w11b_final_verify.py -- cold-process verification of every claim in this lane.

Runs in a FRESH editor process, so every object is deserialised from the .uasset on disk. This is
the only kind of claim that counts: the authoring runs all succeeded in-process, and in-process
success is not evidence for either claim this lane makes, because BOTH are exactly the shape that
survives save and reload looking fine --

  * the lens: UCineCameraComponent::PostLoad (CineCameraComponent.cpp:146) calls
    RecalcDerivedData (:534) and reassigns FieldOfView, so a component value written without the
    focal length is discarded on the next load; and
  * the cloth usage flag: a material usage bit that can be written and never take.

Also re-checks CS_03_Dawn specifically, because author_cutscenes.py PURGED and RECREATED its
camera binding on the last run (_purge_camera_bindings), which is the operation most likely to
have thrown the authored lens away -- a freshly created template carries the CineCamera default.

RECEIPT: _staging/w11b_final.json
STRICT OWNERSHIP: read-only.
"""
import json
import os

import unreal

OUT = r"E:/GNight/_staging/w11b_final.json"
TARGET = 35.4
TOL = 0.05
SEQS = ["CS_01_Gate", "CS_02_Factory", "CS_03_Dawn"]
GROUNDS = ["/Game/Art/Park/SM_Ground_Park_Geo", "/Game/Art/Factory/SM_FactoryFloor_v2",
           "/Game/Art/Tower/SM_Tower_Ground", "/Game/Art/Home/SM_Home_Ground"]
R = {"lenses": {}, "cloth": {}, "surfaces": {}, "errors": []}


def say(m):
    unreal.log("[GNLog] w11b final %s" % m)


def safe(fn, *a):
    try:
        return ("ok", fn(*a))
    except Exception as exc:                                    # noqa: BLE001
        return ("err", "%s: %s" % (type(exc).__name__, str(exc)[:160]))


# ---- 1. the lens, on all three, from disk ------------------------------
for name in SEQS:
    path = "/Game/GrandpaNight/Cutscenes/%s" % name
    seq = unreal.load_asset(path)
    if seq is None:
        R["lenses"][name] = {"error": "load_asset None"}
        continue
    st, binds = safe(unreal.MovieSceneSequenceExtensions.get_bindings, seq)
    rows = []
    if st == "ok":
        for b in binds:
            s2, t = safe(b.get_object_template)
            if s2 != "ok" or t is None:
                continue
            try:
                if t.get_class().get_name() != "CineCameraActor":
                    continue
            except Exception:                                    # noqa: BLE001
                continue
            cam = None
            for prop in ("camera_component", "CameraComponent"):
                s3, v = safe(t.get_editor_property, prop)
                if s3 == "ok" and v is not None:
                    try:
                        if v.get_class().get_name() == "CineCameraComponent":
                            cam = v
                            break
                    except Exception:                            # noqa: BLE001
                        pass
            if cam is None:
                comps = t.get_components_by_class(unreal.CineCameraComponent)
                cam = comps[0] if comps else None
            if cam is None:
                rows.append({"binding": str(b.get_name()), "verdict": "NO COMPONENT"})
                continue
            fov = float(cam.get_editor_property("field_of_view"))
            foc = float(cam.get_editor_property("current_focal_length"))
            der = float(cam.get_horizontal_field_of_view())
            ok = abs(fov - TARGET) <= TOL and abs(der - TARGET) <= TOL
            rows.append({"binding": str(b.get_name()), "field_of_view": round(fov, 4),
                         "current_focal_length": round(foc, 4),
                         "derived_horizontal_fov": round(der, 4),
                         "implied_half_angle_deg": round(der / 2.0, 4),
                         "frame_width_deg": round(der, 4),
                         "verdict": "PASS" if ok else "FAIL"})
            say("%s [%s] fov=%.4f focal=%.4f derived=%.4f half=%.2f -> %s"
                % (name, rows[-1]["binding"], fov, foc, der, der / 2.0, rows[-1]["verdict"]))
    R["lenses"][name] = rows

# ---- 2. the cloth usage flag, from disk -------------------------------
cloth = unreal.load_asset("/Game/GN_Character/GN_Cloth")
if cloth is None:
    R["cloth"]["error"] = "load_asset None"
else:
    for prop in ("used_with_clothing",):
        st, v = safe(cloth.get_editor_property, prop)
        R["cloth"][prop] = v if st == "ok" else v
    say("cloth used_with_clothing=%s" % R["cloth"].get("used_with_clothing"))

# ---- 3. the surface chain, from disk ---------------------------------
lib = getattr(unreal, "GNPhysicalMaterialAuthorLibrary", None)
if lib is not None:
    for mesh in GROUNDS:
        m = unreal.load_asset(mesh)
        row = {}
        if m is not None:
            mats = []
            for sm in m.get_editor_property("static_materials"):
                mi = sm.material_interface
                pm = None
                if mi is not None:
                    st, p = safe(mi.get_editor_property, "phys_material")
                    pm = p.get_name() if (st == "ok" and p is not None) else None
                mats.append({"material": mi.get_name() if mi else None,
                             "phys_material": pm})
            row["slot_materials"] = mats
        try:
            c = lib.census_mesh_surfaces(mesh)
            row["census_repr"] = str(c)[:300]
        except Exception as exc:                                # noqa: BLE001
            row["census_error"] = str(exc)[:120]
        R["surfaces"][mesh] = row
        say("SURF %s -> %s" % (mesh, json.dumps(row.get("slot_materials"), default=str)[:200]))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as fh:
    json.dump(R, fh, indent=2, default=str)
say("wrote %s" % OUT)
for e in R["errors"]:
    unreal.log_warning("[GNLog] w11b final ERROR %s" % e)