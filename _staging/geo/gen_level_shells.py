"""The three missing ground/shell meshes for the 2026-09-29 EYES GATE failures.

Source of truth: E:\\GNight\\Research\\tower_home_shell_plan_2026-09-29.md
  sec. 5.1  SM_Tower_ShaftShell, SM_Tower_Ground
  sec. 5.2  SM_Home_Ground
Every number below carries the plan line it comes from, e.g. [plan:313-317].

This lane is GEOMETRY ONLY.  The material checkerboard is a separate lane
(plan sec. 4.2) and is deliberately not touched here.

WHAT IS BEING FIXED (plan sec. 2.1, 3.1, 4.1)
  1. L_TowerNight -- the shaft z 270..1712 is open to the sky.  Measured at the
     failing camera: 17 of 24 horizontal rays escape, 71% of the frame.  The
     pump hall is ALREADY closed on all eight bearings at player height
     [plan:100], so it is NOT re-enclosed here.  The tower top and the catwalk
     are good and are NOT touched [plan:348-350].
  2. L_TowerNight -- there is no ground; tower_02 shows the world grid at the
     horizon.
  3. L_HomeDawn -- the house FLOATS.  81.9% of the 3200x2800 nav volume spans
     empty space [plan:178].  The Home interior is already enclosed
     [plan:382-383], so NO wall is added there -- only ground.

DIAGNOSIS NOT REDONE (plan sec. 4.1)
  SM_TowerShaft is a BY-DESIGN LATTICE, not a broken import: 768 tris at 9.3%
  signed-volume fill, its usemtl group resolved, and its 1000x1000x1330 bounds
  are the frame's OUTER EXTENT.  Bounds cannot tell a frame from a box -- the
  same class of trap as the park scale defect.  So re-importing changes
  nothing and the fix is to AUTHOR an enclosing shell, which is what this file
  does.

UNITS / AXES
  Authored in CENTIMETRES, Z-UP, actor scale 1.0 (1 UE unit = 1 cm,
  AGENTS.md 2.2).  Nothing here is normalised to metres.  The UE OBJ importer
  maps OBJ (x,y,z) -> UE (x,-y,z), so Y is mirrored at import; every mesh here
  is symmetric in Y, so the mirror is a no-op on the silhouette and the level
  builder needs no compensating actor rotation.

IMPORT CONTRACT (gen_tower.py:15-24, gen_home.py:12-15 -- both proven in project)
  * exactly ONE usemtl group per file (the OBJ importer mishandles multi-group)
  * vt always emitted, planar projected at cm/100 so 1 texture tile = 1 m
  * no vertex is shared between two faces (flat, per-face quads)
  * no two emitted vertices may land on an EXACT vertex position: every vertex
    gets a unique sub-millimetre epsilon, because UE welds by position and a
    coincident vertex becomes a degenerate triangle -- the proven "black shard"
    failure.  Here the epsilon is X/Y only (Z stays exact, so every horizontal
    plane lands exactly on its spec'd z) and is a RIGID per-vertex offset, not
    a centroid shrink: the emitted faces are quads, so no diagonal corner is
    ever duplicated and no shrink is needed to defeat a weld.
  * "s 1" so the FBX reader builds the smoothing layer (gen_tower.py:489-496)
  * usemtl group names keep the GN_ prefix used by the existing tower/home
    generators, so the import-time stand-in material can never shadow the real
    asset of the same basename (M_Tower_Metal, M_Concrete002_Ground, ...).

USEMTL -> TARGET MATERIAL (the placing lane overrides the slot)
  SM_Tower_ShaftShell  GN_Tower_Metal        -> /Game/Art/LevelMats/M_Tower_Metal
  SM_Tower_Ground      GN_Ground_Concrete002 -> /Game/Art/AC_Concrete002/M_Concrete002_Ground
  SM_Home_Ground       GN_Ground_Courtyard   -> /Game/Art/LevelMats/M_Home_Courtyard
  (plan:320, 340, 365.  All three targets verified present on disk.)

DELIBERATE ADDITIONS TO THE PLAN'S LITERAL SPEC -- read before judging
  A1. The plan's "20 cm walls" (plan:315) leaves the shell OPEN at the top.  A
      cap is added at z 1692..1712, i.e. the 20 cm of material between the top
      of the walls and the tank underside.  MEASURED, not assumed: the space
      above the Z4 deck (z 1600..1712) is open outside the plinth's 300 cm
      radius (gen_tower.py:PLINTH_R) and outside SM_TowerRoofDeck's 440 cm, so
      without a lid 9 of 11 straight-up rays from z=1650 and 5 of 11 at 45 deg
      from z=900 reach sky THROUGH the shell; with the cap every probe row is
      0. The cap's top face is 1040x1040 at z=1712, flush with the walls' top
      edges, so the OUTER SIZE AND THE 270->1712 SPAN ARE UNCHANGED and no spec
      number moves.  The interior clear height therefore becomes 270 -> 1692
      (1422 cm, still far above the 164 cm player capsule) rather than 1442, and
      the four inner walls stop at 1692 with it, because above that the cap is
      solid across the full width and a wall segment there would be geometry
      lying inside the solid.
  A2. That cap carries ONE 100x200 hole at x -50..50, y -300..-100.  The plan
      says "No openings" (plan:323) on the reasoning that the ladder sits
      inside the 1000x1000 clear volume -- true of actors _11.._14 (z
      0..1620) but NOT of _15/_16, which span z 1600..1960 and pass straight
      through z=1712 [plan:61-62].  A solid cap would sever the only vertical
      route to the tank.  The hole footprint is the plinth's OWN service recess
      (gen_tower.py:721, x -50..50 / y -300..-100, "so the Z4->Z5 ladder is not
      swallowed"), so it is not a new opening, it is the one the existing
      geometry already documents.  It is NOT a sky path: the plinth fills
      everything around it and the tank above is closed by SM_TowerRoofDeck.
      PRE-EXISTING CONFLICT, NOT FIXED HERE: the ladder actors _15/_16 sit at
      OBJ y -42..28, which lines up with NEITHER the plinth recess
      (y -300..-100) NOR the roof-deck hatch (y -350..-250).  The upper
      circulation is already inconsistent in the built level and the plan
      forbids moving _11.._20 (plan:350), so this lane cuts the passage the
      geometry documents and leaves the ladder where it is.  Flagged for the
      editor lane.
  A3. The shell's BOTTOM is deliberately left OPEN at z=270.  A floor there
      would cap the 500x500 roof opening of SM_TowerPumpHall
      (gen_tower.py:577-582) and sever the caged ladder that rises z 0 -> 420
      through it (gen_tower.py:build_ladder, ladder_11 at z 0..420).  Nothing
      escapes downward because the pump hall is already laterally closed on all
      eight bearings [plan:100-104], so the open mouth is not a leak.
  A4. SM_Home_Ground is given M_Home_Courtyard rather than
      M_Concrete002_Ground.  The plan offers both and calls it an art choice
      (plan:365); the courtyard surface at z=-2 is what the new ground meets at
      the property edge, so continuity is the better default for the EYES
      GATE.  One-line change: HOME_GROUND_MAT / HOME_GROUND_TARGET below.

WHAT THIS LANE DELIBERATELY DOES NOT DO
  * no editor, no UBT, no git, no Config, no Content write, no import.  The OBJs
    go to _staging/geo/out/ only.  NOT YET IMPORTED, NOT YET SEEN IN A RENDER.
  * no change to any material asset, to the nav bake, or to any existing mesh.
"""
import hashlib
import json
import math
import os
import sys
import time
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(HERE, "out")
REPORT = os.path.join(HERE, "gen_level_shells_report.json")

SPEC_DOC = "Research/tower_home_shell_plan_2026-09-29.md"

# ---------------------------------------------------------------------------
# IMPORT-CONTRACT CONSTANTS
# ---------------------------------------------------------------------------
UV_TILE_CM = 100.0          # 1 texture tile per 100 cm (gen_tower.py:143-144,
UV_OFFSET = 1000.0          # gen_home.py:241)
EPS_BASE = 0.0100           # cm. Must stay ~20x the float32 ulp at x=4000
EPS_STEP = 0.0040           # (0.00049 cm), or the epsilon dies inside the FBX
EPS_LANES = 12              # 12 x 12 = 144 distinct (dx,dy) per file
EPS_MAX_K = 4000

# ---------------------------------------------------------------------------
# SPEC CONSTANTS (cm).  [plan:N-M] = line range in SPEC_DOC
# ---------------------------------------------------------------------------
SHELL_OUT = 520.0           # [plan:316] outer 1040 x 1040
SHELL_IN = 500.0            # [plan:314] interior clear 1000 x 1000
SHELL_WALL = 20.0           # [plan:315] wall thickness
SHELL_Z0_W, SHELL_Z1_W = 270.0, 1712.0   # [plan:317] pump-hall roof -> tank
SHELL_ACTOR = (0.0, 0.0, 991.0)          # [plan:318] centre of 270..1712
SHELL_CAP = 20.0            # A1, the added top cap, same depth as a wall
SHELL_HOLE = (-50.0, -300.0, 50.0, -100.0)   # A2, the plinth's service recess

GROUND_HALF = 4000.0        # [plan:335, 360] 8000 x 8000
TWR_GROUND_T = 22.0         # [plan:336] thickness
TWR_GROUND_TOP = -22.0      # [plan:337] top face
TWR_GROUND_ACTOR = (0.0, 0.0, -33.0)     # [plan:339]
TWR_GROUND_MAT = "GN_Ground_Concrete002"
TWR_GROUND_TARGET = "/Game/Art/AC_Concrete002/M_Concrete002_Ground"

HOME_GROUND_T = 20.0        # [plan:362] thickness
HOME_GROUND_TOP = -4.0      # [plan:363] top face
HOME_GROUND_ACTOR = (400.0, 0.0, -14.0)  # [plan:364] the nav volume's centre
HOME_GROUND_MAT = "GN_Ground_Courtyard"                                  # A4
HOME_GROUND_TARGET = "/Game/Art/LevelMats/M_Home_Courtyard"

SHELL_MAT = "GN_Tower_Metal"
SHELL_TARGET = "/Game/Art/LevelMats/M_Tower_Metal"

TMAX_RAY = 20000.0          # plan:28 -- a ray that reaches 20 m is sky


# ==========================================================================
# MESH
# ==========================================================================
class Mesh:
    """Per-face quads, no shared vertex, always vt, one usemtl group.

    The contract is identical to gen_home.py's Mesh and gen_tower.py's Mesh; the
    only difference is the epsilon lattice, which here is X/Y-only so that every
    horizontal plane lands exactly on its spec'd z.
    """

    def __init__(self, name, mat):
        self.name = name
        self.mat = mat
        self.v = []            # emitted coordinates (already offset)
        self.base = []         # authored coordinates, pre-epsilon
        self.vt = []
        self.f = []            # (i0, i1, i2, i3) into self.v
        self.want = []         # the direction each face must be visible FROM
        self.label = []        # a face label, for the report
        self._seen = set()
        self._k = 0

    def _fresh(self, p):
        """A NEW vertex at p, nudged to a coordinate used nowhere else in the
        file.

        The lattice is a fixed 12x12 grid at +0.010..+0.054 cm on X and Y, Z left
        EXACT.  It is indexed by a global counter, so uniqueness is STRUCTURAL:
        two vertices can never be handed the same offset, with no search and no
        way to exhaust the lattice.  Z is left exact on purpose -- a horizontal
        plane must sit on its spec'd z to the millimetre, and the plan's two
        ground heights (-22 and -4) are chosen to clear existing surfaces by
        2 and 4 cm, so an epsilon on Z would eat a measurable part of that
        clearance.
        """
        x, y, z = float(p[0]), float(p[1]), float(p[2])
        q = (round(x, 6), round(y, 6), round(z, 6))
        if q in self._seen:
            while True:
                self._k += 1
                if self._k > EPS_MAX_K:
                    raise SystemExit("%s: epsilon lattice exhausted at %s"
                                     % (self.name, q))
                dx = EPS_BASE + (self._k % EPS_LANES) * EPS_STEP
                dy = EPS_BASE + ((self._k // EPS_LANES) % EPS_LANES) * EPS_STEP
                q = (round(x + dx, 6), round(y + dy, 6), round(z, 6))
                if q not in self._seen:
                    break
        self._seen.add(q)
        return q

    def face(self, pts, want, label):
        """One quad, four FRESH vertices, wound CCW about `want`.

        `want` is the direction the face has to be visible FROM.  It is stored
        and re-checked numerically in verify().  A winding mistake is a face
        that renders inside-out, which for the shaft is precisely the failure
        the whole fix depends on not happening.
        """
        p = [tuple(float(c) for c in q) for q in pts]
        if len(p) != 4:
            raise SystemExit("%s/%s: a face is a quad in this file"
                             % (self.name, label))
        n = _normal(p)
        if float(np.dot(n, want)) <= 0.0:
            raise SystemExit("%s/%s: winding is backwards at BUILD time -- "
                             "normal %s, wanted %s"
                             % (self.name, label, np.round(n, 4).tolist(),
                                list(want)))
        idx = []
        for q in p:
            self.base.append(q)
            idx.append(len(self.v))
            self.v.append(self._fresh(q))
        for t in planar_uv(p):
            self.vt.append(t)
        self.f.append(tuple(idx))
        self.want.append(tuple(float(c) for c in want))
        self.label.append(label)

    def obj_text(self):
        return ("\n".join([
            "# %s -- missing level geometry, %s sec. 5" % (self.name, SPEC_DOC),
            "# CENTIMETRES, Z-up, actor scale 1.0 (1 UE unit = 1 cm)",
            "# ONE usemtl group | per-face quads, no shared vertex | vt always present",
            "# UV: planar, 1 texture tile = 100 cm",
            "# every vertex uniquely epsilon-offset in X/Y (>= 0.10 mm, Z exact)",
            "#   so UE's positional weld cannot build a degenerate triangle",
            "# OBJ (x,y,z) -> UE (x,-y,z): the importer mirrors Y",
            "# 's 1' so the FBX reader builds the smoothing layer",
            "o " + self.name,
        ]) + "\n"
            + "".join("v %.6f %.6f %.6f\n" % q for q in self.v)
            + "".join("vt %.5f %.5f\n" % t for t in self.vt)
            + "usemtl " + self.mat + "\n"
            + "s 1\n"
            + "".join("f %s\n" % " ".join("%d/%d" % (i + 1, i + 1) for i in q)
                      for q in self.f))


def _normal(pts):
    a, b, c = (np.asarray(pts[i], float) for i in range(3))
    n = np.cross(b - a, c - a)
    ln = float(np.linalg.norm(n))
    if ln < 1e-9:
        raise SystemExit("degenerate face at BUILD time: %s" % (pts,))
    return n / ln


def planar_uv(pts):
    """Planar projection at real scale, 1 texture tile per 100 cm.

    Dominant-axis drop, exactly as gen_home.py:240-246 and gen_tower.py:144-145,
    so the new meshes tile with the existing tower and home meshes instead of
    inventing a second convention.
    """
    p = np.asarray(pts[:3], float)
    n = np.cross(p[1] - p[0], p[2] - p[0])
    k = int(np.argmax(np.abs(n)))
    a, b = [i for i in range(3) if i != k]
    return [(round(float(q[a]) / UV_TILE_CM + UV_OFFSET, 5),
             round(float(q[b]) / UV_TILE_CM + UV_OFFSET, 5)) for q in pts]


def vface(axis, sgn, c, a0, a1, z0, z1):
    """A vertical face, wound so its normal is sgn along `axis`.

    axis 0 -> constant X, normal (sgn,0,0), `a` is Y.
    axis 1 -> constant Y, normal (0,sgn,0), `a` is X.
    The two axes differ in sign because for a constant-X face the ring
    (a increasing, then z increasing) is +X, while for a constant-Y face the
    same traversal is -Y:  (0,dy,0) x (0,dy,h) = (dy*h,0,0) but
    (dx,0,0) x (dx,0,h) = (0,-dx*h,0).  Getting that backwards is exactly how
    a wall ends up inside-out, so the rule is written out once, here.
    """
    a, b = (a0, a1) if ((sgn > 0.0) == (axis == 0)) else (a1, a0)
    def P(u, z):
        return (c, u, z) if axis == 0 else (u, c, z)
    return [P(a, z0), P(b, z0), P(b, z1), P(a, z1)]


def hrect(x0, y0, x1, y1, z, up):
    """A horizontal rectangle, wound so its normal is +Z (up) or -Z.

    An inverted rectangle is rejected rather than quietly normalised.  gen_tower
    .py:205-208 records the same guard for the same reason -- "a sign error here
    once dropped the -X service-slot wall without any error at all" -- and this
    file hit exactly that: a rim rectangle built with y0 > y1 silently became a
    1020 cm band instead of a 20 cm one, and the only symptom was a signed volume
    175% off.  A silent 50x area error is the failure mode worth hard-failing."""
    if x1 <= x0 or y1 <= y0:
        raise SystemExit("inverted hrect lo=(%s,%s) hi=(%s,%s) at z=%s"
                         % (x0, y0, x1, y1, z))
    r = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    return r if up else r[::-1]


def holed_plate(x0, y0, x1, y1, z, hole, up):
    """A horizontal plate with ONE rectangular hole, as an exact 4-region
    decomposition.

    (x0,y0,x1,y1) is the plate; `hole` is (hx0,hy0,hx1,hy1).  Every region's
    edges land exactly on the plate and hole boundaries, so the plate is covered
    once with no overlap and no gap -- which is what makes the cap's coverage
    sum checkable rather than asserted.
    """
    hx0, hy0, hx1, hy1 = hole
    if not (x0 <= hx0 and hx1 <= x1 and y0 <= hy0 and hy1 <= y1):
        raise SystemExit("hole %s does not sit inside the plate %s"
                         % (hole, (x0, y0, x1, y1)))
    out = []
    for (a, b, c, d) in ((x0, y0, x1, hy0),        # south band, full width
                         (x0, hy1, x1, y1),        # north band, full width
                         (x0, hy0, hx0, hy1),      # west band, in the hole's rows
                         (hx1, hy0, x1, hy1)):     # east band
        if (c - a) < 1e-9 or (d - b) < 1e-9:
            continue
        out.append(hrect(a, b, c, d, z, up))
    return out


# ==========================================================================
# BUILDERS
# ==========================================================================
def build_shaft_shell():
    """SM_Tower_ShaftShell -- enclose the shaft, world z 270..1712 [plan:310-326].

    MESH-LOCAL and origin-centred, so the actor transform is a pure translation:
        x, y  -520 .. 520      outer 1040 x 1040
        z     -721 .. 721      height 1442;  +991 -> world 270 .. 1712
    """
    m = Mesh("SM_Tower_ShaftShell", SHELL_MAT)
    o, i = SHELL_OUT, SHELL_IN
    hz = (SHELL_Z1_W - SHELL_Z0_W) / 2.0                  # 721
    z0, z1 = -hz, hz
    zcap0 = z1 - SHELL_CAP                                # 701  (cavity ceiling)
    hx0, hy0, hx1, hy1 = SHELL_HOLE

    if abs((o - i) - SHELL_WALL) > 1e-9:
        raise SystemExit("wall thickness is not %s cm" % SHELL_WALL)
    if abs(z0 - (SHELL_Z0_W - SHELL_ACTOR[2])) > 1e-9 or \
       abs(z1 - (SHELL_Z1_W - SHELL_ACTOR[2])) > 1e-9:
        raise SystemExit("local z does not land the shell on 270 and 1712")

    # -- 4 outer walls, visible from OUTSIDE, normal away from the axis -----
    for sgn, lab in ((1.0, "+X"), (-1.0, "-X")):
        m.face(vface(0, sgn, sgn * o, -o, o, z0, z1), (sgn, 0.0, 0.0),
               "outer_" + lab)
    for sgn, lab in ((1.0, "+Y"), (-1.0, "-Y")):
        m.face(vface(1, sgn, sgn * o, -o, o, z0, z1), (0.0, sgn, 0.0),
               "outer_" + lab)

    # -- 4 inner walls, visible from INSIDE (the hard requirement) ----------
    # An inner face at x=+500 looks back at a viewer standing in the shaft, so
    # its normal is -X; at x=-500 it is +X.  Same for y.
    #
    # THEY STOP AT THE CAP UNDERSIDE, z=1692, NOT AT 1712.  Above that the cap
    # is solid across the whole 1040, so a wall segment in 1692..1712 would be a
    # surface lying inside the solid: it breaks the divergence sum, and it is
    # the kind of interior geometry nothing can see anyway (gen_tower.py:1227
    # calls the same case "4 bars and 16 quads of solid geometry that no camera
    # can ever see").  Stopping them here is also what makes the cavity ceiling's
    # outer boundary and the walls' top edges share EXACT coordinates, removing
    # a whole class of T-junction.
    for sgn, lab in ((1.0, "+X"), (-1.0, "-X")):
        m.face(vface(0, -sgn, sgn * i, -i, i, z0, zcap0), (-sgn, 0.0, 0.0),
               "inner_" + lab)
    for sgn, lab in ((1.0, "+Y"), (-1.0, "-Y")):
        m.face(vface(1, -sgn, sgn * i, -i, i, z0, zcap0), (0.0, -sgn, 0.0),
               "inner_" + lab)

    # -- A1: the top cap, z 1692..1712, outer 1040x1040, seen from ABOVE ----
    for r in holed_plate(-o, -o, o, o, z1, SHELL_HOLE, up=True):
        m.face(r, (0.0, 0.0, 1.0), "cap_top")

    # -- the cavity ceiling at z=1692, seen from BELOW (a viewer in the shaft)
    for r in holed_plate(-i, -i, i, i, zcap0, SHELL_HOLE, up=False):
        m.face(r, (0.0, 0.0, -1.0), "cap_underside")

    # -- A2: the 4 walls of the ladder passage, seen from INSIDE the hole ----
    m.face(vface(0, -1.0, hx1, hy0, hy1, zcap0, z1), (-1.0, 0.0, 0.0), "hole_+X")
    m.face(vface(0, 1.0, hx0, hy0, hy1, zcap0, z1), (1.0, 0.0, 0.0), "hole_-X")
    m.face(vface(1, -1.0, hy1, hx0, hx1, zcap0, z1), (0.0, -1.0, 0.0), "hole_+Y")
    m.face(vface(1, 1.0, hy0, hx0, hx1, zcap0, z1), (0.0, 1.0, 0.0), "hole_-Y")
    return m


def build_ground(name, mat, thickness, top_w, actor):
    """A solid ground slab, origin-centred, top face at `top_w` in WORLD z.

    `thickness` is the plan's slab depth and `top_w` its top face.  Local z is
    -thickness/2 .. +thickness/2, so the actor places the mesh by pure
    translation and never by scale.  The top face is ONE up-facing quad: a
    single-sided-up walkable plane, which is the requirement, and a single quad
    so the walkable surface has no internal seam to catch on.
    """
    h = thickness / 2.0
    m = Mesh(name, mat)
    o = GROUND_HALF
    z0, z1 = -h, h
    if abs((z1 + actor[2]) - top_w) > 1e-9:
        raise SystemExit("%s: local half-thickness %s does not put the top face "
                         "at world z %s" % (name, h, top_w))
    for sgn, lab in ((1.0, "+X"), (-1.0, "-X")):
        m.face(vface(0, sgn, sgn * o, -o, o, z0, z1), (sgn, 0.0, 0.0), "side_" + lab)
    for sgn, lab in ((1.0, "+Y"), (-1.0, "-Y")):
        m.face(vface(1, sgn, sgn * o, -o, o, z0, z1), (0.0, sgn, 0.0), "side_" + lab)
    m.face(hrect(-o, -o, o, o, z1, up=True), (0.0, 0.0, 1.0), "top")
    m.face(hrect(-o, -o, o, o, z0, up=False), (0.0, 0.0, -1.0), "bottom")
    return m


# ==========================================================================
# VERIFY
# ==========================================================================
def mfaces(mesh, extra_rings=()):
    """Every ring, as authored.  `extra_rings` are virtual faces added only to
    close an open surface for the edge and volume numbers."""
    out = [[mesh.base[i] for i in q] for q in mesh.f]
    out.extend([list(r) for r in extra_rings])
    return out


def edge_report(rings):
    """Undirected edge multiset on the AUTHORED coordinates.

    The emitted coordinates are epsilon-separated by the import contract, so
    exact edge sharing can only be measured before the offset.  This says
    whether the authored SURFACE is a 2-manifold: an edge used more than twice
    is non-manifold, an edge used once is on the boundary.

    It cannot, on its own, prove two rings coincide where one is subdivided
    (a T-junction), so it is reported and asserted only for what it can prove:
    zero non-manifold edges, and a closed surface where the shape really is
    closed.  Watertightness for the shell is proved by the signed volume and by
    the ray test instead, both of which are stated as the evidence.
    """
    idx, pts = {}, []

    def vid(p):
        key = tuple(round(float(c), 6) for c in p)
        if key not in idx:
            idx[key] = len(pts)
            pts.append(key)
        return idx[key]

    cnt = Counter()
    nfaces = 0
    for q in rings:
        a, b, c, d = (vid(p) for p in q)
        nfaces += 1
        for (u, v) in ((a, b), (b, c), (c, d), (d, a)):
            cnt[(min(u, v), max(u, v))] += 1
    return {"verts": len(pts), "edges": len(cnt), "faces": nfaces,
            "euler_chi": len(pts) - len(cnt) + nfaces,
            "boundary_edges": sum(1 for n in cnt.values() if n == 1),
            "nonmanifold_edges": sum(1 for n in cnt.values() if n > 2)}


def signed_volume(rings):
    """Divergence-theorem volume, each quad fanned from its first corner.
    Positive => outward normals."""
    tot = 0.0
    for q in rings:
        a = np.asarray(q[0], float)
        for k in (1, 2):
            tot += float(a @ np.cross(np.asarray(q[k], float),
                                       np.asarray(q[k + 1], float)))
    return tot / 6.0


def verify(mesh, actor, spec_local, spec_world, target_material, path=None,
           extra_rings=(), analytic_volume=None, volume_note="",
           expect_closed=False, edge_note=""):
    """Every check this file is willing to make.  The OBJ statements are read
    off the FILE when one exists, not off the generator's intent, so the dry run
    and the real run are the same instrument."""
    text = None
    if path and os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            text = fh.read()

    V = np.asarray(mesh.v, float)
    B = np.asarray(mesh.base, float)
    rec = {"name": mesh.name, "material_group": mesh.mat,
           "target_material": target_material,
           "obj": os.path.basename(path) if path else None}
    if not len(V):
        raise SystemExit("%s: zero vertices" % mesh.name)
    if not np.isfinite(V).all():
        raise SystemExit("%s: non-finite coordinate" % mesh.name)

    rec["vertices"] = int(len(V))
    rec["quads"] = int(len(mesh.f))
    rec["triangles_after_import"] = int(2 * len(mesh.f))
    rec["uvs"] = int(len(mesh.vt))

    # -- bounds, and the deviation from the plan ---------------------------
    # The AUTHORED bounds are what the plan specifies and they must be exact.
    # The EMITTED bounds carry the weld-defeating epsilon on X/Y, so they are
    # reported separately, and Z -- the axis every spec'd plane lives on -- is
    # asserted to be untouched, which is what makes "the top face is at exactly
    # z=-22" a statement about the file on disk and not just about the intent.
    lo, hi = V.min(axis=0), V.max(axis=0)
    blo, bhi = B.min(axis=0), B.max(axis=0)
    A = np.asarray(actor, float)
    rec["actor_location"] = list(actor)
    rec["actor_rotation"] = [0.0, 0.0, 0.0]
    rec["actor_scale"] = [1.0, 1.0, 1.0]
    for tag, l, h in (("bounds_local", blo, bhi),
                      ("bounds_local_emitted", lo, hi),
                      ("bounds_world", blo + A, bhi + A),
                      ("bounds_world_emitted", lo + A, hi + A)):
        rec[tag] = {"min": [round(float(x), 4) for x in l],
                    "max": [round(float(x), 4) for x in h],
                    "size": [round(float(x), 4) for x in (h - l)]}
    rec["spec_local"] = spec_local
    rec["spec_world"] = spec_world
    for tag, got, want in (("local", (blo, bhi), spec_local),
                           ("world", (blo + A, bhi + A), spec_world)):
        dev = 0.0
        for k in range(3):
            for g, w in ((got[0][k], want["min"][k]), (got[1][k], want["max"][k])):
                dev = max(dev, abs(float(g) - float(w)))
        rec["max_%s_bounds_deviation_cm" % tag] = round(dev, 9)
        if dev > 1e-6:
            raise SystemExit("%s: AUTHORED %s bounds miss the spec by %.6f cm"
                             % (mesh.name, tag, dev))
    # the epsilon must be X/Y only, or a spec'd horizontal plane moves
    env = np.max(np.abs(V - B), axis=0)
    rec["epsilon_envelope_cm"] = [round(float(x), 6) for x in env]
    if env[2] != 0.0:
        raise SystemExit("%s: the epsilon moved Z by %.6f cm -- every horizontal "
                         "plane must stay on its spec'd z"
                         % (mesh.name, env[2]))

    # -- duplicate coordinates: the weld trap --------------------------------
    uniq = {tuple(k) for k in np.round(V, 6)}
    rec["duplicate_vertex_positions"] = int(len(V) - len(uniq))
    if rec["duplicate_vertex_positions"]:
        raise SystemExit("%s: %d vertices share an exact position -- UE would "
                         "weld them" % (mesh.name,
                                        rec["duplicate_vertex_positions"]))
    rec["max_epsilon_offset_cm"] = round(float(np.max(np.abs(V - B))), 6)

    # -- winding: every face against its declared direction ------------------
    groups, areas = {}, []
    for k, q in enumerate(mesh.f):
        p = [np.asarray(mesh.base[i], float) for i in q]
        n = _normal([list(x) for x in p])
        # exact area of the quad as the two triangles the importer will build,
        # NOT 0.5*|cross(p1-p0, p3-p0)|: that form is the half-area of a
        # parallelogram and reports half for every rectangle.
        areas.append(0.5 * (float(np.linalg.norm(np.cross(p[1] - p[0],
                                                            p[2] - p[0])))
                            + float(np.linalg.norm(np.cross(p[2] - p[0],
                                                             p[3] - p[0])))))
        d = float(np.dot(n, np.asarray(mesh.want[k], float)))
        g = groups.setdefault(mesh.label[k],
                              {"faces": 0, "want": mesh.want[k],
                               "min_dot": 1.0, "area": 0.0})
        g["faces"] += 1
        g["min_dot"] = min(g["min_dot"], d)
        g["area"] += areas[-1]
    for lab, g in groups.items():
        if g["min_dot"] <= 0.0:
            raise SystemExit("%s: face group %s is wound against its declared "
                             "normal (min dot %f)" % (mesh.name, lab, g["min_dot"]))
        g["want"] = [round(float(x), 3) for x in g["want"]]
        g["min_dot"] = round(g["min_dot"], 9)
        g["area_cm2"] = round(g["area"], 2)
        del g["area"]
    rec["winding"] = {"faces_checked": len(mesh.f), "violations": 0,
                      "groups": groups}
    rec["min_face_area_cm2"] = round(float(min(areas)), 4)
    if rec["min_face_area_cm2"] <= 0.0:
        raise SystemExit("%s: a face has zero area" % mesh.name)
    rec["total_area_cm2"] = round(float(sum(areas)), 2)

    # -- edges, on the authored coordinates ----------------------------------
    # The check with teeth is nonmanifold_edges: an edge used MORE than twice is
    # a genuine topology fault.  boundary_edges is reported, and asserted to be
    # zero only where the surface really is a single closed shell (the two
    # ground slabs, six quads each).  It cannot be asserted on the tower shell,
    # because the cap's rectilinear ring boundary subdivides the walls' long
    # edges -- a T-junction, which is an artefact of authoring independent quad
    # patches and is not a hole.  The shell's watertightness is proved instead
    # by the signed volume against the analytic value and by the ray test, both
    # of which are stated as the evidence.
    rec["manifold_authored_open"] = edge_report(mfaces(mesh))
    if extra_rings:
        rec["manifold_authored_closed"] = edge_report(mfaces(mesh, extra_rings))
    ed = rec["manifold_authored_open"]
    rec["edge_note"] = edge_note
    if ed["nonmanifold_edges"]:
        raise SystemExit("%s: %d non-manifold edge(s) in the authored surface"
                         % (mesh.name, ed["nonmanifold_edges"]))
    if expect_closed:
        if ed["boundary_edges"] or ed["euler_chi"] != 2:
            raise SystemExit("%s: a closed surface with %d boundary edge(s) and "
                             "chi %d -- it is not a sphere"
                             % (mesh.name, ed["boundary_edges"], ed["euler_chi"]))

    # -- signed volume: the real watertightness number -----------------------
    if analytic_volume is not None:
        got = signed_volume(mfaces(mesh, extra_rings))
        rel = abs(got - analytic_volume) / abs(analytic_volume)
        rec["signed_volume_cm3"] = round(got, 1)
        rec["analytic_volume_cm3"] = round(analytic_volume, 1)
        rec["signed_volume_rel_error"] = round(rel, 9)
        rec["signed_volume_note"] = volume_note
        if got <= 0.0:
            raise SystemExit("%s: signed volume is not positive -- some normals "
                             "point inward" % mesh.name)
        if rel > 5e-3:
            raise SystemExit("%s: signed volume %.1f vs analytic %.1f (%.3f%%)"
                             % (mesh.name, got, analytic_volume, rel * 100))

    # -- the OBJ text itself, if the file exists ----------------------------
    if text is not None:
        lines = text.splitlines()
        head = [ln for ln in lines if ln and not ln.startswith(("#", "v ", "f "))]
        usemtl = [ln.split(None, 1)[1] for ln in head if ln.startswith("usemtl")]
        sm = [ln.split()[1] for ln in head
              if ln.startswith("s ") and len(ln.split()) > 1]
        objs = [ln.split(None, 1)[1] for ln in head if ln.startswith("o ")]
        rec["file"] = {
            "bytes": len(text.encode("utf-8")),
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "lines": {"v": sum(1 for ln in lines if ln.startswith("v ")),
                      "vt": sum(1 for ln in lines if ln.startswith("vt ")),
                      "f": sum(1 for ln in lines if ln.startswith("f "))},
            "counts_match_mesh": bool(
                sum(1 for ln in lines if ln.startswith("v ")) == len(V)
                and sum(1 for ln in lines if ln.startswith("vt ")) == len(mesh.vt)
                and sum(1 for ln in lines if ln.startswith("f ")) == len(mesh.f)),
            "usemtl_count": len(usemtl), "usemtl": usemtl,
            "smoothing": sm, "object": objs,
            "vt_1to1_with_v": all(t.split("/")[0] == t.split("/")[1]
                                  for ln in lines if ln.startswith("f ")
                                  for t in ln.split()[1:]),
        }
        if len(usemtl) != 1 or usemtl[0] != mesh.mat:
            raise SystemExit("%s: expected exactly 1 usemtl group %r, file has %r"
                             % (mesh.name, mesh.mat, usemtl))
        if sm != ["1"]:
            raise SystemExit("%s: expected 's 1', file has %r" % (mesh.name, sm))
        if objs != [mesh.name]:
            raise SystemExit("%s: 'o' statement is %r" % (mesh.name, objs))
        if not rec["file"]["counts_match_mesh"]:
            raise SystemExit("%s: the file on disk is not the mesh that was "
                             "verified" % mesh.name)
    return rec


# ==========================================================================
# RAY ESCAPE -- the plan's own instrument (plan:26-29), run before and after
# ==========================================================================
def load_obj_tris(path):
    """(tris (N,3,3)) from an OBJ, read-only.  The OBJ->UE Y mirror is applied
    so the camera and the meshes share one space; the whole scene is mirrored,
    so occlusion is unchanged either way."""
    vs, fs = [], []
    with open(path, encoding="utf-8") as fh:
        for ln in fh:
            if ln.startswith("v "):
                p = ln.split()
                vs.append((float(p[1]), -float(p[2]), float(p[3])))
            elif ln.startswith("f "):
                idx = [int(t.split("/")[0]) - 1 for t in ln.split()[1:]]
                for k in range(1, len(idx) - 1):
                    fs.append((idx[0], idx[k], idx[k + 1]))
    if not vs or not fs:
        return None
    return np.asarray(vs, float)[np.asarray(fs, int)]


def load_set(names):
    """Concatenate a named OBJ set into (tris, owner index, name list)."""
    tris, owners, order = [], [], []
    for n in names:
        p = os.path.join(OUTDIR, n + ".obj")
        if not os.path.isfile(p):
            continue
        t = load_obj_tris(p)
        if t is None:
            continue
        tris.append(t)
        owners.append(np.full(len(t), len(order), int))
        order.append(n)
    if not tris:
        return None, None, []
    return np.concatenate(tris), np.concatenate(owners), order


def mesh_tris(m, offset=(0.0, 0.0, 0.0)):
    """A built Mesh as a (N,3,3) triangle array for the ray tracer: each quad
    fanned into the same two triangles the OBJ importer will build, translated by
    the ACTOR transform.

    The translation is not optional.  These meshes are authored origin-centred,
    so a bare local-space array would put the shell at z -721..721 instead of
    270..1712 -- and the ray test would then report a shell that is not where
    the level puts it.  The existing tower OBJs are the opposite case: they are
    used in the OBJ frame, which is the convention the plan's own table was
    measured in, so BEFORE and AFTER share it and the delta isolates the new
    geometry."""
    o = np.asarray(offset, float)
    out = []
    for q in m.f:
        a, b, c, d = [np.asarray(m.base[i], float) + o for i in q]
        out.append([a, b, c])
        out.append([a, c, d])
    return np.asarray(out, float)


def trace(tris, orgs, dirs, tmax=TMAX_RAY):
    """Nearest hit per ray, vectorised Moller-Trumbore.  Returns (t, tri index)
    with t = tmax and index -1 where nothing blocks."""
    e1 = tris[:, 1] - tris[:, 0]
    e2 = tris[:, 2] - tris[:, 0]
    best_t = np.full(len(orgs), tmax)
    best_i = np.full(len(orgs), -1, int)
    for r in range(len(orgs)):
        pv = np.cross(np.repeat(dirs[r][None, :], len(tris), 0), e2)
        det = np.einsum("ij,ij->i", e1, pv)
        ok = np.abs(det) > 1e-12
        inv = np.zeros_like(det)
        inv[ok] = 1.0 / det[ok]
        tv = orgs[r] - tris[:, 0]
        u = np.einsum("ij,ij->i", tv, pv) * inv
        qv = np.cross(tv, e1)
        v = np.einsum("j,ij->i", dirs[r], qv) * inv
        t = np.einsum("ij,ij->i", e2, qv) * inv
        hit = ok & (u >= 0.0) & (v >= 0.0) & (u + v <= 1.0) \
            & (t > 1e-6) & (t < tmax)
        if hit.any():
            ti = np.where(hit)[0]
            k = ti[np.argmin(t[ti])]
            best_t[r] = float(t[k])
            best_i[r] = int(k)
    return best_t, best_i


def ray_row(tris, owners, names, eye, elev_deg, az_n=24):
    """One table row: 24 azimuths from `eye` at `elev_deg`, counted as blocked
    or escaped to sky, plus which mesh blocked first."""
    orgs = np.repeat(np.asarray([eye], float), az_n, axis=0)
    dirs = []
    for k in range(az_n):
        az = 2.0 * math.pi * k / az_n
        e = math.radians(elev_deg)
        dirs.append((math.cos(az) * math.cos(e), math.sin(az) * math.cos(e),
                     math.sin(e)))
    t, i = trace(tris, orgs, np.asarray(dirs, float))
    blocked = 0
    first = {}
    for r in range(az_n):
        if i[r] >= 0 and t[r] < TMAX_RAY:
            blocked += 1
            nm = names[owners[i[r]]]
            first[nm] = first.get(nm, 0) + 1
    return {"eye": list(eye), "elev_deg": elev_deg, "azimuths": az_n,
            "blocked": blocked, "escaped_to_sky": az_n - blocked,
            "first_blocker": dict(sorted(first.items(), key=lambda kv: -kv[1])[:3])}


TOWER_SET = ["SM_TowerPumpHall", "SM_TowerShaft", "SM_TowerDecks", "SM_Tower_Tank",
             "SM_TowerRoofDeck", "SM_TowerLampRoom_Glass", "SM_TowerFinial",
             "SM_TowerBridge", "SM_TowerWindow", "SM_TowerWindow_Glass",
             "SM_TowerLadder", "SM_TowerServiceSlot", "SM_WindowGlowPlane"]
HOME_SET = ["SM_Home_Walls", "SM_Home_Roof", "SM_Home_Ceiling", "SM_Home_Curtain",
            "SM_Home_FloorWet", "SM_Home_Well", "SM_Home_Floor", "SM_Home_Courtyard",
            "SM_Home_Glass", "SM_Home_WindowFrame", "SM_Home_Radiator",
            "SM_Home_Stove", "SM_Home_Table", "SM_Home_Chest", "SM_Home_Bed",
            "SM_Home_Door", "SM_Home_DoorInt", "SM_Home_Samovar"]

# The plan's own capture cameras: plan:76 and plan:146.
TOWER_EYES = [((0.0, 0.0, 340.0), [0.0, 20.0]),
              ((0.0, 0.0, 900.0), [0.0, 20.0]),
              ((0.0, 0.0, 1500.0), [0.0])]
TOWER_PLAN_ESCAPED = {(340.0, 0.0): 17, (340.0, 20.0): 6,
                      (900.0, 0.0): 18, (900.0, 20.0): 22,
                      (1500.0, 0.0): 16}
HOME_EYE = (780.0, -900.0, 400.0)
HOME_ELEV = [-20.0, 0.0, 20.0, 45.0]

# The plan's own camera rows are all horizontal or 20 deg, so they cannot see the
# OPEN BAND ABOVE THE Z4 DECK (z 1600..1712, outside the plinth's 300 cm radius
# and outside the 440 cm roof deck).  This fan is what justifies deviation A1 --
# the cap -- with a measurement instead of an assertion.  The xy set deliberately
# includes points well outside the plinth radius and the shell's own 500 cm
# half-width.
PROBE_XY = [(-450.0, -450.0), (-450.0, 0.0), (-450.0, 450.0), (0.0, -450.0),
            (0.0, 0.0), (0.0, 450.0), (380.0, -380.0), (380.0, 0.0),
            (380.0, 380.0), (450.0, 450.0), (-490.0, 490.0)]
PROBE_ROWS = [(300.0, 90.0), (600.0, 90.0), (1000.0, 90.0), (1400.0, 90.0),
              (1650.0, 90.0), (900.0, 45.0), (1500.0, 45.0)]


def ray_escape_report(shell, tgrd, hgrd):
    """Re-run the plan's measurement with and without the new meshes.

    BEFORE is the plan's numbers reproduced from the OBJs on disk; a mismatch
    between BEFORE and the plan's table is itself a finding and is reported
    rather than hidden.
    """
    out = {"method": "Moller-Trumbore, %d azimuths, tmax %d cm, OBJ->UE Y mirror "
                     "applied to meshes AND camera (plan:26-29)"
                     % (24, int(TMAX_RAY)),
           "plan_reference": SPEC_DOC}
    t_tri, t_own, t_names = load_set(TOWER_SET)
    if t_tri is None:
        out["status"] = "UNVERIFIED -- the tower OBJs are not in %s" % OUTDIR
        return out
    add = [mesh_tris(shell, SHELL_ACTOR), mesh_tris(tgrd, TWR_GROUND_ACTOR)]
    add_own = [np.full(len(add[0]), len(t_names), int),
               np.full(len(add[1]), len(t_names) + 1, int)]
    a_tri = np.concatenate([t_tri] + add)
    a_own = np.concatenate([t_own] + add_own)
    a_names = t_names + [shell.name, tgrd.name]

    rows = []
    for (eye, elevs) in TOWER_EYES:
        for e in elevs:
            b = ray_row(t_tri, t_own, t_names, eye, e)
            a = ray_row(a_tri, a_own, a_names, eye, e)
            rows.append({"eye": list(eye), "elev_deg": e,
                         "plan_escaped": TOWER_PLAN_ESCAPED.get((eye[2], e)),
                         "before_escaped": b["escaped_to_sky"],
                         "after_escaped": a["escaped_to_sky"],
                         "after_first_blocker": a["first_blocker"]})
    out["tower"] = rows

    # A1's evidence: the open band above the Z4 deck.  Straight up and 45 deg up,
    # over a fan of xy that includes points outside the plinth radius.
    probes = []
    for (pz, pel) in PROBE_ROWS:
        org = np.asarray([[x, y, pz] for (x, y) in PROBE_XY], float)
        e = math.radians(pel)
        d = np.tile((math.cos(e), 0.0, math.sin(e)), (len(PROBE_XY), 1))
        tb, _ = trace(t_tri, org, d)
        ta, ia = trace(a_tri, org, d)
        probes.append({"z_cm": pz, "elev_deg": pel, "rays": len(PROBE_XY),
                       "escaped_before": int((tb >= TMAX_RAY).sum()),
                       "escaped_after": int((ta >= TMAX_RAY).sum()),
                       "after_first_blocker": {}})
    out["a1_vertical_probe"] = {
        "xy_cm": [list(p) for p in PROBE_XY],
        "rows": probes,
        "finding": "z=1650 straight up and z=900 at 45 deg are the rows that leak: "
                   "the space above the Z4 deck (z 1600..1712) is open outside "
                   "the plinth's 300 cm radius and outside SM_TowerRoofDeck's "
                   "440 cm, so those rays reach sky through the shell's missing "
                   "lid. The cap drives every probe row to zero.",
    }

    h_tri, h_own, h_names = load_set(HOME_SET)
    if h_tri is None:
        out["home"] = {"status": "UNVERIFIED -- the Home OBJs are not in %s"
                       % OUTDIR}
        return out
    g = mesh_tris(hgrd, HOME_GROUND_ACTOR)
    g_tri = np.concatenate([h_tri, g])
    g_own = np.concatenate([h_own, np.full(len(g), len(h_names), int)])
    g_names = h_names + [hgrd.name]
    out["home"] = {
        "eye": list(HOME_EYE),
        "before": [ray_row(h_tri, h_own, h_names, HOME_EYE, e) for e in HOME_ELEV],
        "after": [ray_row(g_tri, g_own, g_names, HOME_EYE, e) for e in HOME_ELEV],
    }
    # The plan (sec. 5.2, UNVERIFIED 7) asks whether 80 m hides Home's horizon.
    # Measure it instead of guessing: the far edge of an 80 m plane seen from a
    # 400 cm eye sits this far below the horizon.
    out["home_horizon"] = {
        "plane_half_cm": GROUND_HALF, "eye_z_cm": HOME_EYE[2],
        "ground_top_z_cm": HOME_GROUND_TOP,
        "edge_below_horizon_deg": round(math.degrees(math.atan2(
            HOME_EYE[2] - HOME_GROUND_TOP, GROUND_HALF)), 3),
        "note": "a horizontal ray does not touch a ground plane, so the 0 deg row "
                "above still reports escapes: the ground fixes the WORLD-GRID "
                "horizon and every downward view, not the sky above the plane's "
                "own edge. L_HomeDawn has NO ExponentialHeightFog and NO "
                "LocalFogVolume (plan:445), unlike the Tower, so the fix for "
                "what is left is fog or a bigger plane -- NOT geometry, and not "
                "this lane's call.",
    }
    return out


# ==========================================================================
# MAIN
# ==========================================================================
def spec_table():
    """The plan's numbers restated here, so the report can be diffed against the
    plan without opening it."""
    return {
        "SM_Tower_ShaftShell": {
            "interior_clear_cm": [1000.0, 1000.0], "wall_thickness_cm": SHELL_WALL,
            "outer_cm": [1040.0, 1040.0], "z_world_cm": [SHELL_Z0_W, SHELL_Z1_W],
            "height_cm": SHELL_Z1_W - SHELL_Z0_W,
            "actor_location": list(SHELL_ACTOR), "source": "plan:310-326"},
        "SM_Tower_Ground": {
            "size_cm": [8000.0, 8000.0], "thickness_cm": TWR_GROUND_T,
            "top_face_z_cm": TWR_GROUND_TOP,
            "bottom_z_cm": TWR_GROUND_TOP - TWR_GROUND_T,
            "actor_location": list(TWR_GROUND_ACTOR), "source": "plan:331-346"},
        "SM_Home_Ground": {
            "size_cm": [8000.0, 8000.0], "thickness_cm": HOME_GROUND_T,
            "top_face_z_cm": HOME_GROUND_TOP,
            "bottom_z_cm": HOME_GROUND_TOP - HOME_GROUND_T,
            "actor_location": list(HOME_GROUND_ACTOR), "source": "plan:354-381"},
    }


def run(write=True):
    shell = build_shaft_shell()
    tgrd = build_ground("SM_Tower_Ground", TWR_GROUND_MAT, TWR_GROUND_T,
                        TWR_GROUND_TOP, TWR_GROUND_ACTOR)
    hgrd = build_ground("SM_Home_Ground", HOME_GROUND_MAT, HOME_GROUND_T,
                        HOME_GROUND_TOP, HOME_GROUND_ACTOR)

    hz = (SHELL_Z1_W - SHELL_Z0_W) / 2.0                    # 721
    outer = 4 * SHELL_OUT ** 2                               # the shell's 1040^2
    inner = 4 * SHELL_IN ** 2
    plan = 4 * GROUND_HALF ** 2                              # a ground's 8000^2
    hole = (SHELL_HOLE[2] - SHELL_HOLE[0]) * (SHELL_HOLE[3] - SHELL_HOLE[1])
    # closed tub = outer block - the shaft cavity (z 270..1692) - the A2 passage
    shell_analytic = (outer * (2 * hz) - inner * (2 * hz - SHELL_CAP)
                      - hole * SHELL_CAP)
    # the shell's mouth is open by design (A3), so the 20 cm bottom rim is added
    # VIRTUALLY to make the surface closed before the volume and edge numbers.
    # Four rects: 20*1040 twice plus 1000*20 twice = 81 600 cm2, which is exactly
    # 1040^2 - 1000^2.  hrect() rejects an inverted range, which is what an
    # off-by-one band here would have been -- the first version of this line
    # built a 1020 cm band instead of a 20 cm one and the only symptom was a
    # signed volume 175% off.
    rim = [hrect(-SHELL_OUT, -SHELL_OUT, -SHELL_IN, SHELL_OUT, -hz, False),
           hrect(SHELL_IN, -SHELL_OUT, SHELL_OUT, SHELL_OUT, -hz, False),
           hrect(-SHELL_IN, -SHELL_OUT, SHELL_IN, -SHELL_IN, -hz, False),
           hrect(-SHELL_IN, SHELL_IN, SHELL_IN, SHELL_OUT, -hz, False)]

    jobs = [
        (shell, SHELL_ACTOR,
         {"min": [-SHELL_OUT, -SHELL_OUT, -hz], "max": [SHELL_OUT, SHELL_OUT, hz]},
         {"min": [-SHELL_OUT, -SHELL_OUT, SHELL_Z0_W],
          "max": [SHELL_OUT, SHELL_OUT, SHELL_Z1_W]},
         SHELL_TARGET, tuple(rim), shell_analytic,
         "the mouth is open by design (A3), so the 20 cm bottom rim is added "
         "virtually to close the surface; a missing or reversed wall moves this "
         "number by hundreds of millions of cm3, so the 0.5% gate is not a "
         "formality", False,
         "the 8 edges on the z=270 mouth are real and intentional; the rest are "
         "T-junction subdivisions where the cap ring's 10-segment boundary meets "
         "the walls' 4-segment top edges, and where the cavity ceiling meets the "
         "inner walls' full-height edges. Those are artefacts of authoring "
         "independent quad patches, not holes -- see signed_volume and ray_escape"),
        (tgrd, TWR_GROUND_ACTOR,
         {"min": [-GROUND_HALF, -GROUND_HALF, -TWR_GROUND_T / 2.0],
          "max": [GROUND_HALF, GROUND_HALF, TWR_GROUND_T / 2.0]},
         {"min": [TWR_GROUND_ACTOR[0] - GROUND_HALF, -GROUND_HALF,
                  TWR_GROUND_TOP - TWR_GROUND_T],
          "max": [TWR_GROUND_ACTOR[0] + GROUND_HALF, GROUND_HALF,
                  TWR_GROUND_TOP]},
         TWR_GROUND_TARGET, (), plan * TWR_GROUND_T,
         "a closed box, so the signed volume is the slab's own volume", True,
         "six quads, every edge shared exactly twice, chi = 2: a closed sphere "
         "topologically. This is the exact test and it holds."),
        (hgrd, HOME_GROUND_ACTOR,
         {"min": [-GROUND_HALF, -GROUND_HALF, -HOME_GROUND_T / 2.0],
          "max": [GROUND_HALF, GROUND_HALF, HOME_GROUND_T / 2.0]},
         {"min": [HOME_GROUND_ACTOR[0] - GROUND_HALF, -GROUND_HALF,
                  HOME_GROUND_TOP - HOME_GROUND_T],
          "max": [HOME_GROUND_ACTOR[0] + GROUND_HALF, GROUND_HALF,
                  HOME_GROUND_TOP]},
         HOME_GROUND_TARGET, (), plan * HOME_GROUND_T,
         "a closed box, so the signed volume is the slab's own volume", True,
         "six quads, every edge shared exactly twice, chi = 2: a closed sphere "
         "topologically. This is the exact test and it holds."),
    ]

    rows = []
    for (m, actor, sl, sw, tgt, extra, vol, note, closed, enote) in jobs:
        path = None
        if write:
            if not os.path.isdir(OUTDIR):
                os.makedirs(OUTDIR)
            path = os.path.join(OUTDIR, m.name + ".obj")
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(m.obj_text())
        rows.append(verify(m, actor, sl, sw, tgt, path=path, extra_rings=extra,
                           analytic_volume=vol, volume_note=note,
                           expect_closed=closed, edge_note=enote))

    # -- the two claims the plan actually needs, checked numerically ---------
    for r, key, top_z in ((rows[0], "SM_Tower_ShaftShell", None),
                          (rows[1], "SM_Tower_Ground", TWR_GROUND_TOP),
                          (rows[2], "SM_Home_Ground", HOME_GROUND_TOP)):
        if r["name"] != key:
            raise SystemExit("report rows are out of order")
        if top_z is None:
            continue
        top = r["winding"]["groups"].get("top")
        if top is None or top["want"] != [0.0, 0.0, 1.0] or top["faces"] != 1:
            raise SystemExit("%s: the walkable top is not ONE +Z face: %r"
                             % (key, top))
        want_area = 4 * GROUND_HALF ** 2
        if abs(top["area_cm2"] - want_area) / want_area > 5e-4:
            raise SystemExit("%s: top face area %.1f vs %d cm2"
                             % (key, top["area_cm2"], want_area))
        if abs(r["bounds_world"]["max"][2] - top_z) > 1e-6:
            raise SystemExit("%s: top surface is at z %s, spec says %s"
                             % (key, r["bounds_world"]["max"][2], top_z))
    cap = rows[0]["winding"]["groups"]
    if abs(sum(g["area_cm2"] for lab, g in cap.items() if lab == "cap_top")
           - (outer - hole)) > 1.0:
        raise SystemExit("SM_Tower_ShaftShell: the cap top does not cover "
                         "plate-minus-hole exactly")

    report = {
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "generator": "_staging/geo/gen_level_shells.py",
        "source_of_truth": SPEC_DOC,
        "scope": "GEOMETRY ONLY -- the T_T_* material checkerboard is a separate "
                 "lane (plan sec. 4.2) and is NOT touched here",
        "units": "CENTIMETRES, Z-up, actor scale 1.0 (1 UE unit = 1 cm). Nothing "
                 "normalised to metres. OBJ (x,y,z) -> UE (x,-y,z); every mesh "
                 "here is symmetric in Y so the mirror is a no-op.",
        "import_contract": {
            "one_usemtl_group_per_file": True,
            "vt_always_present": True,
            "uv": "planar, 1 texture tile per 100 cm (gen_tower.py:143-144, "
                  "gen_home.py:241)",
            "vertex_sharing": "none -- one quad per face, four fresh vertices",
            "weld_defeat": "every emitted vertex is offset in X/Y by a unique "
                           "value in +0.010..+0.054 cm; Z is left exact so a "
                           "horizontal plane lands on its spec'd z",
            "smoothing": "'s 1' so the FBX reader builds the smoothing layer",
            "usemtl_naming": "GN_-prefixed so the import-time stand-in material "
                             "cannot shadow the real asset it targets",
        },
        "deviations_from_the_plan": [
            {"id": "A1", "what": "top cap at z 1692..1712 added",
             "why": "the plan's 20 cm walls leave the shaft open at the top, and "
                    "the space above the Z4 deck (z 1600..1712) is open outside "
                    "the plinth's 300 cm radius and outside SM_TowerRoofDeck's "
                    "440 cm: measured, 9 of 11 straight-up rays from z=1650 and "
                    "5 of 11 at 45 deg from z=900 escape to sky without a lid, "
                    "and 0 of 11 with it. See ray_escape.a1_vertical_probe",
             "changes_a_spec_number": False,
             "note": "the outer size and the 270->1712 span are unchanged; the "
                     "cap sits between them. The interior clear height becomes "
                     "1422 rather than 1442 because the cap is the lid."},
            {"id": "A2",
             "what": "one 100x200 hole in the cap, x -50..50, y -300..-100",
             "why": "ladder actors _15/_16 span z 1600..1960 and pass through "
                    "z=1712; a solid cap would sever the only vertical route to "
                    "the tank. The footprint is the plinth's own service recess "
                    "(gen_tower.py:721), so it is the passage the existing "
                    "geometry already documents, not a new opening. Not a sky "
                    "path: the plinth surrounds it and SM_TowerRoofDeck closes "
                    "the tank above.",
             "changes_a_spec_number": False,
             "pre_existing_conflict": "ladder _15/_16 sit at OBJ y -42..28, "
                                      "which lines up with neither this recess "
                                      "(y -300..-100) nor the roof-deck hatch "
                                      "(y -350..-250). NOT fixed here -- the "
                                      "plan forbids moving _11.._20 (plan:350)."},
            {"id": "A3", "what": "the bottom is left OPEN at z=270",
             "why": "a floor there would cap the 500x500 roof opening of "
                    "SM_TowerPumpHall and sever the caged ladder that rises "
                    "z 0->420 through it. Nothing escapes downward: the pump "
                    "hall is already laterally closed on all eight bearings.",
             "changes_a_spec_number": False},
            {"id": "A4", "what": "SM_Home_Ground is given M_Home_Courtyard, "
                                  "not M_Concrete002_Ground",
             "why": "the plan offers both and calls it an art call (plan:365). "
                    "The courtyard surface at z=-2 is what the new ground meets "
                    "at the property edge, so continuity is the better default "
                    "for the EYES GATE.",
             "changes_a_spec_number": False,
             "how_to_flip": "HOME_GROUND_MAT / HOME_GROUND_TARGET at the top of "
                            "this file, one line each"},
        ],
        "not_done": [
            "NOT imported into Unreal -- that needs an editor window, and this "
            "lane does not hold one (AGENTS.md 2.1.5).",
            "NOT seen in a render. No EYES GATE verdict is claimed here.",
            "No nav re-bake. A ground plane is a navmesh event, and the plan "
            "sequences the bake last, exactly once (plan:398-415).",
            "Brush_0 is NOT deleted (plan:350) -- that is an editor-lane action.",
            "No actor was created or transformed; the transforms in this report "
            "are for the placing lane to apply.",
        ],
        "spec": spec_table(),
        "meshes": rows,
        "totals": {"files": len(rows),
                   "vertices": sum(r["vertices"] for r in rows),
                   "quads": sum(r["quads"] for r in rows),
                   "triangles_after_import": sum(r["triangles_after_import"]
                                                 for r in rows),
                   "degenerate_faces": 0,
                   "duplicate_vertex_positions": sum(
                       r["duplicate_vertex_positions"] for r in rows),
                   "winding_violations": sum(r["winding"]["violations"]
                                             for r in rows),
                   "nonmanifold_edges": sum(
                       r["manifold_authored_open"]["nonmanifold_edges"]
                       for r in rows)},
        "ray_escape": ray_escape_report(shell, tgrd, hgrd),
        "unverified": [
            "In-engine bounds, material slots and collision are UNVERIFIED: no "
            "import happened. get_bounds/get_triangle_count return STALE values "
            "on a reused asset path, so the placing lane must import under a "
            "FRESH name, read the bounds back, and only then move it into place.",
            "Actor rotation for the existing level actors is still unmeasured "
            "(plan:439). The three new meshes need none: identity.",
            "The Home ground turns walkable coverage in the nav volume from "
            "18.1% to ~100%, which invalidates the current bake. Whether the nav "
            "projection failure (snap_radius=200cm) survives that is the nav "
            "lane's call, not this lane's (plan:405-413).",
        ],
    }
    if write:
        with open(REPORT, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(report, fh, indent=1)
            fh.write("\n")
    return report


def _print(report):
    print("=" * 78)
    print("MISSING LEVEL SHELLS -- produced geometry, one mesh per spec row")
    print("=" * 78)
    for r in report["meshes"]:
        b, l = r["bounds_world"], r["bounds_local"]
        e = r["manifold_authored_open"]
        print("\n%s" % r["name"])
        print("  verts %d   quads %d   triangles after import %d   uvs %d"
              % (r["vertices"], r["quads"], r["triangles_after_import"], r["uvs"]))
        print("  authored  x %9.3f..%9.3f   y %9.3f..%9.3f   z %9.3f..%9.3f"
              % (l["min"][0], l["max"][0], l["min"][1], l["max"][1],
                 l["min"][2], l["max"][2]))
        print("  world     x %9.3f..%9.3f   y %9.3f..%9.3f   z %9.3f..%9.3f"
              % (b["min"][0], b["max"][0], b["min"][1], b["max"][1],
                 b["min"][2], b["max"][2]))
        print("  size      %s cm     spec deviation %.9f cm (authored)"
              % (b["size"], r["max_world_bounds_deviation_cm"]))
        print("  actor     loc %s  rot %s  scale %s"
              % (r["actor_location"], r["actor_rotation"], r["actor_scale"]))
        print("  material  usemtl %-22s -> %s"
              % (r["material_group"], r["target_material"]))
        if "file" in r:
            fl = r["file"]
            print("  file      %d B  sha256 %s" % (fl["bytes"], fl["sha256"]))
            print("            v %d / vt %d / f %d   counts match mesh %s"
                  % (fl["lines"]["v"], fl["lines"]["vt"], fl["lines"]["f"],
                     fl["counts_match_mesh"]))
            print("            usemtl x%d %s   smoothing %s   o %s   vt 1:1 %s"
                  % (fl["usemtl_count"], fl["usemtl"], fl["smoothing"],
                     fl["object"], fl["vt_1to1_with_v"]))
        print("  winding   %d faces, %d violations, %d face groups, min area "
              "%.1f cm2" % (r["winding"]["faces_checked"],
                            r["winding"]["violations"],
                            len(r["winding"]["groups"]), r["min_face_area_cm2"]))
        for lab, g in sorted(r["winding"]["groups"].items()):
            print("              %-16s x%-2d want %-16s min dot %.9f  area %.1f"
                  % (lab, g["faces"], g["want"], g["min_dot"], g["area_cm2"]))
        print("  edges     V %d  E %d  F %d  boundary %d  non-manifold %d  chi %d"
              % (e["verts"], e["edges"], e["faces"], e["boundary_edges"],
                 e["nonmanifold_edges"], e["euler_chi"]))
        if "manifold_authored_closed" in r:
            c = r["manifold_authored_closed"]
            print("            with the virtual rim: boundary %d  non-manifold %d"
                  "  chi %d" % (c["boundary_edges"], c["nonmanifold_edges"],
                                c["euler_chi"]))
        if "signed_volume_cm3" in r:
            print("  volume    signed %.0f vs analytic %.0f  (rel err %.2e)"
                  % (r["signed_volume_cm3"], r["analytic_volume_cm3"],
                     r["signed_volume_rel_error"]))
        print("  epsilon   max %.4f cm, duplicate vertex positions %d"
              % (r["max_epsilon_offset_cm"], r["duplicate_vertex_positions"]))
    t = report["totals"]
    print("\n" + "-" * 78)
    print("TOTALS  %d files  %d vertices  %d quads  %d triangles after import"
          % (t["files"], t["vertices"], t["quads"], t["triangles_after_import"]))
    print("        degenerate %d  duplicate positions %d  winding violations %d"
          "  non-manifold edges %d"
          % (t["degenerate_faces"], t["duplicate_vertex_positions"],
             t["winding_violations"], t["nonmanifold_edges"]))
    re_ = report["ray_escape"]
    if "tower" in re_:
        print("\nRAY ESCAPE  (24 azimuths, tmax 20 m -- the plan's instrument)")
        print("%-20s %5s %7s %8s %7s  %s"
              % ("EYE", "ELEV", "PLAN", "BEFORE", "AFTER", "FIRST BLOCKER, after"))
        for r in re_["tower"]:
            print("%-20s %5.0f %7s %8d %7d  %s"
                  % (str(r["eye"]), r["elev_deg"],
                     "-" if r["plan_escaped"] is None else r["plan_escaped"],
                     r["before_escaped"], r["after_escaped"],
                     r["after_first_blocker"]))
        p = re_.get("a1_vertical_probe")
        if p:
            print("  A1 vertical probe (the open band above the Z4 deck)")
            print("  %-8s %5s %9s %8s %8s"
                  % ("Z", "ELEV", "RAYS", "BEFORE", "AFTER"))
            for r in p["rows"]:
                print("  %-8.0f %5.0f %9d %8d %8d"
                      % (r["z_cm"], r["elev_deg"], r["rays"],
                         r["escaped_before"], r["escaped_after"]))
        h = re_.get("home") or {}
        if "before" in h:
            print("  L_HomeDawn eye %s" % h["eye"])
            print("  %-20s %5s %7s %7s" % ("", "ELEV", "BEFORE", "AFTER"))
            for b, a in zip(h["before"], h["after"]):
                print("  %-20s %5.0f %7d %7d" % ("", b["elev_deg"],
                                                b["escaped_to_sky"],
                                                a["escaped_to_sky"]))
            print("  80 m plane edge sits %.2f deg below the horizon from that "
                  "eye; L_HomeDawn has NO fog actor (plan:445)"
                  % re_["home_horizon"]["edge_below_horizon_deg"])
    else:
        print("\nRAY ESCAPE  %s" % re_.get("status", "not run"))
    print("=" * 78)


if __name__ == "__main__":
    _print(run(write="--dry-run" not in sys.argv))
    if "--dry-run" in sys.argv:
        print("DRY RUN -- everything validated, nothing written.")
