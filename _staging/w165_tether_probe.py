"""w165: reproduce the tether generator's coverage decision offline, and find the 5.

WHY REPRODUCE IT
================
AuthorClothAsset refused with `5 of 3032 dynamic vertices have no tether` and did not
write the asset. The gate is real, but a count is not a cause: the difference between
"the sheet is broken" and "the mask has five vertices the algorithm cannot reach" is
the whole answer, and the engine's own code can be executed here in Python to tell
them apart.

THE RULE, READ FROM THE LOCAL ENGINE SOURCE
===========================================
ClothTetherData.cpp (5.8, C:\\Users\\Ignat\\UE5.8):

  :218-227  the neighbour map is built from the triangle indices only.
  :239      DYNAMIC  = !IsKinematic(Node)          = MaxD >= 0.1
  :248      KINEMATIC tether ends = IsKinematic && IsKinematicTetherEnd
  :487-505  a SEED is a kinematic node with at least one NON-kinematic neighbour.
  :570-579  Dijkstra from each seed, and `if (IsKinematic(NeighborNode)) continue;`
            -- the walk may never pass THROUGH a kinematic node.
  :629-641  for each dynamic node, the closest seed is taken over the seeds whose
            distance is actually finite; `Distance < ClosestDistance` is false when
            both are FLT_MAX, so an unreachable node takes NO seed at all.
  :657-661  no seeds => zero tethers => the author's `untethered_dynamic` gate.

So an unreachable dynamic vertex is one that is enclosed by kinematic neighbours: a
dynamic pocket the walk cannot enter. MaxD depends on z alone in this sheet, so the
kinematic/dynamic boundary is a horizontal cut, and any triangle long enough to span
that cut leaves a vertex on the far side with all of its neighbours above it.

WHAT THIS SCRIPT DOES
=====================
  1. replays GenerateGeodesicTethers on the sheet exactly (multi-source Dijkstra,
     no passing through kinematic nodes),
  2. proves the replay against the author's own numbers -- kinematic 2126,
     dynamic 3032, untethered 5 -- because a replay that disagrees is not a replay,
  3. describes each unreachable vertex: z, degree, neighbour g range, edge lengths,
  4. tests the repair, which is a MASK change and not a code change: peel the sheet
     until no dynamic vertex is a pocket (a vertex with no dynamic neighbour becomes
     kinematic), and report how many vertices that costs and where they are.

Writes _staging/w165_tether_probe.json
"""
import json
import math
import os
import sys
from collections import deque

GEO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "geo")
PIN = os.path.join(GEO, "GN_CloakCloth_sim.pin.json")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "w165_tether_probe.json")

KINEMATIC_THRESHOLD = 0.1     # FClothTetherData::KinematicDistanceThreshold
HEM_CM = 60.0


def main():
    with open(PIN, encoding="utf-8") as fh:
        side = json.load(fh)

    vc = side["vertex_colours"]
    N = len(vc)
    P = [v["p_m"] for v in vc]
    G = [v["g"] for v in vc]

    # triangles are not in the sidecar, so re-read them from the emitted FBX with the
    # decoder's line rule (the same rule the C++ uses: declared count, one `a:` line).
    fbx = os.path.join(GEO, "GN_CloakCloth_sim.fbx")
    with open(fbx, encoding="ascii") as fh:
        blob = fh.read()
    tri = None
    for i, line in enumerate(blob.splitlines()):
        s = line.strip()
        if s.startswith("PolygonVertexIndex: *"):
            count = int(s.split("*", 1)[1].split()[0])
            body = blob.splitlines()[i + 1].strip()
            assert body.startswith("a: "), body[:40]
            toks = [int(t) for t in body[3:].split(",")]
            assert len(toks) == count, (count, len(toks))
            tri = []
            for k in range(0, len(toks), 3):
                a, b, c = toks[k], toks[k + 1], toks[k + 2]
                assert c < 0, "third index of polygon %d is not negative-encoded" % (k // 3)
                tri.append((a, b, -c - 1))
            break
    assert tri, "PolygonVertexIndex not found"

    # ---- the engine's neighbour map, exactly (:218-227) -------------------------------
    nbr = {}
    for (a, b, c) in tri:
        nbr.setdefault(a, set()).update((b, c))
        nbr.setdefault(b, set()).update((a, c))
        nbr.setdefault(c, set()).update((a, b))

    nodes = sorted(nbr)
    kinematic = [g < KINEMATIC_THRESHOLD for g in G]
    dyn = [i for i in nodes if not kinematic[i]]
    kin = [i for i in nodes if kinematic[i]]

    report = {
        "verts": N,
        "tris": len(tri),
        "nodes_in_mesh": len(nodes),
        "unreferenced_verts": N - len(nodes),
        "kinematic": len(kin),
        "dynamic": len(dyn),
        "author_said": {"kinematic": 2126, "dynamic": 3032, "untethered": 5,
                        "source": "_staging/w164_author.log stage 6"},
    }

    # ---- seeds: kinematic with a non-kinematic neighbour (:487-505) -------------------
    seeds = [i for i in kin if any(not kinematic[j] for j in nbr[i])]
    report["seeds"] = len(seeds)
    report["kinematic_without_dynamic_neighbour"] = len(kin) - len(seeds)

    # ---- multi-source Dijkstra over dynamic nodes only (:570-605) --------------------
    # All seeds start at distance 0, which is what per-seed Dijkstra + "closest seed over
    # finite distances" reduces to for the QUESTION "is this node reachable at all".
    dist = {}
    q = deque()
    for s in seeds:
        dist[s] = 0.0
        q.append(s)
    while q:
        p = q.popleft()
        dp = dist[p]
        for j in nbr[p]:
            if kinematic[j]:
                continue                      # :576-579 -- never walk through kinematic
            nd = dp + math.dist(P[p], P[j])
            if nd < dist.get(j, float("inf")):
                dist[j] = nd
                q.append(j)

    unreachable = [i for i in dyn if i not in dist]
    report["dynamic_reachable"] = len(dyn) - len(unreachable)
    report["dynamic_unreachable"] = len(unreachable)
    report["replay_matches_author"] = (len(kin) == 2126 and len(dyn) == 3032
                                       and len(unreachable) == 5)

    detail = []
    for i in unreachable:
        z_i = P[i][2] * 100.0
        nb = sorted(nbr[i])
        detail.append({
            "v": i,
            "z_cm": round(z_i, 3),
            "g": G[i],
            "degree": len(nb),
            "neighbour_g": [G[j] for j in nb],
            "neighbour_z_cm": [round(P[j][2] * 100.0, 2) for j in nb],
            "neighbour_is_kinematic": [kinematic[j] for j in nb],
            "edge_cm": [round(math.dist(P[i], P[j]) * 100.0, 3) for j in nb],
        })
    report["unreachable_detail"] = detail
    report["cause_is_pocket"] = all(all(kinematic[j] for j in nbr[i]) for i in unreachable)

    # ---- the repair: make the dynamic set equal its own geodesic reach ---------------
    # A vertex the walk cannot enter is not a vertex to simulate. Declaring it kinematic
    # costs one rigid vertex and satisfies the invariant the generator actually needs:
    # "every dynamic vertex is reachable from the collar through dynamic nodes".
    # Peeling is iterated because demoting a vertex can isolate its last dynamic
    # neighbour -- the loop runs until the set stops shrinking.
    promoted = []
    cur = list(kinematic)
    changed = True
    while changed:
        changed = False
        for i in nodes:
            if cur[i]:
                continue
            if not any(not cur[j] for j in nbr[i]):
                cur[i] = True
                promoted.append(i)
                changed = True

    after_dyn = [i for i in nodes if not cur[i]]
    after_kin = [i for i in nodes if cur[i]]
    report["repair"] = {
        "promoted": len(promoted),
        "promoted_z_cm": sorted(round(P[i][2] * 100.0, 2) for i in promoted),
        "kinematic_after": len(after_kin),
        "dynamic_after": len(after_dyn),
        "g_range_promoted_before": ([round(min(G[i] for i in promoted), 6),
                                     round(max(G[i] for i in promoted), 6)]
                                    if promoted else []),
    }

    # Re-run the walk on the repaired mask to PROVE zero unreachable, rather than
    # trusting that the peel implies it.
    nbr_ok = all(
        any(not cur[j] for j in nbr[i]) for i in after_dyn) if after_dyn else True
    seeds2 = [i for i in after_kin if any(not cur[j] for j in nbr[i])]
    dd = {}
    qq = deque()
    for s in seeds2:
        dd[s] = 0.0
        qq.append(s)
    while qq:
        p = qq.popleft()
        for j in nbr[p]:
            if cur[j]:
                continue
            nd = dd[p] + math.dist(P[p], P[j])
            if nd < dd.get(j, float("inf")):
                dd[j] = nd
                qq.append(j)
    still = [i for i in after_dyn if i not in dd]
    report["repair"]["dynamic_after_reachable"] = len(after_dyn) - len(still)
    report["repair"]["dynamic_after_unreachable"] = len(still)
    report["repair"]["every_dynamic_has_dynamic_neighbour"] = nbr_ok
    report["repair"]["replay_after_repair_matches_author_target"] = (len(still) == 0)

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)

    print("nodes %d (unreferenced %d)  kinematic %d  dynamic %d"
          % (len(nodes), report["unreferenced_verts"], len(kin), len(dyn)))
    print("seeds %d   kinematic without a dynamic neighbour %d"
          % (len(seeds), report["kinematic_without_dynamic_neighbour"]))
    print("REPLAY  dynamic reachable %d  UNREACHABLE %d   matches author: %s"
          % (report["dynamic_reachable"], len(unreachable), report["replay_matches_author"]))
    for d in detail:
        print("   v=%-5d z=%.3f cm  g=%.6f  deg=%d  nbr_z=%s  edge_cm=%s"
              % (d["v"], d["z_cm"], d["g"], d["degree"], d["neighbour_z_cm"], d["edge_cm"]))
    print("cause is a kinematic-enclosed pocket: %s" % report["cause_is_pocket"])
    print("REPAIR  promote %d verts to kinematic (z %s)"
          % (len(promoted), report["repair"]["promoted_z_cm"]))
    print("        kinematic %d  dynamic %d  unreachable after %d  every dynamic has a "
          "dynamic neighbour %s"
          % (len(after_kin), len(after_dyn), len(still), nbr_ok))
    return 0 if report["replay_matches_author"] else 2


if __name__ == "__main__":
    sys.exit(main())
