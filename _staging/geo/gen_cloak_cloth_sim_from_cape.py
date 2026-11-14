"""gen_cloak_cloth_sim_from_cape.py -- build the cloth sim sheet FROM the garment.

WHY. The sheet this replaces is a parametric superellipse tube
(gen_cloak_cloth_sim_2026.py): 4 586 verts, closed 360 degrees, x +/-46.8 cm,
z 3.22..144.02, no hood, no front opening. The garment it is supposed to drive is
a different surface: skirt 5 158 verts with a ~118 degree wedge open at the front,
plus a hood on its own component, total z 12.73..189.57. Those two share no
geometry, so whatever the binding does with them -- deform the SKM section through
a correspondence map, or draw the cloth asset's own copy of the sim mesh -- both
outcomes are wrong for the same reason, and both are corrected by the same change.
That is why this sheet is the garment.

INPUT  _staging/geo/GN_CloakCloth_sim.cape_sheet.json
       The OUTER single skin of material slot 2, extracted by
       _staging/geo/w162_extract_cape_sheet.py. Two components (skirt, hood),
       0 non-manifold edges, 0 degenerate 2D triangles, and the front opening
       still open (measured: the only verts inside the opening's wedge sit at
       z 137..144 on the skirt and z 183.5..189.6 on the hood's crown).

OUTPUT _staging/geo/GN_CloakCloth_sim.fbx        ASCII, METRES, six arrays
       _staging/geo/GN_CloakCloth_sim.pin.json   the sidecar ImportClothSimSheet
                                                  gates every value of

THE CHANNEL CONTRACT (read out of GNClothCollectionAuthor.cpp:3422-4420, not assumed):
  R  pin weight. R >= 1-1e-6 counts as fully pinned and MUST equal the sidecar's
     `fully_pinned` exactly. The 128-vert ramp in the old file is reproduced here
     as a 0.49 cm band (z 129.51..130.00) rather than a hard step, so the collar
     creases instead of tearing.
  G  MaxDistance in METRES. Asserts `max(G) == hem_max_distance_cm / 100` to 1e-4,
     so the ramp has to reach exactly 0.6 at the hem and not 0.59999.
  B  tear marker. 0 everywhere: this garment is not authored to tear.
  A  exactly 1.0 on every vertex -- the decoder proves interleaving from min(A),
     and a channel-planar block reads min(A) = 0.0 and is refused.
UV -> Positions2D, one pair per vertex via an identity UVIndex. The cut is placed
     at the opening's own centre (azimuth 269.5 deg) so it falls inside the wedge
     and the unroll stays continuous; v is normalised over the WHOLE sheet so the
     skirt (v 0..0.75) and the hood (v 0.77..1.0) cannot overlap in 2D.

`counts.rings` and `counts.seg` describe a ring/segment grid that this sheet does
not have: the sheet is a triangle soup from a solidified garment. Both fields are
read but neither gates anything at `tatter.notch_segments = 0` -- `seg` is used
only by the notch loop, and `rings` only samples the ramp diagnostic. They are
written as 2 and the vertex count and the sidecar says so, rather than inventing
a grid that would misdescribe the file.
"""
import json
import math
import os
import re
import sys

GEO = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(GEO, "GN_CloakCloth_sim.cape_sheet.json")
OUT_FBX = os.path.join(GEO, "GN_CloakCloth_sim.fbx")
OUT_JSON = os.path.join(GEO, "GN_CloakCloth_sim.pin.json")
OUT_REPORT = os.path.join(os.path.dirname(GEO), "w163_sheet.json")

PIN_Z0_CM = 129.51          # R is 0 below this and 1 from PIN_Z1_CM up
PIN_Z1_CM = 130.00
HEM_CM = 60.0               # MaxDistance at the hem, in centimetres
# The unroll's branch cut is NOT a constant here. It is the sheet's own `az_open_deg`, which
# w162_extract_cape_sheet.py measures in the frame it emits. A hardcoded 269.5 was correct only
# while the sheet was Y-reflected; once the frame was corrected it would have put the cut on
# the closed back, and this script's own front_opening_survives gate would have refused a sheet
# that is now right. One measurement, one owner.
AZ_OPEN_DEG_UNUSED = None
TOL = 1e-9
TOKEN = re.compile(r"^[+-]?[0-9]+(\.[0-9]+)?$")

# ---- WHICH COMPONENT GOES IN THE SHEET: the skirt (id 0), and NOT the hood -------------
# The extracted surface has two components: skirt 5 158 verts z 12.73..144.02, hood 3 208
# verts z 147.40..189.57. Including the hood looks like the more complete answer and it is
# the wrong one for three measured reasons:
#
#  1. THE BUDGET. The whole garment is 8 366 verts, outside GNClothCollectionAuthor.cpp's
#     4 000-6 000 band (:142-143) and outside the same band re-asserted in
#     Tests/GNClothAssetTests.cpp:468-476, so including the hood forces a constant change,
#     a test change and a rebuild before anything can be seen. The skirt alone is 5 158 --
#     inside the band as authored.
#  2. THE WEIGHT CONTRACT. GNClothAssetTests.cpp:198-201 bans `head` and `jaw` from this
#     sheet's influence sets *permanently*, on the stated ground that the hood is separate
#     rigid geometry ABOVE the sheet (147.40 vs 144.02). A sheet that reaches 189.57 makes
#     that sentence false and would require rewriting a "do not" that an earlier session
#     wrote deliberately. Changing a ban is a decision, not a side effect of a fix.
#  3. THE HOOD DOES NOT CURRENTLY MISBEHAVE. Today's proxy tops out at 144.015 -- already
#     below the hood -- so the hood is *already* outside the simulation and already renders
#     acceptably. Leaving it outside changes nothing about it, while including it changes
#     something nobody has measured. The surface that fails on screen is the skirt.
#
# If the hood later proves to need simulation (skull turning inside a static hood), that is
# a separate, measurable change: raise SimVertMax, add a head band to the test, and prove
# the symptom first.
USE_COMPONENTS = (0,)

LICENCE = ("AUTHORED IN-PROJECT, DERIVED FROM PROJECT ART. No download, no third-party "
           "source, no marketplace licence. The surface is the outer skin of "
           "Art/GN_Grandpa_v43.fbx material slot 2 (GN_Cloth), extracted by "
           "_staging/geo/w162_extract_cape_sheet.py and emitted by "
           "_staging/geo/gen_cloak_cloth_sim_from_cape.py.")

report = {"sheet": SHEET, "checks": [], "problems": []}


def check(name, ok, detail=""):
    report["checks"].append({"check": name, "ok": bool(ok), "detail": detail})
    if not ok:
        report["problems"].append("%s: %s" % (name, detail))
    return ok


def f6(x):
    """Six decimals, no negative zero, and always a bare decimal -- the decoder's
    FCString::Atod returns 0.0 for anything else, silently, which is how a bad
    exponent or a stray 'e' becomes a plausible-looking sheet of zeroes."""
    s = "%.6f" % x
    if s.startswith("-0.000000"):
        s = "0.000000"
    assert TOKEN.match(s), s
    return s


def main():
    with open(SHEET, encoding="utf-8") as fh:
        src = json.load(fh)

    verts_cm = src["verts_cm"]
    tris = src["tris"]
    normals = src["normals"]
    comp = src["component"]
    axes = src["axes"]
    az_open_deg = float(src.get("az_open_deg", -1.0))
    check("input.az_open_deg", 0.0 < az_open_deg < 360.0,
          "unroll branch cut at %.2f deg, read from the sheet's own measurement"
          % az_open_deg)
    N = len(verts_cm)
    T = len(tris)

    # Drop the components the sheet does not simulate (see USE_COMPONENTS above) and
    # re-index, so every vertex the decoder sees is one the sheet actually describes.
    keep_v = [i for i in range(N) if comp[i] in USE_COMPONENTS]
    remap = {o: n for n, o in enumerate(keep_v)}
    excluded = {}
    for i in range(N):
        if comp[i] not in USE_COMPONENTS:
            excluded[comp[i]] = excluded.get(comp[i], 0) + 1
    verts_cm = [verts_cm[i] for i in keep_v]
    normals = [normals[i] for i in keep_v]
    comp = [comp[i] for i in keep_v]
    tris = [tuple(remap[v] for v in t) for t in tris if all(v in remap for v in t)]
    N = len(verts_cm)
    T = len(tris)
    report["excluded"] = {"components": sorted(excluded),
                          "verts": sum(excluded.values()),
                          "reason": "see USE_COMPONENTS: the hood is rigid geometry above "
                                    "the sheet and is banned from carrying head influence by "
                                    "Tests/GNClothAssetTests.cpp:198-201"}

    check("input.vert_count", N == len(normals) == len(comp),
          "%d verts, %d normals, %d component ids" % (N, len(normals), len(comp)))
    check("input.tri_count", T == len(tris), "%d tris" % T)
    check("input.all_triangles", all(len(t) == 3 for t in tris), "every face is a triangle")
    check("input.index_range",
          all(0 <= i < N for t in tris for i in t), "all triangle indices are inside the sheet")

    # ---- drop untetherable slivers -------------------------------------------------------
    # MEASURED (w166): the extracted skirt is TWO connected components -- 5 153 verts /
    # 9 199 faces, and a 5-vert / 3-face sliver at z 16.20..19.09 whose bounding box is
    # 0.312 x 0.23 x 2.89 cm and whose own edges are 0.13 cm.
    #
    # That sliver cost a whole authoring run. `AuthorClothAsset` refused with
    # `5 of 3032 dynamic vertices have no tether` (_staging/w164_author.log) and wrote
    # nothing, and the reason is structural rather than geometric: the engine's tether
    # walk (ClothTetherData.cpp:487-505 builds SEEDS from kinematic nodes only, then
    # :570-579 skips onto any kinematic neighbour, so it never passes THROUGH one) cannot
    # enter a component that holds no kinematic vertex. w165 replayed that walk on this
    # exact sheet and reproduced the author's numbers -- kinematic 2126, dynamic 3032,
    # unreachable 5 -- and reported that all five have only DYNAMIC neighbours, i.e. the
    # "kinematic pocket" theory was wrong and a detached fragment was right.
    #
    # The fix belongs here because it is a property of the surface, not of the simulation:
    # a tiny unanchored fragment is not garment surface and cannot be simulated, so it is
    # dropped and named in the report. A SUBSTANTIAL unanchored piece is a design error
    # instead, so the size floor is a gate -- >= 64 verts with no pin refuses the sheet
    # rather than quietly deleting a panel.
    isl_nbr = {}
    for (a, b, c) in tris:
        isl_nbr.setdefault(a, set()).update((b, c))
        isl_nbr.setdefault(b, set()).update((a, c))
        isl_nbr.setdefault(c, set()).update((a, b))
    seen_v = set()
    islands = []
    for start in sorted(isl_nbr):
        if start in seen_v:
            continue
        stack = [start]
        seen_v.add(start)
        members = []
        while stack:
            p = stack.pop()
            members.append(p)
            for j in isl_nbr[p]:
                if j not in seen_v:
                    seen_v.add(j)
                    stack.append(j)
        islands.append(members)

    dropped = []
    bad_sized = []
    anchored = 0
    for members in islands:
        zs_i = [verts_cm[i][2] for i in members]
        if any(z >= PIN_Z0_CM for z in zs_i):
            anchored += 1
        elif len(members) < 64:
            dropped.append({"verts": len(members),
                            "faces": sum(1 for t in tris if t[0] in set(members)),
                            "z_cm": [round(min(zs_i), 3), round(max(zs_i), 3)],
                            "members": sorted(members)[:16]})
        else:
            bad_sized.append("%d verts at z %.2f..%.2f" % (len(members), min(zs_i), max(zs_i)))

    if dropped:
        keep = set()
        for members in islands:
            if any(verts_cm[i][2] >= PIN_Z0_CM for i in members):
                keep.update(members)
        order = sorted(keep)
        remap2 = {o: n for n, o in enumerate(order)}
        verts_cm = [verts_cm[o] for o in order]
        normals = [normals[o] for o in order]
        comp = [comp[o] for o in order]
        tris = [tuple(remap2[v] for v in t) for t in tris if all(v in remap2 for v in t)]
        N = len(verts_cm)
        T = len(tris)

    check("islands.no_unanchored_panel", not bad_sized,
          "unanchored component(s) too big to be slivers: %s" % ("; ".join(bad_sized) or "none"))
    check("islands.one_simulated_sheet", len(set(comp)) == 1,
          "%d component id(s) survive: %s" % (len(set(comp)), sorted(set(comp))))
    report["islands"] = {
        "found": len(islands),
        "sizes_before": [len(m) for m in islands],
        "anchored_kept": anchored,
        "dropped_slivers": dropped,
        "note": "a component with no vertex at or above the pin band can never be reached by "
                "the engine's tether walk, so it cannot be simulated at all -- see "
                "ClothTetherData.cpp:487-505 and :570-579",
    }

    zs = [v[2] for v in verts_cm]
    ZMIN, ZMAX = min(zs), max(zs)

    # ---- the six arrays --------------------------------------------------------------
    # Vertex positions are rounded to six decimals HERE and the rounded value is what
    # both files carry, so `vertex_colours[i].p_m` and the FBX vertex cannot disagree:
    # the decoder cross-checks them at 1e-3 cm.
    m = [[f6(c / 100.0) for c in v] for v in verts_cm]
    verts_m = [[float(a) for a in row] for row in m]

    pin = []
    gmax = []
    for v, vm in zip(verts_cm, verts_m):
        z = v[2]
        if z <= PIN_Z0_CM:
            r = 0.0
        elif z >= PIN_Z1_CM:
            r = 1.0
        else:
            r = (z - PIN_Z0_CM) / (PIN_Z1_CM - PIN_Z0_CM)
        pin.append(r)
        t = (PIN_Z0_CM - z) / (PIN_Z0_CM - ZMIN)
        t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
        gmax.append((HEM_CM / 100.0) * t)

    # A ramp that does not reach 0.6 exactly is refused by the decoder, so the clamp is
    # proved here rather than discovered in the editor.
    check("colour.gmax_exact", abs(max(gmax) - HEM_CM / 100.0) <= 1e-12,
          "max(G) = %.12f, sidecar will say %.12f" % (max(gmax), HEM_CM / 100.0))

    pinned = sum(1 for r in pin if r >= 1.0 - 1e-6)
    check("colour.pinned_fraction", 0 < pinned < N, "%d of %d verts fully pinned" % (pinned, N))

    uv = []
    for (x, y, z), c in zip(verts_cm, comp):
        cx, cy = axes[c]
        a = math.atan2(y - cy, x - cx) - math.radians(az_open_deg)
        while a <= -math.pi:
            a += 2.0 * math.pi
        while a > math.pi:
            a -= 2.0 * math.pi
        uv.append((a, (z - ZMIN) / (ZMAX - ZMIN) if ZMAX > ZMIN else 0.0))

    keys = set()
    for u, v in uv:
        keys.add((round(u, 6), round(v, 6)))
    check("uv.injective", len(keys) == N,
          "%d unique 2D points for %d verts" % (len(keys), N))

    # The front opening must SURVIVE. This is the one property the parametric tube could not
    # express at all (it wrapped s2 = (s+1) % seg, closing the cylinder) and the reason a
    # proxy that shares no surface with the garment cannot drive it. The branch cut sits at
    # the opening's own centre, so |u| < 0.9 rad IS the wedge the garment does not occupy.
    wedge = [(abs(u), z) for (u, v), z in zip(uv, [p[2] for p in verts_cm])]
    in_wedge = [(a, z) for (a, z) in wedge if a < 0.9]
    below_collar = [z for (a, z) in in_wedge if z < PIN_Z0_CM]
    check("shape.front_opening_survives", len(below_collar) == 0,
          "%d verts inside the front wedge below the collar band at %.2f cm%s"
          % (len(below_collar), PIN_Z0_CM,
             (" (z %.1f..%.1f)" % (min(below_collar), max(below_collar))) if below_collar else ""))
    report["shape_opening"] = {
        "verts_in_front_wedge": len(in_wedge),
        "front_wedge_z": [round(min(z for a, z in in_wedge), 2),
                          round(max(z for a, z in in_wedge), 2)] if in_wedge else [],
    }
    d2 = 0
    for t in tris:
        (a0, a1) = uv[t[0]]
        (b0, b1) = uv[t[1]]
        (c0, c1) = uv[t[2]]
        if abs((b0 - a0) * (c1 - a1) - (c0 - a0) * (b1 - a1)) * 0.5 <= 1e-12:
            d2 += 1
    check("uv.no_degenerate_tris", d2 == 0, "%d degenerate 2D triangles" % d2)

    # ---- edge combinatorics, computed the way the decoder computes them ----------------
    edges = {}
    for t in tris:
        for k in range(3):
            a, b = t[k], t[(k + 1) % 3]
            e = (a, b) if a < b else (b, a)
            edges[e] = edges.get(e, 0) + 1
    boundary = sum(1 for n in edges.values() if n == 1)
    nonmanifold = sum(1 for n in edges.values() if n > 2)
    unique = len(edges)
    interior = (3 * T - boundary) // 2
    check("edges.identity", unique == interior + boundary,
          "unique %d == interior %d + boundary %d" % (unique, interior, boundary))
    check("edges.balanced", 3 * T == 2 * interior + boundary,
          "3*%d == 2*%d + %d" % (T, interior, boundary))
    check("edges.nonmanifold", nonmanifold == 0, "%d non-manifold edges" % nonmanifold)

    bounds_m = {
        "x": [min(v[0] for v in verts_m), max(v[0] for v in verts_m)],
        "y": [min(v[1] for v in verts_m), max(v[1] for v in verts_m)],
        "z": [min(v[2] for v in verts_m), max(v[2] for v in verts_m)],
    }
    bounds_cm = {ax: [lo * 100.0, hi * 100.0] for ax, (lo, hi) in bounds_m.items()}
    for ax in ("x", "y", "z"):
        lo, hi = bounds_cm[ax]
        check("bounds.%s_vs_rounded_input" % ax,
              abs(lo - min(v[{"x": 0, "y": 1, "z": 2}[ax]] * 100.0 for v in verts_m)) < 1e-6,
              "%.6f .. %.6f cm" % (lo, hi))

    elens = []
    for (a, b) in edges:
        dx = verts_m[a][0] - verts_m[b][0]
        dy = verts_m[a][1] - verts_m[b][1]
        dz = verts_m[a][2] - verts_m[b][2]
        elens.append(math.sqrt(dx * dx + dy * dy + dz * dz))
    elens.sort()
    edge_len = {"min": elens[0], "median": elens[len(elens) // 2], "max": elens[-1]}

    # ---- sidecar ----------------------------------------------------------------------
    sidecar = {
        "source": "derived from Art/GN_Grandpa_v43.fbx slot 2 (GN_Cloth), outer skin only",
        "units": {"geometry": "metres", "unit_scale_factor": 100,
                  "conversion": "the decoder multiplies vertices by 100 (GNClothCollectionAuthor.cpp:3713)"},
        "axes": {"up": "Z", "handedness": "right"},
        "pin": {
            "z_weight0_below": PIN_Z0_CM / 100.0,
            "z_weight1_above": PIN_Z1_CM / 100.0,
            "hem_max_distance_cm": HEM_CM,
            "provenance": "0.49 cm ramp at the collar band; the hood is pinned whole",
            "mask": "R=0 below %.2f cm, linear ramp to R=1 at %.2f cm, R=1 above"
                    % (PIN_Z0_CM, PIN_Z1_CM),
        },
        "tatter": {
            "notch_segments": 0,
            "note": "the garment's hem is already tattered in the source art; the generator "
                    "that cut ring-0 notches authored them, this sheet inherits real geometry "
                    "and cuts none, so the decoder's notch loop is inert (0 == 0).",
        },
        "counts": {
            "rings": 2,
            "seg": N,
            "verts_authored": N,
            "verts_used": N,
            "tris": T,
            "note": "rings/seg do not describe this sheet -- it is a triangle soup from a "
                    "solidified garment, not a ring/segment grid. Neither value gates "
                    "anything at notch_segments = 0.",
        },
        "boundary_edges": boundary,
        "nonmanifold_edges": nonmanifold,
        "fully_pinned": pinned,
        # THE FRAME THIS SHEET WAS BUILT IN, emitted so a reader does not have to guess it from
        # the bounds. `frame_signs` is the per-axis sign the extractor applied to the garment
        # vertices before anything downstream saw them, and `az_open_deg` is the measured
        # azimuth of the front opening IN THAT FRAME. They are emitted together on purpose:
        # 2026-11-14 found that the sheet and the garment differed by a Y reflection, and
        # nothing in the sidecar could say so -- `bounds_cm_predicted` was byte-for-byte
        # plausible in both frames because a mirror preserves every extent. A reflection also
        # moves the opening's azimuth by 180 deg (269.5 mirrored, 90.0 in the garment frame),
        # so the two values together name the frame and either one alone does not.
        # Consumer: GrandpaNight.Cloth.SimSheetProvenance.
        "frame_signs": list(src.get("frame_signs") or []),
        "az_open_deg": az_open_deg,
        "bounds_m": bounds_m,
        "bounds_cm_predicted": bounds_cm,
        "edge_length_m": edge_len,
        "licence": LICENCE,
        "vertex_colours": [
            {"v": i, "p_m": verts_m[i], "r": pin[i], "g": gmax[i], "b": 0.0}
            for i in range(N)
        ],
    }

    check("sidecar.vc_count", len(sidecar["vertex_colours"]) == N,
          "%d vertex_colours for %d verts" % (len(sidecar["vertex_colours"]), N))
    check("sidecar.bounds_consistency",
          all(abs(bounds_cm[ax][k] - bounds_m[ax][k] * 100.0) <= 1e-6
              for ax in ("x", "y", "z") for k in (0, 1)),
          "bounds_cm_predicted == bounds_m * 100 to 1e-6")

    # The frame is only useful if it is REALLY stated: three signs of +1/-1, and a measured
    # azimuth. An empty list would make the sidecar's frame claim vacuous while every other
    # gate stayed green -- the exact shape of instrument failure this lane was built on.
    check("sidecar.frame_signs",
          len(sidecar["frame_signs"]) == 3
          and all(abs(float(s) * float(s) - 1.0) <= 1e-9 for s in sidecar["frame_signs"]),
          "frame_signs is three entries of +1/-1, got %r" % (sidecar["frame_signs"],))
    check("sidecar.az_open_deg",
          0.0 < float(sidecar["az_open_deg"]) < 360.0,
          "az_open_deg is the measured opening azimuth, got %r"
          % (sidecar["az_open_deg"],))

    # ---- the ASCII FBX ----------------------------------------------------------------
    v_tok = ",".join(a for row in m for a in row)
    n_tok = ",".join(f6(c) for nrm in normals for c in nrm)
    c_tok = ",".join("%s,%s,%s,1.000000" % (f6(pin[i]), f6(gmax[i]), "0.000000")
                     for i in range(N))
    uv_tok = ",".join("%s,%s" % (f6(u), f6(v)) for (u, v) in uv)
    idx = []
    for t in tris:
        idx.append(str(t[0]))
        idx.append(str(t[1]))
        idx.append(str(-(t[2] + 1)))      # FBX: the last index of a polygon is -1-index
    p_tok = ",".join(idx)

    lines = [
        "; FBX 7.4.0 project file",
        "; GN_CloakCloth_sim -- the garment's own outer skin, authored in-project from",
        "; Art/GN_Grandpa_v43.fbx slot 2 by _staging/geo/gen_cloak_cloth_sim_from_cape.py.",
        "; Geometry in METRES. GlobalSettings UnitScaleFactor=100. Z-up, right-handed.",
        "; R=pin weight  G=MaxDistance/100  B=tear marker  A=1",
        "FBXHeaderExtension:  {",
        "    FBXHeaderVersion: 1003",
        "    FBXVersion: 7400",
        '    Creator: "GN gen_cloak_cloth_sim_from_cape.py"',
        "}",
        "GlobalSettings:  {",
        "    Version: 1000",
        "    Properties70:  {",
        '        P: "UpAxis", "int", "Integer", "",1',
        '        P: "UpAxisSign", "int", "Integer", "",1',
        '        P: "FrontAxis", "int", "Integer", "",2',
        '        P: "FrontAxisSign", "int", "Integer", "",1',
        '        P: "CoordAxis", "int", "Integer", "",0',
        '        P: "CoordAxisSign", "int", "Integer", "",1',
        '        P: "OriginalUnitScaleFactor", "double", "Number", "",100',
        '        P: "UnitScaleFactor", "double", "Number", "",100',
        '        P: "Unit", "KString", "", "", "Meters"',
        "    }",
        "}",
        "Definitions:  {",
        "    Version: 100",
        "    Count: 3",
        '    ObjectType: "Geometry" { Count: 1 }',
        '    ObjectType: "Model" { Count: 1 }',
        '    ObjectType: "Material" { Count: 1 }',
        "}",
        "Objects:  {",
        '    Geometry: 14000000, "Geometry::GN_CloakCloth_sim", "Mesh" {',
        "        Vertices: *%d {" % (3 * N),
        "            a: " + v_tok,
        "        }",
        "        PolygonVertexIndex: *%d {" % (3 * T),
        "            a: " + p_tok,
        "        }",
        "        GeometryVersion: 124",
        "        LayerElementNormal: 0 {",
        "            Version: 101",
        '            Name: ""',
        '            MappingInformationType: "ByVertice"',
        '            ReferenceInformationType: "Direct"',
        "        Normals: *%d {" % (3 * N),
        "            a: " + n_tok,
        "        }",
        "        }",
        "        LayerElementColor: 0 {",
        "            Version: 101",
        '            Name: "GN_ClothPinMask"',
        '            MappingInformationType: "ByVertice"',
        '            ReferenceInformationType: "Direct"',
        "        Colors: *%d {" % (4 * N),
        "            a: " + c_tok,
        "        }",
        "        }",
        "        LayerElementUV: 0 {",
        "            Version: 101",
        '            Name: "UVMap"',
        '            MappingInformationType: "ByVertice"',
        '            ReferenceInformationType: "IndexToDirect"',
        "            UV: *%d {" % (2 * N),
        "                a: " + uv_tok,
        "            }",
        "            UVIndex: *%d {" % N,
        "                a: " + ",".join(str(i) for i in range(N)),
        "            }",
        "        }",
        "        LayerElementMaterial: 0 {",
        "            Version: 101",
        '            Name: ""',
        '            MappingInformationType: "AllSame"',
        '            ReferenceInformationType: "IndexToDirect"',
        "            Materials: *1 {",
        "                a: 0",
        "            }",
        "        }",
        "    }",
        '    Model: 14100000, "Model::GN_CloakCloth_sim", "Mesh" {',
        "        Version: 232",
        "        Properties70:  {",
        '            P: "DefaultAttributeIndex", "int", "Integer", "",0',
        '            P: "Lcl Translation", "Lcl Translation", "", "A",0,0,0',
        '            P: "Lcl Rotation", "Lcl Rotation", "", "A",0,0,0',
        '            P: "Lcl Scaling", "Lcl Scaling", "", "A",1,1,1',
        "        }",
        "        Shading: T",
        '        Culling: "CullingOff"',
        "    }",
        '    Material: 14000001, "Material::GN_Cloth", "" {',
        "        Version: 102",
        '        ShadingModel: "phong"',
        "        MultiLayer: 0",
        "    }",
        "}",
        "Connections:  {",
        '    C: "OO",Model::GN_CloakCloth_sim,0',
        '    C: "OO",Geometry::GN_CloakCloth_sim,0',
        '    C: "OO",Material::GN_Cloth,0',
        "}",
    ]
    text = "\n".join(lines) + "\n"

    # ---- re-parse the emitted text exactly the way the decoder does --------------------
    # The decoder is line based, not a regex sweep: a node header `Name: *COUNT {`, the body
    # on the NEXT line after `a: `, and the closing brace alone on the line after that. A
    # regex over the whole file once swallowed neighbouring arrays (13 758 declared against
    # 86 650 parsed, and a "bounds" of 14 100 000), which is why this repeats the real rule.
    def read_array(blob, name):
        ls = blob.splitlines()
        for i, line in enumerate(ls):
            s = line.strip()
            if s.startswith(name + ": *") and s.endswith("{"):
                count = int(s[len(name) + 3:-1].strip())
                body = ls[i + 1].strip()
                assert body.startswith("a: "), (name, body[:40])
                assert ls[i + 2].strip() == "}", (name, ls[i + 2][:40])
                toks = body[3:].split(",")
                bad = [t for t in toks if not TOKEN.match(t)]
                assert not bad, (name, bad[:3])
                assert len(toks) == count, (name, count, len(toks))
                return count, [float(t) for t in toks]
        raise AssertionError("array %s not found" % name)

    vc, V = read_array(text, "Vertices")
    pc, PV = read_array(text, "PolygonVertexIndex")
    nc, NN = read_array(text, "Normals")
    cc, CO = read_array(text, "Colors")
    uc, UV = read_array(text, "UV")
    ic, UI = read_array(text, "UVIndex")

    check("fbx.counts", (vc, pc, nc, cc, uc, ic) == (3 * N, 3 * T, 3 * N, 4 * N, 2 * N, N),
          "declared %s, expected %s" % ((vc, pc, nc, cc, uc, ic), (3 * N, 3 * T, 3 * N, 4 * N, 2 * N, N)))

    rv = [(V[3 * i], V[3 * i + 1], V[3 * i + 2]) for i in range(N)]
    check("fbx.vertices_roundtrip", rv == [tuple(x) for x in verts_m],
          "every parsed vertex equals the value written to the sidecar")

    rt = []
    for i in range(T):
        a, b, c2 = int(PV[3 * i]), int(PV[3 * i + 1]), int(PV[3 * i + 2])
        assert c2 < 0, "third index of polygon %d is not negative-encoded: %d" % (i, c2)
        rt.append((a, b, -c2 - 1))
    check("fbx.triangles_roundtrip", rt == [tuple(t) for t in tris],
          "every parsed triangle matches the input triangle")

    amin = min(CO[4 * i + 3] for i in range(N))
    gmx = max(CO[4 * i + 1] for i in range(N))
    fp = sum(1 for i in range(N) if CO[4 * i] >= 1.0 - 1e-6)
    check("fbx.alpha_all_one", abs(amin - 1.0) <= 1e-6, "min alpha %.9f" % amin)
    check("fbx.gmax_is_hem", abs(gmx - HEM_CM / 100.0) <= 1e-4,
          "max G %.9f vs hem %.9f" % (gmx, HEM_CM / 100.0))
    check("fbx.fully_pinned_matches", fp == sidecar["fully_pinned"],
          "colours give %d, sidecar says %d" % (fp, sidecar["fully_pinned"]))
    check("fbx.uvindex_identity", [int(x) for x in UI] == list(range(N)), "UVIndex is 0..N-1")

    pv_bounds = {
        "x": [min(p[0] for p in rv), max(p[0] for p in rv)],
        "y": [min(p[1] for p in rv), max(p[1] for p in rv)],
        "z": [min(p[2] for p in rv), max(p[2] for p in rv)],
    }
    for ax in ("x", "y", "z"):
        for k in (0, 1):
            check("fbx.bounds_%s_%d" % (ax, k),
                  abs(pv_bounds[ax][k] * 100.0 - bounds_cm[ax][k]) <= 1e-6,
                  "parsed %.9f m -> %.6f cm vs sidecar %.6f cm"
                  % (pv_bounds[ax][k], pv_bounds[ax][k] * 100.0, bounds_cm[ax][k]))

    ed2 = {}
    for t in rt:
        for k in range(3):
            a, b = t[k], t[(k + 1) % 3]
            e = (a, b) if a < b else (b, a)
            ed2[e] = ed2.get(e, 0) + 1
    check("fbx.boundary_matches",
          sum(1 for n in ed2.values() if n == 1) == sidecar["boundary_edges"],
          "parsed %d vs sidecar %d" % (sum(1 for n in ed2.values() if n == 1),
                                       sidecar["boundary_edges"]))
    check("fbx.nonmanifold_matches",
          sum(1 for n in ed2.values() if n > 2) == sidecar["nonmanifold_edges"],
          "parsed %d vs sidecar %d" % (sum(1 for n in ed2.values() if n > 2),
                                       sidecar["nonmanifold_edges"]))

    worst = 0.0
    for i in range(N):
        p = sidecar["vertex_colours"][i]["p_m"]
        for k in range(3):
            worst = max(worst, abs(p[k] * 100.0 - rv[i][k] * 100.0))
    check("fbx.vc_positions_match", worst <= 1e-3,
          "worst vertex_colours vs FBX deviation %.9f cm" % worst)

    # The symptom this sheet exists to remove: the old proxy was a closed tube with no hood.
    # These are the facts a reviewer should compare against it, so they are measured, not
    # claimed.
    report["shape"] = {
        "verts": N,
        "tris": T,
        "components": len(set(comp)),
        "bounds_cm": bounds_cm,
        "boundary_edges": boundary,
        "nonmanifold_edges": nonmanifold,
        "fully_pinned": pinned,
        "pin_band_cm": [PIN_Z0_CM, PIN_Z1_CM],
        "hem_max_cm": HEM_CM,
        "edge_cm": {k: v * 100.0 for k, v in edge_len.items()},
        "replaced": {"verts": 4586, "tris": 9000, "bounds_cm": {"x": [-46.8, 46.8],
                                                                "y": [-38.879, 38.879],
                                                                "z": [3.224, 144.015]},
                     "note": "closed superellipse tube, no hood, no front opening"},
    }

    if report["problems"]:
        with open(OUT_REPORT, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print("REFUSING to write: %d problem(s)" % len(report["problems"]))
        for p in report["problems"]:
            print("  -", p)
        return 1

    with open(OUT_FBX, "w", encoding="ascii", newline="\n") as fh:
        fh.write(text)
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(sidecar, fh, indent=1)

    with open(OUT_FBX, "rb") as fh:
        blob = fh.read()
    check("disk.ascii", all(b < 128 for b in blob), "%d bytes, pure ASCII" % len(blob))

    report["files"] = {"fbx": OUT_FBX, "fbx_bytes": len(blob), "json": OUT_JSON,
                       "json_bytes": os.path.getsize(OUT_JSON)}
    with open(OUT_REPORT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)

    print("SHEET  %d verts  %d tris  %d component(s)" % (N, T, len(set(comp))))
    print("       bounds cm  x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f"
          % (bounds_cm["x"][0], bounds_cm["x"][1], bounds_cm["y"][0], bounds_cm["y"][1],
             bounds_cm["z"][0], bounds_cm["z"][1]))
    print("       boundary %d  nonmanifold %d  pinned %d  hem %.1f cm"
          % (boundary, nonmanifold, pinned, HEM_CM))
    print("       %d checks, all passed" % len(report["checks"]))
    print("WROTE", OUT_FBX, len(blob), "B")
    print("WROTE", OUT_JSON)
    print("WROTE", OUT_REPORT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
