"""Dump the real shape of a Model node in the fbx2json JSON tree."""
import io
import json
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

SRC = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm33.json"
with open(SRC, encoding="utf-8") as fh:
    t = json.load(fh)


def find_objects(tree):
    for n in tree:
        if isinstance(n, list) and n and n[0] == "Objects":
            return n
    return None


o = find_objects(t)
print("top-level keys: %s" % [n[0] for n in t if isinstance(n, list) and n])
print("Objects: type(n[1])=%s  len(n)=%d" % (type(o[1]).__name__, len(o)))
for i in range(2, len(o)):
    print("   o[%d] type=%s len=%s" % (
        i, type(o[i]).__name__, (len(o[i]) if isinstance(o[i], (list, str)) else "-")))

kids = o[3]
print("n children = %d" % len(kids))

models = []
for c in kids:
    if isinstance(c, list) and c and c[0] == "Model":
        models.append(c)
print("Models: %d" % len(models))
m = models[0]
print("\n--- Model[0] ---")
for i in range(len(m)):
    v = m[i]
    if isinstance(v, list):
        print("  m[%d] list len=%d  repr=%.200r" % (i, len(v), v))
    else:
        print("  m[%d] %s = %r" % (i, type(v).__name__, v))

for c in m[3]:
            if isinstance(c, list) and c and c[0] == "Properties70":
                print("\n--- Properties70 of Model[0] ---")
                for p in c:
                    if isinstance(p, list) and p and p[0] == "P":
                        print("   P: %r" % (p,))

