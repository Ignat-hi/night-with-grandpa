r"""Author the missing Park hardware for Night with Grandpa (L_ParkNight, 36 x 32 m, 1979 USSR).

Closes the gap recorded in Research/park_art_pass_2026-09-26.md items 2 and 3: the level
has 11 real sodium point lights (4 corner @ 700/2600, 7 perimeter @ 500/1500) and FOUR
of them had no lamp geometry at all, plus there was no fence, bench, bin, bus stop,
monument, gate or kiosk. That is the greybox tell.

Units: CENTIMETRES, Z-up. The importer contract (measured, not guessed) is:
  * OBJ (x,y,z) -> UE (x,-y,z). UE up is Z, so the file is authored Z-up directly and
    written with NO axis swap.
  * ONE usemtl group per file. The legacy FbxFactory handles multi-group OBJs badly.
  * `vt` UVs EMITTED PER FACE, planar-projected at cm/100. No vt => constant (0,0) UV0
    in UE => degenerate MikkTSpace tangent bases => black shading shards.
    See Research/fbx_tangent_mikktspace_options.md.
  * No vertex sharing between faces (flat shading): every triangle owns 3 fresh verts.
  * Per-triangle deterministic epsilon >= 0.012 cm so no two elements anywhere land on
    an exact shared position. UE welds by position, and welded coincident surfaces give
    z-fighting + degenerate tris.
  * ZERO /Engine/BasicShapes. Every part below is authored geometry.

Zone names are carried in `# ZONES` comments purely for the offline preview renderer
(E:\GNight\_staging\preview\tool_obj_raster.py). UE ignores '#' lines, so the import
contract above is untouched: still exactly one usemtl, still one material slot.
"""

import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

EPS = 0.020  # cm, per-vertex anti-weld epsilon (contract floor is 0.01)
WELD_TOL = 0.005  # cm, position bucket: anything closer is the same point

# ---------------------------------------------------------------- zone palette
# (base rgb 0-1, ambient boost) -- preview only
PALETTE = {
    "Iron":   ((0.115, 0.122, 0.132), 1.00),
    "IronLt": ((0.170, 0.178, 0.190), 1.00),
    "Brass":  ((0.360, 0.270, 0.110), 1.05),
    "Glass":  ((0.470, 0.510, 0.520), 1.55),
    "Opal":   ((0.700, 0.690, 0.640), 1.45),
    "Stone":  ((0.330, 0.320, 0.300), 1.00),
    "Plaster":((0.400, 0.390, 0.365), 1.00),
    "Wood":   ((0.200, 0.128, 0.072), 1.00),
    "WoodLt": ((0.270, 0.175, 0.098), 1.00),
    "Roof":   ((0.215, 0.220, 0.212), 1.00),
    "Paint":  ((0.180, 0.235, 0.210), 1.00),
    "Sign":   ((0.520, 0.500, 0.420), 1.10),
    "Lamp":   ((1.000, 0.640, 0.180), 2.20),
}


def _jit(i):
    """Deterministic per-triangle translation, magnitude EPS, no RNG."""
    h = (int(i) * 2654435761) & 0xFFFFFFFF
    ax = ((h & 0xFF) / 255.0) * 2.0 - 1.0
    ay = (((h >> 8) & 0xFF) / 255.0) * 2.0 - 1.0
    az = (((h >> 16) & 0xFF) / 255.0) * 2.0 - 1.0
    n = math.sqrt(ax * ax + ay * ay + az * az)
    if n < 1e-6:
        return (EPS, 0.0, 0.0)
    s = EPS / n
    return (ax * s, ay * s, az * s)


class Mesh:
    def __init__(self):
        self.v = []    # (x, y, z) cm, Z-up
        self.f = []    # (i0, i1, i2)
        self.j = []    # per-triangle epsilon vector
        self.z = []    # per-triangle zone name

    # -- core -------------------------------------------------------------
    def _push(self, p):
        self.v.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.v) - 1

    def tri(self, a, b, c, zone="Iron"):
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        if nx * nx + ny * ny + nz * nz < 1e-14:
            return
        e = _jit(len(self.f))
        self.f.append((self._push(a), self._push(b), self._push(c)))
        self.j.append(e)
        self.z.append(zone)

    def quad(self, a, b, c, d, zone="Iron"):
        self.tri(a, b, c, zone)
        self.tri(a, c, d, zone)

    # -- primitives -------------------------------------------------------
    def box(self, lo, hi, zone="Iron"):
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for a, b, c in ((0, 3, 2), (0, 2, 1), (4, 5, 6), (4, 6, 7),
                        (0, 1, 5), (0, 5, 4), (2, 3, 7), (2, 7, 6),
                        (1, 2, 6), (1, 6, 5), (3, 0, 4), (3, 0, 4)):
            self.tri(v[a], v[b], v[c], zone)

    def frustum(self, cx, cy, z0, z1, s0, s1, zone="Iron"):
        """Tapered box -- the workhorse for chamfered/stepped masonry."""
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

    def disc(self, cx, cy, z, r, seg, zone="Iron", up=True, phase=0.0):
        """Flat horizontal disc. The ring always lies in the radial plane; `up`
        only picks the winding."""
        ring = [(cx + r * math.cos(phase + 2 * math.pi * i / seg),
                 cy + r * math.sin(phase + 2 * math.pi * i / seg), z) for i in range(seg)]
        c = (cx, cy, z)
        for i in range(seg):
            j = (i + 1) % seg
            if up:
                self.tri(c, ring[j], ring[i], zone)
            else:
                self.tri(c, ring[i], ring[j], zone)

    def lathe(self, cx, cy, prof, seg, zone="Iron", a0=0.0, a1=2 * math.pi, wrap=True):
        """Revolve a (r, z) polyline around the Z axis at (cx, cy).

        Winding is outward for a profile listed bottom -> top with increasing angle.
        Pass a CLOSED polyline (last point == first) for a shell of real thickness.
        """
        nring = seg if wrap else seg + 1
        rings = []
        for (r, z) in prof:
            rings.append([(cx + r * math.cos(a0 + (a1 - a0) * i / seg),
                           cy + r * math.sin(a0 + (a1 - a0) * i / seg), z)
                          for i in range(nring)])
        for k in range(len(prof) - 1):
            r0, _ = prof[k]
            r1, _ = prof[k + 1]
            A, B = rings[k], rings[k + 1]
            if r0 < 1e-7 and r1 < 1e-7:
                continue
            for i in range(seg):
                j = (i + 1) % nring
                if r0 < 1e-7:
                    self.tri(A[0], B[j], B[i], zone)
                elif r1 < 1e-7:
                    self.tri(A[i], A[j], B[0], zone)
                else:
                    self.quad(A[i], A[j], B[j], B[i], zone)

    def tube(self, p0, p1, r0, r1, seg=10, zone="Iron", caps=True, phase=0.0):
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
            # Full fan: i over the WHOLE ring with j = (i+1) % seg. The obvious
            # `range(1, seg-1)` version silently drops the (c,r0,r1) and (c,rN,r0)
            # triangles and leaves a ~45 deg wedge missing from every capped tube --
            # invisible on a 3 cm flute, a hole straight through a 52 cm medallion.
            if r0 > 1e-7:
                for i in range(seg):
                    self.tri(p0, r0p[i], r0p[(i + 1) % seg], zone)
            if r1 > 1e-7:
                for i in range(seg):
                    self.tri(p1, r1p[i], r1p[(i + 1) % seg], zone)

    def ring(self, cx, cy, z, r, tube_r, seg=12, zone="Iron", axis="Z", plane=0.0):
        """A closed torus-like ring (decorative collar / rim hoop)."""
        n = max(seg, 10)
        for i in range(n):
            a = 2 * math.pi * i / n
            b = 2 * math.pi * (i + 1) / n
            if axis == "Z":
                p0 = (cx + r * math.cos(a), cy + r * math.sin(a), z)
                p1 = (cx + r * math.cos(b), cy + r * math.sin(b), z)
            else:  # ring standing in the XZ plane
                p0 = (cx, cy + r * math.cos(a), z + r * math.sin(a))
                p1 = (cx, cy + r * math.cos(b), z + r * math.sin(b))
            self.tube(p0, p1, tube_r, tube_r, 6, zone, caps=False)
        del plane

    def star5(self, cx, cy, cz, R, thick, zone="Iron", rot=math.pi / 2, inner=0.40,
              boss=True, plane="XY", yoff=0.0):
        """Five-pointed star, extruded. `inner` is the pentagram waist ratio.

        plane="XY" -> star lies flat, extruded along Z (a boss on a horizontal plate).
        plane="XZ" -> star stands upright facing -Y, extruded along Y. This is the
        one a park gate needs; a flat star on a gate is invisible edge-on.
        yoff shifts an XZ star toward -Y so it sits PROUD of the frame it hangs on
        (a star coplanar with, or behind, a 4 cm rail is simply occluded by it).
        """
        def place(px, py, off):
            if plane == "XY":
                return (px, py, cz + off)
            return (px, cy + yoff + off, py)

        ci = (cx, cy) if plane == "XY" else (cx, cz)   # in-plane centre
        pts = []
        for i in range(10):
            a = rot + math.pi / 2 + i * math.pi / 5
            r = R if (i % 2 == 0) else R * inner
            pts.append((ci[0] + r * math.cos(a), ci[1] + r * math.sin(a)))
        f = [place(x, y, thick * 0.5) for (x, y) in pts]
        b = [place(x, y, -thick * 0.5) for (x, y) in pts]
        cf = place(ci[0], ci[1], thick * 0.5)
        cb = place(ci[0], ci[1], -thick * 0.5)
        for i in range(10):
            j = (i + 1) % 10
            self.tri(cf, f[i], f[j], zone)
            self.tri(cb, b[j], b[i], zone)
            self.quad(f[i], f[j], b[j], b[i], zone)
        if boss:
            if plane == "XY":
                self.tube((cx, cy, cz - thick * 0.5 - 1.2), (cx, cy, cz + thick * 0.5 + 1.2),
                          R * 0.20, R * 0.20, 8, zone)
            else:
                self.tube((cx, cy + yoff - thick * 0.5 - 1.2, cz),
                          (cx, cy + yoff + thick * 0.5 + 1.2, cz),
                          R * 0.20, R * 0.20, 8, zone)

    def scroll(self, cx, cy, cz, R, tube_r, turns, seg=16, zone="Iron", plane="XZ"):
        """Volute: a spiral of tapering tube. The signature cast-iron park motif."""
        pts = []
        for i in range(seg + 1):
            t = i / seg
            a = turns * 2 * math.pi * t
            r = R * (1.0 - 0.78 * t)
            if plane == "XZ":
                pts.append((cx + r * math.cos(a), cy, cz + r * math.sin(a)))
            else:
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a), cz))
        for i in range(seg):
            rr0 = tube_r * (1.0 - 0.45 * (i / seg))
            rr1 = tube_r * (1.0 - 0.45 * ((i + 1) / seg))
            self.tube(pts[i], pts[i + 1], rr0, rr1, 6, zone, caps=False)


# ===========================================================================
# 1. SM_ParkLampPost -- cast-iron park lamp, fixture real and at 400 cm
# ===========================================================================
# Geometry budget by height:
#   0  -  34  stepped octagonal base + 12 flutes
#  34 -  62  fluted drum, 12 half-round flutes
#  62 - 372  tapered fluted column, r 15.5 -> 10.5, flutes fade out at 250
#  collars at 78, 300, 366
# 366 - 400  scroll arm out to +X 74
# 378 - 432  REFLECTOR + GLASS SHADE + 4-RIB CAGE, emitter bulb centre z=400
# total 432 cm; the point light belongs at (x=+74, 0, 400).
def park_lamp_post():
    m = Mesh()
    HX = 68.0                      # head centre in X; the arm tip embeds in the cap
    # ---- base: three stepped octagons so it reads as cast iron, not a disc
    m.lathe(0, 0, [(0, 0), (34, 0), (34, 11), (30, 15), (30, 23)], 8, "Iron")
    m.lathe(0, 0, [(0, 23), (30, 23), (30, 26), (26, 34)], 8, "Iron")
    # pedestal fillet
    m.lathe(0, 0, [(0, 34), (26, 34), (22, 44), (20, 50)], 12, "Iron")
    # ---- fluted drum 34 -> 62
    m.lathe(0, 0, [(0, 50), (20, 50), (19.5, 62)], 12, "Iron")
    for i in range(12):
        a = 2 * math.pi * i / 12 + math.pi / 12
        cx, cy = 20.4 * math.cos(a), 20.4 * math.sin(a)
        m.tube((cx, cy, 34), (cx, cy, 62), 1.9, 1.4, 6, "Iron")
    # collar at the base of the column
    m.lathe(0, 0, [(16.5, 62), (22.0, 62), (22.0, 66), (20.0, 70),
                   (20.0, 74), (16.5, 78), (0, 78)], 12, "Iron")
    # ---- tapered fluted column 78 -> 366
    COL_Z0, COL_Z1, R0, R1 = 78.0, 366.0, 15.5, 10.5
    m.lathe(0, 0, [(0, 78), (R0, 78), (R1, COL_Z1)], 12, "Iron")
    for i in range(12):
        a = 2 * math.pi * i / 12 + math.pi / 12
        # The two segments OVERLAP (80..253 and 249..300) rather than meeting at
        # 250. Butt-jointed they put two cap fans 0.006 cm apart, facing opposite
        # ways -- the one pair in the whole set that UE could weld into a
        # coincident double-sided face.
        for (za, zb) in ((80, 253), (249, 300)):
            ra = R0 + (R1 - R0) * (za - COL_Z0) / (COL_Z1 - COL_Z0)
            rb = R0 + (R1 - R0) * (zb - COL_Z0) / (COL_Z1 - COL_Z0)
            m.tube(((ra + 0.5) * math.cos(a), (ra + 0.5) * math.sin(a), za),
                   ((rb + 0.5) * math.cos(a), (rb + 0.5) * math.sin(a), zb),
                   1.5, 1.4, 6, "Iron")
    # mid collar
    m.lathe(0, 0, [(R1 + 1.4, 292), (R1 + 4.5, 294), (R1 + 4.5, 299),
                   (R1 + 1.4, 301)], 12, "Iron")
    # ---- capital under the arm
    m.lathe(0, 0, [(0, 350), (R1 + 2.0, 350), (14.5, 358), (14.5, 366),
                   (12.0, 372), (0, 372)], 12, "Iron")
    m.ring(0, 0, 368, 13.2, 1.5, 12, "Iron")

    # ---- cantilevered scroll arm. The tip runs in HORIZONTALLY at z=410 and
    # embeds in the head cap's skirt, clear above the bulb (top 406.5). First build
    # ran the arm down into the bulb at z=400.
    steps = 10
    prev = None
    for i in range(steps + 1):
        t = i / steps
        x = 68.0 * t
        z = 366.0 + 44.0 * min(1.0, t * 1.9) ** 0.9
        r = 5.6 - 2.2 * t
        if prev is not None:
            m.tube(prev[:3], (x, 0, z), prev[3], r, 8, "Iron")
        prev = (x, 0.0, z, r)
    # volute under the arm root
    m.scroll(0, 0, 372, 9.5, 2.1, 0.75, 14, "Iron", plane="XZ")
    # struts: arm -> column, two of them
    for a in (0.55, 2.10):
        m.tube((0, 0, 330), (34 * math.cos(a), 34 * math.sin(a), 388),
               1.5, 1.2, 6, "Iron")    # ---- GLASS BELL, the visible fixture. A real 1.4 cm shell: outer face
    # (6.0,404) -> (26.0,378), rim, inner face back up. Inner radius at the
    # emitter height (z=400) is 9.6 cm, so the r=4.8 bulb is genuinely INSIDE it
    # with ~4.8 cm of air. The first build had the bulb behind a full metal cone
    # and you could not see it at all, which defeats the point of the fixture.
    m.lathe(HX, 0, [(6.0, 404), (26.0, 378), (26.0, 374.0), (24.6, 374.0),
                    (7.4, 403), (7.4, 404)], 16, "Opal")
    # ---- EMITTER: the sodium bulb itself, centre exactly z=400
    m.lathe(HX, 0, [(0, 393.5), (4.0, 395.0), (4.8, 400.0), (4.0, 405.0),
                    (0, 406.5)], 12, "Lamp")
    m.tube((HX, 0, 406.5), (HX, 0, 411.0), 1.7, 1.7, 8, "Brass")
    # ---- REFLECTOR: a down-turned rain hood below the bell rim, the part that
    # actually throws the sodium pool onto the path
    m.lathe(HX, 0, [(26.0, 376.0), (34.0, 366.0), (34.0, 362.0), (25.0, 372.0)],
            16, "IronLt")
    m.lathe(HX, 0, [(34.0, 366.0), (36.2, 366.0), (36.2, 360.5), (34.0, 360.5)],
            16, "Iron")
    # ---- CAGE: 4 ribs on a quarter ellipse from the hood rim (r=35, z=366) up to
    # the cap skirt (r=11.5, z=408). The first build used a sine/cosine pair that
    # left the rib ends hanging 36 cm BELOW the bell, which read as spider legs.
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for k in range(7):
            th = (math.pi * 0.5) * k / 6.0
            rad = 11.5 + 23.5 * math.cos(th)
            zz = 366.0 + 42.0 * math.sin(th)
            pts.append((HX + rad * ca, rad * sa, zz))
        for k in range(6):
            m.tube(pts[k], pts[k + 1], 1.3, 1.3, 5, "Iron", caps=False)
    # head cap with a vent chimney; the arm tip sits inside its skirt
    m.lathe(HX, 0, [(0, 421), (10.5, 419), (11.5, 415), (11.5, 402),
                    (5.6, 402), (5.6, 409), (0, 411)], 12, "Iron")
    m.tube((HX, 0, 421), (HX, 0, 428), 2.2, 1.4, 8, "Brass")
    m.lathe(HX, 0, [(0, 432), (3.4, 430), (2.6, 428), (0, 428)], 8, "Brass")
    return m

# ===========================================================================
# 1b. SM_ParkGlobeLamp -- straight post + spherical opal globe, globe at 350
# ===========================================================================
def park_globe_lamp():
    m = Mesh()
    m.lathe(0, 0, [(0, 0), (30, 0), (30, 10), (26, 14), (26, 22)], 8, "Iron")
    m.lathe(0, 0, [(0, 22), (26, 22), (26, 25), (21, 32), (20, 40)], 12, "Iron")
    for i in range(10):
        a = 2 * math.pi * i / 10 + math.pi / 10
        m.tube((20.6 * math.cos(a), 20.6 * math.sin(a), 32),
               (20.0 * math.cos(a), 20.0 * math.sin(a), 58), 1.8, 1.5, 6, "Iron")
    m.lathe(0, 0, [(15.0, 40), (22.0, 40), (22.0, 45), (17.5, 50), (0, 50)], 12, "Iron")
    # straight tapered shaft
    m.lathe(0, 0, [(0, 50), (15.0, 50), (9.5, 286)], 12, "Iron")
    m.lathe(0, 0, [(9.5 + 1.2, 150), (9.5 + 4.2, 153), (9.5 + 4.2, 159),
                   (9.5 + 1.2, 162)], 12, "Iron")
    m.lathe(0, 0, [(9.5 + 1.2, 232), (9.5 + 4.2, 235), (9.5 + 4.2, 241),
                   (9.5 + 1.2, 244)], 12, "Iron")
    # ---- crown: 4 scroll arms cradling the globe, globe centre z=350
    m.lathe(0, 0, [(0, 278), (12.0, 278), (15.0, 286), (15.0, 292),
                   (11.0, 298), (0, 298)], 12, "Iron")
    for i in range(4):
        a = i * math.pi / 2
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for k in range(7):
            t = k / 6.0
            r = 15.0 - 3.0 * t
            pts.append((r * ca, r * sa, 294 + 44 * (t ** 0.8)))
        for k in range(6):
            m.tube(pts[k], pts[k + 1], 2.0, 1.7, 6, "Iron", caps=False)
        m.scroll(0, 0, 300, 7.0, 1.6, 0.7, 12, "Iron",
                 plane="XZ" if i % 2 == 0 else "YZ")
    # ---- GLOBE: sphere r=26, centre z=350, real shell (outer + inner)
    SG, R = 16, 26.0
    # lathe the sphere as a closed profile so it is a genuine shell, not a balloon
    prof_o, prof_i = [], []
    for i in range(SG + 1):
        t = -math.pi / 2 + math.pi * i / SG
        prof_o.append((R * math.cos(t), 350 + R * math.sin(t)))
        prof_i.append(((R - 1.6) * math.cos(t), 350 + (R - 1.6) * math.sin(t)))
    m.lathe(0, 0, prof_o + prof_i[::-1], 18, "Opal")
    # emitter bulb inside the globe at exactly 350
    m.lathe(0, 0, [(0, 344.0), (4.0, 345.5), (5.0, 350.0), (4.0, 354.5),
                   (0, 356.0)], 12, "Lamp")
    m.tube((0, 0, 356), (0, 0, 368), 1.6, 1.6, 8, "Brass")
    # top cap + finial
    m.lathe(0, 0, [(0, 374), (9.0, 372), (11.0, 368), (11.0, 363),
                   (8.0, 363), (8.0, 367), (0, 370)], 12, "Iron")
    m.lathe(0, 0, [(0, 396), (3.6, 394), (2.8, 391), (0, 391)], 8, "Brass")
    m.tube((0, 0, 374), (0, 0, 391), 2.4, 1.6, 8, "Brass")
    return m


# ===========================================================================
# 2. SM_ParkFencePost / SM_ParkFenceRun -- 1.6 m cast-iron picket fence
# ===========================================================================
FENCE_H = 160.0


def park_fence_post():
    """Single post, 1.6 m to the finial tip. Authored at the origin, base at z=0."""
    m = Mesh()
    m.lathe(0, 0, [(0, 0), (13.0, 0), (13.0, 5.0), (10.5, 8.0), (10.5, 11.0)], 8, "Iron")
    m.box((-4.2, -4.2, 11.0), (4.2, 4.2, 30.0), "Iron")
    m.lathe(0, 0, [(0, 30), (7.4, 30), (7.4, 33), (5.6, 37)], 8, "Iron")
    # shaft, slight entasis
    m.lathe(0, 0, [(0, 37), (5.2, 37), (4.6, 74), (4.6, 118), (4.0, 124)], 8, "Iron")
    m.lathe(0, 0, [(4.0, 124), (6.2, 126), (6.2, 130), (4.0, 132)], 8, "Iron")
    # spear finial
    m.lathe(0, 0, [(0, 160), (2.3, 152.5), (4.0, 134.0), (4.0, 126.0),
                   (0, 126.0)], 6, "Iron")
    # two decorative collars
    m.lathe(0, 0, [(4.6, 84), (6.4, 86), (6.4, 91), (4.6, 93)], 8, "Iron")
    return m


def park_fence_run():
    """Exactly 4.0 m long, posts at x = -200, 0, +200 so it tiles at 2 m pitch."""
    m = Mesh()
    HALF = 200.0
    for px in (-HALF, 0.0, HALF):
        p = park_fence_post()
        m.merge(p, (px, 0.0, 0.0))
    # two horizontal rails + a bottom kerb rail
    RAILS = ((30.0, 37.0), (100.0, 108.0), (139.0, 146.0))
    for (z0, z1) in RAILS:
        m.box((-HALF, -2.2, z0), (HALF, 2.2, z1), "Iron")
        m.box((-HALF, -3.0, z0 - 0.8), (HALF, 3.0, z0), "Iron")
    # pickets with spear finials, 20 cm pitch, skipping post footprints
    PITCH = 20.0
    n = int((2 * HALF) / PITCH)
    for i in range(1, n):
        x = -HALF + PITCH * i
        if min(abs(x - p) for p in (-HALF, 0.0, HALF)) < 9.0:
            continue
        m.box((x - 2.0, -1.5, 24.0), (x + 2.0, 1.5, 120.0), "Iron")
        m.box((x - 2.6, -2.0, 24.0), (x + 2.6, 2.0, 30.0), "Iron")
        m.lathe(x, 0, [(0, 152.0), (2.2, 145.0), (2.2, 121.0), (0, 121.0)],
                6, "Iron")
    return m


# ===========================================================================
# 3. SM_ParkBench -- 1.8 m slatted bench, cast-iron scrolled ends
# ===========================================================================
def park_bench():
    m = Mesh()
    L = 90.0          # half length
    SEAT = 45.0       # seat height
    D = 23.0          # half depth of the seat
    for sx in (-L + 9.0, L - 9.0):
        # cast-iron end frame, one continuous cast silhouette
        m.box((sx - 4.0, -D - 3.0, 0.0), (sx + 4.0, -D + 3.0, 4.5), "Iron")   # foot pad
        m.box((sx - 3.4, -D, 4.5), (sx + 3.4, -D + 5.0, SEAT - 5.0), "Iron")  # front leg
        m.box((sx - 3.4, D - 5.0, 4.5), (sx + 3.4, D, SEAT - 5.0), "Iron")    # rear leg
        # seat rail + back stile as one raked member
        m.box((sx - 3.0, -D - 1.5, SEAT - 5.0), (sx + 3.0, -D + 4.0, SEAT), "Iron")
        m.box((sx - 3.0, D - 6.0, SEAT - 5.0), (sx + 3.0, D - 1.0, SEAT), "Iron")
        m.tube((sx, D - 4.0, SEAT - 2.0), (sx, D + 8.0, 92.0), 3.0, 2.6, 6, "Iron")
        # back top rail with a curl
        m.box((sx - 3.2, D + 3.0, 86.0), (sx + 3.2, D + 9.5, 92.0), "Iron")
        m.scroll(sx, D - 1.0, 78.0, 8.5, 1.9, 0.8, 14, "Iron", plane="YZ")
        m.scroll(sx, -D + 1.0, 30.0, 6.5, 1.6, 0.7, 12, "Iron", plane="YZ")
        # stretcher
        m.tube((sx, -D + 2.0, 17.0), (sx, D - 2.0, 17.0), 1.9, 1.9, 6, "Iron")
    # seat slats -- 4 boards, 7 cm wide, 3.2 cm gaps. The 5 x 7.2 cm boards with
    # 2.4 cm gaps of the first build merged into a slab at promenade distance
    # (a 2.4 cm gap is sub-pixel from 9 m); 3.2 cm reads as four distinct boards.
    SL = [(-D + 1.0, -D + 8.0), (-D + 11.2, -D + 18.2),
          (D - 18.2, D - 11.2), (D - 8.0, D - 1.0)]
    for (y0, y1) in SL:
        m.box((-L + 2.0, y0, SEAT - 2.4), (L - 2.0, y1, SEAT), "WoodLt")
    # back slats, raked
    for k in range(4):
        z = 52.0 + k * 9.2
        t = (z - 50.0) / 42.0
        y = D - 2.0 + t * 10.0
        m.box((-L + 2.0, y - 1.9, z), (L - 2.0, y + 1.9, z + 6.6), "Wood")
    return m


# ===========================================================================
# 4. SM_ParkBin -- USSR mesh basket bin on a post, real woven wire
# ===========================================================================
def park_bin():
    m = Mesh()
    m.lathe(0, 0, [(0, 0), (22, 0), (22, 5), (17, 8)], 10, "Stone")
    m.tube((0, 0, 8), (0, 0, 104), 6.0, 5.4, 10, "Iron")
    m.lathe(0, 0, [(0, 60), (7.4, 62), (7.4, 68), (0, 70)], 10, "Iron")
    m.lathe(0, 0, [(0, 100), (8.0, 102), (8.0, 108), (0, 110)], 10, "Iron")
    # ---- basket: 15 vertical wires + 6 hoops, a real mesh, r 34 -> 30
    Z0, Z1, RB, RT = 112.0, 172.0, 34.0, 30.0
    NW = 15
    for i in range(NW):
        a = 2 * math.pi * i / NW
        m.tube((RB * math.cos(a), RB * math.sin(a), Z0),
               (RT * math.cos(a), RT * math.sin(a), Z1), 1.5, 1.5, 5, "Iron", caps=False)
    for k in range(6):
        t = k / 5.0
        z = Z0 + (Z1 - Z0) * t
        r = RB + (RT - RB) * t
        m.ring(0, 0, z, r, 1.1, 14, "Iron")
    # top rim + bottom rim
    m.lathe(0, 0, [(RT, Z1 - 2.0), (RT + 3.0, Z1 - 2.0), (RT + 3.0, Z1 + 3.0),
                   (RT, Z1 + 3.0)], 14, "Iron")
    m.lathe(0, 0, [(RB, Z0 - 3.0), (RB + 2.5, Z0 - 3.0), (RB + 2.5, Z0 + 2.0),
                   (RB, Z0 + 2.0)], 14, "Iron")
    # domed lid, open slot on one side
    m.lathe(0, 0, [(0, Z1 + 20.0), (10, Z1 + 18.5), (RT + 2, Z1 + 4.0),
                   (RT + 2, Z1 + 3.0), (RT, Z1 + 3.0)], 14, "Iron")
    m.tube((0, 0, Z1 + 20), (0, 0, Z1 + 26), 2.4, 1.6, 8, "Brass")
    m.lathe(0, 0, [(0, Z1 + 30.0), (3.2, Z1 + 28.0), (2.4, Z1 + 26.0), (0, Z1 + 26.0)],
            8, "Brass")
    return m


# ===========================================================================
# 5. SM_ParkBusStop -- 4 posts, corrugated roof, bench, route sign
# ===========================================================================
def park_bus_stop():
    m = Mesh()
    HX, HY = 190.0, 72.0
    TOP, EAVE = 244.0, 212.0
    for sx in (-HX, HX):
        for sy in (-HY, HY):
            m.box((sx - 17, sy - 17, 0), (sx + 17, sy + 17, 9), "Stone")
            m.tube((sx, sy, 9), (sx, sy, TOP), 5.6, 5.0, 10, "Iron")
            m.lathe(sx, sy, [(0, TOP), (7.4, TOP), (7.4, TOP + 5.0), (0, TOP + 5.0)],
                    10, "Iron")
    # ---- corrugated roof: a real folded sheet, ridge along X at y=0
    x0, x1 = -HX - 26, HX + 26
    y0, y1 = -HY - 34, HY + 34
    NF = 11                                     # folds; 19 cm pitch reads at distance
    for i in range(NF):
        a = y0 + (y1 - y0) * i / NF
        b = y0 + (y1 - y0) * (i + 1) / NF
        am = (a + b) * 0.5
        T, S = 1.2, 0.0   # sheet thickness offset
        # top of the fold (valley a -> apex am -> valley b)
        m.quad((x0, a, TOP + 8.0), (x1, a, TOP + 8.0),
               (x1, am, TOP + 30.0), (x0, am, TOP + 30.0), "Roof")
        m.quad((x0, am, TOP + 30.0), (x1, am, TOP + 30.0),
               (x1, b, TOP + 8.0), (x0, b, TOP + 8.0), "Roof")
        # underside, so the sheet is a shell and not a one-sided card
        m.quad((x0, a, TOP + 8.0 - T), (x1, a, TOP + 8.0 - T),
               (x1, am, TOP + 30.0 - T), (x0, am, TOP + 30.0 - T), "Roof")
        m.quad((x0, am, TOP + 30.0 - T), (x1, am, TOP + 30.0 - T),
               (x1, b, TOP + 8.0 - T), (x0, b, TOP + 8.0 - T), "Roof")
        # valley closing strip + the two sheet edges at x0 / x1
        m.quad((x0, b, TOP + 8.0), (x1, b, TOP + 8.0),
               (x1, b, TOP + 8.0 - T), (x0, b, TOP + 8.0 - T), "Roof")
        m.quad((x0, a, TOP + 8.0), (x0, b, TOP + 8.0),
               (x0, b, TOP + 8.0 - T), (x0, a, TOP + 8.0 - T), "Roof")
        m.quad((x1, b, TOP + 8.0), (x1, a, TOP + 8.0),
               (x1, a, TOP + 8.0 - T), (x1, b, TOP + 8.0 - T), "Roof")
        del S
    # roof edge fascia on both long sides
    m.box((x0, y0 - 3, TOP + 4.0), (x1, y0 + 1, TOP + 10.0), "Roof")
    m.box((x0, y1 - 1, TOP + 4.0), (x1, y1 + 3, TOP + 10.0), "Roof")
    # Rafters, RAKED to follow the roof soffit (which runs TOP+6.8 at the valley
    # to TOP+32.8 at the ridge). An axis-aligned box here keeps its top at
    # TOP+31 all the way out and spears straight through the sheet at the eave.
    for sx in (-HX, HX):
        for (ya, yb) in ((y0 + 6, 0.0), (0.0, y1 - 6)):
            za = TOP + 6.0 + (30.0 - 6.0) * (1.0 - abs(ya) / ((y1 - y0) * 0.5))
            zb = TOP + 6.0 + (30.0 - 6.0) * (1.0 - abs(yb) / ((y1 - y0) * 0.5))
            m.tube((sx, ya, za - 3.0), (sx, yb, zb - 3.0), 3.4, 3.4, 6, "Wood")
    # ridge beam + eave beams
        m.box((-HX - 20, -4, TOP + 24), (HX + 20, 4, TOP + 29), "Wood")
        for (yy, dz) in ((y0 + 4, TOP + 2), (y1 - 4, TOP + 2)):
            m.box((-HX - 20, yy - 4, dz), (HX + 20, yy + 4, dz + 7), "Wood")
    # ---- back wall: a real windbreak. Lower boarded panel, a top rail at the
    # eave, and 5 mullions that actually connect the two. (First build had the
    # mullions floating 92 cm above the panel with nothing to hold them.)
    m.box((-HX + 8, HY - 6, 12), (HX - 8, HY - 2, 108), "Wood")
    m.box((-HX + 8, HY - 8, 108), (HX - 8, HY, 116), "Wood")
    m.box((-HX + 8, HY - 8, 198), (HX - 8, HY, 206), "Wood")
    for k in range(5):
        x = -HX + 20 + k * ((2 * HX - 40) / 4)
        m.box((x - 4, HY - 7, 116), (x + 4, HY - 3, 198), "Wood")
    # ---- bench inside, centred a little left of the posts
    b = park_bench()
    m.merge(b, (-40, 0, 0))
    # ---- route sign plate on the front-left post
    SX, SY = -HX + 2, -HY - 2
    m.tube((SX, SY, 96), (SX, SY, 216), 3.0, 2.6, 8, "Iron")
    m.box((SX - 2.0, SY - 3.0, 150), (SX + 2.0, SY + 3.0, 216), "Iron")
    m.box((SX - 1.0, SY - 34, 152), (SX + 1.0, SY - 2.0, 214), "Sign")
    m.box((SX - 2.2, SY - 35.2, 150.8), (SX + 2.2, SY - 33.0, 214.2), "Iron")
    # two painted route bars on the plate
    m.box((SX - 1.6, SY - 30.0, 196), (SX + 1.6, SY - 6.0, 202), "Paint")
    m.box((SX - 1.6, SY - 26.0, 186), (SX + 1.6, SY - 6.0, 190), "Paint")
    return m


# ===========================================================================
# 6. SM_ParkMonumentBase -- stepped chamfered plinth, exactly 120 cm
# ===========================================================================
def park_monument_base():
    m = Mesh()
    m.frustum(0, 0, 0, 32, (60, 60), (60, 60), "Stone")
    m.frustum(0, 0, 32, 62, (50, 50), (50, 50), "Stone")
    m.frustum(0, 0, 62, 90, (42, 42), (42, 42), "Stone")
    m.frustum(0, 0, 90, 99, (42, 42), (37, 37), "Stone")      # chamfer
    m.frustum(0, 0, 99, 108, (43, 43), (43, 43), "Stone")    # cap course
    m.frustum(0, 0, 108, 120, (45, 45), (45, 45), "Stone")   # top slab
    # recessed reveal band so it is not a wedding cake of plain boxes
    for (z0, z1, r) in ((26, 32, 56), (56, 62, 46), (86, 90, 38)):
        m.frustum(0, 0, z0, z1, (r, r), (r, r), "Stone")
    return m


# ===========================================================================
# 7. SM_ParkGate -- two 1.8 m piers, iron double leaf, Soviet star, arch board
# ===========================================================================
def park_gate():
    m = Mesh()
    PX = 250.0        # pier centre offset in X
    # ---- masonry piers
    for sx in (-PX, PX):
        m.frustum(sx, 0, 0, 26, (42, 42), (39, 39), "Stone")
        m.frustum(sx, 0, 26, 150, (33, 33), (30, 30), "Stone")
        m.frustum(sx, 0, 150, 162, (30, 30), (25, 25), "Stone")
        m.frustum(sx, 0, 162, 172, (30, 30), (30, 30), "Stone")
        m.frustum(sx, 0, 172, 180, (33, 33), (33, 33), "Stone")
    # ---- wrought-iron double leaf. Leaves stop at the pier inner face (x=+-217)
    # so nothing pokes into the masonry.
    LEAF_W, Z0, Z1 = 214.0, 14.0, 200.0
    for sgn in (-1, 1):
        # outer frame
        m.box((sgn * 6, -3.0, Z0), (sgn * 18, 3.0, Z1), "Iron")            # hinge stile
        m.box((sgn * (LEAF_W - 12), -3.0, Z0), (sgn * LEAF_W, 3.0, Z1), "Iron")
        m.box((sgn * 6, -4.0, Z1 - 12), (sgn * LEAF_W, 4.0, Z1), "Iron")     # top rail
        m.box((sgn * 6, -4.0, Z0), (sgn * LEAF_W, 4.0, Z0 + 11), "Iron")    # bottom rail
        m.box((sgn * 6, -3.0, 96), (sgn * LEAF_W, 3.0, 104), "Iron")        # mid rail
        # vertical bars
        n = 9
        for i in range(1, n):
            x = sgn * (6 + (LEAF_W - 18) * i / n)
            m.box((x - 2.2, -2.0, Z0 + 11), (x + 2.2, 2.0, Z1 - 12), "Iron")
        # spear finials along the bottom rail
        for i in range(n + 1):
            x = sgn * (6 + (LEAF_W - 18) * i / n)
            m.lathe(x, 0, [(0, 24.0), (2.4, 18.0), (2.4, 11.0), (0, 11.0)], 6, "Iron")
        # spear finials on the two stile tops
        for x in (sgn * 6, sgn * LEAF_W):
            m.lathe(x, 0, [(0, 222.0), (2.6, 214.0), (2.6, Z1), (0, Z1)], 6, "Iron")
        # ---- SOVIET STAR, upright in the leaf plane, R=30, centred z=146.
        # rot=0 puts one point straight UP. yoff=-5 stands it 1 cm proud of the
        # 4 cm-deep rails; without it the rails simply occlude it. R=30 (not 34)
        # and z=146 (not 176) puts it inside the 104..188 panel with 12 cm of
        # clearance instead of slapped across three rails.
        m.star5(sgn * 106, 0, 146.0, 30.0, 7.0, "Brass", rot=0.0, boss=True,
                plane="XZ", yoff=-5.0)
        # scrolls in the lower panel
        m.scroll(sgn * 62, 0, 52, 13.0, 2.0, 0.85, 14, "Iron", plane="XZ")
        m.scroll(sgn * 152, 0, 52, 13.0, 2.0, 0.85, 14, "Iron", plane="XZ")
    # ---- arch sign board. Circle through (+-250, 180) and apex (0, 360):
    # centre (0, 96.4), R = 263.6, so the arch SPRINGS FROM THE PIER TOPS and the
    # pediment is a believable 1.45 m instead of the 2 m slab the first build gave.
    AR, AZ = 263.6, 96.4
    A0, A1 = -0.031, math.pi + 0.031
    NA = 30
    for i in range(NA):
        t0 = A0 + (A1 - A0) * i / NA
        t1 = A0 + (A1 - A0) * (i + 1) / NA
        c0, s0_ = math.cos(t0), math.sin(t0)
        c1, s1_ = math.cos(t1), math.sin(t1)
        o0 = (c0 * (AR + 13), AZ + s0_ * (AR + 13))
        o1 = (c1 * (AR + 13), AZ + s1_ * (AR + 13))
        n0 = (c0 * (AR - 13), AZ + s0_ * (AR - 13))
        n1 = (c1 * (AR - 13), AZ + s1_ * (AR - 13))
        # iron band, 26 cm deep in Y
        m.quad((o0[0], -8.0, o0[1]), (o1[0], -8.0, o1[1]),
               (o1[0], 8.0, o1[1]), (o0[0], 8.0, o0[1]), "Iron")
        m.quad((o1[0], -8.0, o1[1]), (n1[0], -8.0, n1[1]),
               (n0[0], -8.0, n0[1]), (o0[0], -8.0, o0[1]), "Iron")
        m.quad((n0[0], -8.0, n0[1]), (n1[0], -8.0, n1[1]),
               (n1[0], 8.0, n1[1]), (n0[0], 8.0, n0[1]), "Iron")
        m.quad((o0[0], 8.0, o0[1]), (o1[0], 8.0, o1[1]),
               (n1[0], 8.0, n1[1]), (n0[0], 8.0, n0[1]), "Iron")
    # ---- pediment infill: vertical planks under the arch, dark park green.
    # Top edge follows radius AR-16, i.e. a 3 cm air gap inside the arch band --
    # at AR-13 it was coincident with the band and the two fought in the z-buffer.
    BZ0 = 205.0
    AR_IN = AR - 16.0
    NC = 16
    for i in range(NC):
        xa = -214.0 + 428.0 * i / NC
        xb = -214.0 + 428.0 * (i + 1) / NC
        za = AZ + math.sqrt(max(0.0, AR_IN * AR_IN - xa * xa))
        zb = AZ + math.sqrt(max(0.0, AR_IN * AR_IN - xb * xb))
        m.quad((xa, -5.0, BZ0), (xb, -5.0, BZ0), (xb, -5.0, zb), (xa, -5.0, za), "Paint")
        m.quad((xa, 5.0, BZ0), (xb, 5.0, BZ0), (xb, 5.0, zb), (xa, 5.0, za), "Paint")
        m.quad((xa, -5.0, BZ0), (xb, -5.0, BZ0), (xb, 5.0, BZ0), (xa, 5.0, BZ0), "Paint")
        m.quad((xb, 5.0, zb), (xb, -5.0, zb), (xa, -5.0, za), (xa, 5.0, za), "Paint")
    # gilt name band + a roundel: dark iron disc, gilt star IN FRONT of it
    m.box((-180, -10.0, 250), (180, 10.0, 262), "Brass")
    m.tube((0, -11.0, 300.0), (0, 11.0, 300.0), 26.0, 26.0, 16, "Iron")
    m.star5(0, 0, 300.0, 17.0, 5.0, "Brass", rot=0.0, boss=False, plane="XZ", yoff=-13.0)
    # frame rail under the board
    m.box((-218, -9.0, 196), (218, 9.0, 212), "Iron")
    m.box((-218, -9.0, 186), (218, 9.0, 194), "Iron")
    # medallion standing on the arch crown; star in FRONT of the disc, not behind
    m.tube((0, -6.0, 400.0), (0, 10.0, 400.0), 25.0, 25.0, 16, "Iron")
    m.star5(0, 0, 400.0, 18.0, 5.0, "Brass", rot=0.0, boss=False, plane="XZ", yoff=-7.0)
    return m


# ===========================================================================
# 8. SM_ParkKiosk -- wooden kiosk, corrugated awning, serving hatch
# ===========================================================================
def park_kiosk():
    m = Mesh()
    W, D = 130.0, 110.0          # half extents
    WALL, RIDGE = 230.0, 300.0
    T = 9.0
    HZ0, HZ1 = 104.0, 192.0      # serving hatch opening
    HX0, HX1 = -62.0, 62.0
    # plinth
    m.frustum(0, 0, 0, 14, (W + 8, D + 8), (W + 8, D + 8), "Stone")
    # walls: -Y solid, +-X solid, and +Y built AROUND the hatch opening so the
    # hatch is a real hole. A solid +Y box here z-fights with the board and
    # renders as moire -- that was the first build's bug.
    m.box((-W, -D, 14), (W, -D + T, WALL), "Wood")
    m.box((-W, -D + T, 14), (-W + T, D - T, WALL), "Wood")
    m.box((W - T, -D + T, 14), (W, D - T, WALL), "Wood")
    m.box((-W, D - T, 14), (HX0, D, WALL), "Wood")             # left of hatch
    m.box((HX1, D - T, 14), (W, D, WALL), "Wood")              # right of hatch
    m.box((HX0, D - T, HZ1), (HX1, D, WALL), "Wood")           # over the hatch
    m.box((-W, D - T, 14), (HX0, D, HZ0), "Wood")              # under the hatch
    # counter-side reveal: 4 thin strips lining the opening's inner perimeter.
    # A single solid box here (first build) PLUGGED the hatch -- it read as a pale
    # panel, not a hole.
    RY0, RY1 = D - T, D - T + 1.6
    m.box((HX0, RY0, HZ0), (HX1, RY1, HZ0 + 1.6), "Plaster")        # sill
    m.box((HX0, RY0, HZ1 - 1.6), (HX1, RY1, HZ1), "Plaster")        # head
    m.box((HX0, RY0, HZ0), (HX0 + 1.6, RY1, HZ1), "Plaster")        # left jamb
    m.box((HX1 - 1.6, RY0, HZ0), (HX1, RY1, HZ1), "Plaster")        # right jamb
    # corner boards
    for sx in (-W, W):
        for sy in (-D, D - T):
            m.box((sx - 7 if sx < 0 else sx - 1, sy - 7 if sy < 0 else sy - 1, 14),
                  (sx + 1 if sx < 0 else sx + 7, sy + 1 if sy < 0 else sy + 7, WALL),
                  "WoodLt")
    # ---- serving hatch frame on the outside face
    m.box((HX0 - 8, D - T - 4, HZ0 - 8), (HX1 + 8, D + 3, HZ0), "WoodLt")
    m.box((HX0 - 8, D - T - 4, HZ1), (HX1 + 8, D + 3, HZ1 + 8), "WoodLt")
    m.box((HX0 - 8, D - T - 4, HZ0 - 8), (HX0, D + 3, HZ1 + 8), "WoodLt")
    m.box((HX1, D - T - 4, HZ0 - 8), (HX1 + 8, D + 3, HZ1 + 8), "WoodLt")
    # counter shelf, sloping out
    m.box((HX0 - 14, D, 100), (HX1 + 14, D + 30, 106), "WoodLt")
    for sx in (-HX0, HX1):
        m.tube((sx, D + 28, 106), (sx, D + 2, 196), 2.2, 2.0, 6, "Iron")
    # shutter, folded flat UP against the wall above the hatch. The first build
    # propped it out on stays that ran to z=236 and speared straight through the
    # awning; a flat-up shutter is what the hardware actually did and nothing
    # interpenetrates.
    m.box((HX0, D - T - 6, HZ1), (HX1, D - T, 252), "WoodLt")
    for k in range(3):
        z = 206 + k * 17
        m.box((HX0 - 2, D - T - 8, z), (HX1 + 2, D - T - 5, z + 5), "Wood")
    m.box((HX0 - 4, D - T - 8, HZ1), (HX0, D - T - 2, 254), "Iron")
    m.box((HX1, D - T - 8, HZ1), (HX1 + 4, D - T - 2, 254), "Iron")
    # ---- window on +X: frame + 4 panes
    m.box((W - T, 0, 118), (W, 92, 126), "WoodLt")
    m.box((W - T, 0, 196), (W, 92, 204), "WoodLt")
    m.box((W - T, 0, 118), (W, 6, 204), "WoodLt")
    m.box((W - T, 86, 118), (W, 92, 204), "WoodLt")
    m.box((W - 4, 42, 118), (W, 48, 204), "WoodLt")
    m.box((W - 4, 3, 152), (W, 42, 196), "Glass")
    m.box((W - 4, 48, 152), (W, 87, 196), "Glass")
    # ---- door on -X with 3 battens and a step
    m.box((-W, -62, 14), (-W + T, 6, 208), "Wood")
    for k in range(3):
        z = 40 + k * 56
        m.box((-W - 2, -58, z), (-W + 3, 2, z + 34), "WoodLt")
    m.box((-W - 5, -68, 0), (-W + 20, 12, 9), "Stone")
    m.tube((-W - 4, -6, 108), (-W - 12, -6, 108), 1.8, 1.8, 6, "Iron")
    # ---- gable roof, corrugated, ridge along X
    NR = 20
    y0, y1 = -D - 24, D + 24
    for i in range(NR):
        a = y0 + (y1 - y0) * i / NR
        b = y0 + (y1 - y0) * (i + 1) / NR
        am = (a + b) * 0.5
        m.quad((-W - 24, a, WALL + 6), (W + 24, a, WALL + 6),
               (W + 24, am, RIDGE), (-W - 24, am, RIDGE), "Roof")
        m.quad((-W - 24, am, RIDGE), (W + 24, am, RIDGE),
               (W + 24, b, WALL + 6), (-W - 24, b, WALL + 6), "Roof")
    m.box((-W - 26, y0 - 3, WALL + 2), (W + 26, y0 + 1, WALL + 8), "Roof")
    m.box((-W - 26, y1 - 1, WALL + 2), (W + 26, y1 + 3, WALL + 8), "Roof")
    # gable infill triangles
    for sx in (-W, W):
        m.tri((sx, -D + T, WALL), (sx, D - T, WALL), (sx, 0, RIDGE - 8), "Wood")
        m.tri((sx, D - T, WALL), (sx, -D + T, WALL), (sx, 0, RIDGE - 8), "Wood")
    # ridge cap
    m.box((-W - 26, -5, RIDGE - 2), (W + 26, 5, RIDGE + 8), "Roof")
    # ---- corrugated awning over the counter, raised clear of the hatch head so
    # nothing spears through it. inner edge z=234 at y=140, outer z=214 at y=214.
    AZ0, AZ1 = 140.0, 214.0
    AZI, AZO = 234.0, 214.0
    NF = 12
    ax0, ax1 = -96.0, 96.0
    for i in range(NF):
        a = ax0 + (ax1 - ax0) * i / NF
        b = ax0 + (ax1 - ax0) * (i + 1) / NF
        am = (a + b) * 0.5
        m.quad((a, AZ0, AZI), (am, AZ0, AZI - 4.0), (am, AZ1, AZO - 4.0),
               (a, AZ1, AZO), "Roof")
        m.quad((am, AZ0, AZI - 4.0), (b, AZ0, AZI), (b, AZ1, AZO),
               (am, AZ1, AZO - 4.0), "Roof")
    m.box((ax0 - 4, AZ1 - 4, AZO - 8.0), (ax1 + 4, AZ1 + 4, AZO + 2.0), "Roof")
    # ledger board on the wall carries the awning's inner edge
    m.box((ax0 - 6, D - 2, AZI - 11.0), (ax1 + 6, D + 6, AZI - 1.0), "WoodLt")
    # knee braces from under the awning, anchored well below it
    for sx in (-88.0, 88.0):
        m.tube((sx, D + 2, 178), (sx, AZ1 - 8, AZO - 2), 2.4, 2.0, 6, "Iron")
    return m


# ---------------------------------------------------------------- merge
def _merge(self, other, off):
    base = len(self.v)
    ox, oy, oz = off
    for (x, y, z) in other.v:
        self.v.append((x + ox, y + oy, z + oz))
    for (a, b, c) in other.f:
        self.f.append((a + base, b + base, c + base))
    self.j.extend(other.j)
    self.z.extend(other.z)
    return self


Mesh.merge = _merge


# ---------------------------------------------------------------- write
def _unit_dir(i):
    """Deterministic unit vector for bucket i. No RNG: re-runnable byte for byte."""
    h = (int(i) * 2654435761) & 0xFFFFFFFF
    ax = ((h & 0xFF) / 255.0) * 2.0 - 1.0
    ay = (((h >> 8) & 0xFF) / 255.0) * 2.0 - 1.0
    az = (((h >> 16) & 0xFF) / 255.0) * 2.0 - 1.0
    n = math.sqrt(ax * ax + ay * ay + az * az)
    if n < 1e-6:
        return (1.0, 0.0, 0.0)
    return (ax / n, ay / n, az / n)


def anti_weld(V):
    """Per-VERTEX epsilon >= EPS so no two elements land on an exact shared position.

    The offset magnitude is EPS * (occurrence rank within its position bucket), and the
    direction is a per-bucket unit vector. Two vertices in the same bucket therefore
    differ in magnitude by at least EPS, and |a*d1 - b*d2| >= |a - b| for unit d1,d2,
    so every coincident pair is separated by >= EPS -- GUARANTEED, not probabilistic.

    This must be BAKED INTO THE WRITTEN VERTICES. Computing it only for the UV
    projection (as the first version did) leaves the file full of exact position
    duplicates, which is precisely what UE welds.
    """
    n = V.shape[0]
    if n == 0:
        return V.copy()
    Q = np.round(V / WELD_TOL).astype(np.int64)         # WELD_TOL cm buckets
    uniq, inv, cnt = np.unique(Q, axis=0, return_inverse=True, return_counts=True)
    # rank of each vertex inside its bucket, in emission order
    order = np.lexsort((np.arange(n), inv))
    starts = np.cumsum(cnt) - cnt
    rank = np.empty(n, dtype=np.float64)
    rank[order] = np.arange(n) - starts[inv[order]]
    E = np.empty((n, 3), dtype=np.float64)
    for b in range(uniq.shape[0]):
        d = _unit_dir(b)
        sel = inv == b
        E[sel] = (rank[sel] + 1.0)[:, None] * np.array(d)[None, :] * EPS
    return V + E


def write_obj(m, name):
    """Z-up, cm, one usemtl, 3 vt per face, no shared verts, anti-weld baked in."""
    path = os.path.join(OUT, name + ".obj")
    n = len(m.f)
    V = np.array(m.v, dtype=np.float64).reshape(-1, 3) if m.v else np.zeros((0, 3))
    F = np.array(m.f, dtype=np.int64).reshape(-1, 3) if m.f else np.zeros((0, 3), np.int64)

    # BAKE the anti-weld epsilon, then re-lay the vertex list out in face order so
    # vertex index == vt index == 3*face + corner, with zero index arithmetic to get
    # wrong. Every triangle then owns exactly 3 private vertices.
    W = anti_weld(V)
    P = W[F].reshape(-1, 3)                             # (3n, 3)

    # per-face dominant-axis planar projection at cm/100, one UV per CORNER
    T3 = P.reshape(n, 3, 3)
    N = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0])
    ln = np.linalg.norm(N, axis=1)
    good = ln > 1e-9
    N[good] /= ln[good][:, None]
    ax = np.argmax(np.abs(N), axis=1)                   # dominant normal axis
    uv = np.zeros((n, 3, 2), dtype=np.float64)
    for k in range(3):
        sel = ax == k
        if not sel.any():
            continue
        o = [i for i in range(3) if i != k]
        uv[sel, :, 0] = T3[sel][:, :, o[0]] / 100.0
        uv[sel, :, 1] = T3[sel][:, :, o[1]] / 100.0
    uv[~good] = 0.0

    L = ["# Night with Grandpa -- Park hardware, authored by gen_park_props.py",
         "# UNITS: CENTIMETRES. AXIS: Z-up (importer maps OBJ (x,y,z)->UE (x,-y,z)).",
         "# Contract: ONE usemtl group; THREE vt per face, 1:1 with the face's own",
         "#           vertices, planar-projected at cm/100 (no vt => constant (0,0) UV0",
         "#           => degenerate MikkTSpace tangent bases => black shading shards);",
         "#           no vertex shared between faces; per-vertex anti-weld epsilon",
         "#           >= %.3f cm baked into the written positions." % EPS,
         "#           's 1' so the FBX reader builds the smoothing layer (see write_obj).",
         "# ZONES (comment only, preview renderer reads this; UE ignores comments):"]
    runs = []
    for k in range(n):
        if not runs or m.z[k] != runs[-1][0]:
            runs.append((m.z[k], k, 0))
        runs[-1] = (runs[-1][0], runs[-1][1], runs[-1][2] + 1)
    for (nm, st, ln2) in runs:
        L.append("# ZONE %s %d %d" % (nm, st, ln2))
    L.append("o " + name)
    for (x, y, z) in P:
        L.append("v %.4f %.4f %.4f" % (x, y, z))
    for k in range(n):
        for c in range(3):
            L.append("vt %.5f %.5f" % (uv[k, c, 0], uv[k, c, 1]))
    L.append("usemtl " + "M_" + name.replace("SM_Park", "Park"))
    # SMOOTHING -- why "s 1" and not "s off".  FFbxImporter::CheckSmoothingInfo
    # (FbxMainImport.cpp:3250) warns when layer 0 carries no eSmoothing element.
    # The FBX SDK's OBJ reader does build that element, but only for a NON-ZERO
    # group value (CreateFbxMeshFromObjMesh: bAnySmoothing |= value != 0 gates
    # FbxLayerElementSmoothing::Create), and "s off" parses to 0.  A non-zero group
    # cannot smooth anything here: every triangle owns 3 private vertices, and the
    # static-mesh build never reads the EdgeHardnesses attribute it feeds.
    L.append("s 1")
    for k in range(n):
        a, b, c = 3 * k + 1, 3 * k + 2, 3 * k + 3
        L.append("f %d/%d %d/%d %d/%d" % (a, a, b, b, c, c))
    with open(path, "w", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")
    zs = P[:, 2]
    return {"name": name, "verts": int(P.shape[0]), "tris": int(n),
            "zmin": float(zs.min()), "zmax": float(zs.max()),
            "xspan": float(P[:, 0].max() - P[:, 0].min()),
            "yspan": float(P[:, 1].max() - P[:, 1].min()),
            "uvs": int(3 * n)}


JOBS = [
    ("SM_ParkLampPost", park_lamp_post),
    ("SM_ParkGlobeLamp", park_globe_lamp),
    ("SM_ParkFencePost", park_fence_post),
    ("SM_ParkFenceRun", park_fence_run),
    ("SM_ParkBench", park_bench),
    ("SM_ParkBin", park_bin),
    ("SM_ParkBusStop", park_bus_stop),
    ("SM_ParkMonumentBase", park_monument_base),
    ("SM_ParkGate", park_gate),
    ("SM_ParkKiosk", park_kiosk),
]

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    tot = 0
    print("%-22s %7s %7s %7s %8s %8s %8s" % ("asset", "verts", "uvs", "tris",
                                             "zmin", "zmax", "spanX"))
    for nm, fn in JOBS:
        r = write_obj(fn(), nm)
        tot += r["tris"]
        print("%-22s %7d %7d %7d %8.2f %8.2f %8.1f"
              % (r["name"], r["verts"], r["uvs"], r["tris"], r["zmin"], r["zmax"],
                 r["xspan"]))
        assert abs(r["zmin"]) < 0.5, "%s is floating: zmin=%.3f" % (nm, r["zmin"])
        assert r["verts"] == 3 * r["tris"], "%s: no vertex sharing broken" % nm
        assert r["uvs"] == 3 * r["tris"], "%s: needs 3 vt per face" % nm
    print("TOTAL TRIS %d" % tot)
