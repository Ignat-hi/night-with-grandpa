"""W35 connprobe: print the REAL raw shapes of Connections / AnimationCurveNode /
AnimationCurve / Model entries, so the parser stops being guessed."""
import io
import json
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\blender\out"
F = os.path.join(OUT, "GN_Grandpa_v43_cmanim.json")


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def find(tree, name):
    for n in tree:
        if isinstance(n, list) and n and n[0] == name:
            return n
    return None


t = json.load(open(F, encoding="utf-8"))
print("top-level sections:", [n[0] for n in t if isinstance(n, list) and n])

conns = find(t, "Connections")
kc = kids(conns)
print("\nConnections: %d children" % len(kc))
for c in kc[:6]:
    print("   raw:", repr(c)[:200])

objs = find(t, "Objects")
ko = kids(objs)
print("\nObjects: %d children" % len(ko))
kinds = {}
for o in ko:
    k = o[0] if isinstance(o[0], str) else "?"
    kinds[k] = kinds.get(k, 0) + 1
print("   kinds:", kinds)
for o in ko[:3]:
    print("   raw[0]:", repr(o)[:300])

for want in ("Model", "AnimationCurveNode", "AnimationCurve"):
    done = 0
    for o in ko:
        if o[0] == want:
            print("\n%s raw:" % want, repr(o)[:600])
            done += 1
            if done >= 2:
                break

# how many OO / OP entries and their arities
from collections import Counter
ar = Counter()
kindc = Counter()
for c in kc:
    ar[len(c)] += 1
    if len(c) > 1 and isinstance(c[1], list) and c[1]:
        kindc[c[1][0]] += 1
print("\nentry lengths:", dict(ar))
print("payload kinds:", dict(kindc))
