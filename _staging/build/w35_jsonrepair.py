"""
W35 jsonrepair: structure-aware FBX tree repair, built on Blender's pure-stdlib
fbx2json / json2fbx pair. Emits several candidate trees so ONE UE session can
compare them.

Source tree: cm29.json  (nodes are ALREADY the correct cm locals: 95/7/16.1245/...)
The live defect is the x100 BASIS carried by both the Pose matrices and the skin
Cluster TransformLink matrices, which UE turns into root scale 100 + metre locals.

Variants (all keep cm29's correct cm node locals):
  cm31 : Pose Matrix basis / 100            (clusters untouched)
  cm32 : Pose node REMOVED                  (forces the node-built bind)
  cm33 : Pose basis / 100 AND Cluster TransformLink basis / 100
Usage: python w35_jsonrepair.py
"""
import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT_DIR = r"E:\GNight\_staging\blender\out"
SRC = os.path.join(OUT_DIR, "GN_Grandpa_v43_cm29.json")
BASIS_IDX = (0, 1, 2, 4, 5, 6, 8, 9, 10)


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def sub(n, name):
    for c in kids(n):
        if isinstance(c, list) and c and c[0] == name:
            return c
    return None


def children_with(n, name):
    return [c for c in kids(n) if isinstance(c, list) and c and c[0] == name]


def find_objects(tree):
    for n in tree:
        if isinstance(n, list) and n and n[0] == "Objects":
            return n
    return None


def matrix_list(mat_node):
    """Return the live 16-float list inside a Matrix / TransformLink node."""
    p = mat_node[1]
    if isinstance(p, list) and p and isinstance(p[0], list):
        return p[0]
    return p if isinstance(p, list) else None


def div_basis(mat, div):
    for i in BASIS_IDX:
        mat[i] = mat[i] / div


def scale_pose_basis(tree, div):
    objs = find_objects(tree)
    pose = sub(objs, "Pose")
    n = 0
    if pose:
        for pn in children_with(pose, "PoseNode"):
            m = sub(pn, "Matrix")
            if m:
                ml = matrix_list(m)
                if ml and len(ml) == 16:
                    div_basis(ml, div)
                    n += 1
    return n


def scale_cluster_tlink_basis(tree, div):
    objs = find_objects(tree)
    n = 0
    for d in children_with(objs, "Deformer"):
        if isinstance(d[1], list) and len(d[1]) > 2 and d[1][2] == "Cluster":
            tl = sub(d, "TransformLink")
            if tl:
                ml = matrix_list(tl)
                if ml and len(ml) == 16:
                    div_basis(ml, div)
                    n += 1
    return n


def strip_pose(tree):
    objs = find_objects(tree)
    before = len(kids(objs))
    objs[3] = [c for c in kids(objs) if not (isinstance(c, list) and c and c[0] == "Pose")]
    return before - len(objs[3])


def dump_globals(tree, tag):
    for n in tree:
        if isinstance(n, list) and n and n[0] == "GlobalSettings":
            p70 = sub(n, "Properties70")
            got = {}
            if p70:
                for p in kids(p70):
                    if isinstance(p, list) and p and p[0] == "P" and isinstance(p[1], list) \
                            and len(p[1]) >= 7 and p[1][0] in (
                                "UnitScaleFactor", "OriginalUnitScaleFactor",
                                "UpAxis", "UpAxisSign", "FrontAxis", "FrontAxisSign",
                                "CoordAxis", "CoordAxisSign"):
                        got[p[1][0]] = p[1][4:]
            print("  [%s] GlobalSettings: %s" % (tag, json.dumps(got)), flush=True)


with open(SRC, encoding="utf-8") as fh:
    base = json.load(fh)
print("source:", os.path.basename(SRC), flush=True)
dump_globals(base, "cm29")

PLAN = [
    ("cm31", "pose basis /100", ("pose",)),
    ("cm32", "pose REMOVED", ("strip",)),
    ("cm33", "pose basis /100 + cluster TLink basis /100", ("pose", "cluster")),
]

for name, desc, acts in PLAN:
    tree = json.loads(json.dumps(base))
    info = []
    if "pose" in acts:
        info.append("pose_basis_div=%d" % scale_pose_basis(tree, 100.0))
    if "strip" in acts:
        info.append("removed_nodes=%d" % strip_pose(tree))
    if "cluster" in acts:
        info.append("cluster_tlink_div=%d" % scale_cluster_tlink_basis(tree, 100.0))
    path = os.path.join(OUT_DIR, "GN_Grandpa_v43_%s.json" % name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(tree, fh)
    print("wrote %-8s %-46s %s  (%d bytes)" % (
        name, desc, ", ".join(info), os.path.getsize(path)), flush=True)

print("\nnext: json2fbx each *_src.json  (see the companion shell steps)", flush=True)
