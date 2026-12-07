import struct, sys

path = sys.argv[1]
data = open(path, 'rb').read()
for name in (b'UnitScaleFactor', b'OriginalUnitScaleFactor'):
    k = 0
    while True:
        k = data.find(name, k)
        if k < 0:
            break
        seg = data[k:k + 80]
        o = seg.find(b'D\x00\x00\x00\x00\x00\x00\xf0?')
        o100 = seg.find(b'D\x00\x00\x00\x00\x00\x00Y@')
        if o >= 0:
            print('%s @%#08x -> scale 1.0' % (name.decode(), k + o))
        elif o100 >= 0:
            print('%s @%#08x -> scale 100.0' % (name.decode(), k + o100))
        k += 1
