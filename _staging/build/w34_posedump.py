import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
fbx = (sys.argv[1] if len(sys.argv) > 1 else
       r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm25.fbx")
d = json.load(open(fbx.replace(".fbx", ".json"), encoding="utf-8"))
objs = [n for n in d if isinstance(n, list) and n and n[0] == "Objects"][0][3]
# id -> model name
id2name = {}
for c in objs:
    if (isinstance(c, list) and c and c[0] == "Model" and isinstance(c[1], list)
            and len(c[1]) > 1):
        id2name[c[1][0]] = c[1][1]
for c in objs:
    if isinstance(c, list) and c and c[0] == "Pose":
        for ch in c[3] if len(c) > 3 else []:
            if isinstance(ch, list) and ch and ch[0] == "PoseNode":
                node = mx = None
                for e in ch[3] if len(ch) > 3 else []:
                    if isinstance(e, list) and e:
                        if e[0] == "Node" and isinstance(e[1], list) and e[1]:
                            node = e[1][0]
                        if e[0] == "Matrix" and isinstance(e[1], list) and e[1]:
                            mx = e[1][0] if isinstance(e[1][0], list) else e[1]
                if isinstance(mx, list) and len(mx) == 16:
                    print("  %-26s T=(%.2f,%.2f,%.2f) D=(%.2f,%.2f,%.2f)" % (
                        str(id2name.get(node, node))[:26],
                        mx[12], mx[13], mx[14], mx[0], mx[5], mx[10]))
                else:
                    print("  %-26s NO-MATRIX" % str(id2name.get(node, node))[:26])
