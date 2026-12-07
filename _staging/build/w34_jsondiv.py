import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
SRC = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm28.json"
DST = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm29.json"
d = json.load(open(SRC, encoding="utf-8"))
objs = [n for n in d if isinstance(n, list) and n and n[0] == "Objects"][0][3]
ndiv = 0
for c in objs:
    if not (isinstance(c, list) and c and c[0] == "Model"
            and isinstance(c[1], list) and len(c[1]) > 2):
        continue
    label, typ = c[1][1], c[1][2]
    if typ != "LimbNode":
        continue
    for ch in c[3] if len(c) > 3 else []:
        if isinstance(ch, list) and ch and ch[0] == "Properties70":
            for p in ch[3] if len(ch) > 3 else []:
                if (isinstance(p, list) and p and p[0] == "P"
                        and isinstance(p[1], list) and len(p[1]) >= 7
                        and p[1][0] == "Lcl Translation"
                        and all(isinstance(v, (int, float)) for v in p[1][4:7])):
                    before = tuple(p[1][4:7])
                    p[1][4:7] = [v / 100.0 for v in before]
                    ndiv += 1
                    if ndiv <= 4 or "pelvis" in label or "spine_02" in label:
                        print("  %-14s %s -> %s" % (
                            label,
                            tuple(round(v, 3) for v in before),
                            tuple(round(v, 5) for v in p[1][4:7])), flush=True)
print("divided LimbNode translations:", ndiv, flush=True)
json.dump(d, open(DST, "w", encoding="utf-8"))
print("wrote", DST, flush=True)
