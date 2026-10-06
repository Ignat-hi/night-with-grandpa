"""W9 JOB 2: is the bound-vs-unbound pixel difference ON THE CHARACTER, or is it
session noise spread over the whole frame?

Two bounds were captured in SEPARATE editor sessions (separate spawns, separate auto-exposure
convergence, separate foliage/shader state), so a raw "the bytes differ" result proves nothing
on its own -- anything at all would differ. The question that can be answered is WHERE the
difference is. If it is concentrated in the subject's screen region, the binding changed the
subject. If it is spread evenly over grass and sky, it is session noise.

Full PNG decode with all five filter types; no third-party dependency.
"""
import struct
import sys
import zlib


def decode(path):
    d = open(path, 'rb').read()
    assert d[:8] == b'\x89PNG\r\n\x1a\n', path
    i, w, h, ct, bd = 8, None, None, None, None
    idat = b''
    while i < len(d):
        ln = struct.unpack('>I', d[i:i + 4])[0]
        typ = d[i + 4:i + 8]
        data = d[i + 8:i + 8 + ln]
        if typ == b'IHDR':
            w, h, bd, ct = struct.unpack('>IIBB', data[:10])
        elif typ == b'IDAT':
            idat += data
        i += 12 + ln
    nch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ct]
    assert bd == 8, 'only 8-bit'
    raw = zlib.decompress(idat)
    stride = w * nch
    out = bytearray(h * stride)
    prev = bytearray(stride)
    pos = 0
    for y in range(h):
        f = raw[pos]; pos += 1
        line = bytearray(raw[pos:pos + stride]); pos += stride
        if f == 1:
            for x in range(nch, stride):
                line[x] = (line[x] + line[x - nch]) & 255
        elif f == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride):
                a = line[x - nch] if x >= nch else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 255
        elif f == 4:
            for x in range(stride):
                a = line[x - nch] if x >= nch else 0
                b = prev[x]
                c = prev[x - nch] if x >= nch else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        out[y * stride:(y + 1) * stride] = line
        prev = line
    return w, h, nch, bytes(out)


def main():
    poses = ['T1_front', 'T2_3q', 'T3_side', 'T4_back', 'T6_torso']
    base = r'Research\evidence\cloth_w9'
    print(f'{"pose":10} {"diffpx":>9} {"tot%":>7} | {"SUBJECT BOX (centre 40% x 78%)":>34} | {"outside":>9}')
    for pose in poses:
        w, h, n, a = decode(rf'{base}\ab_{pose}_UNBOUND.png')
        _, _, _, b = decode(rf'{base}\ab_{pose}_BOUND.png')
        # The subject is the tall figure framed near the centre-right. The box is generous
        # on purpose: a cloak drapes OUTWARD, so a tight box would clip the very pixels that
        # are the evidence.
        x0, x1 = int(w * 0.30), int(w * 0.70)
        y0, y1 = int(h * 0.11), int(h * 0.89)
        diff = 0
        inb = 0
        inb_n = 0
        out_n = 0
        strong_in = 0
        for y in range(h):
            row = y * w * n
            inbox = y0 <= y < y1
            for x in range(w):
                o = row + x * n
                delta = max(abs(a[o] - b[o]), abs(a[o + 1] - b[o + 1]), abs(a[o + 2] - b[o + 2]))
                if delta > 8:
                    diff += 1
                    if inbox and x0 <= x < x1:
                        inb += 1
                        if delta > 40:
                            strong_in += 1
                    else:
                        out_n += 1
            if inbox:
                inb_n += (x1 - x0)
        tot = w * h
        print(f'{pose:10} {diff:9d} {100.0*diff/tot:6.2f}% | in-box {100.0*inb/max(1,inb_n):6.2f}% '
              f'strong(>40) {100.0*strong_in/max(1,inb_n):6.2f}% | outside {100.0*out_n/max(1,tot-inb_n):6.2f}%')


main()