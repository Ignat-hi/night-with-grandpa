import struct, sys

path = sys.argv[1]
data = open(path, 'rb').read()
version = struct.unpack('<I', data[23:27])[0]
W64 = version >= 7500
start = 27


def read_node(off):
    if W64:
        end = struct.unpack('<Q', data[off:off+8])[0]
        nprops = struct.unpack('<Q', data[off+8:off+16])[0]
        pl = struct.unpack('<Q', data[off+16:off+24])[0]
        hdr = 25
    else:
        end = struct.unpack('<I', data[off:off+4])[0]
        nprops = struct.unpack('<I', data[off+4:off+8])[0]
        pl = struct.unpack('<I', data[off+8:off+12])[0]
        hdr = 13
    nlen = data[off+hdr-1]
    name = data[off+hdr:off+hdr+nlen].decode('utf-8', 'replace')
    return name, end, nprops, pl, off + hdr + nlen


def read_prop(off):
    t = chr(data[off])
    if t == 'Y':
        return struct.unpack('<h', data[off+1:off+3])[0], off + 3
    if t == 'C':
        return data[off+1], off + 2
    if t == 'I':
        return struct.unpack('<i', data[off+1:off+5])[0], off + 5
    if t == 'F':
        return struct.unpack('<f', data[off+1:off+5])[0], off + 5
    if t == 'D':
        return struct.unpack('<d', data[off+1:off+9])[0], off + 9
    if t == 'L':
        return struct.unpack('<q', data[off+1:off+9])[0], off + 9
    if t in ('f', 'd', 'l', 'i'):
        n, encoding, comp = struct.unpack('<III', data[off+1:off+13])
        el = {'f': 4, 'd': 8, 'l': 8, 'i': 4}[t]
        raw = n * el
        if encoding:
            return ('compressed', t, n, comp), off + 13 + comp
        return ('array', t, n, raw), off + 13 + raw
    if t in ('S', 'R'):
        n = struct.unpack('<I', data[off+1:off+5])[0]
        raw = data[off+5:off+5+n]
        return raw, off + 5 + n
    raise ValueError('unknown prop type %r at %d' % (t, off))


def walk(off, end, depth, ctx=None):
    cur = off
    while cur < end:
        if all(b == 0 for b in data[cur:cur + (25 if W64 else 13)]):
            cur += (25 if W64 else 13)
            continue
        name, node_end, nprops, pl, p_off = read_node(cur)
        pos = p_off
        props = []
        for _ in range(nprops):
            p, pos = read_prop(pos)
            props.append(p)
        marker = ctx
        if name == 'AnimationCurve':
            # props[0]=id, props[1]=name of curve
            id_ = props[0] if props else None
            nm = props[1].decode('utf-8', 'replace') if len(props) > 1 and isinstance(props[1], bytes) else str(props[1]) if len(props) > 1 else '?'
            marker = ('curve', id_, nm)
            print('CURVE %s @%d..%d' % (nm, cur, node_end))
        if name == 'KeyValueFloat' and ctx is not None:
            # the array prop
            arr = props[0] if props else None
            if isinstance(arr, tuple) and arr[0] == 'array':
                pass
        if name == 'KeyTime' and ctx is not None and ctx[0] == 'curve':
            print('   keys:', ctx[2])
        child_start = pos
        if node_end > child_start:
            walk(child_start, node_end, depth + 1, marker)
        cur = node_end


walk(start, len(data), 0)
