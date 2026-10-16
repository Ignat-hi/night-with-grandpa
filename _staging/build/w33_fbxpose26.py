import io, re, struct, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
for f in [r"E:\GNight\Art\GN_Grandpa_v43.fbx",
          r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm26.fbx"]:
    d = open(f, "rb").read()
    print("=====", f.split("\\")[-1])
    i = 0
    n = 0
    while True:
        k = d.find(b"Lcl Translation", i)
        if k < 0 or n > 60:
            break
        tail = d[k + 15:k + 15 + 80]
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
        back = d[max(0, k - 200):k]
        toks = re.findall(rb"[A-Za-z][A-Za-z0-9_.]+", back)
        name = toks[-1].decode() if toks else "?"
        if len(vals) == 3:
            print("  @%-8d %-16s %s" % (k, name, tuple(round(v, 4) for v in vals)))
            n += 1
        i = k + 1
    print("  records:", n)
