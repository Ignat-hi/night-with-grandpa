r"""Author the six hard geometry gaps for Night with Grandpa -- 2026-09-27.

WHY THIS FILE EXISTS.  Three independent audits converged on the same list of
assets that CANNOT be downloaded and must be authored.  A web audit
(Research/scan_props_shortlist_2026-09-27.md) proved there is no free, no-login,
commercial-safe source of Soviet industrial photogrammetry, and that the only two
hosts clearing the licence bar publish SURFACES and IBL, not props:

  * ambientCG  -- 2 011 materials, 355 real photogrammetry, 34 3D models, and
                  every one of the 34 is fruit, bread or a stick.
  * Poly Haven -- 521 CC0 prop meshes, all authored not scanned, and NONE of them
                  is a Soviet domestic or civic object.

Nine gaps were listed.  A pallet was closed by an Objaverse find.  The six gap
CLASSES that remain, and the nine files built here:

  1 birch / poplar foliage   SM_GapBirchClump, SM_GapPoplar         park
  2 park signage             SM_GapSignPost, SM_GapNameBoard,
                             SM_GapRulesBoard                      park
  3 cable spool              SM_GapCableSpool                       factory + park
  4 cast-iron radiator       SM_GapRadiator                         home
  5 ceiling rose             SM_GapCeilingRose                      home
  6 puddle surface           SM_GapPuddle                           park + factory

SCALE -- every number below is read off the project, not from memory:

  fact                       value   source
  -------------------------  ------  ----------------------------------------------
  1 UE unit = 1 cm           --       gen_park_props.py:8-10 (measured import
                                      contract); the park ground is authored
                                      3600 x 3200 cm for a 36 x 32 m level, which
                                      only works at 1 unit = 1 cm
  park footprint             36x32m   Research/park_art_pass_2026-09-26.md:104-107
  player eye                 140 cm   level_tower_spec_2026-09-27.md:55
                                      = 82 capsule half-height + 58 camera offset
                                      (GNCharacter.cpp:23 and :27)
  player capsule             164 cm   same
  Grandpa capsule / mesh     192/189  level_tower_spec_2026-09-27.md:58-59
  Blender armature           182 cm   AGENTS.md 3.2
  home ceiling               250 cm   _staging/navmesh/NAV_VALIDATION.md:106 (spec :675)
  home window sill            86 cm   _staging/build/BUILD_TOWER_HOME.md:128, MEASURED
                                      off the authored glass (lower light Z 86-154)
  radiator already in level  76.4 cm  BUILD_TOWER_HOME.md:187 (Megascans stand-in)

So the radiator is sized against the MEASURED 86 cm sill, not a guess, and the
trees are sized against a 164 cm capsule standing in a 36 x 32 m park.

IMPORT CONTRACT (measured, matches gen_park_props.py exactly):
  * OBJ (x,y,z) -> UE (x,-y,z).  UE up is Z, so the file is authored Z-up and
    written with NO axis swap.
  * ONE usemtl group per file.  The legacy FbxFactory handles multi-group OBJs
    badly.
  * `vt` UVs EMITTED PER FACE, planar-projected at cm/100, three per triangle,
    and the k-th face's vt index IS the k-th face's own v index.  No vt means a
    constant (0,0) UV0 in UE, which means degenerate MikkTSpace tangent bases
    and black shading shards (Research/fbx_tangent_mikktspace_options.md).
  * No vertex sharing between faces (flat shading).  verts == 3 * tris, always.
  * Per-VERTEX anti-weld epsilon baked into the WRITTEN positions, >= 0.01 cm
    between any two that would otherwise coincide.  UE welds by position.
  * `s 1` after the last `vt` and before the first `f`.  FFbxImporter's
    CheckSmoothingInfo warns when layer 0 carries no eSmoothing element, and the
    FBX SDK's OBJ reader only builds that element for a NON-ZERO group value --
    so `s off` parses to 0 and leaves the warning standing.

anti_weld() and write_obj() below are a port of the proven pair at
gen_park_props.py:891-992, with the usemtl name made explicit instead of derived
from a "SM_Park" prefix, and the header naming this generator.  The Mesh class
adds the primitives the park set did not need -- lathe_x (a drum's axis is
horizontal), prism, loft, blob, pipe, box_rot and an affine frame() push --
because a radiator section, a ceiling-rose moulding and a raked rules board
cannot be expressed with lathe/box/quad alone.
"""

import contextlib
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
PREVIEW = os.path.abspath(os.path.join(HERE, "..", "preview"))

EPS = 0.020        # cm, anti-weld step. Contract floor is 0.01; 0.02 is proven.
WELD_TOL = 0.005   # cm, position bucket. Two verts closer than this are one point.


# ---------------------------------------------------------------- zone palette
# Preview only.  Emitted as `# ZONE` comment lines that the offline raster reads
# and that UE ignores, so the import contract is untouched.
PALETTE = {
    "Bark":       ((0.520, 0.505, 0.470), 1.00),   # birch: cream-white
    "BarkDark":   ((0.075, 0.070, 0.065), 1.00),   # lenticels / branch scars
    "Poplar":     ((0.330, 0.330, 0.300), 1.00),   # grey-green trunk
    "PoplarLt":   ((0.420, 0.420, 0.375), 1.00),   # pale upper trunk
    "Leaf":       ((0.115, 0.175, 0.085), 1.00),   # birch green
    "LeafPale":   ((0.150, 0.215, 0.105), 1.00),
    "PoplarLeaf": ((0.095, 0.150, 0.070), 1.00),   # poplar: darker, denser
    "Iron":       ((0.115, 0.122, 0.132), 1.00),   # painted municipal steel
    "IronLt":     ((0.170, 0.178, 0.190), 1.00),
    "Stone":      ((0.330, 0.320, 0.300), 1.00),   # concrete socket / pad
    "Sign":       ((0.520, 0.500, 0.420), 1.10),   # enamel plaque
    "Wood":       ((0.200, 0.128, 0.072), 1.00),   # dark plank
    "WoodLt":     ((0.270, 0.175, 0.098), 1.00),   # drum / board face
    "WoodDark":   ((0.090, 0.058, 0.032), 1.00),   # plank seams, end grain
    "Cable":      ((0.130, 0.124, 0.120), 1.00),   # rubber-sheathed
    "Brass":      ((0.360, 0.270, 0.110), 1.05),
    "Glass":      ((0.470, 0.510, 0.520), 1.55),
    # Water's preview albedo is deliberately NOT near-black.  At 0.055 the slab's
    # 0.26% slope moves the shaded value by 7%, which is 5/255 in 8-bit: the
    # top-down panel came back a flat black rectangle that proved nothing.  This
    # is a PREVIEW value only -- the shipping material is somebody else's plan --
    # and it is stated here so nobody reads 0.14 as the intended water albedo.
    "Water":      ((0.140, 0.190, 0.230), 1.35),
    "Paint":      ((0.180, 0.235, 0.210), 1.00),   # park green enamel
}


# ---------------------------------------------------------------- determinism
def _h01(k):
    """Deterministic hash -> [0,1).  No RNG anywhere in this file: re-running it
    must produce byte-identical OBJs, so every 'random' number is a hash of an
    integer that walks the build order."""
    h = (int(k) * 2654435761) & 0xFFFFFFFF
    h ^= h >> 15
    h = (int(h) * 2246822519) & 0xFFFFFFFF
    h ^= h >> 13
    h = (int(h) * 3266489917) & 0xFFFFFFFF
    h ^= h >> 16
    return (h & 0xFFFFFF) / 16777215.0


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


def _roty(deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return np.array([[ca, 0.0, sa], [0.0, 1.0, 0.0], [-sa, 0.0, ca]])


def _rotx(deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return np.array([[1.0, 0.0, 0.0], [0.0, ca, -sa], [0.0, sa, ca]])


def _sph(alt_deg, az_deg, _=0.0):
    """Unit direction from an altitude above horizontal and a compass azimuth."""
    a = math.radians(alt_deg)
    z = math.radians(az_deg)
    return (math.cos(a) * math.cos(z), math.cos(a) * math.sin(z), math.sin(a))


# ===========================================================================
class Mesh:
    """Triangle soup in CENTIMETRES, Z-up, with an affine frame stack."""

    def __init__(self):
        self.v = []
        self.f = []
        self.z = []
        self._xf = None

    # -- affine frame stack -------------------------------------------------
    @contextlib.contextmanager
    def frame(self, R=None, t=None):
        """Apply a rotation and/or offset to everything emitted inside.

        Needed because a tilted rules board, a radial strap on a vertical disc
        and the ceiling rose's moulding are all 'author it flat, then turn it';
        building them with explicit points means one sign error per corner.
        """
        prev = self._xf
        Rm = np.eye(3) if R is None else np.asarray(R, float)
        tv = np.zeros(3) if t is None else np.asarray(t, float)
        self._xf = (Rm, tv) if prev is None else (prev[0] @ Rm, prev[0] @ tv + prev[1])
        try:
            yield self
        finally:
            self._xf = prev

    def _x(self, p):
        p = (float(p[0]), float(p[1]), float(p[2]))
        if self._xf is None:
            return p
        R, t = self._xf
        q = R @ np.asarray(p, float) + t
        return (float(q[0]), float(q[1]), float(q[2]))

    # -- core ---------------------------------------------------------------
    def tri(self, a, b, c, zone="Iron"):
        a, b, c = self._x(a), self._x(b), self._x(c)
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        if nx * nx + ny * ny + nz * nz < 1e-14:
            return
        base = len(self.v)
        self.v.extend((a, b, c))
        self.f.append((base, base + 1, base + 2))
        self.z.append(zone)

    def tri_out(self, a, b, c, ref, zone="Iron"):
        """Emit a triangle wound so its normal points AWAY from `ref`.

        `ref` is a point known to be INSIDE the solid.  Every convex body below
        uses this, so a sign slip in a profile cannot produce an invisible face
        -- and an invisible face is exactly the failure the offline gate exists
        to catch, one render too late.
        """
        a, b, c, q = self._x(a), self._x(b), self._x(c), self._x(ref)
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        mx = (a[0] + b[0] + c[0]) / 3.0 - q[0]
        my = (a[1] + b[1] + c[1]) / 3.0 - q[1]
        mz = (a[2] + b[2] + c[2]) / 3.0 - q[2]
        if nx * mx + ny * my + nz * mz < 0.0:
            self.tri(a, c, b, zone)
        else:
            self.tri(a, b, c, zone)

    def quad(self, a, b, c, d, zone="Iron"):
        self.tri(a, b, c, zone)
        self.tri(a, c, d, zone)

    def quad_out(self, a, b, c, d, ref, zone="Iron"):
        self.tri_out(a, b, c, ref, zone)
        self.tri_out(a, c, d, ref, zone)

    def fan(self, cpt, ring, zone, ref, up=True):
        n = len(ring)
        for i in range(n):
            j = (i + 1) % n
            if up:
                self.tri_out(cpt, ring[i], ring[j], ref, zone)
            else:
                self.tri_out(cpt, ring[j], ring[i], ref, zone)

    # -- primitives ---------------------------------------------------------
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
        """Box rotated about Z about (cx, cy).  For webs, straps and gussets."""
        with self.frame(_rotz(ang)):
            self.box((cx - hx, cy - hy, z0), (cx + hx, cy + hy, z1), zone)

    def frustum(self, cx, cy, z0, z1, s0, s1, zone="Iron"):
        v0 = [(cx - s0[0], cy - s0[1], z0), (cx + s0[0], cy - s0[1], z0),
              (cx + s0[0], cy + s0[1], z0), (cx - s0[0], cy + s0[1], z0)]
        v1 = [(cx - s1[0], cy - s1[1], z1), (cx + s1[0], cy - s1[1], z1),
              (cx + s1[0], cy + s1[1], z1), (cx - s1[0], cy + s1[1], z1)]
        for a, b, c in ((0, 3, 2), (0, 2, 1)):
            self.tri(v0[a], v0[b], v0[c], zone)
        for a, b, c in ((0, 1, 2), (0, 2, 3)):
            self.tri(v1[a], v1[b], v1[c], zone)
        for i in range(4):
            j = (i + 1) % 4
            self.quad(v0[i], v0[j], v1[j], v1[i], zone)

    def disc(self, cx, cy, z, r, seg, zone="Iron", up=True, phase=0.0, ref=None):
        ring = [(cx + r * math.cos(phase + 2 * math.pi * i / seg),
                 cy + r * math.sin(phase + 2 * math.pi * i / seg), z) for i in range(seg)]
        self.fan((cx, cy, z), ring, zone, ref if ref is not None else (cx, cy, z - (1 if up else -1) * 10.0),
                 up)

    def annulus(self, cx, cy, z, r0, r1, seg, zone="Iron", up=True):
        inner = [(cx + r0 * math.cos(2 * math.pi * i / seg),
                  cy + r0 * math.sin(2 * math.pi * i / seg), z) for i in range(seg)]
        outer = [(cx + r1 * math.cos(2 * math.pi * i / seg),
                  cy + r1 * math.sin(2 * math.pi * i / seg), z) for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            if up:
                self.quad(inner[i], inner[j], outer[j], outer[i], zone)
            else:
                self.quad(inner[i], outer[i], outer[j], inner[j], zone)

    # -- revolve ------------------------------------------------------------
    def lathe(self, cx, cy, prof, seg, zone="Iron", a0=0.0, a1=2 * math.pi):
        """Revolve a closed-or-open (r, z) polyline about the Z axis at (cx, cy)."""
        n = seg
        rings = []
        for (r, z) in prof:
            rings.append([(cx + r * math.cos(a0 + (a1 - a0) * i / seg),
                           cy + r * math.sin(a0 + (a1 - a0) * i / seg), z) for i in range(n)])
        for k in range(len(prof) - 1):
            r0, r1 = prof[k][0], prof[k + 1][0]
            if r0 < 1e-7 and r1 < 1e-7:
                continue
            A, B = rings[k], rings[k + 1]
            for i in range(seg):
                j = (i + 1) % n
                if r0 < 1e-7:
                    self.tri(A[0], B[j], B[i], zone)
                elif r1 < 1e-7:
                    self.tri(A[i], A[j], B[0], zone)
                else:
                    self.quad(A[i], A[j], B[j], B[i], zone)

    def lathe_x(self, x, yc, zc, prof, seg, zone="Wood", a0=0.0, a1=2 * math.pi):
        """Revolve a (r, xoff) polyline about the line (y=yc, z=zc) || X.

        A cable drum's axis is HORIZONTAL, which a Z-lathe cannot express.
        """
        n = seg
        rings = []
        for (r, xo) in prof:
            rings.append([(x + xo, yc + r * math.cos(a0 + (a1 - a0) * i / seg),
                           zc + r * math.sin(a0 + (a1 - a0) * i / seg)) for i in range(n)])
        for k in range(len(prof) - 1):
            r0, r1 = prof[k][0], prof[k + 1][0]
            if r0 < 1e-7 and r1 < 1e-7:
                continue
            A, B = rings[k], rings[k + 1]
            for i in range(seg):
                j = (i + 1) % n
                if r0 < 1e-7:
                    self.tri(A[0], B[j], B[i], zone)
                elif r1 < 1e-7:
                    self.tri(A[i], A[j], B[0], zone)
                else:
                    self.quad(A[i], A[j], B[j], B[i], zone)

    # -- tube / pipe --------------------------------------------------------
    def tube(self, p0, p1, r0, r1, seg=8, zone="Iron", caps=True, phase=0.0):
        p0 = (float(p0[0]), float(p0[1]), float(p0[2]))
        p1 = (float(p1[0]), float(p1[1]), float(p1[2]))
        ax = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        L = math.sqrt(ax[0] ** 2 + ax[1] ** 2 + ax[2] ** 2)
        if L < 1e-9:
            return
        ax = (ax[0] / L, ax[1] / L, ax[2] / L)
        t = (0.0, 0.0, 1.0) if abs(ax[2]) < 0.9 else (1.0, 0.0, 0.0)
        ux = (ax[1] * t[2] - ax[2] * t[1], ax[2] * t[0] - ax[0] * t[2], ax[0] * t[1] - ax[1] * t[0])
        un = math.sqrt(ux[0] ** 2 + ux[1] ** 2 + ux[2] ** 2) or 1.0
        ux = (ux[0] / un, ux[1] / un, ux[2] / un)
        vy = (ax[1] * ux[2] - ax[2] * ux[1], ax[2] * ux[0] - ax[0] * ux[2], ax[0] * ux[1] - ax[1] * ux[0])
        r0p, r1p = [], []
        for i in range(seg):
            a = phase + 2 * math.pi * i / seg
            d = (ux[0] * math.cos(a) + vy[0] * math.sin(a),
                 ux[1] * math.cos(a) + vy[1] * math.sin(a),
                 ux[2] * math.cos(a) + vy[2] * math.sin(a))
            r0p.append((p0[0] + d[0] * r0, p0[1] + d[1] * r0, p0[2] + d[2] * r0))
            r1p.append((p1[0] + d[0] * r1, p1[1] + d[1] * r1, p1[2] + d[2] * r1))
        for i in range(seg):
            j = (i + 1) % seg
            if r1 < 1e-7:
                self.tri(r0p[i], r0p[j], p1, zone)
            else:
                self.quad(r0p[i], r0p[j], r1p[j], r1p[i], zone)
        if caps:
            if r0 > 1e-7:
                for i in range(seg):
                    self.tri(p0, r0p[i], r0p[(i + 1) % seg], zone)
            if r1 > 1e-7:
                for i in range(seg):
                    self.tri(p1, r1p[i], r1p[(i + 1) % seg], zone)

    def pipe(self, pts, radii, seg=6, zone="Iron", caps=True, phase=0.0):
        """Poly-tube through a path with a per-point radius."""
        n = len(pts) - 1
        for k in range(n):
            self.tube(pts[k], pts[k + 1], radii[k], radii[k + 1], seg, zone,
                      caps=(caps and (k == 0 or k == n - 1)), phase=phase)

    # -- prism --------------------------------------------------------------
    def prism(self, pts2, a0, a1, plane, zone="Iron"):
        """Extrude a closed 2D polygon along the third axis.

        plane "XY" -> pts are (x, y), extruded in Z from a0 to a1
        plane "XZ" -> pts are (x, z), extruded in Y from a0 to a1
        plane "YZ" -> pts are (y, z), extruded in X from a0 to a1
        """
        P = list(pts2)
        area = 0.0
        for i in range(len(P)):
            x0, y0 = P[i]
            x1, y1 = P[(i + 1) % len(P)]
            area += x0 * y1 - x1 * y0
        if area < 0.0:
            P = P[::-1]

        def mk(p, a):
            if plane == "XY":
                return (p[0], p[1], a)
            if plane == "XZ":
                return (p[0], a, p[1])
            return (a, p[0], p[1])

        A = [mk(p, a0) for p in P]
        B = [mk(p, a1) for p in P]

        def mid(ring):
            return (sum(p[0] for p in ring) / len(ring),
                    sum(p[1] for p in ring) / len(ring),
                    sum(p[2] for p in ring) / len(ring))

        ca, cb = mid(A), mid(B)
        n = len(P)
        for i in range(n):
            j = (i + 1) % n
            self.quad_out(A[i], A[j], B[j], B[i], ca, zone)
        self.fan(ca, A, zone, cb, up=False)
        self.fan(cb, B, zone, ca, up=True)

    # -- loft ---------------------------------------------------------------
    def loft(self, outline, levels, cx, cy, zone="Iron", cap_bot=True, cap_top=True):
        """Stack scaled copies of a closed 2D outline at (z, scale) levels."""
        n = len(outline)
        rings = [[(cx + px * s, cy + py * s, z) for (px, py) in outline]
                 for (z, s) in levels]
        for k in range(len(levels) - 1):
            A, B = rings[k], rings[k + 1]
            rc = (cx, cy, 0.5 * (levels[k][0] + levels[k + 1][0]))
            for i in range(n):
                j = (i + 1) % n
                self.quad_out(A[i], A[j], B[j], B[i], rc, zone)
        if cap_bot:
            self.fan((cx, cy, levels[0][0]), rings[0], zone,
                     (cx, cy, levels[-1][0]), up=False)
        if cap_top:
            self.fan((cx, cy, levels[-1][0]), rings[-1], zone,
                     (cx, cy, levels[0][0]), up=True)

    # -- blob ---------------------------------------------------------------
    def blob(self, c, rx, ry, rz, seg=6, rings=3, zone="Leaf", rot=0.0, jit=0.16, seed=0):
        """Faceted, deterministically jittered ellipsoid.  The leaf mass.

        A sphere reads as a grape.  A jittered 6x3 solid with a flattened rz and
        a 12-degree squash reads as a mass of small leaves at 5-20 m, which is
        all a crown needs and the only thing that is legible in silhouette.
        """
        ca, sa = math.cos(rot), math.sin(rot)
        top = (c[0], c[1], c[2] + rz)
        bot = (c[0], c[1], c[2] - rz)
        rows = []
        for k in range(1, rings):
            phi = math.pi * k / rings
            s, zc = math.sin(phi), math.cos(phi)
            row = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                h = _h01(seed * 9176 + k * 131 + i * 17)
                ss = s * (1.0 + jit * (h - 0.5) * 2.0)
                x, y = rx * ss * math.cos(a), ry * ss * math.sin(a)
                row.append((c[0] + x * ca - y * sa, c[1] + x * sa + y * ca,
                            c[2] + rz * zc))
            rows.append(row)
        for i in range(seg):
            j = (i + 1) % seg
            self.tri_out(top, rows[0][i], rows[0][j], c, zone)
            self.tri_out(bot, rows[-1][j], rows[-1][i], c, zone)
        for k in range(len(rows) - 1):
            A, B = rows[k], rows[k + 1]
            for i in range(seg):
                j = (i + 1) % seg
                self.quad_out(A[i], A[j], B[j], B[i], c, zone)

    # -- coil ---------------------------------------------------------------
    def coil(self, x_of_t, r, turns, cable_r, seg=5, steps=8, zone="Cable", phase=0.0):
        """A helix swept as a cable.  `x_of_t(t)` gives the axial position.

        Built on a CONTINUOUS frame, unlike a chain of tube() calls: the radial
        unit er is by construction perpendicular to the helix tangent
        (er . T = -r sin cos + r cos sin = 0), so consecutive steps cannot twist
        relative to each other.  Stepping a tube() per segment instead rotates a
        fresh basis every segment and the cable visibly corkscrews.
        """
        n = max(1, int(round(turns * steps)))

        def frame(t):
            a = 2 * math.pi * t + phase
            ca, sa = math.cos(a), math.sin(a)
            er = np.array([0.0, ca, sa])
            cdx = (x_of_t(t + 1e-4) - x_of_t(t - 1e-4)) / 2e-4
            T = np.array([cdx, -r * sa * 2 * math.pi, r * ca * 2 * math.pi])
            T = T / (np.linalg.norm(T) or 1.0)
            e2 = np.cross(T, er)
            e2 = e2 / (np.linalg.norm(e2) or 1.0)
            return (x_of_t(t), r * ca, r * sa), er, e2

        for k in range(n):
            A, B, ref = [], [], None
            for t, dst in ((k / steps, A), ((k + 1) / steps, B)):
                P, er, e2 = frame(t)
                for q in range(seg):
                    ph = 2 * math.pi * q / seg
                    d = er * math.cos(ph) + e2 * math.sin(ph)
                    dst.append((P[0] + d[0] * cable_r, P[1] + d[1] * cable_r,
                                P[2] + d[2] * cable_r))
            P, _, _ = frame((k + 0.5) / steps)
            ref = (P[0], 0.0, 0.0)
            for i in range(seg):
                j = (i + 1) % seg
                self.quad_out(A[i], A[j], B[j], B[i], ref, zone)

    # -- merge --------------------------------------------------------------
    def merge(self, other, off=(0.0, 0.0, 0.0)):
        base = len(self.v)
        for (x, y, z) in other.v:
            self.v.append((x + off[0], y + off[1], z + off[2]))
        for (a, b, c) in other.f:
            self.f.append((a + base, b + base, c + base))
        self.z.extend(other.z)
        return self

# ===========================================================================
# 1. SM_GapBirchClump -- multi-stem birch, the park's signature species
# ===========================================================================
# A Soviet park clump (берёзовая роща): 3-6 stems from one root flare, 9-15 m,
# each 22-30 cm through the base.  Bark is the identity here, because at 6 m the
# trunk is all the player can resolve -- so the lenticel bands and the black
# branch scars are modelled, not textured.
#
# SILHOUETTE READ, in the order the brief ranks it:
#   * the crown is OVOID, not a column, and the clump is asymmetric: three tall
#     stems and one short, so the top is ragged instead of a flat plate
#   * the stem flare is at the 140 cm eye, so it must read from 4 m
#   * foliage is many SMALL ragged masses at twig ends, never one smooth ball
#   * a poplar is the counter-shape (see gap_poplar), so planting reads designed
BIRCH_STEMS = [
    # (x0,   y0,   height, r0,   r1,  lean,  sway, azimuth, seed)
    (-23.0, -15.0, 1235.0, 13.6, 3.4, 78.0, 17.0, 205.0, 0),
    (21.0, -19.0, 1090.0, 12.1, 3.1, 96.0, 21.0, 118.0, 1),
    (7.0, 23.0, 1310.0, 13.0, 3.3, 62.0, 14.0, 34.0, 2),
    (-15.0, 21.0, 935.0, 10.4, 2.8, 128.0, 25.0, 301.0, 3),
]


def _branch(m, p0, p1, r0, r1, seg, zone, sag, n=5):
    """A branch path, sagging at the tip.  Returns the node list.

    Sag is a t^2 term, not a straight line: a birch limb curves continuously,
    and a straight limb at 2 cm radius reads as a wire.
    """
    pts = []
    for k in range(n + 1):
        t = k / n
        pts.append((p0[0] + (p1[0] - p0[0]) * t,
                    p0[1] + (p1[1] - p0[1]) * t,
                    p0[2] + (p1[2] - p0[2]) * t - sag * 0.5 * (t ** 2)))
    rs = [r0 + (r1 - r0) * ((k / n) ** 0.8) for k in range(n + 1)]
    m.pipe(pts, rs, seg, zone, caps=True)
    return pts


def _twig(m, p0, d, L, r, seed, zone, blob_zone, seg=4, blob_scale=1.0):
    """One outer twig plus its leaf mass.  This is what makes a crown ragged.

    `blob_scale` shrinks the leaf mass without shortening the twig, which is how
    a poplar gets density: MANY small masses, not few big ones.  The poplar's
    first crown read as a herringbone skeleton at 26 m because it had 3 masses
    per sub-limb at 17-30 cm on 400 cm limbs; raising the count and dropping the
    size is the fix, and it is the same total silhouette area for less triangle
    budget than one big blob would need.
    """
    tip = (p0[0] + d[0] * L, p0[1] + d[1] * L, p0[2] + d[2] * L)
    m.tube(p0, tip, r, max(0.35, r * 0.35), seg, zone, caps=False)
    mid = (0.5 * (p0[0] + tip[0]), 0.5 * (p0[1] + tip[1]), 0.5 * (p0[2] + tip[2]))
    br = (17.0 + 13.0 * _h01(seed)) * blob_scale
    m.blob(mid, br * 1.25, br, br * 0.72, 6, 3, blob_zone,
           rot=math.radians(360.0 * _h01(seed + 7)), jit=0.20, seed=seed)
    return tip


def gap_birch_clump():
    m = Mesh()
    # ---- root flare: a low mound, 92 cm across and 22 tall, so no stem looks
    # planted in a hole.  The flare is AT the 140 cm eye, so it is a silhouette
    # element, not a detail.
    m.lathe(0, 0, [(0, 0), (46, 0), (44, 5), (36, 11), (25, 18), (0, 22)], 12, "Bark")
    for (x0, y0, h, r0, r1, lean, sway, azim, seed) in BIRCH_STEMS:
        ca, sa = math.cos(math.radians(azim)), math.sin(math.radians(azim))
        px, py = -sa, ca
        pts, rs = [], []
        N = 10
        for k in range(N + 1):
            t = k / N
            off = lean * (t ** 1.35)
            s = sway * math.sin(t * 2.7 + seed * 1.7)
            pts.append((x0 + off * ca + px * s, y0 + off * sa + py * s,
                        18.0 + (h - 18.0) * t))
            swell = 1.0 + 0.30 * math.exp(-((t - 0.045) / 0.055) ** 2)
            rs.append((r0 + (r1 - r0) * (t ** 0.72)) * swell)
        m.pipe(pts, rs, 9, "Bark", caps=True)

        # ---- BARK: horizontal lenticels.  This is the birch signature; without
        # it a white cylinder is a fence post.  They are short DASHES, not rings.
        # The first build ran each one all the way round the stem as a closed
        # hoop, and at 3.3 m the result read as galvanised wire binders strapped
        # to a pipe -- evenly spaced, continuous, far too dark.  Real Betula
        # lenticels are horizontal dashes of varying length scattered in
        # azimuth, so 2-4 dashes of 6-19 deg each, at a hashed azimuth, is both
        # cheaper in triangles and the right read.
        nb = 13
        for i in range(nb):
            t = 0.055 + 0.50 * (i / float(nb - 1))
            k = int(round(t * N))
            p = pts[k]
            rr = rs[k] * 1.035
            nseg = 2 + int(3.0 * _h01(seed * 41 + i * 5))
            for d in range(nseg):
                a0 = 2 * math.pi * _h01(seed * 7 + i * 11 + d * 3)
                span = (0.10 + 0.22 * _h01(seed * 3 + i * 7 + d * 5 + 1)) * 2 * math.pi
                w = 0.44 + 0.20 * _h01(seed * 31 + i)
                dz = 0.5 * (_h01(seed * 17 + i * 3 + d) - 0.45)
                # walk the dash along the CYLINDER in <=14 deg sub-chords.  A
                # single long chord is a straight line between two points on the
                # stem, so its midpoint is `r*(1-cos(span/2))` INSIDE the bark:
                # at 115 deg on a 13 cm stem that is 6 cm of burial, and the
                # render came back with the lenticels reduced to disconnected
                # hooks where the chord happened to resurface.  Three sub-chords
                # keep the sagitta under 0.1 cm.
                nsub = 3
                prev = None
                for q in range(nsub + 1):
                    aa = a0 + span * q / nsub
                    pt = (p[0] + (rr + 0.30) * math.cos(aa),
                          p[1] + (rr + 0.30) * math.sin(aa), p[2] + dz)
                    if prev is not None:
                        m.tube(prev, pt, w, w, 4, "BarkDark", caps=True)
                    prev = pt

        # ---- black branch scars, 2 low per stem
        for i in range(2):
            t = 0.16 + 0.13 * i
            k = int(round(t * N))
            p = pts[k]
            d = _sph(58.0, azim + 120.0 * i + 37.0 * seed, 0.0)
            m.tube((p[0] + d[0] * rs[k] * 0.55, p[1] + d[1] * rs[k] * 0.55, p[2]),
                   (p[0] + d[0] * rs[k] * 1.12, p[1] + d[1] * rs[k] * 1.12, p[2] + 1.2),
                   3.4, 2.4, 7, "BarkDark", caps=True)

        # ---- BRANCH TIERS.  Birch carries its crown on the upper half and the
        # lower limbs droop.  4 tiers, starting at 46% of the stem.
        TIERS = ((0.46, 40.0, 3, 3.3, 205.0, 34.0),
                 (0.615, 36.0, 3, 2.7, 185.0, 29.0),
                 (0.765, 32.0, 3, 2.2, 165.0, 24.0),
                 (0.885, 27.0, 2, 1.7, 140.0, 18.0))
        for (tier, (tz, alt, nbr, br, blen, bdroop)) in enumerate(TIERS):
            k = int(round(tz * N))
            p0 = pts[k]
            for b in range(nbr):
                az = (azim + 360.0 * b / nbr + 26.0 * _h01(seed * 7 + tier * 5 + b)
                      + 40.0 * tier)
                d = _sph(alt + 14.0 * (_h01(seed + tier * 11 + b) - 0.5), az, 0.0)
                L = blen * (0.72 + 0.56 * _h01(seed * 3 + tier * 13 + b))
                p1 = (p0[0] + d[0] * L, p0[1] + d[1] * L, p0[2] + d[2] * L)
                tip = _branch(m, p0, p1, br, br * 0.30, 6, "Bark",
                              bdroop * 0.5, n=5)
                for s in range(2):
                    u = 0.50 + 0.28 * s
                    q = tip[int(round(u * (len(tip) - 1)))]
                    saz = az + (58.0 if s == 0 else -64.0) + 20.0 * (_h01(seed + b) - 0.5)
                    sd = _sph(alt + 8.0, saz, 0.0)
                    sl = L * 0.42
                    st = (q[0] + sd[0] * sl, q[1] + sd[1] * sl, q[2] + sd[2] * sl)
                    _branch(m, q, st, br * 0.34, br * 0.16, 5, "Bark", 5.0, n=3)
                    for w in range(3):
                        wt = 0.34 + 0.30 * w
                        wp = (q[0] + (st[0] - q[0]) * wt,
                              q[1] + (st[1] - q[1]) * wt,
                              q[2] + (st[2] - q[2]) * wt)
                        waz = saz + 44.0 * (w - 1) + 26.0 * (_h01(seed + w + b) - 0.5)
                        wd = _sph(alt - 10.0 + 12.0 * _h01(seed + b * 3 + w), waz, 0.0)
                        _twig(m, wp, wd, L * (0.20 + 0.10 * _h01(seed + w * 5 + b)),
                              br * 0.20, seed * 211 + tier * 17 + b * 5 + s * 3 + w,
                              "Bark", "Leaf", seg=4)
                    _twig(m, st, (sd[0], sd[1], sd[2] + 0.15), L * 0.26, br * 0.20,
                          seed * 211 + tier * 17 + b * 5 + s * 3 + 9, "Bark",
                          "Leaf" if (b + s) % 2 else "LeafPale", seg=4)
                _twig(m, tip[-1], d, L * 0.16, br * 0.18,
                      seed * 211 + tier * 17 + b * 5 + 21, "Bark",
                      "LeafPale" if (b + tier) % 2 else "Leaf", seg=4)
    return m


# ===========================================================================
# 2. SM_GapPoplar -- tall columnar poplar, the park's skyline element
# ===========================================================================
# Populus italica (тополь итальянский) is THE street and park tree of a Soviet
# city: narrow, columnar, 18-30 m, planted in rows.  It is the second half of
# gap 1 because its silhouette is the OPPOSITE shape from the birch, so the park
# reads as a designed planting rather than one species repeated.
# Bark is grey-green and VERTICALLY fissured, so the lower trunk carries shallow
# vertical ridges -- that is what separates it from the birch at 15 m.
POPLAR_H = 2020.0
POPLAR_R0 = 26.0      # 52 cm through the base
POPLAR_R1 = 6.0
POPLAR_CROWN = 640.0  # crown starts at 32% of the height, as a real one does
POPLAR_Z0 = 24.0


def _poplar_r(z):
    t = max(0.0, min(1.0, (z - POPLAR_Z0) / (POPLAR_H - POPLAR_Z0)))
    return POPLAR_R0 + (POPLAR_R1 - POPLAR_R0) * (1.0 - 0.72 * (t ** 1.55))


def gap_poplar():
    m = Mesh()
    m.lathe(0, 0, [(0, 0), (44, 0), (42, 7), (34, 16), (30, 28)], 12, "Poplar")
    N = 13
    pts, rs = [], []
    for k in range(N + 1):
        t = k / N
        z = POPLAR_Z0 + (POPLAR_H - POPLAR_Z0) * t
        s = math.sin(t * 1.9) * 3.2 * t     # a Lombardy poplar is not a lathe
        pts.append((s * 0.7, s * 0.4, z))
        rs.append(_poplar_r(z))
    m.pipe(pts, rs, 12, "Poplar", caps=True)
    # upper trunk paler: a real poplar's bark lightens with height
    m.pipe(pts[8:], [r * 0.99 for r in rs[8:]], 12, "PoplarLt", caps=True)

    # ---- vertical fissures on the lower 9 m, 26 shallow ridges in two bands
    for i in range(26):
        a = 2 * math.pi * i / 26 + 0.09
        for (za, zb) in ((30.0, 470.0), (455.0, 900.0)):
            ra = _poplar_r(za) * 1.005
            rb = _poplar_r(zb) * 1.02
            m.tube((ra * math.cos(a), ra * math.sin(a), za),
                   (rb * math.cos(a), rb * math.sin(a), zb),
                   1.5, 1.0, 4, "BarkDark", caps=False)

    # ---- crown: 30 upright limbs on the golden angle, hugging the trunk.
    # 52-70 deg above horizontal is the Lombardy habit; anything shallower makes
    # it read as a generic round tree, which is the failure mode here.  L is set
    # from the crown WIDTH, not guessed: a real P. italica is 4-5 m across at
    # mid-crown, so at 61 deg mean a limb must reach 420 cm, not 194.  The first
    # build used 194 and produced a 1.98 m-wide pole -- a mast, not a tree.
    NB = 30
    for i in range(NB):
        t = (POPLAR_CROWN + (POPLAR_H - POPLAR_CROWN)
             * (i / float(NB - 1)) ** 0.92) / POPLAR_H
        k = int(round(t * N))
        p0 = pts[k]
        alt = 52.0 + 18.0 * _h01(i * 5)
        az = i * 137.508 + 22.0 * (_h01(i) - 0.5)
        d = _sph(alt, az, 0.0)
        ct = max(0.0, min(1.0, (p0[2] - POPLAR_CROWN) / (POPLAR_H - POPLAR_CROWN)))
        env = math.sin(ct ** 0.75 * math.pi) ** 0.85     # crown envelope
        L = 44.0 + 376.0 * env
        br = 3.4 - 1.7 * ct
        p1 = (p0[0] + d[0] * L, p0[1] + d[1] * L, p0[2] + d[2] * L)
        tip = _branch(m, p0, p1, br, br * 0.30, 5, "Poplar", 3.0, n=4)
        # FOUR sub-limbs of FOUR twigs each, with SMALL masses.  A Lombardy
        # poplar's crown is a dense column of small leaves, so density comes from
        # the count, not the size of each mass; 3 subs x 3 twigs at 17-30 cm left
        # the 26 m silhouette as a see-through herringbone.
        for s in range(4):
            u = 0.30 + 0.22 * s
            q = tip[min(len(tip) - 1, int(round(u * (len(tip) - 1))))]
            saz = az + 46.0 * (s - 1.5) + 18.0 * (_h01(i * 3 + s) - 0.5)
            sd = _sph(alt - 4.0 + 10.0 * _h01(i + s * 9), saz, 0.0)
            sl = L * (0.44 - 0.05 * s)
            st = (q[0] + sd[0] * sl, q[1] + sd[1] * sl, q[2] + sd[2] * sl)
            _branch(m, q, st, br * 0.36, br * 0.16, 4, "Poplar", 2.0, n=3)
            for w in range(4):
                wt = 0.26 + 0.25 * w
                wp = (q[0] + (st[0] - q[0]) * wt,
                      q[1] + (st[1] - q[1]) * wt,
                      q[2] + (st[2] - q[2]) * wt)
                waz = saz + 32.0 * (w - 1.5)
                wd = _sph(alt - 12.0 + 14.0 * _h01(i * 7 + w), waz, 0.0)
                _twig(m, wp, wd, sl * (0.34 + 0.18 * _h01(i + w * 3)), br * 0.22,
                      i * 313 + s * 11 + w, "Poplar", "PoplarLeaf", seg=4,
                      blob_scale=0.62)
            _twig(m, st, (sd[0], sd[1], sd[2] + 0.2), sl * 0.30, br * 0.20,
                  i * 313 + s * 11 + 7, "Poplar", "PoplarLeaf", seg=4, blob_scale=0.62)
        _twig(m, tip[-1], d, L * 0.22, br * 0.18, i * 313 + 17,
              "Poplar", "PoplarLeaf", seg=4, blob_scale=0.62)
    # leader shoot: the point the top of a columnar poplar always has
    m.tube((pts[-1][0], pts[-1][1], POPLAR_H - 30.0),
           (pts[-1][0] + 4.0, pts[-1][1] + 2.0, POPLAR_H), 2.6, 1.0, 5,
           "Poplar", caps=True)
    return m

# ===========================================================================
# 3. SM_GapSignPost -- park waymarker, 1970s municipal steel
# ===========================================================================
# A Soviet park waymarker (указатель): a 6 cm steel tube socketed in a concrete
# collar, painted identification band, pressed-steel arrow plate, domed cap.
# 221 cm total, so it clears the 140 cm eye and reads from the park gate.
SP_H = 221.0
SIGP_ARROW_Z = 168.0


def gap_sign_post():
    m = Mesh()
    # ---- concrete socket collar: three stepped courses, 34 cm square
    m.box((-17, -17, 0), (17, 17, 6), "Stone")
    m.box((-15, -15, 6), (15, 15, 16), "Stone")
    m.box((-13.5, -13.5, 16), (13.5, 13.5, 18.5), "Stone")
    # ---- 6 cm tube, socketed 6.5 cm into the collar
    m.tube((0, 0, 12.0), (0, 0, 206.0), 3.1, 2.9, 12, "Iron")
    # base flange + 4 bolt heads: municipal posts are bolted, not cast in
    m.lathe(0, 0, [(0, 18.5), (8.0, 18.5), (8.0, 21.5), (5.0, 24.0), (0, 24.0)],
            12, "Iron")
    for i in range(4):
        a = math.radians(45.0 + 90.0 * i)
        m.lathe(6.0 * math.cos(a), 6.0 * math.sin(a),
                [(0, 21.0), (1.5, 21.0), (1.5, 24.0), (0, 24.0)], 6, "IronLt")
    # ---- painted identification band, park green, 30 cm
    m.lathe(0, 0, [(3.05, 150.0), (3.35, 151.0), (3.35, 179.0), (3.05, 180.0)],
            12, "Paint")
    # ---- ARROW PLATE: pressed steel 46 long x 13 tall x 1.2 thick, point to -X.
    # The 34-degree point is the whole reason the object exists, so the outline is
    # a real arrowhead -- a 7-gon with a shaft and a triangular head, not a
    # rectangle.  The first outline repeated a vertex at the head's shoulder and
    # left a black wedge at the tail; prism() fans a cap from the centroid, and a
    # repeated vertex there is a zero-area fan slice.
    back = [(-23.5, -7.0), (8.0, -7.0), (8.0, -10.0), (23.5, 0.0),
            (8.0, 10.0), (8.0, 7.0), (-23.5, 7.0)]
    m.prism([(p[0], p[1] + SIGP_ARROW_Z) for p in back], -3.5, -2.7, "XZ", "Iron")
    face = [(-20.0, -5.2), (7.0, -5.2), (7.0, -7.6), (19.0, 0.0),
            (7.0, 7.6), (7.0, 5.2), (-20.0, 5.2)]
    m.prism([(p[0], p[1] + SIGP_ARROW_Z) for p in face], -4.1, -3.5, "XZ", "IronLt")
    # two painted direction bars on the face
    m.prism([(-18.0, SIGP_ARROW_Z - 2.4), (-4.0, SIGP_ARROW_Z - 2.4),
             (-4.0, SIGP_ARROW_Z + 2.4), (-18.0, SIGP_ARROW_Z + 2.4)],
            -4.4, -4.1, "XZ", "Paint")
    m.prism([(1.0, SIGP_ARROW_Z - 2.4), (7.0, SIGP_ARROW_Z - 2.4),
            (7.0, SIGP_ARROW_Z + 2.4), (1.0, SIGP_ARROW_Z + 2.4)],
            -4.4, -4.1, "XZ", "Paint")
    # two mounting brackets tying the plate to the tube
    for px in (-16.0, 4.0):
        m.box((px - 2.0, -3.4, SIGP_ARROW_Z - 2.5), (px + 2.0, -0.4, SIGP_ARROW_Z + 2.5),
              "Iron")
    # ---- cap: collar, dome, brass finial
    m.lathe(0, 0, [(0, 206.0), (3.2, 206.0), (3.2, 210.0), (4.4, 212.0),
                   (4.4, 214.0), (3.0, 214.0)], 12, "Iron")
    m.lathe(0, 0, [(0, 214.0), (3.0, 214.0), (3.6, 215.6), (3.0, 217.0),
                   (1.4, 218.0), (0, 218.2)], 10, "IronLt")
    m.lathe(0, 0, [(0, 218.0), (1.7, 218.3), (2.0, 219.4), (1.6, 220.4),
                   (0, SP_H)], 8, "Brass")
    return m


# ===========================================================================
# 4. SM_GapNameBoard -- the park's name board
# ===========================================================================
# Two 5.6 cm posts to 250 cm, a 100 x 62 cm welded steel frame carrying a 90 x 52
# enamel plaque, and the pressed rain hood every Soviet park board had.
#
# The plaque is a BLANK PLATE ON PURPOSE.  The brief requires the frame and the
# post to be real 1970s municipal hardware and lets the Cyrillic be a decal, and
# fake letterforms built out of bars are worse than no text at all.  What the
# model does provide is the rebated inner edge that holds the plaque 1.2 cm back
# from the frame face -- that shadow line is what a decal needs to sit in.
NB_X = 45.0
NB_TOP = 250.0
NB_FW, NB_FH = 100.0, 62.0
NB_FZ = 152.0          # frame bottom
NB_M = 5.0             # frame member section


def gap_name_board():
    m = Mesh()
    for sx in (-NB_X, NB_X):
        m.box((-16, -16, 0), (16, 16, 6), "Stone")
        m.box((-14, -14, 6), (14, 14, 15), "Stone")
        m.box((-12.5, -12.5, 15), (12.5, 12.5, 17.5), "Stone")
        m.box((sx - 9, -9, 17.5), (sx + 9, 9, 22.0), "Iron")     # base plate
        for (bx, by) in ((-6.0, -6.0), (6.0, -6.0), (-6.0, 6.0), (6.0, 6.0)):
            m.lathe(sx + bx, by, [(0, 22.0), (1.6, 22.0), (1.6, 25.5), (0, 25.5)],
                    6, "IronLt")
        m.tube((sx, 0, 20.0), (sx, 0, NB_TOP - 6.0), 2.8, 2.7, 12, "Iron")
        m.lathe(sx, 0, [(0, NB_TOP - 6.0), (3.3, NB_TOP - 6.0), (3.6, NB_TOP - 3.0),
                        (2.6, NB_TOP - 0.6), (0, NB_TOP)], 12, "Iron")
    z0, z1 = NB_FZ, NB_FZ + NB_FH
    m.box((-NB_FW / 2, -2.5, z0), (-NB_FW / 2 + NB_M, 2.5, z1), "Paint")
    m.box((NB_FW / 2 - NB_M, -2.5, z0), (NB_FW / 2, 2.5, z1), "Paint")
    m.box((-NB_FW / 2, -2.5, z0), (NB_FW / 2, 2.5, z0 + NB_M), "Paint")
    m.box((-NB_FW / 2, -2.5, z1 - NB_M), (NB_FW / 2, 2.5, z1), "Paint")
    # rebate lip all round, holding the plaque 1.2 cm behind the frame face
    iw, ih = NB_FW - 2 * NB_M, NB_FH - 2 * NB_M
    for (a, b) in ((-iw / 2, -iw / 2 + 1.6), (iw / 2 - 1.6, iw / 2)):
        m.box((a, -2.5, z0 + NB_M), (b, -1.3, z1 - NB_M), "IronLt")
    for (a, b) in ((z0 + NB_M, z0 + NB_M + 1.6), (z1 - NB_M - 1.6, z1 - NB_M)):
        m.box((-iw / 2, -2.5, a), (iw / 2, -1.3, b), "IronLt")
    # the enamel plaque: 90 x 52, 1.4 thick, recessed 1.2.  Its front face sits
    # 0.4 BEHIND the rebate lip's back plane rather than exactly on it: two boxes
    # that ABUT share a face plane, and two coplanar faces z-fight.  The first
    # build had both at y = -1.3 and the front elevation came back speckled with
    # black dots across the plaque.  Overlapping solids never z-fight; abutting
    # ones always do.  The anti-weld epsilon does not help -- it separates
    # VERTICES, and here the two faces stay coplanar at 0.02 cm, which is exactly
    # the depth range where the rasteriser's tie-break flips per pixel.
    m.box((-45.0, -1.7, z0 + 6.6), (45.0, -0.3, z1 - 6.6), "Sign")
    # ---- RAIN HOOD: a quarter-ellipse sheet over the frame, projecting 15 cm,
    # 0.7 thick so it is a shell and not a card, with a drip lip and 2 stays.
    HY0, HY1 = -2.5, 15.0
    HZ = z1 + 0.4
    NS = 7
    for i in range(NS):
        t0, t1 = i / float(NS), (i + 1) / float(NS)
        y0 = HY0 + (HY1 - HY0) * t0
        y1 = HY0 + (HY1 - HY0) * t1
        z0h = HZ - 8.2 * math.sin(t0 * math.pi / 2) ** 1.25
        z1h = HZ - 8.2 * math.sin(t1 * math.pi / 2) ** 1.25
        x0, x1 = -NB_FW / 2 - 3.0, NB_FW / 2 + 3.0
        m.quad((x0, y0, z0h), (x1, y0, z0h), (x1, y1, z1h), (x0, y1, z1h), "Iron")
        m.quad((x0, y0, z0h - 0.7), (x1, y0, z0h - 0.7),
               (x1, y1, z1h - 0.7), (x0, y1, z1h - 0.7), "Iron")
        m.quad((x0, y1, z1h), (x1, y1, z1h), (x1, y1, z1h - 0.7),
               (x0, y1, z1h - 0.7), "Iron")
    m.box((x0, HY1 - 1.2, HZ - 9.6), (x1, HY1 + 0.4, HZ - 0.4), "Iron")
    for sx in (-NB_X + 4.0, NB_X - 4.0):
        m.tube((sx, -2.0, z1 - 14.0), (sx, 12.0, HZ - 6.4), 1.5, 1.3, 5, "Iron")
    # gusset where each hood stay meets the frame head
    for sx in (-NB_X, NB_X):
        m.prism([(sx, z1 - 15.0), (sx + 13.0, z1 - 15.0), (sx, z1 - 1.0)],
                -2.6, -2.0, "XZ", "Iron")
    return m


# ===========================================================================
# 5. SM_GapRulesBoard -- the park's rules plate
# ===========================================================================
# One post, portrait frame 62 x 88 glazed, raked back 9 degrees under a pressed
# gable cap, glazed panel between 100 and 188 cm.  The rake is the design: a
# vertical glass plate outdoors is unreadable in rain.  206 cm total.
RB_FW, RB_FH, RB_T = 62.0, 88.0, 3.6
RB_Z0, RB_Z1 = 100.0, 188.0
RB_RAKE = 9.0


def gap_rules_board():
    m = Mesh()
    m.box((-18, -18, 0), (18, 18, 6), "Stone")
    m.box((-15.5, -15.5, 6), (15.5, 15.5, 16), "Stone")
    m.box((-14, -14, 16), (14, 14, 18.5), "Stone")
    m.box((-9, -9, 18.5), (9, 9, 23.0), "Iron")
    for (bx, by) in ((-6.0, -6.0), (6.0, -6.0), (-6.0, 6.0), (6.0, 6.0)):
        m.lathe(bx, by, [(0, 23.0), (1.6, 23.0), (1.6, 26.5), (0, 26.5)], 6, "IronLt")
    m.tube((0, 0, 20.0), (0, 0, 196.0), 2.8, 2.6, 12, "Iron")
    m.lathe(0, 0, [(0, 196.0), (3.2, 196.0), (3.5, 199.0), (2.5, 202.0), (0, 203.0)],
            12, "Iron")
    m.lathe(0, 0, [(0, 203.0), (1.8, 203.4), (2.1, 204.6), (1.6, 205.6), (0, 206.0)],
            8, "Brass")

    # The frame is authored upright and then raked 9 degrees about the post axis
    # at z=100, so the head leans 13.8 cm clear of the post and the foot does not
    # move.  Authoring it in place means transposing six z values by hand.
    with m.frame(_rotx(RB_RAKE), (0.0, 0.0, RB_Z0)):
        with m.frame(None, (0.0, 0.0, -RB_Z0)):
            hx, t = RB_FW / 2, RB_T
            m.box((-hx, -1.8, RB_Z0), (-hx + t, 1.8, RB_Z1), "Paint")
            m.box((hx - t, -1.8, RB_Z0), (hx, 1.8, RB_Z1), "Paint")
            m.box((-hx, -1.8, RB_Z0), (hx, 1.8, RB_Z0 + t), "Paint")
            m.box((-hx, -1.8, RB_Z1 - t), (hx, 1.8, RB_Z1), "Paint")
            # glazed panel, recessed, and OVERLAPPING the rebate fillets rather
            # than abutting them (see gap_name_board: abutting solids z-fight)
            m.box((-hx + t, -1.65, RB_Z0 + t), (hx - t, -0.7, RB_Z1 - t), "Glass")
            m.box((-hx + t, -1.9, RB_Z0 + t), (hx - t, -1.4, RB_Z0 + t + 1.4), "IronLt")
            m.box((-hx + t, -1.9, RB_Z1 - t - 1.4), (hx - t, -1.4, RB_Z1 - t), "IronLt")
            # ---- pressed gable cap, 9 cm tall, 8 cm deep, sheet 0.7
            gx0, gx1 = -hx - 4.0, hx + 4.0
            gz0, gz1, gd = RB_Z1 - 1.0, RB_Z1 + 8.0, 8.0
            m.quad((gx0, 0.0, gz0), (gx1, 0.0, gz0), (gx1, 0.0, gz1), (gx0, 0.0, gz1),
                   "Iron")
            m.quad((gx0, gd, gz0), (gx1, gd, gz0), (gx1, gd, gz1), (gx0, gd, gz1), "Iron")
            m.quad((gx0, 0.0, gz0), (gx0, gd, gz0), (gx0, gd, gz1), (gx0, 0.0, gz1), "Iron")
            m.quad((gx1, 0.0, gz0), (gx1, gd, gz0), (gx1, gd, gz1), (gx1, 0.0, gz1), "Iron")
            # the two pitched slopes, front and back
            m.quad((gx0, 0.0, gz1), (gx1, 0.0, gz1), (gx1, gd, gz0 - 2.0),
                   (gx0, gd, gz0 - 2.0), "Iron")
            m.quad((gx0, 0.0, gz1), (gx1, 0.0, gz1), (gx1, gd, gz1 + 1.0),
                   (gx0, gd, gz1 + 1.0), "Iron")
            m.quad((gx0, gd, gz0 - 2.0), (gx1, gd, gz0 - 2.0), (gx1, gd, gz1),
                   (gx0, gd, gz1), "Iron")
            m.quad((gx0, 0.0, gz1), (gx0, 0.0, gz0), (gx0, gd, gz0 - 2.0),
                   (gx0, gd, gz1), "Iron")
            m.quad((gx1, 0.0, gz1), (gx1, 0.0, gz0), (gx1, gd, gz0 - 2.0),
                   (gx1, gd, gz1), "Iron")
            m.box((gx0 - 1.0, -1.0, gz0 - 2.6), (gx1 + 1.0, gd + 1.0, gz0 - 2.0), "Iron")
            # latch hook at the foot of the frame
            m.tube((0.0, -1.9, 102.0), (0.0, -4.6, 102.0), 1.1, 1.1, 5, "IronLt")
            m.tube((0.0, -4.6, 102.0), (0.0, -4.6, 106.0), 1.1, 1.1, 5, "IronLt")
    return m

# ===========================================================================
# 6. SM_GapCableSpool -- wooden cable drum, factory + park
# ===========================================================================
# A Soviet site drum (кабельный барабан): two plank flanges with steel rim bands
# and radial straps, a 36 cm barrel with a through bore, and a PARTLY USED coil
# of heavy power cable in three layers.
#
# AXIS MATH, and this is the whole reason the numbers look the way they do.
# Cable is 4.0 cm through, so one layer advances 4.2 cm per turn.  A 56 cm
# barrel therefore holds 12 turns -- NOT 30, because 30 turns would need 126 cm
# of barrel.  Getting that backwards (30 fat turns bunched on a short barrel) is
# the classic cable-spool tell, and the first build of this file had it.
# So: flange 120, barrel 56, cable 4.0, 12+12+8 turns.  The wound package
# reaches r 30.6, i.e. 51% of the flange radius -- which is exactly what a
# half-used site drum looks like, and it leaves bare barrel visible at both ends.
SP_RF = 60.0        # flange radius (120 dia)
SP_BAR = 56.0       # barrel length
SP_FT = 4.5         # flange thickness
SP_RBR, SP_RBORE = 18.0, 6.5
SP_CAB = 2.0        # cable radius -> 4.0 dia
SP_PITCH = 4.2
SP_ZC = SP_RF       # axis height: a 120 drum rests on its rim, so zmin == 0
SP_LAYERS = ((20.2, 12), (24.4, 12), (28.6, 8))     # (wrap radius, turns)


def gap_cable_spool():
    m = Mesh()
    for sx in (-1, 1):
        fx = sx * (SP_BAR / 2 + 3.0 + SP_FT / 2)
        # ---- flange disc, solid, 4.5 thick, chamfered rim
        m.lathe_x(fx, 0.0, SP_ZC,
                  [(0.0, -SP_FT / 2), (SP_RF - 1.2, -SP_FT / 2),
                   (SP_RF, -SP_FT / 2 + 1.2), (SP_RF, SP_FT / 2 - 1.2),
                   (SP_RF - 1.2, SP_FT / 2), (0.0, SP_FT / 2)], 28, "WoodLt")
        # ---- steel rim band, 3.2 radial x 2.8 axial, on BOTH faces
        for sgn in (-1, 1):
            m.lathe_x(fx + sgn * (SP_FT / 2 + 1.4), 0.0, SP_ZC,
                      [(SP_RF - 3.2, -1.4), (SP_RF + 0.3, -1.4),
                       (SP_RF + 0.3, 1.4), (SP_RF - 3.2, 1.4),
                       (SP_RF - 3.2, -1.4)], 28, "Iron")
        # ---- 3 steel radial straps on the outer face, and 8 plank seams.
        # A Z-rotated box cannot reach a vertical disc, so both are emitted in a
        # rotX frame centred on the flange axis.
        ox = sx * SP_FT / 2
        for i in range(3):
            with m.frame(_rotx(120.0 * i + 26.0), (fx + ox, 0.0, SP_ZC)):
                m.box((0.0 if sx > 0 else -1.1, 9.0, -0.55),
                      (1.1 if sx > 0 else 0.0, SP_RF - 3.4, 0.55), "Iron")
        for i in range(8):
            with m.frame(_rotx(45.0 * i + 22.5), (fx + ox, 0.0, SP_ZC)):
                m.box((0.0 if sx > 0 else -0.30, 15.0, -1.8),
                      (0.30 if sx > 0 else 0.0, SP_RF - 1.6, -0.05), "WoodDark")
        # ---- stencil block on the outer face: a painted rectangle, deliberately
        # NOT fake letterforms.  A bar-built fake word is worse than no word.
        with m.frame(None, (fx + sx * (SP_FT / 2 + 0.18), 0.0, SP_ZC)):
            m.box((-0.13, -19.0, 24.0), (0.13, 19.0, 45.0), "Paint")
            m.box((-0.13, -19.0, 21.0), (0.13, 19.0, 22.6), "Paint")
    # ---- barrel: 56 long, r 18, 6.5 through bore so the drum reads as a drum
    # and not a solid roller, and it protrudes 3 cm past each flange.
    m.lathe_x(0.0, 0.0, SP_ZC,
              [(SP_RBORE, -SP_BAR / 2 - 3.0), (SP_RBR, -SP_BAR / 2 - 3.0),
               (SP_RBR, SP_BAR / 2 + 3.0), (SP_RBORE, SP_BAR / 2 + 3.0),
               (SP_RBORE, -SP_BAR / 2 - 3.0)], 20, "Wood")
    for bx in (-21.0, -7.0, 7.0, 21.0):
        m.lathe_x(bx, 0.0, SP_ZC,
                  [(SP_RBR - 0.2, -1.5), (SP_RBR + 0.9, -1.5),
                   (SP_RBR + 0.9, 1.5), (SP_RBR - 0.2, 1.5),
                   (SP_RBR - 0.2, -1.5)], 20, "Iron")
    # ---- the coil.  x advances SP_PITCH per TURN, and `t` is in turns, so
    # x_of_t(t) = x_lo + SP_PITCH * t is the only correct form.
    x_lo = -SP_BAR / 2 + 1.0
    with m.frame(None, (0.0, 0.0, SP_ZC)):
        for li, (r, turns) in enumerate(SP_LAYERS):
            m.coil(lambda t, adv=SP_PITCH, x0=x_lo: x0 + adv * t,
                   r, turns, SP_CAB, seg=5, steps=8, zone="Cable", phase=li * 0.31)
    # ---- the loose end: leaves the outer layer tangentially, drops to the
    # ground and coils once on the tarmac.  This is the detail that says CABLE,
    # and it is the whole difference between a drum and a barrel on its side.
    r0, turns0 = SP_LAYERS[-1]
    a0 = 2 * math.pi * turns0 + 0.62
    start = (x_lo + SP_PITCH * turns0, r0 * math.cos(a0), SP_ZC + r0 * math.sin(a0))
    path = []
    n = 11
    for i in range(n + 1):
        t = i / n
        path.append((start[0] + 100.0 * t,
                     start[1] - 36.0 * t * t,
                     start[2] - (start[2] - SP_CAB - 0.3) * (t ** 1.45)))
    m.pipe(path, [SP_CAB] * len(path), 6, "Cable", caps=True)
    loop = []
    for i in range(19):
        a = math.pi * 1.5 * i / 18.0
        loop.append((start[0] + 118.0 + 34.0 * math.cos(a),
                     start[1] - 36.0 - 34.0 * math.sin(a), SP_CAB + 0.3))
    m.pipe(loop, [SP_CAB] * len(loop), 6, "Cable", caps=True)
    return m

# ===========================================================================
# 7. SM_GapRadiator -- cast-iron sectional radiator.  The hardest gap.
# ===========================================================================
# GEOMETRY BRIEF.  The brief calls a plain box a fail, so the PROFILE is the asset:
#
#   * A Soviet apartment radiator is a HORIZONTAL RUN OF VERTICAL SECTIONS, not a
#     stack of horizontal rings.  "A column of repeated sections with a top
#     manifold and a valve" is that run seen end-on.
#   * SECTION 75 mm wide, 115 mm deep, 540 mm tall, with TWO deep vertical
#     grooves in the front face.  The grooves are the whole read: they are what
#     makes ten columns a CAST IRON RADIATOR and not a corrugation.  12.5 mm
#     groove depth on a 75 mm pitch reads at 3 m; 2 mm does not.
#   * PITCH 75 mm, 10 SECTIONS -> 750 mm overall, which is the real size of a
#     10-section RS-1, the commonest Soviet flat radiator.
#   * HEIGHT 612 mm total: 520 of body plus 80 of cast feet, with the top
#     manifold standing 10 mm proud of the section heads.  The home sill is
#     MEASURED at 860 mm (BUILD_TOWER_HOME.md:128), so 248 mm of air sits under
#     the sill, which is how a Soviet flat looks, and 2500 - 612 = 1888 mm of
#     clear ceiling, so the 164 cm capsule passes under it.
#   * TOP AND BOTTOM MANIFOLD.  The top one sits INSIDE the section depth
#     (y = +1.6) and 10 mm proud of the heads, so it reads as a continuous cap
#     rail from the front; the bottom one sits BEHIND them (y = +6.4), which is
#     where a real one is.  The first build put BOTH at the back, and the
#     consequence was measurable: the brief's "top manifold" was completely
#     invisible in the front elevation -- the render showed a row of ten
#     separate fluted columns with no horizontal member tying them together at
#     all, which is the one thing a radiator silhouette must have.
#   * VALVE: a cast-iron angle radiator valve outboard of the right-hand end,
#     fed by a tail UP FROM THE FLOOR at the front, with a DOMED four-lobe
#     ("ромашка") handwheel.  A FLAT wheel is edge-on from the front and
#     invisible -- the dome is the only reason the valve reads at all.  The
#     first build's wheel was 9 cm across on a 1 cm stem, which read as a
#     mushroom on a lamp stand, not a valve.
#   * Also modelled: the outlet tail with a hex union, a brass air-bleed screw
#     at the head of the far end, 4 cast feet, and 10 stubs into the bottom
#     manifold.  Everything cast is ONE zone: a two-tone radiator reads as two
#     objects, which the first build's light-body / dark-feet did.
RAD_NSEC = 10
RAD_PITCH = 7.5
RAD_W = RAD_NSEC * RAD_PITCH          # 75.0 cm
RAD_D = 11.5
RAD_Z0 = 8.0                         # top of the feet
RAD_Z1 = 60.2                        # head of the body
RAD_MAN_TOP = (1.6, 58.6, 2.6)       # y, z, radius -> head 61.2, so 61.2 total
RAD_MAN_BOT = (6.4, 11.5, 1.9)       # y, z, radius (behind the sections)
RAD_VX = RAD_W / 2 + 5.6             # valve centre X
RAD_VY = 1.0                         # valve centre Y, at the FRONT
RAD_FOOT_X = (-30.0, -10.0, 10.0, 30.0)
RAD_IRON = "IronLt"


def _rad_outline(w, d, rc=0.45, gd=1.50, n=3):
    """Cross-section of one radiator section, in XY, CCW.

    A rounded rectangle whose front (-Y) face carries two deep grooves.  Every
    front-face x is derived as a FRACTION of the flat width left after the corner
    radius, never as a literal, for a reason the first render proved: on a 75 mm
    section a 15 mm corner radius leaves only 45 mm of flat front, and the
    hand-written groove x values (-2.70 and -1.65) fell OUTSIDE it.  The outline
    then went left, then right, and the two edge "ribs" degenerated into 4.5 mm
    slivers that shaded as thin black scars down both sides of every section.
    A monotonic walk over the flat width cannot do that.

    The groove is laid out as outer wall / FLAT FLOOR / inner wall, and the floor
    has to be explicitly wide.  The second render failed here: the groove's total
    width was 11 mm but only 2.5 mm of it was flat, the rest being two steep
    45-degree shoulders, so at 10 px/cm each groove resolved to a 2-3 px BLACK
    LINE and the section read as a smooth rib with a scratch down it.  A cast
    channel needs a lit floor to read as a channel.

    Result per 75 mm section: 4.5 mm cast corner radius, one 15 mm channel each
    side of a 21 mm central rib, 6.4 mm of lit floor per channel, 15 mm deep,
    with 6.4 mm edge ribs.  15 mm of depth on a 75 mm pitch reads at 3 m; 2 mm
    does not.
    """
    hw, hd = w * 0.5, d * 0.5
    x0, x1 = -(hw - rc), (hw - rc)
    span = x1 - x0
    edge = 0.100 * span          # outer edge rib
    wall = 0.040 * span          # the groove's own side wall, in plan
    groove = 0.235 * span        # groove total width, walls included
    gL = x0 + edge
    gR = x1 - edge
    P = [(x0, -hd), (gL, -hd)]
    # The two channels.  sgn points each groove INWARD, toward the section's
    # centre line.  Both directions of this were got wrong in the first two
    # attempts and both looked like a plausible model, so the reasons are worth
    # keeping: (a) iterating `(gL, -gR)` put both grooves on the LEFT edge,
    # because gR is already positive -- the outline self-intersected and the loft
    # silently became a flat plate; (b) deriving sgn from the SIGN of g made each
    # groove step OUTWARD, off the section entirely, because the LEFT groove also
    # has to move in +x to head for the centre.  Inward is not the same as
    # positive, and "mirror the other one" is not a rule.
    for gi, (g, sgn) in enumerate(((gL, 1.0), (gR, -1.0))):
        if gi:
            # the CENTRAL RIB's top face, between the two channels.  Omitting it
            # makes the outline leap from the left channel's exit to the right
            # channel's mouth, so the front face has a single 25 mm-wide channel
            # and a self-intersection -- caught by _assert_simple_polygon, not by
            # eye.  It goes BEFORE the second channel's descent, and only there:
            # the same point after the channel is a duplicate vertex.
            P.append((g + sgn * groove, -hd))
        P += [(g + sgn * wall, -hd + gd),
              (g + sgn * (groove - wall), -hd + gd),
              (g + sgn * groove, -hd)]
    P += [(x1, -hd)]
    for k in range(1, n + 1):
        a = -math.pi / 2 + (math.pi / 2) * k / n
        P.append((hw - rc + rc * math.cos(a), -hd + rc + rc * math.sin(a)))
    P.append((hw, hd - rc))
    for k in range(1, n + 1):
        a = (math.pi / 2) * k / n
        P.append((hw - rc + rc * math.cos(a), hd - rc + rc * math.sin(a)))
    P.append((x0, hd))
    for k in range(1, n + 1):
        a = math.pi / 2 + (math.pi / 2) * k / n
        P.append((x0 + rc + rc * math.cos(a), hd - rc + rc * math.sin(a)))
    P.append((-hw, -hd + rc))
    for k in range(1, n + 1):
        a = math.pi + (math.pi / 2) * k / n
        P.append((x0 + rc + rc * math.cos(a), -hd + rc + rc * math.sin(a)))
    # the deepest plane is the groove floors; both must be present and on
    # opposite sides of the centre line, and that is what the last two lines of
    # _assert_simple_polygon check
    _assert_simple_polygon(P, hw, hd)
    return P


def _assert_simple_polygon(P, hw, hd, eps=1e-9):
    """A radiator section outline must be SIMPLE (no self-intersection) and inside
    its own bounding box.  Both invariants are load-bearing and neither is caught
    by the mesh code: a self-intersecting outline lofts into a concave, folded
    tube, and the z-buffer resolves that to what looks like a flat plate.  Two
    of these were shipped to the renderer before this function existed.

    The earlier monotonicity check was too weak to help: it only compared points
    while they sat exactly on the front plane, so it stopped at the first groove
    wall -- which is precisely where both bugs lived.
    """
    n = len(P)
    for i, (x, y) in enumerate(P):
        if abs(x) > hw + eps or abs(y) > hd + eps:
            raise AssertionError("radiator outline point %d (%r) is outside the "
                                 "section box (+-%.3f, +-%.3f)" % (i, (x, y), hw, hd))
    for i in range(len(P)):
        if P[i] == P[(i + 1) % n]:
            raise AssertionError("duplicate consecutive outline vertex %r" % (P[i],))
    for i in range(n):
        a0, a1 = P[i], P[(i + 1) % n]
        for j in range(i + 1, n):
            if j == i or (j + 1) % n == i or (i + 1) % n == j:
                continue
            b0, b1 = P[j], P[(j + 1) % n]
            if (max(a0[0], a1[0]) < min(b0[0], b1[0]) - eps
                    or max(b0[0], b1[0]) < min(a0[0], a1[0]) - eps):
                continue
            if (max(a0[1], a1[1]) < min(b0[1], b1[1]) - eps
                    or max(b0[1], b1[1]) < min(a0[1], a1[1]) - eps):
                continue
            d1 = _cross2(a0, a1, b0)
            d2 = _cross2(a0, a1, b1)
            d3 = _cross2(b0, b1, a0)
            d4 = _cross2(b0, b1, a1)
            if ((d1 > eps and d2 < -eps) or (d1 < -eps and d2 > eps)) and \
               ((d3 > eps and d4 < -eps) or (d3 < -eps and d4 > eps)):
                raise AssertionError("radiator outline self-intersects: edges "
                                     "%d %r-%r and %d %r-%r" % (i, a0, a1, j, b0, b1))
    # and both channels must have a floor, i.e. there must be at least two
    # points on the deepest plane -- one groove only gives one pair
    _assert_simple_polygon(P, hw, hd)


def _assert_simple_polygon(P, hw, hd, eps=1e-9):
    """A radiator section outline must be SIMPLE (no self-intersection), inside
    its own bounding box, and have a floor in BOTH channels.  All three are
    load-bearing and none is caught by the mesh code: a self-intersecting outline
    lofts into a concave, folded tube, and the z-buffer resolves that to what
    looks like a flat plate.  Four of these were shipped to the renderer before
    this function existed.

    The earlier monotonicity check was too weak to help: it only compared points
    while they sat exactly on the front plane, so it stopped at the first groove
    wall -- which is precisely where three of the four bugs lived.
    """
    n = len(P)
    for i, (x, y) in enumerate(P):
        if abs(x) > hw + eps or abs(y) > hd + eps:
            raise AssertionError("radiator outline point %d (%r) is outside the "
                                 "section box (+-%.3f, +-%.3f)" % (i, (x, y), hw, hd))
    for i in range(n):
        if P[i] == P[(i + 1) % n]:
            raise AssertionError("duplicate consecutive outline vertex %r" % (P[i],))
    for i in range(n):
        a0, a1 = P[i], P[(i + 1) % n]
        for j in range(i + 1, n):
            if (j + 1) % n == i or (i + 1) % n == j:
                continue
            b0, b1 = P[j], P[(j + 1) % n]
            if (max(a0[0], a1[0]) < min(b0[0], b1[0]) - eps
                    or max(b0[0], b1[0]) < min(a0[0], a1[0]) - eps):
                continue
            if (max(a0[1], a1[1]) < min(b0[1], b1[1]) - eps
                    or max(b0[1], b1[1]) < min(a0[1], a1[1]) - eps):
                continue
            d1 = _cross2(a0, a1, b0)
            d2 = _cross2(a0, a1, b1)
            d3 = _cross2(b0, b1, a0)
            d4 = _cross2(b0, b1, a1)
            if ((d1 > eps and d2 < -eps) or (d1 < -eps and d2 > eps)) and \
               ((d3 > eps and d4 < -eps) or (d3 < -eps and d4 > eps)):
                raise AssertionError("radiator outline self-intersects: edges "
                                     "%d %r-%r and %d %r-%r" % (i, a0, a1, j, b0, b1))
    ymin = min(p[1] for p in P)
    floor = [p[0] for p in P if p[1] <= ymin + 1e-9]
    if len(floor) < 4:
        raise AssertionError("radiator section has %d points on its deepest plane; "
                             "two channels need 4 (2 floors)" % len(floor))
    if not (min(floor) < 0.0 < max(floor)):
        raise AssertionError("both radiator channels landed on one side: floor "
                             "spans x %.3f..%.3f" % (min(floor), max(floor)))


def _cross2(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


RAD_LOFT = ((8.0, 0.90), (9.0, 0.97), (11.0, 1.00),
            (57.2, 1.00), (59.2, 0.97), (RAD_Z1, 0.90))


def gap_radiator():
    m = Mesh()
    outl = _rad_outline(RAD_PITCH, RAD_D)
    x0 = -RAD_W / 2 + RAD_PITCH / 2
    for i in range(RAD_NSEC):
        cx = x0 + i * RAD_PITCH
        m.loft(outl, RAD_LOFT, cx, 0.0, RAD_IRON)
        # each section's own stub back into the bottom manifold: 10 of them, and
        # they are what makes the manifold read as a header, not a rail
        m.tube((cx, RAD_D / 2 - 0.4, RAD_MAN_BOT[1]),
               (cx, RAD_MAN_BOT[0], RAD_MAN_BOT[1]), 1.5, 1.5, 6, RAD_IRON)
    # ---- TOP manifold: inside the section depth and 10 mm proud, so the front
    # elevation shows a continuous cap rail instead of ten separate heads
    ty, tz, tr = RAD_MAN_TOP
    m.tube((-RAD_W / 2 - 1.2, ty, tz), (RAD_W / 2 + 1.2, ty, tz),
           tr, tr, 12, RAD_IRON, caps=True)
    for xr in (-30.0, -10.0, 10.0, 30.0):
        m.tube((xr - 1.5, ty, tz), (xr + 1.5, ty, tz), tr + 0.6, tr + 0.6, 10,
               RAD_IRON, caps=True)
    # ---- BOTTOM manifold: behind the sections, where a real one is
    by, bz, br = RAD_MAN_BOT
    m.tube((-RAD_W / 2 - 1.0, by, bz), (RAD_W / 2 + 1.0, by, bz),
           br, br, 10, RAD_IRON, caps=True)
    for xr in RAD_FOOT_X:
        m.tube((xr - 1.3, by, bz), (xr + 1.3, by, bz), br + 0.6, br + 0.6, 8,
               RAD_IRON, caps=True)
    # ---- 4 cast feet: a splayed pad on a tapered leg, ribbed both sides.  Slim,
    # and in the SAME zone as the body -- the first build used the darker "Iron"
    # here and the feet read as four loose blocks bolted under the radiator.
    for fx in RAD_FOOT_X:
        m.box((fx - 4.0, -4.4, 0.0), (fx + 4.0, 4.4, 1.6), RAD_IRON)
        m.box((fx - 3.0, -3.4, 1.6), (fx + 3.0, 3.4, RAD_Z0), RAD_IRON)
        m.box((fx - 1.8, -4.8, 1.0), (fx + 1.8, -3.4, 6.2), RAD_IRON)
        m.box((fx - 1.8, 3.4, 1.0), (fx + 1.8, 4.8, 6.2), RAD_IRON)
    # ---- VALVE: an angle radiator valve fed UP from the floor at the front.
    # The tail rises from z=0 so zmin stays 0 and the unit stands on its own.
    # EVERY turned part here is a Z-axis lathe at (RAD_VX, RAD_VY).  The first
    # build used lathe_x -- the HORIZONTAL-axis one -- so the hex body, bonnet,
    # gland and unions came out extruded along X instead of stacked in Z, and
    # the front elevation showed three disconnected hexagons floating in a
    # column with gaps between them instead of one valve.
    m.tube((RAD_VX, RAD_VY, 0.0), (RAD_VX, RAD_VY, 6.4), 1.35, 1.35, 8, RAD_IRON,
           caps=True)
    m.lathe(RAD_VX, RAD_VY, [(0.0, 1.9), (2.3, 2.2), (2.3, 4.2), (1.35, 4.5),
                             (1.35, 1.9)], 6, "Brass")
    m.lathe(RAD_VX, RAD_VY, [(0.0, 2.2), (3.4, 2.8), (3.8, 4.8), (3.8, 8.0),
                             (3.4, 10.0), (0.0, 10.6)], 8, RAD_IRON)   # hex body
    # outlet elbow: L from the body's top face back and sideways into the manifold
    m.tube((RAD_VX, RAD_VY, 11.5), (RAD_VX, by, 11.5), 1.6, 1.6, 8, RAD_IRON,
           caps=False)
    m.tube((RAD_VX, by, 11.5), (RAD_W / 2 - 1.0, by, 11.5), 1.6, 1.6, 8, RAD_IRON,
           caps=False)
    m.lathe(RAD_VX, RAD_VY, [(0.0, 10.6), (3.2, 11.1), (3.4, 12.5), (2.5, 13.5),
                             (0.0, 13.8)], 8, RAD_IRON)                 # bonnet
    m.lathe(RAD_VX, RAD_VY, [(0.0, 13.8), (2.3, 14.1), (2.3, 15.1), (1.1, 15.7),
                             (0.0, 15.7)], 8, "Brass")                 # gland
    m.tube((RAD_VX, RAD_VY, 15.7), (RAD_VX, RAD_VY, 17.4), 0.9, 0.9, 6, "Brass",
           caps=True)
    _poppy_wheel(m, RAD_VX, RAD_VY, 17.4)
    # ---- outlet tail at the far end, back into the floor, with its union
    m.tube((-RAD_W / 2 + 9.0, by, 11.5), (-RAD_W / 2 + 9.0, by + 15.0, 11.5),
           1.35, 1.35, 8, RAD_IRON, caps=True)
    m.lathe_x(-RAD_W / 2 + 9.0, by + 9.0, 11.5,
              [(1.35, -1.8), (2.3, -1.4), (2.3, 1.4), (1.35, 1.8),
               (1.35, -1.8)], 6, "Brass")
    # ---- air-bleed screw at the head of the far end: a brass cone standing on
    # the top manifold, because a radiator with no bleed never drains
    m.lathe(-RAD_W / 2 + 5.0, ty, [(0.0, tz - 1.4), (1.5, tz - 1.0), (1.5, tz + 2.4),
                                   (0.0, tz + 3.6), (0.0, tz - 1.4)], 8, "Brass")
    return m


def _poppy_wheel(m, cx, cy, z0):
    """The DOMED four-lobe Soviet handwheel, 9 cm across, 3.4 tall.

    A flat louvre wheel is a thin disc: from the front it is a 1 cm line and the
    valve reads as a bare stub.  The real «ромашка» is a domed four-lobe cap, and
    the dome is the only reason it is visible from eye level.
    """
    lobes, R = 4, 3.3
    ring = []
    n = 20
    for i in range(n):
        a = 2 * math.pi * i / n
        s = 1.0 + 0.40 * math.cos(lobes * a) ** 2
        ring.append((cx + R * s * math.cos(a), cy + R * s * math.sin(a)))
    m.prism(ring, z0, z0 + 0.9, "XY", "IronLt")
    # three domed rings on top of the rim, each scaled in, then a centre boss
    steps = ((0.0, 0.9, 0.94), (0.9, 1.7, 0.80), (1.7, 2.4, 0.58))
    for (za, zb, sb) in steps:
        sa = 0.94 - (za - 0.9) * 0.36
        lo = [(cx + (p[0] - cx) * sa, cy + (p[1] - cy) * sa, z0 + za) for p in ring]
        hi = [(cx + (p[0] - cx) * sb, cy + (p[1] - cy) * sb, z0 + zb) for p in ring]
        if za == 0.0:
            m.fan((cx, cy, z0 + za), lo, "IronLt", (cx, cy, z0 - 2.0), up=True)
        for k in range(n):
            j = (k + 1) % n
            m.quad_out(lo[k], lo[j], hi[j], hi[k], (cx, cy, z0), "IronLt")
    m.fan((cx, cy, z0 + 2.4),
          [(cx + (p[0] - cx) * 0.58, cy + (p[1] - cy) * 0.58, z0 + 2.4) for p in ring],
          "IronLt", (cx, cy, z0), up=True)
    m.lathe(cx, cy, [(0.0, z0 + 2.4), (1.5, z0 + 2.5), (1.8, z0 + 3.1),
                     (1.0, z0 + 3.4), (0.0, z0 + 3.4)], 8, "Iron")


# ===========================================================================
# 8. SM_GapCeilingRose -- plaster ceiling rose, seen only from below
# ===========================================================================
# 58 cm across, 9.0 cm of projection, five concentric mouldings.  Authored
# growing UP from z=0 so that z=0 IS the ceiling plane: place it flush against
# the ceiling and the 9 cm boss points down into the room, which keeps the
# asset's zmin at 0 like every other file here.
# The read from below is the SILHOUETTE against the ceiling, i.e. the shadow
# lines between the mouldings, so the profile has 5 real steps with 8-20 mm of
# depth difference between them and 12 moulded bosses on the main ring.
CR_PROF = [
    (0.0, 0.0), (29.0, 0.0),        # ceiling plate
    (28.6, 1.2), (27.4, 2.0),      # cove
    (28.0, 2.8), (28.4, 3.6),      # fillet out
    (27.2, 4.2), (25.0, 4.6),      # outer roll
    (22.4, 5.2), (20.6, 6.0),      # torus crest
    (20.2, 6.9), (21.0, 7.7),      # torus inner
    (22.6, 8.1), (20.0, 8.2),      # step back in  <- the deepest shadow line
    (17.4, 7.8), (14.6, 7.0),      # inner cove
    (12.2, 7.2), (11.4, 8.0),      # second ring
    (10.8, 8.6), (8.0, 8.8),       # boss shoulder
    (6.0, 8.4), (3.4, 8.8), (0.0, 9.0),   # boss dome
]


def gap_ceiling_rose():
    m = Mesh()
    m.lathe(0, 0, CR_PROF, 36, "Plaster")
    # 12 moulded bosses on the main ring, 2.6 cm across -- the rosette read
    for i in range(12):
        a = 2 * math.pi * i / 12 + 0.13
        m.blob((23.6 * math.cos(a), 23.6 * math.sin(a), 5.4), 2.9, 2.9, 1.7,
               6, 3, "Plaster", rot=a, jit=0.06, seed=i * 31)
    # 6 smaller bosses on the inner ring
    for i in range(6):
        a = 2 * math.pi * i / 6
        m.blob((15.8 * math.cos(a), 15.8 * math.sin(a), 7.4), 2.2, 2.2, 1.2,
               6, 3, "Plaster", rot=a, jit=0.06, seed=i * 17 + 3)
    # fixing: a plaster ceiling rose is screwed to a pad, and the pad boss is
    # the 4 cm disc a screwdriver finds
    m.lathe(0, 0, [(0.0, 8.9), (2.2, 9.0), (2.4, 9.4), (1.4, 9.6), (0.0, 9.6)],
            10, "Plaster")
    return m


# ===========================================================================
# 9. SM_GapPuddle -- water slab with a real bowl
# ===========================================================================
# 700 x 550 cm, 3 cm of slab thickness, and a parabolic dish 9 cm deep at the
# centre so the water pools where it should.  Reported to the material author:
#
#   WORLD SIZE   700 x 550 cm (7.00 x 5.50 m)
#   UV LAYOUT     planar at cm/100, so U = -3.50..+3.50, V = -2.75..+2.75
#                 = 7.00 x 5.50 UV units, i.e. 1 UV unit = 1 m, NO tiling and
#                 NO padding.  A 400 cm ripple normal tile therefore runs
#                 1.75 x 1.375 across it (T_PuddleRipple_N, tile 400 cm per
#                 gen_textures.py:82 as cited in tool_obj_raster.py:854).
#   BOWL         z(rho) = 3 + 9 * (1 - rho^2), rho = sqrt((x/350)^2 + (y/275)^2)
#                 so the rim sits at z=3 on all four edges and the centre at 12.
#                 Mean slope 0.26% -- deliberately subtle; see GAP_PROPS.md.
PUD_A, PUD_B = 350.0, 275.0
PUD_NX, PUD_NY = 40, 32
PUD_BASE, PUD_DEPTH = 3.0, 9.0


def gap_puddle():
    m = Mesh()
    grid = []
    for j in range(PUD_NY + 1):
        row = []
        y = -PUD_B + 2 * PUD_B * j / PUD_NY
        for i in range(PUD_NX + 1):
            x = -PUD_A + 2 * PUD_A * i / PUD_NX
            rho = math.sqrt((x / PUD_A) ** 2 + (y / PUD_B) ** 2)
            row.append((x, y, PUD_BASE + PUD_DEPTH * max(0.0, 1.0 - rho * rho)))
        grid.append(row)
    for j in range(PUD_NY):
        for i in range(PUD_NX):
            m.quad(grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i], "Water")
    # flat underside + perimeter skirt, so the slab is a closed solid and has a
    # visible 3 cm edge when the camera is low
    m.quad((-PUD_A, -PUD_B, 0.0), (PUD_A, -PUD_B, 0.0),
           (PUD_A, PUD_B, 0.0), (-PUD_A, PUD_B, 0.0), "Water")
    for j in range(PUD_NY):
        y0 = -PUD_B + 2 * PUD_B * j / PUD_NY
        y1 = -PUD_B + 2 * PUD_B * (j + 1) / PUD_NY
        xa = PUD_A * math.sqrt(max(0.0, 1.0 - (y0 / PUD_B) ** 2))
        xb = PUD_A * math.sqrt(max(0.0, 1.0 - (y1 / PUD_B) ** 2))
        m.quad((xa, y0, 0.0), (-xa, y0, 0.0), (-xb, y1, 0.0), (xb, y1, 0.0), "Water")
    for i in range(PUD_NX):
        x0 = -PUD_A + 2 * PUD_A * i / PUD_NX
        x1 = -PUD_A + 2 * PUD_A * (i + 1) / PUD_NX
        ya = PUD_B * math.sqrt(max(0.0, 1.0 - (x0 / PUD_A) ** 2))
        yb = PUD_B * math.sqrt(max(0.0, 1.0 - (x1 / PUD_A) ** 2))
        m.quad((x0, ya, 0.0), (x0, -ya, 0.0), (x1, -yb, 0.0), (x1, yb, 0.0), "Water")
    return m


# ===========================================================================
# write + audit
# ===========================================================================
def anti_weld(V):
    """Per-VERTEX epsilon >= EPS so no two elements land on an exact shared position.

    The offset magnitude is EPS * (occurrence rank within its position bucket) and
    the direction is a per-bucket unit vector, so two vertices in the same bucket
    differ in magnitude by at least EPS, and |a*d1 - b*d2| >= |a - b| for unit
    d1, d2 -- GUARANTEED, not probabilistic.  This is baked into the WRITTEN
    positions: computing it only for the UV projection leaves the file full of
    exact position duplicates, which is precisely what UE welds.
    """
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


MIND_FLOOR = 0.013   # cm, the floor the audit measures against (brief says 0.01)


def enforce_min_distance(P, mind=MIND_FLOOR, rounds=8):
    """Push apart every pair closer than `mind`.  Deterministic and hard-edged.

    WHY anti_weld() ALONE IS NOT ENOUGH, and this is a measured fact, not a
    worry.  anti_weld() guarantees separation only for two vertices in the SAME
    0.005 cm bucket: they share a direction and differ in magnitude by EPS, so
    they are >= EPS apart.  Two vertices in ADJACENT buckets get DIFFERENT
    directions, and the cancellation |d1 - d2| ~= |p1 - p2| / EPS can occur.  It
    is rare -- park props measured 0.0131 cm -- but the birch at 78 336 vertices
    has 30x more buckets and the audit measured a 0.0042 cm pair.  0.0042 cm is
    still 17 float32 ULPs and would NOT weld, so this is not a correctness
    emergency; it is the stated contract floor, and a floor you cannot prove is
    not a floor.

    The pass is index-ordered and direction-fixed, so it is byte-reproducible:
    pairs are visited in (i, j) order and the LATER vertex is moved along
    (later - earlier), which never undoes an earlier separation.  Moving a
    vertex can approach a third, hence `rounds`; the count of offenders is a
    handful per 78 k, and the audit re-MEASURES the result instead of trusting
    the loop.

    Vectorised per bucket with a 27-neighbour sweep, and each unordered pair
    visited exactly once (same-bucket pairs need i < j, cross-bucket pairs need
    bucket_key < neighbour_key in tuple order).  The obvious nested-Python form
    of this is O(n^2) in interpreted iterations and took over 30 minutes on the
    birch; this form is a few seconds.
    """
    P = P.copy()
    n = P.shape[0]
    if n < 2:
        return P
    OFF = [(dx, dy, dz)
           for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1)
           if (dx, dy, dz) > (0, 0, 0)]
    for _ in range(rounds):
        K = np.floor(P / mind).astype(np.int64)
        cells = {}
        for i in range(n):
            k = (int(K[i, 0]), int(K[i, 1]), int(K[i, 2]))
            if k in cells:
                cells[k].append(i)
            else:
                cells[k] = [i]
        viol = []
        for key, idx in cells.items():
            here = np.asarray(idx, dtype=np.int64)
            pairs_a, pairs_b = [], []
            if len(here) > 1:
                ii, jj = np.triu_indices(len(here), 1)
                pairs_a.append(here[ii])
                pairs_b.append(here[jj])
            for off in OFF:
                other = cells.get((key[0] + off[0], key[1] + off[1], key[2] + off[2]))
                if not other:
                    continue
                # cartesian product: a cross-bucket pair is every (here, there),
                # not a positional zip -- zipping two different-length lists is
                # the bug that made P[B] and P[A] disagree in shape.
                ob = np.asarray(other, dtype=np.int64)
                pairs_a.append(np.repeat(here, len(ob)))
                pairs_b.append(np.tile(ob, len(here)))
            if not pairs_a:
                continue
            A = np.concatenate(pairs_a)
            B = np.concatenate(pairs_b)
            dv = P[B] - P[A]
            d = np.linalg.norm(dv, axis=1)
            keep = d < mind
            if keep.any():
                viol.append(np.column_stack((A[keep], B[keep])))
        if not viol:
            break
        C = np.vstack(viol)
        C = C[np.lexsort((C[:, 1], C[:, 0]))]
        for row in C:
            i, j = int(row[0]), int(row[1])
            dv = P[j] - P[i]
            dn = float(np.linalg.norm(dv))
            if dn < 1e-9:
                dv = np.array([0.0, 0.0, 0.005])
                dn = 0.005
            P[j] = P[i] + dv * ((mind + 2e-4) / dn)
    return P


def write_obj(m, name):
    """Z-up, cm, one usemtl, 3 vt per face, no shared verts, anti-weld baked in."""
    path = os.path.join(OUT, name + ".obj")
    n = len(m.f)
    V = np.array(m.v, dtype=np.float64).reshape(-1, 3) if m.v else np.zeros((0, 3))
    F = np.array(m.f, dtype=np.int64).reshape(-1, 3) if m.f else np.zeros((0, 3), np.int64)

    P = enforce_min_distance(anti_weld(V))[F].reshape(-1, 3)   # (3n, 3)

    # per-face dominant-axis planar projection at cm/100, one UV per CORNER
    T3 = P.reshape(n, 3, 3)
    N = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0])
    ln = np.linalg.norm(N, axis=1)
    good = ln > 1e-9
    N[good] /= ln[good][:, None]
    ax = np.argmax(np.abs(N), axis=1)
    uv = np.zeros((n, 3, 2), dtype=np.float64)
    for k in range(3):
        sel = ax == k
        if not sel.any():
            continue
        o = [i for i in range(3) if i != k]
        uv[sel, :, 0] = T3[sel][:, :, o[0]] / 100.0
        uv[sel, :, 1] = T3[sel][:, :, o[1]] / 100.0
    uv[~good] = 0.0

    L = ["# Night with Grandpa -- gap props, authored by gen_gap_props.py",
         "# UNITS: CENTIMETRES. AXIS: Z-up (importer maps OBJ (x,y,z)->UE (x,-y,z)).",
         "# Contract: ONE usemtl group; THREE vt per face, 1:1 with the face's own",
         "#           vertices, planar-projected at cm/100 (no vt => constant (0,0) UV0",
         "#           => degenerate MikkTSpace tangent bases => black shading shards);",
         "#           no vertex shared between faces; per-vertex anti-weld epsilon",
         "#           >= %.3f cm baked into the written positions." % EPS,
         "#           's 1' so the FBX reader builds the smoothing layer (s off parses",
         "#           to 0 and leaves the CheckSmoothingInfo warning standing).",
         "# ZONES (comment only, preview renderer reads this; UE ignores comments):"]
    runs = []
    for k in range(n):
        if not runs or m.z[k] != runs[-1][0]:
            runs.append([m.z[k], k, 0])
        runs[-1][2] += 1
    for (nm, st, ln2) in runs:
        L.append("# ZONE %s %d %d" % (nm, st, ln2))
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
    zs = P[:, 2]
    xs, ys = P[:, 0], P[:, 1]
    return {"name": name, "verts": int(P.shape[0]), "tris": int(n), "uvs": int(3 * n),
            "zmin": float(zs.min()), "zmax": float(zs.max()),
            "xmin": float(xs.min()), "xmax": float(xs.max()),
            "ymin": float(ys.min()), "ymax": float(ys.max()),
            "xspan": float(xs.max() - xs.min()), "yspan": float(ys.max() - ys.min()),
            "zones": len(runs)}


def audit_obj(name):
    """Re-read the WRITTEN file and check the contract against the text on disk.

    Nothing here trusts the writer's own bookkeeping: it counts lines, checks the
    vt index against the v index corner by corner, and measures the actual
    minimum distance between any two written vertices with a 0.05 cm bucket
    grid (3x3x3 neighbourhood, which provably finds every pair under 0.05 cm).
    """
    path = os.path.join(OUT, name + ".obj")
    nv = nuv = nf = nuse = 0
    nvt_when_s = None
    nvt_when_first_f = None
    idx_ok = True
    deg = 0
    pos = []
    faces = []
    with open(path, "r") as fh:
        for ln in fh:
            if ln.startswith("v "):
                nv += 1
                pos.append([float(x) for x in ln.split()[1:4]])
            elif ln.startswith("vt "):
                nuv += 1
            elif ln.startswith("usemtl"):
                nuse += 1
            elif ln.startswith("s "):
                nvt_when_s = nuv
            elif ln.startswith("f "):
                if nvt_when_first_f is None:
                    nvt_when_first_f = nuv
                nf += 1
                faces.append([int(t.split("/")[0]) for t in ln.split()[1:]])
    P = np.asarray(pos, float)
    # the k-th face must own exactly the verts 3k+1..3k+3, and carry the same
    # three vt indices 1:1
    for k, tri in enumerate(faces):
        if tri != [3 * k + 1, 3 * k + 2, 3 * k + 3]:
            idx_ok = False
            break
    for tri in faces:
        a, b, c = (P[t - 1] for t in tri)
        u = b - a
        v = c - a
        n = np.cross(u, v)
        if float(n @ n) < 1e-16:
            deg += 1
    Q = np.round(P * 1e6).astype(np.int64)
    dupes = int(P.shape[0] - len(np.unique(Q, axis=0)))
    B = 0.05
    K = np.floor(P / B).astype(np.int64)
    cells = {}
    for i, k in enumerate(K):
        cells.setdefault((int(k[0]), int(k[1]), int(k[2])), []).append(i)
    mind = float("inf")
    for key, idxs in cells.items():
        A = P[idxs]
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    other = cells.get((key[0] + dx, key[1] + dy, key[2] + dz))
                    if not other:
                        continue
                    Bm = P[other]
                    d = np.linalg.norm(A[:, None, :] - Bm[None, :, :], axis=2)
                    if dx == 0 and dy == 0 and dz == 0:
                        dd = d[np.triu_indices(len(idxs), 1)]
                    else:
                        dd = d.ravel()
                    if dd.size:
                        mind = min(mind, float(dd.min()))
    return {"v": nv, "vt": nuv, "f": nf, "usemtl": nuse, "idx_ok": bool(idx_ok),
            "degenerate": deg, "dupes": dupes,
            "mind": (0.0 if mind == float("inf") else mind),
            "s_between": (nvt_when_s is not None and nvt_when_s == nuv
                          and nvt_when_first_f is not None
                          and nvt_when_s <= nvt_when_first_f)}


JOBS = [
    ("SM_GapBirchClump", gap_birch_clump),
    ("SM_GapPoplar", gap_poplar),
    ("SM_GapSignPost", gap_sign_post),
    ("SM_GapNameBoard", gap_name_board),
    ("SM_GapRulesBoard", gap_rules_board),
    ("SM_GapCableSpool", gap_cable_spool),
    ("SM_GapRadiator", gap_radiator),
    ("SM_GapCeilingRose", gap_ceiling_rose),
    ("SM_GapPuddle", gap_puddle),
]

# ===========================================================================
# OFFLINE VISUAL GATE
# ===========================================================================
# There is no UE editor and no MCP in this task, so the gate is a numpy software
# raster (_staging/preview/tool_obj_raster.py) plus native vision on the PNGs.
# The renderer is imported, not reimplemented, and nothing in it is modified from
# here -- the two additions it needs (a zone-palette loader and a grid whose line
# width is in pixels rather than centimetres) live in that file's own additive
# section.
def _load_raster():
    if PREVIEW not in sys.path:
        sys.path.insert(0, PREVIEW)
    import tool_obj_raster as R                       # noqa: N813
    R.load_gap_palette(os.path.join(HERE, "gen_gap_props.py"))
    return R


def _panel(img, R, path, title, sub, header, ss=2, gutter=12, margin=14, top=60, ftr=40):
    """Compose one row of panels: title above, caption under, header above all."""
    from PIL import Image, ImageDraw
    n, H, W, _ = img.shape
    # NOTE: the panels arriving here are ALREADY downsampled by _row's
    # R.downsample(img, ss), so dividing by ss AGAIN halves them -- and
    # Image.paste does not scale, it clips, so a 2x-oversized paste silently
    # overflows into the neighbouring panel and off the canvas.  The first
    # radiator render came out 1090 px wide instead of 2212 for exactly that
    # reason.  W and H are the final panel pixels; use them as they are.
    Wp, Hp = W, H
    oW = margin * 2 + n * Wp + (n - 1) * gutter
    oH = margin * 2 + top + Hp + ftr
    out = Image.new("RGB", (oW, oH), (10, 11, 14))
    dr = ImageDraw.Draw(out)
    for i in range(n):
        x = margin + i * (Wp + gutter)
        y = margin + top
        out.paste(Image.fromarray(
            np.clip(img[i] * 255.0 + 0.5, 0, 255).astype(np.uint8)), (x, y))
        dr.text((x, y - 22), title[i], fill=(236, 240, 248))
        dr.text((x, y + Hp + 6), sub[i], fill=(150, 158, 172))
    if header:
        dr.text((margin, margin), header, fill=(236, 240, 248))
    out.save(path)
    print("  %-28s %dx%d" % (os.path.basename(path), oW, oH))
    return out.size


def _row(R, spec, out, header, ss=2):
    """spec: list of dicts with objs/pos/look/fov/ortho/grid/marks/up/light."""
    imgs, titles, subs = [], [], []
    for s in spec:
        tris, cols, emis, etint = R.load_many([os.path.join(OUT, o) for o in s["objs"]],
                                               s.get("place"))
        W, H = s.get("w", 520) * ss, s.get("h", 900) * ss
        img = R.render(tris, cols, s["pos"], s["look"], s.get("ortho", 0.0),
                       s.get("fov", 35.0), W, H, s.get("light", (0.40, -0.62, 0.68)),
                       up=tuple(s.get("up", (0.0, 0.0, 1.0))),
                       twosided=s.get("twosided", False),
                       exposure=s.get("exposure", 1.0), emis=emis,
                       ground_z=s.get("ground"), ETINT=etint)
        if s.get("grid"):
            g = s["grid"]
            img = R.fine_grid(img, s["pos"], s["look"], s.get("ortho", 0.0),
                              s.get("fov", 35.0), cell=g[0], major=g[1],
                              up=tuple(s.get("up", (0.0, 0.0, 1.0))),
                              ground_z=s.get("ground"),
                              marks=[(m, (0.95, 0.30, 0.30)) for m in s.get("marks", ())])
        imgs.append(R.downsample(img, ss))
        titles.append(s["t"])
        subs.append(s["s"])
    return _panel(np.stack(imgs, 0), R, out, titles, subs, header, ss=ss)


def render_all(only=None):
    R = _load_raster()
    B = ("SM_GapBirchClump.obj",)
    P = ("SM_GapPoplar.obj",)

    def want(tag):
        return only is None or only == tag

    print("render:")
    # ---- gap_trees.png : silhouette judged, so a 140 cm eye and a flat sky
    if want("trees"):
        _row(R, [
            dict(objs=[B[0], P[0]], place=[(-560, 240, 0, 0), (450, 160, 0, 0)],
                 pos=(0, -12500, 140), look=(0, 0, 620), fov=15.0,
                 w=520, h=1100, light=(0.15, -0.30, 0.94), t="EYE 140 cm, 12.5 m, fov 15",
                 s="both species, silhouette against sky"),
            dict(objs=[B[0]], pos=(-90, -800, 140), look=(20, 0, 1050), fov=46.0,
                 w=520, h=1100, t="BIRCH CROWN, 8 m", s="crown mass + branch structure"),
            dict(objs=[P[0]], pos=(520, -26000, 140), look=(520, 0, 1150), fov=13.0,
                 w=520, h=1100, light=(0.15, -0.30, 0.94), t="POPLAR, 26 m, fov 13",
                 s="columnar silhouette, the counter-shape"),
            dict(objs=[B[0]], pos=(-20, -330, 140), look=(0, 0, 120), fov=42.0,
                 w=520, h=1100, t="BIRCH BARK, 3.3 m", s="flare + lenticel dashes"),
        ], os.path.join(PREVIEW, "gap_trees.png"),
            "TREES -- birch clump + poplar, camera at the 140 cm player eye", ss=2)

    # ---- gap_radiator.png : 10 cm grid so section count and pitch are countable
    if want("radiator"):
        _row(R, [
            dict(objs=["SM_GapRadiator.obj"], pos=(5, -500, 31.0), look=(5, 0, 31.0),
                 ortho=88.0, w=1050, h=900, grid=(10.0, 100.0), marks=(61.2, 86.0, 250.0),
                 exposure=2.6, light=(0.22, -0.86, 0.46),
                 t="FRONT, ortho, 10 cm grid", s="10 sections at a 7.5 cm pitch"),
            dict(objs=["SM_GapRadiator.obj"], pos=(118, -128, 96), look=(-6, 0, 30),
                 fov=40.0, w=1050, h=900, ground=0.0, exposure=1.35,
                 light=(0.30, -0.72, 0.62), t="3/4, eye 96 cm, ground plane",
                 s="top manifold + valve read"),
        ], os.path.join(PREVIEW, "gap_radiator.png"),
            "CAST-IRON RADIATOR -- 10 sections @ 75 mm pitch, 75 x 11.5 x 62 cm", ss=2)

    # ---- gap_signs.png
    if want("signs"):
        _row(R, [
            dict(objs=["SM_GapSignPost.obj"], pos=(0, -520, 140), look=(0, 0, 122),
                 fov=34.0, w=520, h=1000, ground=0.0, t="WAYMARKER POST 221 cm", s="tube + arrow plate"),
            dict(objs=["SM_GapNameBoard.obj"], pos=(0, -560, 140), look=(0, 0, 128),
                 fov=34.0, w=520, h=1000, ground=0.0, t="NAME BOARD 250 cm", s="frame + hood + plaque"),
            dict(objs=["SM_GapRulesBoard.obj"], pos=(0, -520, 140), look=(0, 0, 122),
                 fov=34.0, w=520, h=1000, ground=0.0, t="RULES BOARD 206 cm", s="raked 9 deg, glazed"),
        ], os.path.join(PREVIEW, "gap_signs.png"),
            "PARK SIGNAGE -- 1970s municipal steel, camera at the 140 cm eye", ss=2)

    # ---- gap_spool.png
    if want("spool"):
        _row(R, [
            dict(objs=["SM_GapCableSpool.obj"], pos=(250, -300, 128), look=(24, -10, 56),
                 fov=42.0, w=860, h=860, ground=0.0, exposure=2.1,
                 light=(0.30, -0.72, 0.62), t="3/4, eye 128 cm",
                 s="flange bands, straps, coil, slack end"),
            dict(objs=["SM_GapCableSpool.obj"], pos=(-600, 0, 60), look=(0, 0, 60),
                 ortho=132.0, w=860, h=860, grid=(10.0, 50.0), exposure=2.1,
                 light=(-0.24, -0.52, 0.82), t="END ON, ortho, 10 cm grid",
                 s="120 dia drum, 12+12+8 turns of 4.0 cm cable"),

        ], os.path.join(PREVIEW, "gap_spool.png"),
            "CABLE SPOOL -- 120 cm drum, 56 cm barrel, 3 layers, slack end on the deck",
            ss=2)

    # ---- gap_all.png : contact sheet, 1 m grid
    if want("all"):
        _row(R, [
            dict(objs=[B[0], P[0], "SM_GapSignPost.obj", "SM_GapNameBoard.obj",
                       "SM_GapRulesBoard.obj", "SM_GapCableSpool.obj", "SM_GapRadiator.obj",
                       "SM_GapCeilingRose.obj"],
                 place=[(-1500, 300, 0, 0), (-500, 200, 0, 0), (200, 0, 0, 0),
                        (480, 0, 0, 0), (720, 0, 0, 0), (1120, 0, 0, 22),
                        (1560, 0, 0, 0), (1830, 0, 0, 0)],
                 pos=(100, -9000, 1000), look=(100, 0, 1000), ortho=2150.0,
                 w=2620, h=1560, grid=(100.0, 500.0),
                 light=(0.28, -0.45, 0.85),
                 t="ALL NINE, front elevation, 1 m grid",
                 s="z=0 on the bottom line; ceiling rose standing as a specimen"),
        ], os.path.join(PREVIEW, "gap_all.png"),
            "GAP PROPS contact sheet -- the row against the 36 x 32 m park scale", ss=2)
    if want("puddle"):
        _row(R, [
            dict(objs=["SM_GapPuddle.obj"], pos=(0, 0, 900), look=(0, 0, 0), ortho=580.0,
                 w=780, h=560, grid=(100.0, 500.0), up=(0.0, 1.0, 0.0),
                 exposure=2.2, light=(0.90, -0.42, 0.09),
                 t="TOP DOWN, 1 m grid, grazing light", s="700 x 550 cm footprint"),
            dict(objs=["SM_GapPuddle.obj"], pos=(-210, -430, 62), look=(30, 120, 10),
                 fov=38.0, w=780, h=560, ground=0.0, exposure=2.0,
                 light=(0.86, -0.44, 0.26),
                 t="GRAZING 62 cm eye", s="3 cm slab edge against the deck"),
            dict(objs=["SM_GapPuddle.obj"], pos=(-268, -196, 30), look=(-40, 30, 4),
                 fov=44.0, w=780, h=560, ground=0.0, exposure=2.0,
                 light=(0.88, -0.40, 0.24),
                 t="NEAR CORNER, 30 cm eye", s="rim thickness + dished top"),
        ], os.path.join(PREVIEW, "gap_puddle.png"),
            "PUDDLE -- 700 x 550 cm, 9 cm bowl = 0.26% mean slope; see GAP_PROPS.md",
            ss=2)


def main():
    os.makedirs(OUT, exist_ok=True)
    tot = 0
    print("%-20s %8s %8s %8s %8s %8s %8s %8s %8s" %
          ("asset", "verts", "uvs", "tris", "zmin", "zmax", "spanX", "spanY", "zones"))
    results = {}
    for nm, fn in JOBS:
        r = write_obj(fn(), nm)
        results[nm] = r
        tot += r["tris"]
        print("%-20s %8d %8d %8d %8.2f %8.2f %8.1f %8.1f %8d" %
              (r["name"], r["verts"], r["uvs"], r["tris"], r["zmin"], r["zmax"],
               r["xspan"], r["yspan"], r["zones"]))
    print("TOTAL TRIS %d" % tot)

    print()
    print("CONTRACT AUDIT (re-read from the written files)")
    print("%-20s %5s %5s %5s %6s %5s %6s %10s %4s" %
          ("asset", "usemtl", "vt/f", "v/f", "vt=3f", "idx", "degen", "mindist", "s1"))
    bad = 0
    for nm, _ in JOBS:
        a = audit_obj(nm)
        r = results[nm]
        ok = (a["usemtl"] == 1 and a["vt"] == 3 * a["f"] and a["v"] == 3 * a["f"]
              and a["idx_ok"] and a["degenerate"] == 0 and a["dupes"] == 0
              and a["mind"] >= 0.01 and a["s_between"])
        bad += 0 if ok else 1
        print("%-20s %5d %5d %5d %6s %5s %6d %10.4f %4s %s" %
              (nm, a["usemtl"], a["vt"] // max(1, a["f"]), a["v"] // max(1, a["f"]),
               (a["vt"] == 3 * a["f"]), a["idx_ok"], a["degenerate"], a["mind"],
               a["s_between"], "" if ok else "   <-- FAIL"))
        assert abs(r["zmin"]) < 0.5, "%s is floating: zmin=%.3f" % (nm, r["zmin"])
        assert r["verts"] == 3 * r["tris"], "%s: vertex sharing is not broken" % nm
    print("CONTRACT %s (%d failures)" % ("PASS" if bad == 0 else "FAIL", bad))

    if "--no-render" not in sys.argv:
        only = None
        if "--only" in sys.argv:
            only = sys.argv[sys.argv.index("--only") + 1]
        render_all(only)
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
