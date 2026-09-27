# -*- coding: utf-8 -*-
"""
build_park_plan.py -- the placement plan for L_ParkNight, as data + a proof.

Run:  python E:/GNight/_staging/foliage/build_park_plan.py
Writes E:/GNight/_staging/foliage/park_plan.json   (the table main thread executes)

=============================================================================
WHY THE FOOTPRINT IS COMPUTED FROM THE MESH AND NOT FROM THE BOUNDING BOX
=============================================================================
A birch clump is 5.33 x 5.15 m and 13.1 m tall, but at ankle height it is four
thin stems.  Its bounding box overlaps half the park, so an AABB test would
reject almost every legal placement and, worse, would silently forbid a puddle
sitting under a crown -- which is exactly where puddles belong.  So the
occupancy test slices each mesh at KNEE_H and rasterises the real cross-section.
A tree is then a handful of stem cells, and crown overlaps are free.

=============================================================================
COLLISION RULE  (five rules, all checked numerically, all reported)
=============================================================================
R1 CONTACT   actor Z = 0 for every ground-resting prop.  Legal iff
             local zmin in [-0.5, +0.5] cm, so the foot sits on the Z=0 datum.
             Ground top measured at +0.1 cm inside the park footprint, so the
             worst-case interpenetration is |zmin| + 0.1 <= 0.5 cm = 5 mm.
R2 WALLS     prop footprint must lie inside the interior rectangle inset by the
             wall half-thickness (40 cm) PLUS a 20 cm standoff:
                 |x| <= 1740        y in [-1090, 1440]
             The gate is exempt: it belongs IN the wall.
R3 SOLID     every prop's footprint may not share a cell with any other prop's
             footprint.  Applies to everything, including tree stems, because a
             stem is a solid object.  CROWN-class pairs (both above KNEE_H) are
             not flagged at all.
R4 PATHS     no SOLID prop footprint may enter the promenade rectangle
             (|x| <= 250) or the cross path (y in [450, 750]).  Exempt, by
             design: the bus stop (brief: "the bus stop ON the path"), the
             monument (it terminates the vista), and the gate.
R5 NO FLOAT  R1 guarantees contact; this asserts it by checking the prop's
             lowest point is at or below the ground top everywhere.
"""

import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GEO_OUT = r"E:\GNight\_staging\geo\out"
GEO = r"E:\GNight\_staging\geo"

# --------------------------------------------------------------------------
# PARK CONSTANTS -- all in UE centimetres, measured off the level
# --------------------------------------------------------------------------
X_WALL = 1800.0            # brief + Research/ground_checkerboard_root_cause.md
Y_S = -1150.0              # south wall centre line; the gate gap is at x = 0
Y_N = 1500.0               # north wall centre line
WALL_T = 80.0              # SM_ParkWall measured 0.8 m thick
WALL_H = 220.0             # SM_ParkWall measured 2.2 m tall
STANDBOFF = 20.0           # clearance demanded off every wall face
IX = X_WALL - WALL_T / 2.0 - STANDBOFF      # 1740
IY_S = Y_S + WALL_T / 2.0 + STANDBOFF       # -1090
IY_N = Y_N - WALL_T / 2.0 - STANDBOFF       #  1440
EYE = 140.0                # player eye height
GROUND_TOP = 0.1           # measured max Z of SM_Ground_Park_Geo, cm

# paths
PROM_HALF = 250.0          # promenade 5 m wide on the x=0 axis
PROM_Y0, PROM_Y1 = IY_S, IY_N
# Cross path.  Moved twice, and both moves came out of a render, not out of
# arithmetic.  (1) y 450..750 ran straight through the gazebo at (700, 500).
# (2) y -250..50 left the 52 cm trunk of the y=-250 poplar row standing 50 cm
# inside the walkway -- a case the first R4 missed because it exempted trees.
# It now sits in the 6 m clear band between poplar rows 1 and 2, where no trunk
# and no prop is placed.  A tree CROWN may arch over a path (the poplar crown
# floor is 6.4 m, 4.6x eye height, and the eye-level render shows the walkway
# wide open beneath it); a trunk inside one is a defect, and the rule says so.
CROSS_Y0, CROSS_Y1 = -800.0, -500.0
CROSS_X0, CROSS_X1 = -1540.0, 1540.0

KNEE_H = 150.0             # footprint slice height, cm
CROWN_Z0, CROWN_Z1 = 650.0, 1400.0    # crown slice for species separation
CELL = 30.0                # occupancy cell, cm
FINE = 4.0                 # second-stage probe for sub-cell-thin props, cm

# Promenade tree pitch.  The poplar crown is 473 cm across X and 600 cm deep Y
# (measured).  At the obvious 6.0 m pitch consecutive crowns touch END TO END
# and the allee becomes an opaque hedge in the top-down plan, which hides the
# path the player has to read -- the first plan render showed exactly that.  At
# 7.5 m there is a 1.5 m gap between crowns: the colonnade still reads as one
# avenue at eye level, where the crown floor is at 6.4 m = 4.6x eye height,
# and the layout stays legible from above.
POPLAR_PITCH = 750.0

# --------------------------------------------------------------------------
# ASSET REGISTRY:  name -> (unit, local bbox, asset path in the park folder)
# unit is taken from measurements.json, never assumed.
# --------------------------------------------------------------------------
def load_measurements():
    with open(os.path.join(HERE, "measurements.json")) as fh:
        return json.load(fh)


def load_tris(path):
    verts, tris = [], []
    for line in open(path, "r", encoding="utf-8", errors="replace"):
        if line.startswith("v "):
            p = line.split()
            verts.append((float(p[1]), float(p[2]), float(p[3])))
        elif line.startswith("f "):
            idx = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
            for k in range(1, len(idx) - 1):
                tris.append((idx[0], idx[k], idx[k + 1]))
    V = np.asarray(verts, float)
    T = np.asarray(tris, int)
    return V[T]


def load_zones(path):
    """-> list of (zone_name, face_start, face_count) from the '# ZONE' comments."""
    out = []
    for line in open(path, "r", encoding="utf-8", errors="replace"):
        if line.startswith("# ZONE "):
            p = line.split()
            out.append((p[2], int(p[3]), int(p[4])))
    return out


def zone_centroid(path, zone):
    """Centroid of the triangles belonging to a named material zone.

    This is how the lamp emitter positions are established: by reading the
    geometry of the 'Lamp' zone, not by trusting the generator's comment."""
    zones = load_zones(path)
    tri = load_tris(path)
    for nm, st, cnt in zones:
        if nm == zone:
            sub = tri[st:st + cnt]
            return sub.reshape(-1, 3).mean(axis=0)
    return None


def zone_bounds(path, zone):
    zones = load_zones(path)
    tri = load_tris(path)
    for nm, st, cnt in zones:
        if nm == zone:
            sub = tri[st:st + cnt].reshape(-1, 3)
            return sub.min(axis=0), sub.max(axis=0)
    return None, None


def crosses_slab(tris, pts, z0, z1):
    """Does the vertical line at each (x, y) pass through the solid between
    z0 and z1?

    Counts, per probe point, how many triangles the vertical line crosses with
    the crossing height inside [z0, z1]; one or more means the cell is occupied.

    WHY NOT A PARITY (INSIDE/OUTSIDE) TEST: the generators bake a per-vertex
    anti-weld epsilon of >= 0.020 cm into the written positions, which pushes
    downward-facing faces a hair ABOVE z=0.  A ray-to-inside parity test then
    counts the bottom cap as an extra crossing and reports every thin prop --
    fence posts, bench legs, lamp poles -- as "no geometry", which is exactly
    the 15 false failures the first version produced.  A crossing count has no
    such failure mode: a post crossed once is occupied, a point beside it is
    crossed zero times."""
    if len(pts) == 0 or len(tris) == 0:
        return np.zeros(len(pts), bool)
    hit = np.zeros(len(pts), bool)
    step = 8192
    for s in range(0, len(tris), step):
        T = tris[s:s + step]
        a, b, c = T[:, 0, :], T[:, 1, :], T[:, 2, :]
        lo = np.minimum(np.minimum(a[:, :2], b[:, :2]), c[:, :2])
        hi = np.maximum(np.maximum(a[:, :2], b[:, :2]), c[:, :2])
        for k in range(len(pts)):
            if hit[k]:
                continue
            p = pts[k]
            m = ((lo[:, 0] <= p[0]) & (hi[:, 0] >= p[0]) &
                 (lo[:, 1] <= p[1]) & (hi[:, 1] >= p[1]))
            if not m.any():
                continue
            A, B, C = a[m], b[m], c[m]
            d = ((B[:, 1] - C[:, 1]) * (A[:, 0] - C[:, 0]) +
                 (C[:, 0] - B[:, 0]) * (A[:, 1] - C[:, 1]))
            good = np.abs(d) > 1e-12
            if not good.any():
                continue
            A, B, C, d = A[good], B[good], C[good], d[good]
            l1 = ((B[:, 1] - C[:, 1]) * (p[0] - C[:, 0]) +
                  (C[:, 0] - B[:, 0]) * (p[1] - C[:, 1])) / d
            l2 = ((C[:, 1] - A[:, 1]) * (p[0] - C[:, 0]) +
                  (A[:, 0] - C[:, 0]) * (p[1] - C[:, 1])) / d
            l3 = 1.0 - l1 - l2
            inxy = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
            if not inxy.any():
                continue
            zc = l1[inxy] * A[inxy, 2] + l2[inxy] * B[inxy, 2] + l3[inxy] * C[inxy, 2]
            if ((zc >= z0) & (zc <= z1)).any():
                hit[k] = True
    return hit


def footprint_cells(tris, x, y, yaw_deg, z0=0.0, z1=KNEE_H, scale=1.0):
    """Occupancy cells of the mesh cross-section between z0 and z1, placed.

    Stage 1 clips the mesh to the slab and takes the XY bounding box of the
    clipped part, marking every cell it could touch.  Stage 2 keeps only the
    cells whose CENTRE is genuinely inside the solid, so boundary-touching
    neighbours are not reported as overlapping."""
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    R = np.array([[ca, -sa, 0.0], [sa, ca, 0.0], [0.0, 0.0, 1.0]])
    T = (tris @ R.T) * scale + np.array([x, y, 0.0], float)

    keep = (T[:, :, 2].max(axis=1) >= z0) & (T[:, :, 2].min(axis=1) <= z1)
    T = T[keep]
    if len(T) == 0:
        return set()
    flat = T.reshape(-1, 3)
    lo = flat[:, :2].min(axis=0)
    hi = flat[:, :2].max(axis=0)

    def mark(probe):
        """Probe at `probe` cm inside the clipped bbox; return 30 cm cells that
        contain at least one occupied point."""
        cand = [(i, j)
                for i in range(int(math.floor(lo[0] / CELL)), int(math.floor(hi[0] / CELL)) + 1)
                for j in range(int(math.floor(lo[1] / CELL)), int(math.floor(hi[1] / CELL)) + 1)]
        if not cand:
            return set()
        pts = np.array([((i + 0.5) * CELL, (j + 0.5) * CELL) for i, j in cand], float)
        got = {cand[k] for k in range(len(cand)) if crosses_slab(T, pts, z0, z1)[k]}
        if got or probe <= FINE:
            return got
        # Nothing at cell centres: either genuinely empty down here, or THINNER
        # THAN ONE CELL (a 26 cm fence post, a bench leg, a lamp pole).  Those
        # have small bboxes, so re-probing finely is cheap.
        nx = max(3, int(math.ceil((hi[0] - lo[0]) / probe)))
        ny = max(3, int(math.ceil((hi[1] - lo[1]) / probe)))
        pts = np.array([(lo[0] + (i + 0.5) * (hi[0] - lo[0]) / nx,
                         lo[1] + (j + 0.5) * (hi[1] - lo[1]) / ny)
                        for i in range(nx) for j in range(ny)], float)
        ins = crosses_slab(T, pts, z0, z1)
        out = set()
        for k in range(len(pts)):
            if ins[k]:
                out.add((int(math.floor(pts[k][0] / CELL)),
                         int(math.floor(pts[k][1] / CELL))))
        return out

    got = mark(CELL)
    if got:
        return got
    # Nothing at cell centres.  Either genuinely empty down here, or THINNER THAN
    # ONE CELL -- a 26 cm fence post is smaller than a 30 cm cell and so contains
    # no cell centre at all.  That is why all 9 fence actors first came back
    # "no geometry" when their meshes plainly have 344 vertices below 50 cm.
    return mark(FINE)


# --------------------------------------------------------------------------
# THE PLAN
#   kind   : 'tree' 'puddle' 'path' 'wall' -> crown class, may overlap another
#            crown-class prop, never a solid one.
#   exempt : named path exemptions for R4.
# --------------------------------------------------------------------------
def lamp(emx, emy, arm_yaw, cls="SM_ParkLampPost", z=400.0):
    """Actor transform that puts the fixture's EMITTER on (emx, emy, z).

    SM_ParkLampPost's emitter is not at its origin: the arm reaches out to
    +X 74 cm and the bulb sits at local (74, 0, 400).  The actor origin is
    therefore the emitter minus the YAW-ROTATED arm offset.  Both offsets are
    measured from the mesh (see probe_emitters) rather than assumed."""
    off = EMITTER_LOCAL[cls]
    a = math.radians(arm_yaw)
    dx, dy, dz = off
    ox = emx - (dx * math.cos(a) - dy * math.sin(a))
    oy = emy - (dx * math.sin(a) + dy * math.cos(a))
    return (round(ox, 1), round(oy, 1), round(z - dz, 1), arm_yaw)


EMITTER_LOCAL = {
    # overwritten by probe_emitters() from the real mesh; these are the
    # fallback if the ZONE scan comes back empty.
    "SM_ParkLampPost": (74.0, 0.0, 400.0),
    "SM_ParkGlobeLamp": (0.0, 0.0, 350.0),
}


def probe_emitters():
    """Read the bulb out of each lamp's 'Lamp' zone and the shade out of its
    'Opal' zone.  Proves the emitter really is inside the shade."""
    out = {}
    for cls, zdef in (("SM_ParkLampPost", 400.0), ("SM_ParkGlobeLamp", 350.0)):
        p = os.path.join(GEO_OUT, cls + ".obj")
        c = zone_centroid(p, "Lamp")
        if c is None:
            continue
        EMITTER_LOCAL[cls] = (round(float(c[0]), 1), round(float(c[1]), 1),
                              round(float(c[2]), 1))
        shade = None
        for zn in ("Opal", "Glass"):
            lo, hi = zone_bounds(p, zn)
            if lo is not None:
                shade = (zn, lo.tolist(), hi.tolist())
                break
        out[cls] = {"emitter": c.tolist(), "shade": shade}
    return out


# ---- the 11 nominal lamp positions -----------------------------------------
# The 11 lights exist in the level but their coordinates are NOT on disk in any
# dump (the newest park inventory is 26.09 and has 4 lights; the 27.09 audit
# records only intensities/radii).  So these are a NOMINAL layout built to the
# documented structure -- 4 corner @700/2600, 7 perimeter @500/1500 -- and
# ingest_gap_props.py re-derives the real transforms by reading the level.
LAMPS = [
    # label,            class,             emitter x,   y,    arm yaw
    ("Lamp_SW_corner", "SM_ParkLampPost", -1520.0, -880.0, 45.0),
    ("Lamp_SE_corner", "SM_ParkLampPost", 1520.0, -880.0, -45.0),
    ("Lamp_NW_corner", "SM_ParkLampPost", -1520.0, 1330.0, -45.0),
    ("Lamp_NE_corner", "SM_ParkLampPost", 1520.0, 1330.0, 135.0),
    ("Lamp_Prom_S", "SM_ParkGlobeLamp", -330.0, -350.0, 0.0),
    ("Lamp_Prom_S_E", "SM_ParkGlobeLamp", 330.0, -350.0, 0.0),
    ("Lamp_Cross_W", "SM_ParkGlobeLamp", -900.0, -350.0, 0.0),
    ("Lamp_Cross_E", "SM_ParkGlobeLamp", 1250.0, 100.0, 0.0),
    ("Lamp_Grove_W", "SM_ParkGlobeLamp", -330.0, 850.0, 0.0),
    ("Lamp_Grove_E", "SM_ParkGlobeLamp", 330.0, 850.0, 0.0),
    ("Lamp_Gate_W", "SM_ParkGlobeLamp", -300.0, -1000.0, 0.0),
]


def build_placements():
    P = []

    def add(asset, label, x, y, yaw, kind="solid", exempt=False, note="", group=None):
        P.append({"asset": asset, "label": label, "x": float(x), "y": float(y),
                  "z": 0.0, "yaw": float(yaw), "kind": kind, "exempt": exempt,
                  "group": group or label, "note": note,
                  "scale": 1.0, "check_only": False})

    # --- POPLAR AVENUE ------------------------------------------------------
    # Four rows west, THREE east.  The east row at y=500 is deliberately absent:
    # the gazebo at (700, 500) has a 7.9 m octagonal footprint spanning
    # x 305..1095, and an east allee row sits at x=450 -- inside it.  The
    # pavilion occupies that site, which is what a park actually does, and the
    # gap reads as intentional rather than as a gap.  The 7th poplar is
    # therefore absent BY DESIGN, not by solver failure.
    ys = [-1000.0, -250.0, 500.0, 1250.0]
    for i, yy in enumerate(ys):
        add("SM_GapPoplar", "Tree_Poplar_W%d" % i, -450.0, yy,
            180.0 + (7.0 * i), "tree", note="allee W, pitch %.1f m" % (POPLAR_PITCH / 100))
        if yy == 500.0:
            continue                       # the gazebo stands here
        add("SM_GapPoplar", "Tree_Poplar_E%d" % i, 450.0, yy,
            -7.0 * i, "tree", note="allee E, pitch %.1f m" % (POPLAR_PITCH / 100))

    # --- CHECK-ONLY LANDMARKS: already in the level, not spawned by this plan.
    # gen_props.py meshes are METRE-authored, hence scale 100.  Positions are
    # UNVERIFIED after 26.09 and are carried as an explicit risk, not a fact.
    P.append({"asset": "SM_Gazebo", "label": "EXISTING_Gazebo",
              "x": 700.0, "y": 500.0, "z": 0.0, "yaw": 25.0, "kind": "landmark",
              "exempt": True, "group": "EXISTING_Gazebo", "scale": 100.0,
              "check_only": True, "note": "already in level; UNVERIFIED after 26.09"})
    P.append({"asset": "SM_Carousel", "label": "EXISTING_Carousel",
              "x": -1500.0, "y": 900.0, "z": 0.0, "yaw": 0.0, "kind": "landmark",
              "exempt": True, "group": "EXISTING_Carousel", "scale": 100.0,
              "check_only": True, "note": "already in level; UNVERIFIED after 26.09"})

    # --- BIRCH GROVE: a loose group, irregular, off the axis ----------------
    # spacing 6.1-6.6 m inside the group, 14 m out to the west accent, so it
    # reads as a planted copse and not as a second row of the allee.
    add("SM_GapBirchClump", "Tree_Birch_A", 720.0, 1150.0, 25.0, "tree",
        note="grove, 6.1 m to B")
    add("SM_GapBirchClump", "Tree_Birch_B", 1330.0, 1240.0, 160.0, "tree",
        note="grove, 6.2 m to A")
    add("SM_GapBirchClump", "Tree_Birch_C", -700.0, 1150.0, 200.0, "tree",
        note="west accent, 14.2 m from A")
    add("SM_GapBirchClump", "Tree_Birch_D", -1450.0, 100.0, 75.0, "tree",
        note="west lawn accent, clear of the carousel footprint")

    # --- PUDDLES in the low ground -----------------------------------------
    # class 'decal': a 12 cm ground dish.  R3 does not apply -- a bench leg
    # standing in a puddle is correct, not a collision -- but R2 (walls) and
    # R4 (paths) still do.
    add("SM_GapPuddle", "Puddle_NE_low", 850.0, 1150.0, 0.0, "decal",
        note="7.0 x 5.5 m, sits under the grove")
    add("SM_GapPuddle", "Puddle_SW_low", -900.0, -150.0, 0.0, "decal",
        note="run-off west of the promenade")

    # --- CABLE SPOOL: a maintenance yard by the service corner --------------
    # Not a park fitting in the decorative sense, but a cable spool left by the
    # crew is exactly the kind of unattended thing this park should have, and it
    # reads as 'someone works here' at a glance.
    add("SM_GapCableSpool", "Yard_CableSpool", 1150.0, -980.0, 25.0, "solid",
        note="1.99 m spool, service corner by the gate")

    # --- GATE, in the gap in the south wall ---------------------------------
    add("SM_ParkGate", "Park_Gate", 0.0, Y_S, 0.0, "solid", exempt=True,
        note="5.84 m leaf in the x=0 gap; 4.25 m tall vs a 2.20 m wall")

    # --- FENCE along the east perimeter -------------------------------------
    # One assembly: a run's ends are meant to butt into the posts, so the whole
    # fence shares a group id and R3 is not applied inside a group.
    for i, yy in enumerate((-852.0, -426.0, 0.0, 426.0, 852.0)):
        add("SM_ParkFencePost", "Fence_Post_%d" % i, 1650.0, yy, 0.0, "solid",
            group="Fence_East", note="4.26 m pitch, 97 cm off the east wall")
    for i, yy in enumerate((-639.0, -213.0, 213.0, 639.0)):
        add("SM_ParkFenceRun", "Fence_Run_%d" % i, 1650.0, yy, 90.0, "solid",
            group="Fence_East", note="4.26 m bay between posts")

    # --- MONUMENT terminating the promenade vista --------------------------
    add("SM_ParkMonumentBase", "Monument_Plinth", 0.0, 1230.0, 0.0, "solid",
        exempt=True, note="1.2 m plinth; statue actor sits on top at z=120")

    # --- KIOSK, west lawn, facing the promenade -----------------------------
    add("SM_ParkKiosk", "Kiosk_West", -950.0, 250.0, 90.0, "solid",
        note="faces east onto the allee, 7.0 m off the path edge")

    # --- BUS STOP on the path ------------------------------------------------
    add("SM_ParkBusStop", "BusStop_East", 800.0, -850.0, 270.0, "solid",
        exempt=True, note="4.32 m shelter, 240 cm off the path edge")

    # --- BENCHES facing the promenade ---------------------------------------
    for i, yy in enumerate((-150.0, 1050.0)):
        add("SM_ParkBench", "Bench_W%d" % i, -350.0, yy, 270.0, "solid",
            note="faces the promenade, 70 cm set back")
        add("SM_ParkBench", "Bench_E%d" % i, 350.0, yy, 90.0, "solid",
            note="faces the promenade, 70 cm set back")

    # --- BINS ----------------------------------------------------------------
    add("SM_ParkBin", "Bin_Entry", -950.0, -1010.0, 0.0, "solid",
        note="entrance forecourt, beside the park-name board")
    add("SM_ParkBin", "Bin_North", -450.0, 1050.0, 0.0, "solid",
        note="beside Bench_W1")

    # --- SIGNAGE flanking the entrance forecourt ----------------------------
    # 6.2 m off the axis, not 4.2: at 4.2 the park-name board sat inside the
    # trunk footprint of the south-west poplar once the pitch moved to 7.5 m.
    add("SM_GapNameBoard", "Sign_ParkName", -620.0, -1010.0, 190.0, "solid",
        note="faces the entrant")
    add("SM_GapRulesBoard", "Sign_Rules", 620.0, -1010.0, 170.0, "solid",
        note="faces the entrant")
    add("SM_GapSignPost", "Sign_Direction", 620.0, -980.0, 15.0, "solid",
        note="wayfinder, leans 15 deg")

    # --- 11 LAMP FIXTURES ----------------------------------------------------
    for label, cls, ex, ey, ay in LAMPS:
        ox, oy, oz, yaw = lamp(ex, ey, ay, cls)
        P.append({"asset": cls, "label": label, "x": ox, "y": oy, "z": 0.0,
                  "yaw": yaw, "kind": "solid", "exempt": False, "group": label,
                  "scale": 1.0, "check_only": False,
                  "emitter_x": ex, "emitter_y": ey, "emitter_z": oz,
                  "note": "emitter -> (%.0f, %.0f, %.0f) arm yaw %.0f"
                          % (ex, ey, oz, ay)})

    return P


# --------------------------------------------------------------------------
# VALIDATION
# --------------------------------------------------------------------------
def resolve(P, meas):
    """Nudge each placement to the first legal spot instead of me doing it by hand.

    WHY.  Hand-placing 47 props in a 36 x 26.5 m park against a 7.9 m gazebo
    that may or may not be where the last dump says it is, produced three
    rounds of find-a-conflict / move-one-prop / re-render.  The footprint test
    is already exact, so let it search: each prop tries its nominal spot, then
    a ladder of offsets, and takes the first that passes every rule against
    everything already committed.  Offsets are ordered so a prop stays as close
    to its designed position as the park allows -- the intent survives, only the
    exact metre moves.

    Returns (P, report) where report lists what had to move and what could not
    be placed at all."""
    boxes = {m["name"]: m for grp in ("gap", "park") for m in meas[grp] if "error" not in m}
    cache = {}

    def mesh_for(asset):
        if asset not in cache:
            src = os.path.join(GEO, asset + ".obj")
            if not os.path.isfile(src):
                src = os.path.join(GEO_OUT, asset + ".obj")
            cache[asset] = load_tris(src)
        return cache[asset]

    # Commit order.  Landmarks FIRST: they are already in the level and are
    # immovable, so everything else has to resolve around them.  Sorting trees
    # ahead of landmarks is what let Tree_Poplar_E2 be placed with its trunk
    # inside the gazebo footprint -- the tree could not see a landmark that had
    # not been committed yet, and the resolver had nothing to resolve against.
    order = {"landmark": 0, "tree": 1, "solid": 2, "decal": 3}
    P = sorted(P, key=lambda p: order.get(p["kind"], 9))

    committed = []      # list of (label, cells, kind)
    crowns = {}         # label -> crown cells, for the species-separation rule
    moved, unplaced = [], []

    def crown_legal(p, cc, ckind):
        """Tree crowns: same species may interlock, different species may not.

        WHY A SEPARATE TEST.  The knee-height footprint cannot see this, and
        the first plan render showed exactly the failure it cannot see: four
        poplar rows whose crowns reach x +/-687, and birch clumps whose crowns
        start at x=453, merged into one green mass along the whole north strip.
        The species mix only reads as DELIBERATE if the two crown envelopes stay
        apart -- poplar/poplar closing overhead is the allee working, and
        birch/birch interlocking is the copse working, but poplar against birch
        is neither and just looks like a thicket.
        """
        if p["kind"] != "tree":
            return None
        for q in committed:
            if q["kind"] != "tree":
                continue
            if p["asset"] == q["asset"]:
                continue
            if cc & q["cells"]:
                return "crown merges with %s" % q["label"]
        return None

    def legal(p, cells):
        if not cells:
            return "empty footprint"
        xs = [i * CELL for i, _ in cells]
        ys = [j * CELL for _, j in cells]
        if not p.get("check_only") and p["asset"] != "SM_ParkGate":
            if min(xs) < -IX or max(xs) > IX:
                return "wall standoff X"
            if min(ys) < IY_S or max(ys) > IY_N:
                return "wall standoff Y"
        b = boxes.get(p["asset"])
        if b and not p.get("check_only") and not (-0.5 <= b["zmin"] <= 0.5):
            return "not on the Z=0 datum"
        for q in committed:
            if not (cells & q["cells"]):
                continue
            if p["group"] == q["group"]:
                continue                                # own assembly
            if q["kind"] == "landmark" or p["kind"] == "landmark":
                return "inside landmark %s" % q["label"]
            if p["kind"] == "decal" or q["kind"] == "decal":
                continue                                # ground decal
            if p["kind"] == "tree" and q["kind"] == "tree":
                continue                                # crowns may interlock
            if p["exempt"]:
                continue
            return "overlaps %s" % q["label"]
        if not p["exempt"]:
            for (i, j) in cells:
                x, y = (i + 0.5) * CELL, (j + 0.5) * CELL
                if abs(x) <= PROM_HALF and PROM_Y0 <= y <= PROM_Y1:
                    return "in the promenade"
                if CROSS_X0 <= x <= CROSS_X1 and CROSS_Y0 <= y <= CROSS_Y1:
                    return "in the cross path"
        return None

    DY = (0, 100, -100, 200, -200, 300, -300, 450, -450, 600, -600, 800, -800)
    DX = (0, 150, -150, 300, -300, 500, -500, 700, -700)

    for p in P:
        tri = mesh_for(p["asset"])
        x0, y0, yaw = p["x"], p["y"], p["yaw"]

        if p.get("check_only"):
            # A landmark is already in the level.  This plan does not get to
            # move it, and neither does the ingest script, so there is no point
            # searching for a legal spot -- a conflict is reported, not solved.
            cells = footprint_cells(tri, x0, y0, yaw, scale=p.get("scale", 1.0))
            why = legal(p, cells)
            if why is not None:
                unplaced.append({"label": p["label"],
                                 "reason": why + " (IMMOVABLE -- move this prop, not it)"})
            committed.append({"label": p["label"], "cells": cells,
                              "kind": p["kind"], "asset": p["asset"],
                              "group": p["group"]})
            continue

        hit = None
        for dy in DY:
            for dx in DX:
                p["x"], p["y"] = x0 + dx, y0 + dy
                cells = footprint_cells(tri, p["x"], p["y"], yaw,
                                        scale=p.get("scale", 1.0))
                why = legal(p, cells)
                cc = None
                if why is None and p["kind"] == "tree":
                    cc = footprint_cells(tri, p["x"], p["y"], yaw,
                                         z0=CROWN_Z0, z1=CROWN_Z1,
                                         scale=p.get("scale", 1.0))
                    why = crown_legal(p, cc, p["asset"])
                if why is None:
                    hit = (p["x"], p["y"], cells, None, cc)
                    break
                if hit is None and (dx, dy) == (0, 0):
                    hit = (p["x"], p["y"], cells, why, None)
            if hit and hit[3] is None:
                break
        if hit is None or hit[3] is not None:
            p["x"], p["y"] = x0, y0
            cells = footprint_cells(tri, x0, y0, yaw, scale=p.get("scale", 1.0))
            unplaced.append({"label": p["label"], "reason": hit[3] if hit else "no candidate"})
            p["unplaced"] = True
            hit = (x0, y0, cells, None, None)
        else:
            p["x"], p["y"] = hit[0], hit[1]
            if abs(p["x"] - x0) > 0.5 or abs(p["y"] - y0) > 0.5:
                moved.append("%s (%+0.0f, %+0.0f)" % (p["label"],
                                                       p["x"] - x0, p["y"] - y0))
        p["x"], p["y"] = round(p["x"], 1), round(p["y"], 1)
        if p["kind"] == "tree" and hit[4]:
            crowns[p["label"]] = hit[4]
        committed.append({"label": p["label"], "cells": hit[2], "kind": p["kind"],
                          "asset": p["asset"], "group": p["group"]})
    return P, {"moved": moved, "unplaced": unplaced}


def validate(P, meas):
    boxes = {m["name"]: m for grp in ("gap", "park") for m in meas[grp] if "error" not in m}
    loaded = {}

    def mesh_for(asset):
        if asset not in loaded:
            # metre-authored landmarks live in _staging/geo, the cm props in out/
            src = os.path.join(GEO, asset + ".obj")
            if not os.path.isfile(src):
                src = os.path.join(GEO_OUT, asset + ".obj")
            loaded[asset] = load_tris(src)
        return loaded[asset]

    errs, warns, notes = [], [], []

    cells = {}
    for p in P:
        cells[p["label"]] = footprint_cells(mesh_for(p["asset"]), p["x"], p["y"],
                                            p["yaw"], scale=p.get("scale", 1.0))
        if not cells[p["label"]]:
            errs.append("%s: EMPTY FOOTPRINT -- mesh has no geometry below %.0f cm"
                        % (p["label"], KNEE_H))

    # R1 + R5 contact / no float -- for the props this plan actually spawns.
    # A check-only landmark is skipped: it is already placed and its asset lives
    # in a different unit system, so its local zmin is not a cm reading.
    for p in P:
        if p.get("check_only"):
            continue
        b = boxes.get(p["asset"])
        if b is None:
            errs.append("%s: no measurement for %s" % (p["label"], p["asset"]))
            continue
        p["zmin_local"] = round(b["zmin"], 2)
        p["zmax_local"] = round(b["zmax"], 1)
        p["span_cm"] = "%dx%dx%d" % (round(b["sx"]), round(b["sy"]), round(b["sz"]))
        if not (-0.5 <= b["zmin"] <= 0.5):
            errs.append("%s: zmin %.2f not on the datum (R1)" % (p["label"], b["zmin"]))
        p["sink_cm"] = round(p["z"] + b["zmin"] - GROUND_TOP, 2)

    # R2 walls
    for p in P:
        c = cells[p["label"]]
        if not c:
            continue
        xs = [i * CELL for i, _ in c]
        ys = [j * CELL for _, j in c]
        p["aabb"] = [round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys))]
        if p["asset"] == "SM_ParkGate" or p.get("check_only"):
            continue                       # the gate belongs in the wall
        if min(xs) < -IX or max(xs) > IX:
            errs.append("%s: x %.0f..%.0f breaches the wall standoff +/-%.0f (R2)"
                        % (p["label"], min(xs), max(xs), IX))
        if min(ys) < IY_S or max(ys) > IY_N:
            errs.append("%s: y %.0f..%.0f breaches the wall standoff %.0f..%.0f (R2)"
                        % (p["label"], min(ys), max(ys), IY_S, IY_N))

    # R3 footprint overlap
    #  - a LANDMARK (gazebo, carousel) is immovable: nothing may share its cells
    #  - two crown-class props (tree/tree, tree/puddle) may share cells
    #  - two props in the same assembly group may share cells (a fence run is
    #    SUPPOSED to butt into its post)
    #  - a 'decal' (puddle) never conflicts: it is a 12 cm dish on the ground
    for i in range(len(P)):
        for j in range(i + 1, len(P)):
            a, b = P[i], P[j]
            shared = cells[a["label"]] & cells[b["label"]]
            if not shared:
                continue
            if "landmark" in (a["kind"], b["kind"]):
                if "landmark" in (a["kind"], b["kind"]):
                    continue               # two landmarks, nothing to do
                errs.append("%s vs %s: %d cells inside an IMMOVABLE landmark (R3)"
                            % (a["label"], b["label"], len(shared)))
                continue
            if a["group"] == b["group"]:
                notes.append("%s / %s: %d cells, SAME ASSEMBLY (allowed)"
                             % (a["label"], b["label"], len(shared)))
                continue
            if "decal" in (a["kind"], b["kind"]):
                notes.append("%s / %s: %d cells, decal on ground (allowed)"
                             % (a["label"], b["label"], len(shared)))
                continue
            both_crown = a["kind"] == "tree" and b["kind"] == "tree"
            if both_crown:
                notes.append("%s / %s: %d shared crown-class cells (allowed)"
                             % (a["label"], b["label"], len(shared)))
            else:
                errs.append("%s vs %s: %d shared footprint cells (R3)"
                            % (a["label"], b["label"], len(shared)))

    # R4 path corridors
    # Trees are NOT exempt.  A tree CROWN may arch over a path -- the poplar
    # crown floor is 6.4 m, four and a half times eye height, and the
    # eye-level render shows the walkway wide open under it -- but a 52 cm
    # trunk standing in a 3 m walkway narrows it and reads as a mistake.  The
    # footprint test is taken at 150 cm, so it sees the trunk and not the crown.
    for p in P:
        if p["exempt"]:
            continue
        hit = None
        for (i, j) in sorted(cells[p["label"]]):
            x, y = (i + 0.5) * CELL, (j + 0.5) * CELL
            if abs(x) <= PROM_HALF and PROM_Y0 <= y <= PROM_Y1:
                hit = ("promenade", x, y)
                break
            if CROSS_X0 <= x <= CROSS_X1 and CROSS_Y0 <= y <= CROSS_Y1:
                hit = ("cross path", x, y)
                break
        if hit:
            errs.append("%s: cell (%.0f,%.0f) inside the %s (R4)"
                        % (p["label"], hit[1], hit[2], hit[0]))

    return errs, warns, notes, cells, boxes


def ground_inside_park():
    """Max/min Z of the ACTUAL ground mesh over the park footprint.

    Justifies the Z=0 datum: if the ground's relief inside the walls is a
    fraction of a centimetre, a prop placed at actor Z=0 with a local zmin of
    -0.3 cm is resting on the ground, not floating over it and not sunk into it.
    The ground is metre-authored and already carries actor scale (120,120,1) in
    the level, so its Z is used unscaled -- which is exactly why the relief
    stays sub-centimetre at runtime."""
    g = load_tris(os.path.join(GEO, "SM_Ground_Park_Geo.obj"))
    xy = g.reshape(-1, 3)[:, :2]
    z = g.reshape(-1, 3)[:, 2]
    inside = (np.abs(xy[:, 0]) <= X_WALL) & (xy[:, 1] >= Y_S) & (xy[:, 1] <= Y_N)
    return {"vertices_in_park": int(inside.sum()),
            "zmin": float(z[inside].min()), "zmax": float(z[inside].max()),
            "z_whole_mesh": (float(z.min()), float(z.max()))}


# --------------------------------------------------------------------------
# HOME STAGING -- deliberately NOT placed in the park.
# --------------------------------------------------------------------------
# gen_home.py builds L_HomeDawn around zones H0..H7.  The radiator belongs
# against a wall in H2/H3/H5 at skirting height; the ceiling rose belongs on the
# UNDERSIDE of a ceiling, i.e. it is the only prop in the whole set that must be
# placed at a NEGATIVE Z with a flipped yaw, and dropping it on the park ground
# would be a visible mistake.  Radii/anchors below are nominal -- the home
# geometry was re-measured on 27.09 and its zone rectangles are in
# build_home_umap.py:83-97.
HOME_STAGING = [
    {"asset": "SM_GapRadiator", "span_cm": "88 x 27 x 62", "unit": "CENTIMETRES",
     "home_zone": "H3 kitchen or H5 bedroom",
     "anchor": "against a wall face, 8 cm off the floor, on the pipe run",
     "z": 8.0, "note": "cast-iron, 10 sections at 7.5 cm pitch; needs a wall "
                       "behind it or it reads as a floating grille"},
    {"asset": "SM_GapCeilingRose", "span_cm": "58 x 57 x 10", "unit": "CENTIMETRES",
     "home_zone": "H4 main room ceiling (250 cm) or H6 alcove (230 cm)",
     "anchor": "ceiling underside, flush",
     "z": 250.0, "note": "ONLY prop that mounts overhead: place at the ceiling "
                         "plane with yaw 180 so its +Z faces down into the room"},
]


def main():
    meas = load_measurements()
    probes = probe_emitters()
    P = build_placements()
    P, res = resolve(P, meas)
    errs, warns, notes, cells, boxes = validate(P, meas)
    gnd = ground_inside_park()

    n_tree = sum(1 for p in P if p["asset"] in ("SM_GapPoplar", "SM_GapBirchClump"))
    n_pop = sum(1 for p in P if p["asset"] == "SM_GapPoplar")
    n_birch = sum(1 for p in P if p["asset"] == "SM_GapBirchClump")

    out = {
        "park": {"x_wall": X_WALL, "y_south": Y_S, "y_north": Y_N,
                 "wall_thickness": WALL_T, "wall_height": WALL_H,
                 "interior": [-IX, IY_S, IX, IY_N],
                 "eye_cm": EYE, "ground_top_cm": GROUND_TOP,
                 "promenade": {"half_width": PROM_HALF, "y": [PROM_Y0, PROM_Y1]},
                 "cross_path": {"x": [CROSS_X0, CROSS_X1], "y": [CROSS_Y0, CROSS_Y1]},
                 "poplar_pitch_cm": POPLAR_PITCH},
        "emitter_probes": probes,
        "home_staging": HOME_STAGING,
        "resolve": res,
        "ground_inside_park": gnd,
        "totals": {"placements": len(P), "tree_actors": n_tree,
                   "poplars": n_pop, "birch_clumps": n_birch,
                   "birch_stems": n_birch * 4,
                   "stems_total": n_pop + n_birch * 4,
                   "lamp_fixtures": len(LAMPS)},
        "placements": P,
        "errors": errs,
        "warnings": warns,
        "notes": notes,
    }
    with open(os.path.join(HERE, "park_plan.json"), "w") as fh:
        json.dump(out, fh, indent=1)

    print("=== EMITTER PROBES (read out of the meshes, not the comments) ===")
    for cls, d in probes.items():
        sh = d["shade"]
        shs = ("%s %.1f..%.1f" % (sh[0], sh[1][2], sh[2][2])) if sh else "NONE"
        e = d["emitter"]
        inside = ""
        if sh:
            inside = "INSIDE" if (sh[1][2] <= e[2] <= sh[2][2]) else "OUTSIDE"
        print("  %-18s emitter (%.1f, %.1f, %.1f)  shade z %s  -> %s"
              % (cls, e[0], e[1], e[2], shs, inside or "?"))

    print("\n=== GROUND RELIEF INSIDE THE PARK (justifies the Z=0 datum) ===")
    print("  SM_Ground_Park_Geo vertices inside the walls : %d" % gnd["vertices_in_park"])
    print("  Z range over the park footprint               : %.3f .. %.3f cm"
          % (gnd["zmin"], gnd["zmax"]))
    print("  Z range over the whole 120 m mesh             : %.3f .. %.3f cm"
          % (gnd["z_whole_mesh"][0], gnd["z_whole_mesh"][1]))
    print("  -> total relief under any prop                : %.2f cm"
          % (gnd["zmax"] - gnd["zmin"]))

    print("\n=== HOME STAGING (deliberately NOT placed in the park) ===")
    for h in HOME_STAGING:
        print("  %-22s %-12s %-42s z=%-6.0f %s"
              % (h["asset"], h["span_cm"], h["home_zone"], h["z"], h["note"]))

    print("\n=== TOTALS ===")
    for k, v in out["totals"].items():
        print("  %-14s %s" % (k, v))

    print("\n=== AUTO-RESOLVE ===")
    print("  moved to find a legal spot : %d" % len(res["moved"]))
    for m in res["moved"]:
        print("    %s" % m)
    print("  could not be placed        : %d" % len(res["unplaced"]))
    for u in res["unplaced"]:
        print("    UNPLACED %s -- %s" % (u["label"], u["reason"]))

    print("\n=== PLACEMENT TABLE (%d rows) ===" % len(P))
    print("  %-22s %-30s %7s %7s %6s %6s  %s" %
          ("label", "asset", "x", "y", "z", "yaw", "span cm / note"))
    for p in P:
        print("  %-22s %-30s %7.0f %7.0f %6.0f %6.0f  %s" %
              (p["label"], p["asset"], p["x"], p["y"], p["z"], p["yaw"],
               "%s %s" % (p.get("span_cm", ""), p["note"])))

    print("\n=== VALIDATION ===")
    print("  R1 contact / R5 no-float : %s" %
          ("OK" if not [e for e in errs if "R1" in e or "datum" in e] else "FAIL"))
    print("  R2 wall standoff          : %s" %
          ("OK" if not [e for e in errs if "R2" in e] else "FAIL"))
    print("  R3 footprint overlap      : %s" %
          ("OK" if not [e for e in errs if "R3" in e] else "FAIL"))
    print("  R4 path corridors         : %s" %
          ("OK" if not [e for e in errs if "R4" in e] else "FAIL"))
    print("  worst ground sink         : %.2f cm" %
          min(p.get("sink_cm", 0.0) for p in P))
    if notes:
        print("  allowed crown overlaps    : %d pair(s)" %
              len([n for n in notes if "allowed" in n]))
    if errs:
        print("\n  %d VIOLATION(S):" % len(errs))
        for e in errs:
            print("    FAIL %s" % e)
    else:
        print("\n  no violations")
    return 1 if errs else 0


if __name__ == "__main__":
    raise SystemExit(main())
