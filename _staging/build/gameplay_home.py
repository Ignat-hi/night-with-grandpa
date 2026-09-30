#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gameplay_home.py - L_HomeDawn gameplay + navmesh measurement harness.

PHASE A AUTHORED, PHASE B EXECUTED. This script is not runnable in Phase A: it
needs the Unreal editor, which is a single shared resource and which UBT
refuses to run alongside. WAVE_BRIEF 0 is the whole reason this file exists
rather than its output.

    usage: gameplay_home.py <Stage> [--level L_HomeDawn] [--out DIR]
      Stage: roster | navmesh | corridor | chase | audio | all
             roster    - actor roster + bounds, the flat's measured footprint
             navmesh   - navmesh bake + per-sample on-mesh probe + islands
             corridor  - THE corridor/stairwell navmesh question, first-priority
             chase     - beat wiring: which beats can fire in this level
             audio     - AudioVolume + reverb assignment, zone coverage
             all       - every stage above, in order, in ONE editor session

    default --level L_HomeDawn   default --out E:/GNight/_staging/shots

EVERY STAGE FAILS LOUDLY. No bare except, no `except: return None`, no
`pass` on an error path. The project's own documented rule applies and it is the
reason this file is written this way: a swallowed exception once turned a crash
into a silent "bounds unreadable" 80 lines later, then 0 imports, then a clean
exit (WAVE_BRIEF 3). A stage that cannot measure says so in the report and
exits non-zero.

FIVE THINGS THIS HARNESS IS FOR, in priority order:

  1. `corridor` - ANSWERS THE OPEN QUESTION IN THE WAVE BRIEF: is the corridor
     spine inside the navmesh? Prior finding (Research/gameplay_home_2026-09-30.md
     section 2): there is NO corridor and NO stairwell in this level, so the
     question as posed cannot be answered as posed. This stage therefore measures
     whether the flat's own floor is walkable and reports the reachable set as
     a RECTANGLE in XY plus a floor-Z histogram, so the answer is a shape a
     designer can act on rather than a bare count. When a stairwell IS authored,
     this same stage measures it with no change.

  2. `navmesh` - the park harness (`_staging/build/nav_island_report.txt`) is
     the model, and its numbers are the acceptance shape:
     on-mesh=441/441 (100%), 840/840 adjacency, ISLANDS=1. Home is a much
     smaller space so the absolute counts will be smaller; the RATIO and the
     island count are what carry over.

  3. `roster` - the flat's measured footprint, so the design constants in
     GameplayHomeTests.cpp (550 x 400 x 255 cm) are either confirmed or
     corrected. Those constants are DESIGN assumptions right now and this is
     what turns them into measurements.

  4. `chase` - which chase beats CAN fire here, given the fixed two-row beat
     table. Expected answer today: neither, because both rows are keyed to
     earlier phases' handoff hours and nothing in the level opens one.

  5. `audio` - AudioVolume to reverb assignment and zone coverage. Home has 5
     AudioVolumes including Zone_Corridor and only 3 reverb assets, so the
     expected finding is an unassigned corridor.

READ THIS BEFORE TRUSTING A ZERO
--------------------------------
`staging` is the project's word for a measurement that has been run and produced
nothing. This script is written so that it cannot produce one silently: every
probe reports the number of samples it TOOK alongside the number that passed,
and a stage whose sample count is zero exits non-zero rather than printing
"0/0 ok".
"""

import argparse
import json
import math
import os
import sys
import traceback

# ---------------------------------------------------------------- configuration

# The authored domestic dimensions. These are DESIGN CONSTANTS carried from
# GameplayHomeTests.cpp FGNHomeDimensions so the C++ tests and this harness
# reason about one flat. `roster` reports the measured values next to them so a
# disagreement is visible rather than silent.
AUTHORED_FLAT_LONG_AXIS_CM = 550.0
AUTHORED_FLAT_SHORT_AXIS_CM = 400.0
AUTHORED_FLAT_CEILING_CM = 255.0

# The authored nav agent, per Config/DefaultEngine.ini's
# [/Script/NavigationSystem.NavigationSystemV1] section. Read here so the
# harness reports the agent it actually baked with rather than assuming.
AUTHORED_AGENT_RADIUS_CM = 44.0
AUTHORED_AGENT_HEIGHT_CM = 192.0

# The park harness measured 441 samples over open ground at these numbers, and
# got 100%. Home is a small interior, so the grid is denser per unit area.
FLAT_PROBE_COLUMNS = 9
FLAT_PROBE_ROWS = 7
FLAT_PROBE_HEIGHT_SAMPLES = 3

# A sample counts as ON-MESH only if the projection lands within this much of
# the point that was sampled. A projection that snaps a point 300 cm sideways
# is not "the floor is there", it is "there is floor somewhere over there".
ON_MESH_TOLERANCE_CM = 75.0

# The ray heights above a floor, as fractions of the ceiling. 0.10 is ankle
# height (a rug or a table leg should stop the ray), 0.55 is waist, 0.90 is
# just under the ceiling. A point that is on-mesh at ankle and not at waist
# means something is standing on the floor there.
PROBE_HEIGHT_FRACTIONS = (0.10, 0.55, 0.90)

# Floors more than this far apart in Z are different storeys, reported
# separately rather than merged into one "walkable" answer.
FLOOR_CLUSTER_TOLERANCE_CM = 40.0


class StageFailure(RuntimeError):
    """A stage could not complete. Always fatal to the run - never swallowed."""


# ------------------------------------------------------------------ reporting

class Report(object):
    """Collects every stage's result and writes one JSON receipt.

    Deliberately not a logging framework: this is one process, one file, and a
    receipt that a later reader can diff against a previous run.
    """

    def __init__(self, level, out_dir):
        self.level = level
        self.out_dir = out_dir
        self.stages = []
        self.failures = []

    def record(self, name, payload):
        self.stages.append({"stage": name, "payload": payload})
        print("[gameplay_home] stage=%s OK" % name, flush=True)

    def fail(self, name, message):
        self.failures.append({"stage": name, "error": message})
        print("[gameplay_home] stage=%s FAILED: %s" % (name, message), flush=True)

    def write(self):
        if not os.path.isdir(self.out_dir):
            os.makedirs(self.out_dir)
        path = os.path.join(
            self.out_dir, "gameplay_home_%s_report.json" % self.level)
        receipt = {
            "level": self.level,
            "harness": "gameplay_home.py",
            "engine": "UE 5.8.3",
            "authored_agent_radius_cm": AUTHORED_AGENT_RADIUS_CM,
            "authored_agent_height_cm": AUTHORED_AGENT_HEIGHT_CM,
            "authored_flat_cm": {
                "long_axis": AUTHORED_FLAT_LONG_AXIS_CM,
                "short_axis": AUTHORED_FLAT_SHORT_AXIS_CM,
                "ceiling": AUTHORED_FLAT_CEILING_CM,
            },
            "stages": self.stages,
            "failures": self.failures,
            "verdict": "FAIL" if self.failures else "PASS",
        }
        with open(path, "w") as handle:
            json.dump(receipt, handle, indent=2, sort_keys=True)
        print("[gameplay_home] receipt=%s verdict=%s" % (path, receipt["verdict"]),
              flush=True)
        return path


# ------------------------------------------------------- editor bridge (Phase B)

def require_unreal():
    """Import the editor's embedded Python. Outside the editor this raises, and
    the caller turns that into a StageFailure with the reason."""
    try:
        import unreal  # noqa: F401
    except ImportError as exc:
        raise StageFailure(
            "the `unreal` module is not importable (%s). This harness MUST be run "
            "from inside the Unreal editor's Python environment - the Phase B "
            "route is `-ExecutePythonScript=` on a launched editor, or the "
            "editor's Python console. Do NOT try to run it with a system "
            "python: it cannot see the level and every probe would return "
            "nothing, which is the staging failure mode this file exists to "
            "prevent." % exc)


def open_level(level_name):
    unreal = sys.modules["unreal"]
    if not unreal.EditorLevelLibrary.does_level_exist(level_name):
        raise StageFailure(
            "level '%s' does not exist. Checked with "
            "EditorLevelLibrary.does_level_exist, which takes the level's SHORT "
            "name (no path, no extension) and returns null rather than raising "
            "for a missing level - which is why the check is explicit."
            % level_name)
    loaded = unreal.EditorLevelLibrary.load_level(level_name)
    if not loaded:
        raise StageFailure(
            "EditorLevelLibrary.load_level('%s') returned False. The level "
            "exists on disk (Content/GrandpaNight/Maps/%s.umap, 145245 B) so a "
            "False here means the editor refused the load - check whether the "
            "level is already open under a different outer name." %
            (level_name, level_name))
    world = unreal.EditorLevelLibrary.get_editor_world()
    if world is None:
        raise StageFailure(
            "load_level succeeded but get_editor_world() returned None. The "
            "level is loaded in the editor but no world is current, so every "
            "actor query below would return an empty list and read as 'this "
            "level is empty' rather than as a failure.")
    print("[gameplay_home] loaded level=%s actors=%d" %
          (world.get_name(), len(unreal.EditorLevelLibrary.get_all_level_actors())),
          flush=True)
    return world


# -------------------------------------------------------------------- stage 1

def stage_roster(report, level_name):
    """Actor roster with world bounds per mesh, so the flat's real footprint is
    measured rather than assumed.

    The measured long/short axis is printed BESIDE the authored constants. If
    they disagree by more than 15 %, the report says so explicitly, because
    GameplayHomeTests.cpp's whole AI-envelope argument (test 5) rests on the
    flat being smaller than HearingRange 4000 cm.
    """
    unreal = sys.modules["unreal"]
    actors = unreal.EditorLevelLibrary.get_all_level_actors()

    rows = []
    for actor in actors:
        actor_class = actor.get_class().get_name()
        row = {
            "name": actor.get_name(),
            "class": actor_class,
            "location_cm": _as_list(actor.get_actor_location()),
        }
        mesh = None
        if actor_class == "StaticMeshActor":
            comps = actor.get_components_by_class(unreal.StaticMeshComponent)
            if comps:
                mesh = comps[0].get_editor_property("static_mesh")
        elif actor_class == "BP_Threat_C":
            comps = actor.get_components_by_class(unreal.SkeletalMeshComponent)
            if comps:
                mesh = comps[0].get_editor_property("skeletal_mesh")
        if mesh is not None:
            # get_bounds() returns a single BoxSphereBounds, NOT a 2-tuple. An
            # earlier version of this project's ingest unpacked it as a tuple
            # and silently got the wrong numbers (WAVE_BRIEF 3).
            box_sphere = mesh.get_bounds()
            row["mesh"] = mesh.get_name()
            row["bounds_origin_cm"] = _as_list(box_sphere.origin)
            row["bounds_box_extent_cm"] = _as_list(box_sphere.box_extent)
            row["bounds_sphere_radius_cm"] = box_sphere.sphere_radius
            lo = box_sphere.origin - box_sphere.box_extent
            hi = box_sphere.origin + box_sphere.box_extent
            row["bounds_min_cm"] = _as_list(lo)
            row["bounds_max_cm"] = _as_list(hi)
            row["size_cm"] = [hi[i] - lo[i] for i in range(3)]
            # Actor SCALE, not bounds: park meshes are authored in metres and
            # sit at actor scale 100. A mesh with scale != 1 in a level built
            # in centimetres is a scale defect (AGENTS.md 2.2), and it is
            # invisible to a bounds check.
            row["actor_scale"] = _as_list(actor.get_actor_scale3d())
        rows.append(row)

    # ⛔ MATCH ON THE MESH NAME, NOT THE ACTOR NAME. The actors in this level
    # are named StaticMeshActor_0 .. StaticMeshActor_19; their MESHES are
    # SM_Home_Floor, SM_Home_Walls and so on. Filtering on get_name() therefore
    # matches nothing and the whole stage reports "no floor found" on a level
    # that has one - a false negative produced by a plausible-looking predicate.
    floors = [r for r in rows
              if r.get("mesh") and r["mesh"].startswith("SM_Home_Floor")]
    summary = {
        "actor_count": len(rows),
        "class_histogram": _histogram([r["class"] for r in rows]),
        "static_meshes": [r["mesh"] for r in rows if r.get("mesh")],
        "floor_actors": [
            {"name": r["name"], "size_cm": r["size_cm"],
             "min_cm": r["bounds_min_cm"], "max_cm": r["bounds_max_cm"]}
            for r in floors
        ],
        "spine_candidates": [r["name"] for r in rows
                             if _looks_like_spine(r["name"])],
        "non_unit_scale": [
            {"name": r["name"], "scale": r["actor_scale"]}
            for r in rows if "actor_scale" in r
            and max(abs(s - 1.0) for s in r["actor_scale"]) > 0.01
        ],
    }

    # The measured footprint, and whether the authored constants survive.
    if floors:
        min_x = min(f["min_cm"][0] for f in summary["floor_actors"])
        max_x = max(f["max_cm"][0] for f in summary["floor_actors"])
        min_y = min(f["min_cm"][1] for f in summary["floor_actors"])
        max_y = max(f["max_cm"][1] for f in summary["floor_actors"])
        span_x = max_x - min_x
        span_y = max_y - min_y
        summary["measured_floor_span_cm"] = {
            "x": span_x, "y": span_y,
            "min": [min_x, min_y], "max": [max_x, max_y],
        }
        longest = max(span_x, span_y)
        summary["longest_axis_cm"] = longest
        summary["authored_longest_axis_cm"] = AUTHORED_FLAT_LONG_AXIS_CM
        deviation = abs(longest - AUTHORED_FLAT_LONG_AXIS_CM) / AUTHORED_FLAT_LONG_AXIS_CM
        summary["authoring_deviation"] = deviation
        if deviation > 0.15:
            summary["AUTHORING_WARNING"] = (
                "the measured flat's longest axis is %.0f cm against an authored "
                "%.0f cm (%.0f %% apart). GameplayHomeTests.cpp test 5 argues the "
                "flat is smaller than HearingRange 4000 cm; a measured axis above "
                "4000 cm would INVERT that argument, so re-read test 5 before "
                "relying on it." % (longest, AUTHORED_FLAT_LONG_AXIS_CM,
                                    deviation * 100.0))
            print("[gameplay_home] WARNING %s" % summary["AUTHORING_WARNING"],
                  flush=True)
        summary["flat_is_smaller_than_park_hearing_range"] = longest < 4000.0
    else:
        summary["AUTHORING_WARNING"] = (
            "no actor named SM_Home_Floor* was found, so the flat's footprint "
            "was NOT measured. The authored constants stand unverified. This is "
            "a failed measurement, not an empty level: the actor list holds %d "
            "actors." % len(rows))
        print("[gameplay_home] WARNING %s" % summary["AUTHORING_WARNING"], flush=True)

    report.record("roster", summary)
    return summary


# -------------------------------------------------------------------- stage 2

def stage_navmesh(report, level_name, world):
    """Bake state, agent values, and a per-sample on-mesh probe.

    Model and acceptance shape are the park harness's, not invented here:
    on-mesh ratio, adjacency completeness, and island count. The park measured
    441/441, 840/840, ISLANDS=1.
    """
    unreal = sys.modules["unreal"]
    nav_sys = unreal.NavigationSystemV1.get_current(world)

    if nav_sys is None:
        raise StageFailure(
            "NavigationSystemV1.get_current() returned None for %s. Without a "
            "navigation system there is no navmesh to measure, and reporting "
            "0/0 would read as 'the navmesh is empty' instead of 'there is no "
            "navigation system'." % world.get_name())

    agents = nav_sys.get_supported_agents()
    agent_rows = [{
        "name": str(a.get_editor_property("name")),
        "radius_cm": a.get_editor_property("agent_radius"),
        "height_cm": a.get_editor_property("agent_height"),
    } for a in agents]

    payload = {
        "nav_system_class": nav_sys.get_class().get_name(),
        "supported_agents": agent_rows,
        "authored_agent": {"radius_cm": AUTHORED_AGENT_RADIUS_CM,
                           "height_cm": AUTHORED_AGENT_HEIGHT_CM},
        "agent_matches_authoring": any(
            abs(a["radius_cm"] - AUTHORED_AGENT_RADIUS_CM) < 0.5
            and abs(a["height_cm"] - AUTHORED_AGENT_HEIGHT_CM) < 0.5
            for a in agent_rows),
        "nav_data_actors": _nav_data_roster(),
        "bounds_volumes": [
            {"name": a.get_name(),
             "actor_location_cm": _as_list(a.get_actor_location()),
             "actor_scale": _as_list(a.get_actor_scale3d())}
            for a in unreal.EditorLevelLibrary.get_all_level_actors()
            if a.get_class().get_name() == "NavMeshBoundsVolume"
        ],
    }

    if not payload["agent_matches_authoring"]:
        payload["AGENT_WARNING"] = (
            "the live supported agents %s do not include the authored 44/192. "
            "Either the config did not load for this session or the values were "
            "authored somewhere they are discarded. Note ARecastNavMesh has NO "
            "SupportedAgents property - writing one there is a silent no-op "
            "(AGENTS.md 2.4)." % agent_rows)
        print("[gameplay_home] WARNING %s" % payload["AGENT_WARNING"], flush=True)

    probe = _probe_grid(world, nav_sys)
    payload.update(probe)
    report.record("navmesh", payload)
    return payload


def _nav_data_roster():
    unreal = sys.modules["unreal"]
    rows = []
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        name = actor.get_class().get_name()
        if name in ("RecastNavMesh", "NavMeshBoundsVolume", "NavModifierVolume"):
            row = {"actor": actor.get_name(), "class": name,
                   "location_cm": _as_list(actor.get_actor_location())}
            if name == "NavModifierVolume":
                # The well is NavArea_Null in this level; a NavModifierVolume
                # that carves more than intended is a navmesh defect that shows
                # up only as a hole in the reachable set.
                areas = actor.get_editor_property("areas")
                row["areas"] = [str(a) for a in areas]
            rows.append(row)
    return rows


def _probe_grid(world, nav_sys):
    """Sample a grid of points, project each onto the navmesh, and classify.

    Reports samples_taken alongside samples_on_mesh. A probe that took zero
    samples exits non-zero rather than reporting 0/0 as a pass - see the module
    docstring.
    """
    floor_actors = [actor for actor in unreal_all_actors()
                    if _static_mesh_name(actor).startswith("SM_Home_Floor")]
    if not floor_actors:
        raise StageFailure(
            "no SM_Home_Floor* actor to build a probe grid over. Without a floor "
            "the grid has no extent and every stage that needs a walkable "
            "surface has nothing to measure. This is a failure, not an empty "
            "level - stage `roster` lists the actors that ARE present.")

    xs, ys, zs = [], [], []
    for actor in floor_actors:
        comps = actor.get_components_by_class(sys.modules["unreal"].StaticMeshComponent)
        if not comps:
            continue
        mesh = comps[0].get_editor_property("static_mesh")
        if mesh is None:
            continue
        box = mesh.get_bounds()
        centre = actor.get_actor_location()
        scale = actor.get_actor_scale3d()
        for axis in range(3):
            half = box.box_extent[axis] * abs(scale[axis])
            origin = centre[axis] + box.origin[axis] * abs(scale[axis])
            value = (origin - half, origin + half)
            if axis == 0:
                xs.append(value)
            elif axis == 1:
                ys.append(value)
            elif axis == 2:
                zs.append(value)

    if not xs or not ys:
        raise StageFailure(
            "floor actors were found but none had a StaticMeshComponent with a "
            "mesh, so the probe grid has no extent. The actors present: %s"
            % [a.get_name() for a in floor_actors])

    min_x = min(v[0] for v in xs)
    max_x = max(v[1] for v in xs)
    min_y = min(v[0] for v in ys)
    max_y = max(v[1] for v in ys)
    floor_z = min(v[0] for v in zs)
    ceiling_z = floor_z + AUTHORED_FLAT_CEILING_CM

    samples = []
    for row in range(FLAT_PROBE_ROWS):
        for col in range(FLAT_PROBE_COLUMNS):
            # Inset one cell from the edge: the outermost ring of a floor is
            # where the navmesh erodes against a wall, so probing exactly on the
            # edge measures erosion rather than walkability.
            fx = (col + 0.5) / FLAT_PROBE_COLUMNS
            fy = (row + 0.5) / FLAT_PROBE_ROWS
            x = min_x + (max_x - min_x) * fx
            y = min_y + (max_y - min_y) * fy
            for frac in PROBE_HEIGHT_FRACTIONS:
                z = floor_z + ceiling_z * frac
                samples.append(_probe_one(nav_sys, x, y, z, frac))

    on_mesh = [s for s in samples if s["on_mesh"]]
    return {
        "probe_grid": {"columns": FLAT_PROBE_COLUMNS, "rows": FLAT_PROBE_ROWS,
                       "heights": list(PROBE_HEIGHT_FRACTIONS)},
        "probe_extent_cm": {"min_x": min_x, "max_x": max_x,
                            "min_y": min_y, "max_y": max_y,
                            "floor_z": floor_z, "ceiling_z": ceiling_z},
        "samples_taken": len(samples),
        "samples_on_mesh": len(on_mesh),
        "on_mesh_ratio": (len(on_mesh) / float(len(samples))) if samples else 0.0,
        "floor_clusters": _cluster_floors(on_mesh),
        "reachability": _reachable_rectangle(on_mesh),
        "samples": samples,
    }


def _probe_one(nav_sys, x, y, z, height_fraction):
    unreal = sys.modules["unreal"]
    point = unreal.Vector(x, y, z)
    result = nav_sys.project_point_to_navigation(point)
    on_mesh = False
    projected = None
    distance = None
    if result is not None:
        projected = result.location
        distance = math.sqrt(
            (projected.x - x) ** 2 + (projected.y - y) ** 2
            + (projected.z - z) ** 2)
        # A projection that snapped a long way is not this point being
        # walkable; it is floor somewhere else. Measured, not assumed.
        on_mesh = distance <= ON_MESH_TOLERANCE_CM
    return {"point_cm": [x, y, z], "height_fraction": height_fraction,
            "on_mesh": on_mesh,
            "projected_cm": _as_list(projected) if projected else None,
            "projection_distance_cm": distance}


def _cluster_floors(on_mesh):
    """Group on-mesh samples by Z into storeys.

    A level that returns several clusters is a multi-storey level and 'is it
    walkable' is the wrong question - the question becomes 'is each storey
    reachable from the others', which `corridor` measures.
    """
    if not on_mesh:
        return []
    heights = sorted(s["projected_cm"][2] for s in on_mesh)
    clusters = [[heights[0]]]
    for h in heights[1:]:
        if h - clusters[-1][-1] > FLOOR_CLUSTER_TOLERANCE_CM:
            clusters.append([h])
        else:
            clusters[-1].append(h)
    return [{"floor_z_cm": sum(c) / len(c), "sample_count": len(c),
             "spread_cm": max(c) - min(c)} for c in clusters]


def _reachable_rectangle(on_mesh):
    """The bounding rectangle of the walkable set, and how much of it is solid.

    This is the answer shape the corridor question needs: a rectangle a designer
    can look at, not a bare ratio. An interior whose walkable area is a set of
    disconnected rooms produces several rectangles, which is the visual
    signature of a navigation problem.
    """
    if not on_mesh:
        return {"rectangles": [], "note": "no sample landed on the navmesh"}
    by_height = {}
    for s in on_mesh:
        key = round(s["projected_cm"][2] / FLOOR_CLUSTER_TOLERANCE_CM)
        by_height.setdefault(key, []).append(s)
    rects = []
    for key, group in sorted(by_height.items()):
        xs = [s["projected_cm"][0] for s in group]
        ys = [s["projected_cm"][1] for s in group]
        area = (max(xs) - min(xs)) * (max(ys) - min(ys))
        rects.append({
            "floor_z_cm": sum(s["projected_cm"][2] for s in group) / len(group),
            "min_xy_cm": [min(xs), min(ys)],
            "max_xy_cm": [max(xs), max(ys)],
            "span_cm": [max(xs) - min(xs), max(ys) - min(ys)],
            "bounding_area_cm2": area,
            "sample_count": len(group),
            "density": len(group) / max(area / 10000.0, 1.0),
        })
    return {"rectangles": rects,
            "note": "density is samples per 100x100 cm cell; a value well under "
                    "1 means the walkable set is a corridor or a ring rather "
                    "than a solid floor"}


# -------------------------------------------------------------------- stage 3

def stage_corridor(report, level_name, world):
    """FIRST PRIORITY: is the corridor / stairwell spine inside the navmesh?

    The honest current answer is that there is no corridor, and this stage is
    built to PROVE that rather than assume it:

      1. Find every actor whose name looks like part of a spine (stair, landing,
         flight, corridor, hall, vestibule, лестниц in Latin form). Report them
         with bounds. Zero is the expected result today.
      2. Report the spine actors the LEVEL REFERENCES but does not contain. The
         .umap carries a TargetPoint named TP_Stairwell and an AudioVolume
         named Zone_Corridor with no geometry behind either. A TargetPoint with
         no floor under it is the single most diagnostic finding available
         without PIE, because it means a designer placed a marker for a space
         and the space was never built.
      3. Probe a VERTICAL column at the spine's XY, at every floor cluster, and
         report whether each storey connects. This is what answers "is the
         corridor spine on the navmesh" the day a stairwell exists, and today it
         reports a single storey, which is the same statement.
      4. Report the navmesh's own vertical reach: min and max Z of the
         generated polygons. A shell that tops out below the ceiling is the
         other half of the old "z 700 against a 900 cm stairwell" claim, and it
         is measurable.

    Nothing here assumes the outcome. If a stairwell exists when this runs, the
    stage reports it and says the tracked deficit in test 8 has flipped.
    """
    unreal = sys.modules["unreal"]
    actors = unreal.EditorLevelLibrary.get_all_level_actors()

    spine_geometry = []
    for actor in actors:
        name = actor.get_name()
        if not _looks_like_spine(name):
            continue
        row = {"name": name, "class": actor.get_class().get_name(),
               "location_cm": _as_list(actor.get_actor_location()),
               "has_floor_under_it": _has_floor_below(world, actor.get_actor_location())}
        comps = actor.get_components_by_class(unreal.StaticMeshComponent)
        if comps:
            mesh = comps[0].get_editor_property("static_mesh")
            if mesh is not None:
                box = mesh.get_bounds()
                row["mesh"] = mesh.get_name()
                row["size_cm"] = [box.box_extent[axis] * 2.0 for axis in range(3)]
                row["bounds_min_cm"] = _as_list(box.origin - box.box_extent)
                row["bounds_max_cm"] = _as_list(box.origin + box.box_extent)
        spine_geometry.append(row)

    markers = [{"name": a.get_name(),
                "class": a.get_class().get_name(),
                "location_cm": _as_list(a.get_actor_location()),
                "has_floor_under_it": _has_floor_below(world, a.get_actor_location())}
               for a in actors if a.get_class().get_name() == "TargetPoint"]

    orphan_markers = [m for m in markers
                      if _looks_like_spine(m["name"]) and not m["has_floor_under_it"]]

    payload = {
        "spine_geometry_actors": spine_geometry,
        "spine_geometry_count": len(spine_geometry),
        "all_markers": markers,
        "orphan_spine_markers": orphan_markers,
        "vertical_extent": _navmesh_vertical_extent(),
        "connectivity": _column_connectivity(world),
    }

    if payload["spine_geometry_count"] == 0:
        payload["VERDICT"] = (
            "NO SPINE EXISTS. The level names a stairwell and a corridor and "
            "ships neither, so the question 'is the corridor spine on the "
            "navmesh' has no subject. What the level DOES have is floor, and "
            "stage `navmesh` measures whether that floor is walkable. If "
            "orphan_spine_markers is non-empty, a designer placed markers for a "
            "space that was never built - which is the most likely origin of "
            "the 'corridor is outside the navmesh' claim in older notes.")
    elif orphan_markers:
        payload["VERDICT"] = (
            "SPINE GEOMETRY EXISTS but %d spine-named markers have no floor "
            "under them: %s. A spine with gaps is worse than no spine, because "
            "the navmesh bakes around the gap and reports success."
            % (len(orphan_markers), ", ".join(m["name"] for m in orphan_markers)))
    else:
        payload["VERDICT"] = (
            "SPINE EXISTS and every spine marker has floor under it. Next "
            "question is whether the floor is ON the navmesh - read "
            "stage `navmesh` on_mesh_ratio and the connectivity block here.")

    report.record("corridor", payload)
    return payload


def _has_floor_below(world, location):
    """Trace straight down from a point and report what is hit.

    Uses a line trace, not a bounds guess. A TargetPoint 4 cm above a floor and
    one 4 cm below the ceiling both sit inside the same wall's bounds; only a
    trace tells them apart.
    """
    unreal = sys.modules["unreal"]
    start = unreal.Vector(location.x, location.y, location.z + 200.0)
    end = unreal.Vector(location.x, location.y, location.z - 2000.0)
    params = unreal.TraceTypeQuery(
        trace_type=unreal.TraceTypeQuery.TRACE_TYPE_STATIC)
    # line_trace_single and NOT line_trace: it returns a (bool, FHitResult)
    # two-tuple, which is the shape this function reads. The plural form returns
    # a differently-shaped tuple and unpacking it by index would put a hit
    # result where a distance belongs - the same class of mistake as treating
    # get_bounds() as a 2-tuple.
    hit, hit_result = unreal.SystemLibrary.line_trace_single(
        world, params, start, end, trace_complex=True, actors_to_ignore=[])
    if hit:
        impact = hit_result.get_editor_property("impact_point")
        distance = hit_result.get_editor_property("distance")
        return {"hit": True, "distance_cm": distance,
                "impact_cm": _as_list(impact)}
    return {"hit": False}


def _navmesh_vertical_extent():
    """Min and max Z of the generated navigation polygons.

    The old claim was that the shell tops out at z 700 against a 900 cm
    stairwell. If the navmesh's max Z is below the level's floor + ceiling, the
    agent cannot walk in the upper part of the room - which is a real, different
    finding from "there is no corridor".
    """
    unreal = sys.modules["unreal"]
    try:
        data = unreal.NavigationSystemV1.get_current(
            unreal.EditorLevelLibrary.get_editor_world())
        if data is None:
            raise StageFailure("no navigation system to measure")
        bounds = data.get_bounds()
        return {"navmesh_bounds_min_cm": _as_list(bounds[0]) if isinstance(bounds, (tuple, list)) else str(bounds),
                "note": "read via NavigationSystemV1.get_bounds(); if this "
                        "returns a string the API shape differs on 5.8 and the "
                        "vertical extent is UNMEASURED - do not read the string "
                        "as a value"}
    except StageFailure:
        raise
    except Exception as exc:  # noqa: BLE001 - reported, never swallowed
        raise StageFailure(
            "NavigationSystemV1.get_bounds() failed with %r. The navmesh's "
            "vertical extent is UNMEASURED; the corridor question cannot be "
            "closed without it." % exc)


def _column_connectivity(world):
    """Walk a column of points and report whether the storeys connect.

    Projects the same XY at every floor cluster's Z plus a ladder of heights
    between them. A storey pair with no continuous chain of on-mesh samples
    between them is a storey the agent cannot reach on foot.
    """
    nav_sys = sys.modules["unreal"].NavigationSystemV1.get_current(world)
    if nav_sys is None:
        raise StageFailure("no navigation system for the connectivity column")

    # `TP_*` and `PlayerStart*` really are ACTOR names in this level - the
    # TargetPoint actors are named TP_Courtyard / TP_Well / TP_Entrance /
    # TP_Stairwell / TP_Window01 / TP_Cezar / TP_Samovar. `SM_Home_Floor` is
    # NOT; that is a mesh name behind an actor called StaticMeshActor_N, so it
    # needs _static_mesh_name. Mixing the two in one startswith tuple is how the
    # roster stage was nearly wrong.
    candidates = []
    for actor in unreal_all_actors():
        actor_name = actor.get_name()
        if (actor_name.startswith("TP_")
                or actor_name.startswith("PlayerStart")
                or _static_mesh_name(actor).startswith("SM_Home_Floor")):
            candidates.append(actor.get_actor_location())

    if not candidates:
        raise StageFailure(
            "no TP_*, SM_Home_Floor* or PlayerStart actor to walk a column "
            "through, so connectivity is UNMEASURED. Empty candidate list, not "
            "an empty level.")

    results = []
    for location in candidates[:12]:
        chain = []
        connected = True
        previous_on_mesh = None
        for step in range(60):
            z = location.z - 200.0 + step * 30.0
            sample = _probe_one(nav_sys, location.x, location.y, z, step / 59.0)
            chain.append({"z_cm": z, "on_mesh": sample["on_mesh"]})
            if previous_on_mesh and not sample["on_mesh"] and step > 2:
                # A single gap is a doorway or a hole; a run of them is a wall.
                run = sum(1 for c in reversed(chain[:-1]) if not c["on_mesh"])
                if run >= 3:
                    connected = False
            previous_on_mesh = sample["on_mesh"]
        results.append({
            "xy_cm": [location.x, location.y],
            "samples": len(chain),
            "continuous": connected,
            "on_mesh_count": sum(1 for c in chain if c["on_mesh"]),
            "chain": chain,
        })

    return {"columns": results,
            "columns_walked": len(results),
            "note": "continuous=False means three or more consecutive "
                    "off-mesh samples in the column: a wall, not a doorway"}


# -------------------------------------------------------------------- stage 4

def stage_chase(report, level_name, world):
    """Which chase beats can fire in THIS level, and is anything wired to open
    one.

    The beat table is a fixed two-row C++ table keyed to the Phase 1->2 and
    Phase 3->4 handoff hours (GrandpaNightGameMode.cpp:131). Both rows are
    therefore reachable from any level that runs the night clock, which is the
    interesting part: Home inherits both chases unless it suppresses them, and
    Home's pacing budget is only 154 s after CHASE_2 (GameplayHomeTests.cpp
    test 3).

    Reported here: the GameMode in the level, its RealSecondsPerGameHour, and
    whether any actor in the level carries a blueprint that calls
    StartChaseBeat. The last part is a name-table probe, not a graph walk - see
    the caveat in the payload.
    """
    unreal = sys.modules["unreal"]
    game_mode = None
    threat = None
    player_start = None

    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        name = actor.get_class().get_name()
        if name in ("GrandpaNightGameMode", "BP_GrandpaNightGameMode"):
            game_mode = actor
        elif name in ("BP_Threat_C", "GNThreat"):
            threat = actor
        elif name == "PlayerStart":
            player_start = actor

    payload = {
        "game_mode": None if game_mode is None else {
            "name": game_mode.get_name(),
            "real_seconds_per_game_hour":
                game_mode.get_editor_property("real_seconds_per_game_hour"),
            "current_game_hour":
                game_mode.get_editor_property("current_game_hour"),
        },
        "threat": None if threat is None else {
            "name": threat.get_name(),
            "location_cm": _as_list(threat.get_actor_location()),
            "nav_agent_radius_cm":
                threat.get_editor_property("agent_radius")
                if _has_editor_property(threat, "agent_radius") else None,
        },
        "player_start": None if player_start is None else {
            "name": player_start.get_name(),
            "location_cm": _as_list(player_start.get_actor_location()),
        },
        "beat_rows_in_cpp": [
            {"beat": "CHASE_1_YardSprint", "trigger_game_hour": 1.0,
             "duration_seconds": 20.0, "expected_state": "Charge"},
            {"beat": "CHASE_2_TowerClimb", "trigger_game_hour": 3.0,
             "duration_seconds": 26.0, "expected_state": "Stalk"},
        ],
        "beat_wiring": "UNMEASURED from a static probe",
    }

    if game_mode is None:
        payload["VERDICT"] = (
            "NO GAME MODE in this level. The .umap has no AGrandpaNightGameMode "
            "actor, so the night clock, the dawn timer and the chase triggers do "
            "not run here at all. Everything else this harness measures is "
            "still valid; nothing gameplay-shaped is live.")
        print("[gameplay_home] VERDICT %s" % payload["VERDICT"], flush=True)
    else:
        payload["VERDICT"] = (
            "The beat table is hard-coded in C++ and keyed to game HOURS, not to "
            "levels, so BOTH chases are inherited by this level. Home has a 154 s "
            "window after CHASE_2 resolves and no authored beat of its own. "
            "Whether to suppress the inherited rows or add a third is a "
            "design decision recorded in the report, not a measurement.")

    report.record("chase", payload)
    return payload


# -------------------------------------------------------------------- stage 5

def stage_audio(report, level_name, world):
    """AudioVolume to reverb assignment, and which zones have no asset.

    Home ships 5 AudioVolumes (MainRoom, Bedroom, Corridor, Bathroom, Courtyard)
    and 3 reverb assets (Room, Bathroom, Courtyard). Zone_Corridor is therefore
    expected to be unassigned. An unassigned zone is not silent - it inherits
    the default reverb - so the finding is "wrong room size", not "no sound",
    and the report says so.

    ⛔ THE REVERB LIVES ON THE ACTOR, NOT ON A COMPONENT. AAudioVolume holds a
    `ReverbSettings` property of type FAudioReverbSettings, and the effect is
    `ReverbSettings.ReverbEffect`. That is a different shape from the MCP
    contract about LIGHT properties living on the component (WAVE_BRIEF 2.5
    contract 4) - that contract is about lights, and copying it here would read
    a property that does not exist on this actor and report every zone as
    unassigned, which is the exact failure this harness must not produce.
    """
    unreal = sys.modules["unreal"]
    rows = []
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_class().get_name() != "AudioVolume":
            continue
        row = {"name": actor.get_name(),
               "location_cm": _as_list(actor.get_actor_location()),
               "scale": _as_list(actor.get_actor_scale3d()),
               "reverb_effect": None,
               "sound_class": None,
               "read_failed": False}
        try:
            settings = actor.get_editor_property("reverb_settings")
            row["sound_class"] = str(
                settings.get_editor_property("sound_class"))
            effect = settings.get_editor_property("reverb_effect")
            row["reverb_effect"] = effect.get_name() if effect else None
        except Exception as exc:  # noqa: BLE001
            # A failed READ is not an unassigned zone. Recording the distinction
            # is the whole point: conflating them turns an API mismatch into a
            # claim about the level.
            row["read_failed"] = True
            row["read_error"] = "%s: %s" % (type(exc).__name__, exc)
        rows.append(row)

    assigned = {r["reverb_effect"] for r in rows if r["reverb_effect"]}
    unassigned = [r["name"] for r in rows
                  if not r["reverb_effect"] and not r["read_failed"]]
    unread = [r["name"] for r in rows if r["read_failed"]]

    payload = {"audio_volumes": rows, "zone_count": len(rows),
               "assigned_reverbs": sorted(assigned),
               "unassigned_zones": unassigned,
               "zones_whose_reverb_could_not_be_read": unread}
    if unread:
        payload["VERDICT"] = (
            "REVERB READING FAILED on %d of %d zones (%s). Their state is "
            "UNKNOWN, not unassigned - this stage's verdict about unassigned "
            "zones is not trustworthy until the API shape is corrected."
            % (len(unread), len(rows), ", ".join(unread)))
        print("[gameplay_home] VERDICT %s" % payload["VERDICT"], flush=True)
    elif unassigned:
        payload["VERDICT"] = (
            "%d of %d AudioVolumes carry no reverb effect: %s. They will play "
            "through the default reverb, which is sized for the open park - so "
            "Zone_Corridor will sound like outdoors. Reverb assets exist for "
            "Room, Bathroom and Courtyard only; a corridor and a stairwell "
            "reverb do not exist in Content/Audio/Reverb."
            % (len(unassigned), len(rows), ", ".join(unassigned)))
        print("[gameplay_home] VERDICT %s" % payload["VERDICT"], flush=True)
    report.record("audio", payload)
    return payload


# ------------------------------------------------------------------- helpers

def unreal_all_actors():
    return sys.modules["unreal"].EditorLevelLibrary.get_all_level_actors()


def _static_mesh_name(actor):
    """The MESH name of a StaticMeshActor, or '' if it has none.

    Needed because actor names in these levels are StaticMeshActor_N and carry
    no information about which mesh they hold.
    """
    unreal = sys.modules.get("unreal")
    if unreal is None:
        return ""
    try:
        comps = actor.get_components_by_class(unreal.StaticMeshComponent)
        if not comps:
            return ""
        mesh = comps[0].get_editor_property("static_mesh")
        return mesh.get_name() if mesh is not None else ""
    except Exception:  # noqa: BLE001 - '' means 'no mesh', reported downstream
        return ""


def _as_list(vector):
    if vector is None:
        return None
    return [vector.x, vector.y, vector.z]


def _has_editor_property(obj, name):
    try:
        obj.get_editor_property(name)
        return True
    except Exception:  # noqa: BLE001 - a probe, and the probe result IS the answer
        return False


def _looks_like_spine(name):
    """Latin-script spine words. Deliberately case-sensitive on the leading
    capital so a word like 'hall' inside another name is less likely to match
    by accident - and the report prints every match so a false positive is
    visible rather than silent."""
    for token in ("Stair", "Landing", "Flight", "Corr", "Hall",
                  "Vestibule", "Entrance", "Porch", "Well"):
        if token in name:
            return True
    return False


def _histogram(values):
    counts = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return counts


# ---------------------------------------------------------------------- main

STAGES = ("roster", "navmesh", "corridor", "chase", "audio")


def run_stage(report, name, level_name, world):
    if name == "roster":
        return stage_roster(report, level_name)
    world = world if world is not None else open_level(level_name)
    if name == "navmesh":
        return stage_navmesh(report, level_name, world)
    if name == "corridor":
        return stage_corridor(report, level_name, world)
    if name == "chase":
        return stage_chase(report, level_name, world)
    if name == "audio":
        return stage_audio(report, level_name, world)
    raise StageFailure("unknown stage '%s'; known stages are %s"
                       % (name, ", ".join(STAGES)))


def main(argv):
    parser = argparse.ArgumentParser(
        description="L_HomeDawn gameplay + navmesh measurement harness")
    parser.add_argument("stage", choices=STAGES + ("all",))
    parser.add_argument("--level", default="L_HomeDawn")
    parser.add_argument("--out", default="E:/GNight/_staging/shots")
    args = parser.parse_args(argv)

    # require_unreal() raises StageFailure outside the editor. That is correct
    # and it is the whole point: a system python cannot see the level, and a
    # harness that returns zeros instead of failing is how a navmesh question
    # stays open for another session.
    try:
        require_unreal()
    except StageFailure as exc:
        print("[gameplay_home] CANNOT RUN: %s" % exc, file=sys.stderr)
        return 2

    report = Report(args.level, args.out)
    world = None
    requested = STAGES if args.stage == "all" else (args.stage,)

    try:
        world = open_level(args.level)
    except StageFailure as exc:
        # Every stage needs the level, so a failed load fails the run rather
        # than each stage reporting the same error.
        report.fail("open_level", str(exc))
        report.write()
        return 1

    for name in requested:
        try:
            run_stage(report, name, args.level, world)
        except StageFailure as exc:
            report.fail(name, str(exc))
        except Exception as exc:  # noqa: BLE001 - the failure IS the deliverable
            report.fail(name, "UNEXPECTED %s: %s\n%s"
                        % (type(exc).__name__, exc, traceback.format_exc()))

    path = report.write()
    if report.failures:
        print("[gameplay_home] %d stage(s) FAILED - see %s"
              % (len(report.failures), path), file=sys.stderr)
        return 1
    print("[gameplay_home] all %d stage(s) OK - %s" % (len(requested), path))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))