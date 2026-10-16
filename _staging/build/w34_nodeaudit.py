import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
fbx = (sys.argv[1] if len(sys.argv) > 1
       else r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm28.fbx")
d = json.load(open(fbx.replace(".fbx", ".json"), encoding="utf-8"))
objs = [n for n in d if isinstance(n, list) and n and n[0] == "Objects"][0][3]
id2name = {}
for c in objs:
    if (isinstance(c, list) and c and c[0] == "Model" and isinstance(c[1], list)
            and len(c[1]) > 1):
        id2name[c[1][0]] = c[1][1]


def props70(node):
    out = {}
    for ch in node[3] if len(node) > 3 else []:
        if isinstance(ch, list) and ch and ch[0] == "Properties70":
            for p in ch[3] if len(ch) > 3 else []:
                if (isinstance(p, list) and p and p[0] == "P"
                        and isinstance(p[1], list) and len(p[1]) >= 7):
                    out[p[1][0]] = tuple(p[1][4:7])
    return out


print("file:", fbx.split("\\")[-1], flush=True)
for c in objs:
    if (isinstance(c, list) and c and c[0] == "Model" and isinstance(c[1], list)
            and len(c[1]) > 2 and c[1][2] == "LimbNode"):
        nm = c[1][1]
        pr = props70(c)
        t = pr.get("Lcl Translation", "?")
        s = pr.get("Lcl Scaling", "?")
        print("  %-14s T=%s S=%s" % (nm, t, s), flush=True)
