import os,struct,sys

def load(p): return open(p,"rb").read()

def names(b):
    assert b[0:4]==b"\xc1\x83\x2a\x9e", b[0:4]
    off=4
    lfv,lue3,fv4,fv5,lic = struct.unpack_from("<5i", b, off); off += 20
    cvc, = struct.unpack_from("<i", b, off); off += 4
    off += cvc*20
    ths, = struct.unpack_from("<i", b, off); off += 4
    # FolderName FString
    cnt, = struct.unpack_from("<i", b, off); off += 4
    if cnt < 0:
        off += (-cnt)*2
    elif cnt > 0:
        off += (cnt-1)
    off += 4  # PackageFlags uint32
    namec, nameoff = struct.unpack_from("<ii", b, off); off += 8
    print(f"  hdr: fv5={fv5} ths={ths} NameCount={namec} NameOffset={nameoff} end_of_hdr_tag={off}")
    out=[]; p=nameoff
    for i in range(namec):
        h, = struct.unpack_from("<I", b, p)
        wide = (h & 0x8000)!=0
        ln = h & 0x7fff
        p += 2
        if h & 0x4000:  # 4-byte length variant?
            pass
        if wide:
            s = b[p:p+ln*2].decode("utf-16-le","replace"); p += ln*2
        else:
            s = b[p:p+ln].decode("latin-1","replace"); p += ln
        out.append((i,h,s))
    return out

for f in sys.argv[1:]:
    b=load(f)
    print(f"{f} len={len(b)}")
    try:
        nm=names(b)
        print(f"  parsed {len(nm)} names; total name-table bytes={sum(len(s.encode('utf-8'))+2 for _,_,s in nm)}")
        hits=[(i,h,s) for i,h,s in nm]
        for probe in ["MSM_DefaultLit","MSM_Subsurface","BLEND_Opaque","BLEND_Masked","Normal","BlendMode","MaterialDomain","ShadingModel","Material","OpacityMask"]:
            m=[(i,h,s) for i,h,s in hits if s==probe]
            print(f"    name-table == {probe!r}: {[ (i,h) for i,h,s in m] if m else 'NONE'}")
    except Exception as e:
        print("  PARSE FAIL:",repr(e))
