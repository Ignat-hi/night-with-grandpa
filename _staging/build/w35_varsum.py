"""W35 variant summariser (offline, no Unreal).

Purpose: decide which FBX-blob variant, if any, already has Pose (BindPose)
records NEUTRALISED so the UE importer takes the NODE path (which cm25 proved
yields all-scales-1.0 ref bones) while carrying cm29's sane node locals.

For each blob it prints:
  * every GlobalSettings Properties70 row verbatim (UnitScaleFactor / axis rows)
  * object-kind census (Pose, PoseNode, Geometry, Deformer, Cluster, Animation*)
  * bone-model count and the mesh Geometry vertex count
  * a hash of the 26-model node-local table (so variants with identical nodes
    are visible as identical hashes)

Usage: python w35_varsum.py <blob.json> [<blob2.json> ...]
"""
import hashlib
import io
import json
import sys
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def vals(n):
    return n[1] if len(n) > 1 and isinstance(n[1], list) else []


def sect(root, want):
    for n in root:
        if isinstance(n, list) and n[0] == want:
            return n
    return None


def walk(n, out=None):
    if out is None:
        out = []
    out.append(n)
    for c in kids(n):
        if isinstance(c, list):
            walk(c, out)
    return out


def props(node):
    out = {}
    for c in kids(node):
        if isinstance(c, list) and c[0] == "Properties70":
            for p in kids(c):
                if isinstance(p, list) and p[0] == "P":
                    a = vals(p)
                    if a:
                        out[str(a[0])] = a
    return out


def v3(row, dflt):
    if not row:
        return list(dflt)
    nums = [float(x) for x in row[4:] if isinstance(x, (int, float))]
    while len(nums) < 3:
        nums.append(0.0)
    return nums[:3]


def swalk_vals(node, want):
    """First child named `want`, return its vals()."""
    for c in kids(node):
        if isinstance(c, list) and c[0] == want:
            return vals(c)
    return None


def report(path):
    print("=" * 100)
    print("BLOB", path)
    with open(path, encoding="utf-8") as fh:
        root = json.load(fh)

    print("  TOP_SECTIONS", [n[0] for n in root if isinstance(n, list)])

    gs = sect(root, "GlobalSettings")
    if gs:
        for c in kids(gs):
            if isinstance(c, list) and c[0] == "Properties70":
                for p in kids(c):
                    if isinstance(p, list) and p[0] == "P":
                        print("  GS.P", vals(p))
            elif isinstance(c, list):
                print("  GS.%s %s" % (c[0], vals(c)))

    defs = sect(root, "Definitions")
    if defs:
        for c in kids(defs):
            if isinstance(c, list) and c[0] == "ObjectType":
                a = vals(c)
                print("  DEF %s count=%s" % (a[1] if len(a) > 1 else "?", a[2] if len(a) > 2 else "?"))

    objs = sect(root, "Objects")
    if objs is None:
        print("  <no Objects>")
        return

    kinds = Counter()
    pose_nodes = 0
    geom_verts = None
    geom_polys = None
    models = {}
    for m in kids(objs):
        if not isinstance(m, list):
            continue
        kind = m[0]
        kinds[kind] += 1
        if kind == "Pose":
            pose_nodes += sum(1 for c in kids(m) if isinstance(c, list) and c[0] == "PoseNode")
        if kind == "Geometry":
            v = swalk_vals(m, "Vertices")
            if v is not None:
                geom_verts = len(v)
            p = swalk_vals(m, "PolygonVertexIndex")
            if p is not None:
                geom_polys = len(p)
        if kind == "Model":
            a = vals(m)
            nm = str(a[1]).split("::")[0] if len(a) > 1 else "?"
            pr = props(m)
            models[nm] = (tuple(round(x, 6) for x in v3(pr.get("Lcl Translation"), (0, 0, 0))),
                          tuple(round(x, 6) for x in v3(pr.get("Lcl Rotation"), (0, 0, 0))),
                          tuple(round(x, 6) for x in v3(pr.get("Lcl Scaling"), (1, 1, 1))))

    print("  KINDS", dict(sorted(kinds.items())))
    print("  posenodes=%d  geom_verts=%s geom_polys=%s  models=%d" % (pose_nodes, geom_verts, geom_polys, len(models)))
    table = "\n".join("%s|%s|%s|%s" % (k, v[0], v[1], v[2]) for k, v in sorted(models.items()))
    print("  NODE_TABLE_SHA %s" % hashlib.sha256(table.encode()).hexdigest()[:16])
    print("  MESH_MODELS %s" % [k for k in models if k.upper().endswith("GRANDPA") or k == "GN_Grandpa"])


if __name__ == "__main__":
    paths = sys.argv[1:]
    for p in paths:
        try:
            report(p)
        except Exception as exc:  # noqa: BLE001
            print("BLOB %s -> ERROR %s: %s" % (p, type(exc).__name__, exc))
    print("VARSUM_DONE")
