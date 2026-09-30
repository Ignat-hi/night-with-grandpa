import struct, numpy as np
p=r"E:\GNight\Audio\Rendered\A6_24bit\GN_MUSIC_MASTER_ARCHIVE_12CH_48k_24b.wav"
f=open(p,"rb"); d=f.read(200000)
i,off,sz,ba,bits,ch=12,None,None,1,0,0
while i<len(d)-8:
    cid=d[i:i+4]; csz=struct.unpack("<I",d[i+4:i+8])[0]
    if cid==b"fmt ":
        tag,c,s,br,bla,bp=struct.unpack("<HHIIHH",d[i+8:i+24]); ch,s,ba,bits=c,s,bla,bp
        if bp==0: bits=struct.unpack("<H",d[i+34:i+36])[0]
    if cid==b"data": off,sz=i+8,csz; break
    i+=8+csz+(csz&1)
print("ch",ch,"bits",bits,"sr",s)
import os
print("file size",os.path.getsize(p))
# read a slice from middle
f.seek(0,2); total=f.tell()
f.seek(total//2)
raw=f.read(3*ch*100000)
b=np.frombuffer(raw,np.uint8).reshape(-1,3*ch).astype(np.int32)
v=b[:,0::3]|(b[:,1::3]<<8)|(b[:,2::3]<<16)
v=np.where(v&0x800000,v-0x1000000,v).reshape(-1,ch)/8388608.0
print("mid-file peak dBFS:", round(20*np.log10(np.abs(v).max()),2))
print("mid-file rms  dBFS:", round(20*np.log10(np.sqrt((v**2).mean())),2))
print("per-leg peak:", [round(float(20*np.log10(max(np.abs(v[:,k]).max(),1e-12))),1) for k in range(ch)])
