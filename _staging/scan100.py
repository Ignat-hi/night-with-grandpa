import struct, sys

path = sys.argv[1]
data = open(path, 'rb').read()

lo, hi = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (99.0, 101.0)


def hits_f32(data, lo, hi):
    out = []
    for i in range(0, len(data) - 4, 4):
        v = struct.unpack('<f', data[i:i+4])[0]
        if lo <= v <= hi:
            out.append((i, v))
    return out


def hits_f64(data, lo, hi):
    out = []
    for i in range(0, len(data) - 8, 8):
        v = struct.unpack('<d', data[i:i+8])[0]
        if lo <= v <= hi:
            out.append((i, v))
    return out


f32 = hits_f32(data, lo, hi)
f64 = hits_f64(data, lo, hi)
print('float32 in [%.4f, %.4f]: %d' % (lo, hi, len(f32)))
for off, v in f32:
    print('  f32 @%#08x = %r' % (off, v))
print('double  in [%.4f, %.4f]: %d' % (lo, hi, len(f64)))
for off, v in f64:
    print('  f64 @%#08x = %r' % (off, v))
