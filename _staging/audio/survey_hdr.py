import os, wave, glob, collections
def hdr(p):
    try:
        with wave.open(p,"rb") as w:
            return (w.getnchannels(), w.getsampwidth()*8, w.getframerate(), w.getnframes()/w.getframerate())
    except Exception as e:
        return ("ERR",str(e),0,0)
for root,label in ((r"Audio\Mastered_714","714"),(r"Audio\Mastered_dcfix","dcfix"),(r"Audio\Generated","Generated"),(r"Audio\Music","Music")):
    if not os.path.isdir(root): print(label,"ABSENT"); continue
    fs=sorted(glob.glob(os.path.join(root,"**","*.wav"),recursive=True))
    c=collections.Counter()
    tot=0
    for p in fs:
        ch,bits,sr,d=hdr(p); c[(ch,bits,sr)]+=1; tot+=d
    print("=== %s  files=%d  total_audio=%.1fs" % (label,len(fs),tot))
    for k,v in sorted(c.items(), key=lambda x:-x[1]):
        print("    ch=%s bits=%s sr=%s  -> %d files" % (k[0],k[1],k[2],v))
