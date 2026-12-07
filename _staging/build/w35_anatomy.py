"""
W35 anatomy: dump the THREE independent bind matrix sources from an FBX JSON twin.
  1. Model node Lcl Translation / Rotation / PreRotation / Lcl Scaling  (node path)
  2. Pose -> PoseNode -> Matrix                                         (BindPose)
  3. Deformer -> Cluster -> Transform + TransformLink                   (skin bind)
Stdlib only (json), read-only. Usage: python w35_anatomy.py <file.fbx>
"""
import io
import sys
import json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
FBX = (sys.argv[1] if len(sys.argv) > 1 else
       r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm28.fbx")
d = json.load(open(FBX.replace(".fbx", ".json"), encoding="utf-8"))

root = {n[0]: n for n in d if isinstance(n, list) and n and isinstance(n[0], str)}


def kids(node):
    return node[3] if len(node) > 3 and isinstance(node[3], list) else []


def sub(node, name):
    for c in kids(node):
        if isinstance(c, list) and c and c[0] == name:
            return c
    return None


objs = sub(root.get("Objects", ["Objects", [], "", []]), None) or root["Objects"]
objs = root["Objects"]

# object id -> (name, type)
id2name = {}
for c in kids(objs):
    if isinstance(c, list) and c and c[0] in ("Model", "Deformer", "NodeAttribute") \
            and isinstance(c[1], list) and len(c[1]) > 1:
        id2name[c[1][0]] = (c[1][1].split("::")[0], c[0])

# Connections: (child_id, parent_id)
conn = root.get("Connections")
pairs = []
if conn:
    for c in kids(conn):
        if isinstance(c, list) and c and c[0] == "C" and isinstance(c[1], list):
            p = c[1]
            if len(p) >= 3:
                pairs.append((p[1], p[2]))

parent_of = {}
for ch, par in pairs:
    parent_of[ch] = par

BONES = ["pelvis", "spine_01", "spine_02", "spine_03", "neck", "head",
         "root", "GN_Endo", "thigh_L", "shin_L", "foot_L", "upperarm_L"]

print("file:", FBX.split("\\")[-1], flush=True)

# ---------- 1. node path ----------
print("\n== [1] MODEL NODE PROPS ==", flush=True)
for c in kids(objs):
    if isinstance(c, list) and c and c[0] == "Model" and isinstance(c[1], list) \
            and len(c[1]) > 2 and c[1][2] == "LimbNode":
        nm = c[1][1].split("::")[0]
        if nm not in BONES:
            continue
        pr = {}
        p70 = sub(c, "Properties70")
        if p70:
            for p in kids(p70):
                if isinstance(p, list) and p and p[0] == "P" and isinstance(p[1], list) \
                        and len(p[1]) >= 7:
                    pr[p[1][0]] = tuple(round(v, 4) if isinstance(v, float) else v
                                        for v in p[1][4:7])
        print("  %-12s T=%s R=%s PreR=%s S=%s" % (
            nm, pr.get("Lcl Translation"), pr.get("Lcl Rotation"),
            pr.get("PreRotation"), pr.get("Lcl Scaling")), flush=True)

# ---------- 2. pose ----------
print("\n== [2] POSE MATRICES (T + diagonal + basis scale) ==", flush=True)
pose = sub(objs, "Pose")
if pose:
    for ch in kids(pose):
        if isinstance(ch, list) and ch and ch[0] == "PoseNode":
            node = mx = None
            n = sub(ch, "Node")
            m = sub(ch, "Matrix")
            if n and isinstance(n[1], list) and n[1]:
                node = n[1][0]
            if m and isinstance(m[1], list):
                mx = m[1][0] if isinstance(m[1][0], list) else m[1]
            nm = id2name.get(node, (node, "?"))[0]
            if nm in BONES and isinstance(mx, list) and len(mx) == 16:
                import math
                r = [mx[0], mx[1], mx[2], mx[4], mx[5], mx[6], mx[8], mx[9], mx[10]]
                rowlen = [math.sqrt(sum(mx[i * 4 + j] ** 2 for j in range(3)))
                          for i in range(3)]
                print("  %-12s T=(%.2f,%.2f,%.2f) D=(%.2f,%.2f,%.2f) |row|=(%.2f,%.2f,%.2f)"
                      % (nm, mx[12], mx[13], mx[14], mx[0], mx[5], mx[10],
                         rowlen[0], rowlen[1], rowlen[2]), flush=True)
else:
    print("  NO Pose node", flush=True)

# ---------- 3. clusters ----------
print("\n== [3] SKIN CLUSTER Transform / TransformLink ==", flush=True)
ncl = 0
for c in kids(objs):
    if isinstance(c, list) and c and c[0] == "Deformer" and isinstance(c[1], list) \
            and len(c[1]) > 2 and c[1][2] == "Cluster":
        ncl += 1
        cid = c[1][0]
        # climb Connections: Cluster -> Deformer(Skin) ; Cluster -> Model
        tgt = None
        for ch, par in pairs:
            if ch == cid and par in id2name and id2name[par][1] == "Model":
                tgt = id2name[par][0].split("::")[0]
        if tgt not in BONES:
            continue
        tl = sub(c, "TransformLink")
        tr = sub(c, "Transform")
        def mat(e):
            if not e or not isinstance(e[1], list):
                return None
            m = e[1][0] if isinstance(e[1][0], list) else e[1]
            return m if isinstance(m, list) and len(m) == 16 else None
        tl_m, tr_m = mat(tl), mat(tr)
        import math
        def rl(m):
            return tuple(round(math.sqrt(sum(m[i * 4 + j] ** 2 for j in range(3))), 3)
                         for i in range(3)) if m else None
        print("  %-12s TLink T=(%.2f,%.2f,%.2f) |row|=%s" % (
            tgt, tl_m[12], tl_m[13], tl_m[14], rl(tl_m)) if tl_m else
            "  %-12s TLink NONE" % tgt, flush=True)
print("  clusters found:", ncl, flush=True)
