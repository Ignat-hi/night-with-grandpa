import struct, os
def hdr(p):
    with open(p,'rb') as f: d=f.read(200)
    i=d.find(b'fmt ')
    tag,ch,rate,br,ba,bits = struct.unpack('<HHIIHH', d[i+8:i+24])
    chunks=[]
    j=12
    while j < len(d)-8:
        cid=d[j:j+4]; sz=struct.unpack('<I', d[j+4:j+8])[0]
        chunks.append((cid.decode('latin1'), sz))
        j += 8+sz+(sz&1)
        if len(chunks)>8: break
    return dict(tag=hex(tag), ch=ch, rate=rate, bits=bits, bytes=int(os.path.getsize(p)), chunks=chunks)
for label,p in [
  ('VOICE now  ', r'Audio/Voice/grandpa_01_ru.wav'),
  ('VOICE orig ', r'_staging/w47_backup/voice/grandpa_01_ru.wav'),
  ('MUSIC now  ', r'Audio/Music/CS_INTRO_Arrival.wav'),
  ('MUSIC orig ', r'_staging/w47_backup/music/CS_INTRO_Arrival.wav'),
]:
    print(label, hdr(p) if os.path.exists(p) else 'MISSING')
