import io, re, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
d = open(r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm25.fbx", "rb").read()
n = 0
for m in re.finditer(rb"[A-Za-z_.]*_end", d):
    ctx = d[max(0, m.start() - 70):m.end() + 30]
    print(m.group(0).decode(), "<-", ctx)
    print("---")
    n += 1
    if n > 7:
        break
print("total _end hits:", len(re.findall(rb"[A-Za-z_.]*_end", d)))
