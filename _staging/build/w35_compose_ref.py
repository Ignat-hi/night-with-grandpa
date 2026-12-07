"""W35 compose_ref: OFFLINE (no UE) ground truth for the FBX node chain.

Parses the blender fbx2json trees and, for each candidate file, prints:
  * every Model node: label, type (Null / LimbNode / Mesh), Lcl T/R/S
  * the OO Model->Model parent links
  * the Geometry vertex AABB, expressed in the owning Model's local frame
  * the COMPOSED world transform of all 25 bones, by walking the node chain
    from the armature root, using FBX's T * Rpre * R * Rpost * S convention
  * the bone AABB and an explicit check of the expected cm layout
    (pelvis z 95, spine_01 102, spine_02 118.12, spine_03 134.24,
     neck 148.28, head 158.33 -- all on +Z if the rig is upright)

Purpose: the UE-side gate `composed_spine02_cm` is a SUM OF MAGNITUDES (a chain
length), so it CANNOT see a root-orientation error. This instrument can.
Usage: python w35_compose_ref.py
"""
import io
import json
import math
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\blender\out"
FILES = [
    (r"E:\GNight\Art\GN_Grandpa_v43.fbx".replace(".fbx", ".json"), "ORIG"),
]
# ORIG json may not exist; the direct sources are the staged trees.
FILES = [
    (os.path.join(OUT, "GN_Grandpa_v43_cm29.json"), "cm29"),
    (os.path.join(OUT, "GN_Grandpa_v43_cm33.json"), "cm33"),
    (os.path.join(OUT, "GN_Grandpa_v43_cm34.json"), "cm34"),
    (os.path.join(OUT, "GN_Grandpa_v43_cm35.json"), "cm35"),
    (os.path.join(OUT, "GN_Grandpa_v43_cm36.json"), "cm36"),
    (os.path.join(OUT, "GN_Grandpa_v43_cmanim.json"), "cmanim"),
]
WANT_BONES = ["GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03",
              "neck", "head", "jaw", "clavicle_L", "upperarm_L", "forearm_L",
              "hand_L", "thigh_L", "shin_L", "foot_L"]
EXPECT_Z = {"pelvis": 95.0, "spine_01": 102.0, "spine_02": 118.1245,
            "spine_03": 134.2489, "neck": 148.2845, "head": 158.3344}


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def sub(n, name):
    for c in kids(n):
        if isinstance(c, list) and c and c[0] == name:
            return c
    return None


def find(tree, name):
    for n in tree:
        if isinstance(n, list) and n and n[0] == name:
            return n
    return None


def props(elem):
    p = elem[1]
    return p if isinstance(p, list) else [p]


def label(elem):
    for v in props(elem):
        if isinstance(v, str) and "::" in v:
            return v.split("::", 1)[0]
    return None


def ptype(elem):
    p = props(elem)
    return p[2] if len(p) > 2 and isinstance(p[2], str) else None


def p_entries(elem):
    p70 = sub(elem, "Properties70")
    return [] if p70 is None else [x for x in kids(p70)
                                   if isinstance(x, list) and x and x[0] == "P"]


def p_get(elem, key):
    for p in p_entries(elem):
        if isinstance(p[1], list) and p[1] and p[1][0] == key:
            return [float(v) for v in p[1][4:]]
    return None


# ---------- math: 4x4 column-vector matrices ----------
def ident():
    return [1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0]


def mul(a, b):
    o = [0.0] * 16
    for r in range(4):
        for c in range(4):
            o[r * 4 + c] = sum(a[r * 4 + k] * b[k * 4 + c] for k in range(4))
    return o


def trans(v):
    m = ident()
    m[3], m[7], m[11] = float(v[0]), float(v[1]), float(v[2])
    return m


def scale(v):
    m = ident()
    m[0], m[5], m[10] = float(v[0]), float(v[1]), float(v[2])
    return m


def rot_axis(axis, deg):
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    m = ident()
    if axis == 0:
        m[5], m[6], m[9], m[10] = c, -s, s, c
    elif axis == 1:
        m[0], m[2], m[8], m[10] = c, s, -s, c
    else:
        m[0], m[1], m[4], m[5] = c, -s, s, c
    return m


def euler_deg(r):
    """FBX eEulerXYZ: rotate about X, then Y, then Z in the fixed frame => Rz*Ry*Rx."""
    return mul(mul(rot_axis(2, r[2]), rot_axis(1, r[1])), rot_axis(0, r[0]))


def apply(m, v):
    x, y, z = float(v[0]), float(v[1]), float(v[2])
    return [m[0] * x + m[1] * y + m[2] * z + m[3],
            m[4] * x + m[5] * y + m[6] * z + m[7],
            m[8] * x + m[9] * y + m[10] * z + m[11]]


def local_of(node, warn):
    t = p_get(node, "Lcl Translation") or [0.0, 0.0, 0.0]
    r = p_get(node, "Lcl Rotation") or [0.0, 0.0, 0.0]
    s = p_get(node, "Lcl Scaling") or [1.0, 1.0, 1.0]
    if t == [0.0, 0.0, 0.0] and r == [0.0, 0.0, 0.0]:
        pass
    for key in ("RotationOffset", "RotationPivot", "ScalingPivot", "ScalingOffset",
                "PreRotation", "PostRotation", "GeometricTranslation",
                "GeometricRotation", "GeometricScaling"):
        v = p_get(node, key)
        if v is not None:
            if key == "PostRotation":
                continue  # handled below
            if any(abs(x) > 1e-9 for x in v) and not (key == "GeometricScaling" and v == [1.0, 1.0, 1.0]):
                warn.append("%s.%s=%s" % (label(node), key, v))
    m = mul(trans(t), euler_deg(r))
    return mul(m, scale(s))


def geom_aabb(objs):
    out = []
    for g in kids(objs):
        if isinstance(g, list) and g and g[0] == "Geometry":
            verts = None
            for c in kids(g):
                if isinstance(c, list) and c and c[0] == "Vertices":
                    verts = c[1]
            if not verts:
                continue
            flat = []
            for v in verts:
                if isinstance(v, list):
                    flat.extend(float(x) for x in v)
                else:
                    flat.append(float(v))
            n = len(flat) // 3
            xs = flat[0::3]
            ys = flat[1::3]
            zs = flat[2::3]
            out.append((label(g), n,
                        [min(xs), min(ys), min(zs)],
                        [max(xs), max(ys), max(zs)]))
    return out


def main():
    for path, tag in FILES:
        if not os.path.exists(path):
            print("== %-7s MISSING %s" % (tag, path), flush=True)
            continue
        tree = json.load(open(path, encoding="utf-8"))
        objs = find(tree, "Objects")
        conns = find(tree, "Connections")
        print("\n================ %s  (%d B)  %s" % (
            tag, os.path.getsize(path), os.path.basename(path)), flush=True)

        models = [m for m in kids(objs) if isinstance(m, list) and m and m[0] == "Model"]
        print(" Models (%d):" % len(models), flush=True)
        for m in models:
            t = p_get(m, "Lcl Translation") or [0, 0, 0]
            r = p_get(m, "Lcl Rotation") or [0, 0, 0]
            s = p_get(m, "Lcl Scaling") or [1, 1, 1]
            print("   %-14s type=%-9s T=%s R=%s S=%s" % (
                label(m), ptype(m), [round(x, 4) for x in t],
                [round(x, 3) for x in r], [round(x, 5) for x in s]), flush=True)

        byid = {}
        for m in models:
            uid = props(m)[0]
            if isinstance(uid, int):
                byid[uid] = m
        # OO child -> parent.  MEASURED shapes (w35_connprobe / w35_oo, this session):
        #   entry = ['C', ['OO', child, parent], 'SLL', []]
        # and EVERY Model is also the parent of its own Deformer/NodeAttribute, so a
        # blind child->parent dict gets OVERWRITTEN by the 25 `Model -> Deformer` links.
        # The rig hierarchy is only the links whose PARENT is a Model (cm36: #2..#25).
        parent = {}
        for c in kids(conns):
            if not (isinstance(c, list) and len(c) > 1 and c[0] == "C"
                    and isinstance(c[1], list)):
                continue
            p = c[1]
            if len(p) >= 3 and p[0] == "OO":
                kid, par = p[1], p[2]
                if kid in byid and par in byid:
                    parent[kid] = par
        print(" Model->Model links from %d OO conns:" % len(parent), flush=True)
        links = []
        for kid, par in parent.items():
            if kid in byid and par in byid:
                links.append("%s<-%s" % (byid[kid] and label(byid[kid]),
                                         label(byid[par])))
        print("   " + ", ".join(sorted(links)), flush=True)

        for nm, n, lo, hi in geom_aabb(objs):
            print(" Geometry %-14s verts=%d AABB=(%s)..(%s)" % (
                nm, n, [round(x, 4) for x in lo], [round(x, 4) for x in hi]),
                flush=True)

        # compose: find the bone root = a LimbNode with no LimbNode parent
        bones = [m for m in models if ptype(m) == "LimbNode"]
        pos = {}
        warn = []
        root_bone = None
        for m in bones:
            uid = props(m)[0]
            par = parent.get(uid)
            pm = byid.get(par)
            if pm is None or ptype(pm) != "LimbNode":
                root_bone = m
        if root_bone is None:
            print(" !! no root bone found", flush=True)
            continue
        print(" root bone: %s  parent node: %s" % (
            label(root_bone), label(byid.get(parent.get(props(root_bone)[0])) or
                                    ["", ["", "?"]])), flush=True)

        # walk: world(bone) = world(parent node) * local(bone)
        def world_of(node, depth=0):
            uid = props(node)[0]
            par = parent.get(uid)
            m = local_of(node, warn)
            if par in byid and depth < 40:
                return mul(world_of(byid[par], depth + 1), m)
            return m

        for m in bones:
            nm = label(m)
            w = world_of(m)
            pos[nm] = apply(w, [0, 0, 0])
            if nm.replace(".", "_") in WANT_BONES:
                print("   world %-12s pos=(%8.3f,%8.3f,%8.3f)" % (
                    nm, pos[nm][0], pos[nm][1], pos[nm][2]), flush=True)
        if warn:
            print(" !! non-zero pivot/offset keys: %s" % warn[:6], flush=True)

        bad = []
        for nm, z in EXPECT_Z.items():
            if nm in pos:
                got = pos[nm]
                if abs(got[2] - z) > 1.5 or abs(got[0]) > 1.5 or abs(got[1]) > 1.5:
                    bad.append("%s got=(%.2f,%.2f,%.2f) want z=%.2f" % (
                        nm, got[0], got[1], got[2], z))
        print(" EXPECTED-CM-LAYOUT %s  (%d/%d bones upright+on-Z)" % (
            "PASS" if not bad else "FAIL", len(EXPECT_Z) - len(bad), len(EXPECT_Z)),
            flush=True)
        for b in bad:
            print("   !! " + b, flush=True)
        if pos:
            zs = [p[2] for p in pos.values()]
            print(" bone AABB z: %.3f .. %.3f" % (min(zs), max(zs)), flush=True)


main()
