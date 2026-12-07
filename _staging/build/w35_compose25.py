"""W35 step 2 (offline, no Unreal): compose the node-path skeleton's local chain and
compare it against the KNOWN-GOOD cm layout.

Schema measured this session: the json2fbx blob is the raw ASCII-FBX node form --
a list of sections, each [name, values, type, children].  A Model node is
["Model", [uid, "Model::name", "Mesh"], "Model", [children]] where a child
["Properties70", [], "", [ ["P", [propname, propname2, type, flags, v...], ...] ]].
Connections are ["C", ["OO", childUID, parentUID], "", []] under "Connections".

KNOWN-GOOD reference (the fixed USkeleton ref pose, measured in probe16 / the
Test-9 bindmap): LOCAL deltas 95, 7, 16.1245, 16, 14, 10 -> COMPONENT-SPACE z
95, 102, 118.1245, 134.1245, 148.1245, 158.1245, every bone's scale 1.0.

Usage: python w35_compose25.py <blob.json>
"""
import json
import math
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

CHAIN = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head")
EXPECT_LOCAL_Z = {"pelvis": 95.0, "spine_01": 7.0, "spine_02": 16.124507904052734,
                  "spine_03": 16.0, "neck": 14.0, "head": 10.0}
EXPECT_COMPOSED_Z = {"pelvis": 95.0, "spine_01": 102.0, "spine_02": 118.124507904052734,
                     "spine_03": 134.124507904052734, "neck": 148.124507904052734,
                     "head": 158.124507904052734}


def name_of(node):
    return node[0]


def vals(node):
    v = node[1]
    return v if isinstance(v, list) else []


def kids(node):
    if len(node) < 4:
        return []
    c = node[3]
    return c if isinstance(c, list) else []


def find_section(root, want):
    for n in root:
        if isinstance(n, list) and name_of(n) == want:
            return n
    return None


def walk(node, depth=0, acc=None):
    if acc is None:
        acc = []
    acc.append((depth, node))
    for c in kids(node):
        if isinstance(c, list):
            walk(c, depth + 1, acc)
    return acc


def props_map(model):
    out = {}
    for c in kids(model):
        if isinstance(c, list) and name_of(c) == "Properties70":
            for p in kids(c):
                if isinstance(p, list) and name_of(p) == "P":
                    a = vals(p)
                    if a:
                        out[str(a[0])] = a
    return out


def vec(row, default):
    if not row:
        return list(default)
    nums = [x for x in row[4:] if isinstance(x, (int, float))]
    while len(nums) < 3:
        nums.append(0.0)
    return [float(nums[0]), float(nums[1]), float(nums[2])]


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def euler_xyz_matrix(rx, ry, rz):
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    # FBX default RotationOrder = XYZ (R = Rz * Ry * Rx applied as row-vector * matrix)
    return [
        [cy * cz, cz * sx * sy - cx * sz, cx * cz * sy + sx * sz, 0.0],
        [cy * sz, cx * cz + sx * sy * sz, -cz * sx + cx * sy * sz, 0.0],
        [-sy, cy * sx, cx * cy, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]


def local_matrix(t, r_deg, s):
    m = euler_xyz_matrix(math.radians(r_deg[0]), math.radians(r_deg[1]), math.radians(r_deg[2]))
    for i in range(3):
        for j in range(3):
            m[i][j] *= s[j]
        m[i][3] = t[i]
    return m


def main(path):
    with open(path, encoding="utf-8") as fh:
        root = json.load(fh)

    print("SECTIONS", [n[0] for n in root if isinstance(n, list)])

    gs = find_section(root, "GlobalSettings")
    if gs:
        for row in walk(gs):
            if name_of(row[1]) in ("UnitScaleFactor", "UpAxis", "OriginalUnitScaleFactor"):
                print("GLOBAL", name_of(row[1]), vals(row[1]))

    objs = find_section(root, "Objects")
    models = {}
    order = []
    for m in kids(objs):
        if isinstance(m, list) and name_of(m) == "Model":
            a = vals(m)
            uid = str(a[0]) if a else None
            nm = str(a[1]).split("::")[0] if len(a) > 1 else "?"
            models[uid] = {"name": nm, "props": props_map(m), "uid": uid}
            order.append(uid)

    conns = find_section(root, "Connections")
    parent = {}
    n_conn = 0
    for c in kids(conns):
        if isinstance(c, list) and name_of(c) == "C":
            a = vals(c)
            if len(a) >= 3 and a[0] == "OO":
                child, par = str(a[1]), str(a[2])
                parent[child] = par
                n_conn += 1
    print("n_models", len(models), "n_OO_connections", n_conn)

    by_name = {}
    for uid, m in models.items():
        by_name.setdefault(m["name"], []).append(uid)

    print("--- chain nodes ---")
    prev_uid = None
    chain_uids = []
    for nm in CHAIN:
        cands = by_name.get(nm) or []
        if not cands:
            print("  %-9s ABSENT" % nm)
            chain_uids.append(None)
            continue
        uid = cands[0]
        chain_uids.append(uid)
        p = models[uid]["props"]
        t = vec(p.get("Lcl Translation"), (0, 0, 0))
        r = vec(p.get("Lcl Rotation"), (0, 0, 0))
        s = vec(p.get("Lcl Scaling"), (1, 1, 1))
        pre = p.get("PreRotation")
        inh = p.get("InheritType")
        print("  %-9s uid=%-6s parent=%-6s t=%-34s r=%-30s s=%s%s" % (
            nm, uid, parent.get(uid, "-"), t, r, s,
            ("  PRE=" + json.dumps(vals(pre))) if pre else "",
        ))
        if inh:
            print("      InheritType=%s" % (vals(inh),))

    print("--- composed (root-relative) ---")
    acc = [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]
    ok_pairs = []
    for nm, uid in zip(CHAIN, chain_uids):
        if uid is None:
            continue
        p = models[uid]["props"]
        t = vec(p.get("Lcl Translation"), (0, 0, 0))
        r = vec(p.get("Lcl Rotation"), (0, 0, 0))
        s = vec(p.get("Lcl Scaling"), (1, 1, 1))
        acc = mat_mul(acc, local_matrix(t, r, s))
        pos = [acc[i][3] for i in range(3)]
        scale = [math.sqrt(sum(acc[j][i] ** 2 for j in range(3))) for i in range(3)]
        local_z = t[2]
        flag = ""
        if nm in EXPECT_COMPOSED_Z:
            dz = pos[2] - EXPECT_COMPOSED_Z[nm]
            flag = "  dZ=%+.4f" % dz
            ok_pairs.append(abs(dz) < 0.05 and abs(scale[0] - 1.0) < 1e-3)
        print("  %-9s pos=(%8.4f,%8.4f,%8.4f) scale=(%.4f,%.4f,%.4f) localZ=%9.4f%s" % (
            nm, pos[0], pos[1], pos[2], scale[0], scale[1], scale[2], local_z, flag))

    scales_ok = all(
        abs(math.sqrt(sum(acc[j][i] ** 2 for j in range(3))) - 1.0) < 1e-3 for i in range(3)
    )
    print("--- verdict ---")
    print("chain_count", sum(1 for u in chain_uids if u), "of", len(CHAIN))
    print("all_pairs_match_expected", bool(ok_pairs) and all(ok_pairs))
    print("VERDICT", "NODE_PATH_CORRECT" if (ok_pairs and all(ok_pairs) and scales_ok)
          else "NODE_PATH_WRONG_SYNTHESIZE_FROM_FIXED_SKELETON")
    print("COMPOSE_DONE %s" % path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else
         r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm25.json")
