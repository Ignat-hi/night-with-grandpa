import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
d = json.load(open(r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm25.json",
                   encoding="utf-8"))
objs = [n for n in d if isinstance(n, list) and n and n[0] == "Objects"][0][3]
for c in objs:
    if isinstance(c, list) and c and c[0] == "Pose":
        print(json.dumps(c, indent=1)[:2600])
        break
