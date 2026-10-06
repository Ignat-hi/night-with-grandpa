# Move the Z5->Z6 tower ladder onto the roof-deck hatch axis.
#
# THE NAME IN THE BRIEF IS AN AUTHORING LABEL, NOT THE ACTOR NAME.
#   A full census of all four levels (ladder_census_all_levels.json) found ZERO
#   actors whose name contains "adder" anywhere: L_TowerNight 108 actors,
#   L_ParkNight 314, L_FactoryNight 227, L_HomeDawn 50. Every mesh in the tower is
#   an anonymous StaticMeshActor_N. `Tower_Ladder_Z5_Z6` appears in
#   build_tower_umap.py and in three Research reports, and in the package NAME
#   TABLE - which is the same phantom-string class AGENTS.md 4 records for the
#   cutscene assets ("a package's NAME TABLE keeps every name ever referenced").
#   A byte scan of the .umap finds the STRING; only the census finds the ACTOR.
#
#   The live actor is StaticMeshActor_16, identified by three exact agreements with
#   the prior lane's own receipt (Saved\shots\tower_rows_flat.txt and
#   Research\tower_tank_route_2026-10-04.md:78-80):
#       loc    0,0,1720                                  == (0,0,1720)
#       scale  1,1,0.571428571428571                     == 0.571428571428571
#       bmin   -36.967700958252, -42, 1720.00571582839
#       bmax    36.9677581787109,  28, 1960.00571986607
#   The assertions below re-check all three before the write, so this script
#   cannot move a different actor even if the level changes under it.
#
# THE IDENTITY TRANSFORM TRAP (AGENTS.md 2.5)
#   set_actor_transform treats OMITTED fields as IDENTITY, not "no change" - a
#   scale-only call silently zeroed 27 factory actors once. This ladder's Z scale
#   is 0.571428571428571 and it is LOAD-BEARING: the research doc's own acceptance
#   test says "1720 + 420 x 0.571429 = 1960.0057 still holds - do not touch the Z
#   scale." Sending location alone would zero it and delete the climb. So the
#   complete transform is written and rotation+scale are then PROVED unchanged by
#   comparison against the captured originals.
#
# WHY y -300 (gen_level_shells.py:85-91 already flagged this and said "editor lane")
#   The roof-deck hatch is 100.000 x 100.020 cm at (0,-300), throat z 1960..1980,
#   coaming z 1978..2000, and the ladder spans y -42..28 - lining up with NEITHER
#   the plinth recess (y -300..-100) NOR the hatch (y -350..-250).
#
# NO SILENT EXCEPTIONS (AGENTS.md 2.5): every failure prints and aborts.

import json
import unreal

TAG = "[LADDERMOVE]"
OUT = r"E:\GNight\_staging\tower_ladder_move.json"

LEVEL = "/Game/GrandpaNight/Maps/L_TowerNight"
LADDER_ACTOR = "StaticMeshActor_16"
LADDER_MESH = "SM_TowerLadder"

# The three independent identities, from Saved\shots\tower_rows_flat.txt.
EXPECT_Z = 1720.0
EXPECT_SCALE_Z = 0.571428571428571
EXPECT_BMIN_Y = -42.0
EXPECT_BMAX_Y = 28.0

# The hatch, from SM_TowerRoofDeck.obj via Research\tower_tank_route_2026-10-04.md:41-58.
HATCH_X = (-50.0, 50.0)
HATCH_Y = (-350.008, -249.988)
NEW_Y = -300.0

report = {"actor": LADDER_ACTOR, "level": LEVEL}


def log(m):
    unreal.log("{} {}".format(TAG, m))


def nrot(r):
    # In UE5 Python, Transform.rotation is a Quat, NOT a Rotator - a bare
    # r.pitch is an AttributeError. Convert, and tolerate either type so the
    # comparison below is on NUMBERS, never on an object identity.
    if hasattr(r, "rotator"):
        r = r.rotator()
    return {"pitch": round(r.pitch, 6),
            "yaw": round(((r.yaw + 180.0) % 360.0) - 180.0, 6),
            "roll": round(r.roll, 6)}


def snap(a):
    t = a.get_actor_transform()
    return {
        "location": [round(t.translation.x, 4), round(t.translation.y, 4), round(t.translation.z, 4)],
        "rotation": nrot(t.rotation),
        "scale": [round(t.scale3d.x, 9), round(t.scale3d.y, 9), round(t.scale3d.z, 9)],
    }


def bounds(a):
    # AGENTS.md 2.5: there is no component.get_bounds(). Take the STATIC MESH's
    # BoxSphereBounds (local space) and transform all 8 corners by the component's
    # world transform, so the result is exact under any rotation rather than
    # assuming an axis-aligned box.
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    lb = c.static_mesh.get_bounds()          # BoxSphereBounds, LOCAL space
    lo, le = lb.origin, lb.box_extent
    wt = c.get_world_transform()
    xs, ys, zs = [], [], []
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                p = wt.transform_location(unreal.Vector(
                    lo.x + sx * le.x, lo.y + sy * le.y, lo.z + sz * le.z))
                xs.append(p.x)
                ys.append(p.y)
                zs.append(p.z)
    return {
        "bmin": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
        "bmax": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
    }


try:
    if LEVEL not in unreal.EditorLevelLibrary.get_editor_world().get_path_name():
        unreal.EditorLevelLibrary.load_level(LEVEL)
    w = unreal.EditorLevelLibrary.get_editor_world()
    report["editor_world_path"] = w.get_path_name()
    report["map_name_assert"] = w.get_name()
    if "L_TowerNight" not in w.get_path_name():
        raise RuntimeError("WRONG MAP: {}".format(w.get_path_name()))
    log("map assert OK: {}".format(w.get_path_name()))

    census = unreal.EditorLevelLibrary.get_all_level_actors()
    report["census_size"] = len(census)
    hits = [a for a in census if a.get_name() == LADDER_ACTOR]
    if len(hits) != 1:
        raise RuntimeError("expected exactly 1 {}, got {}".format(LADDER_ACTOR, len(hits)))
    actor = hits[0]

    comp = actor.get_component_by_class(unreal.StaticMeshComponent)
    mesh_path = comp.static_mesh.get_path_name() if (comp and comp.static_mesh) else None
    report["mesh"] = mesh_path
    if not mesh_path or LADDER_MESH not in mesh_path:
        raise RuntimeError("wrong actor: mesh is {!r}, not {}".format(mesh_path, LADDER_MESH))

    before = snap(actor)
    bb = bounds(actor)
    report["before"] = before
    report["before_bounds"] = bb
    log("BEFORE loc={} rot={} scale={}".format(before["location"], before["rotation"], before["scale"]))
    log("BEFORE bmin={} bmax={}".format(bb["bmin"], bb["bmax"]))

    # ---- IDENTITY GUARD. Refuse to write unless all three receipts agree. -----
    if abs(before["location"][2] - EXPECT_Z) > 0.01:
        raise RuntimeError("z is {} not {}".format(before["location"][2], EXPECT_Z))
    if abs(before["scale"][2] - EXPECT_SCALE_Z) > 1e-6:
        raise RuntimeError("scale z is {} not {}".format(before["scale"][2], EXPECT_SCALE_Z))
    if abs(bb["bmin"][1] - EXPECT_BMIN_Y) > 0.5 or abs(bb["bmax"][1] - EXPECT_BMAX_Y) > 0.5:
        raise RuntimeError("bbox y {}..{} not {}..{}".format(
            bb["bmin"][1], bb["bmax"][1], EXPECT_BMIN_Y, EXPECT_BMAX_Y))
    report["identity_guard"] = "PASS (z, scale z, bbox y all match the prior lane receipt)"
    log("IDENTITY GUARD PASS")

    # ---- WRITE THE COMPLETE TRANSFORM ----------------------------------------
    # unreal.Transform maps to KismetMathLibrary.MakeTransform(Rotation, Location,
    # Scale), so the kwargs are (rotation: Rotator, location: Vector, scale:
    # Vector): it is `location` not `translation`, `scale` not `scale3d`, and
    # `rotation` takes a Rotator, not the Quat that Transform.rotation hands back.
    # Measured on this build, not assumed: _staging\transform_api_probe.json
    # records the six rejected forms.
    t = actor.get_actor_transform()
    full = unreal.Transform(
        rotation=t.rotation.rotator(),     # UNCHANGED, carried explicitly
        location=unreal.Vector(t.translation.x, NEW_Y, t.translation.z),
        scale=t.scale3d,                   # UNCHANGED, carried explicitly
    )
    # All THREE arguments, always: set_actor_transform(new_transform, sweep,
    # teleport). A two-argument call raises "required argument 'teleport'".
    if not actor.set_actor_transform(full, False, False):
        raise RuntimeError("set_actor_transform returned False")

    after = snap(actor)
    ab = bounds(actor)
    report["after"] = after
    report["after_bounds"] = ab
    log("AFTER  loc={} rot={} scale={}".format(after["location"], after["rotation"], after["scale"]))
    log("AFTER  bmin={} bmax={}".format(ab["bmin"], ab["bmax"]))

    # ---- VERIFY: rotation and scale bit-identical, z unmoved, y moved -------
    report["rotation_unchanged"] = after["rotation"] == before["rotation"]
    report["scale_unchanged"] = after["scale"] == before["scale"]
    report["z_unchanged"] = after["location"][2] == before["location"][2]
    report["y_moved"] = abs(after["location"][1] - NEW_Y) < 0.01
    if not report["rotation_unchanged"]:
        raise RuntimeError("ROTATION CHANGED {} -> {}".format(before["rotation"], after["rotation"]))
    if not report["scale_unchanged"]:
        raise RuntimeError("SCALE CHANGED {} -> {}".format(before["scale"], after["scale"]))
    if not report["z_unchanged"]:
        raise RuntimeError("Z MOVED: {} -> {}".format(before["location"][2], after["location"][2]))
    if not report["y_moved"]:
        raise RuntimeError("Y NOT MOVED: {}".format(after["location"][1]))
    log("rotation_unchanged={} scale_unchanged={} z_unchanged={} y_moved={}".format(
        report["rotation_unchanged"], report["scale_unchanged"],
        report["z_unchanged"], report["y_moved"]))

    # ---- VERIFY the climb still spans 1720 -> 1960 (do not break the ladder) --
    zspan = round(ab["bmax"][2] - ab["bmin"][2], 3)
    report["ladder_z_span"] = zspan
    if abs(zspan - 240.0) > 0.01:
        raise RuntimeError("Z SPAN is {} not 240.000 - the ladder changed shape".format(zspan))

    # ---- VERIFY the footprint now sits inside the hatch aperture --------------
    inside = (ab["bmin"][0] >= HATCH_X[0] and ab["bmax"][0] <= HATCH_X[1]
              and ab["bmin"][1] >= HATCH_Y[0] and ab["bmax"][1] <= HATCH_Y[1])
    report["footprint_inside_hatch"] = inside
    report["clearance_x_cm"] = round(min(ab["bmin"][0] - HATCH_X[0], HATCH_X[1] - ab["bmax"][0]), 2)
    report["clearance_y_cm"] = round(min(ab["bmin"][1] - HATCH_Y[0], HATCH_Y[1] - ab["bmax"][1]), 2)
    log("footprint_inside_hatch={} clearance x={} y={}".format(
        inside, report["clearance_x_cm"], report["clearance_y_cm"]))

    # ---- SAVE ---------------------------------------------------------------
    if not unreal.EditorLevelLibrary.save_current_level():
        raise RuntimeError("save_current_level returned False")
    report["saved"] = True
    report["verdict"] = "OK"
    log("SAVED")

except Exception as exc:  # noqa: BLE001 - print the type, then record
    report["verdict"] = "FAIL"
    report["error"] = "{}: {}".format(type(exc).__name__, exc)
    log("FAIL {}".format(report["error"]))
    unreal.log_error("{} FATAL {}".format(TAG, report["error"]))
    raise

finally:
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)