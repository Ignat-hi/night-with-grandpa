import io, sys, json, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
d = json.load(open(r"E:\GNight\_staging\w32_bodysetup.json", encoding="utf-8"))
cv = d["AggGeom"]["AggGeom"]["convexElems"]
print("convex elements:", len(cv))
p = math.radians(18.0)
SP = math.sin(p)
CP = math.cos(p)
S = 2.7624309392265194
TX, TY, TZ = 2500.0, -2083.0, 0.0


def wv(v):
    # UE row-vector pitch matrix (engine source RotationTranslationMatrix.h):
    # M[0]=(CP,0,SP) M[1]=(0,1,0) M[2]=(-SP,0,CP); world = T + S*(v*M)
    x, y, z = v["x"], v["y"], v["z"]
    X = S * (x * CP + z * (-SP))
    Y = S * y
    Z = S * (x * SP + z * CP)
    return (TX + X, TY + Y, TZ + Z)


n = 0
west = []
for el in cv:
    for v in el["vertexData"]:
        n += 1
        w = wv(v)
        if w[0] < 2250.0:
            west.append((round(w[0], 1), round(w[1], 1), round(w[2], 1)))
print("verts total:", n)
print("verts with world-x<2250:", len(west))
for w in sorted(west)[:20]:
    print("  ", w)
print("capsule box x[2066,2134] y[-2134,-2066] z[118,282]")
