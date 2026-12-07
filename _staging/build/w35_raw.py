import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
FBX = sys.argv[1] if len(sys.argv) > 1 else r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm28.fbx"
d = json.load(open(FBX.replace(".fbx", ".json"), encoding="utf-8"))
# map: name -> count
from collections import Counter
print("top-level nodes:", [n[0] for n in d if isinstance(n, list) and n and isinstance(n[0], str)])
objs = [n for n in d if isinstance(n, list) and n and n[0] == "Objects"][0]
print("Objects child count:", len(objs[3]) if len(objs) > 3 else 0)
c = Counter()
samples = {}
for ch in objs[3]:
    if isinstance(ch, list) and ch and isinstance(ch[0], str):
        c[ch[0]] += 1
        samples.setdefault(ch[0], ch)
print("child kinds:", dict(c))
for kind in ("Model", "Pose", "Deformer"):
    s = samples.get(kind)
    if s:
        print("\n--- sample", kind, "---")
        print("  len:", len(s))
        print("  s[1]:", json.dumps(s[1])[:300])
        print("  s[2]:", repr(s[2])[:80])
        print("  len(s[3]):", len(s[3]) if len(s) > 3 else None)
        if len(s) > 3:
            for k in s[3][:8]:
                print("     child:", k[0] if isinstance(k, list) and k else repr(k)[:60],
                      "| props:", json.dumps(k[1])[:120] if isinstance(k, list) and len(k) > 1 else "")
