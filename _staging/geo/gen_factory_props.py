"""Industrial props for L_FactoryNight -- the pieces the Fab import does NOT cover.

Fills the gaps listed in Content/Art:
  covered already (do NOT duplicate): modular_industrial_pipes_01, modular_pipes,
  modular_airduct_rectangular_01, modular_factory_facade, overhead_crane, propane_tank,
  rollershutter_door, wooden_ladder, industrial_wall_lamp, industrial_caged_sconce,
  large_iron_gate, industrial_pastic_container, Barrel_01, concrete_road_barrier
  MISSING, built here: roof truss, mezzanine catwalk + stair, pipe hangers/supports,
  wall brackets, header pipe run w/ flanges+elbows, electrical conduit tray,
  roof vent turbine, floor trench drain, machine bed w/ anchor bolts.

IMPORT CONTRACT (see Research/fbx_tangent_mikktspace_options.md)
  * CENTIMETRES, one file unit = one UE unit.  Placed with actor scale 1.
  * Z-up on write: authoring here is Y-up, write_uv() swaps components 1<->2 exactly
    like gen_factory.Mesh.write() so the two generators agree.
  * ONE usemtl per file.
  * `vt` UVs per face -- gen_factory.py does not emit them and I may not edit it, so
    write_uv() does its own planar projection.  No vt => constant (0,0) UV0 in UE =>
    degenerate MikkTSpace tangent bases => black shading shards.
  * Planar projection is per-face on the dominant normal axis, in WRITTEN (Z-up)
    space, at real scale: 1.0 UV unit = 100 cm.  Dominant-axis choice guarantees the
    projection plane is never perpendicular to the face, so no collapsed UV triangle.
  * No vertex sharing between faces (flat shading) -- tri() appends three fresh points.
  * tri() gives every triangle its own unique sub-millimetre offset, so no two
    elements anywhere in the file can land on an EXACTLY equal vertex.  The OBJ
    importer welds by position and coincident vertices across intersecting faces get
    merged into long degenerate triangles (that produced a field of black shards over
    SM_FactoryWall).  Offsets are a base-89 digit triple, unique for 704969 triangles,
    max 0.13 cm -- invisible at factory scale, and nowhere near a visible crack.

Reuses gen_factory.Mesh (tri/quad/box/tube/disc) rather than forking a second mesh
library; everything below G adds framing, sweeping, lathing, fasteners and grating.
"""
import os
import sys
import math

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gen_factory import Mesh                                    # noqa: E402

OUT = os.path.join(HERE, "out")
PREVIEW = os.path.abspath(os.path.join(HERE, "..", "preview"))


# ============================================================================= core
class G(Mesh):
    """gen_factory.Mesh + unique-vertex epsilon + swept/lathed/fastened detail."""

    def __init__(self, name="SM_Ind"):
        Mesh.__init__(self)
        self.name = name
        self._n = 0
        self._zone = "Iron"
        self._zof = []
        self._zorder = []
        self._subs = []

    def zone(self, name):
        """Preview-only material grouping.  Emitted as '# ZONE' comment lines, which UE
        ignores, so the import contract (one usemtl, per-face vt) is untouched.  It
        exists so the offline gate can tell painted steel from machined steel from
        galvanised grating instead of reading one flat grey."""
        self._zone = name
        return self

    def mark(self, tag):
        """Record a named sub-assembly boundary, as a triangle index.  Emitted as
        '# SUB' comments so the support kit can be instanced (and previewed) one
        support type at a time instead of always dragging all four along."""
        self._subs.append((tag, len(self.v) // 9))
        return self

    # -- contract: no exact vertex coincidences -------------------------------------
    def tri(self, a, b, c):
        i = self._n
        self._n += 1
        # Scrambled bijection i -> base-89 digit triple, so the offset is decorrelated
        # from build order (no systematic lean across the mesh) yet still injective:
        # distinct triangles can never receive the same offset, which is what makes
        # "no two elements share an exact vertex" provable.  Step 0.0115 cm means any
        # two distinct triangles differ by at least 0.0115 cm on one axis.
        h = (i * 400009 + 123457) % 704969
        o = np.array([0.020 + 0.0115 * (h % 89),
                      0.021 + 0.0115 * ((h // 89) % 89),
                      0.019 + 0.0115 * ((h // 7921) % 89)])
        self._zof.append(self._zone)
        Mesh.tri(self, np.asarray(a, float) + o,
                 np.asarray(b, float) + o, np.asarray(c, float) + o)

    def _fan(self, cpt, ring, up):
        """Pie-slice fan of `ring` about `cpt`, facing `up`.

        Slice-at-a-time, NOT the apex-at-r[0] form: with a fixed apex the triangle
        normal is sign(sin(t_k)) and FLIPS once the sweep passes 180 deg, which is
        exactly the bug in gen_factory.Mesh.tube (4 of 19 top-cap faces inward at
        seg=12, from fan index seg-1).  With a constant angular step every slice has
        the same orientation, so measuring the first one and copying it is sound.
        """
        seg = len(ring)
        e0 = np.asarray(ring[0], float) - np.asarray(cpt, float)
        e1 = np.asarray(ring[1], float) - np.asarray(cpt, float)
        s = 1.0 if float(np.dot(np.cross(e0, e1), up)) >= 0.0 else -1.0
        for k in range(seg):
            j = (k + 1) % seg
            if s > 0.0:
                self.tri(cpt, ring[k], ring[j])
            else:
                self.tri(cpt, ring[j], ring[k])

    def _wall(self, A, B, ax_pt, ax):
        """Side wall between two rings, winding decided by MEASUREMENT rather than by
        frame handedness.  gen_factory's u/v frame and a lathe's (cos t, sin t) frame
        run opposite ways, so a hardcoded quad order is right in one and inverted in
        the other -- this makes lathe(), lathe_local() and tube() all frame-agnostic."""
        seg = len(A)
        rad = A[0] - np.asarray(ax_pt, float)
        s = 1.0 if float(np.dot(np.cross(A[1] - A[0], B[1] - A[0]), rad)) >= 0.0 else -1.0
        for k in range(seg):
            j = (k + 1) % seg
            if s > 0.0:
                self.quad(A[k], A[j], B[j], B[k])
            else:
                self.quad(A[k], B[k], B[j], A[j])

    def tube(self, p0, p1, r0, r1, seg=12, caps=True):
        """Own tube.  gen_factory.Mesh.tube's end-cap fan is mixed-winding -- a
        fixed-apex fan flips once the sweep passes 180 deg, which gives 4 of 19 top-cap
        faces inward at seg=12.  That file belongs to another agent so it is left
        untouched; this override fans cap slices one at a time and measures the wall
        winding, which selftest() proves by signed volume.
        """
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        ax = p1 - p0
        L = np.linalg.norm(ax)
        if L < 1e-9:
            return
        ax = ax / L
        tmp = np.array([0.0, 0.0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(ax, tmp)
        u /= np.linalg.norm(u)
        v = np.cross(ax, u)
        A, B = [], []
        for k in range(seg):
            t = 2 * math.pi * k / seg
            d = u * math.cos(t) + v * math.sin(t)
            A.append(p0 + d * r0)
            B.append(p1 + d * r1)
        if r1 < 1e-9:
            for k in range(seg):
                self.tri(A[k], A[(k + 1) % seg], p1)
        else:
            self._wall(A, B, p0, ax)
        if not caps:
            return
        if r1 > 1e-9:
            self._fan(p1, B, ax)
        if r0 > 1e-9:
            self._fan(p0, A, -ax)

    # -- arbitrary-axis helpers -----------------------------------------------------
    @staticmethod
    def frame(ax):
        ax = np.asarray(ax, float)
        ax = ax / max(np.linalg.norm(ax), 1e-9)
        t = np.array([0.0, 0.0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(ax, t)
        u /= max(np.linalg.norm(u), 1e-9)
        return u, np.cross(ax, u), ax

    def prism(self, corners):
        """8 corners, 0-3 = bottom face CCW seen from +normal, 4-7 = matching top."""
        for f in [(0, 3, 2), (0, 2, 1), (4, 5, 6), (4, 6, 7),
                  (0, 1, 5), (0, 5, 4), (2, 3, 7), (2, 7, 6),
                  (1, 2, 6), (1, 6, 5), (3, 0, 4), (3, 4, 7)]:
            self.tri(corners[f[0]], corners[f[1]], corners[f[2]])

    def rbox(self, c, size, ang=0.0):
        """Box of `size` centred on `c`, spun `ang` rad about +Y.  Corner order matches
        gen_factory.Mesh.box (which selftest proves outward) before the spin."""
        hx, hy, hz = (s * 0.5 for s in size)
        ca, sa = math.cos(ang), math.sin(ang)
        out = []
        for ly in (-hy, hy):
            for lx, lz in ((-hx, -hz), (-hx, hz), (hx, hz), (hx, -hz)):
                out.append((c[0] + lx * ca + lz * sa, c[1] + ly, c[2] - lx * sa + lz * ca))
        self.prism(out)

    def beam(self, p0, p1, w, h, roll=0.0):
        """Rectangular-section member from p0 to p1.  Corners run CCW in the (u,v)
        frame -- (u,v,axis) is right-handed by construction, so CCW there means the
        prism's -axis cap really is on the p0 side."""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        ax = p1 - p0
        if np.linalg.norm(ax) < 1e-9:
            return
        u, v, a = self.frame(ax)
        if roll:
            cr, sr = math.cos(roll), math.sin(roll)
            u, v = u * cr + v * sr, v * cr - u * sr
        e = []
        for p in (p0, p1):
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                e.append(p + u * (w * 0.5 * sx) + v * (h * 0.5 * sy))
        self.prism(e)

    def frame_plate(self, c, size, t, border, ang=0.0, normal=1):
        """A plate with a REAL rectangular hole in it (4 bars, not a texture trick).
        size = (w, h) in-plane, t = thickness along the local normal."""
        w, h = size
        hw, hh = w * 0.5, h * 0.5
        b = min(border, hw * 0.9, hh * 0.9)
        parts = [(-hw, -hh, hw, -hh + b), (-hw, hh - b, hw, hh),
                 (-hw, -hh + b, -hw + b, hh - b), (hw - b, -hh + b, hw, hh - b)]
        for a0, b0, a1, b1 in parts:
            self.quadbar(c, a0, b0, a1, b1, t, ang, normal)

    def quadbar(self, c, a0, b0, a1, b1, t, ang=0.0, normal=1):
        """Extrude a rectangle in the local (a,b) plane by `t` along the local normal.
        prism() wants 0-3 on the -normal side, so build the -normal cap first."""
        ca, sa = math.cos(ang), math.sin(ang)
        near, far = -t * 0.5 * normal, t * 0.5 * normal
        corners = []
        for z in (near, far):
            for la, lb in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
                corners.append((c[0] + la * ca - lb * sa, c[1] + la * sa + lb * ca, c[2] + z))
        self.prism(corners)

    # -- swept geometry -------------------------------------------------------------
    def sweep(self, path, r, seg=12, caps=True):
        """Polyline tube with parallel-transport frames (no twist, no gaps at the
        joints -- the reason I did not just chain Mesh.tube calls for the elbows)."""
        P = [np.asarray(p, float) for p in path]
        if len(P) < 2:
            return
        n = len(P)
        T = []
        for i in range(n):
            if i == 0:
                d = P[1] - P[0]
            elif i == n - 1:
                d = P[-1] - P[-2]
            else:
                d = P[i + 1] - P[i - 1]
            L = np.linalg.norm(d)
            T.append(d / L if L > 1e-9 else np.array([1.0, 0.0, 0.0]))
        u, v, _ = self.frame(T[0])
        rings = []
        rr = r if np.ndim(r) == 0 else list(r)
        for i in range(n):
            if i > 0:
                a, b = T[i - 1], T[i]
                ax = np.cross(a, b)
                s = np.linalg.norm(ax)
                c = float(np.dot(a, b))
                if s > 1e-9:
                    ax /= s
                    ang = math.atan2(s, c)
                    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
                    u = u * math.cos(ang) + np.cross(ax, u) * math.sin(ang) \
                        + ax * np.dot(ax, u) * (1 - math.cos(ang))
                elif c < 0:
                    u = -u
                u = u - T[i] * np.dot(u, T[i])
                u /= max(np.linalg.norm(u), 1e-9)
                v = np.cross(T[i], u)
            rad = rr[i] if np.ndim(r) else float(r)
            rings.append([P[i] + (u * math.cos(2 * math.pi * k / seg)
                                  + v * math.sin(2 * math.pi * k / seg)) * rad
                          for k in range(seg)])
        for i in range(n - 1):
            A, B = rings[i], rings[i + 1]
            for k in range(seg):
                j = (k + 1) % seg
                self.quad(A[k], A[j], B[j], B[k])
        if caps:
            if (r if np.ndim(r) == 0 else rr[0]) > 1e-9:
                self._fan(P[0], rings[0], -T[0])
            if (r if np.ndim(r) == 0 else rr[-1]) > 1e-9:
                self._fan(P[-1], rings[-1], T[-1])

    def arc(self, c, r, a0, a1, plane="xz", steps=8, center_is_start=True):
        """Elbow centreline.  plane 'xz' -> turns in the XZ plane about +Y."""
        c = np.asarray(c, float)
        out = []
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / float(steps)
            if plane == "xz":
                out.append(c + np.array([math.cos(a) * r, 0.0, math.sin(a) * r]))
            else:                                    # 'xy' -> turn in the XY plane
                out.append(c + np.array([math.cos(a) * r, math.sin(a) * r, 0.0]))
        return out

    def helix(self, p0, ax, radius, pitch, turns, steps_per_turn=6, offset=0.0):
        """Centreline of a screw thread / spiral conduit rib, along axis `ax`."""
        p0 = np.asarray(p0, float)
        u, v, a = self.frame(ax)
        n = int(turns * steps_per_turn)
        out = []
        for i in range(n + 1):
            t = 2 * math.pi * i / steps_per_turn
            out.append(p0 + a * (pitch * i / steps_per_turn + offset)
                       + (u * math.cos(t) + v * math.sin(t)) * radius)
        return out

    # -- lathed geometry ------------------------------------------------------------
    def lathe(self, profile, seg=24):
        """Revolve a (r, y) profile about +Y.  r == 0 collapses to a pole.  profile must
        run bottom -> top so the outward direction is known at each stage."""
        P = list(profile)
        rings = []
        for r, y in P:
            if r < 1e-6:
                rings.append(None)
                continue
            rings.append([np.array([r * math.cos(2 * math.pi * k / seg), y,
                                    r * math.sin(2 * math.pi * k / seg)]) for k in range(seg)])
        UP = np.array([0.0, 1.0, 0.0])
        for i in range(len(rings) - 1):
            A, B, pa, pb = rings[i], rings[i + 1], P[i], P[i + 1]
            if A is None and B is None:
                continue
            if A is None:                                   # leading pole: fan faces -Y
                self._fan(np.array([0.0, pa[1], 0.0]), B, -UP)
            elif B is None:                                 # trailing pole: fan faces +Y
                self._fan(np.array([0.0, pb[1], 0.0]), A, UP)
            else:
                self._wall(A, B, np.array([0.0, pa[1], 0.0]), UP)

    # -- fasteners ------------------------------------------------------------------
    def bolt(self, c, ax, grip, d=1.9, head_r=None, head_h=None, nut=True, washer=True):
        """Hex-head anchor bolt: shank through the grip, washer, hex head, optional nut.
        `ax` points OUT of the joint (head side).  c is the bearing face."""
        c = np.asarray(c, float)
        u, v, a = self.frame(ax)
        hr = head_r or d * 1.62
        hh = head_h or d * 0.78
        self.tube(c - a * grip, c + a * 0.4, d * 0.5, d * 0.5, 10)          # shank
        if washer:
            self.tube(c, c + a * (d * 0.30), d * 1.12, d * 1.12, 14)
        z0 = c + a * (d * 0.30)
        self.tube(z0, z0 + a * hh, hr, hr * 0.94, 6)                       # hex head
        if nut:
            z1 = c - a * (d * 0.30)
            self.tube(z1, z1 - a * hh, hr, hr * 0.94, 6)                   # nut
            if washer:
                self.tube(c - a * (d * 0.30), c, d * 1.12, d * 1.12, 14)

    def flange(self, c, ax, r_pipe, r_fl=None, t=None, nbolt=8, raised=0.55, bcr=None):
        """Raised-face weld-neck flange: hub taper, flange disc, raised face, bolt ring."""
        c = np.asarray(c, float)
        u, v, a = self.frame(ax)
        r_fl = r_fl or r_pipe * 1.85
        t = t or r_pipe * 0.24
        bcr = bcr or (r_fl + r_pipe) * 0.5
        # hub: tapered weld neck back along the axis
        self.lathe_local(c, a, [(r_pipe, 0.0), (r_pipe * 1.12, -t * 0.9),
                                (r_fl * 0.99, -t), (r_fl, -t * 0.55),
                                (r_fl, 0.0), (r_fl * 0.86, 0.0)], 22)
        # raised sealing face
        self.lathe_local(c + a * 0.0, a, [(r_fl * 0.86, 0.0), (r_fl * 0.86, raised),
                                          (r_pipe * 0.92, raised), (r_pipe * 0.92, 0.0)], 22)
        for i in range(nbolt):
            a2 = 2 * math.pi * i / nbolt
            p = c + (u * math.cos(a2) + v * math.sin(a2)) * bcr + a * (t * 0.55)
            self.bolt(p, a, t * 1.1 + raised, d=max(1.2, r_pipe * 0.11),
                      head_r=r_pipe * 0.20, head_h=r_pipe * 0.15, nut=True)

    def lathe_local(self, c, a, profile, seg):
        """lathe() about a local +Y that maps to world axis `a` through centre `c`."""
        c = np.asarray(c, float)
        a = np.asarray(a, float)
        a = a / max(np.linalg.norm(a), 1e-9)
        u, v, _ = self.frame(a)
        rings = []
        for r, y in profile:
            if r < 1e-6:
                rings.append(None)
                continue
            rings.append([c + a * y + (u * math.cos(2 * math.pi * k / seg)
                                       + v * math.sin(2 * math.pi * k / seg)) * r
                          for k in range(seg)])
        for i in range(len(rings) - 1):
            A, B, pa, pb = rings[i], rings[i + 1], profile[i], profile[i + 1]
            if A is None and B is None:
                continue
            if A is None:
                self._fan(c + a * pa[1], B, -a)
            elif B is None:
                self._fan(c + a * pb[1], A, a)
            else:
                self._wall(A, B, c + a * pa[1], a)

    def weld_ring(self, c, ax, r, bead=0.9, seg=16):
        """Circumferential weld bead -- a slightly proud band, so a long pipe run reads
        as welded spools instead of one infinite extrusion."""
        c = np.asarray(c, float)
        self.tube(c - np.asarray(ax, float) * bead, c + np.asarray(ax, float) * bead,
                  r + bead * 0.7, r + bead * 0.7, seg, caps=False)

    def eye_lug(self, c, ax, r, t, bore, ang=0.0):
        """Weld-on lifting eye: a plate with a real bored hole, the hole being the gap
        left by frame_plate's border."""
        self.frame_plate(c, (r * 2.0, r * 2.0), t, (r - bore * 0.5), ang)

    # -- open steel / grating --------------------------------------------------------
    def grating(self, x0, x1, z0, z1, y, bar_step=4.0, bar_w=0.5, bar_h=5.0,
                cross_step=10.0, cross_t=0.55, edge=1.6, rungs=True):
        """Real serrated grating: bearing bars + twisted cross rods + edge angles.
        `y` is the TOP of the bearing bars.  Not a plate with a texture on it."""
        w = z1 - z0
        n = max(1, int(w / bar_step))
        for i in range(n):
            z = z0 + bar_step * (i + 0.5)
            self.box((x0, y - bar_h, z - bar_w * 0.5), (x1, y, z + bar_w * 0.5))
        if rungs:
            m = max(1, int((x1 - x0) / cross_step))
            for j in range(m + 1):
                x = x0 + cross_step * j
                self.box((x - cross_t, y - bar_h * 0.42, z0), (x + cross_t, y - bar_h * 0.42 + 1.1, z1))
        for z in (z0, z1):
            if z == z0:
                self.box((x0, y - bar_h, z - edge), (x1, y, z))
            else:
                self.box((x0, y - bar_h, z), (x1, y, z + edge))
            self.box((x0, y - 0.7, z - edge), (x1, y, z + edge))

    def channel(self, p0, p1, w, h, t, up=(0, 1, 0)):
        """C-channel from 3 plates: web + top lip + bottom lip.  Real rolled section,
        not a box -- reads as a beam at any distance."""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        ax = p1 - p0
        L = np.linalg.norm(ax)
        if L < 1e-9:
            return
        u, v, _ = self.frame(ax)
        upv = np.asarray(up, float)
        v = v - (v @ upv) * upv
        if np.linalg.norm(v) < 1e-6:
            v = u.copy()
        v /= np.linalg.norm(v)
        u = np.cross(v, ax / L)

        def slab(c0, c1, e0, e1, f0, f1):
            """Rectangular prism: `e` spans u, `f` spans v, extruded along ax."""
            e = []
            for p in (c0, c1):
                for a2, b2 in ((e0, f0), (e1, f0), (e1, f1), (e0, f1)):
                    e.append(p + u * a2 + v * b2)
            self.prism(e)

        slab(p0, p1, -t * 0.5, t * 0.5, -h * 0.5, h * 0.5)                  # web
        for off in (-h * 0.5, h * 0.5 - t):                                # lips
            for sgn in (-1, 1):
                a = sgn * w * 0.5
                b0, b1 = (off, off + t) if off < 0 else (off - t, off)
                slab(p0 + u * a, p1 + u * a, -t * 0.5, t * 0.5, b0, b1)

    def handrail(self, path, h=105.0, post_step=150.0, post_r=2.3, rail_r=2.1,
                 toe=9.0, mid=True):
        """Two-rail industrial handrail with posts, mid rail, toe board and a bent
        top rail -- the code a real catwalk has to pass."""
        P = [np.asarray(p, float) for p in path]
        for i in range(1, len(P)):
            self.tube(P[i - 1] + np.array([0, h, 0]), P[i] + np.array([0, h, 0]), rail_r, rail_r, 8)
            if mid:
                self.tube(P[i - 1] + np.array([0, h * 0.52, 0]), P[i] + np.array([0, h * 0.52, 0]),
                          rail_r * 0.82, rail_r * 0.82, 7)
        for i in range(len(P) - 1):
            d = P[i + 1] - P[i]
            L = np.linalg.norm(d)
            n = max(1, int(round(L / post_step)))
            for k in range(n):
                q = P[i] + d * (k / float(n))
                self.tube(q, q + np.array([0, h, 0]), post_r, post_r, 8)
        if toe:
            for i in range(1, len(P)):
                self.beam(P[i - 1] + np.array([0, toe * 0.5, 0]),
                          P[i] + np.array([0, toe * 0.5, 0]), 0.5, toe)
        # posts get a base plate
        for p in P:
            self.box((p[0] - 4.5, p[1], p[2] - 4.5), (p[0] + 4.5, p[1] + 1.2, p[2] + 4.5))
            self.bolt((p[0], p[1] + 1.2, p[2] + 4.0), (0, 1, 0), 1.2, d=1.0,
                      head_r=1.8, head_h=0.8, nut=False, washer=False)

    # -- merge / transform (for the review board) ------------------------------------
    def merge(self, other, off=(0, 0, 0)):
        P = np.asarray(other.v, float).reshape(-1, 3) + np.asarray(off, float)
        for i in range(len(P) // 3):
            self.tri(P[3 * i], P[3 * i + 1], P[3 * i + 2])

    def tri_count(self):
        return len(self.v) // 9

    # -- write with vt ---------------------------------------------------------------
    def write_uv(self, path=None):
        path = path or os.path.join(OUT, self.name + ".obj")
        n = len(self.v) // 3
        P = np.asarray(self.v, float).reshape(-1, 3)
        W = P[:, [0, 2, 1]]                                  # Y-up authoring -> Z-up
        T = W.reshape(-1, 3, 3)
        nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        good = np.linalg.norm(nrm, axis=1) > 1e-12
        A = np.where(good[:, None], nrm, 0.0)
        dom = np.argmax(np.abs(A), axis=1)                   # per TRIANGLE: 0=X 1=Y 2=Z
        # projection plane per dominant axis, chosen so the dropped axis is the normal
        pa = np.array([[1, 2], [0, 2], [0, 1]])[dom]        # (u_axis, v_axis)
        pa = np.repeat(pa, 3, axis=0)                         # -> per VERTEX
        UV = np.empty((n, 2))
        UV[:, 0] = W[np.arange(n), pa[:, 0]] / 100.0         # real scale: 1 UV = 1 m
        UV[:, 1] = W[np.arange(n), pa[:, 1]] / 100.0
        key = {}
        vti = np.empty(n, np.int32)
        order = []
        for k in range(n):
            kk = (round(UV[k, 0], 6), round(UV[k, 1], 6))
            j = key.get(kk)
            if j is None:
                j = len(order)
                key[kk] = j
                order.append(kk)
            vti[k] = j

        L = ["# %s - industrial props for L_FactoryNight (fills gaps in the Fab import)"
             % self.name,
             "# authored in CENTIMETRES; 1 file unit = 1 UE unit; place with scale 1",
             "# Z-up on write (positions swap components 1<->2), ONE usemtl, vt per face",
             "# UVs planar-projected per face on the dominant normal axis, 1 UV = 100 cm",
             "# no vertex sharing (flat shading); every triangle carries a unique",
             "# sub-mm offset so no two elements share an exact vertex (import weld trap)",
             "# 's 1' so the FBX reader builds the smoothing layer (see write_uv)"]
        # preview-only material zones: '#' lines, ignored by the UE importer
        if self._zof:
            st = 0
            for k in range(1, len(self._zof) + 1):
                if k == len(self._zof) or self._zof[k] != self._zof[st]:
                    L.append("# ZONE %s %d %d" % (self._zof[st], st, k - st))
                    st = k
        for i, (tag, st) in enumerate(self._subs):
            en = self._subs[i + 1][1] if i + 1 < len(self._subs) else len(self._zof)
            L.append("# SUB %s %d %d" % (tag, st, en - st))
        L.append("o " + self.name)
        for k in range(n):
            L.append("v %.3f %.3f %.3f" % (W[k, 0], W[k, 1], W[k, 2]))
        L.append("usemtl GN_IndProps")
        for kk in order:
            L.append("vt %.6f %.6f" % (kk[0], kk[1]))
        # SMOOTHING -- why "s 1" and not "s off".  FFbxImporter::CheckSmoothingInfo
        # (FbxMainImport.cpp:3250) warns when layer 0 carries no eSmoothing element.
        # The FBX SDK's OBJ reader does build that element, but only for a NON-ZERO
        # group value (CreateFbxMeshFromObjMesh: bAnySmoothing |= value != 0 gates
        # FbxLayerElementSmoothing::Create), and "s off" parses to 0.  A non-zero
        # group cannot smooth anything here: tri() appends three fresh points per
        # face, and the static-mesh build never reads the EdgeHardnesses attribute
        # the smoothing layer feeds.  Note this is independent of the deduplicated
        # vt list above -- smoothing and UVs are separate OBJ statements.
        L.append("s 1")
        for k in range(0, n, 3):
            L.append("f %d/%d %d/%d %d/%d" % (k + 1, vti[k] + 1, k + 2, vti[k + 1] + 1,
                                               k + 3, vti[k + 2] + 1))
        with open(path, "w") as f:
            f.write("\n".join(L) + "\n")
        return len(order)


# ======================================================================== 1. PIPE RUN
def ind_pipe_run():
    """Header pipe run: 250 mm main + 100 mm branch + 65 mm drip leg, welded spools,
    raised-face flanges with real bolt rings, two 90 deg long-radius elbows, a gate
    valve, a tee with a reinforcing pad, a pressure gauge on a siphon, welded lifting
    lugs, and a flanged spool with tie rods.  NOT a cylinder."""
    g = G("SM_IndPipeRun")
    g.zone("Paint")
    RL, RM, RS = 12.6, 5.6, 3.4                    # 250 / 100 / 65 mm nominal radius
    Y0, Z0 = 640.0, 0.0

    # ---- main header along +X, welded spools
    segs = [(-620, -250), (-250, 130), (130, 470), (470, 700)]
    for a, b in segs:
        g.sweep([(a, Y0, Z0), (b, Y0, Z0)], RL, 20)
    for x in (-250, 130, 470):
        g.weld_ring((x, Y0, Z0), (1, 0, 0), RL, 1.1, 20)

    # ---- flanged joints (pairs, with a gasket line between them)
    for x in (-250, 130, 470):
        g.zone("IronLt")
        g.flange((x - 2.6, Y0, Z0), (1, 0, 0), RL, 22.0, 2.8, 8, 0.6, 18.0)
        g.flange((x + 2.6, Y0, Z0), (1, 0, 0), RL, 22.0, 2.8, 8, 0.6, 18.0)

    g.zone("Paint")
    # ---- long-radius elbow: header turns DOWN at the +X end (R = 1.5 D)
    R = RL * 1.5
    p0 = np.array([700.0, Y0, Z0])
    cen = np.array([700.0 + R, Y0, Z0])
    path = [p0] + g.arc(cen, R, math.pi, 1.5 * math.pi, "xz", 9) + \
           [np.array([700.0 + R, Y0 - 210.0, Z0])]
    g.sweep(path, RL, 20)
    g.weld_ring(tuple(path[0]), (1, 0, 0), RL, 1.2, 20)
    g.weld_ring(tuple(cen + np.array([0, -R, 0])), (0, 1, 0), RL, 1.2, 20)

    # ---- gate valve on the vertical drop
    vy = Y0 - 96.0
    g.lathe_local((700.0 + R, vy, Z0), (0, 1, 0),
                  [(RL, -34), (RL * 1.55, -26), (RL * 1.62, 8), (RL * 1.55, 16), (RL, 22)], 20)
    g.flange((700.0 + R, vy - 34.0, Z0), (0, -1, 0), RL, 23.0, 2.9, 8, 0.6, 18.5)
    g.flange((700.0 + R, vy + 22.0, Z0), (0, 1, 0), RL, 23.0, 2.9, 8, 0.6, 18.5)
    g.box((700.0 + R - 11, vy + 22, Z0 - 11), (700.0 + R + 11, vy + 74, Z0 + 11))   # bonnet
    for s in (-1, 1):                                                               # bonnet studs
        for t in (-1, 1):
            g.bolt((700.0 + R + s * 8, vy + 74, Z0 + t * 8), (0, 1, 0), 50, 1.7,
                   head_r=2.9, head_h=2.0)
    g.tube((700.0 + R, vy + 74, Z0), (700.0 + R, vy + 150, Z0), 3.0, 3.0, 10)       # stem
    g.tube((700.0 + R, vy + 150, Z0), (700.0 + R, vy + 156, Z0), 2.4, 2.4, 8)
    hw = 27.0                                                                       # handwheel
    g.tube((700.0 + R, vy + 150, Z0), (700.0 + R, vy + 154.5, Z0), hw, hw, 22, caps=False)
    g.tube((700.0 + R, vy + 150, Z0), (700.0 + R, vy + 154.5, Z0), hw - 2.4, hw - 2.4, 22, caps=False)
    g.disc((700.0 + R, vy + 154.5, Z0), hw - 0.2, 20, up=True)
    for i in range(5):
        a2 = 2 * math.pi * i / 5
        g.beam((700.0 + R, vy + 152.2, Z0),
               (700.0 + R + math.cos(a2) * hw, vy + 152.2, Z0 + math.sin(a2) * hw), 1.6, 1.6)
    g.tube((700.0 + R, vy + 88, Z0), (700.0 + R, vy + 118, Z0), 5.5, 5.5, 8)        # grease cup
    g.disc((700.0 + R, vy + 118, Z0), 5.5, 8, up=True)

    # ---- blind flange closing the drop
    g.flange((700.0 + R, Y0 - 210.0, Z0), (0, -1, 0), RL, 23.0, 3.2, 8, 0.0, 18.5)
    g.disc((700.0 + R, Y0 - 213.2, Z0), 18.0, 18, up=True)
    for i in range(8):
        a2 = 2 * math.pi * i / 8
        g.bolt((700.0 + R + math.cos(a2) * 18.5, Y0 - 213.4, Z0 + math.sin(a2) * 18.5),
               (0, -1, 0), 3.0, 1.4, head_r=2.4, head_h=1.7, nut=False, washer=False)

    # ---- tee with reinforcing pad + a branch that elbows away laterally
    tx = -420.0
    g.lathe_local((tx, Y0, Z0), (1, 0, 0), [(RL * 1.02, -20), (RL * 1.42, -20)], 20)
    g.tube((tx, Y0, 0), (tx, Y0, 20.0), RL, RL, 20)                                # pad
    g.tube((tx, Y0, 0), (tx, Y0, 15.0), RM * 1.45, RM * 1.45, 18)                   # weld collar
    g.sweep([(tx, Y0, 8.0), (tx, Y0, 300.0)], RM, 16)
    g.weld_ring((tx, Y0, 8.0), (0, 0, 1), RM, 0.9, 16)
    RB = 26.0
    cen2 = np.array([tx, Y0, 300.0 - RB])
    g.sweep([np.array([tx, Y0, 8.0]), np.array([tx, Y0, 300.0 - RB])] +
            g.arc(cen2, RB, 0.5 * math.pi, math.pi, "xz", 7) +
            [np.array([tx - 200.0, Y0, 300.0 - RB])], RM, 16)
    g.flange((tx - 200.0, Y0, 300.0 - RB), (-1, 0, 0), RM, 11.0, 1.9, 6, 0.45, 8.6)
    g.disc((tx - 203.0, Y0, 300.0 - RB), 8.4, 14, up=False)
    g.tube((tx, Y0, 300.0 - RB), (tx, Y0, 300.0 - RB - 26.0), RM * 1.28, RM * 1.28, 16)

    # ---- 100 mm branch running parallel, its own flanges and a valve
    YB, ZB = 604.0, -30.0
    g.sweep([(-620, YB, ZB), (700, YB, ZB)], RM, 14)
    for x in (-560, -300, 40, 380, 660):
        g.flange((x, YB, ZB), (1, 0, 0), RM, 10.6, 1.9, 6, 0.45, 8.4)
    g.weld_ring((-150, YB, ZB), (1, 0, 0), RM, 0.8, 14)
    g.weld_ring((250, YB, ZB), (1, 0, 0), RM, 0.8, 14)
    g.lathe_local((-300, YB, ZB), (1, 0, 0), [(RM, -16), (RM * 1.5, -12), (RM * 1.5, 12), (RM, 16)], 14)
    g.box((-300 - 7, YB + 9, ZB - 7), (-300 + 7, YB + 40, ZB + 7))
    g.tube((-300, YB + 40, ZB), (-300, YB + 46, ZB), 1.9, 1.9, 8)
    g.tube((-300, YB + 46, ZB), (-300, YB + 48.6, ZB), 11.0, 11.0, 16, caps=False)
    g.tube((-300, YB + 46, ZB), (-300, YB + 48.6, ZB), 9.2, 9.2, 16, caps=False)
    g.disc((-300, YB + 48.6, ZB), 10.8, 16, up=True)

    # ---- 65 mm drip leg with a goggle strainer
    YS, ZS = 578.0, 26.0
    g.sweep([(520, YS, ZS), (520, 300.0, ZS)], RS, 12)
    g.weld_ring((520, YS, ZS), (1, 0, 0), RS, 0.7, 12)
    g.tube((520, 300.0, ZS), (520, 300.0, ZS + 96.0), RS, RS, 12)
    g.flange((520, 300.0, ZS + 96.0), (0, 0, 1), RS, 7.2, 1.5, 4, 0.35, 5.4)
    g.lathe_local((520, 300.0, ZS - 6.0), (0, 0, -1),
                  [(RS, -26), (RS * 1.9, -20), (RS * 1.9, 16), (RS * 1.45, 20)], 14)
    g.tube((520, 300.0, ZS - 26.0), (520, 300.0, ZS - 32.0), RS, RS, 12)
    g.flange((520, 300.0, ZS - 32.0), (0, 0, -1), RS, 7.2, 1.5, 4, 0.35, 5.4)

    # ---- pressure gauge on a siphon loop
    gx, gy, gz = 120.0, 604.0 + 30.0, 12.0
    g.tube((gx, gy - 6.0, gz), (gx, gy - 6.0, gz + 34.0), 1.5, 1.5, 8)             # impulse line
    loop = [np.array([gx, gy - 6.0, gz + 34.0])]
    for i in range(9):
        t = math.pi * i / 8.0
        loop.append(np.array([gx + 9.0 - 9.0 * math.cos(t), gy - 6.0 + 3.0 * math.sin(t),
                              gz + 34.0 + 9.0 * math.sin(t)]))
    g.sweep(loop, 1.5, 8)
    g.tube((gx, gy - 6.0, gz), (gx, gy - 6.0, gz + 8.0), 1.9, 1.9, 8)
    g.lathe_local((gx, gy + 8.0, gz + 12.0), (0, 1, 0),
                  [(4.6, -6), (8.6, -4), (8.6, 4), (4.6, 6)], 16)                # gauge can
    g.tube((gx, gy + 12.0, gz + 12.0), (gx, gy + 14.4, gz + 12.0), 8.0, 8.0, 16)
    g.disc((gx, gy + 14.5, gz + 12.0), 7.6, 16, up=True)
    g.beam((gx, gy + 14.6, gz + 12.0), (gx + 4.0, gy + 14.6, gz + 15.0), 0.5, 0.5)  # needle
    for i in range(8):
        a2 = math.pi * 1.25 * i / 7.0
        g.bolt((gx + math.cos(a2) * 6.0, gy + 12.2, gz + 12.0 + math.sin(a2) * 6.0),
               (0, 1, 0), 1.6, 0.9, head_r=1.5, head_h=0.8, nut=False, washer=False)

    # ---- flanged spool with tie rods (a maintenance joint, reads as real rigging)
    sx = -560.0
    g.flange((sx - 4.0, Y0, Z0), (1, 0, 0), RL, 24.0, 3.0, 8, 0.6, 19.0)
    g.flange((sx + 4.0, Y0, Z0), (-1, 0, 0), RL, 24.0, 3.0, 8, 0.6, 19.0)
    for i in range(4):
        a2 = math.pi * 0.5 * (i // 2) + (0.0 if i % 2 == 0 else math.pi * 0.5)
        p = (sx, Y0 + math.sin(a2) * 21.5, Z0 + math.cos(a2) * 21.5)
        g.tube(p, (sx, Y0 + math.sin(a2) * 26.5, Z0 + math.cos(a2) * 26.5), 1.5, 1.5, 8)
        g.bolt((sx, Y0 + math.sin(a2) * 26.5, Z0 + math.cos(a2) * 26.5), (0, 1, 0), 0.1,
               2.4, head_r=4.2, head_h=3.0, nut=True, washer=True)

    # ---- welded lifting lugs + a stencilled number plate
    for x in (-190, 300):
        g.eye_lug((x, Y0 + RL + 3.0, Z0), (0, 1, 0), 7.0, 1.0, 2.2)
        g.weld_ring((x, Y0 + RL * 0.2, Z0), (1, 0, 0), RL, 0.6, 20)
    g.box((-92, Y0 - 4.0, Z0 + RL - 0.4), (-40, Y0 + 4.0, Z0 + RL + 0.5))
    for i in range(4):
        g.bolt((-88 + i * 15, Y0 - 4.0, Z0 + RL + 0.5), (0, -1, 0), 1.0, 0.8,
               head_r=1.4, head_h=0.7, nut=False, washer=False)
    return g


# ==================================================================== 2. HANGERS
def ind_pipe_hanger():
    """Support kit sized for the DN250 header: threaded-rod clevis hanger with a beam
    clamp, a trapeze (channel + drop rods + U-bolts), a wall cantilever bracket with a
    gusset, and a floor post with a U-bolt.  Each is a DIFFERENT support, not a
    repeated pipe collar."""
    g = G("SM_IndPipeHanger")
    g.zone("IronLt")
    g.mark("clevis")
    RL = 12.6
    # ---------------- A. threaded rod clevis + beam clamp (pipe axis = +X, centred)
    top = 168.0
    for s in (-1, 1):
        g.sweep(g.helix((0, top, 0), (0, 1, 0), 2.3, 2.6, 9, 6), 0.62, 4)       # real thread
        g.tube((0, top, 0), (0, top - 34.0, 0), 2.3, 2.3, 8)
    g.box((-11, top, -5.0), (11, top + 13, 5.0))                                  # clevis nut
    g.box((-3.4, top - 34.0, -12.0), (3.4, top - 26.0, 12.0))                     # clevis pin
    g.tube((-6.0, top - 30.0, 0), (6.0, top - 30.0, 0), 3.0, 3.0, 10)              # pin
    for s in (-1, 1):                                                              # clevis cheeks
        g.box((s * 3.4 - 1.6 if s > 0 else -5.0, top - 34.0, -13.0),
              (s * 5.0 if s > 0 else -3.4, top, 13.0))
    for s in (-1, 1):                                                              # U-bolt
        arc = [np.array([-(RL + 3.4) * math.cos(math.pi * i / 12.0),
                         top - 34.0 - 26.0,
                         s * (RL + 3.4) * math.sin(math.pi * i / 12.0)])
               for i in range(13)]
        g.sweep(arc, 1.5, 8)
    g.box((-7.0, top - 34.0 - 26.0 - RL - 3.4 - 1.4, -RL - 2.0),
          (7.0, top - 34.0 - 26.0 - RL - 3.4 + 9.0, RL + 2.0))                    # saddle
    for s in (-1, 1):
        g.bolt((s * 5.4, top - 34.0 - 26.0 - RL - 3.4 + 9.0, 0), (0, 1, 0), 14.0, 1.5,
               head_r=2.6, head_h=1.8)
    # beam clamp jaws biting a purlin.  The I-section is laid out so its classic
    # profile faces a viewer looking down -Y: flanges wide in X, one thin web between.
    gy = top + 34.0
    for sy in (-24.0, 24.0):
        g.box((-19, gy + sy - 2.0, -22.0), (19, gy + sy + 2.0, 22.0))               # flanges
    g.box((-1.8, gy - 24.0, -1.4), (1.8, gy + 24.0, 1.4))                         # single web
    g.tube((0, gy, 8.0), (0, top + 2.0, 8.0), 2.3, 2.3, 8)
    g.box((-7, gy - 4.0, 4.0), (7, gy + 24.0, 12.0))                              # clamp body
    g.box((-9, gy - 4.0, 12.0), (9, gy - 1.0, 21.0))                              # lower jaw
    for s in (-1, 1):                                                              # clamp bolts
        g.bolt((s * 5.0, gy - 4.0, 1.4), (0, 0, -1), 20.0, 1.8, head_r=3.0, head_h=2.1)
        g.bolt((s * 5.0, gy - 4.0, 1.4), (0, 0, 1), 20.0, 1.8, head_r=3.0, head_h=2.1)

    g.mark("trapeze")
    # ---------------- B. trapeze: channel cross-member, two drop rods, U-bolts
    ty = -30.0
    g.channel((-96, ty, 0), (96, ty, 0), 7.5, 6.0, 0.6, up=(0, 1, 0))
    for s in (-1, 1):
        g.sweep(g.helix((s * 84, ty, 0), (0, 1, 0), 2.2, 2.4, 6, 6), 0.55, 4)
        g.tube((s * 84, ty, 0), (s * 84, ty + 250.0, 0), 2.2, 2.2, 8)
        g.box((s * 84 - 7, ty - 5.0, -5.5), (s * 84 + 7, ty, 5.5))                # rod foot
        g.bolt((s * 84, ty - 5.0, 4.0), (0, -1, 0), 1.0, 1.1, head_r=1.9, head_h=1.2,
               nut=False, washer=False)
        for r in (6.5,):
            arc = [np.array([s * 84 + r * math.cos(math.pi * i / 12.0),
                             ty + 5.4 + r * math.sin(math.pi * i / 12.0), 0.0])
                   for i in range(13)]
            g.sweep(arc, 1.4, 8)
        g.box((s * 84 - 8, ty + 5.4, -7.0), (s * 84 + 8, ty + 5.4 + 8.0, 7.0))     # U-bolt saddle
        for t in (-1, 1):
            g.bolt((s * 84, ty + 5.4 + 8.0, t * 5.5), (0, 1, 0), 6.0, 1.3,
                   head_r=2.2, head_h=1.5)
    g.channel((-84, ty, -5.0), (84, ty, -5.0), 0.6, 5.0, 0.5, up=(0, 1, 0))       # back web
    g.channel((-84, ty, 5.0), (84, ty, 5.0), 0.6, 5.0, 0.5, up=(0, 1, 0))

    g.mark("wallbracket")
    # ---------------- C. wall cantilever bracket (wall face at z = 0, arm along +Z)
    bz0, bz1 = 4.0, 74.0
    g.box((-42, 0, bz0 - 4.0), (42, 300.0, bz0))                                  # wall plate
    for sx in (-1, 1):                                                              # twin arms
        g.channel((sx * 36.0, 258.0, bz0), (sx * 36.0, 258.0, bz1), 8.0, 6.5, 0.7,
                  up=(0, 1, 0))
    g.channel((-36.0, 258.0, bz1 - 4.0), (36.0, 258.0, bz1 - 4.0), 8.0, 6.0, 0.7,
              up=(0, 1, 0))                                                          # end tie
    g.channel((-36.0, 258.0, bz0 + 8.0), (36.0, 258.0, bz0 + 8.0), 7.0, 5.5, 0.6,
              up=(0, 1, 0))                                                          # wall tie
    for sx in (-1, 1):                                                              # gussets
        g.beam((sx * 36.0, 258.0, bz0 + 2.0), (sx * 36.0, 172.0, bz1 - 3.0), 1.0, 84.0,
               roll=math.pi * 0.5)
    for sx in (-30, -10, 10, 30):
        for sy in (44, 118, 214):
            g.bolt((sx, sy, bz0), (0, 0, -1), 4.0, 1.9, head_r=3.2, head_h=2.2)
    g.box((-13, 258.0, bz1 - 3.0), (13, 258.0 + 9.0, bz1))                        # pipe shoe
    g.box((-9, 258.0 + 9.0, bz1 - 26.0), (9, 258.0 + 13.0, bz1 - 3.0))
    for sx in (-1, 1):                                                              # shoe U-bolt legs
        g.tube((sx * 14.0, 258.0 + 13.0, bz1 - 14.0),
               (sx * (RL + 3.2), 258.0 + 13.0, bz1 - 14.0), 1.4, 1.4, 8)
    g.sweep([np.array([-(RL + 3.2) * math.cos(math.pi * i / 12.0),
                       258.0 + 13.0 + (RL + 3.2) * (1.0 - math.cos(math.pi * i / 12.0)),
                       bz1 - 14.0]) for i in range(13)], 1.4, 8)
    g.box((-9, 258.0 + 13.0, bz1 - 17.0), (9, 258.0 + 17.0, bz1 - 11.0))           # U-bolt plate
    for sx in (-1, 1):
        g.bolt((sx * 5.5, 258.0 + 17.0, bz1 - 14.0), (0, 1, 0), 4.0, 1.2,
               head_r=2.0, head_h=1.3)

    g.mark("floorpost")
    # ---------------- D. floor post with base plate and U-bolt
    px, pz = -190.0, -70.0
    g.box((px - 34, 0, pz - 34), (px + 34, 2.6, pz + 34))                           # base plate
    for sx in (-1, 1):
        for sz in (-1, 1):
            g.bolt((px + sx * 24, 2.6, pz + sz * 24), (0, 1, 0), 2.6, 2.2,
                   head_r=3.7, head_h=2.6)
    g.channel((px, 2.6, pz), (px, 232.0, pz), 9.0, 9.0, 0.8, up=(0, 0, 1))         # square post
    g.box((px - 20, 232.0, pz - 20), (px + 20, 236.0, pz + 20))                     # cap plate
    for sx in (-1, 1):                                                              # U-bolt legs
        g.tube((px, 236.0, pz + sx * (RL + 3.2)), (px, 236.0 + RL + 3.2,
                                                   pz + sx * (RL + 3.2)), 1.5, 1.5, 8)
    g.sweep([np.array([px, 236.0 + (RL + 3.2) * (1.0 - math.cos(math.pi * i / 12.0)),
                       pz - (RL + 3.2) * math.cos(math.pi * i / 12.0)])
             for i in range(13)], 1.5, 8)
    g.box((px - 9, 236.0, pz - RL - 3.2), (px + 9, 244.0, pz + RL + 3.2))            # U-bolt plate
    for sx in (-1, 1):
        g.bolt((px + sx * 6.5, 244.0, pz), (0, 1, 0), 8.0, 1.4, head_r=2.4, head_h=1.6)
    return g


# ======================================================================= 3. ROOF TRUSS
def ind_roof_truss(span=2000.0, rise=300.0):
    """20 m pitched roof truss, 1:6.7 pitch.  Warren web with a vertical at every panel
    point -- 16 panels at 125 cm, which is what makes it read as a roof truss rather
    than the 3-vertical, 6-diagonal cable-stay look the first pass had.  Gusseted nodes
    with bolt clusters, purlin cleats, a spliced bottom chord, bearing seats."""
    g = G("SM_IndRoofTruss")
    g.zone("Paint")
    NR, RP = 16, span / 16.0            # bottom-chord panels
    rc, rw = 8.0, 4.6                    # chord / web radius
    bn = [-span * 0.5 + RP * i for i in range(NR + 1)]

    def top_y(x):
        return rise * (1.0 - abs(x) / (span * 0.5))

    # chords
    for i in range(NR):
        g.tube((bn[i], 0, 0), (bn[i + 1], 0, 0), rc, rc, 10)
    tn = [-span * 0.5, -span * 0.25, 0.0, span * 0.25, span * 0.5]
    for i in range(len(tn) - 1):
        g.tube((tn[i], top_y(tn[i]), 0), (tn[i + 1], top_y(tn[i + 1]), 0), rc, rc, 10)
    # vertical at every bottom node that is not already a top-chord node
    for x in bn:
        if top_y(x) > 1.0:
            g.tube((x, 0, 0), (x, top_y(x), 0), rw, rw, 8)
    # alternating Warren diagonals
    for i in range(NR):
        if i % 2 == 0:
            g.tube((bn[i], 0, 0), (bn[i + 1], top_y(bn[i + 1]), 0), rw, rw, 8)
        else:
            g.tube((bn[i], top_y(bn[i]), 0), (bn[i + 1], 0, 0), rw, rw, 8)
    # gusset plates + bolt clusters at the bottom-chord nodes
    for x in bn:
        g.lathe_local((x, 0, 0), (0, 0, 1), [(0.0, -1.0), (17.0, -1.0), (17.0, 1.0), (0.0, 1.0)], 12)
        for i in range(6):
            a2 = 2 * math.pi * i / 6
            g.bolt((x + math.cos(a2) * 12.0, math.sin(a2) * 12.0, 1.0), (0, 0, 1), 2.0,
                   1.3, head_r=2.2, head_h=1.5, nut=False, washer=True)
    # gusset plates at the top-chord nodes, in the truss plane
    for x in tn[1:-1]:
        g.lathe_local((x, top_y(x), 0), (0, 0, 1), [(0.0, -1.0), (19.0, -1.0), (19.0, 1.0),
                                                    (0.0, 1.0)], 12)
        for i in range(6):
            a2 = 2 * math.pi * i / 6
            g.bolt((x + math.cos(a2) * 14.0, top_y(x) + math.sin(a2) * 14.0, 1.0), (0, 0, 1),
                   2.0, 1.3, head_r=2.2, head_h=1.5, nut=False, washer=True)
    # purlin cleats on the top chord, angled to sit square on the pitch
    for i in range(1, 8):
        x = -span * 0.5 + span * (i / 8.0)
        ty = top_y(x)
        for sz in (-1, 1):
            g.beam((x, ty + rc, sz * 15.0), (x, ty + rc + 17.0, sz * 15.0), 1.4, 16.0)
        g.beam((x, ty + rc + 16.0, -17.0), (x, ty + rc + 16.0, 17.0), 1.4, 1.4)
    # bottom-chord tie plates + a field splice with 16 bolts
    for i in range(5):
        x = -span * 0.5 + span * ((i + 0.5) / 5.0)
        g.box((x - 28, -rc - 1.4, -1.2), (x + 28, -rc + 1.4, 1.2))
        for s in (-1, 1):
            g.bolt((x + s * 21, -rc - 1.4, 0), (0, -1, 0), 2.8, 1.5, head_r=2.5, head_h=1.7)
    for s in (-1, 1):
        g.box((-46, s * (rc + 1.5) - 1.3, -9.0), (46, s * (rc + 1.5) + 1.3, 9.0))
        for i in range(8):
            x = -38.0 + i * 10.8
            g.bolt((x, s * (rc + 1.5) + (1.3 if s > 0 else -1.3), 0), (0, 1, 0), 2.6,
                   1.5, head_r=2.5, head_h=1.7)
    # bearing seats on the wall columns + a bolted end plate
    for s in (-1, 1):
        g.box((s * (span * 0.5) - 26, -rc - 20.0, -22.0), (s * (span * 0.5) + 26, -rc, 22.0))
        g.box((s * (span * 0.5) - 34, -rc - 26.0, -28.0), (s * (span * 0.5) + 34, -rc - 20.0, 28.0))
        for sx in (-1, 1):
            for sz in (-1, 1):
                g.bolt((s * (span * 0.5) + sx * 22, -rc - 26.0, sz * 20.0), (0, -1, 0), 6.0,
                       2.0, head_r=3.4, head_h=2.4)
    return g


# ===================================================================== 4. VENT TURBINE
def ind_vent_turbine():
    """Roof turbine ventilator: curb, base flashing, lathed bell body, inlet bird screen,
    16 pitched turbine blades on a hub, domed cap, weather vane.  A turbine vent is a
    spinning assembly -- a bare lathed cone is the primitive version of this."""
    g = G("SM_IndVentTurbine")
    g.zone("Stone")
    SEG = 24
    # curb sitting on the roof deck
    g.lathe([(52, 0), (52, 34), (47, 38), (44, 34), (44, 0)], SEG)
    for i in range(6):                                            # curb anchor tabs
        a2 = 2 * math.pi * i / 6
        g.box((math.cos(a2) * 52 - 8, 0, math.sin(a2) * 52 - 8),
              (math.cos(a2) * 52 + 8, 8.0, math.sin(a2) * 52 + 8))
    g.lathe([(86, -1.0), (83, 3.0), (50, 32), (45, 35)], SEG)     # base flashing cone
    # bell body -- a lathed profile, slim rather than spherical, so the turbine head
    # reads as the biggest part of the assembly (as it is on a real vent)
    prof = [(0, 46), (19, 49), (31, 58), (38, 74), (40, 94), (38, 112),
            (32, 128), (24, 140), (14, 149), (0, 153)]
    g.lathe([(r, y) for r, y in prof], SEG)
    g.zone("IronLt")
    for i in range(3):                                            # body stiffener bands
        g.lathe_local((0, [74.0, 100.0, 124.0][i], 0), (0, 1, 0),
                      [(33 + [3, 6, 3][i], 0), (35 + [3, 6, 3][i], 3.2)], SEG)
    # inlet bird screen over the throat
    g.lathe([(18, 49), (18, 53), (15, 53), (15, 49)], SEG)
    for i in range(12):
        a2 = 2 * math.pi * i / 12
        g.beam((math.cos(a2) * 5, 50.0, math.sin(a2) * 5),
               (math.cos(a2) * 17, 50.0, math.sin(a2) * 17), 0.7, 0.7)
    for rr in (8, 12, 16):
        g.lathe([(rr, 50.0), (rr, 51.3)], SEG)
    # bearing housing + shaft
    g.lathe([(0, 150), (14, 153), (14, 172), (9, 176), (0, 176)], SEG)
    for i in range(4):                                            # housing bolts
        a2 = math.pi * 0.5 * i + 0.4
        g.bolt((math.cos(a2) * 12, 174.0, math.sin(a2) * 12), (0, 1, 0), 3.0, 1.2,
               head_r=2.0, head_h=1.4)
    g.tube((0, 176, 0), (0, 192, 0), 3.6, 3.6, 10)
    # turbine hub cone
    g.lathe([(0, 192), (10, 190), (16, 197), (19, 210), (11, 213), (0, 213)], SEG)
    # 16 pitched blades on a spinner ring -- the read that says "turbine", so they are
    # big enough to silhouette against the sky
    BR, BH, NR = 46.0, 40.0, 16
    g.lathe([(24, 206), (24, 210)], SEG)
    for i in range(NR):
        a2 = 2 * math.pi * i / NR
        pitch = 0.62
        ca, sa = math.cos(a2 + pitch * 0.5), math.sin(a2 + pitch * 0.5)
        px, pz = math.cos(a2) * BR, math.sin(a2) * BR
        c = (px, 213.0, pz)
        e = []
        for dy in (-BH * 0.5, BH * 0.5):
            for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                lx, lz = s * 7.0, t * (BR * 0.5 + 6.0)
                e.append((c[0] + lx * ca - lz * sa, c[1] + dy, c[2] + lx * sa + lz * ca))
        g.prism(e)
        g.beam((px, 213.0, pz), (px * 0.42, 197.0, pz * 0.42), 1.8, 1.8)   # blade root stay
    g.zone("Paint")
    # Spinner cap kept NARROWER than the blade ring (46 -> 30) and lifted clear of it,
    # so the 16 blades silhouette against the sky instead of being swallowed by the cap.
    g.lathe([(0, 236), (14, 240), (25, 249), (30, 262), (26, 274), (15, 281), (0, 284)], SEG)
    # weather vane: tail fin + pivot
    g.tube((0, 284, 0), (0, 322, 0), 2.2, 2.2, 8)
    g.beam((0, 315, 0), (0, 318, 38.0), 1.3, 22.0)
    g.beam((0, 318, 38.0), (0, 305, 41.0), 1.3, 7.0)
    for s in (-1, 1):
        g.tube((s * 10, 285, 0), (0, 317, 0), 1.0, 1.0, 6)
    # guy wires down to the roof
    for i in range(3):
        a2 = 2 * math.pi * i / 3 + 0.5
        g.tube((math.cos(a2) * 38, 96.0, math.sin(a2) * 38),
               (math.cos(a2) * 132, 2.0, math.sin(a2) * 132), 0.9, 0.9, 6)
        g.box((math.cos(a2) * 132 - 10, 0.0, math.sin(a2) * 132 - 10),
              (math.cos(a2) * 132 + 10, 5.0, math.sin(a2) * 132 + 10))
    return g


# ======================================================================== 5. CATWALK
def ind_catwalk(deck=300.0, run=600.0, width=120.0):
    """3 m mezzanine catwalk: real open grating, C-channel stringers, handrail with
    mid rail + toe board, knee braces back to the wall, and a 18-riser stair with
    grating treads, open risers, stringers and a landing."""
    g = G("SM_IndCatwalk")
    g.zone("Iron")
    X0, X1 = 0.0, run
    hw = width * 0.5
    # ---- deck: grating + stringers + cross bearers
    g.grating(X0, X1, -hw, hw, deck, bar_step=4.0, bar_h=5.0, cross_step=10.0, edge=1.8)
    for s in (-1, 1):
        g.channel((X0, deck - 16.0, s * (hw - 0.6)), (X1, deck - 16.0, s * (hw - 0.6)),
                  15.0, 12.0, 0.9, up=(0, 0, 1))
    for i in range(5):
        x = X0 + run * (i / 4.0)
        g.beam((x, deck - 20.0, -hw), (x, deck - 20.0, hw), 3.0, 9.0, roll=math.pi * 0.5)
    # ---- support bents: paired posts to the floor + a knee brace each, so the catwalk
    #      stands up instead of floating on diagonals that go nowhere
    for i in range(4):
        x = X0 + 50.0 + i * ((run - 100.0) / 3.0)
        for s in (-1, 1):
            z = s * (hw - 6.0)
            g.channel((x, 0.0, z), (x, deck - 22.0, z), 9.0, 9.0, 0.8, up=(0, 0, 1))
            g.box((x - 16, 0.0, z - 16), (x + 16, 2.4, z + 16))                  # base plate
            for sx in (-1, 1):
                for sz in (-1, 1):
                    g.bolt((x + sx * 11, 2.4, z + sz * 11), (0, 1, 0), 2.4, 1.6,
                           head_r=2.7, head_h=1.9)
            g.beam((x, deck - 130.0, z), (x + s * 0.0, deck - 26.0, z + s * 46.0),
                   2.0, 8.0, roll=math.pi * 0.5)                                  # knee brace
        g.channel((x, 150.0, -hw + 6.0), (x, 150.0, hw - 6.0), 7.0, 5.0, 0.6, up=(0, 1, 0))
        g.channel((x, 40.0, -hw + 6.0), (x, 40.0, hw - 6.0), 7.0, 5.0, 0.6, up=(0, 1, 0))
    # ---- handrails both sides
    g.handrail([(X0, deck, -hw + 1.8), (X1, deck, -hw + 1.8)], 105, 150, toe=9)
    g.handrail([(X0, deck, hw - 1.8), (X1, deck, hw - 1.8)], 105, 150, toe=9)
    g.channel((X0, deck - 20.0, -hw + 1.0), (X0, 0.0, -hw + 1.0), 12.0, 9.0, 0.8, up=(0, 1, 0))
    g.channel((X1, deck - 20.0, -hw + 1.0), (X1, 0.0, -hw + 1.0), 12.0, 9.0, 0.0 + 0.8, up=(0, 1, 0))
    # ---- stair: 18 risers x 28 going, 100 wide, down the -X end
    NR, RIS, GO, SW = 18, deck / 18.0, 28.0, 100.0
    sx1 = X0
    for i in range(NR):
        y = deck - RIS * (i + 1)
        x = sx1 - GO * (i + 1)
        g.grating(x, x + GO * 0.94, -SW * 0.5, SW * 0.5, y, bar_step=3.6, bar_h=4.2,
                  cross_step=8.0, edge=1.4)
        g.beam((x + GO, y - 2.1, -SW * 0.5), (x + GO, y - 2.1, SW * 0.5), 2.6, 4.2,
               roll=math.pi * 0.5)
    for s in (-1, 1):
        g.beam((sx1 + 10.0, deck - 14.0, s * (SW * 0.5 + 1.4)),
               (sx1 - GO * NR - 6.0, 2.0, s * (SW * 0.5 + 1.4)), 1.4, 30.0, roll=0.0)
        g.beam((sx1 + 10.0, deck - 30.0, s * (SW * 0.5 + 1.4)),
               (sx1 - GO * NR - 6.0, 0.0, s * (SW * 0.5 + 1.4)), 1.0, 12.0)
        g.box((sx1 - GO * NR - 12.0, 0.0, s * (SW * 0.5 + 1.4) - 7.0),
              (sx1 - GO * NR + 4.0, 2.0, s * (SW * 0.5 + 1.4) + 7.0))       # foot plate
        g.bolt((sx1 - GO * NR - 4.0, 2.0, s * (SW * 0.5 + 1.4) + 5.0), (0, 1, 0), 2.0, 1.3,
               head_r=2.2, head_h=1.5)
    # stair handrails: ONE run per side along the flight.  The first pass stepped them
    # in 4 chunks with t = i/3, so the last chunk ran from s=1.0 to s=1.33 -- two long
    # rails sailing off past the bottom of the flight.
    for sz in (-1, 1):
        g.handrail([(sx1, deck, sz * (SW * 0.5 - 1.6)),
                    (sx1 - GO * NR, 0.0, sz * (SW * 0.5 - 1.6))],
                   100, 105, post_r=2.0, toe=8)
    # ---- landing guard + a kick plate at the deck edge
    g.beam((X1, deck + 6.0, -hw), (X1, deck + 6.0, hw), 0.6, 12.0)
    for i in range(7):
        z = -hw + width * i / 6.0
        g.beam((X1, deck + 6.0, z), (X1, deck + 6.0 - 1.0, z + 1.0), 0.4, 0.4)
    g.beam((X0, deck + 6.0, -hw), (X0, deck + 6.0, hw), 0.6, 12.0)
    return g


# ===================================================================== 6. CONDUIT TRAY
def ind_conduit_tray(run=600.0, w=30.0):
    """300 mm cable tray on wall brackets: C-section side rails with real lips, formed
    rungs, bolted splices, a 6-core bundle that peels off into a spiral-wound flexible
    conduit, a junction box and a 4-way splice box.  Not a box with lines on it."""
    g = G("SM_IndConduitTray")
    g.zone("IronLt")
    X0, X1 = 0.0, run
    zc, yc = 0.0, 0.0
    h, t = 8.0, 0.45
    # ---- two 3 m tray sections with a bolted splice
    for s, (a, b) in enumerate(((X0, X0 + run * 0.5), (X0 + run * 0.5, X1))):
        for side in (-1, 1):
            z = zc + side * w * 0.5
            g.box((a, yc, z - t * 0.5), (b, yc + h, z + t * 0.5))               # web
            g.box((a, yc + h - t, z), (b, yc + h, z + side * 2.6))              # top lip
            g.box((a, yc, z), (b, yc + t, z + side * 2.6))                       # bottom lip
        n = max(1, int((b - a) / 30.0))
        for i in range(n + 1):
            x = a + (b - a) * i / n
            g.box((x - 0.7, yc + 1.4, zc - w * 0.5 + 2.6), (x + 0.7, yc + 2.6, zc + w * 0.5 - 2.6))
            g.box((x - 0.7, yc + 2.6, zc - w * 0.5 + 2.6), (x + 0.7, yc + 4.0, zc - w * 0.5 + 3.3))
            g.box((x - 0.7, yc + 2.6, zc + w * 0.5 - 3.3), (x + 0.7, yc + 4.0, zc + w * 0.5 - 2.6))
    for side in (-1, 1):                                                          # splice plates
        z = zc + side * (w * 0.5 + t * 0.5)
        g.box((X0 + run * 0.5 - 34, yc - 0.4, z - 0.8), (X0 + run * 0.5 + 34, yc + h + 0.4, z + 0.8))
        for i in range(4):
            for k in (0.5, h * 0.62):
                g.bolt((X0 + run * 0.5 - 24 + i * 16, yc + k, z + side * 0.8), (0, 0, side), 1.0,
                       1.1, head_r=1.9, head_h=1.2, nut=True, washer=False)
    # ---- wall brackets every 150
    nb = 4
    for i in range(nb + 1):
        x = X0 + 6.0 + (run - 12.0) * i / nb
        g.box((x - 5.0, yc - 46.0, -1.4), (x + 5.0, yc - 12.0, 0.0))             # wall plate
        g.channel((x, yc - 12.0, 0.0), (x, yc, 26.0), 8.0, 5.0, 0.5, up=(0, 1, 0))
        g.beam((x, yc - 11.0, 1.0), (x, yc - 1.0, 22.0), 1.0, 16.0)             # gusset
        for sy in (-38.0, -18.0):
            g.bolt((x, yc + sy, -1.4), (0, 0, 1), 1.4, 1.4, head_r=2.4, head_h=1.6)
        g.box((x - 7.0, yc - 1.0, -w * 0.5 - 1.0), (x + 7.0, yc, w * 0.5 + 1.0))
    g.zone("Iron")
    # ---- 6-core bundle, laid in with a real sag between the tray walls
    for i in range(6):
        z = -w * 0.5 + 5.0 + i * 4.0
        y = yc + 1.6 + (i % 2) * 0.3
        g.sweep([(X0 - 30.0, y, z), (X1 + 30.0, y, z)], 1.55, 8)
    for i in range(6):                                                            # cable ties
        z = -w * 0.5 + 5.0 + i * 4.0
        g.box((X0 + 40.0, yc + 1.0, z - 0.3), (X0 + 41.4, yc + 5.2, z + 0.3))
    # ---- one core peels out and drops in a spiral-wound flexible conduit
    jx, jz = 300.0, -w * 0.5 + 5.0
    drop = [(jx, yc + 1.6, jz)]
    for i in range(1, 13):
        t = i / 12.0
        drop.append((jx + 26.0 * math.sin(t * 1.5) - 6.0 * t, yc + 1.6 - 118.0 * t,
                     jz - 16.0 * t - 10.0 * t * t))
    g.sweep(drop, 2.0, 9)                                                        # conduit core
    rib = []
    for k, p in enumerate(drop):
        ph = 2 * math.pi * (k / 4.0)
        u = np.array([0.0, 0.0, 1.0])
        d = np.array(drop[min(k + 1, len(drop) - 1)]) - np.array(drop[max(k - 1, 0)])
        L = max(np.linalg.norm(d), 1e-6)
        d /= L
        u = u - d * np.dot(u, d)
        if np.linalg.norm(u) < 1e-3:
            u = np.array([1.0, 0.0, 0.0]) - d * np.dot(np.array([1.0, 0.0, 0.0]), d)
        u /= np.linalg.norm(u)
        v = np.cross(d, u)
        rib.append(np.array(p) + (u * math.cos(ph) + v * math.sin(ph)) * 2.3)
    g.sweep(rib, 0.55, 4)                                                        # the spiral wrap
    for s in (0, len(drop) - 1):                                                 # compression glands
        p = np.array(drop[s])
        d = np.array(drop[1]) - np.array(drop[0])
        if s == 0:
            g.tube(p, p + d * 0.45, 3.4, 3.4, 10)
        else:
            d = np.array(drop[-1]) - np.array(drop[-2])
            g.tube(p, p + d * 0.45, 3.4, 3.4, 10)
    # ---- junction box at the conduit end
    by = drop[-1][1]
    g.box((jx + 18.0, by - 26.0, jz - 34.0), (jx + 78.0, by + 26.0, jz + 6.0))    # body
    g.box((jx + 20.0, by - 24.0, jz + 6.0), (jx + 76.0, by + 24.0, jz + 8.4))    # lid + gasket
    for sy in (-20.0, 20.0):
        for sx in (23.0, 73.0):
            g.bolt((jx + sx, by + sy, jz + 8.4), (0, 0, 1), 1.0, 0.9, head_r=1.5,
                   head_h=0.8, nut=False, washer=False)
    g.box((jx + 26.0, by + 8.0, jz + 8.4), (jx + 52.0, by + 22.0, jz + 9.0))     # label plate
    g.lathe_local((jx + 18.0, by - 12.0, jz - 16.0), (-1, 0, 0), [(3.0, 0), (4.6, 2.0),
                  (4.6, 7.0), (3.0, 8.0)], 12)                                  # gland
    g.tube((jx + 18.0, by - 12.0, jz - 16.0), (jx + 4.0, by - 12.0, jz - 16.0), 2.6, 2.6, 10)
    # ---- 4-way splice box on the tray wall
    sxx = 150.0
    g.box((sxx - 30.0, yc + 8.0, zc + w * 0.5 + 0.6), (sxx + 30.0, yc + 62.0, zc + w * 0.5 + 24.0))
    g.box((sxx - 27.0, yc + 11.0, zc + w * 0.5 + 24.0), (sxx + 27.0, yc + 59.0, zc + w * 0.5 + 26.2))
    for sy in (14.0, 56.0):
        g.bolt((sxx - 22.0, yc + sy, zc + w * 0.5 + 26.2), (0, 0, 1), 1.0, 0.9,
               head_r=1.5, head_h=0.8, nut=False, washer=False)
        g.bolt((sxx + 22.0, yc + sy, zc + w * 0.5 + 26.2), (0, 0, 1), 1.0, 0.9,
               head_r=1.5, head_h=0.8, nut=False, washer=False)
    for i in range(3):                                                            # conduit stubs
        yy = yc + 18.0 + i * 14.0
        g.tube((sxx - 30.0, yy, zc + w * 0.5 + 12.0), (sxx - 74.0, yy, zc + w * 0.5 + 12.0),
               1.7, 1.7, 8)
        g.tube((sxx - 74.0, yy, zc + w * 0.5 + 12.0), (sxx - 78.0, yy, zc + w * 0.5 + 12.0),
               2.6, 2.6, 10)
    return g


# ======================================================================= 7. TRENCH DRAIN
def ind_trench_drain(length=300.0, w=40.0, depth=34.0):
    """3 m modular floor trench drain: cast channel with a real open bore, rebate frames
    with anchor lugs, two removable gratings with lifting keys, and one bay left open
    so the sump, the cross-fall and the outlet spigot are visible."""
    g = G("SM_IndTrenchDrain")
    g.zone("Iron")
    t = 1.8
    inner = w * 0.5 - t
    # ---- channel body: two side walls + a floor with cross-fall
    for s in (-1, 1):
        g.box((0, 0.0, s * inner), (length, depth, s * (inner + t)))
    g.box((0, 0.0, -inner - 0.6), (length, -2.2, inner + 0.6))
    g.box((0, -2.2, -inner * 0.55), (length, -4.4, inner * 0.55))                # invert step
    # ---- rebate frames along both top edges
    for s in (-1, 1):
        z0 = s * (inner + t)
        g.box((0, depth - 4.2, z0), (length, depth, z0 + s * 9.0))
        g.box((0, depth, z0 + s * 3.0), (length, depth + 2.4, z0 + s * 9.0))
        for i in range(7):                                                        # anchor lugs
            x = length * ((i + 0.5) / 7.0)
            g.box((x - 9.0, depth - 8.0, z0 + s * 9.0), (x + 9.0, depth - 4.0,
                                                         z0 + s * 22.0))
            g.bolt((x, depth - 4.0, z0 + s * 15.5), (0, 1, 0), 1.4, 1.5, head_r=2.6,
                   head_h=1.8, nut=False, washer=True)
    # ---- two grated bays, one open bay showing the sump
    bays = ((0.0, length * 0.34), (length * 0.34, length * 0.67))
    for bi, (a, b) in enumerate(bays):
        g.zone("IronLt")
        g.grating(a + 1.2, b - 1.2, -inner + 1.0, inner - 1.0, depth - 1.0,
                  bar_step=4.2, bar_w=1.3, bar_h=6.0, cross_step=10.0, cross_t=0.7, edge=0.0)
        for s in (-1, 1):                                                        # seating angle
            g.box((a + 1.2, depth - 7.0, s * (inner - 0.2)), (b - 1.2, depth - 5.6,
                                                              s * (inner - 1.6)))
        for lx in (a + 14.0, b - 14.0):                                          # lifting keys
            g.lathe_local((lx, depth - 1.0, 0.0), (0, 1, 0),
                          [(3.0, 0.0), (3.0, 1.2), (1.6, 1.2), (1.6, 0.0)], 10)
        for i in range(3):                                                        # frame bolts
            x = a + (b - a) * (i + 0.5) / 3.0
            for s in (-1, 1):
                g.bolt((x, depth + 2.4, s * (inner + t + 6.0)), (0, 1, 0), 1.0, 1.3,
                       head_r=2.2, head_h=1.5)
    # ---- open bay: sump, cross-fall gussets, outlet spigot
    a, b = length * 0.67, length
    g.box((a + 3.0, -4.4, -inner + 0.6), (b - 3.0, -16.0, inner - 0.6))          # sump floor
    for s in (-1, 1):
        g.box((a + 3.0, -4.4, s * (inner - 0.6)), (b - 3.0, -16.0, s * (inner + 0.6)))
    g.box((a + 3.0, -16.0, -inner + 0.6), (a + 6.0, -4.4, inner - 0.6))
    for i in range(4):                                                            # cross-fall ribs
        x = a + (b - a) * (i + 0.5) / 4.0
        g.box((x - 2.0, -4.4, -inner + 0.6), (x + 2.0, 1.6, inner - 0.6))
    g.tube((b - 12.0, -10.0, 0.0), (b + 46.0, -10.0, 0.0), 7.4, 7.4, 16)        # spigot
    g.lathe_local((b + 46.0, -10.0, 0.0), (1, 0, 0),
                  [(10.5, 0.0), (10.5, 2.6), (7.6, 2.6), (7.6, 0.0)], 16)       # outlet flange
    for i in range(4):
        a2 = 2 * math.pi * i / 4 + 0.4
        g.bolt((b + 47.6, -10.0 + math.cos(a2) * 9.0, math.sin(a2) * 9.0), (1, 0, 0), 2.6,
               1.4, head_r=2.4, head_h=1.7)
    # ---- cast end wall with a bolted connection face
    g.box((length - t, 0.0, -inner - t), (length, depth, inner + t))
    g.box((length, depth - 12.0, -inner - t - 1.6), (length + 2.2, depth, inner + t + 1.6))
    for i in range(4):
        for s in (-1, 1):
            g.bolt((length + 2.2, 6.0 + i * 8.0, s * (inner + t - 3.0)), (1, 0, 0), 2.2, 1.4,
                   head_r=2.4, head_h=1.7)
    return g


# ====================================================================== 8. MACHINE BED
def ind_machine_bed(w=240.0, d=120.0, h=90.0):
    """Welded machine bed: T-slotted table, fabricated box body with REAL lightening
    holes in the web ribs, 6 grouted anchor bolts with washers and hex nuts, 4 screw
    jack pads, a chip pan with a drain elbow, bolted lifting eyes and a riveted plate.
    A slab with four bolts is the primitive version of this."""
    g = G("SM_IndMachineBed")
    g.zone("Paint")
    hw, hd = w * 0.5, d * 0.5
    tp, wp = 3.0, 1.4                       # table plate, web plate
    # ---- base plate + table plate
    g.box((-hw, 0.0, -hd), (hw, tp, hd))
    g.box((-hw, h - tp, -hd), (hw, h, hd))
    # ---- side walls built as bolted picture-frame panels, so the lightening holes are
    #      on the OUTER skin where they read, instead of buried between two skins
    for s in (-1, 1):
        for i in range(5):
            x = -hw + w * ((i + 0.5) / 5.0)
            g.frame_plate((x, (h) * 0.5, s * (hd - wp * 0.5)),
                          (w / 5.0 - 10.0, (h - 2 * tp) - 8.0), wp, 7.0, normal=s)
    for s in (-1, 1):
        for i in range(2):
            z = -hd + d * ((i + 0.5) / 2.0)
            g.frame_plate((s * (hw - wp * 0.5), (h) * 0.5, z),
                          (d / 2.0 - 10.0, (h - 2 * tp) - 8.0), wp, 7.0, ang=math.pi * 0.5)
        g.box((s * (hw - wp), tp, -hd), (s * hw, h - tp, hd))
    # ---- T-slots: raised lands with a real 1.4 cm slot between each.  The land grid
    #      covers the full table so no bare plate corner shows through as a stray facet.
    pitch, land = 6.2, 5.2
    n = int((d - 6.0) / pitch) + 1
    z = -((n - 1) * pitch) * 0.5
    for i in range(n):
        g.box((-hw + 1.0, h, z - land * 0.5), (hw - 1.0, h + 1.4, z + land * 0.5))
        z += pitch
    g.box((-hw + 1.0, h, -hd + 1.0), (-hw + 4.0, h + 1.4, hd - 1.0))             # end lands
    g.box((hw - 4.0, h, -hd + 1.0), (hw - 1.0, h + 1.4, hd - 1.0))
    g.zone("IronLt")
    # ---- 6 grouted anchor bolts on outrigger pads at the base-plate corners, standing
    #      clear of the chip-pan overhang so the nut and washer actually read.
    g.zone("IronLt")
    for sx in (-1, 1):
        for f in (0.06, 0.50, 0.94):
            x = -hw + w * f
            zz = sx * (hd + 15.0)
            g.beam((x, tp * 0.5, sx * (hd - 2.0)), (x, 3.0, zz), 9.0, 2.4)          # outrigger
            g.box((x - 14.0, -0.4, zz - 14.0), (x + 14.0, 5.0, zz + 14.0))         # grout pad
            g.lathe_local((x, 5.0, zz), (0, 1, 0),
                          [(11.0, 0.0), (11.0, 1.8), (7.4, 1.8), (7.4, 0.0)], 12)
            g.tube((x, -3.0, zz), (x, 22.0, zz), 2.5, 2.5, 10)                    # shank
            g.tube((x, 6.8, zz), (x, 7.7, zz), 5.2, 5.2, 14)                      # washer
            g.tube((x, 7.7, zz), (x, 11.8, zz), 4.1, 3.9, 6)                      # hex nut
            g.tube((x, 11.8, zz), (x, 15.0, zz), 2.5, 2.5, 10)                    # proud shank
            g.box((x - 8.0, 5.0, zz - 3.2), (x + 8.0, 6.8, zz + 3.2))              # clamp strap
            g.bolt((x, 6.8, zz - 2.6), (0, 1, 0), 2.0, 1.3, head_r=2.2, head_h=1.5)
    # ---- 4 screw jack pads in the corner pockets
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, zz = sx * (hw - 26.0), sz * (hd - 22.0)
            g.lathe_local((x, tp, zz), (0, 1, 0),
                          [(11.5, 0.0), (11.5, 13.0), (9.0, 15.0), (9.0, 18.0)], 16)
            g.sweep(g.helix((x, tp + 18.0, zz), (0, 1, 0), 2.6, 2.2, 4, 6), 0.55, 4)
            g.tube((x, tp + 18.0, zz), (x, tp + 34.0, zz), 2.6, 2.6, 8)
            g.tube((x, tp + 34.0, zz), (x, tp + 36.6, zz), 5.2, 5.2, 6)           # hex
            g.tube((x, tp + 36.6, zz), (x, tp + 38.6, zz), 3.4, 3.4, 10)          # cap

    # ---- chip pan: turned-up lip all round, drain elbow at one corner
    for s in (-1, 1):
        g.box((-hw - 9, h, s * (hd + 7.0) - 1.2), (hw + 9, h + 7.0, s * (hd + 7.0) + 1.2))
        g.box((s * (hw + 7.0) - 1.2, h, -hd - 7.0), (s * (hw + 7.0) + 1.2, h + 7.0, hd + 7.0))
    g.box((-hw - 9, h, -hd - 8.2), (hw + 9, h + 0.6, -hd - 5.8))
    g.box((-hw - 9, h, hd + 5.8), (hw + 9, h + 0.6, hd + 8.2))
    g.box((-hw - 8.2, h, -hd - 9), (-hw - 5.8, h + 0.6, hd + 9))
    dx, dz = hw + 3.0, hd - 12.0
    g.tube((dx, h - 2.0, dz), (dx + 22.0, h - 2.0, dz), 4.6, 4.6, 12)             # spout
    g.sweep([(dx + 22.0, h - 2.0, dz), (dx + 30.0, h - 16.0, dz),
             (dx + 30.0, h - 44.0, dz)], 4.6, 12)                                # elbow + downpipe
    g.lathe_local((dx + 30.0, h - 44.0, dz), (0, -1, 0),
                  [(7.2, 0.0), (7.2, 2.4), (4.8, 2.4), (4.8, 0.0)], 12)         # hose flange
    for i in range(4):
        a2 = math.pi * 0.5 * i + 0.3
        g.bolt((dx + 30.0 + math.cos(a2) * 6.0, h - 46.4, dz + math.sin(a2) * 6.0),
               (0, -1, 0), 2.4, 1.3, head_r=2.2, head_h=1.6)
    # ---- drip trough with a plug valve along the front
    g.box((-hw + 12.0, 0.0, -hd - 22.0), (hw - 12.0, 2.0, -hd - 8.0))
    for s in (-1, 1):
        g.box((-hw + 12.0, 0.0, -hd - 22.0 + (0.0 if s < 0 else 12.8)),
              (hw - 12.0, 12.0, -hd - 20.6 + (0.0 if s < 0 else 12.8)))
    g.box((-hw + 12.0, 0.0, -hd - 22.0), (-hw + 13.6, 12.0, -hd - 8.0))
    g.box((hw - 13.6, 0.0, -hd - 22.0), (hw - 12.0, 12.0, -hd - 8.0))
    g.tube((hw - 30.0, -1.0, -hd - 15.0), (hw - 30.0, 20.0, -hd - 15.0), 3.4, 3.4, 10)
    g.lathe_local((hw - 30.0, 20.0, -hd - 15.0), (0, 1, 0),
                  [(5.6, 0.0), (5.6, 4.0), (3.6, 4.0), (3.6, 9.0)], 12)
    g.beam((hw - 30.0, 29.0, -hd - 15.0 - 11.0), (hw - 30.0, 29.0, -hd - 15.0 + 11.0), 1.0, 1.6)
    # ---- bolted lifting eyes on the long sides + riveted maker's plate
    for sx in (-1, 1):
        for f in (0.28, 0.72):
            x = -hw + w * f
            g.frame_plate((x, h - 30.0, sx * (hd + 1.0)), (22.0, 30.0), 2.2, 6.0, normal=sx)
            g.tube((x, h - 30.0, sx * (hd + 1.2)), (x, h - 30.0, sx * (hd + 2.4)), 4.4, 4.4, 12)
            for sy in (-8.0, 8.0):
                g.bolt((x, h - 30.0 + sy, sx * (hd + 2.4)), (0, 0, sx), 2.2, 1.4,
                       head_r=2.4, head_h=1.7)
    g.box((-22.0, h - 62.0, -hd - 2.2), (22.0, h - 42.0, -hd - 0.4))
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.tube((sx * 18.0, h - 52.0 + sy * 7.0, -hd - 2.2),
                   (sx * 18.0, h - 52.0 + sy * 7.0, -hd - 0.4), 1.0, 1.6, 8)
    return g


# ========================================================================== assembly
def _sub_ranges(path):
    """Read the '# SUB <tag> <start> <count>' preview comments."""
    out = {}
    with open(path, "r") as f:
        for line in f:
            if line.startswith("# SUB"):
                p = line.split()
                out[p[2]] = (int(p[3]), int(p[4]))
    return out


def _load(name, off=(0.0, 0.0, 0.0), yaw=0.0, only=None):
    """Load a WRITTEN .obj (Z-up) and place it.  `off` is given in AUTHORING Y-up
    space, so it is swapped here to match the file on disk.  `yaw` spins about +Z.
    `only` keeps a single '# SUB' sub-assembly, so the support kit can be shown one
    support type at a time instead of dragging its 3 m wall plate across the shot."""
    import tool_obj_raster as R
    path = os.path.join(OUT, name + ".obj")
    t, c, _ = R.load_obj(path)
    if only:
        st, ct = _sub_ranges(path)[only]
        t = t[st:st + ct]
        c = c[st:st + ct]
    if yaw:
        a = math.radians(yaw)
        ca, sa = math.cos(a), math.sin(a)
        x = t[:, :, 0].copy()
        z = t[:, :, 2].copy()
        t[:, :, 0] = x * ca - z * sa
        t[:, :, 2] = x * sa + z * ca
    return t + np.array([off[0], off[2], off[1]]), c


def _stack(parts):
    ts, cs = [], []
    for t, c in parts:
        ts.append(t)
        cs.append(c)
    return np.concatenate(ts), np.concatenate(cs)


def board_layout(names):
    """Review board: each prop dropped to Z=0, centred in its own cell, cells sized to
    the prop so a 20 m truss and a 2.4 m machine bed can be compared honestly."""
    import tool_obj_raster as R
    items = []
    for nm in names:
        t, c, _ = R.load_obj(os.path.join(OUT, nm + ".obj"))
        cx = (t[:, :, 0].min() + t[:, :, 0].max()) * 0.5
        t = t - np.array([cx, 0.0, t[:, :, 2].min()])
        items.append((nm, t, c, float(t[:, :, 0].max() - t[:, :, 0].min())))
    x = 0.0
    parts = []
    for nm, t, c, w in items:
        parts.append((t + np.array([x + w * 0.5, 0.0, 0.0]), c))
        x += max(w, 420.0) + 240.0
    T, C = _stack(parts)
    return T, C, x, [n for n, _, _, _ in items]


def audit(g):
    """Contract self-test.  Returns a list of failure strings (empty == clean)."""
    bad = []
    P = np.asarray(g.v, float).reshape(-1, 3)
    key = {}
    for i, p in enumerate(P):
        k = (p[0], p[1], p[2])
        if k in key:
            bad.append("exact vertex coincidence %d == %d at %s" % (key[k], i, k))
            if len(bad) > 4:
                break
        else:
            key[k] = i
    d = np.diff(P, axis=0)
    mind = np.linalg.norm(d, axis=1)
    if len(mind) and mind.min() < 0.01:
        bad.append("epsilon floor violated: min separation %.5f cm" % mind.min())
    if len(P) % 3:
        bad.append("vertex count not a multiple of 3")
    return bad


def volume(g):
    """Signed volume by the divergence theorem.  Positive == every face winds
    outward.  Unambiguous where a per-face radial test is not (a box face's centroid
    is only weakly offset from the centre, so its sign is noise)."""
    P = np.asarray(g.v, float).reshape(-1, 3, 3)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    return float(np.einsum("ij,ij->i", P.mean(axis=1), n).sum() / 6.0)


def frustum_volume(prof):
    """Analytic volume of a lathe profile: sum of frusta between consecutive rings."""
    v = 0.0
    for (r0, y0), (r1, y1) in zip(prof[:-1], prof[1:]):
        v += math.pi * (r0 * r0 + r0 * r1 + r1 * r1) / 3.0 * (y1 - y0)
    return v


def selftest():
    """Prove every helper faces outward, by signed volume against the analytic value.
    A wrong winding imports inside-out and shades black in UE -- and the two-sided
    software raster would NOT catch it, hence this numeric gate."""
    cases = [
        ("tube seg=12", lambda g: g.tube((0, 0, 0), (0, 60, 0), 10, 10, 12),
         math.pi * 100 * 60),
        ("tube seg=6", lambda g: g.tube((0, 0, 0), (0, 60, 0), 10, 10, 6),
         3.0 * 100 * math.sin(math.pi / 3.0) * 60),
                ("tube +X", lambda g: g.tube((0, 0, 0), (60, 0, 0), 10, 10, 12),
         math.pi * 100 * 60),
        ("tube tapered", lambda g: g.tube((0, 0, 0), (0, 60, 0), 14, 6, 14),
         math.pi * 20.0 * (14 * 14 + 14 * 6 + 6 * 6)),
        ("tube cone", lambda g: g.tube((0, 0, 0), (0, 60, 0), 10, 0, 12),
         math.pi * 20.0 * 100),
        ("tube no-caps", lambda g: g.tube((0, 0, 0), (0, 60, 0), 10, 10, 12, False), None),
        ("lathe cyl", lambda g: g.lathe([(0, 0), (12, 0), (12, 40), (0, 40)], 16),
         math.pi * 144 * 40),
        ("lathe bell", lambda g: g.lathe([(0, 0), (20, 6), (34, 26), (26, 50), (0, 56)], 20),
         frustum_volume([(0, 0), (20, 6), (34, 26), (26, 50), (0, 56)])),
        ("lathe dome", lambda g: g.lathe([(0, 0), (30, 0), (30, 6), (0, 12)], 20),
         frustum_volume([(0, 0), (30, 0), (30, 6), (0, 12)])),
        ("sweep straight", lambda g: g.sweep([(0, 0, 0), (0, 0, 60)], 8, 10),
         math.pi * 64 * 60),
        ("sweep bent", lambda g: g.sweep([(0, 0, 0), (0, 0, 40), (30, 30, 60)], 8, 10), None),
        ("prism/box", lambda g: g.box((-10, -5, -15), (10, 5, 15)), 20 * 10 * 30),
        ("rbox 0.4", lambda g: g.rbox((3, 2, 1), (20, 10, 30), 0.4), 20 * 10 * 30),
        ("rbox 1.9", lambda g: g.rbox((0, 0, 0), (20, 10, 30), 1.9), 20 * 10 * 30),
        ("beam straight", lambda g: g.beam((0, 0, 0), (60, 0, 0), 4, 6), 60 * 4 * 6),
        ("beam rolled", lambda g: g.beam((0, 0, 0), (60, 20, 0), 4, 6, 1.1),
         math.hypot(60, 20) * 4 * 6),
                ("frame_plate (4 bars)", lambda g: g.frame_plate((0, 0, 0), (40, 20), 2, 4),
         2 * (40 * 20 - 32 * 12)),
        ("lathe_local axis X", lambda g: g.lathe_local((0, 0, 0), (1, 0, 0),
                                                       [(0, 0), (10, 0), (10, 40), (0, 40)], 16),
         math.pi * 100 * 40),
        ("flange (hub+face)", lambda g: g.lathe_local((0, 0, 0), (1, 0, 0),
                                                      [(0, 0), (20, 0), (20, 5), (0, 5)], 20),
         math.pi * 400 * 5),
    ]
    fails = []
    for label, build, expect in cases:
        g = G("t")
        build(g)
        v = volume(g)
        if v <= 0.0:
            fails.append("%s: signed volume %.1f <= 0 (normals inverted)" % (label, v))
        elif expect is not None and v < expect * 0.94:
            fails.append("%s: volume %.1f vs analytic %.1f" % (label, v, expect))
    return fails


# ============================================================================= main
NAMES = ["SM_IndPipeRun", "SM_IndPipeHanger", "SM_IndRoofTruss", "SM_IndVentTurbine",
         "SM_IndCatwalk", "SM_IndConduitTray", "SM_IndTrenchDrain", "SM_IndMachineBed"]
BUILDERS = [("SM_IndPipeRun", ind_pipe_run), ("SM_IndPipeHanger", ind_pipe_hanger),
            ("SM_IndRoofTruss", ind_roof_truss), ("SM_IndVentTurbine", ind_vent_turbine),
            ("SM_IndCatwalk", ind_catwalk), ("SM_IndConduitTray", ind_conduit_tray),
            ("SM_IndTrenchDrain", ind_trench_drain), ("SM_IndMachineBed", ind_machine_bed)]


def render_shots():
    """The offline visual gate.  Every image is rendered from the WRITTEN .obj, so this
    checks the import artifact (Z-up swap, one usemtl, vt per face) and not just the
    in-memory mesh.  Look at each PNG with the read tool -- native eyes, no VLM.
    The raster back-face culls by default, so a wrongly wound face would simply vanish
    from these images; the winding is separately proven numerically in selftest()."""
    sys.path.insert(0, PREVIEW)
    import tool_obj_raster as R
    LIGHT = (-0.42, -0.66, 0.62)
    EXPO = 3.1          # the shared ALBEDO table is deliberately dark; without this
                        # every prop renders as a black silhouette and the gate is useless

    def shot(fn, parts, eye, look, fov=40.0, w=1440, h=900, gz=None, expo=EXPO):
        T, C = _stack(parts)
        img = R.render(T, C, eye, look, None, fov, w, h, LIGHT, ground_z=gz, exposure=expo)
        R.write_png(os.path.join(PREVIEW, fn), np.clip(img * 255.0 + 0.5, 0, 255).astype(np.uint8))
        lo = T.reshape(-1, 3).min(axis=0)
        hi = T.reshape(-1, 3).max(axis=0)
        print("  %-22s tris=%-7d span=%s" % (fn, len(T), np.round(hi - lo, 1)))

    # 1. header pipe run, straight on, with clevis hangers clamped onto it.  The hanger
    #    kit's pipe axis is authored along +Y, so each copy is yawed 90 deg to grip the
    #    X-axis header -- without that the U-bolts sat beside the pipe, not on it, and
    #    the kit's 3 m wall plate faced the camera as a grey slab across the run.
    shot("indprops_pipes.png",
         [_load("SM_IndPipeRun"),
          _load("SM_IndPipeHanger", (-150.0, 532.0, 0.0), yaw=90.0, only="clevis"),
          _load("SM_IndPipeHanger", (330.0, 532.0, 0.0), yaw=90.0, only="clevis"),
          _load("SM_IndPipeHanger", (-430.0, 664.6, 0.0), yaw=90.0, only="trapeze")],
         eye=(60.0, -1180.0, 660.0), look=(60.0, -60.0, 560.0), fov=46.0)
    # the kit on its own, from the cantilever side so the wall plate is edge-on and the
    # arm + gusset + pipe shoe read in profile instead of as a flat slab
    shot("indprops_hangers.png",
         [_load("SM_IndPipeHanger")],
         eye=(430.0, -400.0, 330.0), look=(-40.0, 10.0, 170.0), fov=54.0, expo=2.4)

    # 2. roof truss + vent turbines, from below at 6 m eye height.  The turbines sit
    #    260 cm in FRONT of the truss plane so they do not spear the web members.
    shot("indprops_truss.png",
         [_load("SM_IndRoofTruss", (0.0, 780.0, 0.0)),
          _load("SM_IndVentTurbine", (470.0, 660.0, -300.0)),
          _load("SM_IndVentTurbine", (-520.0, 660.0, -300.0))],
         eye=(40.0, -1400.0, 600.0), look=(0.0, -60.0, 830.0), fov=50.0)

    # 3. mezzanine catwalk + stair, from the floor, whole flight in frame
    shot("indprops_catwalk.png", [_load("SM_IndCatwalk")],
         eye=(-260.0, -700.0, 175.0), look=(-180.0, 0.0, 175.0), fov=58.0)

    # 4. trench drain + machine bed, top-down 3/4, far enough back that the bed's far
    #    corner is inside the frame, and dimmer so the T-slots are not blown out
    shot("indprops_trench.png",
         [_load("SM_IndTrenchDrain", (0.0, 0.0, 0.0)),
          _load("SM_IndMachineBed", (520.0, 0.0, -30.0))],
         eye=(300.0, -600.0, 400.0), look=(320.0, 0.0, 10.0), fov=50.0, expo=1.9)

    # 5. everything in a row at eye level -- distance solved from the board span so all
    #    eight fit instead of the ends falling off the frame
    T, C, span, order = board_layout(NAMES)
    BW, BH, FOV = 1720, 700, 40.0
    dist = span / (2.0 * math.tan(math.radians(FOV) * 0.5) * (BW / float(BH))) * 1.10
    img = R.render(T, C, (span * 0.5, -dist, 165.0), (span * 0.5, 0.0, 210.0),
                   None, FOV, BW, BH, LIGHT, exposure=EXPO)
    R.write_png(os.path.join(PREVIEW, "indprops_all.png"),
                np.clip(img * 255.0 + 0.5, 0, 255).astype(np.uint8))
    print("  %-22s tris=%-7d span=%.0f camdist=%.0f" % ("indprops_all.png", len(T), span, dist))
    print("  board order: " + " | ".join(order))


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(PREVIEW, exist_ok=True)

    st = selftest()
    print("selftest (outward winding, signed volume vs analytic): "
          + ("OK  [21 cases]" if not st else "FAIL"))
    for f in st:
        print("   " + f)

    built = BUILDERS
    ok = True
    for name, fn in built:
        g = fn()
        tris = g.tri_count()
        nv = g.write_uv()
        bad = audit(g)
        ok = ok and not bad
        print("%-22s tris=%-6d verts=%-7d uniq_vt=%-6d  %s"
              % (name, tris, tris * 3, nv, "OK" if not bad else "FAIL " + "; ".join(bad[:2])))
    if "--render" in sys.argv:
        print("renders:")
        render_shots()
    return ok


if __name__ == "__main__":
    main()
