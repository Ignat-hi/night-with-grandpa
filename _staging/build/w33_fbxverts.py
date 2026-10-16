import io, struct, sys, zlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
p = sys.argv[1] if len(sys.argv) > 1 else r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm27.fbx"
d = bytearray(open(p, "rb").read())
nblocks = 0
nverts = 0
i = 0
while True:
    k = bytes(d).find(b"Vertices", i)
    if k < 0:
        break
    done = False
    for off in range(k, min(k + 64, len(d) - 12)):
        try:
            count, enc, blen = struct.unpack("<III", bytes(d[off:off + 12]))
        except Exception:
            continue
        if enc in (0, 1) and 0 < count < 5000000 and 0 < blen < 60000000:
            if enc == 0 and blen == count * 8:
                raw = bytes(d[off + 12:off + 12 + blen])
                comp = False
            elif enc == 1:
                try:
                    comp = True
                    raw = zlib.decompress(bytes(d[off + 12:off + 12 + blen]))
                except Exception:
                    continue
                if len(raw) != count * 8:
                    continue
            else:
                continue
            m = len(raw) // 8
            if m == 0:
                continue
            vals = struct.unpack("<%dd" % m, raw[:m * 8])
            mx = max(abs(v) for v in vals)
            scaled = struct.pack("<%dd" % m, *[v * 100.0 for v in vals])
            if comp:
                cdata = zlib.compress(scaled)
                if len(cdata) != blen:
                    print("  SKIP @%d: recompressed len %d != %d (in-place unsafe)"
                          % (off, len(cdata), blen))
                    done = True
                    break
                d[off + 12:off + 12 + blen] = cdata
            else:
                d[off + 12:off + 12 + blen] = scaled
            print("  scaled @%d verts=%d max %.4f -> %.2f (enc=%d)" % (
                off, count // 3, mx, mx * 100.0, enc))
            nblocks += 1
            nverts += count // 3
            done = True
            break
    i = k + 1
open(p, "wb").write(bytes(d))
print("vertex blocks scaled:", nblocks, "verts:", nverts)
