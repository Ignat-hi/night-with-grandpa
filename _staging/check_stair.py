import re
p = r"E:\GNight\_staging\geo\out\SM_Home_Floor.obj"
V=[]
with open(p, encoding="utf-8") as fh:
    for line in fh:
        if line.startswith("v "):
            V.append([float(x) for x in line.split()[1:4]])
SX0,SX1,SY0,SY1 = 4.0,120.0,112.0,256.0
inside=[v for v in V if SX0+4 < v[0] < SX1-4 and SY0+4 < v[1] < SY1-4]
zs = sorted(set(round(v[2],2) for v in inside))
print("SM_Home_Floor.obj  total verts :", len(V))
print("verts inside the stair footprint (x 8..116, y 116..252):", len(inside))
print("distinct Z heights there :", len(zs))
print("heights :", zs)
if len(zs) >= 2:
    rise = zs[1]-zs[0]; going=(SY1-SY0)/7
    import math
    print("step pitch : %.3f cm over %.3f cm going = %.1f deg" % (rise, going, math.degrees(math.atan2(rise,going))))
    print("agent_max_slope 44.0 deg ->", "INSIDE" if math.degrees(math.atan2(rise,going)) < 44.0 else "OUTSIDE")