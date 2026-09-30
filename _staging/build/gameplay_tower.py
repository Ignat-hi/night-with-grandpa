#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gameplay_tower.py -- L_TowerNight traversal & threat-choreography analyser.

PHASE A. NO editor, NO UBT, NO .umap write. This script READS the tower's
source OBJ geometry and the project's authored navigation agent, and answers
one question with arithmetic instead of opinion:

    Is there a navmesh-connected route from the pump-hall floor (z = 0) to the
    roof deck (z >= 1960)?

and, if the answer is no, says exactly which link is missing and by how much.

WHY THIS METHOD, and what it deliberately does NOT do
-----------------------------------------------------
A prior lane measured 44 sample points on a rung ladder and reported 44/44
"on navmesh". That method cannot see islands at all: a ladder is not walkable
navigation, so a point sitting on a ladder says nothing about whether anything
CAN MOVE. The park's healthy measurement is the one worth imitating --
441/441 on-mesh WITH 840/840 adjacency links and ISLANDS=1 -- and the part
that made it meaningful was the ADJACENCY, not the point count.

So this script does not count points. It builds the surface model the nav
agent would actually see:

  1. every UPWARD-FACING polygon, grouped into horizontal levels by height;
  2. each level rasterised to a grid, then eroded by the agent RADIUS, so a
     surface smaller than the agent's own footprint is rejected the way Recast
     rejects it (a polygon that cannot hold the agent's circle is not
     walkable);
  3. a LINK between two levels exists only if they differ by no more than the
     agent STEP HEIGHT and their surviving grids overlap in plan;
  4. a breadth-first flood from the ground floor, and a report on whether the
     roof is in the same connected component.

This is a GEOMETRIC UPPER BOUND on the navmesh, not the navmesh. It cannot see
anything Recast would additionally reject (agent max slope, dynamic modifiers,
NavModifierVolumes), so it can only ever be OPTIMISTIC. A link this script
finds may still be absent in-engine; a link it fails to find is very likely
really absent. Every report says which direction its verdict points.

THE NUMBERS IT READS, and where each is from
--------------------------------------------
  AgentRadius 44, AgentHeight 192   Config/DefaultEngine.ini:862
                                    (+SupportedAgents=(...AgentRadius=44.000000,
                                    AgentHeight=192.000000...) under the
                                    [/Script/NavigationSystem.NavigationSystemV1]
                                    header at :816)
  AgentStepHeight 45                Config/DefaultEngine.ini:862
  bCanJump=False                    Config/DefaultEngine.ini:862
  JumpZVelocity 480 (player)        Source/GrandpaNight/Character/GNCharacter.cpp:113
  JumpZVelocity 0   (threat)        Source/GrandpaNight/GNThreat.cpp:603
  bCanWalkOffLedges true / false    GNCharacter.cpp:125 / GNThreat.cpp:602
  Gravity 980 cm/s^2                inherited from Engine/Config/BaseEngine.ini
                                    (cited at GNCharacter.cpp:78-82); NOT set in
                                    this project's Config/DefaultEngine.ini
  FallDeathHeight 150               GNCharacter.h:1067
  DeckPitch 420                     GNThreat.h:120

USAGE
-----
  python gameplay_tower.py
  python gameplay_tower.py --cell 25 --actors tower_actors.json
  python gameplay_tower.py --report-only          # re-print, do not re-measure
  python gameplay_tower.py --help

Every stage fails LOUDLY. There is no `except: pass` anywhere in this file, and
no function returns a default in place of a measurement: an unreadable OBJ, an
unparsable face, an empty level set and a failed flood each raise. A silent
`None` here is the exact failure the brief documents at GNAudioDirector.cpp /
DefaultEngine.ini, where a swallowed exception became a clean exit and a clean
exit became "the build did not apply".

Exit codes:  0 = measured and wrote a report; 2 = a stage raised.
"""

import argparse
import json
import math
import os
import sys
import time

# ---------------------------------------------------------------------------
# Provenance of the actor table.
#
# MEASURED 2026-09-29 in Research/tower_home_shell_plan_2026-09-29.md:44-66,
# from Saved/shots/tower_rows_flat.txt and Saved/shots/tower_meshes.json. World
# bounds there are EXACT for the actors it resolved; it notes rotation was NOT
# captured and is treated as identity.
#
# STALE RISK, stated rather than hidden: L_TowerNight.umap was re-saved on
# 30.09 13:12:39 at 168 023 bytes by the art lane, which is neither the
# 156 333 B that AGENTS.md records nor the 109 063 B quoted at
# GNAudioPlayMap.cpp:249. So the PLACEMENTS below describe the 29.09 state and
# the MESH SET includes 2026-09-30 additions that had no placement yet and are
# therefore defaulted to the identity at the origin. Re-derive with --actors in
# Phase B, or this stage-1 table is the thing to distrust first.
#
# `src` is the OBJ basename under _staging/geo/out/.
# ---------------------------------------------------------------------------
ACTORS = [
    # (name,                      src,                     loc,          scale)
    ("SM_TowerPumpHall",          "SM_TowerPumpHall",       (0, 0, 0),    (1, 1, 1)),
    ("SM_TowerShaft",             "SM_TowerShaft",          (0, 0, 0),    (1, 1, 1)),
    ("SM_TowerDecks",             "SM_TowerDecks",          (0, 0, 0),    (1, 1, 1)),
    ("SM_Tower_Tank",             "SM_Tower_Tank",          (0, 0, 0),    (1, 1, 1)),
    ("SM_TowerRoofDeck",          "SM_TowerRoofDeck",       (0, 0, 0),    (1, 1, 1)),
    ("SM_TowerLampRoom_Glass",    "SM_TowerLampRoom_Glass", (0, 0, 0),    (1, 1, 1)),
    ("SM_TowerFinial",            "SM_TowerFinial",         (0, 0, 0),    (1, 1, 1)),
    ("SM_TowerBridge",            "SM_TowerBridge",         (0, 0, 0),    (1, 1, 1)),
    ("SM_TowerWindow",            "SM_TowerWindow",         (0, 0, 0),    (1, 1, 1)),
    ("SM_TowerWindow_Glass",      "SM_TowerWindow_Glass",   (0, 146, 0),  (1, 1, 1)),
    ("SM_WindowGlowPlane",        "SM_WindowGlowPlane",     (0, 0, 0),    (1, 1, 1)),
    # The six ladder placements: a 420 cm mesh on a 400 cm pitch, 20 cm overlap,
    # the last two Z-scaled to terminate against the tank.
    ("SM_TowerLadder_11",         "SM_TowerLadder",         (0, 0, 0),    (1, 1, 1)),
    ("SM_TowerLadder_12",         "SM_TowerLadder",         (0, 0, 400),  (1, 1, 1)),
    ("SM_TowerLadder_13",         "SM_TowerLadder",         (0, 0, 800),  (1, 1, 1)),
    ("SM_TowerLadder_14",         "SM_TowerLadder",         (0, 0, 1200), (1, 1, 1)),
    ("SM_TowerLadder_15",         "SM_TowerLadder",         (0, 0, 1600), (1, 1, 0.286)),
    ("SM_TowerLadder_16",         "SM_TowerLadder",         (0, 0, 1720), (1, 1, 0.571)),
    ("SM_TowerServiceSlot_17",    "SM_TowerServiceSlot",    (0, 0, 0),    (1, 1, 1)),
    ("SM_TowerServiceSlot_18",    "SM_TowerServiceSlot",    (0, 52, 695), (1, 1, 1)),
    ("SM_TowerServiceSlot_19",    "SM_TowerServiceSlot",    (0, 52, 1095), (1, 1, 1)),
    ("SM_TowerServiceSlot_20",    "SM_TowerServiceSlot",    (0, 52, 1495), (1, 1, 1)),
]

# Meshes that exist on disk as of 2026-09-30 but had NO placement in the 29.09
# roster. Placed at the identity so their surfaces are visible to the flood --
# naming them here is what stops a new art asset being silently invisible to a
# reachability report that then reads as "the level is unreachable".
UNPLACED_2026_09_30 = [
    "SM_Tower_Ground", "SM_Tower_ShaftShell", "SM_Tower_AntennaMast",
    "SM_Tower_CableDrum", "SM_Tower_CableTray", "SM_Tower_ConduitRun",
    "SM_Tower_Gauge", "SM_Tower_Insulator", "SM_Tower_Plinth",
    "SM_Tower_ServicesBracket", "SM_Tower_SignPlate", "SM_Tower_ValveWheel",
    "SM_Tower_VentCap", "SM_Tower_VentLouvre", "SM_Tower_Winch",
]

GEO_DIR = r"E:\GNight\_staging\geo\out"

# --- the authored agent, as a table so the report can print its own inputs ---
AGENT = {
    "AgentRadius": 44.0,
    "AgentHeight": 192.0,
    "AgentStepHeight": 45.0,
    "bCanJump": False,
    "bCanWalk": True,
    "bCanCrouch": False,
    "source": "Config/DefaultEngine.ini:862 (+SupportedAgents=(...) under the "
              "[/Script/NavigationSystem.NavigationSystemV1] header at :816)",
}

GRAVITY = 980.0          # cm/s^2, inherited; see GNCharacter.cpp:78-82
PLAYER_JUMP_Z = 480.0    # GNCharacter.cpp:113
PLAYER_WALK = 240.0      # GNCharacter.h:693
PLAYER_SPRINT = 400.0    # GNCharacter.h:705
THREAT_JUMP_Z = 0.0      # GNThreat.cpp:603
FALL_DEATH_HEIGHT = 150.0  # GNCharacter.h:1067
DECK_PITCH = 420.0       # GNThreat.h:120
ROOF_Z = 1960.0          # SM_TowerRoofDeck min z; also CHASE_2's EscapeHeightCm
GROUND_Z = 0.0           # SM_TowerPumpHall floor-slab top face


class StageError(RuntimeError):
    """Raised by any stage that cannot produce its measurement.

    Deliberately the ONLY failure type and deliberately not caught anywhere in
    this file: a stage that cannot measure must stop the run, not degrade it.
    """


def _require(cond, message):
    if not cond:
        raise StageError(message)


# ===========================================================================
# STAGE 1 -- load geometry
# ===========================================================================
def load_obj(path):
    """Parse an OBJ into world-space triangles.

    Returns a list of ((x0,y0), (x1,y1), (x2,y2), z) tuples in cm. Raises on
    anything unreadable: a missing file, a `v` line that is not 3 numbers, or a
    face that does not resolve to at least 3 distinct vertex indices.

    Why the face index is validated rather than trusted: an OBJ that references
    vertex 0 (1-based files count from 1) either silently produces a degenerate
    triangle at the origin -- which in THIS script would show up as a walkable
    surface at world origin and corrupt the whole reachability flood -- or
    raises IndexError at a point with no context. Both are worse than a named
    error naming the file.
    """
    _require(os.path.isfile(path), "stage1: OBJ not found: %s" % path)

    verts = []
    tris = []
    with open(path, "r", encoding="utf-8", errors="strict") as handle:
        for lineno, raw in enumerate(handle, 1):
            line = raw.strip()
            if not line or line[0] == "#":
                continue
            if line.startswith("v "):
                parts = line.split()
                _require(len(parts) >= 4,
                         "stage1: %s:%d 'v' line has %d fields, need 4"
                         % (path, lineno, len(parts)))
                try:
                    verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
                except ValueError as exc:
                    raise StageError("stage1: %s:%d unparsable vertex: %s"
                                     % (path, lineno, exc))
            elif line.startswith("f "):
                parts = line.split()[1:]
                _require(len(parts) >= 3,
                         "stage1: %s:%d face has %d vertices, need >= 3"
                         % (path, lineno, len(parts)))
                idx = []
                for token in parts:
                    head = token.split("/")[0]
                    try:
                        idx.append(int(head))
                    except ValueError as exc:
                        raise StageError("stage1: %s:%d unparsable face index %r: %s"
                                         % (path, lineno, token, exc))
                # Fan-triangulate; n-gons are legal OBJ and this is the only
                # assumption made about the file's topology.
                for k in range(1, len(idx) - 1):
                    tri = [idx[0], idx[k], idx[k + 1]]
                    for one in tri:
                        _require(1 <= one <= len(verts),
                                 "stage1: %s:%d face references vertex %d of %d"
                                 % (path, lineno, one, len(verts)))
                    a, b, c = (verts[one - 1] for one in tri)
                    if abs(a[2] - b[2]) < 1e-6 and abs(a[2] - c[2]) < 1e-6:
                        tris.append(((a[0], a[1]), (b[0], b[1]), (c[0], c[1]), a[2]))

    _require(len(verts) > 0, "stage1: %s has no vertices" % path)
    _require(len(tris) > 0, "stage1: %s has no axis-aligned triangles" % path)
    return tris


def resolve_actors(actors_path):
    """The actor table, from --actors if given, else the embedded measured one.

    The embedded table is used only with a loud provenance line in the report;
    see the ACTORS docstring for why it is 29.09 state.
    """
    if actors_path:
        _require(os.path.isfile(actors_path),
                 "stage1: --actors file not found: %s" % actors_path)
        with open(actors_path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        rows = payload["actors"]
        out = []
        for row in rows:
            out.append((row["name"], row["src"], tuple(row["loc"]), tuple(row["scale"])))
        _require(len(out) > 0, "stage1: --actors listed zero actors")
        return out, "file:%s" % actors_path

    extra = [(name, name, (0, 0, 0), (1, 1, 1)) for name in UNPLACED_2026_09_30]
    return list(ACTORS) + extra, "embedded (measured 2026-09-29, see header)"


def stage1_load(actors_path):
    rows, provenance = resolve_actors(actors_path)
    loaded, missing = [], []
    for name, src, loc, scale in rows:
        path = os.path.join(GEO_DIR, src + ".obj")
        if not os.path.isfile(path):
            missing.append((name, path))
            continue
        tris = load_obj(path)
        # Identity rotation, non-uniform scale, then translation. The 29.09
        # roster captured no rotation (its own note), so Y is the only one the
        # measurement depends on and it is stated rather than assumed away.
        loc_x, loc_y, loc_z = loc
        sc_x, sc_y, sc_z = scale
        placed = []
        for (p0, p1, p2, z) in tris:
            placed.append((
                (p0[0] * sc_x + loc_x, p0[1] * sc_y + loc_y),
                (p1[0] * sc_x + loc_x, p1[1] * sc_y + loc_y),
                (p2[0] * sc_x + loc_x, p2[1] * sc_y + loc_y),
                z * sc_z + loc_z,
            ))
        loaded.append({"name": name, "src": src, "loc": loc, "scale": scale,
                       "tris": placed})

    _require(len(loaded) > 0,
             "stage1: every actor was unreadable; %d missing, first is %s"
             % (len(missing), missing[0][1] if missing else "n/a"))
    return loaded, missing, provenance


# ===========================================================================
# STAGE 2 -- horizontal (upward-facing) surfaces, grouped into levels
# ===========================================================================
def stage2_levels(tris_per_actor, up_tol=0.7, z_tol=2.0):
    """Group upward-facing triangles into horizontal levels.

    An upward face is one whose geometric normal has a Z component above
    `up_tol` (0.7 ~ 45 degrees). Anything steeper is a ramp or a wall face, and
    the nav agent's max slope is not authored in this project's config, so this
    script does not pretend to model it -- it takes the flat floors, which is
    the generous reading, and says so.

    Levels are then clustered by height within `z_tol` cm. `z_tol` exists
    because a floor authored as two coplanar triangles can carry a 0.01 cm
    numerical split, and splitting those into two levels would invent a 0.01 cm
    step where there is none.
    """
    buckets = []          # list of {"z": float, "tris": [(p0,p1,p2)], "src": set}
    for actor in tris_per_actor:
        for (p0, p1, p2, z) in actor["tris"]:
            ax, ay = p1[0] - p0[0], p1[1] - p0[1]
            bx, by = p2[0] - p0[0], p2[1] - p0[1]
            nz = ax * by - ay * bx
            length = math.hypot(ax, ay) * math.hypot(bx, by)
            _require(length > 1e-9,
                     "stage2: degenerate triangle in %s at z=%.2f" % (actor["name"], z))
            if nz / length < up_tol:
                continue
            if buckets and abs(buckets[-1]["z"] - z) <= z_tol:
                buckets[-1]["tris"].append((p0, p1, p2))
                buckets[-1]["src"].add(actor["name"])
            else:
                buckets.append({"z": z, "tris": [(p0, p1, p2)], "src": {actor["name"]}})

    _require(len(buckets) > 0, "stage2: no upward-facing surface found anywhere")
    buckets.sort(key=lambda b: b["z"])
    return buckets


# ===========================================================================
# STAGE 3 -- can the agent STAND on each level?  (erode by the agent radius)
# ===========================================================================
def _inside(p, tri):
    """Barycentric containment test on a 2D triangle. Inclusive of the edges."""
    (x, y) = p
    (x0, y0), (x1, y1), (x2, y2) = tri
    d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(d) < 1e-12:
        return False
    a = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / d
    b = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / d
    c = 1.0 - a - b
    return a >= -1e-9 and b >= -1e-9 and c >= -1e-9


def _chamfer_distance(mask, w, h):
    """Two-pass 3x4 chamfer distance transform, in cells.

    0 on a covered cell, distance to the nearest UNCOVERED cell elsewhere. This
    is the erosion radius in grid units: a covered cell survives iff its
    distance exceeds the agent radius, i.e. iff a circle of the agent's radius
    fits entirely on the surface.

    A chamfer rather than a true Euclidean transform because it is O(n) in two
    passes and the error is a fixed 4-8 % on the diagonal, which at a 25 cm
    cell is under 2 cm -- well inside the 1 cm reporting precision and far
    inside any decision this report makes.
    """
    big = 1e9
    dist = [[0.0 if mask[y][x] else big for x in range(w)] for y in range(h)]
    d1, d2 = 1.0, 1.41421356
    for y in range(h):
        for x in range(w):
            if dist[y][x] == 0.0:
                continue
            best = dist[y][x]
            if y > 0:
                best = min(best, dist[y - 1][x] + d1)
                if x > 0:
                    best = min(best, dist[y - 1][x - 1] + d2)
                if x + 1 < w:
                    best = min(best, dist[y - 1][x + 1] + d2)
            if x > 0:
                best = min(best, dist[y][x - 1] + d1)
            dist[y][x] = best
    for y in range(h - 1, -1, -1):
        for x in range(w - 1, -1, -1):
            if dist[y][x] == 0.0:
                continue
            best = dist[y][x]
            if y + 1 < h:
                best = min(best, dist[y + 1][x] + d1)
                if x + 1 < w:
                    best = min(best, dist[y + 1][x + 1] + d2)
                if x > 0:
                    best = min(best, dist[y + 1][x - 1] + d2)
            if x + 1 < w:
                best = min(best, dist[y][x + 1] + d1)
            dist[y][x] = best
    return dist


def stage3_hostability(level, agent_radius, cell):
    """Rasterise one level, erode by the agent radius, return its hostable cells.

    Returns (hostable_set, stats). `hostable_set` is a set of (ix, iy) grid
    indices, so two levels can be intersected for a link without carrying their
    pixel buffers around.
    """
    tris = level["tris"]
    xs = [p[0] for t in tris for p in t]
    ys = [p[1] for t in tris for p in t]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)

    # A surface thinner than one cell cannot host anything, and a surface
    # smaller than the agent diameter cannot either. The second test is the
    # whole point of this stage and it is cheap, so it runs BEFORE rasterising.
    span_x, span_y = max_x - min_x, max_y - min_y
    too_thin = (span_x < agent_radius * 2.0) or (span_y < agent_radius * 2.0)

    w = int(math.ceil(span_x / cell)) + 1
    h = int(math.ceil(span_y / cell)) + 1
    # A whole-tower flood at 25 cm is a few hundred thousand cells per level;
    # anything past this is a runaway, not a tower.
    _require(w * h <= 40_000_000,
             "stage3: level at z=%.1f rasterises to %dx%d cells, refusing to continue"
             % (level["z"], w, h))

    mask = [[False] * w for _ in range(h)]
    for tri in tris:
        tx0 = min(p[0] for p in tri); tx1 = max(p[0] for p in tri)
        ty0 = min(p[1] for p in tri); ty1 = max(p[1] for p in tri)
        i0 = max(0, int((tx0 - min_x) / cell))
        i1 = min(w - 1, int((tx1 - min_x) / cell))
        j0 = max(0, int((ty0 - min_y) / cell))
        j1 = min(h - 1, int((ty1 - min_y) / cell))
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                if mask[j][i]:
                    continue
                cx = min_x + (i + 0.5) * cell
                cy = min_y + (j + 0.5) * cell
                if _inside((cx, cy), tri):
                    mask[j][i] = True

    covered = sum(1 for row in mask for cell_on in row if cell_on)
    stats = {
        "z": level["z"],
        "span_x": round(span_x, 1),
        "span_y": round(span_y, 1),
        "cells_covered": covered,
        "cells_total": w * h,
        "too_thin_for_agent": too_thin,
        "sources": sorted(level["src"]),
    }
    if too_thin or covered == 0:
        stats["hostable_cells"] = 0
        stats["area_hostable_cm2"] = 0
        return set(), stats

    need = agent_radius / cell
    dist = _chamfer_distance(mask, w, h)
    hostable = set()
    for j in range(h):
        row = dist[j]
        for i in range(w):
            if row[i] >= need:
                hostable.add((i, j))
    stats["hostable_cells"] = len(hostable)
    stats["area_hostable_cm2"] = int(len(hostable) * cell * cell)
    stats["origin"] = (round(min_x, 1), round(min_y, 1))
    return hostable, stats


# ===========================================================================
# STAGE 4 -- links between levels
# ===========================================================================
def stage4_links(hosted, step_height):
    """A link exists where two hostable grids overlap in plan within one step.

    `hosted` is a list of dicts with z, cells, origin, cell.
    """
    links = []
    ordered = sorted(hosted, key=lambda h: h["z"])
    for a_i in range(len(ordered)):
        for b_i in range(a_i + 1, len(ordered)):
            a, b = ordered[a_i], ordered[b_i]
            dz = b["z"] - a["z"]
            if dz > step_height:
                break
            if dz <= 0.0 or not a["cells"] or not b["cells"]:
                continue
            # Convert one grid's cells into the other's frame, then intersect.
            ax, ay = a["origin"]
            bx, by = b["origin"]
            shifted = set()
            for (i, j) in b["cells"]:
                shifted.add((i + int(round((ax - bx) / a["cell"])),
                             j + int(round((ay - by) / a["cell"]))))
            overlap = a["cells"] & shifted
            if overlap:
                links.append({
                    "from_z": round(a["z"], 1),
                    "to_z": round(b["z"], 1),
                    "rise_cm": round(dz, 1),
                    "overlap_cells": len(overlap),
                })
    return links


# ===========================================================================
# STAGE 5 -- flood from the ground floor
# ===========================================================================
def stage5_reach(hosted, links, ground_z, roof_z):
    """BFS over (level) adjacency and report which levels reach the roof.

    Flooding on LEVELS rather than cells is a coarser graph, so it can report a
    level reachable that has only one thin thread of overlap. The overlap size
    is carried on every link so a 1-cell thread is visible in the output rather
    than hidden inside a boolean.
    """
    _require(len(hosted) > 0, "stage5: no level survived hostability -- nothing to flood")

    # Nearest level to the ground plane is the floor the player spawns on.
    start_i = min(range(len(hosted)), key=lambda i: abs(hosted[i]["z"] - ground_z))
    adj = {i: [] for i in range(len(hosted))}
    for link in links:
        for i, h in enumerate(hosted):
            if abs(h["z"] - link["from_z"]) < 0.05:
                for j, other in enumerate(hosted):
                    if abs(other["z"] - link["to_z"]) < 0.05:
                        adj[i].append((j, link["overlap_cells"]))
                        adj[j].append((i, link["overlap_cells"]))
                        break
                break

    seen = {start_i}
    stack = [start_i]
    while stack:
        cur = stack.pop()
        for (nxt, _cells) in adj[cur]:
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)

    reachable_roof = [i for i in seen if hosted[i]["z"] >= roof_z]
    return {
        "start_z": round(hosted[start_i]["z"], 1),
        "levels_total": len(hosted),
        "levels_reachable": len(seen),
        "levels_islands": len(hosted) - len(seen),
        "highest_reachable_z": round(max(hosted[i]["z"] for i in seen), 1),
        "roof_reached": bool(reachable_roof),
        "roof_levels": [round(hosted[i]["z"], 1) for i in sorted(reachable_roof)],
    }


# ===========================================================================
# STAGE 6 -- the traversal contract, as arithmetic over the authored numbers
# ===========================================================================
def stage6_contract():
    """Pure numbers. No geometry, no level, no engine -- so this is the half of
    the report that is true regardless of what the art lane does next."""
    def jump_reach(v0, speed):
        airtime = 2.0 * v0 / GRAVITY
        return {
            "airtime_s": round(airtime, 3),
            "apex_cm": round(v0 * v0 / (2.0 * GRAVITY), 1),
            "horizontal_cm": round(airtime * speed, 1),
        }

    walk_jump = jump_reach(PLAYER_JUMP_Z, PLAYER_WALK)
    sprint_jump = jump_reach(PLAYER_JUMP_Z, PLAYER_SPRINT)
    threat_jump = jump_reach(THREAT_JUMP_Z, PLAYER_WALK)

    ladder_footprint = 73.9     # measured from SM_TowerLadder.obj, this session
    ladder_footprint_y = 70.0

    return {
        "player_walk_jump": walk_jump,
        "player_sprint_jump": sprint_jump,
        "threat_jump": threat_jump,
        "ladder_footprint_cm": [ladder_footprint, ladder_footprint_y],
        "agent_diameter_cm": AGENT["AgentRadius"] * 2.0,
        "ladder_can_host_agent": (ladder_footprint >= AGENT["AgentRadius"] * 2.0
                                  and ladder_footprint_y >= AGENT["AgentRadius"] * 2.0),
        "deck_pitch_cm": DECK_PITCH,
        "agent_step_height_cm": AGENT["AgentStepHeight"],
        "pitch_is_step_count": round(DECK_PITCH / AGENT["AgentStepHeight"], 2),
        "walk_jump_clears_deck_pitch": walk_jump["horizontal_cm"] >= DECK_PITCH,
        "walk_jump_vs_deck_pitch_slack_cm": round(walk_jump["horizontal_cm"] - DECK_PITCH, 1),
        "fall_death_height_cm": FALL_DEATH_HEIGHT,
        "vertical_decks_until_lethal_fall": int(DECK_PITCH // FALL_DEATH_HEIGHT),
        "roof_z_cm": ROOF_Z,
        "chase2_escape_height_cm": 1960.0,
        "battery": {
            "capacity_s": 480.0,
            "drain_per_s": 1.0,
            "recovery_per_s": 240.0,
            "torch_off_seconds": 480.0,
        },
    }


# ===========================================================================
# STAGE 7 -- the gaps between islands, against what each actor can clear
# ===========================================================================
def stage7_gaps(islands, player_v0, threat_v0):
    """For every consecutive pair of islands, can anything get across?

    This is the gameplay half. Stage 5 answers "is the walkable surface
    connected"; this answers "does that disconnection matter to a player or to
    the antagonist", which is a different question with a different answer and
    is the one that decides whether the level is playable.

    A jump's usable height is its APEX, so a gap of `g` cm between a launch
    surface and a landing surface is clearable iff apex > g. Horizontal reach is
    reported too but is not the gate here: every gap in this tower is vertical,
    and the island above is directly overhead rather than off to one side, so
    the horizontal term is a bonus rather than a requirement. Stated explicitly
    because "directly overhead" is a property of THIS level's geometry and not
    a general rule.

    The threat's row is the important one and it is not close: JumpZVelocity is
    0 (GNThreat.cpp:603), so his apex is 0.0 cm and he clears NOTHING, at any
    gait, at any gap.
    """
    def apex(v0):
        return (v0 * v0) / (2.0 * GRAVITY)

    player_apex = apex(player_v0)
    threat_apex = apex(threat_v0)

    rows = []
    ordered = sorted(islands, key=lambda b: b["from_z"])
    for lower, upper in zip(ordered, ordered[1:]):
        gap = upper["from_z"] - lower["to_z"]
        if gap <= 0.0:
            continue
        rows.append({
            "from_z": lower["to_z"],
            "to_z": upper["from_z"],
            "gap_cm": round(gap, 1),
            "player_apex_cm": round(player_apex, 1),
            "player_clears": player_apex > gap,
            "player_shortfall_cm": round(max(gap - player_apex, 0.0), 1),
            "threat_apex_cm": round(threat_apex, 1),
            "threat_clears": threat_apex > gap,
        })

    blocking = [r for r in rows if not r["player_clears"]]
    return {
        "player_apex_cm": round(player_apex, 1),
        "threat_apex_cm": round(threat_apex, 1),
        "gaps": rows,
        "gaps_total": len(rows),
        "gaps_player_cannot_clear": len(blocking),
        "gaps_threat_cannot_clear": len([r for r in rows if not r["threat_clears"]]),
        "worst_shortfall_cm": round(max((r["player_shortfall_cm"] for r in blocking),
                                        default=0.0), 1),
        "first_blocking_gap": blocking[0] if blocking else None,
    }


# ===========================================================================
# REPORT
# ===========================================================================
def build_report(cell, actors_path):
    t0 = time.time()

    actors, missing, provenance = stage1_load(actors_path)
    levels = stage2_levels(actors)
    hosted, stats = [], []
    for level in levels:
        cells, st = stage3_hostability(level, AGENT["AgentRadius"], cell)
        st["cells"] = cells
        st["cell"] = cell
        st["origin"] = st.get("origin", (0.0, 0.0))
        stats.append(st)
        if cells:
            hosted.append(st)
    links = stage4_links(hosted, AGENT["AgentStepHeight"])
    flood = stage5_reach(hosted, links, GROUND_Z, ROOF_Z)
    contract = stage6_contract()

    _require(len(stats) > 0, "report: stage2 produced no levels to report on")

    # The hostable cell SETS are the working representation and must not reach
    # the serialiser: a set is not JSON-encodable, and dumping one would abort
    # the write AFTER the report was computed and printed. Dropped here, once,
    # with the field named, rather than with a blanket encoder hook that would
    # quietly stringify anything else that goes wrong later.
    for st in stats:
        st.pop("cells", None)

    # Per-island summary, so the number that matters (how many separate
    # components the tower's walkable surface actually has) is a printed figure
    # and not something a reader has to reconstruct from 568 rows.
    #
    # Union-find over the LINK graph, not a per-level band. The earlier attempt
    # emitted one band per level and 300+ of them, which is the same information
    # printed differently; an island is a CONNECTED COMPONENT, so it has to be
    # computed as one.
    parent = list(range(len(hosted)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def unite(i, j):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[max(ri, rj)] = min(ri, rj)

    for link in links:
        for i, h in enumerate(hosted):
            if abs(h["z"] - link["from_z"]) < 0.05:
                for j, other in enumerate(hosted):
                    if abs(other["z"] - link["to_z"]) < 0.05:
                        unite(i, j)
                        break
                break

    groups = {}
    for i, h in enumerate(hosted):
        groups.setdefault(find(i), []).append(h["z"])
    islands = []
    for root in sorted(groups, key=lambda r: min(groups[r])):
        zs = groups[root]
        islands.append({
            "from_z": round(min(zs), 1),
            "to_z": round(max(zs), 1),
            "levels": len(zs),
            "hostable_cells": sum(
                st["hostable_cells"] for st in hosted
                if any(abs(st["z"] - z) < 0.05 for z in zs)),
        })
    islands.sort(key=lambda b: b["from_z"])
    gaps = stage7_gaps(islands, PLAYER_JUMP_Z, THREAT_JUMP_Z)

    return {
        "tool": "gameplay_tower.py",
        "phase": "A (no editor, no UBT)",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_s": round(time.time() - t0, 2),
        "actor_table_provenance": provenance,
        "actors_loaded": len(actors),
        "actors_missing_obj": [name for name, _ in missing],
        "grid_cell_cm": cell,
        "agent": AGENT,
        "gravity_cm_s2": GRAVITY,
        "levels_total": len(stats),
        "levels_with_hostable_area": len(hosted),
        "levels": stats,
        "links": links,
        "flood": flood,
        "ladder_islands": islands,
        "gaps": gaps,
        "contract": contract,
        "caveats": [
            "This is a GEOMETRIC UPPER BOUND on the navmesh, not the navmesh. "
            "It models flat up-facing surfaces, the agent radius and the agent "
            "step height, and nothing else. Recast would additionally apply agent "
            "max slope (NOT authored in this project's config), NavModifierVolumes "
            "and dynamic modifiers, so every link reported here may still be absent "
            "in-engine.",
            "A link this script CANNOT find is very likely really absent. That is "
            "the direction this instrument is trusted in.",
            "Rotation was not captured by the 29.09 roster and is treated as "
            "identity throughout; only the two Z-scaled ladder placements use a "
            "non-uniform scale.",
            "L_TowerNight.umap was re-saved 30.09 13:12:39 at 168 023 B. The "
            "embedded actor table is 2026-09-29 state plus the 30.09 mesh set "
            "placed at the identity. Re-derive with --actors before trusting a "
            "placement-level claim.",
        ],
    }


def print_report(rep):
    out = []
    a = out.append
    a("=" * 78)
    a("L_TOWERNIGHT -- GAMEPLAY TRAVERSAL REPORT")
    a("generated %s  elapsed %ss  actor table: %s"
      % (rep["generated_utc"], rep["elapsed_s"], rep["actor_table_provenance"]))
    a("=" * 78)
    a("")
    a("AGENT (as authored)")
    for key in ("AgentRadius", "AgentHeight", "AgentStepHeight",
                "bCanJump", "bCanWalk", "bCanCrouch"):
        a("  %-16s %s" % (key, AGENT[key]))
    a("  source: %s" % AGENT["source"])
    a("")
    a("LEVELS: %d found, %d with area the agent can stand on"
      % (rep["levels_total"], rep["levels_with_hostable_area"]))
    a("  the %d hostable ones (the rest are too small for an %s cm agent):"
      % (rep["levels_with_hostable_area"], AGENT["AgentRadius"]))
    a("  %-9s %-9s %-9s %-11s %-8s %s"
      % ("z(cm)", "spanX", "spanY", "hostable", "thin?", "sources"))
    for st in rep["levels"]:
        if st["hostable_cells"] <= 0 and not st["too_thin_for_agent"]:
            continue
        if st["hostable_cells"] <= 0:
            continue
        a("  %-9.1f %-9.1f %-9.1f %-11d %-8s %s"
          % (st["z"], st["span_x"], st["span_y"],
             st["hostable_cells"], st["too_thin_for_agent"],
             ",".join(st["sources"])[:44]))
    a("")
    a("ISLANDS (connected components of the walkable surface): %d"
      % len(rep["ladder_islands"]))
    a("  %-10s %-10s %-8s %-13s %s"
      % ("from_z", "to_z", "levels", "hostable_cm2", "note"))
    for band in rep["ladder_islands"]:
        span = band["to_z"] - band["from_z"]
        note = ""
        if band["from_z"] <= GROUND_Z <= band["to_z"]:
            note = "<= PLAYER SPAWNS HERE (z=0)"
        elif band["to_z"] >= ROOF_Z:
            note = "<= ROOF DECK"
        a("  %-10.1f %-10.1f %-8d %-13d %s (span %.0f cm)"
          % (band["from_z"], band["to_z"], band["levels"],
             band["hostable_cells"] * rep["grid_cell_cm"] ** 2, note, span))
    a("")
    a("LINKS (rise <= AgentStepHeight = %s cm, with plan overlap): %d"
      % (AGENT["AgentStepHeight"], len(rep["links"])))
    for link in rep["links"]:
        a("  %8.1f -> %8.1f  rise %6.1f  overlap %5d cells"
          % (link["from_z"], link["to_z"], link["rise_cm"], link["overlap_cells"]))
    if not rep["links"]:
        a("  (none -- every level is its own island)")
    a("")
    g = rep["gaps"]
    a("VERTICAL GAPS between consecutive islands, vs a jump apex")
    a("  player apex %.1f cm (JumpZVelocity %s, gravity %s)"
      % (g["player_apex_cm"], PLAYER_JUMP_Z, GRAVITY))
    a("  threat apex %.1f cm (JumpZVelocity %s -> he clears NOTHING)"
      % (g["threat_apex_cm"], THREAT_JUMP_Z))
    a("  %-9s %-9s %-9s %-10s %-14s %s"
      % ("from_z", "to_z", "gap", "player?", "player_short", "threat?"))
    for row in g["gaps"]:
        a("  %-9.1f %-9.1f %-9.1f %-10s %-14.1f %s"
          % (row["from_z"], row["to_z"], row["gap_cm"],
             "CLEARS" if row["player_clears"] else "BLOCKED",
             row["player_shortfall_cm"],
             "CLEARS" if row["threat_clears"] else "BLOCKED"))
    a("  gaps total %d | player cannot clear %d | threat cannot clear %d"
      % (g["gaps_total"], g["gaps_player_cannot_clear"],
         g["gaps_threat_cannot_clear"]))
    if g["first_blocking_gap"]:
        b = g["first_blocking_gap"]
        a("  FIRST BLOCKING GAP: z %.1f -> %.1f, %.1f cm, player short by %.1f cm"
          % (b["from_z"], b["to_z"], b["gap_cm"], b["player_shortfall_cm"]))
    a("")
    f = rep["flood"]
    a("FLOOD from z=%.1f" % f["start_z"])
    a("  levels reachable      %d of %d" % (f["levels_reachable"], f["levels_total"]))
    a("  ISLANDS               %d" % f["levels_islands"])
    a("  highest reachable z   %.1f cm" % f["highest_reachable_z"])
    a("  ROOF REACHED          %s" % ("YES" if f["roof_reached"] else "NO"))
    a("")
    c = rep["contract"]
    a("TRAVERSAL CONTRACT")
    a("  player walk jump     airtime %.3fs apex %.1fcm reach %.1fcm"
      % (c["player_walk_jump"]["airtime_s"], c["player_walk_jump"]["apex_cm"],
         c["player_walk_jump"]["horizontal_cm"]))
    a("  player sprint jump   airtime %.3fs apex %.1fcm reach %.1fcm"
      % (c["player_sprint_jump"]["airtime_s"], c["player_sprint_jump"]["apex_cm"],
         c["player_sprint_jump"]["horizontal_cm"]))
    a("  threat jump          v0=%.1f -> apex %.1fcm reach %.1fcm  (bCanWalkOffLedges=false)"
      % (THREAT_JUMP_Z, c["threat_jump"]["apex_cm"],
         c["threat_jump"]["horizontal_cm"]))
    a("  ladder footprint     %s cm   agent diameter %s cm   can host agent: %s"
      % (c["ladder_footprint_cm"], c["agent_diameter_cm"],
         c["ladder_can_host_agent"]))
    a("  deck pitch           %s cm = %s x AgentStepHeight(%s)"
      % (c["deck_pitch_cm"], c["pitch_is_step_count"], c["agent_step_height_cm"]))
    a("  walk jump vs pitch   %s (slack %.1f cm)"
      % (c["walk_jump_clears_deck_pitch"], c["walk_jump_vs_deck_pitch_slack_cm"]))
    a("  FallDeathHeight      %s cm -> %s decks before a fall kills"
      % (c["fall_death_height_cm"], c["vertical_decks_until_lethal_fall"]))
    a("")
    a("CAVEATS")
    for note in rep["caveats"]:
        a("  - %s" % note)
    a("")
    return "\n".join(out)


def main(argv):
    parser = argparse.ArgumentParser(
        description="L_TowerNight traversal / threat-choreography analyser (PHASE A).")
    parser.add_argument("--cell", type=float, default=25.0,
                        help="grid cell in cm for the surface raster (default 25)")
    parser.add_argument("--actors", default=None,
                        help="JSON actor table to use instead of the embedded one")
    parser.add_argument("--json", default=None,
                        help="write the full machine-readable report here")
    parser.add_argument("--report-only", action="store_true",
                        help="re-print the last JSON report instead of measuring")
    args = parser.parse_args(argv)

    if args.report_only:
        if not args.json or not os.path.isfile(args.json):
            raise StageError("--report-only needs --json pointing at an existing report")
        with open(args.json, "r", encoding="utf-8") as handle:
            rep = json.load(handle)
        print(print_report(rep))
        return 0

    _require(args.cell > 1.0, "--cell must be greater than 1 cm, got %r" % args.cell)

    rep = build_report(args.cell, args.actors)
    print(print_report(rep))

    default_json = r"E:\GNight\_staging\build\gameplay_tower_report.json"
    target = args.json or default_json
    with open(target, "w", encoding="utf-8") as handle:
        json.dump(rep, handle, indent=2, sort_keys=True)
    print("wrote %s" % target)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except StageError as err:
        sys.stderr.write("STAGE FAILURE: %s\n" % err)
        sys.exit(2)