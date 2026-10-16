import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d = open(r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm.fbx", "rb").read()
for name in (b"UnitScaleFactor", b"OriginalUnitScaleFactor"):
    k = d.find(name)
    while k >= 0:
        seg = d[k:k + 100]
        print(name.decode(), "@", k, seg)
        k = d.find(name, k + 1)
        if k > 20000:
            print("  ... (more later, stopping)")
            break
