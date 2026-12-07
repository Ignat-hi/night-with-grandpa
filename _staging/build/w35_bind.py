import io, sys, json, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
FBX = sys.argv[1] if len(sys.argv) > 1 else r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm28.fbx"
d = json.load(open(FBX.replace(".fbx", ".json"), encoding="utf-8"))
root = {}
for n in d:
    if isinstance(n, list) and n and isinstance(n[0], str):
        root[n[0]] = n
objs = root["Objects"]


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def sub(n, nm):
    for c in kids(n):
        if isinstance(c, list) and c and c[0] == nm:
            return c
    return None


def mat(e):
    if not e or not isinstance(e[1], list):
        return None
    v = e[1][0] if e[1][0] and isinstance(e[1][0], list) else e[1]
    return v if isinstance(v, list) and len(v) == 16 else None


def rowlens(m):
    return tuple(round(math.sqrt(sum(m[i * 4 + j] ** 2 for j in range(3))), 3) for i in range(3))


id2 = {}
for c in kids(objs):
    if isinstance(c, list) and c and c[0] == "Model" and isinstance(c[1], list):
        id2[c[1][0]] = c[1][1].split("::")[0]

pairs = []
conn = root.get("Connections")
for c in kids(conn):
    if isinstance(c, list) and c and c[0] == "C" and isinstance(c[1], list) and len(c[1]) >= 3:
        pairs.append((c[1][1], c[1][2]))

print("== CLUSTERS ==", flush=True)
n = 0
for c in kids(objs):
    if isinstance(c, list) and c and c[0] == "Deformer" and isinstance(c[1], list) \
            and len(c[1]) > 2 and c[1][2] == "Cluster":
        n += 1
        cid = c[1][0]
        tgt = next((id2.get(p, "?") for ch, p in pairs if ch == cid and p in id2), "?")
        tl = mat(sub(c, "TransformLink"))
        tr = mat(sub(c, "Transform"))
        if n <= 8:
            print("  %-12s TLink T=(%.2f,%.2f,%.2f) |row|=%s  local T=(%.2f,%.2f,%.2f) |row|=%s" % (
                tgt, tl[12], tl[13], tl[14], rowlens(tl), tr[12], tr[13], tr[14], rowlens(tr)), flush=True)
print("  total clusters:", n, flush=True)

print("\n== GEOMETRY ==", flush=True)
for c in kids(objs):
    if isinstance(c, list) and c and c[0] == "Geometry" and isinstance(c[1], list):
        print("  name:", c[1][1], "type:", c[1][2], flush=True)
        v = sub(c, "Vertices")
        if v and isinstance(v[1], list):
            arr = v[1][0] if v[1][0] and isinstance(v[1][0], list) else v[1]
            if isinstance(arr, list) and arr and isinstance(arr[0], (int, float)):
                xs = arr[0::3]; ys = arr[1::3]; zs = arr[2::3]
                print("  verts:", len(arr) // 3,
                      "min=(%.4f,%.4f,%.4f)" % (min(xs), min(ys), min(zs)),
                      "max=(%.4f,%.4f,%.4f)" % (max(xs), max(ys), max(zs)), flush=True)
            else:
                print("  Vertices props len:", len(arr), "first:", json.dumps(arr)[:120], flush=True)
