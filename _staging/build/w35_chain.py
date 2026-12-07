"""W35 step 2 sweep (offline, no Unreal): which blob has SANE bone node locals?

For each blob, reports GlobalSettings (UnitScaleFactor/UpAxis), then the chain
GN_Endo..head with each bone's node Lcl Translation/Rotation/Scaling, the inverse
axis-mapped UE local, and the composed root-relative position.  A variant is
"sane" when every bone's node scale ~= 1 and the local translation magnitudes
match the KNOWN-GOOD UE ref-pose locals 95, 7, 16.1245, 16, 14, 10.

Axis convention derived this session from cm25's own data: the fixed UE ref pose
pelvis (0,-95,0) corresponds to FBX node (0,95,0) under root's +90degX, i.e.
UE = (fbx_x, -fbx_z, fbx_y) with the root rotation stripped.  It is PRINTED, not
assumed: both the raw FBX local and the UE-mapped local are shown.

Usage: python w35_chain.py <blob.json> [<blob2.json> ...]
"""
import json
import math
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

CHAIN = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head")
EXPECT_LOCAL = {"pelvis": 95.0, "spine_01": 7.0, "spine_02": 16.124507904052734,
                "spine_03": 16.0, "neck": 14.0, "head": 10.0}
EXPECT_COMPOSED_Z = {"pelvis": 95.0, "spine_01": 102.0, "spine_02": 118.124507904052734,
                     "spine_03": 134.124507904052734, "neck": 148.124507904052734,
                     "head": 158.124507904052734}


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


def props(model):
    out = {}
    for c in kids(model):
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


def mmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def rot_m(rx, ry, rz):
    cx, sx = math.cos(math.radians(rx)), math.sin(math.radians(rx))
    cy, sy = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    cz, sz = math.cos(math.radians(rz)), math.sin(math.radians(rz))
    return [[cy * cz, cz * sx * sy - cx * sz, cx * cz * sy + sx * sz, 0.0],
            [cy * sz, cx * cz + sx * sy * sz, -cz * sx + cx * sy * sz, 0.0],
            [-sy, cy * sx, cx * cy, 0.0],
            [0.0, 0.0, 0.0, 1.0]]


def lmat(t, r, s):
    m = rot_m(r[0], r[1], r[2])
    for i in range(3):
        for j in range(3):
            m[i][j] *= s[j]
        m[i][3] = t[i]
    return m


def mag(v):
    return math.sqrt(sum(x * x for x in v))


def report(path):
    print("=" * 100)
    print("BLOB", path)
    with open(path, encoding="utf-8") as fh:
        root = json.load(fh)

    gs = sect(root, "GlobalSettings")
    if gs:
        shown = 0
        for n in walk(gs):
            nm = n[0]
            if nm in ("UnitScaleFactor", "OriginalUnitScaleFactor", "UpAxis", "UpAxisSign",
                      "FrontAxis", "FrontAxisSign", "CoordAxis", "CoordAxisSign"):
                print("  GLOBAL %-24s %s" % (nm, vals(n)))
                shown += 1
        if not shown:
            print("  GLOBAL <none of the usual rows>; children:",
                  [c[0] for c in kids(gs)][:20])
    else:
        print("  GLOBAL <no GlobalSettings section>")

    objs = sect(root, "Objects")
    if objs is None:
        print("  no Objects")
        return
    models, order = {}, []
    for m in kids(objs):
        if isinstance(m, list) and m[0] == "Model":
            a = vals(m)
            uid = str(a[0]) if a else None
            nm = str(a[1]).split("::")[0] if len(a) > 1 else "?"
            models[uid] = {"name": nm, "props": props(m)}
            order.append(uid)
    by_name = {}
    for uid, m in models.items():
        by_name.setdefault(m["name"], uid)
    print("  models=%d" % len(models))

    acc = [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]
    rows, sane, composed_ok = [], [], []
    for nm in CHAIN:
        uid = by_name.get(nm)
        if uid is None:
            rows.append("  %-9s ABSENT" % nm)
            continue
        p = models[uid]["props"]
        t, r, s = v3(p.get("Lcl Translation"), (0, 0, 0)), v3(p.get("Lcl Rotation"), (0, 0, 0)), v3(p.get("Lcl Scaling"), (1, 1, 1))
        acc = mmul(acc, lmat(t, r, s))
        pos = [acc[i][3] for i in range(3)]
        # UE mapping of the FBX local: UE = (fbx_x, -fbx_z, fbx_y) with root 90X stripped
        ue = [t[0], -t[2], t[1]]
        s_mag = mag(s)
        exp = EXPECT_LOCAL.get(nm)
        tag = ""
        if exp is not None:
            ok = abs(mag(ue) - exp) < 0.05
            sane.append(ok)
            tag = "  ueLocalMag=%.4f exp=%.4f %s" % (mag(ue), exp, "OK" if ok else "MISMATCH")
        if nm in EXPECT_COMPOSED_Z:
            composed_ok.append(abs(pos[2] - EXPECT_COMPOSED_Z[nm]) < 0.5)
        rows.append("  %-9s t=%-30s r=%-40s s=%-26s scaleMag=%.4f fbxZpos=%9.4f%s" % (
            nm, [round(x, 4) for x in t], [round(x, 2) for x in r],
            [round(x, 4) for x in s], s_mag, pos[2], tag))
    for row in rows:
        print(row)
    print("  SANE_LOCALS %d/%d   COMPOSED_OK %d/%d   VERDICT %s" % (
        sum(sane), len(sane), sum(composed_ok), len(composed_ok),
        "SANE_CANDIDATE" if sane and all(sane) and composed_ok and all(composed_ok)
        else "NOT_SANE"))


if __name__ == "__main__":
    paths = sys.argv[1:] or [r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm25.json"]
    for p in paths:
        try:
            report(p)
        except Exception as exc:  # noqa: BLE001
            print("BLOB %s -> ERROR %s: %s" % (p, type(exc).__name__, exc))
    print("CHAIN_SWEEP_DONE")
