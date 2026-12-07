import struct, subprocess
def riff(buf):
    pos=12; fmt=None; frames=None
    while pos+8<=len(buf):
        cid=buf[pos:pos+4]; csz=struct.unpack("<I",buf[pos+4:pos+8])[0]; body=buf[pos+8:pos+8+csz]
        if cid==b"fmt ":
            tag,ch,rate,_b,_a,bits=struct.unpack("<HHIIHH",body[:16]); fmt=(tag,ch,rate,bits)
        elif cid==b"data":
            frames=csz//((fmt[1]*fmt[3])//8)
        pos+=8+csz+(csz&1)
    return fmt[1],fmt[3],fmt[2],frames
names=["grandma_01_en.wav","grandpa_02_en.wav","grandpa_08_en.wav","ignat_10_en.wav","grandpa_05_en.wav"]
print("%-22s %8s %8s %8s %8s" % ("file","HEAD","render24","voice16","d render"))
for n in names:
    h=riff(subprocess.run(["git","show","HEAD:Audio/Voice/"+n],capture_output=True,check=True).stdout)[3]
    r=riff(open("_staging/w47_gated/voice/"+n,"rb").read())[3]
    v=riff(open("_staging/w47_gated/voice16/"+n,"rb").read())[3]
    print("%-22s %8d %8d %8d %+8d" % (n,h,r,v,r-h))
