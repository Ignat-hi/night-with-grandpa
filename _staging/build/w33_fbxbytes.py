import io, struct, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def scan_props(data, wanted):
    # Find every occurrence of each wanted property name; try to read up to
    # three LE doubles following the FBX property header. Returns raw hits.
    hits = {}
    for name in wanted:
        key = name.encode("ascii")
        hits[name] = []
        i = 0
        while True:
            k = data.find(key, i)
            if k < 0:
                break
            tail = data[k + len(key):k + len(key) + 64]
            hits[name].append(tail)
            i = k + 1
            if len(hits[name]) > 40:
                break
    return hits


for f in [r"E:\GNight\Art\GN_Grandpa_v43.fbx",
          r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm.fbx"]:
    d = open(f, "rb").read()
    print("=====", f.split("\\")[-1], len(d))
    # 1. every LE double == 100.0 in the file, with context
    n100 = 0
    for i in range(len(d) - 8):
        if d[i:i + 8] == struct.pack("<d", 100.0):
            # find nearest preceding ascii token
            back = d[max(0, i - 120):i]
            try:
                txt = back.decode("ascii", errors="replace")
                tok = "".join(c if (c.isalnum() or c in "_:.-") else " " for c in txt).split()
                ctx = tok[-6:] if tok else []
            except Exception:
                ctx = []
            print("  100.0 @%d ctx=%s" % (i, ctx))
            n100 += 1
            if n100 > 14:
                print("  ... (truncated)")
                break
    print("  total 100.0 doubles:", ">" + str(n100) if n100 > 14 else n100)
