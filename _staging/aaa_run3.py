import struct, sys
sys.path.insert(0, r"E:\GNight\_staging")
from aaa_tool import raw_count, ok_chunk

def parse(f, name_off, name_count, verbose=True):
    b = open(f, "rb").read()
    n = len(b)
    for fmt in ("len,name,NUL", "len,name,NUL,hash4"):
        p = name_off; names = []
        for k in range(name_count):
            if p + 4 <= n:
                ln, = struct.unpack_from("<i", b, p)
            else:
                names = None; break
            if ln < 1 or ln > 400 or p + 4 + ln > n or b[p + 4 + ln - 1] != 0:
                names = None; break
            ch = b[p + 4:p + 4 + ln - 1]
            if not ok_chunk(ch): names = None; break
            names.append((k, p, ch.decode("latin-1")))
            p += 4 + ln
            if fmt.endswith("hash4"): p += 4
        if names is not None:
            print("  %-22s WORKS fmt=%s -> %d entries, table ends at %d" % (f.split("\\")[-1], fmt, len(names), p))
            if verbose: print("     ", [x[2] for x in names[:12]], "...", [x[2] for x in names[-4:]])
            return b, names, p
        else:
            print("  %-22s FAILS fmt=%s" % (f.split("\\")[-1], fmt))
    return None, None, None

if __name__ == "__main__":
    import glob
    for f in [r"E:\GNight\Content\GN_Character\GN_Face.uasset",
              r"E:\GNight\Content\GN_Character\GN_Cloth.uasset",
              r"E:\GNight\Content\GN_Character\GN_Metal.uasset"]:
        b = open(f, "rb").read()
        # NameCount / NameOffset located by the summary layout: PackageName FString then NameCount, NameOffset
        print("###", f.split("\\")[-1], "len", len(b))
        parse(f, 544, 143, verbose=True) if f.endswith("GN_Face.uasset") else None
        b2, nm, end = parse(f, 544, 143, verbose=False)
        if nm is None:
            # try other offsets
            for cand in range(0, 0x400, 4):
                r = parse(f, cand, 5, verbose=False)
                if r[1]:
                    break
