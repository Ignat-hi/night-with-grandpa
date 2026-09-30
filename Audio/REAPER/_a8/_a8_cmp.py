import struct
def hdr(p):
    d=open(p,"rb").read(); i=12; off=sz=ba=1; bits=0; ch=0
    while i<len(d)-8:
        cid=d[i:i+4]; csz=struct.unpack("<I",d[i+4:i+8])[0]
        if cid==b"fmt ":
            tag,c,sr,br,bla,bp=struct.unpack("<HHIIHH",d[i+8:i+24]); ch=c; bits=bp
            if bp==0: bits=struct.unpack("<H",d[i+8+26:i+8+28])[0]
            ba=bla
        if cid==b"data": off=i+8; sz=csz
        i+=8+csz+(csz&1)
    fr=sz//ba
    return dict(bits=bits,ch=ch,secs=round(fr/48000,4),frames=fr,bytes=len(d),data_off=off)
a8=hdr(r"E:\GNight\Audio\Rendered\A8_resplit\A8_24bit\A8_SFX_B2_MONO_48k_24b.wav")
a6=hdr(r"E:\GNight\Audio\Rendered\A6_24bit\GN_SFX_B2_MONO_48k_24b.wav")
print("A8:",a8); print("A6:",a6)
print("A8 secs == proj 84.4875 ?", abs(a8["secs"]-84.4875)<1e-6)
print("A6 secs == proj+0.5  ?", abs(a6["secs"]-84.9875)<1e-6)
print("delta secs A6-A8 =", round(a6["secs"]-a8["secs"],4))
