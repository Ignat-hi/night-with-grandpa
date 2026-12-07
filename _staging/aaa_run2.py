import struct, sys
sys.path.insert(0, r"E:\GNight\_staging")
from aaa_tool import *

f = r"E:\GNight\Content\GN_Character\GN_Face.uasset"
b = open(f, "rb").read()
print("dwords 0..120:")
for i in range(0, 480, 4):
    v, = struct.unpack_from("<i", b, i)
    if i % 32 == 0: print("  %04x: " % i, end="")
    print("%-12d" % v, end="")
    if i % 32 == 28: print()
print()
print("first 0x100 as int32 (nonzero):")
for i in range(0, 0x100, 4):
    v, = struct.unpack_from("<i", b, i)
    if v != 0: print("  %04x = %d (0x%x)" % (i, v, v))
print()
print("--- hex 0x300..0x360 (should contain GN_Face at 255...) ---")
print(" ".join("%02x" % x for x in b[240:320]))
print(repr(b[240:320]))
print("--- ascii 780..1000 ---")
print(repr(b[760:1000]))
