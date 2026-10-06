import json, math, itertools

BOXES = json.load(open(r"E:\GNight\_staging\w10_shell_bounds.json"))
print("AABBs in census:", len(BOXES))

# observed antagonist positions (author_cutscenes.py :555-560) + the (1283,247) outlier :606
OBS = [(752.4,1213.5,348.2),(768.3,1013.5,348.2),(878.4,1041.8,348.2),
       (1283.0,247.0,348.2),(457.0,1150.0,348.0),(177.0,891.0,348.0),
       (938.0,1021.0,348.0),(1065.0,924.0,348.0),(975.0,1144.0,348.0),
       (749.0,1075.0,348.0)]
SUBJ = (900.0,700.0,348.2)          # aim_locked

CANDS = {
 "A_incumbent_1300_120_415": (1300.0,120.0,415.0),
 "B_current_1550_60_415":    (1550.0, 60.0,415.0),
 "C_1550_60_470":            (1550.0, 60.0,470.0),
 "D_1550_120_470":           (1550.0,120.0,470.0),
 "E_1550_-290_470":          (1550.0,-290.0,470.0),
 "F_1300_110_470":           (1300.0,110.0,470.0),
}

def slab_hit(c, d, b):
    """segment c->c+d against AABB b, returns t in [0,1] or None"""
    t0,t1 = 0.0,1.0
    for ax in range(3):
        lo,hi = b["MinX"],b["MaxX"]
        lo = [b["MinX"],b["MinY"],b["MinZ"]][ax]
        hi = [b["MaxX"],b["MaxY"],b["MaxZ"]][ax]
        if abs(d[ax]) < 1e-9:
            if c[ax] < lo or c[ax] > hi: return None
        else:
            a = (lo-c[ax])/d[ax]; bq = (hi-c[ax])/d[ax]
            if a>bq: a,bq = bq,a
            t0 = max(t0,a); t1 = min(t1,bq)
            if t0 > t1: return None
    return t0

def inside(p,b,eps=0.0):
    return (b["MinX"]-eps<=p[0]<=b["MaxX"]+eps and b["MinY"]-eps<=p[1]<=b["MaxY"]+eps
            and b["MinZ"]-eps<=p[2]<=b["MaxZ"]+eps)

def ang(c,t):
    v=(t[0]-c[0],t[1]-c[1],t[2]-c[2]); h=math.hypot(v[0],v[1])
    return math.degrees(math.atan2(-v[2],h))

print("\n%-26s %-9s %-7s %-8s %-9s %s" % ("candidate","inside?","worstdeg","minclear","nblock","worst-blocker"))
for nm,c in CANDS.items():
    ins = [b for b in BOXES if inside(c,b)]
    # LOS from camera to every observed position + to the aim point
    targets = OBS + [SUBJ]
    blockers = {}
    for t in targets:
        d = (t[0]-c[0], t[1]-c[1], t[2]-c[2])
        for b in BOXES:
            if inside(c,b): continue          # camera already inside -> ignore own slab
            h = slab_hit(c,d,b)
            if h is not None and 0.0 < h < 0.999:
                # distance from camera to the entry point
                dist = h*math.sqrt(d[0]**2+d[1]**2+d[2]**2)
                key = b["Ref"].split(":")[-1]
                if key not in blockers or dist < blockers[key][0]:
                    blockers[key] = (dist, t)
    y = math.degrees(math.atan2(SUBJ[1]-c[1], SUBJ[0]-c[0]))
    worst = 0.0; worst_t=None
    for t in OBS:
        v=(t[0]-c[0],t[1]-c[1])
        off = abs((math.degrees(math.atan2(v[1],v[0])) - y + 180) % 360 - 180)
        if off > worst: worst, worst_t = off, t
    mc = min([v[0] for v in blockers.values()]) if blockers else float("inf")
    wb = min(blockers.items(), key=lambda kv: kv[1][0])[0] if blockers else "-"
    print("%-26s %-9s %-7.2f %-8s %-9d %s" % (
        nm, ("YES:"+",".join(b["Ref"].split(":")[-1] for b in ins)) if ins else "no",
        worst, ("%.0fcm"%mc) if mc!=float("inf") else "-", len(blockers), wb))
    if ins:
        for b in ins:
            print("        camera INSIDE %s  x[%g,%g] y[%g,%g] z[%g,%g]"
                  % (b["Ref"].split(":")[-1], b["MinX"],b["MaxX"],b["MinY"],b["MaxY"],b["MinZ"],b["MaxZ"]))

print("\n--- pitch to aim_locked, and distance ---")
for nm,c in CANDS.items():
    dist = math.dist(c,SUBJ)
    print("%-26s pitch=%+.2f deg  dist=%.2f m" % (nm, ang(c,SUBJ), dist/100.0))