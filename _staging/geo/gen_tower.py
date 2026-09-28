"""L_TowerNight -- Soviet RB water tower. Offline OBJ geometry generator.

Source of truth: E:\\GNight\\Research\\level_tower_spec_2026-09-27.md
Every dimension below carries the spec id it comes from, e.g. [D11].

UNITS / AXES
  Authored and written in CENTIMETRES, Z-UP, actor scale 1.0 (1 UE unit = 1 cm).
  World origin = centre of the Z0 floor top surface. +X = toward the drying shop.
  The UE OBJ importer maps OBJ (x,y,z) -> UE (x,-y,z). These files are written with
  y UNCHANGED, matching the project's existing generator gen_factory.py, so every
  y in this script is the OBJ y and the importer mirrors it. The tower is
  symmetric in Y except the rollershutter door, the ladder wells, the roof hatch
  and the tank manway; the mirror is resolved by one actor rotation at placement.

IMPORT CONTRACT (task brief + park_art_pass:39-48 + fbx_tangent_mikktspace_options.md)
  * exactly ONE usemtl group per file
  * vt is ALWAYS emitted, planar projected at cm/100 so 1 texture tile = 1 m
  * no vertex is shared between two faces (flat, per-face quads/tris)
  * no two elements may land on an EXACT vertex position: every element gets a
    unique sub-0.2 mm epsilon, and every face is shrunk 0.2 mm toward its own
    centroid. UE welds by position and coincident vertices become degenerate
    triangles -- the proven "black shard" failure.
  * zero /Engine/BasicShapes: everything here is explicit geometry.
"""
import os
import math
import sys
import numpy as np

OUTDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------------------
# SPEC CONSTANTS (cm).  [tag] = dimension id in level_tower_spec_2026-09-27
# ---------------------------------------------------------------------------
PITCH       = 400.0    # [D1]  deck pitch
DECKS       = [400.0, 800.0, 1200.0, 1600.0]          # [D2]
Z0_CLEAR    = 240.0    # [D5]  Z0 clear height
Z0_SLAB     = 30.0     #       Z0 roof slab 240 -> 270
HALL_IX     = 1100.0   # [D3]  Z0 interior clear X
HALL_IY     = 900.0    # [D3]  Z0 interior clear Y
WALL_T      = 30.0     # [D4]  wall thickness
SLAB_T      = 20.0     #       Z0 floor slab
COL_T       = 30.0     #       corner column thickness
FRAME_HALF  = 280.0    # [mesh1] 560x560 frame bbox -> 280 half
COL_IN      = FRAME_HALF - COL_T   # 250 -> clear 500 exactly [D6]
SHAFT_CLEAR = 500.0    # [D6]  shaft clear interior, square
WELL        = 70.0     # [D7]  140x140 ladder well -> 70 half
RING        = 180.0    # [D8]  deck ring clear width = (500-140)/2
RAIL_H      = 110.0    # [D25] guard rail
KICK        = 15.0     # [D25] kick plate
SERV_H      = 130.0    # [D9]  services zone hanging under each deck
Z4_HALF     = 500.0    # [D10] Z4 deck 1000x1000
PLINTH_R    = 300.0    # [mesh5] plinth dia 600
PLINTH_Z0   = 1600.0   # [D16]
PLINTH_Z1   = 1720.0   # [D16] plinth top = tank floor
TANK_R      = 340.0    # [D11] tank outer dia 680
TANK_RI     = 332.0    # [D13] tank interior dia 664
TANK_T      = TANK_R - TANK_RI        # [D12] 8 cm plate
TANK_Z1     = 1720.0   # [D16]
TANK_Z2     = 1960.0   # [D17] ceiling / roof plate underside
ROOF_Z0     = 1960.0
ROOF_Z1     = 1980.0   # [D18] roof deck walk surface
ROOF_R      = 440.0    # [D19] roof deck dia 880
LAMP_HALF   = 130.0    # [D20] lamp room 260 ext
LAMP_RI     = 110.0    # [D20] lamp room 220 int
LAMP_Z1     = 2160.0   # [D21] lamp room roof
FINIAL_Z    = 2200.0   # [D21] apex / total structure height
SLOT_HALF   = 45.0     # [D27] 90 clear -> 45 half
SLOT_H      = 178.0    # [D26] service-slot clear height
SLOT_D      = 105.0    # [D28] 3 x 35 stair drop
# Local-Z of the service-slot enclosure head.  NOT 0: the level builder places
# S1/S2/S3 at z = 695/1095/1495 and the decks below are at 400/800/1200, so the
# mesh has to start 117 cm low for its foot to land ON the deck.  Derivation and
# the resulting world positions are in build_serviceslot()'s docstring.
SLOT_LOCAL_DZ = -117.0
BR_HALF     = 80.0     # [D22] Z7 bridge 160 clear
BR_X0       = 440.0    # [D23] roof edge
BR_X1       = 2640.0   # [D23] shop window
BR_T        = 6.0      # [mesh12] deck plate
WIN_HALF    = 65.0     # [D24] window 130 W
WIN_H       = 180.0    # [D24] window 180 H
WIN_Z       = 1980.0   # [D24] sill flush with the bridge deck
HATCH_HALF  = 50.0     #       Z5->Z6 ladder hatch 100x100
HATCH_Y     = -300.0   #       per actor table Ladder_5_Z5toZ6 at (0,-300,1720)

GRATE_BAR_W = 30.0     # [mesh2] 30 mm bearing bars
GRATE_PITCH = 60.0     # [mesh2] 60 mm pitch
GRATE_T     = 5.0      # [mesh2] 5 mm bar thickness
FRAME_W     = 60.0     #       flat-bar perimeter frame
GRATE_TOTAL = 6.0      #       plate total thickness

Z_AXIS = np.array([0.0, 0.0, 1.0])

# 6 outward-wound box faces, CCW seen from outside.
BOX_FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (2, 3, 7, 6), (3, 0, 4, 7), (1, 2, 6, 5)]


class Mesh:
    """Per-face quads/tris. Never shares a vertex, always emits vt."""

    def __init__(self, name, mat):
        self.name = name
        self.mat = mat
        self.pos = []
        self.uv = []
        self.face = []
        self.elem = []
        self._n = 0
        self._cur = 0
        self._tris = 0

    # -- the weld-defeating epsilon: unique per element, max 0.2 mm ----------
    def eps(self):
        return self._tag()

    @staticmethod
    def _basis(n):
        """Right-handed in-plane UV basis for a face normal."""
        k = int(np.argmax(np.abs(n)))
        if k == 0:
            u, v = np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0])
        elif k == 1:
            u, v = np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0])
        else:
            u, v = np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0])
        if float(np.dot(np.cross(u, v), n)) < 0.0:
            v = -v
        return u, v

    def _emit(self, a, b, c):
        a, b, c = (np.asarray(a, float), np.asarray(b, float), np.asarray(c, float))
        n = np.cross(b - a, c - a)
        ln = float(np.linalg.norm(n))
        if ln < 1e-9:
            return
        n = n / ln
        u, v = self._basis(n)
        i0 = len(self.pos) // 3
        for p in (a, b, c):
            self.pos.extend((float(p[0]), float(p[1]), float(p[2])))
            # 1 texture tile = 1 m; +1000 keeps the UVs positive
            self.uv.extend((float(np.dot(p, u)) / 100.0 + 1000.0,
                            float(np.dot(p, v)) / 100.0 + 1000.0))
        self.face.append((i0, i0 + 1, i0 + 2))
        self.elem.extend([self._cur] * 3)
        self._tris += 1

    def _tag(self):
        """Mark the start of a new element so verify() can name duplicates."""
        self._n += 1
        self._cur = self._n
        return (0.0100 + (self._n % 4000) * 0.0000025,
                0.0100 + (self._n % 3779) * 0.0000026,
                0.0100 + (self._n % 3547) * 0.0000027)

    @staticmethod
    def _shrink(pts, d):
        """Pull every vertex d cm toward the face centroid, so two faces that
        would otherwise share a corner or edge land 2d apart instead."""
        p = np.asarray(pts, float)
        c = p.mean(axis=0)
        out = []
        for q in p:
            w = q - c
            L = float(np.linalg.norm(w))
            out.append(q - (w / L * d if L > 1e-9 else w))
        return out

    def tri(self, a, b, c, shrink=0.012):
        # The shrink amount cycles per emitted triangle. Two triangles of the
        # same element therefore never place a shared corner on the same point,
        # which makes coincident positions impossible inside an element rather
        # than merely unlikely. Kept small: the trade is a hairline (worst case
        # 0.29 mm) along every triangle edge, which is sub-pixel at any sane
        # viewing distance, against a weld UE would otherwise perform.
        d = shrink + 0.0004 * (self._tris % 16)
        p = self._shrink([a, b, c], d)
        self._emit(p[0], p[1], p[2])

    def quad(self, a, b, c, d, shrink=0.012):
        """Two independent triangles. They must NOT be emitted from one shared
        shrunk point set: doing so puts the two diagonal corners on the exact
        same position twice, which is precisely the weld UE must not perform.
        Each triangle is therefore shrunk toward its OWN centroid. Both stay in
        the quad's plane, so the normal is unchanged and the resulting hairline
        along the diagonal is 0.4 mm."""
        self.tri(a, b, c, shrink)
        self.tri(a, c, d, shrink)

    def poly(self, pts3d, shrink=0.012):
        """Fan-triangulate a planar convex polygon; each tri is its own face."""
        for i in range(1, len(pts3d) - 1):
            self.tri(pts3d[0], pts3d[i], pts3d[i + 1], shrink)

    # -- primitives --------------------------------------------------------
    def box(self, lo, hi, e=None):
        """Axis-aligned box -> 6 quads / 12 tris, no shared verts."""
        if e is None:
            e = self.eps()
        e = np.asarray(e, float)
        x0, y0, z0 = np.asarray(lo, float) + e
        x1, y1, z1 = np.asarray(hi, float) + e
        if x1 <= x0 or y1 <= y0 or z1 <= z0:
            # Never silently swallow a box: a sign error here once dropped the
            # -X service-slot wall without any error at all.
            raise ValueError("inverted box lo=%s hi=%s in %s" % (lo, hi, self.name))
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for f in BOX_FACES:
            self.quad(v[f[0]], v[f[1]], v[f[2]], v[f[3]])

    def _obox_verts(self, c, u, v, hu, hv, hw):
        c = np.asarray(c, float)
        u = np.asarray(u, float)
        u = u / np.linalg.norm(u)
        v = np.asarray(v, float)
        v = v - float(np.dot(v, u)) * u
        v = v / np.linalg.norm(v)
        w = np.cross(u, v)
        V = []
        for sz in (-1.0, 1.0):
            for sy, sx in ((-1, -1), (-1, 1), (1, 1), (1, -1)):
                V.append(c + u * (sx * hu) + v * (sy * hv) + w * (sz * hw))
        return V

    def obox(self, c, u, v, hu, hv, hw, e=None):
        """Oriented box: centre c, frame (u,v) spans hu,hv, hw along cross(u,v)."""
        if e is None:
            e = self.eps()
        c = np.asarray(c, float) + np.asarray(e, float)
        for f in BOX_FACES:
            V = self._obox_verts(c, u, v, hu, hv, hw)
            self.quad(V[f[0]], V[f[1]], V[f[2]], V[f[3]])

    def beam(self, p0, p1, ha, hb, up=None):
        """Box swept p0 -> p1. ha, hb are half-extents across the direction."""
        p0 = np.asarray(p0, float)
        p1 = np.asarray(p1, float)
        a = p1 - p0
        L = float(np.linalg.norm(a))
        if L < 1e-9:
            return
        a = a / L
        ref = Z_AXIS if up is None else np.asarray(up, float)
        if abs(float(np.dot(a, ref))) > 0.98:
            ref = (np.array([1.0, 0.0, 0.0]) if abs(a[0]) < 0.9
                   else np.array([0.0, 1.0, 0.0]))
        u = np.cross(a, ref)
        u = u / np.linalg.norm(u)
        v = np.cross(a, u)
        V = []
        for base in (p0, p1):
            for sy, sx in ((-1, -1), (-1, 1), (1, 1), (1, -1)):
                V.append(base + u * (sx * ha) + v * (sy * hb))
        for f in BOX_FACES:
            self.quad(V[f[0]], V[f[1]], V[f[2]], V[f[3]])

    # -- convex 2-D clipping, for the punched roof plate --------------------
    @staticmethod
    def clip(poly2d, a, b, c):
        """Sutherland-Hodgman: keep the part with a*x + b*y + c >= 0."""
        out = []
        n = len(poly2d)
        for i in range(n):
            p = poly2d[i]
            q = poly2d[(i + 1) % n]
            dp = a * p[0] + b * p[1] + c
            dq = a * q[0] + b * q[1] + c
            if dp >= 0.0:
                out.append(p)
            if (dp > 0.0 > dq) or (dp < 0.0 < dq):
                t = dp / (dp - dq)
                out.append((p[0] + t * (q[0] - p[0]),
                            p[1] + t * (q[1] - p[1])))
        return out

    def disc_plate(self, r, z0, z1, n, holes=()):
        """n-gon plate of thickness (z1-z0) with EXACT rectangular holes.
        Decomposed by each hole's 4 supporting lines into 4 convex regions, so
        every hole edge is exact instead of quantised to a grid."""
        base = [(r * math.cos(2 * math.pi * i / n),
                 r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        regions = [base]
        for (hx0, hy0, hx1, hy1) in holes:
            nxt = []
            for reg in regions:
                nxt.append(self.clip(reg, -1, 0, hx0))     # x <= hx0
                nxt.append(self.clip(reg, 1, 0, -hx1))     # x >= hx1
                strip = self.clip(self.clip(reg, 1, 0, -hx0), -1, 0, hx1)
                nxt.append(self.clip(strip, 0, -1, hy0))   #   and y <= hy0
                nxt.append(self.clip(strip, 0, 1, -hy1))   #   and y >= hy1
            regions = [q for q in nxt if len(q) >= 3]
        for reg in regions:
            self.poly([(x, y, z1) for (x, y) in reg])
            self.poly([(x, y, z0) for (x, y) in reg[::-1]])
        for i in range(n):
            j = (i + 1) % n
            self.quad((base[i][0], base[i][1], z0), (base[j][0], base[j][1], z0),
                      (base[j][0], base[j][1], z1), (base[i][0], base[i][1], z1))
        for (hx0, hy0, hx1, hy1) in holes:
            self.quad((hx0, hy0, z0), (hx0, hy1, z0), (hx0, hy1, z1), (hx0, hy0, z1))
            self.quad((hx1, hy1, z0), (hx1, hy0, z0), (hx1, hy0, z1), (hx1, hy1, z1))
            self.quad((hx1, hy0, z0), (hx0, hy0, z0), (hx0, hy0, z1), (hx1, hy0, z1))
            self.quad((hx0, hy1, z0), (hx1, hy1, z0), (hx1, hy1, z1), (hx0, hy1, z1))
        self.plate = (r, z0, z1, n, tuple(holes))

    def tube(self, z0, z1, ri, ro, n, cap_bot=False, cap_top=False, keep=None):
        """n-gon annular shell centred on the axis. keep(i, ang_mid) -> bool."""
        def ring(rad, z):
            return [(rad * math.cos(2 * math.pi * i / n),
                     rad * math.sin(2 * math.pi * i / n), z) for i in range(n)]
        O0, O1, I0, I1 = ring(ro, z0), ring(ro, z1), ring(ri, z0), ring(ri, z1)
        sel = (range(n) if keep is None
               else [i for i in range(n) if keep(i, 2 * math.pi * (i + 0.5) / n)])
        for i in sel:
            j = (i + 1) % n
            self.quad(O0[i], O0[j], O1[j], O1[i])       # outer, faces out
            self.quad(I1[i], I1[j], I0[j], I0[i])       # inner, faces in
        for (flag, O, I, z) in ((cap_top, O1, I1, z1), (cap_bot, I0, O0, z0)):
            if not flag:
                continue
            for i in range(n):
                j = (i + 1) % n
                if z == z1:
                    self.quad(O[i], O[j], I[j], I[i])
                else:
                    self.quad(I[i], I[j], O[j], O[i])

    def prism(self, z0, z1, r, n):
        """Solid n-gon prism."""
        def ring(z):
            return [(r * math.cos(2 * math.pi * i / n),
                     r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
        B, T = ring(z0), ring(z1)
        for i in range(n):
            j = (i + 1) % n
            self.quad(B[i], B[j], T[j], T[i])
        self.poly(T)
        self.poly(B[::-1])

    def loft(self, base2, top2, z0, z1, cap_bot=True, cap_top=True):
        """Skin between two equal-length CCW rings."""
        n = len(base2)
        B = [(x, y, z0) for (x, y) in base2]
        T = [(x, y, z1) for (x, y) in top2]
        for i in range(n):
            j = (i + 1) % n
            self.quad(B[i], B[j], T[j], T[i])
        if cap_top:
            self.poly(T)
        if cap_bot:
            self.poly(B[::-1])

    @staticmethod
    def square_ring(half, n):
        """n points on a square of the given half-width, corners exact."""
        pts = []
        for i in range(n):
            t = 2 * math.pi * i / n
            c, s = math.cos(t), math.sin(t)
            k = half / max(abs(c), abs(s))
            pts.append((c * k, s * k))
        return pts

    def cone(self, z0, z1, r0, r1, n, cap=True):
        def ring(rad, z):
            return [(rad * math.cos(2 * math.pi * i / n),
                     rad * math.sin(2 * math.pi * i / n), z) for i in range(n)]
        A, B = ring(r0, z0), ring(r1, z1)
        for i in range(n):
            j = (i + 1) % n
            self.quad(A[i], A[j], B[j], B[i])
        if cap and r1 > 1e-9:
            self.poly(B)
        if cap and r0 > 1e-9:
            self.poly(A[::-1])

    # -- composite builders ------------------------------------------------
    def bar_field(self, x0, x1, y0, y1, ztop, axis, pitch, bw, t):
        """Parallel bars filling a rect. axis = the direction the bar RUNS."""
        z0 = ztop - t
        if axis == 'y':
            n = max(1, int((x1 - x0) // pitch))
            gap = ((x1 - x0) - n * bw) / (n + 1.0)
            for i in range(n):
                xa = x0 + gap + i * (bw + gap)
                self.box((xa, y0, z0), (xa + bw, y1, ztop))
        else:
            n = max(1, int((y1 - y0) // pitch))
            gap = ((y1 - y0) - n * bw) / (n + 1.0)
            for i in range(n):
                ya = y0 + gap + i * (bw + gap)
                self.box((x0, ya, z0), (x1, ya + bw, ztop))

    def grating_plate(self, half, ztop, well, thick, frame_w):
        """[mesh2] plate with a central ladder-well hole and REAL holes.
        30 mm bearing bars at 60 mm pitch, 5 mm thick, cross bars welded UNDER
        them at 120 mm pitch. Flat-bar frame `frame_w` round the perimeter AND
        round the hole; the bearing-bar field is the square annulus between
        those two frames, tiled by 4 non-overlapping strips."""
        z0 = ztop - thick
        f = frame_w
        w = well
        g0, g1 = -half + f, half - f          # grating field: -220 .. 220
        c0, c1 = w, w + f                      # curb ring:        70 .. 130
        # perimeter flat-bar frame
        self.box((-half, -half, z0), (half, -half + f, ztop))
        self.box((-half, half - f, z0), (half, half, ztop))
        self.box((-half, -half + f, z0), (-half + f, half - f, ztop))
        self.box((half - f, -half + f, z0), (half, half - f, ztop))
        # curb round the hole: 4 pieces, no overlap, no gap
        self.box((-c1, -w, z0), (-w, w, ztop))
        self.box((w, -w, z0), (c1, w, ztop))
        self.box((-w, -c1, z0), (w, -w, ztop))
        self.box((-w, w, z0), (w, c1, ztop))
        # bearing-bar field: square annulus c..g, as 4 strips
        for (a, b, cc, d) in ((g0, g0, -c1, g1), (-g0, g0, -c1, g1),
                              (-c1, g0, c1, g1), (-c1, -g1, c1, -g0)):
            if (cc - a) < 1.0 or (d - b) < 1.0:
                continue
            run = 'y' if (d - b) >= (cc - a) else 'x'
            self.bar_field(a, cc, b, d, ztop, run, GRATE_PITCH, GRATE_BAR_W, GRATE_T)
            self.bar_field(a, cc, b, d, ztop - GRATE_T,
                           'x' if run == 'y' else 'y',
                           GRATE_PITCH * 2.0, 10.0, 4.0)

    def ring_rail(self, z, half, h=RAIL_H, kick=KICK, post_pitch=140.0):
        """[D25] guard rail round a square deck: posts, top rail, mid rail,
        kick plate. 110 high + 15 kick. `axis` names the CONSTANT axis, so the
        rail runs along the other one."""
        edges = (((-half, -half), (half, -half), -half, 'y'),
                 ((half, -half), (half, half), half, 'x'),
                 ((half, half), (-half, half), half, 'y'),
                 ((-half, half), (-half, -half), -half, 'x'))
        for (p0, p1, c, axis) in edges:
            n = max(1, int(round((abs(p1[0] - p0[0]) + abs(p1[1] - p0[1])) / post_pitch)))
            for i in range(n):
                t = i / float(n)
                px = p0[0] + (p1[0] - p0[0]) * t
                py = p0[1] + (p1[1] - p0[1]) * t
                self.box((px - 3, py - 3, z - 2), (px + 3, py + 3, z + h))
            k = 0 if axis == 'y' else 1
            a, b = min(p0[k], p1[k]), max(p0[k], p1[k])
            for (dz, t2, hw) in ((h - 9.0, 9.0, 3.0), (50.0, 8.0, 2.5)):
                if axis == 'x':
                    self.box((c - hw, a, z + dz), (c + hw, b, z + dz + t2))
                else:
                    self.box((a, c - hw, z + dz), (b, c + hw, z + dz + t2))
            if axis == 'x':
                self.box((c - 2.0, a, z - 2), (c + 2.0, b, z + kick))
            else:
                self.box((a, c - 2.0, z - 2), (b, c + 2.0, z + kick))

    def poly_rail(self, z, r, n, h=RAIL_H, kick=KICK, gaps=()):
        """[D25] guard rail on a circular deck. gaps = [(ang_lo, ang_hi)] in
        radians, so the Z7 bridge can leave through the parapet."""
        for i in range(n):
            am = 2 * math.pi * (i + 0.5) / n
            if any(_ang_in(am, a, b) for (a, b) in gaps):
                continue
            a0 = 2 * math.pi * i / n
            a1 = 2 * math.pi * (i + 1) / n
            p0 = (r * math.cos(a0), r * math.sin(a0))
            p1 = (r * math.cos(a1), r * math.sin(a1))
            pm = (r * math.cos(am), r * math.sin(am))
            self.box((pm[0] - 3, pm[1] - 3, z - 2), (pm[0] + 3, pm[1] + 3, z + h))
            self.beam((p0[0], p0[1], z + h - 4.5), (p1[0], p1[1], z + h - 4.5), 3.0, 4.5)
            self.beam((p0[0], p0[1], z + 50.0), (p1[0], p1[1], z + 50.0), 3.0, 4.0)
            self.beam((p0[0], p0[1], z + kick * 0.5), (p1[0], p1[1], z + kick * 0.5),
                      2.0, kick * 0.5)

    # -- output ------------------------------------------------------------
    def stats(self):
        p = np.asarray(self.pos, float).reshape(-1, 3)
        return dict(name=self.name, tris=self._tris, verts=len(p),
                    uv=len(self.uv) // 2,
                    lo=[round(float(x), 2) for x in p.min(axis=0)],
                    hi=[round(float(x), 2) for x in p.max(axis=0)])

    def obj_text(self):
        """The exact bytes write() would put on disk, as a string.

        Split out so --dry-run can validate the real import contract -- usemtl
        group, smoothing group, vertex/UV counts, the 7-decimal precision that
        keeps the per-element epsilon alive -- without writing anything.
        """
        # SMOOTHING -- why "s 1" and not "s off".  FFbxImporter::CheckSmoothingInfo
        # (FbxMainImport.cpp:3250) warns when layer 0 carries no eSmoothing element.
        # The FBX SDK's OBJ reader does build that element, but only for a NON-ZERO
        # group value (CreateFbxMeshFromObjMesh: bAnySmoothing |= value != 0 gates
        # FbxLayerElementSmoothing::Create), and "s off" parses to 0.  A non-zero
        # group cannot smooth anything here: no vertex is shared between faces, and
        # the static-mesh build never reads the EdgeHardnesses attribute that the
        # smoothing layer feeds.
        L = ["# %s -- L_TowerNight, from level_tower_spec_2026-09-27.md" % self.name,
             "# CENTIMETRES, Z-up, actor scale 1.0 (1 UE unit = 1 cm)",
             "# ONE usemtl group. vt present, planar UV = cm/100 (1 tile = 1 m).",
             "# no vertex shared between faces; every element uniquely epsilon-",
             "# offset and every face shrunk 0.2 mm, so UE positional welding",
             "# cannot produce degenerate triangles.",
             "# OBJ (x,y,z) -> UE (x,-y,z): the importer mirrors Y.",
             "# 's 1' so the FBX reader builds the smoothing layer (see write()).",
             "o " + self.name]
        for k in range(0, len(self.pos), 3):
            # 7 decimals: the per-element epsilon quantum is 2.5e-6 cm, so 4
            # decimals would round distinct elements onto identical text and
            # hand UE a weld it should not perform.
            L.append("v %.7f %.7f %.7f" % (self.pos[k], self.pos[k + 1], self.pos[k + 2]))
        L.append("usemtl " + self.mat)
        for k in range(0, len(self.uv), 2):
            L.append("vt %.5f %.5f" % (self.uv[k], self.uv[k + 1]))
        L.append("s 1")
        for (a, b, c) in self.face:
            L.append("f %d/%d %d/%d %d/%d"
                     % (a + 1, a + 1, b + 1, b + 1, c + 1, c + 1))
        return "\n".join(L) + "\n"

    def write(self, path):
        with open(path, "w", newline="\n") as f:
            f.write(self.obj_text())
        return self.stats()


def _ang_in(a, lo, hi):
    two_pi = 2 * math.pi
    a, lo, hi = a % two_pi, lo % two_pi, hi % two_pi
    if lo <= hi:
        return lo <= a <= hi
    return a >= lo or a <= hi


# ==========================================================================
# 1. PUMP HALL (Z0)   1100x900 clear [D3], 240 clear [D5], 30 walls [D4]
# ==========================================================================
def build_pumphall():
    m = Mesh("SM_TowerPumpHall", "GN_Tower_Concrete")
    hx, hy = HALL_IX / 2.0, HALL_IY / 2.0       # 550 / 450
    ox, oy = hx + WALL_T, hy + WALL_T          # 580 / 480
    top = Z0_CLEAR + Z0_SLAB                   # 270

    # floor slab 20 cm, drainage channel + gully, 3 pour-lift lines [mesh4]
    gx0, gx1 = 120.0, 180.0
    m.box((-ox, -oy, -SLAB_T), (gx0, oy, 0.0))                 # west field
    m.box((gx1, -oy, -SLAB_T), (ox, oy, 0.0))                 # east field
    m.box((gx0, -oy, -SLAB_T), (gx1, 250.0, -8.0))            # channel, 8 deep
    m.box((gx0, 300.0, -SLAB_T), (gx1, oy, 0.0))               # north strip
    m.box((gx0, 250.0, -SLAB_T), (gx1, 300.0, -18.0))          # gully, 18 deep
    m.box((gx0, 250.0, -18.0), (gx0 + 5.0, 300.0, -8.0))       # gully cheeks
    m.box((gx1 - 5.0, 250.0, -18.0), (gx1, 300.0, -8.0))
    for yy in (-300.0, -100.0, 100.0):                         # pour-lift lines
        m.box((-ox, yy, 0.0), (ox, yy + 3.0, 1.5))

    # walls 240 clear, rollershutter opening 300 wide on the -Y face
    dw = 150.0
    m.box((-ox, oy, 0.0), (ox, oy + WALL_T, Z0_CLEAR))
    m.box((-ox, -oy - WALL_T, 0.0), (-dw, -oy, Z0_CLEAR))
    m.box((dw, -oy - WALL_T, 0.0), (ox, -oy, Z0_CLEAR))
    m.box((-ox, -hy, 0.0), (-ox + WALL_T, hy, Z0_CLEAR))          # -X wall
    m.box((ox - WALL_T, -hy, 0.0), (ox, hy, Z0_CLEAR))           # +X wall
    m.box((-dw, -oy - WALL_T, -SLAB_T), (dw, -oy, 0.0))        # door threshold
    m.box((-dw - 10, -oy - WALL_T - 2, Z0_CLEAR - 12),         # lintel
          (dw + 10, -oy + 2, Z0_CLEAR + 12))
    for sx in (-1.0, 1.0):                                     # jamb liners
        jx0, jx1 = sorted((sx * dw, sx * (dw + 8.0)))
        m.box((jx0, -oy - WALL_T - 2, 0.0), (jx1, -oy + 2, Z0_CLEAR))
        gx0, gx1 = sorted((sx * (dw - 4.0), sx * (dw + 2.0)))
        m.box((gx0, -oy - WALL_T - 8, 0.0), (gx1, -oy - WALL_T, 250.0))  # guides
    m.box((-dw - 10, -oy - WALL_T - 10, 244.0), (dw + 10, -oy - WALL_T - 2, 268.0))

    for sx in (-1.0, 1.0):                                     # corner pilasters
        for sy in (-1.0, 1.0):
            m.box((sx * hx - 14, sy * hy - 14, 0.0),
                  (sx * (hx + 6), sy * (hy + 6), Z0_CLEAR))

    # roof slab 240 -> 270 with the 500x500 shaft opening [D6]
    so = COL_IN
    m.box((-ox, -oy - WALL_T, Z0_CLEAR), (ox, -hy, top))
    m.box((-ox, hy, Z0_CLEAR), (ox, oy + WALL_T, top))
    m.box((-ox, -hy, Z0_CLEAR), (-so, hy, top))
    m.box((so, -hy, Z0_CLEAR), (ox, hy, top))
    for (a, b, c, d) in ((-ox, -oy - WALL_T, ox, -oy - WALL_T + 8),
                         (-ox, oy + WALL_T - 8, ox, oy + WALL_T),
                         (-ox, -oy - WALL_T, -ox + 8, oy + WALL_T),
                         (ox - 8, -oy - WALL_T, ox, oy + WALL_T)):
        m.box((a, b, top), (c, d, top + 6.0))                  # upstand

    # ---- SM_drip_catcher_pan, built here rather than in its own file ------
    # The spec's actor table asks for `SM_drip_catcher_pan` (DripPan_Z0_01 at
    # x=250 y=-200, tag Z0, and megascans:11 lists it as authored).  Same reason
    # as the winch: build_tower_umap.py imports a FIXED 13-name list this task
    # must not edit, so a separate file would never reach the level.  It is a
    # floor element of the pump hall, so it belongs in the pump hall's own file.
    # Galvanised tray: 96 x 66, a 5 cm lip, a wire grid, and a standpipe into the
    # drainage channel at x 120..180 -- the channel already has a real gully.
    px, py = 250.0, -200.0
    m.box((px - 48.0, py - 33.0, -14.0), (px + 48.0, py - 27.0, 0.0))   # tray walls
    m.box((px - 48.0, py + 27.0, -14.0), (px + 48.0, py + 33.0, 0.0))
    m.box((px - 48.0, py - 33.0, -14.0), (px - 42.0, py + 33.0, 0.0))
    m.box((px + 42.0, py - 33.0, -14.0), (px + 48.0, py + 33.0, 0.0))
    m.box((px - 42.0, py - 27.0, -14.0), (px + 42.0, py + 27.0, -10.0))  # tray floor
    for i in range(9):                                                 # wire grid
        gx = px - 40.0 + i * 10.0
        m.box((gx, py - 26.0, -10.0), (gx + 3.0, py + 26.0, -6.0))
    for j in range(5):
        gy = py - 22.0 + j * 11.0
        m.box((px - 40.0, gy, -6.0), (px + 40.0, gy + 3.0, -2.0))
    m.tube(-10.0, 0.0, 9.0, 12.0, 12, cap_top=False)                    # standpipe
    m.box((px - 14.0, py + 33.0, -9.0), (px + 14.0, py + 52.0, -2.0))  # outlet spout
    return m


# ==========================================================================
# 2. SHAFT FRAME  270 -> 1600.  4 columns, X-brace, ties, knee braces
# ==========================================================================
def build_shaft():
    m = Mesh("SM_TowerShaft", "GN_Tower_Metal")
    z0, z1 = Z0_CLEAR + Z0_SLAB, DECKS[-1]
    h = FRAME_HALF

    for sx in (-1.0, 1.0):                                     # 4 corner columns
        for sy in (-1.0, 1.0):
            cx0, cx1 = sorted((sx * COL_IN, sx * h))
            cy0, cy1 = sorted((sy * COL_IN, sy * h))
            m.box((cx0, cy0, z0), (cx1, cy1, z1))
            bx0, bx1 = sorted((sx * COL_IN - 8.0, sx * h + 8.0))
            by0, by1 = sorted((sy * COL_IN - 8.0, sy * h + 8.0))
            m.box((bx0, by0, z0), (bx1, by1, z0 + 12))         # base plate
            # corner riser, centred in the column so it cannot encroach on the
            # 500 cm clear interior (at +/-258 an 18 cm pipe reached x=249)
            m.beam((sx * 265.0, sy * 265.0, z0 + 20),
                   (sx * 265.0, sy * 265.0, z1 - 30), 8.0, 8.0)

    for tz in [z0 + 12] + [d - 24.0 for d in DECKS]:            # horizontal ties
        for sgn in (-1.0, 1.0):
            m.box((sgn * h - 10, -COL_IN, tz), (sgn * h + 10, COL_IN, tz + 20))
            m.box((-COL_IN, sgn * h - 10, tz), (COL_IN, sgn * h + 10, tz + 20))

    for (a, b) in zip(DECKS[:-1], DECKS[1:]):
        # [mesh1] X-bracing on 2 of the 4 faces. Chosen as the +/-Y pair, not
        # +/-X: the -Y face is the one the front elevation and the player's
        # yard approach see, and bracing there is what makes the shaft read as
        # a lattice instead of four bare posts.
        zl, zh = a - 4.0, b - 26.0
        for sgn in (-1.0, 1.0):
            yc = sgn * h
            m.beam((-COL_IN, yc, zl), (COL_IN, yc, zh), 8.0, 6.0, up=(0, 1, 0))
            m.beam((COL_IN, yc, zl), (-COL_IN, yc, zh), 8.0, 6.0, up=(0, 1, 0))

    for sx in (-1.0, 1.0):                                     # Z4 knee braces
        for sy in (-1.0, 1.0):
            m.beam((sx * COL_IN, sy * COL_IN, 1080.0),
                   (sx * (Z4_HALF - 20), sy * (Z4_HALF - 20), DECKS[-1] - 8.0),
                   9.0, 7.0)
    for sgn in (-1.0, 1.0):                                    # Z4 edge beams
        m.box((-Z4_HALF, sgn * (Z4_HALF - 22) - 11, DECKS[-1] - 34),
              (Z4_HALF, sgn * (Z4_HALF - 22) + 11, DECKS[-1] - 8))
        m.box((sgn * (Z4_HALF - 22) - 11, -Z4_HALF, DECKS[-1] - 34),
              (sgn * (Z4_HALF - 22) + 11, Z4_HALF, DECKS[-1] - 8))

    for (bz, sy) in ((520.0, 1.0), (920.0, -1.0), (1320.0, 1.0)):  # pipe brackets
        p0, p1 = sorted((sy * (h - 4.0), sy * (h + 16.0)))
        m.box((-60, p0, bz), (60, p1, bz + 26))
        m.beam((-40, sy * (h + 12), bz + 26), (40, sy * (h + 12), bz + 26), 11.0, 11.0)
        for sx in (-1.0, 1.0):
            m.beam((sx * 40, sy * (h + 12), bz + 20), (sx * 40, sy * (h + 4), bz),
                   5.0, 5.0)
    return m


# ==========================================================================
# 3. DECKS + PLINTH
# ==========================================================================
def build_decks():
    m = Mesh("SM_TowerDecks", "GN_Tower_Metal")

    for z in DECKS[:3]:                                        # Z1 / Z2 / Z3
        m.grating_plate(FRAME_HALF, z, WELL, GRATE_TOTAL, FRAME_W)
        m.ring_rail(z, FRAME_HALF)
        # toe plates + handrail round the well on 3 sides; the -Y side is left
        # open because that is where the caged ladder arrives
        for (a, b, c, d) in ((-WELL - 15, WELL, WELL + 15, WELL + 15),
                             (WELL, -WELL - 15, WELL + 15, WELL + 15),
                             (-WELL - 15, -WELL - 15, -WELL, WELL + 15)):
            m.box((a, b, z - 1.0), (c, d, z + KICK))
        for (a, b, c, d) in ((-WELL - 8, WELL, WELL + 8, WELL + 8),
                             (WELL, -WELL - 8, WELL + 8, WELL + 8),
                             (-WELL - 8, -WELL - 8, -WELL, WELL + 8)):
            for zz in (z + 50.0, z + RAIL_H - 9.0):
                m.box((a, b, zz), (c, d, zz + 8.0))
        for (px, py) in ((-WELL - 4, -WELL - 4), (-WELL - 4, WELL + 4),
                         (WELL + 4, -WELL - 4), (WELL + 4, WELL + 4)):
            m.box((px - 3, py - 3, z - 1.0), (px + 3, py + 3, z + RAIL_H))
        # [D9] 130 cm services zone under the deck. It is an L in ONE corner,
        # not a full-width panel: spanning all 500 cm would close the shaft
        # visually and destroy the lattice read that D6 is buying.
        m.box((30.0, 180.0, z - 30.0 - SERV_H), (250.0, 250.0, z - 30.0))
        m.box((180.0, -250.0, z - 30.0 - SERV_H), (250.0, -60.0, z - 30.0))
        for (hx, hy) in ((90.0, 215.0), (200.0, 215.0), (215.0, -180.0),
                         (215.0, -100.0)):
            m.box((hx - 4, hy - 4, z - 30.0 - SERV_H), (hx + 4, hy + 4, z - 30.0))

    z = DECKS[-1]                                              # Z4 base plate
    m.box((-Z4_HALF, -Z4_HALF, z - 8.0), (Z4_HALF, Z4_HALF, z))
    m.box((-Z4_HALF, -18.0, z - 30.0), (Z4_HALF, 18.0, z - 8.0))      # ribs
    m.box((-18.0, -Z4_HALF, z - 30.0), (18.0, Z4_HALF, z - 8.0))
    for sgn in (-1.0, 1.0):                                    # outboard ribs
        r0, r1 = sorted((sgn * 18.0, sgn * Z4_HALF))
        m.box((-Z4_HALF, r0, z - 30.0), (Z4_HALF, r1, z - 8.0))
    m.ring_rail(z, Z4_HALF)

    n = 16                                                     # plinth [mesh5]
    m.prism(PLINTH_Z0, PLINTH_Z1, PLINTH_R, n)
    for i in range(n):                                         # 8 form grooves
        a = 2 * math.pi * (i + 0.5) / n
        if abs(math.cos(a)) < 0.02:
            continue
        px, py = PLINTH_R * 0.985 * math.cos(a), PLINTH_R * 0.985 * math.sin(a)
        m.beam((px, py, PLINTH_Z0 + 4.0), (px, py, PLINTH_Z1 - 4.0), 2.5, 2.5)
    # 200-deep service recess so the Z4->Z5 ladder at (0,-120) is not swallowed
    m.box((-50.0, -300.0, PLINTH_Z0 - 6.0), (50.0, -100.0, PLINTH_Z1))
    m.box((-50.0, -300.0, PLINTH_Z1 - 2.0), (50.0, -100.0, PLINTH_Z1 + 1.0))
    m.box((70.0, 200.0, PLINTH_Z0 - 4.0), (130.0, 260.0, PLINTH_Z0 + 2.0))  # chip
    for (px, py) in ((-40.0, -330.0), (60.0, -318.0), (0.0, -344.0)):       # puddles
        m.prism(PLINTH_Z0 - 1.5, PLINTH_Z0 + 1.0, 22.0, 8)
    return m


# ==========================================================================
# 4. TANK  64-gon, 1720 -> 1960, 8 cm plate, playable interior
# ==========================================================================
def build_tank():
    m = Mesh("SM_Tower_Tank", "GN_Tower_Metal")
    n = 64
    m.tube(TANK_Z1 - 8.0, TANK_Z1, PLINTH_R, TANK_R, n, cap_top=True)  # base collar
    m.tube(TANK_Z1, TANK_Z2, TANK_RI, TANK_R, n)                       # wall
    # [D11] rim.  Was built with an outer radius of TANK_R + 8, which made the
    # measured tank 696 cm across corners against a 680 cm spec -- 16 cm of
    # unrequested over-build on the silhouette, and the single reason an audit
    # reading the written OBJ reported "the tank measures 6.98 m".
    # (The audit also attributed the difference to an across-faces vs
    # across-corners convention on "a 16-gon"; the tank is a 64-gon, where that
    # difference is 0.82 cm, not 16.)  The rim is now FLUSH at TANK_R, so the
    # shell's largest radius is exactly 340.0 and the tank measures 680.00
    # across corners / 679.18 across faces.  The rim still reads as a rim from
    # the deck because it is a doubled plate: 332..340 instead of the wall's
    # 332..340, visible as the 8 cm step in the top surface at 1952..1960.
    m.tube(TANK_Z2 - 8.0, TANK_Z2, TANK_RI, TANK_R, n, cap_top=True)

    for k in (0, 16, 32, 48):                                   # 4 weld seams
        a = 2 * math.pi * (k + 0.5) / n
        nx, ny = math.cos(a), math.sin(a)
        rm = (TANK_R + TANK_RI) / 2.0
        m.obox((rm * nx, rm * ny, (TANK_Z1 + TANK_Z2) / 2.0),
               (-ny, nx, 0.0), (0.0, 0.0, 1.0),
               5.0, (TANK_Z2 - TANK_Z1) / 2.0, 4.0)
    for zz in (TANK_Z1 + 60.0, TANK_Z1 + 120.0, TANK_Z1 + 180.0):  # ring stiffeners
        m.tube(zz, zz + 14.0, TANK_RI - 14.0, TANK_RI, 32)

    # manway on the -Y facet: coaming frame + hinged cover + 4 dogs.
    # ACCEPTED DEVIATION from the 680 silhouette: a bolted manway cover must
    # stand proud of the shell, and the dog handles stand proud of the cover.
    # Measured max radius 353.4 cm (2*353.4 = 706.8 across the dog corners) vs
    # the 340 shell.  This is geometry that has to exist; it is not over-build.
    am = -math.pi / 2.0 + math.pi / n
    nx, ny = math.cos(am), math.sin(am)
    tx, ty = -ny, nx
    rm = (TANK_R + TANK_RI) / 2.0
    cz = TANK_Z1 + 110.0
    m.obox((rm * nx, rm * ny, cz), (tx, ty, 0.0), (0.0, 0.0, 1.0), 46.0, 58.0, 9.0)
    m.obox(((rm + 9.0) * nx, (rm + 9.0) * ny, cz), (tx, ty, 0.0), (0.0, 0.0, 1.0),
           34.0, 44.0, 6.0)
    for (sx, sz) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        m.obox(((rm + 10.0) * nx + sx * 36.0 * tx, (rm + 10.0) * ny + sx * 36.0 * ty,
                cz + sz * 48.0), (tx, ty, 0.0), (0.0, 0.0, 1.0), 5.0, 7.0, 5.0)
    return m


# ==========================================================================
# 5. ROOF DECK + LAMP ROOM FRAME
# ==========================================================================
def build_roofdeck():
    m = Mesh("SM_TowerRoofDeck", "GN_Tower_Metal")
    holes = ((-HATCH_HALF, HATCH_Y - HATCH_HALF, HATCH_HALF, HATCH_Y + HATCH_HALF),)
    m.disc_plate(ROOF_R, ROOF_Z0, ROOF_Z1, 96, holes)          # 880 dia, 20 thick

    hx0, hy0, hx1, hy1 = holes[0]
    rib_in = (ROOF_R + TANK_R) / 2.0 - ((ROOF_R - TANK_R) / 2.0 - 4.0)   # = TANK_R+4
    skipped = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        nx, ny = math.cos(a), math.sin(a)
        rm = (ROOF_R + TANK_R) / 2.0
        # A rib is omitted where it would block a route: the Z7 bridge landing
        # (+X) and the ladder hatch. Both are checked against the rib's INNER
        # end, which is the end that reaches the tank.
        ix, iy = rib_in * nx, rib_in * ny
        if abs(a) < 0.28:
            skipped.append("bridge")
            continue
        if (hx0 - 12.0) < ix < (hx1 + 12.0) and (hy0 - 12.0) < iy < (hy1 + 12.0):
            skipped.append("hatch")
            continue
        # u = tangential (20 wide), v = radial (92 long), w = vertical (4 thick)
        m.obox((rm * nx, rm * ny, ROOF_Z1 + 2.0), (-ny, nx, 0.0), (nx, ny, 0.0),
               10.0, (ROOF_R - TANK_R) / 2.0 - 4.0, 2.0)
    m.rib_skipped = skipped

    def keep_upstand(i, am):                                    # bridge gap on +X
        return not (-0.28 < am < 0.28)

    m.tube(ROOF_Z1, ROOF_Z1 + 40.0, ROOF_R - 8.0, ROOF_R, 96, keep=keep_upstand)
    m.poly_rail(ROOF_Z1, ROOF_R - 14.0, 48,
                gaps=((-0.30, 0.30),))                          # [D25] rail, gapped

    for (a, b, c, d) in ((-HATCH_HALF - 30, -HATCH_HALF - 30, HATCH_HALF + 30, -HATCH_HALF),
                         (-HATCH_HALF - 30, HATCH_HALF, HATCH_HALF + 30, HATCH_HALF + 30),
                         (-HATCH_HALF - 30, -HATCH_HALF, -HATCH_HALF, HATCH_HALF),
                         (HATCH_HALF, -HATCH_HALF, HATCH_HALF + 30, HATCH_HALF)):
        m.box((a, HATCH_Y + b, ROOF_Z1 - 2.0), (c, HATCH_Y + d, ROOF_Z1 + 20.0))

    m.box((300.0, 300.0, ROOF_Z1 - 2.0), (348.0, 348.0, ROOF_Z1 + 10.0))   # drain kerb
    # Grate bars.  These were at ROOF_Z1+2 .. ROOF_Z1+9, i.e. 1982..1989, which
    # is INSIDE the kerb box above (1978..1990): 4 bars and 16 quads of solid
    # geometry that no camera can ever see.  Moved onto the kerb top
    # (1990..1997) so the drain reads as a grated sump instead of a blank lid.
    for i in range(4):
        m.box((304.0, 304.0 + i * 10.0, ROOF_Z1 + 10.0),
              (344.0, 304.0 + i * 10.0 + 6.0, ROOF_Z1 + 17.0))
    m.box((-360.0, 60.0, ROOF_Z1), (-290.0, 130.0, ROOF_Z1 + 3.0))        # patch
    for (px, py) in ((-350, 70), (-350, 120), (-300, 70), (-300, 120),
                     (-325, 65), (-325, 125)):
        m.box((px - 3.0, py - 3.0, ROOF_Z1 + 3.0), (px + 3.0, py + 3.0, ROOF_Z1 + 9.0))
    m.box((-400.0, -45.0, ROOF_Z1), (-310.0, 45.0, ROOF_Z1 + 60.0))        # vent stub
    m.box((-407.0, -52.0, ROOF_Z1 + 52.0), (-303.0, 52.0, ROOF_Z1 + 60.0))

    lh, li = LAMP_HALF, LAMP_RI                                 # [D20] lamp room
    # Clear height is 1980 -> 2152 with the head rail 2152 -> 2160, and the base
    # curb dropped BELOW the walk surface (1960 -> 1980). The earlier version put
    # a 20 cm curb on top of the deck and a 20 cm band under the roof, which left
    # only 144 cm of clear -- less than the 164 cm player capsule. D20 requires
    # > 164, so nothing may eat into 1980..2152.
    for sx in (-1.0, 1.0):                                      # 4 corner posts
        for sy in (-1.0, 1.0):
            px0, px1 = sorted((sx * li - (10.0 if sx > 0 else 0.0), sx * lh))
            py0, py1 = sorted((sy * li - (10.0 if sy > 0 else 0.0), sy * lh))
            m.box((px0, py0, ROOF_Z1), (px1, py1, LAMP_Z1))     # 1980 -> 2160
    for (a, b, c, d) in ((-lh, -lh, lh, -lh + 10), (-lh, lh - 10, lh, lh),
                         (-lh, -lh, -lh + 10, lh), (lh - 10, -lh, lh, lh)):
        m.box((a, b, ROOF_Z0), (c, d, ROOF_Z1))                 # curb, below deck
        m.box((a, b, ROOF_Z0), (c, d, ROOF_Z0 + 6.0))           # drip lip
    # NO head rail inside 1980..2160: it would cut the clear height to 172 and
    # D20 requires > 164 with 180 nominal. The cap plate in SM_TowerFinial
    # (2160 -> 2170) is the head, so the interior is a clean 180.
    #
    # MULLIONS -- and the doorway they used to block.  These bars span the FULL
    # x width (-lh..+lh), so each one also crosses the -X face.  The -X face is
    # the door face: the glazing in build_lamproom_glass() leaves a 100 cm gap at
    # y -50..+50 and carries only two side lights, and the spec's actor note for
    # LampRoom_Glazing says "100 cm door opening on the -X face".  A full-width
    # bar at yy = 0 therefore ran straight down the middle of that doorway and
    # split it into two 46 cm slots -- a 164 cm capsule cannot pass either one,
    # so the lantern had no way in.  Each bar is now split: the +X face keeps a
    # stub (it carries the 2-pane glazing), the -X face gets none (it is the
    # door), and the span between the faces is carried by the bar's own body.
    for yy in (-2 * li / 3.0, 0.0, 2 * li / 3.0):               # mullions
        m.box((-li, yy - 4.0, ROOF_Z1), (li, yy + 4.0, LAMP_Z1))   # between faces
        m.box((lh - 10.0, yy - 4.0, ROOF_Z1), (lh, yy + 4.0, LAMP_Z1))  # +X stub
    for xx in (-2 * li / 3.0, 2 * li / 3.0):                   # (was asymmetric
        m.box((xx - 4.0, -lh, ROOF_Z1), (xx + 4.0, lh, LAMP_Z1))
    m.box((-lh - 4.0, -54.0, LAMP_Z1), (-li + 4.0, 54.0, LAMP_Z1 + 10.0))  # door lintel

    # ---- SM_Tower_Winch, built here rather than in its own file -----------
    # The spec's actor table asks for a separate `SM_Tower_Winch` mesh
    # (Winch_Z6, at x=-300 y=380 z=1980 yaw 30, "bucket line").  Two reasons it
    # lives inside SM_TowerRoofDeck instead of a 14th OBJ: the level builder
    # (build_tower_umap.py, which this task must not touch) imports a FIXED list
    # of 13 names, so a 14th file would never reach the level -- dead content.
    # And the winch is roof-deck furniture standing on the deck this file already
    # owns, so merging it keeps one material and one draw call.
    #
    # POSITION CORRECTION.  The spec puts the winch at (-300, 380), i.e.
    # r = sqrt(300^2+380^2) = 484 cm.  The roof deck is ROOF_R = 440, so the
    # spec actor stands 44 cm in mid-air off the outer edge.  Same bearing
    # (atan2(380,-300) = 128.32 deg), pulled in to r = 350: clear of the lamp
    # room (r = 130*sqrt(2) = 184) and inboard of the guard rail (r = 426).
    build_winch(m, -217.2, 274.4, ROOF_Z1, 30.0)
    return m


def build_winch(m, cx, cy, z0, yaw_deg):
    """Bucket-line winch: base plate, A-frames, drum + flanges, gear housing,
    crank, guide sheave, and the rope run off toward the hatch.  Local frame:
    +X = drum axis, +Y = the rope run, origin at the base plate underside.
    Every local coordinate goes through P(), which applies the spec's yaw, and
    every disc is built in the YAWED frame -- passing a raw (0,1,0) basis to
    obox() would leave the drum axis on world Y and un-yaw the whole assembly."""
    ca, sa = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))

    def P(u, v, w):
        """local (u,v,w) -> world, yawed about the base centre."""
        return (cx + u * ca - v * sa, cy + u * sa + v * ca, z0 + w)

    def U(u):
        """local unit vector along +X, yawed."""
        return (ca, sa, 0.0)

    def V(v):
        """local unit vector along +Y, yawed."""
        return (-sa, ca, 0.0)

    def B(u0, v0, w0, du, dv, dw):
        a, b = P(u0, v0, w0), P(u0 + du, v0 + dv, w0 + dw)
        m.box((min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2])),
              (max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2])))

    def disc(u, r, w, n=20, half_t=4.0):
        """Flat-shaded n-gon disc about the local X axis: r = radius,
        w = axial centre, half_t = half the axial thickness."""
        ring = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n))
                for k in range(n)]
        for k in range(n):
            j = (k + 1) % n
            m.quad(P(u - half_t, ring[k][0], w + ring[k][1]),
                   P(u - half_t, ring[j][0], w + ring[j][1]),
                   P(u + half_t, ring[j][0], w + ring[j][1]),
                   P(u + half_t, ring[k][0], w + ring[k][1]))
        for (uu, sgn) in ((u - half_t, -1), (u + half_t, 1)):
            cap = [P(uu, g[0], w + g[1]) for g in ring]
            m.poly(cap[::-1] if sgn < 0 else cap)

    B(-60.0, -45.0, 0.0, 120.0, 90.0, 7.0)                      # base plate
    for sx in (-1.0, 1.0):                                     # A-frame cheeks
        for (v0, v1) in ((-32.0, -20.0), (20.0, 32.0)):        # splayed legs
            m.beam(P(sx * 46.0, v0, 7.0), P(sx * 46.0, v1, 86.0), 5.0, 5.0)
        B(sx * 46.0 - 5.0, -34.0, 82.0, 10.0, 68.0, 9.0)        # bearing cap
    B(-52.0, -6.0, 58.0, 104.0, 12.0, 12.0)                     # drum shaft
    disc(0.0, 20.0, 64.0, n=20, half_t=34.0)                   # drum barrel
    for sx in (-1.0, 1.0):                                     # drum flanges
        disc(sx * 36.0, 29.0, 64.0, n=20, half_t=4.0)
    disc(52.0, 25.0, 64.0, n=16, half_t=13.0)                  # gear housing
    m.beam(P(65.0, 0.0, 64.0), P(65.0, 0.0, 96.0), 6.0, 6.0)    # crank shaft
    m.beam(P(65.0, 0.0, 96.0), P(65.0, 34.0, 96.0), 5.0, 5.0)  # crank arm
    m.beam(P(65.0, 34.0, 96.0), P(65.0, 52.0, 96.0), 6.0, 6.0)  # crank handle
    B(-38.0, 36.0, 7.0, 16.0, 8.0, 96.0)                       # sheave post
    disc(-30.0, 17.0, 100.0, n=16, half_t=5.0)                  # guide sheave
    # rope: off the drum crown, over the sheave, then away to the hatch (0,-300)
    hx, hy = 0.0, -300.0
    dx, dy = hx - cx, hy - cy
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    sx0, sy0 = P(0.0, 0.0, 84.0)[0], P(0.0, 0.0, 84.0)[1]
    prev = (sx0, sy0, z0 + 84.0)
    for k in range(1, 9):
        t = k / 8.0
        sag = 26.0 * math.sin(math.pi * t) ** 0.7
        cur = (sx0 + ux * L * t, sy0 + uy * L * t, z0 + 84.0 - sag)
        m.beam(prev, cur, 1.6, 1.6)
        prev = cur
    m.beam(P(0.0, 0.0, 84.0), P(-30.0, 40.0, 84.0), 1.6, 1.6)  # drum -> sheave


def build_lamproom_glass():
    """[D20] glazing 1980 -> 2152, so the lantern interior is a full 180 cm
    clear above the walk surface. The -X face carries the 100 wide door."""
    m = Mesh("SM_TowerLampRoom_Glass", "GN_Tower_Glass")
    lh, li = LAMP_HALF, LAMP_RI
    z0, z1, t = ROOF_Z1, LAMP_Z1, 2.0
    m.box((-lh + 10, -lh + 10, z0), (lh - 10, -lh + 10 + t, z1))       # -Y face
    m.box((-lh + 10, lh - 10 - t, z0), (lh - 10, lh - 10, z1))           # +Y face
    for k in range(2):                                                   # +X, 2x3
        ya = -lh + 10 + k * (lh - 10.0)
        m.box((lh - 10 - t, ya, z0), (lh - 10, ya + lh - 14.0, z1))
    for k in range(2):                                                   # +X transom
        za = z0 + k * ((z1 - z0) / 2.0)
        # a TRANSOM BAR in the +X plane. This was once built as a full-width
        # box, which put a glass slab across the whole lantern and roofed the
        # interior -- the clear-height probe caught it.
        m.box((lh - 10 - t, -lh + 10, za), (lh - 10, lh - 10, za + 8.0))
    # -X face: the 100 wide door opening runs the full 1980 -> 2160, so the
    # glass is only the two side lights
    m.box((-lh + 10, -lh + 10, z0), (-lh + 10 + t, -50.0, z1))
    m.box((-lh + 10, 50.0, z0), (-lh + 10 + t, lh - 10, z1))
    return m


# ==========================================================================
# 6. FINIAL  2160 -> 2200.  [D21] apex = total structure height
# ==========================================================================
def build_finial():
    """[D21] the lantern cap + finial: 2160 -> 2200, a 40 cm element.
    2160-2170 is a solid 260 square cap plate with a 50x50 vent hole (the
    lantern has to breathe), 2170-2190 is a square-to-round frustum, and the
    stem and apex take it to exactly 2200.
    Base is a 260 SQUARE, not the mesh list's "dia 300": D20 fixes the lamp
    room at 260 ext and a 300 circle cannot sit on a 260 square without
    overhanging or clipping the lantern's top corners. Both numbers are
    honoured and the conflict is flagged, not resolved by inventing a third."""
    m = Mesh("SM_TowerFinial", "GN_Tower_Metal")
    s, v = LAMP_HALF, 25.0
    for (a, b, c, d) in ((-s, -s, -v, s), (v, -s, s, s),
                         (-v, -s, v, -v), (-v, v, v, s)):     # cap plate, vent hole
        m.box((a, b, LAMP_Z1), (c, d, LAMP_Z1 + 10.0))
    n = 24
    base = Mesh.square_ring(s, n)
    top = [(42.0 * math.cos(2 * math.pi * i / n), 42.0 * math.sin(2 * math.pi * i / n))
           for i in range(n)]
    m.loft(base, top, LAMP_Z1 + 10.0, 2190.0, cap_bot=False, cap_top=True)
    m.cone(2188.0, 2196.0, 16.0, 7.0, 12)                      # finial stem
    m.prism(2196.0, FINIAL_Z, 5.0, 12)                         # apex -> 2200 exact
    return m


# ==========================================================================
# 7. Z7 BRIDGE  160 clear [D22], 2200 long [D23], real grating
# ==========================================================================
def build_bridge():
    m = Mesh("SM_TowerBridge", "GN_Tower_Metal")
    x0, x1 = BR_X0, BR_X1
    zt, zb = ROOF_Z1, ROOF_Z1 - BR_T
    ys = BR_HALF

    for yy in (-45.0, 0.0, 45.0):                              # bearing bars
        m.box((x0, yy - 15.0, zt - GRATE_T), (x1, yy + 15.0, zt))
    n = int((x1 - x0 - 60.0) // 100.0)
    for i in range(1, n + 1):                                  # cross bars under
        xa = x0 + 30.0 + i * 100.0
        m.box((xa - 5.0, -68.0, zt - GRATE_T - 4.0), (xa + 5.0, 68.0, zt - GRATE_T))
    for sgn in (-1.0, 1.0):                                    # stringer + rails
        s0, s1 = sorted((sgn * 68.0, sgn * ys))
        m.box((x0, s0, zb - 2.0), (x1, s1, zt))
        k0, k1 = sorted((sgn * (ys + 3.0), sgn * ys))
        m.box((x0, k0, zt - 2.0), (x1, k1, zt + KICK))         # kick plate
        np_ = max(1, int(round((x1 - x0) / 200.0)))
        for i in range(np_):
            xa = x0 + (x1 - x0) * i / float(np_)
            m.box((xa - 3.0, sgn * ys - 3.0, zt - 2.0), (xa + 3.0, sgn * ys + 3.0, zt + RAIL_H))
        m.box((x0, sgn * ys - 3.0, zt + RAIL_H - 9.0), (x1, sgn * ys + 3.0, zt + RAIL_H))
        m.box((x0, sgn * ys - 2.5, zt + 50.0), (x1, sgn * ys + 2.5, zt + 58.0))

    chord = 1906.0                                             # truss underneath
    m.box((x0, -12.0, chord - 12.0), (x1, 12.0, chord + 12.0))
    for i in range(12):                                        # 12 V cross braces
        xa = x0 + 60.0 + i * ((x1 - x0 - 120.0) / 11.0)
        m.beam((xa, -66.0, zb - 4.0), (xa, 0.0, chord + 10.0), 6.0, 6.0)
        m.beam((xa, 0.0, chord + 10.0), (xa, 66.0, zb - 4.0), 6.0, 6.0)
    for sx in (BR_X0 + 20.0, BR_X0 + 80.0):                     # 4 stanchions
        for sy in (-58.0, 58.0):
            m.beam((sx, sy, zb - 6.0), (sx, sy, chord + 10.0), 7.0, 7.0)
    for sy in (-73.0, 73.0):                                    # 2 tie-backs
        m.beam((2500.0, sy, zt - 4.0), (BR_X1, sy, WIN_Z + WIN_H), 5.0, 5.0)
    return m


# ==========================================================================
# 8. Z7 WINDOW  130 x 180 [D24], sill flush at 1980
# ==========================================================================
def build_window():
    """[D24] the gate: a 130 x 180 opening, sill flush at 1980.
    The opening is kept COMPLETELY CLEAR over its full 130 x 180 -- a 164 cm
    capsule has to pass and a 192 cm one must not, so no glass, hinge or hasp
    may sit inside it. The 'broken pane' read is carried by the leaf, which is
    modelled swung open flat against the shop wall BESIDE the opening
    (SM_TowerWindow_Glass), not across it."""
    m = Mesh("SM_TowerWindow", "GN_Tower_Metal")
    x, d, ow = BR_X1, 30.0, 110.0
    m.box((x, -ow, WIN_Z - 10.0), (x + 40.0, ow, WIN_Z))        # 40 cm sill
    m.box((x, -ow - 8, WIN_Z - 16.0), (x + 40.0, ow + 8, WIN_Z - 10.0))  # nose
    for sgn in (-1.0, 1.0):                                     # jambs
        j0, j1 = sorted((sgn * WIN_HALF, sgn * ow))
        m.box((x - d, j0, WIN_Z), (x + d, j1, WIN_Z + WIN_H + 70.0))
    m.box((x - d, -ow, WIN_Z + WIN_H), (x + d, ow, WIN_Z + WIN_H + 70.0))  # head
    for sgn in (-1.0, 1.0):                                     # reveal returns
        r0, r1 = sorted((sgn * WIN_HALF, sgn * ow))
        m.box((x - d, r0, WIN_Z), (x - d + 8, r1, WIN_Z + WIN_H))
    m.box((x - d, -ow, WIN_Z + WIN_H), (x - d + 8, ow, WIN_Z + WIN_H + 8))
    # hinge knuckles and hasp, all OUTSIDE |y| > 65 so the opening stays clear
    for zz in (WIN_Z + 40.0, WIN_Z + 130.0):
        m.box((x + d, -ow + 2.0, zz), (x + d + 12, -WIN_HALF - 2.0, zz + 22.0))
        m.box((x + d + 12, ow - 40.0, zz), (x + d + 22, ow - 4.0, zz + 10.0))
    m.box((x + d, WIN_HALF + 2.0, WIN_Z + 80.0),
          (x + d + 10, WIN_HALF + 26.0, WIN_Z + 100.0))
    # the broken leaf's hinge stile, standing beside the opening on the +Y side
    m.box((x + 6.0, WIN_HALF + 2.0, WIN_Z - 6.0),
          (x + 14.0, WIN_HALF + 16.0, WIN_Z + WIN_H))
    return m


def build_window_glass():
    """[mesh13] the broken lower pane. Modelled as the leaf swung open flat
    against the shop wall BESIDE the opening, 130 x 180, so it reads as
    'this was a glazed window and it is broken open' without putting a single
    centimetre of glass in the 130 x 180 the player has to walk through."""
    m = Mesh("SM_TowerWindow_Glass", "GN_Tower_Glass")
    y0 = WIN_HALF + 16.0
    m.box((BR_X1 + 8.0, y0, WIN_Z), (BR_X1 + 10.0, y0 + WIN_HALF * 2.0,
                                     WIN_Z + WIN_H))
    m.box((BR_X1 + 6.0, y0, WIN_Z - 6.0), (BR_X1 + 12.0, y0 + 10.0, WIN_Z))
    m.box((BR_X1 + 6.0, y0 + WIN_HALF * 2.0 - 10.0, WIN_Z - 6.0),
          (BR_X1 + 12.0, y0 + WIN_HALF * 2.0, WIN_Z))
    return m


# ==========================================================================
# 9. CAGED LADDER  60 W x 30 D x 420 H, rungs face +Y, base at z=0
# ==========================================================================
def build_ladder():
    m = Mesh("SM_TowerLadder", "GN_Tower_Metal")
    for sx in (-1.0, 1.0):
        m.box((sx * 27.5 - 2.5, 0.0, 0.0), (sx * 27.5 + 2.5, 5.0, 420.0))
    for i in range(13):                                        # rungs at 30 pitch
        z = 30.0 + i * 30.0
        m.box((-27.0, 4.0, z - 2.0), (27.0, 8.0, z + 2.0))
    cy, cr = 5.0, 35.0
    for zz in (90.0, 210.0, 330.0):                            # 3 cage hoops
        for k in range(9):
            a0 = math.pi * k / 9.0
            a1 = math.pi * (k + 1) / 9.0
            p0 = (cr * math.cos(a0), cy + cr * math.sin(a0), zz)
            p1 = (cr * math.cos(a1), cy + cr * math.sin(a1), zz)
            m.beam(p0, p1, 2.0, 2.0)
        for sgn in (-1.0, 1.0):                                # hoop brackets
            m.beam((sgn * 27.5, 2.5, zz), (sgn * cr, cy, zz), 2.0, 2.0)
    for zz0, zz1 in ((90.0, 210.0), (210.0, 330.0)):           # 6 vertical cage bars
        for ang in (math.pi / 4.0, math.pi / 2.0, 3 * math.pi / 4.0):
            px, py = cr * math.cos(ang), cy + cr * math.sin(ang)
            m.beam((px, py, zz0), (px, py, zz1), 2.0, 2.0)
    for zz in (60.0, 180.0, 300.0, 410.0):                      # 4 wall standoffs
        for sgn in (-1.0, 1.0):
            m.beam((sgn * 27.5, 2.5, zz), (sgn * 27.5, -28.0, zz), 3.0, 3.0)
    return m


# ==========================================================================
# 10. SERVICE SLOT  90 clear [D27] x 178 clear [D26] x 105 [D28]
# ==========================================================================
def build_serviceslot():
    """[D26] 178 clear H, [D27] 90 clear W, [D28] 105 D, 3 treads at 35.
    The mesh is EXACTLY 178 tall and 105 deep: the side walls sit OUTSIDE the
    90 clear width (outer 102) and every fitting, including the handrail, stays
    inside the 178 clear height, because 178 is the level's mechanic.

    LOCAL-Z PLACEMENT -- why the mesh is not authored at -178..0.
    The three S1/S2/S3 actors are placed by _staging/build/build_tower_umap.py
    at z = 695 / 1095 / 1495, and that file is outside this task's edit scope,
    so the mesh is the only lever.  With the mesh at local -178..0 those actor
    Z values put the enclosure at world 517..695 / 917..1095 / 1317..1495, i.e.
    its floor floats 117 cm above the deck below it (400 / 800 / 1200) -- a hole
    in the floor of a stair enclosure you are supposed to walk down.
    The decks are a uniform 400 pitch and the enclosure is 178 tall, so the
    only world Z at which it both sits ON a deck and keeps its full 178 clear
    is deck + 178 = 578 / 978 / 1378.  Every actor Z sits exactly 295 above its
    deck, so a single uniform local shift of -117 lands all three:
        local -295..-117  +  695  =  world  400..578   (bottom on deck Z1)
        local -295..-117  + 1095  =  world  800..978   (bottom on deck Z2)
        local -295..-117  + 1495  =  world 1200..1378   (bottom on deck Z3)
    The local origin therefore stays "the top of the enclosure", which is the
    convention the level builder's own comment documents."""
    m = Mesh("SM_TowerServiceSlot", "GN_Tower_Metal")
    w, h, d = SLOT_HALF, SLOT_H, SLOT_D
    zt = SLOT_LOCAL_DZ                        # enclosure head (local)
    zb = zt - h                              # enclosure foot, ON the deck
    m.box((-w - 6.0, -d, zb), (-w, 0.0, zt))                # -X side wall
    m.box((w, -d, zb), (w + 6.0, 0.0, zt))                  # +X side wall
    # NO floor: mesh 7 specifies "a 90 x 105 opening in its floor", which at a
    # 90 x 105 enclosure IS the whole floor. A floor slab would also eat 8 cm of
    # the 178 clear that the whole 165-190 band mechanic depends on. The deck the
    # enclosure stands on is the floor.
    for i in range(3):                                         # 3 treads at 35
        z = zt - 35.0 * (i + 1)
        m.box((-w, -42.0, z - 6.0), (w, 0.0, z))
    for sgn in (-1.0, 1.0):                                    # handrail, inside
        h0, h1 = sorted((sgn * (w - 5.0), sgn * w))
        m.box((h0, -d + 2.0, zb), (h1, -d + 7.0, zt - 8.0))
    m.box((-w, -d + 2.0, zt - 91.0), (w, -d + 7.0, zt - 84.0))   # top rail
    return m


def build_window_glow():
    """[mesh15] the emissive interior card behind the window. The objective
    beacon: spec requires it to read from Z3 at 1440 cm, so it is its own file
    and gets its own unlit emissive material, not the metal one."""
    m = Mesh("SM_WindowGlowPlane", "GN_Tower_WindowGlow")
    m.box((2655.0, -WIN_HALF, WIN_Z), (2657.0, WIN_HALF, WIN_Z + WIN_H))
    return m


# ==========================================================================
# VERIFY + MAIN
# ==========================================================================
def verify(m, text=None, path=None):
    """Gate the exact failure modes the task brief calls out.

    Takes the OBJ text (--dry-run) or a path (a real run) and checks the same
    things either way, so the dry run is not a weaker instrument than the
    build.  `text` is what write() would have written; reading it back is the
    point -- the usemtl and smoothing counts below come off the real output,
    not off the generator's intent.
    """
    p = np.asarray(m.pos, float).reshape(-1, 3)
    idx = np.asarray(m.face, int)
    if not len(idx):
        raise SystemExit("%s: builder produced zero faces" % m.name)
    if not np.isfinite(p).all():
        n = int((~np.isfinite(p)).sum())
        first = p[~np.isfinite(p).all(axis=1)][0]
        raise SystemExit("%s: %d non-finite coordinate(s) in %d vertices, "
                         "first at %s" % (m.name, n, len(p), first.tolist()))
    a, b, c = p[idx[:, 0]], p[idx[:, 1]], p[idx[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    raw = np.round(p, 7).astype(np.float64).view([('', np.float64)] * 3).ravel()
    _, inv, cnt = np.unique(raw, return_inverse=True, return_counts=True)
    el = np.asarray(m.elem, int)
    worst = []
    for i in np.where(cnt > 1)[0]:
        where = np.where(inv == i)[0]
        worst.append((int(cnt[i]), sorted(set(el[where].tolist())), p[where[0]]))
    worst.sort(key=lambda t: -t[0])
    uv = np.asarray(m.uv, float).reshape(-1, 2)
    if not np.isfinite(uv).all():
        raise SystemExit("%s: non-finite UV" % m.name)
    # plate coverage gate: a punched plate must cover disc-minus-hole exactly
    cover = None
    if getattr(m, "plate", None):
        (r, hz0, hz1, nseg, holes) = m.plate
        nrm = np.cross(b - a, c - a)
        nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
        cz = p[idx].mean(axis=1)[:, 2]
        upf = (nrm[:, 2] > 0.9) & (np.abs(cz - hz1) < 1.0)
        dnf = (nrm[:, 2] < -0.9) & (np.abs(cz - hz0) < 1.0)
        want = 0.5 * nseg * r * r * math.sin(2 * math.pi / nseg)
        want -= sum((hx1 - hx0) * (hy1 - hy0) for (hx0, hy0, hx1, hy1) in holes)
        cover = (round(float(area[upf].sum() / want), 4),
                 round(float(area[dnf].sum() / want), 4))
        # under-coverage is the failure mode this gate exists for (a missing
        # region of plate). Over-coverage just means other parts share the
        # plate's z, e.g. the lamp-room curb sitting flush on the walk surface.
        cover_ok = cover[0] >= 0.999 and cover[1] >= 0.999
    else:
        cover, cover_ok = None, True
    # read the statement header back off the real output rather than asserting
    # it: usemtl and the non-zero smoothing group are the only OBJ lines the
    # FBX reader acts on beyond v/vt/f, and a dropped "s 1" is invisible until
    # UE warns at import
    if text is None:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    # NB: `ln.startswith("")` is always True, so a blank line must be dropped
    # with an explicit emptiness test, not by adding "" to the startswith tuple.
    # splitlines() strips the "\n" the file-object form used to leave attached,
    # which is what made that old tuple work.
    head = [ln for ln in text.splitlines()
            if ln and not ln.startswith(("#", "v ", "f "))]
    usemtl = sum(1 for ln in head if ln.startswith("usemtl"))
    sm = [ln.split()[1] for ln in head if ln.startswith("s ") and len(ln.split()) > 1]
    nlines = dict(v=sum(1 for ln in text.splitlines() if ln.startswith("v ")),
                  vt=sum(1 for ln in text.splitlines() if ln.startswith("vt ")),
                  f=sum(1 for ln in text.splitlines() if ln.startswith("f ")))
    # the counts must agree with the mesh the builder produced, or the file on
    # disk is not the file that was validated
    count_ok = (nlines["v"] == len(p) and nlines["vt"] == len(uv)
                and nlines["f"] == len(idx))
    return dict(
        name=m.name, tris=int(len(idx)), verts=int(len(p)),
        degenerate=int((area < 1e-9).sum()),
        min_area=float(area.min()),
        dup_positions=int((cnt > 1).sum()), dup_detail=worst[:4],
        uv_ok=(len(uv) == 3 * len(idx)),
        uv_span=[round(float(np.ptp(uv[:, 0])), 2),
                 round(float(np.ptp(uv[:, 1])), 2)],
        cover=cover, cover_ok=cover_ok, count_ok=count_ok, lines=nlines,
        bbox_lo=[round(float(x), 2) for x in p.min(axis=0)],
        bbox_hi=[round(float(x), 2) for x in p.max(axis=0)],
        usemtl=usemtl, smoothing=sm, path=os.path.basename(path or "-"))


BUILDERS = [
    ("SM_TowerPumpHall", build_pumphall),
    ("SM_TowerShaft", build_shaft),
    ("SM_TowerDecks", build_decks),
    ("SM_Tower_Tank", build_tank),
    ("SM_TowerRoofDeck", build_roofdeck),
    ("SM_TowerLampRoom_Glass", build_lamproom_glass),
    ("SM_TowerFinial", build_finial),
    ("SM_TowerBridge", build_bridge),
    ("SM_TowerWindow", build_window),
    ("SM_TowerWindow_Glass", build_window_glass),
    ("SM_TowerLadder", build_ladder),
    ("SM_TowerServiceSlot", build_serviceslot),
    ("SM_WindowGlowPlane", build_window_glow),
]


def _build_all(write):
    """Build all 13 meshes. `write` False keeps them in memory only."""
    rows = []
    for (name, fn) in BUILDERS:
        m = fn()
        text = m.obj_text()
        path = None
        if write:
            if not os.path.isdir(OUTDIR):
                os.makedirs(OUTDIR)
            path = os.path.join(OUTDIR, name + ".obj")
            m.write(path)
        rows.append(verify(m, text=text, path=path))
    return rows


def _report(rows):
    print("%-26s %8s %8s %7s %6s %8s %6s" %
          ("FILE", "TRIS", "VERTS", "DEGEN", "DUP_POS", "UV_TILES", "SIZE_cm"))
    tot = 0
    for r in rows:
        st, lo = r["bbox_hi"], r["bbox_lo"]
        size = [round(st[i] - lo[i], 1) for i in range(3)]
        tot += r["tris"]
        print("%-26s %8d %8d %7d %6d %8s %6s" %
              (r["name"], r["tris"], r["verts"], r["degenerate"],
               r["dup_positions"], r["uv_span"], size))
    print("-" * 78)
    print("TOTAL TRIS %d   FILES %d   DEGENERATE %d   DUP POSITIONS %d   UV OK %s" %
          (tot, len(rows), sum(r["degenerate"] for r in rows),
           sum(r["dup_positions"] for r in rows),
           all(r["uv_ok"] for r in rows)))
    # OBJ statement contract, read back off the real output: one usemtl group
    # and one non-zero smoothing group per file, or the FBX reader builds no
    # smoothing layer and UE's CheckSmoothingInfo warns on every import
    bad = [r["name"] for r in rows if r["usemtl"] != 1 or r["smoothing"] != ["1"]]
    print("OBJ STATEMENTS usemtl=1 %s   s 1 %s" %
          (all(r["usemtl"] == 1 for r in rows),
           all(r["smoothing"] == ["1"] for r in rows)))
    if bad:
        raise SystemExit("usemtl/smoothing contract broken in: %s" % ", ".join(bad))
    bad = [r["name"] for r in rows if not r["count_ok"]]
    if bad:
        raise SystemExit("emitted line counts disagree with the mesh in: %s"
                         % ", ".join(bad))
    for r in rows:
        if r["cover"]:
            print("PLATE COVER %-18s top %.4f  bottom %.4f  (must be >= 0.9990)"
                  % (r["name"], r["cover"][0], r["cover"][1]))
        if r["cover"] and not r["cover_ok"]:
            raise SystemExit("%s: plate coverage below 0.9990 -- a punched plate "
                             "has a hole in it" % r["name"])
        for d in r["dup_detail"]:
            print("   DUP x%d %s elem=%s at %s" % (d[0], r["name"], d[1],
                                                   [round(x, 3) for x in d[2]]))
    print("GLOBAL Z: %.1f -> %.1f cm" %
          (min(r["bbox_lo"][2] for r in rows), max(r["bbox_hi"][2] for r in rows)))
    return tot


def main():
    rows = _build_all(write=True)
    tot = _report(rows)
    print("WROTE %d OBJ files to %s" % (len(rows), OUTDIR))
    return rows


# --------------------------------------------------------------------------
# DRY RUN -- validate everything, write nothing, touch no editor.
# --------------------------------------------------------------------------
def dry_run():

    import gn_levelgen_contract as K

    print("=" * 78)
    print("L_TowerNight  --  DRY RUN.  No file is written, no editor is touched.")
    print("=" * 78)

    print("\n[1] INTERPRETER")
    import sys
    print("    python %s" % sys.version.split()[0])
    print("    numpy   %s" % np.__version__)
    if sys.version_info[:2] < (3, 8):
        raise SystemExit("dry_run: need Python 3.8+ for the f-string-free "
                         "format paths used here")

    print("\n[2] ENGINE CITATIONS (the numbers below are only true if these hold)")
    cites = K.verify_engine_citations()
    for r in cites:
        print("    %-46s %-16s %s" % (r["label"], r["file"],
                                      "OK" if r["ok"] else "FAIL exp=%s found=%s"
                                      % (r["expected"], r["found"])))
    cite_bad = [r for r in cites if not r["ok"]]
    if cite_bad:
        raise SystemExit("dry_run: %d engine citation(s) no longer match the engine "
                         "source. The contract in gn_levelgen_contract.py is stale."
                         % len(cite_bad))

    print("\n[3] PROJECT NAV AGENT  (read live from Config/DefaultEngine.ini)")
    agent = K.read_project_agent()
    print("    effective  AgentRadius %.1f  AgentHeight %.1f  AgentMaxSlope %.1f  "
          "AgentStepHeight %.1f" % (agent.radius, agent.height, agent.slope, agent.step))
    print("    CDO block  radius %s  height %s  slope %s  step %s"
          % (agent.cdo_radius, agent.cdo_height, agent.cdo_slope, agent.cdo_step))
    print("    engine fallback (what used to bind) radius %.1f height %.1f -- "
          "below the 164 cm player capsule, AGENTS.md 2.4"
          % (agent.fallback[0], agent.fallback[1]))

    print("\n[4] TILE SIZE the engine will actually use")
    for req in (24.0, 48.0):
        v = K.tile_size_verdict(req, agent.cell_size, agent.radius)
        print("    requested %6.1f -> effective %7.1f cm   (min %.1f, max %.1f, "
              "cell %.1f)  HONOURED=%s  x%.2f"
              % (v["requested"], v["effective"], v["min_tile"], v["max_tile"],
                 agent.cell_size, v["honoured"], v["ratio"]))
    print("    -> 24 and 48 are both IMPOSSIBLE. The ClampMin=300 metadata at "
          "RecastNavMesh.h:690\n       is not the enforcement; "
          "GetClampedTileSizeUU (RecastNavMesh.cpp:75-81) is.")

    print("\n[5] STALE NAV LITERALS in the level builders  (not this file's, reported only)")
    stale = K.scan_build_scripts()
    for s in stale:
        bad = ""
        if s["prop"] == "agent_radius" and s["value"] != agent.radius:
            bad = "  MISMATCH (ini says %.1f)" % agent.radius
        elif s["prop"] == "agent_height" and s["value"] != agent.height:
            bad = "  MISMATCH (ini says %.1f)" % agent.height
        elif s["prop"] == "tile_size_uu":
            v = K.tile_size_verdict(s["value"], agent.cell_size, agent.radius)
            bad = ("  MISMATCH (engine forces %.1f)" % v["effective"]) \
                if not v["honoured"] else "  ok"
        print("    %s:%-4d %-18s %-8s%s"
              % (s["file"], s["line"], s["prop"], s["value"], bad))

    print("\n[6] GAP LOCKS -- the level's central mechanic, against the real agent")
    gap_fail = []
    for g in K.TOWER_GAP_LOCKS:
        r = g.as_row(agent)
        print("    %-22s %-30s want=%-5s clear %5.1f x %-6s  net_w %5.1f "
              "(cell %4.1f)  net_h %-6s  %-5s %s"
              % (r["name"], r["where"], r["want"], r["clear_w"],
                 ("%.1f" % r["clear_h"]) if r["clear_h"] is not None else "sky",
                 r["net_w"], agent.cell_size,
                 ("%.1f" % r["net_h"]) if r["net_h"] is not None else "sky",
                 "PATHS" if r["walkable"] else "no", "OK" if r["ok"] else "FAIL"))
        gap_fail += g.failures(agent)
    for f in gap_fail:
        print("    !! %s" % f)
    if gap_fail:
        raise SystemExit("dry_run: %d gap lock(s) broken" % len(gap_fail))

    print("\n[7] UNIT / SCALE CONVENTION")
    print("    tower meshes : %s" % K.TOWER_MESHES_UNIT)
    print("    metre/scale-100 meshes are ONLY: %s"
          % ", ".join(K.METER_SCALE_100_MESHES))
    print("    OBJ->UE mirror %s; only YAW negates under it." % (K.OBJ_TO_UE_MIRROR,))
    print("    Horizontal surfaces here are world-space geometry at identity "
          "actor rotation,\n    so pitch-vs-roll is not in play for this level.")

    print("\n[8] BUILDING AND VALIDATING 13 MESHES  (in memory; nothing written)")
    rows = _build_all(write=False)
    tot = _report(rows)

    print("\n[9] BOUNDS SANITY")
    lo = [min(r["bbox_lo"][i] for r in rows) for i in range(3)]
    hi = [max(r["bbox_hi"][i] for r in rows) for i in range(3)]
    print("    world bbox  x %8.1f .. %8.1f   (%.1f m)" % (lo[0], hi[0], (hi[0] - lo[0]) / 100))
    print("               y %8.1f .. %8.1f   (%.1f m)" % (lo[1], hi[1], (hi[1] - lo[1]) / 100))
    print("               z %8.1f .. %8.1f   (%.1f m)" % (lo[2], hi[2], (hi[2] - lo[2]) / 100))
    # The finial's own apex must land on FINIAL_Z.  The GLOBAL max is NOT the
    # finial: the Z7 window carries a 70 cm lintel over its 180 cm opening
    # (gen_tower.py:1072-1073, WIN_Z+WIN_H+70 = 2230) and that head is the
    # tallest thing on the tower, 30 cm above the finial apex.  FINIAL_Z's own
    # comment calls it "apex / total structure height", which is inaccurate --
    # 2200 is the LANTERN cap, not the total.  Asserted on the finial alone.
    fin = [r for r in rows if r["name"] == "SM_TowerFinial"][0]
    if abs(fin["bbox_hi"][2] - FINIAL_Z) > 1.0:
        raise SystemExit("dry_run: SM_TowerFinial tops out at %.1f cm, FINIAL_Z "
                         "says %.1f" % (fin["bbox_hi"][2], FINIAL_Z))
    tallest = max(rows, key=lambda r: r["bbox_hi"][2])
    print("    finial apex %.1f cm == FINIAL_Z %.1f  OK" % (fin["bbox_hi"][2], FINIAL_Z))
    print("    global max z %.1f cm is %s, not the finial:"
          % (hi[2], tallest["name"]))
    print("      -> the Z7 window carries a 70 cm lintel over its 180 cm clear "
          "opening (WIN_Z+WIN_H+70 = 2230),\n         so 'FINIAL_Z = total "
          "structure height' in its own comment is wrong. 2200 is the lantern "
          "cap.")
    big = [r["name"] for r in rows
           if (r["bbox_hi"][0] - r["bbox_lo"][0]) > 6000.0]
    if big:
        raise SystemExit("dry_run: mesh(es) wider than 60 m, check the scale "
                         "convention: %s" % ", ".join(big))
    print("    no mesh exceeds 60 m in X, so nothing is at metre/scale-100 by accident")

    print("\n[10] WOULD CREATE")
    print("     13 OBJ files -> %s" % OUTDIR)
    print("     %d triangles, %d vertices" % (tot, sum(r["verts"] for r in rows)))
    print("     then build_tower_umap.py imports them and saves "
          "/Game/GrandpaNight/Maps/L_TowerNight")

    print("\n" + "=" * 78)
    print("DRY RUN PASSED -- %d meshes, %d tris, 0 files written." % (len(rows), tot))
    print("=" * 78)
    return rows


if __name__ == "__main__":
    if "--dry-run" in sys.argv:
        dry_run()
    else:
        main()
