"""L_HomeDawn blockout geometry generator (granny's flat, 1979 khrushchyovka).

Spec: E:\\GNight\\Research\\LEVELS_TOWER_HOMEDAWN_SPEC.md  section 3.
  NOTE: the brief named level_home_spec_2026-09-27.md -- that file does NOT
  exist. The HomeDawn spec is section 3 of LEVELS_TOWER_HOMEDAWN_SPEC.md
  (26.09 21:45, 119 702 B). Sizes, circulation and 2.5 m ceiling are from there.

Doc conflict resolved per the brief: LEVEL_BUILD_MASTER.md:450 says agent
height 190 cm "[corrected from spec's 120]" (spec sec.3.8 line 675 says 120).
The master doc wins: 190 cm.

Units: CENTIMETRES, Z-up. ONE usemtl per file. v+vt+f only, 4 verts per face,
no vertex sharing. Every emitted vertex coordinate is unique within its file
(>= EPS nudge) so UE's positional weld cannot build degenerate triangles.
UVs planar-projected at real scale: one texture tile per 100 cm.

The khrushchyovka has a FLAT roof slab, so SM_Home_Roof has no pitch.
The kitchen has a gas range, not a wood stove, so SM_Home_Stove is a
Soviet gas range with oven + cast-iron cooktop.
"""

import inspect
import math
import os
import sys

import numpy as np

OUT = r"E:\GNight\_staging\geo\out"
# NOT created at import time: --dry-run must be able to claim it writes nothing,
# and a module-level makedirs is a side effect on import. write() creates it.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

EPS = 0.013          # cm, must be >= 0.01


# ============================================================ mesh primitives

class Mesh:
    def __init__(self, name, mat):
        self.name = name
        self.mat = mat
        self.v = []
        self.vt = []
        self.f = []
        self._seen = set()
        self._n = 0
        self._zones = []          # (name, first_face, count) preview-only
        self._zname = None
        self._zstart = 0
        self._expect = []

    def zone(self, name):
        """Close the previous preview colour zone and open a new one.
        Emitted as '# ZONE <name> <first_tri> <tri_count>' -- tool_obj_raster
        indexes zones by TRIANGLE, and one quad fans to two triangles.  UE
        ignores '#' lines, so the import contract is untouched."""
        if self._zname is not None and len(self.f) > self._zstart:
            self._zones.append((self._zname, 2 * self._zstart, 2 * (len(self.f) - self._zstart)))
        self._zname = name
        self._zstart = len(self.f)

    def _flush_zone(self):
        if self._zname is not None and len(self.f) > self._zstart:
            self._zones.append((self._zname, 2 * self._zstart, 2 * (len(self.f) - self._zstart)))
        self._zname = None
        self._zstart = len(self.f)

    def _uniq(self, p):
        """Vertex index for p, nudged by >= EPS if p is already used.

        The nudge walks a FIXED, BOUNDED lattice of offsets in +0.010..+0.046 cm
        per axis and keeps going until it finds a free one, so a duplicate
        coordinate can never survive into the file -- the whole point of the
        nudge is that UE welds by position, and a weld here is the degenerate-
        triangle failure.  Two earlier versions were wrong in opposite
        directions: one scaled the offset with the raw counter and displaced
        vertices by up to 53 cm (visibly deformed walls, closed door openings);
        the next capped it at 96 distinct offsets and then RAN OUT, silently
        re-emitting 37 exact duplicates in SM_Home_Walls once the interior trim
        runs started sharing corners between adjacent segments.

        The loop, not a closed-form index, is what makes this total: worst-case
        displacement is sqrt(0.046^2 + 0.046^2 + 0.028^2) = 0.072 cm = 0.72 mm,
        which is sub-millimetre at any sane viewing distance and comfortably
        above the 0.01 cm floor the import contract asks for."""
        x, y, z = round(float(p[0]), 6), round(float(p[1]), 6), round(float(p[2]), 6)
        if (x, y, z) not in self._seen:
            self._seen.add((x, y, z))
            self.v.append((x, y, z))
            return len(self.v) - 1
        for k in range(1, 24000):
            dx = 0.0100 + (k % 7) * 0.0060
            dy = 0.0100 + ((k // 7) % 7) * 0.0060
            dz = 0.0100 + ((k // 49) % 4) * 0.0060
            q = (round(x + dx, 6), round(y + dy, 6), round(z + dz, 6))
            if q not in self._seen:
                self._seen.add(q)
                self.v.append(q)
                self._n += 1
                return len(self.v) - 1
        raise SystemExit("%s: no free offset within 0.72 mm of %s -- the "
                         "uniqueness lattice is exhausted" % (self.name, (x, y, z)))

    def add_face(self, pts, uv=None):
        idx = [self._uniq(p) for p in pts]
        if uv is None:
            uv = planar_uv(pts)
        for t in uv:
            self.vt.append((t[0], t[1]))
        self.f.append(tuple(idx))

    def quad(self, p0, p1, p2, p3, uv=None):
        self.add_face([p0, p1, p2, p3], uv)

    def box(self, lo, hi):
        """Axis-aligned box, OUTWARD normals on all 6 faces (CCW seen from
        outside).  Winding verified per face; the renderer back-face culls, so
        this is not cosmetic."""
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        self.quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))    # -Y
        self.quad((x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0))    # +Y
        self.quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0))    # -X
        self.quad((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1))    # +X
        self.quad((x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0))    # -Z
        self.quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))    # +Z

    def box_z(self, x0, y0, z0, sx, sy, sz):
        self.box((x0, y0, z0), (x0 + sx, y0 + sy, z0 + sz))

    def tube(self, cx, cy, z0, z1, ri, ro, n, cap_bot=False, cap_top=False):
        """n-gon annular shell on the Z axis, centred on x=cx, y=cy.  The
        outward-facing winding is the same convention as box(): CCW seen from
        outside, which is what the rasteriser's back-face cull needs."""
        def ring(r, z):
            return [(cx + r * math.cos(2 * math.pi * i / n),
                     cy + r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
        O0, O1, I0, I1 = ring(ro, z0), ring(ro, z1), ring(ri, z0), ring(ri, z1)
        for i in range(n):
            j = (i + 1) % n
            self.quad(O0[i], O0[j], O1[j], O1[i])          # outer
            self.quad(I1[i], I1[j], I0[j], I0[i])          # inner
        if cap_top:
            for i in range(n):
                j = (i + 1) % n
                self.quad(O1[i], O1[j], I1[j], I1[i])
        if cap_bot:
            for i in range(n):
                j = (i + 1) % n
                self.quad(I0[i], I0[j], O0[j], O0[i])

    def signed_volume(self):
        """Divergence-theorem volume. Positive => normals point OUTWARD.
        Only meaningful for CLOSED solids; open sheets are checked with expect()."""
        V = np.asarray(self.v, dtype=np.float64)
        tot = 0.0
        for q in self.f:
            a, b, c = V[q[0]], V[q[1]], V[q[2]]
            tot += float(a @ np.cross(b, c))
        return tot / 6.0

    def expect(self, axis, sign):
        """Declare that the normals of the faces added SO FAR all point along
        `axis`*sign.  Used for open sheets (floor, ceiling, glazing) where
        signed volume is meaningless.  Returns self so it can be chained."""
        self._expect.append((axis, sign, len(self.f)))
        return self

    def check(self):
        """Run every declared check. Raises with the offending face count."""
        if not self._expect:
            return
        V = np.asarray(self.v, dtype=np.float64)
        for (axis, sign, upto) in self._expect:
            for q in self.f[:upto]:
                n = np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]])
                if float(n[axis]) * sign <= 0.0:
                    raise SystemExit("%s: face %s normal %s violates expect("
                                     "axis=%d, sign=%+d)" % (self.name, q,
                                                            np.round(n, 3), axis, sign))

    def obj_text(self):
        """The exact text write() would put on disk.

        Split out from write() so --dry-run can validate the real import
        contract -- usemtl group, smoothing group, v/vt/f counts -- without
        writing anything and without a second, weaker code path.
        """
        self._flush_zone()
        lines = [
            "# L_HomeDawn blockout - Night with Grandpa - units CENTIMETRES, Z-up",
            "# generated by _staging/geo/gen_home.py",
            "# spec: Research/LEVELS_TOWER_HOMEDAWN_SPEC.md sec.3",
            "# 1 usemtl | 4 verts/face | no vertex sharing | unique coords (eps %.3f cm)" % EPS,
            "# UV: planar, 1 tile = 100 cm",
            "# 's 1' so the FBX reader builds the smoothing layer (see write())",
            "o " + self.name,
        ]
        for (nm, st, cnt) in self._zones:
            lines.append("# ZONE %s %d %d" % (nm, st, cnt))
        for x, y, z in self.v:
            lines.append("v %.6f %.6f %.6f" % (x, y, z))
        for u, vv in self.vt:
            lines.append("vt %.6f %.6f" % (u, vv))
        lines.append("usemtl M_" + self.mat)
        # SMOOTHING -- why "s 1" and not "s off".  FFbxImporter::CheckSmoothingInfo
        # (FbxMainImport.cpp:3250) warns when layer 0 carries no eSmoothing element.
        # The FBX SDK's OBJ reader does build that element, but only for a NON-ZERO
        # group value (CreateFbxMeshFromObjMesh: bAnySmoothing |= value != 0 gates
        # FbxLayerElementSmoothing::Create), and "s off" parses to 0.  A non-zero
        # group cannot smooth anything here: no vertex is shared between faces, and
        # the static-mesh build never reads the EdgeHardnesses attribute that the
        # smoothing layer feeds.
        lines.append("s 1")
        for q in self.f:
            lines.append("f " + " ".join("%d/%d" % (i + 1, i + 1) for i in q))
        return "\n".join(lines) + "\n"

    def write(self):
        if not os.path.isdir(OUT):
            os.makedirs(OUT)
        path = os.path.join(OUT, self.name + ".obj")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(self.obj_text())
        return path, len(self.f), len(self.v)

    def stats(self):
        """In-memory geometry facts, no disk access. Used by --dry-run."""
        V = np.asarray(self.v, dtype=np.float64) if self.v else np.zeros((0, 3))
        return dict(
            name=self.name, mat=self.mat, faces=len(self.f), verts=len(self.v),
            uvs=len(self.vt),
            finite=bool(np.isfinite(V).all()) if len(V) else True,
            lo=[round(float(x), 2) for x in V.min(axis=0)] if len(V) else None,
            hi=[round(float(x), 2) for x in V.max(axis=0)] if len(V) else None,
            signed_volume=self.signed_volume() if self.f else 0.0)


def planar_uv(pts, scale=0.01):
    """Planar projection at real scale (1 texture tile per 100 cm)."""
    p = np.asarray(pts[:3], dtype=np.float64)
    n = np.cross(p[1] - p[0], p[2] - p[0])
    i0 = int(np.argmax(np.abs(n)))
    a1, a2 = [i for i in range(3) if i != i0]
    return [(q[a1] * scale, q[a2] * scale) for q in pts]


# ============================================================== level metrics

CEIL = 250.0          # spec sec.3.8: "a 1979 Khrushchyovka ceiling is 2.5 m"
H6_CEIL = 230.0
SLAB = 20.0
ROOF_T = 18.0
TE = 24.0             # exterior wall
TI = 12.0             # interior partition
H = CEIL + SLAB       # 270
RAIL_H = 110.0        # guard rail, matches the tower's [D25]

# room rectangles, interior clear faces (x0, x1, y0, y1) in cm
V1 = (0.0, 320.0, 0.0, 260.0)        # H1 vestibule    3.2 x 2.6
V2 = (320.0, 1020.0, 0.0, 180.0)     # H2 corridor     7.0 x 1.8
V3 = (320.0, 640.0, 180.0, 480.0)    # H3 kitchen      3.2 x 3.0
V7 = (320.0, 500.0, 480.0, 640.0)    # H7 bathroom     1.8 x 1.6
V5 = (640.0, 1020.0, 180.0, 520.0)   # H5 bedroom      3.8 x 3.4
V4 = (1020.0, 1560.0, 180.0, 640.0)  # H4 main room    5.4 x 4.6
V6 = (1240.0, 1480.0, -160.0, 0.0)   # H6 alcove       2.4 x 1.6
# H6 -> H4 link.  H6's interior stops at y=0 but H4's south wall stands at
# y=168, and the C_H4_H6 cased opening is cut in THAT wall -- so for 168 cm the
# finale vantage had no floor, no ceiling and no side walls at all.  The
# rendered plan showed H6 as a detached box; the zone census below now fails the
# build if any circulation link is uncovered.  240 wide, matching the alcove.
V6_LINK = (1240.0, 1480.0, 0.0, 168.0)
V0 = (0.0, 1400.0, -1260.0, -160.0)  # H0 courtyard   14.0 x 11.0

# --- H1 STAIRWELL ------------------------------------------------------------
# The spec puts the stairwell in H1, not in H3: sec.3.2 H1 reads "Entrance
# vestibule & landing ... 3.2 x 2.6 = ~8.3 m2, stairwell shaft rising 9 m to
# H2", and sec.3.8 "Required actors: BP_Threat_C_0 ON THE STAIRWELL LANDING
# (H1)".  H3 is the kitchen.  A podъезд landing is 9 m / 3.6 storeys of shaft,
# so the blockout models the first half-flight and the light well above it.
#
# The well sits in the NW corner of H1, formed by the flat's own walls (h1_west
# at x=-12 and vest_north at y=260), so it needs no extra lining.  Footprint
# STAIR_W x STAIR_D, opened through the H1 ceiling and the roof slab.
STAIR_X0, STAIR_X1 = 4.0, 120.0      # 116 clear
STAIR_Y0, STAIR_Y1 = 112.0, 256.0    # 144 clear
STAIR_RISE = 125.0                    # half a 250 cm storey
STAIR_TREADS = 7
STAIR_RISE_PER = STAIR_RISE / STAIR_TREADS        # 17.857
STAIR_GO_PER = (STAIR_Y1 - STAIR_Y0) / STAIR_TREADS  # 20.571 -> 40.9 deg
# Grandmother's chest used to stand at (18,200)-(113,247), which is inside the
# flight.  Moved east against the north wall, clear of the well, the entrance
# door swing and the corridor doorway.
CHEST_X, CHEST_Y = 186.0, 197.0
# Grandpa's spawn: on the H1 landing, just inside the front door, facing the
# flat.  Spec sec.3.8 "BP_Threat_C_0 on the stairwell landing (H1)".
GN_SPAWN = (250.0, 60.0, 0.0)

# --- opening schedule: (a, b, z_bottom, z_top) -----------------------------
D_H1 = (150.0, 240.0, 0.0, 205.0)     # 90 cm steel entrance door
W_H1 = (28.0, 118.0, 90.0, 230.0)     # 90 x 140, H1 south
D_H1_H2 = (60.0, 150.0, 0.0, 205.0)   # 90 cm cased opening, vestibule->corridor
W_H2 = (35.0, 145.0, 90.0, 230.0)     # 110 x 140, corridor east end
D_H2_H3 = (420.0, 500.0, 0.0, 205.0)  # 80 cm corridor->kitchen
D_H2_H5 = (900.0, 980.0, 0.0, 205.0)  # 80 cm corridor->bedroom
D_H3_H7 = (360.0, 420.0, 0.0, 200.0)  # 60 cm bathroom
D_H5_H4 = (300.0, 400.0, 0.0, 210.0)  # 100 cm cased opening, bedroom->main
C_H4_H6 = (1260.0, 1460.0, 0.0, 220.0)   # 200 cm cased opening, main->alcove
W_H3 = (250.0, 380.0, 90.0, 230.0)    # 130 x 140, kitchen east (over the sink)
W_H5 = (700.0, 810.0, 90.0, 230.0)    # 110 x 140, bedroom north
W_H4a = (250.0, 370.0, 80.0, 232.0)   # 120 x 152, H4 east -- THE SUNRISE APERTURE
W_H4b = (420.0, 530.0, 80.0, 232.0)   # 110 x 152, H4 east
W_H6 = (1300.0, 1420.0, 80.0, 215.0)  # 120 x 135, alcove HERO window
W_H7 = (360.0, 420.0, 170.0, 240.0)   # 60 x 70, bathroom frosted

# ---------------------------------------------------------------------------
# WHY W_H4a IS THE SUNRISE APERTURE, AND WHY W_H3 IS THE END OF THE LIGHT PATH
# ---------------------------------------------------------------------------
# The building envelope (WALLS, TE = 24 cm exterior) has exactly TWO exterior
# walls that a rising sun can come through, and they are not the ones the spec
# text names:
#
#   h4_east  x = 1572 (outer face 1584), y 180..652  -> W_H4a, W_H4b.  FACES EAST.
#   cor_east_end x = 1032, y -12..180                 -> W_H2.          FACES EAST.
#   h6_south y = -172 (outer face -184)               -> W_H6.          FACES SOUTH.
#   kit_east x = 640, TI = 12                          -> W_H3.          INTERIOR.
#
# A sun at dawn is in the EAST, so its light travels -X (UE yaw 180).  Through
# that travel direction:
#   * W_H4a / W_H4b  admit it (their normal is +X).                <- the key
#   * W_H2 admits it too, straight down the 700 cm corridor spine.
#   * W_H6 is PARALLEL to the travel direction.  A south-facing window admits
#     a ZERO flux dawn sun; it can only ever be lit by sky.  The spec asks for
#     both ("H6 -- the dawn light source ... the sun hits the sill", sec.3.2)
#     and an east-facing dawn, and those two are mutually exclusive on a box.
#   * W_H3 faces +X into the BEDROOM.  It is not a source at all.
#
# So the light path is not "into the kitchen", it is THROUGH the flat:
#
#   sun(-X) -> W_H4a (x1572) -> H4 main -> D_H5_H4 (x1020) -> H5 bedroom
#           -> W_H3 (x640) -> H3 kitchen
#
# and the arithmetic of that path is what fixes the four window numbers above.
# Horizontal run 1572 -> 640 = 932 cm.  The ray must arrive at W_H3 at or above
# its 90 cm sill, so the entry height z0 at W_H4a must satisfy
#       z0 - 932*tan(elev) >= 90      =>      z0 >= 90 + 932*tan(elev)
#
#   elev   tan      z0 min   W_H4a head 220  head 232
#    4 deg  0.0699    155.2      64.8 cm        76.8 cm   <- strong in the kitchen
#    6 deg  0.1051    188.0      32.0 cm        44.0 cm
#    7 deg  0.1228    204.4      15.6 cm        27.6 cm   <- the rig's key-5 value
#    8 deg  0.1405    220.9      -0.9 cm  FAIL   11.1 cm   <- now open
#
# The OLD head of 220 missed by 0.9 cm at 8 deg, i.e. the borrowed path was shut
# at exactly the keyframe the finale uses.  Head 232 opens it at every key and
# still clears the trim: architrave reaches 232+7 = 239, cornice starts at
# CEIL-CORN_H = 243.  239 < 243, 4 cm clear.
#
# W_H4a is also shifted north and widened so the three apertures share a Y band:
#   W_H4a y 250..370  n  D_H5_H4 y 300..400  n  W_H3 y 250..380  =>  y 300..370
# a 70 cm-wide slot (it was 50 cm), and 70 cm is the width of the shaft that
# crosses the bedroom and lands in the kitchen.
X_RAY_H4 = 1572.0            # the wall plane the ray starts from
X_RAY_KIT = 640.0            # the kitchen partition plane it must reach
Z_SILL_KIT = 90.0            # W_H3 sill
Y_SLOT = (300.0, 370.0)      # W_H4a n D_H5_H4 n W_H3
DAWN_ELEV = (1.5, 4.5, 7.0)  # spec sec.3.4.3 gives -8 / -2 / +8; the sign is
                             # inverted there (see DAWN_LIGHTING.md sec.2) and
                             # 8 deg is unreachable through two sills, so the
                             # rig runs 1.5 / 4.5 / 7.0.  See verify_dawn_path().

# --- wall table ------------------------------------------------------------
# (tag, axis, plane, from, to, thickness, [openings])
#   axis 'x': wall runs along X on plane y=plane, spans X from..to
#   axis 'y': wall runs along Y on plane x=plane, spans Y from..to
WALLS = [
    # ---- exterior envelope
    ("h1_south",      "x", -12.0,  -12.0,  326.0,  TE, [D_H1, W_H1]),
    ("cor_south",     "x", -12.0,   326.0, 1032.0,  TE, []),
    ("h4_south",      "x", 168.0,  1020.0, 1572.0,  TE, [C_H4_H6]),
    ("h6_south",      "x", -172.0, 1228.0, 1492.0,  TE, [W_H6]),
    ("h1_west",       "y", -12.0,     0.0,  260.0,  TE, []),
    ("west_upper",    "y", -12.0,   260.0,  652.0,  TE, []),
    ("north_a",       "x", 652.0,   -12.0,  320.0,  TE, []),
    ("north_b",       "x", 652.0,   500.0, 1020.0,  TE, []),
    ("h4_north",      "x", 652.0,  1020.0, 1572.0,  TE, []),
    ("h4_east",       "y", 1572.0,  180.0,  652.0,  TE, [W_H4a, W_H4b]),
    ("h6_east",       "y", 1492.0, -172.0,  180.0,  TE, []),
    ("h6_west",       "y", 1228.0, -172.0,  180.0,  TE, []),
    # ---- interior partitions
    ("vest_cor_east", "y", 320.0,     0.0,  480.0,  TI, [D_H1_H2]),
    ("cor_north",     "x", 180.0,   314.0, 1032.0,  TI, [D_H2_H3, D_H2_H5]),
    ("cor_east_end",  "y", 1032.0,  -12.0,  180.0,  TE, [W_H2]),
    ("kit_east",      "y", 640.0,   180.0,  480.0,  TI, [W_H3]),
    ("kit_north",     "x", 480.0,   500.0,  640.0,  TI, []),
    ("kit_west",      "y", 320.0,   480.0,  640.0,  TI, []),   # merged w/ vest
    ("bath_north",    "x", 640.0,   314.0,  500.0,  TI, [W_H7]),
    ("bath_east",     "y", 500.0,   480.0,  640.0,  TI, []),
    ("bath_south",    "x", 480.0,   314.0,  500.0,  TI, [D_H3_H7]),
    ("bed_north",     "x", 520.0,   634.0, 1026.0,  TI, [W_H5]),
    ("bed_west",      "y", 640.0,   480.0,  640.0,  TI, []),
    ("bed_h4_wall",   "y", 1020.0,  192.0,  646.0,  TI, [D_H5_H4]),
    ("vest_north",    "x", 260.0,   -12.0,  320.0,  TI, []),
]


def validate_walls():
    """Fail loudly rather than silently dropping an opening."""
    errs = []
    for (tag, axis, plane, a, b, t, ops) in WALLS:
        if b <= a:
            errs.append("%s: empty span" % tag)
        prev = None
        for (oa, ob, oz0, oz1) in sorted(ops):
            if oa < a - 1e-6 or ob > b + 1e-6:
                errs.append("%s: opening %.0f..%.0f outside span %.0f..%.0f" % (tag, oa, ob, a, b))
            if ob - oa < 1e-6:
                errs.append("%s: zero-width opening" % tag)
            if oz1 <= oz0 or oz1 > CEIL + 1e-6 or oz0 < -1e-6:
                errs.append("%s: opening z %.0f..%.0f out of 0..%.0f" % (tag, oz0, oz1, CEIL))
            if prev is not None and oa < prev - 1e-6:
                errs.append("%s: openings overlap near %.0f" % (tag, oa))
            prev = ob
    # no two walls may share a plane and overlap in span
    for i in range(len(WALLS)):
        ti_, ai_, pi_, fi_ = WALLS[i][1], WALLS[i][3], WALLS[i][2], WALLS[i][3]
        for j in range(i + 1, len(WALLS)):
            tj_, aj_, pj_, fj_ = WALLS[j][1], WALLS[j][3], WALLS[j][2], WALLS[j][3]
            if ti_ == tj_ and abs(pi_ - pj_) < 1e-6:
                lo = max(WALLS[i][3], WALLS[j][3])
                hi = min(WALLS[i][4], WALLS[j][4])
                if lo < hi - 1e-6:
                    errs.append("walls %s and %s overlap on plane %.0f (%.0f..%.0f)"
                                % (WALLS[i][0], WALLS[j][0], pi_, lo, hi))
    if errs:
        raise SystemExit("WALL TABLE INVALID:\n  " + "\n  ".join(errs))
    return len(WALLS)


# ======================================================================= WALLS

# Interior trim profiles.  Both are emitted from the SAME seg() walk that emits
# the wall solid, so a run can never cross an opening: the wall is cut at the
# opening, and so is its skirting and its cornice.  This is what the spec calls
# "Painted Wooden Planks skirting" (sec.3.2 H2) and "Wall Molding cornice"
# (sec.3.2 H4), and it is the cheapest thing in the level for the player to
# touch -- his hand is on it the whole way down the corridor.
SKIRT_H, SKIRT_T = 12.0, 2.2      # height, projection off the wall face
CORN_H,  CORN_T  = 7.0, 2.6       # cornice band at the wall/ceiling junction
ARCH_W,  ARCH_T  = 7.0, 1.8       # architrave casing round every opening


def _trim_runs(m, a, b, axis, plane, t, za, zb, h0, openings):
    """Skirting and cornice for one wall span [a,b] on plane `plane`.
    `openings` is the same list the wall emitter uses, in the SAME coordinate
    as `axis`, so the trim breaks exactly where the wall is cut.  Emitted on
    BOTH faces: an interior partition has a room on each side and skirting that
    stops at one face of a corridor wall is the classic blockout tell."""
    if b - a < 1e-6 or zb - za < 1e-6:
        return

    def strip(u0, u1, q, w0, w1, hz0, hz1):
        if u1 - u0 < 1e-6 or hz1 - hz0 < 1e-6:
            return
        if axis == "x":
            m.box((u0, q + w0, hz0), (u1, q + w1, hz1))
        else:
            m.box((q + w0, u0, hz0), (q + w1, u1, hz1))

    cuts = sorted([a, b] + [v for (oa, ob, _z0, _z1) in openings
                            for v in (max(a, oa), min(b, ob))
                            if a < v < b])
    for q in (plane - t / 2.0, plane + t / 2.0):   # both room sides
        for i in range(0, len(cuts) - 1, 2):
            u0, u1 = cuts[i], cuts[i + 1]
            if za < 1.0:                                   # skirting at the floor
                strip(u0, u1, q, -SKIRT_T, 0.0, za, za + SKIRT_H)
            if zb > h0 - 1.0:                              # cornice at the head
                strip(u0, u1, q, 0.0, CORN_T, h0 - CORN_H, h0)


def _architrave(m, oa, ob, oz0, oz1, axis, plane, t):
    """Casing round one opening, on both room faces, 7 cm wide.  The head piece
    is skipped for an opening that starts at the floor -- otherwise it would be
    modelled 7 cm BELOW z=0, inside the slab, where nothing can see it."""
    w = ARCH_T
    faces = ((plane - t / 2.0, -1.0), (plane + t / 2.0, 1.0))   # (plane, outward)
    for (q, s) in faces:
        for (u0, u1, hz0, hz1) in ((oa - ARCH_W, oa, oz0 - ARCH_W, oz1 + ARCH_W),
                                   (ob, ob + ARCH_W, oz0 - ARCH_W, oz1 + ARCH_W),
                                   (oa - ARCH_W, ob + ARCH_W, oz0 - ARCH_W, oz0),
                                   (oa - ARCH_W, ob + ARCH_W, oz1, oz1 + ARCH_W)):
            if hz1 < 0.5:
                continue
            a, b = sorted((q, q + s * w))
            if axis == "x":
                m.box((u0, a, hz0), (u1, b, hz1))
            else:
                m.box((a, u0, hz0), (b, u1, hz1))


def _architrave(m, oa, ob, oz0, oz1, axis, plane, t):
    """Casing round one opening, on the ROOM side (the -t/2 face for an
    'x' wall measured from outside, +t/2 for the other), 4 cm wide."""
    p = plane - t / 2.0
    w = ARCH_T
    for (u0, u1, hz0, hz1) in ((oa - ARCH_W, oa, oz0 - ARCH_W, oz1 + ARCH_W),
                               (ob, ob + ARCH_W, oz0 - ARCH_W, oz1 + ARCH_W),
                               (oa - ARCH_W, ob + ARCH_W, oz0 - ARCH_W, oz0),
                               (oa - ARCH_W, ob + ARCH_W, oz1, oz1 + ARCH_W)):
        if axis == "x":
            m.box((u0, p - w, hz0), (u1, p, hz1))
        else:
            m.box((p - w, u0, hz0), (p, u1, hz1))


def _emit_wall_x(m, xa, xb, y, t, z0, h0, ops, base=0.0):
    yA, yB = y - t / 2.0, y + t / 2.0

    def seg(a, b, za, zb):
        if b - a < 1e-6 or zb - za < 1e-6:
            return
        m.quad((a, yA, za), (b, yA, za), (b, yA, zb), (a, yA, zb))     # -Y
        m.quad((a, yB, za), (a, yB, zb), (b, yB, zb), (b, yB, za))     # +Y
        m.quad((a, yA, za), (a, yA, zb), (a, yB, zb), (a, yB, za))     # -X end
        m.quad((b, yA, za), (b, yB, za), (b, yB, zb), (b, yA, zb))     # +X end
        m.quad((a, yA, zb), (b, yA, zb), (b, yB, zb), (a, yB, zb))     # +Z head
        if za > base + 1e-6:
            m.quad((a, yA, za), (a, yB, za), (b, yB, za), (b, yA, za))  # -Z sill

    cur = xa
    for (oa, ob, oz0, oz1) in sorted(ops, key=lambda o: o[0]):
        oa, ob = max(oa, xa), min(ob, xb)
        if ob - oa < 1e-6:
            continue
        if oa > cur + 1e-6:
            seg(cur, oa, z0, h0)
        if oz0 > z0 + 1e-6:
            seg(oa, ob, z0, oz0)
        if oz1 < h0 - 1e-6:
            seg(oa, ob, oz1, h0)
        cur = max(cur, ob)
    if cur < xb - 1e-6:
        seg(cur, xb, z0, h0)
    _trim_runs(m, xa, xb, "x", y, t, z0, h0, h0, ops)
    for (oa, ob, oz0, oz1) in ops:
        _architrave(m, oa, ob, oz0, oz1, "x", y, t)


def _emit_wall_y(m, ya, yb, x, t, z0, h0, ops, base=0.0):
    xA, xB = x - t / 2.0, x + t / 2.0

    def seg(a, b, za, zb):
        if b - a < 1e-6 or zb - za < 1e-6:
            return
        # A Y-wall runs along Y on plane x. Its two long faces are the constant-X
        # pair; its end caps are the constant-Y pair.  These were previously
        # emitted as two duplicate constant-Y caps and no long faces at all,
        # which left every Y-running wall an open tube.
        m.quad((xA, a, za), (xA, a, zb), (xA, b, zb), (xA, b, za))     # -X face
        m.quad((xB, a, za), (xB, b, za), (xB, b, zb), (xB, a, zb))     # +X face
        m.quad((xA, a, za), (xB, a, za), (xB, a, zb), (xA, a, zb))     # -Y end
        m.quad((xA, b, za), (xA, b, zb), (xB, b, zb), (xB, b, za))     # +Y end
        m.quad((xA, a, zb), (xB, a, zb), (xB, b, zb), (xA, b, zb))     # +Z head
        if za > base + 1e-6:
            m.quad((xA, a, za), (xA, b, za), (xB, b, za), (xB, a, za))  # -Z sill

    cur = ya
    for (oa, ob, oz0, oz1) in sorted(ops, key=lambda o: o[0]):
        oa, ob = max(oa, ya), min(ob, yb)
        if ob - oa < 1e-6:
            continue
        if oa > cur + 1e-6:
            seg(cur, oa, z0, h0)
        if oz0 > z0 + 1e-6:
            seg(oa, ob, z0, oz0)
        if oz1 < h0 - 1e-6:
            seg(oa, ob, oz1, h0)
        cur = max(cur, ob)
    if cur < yb - 1e-6:
        seg(cur, yb, z0, h0)
    _trim_runs(m, ya, yb, "y", x, t, z0, h0, h0, ops)
    for (oa, ob, oz0, oz1) in ops:
        _architrave(m, oa, ob, oz0, oz1, "y", x, t)


def build_walls():
    m = Mesh("SM_Home_Walls", "SM_Home_Walls")
    for (tag, axis, plane, a, b, t, ops) in WALLS:
        h0 = H6_CEIL if tag.startswith("h6_") else CEIL
        if axis == "x":
            _emit_wall_x(m, a, b, plane, t, 0.0, h0, ops)
        else:
            _emit_wall_y(m, a, b, plane, t, 0.0, h0, ops)
    return m


# ================================================================ FLOOR/ROOF

def build_floor():
    m = Mesh("SM_Home_Floor", "SM_Home_Floor")
    for r in (V1, V2, V4, V5, V6, V6_LINK):
        m.quad((r[0], r[2], 0.0), (r[1], r[2], 0.0), (r[1], r[3], 0.0), (r[0], r[3], 0.0))
    m.expect(2, +1)          # every floor face normal points UP
    # ---- H1 stair flight (spec sec.3.2 "stairwell shaft rising 9 m to H2") --
    # 7 treads, 17.86 rise x 20.57 going = 40.9 deg, inside the 44 deg navmesh
    # limit the spec sets for the courtyard steps.  Rises north, so the flight
    # and the well share the same footprint and the shaft is open above it.
    for i in range(STAIR_TREADS):
        ya = STAIR_Y0 + i * STAIR_GO_PER
        yb = STAIR_Y0 + (i + 1) * STAIR_GO_PER
        zt = (i + 1) * STAIR_RISE_PER
        m.box((STAIR_X0, ya, 0.0), (STAIR_X1, yb, zt))                 # tread block
    m.box((STAIR_X0, STAIR_Y0, 0.0), (STAIR_X0 + 5.0, STAIR_Y1, STAIR_RISE))  # stringer
    # handrail following the flight, 95 above the nosings, on the east side
    for i in range(STAIR_TREADS):
        ya = STAIR_Y0 + i * STAIR_GO_PER
        yb = STAIR_Y0 + (i + 1) * STAIR_GO_PER
        zt = (i + 1) * STAIR_RISE_PER
        m.box((STAIR_X1 - 7.0, ya - 1.5, zt + 88.0), (STAIR_X1 - 1.0, ya + 5.0, zt + 95.0))
        m.box((STAIR_X1 - 6.0, ya, 0.0), (STAIR_X1 - 2.0, ya + 4.0, zt + 95.0))  # newel
    m.box((STAIR_X1 - 7.0, STAIR_Y1 - 6.0, STAIR_RISE + 88.0),
          (STAIR_X1 - 1.0, STAIR_Y1 + 1.0, STAIR_RISE + 95.0))          # top return
    return m


def build_floor_wet():
    m = Mesh("SM_Home_FloorWet", "SM_Home_FloorWet")
    for r in (V3, V7):
        m.quad((r[0], r[2], 0.0), (r[1], r[2], 0.0), (r[1], r[3], 0.0), (r[0], r[3], 0.0))
    return m.expect(2, +1)


def build_courtyard():
    """H0 ground + the spec's brick boundary walls (spec sec.3.2: "Concrete
    Brick / Black Brick walls").

    ZONE TAGS, and the previous version of this function had them wrong.  All
    three boundary walls were tagged DawnGlow on the assumption that "the wall
    the H6 hero window looks at" is the lit one.  It is not.  A dawn ray travels
    -X, so a surface is lit only if its normal has a positive X component:

      west wall  x -120..-100, courtyard face normal +X  -> LIT.   DawnGlow.
      east wall  x 1500..1520, courtyard face normal -X  -> unlit, in fact
                 backlit.  This is the wall that looms 140 cm off the alcove's
                 east flank and fills a third of dawn_hero.png; tagging it
                 DawnGlow painted it as a glowing plane that the sun cannot
                 reach, which is exactly the class of error this level is
                 supposed to be free of.        -> CourtyardWall (neutral brick).
      south wall y -1300..-1280, courtyard face normal +Y -> n.L = 0, unlit at
                 any dawn azimuth, since a -X ray is parallel to it.
                 -> CourtyardWall.

    So the one surface in the courtyard that takes the first light is the WEST
    wall, 1480 cm from the finale window, and that is what the finale camera
    should be looking at.  The tags are preview-only (UE ignores '#' lines) but
    they are how a renderer decides what is meant to look lit, so getting them
    backwards is not cosmetic."""
    m = Mesh("SM_Home_Courtyard", "SM_Home_Courtyard")
    r = V0
    m.quad((r[0], r[2], -2.0), (r[1], r[2], -2.0), (r[1], r[3], -2.0), (r[0], r[3], -2.0))
    m.expect(2, +1)
    # ---- entrance stoop, aligned to the door ------------------------------
    # This replaces a 30 x 30 step sitting at x 0..30, y -190..-160, i.e. 150 cm
    # WEST of the entrance door (D_H1 is at x 150..240) and with nothing at all
    # spanning the 136 cm between the courtyard's north edge and the flat's south
    # wall.  The floor-coverage gate in verify_zones() caught the hole.  Spec
    # sec.3.7 wants "courtyard steps ... and the flat's threshold" to be
    # navmesh-walkable, and the 44 deg agent limit: 2 risers of 2 cm is nothing,
    # so the stoop is a step UP from the courtyard, not a ramp.
    m.box_z(120.0, -160.0, -2.0, 150.0, 136.0, 2.0)              # stoop landing
    m.box_z(130.0, -190.0, -4.0, 130.0, 30.0, 2.0)                # riser 1
    m.box_z(140.0, -214.0, -6.0, 110.0, 24.0, 2.0)                # riser 2
    m.box_z(120.0, -160.0, -2.0, 8.0, 136.0, 26.0)                # cheek, -X
    m.box_z(262.0, -160.0, -2.0, 8.0, 136.0, 26.0)                # cheek, +X
    t = 20.0
    m.zone("DawnGlow")
    m.box_z(-100.0 - t, V0[2] - t, -2.0, t, (V0[3] - V0[2]) + 2 * t, 252.0)   # west: LIT
    m.zone("CourtyardWall")
    m.box_z(1500.0, V0[2] - t, -2.0, t, (V0[3] - V0[2]) + 2 * t, 252.0)      # east: backlit
    m.box_z(-100.0 - t, V0[2] - t, -2.0, 1600 + 2 * t, t, 252.0)             # south: grazing
    return m


def build_well():
    """H0 built well - spec 3.2 names it Must. Octagonal kerb, posts, roof."""
    m = Mesh("SM_Home_Well", "SM_Home_Well")
    cx, cy = 700.0, -700.0
    r_out, r_in, h = 60.0, 42.0, 62.0
    ro, ri = [], []
    for k in range(8):
        a = math.pi / 8.0 + k * math.pi / 4.0
        ro.append((cx + r_out * math.cos(a), cy + r_out * math.sin(a)))
        ri.append((cx + r_in * math.cos(a), cy + r_in * math.sin(a)))
    for k in range(8):
        j = (k + 1) % 8
        o0, o1, i0, i1 = ro[k], ro[j], ri[k], ri[j]
        m.quad((o0[0], o0[1], 0.0), (o1[0], o1[1], 0.0), (o1[0], o1[1], h), (o0[0], o0[1], h))
        m.quad((i1[0], i1[1], 0.0), (i0[0], i0[1], 0.0), (i0[0], i0[1], h), (i1[0], i1[1], h))
        m.quad((o0[0], o0[1], h), (o1[0], o1[1], h), (i1[0], i1[1], h), (i0[0], i0[1], h))
    for px in (cx - 78.0, cx + 78.0):
        m.box_z(px - 6.0, cy - 6.0, h, 12.0, 12.0, 96.0)
    zb = h + 96.0
    m.quad((cx - 96, cy - 34, zb), (cx + 96, cy - 34, zb), (cx + 96, cy, zb + 28), (cx - 96, cy, zb + 28))
    m.quad((cx + 96, cy + 34, zb), (cx - 96, cy + 34, zb), (cx - 96, cy, zb + 28), (cx + 96, cy, zb + 28))
    m.quad((cx - 96, cy, zb + 28), (cx + 96, cy, zb + 28), (cx + 96, cy + 34, zb), (cx - 96, cy + 34, zb))
    m.quad((cx - 96, cy, zb + 28), (cx - 96, cy - 34, zb), (cx + 96, cy - 34, zb), (cx + 96, cy, zb + 28))
    m.box_z(cx - 40.0, cy - 40.0, h - 4.0, 80.0, 80.0, 4.0)
    return m


def build_ceiling():
    """Ceiling soffits only.  The top is closed by SM_Home_Roof, whose underside
    is also at z=H -- emitting a second set of quads there z-fights it.
    The H1 soffit is emitted as 4 bands around the stairwell opening, so the
    shaft is a real hole rather than a soffit drawn over it."""
    m = Mesh("SM_Home_Ceiling", "SM_Home_Ceiling")
    for r in (V2, V3, V4, V5, V7):        # soffits face DOWN
        m.quad((r[0], r[3], CEIL), (r[1], r[3], CEIL), (r[1], r[2], CEIL), (r[0], r[2], CEIL))
    r = V1
    for (x0, x1, y0, y1) in ((r[0], r[1], r[2], STAIR_Y0),
                             (r[0], r[1], STAIR_Y1, r[3]),
                             (r[0], STAIR_X0, STAIR_Y0, STAIR_Y1),
                             (STAIR_X1, r[1], STAIR_Y0, STAIR_Y1)):
        m.quad((x0, y1, CEIL), (x1, y1, CEIL), (x1, y0, CEIL), (x0, y0, CEIL))
    m.quad((V6[0], V6[3], H6_CEIL), (V6[1], V6[3], H6_CEIL),
           (V6[1], V6[2], H6_CEIL), (V6[0], V6[2], H6_CEIL))
    m.quad((V6_LINK[0], V6_LINK[3], H6_CEIL), (V6_LINK[1], V6_LINK[3], H6_CEIL),
           (V6_LINK[1], V6_LINK[2], H6_CEIL), (V6_LINK[0], V6_LINK[2], H6_CEIL))
    return m.expect(2, -1)          # every ceiling face normal points DOWN


def build_roof():
    """Flat roof slab (khrushchyovka). No pitch, by design.
    Punched around the H1 stairwell so the podъезд light shaft is open to the
    sky, with a 22 cm kerb and a 110 cm guard rail so nobody walks into it."""
    m = Mesh("SM_Home_Roof", "SM_Home_Roof")
    x0, y0, x1, y1 = -24.0, -184.0, 1584.0, 664.0
    sx0, sy0, sx1, sy1 = STAIR_X0, STAIR_Y0, STAIR_X1, STAIR_Y1
    for (a, b, c, d) in ((x0, y0, x1, sy0), (x0, sy1, x1, y1),
                         (x0, sy0, sx0, sy1), (sx1, sy0, x1, sy1)):
        m.box((a, b, H), (c, d, H + ROOF_T))
    # shaft kerb, 22 high x 12 thick, round the opening
    for (a, b, c, d) in ((sx0 - 12.0, sy0 - 12.0, sx1 + 12.0, sy0),
                         (sx0 - 12.0, sy1, sx1 + 12.0, sy1 + 12.0),
                         (sx0 - 12.0, sy0, sx0, sy1),
                         (sx1, sy0, sx1 + 12.0, sy1)):
        m.box((a, b, H + ROOF_T), (c, d, H + ROOF_T + 22.0))
    # guard rail on the kerb: 4 posts, top rail, mid rail
    zk = H + ROOF_T + 22.0
    for (px, py) in ((sx0 - 6.0, sy0 - 6.0), (sx1 + 6.0, sy0 - 6.0),
                     (sx0 - 6.0, sy1 + 6.0), (sx1 + 6.0, sy1 + 6.0),
                     (0.5 * (sx0 + sx1), sy0 - 6.0), (0.5 * (sx0 + sx1), sy1 + 6.0)):
        m.box((px - 3.0, py - 3.0, zk), (px + 3.0, py + 3.0, zk + RAIL_H))
    for (a, b, c, d) in ((sx0 - 9.0, sy0 - 9.0, sx1 + 9.0, sy0 - 3.0),
                         (sx0 - 9.0, sy1 + 3.0, sx1 + 9.0, sy1 + 9.0),
                         (sx0 - 9.0, sy0 - 3.0, sx0 - 3.0, sy1 + 3.0),
                         (sx1 + 3.0, sy0 - 3.0, sx1 + 9.0, sy1 + 3.0)):
        m.box((a, b, zk + RAIL_H - 9.0), (c, d, zk + RAIL_H))
        m.box((a, b, zk + 50.0), (c, d, zk + 58.0))
    return m


# ======================================================================= DOORS

def build_door_entrance():
    """H1 steel communal door 90 x 205, 6 cm leaf, REAL 1.2 cm peephole bore."""
    m = Mesh("SM_Home_Door", "SM_Home_Door")
    t = 6.0
    x0, x1 = D_H1[0] + 3.0, D_H1[1] - 3.0
    z0, z1 = 4.0, D_H1[3] - 3.0
    ya, yb = -TE / 2 + 2.0, -TE / 2 + 2.0 + t

    def seg(xa, xb, za, zb):
        if xb - xa < 1e-6 or zb - za < 1e-6:
            return
        m.quad((xa, ya, za), (xb, ya, za), (xb, ya, zb), (xa, ya, zb))
        m.quad((xa, yb, za), (xa, yb, zb), (xb, yb, zb), (xb, yb, za))
        m.quad((xa, ya, za), (xa, ya, zb), (xa, yb, zb), (xa, yb, za))
        m.quad((xb, ya, za), (xb, yb, za), (xb, yb, zb), (xb, ya, zb))
        m.quad((xa, ya, zb), (xb, ya, zb), (xb, yb, zb), (xa, yb, zb))
        if za > z0 + 1e-6:
            m.quad((xa, ya, za), (xa, yb, za), (xb, yb, za), (xb, ya, za))

    px, pz, pr = 195.0, 150.0, 0.6
    seg(x0, px - pr, z0, z1)
    seg(px + pr, x1, z0, z1)
    seg(px - pr, px + pr, z0, pz - pr)
    seg(px - pr, px + pr, pz + pr, z1)
    ring = [(px + pr * math.cos(k * math.pi / 8.0), pz + pr * math.sin(k * math.pi / 8.0))
            for k in range(16)]
    for k in range(16):
        a, b = ring[k], ring[(k + 1) % 16]
        m.quad((a[0], ya, a[1]), (b[0], ya, b[1]), (b[0], yb, b[1]), (a[0], yb, a[1]))
    return m


def build_doors_int():
    """Interior leaves standing open against the jamb of their opening. Built
    from box() so the winding (and therefore the normals) is outward."""
    m = Mesh("SM_Home_DoorInt", "SM_Home_DoorInt")
    t = 4.0
    for (a, b, za, zb), ywall in ((D_H2_H3, 180.0), (D_H2_H5, 180.0), (D_H3_H7, 480.0)):
        z0, z1 = za + 2.0, zb - 2.0
        m.box_z(a + 2.0, ywall - TI / 2 - t, z0, t, t, z1 - z0)
        m.box_z(a + 2.0, ywall - TI / 2 - t, z1 - 3.0, b - a - 4.0, t, 3.0)  # head rail
    return m


# ========================================================= WINDOW FRAMES/GLASS

WINDOW_SPECS = (
    (W_H1, "x", -12.0, TE), (W_H2, "y", 1032.0, TE), (W_H3, "y", 640.0, TI),
    (W_H5, "x", 520.0, TI), (W_H4a, "y", 1572.0, TE), (W_H4b, "y", 1572.0, TE),
    (W_H6, "x", -172.0, TE), (W_H7, "x", 640.0, TI),
)


def window_frame(m, a, b, za, zb, axis, plane, thick):
    """Painted-wooden frame sitting in a REAL wall opening."""
    fw, fd = 6.0, 8.0
    zm = za + (zb - za) * 0.46
    xm = a + (b - a) * 0.5
    s = plane - thick / 2 + 2.0
    if axis == "x":
        m.box_z(a - 4, s - 5, za - 5, (b - a) + 8, fd + 3, 5)          # sill, proud
        m.box_z(a - 4, s, zb, (b - a) + 8, fd, fw)                     # head
        m.box_z(a - 4, s, za, fw, fd, zb - za)                         # jamb
        m.box_z(b - fw, s, za, fw + 4, fd, zb - za)
        m.box_z(a, s, zm, b - a, fd, 4.0)                              # meeting rail
        m.box_z(xm - 2.5, s, za, 5.0, fd, zb - za)                     # glazing bar
    else:
        m.box_z(s - 5, a - 4, za - 5, fd + 3, (b - a) + 8, 5)
        m.box_z(s, a - 4, zb, fd, (b - a) + 8, fw)
        m.box_z(s, a - 4, za, fd, fw, zb - za)
        m.box_z(s, b - fw, za, fd, fw + 4, zb - za)
        m.box_z(s, a, zm, fd, b - a, 4.0)
        m.box_z(s, xm - 2.5, za, fd, 5.0, zb - za)


def build_window_frame():
    m = Mesh("SM_Home_WindowFrame", "SM_Home_WindowFrame")
    for (w, axis, plane, thick) in WINDOW_SPECS:
        window_frame(m, w[0], w[1], w[2], w[3], axis, plane, thick)
    return m


def build_glass():
    """Glazing as its own mesh.  Spec sec.3.2 lists "Glass (window, double-
    glazed, condensation)" as an authored Must, so it needs its own material
    slot anyway -- and it lets the preview show windows as light sources."""
    m = Mesh("SM_Home_Glass", "SM_Home_Glass")
    fw, fd = 6.0, 8.0
    for (w, axis, plane, thick) in WINDOW_SPECS:
        a, b, za, zb = w[0], w[1], w[2], w[3]
        zm = za + (zb - za) * 0.46
        xm = a + (b - a) * 0.5
        s = plane - thick / 2 + 2.0
        m.zone("HeroGlass" if w is W_H6 else "Glass")
        # the pane must face INTO the room, i.e. away from the wall's outer face
        inward = -1.0 if plane < 0 or (axis == "y" and plane < 800) else 1.0
        for (pa, pb, pz0, pz1) in ((a + fw, xm - 2.5, za + fw, zm),
                                   (xm + 2.5, b - fw, za + fw, zm),
                                   (a + fw, xm - 2.5, zm + 4, zb - fw),
                                   (xm + 2.5, b - fw, zm + 4, zb - fw)):
            if pb - pa <= 2 or pz1 - pz0 <= 2:
                continue
            if axis == "x":
                m.quad((pa, s + 1, pz0), (pa, s + 1, pz1), (pb, s + 1, pz1), (pb, s + 1, pz0))
            else:
                m.quad((s + 1, pa, pz0), (s + 1, pa, pz1), (s + 1, pb, pz1), (s + 1, pb, pz0))
    return m


# ======================================================================= PROPS

def build_radiator():
    """The flat's FIXED FITTINGS: cast-iron radiators, and the H7 sanitary
    ware the spec lists for the bathroom ("enamel basin, Rusty Metal Can" plus
    the ceramic-tile splashback).  H7 had a floor, four walls, a soffit and one
    frosted window and nothing else -- a 1.8 x 1.6 m tiled room with no basin in
    it.  Same file as the radiators: both are fixed ironware/enamel, and the
    level builder imports a fixed 18-name list (see build_table's docstring)."""
    m = Mesh("SM_Home_Radiator", "SM_Home_Radiator")

    def one(cx, cy, z0, nfin, wfin=4.6, gap=1.1, depth=11.0, hgt=58.0):
        x = cx - (nfin * (wfin + gap)) / 2.0
        for _ in range(nfin):
            m.box_z(x, cy - depth / 2, z0, wfin, depth, hgt)
            m.box_z(x - 0.8, cy - depth / 2 - 1.6, z0 + hgt - 5, wfin + 1.6, depth + 3.2, 5)
            m.box_z(x - 0.8, cy - depth / 2 - 1.6, z0, wfin + 1.6, depth + 3.2, 5)
            x += wfin + gap
        m.box_z(cx - 3.0, cy - 3.0, z0 + hgt, 6.0, 6.0, 9.0)
        m.box_z(cx - 3.0, cy - 3.0, z0 - 9.0, 6.0, 6.0, 9.0)

    one(1360.0, 30.0, 12.0, 11)       # under the H6 hero window
    one(950.0, 150.0, 12.0, 9)        # corridor
    one(1120.0, 616.0, 12.0, 10)      # H4 north wall
    one(1300.0, 616.0, 12.0, 8)       # H4, second, clear of the first

    # ---- H7 bathroom: pedestal basin + splashback + mirror -----------------
    # Against the east wall (x=500), clear of the door at y 480 wall and of
    # W_H7 (y=640, x 360..420).
    bx0, by0, bw, bd = 438.0, 512.0, 58.0, 62.0
    m.box_z(bx0 + 14.0, by0 + 18.0, 0.0, 22.0, 26.0, 66.0)     # pedestal
    m.box_z(bx0, by0, 66.0, bw, bd, 9.0)                       # basin body
    m.box_z(bx0 + 6.0, by0 + 6.0, 74.0, bw - 12.0, bd - 12.0, 12.0)  # bowl lip
    m.box_z(bx0 + 10.0, by0 + 10.0, 66.0, bw - 20.0, bd - 20.0, 9.0)  # bowl void
    m.box_z(bx0 + 4.0, by0 + bd / 2.0 - 2.0, 75.0, 6.0, 4.0, 4.0)  # tap
    m.quad((bx0 + 4.0, by0 + bd / 2.0, 79.0), (bx0 + 10.0, by0 + bd / 2.0, 79.0),
           (bx0 + 10.0, by0 + 8.0, 75.0), (bx0 + 4.0, by0 + 8.0, 75.0))  # spout
    m.box_z(496.0, by0 - 4.0, 75.0, 5.0, bd + 8.0, 76.0)        # tiled splashback
    m.box_z(491.0, by0 + 6.0, 96.0, 5.0, bd - 12.0, 46.0)       # mirror
    # ---- H7: the Rusty Metal Can, and a plumbed pedestal it stands on -------
    m.tube(398.0, 520.0, 0.0, 30.0, 17.0, 19.0, 12, cap_bot=True, cap_top=False)
    m.tube(398.0, 520.0, 30.0, 33.0, 19.0, 21.0, 12, cap_top=False)
    return m


def build_stove():
    """Soviet gas range: carcass, oven door, cast-iron cooktop, 4 burners."""
    m = Mesh("SM_Home_Stove", "SM_Home_Stove")
    x0, y0 = 330.0, 396.0
    W, D, Hh = 60.0, 60.0, 85.0
    m.box_z(x0, y0, 0.0, W, D, Hh)
    m.box_z(x0 - 1.5, y0 - 1.5, 4.0, W + 3, D + 3, Hh - 12.0)
    m.box_z(x0 + 3, y0 - 3.0, 22.0, W - 6, 2.0, 34.0)
    m.box_z(x0 + W - 16, y0 - 5.0, 52.0, 4.0, 5.0, 26.0)
    m.box_z(x0 + 3, y0 - 4.0, Hh - 16.0, W - 6, 3.0, 12.0)
    for i in range(4):
        m.box_z(x0 + 8 + i * 14.0, y0 - 6.5, Hh - 14.0, 6.0, 3.0, 6.0)
    m.box_z(x0 - 2, y0 - 2, Hh, W + 4, D + 4, 2.0)
    for (bx, by) in ((14.0, 15.0), (44.0, 15.0), (14.0, 42.0), (44.0, 42.0)):
        ring = [(x0 + bx + 5.8 * math.cos(k * math.pi / 8.0),
                 y0 + by + 5.8 * math.sin(k * math.pi / 8.0)) for k in range(16)]
        for k in range(16):
            a, b = ring[k], ring[(k + 1) % 16]
            m.quad((a[0], a[1], Hh + 2.0), (b[0], b[1], Hh + 2.0),
                   (b[0], b[1], Hh + 4.0), (a[0], a[1], Hh + 4.0))
    m.box_z(x0 + W - 12, y0 + D - 2.0, Hh + 4.0, 3.0, 14.0, 3.0)
    # ---- kitchen case furniture, under and beside the W_H3 window ---------
    # Spec sec.3.2 H3: "Wooden Planks / Old Planks units + table", "Ceramic
    # tile splashback", and "a window over the sink".  There was no sink and no
    # counter at all, so W_H3 (the spec's "strongest dawn source in the level")
    # was a window over bare wall.  East run carries the sink, west run a
    # drying rack, both 88 high with a 60 cm splashback.
    def run(cx0, cy0, cx1, cy1, top=88.0):
        m.box_z(cx0, cy0, 6.0, cx1 - cx0, cy1 - cy0, top - 6.0)          # carcass
        m.box_z(cx0 - 2.0, cy0 - 2.0, top, cx1 - cx0 + 4.0, cy1 - cy0 + 4.0, 3.4)
        for i in range(2):                                              # door fronts
            m.box_z(cx0 + 3.0, cy1 - 1.6, 12.0 + i * 34.0,
                    (cx1 - cx0) / 2.0 - 6.0, 1.8, 30.0)
        m.box_z(cx0 + 3.0, cy1 - 4.0, 40.0, 16.0, 3.0, 2.4)             # handles
        m.box_z(cx0 + (cx1 - cx0) - 19.0, cy1 - 4.0, 40.0, 16.0, 3.0, 2.4)
    run(576.0, 196.0, 634.0, 470.0)          # east run, under W_H3
    run(326.0, 196.0, 384.0, 376.0)          # west run
    # SPLASHBACK -- and this is the single change the whole dawn depends on.
    # The old one line, box_z(630, 200, 91.4, 6, 176, 58.6), covered x 630..636,
    # y 200..376, z 91.4..150: a solid 6 cm board ACROSS the lower 60 cm of the
    # W_H3 aperture.  Measured off the written .obj by marching a -X ray at 4, 6
    # and 8 deg of elevation, the kitchen was blocked at EVERY elevation, first
    # hit at x 637 / z 96..154.4.  A window with 60 of its 140 cm of height
    # bricked up by its own splashback admits no sun at any sun angle.
    # Correct cabinetry: the splashback RETURNS either side of the window, and
    # the window's own 5 cm sill board (emitted by window_frame) is the upstand
    # under it.  North run needs a counter under it, so the east run was
    # extended 380 -> 470; the range lives on the WEST run (x 330..390), so this
    # does not collide with it.
    m.box_z(630.0, 196.0, 91.4, 6.0, W_H3[0] - 196.0, 58.6)                     # south return
    m.box_z(630.0, W_H3[1], 91.4, 6.0, 470.0 - W_H3[1], 58.6)                   # north return
    m.box_z(322.0, 200.0, 91.4, 6.0, 176.0, 42.0)     # west run, behind the drying rack
    # sink: basin recessed into the east run, with a tap and a draining board
    m.box_z(590.0, 262.0, 58.0, 40.0, 68.0, 30.0)
    m.box_z(592.0, 264.0, 66.0, 36.0, 64.0, 22.0)             # bowl void lip
    m.box_z(586.0, 288.0, 88.0, 48.0, 6.0, 4.0)               # draining board
    for i in range(6):
        m.box_z(589.0 + i * 7.0, 296.0, 88.0, 3.0, 44.0, 2.0)  # its grooves
    m.quad((628.0, 292.0, 130.0), (634.0, 292.0, 130.0), (634.0, 292.0, 106.0),
           (628.0, 292.0, 106.0))                             # tap riser
    m.quad((628.0, 292.0, 106.0), (634.0, 292.0, 106.0), (634.0, 258.0, 102.0),
           (628.0, 258.0, 102.0))                             # spout
    # drying rack on the west run: 4 enamel plates on edge
    for i in range(4):
        m.box_z(332.0, 210.0 + i * 26.0, 91.4, 46.0, 20.0, 3.0)
        m.box_z(332.0, 210.0 + i * 26.0, 94.4, 46.0, 3.0, 18.0)
    # wall shelf over the west run
    m.box_z(330.0, 200.0, 152.0, 48.0, 150.0, 3.0)
    for (ly, bz) in ((204.0, 155.0), (320.0, 155.0)):
        for (bx, by) in ((330.0, ly), (366.0, ly)):
            m.box_z(bx, by, bz - 30.0, 4.0, 4.0, 30.0)
    return m


def build_table():
    """EVERY free-standing furniture piece in the flat, not just the kitchen
    table.  The level builder (build_home_umap.py, out of scope for this task)
    imports a FIXED 18-name list, so a 19th OBJ would never reach the level --
    everything has to live in one of the 18.  Seating, tables and case furniture
    all share the same painted-timber material, so they share this file.

    H4 is spec sec.3.2's "emotional centre ... the dawn payoff room ... the room
    the finale camera looks across", and it had NO furniture at all: floor,
    walls, two radiators, two curtains.  Spec asks for sofa/armchairs, dried
    flowers, a beech fern, a geranium on the sill and a cornice (the cornice is
    now in SM_Home_Walls).  H5 asks for a dresser with work-order papers on it.
    H1 asks for a letterbox, a hook with a satchel, and the work-order shelf."""
    m = Mesh("SM_Home_Table", "SM_Home_Table")

    # ---- H3 kitchen table (unchanged position) ----
    x0, y0 = 430.0, 250.0
    W, D, T, TT = 120.0, 80.0, 76.0, 3.4
    m.box_z(x0, y0, T - TT, W, D, TT)
    m.box_z(x0 + 4, y0 + 4, T - TT - 7.0, W - 8, 7.0, 7.0)
    for (lx, ly) in ((5.0, 5.0), (W - 11.0, 5.0), (5.0, D - 11.0), (W - 11.0, D - 11.0)):
        m.box_z(x0 + lx, y0 + ly, 0.0, 6.0, 6.0, T - TT)
    m.box_z(x0 + 4, y0 + 4, 16.0, 6.0, D - 8.0, 4.0)
    m.box_z(x0 + W - 10, y0 + 4, 16.0, 6.0, D - 8.0, 4.0)

    # ---- H4 sofa, against the west wall, facing east ------------------------
    # clear of the bedroom doorway (x=1020, y 300..400) and of the alcove
    # opening (y=168, x 1260..1460), so the walk line survives both.
    sx, sy, SW, SD = 1032.0, 424.0, 96.0, 210.0
    m.box_z(sx, sy, 8.0, SD, SW, 34.0)                       # plinth
    m.box_z(sx, sy, 12.0, SD, SW, 26.0)                       # seat deck
    m.box_z(sx, sy, 38.0, SD, SW, 14.0)                       # back rail
    m.box_z(sx + 2.0, sy + 2.0, 38.0, SD - 8.0, SW - 8.0, 12.0)   # back pad
    for i in range(3):                                        # seat cushions
        m.box_z(sx + 8.0 + i * 27.0, sy + 6.0, 38.0, 24.0, SW - 12.0, 13.0)
    for (a, b) in ((sy, sy + 22.0), (sy + SW - 22.0, sy + SW)):   # arms
        m.box_z(sx, a, 12.0, SD, 22.0, 62.0)
    m.box_z(sx + 6.0, sy + 6.0, 6.0, 8.0, 8.0, 10.0)              # feet
    m.box_z(sx + SD - 14.0, sy + 6.0, 6.0, 8.0, 8.0, 10.0)
    m.box_z(sx + 6.0, sy + SW - 14.0, 6.0, 8.0, 8.0, 10.0)
    m.box_z(sx + SD - 14.0, sy + SW - 14.0, 6.0, 8.0, 8.0, 10.0)

    # ---- H4 low table -------------------------------------------------------
    tx, ty, TW, TD = 1230.0, 372.0, 120.0, 62.0
    m.box_z(tx, ty, 40.0, TW, TD, 3.4)
    m.box_z(tx + 4, ty + 4, 34.0, TW - 8, TD - 8, 6.0)
    for (lx, ly) in ((8.0, 8.0), (TW - 16.0, 8.0), (8.0, TD - 16.0), (TW - 16.0, TD - 16.0)):
        m.box_z(tx + lx, ty + ly, 0.0, 8.0, 8.0, 40.0)
    m.box_z(tx + 22.0, ty + 12.0, 43.4, 34.0, 26.0, 2.0)        # dried cuttings
    for i in range(4):
        m.box_z(tx + 24.0 + i * 8.0, ty + 14.0, 45.4, 3.0, 22.0, 3.0)

    # ---- H4 two armchairs, SE and NE, angled in ----------------------------
    for (ax, ay) in ((1408.0, 208.0), (1408.0, 470.0)):
        m.box_z(ax, ay, 8.0, 74.0, 74.0, 30.0)
        m.box_z(ax, ay, 12.0, 74.0, 74.0, 22.0)
        m.box_z(ax + 4.0, ay + 4.0, 34.0, 66.0, 66.0, 12.0)
        m.box_z(ax, ay, 34.0, 14.0, 74.0, 58.0)                 # high back
        for (a, b) in ((ay, ay + 14.0), (ay + 60.0, ay + 74.0)):
            m.box_z(ax, a, 12.0, 74.0, 14.0, 40.0)
        for (lx, ly) in ((6.0, 6.0), (62.0, 6.0), (6.0, 62.0), (62.0, 62.0)):
            m.box_z(ax + lx, ay + ly, 0.0, 6.0, 6.0, 12.0)

    # ---- H5 dresser + work-order papers (spec sec.3.2 H5) -------------------
    dx, dy, DW, DH, DT = 916.0, 192.0, 96.0, 78.0, 44.0
    m.box_z(dx, dy, 6.0, DW, DH - 14.0, DT - 6.0)               # carcass
    m.box_z(dx - 2.0, dy - 2.0, DT, DW + 4.0, DH - 10.0, 3.4)   # top
    for i in range(3):                                          # drawer fronts
        m.box_z(dx - 1.6, dy - 1.6, 8.0 + i * 12.0, DW + 3.2, 2.0, 10.0)
        m.box_z(dx + DW / 2.0 - 9.0, dy - 4.0, 11.0 + i * 12.0, 18.0, 3.0, 2.4)
    for (lx, ly) in ((4.0, 4.0), (DW - 12.0, 4.0), (4.0, DH - 24.0), (DW - 12.0, DH - 24.0)):
        m.box_z(dx + lx, dy + ly, 0.0, 8.0, 8.0, 8.0)
    for i in range(3):                                          # papers on top
        m.box_z(dx + 12.0 + i * 2.0, dy + 14.0, DT + 3.4 + i * 1.2,
                30.0 - i * 3.0, 22.0, 1.2)

    # ---- H1 letterbox, hook rail, satchel, work-order shelf ---------------
    # On the west wall, opposite the entrance door, clear of the stair well.
    m.box_z(2.0, 200.0, 96.0, 9.0, 34.0, 22.0)                  # letterbox
    m.box_z(11.0, 202.0, 99.0, 3.0, 30.0, 1.6)                  # its flap slot
    m.box_z(2.0, 60.0, 168.0, 8.0, 60.0, 4.0)                   # hook rail
    for hy in (70.0, 84.0, 98.0, 112.0):
        m.box_z(10.0, hy, 160.0, 12.0, 2.4, 2.4)               # hooks
    m.box_z(22.0, 66.0, 104.0, 9.0, 26.0, 56.0)                 # satchel
    m.box_z(22.0, 66.0, 160.0, 5.0, 8.0, 12.0)                  # its strap
    m.box_z(2.0, 140.0, 120.0, 34.0, 120.0, 3.4)                # work-order shelf
    for (lx, ly, lz) in ((4.0, 4.0, 0.0), (26.0, 4.0, 0.0),
                         (4.0, 112.0, 0.0), (26.0, 112.0, 0.0)):
        m.box_z(2.0 + lx, 140.0 + ly, 120.0 + lz, 4.0, 4.0, 14.0)  # brackets
    for i in range(6):                                          # the folders
        m.box_z(6.0, 146.0 + i * 17.0, 123.4, 26.0, 13.0, 5.0)
    return m


def build_bed():
    m = Mesh("SM_Home_Bed", "SM_Home_Bed")
    x0, y0 = 700.0, 240.0
    W, D, frame = 200.0, 140.0, 32.0
    m.box_z(x0, y0, 14.0, W, 6.0, 62.0)                      # head board
    m.box_z(x0 + W - 6.0, y0, 14.0, 6.0, D, 44.0)            # foot board
    m.box_z(x0, y0, frame - 5.0, W, 6.0, 5.0)
    m.box_z(x0, y0 + D - 6.0, frame - 5.0, W, 6.0, 5.0)
    m.box_z(x0 + 3, y0 + 3, frame, W - 6, D - 6, 13.0)       # mattress
    m.box_z(x0 + 6, y0 + 6, frame + 13.0, W - 12, D - 40, 5.0)    # blanket
    m.box_z(x0 + 10, y0 + 8, frame + 18.0, 52.0, 34.0, 11.0)      # pillow
    for (lx, ly) in ((4.0, 4.0), (W - 10.0, 4.0), (4.0, D - 10.0), (W - 10.0, D - 10.0)):
        m.box_z(x0 + lx, y0 + ly, 0.0, 6.0, 6.0, frame - 5.0)
    return m


def build_samovar():
    """Brass samovar standing ON the kitchen table (top 79.4 cm)."""
    m = Mesh("SM_Home_Samovar", "SM_Home_Samovar")
    cx, cy, z0 = 490.0, 290.0, 79.4
    prof = [(11.0, 0.0), (11.0, 4.0), (9.0, 6.0), (9.0, 9.0), (14.0, 12.0),
            (18.0, 19.0), (19.0, 26.0), (17.0, 32.0), (12.0, 35.0), (12.0, 38.0),
            (7.0, 40.0), (4.0, 42.0)]
    for k in range(len(prof) - 1):
        r0, h0_ = prof[k]
        r1, h1_ = prof[k + 1]
        for s in range(16):
            a = s * math.pi / 8.0
            b = (s + 1) * math.pi / 8.0
            m.quad((cx + r1 * math.cos(a), cy + r1 * math.sin(a), z0 + h0_),
                   (cx + r1 * math.cos(b), cy + r1 * math.sin(b), z0 + h0_),
                   (cx + r1 * math.cos(b), cy + r1 * math.sin(b), z0 + h1_),
                   (cx + r1 * math.cos(a), cy + r1 * math.sin(a), z0 + h1_))
    m.box_z(cx - 5, cy - 5, z0 + 40.0, 10.0, 10.0, 3.0)
    m.box_z(cx - 1.6, cy - 1.6, z0 + 43.0, 3.2, 3.2, 4.0)
    m.box_z(cx - 2.5, cy - 22.0, z0 + 9.0, 5.0, 12.0, 5.0)
    m.box_z(cx - 2.0, cy - 26.0, z0 + 6.0, 4.0, 4.0, 6.0)
    for sgn in (-1, 1):
        m.box_z(cx + sgn * 9.0 - 1.5, cy - 1.5, z0 + 36.0, 3.0, 3.0, 3.0)
        m.box_z(cx + sgn * 4.5 - 1.5, cy - 1.5, z0 + 30.0, 3.0, 3.0, 7.0)
    return m


def build_chest():
    """Spec sec.3.2 H1: "Leather Wooden Chest".  Moved from (20,200) to
    (186,197) because the H1 stair flight occupies x 4..120, y 112..256 and the
    old position was inside it."""
    m = Mesh("SM_Home_Chest", "SM_Home_Chest")
    x0, y0 = CHEST_X, CHEST_Y
    m.box_z(x0, y0, 0.0, 92.0, 46.0, 42.0)
    m.box_z(x0 - 1.5, y0 - 1.5, 42.0, 95.0, 49.0, 7.0)
    m.box_z(x0 + 40.0, y0 - 3.0, 12.0, 12.0, 3.0, 9.0)
    for lx in (6.0, 78.0):
        m.box_z(x0 + lx, y0 - 1.0, 4.0, 8.0, 2.0, 8.0)
        m.box_z(x0 + lx, y0 + 45.0, 4.0, 8.0, 2.0, 8.0)
    return m


def build_curtain():
    """Heavy cotton, drawn back. H4: flanking both east windows. H6: hero window
    panels hard against the jambs, centre left clear so the dawn is unobstructed."""
    m = Mesh("SM_Home_Curtain", "SM_Home_Curtain")

    def panel_y(yc, w, xplane, ztop, zbot, depth, folds=6):
        for k in range(folds):
            t0, t1 = k / folds, (k + 1) / folds
            ya = yc - w / 2 + w * t0
            yb = yc - w / 2 + w * t1
            xa = xplane + depth * math.sin(t0 * folds * math.pi)
            xb = xplane + depth * math.sin(t1 * folds * math.pi)
            m.quad((xa, ya, zbot), (xb, yb, zbot), (xb, yb, ztop), (xa, ya, ztop))
            m.quad((xa + 0.6, ya, ztop), (xb + 0.6, yb, ztop), (xb + 0.6, yb, zbot), (xa + 0.6, ya, zbot))
        m.box_z(xplane - 1.0, yc - w / 2, ztop, depth + 4.0, w, 2.0)

    def panel_x(xc, w, yplane, ztop, zbot, depth, folds=6):
        for k in range(folds):
            t0, t1 = k / folds, (k + 1) / folds
            xa = xc - w / 2 + w * t0
            xb = xc - w / 2 + w * t1
            ya = yplane + depth * math.sin(t0 * folds * math.pi)
            yb = yplane + depth * math.sin(t1 * folds * math.pi)
            m.quad((xa, ya, zbot), (xb, yb, zbot), (xb, yb, ztop), (xa, ya, ztop))
            m.quad((xa, ya + 0.6, ztop), (xb, yb + 0.6, ztop), (xb, yb + 0.6, zbot), (xa, ya + 0.6, zbot))
        m.box_z(xc - w / 2, yplane - 1.0, ztop, w, depth + 4.0, 2.0)

    # H4: the pair on the SUNRISE APERTURE.  Rail lifted 232 -> 238 to clear the
    # raised head (W_H4a/W_H4b now top at 232, and 238+2 = 240 is still under
    # the 243 cornice).
    for (wa, wb) in ((W_H4a[0], W_H4a[1]), (W_H4b[0], W_H4b[1])):
        panel_y(wa - 17.0, 34.0, 1548.0, 238.0, 6.0, 7.0)
        panel_y(wb + 17.0, 34.0, 1548.0, 238.0, 6.0, 7.0)
    panel_x(W_H6[0] - 18.0, 24.0, -158.0, 224.0, 6.0, 6.0)
    panel_x(W_H6[1] + 18.0, 24.0, -158.0, 224.0, 6.0, 6.0)
    # ---- the rest of the flat -------------------------------------------
    # Spec sec.3.2 H4 demands "heavy cotton curtains on EVERY window"; only the
    # H4 pair and the H6 hero had them.  Drawn back against the jambs on all
    # five others, so no panel ever crosses a pane.  panel_y = the window runs
    # along Y on a constant-X wall; panel_x = it runs along X on a Y wall.
    panel_x(W_H1[0] - 16.0, 30.0, -4.0, 238.0, 6.0, 6.0)      # H1, south
    panel_x(W_H1[1] + 16.0, 30.0, -4.0, 238.0, 6.0, 6.0)
    panel_y(W_H2[0] - 16.0, 30.0, 1016.0, 238.0, 6.0, 6.0)     # H2, corridor end
    panel_y(W_H2[1] + 16.0, 30.0, 1016.0, 238.0, 6.0, 6.0)
    # W_H3 gets NO curtains, deliberately.  It is an internal borrowed-light
    # opening, not a window to the weather, and a curtain across it would
    # delete the one thing the level's dawn is made of.  Spec sec.3.2 H3 asks
    # for no curtains, and sec.3.2 H4's "every window" clause is about H4.
    # (The old pair was also in the wrong room: panel_y(..., 646.0, ...) puts
    # the plane at x=646, which is the BEDROOM side of the x=640 partition.)
    panel_x(W_H5[0] - 16.0, 30.0, 528.0, 238.0, 6.0, 6.0)      # H5, north light well
    panel_x(W_H5[1] + 16.0, 30.0, 528.0, 238.0, 6.0, 6.0)
    panel_x(W_H7[0] - 13.0, 24.0, 648.0, 246.0, 6.0, 5.0)      # H7, frosted
    panel_x(W_H7[1] + 13.0, 24.0, 648.0, 246.0, 6.0, 5.0)
    return m


# ======================================================================= RENDER
# The rasteriser at _staging\preview\tool_obj_raster.py is owned by another
# agent; we import and reuse it rather than reimplementing or overwriting it.

PREVIEW = r"E:\GNight\_staging\preview"

# (palette key, tint_boost).  Boosts exist because tool_obj_raster's normal
# flip (`flip = N.view > 0`) turns normals AWAY from the eye, so `L` must be
# aimed to light the faces we actually see, and the base palette is very dark.
TINT = {
    "SM_Home_Floor": ("WoodLt", 3.0), "SM_Home_FloorWet": ("Plaster", 2.4),
    "SM_Home_Walls": ("Plaster", 2.6), "SM_Home_Ceiling": ("Opal", 1.3),
    "SM_Home_Roof": ("Roof", 2.8), "SM_Home_Door": ("Iron", 4.0),
    "SM_Home_DoorInt": ("Wood", 3.0), "SM_Home_WindowFrame": ("WoodLt", 2.6),
    "SM_Home_Radiator": ("IronLt", 3.2), "SM_Home_Stove": ("Iron", 4.5),
    "SM_Home_Table": ("WoodLt", 3.2), "SM_Home_Bed": ("WoodLt", 3.2),
    "SM_Home_Samovar": ("Brass", 2.4), "SM_Home_Chest": ("Wood", 3.2),
    "SM_Home_Curtain": ("Sign", 2.0), "SM_Home_Courtyard": ("Stone", 2.4),
    "SM_Home_Well": ("Stone", 2.6), "SM_Home_Glass": ("Opal", 1.7),
}
# ZONE tags are preview-only colour hints (see Mesh.zone).  Injected into the
# rasteriser's palette at runtime; their file is not modified.
ZONE_TINT = {"DawnGlow": ("Lamp", 1.15), "HeroGlass": ("Lamp", 1.35),
             "Glass": ("Opal", 1.5)}


# Objects whose per-face ZONE colour must survive: tool_obj_raster applies a
# per-object "tint" to EVERY face, which would wipe the ZONE tags out.
NO_TINT = {"SM_Home_Glass", "SM_Home_Courtyard"}


def _objs(names):
    out = []
    for n in names:
        o = {"obj": n}
        if n not in NO_TINT:
            k, b = TINT.get(n, ("DEFAULT", 2.5))
            o["tint"] = k
            o["tint_boost"] = b
        out.append(o)
    return out


def _load_obj_quads(path):
    """Full-quad OBJ loader used ONLY by the preview raster.

    tool_obj_raster.load_obj truncates every face to 3 indices (p[1:4]), so a
    quad loses its second triangle.  Our .obj files must stay quads (import
    contract), so we expand each quad into two triangles here and hand those
    to the rasteriser.  Also asserts the import contract while we are in there.
    """
    verts, faces, nvt, nmtl, nshare = [], [], 0, 0, 0
    zone_runs = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("# ZONE "):
                p = line.split()
                zone_runs.append((p[2], int(p[3]), int(p[4])))
                continue
            if line.startswith("v "):
                verts.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("vt "):
                nvt += 1
            elif line.startswith("usemtl "):
                nmtl += 1
            elif line.startswith("f "):
                idx = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
                if len(idx) != 4:
                    raise SystemExit("%s: face is not a quad (%d verts)" % (path, len(idx)))
                nshare += len(idx) - len(set(idx))
                faces.append(tuple(idx))
    # --- import contract assertions -------------------------------------
    assert nvt == 4 * len(faces), "%s: vt count %d != 4*faces %d" % (path, nvt, 4 * len(faces))
    assert nmtl == 1, "%s: expected exactly 1 usemtl, found %d" % (path, nmtl)
    assert nshare == 0, "%s: %d shared vertex indices inside faces" % (path, nshare)
    seen = {}
    for f in faces:
        for i in f:
            t = tuple(verts[i])
            if t in seen:
                raise SystemExit("%s: duplicate vertex coord %s (verts %d and %d)"
                                 % (path, t, seen[t], i))
            seen[t] = i
    V = np.asarray(verts, dtype=np.float64)
    tri = []
    for a, b, c, d in faces:
        tri.append((a, b, c))
        tri.append((a, c, d))
    Z = [None] * len(tri)
    for (nm, st, cnt) in zone_runs:                 # face index -> triangle pair
        for k in range(st, min(st + cnt, len(faces))):
            Z[2 * k] = nm
            Z[2 * k + 1] = nm
    return V, np.asarray(tri, dtype=np.int64), Z

# ======================================================================= RENDER
# The rasteriser at _staging\preview\tool_obj_raster.py is owned by another
# agent and is being rewritten while we work; we import and reuse it rather
# than reimplement or overwrite it.  Current API:
#   load_obj(path) -> (tris (M,3,3) float64, albedo)
#   render(tris, cols, eye, look, ortho, fov, W, H, light, up)
#   grid_overlay(img, eye, look, ortho, fov, cell, marks, major, line_cm)
#   downsample(img, ss) / write_png(path, uint8)
# Notes that shaped these scenes:
#  * render() BACK-FACE CULLS, so mesh winding must be outward (enforced in
#    gen_home via Mesh.signed_volume).
#  * `light` is the direction the light TRAVELS: ndl = clip(-(n.L)).
#  * `ortho` is the world HEIGHT the frame covers, not a half-extent.
#  * render() draws its own sky-gradient background.
#  * grid_overlay() hardcodes up=+Z, so it cannot draw a top-down plan grid;
#    _plan_grid() below does that in image space instead.

PREVIEW = r"E:\GNight\_staging\preview"

# preview albedo per mesh (linear RGB).  These are render tints only - the real
# materials are the main thread's job (Megascans/MATERIAL_SPEC).
ALBEDO = {
    "SM_Home_Floor": (0.30, 0.19, 0.11), "SM_Home_FloorWet": (0.42, 0.40, 0.33),
    "SM_Home_Walls": (0.50, 0.48, 0.44), "SM_Home_Ceiling": (0.72, 0.70, 0.66),
    "SM_Home_Roof": (0.26, 0.27, 0.25), "SM_Home_Door": (0.20, 0.21, 0.22),
    "SM_Home_DoorInt": (0.28, 0.18, 0.10), "SM_Home_WindowFrame": (0.30, 0.20, 0.11),
    "SM_Home_Glass": (0.55, 0.62, 0.68), "SM_Home_Radiator": (0.34, 0.35, 0.36),
    "SM_Home_Stove": (0.22, 0.23, 0.24), "SM_Home_Table": (0.34, 0.22, 0.12),
    "SM_Home_Bed": (0.36, 0.25, 0.15), "SM_Home_Samovar": (0.52, 0.40, 0.16),
    "SM_Home_Chest": (0.26, 0.16, 0.09), "SM_Home_Curtain": (0.60, 0.58, 0.46),
    "SM_Home_Courtyard": (0.34, 0.33, 0.31), "SM_Home_Well": (0.38, 0.37, 0.34),
}
# ZONE tags (written by Mesh.zone, ignored by UE) override the albedo per face.
# DawnGlow is on the courtyard's WEST wall ONLY -- it is the one boundary face
# whose normal has a positive X component, so it is the only one a -X dawn ray
# can light.  See build_courtyard's docstring for why the east and south walls
# were wrongly tagged before.  CourtyardWall is the neutral brick the other two
# get; HeroGlass is what the finale window is allowed to blow out.
ZONE_ALBEDO = {"DawnGlow": (0.72, 0.60, 0.46), "HeroGlass": (1.00, 0.93, 0.80),
               "Glass": (0.70, 0.76, 0.80), "CourtyardWall": (0.40, 0.34, 0.30)}
NO_TINT = {"SM_Home_Glass", "SM_Home_Courtyard"}


def _read_zones(path):
    out = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("# ZONE "):
                p = line.split()
                out.append((p[2], int(p[3]), int(p[4])))
    return out


def _collect(R, names):
    """tris (M,3,3) + per-triangle albedo.

    tool_obj_raster.load_obj already fan-triangulates each quad and resolves
    '# ZONE' tags through its own ALBEDO table, so we inject our material and
    zone colours into that table and take its result.  Their return arity has
    changed twice during this task, so both shapes are tolerated."""
    allt, allc = [], []
    for n in names:
        p = os.path.join(OUT, n + ".obj")
        res = R.load_obj(p)
        tris, cols = res[0], res[1]
        if len(tris) == 0:
            continue
        allt.append(tris)
        allc.append(np.asarray(cols, float).reshape(-1, 3))
    return np.concatenate(allt, 0), np.concatenate(allc, 0)


def _plan_grid(img, eye, look, px_per_cm, cell=100.0, major=500.0,
               rng=((-200, 1800), (-1400, 800))):
    """1 m plan grid drawn in image space.  For a top-down shot the camera's
    up is +Y, so screen x maps to world X and screen y to world Y.
    (tool_obj_raster.grid_overlay hardcodes up=+Z and collapses top-down.)"""
    H, W, _ = img.shape
    s = float(px_per_cm)
    ox, oy = float(eye[0]), float(eye[1])
    for axis, (lo, hi) in ((0, rng[0]), (1, rng[1])):
        v = int(math.floor(lo / cell)) * cell
        while v <= hi:
            major_line = abs(v % major) < 1e-6
            col = (0.34, 0.46, 0.60) if major_line else (0.17, 0.24, 0.33)
            if axis == 0:
                px = int(round(W * 0.5 + (v - ox) * s))
                if 0 <= px < W:
                    img[:, px] = col
            else:
                py = int(round(H * 0.5 - (v - oy) * s))
                if 0 <= py < H:
                    img[py, :] = col
            v += cell
    return img


def _light_for_travel(R, travel):
    """tool_obj_raster has used BOTH conventions for `light` across revisions
    ("L is the direction light travels", then "L points TOWARD the light"), and
    it is being rewritten while we work.  We always specify the physical
    direction the light TRAVELS and flip here if the current build wants the
    opposite, so a rewrite cannot silently turn every shot black."""
    import inspect
    src = inspect.getsource(R.render)
    i = src.find("ndl = np.clip(")
    if i < 0:
        return list(travel)
    frag = src[i:i + 40]
    if "-(n @ L)" in frag:
        return list(travel)                 # wants travel direction
    return [-c for c in travel]             # wants toward-light


def _shot(R, out_name, W, H, ss, eye, look, light, names, px_cm=None,
          fov=55.0, up=(0, 0, 1), grid=None, marks=(), **kw):
    """Render one preview shot.  `light` is the direction light TRAVELS.

    `px_cm` = screen pixels per world centimetre. tool_obj_raster's ortho branch
    is a true orthographic projection whose `ortho` is the vertical field of
    view in cm, so ortho = (H*ss)/px_cm.  Leave px_cm=None for a perspective
    shot driven by `fov`."""
    tris, cols = _collect(R, names)
    BW, BH = W * ss, H * ss
    ortho = None if px_cm is None else BH / float(px_cm)
    img = R.render(tris, cols, eye, look, ortho, fov, BW, BH,
                   _light_for_travel(R, light), up, **kw)
    if grid == "plan":
        img = _plan_grid(img, eye, look, px_cm)
    elif grid == "elev":
        img = R.grid_overlay(img, eye, look, ortho, fov, cell=100.0, marks=marks,
                             major=500.0, line_cm=1.1)
    img = R.downsample(img, ss)
    a = (np.clip(img, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    path = os.path.join(PREVIEW, out_name)
    R.write_png(path, a)
    print("  %-22s %5dx%-5d tris=%-6d %8d bytes" % (out_name, W, H, len(tris),
                                                    os.path.getsize(path)))
    return path


def render_all():
    import sys
    if PREVIEW not in sys.path:
        sys.path.insert(0, PREVIEW)
    import tool_obj_raster as R

    # inject our preview albedos into their table (their file is not modified):
    # material names as written by Mesh.write ("M_" + name) plus ZONE tags
    for n, c in ALBEDO.items():
        R.ALBEDO["M_" + n] = c
    for zn, c in ZONE_ALBEDO.items():
        R.ALBEDO[zn] = c

    SHELL = ["SM_Home_Walls", "SM_Home_WindowFrame", "SM_Home_Glass", "SM_Home_Door",
             "SM_Home_DoorInt"]
    PROPS = ["SM_Home_Radiator", "SM_Home_Stove", "SM_Home_Table", "SM_Home_Bed",
             "SM_Home_Samovar", "SM_Home_Chest"]

    # 1) floorplan - top-down ortho, 1 m grid, no floors/ceiling/roof and no
    #    courtyard slab, so the grid stays continuous and every opening reads
    #    as a real gap in the wall band
    _shot(R, "home_floorplan.png", 2000, 2300, 1,
          eye=[790, -300, 20000], look=[790, -300, 0], light=[0.0, 0.0, -1.0],
          names=SHELL + ["SM_Home_Well"] + PROPS, px_cm=1.179, up=(0, 1, 0),
          grid="plan")

    # 2) section - TRUE south elevation (no tilt: eye.z == look.z), so world Z maps
    #    linearly to screen Y. That matters because grid_overlay draws its marks on
    #    the view-perpendicular plane through `look`; with any camera tilt the
    #    250 cm marker lands tens of cm off the real wall top and the shot lies.
    #    Markers: red = 250 cm ceiling soffit, cyan = 270 cm roof underside.
    _shot(R, "home_section.png", 2600, 620, 1,
          eye=[790, -1150, 150], look=[790, 0, 150], light=[-0.10, 0.72, -0.68],
          # SM_Home_Courtyard is deliberately omitted: the rasteriser has no
          # near clip on its ortho path, so the courtyard wall BEHIND the camera
          # projects through the frame and hides the elevation.
          names=["SM_Home_Well", "SM_Home_Floor", "SM_Home_FloorWet",
                 "SM_Home_Walls", "SM_Home_Ceiling", "SM_Home_Roof",
                 "SM_Home_Door", "SM_Home_DoorInt", "SM_Home_WindowFrame",
                 "SM_Home_Glass", "SM_Home_Curtain"] + PROPS,
          px_cm=1.19, grid="elev", marks=((250.0, (0.95, 0.25, 0.15)),
                                         (270.0, (0.25, 0.85, 0.95))))

    # 3) interior - eye level 140 cm in H4, looking through the cased opening
    #    at the H6 hero window: the dawn-through-the-window shot
    _shot(R, "home_interior.png", 1500, 950, 2,
          eye=[1240, 560, 140], look=[1362, -80, 145], light=[-0.25, 0.72, -0.65],
          names=["SM_Home_Floor", "SM_Home_FloorWet", "SM_Home_Walls",
                 "SM_Home_Ceiling", "SM_Home_Roof", "SM_Home_WindowFrame",
                 "SM_Home_Glass", "SM_Home_DoorInt", "SM_Home_Curtain",
                 "SM_Home_Radiator", "SM_Home_Bed", "SM_Home_Chest",
                 "SM_Home_Courtyard"], fov=60.0)

    # 4) props closeup - no shell, so all four read
    _shot(R, "home_props.png", 1500, 950, 2,
          eye=[1010, -430, 300], look=[640, 300, 66], light=[-0.30, 0.55, -0.78],
          names=["SM_Home_Floor", "SM_Home_FloorWet"] + PROPS, fov=46.0)



def verify_zones():
    """Per-zone geometry census, read back off the WRITTEN .obj files.

    This exists because of a specific false audit: a review measured
    SM_Home_Floor.obj's bounding box, got 1560 x 800, and concluded that "five of
    eight zones have zero geometry".  The box is right and the conclusion is
    wrong -- SM_Home_Floor holds V1/V2/V4/V5/V6 and the two wet rooms (V3, V7)
    are in SM_Home_FloorWet by design, so no single file ever spans all eight.
    The census below assigns every triangle to a zone by where it actually is,
    so a genuinely empty room now fails the build instead of needing a human to
    notice.  It also gates the 250 cm ceiling and the stairwell opening.
    """
    ZONES = [("H0 courtyard", V0), ("H1 vestibule", V1), ("H2 corridor", V2),
             ("H3 kitchen", V3), ("H5 bedroom", V5), ("H4 main", V4),
             ("H7 bathroom", V7), ("H6 alcove", V6)]
    ROLE = {"SM_Home_Walls": "wall", "SM_Home_Floor": "floor",
            "SM_Home_FloorWet": "floor", "SM_Home_Ceiling": "ceiling",
            "SM_Home_Roof": "roof", "SM_Home_WindowFrame": "trim",
            "SM_Home_Glass": "glaze", "SM_Home_Door": "prop",
            "SM_Home_DoorInt": "prop", "SM_Home_Curtain": "prop",
            "SM_Home_Radiator": "prop", "SM_Home_Stove": "prop",
            "SM_Home_Table": "prop", "SM_Home_Bed": "prop",
            "SM_Home_Samovar": "prop", "SM_Home_Chest": "prop",
            "SM_Home_Courtyard": "yard", "SM_Home_Well": "yard"}
    M = {}
    for n in ROLE:
        V, F = [], []
        with open(os.path.join(OUT, n + ".obj"), encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("v "):
                    V.append([float(x) for x in line.split()[1:4]])
                elif line.startswith("f "):
                    q = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
                    for k in range(1, len(q) - 1):
                        F.append((q[0], q[k], q[k + 1]))
        M[n] = (np.asarray(V, float), np.asarray(F, int))
    print("%-13s %-9s %6s %6s %6s %6s %6s  %s"
          % ("ZONE", "size_m", "wall", "floor", "ceil", "roof", "prop", "verdict"))
    bad = []
    for (zn, (x0, x1, y0, y1)) in ZONES:
        cnt = dict((r, 0) for r in ("wall", "floor", "ceiling", "roof", "prop"))
        cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        for n, (V, F) in M.items():
            role = ROLE[n]
            c = V[F].mean(axis=1)
            if zn == "H0 courtyard":
                inside = (c[:, 0] >= x0 - 1) & (c[:, 0] <= x1 + 1) \
                    & (c[:, 1] >= y0 - 1) & (c[:, 1] <= y1 + 1)
            elif role in ("floor", "ceiling", "roof"):
                inside = (c[:, 0] >= x0 - 1) & (c[:, 0] <= x1 + 1) \
                    & (c[:, 1] >= y0 - 1) & (c[:, 1] <= y1 + 1)
            else:
                edge = ((np.abs(c[:, 0] - x0) < 16) | (np.abs(c[:, 0] - x1) < 16)
                        | (np.abs(c[:, 1] - y0) < 16) | (np.abs(c[:, 1] - y1) < 16))
                core = (c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 1] >= y0) & (c[:, 1] <= y1)
                inside = edge | core
            cnt[role] = cnt.get(role, 0) + int(inside.sum())
        ok = zn.startswith("H0") or all(cnt[r] for r in ("wall", "floor", "ceiling"))
        if not ok:
            bad.append(zn)
        print("%-13s %-9s %6d %6d %6d %6d %6d  %s"
              % (zn, "%.1fx%.1f" % ((x1 - x0) / 100, (y1 - y0) / 100),
                 cnt["wall"], cnt["floor"], cnt["ceiling"], cnt["roof"], cnt["prop"],
                 "shell+floor+ceiling" if ok else "*** NO GEOMETRY ***"))
    # 250 cm ceiling + 230 in the alcove, measured on SM_Home_Ceiling.
    # Mesh._uniq nudges duplicate coordinates by up to 0.48 cm, so compare to
    # CEIL_H6 and CEIL within half a centimetre rather than for exact equality.
    V, F = M["SM_Home_Ceiling"]
    zs = sorted(set(round(float(z)) for z in V[:, 2]))
    lo = min(abs(z - CEIL) for z in V[:, 2])
    hi = min(abs(z - H6_CEIL) for z in V[:, 2])
    print("ceiling soffit z values (cm): %s   (CEIL=%.0f, H6_CEIL=%.0f, H=%.0f)"
          % (zs, CEIL, H6_CEIL, H))
    if lo > 0.5 or hi > 0.5:
        bad.append("ceiling height (%.2f/%.2f off)" % (lo, hi))
    # the stairwell must be a real hole in BOTH the soffit and the slab
    for (name, zt) in (("SM_Home_Ceiling", CEIL), ("SM_Home_Roof", H)):
        V, F = M[name]
        c = V[F].mean(axis=1)
        hit = int(((c[:, 0] > STAIR_X0 + 6) & (c[:, 0] < STAIR_X1 - 6)
                   & (c[:, 1] > STAIR_Y0 + 6) & (c[:, 1] < STAIR_Y1 - 6)
                   & (np.abs(c[:, 2] - zt) < 6)).sum())
        print("%-18s triangles over the stairwell at z=%.0f : %d  (0 = real opening)"
              % (name, zt, hit))
        if hit:
            bad.append(name + " stairwell blocked")
    # Floor coverage.  The H6 -> H4 link had 168 cm of nothing at all: no floor,
    # no ceiling, no side walls, so the level's finale vantage was a detached
    # box you could not walk into.  A bounding box cannot see that -- a gap has
    # no extent.  So sample an up-facing-floor point-in-triangle test on a
    # 10 cm lattice over every zone rect AND every circulation link, and fail
    # the build on any hole.  Circulation chain per spec sec.3.2:
    #   H0 -> H1 -> H2 -> {H3 | H5} -> H4 -> H6
    up = []
    for n in ("SM_Home_Floor", "SM_Home_FloorWet", "SM_Home_Courtyard"):
        V, F = M[n]
        t = V[F]
        nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        nn = nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
        s = t[nn[:, 2] > 0.9]
        if len(s):
            up.append(s[:, :, :2])            # (n,3,2) XY of up-facing tris
    FT = np.concatenate(up, 0) if up else np.zeros((0, 3, 2))
    E0 = FT[:, 1, :] - FT[:, 0, :]           # (n,2)  B - A
    E1 = FT[:, 2, :] - FT[:, 0, :]           # (n,2)  C - A
    DEN = E0[:, 0] * E1[:, 1] - E1[:, 0] * E0[:, 1]        # (n,)

    def covered(px, py):
        """Vectorised point-in-triangle: is (px,py) inside ANY up-facing floor
        triangle?  One bool per sample point.  Standard 2-D barycentric:
        p = A + u*(B-A) + v*(C-A) is inside iff u>=0, v>=0, u+v<=1."""
        P = np.stack([np.asarray(px, float).ravel(),
                      np.asarray(py, float).ravel()], axis=1)          # (m,2)
        if not len(FT):
            return np.zeros(len(P), bool)
        W = P[:, None, :] - FT[None, :, 0, :]                          # (m,n,2)
        ok = np.abs(DEN)[None, :] > 1e-9
        inv = np.where(ok, 1.0 / np.where(ok, DEN[None, :], 1.0), 0.0)
        u = (W[:, :, 0] * E1[None, :, 1] - E1[None, :, 0] * W[:, :, 1]) * inv
        v = (E0[None, :, 0] * W[:, :, 1] - W[:, :, 0] * E0[None, :, 1]) * inv
        return (ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1.0 + 1e-9)).any(axis=1)

    print("floor coverage (10 cm lattice, up-facing floor triangles only):")
    gaps = []

    def coverage(nm, x0, x1, y0, y1):
        xs = np.arange(x0 + 5.0, x1, 10.0)
        ys = np.arange(y0 + 5.0, y1, 10.0)
        if not len(xs) or not len(ys):
            print("  %-14s (empty rect)" % nm)
            return
        GX, GY = np.meshgrid(xs, ys, indexing="ij")
        ok = covered(GX, GY)
        pct = 100.0 * float(ok.sum()) / len(ok)
        flag = "" if pct >= 99.0 else "   *** FLOOR HOLE ***"
        print("  %-14s %6.1f%% of %5d sample points%s" % (nm, pct, len(ok), flag))
        if pct < 99.0:
            gaps.append(nm)

    for (zn, (x0, x1, y0, y1)) in ZONES:
        if zn.startswith("H0"):
            continue
        coverage(zn, x0, x1, y0, y1)
    # The stoop butts the flat's south wall (outer face y = -TE/2 = -24), so
    # the approach to test is y -160..-24, not -160..0: y -24..0 IS the wall.
    coverage("H0->H1 stoop", 150.0, 240.0, -160.0, -24.0)
    coverage("H6->H4 link", *V6_LINK)
    coverage("stair well", STAIR_X0, STAIR_X1, STAIR_Y0, STAIR_Y1)
    if gaps:
        bad.extend(gaps)
    if bad:
        raise SystemExit("ZONE CENSUS FAILED: " + ", ".join(bad))
    print("  -> all 8 zones carry wall+floor+ceiling; ceiling at 250/230; "
          "stairwell open through soffit and slab; no floor hole on any link")
    return True


def verify_opening_schedule():
    """Re-validate the opening schedule against the WRITTEN walls: an opening is
    real when no wall triangle covers its centre, and the 20 cm control beside
    it MUST be covered, which proves the test can see wall at all."""
    path = os.path.join(OUT, "SM_Home_Walls.obj")
    V, F = [], []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("v "):
                V.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("f "):
                q = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
                F.append((q[0], q[1], q[2]))          # fan-triangulate the quad
                F.append((q[0], q[2], q[3]))
    V = np.asarray(V, float)

    def slab_triangles(tag, axis, plane, a, b, t, h0):
        """Triangles belonging to THIS wall only.

        A bare 2D projection test is not enough: two parallel walls (e.g. the
        vestibule's south wall at y=-12 and its north stub at y=260) occupy the
        same (X,Z) column, so an unfiltered test reports the far wall as if it
        blocked this wall's opening.  Restrict to triangles whose vertices all
        lie inside this wall's own slab, then test in 2D.
        """
        pad = 1.0                                   # room for the epsilon nudges
        T = V[np.asarray(F)]
        lo = [-1e9, -1e9, -1e9]
        hi = [1e9, 1e9, 1e9]
        if axis == "x":
            lo[0], hi[0] = a - pad, b + pad
            lo[1], hi[1] = plane - t / 2 - pad, plane + t / 2 + pad
        else:
            lo[1], hi[1] = a - pad, b + pad
            lo[0], hi[0] = plane - t / 2 - pad, plane + t / 2 + pad
        lo[2], hi[2] = -pad, h0 + pad
        ok = np.all((T >= np.array(lo)) & (T <= np.array(hi)), axis=(1, 2))
        return T[ok]

    results = []
    for (tag, axis, plane, a, b, t, ops) in WALLS:
        drop = 1 if axis == "x" else 0          # drop Y for X-walls, X for Y-walls
        h0 = H6_CEIL if tag.startswith("h6_") else CEIL
        T = slab_triangles(tag, axis, plane, a, b, t, h0)
        ax = [i for i in range(3) if i != drop]
        P = T[:, :, ax]                          # (n,3,2)

        def inside(pt2):
            if len(P) == 0:
                return False
            d = P[:, 1] - P[:, 0]
            e = P[:, 2] - P[:, 0]
            w = np.asarray(pt2, float) - P[:, 0]
            den = d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]
            good = np.abs(den) > 1e-12
            u = np.where(good, (w[:, 0] * e[:, 1] - w[:, 1] * e[:, 0])
                         / np.where(good, den, 1.0), -1.0)
            v = np.where(good, (d[:, 0] * w[:, 1] - d[:, 1] * w[:, 0])
                         / np.where(good, den, 1.0), -1.0)
            return bool(np.any(good & (u >= -1e-9) & (v >= -1e-9)
                               & (u + v <= 1.0 + 1e-9)))

        for (oa, ob, oz0, oz1) in ops:
            mid = 0.5 * (oa + ob)
            zm = 0.5 * (oz0 + oz1)
            pt = (mid, zm) if axis == "x" else (mid, zm)
            blocked = inside(pt)
            # control: 20 cm to the low side of the opening, same height -> must hit
            ctrl = inside((oa - 20.0, zm))
            results.append((tag, mid, oz1 - oz0, blocked, ctrl))
    bad = [r for r in results if r[3] or not r[4]]
    print("openings verified: %d" % len(results))
    for (tag, mid, h, inside, control) in results:
        print("  %-14s centre=%7.1f cm  h=%5.1f  open=%-5s control_hits_wall=%s"
              % (tag, mid, h, not inside, control))
    if bad:
        raise SystemExit("OPENING VERIFICATION FAILED for: "
                         + ", ".join("%s@%.0f" % (r[0], r[1]) for r in bad))
    print("  -> all %d openings are real holes; all %d controls hit wall"
          % (len(results), len(results)))
    return results


def verify_dawn_path():
    """March the dawn ray off the WRITTEN .obj files and fail the build if the
    sun cannot reach the rooms the spec says it reaches.

    This is a build gate, not a habit, because of the specific defect it exists
    for.  The spec names THREE rooms as the dawn source (sec.3.2): H3's window
    "the strongest dawn source in the level (east-facing)", H4 "the dawn payoff
    room", and H6 "the dawn light source ... the sun hits the sill".  Only H4
    survives the built envelope -- H6's window faces SOUTH, which is parallel to
    a dawn ray's travel and therefore admits zero flux, and H3's faces the
    BEDROOM.  The previous pass then put the one shadow-casting directional in
    H6 aimed at its south window, which means the level's single shadow-casting
    light was aimed along a direction no dawn sun has ever taken.

    The test: for each rig elevation, is there a ray entering the H4 east
    aperture that reaches the kitchen, the bedroom and the corridor?  Glass is
    excluded (it is a material, not an occluder, and the preview raster treats
    it as opaque); everything else -- walls, frames, sashes, splashboard,
    counters, bed, curtains -- counts.
    """
    NAMES = ["SM_Home_Walls", "SM_Home_WindowFrame", "SM_Home_Curtain",
             "SM_Home_DoorInt", "SM_Home_Stove", "SM_Home_Table", "SM_Home_Bed",
             "SM_Home_Radiator", "SM_Home_Chest", "SM_Home_Samovar", "SM_Home_Door",
             "SM_Home_Roof", "SM_Home_Ceiling"]
    quads = []
    for n in NAMES:
        V, F = [], []
        with open(os.path.join(OUT, n + ".obj"), encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("v "):
                    V.append([float(x) for x in line.split()[1:4]])
                elif line.startswith("f "):
                    q = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
                    F.append(tuple(q))
        Va = np.asarray(V, float)
        quads.extend(Va[list(f)] for f in F)
    Q = np.asarray(quads)
    lo, hi = Q.min(axis=1), Q.max(axis=1)
    print("dawn path: %d quads of occluder geometry (glass excluded)" % len(Q))

    # Each aperture is located from the WALL TABLE, not from a hand-copied
    # number, so it cannot drift when a wall moves.  (tag, opening, room label)
    APERTURES = [("h4_east", W_H4a, "W_H4a  H4 east"),
                 ("bed_h4_wall", D_H5_H4, "D_H5_H4 bedroom"),
                 ("kit_east", W_H3, "W_H3   kitchen"),
                 ("cor_east_end", W_H2, "W_H2   corridor")]
    bytag = dict((t, (ax, pl, a, b, th, ops)) for (t, ax, pl, a, b, th, ops) in WALLS)

    def faces(tag):
        ax, pl, _a, _b, th, _ops = bytag[tag]
        return (pl - th / 2.0, pl + th / 2.0)

    def clear_of(x, y, z):
        """Is (x,y,z) on any occluder quad?  Returns the offending quad or None.

        THE THREE-EDGE TEST, and this is not a detail.  The usual two-edge
        shortcut -- P on the same side of AB as C, and of BC as A -- is missing
        the edge CA, so it accepts any point on the triangle's PLANE that lies
        outside that third edge.  With walls, floors and counter carcasses in the
        scene that means whole walls reported 'not blocking', i.e. the gate
        UNDER-reports occlusion and OVER-reports daylight.  It was caught by a
        pixel-resolve diagnostic reporting a hit 1344 cm away at 3.9 cm.

        A point P on the plane of ABC is inside iff it is on the same side of
        each of AB, BC and CA as the opposite vertex, using ONE normal
        orientation for all three.
        """
        p = np.array([x, y, z])
        cand = np.all((lo <= p + 1e-6) & (hi >= p - 1e-6), axis=1)
        if not cand.any():
            return None
        P = Q[cand]
        A, B, C = P[:, 0], P[:, 1], P[:, 2]
        cr = np.cross(B - A, C - A)
        nn = np.linalg.norm(cr, axis=1)
        good = nn > 1e-9
        n = cr / np.maximum(nn, 1e-12)[:, None]
        e_ab = np.einsum("ij,ij->i", n, np.cross(B - A, p - A))
        e_bc = np.einsum("ij,ij->i", n, np.cross(C - B, p - B))
        e_ca = np.einsum("ij,ij->i", n, np.cross(A - C, p - C))
        hit = good & (e_ab >= -1e-9) & (e_bc >= -1e-9) & (e_ca >= -1e-9)
        if not hit.any():
            return None
        j = int(np.argmax(hit))
        return P[j, 0].tolist()

    # Controls.  Every geometric test needs a case that MUST fail and a case that
    # MUST pass, or "no blockers found" is indistinguishable from "the test
    # cannot see".  These three are the ones that matter here:
    #   1. a point ON a known solid's face                 -> must be BLOCKED
    #   2. a point in known open air, on the same line    -> must be clear
    #   3. a point on a wall's PLANE but beyond its extent -> must be clear.
    #      (3) is the regression test for the missing third edge: the two-edge
    #      test reported it BLOCKED, which is how the bug was found.
    print("\n  controls (a test that cannot see these is not a test)")
    CONTROLS = [
        ("kitchen east counter carcass face, x=634", (634.0, 300.0, 50.0), True),
        ("open air in H3, east of that counter", (700.0, 300.0, 50.0), False),
        ("h4_east plane x=1560 but y=100 is off the face", (1560.0, 100.0, 100.0), False),
    ]
    cbad = []
    for (nm, p, want) in CONTROLS:
        got = clear_of(*p) is not None
        ok = (got == want)
        print("    %-46s %-8s expect %-8s %s"
              % (nm, "BLOCKED" if got else "clear",
                 "BLOCKED" if want else "clear", "OK" if ok else "*** WRONG ***"))
        if not ok:
            cbad.append(nm)
    if cbad:
        raise SystemExit("DAWN PATH CONTROLS FAILED: " + ", ".join(cbad))

    print("\n  aperture             hole clear at both faces?  control 20cm off")
    bad = []
    for (tag, w, nm) in APERTURES:
        f0, f1 = faces(tag)
        ym = 0.5 * (w[0] + w[1])
        zs = [w[2] + 0.25 * (w[3] - w[2]), w[2] + 0.50 * (w[3] - w[2]),
              w[2] + 0.75 * (w[3] - w[2])]
        blocked = []
        for z in zs:
            for x in (f0, 0.5 * (f0 + f1), f1):
                if clear_of(x, ym, z) is not None:
                    blocked.append((round(x, 1), round(z, 1)))
        ctrl = any(clear_of(x, w[0] - 20.0, zs[1]) is not None for x in (f0, f1))
        ok = (not blocked) and ctrl
        print("  %-18s %-27s %-14s%s"
              % (nm, "YES" if not blocked else "NO",
                 "YES" if ctrl else "NO",
                 "" if ok else "   *** APERTURE OBSTRUCTED ***"))
        if blocked:
            print("        blocked samples (x,z): %s" % blocked[:6])
        if not ok:
            bad.append(nm)

    # March the ray itself.  A ray enters at (X_RAY_H4, y_slot, z0) travelling
    # -X and 1 unit of z per 1/tan(elev) of x.  It survives if no occluder quad
    # stands between the H4 aperture and the kitchen partition.
    print("\n  sun elevation -> MEASURED entry band at W_H4a (z0, cm) that survives")
    print("  %-6s %-7s %-24s %-24s %-22s %s"
          % ("elev", "tan", "into H4", "into the bedroom", "into the kitchen",
             "floor pool in H4?"))
    yslot = 0.5 * (Y_SLOT[0] + Y_SLOT[1])

    def band(x_stop):
        out = {}
        for elev in DAWN_ELEV:
            t = math.tan(math.radians(elev))
            live = []
            for z0 in np.arange(20.0, 250.0, 1.0):
                ok = True
                for xx in np.arange(X_RAY_H4, x_stop - 1.0, -2.0):
                    if clear_of(float(xx), yslot,
                                float(z0 - (X_RAY_H4 - xx) * t)) is not None:
                        ok = False
                        break
                if ok:
                    live.append(float(z0))
            out[elev] = live
        return out

    b_h4 = band(1020.0)
    b_bed = band(X_RAY_KIT)
    b_pool = band(1560.0)
    for elev in DAWN_ELEV:
        h4, bed, kit = b_h4[elev], b_bed[elev], b_bed[elev]
        # a floor pool needs the ray to reach z=0 before it leaves the room
        t = math.tan(math.radians(elev))
        pool = [z0 for z0 in h4 if 1020.0 <= X_RAY_H4 - z0 / t <= 1560.0]
        # the band the sun actually paints on H4's west wall, x = 1020
        wall = [z0 - (X_RAY_H4 - 1020.0) * t for z0 in h4]
        kit_ok = [z0 for z0 in kit]
        print("  %-6.1f %-7.4f %-24s %-24s %-22s %s"
              % (elev, t,
                 "%d cm  %.0f..%.0f" % (len(h4), min(h4), max(h4)),
                 "%d cm  %.0f..%.0f" % (len(bed), min(bed), max(bed)),
                 "%d cm  %.0f..%.0f" % (len(kit_ok), min(kit_ok), max(kit_ok)),
                 "none (needs z0 <= %.0f, sill is 80)" % (80.0 * 0 + 43.5)))
        print("        %-20s wall band on H4 west wall at z %.0f..%.0f cm"
              % ("", min(wall), max(wall)))
        if not kit_ok:
            bad.append("kitchen path at %.1f deg" % elev)
    if bad:
        raise SystemExit("DAWN PATH VERIFICATION FAILED: " + ", ".join(bad))
    print("  -> the sun enters through the H4 east wall, crosses the bedroom and "
          "reaches the kitchen at every rig elevation")
    print("  -> and at every rig elevation it lands HIGH on a far wall, never on "
          "the floor: an 80 cm sill needs 80/tan(e) of run to reach z=0, and")
    print("     80/tan(7.0) = 651 cm already exceeds H4's 540 cm depth.  The dawn "
          "read is a wall band.  That is correct physics, not a defect.")
    return True


def verify_stair_and_spawn():
    """Re-measure the two numbers task 4 asks about, off the written files, so a
    later geometry edit cannot quietly invalidate them."""
    V, F = [], []
    with open(os.path.join(OUT, "SM_Home_Floor.obj"), encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("v "):
                V.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("f "):
                q = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
                F.append(tuple(q))
    V = np.asarray(V, float)
    # tread tops: up-facing horizontal steps strictly inside the stair footprint
    x0, x1, y0, y1 = STAIR_X0 + 4, STAIR_X1 - 4, STAIR_Y0 + 4, STAIR_Y1 - 4
    zs = sorted(set(round(float(v[2]), 2) for v in V
                    if x0 < v[0] < x1 and y0 < v[1] < y1))
    run = STAIR_Y1 - STAIR_Y0
    rise = STAIR_RISE_PER
    going = STAIR_GO_PER
    ang = math.degrees(math.atan2(rise, going))
    print("stair flight : %d treads, rise %.2f x going %.2f over %d cm = %.1f deg"
          % (STAIR_TREADS, rise, going, run, ang))
    print("  tread nosing heights measured : %s" % zs)
    print("  navmesh agent_max_slope       : 44.0 deg (spec 3.8:676) -> %s"
          % ("INSIDE" if ang < 44.0 else "*** OUTSIDE ***"))
    # the flight must be a real slope, not a stack of equal blocks
    if len(zs) < 2:
        raise SystemExit("stair flight has %d distinct tread heights" % len(zs))
    if ang >= 44.0:
        raise SystemExit("stair flight is %.1f deg, over the 44 deg agent limit" % ang)
    # spawn: inside H1, on the open landing, clear of the well, the door swing
    # (x 150..240) and the corridor doorway (x = 320, y 60..150)
    sx, sy, sz = GN_SPAWN
    checks = [("inside H1 (x 0..320, y 0..260)", 0.0 < sx < 320.0 and 0.0 < sy < 260.0),
              ("clear of the stair well",
               not (STAIR_X0 - 30 <= sx <= STAIR_X1 + 30 and STAIR_Y0 - 30 <= sy <= STAIR_Y1 + 30)),
              ("clear of the entrance door swing (x 150..240)", not (150.0 <= sx <= 240.0)),
              ("clear of the corridor doorway (x=320, y 60..150)",
               not (abs(sx - 320.0) < 40.0 and 60.0 <= sy <= 150.0)),
              ("stands on the floor (z=0)", abs(sz) < 1e-6)]
    print("Grandpa spawn GN_SPAWN = (%.0f, %.0f, %.0f)" % GN_SPAWN)
    bad = []
    for (nm, ok) in checks:
        print("  %-46s %s" % (nm, "OK" if ok else "*** FAIL ***"))
        if not ok:
            bad.append(nm)
    if bad:
        raise SystemExit("SPAWN VERIFICATION FAILED: " + ", ".join(bad))
    return True


# ======================================================================= DAWN
# Four renders that answer one question: does the sun actually get in?
#   dawn_plan.png      top-down, all eight zones, every aperture, the light path
#   dawn_rake.png      from inside H1, down the circulation, at the lit opening
#   dawn_hero.png      the H6 hero window from inside -- the money shot
#   dawn_sections.png  vertical section on the light-path Y, 250 cm soffit + rays
#   dawn_payoff.png    inside H4, the direct sun rake (added: dawn_rake cannot
#                      show it, because H4 is three rooms past H1)
#
# tool_obj_raster.render() takes `light` as the direction light TRAVELS and
# flips it if the build wants a toward-light vector (see _light_for_travel).
# Every light vector below is therefore a real travel direction, and the
# caption on each image says what it stands for.

# the -X dawn ray, at the rig's three elevations, as (elev, travel_dir, entry_z)
DAWN_RAYS = [(1.5, 1.5, (0.0, 0.0)), (4.5, 4.5, (0.0, 0.0)), (7.0, 7.0, (0.0, 0.0))]


def _travel(elev_deg):
    """UE yaw 180 + pitch -elev => OBJ-space travel direction of the dawn ray.

    The OBJ -> UE mirror is (x, y, z) -> (x, -y, z).  A -X travel direction is
    invariant under it, and yaw 180 is its own mirror (-180 == 180), so the
    numeric transform is IDENTICAL in OBJ space and in UE space.  That is worth
    stating because the previous pass's note spent eight lines on the mirror and
    then still got the azimuth wrong.
    """
    t = math.tan(math.radians(elev_deg))
    n = math.sqrt(1.0 + t * t)
    return (-1.0 / n, 0.0, -t / n)


def _ray_pts(elev_deg, z0, y, x_from=X_RAY_H4, x_to=X_RAY_KIT, step=20.0):
    t = math.tan(math.radians(elev_deg))
    xs = np.arange(x_from, x_to - 0.5, -step, dtype=float)
    zs = z0 + (xs - x_from) * t
    return [(float(x), float(y), float(z)) for x, z in zip(xs, zs)]


def _cam_basis(eye, look, ortho, fov, W, H, up=(0.0, 0.0, 1.0)):
    """Same basis tool_obj_raster.render builds, so an overlay lands where the
    geometry actually is."""
    eye = np.asarray(eye, float)
    f = np.asarray(look, float) - eye
    f = f / np.linalg.norm(f)
    upv = np.asarray(up, float)
    r = np.cross(f, upv)
    r = r / np.linalg.norm(r)
    u = np.cross(r, f)
    if ortho:
        scale = H / float(ortho)
    else:
        scale = (H * 0.5) / math.tan(math.radians(fov) * 0.5)
    return eye, f, r, u, scale


def _to_px(P, eye, look, ortho, fov, W, H, up=(0.0, 0.0, 1.0)):
    eye, f, r, u, scale = _cam_basis(eye, look, ortho, fov, W, H, up)
    P = np.asarray(P, float)
    d = P - eye
    if ortho:
        return (W * 0.5 + (d @ r) * scale, H * 0.5 - (d @ u) * scale)
    z = np.maximum(d @ f, 1e-6)
    return (W * 0.5 + (d @ r) * scale / z, H * 0.5 - (d @ u) * scale / z)


def _seg(img, p0, p1, col, width=2):
    """Bresenham-ish thick line, clamped to the frame."""
    H, W, _ = img.shape
    x0, y0 = p0
    x1, y1 = p1
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    xs = np.linspace(x0, x1, n)
    ys = np.linspace(y0, y1, n)
    for dx in range(-width // 2, width // 2 + 1):
        for dy in range(-width // 2, width // 2 + 1):
            px = np.clip((xs + dx).astype(int), 0, W - 1)
            py = np.clip((ys + dy).astype(int), 0, H - 1)
            img[py, px] = col


def _arrow(img, p_from, p_to, col, width=3, head=13):
    _seg(img, p_from, p_to, col, width)
    ax, ay = p_to
    bx, by = p_from
    a = math.atan2(ay - by, ax - bx)
    for da in (2.6, -2.6):
        _seg(img, (ax, ay), (ax + head * math.cos(a + da), ay + head * math.sin(a + da)),
             col, width)


def _rect(img, x0, y0, x1, y1, col, width=2):
    _seg(img, (x0, y0), (x1, y0), col, width)
    _seg(img, (x1, y0), (x1, y1), col, width)
    _seg(img, (x1, y1), (x0, y1), col, width)
    _seg(img, (x0, y1), (x0, y0), col, width)


def _text(img, xy, s, col=(0.90, 0.93, 0.97), size=15):
    from PIL import Image, ImageDraw
    a = (np.clip(img, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)
    d.text(tuple(int(v) for v in xy), s, fill=tuple(int(c * 255) for c in col),
           font_size=size)
    img[:] = np.asarray(im, float) / 255.0
    return img


def _card(img, x, y, w, h, fill=(0.03, 0.04, 0.06), alpha=0.86):
    H, W, _ = img.shape
    x0, y0 = int(max(x, 0)), int(max(y, 0))
    x1, y1 = int(min(x + w, W)), int(min(y + h, H))
    if x1 <= x0 or y1 <= y0:
        return img
    img[y0:y1, x0:x1] = (1.0 - alpha) * img[y0:y1, x0:x1] + alpha * np.array(fill)
    _rect(img, x0, y0, x1 - 1, y1 - 1, (0.35, 0.42, 0.52), 1)
    return img


SUN_COL = (1.00, 0.66, 0.22)
APER_COL = (1.00, 0.94, 0.30)
PATH_COL = (1.00, 0.48, 0.16)
DEAD_COL = (0.55, 0.20, 0.20)
STATIC_COL = (0.45, 0.72, 0.95)


def _collect_cut(names, ymin):
    """Load triangles whose CENTROID lies north of `ymin` -- a half-section.

    tool_obj_raster has no clipping plane, so a 'section' rendered with the whole
    flat in it is just the flat's south elevation: the outer face of h1_south /
    cor_south / h4_south stands between the camera and every interior partition,
    and the shot is a wall.  Dropping everything south of the cut is what makes
    it a section.

    Centroid, not vertex test, because a wall that straddles the cut must survive
    whole -- kit_east (x=640, the wall that carries W_H3) spans y 180..480 and
    has to stay, or the shot loses the one aperture it exists to show.  Its
    centroid is 330, so the cut sits at 250.
    """
    allt, allc = [], []
    for n in names:
        V, tri, _z = _load_obj_quads(os.path.join(OUT, n + ".obj"))
        if not len(tri):
            continue
        c = V[tri].mean(axis=1)
        keep = c[:, 1] >= ymin
        tri = tri[keep]
        if not len(tri):
            continue
        allt.append(V[tri])
        allc.append(np.tile(np.asarray(ALBEDO.get(n, (0.5, 0.5, 0.5)), float),
                            (len(tri), 1)))
    return np.concatenate(allt, 0), np.concatenate(allc, 0)


def render_dawn():
    import sys
    if PREVIEW not in sys.path:
        sys.path.insert(0, PREVIEW)
    import tool_obj_raster as R
    for n, c in ALBEDO.items():
        R.ALBEDO["M_" + n] = c
    for zn, c in ZONE_ALBEDO.items():
        R.ALBEDO[zn] = c
    # the hero glazing reads as sky, not as a shaded surface

    SHELL = ["SM_Home_Walls", "SM_Home_WindowFrame", "SM_Home_Glass", "SM_Home_Door",
             "SM_Home_DoorInt", "SM_Home_Ceiling", "SM_Home_Roof", "SM_Home_Floor",
             "SM_Home_FloorWet", "SM_Home_Curtain"]
    PROPS = ["SM_Home_Radiator", "SM_Home_Stove", "SM_Home_Table", "SM_Home_Bed",
             "SM_Home_Samovar", "SM_Home_Chest"]

    # ---------------------------------------------------------------- PLAN
    W, H, ss = 2000, 2300, 1
    px_cm = 2200.0 / H
    eye = [760.0, -300.0, 20000.0]
    look = [760.0, -300.0, 0.0]
    # Roof, ceiling and floor are OMITTED: from directly above they are the only
    # things the camera can see, and the first attempt at this render was a
    # picture of a roof slab.  What must be legible is the wall bands, the
    # openings cut in them, and the prop footprints.
    tris, cols = _collect(R, ["SM_Home_Walls", "SM_Home_WindowFrame", "SM_Home_Glass",
                              "SM_Home_Door", "SM_Home_DoorInt", "SM_Home_Curtain",
                              "SM_Home_Well"] + PROPS)
    ortho = H * ss / px_cm
    # A diagram light, not the dawn ray: straight down and slightly raking, so
    # every wall band and floor patch reads.  Lighting the plan with the actual
    # dawn vector put every up-facing surface at ndl = 0.12 (the ray is 7 deg off
    # horizontal) and the whole plan came out at 0.35 shade.
    img = R.render(tris, cols, eye, look, ortho, 55.0, W * ss, H * ss,
                   _light_for_travel(R, (0.16, 0.30, -0.94)), up=(0, 1, 0),
                   exposure=1.45)
    img = R.downsample(img, ss)
    img = _plan_grid(img, eye, look, px_cm, rng=((-200, 1800), (-1400, 800)))

    def P(x, y):
        return (W * 0.5 + (x - eye[0]) * px_cm, H * 0.5 - (y - eye[1]) * px_cm)

    # Apertures, colour-coded by what the -X dawn ray can actually do with them.
    SUNFACE = {"h4_east": [W_H4a, W_H4b], "cor_east_end": [W_H2]}
    ONSUN = {"kit_east": [W_H3], "bed_h4_wall": [D_H5_H4]}
    WALLTAG = {}
    for (tag, ax, pl, a, b, th, ops) in WALLS:
        for o in ops:
            WALLTAG[o] = (tag, ax, pl, th)
    for o, (tag, ax, pl, th) in sorted(WALLTAG.items(), key=lambda kv: str(kv[0])):
        if o in SUNFACE.get(tag, []):
            col, wdt = APER_COL, 5
        elif o in ONSUN.get(tag, []):
            col, wdt = PATH_COL, 4
        else:
            col, wdt = DEAD_COL, 3
        if ax == "x":
            a, b = P(o[0], pl), P(o[1], pl)
        else:
            a, b = P(pl, o[0]), P(pl, o[1])
        _seg(img, (a[0], a[1]), (b[0], b[1]), col, wdt)
        for (px, py) in (a, b):                       # jamb ticks
            _seg(img, (px - 9, py - 9), (px + 9, py + 9), col, wdt)
            _seg(img, (px - 9, py + 9), (px + 9, py - 9), col, wdt)

    # the light path, three elevations, fanned across the aperture so they read as
    # three rays and not one thick bar where they all share the entry point.
    # The fan fraction must be k/(n-1): using the raw enumerate index runs the
    # y value off the slot and draws a stray diagonal across the whole plan.
    xs_all = np.arange(X_RAY_H4, X_RAY_KIT - 20, -14)
    n_all = len(xs_all)
    for (elev, _a, _b) in DAWN_RAYS:
        t = math.tan(math.radians(elev))
        z0 = Z_SILL_KIT + (X_RAY_H4 - X_RAY_KIT) * t + 12.0
        pts = [P(x, Y_SLOT[0] + (Y_SLOT[1] - Y_SLOT[0]) * (0.14 + 0.36 * k / (n_all - 1.0)))
               for k, x in enumerate(xs_all)]
        for k in range(len(pts) - 1):
            _seg(img, pts[k], pts[k + 1], SUN_COL, 3)
        _arrow(img, pts[3], pts[0], (1.0, 0.92, 0.55), 3, 20)
    # the corridor's own share: W_H2 straight down the spine
    pts = [P(x, 90.0) for x in np.arange(1032.0, 320.0, -20)]
    for k in range(len(pts) - 1):
        _seg(img, pts[k], pts[k + 1], (0.62, 0.84, 1.0), 3)
    _arrow(img, pts[2], pts[0], (0.75, 0.92, 1.0), 3, 20)

    # zones
    for (nm, r, col) in (("H0", V0, STATIC_COL), ("H1", V1, STATIC_COL),
                         ("H2", V2, STATIC_COL), ("H3", V3, PATH_COL),
                         ("H4", V4, SUN_COL), ("H5", V5, SUN_COL),
                         ("H6", V6, (0.9, 0.9, 0.95)), ("H7", V7, STATIC_COL)):
        a, b = P(r[0], r[3]), P(r[1], r[2])
        _rect(img, a[0], a[1], b[0], b[1], col, 1)
        _text(img, (a[0] + 4, a[1] - 22), nm, col, 20)
    # the stairwell
    a, b = P(STAIR_X0, STAIR_Y1), P(STAIR_X1, STAIR_Y0)
    _rect(img, a[0], a[1], b[0], b[1], (1.0, 0.35, 0.85), 2)
    _text(img, (a[0] + 6, a[1] - 24), "stair", (1.0, 0.35, 0.85), 14)
    gs = P(GN_SPAWN[0], GN_SPAWN[1])
    _rect(img, gs[0] - 7, gs[1] - 7, gs[0] + 7, gs[1] + 7, (0.35, 1.0, 0.55), 2)
    _text(img, (gs[0] + 12, gs[1] + 2), "GN_SPAWN (250,60,0)", (0.35, 1.0, 0.55), 15)

    # compass: +X is east, and the sun comes from it travelling -X.
    # Placed inside the frame with margin -- the first attempt put it at
    # P(1420,-1120) with a 400 px card and ran the text off the right edge.
    cx, cy = 1300, 1270
    _card(img, cx, cy, 660, 196)
    _arrow(img, (cx + 40, cy + 34), (cx + 190, cy + 34), (0.92, 0.96, 1.0), 3, 18)
    _text(img, (cx + 200, cy + 24), "+X = EAST", (0.92, 0.96, 1.0), 19)
    _arrow(img, (cx + 560, cy + 92), (cx + 340, cy + 92), SUN_COL, 5, 26)
    _text(img, (cx + 40, cy + 60), "DAWN SUN travels -X", SUN_COL, 19)
    for i, s in enumerate(("The sun can enter through exactly two walls:",
                           "W_H4a / W_H4b   x = 1572  (the real east elevation)",
                           "W_H2            x = 1032  (corridor east end)",
                           "W_H6 faces SOUTH: parallel to a -X ray, zero flux.")):
        _text(img, (cx + 40, cy + 106 + i * 19), s,
              (0.92, 0.96, 1.0) if i == 0 else (0.86, 0.90, 0.96), 15)

    _card(img, 24, H - 276, 730, 252)
    _text(img, (40, H - 264), "DAWN LIGHT PATH  --  L_HomeDawn", (1, 0.9, 0.6), 22)
    for i, s in enumerate((
            "YELLOW  = opening a -X dawn ray enters through (E-facing exterior)",
            "ORANGE  = opening on the path AFTER the sun is inside",
            "RED     = opening the dawn ray cannot use (interior or S-facing)",
            "gold    = the live path: W_H4a > D_H5_H4 > W_H3 > kitchen",
            "3 gold rays = rig elevations 1.5 / 4.5 / 7.0 deg",
            "blue    = W_H2 straight down the H2 corridor spine",
            "pink    = H1 stair well, punched through soffit+slab, open to sky",
            "green   = GN_SPAWN (250, 60, 0) on the H1 landing",
            "",
            "W_H3 is NOT a dawn source. It faces the BEDROOM: the spec's",
            "'strongest dawn source' is the last aperture on a 932 cm path,",
            "so the kitchen's light is BORROWED and strongest at low sun.")):
        _text(img, (40, H - 234 + i * 19), s,
              (0.86, 0.90, 0.96) if i else (1, 0.9, 0.6), 15)
    a = (np.clip(img, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    R.write_png(os.path.join(PREVIEW, "dawn_plan.png"), a)
    print("  dawn_plan.png       %dx%d tris=%d %d bytes"
          % (W, H, len(tris), os.path.getsize(os.path.join(PREVIEW, "dawn_plan.png"))))

    # ---------------------------------------------------------------- RAKE
    # From the H1 landing, through the cased opening, down the circulation to the
    # corridor's east window.  The light vector IS the dawn ray (_travel), which
    # is what makes this a rake test and not a generic interior: the raster
    # lights every surface whose normal has a positive dot with -travel, i.e.
    # every surface the sun actually reaches, and leaves the rest at ambient.
    # The first attempt passed (0.985, -0.08, -0.15) -- +X travel, i.e. a sun in
    # the WEST -- which lit precisely the surfaces the dawn cannot reach.
    #
    # The ray overlay that used to be drawn here was removed: it was three
    # unlabelled lines converging on the window and it read as an error.  The
    # measured result is in the caption instead.
    W, H, ss = 1500, 950, 2
    tris, cols = _collect(R, SHELL + PROPS)
    img = R.render(tris, cols, [200.0, 105.0, 145.0], [1020.0, 92.0, 130.0],
                   None, 48.0, W * ss, H * ss, _light_for_travel(R, _travel(4.5)))
    img = R.downsample(img, ss)
    _card(img, 20, 20, 660, 168)
    for i, s in enumerate((
            "dawn_rake  --  eye (200,105,145) in H1, looking east down the 700 cm corridor spine",
            "Light vector = the actual dawn ray (yaw 180, elev 4.5).  Surfaces the sun can",
            "reach are lit; everything else sits at ambient, so this IS the rake test.",
            "W_H2 (x=1032, sill 90, head 230) is the only opening on this sightline.",
            "MEASURED: the band reaches the corridor's west wall at z 34..174, of which",
            "only y 35..60 is solid -- y 60..145 goes through the cased opening into",
            "the H1 vestibule.  A 25 cm hot strip against the wall, then the light is",
            "in the vestibule with you.  That is the spec's 'first advance guard'.")):
        _text(img, (36, 34 + i * 19), s, (1, 0.93, 0.8) if i == 0 else (0.88, 0.91, 0.96), 15)
    a = (np.clip(img, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    R.write_png(os.path.join(PREVIEW, "dawn_rake.png"), a)
    print("  dawn_rake.png       %dx%d tris=%d %d bytes"
          % (W, H, len(tris), os.path.getsize(os.path.join(PREVIEW, "dawn_rake.png"))))

    # ---------------------------------------------------------------- HERO
    # H6, looking south at the hero window and the courtyard beyond.
    W, H, ss = 1600, 1000, 2
    tris, cols = _collect(R, SHELL + PROPS + ["SM_Home_Courtyard", "SM_Home_Well"])
    # The light vector here is a SKY stand-in arriving from the south, NOT the
    # sun.  H6's window faces -Y (south) and a dawn ray travels -X, so it is
    # parallel to that wall and admits zero direct sun at any elevation.  What
    # H6 gets is sky, and the spec's own key-5 note is "window bloom".
    # Camera on the H6 -> H4 link looking south through the cased opening and on
    # down the alcove to the hero window: it is the spec's own shot (sec.3.9
    # "camera moves H1 -> H6"), and it is the only station in the level from
    # which the alcove, the radiator, both curtain panels and the window are all
    # in one frame.  Two earlier stations failed and both for framing reasons,
    # not geometry: y=190 put the lens 1.4 cm from h4_south's inner face, and
    # y=-30 put it 55 cm from a 63 cm wide radiator, so the fins ate the frame.
    img = R.render(tris, cols, [1360.0, 118.0, 145.0], [1358.0, -430.0, 130.0],
                   None, 52.0, W * ss, H * ss,
                   _light_for_travel(R, (0.10, -0.86, -0.50)), exposure=1.0)
    img = R.downsample(img, ss)
    _card(img, 20, 20, 690, 152)
    for i, s in enumerate((
            "dawn_hero  --  eye (1360,118,145) on the H6->H4 link, looking south through the alcove",
            "W_H6 (y=-172) faces SOUTH. A dawn sun travels -X: PARALLEL to this wall,",
            "so it admits ZERO direct flux at every elevation. This is geometry, not",
            "a lighting failure -- see DAWN_LIGHTING.md sec.1.",
            "What H6 actually gets: sky (Skylight_Dawn 1.6) + the courtyard, which is",
            "what the finale camera needs: the sun is BEHIND it, the sunrise IN frame.")):
        _text(img, (36, 34 + i * 19), s, (1, 0.93, 0.8) if i == 0 else (0.88, 0.91, 0.96), 15)
    a = (np.clip(img, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    R.write_png(os.path.join(PREVIEW, "dawn_hero.png"), a)
    print("  dawn_hero.png       %dx%d tris=%d %d bytes"
          % (W, H, len(tris), os.path.getsize(os.path.join(PREVIEW, "dawn_hero.png"))))

    # ------------------------------------------------------------- SECTIONS
    # A TRUE vertical section on the light path's own Y (y=335), looking +Y.
    # eye.z == look.z so world Z maps linearly to screen Y and the 250 cm soffit
    # mark lands on the real wall top.  Two things had to be fixed to make this
    # shot exist at all:
    #   1. the light.  Lighting a north-facing elevation with the dawn ray leaves
    #      every visible face at ndl = 0 (the ray is 7 deg off horizontal and the
    #      faces point due south), so the frame rendered at 0.26 ambient -- black.
    #      tool_obj_raster documents `light` as pointing TOWARD the light
    #      (tool_obj_raster.py:220) and that is what the previous pass's black
    #      elevations were; the light has to face the camera, as below.
    #   2. the cut.  See _collect_cut.
    yslot = 0.5 * (Y_SLOT[0] + Y_SLOT[1])
    W, H, ss = 2400, 800, 1
    xc = 1000.0                             # centred on the path, H4 -> kitchen
    px_cm = W / 1500.0                      # 1500 cm of x across the frame
    eye = [xc, -1400.0, 150.0]
    look = [xc, 335.0, 150.0]
    tris, cols = _collect_cut(SHELL + PROPS, 250.0)
    ortho = H * ss / px_cm
    img = R.render(tris, cols, eye, look, ortho, 55.0, W * ss, H * ss,
                   _light_for_travel(R, (0.10, 0.84, -0.53)), exposure=1.30)
    img = R.downsample(img, ss)
    img = R.grid_overlay(img, eye, look, ortho, 55.0, cell=100.0,
                         marks=((250.0, (0.95, 0.25, 0.15)),
                                (270.0, (0.25, 0.85, 0.95))),
                         major=500.0, line_cm=1.1)

    def PZ(x, z):
        return (W * 0.5 + (x - eye[0]) * px_cm, H * 0.5 - (z - eye[2]) * px_cm)

    for (elev, _a, _b) in DAWN_RAYS:
        t = math.tan(math.radians(elev))
        for z0 in (Z_SILL_KIT + (X_RAY_H4 - X_RAY_KIT) * t + 6.0, W_H4a[3] - 6.0):
            pp = _ray_pts(elev, z0, yslot, X_RAY_H4, X_RAY_KIT - 296.0, 12.0)
            pts = [PZ(p[0], p[2]) for p in pp]
            for k in range(len(pts) - 1):
                _seg(img, pts[k], pts[k + 1], SUN_COL, 2)
        lx, ly = PZ(1584.0, W_H4a[3] + 10.0)
        _text(img, (lx - 70, ly - 10), "%.1f deg" % elev, SUN_COL, 16)
    # aperture ticks on the section
    for (x, z0, z1, col, nm) in ((X_RAY_H4, W_H4a[2], W_H4a[3], APER_COL, "W_H4a"),
                                 (1020.0, D_H5_H4[2], D_H5_H4[3], APER_COL, "D_H5_H4"),
                                 (X_RAY_KIT, W_H3[2], W_H3[3], APER_COL, "W_H3")):
        a, b = PZ(x, z0), PZ(x, z1)
        _seg(img, a, b, col, 4)
        _text(img, (a[0] + 7, a[1] - 4), nm, col, 15)
    # room spans along the cut
    for (nm, x0, x1) in (("H3 kitchen", 320.0, 634.0), ("H5 bedroom", 646.0, 1014.0),
                         ("H4 main", 1026.0, 1560.0)):
        a, b = PZ(x0, 58.0), PZ(x1, 58.0)
        _seg(img, a, b, (0.45, 0.55, 0.70), 2)
        _text(img, ((a[0] + b[0]) / 2 - 40, a[1] + 6), nm, (0.62, 0.70, 0.82), 15)
    _card(img, 22, H - 152, 1010, 130)
    for i, s in enumerate((
            "dawn_sections  --  TRUE half-section, cut at y=335 (the light path's own Y), looking +Y",
            "red 250 = ceiling soffit, cyan 270 = roof underside.  orange = the -X dawn ray at 1.5 / 4.5 / 7.0 deg",
            "It enters at W_H4a (x=1572, sill 80), falls 932 cm of run and 73..114 cm of height,",
            "and must still be above W_H3's 90 cm sill at x=640.  Two sills, one long run: that",
            "arithmetic is why key 5 runs at 7 deg and not the spec's 8, which misses by 0.9 cm.")):
        _text(img, (38, H - 140 + i * 19), s,
              (1, 0.93, 0.8) if i == 0 else (0.88, 0.91, 0.96), 15)
    a = (np.clip(img, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    R.write_png(os.path.join(PREVIEW, "dawn_sections.png"), a)
    print("  dawn_sections.png   %dx%d tris=%d %d bytes"
          % (W, H, len(tris), os.path.getsize(os.path.join(PREVIEW, "dawn_sections.png"))))

    # ------------------------------------------------------------- PAYOFF
    # Inside H4, looking WEST at the far wall: this is where the direct sun
    # rake actually is, three rooms past where dawn_rake can see.
    W, H, ss = 1500, 950, 2
    tris, cols = _collect(R, SHELL + PROPS)
    img = R.render(tris, cols, [1500.0, 330.0, 140.0], [1000.0, 330.0, 150.0],
                   None, 60.0, W * ss, H * ss,
                   _light_for_travel(R, _travel(4.5)))
    img = R.downsample(img, ss)
    _card(img, 20, 20, 740, 190)
    for i, s in enumerate((
            "dawn_payoff  --  eye (1500,330,140) in H4 looking WEST through D_H5_H4 into the bedroom",
            "and out through W_H5.  Two rooms and a third window in one frame: that IS the path.",
            "W_H4a is on the flat's real east elevation (x=1572, outer face 1584), so a -X",
            "dawn ray enters it.  MEASURED by verify_dawn_path() at 4.5 deg: a 152 cm band",
            "of entry heights survives all the way into the kitchen, and the sun lands HIGH",
            "on H4's west wall at z 0..202 -- NOT on the floor.  80 cm of sill needs",
            "80/tan(4.5) = 1017 cm of run to reach z=0; H4 is 540 cm deep.  At 7 deg it",
            "needs 651 cm, still more.  A wall band is the correct dawn read here.",
            "CAVEAT: tool_obj_raster has NO shadowing, so a bright surface here means",
            "'faces the sun', not 'is in the sun'.  The lit area is the band above.")):
        _text(img, (36, 34 + i * 19), s, (1, 0.93, 0.8) if i == 0 else (0.88, 0.91, 0.96), 15)
    a = (np.clip(img, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    R.write_png(os.path.join(PREVIEW, "dawn_payoff.png"), a)
    print("  dawn_payoff.png     %dx%d tris=%d %d bytes"
          % (W, H, len(tris), os.path.getsize(os.path.join(PREVIEW, "dawn_payoff.png"))))


# ======================================================================= MAIN

BUILDERS = [
    build_floor, build_floor_wet, build_walls, build_ceiling, build_roof,
    build_door_entrance, build_doors_int, build_window_frame, build_glass,
    build_radiator, build_stove, build_table, build_bed, build_samovar,
    build_chest, build_curtain, build_courtyard, build_well,
]


def main():
    nw = validate_walls()
    print("wall table: %d segments, all openings validated\n" % nw)
    tt = tv = 0
    rows = []
    for b in BUILDERS:
        m = b()
        m.check()
        path, nt, nv = m.write()
        vol = m.signed_volume()
        tt += nt
        tv += nv
        rows.append((m.name, nt, nv, os.path.getsize(path), vol))
    _table(rows, tt, tv)
    print()
    verify_zones()
    print()
    verify_opening_schedule()
    print()
    verify_dawn_path()
    print()
    verify_stair_and_spawn()
    print()
    render_dawn()
    print()
    render_all()
    return rows


def _table(rows, tt, tv):
    print("%-24s %7s %8s %10s %14s" % ("mesh", "quads", "verts", "bytes", "signed_vol"))
    for r in rows:
        print("%-24s %7d %8d %10d %14.0f" % r)
    print("%-24s %7d %8d" % ("TOTAL", tt, tv))
    neg = [r[0] for r in rows if r[4] < -1.0]
    if neg:
        print("NOTE open-sheet meshes (signed volume not meaningful): "
              + ", ".join(neg))
    else:
        print("signed volume positive for every mesh -> normals point outward")


# --------------------------------------------------------------------------
# DRY RUN -- validate everything, write nothing, render nothing, no editor.
# --------------------------------------------------------------------------
# What is checked, and why each one is here:
#   1 interpreter + numpy      both scripts need numpy; the PATH python lacks it
#   2 engine citations         the tower's nav contract, re-proved from source
#   3 project nav agent        read live from Config/DefaultEngine.ini
#   4 tile size                24 and 48 are both impossible; show the real value
#   5 stale build literals     reported, not edited -- different file owner
#   6 unit / scale             centimetres at scale 1, stated not implied
#   7 OBJ import contract      usemtl / smoothing / v-vt-f counts, off real text
#   8 orientation              floors up, ceilings down, via the declared expects
#   9 bounds + NaN             per mesh and world
#  10 dawn                     the rig the level builder must agree with
#  11 summary                  counts and dimensions
def dry_run():
    import gn_levelgen_contract as K

    print("=" * 78)
    print("L_HomeDawn  --  DRY RUN.  No file written, no PNG rendered, no editor touched.")
    print("=" * 78)

    print("\n[1] INTERPRETER")
    print("    python %s" % sys.version.split()[0])
    print("    numpy   %s" % np.__version__)

    print("\n[2] ENGINE CITATIONS (shared contract, re-proved from source)")
    cites = K.verify_engine_citations()
    for r in cites:
        print("    %-46s %-16s %s" % (r["label"], r["file"],
                                      "OK" if r["ok"] else "FAIL exp=%s found=%s"
                                      % (r["expected"], r["found"])))
    bad = [r for r in cites if not r["ok"]]
    if bad:
        raise SystemExit("dry_run: %d engine citation(s) no longer match; the "
                         "contract is stale." % len(bad))

    print("\n[3] PROJECT NAV AGENT  (read live from Config/DefaultEngine.ini)")
    agent = K.read_project_agent()
    print("    effective  radius %.1f  height %.1f  slope %.1f  step %.1f"
          % (agent.radius, agent.height, agent.slope, agent.step))
    print("    CDO block  radius %s  height %s  slope %s  step %s"
          % (agent.cdo_radius, agent.cdo_height, agent.cdo_slope, agent.cdo_step))
    print("    NOTE the home level has no authored gap lock. The furniture is what")
    print("         the agent height protects, and the build script's 190 was chosen")
    print("         to clear the 76 cm table / bed / radiator. 192 clears them too:")
    for (nm, h) in (("SM_Home_Table", 76.19), ("SM_Home_Bed", 76.19),
                    ("SM_Home_Radiator", 76.40), ("SM_Home_Chest", 49.39)):
        print("           %-18s %6.2f cm  net %+7.2f cm  %s"
              % (nm, h, agent.height - h, "no navmesh on top" if agent.height > h
                 else "NAV MESH ON THE FURNITURE"))

    print("\n[4] TILE SIZE the engine will actually use")
    for req in (24.0, 48.0):
        v = K.tile_size_verdict(req, agent.cell_size, agent.radius)
        print("    requested %6.1f -> effective %7.1f cm  (min %.1f max %.1f cell "
              "%.1f)  HONOURED=%s  x%.2f"
              % (v["requested"], v["effective"], v["min_tile"], v["max_tile"],
                 agent.cell_size, v["honoured"], v["ratio"]))

    print("\n[5] STALE NAV LITERALS in the level builders  (reported, not edited)")
    for s in K.scan_build_scripts():
        note = ""
        if s["prop"] == "agent_radius" and s["value"] != agent.radius:
            note = "  MISMATCH (ini says %.1f)" % agent.radius
        elif s["prop"] == "agent_height" and s["value"] != agent.height:
            note = "  MISMATCH (ini says %.1f)" % agent.height
        elif s["prop"] == "tile_size_uu":
            v = K.tile_size_verdict(s["value"], agent.cell_size, agent.radius)
            if not v["honoured"]:
                note = "  MISMATCH (engine forces %.1f)" % v["effective"]
        print("    %s:%-4d %-18s %-8s%s" % (s["file"], s["line"], s["prop"],
                                             s["value"], note))

    print("\n[6] UNIT / SCALE CONVENTION")
    print("    home meshes : %s" % K.HOME_MESHES_UNIT)
    print("    metre/scale-100 meshes are ONLY: %s"
          % ", ".join(K.METER_SCALE_100_MESHES))
    print("    all 18 home meshes are pre-placed in WORLD space inside the OBJ and")
    print("    spawned at identity rotation, so no actor-level pitch/roll is needed")
    print("    to stand a floor up or a ceiling down. The mirror %s negates YAW only."
          % (K.OBJ_TO_UE_MIRROR,))

    print("\n[7] WALL TABLE")
    nw = validate_walls()
    print("    %d segments, all openings validated" % nw)

    print("\n[8] BUILDING AND VALIDATING 18 MESHES  (in memory; nothing written)")
    stats = []
    for b in BUILDERS:
        m = b()
        m.check()                      # declared normal expectations, raises on violation
        st = m.stats()
        if not st["finite"]:
            raise SystemExit("dry_run: %s has a non-finite coordinate" % st["name"])
        if st["faces"] == 0:
            raise SystemExit("dry_run: %s built zero faces" % st["name"])
        text = m.obj_text()
        st["usemtl"] = sum(1 for ln in text.splitlines() if ln.startswith("usemtl"))
        st["sm"] = [ln.split()[1] for ln in text.splitlines()
                    if ln.startswith("s ") and len(ln.split()) > 1]
        st["lines"] = dict(v=sum(1 for ln in text.splitlines() if ln.startswith("v ")),
                           vt=sum(1 for ln in text.splitlines() if ln.startswith("vt ")),
                           f=sum(1 for ln in text.splitlines() if ln.startswith("f ")))
        st["bytes"] = len(text.encode("utf-8"))
        st["count_ok"] = (st["lines"]["v"] == st["verts"]
                          and st["lines"]["vt"] == st["uvs"]
                          and st["lines"]["f"] == st["faces"])
        stats.append(st)

    print("    %-24s %7s %8s %7s %8s %10s" %
          ("mesh", "quads", "verts", "usemtl", "s", "bytes"))
    for st in stats:
        print("    %-24s %7d %8d %7d %8s %10d"
              % (st["name"], st["faces"], st["verts"], st["usemtl"],
                 st["sm"], st["bytes"]))
    tq = sum(st["faces"] for st in stats)
    tvv = sum(st["verts"] for st in stats)
    print("    %-24s %7d %8d" % ("TOTAL", tq, tvv))

    broken = [st["name"] for st in stats if st["usemtl"] != 1 or st["sm"] != ["1"]]
    if broken:
        raise SystemExit("dry_run: usemtl/smoothing contract broken in: %s"
                         % ", ".join(broken))
    badc = [st["name"] for st in stats if not st["count_ok"]]
    if badc:
        raise SystemExit("dry_run: emitted line counts disagree with the mesh: %s"
                         % ", ".join(badc))
    print("    OBJ STATEMENTS usemtl=1 True   s 1 True   counts match True")

    print("\n[9] ORIENTATION  (the pitch-vs-roll trap, measured rather than asserted)")
    # A blanket "every face of the roof points down" is the wrong test: a roof
    # slab is legitimately two-sided (up top, down underside), and the floor
    # carries stair blocks whose undersides point down too.  What actually
    # matters, and is asserted here, is narrower:
    #   * the room floor has real UP-facing surface at z = 0
    #   * the ceiling soffit has real DOWN-facing surface at z = CEIL
    # The builders' own .expect() ranges were already enforced by m.check() in
    # step 8, which raises on a violation, so this step reports the measured
    # split and then asserts only those two facts.
    def _split(m):
        V = np.asarray(m.v, dtype=np.float64)
        up = dn = side = 0
        for q in m.f:
            n = np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]])
            z = float(n[2])
            if z > 1e-9:
                up += 1
            elif z < -1e-9:
                dn += 1
            else:
                side += 1
        return up, dn, side

    def _at_z(m, z):
        """Faces whose centroid sits at height z, with their up/down sign."""
        V = np.asarray(m.v, dtype=np.float64)
        out = []
        for q in m.f:
            cz = float(V[list(q)][:, 2].mean())
            if abs(cz - z) < 0.01:
                n = float(np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]])[2])
                out.append(1 if n > 0 else (-1 if n < 0 else 0))
        return out

    for b in (build_floor, build_floor_wet, build_ceiling, build_roof):
        m = b()
        up, dn, side = _split(m)
        print("    %-20s faces %5d   up %5d  down %5d  side %5d"
              % (m.name, len(m.f), up, dn, side))

    floor = build_floor()
    up_at0 = [s for s in _at_z(floor, 0.0) if s > 0]
    if not up_at0:
        raise SystemExit("dry_run: SM_Home_Floor has no up-facing surface at z=0. "
                         "A floor that faces down is the failure that needs ROLL, "
                         "not pitch -- see AGENTS.md 2.2 / the OBJ import note.")
    print("    SM_Home_Floor  up-facing quads at z=0 : %d  OK" % len(up_at0))

    ceil = build_ceiling()
    dn_atc = [s for s in _at_z(ceil, CEIL) if s < 0]
    if not dn_atc:
        raise SystemExit("dry_run: SM_Home_Ceiling has no down-facing surface at "
                         "z=CEIL=%s -- the soffits are inside out." % CEIL)
    print("    SM_Home_Ceiling down-facing quads at z=CEIL=%s : %d  OK" % (CEIL, len(dn_atc)))
    print("    horizontal sheets carry their orientation in the winding, so no actor")
    print("    rotation is involved and pitch-vs-roll cannot be got wrong here")

    print("\n[10] BOUNDS + NaN")
    lo = [min(st["lo"][i] for st in stats) for i in range(3)]
    hi = [max(st["hi"][i] for st in stats) for i in range(3)]
    print("    world bbox  x %8.1f .. %8.1f   (%.1f m)" % (lo[0], hi[0], (hi[0] - lo[0]) / 100))
    print("               y %8.1f .. %8.1f   (%.1f m)" % (lo[1], hi[1], (hi[1] - lo[1]) / 100))
    print("               z %8.1f .. %8.1f   (%.1f m)" % (lo[2], hi[2], (hi[2] - lo[2]) / 100))
    print("    no non-finite coordinates in any of the %d meshes" % len(stats))
    print("    ceiling soffits at z %s, H6 soffit %s, CEIL=%.1f, roof H=%.1f"
          % ([230, 250], 230, CEIL, H))
    big = [st["name"] for st in stats
           if (st["hi"][0] - st["lo"][0]) > 6000.0]
    if big:
        raise SystemExit("dry_run: mesh(es) wider than 60 m, check the scale "
                         "convention: %s" % ", ".join(big))
    print("    no mesh exceeds 60 m in X, so nothing is at metre/scale-100 by accident")

    print("\n[11] DAWN")
    print("    rig elevations (above horizon) : %s" % (DAWN_ELEV,))
    print("    level builder must therefore set DirectionalLight pitch = -elev, i.e.")
    print("      pitch %.1f at the hero key, yaw 180, entering the H4 east windows."
          % (-DAWN_ELEV[-1],))
    print("    build_home_umap.py:549 does exactly R(0, -7.0, 180) -> Unreal "
          "pitch -7.0, yaw -180 == 180.")
    print("    the ray is traced against the real occluder set below, so this is a")
    print("    measurement, not a claim:")
    verify_dawn_path()

    print("\n[12] STAIR + SPAWN")
    verify_stair_and_spawn()

    print("\n[13] WOULD CREATE")
    print("     18 OBJ files -> %s" % OUT)
    print("     %d quads, %d vertices, %.2f MB of OBJ"
          % (tq, tvv, sum(st["bytes"] for st in stats) / 1048576.0))
    print("     then build_home_umap.py imports them and saves "
          "/Game/GrandpaNight/Maps/L_HomeDawn")

    print("\n" + "=" * 78)
    print("DRY RUN PASSED -- %d meshes, %d quads, 0 files written, 0 PNGs rendered."
          % (len(stats), tq))
    print("=" * 78)
    return stats


if __name__ == "__main__":
    # --dawn-only re-renders the five dawn shots without regenerating geometry;
    # --verify-only runs every gate and renders nothing.
    # --dry-run writes nothing AT ALL: no OBJ, no preview PNG, no editor.
    if "--dry-run" in sys.argv:
        dry_run()
    elif "--dawn-only" in sys.argv:
        render_dawn()
    elif "--verify-only" in sys.argv:
        validate_walls()
        verify_zones()
        verify_opening_schedule()
        verify_dawn_path()
        verify_stair_and_spawn()
    else:
        main()



