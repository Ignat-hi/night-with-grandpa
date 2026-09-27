"""Author the two Park hero props that were standing in as /Engine/BasicShapes/Cylinder.

SM_Gazebo   -> an octagonal pavilion: plinth, 8 columns, railing, hipped roof, finial.
SM_Carousel -> the carousel from CS_INTRO shot 2: deck, centre column, scalloped canopy,
               6 radial arms, 6 horses on brass poles.

Flat-shaded on purpose: every triangle carries an explicit face normal, so there is no
vertex-normal welding hazard and no chance of a silently smooth-shaded mess. Emits
multi-material groups via usemtl so the import produces several real material slots.

Right-handed, Y up, metres, origin at the footprint centre on the deck plane.
"""
import os
import numpy as np

OUT = os.path.dirname(os.path.abspath(__file__))


class Mesh:
    def __init__(self):
        self.v = []          # flat vertex list
        self.uv = []         # flat uv list, 2 per vertex, always in lockstep with v
        self.groups = []     # (material_name, [triples of vertex indices])

    def _emit(self, pts, mat):
        a, b, c = (np.asarray(p, float) for p in pts)
        n = np.cross(b - a, c - a)
        ln = np.linalg.norm(n)
        if ln < 1e-12:
            return
        n = n / ln
        # Planar UV at 1 UV unit == 1 m. These meshes are authored in METRES
        # (actor scale carries them to cm), so positions are already the right
        # scale and the factor is 1.0, unlike gen_factory.py which authors in cm.
        # Without `vt` the importer forces Max(1, NumUVs) channels that all stay at
        # (0,0); a constant UV0 is what makes MikkTSpace emit degenerate tangent
        # bases and near-zero binormals, and those faces shade black.
        k = int(np.argmax(np.abs(n)))
        i, j = (x for x in range(3) if x != k)
        start = len(self.v) // 3
        for p in (a, b, c):
            self.v.extend(p)
            self.uv.extend((float(p[i]), float(p[j])))
        self.groups.append((mat, list(range(start, len(self.v) // 3))))

    def tri(self, a, b, c, mat):
        a, b, c = (np.asarray(p, float) for p in (a, b, c))
        if np.linalg.norm(np.cross(b - a, c - a)) < 1e-12:
            return
        self._emit([a, b, c], mat)
        # every triangle gets its own vertices, so re-tag just these 3
        self.groups[-1] = (mat, self.groups[-1][1])

    def quad(self, a, b, c, d, mat):
        self.tri(a, b, c, mat)
        self.tri(a, c, d, mat)

    def tube(self, p0, p1, r0, r1, seg=16, mat="Metal", caps=True):
        p0 = np.asarray(p0, float)
        p1 = np.asarray(p1, float)
        ax = p1 - p0
        L = np.linalg.norm(ax)
        if L < 1e-9:
            return
        ax = ax / L
        tmp = np.array([0.0, 0.0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(ax, tmp)
        u /= np.linalg.norm(u)
        v = np.cross(ax, u)
        ring0, ring1 = [], []
        for i in range(seg):
            t = 2 * np.pi * i / seg
            d = u * np.cos(t) + v * np.sin(t)
            ring0.append(p0 + d * r0)
            ring1.append(p1 + d * r1)
        for i in range(seg):
            j = (i + 1) % seg
            if r1 < 1e-9:
                self.tri(ring0[i], ring0[j], p1, mat)
            else:
                self.quad(ring0[i], ring0[j], ring1[j], ring1[i], mat)
        if caps and r1 > 1e-9:
            self.tri(p1, ring1[0], ring1[1], mat)
            for i in range(1, seg - 1):
                self.tri(p1, ring1[i], ring1[i + 1], mat)
        if caps and r0 > 1e-9:
            self.tri(p0, ring0[1], ring0[0], mat)
            for i in range(1, seg - 1):
                self.tri(p0, ring0[i], ring0[i + 1], mat)

    def disc(self, centre, r, seg, mat, up=True):
        """Horizontal disc. The ring ALWAYS lies in the radial plane; `up` only
        flips the winding (which way the fan faces). Building the ring in Y here
        was the original bug: it made every 'downward' soffit a vertical fan."""
        c = np.asarray(centre, float)
        a0 = np.array([1.0, 0.0, 0.0])
        a1 = np.array([0.0, 0.0, 1.0])
        ring = [c + (a0 * np.cos(2 * np.pi * i / seg) + a1 * np.sin(2 * np.pi * i / seg)) * r
                for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            if up:
                self.tri(c, ring[j], ring[i], mat)
            else:
                self.tri(c, ring[i], ring[j], mat)

    def ring_band(self, centre, r, height, seg, mat, outward=True):
        """Vertical cylinder wall (no caps)."""
        c = np.asarray(centre, float)
        lo = [c + np.array([r * np.cos(2 * np.pi * i / seg), 0.0, r * np.sin(2 * np.pi * i / seg)])
              for i in range(seg)]
        hi = [p + np.array([0.0, height, 0.0]) for p in lo]
        for i in range(seg):
            j = (i + 1) % seg
            if outward:
                self.quad(lo[i], lo[j], hi[j], hi[i], mat)
            else:
                self.quad(lo[j], lo[i], hi[i], hi[j], mat)

    def box(self, lo, hi, mat):
        """Axis-aligned box from lo to hi (authoring space, Y up)."""
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        f = [(0, 3, 2), (0, 2, 1),   # -Z
             (4, 5, 6), (4, 6, 7),   # +Z
             (0, 1, 5), (0, 5, 4),   # -Y
             (2, 3, 7), (2, 7, 6),   # +Y
             (1, 2, 6), (1, 6, 5),   # +X
             (3, 0, 4), (3, 4, 7)]   # -X
        for a, b, c in f:
            self.tri(np.array(v[a], float), np.array(v[b], float), np.array(v[c], float), mat)

    def write(self, path, name, single_material="Prop"):
        # ONE usemtl group only. UE's OBJ importer is hardwired to the legacy
        # FbxFactory (.fbx/.obj only) and handles a single group faithfully.
        #
        # Axis contract, measured with a 10/20/30 asymmetric probe: the importer
        # maps OBJ (x,y,z) -> UE (x, -y, z). Y comes back NEGATED, X and Z pass
        # through. UE's up axis is Z, so the file is written Z-up: authoring space
        # (x, y_up, z_radial) is emitted as (x, z_radial, y_up). After import the
        # height lands on UE +Z and the prop stands with no actor rotation.
        #
        # SMOOTHING -- why "s 1" and not "s off".  FFbxImporter::CheckSmoothingInfo
        # (FbxMainImport.cpp:3250) warns when the mesh's layer 0 has no eSmoothing
        # element.  The FBX SDK's OBJ reader does build that element, but only for a
        # NON-ZERO group value (CreateFbxMeshFromObjMesh: bAnySmoothing |= v != 0),
        # and "s off" parses to 0.  A non-zero group cannot smooth anything here --
        # no vertex is shared between faces, and the static-mesh build never reads
        # the EdgeHardnesses attribute the smoothing layer feeds.
        lines = ["# authored by gen_props.py - replaces /Engine/BasicShapes/Cylinder",
                 "# Z-up on purpose: importer maps (x,y,z)->(x,-y,z), UE up is Z.",
                 "# NOTE: single usemtl group on purpose.",
                 "# EVERY face carries 3 real vt so the importer gets a non-degenerate",
                 "# UV0 and MikkTSpace does not produce degenerate tangent bases.",
                 "# 's 1' so the FBX reader builds the smoothing layer (see write()).",
                 "o " + name]
        for k in range(0, len(self.v), 3):
            x, y_up, z_rad = self.v[k], self.v[k + 1], self.v[k + 2]
            lines.append("v %.4f %.4f %.4f" % (x, z_rad, y_up))
        for k in range(0, len(self.uv), 2):
            lines.append("vt %.5f %.5f" % (self.uv[k], self.uv[k + 1]))
        lines.append("usemtl " + single_material)
        lines.append("s 1")
        for k in range(0, len(self.v) // 3, 3):
            lines.append("f %d/%d %d/%d %d/%d" % (k + 1, k + 1, k + 2, k + 2, k + 3, k + 3))
        with open(path, "w") as f:
            f.write("\n".join(lines) + "\n")
        return len(self.v) // 3, len(self.v) // 9


def gazebo():
    m = Mesh()
    N = 8
    R = 3.2                      # column circle radius
    plinth = 3.75
    # plinth: two stacked octagons so it reads as a base course, not a disc
    m.disc((0, 0.0, 0), plinth, N, "Stone", up=True)
    m.ring_band((0, 0.0, 0), plinth, 0.22, N, "Stone")
    m.disc((0, 0.22, 0), plinth, N, "Stone", up=True)
    m.ring_band((0, 0.22, 0), R + 0.30, 0.16, N, "Stone")
    m.disc((0, 0.38, 0), R + 0.30, N, "Stone", up=True)

    deck = 0.38
    col_top = 2.85
    for i in range(N):
        t = 2 * np.pi * i / N + np.pi / N
        x, z = R * np.cos(t), R * np.sin(t)
        m.tube((x, deck, z), (x, col_top, z), 0.14, 0.11, 12, "Stone")
        # capital
        m.tube((x, col_top, z), (x, col_top + 0.14, z), 0.17, 0.20, 12, "Trim")

    # railing between columns: top rail, bottom rail, balusters
    for lvl, rr in ((1.05, 0.035), (deck + 0.42, 0.045)):
        for i in range(N):
            t0 = 2 * np.pi * i / N + np.pi / N
            t1 = 2 * np.pi * (i + 1) / N + np.pi / N
            a = np.array([R * np.cos(t0), lvl, R * np.sin(t0)])
            b = np.array([R * np.cos(t1), lvl, R * np.sin(t1)])
            m.tube(a, b, rr, rr, 8, "Metal")
    for i in range(N):
        t0 = 2 * np.pi * i / N + np.pi / N
        t1 = 2 * np.pi * (i + 1) / N + np.pi / N
        for k in range(1, 5):
            f = k / 5.0
            t = t0 + (t1 - t0) * f
            x, z = R * np.cos(t), R * np.sin(t)
            m.tube((x, deck + 0.05, z), (x, 1.05, z), 0.022, 0.022, 6, "Metal")

    # hipped roof: octagonal eave band, then a cone to a finial
    eave_r = R + 0.75
    eave_y = col_top + 0.14
    m.disc((0, eave_y, 0), eave_r, N, "Roof", up=False)      # soffit
    m.ring_band((0, eave_y, 0), eave_r, 0.10, N, "Trim")
    apex = eave_y + 1.55
    m.tube((0, eave_y + 0.10, 0), (0, apex, 0), eave_r, 0.06, N, "Roof", caps=False)
    m.tube((0, apex, 0), (0, apex + 0.34, 0), 0.07, 0.03, 8, "Trim")
    m.tube((0, apex + 0.34, 0), (0, apex + 0.52, 0), 0.10, 0.0, 8, "Trim")
    return m


def carousel():
    m = Mesh()
    N = 24
    deck_y = 0.34
    # base + deck
    m.disc((0, 0.0, 0), 3.55, N, "Stone", up=True)
    m.ring_band((0, 0.0, 0), 3.55, 0.20, N, "Stone")
    m.disc((0, 0.20, 0), 3.55, N, "Stone", up=True)
    m.disc((0, 0.20, 0), 3.25, N, "Wood", up=True)
    m.ring_band((0, deck_y, 0), 3.25, 0.14, N, "Trim")
    m.disc((0, deck_y + 0.14, 0), 3.25, N, "Wood", up=True)

    col_top = 3.55
    m.tube((0, deck_y + 0.14, 0), (0, col_top, 0), 0.34, 0.30, 16, "Trim")

    # canopy: fascia ring, scalloped valance, cone
    eave_r, eave_y = 3.70, col_top
    m.ring_band((0, eave_y, 0), eave_r, 0.12, N, "Trim")
    m.disc((0, eave_y + 0.12, 0), eave_r, N, "Roof", up=False)
    apex = eave_y + 1.45
    m.tube((0, eave_y + 0.12, 0), (0, apex, 0), eave_r, 0.05, N, "Roof", caps=False)
    m.tube((0, apex, 0), (0, apex + 0.40, 0), 0.06, 0.02, 8, "Trim")
    # scalloped valance: small lobes hanging off the fascia
    for i in range(N * 2):
        t = 2 * np.pi * i / (N * 2)
        x, z = eave_r * math_cos(t), eave_r * math_sin(t)
        m.tube((x, eave_y - 0.16, z), (x, eave_y + 0.02, z), 0.17, 0.13, 8, "Trim")

    H = 6
    for h in range(H):
        t = 2 * np.pi * h / H
        ca, sa = math_cos(t), math_sin(t)
        px, pz = 2.35 * ca, 2.35 * sa
        # radial arm
        m.tube((0.30 * ca, eave_y - 0.18, 0.30 * sa), (3.05 * ca, eave_y - 0.18, 3.05 * sa),
               0.055, 0.045, 8, "Trim")
        # brass pole
        m.tube((px, deck_y + 0.14, pz), (px, eave_y - 0.30, pz), 0.040, 0.040, 10, "Brass")
        # rings
        for ry in (1.05, eave_y - 0.34):
            m.tube((px, ry - 0.035, pz), (px, ry + 0.035, pz), 0.085, 0.085, 10, "Brass")
        horse(m, px, 1.42, pz, ca, sa)

    return m


def math_cos(t):
    return float(np.cos(t))


def math_sin(t):
    return float(np.sin(t))


def horse(m, cx, cy, cz, ca, sa):
    """One stylised carousel horse, facing outward along (ca,sa)."""
    def P(u, up, w):
        return np.array([cx + u * ca - w * sa, cy + up, cz + u * sa + w * ca])

    # body: tapered tube along the facing axis
    m.tube(P(-0.50, 0.00, 0.0), P(0.44, 0.02, 0.0), 0.20, 0.17, 12, "Horse")
    m.tube(P(-0.50, 0.00, 0.0), P(-0.30, 0.30, 0.0), 0.15, 0.16, 10, "Horse")   # rump
    m.tube(P(-0.52, 0.06, 0.0), P(-0.78, -0.30, 0.0), 0.07, 0.03, 8, "Horse")   # tail
    # neck + head
    m.tube(P(0.40, 0.06, 0.0), P(0.60, 0.52, 0.0), 0.115, 0.085, 10, "Horse")
    m.tube(P(0.60, 0.52, 0.0), P(0.86, 0.60, 0.0), 0.085, 0.055, 10, "Horse")
    m.tube(P(0.86, 0.60, 0.0), P(0.99, 0.50, 0.0), 0.055, 0.035, 8, "Horse")    # muzzle
    for sgn in (1, -1):                                                          # ears
        m.tube(P(0.63, 0.62, 0.055 * sgn), P(0.60, 0.72, 0.055 * sgn), 0.022, 0.008, 6, "Horse")
    # legs: front pair reaching, back pair trailing (gallop pose)
    for sgn in (1, -1):
        w = 0.11 * sgn
        m.tube(P(0.30, -0.10, w), P(0.52, -0.62, w * 1.05), 0.055, 0.042, 8, "Horse")
        m.tube(P(0.52, -0.62, w * 1.05), P(0.60, -1.00, w * 1.05), 0.042, 0.030, 8, "Horse")
        m.tube(P(-0.34, -0.10, w), P(-0.56, -0.58, w * 1.05), 0.060, 0.045, 8, "Horse")
        m.tube(P(-0.56, -0.58, w * 1.05), P(-0.74, -0.92, w * 1.05), 0.045, 0.030, 8, "Horse")
    # saddle
    m.tube(P(-0.10, 0.20, 0.0), P(0.16, 0.20, 0.0), 0.21, 0.21, 12, "Trim")


def park_wall(seg_len=8.0):
    """One 8 m run of Soviet park perimeter: masonry base + piers + iron railing.

    Authored centred on the origin, running along +X, base at Y=0. Instances are
    rotated per side when placed, so the geometry itself stays a straight run.
    """
    m = Mesh()
    h = seg_len / 2.0
    th = 0.25          # half thickness of the masonry base
    wall_h = 1.15      # masonry height
    # base course, slightly battered
    m.box((-h, 0.0, -th), (h, wall_h, th), "Stone")
    # coping cap, overhanging
    m.box((-h, wall_h, -th - 0.06), (h, wall_h + 0.10, th + 0.06), "Stone")
    # end piers
    for sx in (-h + 0.30, h - 0.30):
        m.box((sx - 0.30, 0.0, -0.34), (sx + 0.30, wall_h + 0.42, 0.34), "Stone")
        m.box((sx - 0.36, wall_h + 0.42, -0.40), (sx + 0.36, wall_h + 0.54, 0.40), "Stone")
    # iron railing between the piers
    rail_lo, rail_hi = wall_h + 0.10, wall_h + 1.05
    m.box((-h + 0.6, rail_hi - 0.07, -0.05), (h - 0.6, rail_hi, 0.05), "Metal")
    m.box((-h + 0.6, rail_lo, -0.04), (h - 0.6, rail_lo + 0.06, 0.04), "Metal")
    n = int((seg_len - 1.2) / 0.22)
    for i in range(n + 1):
        x = -h + 0.6 + (seg_len - 1.2) * (i / max(n, 1))
        m.box((x - 0.022, rail_lo, -0.022), (x + 0.022, rail_hi, 0.022), "Metal")
    return m


if __name__ == "__main__":
    import sys
    jobs = [("SM_Gazebo", gazebo), ("SM_Carousel", carousel),
            ("SM_ParkWall", park_wall)]
    for name, fn in jobs:
        mesh = fn()
        groups = sorted({g[0] for g in mesh.groups})
        v, t = mesh.write(os.path.join(OUT, name + ".obj"), name)
        print("%-14s verts=%-6d tris=%-6d authored_groups=%s (collapsed to 1 on purpose)"
              % (name, v, t, ",".join(groups)))
