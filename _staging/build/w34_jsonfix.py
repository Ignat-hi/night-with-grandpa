import io, sys, json, shutil
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
src = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm28.json"
d = json.load(open(src, encoding="utf-8"))
objs = [n for n in d if isinstance(n, list) and n and n[0] == "Objects"][0]


def walk(node, depth=0):
    # find Properties70 P records anywhere under Objects
    if isinstance(node, list) and node:
        if node[0] == "P" and isinstance(node[1], list) and len(node[1]) >= 7:
            yield node
        else:
            for ch in node[3] if len(node) > 3 else []:
                yield from walk(ch, depth + 1)


n_div = n_scale = 0
for p in walk(objs):
    name = p[1][0]
    if name == "Lcl Translation":
        vals = p[1][4:7]
        if all(isinstance(v, (int, float)) for v in vals):
            p[1][4:7] = [v / 100.0 for v in vals]
            n_div += 1
            if n_div <= 4:
                print("  div", vals, "->", p[1][4:7], flush=True)
    if name == "Lcl Scaling":
        vals = p[1][4:7]
        if (all(isinstance(v, (int, float)) for v in vals)
                and all(abs(v - 100.0) < 1e-6 for v in vals)):
            p[1][4:7] = [1.0, 1.0, 1.0]
            n_scale += 1
print("divided Transl:", n_div, "zeroed Scaling:", n_scale, flush=True)
out = src.replace("cm28.json", "cm29.json")
json.dump(d, open(out, "w", encoding="utf-8"))
print("wrote", out, flush=True)
