import struct, sys, os
p = r"E:\GNight\Audio\Rendered\A8_resplit\A8_24bit\A8_SFX_B2_MONO_48k_24b.wav"
d = open(p,"rb").read()
print("file bytes:", len(d))
print("RIFF id:", d[0:4], "WAVE:", d[8:12])
assert d[0:4]==b"RIFF" and d[8:12]==b"WAVE"
riff_sz = struct.unpack("<I", d[4:8])[0]
print("RIFF chunk size:", riff_sz, "-> total should be", riff_sz+8, "actual", len(d))
i = 12
fmt = None; data_off=None; data_sz=None; chunks=[]
while i < len(d)-8:
    cid = d[i:i+4]; csz = struct.unpack("<I", d[i+4:i+8])[0]
    chunks.append((cid.decode('latin1'), i+8, csz))
    if cid==b"fmt ":
        f = d[i+8:i+8+csz]
        tag, ch, sr, br, ba, bps = struct.unpack("<HHIIHH", f[:16])
        if bps==0:
            bps = struct.unpack("<H", f[26:28])[0]
        fmt = dict(tag=tag,ch=ch,sr=sr,byteRate=br,blockAlign=ba,bits=bps)
    if cid==b"data":
        data_off=i+8; data_sz=csz
    i += 8 + csz + (csz&1)
print("chunks:", chunks)
print("fmt:", fmt)
frames = data_sz//fmt["blockAlign"]
print("data bytes:", data_sz, "frames:", frames, "secs:", round(frames/fmt["sr"],4))
print("PREDICT bytes = frames*ch*bps/8 + header =", frames*fmt["ch"]*fmt["bits"]//8 + (data_off))
print("MATCH:", len(d) == frames*fmt["ch"]*fmt["bits"]//8 + data_off)
