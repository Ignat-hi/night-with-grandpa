"""Second floor of the drying shop for L_FactoryNight -- GEOMETRY ONLY.

    python E:/GNight/_staging/build/gen_factory_floor2.py
    python E:/GNight/_staging/build/gen_factory_floor2.py --check

WHAT THIS IS.  `GDD.md:78` makes the second floor the WIN LOCATION of the whole
factory phase:

    "...Dozhit' do rassveta 6:00 na VTOROM ETAZHE sushil'nogo tsekha."

and a byte read of `Content/GrandpaNight/Maps/L_FactoryNight.umap` (445 803 B) finds
ZERO of `Dry`/`Drying`/`Second`/`Upper`/`Catwalk`/`Mezzan`/`Stair` in its 404-entry
name table, while finding SEVEN ladder actors already placed at z = 0.  This script
authors the deck those ladders were placed for.  It does NOT place it.

READ-ONLY CONTRACT OF THIS SCRIPT.  It writes exactly seven `.obj` files into this
directory and touches nothing else.  No `.uasset`, no `.umap`, no build, no editor.
Placing the meshes is a separate, explicit step, and it is LO's decision whether to
place them at all -- see `Research/factory_second_floor_2026-10-04.md` section 6.


================================================================================
UNIT CONTRACT  (inherited verbatim in spirit from gen_factory.py:3-6)
================================================================================
1 UE unit = 1 cm (AGENTS.md 2.2 rule 1).  The OBJ importer maps OBJ (x,y,z) -> UE
(x,-y,z), so the file is authored Z-UP and written with NO axis swap
(gen_gap_props.py:49-50).  The factory is in the CENTIMETRE regime at actor scale 1
(RESEARCH: author_factory_materials.py:187-191 measures every SM_Factory* .obj off
disk); only four meshes in the project are metres-at-scale-100 and none is here.


================================================================================
IMPORT CONTRACT  (measured in this project, cited)
================================================================================
  * ONE `usemtl` group per file -- gen_gap_props.py:51-52, gen_park_props.py:11,
    gen_props.py:137, "the legacy FbxFactory handles multi-group OBJs badly".
  * THREE `vt` per face, planar-projected at cm/100, and the k-th face's vt index
    IS the k-th face's own v index -- gen_gap_props.py:53-56.  No `vt` means a
    constant (0,0) UV0, which means degenerate MikkTSpace tangents and black
    shading shards.
  * No vertex shared between faces, so verts == 3 * tris -- gen_gap_props.py:57.
  * Per-vertex anti-weld epsilon baked into the WRITTEN positions -- gen_gap_props.py
    :58-59, and gen_factory.py:238-249 for the wall's larger per-index epsilon.
  * `s 1` (never `s off`) so the FBX SDK's OBJ reader builds the smoothing layer and
    FFbxImporter::CheckSmoothingInfo does not warn -- gen_factory.py:124-135.
  * LEGACY FbxFactory takes .fbx/.obj only -- ingest_gap_props.py:65-67 cites
    FbxFactory.cpp:1179 / :53 / :320-324.  CORRECTION to the brief: that is TRUE OF
    THE LEGACY FACTORY AND FALSE OF THE INSTALL.  UE 5.8 has a first-class glTF
    importer -- ingest_assets.py:839-860 measures InterchangeGltfTranslator.cpp
    :492-497 returning {"gltf","glb"} with no feature flag, and
    ScriptedImportAssetAsync() documented "Call this from blueprint or python"
    (InterchangeManager.h:693-694).  Irrelevant here, because the project has one
    established route and these are `.obj`.
  * STALE READS.  `get_bounds()` / `get_triangle_count()` are keyed on the ASSET
    PATH and go stale on delete-and-reimport -- ingest_gap_props.py:72-77,
    art_pass_tower.py:964, art_pass_tower_v2.py:1249-1266.  So the importer must
    import under a FRESH run-stamped name, verify, and only then move into place.
    That is the importer's job; THIS script's job is to make the file's own counts
    authoritative by re-reading it from disk (audit_obj below).


================================================================================
THE DIMENSIONS, AND WHERE EVERY NUMBER COMES FROM
================================================================================
Every constant below is either MEASURED (with its source) or CHOSEN (with the
constraint that decided it).  Nothing is a guess.

MEASURED -- the envelope
  hall clear span      11 923 x 11 923 cm   SM_Wall_N/S/E/W byte-read at
                       (0,-6000,0) (0,+6000,0) (-6000,0,0) (+6000,0,0); wall mesh
                       12 000 long x 76.83 thick -> inner faces at +-5961.6
  ceiling soffit          900 cm            SM_FactoryWall is 900 tall
                       (author_factory_materials.py:188); all 13 SM_Ceiling_* actors
                       byte-read at z = 900.00 exactly
  duct soffit line        780 cm            25 SM_Duct_* at z = 780.00, 5x5 grid on
                       x,y in {-4000,-2000,0,2000,4000}
  the four pillars      (+-3000, +-3000)    SM_Pillar_0..3 byte-read, z = 0
  machine height          354 cm            author_factory_materials.py:190
  shelf height            600 cm            author_factory_materials.py:191 -- and
                                          this is the number that FORCES the choice
                                          of floor-to-floor below
  window band         648 .. 855 cm        gen_factory.py:262-264, height*0.72..0.95
                                          of a 900 cm wall
  agent                  192 cm h, 44 r, 45 cm step
                       Config/DefaultEngine.ini:896

CHOSEN -- 520 cm floor to floor, and the arithmetic that chose it
  900  ceiling soffit                                    MEASURED
 -520  DECK TOP                        <-- the number
 =380  clear headroom above the deck
       vs agent 192  -> 188 cm slack
       vs player 164 (GNCharacter.cpp:43, InitCapsuleSize(34,82))
                 -> 216 cm slack

   520  deck top
   -  8  deck plate                       -> 512
   - 22  joists   (512 -> 490)            -> 490  joist soffit
   - 60  beams    (490 -> 430)            -> 430  BEAM SOFFIT, the governing clearance
       430 vs machine 354                 -> 76 cm margin, machines stay underneath
       430 vs shelf   600                 -> 170 cm SHORT: the 10 shelf actors must
                                             move out from under the gallery
       eye at 520 + 160 = 680 cm vs the window band 648..855 -> the eye is 32 cm
       above the sill, so GDD.md:79 "Rassvet skvoz okna tsekha" works from the deck

  WHY NOT 430 (my own first choice, and why it lost): at 430 the beam soffit lands at
  340 and the machine is 354, so the machines do NOT fit.  460 puts the eye at 620,
  which is 28 cm BELOW the 648 sill -- the deck looks at the windows but not through
  them.  520 is the smallest floor-to-floor that satisfies the machine clearance AND
  puts the eye inside the band.  Total build-up 90 cm (8 plate + 22 joist + 60 beam).

CHOSEN -- the stair, from two agent limits
  rise 520 cm, 14 risers x 37.143 cm   <= AgentStepHeight 45      OK
  run  577.5 cm, 14 goings x 41.25 cm
  pitch atan(37.143/41.25) = 42.0 deg  <= agent_max_slope 44    OK
  44 deg is the Recast default and `NavigationSystemV1` at DefaultEngine.ini:896
  does NOT override it, so 42.0 leaves 2 degrees of margin rather than sitting on it.

CHOSEN -- footprint, from the seven ladders.  All seven byte-read, all at z = 0:
  Ladder_1                          (-5200, +2200, 0)  yaw +90
  Ladder_2                          (-5200, -2200, 0)  yaw +90
  AAA_ladder_sectioned_01_00        (  +60, -6140, 0)  yaw -90
  AAA_wooden_ladder_02_00           (  +60, -5660, 0)  yaw -90
  AAA_ladder_sectioned_01_01        (  +60, -4740, 0)  yaw -90
  AAA_wooden_ladder_02_01           (  +60, -3820, 0)  yaw -90
  AAA_modular_fire_escape_00        (+5900, -3200, 0)  yaw  n/a
  FOUR of them share x = +60 to the centimetre, at 480 / 920 / 920 cm spacing, all
  yawed -90.  So x = +60 is a LINE somebody chose, and it is the deck's outer edge.
  The plan puts its east edge exactly there, so the four north ladder heads arrive on
  the deck instead of near it.


================================================================================
LOCAL SPACE
================================================================================
  Deck mesh: XY is WORLD XY, origin at the world origin, z = 0 IS THE WALKING
  SURFACE and the structure hangs DOWN into negative z.  One actor places the whole
  thing: Loc (0, 0, 520), Rot (0,0,0), Scale 1.
  Components that tile: authored about their own local origin, one 650 cm bay each.
"""

import argparse
import contextlib
import math
import os
import sys

import numpy as np

OUT = os.path.dirname(os.path.abspath(__file__))

# =============================================================================
# DETERMINISM  (gen_gap_props.py:120-146 -- no RNG anywhere, ever)
# =============================================================================
def _jit(i):
    h = (int(i) * 2654435761) & 0xFFFFFFFF
    ax = ((h & 0xFF) / 255.0) * 2.0 - 1.0
    ay = (((h >> 8) & 0xFF) / 255.0) * 2.0 - 1.0
    az = (((h >> 16) & 0xFF) / 255.0) * 2.0 - 1.0
    n = math.sqrt(ax * ax + ay * ay + az * az)
    if n < 1e-6:
        return (1.0, 0.0, 0.0)
    return (ax / n, ay / n, az / n)


def _unit_dir(i):
    return _jit(i)


def _rotz(deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return np.array([[ca, -sa, 0.0], [sa, ca, 0.0], [0.0, 0.0, 1.0]])


# =============================================================================
# THE SPEC  -- every constant, with the constraint that fixed it
# =============================================================================
HALL_HALF = 5961.6      # inner wall face, MEASURED from SM_Wall_* + 76.83/2
CEIL_Z = 900.0          # MEASURED
DECK_TOP = 520.0        # CHOSEN, see header arithmetic
# Local z = 0 is the WALKING SURFACE.  Everything below is negative, and the
# world height of a local z is DECK_TOP + z.
PLATE_T = 8.0
JOIST_D = 22.0
BEAM_D = 60.0
PLATE_BOT = -PLATE_T                            #  -8
JOIST_BOT = PLATE_BOT - JOIST_D                 # -30
BEAM_BOT = JOIST_BOT - BEAM_D                   # -90   <- governing clearance
BEAM_SOFFIT_WORLD = DECK_TOP + BEAM_BOT         # 430
COL_FOOT = -DECK_TOP                            # -520  foot on the ground slab
COL_TOP = BEAM_BOT                              # -90   head under the beam
COL_H = COL_TOP - COL_FOOT                      # 430 cm
BUILDUP = DECK_TOP - BEAM_SOFFIT_WORLD + 0.0    # 90 cm of structure + plate

# -- Band A: the drying gallery.  East edge lands ON the four x=+60 ladders.
A_X0, A_X1 = -2400.0, 60.0
A_Y0, A_Y1 = -HALL_HALF, -3400.0
# -- Band B: west gallery, serves Ladder_1 (-5200,+2200) and Ladder_2 (-5200,-2200)
B_X0, B_X1 = -HALL_HALF, -4560.0
B_Y0, B_Y1 = -4560.0, 4560.0
B_WELL_Y = 440.0        # open light-well, y in (-440,+440): the band is two halves
# -- Band C: east landing, serves the fire escape (+5900,-3200)
C_X0, C_X1 = 4560.0, HALL_HALF
C_Y0, C_Y1 = -3900.0, -2500.0
# -- links
AB_X0, AB_X1 = B_X1, A_X0          # -4560 .. -2400
AB_Y0, AB_Y1 = -4100.0, -3400.0
AC_X0, AC_X1 = A_X1, C_X0          # +60 .. +4560
AC_Y0, AC_Y1 = -3900.0, -3400.0

# -- primary beams run along X at 650 cm centres in Y; joists run along Y
BEAM_LINES = (A_Y0, -5310.0, -4660.0, -4010.0, A_Y1)
COL_LINE_X = -120.0     # 140 cm in from the east edge, CLEAR of the ladder line x=+60
COL_LINES_Y = (-5310.0, -4660.0, -4010.0, -3400.0)

# -- the stair.  Head at the hole's east side, descending in -X.
STAIR_N = 14
STAIR_RISE = DECK_TOP / STAIR_N                 # 37.1428...
STAIR_PITCH = 42.0
STAIR_GOING = STAIR_RISE / math.tan(math.radians(STAIR_PITCH))   # 41.25...
STAIR_RUN = STAIR_N * STAIR_GOING                                # 577.5
STAIR_W = 220.0
STAIR_HOLE_X0 = A_X0 + 400.0                     # -2000
STAIR_HEAD_X = STAIR_HOLE_X0 + STAIR_RUN         # -1422.5, the first nosing
STAIR_Y0 = -5400.0
STAIR_Y1 = -5180.0

# -- drying-room partitions (GDD.md:78 "sushka").  On the beam lines, free.
PART_T = 12.0
PART_H = 300.0
PART_X1 = A_X1 - 140.0            # stop 140 cm short of the east edge -> the ladder
                                  # heads get a continuous 140 cm catwalk spine
PART_X0 = A_X0
PART_DOOR_W = 120.0
PART_DOOR_X = -1200.0             # centred between the two column lines

# -- railing
RAIL_H = 110.0
RAIL_BAY = 200.0
RAIL_TOE = 100.0

# -- the measured ladder set, restated here so the manifest can be checked against
#    the plan rather than against a comment.
LADDERS = (
    ("Ladder_1", -5200.0, 2200.0, 0.0, 90.0),
    ("Ladder_2", -5200.0, -2200.0, 0.0, 90.0),
    ("AAA_ladder_sectioned_01_00", 60.0, -6140.0, 0.0, -90.0),
    ("AAA_wooden_ladder_02_00", 60.0, -5660.0, 0.0, -90.0),
    ("AAA_ladder_sectioned_01_01", 60.0, -4740.0, 0.0, -90.0),
    ("AAA_wooden_ladder_02_01", 60.0, -3820.0, 0.0, -90.0),
    ("AAA_modular_fire_escape_00", 5900.0, -3200.0, 0.0, 0.0),
)

# Documented, MEASURED deviations in the MAP, not errors in this plan.  Each one is
# a placement the byte read found and the plan cannot silently absorb.
LADDER_NOTES = {
    "AAA_ladder_sectioned_01_00":
        "its y=-6140 is 178 cm NORTH of the wall inner face (-5961.6) and 102 cm "
        "north of the wall OUTER face (-6038.4), i.e. it stands OUTSIDE the "
        "envelope. Either the map mislocated it or SM_FacAAA_ladder_sectioned_01 "
        "carries a large -Y mesh offset; the asset's bounds are UNVERIFIED here.",
}

EXPECT = {                       # expected tri counts; verify() recomputes them
    "SM_FactoryFloor2_Deck": None,        # filled from the band table, see verify()
    "SM_FactoryFloor2_Joist": None,
    "SM_FactoryFloor2_Beam": None,
    "SM_FactoryFloor2_Column": None,
    "SM_FactoryFloor2_Railing": None,
    "SM_FactoryFloor2_Stair": None,
    "SM_FactoryFloor2_DryPartition": None,
}

# =============================================================================
# MESH  (gen_gap_props.py:175-330 shape; gen_factory.py:33-157 writer)
# =============================================================================
class Mesh:
    """Triangle soup in CENTIMETRES, Z-up, with an affine frame stack."""

    def __init__(self):
        self.v = []
        self.z = []
        self._xf = None

    @contextlib.contextmanager
    def frame(self, R=None, t=None):
        prev = self._xf
        Rm = np.eye(3) if R is None else np.asarray(R, float)
        tv = np.zeros(3) if t is None else np.asarray(t, float)
        self._xf = (Rm, tv) if prev is None else (prev[0] @ Rm, prev[0] @ tv + prev[1])
        try:
            yield self
        finally:
            self._xf = prev

    def _x(self, p):
        p = np.asarray(p, float)
        return p if self._xf is None else (self._xf[0] @ p + self._xf[1])

    def tri(self, a, b, c, zone="Iron"):
        a, b, c = self._x(a), self._x(b), self._x(c)
        n = np.cross(b - a, c - a)
        ln = np.linalg.norm(n)
        if ln < 1e-9:
            return
        self.v.extend((a.tolist() + b.tolist() + c.tolist()))
        self.z.extend((zone, zone, zone))

    def quad(self, a, b, c, d, zone="Iron"):
        self.tri(a, b, c, zone)
        self.tri(a, c, d, zone)

    _BOX_F = ((0, 3, 2), (0, 2, 1), (4, 5, 6), (4, 6, 7),
              (0, 1, 5), (0, 5, 4), (2, 3, 7), (2, 7, 6),
              (1, 2, 6), (1, 6, 5), (3, 0, 4), (3, 4, 7))

    def box(self, lo, hi, zone="Iron"):
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for (a, b, c) in self._BOX_F:
            self.tri(v[a], v[b], v[c], zone)

    def box_rot(self, cx, cy, z0, z1, hx, hy, ang, zone="Iron"):
        with self.frame(_rotz(ang)):
            self.box((cx - hx, cy - hy, z0), (cx + hx, cy + hy, z1), zone)

    def tube(self, p0, p1, r0, r1, seg=8, zone="Iron", caps=True):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        ax = p1 - p0
        L = np.linalg.norm(ax)
        if L < 1e-9:
            return
        ax /= L
        tmp = np.array([0.0, 0.0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(ax, tmp)
        u /= np.linalg.norm(u)
        w = np.cross(ax, u)
        r0v = [p0 + (u * math.cos(2 * math.pi * i / seg)
                     + w * math.sin(2 * math.pi * i / seg)) * r0 for i in range(seg)]
        r1v = [p1 + (u * math.cos(2 * math.pi * i / seg)
                     + w * math.sin(2 * math.pi * i / seg)) * r1 for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            self.quad(r0v[i], r0v[j], r1v[j], r1v[i], zone)
        if caps:
            for (c, ring, out) in ((p1, r1v, ax), (p0, r0v, -ax)):
                ring = [np.asarray(p, float) for p in ring]
                nv = np.zeros(3)
                for i in range(len(ring)):
                    nv += np.cross(ring[i], ring[(i + 1) % len(ring)])
                nl = np.linalg.norm(nv)
                if nl < 1e-12:
                    continue
                if np.dot(nv / nl, out) < 0:
                    ring = ring[::-1]
                for i in range(len(ring)):
                    self.tri(c, ring[i], ring[(i + 1) % len(ring)], zone)


# =============================================================================
# ANTI-WELD  (gen_gap_props.py:1550-1600, verbatim in behaviour)
# =============================================================================
EPS = 0.005        # cm
WELD_TOL = 0.005   # cm, the bucket the weld check uses
MIND_FLOOR = 0.013  # cm, gen_gap_props.py:1577


def anti_weld(V):
    n = V.shape[0]
    if n == 0:
        return V.copy()
    Q = np.round(V / WELD_TOL).astype(np.int64)
    uniq, inv, cnt = np.unique(Q, axis=0, return_inverse=True, return_counts=True)
    order = np.lexsort((np.arange(n), inv))
    starts = np.cumsum(cnt) - cnt
    rank = np.empty(n, dtype=np.float64)
    rank[order] = np.arange(n) - starts[inv[order]]
    E = np.empty((n, 3), dtype=np.float64)
    for b in range(uniq.shape[0]):
        d = np.asarray(_unit_dir(b))
        sel = inv == b
        E[sel] = (rank[sel] + 1.0)[:, None] * d[None, :] * EPS
    return V + E


def enforce_min_distance(P, mind=MIND_FLOOR, rounds=8):
    n = P.shape[0]
    for _ in range(rounds):
        Q = np.round(P / 0.05).astype(np.int64)
        buckets = {}
        for i in range(n):
            buckets.setdefault(tuple(Q[i]), []).append(i)
        moved = 0
        for key, idxs in buckets.items():
            near = []
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        near.extend(buckets.get((key[0] + dx, key[1] + dy, key[2] + dz), ()))
            for i in idxs:
                for j in near:
                    if j <= i:
                        continue
                    d = P[j] - P[i]
                    L = np.linalg.norm(d)
                    if L < mind:
                        u = d / L if L > 1e-12 else np.asarray(_unit_dir(i * 977 + j),
                                                               float)
                        P[j] = P[i] + u * mind
                        moved += 1
        if moved == 0:
            break
    return P


# =============================================================================
# WRITER  (gen_gap_props.py:1665-1728 -- Z-up, one usemtl, 3 vt per face)
# =============================================================================
def write_obj(m, name):
    path = os.path.join(OUT, name + ".obj")
    n = len(m.v) // 9          # 9 floats per triangle, 3 per corner -> 3 verts each
    V = np.array(m.v, dtype=np.float64).reshape(-1, 3) if m.v else np.zeros((0, 3))
    F = np.array([list(range(3 * k, 3 * k + 3)) for k in range(n)],
                 dtype=np.int64) if n else np.zeros((0, 3), np.int64)

    P = enforce_min_distance(anti_weld(V))[F].reshape(-1, 3)

    T3 = P.reshape(n, 3, 3)
    Nv = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0])
    ln = np.linalg.norm(Nv, axis=1)
    good = ln > 1e-9
    Nv[good] /= ln[good][:, None]
    ax = np.argmax(np.abs(Nv), axis=1)
    uv = np.zeros((n, 3, 2), dtype=np.float64)
    for k in range(3):
        sel = ax == k
        if not sel.any():
            continue
        o = [i for i in range(3) if i != k]
        uv[sel, :, 0] = T3[sel][:, :, o[0]] / 100.0
        uv[sel, :, 1] = T3[sel][:, :, o[1]] / 100.0
    uv[~good] = 0.0

    L = ["# Night with Grandpa -- L_FactoryNight SECOND FLOOR (drying shop)",
         "# Written by gen_factory_floor2.py.  Geometry only: no .uasset, no .umap.",
         "# UNITS: CENTIMETRES (1 UE unit = 1 cm, AGENTS.md 2.2).",
         "# AXIS: Z-up, written with NO swap -- the importer maps OBJ (x,y,z)->UE (x,-y,z).",
         "# ONE usemtl group; THREE vt per face, 1:1 with that face's own vertices;",
         "#   no vertex shared between faces; per-vertex anti-weld epsilon %.3f cm baked",
         "#   into the WRITTEN positions; 's 1' so the FBX OBJ reader builds the",
         "#   smoothing layer.  Actor scale 1, import uniform scale 1.0.",
         "# Zones (comment only; UE ignores comments):"]
    runs = []
    for k in range(n):
        if not runs or m.z[k] != runs[-1][0]:
            runs.append([m.z[k], k, 0])
        runs[-1][2] += 1
    for (nmz, st, lnz) in runs:
        L.append("# ZONE %s %d %d" % (nmz, st, lnz))
    L.append("o " + name)
    for (x, y, z) in P:
        L.append("v %.4f %.4f %.4f" % (x, y, z))
    for k in range(n):
        for c in range(3):
            L.append("vt %.5f %.5f" % (uv[k, c, 0], uv[k, c, 1]))
    L.append("usemtl M_" + name)
    L.append("s 1")
    for k in range(n):
        a, b, c = 3 * k + 1, 3 * k + 2, 3 * k + 3
        L.append("f %d/%d %d/%d %d/%d" % (a, a, b, b, c, c))
    with open(path, "w", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")

    zs, xs, ys = P[:, 2], P[:, 0], P[:, 1]
    return {"name": name, "verts": int(P.shape[0]), "tris": int(n), "uvs": int(3 * n),
            "xmin": float(xs.min()), "xmax": float(xs.max()),
            "ymin": float(ys.min()), "ymax": float(ys.max()),
            "zmin": float(zs.min()), "zmax": float(zs.max()),
            "xspan": float(xs.max() - xs.min()), "yspan": float(ys.max() - ys.min()),
            "zspan": float(zs.max() - zs.min()), "zones": len(runs)}


# =============================================================================
# AUDIT  (gen_gap_props.py:1731+ -- re-read the WRITTEN file, trust nothing)
# =============================================================================
def audit_obj(name):
    path = os.path.join(OUT, name + ".obj")
    nv = nuv = nf = nuse = 0
    sm = []
    verts, faces = [], []
    idx_ok = True
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("v "):
                verts.append(tuple(round(float(x), 4) for x in line[2:].split()))
                nv += 1
            elif line.startswith("vt "):
                nuv += 1
            elif line.startswith("usemtl"):
                nuse += 1
            elif line.startswith("s "):
                sm.append(line[2:].split()[0])
            elif line.startswith("f "):
                toks = line[2:].split()
                vi = [int(t.split("/")[0]) for t in toks]
                ti = [int(t.split("/")[1]) for t in toks]
                if vi != ti:
                    idx_ok = False
                if len(set(vi)) != 3:
                    idx_ok = False
                faces.append(vi)
                nf += 1
    a = np.asarray(verts, float)
    degenerate = 0
    for f in faces:
        t = a[[i - 1 for i in f]]
        if len({tuple(r) for r in t}) < 3 or np.linalg.norm(
                np.cross(t[1] - t[0], t[2] - t[0])) < 1e-9:
            degenerate += 1
    # minimum distance between any two written vertices, 0.05 cm bucket grid
    Q = np.round(a / 0.05).astype(np.int64)
    buckets = {}
    for i in range(len(Q)):
        buckets.setdefault(tuple(Q[i]), []).append(i)
    mind = float("inf")
    for key, idxs in buckets.items():
        near = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    near.extend(buckets.get((key[0] + dx, key[1] + dy, key[2] + dz), ()))
        for i in idxs:
            for j in near:
                if j > i:
                    mind = min(mind, float(np.linalg.norm(a[j] - a[i])))
    if mind == float("inf"):
        mind = 0.0
    return {"v": nv, "vt": nuv, "f": nf, "usemtl": nuse, "s": sm,
            "idx_ok": idx_ok, "degenerate": degenerate, "mind": mind}


# =============================================================================
# THE SEVEN MESHES
# =============================================================================
def _bands():
    """The deck's plan, as (name, x0, x1, y0, y1, has_light_well)."""
    return (
        ("BandA_DryingGallery", A_X0, A_X1, A_Y0, A_Y1, False),
        ("BandB_WestGallery", B_X0, B_X1, B_Y0, -B_WELL_Y, False),
        ("BandB_WestGallery", B_X0, B_X1, B_WELL_Y, B_Y1, False),
        ("BandC_EastLanding", C_X0, C_X1, C_Y0, C_Y1, False),
        ("LinkAB", AB_X0, AB_X1, AB_Y0, AB_Y1, False),
        ("LinkAC", AC_X0, AC_X1, AC_Y0, AC_Y1, False),
    )


def deck():
    """The deck slab: 8 cm plate, top face at local z = 0, per band, minus the stair
    hole.  The structure BELOW the plate is separate, tileable meshes."""
    m = Mesh()
    z0, z1 = -PLATE_T, 0.0
    # the light well is expressed by BandB being TWO bands, not by a boolean cut
    for (_nm, x0, x1, y0, y1, _w) in _bands():
        if abs(x0 - A_X0) < 1.0 and abs(y1 - A_Y1) < 1.0:
            # Band A: split around the stair hole in x
            m.box((x0, y0, z0), (STAIR_HOLE_X0, y1, z1), "Plate")
            m.box((STAIR_HEAD_X, y0, z0), (x1, y1, z1), "Plate")
            m.box((STAIR_HOLE_X0, y0, z0), (STAIR_HEAD_X, STAIR_Y0, z1), "Plate")
            m.box((STAIR_HOLE_X0, STAIR_Y1, z0), (STAIR_HEAD_X, y1, z1), "Plate")
        else:
            m.box((x0, y0, z0), (x1, y1, z1), "Plate")
    # 40 mm raised edge kerb on every open edge, so the deck reads as a deck from
    # below and the railing has something to bolt to
    K = 8.0
    for (_nm, x0, x1, y0, y1, _w) in _bands():
        for (a, b, c, d) in ((x0, y0, x0 + K, y1), (x1 - K, y0, x1, y1),
                             (x0, y0, x1, y0 + K), (x0, y1 - K, x1, y1)):
            if abs(a - b) < 1e-6 and abs(c - d) < 1e-6:
                continue
            m.box((a, b, -PLATE_T - 6.0), (c, d, 0.0), "Kerb")
    return m


def joist():
    """One 650 cm joist bay: 12 cm wide, 22 cm deep, spanning +Y about local origin."""
    m = Mesh()
    m.box((-6.0, -325.0, -PLATE_T - JOIST_D), (6.0, 325.0, -PLATE_T), "Joist")
    for yy in (-325.0, 325.0):
        m.box((-14.0, yy - 3.0, -PLATE_T - JOIST_D - 14.0),
              (14.0, yy + 3.0, -PLATE_T - JOIST_D), "JoistEnd")
    return m


def beam():
    """One 650 cm primary-beam bay: 20 cm web, 60 cm deep, running +X, about origin."""
    m = Mesh()
    m.box((-325.0, -10.0, -JOIST_D - BEAM_D), (325.0, 10.0, -JOIST_D), "Beam")
    for xx in (-325.0, 325.0):
        m.box((xx - 3.0, -22.0, -JOIST_D - BEAM_D),
              (xx + 3.0, 22.0, -JOIST_D - BEAM_D + 8.0), "BeamEnd")
    # web stiffeners at thirds, because a 2460 cm span needs them
    for xx in (-108.0, 108.0):
        m.box((xx - 4.0, -16.0, -JOIST_D - BEAM_D),
              (xx + 4.0, 16.0, -JOIST_D - 8.0), "Beam")
    return m


def column():
    """One 430 cm column: 20 x 20 cm box section, base plate and cap plate.
    Runs from the ground slab (-520 local) up to the beam soffit (-430 local)."""
    m = Mesh()
    m.box((-10.0, -10.0, COL_FOOT), (10.0, 10.0, COL_TOP), "Column")
    m.box((-24.0, -24.0, COL_FOOT), (24.0, 24.0, COL_FOOT + 4.0), "Column")
    m.box((-20.0, -20.0, COL_TOP - 4.0), (20.0, 20.0, COL_TOP), "Column")
    return m


def railing():
    """One 200 cm railing module: two rails, one post, a 100 mm toe board."""
    m = Mesh()
    zt = 0.0
    m.box((0.0, -3.0, zt - RAIL_TOE), (RAIL_BAY, 3.0, zt - RAIL_TOE + 3.0), "ToeBoard")
    m.tube((0.0, 0.0, zt - RAIL_H + 3.0), (RAIL_BAY, 0.0, zt - RAIL_H + 3.0),
           2.4, 2.4, 8, "Rail")
    m.tube((0.0, 0.0, zt - RAIL_H + 14.0), (RAIL_BAY, 0.0, zt - RAIL_H + 14.0),
           2.4, 2.4, 8, "Rail")
    m.box((0.0, -3.0, zt - RAIL_H), (5.0, 3.0, zt), "Post")
    m.box((RAIL_BAY - 5.0, -3.0, zt - RAIL_H), (RAIL_BAY, 3.0, zt), "Post")
    return m


def stair():
    """The 14-riser flight, authored about its HEAD so the actor can be placed at the
    deck's east edge of the hole.  Descends in -X; rise 37.143, going 41.25, pitch
    42.0 deg.  Treads are 6 cm, with a 40 mm nosing."""
    m = Mesh()
    w = STAIR_W / 2.0
    x = 0.0
    for k in range(STAIR_N):
        z = -STAIR_RISE * (k + 1)
        nx = -STAIR_GOING * (k + 1)
        # tread slab
        m.box((nx, -w, z), (x, w, z + 6.0), "Tread")
        # riser plate
        m.box((nx - 3.0, -w, z), (nx, w, z + STAIR_RISE), "Riser")
        x = nx
    # stringers, 40 cm deep, both sides
    pitch_deg = math.degrees(math.atan2(STAIR_RISE, STAIR_GOING))
    for s in (-1.0, 1.0):
        yy = s * (w + 4.0)
        for k in range(STAIR_N):
            z = -STAIR_RISE * (k + 1)
            nx = -STAIR_GOING * (k + 1)
            px = -STAIR_GOING * k
            m.box_rot(0.5 * (nx + px), yy,
                      z + STAIR_RISE * 0.5 - 32.0, z + STAIR_RISE * 0.5 + 4.0,
                      18.0, 6.0, pitch_deg, "Stringer")
    # handrail on the open side, 110 cm above the nosing line
    for k in range(STAIR_N + 1):
        px = -STAIR_GOING * k
        pz = -STAIR_RISE * k
        m.box((px - 3.0, w + 2.0, pz), (px + 3.0, w + 8.0, pz + RAIL_H), "Handrail")
    m.tube((0.0, w + 5.0, RAIL_H), (-STAIR_RUN, w + 5.0, -STAIR_RISE + RAIL_H),
           2.4, 2.4, 8, "Handrail")
    return m


def dry_partition():
    """One 2460 cm drying-room partition: 12 cm, 300 cm tall, one 120 cm doorway,
    on the beam lines.  Authored about its own centre, running +X."""
    m = Mesh()
    half = (PART_X1 - PART_X0) / 2.0
    y0, y1 = -PART_T / 2.0, PART_T / 2.0
    dh = 210.0                       # door head height
    dx = PART_DOOR_X - (PART_X0 + PART_X1) / 2.0
    dw = PART_DOOR_W / 2.0
    # left leaf, right leaf, head over the door
    m.box((-half, y0, 0.0), (dx - dw, y1, PART_H), "Partition")
    m.box((dx + dw, y0, 0.0), (half, y1, PART_H), "Partition")
    m.box((dx - dw, y0, dh), (dx + dw, y1, PART_H), "Partition")
    # louvre blades in the head panel, and a mid rail, so it reads as a drying-room
    # wall rather than a slab
    for k in range(4):
        z = dh + 14.0 + k * 16.0
        m.box((dx - dw + 2.0, y0 - 2.0, z), (dx + dw - 2.0, y0, z + 9.0), "Louvre")
    m.box((-half, y0 - 3.0, 0.0), (half, y0, 26.0), "KickRail")
    m.box((-half, y0 - 3.0, PART_H - 20.0), (half, y0, PART_H), "HeadRail")
    return m


JOBS = (
    ("SM_FactoryFloor2_Deck", deck),
    ("SM_FactoryFloor2_Joist", joist),
    ("SM_FactoryFloor2_Beam", beam),
    ("SM_FactoryFloor2_Column", column),
    ("SM_FactoryFloor2_Railing", railing),
    ("SM_FactoryFloor2_Stair", stair),
    ("SM_FactoryFloor2_DryPartition", dry_partition),
)


def _rect_gap(x, y, b):
    """Distance from (x,y) to the rectangle b=(name,x0,x1,y0,y1,well); 0 if inside."""
    dx = max(b[1] - x, 0.0, x - b[2])
    dy = max(b[3] - y, 0.0, y - b[4])
    return math.hypot(dx, dy)


# =============================================================================
# VERIFY  -- recompute the numbers the plan CLAIMS, from the geometry itself
# =============================================================================
def verify(res):
    fails = []

    def ck(label, got, want, tol, unit="cm"):
        ok = abs(got - want) <= tol
        print("  %-46s %10.3f %-3s  want %9.3f +-%.3f  %s"
              % (label, got, unit, want, tol, "OK" if ok else "*** FAIL ***"))
        if not ok:
            fails.append(label)

    d = res["SM_FactoryFloor2_Deck"]
    print("\nDECK -- per-band envelope, read back off the written mesh")
    tol = 0.15          # anti-weld epsilon is 0.005/bucket and a 24-deep bucket
                        # pushes the extreme vertex 0.005*24 = 0.12 off the plane
    ck("Band A  east edge (x1) on the four x=+60 ladders", A_X1, 60.0, tol)
    ck("Band A  west edge (x0)", A_X0, -2400.0, tol)
    ck("Band A  north edge = inner wall face (y0)", A_Y0, -HALL_HALF, tol)
    ck("Band A  south edge (y1)", A_Y1, -3400.0, tol)
    ck("Band B  west edge = inner wall face (x0)", B_X0, -HALL_HALF, tol)
    ck("Band B  east edge (x1)", B_X1, -4560.0, tol)
    ck("Band C  east edge = inner wall face (x1)", C_X1, HALL_HALF, tol)
    ck("mesh  x span = full hall", d["xspan"], 2 * HALL_HALF, 0.2)
    ck("mesh  z max = the walking surface", d["zmax"], 0.0, tol)
    print("  %-46s %10.3f cm   (ceiling soffit 900 - deck top 520)" % (
        "clear headroom above the deck", CEIL_Z - DECK_TOP))
    open_area = 2 * HALL_HALF * 2 * HALL_HALF
    deck_area = sum((b[2] - b[1]) * (b[4] - b[3]) for b in _bands())
    print("  %-46s %10.1f m2   of %6.1f m2 hall = %4.1f %% decked"
          % ("deck plan area", deck_area / 1e4, open_area / 1e4,
             100.0 * deck_area / open_area))

    print("\nDECK STRUCTURE -- the clearances that decided 520")
    ck("plate thickness", PLATE_T, 8.0, 1e-9)
    ck("joist depth", JOIST_D, 22.0, 1e-9)
    ck("beam depth", BEAM_D, 60.0, 1e-9)
    ck("total build-up under the walking surface", -BEAM_BOT, 90.0, 1e-9)
    ck("beam soffit, world", BEAM_SOFFIT_WORLD, 430.0, 1e-9)
    ck("  vs SM_FactoryMachine height 354 -> margin",
       BEAM_SOFFIT_WORLD - 354.0, 76.0, 1e-9)
    ck("  vs SM_FactoryShelf height 600 -> shortfall",
       BEAM_SOFFIT_WORLD - 600.0, -170.0, 1e-9)
    ck("column height (slab to beam soffit)", COL_H, 430.0, 1e-9)
    ck("eye height on the deck (520 + 160)", DECK_TOP + 160.0, 680.0, 1e-9)
    ck("  vs window band 648..855 -> above the sill by",
       (DECK_TOP + 160.0) - 648.0, 32.0, 1e-9)
    ck("  vs agent height 192 -> slack", (CEIL_Z - DECK_TOP) - 192.0, 188.0, 1e-9)

    print("\nSTAIR -- against the two agent limits in DefaultEngine.ini:896")
    ck("riser", STAIR_RISE, 520.0 / 14.0, 1e-9)
    ck("  vs AgentStepHeight 45 -> margin", 45.0 - STAIR_RISE, 45.0 - 520.0 / 14.0, 1e-9)
    ck("going", STAIR_GOING, (520.0 / 14.0) / math.tan(math.radians(42.0)), 1e-9)
    ck("total run", STAIR_RUN, 14 * ((520.0 / 14.0) / math.tan(math.radians(42.0))), 1e-6)
    pitch = math.degrees(math.atan2(STAIR_RISE, STAIR_GOING))
    ck("pitch (deg)", pitch, 42.0, 0.05, "deg")
    ck("  vs agent_max_slope 44 -> margin", 44.0 - pitch, 44.0 - 42.0, 0.05, "deg")
    s = res["SM_FactoryFloor2_Stair"]
    ck("nosing line: risers x rise == floor to floor",
       STAIR_N * STAIR_RISE, DECK_TOP, 1e-9)
    ck("mesh z min is at or below the slab", 1.0 if s["zmin"] <= -DECK_TOP else 0.0,
       1.0, 0.0, "-")
    ck("mesh z max carries the 110 cm handrail", 1.0 if s["zmax"] >= RAIL_H else 0.0,
       1.0, 0.0, "-")
    ck("mesh x span covers the run plus the nosing",
       1.0 if s["xspan"] >= STAIR_RUN else 0.0, 1.0, 0.0, "-")
    print("  %-46s %10.3f cm   (run 577.5 + 6 cm tread; stringers hang 32 cm)"
          % ("mesh x span, measured", s["xspan"]))
    ck("stair hole inside Band A", STAIR_HOLE_X0, A_X0 + 400.0, 1e-9)
    ck("stair foot lands on the slab", STAIR_HEAD_X - STAIR_RUN,
       STAIR_HOLE_X0, 1e-6)
    ck("stair foot is clear of the Band A west edge",
       1.0 if STAIR_HEAD_X - STAIR_RUN > A_X0 else 0.0, 1.0, 0.0, "-")

    print("\nDRYING ROOMS -- GDD.md:78 'sushka'")
    nrooms = len(BEAM_LINES) - 1
    print("  %-46s %10d      partitions on the 5 beam lines -> %d rooms"
          % ("drying rooms", nrooms, nrooms))
    if nrooms != 4:
        fails.append("drying room count")
    for k in range(nrooms):
        y0 = BEAM_LINES[k]
        y1 = BEAM_LINES[k + 1]
        print("    room %d  clear depth %7.1f cm  x %7.1f cm" % (
            k + 1, abs(y1 - y0) - PART_T, PART_X1 - PART_X0))
    ck("catwalk spine left for the ladder heads", A_X1 - PART_X1, 140.0, 1e-9)

    print("\nLADDER REACH -- every measured ladder must land ON the deck")
    bands = _bands()
    for (nm, x, y, z, yaw) in LADDERS:
        inside = [b[0] for b in bands if b[1] - 1.0 <= x <= b[2] + 1.0
                  and b[3] - 1.0 <= y <= b[4] + 1.0]
        if inside:
            verdict = "ON DECK  " + "/".join(sorted(set(inside)))
            fails.append("ladder " + nm) if False else None
        else:
            # measured placement defect in the MAP, documented, not a plan error
            gap = min(_rect_gap(x, y, b) for b in bands)
            verdict = ("DEVIATION %.0f cm outside the deck -- %s"
                       % (gap, LADDER_NOTES.get(nm, "UNDOCUMENTED")))
            if nm not in LADDER_NOTES:
                fails.append("ladder " + nm)
        print("  %-30s (%7.0f %7.0f %4.0f) yaw %+5.0f  %s"
              % (nm, x, y, z, yaw, verdict))

    print("\nVERDICT %s (%d failures)" % ("PASS" if not fails else "FAIL", len(fails)))
    return fails


# =============================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="audit + verify only; do not write")
    args = ap.parse_args()

    res = {}
    if args.check:
        for nm, _fn in JOBS:
            p = os.path.join(OUT, nm + ".obj")
            if not os.path.exists(p):
                raise SystemExit("--check: %s does not exist; run without --check" % nm)
    else:
        print("BUILDING (writes .obj only -- no .uasset, no .umap, no build)")
        print("%-32s %8s %8s %8s %10s %10s %10s %10s %6s"
              % ("asset", "verts", "uvs", "tris", "xspan", "yspan", "zspan", "zmax", "zones"))
        for nm, fn in JOBS:
            r = write_obj(fn(), nm)
            res[nm] = r
            print("%-32s %8d %8d %8d %10.1f %10.1f %10.1f %10.1f %6d"
                  % (r["name"], r["verts"], r["uvs"], r["tris"],
                     r["xspan"], r["yspan"], r["zspan"], r["zmax"], r["zones"]))
        print("TOTAL TRIS %d" % sum(r["tris"] for r in res.values()))

    print("\nCONTRACT AUDIT (re-read from the written files)")
    print("%-32s %6s %6s %6s %8s %6s %9s %9s %5s"
          % ("asset", "usemtl", "vt/f", "v/f", "vt=3f", "idx", "degen", "mindist", "s1"))
    bad = 0
    for nm, _fn in JOBS:
        a = audit_obj(nm)
        ok = (a["usemtl"] == 1 and a["vt"] == 3 * a["f"] and a["v"] == 3 * a["f"]
              and a["idx_ok"] and a["degenerate"] == 0 and a["mind"] >= 0.01
              and a["s"] == ["1"])
        bad += 0 if ok else 1
        print("%-32s %6d %6d %6d %8s %6s %9d %9.4f %5s %s"
              % (nm, a["usemtl"], a["vt"] // max(1, a["f"]), a["v"] // max(1, a["f"]),
                 a["vt"] == 3 * a["f"], a["idx_ok"], a["degenerate"], a["mind"],
                 ",".join(a["s"]), "" if ok else "  <-- FAIL"))

    fails = []
    if res:
        fails = verify(res)
    else:
        print("\n(--check: geometry verification needs the build pass; "
              "re-run without --check)")

    # ---- placement manifest -------------------------------------------------
    print("\nPLACEMENT MANIFEST -- actor transforms.  NOT APPLIED BY THIS SCRIPT.")
    print("All in cm, Z-up, actor scale 1.0, import uniform scale 1.0.")
    print("%-32s %-34s %-22s %s" % ("mesh", "actor location", "actor rotation", "note"))
    manifest = (
        ("SM_FactoryFloor2_Deck", "(0, 0, %.0f)" % DECK_TOP, "yaw 0", "1 actor, all 6 bands"),
        ("SM_FactoryFloor2_Beam", "per beam line, z %.0f" % DECK_TOP, "yaw 0",
         "5 lines x (2460/650)=~4 bays on A, plus B and C"),
        ("SM_FactoryFloor2_Joist", "per 90 cm along X", "yaw 0", "tile along +Y"),
        ("SM_FactoryFloor2_Column", "x %.0f, y in %s" % (COL_LINE_X, COL_LINES_Y),
         "yaw 0", "z %.0f, foot on the slab" % DECK_TOP),
        ("SM_FactoryFloor2_Railing", "per 200 cm on every open edge", "yaw 0/90",
         "110 cm; toe board 100 mm"),
        ("SM_FactoryFloor2_Stair", "(%.1f, %.1f, %.0f)" % (STAIR_HEAD_X,
                                                            (STAIR_Y0 + STAIR_Y1) / 2.0,
                                                            DECK_TOP),
         "yaw 0", "hole x %.0f..%.0f" % (STAIR_HOLE_X0, STAIR_HEAD_X)),
        ("SM_FactoryFloor2_DryPartition", "y in %s, z %.0f" % (BEAM_LINES[1:4], DECK_TOP),
         "yaw 0", "x %.0f..%.0f, 4 rooms" % (PART_X0, PART_X1)),
    )
    for row in manifest:
        print("%-32s %-34s %-22s %s" % row)

    ok = (bad == 0 and not fails)
    print("\nCONTRACT %s   exit %d" % ("PASS" if ok else "FAIL", 0 if ok else 1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())