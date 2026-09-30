import struct
def hdr(p):
    d=open(p,"rb").read(); i=12; off=sz=ba=1
    while i<len(d)-8:
        cid=d[i:i+4]; csz=struct.unpack("<I",d[i+4:i+8])[0]
        if cid==b"fmt ": ba=struct.unpack("<H",d[i+8+12:i+8+14])[0]
        if cid==b"data": off=i+8; sz=csz
        i+=8+csz+(csz&1)
    return (sz//ba)/48000.0
B=r"E:\GNight\Audio\Rendered\A8_resplit\A8_24bit"
import os
print("proj_len = 84.4875 s ; custom range was 0..2 s")
for f,desc in [("T_b0_tf0_tm0","bounds0 tailflag0 tm0"),
               ("T_b0_tf0_tm500","bounds0 tailflag0 tm500"),
               ("T_b0_tf1_tm500","bounds0 tailflag1 tm500"),
               ("T_b1_tf0_tm0","bounds1 ENTIRE tailflag0"),
               ("T_b1_tf0_tm500","bounds1 ENTIRE tailflag0 tm500"),
               ("T_b1_tf1_tm500","bounds1 ENTIRE tailflag1 tm500"),
               ("T_b1_tf2_tm500","bounds1 ENTIRE tailflag2 tm500")]:
    p=os.path.join(B,f+".wav")
    print("%-16s %-24s secs=%9.4f" % (f,desc,hdr(p)))
