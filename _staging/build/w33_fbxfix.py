import io, re, struct, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
p = sys.argv[1] if len(sys.argv) > 1 else r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm.fbx"
mode = sys.argv[2] if len(sys.argv) > 2 else "div"
d = bytearray(open(p, "rb").read())

# (a) Lcl Translation triples with max|v| > 1000 get divided by 100.
#     Nothing legitimately exceeds 1000 in a ~190-unit figure file; each hit
#     is printed with file offset for the receipt. Strict record parse:
#     b'Lcl Translation' then three consecutive doubles (D + 8 bytes each).
ndiv = 0
i = 0
while True:
    k = bytes(d).find(b"Lcl Translation", i)
    if k < 0:
        break
    tail = bytes(d[k + 15:k + 15 + 96])
    offs = []
    j = 0
    vals = []
    while len(vals) < 3 and j < len(tail) - 9:
        if tail[j:j + 1] == b"D":
            try:
                vals.append(struct.unpack("<d", tail[j + 1:j + 9])[0])
                offs.append(k + 15 + j + 1)
                j += 9
                continue
            except Exception:
                pass
        j += 1
    # NEVER re-scan inside the consumed record: the name occurs twice per
    # record ('...Lcl TranslationS\x0f...' + '...Lcl TranslationS\x00...'),
    # so k+1 re-hits the same triple and applies the op twice (measured:
    # one mul run produced 95M translations). Advance past the parse end.
    rec_end = k + 15 + j
    if len(vals) == 3 and max(abs(v) for v in vals) > 1000.0 and mode == "div":
        for off, v in zip(offs, vals):
            struct.pack_into("<d", d, off, v / 100.0)
        print("  div @%d %s -> %s" % (
            k, tuple(round(v, 2) for v in vals),
            tuple(round(v / 100.0, 3) for v in vals)))
        ndiv += 1
    if len(vals) == 3 and mode == "mul":
        for off, v in zip(offs, vals):
            struct.pack_into("<d", d, off, v * 100.0)
        print("  mul @%d %s -> %s" % (
            k, tuple(round(v, 4) for v in vals),
            tuple(round(v * 100.0, 3) for v in vals)))
        ndiv += 1
    i = max(k + 1, rec_end)
print("divided triples:", ndiv)

# (b) unit declarations by NAME anchor (never blind): first D-double after
#     each factor name, only if it reads 100.0.
nunit = 0
for name in (b"UnitScaleFactor", b"OriginalUnitScaleFactor"):
    k = bytes(d).find(name)
    if k < 0:
        print("  %s NOT-FOUND" % name.decode())
        continue
    seg = bytes(d[k:k + 80])
    m = re.search(rb"D(.{8})", seg)
    if m:
        off = k + m.start() + 1
        v = struct.unpack("<d", bytes(d[off:off + 8]))[0]
        print("  %s = %s" % (name.decode(), v))
        if abs(v - 100.0) < 1e-9:
            struct.pack_into("<d", d, off, 1.0)
            nunit += 1
print("unit doubles patched:", nunit)
open(p, "wb").write(bytes(d))
print("wrote", p)
