import struct, sys

path = sys.argv[1]
data = open(path, 'rb').read()
lo, hi = float(sys.argv[2]), float(sys.argv[3])
n = len(data)

f64 = [(i, struct.unpack('<d', data[i:i+8])[0]) for i in range(n - 8)]
f64_hits = [(i, v) for i, v in f64 if lo <= v <= hi]
print('double @any offset in [%.4f, %.4f]: %d' % (lo, hi, len(f64_hits)))
for i, v in f64_hits[:40]:
    print('  f64 @%#08x = %r' % (i, v))

f32_hits = []
for i in range(n - 4):
    v = struct.unpack('<f', data[i:i+4])[0]
    if lo <= v <= hi:
        f32_hits.append((i, v))
print('float32 @any offset in [%.4f, %.4f]: %d' % (lo, hi, len(f32_hits)))
for i, v in f32_hits[:40]:
    print('  f32 @%#08x = %r' % (i, v))
