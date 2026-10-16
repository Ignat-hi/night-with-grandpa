import io, re, struct, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
d = open(r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm28.fbx", "rb").read()
print("size:", len(d))
i = 0
n = 0
while True:
    k = d.find(b"Lcl Scaling", i)
    if k < 0 or n > 40:
        break
    tail = d[k + 11:k + 11 + 80]
    vals = []
    j = 0
    while len(vals) < 3 and j < len(tail) - 9:
        if tail[j:j + 1] == b"D":
            try:
                vals.append(struct.unpack("<d", tail[j + 1:j + 9])[0])
                j += 9
                continue
            except Exception:
                pass
        j += 1
    back = d[max(0, k - 300):k]
    toks = re.findall(rb"[A-Za-z][A-Za-z0-9_.]+", back)
    print("  @%-8d %-16s %s" % (k, toks[-1].decode() if toks else "?",
                                tuple(round(v, 3) for v in vals) if len(vals) == 3 else "PARSE-FAIL"))
    n += 1
    i = k + 1
print("records:", n)
