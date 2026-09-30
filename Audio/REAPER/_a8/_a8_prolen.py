import re, sys, os, glob

def proj_len(p):
    t = open(p, encoding="utf-8", errors="surrogateescape").read()
    pos = None
    ends = []
    for m in re.finditer(r'(?m)^\s*POSITION ([0-9.]+)', t):
        pos = float(m.group(1))
    # collect (POSITION, LENGTH) pairs in order
    best = 0.0
    toks = list(re.finditer(r'(?m)^\s*(POSITION|LENGTH|SOFFS) ([0-9.]+)', t))
    cur = None
    for m in toks:
        k, v = m.group(1), float(m.group(2))
        if k == "POSITION":
            cur = v
        elif k == "LENGTH" and cur is not None:
            best = max(best, cur + v)
            cur = None
    return best

for p in sorted(glob.glob(r"E:\GNight\Audio\REAPER\_a8\A8_*_24b_12ch.rpp")):
    g = os.path.basename(p)
    L = proj_len(p)
    print("%-46s proj_len=%.4f s  frames48k=%d" % (g, L, round(L * 48000)))
