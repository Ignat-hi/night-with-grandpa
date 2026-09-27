import numpy as np
p = r"E:\GNight\_staging\geo\SM_FactoryFloor.obj"
V=[];F=[]
for ln in open(p):
    if ln.startswith("v "): V.append([float(x) for x in ln[2:].split()])
    elif ln.startswith("f "): F.append([int(t.split("/")[0]) for t in ln[2:].split()])
a=np.asarray(V)
bad=[]
for i,f in enumerate(F):
    t=a[[k-1 for k in f]]
    cr=np.linalg.norm(np.cross(t[1]-t[0], t[2]-t[0]))
    if cr < 1e-6 or len({tuple(r) for r in t})<3: bad.append((i,cr,t))
print("faces",len(F),"bad",len(bad))
for i,cr,t in bad:
    print("face",i,"cross=%.4e"%cr, np.round(t,4).tolist())
