import struct, sys
sys.path.insert(0, r"E:\GNight\_staging")
from aaa_tool import raw_count, ok_chunk

f = r"E:\GNight\Content\GN_Character\GN_Face.uasset"
b = open(f, "rb").read()
print("magic 0x9E2A83C1 occurrences:", raw_count(b, b"\xc1\x83\x2a\x9e"))

b2, nm, end = None, None, None
p = 544; names = []
while True:
    ln, = struct.unpack_from("<i", b, p)
    if ln < 1 or ln > 400 or p + 4 + ln > len(b) or b[p + 4 + ln - 1] != 0: break
    ch = b[p + 4:p + 4 + ln - 1]
    if not ok_chunk(ch): break
    names.append((len(names), p, ch.decode("latin-1")))
    p += 4 + ln + 4
print("real name table: %d entries [%d,%d)" % (len(names), 544, p))
for k, o, s in names: print("   %3d @%5d  %s" % (k, o, s))

print()
print("--- region 13400..13900, entry-style dump ---")
q = 13496
while q < len(b):
    ln, = struct.unpack_from("<i", b, q)
    if 1 <= ln <= 400 and q + 4 + ln <= len(b) and b[q + 4 + ln - 1] == 0 and ok_chunk(b[q + 4:q + 4 + ln - 1]):
        print("   @%5d len=%3d %r" % (q, ln, b[q + 4:q + 4 + ln - 1]))
        q += 4 + ln
    else:
        print("   @%5d STOP  (bytes %s)" % (q, " ".join("%02x" % x for x in b[q:q + 16])))
        break
