import io, struct, sys, zlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def find_vertices(path):
    d = open(path, "rb").read()
    # binary FBX geometry: node record ... 'Vertices' name then array:
    # uint32 count, uint32 encoding, uint32 complen, data
    outs = []
    i = 0
    while True:
        k = d.find(b"Vertices", i)
        if k < 0 or len(outs) >= 4:
            break
        # node name record: [u32 namelen][name]; array follows as properties.
        # Property array header: u32 count, u32 encoding, u32 byte_len.
        # Scan forward for a plausible triple within 64 bytes.
        for off in range(k, min(k + 64, len(d) - 12)):
            try:
                count, enc, blen = struct.unpack("<III", d[off:off + 12])
            except Exception:
                continue
            if enc in (0, 1) and 0 < count < 5000000 and 0 < blen < 60000000:
                if enc == 0 and blen == count * 8:
                    raw = d[off + 12:off + 12 + blen]
                elif enc == 1:
                    try:
                        raw = zlib.decompress(d[off + 12:off + 12 + blen])
                    except Exception:
                        continue
                    if len(raw) != count * 8:
                        continue
                else:
                    continue
                n = len(raw) // 8
                if n == 0:
                    continue
                vals = struct.unpack("<%dd" % n, raw[:n * 8])
                outs.append((count, max(abs(v) for v in vals)))
                break
        i = k + 1
    return outs


for f in [r"E:\GNight\Art\GN_Grandpa.fbx", r"E:\GNight\Art\GN_Grandpa_v43.fbx"]:
    print("=====", f.split("\\")[-1])
    try:
        for count, mx in find_vertices(f):
            print("  verts=%d max|coord|=%.3f" % (count // 3, mx))
    except Exception as exc:
        print("  FAIL", type(exc).__name__, exc)
