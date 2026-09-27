"""Factory interior/exterior meshes to replace /Engine/BasicShapes in L_FactoryNight.

UNIT CONTRACT (measured, not assumed): the OBJ importer treats 1 file unit as 1 UE unit
= 1 centimetre, so  world_cm = file_span * actor_scale.  Everything here is therefore
authored in CENTIMETRES and placed with actor scale 1.  (The park ground is the
exception: it is authored in metres and relies on a x120 actor scale.)

All meshes are Z-up on write (authoring space is Y-up; write() swaps components 1<->2
on both positions and normals) and emit a single usemtl group.
"""
import os
import numpy as np

OUT = os.path.dirname(os.path.abspath(__file__))


UV_SCALE = 0.01          # 1 UV unit == 1 m, and the meshes are authored in cm


def _planar_uvs(a, b, c, n):
    """Project a triangle's three corners onto the plane facing away from n.

    Without this the OBJ carries no `vt` at all, and the importer forces
    Max(1, NumUVs) UV channels that all stay at (0,0) -- a constant UV0, which is
    exactly what makes MikkTSpace emit degenerate tangent bases and near-zero
    binormals, and what shades those faces black.
    """
    k = int(np.argmax(np.abs(n)))
    i, j = (x for x in range(3) if x != k)
    return [(p[i] * UV_SCALE, p[j] * UV_SCALE) for p in (a, b, c)]


class Mesh:
    def __init__(self):
        self.v = []
        self.uv = []

    def _push(self, p, uv):
        self.v.extend((float(p[0]), float(p[1]), float(p[2])))
        self.uv.extend((float(uv[0]), float(uv[1])))

    def tri(self, a, b, c):
        a, b, c = (np.asarray(a, float), np.asarray(b, float), np.asarray(c, float))
        n = np.cross(b - a, c - a)
        ln = np.linalg.norm(n)
        if ln < 1e-12:
            return
        n /= ln
        for p, uv in zip((a, b, c), _planar_uvs(a, b, c, n)):
            self._push(p, uv)

    def quad(self, a, b, c, d):
        self.tri(a, b, c)
        self.tri(a, c, d)

    def box(self, lo, hi):
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for f in [(0, 3, 2), (0, 2, 1), (4, 5, 6), (4, 6, 7),
                  (0, 1, 5), (0, 5, 4), (2, 3, 7), (2, 7, 6),
                  (1, 2, 6), (1, 6, 5), (3, 0, 4), (3, 4, 7)]:
            self.tri(v[f[0]], v[f[1]], v[f[2]])

    def tube(self, p0, p1, r0, r1, seg=12, caps=True):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        ax = p1 - p0
        L = np.linalg.norm(ax)
        if L < 1e-9:
            return
        ax /= L
        tmp = np.array([0.0, 0.0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(ax, tmp); u /= np.linalg.norm(u)
        v = np.cross(ax, u)
        r0v, r1v = [], []
        for i in range(seg):
            t = 2 * np.pi * i / seg
            d = u * np.cos(t) + v * np.sin(t)
            r0v.append(p0 + d * r0)
            r1v.append(p1 + d * r1)
        for i in range(seg):
            j = (i + 1) % seg
            if r1 < 1e-9:
                self.tri(r0v[i], r0v[j], p1)
            else:
                self.quad(r0v[i], r0v[j], r1v[j], r1v[i])
        if caps and r1 > 1e-9:
            self._cap(p1, r1v, +ax)
        if caps and r0 > 1e-9:
            self._cap(p0, r0v, -ax)

    def _cap(self, c, ring, outward):
        """Fan-triangulate a cap, covering the FULL ring and winding consistently.

        The old version iterated range(1, seg-1), silently dropping the first and
        last wedge of every cap, and relied on the fan's own winding -- whose sign
        is sin(t) and therefore flips past 180 degrees, so half of each cap faced
        inward. Both faults are invisible in the OBJ and shade as black shards.
        """
        ring = [np.asarray(p, float) for p in ring]
        # Newell's method: the ring's own plane normal, independent of the fan.
        n = np.zeros(3)
        for i in range(len(ring)):
            n += np.cross(ring[i], ring[(i + 1) % len(ring)])
        ln = np.linalg.norm(n)
        if ln < 1e-12:
            return
        if np.dot(n / ln, outward) < 0:
            ring = ring[::-1]
        for i in range(len(ring)):
            self.tri(c, ring[i], ring[(i + 1) % len(ring)])

    def disc(self, c, r, seg, up=True):
        c = np.asarray(c, float)
        a0, a1 = np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0])
        ring = [c + (a0 * np.cos(2 * np.pi * i / seg) + a1 * np.sin(2 * np.pi * i / seg)) * r
                for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            self.tri(c, ring[j], ring[i]) if up else self.tri(c, ring[i], ring[j])

    def write(self, path, name):
        # SMOOTHING -- why "s 1" and not "s off".
        # UE's import warning comes from FFbxImporter::CheckSmoothingInfo
        # (FbxMainImport.cpp:3250), which fires when FbxMesh layer 0 has no
        # eSmoothing element. That element is not an FBX-only concept: the FBX SDK's
        # OBJ reader (fbxsdk::FbxReaderObj, in libfbxsdk.dll) parses the "s" statement
        # and creates it -- but only when the parsed group value is NON-ZERO
        # (CreateFbxMeshFromObjMesh: bAnySmoothing |= value != 0, then
        # "if (bAnySmoothing)" gates FbxLayerElementSmoothing::Create). "s off"
        # parses to 0, so it leaves the layer absent and the warning standing.
        # A non-zero group cannot smooth anything here: no vertex is shared between
        # faces, and UE's only consumer of the smoothing layer is the EdgeHardnesses
        # attribute, which the static-mesh build never reads.
        L = ["# factory props - replaces /Engine/BasicShapes (Cube/Cylinder/Plane)",
             "# authored in CENTIMETRES; world_cm = file_span * actor_scale",
             "# Z-up on write (positions and normals both swap components 1<->2)",
             "# one usemtl group; EVERY face carries 3 real vt so the importer gets a",
             "# non-degenerate UV0 and MikkTSpace does not produce degenerate tangents",
             "# 's 1' silences the FBX 'no smoothing group information' import warning:",
             "# see the SMOOTHING note on write() for why it is 1 and not 's off'",
             "o " + name]
        for k in range(0, len(self.v), 3):
            x, y_up, z_rad = self.v[k], self.v[k + 1], self.v[k + 2]
            L.append("v %.3f %.3f %.3f" % (x, z_rad, y_up))
        for k in range(0, len(self.uv), 2):
            L.append("vt %.5f %.5f" % (self.uv[k], self.uv[k + 1]))
        L.append("usemtl GN_Factory")
        L.append("s 1")
        for k in range(0, len(self.v) // 3, 3):
            L.append("f %d/%d %d/%d %d/%d" % (k + 1, k + 1, k + 2, k + 2, k + 3, k + 3))
        text = "\n".join(L) + "\n"
        with open(path, "w") as f:
            f.write(text)
        self.audit(path, text)
        return len(self.v) // 9

    @staticmethod
    def audit(path, text):
        """Fail loudly on anything that will bite in the importer.

        The weld hazard is a TRIANGLE whose own three positions collapse -- the
        importer welds by position, so that is what becomes a degenerate tri and a
        zero-area basis for MikkTSpace. The same position appearing in two different
        faces is harmless and expected on a continuous grid.
        """
        nv, nvt, nf, mtl = 0, 0, 0, 0
        sm = []
        verts, faces = [], []
        for line in text.splitlines():
            if line.startswith("v "):
                verts.append(tuple(round(float(x), 4) for x in line[2:].split()))
                nv += 1
            elif line.startswith("vt "):
                nvt += 1
            elif line.startswith("usemtl"):
                mtl += 1
            elif line.startswith("s "):
                sm.append(line[2:].split()[0])
            elif line.startswith("f "):
                toks = line[2:].split()
                idx = [int(t.split("/")[0]) for t in toks]
                assert len(idx) == 3 and len(set(idx)) == 3, "degenerate index triple in %s" % path
                assert all(t.split("/")[1] for t in toks), "face without vt in %s" % path
                faces.append(idx)
                nf += 1
        a = np.asarray(verts, float)
        degenerate = 0
        for f in faces:                       # OBJ indices are 1-based
            t = a[[i - 1 for i in f]]
            if len({tuple(r) for r in t}) < 3 or np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) < 1e-9:
                degenerate += 1
        assert mtl == 1, "%s must carry exactly one usemtl, found %d" % (path, mtl)
        assert nvt == nv == nf * 3, "%s: v=%d vt=%d f=%d (expected vt==v==3f)" % (path, nv, nvt, nf)
        # one group, and it must be non-zero or the SDK builds no smoothing layer
        # and UE's CheckSmoothingInfo warns again
        assert sm == ["1"], "%s: expected exactly one 's 1', found %r" % (path, sm)
        name = path.rsplit("\\", 1)[-1]
        print("  audit %-22s v=%-6d vt=%-6d f=%-5d degen=%d" % (name, nv, nvt, nf, degenerate))
        if degenerate:
            raise SystemExit("degenerate triangles in %s: %d" % (name, degenerate))


def _relief(x, y):
    return (1.6 * np.sin(x * 0.0042) * np.cos(y * 0.0037)
            + 0.9 * np.sin(x * 0.011 + 1.3) * np.cos(y * 0.0095)
            - 2.2 * np.exp(-(x * x + y * y) / 9.0e7))   # settled centre


def factory_floor():
    """120 m x 120 m slab, worn concrete with shallow relief.

    The grid is built from the two coordinate vectors directly. Building it through
    np.meshgrid and indexing X[i+1, j] does NOT step in x -- meshgrid makes X[i,j]
    come from xs[j] -- so every quad used to be a degenerate sliver with two of its
    four corners on the same point.
    """
    m = Mesh()
    S, N = 12000.0, 48           # cm
    h = S / 2.0
    us = np.linspace(-h, h, N + 1)   # x
    vs = np.linspace(-h, h, N + 1)   # y

    def P(i, j):
        return (us[j], vs[i], _relief(us[j], vs[i]))

    for i in range(N):
        for j in range(N):
            m.quad(P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1))
    return m


def factory_wall(seg=12000.0, height=900.0, thick=40.0):
    """One full-length 120 m x 9 m industrial perimeter wall.

    A single long mesh rather than modular panels: the factory is 120 m across, so
    panels would need 10 per side (40 actors) for no benefit. Pilasters, plinth,
    string course, window band and coping repeat along the run.

    Every applied detail is offset by a small per-index EPS so that no two boxes ever
    share an EXACT vertex position. The OBJ importer welds by position, and coincident
    vertices across intersecting faces get merged into long degenerate triangles --
    that produced a dense field of black shards over the whole wall.
    """
    m = Mesh()
    h = seg / 2.0
    t = thick / 2.0
    E = 0.37   # per-element epsilon, large enough to defeat positional welding

    m.box((-h, 0.0, -t), (h, height * 0.60, t))                        # main panel
    m.box((-h + E, 0.0, -t - 8), (h - E, 55.0, t + 8 + E))            # plinth
    m.box((-h + 2 * E, height * 0.60, -t - 6), (h - 2 * E, height * 0.68, t + 6 + 2 * E))
    m.box((-h + 3 * E, height * 0.68, -t - 10), (h - 3 * E, height, t + 10 + 3 * E))
    n_pil = 11
    for i in range(n_pil):                                              # pilasters
        x = -h + seg * ((i + 0.5) / n_pil)
        e = E * (10 + i)
        m.box((x - 34 + e, 0.0 + e, t + e), (x + 34 + e, height * 0.68 - e, t + 11 + e))
    n_win = 20
    for i in range(n_win):                                              # window mullions
        x = -h + seg * ((i + 0.5) / n_win)
        e = E * (40 + i)
        m.box((x - 9 + e, height * 0.72 + e, t + e), (x + 9 + e, height * 0.95 - e, t + 5 + e))
    return m


def factory_column(height=800.0, radius=40.0):
    """Steel column: base plate, shaft, capital, plus a collar band."""
    m = Mesh()
    m.box((-radius * 1.7, 0.0, -radius * 1.7), (radius * 1.7, 22.0, radius * 1.7))
    m.tube((0, 22, 0), (0, height - 30, 0), radius, radius * 0.88, 16)
    for k in (0.30, 0.62):                                          # collars
        y = height * k
        m.tube((0, y, 0), (0, y + 16, 0), radius * 1.18, radius * 1.18, 16, caps=False)
    m.box((-radius * 1.6, height - 30, -radius * 1.6), (radius * 1.6, height, radius * 1.6))
    return m


def factory_machine(w=400.0, d=200.0, h=300.0):
    """Machine block: body, control panel, pipe run, exhaust stack, guard rail."""
    m = Mesh()
    hw, hd = w / 2.0, d / 2.0
    m.box((-hw, 0.0, -hd), (hw, h * 0.62, hd))                      # body
    m.box((-hw * 0.8, h * 0.62, -hd * 0.7), (hw * 0.45, h * 0.86, hd * 0.7))  # housing
    m.box((hw * 0.45, h * 0.34, -hd * 0.5), (hw * 0.72, h * 0.66, hd * 0.5))  # control panel
    m.tube((hw * 0.58, h * 0.44, 0), (hw * 0.58, h * 0.52, 0), 7, 7, 10)      # dial
    m.tube((-hw * 0.55, h * 0.86, 0), (-hw * 0.55, h * 1.12, 0), 22, 22, 12)  # exhaust
    m.tube((-hw * 0.55, h * 1.12, 0), (-hw * 0.55, h * 1.18, 0), 30, 26, 12)
    for sy in (-1, 1):                                               # pipe run
        m.tube((-hw, h * 0.20, sy * hd * 0.6), (hw, h * 0.20, sy * hd * 0.6), 11, 11, 10)
    m.box((-hw, h * 0.62, -hd - 8), (hw, h * 0.66, -hd + 2))        # guard rail
    for x in (-hw * 0.7, 0.0, hw * 0.7):
        m.tube((x, 0, -hd - 4), (x, h * 0.62, -hd - 4), 5, 5, 8)
    return m


def factory_shelf(w=800.0, d=200.0, h=600.0):
    """Industrial racking: 4 uprights, 3 deck levels, cross bracing."""
    m = Mesh()
    hw, hd = w / 2.0, d / 2.0
    for x in (-hw + 14, -hw * 0.34, hw * 0.34, hw - 14):
        for z in (-hd + 12, hd - 12):
            m.box((x - 9, 0.0, z - 9), (x + 9, h, z + 9))
    for lv in (0.12, 0.50, 0.88):                                   # decks
        y = h * lv
        m.box((-hw, y, -hd), (hw, y + 10, hd))
    for z in (-hd + 12, hd - 12):                                    # bracing
        for i in range(3):
            x0 = -hw + 14 + (w - 28) * (i / 3.0)
            x1 = -hw + 14 + (w - 28) * ((i + 1) / 3.0)
            m.tube((x0, h * 0.12, z), (x1, h * 0.50, z), 5, 5, 6)
    return m


if __name__ == "__main__":
    for name, fn in (("SM_FactoryFloor", factory_floor),
                     ("SM_FactoryWall", factory_wall),
                     ("SM_FactoryColumn", factory_column),
                     ("SM_FactoryMachine", factory_machine),
                     ("SM_FactoryShelf", factory_shelf)):
        t = fn().write(os.path.join(OUT, name + ".obj"), name)
        print("%-20s tris=%-6d  (%s.obj)" % (name, t, name))
