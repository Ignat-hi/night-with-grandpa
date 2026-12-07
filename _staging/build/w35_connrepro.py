"""W35 connrepro: replicate the EXACT composer OO parse against cm36, print the count."""
import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
F = os.path.join(r"E:\GNight\_staging\blender\out", "GN_Grandpa_v43_cm36.json")


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def find(tree, name):
    for n in tree:
        if isinstance(n, list) and n and n[0] == name:
            return n
    return None


t = json.load(open(F, encoding="utf-8"))
conns = find(t, "Connections")
kc = kids(conns)
print("kids(conns) =", len(kc))
parent = {}
skipped = 0
for c in kc:
    if not (isinstance(c, list) and len(c) > 1 and c[0] == "C" and isinstance(c[1], list)):
        skipped += 1
        continue
    p = c[1]
    if len(p) >= 3 and p[0] == "OO":
        kid, par = p[1], p[2]
        if isinstance(kid, int) and isinstance(par, int):
            parent[kid] = par
print("skipped:", skipped, " parent entries:", len(parent))
first = list(parent.items())[:5]
print("first:", first)
objs = find(t, "Objects")
models = [m for m in kids(objs) if isinstance(m, list) and m and m[0] == "Model"]
byid = {}
for m in models:
    uid = m[1][0]
    if isinstance(uid, int):
        byid[uid] = m
print("models:", len(models), " byid:", len(byid))
print("parents resolving to a Model:", sum(1 for k, v in parent.items() if v in byid))
print("models whose parent is a Model:",
      sum(1 for uid in byid if parent.get(uid) in byid))
