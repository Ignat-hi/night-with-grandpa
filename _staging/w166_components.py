"""w166: is the 5-vertex unreachable group a detached fragment of the sheet?

w165 replayed the engine's tether walk and reproduced the author's numbers exactly
(kinematic 2126, dynamic 3032, unreachable 5), so the count is understood. What is not
yet understood is why those five are unreachable: their neighbours are all DYNAMIC, so
the "kinematic pocket" explanation is refuted by the replay's own data.

The suspicious detail is the geometry: v47/v2134/v3597/v4989 sit at z 16.20-16.26 with
mutual edges of 0.128-0.133 cm, and v2347 sits at z 19.09 with 2.85 cm edges to them.
That is a knot of near-coincident vertices attached to nothing, which would mean the
group is its own connected component -- and a component with no kinematic vertex in it
can never be reached by a walk that seeds only from kinematic nodes.

So this counts connected components of the emitted sheet and describes the one holding
v47. If it is a detached sliver, the sheet should not carry it: an untetherable fragment
of a few tenths of a millimetre is not garment surface.

Writes _staging/w166_components.json
"""
import json
import math
import os
import sys
from collections import deque

GEO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "geo")
PIN = os.path.join(GEO, "GN_CloakCloth_sim.pin.json")
FBX = os.path.join(GEO, "GN_CloakCloth_sim.fbx")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "w166_components.json")

SUSPECTS = [47, 2134, 2347, 3597, 4989]


def read_triangles(path):
    with open(path, encoding="ascii") as fh:
        lines = fh.read().splitlines()
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("PolygonVertexIndex: *"):
            count = int(s.split("*", 1)[1].split()[0])
            body = lines[i + 1].strip()
            assert body.startswith("a: ") and lines[i + 2].strip() == "}"
            toks = [int(t) for t in body[3:].split(",")]
            assert len(toks) == count
            out = []
            for k in range(0, len(toks), 3):
                a, b, c = toks[k], toks[k + 1], toks[k + 2]
                assert c < 0
                out.append((a, b, -c - 1))
            return out
    raise AssertionError("PolygonVertexIndex not found")


def main():
    with open(PIN, encoding="utf-8") as fh:
        side = json.load(fh)
    vc = side["vertex_colours"]
    P = [v["p_m"] for v in vc]
    G = [v["g"] for v in vc]
    tri = read_triangles(FBX)

    nbr = {}
    for (a, b, c) in tri:
        nbr.setdefault(a, set()).update((b, c))
        nbr.setdefault(b, set()).update((a, c))
        nbr.setdefault(c, set()).update((a, b))

    # ---- connected components ---------------------------------------------------------
    seen = set()
    comps = []
    for start in sorted(nbr):
        if start in seen:
            continue
        comp = []
        q = deque([start])
        seen.add(start)
        while q:
            p = q.popleft()
            comp.append(p)
            for j in nbr[p]:
                if j not in seen:
                    seen.add(j)
                    q.append(j)
        comps.append(sorted(comp))
    comps.sort(key=len, reverse=True)

    def describe(comp):
        xs = [P[i][0] * 100.0 for i in comp]
        ys = [P[i][1] * 100.0 for i in comp]
        zs = [P[i][2] * 100.0 for i in comp]
        faces = sum(1 for t in tri if t[0] in set(comp))
        return {
            "verts": len(comp),
            "faces": faces,
            "z_cm": [round(min(zs), 3), round(max(zs), 3)],
            "bbox_cm": [round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3),
                        round(max(zs) - min(zs), 3)],
            "g_range": [round(min(G[i] for i in comp), 6), round(max(G[i] for i in comp), 6)],
            "kinematic": sum(1 for i in comp if G[i] < 0.1),
            "members": comp if len(comp) <= 12 else comp[:12] + ["..."],
        }

    report = {
        "verts": len(P),
        "tris": len(tri),
        "components": len(comps),
        "component_sizes": [len(c) for c in comps],
        "detail": [describe(c) for c in comps[:6]],
        "suspects": {},
    }

    for s in SUSPECTS:
        owner = next((k for k, c in enumerate(comps) if s in c), None)
        report["suspects"][s] = {
            "component": owner,
            "component_size": len(comps[owner]) if owner is not None else None,
            "p_cm": [round(P[s][k] * 100.0, 4) for k in range(3)],
            "g": G[s],
            "neighbours": sorted(nbr[s]),
            "component_members": comps[owner] if owner is not None and len(comps[owner]) <= 12 else None,
        }

    # ---- what the sheet would be WITHOUT a sliver component ---------------------------
    # A tether walk can only reach a component that contains a kinematic vertex, so any
    # component whose every vertex is dynamic can never satisfy the author's gate. That is
    # a property of the sheet, not of the simulation, and it must be removed at the source.
    dead = [k for k, c in enumerate(comps) if all(G[i] >= 0.1 for i in c)]
    dead_verts = sum(len(comps[k]) for k in dead)
    report["components_with_no_kinematic_vertex"] = len(dead)
    report["verts_in_dead_components"] = dead_verts
    report["dead_component_sizes"] = [len(comps[k]) for k in dead]
    report["dead_detail"] = [describe(comps[k]) for k in dead]

    keep = set()
    for k, c in enumerate(comps):
        if k not in dead:
            keep.update(c)
    report["sheet_without_dead"] = {
        "verts": len(keep),
        "tris": sum(1 for t in tri if all(v in keep for v in t)),
        "dropped_verts": len(P) - len(keep),
    }

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)

    print("sheet %d verts / %d tris in %d connected component(s): %s"
          % (len(P), len(tri), len(comps), report["component_sizes"][:10]))
    for d in report["detail"][:4]:
        print("   comp verts=%-5d faces=%-5d z=%.2f..%.2f  bbox_cm=%s  kinematic=%d  g=%s"
              % (d["verts"], d["faces"], d["z_cm"][0], d["z_cm"][1], d["bbox_cm"],
                 d["kinematic"], d["g_range"]))
    print("components with NO kinematic vertex: %d  (%d verts, sizes %s)"
          % (len(dead), dead_verts, report["dead_component_sizes"]))
    for d in report["dead_detail"]:
        print("   dead: verts=%d faces=%d z=%.3f..%.3f bbox_cm=%s g=%s members=%s"
              % (d["verts"], d["faces"], d["z_cm"][0], d["z_cm"][1], d["bbox_cm"],
                 d["g_range"], d["members"]))
    print("sheet without them: %d verts / %d tris (drops %d)"
          % (report["sheet_without_dead"]["verts"], report["sheet_without_dead"]["tris"],
             report["sheet_without_dead"]["dropped_verts"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
