# Precise per-eye geometry. Read-only.
import numpy as np
from PIL import Image
import math

FACE = "E:/GNight/Art/WIP/antag_face_4k.png"
MASK = "E:/GNight/Art/WIP/antag_eye_mask_4k.png"

f = np.asarray(Image.open(FACE).convert("RGB")).astype(np.int16)
m = np.asarray(Image.open(MASK).convert("L"))

white = np.all(f >= 250, axis=2)
print("=== FACE white rects (thr>=250) ===")
# label connected components crudely by scanning column runs
cols = white.sum(axis=0)
def runs(v, thr):
    out=[];inr=False
    for i,x in enumerate(v):
        if x>thr and not inr: inr=True;s=i
        elif x<=thr and inr: inr=False;out.append((s,i-1))
    if inr: out.append((s,len(v)-1))
    return out
cruns=[r for r in runs(cols,50) if r[1]-r[0]>50]
print("candidate col runs:", cruns)
for (x0,x1) in cruns:
    sub = white[:, x0:x1+1]
    rruns=[r for r in runs(sub.sum(axis=1),50) if r[1]-r[0]>20]
    for (y0,y1) in rruns:
        blk = white[y0:y1+1, x0:x1+1]
        ys,xs=np.nonzero(blk)
        print(f"  RECT x {x0}-{x1} (w {x1-x0+1})  y {y0}-{y1} (h {y1-y0+1})  fill {blk.mean()*100:.2f}%  "
              f"tight x {x0+xs.min()}-{x0+xs.max()} tight y {y0+ys.min()}-{y0+ys.max()}")
        # corner sample -> proves flat rectangle vs shaped
        print("     corners TL/TR/BL/BR:", f[int(y0),int(x0)].tolist(), f[int(y0),int(x1)].tolist(),
              f[int(y1),int(x0)].tolist(), f[int(y1),int(x1)].tolist())
        print("     centre px:", f[(y0+y1)//2,(x0+x1)//2].tolist())

print()
print("=== MASK ===")
nb = m > 0
print("mask mode/size", Image.open(MASK).size, Image.open(MASK).mode)
print("nonzero(>0) px:", int(nb.sum()))
# connected component via flood from label
lab = np.zeros(m.shape, np.int32)
cur=0
from collections import deque
for y in range(m.shape[0]):
    for x in range(m.shape[1]):
        if m[y,x]>0 and lab[y,x]==0:
            cur+=1
            q=deque([(y,x)]); lab[y,x]=cur; n=0
            bxs=[];bys=[]
            while q:
                cy,cxx=q.popleft(); n+=1
                bxs.append(cxx); bys.append(cy)
                for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
                    ny,nx=cy+dy,cxx+dx
                    if 0<=ny<m.shape[0] and 0<=nx<m.shape[1] and m[ny,nx]>0 and lab[ny,nx]==0:
                        lab[ny,nx]=cur; q.append((ny,nx))
            if n>200:
                print(f"  COMP {cur}: px {n}  x {min(bxs)}-{max(bxs)} (w {max(bxs)-min(bxs)+1})  "
                      f"y {min(bys)}-{max(bys)} (h {max(bys)-min(bys)+1})  "
                      f"centroid ({sum(bxs)/n:.1f},{sum(bys)/n:.1f})  bboxcentre ({(min(bxs)+max(bxs))/2:.1f},{(min(bys)+max(bys))/2:.1f})")
print("components found:", cur)

# does the mask have ANY nonzero pixel outside the two eye bboxes?
mask_regions = {"R":(1292,1663,2168,2339), "L":(2296,2659,2168,2339)}
out=0
ys,xs=np.nonzero(nb)
for (x,y) in zip(xs,ys):
    inside=False
    for k,(x0,x1,y0,y1) in mask_regions.items():
        if x0<=x<=x1 and y0<=y<=y1: inside=True;break
    if not inside: out+=1
print("mask nonzero px OUTSIDE both eye bboxes:", out)

# scale deltas: mask vs face rect
print()
print("=== scale delta mask vs face-white-rect ===")
for nm,(rx0,rx1) in (("R",(1281,1675)),("L",(2277,2675))):
    print(f"  {nm}: face rect w {rx1-rx0+1}  mask w {[372,364][0 if nm=='R' else 1]}  "
          f"delta {100.0*([372,364][0 if nm=='R' else 1]/(rx1-rx0+1)-1):+.1f}%")
