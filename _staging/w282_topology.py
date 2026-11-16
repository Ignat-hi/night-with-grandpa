"""w282_topology.py -- settle three questions with data, no pictures.

w281's three-quarter clay frame shows what LOOKS like three defects, and one of them cannot be
reconciled with the w280 boundary-loop census, so at least one of the two readings is wrong:

  (a) the hood looks like a separate loaf FLOATING above the shoulders with background visible
      between them -- but w280 found no boundary at z 145..150, so it cannot be a separate shell
  (b) two clean RECTANGULAR holes in the skirt, showing flat grey through them
  (c) the shoulder band has rectangular TABS sticking out on both sides

w280 found only 11 boundary loops, all at the hem except one 23-vertex notch at z 137..140.5. A real
front opening and two real square holes would each need a boundary loop, so either the census
missed them or the render is showing something other than holes.

This dumps the topology directly:

  1. ISLANDS      connected components over all edges, with vert count, z range, face count and
                  boundary-edge count per island. A floating hood would be its own island.
  2. LOOPS        for every boundary loop: how many of its vertices are above 40 cm (an opening's
                  rim runs the full height, a hem tatter does not), plus a 10 cm z histogram.
  3. RINGS        per height band, the ring's OWN centre and the azimuthal gap measured around that
                  centre. w277 measured gaps around the mesh-wide centroid; if the rings are offset
                  from it, a complete ring can read as a 90 degree "gap" that is not there. This is
                  the instrument that decides whether the front opening is real.

Report: _staging/w282_topology.json (printed as tables).
"""

import json
import math

import bmesh
import bpy

SRC = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v3.blend"
REPORT = r"E:/GNight/_staging/w282_topology.json"
GARMENT = "GN_Cloth_Source"

bpy.ops.wm.open_mainfile(filepath=SRC)
obj = bpy.data.objects[GARMENT]
M = obj.matrix_world
me = obj.data

R = {"garment": {}, "islands": [], "loops": [], "rings": [], "errors": []}
R["garment"]["verts"] = len(me.vertices)
R["garment"]["faces"] = len(me.polygons)


def L(m):
    print("[w282] " + str(m))


bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
bm.faces.ensure_lookup_table()

co = {v.index: (M @ v.co) for v in bm.verts}

# ---- 1. islands -------------------------------------------------------------------------------
seen = set()
for v0 in bm.verts:
    if v0 in seen:
        continue
    stack, verts, faces, edges = [v0], set(), set(), set()
    seen.add(v0)
    while stack:
        v = stack.pop()
        verts.add(v)
        for e in v.link_edges:
            edges.add(e)
            faces.update(e.link_faces)
            for nb in e.verts:
                if nb not in seen:
                    seen.add(nb)
                    stack.append(nb)
    zs = [co[v.index].z for v in verts]
    bnd = [e for e in edges if len(e.link_faces) == 1]
    R["islands"].append({
        "verts": len(verts), "faces": len(faces), "edges": len(edges),
        "boundary_edges": len(bnd),
        "z_cm": [round(100 * min(zs), 1), round(100 * max(zs), 1)],
    })
R["islands"].sort(key=lambda d: -d["verts"])
for d in R["islands"]:
    L("island verts=%-6d faces=%-6d bnd_edges=%-5d z=%s" % (
        d["verts"], d["faces"], d["boundary_edges"], d["z_cm"]))

# ---- 2. loops, with height reach --------------------------------------------------------------
adj = {}
for e in bm.edges:
    if len(e.link_faces) != 1:
        continue
    a, b = e.verts
    adj.setdefault(a, []).append((b, e))
    adj.setdefault(b, []).append((a, e))
seen, loops = set(), []
for v0 in adj:
    if v0 in seen:
        continue
    stack, verts, edges = [v0], set(), set()
    seen.add(v0)
    while stack:
        v = stack.pop()
        verts.add(v)
        for nb, e in adj.get(v, []):
            edges.add(e)
            if nb not in seen:
                seen.add(nb)
                stack.append(nb)
    zs = sorted(co[v.index].z for v in verts)
    hist = {}
    for z in zs:
        hist[int(100 * z) // 10 * 10] = hist.get(int(100 * z) // 10 * 10, 0) + 1
    loops.append({
        "n": len(verts),
        "z_cm": [round(100 * zs[0], 1), round(100 * zs[-1], 1)],
        "n_above_40cm": sum(1 for z in zs if z > 0.40),
        "z_hist_cm": {str(k): v for k, v in sorted(hist.items())},
    })
loops.sort(key=lambda d: -d["n"])
R["loops"] = loops
for d in loops:
    L("loop n=%-5d z=%-14s above40=%-5d hist=%s" % (
        d["n"], d["z_cm"], d["n_above_40cm"], d["z_hist_cm"]))

# ---- 3. rings: gap around each band's OWN centre ----------------------------------------------
pts = list(co.values())
for zc in range(15, 200, 15):
    z0, z1 = zc / 100.0, (zc + 15) / 100.0
    band = [p for p in pts if z0 <= p.z < z1]
    if len(band) < 8:
        continue
    bx = sum(p.x for p in band) / len(band)
    by = sum(p.y for p in band) / len(band)
    bins, nb = [0] * 36, 36
    rs = []
    for p in band:
        rr = math.hypot(p.x - bx, p.y - by)
        rs.append(rr)
        th = math.degrees(math.atan2(p.y - by, p.x - bx))
        bins[int(((th + 360.0) % 360.0) / (360.0 / nb)) % nb] += 1
    empty = [i for i in range(nb) if bins[i] == 0]
    # largest contiguous empty run, wrapping
    best, seenb = 0, set()
    for i in empty:
        if i in seenb:
            continue
        run, j = 0, i
        while j % nb in empty and run <= nb:
            seenb.add(j % nb)
            run += 1
            j += 1
        best = max(best, run)
    R["rings"].append({
        "z_cm": zc, "n": len(band),
        "centre_offset_cm": [round(100 * bx, 1), round(100 * by, 1)],
        "r_min_cm": round(100 * min(rs), 1), "r_max_cm": round(100 * max(rs), 1),
        "gap_deg": round(best * (360.0 / nb), 1),
    })
for d in R["rings"]:
    L("ring z=%-4d n=%-5d centre=%-14s r=%-12s gap=%s" % (
        d["z_cm"], d["n"], d["centre_offset_cm"],
        [d["r_min_cm"], d["r_max_cm"]], d["gap_deg"]))

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1, default=str))
L("DONE islands=%d loops=%d" % (len(R["islands"]), len(R["loops"])))
