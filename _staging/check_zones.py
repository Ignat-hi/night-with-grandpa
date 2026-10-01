import os
OUT = r"E:\GNight\_staging\geo\out"
names = ["SM_Home_Walls","SM_Home_Floor","SM_Home_Ceiling","SM_Home_Roof","SM_Home_DoorInt"]
for n in names:
    p = os.path.join(OUT, n + ".obj")
    if not os.path.exists(p):
        print(n, "MISSING"); continue
    V=[]
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("v "):
                V.append([float(x) for x in line.split()[1:4]])
    xs=[v[0] for v in V]; ys=[v[1] for v in V]; zs=[v[2] for v in V]
    print("%-18s verts=%-6d x[%7.0f..%7.0f] y[%7.0f..%7.0f] z[%6.0f..%6.0f]" %
          (n, len(V), min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)))
print()
print("spec zone rects (gen_home.py:261-267):")
for tag,r in [("V1 H1 vestibule",(0,320,0,260)),("V2 H2 corridor",(320,1020,0,180)),
              ("V3 H3 kitchen",(320,640,180,480)),("V4 H4 main",(1020,1560,180,640)),
              ("V5 H5 bedroom",(640,1020,180,520))]:
    print("  %-16s x %4d..%4d  y %4d..%4d" % (tag, r[0],r[1],r[2],r[3]))
print()
print("does any mesh have geometry inside the H2 corridor box x 320..1020, y 0..180?")
for n in names:
    p=os.path.join(OUT,n+".obj")
    if not os.path.exists(p): continue
    V=[]
    with open(p,encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("v "): V.append([float(x) for x in line.split()[1:4]])
    k=[v for v in V if 320<=v[0]<=1020 and 0<=v[1]<=180]
    print("  %-18s %d verts" % (n,len(k)))