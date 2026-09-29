"""Decode the Halo Upmix VST3 state blob out of the RPP and report its
mix-type / format keys, so the 5.1-only licence ceiling is evidenced rather
than assumed."""
import base64
import re

RPP = r"E:\GNight\Audio\REAPER\gn_mix_final_2026-09-28.rpp"

lines = open(RPP, encoding="utf-8", errors="replace").read().split("\n")
si = next(i for i, l in enumerate(lines) if "NUGEN Halo" in l)

segs, cur = [], []
for l in lines[si + 1:]:
    s = l.strip()
    if s == ">":
        break
    if re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", s):
        cur.append(s)
    else:
        if cur:
            segs.append("".join(cur))
            cur = []
if cur:
    segs.append("".join(cur))

print("base64 segments:", len(segs), [len(x) for x in segs])
for k, sg in enumerate(segs):
    raw = base64.b64decode(sg + "=" * (-len(sg) % 4))
    i = raw.find(b"PRESET")
    print("seg%d: bytes=%d first16=%s PRESET_at=%d" % (
        k, len(raw), raw[:16].hex(" "), i))
    if i >= 0:
        t = raw[max(0, i - 1):i + 600].decode("utf-8", errors="replace")
        print("   ", t.replace("\n", " ").replace("\r", " ")[:600])
        for m in re.finditer(r'([A-Za-z_][A-Za-z0-9_]*)="([^"]{0,60})"', t):
            n = m.group(1)
            if re.search(r"mix|format|chan|layout|order|surround|height", n, re.I):
                print("      KEY", n, "=", m.group(2))
