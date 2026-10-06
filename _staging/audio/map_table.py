import os, wave, glob
def hdr(p):
    try:
        with wave.open(p,"rb") as w:
            return (w.getnchannels(), w.getsampwidth()*8, w.getframerate(), round(w.getnframes()/w.getframerate(),3))
    except Exception as e: return ("ERR",str(e),0,0)
SFX=sorted(os.path.splitext(n)[0] for n in os.listdir(r"Content\Audio\SFX") if n.endswith(".uasset"))
MUS=sorted(os.path.splitext(n)[0] for n in os.listdir(r"Content\Audio\Music") if n.endswith(".uasset"))
def find(tree,base):
    hits=sorted(glob.glob(os.path.join(tree,"**",base+".wav"),recursive=True))
    return hits[0] if hits else None
print("SFX=%d MUS=%d total=%d"%(len(SFX),len(MUS),len(SFX)+len(MUS)))
print("| # | asset | kind | 714 ch/bits/dur | dcfix ch/bits/dur | src ch/bits/dur |")
print("|---|---|---|---|---|---|")
t714=tdc=tsrc=0; flags=[]
for i,b in enumerate(SFX+MUS,1):
    kind="SFX" if b in SFX else "MUS"
    src=os.path.join(r"Audio\Generated",b+".wav")
    if not os.path.isfile(src): src=os.path.join(r"Audio\Music",b+".wav")
    s=hdr(src) if os.path.isfile(src) else ("-","-","-",0)
    a=hdr(find(r"Audio\Mastered_714",b)); d=hdr(find(r"Audio\Mastered_dcfix",b))
    if kind=="MUS": t714+=a[3]; tdc+=d[3]; tsrc+=s[3]
    flag=""
    if kind=="MUS":
        if a[0]!=s[0]: flag=" **714 ch=%s vs src ch=%s**"%(a[0],s[0])
        if abs(a[3]-s[3])>0.5: flag+=" **714 dur differs by %.2fs**"%(a[3]-s[3])
    if flag: flags.append((b,flag))
    print("| %d | %s | %s | %s/%s/%s | %s/%s/%s | %s/%s/%s |%s"%(i,b,kind,a[0],a[1],a[3],d[0],d[1],d[3],s[0],s[1],s[3],flag))
print()
print("MUSIC TOTAL duration  714=%.2fs  dcfix=%.2fs  src=%.2fs"%(t714,tdc,tsrc))
print("\nFLAGS (%d):"%len(flags))
for b,f in flags: print("  ",b,f)
