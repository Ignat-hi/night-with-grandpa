import struct, numpy as np, os
def probe(p, label):
    if not os.path.exists(p):
        print(label,"MISSING"); return
    f=open(p,"rb"); d=f.read(4000000)
    i,off,sz,ba,bits,ch=12,None,None,1,0,0
    while i<len(d)-8:
        cid=d[i:i+4]; csz=struct.unpack("<I",d[i+4:i+8])[0]
        if cid==b"fmt ":
            tag,c,s,br,bla,bp=struct.unpack("<HHIIHH",d[i+8:i+24]); ch,s,ba,bits=c,s,bla,bp
            if bp==0: bits=struct.unpack("<H",d[i+34:i+36])[0]
        if cid==b"data": off,sz=i+8,csz; break
        i+=8+csz+(csz&1)
    f.seek(0,2); total=f.tell(); f.seek(total//2)
    need=ch*(bits//8)*60000
    raw=f.read(need)
    if bits==16: a=np.frombuffer(raw,"<i2").reshape(-1,ch)/32768.0
    else:
        b=np.frombuffer(raw,np.uint8).reshape(-1,3*ch).astype(np.int32)
        v=b[:,0::3]|(b[:,1::3]<<8)|(b[:,2::3]<<16)
        v=np.where(v&0x800000,v-0x1000000,v).reshape(-1,ch)/8388608.0; a=v
    pk=float(np.abs(a).max()); rms=float(np.sqrt((a**2).mean()))
    print("%-34s ch=%2d bits=%d size=%d peak=%7.2f dBFS rms=%7.2f dBFS  %s"%(
        label,ch,bits,total,20*np.log10(max(pk,1e-12)),20*np.log10(max(rms,1e-12)),
        "*** SILENT ***" if pk<1e-6 else "has signal"))
probe(r"E:\GNight\Audio\Rendered\A8_resplit\A8_16bit\A8_MUSIC_5_1_48k_16b.wav","A8 MUSIC 5.1 16b (other lane)")
probe(r"E:\GNight\Audio\Rendered\A8_resplit\A8_16bit\A8_SFX_B1_5_1_48k_16b.wav","A8 SFX_B1 5.1 16b (mine)")
