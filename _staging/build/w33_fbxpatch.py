import io, re, struct, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
p = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm.fbx"
d = bytearray(open(p, "rb").read())
pat = re.compile(struct.pack("<d", 100.0))
locs = [m.start() for m in pat.finditer(bytes(d))]
print("100.0 doubles at:", locs)
for i in locs:
    struct.pack_into("<d", d, i, 1.0)
open(p, "wb").write(bytes(d))
print("patched:", len(locs))
