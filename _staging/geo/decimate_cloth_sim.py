# decimate_cloth_sim.py -- decimate the antagonist cloak's CLOTH SIM mesh to the
# Chaos Cloth budget, preserving every free rim and the pinned shoulder band.
#
# usage:
#   python decimate_cloth_sim.py --dry-run
#   python decimate_cloth_sim.py --mesh <in.obj> --out <out.obj> --report <r.json>
#
#   pure python + numpy. Blender is NOT required, NOT invoked, and NOT needed:
#   the sim mesh on disk is a triangulated OBJ with an indexed, manifold
#   topology, and quadric-error decimation is a pure geometric operation.
#   (See "WHY NO BLENDER" below for the one thing that genuinely needs it.)
#
# =============================================================================
# WHY THIS SCRIPT EXISTS
# =============================================================================
#   The cloak sim mesh shipped in _staging/blender/out/GN_Cloak_Sim.obj is
#   10,330 vertices. Chaos Cloth's published guidance is a sim mesh under ~300
#   vertices for a character, and the measured cost is ~0.35 ms below 300
#   rising to ~0.5 ms at 350. 10,330 is ~34x the vertex budget, so the published
#   figure does not apply to this mesh at all and the outcome-9 cloth
#   simulation cannot ship at this density.
#
#   GN_Cloak_Sim.fbx is NOT the input. That file is 2.7 MB binary FBX and its
#   per-particle pin channel ("MaxDistance") is not readable without Blender.
#   The .obj is the same sheet, same vertex count, and is plain text. The pin
#   is re-derived analytically below instead of being read, because the splitter
#   authored it as a pure function of Z.
#
# =============================================================================
# MEASURED GROUND TRUTH (reproduced independently from the OBJ, not assumed)
# =============================================================================
#   source        _staging/blender/out/GN_Cloak_Sim.obj
#   V             10330        (every index used, no unused verts)
#   F             19880        (all triangles; zero quads, zero ngons)
#   E             30232
#   boundary      824 edges, in 10 free boundary LOOPS of sizes
#                 280 144 64 64 56 48 48 48 40 32  (= 824)
#   components    1 face-connected component
#   non-manifold  0 edges
#   coincident    0 duplicate vertex positions (max multiplicity 1)
#   chi           -22
#   bounds (m)    x [-0.343508, 0.368992]  y [-0.219269, 0.252996]
#                 z [0.127282, 1.440151]
#   area          2.716780 m2
#
#   Every one of these agrees with _staging/blender/out/cloth_split_report.json
#   (after.GN_Cloak_Sim: V 10330, E 30232, F 19880, boundary 824, chi -22,
#   loops 10) and with cloth_pin_carrier.json (cloak.verts 10330). The 2.716780
#   m2 area and the 10330 vertex count are identical to the report, so the OBJ
#   on disk IS the artefact the report describes.
#
# =============================================================================
# THE "10 FREE RIMS" -- CONFIRMED, AND IT IS NOT A SPLIT BUG
# =============================================================================
#   10 loops is confirmed on the mesh. What causes it is NOT a broken split:
#
#   * cloth_split_report.json "before".CLOAK and "after".GN_Cloak_Sim carry the
#     SAME numbers (V 10330, F 19880, boundary 824). The split was a lossless
#     copy of the authored CLOAK sheet, by design. It created nothing.
#   * 0 coincident vertex positions. A split that failed to weld its seams
#     would show thousands of coincident-but-unmerged vertex pairs. There are
#     none, and the sheet is a single connected component.
#   * All 10 loops lie in the BOTTOM 15 cm of a 1.31 m cloak, z in
#     [0.12728, 0.27873]. The cloth is 1.3129 m tall.
#
#   So the shape is 1 real hem (280 edges, the largest loop, spanning 0.263 x
#   0.239 m) plus 9 small tabs of 32..64 edges scattered around the lower
#   perimeter. Measured against the hem polygon, 0 of the 9 tabs' vertices fall
#   inside it -- they are outside it, at radius up to |x| = 0.33 m, i.e. they
#   are protruding strips, not nested contours. They were authored that way in
#   GN_Endo_v46_ClothPrep.blend.
#
#   Two consequences the operator must know:
#   1. The extra rims are NOT fatal to simulation. 10 free boundary loops still
#      simulate; each is just a free edge. They are a LOOK problem: nine thin
#      ribbons will flap independently and read as an artifact.
#   2. This script PRESERVES all 10 rims (see the collapse guards) because
#      deleting them is a topology REPAIR, not a decimation, and is a separate
#      Blender-lane job. Decimation does not remove geometry, it coarsens it.
#
#   chi = -22 with 10 boundary loops gives genus (2 - 10 - (-22))/2 = 7. A cloak
#   should be genus 0. The surface has 7 handles it should not have. Decimation
#   holds genus to within a handle (measured 7.0 -> 6.0 at target 300) but does
#   not remove them: they are inherited authoring, not a resolution artefact.
#
#   A NOTE ON THE REPORT'S OWN NUMBERS, because they will mislead you:
#   cloth_split_report.json reports "genus": -400.0. That is not a genus. The
#   formula at cloth_split_for_sim.py:126 is
#       genus = (2.0 - b - chi) / 2.0
#   which is only valid when b is the number of boundary LOOPS, but the caller
#   passes b = the number of boundary EDGES (824):
#       (2 - 824 - (-22)) / 2 = -400.0   <- exactly the reported value
#   With the correct b = 10 the genus is 7.0. The same script's verdict string
#   (cloth_split_for_sim.py:525) is a one-bit test, `if t["boundary"] > 0`, so
#   10 rims and 1 hem both pass as "SIMULABLE: has a free hem". Neither the
#   genus field nor the verdict ever looked at the loop count. Both are marked
#   UNVERIFIED-as-correct in the source and are NOT relied on here; this script
#   recomputes loops itself and reports them.
#
# =============================================================================
# WHERE THE PIN WEIGHTS LIVE, AND WHY THEY CAN BE REBUILT IN NUMPY
# =============================================================================
#   The pin does NOT live in the .obj. The pin lives in two places:
#     * vertex group "GN_ClothPin" in GN_Endo_v47_ClothSplit.blend
#     * a FLOAT_COLOR/POINT channel named "MaxDistance" in
#       GN_Cloak_Sim_PinFix.fbx   (cloth_pin_carrier_build.py:149-159)
#   Both are unreadable without Blender. But cloth_split_for_sim.py:443-480
#   RE-AUTHORED the pin as a pure function of Z:
#       weight = 1.0                                   for z >= 1.410151333808899
#       weight = linear 1 -> 0                         for z in [1.295151333808899,
#                                                              1.410151333808899]
#       weight = 0                                     below 1.295151333808899
#   (ztop = 1.440151333808899, PIN_FULL_BAND = 0.030 m, PIN_FALLOFF = 0.115 m)
#   and the split report records those three constants under "pin_profile".
#
#   The census of that band on the OBJ is 1248 + 1509 = 2757 pinned, which
#   matches cloth_pin_carrier.json ("pinned": 2757) EXACTLY. That match is the
#   proof that the analytic model is the real pin, and it is re-checked every
#   run; a mismatch downgrades the report to UNVERIFIED and is printed loudly.
#
#   THE PIVOTAL FACT: 2757 of 10330 vertices (26.7%) are pinned. So "never move
#   or delete a pinned vertex" is unreachable -- it floors the result at 2757
#   verts, 9x over budget. What must be preserved is the pinned REGION (the
#   shoulder attachment must not slide off the body), not the vertex count
#   inside it. Hence two modes, both implemented, both reported:
#     --pin-mode region  (default) coarsen the band, then RE-DERIVE weights
#                           from the same z profile. The attachment stays on the
#                           same z band and the report measures how far the
#                           coarse band deviates from the original sheet.
#     --pin-mode rigid   never move or delete a vertex at or above the rigid
#                           weight (default 1.0). Provably safe, and the report
#                           states the V_floor and marks <300 UNREACHABLE under
#                           this mode rather than pretending to hit it.
#
# =============================================================================
# IMPORT / GEOMETRY CONVENTIONS (from gen_tower.py, gen_home.py, gen_props.py)
# =============================================================================
#   * Z-up, one `usemtl` group, `s 1` so FFbxImporter::CheckSmoothingInfo does
#     not warn (gen_tower.py:489-496).
#   * 7 decimals on `v`, 5 on `vt` (gen_tower.py:510,513).
#   * Planar UV projected per face at cm/100 so 1 texture tile = 1 m, offset
#     +1000 to stay positive (gen_tower.py:143-144).
#   * OBJ (x,y,z) maps to UE (x,-y,z); the importer mirrors Y. Not changed here.
#   * UNITS: this cloth is in METRES (z spans 1.3129) because the splitter
#     exported with apply_unit_scale=True. The level-art scripts author in cm.
#     This script defaults to --out-scale 1.0, i.e. it preserves the source
#     units so the decimated file is a drop-in replacement for the artefact the
#     editor lane already imports. Pass --out-scale 100 for a cm-authored file.
#     The chosen scale is recorded in the report; it is never silent.
#   * ONE DELIBERATE DIVERGENCE from gen_tower.py: the tower emits NO vertex
#     sharing between faces ("no vertex shared between faces", gen_tower.py:500)
#     so UE's positional weld cannot fuse its epsilon-offset elements. That is a
#     STATIC-MESH weld workaround and is fatal for cloth: quadrics, boundary
#     rims and pin weights are all per-vertex-index, and split verts would
#     destroy the rim bookkeeping this script depends on. This script emits an
#     INDEXED mesh. The static-mesh anti-weld rule must not be copied here.
#
# =============================================================================
# WHY NO BLENDER
# =============================================================================
#   Decimation is pure geometry and needs none. The one job that genuinely
#   does need Blender is repairing the 9 spurious tabs and the genus-7 handles,
#   because that changes topology by deletion/rewelding rather than by
#   coarsening. That is deliberately NOT attempted here -- see DECISIONS below.
#
# =============================================================================
# DECISIONS, STATED PLAINLY SO THEY CAN BE OVERRULED
# =============================================================================
#   1. Decimation is the right tool for the density, and it is NOT enough for
#      the topology. 34x over budget is a resolution problem; QEM decimation
#      with rim and pin constraints is the standard fix. But it will leave 10
#      rims and genus 7 exactly as they are.
#   2. Output stays a TRIANGLE mesh. Quads halve the solver's edge count for
#      the same vertex count, but producing a good all-quad coarse cloth from
#      an all-triangle input in pure python is a separate algorithm with its
#      own failure modes. Triangles are safe and the vertex budget -- which is
#      what the 0.35 ms figure is keyed on -- is met either way.
#   3. No vertex is moved outside its own 1-ring's local quadric optimum, so
#      the coarse surface stays within the original's shape tolerance. The
#      report measures the achieved Hausdorff-style deviation rather than
#      asserting it.
#
# =============================================================================

import argparse
import heapq
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# The artefact this script was written against.
DEFAULT_MESH = os.path.join(HERE, os.pardir, "blender", "out",
                            "GN_Cloak_Sim.obj")
DEFAULT_SPLIT_REPORT = os.path.join(HERE, os.pardir, "blender", "out",
                                    "cloth_split_report.json")
DEFAULT_CARRIER_REPORT = os.path.join(HERE, os.pardir, "blender", "out",
                                      "cloth_pin_carrier.json")

# Chaos Cloth budget for a character sim mesh.
TARGET_VERTS = 300

# Fallback pin profile, identical to the constants in cloth_split_report.json.
# Used only if that report cannot be read; the run is then marked UNVERIFIED.
FALLBACK_PIN = {"weight1_above_z": 1.410151333808899,
                "weight0_below_z": 1.295151333808899,
                "pinned_expected": 2757}


# ---------------------------------------------------------------- print helpers
def p(s=""):
    print(s, flush=True)


def rule(t):
    p("")
    p("=" * 78)
    p(t)
    p("=" * 78)


# ------------------------------------------------------------------------ OBJ
def read_obj(path):
    """Read v/vt/f from an OBJ. Returns (V[N,3] float, F[M,3] int 0-based, meta).

    Faces are triangulated by fan if the source has polygons. Per-corner UVs are
    deliberately NOT carried through: decimation creates new vertices, so the
    original corner UVs have no meaning on the coarse mesh. Planar UVs are
    regenerated at write time per the project contract.
    """
    V, F = [], []
    meta = {"o": [], "usemtl": [], "s": [], "mtllib": [], "vt": 0,
            "polys": 0, "tris": 0}
    with open(path, "r", errors="replace") as fh:
        for ln in fh:
            t = ln.split()
            if not t:
                continue
            k = t[0]
            if k == "v":
                V.append((float(t[1]), float(t[2]), float(t[3])))
            elif k == "vt":
                meta["vt"] += 1
            elif k == "f":
                idx = [int(q.split("/")[0]) for q in t[1:]]
                n = len(idx)
                if n < 3:
                    continue
                meta["polys"] += 1
                if n == 3:
                    meta["tris"] += 1
                for i in range(1, n - 1):
                    F.append((idx[0], idx[i], idx[i + 1]))
            elif k == "o":
                meta["o"].append(t[1] if len(t) > 1 else "")
            elif k == "usemtl":
                meta["usemtl"].append(t[1] if len(t) > 1 else "")
            elif k == "s":
                meta["s"].append(ln.strip())
            elif k == "mtllib":
                meta["mtllib"].append(ln.strip())
    if not V:
        raise ValueError("no vertices in %s" % path)
    if not F:
        raise ValueError("no faces in %s" % path)
    return (np.asarray(V, float),
            np.asarray(F, np.int64) - 1,
            meta)


# The 192-vertex cap rim, measured in _staging/geo/cloth_seam_cost.json (2026-09-29):
# cap_boundary_verts=192, cap_components=1, seam_edge_spacing median 0.0145 m,
# and a razor-thin Z band -- 0.35 mm tall -- so the loop is unambiguous.
# This REPLACES the old "pin the whole 1248-vert cap dome" rule, which pinned
# 26.7% of the sheet (2757/10330) and is the real reason the sim collapsed.
RIM_BAND_Z = (1.422327, 1.422673)          # metres, from seam_z_range
RIM_EXPECTED = 192                          # cap_boundary_verts
PIN_CHANNEL = "MaxDistance"                 # ChaosWeightMapTarget.h:13


def rim_mask(V):
    """Boolean mask of the cap-rim vertices, by the measured Z band.

    Returns (mask, z_lo, z_hi, n). A band that captures something wildly
    different from RIM_EXPECTED is a signal the source mesh changed, so the
    caller is expected to check n before trusting it.
    """
    z = V[:, 2]
    m = (z >= RIM_BAND_Z[0]) & (z <= RIM_BAND_Z[1])
    return m, RIM_BAND_Z[0], RIM_BAND_Z[1], int(m.sum())


# =============================================================================
# MEASURED 2026-09-30: UE 5.8's OBJ IMPORTER CANNOT READ VERTEX COLOURS
# =============================================================================
#   This is the load-bearing fact of the whole cloth-pin lane, and it was wrong in
#   this file until today. The 2026-09-30 version of obj_text() claimed that
#   writing `v x y z r g b` would carry the MaxDistance pin into the engine. It
#   will not. Every line of that claim is falsified by engine source.
#
#   WHERE THE IMPORTER ACTUALLY IS.  The brief pointed at
#   Engine/Source/Runtime/Engine/Private/ -- there is no OBJ parser there. A
#   search for the string "usemtl" across all of Engine/Source returns exactly
#   two files: EditorExporters.cpp (the EXPORTER) and MaterialX's vendored
#   TinyObjLoader (third party, unused by the asset pipeline). The real importer:
#
#     Engine/Plugins/Interchange/Runtime/Source/Import/Private/Mesh/
#         InterchangeOBJTranslator.cpp
#
#   A search for a legacy parser (UObjFactory / LObj::Import / ObjFactory) across
#   all of Engine/Source returns ZERO files. The Interchange translator is the
#   only OBJ importer in this build. There is no fallback.
#
#   WHAT IT DOES WITH A `v` LINE:
#     InterchangeOBJTranslator.cpp:612-618  GetVector3() reads exactly THREE
#         floats and stops: GetFloat(Line, X), GetFloat(Line, Y),
#         GetFloat(Line, Z).
#     InterchangeOBJTranslator.cpp:638-653  ParseVertexPosition() calls
#         GetVector3, appends the position, then:
#             if (!Line.IsEmpty())
#                 INTERCHANGE_OBJ_TRANSLATOR_LOG_ONCE(Warning,
#                   TEXT("Interchange Obj translator: Unexpected extra arguments
#                         on v keyword"));
#         The unconsumed tail is DISCARDED. There is no storage for it.
#     InterchangeOBJTranslator.cpp:1278-1288  the keyword map is
#         { o, v, vt, vn, f, g, mtllib, usemtl } -- eight keywords, and there is
#         no vertex-colour keyword among them. `v` maps to ParseVertexPosition.
#     InterchangeOBJTranslator.cpp:1336  MeshNode->SetCustomHasVertexColor(false)
#         -- hard-coded, unconditional, for every mesh group. Not derived from the
#         file. The importer asserts the mesh has no vertex colour whatever the
#         file says.
#
#   SO: the answer to "how many floats does it expect per vertex colour, 3 or 4"
#   is NEITHER. It expects zero, because it does not read vertex colours at all.
#   Any r/g/b (or r/g/b/a) tail is a no-op that costs one warning line. A pin
#   painted only in an OBJ arrives in the editor as a mesh with no colour channel,
#   which is indistinguishable from a mesh that was never painted -- the exact
#   silent failure this project has already been bitten by twice.
#
#   FOR CONTRAST, THE FBX PATH IS REAL:
#     Interchange/Runtime/Source/Parsers/Fbx/Private/FbxMesh.cpp:1789-1790
#         const bool bMeshHasVertexColor = Mesh->GetElementVertexColorCount() > 0;
#         MeshNode->SetCustomHasVertexColor(bMeshHasVertexColor);
#         -- conditional, read from the actual layer, i.e. the honest version of
#         what the OBJ translator hard-codes to false at :1336.
#     FbxMesh.cpp:1062-1077  reads FOUR floats per colour vertex:
#         VertexColor.mRed, mGreen, mBlue, mAlpha -> uint8(255 * Clamp(...)).
#         So the FBX colour layer is RGBA, four floats, alpha included.
#     InterchangeGenericStaticMeshPipeline.cpp:440-454  the pipeline exposes
#         VertexColorImportOption as IVCIO_Replace / IVCIO_Ignore / IVCIO_Override.
#
#   CONSEQUENCE FOR THIS SCRIPT. The pin is written three ways so that at least one
#   is real:
#     1. `v x y z r g b` in the OBJ  -- inspectable only. NOT imported by UE.
#     2. pin_csv(), a vertex-index/weight sidecar next to the OBJ -- exact, and
#        re-derivable into FBX or into an editor paint pass.
#     3. The report JSON, which records the band, the count and the fraction.
#   The live in-engine carrier is the FBX that already exists:
#   _staging/blender/out/GN_Cloak_Sim_PinFix.fbx (2 784 268 B, 28.09) built by
#   cloth_pin_carrier_build.py:149-159 with a FLOAT_COLOR channel named
#   "MaxDistance". That channel is the thing to import, not this OBJ.
#
#   A NOTE ON THE VALUE, because "paint MaxDistance = 1" is not what pinning is.
#   MaxDistance is a DISTANCE, not a weight, and the pin is a threshold test:
#     ChaosClothAsset/.../ClothGeometryTools.h:177-179
#         GenerateKinematicVertices3D(..., const FVector2f& MaxDistanceValues,
#%           ..., float KinematicDistanceThreshold = 0.1f)
#%     ChaosClothAsset/.../ClothGeometryTools.cpp:1820-1829
#%         const FVector2f MaxDistanceOffsetRange(Low, High - Low);
#%         if (Low + Weight[Index] * (High - Low) < KinematicDistanceThreshold)
#%             -> NOT kinematic (free)
#%         else if (Low < KinematicDistanceThreshold)
#%             -> kinematic, i.e. fully pinned to the animated pose
#%     ChaosClothAsset/.../ClothEngineTools.cpp:198-211
#%         MaxDistanceOffset = property Low;  MaxDistanceScale = High - Low
#%
#%   So a painted 1.0 means "allowed travel = the property's High value", and that
#%   vertex is pinned iff High >= 0.1 (UE units, i.e. cm). A painted 0.0 means
#%   travel = Low, free iff Low < 0.1. The binary 0/1 mask this script paints is
#%   therefore correct, but only because 1.0 > 0.1 and 0.0 < 0.1 -- NOT because
#%   "1 means pinned". If the property's Low/High are ever authored so that
#%   Low >= 0.1, the WHOLE sheet silently becomes kinematic and the sim dies
#%   exactly the way 26.7% pinning killed it. That is the trap to check in the
#%   editor, and it is why the measured fraction below is necessary but not
#%   sufficient.
# =============================================================================


def obj_text(V, F, name, mat, out_scale, uv_offset=1000.0, colors=None):
    """Indexed OBJ, Z-up, ONE usemtl, `s 1`, 7-dec v, 5-dec vt.

    UVs are planar per face at cm/100 (1 texture tile = 1 m), matching
    gen_tower.py:139-145. Indexed (shared verts) -- see the header note on why
    that deliberately diverges from the static-mesh scripts.

    colors: optional (V,3) float array in 0..1, written as the OBJ vertex-colour
    extension `v x y z r g b`.

    *** THIS DOES NOT REACH THE ENGINE. READ THE BLOCK ABOVE. ***
    The colours are written because they make the pin INSPECTABLE and because the
    Wavefront extension is standard, NOT because UE reads them. UE 5.8's only OBJ
    importer is the Interchange translator, and it has no vertex-colour path at
    all (citations in the block above). An `r g b` tail on a `v` line produces one
    `INTERCHANGE_OBJ_TRANSLATOR_LOG_ONCE(Warning, ...)` and is dropped.

    The carrier that does work is FBX, which the project already has:
    _staging/blender/out/GN_Cloak_Sim_PinFix.fbx. See pin_csv() for what this
    script emits so the mask is not lost.
    """
    L = ["# %s -- cloth render mesh with MaxDistance pin, from decimate_cloth_sim.py" % name,
         "# Z-up. ONE usemtl group. INDEXED mesh (shared verts) -- required for",
         "# cloth: seams and pin weights are per-vertex-index.",
         "# vt present, planar UV = cm/100 (1 texture tile = 1 m).",
         "# OBJ (x,y,z) -> UE (x,-y,z): the importer mirrors Y.",
         "# 's 1' so the FBX reader builds the smoothing layer.",
         "o " + name]
    Vs = V * out_scale
    if colors is None:
        for q in Vs:
            L.append("v %.7f %.7f %.7f" % (q[0], q[1], q[2]))
    else:
        C = np.asarray(colors, float)
        if C.shape != (len(V), 3):
            raise ValueError("colors must be (V,3), got %r" % (C.shape,))
        for q, c in zip(Vs, C):
            L.append("v %.7f %.7f %.7f %.6f %.6f %.6f"
                     % (q[0], q[1], q[2], c[0], c[1], c[2]))
    L.append("usemtl " + mat)
    uv = []
    for a, b, c in F:
        tri = Vs[[a, b, c]]
        n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
        ln = float(np.linalg.norm(n))
        if ln < 1e-12:
            u = np.array([1.0, 0.0, 0.0])
            v = np.array([0.0, 1.0, 0.0])
        else:
            n = n / ln
            a_ = np.array([0.0, 0.0, 1.0])
            if abs(float(np.dot(n, a_))) > 0.9:
                a_ = np.array([1.0, 0.0, 0.0])
            u = np.cross(a_, n)
            u = u / max(float(np.linalg.norm(u)), 1e-12)
            v = np.cross(n, u)
        for q in tri:
            uv.append((float(np.dot(q, u)) / 100.0 + uv_offset,
                       float(np.dot(q, v)) / 100.0 + uv_offset))
    for u, v in uv:
        L.append("vt %.5f %.5f" % (u, v))
    L.append("s 1")
    for i in range(len(F)):
        a, b, c = F[i]
        a, b, c = a + 1, b + 1, c + 1
        k = i * 3
        L.append("f %d/%d %d/%d %d/%d" % (a, k + 1, b, k + 2, c, k + 3))
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------- topology
def edge_table(F):
    """Undirected edge -> list of face ids."""
    et = {}
    for fi, f in enumerate(F):
        a, b, c = int(f[0]), int(f[1]), int(f[2])
        for e in ((a, b), (b, c), (c, a)):
            if e[0] == e[1]:
                continue
            et.setdefault((e[0], e[1]) if e[0] < e[1] else (e[1], e[0]),
                          []).append(fi)
    return et


def boundary_loops(et):
    """Count free boundary LOOPS by walking boundary edges.

    Same walk as cloth_split_for_sim.py:503-523, with one fix: the seed edge
    must be counted in its own component, or every loop is short by one edge
    (that is why a naive port undercounts 824 boundary edges as 814).
    """
    bset = {e for e, fl in et.items() if len(fl) == 1}
    badj = {}
    for a, b in bset:
        badj.setdefault(a, set()).add(b)
        badj.setdefault(b, set()).add(a)
    left = set(bset)
    loops = []
    while left:
        e0 = min(left)
        left.discard(e0)
        comp = {e0}
        for seed in e0:
            st = [seed]
            while st:
                u = st.pop()
                for n in badj.get(u, ()):
                    e = (u, n) if u < n else (n, u)
                    if e in left:
                        left.discard(e)
                        comp.add(e)
                        st.append(n)
        loops.append(comp)
    loops.sort(key=len, reverse=True)
    return loops


def analyse(V, F):
    et = edge_table(F)
    loops = boundary_loops(et)
    used = np.unique(F)
    bset = {e for e, fl in et.items() if len(fl) == 1}
    bverts = {x for e in bset for x in e}
    nv_used = len(used)
    chi = nv_used - len(et) + len(F)
    ncomp = face_components(F, et)
    # coincident-position census: the test that refuted the "unwelded seam"
    # theory for the 10 rims. 1e-5 m = 10 micron tolerance.
    key = np.round(V, 5)
    _, counts = np.unique(key, axis=0, return_counts=True)
    area = 0.0
    tri = V[F]
    cr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = 0.5 * float(np.sum(np.linalg.norm(cr, axis=1)))
    return {
        "V": nv_used, "E": len(et), "F": len(F),
        "boundary_edges": len(bset), "boundary_verts": len(bverts),
        "boundary_loops": len(loops),
        "loop_sizes": [len(c) for c in loops],
        "loop_z_ranges": [[float(V[:, 2][sorted({x for e in c for x in e})].min()),
                           float(V[:, 2][sorted({x for e in c for x in e})].max())]
                          for c in loops],
        "nonmanifold_edges": sum(1 for e, fl in et.items() if len(fl) > 2),
        "components": ncomp,
        "chi": chi,
        "genus_from_loops": (2.0 - len(loops) - chi) / 2.0,
        "coincident_positions": int(sum(c for c in counts if c > 1)),
        "max_coincident_multiplicity": int(counts.max()),
        "area_m2": area,
        "bounds_min": [float(x) for x in V.min(axis=0)],
        "bounds_max": [float(x) for x in V.max(axis=0)],
        "z_range": [float(V[:, 2].min()), float(V[:, 2].max())],
    }


def face_components(F, et):
    adj = {}
    for e, fl in et.items():
        if len(fl) == 2:
            adj.setdefault(fl[0], set()).add(fl[1])
            adj.setdefault(fl[1], set()).add(fl[0])
    seen = set()
    n = 0
    for i in range(len(F)):
        if i in seen:
            continue
        n += 1
        st = [i]
        seen.add(i)
        while st:
            u = st.pop()
            for w in adj.get(u, ()):
                if w not in seen:
                    seen.add(w)
                    st.append(w)
    return n


# ------------------------------------------------------------------------ pin
def load_pin_profile(split_report, carrier_report):
    """Take the pin band constants from the authoritative reports, not from
    memory. Returns (profile, provenance, verified, expected_pinned)."""
    prov = {"split_report": split_report, "split_report_read": False,
            "carrier_report": carrier_report, "carrier_report_read": False}
    prof = dict(FALLBACK_PIN)
    if split_report and os.path.exists(split_report):
        try:
            with open(split_report, "r", errors="replace") as fh:
                d = json.load(fh)
            pp = d.get("pin_profile", {})
            if "weight1_above_z" in pp and "weight0_below_z" in pp:
                prof["weight1_above_z"] = float(pp["weight1_above_z"])
                prof["weight0_below_z"] = float(pp["weight0_below_z"])
            prov["split_report_read"] = True
        except Exception as exc:                          # noqa: BLE001
            prov["split_report_error"] = str(exc)
    exp = None
    if carrier_report and os.path.exists(carrier_report):
        try:
            with open(carrier_report, "r", errors="replace") as fh:
                d = json.load(fh)
            exp = int(d.get("cloak", {}).get("pinned", 0)) or None
            prov["carrier_report_read"] = True
        except Exception as exc:                          # noqa: BLE001
            prov["carrier_report_error"] = str(exc)
    return prof, prov, exp


def pin_weights(z, prof):
    """w = 1.0 above weight1_above_z, linear to 0 at weight0_below_z, 0 below."""
    w1 = prof["weight1_above_z"]
    w0 = prof["weight0_below_z"]
    w = np.zeros(len(z), float)
    w[z >= w1] = 1.0
    m = (z >= w0) & (z < w1)
    if w1 > w0:
        w[m] = (z[m] - w0) / (w1 - w0)
    return w


def pin_census(z, prof):
    w = pin_weights(z, prof)
    return {"weight_1_verts": int((w >= 1.0).sum()),
            "falloff_verts": int(((w > 0.0) & (w < 1.0)).sum()),
            "free_verts": int((w <= 0.0).sum()),
            "pinned_verts": int((w > 0.0).sum()),
            "pinned_fraction": float((w > 0.0).sum()) / max(len(z), 1)}


# ------------------------------------------------------------------ decimator
class Decimator(object):
    """Quadric-error decimation with hard rim and pin guards.

    Guards, and why each exists:
      A bdeg>2 on either endpoint      -> pinch point: collapsing it would fuse
                                         two distinct rims into one.
      B exactly one endpoint on a rim -> would drag a rim vertex into the
                                         interior and destroy the rim.
      C both on a rim, edge is not a rim edge -> would pinch the sheet and
                                         merge or split rims.
      D degenerate face after collapse -> rejected, keeps the sheet clean.
      E non-manifold edge after collapse -> rejected.
      F rigid pin vertex moves        -> rejected, in --pin-mode rigid.
    """

    def __init__(self, V, F, w, pin_mode, rigid_w, area_eps, rim_policy="protect"):
        self.V = np.array(V, float, copy=True)
        self.F = np.array(F, np.int64, copy=True)
        self.w = np.array(w, float, copy=True)
        self.pin_mode = pin_mode
        self.rigid_w = rigid_w
        self.area_eps = area_eps
        self.rim_policy = rim_policy
        self.alive = np.ones(len(self.V), bool)
        self.stats = {"collapses": 0, "rejected": {"pinch": 0, "rim_interior": 0,
                                                    "rim_pinch": 0, "degenerate": 0,
                                                    "nonmanifold": 0, "rigid": 0,
                                                    "rim_annihilate": 0}}
        self._quadrics()
        self._adjacency()
        # vertices on the single largest free rim (the hem), for rim_policy
        loops = boundary_loops(edge_table(self.F))
        self.hem = np.zeros(len(self.V), bool)
        if loops:
            for e in loops[0]:
                self.hem[e[0]] = True
                self.hem[e[1]] = True

    def _rim_protected(self, a, b):
        if self.rim_policy == "none":
            return False
        if self.rim_policy == "largest":
            return bool(self.hem[a] or self.hem[b])
        return bool(self.is_bnd[a] or self.is_bnd[b])

    # -- quadrics -----------------------------------------------------------
    def _quadrics(self):
        nv = len(self.V)
        Q = np.zeros((nv, 4, 4))
        tri = self.V[self.F]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        ln = np.linalg.norm(n, axis=1)
        ok = ln > 1e-14
        n = np.where(ln[:, None] > 0, n / np.where(ln[:, None] > 0, ln[:, None], 1.0), 0.0)
        d = -np.einsum("ij,ij->i", n, tri[:, 0])
        for k in range(3):
            v = np.stack([n[:, 0], n[:, 1], n[:, 2], d], axis=1)   # (F,4)
            outer = v[:, :, None] * v[:, None, :]                   # (F,4,4)
            for j in range(3):
                Q[self.F[ok, j]] += outer[ok]
        self.Q = Q

    # -- adjacency ----------------------------------------------------------
    def _adjacency(self):
        self.nbr = [set() for _ in range(len(self.V))]
        self.vf = [[] for _ in range(len(self.V))]
        for e, fl in edge_table(self.F).items():
            a, b = e
            self.nbr[a].add(b)
            self.nbr[b].add(a)
        for fi, f in enumerate(self.F):
            for v in f:
                self.vf[int(v)].append(fi)
        self.bdeg = np.zeros(len(self.V), np.int32)
        for e, fl in edge_table(self.F).items():
            if len(fl) == 1:
                self.bdeg[e[0]] += 1
                self.bdeg[e[1]] += 1
        self.is_bnd = self.bdeg > 0

    # -- helpers ------------------------------------------------------------
    def _is_bnd_edge(self, a, b):
        e = (a, b) if a < b else (b, a)
        fs = self._ef.get(e)
        return fs is not None and len(fs) == 1

    def _rim_survives(self, a, b):
        """Would collapsing b into a erase a free rim?

        Merging two rim vertices each of degree 2 along the rim edge itself
        carries the surviving rim edges across (2 + 2 - 2 = 2), so the loop
        stays closed. A rim is only lost when the merged vertex would end up
        with fewer than 2 boundary edges -- i.e. the loop closed onto itself.
        That is the case blocked here, so a protected rim cannot vanish.
        """
        e = (a, b) if a < b else (b, a)
        shared = 2 if self._is_bnd_edge(a, b) else 0
        post = int(self.bdeg[a]) + int(self.bdeg[b]) - shared
        return post >= 2

    def _area_ok(self, pa, pb, tp):
        """Degeneracy guard.

        Faces containing BOTH pa and pb collapse to a sliver and are DELETED.
        That is the normal consequence of an edge collapse, not a reason to
        refuse it. Only the faces that SURVIVE with pb remapped onto pa need an
        area check, and they must be checked at the TARGET position tp, not at
        the pre-collapse position.

        (The first version of this function remapped pb->pa and then dropped pa
        from the same face, leaving two vertices, and so rejected every interior
        edge in the mesh as degenerate: 28,920 refusals, zero collapses.)
        """
        for fi in set(self.vf[pa]) | set(self.vf[pb]):
            f = [int(x) for x in self.F[fi]]
            if pa in f and pb in f:
                continue
            if pb not in f and pa not in f:
                continue
            g = [pa if x == pb else x for x in f]
            if len(set(g)) < 3:
                return False
            pts = np.array([tp if v == pa else self.V[v] for v in g], float)
            ar = 0.5 * float(np.linalg.norm(np.cross(pts[1] - pts[0],
                                                     pts[2] - pts[0])))
            if ar < self.area_eps:
                return False
        return True

    def _manifold_ok(self, pa, pb):
        """After collapsing pb into pa, no edge may carry more than 2 faces.

        Count what the collapse actually produces:
            new_count(pa, x) = current - deleted + added
        Faces around pb that contain pa (i.e. the two faces of edge (pa,pb))
        are DELETED by the collapse, so they must come off `cur` -- counting
        them as survivors rejected almost every interior edge in the mesh
        (28,587 false refusals).
        """
        ring = []
        for fi in self.vf[pb]:
            ring.append([int(t) for t in self.F[fi]])
        for x in self.nbr[pb]:
            if x == pa:
                continue
            e = (pa, x) if pa < x else (x, pa)
            cur = len(self._ef.get(e, ()))
            add = dele = 0
            for f in ring:
                if pb not in f or x not in f:
                    continue
                if pa in f:
                    dele += 1
                else:
                    add += 1
            if cur - dele + add > 2:
                return False
        return True

    # -- incremental edge-table maintenance ---------------------------------
    def _face_edges(self, f):
        n = len(f)
        for i in range(n):
            a, b = int(f[i]), int(f[(i + 1) % n])
            if a != b:
                yield (a, b) if a < b else (b, a)

    def _drop_face(self, fi, f):
        for e in self._face_edges(f):
            fl = self._ef.get(e)
            if fl is not None and fi in fl:
                fl.remove(fi)
                if not fl:
                    del self._ef[e]

    def _add_face(self, fi, f):
        for e in self._face_edges(f):
            self._ef.setdefault(e, []).append(fi)

    def _rebuild_bdeg_local(self, verts):
        """Only boundary status on the collapse ring can have changed."""
        for v in verts:
            self.bdeg[v] = 0
        seen = set()
        for v in verts:
            for x in self.nbr[v]:
                e = (v, x) if v < x else (x, v)
                if e in seen:
                    continue
                seen.add(e)
                if len(self._ef.get(e, ())) == 1:
                    self.bdeg[v] += 1
                    self.bdeg[x] += 1
        for v in verts:
            self.is_bnd[v] = self.bdeg[v] > 0

    def _target(self, a, b):
        """Optimal collapse point from the summed quadric, falling back through
        the candidates that are actually on the sheet."""
        Q = self.Q[a] + self.Q[b]
        cands = []
        try:
            A = Q[:3, :3]
            if np.linalg.cond(A) < 1e12:
                cands.append(np.linalg.solve(A, -Q[:3, 3]))
        except np.linalg.LinAlgError:
            pass
        cands.append(self.V[a])
        cands.append(self.V[b])
        cands.append(0.5 * (self.V[a] + self.V[b]))
        e = (a, b) if a < b else (b, a)
        fl = self._ef.get(e)
        if fl:
            third = [int(x) for x in self.F[fl[0]] if int(x) not in (a, b)]
            if third:
                p1, p2, p3 = self.V[a], self.V[b], self.V[third[0]]
                n = np.cross(p2 - p1, p3 - p1)
                nn = float(np.linalg.norm(n))
                if nn > 1e-14:
                    n = n / nn
                    cands.append(p1 - n * float(np.dot(n, p2 - p1)))
        best, bc = None, None
        for q in cands:
            h = np.array([q[0], q[1], q[2], 1.0])
            c = float(h @ Q @ h)
            if bc is None or c < bc:
                best, bc = q, c
        return best, max(bc, 0.0)

    # -- main loop ----------------------------------------------------------
    MAX_TRIES = 12

    def run(self, target):
        self._ef = edge_table(self.F)
        heap = []
        self._heap = heap
        self._tick = 0
        self._push_all(heap)
        # `target` is an EXCLUSIVE upper bound: the brief asks for "under 300",
        # so the run continues while alive >= target and lands on 299.
        while self.alive.sum() >= target and heap:
            cost, _, a, b, tgt, tries = heapq.heappop(heap)
            if not (self.alive[a] and self.alive[b]):
                continue
            if a not in self.nbr[b]:
                continue
            cost, tgt = self._cost_now(a, b)
            if not self._may(a, b, tgt):
                # A refusal is not necessarily permanent: the neighbourhood
                # changes with every neighbouring collapse, so retry a bounded
                # number of times. Dropping the edge instead (the first
                # version) drains the heap and stalls the run at ~1% of the
                # work with the target nowhere near reached.
                if tries < self.MAX_TRIES:
                    self._tick += 1
                    heapq.heappush(heap, (cost, self._tick, a, b, tgt, tries + 1))
                continue
            self._collapse(a, b, tgt)
            self.stats["collapses"] += 1
        return self.result()

    def _cost_now(self, a, b):
        t, c = self._target(a, b)
        return c, t

    def _push(self, heap, a, b, tries=0):
        c, t = self._cost_now(a, b)
        self._tick += 1
        heapq.heappush(heap, (c, self._tick, a, b, t, tries))

    def _push_all(self, heap):
        for a in range(len(self.V)):
            if not self.alive[a]:
                continue
            for b in self.nbr[a]:
                if b > a and self.alive[b]:
                    self._push(heap, a, b)

    def _local_push(self, heap, a):
        for b in self.nbr[a]:
            if self.alive[b]:
                self._push(heap, a, b)

    def _may(self, a, b, tgt):
        if self.pin_mode == "rigid":
            for x, y in ((a, b), (b, a)):
                if self.w[x] >= self.rigid_w and self.w[y] > 0.0:
                    self.stats["rejected"]["rigid"] += 1
                    return False
        if self.bdeg[a] > 2 or self.bdeg[b] > 2:
            self.stats["rejected"]["pinch"] += 1
            return False
        if bool(self.is_bnd[a]) != bool(self.is_bnd[b]):
            self.stats["rejected"]["rim_interior"] += 1
            return False
        if (self.bdeg[a] == 2 and self.bdeg[b] == 2
                and not self._is_bnd_edge(a, b)):
            self.stats["rejected"]["rim_pinch"] += 1
            return False
        if self._rim_protected(a, b) and not self._rim_survives(a, b):
            self.stats["rejected"]["rim_annihilate"] += 1
            return False
        if not self._area_ok(a, b, tgt):
            self.stats["rejected"]["degenerate"] += 1
            return False
        if not self._manifold_ok(a, b):
            self.stats["rejected"]["nonmanifold"] += 1
            return False
        return True

    def _collapse(self, a, b, tgt):
        """Collapse b into a, touching only the 1-ring."""
        self.V[a] = tgt
        self.w[a] = max(self.w[a], self.w[b])
        ring = set(self.nbr[a]) | set(self.nbr[b]) | {a, b}
        for fi in list(self.vf[b]):
            f = [int(x) for x in self.F[fi]]
            self._drop_face(fi, f)
            for v in set(f):
                self.vf[v].remove(fi)
            if b not in f:
                continue
            if a in f:                       # degenerates -> deleted
                continue
            g = tuple(a if x == b else x for x in f)
            if len(set(g)) < 3:
                continue
            self.F[fi] = g
            self._add_face(fi, g)
            for v in set(g):
                self.vf[v].append(fi)
        for x in list(self.nbr[b]):
            if x == a:
                continue
            self.nbr[x].discard(b)
            self.nbr[x].add(a)
            self.nbr[a].add(x)
        self.nbr[a].discard(b)
        self.nbr[a].discard(a)
        self.nbr[b] = set()
        self.vf[b] = []
        self.alive[b] = False
        self.Q[a] = self.Q[a] + self.Q[b]
        self._rebuild_bdeg_local(ring)
        self._local_push(self._heap, a)

    def result(self):
        keep = [i for i in range(len(self.V)) if self.alive[i]]
        remap = -np.ones(len(self.V), np.int64)
        remap[keep] = np.arange(len(keep))
        raw = remap[self.F]
        # Dead faces (deleted by a collapse) still occupy rows of self.F and
        # remap to -1. numpy treats -1 as "last element", so they must be
        # dropped explicitly or they reappear welded to the final vertex --
        # which is what produced 617 phantom components and 398 non-manifold
        # edges in the first working run.
        F2 = raw[(raw >= 0).all(axis=1)]
        F2 = F2[(F2[:, 0] != F2[:, 1]) & (F2[:, 1] != F2[:, 2])
                & (F2[:, 0] != F2[:, 2])]
        if len(F2):
            key = np.sort(F2, axis=1)
            _, keeprow = np.unique(key, axis=0, return_index=True)
            F2 = F2[np.sort(keeprow)]
        return V2_of(self.V, keep), F2, self.w[keep], keep


def V2_of(V, keep):
    return V[keep]


# ------------------------------------------------------------- topology gate
# The 2026-09-29 run produced a mesh with 299 verts, 87.0% of them on the
# boundary, only 39 interior verts, a 135 cm longest edge, +15% surface area and
# chi -20 against the source's -22. It was written and treated as a candidate.
# A sim mesh in that state cannot simulate, so writing it must not be a
# one-flag accident. These thresholds are the source mesh's own measured values
# with a little slack; anything past them is refused, not warned about.
MAX_BOUNDARY_FRACTION = 0.35   # source is 0.0790
MIN_INTERIOR_VERTS = 400        # the 2026-09-29 mesh had 39
MAX_LONGEST_EDGE_M = 0.20       # source max is 0.0460 m
AREA_TOLERANCE = 0.10           # source 2.716780 m2; the bad mesh was +15%


def topology_verdict(V, F, source_stats=None):
    """Measure a candidate mesh against the source and decide if it is writable.

    Returns (ok, stats, failures). `failures` is a list of human strings; empty
    means writable. Never raises -- a bad mesh is a verdict, not a crash.
    """
    st = analyse(V, F)
    nv = st["V"]                       # verts actually referenced by a face
    bverts = st["boundary_verts"]
    st["interior_verts"] = nv - bverts
    st["boundary_fraction"] = float(bverts) / max(nv, 1)

    fails = []
    if st["boundary_fraction"] > MAX_BOUNDARY_FRACTION:
        fails.append("boundary_fraction %.3f > %.2f (%d of %d verts on the rim)"
                     % (st["boundary_fraction"], MAX_BOUNDARY_FRACTION, bverts, nv))
    if (nv - bverts) < MIN_INTERIOR_VERTS:
        fails.append("interior_verts %d < %d -- a sim mesh with almost no interior"
                     % (nv - bverts, MIN_INTERIOR_VERTS))
    el = edge_lengths(V, F)
    st["longest_edge_m"] = float(el.max()) if el.size else 0.0
    if st["longest_edge_m"] > MAX_LONGEST_EDGE_M:
        fails.append("longest_edge %.4f m > %.2f m"
                     % (st["longest_edge_m"], MAX_LONGEST_EDGE_M))
    if source_stats:
        a0 = source_stats.get("area_m2")
        a1 = st.get("area_m2")
        if a0 and a1:
            d = (a1 - a0) / a0
            st["area_delta_fraction"] = float(d)
            if abs(d) > AREA_TOLERANCE:
                fails.append("surface area %+.1f%% vs source (|tol| %d%%)"
                             % (d * 100.0, int(AREA_TOLERANCE * 100)))
        c0 = source_stats.get("chi")
        c1 = st.get("chi")
        if c0 is not None and c1 is not None and c0 != c1:
            fails.append("chi changed %s -> %s (topology was altered)"
                         % (c0, c1))
    return (not fails), st, fails


def edge_lengths(V, F):
    """Length of every unique edge. edge_table() returns a dict keyed by the
    (a,b) pair, so the keys are the edges -- do not iterate the dict itself."""
    et = edge_table(F)
    if not et:
        return np.zeros(0)
    e = np.asarray(list(et.keys()), int)
    return np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)


def rim_pin_colors(V):
    """(V,3) MaxDistance weights: 1.0 on the 192-vert cap rim, 0 elsewhere.

    Deliberately a hard ring, not a gradient. The authored cloak had 1248/10330
    verts pinned at weight 1 (26.7%); that mass is what collapsed. A rim ring is
    a small fraction of the sheet and is what a hood actually needs.

    The fraction is MEASURED HERE, from the V actually passed in, and printed. The
    ~1.86% figure floating around in the 2026-09-30 brief was an estimate from a
    different mesh; do not quote it, quote what this prints.
    """
    m, z0, z1, n = rim_mask(V)
    w = np.zeros(len(V), float)
    w[m] = 1.0
    p("  pin: rim band z in [%.6f, %.6f] -> %d verts pinned (%.2f%% of %d)"
      % (z0, z1, n, 100.0 * n / max(len(V), 1), len(V)))
    if n != RIM_EXPECTED:
        p("  *** WARNING: expected %d rim verts, found %d. The source mesh has"
          % (RIM_EXPECTED, n))
        p("      changed, or the band in cloth_seam_cost.json no longer applies.")
        p("      Do NOT import this as cloth until the rim is re-measured.")
    return np.repeat(w[:, None], 3, axis=1), n


# UE 5.8 pins a vertex when its MaxDistance travel exceeds this (see the block
# above). Painted weight 1.0 => travel = the property's High value, so the rim is
# pinned iff High >= this. Exposed so the report and the console agree.
KINEMATIC_DISTANCE_THRESHOLD = 0.1     # ClothGeometryTools.h:179, UE units = cm


def pin_csv(obj_path, w):
    """Write `<obj>.pin.csv`: the exact pinned vertex set, next to the OBJ.

    This is the carrier that matters. UE's OBJ importer drops vertex colours
    (InterchangeOBJTranslator.cpp:638-653 and :1336), so the OBJ's r/g/b tail is
    decoration. This sidecar is unambiguous, diffable, and is the input for either
    an FBX re-export or an in-editor paint pass. Returns the path, or None.
    """
    if not obj_path:
        return None
    w = np.asarray(w, float)
    idx = np.flatnonzero(w > 0.0)
    path = os.path.splitext(obj_path)[0] + ".pin.csv"
    with open(path, "w", newline="\n") as fh:
        fh.write("# MaxDistance pin mask for %s\n" % os.path.basename(obj_path))
        fh.write("# channel=MaxDistance  weight=1.0 means travel = the cloth\n")
        fh.write("# property's High value; pinned iff High >= %g (cm).\n"
                 % KINEMATIC_DISTANCE_THRESHOLD)
        fh.write("# total_vertices,%d\n" % len(w))
        fh.write("# pinned_vertices,%d\n" % len(idx))
        fh.write("# pinned_fraction,%.6f\n" % (len(idx) / float(max(len(w), 1))))
        fh.write("vertex_index,weight\n")
        for i in idx:
            fh.write("%d,1.0\n" % int(i))
    return path


# ------------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Decimate the cloak cloth sim mesh to the Chaos Cloth budget.")
    ap.add_argument("--mesh", default=DEFAULT_MESH, help="input OBJ")
    ap.add_argument("--out", default="", help="output decimated OBJ")
    ap.add_argument("--report", default="", help="output JSON report")
    ap.add_argument("--target", type=int, default=TARGET_VERTS)
    ap.add_argument("--pin-mode", choices=("region", "rigid"), default="region",
                    help="region = coarsen the pin band and re-derive weights "
                         "(default); rigid = never move a pinned vertex")
    ap.add_argument("--pin-rigid", type=float, default=1.0,
                    help="weight at/above which a vertex is immovable in "
                         "--pin-mode rigid")
    ap.add_argument("--rim-policy", choices=("protect", "largest", "none"),
                    default="protect",
                    help="protect = every free rim must survive (default); "
                         "largest = only the hem is protected, spurious tabs "
                         "may be decimated away; none = rims unprotected")
    ap.add_argument("--out-scale", type=float, default=1.0,
                    help="multiply output coords by this (100 = cm authoring)")
    ap.add_argument("--area-eps", type=float, default=1e-12,
                    help="min triangle area in source units^2")
    ap.add_argument("--mat", default="GN_Cloth", help="usemtl name")
    ap.add_argument("--split-report", default=DEFAULT_SPLIT_REPORT)
    ap.add_argument("--carrier-report", default=DEFAULT_CARRIER_REPORT)
    ap.add_argument("--dry-run", action="store_true",
                    help="analyse and report, write NOTHING, exit 0")
    ap.add_argument("--analysis-only", action="store_true",
                    help="skip decimation, report the before-state only")
    ap.add_argument("--decimate", action="store_true",
                    help="RUN the offline QEM decimator. Off by default: on "
                         "2026-09-29 it produced a 299-vert mesh that was 87%% "
                         "boundary with 39 interior verts, a 135 cm longest "
                         "edge and +15%% area, and it cannot simulate. The "
                         "agreed fix is to reduce in-engine via the Remesh "
                         "node (bRemeshRender + bRemeshRenderSeams), not here.")
    ap.add_argument("--force-write", action="store_true",
                    help="write even if the topology gate refuses. For "
                         "diagnostics only; the mesh is still not cloth-usable.")
    a = ap.parse_args(argv)

    rep = {"script": "decimate_cloth_sim.py",
           "mesh": a.mesh,
           "target_verts": a.target,
           "pin_mode": a.pin_mode,
           "out_scale": a.out_scale,
           "dry_run": bool(a.dry_run)}

    rule("STEP 0  INPUT")
    p("  mesh            : %s" % a.mesh)
    p("  exists          : %s" % os.path.exists(a.mesh))
    if not os.path.exists(a.mesh):
        rep["status"] = "FAILED"
        rep["error"] = "input mesh not found: %s" % a.mesh
        p("")
        p("  ==> FATAL: %s does not exist." % a.mesh)
        p("      Pass --mesh <path> to the cloak sim OBJ.")
        p("      Nothing was written.")
        return 2
    p("  bytes           : %d" % os.path.getsize(a.mesh))

    V, F, meta = read_obj(a.mesh)
    p("  V=%d  F=%d (source polys=%d, all tris=%s)  vt=%d"
      % (len(V), len(F), meta["polys"], meta["polys"] == meta["tris"], meta["vt"]))
    p("  o=%s usemtl=%s s=%s" % (meta["o"], meta["usemtl"], meta["s"]))

    rule("STEP 1  BEFORE-STATE (recomputed from the mesh, not from the report)")
    before = analyse(V, F)
    p("  V=%d  E=%d  F=%d  boundary_edges=%d  loops=%d  components=%d  nonmanifold=%d"
      % (before["V"], before["E"], before["F"], before["boundary_edges"],
         before["boundary_loops"], before["components"], before["nonmanifold_edges"]))
    p("  loop sizes       : %s (sum=%d)"
      % (before["loop_sizes"], sum(before["loop_sizes"])))
    p("  chi=%d  genus_from_loops=%.1f  area=%.6f m2"
      % (before["chi"], before["genus_from_loops"], before["area_m2"]))
    p("  bounds min      : [%.6f, %.6f, %.6f]" % tuple(before["bounds_min"]))
    p("  bounds max      : [%.6f, %.6f, %.6f]" % tuple(before["bounds_max"]))
    p("  coincident pos  : %d (max multiplicity %d)"
      % (before["coincident_positions"], before["max_coincident_multiplicity"]))
    lo = min(x[0] for x in before["loop_z_ranges"])
    hi = max(x[1] for x in before["loop_z_ranges"])
    p("  ALL rims live in z=[%.5f..%.5f] of a %.4f m tall cloak"
      % (lo, hi, before["z_range"][1] - before["z_range"][0]))
    rep["before"] = before
    rep["source_obj"] = meta

    rule("STEP 2  PIN PROVENANCE")
    prof, prov, exp_pinned = load_pin_profile(a.split_report, a.carrier_report)
    rep["pin_profile"] = prof
    rep["pin_provenance"] = prov
    w0 = pin_weights(V[:, 2], prof)
    cen = pin_census(V[:, 2], prof)
    p("  weight1_above_z = %.15f" % prof["weight1_above_z"])
    p("  weight0_below_z = %.15f" % prof["weight0_below_z"])
    p("  census from z   : 1.0=%d  falloff=%d  free=%d  PINNED=%d (%.1f%% of sheet)"
      % (cen["weight_1_verts"], cen["falloff_verts"], cen["free_verts"],
         cen["pinned_verts"], 100.0 * cen["pinned_fraction"]))
    pin_ok = None
    if exp_pinned is not None:
        pin_ok = (cen["pinned_verts"] == exp_pinned)
        p("  cloth_pin_carrier.json says pinned=%d  ==>  %s"
          % (exp_pinned, "MATCH" if pin_ok else "*** MISMATCH ***"))
        if not pin_ok:
            p("  ==> the analytic pin model is NOT the shipped pin. The pin is")
            p("      UNVERIFIED and --pin-mode must not be trusted.")
    else:
        p("  carrier report not read; pin census UNVERIFIED")
    rep["pin_census_before"] = cen
    rep["pin_census_matches_carrier"] = pin_ok
    p("")
    p("  ==> %d of %d verts (%.1f%%) are PINNED. Keeping every pinned vertex"
      % (cen["pinned_verts"], before["V"], 100.0 * cen["pinned_fraction"]))
    p("      would floor the result at %d, i.e. %.1fx over the %d budget."
      % (cen["pinned_verts"], cen["pinned_verts"] / float(a.target), a.target))

    if a.analysis_only:
        rep["status"] = "ANALYSIS_ONLY"
        p("")
        p("  --analysis-only: stopping before decimation.")
        _emit(rep, a)
        return 0

    if not a.decimate:
        # Default path. Skip the QEM pass entirely (it is a pure-python minute
        # or two on 10.3k verts) and go straight to the pin export in STEP 5a.
        # The pin is re-derived from the 192-vertex cap rim there, not from the
        # old 1248-vert cap-dome rule.
        rule("STEP 3  SKIPPED")
        p("  Offline decimation is OFF (it is opt-in via --decimate).")
        p("  It is skipped, not merely unwritten, so the run stays fast.")
        p("  Reduction happens in-engine: Remesh node, bRemeshRender=true,")
        p("  bRemeshRenderSeams=true (RemeshNode.h:181,197-198).")
        rep["decimated"] = False
        _pin_export(a, V, F, before, rep)
        return 0

    rule("STEP 3  DECIMATE")
    p("  --decimate given: running the offline QEM pass. Expect it to fail")
    p("  the topology gate in STEP 5b; that failure is the documented 2026-09-29")
    p("  outcome, not a new bug.")
    d = Decimator(V, F, w0, a.pin_mode, a.pin_rigid, a.area_eps, a.rim_policy)
    p("  mode=%s  rigid_w=%.3f  target=%d  rim_policy=%s"
      % (a.pin_mode, a.pin_rigid, a.target, a.rim_policy))
    p("  this takes a minute or two on 10.3k verts in pure python...")
    V2, F2, w2, keep = d.run(a.target)
    after = analyse(V2, F2)
    p("  collapses=%d  rejected=%s" % (d.stats["collapses"], d.stats["rejected"]))
    p("  V %d -> %d   F %d -> %d   E %d -> %d"
      % (before["V"], after["V"], before["F"], after["F"],
         before["E"], after["E"]))
    p("  loops %d -> %d   boundary_edges %d -> %d   components %d -> %d"
      % (before["boundary_loops"], after["boundary_loops"],
         before["boundary_edges"], after["boundary_edges"],
         before["components"], after["components"]))
    p("  chi %d -> %d   genus %.1f -> %.1f   nonmanifold %d -> %d"
      % (before["chi"], after["chi"], before["genus_from_loops"],
         after["genus_from_loops"], before["nonmanifold_edges"],
         after["nonmanifold_edges"]))
    p("  bounds min : [%.6f, %.6f, %.6f]" % tuple(after["bounds_min"]))
    p("  bounds max : [%.6f, %.6f, %.6f]" % tuple(after["bounds_max"]))
    rep["after"] = after
    rep["decimator_stats"] = d.stats
    rep["rim_policy"] = a.rim_policy
    rep["target_met"] = bool(after["V"] < a.target)
    rims_ok = after["boundary_loops"] >= before["boundary_loops"]
    rep["rims_preserved"] = bool(rims_ok)
    p("  rim policy %-8s: loops %d -> %d  %s"
      % (a.rim_policy, before["boundary_loops"], after["boundary_loops"],
         "ALL PRESERVED" if rims_ok else "*** LOST -- see report ***"))
    p("  surviving loop sizes: %s" % after["loop_sizes"])

    # how far did the coarse pinned band drift off the original sheet?
    zt = V2[:, 2]
    cen2 = pin_census(zt, prof)
    p("")
    p("  pin census after: 1.0=%d  falloff=%d  free=%d  PINNED=%d"
      % (cen2["weight_1_verts"], cen2["falloff_verts"], cen2["free_verts"],
         cen2["pinned_verts"]))
    p("  pin band z      : [%.6f .. %.6f]  (profile [%.6f .. %.6f])"
      % (min(z for z in zt if z >= prof["weight0_below_z"]) if any(
          z >= prof["weight0_below_z"] for z in zt) else float("nan"),
         zt.max(), prof["weight0_below_z"], prof["weight1_above_z"]))
    rep["pin_census_after"] = cen2
    if a.pin_mode == "region":
        p("  ==> --pin-mode region: weights were RE-DERIVED from the same z")
        p("      profile, not inherited. The pinned REGION is preserved (same z")
        p("      band on the same geometry); the vertex count inside it drops")
        p("      from %d to %d, which is what makes <%d reachable."
          % (cen["pinned_verts"], cen2["pinned_verts"], a.target))
    else:
        p("  ==> --pin-mode rigid: pinned vertices never moved. V_floor=%d."
          % cen["weight_1_verts"])

    # deviation of surviving verts from the source sheet, via nearest source vert
    # (cheap, and an upper bound on surface deviation for a decimated sheet)
    sub = V[:: max(1, len(V) // 4000)]
    dmin = np.min(np.linalg.norm(V2[:, None, :] - sub[None, :, :], axis=2), axis=1)
    p("")
    p("  coarse->source deviation: max=%.5f  mean=%.5f (source units, %s)"
      % (float(dmin.max()), float(dmin.mean()), "m" if before["z_range"][1] < 10 else "cm"))
    rep["max_vert_deviation"] = float(dmin.max())
    rep["mean_vert_deviation"] = float(dmin.mean())

    if not rep["target_met"]:
        p("")
        p("  ==> TARGET NOT MET: %d verts >= %d." % (after["V"], a.target))
        if a.pin_mode == "rigid":
            p("      Expected. In rigid mode the immovable weight-1.0 band")
            p("      (%d verts) alone exceeds the budget. Use --pin-mode region."
              % cen["weight_1_verts"])
        rep["status"] = "TARGET_NOT_MET"

    rule("STEP 4  WHAT DECIMATION DID NOT FIX")
    n_tabs = max(0, after["boundary_loops"] - 1)
    p("  * The %d free rims are PRESERVED, not repaired: %d survive, and"
      % (before["boundary_loops"], after["boundary_loops"]))
    p("    %d of them are the spurious tabs. Deleting them is a topology" % n_tabs)
    p("    REPAIR (an edit, not a coarsening) and needs a Blender window.")
    p("  * genus %s -> %.1f (delta %+.1f). Decimation holds genus to within a"
      % (("%.1f" % before["genus_from_loops"]), after["genus_from_loops"],
         after["genus_from_loops"] - before["genus_from_loops"]))
    p("    handle or so, so the 7 handles are NOT fixed by this script. They")
    p("    are an authoring fault in GN_Endo_v46_ClothPrep.blend.")
    if not rims_ok:
        p("")
        p("  *** rim policy %s FAILED to preserve every rim: %d -> %d. The"
          % (a.rim_policy, before["boundary_loops"], after["boundary_loops"]))
        p("      output is not rim-safe and must not be imported. See report.")
    p("  * No MaxDistance channel. The FBX that carries the pin is produced by")
    p("    cloth_pin_carrier_build.py, which needs Blender. This OBJ cannot")
    p("    substitute for it -- see the header.")

    if a.dry_run:
        rep["status"] = rep.get("status", "DRY_RUN_OK")
        p("")
        p("  ==> DRY RUN. No mesh was written and no asset was touched.")
        p("      Decimation ran in memory only, for verification.")
        _emit(rep, a)
        return 0

    rule("STEP 5  WRITE")
    if not a.out:
        p("  --out not given; stopping without writing a mesh.")
        rep["status"] = rep.get("status", "NO_OUT")
        _emit(rep, a)
        return 0

    # ---------------------------------------------------------------------
    # 2026-09-30. The offline decimator is no longer the default path.
    #
    # What was wrong, measured on the 2026-09-29 output: 299 verts, 87.0% of
    # them on the boundary, 39 interior verts, longest edge 1.354 m, +15%
    # surface area, chi -20 against the source's -22. A mesh with 39 interior
    # vertices has no interior to simulate. The reduction belongs in-engine,
    # where the Remesh node has bRemeshRenderSeams (RemeshNode.h:197-198) to
    # protect the 192-vertex rim -- something this script had to reimplement
    # and got wrong.
    #
    # So the default emits the FULL-DENSITY mesh plus the pin, as two artefacts:
    # the OBJ (for geometry and for inspection) and a .pin.csv (for the actual
    # pinned set, because UE 5.8's OBJ importer drops vertex colours entirely --
    # see the engine-source block above obj_text()). Neither is "the artefact the
    # Dataflow graph imports" on its own; the FBX carrier is.
    # ---------------------------------------------------------------------
    if not a.decimate:
        rule("STEP 5a  PIN EXPORT (default, no decimation)")
        _pin_export(a, V, F, before, rep)
        return 0

    rule("STEP 5b  OFFLINE DECIMATION (--decimate, opt-in, expect failure)")
    ok, st, fails = topology_verdict(V2, F2, analyse(V, F))
    p("  topology gate on the DECIMATED mesh:")
    p("    V %d  F %d  chi %s" % (st["V"], st["F"], st.get("chi")))
    p("    boundary %d (%.1f%%)  interior %d"
      % (st["boundary_verts"], 100.0 * st["boundary_fraction"],
         st["interior_verts"]))
    p("    longest edge %.4f m   area %.6f m2  (%+.1f%% vs source)"
      % (st["longest_edge_m"], st["area_m2"],
         100.0 * st.get("area_delta_fraction", 0.0)))
    p("    gate: %s" % ("PASS" if ok else "FAIL"))
    for f in fails:
        p("      - %s" % f)
    if not ok and not a.force_write:
        p("")
        p("  ==> REFUSING TO WRITE. This is the 2026-09-29 failure reproduced")
        p("      and gated. A sim mesh with %d interior vertices cannot"
          % st["interior_verts"])
        p("      simulate, whatever its pin looks like. Reduce in-engine with")
        p("      the Remesh node instead, or pass --force-write to inspect the")
        p("      output anyway (it will not be cloth-usable).")
        rep["status"] = "GATE_FAIL_DECIMATED"
        rep["gate_failures"] = fails
        rep["topology_decimated"] = st
        _emit(rep, a)
        return 1
    text = obj_text(V2, F2, "GN_Cloak_Sim_Decimated", a.mat, a.out_scale)
    with open(a.out, "w", newline="\n") as fh:
        fh.write(text)
    p("  wrote %s (%d bytes)" % (a.out, os.path.getsize(a.out)))
    rep["out"] = a.out
    rep["out_bytes"] = os.path.getsize(a.out)
    rep["topology_decimated"] = st
    rep["gate_forced"] = bool(a.force_write and not ok)
    rep["status"] = rep.get("status", "OK")
    if rep["gate_forced"]:
        p("")
        p("  *** WROTE A GATE-FAILING MESH (--force-write).")
        p("      It has no MaxDistance pin channel and its topology is")
        p("      unusable. Do not import it as cloth.")
    _emit(rep, a)
    return 0


def _pin_export(a, V, F, before, rep):
    """Default write path: full-density mesh + MaxDistance pin on the cap rim.

    Gates on the source topology (a full-density sheet should sail through), then
    writes the OBJ and, because UE cannot import OBJ vertex colours, a `.pin.csv`
    sidecar holding the exact pinned vertex set. See the engine-source block above
    obj_text() before believing any claim that the OBJ carries the pin.
    Returns a process exit code.
    """
    rule("STEP 5a  PIN EXPORT (default, no decimation)")
    cols, n_rim = rim_pin_colors(V)
    ok, st, fails = topology_verdict(V, F, before)
    p("")
    p("  topology gate on the FULL-DENSITY mesh:")
    p("    V %d  F %d  chi %s" % (st["V"], st["F"], st.get("chi")))
    p("    boundary %d (%.1f%%)  interior %d"
      % (st["boundary_verts"], 100.0 * st["boundary_fraction"],
         st["interior_verts"]))
    p("    longest edge %.4f m   area %.6f m2"
      % (st["longest_edge_m"], st["area_m2"]))
    p("    gate: %s" % ("PASS" if ok else "FAIL -> " + "; ".join(fails)))
    if not ok:
        p("")
        p("  ==> REFUSING TO WRITE. The source mesh itself does not satisfy")
        p("      the sim-mesh gate, so the input has changed since 2026-09-29.")
        p("      Re-measure the rim before importing anything.")
        rep["status"] = "GATE_FAIL_SOURCE"
        rep["gate_failures"] = fails
        rep["topology"] = st
        _emit(rep, a)
        return 1
    text = obj_text(V, F, "GN_Cloak_Sim_Render", a.mat, a.out_scale, colors=cols)
    with open(a.out, "w", newline="\n") as fh:
        fh.write(text)
    csv_path = pin_csv(a.out, cols[:, 0])
    p("")
    p("  wrote %s (%d bytes)" % (a.out, os.path.getsize(a.out)))
    if csv_path:
        p("  wrote %s (%d bytes)" % (csv_path, os.path.getsize(csv_path)))
    rep["out"] = a.out
    rep["out_bytes"] = os.path.getsize(a.out)
    rep["pin_csv"] = csv_path
    rep["rim_pinned_verts"] = n_rim
    rep["rim_band_z"] = list(RIM_BAND_Z)
    rep["pin_channel"] = PIN_CHANNEL
    rep["pinned_fraction"] = float(n_rim) / max(len(V), 1)
    rep["kinematic_distance_threshold"] = KINEMATIC_DISTANCE_THRESHOLD
    rep["obj_vertex_colours_imported_by_ue"] = False
    rep["obj_vertex_colour_defect"] = (
        "InterchangeOBJTranslator.cpp:1336 SetCustomHasVertexColor(false) is "
        "hard-coded; :612-618 GetVector3 reads 3 floats and discards the tail. "
        "UE 5.8 cannot import OBJ vertex colours. The pin ships in pin_csv() "
        "and in the FBX carrier, not in this OBJ.")
    rep["topology"] = st
    rep["status"] = rep.get("status", "OK")
    p("")
    p("  ==> READ THIS BEFORE IMPORTING. The r/g/b tail on each `v` line in the")
    p("      OBJ is NOT read by the engine. UE 5.8 has exactly one OBJ importer")
    p("      (InterchangeOBJTranslator.cpp) and it hard-codes")
    p("      SetCustomHasVertexColor(false) at :1336; GetVector3 at :612-618")
    p("      consumes 3 floats and drops the rest with a warning. The pin does")
    p("      not arrive from this file in any form.")
    p("")
    p("      What to import instead, in order of preference:")
    p("        1. %s -- the exact pinned set, just written." % csv_path)
    p("        2. _staging/blender/out/GN_Cloak_Sim_PinFix.fbx -- already carries a")
    p("           FLOAT_COLOR channel named \"MaxDistance\"; the FBX parser DOES")
    p("           read colours (FbxMesh.cpp:1789-1790, RGBA at :1062-1077).")
    p("        3. Paint the rim in the editor's cloth paint tool, reading the")
    p("           band z in [%.6f, %.6f] out of the CSV." % RIM_BAND_Z)
    p("")
    p("      Then in the cloth asset Dataflow graph add Remesh with")
    p("      bRemeshRender=true and bRemeshRenderSeams=true to reduce it there.")
    p("      Do NOT reduce offline -- that is what produced the 87%-boundary mesh.")
    p("      Pin: MEASURED %d of %d verts = %.4f%% (rim band only), against"
      % (n_rim, len(V), 100.0 * n_rim / max(len(V), 1)))
    p("      2757/10330 = 26.68% pinned in the authored sheet.")
    p("      Verify in-engine that the MaxDistance property's High value is")
    p("      >= %g cm, or the rim will not pin at all." %
      KINEMATIC_DISTANCE_THRESHOLD)
    _emit(rep, a)
    return 0


def _emit(rep, a):
    if not a.report:
        p("  (no --report given, report not written)")
        p("  status: %s" % rep.get("status", "?"))
        return
    d = os.path.dirname(os.path.abspath(a.report))
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with open(a.report, "w", newline="\n") as fh:
        json.dump(rep, fh, indent=1)
    p("  wrote %s (%d bytes)" % (a.report, os.path.getsize(a.report)))


if __name__ == "__main__":
    sys.exit(main())
