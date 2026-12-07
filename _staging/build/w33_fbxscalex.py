import io, re, struct, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
p = sys.argv[1] if len(sys.argv) > 1 else r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm.fbx"
d = bytearray(open(p, "rb").read())
fixed = []
i = 0
while True:
    k = bytes(d).find(b"Lcl Scaling", i)
    if k < 0:
        break
    tail = bytes(d[k + 11:k + 11 + 80])
    vals = []
    offs = []
    j = 0
    while len(vals) < 3 and j < len(tail) - 9:
        if tail[j:j + 1] == b"D":
            try:
                vals.append(struct.unpack("<d", tail[j + 1:j + 9])[0])
                offs.append(k + 11 + j + 1)
                j += 9
                continue
            except Exception:
                pass
        j += 1
    if len(vals) == 3 and all(abs(v - 100.0) < 1e-9 for v in vals):
        back = bytes(d[max(0, k - 600):k])
        # nearest preceding Model node name: b'Model: <len>,<name>' region --
        # take the last CamelCase token run as approximation, print context
        toks = re.findall(rb"[A-Za-z][A-Za-z0-9_.:]*", back)
        print("  @%d near=%s" % (k, toks[-4:]))
        for off in offs:
            struct.pack_into("<d", d, off, 1.0)
        fixed.append(k)
    i = k + 1
open(p, "wb").write(bytes(d))
print("scaling triples 100->1.0:", len(fixed), fixed)
