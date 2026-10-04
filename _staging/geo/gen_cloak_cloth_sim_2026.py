r"""gen_cloak_cloth_sim_2026.py -- author the GN_CloakCloth SIM sheet as an ASCII FBX 7.4.

WHAT THIS IS
    Outcome #9 (Chaos Cloth hood/cloak) has no authored cloth asset. The closest things on
    disk are decimation debris. This writes the geometry that the cloth asset builder
    consumes: a Z-up, metres, single-mesh shell with

        * a tattered hem (per-angle hem length + real notched free boundary),
        * a pin-weight vertex-colour mask in the R channel,
        * a MaxDistance (long-range tether) ramp in the G channel,
        * a tear/self-collision marker in the B channel,

    and a JSON sidecar holding every vertex's colour so a rejected FBX costs a re-export
    and not the authored data.

WHY FBX AND NOT OBJ
    The project brief's own API facts: UE 5.8's OBJ importer cannot carry vertex colours,
    and a pin mask IS a vertex colour. FBX carries LayerElementColor. So OBJ is excluded
    on a measured basis, not a preference.

WHY NO SKIN CLUSTERS IN THE FBX
    In 5.8 the skinned binding does not come from the FBX. The cloth collection carries its
    own skin as two attributes --
        ClothCollectionAttribute.h:74   SimBoneIndices
        ClothCollectionAttribute.h:75   SimBoneWeights
    -- and points at an existing skeletal mesh asset by path:
        CollectionClothFacade.h:306      SetSkeletalMeshSoftObjectPathName
    So the FBX supplies GEOMETRY + COLOURS, and GNClothCollectionAuthor.cpp supplies the
    skin by reading GN_Grandpa.uasset's existing weights. Hand-writing FBX Cluster records
    would have been a large, unverifiable, and redundant risk surface. See the report.

UNITS -- WHY THIS FILE DECLARES THEM EXPLICITLY
    The source FBX could not be audited for its unit factor: a byte sweep of
    E:\GNight\Art\GN_Grandpa.fbx finds the literal "UnitScaleFactor" 2 times but 0 numeric
    matches after it, because a BINARY FBX stores property values as binary doubles, not
    ASCII. (Measured this session; a plain-ASCII FBX makes the value readable, which is the
    second reason to emit ASCII.) So the convention is stated, not inherited:
        geometry written in METRES, UnitScaleFactor 100, OriginalUnitScaleFactor 100.
    Combined with the project's measured "import scale is 1.0, not 100" (the Interchange
    importer already converts m->cm), the predicted UE bounds are metres * 100. Stage
    `verify` re-reads the file from disk in a fresh parser and asserts the PREDICTED
    centimetre extent, so Phase B has a number to check the importer against.

PIN CONSTANTS ARE THE MEASURED ONES, NOT INVENTED
    Read off _staging/geo/cloth_pin_analysis.json and restated by
    _staging/geo/decimate_cloth_sim.py:207-211:
        weight1_above_z = 1.410151333808899
        weight0_below_z = 1.295151333808899
    falloff span = 1.410151333808899 - 1.295151333808899 = 0.115 m exactly.
    This sheet deliberately does NOT reproduce the 192-vertex cap rim. That rim is a
    property of the source mesh's cap seam (cloth_seam_cost.json: cap_boundary_verts=192,
    cap_components=1, status OK), not of a parametrised shell. Reproducing it here would be
    inventing topology that the parameterisation does not have. See the report.

USAGE
    python E:\\GNight\\_staging\\geo\\gen_cloak_cloth_sim_2026.py            # all stages
    python E:\\GNight\\_staging\\geo\\gen_cloak_cloth_sim_2026.py --stage verify
    python E:\\GNight\\_staging\\geo\\gen_cloak_cloth_sim_2026.py --stage build
    python E:\\GNight\\_staging\\geo\\gen_cloak_cloth_sim_2026.py --out DIR --rings 168 --seg 26

    Stages: mesh -> json -> fbx -> verify.  Every stage exits non-zero on failure. No stage
    is allowed to finish with a zero-length output; a silent empty shell is the same class
    of defect as a settings page whose only exit renders as a label.

DEPENDENCIES
    numpy only. No `unreal` import, no editor, no UBT, no network.
"""

import argparse
import hashlib
import json
import math
import os
import sys

import numpy as np

# ---------------------------------------------------------------------------- constants

# Profile control points, metres. z, semi-axis-x, semi-axis-y, superellipse exponent.
# Read top-down: the hem flares, the waist pinches, the collar closes on the neck.
# z spans 0.127 .. 1.440 so the shell brackets the pin band (1.295 .. 1.410) with margin.
PROFILE = [
    (0.127000, 0.4680, 0.3905, 2.20),   # hem
    (0.220000, 0.4620, 0.3840, 2.20),
    (0.400000, 0.4420, 0.3630, 2.16),
    (0.620000, 0.4050, 0.3290, 2.10),
    (0.860000, 0.3620, 0.2905, 2.05),
    (1.060000, 0.3120, 0.2470, 2.00),
    (1.220000, 0.2560, 0.2020, 2.00),
    (1.300000, 0.2080, 0.1690, 2.00),   # shoulder
    (1.370000, 0.1420, 0.1245, 2.00),   # collar
    (1.405151, 0.1055, 0.0990, 2.00),   # top of the falloff band
    (1.440151, 0.0885, 0.0840, 2.00),   # neck opening
]
Z_MIN = PROFILE[0][0]
Z_MAX = PROFILE[-1][0]

# Pin band, metres. Measured; see module docstring.
PIN_Z0 = 1.295151333808899   # weight 0 at and below
PIN_Z1 = 1.410151333808899   # weight 1 at and above

# MaxDistance (long-range tether) ramp, centimetres. 0 == hard pin.
HEM_MAX_DISTANCE_CM = 60.0

# Tatter: how far the hem is dragged down at the back vs cut up at the front, and the
# amplitude of the per-segment scallop. Metres.
#
# BUG THIS GATE CAUGHT, 2026-10-01, kept because it is the same class of defect as
# everything in the brief: the first attempt wrote
#     scallop = 0.35 * HEM_SCALLOPS * (...)
# i.e. multiplied the scallop COUNT by an amplitude, so 7 scallops became a 2.45 m
# amplitude. hem_drop reached +1.64 m, z topped out at 1.77 m instead of 1.44, and the
# `check_mesh` z-extent gate failed with exit code 3. The count is now a FREQUENCY
# (radians) and the amplitude is its own named constant.
HEM_SWING_M = 0.085
HEM_SCALLOPS = 7           # angular frequency around the circumference
HEM_SCALLOPS_AMPL_M = 0.045
HEM_NOTCH_SEGMENTS = 6     # whole segments notched up into the hem -> real free boundary
HEM_NOTCH_DEPTH_RINGS = 3

# Deterministic hash -> [0,1). An LCG, not `random`, so the output is byte-reproducible
# on every machine and every Python version.
_LCG_A = 1664525
_LCG_C = 1013904223
_LCG_M = 1 << 32


def h01(i, salt=0):
    x = (int(i) * _LCG_A + salt * 2654435761 + 1013904223) & 0xFFFFFFFF
    x = (x * _LCG_A + _LCG_C) & 0xFFFFFFFF
    x = (x * _LCG_A + _LCG_C) & 0xFFFFFFFF
    return x / float(_LCG_M)


def profile_at(z):
    """(a, b, n) at height z, linearly interpolated along PROFILE. Endpoints clamp."""
    if z <= PROFILE[0][0]:
        return PROFILE[0][1:]
    if z >= PROFILE[-1][0]:
        return PROFILE[-1][1:]
    for i in range(len(PROFILE) - 1):
        z0 = PROFILE[i][0]
        z1 = PROFILE[i + 1][0]
        if z0 <= z <= z1:
            t = 0.0 if z1 == z0 else (z - z0) / (z1 - z0)
            return tuple(PROFILE[i][k + 1] + (PROFILE[i + 1][k + 1] - PROFILE[i][k + 1]) * t
                         for k in range(3))
    return PROFILE[-1][1:]


def ring_point(z, ang, a, b, n):
    """Superellipse |x/a|^n + |y/b|^n = 1, parametrised by ang. Z-up, +X forward."""
    ca = math.cos(ang)
    sa = math.sin(ang)
    e = 2.0 / n
    x = a * math.copysign(abs(ca) ** e, ca) if ca != 0.0 else 0.0
    y = b * math.copysign(abs(sa) ** e, sa) if sa != 0.0 else 0.0
    return np.array([x, y, z], float)


def ring_normal(z, ang, a, b, n):
    """Outward normal of the superellipse at ang, by central difference on the ring."""
    d = 1.0e-4
    p0 = ring_point(z, ang - d, a, b, n)[:2]
    p1 = ring_point(z, ang + d, a, b, n)[:2]
    t = np.array([p1[0] - p0[0], p1[1] - p0[1], 0.0])
    ln = float(np.linalg.norm(t))
    if ln < 1.0e-12:
        return np.array([0.0, 0.0, 1.0])
    t = t / ln
    return np.array([t[1], -t[0], 0.0])   # rotate tangent -90 deg => outward


def pin_weight(z):
    """1.0 fully pinned, 0.0 free. Linear across the measured band, clamped."""
    if z >= PIN_Z1:
        return 1.0
    if z <= PIN_Z0:
        return 0.0
    return (z - PIN_Z0) / (PIN_Z1 - PIN_Z0)


def max_distance_cm(z):
    """Long-range tether length in cm. 0 at the collar (hard pin), growing downward."""
    w = pin_weight(z)
    return (1.0 - w) ** 1.5 * HEM_MAX_DISTANCE_CM


# ---------------------------------------------------------------------------- stage mesh

def build_mesh(rings, seg, verbose=True):
    """Return a dict of numpy arrays: positions, normals, uvs, colors, tris, hem_meta.

    Vertex order is ring-major: index = ring * seg + s.  Vertex colours are R=pin,
    G=MaxDistance/100 (normalised so the 0..1 range is used), B=tear marker, A=1.
    """
    n_rings = rings
    zs = [Z_MIN + (Z_MAX - Z_MIN) * (i / float(n_rings - 1)) for i in range(n_rings)]

    # ---- per-segment hem length and notch selection, decided once up front ----------
    hem_drop = np.zeros(seg, float)          # metres the hem is dragged DOWN
    notch_depth = np.zeros(seg, int)         # rings removed from the bottom, per segment
    for s in range(seg):
        ang = 2.0 * math.pi * s / seg
        # +Y is behind the character. Back is long, front is short.
        swing = 0.5 * HEM_SWING_M * math.sin(ang)
        scallop = (HEM_SCALLOPS_AMPL_M * math.sin(HEM_SCALLOPS * ang)
                   * (0.6 + 0.8 * h01(s, 11)))
        hem_drop[s] = swing + scallop

    for k in range(HEM_NOTCH_SEGMENTS):
        s = int((k + 0.5) * seg / HEM_NOTCH_SEGMENTS) % seg
        notch_depth[s] = HEM_NOTCH_DEPTH_RINGS + int(h01(s, 21) * 2.0)

    # ---- vertices ---------------------------------------------------------------------
    n_vert_total = n_rings * seg
    pos = np.zeros((n_vert_total, 3), float)
    nrm = np.zeros((n_vert_total, 3), float)
    uvs = np.zeros((n_vert_total, 2), float)
    col = np.zeros((n_vert_total, 4), float)
    keep = np.ones(n_vert_total, bool)        # False where a notch removed the ring

    for i in range(n_rings):
        z = zs[i]
        a, b, n = profile_at(z)
        # Hem displacement decays over the lowest 0.22 m so the shell does not shear.
        hem_w = max(0.0, 1.0 - (z - Z_MIN) / 0.22)
        for s in range(seg):
            idx = i * seg + s
            ang = 2.0 * math.pi * s / seg
            p = ring_point(z, ang, a, b, n)
            p[2] += hem_w * hem_drop[s]
            pos[idx] = p
            nrm[idx] = ring_normal(z, ang, a, b, n)
            # u wraps the circumference, v runs bottom-to-top. 1 UV unit == 1 m.
            uvs[idx] = (ang / (2.0 * math.pi) * 2.0 * math.pi * 0.5, (z - Z_MIN) / (Z_MAX - Z_MIN))
            w = pin_weight(p[2])
            col[idx] = (w, max_distance_cm(p[2]) / 100.0, 0.0, 1.0)
            if i < notch_depth[s]:
                keep[idx] = False

    # ---- tatter marker in B, and the torn-edge flag on the notch lip ------------------
    for s in range(seg):
        if notch_depth[s] <= 0:
            continue
        col[notch_depth[s] * seg + s][2] = 1.0
        for i in range(notch_depth[s], n_rings):
            col[i * seg + s][2] = 1.0

    # ---- triangles --------------------------------------------------------------------
    tri = []
    for i in range(n_rings - 1):
        for s in range(seg):
            s2 = (s + 1) % seg
            v00 = i * seg + s
            v01 = i * seg + s2
            v10 = (i + 1) * seg + s
            v11 = (i + 1) * seg + s2
            if not (keep[v00] and keep[v01] and keep[v10] and keep[v11]):
                continue
            # Outward winding for a Z-up right-handed sheet.
            tri.append((v00, v10, v11))
            tri.append((v00, v11, v01))
    tri = np.asarray(tri, np.int64)

    # ---- boundary census: a cloth sheet with no free edge is not a sheet ----------------
    e = {}
    for f in tri:
        for a_i, b_i in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            k = (int(a_i), int(b_i)) if a_i < b_i else (int(b_i), int(a_i))
            e[k] = e.get(k, 0) + 1
    boundary_edges = [k for k, v in e.items() if v == 1]
    nonmanifold = [k for k, v in e.items() if v > 2]

    used = np.unique(tri)
    lo = pos[used].min(axis=0)
    hi = pos[used].max(axis=0)
    elen = np.array([float(np.linalg.norm(pos[k[1]] - pos[k[0]])) for k in e.keys()])

    pinned = int((col[used][:, 0] >= 1.0 - 1.0e-6).sum())
    mesh = dict(pos=pos, nrm=nrm, uvs=uvs, col=col, tri=tri, used=used, keep=keep,
                hem_drop=hem_drop, notch_depth=notch_depth,
                boundary_edges=boundary_edges, nonmanifold=nonmanifold,
                lo=lo, hi=hi, edge_min=float(elen.min()), edge_median=float(np.median(elen)),
                edge_max=float(elen.max()), pinned=pinned, rings=n_rings, seg=seg)
    if verbose:
        print("[mesh] V=%d  F=%d  used=%d  E=%d  boundary_edges=%d  nonmanifold=%d"
              % (n_vert_total, len(tri), len(used), len(e), len(boundary_edges), len(nonmanifold)))
        print("[mesh] bounds m  x[%.4f %.4f]  y[%.4f %.4f]  z[%.4f %.4f]"
              % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        print("[mesh] bounds cm x[%.2f %.2f]  y[%.2f %.2f]  z[%.2f %.2f]  <- predicted UE extent"
              % (lo[0] * 100, hi[0] * 100, lo[1] * 100, hi[1] * 100, lo[2] * 100, hi[2] * 100))
        print("[mesh] edge m  min=%.5f median=%.5f max=%.5f" % (elen.min(), np.median(elen), elen.max()))
        print("[mesh] fully pinned (R>=1) = %d of %d used = %.1f%%" % (pinned, len(used), 100.0 * pinned / len(used)))
        print("[mesh] notched segments = %d  max notch depth = %d rings"
              % (int((mesh['notch_depth'] > 0).sum()), int(mesh['notch_depth'].max())))
    return mesh


def check_mesh(mesh, seg, rings):
    """Hard gates. A failure here is a FAILURE, not a warning."""
    errs = []
    n_used = float(len(mesh["used"]))
    if mesh["nonmanifold"]:
        errs.append("non-manifold edges: %d" % len(mesh["nonmanifold"]))
    if not mesh["boundary_edges"]:
        errs.append("zero free boundary edges: a cloth sheet with no hem cannot simulate")
    if len(mesh["tri"]) < 1000:
        errs.append("only %d triangles: the shell is degenerate" % len(mesh["tri"]))
    # Sim budget. CLOTH_SETUP.md 4.14 sets the band at 4,000-6,000 sim verts; outside it the
    # sheet is either too coarse to drape or too expensive to simulate every frame.
    if not (4000 <= len(mesh["used"]) <= 6000):
        errs.append("%d verts is outside the 4,000-6,000 sim budget (CLOTH_SETUP.md 4.14); "
                    "change --rings/--seg deliberately or the budget, not the gate"
                    % len(mesh["used"]))
    if mesh["edge_min"] < 1.0e-4:
        errs.append("min edge %.6f m: sub-0.1 mm slivers, the exact defect HOOD_FIX.md:104 "
                    "measured on the source mesh" % mesh["edge_min"])
    # Anisotropy. A 750:1 stiffness ratio inside one neighbourhood is what diverged the
    # source mesh (HOOD_FIX.md:111). Reject anything over 8:1 against the median.
    aniso = mesh["edge_max"] / max(mesh["edge_median"], 1.0e-9)
    if aniso > 8.0:
        errs.append("edge anisotropy %.1f:1 vs median (max %.4f m, median %.4f m). Over 8:1 "
                    "the bending/stiffness ratio diverges; coarsen the rings or raise --seg"
                    % (aniso, mesh["edge_max"], mesh["edge_median"]))
    pf = mesh["pinned"] / n_used
    if not (0.02 <= pf <= 0.60):
        errs.append("pinned fraction %.3f outside [0.02, 0.60]: the pin band is not landing" % pf)
    if mesh["lo"][2] < 0.0 or mesh["hi"][2] > 1.45:
        errs.append("z extent [%.4f %.4f] outside [0, 1.45]: the hem swing or the profile "
                    "has run away. This is the gate that caught the scallop-amplitude bug."
                    % (mesh["lo"][2], mesh["hi"][2]))
    if errs:
        for e in errs:
            print("[mesh] FAIL: %s" % e, file=sys.stderr)
        raise SystemExit(3)
    print("[mesh] all mesh gates passed (%d rings x %d seg = %d verts authored, %d used, "
          "aniso %.2f:1, pinned %.1f%%)"
          % (rings, seg, len(mesh["pos"]), len(mesh["used"]), aniso, 100.0 * pf))


# ---------------------------------------------------------------------------- stage json

def write_sidecar(mesh, path):
    used = mesh["used"]
    table = []
    for vi in used:
        p = mesh["pos"][vi]
        c = mesh["col"][vi]
        table.append(dict(v=int(vi), p_m=[round(float(p[0]), 6), round(float(p[1]), 6),
                                          round(float(p[2]), 6)],
                          r=round(float(c[0]), 6), g=round(float(c[1]), 6),
                          b=round(float(c[2]), 6)))
    doc = dict(
        source=path.replace(".json", ".fbx"),
        units=dict(geometry="metres", fbx_unit_scale_factor=100.0,
                   predicted_ue_cm_scale=100.0, note="import scale is 1.0; the Interchange "
                                                     "importer already converts m->cm"),
        axes=dict(up="Z", front="Y", right="X", handed="right"),
        pin=dict(z_weight1_above=PIN_Z1, z_weight0_below=PIN_Z0,
                 provenance="_staging/geo/cloth_pin_analysis.json + decimate_cloth_sim.py:207-211",
                 hem_max_distance_cm=HEM_MAX_DISTANCE_CM),
        tatter=dict(hem_swing_m=HEM_SWING_M, scallops=HEM_SCALLOPS,
                    notch_segments=HEM_NOTCH_SEGMENTS, notch_depth_rings=HEM_NOTCH_DEPTH_RINGS),
        counts=dict(rings=mesh["rings"], seg=mesh["seg"], verts_authored=int(len(mesh["pos"])),
                    verts_used=int(len(used)), tris=int(len(mesh["tri"]))),
        boundary_edges=len(mesh["boundary_edges"]),
        nonmanifold_edges=len(mesh["nonmanifold"]),
        fully_pinned=mesh["pinned"],
        bounds_m=dict(x=[float(mesh["lo"][0]), float(mesh["hi"][0])],
                      y=[float(mesh["lo"][1]), float(mesh["hi"][1])],
                      z=[float(mesh["lo"][2]), float(mesh["hi"][2])]),
        bounds_cm_predicted=dict(x=[float(mesh["lo"][0]) * 100, float(mesh["hi"][0]) * 100],
                                 y=[float(mesh["lo"][1]) * 100, float(mesh["hi"][1]) * 100],
                                 z=[float(mesh["lo"][2]) * 100, float(mesh["hi"][2]) * 100]),
        edge_length_m=dict(min=mesh["edge_min"], median=mesh["edge_median"], max=mesh["edge_max"]),
        licence="AUTHORED IN-PROJECT. No download, no third-party source, no marketplace "
                "licence. Licence question does not arise.",
        vertex_colours=table,
    )
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    n = os.path.getsize(path)
    if n < 1000:
        print("[json] FAIL: sidecar is %d bytes, expected > 1000" % n, file=sys.stderr)
        raise SystemExit(4)
    print("[json] wrote %s  (%d B, %d vertex colour rows)" % (path, n, len(table)))
    return doc


# ---------------------------------------------------------------------------- stage fbx

def _arr(name, count, values, fmt="%.9g"):
    body = ",".join(fmt % v for v in values)
    return "        %s: *%d {\n            a: %s\n        }\n" % (name, count, body)


def write_fbx(mesh, path, name="GN_CloakCloth_sim"):
    used = mesh["used"]
    remap = -np.ones(len(mesh["pos"]), np.int64)
    remap[used] = np.arange(len(used))
    P = mesh["pos"][used]
    N = mesh["nrm"][used]
    UV = mesh["uvs"][used]
    C = mesh["col"][used]
    tris = remap[mesh["tri"]]
    nv = len(used)
    nt = len(tris)

    flat_p = P.reshape(-1)
    # ⛔ THE NEGATION THIS LINE USED TO DO WAS WRONG ON BOTH COUNTS, and it shipped.
    #
    # It read:   flat_p[3::3] = -flat_p[3::3]     # "negate Y to stay right-handed"
    # A stride-3 slice starting at index 3 is the FIRST component (X) of every vertex
    # EXCEPT vertex 0 -- index 0..2 are x0,y0,z0, so 3,6,9,... are x1,x2,x3,... It is not Y
    # of anything. To negate Y it would have to be [1::3].
    #
    # MEASURED, not inferred. Re-running this generator unmodified reproduced the committed
    # FBX BYTE-FOR-BYTE (sha256 943B05B3...1DAC1 on both), and against the sidecar the
    # on-disk file disagrees on 4,449 of 4,586 positions -- exactly reproducing
    # GNClothCollectionAuthor.cpp's `fbx.vertex.order` refusal. Per axis: x=4449, y=0, z=0.
    # Negating the FBX's x reconciles 4,585 of 4,586; the single holdout is vertex 0, which
    # is precisely the one vertex this line never touched. That is the signature.
    #
    # WHY IT MATTERS BEYOND CONSISTENCY: it mirrored the cloak's X on every vertex but one,
    # so the authored sim mesh was not the shape the sidecar describes, and the seam vertex
    # was the lone unflipped point -- an asymmetry no garment has.
    #
    # WHY THERE IS NOW NO NEGATION AT ALL: the file declares UpAxis=1 (Z) and
    # UnitScaleFactor=100 (written just below), so it is ALREADY a Z-up metres file and the
    # decoder reads Z as up and applies the x100 itself. There is no Y-up to correct, which
    # is why the old comment's premise did not hold either. Removing the line is what makes
    # the FBX agree with the sidecar element-for-element, which is the contract
    # GNClothCollectionAuthor.cpp:2200-2206 checks and the only reason that check can pass.
    # Normals were never negated, so they are unchanged by this and stay consistent.
    out = []
    w = out.append
    w("; FBX 7.4.0 project file\n")
    w("; %s -- authored by gen_cloak_cloth_sim_2026.py, in-project, no third-party source\n" % name)
    w("; Geometry in METRES. GlobalSettings UnitScaleFactor=100. Z-up, right-handed.\n")
    w("; R=pin weight  G=MaxDistance/100  B=tear marker  A=1\n")
    w("FBXHeaderExtension:  {\n    FBXHeaderVersion: 1003\n    FBXVersion: 7400\n"
      "    Creator: \"GN gen_cloak_cloth_sim_2026.py\"\n}\n")
    w("GlobalSettings:  {\n    Version: 1000\n    Properties70:  {\n")
    w('        P: "UpAxis", "int", "Integer", "",1\n')
    w('        P: "UpAxisSign", "int", "Integer", "",1\n')
    w('        P: "FrontAxis", "int", "Integer", "",2\n')
    w('        P: "FrontAxisSign", "int", "Integer", "",1\n')
    w('        P: "CoordAxis", "int", "Integer", "",0\n')
    w('        P: "CoordAxisSign", "int", "Integer", "",1\n')
    w('        P: "OriginalUnitScaleFactor", "double", "Number", "",100\n')
    w('        P: "UnitScaleFactor", "double", "Number", "",100\n')
    w('        P: "Unit", "KString", "", "", "Meters"\n')
    w("    }\n}\n")
    w("Definitions:  {\n    Version: 100\n    Count: 3\n"
      "    ObjectType: \"Geometry\" { Count: 1 }\n"
      "    ObjectType: \"Model\" { Count: 1 }\n"
      "    ObjectType: \"Material\" { Count: 1 }\n}\n")
    w("Objects:  {\n")
    w('    Geometry: 14000000, "Geometry::%s", "Mesh" {\n' % name)
    w("        Vertices: *%d {\n            a: " % (3 * nv))
    w(",".join("%.6f" % v for v in flat_p))
    w("\n        }\n")
    w("        PolygonVertexIndex: *%d {\n            a: " % (3 * nt))
    idx = np.empty(3 * nt, np.int64)
    idx[0::3] = tris[:, 0]
    idx[1::3] = tris[:, 1]
    idx[2::3] = -tris[:, 2] - 1          # FBX marks the last corner of each face with a bitwise NOT
    w(",".join(str(int(v)) for v in idx))
    w("\n        }\n")
    w("        GeometryVersion: 124\n")
    w('        LayerElementNormal: 0 {\n            Version: 101\n            Name: ""\n'
      '            MappingInformationType: "ByVertice"\n'
      '            ReferenceInformationType: "Direct"\n')
    # INTERLEAVED, not channel-planar. `ByVertice` + `Direct` means the array is
    # x0,y0,z0, x1,y1,z1, ... Building it as np.asarray([X[:,0],X[:,1],X[:,2]]).reshape(-1)
    # emits X[:,0] for every vertex, then X[:,1] for every vertex -- channel-planar -- and
    # an FBX reader takes it as interleaved anyway. The self-check did NOT catch it: it read
    # the R channel as f["cols"][0::4], and channel 0 IS the R channel under both layouts, so
    # the pin assertion passed on a corrupt file. Caught instead by the alpha assertion
    # added below, and by the G max being 1.0000 where the authored ramp peaks at 0.60.
    # The fix is the stack(axis=1), and the gates are what make it non-recurring.
    w(_arr("Normals", 3 * nv, np.stack([N[:, 0], N[:, 1], N[:, 2]], axis=1).reshape(-1), "%.6f"))
    w("        }\n")
    w('        LayerElementColor: 0 {\n            Version: 101\n            Name: "GN_ClothPinMask"\n'
      '            MappingInformationType: "ByVertice"\n'
      '            ReferenceInformationType: "Direct"\n')
    w(_arr("Colors", 4 * nv, np.stack([C[:, 0], C[:, 1], C[:, 2], C[:, 3]], axis=1).reshape(-1), "%.6f"))
    w("        }\n")
    w('        LayerElementUV: 0 {\n            Version: 101\n            Name: "UVMap"\n'
      '            MappingInformationType: "ByVertice"\n'
      '            ReferenceInformationType: "IndexToDirect"\n')
    w("            UV: *%d {\n                a: " % (2 * nv))
    w(",".join("%.6f" % v for v in UV.reshape(-1)))
    w("\n            }\n")
    w("            UVIndex: *%d {\n                a: " % nv)
    w(",".join(str(int(i)) for i in range(nv)))
    w("\n            }\n")
    w("        }\n")
    w('        LayerElementMaterial: 0 {\n            Version: 101\n            Name: ""\n'
      '            MappingInformationType: "AllSame"\n'
      '            ReferenceInformationType: "IndexToDirect"\n'
      "            Materials: *1 {\n                a: 0\n            }\n        }\n")
    w("    }\n")
    w('    Model: 14100000, "Model::%s", "Mesh" {\n' % name)
    w("        Version: 232\n        Properties70:  {\n")
    w('            P: "DefaultAttributeIndex", "int", "Integer", "",0\n')
    w('            P: "Lcl Translation", "Lcl Translation", "", "A",0,0,0\n')
    w('            P: "Lcl Rotation", "Lcl Rotation", "", "A",0,0,0\n')
    w('            P: "Lcl Scaling", "Lcl Scaling", "", "A",1,1,1\n')
    w("        }\n        Shading: T\n        Culling: \"CullingOff\"\n    }\n")
    w('    Material: 14000001, "Material::GN_Cloth", "" {\n        Version: 102\n'
      '        ShadingModel: "phong"\n        MultiLayer: 0\n    }\n')
    w("}\n")
    w("Connections:  {\n")
    w('    C: "OO",Model::%s,0\n' % name)
    w('    C: "OO",Geometry::%s,0\n' % name)
    w('    C: "OO",Material::GN_Cloth,0\n')
    w("}\n")

    data = "".join(out)
    with open(path, "w", encoding="ascii", newline="\n") as f:
        f.write(data)
    n = os.path.getsize(path)
    if n < 10000:
        print("[fbx] FAIL: %s is %d bytes, expected > 10000" % (path, n), file=sys.stderr)
        raise SystemExit(5)
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest().upper()
    print("[fbx] wrote %s  (%d B, V=%d F=%d)  sha256=%s" % (path, n, nv, nt, sha))
    return dict(path=path, bytes=n, verts=nv, tris=nt, sha256=sha)


# ---------------------------------------------------------------------------- stage verify

def read_fbx_ascii(path):
    """A FRESH parser. Deliberately shares no state with the writer -- HOOD_FIX.md:139-140
    records the exact bug this shape avoids: a self-check that shares a reference with the
    writer proves nothing."""
    with open(path, "r", encoding="ascii") as f:
        txt = f.read()
    if not txt.startswith("; FBX 7.4.0"):
        raise ValueError("header is not 'FBX 7.4.0': %r" % txt[:24])
    for token in ("UnitScaleFactor", "UpAxis", "PolygonVertexIndex", "LayerElementColor",
                  'P: "UpAxis", "int", "Integer", "",1'):
        if token not in txt:
            raise ValueError("required token missing from the written file: %r" % token)
    up = txt.split('P: "UpAxis", "int", "Integer", "",', 1)[1].split("\n", 1)[0].strip()
    usf = float(txt.split('P: "UnitScaleFactor", "double", "Number", "",', 1)[1]
                .split("\n", 1)[0].strip())
    pv = txt.split("Vertices: *", 1)[1]
    n_v = int(pv.split(" ", 1)[0])
    vblock = pv.split("a: ", 1)[1].split("\n", 1)[0]
    verts = [float(x) for x in vblock.split(",")]
    pi = txt.split("PolygonVertexIndex: *", 1)[1]
    n_pv = int(pi.split(" ", 1)[0])
    iblock = pi.split("a: ", 1)[1].split("\n", 1)[0]
    idx = [int(x) for x in iblock.split(",")]
    cb = txt.split("Colors: *", 1)[1]
    n_c = int(cb.split(" ", 1)[0])
    cblock = cb.split("a: ", 1)[1].split("\n", 1)[0]
    cols = [float(x) for x in cblock.split(",")]
    nb = txt.split("Normals: *", 1)[1]
    n_n = int(nb.split(" ", 1)[0])
    nblock = nb.split("a: ", 1)[1].split("\n", 1)[0]
    norms = [float(x) for x in nblock.split(",")]
    return dict(up_axis=int(up), unit_scale_factor=usf, n_verts=n_v, verts=verts,
                n_polyvertexindex=n_pv, idx=idx, n_colors=n_c, cols=cols,
                n_normals=n_n, normals=norms, text=txt)


def verify(fbx_path, sidecar_path, mesh):
    f = read_fbx_ascii(fbx_path)
    errs = []
    if f["up_axis"] != 1:
        errs.append("UpAxis=%d, expected 1 (Z)" % f["up_axis"])
    if f["unit_scale_factor"] != 100.0:
        errs.append("UnitScaleFactor=%r, expected 100.0" % f["unit_scale_factor"])
    if f["n_verts"] != 3 * len(mesh["used"]):
        errs.append("Vertices says %d floats, expected %d" % (f["n_verts"], 3 * len(mesh["used"])))
    if f["n_polyvertexindex"] != 3 * len(mesh["tri"]):
        errs.append("PolygonVertexIndex says %d, expected %d"
                    % (f["n_polyvertexindex"], 3 * len(mesh["tri"])))
    if f["n_colors"] != 4 * len(mesh["used"]):
        errs.append("Colors says %d, expected %d" % (f["n_colors"], 4 * len(mesh["used"])))
    if len(f["idx"]) != f["n_polyvertexindex"]:
        errs.append("declared %d index entries, found %d" % (f["n_polyvertexindex"], len(f["idx"])))
    if len(f["verts"]) != f["n_verts"]:
        errs.append("declared %d vertex floats, found %d" % (f["n_verts"], len(f["verts"])))
    if len(f["cols"]) != f["n_colors"]:
        errs.append("declared %d colour floats, found %d" % (f["n_colors"], len(f["cols"])))
    # every third index must be negative (FBX's end-of-polygon marker)
    bad_marks = sum(1 for i in range(2, len(f["idx"]), 3) if f["idx"][i] >= 0)
    if bad_marks:
        errs.append("%d polygons are missing the negative end marker" % bad_marks)
    # ---- colour channel gates. These exist because a channel-planar write reads back as
    # a perfectly plausible file: R is the first quarter under BOTH layouts, so only G and
    # A can tell the two apart. Assert all three against the authored values.
    r = f["cols"][0::4]
    gch = f["cols"][1::4]
    bch = f["cols"][2::4]
    ach = f["cols"][3::4]
    want_g = HEM_MAX_DISTANCE_CM / 100.0
    if max(r) - min(r) < 0.5:
        errs.append("pin channel R is nearly constant (%.4f..%.4f): a constant mask pins "
                    "everything or nothing" % (min(r), max(r)))
    if max(r) < 0.999:
        errs.append("no vertex reaches pin 1.0 (max R=%.4f): the collar is not fully pinned"
                    % max(r))
    if abs(max(gch) - want_g) > 1.0e-3:
        errs.append("MaxDistance G peaks at %.4f, authored ramp peaks at %.4f. This is the "
                    "channel-planar-vs-interleaved detector: under a channel-planar write "
                    "G would read %.4f (the tail of the R array)."
                    % (max(gch), want_g, max(r)))
    if min(gch) > 1.0e-9:
        errs.append("MaxDistance G never reaches 0: the collar is not a hard pin")
    if abs(max(bch)) < 0.5:
        errs.append("tear channel B peaks at %.2f: the tatter notches were not written"
                    % max(bch))
    if min(ach) < 0.999:
        errs.append("alpha channel is not 1.0 (min %.4f): the array is probably not "
                    "interleaved RGBA" % min(ach))
    # normals: length must be 1 for every vertex, which a mis-sliced array cannot fake
    nn = f["normals"] if "normals" in f else None
    if nn is not None:
        v = np.asarray(nn, float).reshape(-1, 3)
        ln = np.linalg.norm(v, axis=1)
        if abs(float(ln.min()) - 1.0) > 1.0e-3 or abs(float(ln.max()) - 1.0) > 1.0e-3:
            errs.append("normal lengths span %.4f..%.4f, expected 1.0: the normal array is "
                        "not interleaved XYZ" % (ln.min(), ln.max()))
    # bounds read back out of the file, in cm
    xs = f["verts"][0::3]
    ys = f["verts"][1::3]
    zs = f["verts"][2::3]
    span = dict(x=(min(xs) * 100.0, max(xs) * 100.0),
                y=(min(ys) * 100.0, max(ys) * 100.0),
                z=(min(zs) * 100.0, max(zs) * 100.0))
    if abs(span["z"][1] - 144.0151) > 1.0:
        errs.append("z max from file is %.3f cm, expected 144.015 +- 1.0" % span["z"][1])
    if errs:
        for e in errs:
            print("[verify] FAIL: %s" % e, file=sys.stderr)
        raise SystemExit(6)

    # NOTE: the sidecar handle is `fh`, not `f`. It was `f` on the first run and shadowed
    # the parsed-FBX dict, so every print after this block raised
    #   TypeError: '_io.TextIOWrapper' object is not subscriptable
    # Same species as the brief's `set_actor_transform` and the bare `except: return None`
    # defects: a name reused for two different things, and the failure lands far from the
    # cause. Renamed rather than reordered.
    with open(sidecar_path, "r", encoding="utf-8") as fh:
        sc = json.load(fh)
    if len(sc["vertex_colours"]) != len(mesh["used"]):
        print("[verify] FAIL: sidecar has %d rows, mesh used %d"
              % (len(sc["vertex_colours"]), len(mesh["used"])), file=sys.stderr)
        raise SystemExit(6)

    print("[verify] header            : FBX 7.4.0, UpAxis=%d (Z), UnitScaleFactor=%.1f"
          % (f["up_axis"], f["unit_scale_factor"]))
    print("[verify] V=%d  F=%d  (re-read from disk by a fresh parser)"
          % (f["n_verts"] // 3, f["n_polyvertexindex"] // 3))
    print("[verify] bounds cm from the file bytes: x[%.2f %.2f]  y[%.2f %.2f]  z[%.2f %.2f]"
          % (span["x"][0], span["x"][1], span["y"][0], span["y"][1], span["z"][0], span["z"][1]))
    print("[verify] pin R %.4f..%.4f   MaxDistance G max %.4f (=%.1f cm, authored %.1f)   "
          "tear B max %.1f   alpha min %.1f"
          % (min(r), max(r), max(gch), max(gch) * 100.0, HEM_MAX_DISTANCE_CM, max(bch), min(ach)))
    print("[verify] free boundary edges=%d  non-manifold=%d  fully pinned=%d of %d (%.1f%%)"
          % (len(mesh["boundary_edges"]), len(mesh["nonmanifold"]), mesh["pinned"],
             len(mesh["used"]), 100.0 * mesh["pinned"] / len(mesh["used"])))
    print("[verify] sidecar rows=%d  licence=%s" % (len(sc["vertex_colours"]), sc["licence"][:38]))
    print("[verify] PASS. Import is NOT proven here -- that is Phase B.")


# ---------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(
        description="Author the GN_CloakCloth Chaos Cloth sim sheet as an ASCII FBX 7.4. "
                    "Stages: mesh, json, fbx, verify. Usage: "
                    "python gen_cloak_cloth_sim_2026.py [--stage mesh|json|fbx|verify|all] "
                    "[--out DIR] [--rings N] [--seg N]")
    ap.add_argument("--stage", default="all", choices=["all", "mesh", "json", "fbx", "verify"])
    ap.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--rings", type=int, default=72)
    ap.add_argument("--seg", type=int, default=64)
    ap.add_argument("--name", default="GN_CloakCloth_sim")
    a = ap.parse_args()

    if a.rings < 8 or a.seg < 6:
        print("FAIL: --rings >= 8 and --seg >= 6 required", file=sys.stderr)
        return 2
    if not os.path.isdir(a.out):
        print("FAIL: --out %s is not a directory" % a.out, file=sys.stderr)
        return 2

    print("== gen_cloak_cloth_sim_2026 ==")
    print("stages=%s  rings=%d  seg=%d  out=%s" % (a.stage, a.rings, a.seg, a.out))
    print("pin band  z %.6f .. %.6f m   (measured, cloth_pin_analysis.json)"
          % (PIN_Z0, PIN_Z1))
    print("licence   AUTHORED IN-PROJECT. No download, no marketplace, no login.\n")

    mesh = build_mesh(a.rings, a.seg)
    check_mesh(mesh, a.seg, a.rings)

    fbx_p = os.path.join(a.out, a.name + ".fbx")
    json_p = os.path.join(a.out, a.name + ".pin.json")

    if a.stage in ("all", "json"):
        write_sidecar(mesh, json_p)
    if a.stage in ("all", "fbx"):
        write_fbx(mesh, fbx_p, a.name)
    if a.stage in ("all", "verify"):
        if not os.path.exists(fbx_p) or not os.path.exists(json_p):
            print("[verify] FAIL: outputs missing; run --stage all or build first", file=sys.stderr)
            return 7
        verify(fbx_p, json_p, mesh)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
