import json, os, wave, glob
cen={}
for r in json.load(open(r"_staging\audio\w6_census_before.json",encoding="utf-8")):
    base=r["asset"].split("/")[-1].split(".")[0]
    cen[base]=(float(r["duration"]), int(r["num_channels"]))
TREE=r"Audio\Mastered_dcfix"
def hdr(p):
    with wave.open(p,"rb") as w: return (round(w.getnframes()/w.getframerate(),3), w.getnchannels())
wavs={}
for p in glob.glob(os.path.join(TREE,"**","*.wav"),recursive=True):
    b=os.path.splitext(os.path.basename(p))[0]
    wavs.setdefault(b,[]).append((p,)+hdr(p))
assets=sorted(cen.keys())
print("| # | uasset | uasset dur/ch | dcfix wav dur/ch | name-match | closest OTHER wav (dur off, ch off) | verdict |")
print("|---|---|---|---|---|---|---|")
bad=[];amb=[]
for i,b in enumerate(assets,1):
    ud,uc=cen[b]
    cands=wavs.get(b,[])
    if not cands: print("| %d | %s | %.3f/%d | NO WAV | - | - | **MISSING** |"%(i,b,ud,uc)); bad.append(b); continue
    best=min(cands,key=lambda c:abs(c[1]-ud)+10*(c[2]!=uc))
    wd,wc=best[1],best[2]
    ok = (abs(wd-ud)<=0.02 and wc==uc)
    # nearest competitor with a DIFFERENT name
    comp=[]
    for nb,lst in wavs.items():
        if nb==b: continue
        for p,d,c in lst:
            comp.append((abs(d-ud)+(0 if c==uc else 1000),nb,d,c))
    comp.sort()
    cd,cn,cwd,cwc=comp[0]
    close = cd<0.05 and cwc==uc
    if close: amb.append((b,cn,cd))
    if not ok: bad.append(b)
    print("| %d | %s | %.3f/%d | %.3f/%d | %s | %s (%.3f,%d) | %s |"%(i,b,ud,uc,wd,wc,
        "YES" if ok else "**NO**", cn, cwd, cwc, "OK" if ok and not close else ("**CHECK**" if close else "OK")))
print()
print("assets=%d  name+content match=%d  MISMATCH=%d  ambiguous=%d"%(len(assets),len(assets)-len(bad),len(bad),len(amb)))
if bad: print("MISMATCHED:",bad)
if amb: print("AMBIGUOUS (another file fits as well):",amb)
